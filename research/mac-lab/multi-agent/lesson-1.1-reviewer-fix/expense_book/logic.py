DEFAULT_CATEGORY = "other"


def normalize_category(category):
    if category is None:
        return DEFAULT_CATEGORY
    category = category.strip().lower()
    return category or DEFAULT_CATEGORY


def get_category(entry):
    return normalize_category(entry.get("category"))


def list_expenses(expenses, category=None):
    if category is not None:
        wanted = normalize_category(category)
        expenses = [e for e in expenses if e.get("category", DEFAULT_CATEGORY) == wanted]
    return sorted(expenses, key=lambda entry: entry["date"])


def monthly_totals(expenses):
    totals = {}
    for entry in expenses:
        month = entry["date"][:7]
        totals[month] = totals.get(month, 0) + entry["amount"]
    return dict(sorted(totals.items()))