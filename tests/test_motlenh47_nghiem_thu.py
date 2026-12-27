"""MOTLENH47, owner group. Skipped in an AI session: a verdict run or the owner runs this file.

The fixture commits the deny rule into the sample project, as init would have written it."""
import json
import os
import unittest
from unittest import mock

from onecrew.ledger import LedgerError
from onecrew.v2 import plan as plans
from onecrew.v2 import findings, install, ownership, release, verdict
from tests.test_motlenh47_so_ban import INTERNAL, VISIBLE, sample, without_internal_review_rule
from tests.v2_fixture import Fixture

WORDS = 'toi da xem va nghiem thu ban nay'


# asked once, before any fixture runs; a graded check carries neither sign, so the file runs there
AI_SESSION = any(name in os.environ for name in ('CLAUDECODE', *ownership.AI_MARKERS)) or ownership.declared_ai_actor()


@unittest.skipIf(AI_SESSION, 'owner verbs of a sample ledger: not run inside an AI session; `verdict run` or the owner runs this file')
class OneSentence(Fixture):
    def setUp(self):
        super().setUp()
        quiet = without_internal_review_rule(); quiet.start(); self.addCleanup(quiet.stop)
        (self.root / '.claude').mkdir()
        (self.root / '.claude' / 'settings.json').write_text(json.dumps({'permissions': {'deny': install.RELEASE_DENY}}), encoding='utf-8')
        self.git('add', '-f', '.claude/settings.json')
        self.git('commit', '-q', '-m', 'rules')

    def build(self, shown='Tính năng W1 bạn vừa thử.', run_w2=True):
        sha, tree = self.git('rev-parse', 'HEAD'), self.tree()
        for name, gate in (('W1', VISIBLE), ('W2', INTERNAL)):
            self.approved(name, sample(gate))
            if name == 'W1' or run_w2: verdict.run(self.ledger, name, 'M1', self.root)
        first = {'plan': 'W1', 'commit': sha, 'tree': tree, 'need': 'accepted'}
        if shown: first['shown_in_trial'] = shown
        block = {'version': '1', 'trial_milestone': 'M2',
                 'works': [first, {'plan': 'W2', 'commit': sha, 'tree': tree, 'need': 'accepted'}]}
        self.approved('REL', sample(VISIBLE, block))
        verdict.run(self.ledger, 'REL', 'M1', self.root)
        return tree

    def go(self, tree, pin=None):
        pin = pin or release.status(self.ledger, 'REL', tree)['status_sha']
        return release.accept_release(self.ledger, 'REL', 'owner', WORDS, tree, pin)

    def accepted(self):
        return {name: self.kinds(name).count('plan.accepted') for name in ('W1', 'W2', 'REL')}

    def refused(self, tree, pattern, pin=None):
        with self.assertRaisesRegex(LedgerError, pattern):
            self.go(tree, pin)
        self.assertEqual(self.accepted(), {'W1': 0, 'W2': 0, 'REL': 0})
        self.assertNotIn('milestone.passed', [k for k, p in self.events('REL') if p.get('milestone') == 'M2'])

    def test_one_command_accepts_all_and_again_writes_nothing(self):
        tree = self.build()
        got = self.go(tree)
        self.assertEqual((got['release_accepted'], got['not_done']), ('REL', []))
        self.assertEqual(self.accepted(), {'W1': 1, 'W2': 1, 'REL': 1})
        self.assertIn('không có gì để xem', '\n'.join(got['listed']))
        before = {name: self.kinds(name) for name in ('W1', 'W2', 'REL')}
        self.assertEqual(self.go(tree)['not_done'], [])
        self.assertEqual({name: self.kinds(name) for name in ('W1', 'W2', 'REL')}, before)

    def test_stops_at_first_failure_and_goes_on_next_time(self):
        tree = self.build()
        real = plans.accept

        def breaks(ledger, name, *args, **kw):
            if name == 'REL': raise LedgerError('sổ bận')
            return real(ledger, name, *args, **kw)

        with mock.patch.object(plans, 'accept', breaks):
            got = self.go(tree)
        self.assertTrue(got['not_done'])
        self.assertIsNone(got['release_accepted'])
        self.assertEqual(self.accepted()['REL'], 0)
        self.assertEqual(self.go(tree)['not_done'], [])
        self.assertEqual(self.accepted(), {'W1': 1, 'W2': 1, 'REL': 1})

    def test_visible_work_not_shown_stops_everything(self):
        self.refused(self.build(shown=None), 'chưa cho bạn xem')

    def test_work_not_ready_writes_nothing(self):
        self.refused(self.build(run_w2=False), 'W2')

    def test_other_tree_than_tried_is_refused(self):
        tree = self.build()
        (self.root / 'a.txt').write_text('two\n')
        self.git('commit', '-q', '-am', 'later')
        self.assertNotEqual(self.tree(), tree)
        self.refused(self.tree(), 'Cannot accept the release')

    def test_accepted_meanwhile_on_another_tree_stops(self):
        tree = self.build()
        old = release.status(self.ledger, 'REL', tree)
        (self.root / 'a.txt').write_text('two\n')
        self.git('commit', '-q', '-am', 'later')
        verdict.run(self.ledger, 'W1', 'M1', self.root)
        verdict.record(self.ledger, 'W1', 'M2', 'pass', 'owner', None, self.tree(), b'seen', WORDS)
        plans.accept(self.ledger, 'W1', 'owner', WORDS, self.tree())
        old['pages'] = []                  # the page step would stop first (the tree moved) and W1 would never be looked at
        with mock.patch.object(release, 'status', lambda *args: old):
            got = self.go(tree, old['status_sha'])
        self.assertIsNone(got['release_accepted'])
        self.assertIn('Stopped at: nghiệm thu W1', got['error'])
        self.assertEqual(self.accepted()['REL'], 0)

    def test_open_finding_stops_before_the_first_write(self):
        tree = self.build()
        with mock.patch.object(findings, 'list_findings', lambda ledger, name, **kw: [{'id': 'F1'}] if name == 'REL' else []):
            self.refused(tree, 'F1')

    def test_project_without_the_rule_is_refused(self):
        tree = self.build()
        (self.root / '.claude' / 'settings.json').write_text('{}', encoding='utf-8')
        pin = release.status(self.ledger, 'REL', tree)['status_sha']
        self.refused(tree, 'onecrew init', pin=pin)

    def test_another_status_sha_is_refused(self):
        self.refused(self.build(), 'status-sha', pin='0' * 64)


if __name__ == '__main__':
    unittest.main()
