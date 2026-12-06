import argparse

from datetime import date

from . import logic, store

def main():
    parser = argparse.ArgumentParser(prog="expense_book")
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add", help="Thêm một khoản chi")
    add.add_argument("--amount", type=int, required=True)
    add.add_argument("--note", default="")
    add.add_argument("--category", default=None)
    list_cmd = commands.add_parser("list", help="Xem danh sách khoản chi")
    list_cmd.add_argument("--category", default=None)
    commands.add_parser("total", help="Tính tổng chi tiêu theo tháng")
    args = parser.parse_args()

    if args.command == "add":
        expenses = store.load("expenses.json")
        entry = {
            "date": date.today().isoformat(),
            "amount": args.amount,
            "note": args.note,
            "category": logic.normalize_category(args.category),
        }
        expenses.append(entry)
        store.save("expenses.json", expenses)
        print(f"Đã lưu: {args.amount} đồng | {args.note} | {entry['category']}")
    elif args.command == "list":
        expenses = store.load("expenses.json")
        for entry in logic.list_expenses(expenses, args.category):
            print(f"{entry['date']}  {entry['amount']}  {entry['note']}  {logic.get_category(entry)}")
    elif args.command == "total":
        expenses = store.load("expenses.json")
        for month, amount in logic.monthly_totals(expenses).items():
            print(f"{month}: {amount}")