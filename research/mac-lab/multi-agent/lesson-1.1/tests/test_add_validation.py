import copy
import json
import tempfile
import unittest
from pathlib import Path

from expense_book import logic
from tests.test_category import run_cli

MSG = "Amount must be greater than 0."
OLD = {"date": "2026-01-01", "amount": 10, "note": "x", "category": "food"}


class TestAddExpense(unittest.TestCase):
    def test_rejects_non_positive(self):
        for amount in (0, -5000):
            with self.subTest(amount=amount):
                expenses = [dict(OLD)]
                before = copy.deepcopy(expenses)
                with self.assertRaises(logic.DataError) as ctx:
                    logic.add_expense(expenses, "2026-02-01", amount)
                self.assertEqual(str(ctx.exception), MSG)
                self.assertEqual(len(expenses), 1)
                self.assertEqual(expenses, before)

    def test_accepts_one_and_normalizes(self):
        expenses = [dict(OLD)]
        entry = logic.add_expense(expenses, "2026-02-01", 1, "n", " Food ")
        self.assertIs(expenses[-1], entry)
        self.assertEqual(len(expenses), 2)
        self.assertEqual(entry["amount"], 1)
        self.assertEqual(entry["category"], "food")

    def test_default_and_none_category_is_other(self):
        expenses = []
        self.assertEqual(logic.add_expense(expenses, "2026-02-01", 1)["category"], "other")
        self.assertEqual(
            logic.add_expense(expenses, "2026-02-01", 1, category=None)["category"], "other")


class TestCliAddValidation(unittest.TestCase):
    def test_negative_without_file(self):
        with tempfile.TemporaryDirectory() as d:
            r = run_cli(d, "add", "--amount=-5000")
            self.assertEqual(r.returncode, 2)
            self.assertEqual(r.stdout, "")
            self.assertEqual(r.stderr, "Error: " + MSG + "\n")
            self.assertFalse((Path(d) / "expenses.json").exists())

    def test_zero_keeps_existing_file_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "expenses.json"
            f.write_bytes(json.dumps([OLD]).encode("utf-8"))
            before = f.read_bytes()
            r = run_cli(d, "add", "--amount", "0")
            self.assertEqual(r.returncode, 2)
            self.assertEqual(r.stdout, "")
            self.assertEqual(r.stderr, "Error: " + MSG + "\n")
            self.assertEqual(f.read_bytes(), before)

    def test_amount_one_succeeds(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "expenses.json"
            f.write_text(json.dumps([OLD]), encoding="utf-8")
            r = run_cli(d, "add", "--amount", "1")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(len(json.loads(f.read_text(encoding="utf-8"))), 2)
