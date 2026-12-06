import contextlib
import io
import os
import tempfile
import unittest

from expense_book import cli


def run(path, *argv):
    """Run cli.main and return (exit code, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main(["--data", path, *argv])
    return code, out.getvalue(), err.getvalue()


class Cli(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "d.json")

    def tearDown(self):
        self.tmp.cleanup()

    def test_add_then_list(self):
        code, _, _ = run(self.path, "add", "--amount", "50000", "--date", "2025-01-05", "--note", "noodles")
        self.assertEqual(code, 0)
        code, out, _ = run(self.path, "list")
        self.assertEqual(code, 0)
        self.assertIn("2025-01-05", out)
        self.assertIn("noodles", out)

    def test_total_shows_month(self):
        run(self.path, "add", "--amount", "10000", "--date", "2025-03-01")
        run(self.path, "add", "--amount", "5000", "--date", "2025-03-09")
        _, out, _ = run(self.path, "total")
        self.assertIn("2025-03", out)

    def test_bad_date_exit_code_2(self):
        code, _, err = run(self.path, "add", "--amount", "1000", "--date", "yesterday")
        self.assertEqual(code, 2)
        self.assertIn("Error", err)


if __name__ == "__main__":
    unittest.main()
