# Lesson 2.1 · Run three Claude Code sessions in parallel with Git worktrees

Build a small Python library from an empty directory, first with three independent Claude Code sessions and then with one session doing the same three tasks. You will use Git to prove what each worker delivered, run the slow build on the combined code, and grade both solutions against the same 83 checks.

**If you just finished the exercise**, go to [Review your completed run](#review-your-completed-run). Those commands work from either of your existing worktrees and launch no Claude sessions. **For a new practice run**, start with step 1. Commands use macOS Terminal with Bash or Zsh. Run one block at a time and compare its output with the checkpoint before continuing.

| Who | Responsibility in this exercise |
|---|---|
| You | Write the three briefs, prepare the starter commit and worktrees, check each delivery, merge, build and grade. |
| `lead.py` | Turn each brief into a prompt, launch one Claude process per worktree, save each log and wait for all three processes. |
| Each Claude session | Implement one module, write and run its fast tests, then commit the two files on its task branch. |
| Single-session baseline | One Claude process implements all three tasks from the same starter commit. The course runner records time and estimated cost. |

In Lesson 1.1 a lead session passed work from an executor to a reviewer. Here the three modules can be built independently. Each worker has its own checkout and conversation. For example, the numbers worker reads `tasks/02-number-to-words.md`, writes two files in its checkout and commits to `task-02-number-to-words`. You can immediately inspect that commit from the main checkout because worktrees share Git history. The files appear in the integration checkout when you merge the branch.

## 1. Create a fresh repository in the study folder

You need Git, Python 3.11 or later, and Claude Code installed and signed in for the live sessions. The Python code uses the standard library. The commands assume that both `sample-multi-agent/` and `study/` are under `$HOME/workspace/onetech/`. If your course checkout is elsewhere, change `COURSE`. Follow the course setup guide if a tool is missing. [Course setup](../../../sample-multi-agent/START-HERE.md)

```bash
git --version
python3 --version
claude --version
git config --get user.name
git config --get user.email
```

```bash
COURSE="$HOME/workspace/onetech/sample-multi-agent/2-parallel-sessions"
LAB="$HOME/workspace/onetech/study/multi-agent/lesson-2.1"
RUN="$LAB/runs/practice-01"
WORK="${RUN}.lead"
BASE="${RUN}-single"
ls "$COURSE/starter/lead.py" "$COURSE/hidden-checks/hidden_check.py"
mkdir -p "$LAB/runs"
mkdir "$RUN" && cd "$RUN" && git init -b main
pwd
git status --short --branch
```

**Checkpoint.** Your path ends in `lesson-2.1/runs/practice-01`. Git reports a new repository on `main` with no commits. If the folder already exists, stop here and choose a fresh run name in the variable block. Keep this terminal open. `RUN` is your project, `WORK` will hold worker checkouts and logs, and `BASE` will hold the single-session comparison.

```bash
printf '__pycache__/\n*.pyc\n' > .gitignore
mkdir tasks lib tests
printf '"""Small library: each module is a separate task."""\n' > lib/__init__.py
touch tests/__init__.py
git check-ignore -- lib/__pycache__/example lib/example.pyc
git status --short --untracked-files=all
```

Both ignore probes should print. Git should list three new files. The empty `tasks/` directory will appear in Git when you give it a brief.

## 2. Write one independent brief per worker

Each brief defines behavior, examples, and the two files the worker owns. These are the briefs used in the recorded practice run. Writing all three before branching gives every worker the same starting point.

### Task 01 · Validate a barcode

```bash
cat > tasks/01-ean13.md <<'BRIEF'
# Task 01: EAN-13 barcode check

Implement `lib/ean13.py` with a module docstring.
Write unit tests in `tests/test_ean13.py` using Python's `unittest`.

## Required behavior

- `check_digit(first12: str) -> int` accepts a string of exactly 12 digits.
  Count positions from 1, starting on the left. Add the digits at odd
  positions to three times the sum of the digits at even positions.
  Return `(10 - total % 10) % 10`.
- `check_digit` raises `ValueError` for invalid input.
- `is_valid(code: str) -> bool` returns `True` when `code` is a string of
  exactly 13 digits and its last digit matches `check_digit(code[:12])`.
  Return `False` for a wrong length, a non-digit, or a non-string input.

## Examples

- `check_digit("400638133393") == 1`
- `is_valid("4006381333931") is True`
- `is_valid("4006381333932") is False`

Edit only `lib/ean13.py` and `tests/test_ean13.py`.
BRIEF
```

### Task 02 · Spell a number in English

```bash
cat > tasks/02-number-to-words.md <<'BRIEF'
# Task 02: Spell numbers in English

Implement `number_to_words(n: int) -> str` in `lib/number_words.py`.
Include a module docstring. Write tests in `tests/test_number_words.py`
using Python's `unittest`.

## Required behavior

- Accept integers from 0 through 999999, inclusive.
  Raise `ValueError` for a non-integer or a value outside that range.
- Return lowercase English words with a single space between words.
  Omit commas and the word "and".
- Use the standard English spellings for 10 through 19 and for the tens,
  including "twelve", "fifteen", "forty", and "eighty".
- For values from 21 through 99 with a nonzero units digit, join the tens
  and units with a hyphen, as in "twenty-one".
- Use the singular forms "hundred" and "thousand".
- Read the group before "thousand" the same way you would read it on its
  own. Skip empty groups and use "zero" for 0.

## Examples

| Input | Expected output |
|---|---|
| 0 | zero |
| 21 | twenty-one |
| 40 | forty |
| 101 | one hundred one |
| 1005 | one thousand five |
| 21000 | twenty-one thousand |
| 123456 | one hundred twenty-three thousand four hundred fifty-six |
| 999999 | nine hundred ninety-nine thousand nine hundred ninety-nine |

Edit only `lib/number_words.py` and `tests/test_number_words.py`.
BRIEF
```

### Task 03 · Count and add business days

```bash
cat > tasks/03-business-days.md <<'BRIEF'
# Task 03: Business days

Implement the following functions in `lib/business_days.py` using
`datetime.date`. Include a module docstring. Write unit tests in
`tests/test_business_days.py` using Python's `unittest`.

## Required behavior

- `is_business_day(day: date) -> bool` returns True for Monday through
  Friday and False for Saturday and Sunday. Ignore public holidays.
- `count_business_days(start: date, end: date) -> int` counts business
  days from start through end, including both dates.
  Raise `ValueError` if end is earlier than start.
- `add_business_days(day: date, n: int) -> date` moves forward by n
  business days. Each step advances to the next business day.
  For n = 0, return the original date, including on weekends.
  Raise `ValueError` for n < 0.

## Examples

| Call | Expected result |
|---|---|
| `is_business_day(date(2026, 11, 28))` | `False` |
| `count_business_days(date(2026, 11, 27), date(2026, 11, 30))` | `2` |
| `count_business_days(date(2026, 11, 30), date(2026, 12, 6))` | `5` |
| `add_business_days(date(2026, 11, 27), 1)` | `date(2026, 11, 30)` |
| `add_business_days(date(2026, 11, 28), 1)` | `date(2026, 11, 30)` |
| `add_business_days(date(2026, 11, 28), 0)` | `date(2026, 11, 28)` |

Edit only `lib/business_days.py` and `tests/test_business_days.py`.
BRIEF
```

```bash
git status --short --untracked-files=all -- tasks/
```

**Checkpoint.** Git lists exactly the three briefs. For each one, identify an invalid input, its expected outcome and the test file where the worker should check it. For example, an EAN-13 with an incorrect last digit should make `is_valid` return `False`.

## 3. Build the empty project and save its starting point

Create the build script. Its first stage discovers the tests. Its second stage simulates an expensive check and imports every library module to verify its module docstring.

```bash
cat > build.py <<'PY'
"""Run the full test suite and check module docstrings."""

import importlib
import os
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BUILD_SECONDS = int(os.environ.get("BUILD_SECONDS", "30"))


def main() -> int:
    sys.path.insert(0, str(ROOT))
    started = time.monotonic()

    print("[1/2] running all tests", flush=True)
    suite = unittest.defaultTestLoader.discover(
        str(ROOT / "tests"), top_level_dir=str(ROOT)
    )
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    if not result.wasSuccessful():
        print("BUILD RED: tests failed")
        return 1

    print(f"[2/2] slow check (simulated {BUILD_SECONDS}s)", flush=True)
    time.sleep(BUILD_SECONDS)

    missing = []
    for path in sorted((ROOT / "lib").glob("*.py")):
        if path.stem == "__init__":
            continue
        module = importlib.import_module(f"lib.{path.stem}")
        if not (module.__doc__ or "").strip():
            missing.append(path.name)

    if missing:
        print("BUILD RED: modules without a module docstring: " + ", ".join(missing))
        return 2

    print(f"BUILD OK after {time.monotonic() - started:.0f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
PY
```

```bash
BUILD_SECONDS=0 python3 -I build.py
echo "$?"
```

Expect zero tests, `BUILD OK` and exit code `0`. This checks the wiring before a worker writes any code. Setting `BUILD_SECONDS` on this one command leaves the default 30-second build in place for acceptance. The `-I` flag runs Python in isolated mode. The build script adds the project root to its own import path.

Start the lead as a small script that only shows the planned assignments.

```bash
cat > lead.py <<'PY'
"""Show the branch and worktree planned for each task."""

import argparse
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("repo", type=Path, help="Path to the practice repository")
    args = parser.parse_args()

    repo = args.repo.resolve()
    work = repo.parent / f"{repo.name}.lead"
    tasks = sorted((repo / "tasks").glob("*.md"))

    print(f"Found {len(tasks)} tasks")
    for task in tasks:
        branch = f"task-{task.stem}"
        worktree = work / "wt" / task.stem
        print(f"{task.name} -> {branch} -> {worktree}")


if __name__ == "__main__":
    main()
PY
```

```bash
python3 -I lead.py .
git add .gitignore build.py lead.py lib/ tests/ tasks/
git diff --cached --stat
git commit -m "Start"
git tag lesson-start
git status --short --branch
```

**Checkpoint.** The planner prints `Found 3 tasks` and one branch and path per brief. It has only printed paths so far. The commit has eight files and `git status` shows a clean `main`. The tag `lesson-start` gives the starter commit a stable name throughout this new run. Your hash will differ from the recorded run.

## 4. Give each worker its own checkout

```bash
git worktree add -b task-01-ean13 "$WORK/wt/01-ean13" lesson-start
git worktree add -b task-02-number-to-words "$WORK/wt/02-number-to-words" lesson-start
git worktree add -b task-03-business-days "$WORK/wt/03-business-days" lesson-start
git worktree list
git branch --show-current
git -C "$WORK/wt/02-number-to-words" branch --show-current
ls "$WORK/wt/02-number-to-words/tasks/"
```

**Checkpoint.** Four checkouts point to the starter commit. Your terminal stays on `main`, and the numbers checkout reports `task-02-number-to-words`. It contains all three briefs because it shares the starter commit. The lead chooses which brief to send using the filename.

## 5. Preview the prompt and launch three sessions

Replace the planner in the **main checkout** with the working launcher below. Follow the numbers task through the script. `build_prompt` appends the session rules to its brief. `run_session` sets the working directory, sends the prompt on standard input and writes a JSONL event stream plus a separate stderr file. The thread pool launches the jobs concurrently and waits for all exit codes.

<details>
<summary>Complete lead.py and the command to write it</summary>

```bash
cat > lead.py <<'PY'
"""Show the branch and worktree planned for each task."""

import argparse
from pathlib import Path
import subprocess
from concurrent.futures import ThreadPoolExecutor

def build_prompt(task: Path) -> str:
    brief = task.read_text(encoding="utf-8").strip()
    rules = (
        "Work in the current Git worktree and complete only the task above.\n"
        "Edit only the module and test file named in the task.\n"
        "Run that test file with python3 -m unittest -v, using its module name.\n"
        "Leave build.py for the lead to run after merging all task branches.\n"
        "When the tests pass, stage the two files and commit on this branch.\n"
        "Report the test command, its result, and the commit hash."
    )
    return f"{brief}\n\n## Session rules\n\n{rules}"

def run_session(task: Path, work: Path) -> int:
    worktree = work / "wt" / task.stem
    log_dir = work / "log"
    log_dir.mkdir(parents=True, exist_ok=True)

    log_path = log_dir / f"{task.stem}.jsonl"
    error_path = log_dir / f"{task.stem}.stderr"
    command = [
        "claude", "-p",
        "--model", "sonnet",
        "--setting-sources", "project",
        "--permission-mode", "acceptEdits",
        "--allowedTools", "Bash Read Edit Write Glob Grep",
        "--output-format", "stream-json",
        "--verbose",
        "--max-budget-usd", "1.50",
    ]

    print(f"START {task.stem} in {worktree}", flush=True)
    with log_path.open("w", encoding="utf-8") as log, \
         error_path.open("w", encoding="utf-8") as errors:
        result = subprocess.run(
            command,
            cwd=worktree,
            input=build_prompt(task),
            text=True,
            encoding="utf-8",
            stdout=log,
            stderr=errors,
        )

    print(f"END   {task.stem} exit={result.returncode}", flush=True)
    return result.returncode

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("repo", type=Path, help="Path to the practice repository")
    parser.add_argument(
        "--preview",
        metavar="TASK",
        help="Show the working directory and prompt for one task",
    )
    parser.add_argument(
        "--run",
        action="store_true",
        help="Run all tasks in parallel using the existing worktrees",
    )
    args = parser.parse_args()

    repo = args.repo.resolve()
    work = repo.parent / f"{repo.name}.lead"
    tasks = sorted((repo / "tasks").glob("*.md"))

    print(f"Found {len(tasks)} tasks")
    if args.run:
        if args.preview is not None:
            parser.error("Choose either --preview or --run")

        with ThreadPoolExecutor(max_workers=3) as pool:
            jobs = [pool.submit(run_session, task, work) for task in tasks]
            exit_codes = [job.result() for job in jobs]

        if any(exit_codes):
            raise SystemExit(1)
        return
    for task in tasks:
        branch = f"task-{task.stem}"
        worktree = work / "wt" / task.stem
        if args.preview is None:
            print(f"{task.name} -> {branch} -> {worktree}")
        elif task.stem == args.preview:
            prompt = build_prompt(task)
            print(f"Working directory: {worktree}")
            print(f"Branch: {branch}")
            print(f"Prompt from: {task.name}")
            print()
            print(prompt)
            return

    if args.preview is not None:
        parser.error(f"Unknown task: {args.preview}")


if __name__ == "__main__":
    main()
PY
```

</details>

```bash
python3 -I lead.py . --preview 02-number-to-words
```

**Before launch**, find the numbers worktree path, its branch, the last line of the brief naming the two editable files, and the session rules requiring a fast test and a commit. Compare the preview with the actual branch and path in step 4. The launcher computes the expected names from the brief and starts Claude in the directory it computes. It does not check which branch Git actually has checked out there. Preview consumes no model usage.

```bash
time python3 -I lead.py . --run
echo "$?"
```

This command starts three live Sonnet sessions with a maximum estimated USD 1.50 **per session**. Expect three `START` lines followed by an `END` for each task, in whichever order the workers finish. The exit code should be zero. Save the shell's elapsed time if you want to measure this dispatch. It covers the worker phase only. Rerunning `--run` starts new sessions and opens the same log files for writing.

To follow a worker while it runs, open a second terminal and inspect its log, for example with `tail -f "$HOME/workspace/onetech/study/multi-agent/lesson-2.1/runs/practice-01.lead/log/02-number-to-words.jsonl"`. Ctrl+C stops the viewer in that second terminal.

## 6. Review the three deliveries before merging

From the main checkout, inspect what each worker committed and rerun its fast tests inside its worktree.

```bash
for task in 01-ean13 02-number-to-words 03-business-days; do
  git -C "$WORK/wt/$task" status --short --branch
  git log --oneline "lesson-start..task-$task"
  git diff --name-status "lesson-start...task-$task"
done
(cd "$WORK/wt/01-ean13" && python3 -m unittest -v tests.test_ean13)
(cd "$WORK/wt/02-number-to-words" && python3 -m unittest -v tests.test_number_words)
(cd "$WORK/wt/03-business-days" && python3 -m unittest -v tests.test_business_days)
```

| Worker | Files to expect in its branch diff | Behavior to look for in code and tests |
|---|---|---|
| EAN-13 | `lib/ean13.py`, `tests/test_ean13.py` | The weights start at 1 on the left. A bad 12-digit input raises, while an invalid full code returns false. |
| Number words | `lib/number_words.py`, `tests/test_number_words.py` | Check zero, 21, a zero group in 1005, the upper boundary, and invalid inputs. |
| Business days | `lib/business_days.py`, `tests/test_business_days.py` | Count both endpoints, skip weekends, preserve the date for zero steps, and reject reversed ranges or negative steps. |

For a line-by-line review, use `git diff lesson-start...task-01-ean13`, substituting the other branch names in turn. Each branch needs a new commit, a clean worktree, the intended two-file diff, and passing tests. An `END ... exit=0` line alone only tells you that the command exited successfully.

Read the final event of each worker without dumping the entire conversation.

```bash
python3 - "$WORK/log" <<'PY'
import json
import sys
from pathlib import Path

for task in ("01-ean13", "02-number-to-words", "03-business-days"):
    path = Path(sys.argv[1]) / f"{task}.jsonl"
    result = None
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            event = json.loads(line)
            if event.get("type") == "result":
                result = event
    if result is None:
        raise SystemExit(f"{task}: missing result event")
    print(task, result["subtype"], result["duration_ms"], "ms",
          result["total_cost_usd"], "estimated USD")
PY
```

Expect three `success` results. A missing or unsuccessful result needs investigation in that worker's `.jsonl` and `.stderr`. Save the launcher on `main` after reviewing the workers.

```bash
git add lead.py
git diff --cached --stat
git commit -m "Run task sessions in parallel from their worktrees"
git status --short --branch
```

## 7. Integrate, run the slow build once and grade the result

```bash
git switch -c integration
git merge --no-ff --no-edit task-01-ean13
git merge --no-ff --no-edit task-02-number-to-words
git merge --no-ff --no-edit task-03-business-days
git log --first-parent --merges --oneline main..integration
git diff --name-status main..integration
git status --short --branch
```

**Checkpoint.** Expect three merge commits, six added files and a clean `integration`. The launcher was already committed on `main`, so it is outside this six-file diff. If a merge reports a conflict, stop before the next merge and see Troubleshooting.

```bash
python3 -I build.py
python3 -I "$COURSE/hidden-checks/hidden_check.py" "$PWD"
```

The full build must discover real tests, report `OK`, and end in `BUILD OK` after the slow check. Then read the **printed score** from the independent course checker. Full acceptance is `HIDDEN SCORE: 83/83`. A partial score can still return shell exit code zero. The historical parallel run had 22 local tests. Your worker-generated test count can differ.

## 8. Run a single-session comparison from the same starter

Prepare a new checkout from the tag. Starting from the integrated tree would give the baseline the completed answers.

```bash
git worktree add --detach "$BASE" lesson-start
cd "$BASE"
git log -1 --oneline
ls lib/ tests/ tasks/
```

**Checkpoint.** The commit message is `Start`. The three briefs are present. Both `lib/` and `tests/` contain only `__init__.py`. The course runner creates the `single-session` branch itself.

```bash
python3 -I "$COURSE/starter/lead.py" . --single-session --model sonnet --max-usd 1.50
git branch --show-current
git log --oneline lesson-start..HEAD
git diff --name-status lesson-start..HEAD
git status --short --branch
python3 -m unittest discover -v
python3 -I "$COURSE/hidden-checks/hidden_check.py" "$PWD"
cat "${BASE}.lead/result.json"
```

This step launches one live session. It reads the same three briefs in order, runs its tests and is asked to build before committing. The course runner independently runs the final build and writes its summary beside the checkout. Expect `single-session`, six added files, a clean checkout, a green final build and `83/83`. Record the session time, final build time, total time and estimated cost separately.

## Review your completed run

Use this read-only review path on the recorded practice folders. You can run it after closing and reopening Terminal. The earlier `run-1` is a separate starter copy. The measured comparison uses the two checkouts below.

```bash
LAB="$HOME/workspace/onetech/study/multi-agent/lesson-2.1"
COURSE="$HOME/workspace/onetech/sample-multi-agent/2-parallel-sessions"
PAR="$LAB/runs/run-2"
ONE="$LAB/runs/run-single"
git -C "$PAR" worktree list
git -C "$PAR" log --first-parent --merges --oneline main..integration
git -C "$PAR" diff --name-status main..integration
git -C "$ONE" diff --name-status dbccf02..single-session
for repo in "$PAR" "$ONE"; do
  (cd "$repo" && git status --short --branch && python3 -m unittest discover -v &&
    python3 -I "$COURSE/hidden-checks/hidden_check.py" "$PWD")
done
cat "${ONE}.lead/result.json"
```

| Acceptance evidence | Three parallel sessions | One session |
|---|---|---|
| Shared starting point | `dbccf02` | `dbccf02` |
| Delivery | EAN-13 `52c899e`, numbers `ea967c2`, days `286ef71` | All three tasks in `6108f8d` |
| Final branch and commit | `integration` at `777c98e` | `single-session` at `6108f8d` |
| Local unittest methods | 6 + 4 + 12 = **22 passed** | **11 passed** |
| Independent checks | **83/83** | **83/83** |
| Final build | Green, about 30 s | Green, 30.1 s |
| Session time | 13.575 s, 12.714 s, 12.931 s in task order (worker event durations) | 53.4 s (runner measurement) |
| End-to-end elapsed | Unmeasured | 83.6 s including the final build |
| Estimated USD | 0.235344 total | 0.1051687 total |

**What the records support.** Both approaches met the same acceptance criteria. The three worker logs total about 2.24 times the estimated cost of the single session in this pair. Test methods can group several examples, so the method counts alone do not rank quality. The worker durations overlap and exclude integration and the final build. This pair gives no measured end-to-end speedup. For a timed repeat, use the same starter commit, model and slow-build setting, start the clock before dispatch and stop it after the final build in each mode. Report any manual waiting time.

**How to read `self-build`.** The course runner counts Bash tool calls whose input mentions `build.py`. It recorded 3 for the baseline. That is a count of matching tool calls. To count completed builds, inspect the tool results for actual build completion. The three parallel logs contained zero matching Bash calls.

**One implementation difference worth inspecting.** Open `lib/business_days.py` in both checkouts and find `count_business_days`. The parallel version counts five weekdays per complete week and checks at most six remaining days. The single-session version visits each date in the interval. Both satisfy the inclusive weekday rule. For a ten-year interval, the second implementation will visit thousands of dates. The identical hidden scores tell you both met the tested behavior, while the source explains how their work grows with the input.

## Final acceptance

- [ ] All three workers started from the same starter commit and wrote only the module and tests assigned to them.
- [ ] Each task branch has its own commit and passes its fast test module. The logs identify the completed sessions.
- [ ] The integration history contains all three merges. Its six-file diff matches the ownership table.
- [ ] The integrated build discovered tests, passed the docstring check and printed `BUILD OK`. The course checker printed `83/83`.
- [ ] The single-session checkout started with empty packages and the same briefs. Its final build is green and it independently scored `83/83`.
- [ ] The comparison records the branch tips, test counts, hidden scores, elapsed-time boundaries and estimated costs. Mark missing measurements explicitly.

## Troubleshooting

| Observation | What to inspect or do |
|---|---|
| The initial build passes with zero tests | Expected before dispatch. After merging, check `git branch --show-current`, the six-file diff and `tests/__init__.py` if discovery still finds zero. |
| A worktree or branch already exists | Run `git worktree list` and `git branch --list`. Resume the matching step for that run. For a full repeat, use a fresh run name and a new repository. |
| A worker fails or its branch still points to the starter | Inspect its stderr, event log, Git status and diff. Check Claude sign-in and the worker path. To resume only that task, launch `claude` in its worktree and paste the brief and session rules from the main checkout's preview. Rerun the fast test and inspect the commit before merging. |
| The student launcher stays quiet | It sends worker output to the log directory and has no timeout. Inspect the individual streams and stderr. The official starter's timeout cleanup uses Windows `taskkill`; after a timeout on macOS, check the affected process before retrying. |
| A merge conflicts | Use `git status` and `git diff --name-only --diff-filter=U` to identify overlapping edits. If the worker touched another task's files, use `git merge --abort`, correct that branch's scope, run its tests and retry the merge. |
| Fast tests pass but the full build fails | Read which stage failed. For a missing docstring, add a module-level docstring to the named module. For a failing test, reproduce it on `integration`. Commit the fix and rerun both build and grader. |
| Build is green but the score is partial | Verify the graded path and branch, read the failing case printed by the checker, and reproduce the behavior with a fast test. Grade both checkouts separately. |
| Baseline reports an existing `single-session` branch | Inspect the existing baseline and its result file first. For a new independent comparison, start a fresh practice repository. |
| Unsure which lead to run | The study `lead.py . --run` expects existing worktrees and leaves merging and building to you. The official starter automates worktree creation, dispatch, merging, build and a bounded fix loop in parallel mode. Step 8 uses that official script in single-session mode. |

For the original automated exercise, the log viewer and the course's separately measured examples, see [Lesson 2.1 in the course checkout](../../../sample-multi-agent/2.1-parallel-sessions.md).
