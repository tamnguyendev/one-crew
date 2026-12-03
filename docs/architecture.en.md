<a id="kiến-trúc-onecrew--baseline-09102026-revision-9"></a>

# OneCrew Architecture — baseline 09/10/2026, revision 9

> Historical checkout workflow or design. See the [installed v2 architecture](README.en.md#current-architecture) and the [development roadmap](README.en.md#development-roadmap) for current status.

<a id="tổng-thể-hiện-hành"></a>

## Overall behavior

OneCrew maintains one shared record across Codex, Claude, Kiro and other tools with a compatible entry adapter. The workflow moves from a **shared conversation** to an **approved solution**, an **execution task**, then **evidence and feedback**. A conversation can exist before a task. When switching tools, the user can pick up content that OneCrew has already acknowledged. The discussion tool and the execution model are independent choices. A common chat interface is optional. Each tool can keep its own chat window while sharing records.

Revision 9 adds [discussion routing (DR01–DR06)](discussion-routing.en.md) to [shared conversations (CS01–CS06)](shared-conversation.en.md) and [solution approval (SG01–SG05)](solution-approval.en.md). By default, the assistant in the current window replies. An explicit request such as “ask Claude to review this” creates one Claude consultation and returns its result to the same conversation. Automatic routing requires user authorization. JEV evaluates choices within verified limits and respects the selected provider and model. A discussion choice does not set the implementation worker preference. This contract governs any conflicting descriptions of conversation entry in older revisions. The existing authority, runtime, verification and budget limits still apply, as do the lessons from KiroCrew and CAO. Revision 9 introduces no new framework or scheduler.

| Component | Responsibility | Current status |
|---|---|---|
| Entry adapters MCP/CLI | Attach conversation, read delta, record contribution, transfer user's actual decisions | CLI/MCP conversation has ACK; Claude/Codex CLI live verified; Desktop callback/Kiro MCP not verified |
| Conversation and context | Preserve the provenance of shared history, summaries, new entries and pending questions. Prevent competing proposals from overwriting each other. | SQLite stores conversations independently of tasks. It supports immutable proposals, cursors, summaries and pending questions. |
| Discussion router and consultations | Use the current entry or a pinned provider and model. Bound each review to a solution revision. JEV can advise after mandatory checks. | The router supports both choices. A background consultation has a receipt and a recovery path. Shadow-mode JEV and feedback have recorded evidence. |
| Solution and approval | Keep the summary and detail on the same revision. Support review, comparison, approval and change requests. | Owned and native write jobs require an approved solution and its hash. The runtime can hold work for a typed change request and enforces admission and mutation checks. |
| Runtime and execution | Manage admission, one scheduler, workers and recipes, checkpoints, quota, budgets and recovery. | Runners and adapters are implemented. The coverage report lists limits for each mode. |
| Verification and delivery | Test and review the candidate against the approved solution. Integrate, apply locally or publish within the grant. | The worker and reviewer receive the approved solution. A bound DAG requires review of the first increment before parallel work. Integration follows the sealed recipe. |
| Learning and routing | Record usage and outcomes, ground lessons and skills in evidence, and verify provider policy and JEV recommendations. | The system records history, preferences and skill candidates. Promotion requires a decision. A JEV recommendation cannot authorize dispatch. |

The upgrade sequence is as follows: conversation/cursor → solution gate → MCP and two actual adapters. Then, there’s an explicit consultation and review process. The change requests are sent back to the conversation. Each step is reviewed and carried out in accordance with the contract. [Backlog](mvp-backlog.en.md) and [coverage](proposal-coverage.en.md) are marked as pending. CLI has been implemented and tested according to [Instructions for Revision 9](revision9-implementation.en.md). The old tasks still retain their authority; they don’t automatically connect to all desktop windows.

<a id="các-nền-tảng-được-kế-thừa"></a>

## Components carried over from earlier work

**Entries are not dependent on the provider:** Users can exchange ideas, discuss solutions, and finalize decisions with Codex, Claude, Kiro, or any other connected tools. OneCrew retains solution/revision, makes decisions, and uses shared inboxes. Codex is not a necessary intermediary. Multiple proposals and revisions are considered together, without any silos. The advisory tool is independent of the execution worker. CLI/MCP shares CONV that already exists. The host must actually call the tool. No self-access or private chat is allowed. See [A process that involves multiple tools](solution-approval.en.md#trao-đổi-qua-nhiều-công-cụ).

**Revision 7 – Review of the solution before implementation:** [contract SG01–SG05](solution-approval.en.md). OneCrew conducts research and proposes solutions. Users communicate with the entry Codex/Claude/Kiro, and the decision is finalized before implementation. When changes are needed in behavior/functionality, vi/contract reviews the situation, stops the affected part, and opens a change request. The entry does not approve changes on its own; it relies on user input. By default, an implementation worker is assigned to a feature. This process is carried out simultaneously when contract/ownership/dependency is confirmed, and the initial testing is completed. The binding mechanism owned/native and the typed change mechanism have been implemented. The callback chat mechanism is still missing; it will be implemented according to the interactions described in inbox/feed. There is one writer for native operations; parallel processing uses sealed DAG, and there are evidence-based reviews for each revision. The permissions of tasks assigned before this revision are not revoked by themselves.

**Native Flutter change NC01–NC04 / NW01–NW05:** [Contracts and limitations](native-change.en.md). Opt-in `execution=workspace` Let Claude directly edit the files within that scope, and also call the “recipe test” function within the same session. JSON The old versions still work properly. OneCrew It’s a bit complicated. I’ll run the tests again. The reviewer is independent now. I’ll apply based on the baseline hashes and the approved solution. Metadata/compiler Public inputs and cache are correct. version/hash It has been restored in the recipe that was granted. This is trusted native execution. It’s not something else. OS Sandbox. The runtime testing does not prove that the product tasks have been completed successfully. There are separate evidence for the live replay.

**Native audit trial NA01–NA04:** [contract and evidence](native-audit-trial.en.md). The operator selected `job native-audit TASK --reference ... --terminal` in the Claude audit task. The runner was stopped, and attempts were settled. The agent used Read/Grep/Glob in the filtered snapshot text. The session worker was retained for further processing. The reviewer was a separate session. task/usage/inbox/deadline was still retained. Citations were checked against the actual source before completion. The Cloud Auth trial was completed, with the reviewer accepting the results (outcome 739). There are notes regarding the review process, and APK has not yet been verified. This is an opt-in mode for auditing purposes. change/build or another provider has not been replaced yet. There are 30 native turns/600 seconds per invocation. Managed calls do not represent the total number of turns in the model. No fallback to another adapter is performed in case of errors.

Worker memory RV02Every step of the process involves receiving manifests and receipts, with the content of these documents being preserved within the specified limits. 36,000 Characters, types of parasites read/receiptIt’s important to keep track of the latest reviews. Not only do we need to use the three final results, but we also need to read through them again. The reading process is blocked at the link level, resulting in errors. The content cannot be displayed properly. The policy doesn’t allow us to complete the audit process. The budget for packets is different from the hard budget model. Even when there are insufficient packets, it’s still possible to retrieve the receipts.

**Review evidence RV01–RV03:** The reviewer received complete manifests and receipts within the limit of 45,000 characters. A maximum of 4 receipts per attempt and 3 additional attempts were allowed. There was a lack of evidence in the package; this does not mean that the source does not exist. The lack of actual observations still needs to be addressed. The rejection process has its own characteristics; it isn’t categorized as errors OAuth/quota/SDK from the feedback. The protocol keeps track of the overall history, with a maximum of 3 reports being rejected. The criteria for acceptance are not lowered. The “Read” state keeps track of the cursor/line position, while the Git status keeps track of branch/detached/dirty.. The explicit resume of the old task still exists, but no effort-watching has been performed yet. The new warning level is set, but calls/deadline and all pending questions remain unresolved.

**Warning regarding progress EW01–EW03/BP02:** At the safe checkpoint of the owned job, the policy v2 applies to newly created tasks REQ at 70% of the allocated time or duration (default: 70 calls or 84 minutes). The old tasks maintain a limit of 20 model calls or 10 minutes. REQ indicates progress/usage, with three options for continuation, pause for adjustment, or stop. This is the time that has passed; it may include waiting time. It’s not the active time CPU/AI. If no action is taken, then AI is not called. Continue setting new limits; do not increase hard limits budget/deadline. Pauses require explicit resumption; stops retain evidence. Requests use the inbox/terminal/local feed, which includes information about the bounded host, as described in notification-watch.vi.md. Do not set up schedules AI when the system is idle. Do not interrupt native processes worker/build that are currently running. Check again after returning to the checkpoint. Do not consider the worker’s reports as evidence of completion.

**Fixing issues after trial with CloudAuth (SR01–SR04):** The default search is recursive, with a page limit of 100 files. The browsing limits are set to 10.000 entry/depth 32. The details are specified in scope/query/coverage/truncation, and no limits are set for secret/link.. The receipt retains the arguments passed by the worker. The worker reads the manifest to find dependencies within the project. Empty results are not considered as valid scope/query/page. Only when source/page is met, is it considered a progress. Repeating the same evidence and root budget still results in a timeout. Claude aggregates the terminal counters, without adding them together iterations/cache. [Coverage](proposal-coverage.en.md) records the tests and limits. Resuming the process is supported, but it doesn’t mean that the trial is completely self-sufficient.

**Additional priorities for Claude and quota fallback:** [FB01–FB03](skills-routing.en.md) is used for the new snapshot chain of the default owned job **Claude Sonnet → Codex GPT-6.1-Sol → Kiro Claude Sonnet 5**, according to the operator’s preferences. During runtime, only one direction is allowed after a native quota error occurs, and the process is settled. Checkpoints, reviews, grants, and budgets are retained. provider/model is explicitly selected; the old tasks remain unchanged. JEV is not called for each operation; there is no quota reduction from reset hints. If a failure occurs, it is still reported as a blocked state using the existing recovery mechanism. There is no live exhaustion trial yet.

**Revision 6 – Skills from repetitive tasks and model preferences:** [contract SK01–SK04 / MR01–MR03](skills-routing.en.md). The history keeps track of all failures. Recurrences are counted independently for each task. Only skills that have been evaluated as effective are recommended. Candidates must review the correct revision before using it. The core is selected based on project/mode/technology/objective/rights, and its provenance is recorded. Model preferences apply to new jobs. JEV only serves as a placeholder after hard gates are passed. Quotas are reset when the user indicates that they are no longer relevant. [Coverage](proposal-coverage.en.md) records the status of the implementation process. The revision intervals of 5 still remain unchanged.

**Revision 5 – Consolidation of KiroCrew and CAO:** [Design and planning for implementation](architecture-kiro-cao.en.md) remains as the execution framework. The current upgrade sequence uses Revision 9 as the base. OneCrew is responsible for maintaining the scheduler, scope, approval, budget, and completion gates. KiroCrew handles the execution/recovery cycles, while CAO handles non-blocking operations/events/provider boundaries. CAO is an optional adapter that needs to be tested. It doesn’t serve as a secondary scheduler. It retains the existing Windows runner during testing. The missing parts of Revision 5 remain pending. P0 includes functionality for task execution, anti-ripping/recovery, evidence, and notification lifecycle. During idle times, AI isn’t called.

**Status of implementation of Revision 5:** [runtime/recipe, progress/evidence, local delivery, MCP entries and outcomes](revision5-implementation.en.md) It’s already happened. code/test; [coverage](proposal-coverage.en.md) Keep the missing gates in place. [Update the lifecycle of the announcement.](notification-watch.en.md)Enter the host watch for the tasks that have been assigned to them. giao/ACK Then pause when there’s nothing else to do. Checkpoint/runner/build It’s possible to transfer outboxes to local files using code. However, direct callbacks to chat sessions aren’t yet available. No promises can be made regarding callbacks when the host isn’t yet integrated and has not been tested.

**Revision 4 – Task assignment and inbox:** [contract BG/IN/UX](background-handoff.en.md). The tasks have been assigned, and the chat messages have been closed. The runner manages the workflow, while the separate runner recipes handle the long-term builds. Both the foreground and background Android processes share the same native slot in each state-root. No additional coordination models are required. The terminal only monitors the project → tasks → worker/build.. The required question is REQ has a revision; skip/defer remains pending. Events with batch/ack are independent of approvals. The host bridge sends notifications to the chat. The chat can be closed or not, but this doesn’t affect the inbox. The deadline for the workflow remains unchanged. No additional time is added when waiting for users. [Coverage](proposal-coverage.en.md) specifies the parts that have been verified and the limitations of the bridge.

**Priority revision 3:** [OneCrew has a enforcement mechanism.](owned-execution.en.md), [SPEC-007](../specs/SPEC-007-owned-execution.md). The entry only specifies the target/root/rights/budget. The runtime is self-assessed and executed. The following contract revisions 2 still apply regarding rights/recovered resources. However, the requirement profile/file is not used as a condition for preparing the entry. The CTS audit/push flows require host support; therefore, they cannot demonstrate autonomy. OE01–OE07 are upgrade gates. learning/JEV and its components OC still remain in backlog.

OneCrew is the core module that handles the process of exchanging and executing tasks. It receives contributions from various entries, keeps track of finalized solutions, divides tasks among workers, calls the appropriate workers, and monitors progress. Users continue to exchange information within the tool they are using. Conversation is a data module within the core. UI chat integration is optional after the adapter is implemented. It isn’t required for a fully functional Agile system.

**Status:** Milestones OE01–OE07 of revision 3 have been completed, with fixture/live pieces of evidence available. The contracts OC/LR are still not finalized, but they are still being tracked separately. The update of the documents does not grant permission to run job 8 for 8 hours. API is required to pay for or approve the final product. [SPEC-006](../specs/SPEC-006-portable-orchestration.md) is a quick review process. [backlog](mvp-backlog.en.md) determines the order in which tasks should be carried out. [coverage](proposal-coverage.en.md) identifies the code that is already available versus the code that is still missing.

Revision 2 incorporates the reviews from nine projects listed in section 12. The decisions are converted into mandatory contracts in section 13. The acceptance criteria for T20–T30 are also included. The nine frameworks are not included in the dependencies. OC01–OC12 remain as the current requirements. No second roadmap is created. The scope of evidence includes the lines/tests that have been read, rather than an audit of the entire code in each repository.

<a id="1-quyết-định-sau-review-toàn-bộ-trao-đổi"></a>

## 1. The decision is made after reviewing all the transactions thoroughly.

| Topics raised by users | The current decision | Requirement |
|---|---|---|
| OneTechAI takes many days to complete, consumes tokens, and is difficult to manage. | The small table to be delivered has AC. There are also evidence and budgets involved. The results are measured instead of using the number agent/spec. | OC02, OC09, OC12 |
| Readable specs, CLI approve | One content with a fast and detailed version, same revision; do not create a spec after each message | OC02 |
| Vai Conductor/Scrum Master | A thin conductor is responsible for planning, triaging, and reporting tasks. The code is used to manage the scheduler and maintain authority. | OC03, OC12 |
| Discussion before assigning tasks | It’s a common conversation before starting a task. Many entries are read/recorded with the same content. The solutions are finalized before they are actually implemented. | OC01, OC06, CS01–CS05, SG01–SG02 |
| Codex/Claude/Kiro All of them are involved in both giving and receiving tasks. | The entry connector is independent of the worker adapter. There is no requirement that both parties must use the same manufacturer’s products. | OC01, OC04 |
| After Kiro’s usage, it’s time for Claude’s turn. | Connecting to the same task; questions and approvals are still pending for OneCrew. | OC01, OC05, OC06 |
| It’s difficult to ask for clarification regarding these issues. | Send sustainable emails. Short questions with options/ recommendations. Only secondary branches that are waiting for responses. | OC05 |
| Memory chung | The history of conversations has shared information such as summaries, delta values, solutions, decisions, and evidence from various sources. It does not involve any private chatting. | OC06, CS02–CS03 |
| Many tasks related to this topic | DAG, pre-contracts, ownership/worktree separately. They are combined in a sequential manner with a gate. | OC07, OC08 |
| Review each section individually, and change the order of the sections. | Review snapshots according to the revision level. Only actions related to waiting for sufficient dependencies are prioritized. | OC11 |
| Models are arranged according to difficulty level, taking advantage of the allocated quotas. | Rule before: capability/risk before the quota; JEV added after the benchmark. | OC10 |
| It took a long time to make it by myself. It was already 8 o’clock. | The core is independent of chat, checkpoint/recovery, deadline, and cumulative budget. | OC03, OC09 |

**Change from 8 October.** The design now uses an independent OneCrew core. Kiro Crew serves as a reference, and the core can run without it as the host. Decision AI is invoked only where needed. The task entry and the execution worker have distinct roles. The project name remains OneCrew. “CodeCrew” in the discussion refers to the same project.

The [previous architecture](architecture-2026-10-08.en.md) and [previous backlog](mvp-backlog-2026-10-08.en.md) preserve the history. OC01–OC12 replace the R/CN/DF identifiers and spike order from those documents for the next phase. The contract below retains their scope, budget, and authority principles.

<a id="2-hiện-trạng-có-bằng-chứng"></a>

## 2. Current state and supporting evidence

| Capability | Existing implementation | Remaining gap |
|---|---|---|
| Spec CLI | onecrew/specs.py: list/review/diff/approve/request-changes/history | Local approval still lacks authentication and isolation from workers. |
| Ledger, inbox, and core | SQLite outside the source tree, admission and counters, Windows Job supervision, root/branch triage, reply effects, and transactional group cancellation | The current caller is a local operator. Trusted access from multiple entries and complete failure-state handling are missing. |
| Generic workflow | Spec/profile → plan → artifact → snapshot → gates. Live Codex/Kiro/Claude runs, background execution and recovery, and preservation of uncommitted bytes. | Subscription authentication is checked before dispatch. Claude coding, handoff, and cancellation have been exercised in trials. The full matrix of failure transitions is still missing. |
| Task and model assignment | Two-worker DAG and amendment, read-only Codex quota access, optional account reservation and usage deduplication, fixed goal budget, and a multi-repository gate over the commit vector | Authoritative cumulative accounting, routing at dispatch and fallback, and dynamic cross-repository scheduling are missing. |
| Output | Cards, diffs, revisions, scoped change requests, reordering, verified review branch, and file-level compare-and-swap merge into the target | Automatic rebase/conflict repair and authenticated acceptance through the entry are missing. |
| JEV | DPAPI-protected credentials and a working connectivity check via doctor | Semantic routing and benchmarking are missing. |

The entry CLI provides `entry connect/note`. It reads the spec, plan, progress, questions, and notes from a consistent ledger view. Each note carries a revision, idempotency information, and local provenance. Switching chats preserves the worker and budget. The local transport does not yet authenticate multiple entries. A note alone cannot amend a plan, grant approval, or establish a verified lesson. [Entry guide and limits](entry-context.en.md)

[SPEC-005](incremental-autonomy.en.md) delivered the CV app from an empty directory. Run RUN-20261008-232057-1d06d8 took **585.21 seconds and 14 calls**, required one real repair, and passed 19 gate checks. The runtime commit was bf2e673 and the product commit was ad3c748. The run recorded a suite of 69 tests. This establishes the local Codex profile’s behavior. General orchestration and the ability to block all external AI bots in production were not established. The customer had not accepted the product.

The old CV runtime allowed 3,600 seconds per run, 32 calls, 4 repairs, and 600 seconds per call. The newer `TASK-` workflow described here grants up to eight hours from submission and 10,000 managed calls. The profile allows at most three repairs and 600 seconds per step. Extensions normally retain the original deadline ceiling. When the user directly requests a retry of an expired task, `--restart-expired` allows a new window of up to eight hours, retaining the cumulative call count and the original grant. It does not apply to a shared goal (see `budget-extension.vi.md`). Fixture recovery and Codex→Kiro checkpoint handoff exist. An eight-hour soak run had not been verified.

<a id="3-một-core-hai-nhóm-kết-nối"></a>

## 3. One core, two groups connected together

```mermaid
flowchart TD
    U[Customer] <--> E[Codex / Claude / Kiro: discussion and review]
    E <--> C[Entry adapters: MCP / CLI]
    C <--> H[Shared conversation: events / summary / delta]
    H <--> S[Solution revision / user approval / change request]
    S --> O[OneCrew core: policy, scheduler, inbox, ledger]
    O <--> P[Conductor: propose a plan and triage when needed]
    H <--> L[SQLite + Markdown + Git/snapshots]
    O <--> L
    O --> A[Worker adapters with verified capabilities]
    A --> W[Codex / Claude Code / Kiro CLI]
    W --> R[Artifacts, logs, usage, and blockers]
    R --> O
    O --> V[Verification of snapshots and integration]
    V --> O
    O --> Q[Partial results and versioned questions]
    Q --> H
```

It’s a Python-based application that reuses CLI and SQLite. The blocks are considered modules, not individual services. The core operates independently, without relying on chat windows. An instance owns a queue/lease/process tree. Mutations occur through the core; queries don’t call models. When the core isn’t running, CLI reports an error or starts the instance correctly using a key. No second scheduler is created. The machine and processes must be running. sleep/offline should not be reported as being in the process of calculating anything.

Core is a state machine that is defined by code. It consists of a transaction and event/outbox within SQLiteDB. There’s no need for full event-sourcing, external brokers, or multiple daemons. The worker has two execution modes: `artifact` (read-only mode; it submits candidates for review by the core, then writes them down. It prioritizes keeping data from the current runtime state). And `workspace` (the worker modifies the worktree in a isolated manner. This mode is only enabled after authentication and stoppage). The mode is determined by task/capability. The worker doesn’t need to leave the sandbox to function properly. The supervisor manages processes. The conductor doesn’t have the ability to start the scheduler on its own. Details regarding module boundaries and adapter contracts can be found in section 13.

| Component | Responsibility | Boundary |
|---|---|---|
| Entry connector | Attach the conversation. Read delta/append contributions, submit/query/reply. Transfer the customer’s intentions from the source. | No tasks are owned, nor do any fake approvals exist. The indicators are synchronized after the durable period has passed ACK. |
| Conversation/context | Keep the content, provenance, cursor/summary, and questions related to each entry intact. | Exist before the task; does not create its own private history. It calls the model or grants permissions. |
| Solution/decision | Revisions of brief/chi sections, proposals, approvals, and change requests | One revision is approved for each task. The opinion AI isn’t a decision made by the user. |
| Conductor | Reading repos, breaking down specifications, triaging tasks, summarizing information | It’s just a proposal; no scheduler/retry or loop/budget are specified separately. |
| Core | Review/rights/scopes/budget/dependencies; dispatch, cancellation, recovery | The only source of states |
| Worker adapter | Launch/events/cancel/reconcile/artifact/usage | Actual capabilities; unsupported/unknown is clearly displayed. |
| Verifier | Test according to changes in scope/AC. Check for compatibility. | The gate has been revised. The workers didn’t make any repairs, so it remains in its original state. |
| Memory/ledger | Decisions, checkpoints, evidence, and history | Worker reports; core verification before updating |

Claude Desktop can be considered an entry point. Claude Code, on the other hand, is a different type of worker. It’s not assumed that all hosts have the same capabilities. API push, ACPSession resume or quota APIV0 is used. CLI Thin connectors based on the capabilities of each host’s tools. The host cannot be called yet. CLI It’s necessary to operate the terminal properly. There should be no labels attached to it; it should be integrated automatically. MCP It’s an additional mode of transportation when needed, along with contracts/rights.

KiroCrew Provide the lessons for the round. thi/recovery; CAO Provide lessons/educations entry/MCP, provider/backend And event delivery. OneCrew Maintaining the coordination of operations and the ledger. CAO It can be tried to use it as an adapter that operates on one device. worker/attemptTurn off the coordination function. quy/workflow Below. Antigravity and… DeepSeek Harness only examines the situation when there is a need for it, and during contract testing. Details regarding the boundaries and conditions are also taken into consideration. CAO And the order of implementation lies within… [revision 5](architecture-kiro-cao.en.md)No second scheduler is involved.

<a id="4-từ-trao-đổi-đến-giao-việc"></a>

## 4. From exchanges to tasks assigned

1. The user creates/selects CONV at the entry being used. Transactions are performed before there is a task. The contributions are appended with provenance/idempotency, and the durability is set to ACK. The entry is updated to include a summary and delta, along with any pending questions related to CONV.
2. OneCrew A survey regarding the rights to read/budget allocated, along with suggestions for solutions. Other entries can also provide feedback. Do not call all models at each stage. The proposal maintains the original version; the opinions of different entries should not be overridden by each other.
3. The solution has a maximum length of 350 words. It includes details such as conclusions, assumptions/evidence, AC/non-goals, and the revision level. Users can continue the discussion until a decision is made. The discussion does not constitute approval. If the specification has been fully reviewed, it can be reused.
4. Core approvals should be based on the correct solution revisions and execution grants. It’s important to create task-idempotent connections CONV/SOL.. The solution and permissions can be executed within the same task. There’s no need to re-check whether the permissions are still valid. Legacy jobs that don’t have any binding rules should be clearly indicated. No fake approvals should be created.
5. The conductor is broken down according to the results of the verification process. The cores are checked DAG/ownership/coverage AC before being dispatched. By default, an implementation worker is assigned to a feature. The initial results are reviewed before the process is scaled out.
6. Workers handle the technical aspects of the contract on their own. checkpoint/test/review. There are some obstacles that require a solution. A change request needs to be made regarding these issues. CONVHold the part that is affected first. apply/deliveryThe independent part can continue as usual.
7. Users can make decisions based on other entries. The core checks request/solution revision, records any changes made, and invalidates related evidence before resuming the process. Completion must be achieved with evidence according to the solution; user acceptance is recorded separately.

Minimum Handoff requirements: conversation/project ID, client_request_id to prevent repeated submissions. solution/spec ID/hash and approval references are also required. Goals/AC/non-goals, decision references, repo paths, and the base refs/dirty snapshot are also necessary. Permissions for actions are also required. Root budget/deadline, provider/model policies, dependencies, and review checkpoints are also important. Core records are root_task_id, plan/policy/grant revisions. Data related to the repos is missing in the granted permissions. If there are no business-related decisions, a request should be made. Conversations without any tasks do not have any execution capabilities budget/deadline. Guidance/assessments are provided using separate grants when required.

The worker’s report that “it’s done” isn’t sufficient. The completion status refers to the correct source snapshot, gate version, and evidence. The allowlist file isn’t the only proof that the function is still functional.

<a id="5-dữ-liệu-bộ-nhớ-và-quyền"></a>

## 5. Data, memory, and rights

The local directory belonging to core/project can be modified, except for the worktree. SQLite is responsible for maintaining the groups of records within DB.

| Record | Data that needs to be kept |
|---|---|
| Conversation/contribution/entry cursor | CONV before tasks, project bindings, message/reply refs, seq, actor/source, idempotency key, ACK and last-seen cursor |
| Context/solution/decision | The summary contains covered_seq/evidence references, proposals with base revisions, brief descriptions, and detail/hash. It also includes the user’s actual approval status, as well as information related to task binding and change requests. |
| Project/root/task/edge | Repo, AC coverage, plan revision, dependency, priority, ownership/state |
| Attempt/lease/dispatch intent | Backend/native ID, process identity, fencing generation, heartbeat, idempotency/reconcile |
| Request/reply/grant | Questions/options, action revisions, actor/provenance, rights and status of processing |
| Checkpoint/artifact/verification | Repo base, diffs not yet committed, manifest/hash, gate version, and evidence refs |
| Budget/reservation/usage | Original deadline, cumulative counters, quota snapshot/freshness, number of unknowns |
| Event/outbox | Sustainable events, pending notification, cursor/dedup |

Extending the record: `ActionIntent/Receipt` stores the payload hash, idempotency key, and results confirmed/unknown. `Handoff` stores source/target generation, each transition, and ownership. `CapabilityEvidence` stores adapter/CLI/OS version, auth mode, and probe/test refs. The budget includes reservations, actual usage, and amounts that are yet to be determined. AC/gate/task/spec has its own revision for precise invalidation purposes. These tables belong to the same core; no independent ledgers are created in each adapter.

Spec/brief/decision A summary is a Markdown format with revisions. source/artifact It’s either Git, or an immutable snapshot. DB To keep something safe/protected. hash/ref. Only keep the conversation content that has been shared. Do not enter private information yourself. transcript/hidden reasoning, secrets… or something like that. CV It’s really important to remember this. History has shared the source of information in order to be able to retrieve it later. Packets don’t send everything back at each step. It’s necessary to separate facts, assumptions, and proposals. AIThe customer’s decision and the resulting results have been verified. The summary is as follows: covered_seq/evidence Revisions are marked as “stale” when the input changes. This doesn’t cause any pending decisions to be lost during the optimization process. Project isolation prevents the use of incorrect data. memory/repo. [Data and API contract](shared-conversation.en.md) Description race/idempotency/CAS; various records CS It’s also a design.

Three independent states of behavior: execution (queued/running/waiting/recovering/stopped/failed/completed), verification (pending/passed/failed/stale), acceptance (not_requested/pending/accepted/changes_requested). The waiting reason distinguishes between dependency/user/quota/environment/budget. Cancel request and Cancel confirmed. No stop is reported when the process is still running.

Workers should not be treated as customers, nor should they modify the grant/ledger/gate. Capability entries. Workers should be isolated from each other, at least according to their tasks. The response requires a caller identity and a source of intent. This isn’t just about the JSON actor field. CLI local currently doesn’t ensure this. Similarly, OS user with full shell doesn’t provide any isolation, except through the prompt/directory. Before allowing any entry, it’s necessary to check sandbox/tool permissions or equivalent levels of isolation. Unauthenticated control endpoints should not be allowed to operate.

<a id="6-hỏi-lại-và-chuyển-công-cụ"></a>

## 6. Ask again and switch tools.

Requests for ID, conversation/solution, and task/plan revisions should be made after execution. The questions are short. The reason for having a user involved is also specified. Recommendations/options are also mentioned. The scope, time, and permissions involved in this process are also specified. The proposed action revision and the tasks affected are also mentioned. The status pending/answered/applied/rejected/expired/superseded. indicates that it’s a discussion phase, and no fake tasks need to be created. The poll inbox doesn’t use any models; it’s based on capabilities. It’s not a condition for receiving questions. Conversation-level requests need to be added. The ledger currently has constraints related to tasks.

For example, CV has not yet set a deadline for its retention period. The core asks, “How long should CV be retained?” This involves making choices and handling storage-related tasks. Task CSS can continue independently. There is no need for approval. It’s better to combine requests with the same revision instead of asking the same question multiple times.

Kiro’s usage has run out. It’s time to switch to Claude.

1. Attach project/conversation ID; receive solution/decisions + delta. If there are any related tasks, they should be processed. The output is verified, and the request remains pending. In the current code, the entry is connected to the task. Attach CONV represents a pending upgrade.
2. Claude shows the same request. The user responds, and the connector sends back request/action revision and provenance information.
3. Check the rights/freshness of the content, and then apply it once. The response will be the same as before; a different response will be given to requests that have already been processed. The response for old content needs to be re-evaluated. It should not be applied to new actions.
4. Continue using the old checkpoint/budget. The entry is changed, but the worker remains unchanged. The independent worker is not restarted.

If the **worker** runs out of usage: It is necessary to confirm that the old writer has been stopped. The side effects still need to be resolved. Save the source/diff/checkpoint files, and choose another worker in the policy that has been granted permission. If the lease expires, it cannot be proven that the process has actually stopped. Only new writers are granted permission after the lease expires. stop/reconcile. Fencing barriers report old reports. isolation/stop The old writer is blocking the file. There are no two writers involved; there’s no need for a reset. calls/retries/deadline. The native session may not be able to be transferred. It will continue using handoff at least. No promises can be made regarding the transfer of the entire chat history.

Handoff uses a state machine to handle the process in section 13.4. The entry is simply set to attach/read/reply in the existing task. No Handoff record is created for the worker. For the same provider, only native-resume is used when identity/version/workspace is valid. For different providers, a new session is created from the saved context. The context of the old agent remains as raw data; it is not converted into any system instructions or grants.

<a id="7-nhiều-task-liên-quan"></a>

## 7. Many tasks related to this topic

By default, **one implementation worker is assigned to each feature**. This mode is only used when contract/dependency/ownership is confirmed and there are early-stage review milestones. The design of having **2 core workers** is a capacity limit. It’s not always necessary to fill this capacity completely. It’s also not necessary to have 2 workers for each root task. It’s important to consider the overall budget and capacity when assigning tasks. Ownership and worktree/snapshot are separate from stash/reset, which refers to user-side modifications.

Example A: contract API → (B: backend, C: frontend) → D: integration. B/C only runs after A. Whether file/schema is used or not doesn’t affect the sequential order of the steps. Graphical cycles are rejected, or they are organized into a sequential sequence of steps.

The integration owner is assigned to the base branch, and the merge branch is also created. However, two separate branches are not enough. Multiple repos are used to store the commit vectors and contract versions. It’s not assumed that Git commits are atomic across repos. Local integration does not include publishing.

The “Gate” must run on the actual integrated candidate, before updating the target local branch or publishing it after it has been granted permissions. If worktree/snapshot is missing, an error message is displayed, and no fallback to the main repo is possible. If the target base changes after verification, candidate/evidence becomes stale. It needs to be rechecked and revalidated. The detailed criteria are described in section 13.7.

Contract/AC Creates a new revision. Only descendants/evidence is affected. The related worker is reconciled before proceeding further. The output is kept in the independent branch. The old event attempt/revision is just recorded in the history. No new tasks are completed, nor are tasks that were canceled re-enabled.

<a id="8-task-dài-và-phục-hồi"></a>

## 8. Long tasks and recovery processes

From 10/10/2026The new job has a default setting of **100 managed calls per 2 hours**. Explicit limits are given priority. The policy is closed when the submission is made; evaluation is based on **70% of calls or time spent**. It doesn’t auto-renew itself. The outcome includes costs/time spent on monitoring, along with retrospective evaluations. The history must include three tasks of the same type to provide evidence. The grant or calls cannot be changed automatically. JEVThe old task has the policies that it was granted with. Details and limitations: [Budget learning policy](budget-learning-policy.en.md).

“Up to 8 hours” is the maximum time that can be granted. There’s no need to exhaust this time limit. By default, the deadline includes elements like waiting for someone to complete a task, waiting for a certain quota to be met. The active time and each reason for waiting are displayed separately. If it’s necessary to extend the time, a clear grant is required. The time already spent should remain unchanged. No additional time should be added when the worker is restarted, or when child tasks are created.

The root budget includes time, calls, retry/repair/escalation, and observable usage. Conductor/evaluator/worker/reviewer is called by OneCrew and also belongs to the root category. Chat tokens from external apps cannot be measured; therefore, unknown/excluded should be recorded. The total cost should not be overestimated. The new run has the same goal of maintaining the root relationship and the overall history. The budget is not reset through other workflows.

Dispatch intent/reservation/lease before any side effects occur. Dispatch native/process and ID immediately after those side effects occur. After a crash, it’s necessary to reconcile with backend/source. The status is unclear, and it’s not possible to dispatch it again. Idempotency is used in cases where the adapter supports it. In other cases, it’s necessary to verify the steps involved. The side effects cannot be reversed, so it’s up to someone to decide what to do.

The checkpoint contains diffs that haven’t been committed yet. repo/baseArtifact hash, evidence, errors, next steps, and counters. There’s no need for the model to keep thinking continuously while waiting. Watchdog/status/cancel Follow the separate code paths. Receive notifications when the worker gets stuck. After a restart, check the deadline before making a new call.

A checkpoint is a point where the progress is committed to. If an error occurs during the writing of blob/manifest/DB, it is not possible to mark the step as “durable” or complete it. The side effects that occur are kept in a state that requires reconciliation. The dispatch of affected branches is stopped, and the workspace is preserved. The “best-effort” approach is not applicable for authority/checkpoint. “Best-effort” is only suitable for telemetry purposes, as it does not determine the state of the system. Restoring the system when both the core and the worker are dead is a separate process. The UI/server state can be resumed, provided that the worker is still alive.

There is no progress. The repairs remain unchanged for the same source. Environmental issues or budget constraints require that certain actions be stopped. Findings that go beyond the scope of the project should be put into the backlog. Only actions that are allowed should be carried out. build/test should be fixed within its scope; AC/gate should not be changed in order to pass the test. Deadline/cancel requires a new dispatch mechanism, and the process tree should be stopped. usage/sai is unknown and needs to be addressed.

<a id="9-model-và-quota"></a>

## 9. Model and Quotas

Revision 9: Separating the discussion policy from the execution policy. [DR01–DR06](discussion-routing.en.md)The default mode of conversation uses this method. host/session Currently, no worker from the same company is being spawned. “Asking Claude” is the current mode of consultation. The task model remains unchanged, and the default mode for the next chat session also remains the same. Auto/JEV Only when they are selected and sufficient in number. policy/evidenceIt’s a clear win for Claude-first. The preference for Claude-first is indicated below for the job implementation. The discussion regarding the routing still remains pending. JEV It’s currently in the shadow.


The order of selection is: ability/capability → type of task/risks ro/context → evidence of competence → quota/budget/latency. List/status/diff/test is available and can be used with the code. It’s clear that using the cost-effective model reduces risks. The architecture/division of responsibilities/use of multiple repos ensures that the system has sufficient capabilities. The number of lines of code doesn’t determine the level of difficulty.

The quota snapshot is stored as provider/account/window/reset/source/observed-at. It supports multiple short-term/weekly/credit-based windows, depending on the actual adapter. However, if the short-term windows are insufficient, then the weekly windows will not be sufficient either. There is a configuration option for swapping/reviewing these values. Missing or outdated data is considered “unknown” – it’s not 0, nor is it unlimited. “MAX” has not yet been confirmed as a variant or package for Kiro. Therefore, no hardcoding of packages, percentages, or reset times is performed in the policy.

It’s necessary to reserve the quota in advance, along with the actual usage after that. The external app may consume part of the quota, so the snapshot doesn’t guarantee a fixed percentage cap. The root counters are calculated for each attempt. If the usage is unknown after a timeout, it’s still recorded. Cumulative usage is deduplicated according to session/request. The cached input is kept within the input itself; no additional calculations are performed. The token is not reduced to USD/usage% accuracy when the provider doesn’t provide the necessary data.

Admission and reservation are managed by OneCrew. There are intake/planner/reviewer/retry such instances. It’s not just the beginning of an iteration. One CLI instance can contain multiple model/tool internal calls. The internal limits are strictly enforced by the adapter, provided there is evidence of such enforcement. Otherwise, only invocation/time and observed usage levels can be reported. For exceeding the threshold, it’s necessary to specify a maximum limit/delivery time. The “has been approved once” flag isn’t used to permanently disable the cap. The way reservations and crashes are handled is described in section 13.5.

It’s possible to prioritize capacity that is about to be reset, if it has sufficient capacity and the other windows are still functioning properly. You can switch to a different checkpoint or wait for the reset to happen, if that’s allowed by the deadline. Do not lower the risk level, avoid ping-ponging providers, buy credits on your own, or transfer API at a cost. Fallback/escalation should be set in the grant field. Also, set limits on root access, record the reasons for the policy changes, and specify the policy version.

Conductor only evaluates semantics when plan/error/scope is unknown. JEV is the optional evaluator, shadow/benchmark first; no approve/dispatch. Connectivity is not proven to be economical router. Only add when reducing total usage to achieved results, latency or interference without reducing quality; not build enough 16 old decision points as condition MVP.

<a id="91-chọn-model-có-bằng-chứng--bổ-sung-từ-trao-đổi-09102026"></a>

### 9.1. Choose a model with sufficient evidence—as suggested by the discussion with 09/10/2026.

Current status: The worker uses the model provided in the profile or the switch explicit command. `provider choose` is only proposed using rules. Complexity/tier/cost_rank The input data has not been calibrated based on historical data. Whether the test rules are correct doesn’t prove that the selected model is optimal. JEV There’s still no connection to the synthetic environment; the route has not been determined yet. The native tools of the worker are still disabled. The artifact mode already has a broker. read/search/sealed-check It’s a sequential process with separate rights/capabilities. Tasks that require browser/MCP/shell are not yet supported. The broker has fixtures and Docker evidence, but it isn’t considered a live model-tool verification tool yet.

The evaluation unit includes the working configuration: provider/model/version, reasoning, adapter/CLI version, prompt/context strategy, and the tools available. Tasks are categorized based on their type: stack/repo. The level of complexity of the requirements, risks, dependencies, context, and necessary tools also determine the classification. Only after filtering by permissions/capabilities/risks can we compare the quality of evidence, overall usage, latency, and quotas. Models are not ranked based on their name, size, cost per use, or number of lines of code.

LR01 — Decision-making documents and results. Stored before dispatch. task/spec/snapshot/policy Revision, job responsibilities, candidates/evidence sources, selection process and reasons for the choice. After the task is completed, it’s time to save the results. AC/gate Achieved, and yet still not verified. Individual user acceptance is required for all of them. attempts/repair/review/fallbackThe usage, whether known or unknown, and the time involved active/waitIt’s necessary for someone to intervene in this situation. If the adapter indicates that there are internal turns involved, then those turns should be included in the calculation. Do not combine tokens, credits, and percentage quotas together. Use them as they are. attempt/event Identity for deduplication. Results fail/cancel/unknown It’s also important to keep this knowledge, not just from those who have succeeded in their tasks.

<a id="92-knowledge-và-lessons-learned"></a>

### 9.2. Knowledge and lessons learned

LR02 – Knowledge that has a defined scope and source. Utilize SQLite for record/query. Markdown is used for the reader’s convenience. snapshot/Git contains the sources of evidence. There’s no need for the vector DB or any other services yet.

| Team | Content and usage |
|---|---|
| Knowledge project | Architecture, conventions, test commands, business-related decisions, known errors; project/repo is also included. The source revision and conditions that are still valid… |
| History of capabilities | The LR01 file is used for statistics based on the type of tasks and the configuration of the workers. It doesn’t consider a single pass as sufficient proof for any repository. |
| Lessons learned | Brief lesson, conditions of application, evidence references, expected impacts, scope, status proposed/verified/stale/superseded, and provenance |

A lesson such as “Changing this API requires checking both the Flutter client and the backend” should cite the contract and tests. A general opinion such as “model X is poor” is not a fact. Only the core writes or promotes shared knowledge. Workers and evaluators may propose it. A model’s self-reported confidence is insufficient for verification. Reassess validity when a source, model or tool changes. Do not automatically load stale lessons or lessons from the wrong project. Select relevant lessons within the context budget and retain source links. Exclude credentials and private transcripts from shared knowledge. Project evidence is not automatically shared with other repositories.

<a id="93-đánh-giá-và-cải-tiến-sau-công-việc"></a>

### 9.3. Evaluation and improvements after the work is completed

**LR03 — Evaluation of results and causes.** Each milestone has been configured. When the task is completed, an outcome record is created using code. Priority is given to test/AC/integration evidence. It’s important to separate product quality from the effectiveness of the process. Passing the test doesn’t mean that the product is ready for use by users. The causes of failure can be categorized based on evidence: code/model – lack of/incorrect context, vague requirements; tools/capability – environment, quotas, or unknown factors. There may be multiple causes. Docker-related errors don’t count as a factor affecting code quality. Self-review isn’t considered a reliable method of verification. Reviewers only use risk/policy. and AI/JEV when necessary to understand the meaning of the code. The results are still proposals until they are verified. There’s no need to use AI for every task.

LR04 – Adjusting the policy in a controlled manner. The process involves recording data, evaluating results, proposing improvements to the policy, testing the policy on actual tasks, applying the policy with certain limitations, and then monitoring or rolling back any inappropriate actions. The version of the tasks, sources, prompts, model/tools, policy, and rubric are also taken into consideration. This is done under certain conditions, with a set of test data used to evaluate the policy. The number of samples, range, and uncertainty are also considered. Data that cannot be compared is kept as unknown, and no conclusions about winning or losing are drawn. Quality/risk thresholds and usage/time limits are set before testing. Costs are not optimized by lowering the threshold or ignoring difficult cases. Not all tasks are run using multiple models; only a selected subset of tasks within the testing budget is run.”

The new policy must include evidence, version, criteria promotion/rollback, and the rights associated with its application. Changes to the granted rights are not subject to re-evaluation at each step. The ability to create requests is limited. The policy revision should be recorded in the new tasks. The model/rights remain unchanged during ongoing attempts. The history of old tasks is not changed. Quality/risk-based regression mechanisms are used to prevent policy modifications or updates. “Self-improvement” here refers to improvements related to context/tools/routing/workflow. It does not involve self-repairing the core, granting rights, or fine-tuning the model.

**LR05 — Repetition and role of JEV.** Before applying a model call, check whether script/template/test or the results have been validated and can be reused. The key to reuse includes scope, input/source/contract, and tool/environment related revisions. The source of change must be invalidated or rechecked. Do not keep cache stale to save tokens. JEV should only propose classification of task/triage when the rules are not sufficient. Benchmarks should be performed in a mode that only records proposals before applying routing. All costs associated with evaluation and benchmarking are calculated. If no improvements are demonstrated, keep the rule baseline.

Sequence of actions: LR01 telemetry → LR03 evaluation → LR02 lessons with evidence → LR04 calibration/promotion → LR05 reuse, and JEV depending on the results of the benchmark. These contracts also include OC02/OC06/OC09/OC10/OC12; this feature has not yet been considered as a completed functionality.

<a id="10-review-từng-phần-và-đổi-thứ-tự"></a>

## 10. Review each section individually, and change the order of the sections.

Review card: “What has been done / How to test / diff-preview / Checks whether it’s done correctly or not / Limitations / Decisions that need to be made by you.” The card refers to an immutable snapshot; feedback/accept/request-changes is associated with revisions. The new output doesn’t inherit the old acceptance. The human gate is only at the point where the agreement has been reached; independence continues.

Priority is given only to tasks that have enough dependencies fulfilled. The plan is updated using the “compare-and-set” method. It’s not possible to abandon task A in order to execute task B. Workers are also not stopped, nor is the budget changed. The interrupted tasks can be resumed using pause/cancel. Resuming is done using checkpoints, and any grants that are still valid are retained.

The following commands are the original design contracts. CLI actually uses `task submit/connect`, `request list/reply`, and the group `work pause/resume/reorder/review/request-changes`. See [workflow](general-workflow.en.md) and [review correction](review-corrections.en.md) for more details. `task move`/`output ...` are not yet aliases for CLI. Do not copy those proposed names for use in the execution process.

```text
onecrew task submit --spec <spec-id> --revision <hash> --grant <grant-file> --request-id <client-key>
onecrew task connect <task-id>
onecrew request list --task <task-id> --pending
onecrew request reply <request-id> --revision <action-hash> --choice <option>
onecrew task pause <task-id>
onecrew task resume <task-id>
onecrew task move <task-id> --before <queued-task-id> --revision <plan-hash>
onecrew output review <output-id> --revision <hash>
onecrew output accept <output-id> --revision <hash>
onecrew output request-changes <output-id> --revision <hash> --comment <text>
```

The task group run/list/status/cancel/outputs/preview and the specification currently remain compatible with each other. The query has JSON for the connector, and AI is not called. The decision-making group currently handles JEV connectivity issues. It isn’t used as a mechanism for approving customer requests.

<a id="11-thứ-tự-xây-và-phần-để-sau"></a>

## 11. Build order and post-deployment

1. CS01–CS03: Conversation that occurs before the task. contribution/ACK/idempotency: Context summary + delta with a provenance. The query does not call on AI.
2. SG01–SG02/CS05: solution revision + approval binding is required at every point start/submit/resume. There is no need to change the rights of legacy tasks.
3. CS04: Expose MCP/CLI and the read/write adapter. Try two actual entries in turn, along with CONV and not copy/paste. Then expand the tool further. DR01/DR02/DR04/DR05 continues: rules current-entry/explicit pin. A consultation review is carried out based on the revision, and the results are returned to CONV. There’s no need for JEV to call the designated provider.
4. SG03/SG05/CS06: The change request is returned to the conversation. The affected parts are held in place. The response is given from another entry. The output follows the solution and the event lifecycle, rather than polling. AI Polling is not used.
5. SG04Review of the initial stages. contract/dependency/ownership And then, it’s necessary to run it parallelly and check the results of the merging process. Keep the backlog in check. recovery/native provider fallback, routing/lessons There is evidence to support this claim. fault/soak It’s not yet completed.

[Backlog](mvp-backlog.en.md) Record the conditions at each stage of the process. There’s no need to wait for the entire roadmap to be completed before using the results of the current stage.

To be done later: viewer/chat UI are combined into one vector. DB and multi-user/distributed are used for registry purposes. The marketplace is also involved in this process. Policy generation is done automatically. JEV is mandatory. publish/deploy. is related to conversations. storage/API is the core part that needs to be built first. It’s different from UI, which is a separate component. The acceptance rate during the initial review is low. There are rework issues due to misunderstandings and integration errors. The total cost to achieve the desired results is significant. The number of interventions and waiting time are justified. The number of spec/agent/commit elements doesn’t change the final result.

<a id="12-nguồn-tham-khảo-và-quyết-định-áp-dụng"></a>

## 12. Sources and decisions regarding implementation

Snapshot review date: 09/10/2026. Link to the commit message, so that decisions can be made without relying on README/main changes. “Applying” below means applying the design contract OneCrew. No upstream code has been received yet copy/vendor, nor has a new framework been installed. If the code will be reused in the future, it’s important to check license/NOTICE for the correct code and to record the version in the development cycle.

| Sources and Snapshots | Lessons learned from the source checks | The decision regarding OneCrew | Contract / test |
|---|---|---|---|
| [Agent Orchestrator — 2c59fd2](https://github.com/OrchestratorInc/agent-orchestrator/blob/2c59fd29a9db9a82f17368644b7d130f72d6a8f2/backend/internal/session_manager/agent_switching.go#L584) | It’s a permanent transition. Stop the source and transfer ownership to those who generate the generation. The switch simply lists Claude Code/Codex/FX. | Learn about the handoff saga. Kiro needs to have adapter/evidence of them for himself. There’s no need to fork the entire app. | 13.4 / T21 |
| [Agent Loop System — 864d7ba](https://github.com/tylerdotai/agent-loop-system/blob/864d7ba969e9997f66cbbb48aa019d38e0dec5f7/src/agent_loop/action_broker.py#L346) | Approval based on payload hash. The action status is unknown. The reservation is made using a transaction in the same file. | Learn how to use action brokers and budget reservations. It’s not the default behavior for Unix-based runners to work on Windows. | 13.2–13.5 / T20, T23, T25 |
| [CAO — 089c53c](https://github.com/awslabs/cli-agent-orchestrator/blob/089c53ccfb056c9865d475ababb6ec7e4507c599/src/cli_agent_orchestrator/services/workflow_service.py#L1574) | Resumes attempts to reset the path. parallel/loop/stall of this workflow is still reserved. | It learns adapter/session. The core maintains its own scheduler and counters. This mode is not available in CAO. There are no parallel sessions in this mode. | 13.1, 13.5 / T14, T20, T27 |
| [Beads — a6fcf91](https://github.com/gastownhall/beads/blob/a6fcf915c05a92d2b38d9bdf9b43585322ca9dd5/internal/storage/issueops/claim.go#L24) | Claim CAS, retry idempotent, lease, and readiness | The tasks claim/dependency and SQLite currently have enough resources for the local core. No additional Dolt has been added yet. Lease does not replace process containment. | 13.2, 13.4 / T09, T21 |
| [LangGraph — 40a2e6d](https://github.com/langchain-ai/langgraph/blob/40a2e6d845054cc0cc17a6a169ca6e7394e5231c/libs/langgraph/langgraph/types.py#L893) | An interrupt requires a checkpoint. The process must be restarted from the beginning. | Learning pause/resume; the effect must be idempotent/reconcile.. The graph framework hasn’t been added yet, even though the state machine is small enough to be used effectively. | 13.3, 13.6 / T23, T25 |
| [Stoneforge — 0a7052a](https://github.com/stoneforge-ai/stoneforge/blob/0a7052a9ffa1fb42fafbff9d9b6b83fa48cdad95/packages/smithy/src/services/merge-steward-service.ts#L737) | RunTests It’s the default fallback repo, in case the worktree is missing. It’s a temporary worktree during the merging process. | I’ve learned how to integrate components, but I still fail when the source code is incorrect or incomplete. The integration candidate is accepted before the integration process is completed. | 13.7 / T26 |
| [Omnigent — 5305f53](https://github.com/omnigent-ai/omnigent/blob/5305f5386c7a02fdb99b98663a4b924c5f9f0acd/omnigent/policies/builtins/cost.py#L895) | Cost USD exceeds the quota; one approval request exceeds the limit for the sub-agent, resulting in a local cap being set. | Learn policy/inbox; OneCrew uses finite extensions and checks roots. USD is not considered as a usage% account. | 13.3, 13.5 / T15, T20, T22 |
| [Gas Town — 649b832](https://github.com/gastownhall/gastown/blob/649b832b7672bc7a2dbef26f5983aba6198b819b/internal/checkpoint/checkpoint.go) | Checkpoint has read the metadata/path/commit file. This particular record does not have its dirty contents saved. | Learning checkpoint/reclaim; OneCrew maintains the bytes of the changes. It only reclaims those bytes when the writer stops working. The entire role hierarchy has not been added yet. | 13.4, 13.6 / T21, T24 |
| [Athena Loops — 1a32fb1](https://github.com/luckeyfaraday/athena-loops/blob/1a32fb161c49607a9c6bbd2c5b67a25d08f5b4eb/agentloop/orchestrator.py#L180) | The loop seam is easy to understand. Offline probes show that the call budget is exceeded. The error at the checkpoint is still completed. The sequence of false to true happens. | Keep a small loop for verification and repair. Admit each call, with mandatory checkpoints. JSON is a boolean value with strict constraints. Do not use loops in the traditional sense. | 13.5, 13.6, 13.8 / T20, T23, T28 |

The details that influence the decision-making process are: [CAO Approval only for the script tier. It’s disabled by default.](https://github.com/awslabs/cli-agent-orchestrator/blob/089c53ccfb056c9865d475ababb6ec7e4507c599/src/cli_agent_orchestrator/services/approval_gate.py#L116); [Stoneforge Codex hardcode full access/never](https://github.com/stoneforge-ai/stoneforge/blob/0a7052a9ffa1fb42fafbff9d9b6b83fa48cdad95/packages/smithy/src/providers/codex/headless.ts#L146); [Stoneforgemerge/commit/push doesn’t have any test candidates in this function.](https://github.com/stoneforge-ai/stoneforge/blob/0a7052a9ffa1fb42fafbff9d9b6b83fa48cdad95/packages/smithy/src/git/merge.ts#L383); [Omnigent test restart keeps the runner PID running.](https://github.com/omnigent-ai/omnigent/blob/5305f5386c7a02fdb99b98663a4b924c5f9f0acd/tests/e2e_ui/approvals/test_approval_server_restart.py#L202).

Evidence of review: The code has been read, along with some related tests. The full suite of tests has not been run yet. Three Athena probes were used, with source snapshots and agents running offline. The maximum number of calls was 1, but 6 calls/completed were observed. The checkpoint creation process still completed successfully. The reviewer’s false positives were also considered to be successful. This is the behavior of the snapshots/runtimes that were tested. It doesn’t indicate any problems with the model or any errors that could be reproduced in OneCrew. The tests that were not successful were not recorded as OneCrew.

OneTechAI/Kiro The crew continues to provide information regarding Conductor, spec reviews, and issues related to scope. DeepSeek Harness is a candidate for being used as an adapter, as mentioned in point 3. This ninth review session isn’t sufficient to finalize its contract code. It’s not possible to generalize from this experience to fully understand or verify all files from all sources. No dependencies or functions should be added just because there’s a reference repo available.

<a id="13-contract-triển-khai-sau-review-source"></a>

## 13. Contract for implementation after review of the source

<a id="131-module-và-capability-thực"></a>

### 13.1. Actual modules and capabilities

The expected modules are: `core/store`, `core/policy`, `core/scheduler`, `core/supervisor`, `core/actions`, `core/inbox`, `core/budget`, `core/checkpoints`, `core/integration`, `adapters`, `entry`. These are logical boundaries. It’s not required to create file/service in P1. State transitions occur within the core; the adapter doesn’t have any queues, approvals, or overall budgets.

Adapter contract: `probe`, `launch(attempt_id, generation, grant, limits, workspace, context)`, `events(cursor)`, `cancel`, `reconcile(identity)`, `collect_artifacts`, `observe_usage`. Reply/events has a version schema. Events ID and attempt/generation have sequences. The transport reconnection is replayable, and there is no duplication of events. Only PID or a success flag is present in the events. `reconcile` returns alive/dead/unknown along with evidence. The “capability unavailable” value is clearly defined.

Capability matrix by adapter + CLI version + OS + auth mode: artifact/workspace mode, native resume, process-tree stop, launch dedup, structured events, internal-call limit, quota observations, containment. Enable only combinations with matching test/probe coverage; CLI version changes must flag evidence requiring re-verification. Native protocol/structured output is preferred; TUI parsing is a fallback with fixture/version and stops on ambiguous format. Windows native and WSL are distinct combinations; PID/path/workspace must not be mixed. Do not auto-enable full access to bypass missing capabilities.

<a id="132-một-transaction-cho-admission-một-owner-cho-tài-nguyên"></a>

### 13.2. One transaction related to admission, one owner for the resource.

It involves checking spec/plan/grant for revisions, dependencies, ownership, capacity, and budget. Then, it involves claiming tasks, creating attempts, generating reservations, dispatching intentions, and event/outbox. The condition uniqueness/CAS prevents both parties from claiming the same task/workspace. It also prevents the root nodes from exceeding the capacity limits. Transaction DB is not retained while waiting for CLI or when calling the model.

The process launch occurs after the commit is made. The identity native/process is retained immediately upon occurrence. A crash occurs around the time of launch, before it has been transferred to the reconcile phase. By default, no launch occurs at this stage. If the adapter cannot find the identity, then the attempt unknown/recovering is retained, and no new writer is assigned. The process identity includes host/boot/process, which represents the start time, or the backend generation, in order to avoid PID reuse. The “At-least-once” event delivery is combined with deduplication. No guarantee is given for “Exactly-once” behavior, as it may have side effects beyond DB.

<a id="133-approval-theo-hành-động-và-quyền-người-trả-lời"></a>

### 13.3. Approval based on actions and rights of the respondent

The canonical payload has a version schema. project/root/taskAction type + Execution parameters spec/plan revision, target/resourceGrant revision, set limits on the request, and set an expiration time if applicable. The hash value is removed from the fields that are used to determine the decision-making process. All fields that affect the execution must be bound to certain values. A request with the same key but a different payload constitutes a conflict. Any changes to the content create a new revision, and the previous approval cannot be reused.

The core commit reply + grant change + event/outbox in a conditional transaction with pending/current revision. A duplicate reply is equivalent to returning the old receipt. If there are conflicting replies, only one side can win. Workers are not allowed to use entry credentials. The value in `actor` is insufficient. The granted rights are not rechecked. The question is recreated from DB after both server/core and the runner are restarted. Pushing is just a notification that can be sent repeatedly. Timeout/non-response is handled according to pending/expired’s policy; no self-approval is performed.

<a id="134-chuyển-worker-và-phục-hồi-ownership"></a>

### 13.4. Transfer the worker and restore ownership.

```text
requested -> admitted -> stopping_source -> source_stopped
          -> checkpoint_committed -> starting_target -> target_ready -> completed
          (All steps have yet to yield results yet -> recovering; resources/预算 have run out -> waiting/stopped)
```

Each transition involves the use of expected state + source/target generation, as well as durable receipt. The destination cannot be written to before the source’s termination is confirmed. The side effects have been taken into consideration, and checkpoint commits are also utilized. The lease timeout only triggers the check; it does not prove that the writer has died. DB fencing prevents the old reports from being reported, while supervisor/containment prevents the old processes from writing files.

Target launch failed: The target was reconciled first. The source was not restarted, while the target could still be alive. If retry/fallback is valid, create a new attempt/generation along with the same root budget. If there isn’t enough evidence, keep the process in the recovering state and report the issue to the user in a brief manner. No automatic rollback is performed to remove source/diff.. Each state needs to be tested through crash tests, and there must be a case where ownership is switched between the two states.

<a id="135-ngân-sách-hữu-hạn-không-reset-qua-handoff"></a>

### 13.5. Limited budget; does not reset during handoff.

Before each managed invocation: `used + reserved + requested <= limit` within the transaction; reservation ID binds root/attempt/unit/amount.. Additionally, ID represents other data that is rejected. The root includes functions such as intake, planning, implementation, review, triage, and retry. Subtasks do not grant any additional permissions. It’s important to distinguish between the number of managed invocations, internal calls reported by providers, tokens, estimated USD, and account quota windows. Different units should not be combined together.

It has been confirmed that no launch occurred: the reservation was released once. It has been launched: the invocation has been used; the usage is calculated using an idempotent function based on the source. event/session counter. Timeout/crash It’s still unclear: the amount is kept as a reservation. The capacity budget isn’t paid, just like when it hasn’t been used yet. It needs to be reconciled before settlement. The provider doesn’t have any hard data available. token/cost It’s a reservation for… tokens/USD It’s just a preliminary estimate of the admission requirements. It’s possible that the requirements might be exceeded in one call. Record any excess requirements, block the new calls, and request extensions when necessary. There’s no absolute hard limit set for these requirements.

“Extension” is a grant revision with a new delta/duration/deadline. It remains unchanged. used/historyIt doesn’t use the boolean unlimited option. Retry/resume/switch No reset of counters. The no-progress policy uses the number of consecutive attempts with the same result. source/failure fingerprint, AC The progress and repair budget are used to determine when to stop. New logs or changes to the provider do not count as progress. Deadlines are checked during dispatch, after restarting, and during supervision. This applies even when waiting for a response. The threshold for stopping attempts and retry levels are determined within this context. policy/grantIt isn’t done by the worker lifting it himself.

<a id="136-checkpoint-và-replay-an-toàn"></a>

### 13.6. Safe checkpoints and replay

The checkpoint stores the manifest with a base vector of refs/commit, the staged and unstaged differences of the new file/untracked files within the scope, binary/mode/delete metadata required for rebuilding the source code, artifact hashes, evidence, counters, and next steps. It also stores the list of paths. Files outside of scope/secrets are not collected automatically. If there are missing bytes necessary for resuming, the checkpoint indicates that it is incomplete. In such cases, the workspace is retained, and a portable resume is not reported as ready.

Sequence: Write blob/manifest temporarily → flush and atomic rename according to the backend’s specifications. Then, the transaction points to the existing hash value, and the event is written. A crash occurs before DB. Commit can result in orphan blobs; DB should not point to an existing snapshot. Hash verification is performed during restoration. If there is a storage error, the dispatch is stopped. No errors are handled, and the completed status is reported. workspace/snapshot is still being used by attempts, requests for review, or recovery processes. retention/cleanup requires verification of references, as the writer has been stopped.

External actions have an intention before they are executed, and a confirmation after they are completed. Errors or timeouts that occur after the side effects are triggered result in `unknown`. Recovery can be achieved by using external verification or by leveraging the idempotency property guaranteed by the backend. No replay of the node’s actions is allowed. If LangGraph is used later, the effect within this boundary must be set accordingly. Node replay is not allowed to trigger the side effect again. There is no need to use LangGraph for P1.

<a id="137-evidence-đúng-source-trước-khi-bàn-giao"></a>

### 13.7. Evidence that comes from the correct source before being handed over.

Verification record bind project/task/attempt, spec + AC + gate revision, source manifest/commit vector, integration base, command, environment/toolchain fingerprint, exit status, and logs/artifacts. Missing evidence. Other failures and successes are indicated as “fail” or “pass”. The worker report is considered a candidate for verification. verifier/core indicates the final decision regarding whether it’s verified or not. The gate has been approved, and it cannot be changed by the worker to allow it to pass automatically.

The native Flutter gate separates the **context for AI** and the **local compilation input**. The context still filters the dung/path according to the policy. With the recipe `trusted_native` having been granted permissions, the runtime creates a separate testing directory containing the candidates and Dart files in `lib`. These files belong to the source roots that have been declared by the context. The additional data is only stored as a hash in the state; no bytes are sent to the worker’s prompt or blob. The hash is checked after testing and before applying the changes. This is a separation of inputs, not a sandbox environment like OS. Symlink/junction, source drift, and exceeding the capture limit cause the gate to stop. There is no fallback mechanism to run tests directly on the original source code.

Before the translation process, there is a gate check. package_config, package_graph, pubspec/lock And there are also available root packages. They’re missing. metadata/cache It’s an environmental issue. The candidate remains in the verify stage, and no attempts are made to eliminate them from the process. AI Fixing the code. Restoring the cache to the correct version is an infrastructure-related task, and there is evidence to support this approach. It isn’t something that can be done independently. `pub upgrade`. The receipt shows the actual configuration that was executed. It’s not possible to determine whether that configuration matches the lockfile, unless sufficient checks have been performed. These are the times when corrections are made. runtime/cache It should be noted that it comes with support, and there is no advertising involved. OneCrew Complete it on your own, without any interference from others.

Native changes have two separate sets of counts: a maximum of two rounds for content that is rejected by the policy, and a maximum of two rounds for errors related to test/review in the product. The total number of calls still receives a common grant. `repairs` is accumulated without being reset. The old tasks are categorized from the received data, and their history is not deleted. After an explicit resume, a review that was rejected due to exceeding the limit is used as feedback for immediate corrections. No repeated calls are made to reviewers, just to get back the same conclusions.

Integration lock is performed according to repo/target. A candidate is created from the base data that has been recorded, along with the selected branch/snapshot. The source hash is checked, and the test is executed as per the correct cwd. If there is a missing worktree, or if the source data changes during execution, then fail/stale is triggered. There is no fallback mechanism. The candidate is considered valid only if CAS is updated with the expected base data. If the base data changes, then rebuild/retest is triggered. push/deploy is an action that has its own permissions. Multiple repos maintain their own vectors and compatibility evidence. Updates from each repo are not considered as a single Git transaction across repos.

`execution.completed`, `verification.passed`, and `acceptance.accepted` remain independent. The output of the 5 items in item 10 shows whether they have been verified or not. Users review each item individually, rather than reading the logs or waiting for all tasks to complete. The feedback is stored in AC/scope, which creates a revision. Only the relevant parts are invalidated.

<a id="138-quyết-định-ai-có-schema-và-giới-hạn-rõ"></a>

### 13.8. The decision AI has a clear schema and boundaries.

LLM is used for decomposing, classifying risks, summarizing information, and triaging situations when rules are insufficient. It also serves as the code that determines rights/access/transitions/completion. No additional LLM is added to status/list/poll/reorder/checks or budget checks. JEV uses the same contract evaluator after the shadow benchmark; it isn’t a condition for core execution.

Parse evaluation results against a versioned schema with actual booleans (`true/false`), enumerated values and evidence references. The string `"false"`, missing or extra fields forbidden by the schema, and a failing or timed-out JSON yield invalid/unknown. Truthiness cannot produce a pass. Parsing retries consume the existing budget. Self-review cannot replace the verifier. An independent reviewer follows risk/policy and cannot start an unbounded chain of reviews. Each route/triage decision records its reason, input revisions, the policy/model version and the observed cost.

<a id="139-triển-khai-vừa-đủ-và-quan-sát-được"></a>

### 13.9. Enough to be deployed, and it’s possible to observe it properly.

P1–P4 represents the order in which the foundation of Revision 2 was built: ledger/inbox/approval → entry/worker → parallel/integration → quota/soak.. After the actual trials, the current upgrade sequence moves to P0/P1/P2 within [Revision 5, Section 8](architecture-kiro-cao.en.md#8-thứ-tự-triển-khai-và-điều-kiện-nghiệm-thu). The underlying contracts and evidence are retained, and there is no need to start over from scratch. The original framework, role hierarchy, or second-level scheduler is not used. Each stage can be used independently, without waiting until all functions have been fully implemented before proceeding to the next stage.

The status is taken from the ledger. AC What’s missing/what’s still lacking… The latest output that has been tested. owner/phase/wait reason, last verified progress, used/reserved/unknown Budget, deadline, and questions that need to be answered. Do not use numbers. token/log/spec It operates as a completion ratio. Memory transfer has limitations based on tasks. It only retrieves relevant contracts/decisions/evidence, along with additional links for reference purposes. The summary does not replace the original source. Queries do not call the model. T29/T30 Check for no-progress and migration/restoreT01–T19 remain in effect.
