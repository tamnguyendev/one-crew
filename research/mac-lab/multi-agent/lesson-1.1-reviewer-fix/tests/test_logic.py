import unittest

from expense_book.logic import monthly_totals


class TestMonthlyTotals(unittest.TestCase):
    def test_groups_expenses_by_month(self):
        expenses = [
            {"date": "2026-12-02", "amount": 35000, "note": "Cơm trưa"},
            {"date": "2026-12-02", "amount": 25000, "note": "Cà phê"},
            {"date": "2027-01-01", "amount": 10000, "note": "Gửi xe"},
        ]

        result = monthly_totals(expenses)

        self.assertEqual(result, {"2026-12": 60000, "2027-01": 10000})