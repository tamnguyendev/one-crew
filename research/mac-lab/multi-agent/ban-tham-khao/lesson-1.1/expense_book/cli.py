"""Command line: python -m expense_book [--data FILE] add|list|total ..."""
import argparse
import datetime
import sys

from . import logic, store


def _parser():
    p = argparse.ArgumentParser(prog="expense_book", description="Command-line expense book")
    p.add_argument("--data", default="expenses.json", help="JSON file that stores the data")
    sub = p.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add", help="add one expense")
    add.add_argument("--amount", type=int, required=True)
    add.add_argument("--date", default=datetime.date.today().isoformat())
    add.add_argument("--note", default="")

    sub.add_parser("list", help="list the expenses")
    sub.add_parser("total", help="total spending per month")
    return p


def main(argv=None):
    """Run one command; return the exit code (0 means success)."""
    args = _parser().parse_args(argv)
    expenses = store.load(args.data)
    try:
        if args.command == "add":
            e = logic.add_expense(expenses, args.date, args.amount, args.note)
            store.save(args.data, expenses)
            print(f"Added: {e['date']} {e['amount']} {e['note']}".rstrip())
        elif args.command == "list":
            for e in logic.list_expenses(expenses):
                print(f"{e['date']}  {e['amount']}  {e['note']}".rstrip())
        elif args.command == "total":
            for month, amount in logic.monthly_totals(expenses).items():
                print(f"{month}: {amount}")
    except logic.DataError as err:
        print(f"Error: {err}", file=sys.stderr)
        return 2
    return 0
