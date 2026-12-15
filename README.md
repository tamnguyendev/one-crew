# OneCrew

[Tiếng Việt](README.vi.md)

<!-- muc: what -->
## What is OneCrew?

OneCrew is a local tool for people who hand work to AI assistants such as Claude Code.
You agree on the scope first, the work is checked, and you decide whether to accept it.
It is a beta, `2.5.0.dev42`, tested on Windows.

<!-- muc: demo -->
## See it in action

![Animation: a contract opened from the work list: what needs you, the parties, milestones and checks, then the Claude sessions that worked on it](docs/images/open-job-deep-view.gif)

<!-- muc: install -->
## Install

You need Windows 10/11, PowerShell 5.1+, Python 3.10+, Git 2.40+ and a logged-in Claude Code CLI.

Download `upgrade-onecrew.ps1` and `hello-onecrew.template.json` from the
[dev42 release](https://github.com/tamnguyendev/one-crew/releases/tag/v2.5.0.dev42).
In your own PowerShell terminal, not inside an AI session, try it first, then apply:

```powershell
powershell -ExecutionPolicy Bypass -File .\upgrade-onecrew.ps1
powershell -ExecutionPolicy Bypass -File .\upgrade-onecrew.ps1 -Apply
```

The [getting-started guide](docs/GETTING-STARTED.en.md) explains what changes on your machine and how to undo it.

<!-- muc: task -->
## One example task

A small task: have Claude create one greeting file. First run sections 1 and 2 of the guide; they set
`$OneCrew`, `$Project` (a throwaway Git repository) and `$State`. You type the commands in your own terminal.

1. Connect the project: `& $OneCrew --project $Project --state-root $State init`
2. In a new Claude Code session opened in that project, give it the values and then the request from section 3 of the guide.
   Claude prepares the plan `hello-onecrew` and explains its scope and check.
3. Approve, then enforce:
   `& $OneCrew --project $Project --state-root $State owner approve hello-onecrew --reference 'Reviewed scope and check'`
   `& $OneCrew --project $Project --state-root $State owner enforce hello-onecrew`
4. Tell Claude to go ahead. It writes the file and runs `verdict run --plan hello-onecrew --milestone M1`.
5. Read the file, get its hash with `verdict artifact --plan hello-onecrew`, then accept with
   `owner accept hello-onecrew --artifact-sha <hash> --reference 'Checked the file'`
   (start both commands with `& $OneCrew --project $Project --state-root $State`).

<!-- Release rule: each release REPLACES the "What's new" section below; never add a second one. Older releases live in docs/CHANGELOG.en.md. -->
<!-- muc: new -->
## What's new in 2.5.0.dev42

- **Roles run by Codex or Kiro:** `onecrew engine-role run` gives one role of an approved plan to Codex or Kiro; a patch is checked and kept, never applied.
- **Lead and helper roles:** plans with edits but no helper role get a warning; a switch, off by default, turns it into a refusal.
- **Shorter README:** the longer text is now on the overview page, with new pictures from invented data.
- **Known limits:** engine reports are advice, not verdicts. The delegation check only stops forgetting: its records are not authenticated.

Details are in the [changelog](docs/CHANGELOG.en.md).

<a id="current-limitations"></a>
<a id="release-and-integration-status"></a>
<!-- muc: more -->
## Read more

- [Overview](docs/OVERVIEW.en.md): ways to run work, features, commands, what was and was not checked.
- [Changelog](docs/CHANGELOG.en.md): every release.
- [Current limitations](docs/OVERVIEW.en.md#current-limitations): read before relying on it.
- [README tiếng Việt](README.vi.md)
