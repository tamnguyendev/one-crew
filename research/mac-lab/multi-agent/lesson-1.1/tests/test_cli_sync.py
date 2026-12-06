import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

from expense_book import cli

ROOT = Path(__file__).resolve().parent.parent
DATE_ERR = "Error: Date must be YYYY-MM-DD.\n"
AMOUNT_ERR = "Error: Amount must be greater than 0.\n"

A = [{"date": "2026-01-10", "amount": 1000, "note": "a", "category": "food"}]
B = [{"date": "2026-03-05", "amount": 2000, "note": "b", "category": "taxi"},
     {"date": "2026-03-01", "amount": 500, "note": "legacy"}]
DEFAULT = [{"date": "2025-12-25", "amount": 777, "note": "d", "category": "gift"}]


def call(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main(list(argv))
    return code, out.getvalue(), err.getvalue()


class CliSyncTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.a = self.dir / "a.json"
        self.b = self.dir / "b.json"
        self.default = self.dir / "expenses.json"
        self.a.write_text(json.dumps(A), encoding="utf-8")
        self.b.write_text(json.dumps(B), encoding="utf-8")
        self.default.write_text(json.dumps(DEFAULT), encoding="utf-8")

    def snap(self):
        return {p.name: p.read_bytes() for p in (self.a, self.b, self.default)}

    def test_return_codes_success(self):
        out = self.dir / "o.csv"
        for argv in (
            ["--data", str(self.a), "add", "--amount", "5", "--date", "2026-01-15"],
            ["--data", str(self.a), "list"],
            ["--data", str(self.a), "total"],
            ["--data", str(self.a), "export", "--out", str(out)],
        ):
            with self.subTest(argv=argv):
                code, _, err = call(*argv)
                self.assertIs(type(code), int)
                self.assertEqual(code, 0)
                self.assertEqual(err, "")

    def test_return_code_2_on_bad_input(self):
        before = self.snap()
        code, out, err = call("--data", str(self.a), "add", "--amount", "5", "--date", "yesterday")
        self.assertEqual((code, out, err), (2, "", DATE_ERR))
        code, out, err = call("--data", str(self.a), "add", "--amount", "0")
        self.assertEqual((code, out, err), (2, "", AMOUNT_ERR))
        self.assertEqual(before, self.snap())

    def test_list_total_use_data_file(self):
        before = self.snap()
        _, out, _ = call("--data", str(self.b), "list")
        self.assertIn("legacy", out)
        self.assertNotIn("[food]", out)
        self.assertNotIn("gift", out)
        self.assertLess(out.index("2026-03-01"), out.index("2026-03-05"))
        self.assertIn("[other]", out)
        _, out, _ = call("--data", str(self.a), "total")
        self.assertTrue(out.startswith("2026-01:"))
        self.assertNotIn("2026-03", out)
        _, out, _ = call("--data", str(self.b), "total")
        self.assertTrue(out.startswith("2026-03:"))
        self.assertEqual(before, self.snap())

    def test_default_file_used_without_data(self):
        cwd = os.getcwd()
        os.chdir(self.dir)
        self.addCleanup(os.chdir, cwd)
        code, out, _ = call("list")
        self.assertEqual(code, 0)
        self.assertIn("gift", out)
        self.assertNotIn("food", out)

    def test_add_uses_data_file_only(self):
        before = self.snap()
        code, _, _ = call("--data", str(self.b), "add", "--amount", "9",
                          "--date", "2026-01-15", "--category", " Fun ")
        self.assertEqual(code, 0)
        after = self.snap()
        self.assertEqual(after["a.json"], before["a.json"])
        self.assertEqual(after["expenses.json"], before["expenses.json"])
        data = json.loads(self.b.read_text(encoding="utf-8"))
        self.assertEqual(len(data), 3)
        self.assertEqual(data[-1], {"date": "2026-01-15", "amount": 9, "note": "", "category": "fun"})

    def test_add_defaults_to_today(self):
        today = date.today().isoformat()
        code, _, _ = call("--data", str(self.a), "add", "--amount", "7")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(self.a.read_text(encoding="utf-8"))[-1]["date"], today)

    def test_export_uses_data_file(self):
        before = self.snap()
        out = self.dir / "out.csv"
        code, stdout, _ = call("--data", str(self.b), "export", "--out", str(out))
        self.assertEqual(code, 0)
        self.assertEqual(stdout, f"Exported 2 expenses to {out}\n")
        lines = out.read_text(encoding="utf-8").splitlines()
        self.assertEqual(lines[0], "date,amount,category,note")
        self.assertEqual(lines[1:], ["2026-03-01,500,other,legacy", "2026-03-05,2000,taxi,b"])
        self.assertEqual(before, self.snap())

    def test_invalid_dates_rejected_unchanged(self):
        before = self.snap()
        for bad in ("yesterday", "2026-02-30", "2026-1-5", "20260105",
                    "2026-01-15\n", "", "２０２６-01-15", "2026-13-01"):
            with self.subTest(bad=bad):
                code, out, err = call("--data", str(self.a), "add", "--amount", "5", "--date", bad)
                self.assertEqual((code, out, err), (2, "", DATE_ERR))
                self.assertEqual(before, self.snap())

    def test_invalid_date_does_not_create_file(self):
        new = self.dir / "new.json"
        code, out, err = call("--data", str(new), "add", "--amount", "5", "--date", "yesterday")
        self.assertEqual((code, out, err), (2, "", DATE_ERR))
        self.assertFalse(new.exists())

    def test_bad_amount_does_not_create_file(self):
        new = self.dir / "new.json"
        code, out, err = call("--data", str(new), "add", "--amount", "-1")
        self.assertEqual((code, out, err), (2, "", AMOUNT_ERR))
        self.assertFalse(new.exists())

    def test_both_bad_reports_date_first(self):
        code, out, err = call("--data", str(self.a), "add", "--amount", "0", "--date", "x")
        self.assertEqual((code, out, err), (2, "", DATE_ERR))

    def test_module_with_data_subprocess(self):
        env = dict(os.environ, PYTHONPATH=str(ROOT))

        def run(*args):
            return subprocess.run([sys.executable, "-m", "expense_book", *args],
                                  cwd=self.dir, env=env, capture_output=True,
                                  text=True, encoding="utf-8")
        r = run("--data", str(self.a), "add", "--amount", "5", "--date", "2026-02-02")
        self.assertEqual(r.returncode, 0)
        r = run("--data", str(self.a), "list")
        self.assertEqual(r.returncode, 0)
        self.assertIn("2026-02-02", r.stdout)
        before = self.snap()
        r = run("--data", str(self.a), "add", "--amount", "5", "--date", "yesterday")
        self.assertEqual((r.returncode, r.stdout, r.stderr), (2, "", DATE_ERR))
        self.assertEqual(self.default.read_bytes(), before["expenses.json"])
        self.assertEqual(self.a.read_bytes(), before["a.json"])


if __name__ == "__main__":
    unittest.main()
