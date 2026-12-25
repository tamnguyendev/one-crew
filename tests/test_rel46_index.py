"""REL46: the tree a reviewer is shown (`command.tracked_tree`) sees a same-size change made in the same clock tick as the index write. The times are set by
hand: the index and the file it lists carry one modification time, so Git must read the content. A copy of the index with a new time loses that."""
import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

from onecrew.v2.verifiers import command


class Rel46RacyIndex(unittest.TestCase):
    def test_a_same_size_change_at_the_time_of_the_index_write_is_in_the_tracked_tree(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
            repo = Path(temp).resolve() / 'repo'
            repo.mkdir()

            def git(*args):
                return subprocess.run(['git', '-C', str(repo), *args], check=True, capture_output=True, stdin=subprocess.DEVNULL).stdout

            git('init', '-q')
            for key, value in (('core.autocrlf', 'false'), ('core.trustctime', 'false'), ('user.name', 't'), ('user.email', 't@t.invalid')):
                git('config', key, value)
            moment = (int(time.time()) - 100) * 1_000_000_000
            (repo / 'a.txt').write_bytes(b'one\n')
            os.utime(repo / 'a.txt', ns=(moment, moment))
            git('add', 'a.txt')
            git('commit', '-qm', 'one')
            with open(repo / 'a.txt', 'r+b') as same_file:
                same_file.write(b'two\n')
            os.utime(repo / 'a.txt', ns=(moment, moment))
            os.utime(repo / '.git' / 'index', ns=(moment, moment))
            tree = command.tracked_tree(repo)
            self.assertEqual(git('cat-file', 'blob', tree + ':a.txt'), b'two\n')


if __name__ == '__main__':
    unittest.main()
