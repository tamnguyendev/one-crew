# OneCrew

**Claude Code says "done". OneCrew makes it show you.**

[Tiếng Việt](README.vi.md)

<!-- muc: what -->
## What is OneCrew?

OneCrew is a local tool that makes Claude Code agree a plan with you before it works.
You agree on a short plan: which files it may change and how the result is checked.
While the plan is enforced in a Claude Code session with the OneCrew hook, edits outside it are blocked.
You can accept the work only after its checks passed.
This is a beta, version `2.5.0.dev45`, and it runs on Windows only.

<!-- muc: demo -->
## See it stop a bad edit

![Claude Code asks to edit a file the plan does not list, and OneCrew refuses with a message that names the rule](docs/images/benefit-blocked.png)

The text is real output from a sample project with invented files.
The check ran on a hand-built plan in memory, not through the full approval chain.

<!-- muc: gets -->
## What you get

- **Edits stay inside the plan.** In a Claude Code session with the OneCrew hook and an enforced plan, an edit outside the approved files is blocked and logged. Limit: only such sessions, and shell commands are read as text, so it is not a security sandbox.
- **"Done" means checked.** You can accept only when every check passed on exactly that version of the work. A later change needs a new check. With Python tests in a workflow plan, deleting or weakening a test also fails. Limit: only Python tests, that plan kind, visible changes.
- **You approve, the AI does not.** Claude cannot approve or accept on its own. Approval in chat works only with the words you type and the app's Allow box. Acceptance stays in your own terminal. Limit: OneCrew's own steps only; it stops slips, not someone working around it.
- **Scope changes are visible.** A few small changes, such as rewording a review question or adding a risk note, are only recorded. Any other change needs your approval again, and every earlier version of the plan is kept. Limit: it tracks the plan, not your chat.
- **One page for "what needs me?".** A local read-only page lists what waits for you, what was checked and what changed. Limit: it shows only what OneCrew recorded, not every chat, and a missing number means unknown, not zero.
- **Pick up where you left off.** When you ask with `continue`, a new session gets the request, decisions, open questions and missing evidence. Limit: it does not reconnect an old chat by itself.
- **Work by role.** A plan can name roles. A Claude Code lead can give roles' work to sub-agents, and your switch can block acceptance if records show edits but no hand-off. Limit: needs session recording; records can be forged and do not prove who did the work; the switch is off by default.
- **Roles stay fixed.** When a model fails or runs out of quota, OneCrew only switches to another model that the same role lists, never to a different role; if none is left it reports to the coordinator. Limit: a new role needs a plan change that you approve.
- **The lead coordinates, cheap helpers work.** In a plan with roles, the lead has no file-editing tools: it runs `onecrew` commands, and helpers write and test. Claude Code's built-in helpers read only, on a cheaper model. Limit: set up by `onecrew init --lead-agent`; the delegation and context-size nudges are reminders unless you switch blocking on.
- **One self-run round in a Docker sandbox.** `onecrew auto run <PLAN>` lets one lead work on a plan you approved inside a Docker sandbox: one round, at most 8 hours and 50 USD. It brings back one local commit and checks the milestones in order, up to the first one that is yours. Limit: needs a Docker server over ssh and your Claude key; you start it from your own terminal; nothing is pushed; a plan whose `auto` block is unsafe is refused.
- **Patches in the wrong form are put right.** A helper's patch that is wrong only in form is fixed before it is checked, and the helper is asked once more if it still cannot be used. Limit: changed lines are never rewritten, and a refusal for scope, path, binary, link or file mode is final.
- **Your steps are rehearsed first.** A plan can list each step you will run; the machine rehearses it with the same tool before your turn. Limit: `plan lint` only warns about a missing or weak rehearsal, and a new plan is refused only if you switch that on.
- **The advisor's agreement or disagreement is shown.** The approval card shows one short line when the advisor agrees, and starts with `BẤT ĐỒNG` (disagreement) when the advisor raises again a gap the lead declined. Limit: it shows the advisor's written review, not whether the advisor is right.

![Animation: the local page lists two tasks that need you, shows a question waiting for your answer, then the Claude sessions and their sub-agents](docs/images/tracking-page.gif)

<!-- muc: how -->
## How a task goes

1. You and Claude agree a plan: the files it may change and how the result is checked.
2. You approve the plan. Claude cannot approve for you.
3. Claude works. With the OneCrew hook and an enforced plan, edits outside it are blocked.
4. OneCrew runs the checks. If one fails, Claude can repair the work and check again.
5. You look at the result and accept it or not.

<!-- muc: when -->
## When to use it

- Use it when Claude Code does work that you want to review before you rely on it.
- Use it when you want the checks to pass before you accept a result.
- Skip it for a one-off question.
- Skip it if you do not use Claude Code.

<!-- muc: install -->
## Install

You need Windows 10/11, PowerShell 5.1+, Python 3.10+, Git 2.40+ and a logged-in Claude Code CLI.

Download `upgrade-onecrew.ps1` and `hello-onecrew.template.json` from the
[dev45 release](https://github.com/tamnguyendev/one-crew/releases/tag/v2.5.0.dev45).
In your own PowerShell terminal, not inside an AI session, run these two commands. The first is a dry run that changes nothing. The second applies it:

```powershell
powershell -ExecutionPolicy Bypass -File .\upgrade-onecrew.ps1
powershell -ExecutionPolicy Bypass -File .\upgrade-onecrew.ps1 -Apply
```

The [getting-started guide](docs/GETTING-STARTED.en.md) explains what changes on your machine and how to undo it.

<!-- muc: try -->
## Try one small task

Make a throwaway Git project. Claude writes one greeting file, OneCrew checks it, and you accept it.
The guide walks you through each step: [Getting started](docs/GETTING-STARTED.en.md).

<!-- muc: also -->
## Also included

- **Project notes that stay with the code.** The `init` command gives your repository a `docs/wiki` folder with a few starter pages for notes about the project. Limit: it never overwrites existing files, and the pages hold no knowledge until you add some.
- **Several tasks at once.** A plan can split the work and run unattended sessions in parallel, each in its own worktree. Your project is updated only if all parts and the combined check pass and it is clean and unchanged. Limit: it needs setup first, and each session decides its own edits.

<a id="current-limitations"></a>
<a id="release-and-integration-status"></a>
<!-- muc: limits -->
## Limits

- Beta: `2.5.0.dev45` can still change.
- Works with Claude Code only, and on Windows only.
- Not a security boundary: the hook covers the operations it understands in connected Claude Code sessions, and a session that deliberately works around it can escape.
- A check is only as good as the check you agreed on.
- The self-run (`onecrew auto run`) is experimental: one round, started only from your own terminal, never pushes, and an unfinished or stopped round can still leave a local commit to check. The OneCrew hook does not run inside the container, and Docker is not a security sandbox.
- Reminders to delegate or to hand over stay reminders unless you switch blocking on.
- Read the [full list of limitations](docs/OVERVIEW.en.md#current-limitations).

<!-- Release rule: each release updates the version in the first section, the Install link and the "Latest release" line, and rewrites the "What you get" and "Limits" sections for what is new; its full notes go to docs/CHANGELOG.en.md. -->
<!-- muc: more -->
## Read more

- Latest release: **2.5.0.dev45**, see the [changelog](docs/CHANGELOG.en.md) for what is new.
- [Overview](docs/OVERVIEW.en.md): why OneCrew, features, commands, what was and was not checked.
- [Report an issue](https://github.com/tamnguyendev/one-crew/issues) and [All releases](https://github.com/tamnguyendev/one-crew/releases)
- [README tiếng Việt](README.vi.md)
