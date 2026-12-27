"""DUYETMUC47C on temporary ledgers (the fixtures remove the AI-session marker: run by the verdict only, never by a session). The command runs take
one minute each."""
import json
import os
import sys
from pathlib import Path
from unittest.mock import patch

from onecrew.v2 import plan as plans, providers, report, verdict
from tests.v2_fixture import PY, Fixture, plan_json

sys.path.insert(0, str(Path(__file__).resolve().parent))      # the older test modules import each other by bare name
from test_wf_rp_providers import ProviderFixture

def run_error(kind, message):
    return {'type': 'runError', 'data': {'sessionId': 's', 'stage': 'prompt', 'message': message, 'errorType': kind, 'retryErrorType': 'CLIENT_ERROR'}}


SCRIPT = '''import os, sys, time
nonce = os.environ.pop('ONECREW_GROUP_NONCE', '')
for step in sys.argv[1:]:
    if step == 'BIG': sys.stdout.write('x' * 1100000 + chr(10))
    else: print('ONECREW-GROUP', nonce, step.split(':')[0], step.split(':')[1], flush=True)
time.sleep(300)
'''


class Command(Fixture):
    def check(self, *steps, max_repairs=3, **config):
        folder = Path(self.temp.name) / 'checks'; folder.mkdir()
        script = folder / 'chk.py'
        script.write_text(SCRIPT, encoding='utf-8')
        check = {'id': 'M1', 'title': 'Groups', 'covers': ['O1'], 'max_repairs': max_repairs, 'verifier': {'type': 'command', 'config': dict(
            {'argv': [PY, str(script), *steps], 'env_inputs': [str(script)], 'max_minutes': 1, 'groups': 4}, **config)}}
        self.approved(value=plan_json(milestones=[check]))

    def run_once(self):
        return verdict.run(self.ledger, 'P1', 'M1')['milestones'][0]

    def test_a_hanging_check_is_free_twice_then_charged(self):
        self.check('1:PASS')
        seen = [self.run_once() for _ in range(3)]
        self.assertEqual([v['failures'] for v in seen], [0, 0, 1])
        self.assertEqual(len(seen[-1]['uncharged']), 2)
        self.assertEqual([v['state'] for v in seen], ['failed'] * 3)                # never a pass
        page = report.render_report(self.ledger.state_root, 'P1', project_id=self.ledger.project_id)
        self.assertIn('2 lượt không tính', ' '.join(page.split()))

    def test_a_fail_then_a_time_out_is_charged(self):
        self.check('1:PASS', '2:FAIL')
        self.assertEqual(self.run_once()['failures'], 1)

    def test_cut_output_is_charged(self):
        self.check('1:PASS', 'BIG')
        self.assertEqual(self.run_once()['failures'], 1)

    def test_a_plan_already_stopped_stays_stopped(self):
        self.check('1:FAIL', max_repairs=0)             # recorded as verdicts of before this change were: charged, no mark
        self.run_once()
        state = plans.show(self.ledger, 'P1')
        self.assertEqual(state['status'], 'stopped_with_report')


class Quota(ProviderFixture):
    def test_a_usage_limit_is_free_twice_then_charged(self):
        self.start_review('kiro', 'gpt-5.6-sol')
        script = self.fake / 'limit.py'
        script.write_text('import json\nprint(json.dumps(%r))\nraise SystemExit(1)\n' % run_error('OverageLimitReachedError', "You've reached your overage limit."), encoding='utf-8')
        with patch.dict(os.environ, {providers.CLI_ENV['kiro']: json.dumps([sys.executable, str(script)])}):
            seen = [verdict.run(self.ledger, 'P1', 'M1', self.root)['milestones'][0] for _ in range(3)]
        self.assertEqual([v['failures'] for v in seen], [0, 0, 1])
