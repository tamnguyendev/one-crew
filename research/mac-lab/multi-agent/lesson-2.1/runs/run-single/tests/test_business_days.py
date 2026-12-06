import unittest
from datetime import date

from lib.business_days import add_business_days, count_business_days, is_business_day


class TestBusinessDays(unittest.TestCase):
    def test_is_business_day(self):
        self.assertFalse(is_business_day(date(2026, 11, 28)))
        self.assertFalse(is_business_day(date(2026, 11, 29)))
        self.assertTrue(is_business_day(date(2026, 11, 27)))

    def test_count(self):
        self.assertEqual(count_business_days(date(2026, 11, 27), date(2026, 11, 30)), 2)
        self.assertEqual(count_business_days(date(2026, 11, 30), date(2026, 12, 6)), 5)
        self.assertEqual(count_business_days(date(2026, 11, 28), date(2026, 11, 28)), 0)

    def test_count_error(self):
        with self.assertRaises(ValueError):
            count_business_days(date(2026, 12, 2), date(2026, 12, 1))

    def test_add(self):
        self.assertEqual(add_business_days(date(2026, 11, 27), 1), date(2026, 11, 30))
        self.assertEqual(add_business_days(date(2026, 11, 28), 1), date(2026, 11, 30))
        self.assertEqual(add_business_days(date(2026, 11, 28), 0), date(2026, 11, 28))
        self.assertEqual(add_business_days(date(2026, 11, 30), 5), date(2026, 12, 7))

    def test_add_error(self):
        with self.assertRaises(ValueError):
            add_business_days(date(2026, 11, 27), -1)


if __name__ == "__main__":
    unittest.main()
