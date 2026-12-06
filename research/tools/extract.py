"""Rebuild the published workflow projection using private, local snapshot files."""
import argparse
import ast
import datetime
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sha = lambda b: hashlib.sha256(b).hexdigest()
text_digest = lambda s: sha(s.encode())

READER_ROLES = {"reader-" + str(i) for i in range(12, 16)}
ALLOWED_MODELS = {"claude-sonnet-5-5", "claude-opus-5-5", "gpt-6.2-sol"}


def identity(snapshot):
    return [snapshot[k] for k in ("task_id", "attempt", "session_id")]


def obj(s):
    return json.loads(s.strip().removeprefix("```json").removesuffix("```").strip())


def final_digest(snapshot, final_files):
    files = snapshot["files"]
    if not all(n in files for n in final_files):
        return None
    return sha(
        b"".join(
            n.encode() + b"\0" + files[n]["text"].encode() + b"\0" for n in final_files
        )
    )


def checked_models(observed):
    assert isinstance(observed, list) and set(observed) <= ALLOWED_MODELS
    return observed


def trace(trace_data, snapshot, original, assign, reader_files):
    calls = trace_data["calls"]
    events_in_order = trace_data["events"]
    call_numbers = {call["id"]: i for i, call in enumerate(calls, 1)}
    assert len(call_numbers) == len(calls)

    def instant(event):
        return datetime.datetime.fromisoformat(event["at"])

    first = instant(events_in_order[0]) if events_in_order else None
    result = {
        "parent_session_matches": trace_data["session_id"] == original["session_id"],
        "events": [],
        "readers": [],
        "unexpected_calls": len(trace_data["unexpected_agent_calls"]),
    }
    for event in events_in_order:
        assert event["role"] in READER_ROLES and event["direction"] in (
            "assignment",
            "reply",
        )
        assert event["role"] == calls[call_numbers[event["call_id"]] - 1]["role"]
        channel = {
            "Claude CLI.result": "cli-result",
            "Claude lead result / OneCrew dispatch": "lead-via-dispatch",
        }[event["source"]]
        result["events"].append(
            dict(
                reader_call=call_numbers[event["call_id"]],
                direction=event["direction"],
                channel=channel,
                offset_ms=round((instant(event) - first).total_seconds() * 1000),
            )
        )
    for call in calls:
        role = call["role"]
        assert role in READER_ROLES
        events = [event for event in events_in_order if event["call_id"] == call["id"]]
        tickets = [
            event["text"] for event in events if event["direction"] == "assignment"
        ]
        answers = [event["text"] for event in events if event["direction"] == "reply"]
        artifact = snapshot["files"].get(reader_files[role])
        row = {
            "role": role,
            "linked_to_session": call["parent_session"] == trace_data["session_id"],
        }
        if tickets and role in assign:
            row["dispatch_matches_lead_assignment"] = tickets == [assign[role]]
        if call["id"] in trace_data["evidence"]:
            row["observed_models"] = checked_models(
                trace_data["evidence"][call["id"]]["models"]
            )
        if artifact and answers:
            row["stored_handoff_matches_reply"] = answers == [artifact["text"]]
            row["stored_handoff_matches_origin"] = artifact["origin"] == call[
                "id"
            ] and artifact["run"] == identity(original)
            row["handoff_checksum_valid"] = artifact["sha256"] == text_digest(
                artifact["text"]
            )
        result["readers"].append(row)
    return result


def extract(repo, blobs):
    folder = repo / "research/mac-lab/lab-evidence/ledger-audit"
    rows = json.loads((folder / "records.json").read_bytes())
    snapshots = {}
    for row in rows:
        if row["disposition"] != "workflow-only":
            continue
        fingerprint = row["sha256"]
        if not re.fullmatch("[a-f0-9]{64}", fingerprint):
            raise ValueError("Invalid snapshot fingerprint")
        data = (blobs / fingerprint).read_bytes()
        if sha(data) != fingerprint:
            raise ValueError("Wrong snapshot fingerprint: " + fingerprint)
        snapshots[fingerprint] = json.loads(data)
    assert len(snapshots) == 56
    finals = {
        tuple(identity(snapshot)): (fingerprint, snapshot)
        for fingerprint, snapshot in snapshots.items()
        if snapshot["status"] in ("PASS", "REVIEW_BLOCKED")
    }
    assert len(finals) == 2
    # Read the archived runner's output ordering without importing or running it.
    schema = repo / "research/mac-lab/checkouts/runner/onecrew/v2/synthesis_history.py"
    names = {
        n.targets[0].id: ast.literal_eval(n.value)
        for n in ast.parse(schema.read_bytes()).body
        if isinstance(n, ast.Assign)
        and isinstance(n.targets[0], ast.Name)
        and n.targets[0].id in ("FINAL", "REVIEW")
    }
    final_files, review_file = names["FINAL"], names["REVIEW"]
    original = next(
        snapshot
        for fingerprint, snapshot in finals.values()
        if not snapshot.get("parent")
    )
    reader_files = {
        call["role"]: name
        for call in original["trace"]["calls"]
        for name, artifact in original["files"].items()
        if artifact["origin"] == call["id"]
    }
    assert set(reader_files) == READER_ROLES
    projection = {}
    for fingerprint, snapshot in sorted(snapshots.items()):
        detail = {}
        parent = None
        if snapshot.get("parent"):
            parent = finals[tuple(snapshot["parent"])]
        if "lead_assignments_raw" in snapshot:
            assignments = obj(snapshot["lead_assignments_raw"])
            assert set(assignments) == READER_ROLES
            detail["planned_reader_roles"] = sorted(assignments)
        if "trace" in snapshot:
            detail["dispatch"] = trace(
                snapshot["trace"],
                snapshot,
                snapshot,
                obj(snapshot["lead_assignments_raw"])
                if snapshot.get("lead_assignments_raw")
                else {},
                reader_files,
            )
        if parent:
            parent_hash, parent_report = parent
            assert snapshot["parent_digest"] == final_digest(parent_report, final_files)
            detail["continuation"] = {
                "parent_snapshot": parent_hash,
                "parent_revision_matches": True,
            }
            if "inherited_trace" in snapshot:
                detail["continuation"]["trace_matches_parent"] = (
                    snapshot["inherited_trace"] == parent_report["trace"]
                )
                detail["continuation"]["inherited_dispatch"] = trace(
                    snapshot["inherited_trace"],
                    snapshot,
                    parent_report,
                    obj(parent_report["lead_assignments_raw"]),
                    reader_files,
                )
            detail["continuation"]["restored_handoffs_identical"] = sorted(
                r
                for r, n in reader_files.items()
                if n in snapshot["files"]
                and snapshot["files"][n] == parent_report["files"][n]
            )
            detail["continuation"]["final_outputs_compared"] = sum(
                n in snapshot["files"] for n in final_files
            )
            detail["continuation"]["final_outputs_changed"] = sum(
                snapshot["files"][n]["text"] != parent_report["files"][n]["text"]
                for n in final_files
                if n in snapshot["files"]
            )
        if "edits" in snapshot and "lead_reply" in snapshot:
            detail["structured_edits_match_lead_reply"] = (
                obj(snapshot["lead_reply"]) == snapshot["edits"]
            )
        detail["cli_returns"] = []
        for i, call in enumerate(snapshot["calls"], 1):
            record = {"call_number": i}
            if "public_result" in call:
                record["result_body_present"] = bool(call["public_result"])
            if "observed" in call:
                record["observed_models"] = checked_models(call["observed"])
            if call.get("result_id"):
                record["result_id_present"] = True
            if len(record) > 1:
                detail["cli_returns"].append(record)
        detail["check_exit_codes"] = {
            k: [x["code"] for x in vals] for k, vals in snapshot["checks"].items()
        }
        assert set(detail["check_exit_codes"]) == {"m1", "m2"}
        detail["reviews"] = []
        for review in snapshot["reviews"]:
            trace_data = review["text"]
            m = re.findall(r"(?m)^Phán quyết: (KHÔNG CHẶN|CHẶN)[ \t]*$", trace_data)
            assert len(m) == 1
            rfile = snapshot["files"].get(review_file)
            detail["reviews"].append(
                dict(
                    verdict="blocked" if m == ["CHẶN"] else "not-blocked",
                    recorded_model=checked_models([review["model"]])[0],
                    bound_to_snapshot_outputs=review["digest"]
                    == final_digest(snapshot, final_files),
                    review_cites_its_revision=f"Bản tài liệu: {review['digest']}"
                    in trace_data,
                    matches_saved_review=bool(
                        rfile
                        and rfile["text"] == trace_data
                        and rfile["origin"] == review["thread"]
                    ),
                )
            )
        if snapshot.get("error"):
            assert (
                snapshot["error"]
                == "Final business review did not pass within three rounds."
            )
            detail["stop_reason"] = "review-round-limit"
        if snapshot.get("archive_before_removal"):
            archived_hash = snapshot["archive_before_removal"]
            parent_report = snapshots[archived_hash]
            assert (
                parent_report["status"] == "ARCHIVED"
                and identity(parent_report) == identity(snapshot)
                and snapshot["cleanup"] == "removed"
            )
            detail["archived_before_cleanup"] = {
                "snapshot": archived_hash,
                "same_final_outputs": final_digest(parent_report, final_files)
                == final_digest(snapshot, final_files),
                "same_reviews": parent_report["reviews"] == snapshot["reviews"],
            }
        projection[fingerprint] = detail

    return projection


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=ROOT)
    parser.add_argument(
        "--blobs",
        type=Path,
        required=True,
        help="Local directory containing the 56 original snapshots",
    )
    parser.add_argument(
        "--output", type=Path, help="Optional new JSON file; default: compare only"
    )
    args = parser.parse_args()
    if not __debug__:
        sys.exit("Use Python without -O so all evidence checks run.")
    try:
        projection = extract(args.repo, args.blobs)
        result = (json.dumps(projection, ensure_ascii=False, indent=2) + "\n").encode()
        reference = (
            args.repo
            / "research/mac-lab/lab-evidence/ledger-audit/workflow-details.json"
        )
        if result != reference.read_bytes():
            sys.exit("Projection differs from the published reference.")
        if args.output:
            with args.output.open("xb") as output:
                output.write(result)
        print(
            f"{len(projection)} snapshots rebuilt; output matches the published JSON byte for byte."
        )
    except (ValueError, OSError, KeyError, AssertionError) as exc:
        sys.exit("Extraction failed: " + str(exc))
