# OneCrew: overview

Back to the [README](../README.md).

**Give AI a clear scope. Track the work. Check the result before accepting it.**

OneCrew is a local workflow tool for people who delegate work to AI assistants. It adds work contracts, verification records, project knowledge, and a progress dashboard to Claude Code, so you can see what was agreed, what was checked, and what needs your decision.

[Tiếng Việt](OVERVIEW.vi.md) · [Evidence for dev39](#what-was-checked-on-dev39-and-what-was-not) · [Get started](GETTING-STARTED.en.md) · [Releases](https://github.com/tamnguyendev/one-crew/releases) · [Report an issue](https://github.com/tamnguyendev/one-crew/issues) · [Limitations](#current-limitations)

**Version covered:** `2.5.0.dev48` (beta), tested on Windows. Start with a disposable Git project and a separate ledger. The [installation guide](GETTING-STARTED.en.md) installs the published `2.5.0.dev48` release and covers user-level hook changes and rollback. The [release comparison](#release-and-integration-status) distinguishes the separate multi-repository experiment. Choose a release explicitly rather than installing from `main`.

<!-- muc: choose -->
## Choose how the work runs

| When you want to… | Entry point | What to inspect afterwards |
|---|---|---|
| Work in an existing Claude Code session | Approve a plan, then enable enforcement with the owner commands in the [walkthrough](GETTING-STARTED.en.md). Since dev41 you can instead type your approval in the chat and allow the single `onecrew owner approve` command the app asks about; it also switches the plan to enforce. | Hook decisions, milestone receipts and the final diff. |
| Run the agreed parts as parallel sessions | `parts run` on an approved plan with an execution configuration. Sessions run under the local account. The runner merges eligible parts, checks the combined result and fast-forwards a clean, unchanged project only when all parts and the check pass. | `parts show` for the run and its exchanges. The Docker backend below applies only to `sandbox run`. |
| Delegate to a lead with a reviewed guide and roles | Propose a contract containing `assignment`, inspect the generated review folder, then approve. From your own terminal, a configured backend supports `sandbox run <PLAN> --backend docker`. The Claude key can be stored once in Windows Credential Manager (`sandbox key show\|new\|forget`). | `sandbox report <PLAN> --lang en` for role changes, calls and observed models, and the plan page for the recorded conversation. Check the final diff before acceptance. |

**Before running the sandbox:** in this version an unfinished lead can leave in-scope changes in your project. In a disposable dev39 test the returned record contained both `state: incomplete` and `applied: true`. Inspect `changed`, `removed`, `apply_note` and the project diff even after an unsuccessful run. The backend code does not install a OneCrew hook in the container. The lead receives copies of regular, Git-tracked project files, including files outside the edit scope. Choose a host trusted with this source and the run credential.

<!-- muc: demo -->
## See it in action

Follow the animation below. It opens the contract `search-speed` from the work list of an invented ledger, then the Claude sessions that worked on it.

![Animation: the contract "search-speed" is opened from the work list and read from what needs you down to the Claude sessions that worked on it](images/open-job-deep-view.gif)

- **What is waiting:** the work list counts the tasks that need you and lists the sub-agents that observed sessions started.
- **One contract:** what needs you and the next step, the parties, the milestones and checks, and the Claude sessions that worked on it.
- **Read-only:** looking at the page approves nothing and does not start or stop a worker.

*The animation and the dashboard pictures were captured again on dev41, from invented data.*

![Work list of the tracking page: two tasks need you, and three sub-agents of a lead session](images/jobs-tab.png)

![Contract page of "search-speed": it waits for your approval; the parties, and "Milestones and checks" open with M1 not checked yet](images/job-deep-view.png)

**Agent jobs (not pictured).** A plain Claude Code session with hooks creates no agent jobs. Some other ways of running work, such as `parts run`, do; the page then also shows which of them are running or finished, who was given which file, the recorded diff, the merge and the QA verdict.

<!-- muc: why -->
## Why OneCrew?

When an AI says “I'm working on it” or “done,” you still need to know:

- What did we agree to build, and what changed since then?
- What is running, waiting for a check, or waiting for me?
- Which output was checked, by what method, and against which version?
- What failed, what was fixed, and what still needs verification?
- What context and lessons can the next task reuse?

OneCrew records these as plans, events, and evidence in a local ledger. Its dashboard reads those records so you can follow a task beyond a chat summary.

Use it when a task needs explicit scope, checkable outputs, or a handoff you can inspect later. For a one-off question with no work to track, the setup may be unnecessary. OneCrew works alongside your assistant; it does not replace the assistant or automatically turn every chat or subagent into a tracked task.

<!-- muc: features -->
## What you can do

These capabilities are included in dev48. Their availability does not mean every host, provider, or workflow has been tested end to end.

| Capability | What it gives you |
|---|---|
| **Agree on the work first** | Versioned plans with the goal, expected outputs, editable paths, milestones, and limits. Review the proposed solution before authorizing work. |
| **Keep work within its scope** | Claude Code hooks check supported tool operations against an enforced plan and record refusals. Coverage has limits; this is not an OS sandbox. |
| **Track progress locally** | A browser dashboard with task lists, project/status filters, decisions needing your attention, and a timeline of recorded activity. |
| **Follow solution changes** | Inspect the recorded solution and revisions, with before/after information where the ledger contains it. |
| **Separate output from verification** | See generated outputs, milestone results, and evidence. A generated file or successful model response is not automatically an accepted result. |
| **Follow test and repair cycles** | Link findings, repairs, and rechecks through the existing workflow. The UI displays recorded cycles; it cannot reconstruct activity that was never recorded. Import an external review with `onecrew findings import-review` (the plan needs the `finding-register` capability), fix inside the grant, then run `findings recheck`; `findings list --open-only` shows what still blocks acceptance. |
| **Reuse project knowledge** | Initialize a project wiki, retrieve relevant context, and record or withdraw knowledge with supporting evidence. This is external memory, not model training. |
| **Resume with context** | Use continuation and handoff records to carry task state and relevant knowledge forward. Reopening a chat alone does not reconnect it automatically. |
| **Report problems** | Collect local diagnostic information through `support` commands and review it before sharing. |
| **Keep acceptance explicit** | Owner commands separate approval and final acceptance from AI execution and checking. They are refused when detected inside an AI session, except the chat approval added in dev41: the single `onecrew owner approve` command with your typed words, which the app asks you to allow. Final acceptance stays in your own terminal. |

### A typical task

For example: **“Fix the login error, keep the existing API, and show that the failing case now passes.”**

```mermaid
flowchart LR
    A[Agree on goal and scope] --> B[Owner approves plan]
    B --> C[AI works within the plan]
    C --> D[Check the result]
    D -->|Findings| E[Repair within the grant]
    E --> D
    D -->|Required checks pass| F[Owner accepts the output]
```

The owner approves the work (in their own terminal or, since dev41, in chat through the Allow box), the assistant implements it, and configured command checks or reviewers produce evidence. Routine work inside the grant does not require a new approval for each edit. A material change outside that grant needs a new decision. In plans that opt in, some changes that keep your goal are recorded after a second AI agrees ([details](owner-decision-prompts.en.md)).

This workflow also fits documentation and source-analysis tasks: define the expected output and choose an appropriate check. The quickstart uses a small documentation task so you can learn the workflow before applying it to production code.

<!-- muc: start -->
## Start here

**Requirements:** Windows 10/11, PowerShell 5.1+, Python 3.10+, Git 2.40+, and a working Claude Code CLI login. The project must be a Git repository with at least one commit. Linux and macOS are not verified by this guide.

The [English getting-started guide](GETTING-STARTED.en.md) walks through downloading a verified wheel, installing it into a separate venv, connecting a disposable project, completing a first task, and opening the dashboard.

**Follow that guide from step 1** for a first trial. It is written for the `2.5.0.dev48` release and installs that wheel, including the changes listed under [What's new in 2.5.0.dev41](#whats-new-in-250dev41). At the end, you will have a greeting file checked by a command, a recorded result, and a task visible in the dashboard. The demo does not claim to validate a real-model reviewer or every hook path.

**Already using OneCrew?** Do not replace a shared runtime while tasks are active. Read [upgrading an existing project](GETTING-STARTED.en.md#upgrading-an-existing-project) first. Successful installation does not prove existing plans and consumers can safely switch runtimes. A project initialised before dev41 must run `onecrew init` again to get the Allow box for approval from chat.

<!-- muc: dashboard -->
## What the dashboard tells you

With the variables from the getting-started guide:

```powershell
& $OneCrew --project $Project --state-root $State track open
```

The local viewer helps answer **what is happening, what changed, what was checked, and who needs to act next**. It shows recorded tasks, not every Claude conversation on your machine. A connected page means it can read its data source; it does not mean the work has passed verification. A passing check made on older code is shown as needing a recheck and is not counted; a check that timed out is shown as inconclusive, with the reason. Since dev41 the assignment block of a plan page also shows what a sandbox run said (delegations, role reports and closing words, with secrets masked) as a conversation.

The page is read-only. Where a validated owner command is available, you can copy it and run it in your own terminal. Opening evidence is not approval; closing the page does not stop a worker. Missing evidence or timing data means unknown, not zero work or success.

With [session observation](#session-observation-optional) turned on, the sessions page lays out the recorded steps of the main session, its sub-agents and background commands on one timeline:

![Claude sessions page: step counts and a timeline with lanes for the main session, three sub-agents and a background command](images/sessions-subagents.png)

<!-- muc: parts -->
## How it fits together

| Component | Responsibility |
|---|---|
| **Your assistant** | Discusses the solution, prepares the plan, and performs authorized work. |
| **Project hooks** | Inspect supported tool calls in connected Claude Code sessions. |
| **Workflow and verifiers** | Run configured checks and record results associated with the work being checked. |
| **Local ledger** | Stores plans, decisions, events, and verification references in your state directory. |
| **Project wiki** | Holds reusable context and lessons; it does not grant permissions or replace evidence. |
| **Dashboard** | Presents recorded progress and evidence without approving or executing work. |
| **You** | Set the scope, decide matters outside the grant, and accept the result. |

The ledger and dashboard are local. Model-backed work still uses the provider and credentials you configure; relevant task context may be sent to that provider. OneCrew is not an offline model or a cloud account-wide monitoring service.

<!-- muc: release -->
## Release and integration status

The installed wheel contains the v2 workflow, hooks, project knowledge, tracking and sandbox commands. The [English documentation index](README.en.md) links the individual guides.

### Command groups by task

The installed command routes 29 groups (28 in the router plus `decision`) and the `eval plan-metrics` command, all listed below. The top-level `onecrew --help` does not list `sandbox`; use `onecrew sandbox --help` (it lists `run`, `report`, `keep-template` and `key`). A group name tells you where to look; how far each was tested is in [the evidence section](#what-was-checked-on-dev39-and-what-was-not).

| You want to… | Command groups | Main result or limit |
|---|---|---|
| Install, diagnose, prepare an upgrade | `init`, `doctor`, `compat` | Set up hooks and the ledger, see the observation backlog, check an older ledger. A passing configuration check does not prove a plan is enforced. |
| Write a contract and decide | `plan`, `owner`, `decision`, `mau` | Scope, milestones, budget, approved model lists, revisions, owner decisions, versioned prompt templates. Approval and acceptance are separate actions; approval can also be given from chat. |
| Supervise Claude Code | `hook` | Checks supported operations; optionally records sessions, sub-agents, background commands and masked agent messages. Records can be incomplete. |
| Orchestrate work | `engine`, `executor`, `parts`, `sandbox` | Pick ready steps, manage runs, hand out parts or roles. Pause, recovery and skill delivery depend on the path used. `sandbox key` manages the stored sandbox Claude key. |
| Check results and repair | `verdict`, `review`, `findings`, `outcome` | Milestone receipts, findings, repair and recheck. Advice on how to check is not a verdict. A check on old code needs a rerun. |
| Handle questions and cost | `unknown`, `question`, `estimate` | Record what is unclear, route decisions to the owner, see estimates. A cost ceiling may stop only after the call that crossed it has started. |
| Reuse knowledge and hand over | `context`, `wiki`, `incident`, `lesson`, `issue`, `continue` | Retrieve sources, record or withdraw knowledge, link incidents to repairs, read a resume pack. Wiki text grants no permission. |
| Follow and get support | `track`, `notifications`, `desktop`, `support`, `eval plan-metrics` | Tasks, sessions, evidence, several ledgers, notices, diagnostics, plan metrics. The dashboard is read-only. Inspect a diagnostic bundle before sending it. |

- **Other hosts and providers:** supported operations depend on the adapter. Check the evidence for your host before relying on hook coverage.
- **Experimental multi-repository reading:** [dev28-mrr.4](https://github.com/tamnguyendev/one-crew/releases/tag/v2.5.0.dev28-mrr.4) is a separate release for read-only source access across repositories. It does **not** include the later changes (the dev28 tracking list, the dev30 user-level hook, the dev31 background tracking and shared-resource leases, the dev33 session observation and new tracking page, or anything added from dev34 on).
- **Other distributions:** the Claude Code plugin is separate. Historical v1 commands such as `job`, `work` and `delivery` run from a source checkout.

<!-- Release rule: each release REPLACES the "What's new" section below; never add a second one. Older releases live in docs/CHANGELOG.en.md. -->
<!-- muc: new -->
## What's new in 2.5.0.dev41

- **Sandbox key stored once:** `sandbox run` keeps the sandbox Claude key in Windows Credential Manager and asks again only when needed; `sandbox key show|new|forget` manages it.
- **A sandbox run is read to the end:** later lead turns are no longer lost, and messages the app puts into a chat are not recorded as your words.
- **Approval from chat:** an AI session may run the single command `onecrew owner approve` with your words; the app asks you with its Allow box. Run `onecrew init` again to add the ask rule.
- **Approval by one click (dev43):** for an ordinary plan the AI runs `onecrew owner card` (reads the ledger only) and shows the approval card OneCrew built from the ledger in the Claude Code plan box. You read the card and click "Accept and use auto mode" (or "Accept"): the plan is approved and enforced; "Reject" records nothing. A plan that edits the approval machinery itself gets no box: you type your approval words as above. Turn it on with `onecrew init --box on`. Accept also changes the session's permission mode; this is not a security boundary.
- **What a sandbox run said:** delegations, role reports and closing words are recorded with secrets masked and shown on the plan page.
- **Known limits:** The hook reads commands as text. Approval from chat is not a security boundary: a session that deliberately works around the hook can still record an approval. Projects initialised before this release must run `onecrew init` again; until then they have no Allow box. Any program running under your Windows account, including an AI session, can read the stored sandbox key. Secret masking catches known forms only; treat a recorded conversation as sensitive.
- **More known limits of dev43 (fixed in the next release):** run `onecrew init` in the same environment the hook runs in; after a runtime change run `onecrew init --box on` again in every project, with `--shared` when the hook is in `.claude/settings.json`; until then approval from chat and the owner card are refused. The Slack bell can show "Task number N" instead of a task name, does not ring again after Slack refused a send, and supports one state folder only. The list is in the [changelog](CHANGELOG.en.md).

Details of this and earlier releases are in the [changelog](CHANGELOG.en.md).

<!-- muc: carried -->
## Features carried forward

| First included | Still available in dev48 |
|---|---|
| dev40 | In git worktrees, AI sessions write the memory folder Claude Code really uses; each memory write leaves a hook record; a session under a contract gets a memory reminder; the upgrade script no longer undoes itself over the newer deny rules. |
| dev39 | Time-limited observation import, deny rules that stop AI sessions editing your Claude settings and extensions, assignment with a reviewed guide and roles, the Docker sandbox backend, and [repository clone counts](clone-traffic.md) kept by a scheduled workflow. |
| dev38 | Masked agent exchanges, parallel parts with run recovery, task pages linking each part to its run and reviews. |
| dev37 | English and Vietnamese tracking, approved model lists, worker diffs, budget details and distinct labels for approved and machine-recorded revisions. |
| dev36 | Windows upgrade and rollback, protection for existing tests when Git cannot list them, worker summaries and version-pinned CLI checks. |
| dev35 | Versioned prompts and role templates, session handoff reminders, project decisions, baseline test checks and multi-ledger tracking. |
| dev34 and earlier | Standing plans, delegation reminders, role labels, a fixed local tracking port, shared resource leases, skill delivery, background tracking and user-level hooks. |

See the [changelog](CHANGELOG.en.md), [standing plans and reminders](RESUMING-WORK.en.md), [multi-ledger tracking](multi-ledger-dashboard.en.md) and [role labels](subtask-role-labels.en.md) for configuration and release history.

### Session observation (optional)

`onecrew hook user install --observe` (an owner command) records, for sessions that run inside a registered project or in the worktree of a running plan (new in dev37), the owner's typed words (filtered), the questions the AI asks, background command names, paths of files written outside the project, and start and end times; it does not capture file contents or command output as such, but a recorded message can quote them. Every such row is labelled unverified. Observation exists since dev33; new in dev34, a hand-over keeps one masked summary line (at most 160 characters; that line is never the prompt or message itself), and a session bound to its own project stays bound when it reads or runs commands in another one. `onecrew hook sessions` lists the local session bindings, including unbound sessions. It is not a security boundary. Since dev41, messages the app puts into a chat (side-session events, cross-session notices, agent messages) are recorded as exchanges, not as your words.

Since dev38, observation also records what agents say to each other: the task given to a sub-agent and its reply, messages sent to or received from other sessions, and background-task results. Each text is masked, cut to 2,000 characters, kept in the local ledger and shown in the Exchanges panel of the sessions page. Masking works from patterns and can miss things, and a message can quote file contents or command output: review it before sharing the ledger or a screenshot of that page.

### Closing old plans

`onecrew owner close <plan> --reference "…"` (an owner command; `--dry-run` writes nothing) closes a proposed, approved or stopped plan without deleting anything, and the hooks stop holding the repository to it. See [docs/closing-tasks.en.md](closing-tasks.en.md).

<!-- muc: limits -->
## Current limitations

- **Hooks are not a security boundary.** They cover supported operations in connected sessions. External processes, sessions outside the configured project, and shell forms the parser does not understand may escape that coverage. Do not use this beta to contain untrusted code.
- **Installation is not enforcement.** `doctor` checks configuration; a proposed plan is not an enforced plan. Verify hook behavior in a disposable project before relying on it.
- **Approval from chat is not a security boundary.** The hook reads commands as text, so a session that deliberately works around it can still record an approval.
- **A sandbox key and its recordings are sensitive.** Any program running under your Windows account, including an AI session, can read the stored key. While a Docker run is going, anyone with root or Docker access on that server can read it: use a trusted server and revoke the key after use. OneCrew's hook does not run inside the container. Secret masking catches known forms only.
- **Memory records have gaps.** Claude memory written outside a contracted session, by a script or by Claude Code itself leaves no record, and the reminder is only a reminder.
- **Reminders are not enforcement.** The owner-words reminder relies on how the app wraps text today: words placed after a wrapper in the same turn are not reminded, and a format change may cause extra reminders. A reminder does not guarantee that Claude follows it. The coordinator "self-work" switch is written text only. Role labels and the role table do not change permissions. An installed user-level hook changes only when the owner installs the new version.
- **Tracking is based on recorded events.** OneCrew does not expose hidden model reasoning or automatically capture every subagent action, token, or tool call.
- **Budgets depend on the execution path.** Contract `max_calls` applies to calls managed by OneCrew; it does not meter every call made by a Claude Code session under hooks.
- **Checks have a cost.** Repository snapshots and environment checks can be expensive on large trees. This beta does not guarantee shorter development time or complete test coverage.
- **Provider validation is limited.** Mechanical checks and fixtures do not prove a real-provider workflow. Check the evidence for the release and adapter you use.
- **An unfinished sandbox run can still write into your project.** See the warning under [Choose how the work runs](#choose-how-the-work-runs) and read `applied` in the result record.
- **Language coverage is incomplete.** This README and the getting-started guide are in English; [README.vi.md](../README.vi.md) is the Vietnamese version of this README. The tracking pages open in English; the "English · Tiếng Việt" switch at the top of each page changes the language and the browser remembers it, and `lang=en` or `lang=vi` in the address always wins. What people or other programs wrote (task titles, goals, your questions, checker output, reviewer text) is shown as written, and the command line stays Vietnamese. Setting `ONECREW_LANG=en` does not translate the whole product.

The [known-issues list](obs2/user-guide/KNOWN-ISSUES.en.md) contains additional version-specific details.

<!-- muc: evidence -->
## What was checked on dev39, and what was not

The Vietnamese README gives the same section in its own words ([Bằng chứng](OVERVIEW.vi.md#bang-chung)). Results below come from a review on 10 December 2026 on Windows with a local dev39 wheel. They were not reproduced on every platform. The checks were reading the code and running the four test suites named below.

**Found in the code:**

- **An unfinished sandbox run can still write into your project.** When the lead's stream ends without a result event, the end-of-run step records `state: incomplete` and still copies in-scope files back, setting `applied: true` (`onecrew/v2/sandbox_run.py`; the `incomplete` state is exercised in `tests/test_phancong.py`). Read `applied`, `changed`, `removed`, `apply_note` and the diff even when the command fails.
- **Top-level help lacks `sandbox`.** The help text is built without it; `onecrew sandbox --help` shows `run`, `report` and `keep-template`.
- **The assignment report has no cost table.** The report shows one USD total taken from the last result and, per role, call counts and model names. Do not use it to split cost per model or role.
- **The Windows upgrade check** in `scripts/upgrade-onecrew.ps1`, which on dev39 could undo a fresh install, is fixed since 2.5.0.dev40.

**Tests of the new parts.** The 10 December Windows review reported 109 of 110 passing across `tests/test_sonap.py` (observation import), `tests/test_chanmod.py` (deny rules), `tests/test_phancong.py` (assignment) and `tests/test_sandbox_docker.py` (Docker backend). Run again on 11 December on Windows with Python 3.12, all 110 passed. One of them, `test_plan_without_assignment_is_byte_identical`, depends on the Python path and was the one failure of the first review.

```powershell
$env:PYTHONUTF8 = '1'
py -m unittest tests.test_sonap tests.test_chanmod tests.test_phancong tests.test_sandbox_docker
```

**Not checked:**

- The automated tests of the Docker backend use a fake SSH runner and a fake key. One real run on a Docker server, on 10 December 2026, was used to edit this README; one run is not a validation of the backend.
- The clone-history workflow was read from its YAML and has not run.
- The wheel was not compared with a remote release by signature or checksum.
- A single real Claude CLI call on a two-line fixture diff was reported by the review (pass); it was not repeated for this README, and the real-provider path is otherwise unvalidated.
- The full test suite of the repository was not run; no claim is made about it.

<!-- muc: docs -->
## Documentation

- [Current architecture](architecture/README.en.md) · [Development roadmap](roadmap/README.en.md) · [Full documentation index](README.md)
- [Getting started](GETTING-STARTED.en.md) — installation, first task, troubleshooting, upgrades, and removal.
- [Changelog](CHANGELOG.en.md) — release history.
- [Evaluation and verification index](evaluation/README.en.md) — evaluation reports and reviews.
- [Vietnamese README](OVERVIEW.vi.md) — this README in Vietnamese.
- [English first-task template](../examples/hello-onecrew.template.json) — schema-v2 sample with a content check; fill its provenance before proposing it.
- [Core and package boundaries](v2-core.en.md) — detailed reference.
- [Tracking guide](obs2/user-guide/TASK-LIST.en.md) — detailed UI guide, written for dev28; the page layout changed in dev33.
- [Historical architecture](HISTORY.en.md) — earlier v1 workflows. Checkout-only `job`/`work`/`delivery` commands are not the installed v2 quickstart.

<!-- muc: feedback -->
## Feedback and contributions

Useful contributions include reproducible bugs, clearer onboarding, platform validation, and focused fixes with counterexamples.

Before starting a substantial change, check the [open issues](https://github.com/tamnguyendev/one-crew/issues) for related work. For a bug, include the installed version, OS, exact command or UI action, expected and actual behavior, and a minimal reproduction. Distinguish a simulated test from a real assistant session.

Do not post credentials, private source, raw ledgers, or full assistant transcripts. Inspect diagnostic bundles before sharing, even when redaction has run. For a code change, describe the affected behavior and run relevant checks; unrelated full-suite runs are not evidence for the specific bug.

**License status:** no license file is included in this repository snapshot. Licensing terms need to be clarified by the maintainer; this README does not declare an open-source license.
