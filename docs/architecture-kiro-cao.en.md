<a id="onecrew-revision-5--hợp-nhất-bài-học-kirocrew-và-cao"></a>

# OneCrew revision 5 — lessons from KiroCrew and CAO

> Historical checkout workflow or design. See the [installed v2 architecture](README.en.md#current-architecture) and the [development roadmap](README.en.md#development-roadmap) for current status.

Date: 09/10/2026, Asia/Saigon. **Status: Part of revision 5 has been implemented; [coverage](proposal-coverage.en.md) and [implementation](revision5-implementation.en.md) specify each gate and the remaining parts that need to be completed.** This is an additional feature that is effective for [The overall architecture](architecture.en.md). It’s not a product or roadmap for the second phase. Keep ID and OC/OE/BG/IN/LR as they are. Reading the source code from upstream doesn’t constitute evidence that OneCrew has been successfully implemented.

<a id="1-quyết-định-và-bản-duyệt-nhanh"></a>

## 1. Quick decisions and approvals

OneCrew The identified targets have been clarified by Codex, Claude, or Kiro. The tasks are divided up, and workers are assigned to carry out the tasks. Results or questions are then checked and reported. Chat serves as a place for communication and review. It doesn’t handle the steps that are still missing in the implementation process. The same tasks continue to be carried out even when the chat interface changes. The private history between different tools isn’t transferred.

- **Learning KiroCrew:** Planning phase → Execution phase → test/review → Recovery with limitations; checkpoints and lessons have a source.
- **Lessons from CAO.** Separate the external control interface from worker communication. Dispatch work asynchronously, keep providers separate from the process backend, and use an inbox and events.
- **OneCrew Keeps:** scope/AC, grant/approval, root budget, scheduler, task status, technical specifications, and decision-making history.
- It’s a place where there’s a history of runs and retries. OneCrew is the core component. KiroCrew represents the source of the information; no additional TaskRunner operations are performed below. CAO is just an adapter that operates on worker/attempt. The supervisor/workflow/recursive delegation is not enabled in this mode. CAO is also not active in this mode.
- It’s important to keep the existing Windows-based runners running while testing CAO. A structured protocol is preferred; reading TUI serves as a fallback option, and its functionality has been tested across different versions. CAO hasn’t been installed or tested during this update process.
- No dashboard, vector DB, external brokers, or permanent roles AI are added to the pipeline. There’s one core Python/SQLite, along with various adapters and worker processes. The number of processes in the diagram isn’t equal to the number of services that need to be created.

The first result that needs to be achieved is that a real task is completed within the given rights and budget. The task should be partially successful. There’s no need for Codex to make any changes to the infrastructure or to run the tasks that still need to be completed. I won’t promise success for every task. If there are circumstances beyond our control, we should maintain the current state of the task and ask for help where necessary.

<a id="2-kiến-trúc-đề-xuất"></a>

## 2. Suggested Architecture

```mermaid
flowchart TD
    User[Customer] <--> Entry[Codex / Claude / Kiro: discussion and review]
    Entry <--> API[Entry API: shared CLI and MCP adapter]
    API <--> Core[OneCrew core: admission, scheduler, scope, grants, budget]
    Core <--> Store[SQLite: task, attempt, inbox, outbox, decisions]
    Core -. when reasoning is needed .-> Decision[Optional planner / triage / evaluator]
    Decision -. proposal with evidence .-> Core
    Core --> Worker[WorkerAdapter: capability, launch, events, cancel, reconcile]
    Worker --> Native[Native adapter / structured protocol]
    Worker --> CAO[Optional CAO adapter: one attempt, one worker]
    Native --> CLI[Codex / Claude Code / Kiro CLI]
    CAO --> CLI
    Core --> Tool[Tool and recipe broker: permissions, intent, limits, receipt]
    Tool --> Build[Test / build / Git in the authorized workspace]
    CLI --> Result[Candidate, tool request, logs, usage, blocker]
    Result --> Core
    Build --> Verify[Verifier for a specific source revision]
    Core --> Verify
    Verify --> Core
    Store --> Delivery[Code-driven event delivery: deduplication, retry, cursor]
    Delivery --> View[Terminal / outputs / host notification adapter]
    View --> Entry
```

The module is being reused. No copies are being created under its original name in the diagram.

| Boundary | The only responsibility | The code currently exists to be expanded. |
|---|---|---|
| Entry | submit/connect/status/inbox/reply/outputs/control; does not run the product’s tasks automatically | `entry.py`, `entry_cli.py`, and CLI are currently available. |
| Core | claim, dependency, ownership, root budget, transitions, retry, and recovery | `ledger.py`, `control.py`, `runner.py`, `owned.py`, `workflow.py` |
| Execution | Managing process/CLI, workspace, and capabilities; reporting status from various sources. | `supervisor.py`, `providers.py`, `android_jobs.py` |
| Tools/recipes | It confirms the rights, and then the specified actions are carried out. However, there are side effects associated with this process. | `worker_tools.py`, `owned_git.py`, `git_history.py`, `android_build.py` |
| Verification/integration | The gate corresponds to the correct snapshot and patch. Also, it includes artifact hashes, as well as AC coverage. | `integration.py`, `snapshots.py` – Existing gates |
| Delivery/observation | Save and transfer events. Keep track without calling the model. | `notifications.py`, `monitor.py` |
| Decisions/learning | Proposed model/triage when necessary; outcomes and lessons have limitations | `routing.py`, `jev.py`, ledger/evidence are currently available. |

This is a responsibility related to the objectives, not a statement that the modules have fully met all the requirements of the contract.

<a id="3-luồng-thực-thi-và-bàn-giao-từng-phần"></a>

## 3. Execution and delivery of each component

1. Entries related to goals, repo roots, AC, non-goals, rights, limitations, and open questions remain. The requirements are to use short briefs; do not create long specifications by yourself. The rights granted are still valid, and there is no need to ask for them again.
2. The core task is to store the task and assign it a priority of ID. The notification is sent when the handshake is successful. The entry process ends immediately after dispatch. If there is still queued/starting left, it must be reported accordingly.
3. Runtime automatically discovers within the scope. It creates a small plan that includes AC, dependencies, read/write ownership, and review milestones. The independent branches run parallel to each other in terms of capacity. By default, the fan-out is not increased just because the quota is met.
4. The Core level attempts to provide sufficient capabilities for the worker. The worker uses the native tools available in the workspace, or it can send tool requests to the broker. This is based on the execution mode that has been tested.
5. When the build/test/Git recipe is required, the runtime automatically calls the broker and receives the operation ID. The worker doesn’t have to go through the AI cycle just to wait for the operation. The child operation uses the same root task/grant. A successful build doesn’t automatically complete the parent task.
6. The verifier checks the candidate and AC. If it meets the criteria, then an output card is generated. If there are issues, evidence is collected for further investigation. Each part is reviewed based on the snapshot. The review only stops at the agreed-upon points. Feedback is given for the parts that are considered stale. Not all results are deleted.
7. The integration owner performs sequential merges. They run the merge process on the merged files, and they also verify the base state before making any updates to the target. Publish/push/deploy uses the appropriate permissions granted to them. The process is completed once all required evidence is provided. Customer acceptance is a separate status.

Logical state: `queued → running → verifying → completed`. For `waiting_input`, `waiting_dependency`, `recovering`, `blocked`, `failed`, `cancelled`, etc., this is the standardized vocabulary for the adapter. The migration must map the existing phases (`waiting`, etc.) without changing the enumeration of the storage in this document. The output review and user acceptance are not included in `completed`.

<a id="4-worker-và-tool-contract"></a>

## 4. Worker and Tool Contract

Keep the contract adapter in the 13.1 section of the overall architecture: probe, launch, events, cancel, reconcile, collect_artifacts and observe_usage. Each event is associated with task/attempt/generation/native ID, a sequence, and evidence. The unknown values are replaced with success.

Two execution modes:

- **Artifact mode:** Preserves the existing path. The worker makes the candidate/tool requests. The core performs the verification and recording processes. This mode is suitable when it’s necessary to have strict control over permissions.
- **Workspace mode:** CLI uses native tools within the isolated worktree. This mode is only enabled when verifying containment, granting tool permissions, stopping the entire process tree, retaining artifacts, and tracking usage. The worktree isolates the source code only; it does not isolate credentials, the filesystem, or the network.

The broker operation has `operation_id` types of tools, canonical arguments, scope/grant revisions, an input snapshot, an idempotency key, a timeout, and an output limit. The results include exit/status, log/artifact references, and observed effects. The intent should be saved before the mutation occurs, and the receipt should be recorded after verification. If the timeout is exceeded, the operation must be reattempted. Loss of response is not considered as a failure. The current queue/capacity value is used together with the state-root, and there is no separate slot for CAO to exceed the limit.

<a id="điều-kiện-cho-cao-adapter"></a>

### Conditions for the CAO adapter

The core selects provider/model/profile/workspace and makes one attempt. CAO retains terminal/session along with the internal transport. The core also retains the plan, task queue, retries, grants, and budget. Neither CAO workflow nor OneCrew workflow is executed concurrently for the same task. The transport retry must be idempotent; no additional model instances should be created, unless the core records them.

The Capability Probe must be checked for the following parameters: provider/model indicates whether it has been received. Also, the auth mode, launch identity, and status blocked/unknown need to be checked. Command cancellation, whether the process is still alive after a connection is lost, artifacts that remain after cleanup, and limitations on delegation of rights need to be checked. If CAO does not meet these requirements, then the adapter is not ready to execute the task properly. In such cases, the native adapter is used instead. No environment variables or prompts are used as evidence in the sandbox environment.

CAO is used by default with tmux. Windows native is also supported. WSL/Linux is a separate capability. PID/path/auth is not used to mix the two environments together. CAO is just a temporary solution in the backlog; it isn’t a true migration. No backend is installed, nor are running tasks transferred when only the architecture is updated.

<a id="5-chống-lặp-scope-và-phục-hồi"></a>

## 5. Avoiding duplication, scope, and recovery

Every step must involve at least one of these elements: new evidence that is useful for AC, relevant source revisions, progress in the development process, or identified blockers. New logs, new text, new models, and longer specifications do not constitute progress in the development process.

It tracks the fingerprint of normalized tool args + source revision + results/errors. The same data can be read when the source remains unchanged; this data can be cached. When the sequence of steps changes, but evidence/AC is not increased, stagnation can be stopped, or a limited triage can be performed. The thresholds for reading/attempting/repair/replanning are determined by the policy version stored with the task. The planner does not automatically initiate any iterations. It doesn’t promise to avoid all semantic loops.

| Types of problems | Actions carried out within the scope of the granted rights | Conditions for stopping/asking questions |
|---|---|---|
| Code/test | Fix the relevant parts. Re-test using the correct snapshot. | Repeated fingerprint recognition attempts, or a lack of funds for repairs. |
| Toolchain/Environment | doctor/check version; the recovery recipe has been granted. | There is a lack of SDKs/permissions to allow the installation or modification of external configurations. |
| Network/provider Temporarily | Temporary backoff based on signals, reconciliation attempt | Deadline has passed. State unknown. Or retry limit reached. |
| Quota/auth | Keep the checkpoint; choose a different provider only when authorized, and when the old writer stops working. | It’s necessary to log in, grant permissions, or adjust the quotas. |
| No requirements/outside of the scope | Create requests with a revision number. The independent process can continue as usual. | The subordinate branch is waiting for a response. |
| Not determined | Keeping evidence is important. It’s a triage process that involves a budget, if that’s useful at all. | It’s impossible to predict and then proceed with mutations. |

There’s a separate counter for each type of error. However, all models for calling, reviewing, repairing, and handling fallback situations still use the root budget. The deadline is still calculated based on the waiting time. There’s no option to extend the deadline. The internal usage CLI cannot be observed; it must be considered unknown. There’s no option to limit the number of managed calls, such as with a hard token limit.

<a id="6-sự-kiện-câu-hỏi-và-chat-không-bị-chiếm"></a>

## 6. Events, questions, and chats don’t take up any space at all.

DB is a source of persistent states. The event bus in the process is only used to wake up consumers. State mutations and outboxes store the same transactions. Consumers use event ID/cursor for deduplication. Reconciliation is done using DB after a restart or when an event is lost. The event bus, which is stored in memory, is not considered a durable queue.

- There are attempt/build active components. They use code to monitor process/events.. The terminal is updated, but no calls are made to AI.
- There are new results/failures: The outbox has been transferred to the configured host adapter. The task/request/revision has been connected, and there is a receipt for the transferred messages.
- There are no more tasks to be processed. The observer task has completed. The service can wait for events, but it **does not call the model**. No fixed heartbeat is generated for the entire chat session. AI
- `waiting_input`: Send a notification to the current revision. Keep it pending indefinitely. Dismiss, set a timeout, or acknowledge the message. If the message is not approved, do not resume the process. Remind the user only when necessary/according to user settings. Retry the transmission process to avoid duplicates.
- The new entry is connected to the task: receiving progress/output/questions and actual rights. Responding with CAS correctly is required for entries with these rights. Workers are not allowed to impersonate users.
- If the host does not have a callback that has been verified, it should be clearly stated that only terminal/CLI/inbox is available. No promises are made regarding the ability to appear in the chat. The alternative method of polling is implemented using code. Calling AI periodically is not an option.

**Current status 09/10:** The bridge code is running every 5 minutes and holds PAUSED. The owned checkpoint/runner/build is transferred from the outbox to the local feed using a specific code. The sink is responsible for holding the batch for retrying, without calling the model. The host’s callback for chat is not yet implemented. Automation is not enabled either. See the contract delivery details in the implementation document.

<a id="7-evidence-memory-routing-và-jev"></a>

## 7. Evidence, memory, routing, and JEV

Completion checks: scope/diff, AC are required. Tests must be successful for the snapshot to be valid. The artifact must exist/have a valid hash value. Integration and external receipts must also be valid. Terminal idle/CLI has completed its tasks, and only then does the worker’s process end. APK indicates whether the build was successful. This also proves that the software has been installed and run on the device. The submission includes both the completed parts and those that still need to be checked. It also includes the source code revision, evidence, and how the tests were conducted.

The memory used by SQLite/Markdown/snapshot currently includes facts, user decisions, checkpoints, outcomes, and lessons with source revisions. It also includes the scope, time/ freshness of these elements. The handoff packet has a limit; not all transcript/lesson values can be stored in each call. A lesson can be called multiple times, but it still isn’t considered a proper lesson.

LR01–LR04 remain in effect: record all results, including fail/cancel/assisted, type of work, provider/model/effort, toolchain, repairs, usage known/unknown, time active/wait, and any interventions during runtime. Compare the results with the quality/price thresholds set in advance. There is a policy for promotion and rollback operations. The vector DB has not been added yet.

Rule/code Handles status, hash values, budgets, permissions, readiness levels, and retries. It also manages the completion gate. Planner/triage Uses AI when it’s truly necessary to understand the requirements or errors. JEV Acts as an alternative/easy-to-use evaluator with the same schema. It’s only recommended when there’s evidence available. JEV Doesn’t grant any permissions, doesn’t keep any queues, and isn’t involved in any tool calls. Routing still uses the existing policies until it’s proven that the new policies are better.

<a id="8-thứ-tự-triển-khai-và-điều-kiện-nghiệm-thu"></a>

## 8. Order of implementation and conditions for acceptance

The following lines represent the **target gates** of revision 5. The states that have been achieved/achieved are included in the coverage. The existing framework is reused, and no old milestones are deleted. This order replaces the labels P1–P4 from the previous version when making decisions about what to do next.

| Priority/Instant | The approximate time required for completion | Gate accepts it. | Mapping |
|---|---|---|---|
| P0.1 – Execution of all tasks | The runtime connects tools/recipe/build → verify → output. The native adapter is kept in place. | It’s a real-time task from submission to output. No chatting or runtime debugging is involved. The budget isn’t reset. An “assisted” notification is issued if any interventions are made. | OE, BG, OC03/04/08 |
| P0.2 — stop loop and recover | progress fingerprint + error taxonomy + root caps | loop stop correct; SDK/auth errors do not trigger code fix; duplicate dispatch and unknown effect do not blind rerun | OC03/09/12 |
| P0.3 – Completed with evidence | AC Ledgers and gates are unified between job/build/integration | Stale test/artifact – Failed to merge; the output shows that some parts haven’t been checked yet. There’s also an issue with acceptance. | OC02/08/11 |
| P0.4 — notification lifecycle | observer/event Delivery via code; the actual host adapter | No tasks available: 0 calls to the model per schedule. Waiting for input to be reported once/revision. Restarts are kept pending. The host lacks a callback function, which is within the acceptable range. | BG/IN/UX, OC01/05 |
| P1.1 – Entry and CAO spike | CLI/MCP Entry contract; Probe CAO a worker, without a supervisor. | The changes to the entries are still the same as task/request. CAO and launch/status/cancel/reconcile/artifact need to be verified on OS before making a decision regarding their use. | OC01/04/05/06 |
| P1.2 – Related tasks | ownership/dependency and Integration Gate | A → (B,C) → D; B is reviewed when C is running; conflicts with writers are blocked; the merge process needs to be tested. | OC07/08/11 |
| P1.3 — routing/lessons | Outcome pipeline and evaluation of policies | The policy version has a benchmark. Both failures/assistance and usage are taken into account. The recall count is not used as a measure of quality. | OC10, LR01–04 |
| P2 – Long-term durability | Fault injection and soak have rights/resource limitations. | Restarting, network failure/quota issues, sleeping, duplicate events: No writers are duplicated, no requests are lost, no side effects occur during replay. After 8 hours of live soaking, only announcements are made. | OC03/09/12 |

The adapter is tested using a fake scenario to simulate a crash before or after launch. This results in a loss of receipt information, repeated events, a change in the source during verification, and stale responses. Then, a small live test is conducted with a budget similar to that of the adapter that was used in the previous test. The fixture passes the test without any changes to the live evidence. It’s not necessary to run the product suite for this change. Each update will provide new coverage points. code/test/resultIt isn’t marked as “Complete” in the design document.

<a id="9-nguồn-học-và-giới-hạn-review"></a>

## 9. Sources of knowledge and limitations of reviews

I have read the relevant sections of the documentation. I haven’t yet run any tests or benchmark tests for the two upstream implementations. I haven’t even tried to implement the framework itself. I don’t expect the upstream implementations to meet all the requirements OneCrew.

| Fixed sources | Lessons to be learned |
|---|---|
| [KiroCrew v0.8.0 taskrunner](https://github.com/kirodotdev/KiroCrew/blob/v0.8.0/src/kiro_crew/taskrunner.py) | Replanning limits: Only the remaining parts are recreated. Checkpoints and notifications are handled according to the running situation. |
| [KiroCrew task_executor](https://github.com/kirodotdev/KiroCrew/blob/v0.8.0/src/kiro_crew/task_executor.py), [recovery ladder](https://github.com/kirodotdev/KiroCrew/blob/v0.8.0/src/kiro_crew/recovery/ladder.py) | Error logic/test, crash, and dependencies; review does not change tests/AC |
| [CAO 089c53c control planes](https://github.com/awslabs/cli-agent-orchestrator/blob/089c53ccfb056c9865d475ababb6ec7e4507c599/docs/control-planes.md), [MCP source](https://github.com/awslabs/cli-agent-orchestrator/blob/089c53ccfb056c9865d475ababb6ec7e4507c599/src/cli_agent_orchestrator/mcp_server/server.py) | External entries require coordination with other workers. Assignments are not done synchronously; instead, they are handled through handoffs. |
| [CAO provider](https://github.com/awslabs/cli-agent-orchestrator/blob/089c53ccfb056c9865d475ababb6ec7e4507c599/src/cli_agent_orchestrator/providers/base.py) | [tachbackend/provider; actual capability model. Does not include terminal text like AC.] |
| [CAO event flow](https://github.com/awslabs/cli-agent-orchestrator/blob/089c53ccfb056c9865d475ababb6ec7e4507c599/docs/event-driven-architecture.md), [inbox source](https://github.com/awslabs/cli-agent-orchestrator/blob/089c53ccfb056c9865d475ababb6ec7e4507c599/src/cli_agent_orchestrator/services/inbox_service.py) | Event + reconciliation using code; delivery is locked, no promises regarding the exact-once side effects. |
| [CAO journal](https://github.com/awslabs/cli-agent-orchestrator/blob/089c53ccfb056c9865d475ababb6ec7e4507c599/src/cli_agent_orchestrator/services/workflow_journal.py), [workflow guide](https://github.com/awslabs/cli-agent-orchestrator/blob/089c53ccfb056c9865d475ababb6ec7e4507c599/docs/workflows.md) | replay/checkpoint has certain conditions; side effects that occur outside of the journal must also be addressed. |
| [CAO promotion](https://github.com/awslabs/cli-agent-orchestrator/blob/089c53ccfb056c9865d475ababb6ec7e4507c599/src/cli_agent_orchestrator/services/promotion_service.py), [learning evaluation](https://github.com/awslabs/cli-agent-orchestrator/blob/089c53ccfb056c9865d475ababb6ec7e4507c599/docs/self-learning-validation.md) | Previous outcomes lesson/promotion; measured quality and latency. There was no default decrease in memory with tokens. |

The decision is not yet finalized through experimentation: CAO is suitable as a replacement for the native adapter on this machine. The decision has been made: we won’t allow two schedulers to share the same tasks. Also, we won’t use AI to track idle tasks.
