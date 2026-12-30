# OneCrew

**Claude Code says "done". OneCrew makes it show you.**

[Tiếng Việt](README.vi.md)

<!-- muc: what -->
## What is OneCrew?

OneCrew is a local tool that makes Claude Code agree a plan with you before it works.
You agree on a short plan: which files it may change and how the result is checked.
While the plan is enforced in a Claude Code session with the OneCrew hook, edits outside it are blocked.
You can accept the work only after its checks passed.
This is a beta, version `2.5.0.dev51`, and it runs on Windows only.

<!-- muc: demo -->
## See it stop a bad edit

![Claude Code asks to edit a file the plan does not list, and OneCrew refuses with a message that names the rule](docs/images/benefit-blocked.png)

The text is real output from a sample project with invented files.
The check ran on a hand-built plan in memory, not through the full approval chain.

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
