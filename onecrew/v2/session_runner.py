"""BONOI: run the parts of an approved plan as parallel unattended sessions on the OLD run machine.

Each part is a child task of the plan (task_intake.submit bound to the approved plan) with one Control attempt, run by process_core.Supervisor in
its own named Job: the Job stops the whole tree over its time, and `recover` settles what a dead controller left. An adapter only says HOW to open
a session (`Dispatcher.send(adapter, 'open_unattended', spec)` returns argv and a result reader); this module asks declarations, never a name.
The runner measures the files each part changed, merges the parts that stayed in their files with git, checks once and records it all.
"""
import json
import os
import re
import subprocess
import threading
import time
import unicodedata
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from .. import control_core, process_core, task_intake
from ..ledger import LedgerError
from . import adapters, authority, exchange, executors, managed_executor, ownership, plan as plans

PART_ID = re.compile(r'[a-z][a-z0-9-]{0,19}')
DOC_KEYS = ('parts', 'check', 'part_minutes', 'check_minutes')
MAX_MINUTES, MAX_BRIEF, MACHINE_CAP = 240, 8000, 2        # the old machine runs two attempts at once (control_core.py)
MAX_TITLE = 60
TOKEN_NAMES = ('input', 'output', 'cache_write', 'cache_read')      # what an adapter's `partial` counts
OPEN = ('reserved', 'running', 'unknown')
IDENTITY = ('-c', 'user.name=onecrew', '-c', 'user.email=onecrew@localhost')


class RunRefused(LedgerError):
    """Refused before anything was created: the message starts with the code."""


def refuse(code, text):
    raise RunRefused(f'{code}: {text}')


def child_environment():
    """The environment of this process plus the marker of a process OneCrew started; nothing is removed."""
    return ownership.child_env(dict(os.environ))


def git(where, *args, check=True):
    done = subprocess.run(['git', '-C', str(where), *args], capture_output=True, text=True, encoding='utf-8', errors='replace')
    if check and done.returncode: raise LedgerError(f'git {args[0]} failed: ' + (done.stderr or done.stdout).strip()[:300])
    return done.stdout.strip() if check else done


def _minutes(value, name):
    if type(value) not in (int, float) or not 0 < value <= MAX_MINUTES: refuse('parts_bad_input', f'{name}: a number above 0 and at most {MAX_MINUTES}.')
    return value


def check_doc(doc):
    """The parts file, normalized, or RunRefused(parts_bad_input)."""
    if not isinstance(doc, dict) or set(doc) != set(DOC_KEYS): refuse('parts_bad_input', 'the parts file takes exactly ' + ', '.join(DOC_KEYS) + '.')
    parts, seen = doc['parts'], set()
    if not isinstance(parts, list) or not parts: refuse('parts_bad_input', 'parts: a non-empty list.')
    clean = []
    for part in parts:
        if not isinstance(part, dict) or set(part) - {'title'} != {'id', 'files', 'brief'}: refuse('parts_bad_input', 'each part takes id, files, brief and, if wanted, title.')
        if not isinstance(part['id'], str) or not PART_ID.fullmatch(part['id']) or part['id'] in seen: refuse('parts_bad_input', f'part id {part["id"]!r}: a different short id such as p1.')
        seen.add(part['id'])
        if not isinstance(part['brief'], str) or not part['brief'].strip() or len(part['brief']) > MAX_BRIEF: refuse('parts_bad_input', f'{part["id"]}.brief: text up to {MAX_BRIEF} characters.')
        if not isinstance(part['files'], list) or not part['files']: refuse('parts_bad_input', f'{part["id"]}.files: a non-empty list of paths.')
        try:
            files = [authority._scope_path(f) for f in part['files']]
        except LedgerError as error:
            refuse('parts_bad_input', f'{part["id"]}.files: {error}')
        clean.append({'id': part['id'], 'files': files, 'brief': part['brief']})
        if 'title' in part:
            title = part['title']
            if (not isinstance(title, str) or any(unicodedata.category(c) in ('Cc', 'Cs', 'Zl', 'Zp') for c in title)
                    or not 0 < len(title.strip()) <= MAX_TITLE):
                refuse('parts_bad_input', f'{part["id"]}.title: one line of 1 to {MAX_TITLE} characters, without control characters.')
            clean[-1]['title'] = title.strip()
    check = doc['check']
    if (not isinstance(check, list) or not check or not all(isinstance(a, str) and a for a in check) or not os.path.isabs(check[0])
            or not check[0].lower().endswith('.exe')): refuse('parts_bad_input', 'check: an argv whose first word is the absolute path of an .exe.')
    return {'parts': clean, 'check': check, 'part_minutes': _minutes(doc['part_minutes'], 'part_minutes'), 'check_minutes': _minutes(doc['check_minutes'], 'check_minutes')}


def _plan(ledger, name):
    with ledger.transaction() as conn:
        state = plans.derive(ledger, conn, name)
    if state is None: raise LedgerError(f'Unknown plan {name}.')
    return state


def attempts_of(ledger, root):
    """Every Control attempt of the part and check tasks of this plan: {id, status, key}."""
    with ledger.transaction() as conn:
        if conn is None or not conn.execute("SELECT 1 FROM sqlite_master WHERE name='attempts'").fetchone(): return []
        return [{'id': r['id'], 'status': r['status'], 'key': r['request_key']} for r in conn.execute(
            'SELECT a.id, a.status, t.request_key FROM attempts a JOIN tasks t ON t.id=a.task_id WHERE t.project_id=? AND t.request_key LIKE ? ORDER BY a.created_at',
            (ledger.project_id, f'wf:{root}:parts-%'))]


def events_of(ledger, root):
    with ledger.transaction() as conn:
        return [(r['kind'], json.loads(r['payload'])) for r in conn.execute("SELECT kind, payload FROM events WHERE task_id=? AND kind LIKE 'parts.%' ORDER BY seq", (root,))]


def _refuse_plan(ledger, state, doc):
    """The refusals that come from the plan, its block and the project; returns (contract, block, sha)."""
    if state['status'] != 'approved': refuse('parts_plan_not_approved', f'plan {state["name"]} is {state["status"]}: the latest revision is not approved.')
    contract, sha = plans.load(ledger, state)
    block = contract.get('execution')
    if not block: refuse('parts_no_execution', 'the contract has no execution block.')
    if block['shape'] == 'team': refuse('parts_team_is_interactive', 'an agent team runs only with someone beside it; this runner opens unattended sessions.')
    adapter = adapters.TABLE.get(block['workers']['adapter'])
    if adapter is None: refuse('parts_adapter_unknown', f'adapter {block["workers"]["adapter"]} is not in the adapter table.')
    if not executors.declaration_of(adapter).supports('open_unattended'):
        refuse('parts_capability_missing', f'adapter {block["workers"]["adapter"]} did not declare open_unattended.')
    parts = doc['parts']
    if len(parts) > block['workers']['count']: refuse('parts_too_many', f'{len(parts)} parts; the contract allows {block["workers"]["count"]}.')
    for i, a in enumerate(parts):
        for b in parts[i + 1:]:
            if any(authority.owned_match(x, [y]) or authority.owned_match(y, [x]) for x in a['files'] for y in b['files']):
                refuse('parts_overlap', f'parts {a["id"]} and {b["id"]} share files.')
        for f in a['files']:
            if not authority.owned_match(f, contract['scope']['owned']): refuse('parts_outside_scope', f'{f} of part {a["id"]} is not in the contract\'s scope.owned.')
    if git(ledger.project, 'status', '--porcelain'): refuse('parts_dirty_project', 'the project has changes that are not committed.')
    open_ones = [a for a in attempts_of(ledger, state['task_id']) if a['status'] in OPEN]
    if open_ones:
        refuse('parts_unsettled', f'attempt {open_ones[0]["id"]} of an earlier run is still {open_ones[0]["status"]}; run `onecrew parts recover {state["name"]}` first.')
    return contract, block, sha


def _changed(workdir, base):
    """Paths a part changed, measured here: the working tree against HEAD (renames both ways) and what it committed itself."""
    fields = git(workdir, 'status', '--porcelain=v1', '-z', '--untracked-files=all', check=False).stdout.split('\0')   # not stripped: a status starts with a space
    paths, i = set(), 0
    while i < len(fields) and fields[i]:
        paths.add(fields[i][3:])
        if fields[i][0] in 'RC': paths.add(fields[i + 1])
        i += 2 if fields[i][0] in 'RC' else 1
    return sorted(paths | set(git(workdir, 'diff', '--name-only', base, 'HEAD').split()))


def close_execution(ledger, task, ok):
    """The execution row of a child task: 'completed' or 'failed'. A cancelled one is left as it is."""
    with ledger.transaction(write=True) as conn:
        conn.execute("UPDATE executions SET status=? WHERE task_id=? AND cancel_requested=0 AND status IN ('queued','completed','failed')",
                     ('completed' if ok else 'failed', task))


def used_tokens(partial, workdir):
    """The tokens an adapter's `partial` reads of a session that gave no result; None when it has no such function, finds nothing or fails.
    D6: whatever the adapter, the runner waits at most adapters.READ_SECONDS for it, then records none, and no error of it gets here."""
    if partial is None: return None
    return adapters.in_time(lambda deadline: _tokens(partial, workdir))


def _tokens(partial, workdir):
    """What `partial` found, the token counts only. It runs inside adapters.in_time: it may block or raise."""
    found = partial(str(workdir))
    return {name: found[name] for name in TOKEN_NAMES if type(found.get(name)) is int and found[name] >= 0} or None


def boot_time():
    """When this machine started, in seconds since the epoch; None when it cannot be read."""
    try:
        import ctypes
        ticks = ctypes.windll.kernel32.GetTickCount64
        ticks.restype = ctypes.c_ulonglong
        return time.time() - ticks() / 1000
    except Exception:
        return None


def stop_cause(started_at):
    """Why a run that nobody finished stopped: the machine started again after the run did, or only the lead's process ended."""
    try:
        boot = boot_time()
        if boot is None: return 'unknown'
        return 'machine_restarted' if boot > datetime.fromisoformat(started_at).timestamp() else 'controller_ended'
    except Exception:
        return 'unknown'


class Run:
    def __init__(self, ledger, state, block, sha, doc, dispatcher):
        self.ledger, self.state, self.block, self.sha, self.doc, self.dispatcher = ledger, state, block, sha, doc, dispatcher
        self.root, self.name = state['task_id'], state['name']
        self.adapter = block['workers']['adapter']
        self.declaration = executors.declaration_of(adapters.TABLE[self.adapter])
        try: self.writer, self.writer_refused = exchange.writer_of(self.declaration), None     # the door's reading of the adapter's declaration
        except exchange.Refused as error: self.writer, self.writer_refused = None, error.code    # the run goes on; the part's row says so
        self.tasks, self.refused = {}, {}      # part (or 'check') -> its child task id; part -> the codes the door refused its records with
        self.run ='r' + uuid.uuid4().hex[:8]
        self.base = git(ledger.project, 'rev-parse', 'HEAD')
        self.lock = threading.Lock()
        self.slots = min(block['limits']['max_parallel'], MACHINE_CAP)
        control_core.migrate(ledger)
        self.control = control_core.Control(ledger)
        self.folder = ledger.state_root / 'parts' / self.run

    def emit(self, kind, **payload):
        with self.lock, self.ledger.transaction(write=True) as conn:
            plans.emit(self.ledger, conn, self.root, kind, dict(payload, run=self.run))

    def exchange(self, part, attempt, direction, text, **extra):
        """One hand-over ('delegate') or reply ('return') of a part, through the shared door, on the plan's anchor task (the Sessions page reads
        it there). The door may refuse a record (a field or a declaration it does not accept): the run is not stopped for a record; the
        code goes to the part's `parts.part_finished` row."""
        told = direction == 'delegate'
        lead, worker = {'role': 'lead'}, {'role': 'worker', 'id': part, 'name': part}
        fields = dict(session=self.run, direction=direction, keys=[f'{self.run}:{part}'], text=text or ('(no words)' if told else '(no output)'),
                      model=self.block['workers']['model'], identity='declared', once=[part, direction, extra.get('label')],
                      host={'attempt': attempt}, **{'from': lead if told else worker, 'to': worker if told else lead}, **extra)
        try:
            if self.writer is None: raise exchange.Refused('bad_writer', self.writer_refused)
            exchange.record(self.ledger, self.root, self.writer, fields)
        except exchange.Refused as error:
            with self.lock: self.refused.setdefault(part, []).append(error.code)

    def close(self, key, ok):
        """The child task's execution row says how its work ended: 'completed' or 'failed', no longer 'queued'. A task that was never configured has
        no row; a part whose attempt is still open (state 'unknown') is never closed here: `recover` settles it."""
        task = self.tasks.get(key)
        if task is None: return
        with self.lock: close_execution(self.ledger, task, ok)

    def branch(self, part): return f'onecrew-parts/{self.run}/{part}'

    def task(self, part, brief, minutes):
        """The child task of the plan and its attempt on the old machine; None when no slot freed within the part's time. The task's goal starts
        with `<part> · `: the tracking page names a task by the head of its goal, and the whole goal is the assignment detail."""
        task = task_intake.submit(self.ledger, f'{part} · {brief}', f'wf:{self.root}:parts-{self.run}-{part}:g1', plan_selector=self.state['selector'],
                                  plan_revision=self.state['latest'], max_calls=1, max_seconds=int(minutes * 60) + 60)
        self.tasks[part] = task['id']
        execution = self.control.configure(task['id'], task['revision'], {'mode': 'parts', 'run': self.run, 'part': part})
        waited = time.monotonic()
        while True:
            try:
                return self.control.reserve(task['id'], execution['revision'], 'node-run', {'unit': 'task:' + part, 'stage': part})
            except control_core.CapacityWait:
                if time.monotonic() - waited >= minutes * 60: return None
                time.sleep(1)

    def part(self, part):
        out = {'id': part['id'], 'attempt': None, 'state': 'not_started', 'exit_code': None, 'reason': None, 'seconds': None, 'changed': [], 'outside': [],
               'spent': None, 'unit': self.declaration.token_unit, 'branch': self.branch(part['id']), 'commit': None}
        workdir, minutes, attempt = self.folder / part['id'], self.doc['part_minutes'], None
        try:
            attempt = self.task(part['id'], part['brief'], minutes)
            if attempt is None: return self.finished(out, reason='no free slot within the part\'s time')
            out['attempt'] = attempt['id']
            self.exchange(part['id'], attempt['id'], 'delegate', part['brief'], label='sent')
            launch = self.dispatcher.send(adapters.TABLE[self.adapter], 'open_unattended', {
                'run': self.run, 'part': part['id'], 'workdir': str(workdir), 'brief': part['brief'], 'files': part['files'],
                'model': self.block['workers']['model'], 'minutes': minutes})
        except Exception as error:      # nothing was opened: an attempt that was only reserved is closed as not started
            if attempt and attempt['status'] == 'reserved': self.control.finish(attempt['id'], attempt['generation'], {'reason': 'not_launched'}, not_started=True)
            return self.finished(out, reason=str(error)[:200])
        try:
            result = process_core.Supervisor(self.control).run(attempt, launch['argv'], cwd=str(workdir), stdin=part['brief'], timeout=minutes * 60,
                                                               env=child_environment())
        except Exception as error:      # the stop of the tree could not be confirmed: the attempt is unknown, and nothing runs again
            return self.finished(out, state='unknown', reason=str(error)[:200], partial=launch.get('partial'))
        out.update(exit_code=result['exit_code'], reason=result['reason'], seconds=result['seconds'])
        if result['reason']: return self.finished(out, state='stopped', partial=launch.get('partial'))
        text = Path(result['stdout']).read_text(encoding='utf-8', errors='replace')
        if result['exit_code']:
            self.exchange(part['id'], attempt['id'], 'return', Path(result['stderr']).read_text(encoding='utf-8', errors='replace')[-2000:], label='stderr')
            return self.finished(out, state='failed')
        try:
            answer = launch['parse'](text)
        except Exception as error:
            return self.finished(out, state='unknown', reason='the answer could not be read: ' + str(error)[:150], partial=launch.get('partial'))
        out['spent'] = answer['spent']
        self.exchange(part['id'], attempt['id'], 'return', answer['text'][:MAX_BRIEF], spent=answer['spent'], unit=self.declaration.token_unit, label='declared')
        out['changed'] = _changed(workdir, self.base)
        out['outside'] = [f for f in out['changed'] if not authority.owned_match(f, part['files'])]
        if out['outside']: return self.finished(out, state='outside_scope')
        if not out['changed']: return self.finished(out, state='no_change')
        if git(workdir, 'status', '--porcelain'): git(workdir, 'add', '-A'); git(workdir, *IDENTITY, 'commit', '-q', '-m', f'parts {self.run} {part["id"]}')
        out['commit'] = git(workdir, 'rev-parse', 'HEAD')
        return self.finished(out, state='done')

    def finished(self, out, state=None, reason=None, partial=None):
        """`partial`: the adapter's reader, given for a part that was opened and ended `stopped` or `unknown`: it has no spent amount, only tokens."""
        out.update(state=state or out['state'], reason=reason or out['reason'])
        tokens = used_tokens(partial, self.folder / out['id'])
        if tokens: out['tokens'] = tokens
        self.emit('parts.part_finished', part=out['id'], **{k: out[k] for k in ('attempt', 'state', 'exit_code', 'reason', 'seconds', 'changed', 'outside', 'spent', 'commit')},
                  unit=out['unit'], **({'exchange_refused': self.refused[out['id']]} if self.refused.get(out['id']) else {}), **({'tokens': tokens} if tokens else {}))
        if out['state'] != 'unknown': self.close(out['id'], out['state'] == 'done')
        return out

    def merge(self, done):
        """The parts that stayed in their files, merged with git in a worktree of their own; a conflict aborts and names the part."""
        merged, conflicts = [], []
        where = self.folder / '_merge'
        git(self.ledger.project, 'worktree', 'add', '-b', f'onecrew-parts/{self.run}-merged', str(where), self.base)
        for part in done:
            if git(where, *IDENTITY, 'merge', '--no-ff', '--no-edit', part['branch'], check=False).returncode:
                git(where, 'merge', '--abort', check=False)
                part['state'] = 'merge_conflict'
                self.close(part['id'], False)
                conflicts.append(part['id'])
            else: merged.append(part['id'])
        commit = git(where, 'rev-parse', 'HEAD')
        self.emit('parts.merged', merged=merged, conflicts=conflicts, commit=commit)
        return where, merged

    def check(self, where):
        out = {'attempt': None, 'state': 'unknown', 'exit_code': None, 'reason': None, 'seconds': None, 'tail': ''}
        try:
            attempt = self.task('check', 'check of the merged parts of run ' + self.run, self.doc['check_minutes'])
            if attempt is None: raise LedgerError('no free slot for the check')
            out['attempt'] = attempt['id']
            result = process_core.Supervisor(self.control).run(attempt, self.doc['check'], cwd=str(where), timeout=self.doc['check_minutes'] * 60, env=child_environment())
            out.update(exit_code=result['exit_code'], reason=result['reason'], seconds=result['seconds'],
                       tail=Path(result['stdout']).read_text(encoding='utf-8', errors='replace')[-2000:],
                       state='stopped' if result['reason'] else 'passed' if result['exit_code'] == 0 else 'failed')
        except Exception as error:
            out['tail'] = str(error)[:2000]
        self.emit('parts.checked', **out)
        if out['state'] != 'unknown': self.close('check', out['state'] == 'passed')
        return out


def run(ledger, plan, doc, *, dispatcher=None):
    doc = check_doc(doc)
    state = _plan(ledger, plan)
    _, block, sha = _refuse_plan(ledger, state, doc)
    go = Run(ledger, state, block, sha, doc, dispatcher or executors.Dispatcher())
    result = {'run': go.run, 'plan': go.name, 'base': go.base, 'branch': f'onecrew-parts/{go.run}-merged', 'state': 'failed', 'advanced': False, 'why': '',
              'parts': [], 'merged': [], 'check': None}
    try:
        for part in doc['parts']: git(ledger.project, 'worktree', 'add', '-b', go.branch(part['id']), str(go.folder / part['id']), go.base)
        go.emit('parts.started', plan=go.name, revision=state['latest'], sha=sha, base=go.base, adapter=go.adapter, model=block['workers']['model'],
                parts=[{k: p[k] for k in ('id', 'files', 'title') if k in p} for p in doc['parts']], max_parallel=go.slots, part_minutes=doc['part_minutes'])
        with ThreadPoolExecutor(max_workers=go.slots) as pool:
            result['parts'] = list(pool.map(go.part, doc['parts']))
        done = [p for p in result['parts'] if p['state'] == 'done']
        if done:
            where, result['merged'] = go.merge(done)
            if result['merged']: result['check'] = go.check(where)
        every = len(done) == len(result['parts']) and len(result['merged']) == len(done)
        passed = bool(result['check']) and result['check']['state'] == 'passed'
        if not every or not passed: result['why'] = 'a part did not finish in its files, or the merge or the check did not pass'
        elif git(ledger.project, 'rev-parse', 'HEAD') != go.base or git(ledger.project, 'status', '--porcelain'): result['why'] = 'the project moved while the parts ran'
        else:
            git(ledger.project, 'merge', '--ff-only', result['branch'])
            result['advanced'] = True
        result['state'] = 'done' if result['advanced'] else 'partial' if result['merged'] else 'failed'
        go.emit('parts.finished', state=result['state'], advanced=result['advanced'], branch=result['branch'], why=result['why'])
        return result
    except BaseException as stopped:
        cause = {'cause': 'interrupted'} if isinstance(stopped, KeyboardInterrupt) else {'cause': 'error', 'error': type(stopped).__name__}
        try: go.emit('parts.finished', state='failed', advanced=False, branch=result['branch'], why='the runner stopped on an error', **cause)
        except Exception: pass
        raise


RUN_OF = re.compile(r'parts-(r[0-9a-f]{8})-([a-z][a-z0-9-]*):g1$')


def _recovered_tokens(ledger, started, part, dispatcher):
    """The tokens a recovered part had used: the run's adapter is asked how it opens that part (nothing is opened) and its `partial` reads the
    part's folder. None for the check, for a run without a record of its start, and whenever the adapter has nothing to say. D6: asking how
    it opens the part (it may look for its program) and reading have one wait of adapters.READ_SECONDS together."""
    if started is None or part == 'check': return None

    def work(deadline):
        files = next(p['files'] for p in started['parts'] if p['id'] == part)
        workdir = ledger.state_root / 'parts' / started['run'] / part
        launch = dispatcher.send(adapters.TABLE[started['adapter']], 'open_unattended', {
            'run': started['run'], 'part': part, 'workdir': str(workdir), 'brief': '', 'files': files, 'model': started.get('model'),
            'minutes': started.get('part_minutes')})
        partial = launch.get('partial')
        return _tokens(partial, workdir) if partial else None

    return adapters.in_time(work)


def recover(ledger, plan, *, dispatcher=None):
    """Settle what a controller that died left: each open attempt of the parts goes through the old machine's own recovery. Never runs anything again."""
    state = _plan(ledger, plan)
    root = state['task_id']
    open_ones = [a for a in attempts_of(ledger, root) if a['status'] in OPEN]
    if not open_ones: return {'plan': state['name'], 'runs': [], 'open': 0}
    control = control_core.Control(ledger)
    started = {p['run']: p for kind, p in events_of(ledger, root) if kind == 'parts.started'}
    dispatcher = dispatcher or executors.Dispatcher()
    by_run = {}
    for attempt in open_ones:
        run_id, part = RUN_OF.search(attempt['key']).groups()
        recovered = managed_executor.recover_contained(control, attempt['id'])
        after = control.attempt(attempt['id'])['status']
        # open_ones come from attempts_of(root): only attempts of the part and check tasks that a Run created (request_key wf:<root>:parts-<run>-<part>:g1).
        # Each was still open, so its part never reported a result: once the attempt is settled, its task is failed.
        if after == 'settled': close_execution(ledger, control.attempt(attempt['id'])['task_id'], False)
        entry = {'id': part, 'attempt': attempt['id'], 'before': attempt['status'], 'state': after, 'cleanup': recovered.get('cleanup')}
        tokens = _recovered_tokens(ledger, started.get(run_id), part, dispatcher) if after == 'settled' else None
        if tokens: entry['tokens'] = tokens
        by_run.setdefault(run_id, []).append(entry)
    ended = {p['run'] for kind, p in events_of(ledger, root) if kind == 'parts.finished'}
    for run_id, parts in by_run.items():
        cause = stop_cause(started.get(run_id, {}).get('at'))
        with ledger.transaction(write=True) as conn:
            plans.emit(ledger, conn, root, 'parts.recovered', {'run': run_id, 'parts': parts, 'cause': cause})
            if run_id not in ended and all(p['state'] == 'settled' for p in parts):
                plans.emit(ledger, conn, root, 'parts.finished', {'run': run_id, 'state': 'interrupted', 'advanced': False, 'branch': None,
                                                                   'why': 'the run stopped before it finished; recovered', 'cause': cause})
    still = [a for a in attempts_of(ledger, root) if a['status'] in OPEN]
    return {'plan': state['name'], 'runs': [{'run': r, 'parts': p} for r, p in by_run.items()], 'open': len(still)}


def show(ledger, plan):
    """The runs of a plan, read from its parts.* records: per part what it was told, what it answered, what it cost, and its attempt's state."""
    root = _plan(ledger, plan)['task_id']
    status = {a['id']: a['status'] for a in attempts_of(ledger, root)}
    runs = {}
    for kind, p in events_of(ledger, root):
        if kind == 'parts.started':
            runs[p['run']] = {'run': p['run'], 'base': p['base'], 'adapter': p['adapter'], 'state': 'open', 'advanced': False,
                              'parts': {i['id']: {'id': i['id'], 'attempt': None, 'attempt_status': None, 'state': 'open', 'spent': None, 'unit': None,
                                                  'brief': None, 'answer': None} for i in p['parts']}}
        elif p.get('run') in runs and kind == 'parts.finished': runs[p['run']].update(state=p['state'], advanced=p['advanced'])
        elif p.get('run') in runs and kind == 'parts.part_finished':
            runs[p['run']]['parts'][p['part']].update(attempt=p['attempt'], state=p['state'], spent=p['spent'], unit=p['unit'])
        elif p.get('run') in runs and kind == 'parts.exchange':      # a run of an older release wrote its exchanges as parts.exchange
            runs[p['run']]['parts'][p['part']].update(**({'brief': p['text']} if p['direction'] == 'to_part' else {'answer': p['text']}), attempt=p['attempt'])
    with ledger.transaction() as conn:       # a later one writes them through the shared door, on the same task
        records = [json.loads(r['payload']) for r in conn.execute('SELECT payload FROM events WHERE task_id=? AND kind=? ORDER BY seq', (root, exchange.KIND))]
    for r in records:
        part = runs.get(r['session'], {}).get('parts', {}).get((r['to'] if r['direction'] == 'delegate' else r['from']).get('id'))
        if part is None: continue
        part.update({'brief': r['text']} if r['direction'] == 'delegate' else {'answer': r['text']})
        part['attempt'] = part['attempt'] or (r.get('host') or {}).get('attempt')      # a part still open has no parts.part_finished row: the hand-over names its attempt
    for entry in runs.values():
        for part in entry['parts'].values(): part['attempt_status'] = status.get(part['attempt'])
        entry['parts'] = list(entry['parts'].values())
    return list(runs.values())


def main(argv=None):
    """`onecrew parts run <PLAN> --file F | show <PLAN> | recover <PLAN>`: prints JSON. Exit 0: run done, or nothing left open; 1: not done, or still open; 2: refused."""
    import argparse
    import sys
    args = list(sys.argv[1:] if argv is None else argv)
    if 'parts' in args: args.remove('parts')                       # the router passes the group word too
    parser = argparse.ArgumentParser(prog='onecrew parts')
    parser.add_argument('--project', type=Path, default=Path.cwd())
    parser.add_argument('--state-root', type=Path)
    sub = parser.add_subparsers(dest='command', required=True)
    for name in ('run', 'show', 'recover'): sub.add_parser(name).add_argument('plan')
    sub.choices['run'].add_argument('--file', type=Path, required=True)
    parsed = parser.parse_args(args)
    try:
        from ..ledger import Ledger
        from . import lint, where
        state_root = where.state_root_for(parsed.project, parsed.state_root)
        if parsed.command == 'show':
            print(json.dumps(show(lint.ReadOnlyLedger(parsed.project, state_root), parsed.plan), ensure_ascii=False, indent=2))
            return 0
        ledger = Ledger(parsed.project, state_root)
        if parsed.command == 'run':
            value = run(ledger, parsed.plan, json.loads(parsed.file.read_text(encoding='utf-8-sig')))
            print(json.dumps(value, ensure_ascii=False, indent=2))
            return 0 if value['state'] == 'done' else 1
        value = recover(ledger, parsed.plan)
        print(json.dumps(value, ensure_ascii=False, indent=2))
        return 0 if not value['open'] else 1
    except (LedgerError, OSError, ValueError, TypeError) as error:
        print(json.dumps({'error': str(error), 'type': type(error).__name__}, ensure_ascii=False))
        return 2
