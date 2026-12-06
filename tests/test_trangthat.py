"""TRANGTHAT (owner 3/12/2026): the tracking page shows one piece of work done by several sessions as the accepted mockup does, and the ledger
records four things more: a part's short title, the tokens of a stopped part and of the sessions bound to the plan, why a run stopped, and (already
written by the hook) the messages between the lead and the writing session.

Set-up: temporary git projects and state roots only. The helpers and the fake adapter are those of tests/test_bonoi.py (the adapter runs a Python
program instead of a model; the plan's approval is the plan.approved row written straight into the temporary ledger). No provider is called, no
owner verb is called. The shared data is built with what the base already has (no `title`; `boot_time` is patched with create=True; the base does
not read the `partial` key of a launch), so a case of the new behaviour is red there BY ASSERTION. JSON comes from the real server on the
temporary ledger; HTML of the work page is what the page's own script draws under Node (a case fails, never skips, without Node).
"""
import contextlib
import io
import json
import os
import re
import subprocess
import tempfile
import threading
import time
import unittest
from html import unescape
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import parse_qs

from onecrew import process_core
from onecrew.ledger import Ledger
from onecrew.v2 import adapters, executors, plan as plans, session_observe, session_runner as runner
from tests import dev31_page_js as page_js
from tests import test_bonoi as bonoi       # the module, not its test class: a class imported by name would be run again here
from tests.ngonngu_vi import keep_vietnamese
from tests.test_ui33_task_first import Served

KEY = 'trangthat-test-key-' + 'k' * 24
GOAL = 'Gộp ba tệp thử a, b, c'
USED = {'input': 100, 'output': 200, 'cache_write': 300, 'cache_read': 40}      # what the fake adapter's `partial` counts: 640 in all
FINISHED_WHY = 'the run stopped before it finished; recovered'
BOX = ("var box={hidden:false,innerHTML:'',value:'',options:[],style:{},setAttribute:function(){},querySelector:function(){return box}};"
       "$=function(s){return s==='#activityjobs'||s==='#detail'?box:{value:'',options:[],setAttribute:function(){}}};")


def order(tag, **more):
    """The brief of one part for the fake program: what it is told (GIAO-…) and what it answers (TRA-…)."""
    return dict({'answer': f'TRA-{tag} xong', 'tag': f'GIAO-{tag}'}, **more)


def fake_adapter():
    """BONOI's fake adapter; its launch also says what a part that gave no result had used (the base ignores the key)."""
    declaration, session = bonoi.BoNoi.fake(None)
    plain = session.open_unattended
    session.open_unattended = lambda spec: dict(plain(spec), partial=lambda workdir: dict(USED))
    return declaration, session


class World:
    """One temporary git project and state root. git, propose, approved and doc are BONOI's helpers, borrowed by name."""
    git, propose, approved, doc, attempts = bonoi.BoNoi.git, bonoi.BoNoi.propose, bonoi.BoNoi.approved, bonoi.BoNoi.doc, bonoi.BoNoi.attempts

    def __init__(self, base):
        self.base, self.goal = Path(base), GOAL
        self.root = self.base / 'project'
        self.root.mkdir(parents=True)
        for args in (('init', '-q'), ('config', 'user.name', 'T'), ('config', 'user.email', 't@localhost')):
            self.git(*args)
        (self.root / 'a.txt').write_text('one\n')
        self.git('add', '.')
        self.git('commit', '-q', '-m', 'base')
        self.ledger = Ledger(self.root, self.base / 'state')

    def fail(self, message):
        raise AssertionError(message)

    def raw(self, block=None):
        value = bonoi.BoNoi.raw(self, block)
        value['title'] = value['understanding']['restated_goal'] = self.goal
        return value

    def plan(self, name, goal=GOAL):
        """An approved parallel plan on the fake adapter."""
        self.goal = goal
        with patch.dict(adapters.TABLE, {'fake-credits': fake_adapter()[1]}):
            self.approved(bonoi.execution(workers='fake-credits'), name)

    def proposed(self, name, goal):
        """A plan that waits for the owner: proposed, never approved, never run."""
        self.goal = goal
        with patch.dict(adapters.TABLE, {'fake-credits': fake_adapter()[1]}):
            raw = self.raw(bonoi.execution(workers='fake-credits'))
            raw['scope'] = {'owned': list(bonoi.OWNED)}
            self.propose(raw, name)

    def state(self, name):
        with self.ledger.transaction() as conn:
            return plans.derive(self.ledger, conn, name)

    def run(self, name, doc):
        with patch.dict(adapters.TABLE, {'fake-credits': fake_adapter()[1]}):
            return runner.run(self.ledger, name, doc)

    def killed_run(self, name, part, files):
        """A run whose controller process is killed while its only part works (the pattern of test_gop38): returns the run id."""
        before = {p['run'] for kind, p in self.events(name, 'parts.started')}
        pid_file = self.base / f'{name}-{len(before)}-grandchild.pid'
        doc = self.doc((part, files, order(part.upper(), child_pid_file=str(pid_file), sleep=600)), minutes=5)
        script = self.base / f'{name}-{len(before)}-controller.py'
        script.write_text(
            'import json, sys\n'
            f'sys.path.insert(0, {str(Path(executors.__file__).resolve().parents[2])!r})\n'
            'from onecrew.ledger import Ledger\n'
            'from onecrew import process_core\n'
            'from onecrew.v2 import adapters, executors, session_runner\n'
            f'FAKE = {bonoi.FAKE!r}\n'
            "declaration = executors.Declaration('fake-credits', 'session', ('open_unattended',), (), features=('unattended', 'observe_events', 'token_report'), token_unit='credits')\n"
            'class FakeSession(executors.Executor):\n'
            '    def __init__(self): self.declaration = declaration\n'
            "    def open_unattended(self, spec): return {'argv': [process_core.native_python(), '-c', FAKE], 'parse': json.loads}\n"
            "adapters.TABLE['fake-credits'] = FakeSession()\n"
            f'session_runner.run(Ledger({str(self.root)!r}, {str(self.ledger.state_root)!r}), {name!r}, {doc!r})\n', encoding='utf-8')
        controller = subprocess.Popen([process_core.native_python(), '-B', str(script)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(600):
                if pid_file.exists() and pid_file.read_text().strip(): break
                if controller.poll() is not None: self.fail('the controller ended before its part started')
                time.sleep(0.1)
            grandchild = int(pid_file.read_text())
        finally:
            controller.kill()
            controller.wait(timeout=30)
        for _ in range(100):
            if process_core.exists(grandchild) == 'dead': break
            time.sleep(0.1)
        return next(p['run'] for kind, p in self.events(name, 'parts.started') if p['run'] not in before)

    def recover(self, name, booted):
        """`parts recover`, with the machine's start `booted` seconds from now (negative: before the run)."""
        with patch.dict(adapters.TABLE, {'fake-credits': fake_adapter()[1]}), patch.object(runner, 'boot_time', lambda: time.time() + booted, create=True):
            return runner.recover(self.ledger, name)

    def events(self, name, kind):
        task = self.state(name)['task_id']
        with self.ledger.transaction() as conn:
            return [(r['kind'], json.loads(r['payload'])) for r in
                    conn.execute('SELECT kind, payload FROM events WHERE task_id=? AND kind=? ORDER BY seq', (task, kind))]


class TestTrangThat(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        cls.addClassCleanup(temp.cleanup)
        cls.base = Path(temp.name)
        env = patch.dict(os.environ, {'CLAUDE_CONFIG_DIR': str(cls.base / 'profile'), 'LOCALAPPDATA': str(cls.base / 'local'),
                                      'APPDATA': str(cls.base / 'roaming')})
        env.start()
        cls.addClassCleanup(env.stop)
        cls.world = world = World(cls.base / 'shared')
        # plan P1, three runs: p1 and p2 done and checked; p3 killed and recovered; p3 done and checked
        world.plan('P1')
        cls.first = world.run('P1', world.doc(('p1', ['a.txt'], order('P1', write={'a.txt': 'two\n'})),
                                              ('p2', ['b.txt'], order('P2', write={'b.txt': 'new\n'}))))
        cls.second = world.killed_run('P1', 'p3', ['c.txt'])
        world.recover('P1', -3600)
        cls.third = world.run('P1', world.doc(('p3', ['c.txt'], order('P3', write={'c.txt': 'new\n'}))))
        if (cls.first['state'], cls.third['state']) != ('done', 'done'): raise AssertionError(f'set-up runs: {cls.first} {cls.third}')
        cls.feed_lead_session()
        cls.feed_usd_reply()
        world.proposed('P2', 'Việc thử thứ hai, chờ duyệt')
        keep_vietnamese(world.ledger.state_root)
        cls.server = Served(world.ledger.state_root)
        cls.server.__enter__()
        cls.addClassCleanup(cls.server.__exit__, None, None, None)

    @classmethod
    def feed_lead_session(cls):
        """The end of a turn of the lead session of P1, through the observe hook; its log has msg_a twice and msg_b once."""
        def row(ident, *counts):
            usage = dict(zip(('input_tokens', 'output_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens'), counts))
            return {'type': 'assistant', 'message': {'id': ident, 'role': 'assistant', 'model': 'claude-opus-5-5', 'content': [], 'usage': usage}}
        log = cls.base / 'lead.jsonl'
        rows = [{'type': 'user', 'message': {'role': 'user', 'content': 'hi'}}, row('msg_a', 10, 20, 30, 40), row('msg_a', 10, 20, 30, 40),
                row('msg_b', 1, 2, 3, 4)]
        log.write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')
        state, ledger = cls.world.state('P1'), cls.world.ledger
        target = {'project': ledger.project_path, 'state_root': os.path.normcase(str(ledger.state_root.resolve())), 'plan': state['name'],
                  'anchor': state['anchor'], 'task': state['task_id'], 'revision': 1}
        with patch.object(session_observe, 'accepted', session_observe.key_id), patch.object(session_observe, '_binding', lambda event, session: target), \
                contextlib.redirect_stderr(io.StringIO()):
            session_observe.observe({'hook_event_name': 'Stop', 'session_id': 'sess-lead', 'cwd': os.getcwd(), 'transcript_path': str(log)}, KEY)

    @classmethod
    def feed_usd_reply(cls):
        """One more reply of p3 in the third run, in USD, as an adapter that counts money records it: a copy of the real one with its own key."""
        real = next(p for _, p in cls.world.events('P1', 'hook.exchange') if p.get('session') == cls.third['run'] and p.get('direction') == 'return')
        with cls.world.ledger.transaction(write=True) as conn:
            cls.world.ledger._event(conn, cls.world.state('P1')['task_id'], 'hook.exchange', dict(real, keys=['usd-reply'], spent=0.00345, unit='usd'))

    # ---- helpers -----------------------------------------------------------------------------------------------------------
    def own_world(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        return World(temp.name)

    def get(self, path, server=None):
        status, body = (server or self.server).get(path)
        self.assertEqual(status, 200, f'{path}: {body[:300]}')
        return body.decode('utf-8')

    def task_answer(self, name='P1', world=None, server=None):
        world = world or self.world
        return json.loads(self.get(f'/api/task?plan={name}&project_id={world.ledger.project_id}', server))

    def answer_of_own(self, world, name):
        keep_vietnamese(world.ledger.state_root)
        with Served(world.ledger.state_root) as server:
            return self.task_answer(name, world, server)

    def parts(self, answer):
        self.assertIn('parts', answer, '/api/task of a plan with runs has no "parts" key')
        return answer['parts']

    def script(self, expression, name, value):
        """What the page's own script draws: `expression` after `var <name>=<value>`."""
        self.assertIsNotNone(page_js.node(), 'Node is needed to run the page script')
        return page_js.run(expression, BOX + f'var {name}={json.dumps(value)};')

    def detail_page(self, answer):
        return self.script('(renderDetail(DATA),box.innerHTML)', 'DATA', answer)

    def block(self, html, attribute):
        """The element that carries `attribute`, whole."""
        found = re.search(rf'<(\w+)\b[^>]*\s{attribute}(?=[\s=>/])[^>]*>', html)
        self.assertIsNotNone(found, f'the page has no {attribute} block')
        depth = 0
        for tag in re.finditer(rf'<(/?){found[1]}\b[^>]*>', html[found.start():]):
            depth += -1 if tag[1] else 1
            if not depth: return html[found.start():found.start() + tag.end()]
        self.fail(f'the {attribute} block is not closed')

    def text(self, markup):
        return ' '.join(re.sub(r'<[^>]+>', ' ', markup).split())

    def only(self, rows, **wanted):
        found = [p for _, p in rows if all(p.get(k) == v for k, v in wanted.items())]
        self.assertEqual(len(found), 1, f'{wanted}: {len(found)} records')
        return found[0]

    # ---- P0: what the ledger records ---------------------------------------------------------------------------------------
    def test_part_title_is_recorded_and_shown(self):
        world = self.own_world()
        world.plan('T1')
        doc = world.doc(('p1', ['a.txt'], order('P1', write={'a.txt': 'title\n'})), ('p2', ['b.txt'], order('P2', write={'b.txt': 'title\n'})))
        doc['parts'][0]['title'] = '  Thêm tệp a  '
        try:
            world.run('T1', doc)
        except runner.RunRefused as error:
            self.fail(f'a parts file with a title is refused: {error}')
        first, second = self.only(world.events('T1', 'parts.started'))['parts']
        self.assertEqual(first, {'id': 'p1', 'files': ['a.txt'], 'title': 'Thêm tệp a'})
        self.assertEqual(second, {'id': 'p2', 'files': ['b.txt']})
        answer = self.answer_of_own(world, 'T1')
        self.assertEqual([p['title'] for p in self.parts(answer)['runs'][0]['parts']], ['Thêm tệp a', None])
        self.assertIn('Thêm tệp a', self.block(self.detail_page(answer), 'data-dau-trang'))

    def test_bad_part_title_is_refused(self):
        world = self.own_world()
        world.plan('T2')
        for title in ('x' * 61, 'hai\ndòng', '   ', 7):
            doc = world.doc(('p1', ['a.txt'], order('P1')))
            doc['parts'][0]['title'] = title
            with self.subTest(title=title):
                with self.assertRaises(runner.RunRefused) as caught:
                    world.run('T2', doc)
                self.assertIn('parts_bad_input', str(caught.exception))
                self.assertIn('title', str(caught.exception))
        self.assertEqual(world.events('T2', 'parts.started'), [])
        self.assertEqual(world.attempts(), [], 'no child task was run')
        with world.ledger.transaction() as conn:
            self.assertEqual(conn.execute("SELECT count(*) FROM tasks WHERE request_key LIKE 'wf:%'").fetchone()[0], 0)
        doc['parts'][0]['title'] = ' ' + 'y' * 60 + ' '
        self.assertEqual(runner.check_doc(doc)['parts'][0]['title'], 'y' * 60)

    def test_slow_log_does_not_hold_the_hook_or_the_runner(self):
        """D6: the hook and the runner wait at most 2 s for a log that blocks in the system, then record none."""
        self.assertEqual(adapters.READ_SECONDS, 2.0)
        world = self.own_world()
        world.plan('T5')
        base = world.ledger.state_root.parent
        log = base / 'config' / 'projects' / re.sub(r'[^A-Za-z0-9]', '-', os.path.abspath(base / 'part')) / 'slow.jsonl'
        log.parent.mkdir(parents=True)
        log.write_text(json.dumps({'type': 'assistant', 'message': {'id': 'm', 'usage': {'input_tokens': 5}}}) + '\n', encoding='utf-8')
        state = world.state('T5')
        target = {'project': world.ledger.project_path, 'state_root': os.path.normcase(str(world.ledger.state_root.resolve())),
                  'plan': state['name'], 'anchor': state['anchor'], 'task': state['task_id'], 'revision': 1}
        release = threading.Event()
        self.addCleanup(release.set)

        def stuck(*args, **kwargs):
            release.wait(20)
            return open(*args, **kwargs)

        with patch.dict(os.environ, {'CLAUDE_CONFIG_DIR': str(base / 'config')}), patch.object(adapters, 'open', stuck, create=True):
            with patch.object(session_observe, 'accepted', session_observe.key_id), \
                    patch.object(session_observe, '_binding', lambda event, session: target), contextlib.redirect_stderr(io.StringIO()):
                began = time.monotonic()
                session_observe.observe({'hook_event_name': 'Stop', 'session_id': 'sess-slow', 'cwd': os.getcwd(), 'transcript_path': str(log)}, KEY)
                took = time.monotonic() - began
            self.assertLess(took, 3.0, 'the hook waited for the log')
            began = time.monotonic()
            self.assertIsNone(adapters.partial_usage(str(base / 'part')))
            self.assertLess(time.monotonic() - began, 3.0, 'the runner waited for the log')
        self.assertTrue(world.events('T5', 'hook.observed'), 'the hook recorded nothing at all')
        self.assertEqual(world.events('T5', 'hook.usage'), [])

    def test_runner_waits_two_seconds_at_most_for_any_adapter(self):
        """D6: the runner itself bounds every adapter's `partial`: a stuck one and a raising one leave no tokens and no error."""
        self.assertEqual(adapters.READ_SECONDS, 2.0)
        release = threading.Event()
        self.addCleanup(release.set)

        def stuck(workdir):
            release.wait(20)
            return dict(USED)

        def broken(workdir):
            raise RuntimeError('the reader of this adapter broke')

        def unreadable(text):
            raise ValueError('not an answer')

        real, took = runner.used_tokens, []

        def timed(*args):
            began = time.monotonic()
            try: return real(*args)
            finally: took.append(time.monotonic() - began)

        for name, partial in (('T6', stuck), ('T7', broken)):
            with self.subTest(partial=partial.__name__):
                world = self.own_world()
                world.plan(name)
                _, session = fake_adapter()
                plain = session.open_unattended
                session.open_unattended = lambda spec, plain=plain, partial=partial: dict(plain(spec), parse=unreadable, partial=partial)
                del took[:]
                with patch.dict(adapters.TABLE, {'fake-credits': session}), patch.object(runner, 'used_tokens', timed):
                    result = runner.run(world.ledger, name, world.doc(('p1', ['a.txt'], order('P1'))))
                recorded = self.only(world.events(name, 'parts.part_finished'))
                self.assertEqual((result['parts'][0]['state'], recorded['state']), ('unknown', 'unknown'))
                self.assertNotIn('tokens', recorded)
                self.assertEqual(len(took), 1)
                self.assertLess(took[0], 3.0, 'the runner waited for the reader')

    def test_only_a_reading_done_by_the_deadline_counts(self):
        """D6: in_time waits for what is left until its deadline and takes only a result that was done by it."""
        release = threading.Event()
        self.addCleanup(release.set)
        self.assertEqual(adapters.in_time(lambda deadline: 'figure'), 'figure')

        def late(deadline):
            time.sleep(2.1)
            return 'figure'

        class Oversleeping(threading.Thread):
            def join(self, timeout=None): super().join()       # the caller wakes only when the late work is done

        class SlowToStart(threading.Thread):
            def start(self):
                time.sleep(1.5)
                super().start()

        def no_thread(*args, **kwargs):
            raise RuntimeError("can't start new thread")

        for name, work, thread in (('late', late, threading.Thread), ('late but there when the caller wakes', late, Oversleeping),
                                   ('slow to start', lambda deadline: release.wait(20), SlowToStart), ('no thread', late, no_thread)):
            with self.subTest(name), patch.object(adapters, 'threading', SimpleNamespace(Thread=thread)):
                began = time.monotonic()
                self.assertIsNone(adapters.in_time(work))
                self.assertLess(time.monotonic() - began, 3.0, 'the caller waited past the deadline')

    def test_recover_waits_two_seconds_at_most_for_the_tokens(self):
        """D6: also when the adapter blocks while it says how it opens the part, before there is a reader to call."""
        release = threading.Event()
        self.addCleanup(release.set)
        world = self.own_world()
        world.plan('T8')
        run = world.killed_run('T8', 'p1', ['a.txt'])
        _, session = fake_adapter()
        plain = session.open_unattended

        def stuck(spec):
            release.wait(20)
            return plain(spec)
        session.open_unattended = stuck
        real, took = runner._recovered_tokens, []

        def timed(*args):
            began = time.monotonic()
            try: return real(*args)
            finally: took.append(time.monotonic() - began)

        with patch.dict(adapters.TABLE, {'fake-credits': session}), patch.object(runner, '_recovered_tokens', timed):
            runner.recover(world.ledger, 'T8')
        recorded = self.only(world.events('T8', 'parts.recovered'), run=run)
        self.assertEqual([(p['id'], p.get('tokens')) for p in recorded['parts']], [('p1', None)])
        self.assertEqual(len(took), 1)
        self.assertLess(took[0], 3.0, 'recover waited for the adapter')

    def test_stopped_part_tokens_are_recorded(self):
        run = self.second
        recovered = self.only(self.world.events('P1', 'parts.recovered'), run=run)
        self.assertEqual([(p['id'], p.get('tokens')) for p in recovered['parts']], [('p3', USED)])
        answer = self.task_answer()
        self.assertEqual(self.parts(answer)['runs'][1]['parts'][0]['tokens'], USED)
        cell = self.block(self.block(self.detail_page(answer), 'data-luot'), 'data-o="p3:2"')
        self.assertIn('640 token', self.text(cell))

    def test_run_stop_cause_is_recorded(self):
        recovered = self.only(self.world.events('P1', 'parts.recovered'), run=self.second)
        finished = self.only(self.world.events('P1', 'parts.finished'), run=self.second)
        self.assertEqual((recovered.get('cause'), finished.get('cause')), ('controller_ended', 'controller_ended'))
        self.assertEqual(finished['why'], FINISHED_WHY)
        self.assertIn('tiến trình điều phối đã dừng', self.text(self.block(self.detail_page(self.task_answer()), 'data-luot')))
        world = self.own_world()
        world.plan('T3')
        run = world.killed_run('T3', 'p1', ['a.txt'])
        world.recover('T3', 3600)                              # the machine started after the run did
        self.assertEqual(self.only(world.events('T3', 'parts.recovered'), run=run).get('cause'), 'machine_restarted')
        self.assertEqual(self.only(world.events('T3', 'parts.finished'), run=run).get('cause'), 'machine_restarted')

    def test_runner_interrupt_cause_is_recorded(self):
        world = self.own_world()
        world.plan('T4')
        _, session = fake_adapter()

        def interrupted(spec):
            raise KeyboardInterrupt
        session.open_unattended = interrupted
        with patch.dict(adapters.TABLE, {'fake-credits': session}), self.assertRaises(KeyboardInterrupt):
            runner.run(world.ledger, 'T4', world.doc(('p1', ['a.txt'], order('P1'))))
        finished = self.only(world.events('T4', 'parts.finished'))
        self.assertEqual((finished.get('cause'), finished['why']), ('interrupted', 'the runner stopped on an error'))

    def test_session_tokens_are_recorded_on_stop(self):
        used = {'input': 11, 'output': 22, 'cache_write': 33, 'cache_read': 44}      # msg_a once and msg_b: 110 in all
        record = self.only(self.world.events('P1', 'hook.usage'))
        self.assertEqual((record['tokens'], record['unit'], record['model']), (used, 'tokens', 'claude-opus-5-5'))
        self.assertTrue(record['session'])
        answer = self.task_answer()
        self.assertEqual(self.parts(answer)['sessions'], [{'session': record['session'], 'model': 'claude-opus-5-5', 'tokens': used}])
        self.assertIn('110 token', self.text(self.block(self.detail_page(answer), 'data-dau-trang')))

    def test_log_reader_takes_the_newest_log_and_never_raises(self):
        launch_partial = getattr(adapters, 'partial_usage', None)
        self.assertIsNotNone(launch_partial, 'the adapter table has no reader of a session log')
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        workdir = base / 'state.dir' / 'parts' / 'r_1' / 'p1'
        with patch.dict(os.environ, {'CLAUDE_CONFIG_DIR': str(base / 'config')}):
            self.assertIsNone(launch_partial(str(workdir)), 'no log at all')
            folder = base / 'config' / 'projects' / re.sub(r'[^A-Za-z0-9]', '-', os.path.abspath(workdir))
            folder.mkdir(parents=True)
            row = lambda n: json.dumps({'type': 'assistant', 'message': {'id': 'm', 'usage': {'input_tokens': n, 'output_tokens': 1}}}) + '\n'
            for name, count, age in (('old.jsonl', 900, 100), ('new.jsonl', 5, 0)):
                (folder / name).write_text('{"usage": broken\n' + row(count) + '{"type": "assistant", "message": {"usage"', encoding='utf-8')
                os.utime(folder / name, (time.time() - age, time.time() - age))
            self.assertEqual(launch_partial(str(workdir)), {'input': 5, 'output': 1, 'cache_write': 0, 'cache_read': 0})
            with patch.object(adapters, 'LOG_LIMIT', 20):
                self.assertIsNone(launch_partial(str(workdir)), 'a log over the limit gives no figure')
            self.assertIsNone(adapters.read_usage(base / 'nowhere.jsonl'))
            self.assertIsNone(adapters.read_usage(base))
            with patch.object(adapters.claude_cli, 'cli_argv', return_value=['stand-in']):
                launch = executors.Dispatcher().send(adapters.TABLE['claude-code'], 'open_unattended', {'model': 'm'})
            self.assertIs(launch['partial'], launch_partial)

    # ---- P1: the runs on the task page and in the work list ----------------------------------------------------------------
    def test_task_answer_lists_runs_in_order(self):
        runs = self.parts(self.task_answer())['runs']
        self.assertEqual([r['number'] for r in runs], [1, 2, 3])
        self.assertEqual([r['run'] for r in runs], [self.first['run'], self.second, self.third['run']])
        self.assertEqual([[p['part'] for p in r['parts']] for r in runs], [['p1', 'p2'], ['p3'], ['p3']])
        self.assertEqual((runs[1]['state'], runs[1]['recovered']), ('interrupted', True))
        self.assertNotEqual(runs[1]['parts'][0]['state'], 'done')
        self.assertEqual(runs[0]['check']['state'], 'passed')
        self.assertIn(runs[1]['check']['state'], ('none', 'stopped'))
        self.assertEqual(runs[2]['check']['state'], 'passed')
        self.assertEqual([json.loads(p['brief'])['tag'] for p in runs[0]['parts']], ['GIAO-P1', 'GIAO-P2'])
        self.assertTrue(all(p['task_id'] for r in runs for p in r['parts']), 'each part names its child task')

    def test_task_answer_counts_ai_sessions_and_money(self):
        parts = self.parts(self.task_answer())
        self.assertEqual(parts['agents'], 3)
        self.assertEqual(parts['passed_runs'], [1, 3])
        recorded = sum(p['spent'] for _, p in self.world.events('P1', 'parts.part_finished') if p['spent'] is not None)
        self.assertEqual({s['unit']: s['total'] for s in parts['spent']}['credits'], recorded)
        self.assertGreater(parts['seconds'], 0)

    def test_task_page_head_answers_at_a_glance(self):
        page = self.detail_page(self.task_answer())
        self.assertIn('id="back">‹ Công việc</button>', page)
        head = self.text(self.block(page, 'data-dau-trang'))
        for word in (GOAL, '3 phiên AI', 'p1', 'p2', 'p3', 'lượt 1', 'lượt 3', 'Đạt'):
            with self.subTest(word=word):
                self.assertIn(word, head)
        # the page is first drawn from the light answer (?part=head): it carries the runs too
        light = json.loads(self.get(f'/api/task?plan=P1&project_id={self.world.ledger.project_id}&part=head'))
        self.assertIn('3 phiên AI', self.text(self.block(self.detail_page(light), 'data-dau-trang')))

    def test_task_page_shows_who_gave_work_to_whom(self):
        tree = self.block(self.detail_page(self.task_answer()), 'data-cay')
        links = re.findall(r'href="(/sessions\?[^"]*)"', tree)
        for part in ('p1', 'p2', 'p3'):
            with self.subTest(part=part):
                self.assertIn(part, self.text(tree))
                self.assertEqual(len([x for x in links if x.endswith(f'&amp;part={part}')]), 1, links)

    def test_task_page_runs_table(self):
        table = self.block(self.detail_page(self.task_answer()), 'data-luot')
        words = self.text(table)
        self.assertIn('Lượt là một lần điều phối giao một đợt phần', words)
        for number in (1, 2, 3):
            self.assertIn(f'Lượt {number} ·', words)
        self.assertIn('Kiểm của lượt', words)
        self.assertIn('Tổng', words)
        self.assertIn('bị dừng', self.text(self.block(table, 'data-o="p3:2"')))
        for cell in ('p1:2', 'p1:3'):
            self.assertEqual(self.text(self.block(table, f'data-o="{cell}"')), 'không giao', 'a part that did not run in a run: an empty cell')

    def test_work_list_groups_children_by_run(self):
        overview = json.loads(self.get('/api/overview'))
        drawn = self.script('(last=DATA,paintJobs(),box.innerHTML)', 'DATA', overview)
        self.assertEqual(re.findall(r'data-nhom-luot="(\d+)"', drawn), ['1', '2', '3'], drawn[:600])
        groups = {n: self.text(self.block(drawn, f'data-nhom-luot="{n}"')) for n in (1, 2, 3)}
        self.assertTrue(all(w in groups[1] for w in ('Lượt 1 ·', 'p1', 'p2')), groups[1])
        self.assertTrue('p3' in groups[2] and 'p3' in groups[3] and 'p1 ·' not in groups[2] + groups[3], groups)

    def test_new_page_words_have_english(self):
        from onecrew.v2 import tracking_text, tracking_web
        self.assertIn('var RW={', tracking_web.PAGE, 'the page has no words of its own for runs')
        table = tracking_web.PAGE[tracking_web.PAGE.index('var RW={'):tracking_web.PAGE.index('function runCause')]
        words = re.findall(r"\b(\w+):'([^']*)'", table)
        self.assertGreater(len(words), 50)
        self.assertEqual([w for w in words if f"{w[0]}:'{w[1]}'" not in tracking_text.PAGE], [])

    def test_page_script_declares_no_function_twice(self):
        """The page's script is put together from several modules: a second function of one name silently replaces the first."""
        from onecrew.v2 import tracking_web
        names = re.findall(r'(?m)^function (\w+)\(', tracking_web.PAGE)
        self.assertGreater(len(names), 100)
        self.assertEqual(sorted({n for n in names if names.count(n) > 1}), [])

    def test_runs_are_numbered_by_when_they_started(self):
        """D3: the number follows the start time, not the order of the ledger rows; equal and missing times keep the row order."""
        from onecrew.v2 import tracking_parts
        world = self.own_world()
        world.plan('T9')
        root = world.state('T9')['task_id']
        # in the order the rows are written: later, earlier, no time at all, the same time as the first
        rows = (('r00000001', '10:05'), ('r00000002', '10:00'), ('r00000003', None), ('r00000004', '10:05'))
        with world.ledger.transaction(write=True) as conn:
            for run, at in rows:
                payload = dict({'run': run, 'parts': [{'id': 'p1', 'files': ['a.txt']}]}, **({'at': f'2026-12-03T{at}:00+00:00'} if at else {}))
                world.ledger._event(conn, root, 'parts.started', payload)
        with world.ledger.transaction() as conn:
            seen = tracking_parts.view(conn, root, world.ledger.project_id)
            named = tracking_parts.numbers(conn, root)
        expected = [(1, 'r00000002'), (2, 'r00000003'), (3, 'r00000001'), (4, 'r00000004')]
        self.assertEqual([(r['number'], r['run']) for r in seen['runs']], expected)
        self.assertEqual(sorted((n, run) for run, (n, _) in named.items()), expected)

    # ---- P2: the task of a part, the Sessions page, one "needs you" --------------------------------------------------------
    def child_activity(self, number, part):
        run = self.parts(self.task_answer())['runs'][number - 1]
        task = next(p for p in run['parts'] if p['part'] == part)['task_id']
        return json.loads(self.get(f'/api/activity?task_id={task}&project_id={self.world.ledger.project_id}'))

    def activity_page(self, answer):
        return self.script('(renderJobActivity(DATA),box.innerHTML)', 'DATA', answer)

    def sessions_page(self, query=''):
        return self.get(f'/sessions?plan=P1&project_id={self.world.ledger.project_id}{query}')

    def every_run(self, more=''):
        return self.sessions_page(f'&runs={self.world.state("P1")["task_id"]}{more}')

    def exchanged(self, html):
        return re.findall(r'<li data-chieu=.*?</li>', html, re.S)

    def test_child_task_shows_its_own_exchange(self):
        answer = self.child_activity(1, 'p1')
        talk = json.dumps(answer.get('run_part'), ensure_ascii=False)
        self.assertTrue('GIAO-P1' in talk and 'TRA-P1' in talk, talk)
        self.assertNotIn('GIAO-P2', talk)
        page = self.activity_page(answer)
        self.assertTrue('GIAO-P1' in page and 'TRA-P1' in page, page[:600])
        self.assertNotIn('GIAO-P2', page)

    def test_child_task_status_names_the_run_check(self):
        page = self.text(self.activity_page(self.child_activity(1, 'p1')))
        self.assertIn('Kiểm của lượt · Đạt', page)
        self.assertNotIn('Kiểm chứng chính thức', page)
        self.assertNotIn('Nghiệm thu', page)

    def test_sessions_picker_names_runs(self):
        picker = self.block(self.sessions_page(), 'class="picker"')
        links = [self.text(x) for x in re.findall(r'<a [^>]*>(.*?)</a>', picker, re.S)]
        for number, result in ((1, 'Đạt'), (2, 'bị dừng'), (3, 'Đạt')):
            with self.subTest(run=number):
                self.assertTrue(any(re.fullmatch(rf'Lượt {number} · \d\d:\d\d · {result}', x) for x in links), links)
        self.assertEqual([x for x in links if re.search(r'r[0-9a-f]{8}', x)], [])

    def lines(self, page, number):
        """The part lines of one run in a runs= list."""
        return re.findall(r'<li\b.*?</li>', self.block(page, f'data-nhom-luot="{number}"'), re.S)

    def opened(self, page, number):
        """(session, part) of each "Xem trao đổi" link of one run in a runs= list."""
        found = re.findall(r'<a href="/sessions\?([^"]*)">Xem trao đổi</a>', self.block(page, f'data-nhom-luot="{number}"'))
        queries = [parse_qs(unescape(x)) for x in found]
        return [(q.get('session', [None])[0], q.get('part', [None])[0]) for q in queries]

    def test_sessions_all_runs_and_part_marks(self):
        """runs=<task> is a list: one group for each run, a line for each part, a link to the run's own page; nothing that was said."""
        runs = self.parts(self.task_answer())['runs']
        page = self.every_run()
        self.assertEqual(re.findall(r'data-nhom-luot="(\d+)"', page), ['1', '2', '3'])
        first = self.block(page, 'data-moi-luot')
        self.assertIn('Cả 3 lượt của P1', first)
        self.assertRegex(first, r'<a href="/sessions\?plan=P1&amp;project_id=[^"&]+">Tất cả</a>')
        english = self.every_run('&lang=en')
        self.assertTrue('All 3 runs of P1' in english and 'See the exchange' in english)
        for text in (page, english, self.every_run('&part=p3')):
            self.assertEqual(re.findall(r'(?:GIAO|TRA)-\w+|data-chieu', text), [])
        self.assertNotIn('data-phan=', page)
        for number, result, parts in ((1, 'Đạt', ['p1', 'p2']), (2, 'bị dừng', ['p3']), (3, 'Đạt', ['p3'])):
            with self.subTest(run=number):
                self.assertRegex(self.text(self.block(page, f'data-nhom-luot="{number}"')), rf'Lượt {number} · \d\d:\d\d · {result} ')
                self.assertEqual([self.text(x).split()[0] for x in self.lines(page, number)], parts)
                self.assertEqual(self.opened(page, number), [(runs[number - 1]['key'], None)])
        self.assertIn('chưa ghi trong sổ', self.text(self.lines(page, 2)[0]), 'a stopped part has no recorded money')
        # part=: the lines of that part are marked and every link keeps it
        marked = self.every_run('&part=p3')
        for number, own in ((1, [False, False]), (2, [True]), (3, [True])):
            with self.subTest(run=number, part='p3'):
                self.assertEqual(['data-phan="p3"' in x for x in self.lines(marked, number)], own)
                self.assertEqual(self.opened(marked, number), [(runs[number - 1]['key'], 'p3')])
        # the page of one run marks the items of the part
        for number, part, tags in ((1, 'p1', {'GIAO-P1': True, 'TRA-P1': True, 'GIAO-P2': False, 'TRA-P2': False}),
                                   (3, 'p3', {'GIAO-P3': True, 'TRA-P3': True})):
            items = self.exchanged(self.sessions_page(f'&session={runs[number - 1]["key"]}&part={part}'))
            for tag, mine in tags.items():
                with self.subTest(run=number, tag=tag):
                    found = [x for x in items if tag in x]
                    self.assertTrue(found)
                    self.assertEqual({f'data-phan="{part}"' in x for x in found}, {mine})
        # a part no run has is never written back; another task's id lists nothing
        odd = self.every_run('&part=%3Cimg%3E')
        self.assertNotIn('data-phan=', odd)
        self.assertEqual({part for number in (1, 2, 3) for _, part in self.opened(odd, number)}, {None})
        other = self.sessions_page('&runs=TASK-other')
        self.assertNotIn('data-nhom-luot', other)
        self.assertNotIn('GIAO-P1', other)

    def test_sessions_list_reads_no_brief_or_reply(self):
        """The list and the bare page do not even read what was said: what they are drawn from has no brief and no reply."""
        from onecrew.v2 import tracking_parts
        real, seen = tracking_parts.view, []

        def spy(*args, **kwargs):
            seen.append(real(*args, **kwargs))
            return seen[-1]
        with patch.object(tracking_parts, 'view', spy):
            self.every_run('&part=p1')
            self.sessions_page()
        self.assertEqual(len(seen), 2)
        self.assertEqual({(p['brief'], p['answered']) for value in seen for r in value['runs'] for p in r['parts']}, {(None, False)})
        with self.world.ledger.transaction() as conn:       # the records do hold them: the other pages read them
            whole = real(conn, self.world.state('P1')['task_id'], self.world.ledger.project_id)
        self.assertTrue(all(p['brief'] for r in whole['runs'] for p in r['parts']))

    def test_sessions_money_and_order(self):
        world = self.own_world()
        world.plan('P1')
        done = world.run('P1', world.doc(('p1', ['a.txt'], order('P1', write={'a.txt': 'two\n'})),
                                         ('p2', ['b.txt'], order('P2', write={'b.txt': 'new\n'}))))
        self.assertEqual(done['state'], 'done', done)
        # as an adapter that counts money records it, in this case's own ledger: p1's finish and its reply once more, in USD
        finished = self.only(world.events('P1', 'parts.part_finished'), part='p1')
        reply = next(p for _, p in world.events('P1', 'hook.exchange') if p.get('direction') == 'return' and p['from']['id'] == 'p1')
        task = world.state('P1')['task_id']
        with world.ledger.transaction(write=True) as conn:
            world.ledger._event(conn, task, 'parts.part_finished', dict(finished, spent=0.00345, unit='usd'))
            world.ledger._event(conn, task, 'hook.exchange', dict(reply, keys=['usd-reply'], spent=0.00345, unit='usd'))
        keep_vietnamese(world.ledger.state_root)
        with Served(world.ledger.state_root) as server:
            address = f'/sessions?plan=P1&project_id={world.ledger.project_id}'
            listed = self.get(f'{address}&runs={task}', server)
            key = self.task_answer('P1', world, server)['parts']['runs'][0]['key']
            talk = self.get(f'{address}&session={key}', server)
        lines = [self.text(x) for x in self.lines(listed, 1)]
        self.assertEqual([x.split()[0] for x in lines], ['p1', 'p2'])
        self.assertEqual(lines[0], 'p1 · đã dùng 0,0035 USD')
        items = self.exchanged(talk)
        self.assertLess(next(n for n, x in enumerate(items) if 'GIAO-P1' in x), next(n for n, x in enumerate(items) if 'GIAO-P2' in x))
        self.assertTrue(any('đã dùng 0,0035 USD' in x for x in items))
        from onecrew.v2 import tracking_sessions
        rows = [{'direction': 'delegate', 'keys': [part], 'from': {'role': 'lead', 'id': None, 'name': None},
                 'to': {'role': 'worker', 'id': part, 'name': None}, 'observed_at': f'2026-12-03T10:00:{second}+00:00'}
                for part, second in (('p2', '01'), ('p1', '21'))]
        self.assertEqual([r['to']['id'] for r, _ in tracking_sessions.exchange_items(rows, ['p1', 'p2'])], ['p1', 'p2'], 'one time: p1 first')
        self.assertEqual([r['to']['id'] for r, _ in tracking_sessions.exchange_items(rows)], ['p2', 'p1'], 'other sessions: by time as before')

    def test_both_pages_write_one_amount_the_same_way(self):
        """A half-way amount (0.00345) reads the same on the task page and on the Sessions page, and so does what a float sum makes of it."""
        run = self.parts(self.task_answer())['runs'][2]
        self.assertIn('đã dùng 0,0035 USD', self.sessions_page(f'&session={run["key"]}'))
        answer = self.task_answer()
        answer['parts']['runs'][2]['parts'][0].update(spent=0.00345, unit='usd')
        answer['parts']['spent'] = [{'unit': 'usd', 'total': 0.00345}]
        page = self.detail_page(answer)
        self.assertIn('0,0035 USD', self.text(self.block(page, 'data-o="p3:3"')))
        self.assertIn('0,0035 USD', self.text(self.block(page, 'data-dau-trang')))
        from onecrew.v2 import tracking_parts
        amounts = [0, 0.00345, 0.00135 + 0.0021, 0.00005, 0.000049999, 1.00005, 2.675, 0.1 + 0.2, 12345.67895, 1e-07, 3]
        self.assertEqual(page_js.run(f'{json.dumps(amounts)}.map(runUsd)'), [tracking_parts.usd(x) for x in amounts])
        self.assertEqual([tracking_parts.usd(x) for x in amounts[1:4]], ['0,0035 USD', '0,0035 USD', '0,0001 USD'])

    def test_needs_you_one_source_with_names(self):
        from onecrew.v2 import tracking_activity, tracking_dashboard
        world = self.own_world()
        world.proposed('P2', 'Việc thử thứ hai, chờ duyệt')
        ledger = world.ledger
        with ledger.transaction(write=True) as conn:        # a plain job that sits failed
            conn.execute('INSERT INTO tasks VALUES(?,?,?,?,?,?,?,?)', ('TASK-stuck', ledger.project_id, ledger.project_path, 'job-stuck', '0' * 64,
                                                                      json.dumps({'title': 'Việc kẹt'}), '2026-12-03T00:00:00+00:00', '2027-01-01T00:00:00+00:00'))
            ledger._event(conn, 'TASK-stuck', 'task.submitted', {'request_key': 'job-stuck'})
        keep_vietnamese(ledger.state_root)
        real = tracking_activity.execution_state
        with patch.object(tracking_activity, 'execution_state', lambda conn, task, checkpoint: 'failed' if task == 'TASK-stuck' else real(conn, task, checkpoint)):
            with Served(ledger.state_root) as server:
                overview = json.loads(self.get('/api/overview?list=1', server))      # as the Work page asks for it
            board = tracking_dashboard.page(ledger.state_root).decode('utf-8')
        listed = self.text(self.block(board, 'data-can-ban'))
        self.assertIn('Việc kẹt · xem lỗi', listed)
        self.assertRegex(listed, r'P2: [^·]*· duyệt')
        # the Work page draws its count and its names from the same answer
        hero = self.script('(last=DATA,[heroHtml(),groupCounts().need])', 'DATA', overview)
        self.assertEqual(hero[1], 2)
        self.assertIn('data-attn="need" data-count="2"', board)
        self.assertEqual(overview['list']['groups']['need'], 1, 'the plan')
        named = self.text(self.block(hero[0], 'data-can-ban'))
        self.assertRegex(named, r'P2: [^·]*· duyệt')
        self.assertIn('Việc kẹt · xem lỗi', named)

    # ---- controls ----------------------------------------------------------------------------------------------------------
    def test_bare_page_shows_no_brief_or_reply(self):
        """D8: without session= and without a runs= naming this task, no hand-over or reply of any run is on the page, in either language."""
        for query in ('', '&part=p1', '&runs=', '&runs=TASK-other', '&lang=en'):
            with self.subTest(query=query):
                page = self.sessions_page(query)
                self.assertEqual(re.findall(r'(?:GIAO|TRA)-\w+|data-chieu|data-moi-luot', page), [])

    def test_all_sessions_view_still_shows_no_content(self):
        page = self.sessions_page()
        self.assertTrue('GIAO-P1' not in page and 'TRA-P1' not in page and 'data-chieu' not in page)

    def test_opening_pages_adds_no_ledger_rows(self):
        def rows():
            with self.world.ledger.transaction() as conn:
                return conn.execute('SELECT count(*), max(seq) FROM events').fetchone()[:]
        before = tuple(rows())
        from onecrew.v2 import tracking_dashboard
        self.every_run('&part=p1')
        self.sessions_page()
        self.child_activity(1, 'p1')
        self.get('/api/overview')
        tracking_dashboard.page(self.world.ledger.state_root)
        self.assertEqual(tuple(rows()), before)

    def test_task_without_runs_is_unchanged(self):
        answer = self.task_answer('P2')      # proposed only, never run
        self.assertNotIn('parts', answer)
        html = self.detail_page(answer)
        self.assertNotIn('data-dau-trang', html)
        self.assertNotIn('data-luot', html)
        self.assertIn('id="back">‹ Quay lại</button>', html)

    def test_parts_without_title_keep_their_records(self):
        started = self.only(self.world.events('P1', 'parts.started'), run=self.first['run'])
        self.assertEqual([sorted(p) for p in started['parts']], [['files', 'id'], ['files', 'id']])
        done = [p for _, p in self.world.events('P1', 'parts.part_finished') if p['state'] == 'done']
        self.assertEqual(len(done), 3)
        self.assertEqual([k for p in done for k in ('tokens', 'cause') if k in p], [])


if __name__ == '__main__':
    unittest.main()
