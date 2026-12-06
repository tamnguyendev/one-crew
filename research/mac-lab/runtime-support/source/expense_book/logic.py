import re
from datetime import date as _date

DEFAULT_CATEGORY = "other"
DATE_ERROR = "Date must be YYYY-MM-DD."
_DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


class DataError(Exception):
    pass


def normalize_category(category):
    if category is None:
        return DEFAULT_CATEGORY
    category = category.strip().lower()
    return category or DEFAULT_CATEGORY


def validate_date(text):
    """Return text as YYYY-MM-DD if it is a real calendar date, else raise DataError."""
    if not isinstance(text, str) or not _DATE_RE.fullmatch(text):
        raise DataError(DATE_ERROR)
    try:
        return _date.fromisoformat(text).isoformat()
    except ValueError:
        raise DataError(DATE_ERROR) from None


def add_expense(expenses, date, amount, note="", category="other"):
    date = validate_date(date)
    if amount <= 0:
        raise DataError("Amount must be greater than 0.")
    entry = {
        "date": date,
        "amount": amount,
        "note": note,
        "category": normalize_category(category),
    }
    expenses.append(entry)
    return entry


def get_category(entry):
    return normalize_category(entry.get("category"))


def list_expenses(expenses, category=None):
    if category is not None:
        wanted = normalize_category(category)
        expenses = [e for e in expenses if get_category(e) == wanted]
    return sorted(expenses, key=lambda entry: entry["date"])


def monthly_totals(expenses):
    totals = {}
    for entry in expenses:
        month = entry["date"][:7]
        totals[month] = totals.get(month, 0) + entry["amount"]
    return dict(sorted(totals.items()))