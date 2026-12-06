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