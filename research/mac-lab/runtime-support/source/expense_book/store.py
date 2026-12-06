import json
from pathlib import Path


def load(path):
    file = Path(path)
    if not file.exists():
        return []

    with file.open(encoding="utf-8") as f:
        return json.load(f)


def save(path, expenses):
    with Path(path).open("w", encoding="utf-8") as f:
        json.dump(expenses, f, ensure_ascii=False, indent=2)
