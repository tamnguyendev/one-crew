"""DEV31 slice C (issue #32): machine-level leases of heavy shared resources."""
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from onecrew.ledger import LedgerError
from onecrew import resource_lease
from onecrew.resource_lease import Leases, Unmanaged
from onecrew.v2 import engine
from tests.ngonngu_vi import keep_vietnamese

SLEEP = [sys.executable, '-c', 'import time; time.sleep(120)']


class Clock:
    def __init__(self): self.now = dt.datetime(2026, 11, 18, 1, 0, tzinfo=dt.timezone.utc)
    def __call__(self): return self.now
    def advance(self, seconds): self.now += dt.timedelta(seconds=seconds)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name) / 'machine'
        self.clock = Clock()
        self.procs = []
        self.addCleanup(self.reap)
        self.leases = self.store()

    def store(self, domain=('gate', 'emulator', 'db:dev')):
        return Leases(self.home, domain=domain, clock=self.clock)

    def child(self):
        proc = subprocess.Popen(SLEEP); self.procs.append(proc); return proc

    def kill(self, proc):
        proc.kill(); proc.wait(10)

    def reap(self):
        for proc in self.procs:
            if proc.poll() is None: proc.kill(); proc.wait(10)


class ResourceLeaseTests(Base):
    def test_exclusive_no_two_heavy(self):
        a, b = self.child(), self.child()
        first = self.leases.claim('gate', session='s1', pid=a.pid)
        second = self.leases.claim('gate', session='s2', pid=b.pid)
        self.assertEqual(first['status'], 'granted')
        self.assertEqual(second['status'], 'waiting')
        self.assertEqual(second['position'], 1)
        self.assertEqual(second['held_by'][0]['session'], 's1')
        view = self.leases.status('gate')['resources'][0]
        self.assertEqual(len(view['holders']), 1)
        self.assertEqual(self.leases.claim('gate', pid=b.pid, claim_id=second['claim'], token=second['token'])['status'], 'waiting')  # still waiting
        self.leases.release('gate', first['claim'], first['token'])
        self.assertEqual(self.leases.claim('gate', pid=b.pid, claim_id=second['claim'], token=second['token'])['status'], 'granted')

    def test_light_still_runs(self):
        a, b, c = self.child(), self.child(), self.child()
        self.leases.claim('gate', session='heavy', pid=a.pid)
        # work that claims nothing is not touched at all; another resource is independent; a different resource's reader is free
        self.assertEqual(self.leases.claim('emulator', mode='light', session='light', pid=b.pid)['status'], 'granted')
        self.assertEqual(self.leases.claim('emulator', mode='shared', session='light2', pid=c.pid)['status'], 'granted')
        self.assertTrue(self.leases.status('emulator')['resources'][0]['holders'][0]['mode'] == 'read')

    def test_two_state_roots(self):
        a, b = self.child(), self.child()
        one = Leases(self.home, domain=['gate'], clock=self.clock)
        two = Leases(self.home, domain=['gate'], clock=self.clock)   # another process / state root: same machine folder
        self.assertEqual(one.claim('Gate ', state_root=r'C:\roots\one', pid=a.pid)['status'], 'granted')
        got = two.claim('  GATE', state_root=r'C:\roots\two', pid=b.pid)   # name is normalized: same key
        self.assertEqual(got['status'], 'waiting')
        self.assertEqual(got['held_by'][0]['state_root'], r'C:\roots\one')
        self.assertEqual(two.status('gate')['resources'][0]['holders'][0]['state_root'], r'C:\roots\one')

    def test_lease_expired_process_alive(self):
        a, b = self.child(), self.child()
        held = self.leases.claim('gate', session='slow', pid=a.pid, ttl=60)
        self.clock.advance(3600)
        view = self.leases.status('gate')['resources'][0]
        self.assertFalse(view['free'])
        self.assertEqual(view['holders'][0]['state'], 'expired_holder_alive')
        self.assertEqual(self.leases.claim('gate', session='eager', pid=b.pid)['status'], 'waiting')   # never handed over on expiry
        self.assertFalse(any(e['event'].startswith('released') for e in self.leases.events('gate')))
        self.leases.claim('gate', pid=a.pid, claim_id=held['claim'], token=held['token'], ttl=60)   # the holder may renew
        self.assertEqual(self.leases.status('gate')['resources'][0]['holders'][0]['state'], 'held')

    def test_holder_and_waiter_shown(self):
        a, b = self.child(), self.child()
        self.leases.claim('db:dev', session='S-hold', plan='PLAN-1', state_root=r'D:\state\a', pid=a.pid, ttl=600)
        self.leases.claim('db:dev', session='S-wait', plan='PLAN-2', state_root=r'D:\state\b', pid=b.pid)
        view = self.leases.status('db:dev')['resources'][0]
        holder, waiter = view['holders'][0], view['waiters'][0]
        for field, value in (('session', 'S-hold'), ('plan', 'PLAN-1'), ('state_root', r'D:\state\a'), ('pid', a.pid)):
            self.assertEqual(holder[field], value)
        self.assertTrue(holder['since']); self.assertTrue(holder['until']); self.assertEqual(holder['state'], 'held')
        self.assertEqual((waiter['session'], waiter['plan'], waiter['state_root'], waiter['pid'], waiter['position']),
                         ('S-wait', 'PLAN-2', r'D:\state\b', b.pid, 1))

    def test_release_after_death_only(self):
        a, b, c = self.child(), self.child(), self.child()
        held = self.leases.claim('gate', session='h', pid=a.pid, ttl=10)
        waiter = self.leases.claim('gate', session='w', pid=b.pid)
        self.clock.advance(1000)                       # long past `until`
        self.assertFalse(self.leases.reconcile())       # expiry alone frees nothing
        self.assertFalse(self.leases.status('gate')['resources'][0]['free'])
        with self.assertRaises(LedgerError): self.leases.release('gate', 'LS-not-the-holder', held['token'])     # only the holder releases
        self.kill(a)
        self.assertEqual(self.leases.status('gate')['resources'][0]['holders'][0]['state'], 'dead_unreleased')
        self.assertTrue(self.leases.reconcile())
        view = self.leases.status('gate')['resources'][0]
        self.assertEqual(view['holders'][0]['session'], 'w')   # the waiter got it after the death was confirmed
        self.assertTrue(any(e['event'] == 'released_after_death' and e['claim'] == held['claim'] for e in self.leases.events('gate')))
        self.assertEqual(self.leases.release('gate', view['holders'][0]['claim'], waiter['token'])['status'], 'released')   # explicit release works

    def test_crash_recovery(self):
        a, b = self.child(), self.child()
        crashed = self.leases.claim('emulator', session='crash', plan='P', state_root='R', pid=a.pid)
        self.kill(a)                                    # died without releasing
        taken = self.store().claim('emulator', session='next', pid=b.pid)   # next claimant reconciles by itself
        self.assertEqual(taken['status'], 'granted')
        record = [e for e in self.leases.events('emulator') if e['event'] == 'released_after_death']
        self.assertEqual(len(record), 1)
        self.assertEqual((record[0]['claim'], record[0]['session'], record[0]['plan'], record[0]['state_root'], record[0]['pid']),
                         (crashed['claim'], 'crash', 'P', 'R', a.pid))
        self.assertIn('not released by the holder', record[0]['note'])

    def test_outside_domain_not_claimed(self):
        a = self.child()
        with self.assertRaises(Unmanaged): self.leases.claim('printer', pid=a.pid)
        self.assertEqual([r['resource'] for r in self.leases.status()['resources']], [])
        self.assertFalse((self.home / 'leases.json').exists())    # nothing was written for it
        empty = Leases(self.home, clock=self.clock)               # no declared domain at all: nothing is managed
        with self.assertRaises(Unmanaged): empty.claim('gate', pid=a.pid)
        empty.declare(['Gate'])
        self.assertEqual(empty.claim('gate', pid=a.pid)['status'], 'granted')
        with self.assertRaises(Unmanaged): empty.claim('printer', pid=a.pid)

    def test_read_write_dependency(self):
        a, b, c, d = (self.child() for _ in range(4))
        r1 = self.leases.claim('db:dev', mode='read', session='r1', pid=a.pid)
        r2 = self.leases.claim('db:dev', mode='read', session='r2', pid=b.pid)
        self.assertEqual((r1['status'], r2['status']), ('granted', 'granted'))          # two readers share
        w = self.leases.claim('db:dev', mode='write', session='w', pid=c.pid)
        self.assertEqual(w['status'], 'waiting')                                          # a writer waits for the readers
        r3 = self.leases.claim('db:dev', mode='read', session='r3', pid=d.pid)
        self.assertEqual(r3['status'], 'waiting')                                         # no jumping the waiting writer
        self.leases.release('db:dev', r1['claim'], r1['token']); self.leases.release('db:dev', r2['claim'], r2['token'])
        view = self.leases.status('db:dev')['resources'][0]
        self.assertEqual([h['session'] for h in view['holders']], ['w'])                  # writer holds; the reader waits
        self.assertEqual([x['session'] for x in view['waiters']], ['r3'])
        self.leases.release('db:dev', w['claim'], w['token'])
        self.assertEqual(self.leases.status('db:dev')['resources'][0]['holders'][0]['session'], 'r3')

    def test_cli_status_and_claim(self):
        a = self.child()
        self.assertEqual(resource_lease.main(['--home', str(self.home), 'declare', 'gate']), 0)
        self.assertEqual(resource_lease.main(['--home', str(self.home), 'claim', 'gate', '--pid', str(a.pid), '--session', 'cli']), 0)
        self.assertEqual(resource_lease.main(['--home', str(self.home), 'claim', 'gate', '--pid', str(a.pid)]), 3)   # waits: exit 3
        self.assertEqual(resource_lease.main(['--home', str(self.home), 'claim', 'nope', '--pid', str(a.pid)]), 2)    # unmanaged: refused
        self.assertEqual(resource_lease.main(['--home', str(self.home), 'status']), 0)


class ResourceLeaseReviewTests(Base):
    """Opus review of 9cbafd4: F2 (claim id is not a credential), F3 (renewal keeps the mode), F4 (lock owner token)."""

    def holders(self, resource='gate'):
        return [(h['session'], h['mode']) for h in self.leases.status(resource)['resources'][0]['holders']]

    def test_claim_id_is_not_a_credential(self):
        a, b, other = self.child(), self.child(), self.child()
        held = self.leases.claim('gate', session='A', pid=a.pid)
        wait = self.leases.claim('gate', session='B', pid=b.pid)
        seen = self.leases.status('gate')['resources'][0]['holders'][0]['claim']    # status shows the id to everybody
        self.assertEqual(seen, held['claim'])
        before = (self.home / 'leases.json').read_bytes(); events = len(self.leases.events('gate'))
        # the impostor knows the claim id AND the live holder's pid (both are visible in `status`) but not the token
        for wrong in (None, '', 'not-the-token', wait['token']):
            with self.assertRaises(LedgerError): self.leases.claim('gate', session='X', pid=a.pid, claim_id=seen, token=wrong)    # renews
            with self.assertRaises(LedgerError): self.leases.release('gate', seen, wrong)                                         # releases
        with self.assertRaises(LedgerError): self.leases.claim('gate', pid=b.pid, claim_id=wait['claim'], token=held['token'])   # retries the waiter
        with self.assertRaises(LedgerError): self.leases.release('gate', wait['claim'], held['token'])                         # withdraws the waiter
        with self.assertRaises(LedgerError): self.leases.claim('gate', pid=b.pid, claim_id=wait['claim'])                       # no token at all
        self.assertEqual((self.home / 'leases.json').read_bytes(), before)    # nothing changed
        self.assertEqual(len(self.leases.events('gate')), events)
        self.assertEqual(self.holders(), [('A', 'write')])
        self.assertEqual(self.leases.claim('gate', pid=a.pid, claim_id=seen, token=held['token'])['status'], 'granted')   # the holder still renews
        self.assertEqual(self.leases.release('gate', wait['claim'], wait['token'])['status'], 'withdrawn')           # the waiter's own withdrawal
        self.assertEqual(self.leases.release('gate', seen, held['token'])['status'], 'released')                      # the holder's own release
        self.assertEqual(self.holders(), [])

    def test_token_is_shown_once_and_never_stored_or_listed(self):
        a, b = self.child(), self.child()
        held = self.leases.claim('gate', session='A', pid=a.pid)
        wait = self.leases.claim('gate', session='B', pid=b.pid)
        self.assertEqual(self.leases.claim('gate', pid=a.pid, claim_id=held['claim'], token=held['token']).get('token'), None)   # not repeated
        tokens = (held['token'], wait['token']); self.assertNotEqual(*tokens); self.assertGreaterEqual(len(held['token']), 40)
        seen = json.dumps(self.leases.status()) + json.dumps(self.leases.events()) + (self.home / 'leases.json').read_text(encoding='utf-8') \
            + (self.home / 'lease-events.jsonl').read_text(encoding='utf-8')
        for token in tokens: self.assertNotIn(token, seen)
        self.assertIn(resource_lease.Leases._token_sha(held['token']), (self.home / 'leases.json').read_text(encoding='utf-8'))   # only the hash

    def test_release_needs_the_token_in_cli(self):
        a, other = self.child(), self.child()
        base = ['--home', str(self.home)]
        resource_lease.main(base + ['declare', 'gate'])
        held = self.leases.claim('gate', pid=a.pid)
        with self.assertRaises(SystemExit): resource_lease.main(base + ['release', 'gate', held['claim']])     # --token is required
        self.assertEqual(resource_lease.main(base + ['release', 'gate', held['claim'], '--token', 'guess']), 2)
        self.assertEqual(resource_lease.main(base + ['claim', 'gate', '--pid', str(a.pid), '--claim', held['claim']]), 2)    # renewal w/o token
        self.assertEqual(self.holders(), [(None, 'write')])
        self.assertEqual(resource_lease.main(base + ['claim', 'gate', '--pid', str(a.pid), '--claim', held['claim'], '--token', held['token']]), 0)
        self.assertEqual(resource_lease.main(base + ['release', 'gate', held['claim'], '--token', held['token']]), 0)

    def test_renewal_keeps_the_mode(self):
        a, b = self.child(), self.child()
        r1 = self.leases.claim('gate', mode='read', session='R1', pid=a.pid)
        r2 = self.leases.claim('gate', mode='read', session='R2', pid=b.pid)
        self.assertEqual((r1['mode'], r2['mode']), ('read', 'read'))                                    # every grant states its mode
        with self.assertRaises(LedgerError) as raised:
            self.leases.claim('gate', mode='write', session='R1', pid=a.pid, claim_id=r1['claim'], token=r1['token'])      # a reader cannot renew as writer
        self.assertIn('release it and claim again', str(raised.exception))
        self.assertEqual(sorted(self.holders()), [('R1', 'read'), ('R2', 'read')])
        renewed = self.leases.claim('gate', mode='read', pid=a.pid, claim_id=r1['claim'], token=r1['token'])
        self.assertEqual((renewed['status'], renewed['mode']), ('granted', 'read'))
        w = self.leases.claim('gate', mode='write', session='W', pid=a.pid)
        self.assertEqual((w['status'], w['mode']), ('waiting', 'write'))
        with self.assertRaises(LedgerError): self.leases.claim('gate', mode='read', pid=a.pid, claim_id=w['claim'], token=w['token'])   # retry, other mode
        self.assertEqual(self.leases.claim('gate', mode='write', pid=a.pid, claim_id=w['claim'], token=w['token'])['mode'], 'write')

    def lock_path(self): return self.home / 'leases.lock'

    def test_lock_of_a_live_owner_is_never_stolen_by_age(self):
        a = self.child()
        with mock.patch.object(resource_lease, 'LOCK_WAIT', 0.3):
            with self.leases._locked():
                old = time.time() - 3600; os.utime(self.lock_path(), (old, old))     # a long stall inside the lock
                with self.assertRaises(LedgerError): self.store().claim('gate', pid=a.pid)        # busy, not a theft
                self.assertTrue(self.lock_path().exists())
            self.assertFalse(self.lock_path().exists())
            self.assertEqual(self.store().claim('gate', pid=a.pid)['status'], 'granted')

    def test_lock_of_a_dead_owner_is_stolen(self):
        a, dead = self.child(), self.child()
        token = {'pid': dead.pid, 'identity': self.leases._identity(dead.pid), 'nonce': 'x'}
        self.kill(dead)
        self.lock_path().parent.mkdir(parents=True, exist_ok=True); self.lock_path().write_text(json.dumps(token), encoding='utf-8')
        self.assertEqual(self.leases.claim('gate', pid=a.pid)['status'], 'granted')      # fresh file, but its owner is confirmed dead
        self.assertFalse(self.lock_path().exists())

    def test_unreadable_lock_is_stolen_only_when_very_old(self):
        a = self.child()
        self.home.mkdir(parents=True, exist_ok=True); self.lock_path().write_text('not json', encoding='utf-8')
        with mock.patch.object(resource_lease, 'LOCK_WAIT', 0.3):
            with self.assertRaises(LedgerError): self.leases.claim('gate', pid=a.pid)
            old = time.time() - resource_lease.LOCK_UNREADABLE_STALE - 60; os.utime(self.lock_path(), (old, old))
            self.assertEqual(self.leases.claim('gate', pid=a.pid)['status'], 'granted')

    def test_lock_release_keeps_a_foreign_lock(self):
        with self.leases._locked():
            self.lock_path().write_text(json.dumps({'pid': 1, 'identity': None, 'nonce': 'someone-else'}), encoding='utf-8')
        self.assertTrue(self.lock_path().exists())                                         # not ours any more: left alone
        self.assertEqual(json.loads(self.lock_path().read_text(encoding='utf-8'))['nonce'], 'someone-else')


OK = [sys.executable, '-c', 'print("ok")']
SEAM_CAPS = ['namespaced-storage', 'root-budget', 'internal-plan', 'sequential-engine', 'parallel-engine', 'execution-mode']
class NodeClaimOwnershipTests(Base):
    """Opus F1/F5: a node claim is renewed and released only by the process that holds it; a broken store fails closed."""

    def setUp(self):
        super().setUp()
        env = mock.patch.dict(os.environ, {'ONECREW_LEASE_HOME': str(self.home)}); env.start(); self.addCleanup(env.stop)
        Leases(self.home).declare(['gpu'])
        self.sr = Path(self.tmp.name) / 'state'; self.sr.mkdir()
        self.key = 'T1:build:g0'

    def claim(self, root=None, key=None, pid=None, labels=('gpu',)):
        return resource_lease.node_claim(root or self.sr, key or self.key, list(labels), session='s', plan='p', ttl=600, pid=pid)

    def gpu(self): return Leases(self.home).status('gpu')['resources'][0]

    def test_a_second_live_process_of_the_same_node_waits_and_releases_nothing(self):
        holder = self.child()
        a = self.claim(pid=holder.pid)
        self.assertEqual(a['status'], 'granted')
        b = self.claim(pid=os.getpid())                                           # another engine step of the same node, other process
        self.assertEqual(b['status'], 'waiting'); self.assertEqual(b['held'], [])
        self.assertIn('held by another engine step of this node', b['reason']); self.assertIn(str(holder.pid), b['reason'])
        resource_lease.node_release(self.sr, b['held'])                           # the engine releases what it holds: nothing
        view = self.gpu()
        self.assertFalse(view['free']); self.assertEqual(len(view['holders']), 1)
        self.assertTrue(list((self.sr / 'lease-claims').glob('*.json')))          # A's token file is still there
        other = Path(self.tmp.name) / 'state2'; other.mkdir()
        self.assertEqual(self.claim(root=other, key='T9:x:g0')['status'], 'waiting')   # another state root still waits
        resource_lease.node_release(self.sr, a['held'])                           # A's own release frees it
        self.assertTrue(self.gpu()['free'] or self.gpu()['holders'][0]['state_root'] == str(other))

    def test_the_same_process_retry_still_renews(self):
        a = self.claim(); b = self.claim()
        self.assertEqual((a['status'], b['status']), ('granted', 'granted'))
        self.assertEqual(len(self.gpu()['holders']), 1)

    def test_a_dead_previous_holder_is_taken_over(self):
        holder = self.child()
        self.assertEqual(self.claim(pid=holder.pid)['status'], 'granted')
        self.kill(holder)
        again = self.claim(pid=os.getpid())                                       # reconcile frees the dead row; this caller claims fresh
        self.assertEqual(again['status'], 'granted'); self.assertEqual(len(self.gpu()['holders']), 1)

    def test_an_unreadable_managed_file_fails_closed_for_labelled_nodes_only(self):
        (self.home / 'managed.json').write_text('{"resources": ["gpu",]}', encoding='utf-8')
        out = self.claim()
        self.assertEqual(out['status'], 'waiting'); self.assertEqual(out['held'], [])
        self.assertIn('lease store unreadable', out['reason']); self.assertIn('managed.json', out['reason']); self.assertIn('fix it or remove it', out['reason'])
        self.assertIsNone(self.claim(labels=()))                                  # no resources label: unaffected
        (self.home / 'managed.json').unlink()
        self.assertIsNone(self.claim())                                           # no store at all: exactly as before

    def test_a_token_file_write_failure_gives_the_claim_back(self):
        real = resource_lease.durable_write
        def only_tokens(path, data):
            if 'lease-claims' in str(path): raise OSError('disk full')
            return real(path, data)
        with mock.patch.object(resource_lease, 'durable_write', side_effect=only_tokens):
            out = self.claim()
        self.assertEqual(out['status'], 'waiting'); self.assertIn('disk full', out['reason'])
        view = self.gpu(); self.assertTrue(view['free']); self.assertEqual(view['waiters'], [])
        self.assertEqual(self.claim()['status'], 'granted')                       # nothing is stuck


SEAM_OWNED = ['a.txt', 'b.txt', 'c.txt', 'api.py']


def seam_contract(**extra):
    """The smallest contract that passes step 0, self-contained so the wheel can run this module (no v1 test fixture)."""
    value = {'schema_version': 2, 'title': 'Sample', 'size': 'S',
             'understanding': {'restated_goal': 'Do the sample and prove it.', 'target': {'repo': '.', 'ref': 'HEAD', 'paths': ['a.txt']},
                               'assumptions': [], 'confidence': 'high', 'unknowns': []},
             'preconditions': [{'id': 'P1', 'check': 'path_exists', 'args': {'path': 'a.txt'}, 'why': 'the file to work on is there'}],
             'output': ['The sample exists'], 'scope': {'owned': ['a.txt']}, 'non_goals': ['Nothing else'],
             'items': [{'id': 'I1', 'title': 'Do it', 'tier': 'must', 'milestone': 'M1'},
                       {'id': 'S1', 'title': 'Nice to have', 'tier': 'should'}, {'id': 'W1', 'title': 'Never', 'tier': 'wont'}],
             'milestones': [{'id': 'M1', 'title': 'Milestone M1', 'verifier': {'type': 'command', 'config': {'argv': OK}}, 'covers': ['O1']}],
             'budget': {'max_calls': 100, 'time': 120}, 'attention': {'questions': 1}, 'profile_version': None}
    return dict(value, **extra)


def seam_node(nid, write=(), depends=(), resources=(), integration=False):
    return {'id': nid, 'goal': 'Produce evidence for O1', 'input': [], 'output': ['Evidence for O1'],
            'acceptance': ['O1'], 'depends': [{'node': upstream, 'requires': 'verified'} for upstream in depends],
            'read': list(write), 'write': list(write), 'resources': list(resources), 'estimate_seconds': [1, 2],
            'execution_cap_seconds': 60, 'budget_calls': 1,
            'checks': [{'id': 'check-' + nid, 'spec': 'Check the declared O1 output of ' + nid}], 'integration': integration}


class EngineLeaseSeam(unittest.TestCase):
    """R2-C: a node whose `resources` carry a resource declared in the MACHINE lease store claims it for its attempt, across state roots.
    Self-contained: a real temp git project, ledger and Control from modules the wheel ships."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self._setup_project(Path(self.temp.name))
        self.machine = Path(self.temp.name) / 'machine'
        os.environ.update(ONECREW_LEASE_HOME=str(self.machine), LOCALAPPDATA=str(Path(self.temp.name) / 'local'),
                          APPDATA=str(Path(self.temp.name) / 'roaming'))
        self.plan_nodes = [seam_node('A', ['a.txt'], resources=['gate']), seam_node('I', depends=['A'], integration=True)]
        self.revise(self.plan_nodes)

    def _setup_project(self, base):
        from onecrew.ledger import Ledger
        from onecrew.snapshots import Snapshots
        from onecrew.control_core import Control, migrate
        from onecrew.v2 import plan as plans
        self.root = base / 'project'; self.root.mkdir()
        self.git('init', '-q'); self.git('config', 'user.name', 'T'); self.git('config', 'user.email', 't@localhost')
        (self.root / 'a.txt').write_text('one\n'); self.git('add', '.'); self.git('commit', '-q', '-m', 'base')
        self.ledger = Ledger(self.root, base / 'state')
        env = mock.patch.dict(os.environ); env.start(); self.addCleanup(env.stop)
        for name in ('ONECREW_ACTOR', 'ONECREW_V2_REQUIRE_PLAN', 'CLAUDECODE', 'CLAUDE_CODE_CHILD_SESSION'): os.environ.pop(name, None)
        for name in SEAM_OWNED[1:]: (self.root / name).write_text(name + '\n')
        raw = seam_contract(scope={'owned': list(SEAM_OWNED)}, authority={'edit': True, 'commands': True, 'edit_tests': True,
                                                                          'self_decide': ['Q1', 'Q2', 'Q3', 'Q4', 'Q5', 'Q9', 'Q12']})
        self.root_view = plans.propose(self.ledger, 'P1', raw, 'codex', workflow=True, capabilities=SEAM_CAPS)
        plans.approve(self.ledger, 'P1', 'owner', 'fixture 2.4-C approval')
        os.environ['ONECREW_ACTOR'] = 'codex'
        self.store = Snapshots(self.ledger.state_root); migrate(self.ledger); self.control = Control(self.ledger)

    def git(self, *args):
        return subprocess.run(['git', '-C', str(self.root), *args], check=True, capture_output=True).stdout.decode().strip()

    def revise(self, nodes):
        from onecrew.v2 import internal_plan
        return internal_plan.revise(self.ledger, 'P1', nodes, reason='Split work inside the approved scope', evidence=['a.txt:1'])

    def events(self):
        from onecrew.v2 import plan as plans
        with self.ledger.transaction() as conn:
            task = plans.derive(self.ledger, conn, 'P1')['task_id']
        return [(e['kind'], e['payload']) for e in self.ledger.events(task)]

    def started(self):
        return [p for k, p in self.events() if k == 'node.started']

    def attempts(self):
        with self.ledger.transaction() as conn: return conn.execute('SELECT COUNT(*) FROM attempts').fetchone()[0]

    def execute(self, ledger, control, task, item, attempt):
        control.launched(attempt['id'], attempt['generation'], {'fixture': True})
        artifact = self.store.blob(('artifact-' + item['id']).encode())
        receipt = self.store.blob(('executor-' + item['id']).encode())
        control.finish(attempt['id'], attempt['generation'], {'fixture': True, 'artifact': artifact})
        return {'artifact': artifact, 'receipt': receipt}

    def isolated(self, callback=None, capabilities=('start', 'isolate'), name='fixture-isolated-artifact'):
        from onecrew.v2 import executors
        case = self
        class Isolated(executors.Executor):
            declaration = executors.Declaration(name, 'managed', capabilities)
            control = case.control
            def start(self, *args): return (callback or case.execute)(*args)
            def isolate(self, attempt_id): return {'attempt': attempt_id, 'writes': 'scoped candidate only'}
        return Isolated()

    def second_root(self, nodes=None):
        other = type(self)(self._testMethodName)
        self.addCleanup(other.doCleanups)
        other.temp = tempfile.TemporaryDirectory(); other.addCleanup(other.temp.cleanup)
        other._setup_project(Path(other.temp.name))                                # another project + state root, the same machine lease folder
        other.revise(nodes or self.plan_nodes)
        return other

    def holding(self, executor_started, release):
        def hold(ledger, control, task, item, attempt):
            control.launched(attempt['id'], attempt['generation'], {'fixture': True}); executor_started.set()
            if not release.wait(20): raise AssertionError('release missing')
            out = {'artifact': self.store.blob(b'A out'), 'receipt': self.store.blob(b'A receipt')}
            control.finish(attempt['id'], attempt['generation'], out); return out
        return self.isolated(hold)

    def test_declared_resource_holds_a_second_state_root_until_the_first_finishes(self):
        Leases().declare(['gate'])
        other = self.second_root()
        self.assertNotEqual(str(self.ledger.state_root), str(other.ledger.state_root))
        started, release, result = threading.Event(), threading.Event(), {}
        thread = threading.Thread(target=lambda: result.update(engine.step(self.ledger, 'P1', self.holding(started, release), slots=2, _target='A')))
        thread.start()
        try:
            self.assertTrue(started.wait(10))
            view = Leases().status('gate')['resources'][0]
            self.assertEqual(len(view['holders']), 1)
            self.assertEqual(view['holders'][0]['state_root'], str(self.ledger.state_root))
            held = engine.step(other.ledger, 'P1', other.isolated(), slots=2, _target='A')
            self.assertEqual(held['state'], 'waiting')                                    # surfaced like a capacity wait, nothing launched
            reason = ' '.join(held['reasons'])
            self.assertIn('capacity_full: resource_lease', reason)
            self.assertIn(str(self.ledger.state_root), reason); self.assertIn('plan P1', reason); self.assertIn('since', reason); self.assertIn('until', reason)
            self.assertEqual(other.started(), []); self.assertEqual(other.attempts(), 0)
            again = engine.step(other.ledger, 'P1', other.isolated(), slots=2, _target='A')   # the next step retries the same claim: still held
            self.assertEqual(again['state'], 'waiting')
            claims = list((Path(other.ledger.state_root) / 'lease-claims').glob('*.json'))
            self.assertEqual(len(claims), 1)                                              # one claim, retried, not one per step
            tokens = [json.loads(p.read_text(encoding='utf-8'))['token']
                      for p in claims + list((Path(self.ledger.state_root) / 'lease-claims').glob('*.json'))]
            self.assertEqual(len(tokens), 2)
        finally:
            release.set(); thread.join(20)
        self.assertEqual(result['state'], 'produced')
        handed = Leases().status('gate')['resources'][0]['holders']                          # released when the attempt finished: FIFO hands it on
        self.assertEqual([h['state_root'] for h in handed], [str(other.ledger.state_root)])
        self.assertFalse((Path(self.ledger.state_root) / 'lease-claims').exists() and list((Path(self.ledger.state_root) / 'lease-claims').glob('*.json')))
        launched = engine.step(other.ledger, 'P1', other.isolated(), slots=2, _target='A')   # the second root now launches
        self.assertEqual(launched['state'], 'produced')
        self.assertEqual([p['node'] for p in other.started()], ['A'])
        self.assertEqual(Leases().status('gate')['resources'][0]['holders'], [])
        # the secret never reaches a view, an event of either ledger or the lease log
        everything = json.dumps(Leases().status()) + json.dumps(Leases().events()) + json.dumps(self.events()) + json.dumps(other.events()) \
            + json.dumps(engine.state(other.ledger, 'P1'), default=str) + json.dumps(held)
        for token in tokens: self.assertNotIn(token, everything)

    def test_an_undeclared_label_stays_inside_one_plan(self):
        Leases().declare(['emulator'])                                            # 'gate' is not declared: today's behaviour, in-plan only
        other = self.second_root()
        started, release, result = threading.Event(), threading.Event(), {}
        thread = threading.Thread(target=lambda: result.update(engine.step(self.ledger, 'P1', self.holding(started, release), slots=2, _target='A')))
        thread.start()
        try:
            self.assertTrue(started.wait(10))
            self.assertEqual(Leases().status()['resources'], [])                  # nothing was claimed for it
            free = engine.step(other.ledger, 'P1', other.isolated(), slots=2, _target='A')
            self.assertEqual(free['state'], 'produced')                           # another state root is not held by a label nobody declared
        finally:
            release.set(); thread.join(20)
        self.assertEqual(result['state'], 'produced')
        self.assertFalse((Path(self.ledger.state_root) / 'lease-claims').exists())
        self.assertFalse((Path(other.ledger.state_root) / 'lease-claims').exists())

    def test_no_declared_resource_changes_nothing(self):
        self.assertEqual(engine.step(self.ledger, 'P1', self.isolated(), slots=2, _target='A')['state'], 'produced')
        self.assertFalse(self.machine.exists() and any(self.machine.iterdir()))

    def test_a_failing_executor_still_releases_the_lease(self):
        Leases().declare(['gate'])
        def boom(ledger, control, task, item, attempt): raise RuntimeError('worker failed')
        out = engine.step(self.ledger, 'P1', self.isolated(boom), slots=2, _target='A')
        self.assertEqual(out['state'], 'held')
        self.assertEqual(Leases().status('gate')['resources'][0]['holders'], [])

    def test_unsettled_attempt_after_launch_keeps_the_lease_until_the_worker_is_dead(self):
        Leases().declare(['gate'])
        other = self.second_root()
        child = subprocess.Popen(SLEEP); self.addCleanup(lambda: child.poll() is None and (child.kill(), child.wait(10)))
        def lose_contact(ledger, control, task, item, attempt):
            control.launched(attempt['id'], attempt['generation'], {'pid': child.pid})
            raise RuntimeError('lab: executor lost contact after launch')
        first = engine.step(self.ledger, 'P1', self.isolated(lose_contact), slots=2, _target='A')
        self.assertEqual(first['state'], 'held')
        self.assertIsNone(child.poll())
        view = Leases().status('gate')['resources'][0]
        self.assertFalse(view['free'])                                                       # the worker may still run: the lease stays
        self.assertEqual((view['holders'][0]['pid'], view['holders'][0]['process']), (child.pid, 'unknown'))   # liveness moved to the pid-only worker: kept, never 'confirmed alive'
        waiting = engine.step(other.ledger, 'P1', other.isolated(), slots=2, _target='A')
        self.assertEqual(waiting['state'], 'waiting')
        self.assertIn(str(self.ledger.state_root), ' '.join(waiting['reasons']))             # names the holder
        self.assertEqual(other.attempts(), 0)
        child.kill(); child.wait(10)                                                         # the worker's death is confirmed
        launched = engine.step(other.ledger, 'P1', other.isolated(), slots=2, _target='A')   # the claim's own reconcile frees it
        self.assertEqual(launched['state'], 'produced')
        self.assertTrue(any(e['event'] == 'released_after_death' for e in Leases().events('gate')))

    def test_managed_paused_with_a_live_worker_keeps_the_lease_and_a_dead_one_releases(self):
        Leases().declare(['gate'])
        child = subprocess.Popen(SLEEP); self.addCleanup(lambda: child.poll() is None and (child.kill(), child.wait(10)))
        case = self
        def paused_executor(worker_pid):
            def run(ledger, control, task, item, attempt):
                control.launched(attempt['id'], attempt['generation'], {'pid': worker_pid})
                out = {'artifact': case.store.blob(b'art'), 'receipt': case.store.blob(b'rec')}
                control.finish(attempt['id'], attempt['generation'], {'fixture': True, 'artifact': out['artifact']}); return out
            executor = self.isolated(run)
            executor.state = lambda attempt_id: {'state': 'paused', 'text': 'lab: paused by the owner'}
            return executor
        other = self.second_root()
        first = engine.step(self.ledger, 'P1', paused_executor(child.pid), slots=2, _target='A')
        self.assertEqual((first['state'], first['executor_state']), ('held', 'paused'))
        view = Leases().status('gate')['resources'][0]
        self.assertFalse(view['free'])                                                       # worker may still run: not released
        self.assertEqual((view['holders'][0]['pid'], view['holders'][0]['process']), (child.pid, 'unknown'))   # pid-only worker: kept, never 'confirmed alive'
        self.assertEqual(engine.step(other.ledger, 'P1', other.isolated(), slots=2, _target='A')['state'], 'waiting')
        child.kill(); child.wait(10)
        self.assertEqual(engine.step(other.ledger, 'P1', other.isolated(), slots=2, _target='A')['state'], 'produced')   # death confirmed: freed
        self.assertTrue(Leases().status('gate')['resources'][0]['free'])                     # the second root settled and released

    def test_a_settled_attempt_releases_the_lease(self):
        Leases().declare(['gate'])
        self.assertEqual(engine.step(self.ledger, 'P1', self.isolated(), slots=2, _target='A')['state'], 'produced')
        self.assertTrue(Leases().status('gate')['resources'][0]['free'])

    def test_failure_before_launch_releases_the_lease_at_once(self):
        Leases().declare(['gate'])
        def never_launched(ledger, control, task, item, attempt): raise RuntimeError('lab: failed before any launch')
        self.assertEqual(engine.step(self.ledger, 'P1', self.isolated(never_launched), slots=2, _target='A')['state'], 'held')
        self.assertTrue(Leases().status('gate')['resources'][0]['free'])

    def test_engine_process_dies_after_launch_the_worker_keeps_the_lease(self):
        """Codex dev31 P2-1: the engine process dies abruptly (os._exit) after the executor recorded a launched worker: the finally never
        runs, yet a second state root waits while that worker lives and runs only after the worker is gone."""
        Leases().declare(['gate'])
        other = self.second_root()
        lab = Path(self.temp.name) / 'lab'; lab.mkdir()
        proc = subprocess.run([sys.executable, '-m', 'tests.test_dev31_resources', 'controller', str(self.root), str(self.ledger.state_root), str(lab)],
                              capture_output=True, timeout=90, env=dict(os.environ), cwd=str(Path(__file__).resolve().parents[1]))
        self.assertEqual(proc.returncode, 45, proc.stderr.decode('utf-8', 'replace'))
        worker = int((lab / 'worker.pid').read_text())
        self.addCleanup(lambda: subprocess.run(['taskkill', '/F', '/PID', str(worker)], capture_output=True))
        self.assertEqual(self.alive(worker), 'alive')
        self.assertEqual([h['process'] for h in Leases().status('gate')['resources'][0]['holders']], ['dead'])   # the engine is gone
        waiting = engine.step(other.ledger, 'P1', other.isolated(), slots=2, _target='A')
        self.assertEqual(waiting['state'], 'waiting')                                         # not produced: the worker still answers
        self.assertIn(str(self.ledger.state_root), ' '.join(waiting['reasons']))             # names the holder
        self.assertEqual(other.attempts(), 0)
        view = Leases().status('gate')['resources'][0]
        self.assertEqual((view['holders'][0]['pid'], view['holders'][0]['process']), (worker, 'unknown'))   # liveness moved to the pid-only worker: kept, never 'confirmed alive'
        subprocess.run(['taskkill', '/F', '/PID', str(worker)], capture_output=True, check=True)
        for _ in range(100):
            if self.alive(worker) == 'dead': break
            time.sleep(.1)
        self.assertEqual(engine.step(other.ledger, 'P1', other.isolated(), slots=2, _target='A')['state'], 'produced')   # death confirmed: freed
        self.assertTrue(any(e['event'] == 'released_after_death' for e in Leases().events('gate')))

    def test_dead_engine_with_no_launched_worker_is_freed(self):
        Leases().declare(['gate'])
        other = self.second_root()
        lab = Path(self.temp.name) / 'lab'; lab.mkdir()
        proc = subprocess.run([sys.executable, '-m', 'tests.test_dev31_resources', 'controller-no-launch', str(self.root), str(self.ledger.state_root), str(lab)],
                              capture_output=True, timeout=90, env=dict(os.environ), cwd=str(Path(__file__).resolve().parents[1]))
        self.assertEqual(proc.returncode, 46, proc.stderr.decode('utf-8', 'replace'))
        self.assertEqual(engine.step(other.ledger, 'P1', other.isolated(), slots=2, _target='A')['state'], 'produced')

    def test_a_lookup_that_fails_keeps_the_row_never_frees_on_doubt(self):
        Leases().declare(['gate'])
        other = self.second_root()
        lab = Path(self.temp.name) / 'lab'; lab.mkdir()
        proc = subprocess.run([sys.executable, '-m', 'tests.test_dev31_resources', 'controller-no-launch', str(self.root), str(self.ledger.state_root), str(lab)],
                              capture_output=True, timeout=90, env=dict(os.environ), cwd=str(Path(__file__).resolve().parents[1]))
        self.assertEqual(proc.returncode, 46)
        with mock.patch.object(Leases, '_attempt_worker', return_value='unknown'):
            self.assertEqual(engine.step(other.ledger, 'P1', other.isolated(), slots=2, _target='A')['state'], 'waiting')
        self.assertFalse(Leases().status('gate')['resources'][0]['free'])

    def blind_identity(self, pid):
        """process_core.identity fails for `pid` (as when OpenProcess/GetProcessTimes is refused), works for any other pid."""
        from onecrew import process_core
        original = process_core.identity
        def maybe(target):
            if target == pid: raise LedgerError('Process identity unavailable.')
            return original(target)
        return mock.patch.object(process_core, 'identity', side_effect=maybe)

    def test_pid_only_worker_whose_identity_cannot_be_read_keeps_the_lease_until_it_is_dead(self):
        """Codex dev31 round 6 P2: "cannot tell" keeps, only a confirmed death frees."""
        Leases().declare(['gate'])
        other = self.second_root()
        lab = Path(self.temp.name) / 'lab'; lab.mkdir()
        proc = subprocess.run([sys.executable, '-m', 'tests.test_dev31_resources', 'controller', str(self.root), str(self.ledger.state_root), str(lab)],
                              capture_output=True, timeout=90, env=dict(os.environ), cwd=str(Path(__file__).resolve().parents[1]))
        self.assertEqual(proc.returncode, 45, proc.stderr.decode('utf-8', 'replace'))
        worker = int((lab / 'worker.pid').read_text())
        self.addCleanup(lambda: subprocess.run(['taskkill', '/F', '/PID', str(worker)], capture_output=True))
        with self.blind_identity(worker):
            waiting = engine.step(other.ledger, 'P1', other.isolated(), slots=2, _target='A')
            self.assertEqual(waiting['state'], 'waiting')                                    # the worker lives: kept although unidentified
            self.assertEqual(other.attempts(), 0)
            view = Leases().status('gate')['resources'][0]
            self.assertFalse(view['free'])
            self.assertEqual(view['holders'][0]['pid'], worker)
            self.assertEqual(engine.step(other.ledger, 'P1', other.isolated(), slots=2, _target='A')['state'], 'waiting')   # and again
            subprocess.run(['taskkill', '/F', '/PID', str(worker)], capture_output=True, check=True)
            for _ in range(100):
                if self.alive(worker) == 'dead': break
                time.sleep(.1)
            self.assertEqual(engine.step(other.ledger, 'P1', other.isolated(), slots=2, _target='A')['state'], 'produced')   # exists() says dead
        self.assertTrue(any(e['event'] == 'released_after_death' for e in Leases().events('gate')))

    @staticmethod
    def finished_pid():
        """The pid of a process that has exited and whose handle nobody holds (a Popen kept alive keeps the dead process visible)."""
        return int(subprocess.run([sys.executable, '-c', 'import os;print(os.getpid())'], capture_output=True, check=True).stdout)

    def test_missing_ledger_keeps_the_row_and_the_page_does_not_promise_a_release(self):
        from onecrew.v2 import tracking_host_web
        leases = Leases(); leases.declare(['gate'])
        short = subprocess.Popen(SLEEP)
        try:
            leases.claim('gate', pid=short.pid, session='S', plan='P1', state_root=str(self.ledger.state_root),
                         attempt_ref={'state_root': str(Path(self.temp.name) / 'absent'), 'task_id': 'T', 'unit': 'task:A'})
        finally: short.kill(); short.wait(10)
        for _ in range(2): leases.reconcile()
        row = next(r for r in tracking_host_web.shared_resources(str(self.ledger.state_root))['resources'] if r['resource'] == 'gate')
        self.assertFalse(row['free'])
        holder = row['holders'][0]
        self.assertEqual(holder['state'], 'holder_dead_worker_unknown')
        self.assertNotIn('sẽ nhả', holder['state_label']); self.assertIn('vẫn giữ', holder['state_label'])
        self.assertNotIn('sẽ nhả', ' '.join(tracking_host_web.STATE_LABELS[k] for k in ('holder_dead_worker_unknown', 'holder_dead_worker_alive')))

    def test_exists_says_alive_for_this_process_and_dead_for_a_finished_child(self):
        from onecrew.process_core import exists
        self.assertEqual(exists(os.getpid()), 'alive')
        self.assertEqual(exists(self.finished_pid()), 'dead')

    def test_worker_identity_markers(self):
        from onecrew.resource_lease import worker_identity
        self.assertIsNone(worker_identity({}))                                                # nothing recorded: nothing to protect
        with self.blind_identity(os.getpid()):
            marker = worker_identity({'pid': os.getpid()})
        self.assertEqual((marker['pid'], marker.get('unidentified')), (os.getpid(), True))   # cannot tell: kept
        gone = self.finished_pid()
        with self.blind_identity(gone):
            self.assertIsNone(worker_identity({'pid': gone}))                            # confirmed dead: freed

    def launch_record(self, record):
        """A controller process records `record` as the launched worker of this ledger's attempt, then dies abruptly."""
        lab = Path(self.temp.name) / 'lab-record'; lab.mkdir()
        (lab / 'record.json').write_text(json.dumps(record), encoding='utf-8')
        proc = subprocess.run([sys.executable, '-m', 'tests.test_dev31_resources', 'controller', str(self.root), str(self.ledger.state_root), str(lab)],
                              capture_output=True, timeout=90, env=dict(os.environ), cwd=str(Path(__file__).resolve().parents[1]))
        self.assertEqual(proc.returncode, 45, proc.stderr.decode('utf-8', 'replace'))

    def test_exists_says_dead_for_an_exited_process_another_program_still_holds(self):
        """Codex dev31 round 7 P2: an exited process whose handle an observer keeps open keeps its pid; it has ended all the same."""
        from onecrew.process_core import exists
        held = subprocess.Popen([sys.executable, '-c', 'pass'])
        self.assertEqual(held.wait(10), 0)                                               # exited; the Popen still holds its handle
        self.assertEqual(exists(held.pid), 'dead')

    def test_unidentified_worker_that_exited_while_observed_frees_the_lease(self):
        """Codex dev31 round 7 P2: pid-only worker, identity unreadable, a program (this test) still holds its handle. The second ledger
        waits while the worker runs and runs once Windows reports the process ended (no handle released, no pid reused)."""
        Leases().declare(['gate'])
        other = self.second_root()
        worker = subprocess.Popen([sys.executable, '-c', 'import sys; sys.stdin.readline()'], stdin=subprocess.PIPE)
        self.addCleanup(lambda: worker.poll() is None and worker.kill())
        self.launch_record({'pid': worker.pid})
        with self.blind_identity(worker.pid):
            self.assertEqual(engine.step(other.ledger, 'P1', other.isolated(), slots=2, _target='A')['state'], 'waiting')
            worker.stdin.close(); self.assertEqual(worker.wait(10), 0)
            self.assertEqual(engine.step(other.ledger, 'P1', other.isolated(), slots=2, _target='A')['state'], 'produced')
        self.assertTrue(any(e['event'] == 'released_after_death' for e in Leases().events('gate')))

    def other_host_keeps(self, record):
        """Codex dev31 round 7 P2 + P3: a worker the ledger records on another machine is not looked up here (its pid being absent here proves
        nothing); the lease is kept and the page says "cannot tell", never "still running" nor "will release"."""
        from onecrew.process_core import exists
        from onecrew.v2 import tracking_host_web
        self.assertEqual(exists(record['pid']), 'dead')                                  # absent on this machine
        Leases().declare(['gate'])
        other = self.second_root()
        self.launch_record(record)
        holder = tracking_host_web.shared_resources(str(self.ledger.state_root))['resources'][0]['holders'][0]
        self.assertEqual(holder['state'], 'holder_dead_worker_unknown')
        self.assertNotIn('sẽ nhả', holder['state_label']); self.assertNotIn('còn chạy', holder['state_label'])
        for _ in range(2):
            self.assertEqual(engine.step(other.ledger, 'P1', other.isolated(), slots=2, _target='A')['state'], 'waiting')
        self.assertFalse(Leases().status('gate')['resources'][0]['free'])
        self.assertEqual(other.attempts(), 0)

    def a_attempt(self):
        with self.ledger.transaction() as conn:
            row = conn.execute('SELECT id, generation, status, identity FROM attempts').fetchone()
        return dict(row)

    def settle_a(self):
        """What a confirmed reconciliation does: the ledger records A's attempt as ended."""
        row = self.a_attempt()
        self.control.finish(row['id'], row['generation'], {'reason': 'supervisor_interrupted', 'tree_stopped': True})

    def b_waits_for_a(self, other, label):
        from onecrew.v2 import tracking_host_web
        for _ in range(2):
            waiting = engine.step(other.ledger, 'P1', other.isolated(), slots=2, _target='A')
            self.assertEqual(waiting['state'], 'waiting')
            self.assertIn('resource_lease', ' '.join(waiting['reasons']))
            self.assertIn(str(self.ledger.state_root), ' '.join(waiting['reasons']))      # held by A's plan and ledger
        self.assertEqual((other.attempts(), other.started()), (0, []))                    # B has not started
        holder = tracking_host_web.shared_resources(str(self.ledger.state_root))['resources'][0]['holders'][0]
        self.assertEqual(holder['state'], label)
        self.assertNotIn('sẽ nhả', holder['state_label']); self.assertIn('vẫn giữ', holder['state_label'])

    def test_launch_without_a_pid_then_the_controller_dies_keeps_the_lease_until_the_attempt_settles(self):
        """Codex review of 48a938b P2 (controller stopped abruptly after the launch): launched, no pid recorded, so nothing proves A stopped."""
        Leases().declare(['gate'])
        other = self.second_root()
        self.launch_record({'worker': {'session': 'lab-adapter-01'}})
        self.assertEqual(self.a_attempt()['status'], 'running')
        self.b_waits_for_a(other, 'holder_dead_worker_unknown')
        self.settle_a()
        self.assertEqual(engine.step(other.ledger, 'P1', other.isolated(), slots=2, _target='A')['state'], 'produced')

    def test_launch_without_a_pid_then_contact_is_lost_keeps_the_lease_until_the_attempt_settles(self):
        """Codex review of 48a938b P2 (the adapter loses contact after the launch, the controller lives on): the engine holds the node and
        the lease is bound to the attempt, not to the controller or a worker it cannot follow."""
        for record in ({'worker': {'session': 'lab-adapter-01'}}, {}):
            with self.subTest(record=record):
                case = type(self)(self._testMethodName); case.setUp(); self.addCleanup(case.doCleanups)
                Leases().declare(['gate'])
                other = case.second_root()
                def lost(ledger, control, task, item, attempt):
                    control.launched(attempt['id'], attempt['generation'], record)
                    raise RuntimeError('lab adapter lost contact after launch')
                self.assertEqual(engine.step(case.ledger, 'P1', case.isolated(lost), slots=2, _target='A')['state'], 'held')
                self.assertEqual(case.a_attempt()['status'], 'unknown')
                case.b_waits_for_a(other, 'attempt_unsettled')
                self.assertTrue(any(e['event'] == 'bound_to_attempt' for e in Leases().events('gate')))
                case.settle_a()
                from onecrew.v2 import tracking_host_web
                holder = tracking_host_web.shared_resources(str(case.ledger.state_root))['resources'][0]['holders'][0]
                self.assertEqual(holder['state'], 'attempt_settled_unreleased')            # review of 1665f2f F5: the ledger, not a death
                self.assertIn('sẽ nhả', holder['state_label']); self.assertNotIn('đã chết', holder['state_label'])
                self.assertEqual(engine.step(other.ledger, 'P1', other.isolated(), slots=2, _target='A')['state'], 'produced')
                self.assertTrue(any(e['event'] == 'released_after_death' for e in Leases().events('gate')))

    def fresh(self):
        case = type(self)(self._testMethodName); case.setUp(); self.addCleanup(case.doCleanups)
        Leases().declare(['gate'])
        return case, case.second_root()

    def test_interrupt_after_launch_keeps_the_lease(self):
        """Independent review of 1665f2f F1: Ctrl+C / SystemExit after the launch skipped `except Exception`; the finally released."""
        for exc in (KeyboardInterrupt(), SystemExit(3)):
            with self.subTest(exc=type(exc).__name__):
                case, other = self.fresh()
                def stop(ledger, control, task, item, attempt):
                    control.launched(attempt['id'], attempt['generation'], {'worker': {'session': 'lab-adapter-01'}})
                    raise exc
                with self.assertRaises(type(exc)):
                    engine.step(case.ledger, 'P1', case.isolated(stop), slots=2, _target='A')
                self.assertEqual(case.a_attempt()['status'], 'running')
                case.b_waits_for_a(other, 'attempt_unsettled')
                case.settle_a()
                self.assertEqual(engine.step(other.ledger, 'P1', other.isolated(), slots=2, _target='A')['state'], 'produced')
        case, other = self.fresh()                                                     # a live worker with a pid: kept for it
        worker = subprocess.Popen(SLEEP); self.addCleanup(lambda: worker.poll() is None and worker.kill())
        def stop(ledger, control, task, item, attempt):
            control.launched(attempt['id'], attempt['generation'], {'pid': worker.pid})
            raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            engine.step(case.ledger, 'P1', case.isolated(stop), slots=2, _target='A')
        self.assertEqual(engine.step(other.ledger, 'P1', other.isolated(), slots=2, _target='A')['state'], 'waiting')
        worker.kill(); worker.wait(10)
        self.assertEqual(engine.step(other.ledger, 'P1', other.isolated(), slots=2, _target='A')['state'], 'produced')

    def test_pid_zero_or_negative_is_no_pid_and_keeps_the_lease(self):
        """Independent review of 1665f2f F3: exists(0) answers 'dead' (invalid pid), which freed the lease."""
        for record in ({'worker': {'pid': 0}}, {'pid': -1}, {'pid': True}):
            with self.subTest(record=record):
                case, other = self.fresh()
                def lost(ledger, control, task, item, attempt):
                    control.launched(attempt['id'], attempt['generation'], record)
                    raise RuntimeError('lab adapter lost contact after launch')
                self.assertEqual(engine.step(case.ledger, 'P1', case.isolated(lost), slots=2, _target='A')['state'], 'held')
                case.b_waits_for_a(other, 'attempt_unsettled')
                case.settle_a()
                self.assertEqual(engine.step(other.ledger, 'P1', other.isolated(), slots=2, _target='A')['state'], 'produced')
        case, other = self.fresh()
        case.launch_record({'worker': {'pid': 0}})                                     # and when the controller dies
        case.b_waits_for_a(other, 'holder_dead_worker_unknown')
        case.settle_a()
        self.assertEqual(engine.step(other.ledger, 'P1', other.isolated(), slots=2, _target='A')['state'], 'produced')

    def blind_finally(self):
        """The step's finally cannot read the ledger (as when it is locked past the busy timeout): its rows are bound to the attempt."""
        import sqlite3
        original = engine._leases_after
        class Blind:
            def attempt(self, _): raise sqlite3.OperationalError('database is locked')
        return mock.patch.object(engine, '_leases_after', lambda ledger, control, attempt_id, held: original(ledger, Blind(), attempt_id, held))

    def test_unreadable_ledger_at_the_step_end_is_re_decided_from_the_ledger(self):
        """Independent review of 6a48d45 N1: an unreadable ledger at the finally bound the row for good, even for an attempt that never
        launched or whose worker had a pid. The reconcile re-applies the finally's rules once the ledger can be read."""
        case, other = self.fresh()                                                     # never launched: freed (rule 1)
        def before(ledger, control, task, item, attempt): raise RuntimeError('lost before launch')
        with case.blind_finally():
            self.assertEqual(engine.step(case.ledger, 'P1', case.isolated(before), slots=2, _target='A')['state'], 'held')
        self.assertTrue(any(e['event'] == 'bound_to_attempt' for e in Leases().events('gate')))
        self.assertEqual(engine.step(other.ledger, 'P1', other.isolated(), slots=2, _target='A')['state'], 'produced')
        case, other = self.fresh()                                                     # launched, no pid: kept until settled
        def nopid(ledger, control, task, item, attempt):
            control.launched(attempt['id'], attempt['generation'], {'worker': {'session': 'lab-adapter-01'}}); raise RuntimeError('lost')
        with case.blind_finally():
            engine.step(case.ledger, 'P1', case.isolated(nopid), slots=2, _target='A')
        case.b_waits_for_a(other, 'attempt_unsettled')
        case.settle_a()
        self.assertEqual(engine.step(other.ledger, 'P1', other.isolated(), slots=2, _target='A')['state'], 'produced')
        case, other = self.fresh()                                                     # launched with a live pid: follows that worker
        worker = subprocess.Popen(SLEEP); self.addCleanup(lambda: worker.poll() is None and worker.kill())
        def pid(ledger, control, task, item, attempt):
            control.launched(attempt['id'], attempt['generation'], {'pid': worker.pid}); raise RuntimeError('lost')
        with case.blind_finally():
            engine.step(case.ledger, 'P1', case.isolated(pid), slots=2, _target='A')
        for _ in range(2): self.assertEqual(engine.step(other.ledger, 'P1', other.isolated(), slots=2, _target='A')['state'], 'waiting')
        self.assertEqual(Leases().status('gate')['resources'][0]['holders'][0]['pid'], worker.pid)
        worker.kill(); worker.wait(10)
        self.assertEqual(engine.step(other.ledger, 'P1', other.isolated(), slots=2, _target='A')['state'], 'produced')

    def test_attempt_bound_row_with_an_unreadable_ledger_is_kept_and_worded(self):
        from onecrew.v2 import tracking_host_web
        leases = Leases(); leases.declare(['gate'])
        claim = leases.claim('gate', pid=os.getpid(), session='S', plan='P1', state_root=str(self.ledger.state_root),
                             attempt_ref={'state_root': str(Path(self.temp.name) / 'absent'), 'task_id': 'T', 'unit': 'task:A'})
        leases.bind_attempt('gate', claim['claim'], claim['token'], 'AT-gone')
        for _ in range(2): leases.reconcile()
        row = next(r for r in tracking_host_web.shared_resources(str(self.ledger.state_root))['resources'] if r['resource'] == 'gate')
        self.assertFalse(row['free'])
        self.assertEqual(row['holders'][0]['state'], 'attempt_unread')
        self.assertIn('vẫn giữ', row['holders'][0]['state_label']); self.assertNotIn('sẽ nhả', row['holders'][0]['state_label'])

    def test_out_of_range_pids_are_no_pid(self):
        """Independent review of 6a48d45 N2: 0xFFFFFFFF and 2**31 read as 'invalid pid' = dead and freed the lease."""
        for record in ({'pid': 4294967295}, {'worker': {'pid': 2 ** 31}}, {'pid': 2 ** 40}):
            with self.subTest(record=record):
                case, other = self.fresh()
                def lost(ledger, control, task, item, attempt):
                    control.launched(attempt['id'], attempt['generation'], record); raise RuntimeError('lost after launch')
                engine.step(case.ledger, 'P1', case.isolated(lost), slots=2, _target='A')
                case.b_waits_for_a(other, 'attempt_unsettled')
                case.settle_a()
                self.assertEqual(engine.step(other.ledger, 'P1', other.isolated(), slots=2, _target='A')['state'], 'produced')
        case, other = self.fresh()
        case.launch_record({'pid': 4294967295})                                        # and when the controller dies
        case.b_waits_for_a(other, 'holder_dead_worker_unknown')

    def test_busy_ledger_in_the_error_handler_keeps_the_lease(self):
        """Independent review of 1665f2f F2: the handler's first ledger read failed on a locked ledger and the finally released."""
        import sqlite3
        Leases().declare(['gate'])
        other = self.second_root()
        release, locked = threading.Event(), threading.Event()
        def locker(path):
            conn = sqlite3.connect(str(path), timeout=30, isolation_level=None)
            conn.execute('BEGIN EXCLUSIVE'); locked.set()
            release.wait(60); conn.execute('ROLLBACK'); conn.close()
        def lost(ledger, control, task, item, attempt):
            control.launched(attempt['id'], attempt['generation'], {'worker': {'session': 'lab-adapter-01'}})
            threading.Thread(target=locker, args=(ledger.path,), daemon=True).start(); locked.wait(10)
            raise RuntimeError('lab adapter lost contact after launch (ledger busy)')
        with self.assertRaises(Exception):
            engine.step(self.ledger, 'P1', self.isolated(lost), slots=2, _target='A')
        self.assertFalse(Leases().status('gate')['resources'][0]['free'])
        release.set(); time.sleep(.5)
        self.b_waits_for_a(other, 'attempt_unsettled')
        self.settle_a()
        self.assertEqual(engine.step(other.ledger, 'P1', other.isolated(), slots=2, _target='A')['state'], 'produced')

    def test_contact_lost_before_any_launch_frees_the_lease(self):
        """Codex review of 48a938b, control: nothing was launched, so B may run at once."""
        Leases().declare(['gate'])
        other = self.second_root()
        def lost(ledger, control, task, item, attempt): raise RuntimeError('lab adapter lost contact before launch')
        self.assertEqual(engine.step(self.ledger, 'P1', self.isolated(lost), slots=2, _target='A')['state'], 'held')
        self.assertIsNone(self.a_attempt()['identity'])
        self.assertEqual(engine.step(other.ledger, 'P1', other.isolated(), slots=2, _target='A')['state'], 'produced')

    def test_worker_on_another_host_without_a_creation_time_keeps_the_lease(self):
        import socket
        self.other_host_keeps({'pid': 2_000_000, 'host': socket.gethostname() + '-other'})

    def test_worker_on_another_host_with_a_full_identity_keeps_the_lease_and_is_not_called_running(self):
        import socket
        self.other_host_keeps({'pid': 2_000_000, 'host': socket.gethostname() + '-other', 'created': 12345})

    def alive(self, pid):
        from onecrew.process_core import identity, probe
        try: return probe(identity(pid))
        except Exception: return 'dead'

    def test_shared_state_root_two_projects_same_plan_card_shows_only_the_real_holder(self):
        """Codex dev31 P2-2: two git projects share ONE state root and both have plan P1; only B holds `gate`."""
        from onecrew.ledger import Ledger
        from tests import dev31_page_js as js
        from onecrew.v2 import tracking_host_web
        Leases().declare(['gate'])
        shared_state = self.ledger.state_root
        with mock.patch('onecrew.ledger.Ledger', side_effect=lambda project, state: Ledger(project, shared_state)):
            b = self.second_root()
        self.assertEqual(b.ledger.state_root, self.ledger.state_root)
        self.assertNotEqual(b.ledger.project_id, self.ledger.project_id)
        if not js.node(): self.skipTest('Node unavailable; not verified')
        seen = {}
        def show_b(ledger, control, task, item, attempt):
            data = tracking_host_web.shared_resources(str(ledger.state_root))
            for label, led in (('A', self.ledger), ('B', b.ledger)):
                call = 'hostPlanPanel(' + json.dumps({'project': led.project_path, 'project_id': led.project_id, 'plan': 'plan:P1'}) + ')'
                seen[label] = 'data-res-role="holder"' in js.run(call, 'last={shared_resources:' + json.dumps(data) + '};')
            return b.execute(ledger, control, task, item, attempt)
        self.assertEqual(engine.step(b.ledger, 'P1', b.isolated(show_b), slots=2, _target='A')['state'], 'produced')
        self.assertEqual(seen, {'A': False, 'B': True})


class IndependentReviewAbcd7(Base):
    """The release/keep cells an independent review of abcd7 (8afb653) found wrong: F1-F6, F9 and a rebind without a creation time."""

    def setUp(self):
        super().setUp()
        env = mock.patch.dict(os.environ, {'ONECREW_LEASE_HOME': str(self.home)}); env.start(); self.addCleanup(env.stop)
        Leases(self.home).declare(['gate'])
        self.sr = Path(self.tmp.name) / 'state'; self.sr.mkdir()
        self.ledger_root = Path(self.tmp.name) / 'ledger-root'

    def ref(self): return {'state_root': str(self.ledger_root), 'task_id': 'T1', 'unit': 'task:A'}

    def write_ledger(self, rows):
        import sqlite3
        self.ledger_root.mkdir(exist_ok=True)
        db = sqlite3.connect(self.ledger_root / 'ledger.sqlite3')
        try:
            db.execute('CREATE TABLE IF NOT EXISTS attempts (id TEXT, task_id TEXT, status TEXT, identity TEXT, operation TEXT, created_at TEXT)')
            for i, (status, ident) in enumerate(rows):
                db.execute('INSERT INTO attempts VALUES (?,?,?,?,?,?)', (f'A{i}', 'T1', status, None if ident is None else json.dumps(ident),
                                                                         json.dumps({'unit': 'task:A'}), f'2026-11-18T00:00:0{i}'))
            db.commit()
        finally: db.close()

    def node(self, pid, ref=None):
        return resource_lease.node_claim(self.sr, 'T1:A:g0', ['gate'], session='s', plan='P', ttl=600, pid=pid, attempt_ref=ref)

    def view(self): return Leases(self.home).status('gate')['resources'][0]

    def test_f1_second_engine_does_not_renew_a_row_rebound_to_a_worker_it_cannot_identify(self):
        import socket
        engine1, engine2, worker = self.child(), self.child(), self.child()
        first = self.node(engine1.pid)
        resource_lease.node_rebind(self.sr, first['held'], {'pid': worker.pid, 'host': socket.gethostname(), 'unidentified': True})
        self.kill(engine1)
        second = self.node(engine2.pid)
        self.assertEqual((second['status'], second['held']), ('waiting', []))
        resource_lease.node_release(self.sr, second['held'])                     # what the engine does when reserve fails: frees nothing
        self.assertFalse(self.view()['free'])

    def test_f2_second_engine_does_not_renew_a_dead_holder_kept_because_its_ledger_cannot_be_read(self):
        engine1, engine2 = self.child(), self.child()
        self.node(engine1.pid, self.ref()); self.kill(engine1)                   # ledger-root does not exist: cannot tell, kept
        self.assertEqual(self.view()['holders'][0]['state'], 'holder_dead_worker_unknown')
        self.assertEqual(self.node(engine2.pid, self.ref())['status'], 'waiting')

    def contained(self):
        """A named Job with a top worker and one more member, both running (as a Supervisor launch leaves them)."""
        import ctypes, uuid
        from onecrew import process_core
        job = process_core.Job('onecrew-test-' + uuid.uuid4().hex[:8]); self.addCleanup(job.close)
        members = []
        for _ in range(2):
            proc = subprocess.Popen(SLEEP, creationflags=0x4); self.procs.append(proc); job.assign(proc); members.append(proc)
            ctypes.WinDLL('ntdll').NtResumeProcess(ctypes.c_void_p(int(proc._handle)))
        return job, members

    def test_f3_a_contained_tree_with_a_live_member_keeps_the_lease_after_its_top_worker_died(self):
        from onecrew import process_core
        engine1 = self.child(); job, (top, member) = self.contained()
        self.write_ledger([('unknown', {'worker': process_core.identity(top.pid), 'supervisor': process_core.identity(engine1.pid),
                                        'job_contained': True, 'job_name': job.name, 'session': process_core.session_id()})])
        Leases(self.home).claim('gate', pid=engine1.pid, attempt_ref=self.ref()); self.kill(engine1); self.kill(top)
        Leases(self.home).reconcile()
        self.assertFalse(self.view()['free'])                                    # a member of the attempt's tree still runs
        self.kill(member)
        for _ in range(50):
            if job.counts().active == 0: break
            time.sleep(.1)
        Leases(self.home).reconcile()
        self.assertTrue(self.view()['free'])                                     # the Job shows no active member and the top worker is dead

    def test_f3_engine_finally_keeps_the_lease_for_a_contained_tree_whose_top_worker_died(self):
        from onecrew import process_core
        job, (top, member) = self.contained()
        token = {'worker': process_core.identity(top.pid), 'job_contained': True, 'job_name': job.name, 'session': process_core.session_id()}
        self.kill(top)
        self.assertIsNotNone(resource_lease.worker_identity(token))             # E1: the engine rebinds instead of releasing
        self.kill(member)
        for _ in range(50):
            if job.counts().active == 0: break
            time.sleep(.1)
        self.assertIsNone(resource_lease.worker_identity(token))

    def test_f4_a_lease_rebound_to_a_worker_is_freed_when_that_worker_dies_even_without_its_ledger(self):
        from onecrew import process_core
        engine1, worker = self.child(), self.child()
        granted = Leases(self.home).claim('gate', pid=engine1.pid, attempt_ref=self.ref())     # ledger-root missing
        Leases(self.home).rebind('gate', granted['claim'], granted['token'], identity=process_core.identity(worker.pid))
        self.kill(engine1); self.kill(worker)
        self.assertEqual(self.view()['holders'][0]['state'], 'dead_unreleased')
        Leases(self.home).reconcile()
        self.assertTrue(self.view()['free'])

    def test_f5_a_recorded_creation_time_without_a_host_is_kept_and_an_unrelated_live_pid_is_not_adopted(self):
        engine1, unrelated = self.child(), self.child()
        self.write_ledger([('running', {'worker': {'pid': unrelated.pid, 'created': 1}})])
        Leases(self.home).claim('gate', pid=engine1.pid, attempt_ref=self.ref()); self.kill(engine1)
        Leases(self.home).reconcile()
        self.assertTrue(self.view()['free'])                                     # the recorded worker (created 1) is not that process

    def test_f6_a_pid_only_worker_is_kept_but_never_called_running(self):
        from onecrew.v2 import tracking_host_web
        engine1, worker = self.child(), self.child()
        self.write_ledger([('running', {'pid': worker.pid})])
        Leases(self.home).claim('gate', pid=engine1.pid, attempt_ref=self.ref()); self.kill(engine1)
        holder = tracking_host_web.shared_resources()['resources'][0]['holders'][0]
        self.assertEqual(holder['state'], 'holder_dead_worker_unknown'); self.assertNotIn('còn chạy', holder['state_label'])
        Leases(self.home).reconcile()
        self.assertEqual((self.view()['free'], self.view()['holders'][0]['process']), (False, 'unknown'))
        self.kill(worker); Leases(self.home).reconcile()
        self.assertTrue(self.view()['free'])

    def test_f9_a_lock_left_by_a_dead_owner_without_an_identity_does_not_block_the_store(self):
        gone = self.child(); pid = gone.pid; self.kill(gone)
        (self.home / 'leases.lock').write_text(json.dumps({'pid': pid, 'identity': None, 'nonce': 'x'}), encoding='utf-8')
        began = time.monotonic()
        self.assertEqual(Leases(self.home).claim('gate', pid=os.getpid())['status'], 'granted')
        self.assertLess(time.monotonic() - began, 5)

    def test_rebind_given_pid_and_host_only_is_freed_once_that_process_exits(self):
        import socket
        worker = self.child()
        granted = Leases(self.home).claim('gate', pid=os.getpid())
        Leases(self.home).rebind('gate', granted['claim'], granted['token'], identity={'pid': worker.pid, 'host': socket.gethostname()})
        self.assertEqual(self.view()['holders'][0]['process'], 'unknown')        # pid only: never "confirmed alive"
        worker.kill(); worker.wait(10)                                           # exited; the Popen still holds its handle
        Leases(self.home).reconcile()
        self.assertTrue(self.view()['free'])


class PageSection(Base):
    """DEV31 on the tracking PAGE: the machine leases the CLI shows (`python -m onecrew.resource_lease status`) are in the page's JSON and drawn by the page script."""

    LONG = 3600 * 24 * 3650

    def setUp(self):
        super().setUp()
        from onecrew.v2 import tracking_host_web
        self.web = tracking_host_web
        patch = mock.patch.dict(os.environ, {'ONECREW_LEASE_HOME': str(self.home), 'LOCALAPPDATA': self.tmp.name, 'APPDATA': self.tmp.name,
                                             'USERPROFILE': self.tmp.name, 'HOME': self.tmp.name})
        patch.start()
        self.addCleanup(patch.stop)

    def real(self, domain=('gate', 'emulator')):
        """A store on the lease home the page reads, with the real clock (the page's own Leases() uses it)."""
        return Leases(self.home, domain=domain)

    def declared(self, *names):
        Leases(self.home).declare(list(names))

    def need_node(self):
        from tests import dev31_page_js
        if not dev31_page_js.node(): self.skipTest('Node unavailable; not verified')
        return dev31_page_js

    def js(self, call, data):
        return self.need_node().run(call, '\nlast={shared_resources:' + json.dumps(data) + '};')

    def test_holder_and_waiter_shown_on_the_page_json_and_script(self):
        self.declared('gate', 'emulator')
        a, b = self.child(), self.child()
        store = Leases(self.home)
        first = store.claim('gate', session='sess-A', plan='plan-A', state_root='D:/root-A', pid=a.pid, ttl=self.LONG)
        second = store.claim('gate', session='sess-B', plan='plan-B', state_root='D:/root-B', pid=b.pid, ttl=self.LONG)
        data = self.web.shared_resources()
        self.assertTrue(data['declared'])
        self.assertIsNone(data['error'])
        by = {r['resource']: r for r in data['resources']}
        self.assertEqual(sorted(by), ['emulator', 'gate'])
        self.assertTrue(by['emulator']['free'])                                              # a declared resource nobody holds is listed as free
        gate = by['gate']
        self.assertFalse(gate['free'])
        [holder] = gate['holders']
        [waiter] = gate['waiters']
        self.assertEqual((holder['plan'], holder['session'], holder['state_root'], holder['pid'], holder['state'], holder['mode']),
                         ('plan-A', 'sess-A', 'D:/root-A', a.pid, 'held', 'write'))
        self.assertTrue(holder['since'] and holder['until'])
        self.assertEqual((waiter['plan'], waiter['session'], waiter['position'], waiter['state_root']), ('plan-B', 'sess-B', 1, 'D:/root-B'))
        self.assertEqual((first['status'], second['status']), ('granted', 'waiting'))
        html = self.js('resSectionHtml()', data)
        for wanted in ('gate', 'đang được giữ', 'Giữ:', 'plan-A', 'sess-A', 'D:/root-A', 'đang giữ', 'Chờ, vị trí', '<b>1</b>', 'plan-B', 'sess-B', 'đến ', 'emulator', 'trống',
                       'Chỉ đọc'):
            self.assertIn(wanted, html)
        self.assertNotIn('<button', html)                                                     # no claim / release / renew control

    def test_lease_states_expired_with_a_live_holder_still_holds_and_is_said_so(self):
        self.declared('gate')
        a = self.child()
        past = Clock()
        past.now = dt.datetime(2020, 1, 1, tzinfo=dt.timezone.utc)
        Leases(self.home, clock=past).claim('gate', session='s', plan='p', pid=a.pid, ttl=60)
        [gate] = self.web.shared_resources()['resources']
        self.assertEqual((gate['free'], gate['holders'][0]['state']), (False, 'expired_holder_alive'))
        self.assertIn('vẫn giữ', gate['holders'][0]['state_label'])
        self.assertIn('vẫn giữ', self.js('resSectionHtml()', self.web.shared_resources()))
        self.kill(a)
        [gate] = self.web.shared_resources()['resources']
        self.assertEqual(gate['holders'][0]['state'], 'dead_unreleased')                     # shown as dead, but the page never frees it
        self.assertEqual(len(Leases(self.home).status('gate')['resources'][0]['holders']), 1)

    def test_page_shows_no_token_in_json_html_or_served_overview(self):
        self.declared('gate')
        a, b = self.child(), self.child()
        store = Leases(self.home)
        tokens = [store.claim('gate', session='s1', pid=a.pid, ttl=self.LONG)['token'], store.claim('gate', session='s2', pid=b.pid, ttl=self.LONG)['token']]
        data = self.web.shared_resources()
        blob = json.dumps(data)
        for token in tokens: self.assertNotIn(token, blob)
        self.assertNotIn('token', blob)                                                       # neither the secret nor its hash field
        html = self.js('resSectionHtml()', data)
        for token in tokens: self.assertNotIn(token, html)
        self.assertNotIn('token', html)
        from tests import dev31_page_js
        from onecrew.v2 import tracking
        state = Path(self.tmp.name) / 'state'
        fake = tracking._overview_shell(state, tracking._now(None), {'status': 'ok'})
        with mock.patch.object(tracking, 'overview', return_value=fake):
            with dev31_page_js.Served(state) as served:
                status, body = served.get('/api/overview')
        self.assertEqual(status, 200)
        for token in tokens: self.assertNotIn(token, body.decode('utf-8'))
        self.assertNotIn(b'token_sha', body)

    def test_no_lease_home_says_not_declared_and_creates_nothing(self):
        missing = Path(self.tmp.name) / 'no-such-home'
        with mock.patch.dict(os.environ, {'ONECREW_LEASE_HOME': str(missing)}):
            data = self.web.shared_resources()
            attached = self.web.attach({'projects': []})
        self.assertFalse(missing.exists())                                                    # Leases() makes its folder: it must not have been built
        self.assertEqual((data['declared'], data['resources'], data['error']), (False, [], None))
        self.assertIn('chưa khai báo', data['empty_note'])
        self.assertIn('chưa khai báo', attached['shared_resources']['empty_note'])
        self.assertIn('chưa khai báo tài nguyên', self.js('resSectionHtml()', data))
        empty = Path(self.tmp.name) / 'empty-home'
        empty.mkdir()                                                                         # a folder without managed.json: still nothing is created in it
        with mock.patch.dict(os.environ, {'ONECREW_LEASE_HOME': str(empty)}):
            self.assertEqual(self.web.shared_resources()['resources'], [])
        self.assertEqual(list(empty.iterdir()), [])

    def test_reading_the_page_data_changes_no_lease_file(self):
        self.declared('gate')
        a = self.child()
        Leases(self.home).claim('gate', session='s', plan='p', pid=a.pid, ttl=self.LONG)
        before = {p.name: p.read_bytes() for p in self.home.iterdir()}
        self.web.attach({'projects': []})
        self.web.attach({'projects': []})
        self.assertEqual({p.name: p.read_bytes() for p in self.home.iterdir()}, before)       # no lock file left, no event, no release, no reconcile write

    def test_hostile_names_are_escaped_by_the_page_script(self):
        self.declared('gate')
        a, b = self.child(), self.child()
        store = Leases(self.home)
        store.claim('gate', session='<img src=x onerror=alert(1)>', plan='<script>alert(7)</script>', state_root='D:/<b>r</b>', pid=a.pid, ttl=self.LONG)
        store.claim('gate', session='"><svg onload=alert(2)>', plan="</td><i>w</i>", pid=b.pid, ttl=self.LONG)
        html = self.js('resSectionHtml()', self.web.shared_resources())
        for raw in ('<img', '<script', '<b>r</b>', '<svg', '<i>w</i>', 'onload=alert(2)>'):
            self.assertNotIn(raw, html)
        for escaped in ('&lt;img src=x onerror=alert(1)&gt;', '&lt;script&gt;alert(7)&lt;/script&gt;', 'D:/&lt;b&gt;r&lt;/b&gt;', '&quot;&gt;&lt;svg onload=alert(2)&gt;'):
            self.assertIn(escaped, html)

    def test_an_unreadable_store_is_an_error_not_free(self):
        self.declared('gate')
        (self.home / 'leases.json').write_text('{not json', encoding='utf-8')
        data = self.web.shared_resources()
        self.assertTrue(data['error'])
        self.assertEqual(data['resources'], [])
        html = self.js('resSectionHtml()', data)
        self.assertIn('Không coi là trống', html)
        self.assertEqual((self.home / 'leases.json').read_text(encoding='utf-8'), '{not json')   # left as it was

    def test_plan_panel_lists_only_the_resources_that_plan_holds_or_waits_for(self):
        self.declared('gate', 'emulator')
        a, b = self.child(), self.child()
        store = Leases(self.home)
        store.claim('gate', session='s1', plan='plan-A', state_root='D:/root', pid=a.pid, ttl=self.LONG, project_id='pidA')
        store.claim('emulator', session='s2', plan='plan-B', state_root='D:/root', pid=b.pid, ttl=self.LONG, project_id='pidA')
        data = self.web.shared_resources('D:\\Root\\')                                      # the page's own state root (normalized by the script)
        mine = self.need_node().run('hostPlanPanel({project:"D:/x",project_id:"pidA",plan:"plan:plan-A"})', '\nlast={shared_resources:' + json.dumps(data) + '};')
        self.assertIn('gate', mine)
        self.assertNotIn('emulator', mine)
        self.assertEqual(self.need_node().run('hostPlanPanel({project:"D:/x",plan:"nobody"})', '\nlast={shared_resources:' + json.dumps(data) + '};'), '')

    def test_plan_card_shows_only_leases_of_its_own_state_root_not_a_same_named_plan_elsewhere(self):
        self.declared('gate', 'only-b', 'anon')
        a, b, c = self.child(), self.child(), self.child()
        store = Leases(self.home)
        store.claim('gate', session='sB', plan='P1', state_root='D:/stateB', pid=b.pid, ttl=self.LONG, project_id='pB')        # B/P1 holds
        store.claim('gate', session='sA', plan='P1', state_root='D:/stateA', pid=a.pid, ttl=self.LONG, project_id='pA')        # A/P1 waits
        store.claim('only-b', session='sB2', plan='P1', state_root='D:/stateB', pid=c.pid, ttl=self.LONG, project_id='pB')
        store.claim('anon', session='sX', plan='P1', pid=c.pid, ttl=self.LONG)                              # no state root: owner unknown
        call = 'hostPlanPanel({project:"projA",project_id:"pA",plan:"plan:P1"})'
        call_b = 'hostPlanPanel({project:"projB",project_id:"pB",plan:"plan:P1"})'
        card_a = self.need_node().run(call, '\nlast={shared_resources:' + json.dumps(self.web.shared_resources('D:/stateA')) + '};')
        self.assertIn('data-resource="gate"', card_a)
        self.assertIn('data-res-role="waiter"', card_a)
        self.assertNotIn('data-res-role="holder"', card_a)                                   # B's holder row is not A's
        self.assertNotIn('stateB', card_a)
        self.assertNotIn('only-b', card_a)
        self.assertNotIn('anon', card_a)                                                      # a row with no state root is never on a card
        card_b = self.need_node().run(call_b,'\nlast={shared_resources:' + json.dumps(self.web.shared_resources('D:/stateB')) + '};')
        self.assertIn('data-res-role="holder"', card_b)
        self.assertNotIn('data-res-role="waiter"', card_b)
        self.assertIn('only-b', card_b)
        self.assertNotIn('stateA', card_b)
        overview = self.js('resSectionHtml()', self.web.shared_resources('D:/stateA'))        # the machine-wide overview still shows everything
        for wanted in ('stateA', 'stateB', 'only-b', 'anon'): self.assertIn(wanted, overview)

    def test_row_without_a_project_is_only_in_the_overview_labelled_unknown(self):
        self.declared('gate')
        a = self.child()
        Leases(self.home).claim('gate', session='old', plan='P1', state_root='D:/stateA', pid=a.pid, ttl=self.LONG)   # no project: an old / CLI row
        data = self.web.shared_resources('D:/stateA')
        self.assertIsNone(data['resources'][0]['holders'][0]['project_id'])
        for project_id in ('pA', ''):
            card = self.need_node().run('hostPlanPanel({project:"projA",project_id:"' + project_id + '",plan:"plan:P1"})',
                                        '\nlast={shared_resources:' + json.dumps(data) + '};')
            self.assertNotIn('gate', card)
        self.assertIn('chưa xác định dự án', self.js('resSectionHtml()', data))

    def test_codex_probe_foreign_resource_is_not_shown_on_a_card_of_another_root(self):
        shared = {'resources': [{'resource': 'only-B', 'holders': [{'plan': 'P1', 'state_root': 'stateB'}], 'waiters': []}], 'page_state_root': 'stateA'}
        page = self.need_node().run('hostPlanPanel({project:"projA",plan:"plan:P1"})', '\nlast={shared_resources:' + json.dumps(shared) + '};')
        self.assertNotIn('only-B', page)
        shared.pop('page_state_root')                                                        # a page that does not know its root shows nothing either
        page = self.need_node().run('hostPlanPanel({project:"projA",plan:"plan:P1"})', '\nlast={shared_resources:' + json.dumps(shared) + '};')
        self.assertNotIn('only-B', page)

    def test_served_page_has_the_section_and_the_overview_json_carries_the_leases(self):
        self.declared('gate')
        a = self.child()
        Leases(self.home).claim('gate', session='s1', plan='plan-A', pid=a.pid, ttl=self.LONG)
        from tests import dev31_page_js
        from onecrew.v2 import tracking
        state = Path(self.tmp.name) / 'state'
        fake = tracking._overview_shell(state, tracking._now(None), {'status': 'ok'})
        with mock.patch.object(tracking, 'overview', return_value=fake):
            keep_vietnamese(state)
            with dev31_page_js.Served(state) as served:
                status, page = served.get('/')
                status2, body = served.get('/api/overview')
        self.assertEqual((status, status2), (200, 200))
        text = page.decode('utf-8')
        for wanted in ('id="resources"', 'Tài nguyên dùng chung', 'function resSectionHtml'): self.assertIn(wanted, text)
        data = json.loads(body)['shared_resources']
        self.assertTrue(data['read_only'])
        self.assertEqual([(r['resource'], r['free'], r['holders'][0]['plan']) for r in data['resources']], [('gate', False, 'plan-A')])


def _controller(project, state, lab, launch):
    """A separate engine process (test helper): runs engine.step with an executor that, after (optionally) launching a real worker
    child and recording it with control.launched, ends the whole process abruptly (os._exit) so no `finally` can run."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from onecrew.ledger import Ledger
    from onecrew.control_core import Control
    ledger = Ledger(project, state)
    case = EngineLeaseSeam()
    case.control = Control(ledger)
    def start(ledger, control, task, item, attempt):
        if not launch: os._exit(46)
        if (lab / 'record.json').is_file():                     # record a given launch (another host, a pid the test owns ...) as is
            control.launched(attempt['id'], attempt['generation'], json.loads((lab / 'record.json').read_text(encoding='utf-8')))
            os._exit(45)
        worker = subprocess.Popen(SLEEP, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        control.launched(attempt['id'], attempt['generation'], {'pid': worker.pid})
        (lab / 'worker.pid').write_text(str(worker.pid))
        os._exit(45)
    engine.step(ledger, 'P1', case.isolated(start), slots=2, _target='A')


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] in ('controller', 'controller-no-launch'):
        _controller(Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]), sys.argv[1] == 'controller')
    else:
        unittest.main()
