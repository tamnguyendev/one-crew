"""DUYETMUC47C, pure rules: which verdict uses up no repair round, and that neither the code under test nor a lead can claim it."""
import ast
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from onecrew.snapshots import Snapshots
from onecrew.v2 import goal_exchange, plan as plans, report, verdict
from onecrew.v2 import repair_charge as r

NONCE = 'ab' * 16


def out(*lines):
    return ''.join(line + '\n' for line in lines).encode()


def line(k, word='PASS', nonce=NONCE):
    return f'ONECREW-GROUP {nonce} {k} {word}'


def run(raw, **over):
    """The machine's receipt of a command check that ran out of time and printed `raw`."""
    base = {'kind': 'command-receipt', 'timed_out': True, 'error': None, 'output_truncated': False, 'artifact_sha': 'a', 'artifact_sha_after': 'a',
            'groups': r.count(raw, NONCE, 8)}
    return dict(base, **over)


def review(**over):
    base = {'kind': 'reviewer-receipt', 'provider_error': 'quota_exhausted', 'answer': None, 'timed_out': False, 'artifact_sha': 'a',
            'artifact_sha_after': 'a', 'criteria': [{'id': 'R1', 'verdict': 'inconclusive'}]}
    return dict(base, **over)


def free(receipt, used=0, result='inconclusive'):
    return r.uncharged(result, receipt, used)


class Count(unittest.TestCase):
    def test_counts_each_group_once(self):
        self.assertEqual(r.count(out(line(1), line(1), line(2)), NONCE, 8), {'groups': 8, 'passed': [1, 2], 'failed': False, 'readable': True})

    def test_lines_the_code_under_test_can_write_do_not_count(self):
        got = r.count(out(line(1, nonce='00' * 16), 'ONECREW-GROUP 2 PASS', 'other output'), NONCE, 8)
        self.assertEqual((got['passed'], got['failed'], got['readable']), ([], False, True))


class TimeOut(unittest.TestCase):
    def test_a_hang_after_a_pass_is_free_twice(self):
        hang = run(out(line(1), line(2)))                    # code that hangs for ever looks the same: the ceiling is what stops it
        self.assertEqual(free(hang, 0), r.TIMEOUT_REASON)
        self.assertEqual(free(hang, 1), r.TIMEOUT_REASON)

    def test_the_third_time_is_charged(self):
        self.assertIsNone(free(run(out(line(1))), 2))         # the number the owner was told, not the name of the constant
        self.assertIsNone(free(review(), 2))

    def test_a_fail_before_the_time_limit_is_charged(self):
        self.assertIsNone(free(run(out(line(1), line(2, 'FAIL')))))
        self.assertIsNone(free(run(out(line(2, 'FAIL'), line(2)))))

    def test_cut_output_is_charged(self):
        self.assertIsNone(free(run(out(line(1)), output_truncated=True)))
        self.assertIsNone(free(run(out(line(1)) + line(2, 'FAIL')[:-2].encode())))       # stops inside a line
        self.assertIsNone(free(run(out(line(1), 'half a line ' + line(2, 'FAIL')))))      # other output glued before a FAIL
        self.assertIsNone(free(run(out(line(1), line(9, 'FAIL')))))                      # a group number that cannot be read

    def test_no_result_by_group_is_charged(self):
        self.assertIsNone(free(run(b'')))
        self.assertIsNone(free(run(out('running...'))))
        self.assertIsNone(free(run(out(line(1)), groups=None)))                          # a check that declares no groups

    def test_only_a_clean_time_out(self):
        good = out(line(1))
        self.assertIsNone(free(run(good), result='fail'))
        self.assertIsNone(free(run(good, timed_out=False)))
        self.assertIsNone(free(run(good, error='OSError: no memory')))
        self.assertIsNone(free(run(good, artifact_sha_after='b')))


class Quota(unittest.TestCase):
    def test_a_usage_limit_with_no_answer_is_free(self):
        self.assertEqual(free(review()), r.QUOTA_REASON)

    def test_any_answer_or_fail_is_charged(self):
        self.assertIsNone(free(review(answer='blob')))
        self.assertIsNone(free(review(criteria=[{'id': 'R1', 'verdict': 'fail'}])))

    def test_other_reviewer_troubles_are_charged(self):
        for error in ('timeout', 'provider_unavailable', 'invalid_response', 'credential_missing', None):
            self.assertIsNone(free(review(provider_error=error, timed_out=error == 'timeout')))


def verdict_row(revision, free_=False, milestone='M1', result='inconclusive'):
    row = {'revision': revision, 'milestone': milestone, 'result': result, 'artifact_sha': 's'}
    return dict(row, charged=False, uncharged=r.TIMEOUT_REASON) if free_ else row


def state(*verdicts, recorded=()):
    return {'owner_approved': {'revision': 2}, 'approved': {'revision': 2}, 'verdicts': list(verdicts), 'recorded': list(recorded), 'revisions': {}, 'stopped': {}}


class Ledger(unittest.TestCase):
    """What the plan state makes of the mark. No ledger: the state is the dictionary the reader of the ledger builds."""

    def mark(self, *verdicts):
        return r.mark('inconclusive', run(out(line(1))), state(*verdicts), 'M1', 3)

    def test_the_ceiling_counts_this_milestone_since_the_owner_approved(self):
        free_ = {'charged': False, 'uncharged': r.TIMEOUT_REASON}
        self.assertEqual(self.mark(), free_)
        self.assertEqual(self.mark(verdict_row(1, True), verdict_row(1, True)), free_)                  # before the approval
        self.assertEqual(self.mark(verdict_row(2, True, 'M2'), verdict_row(2, True, 'M2')), free_)      # another milestone
        self.assertEqual(self.mark(verdict_row(2, True), verdict_row(3, True)), {})                     # a record does not give rounds back

    def test_a_free_verdict_is_no_failure_and_stays_in_sight(self):
        contract = {'milestones': [{'id': 'M1', 'title': 't', 'mode': 'once', 'max_repairs': 3, 'verifier': {'type': 'command', 'config': {}}}]}
        record = {'revision': 3, 'owner_revision': 2}
        rows = [verdict_row(2, True), verdict_row(2), verdict_row(3, True), verdict_row(3)]
        view = plans.milestone_views(contract, state(*rows, recorded=[record]), 3)[0]
        self.assertEqual((view['failures'], view['repairs_left'], view['state']), (2, 1, 'failed'))
        self.assertEqual(view['uncharged'], [r.TIMEOUT_REASON] * 2)

    def test_a_free_verdict_is_no_step_of_being_stuck(self):
        st = state(verdict_row(2, True), verdict_row(2, True))
        self.assertEqual(verdict.stuck_streak(st, 2, 'M1', 's'), 1)

    def test_the_report_says_how_many_and_why(self):
        view = {'id': 'M1', 'title': 't', 'state': 'failed', 'failures': 0, 'max_repairs': 3, 'last_verdict': None, 'uncharged': [r.QUOTA_REASON]}
        page = ' '.join(' '.join(report._milestones({'contract': {}, 'views': [view]})).split())
        self.assertIn('1 lượt không tính (' + r.QUOTA_REASON + ')', page)


class Script(unittest.TestCase):
    def test_only_a_script_outside_the_repository_counts(self):
        script = os.path.abspath('chk.py')
        self.assertTrue(r.outside_script(['python', script], [script]))
        self.assertFalse(r.outside_script(['python', 'tests/chk.py'], [script]))
        self.assertFalse(r.outside_script(['python', script], []))
        for program in ('run.sh', './runner', 'tools/runner'):      # a script or program of the repository is what runs: it can forge the lines
            self.assertFalse(r.outside_script([program, script], [script]), program)
        self.assertTrue(r.outside_script([script], [script]))
        here = os.getcwd()
        self.assertTrue(r.own_program([os.path.join(here, 'bin', 'py'), script], [here]))
        self.assertFalse(r.own_program([os.path.join(os.path.dirname(here), 'py'), script], [here]))
        self.assertFalse(r.own_program(['python', script], [here]))



class AReviewNamedRoleWithNoToolList(unittest.TestCase):
    def test_its_move_to_an_unapproved_model_is_the_owners(self):
        from onecrew.v2 import goal_gate
        value = lambda model: {'assignment': {'roles': [{'name': 'reviewer', 'model': model}]}, 'milestones': []}
        self.assertEqual(goal_gate.reviewer_owner(value('gpt-6-astra'), value('gpt-6-mini')), ['assignment.roles.reviewer'])
        self.assertEqual(goal_gate.reviewer_owner(value('gpt-6-astra'), value('gpt-6-astra')), [])


ANSWER = json.dumps({'criteria': [{'id': 'R1', 'verdict': 'fail', 'evidence': [{'file': 'a.py', 'line': 1, 'note': 'broken'}]}]})
LIMIT = "You've hit your usage limit"


def stream(provider, answer):
    """(stdout, stderr, exit code) of a call of `provider` that hit its usage limit, after `answer` when one is given."""
    if provider == 'claude':
        body = {'type': 'result', 'is_error': True, 'result': LIMIT if answer is None else LIMIT + ' ' + answer}
        return json.dumps(body).encode(), b'', 1
    if provider == 'codex':
        rows = [] if answer is None else [{'type': 'item.completed', 'item': {'type': 'agent_message', 'text': answer}}]
        rows.append({'type': 'turn.failed', 'error': {'message': LIMIT}})
    else:
        rows = [] if answer is None else [{'type': 'update', 'data': {'update': {'sessionUpdate': 'agent_message_chunk',
                                                                               'content': {'type': 'text', 'text': answer}}}}]
        rows.append({'type': 'runError', 'data': {'errorType': 'x', 'message': LIMIT}})
    return '\n'.join(json.dumps(r) for r in rows).encode(), b'', 1


class AUsageLimitAfterAnAnswer(unittest.TestCase):
    """The three reviewers, through their own call paths: the error drops the answer from the result, the raw output still holds it."""

    def receipt(self, provider, answer):
        from onecrew.v2 import providers
        from onecrew.v2.verifiers import reviewer
        out, err, code = stream(provider, answer)
        with patch.object(providers, 'run_process', lambda *a, **k: (out, err, code, False, None)):
            if provider == 'claude':
                said, _, error, _, raw = reviewer.call('p', {'provider': 'claude', 'model': 'claude-opus-5-5', 'max_minutes': 1}, {}, '.', 1,
                                                       prepared=({}, ['claude'], None))
            else:
                said, _, error, _, raw = providers.call(provider, 'p', 'gpt-5.6-sol', {}, '.', 1, prefix=['x'])
        self.assertEqual((said, providers.error_kind(error)), ('', providers.QUOTA), error)
        blobs = {'raw': raw}
        return review(provider=provider, raw='raw', provider_error=providers.QUOTA), blobs

    def test_no_answer_is_free_and_an_incident_an_answer_is_neither(self):
        for provider in ('claude', 'codex', 'kiro'):
            for answer, quiet in ((None, True), (ANSWER, False)):
                with self.subTest(provider=provider, quiet=quiet), tempfile.TemporaryDirectory() as tmp:
                    receipt, blobs = self.receipt(provider, answer)
                    self.assertEqual(r.uncharged('inconclusive', receipt, 0, blobs.__getitem__) is not None, quiet)
                    snapshots = Snapshots(tmp)
                    receipt['raw'] = snapshots.blob(blobs['raw'])
                    row = {'revision': 1, 'milestone': 'MR', 'result': 'inconclusive', 'provider': provider, 'model': 'm',
                           'provider_error': providers_quota(), 'receipt': snapshots.blob(json.dumps(receipt).encode())}
                    contract = {'milestones': [{'id': 'MR', 'verifier': {'type': 'reviewer', 'config': {'provider': provider, 'model': 'm'}}}]}
                    state = {'owner_approved': {'revision': 1}, 'verdicts': [row]}
                    ledger = SimpleNamespace(state_root=tmp)
                    self.assertEqual(goal_exchange.incidents(ledger, state, contract), {'MR': 'quota'} if quiet else {})
        row = {'revision': 1, 'milestone': 'MR', 'result': 'inconclusive', 'provider': 'kiro', 'model': 'm', 'provider_error': providers_quota()}
        contract = {'milestones': [{'id': 'MR', 'verifier': {'type': 'reviewer', 'config': {'provider': 'kiro', 'model': 'm'}}}]}
        with tempfile.TemporaryDirectory() as tmp:      # no receipt to read: no proof that nothing was said
            self.assertEqual(goal_exchange.incidents(SimpleNamespace(state_root=tmp), {'owner_approved': {'revision': 1}, 'verdicts': [row]}, contract), {})


def providers_quota():
    from onecrew.v2 import providers
    return providers.QUOTA + ': x'


class ANewTierWithAMoneyCapRaisesNothing(unittest.TestCase):
    """A tier is a line of text to the lead: it names roles the block already has, a lead model (a dearer one is the owner's) and a cap that may
    not pass the block's. The ceiling a run is stopped at is the block's max_usd, whatever the tiers say."""

    def block(self, tiers=None, **extra):
        from onecrew.v2 import assignment
        value = {'guide': 'g', 'roles': [{'name': 'reader', 'description': 'd', 'prompt': 'p', 'tools': ['Read'], 'model': 'claude-haiku-5-5'}],
                 'lead': {'model': 'claude-sonnet-5-5'}, **extra}
        return assignment.normalize(dict(value, **({'tiers': tiers} if tiers else {})))

    def test_the_ceiling_the_rights_and_the_owners_say(self):
        from onecrew.v2 import assignment, goal_gate, sandbox_run
        from onecrew.ledger import LedgerError
        tier = {'id': 'hard', 'when': 'a hard task', 'roles': ['reader']}
        for block_cap in (None, 5):
            extra = {'max_usd': block_cap} if block_cap else {}
            before, after = self.block(**extra), self.block([dict(tier, max_usd=5)], **extra)
            contract = {'understanding': {'restated_goal': 'g'}, 'title': 't', 'items': [], 'non_goals': []}
            with self.subTest(block_cap=block_cap):
                self.assertEqual(sandbox_run.lead_argv(contract, after), sandbox_run.lead_argv(contract, before))     # the enforced money ceiling
                self.assertEqual({k: v for k, v in after.items() if k != 'tiers'}, before)                            # roles, tools, models, caps
                value = lambda block: {'assignment': block, 'milestones': []}
                self.assertEqual(goal_gate.triage(value(before), value(after)).owner, [])
        capped = value(self.block([dict(tier, id='easy', max_usd=1)], max_usd=5))
        for name, after in (('renamed with a higher cap', [dict(tier, id='medium', max_usd=5)]), ('removed', None),
                            ('renamed without a cap', [dict(tier, id='medium')])):
            with self.subTest(name):
                got = goal_gate.triage(capped, value(self.block(after, max_usd=5))).owner
                self.assertIn('assignment.tiers (a capped tier removed)', got)
        with self.assertRaises(LedgerError): self.block([dict(tier, max_usd=6)], max_usd=5)      # never above the block's
        with self.assertRaises(LedgerError): self.block([dict(tier, roles=['writer'])])           # no new role through a tier
        value = lambda block: {'assignment': block, 'milestones': []}
        dearer = self.block([dict(tier, lead_model='claude-opus-5-5')])
        self.assertIn('assignment.tiers (a dearer lead model)', goal_gate.triage(value(self.block()), value(dearer)).owner)


class AReviewerMovesOnlyToAnApprovedSeat(unittest.TestCase):
    """A seat is a tool and a model together. A move to any pair the owner did not approve for reviewing is the owner's, also when the tool and the
    model were each approved in another pair: stricter than "one model via another approved tool", never looser."""

    def test_only_an_approved_pair_moves_unasked(self):
        from onecrew.v2 import goal_gate
        check = lambda mid, provider, model: {'id': mid, 'verifier': {'type': 'reviewer', 'config': {'provider': provider, 'model': model}}}
        value = lambda *seats: {'assignment': {'roles': []}, 'milestones': [check(f'M{i}', *seat) for i, seat in enumerate(seats, 1)]}
        before = value(('kiro', 'gpt-5.6-sol'), ('codex', 'gpt-6-sol'))
        for name, seat, owner in (('another approved pair, as strong', ('codex', 'gpt-6-sol'), []),
                                  ('approved tool and approved model, not as a pair', ('codex', 'gpt-5.6-sol'), ['milestones.M1']),
                                  ('a tool nobody approved', ('gemini', 'gpt-5.6-sol'), ['milestones.M1'])):
            with self.subTest(name):
                self.assertEqual(goal_gate.reviewer_owner(before, value(seat, ('codex', 'gpt-6-sol'))), owner)


class AmendWritesOnlyStepZeroAnswers(unittest.TestCase):
    """`events` of plan.amend: who passes them, that the rows share the record's transaction, and that no other kind of row gets in that way."""

    SOURCE = Path(plans.__file__).resolve().parents[1]

    def test_only_step_zero_passes_events(self):
        callers = set()
        for path in self.SOURCE.rglob('*.py'):
            for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
                if not isinstance(node, ast.Call): continue
                called = getattr(node.func, 'attr', getattr(node.func, 'id', ''))
                if called == 'amend' and (len(node.args) > 5 or any(k.arg in ('events', None) for k in node.keywords)):
                    callers.add(path.relative_to(self.SOURCE).as_posix())
        self.assertEqual(callers, {'v2/step0.py'})

    def test_the_rows_step_zero_and_the_survey_hand_over(self):
        source = (self.SOURCE / 'v2' / 'survey.py').read_text(encoding='utf-8')
        self.assertIn('extra_events=denied + [(FINISHED, finished)]', source)
        from onecrew.v2 import survey
        self.assertEqual((survey.FINISHED, survey.DENIED), ('survey.finished', 'survey.denied'))

    def test_the_rows_and_the_record_share_one_transaction(self):
        tree = ast.parse((self.SOURCE / 'v2' / 'plan.py').read_text(encoding='utf-8'))
        amend = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'amend')
        block = next(n for n in amend.body if isinstance(n, ast.With))
        self.assertIn('transaction(write=True)', ast.unparse(block.items[0].context_expr))
        text = ast.unparse(block)
        for part in ('written = list(events(revision))', 'for kind, payload in written', 'RECORD_KIND'):
            self.assertIn(part, text)

    def test_another_kind_of_row_is_refused_before_anything_is_written(self):
        from contextlib import nullcontext
        from onecrew.ledger import LedgerError
        from onecrew.v2 import acceptance_diff, contract as contracts, policy_epoch, solution_link
        value = {'items': [], 'scope': {}}
        state = {'status': 'approved', 'task_id': 't', 'latest': 1, 'revisions': {1: {'sha': 'old'}}, 'owner_approved': None, 'selector': 's',
                 'closed_unknowns': {}}
        ledger = SimpleNamespace(transaction=lambda write=False: nullcontext(None))
        written = []
        stop = AssertionError('the gate was reached')
        with patch.object(contracts, 'validate', lambda raw: raw), patch.object(plans, '_env_inputs_outside', lambda *a: None), \
             patch.object(plans, 'refuse_owner_part', lambda *a, **k: None), patch.object(plans, 'anchor_events', lambda *a: state), \
             patch.object(policy_epoch, 'ensure', lambda *a: None), patch.object(solution_link, 'validate_revision', lambda *a: None), \
             patch.object(plans, 'load', lambda *a: (value, 'old')), patch.object(acceptance_diff, 'classify_contract', lambda *a: {}), \
             patch.object(plans, '_amend_gate', side_effect=stop), patch.object(plans, 'emit', lambda *a: written.append(a)):
            for kind in ('plan.exchange_turn', 'plan.approved', 'plan.revision_recorded', 'precondition.recorded'):
                with self.subTest(kind), self.assertRaisesRegex(LedgerError, 'writes only the rows of closing an unknown'):
                    plans.amend(ledger, 'P1', value, 'r', 'claude', events=lambda rev, kind=kind: [(kind, {})])
            for kind in ('unknown.closed', 'poc.answered', 'survey.finished', 'survey.denied'):      # the step-0 rows go on to the gate
                with self.subTest(kind), self.assertRaisesRegex(AssertionError, 'the gate was reached'):
                    plans.amend(ledger, 'P1', value, 'r', 'claude', events=lambda rev, kind=kind: [(kind, {'unknown': 'U1'})])
        self.assertEqual(written, [])


class AnotherMakerForAWriterIsTheOwners(unittest.TestCase):
    """A writing or leading seat moving to a maker the owner did not approve for it sends the code to another company, also through an approved tool."""

    @staticmethod
    def value(model='claude-sonnet-5-5', engine=None, lead='claude-opus-5-1', **block):
        role = dict({'name': 'back-end', 'tools': ['Read', 'Edit'], 'model': model, 'prompt': 'p'}, **({'engine': engine} if engine else {}))
        other = {'name': 'helper', 'tools': ['Read'], 'engine': 'kiro', 'model': 'claude-sonnet-5-5', 'prompt': 'p'}
        return {'assignment': dict({'lead': {'model': lead}, 'roles': [role, other]}, **block), 'milestones': []}

    def test_the_seat_and_the_table(self):
        from onecrew.v2 import goal_gate
        before = self.value()
        gpt = self.value('gpt-5.6-sol', 'kiro')
        self.assertEqual(goal_gate.vendor_owner(before, gpt), ['assignment.roles.back-end'])
        self.assertIn('assignment.roles.back-end (a model of a maker you did not approve for this seat)', goal_gate.triage(before, gpt).owner)
        self.assertEqual(goal_gate.vendor_owner(before, self.value('claude-haiku-4-5', 'kiro')), [])
        table = {'equivalent_models': [['claude-sonnet-5-5', 'gpt-5.6-terra']]}
        self.assertEqual(goal_gate.vendor_owner(self.value(**table), self.value('gpt-5.6-sol', 'kiro', **table)), [])
        self.assertEqual(goal_gate.vendor_owner(before, self.value('gpt-5.6-sol', 'kiro', **table)), ['assignment.roles.back-end'],
                         'only the table the owner approved counts')
        self.assertEqual(goal_gate.vendor_owner(before, self.value(lead='gpt-5.6-sol')), ['assignment.lead'])

    def test_the_old_role_review_path_does_not_record_it(self):
        from onecrew.v2 import amend_gate, goal_gate, step0
        gate = {'owner_gate': {'amendments': goal_exchange.GATE}}
        before, after = dict(self.value(), **gate), dict(self.value('gpt-5.6-sol', 'kiro'), **gate)
        state = {'owner_approved': {'revision': 1, 'sha': 's'}, 'revisions': {1: {'sha': 's'}}, 'recorded': [], 'selector': 'x', 'status': 'approved',
                 'accepted': None, 'stopped': [], 'latest': 1, 'approved': {'revision': 1}}
        record = {'gate': 'record', 'kinds': ['doi-model'], 'reasons': []}
        with patch.object(amend_gate, 'classify', lambda *a: record), patch.object(step0, 'contract_rules', lambda *a: []), \
             patch.object(goal_exchange, 'gate', lambda *a: {'gate': 'approve', 'kinds': [], 'text': 'goal gate'}), \
             patch.object(goal_gate, 'reviewer_owner', lambda *a: []):
            self.assertEqual(plans._amend_gate(None, state, before, after, role_review={'call': 'c'})['text'], 'goal gate')


class TheOwnersPageInPlainWords(unittest.TestCase):
    def test_blank_is_not_no_old_revision_is_named_no_code_shown(self):
        from onecrew.v2 import goal_gate
        said = {'checks': {c: True for c in goal_gate.CHECKS}, 'reasons': {c: 'same' for c in goal_gate.DIRECT}, 'judged': [], 'points': []}
        del said['checks']['data_same']
        said['checks']['policy_not_loosened'] = False
        turn = goal_exchange.parse(goal_exchange.ANSWER + json.dumps(said))
        self.assertEqual(turn['blank'], ['data_same'])
        rows = [{'seq': 2, 'revision': 2, 'turn': dict(turn, who='advisor', points=[{'id': 'P1', 'state': 'open', 'text': 'one case'}])},
                {'seq': 3, 'revision': 3, 'turn': dict(turn, who='advisor'), 'result': 'owner', 'why': 'the rounds are used up'}]
        text = '\n'.join(goal_exchange.objections({'exchange': rows, 'owner_approval_seq': 1, 'recorded': []}))
        for part in ('hết số lượt trao đổi', 'nói về bản 2 (nguyên văn cố vấn): one case', 'Cố vấn chưa trả lời đủ câu này về bản 3: nguồn, nơi nhận và việc dùng dữ liệu thật hay riêng tư có giữ nguyên?',
                     'Cố vấn phản đối bản 3: cho rằng chính sách, quyền hoặc điều cấm bị nới.'):
            self.assertIn(part, text)
        for code in ('data_same', 'policy_not_loosened', 'P1', 'rounds'):
            self.assertNotIn(code, text)

    def test_the_reason_is_kept_when_the_rounds_end_with_no_open_point(self):
        from contextlib import nullcontext
        from onecrew.v2 import active_plan, goal_gate
        from onecrew.v2.verifiers import advisor, command, reviewer
        state = {'selector': 'plan:x', 'owner_approval_seq': 1, 'exchange': [], 'recorded': [], 'task_id': 't', 'name': 'P1',
                 'revisions': {2: {'sha': 's'}}}
        decision = {'gate': 'exchange', 'why': 'not asked yet', 'exchange': {'state': 'advisor', 'open': []}, 'check_paths': []}
        written = []
        answer = goal_exchange.ANSWER + json.dumps({'checks': {c: c not in goal_gate.DIRECT for c in goal_gate.CHECKS}, 'reasons': {},
                                                    'judged': [], 'points': []})
        ledger = SimpleNamespace(transaction=lambda write=False: nullcontext(None), project='.')
        with patch.object(goal_exchange, '_waiting', lambda *a: (state, 2, {}, {})), patch.object(goal_exchange.namespaces, 'NAMESPACED', 'plan:'), \
             patch.object(goal_exchange, 'evaluate', lambda *a: (decision, 's', None, '')), patch.object(goal_exchange, 'seats', lambda *a: [('codex', 'gpt-5.6-sol')]), \
             patch.object(goal_exchange, 'question', lambda *a: 'q'), patch.object(reviewer, 'check_independence', lambda *a: None), \
             patch('onecrew.v2.contract.model_allowed', lambda *a: True), patch.object(command, 'verifier_env', lambda *a: {}), \
             patch.object(advisor, 'call', lambda *a, **k: (answer, None, None, False, None)), patch.object(active_plan, 'export', lambda *a: None), \
             patch.object(plans, 'emit', lambda *a: written.append(a[-1])):
            goal_exchange.ask(ledger, 'P1')
        self.assertEqual(written[0]['result'], 'owner')
        self.assertIn('does not confirm', written[0]['why'])


class AnUnknownAssignmentKeyIsTheOwners(unittest.TestCase):
    """Only guide, tiers and lead are the advisor's. A table of models of the same level (wave four) or any later key is the owner's: an advisor that
    could widen it would let a seat move to another maker unasked."""

    def test_the_table_of_equals_and_any_new_key(self):
        from onecrew.v2 import goal_gate
        value = lambda **block: {'assignment': dict({'guide': 'g', 'roles': []}, **block), 'milestones': []}
        two = [['claude-sonnet-5-5', 'gpt-5.6-terra'], ['claude-opus-5-1', 'gpt-5.6-sol']]
        for name, before, after in (('added', value(), value(equivalent_models=two)), ('widened', value(equivalent_models=two[:1]), value(equivalent_models=two)),
                                    ('narrowed', value(equivalent_models=two), value(equivalent_models=two[:1])),
                                    ('removed', value(equivalent_models=two), value()), ('a later key', value(), value(swap_freely=True))):
            with self.subTest(name):
                got = goal_gate.triage(before, after)
                self.assertTrue(any(p.startswith('assignment.') for p in got.owner), (got.owner, got.judge))
                self.assertFalse([p for p in got.judge if p.startswith('assignment.')])
        got = goal_gate.triage(value(), value(guide='another guide'))
        self.assertEqual((got.owner, got.judge), ([], ['assignment.guide']))


class NoExchangeOnAFinishedPlan(unittest.TestCase):
    """A stopped, accepted or closed plan: plan exchange and its answers and hand-over refuse before anything is read further or asked."""

    def test_every_way_in_refuses_and_no_advisor_is_called(self):
        from contextlib import nullcontext
        from onecrew.ledger import LedgerError
        from onecrew.v2.verifiers import advisor
        base = {'owner_approved': {'revision': 2, 'sha': 's'}, 'owner_approval_seq': 1, 'latest': 3, 'approved': {'revision': 2}, 'exchange': [],
                'recorded': [], 'revisions': {3: {'gate': {'gate': 'exchange'}}}, 'status': 'approved', 'accepted': None, 'stopped': [], 'task_id': 't'}
        ledger = SimpleNamespace(transaction=lambda write=False: nullcontext(None), project='.')
        written, called = [], []
        for name, extra in (('stopped', {'status': 'stopped_with_report'}), ('stopped on an earlier turn', {'stopped': [2]}),
                            ('accepted', {'status': 'accepted'}), ('accepted flag', {'accepted': {'revision': 2}}),
                            ('closed', {'status': 'closed'}), ('closed flag', {'closed': {'by': 'owner'}})):
            state = dict(base, **extra)
            ways = (('ask', lambda: goal_exchange.ask(ledger, 'P1')), ('answer', lambda: goal_exchange.answer(ledger, 'P1', [{}])),
                    ('to owner', lambda: goal_exchange.hand_over(ledger, 'P1')), ('record', lambda: goal_exchange._record(ledger, None, 'P1', 1)))
            for way, call in ways:
                with self.subTest(name + ', ' + way), patch.object(plans, 'anchor_events', lambda *a: state), \
                     patch.object(plans, 'load', lambda *a: ({}, 's')), patch.object(plans, 'emit', lambda *a: written.append(a)), \
                     patch.object(advisor, 'call', lambda *a, **k: called.append(a)):
                    with self.assertRaisesRegex(LedgerError, 'stopped, accepted or closed'): call()
        self.assertEqual((written, called), ([], []))
        state = dict(base, stopped=[1])                                  # stopped before the owner's later approval: open again
        with patch.object(plans, 'anchor_events', lambda *a: state), patch.object(plans, 'load', lambda *a: ({}, 's')):
            self.assertEqual(goal_exchange._waiting(ledger, None, 'P1')[1], 3)


class EveryModelThatWritesBarsItsMaker(unittest.TestCase):
    """The advisor is of another maker than whoever writes: the lead's helper model and the workers' model write too."""

    def test_helpers_and_workers(self):
        from onecrew.v2 import goal_gate
        value = lambda helper=None, workers=None: {
            'assignment': {'lead': dict({'model': 'claude-opus-5-1'}, **({'helper_model': helper} if helper else {})),
                           'roles': [{'name': 'back-end', 'tools': ['Edit'], 'model': 'claude-sonnet-5-5'}]},
            'execution': {'workers': {'model': workers}} if workers else {}, 'milestones': []}
        self.assertEqual(goal_gate.writers(value()), {'claude'})
        for name, contract in (('helper', value(helper='gpt-5.6-sol')), ('workers', value(workers='gpt-5.6-sol'))):
            with self.subTest(name):
                self.assertEqual(goal_gate.writers(contract), {'claude', 'codex'})
                self.assertNotIn('codex', [goal_gate.maker(*s) for s in goal_exchange.seats(dict(contract, advisor={'provider': 'codex', 'model': 'gpt-6-sol'}))])


class OnlySureSilenceIsNoAnswer(unittest.TestCase):
    """providers.said: in doubt the reviewer has answered, so the verdict is not free."""

    def test_doubtful_words_count_and_the_bare_limit_does_not(self):
        from onecrew.v2 import providers
        line = lambda *rows: '\n'.join(json.dumps(r) for r in rows).encode()
        failed = lambda result: json.dumps({'type': 'result', 'is_error': True, 'result': result}).encode()
        stop = {'type': 'turn.failed', 'error': {'message': LIMIT}}
        run_error = {'type': 'runError', 'data': {'message': LIMIT}}
        prose = 'FAIL: the token is printed to the log. ' + LIMIT
        answered = [('claude', failed(prose)), ('claude', failed('The check at line 4 lets everything through. ' + LIMIT)),
                    ('claude', prose.encode()), ('codex', prose.encode()), ('codex', b'FAIL at line 4\n' + line(stop)),
                    ('codex', line({'type': 'item.completed', 'item': {'type': 'message', 'text': 'FAIL'}}, stop)),
                    ('codex', line({'type': 'agent_message.delta', 'delta': 'FAIL'}, stop)),
                    ('codex', b'{"type": "item.completed", "item": {"type": "agent_message", "text": "FAIL', ),
                    ('kiro', line({'type': 'runFinished', 'data': {'finalText': 'FAIL'}})), ('kiro', b'FAIL\n' + line(run_error))]
        silent = [('claude', b''), ('claude', failed('')), ('claude', failed(LIMIT)), ('claude', failed('Claude AI usage limit reached|1766800000')),
                  ('claude', failed("You've hit your limit \u00b7 resets 7pm (Asia/Bangkok)")), ('claude', LIMIT.encode()),
                  ('codex', line({'type': 'thread.started', 'thread_id': 't'}, {'type': 'item.completed', 'item': {'type': 'reasoning', 'text': 'x'}}, stop)),
                  ('codex', LIMIT.encode()), ('kiro', line(run_error)), ('kiro', b'')]
        for want, cases in ((True, answered), (False, silent)):
            for provider, raw in cases:
                with self.subTest(provider=provider, answered=want, raw=raw[:80]):
                    self.assertIs(providers.said(provider, raw), want)


class AStoppedPlanSaysItsWayOut(unittest.TestCase):
    """A plan stopped while a revision is in exchange: the page does not say "nothing to approve yet", the page and the refusal name the way out,
    and one more revision then waits for the owner. No record rule moves."""

    def test_page_refusal_and_the_next_revision(self):
        import inspect
        from onecrew.ledger import LedgerError
        from onecrew.v2 import step0
        state = {'owner_approved': {'revision': 1, 'sha': 's'}, 'owner_approval_seq': 1, 'latest': 2, 'approved': {'revision': 1}, 'exchange': [],
                 'recorded': [], 'revisions': {1: {'sha': 's'}, 2: {'sha': 't', 'gate': {'gate': 'exchange'}}}, 'status': 'approved', 'accepted': None,
                 'stopped': [1], 'selector': 'plan:x', 'task_id': 't'}
        note = goal_exchange.page_note('.', None, {'gate': 'exchange'}, state)
        self.assertNotIn('chưa cần duyệt', note)
        self.assertEqual(note, 'Kế hoạch đã dừng: bạn chọn sửa tiếp hay kết thúc. Sửa tiếp thì lead gửi một bản mới để bạn duyệt.')
        self.assertIn('còn đủ', goal_exchange.ASKS['proof_still_enough'][0])
        self.assertIn('riêng tư', goal_exchange.ASKS['data_same'][0])
        self.assertIn('chưa cần duyệt', goal_exchange.page_note('.', None, {'gate': 'exchange'}, dict(state, stopped=[])))
        self.assertIn("event['gate'], state)", inspect.getsource(report))
        with patch.object(plans, 'anchor_events', lambda *a: state), self.assertRaisesRegex(LedgerError, 'one more revision'):
            goal_exchange._waiting(None, None, 'P1')
        gate = {'owner_gate': {'amendments': goal_exchange.GATE}}
        with patch.object(plans.namespaces, 'NAMESPACED', 'plan:'), patch.object(step0, 'contract_rules', lambda *a: []), \
             patch.object(goal_exchange, 'evaluate', lambda *a: ({'gate': 'record', 'tier': 'auto', 'why': ''}, 'u', {}, '')):
            view = plans._amend_gate(None, state, gate, gate)                      # the next revision, on the same stopped plan
        self.assertEqual(view['gate'], 'approve')
        self.assertNotIn('behind', view)


class SecondReading(unittest.TestCase):
    def test_a_nonce_on_stderr_makes_the_output_unreadable(self):
        got = r.count(out(line(1)), NONCE, 8, (line(2, 'FAIL') + chr(10)).encode())
        self.assertFalse(got['readable'])
        self.assertTrue(r.count(out(line(1)), NONCE, 8, b'warning')['readable'])

    def test_the_script_that_runs_must_be_the_outside_one(self):
        outside = os.path.abspath('dummy.py')
        for argv in (['python', 'tests/chk.py', outside], ['python', '-m', 'pkg', outside], ['python', '-c', 'x', outside]):
            with self.subTest(argv):
                self.assertFalse(r.outside_script(argv, [outside]))
        self.assertTrue(r.outside_script(['powershell', '-ExecutionPolicy', 'Bypass', '-File', outside.replace('.py', '.ps1')], [outside.replace('.py', '.ps1')]))

    def test_a_usage_limit_after_a_read_answer_is_charged(self):
        self.assertIsNone(free(review(criteria=[{'id': 'R1', 'verdict': 'pass'}])))

class AfterTheNextApproval(unittest.TestCase):
    def test_the_reasons_of_free_verdicts_stay_in_sight(self):
        contract = {'milestones': [{'id': 'M1', 'title': 't', 'mode': 'once', 'max_repairs': 3, 'verifier': {'type': 'command', 'config': {}}}]}
        st = dict(state(verdict_row(1, True), verdict_row(2, True)), owner_approved={'revision': 3}, approved={'revision': 3})
        view = plans.milestone_views(contract, st, 3)[0]
        self.assertEqual((view['failures'], view['uncharged']), (0, [r.TIMEOUT_REASON] * 2))


if __name__ == '__main__':
    unittest.main()
