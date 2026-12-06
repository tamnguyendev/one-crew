import argparse
import sys

from datetime import date

from . import export, logic, store
from .money import format_vnd


def main(argv=None):
    parser = argparse.ArgumentParser(prog="expense_book")
    parser.add_argument("--data", default="expenses.json")
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add", help="Thêm một khoản chi")
    add.add_argument("--amount", type=int, required=True)
    add.add_argument("--date", default=None)
    add.add_argument("--note", default="")
    add.add_argument("--category", default=None)
    list_cmd = commands.add_parser("list", help="Xem danh sách khoản chi")
    list_cmd.add_argument("--category", default=None)
    export_cmd = commands.add_parser("export", help="Xuất khoản chi ra CSV")
    export_cmd.add_argument("--out", required=True)
    export_cmd.add_argument("--category", default=None)
    commands.add_parser("total", help="Tính tổng chi tiêu theo tháng")
    args = parser.parse_args(argv)

    if args.command == "add":
        expenses = store.load(args.data)
        try:
            day = date.today().isoformat() if args.date is None else args.date
            entry = logic.add_expense(
                expenses, day, args.amount,
                args.note, args.category,
            )
        except logic.DataError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 2
        store.save(args.data, expenses)
        print(f"Đã lưu: {args.amount} đồng | {args.note} | {entry['category']}")
        return 0
    elif args.command == "list":
        expenses = store.load(args.data)
        for entry in logic.list_expenses(expenses, args.category):
            print(f"{entry['date']}  {format_vnd(entry['amount'])}  [{logic.get_category(entry)}]  {entry['note']}")
        return 0
    elif args.command == "export":
        expenses = logic.list_expenses(store.load(args.data), args.category)
        count = export.export_csv(expenses, args.out)
        print(f"Exported {count} expenses to {args.out}")
        return 0
    elif args.command == "total":
        expenses = store.load(args.data)
        for month, amount in logic.monthly_totals(expenses).items():
            print(f"{month}: {format_vnd(amount)}")
        return 0
