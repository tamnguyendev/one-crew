"""DOCCHONG: a read opened inside a read of the same thread and ledger joins it, so it never waits for a writer that waits for it."""
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from onecrew.ledger import Ledger, LedgerBusy, LedgerError, utcnow
from onecrew.v2 import notification_cli, report

BUSY = 'ONECREW_LEDGER_BUSY_SECONDS'


class NestedReadTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        (self.base / 'project').mkdir()
        self.ledger = self.make('state')
        env = patch.dict(os.environ, {BUSY: '3'})
        env.start()
        self.addCleanup(env.stop)

    def make(self, state):
        ledger = Ledger(self.base / 'project', self.base / state)
        with ledger.transaction(write=True) as conn: conn.execute('CREATE TABLE seen(x)')
        return ledger

    def add(self, value=1):
        with self.ledger.transaction(write=True) as conn: conn.execute('INSERT INTO seen VALUES(?)', (value,))

    @staticmethod
    def count(conn):
        return conn.execute('SELECT count(*) FROM seen').fetchone()[0]

    def closed(self, conn):
        with self.assertRaises(sqlite3.ProgrammingError): conn.execute('SELECT 1')

    @staticmethod
    def writer_is_waiting(ledger):
        """True once a writer waits at COMMIT: it then holds the PENDING lock, so SQLite refuses a new reader. False after 10 s."""
        probe = sqlite3.connect(ledger.path.as_uri() + '?mode=ro', uri=True, timeout=0)
        try:
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline:
                try: probe.execute('SELECT count(*) FROM sqlite_master').fetchall()
                except sqlite3.OperationalError: return True
                time.sleep(0.01)
            return False
        finally:
            probe.close()

    def against_a_writer(self, ledger, read):
        """Runs read(meet) beside a writer of `ledger`. `meet`, called inside an open read, returns once that writer waits for this read."""
        reading, met, errors = threading.Event(), [], []

        def meet():
            reading.set()
            met.append(self.writer_is_waiting(ledger))

        def reader():
            try: read(meet)
            except Exception as error: errors.append(('reader', repr(error)))

        def writer():
            if not reading.wait(20): return
            try:
                with ledger.transaction(write=True) as conn: conn.execute('CREATE TABLE written(x)')
            except Exception as error: errors.append(('writer', repr(error)))

        threads = [threading.Thread(target=reader, daemon=True), threading.Thread(target=writer, daemon=True)]
        for thread in threads: thread.start()
        for thread in threads: thread.join(40)
        self.assertEqual([thread.is_alive() for thread in threads], [False, False])
        self.assertEqual(met, [True], 'the writer never waited for the outer read: nothing was tested')
        self.assertEqual(errors, [])
        with ledger.transaction() as conn: conn.execute('SELECT * FROM written')

    @staticmethod
    def plain(ledger):
        return ledger

    @staticmethod
    def reporting(ledger):
        return report._Reader(ledger.state_root, ledger.project_id, ledger.project_path)

    def test_nested_read_does_not_wait_for_a_writer_that_waits_for_it(self):
        kinds = {'Ledger': self.plain, 'Reader': self.reporting}
        for first in kinds:
            for second in kinds:
                with self.subTest(outer=first, inner=second):
                    ledger = self.make(first + second)

                    def read(meet):
                        with kinds[first](ledger).transaction() as outer:
                            self.count(outer)
                            meet()
                            with kinds[second](ledger).transaction() as inner:
                                self.assertIs(inner, outer)
                                self.count(inner)

                    self.against_a_writer(ledger, read)

    def test_notifications_pull_does_not_wait_for_a_writer(self):
        ledger = self.ledger
        with ledger.transaction(write=True) as conn:
            now = utcnow()
            conn.execute('INSERT INTO tasks VALUES(?,?,?,?,?,?,?,?)',
                         ('T1', ledger.project_id, ledger.project_path, 'plan-ns:THU', 'r', json.dumps({'title': 'thu'}), now, now))
            ledger._event(conn, 'T1', 'plan.proposed', {'plan': 'THU', 'revision': 1, 'sha': '0' * 64, 'at': now, 'author': 'x'})
        found, real = [], report._anchors

        def read(meet):
            waiting = [meet]

            def anchors(state_root):            # reached from inside the read transaction of pull
                if waiting: waiting.pop()()
                return real(state_root)

            with patch.object(report, '_anchors', anchors):
                found.append(notification_cli.pull(ledger, 'thu'))

        self.against_a_writer(ledger, read)
        self.assertEqual(len(found[0]['notifications']), 1)

    def test_a_lock_error_in_the_inner_read_is_still_ledger_busy(self):
        with self.ledger.transaction():
            with self.assertRaises(LedgerBusy):
                with self.ledger.transaction(): raise sqlite3.OperationalError('database is locked')
        with self.reporting(self.ledger).transaction():
            with self.assertRaises(LedgerBusy):
                with self.ledger.transaction(): raise sqlite3.OperationalError('database is locked')

    def test_an_outer_read_that_leaves_first_does_not_end_the_inner_one(self):
        for first in (self.plain, self.reporting):
            for error in (None, KeyError('outer')):
                with self.subTest(outer=first.__name__, error=error):
                    outer, inner = first(self.ledger).transaction(), self.ledger.transaction()
                    conn = outer.__enter__()
                    self.assertIs(inner.__enter__(), conn)
                    if error is None: outer.__exit__(None, None, None)
                    else: self.assertFalse(outer.__exit__(KeyError, error, None))
                    self.assertTrue(conn.in_transaction, 'the inner read keeps its snapshot')
                    self.assertEqual(self.count(conn), 0)
                    inner.__exit__(None, None, None)
                    self.closed(conn)

    def test_the_report_reader_keeps_its_own_rules_when_it_is_the_outer_read(self):
        reader = self.reporting(self.ledger)
        with self.assertRaises(LedgerError):
            with reader.transaction(write=True): pass
        with reader.transaction() as conn:
            self.assertEqual(conn.execute('PRAGMA query_only').fetchone()[0], 1)
        empty = Ledger(self.base / 'project', self.base / 'empty')
        empty.state_root.mkdir()
        sqlite3.connect(empty.path).close()
        with self.assertRaises(LedgerError):
            with self.reporting(empty).transaction(): pass

    def test_error_in_the_inner_read_leaves_the_outer_one_working(self):
        with self.ledger.transaction() as outer:
            for failing in ('raise', 'SELECT * FROM missing'):
                with self.assertRaises((KeyError, sqlite3.OperationalError)):
                    with self.ledger.transaction() as inner:
                        if failing == 'raise': raise KeyError(failing)
                        inner.execute(failing)
                self.assertTrue(outer.in_transaction)
                self.assertEqual(self.count(outer), 0)
        self.closed(outer)
        with self.assertRaises(KeyError):
            with self.ledger.transaction():
                with self.ledger.transaction(): raise KeyError('through both')
        self.add()

    def test_read_inside_a_write_and_write_inside_a_read_keep_their_own_connection(self):
        with self.ledger.transaction(write=True) as writer:
            writer.execute('INSERT INTO seen VALUES(1)')
            with self.ledger.transaction() as reader:
                self.assertIsNot(reader, writer)
                self.assertEqual(self.count(reader), 0, 'only the committed state')
                with self.ledger.transaction() as inner: self.assertIs(inner, reader)
        with self.ledger.transaction() as reader:
            with patch.dict(os.environ, {BUSY: '0.2'}), self.assertRaises(LedgerBusy):     # as before: it cannot commit while its thread reads
                with self.ledger.transaction(write=True) as writer: self.assertIsNot(writer, reader)
            self.assertEqual(self.count(reader), 1)

    def test_threads_and_other_ledgers_do_not_share_a_connection(self):
        other, found = self.make('other'), []

        def second():
            with self.ledger.transaction() as conn: found.append((conn, self.count(conn)))

        with self.ledger.transaction() as conn:
            thread = threading.Thread(target=second, daemon=True)
            thread.start()
            thread.join(10)
            self.assertEqual(len(found), 1)
            self.assertIsNot(found[0][0], conn)
            with other.transaction() as elsewhere: self.assertIsNot(elsewhere, conn)
            with Ledger(self.base / 'project', self.base / 'state').transaction() as same: self.assertIs(same, conn)

    def test_a_read_after_leaving_sees_new_data(self):
        with self.ledger.transaction() as first:
            with self.ledger.transaction() as inner: self.assertIs(inner, first)
            self.assertEqual(self.count(first), 0)
        self.closed(first)
        self.add()
        with self.ledger.transaction() as again:
            self.assertIsNot(again, first)
            self.assertEqual(self.count(again), 1)

    def test_a_write_after_reads_that_left_out_of_order(self):
        outer, inner = self.ledger.transaction(), self.ledger.transaction()
        outer.__enter__()
        inner.__enter__()
        outer.__exit__(None, None, None)
        inner.__exit__(None, None, None)
        self.add()
        with self.ledger.transaction() as again: self.assertEqual(self.count(again), 1)

    def test_a_ledger_that_is_not_there_still_reads_as_none(self):
        missing = Ledger(self.base / 'project', self.base / 'missing')
        with missing.transaction() as outer:
            with missing.transaction() as inner: self.assertEqual((outer, inner), (None, None))
        self.assertFalse(missing.state_root.exists())


if __name__ == '__main__':
    unittest.main()
