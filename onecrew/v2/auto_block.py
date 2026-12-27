"""VONG1: the optional `auto` block of a contract: how one self-run round is held (model, hours, money, whether the checks run project code)."""
import re

from ..ledger import LedgerError, text_field

KEYS = {'sandbox', 'lead_model', 'max_rounds', 'max_hours', 'max_usd', 'checks_run_project_code', 'selfcheck'}
HARD = {'max_rounds': 1, 'max_hours': 8, 'max_usd': 50}       # the product's ceilings: normalize (contract.validate) refuses a bigger number, in propose, amend and lint alike
CONTROL = ('conftest.py', 'sitecustomize.py', 'usercustomize.py', 'pytest.ini', 'tox.ini', 'setup.cfg', 'pyproject.toml', 'package.json')   # files that steer a check


def _number(value, name, top):
    if type(value) not in (int, float) or not 0 < value <= top: raise LedgerError(f'auto.{name}: a number above 0 and at most the hard ceiling {top}.')
    return value


def normalize(value):
    """The block as it is kept (stable key order), or LedgerError. max_rounds is 1 here (several rounds are the next contract)."""
    if not isinstance(value, dict) or set(value) - KEYS: raise LedgerError('auto: expected an object with only ' + ', '.join(sorted(KEYS)) + '.')
    if type(value.get('max_rounds')) is not int or value['max_rounds'] != 1: raise LedgerError('auto.max_rounds: this version runs exactly one round (1).')
    if type(value.get('checks_run_project_code')) is not bool: raise LedgerError('auto.checks_run_project_code: true or false, stated.')
    out = {'lead_model': text_field(value.get('lead_model'), 'auto.lead_model', 120), 'max_rounds': 1,
           'max_hours': _number(value.get('max_hours'), 'max_hours', HARD['max_hours']), 'max_usd': _number(value.get('max_usd'), 'max_usd', HARD['max_usd']),
           'checks_run_project_code': value['checks_run_project_code']}
    if 'sandbox' in value: out['sandbox'] = text_field(value['sandbox'], 'auto.sandbox', 40)
    if 'selfcheck' in value:
        if type(value['selfcheck']) is not bool: raise LedgerError('auto.selfcheck: true or false.')
        out['selfcheck'] = value['selfcheck']
    return out


def _argv_words(contract):
    """Relative paths a command milestone runs or reads as steering (argv, env_inputs; not `inputs`, which are what is checked)."""
    words = set()
    for m in contract['milestones']:
        if m['verifier']['type'] != 'command': continue
        for part in ('argv', 'env_inputs'):
            for w in (m['verifier']['config'].get(part) or []):
                if not isinstance(w, str): continue
                w = w.replace('\\', '/')
                if w.startswith('-') or w.startswith('/') or re.match(r'^[A-Za-z]:', w): continue
                w = w.strip('/').casefold()
                while w.startswith('./'): w = w[2:]
                if w and w != '.': words.add(w)
    return words


def _wide(p):
    return p in ('', '.') or any(c in p.split('/')[0] for c in '*?')


def lint_reasons(contract):
    """[(code, text)]: what makes an `auto` contract unfit to run unseen."""
    if 'auto' not in contract: return []
    out = []
    if not contract.get('assignment'): out.append(('auto_no_assignment', 'Khối auto cần khối assignment (lead và vai).'))
    owned = [p.replace('\\', '/').strip('/').casefold() for p in contract['scope']['owned']]
    if not owned or any(_wide(p) for p in owned): out.append(('auto_scope_wide', 'scope.owned không được là "." hay quá rộng khi máy tự chạy.'))
    words = _argv_words(contract)
    hit = sorted(p for p in owned if p.rsplit('/', 1)[-1] in CONTROL
                 or any(p == w or p.startswith(w + '/') or w.startswith(p + '/') for w in words if w))
    if hit: out.append(('auto_scope_control', 'scope.owned chứa tệp điều khiển việc kiểm: ' + ', '.join(hit)))
    if (contract.get('owner_gate') or {}).get('amendments') in ('record-minor', 'record-same-goal'): out.append(('auto_record_minor', 'Việc tự chạy không cho máy tự ghi bản sửa nhỏ (record-minor).'))
    return out
