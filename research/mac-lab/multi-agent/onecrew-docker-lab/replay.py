"""Replay the same two-report input through the CLI pane and the lab history reader."""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
import uuid
from pathlib import Path

from history import history
from sandbox import ROOT, sh


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    fixture_dir = ROOT / "fixtures"
    parser.add_argument("--plugin", type=Path, default=fixture_dir / "prototype-register.tsx")
    args = parser.parse_args()
    plugin = args.plugin.resolve()
    fixture_path = fixture_dir / "reviewer-two-reports.json"
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    result = sh("node", fixture_dir / "replay.cjs", plugin, require=False)
    stages = [{"status": status, "stage": stage, "visible": int(count), "expected": int(total)}
              for status, stage, count, total in re.findall(
                  r"(?m)^(PASS|FAIL) \| (.+?) \| (\d+)/(\d+) expected timeline entries$", result.stdout)]
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]
    folder = ROOT / "runs" / "fixture" / stamp
    os.umask(0o077)
    folder.mkdir(parents=True)
    export = history(fixture["journal"], fixture["sessionId"])
    stored = folder / "history.json"
    stored.write_text(json.dumps(export, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    reopened = json.loads(stored.read_text(encoding="utf-8"))
    actual = [{"sourceId": e["source_id"], "from": e["from"], "to": e["to"], "text": e["text"]}
              for e in reopened["events"]]
    reader_ok = (actual == fixture["expectedHistory"] and len(reopened["receipts"]) == 1
                 and reopened["receipts"][0]["status"] == "delivery_receipt_only")
    pane = "PASS" if len(stages) == 3 and result.returncode == 0 else "FAIL" if result.returncode == 1 and len(stages) == 3 else "UNAVAILABLE"
    report = {"input": "synthetic, one reviewer call with two distinct handbacks and a forwarding receipt",
              "fixture_sha256": hashlib.sha256(fixture_path.read_bytes()).hexdigest(),
              "plugin_sha256": hashlib.sha256(plugin.read_bytes()).hexdigest(), "prototype_exit": result.returncode,
              "prototype_status": pane, "prototype_stages": stages, "prototype_log": (result.stdout + result.stderr)[:6000],
              "lab_reader_status": "PASS" if reader_ok else "FAIL", "reopened_event_ids": [e["sourceId"] for e in actual],
              "receipt_count": len(reopened["receipts"])}
    path = folder / "report.json"
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Prototype pane {pane} / lab reader {report['lab_reader_status']}\n{path}")
    return 0 if reader_ok and pane == "PASS" else 2 if pane == "UNAVAILABLE" else 1


if __name__ == "__main__":
    sys.exit(main())
