"""The tracking server reads the ledger less often while the ledger is unchanged: an answer is kept until the ledger files change (at most 40 s),
is spaced out while only observations keep arriving, but what the owner must see is shown at once; an error is never kept as a good answer;
generated_at stays the time of the build. Every case asks a real server on a free port over a temporary ledger. The server's clock is moved
by hand (no long sleep), and a "slow" build is one that moves that clock, so no case depends on the speed of the machine.
"""
import contextlib
import hashlib
import io
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import patch

from onecrew.ledger import Ledger
from onecrew.v2 import plan as plans, tracking, tracking_activity, tracking_cost, tracking_gop, tracking_list, tracking_rounds, tracking_web

PAST_HOLD = 16          # seconds: more than the longest wait between two builds after a change (15)
QUESTION = {'schema_version': 1, 'question': 'Which way?', 'reason': 'A choice is needed.', 'impact': 'Only this plan.',
            'options': [{'id': 'a', 'label': 'Way A'}, {'id': 'b', 'label': 'Way B'}], 'recommendation': 'a',
            'action': {'type': 'cache.test', 'parameters': {}}}
DELAY_NOTE = ('Số lấy ngoài sổ (git, phiên, việc nền) có thể trễ một tới hai phút; khi sổ đổi liên tục, mục mới có thể hiện chậm hơn trước '
              'tới 15 giây.')


def plan_json():
    ok = [sys.executable, '-c', 'print("ok")']
    return {'schema_version': 2, 'title': 'Sample', 'size': 'S',
            'understanding': {'restated_goal': 'Do the sample and prove it.', 'target': {'repo': '.', 'ref': 'HEAD', 'paths': ['a.txt']},
                              'assumptions': [], 'confidence': 'high', 'unknowns': []},
            'preconditions': [{'id': 'P1', 'check': 'path_exists', 'args': {'path': 'a.txt'}, 'why': 'the file to work on is there'}],
            'output': ['The sample exists'], 'scope': {'owned': ['a.txt']}, 'non_goals': ['Nothing else'],
            'items': [{'id': 'I1', 'title': 'Do it', 'tier': 'must', 'milestone': 'M1'}],
            'milestones': [{'id': 'M1', 'title': 'Milestone M1', 'verifier': {'type': 'command', 'config': {'argv': ok}}, 'covers': ['O1']}],
            'budget': {'max_calls': 100, 'time': 120}, 'attention': {'questions': 1}, 'profile_version': None}


class Clock:
    """Stands for the `time` module of the server: the monotonic clock can be moved forward by hand, the rest is the real module."""

    def __init__(self):
        self.moved = 0.0

    def monotonic(self):
        return time.monotonic() + self.moved

    def advance(self, seconds):
        self.moved += seconds

    def __getattr__(self, name):
        return getattr(time, name)


class Box:
    """One temporary project with its ledger, holding one proposed plan."""

    def __init__(self, base, name, plan):
        self.root, self.state = base / name, base / (name + '-state')
        self.root.mkdir()
        for args in (('init', '-q'), ('config', 'user.name', 'T'), ('config', 'user.email', 't@localhost')):
            self.git(*args)
        (self.root / 'a.txt').write_text('one\n')
        self.git('add', '.')
        self.git('commit', '-q', '-m', 'base')
        self.ledger = Ledger(self.root, self.state)
        self.plan = plan
        self.propose(plan)

    def git(self, *args):
        subprocess.check_output(['git', '-C', str(self.root), *args], stderr=subprocess.PIPE)

    def propose(self, name):
        with contextlib.redirect_stderr(io.StringIO()):
            plans.propose(self.ledger, name, plan_json(), 'claude', workflow=True)

    def task(self):
        with self.ledger.transaction() as conn:
            return plans.derive(self.ledger, conn, self.plan)['task_id']

    def emit(self, kind='hook.observed', payload=None):
        """One new event -> its seq."""
        task = self.task()
        payload = payload or {'observation': 'tool_call', 'hook': 'PreToolUse', 'tool': 'Read', 'session': 's1'}
        with self.ledger.transaction(write=True) as conn:
            plans.emit(self.ledger, conn, task, kind, payload)
            return conn.execute('SELECT MAX(seq) FROM events').fetchone()[0]

    def job(self):
        """A task outside any plan, the only kind /api/activity answers for -> its id."""
        ident, now = 'TASK-' + '0' * 32, '2026-12-29T00:00:00+00:00'
        with self.ledger.transaction(write=True) as conn:
            conn.execute('INSERT INTO tasks VALUES(?,?,?,?,?,?,?,?)',
                         (ident, self.ledger.project_id, self.ledger.project_path, 'job-one', 'r', '{}', now, now))
        return ident

    def usage(self, spent=100):
        """The running total of one session: a later event replaces the earlier one."""
        return self.emit('hook.usage', {'session': 's-1', 'model': 'claude-sonnet-5-5', 'unit': 'tokens',
                                        'tokens': {'input': spent, 'output': 10, 'cache_write': 0, 'cache_read': 0}})


class Builds:
    """A builder of the server, counted. `cost` moves the server's clock while it runs (a slow build), `hold` sleeps for real (so that readers
    overlap), `fail` raises instead, `spoil` changes the answer."""

    def __init__(self, test, module, name):
        self.clock, self.calls, self.cost, self.hold, self.fail, self.spoil = test.clock, 0, 0.0, 0.0, None, None
        real = getattr(module, name)

        def build(*args, **kwargs):
            self.calls += 1
            self.clock.advance(self.cost)
            if self.hold: time.sleep(self.hold)
            if self.fail: raise self.fail
            value = real(*args, **kwargs)
            if self.spoil: self.spoil(value)
            return value
        held = patch.object(module, name, build)
        held.start()
        test.addCleanup(held.stop)


class TrackingCache(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        home = self.base / 'home'
        home.mkdir()
        env = patch.dict(os.environ, {'HOME': str(home), 'USERPROFILE': str(home), 'LOCALAPPDATA': str(home), 'APPDATA': str(home)})
        env.start()
        self.addCleanup(env.stop)
        self.box = Box(self.base, 'one', 'ONE')
        self.clock = Clock()
        for module in (tracking_web, tracking_gop):      # the merged page of the base code keeps its own timer
            if hasattr(module, 'time'):
                held = patch.object(module, 'time', self.clock)
                held.start()
                self.addCleanup(held.stop)

    def serve(self, **kw):
        """A tracking server of the box -> get(path) returning the decoded JSON (or the text of a page)."""
        server = tracking_web.make_server(self.box.state, **kw)
        thread = threading.Thread(target=server.serve_forever, kwargs={'poll_interval': 0.05}, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        url = tracking_web.url_of(server).rstrip('/')
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

        def get(path='/api/overview'):
            with opener.open(url + path, timeout=30) as answer:
                body = answer.read().decode('utf-8')
                return json.loads(body) if path.startswith('/api/') else body
        return get

    @staticmethod
    def seq(value):
        return value['source']['last_seq']

    @staticmethod
    def names(value):
        return {t['plan'] for p in value['projects'] for t in p['tasks']}

    # ---- unchanged ledger -------------------------------------------------------------------------------------------------------------
    def test_unchanged_ledger_is_not_read_again(self):
        builds, get = Builds(self, tracking, 'overview'), self.serve()
        first = get()
        self.clock.advance(10)
        second = get()
        self.clock.advance(20)
        third = get()
        self.assertEqual(builds.calls, 1, 'the ledger did not change: the answer of the first build is used again')
        self.assertEqual((self.names(second), self.names(third)), (self.names(first), self.names(first)))

    def test_every_route_keeps_its_answer_while_unchanged(self):
        self.box.usage()
        routes = [('/api/task?plan=ONE', tracking, 'detail'), ('/api/task?plan=ONE&part=head', tracking, 'head'),
                  ('/api/costs', tracking_cost, 'view'), ('/api/story?plan=ONE', tracking_rounds, 'story'),
                  ('/api/activity?task_id=' + self.box.job(), tracking_activity, 'activity'), ('/api/reviews?plan=ONE', tracking, 'reviews')]
        counted = [(path, Builds(self, module, name)) for path, module, name in routes]
        get = self.serve(comparison=False)
        for path, builds in counted:
            with self.subTest(route=path):
                get(path)
                self.clock.advance(10)
                get(path)
                self.assertEqual(builds.calls, 1, path)

    def test_token_numbers_follow_the_ledger(self):
        self.box.usage()
        builds, get = Builds(self, tracking_cost, 'view'), self.serve()
        total = lambda v: sum((t['tokens'] or {}).get('total', 0) for t in v['tasks'])
        first = total(get('/api/costs'))
        self.clock.advance(10)
        get('/api/costs')
        self.assertEqual(builds.calls, 1)
        self.box.usage(500)
        self.clock.advance(PAST_HOLD)
        self.assertGreater(total(get('/api/costs')), first)

    # ---- changes ----------------------------------------------------------------------------------------------------------------------
    def test_changed_ledger_is_seen_within_the_longest_wait(self):
        builds, get = Builds(self, tracking, 'overview'), self.serve()
        get()
        self.clock.advance(10)
        get()
        self.assertEqual(builds.calls, 1)
        written = self.box.emit()
        self.clock.advance(PAST_HOLD)
        self.assertGreaterEqual(self.seq(get()), written)
        self.assertEqual(builds.calls, 2)

    def test_change_of_the_wal_file_alone_is_seen(self):
        task = self.box.task()
        path = self.box.state / 'ledger.sqlite3'
        keeper = sqlite3.connect(path, timeout=30)
        self.addCleanup(keeper.close)
        keeper.execute('PRAGMA journal_mode=WAL')
        keeper.execute('PRAGMA wal_autocheckpoint=0')

        def write():
            cursor = keeper.execute('INSERT INTO events(task_id, kind, payload, created_at) VALUES(?,?,?,?)',
                                    (task, 'hook.observed', '{}', '2026-12-29T00:00:00+00:00'))
            keeper.commit()
            return cursor.lastrowid
        write()
        builds, get = Builds(self, tracking, 'overview'), self.serve()
        get()
        self.clock.advance(10)
        get()
        self.assertEqual(builds.calls, 1)
        main = lambda: (path.stat().st_mtime_ns, path.stat().st_size)
        before = main()
        written = write()
        self.assertEqual(main(), before, 'the case only means something when the main ledger file did not move')
        self.clock.advance(PAST_HOLD)
        self.assertGreaterEqual(self.seq(get()), written)

    def test_answer_is_built_again_past_the_longest_age(self):
        builds, get = Builds(self, tracking, 'overview'), self.serve()
        get()
        self.clock.advance(35)
        get()
        self.assertEqual(builds.calls, 1, 'under 40 s and nothing changed')
        self.clock.advance(6)
        get()
        self.assertEqual(builds.calls, 2, 'past 40 s: what is read outside the ledger must move')

    # ---- a ledger that keeps changing -----------------------------------------------------------------------------------------------
    def test_observations_and_tokens_are_spaced_by_the_build_time(self):
        builds, get = Builds(self, tracking, 'overview'), self.serve()
        builds.cost = 4.0                                  # three builds of 4 s: 12 s between two builds
        get()
        for write in (self.box.emit, self.box.usage):
            with self.subTest(event=write.__name__):
                before = builds.calls
                written = write()
                self.clock.advance(8)
                get()
                self.assertEqual(builds.calls, before, 'only an observation arrived: not yet')
                self.clock.advance(5)
                self.assertGreaterEqual(self.seq(get()), written)
                self.assertEqual(builds.calls, before + 1)

    def test_the_wait_between_builds_never_passes_fifteen_seconds(self):
        builds, get = Builds(self, tracking, 'overview'), self.serve()
        builds.cost = 10.0
        get()
        written = self.box.emit()
        self.clock.advance(12)
        get()
        self.assertEqual(builds.calls, 1)
        self.clock.advance(4)
        self.assertGreaterEqual(self.seq(get()), written)

    def test_an_answer_past_the_longest_age_is_not_used_after_a_slow_build(self):
        builds, get = Builds(self, tracking, 'overview'), self.serve()
        builds.cost = 50.0                                 # the answer is already 50 s old when the build ends
        get()
        get()
        self.assertEqual(builds.calls, 2, '40 s count from the stamp, however long the build took')

    def test_an_answer_past_the_longest_age_is_not_used_with_a_long_poll_interval(self):
        builds, get = Builds(self, tracking, 'overview'), self.serve(interval=60)
        get()
        self.clock.advance(35)
        get()
        self.assertEqual(builds.calls, 1)
        self.clock.advance(6)
        get()
        self.assertEqual(builds.calls, 2, '41 s old: a poll interval of 60 s does not keep it')

    def test_a_long_poll_interval_does_not_stretch_the_wait_after_a_change(self):
        builds, get = Builds(self, tracking, 'overview'), self.serve(interval=30)
        get()
        written = self.box.emit()
        self.clock.advance(12)
        get()
        self.assertEqual(builds.calls, 1)
        self.clock.advance(4)
        self.assertGreaterEqual(self.seq(get()), written, 'at most 15 s, whatever the poll interval')
        self.assertEqual(builds.calls, 2)

    def test_an_answer_with_a_task_that_was_not_read_lasts_one_interval(self):
        real, broken = tracking._item, []

        def item(*args, **kwargs):
            if broken: raise ValueError('cannot read this task')
            return real(*args, **kwargs)
        held = patch.object(tracking, '_item', item)
        held.start()
        self.addCleanup(held.stop)

        def measure(value):
            value['projects'][0]['tasks'][0]['measure'] = {'error': 'not measured'}

        def holds(value):
            value['projects'][0]['tasks'][0]['holds'] = [{'error': 'holds not read'}]
        overview = Builds(self, tracking, 'overview')
        listed = Builds(self, tracking_list, 'page')
        get = self.serve()
        cases = [('unreadable task', '/api/overview', overview, None), ('unreadable task in the list', '/api/overview?list=1', listed, None),
                 ('failed measure', '/api/overview?case=measure', overview, measure), ('failed holds', '/api/overview?case=holds', overview, holds)]
        for name, path, builds, spoil in cases:
            with self.subTest(answer=name):
                self.clock.advance(50)
                builds.cost, builds.spoil, before = 4.0, spoil, builds.calls      # a whole answer of this build would wait 12 s
                if spoil is None: broken.append(True)
                first = get(path)
                if spoil is None:
                    self.assertEqual(first['projects'][0]['tasks'][0]['tracking']['adapter'], tracking.UNKNOWN)
                broken.clear()
                builds.spoil = None
                self.clock.advance(2.1)
                get(path)
                self.assertEqual(builds.calls, before + 2, 'nothing changed in the files, yet it must be built again')
                self.clock.advance(10)
                get(path)
                self.assertEqual(builds.calls, before + 2, 'the whole answer is kept')

    def test_what_the_owner_must_see_is_built_at_once(self):
        builds, get = Builds(self, tracking, 'overview'), self.serve()
        builds.cost = 4.0
        get()
        written = self.box.emit('notice.exception', {'category': 'test', 'reason': 'look at this'})
        self.assertGreaterEqual(self.seq(get()), written, 'an event that is not a mere observation does not wait')
        self.assertEqual(builds.calls, 2)
        ident = self.box.ledger.create_request(self.box.task(), 'cache-question', QUESTION)['id']
        value = get()
        self.assertEqual(builds.calls, 3, 'a new question does not wait')
        self.assertIn(ident, [n.get('id') for p in value['projects'] for t in p['tasks'] for n in t['needs_user']])

    # ---- failures are not kept --------------------------------------------------------------------------------------------------------
    def test_a_failure_is_not_kept(self):
        builds, get = Builds(self, tracking, 'overview'), self.serve()
        builds.fail = OSError('disk gone')
        with self.assertRaises(urllib.error.HTTPError) as caught:
            get()
        self.assertEqual(caught.exception.code, 503)
        caught.exception.close()
        builds.fail = None
        self.assertEqual(self.names(get()), {'ONE'})
        self.clock.advance(10)
        get()
        self.assertEqual(builds.calls, 2, 'the good answer that followed is kept')

    def test_an_answer_that_says_it_is_incomplete_lasts_one_interval(self):
        def unreadable(value):
            value['source']['status'] = 'unreadable'

        def noted(value):
            value['ledger_notes'] = ['a shown ledger could not be read']
        builds, get = Builds(self, tracking, 'overview'), self.serve()
        for n, spoil in enumerate((unreadable, noted)):
            with self.subTest(answer=spoil.__name__):
                self.clock.advance(50)                         # whatever was kept is too old now
                builds.spoil, before = spoil, builds.calls
                get(f'/api/overview?case={n}')
                builds.spoil = None
                self.clock.advance(2.1)
                value = get(f'/api/overview?case={n}')
                self.assertEqual(builds.calls, before + 2, 'nothing changed in the files, yet it must be built again')
                self.assertEqual((value['source']['status'], value.get('ledger_notes')), ('ok', None))
                self.clock.advance(10)
                get(f'/api/overview?case={n}')
                self.assertEqual(builds.calls, before + 2, 'the complete answer is kept')

    # ---- the time shown ---------------------------------------------------------------------------------------------------------------
    def test_generated_at_stays_the_build_time_and_the_age_grows(self):
        for route, name, comparison in (('/api/overview', 'overview', True), ('/api/task?plan=ONE', 'detail', False)):
            with self.subTest(route=route):
                builds, get = Builds(self, tracking, name), self.serve(comparison=comparison)
                builds.cost = 4.0
                first = get(route)
                self.clock.advance(10)
                second = get(route)
                self.assertEqual(second['generated_at'], first['generated_at'])
                self.assertEqual(builds.calls, 1)
                ages = [v['server'].get('age_ms') for v in (first, second)]
                self.assertNotIn(None, ages, 'server.age_ms says how old the answer is')
                self.assertGreaterEqual(ages[0], 4000, 'the age counts from before the build')
                self.assertGreaterEqual(ages[1] - ages[0], 9900)

    # ---- several ledgers --------------------------------------------------------------------------------------------------------------
    def test_merged_page_of_two_ledgers(self):
        other = Box(self.base, 'two', 'TWO')
        (self.box.state / 'tracking.json').write_text(json.dumps({'so': [str(other.state)]}), encoding='utf-8')
        builds, get = Builds(self, tracking, 'overview'), self.serve()
        self.assertEqual(self.names(get()), {'ONE', 'TWO'})
        one_build = builds.calls
        self.clock.advance(25)
        get()
        self.assertEqual(builds.calls, one_build, 'neither ledger changed')
        other.propose('TWOB')                                 # a proposal in the second ledger: not an observation
        self.assertIn('TWOB', self.names(get()), 'shown at once')
        self.assertEqual(builds.calls, 2 * one_build)
        other.emit()
        self.clock.advance(PAST_HOLD)
        get()
        self.assertEqual(builds.calls, 3 * one_build, 'an observation in the second ledger is seen too')

    # ---- readers together -------------------------------------------------------------------------------------------------------------
    def test_readers_at_the_same_time_share_one_build(self):
        builds, get = Builds(self, tracking, 'overview'), self.serve()

        def together():
            got = []
            threads = [threading.Thread(target=lambda: got.append(get())) for _ in range(2)]
            for t in threads: t.start()
            for t in threads: t.join(30)
            self.assertEqual(len(got), 2)
            return got
        builds.hold = 0.3
        together()
        self.assertEqual(builds.calls, 1)
        self.clock.advance(10)
        together()
        self.assertEqual(builds.calls, 1, 'unchanged: no build for either reader')
        written = self.box.emit()
        self.clock.advance(PAST_HOLD)
        got = together()
        self.assertEqual(builds.calls, 2)
        self.assertTrue(all(self.seq(v) >= written for v in got))

    def test_at_most_32_answers_are_kept(self):
        builds, get = Builds(self, tracking, 'overview'), self.serve(comparison=False)
        for n in range(33):
            get(f'/api/overview?n={n}')
        self.assertEqual(builds.calls, 33)
        self.clock.advance(5)
        get('/api/overview?n=32')
        self.assertEqual(builds.calls, 33, 'the newest answer is still kept')
        get('/api/overview?n=0')
        self.assertEqual(builds.calls, 34, 'the oldest one was dropped')

    # ---- read only, and the page --------------------------------------------------------------------------------------------------------
    def test_reading_never_writes_the_ledger(self):
        get = self.serve()

        def snapshot():
            return {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in self.box.state.glob('ledger.sqlite3*')}
        for change in (None, self.box.emit, lambda: self.box.emit('notice.exception', {'category': 'test', 'reason': 'x'})):
            if change: change()
            before = snapshot()
            for path in ('/api/overview', '/api/task?plan=ONE', '/api/costs', '/api/overview'):
                get(path)
            self.clock.advance(PAST_HOLD)
            get('/api/overview')
            self.assertEqual(snapshot(), before)

    def test_page_says_how_late_numbers_can_be(self):
        get = self.serve()
        self.assertIn(DELAY_NOTE, get('/?lang=vi'))
        self.assertNotIn(DELAY_NOTE, get('/?lang=en'))


if __name__ == '__main__':
    unittest.main()
