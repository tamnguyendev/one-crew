import os
import re
import tempfile
import unittest
from unittest import mock

from onecrew.v2 import cli, slack_turns


class SlackTurnsTest(unittest.TestCase):
    @unittest.skipIf(os.name != 'nt', 'only Windows treats these two spellings as the same folder')
    def test_same_ledger_other_spelling_same_key(self):
        with tempfile.TemporaryDirectory() as root:
            other = root.swapcase().replace('\\', '/')
            overview = {'projects': [{'tasks': [{'id': 't1', 'headline': 'Viec thu', 'last_update': {'at': None}, 'needs_user': [{'kind': 'approve', 'revision': 2, 'id': 't1'}]}]}]}
            with mock.patch('onecrew.v2.tracking.overview', return_value=overview):
                first = slack_turns.needs(root)
                second = slack_turns.needs(other)
            self.assertEqual(len(first), 1)
            self.assertEqual(len(second), 1)
            self.assertEqual(first[0]['key'], second[0]['key'])

    def test_help_names_on_and_status(self):
        lines = [line for line in cli.help_lines().splitlines() if line.strip().startswith('slack ')]
        self.assertEqual(len(lines), 1)
        words = set(re.split(r'[/\s]+', lines[0].split('(')[0]))
        for verb in ('token', 'setup', 'on', 'off', 'status', 'preview', 'forget'):
            self.assertIn(verb, words)


if __name__ == '__main__':
    unittest.main()
