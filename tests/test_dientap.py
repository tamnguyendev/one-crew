"""DIENTAP: cong dien tap + bang truy vet (hop dong DIENTAP). Tester viet theo giao dien ghim cua bo kiem kiem-dientap.py.

Hai lop: ca thuan (onecrew.v2.dientap, contract.validate, advisor.build_prompt) va ca di duong nguoi dung (tien trinh con chay CLI cua cay tren
so tam co owner-rules, du an tam la repo git that). Khong mang. HOME/APPDATA/TEMP rieng cho tien trinh con; bo bien CLAUDE* va ONECREW_*.
Tren cay chua co onecrew.v2.dientap moi ca moi do bang assert (khong do bang loi import)."""
import copy
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from onecrew.ledger import LedgerError
from onecrew.v2 import contract as contracts, plan_rounds
from onecrew.v2.verifiers import advisor
from tests.test_lapkh import Lapkh, PIN, AUTHOR, CLI_AUTHOR, gap, reply

try:
    from onecrew.v2 import dientap
except ImportError:
    dientap = None

REPO = Path(__file__).resolve().parents[1]
RULES = 'R1. Moi viec di qua hop dong.\n'
AUTH = 'claude-opus-5-5'
CODES = ('rehearsal_owner_steps', 'rehearsal_missing', 'rehearsal_late', 'rehearsal_tool', 'rehearsal_evidence', 'trace_missing', 'trace_no_system',
         'data_groups_missing')
TEXT_GROUPS = ('co-dau', 'ky-tu-la', 'do-dai')
PNG = b'\x89PNG\r\n\x1a\n'
G = PNG + b'\x00' * 40
LOG_OK = '\n'.join([json.dumps({'hop': 'app', 'trace': 't1', 'what': 'bam Tao chung thu'}),
                    json.dumps({'hop': 'api', 'trace': 't1', 'what': 'POST /certs', 'status': 201})])
LOG_403 = '\n'.join([json.dumps({'hop': 'app', 'trace': 't1', 'what': 'bam Ky'}), json.dumps({'hop': 'api', 'trace': 't1', 'what': 'POST /sign', 'status': 403})])
START_ENV = dict(os.environ)


# ---------------- hop dong mau ----------------
def sample(kind='visible', block=None):
    ms = [{'id': 'M1', 'title': 'Kiem tra tep tai lieu co noi dung.', 'mode': 'once', 'max_repairs': 1, 'covers': ['O1'],
           'verifier': {'type': 'command', 'config': {'argv': ['git', 'status'], 'cwd': None, 'max_minutes': 1}}},
          {'id': 'MD', 'title': 'May dien tap dung cac buoc ban se lam.', 'mode': 'once', 'max_repairs': 1, 'covers': ['O1'],
           'verifier': {'type': 'command', 'config': {'argv': ['git', 'log', '-1'], 'cwd': None, 'max_minutes': 1}}}]
    if kind == 'visible':
        ms.append({'id': 'M2', 'title': 'Ban mo app va xem man hinh dang nhap.', 'mode': 'once', 'max_repairs': 1, 'covers': ['O1'],
                   'verifier': {'type': 'owner-manual', 'config': {}}})
    c = {'schema_version': 2, 'title': 'Mau dien tap: sua chu tren man hinh dang nhap', 'size': 'S',
         'origin': {'by': 'owner', 'at': '2026-12-20', 'quote': 'sua chu tren man hinh dang nhap'},
         'understanding': {'restated_goal': 'Sua mot dong chu tren man hinh dang nhap.', 'target': {'repo': '.', 'ref': 'HEAD', 'paths': ['app', 'docs']},
                           'assumptions': [{'evidence': 'docs/a.md:1', 'text': 'Tep tai lieu co san.'}], 'confidence': 'high', 'unknowns': [],
                           'no_unknowns_because': 'Viec nho, mot tep.'},
         'preconditions': [{'id': 'P1', 'check': 'ref_resolves', 'args': {'repo': '.', 'ref': 'HEAD'}, 'why': 'Co commit.'}],
         'output': ['Dong chu moi tren man hinh dang nhap.'],
         'scope': {'owned': ['app/Login.tsx', 'docs/a.md']},
         'non_goals': ['Doi mau sac.'],
         'items': [{'id': 'I1', 'milestone': 'M1', 'source': 'D1', 'tier': 'must', 'title': 'Dong chu moi hien ra.'}],
         'decisions': [{'id': 'D1', 'choice': 'Sua tai cho.', 'alternative': 'Viet lai man hinh.', 'cost': 'Khong dang ke.'}],
         'milestones': ms, 'options': None, 'budget': {'max_calls': 20, 'time': 60}, 'attention': {'questions': 1},
         'stop': {'max_repairs_total': 2, 'max_stuck': 2},
         'presentation': {'request': 'Sua dong chu tren man hinh dang nhap.', 'user_sees': ['Man hinh dang nhap co dong chu moi.'],
                          'acceptance_steps': ['Ban mo app va thay dong chu moi, dung khong?'], 'not_doing': 'Khong doi mau sac.',
                          'guard': 'May kiem tep.', 'risk': ['Khong co.']},
         'authority': {'apply_to_project': False, 'auto_accept': [], 'branch_at': 'pinned_head', 'commands': False, 'edit': True, 'edit_tests': False,
                       'granted_actions': [], 'local_branches': [], 'self_decide': [], 'unconfined_commands': False},
         'owner_gate': {'acceptance': kind, 'amendments': 'record-minor'}, 'profile_version': None,
         'assignment': {'guide': 'Lead giao cho vai viet.', 'roles': [{'name': 'viet', 'description': 'Sua tep.', 'tools': ['Read', 'Edit'],
                                                                         'model': 'claude-sonnet-5-5', 'prompt': 'Sua dong chu.'}],
                        'models': ['claude-sonnet-5-5'], 'max_usd': 1, 'max_tokens': 100000}}
    if kind == 'internal':
        c['milestones'].append({'id': 'MR', 'title': 'Soat doc lap dong chu.', 'max_repairs': 1, 'covers': [],
                                'verifier': {'type': 'reviewer', 'config': {'provider': 'codex', 'model': 'gpt-6-astra', 'max_minutes': 5, 'criteria': [
                                    {'id': 'R1', 'question': 'File: docs/a.md. Judge only lines this diff adds or changes. Is the new line plain text? Cite file:line. Fail if not.'}]}}})
        c['presentation']['acceptance_steps'] = ['Ban xem bang gop luc phat hanh.']
    if block is not None:
        c['rehearsal'] = block
    return c


def signsdk_like():
    """Kieu SignSDK: moi moc la lenh, khong owner_gate, 2 buoc nghiem thu, giao dien C# trong src/Apps."""
    c = sample('internal')
    c['milestones'] = [x for x in c['milestones'] if x['id'] != 'MR']
    c.pop('owner_gate')
    c['presentation']['acceptance_steps'] = ['Cai app', 'Chay script nghiem thu']
    c['scope']['owned'] = ['src/Apps/CertManager.WinUI/MainPage.cs', 'docs/a.md']
    return c


SAMPLE_BLOCK = {'steps': [{'id': 'S1', 'acceptance': 1, 'milestone': 'M2', 'tool': 'app dang nhap', 'ui_path': 'Mo app > Man hinh dang nhap', 'text_input': False}],
                'rehearses': [{'milestone': 'MD', 'steps': ['S1'], 'tool': 'app dang nhap', 'evidence': ['screenshot', 'e2e_log']}],
                'scenarios': [{'step': 'S1', 'tool': 'app dang nhap', 'tests': ['tests/e2e/dang_nhap.py'], 'tier': 'system-rehearsal', 'data_groups': ['cua-so-nho']}]}
UI_NO_SHOT = copy.deepcopy(SAMPLE_BLOCK)
UI_NO_SHOT['rehearses'][0]['evidence'] = ['e2e_log']
UI_NO_SHOT_API_ONLY = copy.deepcopy(UI_NO_SHOT)
UI_NO_SHOT_API_ONLY['scenarios'][0]['tier'] = 'api'
PASSWORD_NO_ACCENT = copy.deepcopy(SAMPLE_BLOCK)
PASSWORD_NO_ACCENT['steps'][0]['text_input'] = True
PASSWORD_NO_ACCENT['scenarios'][0]['data_groups'] = ['ky-tu-la', 'do-dai', 'cua-so-nho']
BAD_BLOCKS = [('khoa la', {**SAMPLE_BLOCK, 'them': 1}),
              ('buoc tro toi moc khong co', {**SAMPLE_BLOCK, 'steps': [{**SAMPLE_BLOCK['steps'][0], 'milestone': 'M9'}]}),
              ('tang la', {**SAMPLE_BLOCK, 'scenarios': [{**SAMPLE_BLOCK['scenarios'][0], 'tier': 'thu-tay'}]}),
              ('bang chung la', {**SAMPLE_BLOCK, 'rehearses': [{**SAMPLE_BLOCK['rehearses'][0], 'evidence': ['video']}]}),
              ('id buoc trung', {**SAMPLE_BLOCK, 'steps': SAMPLE_BLOCK['steps'] * 2}),
              ('buoc nghiem thu ngoai khoang', {**SAMPLE_BLOCK, 'steps': [{**SAMPLE_BLOCK['steps'][0], 'acceptance': 2}]}),
              ('nhom du lieu la', {**SAMPLE_BLOCK, 'scenarios': [{**SAMPLE_BLOCK['scenarios'][0], 'data_groups': ['emoji']}]}),
              ('text_input khong phai bool', {**SAMPLE_BLOCK, 'steps': [{**SAMPLE_BLOCK['steps'][0], 'text_input': 'co'}]}),
              ('moc la danh sach', {**SAMPLE_BLOCK, 'steps': [{**SAMPLE_BLOCK['steps'][0], 'milestone': ['M2']}]}),
              ('moc dien tap la doi tuong', {**SAMPLE_BLOCK, 'rehearses': [{**SAMPLE_BLOCK['rehearses'][0], 'milestone': {'id': 'MD'}}]})]


# ---------------- ca thuan cho lint_codes ----------------
def m(mid, kind):
    if kind == 'command':
        return {'id': mid, 'verifier': {'type': 'command', 'config': {'argv': ['x']}}}
    if kind == 'reviewer':
        return {'id': mid, 'verifier': {'type': 'reviewer', 'config': {}}}
    return {'id': mid, 'verifier': {'type': 'owner-manual', 'config': {}}}


def S(sid='S1', ms='M2', tool='app SignSDK', acc=None, ui='Tao chung thu > Ky', text=False):
    return {'id': sid, 'acceptance': acc, 'milestone': ms, 'tool': tool, 'ui_path': ui, 'text_input': text}


def R(ms='MD', steps=('S1',), tool='app SignSDK', ev=('screenshot', 'e2e_log')):
    return {'milestone': ms, 'steps': list(steps), 'tool': tool, 'evidence': list(ev)}


def T(step='S1', tier='system-rehearsal', tool='app SignSDK', groups=('cua-so-nho',)):
    return {'step': step, 'tool': tool, 'tests': ['tests/e2e/ky.py'], 'tier': tier, 'data_groups': list(groups)}


def con(milestones, block=None, owned=('docs/a.md',), accept=None, gate=None):
    c = {'milestones': milestones, 'scope': {'owned': list(owned)}}
    if accept is not None:
        c['presentation'] = {'acceptance_steps': list(accept)}
    if gate is not None:
        c['owner_gate'] = {'acceptance': gate, 'amendments': 'record-minor'}
    if block is not None:
        c['rehearsal'] = block
    return c


STD = [m('MR', 'reviewer'), m('M1', 'command'), m('MD', 'command'), m('M2', 'owner-manual')]
GOOD = {'steps': [S()], 'rehearses': [R()], 'scenarios': [T()]}
CMD5 = [m('M1', 'command'), m('M2', 'command'), m('M3', 'command')]
TXT = {'steps': [S(text=True)], 'rehearses': [R()], 'scenarios': [T(groups=('co-dau', 'ky-tu-la', 'do-dai', 'cua-so-nho'))]}
LINT_CASES = [
    ('du', con(STD, GOOD), []),
    ('co moc chu, khong khoi', con(STD), ['rehearsal_owner_steps']),
    ('hai moc chu, mot moc khong co buoc', con(STD + [m('M3', 'owner-manual')], GOOD), ['rehearsal_owner_steps']),
    ('buoc chu khong co dien tap', con(STD, {'steps': [S()], 'rehearses': [], 'scenarios': [T()]}), ['rehearsal_missing']),
    ('dien tap SAU moc chu', con([m('MR', 'reviewer'), m('M2', 'owner-manual'), m('MD', 'command')], GOOD), ['rehearsal_late']),
    ('dien tap la moc reviewer', con(STD, {'steps': [S()], 'rehearses': [R(ms='MR')], 'scenarios': [T()]}), ['rehearsal_late']),
    ('dien tap khac cong cu', con(STD, {'steps': [S()], 'rehearses': [R(tool='curl API')], 'scenarios': [T()]}), ['rehearsal_tool']),
    ('cong cu khac hoa thuong/khoang trang van la mot', con(STD, {'steps': [S(tool='App  SignSDK')], 'rehearses': [R(tool='app signsdk')], 'scenarios': [T()]}), []),
    ('giao dien .TSX viet hoa thieu anh', con(STD, {'steps': [S()], 'rehearses': [R(ev=('e2e_log',))], 'scenarios': [T()]}, ['SRC/LOGIN.TSX']), ['rehearsal_evidence']),
    ('giao dien thu muc mobile/ thieu nhat ky', con(STD, {'steps': [S()], 'rehearses': [R(ev=('screenshot',))], 'scenarios': [T()]}, ['mobile/net/client.py']),
     ['rehearsal_evidence']),
    ('giao dien du bang chung', con(STD, GOOD, ['src/Login.tsx']), []),
    ('buoc khong co dong truy vet', con(STD, {'steps': [S()], 'rehearses': [R()], 'scenarios': []}), ['trace_missing']),
    ('chi co tang api/unit', con(STD, {'steps': [S()], 'rehearses': [R()], 'scenarios': [T(tier='api'), T(tier='unit')]}), ['trace_no_system']),
    ('khong co buoc chu, khong khoi', con([m('MR', 'reviewer'), m('M1', 'command')]), []),
    ('hai buoc, mot thieu dien tap', con(STD, {'steps': [S(), S('S2')], 'rehearses': [R()], 'scenarios': [T(), T('S2')]}), ['rehearsal_missing']),
    ('hai dong dien tap: mot sau moc chu, mot dung', con(STD + [m('MX', 'command')], {'steps': [S()], 'rehearses': [R(ms='MX'), R()], 'scenarios': [T()]}), []),
    ('giao dien, khong khoi', con(STD, None, ['app/Login.tsx']), ['rehearsal_evidence', 'rehearsal_owner_steps']),
    ('kieu SignSDK: moc lenh, khong owner_gate, co acceptance_steps, src/Apps', con(CMD5, None, ['src/Apps/CertManager.WinUI/', 'docs/a.md'], ['Cai app', 'Chay script']),
     ['rehearsal_evidence', 'rehearsal_owner_steps']),
    ('moc lenh, 2 buoc nghiem thu, khoi chi khai buoc 1', con(CMD5, {'steps': [S(ms='M3', acc=1)], 'rehearses': [R(ms='M1')], 'scenarios': [T()]},
                                                          accept=['Cai app', 'Chay script']), ['rehearsal_owner_steps']),
    ('owner_gate internal, khong khoi: khong bat', con(CMD5, None, ['app/x.tsx'], ['Ban xem bang gop.'], 'internal'), []),
    ('o nhap chu thieu ky-tu-la', con(STD, {'steps': [S(text=True)], 'rehearses': [R()], 'scenarios': [T(groups=('co-dau', 'do-dai', 'cua-so-nho'))]}), ['data_groups_missing']),
    ('o nhap chu du bon nhom', con(STD, TXT), []),
    ('nhom du lieu chi nam o dong api', con(STD, {'steps': [S(text=True)], 'rehearses': [R()],
                                                  'scenarios': [T(groups=('cua-so-nho',)), T(tier='api', groups=TEXT_GROUPS)]}), ['data_groups_missing']),
    ('system-rehearsal di bang cong cu khac', con(STD, {'steps': [S()], 'rehearses': [R()], 'scenarios': [T(tool='curl API')]}), ['trace_no_system']),
    ('owner_gate visible, thieu buoc nghiem thu 1', con(STD, GOOD, accept=['Ban mo app, dung khong?'], gate='visible'), ['rehearsal_owner_steps']),
    ('owner_gate visible, du buoc nghiem thu 1', con(STD, {**GOOD, 'steps': [S(acc=1)]}, accept=['Ban mo app, dung khong?'], gate='visible'), []),
    ('buoc dong lenh (ui_path rong) khong can cua-so-nho', con(STD, {'steps': [S(ui='')], 'rehearses': [R()], 'scenarios': [T(groups=())]}), []),
    ('buoc co cua so nhung chi thu co-dau', con(STD, {'steps': [S()], 'rehearses': [R()], 'scenarios': [T(groups=('co-dau',))]}), ['data_groups_missing']),
]
EV_CASES = [
    ('anh PNG + nhat ky app->API 2xx', G, LOG_OK, {}, []),
    ('anh khong phai PNG', b'JFIF....', LOG_OK, {}, ['shot_not_png']),
    ('anh rong', b'', LOG_OK, {}, ['shot_empty']),
    ('anh cu hon commit', G, LOG_OK, {'shot_time': 50.0}, ['shot_stale']),
    ('nhat ky chi co API', G, json.dumps({'hop': 'api', 'trace': 't1', 'status': 201}), {}, ['log_no_app']),
    ('nhat ky chi co app', G, json.dumps({'hop': 'app', 'trace': 't1', 'what': 'bam'}), {}, ['log_no_api']),
    ('API truoc app', G, '\n'.join([json.dumps({'hop': 'api', 'trace': 't1', 'status': 200}), json.dumps({'hop': 'app', 'trace': 't1'})]), {}, ['log_order']),
    ('app va API khac trace', G, '\n'.join([json.dumps({'hop': 'app', 'trace': 't1'}), json.dumps({'hop': 'api', 'trace': 't2', 'status': 200})]), {}, ['log_trace']),
    ('API tra 403', G, LOG_403, {}, ['log_api_failed']),
    ('status la chu "200"', G, '\n'.join([json.dumps({'hop': 'app', 'trace': 't1'}), json.dumps({'hop': 'api', 'trace': 't1', 'status': '200'})]), {}, ['log_api_failed']),
    ('nhat ky hong', G, 'khong phai json', {}, ['log_unreadable']),
    ('dong JSON khong phai doi tuong', G, '[1, 2]', {}, ['log_unreadable']),
]
UI_CASES = [(['docs/a.md'], False), (['src/Page.vue'], True), (['src/api/handler.py'], False), (['Android\\net\\x.py'], True),
            (['mobile/net/client.py'], True), (['app.py'], False), (['src/Apps/CertManager.Core/Models.cs'], True)]
SW_CASES = [(None, False), ('{"block": true}', True), ('\ufeff{"block": true}', True), ('{"block": "true"}', False), ('hong', False),
            ('{"block": false}', False), ('[true]', False)]
EV_OK = 'b' * 64
DECL_CASES = [
    ('bac real_trial khong bang chung', 'real_trial', {'action': 'declined'}, ['evidence_needed']),
    ('bac test_environment, bang chung rong', 'test_environment', {'action': 'declined', 'evidence': []}, ['evidence_needed']),
    ('bac real_trial, tep co that dung sha', 'real_trial', {'action': 'declined', 'evidence': [{'path': 'bang-chung/log.txt', 'sha256': EV_OK}]}, []),
    ('sha khong khop', 'real_trial', {'action': 'declined', 'evidence': [{'path': 'bang-chung/log.txt', 'sha256': 'a' * 64}]}, ['evidence_sha']),
    ('tep khong co', 'test_environment', {'action': 'declined', 'evidence': [{'path': 'bang-chung/khong-co.txt', 'sha256': EV_OK}]}, ['evidence_missing']),
    ('sha viet hoa', 'real_trial', {'action': 'declined', 'evidence': [{'path': 'bang-chung/log.txt', 'sha256': EV_OK.upper()}]}, ['evidence_bad']),
    ('bac goc missing_work khong can', 'missing_work', {'action': 'declined'}, []),
    ('fixed goc real_trial khong can', 'real_trial', {'action': 'fixed'}, []),
    ('bang chung la chu', 'real_trial', {'action': 'declined', 'evidence': 'bang-chung/log.txt'}, ['evidence_bad']),
    ('hai muc: mot dung, mot thieu tep', 'real_trial', {'action': 'declined', 'evidence': [{'path': 'bang-chung/log.txt', 'sha256': EV_OK},
                                                                                              {'path': 'x.txt', 'sha256': EV_OK}]}, ['evidence_missing']),
    ('duong dan tuyet doi dung sha', 'real_trial', {'action': 'declined', 'evidence': [{'path': 'ABS', 'sha256': EV_OK}]}, []),
]


def validated(block):
    try:
        return contracts.validate(sample('visible', block))
    except LedgerError as e:
        raise AssertionError(f'validate tu choi khoi hop le: {e}')


def codes_in(text):
    return sorted(c for c in CODES if f'[{c}]' in text)


class Pure(unittest.TestCase):
    def need(self):
        self.assertIsNotNone(dientap, 'onecrew.v2.dientap chua co')

    def test_lint_codes_cases(self):
        self.need()
        bad = []
        for name, c, want in LINT_CASES:
            try:
                got = sorted(dientap.lint_codes(copy.deepcopy(c)))
            except Exception as e:
                got = f'loi {type(e).__name__}: {e}'
            if got != want:
                bad.append((name, got, want))
        self.assertEqual(bad, [])

    def test_lint_codes_is_pure_and_sorted(self):
        self.need()
        c = con(STD, None, ['app/Login.tsx'])
        before = copy.deepcopy(c)
        got = dientap.lint_codes(c)
        self.assertEqual(c, before, 'lint_codes khong duoc sua hop dong')
        self.assertEqual(got, sorted(got))
        self.assertEqual(got, ['rehearsal_evidence', 'rehearsal_owner_steps'])

    def test_signsdk_shape_all_command_no_gate(self):
        self.need()
        c = con(CMD5, None, ['src/Apps/CertManager.WinUI/'], ['Cai app', 'Chay script'])
        self.assertNotIn('owner_gate', c)
        self.assertEqual(dientap.lint_codes(c), ['rehearsal_evidence', 'rehearsal_owner_steps'])
        c2 = con(CMD5, None, ['src/Apps/CertManager.WinUI/'], ['Cai app'], 'internal')
        self.assertEqual(dientap.lint_codes(c2), [], 'owner_gate internal: khong bat')

    def test_one_rehearsal_must_be_earlier_and_same_tool(self):
        self.need()
        # MD (truoc M2) chi goi API, MX (sau M2) dung app: khong dong nao vua dung truoc vua cung cong cu
        c = con(STD + [m('MX', 'command')], {'steps': [S()], 'rehearses': [R(tool='curl API'), R(ms='MX')], 'scenarios': [T()]})
        self.assertEqual(dientap.lint_codes(c), ['rehearsal_tool'])

    def test_internal_gate_beside_owner_manual_needs_acceptance_steps(self):
        self.need()
        c = con(STD, GOOD, accept=['Ban mo app, dung khong?'], gate='internal')
        self.assertEqual(dientap.lint_codes(c), ['rehearsal_owner_steps'], 'moc owner-manual: chu chay ca buoc nghiem thu')

    def test_switch_nested_too_deep_is_off(self):
        self.need()
        d = Path(tempfile.mkdtemp(prefix='kd-sw-')); self.addCleanup(shutil.rmtree, d, True)
        (d / 'plans').mkdir(); (d / 'plans' / 'dien-tap.json').write_text('[' * 100000 + ']' * 100000, encoding='utf-8')
        self.assertIs(dientap.blocking(d), False)

    def test_log_without_trace_links_nothing(self):
        self.need()
        log = '\n'.join([json.dumps({'hop': 'app', 'what': 'bam'}), json.dumps({'hop': 'api', 'status': 200})])
        self.assertEqual(dientap.check_evidence(PNG + b'\x00' * 8, log, {'commit_time': 1.0, 'shot_time': 2.0}), ['log_trace'])

    def test_data_groups_only_system_rehearsal_same_tool(self):
        self.need()
        want_missing = ['data_groups_missing']
        # nhom nam o dong api cung cong cu va o dong system-rehearsal khac cong cu: khong tinh
        c = con(STD, {'steps': [S(text=True)], 'rehearses': [R()],
                      'scenarios': [T(groups=('cua-so-nho',)), T(tier='api', groups=TEXT_GROUPS), T(tool='curl API', groups=TEXT_GROUPS)]})
        self.assertEqual(dientap.lint_codes(c), want_missing)
        # nhom chia tren hai dong system-rehearsal: khong dong nao di du, van thieu
        c = con(STD, {'steps': [S(text=True)], 'rehearses': [R()],
                      'scenarios': [T(groups=('co-dau', 'cua-so-nho')), T(groups=('ky-tu-la', 'do-dai'))]})
        self.assertEqual(dientap.lint_codes(c), want_missing)
        # mot dong system-rehearsal cung cong cu di du bon nhom: dat
        c = con(STD, {'steps': [S(text=True)], 'rehearses': [R()],
                      'scenarios': [T(groups=('co-dau', 'ky-tu-la', 'do-dai', 'cua-so-nho')), T(groups=('co-dau',))]})
        self.assertEqual(dientap.lint_codes(c), [])

    def test_deeply_nested_log_is_unreadable(self):
        self.need()
        log = '[' * 100000 + ']' * 100000
        self.assertIn('log_unreadable', dientap.check_evidence(PNG + b'\x00' * 8, log, {'commit_time': 1.0, 'shot_time': 2.0}))

    def test_check_evidence_cases(self):
        self.need()
        bad = []
        for name, shot, log, ctx, want in EV_CASES:
            try:
                got = sorted(dientap.check_evidence(shot, log, {'commit_time': 100.0, 'shot_time': 200.0, **ctx}))
            except Exception as e:
                got = f'loi {type(e).__name__}: {e}'
            if got != want:
                bad.append((name, got, want))
        self.assertEqual(bad, [])

    def test_ui_scope_folder_scope(self):
        self.need()
        self.assertTrue(dientap.ui_scope(['app/']), 'pham vi la ca thu muc app/')
        self.assertTrue(dientap.ui_scope(['src\\Apps\\']))
        self.assertFalse(dientap.ui_scope(['app.py']))
        self.assertFalse(dientap.ui_scope(['src/api/']))

    def test_ui_scope_cases(self):
        self.need()
        bad = [(p, w) for p, w in UI_CASES if bool(dientap.ui_scope(p)) is not w]
        self.assertEqual(bad, [])

    def test_blocking_switch(self):
        self.need()
        bad = []
        for text, want in SW_CASES:
            d = Path(tempfile.mkdtemp(prefix='dt-sw-'))
            try:
                if text is not None:
                    (d / 'plans').mkdir()
                    (d / 'plans' / 'dien-tap.json').write_bytes(text.encode('utf-8'))
                if dientap.blocking(d) is not want:
                    bad.append((text, want))
            finally:
                shutil.rmtree(d, ignore_errors=True)
        self.assertEqual(bad, [])

    def test_blocking_bom_bytes(self):
        self.need()
        d = Path(tempfile.mkdtemp(prefix='dt-bom-'))
        try:
            (d / 'plans').mkdir()
            (d / 'plans' / 'dien-tap.json').write_bytes(b'\xef\xbb\xbf{"block": true}')
            self.assertIs(dientap.blocking(d), True)
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_decline_codes_cases(self):
        self.need()
        root = Path(tempfile.mkdtemp(prefix='dt-bc-'))
        bad = []
        try:
            (root / 'bang-chung').mkdir()
            (root / 'bang-chung' / 'log.txt').write_bytes('nhật ký thử thật\n'.encode('utf-8'))
            real = hashlib.sha256((root / 'bang-chung' / 'log.txt').read_bytes()).hexdigest()
            for name, angle, answer, want in DECL_CASES:
                a = json.loads(json.dumps(answer).replace(EV_OK, real).replace('"ABS"', json.dumps(str(root / 'bang-chung' / 'log.txt'))))
                try:
                    got = sorted(dientap.decline_codes({'angle': angle, 'what': 'x', 'why': 'y', 'suggestion': 'z'}, {'gap': 1, 'reason': 'ly do', **a}, root))
                except Exception as e:
                    got = f'loi {type(e).__name__}: {e}'
                if got != want:
                    bad.append((name, got, want))
        finally:
            shutil.rmtree(root, ignore_errors=True)
        self.assertEqual(bad, [])


# ---------------- contract.validate ----------------
class ValidateTests(unittest.TestCase):
    def test_no_block_unchanged(self):
        for kind in ('visible', 'internal'):
            v = contracts.validate(sample(kind))
            self.assertNotIn('rehearsal', v, 'hop dong khong khoi khong duoc them khoa rehearsal')

    def test_valid_block_kept_verbatim(self):
        self.assertEqual(validated(SAMPLE_BLOCK).get('rehearsal'), SAMPLE_BLOCK)

    def test_bad_blocks_rejected_with_rehearsal_word(self):
        self.assertEqual(validated(SAMPLE_BLOCK).get('rehearsal'), SAMPLE_BLOCK)      # khoi hop le phai duoc nhan truoc (chong "unknown fields" cua goc)
        for name, block in BAD_BLOCKS:
            with self.subTest(name):
                with self.assertRaises(LedgerError) as caught:
                    contracts.validate(sample('visible', block))
                self.assertIn('rehearsal', str(caught.exception))


# ---------------- advisor ----------------
class AdvisorTests(unittest.TestCase):
    def test_questions_unchanged(self):
        self.assertEqual([q for q, _ in advisor.QUESTIONS], ['Q1', 'Q2', 'Q3'])

    def test_prompt_with_block_mentions_rehearsal_step_and_warning(self):
        p = advisor.build_prompt(validated(UI_NO_SHOT), RULES)
        self.assertIn('"rehearsal"', p)
        self.assertIn('Mo app > Man hinh dang nhap', p)
        self.assertIn('rehearsal_evidence', p)

    def test_prompt_without_block_shows_warning(self):
        p = advisor.build_prompt(contracts.validate(sample('visible')), RULES)
        self.assertIn('rehearsal_owner_steps', p)
        self.assertIn('rehearsal', p)

    def test_prompt_without_owner_step_has_no_rehearsal_word(self):
        p = advisor.build_prompt(contracts.validate(sample('internal')), RULES)
        self.assertNotIn('rehearsal', p)


# ---------------- di duong nguoi dung: CLI ----------------
class Cli(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(tempfile.mkdtemp(prefix='dt-lab-'))
        cls.env = {k: v for k, v in START_ENV.items() if not k.startswith(('CLAUDE', 'ONECREW_'))}
        home = cls.root / 'env'
        for sub in ('home', 'local', 'roaming', 'tmp'):
            (home / sub).mkdir(parents=True)
        cls.env.update(PYTHONDONTWRITEBYTECODE='1', PYTHONUTF8='1', HOME=str(home / 'home'), USERPROFILE=str(home / 'home'), LOCALAPPDATA=str(home / 'local'),
                       APPDATA=str(home / 'roaming'), TEMP=str(home / 'tmp'), TMP=str(home / 'tmp'), GIT_CONFIG_NOSYSTEM='1')
        cls.project = cls.root / 'du-an'
        (cls.project / 'app').mkdir(parents=True)
        (cls.project / 'docs').mkdir()
        (cls.project / 'app' / 'Login.tsx').write_text('export const T = "Dang nhap";\n', encoding='utf-8')
        (cls.project / 'docs' / 'a.md').write_text('# Tai lieu\n', encoding='utf-8')
        cls.git = shutil.which('git') or r'C:\Program Files\Git\cmd\git.exe'
        for args in (['init', '-q'], ['add', '-A'], ['-c', 'user.name=lab', '-c', 'user.email=lab@local', 'commit', '-q', '-m', 'goc']):
            subprocess.run([cls.git, *args], cwd=cls.project, env=cls.env, check=True, capture_output=True)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.root, ignore_errors=True)

    def setUp(self):
        self.n = getattr(Cli, '_n', 0) + 1
        Cli._n = self.n
        self.state = self.root / f'so{self.n}'
        (self.state / 'plans').mkdir(parents=True)
        (self.state / 'plans' / 'owner-rules.md').write_text(RULES, encoding='utf-8')

    def run_cli(self, *args, state=None):
        code = 'import sys; sys.path.insert(0, sys.argv[1]); sys.argv[1:] = sys.argv[2:]; from onecrew.cli import main; raise SystemExit(main())'
        done = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', '-c', code, str(REPO), '--project', str(self.project), '--state-root',
                               str(state or self.state), *args],
                              cwd=self.project, env=self.env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=170)
        self.out = done.stdout              # the JSON result is on stdout only (notes go to stderr)
        return done.returncode, done.stdout + done.stderr

    def file(self, name, c):
        p = self.root / f'{name}{self.n}.json'
        p.write_text(json.dumps(c, ensure_ascii=False, indent=1), encoding='utf-8')
        return str(p)

    def switch(self, data):
        (self.state / 'plans' / 'dien-tap.json').write_bytes(data)

    def lint(self, name, c):
        return self.run_cli('plan', 'lint', '--file', self.file(name, c), '--author', AUTH)

    def result(self, _text=None):
        """The JSON printed on stdout by the last command (stderr is never parsed)."""
        return json.loads(self.out)

    # --- plan lint
    def test_lint_missing_block_warns_exit0(self):
        rc, t = self.lint('thieu', sample('visible'))
        self.assertEqual(rc, 0, t[-400:])
        self.assertEqual(codes_in(t), ['rehearsal_evidence', 'rehearsal_owner_steps'], t[-600:])
        self.assertIn('[rehearsal_owner_steps] ', t)

    def test_lint_full_block_no_warning(self):
        rc, t = self.lint('du', sample('visible', SAMPLE_BLOCK))
        self.assertEqual(rc, 0, t[-400:])
        self.assertEqual(codes_in(t), [])

    def test_lint_ui_without_screenshot(self):
        rc, t = self.lint('ui', sample('visible', UI_NO_SHOT))
        self.assertEqual((rc, codes_in(t)), (0, ['rehearsal_evidence']), t[-600:])

    def test_lint_api_only_trace_and_missing_shot(self):
        rc, t = self.lint('api', sample('visible', UI_NO_SHOT_API_ONLY))
        self.assertEqual((rc, codes_in(t)), (0, ['rehearsal_evidence', 'trace_no_system']), t[-600:])

    def test_lint_password_without_accent_group(self):
        rc, t = self.lint('mk', sample('visible', PASSWORD_NO_ACCENT))
        self.assertEqual((rc, codes_in(t)), (0, ['data_groups_missing']), t[-600:])

    def test_lint_internal_no_warning(self):
        rc, t = self.lint('nb', sample('internal'))
        self.assertEqual((rc, codes_in(t)), (0, []), t[-400:])

    def test_lint_signsdk_like_all_command(self):
        rc, t = self.lint('ss', signsdk_like())
        self.assertEqual(rc, 0, t[-400:])
        self.assertEqual(codes_in(t), ['rehearsal_evidence', 'rehearsal_owner_steps'], t[-600:])

    def test_lint_without_owner_rules_no_warning(self):
        (self.state / 'plans' / 'owner-rules.md').unlink()
        rc, t = self.lint('x', sample('visible'))
        self.assertEqual(codes_in(t), [], t[-400:])

    # --- plan propose / amend
    def test_propose_switch_off_writes_with_warnings(self):
        rc, t = self.run_cli('plan', 'propose', 'MO', '--file', self.file('thieu', sample('visible')), '--author', AUTH)
        self.assertEqual(rc, 0, t[-400:])
        r = self.result(t)
        self.assertIn('rehearsal_warnings', r)
        warns = r['rehearsal_warnings']
        self.assertTrue(all(isinstance(w, str) and w.startswith('[') for w in warns), warns)
        self.assertEqual(codes_in('\n'.join(warns)), ['rehearsal_evidence', 'rehearsal_owner_steps'])
        rc2, _ = self.run_cli('plan', 'show', 'MO')
        self.assertEqual(rc2, 0)

    def test_propose_switch_on_refuses_new_incomplete(self):
        self.switch(b'\xef\xbb\xbf{"block": true}')
        rc, t = self.run_cli('plan', 'propose', 'MOI', '--file', self.file('thieu', sample('visible')), '--author', AUTH)
        self.assertNotEqual(rc, 0, t[-400:])
        self.assertIn('dien-tap.json', t)
        self.assertIn(' - [rehearsal_owner_steps]', t)
        rc2, _ = self.run_cli('plan', 'show', 'MOI')
        self.assertNotEqual(rc2, 0, 'so khong duoc ghi gi')

    def test_propose_switch_on_complete_still_writes(self):
        self.switch(b'{"block": true}')
        rc, t = self.run_cli('plan', 'propose', 'DU', '--file', self.file('du', sample('visible', SAMPLE_BLOCK)), '--author', AUTH)
        self.assertEqual(rc, 0, t[-400:])
        self.assertEqual(self.run_cli('plan', 'show', 'DU')[0], 0)

    def test_propose_switch_on_signsdk_like_refused(self):
        self.switch(b'{"block": true}')
        rc, t = self.run_cli('plan', 'propose', 'SS', '--file', self.file('ss', signsdk_like()), '--author', AUTH)
        self.assertNotEqual(rc, 0, t[-400:])
        self.assertIn('[rehearsal_owner_steps]', t)
        self.assertNotEqual(self.run_cli('plan', 'show', 'SS')[0], 0)

    def test_switch_string_true_is_off(self):
        self.switch(b'{"block": "true"}')
        rc, t = self.run_cli('plan', 'propose', 'MOI2', '--file', self.file('thieu', sample('visible')), '--author', AUTH)
        self.assertEqual(rc, 0, t[-400:])
        self.assertIn('rehearsal_warnings', self.result(t))

    def test_amend_and_reuse_existing_open_contract_not_blocked(self):
        rc, t = self.run_cli('plan', 'propose', 'MO', '--file', self.file('thieu', sample('visible')), '--author', AUTH)
        self.assertEqual(rc, 0, t[-400:])
        self.switch(b'{"block": true}')
        c2 = sample('visible')
        c2['non_goals'] = ['Doi mau sac.', 'Doi phong chu.']
        rc, t = self.run_cli('plan', 'amend', 'MO', '--file', self.file('mo2', c2), '--reason', 'sua nho', '--author', AUTH)
        self.assertEqual(rc, 0, t[-400:])
        r = self.result(t)
        self.assertIn('rehearsal_warnings', r)
        self.assertEqual(codes_in('\n'.join(r['rehearsal_warnings'])), ['rehearsal_evidence', 'rehearsal_owner_steps'])
        rc, t = self.run_cli('plan', 'propose', 'MO', '--file', self.file('mo3', c2), '--author', AUTH, '--reuse-existing')
        self.assertNotIn('dien-tap.json', t)
        self.assertIn('rehearsal_warnings', t)

    # --- rehearsal check
    def check_args(self, shot, log, commit='HEAD'):
        return ['rehearsal', 'check', '--repo', str(self.project), '--commit', commit, '--shot', str(shot), '--log', str(log)]

    def test_rehearsal_check_cases(self):
        shot, good, bad = self.root / f'anh{self.n}.png', self.root / f'dung{self.n}.jsonl', self.root / f'loi{self.n}.jsonl'
        shot.write_bytes(G)
        good.write_text(LOG_OK + '\n', encoding='utf-8')
        bad.write_text(LOG_403 + '\n', encoding='utf-8')
        later = time.time() + 120
        os.utime(shot, (later, later))
        rc, t = self.run_cli(*self.check_args(shot, good))
        self.assertEqual(rc, 0, t[-400:])
        self.assertIn(f'sha256 {hashlib.sha256(G).hexdigest()}', t)
        before = sorted(p.relative_to(self.state).as_posix() for p in self.state.rglob('*'))
        rc, t = self.run_cli(*self.check_args(shot, bad))
        self.assertEqual(rc, 1, t[-400:])
        self.assertIn('log_api_failed', t)
        self.assertIn(f'sha256 {hashlib.sha256(G).hexdigest()}', t)
        self.assertEqual(before, sorted(p.relative_to(self.state).as_posix() for p in self.state.rglob('*')), 'khong ghi gi vao so')
        os.utime(shot, (1000000, 1000000))
        rc, t = self.run_cli(*self.check_args(shot, good))
        self.assertEqual(rc, 1, t[-400:])
        self.assertIn('shot_stale', t)
        os.utime(shot, (later, later))
        rc, t = self.run_cli(*self.check_args(self.root / 'khong-co.png', good))
        self.assertEqual(rc, 2, t[-400:])
        rc, t = self.run_cli(*self.check_args(shot, self.root / 'khong-co.jsonl'))
        self.assertEqual(rc, 2, t[-400:])
        rc, t = self.run_cli(*self.check_args(shot, good, 'khongco123'))
        self.assertEqual(rc, 2, t[-400:])
        rc, t = self.run_cli(*self.check_args(shot, good, 'HEAD..HEAD'))
        self.assertEqual(rc, 2, 'mot khoang commit khong phai mot commit: ' + t[-400:])

    def test_rehearsal_check_not_png(self):
        shot, good = self.root / f'jpg{self.n}.png', self.root / f'd{self.n}.jsonl'
        shot.write_bytes(b'JFIF....')
        good.write_text(LOG_OK + '\n', encoding='utf-8')
        later = time.time() + 120
        os.utime(shot, (later, later))
        rc, t = self.run_cli(*self.check_args(shot, good))
        self.assertEqual(rc, 1, t[-400:])
        self.assertIn('shot_not_png', t)


# ---------------- plan respond: bac phai co bang chung ----------------
class Respond(Lapkh):
    def setUp(self):
        super().setUp()
        self.start(advisor=PIN)
        self.reply = reply([gap(1, 'real_trial'), gap(2, 'missing_work'), gap(3, 'test_environment')])
        self.advise()

    def refused(self, answers, code):
        before = len(self.events())
        with self.assertRaises(LedgerError) as caught:
            plan_rounds.respond(self.ledger, 'P1', answers, AUTHOR)
        text = str(caught.exception)
        self.assertTrue(text.startswith('decline_needs_evidence:') and code in text, text)
        self.assertEqual(len(self.events()), before, 'bi tu choi thi khong ghi gi')

    def evidence_file(self):
        f = Path(self.root) / 'bang-chung-thu-that.txt'
        f.write_bytes('nhật ký thử thật: app -> API 200\n'.encode('utf-8'))
        return f, {'path': f.name, 'sha256': hashlib.sha256(f.read_bytes()).hexdigest()}

    def test_decline_without_evidence_refused(self):
        self.refused([{'gap': 1, 'action': 'declined', 'reason': 'lead noi khong can'}], 'evidence_needed')
        self.refused([{'gap': 2, 'action': 'declined', 'reason': 'ngoai pham vi'}, {'gap': 3, 'action': 'declined', 'reason': 'x', 'evidence': []}], 'evidence_needed')

    def test_decline_bad_evidence_refused(self):
        _, good = self.evidence_file()
        self.refused([{'gap': 1, 'action': 'declined', 'reason': 'da thu', 'evidence': [{**good, 'sha256': '0' * 64}]}], 'evidence_sha')
        self.refused([{'gap': 1, 'action': 'declined', 'reason': 'da thu', 'evidence': [{'path': 'khong-co.txt', 'sha256': good['sha256']}]}], 'evidence_missing')

    def test_decline_with_evidence_recorded(self):
        _, good = self.evidence_file()
        before = len(self.events())
        plan_rounds.respond(self.ledger, 'P1', [{'gap': 1, 'action': 'declined', 'reason': 'da thu that', 'evidence': [good]},
                                                {'gap': 2, 'action': 'declined', 'reason': 'ngoai pham vi'}], AUTHOR)
        self.assertEqual(len(self.events()), before + 1)
        got = {r['gap']: r for r in self.answered()[-1]['responses']}
        self.assertEqual(got[1].get('evidence'), [good], 'bang chung duoc ghi kem cau tra loi')

    def test_decline_with_absolute_evidence_path(self):
        f, good = self.evidence_file()
        absolute = {'path': str(f), 'sha256': good['sha256']}
        plan_rounds.respond(self.ledger, 'P1', [{'gap': 3, 'action': 'declined', 'reason': 'da thu that', 'evidence': [absolute]}], AUTHOR)
        got = {r['gap']: r for r in self.answered()[-1]['responses']}
        self.assertEqual(got[3].get('evidence'), [absolute])

    def test_fixed_real_trial_needs_no_evidence(self):
        plan_rounds.respond(self.ledger, 'P1', [{'gap': 1, 'action': 'fixed', 'reason': 'da them buoc thu'}], AUTHOR)

    def test_cli_respond_refused_then_accepted(self):
        _, good = self.evidence_file()
        ans = Path(self.temp.name) / 'tl.json'
        ans.write_text(json.dumps({'responses': [{'gap': 3, 'action': 'declined', 'reason': 'khong can moi truong thu'}]}), encoding='utf-8')
        before = len(self.events())
        out = self.cli('plan', 'respond', 'P1', '--file', str(ans), '--author', CLI_AUTHOR)
        self.assertNotEqual(out.returncode, 0, 'qua lenh CLI cung bi tu choi')
        self.assertIn('decline_needs_evidence', out.stdout + out.stderr)
        self.assertEqual(len(self.events()), before)
        ans.write_text(json.dumps({'responses': [{'gap': 3, 'action': 'declined', 'reason': 'da thu', 'evidence': [good]}]}), encoding='utf-8')
        out = self.cli('plan', 'respond', 'P1', '--file', str(ans), '--author', CLI_AUTHOR)
        self.assertEqual(out.returncode, 0, (out.stdout + out.stderr)[-400:])
        got = {r['gap']: r for r in self.answered()[-1]['responses']}
        self.assertEqual(got[3].get('evidence'), [good])


if __name__ == '__main__':
    unittest.main()
