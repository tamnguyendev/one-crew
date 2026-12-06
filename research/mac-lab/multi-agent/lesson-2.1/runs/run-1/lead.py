"""lead.py - THE LEAD IS A SCRIPT, not an AI session that stays running.

Flow: read tasks/*.md -> one git worktree + branch per task -> run the `claude -p` sessions in parallel
-> wait for all (with a timeout) -> merge one by one into the `integration` branch -> run build.py ONCE
-> if red, open one fix session on `integration` (at most --fix-rounds rounds) -> print a results table.

Run:  python -I lead.py <repo-folder>
Baseline (one session does all three tasks in sequence and builds itself):  python -I lead.py <repo> --single-session
Standard library only.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

# On Windows claude may be claude.exe or claude.cmd: look it up on PATH, otherwise use the native installer's default
# location (~/.local/bin/claude.exe), which is often not on PATH in a fresh terminal.
CLAUDE = shutil.which("claude") or str(Path.home() / ".local" / "bin" / ("claude.exe" if os.name == "nt" else "claude"))

RULES = """

=== RULES FOR THIS SESSION ===
- You do ONE task above, in the current folder (its own git worktree). Edit only the files named in the task.
- Write only the code and FAST tests for your module. Run tests with: python -m unittest tests.<test_name> (a few seconds).
- NEVER run build.py (the heavy build is run by the lead once at the end, after merging).
- When done, `git add -A` then `git commit` with a short message. Keep your reply short."""

RULES_SINGLE_SESSION = """

=== RULES ===
Do all three tasks above in order, in the current folder. For each task: write the code + tests, run its own fast tests.
Finally run `python build.py` (heavy, takes tens of seconds), fix the code if it is red until it is green, then `git add -A` and `git commit`."""

children = []  # running claude processes, so we can clean them up if the script stops


def git(cwd, *a):
    r = subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout + r.stderr).strip()


def kill_tree(pid):
    """Kill the whole process TREE by PID (claude also spawns python, bash...). Never kill by name."""
    subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], capture_output=True)


def child_env():
    """Put the lead's Python folder first on PATH so the session's `python` is this same Python."""
    env = dict(os.environ)
    py = Path(sys.executable).parent
    env["PATH"] = f"{py}{os.pathsep}{py / 'Scripts'}{os.pathsep}{env.get('PATH', '')}"
    return env


def session(cwd, prompt, log, a):
    """Run ONE claude -p session, write the stream-json verbatim to `log`, return a dict of measurements."""
    cmd = [CLAUDE, "-p", "--model", a.model, "--output-format", "stream-json", "--verbose",
           "--permission-mode", "acceptEdits", "--allowedTools", "Bash Read Edit Write Glob Grep",
           "--max-budget-usd", str(a.max_usd),
           # Isolation: do not load your USER-level CLAUDE.md/settings (~/.claude); the session sees only the repo's config
           "--setting-sources", "project"]
    st = {"usd": 0.0, "self_builds": 0, "status": "no-result", "seconds": 0.0}
    started = time.time()
    p = subprocess.Popen(cmd, cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL, env=child_env())
    children.append(p)
    p.stdin.write(prompt.encode("utf-8"))  # prompt via stdin: avoids Windows command-line length/character limits
    p.stdin.close()

    def reader():  # read in a separate thread so the timed wait is not blocked by a full pipe
        with open(log, "w", encoding="utf-8") as f:
            for raw in p.stdout:
                line = raw.decode("utf-8", "replace")
                f.write(line)
                f.flush()  # so `Get-Content -Wait` can show progress
                try:
                    ev = json.loads(line)
                except ValueError:
                    continue
                if ev.get("type") == "result":
                    st["usd"] = ev.get("total_cost_usd", 0.0)
                    st["status"] = ev.get("subtype", "?")
                msg = ev.get("message")
                for b in (msg.get("content") if isinstance(msg, dict) and isinstance(msg.get("content"), list) else []):
                    if b.get("type") == "tool_use" and b.get("name") == "Bash" and "build.py" in str(b.get("input")):
                        st["self_builds"] += 1  # count sessions that ran the build even though told not to
    t = threading.Thread(target=reader, daemon=True)
    t.start()
    try:
        p.wait(timeout=a.timeout)
    except subprocess.TimeoutExpired:
        kill_tree(p.pid)
        st["status"] = "timeout"
    t.join(10)
    st["seconds"] = round(time.time() - started, 1)
    return st


def commit_for_session(cwd, message):
    """If a session forgot to commit, the lead commits for it so the work is not lost."""
    if git(cwd, "status", "--porcelain")[1]:
        git(cwd, "add", "-A")
        git(cwd, "commit", "-m", message)


def build(repo, a):
    """Run build.py once. Return (green?, seconds, tail of the log)."""
    started = time.time()
    try:
        r = subprocess.run([sys.executable, "build.py"], cwd=repo, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=a.timeout, env=child_env())
        return r.returncode == 0, round(time.time() - started, 1), (r.stdout + r.stderr)[-3000:]
    except subprocess.TimeoutExpired:
        return False, round(time.time() - started, 1), "build timed out"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("repo")
    ap.add_argument("--single-session", action="store_true", help="baseline: one session does all three tasks")
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--timeout", type=int, default=900, help="timeout per session (seconds)")
    ap.add_argument("--max-usd", type=float, default=1.5, help="budget cap per session (estimated USD)")
    ap.add_argument("--fix-rounds", type=int, default=2)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")  # safe printing of non-ASCII text on a Windows console
    repo = Path(a.repo).resolve()
    work = repo.parent / (repo.name + ".lead")  # worktrees + logs live next to the repo, outside the git tree
    (work / "log").mkdir(parents=True, exist_ok=True)
    tasks = sorted((repo / "tasks").glob("*.md"))
    t0, table, final = time.time(), [], {}
    try:
        if a.single_session:
            git(repo, "checkout", "-b", "single-session")
            prompt = "\n\n".join(t.read_text(encoding="utf-8") for t in tasks)
            s = session(repo, prompt + RULES_SINGLE_SESSION, work / "log" / "single-session.jsonl", a)
            commit_for_session(repo, "Single session did all three tasks")
            table.append(("single-session", s, "-"))
        else:
            # 1) one worktree + branch per task
            items = []
            for t in tasks:
                branch, wt = f"task-{t.stem}", work / "wt" / t.stem
                code, out = git(repo, "worktree", "add", "-b", branch, str(wt))
                if code:
                    sys.exit(f"worktree add failed: {out}")
                items.append((t, branch, wt))
            # 2) run in parallel: one thread per session, all waited on together
            results = {}

            def run(t, wt):
                prompt = t.read_text(encoding="utf-8") + RULES
                results[t.stem] = session(wt, prompt, work / "log" / f"{t.stem}.jsonl", a)
            threads = [threading.Thread(target=run, args=(t, wt)) for t, _, wt in items]
            [th.start() for th in threads]
            [th.join() for th in threads]
            # 3) merge one by one into `integration`; on conflict, record it and skip that branch
            git(repo, "checkout", "-b", "integration")
            for t, branch, wt in items:
                commit_for_session(wt, f"Lead committed task {t.stem} on its behalf")
                if git(repo, "rev-list", "--count", f"integration..{branch}")[1] == "0":
                    table.append((t.stem, results[t.stem], "NO COMMIT"))
                    continue
                code, out = git(repo, "merge", "--no-ff", "--no-edit", branch)
                if code:
                    files = git(repo, "diff", "--name-only", "--diff-filter=U")[1].replace("\n", ", ")
                    git(repo, "merge", "--abort")
                    table.append((t.stem, results[t.stem], f"CONFLICT: {files or out[-120:]}"))
                else:
                    table.append((t.stem, results[t.stem], "merged"))
        # 4) heavy build ONCE; 5) if red, fix sessions
        green, build_secs, out = build(repo, a)
        final = {"build_seconds": build_secs, "fixes": []}
        for rnd in range(1, a.fix_rounds + 1):
            if green or a.single_session:
                break
            prompt = (f"The full build (python build.py) on the integration branch is RED. Last output:\n{out}\n\n"
                      "Fix the CODE so it goes green (do not delete or weaken tests). Re-run `python build.py` until it is green, then git commit. Keep your reply short.")
            s = session(repo, prompt, work / "log" / f"fix-{rnd}.jsonl", a)
            commit_for_session(repo, f"Lead committed fix round {rnd} on its behalf")
            green, secs2, out = build(repo, a)
            final["fixes"].append((rnd, s["seconds"], s["usd"], green))
            final["build_seconds"] += secs2
        final["green"] = green
        final["total_seconds"] = round(time.time() - t0, 1)
    finally:
        for p in children:  # script stopped midway (Ctrl+C, error): do not leave orphan claude processes
            if p.poll() is None:
                kill_tree(p.pid)
        if not a.single_session:
            for t in tasks:
                git(repo, "worktree", "remove", "--force", str(work / "wt" / t.stem))
    # 6) results table
    total = sum(s["usd"] for _, s, _ in table) + sum(x[2] for x in final.get("fixes", []))
    print(f"\n{'task':<20}{'seconds':>8}{'USD':>8}{'self-build':>11}  merge")
    for name, s, merged in table:
        print(f"{name:<20}{s['seconds']:>8}{s['usd']:>8.3f}{s['self_builds']:>11}  {merged} ({s['status']})")
    for rnd, secs, usd, ok in final.get("fixes", []):
        print(f"{'fix round ' + str(rnd):<20}{secs:>8}{usd:>8.3f}{'':>11}  build after fix: {'GREEN' if ok else 'RED'}")
    print(f"final build: {'GREEN' if final.get('green') else 'RED'} ({final.get('build_seconds')}s)  "
          f"total time: {final.get('total_seconds')}s  total estimated USD: {total:.3f}")
    (work / "result.json").write_text(json.dumps({"table": [(n, s, m) for n, s, m in table], "final": final, "usd": total},
                                                 ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
