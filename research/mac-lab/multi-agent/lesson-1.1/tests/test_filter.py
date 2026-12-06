import json
import tempfile
import unittest
from pathlib import Path

from expense_book.logic import list_expenses
from tests.test_category import run_cli

DATA = [
    {"date": "2026-03-05", "amount": 30, "note": "bus", "category": "transport"},
    {"date": "2026-01-10", "amount": 10, "note": "old", },
    {"date": "2026-02-01", "amount": 20, "note": "lunch", "category": "food"},
    {"date": "2026-04-01", "amount": 40, "note": "misc", "category": "other"},
    {"date": "2026-01-02", "amount": 50, "note": "pho", "category": "food"},
]


class TestListExpenses(unittest.TestCase):
    def test_no_category_returns_all_sorted(self):
        result = list_expenses(DATA)
        self.assertEqual(len(result), 5)
        self.assertEqual([e["date"] for e in result],
                         ["2026-01-02", "2026-01-10", "2026-02-01", "2026-03-05", "2026-04-01"])

    def test_filter_normalizes(self):
        result = list_expenses(DATA, " FOOD ")
        self.assertEqual([e["note"] for e in result], ["pho", "lunch"])

    def test_filter_other_includes_legacy(self):
        result = list_expenses(DATA, "other")
        self.assertEqual([e["note"] for e in result], ["old", "misc"])

    def test_no_match_is_empty(self):
        self.assertEqual(list_expenses(DATA, "nothing"), [])


class TestCliList(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        (Path(self.tmp.name) / "expenses.json").write_text(
            json.dumps(DATA), encoding="utf-8")

    def test_list_all(self):
        r = run_cli(self.tmp.name, "list")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.splitlines(), [
            "2026-01-02  50 VND  [food]  pho",
            "2026-01-10  10 VND  [other]  old",
            "2026-02-01  20 VND  [food]  lunch",
            "2026-03-05  30 VND  [transport]  bus",
            "2026-04-01  40 VND  [other]  misc",
        ])

    def test_list_other(self):
        r = run_cli(self.tmp.name, "list", "--category", "other")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.splitlines(), [
            "2026-01-10  10 VND  [other]  old",
            "2026-04-01  40 VND  [other]  misc",
        ])

    def test_list_unknown_category(self):
        r = run_cli(self.tmp.name, "list", "--category", "nope")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, "")


if __name__ == "__main__":
    unittest.main()
