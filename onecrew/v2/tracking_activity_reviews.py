"""Read the reviews explicitly bound to a task and its immutable solution revision."""
import json
import re

from ..ledger import LedgerError, content_hash
from ..snapshots import scoped_path
from . import tracking_text
from .diagnostics import redact
from .tracking import clean
from .tracking_activity_diff import text_hash


REVIEW_LIMIT = 80
_SHA = re.compile(r"[0-9a-f]{64}")
_LABEL = re.compile(r"^(PASS|FAIL|INCONCLUSIVE)(?=\s*(?:[:.—–-]|$)|\s*\n)", re.I)
_SCOPED_REVIEW = re.compile(r"^PASS is (?:a|the) (?:scoped )?review assessment\b", re.I)
_ADVERSE_CODE = re.compile(r"\b(?:FAIL(?:ED)?|INCONCLUSIVE)\b", re.I)
_TEST_SCOPE = r"(?:unit|smoke|integration)\s+(?:tests?|checks?|suite)"
_ONLY_TESTS = re.compile(
    rf"\b(?:only\s+(?:the\s+)?{_TEST_SCOPE}|{_TEST_SCOPE}\s+(?:only|alone))\b", re.I)
_FINAL_OUTCOME = re.compile(
    r"(?:^|[.;\n])\s*(?:the\s+)?(?:final|overall)\s+(?:review\s+)?(?:verdict|decision|result|outcome)"
    r"(?:\s+(?:for|on)\s+(?:this|the(?:\s+current)?)\s+(?:revision|candidate|change|task|patch))?"
    r"\s*(?::|=|\bis\b|\bremains\b)\s*(PASS|FAIL|INCONCLUSIVE)\b(?=\s*(?:[.;\n]|$))", re.I)
_CHECKS_PASSED = re.compile(
    r"(?:all |\d+ )?(?:scoped |applicable |acceptance |requested |required )?"
    r"(?:checks|tests|criteria|requirements) (?:have |were |are )?(?:passed|met|satisfied|green)[.!]?", re.I)
_UNCERTAIN = re.compile(
    r"\b(?:fail(?:s|ed|ing|ures?)?|inconclusive|uncertain|unknown|pending|conditional(?:ly)?|"
    r"if|unless|until|but|however|except|would|could|might|cannot|unverified|unmet|"
    r"rejected|denied|withdrawn|revoked|incomplete|provisional|unconfirmed|"
    r"not(?! (?:approval|acceptance|authorization)\b))\b|\?", re.I)
_STATUS = {
    "queued": "Đang chờ review",
    "running": "Đang review",
    "waiting_input": "Review chờ xác minh",
    "completed": "Đã trả kết quả review",
    "cancelled": "Đã hủy lượt review",
    "failed": "Lượt review gặp lỗi",
}


def display_outcome(verdict, findings):
    """Interpret an advisory receipt for the activity view, before any display truncation."""
    value = verdict.strip()
    code = value.removesuffix(".").upper()
    findings = findings.strip() if isinstance(findings, str) else ""
    reported = _LABEL.match(findings)
    label = _LABEL.match(value)
    if label and label[1].upper() != "PASS":
        return label[1].upper()
    if code == "CHANGES REQUESTED":
        return "FAIL"
    if not (label or _SCOPED_REVIEW.match(value)):
        return None
    # A named subset can pass even when the reviewer explicitly fails the revision.
    # Prefer the declared whole-revision result only when the scopes are distinct.
    evidence = value + "\n" + findings
    if re.fullmatch(r"(?:.*[.;\n]\s*)?(?:overall|final)\s+(?:review\s+)?verdict\s*:\s*changes requested[.!]?\s*", findings, re.I | re.S):
        return "FAIL"
    # The verdict line passes a named test subset and the findings, which claim no PASS of their own, declare the final verdict FAIL: the scopes are
    # distinct, so the final one stands. Any other conflict stays unclear (None). Only FAIL: this never turns anything into PASS.
    if (not reported and re.search(_TEST_SCOPE, value, re.I)
            and {match.upper() for match in _FINAL_OUTCOME.findall(evidence)} == {"FAIL"}):
        return "FAIL"
    if re.search(r"\b(?:changes?\s+requested|request(?:ed)?\s+changes?)\b", evidence, re.I):
        return None
    if re.search(r"\b(?:review|verdict|decision)\s+(?:(?:is|was|remains|still)\s+)*pending\b|\bpending\s+review\b", evidence, re.I):
        return None
    if re.search(_TEST_SCOPE, value, re.I) and not _ONLY_TESTS.search(value) and not _FINAL_OUTCOME.search(evidence):
        return None
    adverse = {match.upper() for match in _ADVERSE_CODE.findall(evidence)}
    if _ONLY_TESTS.search(value):
        final = {match.upper() for match in _FINAL_OUTCOME.findall(evidence)}
        if len(final) == 1 and final == adverse:
            return next(iter(final))
        return None
    # Other mixed verdicts are ambiguous. Check the full text, including conclusions
    # we don't recognise grammatically; never use two local PASS labels as a tie-breaker.
    if adverse or _ONLY_TESTS.search(findings):
        return None
    if code == "PASS":
        return code
    if _UNCERTAIN.search(value):
        return None
    # Prose mentioning PASS can be a hypothesis. Require a second explicit declaration
    # in findings or a complete, affirmative check result in the verdict itself.
    if reported:
        return "PASS"  # conflicting or explicitly partial declarations were excluded above
    explanation = value[4:].lstrip(" \t\r\n:—–-.")
    return "PASS" if _CHECKS_PASSED.fullmatch(explanation) else None


def review_items(conn, task_id, project_id):
    """Use v1's solution binding, or a review packet with an explicit task and candidate SHA.

    The task, conversation, selected solution and frozen request are checked on the same
    read transaction. A conversation can contain successive reviews of different artifacts.
    """
    tables = {r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name IN "
        "('consultations','conversations','solutions','solution_bindings')")}
    if not {"consultations", "conversations", "solutions"} <= tables:
        return []
    native = ("EXISTS (SELECT 1 FROM solution_bindings b WHERE b.task_id=t.id "
              "AND b.conversation=c.id AND b.solution=s.id AND b.revision=s.revision)"
              if "solution_bindings" in tables else "0")
    # Apply task scoping before the limit so reviews from other work cannot hide this job.
    # solution.detail is normally prose; only a structured packet may establish a binding.
    rows = conn.execute(f"""
        WITH pinned AS (
            SELECT q.rowid AS sequence, q.id, q.payload AS request, q.state, s.id AS solution,
                   s.revision, s.payload AS content, c.current_solution,
                   CASE WHEN json_valid(s.payload) THEN json_extract(s.payload,'$.detail') END AS detail,
                   {native} AS native_bound
              FROM tasks t JOIN conversations c ON c.project_id=t.project_id
              JOIN consultations q ON q.conversation=c.id
              JOIN solutions s ON s.conversation=c.id AND s.id=(
                    CASE WHEN json_valid(q.payload) THEN json_extract(q.payload,'$.solution') END)
             WHERE t.id=:task AND t.project_id=:project
               AND s.revision=(CASE WHEN json_valid(q.payload) THEN json_extract(q.payload,'$.revision') END)
               AND length(s.payload)<=40000 AND length(q.payload)<=200000 AND length(q.state)<=200000
        ), linked AS (
            SELECT *, CASE WHEN json_valid(detail) THEN json_extract(detail,'$.task') END AS named_task,
                      CASE WHEN json_valid(detail) THEN json_extract(detail,'$.candidate_sha256') END AS candidate
              FROM pinned
        )
        SELECT * FROM linked WHERE named_task=:task OR (native_bound AND named_task IS NULL)
         ORDER BY sequence DESC LIMIT :limit
    """, {"task": task_id, "project": project_id, "limit": REVIEW_LIMIT})
    items = []
    for row in rows:
        candidate = row["candidate"]
        if candidate is not None or not row["native_bound"]:
            if not isinstance(candidate, str) or not _SHA.fullmatch(candidate):
                continue
        try:
            request, state = json.loads(row["request"]), json.loads(row["state"])
            # Verify the very content the provider received, not just a matching id in free text.
            if not isinstance(state, dict) or content_hash(request["solution_content"]) != row["revision"]:
                continue
            if content_hash(json.loads(row["content"])) != row["revision"]:
                continue
            packet = json.loads(row["detail"]) if row["named_task"] is not None else {}
            path = scoped_path(packet["path"]) if "path" in packet else None
            if path is not None and clean(redact(path)[0], 400) != path:
                continue
            if "candidate_source" in packet:
                source = packet["candidate_source"]
                if not isinstance(source, str) or text_hash(source) != candidate:
                    continue
        except (LedgerError, ValueError, TypeError, KeyError, RecursionError):
            continue
        status = state.get("status")
        if not isinstance(status, str) or status not in _STATUS:
            continue
        route = request.get("route")
        if not isinstance(route, dict) or not isinstance(route.get("provider"), str):
            continue
        when = state.get("created_at")
        if status in ("completed", "failed", "cancelled"):
            when = state.get("completed_at")
        elif status == "running" and isinstance(state.get("runner"), dict):
            when = state["runner"].get("started_at")
        item = {
            "id": "review:" + row["id"], "kind": "review", "actor": clean(route["provider"], 40),
            "at": clean(when, 40), "requested_at": clean(state.get("created_at"), 40),
            "summary": tracking_text.t(_STATUS[status]), "status": status,
            "candidate": candidate, "consultation_id": row["id"], "solution_revision": row["revision"],
            "stale": row["current_solution"] != row["solution"],
        }
        if path is not None:
            item["path"] = path
        dispatch = packet.get("claude_dispatch")
        if isinstance(dispatch, str) and dispatch and dispatch == packet.get("claude_original_note"):
            item["dispatch_note_sha256"] = text_hash(dispatch)
        # A reserved/running consultation has no verdict. A failed transport is also
        # different from a reviewer's FAIL on the submitted code.
        output = state.get("output")
        if status == "completed" and isinstance(output, dict):
            if isinstance(output.get("verdict"), str):
                item["verdict"] = clean(redact(output["verdict"])[0], 5000)
                item["verdict_code"] = display_outcome(output["verdict"], output.get("findings"))
            if isinstance(output.get("findings"), str):
                item["detail"] = clean(redact(output["findings"])[0], 1400)
        items.append(item)
    return items
