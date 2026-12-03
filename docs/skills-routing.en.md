<a id="revision-6--skill-từ-lịch-sử-và-ưu-tiên-model"></a>

# Revision 6 — skills from task history and operator model preferences

<a id="bổ-sung-fb01fb03-chuyển-provider-khi-hết-quota"></a>

## FB01–FB03 — provider handoff on quota exhaustion

The operator selected the order **Claude → Codex → Kiro**. `provider prefer` accepts ordered `--fallback PROVIDER:MODEL` entries, stores them in shared state and snapshots them in the payload for a **new default job**. An explicit provider or model pins the selection. Existing tasks and replays do not inherit a later chain. Saving a preference without fallback flags disables fallback for future jobs.

The runtime switches only after the adapter identifies quota exhaustion in a native error envelope and the supervisor confirms the attempt has settled. Model or source text, a generic HTTP 429, a timeout, a login failure or an SDK error cannot establish exhaustion. Move forward only, at most twice. A probe that makes no model call skips unavailable CLIs. Exhausting the chain blocks the job. The checkpoint preserves the candidate, tool receipts, replies, review stage, grant and root budget. Every launched attempt counts, including failures. Handoff cannot bypass pending approval, cancellation, deadline, a separate quota binding or an unreconciled process.

Record the new provider in the checkpoint before dispatch so a restart honors the handoff. The outcome identifies the final provider and handoff history. Usage already records provider and model per attempt. Unrecognized native errors follow existing error handling without assuming exhaustion. Support remains limited to the pinned CLI capabilities. No live trial deliberately exhausted a subscription.

```text
onecrew provider prefer claude --model sonnet --fallback codex:gpt-6.1-sol --fallback kiro:claude-sonnet-5 --reset-hint 2026-10-09T23:00:00+07:00
```

This is the operator’s default for new work. JEV remains advisory and is not called on every tool use or error. The next new task starts with Claude again. A reset hint does not switch an in-progress task back to Claude. Remaining Claude or Kiro quota is unknown before inference unless observed. Recognize exhaustion within a bounded attempt rather than assuming quota is available.

On 9 October 2026 (Asia/Saigon), this revision extended revision 5 without changing scheduling or authority. The user asked to evaluate work after its outcome, create skills only for recurring tasks, prefer Claude and use JEV for model recommendations.

## SK01–SK04: history → recurrence → skill

- **SK01.** Each new outcome records the task signature (mode, technology from the captured files, and goal terms), sequence of operation types, verification result and skill used. History is project-scoped. Count only the latest result per task. Retries and checkpoints do not increase recurrence. Do not read private chats or infer missing historical data.
- **SK02.** After an outcome, examine at most the 200 latest outcomes. The initial threshold is three independent tasks with the same mode and technology and goal-word overlap of at least 0.6. At least two must have completed and passed verification, with the same sequence of operation types. Meeting the threshold creates one candidate per group. It does not establish a perfect semantic match. This step uses neither an AI call nor cron.
- **SK03.** `skills list/review/approve/reject` exposes the rationale, supporting tasks, limitations, SKILL.md content and revision. Activation requires a local operator approval for exactly the reviewed revision. Stale evidence and tasks that later failed cannot count as successful evidence. Store the skill outside source and require the file to match the reviewed hash. Activation neither executes scripts automatically nor expands the grant.
- **SK04.** A new task may select at most one approved skill matching the project, mode, technology and goal terms. Require adequate tool authority and still-valid evidence. Load bounded guidance into the worker and record its ID, revision and selection reason in the checkpoint, output and outcome. The worker may report a mismatch. The task retains its independent acceptance gate. Never load a candidate or infer suitability from a matching name alone.

A v1 candidate outlines a procedure from observed operations. It does not copy entire prompts, source or logs into the skill. A reviewer must confirm usefulness before approval. A one-off task keeps its history and lesson only. Lexical similarity handles paraphrases poorly, so these results establish neither semantic clustering nor automatic improvement of skill content.

<a id="mr01mr03-claude-và-jev"></a>

## MR01–MR03: Claude and JEV

- **MR01.** The operator’s local provider/model preference applies to new jobs. An explicit choice wins. Snapshot the selection at submission. Replaying a key retains its previous choice and leaves running workers alone. Prefer Claude with the `sonnet` alias for tasks without another assessment. This records a preference, not a finding about the best model.
- **MR02.** Filter by authority, capability, tier/risk and fresh quota evidence before preferring a provider. The reset time **2026-10-09 23:00 +07:00** was a user hint and does not establish available quota or reset every limit. Claude had no verified quota feed. Missing quota evidence blocks automatic recommendations. An explicitly selected operator job may still take the existing budgeted path. There is no implicit provider switch or paid fallback.
- **MR03.** Opt in with `provider choose --jev --brief ... --file ...`. Make at most one request per command, with a 15-second timeout, response schema and size limits, and no retry. Send only the operator-selected brief and metadata for candidates that passed hard gates. Keep source, transcripts and credentials out of the request. Record JEV’s advisory proposal, confidence or abstention, and usage. It cannot change the selection or dispatch, or validate stale or unknown quota. On a JEV error, retain the rule-based recommendation and record that JEV was unavailable. Automatic application remains disabled pending a benchmark.

The evaluator uses `POST /v1/systemone` with a typed choice and an abstain option, the `jev-latest` alias and the existing DPAPI credential. The live smoke test used synthetic briefs to check transport and schema. It did not measure model-selection quality on real tasks. [TypeSafe OpenAPI](https://api.typesafe.ai/openapi.json)

<a id="kiểm-chứng-trước-task-tiếp-theo"></a>

## Verification before the next task

Tests distinguish three separate tasks from three retries. They cover mismatched technology or goals, failures, stale approval, hash tampering, project isolation, tool authority, bounded context, restart and runtime loading of approved guidance. Routing checks cover hard gates on the preferred provider, explicit overrides, idempotent submission, quota exhaustion, reset hints and invalid, timed-out or abstaining JEV responses. Rerun the owned, learning, routing and entry regressions. This upgrade does not dispatch a product task.

<a id="vận-hành-đã-triển-khai"></a>

## Implemented operations

```text
onecrew --project <repo> --state-root <state> skills list
onecrew --project <repo> --state-root <state> skills review <skill-id>
onecrew --project <repo> --state-root <state> skills approve <skill-id> --revision <reviewed-hash> --reference "Câu trả lời thật của operator"
onecrew --project <repo> --state-root <state> skills reject <skill-id> --revision <reviewed-hash> --reference "Lý do không dùng"
onecrew --project <repo> --state-root <state> skills scan
onecrew --project <repo> --state-root <state> provider prefer claude --model sonnet --reset-hint 2026-10-09T23:00:00+07:00
onecrew --project <repo> --state-root <state> provider preference
onecrew --project <repo> --state-root <state> provider choose --file routing.json --jev --brief "Mô tả task đã loại dữ liệu nhạy cảm"
```

`scan` recovers a proposal when an I/O error interrupted the outcome-to-candidate transition. It is not a scheduled job. `job outputs` shows the skill used and related candidates. Review proposals in the CLI or terminal. There was no chat callback, and this implementation did not approve any skills. A rejected candidate is not proposed again for the same group. v1 has no facility to edit or promote a successor version or import an external skill store.

`routing.json` must use workload and candidate entries matching the routing schema. The operator supplies model tier and cost_rank. They are not inferred from history. `--jev` sends only the brief and model metadata. Each command is a separate evaluation outside the root task, with a receipt in `<state>/routing-decisions/`. It is not called on every worker or tool step. Record evaluator cost separately from the Claude subscription. A receipt does not submit a job. [Routing policy](routing-policy.en.md)

Store preferences at `<state>/model-preference.json`, shared by projects using that state root. Existing jobs and replays keep the model in their payload. Explicit `--provider codex` uses the Codex default model. Kiro needs an explicit model if no matching preference exists. MCP submissions may omit provider and model to use the preference. The Claude, Codex and Kiro applications’ own defaults are unaffected.

The operational state root was configured to prefer **Claude / sonnet**. The local CLI supports `sonnet`, and the provider resolves the actual model. The alias does not pin a release. An expired reset hint neither resets quota nor changes models. An explicit job is an operator choice under a root budget. Automatic selection still requires fresh quota evidence, and there is no hard token cap.

The live smoke test recorded one request, 557 input tokens, 43 output tokens and 828 ms. It proposed `sonnet` from two synthetic Claude candidates with confidence 0.88. Tier, cost and quota were synthetic test inputs. No actual account measurements were used. The result was not used for dispatch and does not establish optimal routing. Claude doctor confirmed that CLI 2.1.286 was signed in with a subscription. The next product task had not yet run. [JEV smoke evidence](revision6-jev-evidence.json)
