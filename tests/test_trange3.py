"""TRANGE3: the tracking page redesigned after the E3 mock-up (rounds, who-assigned-what table, earlier-revision failures, the Vietnamese result line).

Cases A01..A16 are new behaviour: on a tree without it they fail BY ASSERTION (a module that is not there is loaded through need(), which fails; a
key the answer lacks is a failure too; HTTP 404 on the new address is an assert). C01 and C02 are controls: green on the old tree and on the new one.

Set-up: a temporary git project and state root (nothing outside TEMP), the rows the session hook and the shared exchange door build, the owner's
approval written straight as the plan.approved row. Verdict runs are real but small (a command that prints, or exits 3). No hook is installed, no
provider or remote tool is called, no environment variable is removed.

Assumed keys of the new interface (lead's data interface): story() -> plan, short_name, group, sub, subtitle, since, turn{who,how_to_test},
waiting_since, steps[{key,label,state,note}], earlier_failures[{milestone,failures,revisions}], rounds[{key,kind,revision,number,title,open,failures,tags,
entries}], entry kinds approval|proposal|delegation|message|verdict, delegation{label,start,end,followups,replies,result,items[{kind}]},
verdict{milestone,runs,passes,failures,inconclusive,result,title}, who[{kind,from,to,label,start,end,followups,replies,status,result | passes,
failures,inconclusive}], hidden, hidden_text; replies counts every return of the sub-agent (the first answer included).

The browser cases (B01..B07) are in tests/test_trange3_browser.py and belong to part 2; a machine without a browser fails them, it does not skip them.
"""
import contextlib
import datetime as dt
import hashlib
import importlib
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import time
import unicodedata
import unittest
import uuid
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import onecrew.ledger as ledger_module
from onecrew.ledger import Ledger
from onecrew.snapshots import Snapshots
from onecrew.v2 import active_plan, exchange, hook_cli, plan as plans, session_observe, tracking, tracking_web, verdict
from onecrew.v2.verifiers import command
from tests.ngonngu_vi import keep_vietnamese
from tests.v2_fixture import AUTHOR, BAD, DECISION, OK, milestone, plan_json, sourced

LEAD = {'role': 'lead'}
ROLE = {'name': 'front-end', 'description': 'Sửa tệp', 'tools': ['Read', 'Edit'], 'model': 'claude-sonnet-5-5', 'prompt': 'Bạn sửa tệp.'}
ROUNDS_MODULE, LINE_MODULE = 'onecrew.v2.tracking_rounds', 'onecrew.v2.result_line'
# C01: sha256 of the RAW bytes of the HTTP bodies a real server sends for the old answers (overview, task head, task) of the sample ledger, built in a
# fixed folder under TEMP with a stopped clock and counted ids, measured on the 2.5.0.dev42 tree (commit e955b39) with this interpreter on this machine
# changed at THONGNHAT de0f307a (need approve carries the key 'held'); the hash is the one of the py312 of the checker
OLD_ANSWERS = '68c40e733ab1b38314610699876f9d602e3a48638cc9bae9bc2be006d9fb1e19'
C01_FOLDER = 'onecrew-trange3-c01'
C01_INSTANT = (2026, 12, 1, 8, 0, 0)


class _Ticks:
    """The `time` module for the command verifier with a monotonic clock that moves a millionth of a second per reading: the seconds a receipt
    records (rounded to a hundredth) are the same on every run, and no limit or wait can run out. Every other name is the real module's."""
    def __init__(self):
        self.reading = 0.0

    def monotonic(self):
        self.reading += 1e-6
        return self.reading

    def __getattr__(self, name):
        return getattr(time, name)


class _Stopped(dt.datetime):
    """A datetime whose now() is always one instant: C01 measures the old answers with the clock stopped."""
    @classmethod
    def now(cls, tz=None):
        stopped = cls(*C01_INSTANT, tzinfo=dt.timezone.utc)
        return stopped.astimezone(tz) if tz else stopped.replace(tzinfo=None)

    @classmethod
    def utcnow(cls):
        return cls(*C01_INSTANT)


def when(value):
    """An ISO time (a trailing Z allowed) as an aware datetime."""
    text = str(value)
    if text.endswith('Z'): text = text[:-1] + '+00:00'
    found = dt.datetime.fromisoformat(text)
    return found if found.tzinfo else found.replace(tzinfo=dt.timezone.utc)


class TestTrange3(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.root = self.base / 'project'
        self.root.mkdir()
        for args in (('init', '-q'), ('config', 'user.name', 'T'), ('config', 'user.email', 't@localhost')):
            self.git(*args)
        (self.root / 'a.txt').write_text('one\n')
        self.git('add', '.')
        self.git('commit', '-q', '-m', 'base')
        self.ledger = Ledger(self.root, self.base / 'state')
        keep_vietnamese(self.ledger.state_root)
        self.serial = 0
        self.clock = None
        # the registry of the machine's hook projects sits under the profile folder: point it at an empty folder so /api/overview does not list it
        patcher = patch.dict(os.environ, {'LOCALAPPDATA': str(self.base / 'local'), 'APPDATA': str(self.base / 'roaming')})
        patcher.start()
        self.addCleanup(patcher.stop)

    # ---- the ledger ------------------------------------------------------------------------------------------------------------
    def git(self, *args):
        subprocess.run(['git', '-C', str(self.root), *args], check=True, capture_output=True)

    def need(self, name=ROUNDS_MODULE):
        try:
            return importlib.import_module(name)
        except ImportError as error:
            self.fail(f'{name} is missing: {error}')

    def story(self, name='P1', **kw):
        module = self.need()
        if not hasattr(module, 'story'): self.fail('tracking_rounds.story is missing')
        found = module.story(self.ledger.state_root, name, **kw)
        if found is None: self.fail(f'story({name}) answered None for a plan that is in the ledger')
        return found

    def get(self, value, key, where='the answer'):
        if not isinstance(value, dict) or key not in value:
            self.fail(f'{where} has no key {key!r}: {sorted(value) if isinstance(value, dict) else value!r}')
        return value[key]

    def raw(self, milestones=None, roles=None, edit=True, **extra):
        value = sourced(plan_json(milestones or [milestone('M1', OK, max_repairs=3)], **extra), decisions=[DECISION])
        value['authority'] = {'edit': edit}
        if roles is not None: value['assignment'] = {'guide': '# Việc\n', 'roles': roles}
        return value

    def propose(self, name='P1', raw=None):
        with contextlib.redirect_stderr(io.StringIO()):        # several plans on one project: the active-plan export warns, by design
            plans.propose(self.ledger, name, raw or self.raw(), AUTHOR)

    def amend(self, name='P1', raw=None, reason='sửa lại'):
        with contextlib.redirect_stderr(io.StringIO()):
            plans.amend(self.ledger, name, raw, reason, AUTHOR)

    def put(self, name, *rows):
        with self.ledger.transaction(write=True) as conn:
            task = plans.derive(self.ledger, conn, name)['task_id']
            for kind, payload in rows: plans.emit(self.ledger, conn, task, kind, payload)

    def owner_ok(self, name='P1', revision=1):
        """The row the owner's approval writes (straight into the temporary ledger)."""
        with self.ledger.transaction() as conn:
            sha = plans.derive(self.ledger, conn, name)['revisions'][revision]['sha']
        self.put(name, ('plan.approved', {'plan': name, 'revision': revision, 'sha': sha, 'by': 'owner', 'reference': 'fixture: approved in the owner terminal',
                                          'ticked': [], 'chosen': None, 'base_artifact': None}))

    def go(self, name='P1', mid='M1', times=1):
        with contextlib.redirect_stderr(io.StringIO()):
            for _ in range(times): verdict.run(self.ledger, name, mid)

    def inconclusive(self, name='P1', mid='M1', revision=1, argv=OK):
        """What verdict.run records when the command passes its max_minutes: a receipt with timed_out and no exit code, judged inconclusive."""
        with self.ledger.transaction() as conn:
            state = plans.derive(self.ledger, conn, name)
        tree = command.artifact_sha(self.root)
        body = {'kind': 'command-receipt', 'plan': name, 'revision': revision, 'milestone': mid, 'argv': argv, 'exit_code': None, 'timed_out': True,
                'error': None, 'artifact_sha': tree, 'artifact_sha_after': tree, 'plan_sha': state['revisions'][revision]['sha']}
        blob = Snapshots(self.ledger.state_root).blob(json.dumps(body, sort_keys=True).encode())
        self.put(name, ('verdict.receipt_issued', {'plan': name, 'revision': revision, 'milestone': mid, 'receipt': blob}))
        verdict.record(self.ledger, name, mid, 'inconclusive', 'command', blob, tree)

    def event_time(self, kind, name='P1', last=True):
        with self.ledger.transaction() as conn:
            task = plans.derive(self.ledger, conn, name)['task_id']
        times = [e['created_at'] for e in self.ledger.events(task) if e['kind'] == kind]
        self.assertTrue(times, f'no {kind} row in the ledger')
        return when(times[-1] if last else times[0])

    def near(self, found, expected, what, seconds=2.0):
        self.assertIsNotNone(found, f'{what} is None')
        self.assertLess(abs((when(found) - expected).total_seconds()), seconds, f'{what}: {found} is not {expected.isoformat()}')

    def freeze(self):
        """From here on the ledger's clock is ours: rows get the time we set (tick), as the exchange rows' observed_at."""
        self.clock = dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=5)
        for target in (ledger_module, plans):
            patcher = patch.object(target, 'utcnow', lambda: self.clock.isoformat())
            patcher.start()
            self.addCleanup(patcher.stop)

    def tick(self, seconds):
        self.clock += dt.timedelta(seconds=seconds)

    # ---- the exchange rows (the shapes the session hook builds) ---------------------------------------------------------------------
    def exchanged(self, direction, sender, receiver, text, keys, label=None, tool=None):
        self.serial += 1
        fields = {'session': 'S1', 'direction': direction, 'from': sender, 'to': receiver, 'keys': keys, 'text': text, 'label': label,
                  'host': {'hook': 'PreToolUse', 'tool': tool, 'tool_use_id': None, 'agent_id': None, 'agent_type': None}}
        if self.clock is not None: fields['observed_at'] = self.clock.isoformat()
        return 'hook.exchange', exchange.prepare(session_observe.WRITER, fields)

    def delegate(self, call, text, label=None, name='general-purpose', kind='Agent'):
        return self.exchanged('delegate', LEAD, {'role': 'subagent', 'name': label or name}, text, [f'claude:call:{call}'], label, kind)

    def returned(self, call, agent, text, label=None):
        return self.exchanged('return', {'role': 'subagent', 'id': agent}, LEAD, text, [f'claude:call:{call}', f'claude:agent:{agent}'], label, 'Agent')

    def followup(self, agent, text):
        return self.exchanged('send', LEAD, {'role': 'session', 'id': agent}, text, [f'claude:call:f{self.serial + 1}'], None, 'SendMessage')

    def replied(self, agent, text):
        return self.exchanged('return', {'role': 'subagent', 'id': agent}, LEAD, text, [f'claude:agent:{agent}'], None, None)

    def note_to(self, session, text):
        return self.exchanged('send', LEAD, {'role': 'session', 'id': session}, text, [f'claude:call:n{self.serial + 1}'], None, 'SendMessage')

    # ---- reading a story --------------------------------------------------------------------------------------------------------
    def entries(self, story, kind=None):
        found = [e for r in self.get(story, 'rounds') for e in r['entries']]
        return [e for e in found if kind is None or e.get('kind') == kind]

    def round_of(self, story, revision, kind='approved'):
        found = [r for r in self.get(story, 'rounds') if r.get('revision') == revision and r.get('kind') == kind]
        self.assertEqual(len(found), 1, f'rounds of revision {revision} ({kind}): {[(r.get("kind"), r.get("revision")) for r in story["rounds"]]}')
        return found[0]

    def step(self, story, key):
        found = [s for s in self.get(story, 'steps') if s.get('key') == key]
        self.assertEqual(len(found), 1, f'step {key}: {story["steps"]}')
        return found[0]

    def shown_of(self, result):
        """(text, raw) of a result: the dict result_line.shown builds (a plain string is its text)."""
        if isinstance(result, dict): return result.get('text'), result.get('raw')
        return result, None

    def fixed_then_fix(self):
        """Revision 1 approved and run twice (two failures, the milestone stops); revision 2 (the command fixed) approved and passed."""
        self.propose('P1', self.raw([milestone('M1', BAD)]))
        self.owner_ok('P1', 1)
        self.go('P1', 'M1', 2)
        self.amend('P1', self.raw([milestone('M1', OK)]))
        self.owner_ok('P1', 2)
        self.go('P1', 'M1')

    # ---- A01..A05, A16: rounds and failures -------------------------------------------------------------------------------------
    def test_rounds_split_by_approved_revision(self):
        self.need()
        self.fixed_then_fix()
        story = self.story()
        rounds = self.get(story, 'rounds')
        self.assertEqual([(r['kind'], r['revision'], r['number'], r['title']) for r in rounds],
                         [('approved', 2, 2, 'Lần 2 · Bản 2'), ('approved', 1, 1, 'Lần 1 · Bản 1')], rounds)
        self.assertEqual([r['open'] for r in rounds], [True, False], 'only the newest round is open')
        newest, oldest = rounds
        self.assertEqual([e['kind'] for e in oldest['entries'] if e['kind'] == 'approval'], ['approval'])
        self.assertEqual([e['kind'] for e in newest['entries'] if e['kind'] == 'approval'], ['approval'])
        failed = [e for e in oldest['entries'] if e['kind'] == 'verdict']
        passed = [e for e in newest['entries'] if e['kind'] == 'verdict']
        self.assertEqual((sum(e['failures'] for e in failed), sum(e['passes'] for e in failed)), (2, 0), 'the two failures belong to the round of revision 1')
        self.assertEqual((sum(e['failures'] for e in passed), sum(e['passes'] for e in passed)), (0, 1), 'the pass belongs to the round of revision 2')
        for one in rounds:
            kinds = [e['kind'] for e in one['entries']]
            self.assertLess(kinds.index('approval'), kinds.index('verdict'), ('entries of a round run oldest first', kinds))

    def test_proposed_revision_is_its_own_round(self):
        self.need()
        self.propose('P1', self.raw([milestone('M1', OK, max_repairs=3)]))
        self.owner_ok('P1', 1)
        self.amend('P1', self.raw([milestone('M1', [sys.executable, '-c', 'print("two")'], max_repairs=3)]))
        rounds = self.get(self.story(), 'rounds')
        self.assertEqual([(r['kind'], r['revision'], r['title']) for r in rounds],
                         [('proposed', 2, 'Đề xuất bản 2'), ('approved', 1, 'Lần 1 · Bản 1')], rounds)
        self.assertTrue(rounds[0]['open'])
        self.assertFalse(rounds[1]['open'])
        self.assertIn('proposal', [e['kind'] for e in rounds[0]['entries']], 'the proposed revision is in its own round')
        self.assertNotIn('approval', [e['kind'] for e in rounds[0]['entries']], 'nothing was approved in it')
        self.assertIn('approval', [e['kind'] for e in rounds[1]['entries']])

    def test_replaced_proposal_keeps_its_round(self):
        """Revision 1 proposed, revision 2 amended from it and then approved: revision 1 keeps a proposal round, tagged replaced."""
        self.need()
        self.propose('P1', self.raw([milestone('M1', OK, max_repairs=3)]))
        self.amend('P1', self.raw([milestone('M1', [sys.executable, '-c', 'print("two")'], max_repairs=3)]))
        self.owner_ok('P1', 2)
        rounds = self.get(self.story(), 'rounds')
        self.assertEqual([(r['key'], r['kind'], r['revision'], r['title']) for r in rounds],
                         [('rev-2', 'approved', 2, 'Lần 1 · Bản 2'), ('prop-1', 'proposed', 1, 'Đề xuất bản 1')], rounds)
        self.assertIn('bản 1 đã thay', rounds[1]['tags'])
        self.assertNotIn('bản 2 đã thay', rounds[0]['tags'])
        self.assertIn('proposal', [e['kind'] for e in rounds[1]['entries']])

    def test_failures_kept_after_new_revision(self):
        self.need()
        self.propose('P1', self.raw([milestone('M1', BAD, max_repairs=3)]))
        self.owner_ok('P1', 1)
        self.go('P1', 'M1', 2)
        self.amend('P1', self.raw([milestone('M1', OK, max_repairs=3)]))
        # revision 2 is only proposed: it has replaced nothing yet
        waiting = self.story()
        old = self.round_of(waiting, 1)
        self.assertEqual(old['failures'], 2)
        self.assertIn('trượt 2 lần', old['tags'])
        self.assertNotIn('bản 1 đã thay', old['tags'], 'a proposal the owner has not approved replaces nothing')
        self.assertEqual(self.get(waiting, 'earlier_failures'), [], 'earlier means: before the newest approved revision')
        self.owner_ok('P1', 2)
        self.go('P1', 'M1')
        story = self.story()
        old, new = self.round_of(story, 1), self.round_of(story, 2)
        self.assertEqual(old['failures'], 2, 'the replaced revision keeps its two failures')
        self.assertIn('trượt 2 lần', old['tags'])
        self.assertIn('bản 1 đã thay', old['tags'])
        self.assertEqual(new['failures'], 0)
        self.assertFalse([t for t in new['tags'] if 'trượt' in t or 'đã thay' in t], new['tags'])
        self.assertEqual(sum(e['failures'] for e in old['entries'] if e['kind'] == 'verdict'), 2, 'the runs are still listed in the old round')

    def test_inconclusive_is_not_a_failure(self):
        self.need()
        self.propose('P1', self.raw([milestone('M1', OK, max_repairs=3)]))
        self.owner_ok('P1', 1)
        self.inconclusive()
        self.inconclusive()
        self.amend('P1', self.raw([milestone('M1', [sys.executable, '-c', 'print("two")'], max_repairs=3)]))
        self.owner_ok('P1', 2)
        self.go('P1', 'M1')
        story = self.story()
        old = self.round_of(story, 1)
        self.assertEqual(old['failures'], 0, 'a run with no conclusion is not a failure')
        self.assertFalse([t for t in old['tags'] if 'trượt' in t], old['tags'])
        runs = [e for e in old['entries'] if e['kind'] == 'verdict']
        self.assertEqual((sum(e['inconclusive'] for e in runs), sum(e['failures'] for e in runs), sum(e['passes'] for e in runs)), (2, 0, 0), runs)
        self.assertEqual(self.get(story, 'earlier_failures'), [], 'no earlier failure when the earlier runs had no conclusion')
        verdict_step = self.step(story, 'verdict')
        self.assertEqual(verdict_step['state'], 'done')
        self.assertNotIn('trượt', verdict_step.get('note') or '')
        row, = [r for r in self.get(story, 'who') if r.get('kind') == 'verdict']
        self.assertEqual((row['passes'], row['failures'], row['inconclusive']), (1, 0, 2))

    def test_verdict_runs_grouped_per_milestone(self):
        self.need()
        self.propose('P1', self.raw([milestone('M1', OK, max_repairs=3), milestone('M2', BAD, max_repairs=3)]))
        self.owner_ok('P1', 1)
        self.go('P1', 'M1')
        self.go('P1', 'M2', 2)
        story = self.story()
        runs = self.entries(story, 'verdict')
        self.assertEqual(sorted((e['milestone'], e['runs']) for e in runs), [('M1', 1), ('M2', 2)], 'the two runs of M2 are one entry')
        self.assertEqual([e['milestone'] for e in runs], ['M1', 'M2'], 'entries of a round run oldest first')
        m2 = next(e for e in runs if e['milestone'] == 'M2')
        self.assertEqual((m2['passes'], m2['failures'], m2['inconclusive'], m2['result']), (0, 2, 0, 'fail'))
        self.assertEqual(m2['title'], 'Máy kiểm chạy 2 lần')
        m1 = next(e for e in runs if e['milestone'] == 'M1')
        self.assertEqual((m1['passes'], m1['failures'], m1['result']), (1, 0, 'pass'))
        # only runs that follow one another merge (design D3). A reviewer run cannot be built on a temporary ledger, so two command milestones stand
        # in for "MR, M1, MR": milestones run in order, so M1 cannot run again after M2; instead a message between two runs of M2 must split them:
        # M1, M2, (message), M2 is three check entries and a message, the second M2 is not folded into the first
        self.propose('P2', self.raw([milestone('M1', OK, max_repairs=3), milestone('M2', BAD, max_repairs=3)]))
        self.owner_ok('P2', 1)
        self.go('P2', 'M1')
        self.go('P2', 'M2')
        self.put('P2', self.note_to('S2', 'Sửa rồi thử lại'))
        self.go('P2', 'M2')
        shown = [(e['kind'], e.get('milestone'), e.get('runs')) for e in self.entries(self.story('P2'))]
        self.assertEqual([s for s in shown if s[0] != 'proposal' and s[0] != 'approval'],
                         [('verdict', 'M1', 1), ('verdict', 'M2', 1), ('message', None, None), ('verdict', 'M2', 1)], shown)

    def test_earlier_revision_failures_by_milestone(self):
        self.need()
        self.propose('P1', self.raw([milestone('M1', OK, max_repairs=3), milestone('M2', BAD, max_repairs=3)]))
        self.owner_ok('P1', 1)
        self.go('P1', 'M1')
        self.go('P1', 'M2', 2)
        self.amend('P1', self.raw([milestone('M1', OK, max_repairs=3), milestone('M2', OK, max_repairs=3)]))
        self.assertEqual(self.get(self.story(), 'earlier_failures'), [], 'revision 2 is only proposed: revision 1 is still the one in force')
        self.owner_ok('P1', 2)
        story = self.story()
        found = self.get(story, 'earlier_failures')
        self.assertEqual([(f['milestone'], f['failures'], f['revisions']) for f in found], [('M2', 2, [1])], found)
        self.assertNotIn('M1', [f['milestone'] for f in found], 'a milestone that passed is not listed')

    # ---- A06..A08: who gave what to whom ------------------------------------------------------------------------------------------
    def test_delegation_grouped_with_followups_and_replies(self):
        self.need()
        self.propose('P1', self.raw(roles=[ROLE]))
        self.owner_ok('P1', 1)
        self.put('P1', self.delegate('c1', 'Hãy soát trang mới', label='Soát trang'),
                 self.returned('c1', 'a1', 'Kết quả: Đã soát xong phần đầu.', label='Soát trang'),
                 self.followup('a1', 'Soát thêm phần hai'),
                 self.replied('a1', 'Kết quả: Đã soát xong phần hai.'),
                 self.note_to('S9', 'Báo cho lead biết'))
        story = self.story()
        groups = self.entries(story, 'delegation')
        self.assertEqual(len(groups), 1, [e['kind'] for e in self.entries(story)])
        group = groups[0]
        self.assertEqual(group['label'], 'Soát trang')
        self.assertEqual(group['followups'], 1)
        self.assertEqual(Counter(i['kind'] for i in group['items']), Counter({'delegate': 1, 'reply': 2, 'followup': 1}), group['items'])
        self.assertEqual(group['replies'], 2)
        self.assertLessEqual(when(group['start']), when(group['end']))
        loose = [self.shown_of(e.get('text'))[0] for e in self.entries(story, 'message')]
        self.assertNotIn('Soát thêm phần hai', loose, 'a follow-up to a helper belongs to its delegation')
        self.assertFalse([t for t in loose if t and 'Đã soát xong' in t], 'a reply of a helper belongs to its delegation')
        self.assertIn('Báo cho lead biết', loose, 'a message to another session stays a message')

    def test_who_table_rows(self):
        self.need()
        self.propose('P1', self.raw(roles=[ROLE]))
        self.owner_ok('P1', 1)
        # the role named in the assignment goes first: the numbering counts only the deliveries that match no name
        self.put('P1', self.delegate('c3', 'Sửa tệp theo mẫu', name='front-end'), self.returned('c3', 'a3', 'Kết quả: Đã sửa tệp.'),
                 self.delegate('c1', 'Dựng khung trang', label='Dựng khung'), self.returned('c1', 'a1', 'Kết quả: Đã dựng khung.', label='Dựng khung'),
                 self.delegate('c2', 'Viết ca thử', label='Viết thử'), self.returned('c2', 'a2', 'Kết quả: Đã viết ca thử.', label='Viết thử'),
                 self.followup('a2', 'Viết thêm một ca'), self.replied('a2', 'Kết quả: Đã viết thêm.'),
                 # the words of the delivery name the role, its target and label do not: the name is matched on the target and label only
                 self.delegate('c4', 'Nhờ front-end sửa giúp tệp này', label='Việc khác'), self.returned('c4', 'a4', 'Kết quả: Đã xong việc khác.', label='Việc khác'))
        self.go('P1', 'M1')
        who = self.get(self.story(), 'who')
        roles = [r for r in who if r.get('kind') == 'role']
        self.assertEqual(len(roles), 4, who)
        for row in roles:
            self.assertEqual(row['from'], 'Lead')
            for key in ('to', 'label', 'start', 'end', 'followups', 'replies', 'status', 'result'): self.assertIn(key, row)
        self.assertEqual(sorted(r['to'] for r in roles), ['Vai 1', 'Vai 2', 'Vai 3', 'front-end'], 'a role named in the assignment keeps its name, the others are numbered 1, 2, 3')
        self.assertEqual(next(r['to'] for r in roles if r['label'] == 'Việc khác'), 'Vai 3', 'the words of a delivery do not name its role')
        by_label = {r['label']: r for r in roles if r['label'] in ('Dựng khung', 'Viết thử')}
        self.assertEqual(by_label['Dựng khung']['to'], 'Vai 1')
        self.assertEqual(by_label['Viết thử']['to'], 'Vai 2')
        self.assertEqual((by_label['Dựng khung']['followups'], by_label['Dựng khung']['replies']), (0, 1))
        self.assertEqual((by_label['Viết thử']['followups'], by_label['Viết thử']['replies']), (1, 2))
        checks = [r for r in who if r.get('kind') == 'verdict']
        self.assertEqual(len(checks), 1, who)
        self.assertEqual((checks[0]['to'], checks[0]['passes'], checks[0]['failures'], checks[0]['inconclusive']), ('Máy kiểm', 1, 0, 0))
        self.assertTrue(all(r.get('kind') in ('role', 'verdict', 'review') for r in who), who)
        reviews = [r for r in who if r.get('kind') == 'review']
        self.assertEqual(len(reviews), 1, who)
        self.assertEqual((reviews[0]['to'], reviews[0]['passes'], reviews[0]['failures'], reviews[0]['inconclusive']), ('Soát độc lập', 0, 0, 0))

    def test_duplicate_rows_hidden_and_counted(self):
        self.need()
        self.propose('P1', self.raw())
        self.owner_ok('P1', 1)
        self.freeze()
        self.put('P1', self.note_to('S2', 'Làm xong phần đầu'))
        self.tick(10)
        self.put('P1', self.note_to('S3', 'Làm xong phần đầu'))        # the same words to another side: not a duplicate
        self.tick(10)
        self.put('P1', self.note_to('S2', 'Làm xong phần đầu'))        # 20 s after the first, the same sides, the same words: hidden
        self.tick(5)
        self.put('P1', self.note_to('S2', 'Làm xong phần hai'))        # other words: shown
        self.tick(300)
        self.put('P1', self.note_to('S2', 'Làm xong phần đầu'))        # long after: shown again
        story = self.story()
        texts = Counter(self.shown_of(e['text'])[0] for e in self.entries(story, 'message'))
        self.assertEqual(texts, Counter({'Làm xong phần đầu': 3, 'Làm xong phần hai': 1}), texts)
        self.assertEqual(self.get(story, 'hidden'), 1)
        self.assertEqual(self.get(story, 'hidden_text'), 'Đã ẩn 1 tin trùng')

    # ---- A09, A10: the Vietnamese result line -----------------------------------------------------------------------------------
    def test_result_line_taken_when_allowed(self):
        rl = self.need(LINE_MODULE)
        self.assertEqual(rl.PREFIX, 'Kết quả:')
        for ok in ('Đã sửa xong trang mới.', 'Xong 3 việc, còn 2 việc nữa, không lỗi!', 'Mã 12345 đã đạt', 'a' * 140):
            self.assertTrue(rl.allowed(ok), ok)
        for bad in ('', 'a' * 141, 'Đã sửa tệp src/app.py', r'Đã sửa C:\dir', 'Đã chạy `lệnh` xong', 'Mã 123456 đã đạt', 'Gửi tới nguoi@example.com xong',
                    'Xem https://example.com', 'Xem www.example.com', 'Mở ://x', 'Đã dùng khóa AB12CD34EF56GH78IJ90 xong',
                    'Đã xong αβγ việc', 'Đã xong ひらがな việc', 'Đã xong 漢字 việc', 'Đã xong 한국어 việc', 'Đã xong Привет việc', 'Mã ٣٤٥ đã đạt'):
            self.assertFalse(rl.allowed(bad), bad)
        self.assertIsNone(rl.line('Kết quả: Đã dùng khóa AB12CD34EF56GH78IJ90 xong'), 'a long key-like word is not a result line')
        self.assertEqual(rl.line('Kết quả: Đã sửa xong trang mới.\nChi tiết: nhiều dòng\nvà tệp src/a.py'), 'Đã sửa xong trang mới.')
        self.assertEqual(rl.line('\n\nKết quả:   Đã đạt hai mốc.   \nphần còn lại'), 'Đã đạt hai mốc.')
        self.assertIsNone(rl.line('Mở đầu khác\nKết quả: Đã xong.'), 'only the first line that is not empty counts')
        self.assertIsNone(rl.line('Kết quả: Đã sửa tệp src/app.py'), 'a line the filter refuses is not taken')
        self.assertIsNone(rl.line('Kết quả:'))
        self.assertIsNone(rl.line('Đã xong mà không có dòng kết quả'))
        shown = rl.shown('Kết quả: Đã sửa xong trang mới.\nChi tiết bên dưới')
        self.assertEqual((shown['text'], shown['raw']), ('Đã sửa xong trang mới.', False))
        for text in (rl.RULE_VI, rl.RULE_EN):
            self.assertTrue(isinstance(text, str) and 'Kết quả:' in text, text)
        # on the page data: the delegation, its entry and the table row all carry the line
        self.propose('P1', self.raw(roles=[ROLE]))
        self.owner_ok('P1', 1)
        self.put('P1', self.delegate('c1', 'Sửa trang', label='Sửa trang'), self.returned('c1', 'a1', 'Kết quả: Đã sửa xong trang mới.\nChi tiết: src/page.py đã đổi.', label='Sửa trang'))
        story = self.story()
        group, = self.entries(story, 'delegation')
        row, = [r for r in story['who'] if r.get('kind') == 'role']
        for result in (group['result'], row['result']):
            self.assertEqual(self.shown_of(result)[0], 'Đã sửa xong trang mới.')
            self.assertIn(self.shown_of(result)[1], (False, None))

    def test_result_line_falls_back_to_masked_raw(self):
        rl = self.need(LINE_MODULE)
        secret = 'hunter2-private-value'
        for text in (f'Đã sửa xong trang.   Mở  trang\nmới rồi.\npassword = {secret}', f'Kết quả: Đã sửa src/app.py\ntoken: {secret}'):
            shown = rl.shown(text)
            self.assertTrue(shown['raw'], text)
            self.assertNotIn(secret, shown['text'])
            self.assertNotIn('\n', shown['text'])
            self.assertNotIn('  ', shown['text'])
            self.assertLessEqual(len(shown['text']), 200)
            self.assertTrue(shown['text'].startswith('Đã sửa' if text.startswith('Đã') else 'Kết quả: Đã sửa src/app.py'), shown['text'])
        self.assertTrue(rl.shown('Kết quả: Đã dùng khóa AB12CD34EF56GH78IJ90 xong')['raw'], 'a long key-like word is not taken as the result line')
        for foreign in ('Kết quả: Đã xong αβγ việc', 'Kết quả: Đã xong ひらがな việc', 'Kết quả: Đã xong 漢字 việc'):
            self.assertTrue(rl.shown(foreign)['raw'], foreign)
        self.assertEqual(rl.shown('Làm   xong\nnhé')['text'], 'Làm xong nhé')
        long = rl.shown('Chữ rất dài ' * 60)
        self.assertEqual((long['raw'], len(long['text']) <= 200), (True, True))
        self.assertTrue(long['text'].startswith('Chữ rất dài Chữ rất dài'))
        # on the page data: no line in the reply, so the table and the entry hold the masked raw words
        self.propose('P1', self.raw(roles=[ROLE]))
        self.owner_ok('P1', 1)
        self.put('P1', self.delegate('c1', 'Sửa trang', label='Sửa trang'),
                 self.returned('c1', 'a1', f'Đã sửa xong trang mới.\npassword = {secret}', label='Sửa trang'))
        story = self.story()
        group, = self.entries(story, 'delegation')
        row, = [r for r in story['who'] if r.get('kind') == 'role']
        for result in (group['result'], row['result']):
            text, raw = self.shown_of(result)
            self.assertIn('Đã sửa xong trang mới.', text)
            self.assertNotIn(secret, text)
            self.assertIn(raw, (True, None))
            if raw is not None: self.assertTrue(raw)

    # ---- A11, A12, A14: who is on turn, the five steps, the groups -----------------------------------------------------------------
    def test_waiting_since_for_owner_steps(self):
        self.need()
        # approve: a proposed revision waits since its proposal
        self.propose('A1')
        story = self.story('A1')
        self.assertEqual(self.get(story['turn'], 'who'), 'owner')
        self.near(story['waiting_since'], self.event_time('plan.proposed', 'A1'), 'approve')
        # a revision proposed after an approval waits since that later proposal
        self.owner_ok('A1', 1)
        self.amend('A1', self.raw([milestone('M1', OK, max_repairs=2)]))
        self.near(self.story('A1')['waiting_since'], self.event_time('plan.amended', 'A1'), 'approve (revision 2)')
        # request: the question waits since it was asked
        self.propose('B1')
        self.owner_ok('B1', 1)
        with self.ledger.transaction() as conn:
            task = plans.derive(self.ledger, conn, 'B1')['task_id']
        asked = self.ledger.create_request(task, 'qa', {'schema_version': 1, 'question': 'Chọn cách nào?', 'reason': 'Cần bạn chọn', 'impact': 'Đổi cách làm',
                                                        'options': [{'id': 'a', 'label': 'Cách A'}, {'id': 'b', 'label': 'Cách B'}], 'recommendation': 'a',
                                                        'action': {'type': 'owner-choice', 'parameters': {}}})
        story = self.story('B1')
        self.assertEqual(story['turn']['who'], 'owner')
        self.near(story['waiting_since'], when(asked['created_at']), 'request')
        # owner_try: the owner's own milestone waits since it could be tried (here, since the approval)
        self.propose('C1', self.raw([milestone('M1', OK, verifier={'type': 'owner-manual', 'config': {}})]))
        self.owner_ok('C1', 1)
        story = self.story('C1')
        self.assertEqual(story['turn']['who'], 'owner')
        self.near(story['waiting_since'], self.event_time('plan.approved', 'C1'), 'owner_try')
        # accept: every milestone passed, the owner's acceptance waits since the last pass
        self.propose('D1')
        self.owner_ok('D1', 1)
        self.go('D1', 'M1')
        story = self.story('D1')
        self.assertEqual(story['turn']['who'], 'owner')
        self.near(story['waiting_since'], self.event_time('verdict.recorded', 'D1'), 'accept')
        self.assertIn('Mở tệp mẫu và đọc nội dung.', json.dumps(story['turn']['how_to_test'], ensure_ascii=False), 'how to test comes from the contract')
        # nothing waits for the owner: no time
        self.propose('E1', self.raw([milestone('M1', BAD, max_repairs=3)]))
        self.owner_ok('E1', 1)
        self.go('E1', 'M1')
        story = self.story('E1')
        self.assertNotEqual(story['turn']['who'], 'owner')
        self.assertIsNone(story['waiting_since'])

    def test_five_steps_states(self):
        self.need()
        self.propose('P1', self.raw([milestone('M1', BAD, max_repairs=3)]))
        story = self.story()
        self.assertEqual([(s['key'], s['label']) for s in story['steps']],
                         [('approve', 'Duyệt'), ('work', 'Làm'), ('verdict', 'Máy kiểm'), ('review', 'Soát độc lập'), ('try', 'Bạn thử')])
        allowed = {'done', 'now', 'todo', 'failed'}
        self.assertTrue(all(s['state'] in allowed for s in story['steps']), story['steps'])
        self.assertEqual([self.step(story, k)['state'] for k in ('approve', 'verdict', 'try')], ['now', 'todo', 'todo'], 'a proposal waits for the owner')
        self.owner_ok('P1', 1)
        story = self.story()
        self.assertEqual(self.step(story, 'approve')['state'], 'done')
        self.assertEqual(self.step(story, 'verdict')['state'], 'todo')
        self.go('P1', 'M1')
        story = self.story()
        self.assertEqual(self.step(story, 'verdict')['state'], 'failed')
        self.assertEqual(self.step(story, 'approve')['state'], 'done')
        # a pass after two failures: done, and it says so
        self.go('P1', 'M1')
        self.amend('P1', self.raw([milestone('M1', OK, max_repairs=3)]))
        self.owner_ok('P1', 2)
        self.go('P1', 'M1')
        story = self.story()
        passed = self.step(story, 'verdict')
        self.assertEqual(passed['state'], 'done')
        self.assertIn('trước đó trượt 2 lần', passed['note'])
        self.assertEqual(self.step(story, 'try')['state'], 'now', 'every milestone passed: the owner tries and accepts')
        # accepted: the owner's step is done
        with self.ledger.transaction() as conn:
            state = plans.derive(self.ledger, conn, 'P1')
        last = [v for v in state['verdicts'] if v['revision'] == 2][-1]
        self.put('P1', ('plan.accepted', {'plan': 'P1', 'revision': 2, 'sha': state['revisions'][2]['sha'], 'by': 'owner', 'reference': 'fixture: accepted',
                                          'artifact_sha': last['artifact_sha'], 'receipts': {'M1': last['receipt']}}))
        story = self.story()
        self.assertEqual([self.step(story, k)['state'] for k in ('approve', 'verdict', 'try')], ['done', 'done', 'done'])
        # stopped: the milestone failed all its repairs and the plan waits with a report
        self.propose('S1', self.raw([milestone('M1', BAD, max_repairs=1)]))
        self.owner_ok('S1', 1)
        self.go('S1', 'M1', 2)
        with self.ledger.transaction() as conn:
            self.assertEqual(plans.derive(self.ledger, conn, 'S1')['status'], 'stopped_with_report')
        story = self.story('S1')
        stopped = self.step(story, 'verdict')
        self.assertEqual(stopped['state'], 'failed')
        self.assertIn('trượt 2 lần', stopped['note'])
        self.assertNotEqual(self.step(story, 'work')['state'], 'done', 'work that stopped on failed checks is not finished')

    def test_three_groups_and_subtitles(self):
        module = self.need()
        if not hasattr(module, 'column'): self.fail('tracking_rounds.column is missing')
        self.propose('W1')                                                                  # waits for the owner's approval
        self.propose('F1', self.raw([milestone('M1', BAD, max_repairs=3)]))                  # a failed check: the AI is to fix it
        self.owner_ok('F1', 1)
        self.go('F1', 'M1')
        self.propose('T1')                                                                  # approved, nothing done yet
        self.owner_ok('T1', 1)
        self.propose('R1')                                                                  # a check is running (this very process)
        self.owner_ok('R1', 1)
        started = dt.datetime.now(dt.timezone.utc)
        self.put('R1', ('verdict.run_started', {'plan': 'R1', 'revision': 1, 'milestone': 'M1', 'run_id': 'run-live-1', 'kind': 'command', 'pid': os.getpid(),
                                                 'host': verdict.this_host(), 'started': started.isoformat(), 'max_minutes': 15,
                                                 'deadline': (started + dt.timedelta(minutes=30)).isoformat()}))
        self.propose('D1')                                                                  # accepted
        self.owner_ok('D1', 1)
        self.go('D1', 'M1')
        with self.ledger.transaction() as conn:
            state = plans.derive(self.ledger, conn, 'D1')
        last = state['verdicts'][-1]
        self.put('D1', ('plan.accepted', {'plan': 'D1', 'revision': 1, 'sha': state['revisions'][1]['sha'], 'by': 'owner', 'reference': 'fixture: accepted',
                                          'artifact_sha': last['artifact_sha'], 'receipts': {'M1': last['receipt']}}))
        items = {t['plan']: t for p in tracking.overview(self.ledger.state_root)['projects'] for t in p['tasks']}
        self.assertEqual(sorted(items), ['D1', 'F1', 'R1', 'T1', 'W1'])
        expected = {'W1': ('need', 'waiting_owner', r'chờ bạn từ \d\d:\d\d'), 'F1': ('ai', 'waiting_ai', r'chờ AI từ \d\d:\d\d'),
                    'T1': ('ai', 'todo', r'chưa bắt đầu'), 'R1': ('ai', 'running', r'đang chạy máy kiểm'), 'D1': ('done', 'done', r'xong lúc \d\d:\d\d')}
        for name, (group, sub, subtitle) in expected.items():
            column = module.column(items[name])
            self.assertEqual((column['group'], column['sub']), (group, sub), (name, column))
            self.assertRegex(column['subtitle'], '^' + subtitle + '$', name)
            story = self.story(name)
            self.assertEqual((story['group'], story['sub']), (group, sub), (name, story['group'], story['sub']))
            self.assertRegex(story['subtitle'], '^' + subtitle + '$', name)
            if name in ('W1', 'F1', 'D1'):
                self.assertTrue(column['since'] and story['since'], name)

    # ---- A13: the new address -----------------------------------------------------------------------------------------------------
    def serve(self):
        server = tracking_web.make_server(self.ledger.state_root, interval=1.0)
        thread = threading.Thread(target=server.serve_forever, kwargs={'poll_interval': 0.2}, daemon=True)
        thread.start()

        def stop():
            try:
                server.shutdown()
                server.server_close()
            except OSError:
                pass
        self.addCleanup(stop)
        return tracking_web.url_of(server)

    def fetch(self, url, path):
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            with opener.open(urllib.request.Request(url + path.lstrip('/')), timeout=30) as reply:
                return reply.status, reply.read().decode('utf-8')
        except urllib.error.HTTPError as error:
            return error.code, error.read().decode('utf-8')

    def test_story_route_answers_and_unknown_plan_404(self):
        self.propose('P1', self.raw(title='ABC1: trang mới theo mẫu: phần khác'))
        self.owner_ok('P1', 1)
        url = self.serve()
        status, body = self.fetch(url, '/api/story?plan=P1')
        self.assertEqual(status, 200, body[:200])
        story = json.loads(body)
        self.assertEqual(story['plan'], 'P1')
        self.assertEqual(story['short_name'], 'trang mới theo mẫu', 'the first part of the title, without its code')
        self.assertEqual([s['key'] for s in story['steps']], ['approve', 'work', 'verdict', 'review', 'try'])
        self.assertTrue(story['rounds'] and story['rounds'][0]['title'] == 'Lần 1 · Bản 1')
        self.assertEqual(self.fetch(url, '/api/story?plan=KHONG-CO')[0], 404)
        self.assertEqual(self.fetch(url, '/api/story')[0], 400)
        # the module answers the same without the server, and None for a plan it does not know
        module = self.need()
        self.assertIsNone(module.story(self.ledger.state_root, 'KHONG-CO'))
        self.assertEqual(module.story(self.ledger.state_root, 'P1')['short_name'], 'trang mới theo mẫu')

    # ---- A15, C02: the hook's reminder ------------------------------------------------------------------------------------------------
    def prompt(self, edit, rules=True):
        self.propose('P1', self.raw(edit=edit))
        self.owner_ok('P1', 1)
        with contextlib.redirect_stderr(io.StringIO()):
            active_plan.export(self.ledger, 'P1', strict=True)
        if rules:
            (self.ledger.state_root / 'plans').mkdir(parents=True, exist_ok=True)
            (self.ledger.state_root / 'plans' / 'owner-rules.md').write_text('# rules\n', encoding='utf-8')
        event = {'hook_event_name': 'UserPromptSubmit', 'cwd': str(self.root), 'session_id': 's1', 'prompt': 'Làm tiếp nhé.'}
        stdin = type('Input', (), {'buffer': io.BytesIO(json.dumps(event).encode())})()
        with patch.object(sys, 'stdin', stdin), contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            code = hook_cli.main(['--project', str(self.root), '--state-root', str(self.ledger.state_root), 'hook', 'prompt'])
        self.assertEqual(code, 0, err.getvalue())
        return out.getvalue()

    def context(self, out):
        self.assertTrue(out.strip(), 'the hook gave Claude no context')
        reply = json.loads(out)
        self.assertEqual(reply['hookSpecificOutput']['hookEventName'], 'UserPromptSubmit')
        return reply['hookSpecificOutput']['additionalContext']

    def test_prompt_hook_adds_result_line_rule_for_edit_plans(self):
        text = self.context(self.prompt(edit=True))
        self.assertIn('Kết quả:', text, 'the reminder of a plan with edits asks the helper roles for the result line')
        self.assertIn('owner-rules.md', text, 'the old reminder stays')
        rl = self.need(LINE_MODULE)
        self.assertTrue(rl.RULE_VI in text or rl.RULE_EN in text, text)

    def test_prompt_hook_unchanged_for_read_only_plans(self):
        out = self.prompt(edit=False)
        rules = self.ledger.state_root / 'plans' / 'owner-rules.md'
        expected = {'hookSpecificOutput': {'hookEventName': 'UserPromptSubmit', 'additionalContext':
                    f"The owner's rules are in {rules}; read them before proposing or presenting anything."}}
        self.assertEqual(json.loads(out), expected)
        self.assertNotIn('Kết quả', out)

    # ---- C01: the old answers, byte for byte -------------------------------------------------------------------------------------------
    def sample(self):
        """One fixed sample ledger: a failed check with a delegation, a proposal, an open question, an owner step, an accepted one."""
        self.propose('P1', self.raw([milestone('M1', BAD, max_repairs=3)], roles=[ROLE]))
        self.owner_ok('P1', 1)
        self.go('P1', 'M1')
        self.put('P1', self.delegate('c1', 'Sửa trang', label='Sửa trang'), self.returned('c1', 'a1', 'Kết quả: Đã sửa xong.', label='Sửa trang'),
                 self.followup('a1', 'Sửa thêm'), self.replied('a1', 'Xong rồi.'))
        self.propose('P2')
        self.propose('P3')
        self.owner_ok('P3', 1)
        with self.ledger.transaction() as conn:
            task = plans.derive(self.ledger, conn, 'P3')['task_id']
        self.ledger.create_request(task, 'qa', {'schema_version': 1, 'question': 'Chọn cách nào?', 'reason': 'Cần bạn chọn', 'impact': 'Đổi cách làm',
                                                'options': [{'id': 'a', 'label': 'Cách A'}, {'id': 'b', 'label': 'Cách B'}], 'recommendation': 'a',
                                                'action': {'type': 'owner-choice', 'parameters': {}}})
        self.propose('P4', self.raw([milestone('M1', OK, verifier={'type': 'owner-manual', 'config': {}})]))
        self.owner_ok('P4', 1)
        self.propose('P5')
        self.owner_ok('P5', 1)
        self.go('P5', 'M1')

    def stopped_world(self):
        """Rebuild the project, the state root and the ledger of this test in a fixed folder under TEMP (emptied first), with the clock stopped, the ids
        counted, the process id and the host name fixed, and the git dates, HOME and the application folders pointed into that folder, so that the
        same steps give the same bytes on every run."""
        folder = Path(tempfile.gettempdir()) / C01_FOLDER

        def writable(function, path, _):
            os.chmod(path, stat.S_IWRITE)
            function(path)
        if folder.exists(): shutil.rmtree(folder, onerror=writable)
        home = folder / 'home'
        home.mkdir(parents=True)
        stamp = dt.datetime(*C01_INSTANT, tzinfo=dt.timezone.utc).isoformat()
        names = ('LOCALAPPDATA', 'APPDATA', 'HOME', 'USERPROFILE')
        counter = iter(range(1, 10 ** 6))
        patches = [patch.dict(os.environ, dict({n: str(home) for n in names}, GIT_AUTHOR_DATE=stamp, GIT_COMMITTER_DATE=stamp)),
                   patch.object(dt, 'datetime', _Stopped), patch.object(uuid, 'uuid4', lambda: uuid.UUID(int=next(counter))),
                   patch.object(verdict, 'this_host', lambda: 'host'),       # not os.getpid: the scratch sweep of another run would take our folders
                   patch.object(command, 'time', _Ticks())]
        for one in patches:
            one.start()
            self.addCleanup(one.stop)
        self.base, self.root = folder, folder / 'project'
        self.root.mkdir()
        for args in (('init', '-q'), ('config', 'user.name', 'T'), ('config', 'user.email', 't@localhost')):
            self.git(*args)
        (self.root / 'a.txt').write_text('one\n')
        self.git('add', '.')
        self.git('commit', '-q', '-m', 'base')
        self.ledger = Ledger(self.root, folder / 'state')
        keep_vietnamese(self.ledger.state_root)
        self.serial, self.clock = 0, None

    def anchored(self, text):
        """`text` with ONLY the strings that follow from where the sample was built replaced by fixed marks: the sample's folder (every form it has in
        JSON: backslashes, doubled backslashes, slashes, any case), the project id (a hash of that folder) and the interpreter's path."""
        folder = Path(tempfile.gettempdir()) / C01_FOLDER
        forms = {str(folder), str(folder.resolve()), str(self.root.parent), str(self.ledger.project)}
        marks = [(p, '<ROOT>') for f in forms for p in (f, f.replace('\\', '/'))]
        marks += [(p, '<PYTHON>') for p in (sys.executable, sys.executable.replace('\\', '/'))]
        for found, mark in sorted(marks, key=lambda pair: len(pair[0]), reverse=True):
            text = re.sub(re.escape(found.replace('\\', '\\\\')) + '|' + re.escape(found), mark, text, flags=re.I)
        text = text.replace(self.ledger.project_id, '<PROJECT-ID>')
        with self.ledger.transaction() as conn:          # a question's revision hashes its task's revision, which holds the project's path
            hashes = [(row[0], row[1]) for row in conn.execute('SELECT revision, id FROM requests')]
        for number, (revision, _) in enumerate(hashes):
            text = text.replace(revision, f'<REVISION-{number}>')
            text = text.replace(revision[:12], f'<REVISION-{number}:12>')
        blobs = self.ledger.state_root / 'snapshots' / 'blobs'

        def receipt(found):          # a receipt's key is a hash of its bytes and the bytes name the folder: use the key of the receipt as anchored
            path = blobs / found.group(0)
            if not path.is_file(): return found.group(0)
            return hashlib.sha256(self.anchored(path.read_bytes().decode('utf-8', 'replace')).encode('utf-8')).hexdigest()
        return re.sub(r'\b[0-9a-f]{64}\b', receipt, text)

    def test_old_answers_byte_identical(self):
        """The old answers as a real server (tracking_web.make_server) sends them: the RAW bytes of the HTTP body of /api/overview, /api/task?plan=P1&part=head,
        P1, P3, P4&part=head and P5, hashed with the path of each; the JSON is never parsed and written again. The clock, the uuids, the git dates and HOME
        are pinned by stopped_world. Only these byte-level replacements are made before the hash, so the case passes whatever TEMP is:
        (1) the strings that follow from the folder the sample is built in: its path in every form (backslashes, doubled backslashes, slashes, any case),
        the project id (a hash of that folder), the receipt keys (a hash of bytes that name the folder, taken over the receipt as anchored) and the
        question revisions (a hash of the task revision that holds the project path), as in anchored(); (2) the interpreter's path; (3) the closing
        "server" member that the server appends to /api/overview and /api/task (process id, instance, start time, read time, request count): that one
        run of bytes, at the very end of the body, is cut; (4) the order of the receipt keys inside each "evidence_keys" run: the server lists them sorted
        by their key, and a key is a hash of bytes that name the folder, so after (1) the same keys stand in the order of the folder; they are put in
        text order (the keys are neither added nor dropped). Everything else is compared as the server sent it."""
        self.stopped_world()
        self.sample()
        digest = hashlib.sha256()
        stopped = dt.datetime(*C01_INSTANT, tzinfo=dt.timezone.utc).timestamp()
        os.utime(self.ledger.path, (stopped, stopped))          # the overview shows the ledger file's time; reading does not touch the file
        url = self.serve()
        paths = ['/api/overview'] + [f'/api/task?plan={plan}' + ('&part=head' if part else '')
                                     for plan, part in (('P1', 'head'), ('P1', None), ('P3', None), ('P4', 'head'), ('P5', None))]
        for path in paths:
            status, data = self.raw_request(url, path)
            self.assertEqual(status, 200, (path, data[:200]))
            tail = re.search(rb', "server": \{[^{}]*\}\}$', data)
            self.assertIsNotNone(tail, (path, 'the server member is not the last run of the body', data[-200:]))
            text = self.anchored(data[:tail.start()].decode('utf-8') + '}')
            text = re.sub(r'("evidence_keys": \[)([^\]]*)(\])', lambda found: found[1] + ', '.join(sorted(found[2].split(', '))) + found[3], text)
            body = text.encode('utf-8')
            digest.update(path.encode('utf-8') + b'\n' + body + b'\n')
        self.assertEqual(digest.hexdigest(), OLD_ANSWERS, 'an old answer changed (the new address must not alter the bytes the server sends for /api/overview or /api/task)')

    # ---- MR phần 1 (bản 3): R3 R4 ----
    def raw_request(self, url, path, method='GET', data=None):
        """(status, raw body bytes) of one request to the server, no proxy; an error status is returned, not raised."""
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            with opener.open(urllib.request.Request(url + path.lstrip('/'), data=data, method=method), timeout=30) as reply:
                return reply.status, reply.read()
        except urllib.error.HTTPError as error:
            return error.code, error.read()

    def test_result_line_refuses_tab_and_odd_spaces(self):
        rl = self.need(LINE_MODULE)
        self.assertTrue(rl.allowed('Đã sửa xong trang mới.'), 'a plain space stays allowed')
        for odd in ('\t', '\n', '\r', ' ', ' ', '　', ' ', '\x0b', '\x0c', ' '):
            sentence = f'Đã sửa{odd}xong trang mới'
            self.assertFalse(rl.allowed(sentence), repr(sentence))
            if len(sentence.splitlines()) == 1: self.assertIsNone(rl.line(f'Kết quả: {sentence}'), repr(sentence))      # a line break ends the line first: only the words before it are read
        self.assertFalse(rl.allowed('Đã sửa xong\t'), 'a tab at the end is refused too')

    def test_result_line_refuses_bare_domain(self):
        rl = self.need(LINE_MODULE)
        for bad in ('Mở example.com xong', 'Xem abc.vn', 'Vào trang.example.com xong', 'Đã mở EXAMPLE.COM', 'Xong tại abc.vn.', 'Mở sub-1.abc.co.uk ngay'):
            self.assertFalse(rl.allowed(bad), bad)
            self.assertIsNone(rl.line(f'Kết quả: {bad}'), bad)
        for good in ('Xong. Đã kiểm lại hai mốc.', 'Đã lên bản 2.5 xong', 'Đạt 3.5 điểm. Còn lại ổn.', 'Xong.', 'Đã sửa, kiểm lại rồi... Xong!'):
            self.assertTrue(rl.allowed(good), good)
            self.assertEqual(rl.line(f'Kết quả: {good}'), good)

    def test_result_line_refuses_any_dotted_name_or_scheme(self):
        """A full stop right before a letter (accented or not) and a colon followed by anything but a space or the end are refused, so no form of
        address slips through (data:,x, ví.vn, a.b); a full stop before a space or a digit, at the end, and a colon at the end still pass."""
        rl = self.need(LINE_MODULE)
        for bad in ('Mở data:,hello xong', 'Xem ví.vn', 'xem a.b', 'Đã mở TP.HCM', 'Gọi mailto:abc'):
            self.assertFalse(rl.allowed(bad), bad)
            self.assertIsNone(rl.line(f'Kết quả: {bad}'), bad)
        for good in ('Xong. Đã kiểm 2.5:', 'Đã kiểm: hai mốc đạt.', 'Xong.'):
            self.assertTrue(rl.allowed(good), good)
            self.assertEqual(rl.line(f'Kết quả: {good}'), good)

    def test_story_route_refuses_post(self):
        """/api/story takes GET only: POST, PUT and DELETE (each with a body) get 405 and a JSON error, and the ledger is the same afterwards.
        (The behaviour was already right on the old tree: this case is green there too.)"""
        self.propose('P1', self.raw(title='ABC1: trang mới theo mẫu: phần khác'))
        self.owner_ok('P1', 1)
        url = self.serve()
        self.assertEqual(self.raw_request(url, '/api/story?plan=P1')[0], 200)

        def ledger_state():
            with self.ledger.transaction() as conn:
                counts = tuple(conn.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0] for table in ('events', 'requests', 'tasks'))
            return counts, self.ledger.path.stat().st_size
        before = ledger_state()
        self.assertGreater(before[0][0], 0, 'the sample ledger has events')
        for method in ('POST', 'PUT', 'DELETE'):
            status, data = self.raw_request(url, '/api/story?plan=P1', method, json.dumps({'plan': 'P1', 'approve': True}).encode('utf-8'))
            self.assertEqual(status, 405, (method, data[:200]))
            self.assertIn('error', json.loads(data), method)
        self.assertEqual(ledger_state(), before, 'a refused request changed the ledger')
        self.assertEqual(self.raw_request(url, '/api/story?plan=P1')[0], 200, 'GET still answers')

    # ---- MR phần 1 (bản 3): R1b R2 ----
    def grouped_call(self, call, text, label, group='g'):
        """A delegate row whose keys hold the id of its call and a key that other calls share."""
        return self.exchanged('delegate', LEAD, {'role': 'subagent', 'name': label}, text, [f'claude:call:{call}', f'claude:shared:{group}'], label, 'Agent')

    def delegations_of(self, story):
        found = self.entries(story, 'delegation')
        return {e['label']: e for e in found}, found

    def test_every_unapproved_proposal_keeps_a_round(self):
        """R1a: revision 1 approved, revision 2 proposed, revision 3 amended and approved later: revision 2 keeps its proposal round, tagged replaced;
        and two proposals in a row that nobody approved have one round each."""
        self.need()
        self.propose('P1', self.raw([milestone('M1', OK, max_repairs=3)]))
        self.owner_ok('P1', 1)
        self.amend('P1', self.raw([milestone('M1', [sys.executable, '-c', 'print("two")'], max_repairs=3)]))
        self.amend('P1', self.raw([milestone('M1', [sys.executable, '-c', 'print("three")'], max_repairs=3)]))
        self.owner_ok('P1', 3)
        rounds = self.get(self.story(), 'rounds')
        self.assertEqual(sorted((r['kind'], r['revision']) for r in rounds), [('approved', 1), ('approved', 3), ('proposed', 2)], rounds)
        proposal = self.round_of(self.story(), 2, 'proposed')
        self.assertEqual(proposal['title'], 'Đề xuất bản 2')
        self.assertIn('bản 2 đã thay', proposal['tags'])
        self.assertIn('proposal', [e['kind'] for e in proposal['entries']])
        # two proposals in a row, none approved after them
        self.propose('P2', self.raw([milestone('M1', OK, max_repairs=3)]))
        self.owner_ok('P2', 1)
        self.amend('P2', self.raw([milestone('M1', [sys.executable, '-c', 'print("two")'], max_repairs=3)]))
        self.amend('P2', self.raw([milestone('M1', [sys.executable, '-c', 'print("three")'], max_repairs=3)]))
        story = self.story('P2')
        self.assertEqual(sorted((r['kind'], r['revision']) for r in story['rounds']), [('approved', 1), ('proposed', 2), ('proposed', 3)], story['rounds'])
        for revision in (2, 3):
            one = self.round_of(story, revision, 'proposed')
            self.assertEqual(one['title'], f'Đề xuất bản {revision}')
            self.assertEqual([e['kind'] for e in one['entries']], ['proposal'], one['entries'])

    def test_hidden_count_ignores_background_launches(self):
        """R1b: a background launch that has its reply later is not shown, but it is not a repeat: 'Đã ẩn n tin trùng' counts the repeats only."""
        self.need()
        self.propose('P1', self.raw())
        self.owner_ok('P1', 1)
        self.freeze()
        self.put('P1', self.delegate('c1', 'Làm việc nền', label='Nền'))
        self.tick(1)
        self.put('P1', self.exchanged('internal', {'role': 'subagent', 'id': 'a1'}, LEAD, '', ['claude:call:c1', 'claude:agent:a1'], 'Nền', 'Agent'))
        self.tick(1)
        self.put('P1', self.returned('c1', 'a1', 'Kết quả: Đã làm xong việc nền.', label='Nền'))
        story = self.story()
        self.assertEqual(len(self.entries(story, 'delegation')), 1)
        self.assertEqual(self.get(story, 'hidden'), 0, 'a background launch is not a repeated message')
        self.assertEqual(self.get(story, 'hidden_text'), '')
        # a real repeat still counts, next to the launch
        self.tick(1)
        self.put('P1', self.note_to('S2', 'Làm xong phần đầu'))
        self.tick(5)
        self.put('P1', self.note_to('S2', 'Làm xong phần đầu'))
        story = self.story()
        self.assertEqual(self.get(story, 'hidden'), 1)
        self.assertEqual(self.get(story, 'hidden_text'), 'Đã ẩn 1 tin trùng')

    def test_calls_sharing_a_key_are_separate_delegations(self):
        """R2a: two calls of Agent whose rows share a key (the union-find joins them) are still two hand-overs, two rows in the table, two in the round."""
        self.need()
        self.propose('P1', self.raw())
        self.owner_ok('P1', 1)
        self.put('P1', self.grouped_call('c1', 'Dựng khung trang', 'Việc một'), self.returned('c1', 'a1', 'Kết quả: Đã dựng khung.', label='Việc một'),
                 self.grouped_call('c2', 'Viết ca thử', 'Việc hai'), self.returned('c2', 'a2', 'Kết quả: Đã viết ca thử.', label='Việc hai'))
        story = self.story()
        by_label, found = self.delegations_of(story)
        self.assertEqual(sorted(by_label), ['Việc hai', 'Việc một'], [e['kind'] for e in self.entries(story)])
        self.assertEqual(len(found), 2)
        for label, shown in (('Việc một', 'Đã dựng khung'), ('Việc hai', 'Đã viết ca thử')):
            one = by_label[label]
            self.assertEqual((one['replies'], one['followups']), (1, 0), (label, one))
            self.assertIn(shown, json.dumps(one['result'], ensure_ascii=False), 'each call keeps the reply of its own call')
            self.assertEqual(Counter(i['kind'] for i in one['items']), Counter({'delegate': 1, 'reply': 1}), one['items'])
        roles = [r for r in self.get(story, 'who') if r.get('kind') == 'role']
        self.assertEqual(sorted(r['label'] for r in roles), ['Việc hai', 'Việc một'], roles)
        self.assertEqual([r['replies'] for r in roles], [1, 1])
        self.assertEqual(self.step(story, 'work')['note'], '2 lần giao', 'the five steps count the calls')

    def test_each_call_keeps_its_own_times_and_counts(self):
        """R2a: label, start, end, follow-ups, replies and result belong to the call; a follow-up and a reply go to the call of their agent."""
        self.need()
        self.propose('P1', self.raw())
        self.owner_ok('P1', 1)
        self.freeze()
        self.tick(5)
        first = self.clock
        self.put('P1', self.grouped_call('c1', 'Soát phần một', 'Việc A'))
        self.tick(10)
        self.put('P1', self.returned('c1', 'a1', 'Kết quả: Đã xong phần A.', label='Việc A'))
        self.tick(10)
        self.put('P1', self.followup('a1', 'Soát thêm cho A'))
        self.tick(10)
        end_a = self.clock
        self.put('P1', self.replied('a1', 'Kết quả: Đã thêm cho A.'))
        self.tick(10)
        start_b = self.clock
        self.put('P1', self.grouped_call('c2', 'Soát phần hai', 'Việc B'))
        self.tick(10)
        end_b = self.clock
        self.put('P1', self.returned('c2', 'a2', 'Kết quả: Đã xong phần B.', label='Việc B'))
        story = self.story()
        by_label, found = self.delegations_of(story)
        self.assertEqual(sorted(by_label), ['Việc A', 'Việc B'], [e['kind'] for e in self.entries(story)])
        a, b = by_label['Việc A'], by_label['Việc B']
        self.assertEqual((a['replies'], a['followups'], b['replies'], b['followups']), (2, 1, 1, 0))
        self.near(a['start'], first, 'start of A')
        self.near(a['end'], end_a, 'end of A')
        self.near(b['start'], start_b, 'start of B')
        self.near(b['end'], end_b, 'end of B')
        self.assertIn('Đã thêm cho A', json.dumps(a['result'], ensure_ascii=False))
        self.assertIn('Đã xong phần B', json.dumps(b['result'], ensure_ascii=False))
        self.assertEqual(Counter(i['kind'] for i in a['items']), Counter({'delegate': 1, 'reply': 2, 'followup': 1}), a['items'])
        self.assertEqual(Counter(i['kind'] for i in b['items']), Counter({'delegate': 1, 'reply': 1}), b['items'])
        rows = {r['label']: r for r in self.get(story, 'who') if r.get('kind') == 'role'}
        self.assertEqual(sorted(rows), ['Việc A', 'Việc B'])
        self.near(rows['Việc A']['end'], end_a, 'who: end of A')
        self.near(rows['Việc B']['start'], start_b, 'who: start of B')
        self.assertEqual((rows['Việc A']['followups'], rows['Việc A']['replies'], rows['Việc B']['followups'], rows['Việc B']['replies']), (1, 2, 0, 1))
        self.assertIn('Đã thêm cho A', json.dumps(rows['Việc A']['result'], ensure_ascii=False))
        self.assertIn('Đã xong phần B', json.dumps(rows['Việc B']['result'], ensure_ascii=False))

    def test_delegation_without_any_key_is_still_a_hand_over(self):
        """R2a: a delegate row with no key at all is one hand-over with a row of its own, not a loose message."""
        self.need()
        self.propose('P1', self.raw())
        self.owner_ok('P1', 1)
        kind, payload = self.delegate('x1', 'Làm việc không khóa', label='Không khóa')
        payload['keys'] = []
        self.put('P1', (kind, payload), self.delegate('c2', 'Làm việc có khóa', label='Có khóa'),
                 self.returned('c2', 'a2', 'Kết quả: Đã làm việc có khóa.', label='Có khóa'))
        story = self.story()
        by_label, found = self.delegations_of(story)
        self.assertEqual(sorted(by_label), ['Có khóa', 'Không khóa'], [e['kind'] for e in self.entries(story)])
        bare = by_label['Không khóa']
        self.assertEqual((bare['replies'], bare['followups'], bare['end']), (0, 0, None))
        self.assertEqual(Counter(i['kind'] for i in bare['items']), Counter({'delegate': 1}))
        self.assertEqual(by_label['Có khóa']['replies'], 1)
        roles = {r['label']: r for r in self.get(story, 'who') if r.get('kind') == 'role'}
        self.assertEqual(sorted(roles), ['Có khóa', 'Không khóa'], roles)
        self.assertEqual((roles['Không khóa']['status'], roles['Có khóa']['status']), ('working', 'replied'))
        loose = [self.shown_of(e.get('text'))[0] for e in self.entries(story, 'message')]
        self.assertNotIn('Làm việc không khóa', loose)

    def test_role_name_follows_the_contract_in_force_at_hand_over(self):
        """R2b: the name of a role comes from the revision approved last BEFORE the hand-over, not from the newest revision."""
        self.need()
        self.freeze()
        self.propose('P1', self.raw(roles=[dict(ROLE, name='alpha')]))
        self.tick(5)
        self.owner_ok('P1', 1)
        self.tick(5)
        self.put('P1', self.delegate('c1', 'Việc cho alpha', name='alpha'), self.returned('c1', 'a1', 'Kết quả: Đã xong việc alpha.'))
        self.tick(5)
        self.amend('P1', self.raw(roles=[dict(ROLE, name='beta')]))
        self.tick(5)
        # revision 2 is only proposed: revision 1 is still the one in force, so beta is not a role yet
        self.put('P1', self.delegate('c2', 'Việc cho beta, sớm', name='beta'), self.returned('c2', 'a2', 'Kết quả: Đã xong việc beta sớm.'))
        self.tick(5)
        self.owner_ok('P1', 2)
        self.tick(5)
        self.put('P1', self.delegate('c3', 'Việc cho beta, muộn', name='beta'), self.returned('c3', 'a3', 'Kết quả: Đã xong việc beta muộn.'))
        self.tick(5)
        self.put('P1', self.delegate('c4', 'Việc cho alpha, muộn', name='alpha'), self.returned('c4', 'a4', 'Kết quả: Đã xong việc alpha muộn.'))
        story = self.story()
        roles = [r for r in self.get(story, 'who') if r.get('kind') == 'role']
        self.assertEqual([r['to'] for r in roles], ['alpha', 'Vai 1', 'beta', 'Vai 2'], roles)
        # rounds run newest first: the round entries carry the same names, whatever the order of the rounds
        self.assertEqual(sorted(e['role'] for e in self.entries(story, 'delegation')), sorted(['alpha', 'Vai 1', 'beta', 'Vai 2']))

    # ---- MR soát bản 4: R2 R3 R1 ----
    def test_own_call_key_beats_shared_agent_key(self):
        """R2: two calls share an agent key; a late reply carries the id of the first call and the shared agent key: it belongs to the first call."""
        self.need()
        self.propose('P1', self.raw())
        self.owner_ok('P1', 1)
        self.freeze()
        self.tick(5)
        start_a = self.clock
        self.put('P1', self.exchanged('delegate', LEAD, {'role': 'subagent', 'name': 'Việc A'}, 'Soát phần một', ['claude:call:c1', 'claude:agent:ag'], 'Việc A', 'Agent'))
        self.tick(10)
        self.put('P1', self.exchanged('delegate', LEAD, {'role': 'subagent', 'name': 'Việc B'}, 'Soát phần hai', ['claude:call:c2', 'claude:agent:ag'], 'Việc B', 'Agent'))
        self.tick(10)
        end_b = self.clock
        self.put('P1', self.returned('c2', 'ag', 'Kết quả: Đã xong phần B.', label='Việc B'))
        self.tick(10)
        end_a = self.clock
        self.put('P1', self.returned('c1', 'ag', 'Kết quả: Đã xong phần A.', label='Việc A'))
        by_label, found = self.delegations_of(self.story())
        self.assertEqual(sorted(by_label), ['Việc A', 'Việc B'], found)
        a, b = by_label['Việc A'], by_label['Việc B']
        self.assertEqual((a['replies'], b['replies']), (1, 1), 'each call keeps the one reply that carries its own call id')
        self.near(a['start'], start_a, 'start of A')
        self.near(a['end'], end_a, 'end of A')
        self.near(b['end'], end_b, 'end of B')
        self.assertIn('Đã xong phần A', json.dumps(a['result'], ensure_ascii=False))
        self.assertIn('Đã xong phần B', json.dumps(b['result'], ensure_ascii=False))

    def test_result_line_returns_the_checked_nfc_text(self):
        """R3: a result line written with loose accents is checked as NFC and comes back as that same NFC text, never longer than 140."""
        rl = self.need(LINE_MODULE)
        nfc = 'Đã sửa xong trang ' + 'ế' * 120
        loose = unicodedata.normalize('NFD', nfc)
        self.assertGreater(len(loose), 140, 'the loose form is longer than the limit: the test would not bite otherwise')
        reply = 'Kết quả: ' + loose + '\nChi tiết bên dưới'
        for found in (rl.line(reply), rl.shown(reply)['text']):
            self.assertEqual(found, nfc)
            self.assertLessEqual(len(found), 140)
            self.assertEqual(found, unicodedata.normalize('NFC', found))
            self.assertTrue(rl.allowed(found), found)
        self.assertFalse(rl.shown(reply)['raw'])

    def test_check_kind_follows_the_revision_of_each_run(self):
        """R1: a milestone that changes its kind of check keeps the runs of the older revision in the place their own revision had."""
        self.need()
        self.propose('P1', self.raw([milestone('M1', BAD, max_repairs=3)]))
        self.owner_ok('P1', 1)
        self.go('P1', 'M1', 2)
        self.amend('P1', self.raw([milestone('M1', OK, verifier={'type': 'owner-manual', 'config': {}})]))
        self.owner_ok('P1', 2)
        story = self.story()
        old = self.round_of(story, 1)
        runs = [e for e in old['entries'] if e['kind'] == 'verdict']
        self.assertEqual((len(runs), sum(e['failures'] for e in runs), sum(e['runs'] for e in runs)), (1, 2, 2), old['entries'])
        self.assertEqual(old['failures'], 2)
        self.assertIn('trượt 2 lần', old['tags'])
        self.assertFalse([e for e in old['entries'] if e['kind'] == 'review'], 'a command run is not a review')
        self.assertEqual([(e['milestone'], e['failures'], e['revisions']) for e in self.get(story, 'earlier_failures')], [('M1', 2, [1])])
        row, = [r for r in self.get(story, 'who') if r.get('kind') == 'verdict']
        self.assertEqual(row['failures'], 2)


if __name__ == '__main__':
    unittest.main()
