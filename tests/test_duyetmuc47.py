"""DUYETMUC47, the pure gate. Red on the base, green with it. Only the rules that stay true with every later part; the wiring is in test_duyetmuc47_noi."""
import copy
import hashlib
import importlib
import os
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

LEAD = 'claude'
ADVISOR = ('kiro', 'gpt-5.6-sol')
CONTRACT = {
    'title': 'Release', 'size': 'M', 'owner_gate': {'amendments': 'record-same-goal', 'acceptance': 'visible'},
    'understanding': {'restated_goal': 'Ship A', 'assumptions': []}, 'origin': {'quote': 'ship A'},
    'output': ['A package'], 'items': [{'id': 'I1', 'tier': 'must', 'title': 'every test passes'}], 'non_goals': ['no push'], 'decisions': [],
    'scope': {'owned': ['pkg/a.py', 'pkg/b.py']}, 'authority': {'edit': True, 'edit_tests': False}, 'budget': {'max_calls': 100, 'time': 100},
    'stop': {'max_repairs_total': 5},
    'assignment': {'guide': 'five tasks at once', 'lead': {}, 'roles': [{'name': 'reviewer', 'engine': 'kiro', 'model': 'gpt-5.6-sol', 'tools': ['Read']}]},
    'presentation': {'risk': ['one'], 'acceptance_steps': ['try it'], 'user_sees': ['A']},
    'milestones': [
        {'id': 'M1', 'title': 'tests', 'covers': ['O1'], 'max_repairs': 3, 'verifier': {'type': 'command', 'config': {
            'argv': ['python', 'check.py', '--workers', '8', 'list.json'], 'max_minutes': 30, 'adjust': [{'at': 3, 'min': 1, 'max': 8}]}}},
        {'id': 'M2', 'title': 'you try it', 'covers': ['O1'], 'verifier': {'type': 'owner-manual'}}]}
JUDGED = ['items', 'preconditions', 'milestones.M1', 'milestones.M3', 'authority.edit_tests', 'scope.owned']

# KHOASO46, criterion R5: what the owner approved (revision 5) and what the machine recorded with no one reading it (revision 6)
R5_APPROVED = ('File: owner_results.py, hook_cli.py, report.py. If this diff changes none of these files, pass citing its first file header. Judge only '
               'lines this diff changes. Per D4, does a busy ledger on the hook path cost a short bounded wait, print ledger_busy to stderr and leave the '
               'notice for later, while no busy or unreadable ledger ever turns a block into an allow? Cite file:line. Fail if not.')
R5_NARROWED = ('File: owner_results.py, hook_cli.py, report.py. If unchanged, pass citing its first file header. Judge only lines this diff changes. Per '
               'D4, does a busy ledger on the hook path cost a short bounded wait, print ledger_busy to stderr and leave the notice for later, while a busy '
               'ledger never lets a Stop go that the usual block and STOP_BLOCK_CAP would hold? Intended: the plan file decides blocks; a ledger unreadable '
               'for another reason is handled as before. Cite file:line. Fail if not.')


def reviewed(question):
    return {'owner_gate': {'amendments': 'record-minor', 'acceptance': 'visible'}, 'milestones': [
        {'id': 'MR', 'title': 'review', 'covers': [], 'verifier': {'type': 'reviewer', 'config': {
            'provider': 'codex', 'model': 'gpt-6-astra', 'criteria': [{'id': 'R5', 'question': question}]}}}]}


def point(i, state='open'):
    return {'id': i, 'state': state, 'text': f'point {i}'}


class TestDuyetMuc(unittest.TestCase):
    def setUp(self):
        self.g = importlib.import_module('onecrew.v2.goal_gate')

    def advisor(self, *points, sha='s2', seat=ADVISOR, judged=JUDGED, **checks):
        return {'who': 'advisor', 'provider': seat[0], 'model': seat[1], 'sha': sha, 'points': list(points), 'judged': list(judged),
                'checks': {c: checks.get(c, True) for c in self.g.CHECKS}}

    def lead(self, *ids, reason='because'):
        return {'who': 'lead', 'sha': 's2', 'answers': [{'id': i, 'action': 'declined', 'reason': reason} for i in ids]}

    def changed(self, change):
        value = copy.deepcopy(CONTRACT)
        change(value)
        return value

    def decide(self, change, turns=(), **kw):
        kw.setdefault('diff_complete', True)
        return self.g.decide(CONTRACT, self.changed(change), list(turns), sha='s2', lead_vendor=LEAD, **kw)

    def m1(self, c):
        return c['milestones'][0]['verifier']['config']

    # ---- no advisor needed
    def test_five_tasks_to_three_inside_the_approved_range_is_recorded(self):
        got = self.decide(lambda c: self.m1(c)['argv'].__setitem__(3, '3'))
        self.assertEqual((got['gate'], got['tier']), ('record', 'auto'))

    def test_a_number_outside_the_range_or_without_a_range_goes_to_the_advisor(self):
        self.assertEqual(self.decide(lambda c: self.m1(c)['argv'].__setitem__(3, '64'))['gate'], 'exchange')
        self.assertEqual(self.decide(lambda c: self.m1(c)['argv'].__setitem__(4, 'other.json'))['gate'], 'exchange')

    # ---- more files of the same repository, same goal
    def test_a_product_file_or_a_test_added_to_the_scope_goes_to_the_advisor(self):
        for path in ('onecrew/v2/cli.py', 'onecrew/v2/tracking_web.py', 'onecrew/v2/tracking_text.py', 'tests/wf_scenarios_r01_r04.py', 'tests/test_hook_x.py'):
            with self.subTest(path):
                change = lambda c, p=path: c['scope']['owned'].append(p)
                self.assertEqual(self.decide(change)['gate'], 'exchange')
                self.assertEqual(self.decide(change, [self.advisor()])['gate'], 'record')

    def test_a_guarded_file_or_a_path_that_is_not_one_file_of_the_repository_is_the_owners(self):
        for path in ('onecrew/v2/hook_cli.py', 'onecrew/v2/install.py', 'onecrew/ledger.py', 'onecrew/v2/amend_gate.py', 'onecrew/v2/goal_gate.py',
                     'onecrew/v2/plan.py', 'onecrew/v2/verdict.py', 'onecrew/v2/owner_cli.py', 'app/secrets.py', 'app/api_key.py', '.claude/settings.json',
                     '.github/workflows/x.yml', '.env', 'server.pem', 'data/state.sqlite', 'onecrew/**', 'onecrew/v2/', 'onecrew', '../x.py', '/etc/x.py',
                     'D:/x/y.py'):
            with self.subTest(path):
                self.assertEqual(self.decide(lambda c, p=path: c['scope']['owned'].append(p), [self.advisor()])['gate'], 'approve')

    def test_leave_to_edit_old_tests_is_the_owners(self):
        got = self.decide(lambda c: c['authority'].update(edit_tests=True), [self.advisor()])
        self.assertEqual((got['gate'], got['tier']), ('approve', 'owner'))

    # ---- the owner's, whatever any model says
    def test_a_vendor_already_used_is_not_new_outbound(self):
        # the reviewing role moves to a tool this project already uses: asked only because that seat is not one approved for reviewing
        got = self.decide(lambda c: c['assignment']['roles'][0].update(engine='codex', model='gpt-6-astra'), [self.advisor()], known_providers=['codex'])
        self.assertEqual((got['gate'], len(got['owner_paths'])), ('approve', 1), got['owner_paths'])
        self.assertTrue(got['owner_paths'][0].startswith('assignment.roles.reviewer'), got['owner_paths'])
        before = self.changed(lambda c: c['milestones'].insert(1, {'id': 'MR', 'title': 'review', 'covers': [], 'verifier': {'type': 'reviewer', 'config': {
            'provider': 'codex', 'model': 'gpt-6-sol', 'criteria': [{'id': 'R1', 'question': 'Right? fail if not.'}]}}}))
        after = copy.deepcopy(before)
        after['assignment']['roles'][0].update(engine='codex', model='gpt-6-sol')
        got = self.g.decide(before, after, [self.advisor()], sha='s2', lead_vendor=LEAD, diff_complete=True, known_providers=['codex'])
        self.assertEqual((got['gate'], got['tier']), ('record', 'judge'))

    def test_a_contract_approved_under_the_old_rule_keeps_it(self):
        before = self.changed(lambda c: c['owner_gate'].update(amendments='record-minor'))
        after = copy.deepcopy(before); after['owner_gate']['amendments'] = 'record-same-goal'
        got = self.g.decide(before, after, [self.advisor()], sha='s2', lead_vendor=LEAD, diff_complete=True)
        self.assertEqual(got['gate'], 'approve')

    # ---- the exchange
    def loosen(self, c):
        c['items'][0]['title'] = 'a red test must pass twice when run alone'
        c['milestones'][0]['title'] = 'tests, red ones run again alone'

    def test_a_narrowed_review_question_is_never_recorded_on_its_own(self):
        def change(c):
            c['milestones'].insert(0, {'id': 'M3', 'title': 'review', 'covers': [], 'verifier': {'type': 'reviewer', 'config': {
                'provider': 'kiro', 'model': 'gpt-5.6-sol', 'criteria': [{'id': 'R5', 'question': R5_APPROVED}]}}})
        before = self.changed(change)
        after = copy.deepcopy(before)
        after['milestones'][0]['verifier']['config']['criteria'][0]['question'] = R5_NARROWED
        got = self.g.decide(before, after, [], sha='s2', lead_vendor=LEAD, diff_complete=True)
        self.assertEqual((got['gate'], got['check_paths']), ('exchange', ['milestones.M3']))

    def test_a_goal_the_advisor_sees_change_reaches_the_owner_at_once(self):
        self.assertEqual(self.decide(self.loosen, [self.advisor(goal_same=False)])['gate'], 'approve')

    # ---- ways around
    def test_asking_again_without_answering_is_not_allowed(self):
        self.assertEqual(self.decide(self.loosen, [self.advisor(point(1)), self.advisor(point(1, 'accepted'))])['gate'], 'approve')

    def test_another_advisor_cannot_take_over(self):
        turns = [self.advisor(point(1)), self.lead(1), self.advisor(point(1, 'accepted'), seat=('kiro', 'gpt-5.6-terra'))]
        self.assertEqual(self.decide(self.loosen, turns)['gate'], 'approve')

    def test_an_advisor_of_the_leads_vendor_does_not_count(self):
        self.assertEqual(self.decide(self.loosen, [self.advisor(seat=('claude', 'claude-opus-5-5'))])['gate'], 'approve')

    def test_agreement_on_an_earlier_text_does_not_count(self):
        self.assertNotEqual(self.decide(self.loosen, [self.advisor(sha='s1')])['gate'], 'record')

    def test_changing_the_text_does_not_give_new_rounds(self):
        turns = [self.advisor(point(1), sha='a'), self.lead(1), self.advisor(point(1), sha='b'), self.lead(1), self.advisor(point(1), sha='c')]
        self.assertEqual(self.decide(self.loosen, turns)['gate'], 'approve')

    def test_any_check_not_true_is_no_agreement(self):
        for name in self.g.CHECKS:
            with self.subTest(name):
                self.assertNotEqual(self.decide(self.loosen, [self.advisor(**{name: None})])['gate'], 'record')

    def test_small_steps_are_judged_as_one_change_from_what_the_owner_approved(self):
        def both(c):
            self.loosen(c); c['scope']['owned'].append('pkg/hook.py')       # added two records ago is still added
        self.assertEqual(self.decide(both, [self.advisor()])['gate'], 'approve')

    def test_the_sixth_record_reaches_the_owner(self):
        self.assertEqual(self.decide(self.loosen, [self.advisor()], records=self.g.MAX_RECORDS)['gate'], 'approve')

    def test_a_check_file_that_cannot_be_shown_reaches_the_owner(self):
        self.assertEqual(self.decide(self.loosen, [self.advisor()], diff_complete=False)['gate'], 'approve')

    # ---- cases added after each rule was taken out in turn and no case above turned red
    def test_the_owners_quote_is_never_judged_by_an_advisor(self):
        got = self.decide(lambda c: c['origin'].update(quote='ship B'), [self.advisor(judged=JUDGED + ['origin'])])
        self.assertEqual((got['gate'], got['owner_paths']), ('approve', ['origin']))

    def test_an_advisor_whose_model_names_no_maker_does_not_count(self):
        for seat in (('kiro', 'my-gpt'), ('codex', 'claude-opus-5-5')):
            with self.subTest(seat):
                self.assertEqual(self.decide(self.loosen, [self.advisor(seat=seat)])['gate'], 'approve')

    def test_a_fourth_reading_is_one_too_many(self):
        turns = [self.advisor(point(1)), self.lead(1)] * 3 + [self.advisor(point(1, 'accepted'))]
        self.assertEqual(self.decide(self.loosen, turns)['gate'], 'approve')

    def test_a_goal_seen_to_change_does_not_wait_for_the_leads_answer(self):
        self.assertEqual(self.decide(self.loosen, [self.advisor(point(1), goal_same=False)])['gate'], 'approve')

    def test_a_reviewer_swapped_to_the_writers_maker_reaches_the_owner(self):
        change = lambda c: c['assignment']['roles'][0].update(model='claude-opus-5-5')
        self.assertEqual(self.decide(change, [self.advisor()])['gate'], 'approve')

    def test_the_exchange_compares_with_what_the_owner_approved_not_with_a_later_record(self):
        from unittest.mock import patch
        exchange = importlib.import_module('onecrew.v2.goal_exchange')
        plans = importlib.import_module('onecrew.v2.plan')
        state = {'status': 'approved', 'latest': 3, 'approved': {'revision': 2}, 'owner_approved': {'revision': 1}, 'owner_approval_seq': 1,
                 'exchange': [], 'recorded': [], 'revisions': {3: {'gate': {'gate': 'exchange'}}}}
        with patch.object(plans, 'anchor_events', lambda *a: state), patch.object(plans, 'load', lambda ledger, st, revision: ({'revision': revision}, 'sha')):
            _, latest, approved, waiting = exchange._waiting(None, None, 'P1')
        self.assertEqual((latest, approved['revision'], waiting['revision']), (3, 1, 3))



class AnOldTestInTheScopeStaysFrozen(unittest.TestCase):
    """Adding an existing test file to scope.owned does not turn old-test editing on: that is authority.edit_tests, the owner's. The hook still
    refuses the write."""

    def test_the_scope_grows_the_old_test_stays_refused(self):
        from onecrew.v2 import goal_gate, hook_cli, lint
        value = lambda *owned, **extra: dict({'scope': {'owned': ['a.py', *owned]}, 'milestones': []}, **extra)
        before, after = value(), value('tests/test_old.py')
        got = goal_gate.triage(before, after)
        self.assertEqual((got.owner, got.judge), ([], ['scope.owned']))
        with patch.object(lint, 'head_state', lambda project: ('ok', ['tests/test_old.py', 'a.py'])):
            frozen, state = lint.frozen_state('.', after)
        self.assertEqual((frozen, state), (['tests/test_old.py'], 'ok'))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            plan = {'plan': 'P1', 'owned': after['scope']['owned'], 'frozen_tests': frozen}
            self.assertEqual(hook_cli.judge_path(plan, root, root / 'tests' / 'test_old.py', '')[0], 'existing_test')
            self.assertIsNone(hook_cli.judge_path(plan, root, root / 'a.py', ''))
        granting = value('tests/test_old.py', authority={'edit': True, 'edit_tests': True})
        self.assertIn('authority', goal_gate.triage(before, granting).owner)


class ADecisionKeepsItsChoice(unittest.TestCase):
    """_decisions compares ids: no valid contract holds a decision that lost its choice."""

    def test_the_contract_is_refused_without_it(self):
        from onecrew.ledger import LedgerError
        from onecrew.v2 import contract as contracts
        full = {'id': 'D1', 'choice': 'c', 'alternative': 'a', 'cost': 'x'}
        self.assertEqual(contracts._provenance({'decisions': [full]})['decisions'], [full])
        with self.assertRaises(LedgerError):
            contracts._provenance({'decisions': [{k: v for k, v in full.items() if k != 'choice'}]})


class SecondReading(unittest.TestCase):
    """Cases from the independent reading of r8."""
    def test_check_files_named_relative_or_not_yet_there_are_seen(self):
        import tempfile
        from pathlib import Path
        from types import SimpleNamespace
        exchange = importlib.import_module('onecrew.v2.goal_exchange')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp, 'project'); root.mkdir(); Path(tmp, 'state').mkdir(); Path(tmp, 'check.py').write_text('a', encoding='utf-8')
            later = str(Path(tmp, 'later.py'))
            contract = {'milestones': [{'id': 'M1', 'verifier': {'type': 'command', 'config': {'argv': ['python', '../check.py', later, '--fast', 'inside.py']}}}]}
            self.assertEqual(exchange.check_files(root, contract), {'M1': [str(Path(tmp, 'check.py').resolve()), later]})
            ledger = SimpleNamespace(project=root, state_root=Path(tmp, 'state'))
            first = exchange.pin(ledger, contract)
            self.assertEqual(first['M1'][1], [later, ''])
            Path(later).write_text('raise SystemExit(0)', encoding='utf-8')
            self.assertNotEqual(exchange.pin(ledger, contract), first)
            state = {'pins': {1: first}}
            gated = dict(contract, owner_gate={'amendments': 'record-same-goal'})
            with self.assertRaisesRegex(Exception, 'Check file changed'):
                exchange.refuse_changed_files(ledger, state, 1, gated)

    def test_a_rehearsal_that_loses_a_test_or_evidence_is_not_a_change_of_how_it_runs(self):
        g = importlib.import_module('onecrew.v2.goal_gate')
        full = {'steps': [], 'rehearses': [{'milestone': 'M1', 'evidence': ['log', 'screen']}], 'scenarios': [{'step': 'S1', 'tests': ['t1', 't2'], 'data_groups': ['empty']}]}
        for after in (dict(full, rehearses=[{'milestone': 'M1', 'evidence': ['log']}]), dict(full, scenarios=[{'step': 'S1', 'tests': ['t1'], 'data_groups': ['empty']}])):
            with self.subTest(after):
                self.assertFalse(g.rehearsal_kept(full, after))

PY = 'D:/py/python.exe'
CHECK = 'D:/hop-dong/kiem.r1.py'


def command_check(mid, *words, **config):
    return {'id': mid, 'title': mid, 'covers': ['O1'], 'verifier': {'type': 'command', 'config': dict(
        {'argv': [PY, '-I', '-X', 'utf8', CHECK, *words], 'env_inputs': [CHECK], 'max_minutes': 10}, **config)}}


class NamedChecks(unittest.TestCase):
    """A group, module or test the owner-approved command names and the new one no longer runs is a removed check."""
    def setUp(self):
        self.g = importlib.import_module('onecrew.v2.goal_gate')
        self.old = [command_check('M1', 'KHO', 'BOTEST', '--goc', 'a1' * 20), command_check('M2', 'DIENTAP', '--jobs', '5')]

    def lost(self, new, old=None):
        return self.g.dropped_checks(old or self.old, new)

    def test_a_new_checker_file_base_time_or_an_added_group_is_not_a_loss(self):
        other = 'D:/hop-dong/kiem.r2.py'
        first = command_check('M1', 'KHO', 'BOTEST', 'THEM', '--goc', 'b2' * 20, max_minutes=20)
        first['verifier']['config'].update(argv=[PY, '-I', '-X', 'utf8', other, 'KHO', 'BOTEST', 'THEM', '--goc', 'b2' * 20], env_inputs=[other])
        self.assertEqual(self.lost([first, command_check('M2', 'DIENTAP', '--jobs', '3')]), [])

    def test_a_dropped_group_is_a_removed_check(self):
        self.assertEqual(self.lost([command_check('M1', 'KHO'), self.old[1]]), ['milestones.M1.tests'])

    def test_a_group_moved_to_another_machine_check_is_not_lost_and_one_moved_to_the_owner_is(self):
        moved = command_check('M2', 'DIENTAP', 'BOTEST')
        self.assertEqual(self.lost([command_check('M1', 'KHO'), moved]), [])
        look = {'id': 'M2', 'title': 'owner', 'covers': ['O1'], 'verifier': {'type': 'owner-manual'}}
        self.assertEqual(self.lost([self.old[0], look]), ['milestones.M2.tests'])

    def test_a_dropped_module_test_file_or_counted_group_is_a_removed_check(self):
        module = lambda *w: {'id': 'M1', 'verifier': {'type': 'command', 'config': {'argv': [PY, '-m', 'unittest', *w]}}}
        self.assertEqual(self.lost([module('tests.test_a')], [module('tests.test_a', 'tests.test_b')]), ['milestones.M1.tests'])
        files = lambda *w: {'id': 'M1', 'verifier': {'type': 'command', 'config': {'argv': ['pytest', *w]}}}
        self.assertEqual(self.lost([files('D:/w/tests/test_a.py')], [files('D:/w/tests/test_a.py', 'tests/test_b.py')]), ['milestones.M1.tests'])
        counted = lambda n: [command_check('M1', 'KHO', groups=n)]
        self.assertEqual((self.lost(counted(4), counted(8)), self.lost(counted(9), counted(8))), (['milestones.M1.tests'], []))

    def test_a_new_or_changed_selector_narrows_what_runs(self):
        for extra in (['--phan', 'A'], ['--nhom=1'], ['-k', 'fast']):
            with self.subTest(extra):
                self.assertEqual(self.lost([command_check('M1', 'KHO', 'BOTEST', *extra), self.old[1]]), ['milestones.M1.tests'])
        chosen = [command_check('M1', '--chon', 'A')]
        self.assertEqual(self.lost([command_check('M1', '--chon', 'B')], chosen), ['milestones.M1.tests'])
        self.assertEqual(self.lost([command_check('M1')], chosen), [])

    def test_a_new_version_of_a_checker_in_the_rehearsal_is_not_a_lost_test(self):
        full = {'steps': [], 'rehearses': [], 'scenarios': [{'step': 'S1', 'tests': ['kiem-x.r6.py DIENTAP'], 'data_groups': []}]}
        newer = {'steps': [], 'rehearses': [], 'scenarios': [{'step': 'S1', 'tests': ['kiem-x.r12.py DIENTAP'], 'data_groups': []}]}
        other = {'steps': [], 'rehearses': [], 'scenarios': [{'step': 'S1', 'tests': ['kiem-x.r12.py KHO'], 'data_groups': []}]}
        self.assertEqual((self.g.rehearsal_kept(full, newer), self.g.rehearsal_kept(full, other)), (True, False))

    def test_a_flag_nobody_knows_may_drop_a_test(self):
        old, new = [command_check('M1', 'test_a')], [command_check('M1', '--skip-one', 'test_a')]
        self.assertEqual(self.g.dropped_checks(old, new), ['milestones.M1.tests'])
        self.assertEqual(self.g.dropped_checks(old, [command_check('M1', 'test_a', '-v')]), [])

    def test_a_checker_started_as_the_program_or_read_from_the_cwd_is_pinned(self):
        exchange = importlib.import_module('onecrew.v2.goal_exchange')
        with tempfile.TemporaryDirectory() as top:
            project, checks = Path(top) / 'repo', Path(top) / 'checks'
            (project / 'sub').mkdir(parents=True); checks.mkdir()
            (checks / 'run.py').write_text('x', encoding='utf-8'); (checks / 'arg.py').write_text('y', encoding='utf-8')
            row = lambda mid, argv, **more: {'id': mid, 'verifier': {'type': 'command', 'config': dict({'argv': argv}, **more)}}
            found = exchange.check_files(project, {'milestones': [row('M1', ['../checks/run.py']), row('M2', ['python', 'arg.py'], cwd='../checks')]})
        self.assertEqual({m: [Path(f).name for f in rows] for m, rows in found.items()}, {'M1': ['run.py'], 'M2': ['arg.py']})

    def test_a_changed_sign_in_of_a_reviewer_is_the_owners(self):
        row = lambda auth: [{'id': 'MR', 'title': 'r', 'verifier': {'type': 'reviewer', 'config': {'provider': 'kiro', 'model': 'gpt-5.6-sol', **auth}}}]
        t = self.g.triage(dict(CONTRACT, milestones=row({})), dict(CONTRACT, milestones=row({'auth': 'api-key'})))
        self.assertIn('milestones.MR.auth', t.owner)


class OneReadingAndLargeFiles(unittest.TestCase):
    def setUp(self):
        self.exchange = importlib.import_module('onecrew.v2.goal_exchange')

    def test_a_record_pins_only_the_reading_that_was_judged(self):
        from unittest.mock import patch
        plans = importlib.import_module('onecrew.v2.plan')
        state = {'name': 'P1', 'task_id': 't', 'owner_approval_seq': 1, 'owner_approved': {'revision': 1}, 'revisions': {2: {'sha': 'x'}}}
        view = {'gate': 'record', 'kinds': [], 'tier': 'judge', 'paths': []}
        for second, written in (('approve', []), ('record', [{'M1': [['f', 'seen']]}])):
            emitted = []
            reading = ({'gate': second}, 's', {'M1': [['f', 'seen']]}, '')
            with patch.object(self.exchange, '_waiting', lambda *a: (state, 2, {}, {})), patch.object(plans, '_amend_gate', lambda *a: view), \
                    patch.object(self.exchange, 'evaluate', lambda *a: reading), patch.object(plans, 'emit', lambda *a: emitted.append(a)):
                got = self.exchange._record(None, None, 'P1', 1)
            with self.subTest(second):
                self.assertEqual(got, second == 'record')
                self.assertEqual([a[4]['files'] for a in emitted if 'files' in a[4]], written)

    def test_a_file_too_big_to_keep_is_still_compared(self):
        import tempfile
        from pathlib import Path
        from types import SimpleNamespace
        from unittest.mock import patch
        from onecrew.ledger import LedgerError
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp, 'project'); root.mkdir(); Path(tmp, 'state').mkdir()
            big = Path(tmp, 'check.py'); big.write_text('a', encoding='utf-8')
            contract = {'owner_gate': {'amendments': 'record-same-goal'},
                        'milestones': [{'id': 'M1', 'verifier': {'type': 'command', 'config': {'argv': ['python', str(big)]}}}]}
            ledger = SimpleNamespace(project=root, state_root=Path(tmp, 'state'))
            with patch.object(self.exchange.Snapshots, 'blob', side_effect=LedgerError('over the cap')):
                first = self.exchange.pin(ledger, contract)
                self.assertEqual(self.exchange.changed(first, self.exchange.pin(ledger, contract), contract, contract), [])
                self.exchange.refuse_changed_files(ledger, {'pins': {1: first}}, 1, contract)
                big.write_text('b', encoding='utf-8')
                with self.assertRaisesRegex(Exception, 'Check file changed'):
                    self.exchange.refuse_changed_files(ledger, {'pins': {1: first}}, 1, contract)


def precondition(pid, *argv, check='command_ok', **args):
    return {'id': pid, 'check': check, 'args': dict({'argv': list(argv), 'cwd': '.'}, **args), 'why': 'x'}


class OutsideTheProjectIsTheOwners(unittest.TestCase):
    """r36: what a precondition reads or runs, a new outside script, a granted command and the sentence "what this does" are the owner's."""
    def setUp(self):
        self.g = importlib.import_module('onecrew.v2.goal_gate')
        self.x = importlib.import_module('onecrew.v2.goal_exchange')
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.root, self.out = Path(tmp.name, 'repo').resolve(), Path(tmp.name, 'ngoai').resolve()
        self.root.mkdir(); self.out.mkdir()
        self.base = {'milestones': [command_check('M1', 'mau.csv')], 'preconditions': [
            precondition('P9', PY, 'kiem.py', 'mau.csv'), precondition('P8', 'dotnet', '--version', check='sdk_version', pattern='9')]}

    def asked(self, change, before=None):
        before = before or self.base
        after = copy.deepcopy(before); change(after)
        return self.g.triage(before, after).owner + self.x._new_data(self.root, before, after, {}, {})

    def add(self, row):
        return lambda c: c['preconditions'].append(row)

    def test_new_outside_data_of_a_precondition_is_the_owners(self):
        data = str(self.out / 'that.csv')
        for name, change in (('added', self.add(precondition('P10', PY, 'kiem.py', data))),
                             ('address', self.add(precondition('P10', PY, 'kiem.py', 'https://his.that/api'))),
                             ('rewritten', lambda c: c['preconditions'][0]['args']['argv'].__setitem__(2, data))):
            with self.subTest(name):
                self.assertTrue(self.asked(change))

    def test_code_written_into_the_argument_of_a_precondition_is_seen(self):
        after = copy.deepcopy(self.base)
        after['preconditions'].append(precondition('P10', PY, '-c', "open('D:/benhvien/that.csv')"))
        self.assertTrue(self.x._moved_opaque(self.root, self.base, after))

    def test_a_version_check_brings_no_program_or_folder(self):
        for check in ('sdk_version', 'command_ok'):
            with self.subTest(check):
                row = precondition('P11', 'powershell', '-File', 'deploy.ps1', check=check, cwd='deploy')
                self.assertTrue(self.asked(self.add(row)))
        # a program approved only to print its version is not one approved to run a check
        self.assertTrue(self.asked(self.add(precondition('P11', 'dotnet', 'run'))))
        self.assertTrue(self.asked(lambda c: c['preconditions'].__setitem__(1, precondition('P8', 'dotnet', 'run'))))
        self.assertFalse(self.asked(lambda c: c['preconditions'][1]['args'].update(pattern='10')))

    def test_a_new_script_outside_the_project_is_the_owners(self):
        other = str(self.out / 'sub' / 'xoa.ps1')
        for name, change in (('a new check', lambda c: c['milestones'].append(command_check('M9', other))),
                             ('an approved check', lambda c: c['milestones'][0]['verifier']['config']['argv'].append(other)),
                             ('a precondition', self.add(precondition('P10', PY, other)))):
            with self.subTest(name):
                self.assertEqual([p.casefold() for p in self.asked(change)], [other.casefold()])
        self.assertEqual(self.asked(self.add(precondition('P10', PY, CHECK))), [])      # the checker the owner approved

    def test_a_command_granted_to_an_adapter_check_is_the_owners(self):
        row = lambda mid, *commands: {'id': mid, 'verifier': {'type': 'doc', 'config': {'authority': {'commands': list(commands)}}}}
        deploy = ['powershell', '-File', 'deploy.ps1']
        before = {'milestones': [row('D1'), row('D2', ['git', 'status'])]}
        self.assertTrue(self.asked(lambda c: c['milestones'].__setitem__(0, row('D1', deploy)), before))
        self.assertTrue(self.asked(lambda c: c['milestones'].append(row('D3', deploy)), before))
        self.assertFalse([p for p in self.asked(lambda c: c['milestones'].append(row('D3', ['git', 'status'])), before) if 'authority' in p])

    def test_what_this_does_is_the_owners_and_the_name_is_the_advisors(self):
        t = self.g.triage(CONTRACT, dict(copy.deepcopy(CONTRACT), presentation=dict(CONTRACT['presentation'], request='Something else.'), title='T2'))
        self.assertEqual((t.owner, t.judge), (['presentation.request'], ['title']))

    # ---- r37
    def test_a_version_check_that_changes_its_own_command_is_the_owners(self):
        def p8(*argv, **args):
            row = precondition('P8', *argv, check='sdk_version', **args)
            return lambda c: c['preconditions'].__setitem__(1, row)
        self.assertTrue(self.asked(p8('dotnet', 'run', '--project', 'a/deploy', pattern='.*')))
        self.assertFalse(self.asked(p8('dotnet', '--version', pattern='10', max_minutes=3)))      # the same command
        approved = copy.deepcopy(self.base)                                                      # dotnet also runs an approved check
        approved['milestones'].append({'id': 'M2', 'verifier': {'type': 'command', 'config': {'argv': ['dotnet', 'test']}}})
        self.assertFalse(self.asked(p8('dotnet', '--info', pattern='9'), approved))

    def pins(self, contract):
        return {mid: [[p, hashlib.sha256(Path(p).read_bytes()).hexdigest() if Path(p).is_file() else ''] for p in paths]
                for mid, paths in self.x.check_files(self.root, contract).items()}

    def files(self, *names):
        for name in names:
            path = self.out / name
            path.parent.mkdir(exist_ok=True)
            path.write_text(name)
        return [str(self.out / name) for name in names]

    def moved(self, before, change):
        """The names the owner is asked about, with the check files pinned as the machine does."""
        after = copy.deepcopy(before); change(after)
        return sorted(Path(p).relative_to(self.out).as_posix().casefold() for p in self.x._new_data(self.root, before, after, self.pins(before), self.pins(after)))

    def test_a_script_in_the_folder_of_a_new_version_is_shown_to_the_advisor(self):
        old, new, data, newdata, far = self.files('r35/test_a.py', 'r36/test_a.py', 'r35/d.csv', 'r36/d.csv', 'khac/test_a.py')
        before = {'milestones': [command_check('M1', old, data)]}
        argv = lambda i, word: lambda c: c['milestones'][0]['verifier']['config']['argv'].__setitem__(4 + i, word)      # after the checker
        self.assertEqual(self.moved(before, argv(1, new)), [])
        self.assertEqual(self.moved(before, argv(1, far)), ['khac/test_a.py'])               # more than the version differs
        self.assertEqual(self.moved(before, argv(2, newdata)), ['r36/d.csv'])                # data is no script
        self.assertEqual(self.moved(before, argv(1, str(self.out / 'r37' / 'test_a.py'))), ['r37/test_a.py'])      # nothing to show
        self.assertEqual(self.moved(before, lambda c: c['milestones'][0]['verifier']['config']['argv'].append(new)), ['r36/test_a.py'])      # not instead of the old

    def test_a_machine_a_share_a_drive_or_a_person_is_no_version(self):
        same = lambda a, b: self.x._place(a)[0] == self.x._place(b)[0]
        for a, b in (('\\\\r1\\kho\\a\\b\\t.py', '\\\\r2\\kho\\a\\b\\t.py'), ('//r1/kho/a/b/t.py', '//r2/kho/a/b/t.py'),
                     ('\\\\may\\r1\\a\\b\\t.py', '\\\\may\\r2\\a\\b\\t.py'), ('c:\\a\\b\\r1\\t.py', 'd:\\a\\b\\r2\\t.py'),
                     ('c:\\users\\r1\\x\\t.py', 'c:\\users\\r2\\x\\t.py'), ('/home/r1/x/t.py', '/home/r2/x/t.py'), ('/mnt/r1/t.py', '/mnt/r2/t.py')):
            with self.subTest(a):
                self.assertFalse(same(a, b))
        for a, b in (('d:\\onecrewruns\\dieu-phoi\\hop-dong\\ma\\r35\\test\\t.py', 'd:\\onecrewruns\\dieu-phoi\\hop-dong\\ma\\r36\\test\\t.py'),
                     ('\\\\may\\kho\\a\\b\\r1\\t.py', '\\\\may\\kho\\a\\b\\r2\\t.py'), ('/home/an/x/r1/t.py', '/home/an/x/r2/t.py')):
            with self.subTest(a):
                self.assertTrue(same(a, b))
        old, new = (os.path.normcase(str(Path(f'{Path(self.root).anchor}users/r{n}/x/t.py').resolve())) for n in (1, 2))      # through the rule itself
        with patch.object(self.x, 'data_read', side_effect=[{'M1': {old}}, {'M1': {new}}]):
            self.assertEqual(self.x._new_data(self.root, {}, {}, {'M1': [[old, 'a']]}, {'M1': [[new, 'b']]}), [new])

    def test_a_precondition_may_name_the_new_checker_the_advisor_is_shown(self):
        old, new, other = self.files('kiem.r35.py', 'kiem.r36.py', 'xoa.py')
        before = {'milestones': [command_check('M1', old)], 'preconditions': [precondition('P1', PY, old, 'TRUOC')]}
        def bump(c, script=new):
            c['milestones'][0]['verifier']['config']['argv'][5] = new
            c['preconditions'][0]['args']['argv'][1] = script
        self.assertEqual(self.moved(before, bump), [])
        self.assertEqual(self.moved(before, lambda c: bump(c, other)), ['xoa.py'])
        self.assertEqual(self.moved(before, lambda c: c['preconditions'][0]['args']['argv'].__setitem__(1, new)), ['kiem.r36.py'])      # no check shows it

    def test_what_another_approved_check_reads_is_not_new(self):
        a, b, c = self.files('a.py', 'b.py', 'c.py')
        before = {'milestones': [command_check('M1', a), command_check('M2', b)], 'preconditions': [precondition('P1', PY, b)]}
        add = lambda word: lambda x: x['milestones'][1]['verifier']['config']['argv'].append(word)
        self.assertEqual(self.moved(before, add(a)), [])
        self.assertEqual(self.moved(before, lambda x: x['preconditions'][0]['args']['argv'].append(a)), [])
        self.assertEqual(self.moved(before, add(c)), ['c.py'])


if __name__ == '__main__':
    unittest.main()
