<h1 align="center">OneCrew: plan approval and verified "done" for Claude Code</h1>

<p align="center">
  <img src="https://img.shields.io/badge/status-beta-orange?style=flat" alt="beta">
  <img src="https://img.shields.io/badge/version-2.5.0.dev51-blue?style=flat" alt="2.5.0.dev51">
  <img src="https://img.shields.io/badge/platform-Windows%20only-4493F8?style=flat" alt="Windows only">
  <img src="https://img.shields.io/badge/python-3.10%2B-3776AB?style=flat" alt="Python 3.10+">
</p>

<p align="center"><sub><b>English</b> · <a href="README.vi.md">Tiếng Việt</a></sub></p>

<!-- muc: what -->
<h3 align="center">Claude Code says "done". OneCrew makes it show you.</h3>

<p align="center">
You and Claude Code agree on a short plan: which files it may change and how the result is checked.<br>
OneCrew runs the checks, and you decide whether to accept the work.
</p>

<p align="center">
  <a href="#install"><b>Install</b></a> &nbsp;·&nbsp; <a href="#try"><b>Try a small task</b></a> &nbsp;·&nbsp; <a href="#limits"><b>Read the limits</b></a>
</p>

<!-- muc: demo -->
<p align="center">
  <img src="docs/images/readme-hero.en.png" alt="The local OneCrew page: the tasks that need you and one task waiting for your approval, checker not run yet" width="100%">
</p>
<p align="center"><sub>The local tracking page, showing an invented sample project.</sub></p>

## Why OneCrew

- **You decide, not the AI.** Claude cannot approve its own plan or accept its own work. Some later plan changes can be recorded without asking you ([when](docs/features.md#what-you-get)).
- **"Done" comes with a check.** You accept the exact version that passed. Change it, and it needs a new check, with [two exceptions](docs/features.md#what-you-get).
- **Another company's AI can review Claude's work.** Pick a Codex model, or a non-Claude model through Kiro, in the plan; that CLI must be installed.
- **You can look back.** Who approved, what was checked and the result are kept on your machine.

**Good for** work you want to check before you rely on it. **Skip it** for one-off questions and quick small fixes.

## What's new

- `2.5.0.dev51`: before you approve, the lead AI answers each point raised about the plan; where they still disagree, you choose.
- With task threads on (off by default), Slack keeps one thread per task, with fewer and clearer messages.
- You can turn on replies (off by default): what you type in a task's thread is kept as a note for that task's lead (delivery to a working session has not been tried). A reply is never an approval.
- Previous release: tokens and estimated USD per task on the local page (main session only; needs session recording), and lookup cards that keep what was studied.

[Release notes](https://github.com/tamnguyendev/one-crew/releases/tag/v2.5.0.dev51) · [Changelog](docs/CHANGELOG.en.md)

<!-- muc: gets -->
## What you get

The eight things that matter most in `2.5.0.dev51`:

### You approve the plan, the AI does not

You and Claude write down which files may change and how the result is checked. The approval is yours; the AI cannot give it for you. Some later changes can be recorded without asking you, depending on the plan.

[Walk through it →](docs/GETTING-STARTED.en.md#4-approve-work-and-check)

<a href="docs/images/readme-plan.en.svg"><img src="docs/images/readme-plan.en.svg" alt="Diagram of a plan: the files Claude may change, how the result is checked, and your approval" width="480"></a>
<br><sub>Illustration</sub>

### Stop edits outside the plan

With the hook connected and blocking turned on for the plan, an edit to an unlisted file is refused and logged. It is not a security sandbox.

[What it can block →](docs/OVERVIEW.en.md#current-limitations)

<a href="docs/images/readme-blocked.en.svg"><img src="docs/images/readme-blocked.en.svg" alt="Claude asks to edit a file the plan does not list, and OneCrew refuses with a message naming the rule" width="480"></a>
<br><sub>Drawn from OneCrew's own message text (in English), sample project</sub>

### "Done" means checked

You can accept only when every check passed on that version. A later change needs a new check, except in files Git ignores or paths the plan marked as not affecting the result.

[Details and limits →](docs/features.md#what-you-get)

<a href="docs/images/readme-checked.en.png"><img src="docs/images/readme-checked.en.png" alt="The steps of one task: approve, work, checker, independent review, you try it. The checker passed" width="480"></a>
<br><sub>A task that passed its check (the check was run, sample project)</sub>

### A Slack message when something needs you

Connect your own Slack app and OneCrew messages you when a task needs your approval, answer, trial or acceptance. You can also turn on one thread per task, and replies kept as notes for the AI (delivery to a working session has not been tried). All of it is off by default, your computer must be on, and nothing can be approved from Slack.

[How to connect Slack →](docs/SLACK.en.md)

<a href="docs/images/readme-slack.en.png"><img src="docs/images/readme-slack.en.png" alt="Sample Slack messages in Vietnamese: a task code, what waits for you (approve, answer, accept) and about how many minutes" width="480"></a>
<br><sub>Sample message: the line format of 2.5.0.dev51 with invented task codes, frame drawn. Slack messages are in Vietnamese only</sub>

### One page for "what needs me?"

A local, read-only page sorts tasks into three groups: needs you, AI at work, recently done. It knows only what OneCrew recorded, not every chat.

[About the page →](docs/OVERVIEW.en.md#what-the-dashboard-tells-you)

<a href="docs/images/readme-needs-you.en.png"><img src="docs/images/readme-needs-you.en.png" alt="Task list: three tasks waiting for you, none with the AI at work" width="300"></a>
<br><sub>Sample project, invented data</sub>

### See what Claude and its AI helpers did

Turn on session recording to see file reads, commands and helper calls on one timeline. It also keeps your prompts and AI messages on your machine; masking can miss secrets. The records are not verified.

[Session observation →](docs/OVERVIEW.en.md#session-observation-optional)

<a href="docs/images/readme-sessions.en.png"><img src="docs/images/readme-sessions.en.png" alt="Timeline with lanes for the main session, three AI helpers and a background command" width="480"></a>
<br><sub>Sample project, invented session data</sub>

### Split the work by role

A plan can say who does what, including helpers that run on Codex or Kiro. With a lead role set up (`onecrew engine-role apply`, then `onecrew init --lead-agent`), the lead AI has no file-editing tools and is told to hand code and test work to AI helpers.

[Roles and limits →](docs/features.md#what-you-get)

<a href="docs/images/readme-roles.en.svg"><img src="docs/images/readme-roles.en.svg" alt="Diagram: you approve, a lead coordinates, one helper writes code and another model reviews" width="480"></a>
<br><sub>Illustration</sub>

### Another AI can review it

Another AI can point out gaps in the plan before you approve it, and, when the plan has a review step, review the finished work. You can choose its model in the plan; a Codex or Kiro model needs that CLI installed. If it and the lead AI disagree about the plan, you choose. It can miss things and uses your quota. The plan and the code changes are sent to that AI's service.

[Reviewers →](docs/features.md#more)

<a href="docs/images/readme-review.en.svg"><img src="docs/images/readme-review.en.svg" alt="Diagram: another AI reads the plan before you approve and reviews the finished work" width="480"></a>
<br><sub>Illustration</sub>

### Also

- With the hook connected, you can approve in the chat: type your approval words as one message, then press Allow.
- With the hook connected and blocking on, common git commands that would discard uncommitted work outside the plan's files are blocked, and existing test files are protected unless the plan allows changes.
- See estimated tokens and USD per task (main session only; needs session recording). Accepting one task on its own can then start a paid cost review, up to 0.5 USD.
- One page can show several projects once you add their records with `--so`, in English or Vietnamese.

**[All features and limits →](docs/features.md)**

<a id="install"></a>
<!-- muc: install -->
## Install

You need Windows 10/11, PowerShell 5.1+, Python 3.10+, Git 2.40+ and a logged-in Claude Code CLI.

Download `upgrade-onecrew.ps1` and `hello-onecrew.template.json` from the
[dev51 release](https://github.com/tamnguyendev/one-crew/releases/tag/v2.5.0.dev51).
Run these in your own PowerShell terminal, not inside an AI session:

```powershell
powershell -ExecutionPolicy Bypass -File .\upgrade-onecrew.ps1
powershell -ExecutionPolicy Bypass -File .\upgrade-onecrew.ps1 -Apply
```

The first command only shows what would happen. The second installs OneCrew and adds its hook to your Claude Code user settings; it backs up the settings first. [How to undo it](docs/GETTING-STARTED.en.md#1-download-and-install).

<a id="try"></a>
<!-- muc: try -->
## Try one small task

Make a throwaway Git project. Claude writes one greeting file, OneCrew checks it, and you accept it.

1. Run `onecrew init` for the project, then open a new Claude Code session there.
2. Ask Claude to prepare the greeting plan. Read it: one file, one check.
3. Approve it in your own terminal and turn on blocking. Claude writes the file and runs the check.
4. Read the result, then accept it or not.

The exact commands are in [Getting started](docs/GETTING-STARTED.en.md).

<a id="current-limitations"></a>
<a id="release-and-integration-status"></a>
<a id="limits"></a>
<!-- muc: limits -->
## Limits

`2.5.0.dev51` is a beta and can still change. Know these before you rely on it:

- Works with Claude Code only, and on Windows only.
- Not a security boundary: the hook blocks only operations it understands, in connected sessions, and a session that deliberately works around it can escape.
- A check is only as good as the check you agreed on.
- Some test cases of OneCrew itself are still red on Windows, and for some the cause is not known yet.
- Some plan changes can be recorded without asking you: two AIs can agree on a weaker check or a looser review question, and you only see it afterwards.
- The allow rules that `onecrew init` adds are not a sandbox: what an allowed test command does is not checked, and it runs with the rights of your account.
- A reviewing AI is another service: the plan and the code changes are sent to it.
- Session recording keeps your prompts and AI messages on your machine; masking can miss secrets.
- With session recording on, accepting on its own one task that has token numbers of its own starts a paid cost review by default, up to 0.5 USD.
- The project record is not signed, so it does not prove that nobody changed it.
- Slack messages carry words from your tasks. A filter hides some sensitive text but can miss it, so do not connect a project with patient or other personal data.
- Replies from Slack: reading them was tried on a real Slack workspace; delivering one to a working Claude session has not been tried.

**[All limits of this release →](docs/features.md#limits)**

<!-- Release rule: each release updates the version and "What's new" in both READMEs, and the full feature and limit lines in docs/features*.md; full notes go to docs/CHANGELOG.en.md. -->
<!-- muc: more -->
## Read more

- [Overview](docs/OVERVIEW.en.md): why OneCrew, features, commands, what was and was not checked.
- [Report an issue](https://github.com/tamnguyendev/one-crew/issues) and [All releases](https://github.com/tamnguyendev/one-crew/releases)
