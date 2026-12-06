# Lesson 1.1 · Build an expense book with a lead, an executor, and a reviewer

Start with an empty Git repository and build a small Python CLI. Then use one Claude Code session to guide five changes to the same application. You are the project owner: write the requirements, watch the lead delegate each change, and check the result yourself before moving on.

| Starting point | Where to go |
|---|---|
| Empty folder | [Initialize the repository](#1-initialize-the-repository) and [build the first version](#2-build-the-first-version) |
| Working `add`, `list`, and `total` | [Set up the three roles](#3-set-up-the-three-roles) |
| Both subagents are available | [Work through the tasks](#4-work-through-the-tasks) |
| CLI compatibility is complete | [Validate dates in Python](#validate-dates), then [run final acceptance](#final-acceptance) |
| Completed reference checkout | [Run final acceptance](#final-acceptance) |

The commands use Bash or Zsh on macOS. Keep **terminal A** for Git, Python, and the shell variables in this guide. In step 3, open **terminal B** in the same practice repository for Claude Code. Paste the blocks marked **Send to the lead** at its `❯` prompt.

## 1. Initialize the repository

To open Terminal on a Mac, press Command+Space, type `Terminal`, and press Return. Copy the contents of a code block without its fence. `pwd` prints your current directory and `cd` changes it. For multiline commands, a `>` or `heredoc>` prompt means the shell is waiting for the remaining lines. Press Ctrl+C to cancel an incomplete command.

**First-session checkpoint:** finish steps 1 and 2, add two expenses, see a monthly total of `60000`, and pass your first test. The application uses the Python standard library. You will need Claude Code at step 3. A **commit** records a version of your work in Git. A **test** runs an operation and compares its result with an expectation.

Check your tools in terminal A:

```bash
git --version
python3 --version
claude --version
```

| Expected result | If you need to install it |
|---|---|
| Git 2.28 or later | Install Git, reopen Terminal, and check again. [Git for macOS](https://git-scm.com/downloads/mac) |
| Python 3.11 or later | Install Python 3 for macOS, then check `python3 --version`. [Python for macOS](https://www.python.org/downloads/macos/) |
| A Claude Code version | Follow the macOS setup instructions. When you first launch `claude` in step 3, sign in with an account that has access. [Claude Code setup](https://code.claude.com/docs/en/setup) |

**Get the course materials.** `COURSE` points to the starter and external tests. `PRACTICE` will hold the project you build. If you already have the course checkout, skip the clone and adjust the `COURSE` path below.

```bash
mkdir -p "$HOME/workspace/onetech"
git clone https://github.com/tamnguyendev/sample-multi-agent.git "$HOME/workspace/onetech/sample-multi-agent"
```

```bash
COURSE="$HOME/workspace/onetech/sample-multi-agent/1-single-session"
ls "$COURSE/starter/tests/test_logic.py" "$COURSE/hidden-checks/run_hidden.py"
```

Both files should appear. If you need access to the course repository, use the copy supplied by your instructor and point `COURSE` at its `1-single-session` directory. The commit hashes later in the guide belong to the reference run. Your own commits will have different hashes.

Create a fresh working directory in terminal A. If the directory already exists, choose another name for a new run, or return to your existing practice project.

```bash
mkdir -p "$HOME/workspace/onetech/study/multi-agent"
PRACTICE="$HOME/workspace/onetech/study/multi-agent/lesson-1.1-practice"
mkdir "$PRACTICE" && cd "$PRACTICE" && git init -b main
pwd
git status
```

Continue once `pwd` matches `PRACTICE` and Git reports `On branch main` and `No commits yet`. If `mkdir` failed, check your location before writing files. Create the ignore rules and the first specification. The closing `SPEC` delimiter must appear on a line by itself.

```bash
printf '__pycache__/\n*.pyc\nexpenses.json\n' > .gitignore
cat > SPEC.md <<'SPEC'
# Expense book

## Initial version

- add writes the date, integer amount, and note to expenses.json.
- list displays expenses from oldest to newest.
- total groups expenses by month and prints each sum.

## Task 1: Categories

- add accepts the optional --category flag.
- Trim surrounding whitespace and lowercase the category before saving.
- When the flag is omitted, store the category as "other".
- When reading an existing row without the category key, treat it as "other".

For example, --category " Food " stores "food".
SPEC
git status --short
git add .gitignore SPEC.md
git diff --cached --stat
git commit -m "Specify the initial expense book"
git status --short
```

If the commit reports `Author identity unknown`, set your name and email in this practice repository, then retry the commit. Replace the example identity below with your own.

```bash
git config user.name "Your Name"
git config user.email "you@example.com"
git commit -m "Specify the initial expense book"
```

Before staging, Git shows `?? .gitignore` and `?? SPEC.md`. The staged summary lists two files. After the commit, `git status --short` should have no output. You wrote the specification first because you already know the desired behavior. Step 3 will give the team its working instructions in `CLAUDE.md`.

## 2. Build the first version

From the practice directory, create the package and run its smallest possible entry point.

```bash
mkdir expense_book tests
touch expense_book/__init__.py tests/__init__.py
printf 'print("Expense book")\n' > expense_book/__main__.py
python3 -m expense_book
```

Seeing `Expense book` confirms that Python found the package and executed `__main__.py`. Work through 2a–2d in order. For each Python block, open the named file in `nano`, paste the code, then press Ctrl+O, Return, and Ctrl+X to save and exit.

### 2a. Parse a command

Run `nano expense_book/cli.py` and enter the short parser below. To replace a short file later, use Ctrl+K to cut the old lines before pasting. `add_parser("add")` registers the subcommand. `type=int` converts the amount from text to an integer, and `required=True` makes a missing amount an error.

```python
import argparse


def main():
    parser = argparse.ArgumentParser(prog="expense_book")
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("add")
    add.add_argument("--amount", type=int, required=True)
    add.add_argument("--note", default="")
    args = parser.parse_args()
    print(f"Received: {args.amount} VND | {args.note}")
```

Replace the greeting in `expense_book/__main__.py` with the following entry point.

```python
from .cli import main

main()
```

```bash
python3 -m expense_book add --amount 35000 --note "Lunch"
python3 -m expense_book add --note "Lunch"
echo "$?"
```

The first command prints `Received: 35000 VND | Lunch`. The second reports the missing `--amount`. Run `echo "$?"` immediately afterward to see exit code `2`. At this stage the command only parses input. Step 2c will connect it to storage.

### 2b. Read and write the ledger

**File: `expense_book/store.py`**

```python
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
```

Returning an empty list from `load` lets the first expense be added before a file exists. `save` writes the list as UTF-8 JSON. Try a write and a read in a temporary directory:

```bash
python3 - <<'PYTHON'
from pathlib import Path
from tempfile import TemporaryDirectory
from expense_book import store

with TemporaryDirectory() as folder:
    path = Path(folder) / "ledger.json"
    print(store.load(path))
    store.save(path, [{"date": "2026-01-05", "amount": 35000, "note": "Lunch"}])
    print(store.load(path)[0]["note"])
PYTHON
```

Expect `[]`, then `Lunch`. The next two functions operate on the list in memory. Dates written as `YYYY-MM-DD` sort chronologically as strings, and their first seven characters identify the month.

**File: `expense_book/logic.py`**

```python
def list_expenses(expenses):
    return sorted(expenses, key=lambda entry: entry["date"])

def monthly_totals(expenses):
    totals = {}
    for entry in expenses:
        month = entry["date"][:7]
        totals[month] = totals.get(month, 0) + entry["amount"]
    return dict(sorted(totals.items()))
```

### 2c. Connect the CLI to storage

Replace the contents of `expense_book/cli.py` with the version below. Follow a single `add` call: parse the amount, load existing rows, append one row in memory, then save the list. The next `list` call reads that file back. Loading the existing rows before appending keeps the first expense when you add the second.

**File: `expense_book/cli.py`**

```python
import argparse

from datetime import date

from . import logic, store

def main():
    parser = argparse.ArgumentParser(prog="expense_book")
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add", help="Add an expense")
    add.add_argument("--amount", type=int, required=True)
    add.add_argument("--note", default="")
    commands.add_parser("list", help="List expenses")
    commands.add_parser("total", help="Total expenses by month")
    args = parser.parse_args()

    if args.command == "add":
        expenses = store.load("expenses.json")
        entry = {
            "date": date.today().isoformat(),
            "amount": args.amount,
            "note": args.note,
        }
        expenses.append(entry)
        store.save("expenses.json", expenses)
        print(f"Saved: {args.amount} VND | {args.note}")
    elif args.command == "list":
        expenses = store.load("expenses.json")
        for entry in logic.list_expenses(expenses):
            print(f"{entry['date']}  {entry['amount']}  {entry['note']}")
    elif args.command == "total":
        expenses = store.load("expenses.json")
        for month, amount in logic.monthly_totals(expenses).items():
            print(f"{month}: {amount}")
```

### 2d. Write the first test

Two expenses in one month and a third in another catch two different mistakes: counting only the last expense and combining all months into one. This test calls the function with an in-memory list, so it can run before there is a ledger file.

**File: `tests/test_logic.py`**

```python
import unittest

from expense_book.logic import monthly_totals


class TestMonthlyTotals(unittest.TestCase):
    def test_groups_expenses_by_month(self):
        expenses = [
            {"date": "2026-12-02", "amount": 35000, "note": "Lunch"},
            {"date": "2026-12-02", "amount": 25000, "note": "Coffee"},
            {"date": "2027-01-01", "amount": 10000, "note": "Parking"},
        ]

        result = monthly_totals(expenses)

        self.assertEqual(result, {"2026-12": 60000, "2027-01": 10000})
```

Try the whole flow on your new ledger:

```bash
python3 -m expense_book add --amount 35000 --note "Lunch"
python3 -m expense_book add --amount 25000 --note "Coffee"
cat expenses.json
python3 -m expense_book list
python3 -m expense_book total
python3 -m unittest discover -v
git status --short
```

**Checkpoint:** the JSON has two rows with integer amounts, `list` prints two rows, the monthly total is `60000`, one test passes, and Git ignores `expenses.json`. Repeating both `add` commands will append another pair. Trace the write through `__main__ → cli → store.load → append → store.save`. For `total`, the CLI reads the same file and passes the rows to `logic.monthly_totals`.

```bash
git add expense_book tests
git commit -m "Build the initial expense book and its first test"
```

**You can pause here.** Record the path from `pwd` and the commit from `git log -1 --oneline`. To resume, return to that path and run `python3 -m unittest discover -v`. Once your test passes, continue with the agents.

## 3. Set up the three roles

The lead is the Claude Code session you talk to. Each subagent is defined by a Markdown file with a YAML header between two `---` lines. The body gives the agent its instructions. In terminal A, create the following files in the practice repository.

```bash
mkdir -p .claude/agents
cat > CLAUDE.md <<'ROLE'
# Lead instructions

You lead this expense-book project. Read SPEC.md and carry out only the
task requested by the owner. Delegate all code and test edits to executor.

1. Give executor the complete task, earlier requirements that still apply,
   and the test command. Add tests for new behavior and preserve existing tests.
2. Give reviewer the same requirements and ask for PASS or a reproducible FIX.
3. Send each in-scope FIX to executor, then request a new review.
4. After PASS, run python3 -m unittest discover -v yourself.
5. When the tests pass, inspect the diff, commit this task, and report the result.
ROLE

cat > .claude/agents/executor.md <<'ROLE'
---
name: executor
description: Implement one task assigned by the lead, write tests, and report results.
tools: Read, Edit, Write, Glob, Grep, Bash
model: sonnet
---

Read the brief and the relevant files in expense_book/ and tests/.
Implement the requested behavior and add tests. Preserve existing tests
except for changes expressly authorized by the owner in SPEC.md.
If an existing test conflicts with the brief, report CONFLICT to the lead
with the reason and await the owner's decision.
Run python3 -m unittest discover -v and report changed files, the test
count and result, and open questions. Edit only expense_book/ and tests/.
The lead owns the commit.
ROLE

cat > .claude/agents/reviewer.md <<'ROLE'
---
name: reviewer
description: Check executor's changes against the original task and report PASS or FIX.
tools: Read, Grep, Glob, Bash
model: haiku
---

Read the original requirements supplied by the lead.
1. Inspect git status --short and git diff. Read new files marked ??.
   For staged changes, inspect git diff --cached.
2. Compare each requirement to the code and tests, including earlier
   behavior the task must preserve.
3. Run python3 -m unittest discover -v and record the result.
4. Leave project files intact. Use Bash for Git inspection and tests,
   including CLI checks using temporary data. The lead owns the commit.

Return PASS with the requirements checked and the test result, or FIX
with the file and line, violated requirement, reproduction, and expected result.
ROLE

cat CLAUDE.md .claude/agents/{executor,reviewer}.md
git add CLAUDE.md .claude/agents
git commit -m "Define lead, executor, and reviewer roles"
pwd
```

In terminal B, use `cd` with the path printed in A, then run `claude`. Shell variables from A are local to that shell. Enter `/agents` and look for both `executor` and `reviewer` in the project group. If either is missing, check `ls -a .claude/agents`, the filenames, and the YAML delimiters. Reopen Claude Code from the practice directory. Press Esc to leave the menu.

| Role | What you should see in a completed round |
|---|---|
| Project owner (you) | A task and its expected outcome in the spec. You decide how to resolve a conflict between a new requirement and an existing test. |
| Lead | Gives both agents the original brief, waits for review, runs the full suite, inspects the changes, and commits. |
| Executor | Changes code and tests, runs the tests, and reports the changed files. Raises `CONFLICT` if a requirement contradicts an existing test. |
| Reviewer | Reads the requirements, the diff, and new files. Checks the change on temporary data and returns `PASS` or a reproducible `FIX`. |

Open the reviewer definition: `name` is how the lead calls it, `description` explains when to use it, `tools` lists its available tools, and `model` selects its model. The body restricts Bash to inspection and tests. You can inspect the session trace to confirm how the reviewer actually used it.

For Task 2, watch the lead pass on both the filtering requirement and the rule for legacy data from Task 1. The executor changes the shared working tree. The reviewer then reads that version and chooses its own test data. On `FIX`, the lead passes the failing case back to the executor and requests another review. After `PASS`, the lead runs the tests itself and commits.

## 4. Work through the tasks

Task 1 is already in your spec. First set up the temporary ledger below, then work on one task at a time:

1. **A, before delegation:** append the current task to the spec and commit its requirements. You already did this for Task 1.
2. **B:** send that task's prompt to the lead. Wait for the reviewer verdict, test count, and commit hash.
3. **A, after the commit:** run the manual check and compare its output. For a mismatch, give the lead the command, actual result, and expected result.

These are checkpoints from the reference run. Counts may differ when several cases are combined in one test or split into separate tests.

| Round | Spec commit | Implementation commit | Passing tests |
|---|---|---|---:|
| Initial application | `ee471b1` | `608259c` | 1 |
| 1. Categories | In initial spec | `63563ab` | 7 |
| 2. Filtering | `78c1108` | `cda0bfb` | 14 |
| 3. CSV export | `72f014b` | `d2b49a6` | 21 |
| 4. VND display | `872eaf1` | `e00c30a` | 25 |
| 5. Positive amounts | `82b8547` | `fd89c81` | 31 |
| CLI compatibility | `d3e5fad` | `004ce71` | 43 |
| Date validation in Python | `e3bc98c` | `91dba68` | 49 |

[Categories](#task-1) · [Filtering](#task-2) · [CSV](#task-3) · [VND](#task-4) · [Positive amounts](#task-5) · [CLI compatibility](#cli-compatibility) · [Date validation](#validate-dates)

### Set up a temporary ledger

Run the next block once in A from your practice repository. After opening a new terminal, return to the repository and run the whole block again. The `book` helper runs your package from a temporary working directory. This works even before the CLI supports `--data`. The `reset_sample` helper restores four known rows for each check.

```bash
APP_ROOT="$PWD"
SAMPLE_DIR="$(mktemp -d)"
book() (cd "$SAMPLE_DIR" && PYTHONPATH="$APP_ROOT" python3 -m expense_book "$@")
reset_sample() {
  cat > "$SAMPLE_DIR/expenses.json" <<'JSON'
[
  {"date":"2026-02-02","amount":25000,"category":"other","note":"Misc"},
  {"date":"2026-01-08","amount":5000,"note":"Old ticket"},
  {"date":"2026-01-05","amount":35000,"category":"food","note":"Café lunch, iced tea"},
  {"date":"2026-01-06","amount":10000,"category":"transport","note":"Bus"}
]
JSON
}
```

Each round has a prompt for terminal B and commands to run in A after the lead commits. From Task 2 onward, the spec blocks use `>>` to append requirements. Run each block once. When resuming a session, check whether the heading is already in `SPEC.md` before appending.

<a id="task-1"></a>

### Task 1 · Record a category and read legacy expenses

A new expense added without `--category` should store `"category": "other"`. An existing row from an earlier version may lack the key entirely. Listing that row should still show its category as `other`. The first case tests a write and the second tests a read.

**Send to the lead**

```text
Complete Task 1 only, following SPEC.md and CLAUDE.md. Give executor the
code and tests for " Food ", a new expense without --category, and a legacy
row missing the key. Give reviewer the same three cases. Inspect the JSON
after add and identify the legacy row in list output. On FIX, send it back
and review again. After PASS, run all tests, inspect the diff, commit, and
report the hash.
```

**Try it in A**

```bash
reset_sample
book add --amount 9000 --category " Food " --note "Sandwich"
book add --amount 7000 --note "New expense"
python3 - "$SAMPLE_DIR/expenses.json" <<'PYTHON'
import json, sys
from pathlib import Path

rows = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
for row in rows[-2:]:
    print(row["note"], row["category"])
PYTHON
book list
```

Expect the two Python output lines `Sandwich food` and `New expense other`. In the listing, find the line that contains both `Old ticket` and `other`. Searching for `other` anywhere in stdout would also match the explicitly categorized `Misc` row.

<a id="task-2"></a>

### Task 2 · Filter and sort by date

**Append the requirements in A**

```bash
cat >> SPEC.md <<'SPEC'

## Task 2: Filter by category

- list accepts --category.
- logic.list_expenses(expenses, category=None) returns all rows when no filter is given.
- Trim whitespace and lowercase the category when comparing. " FOOD " matches "food".
- Filtering for "other" includes legacy rows missing the category field.
- Return rows from oldest to newest. An unmatched category prints no lines and exits successfully.
SPEC
git diff -- SPEC.md
git add SPEC.md
git commit -m "Specify Task 2: Filter by category"
```

**Send to the lead**

```text
Complete Task 2 under SPEC.md and CLAUDE.md. Ask executor to implement
the filter and its tests. Name the full-line CLI tests test_list_all and
test_list_other in tests/test_filter.py for the Task 4 display change.
Give reviewer the original requirements. With one out-of-order dataset,
check list, filters for " FOOD " and "other", and an absent category.
Remind both agents that legacy rows count as "other". On FIX, repair and
review again. After PASS, run all tests, inspect the diff, commit, and report the hash.
```

**Try it in A.** Reset the ledger to its four original rows.

```bash
reset_sample
book list
book list --category " FOOD "
book list --category other
book list --category absent > "$SAMPLE_DIR/empty.txt"
echo "$?"
wc -c < "$SAMPLE_DIR/empty.txt"
```

| Command | Expected notes in order |
|---|---|
| `list` | Café lunch, iced tea → Bus → Old ticket → Misc |
| Filter `" FOOD "` | Café lunch, iced tea |
| Filter `other` | Old ticket → Misc |
| Filter `absent` | Both final checks print `0`: the exit code and the number of bytes in stdout. |

**Example of a FIX:** Suppose the reviewer sees only `Misc` when filtering for `other`. It can report: “On the four-row sample, `list --category other` returned one row. Expected two; `Old ticket` is missing.” The lead gives that command and data to the executor. After the fix, the reviewer repeats both the full list and the filter to verify that both still include the legacy row.

<a id="task-3"></a>

### Task 3 · Export CSV and read it back

**Append the requirements in A**

```bash
cat >> SPEC.md <<'SPEC'

## Task 3: CSV export

- Add export --out FILE. Require --out. An optional --category applies the same filter as list.
- Implement export_csv(expenses, path) in expense_book/export.py using Python's csv module.
  Open the file with encoding="utf-8" and newline="".
- Write date,amount,category,note as the header. Write one row per expense, oldest first.
  Write the raw integer amount (for example 35000) and use "other" for missing categories.
- Write the header even when no expenses match.
- On success print exactly "Exported N expenses to FILE" and return 0.
  N is the number of data rows actually exported after filtering.
SPEC
git diff -- SPEC.md
git add SPEC.md
git commit -m "Specify Task 3: CSV export"
```

**Send to the lead**

```text
Complete Task 3 following SPEC.md and CLAUDE.md. Give executor the export
and its tests. Give reviewer the same requirements. Read each file back
with csv.reader and compare its header, individual cells, date order, and
row count with N. Check all rows, " FOOD ", "other", no match, and missing
--out. Include a note containing "Café lunch, iced tea" and a legacy row.
On FIX, repair and review again. After PASS, run all tests, inspect the diff,
commit, and report the hash.
```

**Try it in A**

```bash
reset_sample
book export --out all.csv
book export --out food.csv --category " FOOD "
book export --out other.csv --category other
book export --out none.csv --category absent
book export
echo "$?"
python3 - "$SAMPLE_DIR" <<'PYTHON'
import csv, sys
from pathlib import Path

for name in ("all", "food", "other", "none"):
    with (Path(sys.argv[1]) / f"{name}.csv").open(encoding="utf-8", newline="") as f:
        header, *rows = csv.reader(f)
    print(name, header, len(rows))
    for row in rows:
        print(row)
PYTHON
```

Expect **4, 1, 2, and 0** data rows respectively. Every file has the header `date,amount,category,note`. The row in `food.csv` must contain four cells, with the entire note `Café lunch, iced tea` in the last cell. Reading with `csv.reader` respects the quoted comma. Calling `export` without `--out` prints usage and exits with code 2.

<a id="task-4"></a>

### Task 4 · Display amounts in VND

**Owner decision.** Two Task 2 tests check complete output lines. Once the display changes from `35000` to `35.000 VND`, their expected strings must change too. The owner identifies those two tests in the spec before delegation. If you used different test names, update the decision below to match them.

**Append the requirements in A**

```bash
cat >> SPEC.md <<'SPEC'

## Task 4: VND display

- Create expense_book/money.py with format_vnd(amount) -> str. Separate thousands
  with dots and add one space before VND. Check 0 VND, 999 VND, 1.000 VND,
  and 1.234.567 VND for 0, 999, 1000, and 1234567.
- list and list --category print "{date}  {formatted amount}  [{category}]  {note}".
  Use exactly two spaces between fields.
- total prints "{YYYY-MM}: {formatted amount}" per month.
- Apply display formatting to list and total. Keep integer amounts in JSON and raw amounts in CSV.

Owner decision: for Task 4 only, executor may update expected output strings in
test_list_all and test_list_other in tests/test_filter.py. Preserve the complete
line comparisons, the expected records, and their order. Preserve all other existing tests.
SPEC
git diff -- SPEC.md
git add SPEC.md
git commit -m "Specify Task 4: VND display"
```

**Send to the lead**

```text
Complete Task 4 following SPEC.md and CLAUDE.md. Quote the owner's decision
at the end of Task 4 verbatim to executor and reviewer. Have executor check
format_vnd for 0, 999, 1000, and 1234567. Have reviewer compare list, filtered
list, total, JSON, and the CSV amount on the same dataset. Inspect the two
authorized test diffs for full-line comparisons and original row order.
On FIX, repair and review again. After PASS, run all tests, inspect the diff,
commit, and report the hash.
```

**Try it in A**

```bash
reset_sample
python3 -c 'from expense_book.money import format_vnd; print([format_vnd(n) for n in (0, 999, 1000, 1234567)])'
book list
book list --category other
book total
book export --out amount.csv --category food
python3 - "$SAMPLE_DIR/amount.csv" <<'PYTHON'
import csv, sys
with open(sys.argv[1], encoding="utf-8", newline="") as f:
    print(next(csv.DictReader(f))["amount"])
PYTHON
git show HEAD -- tests/test_filter.py
```

Compare the first line of `list` and both monthly totals with the output below. There are two spaces between fields in `list`. Filtering for `other` still returns two rows. Reading the CSV amount prints `35000`. In the diff, verify that the authorized edits affect only the two expected strings or lists of strings, and that both tests still compare the full ordered output.

```text
2026-01-05  35.000 VND  [food]  Café lunch, iced tea

2026-01: 50.000 VND
2026-02: 25.000 VND
```

<a id="task-5"></a>

### Task 5 · Reject an invalid amount before saving

**Append the requirements in A**

```bash
cat >> SPEC.md <<'SPEC'

## Task 5: Reject nonpositive amounts

- Move the add operation into logic.add_expense(expenses, date, amount, note="", category="other").
  On success, append the record and return that record. Preserve category normalization.
- For amount <= 0, raise logic.DataError("Amount must be greater than 0.").
  Preserve the entire input list.
- Have add call that function. For an invalid amount, print exactly
  "Error: Amount must be greater than 0." to stderr, leave stdout empty, and exit with 2.
- Leave an absent ledger absent and preserve an existing file byte for byte.
- add --amount 1 exits with 0 and adds exactly one record.
SPEC
git diff -- SPEC.md
git add SPEC.md
git commit -m "Specify Task 5: Reject nonpositive amounts"
```

**Send to the lead**

```text
Complete Task 5 following SPEC.md and CLAUDE.md. Have executor call the
logic function with 0, -5000, and 1 on a list that already has a record.
Reviewer should run the real CLI on temporary data: negative amount with
no file, zero with an existing compact JSON file, then a valid amount of 1.
Check exit code, stdout, stderr, exact file bytes, and row count separately.
On FIX, repair and review again. After PASS, run all tests, inspect the diff,
commit, and report the hash.
```

**Try it in A.** Start in a fresh temporary directory to cover the missing-file case. Run these in a normal interactive shell. The invalid commands should exit with code 2. Read `$?` immediately after each one.

```bash
SAMPLE_DIR="$(mktemp -d)"
book add --amount -5000 > "$SAMPLE_DIR/out" 2> "$SAMPLE_DIR/err"
echo "$?"
wc -c < "$SAMPLE_DIR/out"
cat "$SAMPLE_DIR/err"
test ! -e "$SAMPLE_DIR/expenses.json" && echo "Ledger was not created"

printf '%s' '[{"date":"2026-01-05","amount":10,"note":"old"}]' > "$SAMPLE_DIR/expenses.json"
cp "$SAMPLE_DIR/expenses.json" "$SAMPLE_DIR/before.json"
book add --amount 0 > "$SAMPLE_DIR/out" 2> "$SAMPLE_DIR/err"
echo "$?"
wc -c < "$SAMPLE_DIR/out"
cat "$SAMPLE_DIR/err"
cmp "$SAMPLE_DIR/before.json" "$SAMPLE_DIR/expenses.json" && echo "Identical bytes"

book add --amount 1
echo "$?"
python3 -c 'import json,sys; rows=json.load(open(sys.argv[1])); print(len(rows), rows[-1]["amount"])' "$SAMPLE_DIR/expenses.json"
```

For both invalid amounts, expect exit code `2`, zero bytes on stdout, and `Error: Amount must be greater than 0.` on stderr. The compact JSON makes `cmp` detect a rewrite even if it changes only indentation. The valid command exits with `0`, and the final line is `2 1`: two records, with an amount of one in the last record. If stderr is correct but the process exits with zero, inspect how `__main__.py` forwards the return value from `main()`.

<a id="cli-compatibility"></a>

### CLI compatibility · Call the application from Python and the terminal

Running `python3 -m expense_book` lets the parser read the process arguments. A Python caller supplies its own list to `cli.main([...])`. Both paths need the same behavior. The global `--data` option lets each caller select its ledger regardless of the current directory.

**Append the requirements in A**

```bash
cat >> SPEC.md <<'SPEC'

## Match the starter CLI

- cli.main(argv=None) accepts an explicit argument list from Python and uses the process
  arguments when called without argv.
- --data FILE is a global option placed before add, list, total, or export. Default to
  expenses.json. All four commands use the selected ledger. For export, --out selects the CSV.
- add --date YYYY-MM-DD uses the supplied date. Omitting --date uses today's date.
  For an invalid date such as yesterday, print "Error: Date must be YYYY-MM-DD." to stderr,
  return 2, and preserve stored data.
- Return the integer 0 from main on success. Preserve Tasks 1–5 and all existing tests.
SPEC
git diff -- SPEC.md
git add SPEC.md
git commit -m "Specify Match the starter CLI"
```

**Send to the lead**

```text
Complete the starter CLI compatibility section following SPEC.md and
CLAUDE.md. Executor should implement it and add tests. Reviewer should use
two distinct ledgers and check add, list, total, and export both through
cli.main([...]) and python3 -m expense_book. Check --data, the default
ledger, an explicit date, today's date, an invalid date, return values,
and file contents after failures. On FIX, repair and review again. After
PASS, run all tests, inspect the diff, commit, and report the hash.
```

**Try it in A.** Create two ledgers side by side. Leave the default one with four rows and the second empty. Add to the empty ledger through Python, then read it back from the terminal.

```bash
reset_sample
printf '[]' > "$SAMPLE_DIR/b.json"
python3 - "$SAMPLE_DIR/b.json" <<'PYTHON'
import sys
from expense_book import cli

code = cli.main(["--data", sys.argv[1], "add", "--date", "2026-01-15",
                 "--amount", "1000", "--note", "Ledger B"])
print("main returned", repr(code))
PYTHON
book --data b.json list
book --data b.json total
book --data b.json export --out b.csv
book list
cp "$SAMPLE_DIR/b.json" "$SAMPLE_DIR/b-before.json"
book --data b.json add --date yesterday --amount 1 > "$SAMPLE_DIR/out" 2> "$SAMPLE_DIR/err"
echo "$?"
cat "$SAMPLE_DIR/err"
cmp "$SAMPLE_DIR/b-before.json" "$SAMPLE_DIR/b.json" && echo "Ledger B unchanged"
```

Python should print `main returned 0`. Ledger B contains one row, `2026-01-15  1.000 VND  [other]  Ledger B`, with a January total of `1.000 VND`. Export reports one expense. Running `book list` still reads the four default rows. The date `yesterday` produces exit code 2 and `Error: Date must be YYYY-MM-DD.`; `cmp` confirms ledger B has identical bytes.

**Why test both entry points?** If a successful branch falls through and returns `None`, `sys.exit(None)` still exits with status 0. A Python caller checking `cli.main([...]) == 0` will catch that difference.

<a id="validate-dates"></a>

### Validate dates in Python

**1. Reproduce the failing test in A.** Run it from your practice repository. This command loads the public test from the course checkout and imports your version of the package. Set `COURSE` again if you opened a new terminal.

```bash
pwd
PYTHONPATH="$PWD" python3 -m unittest discover -s "$COURSE/starter/tests" -p 'test_logic.py' -k test_bad_date_raises -v
```

At reference commit `004ce71`, this runs one test and fails with `AssertionError: DataError not raised`. If your executor already validates dates in the logic function, compare the tests to the requirements below, then run all three suites.

| Call at the reference commit | What happens with `15/01/2025` |
|---|---|
| `python3 -m expense_book add --amount 1000 --date 15/01/2025` | The CLI calls `parse_date`, catches `DataError`, and exits with code 2. |
| `logic.add_expense([], "15/01/2025", 1000)` | The function checks the amount and appends the row. The starter test calls this function directly. |

**2. Extend the spec.** Open `nano SPEC.md` in A and append this section.

```markdown
## Validate dates when adding an expense from Python

- logic.add_expense appends a row only if the date string has the form YYYY-MM-DD
  and represents a real calendar date.
- For "15/01/2025" or "2025-02-29", raise logic.DataError with the exact message
  "Date must be YYYY-MM-DD." and preserve the input list.
- For "2024-02-29" and a positive amount, append exactly one expense and return that record.
- Share the validation rule with the CLI. Omitting --date still uses today.
  If both the date and the amount are invalid, the CLI still reports the date error first.
- Preserve existing tests. Add direct function tests using a list that already contains a record.
```

Save the file, inspect the diff, and commit the requirement separately.

```bash
git diff -- SPEC.md
git add SPEC.md
git commit -m "Specify date validation in logic.add_expense"
```

**3. Send to the lead in B.** First run `echo "$COURSE"` in A. Replace both occurrences of `[course directory]` in the prompt with that absolute path so the lead can find the same tests.

```text
Complete only the Python date-validation section, following CLAUDE.md.
Have executor inspect logic.add_expense and the date check in cli.py.
Use one validation rule in the logic layer before appending. Preserve the
CLI default date, stderr message, and exit code 2.

Give reviewer the original requirements. Call the function on an existing
list with "15/01/2025", "2025-02-29", and "2024-02-29". For invalid dates,
check the exception type, exact message, and the entire list before/after.
For the valid leap day, check the returned record and the increase of one.
Also run the CLI with an invalid date on a temporary file. Check code 2,
empty stdout, stderr, and identical file bytes. Preserve all existing tests.

On FIX, repair and review again. After PASS, run the full local suite,
the six public tests in [course directory]/starter/tests against this
package, and the external grader at [course directory]/hidden-checks/run_hidden.py.
Inspect the diff, commit only this round's code and tests, and report each
suite, the starter test that turned green, and the hash. The owner handles the README.
```

**4. Verify the fix.** After the lead reports the commit, rerun the targeted test. Expect `test_bad_date_raises ... ok`, `Ran 1 test`, and `OK`. Then run all three suites under [Final acceptance](#final-acceptance). Add your own commit and results to the reference table. For a failure, give the reviewer the test name, command, and error message.

### Record the outcome of each round

Expand the agent calls to see what the executor received and what the reviewer actually checked. For a `FIX`, find the subsequent implementation and review calls. Record one row of evidence per task. From the practice repository, check the commit and rerun the tests.

```bash
git log -1 --oneline
git show --stat HEAD
git status --short
python3 -m unittest discover -v
```

| Task | Reviewer's command, input, and observation | PASS or FIX → PASS | Tests passed/total | Commit |
|---|---|---|---|---|
| … | … | … | … | … |

The commit and tests establish what the application does. The session history shows who made the change, who reviewed it, and whether the lead ran the tests. To measure a headless session from its event log, see sections 6 and 7 of `1.1-single-session.md` in the parent directory of `$COURSE`.

## Final acceptance

Open terminal A in the repository you want to grade. In a new shell, set `COURSE` again as in step 1. Check `pwd` before running the suites.

```bash
pwd
git log -1 --oneline
python3 -m unittest discover -v
PYTHONPATH="$PWD" python3 -m unittest discover -s "$COURSE/starter/tests" -v
python3 -I "$COURSE/hidden-checks/run_hidden.py" "$PWD"
```

| Hidden suite | Task 1 | Task 2 | Task 3 | Task 4 | Task 5 | Total |
|---|---:|---:|---:|---:|---:|---:|
| Target | 5/5 | 2/2 | 4/4 | 4/4 | 4/4 | **19/19** |

**Completion criteria:** each task has tests for its requirements, the local suite passes, the grader reports `TOTAL: 19/19`, and the session trace connects each task to its executor, reviewer, lead test run, and commit. After the date-validation round, the six public starter tests must also pass. The reference project had 43 local tests after CLI compatibility and 49 after date validation.

**Check one complete flow by hand.** Run this from the repository you just graded. The temporary ledger starts with a legacy row that lacks a category. Its date is later than the row you will append.

```bash
SAMPLE_DIR="$(mktemp -d)"
printf '%s\n' '[{"date":"2026-01-06","amount":5000,"note":"Ticket"}]' > "$SAMPLE_DIR/ledger.json"
python3 -m expense_book --data "$SAMPLE_DIR/ledger.json" add --date 2026-01-05 --amount 35000 --category " Food " --note "Café lunch, iced tea"
python3 -m expense_book --data "$SAMPLE_DIR/ledger.json" list
python3 -m expense_book --data "$SAMPLE_DIR/ledger.json" list --category other
python3 -m expense_book --data "$SAMPLE_DIR/ledger.json" total
python3 -m expense_book --data "$SAMPLE_DIR/ledger.json" export --category " FOOD " --out "$SAMPLE_DIR/food.csv"
python3 -c 'import csv, sys; f = open(sys.argv[1], encoding="utf-8", newline=""); print(list(csv.reader(f)))' "$SAMPLE_DIR/food.csv"
```

The full listing must contain the following two lines, in this order. Filtering for `other` leaves only the ticket. The January total is `2026-01: 40.000 VND`. The CSV has a header and one data row, `['2026-01-05', '35000', 'food', 'Café lunch, iced tea']`. Compare that with the message `Exported 1 expenses to ...`.

```text
2026-01-05  35.000 VND  [food]  Café lunch, iced tea
2026-01-06  5.000 VND  [other]  Ticket
```

**Record the date-validation result.** Check both the number in `Ran ... tests` and the final `OK` for each unittest suite. The hidden grader prints its own total. Record the commit from `git log -1 --oneline` so someone else can reproduce your results.

| Version | Local tests | Public starter tests | Hidden checks |
|---|---:|---:|---:|
| Before the fix, `004ce71` | 43/43 | 5/6; `test_bad_date_raises` failed | 19/19 |
| Acceptance target | All existing and new tests pass | 6/6 including `test_bad_date_raises` | 19/19 |
| After the fix, `91dba68` | **49/49** | **6/6** | **19/19** |

The reviewer reported PASS on the first round. At the final commit, the CLI and Python callers both go through `logic.add_expense`. The function validates the date before appending. Both `15/01/2025` and `2025-02-29` raise `DataError` and preserve the input list. The leap day `2024-02-29` is accepted.

### Troubleshooting

| Symptom | What to check |
|---|---|
| Commands work in the terminal, but the grader reports `main() takes 0 positional arguments but 1 was given` | Check `main(argv=None)`, `parse_args(argv)`, and the success return value. An entry-point failure can affect many tasks at once. |
| A legacy row appears in the full listing but disappears under `other` | Use one file containing both a row missing the key and a row with explicit `other`. Compare the two expected lines with the output. |
| The reviewer reports PASS while a new file is missing from the diff | Before committing, inspect `git status --short --untracked-files=all` and read the new file. Use `git diff --cached` for staged changes. |
| Unittest prints OK with zero tests | Check `pwd`, the `tests/` directory, `tests/__init__.py`, and filenames matching `test_*.py`. Check the test count as well as the verdict. |

Project files: [Specification](SPEC.md) · [Lead instructions](CLAUDE.md) · [Executor](.claude/agents/executor.md) · [Reviewer](.claude/agents/reviewer.md)
