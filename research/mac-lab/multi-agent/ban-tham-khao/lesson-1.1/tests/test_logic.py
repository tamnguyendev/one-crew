import unittest

from expense_book import logic


class AddExpense(unittest.TestCase):
    def test_add_and_list_by_date(self):
        expenses = []
        logic.add_expense(expenses, "2025-02-01", 30000, "coffee")
        logic.add_expense(expenses, "2025-01-15", 50000, "noodles")
        self.assertEqual([e["date"] for e in logic.list_expenses(expenses)], ["2025-01-15", "2025-02-01"])

    def test_bad_date_raises(self):
        with self.assertRaises(logic.DataError):
            logic.add_expense([], "15/01/2025", 1000)


class MonthlyTotals(unittest.TestCase):
    def test_sum_by_month(self):
        expenses = []
        logic.add_expense(expenses, "2025-01-05", 10000)
        logic.add_expense(expenses, "2025-01-20", 25000)
        logic.add_expense(expenses, "2025-02-02", 7000)
        self.assertEqual(logic.monthly_totals(expenses), {"2025-01": 35000, "2025-02": 7000})


if __name__ == "__main__":
    unittest.main()
