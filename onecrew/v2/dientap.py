"""DIENTAP: a contract whose acceptance the owner runs for real declares each of those steps and a machine rehearsal of the same steps,
with the same tool, before the owner's milestone; a trace table maps each step to tests with data groups; a decline of the advisor's
real_trial or test_environment suggestion carries evidence files with their sha256.

Pure: it reads a contract, two evidence inputs, an answer and the owner's switch file; it writes nothing and imports no engine module.
The rule fires when the owner runs steps for real: an owner-manual milestone, owner_gate.acceptance visible, or no owner_gate and
presentation.acceptance_steps (the SignSDK contract of 19/12: five command milestones, the owner's steps only words). owner_gate internal
does not fire. lint_codes are warnings (lint.py, only with an owner-rules file); plan propose of a new contract refuses them only while
<state_root>/plans/dien-tap.json is {"block": true} (plan.refuse_form). decline_codes always refuse (plan_rounds).
"""
import hashlib
import json
import posixpath
from pathlib import Path

from ..ledger import LedgerError

CODES = ('rehearsal_owner_steps', 'rehearsal_missing', 'rehearsal_late', 'rehearsal_tool', 'rehearsal_evidence', 'trace_missing', 'trace_no_system',
         'data_groups_missing')
SWITCH = ('plans', 'dien-tap.json')                                  # under the state root
BLOCK_KEYS = ('steps', 'rehearses', 'scenarios')
STEP_KEYS = ('id', 'acceptance', 'milestone', 'tool', 'ui_path', 'text_input')
REHEARSE_KEYS = ('milestone', 'steps', 'tool', 'evidence')
SCENARIO_KEYS = ('step', 'tool', 'tests', 'tier', 'data_groups')
EVIDENCE = ('screenshot', 'e2e_log')
TIERS = ('unit', 'api', 'e2e', 'system-rehearsal')
TEXT_GROUPS, WINDOW_GROUP = ('co-dau', 'ky-tu-la', 'do-dai'), 'cua-so-nho'
GROUPS = TEXT_GROUPS + (WINDOW_GROUP,)
TRIAL_ANGLES = ('real_trial', 'test_environment')
UI_EXT = ('.tsx', '.jsx', '.vue', '.svelte', '.html', '.css', '.scss', '.xaml', '.axaml', '.dart', '.kt', '.swift')
UI_DIR = ('ui', 'app', 'apps', 'views', 'screens', 'pages', 'components', 'frontend', 'mobile', 'android', 'ios', 'wwwroot')
PNG = b'\x89PNG\r\n\x1a\n'
MAX_ROWS, MAX_TEXT, MAX_EVIDENCE = 40, 300, 5
_HEX = frozenset('0123456789abcdef')

TEXTS = {
    'rehearsal_owner_steps': 'Hợp đồng có bước chủ chạy thật (mốc owner-manual, owner_gate visible, hoặc bước nghiệm thu không có owner_gate) mà chưa khai '
                             'từng bước trong rehearsal.steps: mỗi bước nghiệm thu (acceptance 1..n) và mỗi mốc owner-manual cần một dòng.',
    'rehearsal_missing': 'Có bước của chủ chưa có dòng rehearsal.rehearses nào diễn tập nó.',
    'rehearsal_late': 'Bước của chủ chưa được diễn tập bởi một mốc lệnh đứng TRƯỚC mốc của bước.',
    'rehearsal_tool': 'Diễn tập dùng công cụ khác công cụ chủ dùng ở bước đó (ví dụ chỉ gọi API khi chủ dùng app).',
    'rehearsal_evidence': 'Việc có giao diện (đuôi tệp hay thư mục giao diện trong scope.owned): mỗi dòng diễn tập cần bằng chứng screenshot và e2e_log '
                          '(kiểm bằng onecrew rehearsal check).',
    'trace_missing': 'Có bước của chủ chưa có dòng nào trong bảng truy vết rehearsal.scenarios.',
    'trace_no_system': 'Có bước chưa có dòng truy vết tầng system-rehearsal cùng công cụ với bước (chỉ có test đơn vị hay API).',
    'data_groups_missing': 'Dòng system-rehearsal của bước thiếu nhóm dữ liệu: ô nhập chữ cần co-dau, ky-tu-la, do-dai; bước có cửa sổ cần cua-so-nho.',
}
NOTE = ' Chỉ là lời nhắc; khi chủ bật công tắc diễn tập, plan propose hợp đồng mới từ chối.'      # no file name: a reuse result must not name the switch


def _p(x): return posixpath.normpath(str(x).replace('\\', '/')).strip('/').casefold()
def _tool(x): return ' '.join(str(x or '').split()).casefold()


# ---- the block -------------------------------------------------------------------------------------------------------------

def _bad(text): raise LedgerError('rehearsal: ' + text)


def _rows(value, name, keys):
    if type(value) is not list or len(value) > MAX_ROWS: _bad(f'{name}: expected a list of at most {MAX_ROWS} objects.')
    for row in value:
        if type(row) is not dict or set(row) != set(keys): _bad(f'{name}: each row has exactly the keys {", ".join(keys)}.')
    return value


def _text(value, name, empty=False):
    if type(value) is not str or len(value) > MAX_TEXT or (not empty and not value.strip()):
        _bad(f'{name}: expected {"" if empty else "non-empty "}text of at most {MAX_TEXT} characters.')
    return value


def _subset(value, allowed, name):
    if type(value) is not list or any(type(v) is not str or v not in allowed for v in value) or len(set(value)) != len(value):
        _bad(f'{name}: expected a list without repeats taken from {", ".join(allowed)}.')
    return list(value)


def normalize(block, contract):
    """The block as given (a copy), or LedgerError naming rehearsal. `contract`: {milestones: [{id, ...}], presentation: {acceptance_steps}}."""
    if type(block) is not dict or set(block) != set(BLOCK_KEYS): _bad('expected an object with exactly steps, rehearses and scenarios.')
    ids = [m['id'] for m in contract.get('milestones') or []]          # a list: an unhashable milestone value is refused, never a TypeError
    n = len((contract.get('presentation') or {}).get('acceptance_steps') or [])
    steps = []
    for row in _rows(block['steps'], 'steps', STEP_KEYS):
        acc = row['acceptance']
        if acc is not None and (type(acc) is not int or not 1 <= acc <= n):
            _bad(f'steps: acceptance is null or an acceptance step number from 1 to {n}.')
        if row['milestone'] not in ids: _bad('steps: milestone names an unknown milestone.')
        if type(row['text_input']) is not bool: _bad('steps: text_input is true or false.')
        steps.append({'id': _text(row['id'], 'steps.id'), 'acceptance': acc, 'milestone': row['milestone'], 'tool': _text(row['tool'], 'steps.tool'),
                      'ui_path': _text(row['ui_path'], 'steps.ui_path', empty=True), 'text_input': row['text_input']})
    known = [s['id'] for s in steps]
    if len(set(known)) != len(known): _bad('steps: duplicate id.')
    rehearses = []
    for row in _rows(block['rehearses'], 'rehearses', REHEARSE_KEYS):
        if row['milestone'] not in ids: _bad('rehearses: milestone names an unknown milestone.')
        if type(row['steps']) is not list or not row['steps'] or any(s not in known for s in row['steps']):
            _bad('rehearses: steps is a non-empty list of step ids.')
        rehearses.append({'milestone': row['milestone'], 'steps': list(row['steps']), 'tool': _text(row['tool'], 'rehearses.tool'),
                          'evidence': _subset(row['evidence'], EVIDENCE, 'rehearses.evidence')})
    scenarios = []
    for row in _rows(block['scenarios'], 'scenarios', SCENARIO_KEYS):
        if row['step'] not in known: _bad('scenarios: step names an unknown step.')
        if row['tier'] not in TIERS: _bad('scenarios: tier is one of ' + ', '.join(TIERS) + '.')
        if type(row['tests']) is not list or len(row['tests']) > MAX_ROWS: _bad('scenarios: tests is a list of names.')
        scenarios.append({'step': row['step'], 'tool': _text(row['tool'], 'scenarios.tool'),
                          'tests': [_text(t, 'scenarios.tests') for t in row['tests']], 'tier': row['tier'],
                          'data_groups': _subset(row['data_groups'], GROUPS, 'scenarios.data_groups')})
    return {'steps': steps, 'rehearses': rehearses, 'scenarios': scenarios}


# ---- the rule --------------------------------------------------------------------------------------------------------------

def ui_scope(paths):
    """D4: a path ends with a UI file extension or sits under a UI folder name; case is ignored."""
    for raw in paths or ():
        p = _p(raw)
        folders = p.split('/') if str(raw).endswith(('/', '\\')) else p.split('/')[:-1]      # a scope 'app/' is itself a folder
        if p.endswith(UI_EXT) or any(part in UI_DIR for part in folders): return True
    return False


def owner_runs(contract):
    """D10: the owner runs steps for real: an owner-manual milestone, owner_gate visible, or no owner_gate and acceptance steps."""
    if any(m['verifier']['type'] == 'owner-manual' for m in contract['milestones']): return True
    gate = contract.get('owner_gate')
    if gate: return gate.get('acceptance') == 'visible'
    return bool((contract.get('presentation') or {}).get('acceptance_steps'))


def lint_codes(contract):
    """Sorted codes for the contract; [] when the owner runs nothing and no step is declared."""
    ms = contract['milestones']
    order = {m['id']: i for i, m in enumerate(ms)}
    kind = {m['id']: m['verifier']['type'] for m in ms}
    block = contract.get('rehearsal') or {}
    steps, reh, rows = block.get('steps') or [], block.get('rehearses') or [], block.get('scenarios') or []
    runs = owner_runs(contract)
    if not runs and not steps: return []
    out = set()
    if runs:
        accept = (contract.get('presentation') or {}).get('acceptance_steps') or []
        owners = [mid for mid in kind if kind[mid] == 'owner-manual']
        # runs: an internal gate fires only beside an owner-manual milestone, and then the owner runs the acceptance steps too
        if any(not any(s.get('acceptance') == n for s in steps) for n in range(1, len(accept) + 1)): out.add('rehearsal_owner_steps')
        if any(not any(s['milestone'] == o for s in steps) for o in owners): out.add('rehearsal_owner_steps')
    for s in steps:
        cover = [r for r in reh if s['id'] in r['steps']]
        if not cover: out.add('rehearsal_missing')
        else:
            early = [r for r in cover if kind.get(r['milestone']) == 'command' and order[r['milestone']] < order.get(s['milestone'], -1)]
            if not early: out.add('rehearsal_late')
            if not any(_tool(r['tool']) == _tool(s['tool']) for r in cover): out.add('rehearsal_tool')
            elif early and not any(_tool(r['tool']) == _tool(s['tool']) for r in early): out.add('rehearsal_tool')     # one row: earlier AND same tool
        mine = [r for r in rows if r['step'] == s['id']]
        system = [r for r in mine if r['tier'] == 'system-rehearsal' and _tool(r['tool']) == _tool(s['tool'])]
        if not mine: out.add('trace_missing')
        elif not system: out.add('trace_no_system')
        else:
            want = set(TEXT_GROUPS if s.get('text_input') else ()) | ({WINDOW_GROUP} if str(s.get('ui_path') or '').strip() else set())
            if not any(want <= set(r.get('data_groups') or []) for r in system): out.add('data_groups_missing')    # one row walks them all
    if runs and ui_scope(contract['scope']['owned']):
        if not reh or any(not set(EVIDENCE) <= set(r.get('evidence') or []) for r in reh): out.add('rehearsal_evidence')
    return sorted(out)


def warnings(contract):
    """[(code, text)] of lint_codes, for lint, plan results and the advisor."""
    return [(code, TEXTS[code] + NOTE) for code in lint_codes(contract)]


def blocking(state_root):
    """The owner's switch: True only while <state_root>/plans/dien-tap.json is {"block": true} (a BOM allowed); missing, unreadable or else: off."""
    try:
        value = json.loads(Path(state_root, *SWITCH).read_text(encoding='utf-8').lstrip('\ufeff'))
    except (OSError, ValueError, RecursionError):
        return False
    return isinstance(value, dict) and value.get('block') is True


# ---- evidence ----------------------------------------------------------------------------------------------------------------

def check_evidence(shot, log, ctx):
    """D5: sorted codes for a screenshot (bytes) and an e2e log (JSON lines {hop: app|api, trace, what, status}); ctx: commit_time, shot_time."""
    out = []
    if not shot: out.append('shot_empty')
    elif not bytes(shot).startswith(PNG): out.append('shot_not_png')
    if shot and ctx['shot_time'] < ctx['commit_time']: out.append('shot_stale')
    rows = []
    for line in str(log).splitlines():
        if not line.strip(): continue
        try: row = json.loads(line)
        except (ValueError, RecursionError): return sorted(set(out + ['log_unreadable']))     # a line nested too deep is unreadable too
        if not isinstance(row, dict): return sorted(set(out + ['log_unreadable']))
        rows.append(row)
    apps = [i for i, r in enumerate(rows) if r.get('hop') == 'app']
    apis = [i for i, r in enumerate(rows) if r.get('hop') == 'api']
    if not apps: out.append('log_no_app')
    if not apis: out.append('log_no_api')
    if apps and apis:
        def linked(a, b):                   # a missing or empty trace links nothing
            trace = rows[a].get('trace')
            return type(trace) is str and bool(trace.strip()) and trace == rows[b].get('trace')
        pairs = [(a, b) for a in apps for b in apis if a < b and linked(a, b)]
        if not pairs:
            same = any(linked(a, b) for a in apps for b in apis)
            out.append('log_order' if same else 'log_trace')
        elif not any(type(rows[b].get('status')) is int and 200 <= rows[b]['status'] < 300 for _, b in pairs): out.append('log_api_failed')
    return sorted(set(out))


def _digest(path):
    """sha256 of a file read in 1 MB blocks (an evidence file may be large)."""
    h = hashlib.sha256()
    with open(path, 'rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''): h.update(block)
    return h.hexdigest()


def decline_codes(gap, answer, project_root):
    """D12: sorted codes when `answer` declines a real_trial or test_environment gap without evidence [{path, sha256}] of real files with that sha256
    (a relative path is under `project_root`); [] otherwise."""
    if not isinstance(answer, dict) or answer.get('action') != 'declined' or (gap or {}).get('angle') not in TRIAL_ANGLES: return []
    ev = answer.get('evidence')
    if ev is None or ev == []: return ['evidence_needed']
    if type(ev) is not list or len(ev) > MAX_EVIDENCE: return ['evidence_bad']
    out = set()
    for item in ev:
        if type(item) is not dict or set(item) != {'path', 'sha256'} or type(item['path']) is not str or not item['path'].strip() \
                or len(item['path']) > MAX_TEXT \
                or type(item['sha256']) is not str or len(item['sha256']) != 64 or not set(item['sha256']) <= _HEX:
            out.add('evidence_bad'); continue
        f = Path(item['path'])
        f = f if f.is_absolute() else Path(project_root) / f
        try:
            if not f.is_file(): out.add('evidence_missing')
            elif _digest(f) != item['sha256']: out.add('evidence_sha')
        except OSError:
            out.add('evidence_missing')
    return sorted(out)
