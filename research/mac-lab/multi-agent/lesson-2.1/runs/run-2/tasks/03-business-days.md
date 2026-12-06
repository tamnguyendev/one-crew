# Task 03: Business days

Implement the following functions in `lib/business_days.py` using
`datetime.date`. Include a module docstring. Write unit tests in
`tests/test_business_days.py` using Python's `unittest`.

## Required behavior

- `is_business_day(day: date) -> bool` returns True for Monday through
  Friday and False for Saturday and Sunday. Ignore public holidays.
- `count_business_days(start: date, end: date) -> int` counts business
  days from start through end, including both dates.
  Raise `ValueError` if end is earlier than start.
- `add_business_days(day: date, n: int) -> date` moves forward by n
  business days. Each step advances to the next business day.
  For n = 0, return the original date, including on weekends.
  Raise `ValueError` for n < 0.

## Examples

| Call | Expected result |
|---|---|
| `is_business_day(date(2026, 11, 28))` | `False` |
| `count_business_days(date(2026, 11, 27), date(2026, 11, 30))` | `2` |
| `count_business_days(date(2026, 11, 30), date(2026, 12, 6))` | `5` |
| `add_business_days(date(2026, 11, 27), 1)` | `date(2026, 11, 30)` |
| `add_business_days(date(2026, 11, 28), 1)` | `date(2026, 11, 30)` |
| `add_business_days(date(2026, 11, 28), 0)` | `date(2026, 11, 28)` |

Edit only `lib/business_days.py` and `tests/test_business_days.py`.