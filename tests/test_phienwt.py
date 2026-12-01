"""PHIENWT: (a) a session that only READS a file of a job is no longer bound to that job; (b) the sub-agents of the lead sessions are listed
on the Công việc page, below the workers' jobs, from the observation rows the plan's ledger already holds.

Case kinds (the checker kiem-phienwt.py): a case of new behaviour fails BY ASSERTION on the base, so it asserts the new key or element before
reading it and never reaches code through a name only the new code has (the page's painter is run only after the section was found in the
page); the controls pass on both. The fixture follows tests/test_qsat_gan.py, copied here so that no test class of that module is imported:
two git projects A and B on one state root, each with its own approved, exported plan (PA, PB); events go through the installed observe
handler. No provider is called and nothing leaves this machine."""
import contextlib
import datetime as dt
import hashlib
import html
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from onecrew.task_intake import submit
from onecrew.v2 import active_plan, hook_cli, install, session_observe, tracking, where
from tests import dev31_page_js as page
from tests.test_ui33_task_first import Project, milestone
from tests.ngonngu_vi import keep_vietnamese

SECTION = 'id="activityagents"'
VI = re.compile('[àáảãạăắằẳẵặâấầẩẫậđèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵ]')


class TestPhienWT(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        env = patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        self.home = base / 'home'
        self.other = base / 'unrelated'
        self.other.mkdir()
        self.state = base / 'state'
        self.a = Project(base, 'project-a', self.state)
        self.b = Project(base, 'project-b', self.state)
        os.environ.update(HOME=str(self.home), USERPROFILE=str(self.home), CLAUDE_CONFIG_DIR=str(self.home / '.claude'),
                          LOCALAPPDATA=str(base / 'local'), APPDATA=str(base / 'roaming'))
        os.environ.pop('CLAUDE_PROJECT_DIR', None)
        for project, name in ((self.a, 'PA'), (self.b, 'PB')):
            project.plan(name, [milestone()])
            active_plan.export(project.ledger, name, strict=True)
            where.register_project(project.root, project.ledger.state_root)
        self.observe_args = self.install_fixture_observer(base)
        self.home_dir = self.a.root          # the session's own folder (the hook process directory); a test may move it
        keep_vietnamese(self.state)

    # ---- helpers -----------------------------------------------------------------------------------------------------------------------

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

    def call(self, name, **extra):
        event = dict({'hook_event_name': name, 'cwd': str(self.home_dir), 'session_id': 'session-1'}, **extra)
        stdin = type('Input', (), {'buffer': io.BytesIO(json.dumps(event).encode())})()
        with patch.object(Path, 'cwd', return_value=self.home_dir), patch.object(sys, 'stdin', stdin), \
                contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(hook_cli.main(self.observe_args), 0)
        self.assertEqual(out.getvalue(), '')

    def tool(self, name, project, tool_use_id, **extra):
        """A PreToolUse of a file tool on a.txt of `project`."""
        inputs = {'file_path': str(project.root / 'a.txt')}
        if name == 'Edit': inputs.update(old_string='one', new_string='two')
        self.call('PreToolUse', tool_name=name, tool_use_id=tool_use_id, tool_input=inputs, **extra)

    def hand_over(self, tool_use_id, description, **extra):
        self.call('PreToolUse', tool_name='Agent', tool_use_id=tool_use_id,
                  tool_input={'description': description, 'prompt': 'PRIVATE-PROMPT ' + tool_use_id}, **extra)

    def start(self, agent, kind='Explore', **extra):
        self.call('SubagentStart', agent_id=agent, agent_type=kind, **extra)

    def stop(self, agent, kind='Explore', **extra):
        self.call('SubagentStop', agent_id=agent, agent_type=kind, **extra)

    def end_turn(self, **extra):
        self.call('Stop', **extra)
        for project in (self.a, self.b):
            session_observe.flush(project.ledger, self.observe_args[3])

    def observed(self, project, name):
        task = project.state(name)['task_id']
        return [e['payload'] for e in project.ledger.events(task) if e['kind'] == 'hook.observed']

    def binding(self):
        """(status, plan of the target, ambiguous) of session-1's binding record."""
        item, = session_observe.bindings()
        return item.get('status'), (item.get('target') or {}).get('plan'), item.get('ambiguous')

    def listed(self, **kw):
        model = tracking.overview(self.state, **kw)
        self.assertIn('subagents', model)
        return model

    def get(self, server, path):
        status, body = server.get(path)
        self.assertEqual(status, 200, path)
        return body.decode('utf-8')

    def paint(self, body, value):
        """Run the script of a served page under Node, let its painter fill a stub of the section; (hidden, markup)."""
        self.assertIsNotNone(page.node(), 'Node is needed to run the page script')
        script = body[body.index('<script>') + 8:body.rindex('</script>')].replace('(function(){', '', 1)
        script = script[:script.rindex('})();')]
        extra = ("var box={hidden:true,innerHTML:''};document.querySelector=function(s){return s==='#activityagents'?box:{value:''}};"
                 "last=%s;if(typeof paintAgents==='function')paintAgents();" % json.dumps(value))
        result = subprocess.run([page.node(), '-'], input=page.STUB + script + extra + '\nconsole.log(JSON.stringify([box.hidden,box.innerHTML]));',
                                text=True, encoding='utf-8', capture_output=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr[-2000:])
        return json.loads(result.stdout.strip().splitlines()[-1])

    # ---- (a) reading a file does not bind a session ------------------------------------------------------------------------------------

    def test_read_of_registered_repo_file_binds_nothing(self):
        self.home_dir = self.other
        self.tool('Read', self.a, 'read-a')
        self.call('UserPromptSubmit', prompt='only reading')
        self.end_turn()
        self.assertEqual(self.binding()[:2], ('unbound', None))
        self.assertEqual(self.observed(self.a, 'PA'), [])
        self.assertEqual(self.observed(self.b, 'PB'), [])

    def test_read_then_edit_binds_by_the_edit(self):
        self.home_dir = self.other
        self.tool('Read', self.b, 'read-b')
        self.tool('Edit', self.a, 'edit-a')
        self.end_turn()
        self.assertEqual(self.binding(), ('bound', 'PA', False))
        self.assertEqual(self.observed(self.b, 'PB'), [])

    def test_reads_of_two_plans_are_not_ambiguous(self):
        self.home_dir = self.other
        self.tool('Read', self.a, 'read-a')
        self.tool('Read', self.b, 'read-b')
        self.tool('Edit', self.a, 'edit-a')
        self.end_turn()
        self.assertEqual(self.binding(), ('bound', 'PA', False))
        self.assertEqual(self.observed(self.b, 'PB'), [])

    def test_own_project_session_still_bound(self):
        self.tool('Read', self.a, 'own-read')
        self.assertEqual(self.binding(), ('bound', 'PA', False))

    def test_edit_in_registered_repo_still_binds(self):
        self.home_dir = self.other
        self.tool('Edit', self.a, 'edit-a')
        self.assertEqual(self.binding(), ('bound', 'PA', False))

    def test_bound_session_read_still_recorded(self):
        self.tool('Read', self.a, 'own-read')
        self.tool('Read', self.b, 'read-b')
        self.end_turn()
        self.assertEqual(self.binding(), ('bound', 'PA', False))
        self.assertIn('read-b', [r['tool_use_id'] for r in self.observed(self.a, 'PA')])
        self.assertEqual(self.observed(self.b, 'PB'), [])

    # ---- (b) the sub-agents on the Công việc page ---------------------------------------------------------------------------------------

    def test_overview_lists_running_subagent(self):
        self.hand_over('call-1', 'Tìm tệp')
        self.start('ag1')
        self.end_turn()
        model = self.listed()
        agent, = model['subagents']
        self.assertEqual((agent['plan'], agent['project_id'], agent['agent_id'], agent['agent_type'], agent['summary'], agent['state'], agent['ended_at']),
                         ('PA', self.a.ledger.project_id, 'ag1', 'Explore', 'Tìm tệp', 'running', None))
        self.assertTrue(agent['started_at'])
        self.assertEqual(agent['session'], hashlib.sha256(b'session-1').hexdigest())     # the key the sessions page takes
        self.assertNotIn('PRIVATE-', json.dumps(model, ensure_ascii=False))

    def test_subagent_stop_marks_done(self):
        self.hand_over('call-1', 'Tìm tệp')
        self.start('ag1')
        self.stop('ag1')
        self.end_turn()
        agent, = self.listed()['subagents']
        self.assertEqual(agent['state'], 'done')
        self.assertTrue(agent['ended_at'])
        self.assertEqual(agent['summary'], 'Tìm tệp')

    def test_summary_only_when_one_call_matches(self):
        self.hand_over('call-1', 'Tìm tệp')
        self.hand_over('call-2', 'Đọc sổ')
        self.start('ag1')
        self.start('ag2')
        self.end_turn()
        agents = self.listed()['subagents']
        self.assertEqual(sorted(a['agent_id'] for a in agents), ['ag1', 'ag2'])
        self.assertEqual([a.get('summary') for a in agents], [None, None])

    def test_old_finished_subagent_not_listed(self):
        self.start('ag1')
        self.start('ag2')
        self.stop('ag2')
        self.end_turn()
        self.assertEqual([a['agent_id'] for a in self.listed()['subagents']], ['ag2', 'ag1'])      # newest start first
        later = self.listed(now=dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=25))
        self.assertEqual([(a['agent_id'], a['state']) for a in later['subagents']], [('ag1', 'unknown')])
        for number in range(3, 25):
            self.start('ag%d' % number)
        self.end_turn()
        self.assertEqual([a['agent_id'] for a in self.listed()['subagents']], ['ag%d' % n for n in range(24, 4, -1)])      # at most 20

    def test_project_scope_keeps_other_projects_out(self):
        self.start('ag-a')
        self.end_turn()
        self.home_dir = self.b.root
        self.start('ag-b', session_id='session-2')
        self.end_turn(session_id='session-2')
        self.assertEqual(sorted(a['plan'] for a in self.listed()['subagents']), ['PA', 'PB'])
        scoped = self.listed(project_id=self.a.ledger.project_id)
        self.assertEqual([(a['plan'], a['agent_id']) for a in scoped['subagents']], [('PA', 'ag-a')])
        with page.Served(self.state, project_id=self.a.ledger.project_id) as server:
            value = json.loads(self.get(server, '/api/overview?list=1'))
        self.assertEqual([a['plan'] for a in value['subagents']], ['PA'])

    def test_work_tab_paints_subagents(self):
        self.hand_over('call-1', 'Tìm tệp')
        self.start('ag1')
        self.end_turn()
        with page.Served(self.state) as server:
            body = self.get(server, '/')
            self.assertIn(SECTION, body)
            self.assertGreater(body.index(SECTION), body.index('id="activityjobs"'))
            value = json.loads(self.get(server, '/api/overview?list=1'))       # what the page itself asks for
            self.assertIn('subagents', value)
            hidden, markup = self.paint(body, value)
            self.assertFalse(hidden)
            for text in ('Agent con của phiên lead', 'class="act-job"', 'class="act-state"', 'Explore', 'Tìm tệp', 'PA', 'Đang chạy'):
                self.assertIn(text, markup)
            link = html.unescape(re.search(r'href="([^"]*)"', markup).group(1))
            self.assertTrue(link.startswith('/sessions?plan=PA&project_id=' + self.a.ledger.project_id + '&session='), link)
            self.assertIn('ag1', self.get(server, link))                        # the link opens that session's page
        other = dict(value['subagents'][0], summary='<img src=x>', agent_type='"quoted"')
        _hidden, markup = self.paint(body, dict(value, subagents=[other]))
        self.assertNotIn('<img', markup)
        self.assertIn('&quot;quoted&quot;', markup)

    def test_english_page_names_subagents(self):
        self.hand_over('call-1', 'Find the files')
        self.start('ag1')
        self.start('ag2', kind=None)
        self.stop('ag1')
        self.end_turn()
        with page.Served(self.state) as server:
            body = self.get(server, '/?lang=en')
            self.assertIn(SECTION, body)
            value = json.loads(self.get(server, '/api/overview?lang=en&list=1'))
        self.assertIn('subagents', value)
        _hidden, markup = self.paint(body, value)
        for text in ('Sub-agents of the lead sessions', 'Find the files', 'Done', 'Running', 'Sub-agent · PA', '&amp;lang=en'):
            self.assertIn(text, markup)
        self.assertIsNone(VI.search(markup.lower()), markup)

    def test_no_subagents_no_section_change(self):
        self.tool('Read', self.a, 'own-read')
        self.end_turn()
        self.assertFalse(tracking.overview(self.state).get('subagents'))
        with page.Served(self.state) as server:
            body = self.get(server, '/')
            value = json.loads(self.get(server, '/api/overview?list=1'))
        self.assertFalse(value.get('subagents'))
        self.assertEqual(self.paint(body, value), [True, ''])

    def test_worker_jobs_unchanged(self):
        job = submit(self.a.ledger, 'Việc ngoài plan', 'khoa-viec')
        self.start('ag1')
        self.end_turn()
        rows = tracking.overview(self.state)['untracked']['other_tasks']
        self.assertEqual([(r['id'], r['key'], r['title']) for r in rows], [(job['id'], 'khoa-viec', 'Việc ngoài plan')])


if __name__ == '__main__':
    unittest.main()
