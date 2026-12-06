"""Replay the Mac lab collection against its published, SHA-256-pinned inventory."""

import argparse
import hashlib
import json
import shutil
import sqlite3
import sys
from contextlib import ExitStack, closing
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[2]


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()


def member(root, relative):
    path = PurePosixPath(relative)
    if not path.parts or path.is_absolute() or ".." in path.parts or "\\" in relative:
        raise ValueError(f"Invalid inventory path: {relative}")
    result = root.joinpath(*path.parts).resolve()
    result.relative_to(root)
    return result


def collect(args):
    repo = args.repo.resolve()
    archive = repo / "research/mac-lab"
    inventory = json.loads((archive / "inventory.json").read_bytes())
    roots = {
        k: v.resolve()
        for k, v in (
            ("multi-agent", args.study_root),
            ("visualizations", args.demo_source),
        )
        if v is not None
    }
    for root in roots.values():
        if not root.is_dir():
            raise ValueError(f"Missing source directory: {root}")
    output = args.output and args.output.resolve()
    destinations = set()
    original_count = 0
    databases = {}

    with ExitStack() as stack:

        def database(name):
            if name not in databases:
                path = roots["multi-agent"] / "onecrew-docker-lab/.local/ledger" / name
                databases[name] = stack.enter_context(
                    closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True))
                )
            return databases[name]

        def export(key):
            # Reproduce the original collector's two SQLite exports on the lab machine.
            if key.startswith("export/attempts/"):
                db = database("ledger.sqlite3")
                rows = []
                for request, operation, status, result in db.execute(
                    "SELECT request_key,operation,status,result FROM attempts "
                    "WHERE task_id=? ORDER BY rowid",
                    (key.split("/")[-1],),
                ):
                    rows.append(
                        dict(
                            request_key=request,
                            operation=json.loads(operation),
                            status=status,
                            result=json.loads(result) if result is not None else None,
                        )
                    )
                return encoded(rows)
            _, _, sid, revision = key.split("/")
            rev = int(revision.removeprefix("rev-").removesuffix(".json"))
            db = database("cli-sessions/sessions.sqlite3")
            db.row_factory = sqlite3.Row
            records = db.execute(
                "SELECT sid,rev,phase,goal,plan,advice,report,detail,cwd FROM jobs "
                "WHERE sid=? AND rev=?",
                (sid, rev),
            ).fetchall()
            if len(records) != 1:
                raise ValueError(f"Expected one job for {sid}, revision {rev}")
            job = dict(records[0])
            cwd = job.pop("cwd")
            job["handoffs"] = [
                dict(row)
                for row in db.execute(
                    "SELECT kind,role,text FROM events WHERE sid=? AND rev=? AND cwd=? "
                    "AND kind IN ('reply','assignment') ORDER BY rowid",
                    (sid, rev, cwd),
                )
            ]
            return encoded(job)

        if output:
            # A new output directory avoids overwriting a checkout or a previous run.
            output.mkdir(parents=False, exist_ok=False)
        try:
            for key, (relative, expected) in inventory.items():
                archived = member(repo, relative)
                namespace, name = key.split("/", 1)
                if (
                    key.startswith(("export/attempts/", "export/jobs/"))
                    and "multi-agent" in roots
                ):
                    data = export(key)
                    original_count += 1
                elif namespace in roots and "#" not in name:
                    data = member(roots[namespace], name).read_bytes()
                    original_count += 1
                else:
                    data = archived.read_bytes()
                if hashlib.sha256(data).hexdigest() != expected:
                    raise ValueError(f"SHA-256 mismatch for {key}")
                if output and relative not in destinations:
                    target = member(output, relative)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(data)
                    target.chmod(archived.stat().st_mode & 0o777)
                destinations.add(relative)
            if output:
                for name in ("inventory.json", "README.md"):
                    shutil.copy2(archive / name, output / "research/mac-lab" / name)
        except BaseException:
            if output:
                shutil.rmtree(output)
            raise
    print(
        f"Verified {len(inventory)} inventory entries, {len(destinations)} distinct paths; "
        f"{original_count} entries collected from local inputs."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repo",
        type=Path,
        default=ROOT,
        help="Research checkout (default: this clone)",
    )
    parser.add_argument(
        "--study-root", type=Path, help="Optional original multi-agent directory"
    )
    parser.add_argument(
        "--demo-source", type=Path, help="Optional original visualization directory"
    )
    parser.add_argument(
        "--output", type=Path, help="Collect into a new directory; default: verify only"
    )
    try:
        collect(parser.parse_args())
    except (OSError, ValueError, sqlite3.Error) as exc:
        sys.exit(str(exc))
