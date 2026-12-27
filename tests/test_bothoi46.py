"""BOTHOI46: fewer owner prompts. (A) `onecrew init` writes the everyday allow rules; (B) `plan propose|amend` adds the default owner_gate; (C) before a first
approval the card shows the latest revision alone. No model, no network; plain unittest."""
import contextlib
import inspect
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from onecrew.v2 import contract as contracts, hook_cli, install, namespaces, plan as plans, report
from tests.test_v2_l1 import Fixture, milestone, plan_json
from tests.v2_fixture import OWNER_PART, sourced

ASK = 'Mở tệp mẫu, bạn có thấy dòng thứ hai không?'
MANUAL = {'id': 'M2', 'title': 'Owner looks', 'covers': ['O1'], 'verifier': {'type': 'owner-manual'}}
GATE = {'amendments': 'record-minor', 'acceptance': 'visible'}
COMMANDS = ('git status', 'git add', 'git commit', 'python -m pytest', 'python -m unittest', 'pytest', 'py -3 -m pytest', 'py -3 -m unittest')
FORBIDDEN = ('push', 'send-pack', 'http-push', 'alias', 'onecrew', 'owner', 'plan ', 'hook', 'verdict', 'settings', 'slack', 'support', 'question')
LOGGED_IN = lambda: ('ok', '/usr/bin/claude', '')


class InitAllowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.repo = self.base / 'project'; (self.repo / '.git').mkdir(parents=True)
        self.state = self.base / 'state'
        self.exe = self.base / 'venv' / 'bin' / 'onecrew'; self.exe.parent.mkdir(parents=True); self.exe.write_text('#!/bin/sh\n')
        env = patch.dict(os.environ, {'LOCALAPPDATA': str(self.base / 'local'), 'APPDATA': str(self.base / 'roaming')}); env.start(); self.addCleanup(env.stop)
        for name in ('ONECREW_ACTOR', 'CLAUDECODE', 'CLAUDE_CODE_CHILD_SESSION', 'ONECREW_LANG', 'CLAUDE_PROJECT_DIR'): os.environ.pop(name, None)

    def init(self, **kwargs):
        if 'allow_profile' in kwargs: self.assertIn('allow_profile', inspect.signature(install.init).parameters)
        options = dict(project=self.repo, state_root=self.state, yes=True, exe=self.exe, claude=LOGGED_IN)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = install.init(**dict(options, **kwargs))
        return code, out.getvalue()

    def permissions(self, name='settings.local.json'):
        return json.loads((self.repo / '.claude' / name).read_text(encoding='utf-8'))['permissions']

    def allow(self):
        return self.permissions().get('allow', [])

    def test_default_init_writes_exactly_the_everyday_allow_rules_in_both_shells(self):
        code, out = self.init()
        self.assertEqual(code, 0, out)
        # exact list: one more rule (a bare file tool, `python`, `py -m`) needs a new decision of the owner
        self.assertEqual(self.allow(), ['Edit(/**)'] + [f'{shell}({command}:*)' for command in COMMANDS for shell in ('Bash', 'PowerShell')])
        self.assertIn('allow the everyday tools', out)

    def test_the_allow_list_names_no_bare_interpreter_and_no_other_git_form(self):
        self.init()
        rules = self.allow()
        self.assertTrue(rules)
        for shell in ('Bash', 'PowerShell'):
            for command in ('python', 'py', 'py -3', 'python -c', 'python -m', 'git', 'git diff', 'git log', 'git show'):
                self.assertNotIn(f'{shell}({command}:*)', rules)
        self.assertFalse([rule for rule in rules if '*' in rule.replace(':*)', ')') and rule != 'Edit(/**)'])

    def test_the_allow_rules_never_name_a_push_an_owner_verb_or_a_settings_file_and_the_settings_stay_denied(self):
        self.init()
        self.assertTrue(self.allow())
        # Edit(/**) covers the project folder, its .claude included: what keeps the settings files from being edited is this deny rule, which wins
        self.assertIn('Edit(.claude/settings*.json)', self.permissions()['deny'])
        for rule in self.allow():
            for word in FORBIDDEN: self.assertNotIn(word, rule.casefold())
        self.assertEqual(hook_cli.allow_rules('none'), [])
        with self.assertRaises(ValueError): hook_cli.allow_rules('everything')

    def test_git_flags_that_write_a_file_or_start_a_program_are_denied_in_both_shells(self):
        self.init()
        deny = self.permissions()['deny']
        for flag in ('--output', '--ext-diff', '--textconv', '--no-index'):
            for shell in ('Bash', 'PowerShell'): self.assertIn(f'{shell}(git *{flag}*)', deny)
        self.assertEqual(hook_cli.allow_guard_rules('none'), [])

    def test_profile_none_writes_no_allow_and_changes_nothing_else(self):
        self.init(allow_profile='none')
        path = self.repo / '.claude' / 'settings.local.json'
        plain = json.loads(path.read_text(encoding='utf-8'))
        self.assertNotIn('allow', plain['permissions'])
        for name, extra in (('deny', hook_cli.allow_guard_rules('common')), ('ask', hook_cli.allow_ask_rules('common'))):      # and no rule that goes with them
            self.assertEqual([rule for rule in extra if rule in plain['permissions'][name]], [], name)
        self.init(allow_profile='common')      # without the flag a project OneCrew is already in keeps its permissions
        full = json.loads(path.read_text(encoding='utf-8'))
        self.assertIn('Edit(/**)', full['permissions'].get('allow', []))
        self.assertEqual((full['permissions']['deny'], full['permissions']['ask'], full['hooks']),
                         (plain['permissions']['deny'] + hook_cli.allow_guard_rules('common'),
                          plain['permissions']['ask'] + hook_cli.allow_ask_rules('common'), plain['hooks']))

    def test_the_command_has_the_flag_and_defaults_to_common(self):
        parser = install._parser()
        self.assertEqual(getattr(parser.parse_args(['init']), 'allow_profile', 'missing'), None)
        self.assertEqual(parser.parse_args(['init', '--allow-profile', 'none']).allow_profile, 'none')
        with patch.object(install, 'init', return_value=0) as called:          # the command hands the flag on to init
            install.main(['init', '--allow-profile', 'none'])
        self.assertEqual(called.call_args.kwargs.get('allow_profile'), 'none')

    def test_users_own_allow_rules_stay_first_and_a_second_init_changes_nothing(self):
        path = self.repo / '.claude' / 'settings.local.json'; path.parent.mkdir(parents=True)
        path.write_text(json.dumps({'permissions': {'allow': ['Bash(ls:*)', 'Read']}}), encoding='utf-8')
        self.init()
        allow = self.allow()
        self.assertEqual(allow[:2], ['Bash(ls:*)', 'Read'])
        self.assertIn('Edit(/**)', allow)
        self.assertEqual(len(allow), len(set(allow)))
        before = path.read_bytes()
        code, out = self.init()
        self.assertEqual((code, path.read_bytes()), (0, before), out)

    def test_the_shared_file_never_gets_allow_rules(self):
        self.init(shared=True)
        self.assertNotIn('allow', self.permissions('settings.json'))
        self.init()                        # the hooks are in settings.json now: a plain init refreshes that file and adds no allow anywhere
        self.assertNotIn('allow', self.permissions('settings.json'))
        self.assertFalse((self.repo / '.claude' / 'settings.local.json').exists())


class DefaultGateTests(Fixture):
    def contract(self, **extra):
        return sourced(plan_json(milestones=[milestone('M1'), MANUAL]), presentation=dict(OWNER_PART, acceptance_steps=[ASK]), **extra)

    def stored(self, revision):
        path = contracts.revision_path(self.ledger, namespaces.NAMESPACED + 'P1', revision)
        return json.loads(path.read_text(encoding='utf-8'))['contract']

    def test_the_command_adds_record_minor_and_visible_when_the_author_declares_none(self):
        plans.propose(self.ledger, 'P1', self.contract(), 'claude', check_form=True)
        self.assertEqual(self.stored(1).get('owner_gate'), GATE)

    def test_a_declared_gate_is_kept_whatever_it_says(self):
        value = self.contract(owner_gate={'amendments': 'approve-all', 'acceptance': 'visible'})
        plans.propose(self.ledger, 'P1', value, 'claude', check_form=True)
        self.assertEqual(self.stored(1)['owner_gate']['amendments'], 'approve-all')

    def test_a_contract_that_does_not_fit_visible_acceptance_stays_without_a_gate(self):
        plans.propose(self.ledger, 'P1', sourced(plan_json()), 'claude', check_form=True)
        self.assertNotIn('owner_gate', self.stored(1))

    def test_a_caller_of_the_library_writes_what_it_passes(self):
        plans.propose(self.ledger, 'P1', self.contract(), 'claude')
        self.assertNotIn('owner_gate', self.stored(1))

    def test_a_contract_with_an_auto_block_is_left_as_written(self):
        self.assertTrue(hasattr(plans, 'with_default_gate'))
        value = dict(self.contract(), auto={})
        self.assertIs(plans.with_default_gate(value), value)

    def test_an_amendment_that_does_not_fit_stays_without_a_gate(self):
        plans.propose(self.ledger, 'P1', sourced(plan_json()), 'claude', check_form=True)
        changed = sourced(plan_json()); changed['title'] = 'Sample two'
        plans.amend(self.ledger, 'P1', changed, 'new title', 'claude', check_form=True)
        self.assertNotIn('owner_gate', self.stored(2))

    def test_an_amendment_by_the_command_gets_the_gate_too(self):
        plans.propose(self.ledger, 'P1', self.contract(), 'claude', check_form=True)
        changed = self.contract(); changed['title'] = 'Sample two'
        plans.amend(self.ledger, 'P1', changed, 'new title', 'claude', check_form=True)
        self.assertEqual(self.stored(2).get('owner_gate'), GATE)


class FirstApprovalTests(Fixture):
    def contract(self, title):
        return dict(sourced(plan_json(milestones=[milestone('M1'), MANUAL]), presentation=dict(OWNER_PART, acceptance_steps=[ASK])), title=title)

    def present(self):
        return report.render_present(self.ledger.state_root, 'P1', project_id=self.ledger.project_id)

    def test_before_a_first_approval_the_card_shows_the_latest_revision_alone(self):
        plans.propose(self.ledger, 'P1', self.contract('One'), 'claude')
        plans.amend(self.ledger, 'P1', self.contract('Two'), 'second try', 'claude')
        self.assertIn('từng bản trước nó (bản 1).', ' '.join(self.present().split()))
        plans.amend(self.ledger, 'P1', self.contract('Three'), 'third try', 'claude')
        text = self.present()
        self.assertIn('BẢN 3 LÀ BẢN MỚI NHẤT', text)
        self.assertIn('bạn chỉ duyệt bản này', text)
        self.assertIn('third try', text)
        self.assertNotIn('ĐỔI SO VỚI BẢN TRƯỚC', text)
        self.assertNotIn('bản 2 → bản 3', text)

    def test_after_an_approval_the_card_still_compares_with_the_approved_revision(self):
        plans.propose(self.ledger, 'P1', self.contract('One'), 'claude')
        plans.approve(self.ledger, 'P1', 'owner', 'said yes in chat')
        plans.amend(self.ledger, 'P1', self.contract('Two'), 'second try', 'claude')
        text = self.present()
        self.assertIn('ĐỔI SO VỚI BẢN ĐÃ DUYỆT (bản 1 → bản 2)', text)
        self.assertNotIn('LÀ BẢN MỚI NHẤT', text)

    def test_the_first_approval_page_says_whether_the_machine_may_record(self):
        plans.propose(self.ledger, 'P1', self.contract('One'), 'claude')
        self.assertIn('Máy tự ghi: không.', ' '.join(self.present().split()))
        plans.amend(self.ledger, 'P1', self.contract('Two'), 'second try', 'claude', check_form=True)
        self.assertIn('Máy tự ghi: có.', ' '.join(self.present().split()))

    def test_an_amendment_that_forgets_the_gate_keeps_the_approved_one(self):
        asks = dict(self.contract('One'), owner_gate={'amendments': 'approve-all', 'acceptance': 'visible'})
        plans.propose(self.ledger, 'P1', asks, 'claude', check_form=True)
        plans.approve(self.ledger, 'P1', 'owner', 'said yes in chat')
        plans.amend(self.ledger, 'P1', self.contract('Two'), 'second try', 'claude', check_form=True)
        self.assertIn('Máy tự ghi: không.', ' '.join(self.present().split()))


if __name__ == '__main__':
    unittest.main()
