"""QSWT: a session whose own project is a worktree with an exported active plan, but not in the project registry (nobody runs `onecrew init` in a
worktree), is recorded in that plan's ledger. The ledger is taken from the project copy of the export only when it is the default one or one the
registry already holds, and that ledger keeps its own copy of the same project that agrees with it.

A is a registered project with plan PA; W is an unregistered git project with plan PW on the same ledger. The fixture follows
tests/test_qsat_gan.py, copied here so that no test class of that module is imported (and run twice). The plans are approved by the fixture, so
this module runs in the environment of a verdict (outside an AI session); it removes no marker of one."""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from onecrew.v2 import active_plan, hook_cli, install, session_observe, where
from tests.test_ui33_task_first import Project, milestone


class TestQswt(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = base = Path(temp.name)
        env = patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        self.home = base / 'home'
        self.other = base / 'unrelated'
        self.other.mkdir()
        os.environ.update(HOME=str(self.home), USERPROFILE=str(self.home), CLAUDE_CONFIG_DIR=str(self.home / '.claude'),
                          LOCALAPPDATA=str(base / 'local'), APPDATA=str(base / 'roaming'))
        os.environ.pop('CLAUDE_PROJECT_DIR', None)
        self.a = self.project('project-a', 'PA', register=True)
        self.observe_args = self.install_fixture_observer(base)
        self.home_dir = self.a.root          # the session's own folder (the hook process directory); a test may move it

    def project(self, name, plan, state=None, register=False):
        """A git project with an approved, exported plan; registered only when asked (a worktree is not)."""
        made = Project(self.base, name, state or self.base / 'state')
        made.plan(plan, [milestone()])
        active_plan.export(made.ledger, plan, strict=True)
        if register: where.register_project(made.root, made.ledger.state_root)
        return made

    def worktree(self, state=None):
        made = self.project('worktree-w', 'PW', state)
        self.home_dir = made.root
        return made

    @staticmethod
    def install_fixture_observer(base):
        """`hook user install --observe` writes the handlers (with their install key) into a fixture settings file; returns the observe args."""
        program = base / 'fixture-bin' / ('onecrew.cmd' if os.name == 'nt' else 'onecrew')
        program.parent.mkdir(parents=True, exist_ok=True)
        program.write_text('@exit /b 0\r\n' if os.name == 'nt' else '#!/bin/sh\nexit 0\n', encoding='ascii')
        program.chmod(0o755)
        settings = base / 'fixture-profile' / 'settings.json'
        with contextlib.redirect_stdout(io.StringIO()) as out:
            if install.user_hook('install', settings, program, observe=True) != 0: raise AssertionError(out.getvalue())
        hooks = json.loads(settings.read_text(encoding='utf-8'))['hooks']
        args, = [h['args'] for entry in hooks['UserPromptSubmit'] for h in entry['hooks'] if h['args'][:2] == ['hook', 'observe']]
        return args

    def call(self, name, args=None, **extra):
        event = dict({'hook_event_name': name, 'cwd': str(self.home_dir), 'session_id': 'session-1'}, **extra)
        stdin = type('Input', (), {'buffer': io.BytesIO(json.dumps(event).encode())})()
        with patch.object(Path, 'cwd', return_value=self.home_dir), patch.object(sys, 'stdin', stdin), \
                contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(hook_cli.main(args or self.observe_args), 0)
        self.assertEqual(out.getvalue(), '')
        return err.getvalue()

    def turn(self, read, args=None):
        """One turn: a Read of `read`, a prompt, the end of the turn."""
        self.call('PreToolUse', args, tool_name='Read', tool_use_id='own-read', tool_input={'file_path': str(read / 'a.txt')})
        self.call('UserPromptSubmit', args, prompt='tiếp')
        self.call('Stop', args)

    def observed(self, project, name):
        task = project.state(name)['task_id']
        return [e['payload'] for e in project.ledger.events(task) if e['kind'] == 'hook.observed']

    def binding(self):
        """(status, plan of the target) of session-1's binding record; (None, None) when there is none."""
        items = session_observe.bindings()
        if not items: return None, None
        item, = items
        return item.get('status'), (item.get('target') or {}).get('plan')

    def reason(self):
        item, = session_observe.bindings()
        return item.get('reason')

    def assert_recorded(self, project, name):
        rows = self.observed(project, name)
        self.assertEqual([r['observation'] for r in rows], ['tool_call', 'owner_prompt', 'turn_end'])
        self.assertEqual(rows[0]['tool_use_id'], 'own-read')

    def assert_not_followed(self, w):
        """A turn in W binds nothing and records nothing."""
        self.turn(w.root)
        self.assertEqual(self.binding(), ('unbound', None))
        self.assertFalse((w.ledger.state_root / 'claude-observations').exists())
        self.assertEqual(self.observed(w, 'PW'), [])

    def test_unregistered_worktree_session_is_bound(self):
        w = self.worktree()
        self.turn(w.root)
        self.assertEqual(self.binding(), ('bound', 'PW'))
        self.assertEqual(self.reason(), 'exported active plan')
        self.assert_recorded(w, 'PW')
        self.assertEqual(self.observed(self.a, 'PA'), [])

    def test_declared_project_dir_wins_for_unregistered_worktree(self):
        w = self.worktree()
        os.environ['CLAUDE_PROJECT_DIR'] = str(w.root)
        self.home_dir = self.a.root          # a `cd` that persists in the session's shell
        self.turn(w.root)
        self.assertEqual(self.binding(), ('bound', 'PW'))
        self.assert_recorded(w, 'PW')
        self.assertEqual(self.observed(self.a, 'PA'), [])

    def test_default_state_root_counts_as_known(self):
        where.registry_file().unlink()
        w = self.worktree(where.default_state_root())
        self.turn(w.root)
        self.assertEqual(self.binding(), ('bound', 'PW'))
        self.assert_recorded(w, 'PW')

    def test_plan_switch_in_unregistered_worktree_is_ambiguous(self):
        w = self.worktree()
        self.call('PreToolUse', tool_name='Read', tool_use_id='own-read', tool_input={'file_path': str(w.root / 'a.txt')})
        self.assertEqual(self.binding(), ('bound', 'PW'))
        w.plan('PW2', [milestone()])
        active_plan.export(w.ledger, 'PW2', take_over=True, strict=True)
        self.call('UserPromptSubmit', prompt='ambiguous private text')
        self.call('Stop')
        item, = session_observe.bindings()
        self.assertEqual((item['status'], item['reason'], item.get('cause')), ('unbound', 'multiple plans', 'plan_changed'))
        self.assertNotIn('private text', str(self.observed(w, 'PW')) + str(self.observed(w, 'PW2')))

    def test_unknown_state_root_is_not_followed(self):
        self.assert_not_followed(self.worktree(self.base / 'unknown-state'))

    def test_project_copy_without_state_copy_is_not_followed(self):
        w = self.worktree()
        copy = hook_cli.state_copy(w.ledger.state_root, w.root)
        copy.unlink()
        self.assert_not_followed(w)

    def test_project_copy_that_differs_is_not_followed(self):
        w = self.worktree()
        path = active_plan.project_file(w.root)
        kept = path.read_text(encoding='utf-8')
        for key, value in (('revision', 99), ('plan_sha', '0' * 64), ('anchor_task', 'TASK-other')):
            with self.subTest(key=key):
                path.write_text(json.dumps(dict(json.loads(kept), **{key: value})), encoding='utf-8')
                self.assert_not_followed(w)

    def test_copy_of_another_project_is_not_followed(self):
        w = Project(self.base, 'worktree-w', self.base / 'state')
        target = active_plan.project_file(w.root)
        target.parent.mkdir()
        target.write_bytes(active_plan.project_file(self.a.root).read_bytes())
        self.home_dir = w.root
        self.turn(w.root)
        self.assertEqual(self.binding(), ('unbound', None))
        self.assertEqual(self.observed(self.a, 'PA'), [])

    def test_reading_a_worktree_file_binds_nothing(self):
        w = self.worktree()
        for folder, expected in ((self.other, None), (self.a.root, 'PA')):
            with self.subTest(folder=folder.name):
                self.home_dir = folder
                self.turn(w.root)
                self.assertEqual(self.binding()[1], expected)
                self.assertEqual(self.observed(w, 'PW'), [])

    def test_a_worktree_a_call_only_reaches_is_not_looked_up(self):
        w = self.worktree()
        self.home_dir = self.other          # the SESSION place is another folder; W is only reached by the call
        path = str(w.root / 'a.txt')
        for tool, given in (('Read', {'file_path': path}), ('Edit', {'file_path': path, 'old_string': 'one', 'new_string': 'two'}),
                            ('Bash', {'command': 'cd "' + w.root.as_posix() + '" && echo two > a.txt'})):
            with self.subTest(tool=tool):
                self.call('PreToolUse', tool_name=tool, tool_use_id='reach-' + tool, tool_input=given)
                self.call('Stop')
                self.assertEqual(self.binding(), ('unbound', None))
                self.assertEqual(self.observed(w, 'PW'), [])

    def test_a_declared_folder_without_an_export_does_not_fall_back_to_the_session_folder(self):
        w = self.worktree()                 # the SESSION place has an export; CLAUDE_PROJECT_DIR names a folder that has none
        os.environ['CLAUDE_PROJECT_DIR'] = str(self.other)
        self.turn(w.root)
        self.assertEqual(self.binding(), ('unbound', None))
        self.assertEqual(self.observed(w, 'PW'), [])

    def test_registered_project_unchanged(self):
        self.turn(self.a.root)
        self.assertEqual(self.binding(), ('bound', 'PA'))
        self.assertEqual(self.reason(), 'registered active plan')
        self.assert_recorded(self.a, 'PA')

    def test_a_registered_project_written_differently_keeps_its_reason(self):
        active = session_observe._active

        def differently(project, state_root):         # the same folder, spelt another way (case and separators on Windows)
            found = active(project, state_root)
            if not found: return found
            spelt = found['project'].upper().replace('\\', '/') if os.name == 'nt' else found['project'] + '/sub/..'
            return dict(found, project=spelt)

        with patch.object(session_observe, '_active', differently):
            self.call('PreToolUse', tool_name='Read', tool_use_id='own-read', tool_input={'file_path': str(self.a.root / 'a.txt')})
        self.assertEqual(self.binding(), ('bound', 'PA'))
        self.assertEqual(self.reason(), 'registered active plan')

    def test_without_install_key_nothing_is_written(self):
        w = self.worktree()
        self.turn(w.root, ['hook', 'observe'])
        self.assertEqual(session_observe.bindings(), [])
        self.assertFalse((w.ledger.state_root / 'claude-observations').exists())
        self.assertEqual(self.observed(w, 'PW'), [])


if __name__ == '__main__':
    unittest.main()
