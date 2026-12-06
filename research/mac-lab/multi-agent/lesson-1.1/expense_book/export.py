import csv

from . import logic

HEADER = ["date", "amount", "category", "note"]


def export_csv(expenses, path):
    """Ghi các khoản chi (đã lọc) ra CSV, sắp từ cũ đến mới. Trả về số khoản đã ghi."""
    rows = logic.list_expenses(expenses)
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(HEADER)
        for e in rows:
            writer.writerow([e["date"], int(e["amount"]), logic.get_category(e), e.get("note", "")])
    return len(rows)
