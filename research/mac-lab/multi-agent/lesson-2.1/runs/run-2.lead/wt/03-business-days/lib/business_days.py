"""Business day helpers based on datetime.date.

Business days are Monday through Friday. Public holidays are ignored.
"""

from datetime import date, timedelta


def is_business_day(day: date) -> bool:
    """Return True if day is Monday through Friday."""
    return day.weekday() < 5


def count_business_days(start: date, end: date) -> int:
    """Count business days from start through end, inclusive.

    Raises ValueError if end is earlier than start.
    """
    if end < start:
        raise ValueError("end must not be earlier than start")
    total_days = (end - start).days + 1
    full_weeks, extra = divmod(total_days, 7)
    count = full_weeks * 5
    first = start.weekday()
    for i in range(extra):
        if (first + i) % 7 < 5:
            count += 1
    return count


def add_business_days(day: date, n: int) -> date:
    """Move forward by n business days.

    For n == 0 the original date is returned, even on a weekend.
    Raises ValueError if n < 0.
    """
    if n < 0:
        raise ValueError("n must not be negative")
    current = day
    remaining = n
    while remaining > 0:
        current += timedelta(days=1)
        if is_business_day(current):
            remaining -= 1
    return current
