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

    def test_every_work_verb_counts_and_other_programs_and_verbs_do_not(self):
        for line in ('onecrew engine-role run P1 --role reviewer', 'onecrew engine-role next P1', 'onecrew engine step P1', 'onecrew engine verify P1 n1',
                     'onecrew plan advise P1', 'onecrew plan respond P1 --file r.json', 'python -X utf8 onecrew_cli.py verdict run --plan P1'):
            self.assertTrue(hook_cli.names_plan(line, 'P1'), line)
        for line in ('onecrew plan propose --name P1', 'onecrew verdict show P1', 'git commit -m "onecrew verdict run P1"', 'python other.py verdict run P1',
                     'python other.py onecrew verdict run --plan P1', 'onecrew-helper verdict run --plan P1', 'onecrew verdict run --plan P2 --milestone P1',
                     'python fake_onecrew_cli.py verdict run --plan P1', '$tool verdict run --plan P1', 'echo onecrew; $git verdict run --plan P1'):
            self.assertFalse(hook_cli.names_plan(line, 'P1'), line)

    def test_only_the_real_subcommand_and_the_real_plan_argument_count(self):
        for line in ('onecrew --project . --state-root D:/s verdict run --plan P1 --milestone M1', 'onecrew --project=. --state-root=D:/s plan amend P1 --file c.json',
                     'onecrew verdict run --milestone M1 --plan P1', 'python -m onecrew --project . plan advise P1'):
            self.assertTrue(hook_cli.names_plan(line, 'P1'), line)
        for line in ('onecrew --help verdict run --plan P1', 'onecrew verdict run --plan P1 -h', 'onecrew plan amend P1 --help', 'onecrew --version verdict run --plan P1',
                     'onecrew question add verdict run --plan P1', 'onecrew plan show plan amend P1', 'onecrew unknown add --reason "verdict run" --plan P1',
                     'onecrew plan amend P2 --reason P1', 'onecrew plan advise --note P1 P2', 'onecrew verdict run --plan P2 --note P1',
                     'onecrew verdict run --plan P1 --plan P2', 'onecrew --project verdict run --plan P1', 'grep -r "onecrew verdict run --plan P1" .',
                     'echo onecrew verdict run --plan P1'):
            self.assertFalse(hook_cli.names_plan(line, 'P1'), line)

    def test_a_command_that_only_reads_or_prints_does_not_count(self):
        verb = 'onecrew verdict run --plan P1'
        bash = ('cat <<EOF\n%s\nEOF' % verb, 'cat <<EOF\n' + verb, '# ' + verb, 'ls # x; ' + verb, 'echo "a\n%s\nb"' % verb, "echo $'a\\'; %s'" % verb,
                'f() {\n %s\n}' % verb, 'function f { :; %s; }' % verb, "alias v='%s'" % verb, 'command -v ' + verb, 'which ' + verb, 'man ' + verb, 'ssh host ' + verb,
                'bash -c ' + verb, 'bash -c "%s"' % verb, 'bash -n ' + verb, 'echo P1 | xargs ' + verb, 'sudo -l ' + verb, 'echo ' + verb, 'printf %%s "%s"' % verb,
                verb + ' --dry-run', 'python -h onecrew_cli.py verdict run --plan P1', 'if false; then\n %s\nfi' % verb, 'true || ' + verb, 'false && ' + verb, 'exit 1; ' + verb)
        for line in bash:
            self.assertFalse(hook_cli.names_plan(line, 'P1'), line)
        for line in ("$x = @'\n%s\n'@" % verb, '@"\n%s\n"@ | Write-Output' % verb, 'powershell -Command "%s"' % verb, '<# %s #>' % verb, '$b = {\n %s\n}' % verb,
                     'function f {\n %s\n}' % verb, 'Get-Help ' + verb, 'Write-Output ' + verb, "Set-Alias v '%s'" % verb):
            self.assertFalse(hook_cli.names_plan(line, 'P1', True), line)
        for line in ('cat <<EOF\ntext\nEOF\n' + verb, 'PYTHONUTF8=1 timeout 600 ' + verb, 'python -X utf8 -u onecrew_cli.py verdict run --plan P1'):
            self.assertTrue(hook_cli.names_plan(line, 'P1'), line)

    def test_a_shell_command_that_only_names_a_write_does_not_count(self):
        def counts(tool, command):
            return hook_cli.works_on({'tool_name': tool, 'tool_input': {'command': command}, 'cwd': str(self.root)}, self.root, {'plan': 'P1', 'owned': ['src']})
        for line in ('echo "x > src/a"', 'echo rm src/a', "printf 'rm src/a'", 'ls # > src/a', 'grep "rm src/a" f', 'which rm src/a', 'man rm src/a', 'command -v rm src/a',
                     'f() {\n rm src/a\n}', 'f() { rm src/a; }', "alias x='rm src/a'", 'ssh h rm src/a', 'bash -c "cat src/a"', 'cat <<EOF\nrm src/a\n> src/a\nEOF',
                     'git diff src/a', 'sed -n 1p src/a', 'echo sed -i s/a/b/ src/a', 'rm --help src/a', 'git rm --dry-run src/a', 'cp src/a /tmp/b', 'sudo -l rm src/a',
                     'true || echo x > src/a', 'false && echo x > src/a', 'exit 1; echo x > src/a', 'rm --version src/a'):
            self.assertFalse(counts('Bash', line), line)
        for line in ("$x = @'\nSet-Content src/a 1\n'@", "$x = 'Set-Content src/a 1'", 'Write-Output "rm src/a"', '<# rm src/a #>', 'Remove-Item src/a -WhatIf',
                     'Get-Help Remove-Item src/a', '$b = { Remove-Item src/a }', 'function f {\n Remove-Item src/a\n}', 'Get-Content src/a'):
            self.assertFalse(counts('PowerShell', line), line)
        for tool, line in (('Bash', 'echo x > src/a'), ('Bash', 'echo x > src/a || true'), ('Bash', 'rm src/a'), ('Bash', 'ls | tee src/a'), ('Bash', 'cat > src/a <<EOF\n{"x": 1}\nEOF'),
                           ('PowerShell', "@'\n{x}\n'@ | Set-Content src/a"), ('PowerShell', 'Set-Content -Path src/a -Value 1')):
            self.assertTrue(counts(tool, line), line)

    def test_a_work_verb_counts_only_on_the_project_and_ledger_of_the_plan(self):
        root, books = self.root.as_posix(), (self.root.parent / 'so').as_posix()
        other = (self.root.parent / 'khac').as_posix()

        def counts(command, tool='Bash', cwd=root):
            plan = {'plan': 'P1', 'owned': [], 'state_root': books}
            return hook_cli.works_on({'tool_name': tool, 'tool_input': {'command': command}, 'cwd': cwd}, self.root, plan)
        for line in ('onecrew plan amend P1', 'onecrew --project . verdict run --plan P1', 'onecrew --project "%s" plan amend P1' % root,
                     'onecrew --project="%s" --state-root "%s" verdict run --plan P1' % (root, books), 'cd /tmp && onecrew --project "%s" plan amend P1' % root):
            self.assertTrue(counts(line), line)
        for line in ('onecrew --project ../khac verdict run --plan P1', 'cd ../khac && onecrew plan amend P1', 'pushd ../khac; onecrew plan amend P1',
                     'cd ../khac && onecrew --project . verdict run --plan P1', 'onecrew --project $P verdict run --plan P1',
                     'onecrew --project . --project ../khac verdict run --plan P1', 'onecrew --state-root "%s" plan amend P1' % other,
                     'onecrew plan amend P1 --project ../khac'):
            self.assertFalse(counts(line), line)
        for line in ('Set-Location ../khac; onecrew plan amend P1', 'Push-Location ../khac; onecrew plan amend P1'):
            self.assertFalse(counts(line, 'PowerShell'), line)
        self.assertFalse(counts('onecrew plan amend P1', cwd=other))

    def test_a_variable_counts_only_when_it_is_set_to_the_onecrew_program(self):
        # A bash variable is not followed: any doubt is no. A session that works on the plan is still known by its edits inside `owned`.
        for line in ('OC=/x/onecrew; $OC verdict run --plan P1', 'OC="D:/a b/onecrew.exe"; "$OC" plan amend P1'):
            self.assertFalse(hook_cli.names_plan(line, 'P1'), line)
        self.assertTrue(hook_cli.names_plan('$oc = "D:/a b/onecrew.exe"; & $oc plan amend P1', 'P1', True))
        self.assertTrue(hook_cli.names_plan('$oc = "onecrew"; . $oc plan amend P1', 'P1', True))
        for line in ('$oc = "onecrew"; $oc plan amend P1', '& $oc verdict run --plan P1; $oc = "onecrew"','$oc = "onecrew"; $oc = "git"; & $oc verdict run --plan P1'):
            self.assertFalse(hook_cli.names_plan(line, 'P1', True), line)
        for line in ('OC=not-onecrew; $OC verdict run --plan P1', 'OC=/onecrew/git; $OC verdict run --plan P1', 'OC="echo onecrew"; $OC verdict run --plan P1',
                     'OC=onecrew; OC=git; $OC verdict run --plan P1', 'XOC=onecrew; $OC verdict run --plan P1'):
            self.assertFalse(hook_cli.names_plan(line, 'P1'), line)
        self.assertFalse(hook_cli.names_plan('$oc = "onecrew" + "-not"; & $oc verdict run --plan P1', 'P1', True))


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
