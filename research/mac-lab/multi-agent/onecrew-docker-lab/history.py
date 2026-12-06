"""Export only delegation messages and tool evidence from a single native Claude session."""
import json
import re
import sys
from pathlib import Path

ROLES = {"executor", "reviewer"}
RECEIPT = "This agent's report was delivered to you as a message from "


def rows(path):
    if not path.is_file():
        return []
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def blocks(row):
    value = (row.get("message") or {}).get("content")
    return value if isinstance(value, list) else []


def message_text(value):
    if isinstance(value, str):
        return value
    return "\n".join(b["text"] for b in value or []
                     if isinstance(b, dict) and b.get("type") == "text" and isinstance(b.get("text"), str))


def history(records, session_id):
    calls, by_agent, candidates = {}, {}, []
    unexpected = 0
    for order, row in enumerate(records):
        if row.get("sessionId") != session_id or row.get("isSidechain"):
            continue
        tool_result = row.get("toolUseResult")
        if not isinstance(tool_result, dict):
            tool_result = {}
        for b in blocks(row):
            if not isinstance(b, dict):
                continue
            if row.get("type") == "assistant" and b.get("type") == "tool_use" and b.get("name") in ("Agent", "Task"):
                args = b.get("input", {})
                if args.get("subagent_type") in ROLES and b.get("id"):
                    calls[b["id"]] = {"role": args["subagent_type"], "text": args.get("prompt", ""),
                                      "order": order, "at": row.get("timestamp"), "id": b["id"]}
                else:
                    unexpected += 1
            if row.get("type") == "user" and b.get("type") == "tool_result" and b.get("tool_use_id") in calls:
                key = b["tool_use_id"]
                child = tool_result.get("agentId")
                if child:
                    by_agent.setdefault(child, set()).add(key)
                    calls[key]["agent_id"] = child
                if not b.get("is_error") and tool_result.get("status") == "completed":
                    value = message_text(tool_result.get("content") or b.get("content"))
                    value = re.sub(r"<tools-used-before-summary>[\s\S]*?</tools-used-before-summary>", "", value).strip()
                    candidates.append((order, row, key, child, row.get("uuid") or key, "tool_result", value))
        att = row.get("attachment") or {}
        origin = att.get("origin") or {}
        if att.get("type") != "queued_command":
            continue
        if (origin.get("kind") == "peer" and origin.get("handback") is True
                and origin.get("senderTaskId") and origin.get("from") == origin["senderTaskId"]
                and origin.get("handbackToolUseId") and isinstance(origin.get("handbackReportText"), str)):
            candidates.append((order, row, None, origin["senderTaskId"], origin["handbackToolUseId"],
                               "peer_handback", origin["handbackReportText"]))
        if origin.get("kind") == "task-notification" and origin.get("producer") == "session-task":
            raw = att.get("prompt") or ""
            header, _, result = raw.partition("<result>")
            call = re.search(r"<tool-use-id>([^<]+)</tool-use-id>", header)
            agent = re.search(r"<task-id>([^<]+)</task-id>", header)
            if call and agent and "<status>completed</status>" in header and "</result>" in result:
                candidates.append((order, row, call[1], agent[1], row.get("uuid"), "task_notification",
                                   result.rsplit("</result>", 1)[0].strip()))

    events = [{"order": c["order"], "at": c["at"], "direction": "assignment", "from": "main", "to": c["role"],
               "agent_id": c.get("agent_id"), "call_id": c["id"], "source": "Agent.tool_use",
               "source_id": c["id"], "text": c["text"]} for c in calls.values()]
    replies, seen, receipts = [], set(), []
    for order, row, call_id, agent_id, source_id, source, text in candidates:
        linked = by_agent.get(agent_id, set())
        if call_id is None and len(linked) == 1:
            call_id = next(iter(linked))
        call = calls.get(call_id)
        if not call or not text or (agent_id and call.get("agent_id") not in (None, agent_id)):
            continue
        if text.strip().startswith(RECEIPT) and "SubagentHandback call" in text:
            receipts.append({"call_id": call_id, "source": source, "status": "delivery_receipt_only"})
            continue
        signature = (source, call_id, source_id or row.get("uuid") or order)
        if signature in seen:
            continue
        seen.add(signature)
        replies.append({"order": order, "at": row.get("timestamp"), "direction": "reply",
                        "from": call["role"], "to": "main", "agent_id": agent_id or call.get("agent_id"),
                        "call_id": call_id, "source_id": source_id, "source": source, "text": text})
    # Native handbacks are authoritative. A completion notification can mirror the same body.
    peer_texts = {(r["call_id"], r["text"].strip()) for r in replies if r["source"] == "peer_handback"}
    events.extend(r for r in replies if r["source"] == "peer_handback"
                  or (r["call_id"], r["text"].strip()) not in peer_texts)
    return {"events": sorted(events, key=lambda x: x["order"]), "receipts": receipts,
            "calls": list(calls.values()), "unexpected_agent_calls": unexpected}


def bash_evidence(records):
    commands, models = {}, set()
    for row in records:
        msg = row.get("message") or {}
        if row.get("type") == "assistant" and msg.get("model"):
            models.add(msg["model"])
        for b in blocks(row):
            if not isinstance(b, dict):
                continue
            if row.get("type") == "assistant" and b.get("type") == "tool_use" and b.get("name") == "Bash":
                commands[b["id"]] = {"command": (b.get("input") or {}).get("command", ""), "tool_use_id": b["id"]}
            if row.get("type") == "user" and b.get("type") == "tool_result" and b.get("tool_use_id") in commands:
                command = commands[b["tool_use_id"]]
                text = message_text(b.get("content"))
                command["reported_error"] = bool(b.get("is_error"))
                command["suites"] = [{"tests": int(m[1]), "outcome": m[2]} for m in
                                     re.finditer(r"(?m)^Ran (\d+) tests? in [^\n]+\n\s*(OK|FAILED)\b", text)]
                command["vnd_example_in_output"] = bool(re.search(r"(?m)^['\"]?1\.000 VND['\"]?\s*$", text))
    return {"models": sorted(models), "bash": list(commands.values())}


def native_export(session_id):
    files = list((Path.home() / ".claude" / "projects").glob("*/" + session_id + ".jsonl"))
    if len(files) != 1:
        return {"events": [], "receipts": [], "calls": [], "evidence": {}, "trace_status": "main_transcript_missing"}
    records = rows(files[0])
    out = history(records, session_id)
    evidence = {"main": bash_evidence(records)}
    for c in out["calls"]:
        child = c.get("agent_id", "")
        if child and re.fullmatch(r"[\w-]+", child):
            transcript = files[0].parent / session_id / "subagents" / ("agent-" + child + ".jsonl")
            evidence[c["id"]] = bash_evidence(rows(transcript))
    return dict(out, evidence=evidence, trace_status="main_transcript_read")


if __name__ == "__main__":
    print(json.dumps(native_export(sys.argv[1]), ensure_ascii=False))
