"""SOATKH: the plan reviewer names gaps (what is missing) next to the three fixed answers. parse_gaps, the prompt (open contracts), the recorded
event and receipt, the approval card, plan show and plan present. The model call is a stub: no network, no vendor."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from onecrew.v2 import approval_card, chat_approval, plan as plans, report, step0
from onecrew.v2.verifiers import advisor
from onecrew.snapshots import Snapshots
from tests.v2_fixture import AdvisorFixture, DECISION, ORIGIN, answers, plan_json, sourced


def gap(n=1, **over):
    return dict({'angle': 'missing_work', 'what': f'thiếu việc số {n}', 'why': f'vì sao {n}', 'suggestion': f'thêm {n}'}, **over)


def reply(gaps, verdicts=('ok', 'ok', 'ok')):
    body = json.loads(answers(*verdicts))
    body['gaps'] = gaps
    return json.dumps(body, ensure_ascii=False)


class GapsBase(AdvisorFixture):
    def setUp(self):
        super().setUp()
        home = tempfile.TemporaryDirectory(); self.addCleanup(home.cleanup)
        env = patch.dict(os.environ, {'HOME': home.name, 'USERPROFILE': home.name, 'LOCALAPPDATA': str(Path(home.name) / 'local'),
                                      'APPDATA': str(Path(home.name) / 'roaming')})
        env.start(); self.addCleanup(env.stop)

    def emit_advice(self, **over):
        with self.ledger.transaction() as conn:
            state = plans.derive(self.ledger, conn, 'P1')
        payload = {'plan': 'P1', 'revision': 1, 'sha': state['revisions'][1]['sha'], 'provider': 'codex', 'model': 'gpt-5.6-sol', 'auth': 'subscription',
                   'independence': 'cross_vendor', 'answers': [], 'usable': True, 'problems': [], 'note': None, 'receipt': 'x' * 64, 'calls': 1,
                   'provider_error': None}
        payload.update(over)
        with self.ledger.transaction(write=True) as conn:
            plans.emit(self.ledger, conn, state['task_id'], 'plan.advised', payload)

    def card(self):
        return chat_approval.box_card(self.root, self.ledger.state_root, 'P1', 1, None)['card']


class ConstantsAndParseTests(unittest.TestCase):
    def test_a_constants(self):
        self.assertEqual(advisor.ANGLES, ('missing_work', 'real_trial', 'test_environment', 'interaction', 'other'))
        self.assertEqual((advisor.MAX_GAPS, advisor.MAX_OPEN, advisor.MAX_NOTE), (8, 20, 300))

    def test_a_parse_gaps_well_formed(self):
        out, problems = advisor.parse_gaps(reply([gap(1), gap(2, angle='real_trial')]))
        self.assertEqual(problems, [])
        self.assertEqual(out, [gap(1), gap(2, angle='real_trial')])
        fenced, problems = advisor.parse_gaps('```json\n' + reply([gap(1)]) + '\n```')
        self.assertEqual((fenced, problems), ([gap(1)], []))

    def test_a_parse_gaps_without_key_or_empty(self):
        self.assertEqual(advisor.parse_gaps(answers('ok', 'ok', 'ok')), (None, []))
        self.assertEqual(advisor.parse_gaps('not json'), (None, []))
        self.assertEqual(advisor.parse_gaps(reply([])), ([], []))

    def test_a_parse_gaps_keeps_eight_of_nine(self):
        out, problems = advisor.parse_gaps(reply([gap(n) for n in range(1, 10)]))
        self.assertEqual(problems, [])
        self.assertEqual([g['what'] for g in out], [gap(n)['what'] for n in range(1, 9)])

    def test_a_parse_gaps_unknown_angle_becomes_other_and_long_text_is_cut(self):
        out, problems = advisor.parse_gaps(reply([gap(1, angle='weird'), gap(2, what='x' * 400)]))
        self.assertEqual(problems, [])
        self.assertEqual(out[0]['angle'], 'other')
        self.assertLessEqual(len(out[1]['what']), 300)
        self.assertTrue(out[1]['what'].startswith('x' * 290))

    def test_a_parse_gaps_malformed_is_a_problem(self):
        no_why = gap(1); del no_why['why']
        for bad in ([no_why], 'text', {'a': 1}, ['text'], [gap(1, what='')], [gap(1, suggestion='   ')], [gap(1, why=3)]):
            with self.subTest(bad=str(bad)[:40]):
                out, problems = advisor.parse_gaps(reply(bad))
                self.assertIsNone(out)
                self.assertEqual(len(problems), 1)

    def test_c_old_questions_and_answer_parser_unchanged(self):
        self.assertEqual([q for q, _ in advisor.QUESTIONS], ['Q1', 'Q2', 'Q3'])
        parsed, problems = advisor.parse_answer(answers('ok', 'objection', 'ok'))
        self.assertEqual(problems, [])
        self.assertEqual([a['verdict'] for a in parsed], ['ok', 'objection', 'ok'])
        self.assertEqual(advisor.parse_answer(reply([gap(1)]))[1], [])           # the gaps part never changes the three answers


class AdviseGapsTests(GapsBase):
    def test_a_advise_one_call_prompt_event_and_receipt(self):
        self.start(); self.reply = reply([gap(1), gap(2, angle='interaction')])
        view = advisor.advise(self.ledger, 'P1')
        self.assertEqual(len(self.prompts), 1)
        prompt = self.prompts[0][0]
        for text in ('Q1', 'Q2', 'Q3') + advisor.ANGLES: self.assertIn(text, prompt)
        event = self.advice()
        self.assertEqual(event['gaps'], [gap(1), gap(2, angle='interaction')])
        self.assertTrue(event['usable']); self.assertIsNone(event['provider_error'])
        receipt = json.loads(Snapshots(self.ledger.state_root).read_blob(event['receipt']))
        self.assertEqual(receipt['gaps'], event['gaps'])
        self.assertEqual(view['advice']['gaps'], event['gaps'])                  # plan show

    def test_a_empty_gaps_list_is_recorded_as_empty(self):
        self.start(); self.reply = reply([])
        advisor.advise(self.ledger, 'P1')
        self.assertEqual(self.advice()['gaps'], [])
        self.assertTrue(self.advice()['usable'])

    def test_a_prompt_lists_open_contracts_not_closed_or_accepted(self):
        self.start()
        self.propose('OPENSENT', sourced(plan_json()))
        self.approved('OPENAPPR', sourced(plan_json()))
        self.propose('OPENCLOSED', sourced(plan_json()))
        plans.close(self.ledger, 'OPENCLOSED', 'owner', 'dong viec')
        self.propose('OPENACC', sourced(plan_json()))
        real = plans.status
        with patch.object(plans, 'status', lambda state: 'accepted' if state['name'] == 'OPENACC' else real(state)):
            advisor.advise(self.ledger, 'P1')
        prompt = self.prompts[0][0]
        self.assertIn('OPENSENT', prompt); self.assertIn('OPENAPPR', prompt)
        self.assertNotIn('OPENCLOSED', prompt); self.assertNotIn('OPENACC', prompt)
        self.assertIn('"open_contracts_dropped": 0', prompt)

    def test_a_open_contracts_at_most_twenty_and_counts_the_dropped(self):
        self.start()
        for n in range(22): self.propose(f'OTHER{n:02d}', sourced(plan_json()))
        rows, dropped = advisor.open_contracts(self.ledger, 'P1')
        self.assertEqual((len(rows), dropped), (20, 2))
        advisor.advise(self.ledger, 'P1')
        self.assertIn('"open_contracts_dropped": 2', self.prompts[0][0])

    def test_a_broken_gaps_make_the_advice_unusable_but_not_pending(self):
        self.start(); self.reply = reply('not a list')
        advisor.advise(self.ledger, 'P1')
        event = self.advice()
        self.assertFalse(event['usable'])
        self.assertEqual(event['provider_error'], 'invalid_response')
        self.assertTrue(event['problems'])
        with self.ledger.transaction() as conn:
            state = plans.derive(self.ledger, conn, 'P1')
        contract, sha = plans.load(self.ledger, state, 1)
        self.assertTrue(step0.needs_advice(self.ledger, contract))
        self.assertFalse(step0.advice_pending(self.ledger, contract, sha, event))


class CardAndViewTests(GapsBase):
    def test_a_card_line_names_the_reviewer_the_first_three_gaps_and_the_rest(self):
        self.start()
        self.emit_advice(gaps=[gap(n) for n in range(1, 6)])
        card = self.card()
        line = next(l for l in card['lines'] if l.startswith('Người soát kế hoạch'))
        self.assertIn('codex', line); self.assertIn('gpt-5.6-sol', line)
        for n in (1, 2, 3): self.assertIn(gap(n)['what'], line)
        for n in (4, 5): self.assertNotIn(gap(n)['what'], line)
        self.assertIn('và 2 chỗ thiếu nữa', line)
        self.assertNotIn('chưa soát khác hãng', line)
        self.assertLessEqual(len(card['text']), 2500)

    def test_a_card_says_not_cross_vendor_review_when_it_is_not(self):
        self.start()
        self.emit_advice(independence='same_vendor_other_model', provider='claude', model='claude-opus-5-5', gaps=[gap(1)])
        line = next(l for l in self.card()['lines'] if l.startswith('Người soát kế hoạch'))
        self.assertIn('chưa soát khác hãng', line)
        self.emit_advice(gaps=[gap(1)], usable=False)
        line = next(l for l in self.card()['lines'] if l.startswith('Người soát kế hoạch'))
        self.assertIn('chưa soát khác hãng', line)

    def test_a_card_stays_under_the_limit_with_long_gaps(self):
        self.start()
        self.emit_advice(gaps=[gap(n, what='y' * 300) for n in range(1, 9)])
        text = self.card()['text']
        self.assertLessEqual(len(text), 2500)
        self.assertTrue(any(line.startswith('Người soát kế hoạch') for line in text.splitlines()))

    def test_a_reviewer_text_alone(self):
        self.assertEqual(approval_card.reviewer_text({'provider': 'codex', 'model': 'm1', 'usable': True, 'independence': 'cross_vendor', 'gaps': []}),
                         'Người soát kế hoạch codex m1: không thấy thiếu')
        self.assertIn('chưa soát khác hãng', approval_card.reviewer_text({'provider': 'claude', 'model': 'm1', 'usable': True, 'independence': 'same_vendor_other_model', 'gaps': []}))

    def test_a_plan_show_has_the_gaps(self):
        self.start(); self.emit_advice(gaps=[gap(1)])
        view = plans.show(self.ledger, 'P1')
        self.assertEqual(view['advice']['gaps'], [gap(1)])
        self.assertEqual(view['advice']['provider'], 'codex')

    def test_a_plan_present_has_the_reviewer_block(self):
        self.start(); self.emit_advice(gaps=[gap(1), gap(2)])
        text = ' '.join(report.render_present(self.ledger.state_root, 'P1').split())
        self.assertIn('Người soát kế hoạch codex gpt-5.6-sol', text)
        self.assertIn(gap(1)['what'], text)

    def test_c_an_old_event_without_gaps_leaves_card_and_present_as_before(self):
        self.start(); self.emit_advice(answers=[{'id': 'Q1', 'verdict': 'ok', 'note': 'x'}])
        card = self.card()
        self.assertFalse(any(l.startswith('Người soát kế hoạch') for l in card['lines']))
        self.assertEqual(len(card['lines']), 8)                                  # head, four listings, change/choice/advisor line, buttons, card_sha
        self.assertIn('Cố vấn: gpt-5.6-sol dùng được, 0 phản đối', card['text'])
        self.assertNotIn('Người soát kế hoạch', report.render_present(self.ledger.state_root, 'P1'))


REPO = Path(__file__).resolve().parent.parent
POWERSHELL = r'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'
RECORD = ('import json, os, sys\n'
          'with open(os.environ["TRIAL_LOG"], "a", encoding="utf-8") as f: f.write(json.dumps(sys.argv[1:]) + "\\n")\n'
          'if sys.argv[1:3] == ["plan", "show"]: print(os.environ["TRIAL_SHOW"])\n'
          'sys.exit(int(os.environ.get("TRIAL_FAIL_ON") == (sys.argv[2] if len(sys.argv) > 2 else "")) * 3)\n')
USABLE_SHOW = json.dumps({'advice': {'usable': True, 'gaps': [], 'answers': [{'id': 'Q1', 'verdict': 'ok', 'note': 'fine'}]}})
NO_RULES_SHOW = json.dumps({'advice': {'usable': False, 'gaps': None, 'answers': [{'id': 'Q1', 'verdict': 'inconclusive', 'note': 'no owner-rules file'}]}})


class TrialScriptTests(unittest.TestCase):
    """scripts/thu-soatkh.ps1 against a fake `onecrew` on PATH that records its arguments: no ledger, no model, no network."""

    def run_script(self, fail_on='', show=USABLE_SHOW):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        (base / 'bin').mkdir(); (base / 'tmp').mkdir()
        (base / 'rec.py').write_text(RECORD, encoding='utf-8')
        (base / 'bin' / 'onecrew.cmd').write_text('@echo off\r\n"%TRIAL_PY%" "%TRIAL_REC%" %*\r\nexit /b %ERRORLEVEL%\r\n', encoding='ascii')
        env = {k: v for k, v in os.environ.items() if k.upper() not in ('PATH', 'TEMP', 'TMP')}
        env.update(PATH=os.pathsep.join([str(base / 'bin'), r'C:\Windows\System32', r'C:\Windows']), TEMP=str(base / 'tmp'), TMP=str(base / 'tmp'),
                   TRIAL_LOG=str(base / 'calls.jsonl'), TRIAL_PY=__import__('sys').executable, TRIAL_REC=str(base / 'rec.py'), TRIAL_FAIL_ON=fail_on, TRIAL_SHOW=show)
        done = __import__('subprocess').run([POWERSHELL, '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', str(REPO / 'scripts' / 'thu-soatkh.ps1')],
                                            cwd=str(REPO), env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=120)
        log = base / 'calls.jsonl'
        calls = [json.loads(line) for line in log.read_text(encoding='utf-8').splitlines()] if log.exists() else []
        return done, calls

    def test_a_advise_pins_the_cross_vendor_reviewer(self):
        done, calls = self.run_script()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        advise = [c for c in calls if c[:2] == ['plan', 'advise']]
        self.assertEqual(len(advise), 1, calls)
        self.assertEqual(advise[0][3:], ['--provider', 'kiro', '--model', 'gpt-5.6-sol'])
        self.assertEqual(calls[-1][:2], ['plan', 'show'])

    def test_a_stops_with_a_nonzero_exit_when_advise_fails(self):
        done, calls = self.run_script(fail_on='SOATKH-MAU-FAIL')
        self.assertEqual(done.returncode, 0)          # nothing named SOATKH-MAU-FAIL: the control run passes
        done, calls = self.run_script(fail_on='advise')
        self.assertNotEqual(done.returncode, 0)
        self.assertFalse([c for c in calls if c[:2] == ['plan', 'show']], calls)

    def test_a_rules_file_is_put_in_place_before_advise(self):
        done, calls = self.run_script()
        kinds = [c[:3] if c[:2] == ['plan', 'rules'] else c[:2] for c in calls]
        self.assertIn(['plan', 'rules', 'init'], kinds, kinds)
        self.assertLess(kinds.index(['plan', 'rules', 'init']), kinds.index(['plan', 'advise']))
        self.assertIn('plan rules init', done.stdout)          # it says which rules it used

    def test_a_unusable_advice_stops_the_script_with_the_answers(self):
        done, calls = self.run_script(show=NO_RULES_SHOW)
        self.assertNotEqual(done.returncode, 0, done.stdout)
        self.assertIn('no owner-rules file', done.stdout)
        self.assertIn('khong dung duoc', done.stdout)
        self.assertNotIn('OK: da co mot lan soat that', done.stdout)

    def test_a_advice_without_a_gaps_part_stops_the_script(self):
        done, calls = self.run_script(show=json.dumps({'advice': {'usable': True, 'gaps': None, 'answers': []}}))
        self.assertTrue([c for c in calls if c[:2] == ['plan', 'advise']], calls)      # the script ran and reached advise
        self.assertNotEqual(done.returncode, 0, done.stdout)

    def test_a_stops_when_propose_fails(self):
        done, calls = self.run_script(fail_on='propose')
        self.assertTrue([c for c in calls if c[:2] == ['plan', 'propose']], calls)      # the script ran and reached propose
        self.assertNotEqual(done.returncode, 0)
        self.assertFalse([c for c in calls if c[:2] in (['plan', 'advise'], ['plan', 'show'])], calls)


if __name__ == '__main__':
    unittest.main()
