import csv
import json
import tempfile
import unittest
from pathlib import Path

from expense_book.money import format_vnd
from tests.test_category import run_cli

DATA = [
    {"date": "2026-02-01", "amount": 2000, "note": "b", "category": "food"},
    {"date": "2026-01-10", "amount": 1234567, "note": "a", "category": "Food"},
    {"date": "2026-01-20", "amount": 500, "note": "old"},
]


class TestFormatVnd(unittest.TestCase):
    def test_values(self):
        self.assertEqual(format_vnd(0), "0 VND")
        self.assertEqual(format_vnd(999), "999 VND")
        self.assertEqual(format_vnd(1000), "1.000 VND")
        self.assertEqual(format_vnd(1234567), "1.234.567 VND")


class TestCliMoney(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "expenses.json"
        self.path.write_text(json.dumps(DATA), encoding="utf-8")

    def test_total(self):
        r = run_cli(self.tmp.name, "total")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.splitlines(), [
            "2026-01: 1.235.067 VND",
            "2026-02: 2.000 VND",
        ])

    def test_list_format(self):
        r = run_cli(self.tmp.name, "list")
        self.assertEqual(r.stdout.splitlines(), [
            "2026-01-10  1.234.567 VND  [food]  a",
            "2026-01-20  500 VND  [other]  old",
            "2026-02-01  2.000 VND  [food]  b",
        ])
        r = run_cli(self.tmp.name, "list", "--category", "food")
        self.assertEqual(r.stdout.splitlines(), [
            "2026-01-10  1.234.567 VND  [food]  a",
            "2026-02-01  2.000 VND  [food]  b",
        ])

    def test_json_and_csv_stay_raw_integers(self):
        r = run_cli(self.tmp.name, "add", "--amount", "1234567", "--note", "n")
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(data[-1]["amount"], 1234567)
        self.assertIsInstance(data[-1]["amount"], int)
        r = run_cli(self.tmp.name, "export", "--out", "o.csv")
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(Path(self.tmp.name) / "o.csv", encoding="utf-8", newline="") as f:
            rows = list(csv.reader(f))
        self.assertEqual(rows[0], ["date", "amount", "category", "note"])
        self.assertIn("1234567", [row[1] for row in rows[1:]])
        self.assertNotIn("VND", "".join(c for row in rows for c in row))


if __name__ == "__main__":
    unittest.main()
