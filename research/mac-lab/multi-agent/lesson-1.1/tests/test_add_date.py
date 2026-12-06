import copy
import unittest

from expense_book import logic


class AddExpenseDateTests(unittest.TestCase):
    def setUp(self):
        self.expenses = [
            {"date": "2025-01-10", "amount": 5000, "note": "an sang", "category": "food"}
        ]

    def assert_date_rejected(self, date, amount=1000):
        before = copy.deepcopy(self.expenses)
        with self.assertRaises(logic.DataError) as ctx:
            logic.add_expense(self.expenses, date, amount)
        self.assertEqual(str(ctx.exception), "Date must be YYYY-MM-DD.")
        self.assertEqual(self.expenses, before)

    def test_wrong_format_rejected(self):
        self.assert_date_rejected("15/01/2025")

    def test_nonexistent_date_rejected(self):
        self.assert_date_rejected("2025-02-29")

    def test_non_string_date_rejected(self):
        self.assert_date_rejected(None)

    def test_leap_day_accepted(self):
        entry = logic.add_expense(self.expenses, "2024-02-29", 1000)
        self.assertEqual(len(self.expenses), 2)
        self.assertIs(self.expenses[-1], entry)
        self.assertEqual(entry["date"], "2024-02-29")
        self.assertEqual(entry["amount"], 1000)

    def test_bad_date_and_bad_amount_reports_date(self):
        self.assert_date_rejected("15/01/2025", amount=0)
        self.assert_date_rejected("2025-02-29", amount=-5)

    def test_good_date_bad_amount_reports_amount(self):
        before = copy.deepcopy(self.expenses)
        with self.assertRaises(logic.DataError) as ctx:
            logic.add_expense(self.expenses, "2025-01-15", 0)
        self.assertEqual(str(ctx.exception), "Amount must be greater than 0.")
        self.assertEqual(self.expenses, before)


if __name__ == "__main__":
    unittest.main()
