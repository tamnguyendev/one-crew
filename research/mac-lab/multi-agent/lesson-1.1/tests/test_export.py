import csv
import json
import tempfile
import unittest
from pathlib import Path

from expense_book.export import export_csv
from tests.test_category import run_cli

DATA = [
    {"date": "2026-03-05", "amount": 50000, "note": "Cơm trưa, trà đá", "category": "food"},
    {"date": "2026-01-10", "amount": 20000, "note": "cũ"},
    {"date": "2026-02-01", "amount": 35000, "note": "taxi", "category": "transport"},
    {"date": "2026-01-02", "amount": 15000, "note": "phở", "category": " Food "},
    {"date": "2026-04-01", "amount": 99000, "note": "khác", "category": "other"},
]
HEADER = ["date", "amount", "category", "note"]
ALL = [
    ["2026-01-02", "15000", "food", "phở"],
    ["2026-01-10", "20000", "other", "cũ"],
    ["2026-02-01", "35000", "transport", "taxi"],
    ["2026-03-05", "50000", "food", "Cơm trưa, trà đá"],
    ["2026-04-01", "99000", "other", "khác"],
]
FOOD = [ALL[0], ALL[3]]
OTHER = [ALL[1], ALL[4]]


def read_rows(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.reader(f))


class TestExportCsv(unittest.TestCase):
    def test_direct(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "o.csv"
            n = export_csv(DATA, out)
            self.assertEqual(n, 5)
            self.assertEqual(read_rows(out), [HEADER] + ALL)

    def test_empty_has_header(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "o.csv"
            self.assertEqual(export_csv([], out), 0)
            self.assertEqual(read_rows(out), [HEADER])


class TestCliExport(unittest.TestCase):
    def check(self, extra, expected):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "expenses.json").write_text(json.dumps(DATA), encoding="utf-8")
            r = run_cli(d, "export", "--out", "out.csv", *extra)
            self.assertEqual(r.returncode, 0, r.stderr)
            rows = read_rows(Path(d) / "out.csv")
            self.assertEqual(rows, [HEADER] + expected)
            self.assertEqual(r.stdout.strip(), f"Exported {len(rows) - 1} expenses to out.csv")
            self.assertEqual(len(rows) - 1, len(expected))

    def test_all(self):
        self.check([], ALL)

    def test_food_filter(self):
        self.check(["--category", " FOOD "], FOOD)

    def test_other_filter_includes_legacy(self):
        self.check(["--category", "other"], OTHER)

    def test_no_match(self):
        self.check(["--category", "xyz"], [])

    def test_missing_out_fails(self):
        with tempfile.TemporaryDirectory() as d:
            r = run_cli(d, "export")
            self.assertNotEqual(r.returncode, 0)


if __name__ == "__main__":
    unittest.main()
