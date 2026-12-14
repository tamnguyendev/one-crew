# OneCrew

**Give AI a clear scope. Track the work. Check the result before accepting it.**

OneCrew is a local workflow tool for people who delegate work to AI assistants. It adds work contracts, verification records, project knowledge, and a progress dashboard to Claude Code, so you can see what was agreed, what was checked, and what needs your decision.

[Get started](docs/GETTING-STARTED.en.md) · [Releases](https://github.com/tamnguyendev/one-crew/releases) · [Report an issue](https://github.com/tamnguyendev/one-crew/issues) · [Limitations](#current-limitations)

> **Beta:** this README describes **`2.5.0.dev41`**, tested on Windows. The [getting-started guide](docs/GETTING-STARTED.en.md) installs the published `2.5.0.dev41` release. The separate `2.5.0.dev28+mrr.4` release adds experimental multi-repository reading; it does **not** include the later changes (the dev28 tracking list, the dev30 user-level hook, the dev31 background tracking and shared-resource leases, the dev33 session observation and new tracking page, or the [dev34 changes below](#whats-new-in-250dev34)). Choose a release explicitly rather than installing from `main`.

## See it in action

The local tracking page, captured from an invented sample ledger.

![Animation: choosing "Fix the login error" in the work list opens the job, then the diff of login.py is unfolded](docs/images/open-job-deep-view.gif)

- **See what waits for you:** the work list counts the tasks that need you and shows which agent jobs are running or finished.
- **Look behind "done":** the page can show a job split among several workers: who was given which file, the recorded diff, the merge and the QA verdict.
- **Not automatic yet:** OneCrew assigning and merging that work by itself is still being built; today the page shows what was recorded.
- **Read-only:** looking at the page approves nothing and does not start or stop a worker.

![Work list of the tracking page: two tasks need you, four agent jobs and three sub-agents of a lead session](docs/images/jobs-tab.png)

![Job page of "Fix the login error": QA passed, two Claude workers were assigned a file each, and the diff of login.py is open](docs/images/job-deep-view.png)

## Why OneCrew?

When an AI says “I'm working on it” or “done,” you still need to know:

- What did we agree to build, and what changed since then?
- What is running, waiting for a check, or waiting for me?
- Which output was checked, by what method, and against which version?
- What failed, what was fixed, and what still needs verification?
- What context and lessons can the next task reuse?

OneCrew records these as plans, events, and evidence in a local ledger. Its dashboard reads those records so you can follow a task beyond a chat summary.

Use it when a task needs explicit scope, checkable outputs, or a handoff you can inspect later. For a one-off question with no work to track, the setup may be unnecessary. OneCrew works alongside your assistant; it does not replace the assistant or automatically turn every chat or subagent into a tracked task.

## What you can do

These capabilities are included in dev41. Their availability does not mean every host, provider, or workflow has been tested end to end.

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
| **Keep acceptance explicit** | Owner commands separate approval and final acceptance from AI execution and checking. They are refused when detected inside an AI session. |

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

The owner approves the work, the assistant implements it, and configured command checks or reviewers produce evidence. Routine work inside the grant does not require a new approval for each edit. A material change outside that grant needs a new decision.

This workflow also fits documentation and source-analysis tasks: define the expected output and choose an appropriate check. The quickstart uses a small documentation task so you can learn the workflow before applying it to production code.

## Start here

**Requirements:** Windows 10/11, PowerShell 5.1+, Python 3.10+, Git 2.40+, and a working Claude Code CLI login. The project must be a Git repository with at least one commit. Linux and macOS are not verified by this guide.

The [English getting-started guide](docs/GETTING-STARTED.en.md) walks through downloading a verified wheel, installing it into a separate venv, connecting a disposable project, completing a first task, and opening the dashboard.

**Follow that guide from step 1** for a first trial. It is written for the `2.5.0.dev41` release and installs that wheel, including the changes listed under [What's new in 2.5.0.dev41](#whats-new-in-250dev41). At the end, you will have a greeting file checked by a command, a recorded result, and a task visible in the dashboard. The demo does not claim to validate a real-model reviewer or every hook path.

**Already using OneCrew?** Do not replace a shared runtime while tasks are active. Read [upgrading an existing project](docs/GETTING-STARTED.en.md#upgrading-an-existing-project) first. Successful installation does not prove existing plans and consumers can safely switch runtimes.

## What the dashboard tells you

With the variables from the getting-started guide:

```powershell
& $OneCrew --project $Project --state-root $State track open
```

The local viewer helps answer **what is happening, what changed, what was checked, and who needs to act next**. It shows recorded tasks, not every Claude conversation on your machine. A connected page means it can read its data source; it does not mean the work has passed verification. A passing check made on older code is shown as needing a recheck and is not counted; a check that timed out is shown as inconclusive, with the reason.

The page is read-only. Where a validated owner command is available, you can copy it and run it in your own terminal. Opening evidence is not approval; closing the page does not stop a worker. Missing evidence or timing data means unknown, not zero work or success.

With [session observation](#session-observation-optional) turned on, the sessions page lays out the recorded steps of the main session, its sub-agents and background commands on one timeline:

![Claude sessions page: step counts and a timeline with lanes for the main session, three sub-agents and a background command](docs/images/sessions-subagents.png)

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

## Release and integration status

| Area | Status |
|---|---|
| Contracts, wiki/context, verification, findings, diagnostics, and tracking UI | Included in the **dev41 beta** described here. |
| Standing plans and delegation reminders, three roles, session hand-over summaries, a fixed address for the tracking page, sub-task role labels and short names | **Included since 2.5.0.dev34.** See [What's new in 2.5.0.dev34](#whats-new-in-250dev34), the [changelog](docs/CHANGELOG.en.md) and [current limitations](#current-limitations). |
| Reading multiple repositories in one task (MR-R) | **Separate experimental release:** [dev28-mrr.4](https://github.com/tamnguyendev/one-crew/releases/tag/v2.5.0.dev28-mrr.4). Read-only source use, not arbitrary multi-repo editing; its release notes report no real-model trial. |
| Claude Code plugin (CP-1) | Separate from the Python wheel. Do not assume installing this release installs a marketplace plugin. |
| Background-work tracking, one review per request, shared-resource leases, skill delivery | **Included in dev31.** Optional hook events (`hook install --print --background`) let the dashboard show subagents and background commands the host reports; a check request is reviewed and charged once; heavy resources you declare are held across sessions, plans, and ledgers on the machine; an approved, pinned skill can be delivered to a native worker. `onecrew track background` lists the observed subagents and background commands (read-only). Known limits: the [dev31 release notes](https://github.com/tamnguyendev/one-crew/releases/tag/v2.5.0.dev31), issues [#55](https://github.com/tamnguyendev/one-crew/issues/55), [#32](https://github.com/tamnguyendev/one-crew/issues/32). Roadmap work parked on 2026-11-23 (closed as not planned): [#36](https://github.com/tamnguyendev/one-crew/issues/36), [#41](https://github.com/tamnguyendev/one-crew/issues/41). |
| User-level hook coverage and shell-parser hardening | **Included since dev30.** Optional `onecrew hook user install` makes every Claude Code session on the machine, subagents included, ask the plan of the project it writes in; git commands that discard uncommitted work outside the owned scope are refused. Check it with `onecrew hook user status`; remove it with `onecrew hook user uninstall` (owner commands). Known limits: the [dev30 release notes](https://github.com/tamnguyendev/one-crew/releases/tag/v2.5.0.dev30), [issue #25](https://github.com/tamnguyendev/one-crew/issues/25), [issue #12](https://github.com/tamnguyendev/one-crew/issues/12). |
| Other assistant hosts and providers | Support depends on the adapter and workflow. Claude Code hook behavior is not a guarantee of equivalent protection in another host. |

For version-specific evidence and limitations, use the [release notes](https://github.com/tamnguyendev/one-crew/releases), not a feature name or passing test count alone.

## What's new in 2.5.0.dev41

- **Sandbox key stored once:** `sandbox run` keeps the sandbox Claude key in Windows Credential Manager and asks again only when needed; `sandbox key show|new|forget` manages it.
- **A sandbox run is read to the end:** later lead turns are no longer lost, and messages the app puts into a chat are not recorded as your words.
- **Approval from chat:** an AI session may run the single command `onecrew owner approve` with your words; the app asks you with its Allow box. Run `onecrew init` again to add the ask rule.
- **What a sandbox run said:** delegations, role reports and closing words are recorded with secrets masked and shown on the plan page.
- **Known limits:** The hook reads commands as text. Approval from chat is not a security boundary: a session that deliberately works around the hook can still record an approval. Projects initialised before this release must run `onecrew init` again; until then they have no Allow box. Any program running under your Windows account, including an AI session, can read the stored sandbox key. Secret masking catches known forms only; treat a recorded conversation as sensitive.

## What's new in 2.5.0.dev40

- **Claude memory in worktrees:** in a git worktree the hook lets an AI session write the memory folder Claude Code really uses (named after the main checkout), not the one named after the worktree; long paths and `CLAUDE_CONFIG_DIR` are handled as Claude Code does.
- **A record of each memory write:** each Write or Edit of the project's Claude memory leaves a hook record with a short excerpt; a shell command writing the memory is refused in enforce mode and recorded in log mode.
- **Memory reminder:** a session opened under a contract is told that memory is a note, not an approval, and sees the memory files changed since the previous session.
- **Upgrade script:** `scripts/upgrade-onecrew.ps1 -Apply` no longer rolls back on a machine whose Claude settings lack the deny rules that `hook user install` added in 2.5.0.dev39; it now accepts exactly the rules the new runtime declares.
- **Known limits:** memory written outside a contracted session, by a script, or by Claude Code itself leaves no record; plans exported before this release still treat the worktree-named memory folder as a scratch place until they are exported again.

## What's new in 2.5.0.dev39

- **Observation import that no longer stalls:** importing session observations stops at a time limit between batches and picks up the rest on the next run, without losing a line; `onecrew doctor` reports the observation backlog; the Sessions and overview pages stay fast while the tracking page is left open, and an old question of a replaced revision or a finished task no longer counts as needing you.
- **Deny rules for your Claude settings and extensions:** AI sessions can no longer edit your Claude settings, plugins or dev-mods folders; `onecrew hook user install` adds those deny rules, and OneCrew's existing path deny rules now take effect even without a contract. Reading stays allowed.
- **Assignment, part one:** OneCrew drafts a guide and a role list for you to approve, then `onecrew sandbox run` runs the lead in a sandbox and the task page shows each role change and sub-agent call.
- **Docker sandbox backend:** with `--backend docker` the lead runs in a Docker container on a server you choose, without root and with network only through an allow-list proxy; you type the Claude key in your own PowerShell window.
- **Clone history:** a daily workflow keeps the repository's clone counts (`docs/clone-traffic.md`).
- **Known limits:** Claude sessions started outside OneCrew's sandbox run still run without a sandbox; OneCrew's hook does not run inside the container, so a write outside the contract's files is caught only by the final check; while a Docker run is going, anyone with root or Docker access on that server can read the Claude key, so revoke it after each run.

## What's new in 2.5.0.dev38

- **Agent exchange records:** with session observation on, the hook records what agents say to each other (hand-overs, replies, messages) in the ledger, with secrets masked and each text cut to a bounded length; the Sessions page shows them in an Exchanges panel.
- **One shared gate for exchange records:** every writer, the hook and the parts runner alike, checks, masks, cuts and records exchange records through the same gate.
- **Advisor and approved revisions:** the advisor no longer reports a missing source for your words on a revision you approved, and it compares a new revision with the last one you approved.
- **Multi-session runs, first step:** a contract can record how the work is carried out; an adapter declares what it supports and is refused anything it did not declare; `onecrew parts run|show|recover` runs the parts of an approved plan as parallel Claude sessions under one lead, and settles a run whose controller crashed.
- **Tracking pages for multi-session work:** the task page shows the runs of a plan and each part's own exchange, the work list groups part tasks by run, the overview has a card for plans with runs, and a plan under contract shows its parties (who gave work to whom) and a screen for each review, in English too; the ledger records each part's title, its tokens, and why a run stopped.
- **README pictures:** the README shows the tracking page with pictures and short animations captured from an invented sample ledger, and says plainly that automatic assigning and merging of work is still being built.
- **Known limit:** the parts runner starts each Claude session (`claude -p`) under your account with file edits and Bash allowed without prompts, and there is no sandbox yet; run it only on a project you are ready to let it change.

## What's new in 2.5.0.dev37

- **English and Vietnamese tracking pages (#65):** the tracking pages can be read in English or in Vietnamese (`lang=en` or `lang=vi`); what people wrote is shown as written.
- **Approval only for real decisions (#66):** a contract may declare `owner_gate`, so minor amendments are recorded without waiting for you and internal work is confirmed together on one page; without it every amendment and acceptance waits as before.
- **Temp-folder test ledger (#67):** running OneCrew's own tests now keeps the ledgers they create in the temporary folder.
- **Owner-granted model list (#68):** a contract may list the allowed `models`; a reviewer, advisor or sub-task using a model outside the list is refused before it is called.
- **Worker job page (#69):** the task detail page shows the files each step produced with their before and after fingerprints and a bounded diff, which version each check looked at, the shared budget, and the model that was granted and the one observed.
- **Unregistered-worktree session recording (#70):** with session observation on, a session working in an unregistered worktree that holds an active plan is now recorded.
- **Sessions and sub-agents (#71):** reading a file no longer attaches a session to a task, and the work tab lists the sub-agents of the lead sessions.
- **Approved vs machine-recorded revision (#72):** the approval shown is the one you gave, a machine-recorded revision is named separately, and acceptance is refused while a recorded change has not been shown to you.
- **English default and language switch (#73):** the tracking pages are in English unless you choose otherwise, with an "English · Tiếng Việt" switch the browser remembers; `onecrew init --lang en|vi` saves the choice.

## What's new in 2.5.0.dev36

- **NANGMAY:** one script, `scripts/upgrade-onecrew.ps1`, installs or upgrades OneCrew on another machine; it only says what it would do until you add `-Apply`, and `-Rollback -Apply` puts the last upgrade back.
- **BAOVETEST:** a failed git read no longer counts as "this project has no tests to protect": `plan lint` warns, and the hook refuses to change files that look like tests until the list can be read again.
- **TRANGCV:** the task page shows what each worker did, names a worker that failed or whose result is unknown in its headline, and shows what a review concluded.
- **CLIPIN:** `codex-cli 0.171.0`, Claude Code `2.1.331` and `kiro-cli 3.5.0` are accepted, each with an evidence file from a real run; other versions are still refused.
- **A1A2:** two test fixes: the packaging check accepts a dev build of any line, and a new test shows that one `plan lint` run reports both of the new test warnings.

## What's new in 2.5.0.dev35

- **QLMAU:** every prompt template carries a name and a version; `onecrew mau list` shows them, `onecrew mau lint` checks them, and a delegation reminder says which template version it used.
- **TACHPHIEN:** when a session has grown large, has sat past the cache lifetime or its plan reaches a new stage, you are reminded to open a new session; it never blocks.
- **SQD:** `onecrew decision add|list|show` keeps the owner's decisions per repository, a new session lists the ones in force, and a standing plan's delegation that names none gets one reminder.
- **LINTTEST:** `plan lint` warns when a contract covers tests that already exist, and the hook refuses to change them unless the contract grants `edit_tests`.
- **VER60B:** the checker template measures the tests already failing on the base tree in the same run (`--base`), and `plan lint` points out a checker that names a saved baseline file.
- **TRANGGOP:** `onecrew track open --so <state root>` shows other ledgers of the machine on the same tracking page, all read-only.
- **GOIVAI:** the six role templates ship with the package, so an installed copy lists them; a project's `docs/vai3` overrides a template of the same name.
- **BANXUAT:** ending a plan rewrites the plan file the hook reads, `onecrew doctor` reports one that still holds a repository after the ledger ended it, and an expired one of an ended plan no longer locks the repository.

## What's new in 2.5.0.dev34

### Standing plans for a coordinator session

A contract may set `"standing": true` for a long-running coordinator session. A standing plan expires at the owner's approval plus `budget.time` minutes (at most 20 days), and a re-export never extends that. Its Stop hook neither blocks nor writes a violation line per turn. Edits and commands are still judged as under a plain plan; once it has expired in enforce mode, they are blocked until the owner approves again. `plan present` and `owner approve --human` state that the plan is standing. A plain plan keeps the 24-hour expiry and the Stop block.

`onecrew init --remind on` adds a separate PreToolUse entry, `hook remind`. Under a standing plan, it records a `reminded` line when a delegation (Agent, Task, SendMessage, start_session, send_message) lacks an item of the owner's template `<state-root>/plans/mau-giao-viec.md`. It also tells Claude which items are missing. It only reminds and never blocks, and the reminder arrives after the tool has run. `init --remind off` removes the entry. `init --remind on` writes the template when it is missing, one item per line as `- name: keyword, keyword`; matching is by keyword only, so it shows that a heading is present, not that what follows is right.

The owner's way out is `onecrew owner enforce <plan> --mode log`. Deleting the project's hook block is not a way out: the user-scope hook still finds the plan through its copy in the state root. Details: [docs/RESUMING-WORK.en.md](docs/RESUMING-WORK.en.md), section 8.

### A fixed address for the tracking page

A ledger may choose its own port in a `tracking.json` file placed directly in the state root, for example `{"port": 9692}`.

- With that file, `onecrew track open` and `track serve` always use `http://127.0.0.1:<port>/`, so one bookmark keeps working. A server on a fixed port does not stop when nobody is viewing; it stays until `onecrew track stop` for that ledger or a shutdown.
- Without the file, a free port is used as before and the server stops after 30 minutes without a viewer.
- `--port N` always overrides the file; `--port 0` always takes a free port.
- If the port is busy: when this ledger's own tracking server holds it, that address is reused; when anything else holds it, the command reports the port and stops without opening another one. Change the port in `tracking.json` or stop the other program.
- A malformed `tracking.json` (not `{"port": N}` with N from 1 to 65535) is an error. A file without `port` is accepted only when it has one of the keys of the next section.
- The page is served to this machine only (127.0.0.1).
- `onecrew track status` shows whether this ledger's server can be reused; `track open --no-browser` only prints the URL.

### One page over several ledgers

`onecrew track open --so <state root>` (and `track serve`; repeat `--so` for each ledger) or `"so"` in `tracking.json` shows other ledgers of this machine on the same page. Every ledger is opened read-only.

- One task list with a ledger label on each row and a switch to filter by ledger; plans from older OneCrew versions are marked "kiểu cũ".
- The Claude sessions view (`#phien`) holds the open tasks (not accepted, not closed, older-style plans left out), session cards, the lanes of the latest session and the stream of hand-overs.
- `"de_xuat_tu": "<markdown file>"` shows that file's bullets as proposals waiting for you; the file is only read.
- `"phien_claude_thu_muc": [...]` lists the Claude transcript folders the page may read for session names, hand-over details and the `BƯỚC: …` lines agents write before a step. Those lines are shown as unverified and count for nothing. No folder is read unless listed; text is masked by pattern, which is not a guarantee.
- Without `--so` and these keys the page is unchanged.

Details: [docs/multi-ledger-dashboard.en.md](docs/multi-ledger-dashboard.en.md).

### Three roles: owner, exchange session, coordinator

The "3 vai" model separates talking with the owner from coordinating the work. Under a standing plan, words the owner types straight into the coordinator session get a reminder to log them and tell the exchange session; it never blocks, and its `reminded` line (rule `owner_prompt`) does not contain the typed words. The reminder comes from the `hook prompt` entry that `onecrew init` already writes (no `--remind on` needed). Text that starts with an app wrapper (another session's message, a system notice) is not reminded. Edit the reminder text in `<state-root>/plans/mau-loi-chu.md`; an empty file turns it off. The older budget keyword reminder (`prompt_keywords`) now follows the same source rule on every plan, standing or not. See the [English role templates](docs/guides/README.en.md#session-roles) or the [project templates](docs/vai3/); details in [docs/GETTING-STARTED.en.md](docs/GETTING-STARTED.en.md) and section 9 of [docs/RESUMING-WORK.en.md](docs/RESUMING-WORK.en.md).

### Role labels and short names for sub-tasks

A sub-task of an internal plan may carry a role label (`"role": "backend"`) and a short name for people (`"title"`, one line, at most 80 characters). Both are for display on the tracking page and change nothing about how the sub-task is run or checked. The page shows them in a "Danh sách task" block with status words and a one-line summary taken from ledger figures only; each row opens on the whole goal. Without `"title"`, the page names the sub-task itself: the short opening of its goal when that is readable, otherwise a name built from its work that starts with the action (folder read, number of files, file written). The task detail's table of sub-tasks uses the same names. An optional role table (`roles` in the file given to `onecrew engine revise`) only reports sub-tasks that write outside their role's area; it never blocks. See [docs/subtask-role-labels.en.md](docs/subtask-role-labels.en.md).

### Session observation (optional)

`onecrew hook user install --observe` (an owner command) records, for sessions that run inside a registered project or in the worktree of a running plan (new in dev37), the owner's typed words (filtered), the questions the AI asks, background command names, paths of files written outside the project, and start and end times; it does not record file contents or command output. Every such row is labelled unverified. Observation exists since dev33; new in dev34, a hand-over keeps one masked summary line (at most 160 characters, never the prompt or message), and a session bound to its own project stays bound when it reads or runs commands in another one. `onecrew hook sessions` lists the local session bindings, including unbound sessions. It is not a security boundary.

### Closing old plans

`onecrew owner close <plan> --reference "…"` (an owner command; `--dry-run` writes nothing) closes a proposed, approved or stopped plan without deleting anything, and the hooks stop holding the repository to it. See [docs/closing-tasks.en.md](docs/closing-tasks.en.md).

## Current limitations

- **Hooks are not a security boundary.** They cover supported operations in connected sessions. External processes, sessions outside the configured project, and shell forms the parser does not understand may escape that coverage. Do not use this beta to contain untrusted code.
- **Installation is not enforcement.** `doctor` checks configuration; a proposed plan is not an enforced plan. Verify hook behavior in a disposable project before relying on it.
- **Reminders are not enforcement.** The owner-words reminder relies on how the app wraps text today: words placed after a wrapper in the same turn are not reminded, and a format change may cause extra reminders. A reminder does not guarantee that Claude follows it. The coordinator "self-work" switch is written text only. Role labels and the role table do not change permissions. An installed user-level hook changes only when the owner installs the new version.
- **Tracking is based on recorded events.** OneCrew does not expose hidden model reasoning or automatically capture every subagent action, token, or tool call.
- **Budgets depend on the execution path.** Contract `max_calls` applies to calls managed by OneCrew; it does not meter every call made by a Claude Code session under hooks.
- **Checks have a cost.** Repository snapshots and environment checks can be expensive on large trees. This beta does not guarantee shorter development time or complete test coverage.
- **Provider validation is limited.** Mechanical checks and fixtures do not prove a real-provider workflow. Check the evidence for the release and adapter you use.
- **Language coverage is incomplete.** This README and the getting-started guide are in English. The tracking pages open in English; the "English · Tiếng Việt" switch at the top of each page changes the language and the browser remembers it, and `lang=en` or `lang=vi` in the address always wins. What people or other programs wrote (task titles, goals, your questions, checker output, reviewer text) is shown as written, and the command line stays Vietnamese. Setting `ONECREW_LANG=en` does not translate the whole product.

The [known-issues list](docs/obs2/user-guide/KNOWN-ISSUES.en.md) contains additional version-specific details.

## Documentation

- [Current architecture](docs/architecture/README.en.md) · [Development roadmap](docs/roadmap/README.en.md) · [Full documentation index](docs/README.md)
- [Getting started](docs/GETTING-STARTED.en.md) — installation, first task, troubleshooting, upgrades, and removal.
- [Changelog](docs/CHANGELOG.en.md) — release history.
- [English first-task template](examples/hello-onecrew.template.json) — schema-v2 sample with a content check; fill its provenance before proposing it.
- [Core and package boundaries](docs/v2-core.en.md) — detailed reference.
- [Tracking guide](docs/obs2/user-guide/TASK-LIST.en.md) — detailed UI guide, written for dev28; the page layout changed in dev33.
- [Historical architecture](docs/HISTORY.en.md) — earlier v1 workflows. Checkout-only `job`/`work`/`delivery` commands are not the installed v2 quickstart.

## Feedback and contributions

Useful contributions include reproducible bugs, clearer onboarding, platform validation, and focused fixes with counterexamples.

Before starting a substantial change, check the [open issues](https://github.com/tamnguyendev/one-crew/issues) for related work. For a bug, include the installed version, OS, exact command or UI action, expected and actual behavior, and a minimal reproduction. Distinguish a simulated test from a real assistant session.

Do not post credentials, private source, raw ledgers, or full assistant transcripts. Inspect diagnostic bundles before sharing, even when redaction has run. For a code change, describe the affected behavior and run relevant checks; unrelated full-suite runs are not evidence for the specific bug.

**License status:** no license file is included in this repository snapshot. Licensing terms need to be clarified by the maintainer; this README does not declare an open-source license.
