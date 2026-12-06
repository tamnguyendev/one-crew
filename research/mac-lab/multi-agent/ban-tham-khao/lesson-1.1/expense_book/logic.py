"""The calculation part of the expense book: no printing, no file access."""
import datetime


class DataError(ValueError):
    """The user entered invalid data."""


def add_expense(expenses, date, amount, note=""):
    """Append one expense to `expenses` (in place) and return the new entry."""
    try:
        datetime.date.fromisoformat(date)
    except ValueError:
        raise DataError("Date must be YYYY-MM-DD.")
    entry = {"date": date, "amount": int(amount), "note": note}
    expenses.append(entry)
    return entry


def list_expenses(expenses):
    """Return the expenses, oldest date first."""
    return sorted(expenses, key=lambda e: e["date"])


def monthly_totals(expenses):
    """Return a dict {"YYYY-MM": total amount}."""
    totals = {}
    for e in expenses:
        month = e["date"][:7]
        totals[month] = totals.get(month, 0) + e["amount"]
    return dict(sorted(totals.items()))
