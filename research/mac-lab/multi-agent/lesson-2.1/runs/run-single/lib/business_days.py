"""Business-day helpers (Monday-Friday, ignoring public holidays)."""

from datetime import date, timedelta


def is_business_day(day: date) -> bool:
    """Return True for Monday through Friday."""
    return day.weekday() < 5


def count_business_days(start: date, end: date) -> int:
    """Count business days from start through end, inclusive."""
    if end < start:
        raise ValueError("end must not be earlier than start")
    return sum(
        is_business_day(start + timedelta(days=i))
        for i in range((end - start).days + 1)
    )


def add_business_days(day: date, n: int) -> date:
    """Move forward by n business days; n == 0 returns day unchanged."""
    if n < 0:
        raise ValueError("n must not be negative")
    while n > 0:
        day += timedelta(days=1)
        if is_business_day(day):
            n -= 1
    return day
