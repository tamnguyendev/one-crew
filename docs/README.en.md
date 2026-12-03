# OneCrew documentation in English

Start with [Getting started with OneCrew](GETTING-STARTED.en.md) to install OneCrew and run a first task. The [project README](../README.md) describes current features and limitations. [Releases](https://github.com/tamnguyendev/one-crew/releases) lists the published artifacts.

## Current architecture

**Release baseline:** 2.5.0.dev37, published 1 December 2026. The installed `onecrew` command enters the v2 router. The repository also contains an older router with `job`, `work`, `delivery` and `eval` workflows. Use the getting-started guide for commands available in the installed beta. [Package entry point](../pyproject.toml) · [Console](../onecrew/console.py) · [Installed command groups](../onecrew/v2/cli.py) · [Checkout router](../onecrew/cli.py)

| When you give OneCrew a task | Where responsibility sits |
|---|---|
| Define the work | The owner sets scope and acceptance criteria. An assistant prepares the plan. The ledger records the revision and approval. [First task](GETTING-STARTED.en.md) |
| Carry it out | The assistant or configured worker performs authorized work. In connected Claude Code sessions, hooks inspect supported actions. Engine nodes run within the plan’s grant. [Engine](../onecrew/v2/engine.py) · [Hook coverage and limits](../README.md#current-limitations) |
| Verify and accept | Verifiers record results for the artifact checked. The owner can inspect the evidence and accept the result. The dashboard displays recorded work, including worker and reviewer activity. [Verification and acceptance walkthrough](GETTING-STARTED.en.md#5-see-progress-and-accept-the-result) |
| Reuse knowledge | The project wiki supplies sourced context. Incidents and lessons can inform later work. A recorded lesson alone grants no authority to change a plan or policy. [Working context](v24/CONTEXT-GUIDE.en.md) · [Lesson implementation](../onecrew/v2/lessons.py) |

## Development roadmap

Status checked on 3 December 2026. Use the roadmap index for prioritization and the release record for what shipped. The 1 December roadmap snapshot still calls dev37 planned; the published release and package version establish its delivery. [Roadmap index #54](https://github.com/tamnguyendev/one-crew/issues/54) · [dev37 release](https://github.com/tamnguyendev/one-crew/releases/tag/v2.5.0.dev37)

| Area | Evidence and remaining work |
|---|---|
| Worker visibility and model grants | Dev37 includes the worker job page and the contract’s model list. A job displayed on the dashboard does not establish that OneCrew assigned and merged it autonomously. [Release and integration status](../README.md#release-and-integration-status) |
| Milestone 2 | The lab pilot demonstrated Claude delegating, Kiro editing and Codex reviewing. The first product slice targets one repository, one file, one worker, one reviewer and a stable job link. Two parallel workers, merge and a QA recheck belong to the second slice. [Milestone #76](https://github.com/tamnguyendev/one-crew/issues/76) |
| Dev38 candidates | The Kiro retry has code awaiting checks. The standing delegation command has a draft contract awaiting an owner decision. Both were moved out of dev37. [Retry #74](https://github.com/tamnguyendev/one-crew/issues/74) · [Delegation #75](https://github.com/tamnguyendev/one-crew/issues/75) |
| Separate experiments | Multi-repository reading shipped on the separate dev28-mrr.4 line. The proposed trial of a third-party skill calls for a same-task, same-model comparison and still needs its own approved contract. [Experimental release](https://github.com/tamnguyendev/one-crew/releases/tag/v2.5.0.dev28-mrr.4) · [Skill trial #78](https://github.com/tamnguyendev/one-crew/issues/78) |

For troubleshooting, see the [known issues](obs2/user-guide/KNOWN-ISSUES.en.md).

## Architecture and operations

### Installed beta guides

- [Resuming work with OneCrew 2.5.0.dev31 after changing sessions, accounts or machines](RESUMING-WORK.en.md)
- [CHANGELOG](CHANGELOG.en.md)
- [Getting started with OneCrew](GETTING-STARTED.en.md)
- [Keeping the plan export used by hooks in sync with the ledger](plan-export.en.md)
- [Protecting existing tests from edits](protecting-existing-tests.en.md)
- [Asking the owner to act when a decision is needed](owner-decision-prompts.en.md)
- [Closing old tasks with `onecrew owner close`](closing-tasks.en.md)
- [Versioned prompt templates](prompt-templates.en.md)
- [Models made available by the owner](owner-provided-models.en.md)
- [Role labels for subtasks in an internal plan](subtask-role-labels.en.md)
- [The owner decision log for each repository](owner-decision-log.en.md)
- [Reminders to start a separate session](separate-session-reminder.en.md)
- [Using the tracking page in English and Vietnamese](tracking-language.en.md)
- [Viewing all ledgers on a machine from one tracking page](multi-ledger-dashboard.en.md)

### V2 architecture and implementation history

- [Request sources, decisions and advice in v2 (job 9)](v2-advisor.en.md)
- [The v2 core and installation package (OneCrew 2.2, step G1)](v2-core.en.md)
- [v2 L2 enforcement hooks for Claude Code](v2-l2-hooks.en.md)
- [Recording findings outside the v2 L1 scope for later action](v2-parking-lot.en.md)
- [One-page reports from the ledger in v2 task 4 (`plan report`, `plan digest`)](v2-report.en.md)
- [Reviewer-verified milestones in v2 (the `reviewer` verifier)](v2-reviewer.en.md)
- [Step 0 of the v2 contract (L3)](v2-step0.en.md)
- [Reducing verification cost while preserving six invariants in v2 (2.2.0.dev3)](v2-verify-cost.en.md)
- [What changed between OneCrew v1 and v2](v2-vs-v1.en.md)

### Checkout workflows, earlier proposals and handovers

- [Claude handover guide for OneCrew parent delivery tasks](HANDOVER-solution-delivery-v1.en.md)
- [Historical README through OneCrew 2.5.0.dev28](HISTORY.en.md)
- [Sol4 handover for fixes F1–F11, 5 November 2026](SOL4-CLAUDE-HANDOFF.en.md)
- [Sol5 local fixes L1–L15 for Claude to recheck before release](SOL5-CLAUDE-HANDOFF.en.md)
- [Sol6.4 resolution of the remaining P2 finding in S5-4](SOL6-4-CODEX-HANDOFF.en.md)
- [Sol6 fixes for S5-1–S5-8 and N1–N7 for Codex to recheck](SOL6-CODEX-HANDOFF.en.md)
- [Reserving quota across workers](account-reservations.en.md)
- [Building a debug APK from a historical branch](android-build.en.md)
- [OneCrew architecture](architecture-2026-10-08.en.md)
- [OneCrew revision 5 — lessons from KiroCrew and CAO](architecture-kiro-cao.en.md)
- [OneCrew architecture — revision 9, 9 October 2026](architecture.en.md)
- [SPEC-004 coverage and execution evidence](autonomous-coverage.md)
- [Autonomous local execution (SPEC-004)](autonomous-runtime.en.md)
- [Assigning background work and waiting for decisions, 9 October 2026](background-handoff.en.md)
- [The Windows background controller](background-runner.en.md)
- [Continuing independent work while a branch waits](branch-inbox.en.md)
- [Extending a task budget](budget-extension.en.md)
- [Budgets for new tasks and lessons after execution](budget-learning-policy.en.md)
- [OneCrew fixes made through Claude in the linh-thuoc entry, 10–12 October 2026](claude-entry-fixes-2026-10-11.en.md)
- [Evidence and proposed lessons from the Cloud Auth audit](cloud-auth-trial-lessons.en.md)
- [Verifying compatibility across repositories](commit-vector.en.md)
- [Running functional tests in a container](container-gates.en.md)
- [P1b admission, budgets and supervision](control-runtime.en.md)
- [Planning and acceptance for OneCrew delivery autopilot](delivery-autopilot.en.md)
- [The OneCrew results window on Windows](desktop-notifications.en.md)
- [Discussion routing, DR01–DR06, revision 9](discussion-routing.en.md)
- [P1a durable tasks and inbox](durable-ledger.en.md)
- [Switching chat tools while retaining OneCrew context](entry-context.en.md)
- [Entry MCP local — revision 5](entry-mcp.en.md)
- [OneCrew evaluation scope authorized on 12 October 2026](eval-plan.en.md)
- [Evaluating OneCrew with execution evidence](evals.en.md)
- [Running work from a specification and reviewing it in stages](general-workflow.en.md)
- [Work contracts for general execution (`job --mode work`), 13 October 2026](generic-execution.en.md)
- [Sharing a budget across tasks and repositories](goal-budget.en.md)
- [Responding when OneCrew encounters a problem](inbox-triage.en.md)
- [OneCrew incremental runtime — SPEC-005](incremental-autonomy.en.md)
- [Connecting JEV to OneCrew](jev-connection.en.md)
- [MVP scope and acceptance criteria](mvp-backlog-2026-10-08.en.md)
- [OneCrew implementation plan, revision 9, 9 October 2026](mvp-backlog.en.md)
- [Native agent audit trials, NA01–NA04](native-audit-trial.en.md)
- [Native Flutter change — NC01–NC04](native-change.en.md)
- [Continuing a Claude session after a timeout, 10 October 2026](native-timeout-continuation.en.md)
- [The native_change recipe for Node and TypeScript](node-change.en.md)
- [Notifications throughout a OneCrew task](notification-watch.en.md)
- [OneCrew ownership of the execution loop, 9 October 2026](owned-execution.en.md)
- [Two DAG branches sharing one budget](parallel-dag.en.md)
- [Sol6 — close Sol5 review S5-1…S5-8 and N1…N7](proposal-coverage.en.md)
- [Codex, Kiro and Claude workers](providers.en.md)
- [Reading Codex quota information](quota-feed.en.md)
- [Amending requirements and reusing completed work](requirement-amendment.en.md)
- [Handing off a Git branch for review](review-branch.en.md)
- [Reviewing work in stages and requesting corrections](review-corrections.en.md)
- [Revision 5 implementation and verification limits](revision5-implementation.en.md)
- [OneCrew revision 9 implementation and trials](revision9-implementation.en.md)
- [Choosing a model for the task and available quota](routing-policy.en.md)
- [Shared conversations, contract CS01–CS06, revision 8](shared-conversation.en.md)
- [Revision 6 — skills from task history and operator model preferences](skills-routing.en.md)
- [Snapshots and outputs for review](snapshots.en.md)
- [Approving solutions before implementation, SG01–SG05](solution-approval.en.md)
- [Assigning a multi-stage delivery to OneCrew](solution-delivery.en.md)
- [The first OneCrew specification review CLI](spec-review-cli.en.md)
- [Signing in with a subscription before dispatch](subscription-auth.en.md)
- [Integrating results into the target Git branch](target-integration.en.md)
- [Monitoring OneCrew in the terminal](terminal-monitor.en.md)
- [How workers use tools through OneCrew](worker-tools.en.md)

## Examples

- [Task digest](examples/digest.en.txt)
- [Job 10 report — registration link fix](examples/report-job10-fix-open-link.en.txt)
- [Job 5 report — commit and push](examples/report-job5-cts-commit-push.en.txt)

## Evaluation results

These October runs measure the revisions and environments named in each report. Use the observed-task records for claims about real execution.

- [OneCrew evaluation results, 12 October 2026](eval-results/2026-10-12/REPORT.en.md)
- [OneCrew runtime evaluation — before and after](eval-results/2026-10-12/historical-comparison.en.md)
- [OneCrew evidence from real tasks](eval-results/2026-10-12/observed.en.md)
- [OneCrew runtime evaluation — before and after](eval-results/2026-10-12/release-comparison.en.md)
- [Evidence from the second autonomy evaluation, 12 October 2026](eval-results/2026-10-12-autonomy-round2/REPORT.en.md)
- [Round 3 — fixes for three findings from the second Codex review (12 October 2026)](eval-results/2026-10-12-autonomy-round3/REPORT.en.md)
- [Delivery autopilot evidence, 12 October 2026 (updated after Codex’s P1 review)](eval-results/2026-10-12-autopilot/REPORT.en.md)

## Workflow program

Use the task specification to understand intended behavior, the test cases for acceptance criteria, and Feature Scope for the recorded development evidence. A specified case can still be partial or blocked.

- [R10 report — closing 2.2 findings from Codex review round 10, 26 October 2026](wf/REPORT-R10-2026-10-26.en.md)
- [R12 report — local fixes after Codex review round 12 on 572fd18 (three P1s and one P2), 27 October 2026](wf/REPORT-R12-2026-10-27.en.md)
- [R13 and R13b report — 2.2 beta fixes from Codex round 13 (two P1s and one P2) and round 13b (P2 conflicting reference chain and compatibility check), 27 October 2026](wf/REPORT-R13-2026-10-27.en.md)
- [R13c report — 2.2 beta dev17 corrects the P2 container type in the package evidence chain, amends R13 and bundles the documentation, 28 October 2026](wf/REPORT-R13C-2026-10-28.en.md)
- [R14 report — 2.2 beta dev18 fixes a P1 wheel entry-point mismatch with source configuration and a P2 coverage gap for the installed executable, 28 October 2026](wf/REPORT-R14-2026-10-28.en.md)
- [R14b report — closing the 2.2 beta dev18 handover record (T38a, 92 tasks and a new records package), 28 October 2026](wf/REPORT-R14B-2026-10-28.en.md)
- [Shared workflow program, 26 October 2026 morning report — round 8 trial build](wf/MORNING-REPORT-2026-10-26.en.md)
- [Shared workflow program, 27 October 2026 morning report — local work completed following Codex review round 11](wf/MORNING-REPORT-2026-10-27.en.md)
- [Development log for the shared workflow program](wf/DEV-LOG.en.md)
- [Feature scope for the shared workflow program (development)](wf/FEATURE-SCOPE.en.md)
- [Development handover to Claude, 24 October 2026](wf/HANDOFF-CLAUDE-2026-10-24.en.md)
- [R00 - WF 2.2.x foundation: DONE](wf/R00-DONE.en.md)
- [W01 investigation (R04) — v1 `authority` fields enforced at the v2 root gate versus fields recorded only](wf/R04-W01-authority.en.md)
- [W13 investigation (R04) — single-slot engine and prerequisites for parallel execution in R08](wf/R04-W13-engine.en.md)
- [Real SDK trial, 26 October 2026 — results and runtime defects](wf/SDK-TRIAL-2026-10-26.en.md)
- [Claude’s development takeover from Codex, 24 October 2026](wf/TAKEOVER-CLAUDE-2026-10-24.en.md)
- [Shared workflow program — traceability matrix for 92 development tasks](wf/audit/AUDIT-92.en.md)
- [README](wf/evidence/t28-e1-before-split/README.md)
- [Round 10, agent C — UTF-8 console, PowerShell commands, README/matrix and AUDIT-92](wf/r10-c-notes.en.md)
- [Round 10 — closing 2.2 findings from Codex’s 26 October review](wf/r10-notes.en.md)
- [Round 11 — local fixes following Codex’s 26 October review, overnight 26–27 October 2026](wf/r11-notes.en.md)
- [Round 12 — Codex review of 572fd18 (three P1s and one P2), 27 October 2026](wf/r12-notes.en.md)
- [Round 13 — Codex review of f71ba51 ahead of the 2.2 beta (two P1s and one P2), 27 October 2026](wf/r13-notes.en.md)
- [R13b compatibility — continuing tasks created before R13 (review item 2), 27 October 2026](wf/r13b-compat.en.md)
- [Round 7 branch A (wf/r7-a, base 734acdc) — notes](wf/r7-a-notes.en.md)
- [Round 7 — branch B notes (wf/r7-b, base 734acdc)](wf/r7-b-notes.en.md)
- [Round 7 — Branch D notes (wf/r7-d, base 60d797c)](wf/r7-d-notes.en.md)
- [Round 7 / Branch E — DUPk readable by the new code (T49d E7)](wf/r7-e-notes.en.md)
- [Round 7 branch F — T49d \[E5\] and \[E16\] (wf/r7-f, base e61b2c2, 2.2.0.dev7)](wf/r7-f-notes.en.md)
- [Round 8 G: Q5 / Q8 / Q10 outside the delegated authority](wf/r8-g-notes.en.md)
- [Round 8 H — T40c \[E30\]: contract decisions before/after the RP delivery decision](wf/r8-h-notes.en.md)
- [Round 9 — hotfix D1–D4 from test SDK 26/10](wf/r9-hotfix-notes.en.md)
- [R01 — release notes (development, not yet delivered)](wf/release-notes/R01.en.md)
- [R02 — release notes (development, not yet delivered)](wf/release-notes/R02.en.md)
- [R03 — release notes (development, not yet delivered)](wf/release-notes/R03.en.md)
- [R04 — release notes (development, not yet delivered)](wf/release-notes/R04.en.md)
- [R05 — release notes (development, not yet delivered)](wf/release-notes/R05.en.md)
- [R06 — release notes (development, not yet delivered)](wf/release-notes/R06.en.md)
- [R07 — release notes (development, not yet delivered)](wf/release-notes/R07.en.md)
- [R08 — release notes (development, not yet delivered)](wf/release-notes/R08.en.md)
- [Shared workflow program — development release notes](wf/release-notes/README.en.md)
- [RP — release notes (development, not yet delivered)](wf/release-notes/RP.en.md)
- [RX1 — release notes (development, not yet delivered)](wf/release-notes/RX1.en.md)
- [RX2 — release notes (development, not yet delivered)](wf/release-notes/RX2.en.md)
- [Shared workflow program (WF) — tasks by release](wf/sources/04-TASKS.en.md)
- [Test-case specifications — written before implementation](wf/sources/05-TESTCASES.en.md)

## OneCrew 2.3

- [OneCrew 2.3.0.dev8 alpha](v23/ALPHA-2.3.0.dev8.en.md)
- [2.3-B (L1) implementation notes — finish cleanup before takeover](v23/B-NOTES.en.md)
- [OneCrew 2.3 handover for Codex review of A1, A2 and B](v23/REPORT-2.3-2026-10-28.en.md)
- [OneCrew 2.3.0.dev10 beta prerelease following Codex’s review of dev9](v23/REPORT-2.3-DEV10-2026-10-31.en.md)
- [OneCrew 2.3.0.dev3 handover after Codex review (A1, A2 and B)](v23/REPORT-2.3-DEV3-2026-10-29.en.md)
- [OneCrew 2.3.0.dev4 handover following Codex’s review of dev3](v23/REPORT-2.3-DEV4-2026-10-29.en.md)
- [OneCrew 2.3.0.dev5 handover following Codex’s review of dev3](v23/REPORT-2.3-DEV5-2026-10-29.en.md)
- [OneCrew 2.3.0.dev6 handover following Codex’s review of the dev5 package](v23/REPORT-2.3-DEV6-2026-10-29.en.md)
- [OneCrew 2.3.0.dev7 trial prerelease — completion of the 2.3 scope](v23/REPORT-2.3-DEV7-2026-10-30.en.md)
- [OneCrew 2.3.0.dev9 beta prerelease — completion of the 2.3 scope](v23/REPORT-2.3-DEV9-2026-10-30.en.md)
- [Milestone 2.3-A1 report — reading the wiki and delivering context to the worker](v23/REPORT-A1-2026-10-28.en.md)
- [Milestone 2.3-A2 report — evidence-backed updates and reuse by a new root](v23/REPORT-A2-2026-10-28.en.md)
- [OneCrew 2.3 — Contracts for implementation, traceability, and verification](v23/CONTRACT-2.3.en.md)
- [Using and verifying the project wiki in OneCrew 2.3](v23/WIKI-GUIDE.en.md)
- [First task using the wiki (2.3-A1)](v23/examples/first-task/README.en.md)
- [Conventions of the sample project](v23/examples/first-task/docs/wiki/rules.en.md)
- [limits-final](v23/tools/limits-final.en.md)

## OneCrew 2.4

- [OneCrew 2.4 handover report, 1 November 2026](v24/REPORT-2.4-2026-11-01.en.md)
- [Trying OneCrew @@VERSION@@ in an isolated environment (beta)](v24/TRIAL-GUIDE.en.md)
- [OneCrew 2.4 — Contracts for implementation, traceability, and verification](v24/CONTRACT-2.4.en.md)
- [Step 0 prerequisites and node execution modes (milestone 2.4-C)](v24/STEP-0-GUIDE.en.md)
- [Working context by consumer (2.4-B)](v24/CONTEXT-GUIDE.en.md)
- [Worker access to source within its grant (2.4-A)](v24/SOURCE-ACCESS-GUIDE.en.md)
- [Reporting a failure once with `onecrew support` (2.4-S1)](v24/SUPPORT-GUIDE.en.md)
- [limits-a](v24/limits-a.en.md)
- [limits-b](v24/limits-b.en.md)
- [limits-c](v24/limits-c.en.md)
- [limits-final](v24/limits-final.en.md)
- [limits-s1](v24/limits-s1.en.md)
- [limits-s2](v24/limits-s2.en.md)
- [Trying OneCrew 2.4.0.dev5 in an isolated environment (beta)](v24/tools/manual-trial-dev5/TRIAL-GUIDE-2.4.0.dev5.history.en.md)

## OBS-1

- [Historical OBS-1 handover — read-only monitor, `2.4.0.dev12` beta (R1–R5 fixes from Codex’s independent release review of dev11)](obs1/REPORT-OBS-1.en.md)
- [Trying the OBS-1 read-only monitor (beta @@VERSION@@)](obs1/OBS1-TRIAL-GUIDE.en.md)
- [OBS-1 read-only monitoring UI — design, data sources and test cases](obs1/SOLUTION-OBS-1.en.md)
- [OneCrew `2.4.0.dev13` — local OBS-1 beta with the P2 fix from Codex’s dev12 review (not yet tagged, pushed or accepted)](obs1/RELEASE-NOTES-OBS-1.en.md)
- [OBS-1 UX matrix (written before changing the code, 3 November 2026)](obs1/UX-OBS-1.en.md)
- [OBS-1 limitations (`2.4.0.dev13`, local beta awaiting acceptance)](obs1/limits-obs1.en.md)

## OBS-2

- [Historical OBS-2 dev3 UI/UX handover, 4 November 2026](obs2/HANDOVER.en.md)
- [Trying the OBS-2 dev10 task board and timeline](obs2/README.en.md)
- [Cross-review fixes from dev5 to dev6](obs2/REVIEW-DEV6.en.md)
- [Timeline dev4 — implementing the 4 November review findings](obs2/TIMELINE-DEV4.en.md)
- [Timeline dev5 — closing three P2 and two P3 findings from the dev4 review](obs2/TIMELINE-DEV5.en.md)
- [Dev3 UX requirements as of 4 November](obs2/UX-DEV3.en.md)
- [Getting started with OneCrew 2.5.0.dev10 (OBS-2 beta UI)](obs2/user-guide/GETTING-STARTED.en.md)
- [Task list and history (OneCrew 2.5.0.dev28 trial, OBS-2C)](obs2/user-guide/TASK-LIST.en.md)
- [Known issues in OneCrew 2.5](obs2/user-guide/KNOWN-ISSUES.en.md)
- [Upgrading a repository’s OneCrew runtime to 2.5.0.dev10](obs2/user-guide/UPGRADING-THE-RUNTIME.en.md)
- [OneCrew 2.5.0.dev10 — beta UI OBS-2 (prerelease), 05/11/2026](obs2/user-guide/RELEASE-NOTES-2.5.0.dev10.en.md)
- [For an existing OneCrew repository, should you open the new UI or upgrade the runtime?](obs2/user-guide/EXISTING-ONECREW-REPOSITORIES.en.md)

## Reviews

- [2.5-A cycle 1 — request identity adapter](review/A-CYCLE1.md)
- [2.5-A cycle 2 — one check identity, evidence validity, finding loop](review/A-CYCLE2.md)
- [2.5-B cycle 1 — optional review coordination](review/B-CYCLE1.en.md)
- [2.5-B cycle 2 — one check lifecycle across the doors](review/B-CYCLE2.md)
- [RD-A1 — recommendation adapter, not yet connected to the runtime](review/RDA-CYCLE1.en.md)
- [RD-A2 — integrating recommendations into the task lifecycle (cycle 2)](review/RDA-CYCLE2.en.md)
- [Backend review — first isolated trial](review/README.en.md)

## MEP hotfix

- [Isolation trial for the `inputs` hotfix on the MEP machine, 7 November 2026](mep-hotfix/MEP3-ISOLATION-TRIAL-REPORT.en.md)
- [Declaring verifier `inputs` — a hotfix for large repositories](mep-hotfix/verifier-inputs-guide.en.md)

## Solution 6

- [Start using OneCrew 2.5.0.dev10+sol6.4 (monitored beta test)](sol6/user-guide/GETTING-STARTED.en.md)
- [Release records OneCrew 2.5.0.dev10+sol6.4, 06/11/2026](sol6/user-guide/RELEASE-RECORDS-sol6.4.en.md)
- [OneCrew 2.5.0.dev10+sol6.4 — beta test with monitoring](sol6/user-guide/RELEASE-NOTES-sol6.4.en.md)

## Session roles

- [Role template: coordinator session](../onecrew/templates/role-coordinator.en.md)
- [Role template: verifier session](../onecrew/templates/role-checker.en.md)
- [Role template for the discussion session](../onecrew/templates/role-liaison.en.md)

## Interactive mockup

The interactive example illustrates navigation. For the shipped dashboard, see the [release walkthrough](../README.md#see-it-in-action).

- [Interactive task dashboard](mockups/ui33/index.en.html)
