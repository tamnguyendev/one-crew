<a id="revision-5--triển-khai-và-giới-hạn-kiểm-chứng"></a>

# Revision 5 implementation and verification limits

The [revision 6](skills-routing.en.md) sequel added skill candidates from iterative history, preference Claude and JEV shadow. The below 5 revisions/evidence limits keep the historical range; JEV currently has an opt-in proposal but has not dispatched itself.

<a id="runtime-và-recipe"></a>

## Runtime and recipe

`job submit --mode branch --branch onecrew/<name> --android-build-config <file.json>` grants a fixed recipe for the Android history task. The configuration is closed in grant, and the other request key configuration is rejected:

```json
{
  "flutter_root": "D:/SDK/flutter",
  "android_sdk": "C:/Users/NUC/AppData/Local/Android/Sdk",
  "dependency_root": "D:/project/dependencies",
  "dependency_policy": "as-of",
  "max_seconds": 1200,
  "queue_seconds": 1800,
  "native_authorized": true
}
```

This is the permission to run native builds of trusted sources, not filesystem sandboxes. `dependency_root` can be null. Runtime self - surveys, creates approved branches, calls action `android_build {}`, passes `waiting_operation` and waits with code. A fixed operation key keeps through restart; no implicit rebuild after failure. Deadline/pause/cancel root applies to both queue and owned task builds. Build recipe standalone of completed historical tasks keeps compatible.

Only existing historical Android recipes are appended to `job`; tasks need arbitrary shells, frameworks without gates or native tool workspaces that are unverified still have to report limits. Do not configure SDK from worker words. `job outputs` display operation, APK/hash, progress counters, recovery; device_tested is always false for build-only.

<a id="giới-hạn-tiến-triển-và-evidence"></a>

## Limiting progression and evidence

Policy v1 stored in checkpoint: same result 3 times, max 16 consecutive survey steps, 8 writes, 3 failed tests, 3 rejected reviews. Resume/model switch does not reset counters. This is a save pin for small slices, not a perfect semantic scope interpreter. Large tasks need to split through the workflow there DAG, not raise the ceiling automatically.

Auth/quota/environment/effect_unknown blocks model retry. Provider error settled and unspecified or only one retry temporarily available on the existing path. Automatic provider change is not allowed. Candidate change must have the results of all original Python test files captured in the current snapshot; do not assume that all tests in the repo have been found. Report remains through review evidence; user acceptance is independent.

<a id="thông-báo-local-không-gọi-ai"></a>

## Local Notification not calling AI

Owned checkpoint, runner stop and build finish test convert outbox to local feed. Event saved in ledger; sink error keeps batch unack for retry. Same batch using the same file; checkpoint question revision/pending before converting. No ack for approval.

```text
onecrew --project <repo> notifications feed --consumer local-feed
onecrew --project <repo> notifications deliver --consumer local-feed
```

Feed at `<state-root>/notifications/delivered/<consumer-scope-hash>/`. `deliver` handles up to one batch of 500 events; `has_more` data is available. Runner doesn't open additional models to drain. Command/monitor/entry reads on demand. No heartbeat AI when idle; no external application sends itself. Direct chat callback is unavailable; field `chat_callback=false` is always visible. Old Automation Codex keeps PAUSED.

<a id="kiểm-chứng"></a>

## Verification

`tests/test_revision5.py`: grants, restart pending build without model calls, artifact tamper, failed build, exploration/duplicate-result caps, auth no retry, all captured tests/current snapshot, active parent build and root deadline. `tests/test_delivery.py`: checkpoint→local delivery, retry sink failure, idempotency, pending questions and empty feed. Fixture APK only proves protocol/integrity; not actual Android app or test device.

Overall state and missing P1/P2 intervals are kept in [coverage](proposal-coverage.en.md). Do not consider these tests to prove completion of any revision 5 or eight - hour soak requirements.

<a id="entry-và-learning"></a>

## Entry and learning

[Stdio MCP entry](entry-mcp.en.md) used with task/inbox/runner, default read-only. Control requires operator to configure `--allow-control`. No host configuration or network endpoints to configure.

Owned checkpoints terminal (`completed`, `failed`, `blocked`, `cancelled`) records outcomes along with transactions with checkpoints. Idempotency according to the result data; save provider/model, managed calls number, usage known/unknown, snapshot, progress/recovery and status verification/acceptance. Assistance and quality without evidence is unknown/null, not self-assessment of good models from a green test.

```text
onecrew --project <repo> learning outcomes
onecrew --project <repo> learning propose <TASK-ID> --evidence <outcome-event-id> --text "Bài học có phạm vi"
onecrew --project <repo> learning lessons
```

Lesson must point to the outcome of task/project, only `proposed`, not loading worker or routing. Snapshot changes as the stale lesson. This is background outcome/lesson, not completed calibration/benchmark model or automatic promotion. JEV keeps the existing connection, not taken to the decision path.

<a id="trial-thật-và-phạm-vi-bàn-giao"></a>

## True Trial and Handover Scope

Harness runs manually: `.venv/Scripts/python.exe -X utf8 -m tests.live_revision5` (real subscription, not unittest discovery). Both trials are limited to 12 managed calls/600 seconds, Codex `gpt-6-luna`, Docker image key SHA; source in separate trial directory.

- [Trial Head](revision5-live-evidence.json): correct and test pass but test Git outside scope, review delivery inconsistency and 12 calls out. Keep blocked; no renewal or cost removal. This is the baseline before contract correction.
- The [subsequent trial](revision5-live-evidence-d2151ab1.json) completed in 8 calls. The worker listed and read the files, reproduced 2 failing tests, fixed one function, and passed 3 tests. Review accepted the change, and the original source remained intact. Nobody intervened during this trial. Between trials the runtime was repaired and a new task was created, so the full development process involved assistance.

Workers can only see grant - compliant actions; reviewers receive the same delivery contract. Candidates who do not grant Git will not be required to publish for completion. Live evidence uses HEAD `2117dce` plus uncommitted cycle 2 changes; the next trial has SHA256 each source module, not all of the code that is in HEAD. The MCP version handles launch errors added after the trial and separately verifies, without affecting the runtime loop.

Small trial demonstrates discovery → fix → test → review, not quality on large repo, APK real or eight hours. 70,113 observed tokens/8 calls still have large overhead for very small work; no token optimization statement. Need next actual task to measure time, cost, accuracy and level of intervention. Entry will deliver the background, report Task ID and return the chat; active notification to the chat is not yet available.
