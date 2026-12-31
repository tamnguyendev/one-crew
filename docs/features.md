# OneCrew: features and limits

Back to the [README](../README.md).

The features of `2.5.0.dev52` and its known limits.

<a id="what-you-get"></a>
## What you get

New in `2.5.0.dev52`:

- **See the commands before you approve.** The approval card lists the commands a plan runs when you approve it.
- **A lighter tracking page.** It reads the disk less while nothing changes, and not at all in a hidden tab.

From earlier releases:

- **Advisor objections are answered one by one.** The lead answers each one; where they still disagree, you choose a side.
- **Tidier Slack.** With threads on (off by default): fewer, plainer messages, one thread per task.
- **Reply from Slack (off by default).** Optionally, your replies are kept as notes for the task's lead (delivery to a working session has not been tried); a reply is never an approval.

- **Cost per task.** `onecrew track service on` keeps the local tracking page running and shows tokens and estimated USD per task once session recording is on; the figures are estimates for the main session only. After you accept one plan that has token numbers of its own, a low-cost model looks at the token use and keeps a few lessons (paid, on by default, capped at 0.5 USD; Ctrl+C skips it). Accepting several plans with one command runs no look; use `onecrew track review <plan>`.
- **Research cards.** `onecrew wiki note` saves what was studied about this repository; `onecrew wiki find` shows old cards with their date and state. Cards stay on this computer.
- **OneCrew names a same-level model; the lead switches.** A plan can list models of the same level. OneCrew does not switch a model by itself: the lead calls a helper role run by Codex or Kiro again on one of its backup models. The next-step command names a same-level model when the current one is out of quota, when the provider refuses to run it, or after three answers that cannot be used (for unusable answers, only a model of the same maker), and the lead may then use it without giving a reason. A backup model of the same maker as the other side (writer or reviewer) can be refused. OneCrew does not switch Claude roles: the lead is only told the list. With no usable model left, the next step is to report to the coordinator. The role stays the same.

- **Fewer permission prompts.** On a project new to OneCrew, `onecrew init` adds allow rules to your own `.claude/settings.local.json`: editing files inside the project, `git status`, `git add`, `git commit` and the Python test runners. Limit: you are then not asked before tests run, and they run with the rights of your account, with no sandbox; use `--allow-profile none` if you do not want that.
- **The dev48 `record-minor` rule is now the default** for new contracts that declare no `owner_gate` and have one step you look at with one question. The rule itself is unchanged. Write `approve-all` to be asked every time.
- **Accept a whole release with one command.** `onecrew release status` shows the list; `onecrew owner release-accept`, typed by you, accepts it. Work you could have seen but were not shown is not accepted.
- **Safer init, a busy-machine reminder, trial runs of a check** (`onecrew verdict trial`, never counted as passed) **and less waiting on the ledger** during acceptance.
- **Clearer failures.** A Git program stopped by Windows is reported as interrupted, not as a moved branch, and a runtime switch is no longer refused because a program had just exited.

- **Fewer approval questions, with a trade-off.** This needs `owner_gate.amendments` set to `record-minor` or `record-same-goal` in the plan. When a change does not touch what you asked for, the coordinating assistant and an AI from another company than the writers discuss it for up to 3 rounds (`onecrew plan exchange <plan>`). If they agree, the change is recorded and work goes on; if not, you are asked. Since dev49, `plan propose` and `plan amend` add `record-minor` to a contract that declares nothing and has one step you look at with one question; other plans ask you about every change. Limit: at most 5 changes recorded this way between two of your approvals, and two AIs can agree on a weaker check or a looser review question that you only see afterwards.
- **You are still asked** when a change rewrites your goal or your own words, rewrites or removes a result or task, removes a choice or review question, changes or removes a "not doing" line, changes what you see or do to try the result, rewrites the sentence you read as what the work does, adds rights (such as editing old tests), raises the budget or a `max_usd` cap, moves the lead to a dearer or unknown model, gives a role that does not review a dearer or unknown model than that role, the lead and the writers had, adds to the files that may be changed a hook, key or settings file that OneCrew recognises as one, adds a new AI service, changes the release version, removes or visibly narrows a check, raises limits past a fixed margin (twice the time, 2 more tries per checkpoint), adds, removes or rewrites a role of the working team (changing only its model or tool does not by itself count, and the role review described below is another exception), moves a review to a model you did not approve for reviewing or one not shown to be as strong, or leaves the writer and the reviewer not shown to be from different companies.
- **You are also asked** when a change alters the goal target or the folder a check runs in, adds a result, rewrites the option you picked when approving, names, in a check or a starting condition, a new file, script, folder or web address outside the project that OneCrew recognises (not every one is, so look at your check scripts yourself; a new version of an already compared file may be left to the second AI), or when the second AI answers no, or leaves blank, whether data sources and destinations stay the same, no rule or right is loosened, and what you see stays the same.
- **Some small changes need no second AI:** less money or time, up to 2 more repair tries on a review, a number inside a range you approved in advance, going back to the exact text you approved, and switching to an approved reviewer that is at least as strong when the first one hit its usage limit.
- **See it and take it back.** `onecrew plan present <plan>` shows what changed and why. `onecrew owner revert-record <plan> --reference "<reason>"`, typed in your own terminal, returns an unfinished plan to the version you approved. Before you accept a result that rests on such a change, you first confirm the page that lists it (`onecrew plan batch`).
- **Not every failed run costs a repair try.** A reviewer that hits its usage limit with no answer costs none. Neither does a check that runs out of time after some groups passed and none failed, if the check is set up to report groups and its script is kept outside the project. At most 2 such runs per checkpoint between your approvals. The run is still not a pass.
- **More deny rules in this version.** Limit: after upgrading, they are added only when you run `onecrew init` again in each project. Until then approving works as before and `onecrew doctor` names the missing rules.

- **Trial folders are cleaned for you.** A plan can have its own trial folder (`onecrew plan scratch`). After you accept or close the plan, OneCrew removes the trial files in it and reports how many GB it removed and what it kept, with the reason. Limit: it cleans only that folder and folders added with `--add` that did not exist yet, never deletes a folder that holds `.git` or is shaped like a bare Git repository, and deletes for real.
- **Leftovers stay visible.** The plan summary and the local tracking page show leftover trial files until they are gone. `onecrew plan cleanup <plan> --dry-run` previews what would be deleted.
- **Low disk warning.** Before a check runs with less than 10 GB free, one line warns you.

- **Test runs no longer disturb each other.** Two runs of OneCrew's own tests at the same time no longer delete each other's temporary files, so fewer runs fail for no reason.
- **Fewer wrong blocks in PowerShell.** When a very simple command puts a file path in quotes into a variable and then writes to that file, OneCrew no longer mistakes it for writing into Claude's own conversation record.
- **You are told when a helper goes quiet.** A session or helper silent for over 30 minutes in the middle of its work shows on the local tracking page and rings Slack once if you set up Slack.
- **Test first.** Before code is written, the coordinating assistant can check the list of cases to try and check that a new `unittest` test fails on the old code for the right reason (nothing forces it yet).
- **When a model fails, the lead can try another one in the same role.** When the role lists a backup model, the lead can call the role again on it. When none is left, the coordinating assistant may add a role no wider than one you approved, on models you approved, and OneCrew asks an AI from another company to judge it: if it agrees, the change is recorded and work goes on (at most two added roles per plan); if not, you are asked. The assistant is told never to take that work over itself.
- **Clearer model errors.** OneCrew keeps what the model tool said. On a usage limit the next step named to the lead is another model of the same role, if one is listed. A refused model stops that role and shows the reason, unless the plan lists a same-level model for it. `engine-role run` refuses to let a model review a patch it wrote.
- **A weakened test leaves a record.** In a workflow plan, if Python tests were made easier in a way it can see, the failed check is written down with a finding instead of being lost in an error.
- **Fewer needless blocks at the end of a turn.** A session that did not work on the plan is left alone, and while you are the one to act the assistant is told to stop instead of running checks.
- **Fewer "database is locked" stops.** Checking and accepting no longer hold the ledger during long work; when it is busy you are told whether anything was recorded, and can run again if nothing was.
- **Delivered work that changed no file** is now offered for your acceptance instead of asking for one more permission.
- **Fewer outdated tests on Windows.** Outdated tests of OneCrew itself are corrected; some cases are still red.
- **Tracking page.** Opening or stopping a tracking page that has just been shut down no longer ends in a rare raw error.

- **Edits stay inside the plan.** In a Claude Code session with the OneCrew hook and an enforced plan, an edit outside the approved files is blocked and logged. Limit: only such sessions, and shell commands are read as text, so it is not a security sandbox.
- **"Done" means checked.** You can accept only when every check passed on exactly that version of the work. A later change needs a new check, except for files Git ignores and paths the plan declared as not affecting the result. With Python tests in a workflow plan, deleting or weakening a test also fails. Limit: only Python tests, that plan kind, visible changes.
- **You approve, the AI does not.** Claude cannot approve or accept on its own. Approving inside the chat takes the words you type and the app's Allow box, or one click on the experimental approval box if you turned it on. Some changes to an approved plan are recorded without asking you. Acceptance stays in your own terminal. Limit: OneCrew's own steps only; it stops slips, not someone working around it.
- **Scope changes are visible.** A change to the plan either needs your approval or is recorded by the machine with a note you can read, and every earlier version of the plan is kept. Limit: it tracks the plan, not your chat.
- **One page for "what needs me?".** A local read-only page lists what waits for you, what was checked and what changed. Limit: it shows only what OneCrew recorded, not every chat, and a missing number means unknown, not zero.
- **Pick up where you left off.** When you ask with `continue`, a new session gets the request, decisions, open questions and missing evidence. Limit: it does not reconnect an old chat by itself.
- **Work by role.** A plan can name roles. A Claude Code lead can give roles' work to sub-agents, and your switch can block acceptance if records show edits but no hand-off. Limit: needs session recording; records can be forged and do not prove who did the work; the switch is off by default.
- **A role keeps its work.** When a model fails or runs out of quota, the lead can only move the role to another model that the same role lists, never hand its work to a different role; if none is left, it is reported to the coordinator or a role is added. Limit: a new role can also be recorded without you, on the conditions listed under Limits.
- **The lead coordinates, cheap helpers work.** In a project set up with `onecrew init --lead-agent`, the lead has no file-editing tools: it runs `onecrew` commands, and helpers write and test. There, Claude Code's general-purpose and Explore helpers read only, on the helper model. Limit: set up by `onecrew init --lead-agent`; the delegation and context-size nudges are reminders unless you switch blocking on.
- **One self-run round in a Docker sandbox.** `onecrew auto run <PLAN>` lets one lead work on a plan you approved inside a Docker sandbox: one round, at most 8 hours and 50 USD. It brings back one local commit and checks the milestones in order, up to the first one that is yours. Limit: needs a Docker server over ssh and your Claude key; you start it from your own terminal; nothing is pushed; a plan whose `auto` block is unsafe is refused.
- **Patches in the wrong form are put right.** A helper's patch that is wrong only in form is fixed before it is checked, and the helper is asked once more if it still cannot be used. Limit: changed lines are never rewritten, and a refusal for scope, path, binary, link or file mode is final.
- **Your steps are rehearsed first.** A plan can list each step you will run; the machine rehearses it with the same tool before your turn. Limit: `plan lint` only warns about a missing or weak rehearsal, and a new plan is refused only if you switch that on.
- **The advisor's agreement or disagreement is shown.** The approval card shows one short line when the advisor agrees, and starts with `BẤT ĐỒNG` (disagreement) when the advisor raises again a gap the lead declined. Limit: it shows the advisor's written review, not whether the advisor is right.

![Animation: the local page lists two tasks that need you, shows a question waiting for your answer, then the Claude sessions and their sub-agents](images/tracking-page.gif)

## Also included

- **Project notes that stay with the code.** The `init` command gives your repository a `docs/wiki` folder with a few starter pages for notes about the project. Limit: it never overwrites existing files, and the pages hold no knowledge until you add some.
- **Several tasks at once.** A plan can split the work and run unattended sessions in parallel, each in its own worktree. Your project is updated only if all parts and the combined check pass and it is clean and unchanged. Limit: it needs setup first, each session decides its own edits, and there is no sandbox yet.

<a id="more"></a>
## More

Released features the list above does not cover, with their limits.

- **Slack bell.** A private and a channel message when a task waits for you to approve, answer, try, accept or look at a stop. Limit: needs your own Slack app and a computer that is on, about a minute late, messages in Vietnamese, nothing can be approved from Slack; one thread per task is opt-in, and with threads on a further switch (off by default) passes what you type in a thread to the lead as a note (delivery to a working session has not been tried). [Setup](SLACK.en.md).
- **Plan reviewer and independent review.** `plan advise` asks an AI to read the plan; a milestone can be a review by an AI. Limit: the plan reviewer has no tools, so a gap can be vague. Approval waits until the lead has answered the points of its review of that version and you have chosen a side where they still disagree; a version it has not reviewed is not held back.
- **Roles on Codex or Kiro.** `onecrew engine-role run` runs an approved role; a role that may edit returns a patch for the lead to apply. Limit: needs the Codex or Kiro CLI installed; uses your quota; the engine can read what your account can read.
- **Approval in chat.** The AI session runs one approval command with your typed words and you decide in the Allow box. Limit: not a security boundary; run `onecrew init` again to get the box.
- **One-click approval box (experimental).** Turned on with `onecrew init --box on`. Limit: accepting also changes the permission mode of the session; some buttons of the box were not measured.
- **Machine-wide hook and git protection.** `onecrew hook user install`. In a connected session with the plan set to block, common git commands that would throw away uncommitted work outside the plan's files are blocked. Limit: commands are read as text.
- **Existing tests are protected.** In a connected session with the plan set to block, changing a test file that already existed is blocked unless the plan allows it.
- **Only the models you allow** for reviewers, the advisor and helper tasks, when the plan has a `models` list (the main session is not locked) and **cost** by role and model (`onecrew track cost`, estimates).
- **One page for several projects.** `onecrew track open --so <state root>`, read-only, English or Vietnamese; a fixed address is optional.
- **Standing plans** for long coordinator sessions, **a log of your decisions** (`onecrew decision`) and a nudge to open a new session.
- **Claude memory** writes are recorded in git worktrees; a worktree of an initialised project needs no new `init`.
- **Install, upgrade, roll back** with `upgrade-onecrew.ps1`; a dry run by default.
- **Close old tasks** with `onecrew owner close`; nothing is deleted.

## How a task goes

1. You and Claude agree a plan: the files it may change and how the result is checked.
2. You approve the plan. Claude cannot approve for you.
3. Claude works. With the OneCrew hook and an enforced plan, edits outside it are blocked.
4. OneCrew runs the checks. If one fails, Claude can repair the work and check again.
5. You look at the result and accept it or not.

## When to use it

- Use it when Claude Code does work that you want to review before you rely on it.
- Use it when you want the checks to pass before you accept a result.
- Skip it for a one-off question.
- Skip it if you do not use Claude Code.

<a id="limits"></a>
## Limits

- Beta: `2.5.0.dev52` can still change.
- Works with Claude Code only (Codex and Kiro can only be helpers or reviewers that it calls), and on Windows only.
- Not a security boundary: the hook covers the operations it understands in connected Claude Code sessions, and a session that deliberately works around it can escape.
- A check is only as good as the check you agreed on.
- The project record is not signed, so it is not tamper-proof evidence.
- The self-run (`onecrew auto run`) is experimental: one round, started only from your own terminal, never pushes, and an unfinished or stopped round can still leave a local commit to check. The OneCrew hook does not run inside the container, and Docker is not a security sandbox.
- Reminders to delegate or to hand over stay reminders unless you switch blocking on.
- Test folders: this only matters when you run OneCrew's own tests.
- PowerShell: only very simple commands are let through; one with a `;`, a block over several lines or another command using the variable is still blocked.
- Silent helper notice: it is a guess from time, so a long command or a waiting permission box can be reported too; the Slack message keeps the old layout.
- Test first: the assistant runs these checks itself, nothing forces them yet, and only results of the `unittest` tool are read.
- Adding a role without asking you: at most two per plan, only after a failure is on record, judged by a reviewer role you approved whose AI comes from another company; otherwise you are asked. Changing only a role's model or tool follows the rules for plan changes.
- A refused model is not replaced automatically; the coordinator has to change it.
- A task stuck by the old version needs two check runs, and the first one uses up one repair.
- A session working on the plan can still be reminded more than once, and a machine step that you must run yourself still shows the check command with a warning.
- Some long operations still hold the ledger, and sessions still on the old version do too, so it can still be busy.
- Some test cases of OneCrew itself are still red on Windows, and for some the cause is not known yet.
- Stop reminder: a session that works on the plan is not always recognised as one, so it may get no reminder.
- Trial cleanup deletes for real: nothing goes to the Recycle Bin.
- Trial cleanup keeps a folder that holds `.git` or is shaped like a bare Git repository, so you free that space yourself.
- Only the trial folder OneCrew made for the plan is cleaned (and folders added with `--add` that did not exist yet); what a helper or script writes elsewhere stays.
- A file placed deep inside an ordinary folder of the trial folder, such as a results folder, is deleted. A `.onecrew-keep` file anywhere in the trial folder keeps all of it.
- Do not accept, close or run cleanup while another program is writing into the trial folder: what appears at the last moment can be deleted, and a program that holds no file open, or runs under another account, can lose its folder.
- A work folder that has no `.git` inside it because its Git data is set elsewhere counts as an ordinary folder and is deleted.
- Recorded changes: two AIs can agree on a weaker check or a looser review question, and you only see it afterwards.
- The second AI, not you, judges such things as the plan title, a new "not doing" line, ordinary and test files added to the files that may be changed, reworded choices and review questions, added tasks and checks, their order and names, up to twice the time you approved, up to 2 more tries per checkpoint, whole-plan stop limits up to twice what you approved, and another model or tool for a role, or an equally strong or stronger approved reviewer, which may cost more. A `models` list in the plan limits reviewers and Claude models.
- The coordinating assistant writes part of what the second AI reads and can influence which one is asked. Without a `models` list it may be a model your plan does not name. Asking uses your model quota and sends it your plan and the changes to your check scripts.
- How strong a reviewer is is not measured: it is read from the model name, and when it cannot be told you are asked.
- Not every sensitive file is recognised; a missed one is judged by the second AI, not by you.
- Not all data outside the project is recognised (the second AI, not you, judges the rest), and not every change to a check script is noticed. Check both yourself.
- Going back to your approved version does not undo code already written or restore files outside the project.
- Once a discussion ends with you, later changes ask you too until you approve one.
- Plans run by the workflow engine still ask about every change, and self-run (`auto`) plans cannot use this.
- The line that says what changed is written in Vietnamese.
- Allow rules are not a sandbox: the allowed commands run with the rights of your account and are not asked about. If you do not want that, set up with `--allow-profile none`, or use `--allow-profile remove` for rules already added.
- A project set up by an older release has no new allow rules until you run `onecrew init --allow-profile common` for it yourself, and may lack the release-accept block; `onecrew doctor` shows it.
- Whether Claude Code applies project allow rules depends on you having trusted the folder.
- The busy-machine reminder only reminds, and only on Windows are the check's processes measured.
- A `release-accept` refused because a plan just got a new revision may still leave that plan's policy mark in the ledger; it records no pass and no acceptance.
- If a step of `release-accept` fails after it has written, the list of what was written in that run may miss one item; `release status` shows what is recorded, and running again skips what is already accepted.
- What stops a Git program half way is not known; OneCrew reports it and does not retry by itself.
- Cost figures are estimates; a task without recorded tokens shows none. Lesson quality has not been measured.
- The background page was not tried across a real Windows logon.
- A card stays on this computer only and is not backed up; search matches words, so a differently worded question can miss.
- A card cannot be saved when your OneCrew folder is moved by a link into a folder that holds a ledger.
- "Same level" is what you list; OneCrew does not measure it. When the whole account is out of quota the work still stops. A model that answers that it will not do the work is not told apart from a bad answer; the start of the last answer is shown so the lead can see it. The six-call limit is not a total cap: it covers only work handed over with the task frame, and is counted for each task separately. A handover without the frame never moves to another maker unless a reason is given. After a passing fault of the vendor, calling the same fallback model again still needs a reason.
- Very long project paths (about 200 characters or more) can still fail elsewhere in Git.
- Token and cost figures cover the main session only: helpers and Codex/Kiro are not included, so they are not a true total. A session that worked on several plans cannot be split and is only listed as shared; such a plan gets no token review.
- A session log over 50 MB, or not read within 2 seconds, marks the earlier number as old.
- After an upgrade, run `onecrew track service on` again so that the background page runs the new version.
- Before connecting Slack, read its setup and limits in docs/SLACK.en.md.
- Read the [full list of limitations](OVERVIEW.en.md#current-limitations).
- This release tightens part of the approval box; more checks come in a later release.
- When the app writes its session file late, the approval box records nothing and you type your approval instead.
- A listed command that fails is only seen after you click; nothing is approved then.
- Numbers the tracking page takes from outside the ledger can be one to two minutes late, and while the ledger keeps changing new entries can show up to 15 seconds later than before.
