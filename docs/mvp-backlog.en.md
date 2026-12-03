<a id="kế-hoạch-triển-khai-onecrew--09102026-revision-9"></a>

# OneCrew Deployment Plan — 09/10/2026, revision 9

> Historical planning snapshot. See the [installed v2 architecture](README.en.md#current-architecture) and the [development roadmap](README.en.md#development-roadmap) for current status.

**Deployment updates 09/10/2026:** CLI/MCP conversation, solution gates, consultation runner and notification are available. Read [Instructions for Revision 9](revision9-implementation.en.md) and [Current coverage](proposal-coverage.en.md) before the design/baseline tables below. Two CLI Claude/Codex are already real durable ACK; Desktop callback and Kiro MCP live are not yet confirmed. JEV remain shadow.

<a id="ưu-tiên-hiện-hành-conversation--solution--execution"></a>

## Current priorities: conversation → solution → execution

[Architecture Revision 9](architecture.en.md), [CS01–CS06](shared-conversation.en.md), [SG01–SG05](solution-approval.en.md), and [DR01–DR06](discussion-routing.en.md) represent the next order of upgrades. The old gates runtime/recovery/learning remain unchanged. The status of the tasks that are currently being executed does not change due to this update.

| Slice | Result | Gate acceptance before expansion |
|---|---|---|
| 1 — CS01–CS03 | Independent conversation tasks; events with a source/ACK; summary + delta | Restart, append simultaneously/idempotency, project isolation; no loss of decision/question when removing the context; workers have not been executed yet. |
| 2 — SG01–SG02, CS05 | Solution review/approval and task binding | The approval/submit race is blocked; all CLI/MCP tracks are properly checked and the gates are functioning properly. The legacy migration is not approved. |
| 3 — CS04 | MCP/CLI read/write + adapter per host | Two real hosts continue same CONV without copy; log ACK/sync errors; server smoke test insufficient |
| 3b — DR01/DR02/DR04/DR05 | From the current entry, call another provider to review the solution. | Pin/default is not overridden by preference execution; the live review returns the correct CONV/revision. There is no inference conflict after a restart, and the model does not switch itself. |
| 4 — SG03/SG05, CS06 | Change requests and the resulting outputs are returned in the conversation. | Pending the restart/change of entries; hold/cancel/reconcile parts are affected; no changes to the revision number; idle mode does not involve any model calls. |
| 5 — SG04 | It’s possible to achieve success before scaling it to a larger scale. | Shared contract + ownership/dependency + integration tests; the approval changes only invalidate the relevant branch. |

Live script: Proposal in entry A → objections in B → user’s final decision → a small task → change request → user responds in another entry → testing/review/approval. Keep evidence clearly marked as host/tool/version. Not all applications have this feature enabled by default. UI The integration of conversations is optional after synchronization; it isn’t mandatory. MVP

DR03/DR06 is executed after explicit routing. JEV evaluates the selection based on workload and actual results. This includes all costs associated with evaluation. Auto-application is only enabled after the benchmark and policy are set. JEV is not called for each message sent. Quotas are not reset based on reset hints. This update does not involve running any models or changing preference settings.

<a id="nền-tảng-và-backlog-được-giữ-lại"></a>

## The foundation and backlog are retained.

**Revision 6 foundation:** [SK01–SK04 / MR01–MR03](skills-routing.en.md) is implemented before the next approval task. This involves handling history-related tasks, recurrence-related tasks, and candidates who have been approved. It also involves setting provider preferences for new jobs. JEV is also implemented. Routing is calibrated, and skills are updated automatically. The areas below P0/P1/P2 are not considered completed by this upgrade.

The order of revision 5 is kept as history: [Revision 5 — KiroCrew + CAO, item 8](architecture-kiro-cao.en.md#8-thứ-tự-triển-khai-và-điều-kiện-nghiệm-thu). P0: The runtime executes the entire task itself. This prevents duplication and provides a limited recovery mechanism. Then comes the completion gate. observer/notification does not call AI when idle. P1: General entry and spike CAO for one worker. Then dependency/integration and routing/lessons are evaluated. P2: Fault matrix and long soak time. [Implementation](revision5-implementation.en.md) records what has been implemented. [coverage](proposal-coverage.en.md) identifies each gate that still needs to be processed. The completed roadmap is not taken into account.

Milestones OE01–OE07 have three types of tasks that require live processing, along with maintaining old evidence. Task history UI/build still requires Codex’s assistance in fixing the infrastructure. Therefore, autonomy for that process has not been proven yet. These P0 milestones still need to be completed on top of the existing infrastructure. The order of upgrades is indicated in revision 9 above. The entry preparation evidence/plan/adapter is not separate for these tasks. P1–P4 below still maintain the underlying contracts and unfinished capabilities. They aren’t considered priority items yet.

Goal: To clarify the requests that have been made. Codex/Claude/Kiro Choose a local core; continue with the changes. entry/workerReview each section individually, and carry out the related tasks. scope/budget. [Architecture](architecture.en.md) And… [SPEC-006](../specs/SPEC-006-portable-orchestration.md) It’s the baseline. [Backlog 08/10](mvp-backlog-2026-10-08.en.md) Keep the history intact; do not implement both roadmaps simultaneously.

Revision 2 changed the lessons from the nine repos to the “contract architecture” sections 13 and T20–T30. Revision 5 kept these contracts in place, but changed the priority order to P0/P1/P2 as mentioned above. It also added a fixed source KiroCrew/CAO. No additional frameworks were added, nor were separate phases created for each repo.

<a id="0-điểm-xuất-phát-và-nguyên-tắc-nghiệm-thu"></a>

## 0. The starting point and the principles of verification

Baseline starting point: CLI spec and runtime CV/Codex, SPEC-005 with live delivery/69 tests. 09/10 deployment update: general planner, supervisor/checkpoint recovery, Codex/Kiro handoff, two-worker DAG, branch inbox, amendment, review correction, finite extension, Docker gates/local review branch, and read-only Codex quota are present. File-level target merge, multi-repo commit gate, account reservation, group budgeting, and group cancellation are added. Authenticated entry, dynamic multi-repo orchestration, automatic routing/fallback, and eight-hour soak are still missing; JEV lacks semantic routing.

Each milestone requires a result that the user can test. code/commit/evidence and the remaining limits are also required. Architectural documents are not considered as completed features. Milestones that are still pending approval remain as subordinate branches. No additional dashboard/roles/JEV elements are added to the pipeline. The gates are adjusted accordingly. The entire process is not repeated when there are no changes or new concerns.

<a id="1-p1--một-task-tổng-quát-lưu-bền-và-tiếp-tục-được"></a>

## 1. P1 – A general-purpose task that is durable and can continue to be used over time.

Scope: The OC02/OC03/OC05/OC06/OC09/OC12 and CLI contracts are related to OC01. It’s a sequential process involving a Codex worker.

- Create a local instance with schema SQLite versioned, along with event/outbox, task/attempt/grant/request/checkpoint, and root counters. Mutations have idempotency/revision checks; queries do not call the model.
- Connect the new profile from the specified specifications and actual repos to the plan with AC coverage/ownership. Also, include two additional features from the profile CV to demonstrate that there is no hardcoding involved.
- Add to inbox CLI; there’s a technical issue that can be fixed by the system itself. ambiguity/out-of-scope Create a short request. The core team has the authority to make decisions; workers are not allowed to fix these issues themselves. ledger/grant/gate.
- The intent/lease/process identity, stop/reconcile and checkpoint include dirty diffs. Resuming after a crash keeps the budget intact. The side effects are still unknown. Closing the chat does not stop the core from running.
- The first output card contains snapshots/diff/checks/ways to try. The UI dashboard is not yet required.

Conditions: One task can wait for a response, a core restart, or a response via CLI, then continue. Another task with the same structure also generates a plan for the correct repo. Fault tests show that a writer and duplicate/stale events are blocked. Canceling the task is confirmed. No support for all backends or 8 hours in P1 is provided.

**First code block:** task ledger + submit/status/request-reply becomes CLI. This is a sequential task. The persistence is revision/idempotency.. Then, connect the Codex and perform crash reconciliation on the same contract. Do not start with any evaluators or dashboards.

Split P1 into delivery slices, each with its own demo/coverage:

P1a–P1d already have a ledger, budget/action/supervisor, a snapshot, and [workflow artifact](general-workflow.en.md). In addition to the two entries JSON, there are also Docker application gateways and an inbox for triage purposes. The trusted entry authority and all the necessary recovery transitions haven’t yet met the full standard. See the coverage section for more details. The following conditions are still considered standard for acceptance purposes. We don’t consider these conditions to be fully completed yet.

| Slice | The results of the tests are as follows: | The gate before entering… later on. |
|---|---|---|
| P1a | Submit/status/inbox/reply CLI are present in the ledger, but the worker is not currently running. | T01/T05/T18 and core/inbox of T22: Idempotency, revision, durability pending/reply, restart |
| P1b | Admission + budget/action brokers and supervisors through a fake adapter with a fault injection. | T03/T04/T14/T20/T25: does not exceed the managed-call limit. It does not dispatch any effects that are unknown. It’s a simple owner. |
| P1c | A Codex worker artifact mode. The snapshot retains the “dirty bytes”. pause/recovery has evidence for this. | T08/T23/T24/T27/T30; runtime/process tests separately with fake results. Checkpoint failures were not completed. |
| P1d | General plan and the first set of output cards. Limited repairs are available. | T02/T19/T28/T29: There are other features as well. CVIt’s a strict schema; no progress is allowed during this phase. |

CLI The layers after P1a are still marked as “proposed”. P1a does not declare itself as a trusted multi-entry approval mechanism. The actual boundary for P1a is P1c/P2., where P1 ends when all gates of P1 are satisfied. Fake adapters are not considered to be evidence of a live Codex.

<a id="2-p2--giao-và-tiếp-tục-việc-từ-ba-công-cụ"></a>

## 2. P2 – Continue to work with the three tools mentioned above.

The dependency P1 is satisfied; OC01/OC04/OC05/OC06 is completed, and the boundaries OC12 are also fulfilled.

- The Thin connector/skill/agent configuration is used for the Codex entry. Claude, Kiro; CLI is used in general. MCP is only added if the host requires it. It’s important to specify which entry or version has been tested.
- Worker adapters: Codex, Claude Code, Kiro CLI. The capability registry has a version, account/auth mode, cancel/reconcile, and a usage source. It does not simulate a native session transfer to another provider.
- The handoff from Kiro to Claude is done along with task/request. There is no need to restart the worker. The worker is transferred to stop/reconcile/snapshot, while the budget remains unchanged.
- Caller provenance/capability has a trusted reply path. The local spec approval is not converted into an authenticated grant using the actor label.
- The handoff state machine has progressed from “admitted” to “completed”. Recovery occurs at each transition point. CAS indicates ownership. The target’s status is unclear; it needs to be reconciled before returning to the source. Check T21/T22/T27 based on the combination OS/CLI/auth. For native Windows, WSL records evidence separately.

Conditions met at each checkpoint: each entry submit/connect/query/reply is valid; each worker is running, verifying, and canceling tasks. There is at least one cross-provider handoff. If auth/capability is missing, it indicates that the adapter is blocked. In such cases, the fixture cannot be considered as being in a “live” state. It can be proven that the worker cannot simulate a reply through the provided control mechanism.

<a id="3-p3--hai-việc-song-song-review-và-ghép-kết-quả"></a>

## 3. P3 – Two tasks that are related to each other: reviewing and combining the results.

Depend on core/authority/recovery P1; use adapters that have reached P2. Complete OC07/OC08/OC11.

- Two workers who are fully dedicated to their work. DAG/ownership/worktreeIt’s a contract that involves overlapping over several weeks. Both capacity and reservations are taken into account for multiple roots.
- The integration owner combines the merge gates and commit vectors from multiple repos. This ensures that user-side modifications are preserved.
- Snapshot review/feedback/accept is separate from the revision. Human Gates has agreed to this arrangement. Independence continues to be maintained.
- Reorder the waiting process without bypassing dependencies. pause/resume clearly indicates that it’s currently running. The change in contract only invalidates the relevant branches.
- The integration test works correctly with the previous candidate after the update to the target. The missing worktree doesn’t fall back to the main repo. The base must be recombined/verified again. Evidence bind source/gate/environment; T26 is added as well.

Conditions through the milestone: A→(B,C)→D. xem/review occurs when C is running. Tasks in the queue are reordered. duplicate/stale reports that there is no conflict in integration. The test fails. The merging process must be stopped, even if the separate branches pass the test.

<a id="4-p4--tối-ưu-quota-và-kiểm-chứng-công-việc-dài"></a>

## 4. P4 – Optimal quotas and verification of long-term tasks

Dependent on P1–P3; complete OC09/OC10.

- The policy follows task/risk/capability, along with quotas. There are also many windows involved. Freshness and reserves are allocated to chat/review. Synchronous usage is handled with deduplication.
- Switch the provider at the checkpoint when allowed; fallback/escalation has a root limit. It does not perform ping-pong or switch to a paid provider on its own. API
- The deadline for submitting the request is 8 hours. There are definitely waits involved in this process. The active/queue/user/quota time is displayed. Clearly, the extension involves using counters.
- Fault injection uses a fake clock in the front. The “soak run” is carried out with a target/limit set for each case. The actual time and usage are reported. The model is not called for 8 hours just to waste time.
- Calculate the total usage until the desired result is achieved. The ratio AC should also be calculated. Latency and interventions, based on the type of task involved, should also be considered. JEV indicates the shadow benchmark results, if the rule baseline indicates that a semantic classifier is needed.

Additional information from the exchange 09/10/2026. Implementation is carried out in accordance with the architectural contracts 9.1–9.3 and LR01–LR05 of SPEC-006.

1. LR01: Normalize the documents task/route/outcome according to the revision number. This includes fail/unknown and all associated costs. Utilize the existing ledger for this purpose.
2. LR03: The outcome evaluator is implemented using code, and it categorizes the causes with evidence. AI is used for cases where semantics is required. It doesn’t provide a default summary for all tasks.
3. LR02: Knowledge projects and lessons have a budget of provenance/lifecycle/context. There’s also a markdown for readers, and SQLite for retrieval purposes. New data from the source can be used to promote these lessons.
4. LR04: The benchmark suite has its own version/validation sets. Statistics are calculated based on the type of task, configuration, policy revisions, and rollbacks. If the sample size is insufficient, it indicates that there is not enough evidence to support the results.
5. LR05: Reuse the script/template/results that are still valid. Then, try JEV in the recommended recording mode, if necessary. Auto-routing uses policies that have passed quality/risk/cost criteria, and these policies can be applied accordingly.

No additional dashboard/vector DB/framework operations are performed. No fine-tuning is done, and no adjustments are made to the gates to improve performance. The testing setup has its own limited budget. Costs are not multiplied by having every model perform every task. These aspects are not yet fully implemented. The status is indicated in the coverage section.

Conditions by milestone: The scenarios deadline/restart/quota in the matrix have been met. There is evidence of successful operation in certain cases. For those cases where there is no successful operation, it has not been confirmed whether the system will work properly over a long period of time. However, virtual-clock tests have been successful. No guarantees can be given that all features will be completed within 8 hours, or that the system will work properly when the machine is in sleep mode.

<a id="5-ma-trận-nghiệm-thu"></a>

## 5. My experience matrix

The following cases are test plans. They are not yet considered to be successful results. The fixtures are used to reproduce difficult errors. The capability/authority evidence is recorded separately for live use.

| Ca | The situation and the inevitable outcome | Requirement | Milestone |
|---|---|---|---|
| T01 | Submit request/spec to create exactly one root node. The specification does not require the use of the old approval process anymore. | OC01, OC02, OC12 | P1/P2 |
| T02 | The other two features are CV: it reads the source code and creates appropriate plans. AC is also fully functional. The non-goals remain unchanged. | OC02 | P1 |
| T03 | Crash before/after launch, after writing before ack: reconcile. There’s no writer/side effect of repetition. | OC03, OC06 | P1 |
| T04 | The worker is hanging up; status/cancel does not call LLM. The cancellation is only confirmed when the process has been stopped. | OC03, OC04 | P1/P2 |
| T05 | Pending request to restart the process; duplicate/stale/conflicting response processed correctly; silence not approved. | OC05, OC12 | P1/P2 |
| T06 | Kiro’s entry has reached its usage limit. Claude is connected to ID, and it responds to requests. The worker isn’t being restarted. | OC01, OC05, OC06 | P2 |
| T07 | The worker has used up all his resources. The old writer should be stopped from working anymore. A new adapter should be used instead, within the same budget. | OC03, OC04, OC06, OC09 | P2 |
| T08 | The fake worker actor/approval or the modified worker grant/gate is blocked by the real boundary. | OC05, OC12 | P1/P2 |
| T09 | A→(B,C)→D; many roots do not exceed 2 workers. overlap/cycle does not cause any errors in dispatching. | OC07, OC09 | P3 |
| T10 | The contract has changed to “stale descendants”. The old report failed to complete the new tasks/renounced the canceled tasks. | OC03, OC07, OC11 | P3 |
| T11 | Separate branch passes, merged build fails/conflicts: no delivery; preserve dirty user work | OC08, OC12 | P3 |
| T12 | Review B is run by C. The feedback has been revised. The stale accept/move has been rejected. | OC05, OC11 | P3 |
| T13 | Reorder does not bypass dependencies/interrupt/reset; pause/resume remains as checkpoints. | OC07, OC09, OC11 | P3 |
| T14 | Restart/handoff/subtask holds counters/deadline. Grant extension to keep it as it is. | OC03, OC09 | P1/P4 |
| T15 | Quotas unknown/stale are short-lived, but they last for a week. Reserves are used in parallel processing. Usage amounts are accumulated over time, allowing for deduplication. | OC09, OC10 | P4 |
| T16 | The model has low risk of loss. There is a risk floor in place. The fallback mechanism is limited, and it doesn’t involve any self-used paid resources. API | OC10, OC12 | P4 |
| T17 | Fault clock + soak is done separately: The deadline for rejecting calls is set separately. The waiting time doesn’t continue indefinitely. | OC09 | P4 |
| T18 | The read-only query does not involve model calls. Changing the project does not cause any memory issues. Stale facts become apparent. | OC01, OC06, OC10 | P1/P2 |
| T19 | It’s done within the scope of the project itself. Anything that happens outside of the scope is handled by request/backlog. The process is different from the acceptance process. | OC02, OC05, OC12 | P1/P3 |
| T20 | Budget=1 includes only intake/planner/reviewer: managed invocations. The number of concurrent reservations does not exceed the cap. The timeout is unknown, so the quota is not fulfilled. The extension is limited in size, and it has already been used up. | OC03, OC07, OC09, OC10 | P1/P3/P4 |
| T21 | There was a crash during the handoff process. The source stop was unclear, and the target launch failed to receive an acknowledgment. PID was reused, along with two switches occurring simultaneously. No new writer was created before the stop was acknowledged. There was no rollback, resulting in two writers being active. | OC03, OC04, OC06, OC07 | P2 |
| T22 | Kill both core/runner and restore the inbox. The two entries that are in the same order can only be applied once. The action hash/grant is changed to “approval stale”. The fake actor doesn’t have the permission to be blocked. | OC01, OC05, OC12 | P1/P2 |
| T23 | Disk/DB Errors/CRAHS occurring between blob/manifest/reference:. The tasks are either not completed or progress is halted. Hash mismatches are rejected. It’s necessary to preserve the workspace. | OC03, OC06, OC09 | P1 |
| T24 | The Restore staged/unstaged/deleted/untracked/binary operation is performed within the scope of a new snapshot, which is correct for bytes/hash. It does not retrieve secrets outside of the scope itself. The checkpoint contains insufficient data, making it non-portable. | OC04, OC06 | P1/P2 |
| T25 | Side effects have occurred, but the receipts have not been recorded yet: recovery is unknown, and it’s reconcile/idempotency. No duplicates of receipts are recorded, so they aren’t counted twice in the budget. | OC03, OC06, OC09, OC12 | P1 |
| T26 | The worktree doesn’t run the test repo. The source code is correct, but the base target has been changed to “stale”. Only candidates that have been verified are updated as targets. Many repos have commit vectors. | OC08, OC11, OC12 | P3 |
| T27 | The capabilities are either missing, or CLI/OS has been changed without any announcement. Windows/WSL is an identity-based capability. It doesn’t have full access to the system. The internal CLI-call capabilities don’t enforce any restrictions on what can be displayed. | OC04, OC09, OC10, OC12 | P1/P2/P4 |
| T28 | Reviewer/evaluator Returns false for the chain, enum is incorrect, field/evidence is missing. Timeout: invalid/unknown. It doesn’t pass the retry parse for the root budget. | OC02, OC10, OC12 | P1/P4 |
| T29 | Repair does not change the source; the failure fingerprint remains unchanged. Changing the provider does not lead to any AC improvements. It is necessary to stop the process according to the policy. If output/status, then provide a reason for the action, and do not call the model to poll. | OC02, OC09, OC11, OC12 | P1/P4 |
| T30 | Migration/backup-restore holds ID/hash/approval and provenance/root counters. Unknown values during flight are still being reconciled. Snapshots that still have references are not being cleaned up. | OC03, OC06, OC09, OC12 | P1 |
| T31 | Decision/outcome is associated with task/source/policy/model/tools revision. duplicate/restart does not have any usage. fail/cancel/unknown and internal turns are kept separate. | LR01, OC09, OC10 | P4 |
| T32 | Keep project knowledge and lessons within the correct project and context budget. Mark them stale when the source changes. An AI self-report cannot become verified evidence, and credentials must stay out of memory. | LR02, OC06, OC12 | P4 |
| T33 | AC/test/acceptance Separated; environmental errors/contextual issues do not cause model errors; unknown values remain unknown; no evaluator is called when the rules are sufficient. AI When the rules are sufficient. | LR03, OC02, OC10 | P4 |
| T34 | Benchmarking under the same conditions, with separate testing of individual samples. A small sample size does not prove that the model is effective. The quality/risk of regression is limited during promotion and rollback processes. history/grant | LR04, OC10, OC12 | P4 |
| T35 | Reuse should be done according to input/source/contract/tools revision. Stale items need to be re-evaluated. JEV proposals should not be sent out, and the estimated costs should be within the budget. | LR05, OC06, OC09, OC10 | P4 |

T20–T30 originate from the contract in section 13 of the architecture. They are not the results of any upstream tests or tests conducted under OneCrew. In cases where there are multiple milestones, it’s necessary to separate the evidence fixture/live based on actual capabilities. All acceptances ID here must be linked to specific tests during implementation.

T31–T35 complement the results from the learning phase, as indicated in sections 9.1–9.3. These results are the actual criteria for evaluation. The fact that these cases are recorded does not mean that they have actually been tested or passed the test.

<a id="6-migration-và-giao-hàng"></a>

## 6. Migration and Delivery

Keep existing spec and task command groups. Profile CV keeps regression, does not change old hash/evidence run. General profile has its own version. Migration DB has its own backup/schema version, does not automatically consider an attempt to be stopped or create a new writer. Old local approval keeps provenance/limit; only grants new permissions when sources and authority are sufficient, does not upgrade itself by copying records.

The migration is being tested on a previous version of the copy. The restore process is checked hash/reference/counters. Live in-flight records are not converted into queued records. The capability hasn’t been proven yet, so the adapter remains in state disabled/limited.. The schema must be rolled back with a compatible version, and the ledger must be preserved. The history should not be deleted, so that the application can continue to run. No cleanup of dirty worktree is performed when stopping is confirmed.

For each update point, the code is written using test/evidence. Then, that range of changes is committed. Do not approve SPEC-006, nor run workers during this update phase. Running live operations should be limited to necessary cases. Use the permissions that have been granted if they are still appropriate. Do not re-evaluate each technical choice made during this process. Do not record API keys in the spec, logs, or Git repository.

Not yet in P1–P4: dashboard/chat app, distributed/multi-user, vector DB, marketplace, Kiro Crew host is required. Antigravity/DeepSeek adapter has not been verified yet. JEV is present at every step of the process. The historical review documents continue to serve as reference data; no new scopes are generated automatically.
