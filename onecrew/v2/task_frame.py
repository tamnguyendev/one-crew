"""MOHINH45B (D4, D5): the frame a lead hands any model for one task, and the one gate every answer passes, whichever model gave it.

signatures(rel, text): the declarations of a file (ast for Python, a pattern for other files). check_reply(text, limit, mode): the form of an answer, one
fixed code per fault (CODES). check_applied(root, patch, owned): the patch is checked by engine_role.check_patch and every .py file it touches must still
parse after it is applied to a temporary copy; the project is not touched. `dispatch(args)` runs the engine-role verbs profile, frame and next (no ledger
row, no file is written).
"""
import argparse
import ast
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

from . import reply_frame

CODES = ('truncated', 'empty', 'no_result', 'too_long', 'no_block', 'many_blocks', 'empty_block', 'bad_hunk', 'bad_patch', 'out_of_scope', 'not_parsed')
DECL = r'^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?(?:function|class|def|func|fn|interface|struct|enum|trait|impl|type)\b'
RESULT = re.compile(r'Kết quả:[ \t]*\S.{0,299}')
TAG = re.compile(r'[a-z0-9][a-z0-9-]{0,39}')
MAX_SIGNATURES, MAX_GOAL = 200, 200
VERBS = ('profile', 'frame', 'next')


def signatures(rel, text):
    lines, found = text.splitlines(), []
    tree = None
    if rel.endswith('.py'):
        try: tree = ast.parse(text)
        except (SyntaxError, ValueError): tree = None
    if tree is not None:
        funcs = (ast.FunctionDef, ast.AsyncFunctionDef)
        nodes = [n for n in tree.body if isinstance(n, funcs + (ast.ClassDef,))]
        for cls in [n for n in tree.body if isinstance(n, ast.ClassDef)]: nodes += [m for m in cls.body if isinstance(m, funcs)]
        found = [f'{rel}:{n.lineno} {lines[n.lineno - 1].strip()}' for n in sorted(nodes, key=lambda n: n.lineno)]
    else:
        pattern = re.compile(DECL)
        found = [f'{rel}:{i} {line.strip()}' for i, line in enumerate(lines, 1) if pattern.match(line)]
    return found[:MAX_SIGNATURES]


def check_reply(text, limit, mode):
    """The code of the first fault of an answer, or None: empty, no_result (the first line is not 'Kết quả: ...'), too_long, or (mode write) the form of the diff block."""
    if not isinstance(text, str) or not text.strip(): return 'empty'
    first = next(iter(line for line in unicodedata.normalize('NFC', text).splitlines() if line.strip()), '')
    if not RESULT.fullmatch(first.strip()): return 'no_result'
    if len(text.splitlines()) > limit: return 'too_long'
    if mode == 'write':
        taken = reply_frame.take_diff(text)
        if not taken['ok']: return taken['code']
    return None


def check_applied(root, patch_bytes, owned):
    """'bad_patch' | 'out_of_scope' (engine_role.check_patch), 'not_parsed' (a .py file it touches no longer parses once applied), or None."""
    from . import engine_role
    status, _, paths = engine_role.check_patch(root, patch_bytes, owned)
    if status != 'ok': return status
    mine = [p for p in paths if p.endswith('.py')]
    if not mine: return None
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith('GIT_')}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as scratch:
        for rel in paths:
            source = Path(root) / rel
            if source.is_file():
                (Path(scratch) / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, Path(scratch) / rel)
        git = ['git', '-C', scratch]
        if subprocess.run([*git, 'init', '-q'], capture_output=True, env=env).returncode: return 'bad_patch'
        if subprocess.run([*git, 'apply', '--whitespace=nowarn', '-'], input=patch_bytes, capture_output=True, env=env).returncode: return 'bad_patch'
        for rel in mine:
            target = Path(scratch) / rel
            if not target.is_file(): continue
            try: ast.parse(target.read_bytes().decode('utf-8-sig'))
            except (SyntaxError, ValueError, UnicodeDecodeError): return 'not_parsed'
    return None


def ask_text(tag, limit, goal, files, sigs, mode):
    out = [f'onecrew-viec: {tag}', f'onecrew-gioi-han: {limit}', '## Mục tiêu', goal, '## Tệp', *([f'- {f}' for f in files] or ['- (không có)']),
           '## Chữ ký', *([f'- {s}' for s in sigs] or ['- (không có)']), '## Khuôn trả', f'Dòng đầu: Kết quả: <một dòng>. Tối đa {limit} dòng.']
    if mode == 'write': out.append('Rồi đúng một khối ```diff.')
    return '\n'.join(out) + '\n'


# ---- the verbs: engine-role profile | frame | next ---------------------------------------------------------------------------------

class _Parser(argparse.ArgumentParser):
    def error(self, message):
        from ..ledger import LedgerError
        raise LedgerError(message)


def _plan(ledger, name):
    """(state, contract, block) of the latest revision of a plan, approved or only proposed."""
    from ..ledger import LedgerError
    from . import plan as plans
    with ledger.transaction() as conn:
        state = plans.derive(ledger, conn, name)
    if state is None: raise LedgerError(f'No plan named {name}.')
    contract, _ = plans.load(ledger, state)
    if not contract.get('assignment'): raise LedgerError(f'Plan {state["name"]} has no assignment block.')
    return state, contract, contract['assignment']


def _added_roles(ledger, state, block):
    """VAICODINH46: names of the roles of `block` that the owner's approved revision does not have (added since by an amendment). Counted per plan."""
    from . import plan as plans
    owner = state.get('owner_approved') or state.get('approved')
    if not owner: return []
    before = plans.load(ledger, state, owner['revision'])[0].get('assignment') or {}      # a revision that cannot be read stops `next`, never a count of 0
    known = {r.get('name') for r in before.get('roles') or []}
    return [r['name'] for r in block.get('roles') or [] if r.get('name') not in known]


def _file(root, name):
    from ..ledger import LedgerError
    from . import engine_role
    rel, text = engine_role._file(root, name)             # the same condition `run` applies: a tracked regular file inside the project
    if len(text.encode('utf-8', 'replace')) > engine_role.PROMPT_CAP: raise LedgerError(f'--files {name}: over {engine_role.PROMPT_CAP} bytes, which `run` would refuse.')
    return rel, text


def _frame(ledger, parsed):
    from ..ledger import LedgerError
    from . import assignment, model_profile
    state, _, block = _plan(ledger, parsed.plan)
    role = next((r for r in block['roles'] if r['name'] == parsed.role), None)
    if role is None: raise LedgerError(f'Role {parsed.role} is not in the assignment block of {state["name"]} ({", ".join(r["name"] for r in block["roles"])}).')
    goal = parsed.goal
    if not goal.strip() or '\n' in goal or '\r' in goal or len(goal) > MAX_GOAL: raise LedgerError(f'--goal: one line of 1 to {MAX_GOAL} characters.')
    names = list(dict.fromkeys(f.strip() for f in parsed.files.split(',') if f.strip()))
    texts = [_file(ledger.project, f) for f in names]
    files = [rel for rel, _ in texts]
    tag = parsed.task if parsed.task is not None else hashlib.sha256((goal + '\n' + '\n'.join(files)).encode('utf-8')).hexdigest()[:12]
    if not TAG.fullmatch(tag): raise LedgerError('--task: 1 to 40 characters a-z, 0-9 and -, not starting with -.')
    engine, model = assignment.outside(role) or 'claude', role.get('model')
    if parsed.fallback is not None:       # VAICODINH46: the limit of the model `run --fallback N` would use, of the same role
        listed = role.get('fallback_models') or []
        if not 1 <= parsed.fallback <= len(listed): raise LedgerError(f'--fallback {parsed.fallback}: role {parsed.role} has {len(listed)} fallback_models.')
        model = listed[parsed.fallback - 1]
    mode = 'write' if 'tools' not in role or {'Edit', 'Write'} & set(role['tools']) else 'read'
    limit = model_profile.profile_of(ledger, engine, model)['limit']
    sigs = [s for rel, text in texts for s in signatures(rel, text)]
    return {'plan': state['name'], 'role': parsed.role, 'engine': engine, 'model': model, 'mode': mode, 'limit': limit, 'task': tag, 'files': files,
            'signatures': sigs, 'ask': ask_text(tag, limit, goal, files, sigs, mode)}


def _next(ledger, parsed):
    from ..ledger import LedgerError
    from ..snapshots import Snapshots
    from . import ladder, model_profile
    if not TAG.fullmatch(parsed.task): raise LedgerError('--task: 1 to 40 characters a-z, 0-9 and -, not starting with -.')
    state, contract, block = _plan(ledger, parsed.plan)
    store, session = Snapshots(ledger.state_root), f'engine-role:{state["name"]}'
    with ledger.transaction() as conn:
        rows = [json.loads(r[0]) for r in conn.execute("SELECT payload FROM events WHERE kind='hook.exchange' AND json_extract(payload,'$.source')='engine_role' "
                                                       "AND json_extract(payload,'$.session')=? ORDER BY seq", (session,)).fetchall()] if conn is not None else []

    def whole(row):
        try:
            if isinstance(row.get('sha'), str): return store.read_blob(row['sha']).decode('utf-8', 'replace')
        except (OSError, LedgerError): pass
        return row.get('text') or ''
    delegates = [r for r in rows if r.get('direction') == 'delegate' and (whole(r).split('\n', 1)[0].strip() == f'onecrew-viec: {parsed.task}')]
    if not delegates: raise LedgerError(f'No call of {state["name"]} carries the task {parsed.task}.')
    returns = {tuple(r.get('keys') or ()): r for r in rows if r.get('direction') == 'return'}
    history, attempts = model_profile.collect(ledger), []
    declared = model_profile.read_declared(ledger.state_root)
    for row in delegates:
        head, host = whole(row).split('\n'), row.get('host') or {}
        mode, engine, model, role = host.get('mode'), host.get('engine'), row.get('model'), (row.get('to') or {}).get('id')
        limit = int(head[1][len('onecrew-gioi-han: '):]) if len(head) > 1 and re.fullmatch(r'onecrew-gioi-han: \d+', head[1]) else None
        back = returns.get(tuple(row.get('keys') or ()))
        code = 'error' if back is None else _code(ledger, state['name'], contract, back, store, mode,
                                                     limit or model_profile.learn(history.get((engine, model), []), declared.get(model))['limit'])
        said = {'said': ' '.join(whole(back).split('\n', 1)[0].split())[:300]} if code in ladder.WAITS else {}
        if code and back is not None and not said:      # the row of a failed call is "<status>: <cause>", a blank line, the answer
            text = whole(back) if (back.get('host') or {}).get('status') == 'ok' else whole(back).partition('\n\n')[2]
            said = {'answer': ''.join(c for c in ' '.join(text.split()) if c.isprintable())[:200]}
        attempts.append({'role': role, 'model': model, 'code': code, 'limit': limit, **said})
    section, files = None, []
    for line in whole(delegates[0]).split('\n'):
        if line.startswith('## '): section = line
        elif section == '## Tệp' and line.startswith('- ') and line != '- (không có)': files.append(line[2:])
    from . import engine_role
    listed = ladder.candidates(block, attempts[-1]['role'], contract.get('milestones') or (), engine_role.sides(rows))
    got = ladder.next_step(attempts, files, listed, _added_roles(ledger, state, block), bool(block.get('equivalent_models')))
    return {'plan': state['name'], 'task': parsed.task, 'calls': len(attempts), 'last_code': attempts[-1]['code'], **got}


def _code(ledger, plan, contract, back, store, mode, limit):
    """The fault of one call, or None when it passed the gate: its status, else check_reply, else (mode write) check_applied of the kept patch."""
    host = back.get('host') or {}
    status = host.get('status')
    if status in ('truncated', 'timeout', 'quota', 'model_refused', 'error', 'out_of_scope'): return status
    if status == 'bad_patch':
        try: return json.loads(host['frame']).get('code') or 'bad_patch'
        except (KeyError, TypeError, ValueError, AttributeError): return 'bad_patch'
    if status != 'ok': return 'error'
    try:
        text = store.read_blob(back['sha']).decode('utf-8', 'replace') if isinstance(back.get('sha'), str) else back.get('text')
    except (OSError, ValueError, KeyError): text = back.get('text')
    code = check_reply(text, limit, mode)
    if code or mode != 'write': return code
    call_id = next((k.split(':', 1)[1] for k in back.get('keys') or () if isinstance(k, str) and k.startswith('engine-role:')), None)
    path = Path(ledger.state_root) / 'engine-role' / plan / f'{call_id}.patch'
    try: data = path.read_bytes()
    except OSError: return 'bad_patch'
    if hashlib.sha256(data).hexdigest() != host.get('patch'): return 'bad_patch'
    return check_applied(ledger.project, data, contract['scope']['owned'])


def dispatch(args):
    """Run `profile`, `frame` or `next` when `args` (engine-role arguments) name one: its exit code; None for any other verb."""
    command, skip = None, False
    for token in args:
        if skip: skip = False
        elif token in ('--project', '--state-root'): skip = True
        elif not token.startswith('-'):
            command = token
            break
    if command not in VERBS: return None
    from ..ledger import Ledger, LedgerError
    from . import model_profile, where
    parser = _Parser(prog='onecrew engine-role', allow_abbrev=False)
    parser.add_argument('--project', type=Path, default=Path.cwd())
    parser.add_argument('--state-root', type=Path)
    verbs = parser.add_subparsers(dest='command', required=True)
    one = verbs.add_parser('profile', allow_abbrev=False)
    one.add_argument('--model')
    one = verbs.add_parser('frame', allow_abbrev=False)
    one.add_argument('plan')
    one.add_argument('--role', required=True)
    one.add_argument('--goal', required=True)
    one.add_argument('--files', default='')
    one.add_argument('--task')
    one.add_argument('--fallback', type=int, default=None)
    one = verbs.add_parser('next', allow_abbrev=False)
    one.add_argument('plan')
    one.add_argument('--task', required=True)
    try:
        parsed = parser.parse_args(args)
        ledger = Ledger(parsed.project, where.state_root_for(parsed.project, parsed.state_root))
        value = ({'models': model_profile.entries(ledger, parsed.model)} if command == 'profile' else _frame(ledger, parsed) if command == 'frame'
                 else _next(ledger, parsed))
        code = 0
    except (LedgerError, OSError, ValueError, TypeError, sqlite3.Error) as error:
        value, code = {'error': str(error), 'type': type(error).__name__}, 2
    sys.stdout.buffer.write((json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))
    sys.stdout.flush()
    return code
