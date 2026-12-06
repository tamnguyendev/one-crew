"""Verify the published workflow projection at a Git revision, optionally against local raw snapshots."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
PREFIX = "research/mac-lab/lab-evidence/ledger-audit/"
ALLOWED_FIELDS = set(
    "planned_reader_roles dispatch continuation structured_edits_match_lead_reply cli_returns check_exit_codes reviews stop_reason archived_before_cleanup parent_session_matches events readers unexpected_calls reader_call direction channel offset_ms role linked_to_session dispatch_matches_lead_assignment observed_models stored_handoff_matches_reply stored_handoff_matches_origin handoff_checksum_valid parent_snapshot parent_revision_matches trace_matches_parent inherited_dispatch restored_handoffs_identical final_outputs_compared final_outputs_changed call_number result_body_present result_id_present m1 m2 verdict recorded_model bound_to_snapshot_outputs review_cites_its_revision matches_saved_review snapshot same_final_outputs same_reviews".split()
)
values = set(
    "reader-12 reader-13 reader-14 reader-15 assignment reply cli-result lead-via-dispatch claude-sonnet-5-5 claude-opus-5-5 gpt-6.2-sol blocked not-blocked review-round-limit".split()
)


def validate(value, known):
    if isinstance(value, dict):
        assert set(value) <= ALLOWED_FIELDS
        for v in value.values():
            validate(v, known)
    elif isinstance(value, list):
        for v in value:
            validate(v, known)
    elif isinstance(value, str):
        assert value in values or value in known
    else:
        assert isinstance(value, (int, bool))


def verify(repo, ref, blobs):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args])

    tree = (
        git("rev-parse", "--verify", "--end-of-options", ref + "^{tree}")
        .decode()
        .strip()
    )

    inventory = json.loads(git("show", tree + ":research/mac-lab/inventory.json"))
    hashes = {path: expected for path, expected in inventory.values()}

    def read(path):
        data = git("show", tree + ":" + path)
        if hashlib.sha256(data).hexdigest() != hashes[path]:
            raise ValueError("Inventory checksum mismatch: " + path)
        return json.loads(data)

    known_rows = [
        row
        for row in read(PREFIX + "records.json")
        if row["disposition"] == "workflow-only"
    ]
    result = read(PREFIX + "workflow-details.json")
    known = {row["sha256"] for row in known_rows}
    assert len(known_rows) == len(known) == 56 and set(result) == known
    for row in known_rows:
        fingerprint = row["sha256"]
        detail_record = result[fingerprint]
        validate(detail_record, known)
        receipt = read(row["path"])
        assert receipt["raw_sha256"] == fingerprint
        assert len(detail_record["reviews"]) == receipt["counts"].get("reviews", 0)
        assert set(detail_record["check_exit_codes"]) == {"m1", "m2"}
        if "dispatch" in detail_record:
            assert (
                len(detail_record["dispatch"]["readers"])
                == receipt["trace_counts"]["calls"]
            )
            assert (
                len(detail_record["dispatch"]["events"])
                == receipt["trace_counts"]["events"]
            )
        if blobs is None:
            continue
        raw = (blobs / fingerprint).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == fingerprint
        snapshot = json.loads(raw)
        assert (
            receipt["task_id"] == snapshot["task_id"]
            and receipt["attempt"] == snapshot["attempt"]
        )
        assert detail_record["check_exit_codes"] == {
            k: [x["code"] for x in vals] for k, vals in snapshot["checks"].items()
        }
        assert len(detail_record["reviews"]) == len(snapshot["reviews"])
        for key, detail in [
            ("trace", detail_record.get("dispatch")),
            (
                "inherited_trace",
                detail_record.get("continuation", {}).get("inherited_dispatch"),
            ),
        ]:
            if key not in snapshot:
                assert detail is None
                continue
            trace = snapshot[key]
            assert len(detail["readers"]) == len(trace["calls"])
            for event in detail["events"]:
                assert 1 <= event["reader_call"] <= len(trace["calls"])
            assert [
                (trace["calls"][event["reader_call"] - 1]["id"], event["direction"])
                for event in detail["events"]
            ] == [(event["call_id"], event["direction"]) for event in trace["events"]]
    mode = (
        "; also verified local source hashes, check results and event order"
        if blobs
        else " (public evidence only)"
    )
    print(f"{len(known)} workflow receipts and publication vocabulary verified{mode}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=ROOT)
    parser.add_argument(
        "--ref", default="HEAD", help="Git revision or tree (default: HEAD)"
    )
    parser.add_argument(
        "--blobs",
        type=Path,
        help="Optional local directory with the 56 original snapshots",
    )
    args = parser.parse_args()
    if not __debug__:
        sys.exit("Use Python without -O so all evidence checks run.")
    try:
        verify(args.repo, args.ref, args.blobs)
    except (
        KeyError,
        ValueError,
        AssertionError,
        OSError,
        subprocess.CalledProcessError,
    ) as exc:
        sys.exit("Verification failed: " + str(exc))
