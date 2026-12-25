"""HOOKDUNG46 (issue #62): the Stop hook holds only a session that did work of the plan, and never tells it to run the check of a milestone that waits for
the owner. A session of the plan is held as before (2 blocks, let go, count again). Every call goes through the real `onecrew hook ...` with stdin JSON."""
import json
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))          # test_v2_l2 imports test_v2_l1 by its plain name
from test_v2_l2 import HookFixture, owned_plan                      # noqa: E402

from onecrew.v2 import active_plan, hook_cli, plan as plans        # noqa: E402
from onecrew.v2.verifiers import command                            # noqa: E402
from tests.test_v2_l1 import milestone                         # noqa: E402


class SessionFixture(HookFixture):
    STOP_BINDS = False

    def setUp(self):
        super().setUp()
        clock = patch.object(command, 'MIN_SECONDS', 0.0); clock.start(); self.addCleanup(clock.stop)

    def stop(self, session):
        code, out, err = self.run_hook('stop', {'session_id': session, 'cwd': str(self.root), 'hook_event_name': 'Stop', 'stop_hook_active': False})
        self.assertEqual((code, err), (0, ''))
        reply = json.loads(out) if out.strip() else None
        if reply is not None: self.assertEqual(reply['decision'], 'block')
        return reply

    def turns(self, session, count=4):
        return [self.stop(session) is not None for _ in range(count)]

    def call(self, session, event, expected=0):
        code, _, err = self.run_hook('check', dict(event, session_id=session))
        self.assertEqual(code, expected, err)

    def blocked(self):
        return [v for v in self.violations() if v['event'] == 'stop_blocked']


class BindingTests(SessionFixture):
    def test_a_session_that_never_worked_on_the_plan_is_never_held(self):
        self.enforce()
        self.call('doc', self.tool('Read', file_path=str(self.root / 'a.txt')))
        self.call('doc', self.tool('Bash', command='git status'))
        self.call('doc', self.edit('docs/secret.md'), expected=2)                      # refused by the write block, which is unchanged
        self.call('doc', self.tool('Bash', command='echo "onecrew verdict run --plan P1 --milestone M1"'))     # words, not a run
        self.call('doc', self.tool('Bash', command='onecrew verdict run --plan P10 --milestone M1'))           # another plan
        self.call('doc', self.tool('Bash', command='onecrew plan show P1'))                                    # reading is not working
        self.assertEqual(self.turns('doc'), [False] * 4)
        self.assertEqual(self.blocked(), [])

    def test_an_edit_inside_owned_makes_the_session_held_as_before(self):
        self.enforce()
        self.call('worker', self.edit('src/new.py'))
        self.assertEqual(self.turns('worker'), [True, True, False, True])          # F11, unchanged
        self.assertEqual(self.turns('doc'), [False] * 4)

    def test_a_stop_without_a_session_id_is_never_taken_for_the_session_named_none(self):
        self.enforce()
        self.call('None', self.edit('src/new.py'))
        self.assertEqual(self.turns(None, 3), [False] * 3)
        self.assertEqual(self.turns('None', 3), [True, True, False])

    def test_a_subagent_edit_and_a_shell_write_count_for_the_session(self):
        self.enforce()
        self.call('lead', dict(self.edit('a.txt'), agent_id='agent-1', agent_type='back-end'))
        self.call('shell', self.tool('Bash', command='echo x > src/out.txt'))
        for session in ('lead', 'shell'):
            self.assertEqual(self.turns(session, 3), [True, True, False], session)
        self.assertEqual(self.turns('doc', 3), [False] * 3)

    def test_a_onecrew_work_verb_naming_the_plan_counts_in_both_shells(self):
        self.enforce()
        for session, tool, line in (('v-bash', 'Bash', 'D:/x/Scripts/onecrew.exe --project . verdict run --plan P1 --milestone M1'),
                                    ('v-ps', 'PowerShell', '$oc = "onecrew.exe"; & $oc --project . verdict run --plan=P1 --milestone M1'),
                                    ('v-amend', 'Bash', 'onecrew plan amend P1 --file c.json')):
            self.call(session, self.tool(tool, command=line))
            self.assertEqual(self.turns(session, 3), [True, True, False], session)

    def test_every_work_verb_counts_written_whole(self):
        for line in ('onecrew engine-role run P1 --role reviewer', 'onecrew engine-role next P1', 'onecrew engine step P1', 'onecrew engine verify P1 n1',
                     'onecrew plan advise P1', 'onecrew plan respond P1 --file r.json', 'python -m onecrew --project . plan advise P1',
                     'D:/x/Scripts/onecrew.exe verdict run --milestone M1 --plan P1', 'onecrew --project . --state-root D:/s verdict run --plan P1',
                     'onecrew --project=. --state-root="D:/a b/s" plan amend P1 --file c.json'):
            self.assertTrue(hook_cli.names_plan(line, 'P1'), line)
        for line in ('& "D:\\a b\\onecrew.exe" plan amend P1', '$oc = "D:/a b/onecrew.exe"; & $oc plan amend P1', '$oc = "onecrew"\n& $OC plan amend P1'):
            self.assertTrue(hook_cli.names_plan(line, 'P1', True), line)

    def test_only_the_real_subcommand_and_the_real_plan_argument_count(self):
        for line in ('onecrew plan propose --name P1', 'onecrew verdict show P1', 'onecrew --help verdict run --plan P1', 'onecrew verdict run --plan P1 -h',
                     'onecrew plan amend P1 --help', 'onecrew plan amend P1 --dry-run', 'onecrew --version verdict run --plan P1',
                     'onecrew question add verdict run --plan P1', 'onecrew plan show plan amend P1', 'onecrew unknown add --reason "verdict run" --plan P1',
                     'onecrew plan amend P2 --reason P1', 'onecrew plan advise --note P1 P2', 'onecrew verdict run --plan P2 --milestone P1',
                     'onecrew verdict run --plan P1 --plan P2', 'onecrew --project verdict run --plan P1', 'onecrew-helper verdict run --plan P1'):
            self.assertFalse(hook_cli.names_plan(line, 'P1'), line)

    def test_every_other_form_of_command_does_not_count(self):
        verb = 'onecrew verdict run --plan P1'
        for line in (verb + ' ; ls', verb + ' | cat', verb + ' > out.txt', verb + ' 2>&1', 'cd /tmp && ' + verb, 'true || ' + verb, 'exit 1; ' + verb,
                     '# ' + verb, 'cat <<EOF\n%s\nEOF' % verb, 'echo "a\n%s\nb"' % verb, 'f() { %s; }' % verb, "alias v='%s'" % verb, 'command -v ' + verb,
                     'which ' + verb, 'echo ' + verb, 'ssh host ' + verb, 'bash -c "%s"' % verb, 'sudo -l ' + verb, 'echo P1 | xargs ' + verb,
                     'X=y ' + verb, "'X=y' " + verb, 'X=/a/onecrew plan amend P1', 'python other.py ' + verb, 'python -c x -m onecrew plan amend P1',
                     'D:\\x\\onecrew.exe plan amend P1', 'OC=onecrew; $OC plan amend P1', '& ' + verb, 'onecrew plan amend P1 --reason "a; b"',
                     'onecrew --project $P verdict run --plan P1'):
            self.assertFalse(hook_cli.names_plan(line, 'P1'), line)
        for line in ('"onecrew" plan amend P1', '. onecrew plan amend P1', '$oc = "onecrew"; $oc plan amend P1', 'Get-Help ' + verb,
                     "$oc='onecrew'; Set-Variable -Name oc -Value Write-Output; & $oc plan amend P1", '$oc = "git"; & $oc plan amend P1',
                     '$null = "onecrew"; & $null plan amend P1', '$oc = "onecrew"; & $other plan amend P1', '& $oc plan amend P1; $oc = "onecrew"',
                     '$oc = "not-onecrew"; & $oc plan amend P1',
                     '$PSCulture = "onecrew"; & $PSCulture plan amend P1', 'onecrew plan amend P1 @opts','<# %s #>' % verb, '$b = { %s }' % verb, "@'\n%s\n'@" % verb):
            self.assertFalse(hook_cli.names_plan(line, 'P1', True), line)

    def test_a_shell_write_counts_only_as_one_plain_command(self):
        def counts(tool, command):
            return hook_cli.works_on({'tool_name': tool, 'tool_input': {'command': command}, 'cwd': str(self.root)}, self.root, {'plan': 'P1', 'owned': ['src']})
        for tool, line in (('Bash', 'echo x > src/a'), ('Bash', 'echo x >> src/a'), ('Bash', 'rm src/a'), ('Bash', 'sed -i s/a/b/ src/a'),
                           ('PowerShell', 'Set-Content -Path src/a -Value 1'), ('PowerShell', 'Remove-Item src/a')):
            self.assertTrue(counts(tool, line), line)
        for line in ('echo "x > src/a"', 'echo rm src/a', 'ls # > src/a', 'which rm src/a', 'man rm src/a', 'ssh h rm src/a', 'echo rm src/a > /tmp/x',
                     'git diff src/a', 'sed -n 1p src/a', 'rm --help src/a', 'rm --version src/a', 'cp src/a /tmp/b', 'true || echo x > src/a',
                     'false && rm src/a', 'ls | tee src/a', 'cat <<EOF\nrm src/a\nEOF', 'f() { rm src/a; }'):
            self.assertFalse(counts('Bash', line), line)
        for line in ("$x = 'Set-Content src/a 1'", 'Write-Output "rm src/a"', 'Remove-Item src/a -WhatIf', 'Remove-Item src/a -WhatI', 'Remove-Item src/a -wi',
                     'Get-Help Remove-Item src/a',
                     '$b = { Remove-Item src/a }', 'Get-Content src/a'):
            self.assertFalse(counts('PowerShell', line), line)

    def test_a_work_verb_counts_only_on_the_project_and_ledger_of_the_plan(self):
        root, books = self.root.as_posix(), (self.root.parent / 'so').as_posix()
        other = (self.root.parent / 'khac').as_posix()

        def counts(command, cwd=root):
            plan = {'plan': 'P1', 'owned': [], 'state_root': books}
            return hook_cli.works_on({'tool_name': 'Bash', 'tool_input': {'command': command}, 'cwd': cwd}, self.root, plan)
        for line in ('onecrew plan amend P1', 'onecrew --project . verdict run --plan P1', 'onecrew --project "%s" plan amend P1' % root,
                     'onecrew --project="%s" --state-root "%s" verdict run --plan P1' % (root, books)):
            self.assertTrue(counts(line), line)
        for line in ('onecrew --project ../khac verdict run --plan P1', 'cd ../khac && onecrew plan amend P1',
                     'onecrew --project . --project ../khac verdict run --plan P1', 'onecrew --state-root "%s" plan amend P1' % other,
                     'onecrew plan amend P1 --project ../khac'):
            self.assertFalse(counts(line), line)
        self.assertFalse(counts('onecrew plan amend P1', cwd=other))


class WordingTests(SessionFixture):
    def test_a_revision_that_arrives_after_the_session_was_let_go_holds_it_once(self):
        self.enforce()
        self.call('worker', self.edit('a.txt'))
        self.assertEqual(self.turns('worker', 3), [True, True, False])
        plans.amend(self.ledger, 'P1', owned_plan(title='Second wording'), 'second wording', 'codex')
        active_plan.export(self.ledger, 'P1')
        self.assertEqual(self.turns('worker', 4), [True, False, False, False])          # without the revision it would hold twice again (F11)

    def test_a_session_due_to_be_let_go_is_not_held_again_by_a_pending_revision(self):
        self.enforce()
        self.call('worker', self.edit('a.txt'))
        self.assertEqual(self.turns('worker', 2), [True, True])
        plans.amend(self.ledger, 'P1', owned_plan(title='Second wording'), 'second wording', 'codex')
        active_plan.export(self.ledger, 'P1')
        self.assertEqual(self.turns('worker', 3), [False] * 3)

    def reason(self):
        self.call('worker', self.edit('a.txt'))
        reply = self.stop('worker')
        self.assertIsNotNone(reply)
        return reply['reason']

    def test_a_machine_milestone_says_when_not_to_run_the_verdict(self):
        self.enforce()
        reason = self.reason()
        self.assertIn('verdict run --plan P1 --milestone M1', reason)
        self.assertIn('each run costs a repair', reason)

    def test_an_owner_manual_milestone_only_says_it_waits_for_the_owner(self):
        manual = {'id': 'M1', 'title': 'Owner looks at it', 'verifier': {'type': 'owner-manual'}, 'covers': ['O1']}
        self.enforce(value=owned_plan(milestones=[manual]))
        reason = self.reason()
        self.assertIn('waits for the owner', reason)
        self.assertNotIn('verdict run', reason)

    def test_a_revision_waiting_for_approval_only_says_it_waits_for_the_owner(self):
        self.enforce()
        self.call('worker', self.edit('a.txt'))
        plans.amend(self.ledger, 'P1', owned_plan(title='Second wording'), 'second wording', 'codex')
        active_plan.export(self.ledger, 'P1')
        reply = self.stop('worker')
        self.assertIsNotNone(reply)
        self.assertIn('revision 2 waits for the owner', reply['reason'])
        self.assertNotIn('verdict run', reply['reason'])
