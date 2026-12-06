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