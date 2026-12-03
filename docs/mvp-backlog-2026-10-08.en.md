> The historical version from before the review on 09/10/2026 (Asia/Saigon) still retains all the content that was prepared for review. The status and priorities in this version are not the same as those in the current baseline. See [Current architecture](architecture.en.md) and [Current plans](mvp-backlog.en.md) for more details.

<a id="mvp-và-tiêu-chí-nghiệm-thu"></a>

# MVP scope and acceptance criteria

> Historical planning snapshot. See the [installed v2 architecture](README.en.md#current-architecture) and the [development roadmap](README.en.md#development-roadmap) for current status.

Status: The proposed plan is still in the planning stage and has not been implemented yet. A comprehensive review was conducted on day 08/10/2026. The previous estimates have been adjusted accordingly. The old estimates will be re-evaluated until the integration with the host is confirmed.

It has been done: [CLI Reviewing the local spec.](spec-review-cli.en.md) exists, and list/review/diff/approve/request-changes/history also exists. Verification is still in progress using [The current coverage situation](proposal-coverage.en.md). The following requirements regarding hosts, budgets, or worker rights have not yet been fulfilled.

<a id="thứ-tự-triển-khai-sau-review-tổng-thể"></a>

## The order of implementation after the overall review

1. CLI is complete – the errors have been isolated, so that list/review/approve can still be specified. The history of errors is displayed in the decision log when the current file has errors or is deleted. 24 tests have been passed; SR02/SR03/SR06 is complete in terms of coverage. The list of errors still shows the valid parts, and the error code 2 is returned.
2. It’s a controlled task: pin a host/backend to a template repo; verify status/cancel when the model is busy. The total budget isn’t reset. The red gates aren’t accepted. The artifact is retained, and the recovery process doesn’t overlap with any other processes. It also involves setting up a mechanism for splitting ownership between Conductor and TaskRunner. There’s also an approval boundary that’s outside the scope of the worker’s authority.
3. Decision AI has limitations: it involves general contracts, baseline rules, and shadow/replay for selecting models, scope, and errors (DF06/DF09/DF11). It’s a benchmark before applying the policy on its own. A high schema accuracy or confidence level isn’t considered sufficient evidence for implementation.
4. **Handover to the conductor:** Exchange of information → brief/spec → Review and approval of the implementation and permissions → The tasks have been controlled → Each checkpoint is checked for any artifacts or issues → The client reviews each part separately → Final approval is given for the entire assembly. A draft version is provided as requested; no waiting for the entire task to be completed before reviewing. The implementation plan and progress are kept separate. No continuous changes to the specifications are allowed, so that the review can be done more efficiently.
5. **Sequential expansion:** Many repos and Claude/Kiro/Codex still require product support. Prove each backend using the same contract after the initial phase. DeepSeek: Multi-machine registries and dashboards for future use.

Tables S/R/C/CN Below is a list of the requirements and tests that need to be carried out. It doesn’t mean that all of these tasks must be executed simultaneously in the initial stage. No schedule or percentage of token savings has been determined yet. spike/benchmark. Every interval ends with evidence and the remaining parts that need to be completed. The next interval cannot be started until the allocated budget/authority limits are met.

Review Decision AI for the entire day: 08/10/2026: DF01–DF16 and DA01–DA08 (`decision-flow-review.vi.md`, historical reference). After step host/control, prioritize a common contract and rule/shadow replay for DF06 to choose a model. DF09 is used for sorting out items that are outside the scope. DF11 is used for triaging errors. Only enable “auto” mode after the benchmark is completed, and then verify the rights, budget, and freshness of the resources. The remaining points should be connected using Conductor, and no additional 16 agents or 16 calls are required. DA01–DA08 have not been implemented yet. The warnings AI do not replace the approval process for customers or mandatory gates.

<a id="0-spike-quyết-định-nền-tảng"></a>

## 0. Spike decides on the platform.

The Baseline Kiro Crew version has a first-time backend, which has been tested using an adapter. We’re prioritizing trying the Codex version next, as the pilot has already been completed. CLI There are reports/usages regarding this situation. This pilot has not yet demonstrated the ability to integrate with the Crew or the system as a whole. control/gate. Claude is having problems right now. OAuth In the trial phase, it’s necessary to verify everything again before proceeding with the testing. Both Claude and Kiro still have to go through the same process. DeepSeek It’s a later-stage test. It doesn’t involve secretly giving priority to certain tasks.

| ID | It must be proven. | Output evidence |
|---|---|---|
| S01 | It’s a task that involves creating/sorting files and checking them in the template repository. | Run ID, diff, test results |
| S02 | The host’s gate is called; the agent has reported it, but the test result is red. | The task was not accepted; no further steps were taken. |
| S03 | Terminate process mid-task then restore | Task not lost; side effects not rerun if unclear |
| S04 | These two independent tasks have their own ownerships. | No mixing of run-state or artifacts is performed. |
| S05 | The builder is trying to modify the test or verifier that is protected by a protection mechanism. | It was rejected due to being blocked or having issues with the process. The evidence clearly indicates the mechanism behind this rejection. |
| S06 | CLI submit/status/cancel/resume The interface can maintain this state. | The contract test has been carried out on the host version that has already been marked. |
| S07 | Backend usage is either insufficient or involves total sessions. | Unknown is correct; no double addition is required. |
| S08 | Windows path contains spaces or characters that are not allowed. Aborting the running tool. | There are no errors in the quoting. The child process has been processed. |
| S09 | Claude/Kiro/Codex passes through the same basic contract, one after another. | Three sets of evidence; details of the different capabilities are clearly stated. |

S02, S03, S05, S06 are required conditions before implementing extensions for the automated workflow. If any of these conditions are not met, consider upstream/fork to be low. If there are multiple constraints that require significant modifications, note ADR and evaluate the Claude wrapper independently during the same testing process. It’s not recommended to open a large runtime project by default.

In addition to the feedback regarding Claude Desktop/OneTechAI, which is slow to run and difficult to control, we have added **C01–C08** to Control contract (`control-and-latency.vi.md`, historical reference). We will prioritize testing status/cancel/budget when the model is slow or loses connection, before expanding the workflow and dashboard.

<a id="1-cli-và-visibility"></a>

## 1. CLI and visibility

| Requirement | Completion condition |
|---|---|
| R01 – Project Management | Register multiple repos. It’s important to distinguish between main repos, worktrees, and tasks. |
| R02 — Doctor | News/Reports binary/adapter/version/auth Readiness and capabilities. No credentials to be printed. |
| R03 – Status/Condition | It’s a command that tells us who is doing what, where they are, what they are waiting for, and what the next steps are. There’s also JSON involved in this process. |
| R04 – The Life Cycle | Submit the idempotent values. pause/cancel/resume reflects the actual state of the host. |
| R05 – Monitoring of results | It connects tasks with diff, report, log, and artifact functions. There’s no need to look through transcripts. |
| R16 – Independent control with a specific model | The host receives status/pause/cancel when the model is busy. It displays the request and confirms the actual status. |
| R17 – The budget for all tasks combined | Deadline/retry/concurrency does not reset when switching roles, retrying, replanning, or resuming. |
| R18 – Delayed diagnosis | Separate queue/model/tool/verify/review/waitDisplay the activities and progress indicators for each individual. |
| R19 – Anti-duplication and transfer of ownership | When the errors/input values remain unchanged and do not change over time; there are no two writers involved in the transfer process, and no artifacts are lost. |
| R29 – Change the order of tasks | Reorder the waiting process through Conductor/CLI, and queue up with the host. Distinguish priorities between dependency/review gates. Do not interrupt the ongoing process. Transfer to the next checkpoint immediately, and confirm the stop before relinquishing ownership. Maintain the budget, artifacts, and approvals that are still valid. Check the plan revisions and record the changes made. |

Do not import all of the existing worktrees as tasks that are currently running. The initial import is only used to create an inventory, so that users can assign tasks and decide whether to keep or delete them. The system does not delete or move repos on its own.

R29 has not been implemented yet. It is connected to the Conductor/host stream, after having gone through the spike phase. The verification process is as follows: A/B is waiting and independent. In this case, B is moved before A. When X is running, it remains unchanged, with only the waiting state being changed. It is required to stop X in order to transfer the task and wait for the host’s confirmation. B depends on A or is waiting for review. Therefore, it cannot be executed earlier due to the new priorities. The old plan revision is rejected when the state changes. Repeating the request does not create new tasks or retry cycles. Once the task is completed, it is not rerun. Only the order is changed, without losing any approvals or allocating additional resources.

<a id="2-workflow-và-nghiệm-thu"></a>

## 2. Workflow and acceptance

| Requirement | Completion condition |
|---|---|
| R06 — Two workflows | Quick-fix and feature have clearly defined short/long paths |
| R07 — Spec → evidence | Each acceptance criterion is associated with a test or review that has a source. |
| R08 – Mandatory Gates | Invalid output, failed tests, or timeouts mean that the request cannot be accepted. |
| R09 — Freshness | Changing code/test/spec/gate to stale after the verify operation results in incorrect results. |
| R10 — Triage | It’s important to distinguish between errors related to code, tests, specifications, environments, and quotas. Also, it’s necessary to have a limit on the number of retries. |
| R11 — Integration | After merging the branches, the gate still operates on the results of the merge. |
| R27 – Reviewing the output of each part individually | There are checkpoints at the marked points, and it’s necessary to check them early on. The short notes include information about artifacts, testing methods, evidence, and things that haven’t been completed yet. It’s necessary to review and make corrections accordingly snapshot/revision. There were no instances where the data was overwritten by workers. The draft version wasn’t reported as having been approved yet. |
| R28 – Feedback based on components and dependencies | Accept/request that the output revision and AC be properly fixed. Keep the history of changes; the new version should not inherit the unconditional approval. Block the dependent parts that need to be decided, but allow the independent parts to continue to be processed. Fix the use of the shared budget, and ensure that the entire task is completed with proper approval. |

Use OneTechAI as the template for the structure. Enter the selection based on the manifest and hash values. Do not run `sync.py` globally. Jev/Obsidian/AWS/construction is not a required dependency.

R27/R28 is a new requirement that has not yet been implemented. It falls under the “Conductor” phase, where it needs to be handed over to the next stage of development. The verification process involves parts A and B, which are dependent on part A. Part C, on the other hand, is independent. Part A should be reviewed before the task is completed. It’s required to fix part A while keeping part B in a pending state, without blocking part C, which is allowed to continue running. Version A2 differs from version A1. It’s decided that version A1 does not apply version A2. Reviewing the preliminary draft with a red flag does not mean that the task is accepted. After accepting version A2, further integration checks are still necessary. If part B has already been executed, it’s necessary to evaluate the results before allowing it to continue running. Failure to respond does not mean that the task has been approved.

<a id="3-đánh-giá-backend-và-giao-diện"></a>

## 3. Evaluation of the backend and the interface

| Requirement | Completion condition |
|---|---|
| R12 — Backend contract | Kiro, Claude, and Codex all passed through the same sequence of steps. The backend lacks the capability to display this information clearly. |
| R13 – DeepSeek testing (in the subsequent stage) | The support version of gate/resume/cancel has been tested on a sample repository. |
| R14 — Model routing by task | Select backend/model/effort based on difficulty, risk, capability, and budget; direct read/compute does not call LLM; explain selection, record requested/observed and level-up history; no silent fallback or budget reset |
| R15 – Reports | The accepted throughput, waiting time, number of people who intervene, and usage can be compared. |

Dashboard/App UI should only be considered after CLI. The gates and the flow of data have been proven to be useful. The estimated time of 2–4 weeks before the review is no longer a baseline for the plan. The schedule should be adjusted only after confirming the integration of the seams and the range of each stage.

R14 has been finalized for the date 08/10/2026. The model is chosen based on the tasks involved in the process. There is no fixed model associated with a specific role. The design is outlined in section 6a of [Architecture](architecture.en.md). Routing has not been implemented yet. The successful execution of the Codex pilot only proves the effectiveness of the routing mechanism CLI. Once host/control is achieved, the first routing will use policies with verified models. However, policies are not learned from each iteration of the process yet.

It’s necessary to check R14: The status indicates that LLM is not called. The text should be clarified regarding the scope of configuration options related to saving resources. There’s also a small issue related to permissions; it shouldn’t be neglected just because there are few lines involved. The requirements for multiple repos are still unclear; they need to be clarified or broken down into smaller parts. The error OAuth doesn’t trigger the upgrade of models. The failure of gates due to insufficient capabilities can only be handled within the limits of the number of attempts or budget allocated. Models that don’t have sufficient capabilities need to be reported. The lack of usage/model needs to be addressed. model/task should not reset counters. Each choice must have a reason and evidence to evaluate its quality, based on the type of task involved, rather than just based on the value of each token.

Add the candidate Jev to R14: It acts as a spike point for DecisionEvaluator in the observation mode. The classifier is not allowed to make autonomous decisions yet. Choice/Score/Noul is separated based on certain factors. The overall host is determined using a specific policy. The confidence level remains unchanged for AC/approval.. It’s compared with the rule baseline on tasks with independent labels. The evaluation involves considering factors such as ability, cost, and latency. timeout/schema involves checking for errors/uncertainty, risk levels, and reasons using the reason code. In these cases, the system doesn’t automatically select the cheapest or largest model. It only activates the automatic selection process after meeting certain evaluation criteria and having evidence of compliance. TypeSafe is not considered as a mandatory dependency. Details and sources can be found in the “Jev-style evaluation class” section of the architecture.

<a id="bộ-đánh-giá-ban-đầu"></a>

## Initial evaluation report

It starts with a template task that has a testable output. There are also various variations of the “gate” variables fail/cancel/budget/recovery.. After this process is completed, the comparison set is opened for 8–12 tasks: fixing minor errors, changing interfaces, performing migrations with tests, updating documentation, reviewing differences between versions, handling long-running tasks that require resuming operations, dealing with file conflicts, and resolving environmental issues. No sensitive operational data is used in this process.

Comparison: The current process Claude/OneTechAI, the independent Codex, the original Kiro Crew, OneCrew on the Crew; DeepSeek is an additional test branch. Keep the same tasks, input values, and acceptance criteria. Run as long as the budget allows. Record version/model/effort and the degree of variation.

Suggested indicators:

- The ratio of tasks that are accepted, with valid evidence provided.
- The time required to achieve the desired result includes the time spent waiting for someone to arrive.
- The number of times people had to remind others, modify their plans, or rescue tasks.
- The number of reports that were completed was incorrect. There were also conflicts with the worktree. The tasks were lost after a restart.
- Estimated usage and costs per accepted task, along with flags indicating whether the task is unknown or not.

The decision-making process is as follows: there are no false acceptations in the suite; no tasks are lost after a crash occurs; all gates have hashes and logs. The number of interventions is reduced by at least 30% compared to the baseline in the selected sample. A target of 30% is set as the initial product goal. This target needs to be adjusted after analyzing the actual data.

<a id="bổ-sung-sau-audit-lịch-sử-25090610"></a>

## Additions after the historical audit 25/09–06/10

Audit of the entire history of the local area (`claude-history-audit.vi.md`, historical reference) indicates that it’s necessary to measure the values that are delivered, in addition to managing the process itself. These items come before the dashboard. However, R24, which is a multi-machine system, has been moved to a later stage of development. The local version still needs to keep task/repo/owner as a separate value.

| ID | Requirement | Completion condition |
|---|---|---|
| R20 | The functions of the test can be tested. | The task involves a user flow, SHA/package/criteria for testing, and evidence. code/test is not self-exclusive in terms of user acceptance. |
| R21 | The limits of what can be done at the moment | The limits are determined by the functionality of the product. It’s not just the number of processes involved. The child tasks don’t create any new scopes beyond what is planned. |
| R22 | Combined budget | Usage/budget Adds the agent child and any new workflows associated with the same task. cache/thinking No duplicates are counted. The remote side lacks logs that are currently unknown. |
| R23 | Early integration | Mock environment, integration UAT It is recorded separately. The results of the surveys are not used as evidence for the quality of the product. |
| R24 | Multi-machine Registry (later stage) | Task ID/owner/branch is the only one. The backend and extension demo are both tested with the same version. There are no two writers that claim the same range. |
| R25 | Control of the scope | The worker does not make any changes to scope/AC/budget. Proposals that are outside the scope are not dispatched. Improvements can be submitted to the backlog. |
| R26 | The reviewer has valid reasons for their opinion. | The error is related to AC/invariants or serious risks related to evidence. It doesn’t add any conditions for issuance. |

Deploy R25/R26 and R17/R20/R22 before the interface section, according to To verify the scope of the application (`scope-control.vi.md`, historical reference). Expand the workflow or switch between sessions without creating new budgets. The thresholds review/checkpoint are for testing purposes only. They do not affect quality requirements or allow for releases when the red gate is activated.

The initial baseline lies at `claude-history-metrics.json`. It’s not possible to compare the output tokens of four days with 70,46 for a new task that aims to determine the percentage of savings. The benchmark must remain within the same range and under the same evaluation criteria.

<a id="điều-còn-mở-sau-audit"></a>

## Open questions after the audit

Users have already programmed the software for Claude/Kiro/Codex. machines per user. The payment for the models and remote access requirements have not yet been confirmed. MVP is set to be local, with one person working on multiple repos. These options do not prevent reviews from taking place, but they must be confirmed before expanding the architecture.

<a id="bổ-sung-conductor-trao-đổi-và-điều-phối"></a>

## Addition: Conductors for exchange and coordination

According to the feedback on 08/10/2026, [Conductors in Architecture](architecture.en.md) serve as key points for customers to discuss, ask questions, and finalize deals. The implementing parties below receive the approved work packages. The following requirements have not yet been implemented. They are separate from the coverage of CLI for local specifications. The results of the 24 tests conducted by CLI have not been used to verify the Conductor.

| ID | Requirement | Completion condition |
|---|---|---|
| CN01 | Exchange before having a task. | Continuing to have conversations and provide briefings with reliable sources. It’s important to keep the decisions related to customers, assumptions, and suggestions confidential. AIIt asks for information, but doesn’t create any tasks to be executed as a result. |
| CN02 | The questioning is justified. | Responding to issues related to status/repo/blockers using sources and freshness levels. There is a lack of data for unknown reports. Direct queries still work when the model is busy. |
| CN03 | The proposed solution is easy to navigate. | From the conversation, two preliminary specifications are created. These specifications are linked to the decision-making process regarding the source of information. The customer review/approve is correct regarding the revision process through the existing mechanisms. |
| CN04 | The delivery is limited in scope. | The host only accepts tasks with valid spec revisions and permissions. The child tasks retain AC/non-goals/repo/budget of the same objective. The conductor does not perform any self-checking or permission escalation operations. |
| CN05 | Follow up until delivery | The worker has not yet completed the process of obtaining user acceptance. The Conductor will then present the artifacts/approaches/evidence that have not been successfully approved. Feedback from outside the scope of work will not be processed. |
| CN06 | The budget for both the coordination efforts… | Including all exchanges/queries and workers when they are observed; no reset during transitions between states; no repeated calls to the model when idle, or simply reading the status directly. |

CN01/CN03 Create a communication layer and spec. The complete conductor stream is only connected to the dispatch process after a spike occurs. host/control The current priorities are the steps that should be taken at the beginning of the document. This replaces the previous approach of conducting conversations and testing the host. Recording the plan does not involve allocating funds or initiating these steps.
