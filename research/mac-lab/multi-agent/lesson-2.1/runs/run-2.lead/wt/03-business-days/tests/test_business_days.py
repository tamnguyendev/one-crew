"""Unit tests for lib.business_days."""

import unittest
from datetime import date

from lib.business_days import (
    add_business_days,
    count_business_days,
    is_business_day,
)


class IsBusinessDayTests(unittest.TestCase):
    def test_weekdays(self):
        for d in range(23, 28):
            self.assertTrue(is_business_day(date(2026, 11, d)))

    def test_weekend(self):
        self.assertFalse(is_business_day(date(2026, 11, 28)))
        self.assertFalse(is_business_day(date(2026, 11, 29)))


class CountBusinessDaysTests(unittest.TestCase):
    def test_across_weekend(self):
        self.assertEqual(count_business_days(date(2026, 11, 27), date(2026, 11, 30)), 2)

    def test_full_week(self):
        self.assertEqual(count_business_days(date(2026, 11, 30), date(2026, 12, 6)), 5)

    def test_same_day(self):
        self.assertEqual(count_business_days(date(2026, 11, 30), date(2026, 11, 30)), 1)
        self.assertEqual(count_business_days(date(2026, 11, 28), date(2026, 11, 28)), 0)

    def test_matches_brute_force(self):
        from datetime import timedelta
        start = date(2026, 11, 25)
        for length in range(0, 30):
            end = start + timedelta(days=length)
            expected = sum(
                is_business_day(start + timedelta(days=i)) for i in range(length + 1)
            )
            self.assertEqual(count_business_days(start, end), expected)

    def test_end_before_start(self):
        with self.assertRaises(ValueError):
            count_business_days(date(2026, 12, 1), date(2026, 11, 30))


class AddBusinessDaysTests(unittest.TestCase):
    def test_friday_plus_one(self):
        self.assertEqual(add_business_days(date(2026, 11, 27), 1), date(2026, 11, 30))

    def test_saturday_plus_one(self):
        self.assertEqual(add_business_days(date(2026, 11, 28), 1), date(2026, 11, 30))

    def test_zero_on_weekend(self):
        self.assertEqual(add_business_days(date(2026, 11, 28), 0), date(2026, 11, 28))

    def test_multiple_weeks(self):
        self.assertEqual(add_business_days(date(2026, 11, 30), 10), date(2026, 12, 14))

    def test_negative(self):
        with self.assertRaises(ValueError):
            add_business_days(date(2026, 11, 30), -1)


if __name__ == "__main__":
    unittest.main()
