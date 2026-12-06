import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from expense_book.logic import get_category, normalize_category

ROOT = Path(__file__).resolve().parent.parent


def run_cli(cwd, *args):
    env = dict(os.environ, PYTHONPATH=str(ROOT))
    return subprocess.run(
        [sys.executable, "-m", "expense_book", *args],
        cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8",
    )


class TestNormalizeCategory(unittest.TestCase):
    def test_strips_and_lowercases(self):
        self.assertEqual(normalize_category(" Food "), "food")

    def test_missing_is_other(self):
        self.assertEqual(normalize_category(None), "other")

    def test_legacy_entry_without_category_is_other(self):
        self.assertEqual(get_category({"date": "2026-01-01", "amount": 1, "note": ""}), "other")


class TestCliCategory(unittest.TestCase):
    def test_add_with_category_normalized(self):
        with tempfile.TemporaryDirectory() as d:
            r = run_cli(d, "add", "--amount", "100", "--category", " Food ")
            self.assertEqual(r.returncode, 0, r.stderr)
            data = json.loads((Path(d) / "expenses.json").read_text(encoding="utf-8"))
            self.assertEqual(data[0]["category"], "food")

    def test_add_without_category_is_other(self):
        with tempfile.TemporaryDirectory() as d:
            r = run_cli(d, "add", "--amount", "100")
            self.assertEqual(r.returncode, 0, r.stderr)
            data = json.loads((Path(d) / "expenses.json").read_text(encoding="utf-8"))
            self.assertEqual(data[0]["category"], "other")

    def test_list_legacy_record_shows_other(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "expenses.json").write_text(
                json.dumps([{"date": "2026-01-01", "amount": 5, "note": "cu"}]),
                encoding="utf-8",
            )
            r = run_cli(d, "list")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("other", r.stdout)
