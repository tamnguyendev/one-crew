<a id="lịch-sử-readme-gốc-đến-250dev28"></a>

# Historical README through OneCrew 2.5.0.dev28

This is README at the repository root, up to version 2.5.0.dev28 (commit 86ef4c3). It’s kept for reference purposes. The current way of installing and using it is described in [README.md](../README.md).

---
<a id="onecrew"></a>

# Historical README through OneCrew 2.5.0.dev28

v2.1.0: The employment contract for AI – see [docs/CHANGELOG.md](CHANGELOG.en.md) for details. What’s included in the contract? The known limitations… How it’s implemented.

OneCrew It aims to have a local core that can handle common conversations and solutions that are approved. This process involves Codex / Claude / Kiro, along with various tools that have appropriate adapters. The tools for communication and workers are selected independently.

**Current architecture: [revision 9](architecture.en.md).** The conversation CLI/MCP has been implemented. The correct hash-based solution has been verified before writing the code. The consultation provider runs in the background. Change requests and reviews are processed in parallel DAG. We’ve also tried using Claude for real-time reviews. Two CLI Claude/Codex processes are involved in the read-write process CONV. We’ve checked [Instructions for use and limitations](revision9-implementation.en.md), [evidence](revision9-live-evidence.json), and [coverage](proposal-coverage.en.md). JEV remains in a shadow state. There’s no Desktop push callback, nor any live evidence from Kiro MCP.

**New thread `job` – runs autonomously:** targets, project root, permissions/budget. OneCrew Self-discovery, calling workers, using tools, modifying candidates, testing, and submitting results to Git. The entry does not involve selecting files or preparing anything. evidence/profile. All three types of tasks have code examples available in the testing repository. The new thread’s sandbox testing currently supports Python unittest. See [Directions and Limitations](owned-execution.en.md). Version 6 adds [skill/routing](skills-routing.en.md) to [Combine KiroCrew + CAO](architecture-kiro-cao.en.md), SPEC-007, and [Assign tasks/items to the inbox](background-handoff.en.md). The old threads `work`/specs remain compatible.

Revision 5 now has a Android runtime recipe. It also includes limits on iterations/repairs, verification based on snapshots, local event delivery, and standard input/output capabilities. MCP Entries and outcome/lesson It has a source. See [Scope of implementation](revision5-implementation.en.md) And… [coverage](proposal-coverage.en.md)Keep a core and a Windows runner running. CAO The options are not sufficient to allow for testing to be carried out on this machine. [Bridge according to the lifecycle of tasks](notification-watch.en.md) Use the host schedule to specify which tasks should be executed. Pause the execution of these tasks automatically. ACK When idle/waiting for users; the local feed is handled using code. There is no direct callback to the chat interface yet. The entire roadmap has not been completed, nor have the actual tasks been finalized.

`job submit --start --terminal` Assign tasks to agents and open the agent’s viewer. `android build --terminal` Also runs in the background by default. There’s also `android status/cancel` – a common build slot located in the state-root. The entry is sent to the chat after dispatch. `request defer` Keeps questions pending. `notifications pull/ack` Receives notifications without approval. The chat connection is configured using a separate host; it’s not a real-time callback for all tools.

The overall workflow has been completed with Codex, Kiro, and Claude. The process includes spec-to-plan, maintaining dirty bytes, using a maximum of two workers, having an inbox organized by branches, having a background controller, reviewing and fixing each part of the process, changing requirements, and having limited time limits for updates. Functional tests were conducted in Docker. The target was set to local, and compatibility with multiple repos was tested. There’s a general budget available, and the entire team has been approved. The entry connectors have authentication capabilities. Multi-repo coordination is automated, and routing is also automated. The eight-hour soak test is still not completed. These are the capabilities that are available in Revision 2. The current state is in Revision 3.

<a id="bản-test-workflow-chung-220dev18--beta-windows-để-test-trên-sổ-riêng-codex-đã-review-phần-entrypointbộ-kiểm-chưa-nghiệm-thu-nhánh-codexwf-development"></a>

## The general test workflow is as follows: (2.2.0.dev18 – beta version of Windows for testing on private servers. The Codex has reviewed the entrypoint/checkpoints, but it has not yet been approved. Branch `codex/wf-development`)

This is the **development** (beta Windows) version. The Codex has reviewed the entrypoint/set of dev18, but not the entire system yet. It hasn’t been fully reviewed, approved, or handed over yet. Status and data: [docs/wf/BAO-CAO-R14B-2026-10-28.vi.md](wf/BAO-CAO-R14B-2026-10-28.en.md) (package `D:\OneCrewRuns\wf-handover-34eb7c4-hs2`, code `34eb7c4`, 2.2.0.dev18; corrections P1/P2: [BAO-CAO-R14](wf/BAO-CAO-R14-2026-10-28.en.md), initial package `wf-handover-34eb7c4`. Data is compatible with R13. There are 5 levels per set: [docs/wf/r13b-compat.md](wf/r13b-compat.en.md) §0. Previous version: [BAO-CAO-R13C](wf/BAO-CAO-R13C-2026-10-28.en.md) to `b522c24`. There are corrections 28/10. [BAO-CAO-R13](wf/BAO-CAO-R13-2026-10-27.en.md) to `b71cea4`. There are corrections 28/10. [BAO-CAO-R12](wf/BAO-CAO-R12-2026-10-27.en.md) to `f71ba51`. [BAO-CAO-SANG-2026-10-27](wf/BAO-CAO-SANG-2026-10-27.en.md) to `572fd18`. There are 92 tasks: [docs/wf/audit/AUDIT-92.md](wf/audit/AUDIT-92.en.md). Release notes: [docs/wf/release-notes/](wf/release-notes/README.en.md).

Create a wheel from a clean checkout, and test it in a new environment (PowerShell 5.1). Stick the whole block together; don’t touch the actual ledger.

```powershell
$py  = "C:\Users\NUC\AppData\Local\Programs\Python\Python313\python.exe"
$out = Join-Path $env:TEMP "onecrew-wheel"
$venv = Join-Path $env:TEMP "onecrew venv"
& $py -m pip wheel . --no-deps -w $out
& $py -m venv $venv
& "$venv\Scripts\python.exe" -m pip install (Get-ChildItem "$out\onecrew-*.whl").FullName
& "$venv\Scripts\onecrew.exe" --help
```

Console script `onecrew` From wheel dev18 onwards, it continues to run. `onecrew/console.py` (ep) stdout/stderr sang UTF-8Therefore, there’s no need for anything else. `PYTHONUTF8=1`The devices from dev8… dev17 still need to be delivered. `$env:PYTHONUTF8 = "1"` In Vietnamese: From dev10, they have… `onecrew/console.py` But the person who built the gate recorded the entry point. `onecrew.v2.cli:main`Therefore, the executable ignores the wrapper layer. 28/10,R14]: The old statement here says that the “wheel” constructed from this branch doesn’t need to be modified. This is incorrect for dev10… dev17. See below. [docs/wf/BAO-CAO-R14-2026-10-28.vi.md](wf/BAO-CAO-R14-2026-10-28.en.md).

The “provider matrix” is indeed valid for W45 – it operates only once on wheel `6366137` (25/10). The Claude reviewer/counsellor is valid, as is the Kiro reviewer/counsellor. Codex 0/2 is valid because CLI does not exist → 4/6 (subset). It only proves that the cells can be operated, not the quality of the reviews. There are no matrices or comparisons for the current wheel yet. (Dev8 `4b1b7b1`… Dev18 `34eb7c4`). The bundle RP is rejected in these versions due to T54.5 “comparison missing” status. All tests use CLI as a dummy value.

<a id="tài-liệu-hiện-hành"></a>

## Current Documentation

Revision 6 adds [Skills from history and model preference/JEV](skills-routing.en.md). `skills list/review/approve/reject` manages candidates from the iteration process. Individual tasks do not create shared skills on their own. The status of each part is indicated in the coverage section.

| Documents | Content |
|---|---|
| [SPEC-007 – Ownership of the work](../specs/SPEC-007-owned-execution.md) | Goal intake, tools, candidate/test, Git delivery, and independent runner chat. |
| [Operation of `job`](owned-execution.en.md) | CLI is new. It represents boundaries of responsibility, evidence, and verified limitations. |
| [SPEC-006 – Quick review](../specs/SPEC-006-portable-orchestration.md) | A short version for users and 12 detailed requirements |
| [Architecture Revision 9](architecture.en.md) | Conversation → Solution → Execution, Responsibilities and Current Status |
| [Navigating the discussion](discussion-routing.en.md) | DR01–DR06: current-entry, provider pin, consultation, JEV shadow/auto And the lifecycle. |
| [Conversation chung](shared-conversation.en.md) | CS01–CS06: Data. MCP/CLI: Suggestions. Adapters. Synchronization and acknowledgments. |
| [Approval Solution](solution-approval.en.md) | SG01–SG05: Reviews before implementation, changes requested, and parallel quality assessment. |
| [Architecture revision 5 — KiroCrew + CAO](architecture-kiro-cao.en.md) | The entire stream of tasks, the boundary CAO, event delivery, recovery, and gate P0/P1/P2 |
| [Release 5](revision5-implementation.en.md) | The recipe is licensed, anti-duplication, evidence-based, local delivery, outcomes-oriented, and has certain limitations. |
| [MCP entry](entry-mcp.en.md) | The stdio local port is shared and read-only by default. It is controlled by the operator who turns it on. |
| [Implementation Plan](mvp-backlog.en.md) | Priority: Revision 9. Keep the backlog and the final review tasks that are not yet completed. |
| [Coverage](proposal-coverage.en.md) | Distinguishing between codes that already exist and those that are still missing |
| [P1a – Tasks and inboxes that remain active over time](durable-ledger.en.md) | Submit/queue/connect, questions/revisions/answers via CLI; worker not dispatched yet. |
| [P1b – Admission and Supervisor](control-runtime.en.md) | Schema migration, reservation/counters, action receipts, native Windows process containment |
| [General Workflow](general-workflow.en.md) | CLI runs the Codex from spec/profile. It reviews each section individually, reorders the elements, and provides live evidence. |
| [Gate container](container-gates.en.md) | The functional tests on the snapshot/Git candidate were successful. Both of the live functions were functioning properly. There were also signs of errors, which were corrected. |
| [Log in to your subscription account](subscription-auth.en.md) | Check the auth status before dispatch. Filter out the API key from the worker environment. Do not change the user settings. |
| [Tools qua core](worker-tools.en.md) | The worker requests to read/match the source code and perform the necessary checks. The serial and native tools are still disabled. |
| [Context between the chat tools](entry-context.en.md) | Entry connect/note:: Progress, questions, and decisions through CLI. It’s not self-contained dispatch/approve. |
| [Workers and Handoffs](providers.en.md) | Three workers have evidence. The doctor and the switch are at the checkpoint. |
| [The controller runs in the background.](background-runner.en.md) | Start/reconnect. Waiting for a response. Won’t call the model. Keeping the deadline by pausing the process. |
| [There is a limit to how much one can extend the deadline.](budget-extension.en.md) | The total increase in costs is due to specific revisions. The existing expenses remain unchanged, and the deadline is extended by a maximum of eight hours. |
| [The overall budget includes many types of repos.](goal-budget.en.md) | The task group has been approved for sharing the overall ceiling. There is no need to reset or restart the tasks during the sharing process. |
| [Committing to multiple repos](commit-vector.en.md) | It’s necessary to check for proper compatibility with the commit operations. The “ref” field serves as evidence that the state of the object has changed. |
| [Addressing issues through the inbox](inbox-triage.en.md) | Create short questions, wait for responses, and include the resume in the previous grant application. |
| [Routing policy](routing-policy.en.md) | It is proposed to use the model based on tier/risk/quota. However, it has not yet been dispatched. |
| [Quota Codex](quota-feed.en.md) | Reading the subscription quota does not trigger the model; unknown/stale blocks the routing process. |
| [Maintaining the quota among workers](account-reservations.en.md) | Admissions with reservations in the same ledger, usage deduplication, and data that is still unclear. |
| [The Git branch for review purposes](review-branch.en.md) | Check the candidate tree, then create a local branch. Keep source/index unchanged. |
| [Please insert the following into the target local:](target-integration.en.md) | Three-way file level, test passes for proper pairing. CAS ref; conflicts are resolved by keeping evidence. |
| [DAG song song](parallel-dag.en.md) | Two independent branches with a common root. Each branch produces its own output, and there’s also a shared budget. Kiro has achieved success in its live mode. |
| [Send emails by branch.](branch-inbox.en.md) | The branch that is waiting for a decision still continues to progress, while the independent branch continues to develop. |
| [Change the requirements](requirement-amendment.en.md) | The new revision only re-creates the affected branches and dependencies. The results remain independent of each other. |
| [Requests for corrections after the review are completed.](review-corrections.en.md) | Fix the relevant parts in requirements/caps from the old version. Keep the independent branches intact. |
| [Snapshot](snapshots.en.md) | Preserve working/index bytes within the scope and output, ensuring their immutability. |
| [CLI spec](spec-review-cli.en.md) | Review and approve a specific revision, view diffs and history |
| [Runtime and Evidence SPEC-005](incremental-autonomy.en.md) | Run CV from the empty directory, test/review/repair, and preview it. |
| [JEV connection](jev-connection.en.md) | The connection has been verified. There is no need for semantic routing yet. |

The new architecture replaces Kiro Crew as the required host. OneCrew Independence. The conductor operates independently. plan/triage When necessary; code for queue management, permissions, scope, and budgets. JEV Optional after the benchmark. [Old architecture](architecture-2026-10-08.en.md) And… [Old backlog](mvp-backlog-2026-10-08.en.md) It’s kept as history.

Revision 2 involves the handoff of tasks to the Agent Orchestrator, the action/budget broker of the Agent Loop System, the adapter of CAO, the task claims of Beads, pause/replay of LangGraph, the integration of Stoneforge, the policy of Omnigent, the checkpoint of Gas Town, and the loop of Athena. A core Python/SQLite is maintained; no additional frameworks are added. The contracts are implemented step by step. The coverage is recorded as evidence code/test/live. The missing parts are not considered as if the entire design is already completed.

<a id="dùng-cli-hiện-có"></a>

## Use CLI that is currently available.

From the project directory on Windows, the Python 3.10+; launcher uses either the .venv local or ONECREW_PYTHON format.

```powershell
.\onecrew.ps1 spec list --pending
.\onecrew.ps1 spec review SPEC-006
.\onecrew.ps1 spec review SPEC-006 --full
.\onecrew.ps1 task run --help
.\onecrew.ps1 task list
```

The revision that was just viewed is used for the “spec approve” command. The content that needs to be reviewed is updated in the new revision. There are differences, request-changes, and history information. The maximum length of a draft is 350 characters. It’s associated with file/hash, with details provided in AI. These commands don’t call any models. Approval is currently a local process; there’s no verification or isolation of workers involved, and no general runtime permissions are granted.

SPEC-005 documents the task run/list/status/cancel/outputs/preview commands for CV. **task submit/queue/connect/events/status and request create/list/show/revise/reply** persist tasks and inbox records across restarts. **work enable/run/status/outputs/pause/resume/reorder/review/export** connects TASK- records to the Codex artifact workflow (see the workflow guide and JSON examples). A local answer alone does not establish authenticated execution authority across entries.

<a id="đã-chứng-minh-và-chưa-chứng-minh"></a>

## It has been proven, and also not proven yet.

RUN-20261008-232057-1d06d8 creates the app CV from an empty directory in 585,21 seconds. There are 14 model calls involved. There is one repair task that has been completed. 19 gate checks have been passed, and there are no findings in the independent review. Product commit is completed at ad3c748. Runtime commit is also completed at bf2e673. A total of 69 tests have been passed. The evidence and limits are provided in the documentation at SPEC-005.

The new workflow has executed two structures JSON in addition to CV. It utilized 4 and 3 calls, including those related to the planner retry process. There was also a transfer of control from Codex to Kiro. Two Kiro workers were involved, along with a root node and tests for the functionality of the orders/CSV files in Docker. Three trial functions were executed, involving a total of 7 calls. All errors and regressions were recorded in the evidence. The cost of fixing these errors due to infrastructure issues was not taken into account. Source/index remains unchanged for now; the acceptance status is pending. JEV The connection was established, but routing wasn’t functional yet. The result of CV is still waiting for customer review. The effectiveness of this approach against bots has not been proven yet.

The missing parts are tracked using OC01–OC12 in the coverage report. The entries are valid and complete. There are fault/cancel/handoff transitions. The multi-repo coordination is automatic. routing/fallback – The settlement usage is complete, and there is a long soak period. CLI currently uses a local operator. It does not grant permissions to run automatically. API is either paid or deployed.

Testing the code when there are changes in the runtime environment: python -m unittest discover -s tests -v.
