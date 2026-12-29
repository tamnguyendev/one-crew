"""SONAP: the observation import no longer jams the ledger (an index made by flush in its own time budget, a deadline between chunks, a partial
batch resumed from its side file), doctor reports the backlog and the index, the Sessions page and the overview stay fast, and a question of a
superseded revision or of a finished plan no longer counts as "needs you". Temporary ledgers and outboxes only; no provider is called.
"""
import contextlib
import datetime as dt
import inspect
import io
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.request
import uuid
from pathlib import Path
from unittest.mock import patch

from onecrew.ledger import Ledger
from onecrew.snapshots import Snapshots
from onecrew.v2 import exchange, hook_cli, install, messages, plan as plans, session_observe as so, tracking, tracking_gop, tracking_sessions, tracking_text, tracking_web
from onecrew.v2.verifiers import artifact as artifacts, command

OK = [sys.executable, '-c', 'print("ok")']
MARK = 'sonap-observed-mark'
QUESTION = {'schema_version': 1, 'question': 'Which way?', 'reason': 'A choice is needed.', 'impact': 'Only this plan.',
            'options': [{'id': 'a', 'label': 'Way A'}, {'id': 'b', 'label': 'Way B'}], 'recommendation': 'a',
            'action': {'type': 'sonap.test', 'parameters': {}}}
KEY = 'k' * 43
OTHER_KEY = 'o' * 43
DEDUP = re.compile(r"SELECT 1 FROM events WHERE task_id=\? AND kind=\? AND json_extract\(payload,'\$\.spool_id'\)=\?")


class Killed(BaseException):
    """Stands for the hook process being killed at a given point."""


class Outbox:
    """A temporary project, ledger (one plan anchor) and observation outbox; two installed observation keys (KEY, OTHER_KEY)."""

    def __init__(self, test, plan='SONAPT'):
        temp = tempfile.TemporaryDirectory()
        test.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        (self.base / 'project').mkdir()
        self.ledger = Ledger(self.base / 'project', self.base / 'state')
        self.plan = plan
        now = dt.datetime.now(dt.timezone.utc).isoformat()
        self.task = 'TASK-' + uuid.uuid4().hex
        with self.ledger.transaction(write=True) as conn:
            conn.execute('INSERT INTO tasks VALUES(?,?,?,?,?,?,?,?)', (self.task, self.ledger.project_id, self.ledger.project_path,
                                                                     'plan-ns:' + plan, 'r', '{}', now, now))
        keys = patch.object(so, 'registered_keys', return_value={'one': so.key_id(KEY), 'two': so.key_id(OTHER_KEY)})
        keys.start()
        test.addCleanup(keys.stop)
        self.folder = so._outbox(self.ledger.project, self.ledger.state_root)
        self.folder.mkdir(parents=True)

    def row(self, n, **extra):
        return dict({'observation': 'tool', 'session': 'session-1', 'tool': 'Read', 'spool_id': f'spool-{n}', 'project': self.ledger.project_path,
                     'plan': self.plan, 'revision': 1, 'anchor': 'plan-ns:' + self.plan, 'task': self.task}, **extra)

    def line(self, n, key=KEY, **extra):
        return (json.dumps(so.sealed(self.row(n, **extra), key), ensure_ascii=False) + '\n').encode('utf-8')

    def batch(self, lines, name=None):
        path = self.folder / ((name or uuid.uuid4().hex) + '.batch')
        path.write_bytes(b''.join(lines))
        return path

    def pending(self, lines):
        (self.folder / 'pending.jsonl').write_bytes(b''.join(lines))

    def events(self, kind='hook.observed'):
        with self.ledger.transaction() as conn:
            return [json.loads(r['payload']) for r in conn.execute('SELECT payload FROM events WHERE task_id=? AND kind=? ORDER BY seq', (self.task, kind))]

    def has_index(self):
        with contextlib.closing(sqlite3.connect(self.ledger.path)) as conn:
            return bool(conn.execute("SELECT 1 FROM sqlite_master WHERE type='index' AND name='events_spool_id'").fetchone())


def emitted_after(count):
    """A clock that stands still until `count` rows have been written (counted through plan.emit), then jumps past every deadline."""
    from onecrew.v2 import plan
    real, seen = plan.emit, [0]

    def emit(*args, **kwargs):
        seen[0] += 1
        return real(*args, **kwargs)
    return patch.object(plan, 'emit', emit), (lambda: 0.0 if seen[0] < count else 1e9)


def doctor_line(lines, key):
    """The doctor line named by messages key `key`, None when doctor has no such line (or the key does not exist)."""
    name = messages.TEXT.get(key, {}).get(messages.lang())
    found = [line for line in lines if name is not None and line[1] == name]
    return found[0] if found else None


def plan_json(title='Sample'):
    """The smallest contract of tests/test_ui58_status.py."""
    return {'schema_version': 2, 'title': title, 'size': 'S',
            'understanding': {'restated_goal': 'Do the sample and prove it.', 'target': {'repo': '.', 'ref': 'HEAD', 'paths': ['a.txt']},
                              'assumptions': [], 'confidence': 'high', 'unknowns': []},
            'preconditions': [{'id': 'P1', 'check': 'path_exists', 'args': {'path': 'a.txt'}, 'why': 'the file to work on is there'}],
            'output': ['The sample exists'], 'scope': {'owned': ['a.txt']}, 'non_goals': ['Nothing else'],
            'items': [{'id': 'I1', 'title': 'Do it', 'tier': 'must', 'milestone': 'M1'}],
            'milestones': [{'id': 'M1', 'title': 'Milestone M1', 'verifier': {'type': 'command', 'config': {'argv': OK}}, 'covers': ['O1']}],
            'budget': {'max_calls': 100, 'time': 120}, 'attention': {'questions': 1}, 'profile_version': None}


def stamp(i):
    return (dt.datetime(2026, 12, 7, 8, 0, tzinfo=dt.timezone.utc) + dt.timedelta(seconds=i)).isoformat()


def row(i, agent=''):
    """One observed row as the sessions and gop pages hold it."""
    r = {'kind': 'hook.observed', 'observation': 'tool_call', 'hook': 'PreToolUse', 'tool': 'Read', 'tool_use_id': f'u{i}', 'time': stamp(i)}
    if agent: r['agent_id'] = agent
    r['clock'] = tracking_sessions._hm(r['time'])
    r['what'] = tracking_sessions.label_of(r)
    return r


def lane_names(svg):
    return re.findall(r'<text class="lname" x="4" y="[^"]+">([^<]*)</text>', svg)


class SoNap(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        self.root = base / 'project'
        self.root.mkdir()
        for args in (('init', '-q'), ('config', 'user.name', 'T'), ('config', 'user.email', 't@localhost')):
            self.git(*args)
        (self.root / 'a.txt').write_text('one\n')
        self.git('add', '.')
        self.git('commit', '-q', '-m', 'base')
        self.state = base / 'state'
        self.ledger = Ledger(self.root, self.state)
        env = patch.dict(os.environ)        # whatever propose sets in the environment is undone after the case
        env.start()
        self.addCleanup(env.stop)

    def git(self, *args):
        subprocess.check_output(['git', '-C', str(self.root), *args], stderr=subprocess.PIPE)

    # ---- ledger rows of the tracking cases ----------------------------------------------------------------------------------------------
    def propose(self, name):
        with contextlib.redirect_stderr(io.StringIO()):
            plans.propose(self.ledger, name, plan_json(), 'claude', workflow=True)
        return self.derive(name)

    def derive(self, name):
        with self.ledger.transaction() as conn:
            return plans.derive(self.ledger, conn, name)

    def emit(self, name, kind, payload):
        task = self.derive(name)['task_id']
        with self.ledger.transaction(write=True) as conn:
            plans.emit(self.ledger, conn, task, kind, payload)

    def approved(self, name, revision):
        """The plan.approved row the owner's approval writes (written directly: no owner verb runs here)."""
        st = self.derive(name)
        self.emit(name, 'plan.approved', {'revision': revision, 'sha': st['revisions'][revision]['sha'], 'by': 'owner', 'reference': 'test row'})

    def amend(self, name):
        with contextlib.redirect_stderr(io.StringIO()):
            plans.amend(self.ledger, name, plan_json('Sample, second revision'), 'a newer revision', 'claude')

    def ask(self, name, key):
        return self.ledger.create_request(self.derive(name)['task_id'], key, QUESTION)['id']

    def observed(self, name, count, last_observed=True):
        """`count` hook.observed rows (and a few other events) inserted straight into the ledger; the last row is an observation."""
        task = self.derive(name)['task_id']
        with self.ledger.transaction(write=True) as conn:
            insert = lambda kind, payload, i: conn.execute('INSERT INTO events(task_id, kind, payload, created_at) VALUES(?,?,?,?)',
                                                           (task, kind, json.dumps(payload), stamp(i)))
            for i in range(count):
                insert('hook.observed', {'observation': 'tool_call', 'hook': 'PreToolUse', 'tool': 'Read', 'session': 's1',
                                         'mark': MARK, 'recorded_at': stamp(i)}, i)
                if i % 1000 == 0: insert('notice.exception', {'category': 'test', 'reason': f'note {i}'}, i)
            if last_observed:
                insert('hook.observed', {'observation': 'turn_end', 'session': 's1', 'mark': MARK, 'recorded_at': stamp(count)}, count)

    def item(self, name):
        model = tracking._overview(self.state, project_id=self.ledger.project_id)
        return next(t for p in model['projects'] for t in p['tasks'] if t['plan'] == name)

    def counts(self):
        with self.ledger.transaction() as conn:
            return {table: conn.execute(f'SELECT count(*) FROM {table}').fetchone()[0] for table in ('events', 'requests', 'tasks')}

    # ---- S5 -----------------------------------------------------------------------------------------------------------------------------
    # A: 3000 sub-agents over 30000 rows: lane_of runs at most once per row per drawing, lanes stay <= LANE_CAP + 3, one "other" lane counts the rest
    def test_lanes_linear_and_capped(self):
        cap = getattr(tracking_sessions, 'LANE_CAP', None)
        self.assertIsNotNone(cap, 'tracking_sessions.LANE_CAP: the sub-agent lanes are capped')
        rows = [row(i, f'agent-{i % 3000:04d}') for i in range(30000)]
        rows[0] = row(0)                                      # one main-session row
        plain, calls = tracking_sessions.lane_of, []
        with patch.object(tracking_sessions, 'lane_of', lambda r: calls.append(1) or plain(r)):
            svg = tracking_sessions.lanes_svg(rows)
        self.assertLessEqual(len(calls), len(rows))
        names = lane_names(svg)
        self.assertLessEqual(len(names), cap + 3)
        self.assertEqual(names[0], 'Phiên chính')
        self.assertEqual(sum(1 for n in names if n.startswith('Agent con · ')), cap)
        self.assertIn(f'Agent con khác ({3000 - cap})', names)

    # C: 40 sub-agents with tied step counts keep the same 12 lanes, in the same order, as the full sort did (most steps, then name)
    def test_lanes_cap_keeps_same_choice(self):
        cap = tracking_sessions.LANE_CAP
        counts = {f'agent-{k:02d}': (k * 7) % 5 + 1 for k in range(40)}
        rows, i = [row(0)], 1
        for agent in sorted(counts, reverse=True):            # rows arrive in reverse name order: the choice must not follow arrival
            for _ in range(counts[agent]):
                rows.append(row(i, agent)); i += 1
        background = row(i); background['observation'] = 'background_shell'; rows.append(background)
        kept = sorted(sorted(counts, key=lambda a: (-counts[a], a))[:cap])
        expected = ['Phiên chính'] + [f'Agent con · {a}' for a in kept] + [f'Agent con khác ({40 - cap})', 'Lệnh nền']
        self.assertEqual(lane_names(tracking_sessions.lanes_svg(rows)), expected)

    # C: a session with two lanes draws the main session and its one sub-agent, in that order, with their labels
    def test_sessions_page_small_unchanged(self):
        self.propose('PAGE')
        self.emit('PAGE', 'hook.observed', {'observation': 'session_start', 'session': 's1', 'recorded_at': stamp(0)})
        self.emit('PAGE', 'hook.observed', {'observation': 'tool_call', 'hook': 'PreToolUse', 'tool': 'Read', 'tool_use_id': 'r',
                                            'session': 's1', 'recorded_at': stamp(60)})
        self.emit('PAGE', 'hook.observed', {'observation': 'subagent_start', 'agent_id': 'child', 'session': 's1', 'recorded_at': stamp(120)})
        html = tracking_sessions.page(self.state, 'PAGE', self.ledger.project_id, None)
        html = html.decode('utf-8') if isinstance(html, bytes) else str(html)
        svgs = re.findall(r'<svg class="lanes".*?</svg>', html)
        self.assertEqual(len(svgs), len(tracking_sessions.WINDOWS))      # one drawing per time window
        for svg in svgs:
            self.assertEqual(lane_names(svg), ['Phiên chính', 'Agent con · child'])
            self.assertIn('2 làn', svg)
        self.assertIn('<h3>Agent con · child</h3>', html)
        self.assertNotIn('Agent con khác', html)

    # C: the gop page with 12 sub-agents keeps one lane each, named from the data, and no "other" lane
    def test_gop_page_small_unchanged(self):
        rows = [row(0)] + [row(i, f'agent-{i % 12:02d}') for i in range(1, 121)]
        entry = {'session': 's1', 'so': 'x', 'label': 'L', 'own': True, 'rows': rows, 'selector': 'plan-ns:x', 'project_id': 'p', 'last': rows[-1]['time']}
        html = tracking_gop._lanes([entry], {})
        names = lane_names(html)
        self.assertEqual(names, ['Phiên chính'] + [f'Agent con · agent-{n:02d}' for n in range(12)])
        self.assertNotIn('Agent con khác', html)
        self.assertEqual(html.count('class="ev-g"'), len(rows))

    # ---- S6 -----------------------------------------------------------------------------------------------------------------------------
    # A: 5000 observations and a few other events: one overview read decodes an observation's payload exactly once (the last event)
    def test_overview_decodes_observed_once(self):
        self.propose('OBS')
        self.observed('OBS', 5000)
        plain, seen = json.loads, []

        def loads(text, *a, **kw):
            if isinstance(text, (str, bytes)) and MARK in (text if isinstance(text, str) else text.decode('utf-8', 'replace')): seen.append(1)
            return plain(text, *a, **kw)
        with patch.object(tracking.json, 'loads', loads):
            self.item('OBS')
        self.assertEqual(len(seen), 1)

    # C: the last event is an observation: last_update's seq, kind and summary are those of that event
    def test_overview_same_with_observed_last(self):
        self.propose('LAST')
        self.observed('LAST', 50)
        task = self.derive('LAST')['task_id']
        with self.ledger.transaction() as conn:
            last = conn.execute('SELECT seq, kind, payload, created_at FROM events WHERE task_id=? ORDER BY seq DESC LIMIT 1', (task,)).fetchone()
        update = self.item('LAST')['last_update']
        self.assertEqual((update['seq'], update['kind'], update['at']), (last['seq'], 'hook.observed', last['created_at']))
        self.assertEqual(update['summary'], tracking.clean(tracking._summary(last['kind'], json.loads(last['payload'])), 200))

    # C: the full task page lists as evidence every stored key that any payload of the history names (observations included)
    def test_full_page_provenance_unchanged(self):
        self.propose('PROV')
        store = Snapshots(self.state)
        first, second = store.blob(b'first evidence'), store.blob(b'second evidence')
        self.emit('PROV', 'hook.observed', {'observation': 'tool_call', 'session': 's1', 'artifact': first})
        self.observed('PROV', 20)
        self.emit('PROV', 'hook.observed', {'observation': 'tool_call', 'session': 's1', 'evidence': [second]})
        self.observed('PROV', 5)
        task = self.derive('PROV')['task_id']
        with self.ledger.transaction() as conn:
            named = set().union(*(tracking._keys_of(json.loads(r['payload'])) for r in conn.execute(
                'SELECT kind, payload FROM events WHERE task_id=? ORDER BY seq', (task,)) if r['kind'] not in tracking.NOISE))
        expected = sorted(k for k in tracking._stored(self.state, named))
        page = tracking.detail(self.state, 'PROV', project_id=self.ledger.project_id)
        self.assertEqual(page['evidence_keys'], expected)
        self.assertTrue({first, second} <= set(page['evidence_keys']))

    # C: opening the overview, the task page, the sessions page and the sub-agent list writes no ledger row
    def test_opening_pages_adds_no_ledger_rows(self):
        self.propose('READ')
        self.ask('READ', 'read-question')
        self.observed('READ', 30)
        before = self.counts()
        tracking.overview(self.state, project_id=self.ledger.project_id)
        tracking.detail(self.state, 'READ', project_id=self.ledger.project_id)
        tracking_sessions.page(self.state, 'READ', self.ledger.project_id, None)
        tracking.subagents(self.state, project_id=self.ledger.project_id)
        self.assertEqual(self.counts(), before)

    # ---- S7 -----------------------------------------------------------------------------------------------------------------------------
    # A: a question asked on revision 1 after the plan moved to revision 2, and one of an accepted plan, no longer wait for you; one asked on
    # the current revision still does
    def test_needs_user_old_revision_request(self):
        self.propose('OLD')
        old = self.ask('OLD', 'old-question')
        self.amend('OLD')
        self.approved('OLD', 2)
        self.propose('DONE')
        ended = self.ask('DONE', 'ended-question')
        self.emit('DONE', 'plan.accepted', {'revision': 1, 'by': 'owner', 'reference': 'test row'})
        self.propose('NOW')
        self.amend('NOW')
        self.approved('NOW', 2)
        current = self.ask('NOW', 'current-question')
        for name, ident in (('OLD', old), ('DONE', ended)):
            t = self.item(name)
            self.assertNotIn(ident, [n.get('id') for n in t['needs_user']], name)
            self.assertNotIn('request:' + ident, t['status']['source'], name)
            self.assertNotIn(ident, t['status']['reason'] + (t['current_step'] or ''), name)
            line = t['situation']                             # the situation line names no old question: not its source, its text or its id
            self.assertNotIn('needs_user:request', line['source'], name)
            said = (line['reason'] or '') + (line['next'] or '')
            self.assertNotIn(ident, said, name)
            self.assertNotIn(QUESTION['question'], said, name)
        self.assertEqual([n for n in self.item('DONE')['needs_user']], [])
        notes = {r['id']: r.get('note') for r in tracking.detail(self.state, 'OLD', project_id=self.ledger.project_id)['requests']}
        self.assertEqual(notes[old], 'câu hỏi cũ, bản đã thay')
        notes = {r['id']: r.get('note') for r in tracking.detail(self.state, 'DONE', project_id=self.ledger.project_id)['requests']}
        self.assertEqual(notes[ended], 'câu hỏi cũ, việc đã kết thúc')
        t = self.item('NOW')
        self.assertIn(current, [n.get('id') for n in t['needs_user'] if n['kind'] == 'request'])
        self.assertEqual(t['status']['kind'], 'waiting')
        self.assertIn('request:' + current, t['status']['source'])
        self.assertIn('needs_user:request', t['situation']['source'])      # the current question still leads the situation line
        self.assertIn(QUESTION['question'], t['situation']['next'] or '')
        with self.ledger.transaction() as conn:              # the ledger keeps both old questions pending: only the page reads them as old
            states = dict(conn.execute('SELECT id, state FROM requests').fetchall())
        self.assertEqual((states[old], states[ended]), ('pending', 'pending'))

    # ---- S8 ------------------------------------------------------------------------------------------------------------------------------
    def verified(self, name='VER'):
        """A plan whose one command milestone passed on the project's tree: the overview compares that tree before it offers acceptance."""
        self.propose(name)
        self.approved(name, 1)
        sha = artifacts.identity(self.ledger.project)
        contract, plan_sha = plans.load(self.ledger, self.derive(name), 1)
        run, ev = {'plan': name, 'revision': 1, 'milestone': 'M1', 'run_id': uuid.uuid4().hex[:12]}, {'plan': name, 'revision': 1, 'milestone': 'M1'}
        ev.update(plan_sha=plan_sha, artifact_sha=sha)
        body = json.dumps(dict(ev, kind='command-receipt', argv=OK, exit_code=0, error=None, timed_out=False, artifact_sha_after=sha,
                               stdout_bytes=2, stderr_bytes=0, note='test'), sort_keys=True).encode()
        key = Snapshots(self.state).blob(body)
        self.emit(name, 'verdict.run_started', dict(run, kind='command'))
        self.emit(name, 'verdict.receipt_issued', dict(run, receipt=key))
        self.emit(name, 'verdict.recorded', dict(ev, receipt=key, result='pass', by='command'))

    def api(self, **kw):
        """A tracking server of this ledger (as `track serve` makes it) -> a function that reads its /api/overview."""
        server = tracking_web.make_server(self.state, project_id=self.ledger.project_id, **kw)
        threading.Thread(target=server.serve_forever, kwargs={'poll_interval': 0.1}, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)

        def read():
            with urllib.request.urlopen(tracking_web.url_of(server) + 'api/overview', timeout=60) as answer:
                return json.loads(answer.read().decode('utf-8'))
        return read

    def served(self):
        """api(); the function returned -> (seconds, acceptance of VER). After hashes(): the server's hash (S11: tree_hash) counted and slowed."""
        trees = getattr(tracking_web, 'Trees', None)
        self.assertIsNotNone(trees, 'tracking_web.Trees: the server keeps the tree hash of each project')

        def fake(project, directory):
            self.hashed[0].append('tree')
            time.sleep(self.hashed[1])
            return tracking_web.tree_hash(project, directory)
        model = self.api(tree_hash=fake if hasattr(self, 'hashed') else None)

        def read():
            started = time.monotonic()
            got = model()
            return time.monotonic() - started, next(t for p in got['projects'] for t in p['tasks'] if t['plan'] == 'VER')['acceptance']
        return read

    def hashes(self, delay=0.0):
        """command.artifact_sha counted (and slowed by `delay` seconds): the working-tree hash."""
        real, calls = command.artifact_sha, []
        self.hashed = (calls, delay)
        def counted(*args, **kwargs):
            calls.append(threading.current_thread().name)
            time.sleep(delay)
            return real(*args, **kwargs)
        hold = patch.object(command, 'artifact_sha', counted)
        hold.start()
        self.addCleanup(hold.stop)
        return calls

    def until_compared(self, read, limit=10):
        """Reads the overview until it compares (at most `limit` s) -> the reads' (seconds, acceptance)."""
        reads, end = [], time.monotonic() + limit
        while time.monotonic() < end:
            reads.append(read())
            if not reads[-1][1].get('comparing'): return reads
            time.sleep(0.2)
        self.fail('the overview still says "đang so" after %s s: no comparison came' % limit)

    # A: the server's overview read twice within 60 s: the project's tree is hashed once (in the background); the second read runs no git
    def test_overview_reuses_tree_identity(self):
        self.verified()
        calls, read = self.hashes(), self.served()
        self.until_compared(read)
        gits, real = [], command._git
        with patch.object(command, '_git', lambda *a, **k: gits.append(a) or real(*a, **k)):
            _, acceptance = read()
        self.assertTrue(acceptance['ready'], acceptance['reason'])
        self.assertEqual(len(calls), 1, calls)
        self.assertEqual(gits, [])

    # A: the first read after a server start, the tree hash slow (5 s): it answers in under 1 s and says "đang so"
    def test_overview_first_read_does_not_wait(self):
        self.verified()
        self.hashes(5.0)
        seconds, acceptance = self.served()()
        self.assertLess(seconds, 1.0)
        self.assertTrue(acceptance.get('comparing'))
        self.assertIn(acceptance['reason'], (tracking.COMPARING, tracking_text.PY[tracking.COMPARING]))     # "đang so", in either language

    # A: tree hash slow (2 s): the first read is "đang so" in under 1 s; once the background hash is made, a read under 1 s compares for real
    def test_overview_compares_after_refresh(self):
        self.verified()
        self.hashes(2.0)
        read = self.served()
        seconds, first = read()
        self.assertTrue(first.get('comparing'))
        reads = self.until_compared(read)
        self.assertLess(max([seconds] + [s for s, _ in reads]), 1.0)
        self.assertTrue(reads[-1][1]['ready'], reads[-1][1]['reason'])
        self.assertFalse(reads[-1][1].get('comparing'))

    # A (R5): newer ledger events within 60 s start no second hash; reads still compare
    def test_overview_newer_event_no_rehash_within_60s(self):
        self.verified()
        calls, read = self.hashes(), self.served()
        self.until_compared(read)
        time.sleep(1.1)
        for n in range(3):
            self.emit('VER', 'hook.observed', {'observation': 'tool_call', 'hook': 'PreToolUse', 'tool': 'Read', 'tool_use_id': f'n{n}', 'session': 's0'})
            _, acceptance = read()
            self.assertFalse(acceptance.get('comparing'), acceptance['reason'])
            self.assertTrue(acceptance['ready'], acceptance['reason'])
            time.sleep(0.3)
        self.assertEqual(len(calls), 1, calls)

    # A (S10): three reads at once (overview slowed 1.5 s): one computation, same answers; a read within one interval: still one; after it: two
    def test_overview_readers_share_one_computation(self):
        self.propose('SH')
        real, calls, got = tracking.overview, [], [None] * 3
        read = self.api()
        with patch.object(tracking, 'overview', lambda *a, **k: calls.append(1) or time.sleep(1.5) or real(*a, **k)):
            threads = [threading.Thread(target=lambda i=i: got.__setitem__(i, read())) for i in range(3)]
            for t in threads: t.start()
            for t in threads: t.join()
            read()
            self.assertEqual(len(calls), 1)
            for g in got: g.pop('server')
            self.assertEqual(got[1:], got[:1] * 2)
            self.emit('SH', 'hook.observed', {'observation': 'tool_call', 'hook': 'PreToolUse', 'tool': 'Read', 'tool_use_id': 'moi', 'session': 's0'})
            time.sleep(5)
            read()
        self.assertEqual(len(calls), 2)

    # A (S11): the server's tree hash runs in another process: the identity in this process is never called, the read still compares
    def test_tree_hash_in_other_process(self):
        self.verified()
        calls, real = [], artifacts.identity
        with patch.object(artifacts, 'identity', lambda *a, **k: calls.append(1) or real(*a, **k)):
            reads = self.until_compared(self.served(), 15)
        self.assertTrue(reads[-1][1]['ready'], reads[-1][1]['reason'])
        self.assertEqual(calls, [])

    # C (S10): two server reads more than one interval apart list the tasks as tracking.overview called directly
    def test_overview_answers_unchanged_by_sharing(self):
        self.propose('C1'), self.propose('C2')
        read, tasks = self.api(), lambda m: sorted(t['plan'] for p in m['projects'] for t in p['tasks'])
        first = read()
        time.sleep(2.2)
        direct = tasks(tracking.overview(self.state, project_id=self.ledger.project_id))
        self.assertEqual((tasks(first), tasks(read())), (direct, direct))

    # C: outside the server (tracking.overview called directly, as `track show` does) the tree is hashed in place, in the read, as before
    def test_track_show_identity_as_before(self):
        self.verified()
        calls = self.hashes()
        model = tracking.overview(self.state, project_id=self.ledger.project_id)
        acceptance = next(t for p in model['projects'] for t in p['tasks'] if t['plan'] == 'VER')['acceptance']
        self.assertTrue(acceptance['ready'], acceptance['reason'])
        self.assertEqual(calls, [threading.current_thread().name])

    # ---- S1-S4 ----------------------------------------------------------------------------------------------------------------------------
    # S1: after flush the index exists and EXPLAIN QUERY PLAN of the three dedup queries (session_observe, exchange, hook_cli; SQL read from the code) uses it
    def test_flush_creates_spool_index(self):
        box = Outbox(self)
        box.pending([box.line(1)])
        self.assertEqual(so.flush(box.ledger, KEY), 1)
        self.assertTrue(box.has_index(), 'flush created no index events_spool_id')
        queries = [m.group(0) for module in (so, exchange, hook_cli) for m in DEDUP.finditer(inspect.getsource(module))]
        sources = {module.__name__ for module in (so, exchange, hook_cli) if DEDUP.search(inspect.getsource(module))}
        self.assertEqual(len(sources), 3, f'the dedup query was not found in the code of each module: {sources}')
        with contextlib.closing(sqlite3.connect(box.ledger.path)) as conn:
            for query in queries:
                plan = ' '.join(row[-1] for row in conn.execute('EXPLAIN QUERY PLAN ' + query, (box.task, 'hook.observed', 'spool-1')))
                self.assertIn('events_spool_id', plan, query)

    # S2: fake clock, 300 lines, the deadline passes after chunk 2: exactly 128 imported and returned, the batch stays, the side file holds the offset
    def test_flush_stops_at_deadline(self):
        self.assertTrue(hasattr(so, 'FLUSH_SECONDS') and hasattr(so, '_clock'), 'flush has no deadline')
        box = Outbox(self)
        lines = [box.line(n) for n in range(300)]
        batch = box.batch(lines)
        counting, clock = emitted_after(128)
        with counting, patch.object(so, '_clock', clock):
            self.assertEqual(so.flush(box.ledger, KEY), 128)
        self.assertEqual(len(box.events()), 128)
        self.assertTrue(batch.exists())
        side = json.loads(batch.with_suffix('.done').read_text(encoding='utf-8'))
        self.assertEqual(side, {'offset': sum(len(line) for line in lines[:128]), 'damaged': False})

    # S3: the next flush reads from the side file offset (no dedup query for the first 128, counted by trace_callback); batch and side file gone; 300 events
    def test_flush_resumes_partial_batch(self):
        self.assertTrue(hasattr(so, '_clock'), 'flush has no deadline')
        box = Outbox(self)
        batch = box.batch([box.line(n) for n in range(300)])
        counting, clock = emitted_after(128)
        with counting, patch.object(so, '_clock', clock):
            so.flush(box.ledger, KEY)
        asked = []
        real = box.ledger.transaction

        @contextlib.contextmanager
        def traced(write=False):
            with real(write) as conn:
                if conn is not None: conn.set_trace_callback(lambda sql: asked.append(sql) if sql.startswith('SELECT 1 FROM events') and 'json_extract' in sql else None)
                yield conn
        with patch.object(box.ledger, 'transaction', traced):
            self.assertEqual(so.flush(box.ledger, KEY), 172)
        self.assertEqual(len(asked), 300 - 128, 'the dedup query ran for lines the side file says are imported')
        self.assertFalse(batch.exists())
        self.assertFalse(batch.with_suffix('.done').exists())
        self.assertEqual(len(box.events()), 300)

    # S3: a line of another installed handler in chunk 1; the hook is killed right after the side file is written: that line is in pending.jsonl
    def test_held_lines_survive_kill_after_done(self):
        self.assertTrue(hasattr(so, '_write_side'), 'flush writes no side file')
        box = Outbox(self)
        held = box.line(5000, key=OTHER_KEY)
        box.batch([box.line(n) for n in range(10)] + [held] + [box.line(n) for n in range(10, 200)])
        real = so._write_side

        def write_then_die(*args):
            real(*args)
            raise Killed()
        with patch.object(so, '_write_side', write_then_die), self.assertRaises(Killed):
            so.flush(box.ledger, KEY)
        pending = (box.folder / 'pending.jsonl').read_bytes().splitlines()
        self.assertEqual([json.loads(line)['spool_id'] for line in pending], ['spool-5000'])
        self.assertEqual(json.loads(pending[0])['held'], 1)

    # S1: the clock passes the index budget while the index is built: no index, nothing imported, batch whole, 0; the next flush builds it and imports all
    def test_index_budget_rollback(self):
        self.assertTrue(hasattr(so, 'INDEX_SECONDS'), 'flush has no index budget')
        box = Outbox(self)
        with box.ledger.transaction(write=True) as conn:     # enough rows for the progress handler to look at the clock
            conn.executemany('INSERT INTO events(task_id, kind, payload, created_at) VALUES(?,?,?,?)',
                             [(box.task, 'hook.observed', json.dumps({'spool_id': f'old-{n}'}), 'x') for n in range(3000)])
        lines = [box.line(n) for n in range(100)]
        batch = box.batch(lines)
        ticks = iter([0.0])
        with patch.object(so, '_clock', lambda: next(ticks, 1e9)):
            self.assertEqual(so.flush(box.ledger, KEY), 0)
        self.assertFalse(box.has_index())
        self.assertEqual(len(box.events()), 3000)
        self.assertEqual(batch.read_bytes(), b''.join(lines))
        self.assertFalse(batch.with_suffix('.done').exists())
        self.assertEqual(so.flush(box.ledger, KEY), 100)
        self.assertTrue(box.has_index())
        self.assertEqual(len(box.events()), 3100)

    # S3: a damaged line in chunk 1, the deadline passes, the next flush ends the batch: it becomes .rejected (the flag is kept across flushes)
    def test_partial_batch_damaged_flag_kept(self):
        self.assertTrue(hasattr(so, '_clock'), 'flush has no deadline')
        box = Outbox(self)
        batch = box.batch([box.line(n) for n in range(5)] + [b'{not json\n'] + [box.line(n) for n in range(5, 200)])
        counting, clock = emitted_after(64)
        with counting, patch.object(so, '_clock', clock):
            first = so.flush(box.ledger, KEY)
        self.assertTrue(batch.exists())
        self.assertTrue(json.loads(batch.with_suffix('.done').read_text(encoding='utf-8'))['damaged'])
        self.assertEqual(so.flush(box.ledger, KEY), 200 - first)
        self.assertFalse(batch.exists())
        self.assertTrue(batch.with_suffix('.rejected').exists())
        self.assertEqual(len(box.events()), 200)

    # S4: 3 batches, the oldest 2 h old: the backlog line WARNs with 3 and the age; batch files are never opened (opening refused in the test)
    def test_doctor_reports_backlog(self):
        box = Outbox(self)
        old = dt.datetime.now().timestamp() - 2 * 3600
        for n in range(3):
            path = box.batch([box.line(n)])
            os.utime(path, (old + n * 60, old + n * 60))
        opened = []
        real_open, real_path_open = open, Path.open

        def refuse(file, *args, **kwargs):
            if str(file).endswith('.batch'): opened.append(str(file)); raise PermissionError(file)
            return real_open(file, *args, **kwargs)

        def refuse_path(path, *args, **kwargs):
            if str(path).endswith('.batch'): opened.append(str(path)); raise PermissionError(path)
            return real_path_open(path, *args, **kwargs)
        with patch('builtins.open', refuse), patch.object(Path, 'open', refuse_path):
            lines = install.doctor_facts(box.base / 'project', box.ledger.state_root, claude=None)
        line = doctor_line(lines, 'doctor.backlog')
        self.assertIsNotNone(line, 'doctor has no backlog line')
        self.assertEqual(line[0], 'WARN')
        self.assertIn('3', line[2])
        self.assertIn('2.0', line[2])
        self.assertEqual(opened, [])

    # S4: no backlog: the backlog line is PASS with 0 batches
    def test_doctor_no_backlog_pass(self):
        box = Outbox(self)
        lines = install.doctor_facts(box.base / 'project', box.ledger.state_root, claude=None)
        line = doctor_line(lines, 'doctor.backlog')
        self.assertIsNotNone(line, 'doctor has no backlog line')
        self.assertEqual(line[0], 'PASS')
        self.assertTrue(line[2].startswith('0 '), line[2])

    # S4: no index yet: WARN with the event count; index present: PASS; doctor itself creates no index
    def test_doctor_reports_index(self):
        box = Outbox(self)
        with box.ledger.transaction(write=True) as conn:
            conn.executemany('INSERT INTO events(task_id, kind, payload, created_at) VALUES(?,?,?,?)', [(box.task, 'x', '{}', 'x')] * 7)
        lines = install.doctor_facts(box.base / 'project', box.ledger.state_root, claude=None)
        line = doctor_line(lines, 'doctor.spool_index')
        self.assertIsNotNone(line, 'doctor has no index line')
        self.assertEqual(line[0], 'WARN')
        self.assertIn('7', line[2])
        self.assertFalse(box.has_index(), 'doctor created the index')
        box.pending([box.line(1)])
        so.flush(box.ledger, KEY)
        line = doctor_line(install.doctor_facts(box.base / 'project', box.ledger.state_root, claude=None), 'doctor.spool_index')
        self.assertEqual(line[0], 'PASS')
        self.assertIn('8', line[2])

    # S4: a ledger with a hot journal: doctor runs every line, the index line WARNs "cannot read now", nothing breaks
    def test_doctor_hot_journal_warns(self):
        box = Outbox(self)
        healthy = install.doctor_facts(box.base / 'project', box.ledger.state_root, claude=None)
        hot = box.base / 'hot'
        hot.mkdir()
        conn = sqlite3.connect(box.ledger.path, isolation_level=None)
        try:
            conn.execute('PRAGMA cache_size=1')
            conn.execute('BEGIN IMMEDIATE')
            conn.executemany('INSERT INTO events(task_id, kind, payload, created_at) VALUES(?,?,?,?)', [(box.task, 'x', 'y' * 2000, 'x')] * 300)
            shutil.copyfile(box.ledger.path, hot / 'ledger.sqlite3')
            shutil.copyfile(str(box.ledger.path) + '-journal', hot / 'ledger.sqlite3-journal')
        finally:
            conn.execute('ROLLBACK')
            conn.close()
        lines = install.doctor_facts(box.base / 'project', hot, claude=None)
        line = doctor_line(lines, 'doctor.spool_index')
        self.assertIsNotNone(line, 'doctor has no index line')
        self.assertEqual(line[0], 'WARN')
        self.assertIn(messages.t('doctor.spool_index_busy', why='').split(':')[0], line[2])
        self.assertEqual([l[1] for l in lines], [l[1] for l in healthy])
        self.assertTrue((hot / 'ledger.sqlite3-journal').exists(), 'doctor wrote to the ledger')

    # control: a 10-line batch imports 10, a line with the same spool_id is not imported twice, the batch is gone (as 2.5.0.dev38)
    def test_flush_imports_as_before(self):
        box = Outbox(self)
        box.pending([box.line(n) for n in range(10)])
        self.assertEqual(so.flush(box.ledger, KEY), 10)
        box.pending([box.line(3), box.line(10)])
        self.assertEqual(so.flush(box.ledger, KEY), 1)
        self.assertEqual(sorted(e['spool_id'] for e in box.events()), sorted(f'spool-{n}' for n in range(11)))
        self.assertEqual(sorted(p.name for p in box.folder.iterdir() if not p.name.endswith('.lock')), [])

    # control: an exchange line with a repeated spool_id is written once
    def test_exchange_dedup_unchanged(self):
        box = Outbox(self)
        record = exchange.prepare(so.WRITER, {'session': 'session-1', 'direction': 'delegate', 'from': {'role': 'lead'}, 'to': {'role': 'subagent', 'id': 'a1'},
                                              'keys': ['claude:call:1'], 'text': 'look at the batch', 'once': ['a1', 'call-1']})
        row = dict(record, observation=so.EXCHANGE, project=box.ledger.project_path, plan=box.plan, revision=1, anchor='plan-ns:' + box.plan, task=box.task)
        line = (json.dumps(so.sealed(row, KEY), ensure_ascii=False) + '\n').encode('utf-8')
        box.pending([line, line])
        self.assertEqual(so.flush(box.ledger, KEY), 1)
        box.pending([line])
        self.assertEqual(so.flush(box.ledger, KEY), 0)
        self.assertEqual([e['spool_id'] for e in box.events(exchange.KIND)], [record['spool_id']])

    # ---- S9 -----------------------------------------------------------------------------------------------------------------------------
    def steps(self, name, count, sessions=3):
        """`count` observed tool calls, one second apart, over `sessions` sessions, inserted straight into the ledger."""
        task = self.propose(name)['task_id']
        with self.ledger.transaction(write=True) as conn:
            conn.executemany('INSERT INTO events(task_id, kind, payload, created_at) VALUES(?,?,?,?)', [
                (task, 'hook.observed', json.dumps({'observation': 'tool_call', 'hook': 'PreToolUse', 'tool': 'Read', 'tool_use_id': f'u{i}',
                                                    'session': f's{i % sessions}', 'recorded_at': stamp(i)}), stamp(i)) for i in range(count)])

    def listed(self, name, selected=None):
        """The times of the steps the Sessions page lists, in its order; the page is kept in self.html."""
        html = tracking_sessions.page(self.state, name, self.ledger.project_id, selected, comparison=False)
        self.html = html.decode('utf-8') if isinstance(html, bytes) else str(html)
        return re.findall(r'<time title="([^"]+)">', re.search(r'<div class="steps-box">(.*?)</div>', self.html, re.S)[1])

    # A: 5000 steps over 3 sessions: "Tất cả" lists the 300 newest steps, newest first, and prints the total 5000
    def test_sessions_all_lists_last_300(self):
        self.steps('ALL', 5000)
        self.assertEqual(self.listed('ALL'), [tracking_sessions._clock(stamp(i)) for i in range(4999, 4699, -1)])
        self.assertIn('trên tổng 5000 bước', self.html)

    # A: same ledger: the diagnostics redaction runs for at most the 300 listed steps plus a few labels (lanes, session names)
    def test_sessions_redacts_shown_rows_only(self):
        from onecrew.v2 import diagnostics
        self.steps('RED', 5000)
        real, calls = diagnostics.redact, []
        with patch.object(diagnostics, 'redact', lambda text, **kw: calls.append(1) or real(text, **kw)):
            self.listed('RED')
        self.assertLessEqual(len(calls), 300 + 10)

    # A: 30000 rows: lane_of runs at most once per row for the three lane drawings and the list of one page together
    def test_sessions_lane_of_once_per_row(self):
        self.steps('LANE', 30000)
        plain, calls = tracking_sessions.lane_of, []
        with patch.object(tracking_sessions, 'lane_of', lambda r: calls.append(1) or plain(r)), \
                patch('onecrew.v2.diagnostics.redact', lambda text, **kw: (text, {'lines_withheld': 0, 'lines_cut': 0})):
            self.listed('LANE')
        self.assertLessEqual(len(calls), 30000)

    # A (R5): an agent id only on an unlisted step of a merged lane is never redacted
    def test_sessions_unprinted_agent_not_redacted(self):
        task = self.propose('HID')['task_id']
        agent = lambda i: 'hidden-agent-q7' if i == 0 else f'a{i % tracking_sessions.LANE_CAP}' if i < 40 else None
        with self.ledger.transaction(write=True) as conn:
            conn.executemany('INSERT INTO events(task_id, kind, payload, created_at) VALUES(?,?,?,?)', [
                (task, 'hook.observed', json.dumps({'observation': 'tool_call', 'hook': 'PreToolUse', 'tool': 'Read', 'tool_use_id': f'u{i}', 'session': f's{i % 3}',
                                                    'recorded_at': stamp(i), **({'agent_id': agent(i)} if agent(i) else {})}), stamp(i)) for i in range(5000)])
        from onecrew.v2 import diagnostics
        real, texts = diagnostics.redact, []
        with patch.object(diagnostics, 'redact', lambda text, **kw: texts.append(str(text)) or real(text, **kw)):
            self.listed('HID')
        self.assertIn('Agent con khác (1)', self.html)
        self.assertEqual([t for t in texts if 'hidden-agent-q7' in t], [])

    # A (R5): a tool name only unlisted older steps carry is never redacted nor in a dot's title
    def test_sessions_unlisted_tool_not_printed(self):
        task = self.propose('OLD')['task_id']
        with self.ledger.transaction(write=True) as conn:
            conn.executemany('INSERT INTO events(task_id, kind, payload, created_at) VALUES(?,?,?,?)', [(task, 'hook.observed', json.dumps({'observation': 'tool_call',
                'hook': 'PreToolUse', 'tool': 'OldToolQ9' if i < 40 else 'Read', 'session': 's0', 'recorded_at': stamp(i)}), stamp(i)) for i in range(400)])
        from onecrew.v2 import diagnostics
        real, texts = diagnostics.redact, []
        with patch.object(diagnostics, 'redact', lambda text, **kw: texts.append(str(text)) or real(text, **kw)):
            self.listed('OLD')
        self.assertEqual([t for t in texts + re.findall('<title>(.*?)</title>', self.html) if 'OldToolQ9' in t], [])

    # C: the page of ONE session with 400 steps lists all 400
    def test_session_page_lists_all_its_steps(self):
        self.steps('ONE', 400, sessions=1)
        self.assertEqual(len(self.listed('ONE', tracking_sessions._key('s0'))), 400)


if __name__ == '__main__':
    unittest.main()
