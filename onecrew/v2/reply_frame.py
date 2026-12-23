"""KHUON1: take the one ```diff block of an engine's answer and set right what is only form, never what is said.

take_diff(answer) -> {'v': 1, 'ok': bool, 'patch': str | None, 'fixed': [str], 'code': str | None, 'detail': str}.
Fixes (named in `fixed`): fence_indent, fence_title, blank_context, hunk_recount. Codes of a refusal: no_block, many_blocks, empty_block, bad_hunk.
No line is changed in any other way (trailing spaces stay); the patch returned ends with one newline.
"""
import re

VERSION = 1
CODES = ('no_block', 'many_blocks', 'empty_block', 'bad_hunk')
_OPEN = re.compile(r'^([ \t]*)```diff(.*)$')
_OTHER = re.compile(r'^[ \t]*```')
_CLOSE = re.compile(r'^[ \t]*```[ \t]*$')
_HUNK = re.compile(r'^@@ -(\d{1,9})(?:,(\d{1,9}))? \+(\d{1,9})(?:,(\d{1,9}))? @@(.*)$')


def _result(ok, patch=None, fixed=(), code=None, detail=''):
    return {'v': VERSION, 'ok': ok, 'patch': patch, 'fixed': list(fixed), 'code': code, 'detail': detail}


def _blocks(answer):
    """[(indent, title, lines)] of every closed ```diff block; other fences are skipped whole."""
    found, lines, i = [], answer.split('\n'), 0
    while i < len(lines):
        line = lines[i].rstrip('\r')
        opened = _OPEN.match(line)
        if opened or _OTHER.match(line):
            j = i + 1
            while j < len(lines) and not _CLOSE.match(lines[j].rstrip('\r')): j += 1
            if j < len(lines):
                if opened: found.append((opened.group(1), opened.group(2).strip(), lines[i + 1:j]))
                i = j
        i += 1
    return found


def _starts_header(lines, k):
    line = lines[k]
    return (line.startswith('@@ ') or line.startswith('diff --git ')
            or (line.startswith('--- ') and k + 2 < len(lines) and lines[k + 1].startswith('+++ ') and lines[k + 2].startswith('@@ ')))


def take_diff(answer):
    blocks = _blocks(answer if isinstance(answer, str) else '')
    if not blocks: return _result(False, code='no_block', detail='the answer holds 0 diff blocks, not exactly one')
    if len(blocks) > 1: return _result(False, code='many_blocks', detail=f'the answer holds {len(blocks)} diff blocks, not exactly one')
    indent, title, lines = blocks[0]
    fixed = []

    def note(name):
        if name not in fixed: fixed.append(name)
    if indent:
        lines = [l[len(indent):] if l.startswith(indent) else l for l in lines]
        note('fence_indent')
    if title: note('fence_title')
    while lines and not lines[-1].rstrip('\r'): lines.pop()
    if not lines: return _result(False, code='empty_block', detail='the ```diff block holds no line')
    out, k = [], 0
    while k < len(lines):
        line = lines[k]
        text, cr = (line[:-1], '\r') if line.endswith('\r') else (line, '')
        if not text.startswith('@@ '):
            out.append(line)
            k += 1
            continue
        match = _HUNK.match(text)
        if not match: return _result(False, code='bad_hunk', detail=f'line {k + 1}: a hunk header that cannot be read')
        k += 1
        body = []
        while k < len(lines) and not _starts_header(lines, k):
            body.append(lines[k])
            k += 1
        old = new = 0
        for n, b in enumerate(body):
            if not b.rstrip('\r'):
                body[n] = ' ' + b
                note('blank_context')
                old, new = old + 1, new + 1
            elif b[0] in ' ':
                old, new = old + 1, new + 1
            elif b[0] == '-': old += 1
            elif b[0] == '+': new += 1
            elif b[0] == '\\': pass
            else: return _result(False, code='bad_hunk', detail=f'a hunk line starts with {b[0]!r}: {b[:60]!r}')
        a, b_, c, d_, rest = match.groups()
        if (int(b_) if b_ is not None else 1) != old or (int(d_) if d_ is not None else 1) != new:
            out.append(f'@@ -{a},{old} +{c},{new} @@{rest}{cr}')
            note('hunk_recount')
        else: out.append(line)
        out.extend(body)
    return _result(True, '\n'.join(out) + '\n', fixed, None, 'fixed: ' + ', '.join(fixed) if fixed else '')


# TESTTRUOC (V7): two more kinds of answer taken the same way: one block, fixed codes, the form set right only where it is safe.
CASE_KINDS = ('behavior', 'edge', 'owner_terminal')
CASE_CODES = ('no_block', 'many_blocks', 'empty_block', 'bad_json', 'bad_case', 'dup_case', 'no_owner_case')
TEST_CODES = ('outside_tests', 'no_test')
_CASES_OPEN = re.compile(r'^([ \t]*)```cases[ \t]*$')
_CASE_ID = re.compile(r'^[A-Za-z][A-Za-z0-9_.-]{0,39}$')


def take_cases(answer):
    """The one ```cases block of an answer: a JSON list of {id, kind, given, expect}, at least one kind owner_terminal (run as the owner
    runs it, in a real terminal). -> {'v': 1, 'ok', 'cases': [...] | None, 'fixed', 'code', 'detail'}; codes CASE_CODES."""
    import json

    def out(ok, cases=None, fixed=(), code=None, detail=''):
        return {'v': VERSION, 'ok': ok, 'cases': cases, 'fixed': list(fixed), 'code': code, 'detail': detail}
    lines, found, i = (answer if isinstance(answer, str) else '').split('\n'), [], 0
    while i < len(lines):
        line = lines[i].rstrip('\r')
        opened = _CASES_OPEN.match(line)
        if opened or _OTHER.match(line):
            j = i + 1
            while j < len(lines) and not _CLOSE.match(lines[j].rstrip('\r')): j += 1
            if j < len(lines):
                if opened: found.append((opened.group(1), lines[i + 1:j]))
                i = j
        i += 1
    if len(found) != 1:
        return out(False, code='no_block' if not found else 'many_blocks', detail=f'the answer holds {len(found)} cases blocks, not exactly one')
    indent, body = found[0]
    text = '\n'.join(body).strip()
    if not text: return out(False, code='empty_block', detail='the ```cases block holds no line')
    try: cases = json.loads(text)
    except (ValueError, RecursionError) as error: return out(False, code='bad_json', detail=f'the ```cases block is not JSON: {error}')
    if not isinstance(cases, list) or not cases: return out(False, code='bad_case', detail='the ```cases block is not a list of cases')
    seen = set()
    for n, case in enumerate(cases, 1):
        if not isinstance(case, dict) or set(case) != {'id', 'kind', 'given', 'expect'}:
            return out(False, code='bad_case', detail=f'case {n}: exactly the keys id, kind, given, expect')
        if not isinstance(case['id'], str) or not _CASE_ID.fullmatch(case['id']) or case['kind'] not in CASE_KINDS:
            return out(False, code='bad_case', detail=f'case {n}: an id of letters and digits, a kind of {", ".join(CASE_KINDS)}')
        if not all(isinstance(case[k], str) and 0 < len(case[k].strip()) <= 500 for k in ('given', 'expect')):
            return out(False, code='bad_case', detail=f'case {n}: given and expect are text of 1 to 500 characters')
        if case['id'] in seen: return out(False, code='dup_case', detail=f'case id {case["id"]} twice')
        seen.add(case['id'])
    if not any(case['kind'] == 'owner_terminal' for case in cases):
        return out(False, code='no_owner_case', detail='no case of kind owner_terminal: one case runs as the owner runs it, in a real terminal')
    return out(True, cases, ['fence_indent'] if indent else [])


def _patch_files(patch):
    """Every path the headers of a patch name, as `git apply` reads them. Hunk lines are counted, so a removed "-- x" line is no header.
    A name without the a/ or b/ prefix gets a leading "?": git would strip its first folder, so it is never under tests/."""
    files, old, new = [], 0, 0
    for line in patch.split('\n'):
        line = line.rstrip('\r')
        if old > 0 or new > 0:
            if not line.startswith('\\'):
                old -= line[:1] != '+'
                new -= line[:1] != '-'
            continue
        hunk = _HUNK.match(line)
        if hunk:
            old, new = (int(n) if n is not None else 1 for n in (hunk.group(2), hunk.group(4)))
            continue
        if line.startswith('diff --git '): names = line[11:].split(' ')
        elif line.startswith(('--- ', '+++ ')): names = [line[4:].split('\t')[0].strip()]
        elif line.startswith(('rename from ', 'rename to ', 'copy from ', 'copy to ')): names = ['a/' + line.split(' ', 2)[2]]
        else: continue
        for name in names:
            if name == '/dev/null': continue
            name = name[2:] if name[:2] in ('a/', 'b/') else '?' + name
            if name not in files: files.append(name)
    return files


def take_tests(answer):
    """A test patch: the one ```diff block (take_diff, the same fixes and codes) touching only files under tests/ and adding a `def test`.
    -> take_diff's result and 'files'; codes TEST_CODES besides take_diff's."""
    got = dict(take_diff(answer), files=[])
    if not got['ok']: return got
    files = _patch_files(got['patch'])
    outside = [f for f in files if not f.startswith('tests/') or '\\' in f or ':' in f or not all(p.rstrip(' .') for p in f.split('/'))]
    if re.search(r'(?m)^(new file mode|new mode|index \S+) (120000|160000)\r?$', got['patch']): outside.append('a link (mode 120000 or 160000)')
    if not files or outside:
        return dict(got, ok=False, patch=None, code='outside_tests', detail='a test patch changes only files under tests/: ' + (', '.join(outside) or 'no file named'))
    if not re.search(r'(?m)^\+[ \t]*(async[ \t]+)?def test', got['patch']):
        return dict(got, ok=False, patch=None, code='no_test', detail='the patch adds no test (no line `def test...`)')
    return dict(got, files=files)


# TESTTRUOC (V7): tests written first must be red on the base for the right reason (a failed assertion, not an import error or a missing tool).
def red_reason(output):
    """Read the summary of a unittest run -> {'state': red | error | green | none, 'ran', 'failures', 'errors'}.
    red: at least one failure and no error; error: an error, or no summary at all; none: no test ran."""
    import re
    text = output or ''
    ran = re.findall(r'(?m)^Ran (\d+) tests? in ', text)
    got = {'state': 'error', 'ran': int(ran[-1]) if ran else 0, 'failures': 0, 'errors': 0}
    if not ran: return got
    failed = re.findall(r'(?m)^FAILED \(([^)]*)\)', text)
    for part in (failed[-1].split(',') if failed else ()):
        key, _, value = part.strip().partition('=')
        if key in ('failures', 'errors') and value.isdigit(): got[key] = int(value)
    if got['ran'] == 0: got['state'] = 'none'
    elif got['errors']: got['state'] = 'error'
    elif got['failures']: got['state'] = 'red'
    elif not failed and re.search(r'(?m)^OK\b', text): got['state'] = 'green'
    return got


def run_tests(argv, cwd, max_minutes, env=None):
    import subprocess
    try:
        done = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=max_minutes * 60)
    except subprocess.TimeoutExpired:
        return {'state': 'error', 'ran': 0, 'failures': 0, 'errors': 0}, 'timeout'
    except OSError as error:
        raise ValueError(f'testfirst: cannot start {argv[0]!r}: {error}')
    output = done.stdout + done.stderr
    got = red_reason(output)
    if got['state'] == 'green' and done.returncode: got['state'] = 'error'      # an earlier run or a later step failed
    return got, output


# Loaded by every Python process of the red run: at exit it writes the files of the modules it imported (not the interpreter's own).
_SEEN = """import atexit, os, sys
def _report(out=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'seen', str(os.getpid()))):
    own = tuple(os.path.normcase(os.path.realpath(p)) + os.sep for p in (sys.prefix, sys.base_prefix))
    files = [os.path.realpath(f) for f in (getattr(m, '__file__', None) for m in list(sys.modules.values())) if isinstance(f, str)]
    with open(out, 'w', encoding='utf-8', errors='replace') as report:
        report.write(chr(10).join(f for f in files if not os.path.normcase(f).startswith(own)))
atexit.register(_report)
_me = sys.modules.pop('sitecustomize')
sys.path = [p for p in sys.path if os.path.abspath(p or '.') != os.path.dirname(os.path.abspath(__file__))]
try: import sitecustomize
except ImportError: sys.modules['sitecustomize'] = _me
"""


def _base_env(repo, tree, trace):
    """The environment of the red run. PYTHONPATH starts with the base tree and its src/ (ahead of a .pth of an editable install), then
    the old entries, those that point into the repository moved to the same place of the base tree. `trace` holds the _SEEN hook."""
    import os
    from pathlib import Path
    env = dict(os.environ)
    parts = [str(trace), str(tree)] + ([str(Path(tree) / 'src')] if (Path(tree) / 'src').is_dir() else [])
    for part in filter(None, env.get('PYTHONPATH', '').split(os.pathsep)):
        if os.path.isabs(part):
            try: part = str(Path(tree) / Path(part).resolve().relative_to(Path(repo).resolve()))
            except ValueError: pass
        parts.append(part)
    env['PYTHONPATH'] = os.pathsep.join(parts)
    return env


def _working_modules(top, tmp, reports):
    """The module files a red run loaded from the working tree `top`, as its processes reported them."""
    import os
    root, own = (os.path.normcase(os.path.realpath(p)) + os.sep for p in (top, tmp))
    names = {name for report in reports for name in report.read_text(encoding='utf-8').split('\n')}
    return sorted(n for n in names if os.path.normcase(n).startswith(root) and not os.path.normcase(n).startswith(own))


def run_on_base(repo, base, tests, argv, *, here='.', max_minutes=10):
    """Run argv on the tree of commit `base` of `repo` with the test files `tests` (paths under `here`) laid over it, in a temp folder.
    -> (red_reason, output). Nothing is written outside the temp folder. A Python module loaded from the working tree of `repo` (an
    editable install that PYTHONPATH does not cover) gives state 'working_code'; 'checked' is False when no process reported."""
    import io, os, shutil, subprocess, tarfile, tempfile
    from pathlib import Path, PurePosixPath
    git = shutil.which('git')
    if git is None: raise ValueError('testfirst red: git not found')
    if not base or base.startswith('-'): raise ValueError('testfirst red: give a commit with --base')
    found = subprocess.run([git, '-C', str(repo), 'rev-parse', '--verify', '--quiet', base + '^{commit}'], capture_output=True, text=True)
    sha = found.stdout.strip()
    if found.returncode or len(sha) not in (40, 64): raise ValueError(f'testfirst red: {base!r} is not a commit of {repo}')
    root, laid = Path(os.path.realpath(here)), []
    for rel in tests:
        name = rel.replace('\\', '/')
        parts, full = PurePosixPath(name), Path(os.path.realpath(Path(here, name)))     # symlinks and junctions followed
        if parts.is_absolute() or '..' in parts.parts or ':' in rel or root not in full.parents or not full.is_file():
            raise ValueError(f'testfirst red: {rel!r} is not a test file under {here}')
        laid.append((name, full))
    tmp = Path(tempfile.mkdtemp(prefix='onecrew-red-'))
    try:
        tree, trace, seen = tmp / 'tree', tmp / 'trace', tmp / 'seen'
        for folder in (tree, trace, seen): folder.mkdir()
        (trace / 'sitecustomize.py').write_text(_SEEN, encoding='utf-8')
        try:
            data = subprocess.run([git, '-C', str(repo), 'archive', sha], capture_output=True, check=True).stdout
            with tarfile.open(fileobj=io.BytesIO(data)) as tar:
                tar.extractall(tree, **({'filter': 'data'} if hasattr(tarfile, 'data_filter') else {}))
            for name, full in laid:
                target = tree / name
                if Path(os.path.realpath(tree)) not in Path(os.path.realpath(target)).parents:   # a link of the base tree
                    raise ValueError(f'testfirst red: {name!r} leads out of the base tree')
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(full, target)
        except (OSError, tarfile.TarError, subprocess.CalledProcessError) as error:
            raise ValueError(f'testfirst red: cannot lay out the tree of {base!r}: {error}')
        got, output = run_tests(argv, tree, max_minutes, _base_env(repo, tree, trace))
        top = subprocess.run([git, '-C', str(repo), 'rev-parse', '--show-toplevel'], capture_output=True, text=True, encoding='utf-8').stdout.strip()
        reports = list(seen.iterdir())
        got['checked'] = bool(reports)
        working = _working_modules(top, tmp, reports) if top else []
        if working:
            got['state'] = 'working_code'
            output = output.rstrip() + '\nloaded from the working tree, not the base: ' + ', '.join(working[:5])
        return got, output
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
