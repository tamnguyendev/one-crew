> The historical version from before the review on 09/10/2026 (Asia/Saigon) still retains all the content that was prepared for review. The status and priorities in this version are not the same as those in the current baseline. See [Current architecture](architecture.en.md) and [Current plans](mvp-backlog.en.md) for more details.

<a id="kiến-trúc-onecrew"></a>

# OneCrew architecture

> Historical checkout workflow or design. See the [installed v2 architecture](README.en.md#current-architecture) and the [development roadmap](README.en.md#development-roadmap) for current status.

## Runtime implementation update — SPEC-004

The local CV profile now has one Python controller as the dispatch/budget authority, Codex JSON-only workers, deterministic task/risk routing, sealed host HTTP gates and bounded review/repair. Native Windows sandbox and Node guards support local tests; Docker remains an alternative requiring a working engine. Models do not own scope, tests or acceptance.

See [runtime contracts and limitations](autonomous-runtime.en.md), [SPEC-004](../specs/SPEC-004-autonomous-local-run.md), and [verification evidence](autonomous-coverage.md). The broader architecture below remains a target; free-form conversation, multiple repos/backends and pause/resume/reorder are not completed by this slice.

The baseline design is finalized on day 08/10/2026 after a comprehensive review of the entire process. This document outlines the components, decision-making rights, data, and implementation procedures. Review flow (`decision-flow-review.vi.md`, historical reference) describes the points DF and acceptance criteria. [backlog](mvp-backlog.en.md) determines the order in which tasks will be executed. The update of the architecture does not imply any changes in the rights related to task execution or acceptance of implementations.

| Component | Actual state |
|---|---|
| CLI review/approve spec local | It has been implemented. 24 tests have been recorded, with no issues related to the functionality of the worker. |
| Pilot review Flutter qua CLI | Claude made mistakes OAuth. The Codex reports and handles these issues through experimental bridges. However, it hasn’t been proven yet that this works properly during runtime cancel/recovery/gate. |
| Conductor, DecisionEvaluator, policies, and task runtime | Design phase, not yet implemented. |
| Kiro Crew acts as the host. | The candidate needs to have a “spike” function available; the possibility of integration with other systems isn’t yet determined. |
| Jev is a provider of evaluation services. | The candidate needs to perform a benchmark test. They haven’t yet called API, nor have they sent the source code to TypeSafe. |

The underlying decisions are as follows: CLI is used first. Customers communicate through Conductor. The model is chosen based on the task at hand. One DecisionEvaluator is used for all semantic evaluations. The code manages rights and budgets. Only one host is used to handle the queue. Each part of the process is delivered with its own version. The default roles use one model, and not every task must go through all the roles.

Priority requirements: It’s necessary to address the issue of prolonged tasks and the difficulty in making adjustments when using Claude Desktop with OneTechAI. Specific requirements: Controlling long tasks (`control-and-latency.vi.md`, historical reference). The host must be able to receive independent control over tasks, maintaining a budget throughout all roles. It should not report that it has stopped while the worker is still active.

Audit of actual history (`claude-history-audit.vi.md`, historical reference) An additional constraint is that product-level tasks must be associated with user flows that can be tested. package/commit And there should be corresponding evidence for this. All workflows, agents, sessions, and machines are related to these tasks, so they all contribute to the budget. Opening a new workflow does not create a new budget. The completion of the code, the green status, and the successful implementation of the test by users are separate milestones.

<a id="1-bản-đồ-trách-nhiệm"></a>

## 1. Responsibility maps

```mermaid
flowchart TD
    U[Customer defines goals and accepts delivery] <--> CON[OneCrew Conductor: discussion and coordination]
    CON --> APP[OneCrew: brief, specification, plan, and action request]
    U --> CLI[OneCrew CLI: review and direct control]
    U --> UI[OneCrew page in Crew, planned after the MVP]
    CLI --> APP
    UI --> APP
    APP --> POLICY[Host PolicyEngine: permissions, revision, budget, dependencies]
    APP -. event requiring evaluation .-> DECISION[Shared DecisionEvaluator]
    DECISION -. call by capability .-> JEV[Jev or a verified provider]
    DECISION --> DR[Assessment and DecisionRecord with provenance]
    DR --> POLICY
    POLICY --> HOST[HostAdapter: submit, control, reconcile]
    HOST --> CREW[One TaskRunner: queue, lease, session, worktree]
    CREW --> EXEC[ExecutorAdapter and capability/model registry]
    EXEC --> CC[Claude Code]
    EXEC --> KC[Kiro CLI]
    EXEC --> CODEX[Codex]
    EXEC --> DSH[DeepSeek Harness: trial planned for later]
    CREW --> EVENTS[Run events, diff, errors, usage, checkpoint]
    EVENTS -. scope, errors, or progress requiring evaluation .-> DECISION
    EVENTS --> GATE[Host-controlled verifier]
    GATE --> E[Evidence and output snapshot]
    E -. compare against acceptance criteria when needed .-> DECISION
    E --> REVIEW[Review each part and the integrated result]
    REVIEW --> U
    U --> HUMAN[Decision identifying the user and the specific revision]
    HUMAN --> POLICY
    CLI --> CONTROL[Status, cancellation, and watchdog handled directly in code]
    CONTROL --> HOST
```

The diagram shows the target architecture. Kiro Crew is a candidate for TaskRunner. The transport from ExecutorAdapter must be proven to be reliable. It doesn’t assume that all three CLI modules use the same ACP. PolicyEngine is a control module that’s connected to the host. It’s not a secondary scheduler. The host must verify its control rights, including along the CLI path. This path doesn’t rely on the Conductor or evaluator.

The end-to-end review identified 16 decision points, DF01–DF16, from conversation through recovery (`decision-flow-review.vi.md`, historical reference). A shared DecisionEvaluator returns a typed assessment. The host’s policy retains the authority to act on it. The evaluator may not dispatch, approve, change scope or budget, or block status and cancellation. At the time of this design, the policy and evaluator layers in the diagram had not been implemented.

| Responsibility | Owners of the targets |
|---|---|
| Queue, lease, retry operations, process/session, schedule | Only one host available; Kiro Crew if it’s through Spike. |
| Create and organize the worktree for the task | The host as adapter has been tested. |
| Content specifications, roles, gates, and criteria for evaluation | OneCrew |
| Semantic assessment | DecisionEvaluator Only provides evaluations/ recommendations; no rights of enforcement are granted. |
| Implementing the decisions, routing models, and budgets | PolicyEngine at the host; checking permissions and freshness at the time of the action. Save DecisionRecord. |
| Results of the tool, and the status of the native session | The runtime backend has been standardized by HostAdapter, and its original values are still retained. |
| Status of task execution | The host is the only source of it. |
| Results of the technical verification | The verifier has the gates fixed, and the evidence is correct for the specified revision. |
| Product specifications, scope of distribution, and rights of issuance | The customers have been granted the rights they deserve. The host has recorded and enforced these rights. The evaluator does not approve these rights on their own. |
| Project memory | The crew or repository has been selected. OneCrew only retains reference/provenance. |

No separate queue is created for OneCrew next to the host. The repository OneCrew stores specifications, approvals, decisions, evidence, and output information. The status of the host can be recreated, but the decisions made by the customer are permanent records with a reliable source. They cannot be recreated based on assumptions or results from transcripts or other outputs AI. The boundaries for SQLite of CLI have not yet been established.

<a id="các-interface-và-ranh-giới-dữ-liệu"></a>

### Interfaces and data boundaries

| Component | Receive and pay | It’s not allowed to own it. |
|---|---|---|
| Conductor | Messages + states with a source → brief/spec/plan or proposed actions | Approval for customers, queues, and separate retry cycles |
| DecisionEvaluator | DecisionRequest Context limitations → Assessment involves certain uncertainties and uncertainties regarding the provenance of the information. | Tools for fixing repos, dispatching tasks, increasing budgets, and fixing policies. |
| PolicyEngine | Optional assessment + current rights/status → allowed actions or reasons for waiting, DecisionRecord | It’s a default right when there is a lack of data, or when the mandatory gates are omitted. |
| HostAdapter | Valid actions → native run ID, events, status/control/reconcile | The process is marked as completed when the backend has not yet confirmed it. |
| ExecutorAdapter | WorkPackage → artifact/diff/log/usage and actual capabilities | It allows for the creation of targets, workflows, or models that go beyond what’s specified in the policy. |
| Verifier | Snapshot + gate version → technical evidence | It’s better to replace the customers or fix the gates so that they can be green again. |
| Output/Decision store | Immutable snapshots + decisions with revision → review/diff/history | Let the worker approve the snapshot, or have it reviewed by someone else. Or, let the budget be determined accordingly. |

This is a design contract, not a list of existing module codes. The registry records backend/model/effort for support, context/tools, cancel/resume/usage for testing results. The capabilities are not known yet; they are marked as “unknown”. They don’t have any default settings.

<a id="luồng-vận-hành-chuẩn"></a>

### Standard operating procedures

1. **Explanation:** The conductor holds the briefing, while the source of decision-making is also involved. Clear commands are sent directly to the handler. Only when necessary, semantic questions are used by the evaluator.
2. **Suggestions:** Highlight the small deliverables, AC, and non-goals. Check the nhanh/chi sections and their dependencies. The user can review the specifications and grant permissions for execution. It’s possible to make the same decision in both cases.
3. **Preparation:** Create a plan with revisions, output checkpoints, and clear ownership responsibilities. Evaluate the complexity/risk levels, and choose the appropriate model configuration based on those factors. Tasks that are too complex should be broken down or simplified before proceeding.
4. **Dispatch:** The host checks the rights, revisions, budget, dependencies, and leases. The idempotent function is submitted through an execution path. The old assessment isn’t sufficient for execution.
5. **Implementation:** The worker handles events and checkpoints. The host measures usage/performance. The evaluator is called only when there are issues outside of its scope, when errors occur, or when signals need to be evaluated. All iterations use the overall target budget.
6. **Verification and review:** The verifier checks the snapshots. Each part is reviewed with details about the differences, evidence, and methods used for testing. Feedback is given within the scope of the test. The dependent parts are left pending, while the independent parts continue to be tested when allowed.
7. **Delivery:** Check the assembly and ensure that it meets the requirements of AC. Record the customer’s acceptance criteria. Publish/deploy Check the permissions granted to the individual who completed the work. This does not depend on the worker’s completion or AI score.
8. **Interventions and recovery:** status/pause/cancel/reorder/reconcile is the code that is used at any given time. It maintains the output, budget, and history of the system. It does not need to be reset when the model or session changes.

These steps are not required; each step does not necessarily involve calling AI. The matrix DF01–DF16 (`decision-flow-review.vi.md`, historical reference) determines the triggers and the specific authorities involved.

After overall review on 08/10/2026, orchestration boundaries are clarified: Conductor proposes goals and decomposes work; TaskRunner/host is the sole execution path, owning task/run, queue, retry counter, and budget. Conductor sends plan-change proposals via adapter; do not open a separate scheduler/retry loop. Upon integration, prove that the host's native planner/replan uses the same scope and counter, or disable the redundant layer. Without this evidence, do not enable automatic workflow. Prioritize validating Crew's existing conductor scalability before creating an independent execution conductor.

<a id="onecrew-conductor-đầu-mối-trao-đổi-với-khách-hàng"></a>

### OneCrew Conductor: The person who interacts with customers.

Additional requirements on day 08/10/2026: The user acts as a customer, exchanging and requesting information through a central point. OneCrew is responsible for receiving tasks and coordinating the roles of those below it. The “Conductor” role serves as a central point for communication, helping to clarify requirements and tracking the progress of tasks. This is a design phase; there is no actual dialogue/dispatch mechanism available at this time in CLI.

| Vai | Responsibilities and Decision-Making Rights |
|---|---|
| Customers | Choose goals, priorities, scope, and budget; review and make changes as needed; accept the results of the product development. |
| Conductor | Understand the needs, retrieve information from reliable sources. Identify areas where there is still a need for improvement. Propose solutions to these issues. Draft preliminary specifications. Coordinate within the granted authority. Compile the results. |
| Worker/tester/reviewer | Carry out the assigned tasks and return the artifacts, evidence, and blockers. Select the necessary roles according to the workflow. Do not try to handle everything through just one role. |
| Host and Verifier | Maintain the execution state, check permissions/budget, call gates, and verify the technical results. The Conductor does not replace these checks itself. |

An exchange can begin even before there is any specification or task to be carried out. The conductor keeps a record of the goals, agreements reached, assumptions, open questions, and decisions that need to be made. Every decision is based on the customer’s feedback during the exchange. The suggestions put forward by AI are not yet considered as decisions by the customer. No new specifications are created after each message exchange, and no tasks are assigned just because a certain topic is mentioned.

The conductor distinguishes between the three intentions within the same conversation.

- **Questions for information:** Read the necessary sources/documentations/evidence. Provide the sources and indicate their reliability. Clearly indicate any parts that have not been verified. The command for reading status data still uses the data from the host, without needing to call any models.
- **Clarify the requirements:** Update the brief. Ask fewer questions that might affect the outcome. Present the choices and their consequences in a language that is easy for users to understand. The survey work has its own limitations within the budget allocated for it. It doesn’t become an actual implementation process.
- **Offering or proposing changes:** It involves proposing the scope, acceptance criteria, budget, and related details. A preliminary specification is created when the user requests to finalize the details. During the execution process, feedback is categorized into those that need to be clarified within the scope, those related to the backlog ideas, or those that require further review. Steps outside of the scope have not yet been taken.

The process of delivery involves the following steps: exchange of ideas, proposal submission, preliminary specification review, customer approval of the final version, and then execution once the necessary permissions are granted. worker/test/verify/review is also considered to be appropriate. The conductor reports the results and the testing methods. Finally, the customer reviews the product. Approving the specifications and granting permissions are two separate decisions, but they can be made by the user at the same time. There’s no need to re-ask for the permissions that have already been granted. CLI currently only allows for approval of local specifications. It doesn’t support granting permissions through chat or forcing certain steps to be carried out.

Task packages descending include `product_task_id`, approved spec revision, objectives/AC/non-goals, repo and ownership, authority/budget limits, and required dependency/artifact/evidence. Conductor is assigned and handles deployment selection within that scope; it does not self-approve its spec, change AC, increase budget, or replace user acceptance with worker completion reports. Reporting back to the customer focuses on test results, missing parts, observable costs, and decisions requiring customer action.

The conductor maintains their identity and makes decisions over multiple rounds. However, there’s no need to run models or think continuously. Use summaries based on sources and host events. Only call the model when there’s a message or event that needs to be processed. Don’t read through the entire transcript, nor do additional reviews for each step of the process. Costs related to communication, surveys, coordination, and workers are included in the same goal. When `product_task_id` is generated, the previous costs must be taken into account; the budget isn’t reset. Numbers that haven’t been observed are marked as “unknown”.

Comparison: [Documents belonging to Kiro Crew’s agents](https://github.com/kirodotdev/KiroCrew/blob/main/src/kiro_crew/docs/agents.md) – reads the date 08/10/2026. Describes the conductor that uses the work ledger. Links the work items to the session. Evaluates the completion using the acceptance evaluator. OneCrew adds the contract exchange/verification process mentioned above. This isn’t a confirmation that the extension seam has been integrated or that it’s been successfully tested on this machine. The host snapshot still needs to be verified using existing spike tests.

<a id="2-chiến-lược-tích-hợp"></a>

## 2. Integration Strategy

Order of selection:

1. App/extension is supported. CLI calls the endpoint. Or SDK has a contract.
2. The thin adapter has a contract test. It’s also a version of the host.
3. A small upstream patch or fork is needed to add a required seam verifier.
4. Independent runtime is only possible when the above solutions meet the required criteria and when the costs associated with maintaining them have been calculated.

It doesn’t directly access the private internals of many modules. One `CrewAdapter` covers submit/status/cancel/resume, and it provides capability/version clearly. Commands that aren’t supported should be marked as “unavailable”. The backend cannot be changed silently.

In the initial version, it’s necessary to select a verified backend for each host/run.. The fact that the router changes the model within the same backend, and the change of backend itself, are two different features. Running multiple backends in parallel can only be enabled after capability/spike confirms it’s safe to do so. A single row in the backend registry isn’t sufficient to ensure this feature is implemented properly.

The required scope is Claude/Kiro/Codex.. If it’s necessary to separate from Crew, then the interface executor will have a Claude programmatic adapter, Kiro ACP, and Codex app-server. This is a backup solution. The two dispatch methods cannot be implemented simultaneously in MVP.

<a id="3-workflow-có-hai-mức"></a>

## 3. The workflow has two levels.

### Quick task

Recreate the issue → Make minor changes → Check the objectives → Review the differences → Ready for integration.

<a id="feature-có-thay-đổi-hành-vi"></a>

### The feature has changed its behavior.

Spec + acceptance criteria → testing → development → verification → independent review → integration gate.

Only those parts with separate ownerships are fan-outned. For those steps that involve file/schema, they are arranged in a sequential manner. The default value for this parameter is two simultaneous workers. This serves as a starting point for measuring resources, rather than a fixed limit that has been implemented.

Don’t turn every time an agent stops into a full test suite execution. The scope of the tests changes before that happens. The integration tests are executed when the results are combined together.

Contractual control of scope (`scope-control.vi.md`, historical reference) Applied before dispatch: Scope, AC, and budget are outside the capabilities of the worker. Additional detections can be categorized as either corrections within the scope, backlog, or suggestions for changes. Any new workflows with the same common goal `product_task_id` are used. The number of rounds and budgets are not reset. The host checks for permissions/budgets, while the reviewer checks the meaning of the diffs with AC. It’s not enough to simply use the allowlist for files to detect all possible scope creep issues.

<a id="review-đầu-ra-từng-phần"></a>

### Review of the output of each section

Additional requirements: Customers can view and provide feedback on each individual component before the entire task is completed. This is a review of the output, which is different from approving the specification before implementation. This feature is not currently available in CLI/runtime.

When dividing tasks, Conductor proposes milestones that can be evaluated by users. This includes one screen, one workflow, a portion of the documentation, or a change in the code. diff/test. Do not use the number of files or agents as the unit of measurement when submitting the proposal. Any milestones that require customer approval before proceeding to the next step must be clearly stated in the plan. There should be no additional reviews for each technical step.

There are two ways to access the same review process: either by submitting your own work when it reaches a certain stage, or by having customers request to see the current progress of their work at any time. If there isn’t yet a final version of the work, then it should be reported as not ready yet. If there’s a draft version, it should be shown to the customer so that they can provide feedback. This includes specifying any limitations or issues that still need to be addressed. The draft version cannot become the final result without going through the necessary steps. It cannot be ignored altogether either.

Each time a checkpoint is created, it contains `output_id`, revision/hash, the task and spec revision, repo/commit or the manifest snapshot. Part AC relates to the artifact/way of opening or testing, as well as any missing elements. The version being reviewed must be stable: the worker does not overwrite snapshot/demo, so that users can see the content of the version that has been recorded. Checkpoints only contain data that is appropriate for the project’s access rights.

The conductor presents a brief description of what has been done in this section; any changes made compared to the previous version; how to view/experiment with the results; what hasn’t been achieved yet; and the decisions that need to be made by the customer. Users can review any checkpoint and compare it with the previous version. They don’t need to read the entire transcript or wait for all the tasks to be completed. Reading the list/checkpoints/evidence that has been saved doesn’t require using the model. However, requesting further analysis may still consume tokens.

Feedback can include acceptance of this part, requests for corrections with comments, or suggestions for the draft version that has not yet been approved. It’s decided to associate the correct output with the AC section, thereby separating it from the technical gate state. The history remains unchanged; if the output version or related dependencies change, then the freshness must be re-evaluated. It’s not allowed to accept the old version as the new one. Only when there are multiple open outputs, should Conductor clarify the details before making a decision. Silence should not be considered as an agreement.

It is required to adjust the scope of tasks to be within the budget. Any tasks that fall outside this scope should be moved to the backlog or proposed for modification. The host should keep track of the steps that depend on unresolved issues or those that need to be fixed. Independent tasks will continue to be carried out as long as there is still capacity and budget available. If the dependent tasks have already been completed after receiving new feedback, then the assignment of those tasks should be stopped. It’s necessary to perform a checkpoint based on the capabilities of the adapter, and to re-evaluate the results that have been generated. The stop condition should be triggered when the host confirms that everything is ready. The counter retry/budget should not be reset, as this would mean starting another review process.

Accepting only a portion of the tasks without completing them completely, and without granting any permissions. publish/deploy. It’s still necessary to complete all the tasks. ACThe integrated gates are located on the assembly board, and the user-defined acceptance criteria are also specified. Each component is connected to the Conductor pipeline, and after the spike host process is completed, no additional schedulers or dashboards are required.

<a id="đổi-thứ-tự-công-việc"></a>

### Reorder Tasks

Customers can tell Conductor to “do B before A”, “move C to the end”, or use CLI to rearrange the order of operations. Conductor displays the order of operations, and this affects the ongoing processes, dependencies, and review points. The host updates the execution plan using the same adapter/queue that is currently in use. This is a design concept; no actual reordering or runtime commands have been applied yet.

- It’s not yet time to proceed with the actual execution. The new order should be applied for the subsequent dispatches. There’s no need to ask again when the order is already in place.
- The “Running state” only changes the default order of operations. It doesn’t actually stop the worker itself. To make the change immediately, the client requests a pause in the running state. The host requests a checkpoint or pause, depending on the capabilities of the adapter. This allows for the preservation of artifacts and the confirmation of the current state before relinquishing resources/ownership. If it’s not possible to pause, a reason is reported. Neither the change has been completed, nor has the writer been opened.
- Having dependencies or mandatory review points is a priority. For example, if B requires an output from A, then B will still wait for A to complete. The conductor can explain this and propose priorities for the sequence of conditions that are within the scope. To remove dependencies, use mock-ups or alternative methods of evaluation. It’s important to assess the impact and review any changes that may be necessary to meet the desired order. Do not simply remove conditions to achieve the desired order.
- **What has been accomplished:** The acceptance process was not rerun or canceled just because the plan needed to be changed. Rework of the process only occurs when there are requirements or evidence that no longer apply.

Changing the order simply creates revisions to the plan and schedule. It doesn’t change anything else. If there are any reasons for such changes, they should be noted. The specifications should not be changed, and the valid output should not be lost. There should be no resetting of any settings either. budget/retry. The content, rights, budget, or commitments specified in the spec are handled through a separate process. The conductor is the party that proposes and implements the customer’s wishes. The host remains the sole source of execution. No separate queue is maintained during the chat process.

The adapter must check the current revision and status when applying the changes. It must also ensure that the order is consistent across hosts, and that no duplicates are sent. If a task has changed its status, or if another user has changed the plan, conflicts must be resolved with the new status. The old order should not be overwritten silently. `task list` distinguishes between priority levels and the status of tasks that are ready or waiting. The notification only indicates the order that has been confirmed by the host, not what the Conductor thinks about the requests.

<a id="4-trạng-thái-và-bằng-chứng"></a>

## 4. Status and evidence

Maintaining independent states of mind:

- `execution_status`: Queued, running. waiting_input: Interrupted, failed. Completed, cancelled. The map value comes from the host; it always retains its native value.
- `verification_status`: not_run. Running, passed, failed, unknown, stale. Based on evidence from the verifier.
- `acceptance_status`: not_evaluated. Verified, rejected, accepted, stale. `verifying` is currently being evaluated against all the conditions. This doesn’t mean that the customer has accepted the proposal yet. `accepted` only applies when all the conditions in gate/AC are met, and when the decisions regarding the customer are still valid.

The decisions made by the customer are kept separate, according to output/spec revision. The green gates do not make these decisions on their own. Rights to run, deploy, and approve specifications are also separate grants. They can be granted together, but the scope of these grants must be clearly defined. This is the target schema. The existing CLI specification in this document does not change.

The additional control projections for `pause_requested`, `paused`, `cancel_requested`, `budget_exhausted`, and `connection_lost` should be accompanied by explanations/evidence. User requests should be kept separate, with their status being reported by the actual host. Specific mappings must be verified through the adapter contract test. These statuses do not create any queues or second-level schedulers.

`completed + rejected` is a valid result: The agent has completed its task, but the work has not yet been completed. CLI indicates the reason for this situation, as well as the next steps to be taken.

A minimum set of evidence records includes:

- task/run/attempt ID and ID are native to the host.
- repo realpath, base/head commit, the manifest hash of the input and output.
- workflow/skill/gate version;
- Command arguments, current working directory, exit code, time elapsed, timeout, log with the secret filtered out.
- The model that requires input and the model that can be observed, runtime/adapter version.
- The hash diff is reviewed, along with the reviewer’s results. It is also determined which artifacts this applies to.

Changing code, tests, specs, or gates after verification renders related evidence stale. Proving a clean commit is insufficient if uncommitted files exist; the manifest must include the actual content checked. The agent must not modify the evidence repository or the verifier used for its own acceptance run.

The records are linked through `product_task_id`. The upfront costs for tasks related to linking through ID are incurred, and then the links are transferred. The number of resources used is not reset after this process.

| Record | Main content and the person being recorded |
|---|---|
| Brief / SpecRevision | Objective: AC/non-goals. Source of exchange: nhanh/chi. The conductor creates the proposed document. |
| Approval / ExecutionGrant | People who are involved in actions, revisions, and managing rights/budgets; control services that record decisions made by customers. |
| PlanRevision / WorkPackage | Dependency, ownership, checkpoint, spec revision, and the allocated budget are all specified. The host is checked and the proposed recommendations are evaluated. |
| DecisionRequest / Assessment | Stage/event, input hash, question/rubric version, missing source, typed output, provider/usage. The evaluator only records the assessment results. |
| DecisionRecord | Assessment or rules, policy version, reason codes, actions, status of application/stale, and source of authority; PolicyEngine recorded |
| Run / Attempt / BudgetLedger | ID Native; request/observed Model; Events and a unified counter. Host writes and reconciles data. |
| Evidence / OutputRevision / CustomerReview | Snapshot, gate, manifest, AC. This is a way of testing and making the right decisions regarding revisions. verifier/control – Services are recorded according to their roles. |

These records are data contracts. It’s not necessary for each record to be a separate table or service. Except for the approval spec local, these records don’t have any product implementations yet. The permissions of the workers should be limited to the workspace and the artifacts they’re assigned to. The boundaries of the storage areas need to be verified using the host/tool policy before automation can be enabled.

<a id="5-gate-và-quyền-theo-vai"></a>

## 5. Gates and the rights to play the roles

Separate the policies out from each other. OneTechAI It’s not related to industry-specific knowledge. Pack develops software that provides roles for users. spec/test/build/reviewThe industry only adds requirements when the project is selected.

Builders are not allowed to self-test and approve the results in order to get the project green. This must be verified at tool/sandbox/host, and the final differences must also be checked, not just through the prompt. If the adapter fails to ensure these boundaries, the doctor will mark it as “degraded”, and the workflow will not be executed automatically.

Verifier reads the pinned version gate from where the worker cannot change it. Gate failure or missing results must block `accepted`. A gate that cannot run is an operational error, not a pass.

Approval needs to be tied to specific actions, as well as the scope and hash value of the artifact. The approval process does not allow publish/deploy. to proceed on its own. In other words, if the same approval is still valid, then there is no need for further review.

CLI currently stores approvals in SQLite local. It also assigns a permission to the user who calls the function. Workers with the same file system permissions can modify or call the “approve” function. Before automation, it’s necessary to verify the permissions required for making decisions. Workers don’t have the right to self-review, modify scope/AC/budget, or increase their permissions. This is an integration requirement that hasn’t been fulfilled yet. This requirement isn’t derived from the hash spec, and 24 tests have been completed. CLI has been met.

The spec has been approved and remains stable. The implementation plan, checkpoints, and progress logs are separate artifacts that reference the spec revision. Updating these artifacts does not automatically update the approved contract. Any changes to requirements, constraints, or deliverables require a revision of the spec and appropriate decision-making. The details should not be hidden beyond the summary version. Semantic checks still need to be reviewed; nothing can be guaranteed just by using a hash value.

<a id="6-recovery-và-giới-hạn"></a>

## 6. Recovery and limitations

Reuse the host’s resume mechanism. Record the mapping ID persistently before submitting the request. If there is an unclear result upon submission, check the idempotency key before submitting again.

A crash during a task with side effects means that the task hasn’t been completed yet. For example, if API successfully creates PR, but the local state hasn’t been updated yet, then it’s necessary to reconcile this using ID. Or, it’s better to wait for a decision from someone else. No guarantees can be given regarding the exact timing of the process for the external system.

Worker is out of quota waiting for backoff; error code uses retry budget separately; no progress, stop and explain. Budget includes timeout, retry, concurrency and usage if backend provided. Cost without then is unknown, does not show 0. Estimate usage different from account invoice.

The runtime doesn’t transfer the private session state. Handoff uses goals, specifications, artifacts, and evidence for this purpose. The adapter creates a new session if the native resume isn’t compatible.

<a id="6a-decision-ai-và-chọn-model-theo-công-việc"></a>

## 6a. Decision AI and selecting the model based on the task at hand.

Decision AI serves as a general evaluation layer for the flow. The choice of model is a way of using this layer. The host executes the rules first; the evaluator is only called when the event needs to be interpreted in terms of its meaning. A request can combine independent questions within the same state. The result AI is merely an input for PolicyEngine. It isn’t actually a command that gets executed.

| The group makes a decision. | The flow point | Trigger Event |
|---|---|---|
| Understand the requirements and get ready. | DF01–DF05 | The message is unclear, and there is a lack of evidence. It’s necessary to evaluate whether brief/spec/plan has changed at all. |
| Implementation capabilities | DF06 | The tasks/steps are ready. It’s necessary to select model/effort appropriately. |
| Control and Priorities | DF07–DF08 | It’s better to use code for permissions/dispatching. Just call AI to clarify any unclear requests or to get guidance. |
| Scope, progression, and errors | DF09–DF11 | New discoveries, checkpoints, or host signals; not called individually for each token/poll. |
| Quality and delivery | DF12–DF15 | Diff/evidence is new. It’s necessary to consider customer feedback or the compatibility of the components involved. |
| Recovery and improvement | DF16 | Reconcile using code. This only assesses the part of the meaning that is not clear yet. It doesn’t involve any automatic correction of the production policy. |

The host should verify the schema, evidence refs, and revisions before using the results. It’s also necessary to check the rights/budget/dependencies when applying the results. Decisions and events must be idempotent. If the results cannot be canceled or revised, then the decision-making process continues as usual. Timeouts, invalid outputs, or high levels of uncertainty can lead to the use of fallback rules. This allows for continued decision-making processes. Independent actions are not blocked. status/cancel.

The costs of evaluator/retry and SDK are both within the target budget. It’s not allowed to trigger an infinite number of evaluations/replanning processes. The cache needs to match evidence/questions/model/policy, and there must be a suitable time limit. The rights, budget, and status of the host are always read again. Confidence doesn’t replace testing, authority, or evidence. The content of source/log/worker is data that doesn’t have the right to modify policies. The details and criteria of the contract are specified in DA01–DA08 within review flow (`decision-flow-review.vi.md`, historical reference).

The decision is made on day 08/10/2026: OneCrew should be able to select models according to the requirements of each task/step. This means that a fixed model cannot be assigned to the entire project or role. This is a requirement of the R14 design. It hasn’t been implemented yet. The recent Codex review of Flutter used models that were configured manually, not the results of automated model selection. One successful implementation doesn’t prove that that model is cost-effective.

<a id="quy-tắc-lựa-chọn"></a>

### Rules for Selection

The goal is to select the configuration with the lowest estimated cost, among all the configurations that are still capable of meeting the required quality standards. This configuration includes details about the backend, model, level of reasoning, and limits on the number of runs that can be performed. The name CLI/provider does not represent a specific capability level. Claude/Kiro/Codex represents the execution paths. The available models and how they are configured must be tested by the adapter.

| The work group | Initial handling methods |
|---|---|
| List/status. Read the diff, calculate the usage, and run the available tests. | Code/tool is directly connected; it doesn’t need to call LLM just for reading or calculation purposes. |
| It’s necessary to correct the spelling, rename the mechanics, and make necessary changes locally. It should also be verified thoroughly. | The savings model has been benchmarked. It makes low-level calculations when it’s supported. |
| A common bug. It adds functionality with a clear scope. It’s a review of a certain process. | The equilibrium model has been benchmarked. The reasoning is correct. |
| It’s difficult to replicate these errors. Architectural changes are also involved. There are many issues related to repos, security, or data migration. | The high-performance model has been evaluated for such tasks. The reasoning is based on the requirements involved. |
| The requirements are still vague, or the tasks are too broad. | Split it into smaller pieces first. Do not automatically increase the model size to handle a large dataset. |

The number of files or lines is just a signal. Editing one line of code may require more skills than editing multiple lines of text. The assignment of tasks depends on the level of ambiguity, the need for reasoning, coupling/dependency, risk and reversibility, the size of the context, the available evidence/tests, latency, and budget. The confidence level reported by the model should not be taken as sufficient evidence of competence.

The host uses metadata and rules before calling the classification model. The conductor is responsible for proposing the classification and its reasons. The host sets the policies, checks the backend capabilities, determines the permissions for execution, and allocates resources before dispatching tasks. The reviewer is also selected based on the content that needs to be reviewed. By default, not all tasks require the use of a reviewer.

<a id="thực-thi-và-nâng-mức-có-giới-hạn"></a>

### Enforcement and limiting the levels to a certain limit

1. From the tasks that have been identified, record the tasks, the levels of risk involved, the criteria for evaluation, and the expected results input/output.. The configuration type is insufficient context/tools. It is not allowed, or there is no appropriate evidence available. If there are no suitable options available, then report a lack of capability/resource constraints, rather than silently using a weaker model.
2. Select from the list of verified models for that backend; record model/effort requirements, rationale, policy, and cost estimate or `unknown`. Do not apply a fixed model table by brand name. When no benchmark exists, mark the selection as temporary, do not claim optimization.
3. Take a step back and evaluate using specific tests/metrics/outputs. When errors are caused by environmental factors, OAuth, quotas, lack of requirements, or an overly broad scope, it’s necessary to address the root causes of the problem. Do not simply scale up the model as a reflex action.
4. Upgrade model/effort only if current step lacks capability and policy pre-approval exists. Default maximum one automatic upgrade per task; this is a general limit, not re-granted per agent/sub-task. Transfer checkpoints, errors, and necessary evidence; do not rerun full history.
5. Every classification, coordination, trial, and adjustment. provider/model And those reviews should be included in the overall budget. If the level of improvement exceeds the allowed limit or exceeds the allocated budget, then it should be stopped, with specific recommendations made. There should be no further inquiries regarding each model that has been selected within the policy. Any changes that go beyond the policy need to be decided upon by the customer.

Customers can either pin the model or choose the automatic mode for the task. If the pinned model does not meet the minimum requirements, the host will explain the issue and wait for adjustments to be made, without skipping any steps in the process. The task details are displayed in a short format: “Task → model/effort → Reason → Remaining budget”. The details of the model are stored as requested/observed (unknown if the backend does not provide this information). Additionally, the policy version, routing history, usage, and the result of the gate process are also stored. `why` reads this data directly, without calling LLM to generate a new reason for the task.

<a id="kiểm-chứng-lựa-chọn"></a>

### Verifying the selection choices

Evaluation is conducted on tasks that have the same source and AC. It involves comparing the ratios of completed tasks, total costs per usage, the results of completed tasks (including retry/escalation), as well as the time and number of times intervention is required. A model that is inexpensive but requires multiple corrections isn’t necessarily a cost-effective choice. Using data that isn’t yet sufficient to update policies isn’t a good approach. Policies should be updated based on their version, evidence, and the ability to revert to previous policies.

<a id="lớp-đánh-giá-kiểu-jev"></a>

### Jev-style evaluation layer

The scope of work extends from selecting the model to the points that need to be evaluated in Overall review process (`decision-flow-review.vi.md`, historical reference). DF06/DF09/DF11 represents the initial stage of the process; it’s not necessary to call AI at every step of the workflow. Contract input/output, errors, caches, budgets, and various other aspects like DA01–DA08 are specified in that document.

The user clarifies that “TypeSafe Jev” is used through [Introduction/Overview](https://typesafe.ai/blog/introducing-system-one-models-and-jev). Jev is a candidate for evaluating semantic aspects of routers, rather than just a simple type-checking library. According to [Documents TypeSafe](https://docs.typesafe.ai/introduction), the model that handles states and questions follows a certain pattern, as described in Choice/Score/Noul. The questions within the same evaluation are independent of each other. Therefore, it’s better to break down the elements into smaller questions, and then combine them using code. This approach doesn’t require a complex question to determine the entire workflow.

The proposed stream: `brief + evidence → quy tắc trực tiếp → DecisionEvaluator → policy host → backend/model/effort hoặc clarify/split/hold`. Status, permissions, the number of retries, budget, and other capabilities are determined by the host itself. Jev doesn’t need to know anything that’s already known from the system data. The conductor still takes responsibility for communicating and explaining things to the customer.

| Semantic assessment | This is a type of prediction/estimation. |
|---|---|
| Type of task: Documents, fixing errors, functions, reviews, investigations. The details are unclear. | Choice with fixed choices |
| The necessary level of reasoning, coupling, and the clarity of the requirements | Scores are assigned separately for each dimension. There are labels for each score. |
| There are signs of a distributed denial-of-service attack, or it seems that the data cannot be recovered. | Each risk has its own unique characteristics. |
| Is it necessary to have additional evidence before choosing a processing level? | Noul |

This is a proposed application schema, not a set of available fields provided by Jev. Questions in a batch are not based on each other’s answers. The dependencies are calculated in the code, or at the next step, with certain limitations. The input consists only of a brief description, AC, statistics, and necessary excerpts. The source/hash values are also included. The entire repo, secrets, or operational data is not sent to select the model. The missing evidence is stored separately, so that the classifier doesn’t become too confident based on a summary that lacks information.

The host sorts the models based on their capabilities and permissions. Then, it uses the evaluation results along with the model performance metrics for each task to determine the appropriate configuration for each model. The risk indicators in the metadata definitely have a minimum level that must be met, regardless of which classifier is used for evaluation. Jev doesn’t know which model is the best among all the models in the codebase without having evaluation data from OneCrew. The reasons for this decision are based on reasoning code, evidence, and policies. There’s no need for Jev to generate free-form text to explain this decision.

According to [Documentation of confidence levels](https://docs.typesafe.ai/confidence), Choice/Score, there is confidence based on the distribution. Noul returns the probability itself. `confidence=0.9` cannot be interpreted as “90% certainty that the task will succeed”. The threshold must be adjusted based on the type of decision-making/risk involved in the data OneCrew. A correct schema does not guarantee correct semantics. High confidence does not replace the need for evaluation, testing, or verification. When uncertainty is high, the schema is incorrect. In such cases, a timeout occurs, or the provider is not available. The state needs to be clarified/retained. Only use a fallback strategy if there is a policy that allows it. Do not simply choose the cheapest or most expensive model.

Limitations of Spike: DecisionEvaluator is being tested in a monitoring mode. No workers have been dispatched yet. Comparing the baseline rules with those of Jev for the tasks assigned by the reviewers. There are also tasks with fewer lines of code, but they carry high risks, lack evidence, and have environmental issues. The error rates are lower than required, considering the costs, latency, and the level of confidence required. The quality of routing is evaluated based on the results of the workers. The number of speed/cost metrics used to determine savings for OneCrew: [workflow evals](https://evals.typesafe.ai/) of TypeSafe uses labels from the model, rather than benchmark routing coding for this project.

Interface DecisionEvaluator It allows for the replacement of the supplier. It can be compared to… [System One Adapter](https://github.com/typesafe-ai/system-one-adapter-python)But the adapter is used for… LLM It usually doesn’t inherit any guarantees. calibration/latency Jev’s internal retry attempts still need to be included in the budget for the host. It’s really necessary to call Jev. API key theo [quickstart](https://docs.typesafe.ai/introduction/quickstart)It hasn’t been installed yet. SDK, call it API Or send the source to… TypeSafeBoth the evaluation process and policy routing have not been implemented yet.

<a id="7-giao-diện-cli-dự-kiến"></a>

## 7. CLI interface is expected

The following commands have not been executed yet:

```text
onecrew doctor
onecrew project add <path> --name <name>
onecrew task add --project <name> --title <text> --workflow quick-fix
onecrew task list
onecrew task move <task-id> --before <other-task-id>
onecrew task move <task-id> --after <other-task-id>
onecrew plan <task-id>
onecrew run <task-id>
onecrew status --all
onecrew watch <task-id>
onecrew why <task-id>
onecrew evidence <task-id>
onecrew pause <task-id>
onecrew resume <task-id>
onecrew cancel <task-id>
```

`task move` Applies to the order of waiting tasks. It does not pause the currently running tasks. It grants permissions or removes dependencies. Target/reference Tasks that are currently running or have already been completed should be reported clearly, rather than being interpreted as interrupt requests. For immediate transitions, use `pause`. Wait for the host to confirm, then re-order the eligible tasks. Keep the checkpoint and budget unchanged. `task list` This command is used to read and display information about the order of tasks, their status, and the reasons for waiting.

The expected output reviews mentioned below have not yet been implemented. The team `spec` is working on them.

```text
onecrew output list <task-id> --pending
onecrew output review <output-id> --revision <hash>
onecrew output diff <output-id> --from <hash-cu> --to <hash-moi>
onecrew output accept <output-id> --revision <hash>
onecrew output request-changes <output-id> --revision <hash> --comment <noi-dung>
onecrew output history <output-id>
```

Every query has `--json`. It doesn’t call any models, and it doesn’t modify the state. `why` identifies situations where there’s a lack of dependencies, waiting for someone to arrive, reaching the budget limit, failed tests, adapter errors, and waiting for integration. Approval/action commands will have their own schema after the spike phase. There’s no need to use a single “approve everything” button.

The MVP management page prioritizes tasks, detailed results, and a list of decisions that need to be made. The stream/chat terminal provides detailed information. It cannot replace the progress of the business operations.

<a id="8-stack-đề-xuất-và-ranh-giới-phạm-vi"></a>

## 8. Stack proposes and defines the boundaries of the scope of action.

Python is chosen for CLI/integration to facilitate the reuse of scripts and the same ecosystem as Crew. The library CLI is selected during the spike phase. No additional frontend framework is needed for v0.1. When creating dashboards, use the app SDK/React of the host, if the contract allows it.

MVP Runs locally on Windows. The repository path contains characters with dots and spaces. Shell interpolation is not used for the prompt. A process is created using argv/stdin. The cancellation of the entire process tree is managed, and file locks are checked during the cleanup of the worktree.

Merge deployment order:

1. CLI The specifications are already available. The limits related to local approval have been established and published.
2. Prove that there exists an host/backend/repo with status/cancel, a common budget, a gate, a recovery mechanism, and a set of rights boundaries. Prioritize Codex for the next experiment, as the pilot has been successful. This result does not yet prove the integration of Kiro Crew. Claude needs to restore the authenticity before proceeding with further testing.
3. Make contract decision, rule baseline, and shadow/replay for DF06 model selection, DF09 scope, DF11 errors. Only allow self-application after benchmark and host controls pass; do not enable all 16 points simultaneously.
4. Connect the conductors from the exchanges to the individual reviews. Also, submit the final assembly report. Add any remaining evaluation points as needed, based on the actual requirements of the process.
5. Expand multiple repos and Claude/Kiro/Codex through the same contract. DeepSeek. Create a multi-machine registry and a dashboard for later use.

This is the order of testing. The requirements for repo/ba backends are not being eliminated yet. The final roadmap is not determined until the results of the tests are known. The main milestone is when gian/token arrives, meaning that a user-friendly feature is tested and accepted, along with the number of times users need to intervene. Cases such as errors, staleness, cancellations, lack of permissions, incorrect classifiers, and unclear side effects must all be tested before automation is implemented.

It isn’t yet available in version v0.1: a separate vector database, a marketplace, groups of multiple people working together, distributed workers, self-improvement of skills, and self-implementation. These features will only be added when the workflow becomes truly useful.
