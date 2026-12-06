"""Content and provenance checks shared by the Docker supervisor and archive viewer."""
import hashlib
import re
from pathlib import Path

from ..ledger import LedgerError, content_hash

CHAPTERS = tuple(range(12, 16))
READERS = {f"reader-{n}": f"trich_{n}.md" for n in CHAPTERS}
FINAL = ("00_TONG_QUAN.md", "16_dinh_chinh.md")
REVIEW = "NV.md"
SELECTOR = "plan-ns:tong-hop-he-thong-docker"
REVISION_SHA = "8f72dd98322f4d4be348689b7a1f720788cb50b77ac7d79d404d5b3b68e849d6"
BASE = "87dcc6c2d0e9fe54e47091df0aa38eb35d44923f"
REVIEW_MODEL = "gpt-6.2-sol"


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def final_digest(files):
    h = hashlib.sha256()
    for name in FINAL:
        h.update(name.encode() + b"\0" + files[name]["text"].encode() + b"\0")
    return h.hexdigest()


def identity(report):
    return tuple(report[k] for k in ("task_id", "attempt", "session_id"))


def add_file(report, name, text, origin):
    if name not in {*READERS.values(), *FINAL, REVIEW} or not text.strip():
        raise LedgerError("Unexpected or empty deliverable.")
    report["files"][name] = dict(text=text, sha256=digest(text), origin=origin, run=list(identity(report)))


def accept_readers(report):
    trace = report["trace"]
    if trace["session_id"] != report["session_id"] or trace["unexpected_agent_calls"]:
        raise LedgerError("Unexpected subagent or session.")
    calls = trace["calls"]
    if sorted(c["role"] for c in calls) != sorted(READERS):
        raise LedgerError("Expected exactly one reader call per chapter.")
    for call in calls:
        replies = [e for e in trace["events"] if e["direction"] == "reply" and e["call_id"] == call["id"]]
        models = trace["evidence"].get(call["id"], {}).get("models", [])
        if models != ["claude-sonnet-5-5"] or not replies:
            raise LedgerError("Missing Sonnet evidence or public reply for " + call["role"])
        reply = next((r for r in reversed(replies) if r["source"] == "SubagentHandback"), replies[-1])
        if reply["text"].lstrip().startswith("This agent's report was delivered"):
            raise LedgerError("Only a forwarding notice is available.")
        add_file(report, READERS[call["role"]], reply["text"], call["id"])


def verify(report, expected, *, rejected=False):
    contract = report.get("approved_contract")
    valid_plan = report["plan"]["sha"] == REVISION_SHA
    if contract is not None:
        valid_plan = (content_hash(contract) == report["plan"]["sha"] and
                      content_hash({k:v for k,v in contract.items() if k != "team"}) == REVISION_SHA)
    if identity(report) != tuple(expected) or report["source"] != BASE or not valid_plan:
        raise LedgerError("Archive belongs to another execution.")
    files = report["files"]
    if set(files) != {*READERS.values(), *FINAL, REVIEW}:
        raise LedgerError("The archive does not contain all seven deliverables.")
    for entry in files.values():
        if entry["run"] != list(expected) or digest(entry["text"]) != entry["sha256"]:
            raise LedgerError("Artifact identity or SHA-256 mismatch.")
    trace = report["trace"]
    if trace["session_id"] != report["session_id"] or trace["unexpected_agent_calls"]:
        raise LedgerError("Exchange belongs to a different session.")
    ids = [c["id"] for c in trace["calls"]]
    if len(set(ids)) != len(ids):
        raise LedgerError("Two reader calls share an identity.")
    for c in report["trace"]["calls"]:
        if c["role"] not in READERS:
            raise LedgerError("Unexpected reader role.")
        assignments = [e["text"] for e in trace["events"] if e["direction"] == "assignment" and e["call_id"] == c["id"]]
        if (len(assignments) != 1 or not assignments[0].strip()
                or trace["evidence"].get(c["id"], {}).get("models") != ["claude-sonnet-5-5"]):
            raise LedgerError("Missing original assignment or Sonnet model evidence.")
        if contract and assignments != [contract["team"]["agents"][c["role"]]]:
            raise LedgerError("Lời giao khác bản đã duyệt.")
        item = files[READERS[c["role"]]]
        if item["text"].lstrip().startswith("This agent's report was delivered"):
            raise LedgerError("A forwarding notice cannot serve as a reader artifact.")
        if item["origin"] != c["id"] or not any(
            e["direction"] == "reply" and e["call_id"] == c["id"] and e["text"] == item["text"]
            for e in report["trace"]["events"]
        ):
            raise LedgerError("Reader file differs from its public handback.")
    if sorted(c["role"] for c in report["trace"]["calls"]) != sorted(READERS):
        raise LedgerError("Missing or duplicate reader.")
    review = report["reviews"][-1]
    verdict = "CHẶN" if rejected else "KHÔNG CHẶN"
    rounds = 1 if contract else 3
    if contract and len(report["reviews"]) != 1:
        raise LedgerError("Expected one final review.")
    if rejected and (len(report["reviews"]) != rounds or len({r["thread"] for r in report["reviews"]}) != rounds
                     or len(report["checks"]["m2"]) != rounds
                     or any(c["code"] != 1 for c in report["checks"]["m2"])):
        raise LedgerError("An incomplete review cannot be archived as three blocking verdicts.")
    if (review["model"] != REVIEW_MODEL or review["digest"] != final_digest(files)
            or review["text"] != files[REVIEW]["text"] or not review["thread"] or files[REVIEW]["origin"] != review["thread"]
            or re.findall(r"(?m)^Phán quyết: (KHÔNG CHẶN|CHẶN)[ \t]*$", review["text"]) != [verdict]
            or f"Bản tài liệu: {review['digest']}" not in review["text"]
            or report["checks"]["m1"][-1]["code"] != 0 or report["checks"]["m2"][-1]["code"] != int(rejected)):
        raise LedgerError("Missing passing checks or independent review on the final bytes.")


def export(report, expected, directory):
    verify(report, expected, rejected=report["status"] == "REVIEW_BLOCKED")
    if report["status"] not in ("PASS", "REVIEW_BLOCKED") or report["cleanup"] != "removed":
        raise LedgerError("Removal is not confirmed.")
    write_export(report, directory)


def write_export(report, directory, extra=None):
    import json
    p = Path(directory)
    p.mkdir(mode=0o700, parents=True, exist_ok=True)
    payloads = {k: v["text"] for k, v in report["files"].items()}
    payloads.update(extra or {})
    payloads["onecrew-history.json"] = json.dumps(report, ensure_ascii=False)
    for name, text in payloads.items():
        target = p / name
        data = text.encode()
        if target.exists():
            if target.is_symlink() or target.read_bytes() != data:
                raise LedgerError("Another export occupies this path.")
        else:
            with target.open("xb") as file:
                file.write(data)
