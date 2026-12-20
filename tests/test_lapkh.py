"""LAPKH: the lead plans, at most two review-and-fix rounds (a third review is shown, never blocked), then one ask for approval; and the default plan
reviewer is Kiro gpt-5.6-sol when nothing is pinned or given and Claude wrote the plan.

The model call is replaced by a stub (round tests, advisor pinned to claude) or by fake CLIs behind .cmd files (default-reviewer tests): no test
reaches the network or a vendor. HOME, LOCALAPPDATA, APPDATA and TEMP are private directories.
test_a_* fail on a tree without the new code (by assertion); test_c_* pass on both."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from onecrew.ledger import LedgerError
from onecrew.v2 import plan as plans, chat_approval
from onecrew.v2.verifiers import advisor
from tests.v2_fixture import AUTHOR, DECISION, AdvisorFixture, answers, plan_json, sourced

try:
    from onecrew.v2 import plan_rounds
except ImportError:
    plan_rounds = None

REPO = Path(__file__).resolve().parents[1]
PIN = {'provider': 'claude', 'model': 'claude-opus-5-5'}
CLI_AUTHOR = 'claude-opus-5-5'          # differs from the fixture's AUTHOR: the CLI must record the --author it was given
SOL = ['kiro', 'gpt-5.6-sol']

FAKE_KIRO = r'''import json, os, sys, time
here = os.path.dirname(os.path.abspath(__file__))
def read(name, default=''):
    path = os.path.join(here, name)
    return open(path, encoding='utf-8').read().strip() if os.path.exists(path) else default
stdin = sys.stdin.read()
with open(os.path.join(here, 'calls.jsonl'), 'a', encoding='utf-8') as log:
    log.write(json.dumps({'argv': sys.argv[1:], 'stdin_chars': len(stdin)}) + '\n')
mode = read('mode.txt', 'ok')
def emit(*events):
    for event in events: print(json.dumps(event), flush=True)
if mode == 'fail':
    emit({'type': 'runFinished', 'data': {'status': 'error', 'error': 'KIRO-FAKE internal failure'}}); sys.exit(1)
emit({'type': 'update', 'data': {'update': {'sessionUpdate': 'agent_message_chunk', 'content': {'type': 'text', 'text': read('answer.txt')}}}},
     {'type': 'runFinished', 'data': {'status': 'success', 'stopReason': 'end_turn', 'finalTextTruncated': False}})
'''


def gap(i, angle='missing_work'):
    return {'angle': angle, 'what': f'THIEU-{i} chưa có bước thử chung', 'why': f'VI-{i} mục tiêu cần chạy được', 'suggestion': f'DE-{i} thêm bước thử'}


def reply(gaps):
    body = json.loads(answers())
    body['gaps'] = gaps
    return json.dumps(body, ensure_ascii=False)


class Lapkh(AdvisorFixture):
    def setUp(self):
        super().setUp()
        self.sandbox = Path(tempfile.mkdtemp(prefix='lapkh-')); self.addCleanup(shutil.rmtree, self.sandbox, True)
        for sub in ('home', 'local', 'roaming', 'tmp', 'bin'): (self.sandbox / sub).mkdir()
        os.environ.update(HOME=str(self.sandbox / 'home'), USERPROFILE=str(self.sandbox / 'home'), LOCALAPPDATA=str(self.sandbox / 'local'),
                          APPDATA=str(self.sandbox / 'roaming'), TEMP=str(self.sandbox / 'tmp'), TMP=str(self.sandbox / 'tmp'), PYTHONUTF8='1')
        for name in ('ONECREW_KIRO_CLI', 'ONECREW_CLAUDE_CLI', 'ONECREW_CODEX_CLI', 'CLAUDE_CODE_ENTRYPOINT'): os.environ.pop(name, None)
        patcher = patch.object(tempfile, 'tempdir', str(self.sandbox / 'tmp')); patcher.start(); self.addCleanup(patcher.stop)

    # ---- helpers for the round tests (model call = stub, advisor pinned to claude)
    def amend(self, n):
        plans.amend(self.ledger, 'P1', sourced(plan_json(title=f'Sample {n}'), decisions=[DECISION], advisor=PIN), f'sửa theo vòng {n - 1}', AUTHOR)

    def advise(self, *args):
        return advisor.advise(self.ledger, 'P1', *args).get('advice') or {}

    def view(self):
        return plans._show(self.ledger, 'P1').get('advice') or {}

    def card(self, revision):
        return chat_approval.box_card(self.root, self.ledger.state_root, 'P1', revision, None)['card']['text']

    def sha(self, revision):
        with self.ledger.transaction() as conn:
            return plans.derive(self.ledger, conn, 'P1')['revisions'][revision]['sha']

    def answered(self):
        return [p for k, p in self.events() if k == 'plan.gaps_answered']

    def cli(self, *args):
        code = 'import sys; sys.path.insert(0, sys.argv[1]); sys.argv[1:] = sys.argv[2:]; from onecrew.cli import main; raise SystemExit(main())'
        return subprocess.run([sys.executable, '-I', '-B', '-c', code, str(REPO), '--project', str(self.root), '--state-root', str(self.ledger.state_root), *args],
                              capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=300)

    # ---- helpers for the default-reviewer tests (fake kiro-cli and a Claude that only leaves a mark)
    def fake_clis(self, mode='ok'):
        b = self.sandbox / 'bin'
        (b / 'fake_kiro.py').write_text(FAKE_KIRO, encoding='utf-8')
        (b / 'kiro-cli.cmd').write_text('@echo off\r\n"%s" "%%~dp0fake_kiro.py" %%*\r\n' % sys.executable, encoding='ascii')
        (b / 'claude.cmd').write_text('@echo off\r\necho claude>>"%s"\r\nexit /b 9\r\n' % (b / 'claude-mark.txt'), encoding='ascii')
        (b / 'mode.txt').write_text(mode, encoding='utf-8')
        (b / 'answer.txt').write_text(reply([gap(1)]), encoding='utf-8')
        os.environ['PATH'] = os.pathsep.join([str(b), os.environ.get('PATH', '')])
        os.environ['ONECREW_KIRO_CLI'] = str(b / 'kiro-cli.cmd')
        os.environ['ONECREW_CLAUDE_CLI'] = str(b / 'claude.cmd')
        return b

    def kiro_calls(self):
        f = self.sandbox / 'bin' / 'calls.jsonl'
        return [json.loads(x) for x in f.read_text(encoding='utf-8').splitlines()] if f.exists() else []

    def claude_marks(self):
        f = self.sandbox / 'bin' / 'claude-mark.txt'
        return f.read_text(encoding='utf-8', errors='replace').count('claude') if f.exists() else 0

    def real_start(self, author, name='P1', **extra):
        advisor.init_rules(self.ledger)
        rules = advisor.rules_path(self.ledger)
        if '# filler' not in rules.read_text(encoding='utf-8'):       # a long prompt reaches the fake on stdin: no quote or newline crosses a .cmd line
            rules.write_text(rules.read_text(encoding='utf-8') + '\n' + '# filler line that pushes the prompt past the Kiro command-line cap\n' * 700, encoding='utf-8')
        plans.propose(self.ledger, name, sourced(plan_json(), decisions=[DECISION], **extra), author)

    def last_advised(self):
        got = [p for k, p in self.events() if k == 'plan.advised']
        return got[-1] if got else {}

    @staticmethod
    def model_of(call):
        argv = call.get('argv') or []
        return argv[argv.index('--model') + 1] if '--model' in argv else None


class RoundTests(Lapkh):
    def test_a_constants(self):
        self.assertIsNotNone(plan_rounds, 'onecrew.v2.plan_rounds is missing')
        self.assertEqual(plan_rounds.MAX_ROUNDS, 2)
        self.assertEqual(tuple(plan_rounds.ACTIONS), ('fixed', 'declined'))
        self.assertEqual(plan_rounds.MAX_REASON, 300)

    def test_a_first_review_and_the_leads_answers(self):
        self.assertIsNotNone(plan_rounds, 'onecrew.v2.plan_rounds is missing')
        self.start(advisor=PIN)
        self.reply = reply([gap(1), gap(2, 'interaction')])
        adv = self.advise()
        self.assertEqual((adv.get('round'), adv.get('max_rounds'), adv.get('max_reviews')), (1, 2, 3), adv)
        self.assertFalse(adv.get('over_rounds'))
        plan_rounds.respond(self.ledger, 'P1', [{'gap': 1, 'action': 'fixed', 'reason': 'thêm bước thử chung ở bản 2'},
                                                {'gap': 2, 'action': 'declined', 'reason': 'LYDO-A hai việc không chung tệp nào'}], AUTHOR)
        got = self.answered()
        self.assertEqual(len(got), 1, got)
        ev = got[0]
        self.assertTrue({'plan', 'revision', 'sha', 'receipt', 'responses', 'by'} <= set(ev), sorted(ev))
        self.assertEqual((ev['plan'], ev['revision'], ev['sha'], ev['by']), ('P1', 1, self.sha(1), AUTHOR))
        self.assertEqual(ev['receipt'], self.advice().get('receipt'))
        self.assertEqual(len(ev['responses']), 2)
        self.assertEqual(len(self.view().get('responses') or []), 2)
        card = self.card(1)
        self.assertIn('lượt soát 1/3', card)
        self.assertIn('LYDO-A', card)
        seg = re.split(r'THIEU-\d|·|\n', card[card.find('THIEU-1') + len('THIEU-1'):])[0] if 'THIEU-1' in card else ''
        self.assertIn('lead: đã sửa', seg, card)
        self.assertNotIn('lead chưa trả lời', seg)

    def test_a_malformed_answers_are_refused_and_write_nothing(self):
        self.assertIsNotNone(plan_rounds, 'onecrew.v2.plan_rounds is missing')
        self.start(advisor=PIN)
        self.reply = reply([gap(1), gap(2, 'interaction')])
        self.advise()
        before = len(self.events())
        bad = {'gap 3 does not exist': [{'gap': 3, 'action': 'fixed', 'reason': 'x'}],
               'unknown action': [{'gap': 1, 'action': 'maybe', 'reason': 'x'}],
               'empty reason': [{'gap': 1, 'action': 'declined', 'reason': '  '}],
               'reason of 301 characters': [{'gap': 1, 'action': 'declined', 'reason': 'x' * 301}],
               'one gap answered twice': [{'gap': 1, 'action': 'fixed', 'reason': 'a'}, {'gap': 1, 'action': 'declined', 'reason': 'b'}],
               'empty list': []}
        for key, value in bad.items():
            with self.subTest(key), self.assertRaises(LedgerError):
                plan_rounds.respond(self.ledger, 'P1', value, AUTHOR)
        self.assertEqual(len(self.events()), before)
        self.assertEqual(self.answered(), [])
        plan_rounds.respond(self.ledger, 'P1', [{'gap': 1, 'action': 'declined', 'reason': 'x' * 300}], AUTHOR)       # 300 is the cap, allowed
        self.assertEqual(len(self.answered()), 1)

    def test_a_rounds_count_revisions_with_a_usable_review(self):
        self.assertIsNotNone(plan_rounds, 'onecrew.v2.plan_rounds is missing')
        self.start(advisor=PIN)
        self.reply = reply([gap(1), gap(2, 'interaction')])
        self.assertEqual(self.advise().get('round'), 1)
        self.amend(2)
        self.reply = reply([gap(1, 'interaction')])
        adv = self.advise()
        self.assertEqual((adv.get('round'), adv.get('over_rounds')), (2, False), adv)
        self.assertEqual(self.advise().get('round'), 2, 'the same revision reviewed again adds no round')
        self.reply = 'not JSON at all'
        adv = self.advise()
        self.assertEqual(adv.get('round'), 2, 'a broken review does not count')
        self.assertFalse(adv.get('responses') or [], 'answers to the older review must not attach to a broken one')
        self.reply = reply([gap(i) for i in range(1, 4)])
        self.amend(3)
        adv = self.advise()
        self.assertEqual((adv.get('round'), adv.get('over_rounds')), (3, False), adv)

    def test_a_a_broken_first_review_is_not_a_round_and_has_no_answers_to_give(self):
        self.assertIsNotNone(plan_rounds, 'onecrew.v2.plan_rounds is missing')
        self.start(advisor=PIN)
        self.reply = 'not JSON at all'
        self.advise()
        with self.assertRaises(LedgerError):
            plan_rounds.respond(self.ledger, 'P1', [{'gap': 1, 'action': 'fixed', 'reason': 'x'}], AUTHOR)
        self.assertEqual(self.answered(), [])
        self.reply = reply([gap(1)])
        self.amend(2)
        self.assertEqual(self.advise().get('round'), 1, 'only the revision with a usable review is round 1')

    def test_a_fourth_review_is_not_blocked_and_the_card_says_so(self):
        self.assertIsNotNone(plan_rounds, 'onecrew.v2.plan_rounds is missing')
        self.start(advisor=PIN)
        self.reply = reply([gap(1)])
        for n in (1, 2, 3):
            if n > 1: self.amend(n)
            adv = self.advise()
            self.assertEqual(adv.get('round'), n, adv)
        self.assertNotIn('quá 2 vòng sửa', self.card(3))               # only the newest revision has a card
        self.amend(4)
        adv = self.advise()                                            # must not raise
        self.assertEqual(adv.get('round'), 4, adv)
        self.assertIs(adv.get('over_rounds'), True)
        self.assertIn('quá 2 vòng sửa', self.card(4))
        self.amend(5)                                                  # not reviewed yet: nothing to answer
        with self.assertRaises(LedgerError):
            plan_rounds.respond(self.ledger, 'P1', [{'gap': 1, 'action': 'fixed', 'reason': 'x'}], AUTHOR)

    def test_a_card_shows_the_reasons_and_what_the_lead_left_unanswered(self):
        self.assertIsNotNone(plan_rounds, 'onecrew.v2.plan_rounds is missing')
        self.start(advisor=PIN)
        self.reply = reply([gap(i) for i in range(1, 6)])
        self.advise()
        plan_rounds.respond(self.ledger, 'P1', [{'gap': 5, 'action': 'declined', 'reason': 'LYDO-Z ' + 'z' * 290}], AUTHOR)
        card = self.card(1)
        self.assertIn('lượt soát 1/3', card)
        self.assertIn('lead không sửa', card)
        self.assertTrue('THIEU-5' in card and 'THIEU-1' in card, card)
        self.assertLess(card.index('THIEU-5'), card.index('THIEU-1'), 'what the lead declined comes first')
        self.assertIn('LYDO-Z', card)
        self.assertNotIn('z' * 100, card, 'the reason on the card is cut at 100 characters')
        self.assertLessEqual(len(card), 2500)
        seg = card[card.find('THIEU-1'):][:200]
        self.assertIn('lead chưa trả lời', seg.split('THIEU-2')[0].split('·')[0], card)
        full = [r for r in (self.view().get('responses') or []) if r.get('gap') == 5]
        self.assertTrue(full and len(full[0].get('reason') or '') >= 290, 'plan show keeps the whole reason')
        # answering the same review again keeps the earlier answers; per gap the first answer is kept (THONGNHAT)
        plan_rounds.respond(self.ledger, 'P1', [{'gap': 1, 'action': 'fixed', 'reason': 'thêm bước thử chung'}], AUTHOR)
        with self.assertRaises(LedgerError) as caught:                 # THONGNHAT: the first answer to a gap is kept
            plan_rounds.respond(self.ledger, 'P1', [{'gap': 5, 'action': 'fixed', 'reason': 'LYDO-Y sửa luôn'}], AUTHOR)
        self.assertTrue(str(caught.exception).startswith('answer_conflict:'))
        plan_rounds.respond(self.ledger, 'P1', [{'gap': 4, 'action': 'fixed', 'reason': 'LYDO-Y sửa luôn'}], AUTHOR)
        resp = self.view().get('responses') or []
        got = {r.get('gap'): r for r in resp}
        self.assertEqual((set(got), len(resp)), ({1, 4, 5}, 3), resp)
        self.assertEqual((got[1].get('action'), got[4].get('action'), got[5].get('action')), ('fixed', 'fixed', 'declined'))
        self.assertIn('LYDO-Y', got[4].get('reason') or '')

    def test_a_plan_respond_through_the_cli(self):
        self.assertIsNotNone(plan_rounds, 'onecrew.v2.plan_rounds is missing')
        self.start(advisor=PIN)
        self.reply = reply([gap(1), gap(2, 'interaction')])
        self.advise()
        good = Path(self.temp.name) / 'answers.json'
        good.write_text(json.dumps({'responses': [{'gap': 1, 'action': 'declined', 'reason': 'LYDO-B giữ như cũ, bạn quyết'}]}, ensure_ascii=False), encoding='utf-8')
        before = len(self.events())
        p = self.cli('plan', 'respond', 'P1', '--file', str(good), '--author', CLI_AUTHOR)
        self.assertEqual(p.returncode, 0, (p.stdout + p.stderr)[-500:])
        got = self.answered()
        self.assertEqual(len(self.events()), before + 1)
        self.assertEqual((got[-1]['revision'], got[-1]['plan'], got[-1]['by'], got[-1]['sha']), (1, 'P1', CLI_AUTHOR, self.sha(1)))
        bad = Path(self.temp.name) / 'wrong.json'
        bad.write_text(json.dumps({'responses': [{'gap': 9, 'action': 'fixed', 'reason': 'x'}]}), encoding='utf-8')
        before = len(self.events())
        p = self.cli('plan', 'respond', 'P1', '--file', str(bad), '--author', AUTHOR)
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(len(self.events()), before)

    def test_c_the_card_of_an_old_advice_event_has_no_round_line(self):
        from onecrew.v2 import approval_card
        view = dict(plan='P1', revision=2, sha='b' * 64, project='C:/du-an', state_root='C:/so', output=['việc'], owned=['a.txt'], non_goals=['không'],
                    risk=['rủi ro'], previous={'revision': 1, 'reason': 'sửa', 'groups': ['items']}, choose='A', option='phương án A',
                    advice={'model': 'claude-opus-5-5', 'usable': True, 'objections': 1})          # no `gaps` key: an event from before
        card = approval_card.build(view)['text']
        self.assertIsInstance(card, str)
        self.assertTrue(card)
        for word in ('lượt soát', 'lead', 'quá 2 vòng'):
            self.assertNotIn(word, card)

    def test_c_a_pinned_claude_advisor_is_recorded_as_claude(self):
        self.start(advisor=PIN)
        self.advise()
        ev = self.last_advised()
        self.assertEqual([ev.get('provider'), ev.get('model')], ['claude', 'claude-opus-5-5'])
        self.assertTrue(ev.get('usable'))
        self.assertEqual(len(self.prompts), 1)


class DefaultReviewerTests(Lapkh):
    def test_a_claude_author_gets_kiro_by_default(self):
        b = self.fake_clis('ok')
        self.real_start(AUTHOR)
        advisor.advise(self.ledger, 'P1')
        ev, calls = self.last_advised(), self.kiro_calls()
        self.assertEqual([ev.get('provider'), ev.get('model')], SOL, ev.get('problems'))
        self.assertTrue(ev.get('usable'), ev.get('problems'))
        self.assertEqual(ev.get('independence'), 'cross_vendor')
        self.assertEqual(len(calls), 1, calls)
        self.assertEqual(self.model_of(calls[0]), 'gpt-5.6-sol')
        self.assertEqual(self.claude_marks(), 0)

    def test_a_an_author_written_as_plain_claude_is_claude_too(self):
        self.fake_clis('ok')
        self.real_start('claude')
        try:
            advisor.advise(self.ledger, 'P1'); refused = None
        except LedgerError as e:
            refused = str(e)
        self.assertIsNone(refused, refused)
        ev = self.last_advised()
        self.assertEqual([ev.get('provider'), ev.get('model')], SOL, ev.get('problems'))
        self.assertEqual(len(self.kiro_calls()), 1)
        self.assertEqual(self.claude_marks(), 0)

    def test_a_a_broken_kiro_is_inconclusive_and_never_falls_back_to_claude(self):
        self.fake_clis('fail')
        self.real_start(AUTHOR)
        advisor.advise(self.ledger, 'P1')                              # must not raise
        ev = self.last_advised()
        self.assertEqual([ev.get('provider'), ev.get('model')], SOL, ev)
        self.assertIs(ev.get('usable'), False)
        self.assertTrue(ev.get('answers') and all(a.get('verdict') == 'inconclusive' for a in ev['answers']), ev.get('answers'))
        text = (' '.join(str(a.get('note')) for a in ev['answers']) + ' ' + ' '.join(str(x) for x in (ev.get('problems') or []))).lower()
        self.assertIn('kiro', text)
        self.assertTrue(re.search(r'\bpin|--provider|--model', text), text[:300])
        self.assertEqual(self.claude_marks(), 0, 'Claude must not be called')
        self.assertNotEqual(ev.get('provider'), 'claude')

    def test_c_a_pinned_kiro_model_is_used_as_pinned(self):
        self.fake_clis('ok')
        self.real_start(AUTHOR, advisor={'provider': 'kiro', 'model': 'claude-haiku-4.5'})
        advisor.advise(self.ledger, 'P1')
        ev, calls = self.last_advised(), self.kiro_calls()
        self.assertEqual([ev.get('provider'), ev.get('model')], ['kiro', 'claude-haiku-4.5'])
        self.assertEqual([self.model_of(c) for c in calls], ['claude-haiku-4.5'])
        self.assertEqual(self.claude_marks(), 0)

    def test_c_an_author_that_is_not_claude_keeps_the_old_default(self):
        from onecrew.v2.claude_cli import default_model
        self.fake_clis('ok')
        self.real_start('gpt-5-codex')
        advisor.advise(self.ledger, 'P1')
        ev = self.last_advised()
        self.assertEqual([ev.get('provider'), ev.get('model')], ['claude', default_model()])
        self.assertEqual(self.kiro_calls(), [])


if __name__ == '__main__':
    unittest.main()
