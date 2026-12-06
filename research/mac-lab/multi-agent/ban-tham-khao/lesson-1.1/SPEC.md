# Expense book: requirements (written by the owner)

A command-line expense book in plain Python (no extra libraries). The code lives in the `expense_book/` package and the tests in `tests/`.
The five tasks below are related (they all touch `logic.py` and `cli.py`); do them in order 1 -> 5. Function names, parameter names
and printed text are fixed; keep them exactly.

Each expense is a dict `{"date", "amount", "note", ...}`. Try it: `python -m expense_book --data expenses.json list`.

## Task 1. Categories
- Each expense gets an extra key `"category"`: a string, stripped of surrounding whitespace and lowercased; default `"other"`.
- `logic.add_expense(expenses, date, amount, note="", category="other")`.
- CLI: `add` takes an extra `--category` (default `other`).
- Old expenses in the JSON file that lack this key count as `"other"` (read it with `e.get("category", "other")`).

## Task 2. Filter by category
- `logic.list_expenses(expenses, category=None)`: with a `category`, return only the expenses in that category (compared after
  stripping whitespace and lowercasing); without one, return everything as before.
- CLI: `list` takes `--category`.

## Task 3. CSV export
- New file `expense_book/export.py`, function `export_csv(expenses, path)`: write UTF-8, first line `date,amount,category,note`,
  one line per expense, oldest date first, amount as a raw integer (no dots). Use the `csv` module and
  open the file with `newline=""`.
- CLI: new command `export --out FILE` (`--out` is required; also takes `--category` to filter). On success print
  `Exported N expenses to FILE` and return code 0.

## Task 4. VND amounts with dot thousands separators
- New file `expense_book/money.py`, function `format_vnd(amount) -> str`: `1234567` -> `"1.234.567 VND"`, `999` -> `"999 VND"`,
  `0` -> `"0 VND"` (a plain space, then `VND`).
- The `list` command prints each line as `{date}  {formatted amount}  [{category}]  {note}` (two spaces between the parts).
- The `total` command prints each line as `{YYYY-MM}: {formatted amount}`.
- The CSV file (task 3) keeps raw numbers.

## Task 5. Reject non-positive amounts
- `logic.add_expense` raises `DataError("Amount must be greater than 0.")` when `amount <= 0`; in that case nothing is added to `expenses`.
- CLI: print `Error: Amount must be greater than 0.` to stderr, return code 2, and do not write the data file.

## Done when
- Every task has tests in `tests/`, the whole `python -m unittest` run is green, and no existing test is edited or deleted (only added to).
