"""DOIMODEL47: under the owner's table `assignment.equivalent_models`, a helper role that runs out of quota or is refused by kiro goes to a model of the same level
without asking; to any other model only after an advisor, with the reason in the ledger. The role never changes. A contract without the table behaves as before.

The path: engine_role.run and task_frame._next on a temporary ledger and repository, with a fake kiro reached through ONECREW_KIRO_CLI. Only the two lookups of
an owner-approved plan are replaced by a contract held in the test. No session mark is read, removed or faked, and no owner verb runs."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from onecrew.ledger import Ledger, LedgerError
from onecrew.v2 import amend_gate, assignment, engine_role, ladder, providers, task_frame

MAIN, EQUAL, OTHER = 'grok-4.7', 'glm-5', 'qwen3-coder-next'
FAKE = r'''import json, sys
from pathlib import Path
here = Path(__file__).parent
if '--version' in sys.argv: print('fake'); sys.exit(0)
spec = json.loads((here / 'spec.json').read_text(encoding='utf-8'))
for event in spec['events']: print(json.dumps(event))
sys.exit(spec['code'])
'''


def run_error(kind, message): return {'type': 'runError', 'data': {'errorType': kind, 'message': message}}


LIMIT = run_error('UsageLimitReachedError', "You've reached your monthly usage limit.")
REFUSED = run_error('InvalidModelError', "The model 'x' is not available.")
BUSY = run_error('ModelThrottleError', 'The model is experiencing high traffic.')
OK = [{'type': 'sessionUpdate', 'data': {'update': {'sessionUpdate': 'agent_message_chunk', 'content': {'type': 'text', 'text': 'Kết quả: xong'}}}},
      {'type': 'runFinished', 'data': {'status': 'success'}}]


def role(name, model, fallbacks=None, tools=None, engine='kiro'):
    value = {'name': name, 'description': 'd', 'prompt': 'p', 'engine': engine, 'model': model}
    if fallbacks: value['fallback_models'] = list(fallbacks)
    if tools: value['tools'] = list(tools)
    return value


WRITER = role('viet', MAIN, [OTHER, EQUAL])
TABLE = [[MAIN, EQUAL]]


def contract(roles=(WRITER,), table=TABLE, graders=()):
    block = {'guide': 'g', 'roles': list(roles)}
    if table: block['equivalent_models'] = table
    milestones = [{'id': 'MR', 'verifier': {'type': 'reviewer', 'config': {'provider': p, 'model': m}}} for p, m in graders]
    return {'assignment': block, 'scope': {'owned': ['a.txt']}, 'milestones': milestones}


class Lab(unittest.TestCase):
    def setUp(self):
        keep = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(keep.cleanup)
        base = Path(keep.name)
        self.root, self.fakes = base / 'repo', base / 'fakes'
        self.root.mkdir(); self.fakes.mkdir()
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True, capture_output=True)
        (self.root / 'a.txt').write_bytes(b'one\n')
        (self.fakes / 'cli.py').write_text(FAKE, encoding='utf-8')
        env = patch.dict(os.environ, {'ONECREW_KIRO_CLI': json.dumps([sys.executable, str(self.fakes / 'cli.py')])})
        env.start(); self.addCleanup(env.stop)
        self.ledger = Ledger(self.root, base / 'state')
        with self.ledger.transaction(write=True) as conn:          # the task the exchange rows hang on
            conn.execute("INSERT INTO tasks VALUES('t', ?, ?, 'r', 'r', '{}', '2026-01-01', '2036-01-01')", (self.ledger.project_id, self.ledger.project_path))
        self.use(contract())

    def use(self, value):
        self.contract = value
        roles = {r['name']: r for r in value['assignment']['roles']}
        for target, name, new in ((engine_role, '_role_of', lambda ledger, plan, who: ('P1', 't', value, roles[who])),
                                  (task_frame, '_plan', lambda ledger, plan: ({'name': 'P1'}, value, value['assignment'])),
                                  (task_frame, '_added_roles', lambda ledger, state, block: [])):
            held = patch.object(target, name, new); held.start(); self.addCleanup(held.stop)

    def call(self, *events, who='viet', task='t-1', **more):
        (self.fakes / 'spec.json').write_text(json.dumps({'events': list(events), 'code': 0 if events == tuple(OK) else 1}), encoding='utf-8')
        return engine_role.run(self.ledger, 'P1', who, f'onecrew-viec: {task}\nsua a.txt', **more)

    def next(self, task='t-1'):
        return task_frame._next(self.ledger, SimpleNamespace(plan='P1', task=task))

    def rows(self):
        with self.ledger.transaction() as conn:
            found = conn.execute("SELECT payload FROM events WHERE kind='hook.exchange' ORDER BY seq").fetchall()
        return [json.loads(r[0]) for r in found]

    def sent(self):
        return [p['host'] for p in self.rows() if p.get('direction') == 'delegate']


class SameLevel(Lab):
    def test_out_of_quota_goes_to_the_model_of_the_same_level(self):
        self.assertEqual(self.call(LIMIT)['status'], 'quota')
        got = self.next()
        self.assertEqual((got['step'], got['role'], got['from'], got['model'], got['fallback']), ('switch', 'viet', MAIN, EQUAL, 2), got)
        self.call(*OK, fallback=got['fallback'])
        self.assertEqual(self.sent()[-1].get('doi'), f'{MAIN} > {EQUAL}: ngang bậc')

    def test_a_refused_model_goes_there_too_and_says_what_kiro_said(self):
        self.assertEqual(self.call(REFUSED)['status'], 'model_refused')
        got = self.next()
        self.assertEqual((got['step'], got['role'], got['model']), ('switch', 'viet', EQUAL), got)
        for words in (EQUAL, 'is not available'): self.assertIn(words, got['why'])

    def test_the_third_failure_follows_the_same_rule(self):
        attempts = [{'role': 'viet', 'model': MAIN, 'code': 'timeout', 'limit': 150}] * 3
        listed = ladder.candidates(contract(roles=[role('viet', MAIN, ['grok-4.5'])], table=[[MAIN, 'grok-4.5']])['assignment'], 'viet')
        got = ladder.next_step(attempts, ['a.txt'], listed, table=True)
        self.assertEqual((got['step'], got['model']), ('switch', 'grok-4.5'), got)


class OtherLevel(Lab):
    def refused_without_reason(self, **more):
        before = len(self.rows())
        with self.assertRaisesRegex(LedgerError, '--reason'): self.call(*OK, fallback=1, **more)
        self.assertEqual(len(self.rows()), before)

    def test_no_model_of_the_same_level_waits_for_an_advisor_and_a_reason(self):
        self.use(contract(table=[[OTHER, 'glm-9']]))
        self.call(LIMIT)
        got = self.next()
        self.assertEqual((got['step'], got['models']), ('consult', [OTHER, EQUAL]), got)
        self.refused_without_reason()
        self.assertEqual(self.call(*OK, fallback=1, reason='co van dong y')['status'], 'bad_patch')   # a write role that answered no patch
        self.assertEqual((self.sent()[-1]['doi'], self.sent()[-1]['reason']), (f'{MAIN} > {OTHER}: khác bậc', 'co van dong y'))

    def test_the_same_level_model_of_the_graders_maker_is_not_taken_by_itself(self):
        self.use(contract(graders=[('kiro', EQUAL)]))
        self.call(LIMIT)
        got = self.next()
        self.assertEqual(got['step'], 'consult', got)
        self.assertIn('trùng hãng', got['why'])
        before = len(self.rows())
        self.assertEqual(got['models'], [OTHER], got)
        with self.assertRaisesRegex(LedgerError, 'same maker'): self.call(*OK, fallback=2, reason='co van dong y')
        self.assertEqual(len(self.rows()), before)
        self.use(contract(graders=[('kiro', EQUAL), ('kiro', OTHER)]))      # every model left is of a grader's maker: stop
        self.assertEqual(self.next()['step'], 'report')

    def test_a_reading_role_is_not_moved_to_the_maker_of_a_model_that_wrote(self):
        reader = role('soat', 'gpt-5.6-sol', ['qwen3-coder'], tools=['Read'])
        block = contract(roles=[reader, WRITER], table=[['gpt-5.6-sol', 'qwen3-coder']])['assignment']
        free = ladder.candidates(block, 'soat', done={'write': set()})
        taken = ladder.candidates(block, 'soat', done={'write': {'qwen3-coder-next'}})
        self.assertEqual([(c['equivalent'], c['collides']) for c in free + taken], [(True, False), (True, True)])

    def test_a_writer_is_not_moved_to_the_maker_of_a_model_that_reviewed(self):
        self.use(contract(roles=[WRITER, role('soat', 'gpt-5.6-sol', ['glm-4'], tools=['Read'])]))
        self.call(*OK, who='soat', task='t-9', fallback=1, reason='x')             # a glm model really reviewed in this plan
        self.call(LIMIT)
        self.assertEqual(self.next()['step'], 'consult')


class ApprovedOneMaker(Lab):
    """The contract already pairs a Codex writer with a Kiro reviewer of the same vendor: a change inside that vendor and level adds no maker."""
    WRITES = role('viet', 'gpt-6.2-sol', ['gpt-6.1-sol', 'gpt-5.6-sol', 'gpt-5.5'], engine='codex')
    ASK = 'onecrew-viec: t-1\nsua a.txt'

    def value(self):
        return contract(roles=[self.WRITES, role('soat', 'gpt-5.6-sol', tools=['Read'])], table=[['gpt-6.2-sol', 'gpt-6.1-sol', 'gpt-5.6-sol']],
                        graders=[('kiro', 'gpt-5.6-sol')])

    def test_the_writer_moves_inside_the_maker_but_never_onto_the_reviewers_model(self):
        value = self.value()
        listed = ladder.candidates(value['assignment'], 'viet', value['milestones'])
        self.assertEqual([(c['model'], c['equivalent'], c['collides']) for c in listed],
                         [('gpt-6.1-sol', True, False), ('gpt-5.6-sol', True, True), ('gpt-5.5', False, True)])
        got = ladder.next_step([{'role': 'viet', 'model': 'gpt-6.2-sol', 'code': 'quota', 'limit': 150}], ['a.txt'], listed, table=True)
        self.assertEqual((got['step'], got['model']), ('switch', 'gpt-6.1-sol'), got)
        note = lambda model, why: engine_role._switch_note(self.ledger, 'P1', 't', value, self.WRITES, model, why, self.ASK)
        self.assertEqual(note('gpt-6.1-sol', ''), 'gpt-6.2-sol > gpt-6.1-sol: ngang bậc')
        for model in ('gpt-5.6-sol', 'gpt-5.5'):
            with self.assertRaisesRegex(LedgerError, 'same maker'): note(model, 'co van dong y')

    def test_a_quota_is_not_one_of_the_three_unusable_answers(self):
        at = lambda model, code: {'role': 'viet', 'model': model, 'code': code, 'limit': 150}
        listed = ladder.candidates(contract()['assignment'], 'viet')
        got = ladder.next_step([at(MAIN, 'quota'), at(EQUAL, 'timeout'), at(EQUAL, 'timeout')], ['a.txt'], listed, table=True)
        self.assertEqual(got['step'], 'split-lines', got)

    def test_without_the_task_line_no_other_maker_without_a_reason(self):
        def plain(*events, **more):
            (self.fakes / 'spec.json').write_text(json.dumps({'events': list(events), 'code': 0 if events == tuple(OK) else 1}), encoding='utf-8')
            return engine_role.run(self.ledger, 'P1', 'viet', 'sua a.txt', **more)
        self.assertEqual(plain(LIMIT)['status'], 'quota')
        before = len(self.rows())
        with self.assertRaisesRegex(LedgerError, '--reason'): plain(*OK, fallback=2)
        self.assertEqual(len(self.rows()), before)
        plain(*OK, fallback=2, reason='co van dong y')
        self.assertEqual(self.rows()[-1]['model'], EQUAL)


class WriterRunsAsTheLead(Lab):
    """A writer in the Claude session that names no model wrote with the lead's model: the reviewer is never moved to that maker."""
    WRITES = {'name': 'viet', 'description': 'd', 'prompt': 'p'}
    READS = role('soat', 'gpt-6-sol', ['claude-opus-5-6'], tools=['Read'], engine='codex')

    def block(self, lead):
        value = contract(roles=[self.WRITES, self.READS], table=[['gpt-6-sol', 'claude-opus-5-6']])
        if lead: value['assignment']['lead'] = {'model': lead}
        return value

    def collides(self, lead):
        return ladder.candidates(self.block(lead)['assignment'], 'soat')[0]['collides']

    def test_the_maker_compared_is_the_leads(self):
        self.assertEqual([self.collides(lead) for lead in ('claude-opus-5-6', None, 'grok-4.7')], [True, True, False])

    def test_a_lead_of_unknown_maker_allows_no_change(self):
        self.assertTrue(self.collides('mystery-1'))

    def test_the_change_is_refused_also_with_a_reason(self):
        self.use(self.block('claude-opus-5-6'))
        before = len(self.rows())
        with self.assertRaisesRegex(LedgerError, 'same maker'): self.call(*OK, who='soat', fallback=1, reason='co van dong y')
        self.assertEqual(len(self.rows()), before)


class Stops(Lab):
    def test_a_quota_of_another_task_does_not_move_the_work_to_another_maker(self):
        self.assertEqual(self.call(LIMIT, task='t-1')['status'], 'quota')
        with self.assertRaisesRegex(LedgerError, '--reason'):
            self.call(*OK, task='t-2', fallback=2)
        self.call(*OK, task='t-1', fallback=2)                                     # the task that hit the limit may move
        self.assertEqual(self.rows()[-1]['model'], EQUAL)

    def test_two_models_out_of_quota_in_a_row_stop(self):
        self.call(LIMIT)
        self.call(LIMIT, fallback=2)
        got = self.next()
        self.assertEqual(got['step'], 'report', got)
        self.assertIn('Hai model liền nhau', got['why'])

    def test_a_model_already_tried_is_never_taken_again(self):
        def at(model, code): return {'role': 'viet', 'model': model, 'code': code, 'limit': 150}
        listed = ladder.candidates(contract()['assignment'], 'viet')
        got = ladder.next_step([at(EQUAL, 'quota'), at(MAIN, 'timeout'), at(MAIN, 'timeout'), at(MAIN, 'quota')], ['a.txt'], listed, table=True)
        self.assertEqual(got['step'], 'consult', got)
        self.assertNotIn(EQUAL, got['models'])

    def test_no_model_left_reports_and_never_adds_a_role(self):
        self.use(contract(roles=[role('viet', MAIN)]))
        self.call(LIMIT)
        self.assertEqual(self.next()['step'], 'report')

    def test_busy_is_not_a_reason_to_change(self):
        self.assertEqual(self.call(BUSY)['status'], 'error')
        self.assertEqual(self.next()['step'], 'report')

    def test_only_kiros_invalid_model_error_is_a_refused_model(self):
        kinds = ('InvalidModelError', 'ModelThrottleError', 'ContentFilteredError', 'AccessDeniedError', 'ValidationError', 'InternalServerError', 'UsageLimitReachedError')
        said = {kind: providers.parse_kiro(json.dumps(run_error(kind, 'not now')))[2] for kind in kinds}
        self.assertEqual([kind for kind in kinds if said[kind].startswith(providers.MODEL_REFUSED)], ['InvalidModelError'], said)

    def test_a_refusal_of_the_content_is_not_a_reason_to_change(self):
        # only kiro's InvalidModelError says the model cannot be used; a model changed to get round a refusal of the work would be wrong
        self.assertEqual(self.call(run_error('ContentFilteredError', 'I cannot help with that.'))['status'], 'error')
        got = self.next()
        self.assertEqual(got['step'], 'report', got)
        self.assertNotIn('model', got)

    def test_two_refused_models_in_a_row_stop_and_say_what_kiro_said(self):
        self.call(REFUSED)
        self.call(REFUSED, fallback=2)
        got = self.next()
        self.assertEqual(got['step'], 'report', got)
        for words in ('Hai model liền nhau', 'bị từ chối', 'is not available'): self.assertIn(words, got['why'])


class HeldByTheCall(Lab):
    """What `next` says is held by `run` itself: no row, no call."""

    def refused(self, words, **more):
        before = len(self.rows())
        with self.assertRaisesRegex(LedgerError, words): self.call(*OK, **more)
        self.assertEqual(len(self.rows()), before)

    def test_after_an_error_of_the_vendor_no_change_without_a_reason(self):
        self.assertEqual(self.call(BUSY)['status'], 'error')
        self.refused('--reason', fallback=1)                               # another level
        self.refused('--reason', fallback=2)                               # even the same level: an error is not a reason to change
        self.assertEqual(self.call(*OK, fallback=1, reason='co van dong y')['status'], 'bad_patch')

    def test_after_an_unusable_answer_neither_another_level_nor_another_maker_without_a_reason(self):
        self.assertEqual(self.call(*OK)['status'], 'bad_patch')            # words where a patch was asked: a refusal in words looks like this
        self.refused('not of the same level', fallback=1)
        self.refused('another maker', fallback=2)

    def test_three_unusable_answers_stop_before_another_maker_and_show_the_answer(self):
        for _ in range(3): self.call(*OK)
        got = self.next()
        self.assertEqual((got['step'], got['models']), ('consult', [OTHER, EQUAL]), got)
        for words in ('không cho câu trả lời dùng được', 'không tự động', 'Kết quả: xong'): self.assertIn(words, got['why'])
        self.refused('another maker', fallback=2)
        self.assertEqual(self.call(*OK, fallback=2, reason='lead da xem cau tra loi')['status'], 'bad_patch')
        self.assertEqual(self.sent()[-1]['reason'], 'lead da xem cau tra loi')

    def test_three_unusable_answers_move_inside_the_maker_and_still_show_the_answer(self):
        self.use(contract(roles=[role('viet', MAIN, ['grok-4.5'])], table=[[MAIN, 'grok-4.5']]))
        for _ in range(3): self.call(*OK)
        got = self.next()
        self.assertEqual((got['step'], got['model']), ('switch', 'grok-4.5'), got)
        self.assertIn('Kết quả: xong', got['why'])
        self.call(*OK, fallback=got['fallback'])
        self.assertEqual(self.sent()[-1]['doi'], f'{MAIN} > grok-4.5: ngang bậc')

    def test_a_usage_limit_still_moves_to_another_maker_by_itself(self):
        self.call(LIMIT)
        self.call(*OK, fallback=2)
        self.assertEqual(self.sent()[-1]['doi'], f'{MAIN} > {EQUAL}: ngang bậc')

    def test_the_call_itself_stops_at_six_for_one_task(self):
        for _ in range(6): self.call(BUSY)
        self.refused('already called 6 times')
        self.refused('already called 6 times', fallback=1, reason='x')
        self.assertEqual(self.call(BUSY, task='t-2')['status'], 'error')     # another task counts from its own first call


class WithoutTable(Lab):
    def test_a_usage_limit_changes_model_as_before(self):
        self.use(contract(table=None))
        self.call(LIMIT)
        got = self.next()
        self.assertEqual((got['step'], got['model']), ('switch', OTHER), got)
        self.call(*OK, fallback=1)
        self.assertNotIn('doi', self.sent()[-1])

    def test_a_refused_model_is_reported_as_before(self):
        self.use(contract(table=None))
        self.call(REFUSED)
        got = self.next()
        self.assertEqual(got['step'], 'report', got)
        self.assertIn('is not available', got['why'])                   # the reason is said, not only the code
        from onecrew.v2 import ladder                  # a later failure still counts the refusal, as the error it was
        tried = [{'role': 'viet', 'model': m, 'code': c, 'limit': 150} for m, c in ((MAIN, 'model_refused'), (EQUAL, 'bad_hunk'))]
        self.assertEqual(ladder.next_step(tried, ['a.py', 'b.py'], [])['step'], 'split-files')


class OwnersTable(unittest.TestCase):
    RAW = {'guide': 'g', 'roles': [WRITER]}

    def test_shape_of_the_table_and_the_owner_reads_it(self):
        block = assignment.normalize(dict(self.RAW, equivalent_models=TABLE), None)
        self.assertEqual(block['equivalent_models'], TABLE)
        self.assertIn(f'{MAIN} = {EQUAL}', assignment.summary_line(block))
        for bad in ([], [[MAIN]], [[MAIN, MAIN]], [[MAIN, EQUAL], [EQUAL, OTHER]], [MAIN, EQUAL], 'x', [[MAIN, 'Sai Ten']]):
            with self.subTest(bad), self.assertRaisesRegex(LedgerError, 'equivalent_models'):
                assignment.normalize(dict(self.RAW, equivalent_models=bad), None)

    def test_only_the_owner_adds_or_edits_the_table(self):
        plain = {'assignment': self.RAW}
        one = {'assignment': dict(self.RAW, equivalent_models=TABLE)}
        two = {'assignment': dict(self.RAW, equivalent_models=[[MAIN, OTHER]])}
        for before, after in ((plain, one), (one, two), (one, plain)):
            got = amend_gate.classify(before, after)
            self.assertEqual((got['gate'], [r['path'] for r in got['reasons']][:1]), ('approve', ['assignment.equivalent_models']), got)


if __name__ == '__main__':
    unittest.main()
