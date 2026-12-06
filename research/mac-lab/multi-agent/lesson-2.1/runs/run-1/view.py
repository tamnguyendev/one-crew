"""view.py <log.jsonl>: print each tool call of one session as a single line, and the result line (seconds, USD) at the end.
Works while the session is still running (the log is written line by line)."""
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")
for line in open(sys.argv[1], encoding="utf-8"):
    try:
        ev = json.loads(line)
    except ValueError:
        continue
    msg = ev.get("message")
    for b in (msg.get("content") if isinstance(msg, dict) and isinstance(msg.get("content"), list) else []):
        if b.get("type") == "tool_use":
            print(f"{b['name']:<6} {str(b.get('input'))[:110]}")
    if ev.get("type") == "result":
        print(f"RESULT: {ev.get('subtype')}, {ev.get('duration_ms', 0) / 1000:.1f}s, "
              f"{ev.get('num_turns')} turns, {ev.get('total_cost_usd', 0):.3f} USD")
