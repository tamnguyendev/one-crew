# Task 03: business days (Monday to Friday, excluding Saturday and Sunday)

Write the module `lib/business_days.py` (with a module docstring at the top) and the test `tests/test_business_days.py` (unittest).
Use `datetime.date`. Do not consider public holidays.

Required interface:

- `is_business_day(day: date) -> bool`: True if the day is Monday to Friday.
- `count_business_days(start: date, end: date) -> int`: the number of business days from `start` to `end`, counting BOTH ends.
  If `end < start`, raise `ValueError`.
- `add_business_days(day: date, n: int) -> date`: the date after moving forward `n` business days from `day` (n >= 0).
  `n = 0` returns `day` itself (even if `day` is on a weekend). Each step jumps to the next business day.
  `n < 0` raises `ValueError`.

Examples: 2026-11-30 is a Monday. `count_business_days(date(2026,11,30), date(2026,12,6))` is 5;
`add_business_days(date(2026,11,27), 1)` (a Friday) is `date(2026,11,30)`; `add_business_days(date(2026,11,28), 1)` (a Saturday) is `date(2026,11,30)`.

Edit only the two files above.
