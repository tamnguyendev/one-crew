# CHANGELOG

## v2.5.0.dev52: a clearer approval card

- **Clearer approval card:** the card lists the commands a plan runs when you approve it; an AI session no longer runs them before that.
- **Approval box:** an approval is recorded only for a box asked in the same session.
- **Lighter tracking page:** an open page reads the ledger less often while nothing changes, and a hidden tab does not read it.
- **Known limits:**
  - This release tightens part of the approval box; more checks come in a later release.
  - When the app writes its session file late, the approval box records nothing and you type your approval instead.
  - A listed command that fails is only seen after you click; nothing is approved then.
  - Numbers the tracking page takes from outside the ledger can be one to two minutes late, and while the ledger keeps changing new entries can show up to 15 seconds later than before.

## v2.5.0.dev51: advisor objections answered, tidier Slack, optional replies from Slack

- **Answer every objection:** the lead answers each objection of the advisor, and where they still disagree you choose a side.
- **Tidier Slack:** fewer, plainer Slack messages, with one thread per task.
- **Reply from Slack (off by default):** optionally, what you reply in a task's thread reaches that task's lead as a note. A reply is never an approval.
- **Known limits:**
  - Before connecting Slack, read its setup and limits in docs/SLACK.en.md.

## v2.5.0.dev50: see what each task cost, and keep what was studied

- **What each task cost:** `onecrew track service on` runs the local tracking page in the background when you log in to Windows (port 8746, on this computer only; `--port` changes it). The page shows tokens and an estimate in USD per task and per model. The estimate comes from a price table, not from a bill.
- **A second look at token use:** after you accept one plan, a low-cost Claude model compares what it cost with similar tasks and keeps at most three lessons. It costs real money (capped at 0.5 USD), can take up to 5 minutes, and Ctrl+C skips it; the acceptance is already recorded. When one command accepts several plans (the release acceptance or the combined confirmation) no look runs; one line tells you to run `onecrew track review <plan>`.
- **The tracking page no longer stays on "loading":** a read that does not answer is given up, tried again, and then a Retry button appears.
- **Long project paths:** a project in a folder with a long path can be approved and graded on Windows.
- **Keep what was studied:** `onecrew wiki note --from card.json` saves one card for this repository, and `onecrew wiki find "<question>"` shows old cards with their date and state. Similar cards are also suggested when you type a question. No plan and no approval are needed.
- **A model that cannot do the work can be replaced:** when a plan lists models of the same level, the lead can move a helper role run by Codex or Kiro to one of them, in the same role; the tool names the model and allows or refuses the call. This covers three cases: its model hits its limit; the provider refuses to run it; or three answers in a row cannot be used. In the first two cases the call needs no reason and may go to any maker. In the third it needs no reason only for a model of the same maker; otherwise the lead decides and says why. The tool never allows a move to a model that would newly give writer and reviewer the same maker, or to the other side's own model. OneCrew does not switch Claude roles: the lead is only told the list. Without a list nothing changes from before; with a list, the role stops when no usable model is left in it. The list is shown when you approve the plan.
- **One cause of "ledger busy" is removed:** reading the ledger while another command writes to it could make the two wait 30 seconds for each other and then report busy. Other busy reports can still happen.
- **Known limits:**
  - Cost figures are estimates; a task without recorded tokens shows none. Lesson quality has not been measured.
  - The background page was not tried across a real Windows logon.
  - A card stays on this computer only and is not backed up; search matches words, so a differently worded question can miss.
  - A card cannot be saved when your OneCrew folder is moved by a link into a folder that holds a ledger.
  - "Same level" is what you list; OneCrew does not measure it. When the whole account is out of quota the work still stops. A model that answers that it will not do the work is not told apart from a bad answer; the start of the last answer is shown so the lead can see it. The six-call limit is not a total cap: it covers only work handed over with the task frame, and is counted for each task separately. A handover without the frame never moves to another maker unless a reason is given. After a passing fault of the vendor, calling the same fallback model again still needs a reason.
  - Very long project paths (about 200 characters or more) can still fail elsewhere in Git.
  - Token and cost figures cover the main session only: helpers and Codex/Kiro are not included, so they are not a true total. A session that worked on several plans cannot be split and is only listed as shared; such a plan gets no token review.
  - A session log over 50 MB, or not read within 2 seconds, marks the earlier number as old.
  - After an upgrade, run `onecrew track service on` again so that the background page runs the new version.

## v2.5.0.dev49: fewer permission prompts and one-sentence release acceptance

- **Fewer permission prompts:** in a new project (or with `--allow-profile common`), `onecrew init` now lets the assistant edit files inside the project, run `git status`, `git add`, `git commit` and the Python test runners without asking. Pushing and owner commands are not in that list. `onecrew init --allow-profile none` adds nothing. In a project OneCrew is already in, `init` without the flag keeps its permissions; `--allow-profile remove` takes out the allow rules init added (deny rules stay); `doctor` says which way it is.
- **Run `onecrew init` again for the new deny rules:** a project initialised by an earlier release lacks them until then. Approving keeps working without them; `doctor` says so on a line of its own.
- **Default approval rule:** a contract written with `plan propose` or `plan amend` that says nothing about approval now gets the `record-minor` approval rule of dev48 when it has one step you look at and exactly one question; which changes it records without asking is decided by that rule, unchanged. To be asked about every change, write `"amendments": "approve-all"`. Before the first approval the card shows only the latest revision.
- **One-sentence release acceptance:** `onecrew release status <plan> --artifact-sha <tree>` lists what would be accepted and what is missing; `onecrew owner release-accept`, typed by you, accepts the listed works and the release together.
- **Safer init:** `onecrew init` refuses a folder that is not the root of its repository, and refuses a program in the temporary folder for a project outside it.
- **Busy machine reminder:** while a check is running, another session is reminded before it starts a heavy command. It never blocks.
- **Trial run of a check:** `onecrew verdict trial --plan <plan> --milestone <id>` runs the approved command without counting it as passed or using a repair round (3 per milestone, 10 per plan).
- **Less waiting on the ledger:** acceptance and batch confirmation read the project files without holding the ledger write lock, so other sessions are not blocked meanwhile.
- **Interrupted Git is reported as such:** when Windows stops a Git program half way, OneCrew now says Git was interrupted and draws no conclusion, instead of reading it as a missing branch or file; those Git calls also open no console window. When switching runtimes, a program that has just exited no longer makes the switch refused.
- **Known limits:**
  - Allow rules are prefixes, not a sandbox: with file editing and test runners both allowed, code written into a test runs with your rights without asking.
  - A project set up by an older release has no new allow rules until you run `onecrew init` for it yourself, and may lack the release-accept block; `onecrew doctor` shows it.
  - Whether Claude Code applies project allow rules depends on you having trusted the folder.
  - The busy-machine reminder only reminds, and only on Windows are the check's processes measured.
  - A `release-accept` refused because a plan just got a new revision may still leave that plan's policy mark in the ledger; it records no pass and no acceptance.
  - If a step of `release-accept` fails after it has written, the list of what was written in that run may miss one item; `release status` shows what is recorded, and running again skips what is already accepted.
  - What stops a Git program half way is not known; OneCrew reports it and does not retry by itself.

## v2.5.0.dev48: fewer approval questions when a plan change keeps your goal

- **Fewer approval questions:** applies to plans whose `owner_gate.amendments` is `record-minor` or the new `record-same-goal`. A change to a running plan that does not touch what you asked for is recorded when the coordinating assistant and an AI from another company than the writers agree, within 3 rounds (`onecrew plan exchange <plan>`). Otherwise you are asked. Plans without `owner_gate`, or with `approve-all`, ask for every change as before.
- **You are still asked** about your goal and your own words, a rewritten or removed result or task, a removed choice or review question, a changed or removed "not doing" line, what you see or do to try the result, the sentence you read as what the work does, more rights or money, a hook, key or settings file added to the files that may be changed, a new AI service, the release version, a removed or visibly narrowed check, a role added, removed or rewritten (the separate role review, at most 2 per plan, is the one exception), and a review moved to a model you did not approve for reviewing or one not shown to be as strong. Also: a new goal target or check folder, an added result, a rewrite of the option you picked when approving, a check or starting condition that reads new data or runs a new script outside the project (a new version of an already pinned check file in the same folder, or of a script on the same machine and in the same folder tree whose path differs only in its version number, is not one), and any change where the second AI answers no, or leaves blank, whether the data sources and destinations, the rules and rights, and what you see stay the same.
- **Small steps need no second opinion:** less money or time, up to 2 more repair tries on a review, a number inside a range you approved in advance, going back to the exact text you approved, and switching to an approved reviewer that is at least as strong when the first one hit its usage limit.
- **See it and take it back:** `onecrew plan present <plan>` shows what changed and why; `onecrew owner revert-record <plan> --reference "<reason>"`, in your own terminal, returns the plan to the version you approved.
- **Not every failed run costs a repair try:** a reviewer that hits its usage limit with no answer, or a check that reports groups and runs out of time with some passed and none failed, uses none (at most 2 per checkpoint between your approvals). The report shows why.
- **Changed behaviour:** existing `record-minor` plans follow these rules after you upgrade, including for changes of roles and their models. A model whose maker cannot be told is no longer counted as another company.
- **After upgrading, run `onecrew init` again in each project.** It adds the new deny rules of this version. Until then approving works as before and `onecrew doctor` names the missing rules.
- **Known limits:**
  - Recorded changes: two AIs can agree on a weaker check or a looser review question, and you only see it afterwards.
  - The second AI, not you, judges such things as the plan title, a new "not doing" line, ordinary and test files added to the files that may be changed, reworded choices and review questions, added tasks and checks, their order and names, up to twice the time or retries you approved, and another model or tool for a role, or an equally strong or stronger approved reviewer, which may cost more. A `models` list in the plan limits reviewers and Claude models.
  - The coordinating assistant writes part of what the second AI reads and can influence which one is asked. Without a `models` list it may be a model your plan does not name. Asking uses your model quota and sends it your plan and the changes to your check scripts.
  - How strong a reviewer is comes only from the tier word in its model name; a name without one is asked about.
  - Sensitive files are recognised by name and folder only, so one with an ordinary name is judged by the second AI, not by you.
  - Data outside the project is recognised only when written as a path or a web address; a host name, a connection string or a path inside code is left to the second AI. Only check scripts kept outside the project are compared for the second AI. With `record-minor`, a check script edited without a plan change still runs.
  - Going back to your approved version does not undo code already written or restore files outside the project.
  - Once a discussion ends with you, later changes ask you too until you approve one.
  - Plans run by the workflow engine still ask about every change, and self-run (`auto`) plans cannot use this.
  - The line that says what changed is written in Vietnamese.

## v2.5.0.dev47: trial folders are cleaned after you accept or close a plan

- **Trial folders are cleaned for you:** a plan can have its own trial folder (`onecrew plan scratch`). After you accept or close the plan, OneCrew removes the trial files in it and reports how many GB it removed and what it kept, with the reason.
- **Leftovers stay visible:** the plan summary and the local tracking page show leftover trial files until they are gone. `onecrew plan cleanup <plan> --dry-run` previews what would be deleted; without `--dry-run` it cleans an accepted or closed plan again.
- **Low disk warning:** before a check runs with less than 10 GB free, one line warns you. It never blocks.
- **Known limits:**
  - Trial cleanup deletes for real: nothing goes to the Recycle Bin.
  - Trial cleanup never deletes a Git repository or worktree, so you free that space yourself.
  - Only the trial folder OneCrew made for the plan is cleaned (and folders added with `--add` that did not exist yet); what a helper or script writes elsewhere stays.
  - A file placed deep inside an ordinary folder of the trial folder, such as a results folder, is deleted. A `.onecrew-keep` file anywhere in the trial folder keeps all of it.
  - Do not accept, close or run cleanup while another program is writing into the trial folder: what appears at the last moment can be deleted, and a program that holds no file open, or runs under another account, can lose its folder.
  - A work folder that has no `.git` inside it because its Git data is set elsewhere counts as an ordinary folder and is deleted.

## v2.5.0.dev46: fewer wrong blocks, a busy ledger is handled, weakened tests are recorded

- **Tests no longer collide:** each test process gets its own temporary folder, so two runs of OneCrew's own tests at once no longer delete each other's files and fewer runs fail for no reason.
- **Hook and PowerShell variables:** when a command gives a PowerShell variable a file path in quotes and then writes to that file, OneCrew no longer mistakes it for writing into Claude's own conversation record.
- **Silent helper notice:** a session or a helper that is silent for over 30 minutes in the middle of its work shows on the local tracking page and rings Slack once if Slack is set up.
- **Test first:** before code is written, two new commands let the coordinating assistant check the list of cases to try and require a new test to fail on the old code for the right reason; an example contract shows the order.
- **Roles stay fixed, only models change:** when a model fails, the lead can move the work to another model listed in the same role; the tool names the model and allows or refuses the call. When none is left, the coordinating assistant may add one role no wider than a role you approved, on models you approved; OneCrew asks an approved reviewer from another company to judge it from the recorded failures, records it when the reviewer agrees (at most two times per plan) and asks you when it does not. A change of a role's model list is recorded the same way. The assistant is told never to take that work over itself.
- **Reviews no longer come out inconclusive by mistake:** a change of the same size made right after Git wrote its index is now seen by the reviewer step, so the run is not counted as a failure.
- **Model errors:** when the Kiro command line reports an error, OneCrew keeps that sentence; on a usage limit the lead can move the work to another model of the same role (the tool names it and allows or refuses the call), a refused model stops the role with that sentence unless the plan lists a same-level model for it, and no model reviews its own work.
- **A weakened test is recorded:** in a workflow plan, when Python tests were made easier or could not be proven unchanged, the check is now written down as failed or inconclusive instead of ending in an error and being lost.
- **Stop hook:** a session that did not work on the plan is no longer blocked at the end of a turn; for a step you judge yourself, or a change waiting for your approval, the reminder tells the assistant to stop instead of running checks.
- **Busy ledger:** checking and accepting now do their long work without holding the ledger, a busy ledger is reported in one sentence that says whether anything was recorded, and the hook waits only briefly (the "database is locked" errors).
- **Next step:** work delivered without changing any file is now offered for your acceptance instead of asking for one more permission.
- **OneCrew's own tests on Windows:** old tests that no longer matched the product are corrected, and some cases are still red.
- **Tracking page:** opening or stopping a tracking page that has just been shut down no longer ends in a rare raw error.
- **Known limits:**
  - Test folders: this only matters when you run OneCrew's own tests.
  - PowerShell: only very simple commands are let through; one with a `;`, a block over several lines or another command using the variable is still blocked.
  - Silent helper notice: it is a guess from time, so a long command or a waiting permission box can be reported too; the Slack message keeps the old layout.
  - Test first: the assistant runs these checks itself, nothing forces them yet, and only results of the `unittest` tool are read.
  - Roles without asking you: at most two recorded changes per plan (adding a role, or changing a role's model list), only after a failure is on record, judged by a reviewer role you approved whose AI comes from another company; otherwise you are asked.
  - A refused model is not replaced automatically; the coordinator has to change it.
  - A task stuck by the old version needs two check runs, and the first one uses up one repair.
  - A session working on the plan can still be reminded more than once, and a machine step that you must run yourself still shows the check command with a warning.
  - Some long operations still hold the ledger, and sessions still on the old version do too, so it can still be busy.
  - Some test cases of OneCrew itself are still red on Windows, and for some the cause is not known yet.
  - Stop reminder: a session counts as working on the plan only after it edits a file of the plan or runs a check or plan command; one that only reads or runs tests is not reminded.

## v2.5.0.dev45: one self-run round, the lead coordinates cheap helpers, model profiles and a helper ladder, unsafe self-run contracts refused

- **Forgiving patch intake (`onecrew engine-role run`, write roles):**
  - A diff block that is wrong only in form is put right before it is checked: an indented fence, a title after the fence, empty context lines without the leading space, and wrong line counts in hunk headers. Changed lines are not rewritten.
  - When there is still no single usable block, or `git apply` refuses it, the engine is asked once more. A refusal for scope, path, binary, link or file mode is final. The return row shows when the answer was normalized or sent again.
- **Busy ledger (all commands and hooks that open it):** OneCrew now waits up to 30 seconds instead of 10 (set `ONECREW_LEDGER_BUSY_SECONDS` to change it), then refuses with `ledger_busy`.
- **One self-run round (`onecrew auto run <PLAN> [--backend docker]`):**
  - It needs the Docker sandbox: a server reached over ssh, a `sandbox-docker.json` configuration and your Claude key. Without them it is refused `sandbox_unavailable`. `--backend` may be left out when the `auto` block names the sandbox.
  - A contract may carry an `auto` block: the lead model, one round (`max_rounds` is 1), at most 8 hours and 50 USD, and whether the checks run project code. `plan lint` reports an unsafe one: no `assignment` block, a scope that is too wide or holds files that steer the checks, or `record-minor` amendments.
  - The command runs only for a plan the owner approved, in the owner's own terminal; it is refused inside an AI session. One lead session works in the sandbox, which also gets the untracked files that are not ignored.
  - The work is brought home as one local commit by `onecrew-auto`, with no push, no tag and no git hook. Nothing is brought home when a key is found, a protected path or a path outside the scope changed, your own uncommitted changes are in the way, or the branch moved. Nothing is brought home either when the lead ends with an error or a quota refusal. A round stopped by a time or usage limit may still commit the partial work, so check the reported commit. A commit also stays when a later check fails.
  - The run then checks the milestones in order and stops at the first owner milestone, or at the first command milestone when the checks run project code. It ends as `waiting_owner`, `waiting_check`, `needs_question`, `failed`, `refused`, `quota` or `stopped`.
- **Advisor and lead, agreed or not:**
  - The approval card shows one short line when the advisor agrees, and starts with `BẤT ĐỒNG` (disagreement) when the advisor raises again a gap the lead declined, or the review is past the repair rounds.
  - `onecrew plan respond` keeps the first answer to each gap of a review; a different later answer is refused with `answer_conflict`.
  - The Slack bell for an approval now waits while the advisor's review is pending, while gaps are unanswered, or while a promised fix has no new revision yet; on a disagreement it rings at once.
  - The `assignment` block may hold `tiers` (easy, medium, hard), each with a one-line `when`, helper roles and optionally a lead model and a USD ceiling; they appear in the assignment summary. `plan lint` warns when a block with two or more roles has no `tiers`, and when a role has delegating or messaging tools.
- **Rehearsal of the owner's steps:**
  - A contract may carry a `rehearsal` block: each step the owner runs, the machine rehearsal of it with the same tool before the owner's milestone, and a table tying each step to tests and data groups.
  - `plan lint` warns about missing or weak rehearsal when the ledger has an owner-rules file. With `plans/dien-tap.json` set to `{"block": true}` under the state root, `plan propose` refuses a new contract that has these gaps.
  - Declining an advisor gap about the real trial or the test environment now needs evidence files with their sha256, with the switch on or off.
  - `onecrew rehearsal check --shot <png> --log <jsonl> --commit <ref> [--repo <dir>]` checks that a screenshot is not older than a commit and that an end-to-end log shows an app call, then an API call with the same trace and a 2xx status. It writes nothing.
- **The lead coordinates, helpers work:**
  - In a plan that edits files and declares roles (with owner rules present), every prompt carries a short line telling the lead to delegate. Once the plan is approved, the session hook also counts the lead's own file edits (not `.md` or `.txt`), diff reads and `unittest`/`pytest` runs. It reminds on the third of each kind, then every fifth; helper roles are not counted.
  - A helper that runs `plan propose`, `amend` or `respond` is told that this is the lead's job.
  - These are reminders. They block only with `plans/lead-chi-dieu-phoi.json` set to `{"block": true}` and the plan in enforce mode; `limit` in the same file changes the threshold.
  - `onecrew review template <PLAN> --milestone <id> --turn <turn>` prints the result form a reviewer must fill. `onecrew review check --file <result> --repo <dir> --turn <turn>` judges it against the commit and answers one `DAT` (pass) or `KHONG <code>` (fail) line.
- **Lead context and cost:**
  - In such a plan, once approved, the lead is reminded when its context passes 150 thousand tokens (compact and delegate reading) and 300 thousand (hand over to a new lead), at most three times each. It never blocks. Limits or `off` go in `plans/chi-phi.json`. The session-split reminder is no longer shown for these plans, also before approval and when the context reminders are turned off.
  - `onecrew track handoff make <PLAN> --next "<step>"` writes a handoff from the ledger and git, and refuses a dirty tree. `track handoff show <PLAN>` rejects it when the file was edited, the commit moved, the tree is dirty or the plan changed.
  - `onecrew track cost --file <session>.jsonl [--plan <PLAN>]` reports cost by role and model from the session logs, and with `--plan` names roles that ran another model than declared. Prices come from `plans/gia-mo-hinh.json` or a built-in table.

- **Lead role and cheap helpers (`onecrew init --lead-agent`):**
  - The lead of a plan that has an assignment no longer has file-editing tools: it coordinates and runs only `onecrew` commands, helper roles run the tests, and a change to a file goes through a helper role.
  - Claude Code's built-in general-purpose and Explore helpers run a cheap model and read only, instead of the lead's model.
  - A helper whose reply lacks the first summary line is made to write it again, at most twice.
  - `onecrew init --lead-agent` writes one key and one blocking entry into the project's own settings; `onecrew doctor` reports when they are missing.
  - `onecrew engine-role apply` applies a returned patch whole or not at all: a failed step puts every file back and the error is shown.
- **Model profile and the helper ladder (`onecrew engine-role profile | frame | next`, nothing written):**
  - `engine-role profile [--model <m>]` shows, per model, the line limit to ask for, learned from the ledger's return rows: it starts at 150, a cut or an over-long answer lowers it to 3/5, and three good answers in a row raise it by a quarter, kept between a floor of 40 and a ceiling of 300. The owner may set the floor, ceiling and context per model in `plans/ho-so-mo-hinh.json`; a broken file is refused.
  - `engine-role frame <PLAN> --role <r> --goal <text> [--files a,b] [--task <id>]` prints the frame a lead hands a helper for one task: mode, line limit, files and the declarations read from each file. Wrong input is refused.
  - `engine-role next <PLAN> --task <id>` gives the lead's next step after a helper's answer: done; a smaller limit after one failed call; split by file (by range of lines for a single file) after two in a row; another model the same role declares in `fallback_models` after three in a row; on a quota, or when no such model is left, a report to the coordinator, and it never hands the work to another role; a report to the coordinator after four in a row, on an error or a patch outside the scope, or after six calls. The lead never writes the work itself.
  - The helper ladder now keeps the role: when a call fails or runs out of quota it only names another model the same role declares, never a different role, and the lead makes the call; otherwise it says to report to the coordinator, who adds a role by amending the contract or asks the owner.
  - A Kiro answer the CLI cut is recorded as `truncated` with the number of lines it sent; no patch is taken from it, and the profile lowers that model's limit.
- **Unsafe self-run contracts are refused, not only reported:** `plan propose`, `plan amend` and approval refuse a contract whose `auto` block breaks one of the four lint rules (`auto_no_assignment`, `auto_scope_wide`, `auto_scope_control`, `auto_record_minor`) and name each code; `auto run` refuses such a plan with `auto_unsafe` before anything starts. A sound `auto` block is unchanged.
- **Known limits:**
  - The patch normalizing and the single resend apply only to write roles of `engine-role run`; a resend is a second engine call and costs again.
  - `auto run` works only with the Docker sandbox on a server reached over ssh, with your Claude key. A round stopped by a limit may still leave a commit of partial work.
  - `auto run` does one round only. When the checks run project code it stops at `waiting_check` before the first command milestone and has no command of its own to continue.
  - The key scan before bringing work home knows only some key formats (`sk-`, `sk-ant-`, `AKIA`, GitHub `gh*_` tokens); other secrets are not detected.
  - Tiers are only declared and shown; nothing enforces them during a run.
  - A declined gap counts as raised again only when the wording is close; a gap that is reworded heavily is not recognized.
  - `rehearsal check` looks at the PNG signature, the times and the log's shape, not at what the picture shows or where the log came from. Evidence for a declined gap is checked for existence and sha256, not for content.
  - The lead watch sees edits through the edit tools, `git` diff reads and `unittest`/`pytest` runs; edits made by shell commands and other test runners are not counted. Edits to `.md` and `.txt` files are not counted.
  - The context reminders never block. The built-in price table (21 December 2026) has three models; a model outside the table has no price and is left out of the total.
  - The lead gets no file-editing tools only when `onecrew engine-role apply` has written the lead file and `onecrew init --lead-agent` has written the agent key into the project's settings. Without them Claude Code runs the lead with every tool, and only `onecrew doctor` warns.
  - The agent key was tried only with Claude Code's `--settings` and project-only sources in a temporary folder, not with the real OneCrew hook in a live project, and the lead's MCP tools were not tried.
  - A lead can still write files through shell commands; only the lead watch notices, and it only reminds unless `plans/lead-chi-dieu-phoi.json` is set to `{"block": true}` with the plan in enforce mode.
  - A helper that cannot write the required first summary line is held back at most twice; the second hold was not tried once Claude Code has already marked the stop as a repeat.
  - `onecrew engine-role apply` also runs while the plan is only proposed, so the lead may be restricted before you approve it; nothing else changes (the files it writes only restrict the lead).
  - The saving is an estimate: moving helper roles from Opus to Sonnet is about 58 against 115 USD on a sample of 21/12 (up to about 28% of helper cost), with quality not measured.
  - The line limits (start 150, 3/5 after a cut, floor 40, ceiling 300) and the ladder steps are estimates, not measured on real work; the answer check is a pure function and was not run through the real Kiro, Codex and Claude engines.
  - A contract that already holds an unsafe `auto` block is not removed: it is refused when it is approved again and when `auto run` is called, and the owner rewrites it with `plan amend`. `auto run` was tried with a fake plan in a temporary folder, not with a real backend.
  - A role's `fallback_models` is read but not linted or allowed by the sandbox yet; on a quota the ladder normally reports to the coordinator (per-role fallback models are planned in 46).

## v2.5.0.dev44: the lead plans in at most two rounds, a plan reviewer that judges against the goal, release contracts, a Slack thread per task, outside reviews through role commands

- **The lead plans, at most two revise rounds, one approval request (`plan respond`, review rounds):**
  - `plan show` and the approval card count review rounds: a round is a revision with at least one usable plan review; asking again on the same revision adds none, an unusable answer neither counts nor erases one. At most 2 revise rounds, so 3 reviews; a 4th review is never refused, the card says "quá 2 vòng sửa".
  - New `onecrew plan respond <plan> --file <json> --author <model>` records the lead's answer to each gap of the latest usable review ({"responses": [{"gap": n, "action": "fixed"|"declined", "reason": "1-300 characters"}]}) as the event `plan.gaps_answered` (class A, informs only). A wrong file is refused and records nothing. It is not an owner verb and blocks nothing.
  - The approval card's plan-reviewer line shows "lượt soát k/3", puts the gaps the lead declined first, and after each gap "lead: đã sửa", "lead không sửa: <reason, 100 characters>" or "lead chưa trả lời". Cards of older events are unchanged.
  - Default plan reviewer: with no advisor pinned in the contract, no `--provider`/`--model`/`--auth`, and a Claude author of the revision (`author` or `content_author`), `plan advise` asks Kiro gpt-5.6-sol. Pins, flags and non-Claude authors work as before. When Kiro fails (not installed, out of quota, timeout, error) the advice is inconclusive and names Kiro and how to pin another reviewer; Claude is never called in its place.
  - The coordinator role template (version 2) has a "lead plans the work" part and the exchange role template (version 2) hands over only a goal brief.

- **The plan reviewer also judges against the goal (`plan advise`):**
  - The same single reviewer call now also names gaps against the pinned goal, from four angles that are hints, not rules: missing work, a real trial, the trial environment, and how two tasks interact. Q1 to Q3 are unchanged word for word.
  - The reviewer also sees the preconditions, the acceptance steps, the roles, the kind of check of each milestone, and up to 20 open contracts of the same repository (every worktree; other repositories are never sent, each contract lists at most 20 files, the number left out is stated).
  - `plan.advised` and its receipt now carry `gaps` (at most 8, each text at most 300 characters; an unknown angle becomes `other`). A broken gaps part makes the whole advice inconclusive; a gap never blocks approval. Older events without `gaps` still read and render as before.
  - The approval card has its own line `Người soát kế hoạch` with the provider and the model, at most 3 gaps and "và N chỗ thiếu nữa", and says "chưa soát khác hãng" when the review was not cross-vendor or not usable. `plan show` has all the gaps and `plan present` shows the same block.
  - Limit: the reviewer has no tools, so a gap can be vague.
  - Try it: `scripts/thu-soatkh.ps1` proposes the two sample plans of `examples/soatkh-ke-hoach-mau.json`, runs one real review and prints the receipt.
- **A release contract lists its works (`release` block, `onecrew release check`):**
  - The optional `release` block names each work (plan, 40 or 64 hex commit and tree, need; `project` when one name sits in two worktrees) on the latest owner-approved revision.
  - Read-only `onecrew release check <plan> [--ref <commit>] [--json]`: one text line per work, JSON on the last line, exit 0 only when every work passes; it writes nothing.
  - Three lint reminders (`release_trial_missing`, `release_work_no_trial`, `release_block_missing`) warn only; the lint exit code is unchanged.
  - `plan advise` carries the block and those reminders; Q1-Q3 stay the same. No new gate: a failing check never refuses approval or acceptance. See `docs/v2-release.en.md`.
- **The Slack bell: six fixes (`onecrew slack`):**
  - A message names the task by a readable name (a long name is cut at a space within 60 characters and ends with "…"), else the code at the start of the name, else the plan name, else "Việc". The position-based "Việc số N" is gone. The old block rules (paths, codes, addresses, keys, mentions) are unchanged.
  - When Slack refuses a message for a reason other than the network (wrong token, missing scope, wrong channel, an unknown code, HTTP 4xx) the run stops, the turn is not marked done and is sent again on the next run, so a fixed setup releases the blocked bells. A channel message refused after the private one is sent alone. A turn an older version marked failed is sent once more. `slack status` shows the last refusal code.
  - A task that stops a second time after a contract edit rings again: the stopped-turn key now includes the revision source.
  - One scheduled task per ledger, named `OneCrew Slack bell <16 hex of the ledger>`: `slack on`, `off`, `forget` and `status` act on this ledger's task only, so a second ledger no longer replaces or turns off the first. An old fixed-name task is removed only when it runs this very ledger.
  - `slack on` and `slack setup` now refuse, with a reason, when `LOCALAPPDATA` is not the account's real LocalAppData folder, instead of creating a task that never rings.
- **The assistant's last words reach the ledger (session hooks):**
  - The last message of each turn of a session that belongs to a running task is recorded in the ledger as a reply from the session to the lead (secrets and emails masked and cut like other exchange lines), so switching account or moving the coordinator to the command line no longer loses the report.
  - Two hooks running the same Stop write one line; a session not yet bound to a task writes nothing; the existing turn-end line is unchanged.
  - When a Stop carries no last message, the last text of the session log is read, only if the file is under the `projects` folder of `~/.claude` or `CLAUDE_CONFIG_DIR`, never through a link or junction.
  - The session log page (tokens, tasks) now finds the log in every Claude folder the hook knows; two logs with the same session id in two folders give a warning instead of a guess.
- **Outside reviews go through the role command (`engine-role`, `skills propose-file`):**
  - A shell command that calls `kiro-cli` or `codex` directly (full path, `.exe`, after `&&` or `;`, in PowerShell) gets a hook reminder to use `onecrew engine-role run` or `plan advise` instead, in every project that has `.onecrew`. Nothing is blocked.
  - The lead guide OneCrew writes for each task and the role list now carry the exact `engine-role run <plan> --role <role> --ask "..."` line for each Kiro or Codex role (a read role also with `--diff-file` or `--base`). Claude roles have no such line.
  - A review with a diff records the sha256 of the raw diff bytes (with `--base` also the full commit sha) and its first 12 characters in the label. The task page shows which patch each Kiro or Codex review read, in the reply entry itself.
  - A Kiro role can pin an approved skill (id and revision). New `onecrew skills propose-file <id> --file <SKILL.md>` proposes a written skill (approval is still `skills approve`). The run builds the skill into a local Kiro agent in a temp folder only (a review role gets read tools only) and the ledger and the page show the skill id and the first 12 characters of its sha. An edited, old, revoked or unapproved skill is refused before Kiro is called.
  - The first skill, `soat-khac-hang`, is the review scoring scale word for word (BLOCKER, SHOULD, NIT; a fail only on a BLOCKER).
- **A background sub-agent review now counts (acceptance report):**
  - A patch written by a Kiro role no longer stays "not reviewed" at acceptance when a background Claude sub-agent reviewed it: its hand-back message (starting `[Subagent hand-back]`) is read like a return to find its review line.
  - It counts only when the same session called that agent earlier, the message comes after the patch, and it is from a sub-agent of the right role and source; anything else is ignored. It adds no delegation or work, and the ledger is not changed, so older rows count when read again.
  - No new gate, rule or owner verb.
- **Slack as a team: one thread per task (`onecrew slack setup --threads on`):**
  - The channel gets one status message per task (its name and state, such as waiting for you, AI working, done at 17:05) that is edited in place when the state changes.
  - Inside the thread each line is one Vietnamese sentence from a role with its English name, the model running the role and "(AI)", for example `Developer 1 · Kiro grok-4.7 (AI)`; the verifier is `Verifier · OneCrew`. The vendor and model come from the contract, so a changed contract changes the name; a role with no model in the contract shows none (PM and Coordinator).
  - Text is only the safe result sentence, filtered text or a fixed sentence; no path, command, hash, link, approval words or mention.
  - Bells are as in dev43 (private message and channel message that mentions you, sent first); in the thread the Coordinator line says "Tới lượt bạn" with no mention, so the phone does not ring for AI talking to AI.
  - Off by default; only you turn it on or off: `slack setup --threads on|off` (sends one test thread), `slack preview --threads` (no network, no token), `slack status` counts thread lines sent, seeded, failed and unknown. It needs the Slack scope `chat:write.customize` and a reinstall of the app; setup names the scope if it is missing.
  - At most one send per line, at most 20 lines per run, 1.1 seconds apart; a refused line is sent again next run. The first turn-on sends nothing back from the past. A thread whose head message is gone or older than 85 days is replaced by a new one.
- **Install and doctor fixes for three dev43 known limits (`onecrew doctor`, `onecrew init`):**
  - `doctor` no longer fails approval from chat only because the hook runs under another machine folder (the development machine versus the real one): the rules that depend on the machine are compared by kind, and a note says what differs.
  - When a rule is missing, the `doctor` warning or failure names the exact command to run for that settings file instead of a general hint.
  - `onecrew init` without options now also refreshes the settings file that holds the hook, including the shared one. After a runtime change run `onecrew init` again in every project that uses it.
- **Known limits:**
  - A Slack message that Slack may have received, but whose answer was lost to a network break, is still never sent again (at most one send per turn).
  - A message Slack keeps refusing blocks the later bells until you fix the cause; `onecrew slack status` names the refusal code.
  - After upgrading, run `onecrew slack on` once (the scheduled task name changed); `slack status` says stale until then. The bot token is still shared by all ledgers: `slack forget` revokes it for every ledger.
  - Two turns of one session that end with exactly the same words record one line.
  - A Claude folder outside the ones the hook knows (for example on another machine) is still not read; a silent or dead assistant is still not reported.
  - A direct call to `kiro-cli` or `codex` still works and still does not enter the ledger; the hook only reminds, it does not block.
  - A Kiro or Codex review with a patch mark is still not counted as "reviewed" at acceptance; only a Claude review by a sub-agent counts, as before.
  - A diff edited by hand by a few lines gets a different mark and is not tied to the original patch.
  - If the hook missed the call row (a restart, an error), a correct hand-back is not counted and the report stays "not reviewed", the safe side. Ledger rows are not authenticated: the rule stops forgetting, not forging.
  - Slack threads are off by default; you turn them on with `onecrew slack setup --threads on` and must reinstall the Slack app with the new scope `chat:write.customize`. Nothing can be answered from Slack (no buttons), and a role cannot be @-mentioned.
  - A thread line is lost if the machine stops exactly while sending (`slack status` counts it). PM and Coordinator show no model in the sender name because the contract names none.
  - Editing a message while keeping the sender name and icon, and whether a mention inside a thread rings the phone, were tried only on a test workspace.
  - When a hook runs under another machine folder, the project deny rules cover the project registry of the old machine folder; the doctor note says so, and running `onecrew init` again in the environment the hook runs in clears it.
  - A project whose hook sits in both the project and the shared settings file gets both refreshed, but the hook still runs twice on each click (a separate fault, not fixed here). `onecrew init` without options can now change the shared settings file (usually committed); it still asks yes or no and keeps a backup.
  - The release block of a contract is in the program of this release, but the ledger commands that approve and run this release are still the previous version, which does not know the block: it is first used for real from the next release, once the machine runs this one.
  - The lead may review more than two rounds: the card only says it went past two rounds and blocks nothing. A long reason is shown in full only by `plan show`.
  - When Kiro fails on a plan written by Claude, the review is inconclusive and is not handed to Claude; each plan adds at most one Kiro call (Kiro credits end on 25 December).
  - The plan reviewer has no tools, so a gap can be vague or differ between runs; the lead may skip a gap (you see it on the card) and a gap never blocks approval.
  - The reviewer prompt is longer (about 19,000 characters more for 20 contracts of 20 files each); a Kiro prompt above 16,000 characters goes through standard input, a path not verified end to end.
  - Nothing blocks a release when the lead skips `release check`; a release contract can still be approved without a trial section, with only a lint reminder.
  - A release of more than 20 works must be split into two release contracts; a release block names trial codes only, it does not build, install or run anything yet.

## v2.5.0.dev43: a phone bell on Slack, a new task page, worktrees that need no init, one-click approval, a clearer README

- **A bell on your phone:**
  - `onecrew slack` sends one private message and one channel message that mentions you, through a Slack app you create, when a task starts waiting for you: approve a revision, answer a question, try and record a milestone, accept, or look at a stopped task.
  - A message is one fixed sentence built from a status, a number, a time and a task name that passed an allowlist. It holds no question, no words of yours or of an AI, no path, no link and no mention other than yours. It has no buttons, and Slack sends nothing back.
  - `slack token` reads the bot token hidden and keeps it in Windows Credential Manager. `slack setup` saves the channel and your user id and sends one test message to each. `slack on` creates a Windows scheduled task that runs every minute, hidden. `slack preview` prints the exact text that would be sent now, with no network. `slack status` shows the task, the last run and the counts. `slack off` turns the task off and keeps the token. `slack forget` revokes the token with Slack and deletes the token, the task and the sent table.
  - `token`, `setup`, `on` and `forget` are your own commands: an AI session is refused. They are added to the owner verbs and to the deny rules, so run `onecrew init` again in a project to get the new rules.
  - Each turn is sent at most once. The first time it is turned on it sends a single private message (not in the channel) with the number of tasks already waiting. Nothing is written to the ledger; the configuration and the sent table are in your local application data folder, outside the ledger and outside the virtual environment. The steps to create the app are in `docs/SLACK.en.md` (Vietnamese: `docs/SLACK.vi.md`).
- **A new task page (`onecrew track serve`):**
  - The task list is in three groups: needs you, AI at work, done lately. A task opens with whose turn it is, five steps (approve, work, check, independent review, your try), a table of who handed what to whom, and then the rounds of approval and checking, newest first. A check that failed on an earlier version is no longer hidden.
  - A helper role is asked to open its last reply with one line, `Kết quả: <one sentence in Vietnamese>`, and the page shows that sentence. A reply without the line is shown by its first words, in italics, with secrets and paths masked. The request is added to the hook's reminder only for a plan that edits files.
  - The older task page is kept, folded at the bottom. The page only reads: you still answer in the AI session.
- **Worktrees that need no `init` (`git worktree add`):**
  - A linked worktree of a checkout that already ran `onecrew init` now finds that checkout's state root and hook. `onecrew doctor` in the worktree passes when the hook of the main checkout and your user hook both pass, and approval from chat works there.
  - Nothing changes for a worktree with its own `config.json`, for a checkout that never ran `init`, or for an ordinary clone. The state root is taken only when the registry that `init` wrote outside the project names the same one.
- **Approve an ordinary plan with one click:**
  - `onecrew owner card <plan> --revision N` reads the ledger only and prints a short approval card. The AI puts the card in the Claude Code plan box. The box appears only when the card is exactly what the ledger gives now, the plan is ready and you typed a turn in the last 15 minutes.
  - Click "Accept and use auto mode" (or "Accept"): the plan is approved and enforced. "Reject" records nothing.
  - A plan that edits the approval machinery itself (chat approval, hooks, ownership, install, settings, CLAUDE.md, owner rules) gets no box: you type your own approval words as before.
  - Turn it on per project with `onecrew init --box on`; `doctor` fails when only one of its two entries is there. The owner-rules template gains a rule for it.
  - `onecrew init` no longer writes a deny rule on every folder named plans, which had stopped Claude Code from saving its own plan file and kept the box from approving; it removes that old rule and keeps your own rules, and the ledgers are still protected one by one. A second plan in a project that already has an enforced plan can now be approved by one click too: the hook lets Claude Code save its own plan file. Run `onecrew init --box on` again in each project that turned the box on; `doctor` fails until you do.
- **A clearer README:**
  - Both README pages are rewritten around what you get: a picture of an edit that is blocked, an animation of the task page, a short "Also included" section, and a limit written next to each claim. The longer text stays on the overview page.
- **Known limits:**
  - Any program running under your Windows account, an AI session that tries to get around the refusal included, can read the token in Credential Manager. An AI session can read the configuration and the sent table, which hold no token.
  - The delay is about one minute, and one run sends at most 10 new turns. A bell can rarely be lost when the network ends a send; `slack status` counts it as unknown and it is never sent again.
  - After a runtime upgrade, run `slack on` again; `slack status` says when the task points at another runtime.
  - Accept also changes the permission mode of the session. The buttons "Accept", "Accept and allow edits" and "Revise..." were not measured. An Accept less than 2 seconds after the box opened is refused, managed settings are not read, and the box is not a security boundary.
  - Your own owner-rules file is not changed by the upgrade: add the new rule from the template yourself.
  - A new worktree has no deny or ask rules of its own: it relies on the user hook and the plan. A worktree that an AI session makes around an initialised checkout inherits the state root too, and a worktree's own `config.json` still wins.
  - `doctor` in a linked worktree fails when the hook of its main checkout does not pass. After this upgrade run `onecrew init` again in that checkout: it also writes the new deny rules for the Slack owner verbs.
  - The Vietnamese result line is a request to the helper role, not a check. A role that skips it is still shown, by its own words.
- **Known limits of this release, fixed in the next one:**
  - Approval from chat and the owner card are refused while `doctor` says the hooks differ from what `onecrew init` would write. Some of those rules depend on the folders of the machine (the local application data folder and the Claude folder), so run `onecrew init` in the same environment the hook runs in. A project initialised from a shell with other folders, such as a development shell, is reported as different.
  - After you move a machine or a project to another runtime, run `onecrew init --box on` again in every project; until then `doctor` reports the hooks as different and approval from chat and the owner card are refused.
  - A project whose hook is in `.claude/settings.json` (the shared file) needs `onecrew init --box on --shared`. Without `--shared`, `init` writes `settings.local.json`, leaves the shared file alone, says nothing needs changing, and `doctor` still warns.
  - Slack bell: the task name in a message is often replaced by "Task number N", because a name longer than 60 characters or with unusual characters is stopped by the filter. N is the place in the list: it changes when another project gets a task, and it is not shown on the task page.
  - Slack bell: when Slack refuses a send (missing permission, expired token, the bot was removed from the channel, a short Slack error), up to 10 turns are recorded as failed and are never rung again, even after you fix the configuration. When `onecrew slack status` shows a failure count above 0, open the task page to see which tasks are waiting.
  - Slack bell: a turn whose send is cut by the network is not sent again; `slack status` counts it as unknown. A task that stops, whose contract you amend, and that stops a second time does not ring the second time.
  - Slack bell: the whole machine has one scheduled task. Turning the bell on for a second state folder silences the first, and `slack off` or `slack forget` for one folder turns the bell off for all of them: use the bell for one state folder only.
  - Slack bell: run `onecrew slack setup` and `onecrew slack on` only in an ordinary terminal. From a shell that sets another local application data folder, the task still runs every minute but never rings.
  - The waiting time on the task page counts from the last update of the task, not from the moment it started waiting, and an AI session can run `slack off`.

## v2.5.0.dev42: roles run by Codex or Kiro, a lead-and-helper-role check, a short README

- **Roles run by Codex or Kiro:**
  - A role of the assignment block may name `codex` or `kiro` as its engine, with a model. `onecrew engine-role run <plan> --role <name> --ask "<work>"` runs that role for an approved plan.
  - The engine is given the request, the files you name and a diff, and only reads. A role that may edit answers with a patch: OneCrew checks it against the paths the plan owns and keeps it outside the project. Nothing is applied; the lead does that.
  - Each call is recorded on the plan: what was asked, what came back and, for Codex, the tokens used.
- **Lead and helper roles:**
  - `plan lint`, `propose`, `amend` and `approve` warn when a plan that edits files names no helper role.
  - `plan report` and `plan present` say whether the recorded work was delegated, and whether a Claude sub-agent has judged each patch from Codex or Kiro.
  - A switch, off by default, turns the warning into a refusal: with `{"require": true}` in `plans/lead-subagent.json` in the state folder, such a plan cannot be proposed or amended, and a plan with edits but no delegation, or with an unjudged patch, cannot be accepted.
- **Short README:**
  - Both README pages are short. The longer text moved to new overview pages, and the pictures were taken again from invented data.
- **Known limits:**
  - Read-only mode binds only the commands the Codex or Kiro model asks to run; the engine still writes its own folder and can read what your account can read. Calls use your own Codex or Kiro quota.
  - A patch that passes the checks can still be wrong, and a report from an engine is advice, not a verdict. Masking catches known secret forms only; the patch file is kept unmasked outside the project.
  - Engine roles do not run inside a sandbox run.
  - The delegation check asks for at least one delegation and a judgement of each patch from Codex or Kiro, nothing more. Its records are not authenticated, it sees nothing in a session that is not observed, and a file changed by a shell command does not count as an edit.
  - With the switch on, an amendment of a running plan that names no role is refused until it names a role.

## v2.5.0.dev41: sandbox key stored once, sandbox runs read to the end, approval from chat, the conversation of a sandbox run

- **Sandbox key stored once:**
  - `sandbox run` keeps the sandbox Claude key in Windows Credential Manager and reuses it. It asks again only when the key is missing, older than the number of days you chose, refused by the service (401/403), or when you ask for a new one.
  - `sandbox key show`, `sandbox key new` and `sandbox key forget` manage it.
- **A sandbox run is read to the end:**
  - `sandbox run` reads the lead until its output ends, so a lead turn that follows an earlier result is no longer lost. A lead that stays silent after its ending result is stopped and the run still counts as done; time, token and model limits keep applying.
  - Messages the app puts into a chat (side-session events, cross-session notices, agent messages) are recorded as exchanges, not as your words.
- **Approval from chat:**
  - An AI session may run one single command, `onecrew owner approve`, with the words you typed. The app shows its Allow box and you decide there; a chain or any other form is refused.
  - Scheduling tools cannot carry an owner command into a later turn, and session transcript files cannot be written by the session. Run `onecrew init` again to add the ask rule.
- **What a sandbox run said:**
  - `sandbox run` records the lead's delegations, the reports of the roles and the lead's closing words, with secrets masked. The assignment block of the plan page shows them as a conversation.
- **Known limits:**
  - The hook reads commands as text: a path that a program computes while it runs is left to the plan's own rules.
  - Approval from chat is not a security boundary: a session that deliberately works around the hook can still record an approval.
  - Projects initialised before this release must run `onecrew init` again; until then they have no Allow box.
  - Any program running under your Windows account, including an AI session, can read the stored sandbox key.
  - Secret masking catches known forms only; treat a recorded conversation as sensitive.

### Earlier README wording about the tracking page pictures

These lines described pictures of an invented job split among several workers, a view a plain Claude Code session does not show.

- **See what waits for you:** the work list counts the tasks that need you and shows which agent jobs are running or finished.
- **Look behind "done":** the page can show a job split among several workers: who was given which file, the recorded diff, the merge and the QA verdict.
- **What ran:** this older dashboard example illustrates recorded worker activity. The reviewed assignment workflow above is available since dev39. The picture alone cannot establish who dispatched or merged any work.
- Animation: choosing "Fix the login error" in the work list opens the job, then the diff of login.py is unfolded
- Work list of the tracking page: two tasks need you, four agent jobs and three sub-agents of a lead session
- Job page of "Fix the login error": QA passed, two Claude workers were assigned a file each, and the diff of login.py is open

## v2.5.0.dev40: Claude memory in worktrees, a record of each memory write, a memory reminder at session start

- **Claude memory in worktrees:**
  - In a git worktree, the hook now lets an AI session write the memory folder Claude Code really uses, the one named after the main checkout; the folder named after the worktree is no longer writable. Paths longer than 200 characters and `CLAUDE_CONFIG_DIR` are handled the way Claude Code names its memory folder.
- **A record of each memory write:**
  - Each Write or Edit of the project's Claude memory leaves a hook record with a short excerpt of the text written. A shell command that writes the memory is refused in enforce mode and recorded in log mode.
- **Memory reminder at session start:**
  - A session opened under a contract is told that Claude memory is a note, not an approval, and sees the memory files changed since the previous session; a changed file with no recorded write is marked.
- **Upgrade script:** `scripts/upgrade-onecrew.ps1 -Apply` no longer rolls back on a machine whose Claude settings lack the deny rules that `hook user install` added in 2.5.0.dev39; it now accepts exactly the rules the new runtime declares.
- **Known limits:**
  - Memory written outside a contracted session, by an interpreter (`python -c`) or a script, or by Claude Code itself, leaves no record of that write.
  - The reminder is only a reminder: a model can still trust a memory line.
  - The main checkout is found by reading the worktree's `.git` file; a `.git` file or a link planted to point elsewhere moves the allowed memory folder with it.
  - Plans exported before this release still treat the worktree-named memory folder as a scratch place until they are exported again.

### As published in the README

- **Claude memory in worktrees:** in a git worktree the hook lets an AI session write the memory folder Claude Code really uses (named after the main checkout), not the one named after the worktree; long paths and `CLAUDE_CONFIG_DIR` are handled as Claude Code does.
- **A record of each memory write:** each Write or Edit of the project's Claude memory leaves a hook record with a short excerpt; a shell command writing the memory is refused in enforce mode and recorded in log mode.
- **Memory reminder:** a session opened under a contract is told that memory is a note, not an approval, and sees the memory files changed since the previous session.
- **Upgrade script:** `scripts/upgrade-onecrew.ps1 -Apply` no longer rolls back on a machine whose Claude settings lack the deny rules that `hook user install` added in 2.5.0.dev39; it now accepts exactly the rules the new runtime declares.
- **Known limits:** memory written outside a contracted session, by a script, or by Claude Code itself leaves no record; plans exported before this release still treat the worktree-named memory folder as a scratch place until they are exported again.

## v2.5.0.dev39: observation import that no longer stalls, deny rules for Claude settings and extensions, assignment part one, Docker sandbox backend, clone history

- **Observation import that no longer stalls:**
  - Importing session observations no longer stalls the ledger: the import stops at a time limit between batches and picks up the rest on the next run, without losing a line. `onecrew doctor` reports the observation backlog and the import index.
  - The Sessions "All" page and the overview stay fast while the tracking page is left open; an old question of a replaced revision or of a finished task no longer counts as needing you.
- **Deny rules for Claude settings and extensions:**
  - AI sessions can no longer edit your Claude `settings.json`, `settings.local.json`, plugins or dev-mods folders: `onecrew hook user install` adds those deny rules, and OneCrew's existing path deny rules are written in a form Claude Code matches, so they take effect even without a contract. Reading stays allowed. The rules apply once you run `onecrew hook user install` again, or `onecrew init` again in each repository.
- **Assignment, part one:**
  - A contract can carry an assignment block: OneCrew drafts a guide and a role list for you to approve, with a review folder outside the repository. `onecrew sandbox run` runs the lead in a sandbox, records each role change and each sub-agent call with its model, and the task page shows them in an Assignment block.
- **Docker sandbox backend:**
  - With `onecrew sandbox run --backend docker` the lead runs in a Docker container on a server you choose: no root, no added capabilities, memory and process limits, network only through an allow-list proxy. The Claude key comes only from a PowerShell window you open yourself.
- **Clone history:**
  - A daily workflow keeps the repository's clone counts (`docs/clone-traffic.md`).
- **Known limits:**
  - Claude sessions started outside OneCrew's sandbox run still run without a sandbox.
  - OneCrew's hook does not run inside the container: a write outside the contract's files is caught only by the final check.
  - The lead cannot add role files under `.claude/agents`, and role files are not reloaded during a session; new or edited roles go to a file in the work folder and are called through the general helper.
  - Without a contract, code run through an interpreter (`python -c`) can still write those Claude folders, and an installed extension still runs and can get around both the hook and the deny rules.
  - The cost cap stops a run only after the call that crossed it has started; costs are reported in total and per model, not per role.
  - While a Docker run is going, anyone with root or Docker access on that server can read the Claude key; revoke the key after each run.
- **Packaging:** added `onecrew.v2.assignment`, `onecrew.v2.sandbox_run`, `onecrew.v2.sandbox_docker` and `onecrew.v2.sandbox_docker_assets`.

### As published in the README

- **Observation import that no longer stalls:** importing session observations stops at a time limit between batches and picks up the rest on the next run, without losing a line; `onecrew doctor` reports the observation backlog; the Sessions and overview pages stay fast while the tracking page is left open, and an old question of a replaced revision or a finished task no longer counts as needing you.
- **Deny rules for your Claude settings and extensions:** AI sessions can no longer edit your Claude settings, plugins or dev-mods folders; `onecrew hook user install` adds those deny rules, and OneCrew's existing path deny rules now take effect even without a contract. Reading stays allowed.
- **Assignment, part one:** OneCrew drafts a guide and a role list for you to approve, then `onecrew sandbox run` runs the lead in a sandbox and the task page shows each role change and sub-agent call.
- **Docker sandbox backend:** with `--backend docker` the lead runs in a Docker container on a server you choose, without root and with network only through an allow-list proxy; you type the Claude key in your own PowerShell window.
- **Clone history:** a daily workflow keeps the repository's clone counts (`docs/clone-traffic.md`).
- **Known limits:** Claude sessions started outside OneCrew's sandbox run still run without a sandbox; OneCrew's hook does not run inside the container, so a write outside the contract's files is caught only by the final check; while a Docker run is going, anyone with root or Docker access on that server can read the Claude key, so revoke it after each run.

## v2.5.0.dev38: agent exchange records, one shared gate for exchange records, advisor and approved revisions, multi-session runs, tracking pages for multi-session work, README pictures

- **Agent exchange records:**
  - With session observation on, the hook records what agents say to each other in the ledger, masked and cut to a bounded length; the Sessions page shows an Exchanges panel.
- **One shared gate for exchange records:**
  - Every writer, the hook and the parts runner included, checks, masks, cuts and records exchange records through one shared gate.
- **Advisor and approved revisions:**
  - Owner-approved and machine-recorded revisions have a known source, so the advisor no longer reports missing owner words for a revision the owner approved; it compares with the last owner-approved revision.
- **Multi-session runs, first step:**
  - A contract can record how the work is carried out; an adapter declares what it supports and is refused anything it did not declare; `onecrew parts run|show|recover` runs the parts of an approved plan as parallel Claude sessions under one lead and settles a run whose controller crashed.
- **Tracking pages for multi-session work:**
  - The task page shows the runs of a plan and each part's exchange, the work list groups part tasks by run, the overview has a card for plans with runs, and a plan under contract shows its parties and a screen for each review, in English too. The ledger records part titles, tokens, and why a run stopped.
- **README pictures:**
  - The README shows the tracking page with pictures and short animations from an invented sample ledger, and says that automatic assigning and merging is still being built.
- **Known limit:**
  - The parts runner starts each Claude session (`claude -p`) under your account with file edits and Bash allowed without prompts; there is no sandbox yet.
- **Packaging:** added `onecrew.v2.adapters`, `onecrew.v2.execution`, `onecrew.v2.session_runner`, `onecrew.v2.exchange` and `onecrew.v2.tracking_parts`.

### As published in the README

- **Agent exchange records:** with session observation on, the hook records what agents say to each other (hand-overs, replies, messages) in the ledger, with secrets masked and each text cut to a bounded length; the Sessions page shows them in an Exchanges panel.
- **One shared gate for exchange records:** every writer, the hook and the parts runner alike, checks, masks, cuts and records exchange records through the same gate.
- **Advisor and approved revisions:** the advisor no longer reports a missing source for your words on a revision you approved, and it compares a new revision with the last one you approved.
- **Multi-session runs, first step:** a contract can record how the work is carried out; an adapter declares what it supports and is refused anything it did not declare; `onecrew parts run|show|recover` runs the parts of an approved plan as parallel Claude sessions under one lead, and settles a run whose controller crashed.
- **Tracking pages for multi-session work:** the task page shows the runs of a plan and each part's own exchange, the work list groups part tasks by run, the overview has a card for plans with runs, and a plan under contract shows its parties (who gave work to whom) and a screen for each review, in English too; the ledger records each part's title, its tokens, and why a run stopped.
- **README pictures:** the README shows the tracking page with pictures and short animations captured from an invented sample ledger, and says plainly that automatic assigning and merging of work is still being built.
- **Known limit:** the parts runner starts each Claude session (`claude -p`) under your account with file edits and Bash allowed without prompts, and there is no sandbox yet; run it only on a project you are ready to let it change.

## v2.5.0.dev37: English and Vietnamese tracking pages (#65), approval only for real decisions (#66), temp-folder test ledger (#67), owner-granted model list (#68), worker job page (#69), unregistered-worktree session recording (#70), sessions and sub-agents (#71), approved vs machine-recorded revision (#72), English default and language switch (#73)

- **English and Vietnamese tracking pages (#65):**
  - Every tracking page can be read in English or in Vietnamese (`lang=en`, `lang=vi`); what people wrote is shown as written. See `docs/tracking-language.vi.md`.
- **Approval only for real decisions (#66):**
  - A contract may also declare `owner_gate`: minor amendments are recorded without waiting for approval, and internal work that passed is confirmed together with `plan batch` and `owner batch-confirm`; without it nothing changes. See `docs/chu-bam-khi-quyet.vi.md`.
- **Temp-folder test ledger (#67):**
  - The shared test fixture keeps its ledgers in the temporary folder. Tests only.
- **Owner-granted model list (#68):**
  - A contract may also declare `models`; a reviewer, advisor or sub-task using a model outside the list is refused before it is called. See `docs/model-chu-cap.vi.md`.
- **Worker job page (#69):**
  - The page shows the files each step produced (before and after SHA, bounded diff), the version each check looked at, the shared budget, and the granted and observed model.
- **Unregistered-worktree session recording (#70):**
  - Session observation also records a session working in an unregistered worktree that has the export of a running plan.
- **Sessions and sub-agents (#71):**
  - Reading a file no longer attaches a session to a job; the work tab lists the sub-agents of the lead sessions.
- **Approved vs machine-recorded revision (#72):**
  - Where an approval is shown it is the owner's only, and a machine-recorded revision is named separately; acceptance is refused while a record has not been seen by the owner.
- **English default and language switch (#73):**
  - Pages are in English by default, with an "English · Tiếng Việt" switch the browser remembers and no question on open; `onecrew init --lang en|vi` saves the choice.
- **Packaging:** added `onecrew.v2.amend_gate` and `onecrew.v2.tracking_text`.

<a id="v250dev36-lệnh-nâng-cấp-cho-máy-khác-nangmay-lỗi-đọc-git-không-còn-thành-không-có-test-baovetest-trang-công-việc-của-worker-trangcv-nhận-ba-bản-cli-đang-cài-clipin-hai-sửa-test-a1a2"></a>

### As published in the README

- **English and Vietnamese tracking pages (#65):** the tracking pages can be read in English or in Vietnamese (`lang=en` or `lang=vi`); what people wrote is shown as written.
- **Approval only for real decisions (#66):** a contract may declare `owner_gate`, so minor amendments are recorded without waiting for you and internal work is confirmed together on one page; without it every amendment and acceptance waits as before.
- **Temp-folder test ledger (#67):** running OneCrew's own tests now keeps the ledgers they create in the temporary folder.
- **Owner-granted model list (#68):** a contract may list the allowed `models`; a reviewer, advisor or sub-task using a model outside the list is refused before it is called.
- **Worker job page (#69):** the task detail page shows the files each step produced with their before and after fingerprints and a bounded diff, which version each check looked at, the shared budget, and the model that was granted and the one observed.
- **Unregistered-worktree session recording (#70):** with session observation on, a session working in an unregistered worktree that holds an active plan is now recorded.
- **Sessions and sub-agents (#71):** reading a file no longer attaches a session to a task, and the work tab lists the sub-agents of the lead sessions.
- **Approved vs machine-recorded revision (#72):** the approval shown is the one you gave, a machine-recorded revision is named separately, and acceptance is refused while a recorded change has not been shown to you.
- **English default and language switch (#73):** the tracking pages are in English unless you choose otherwise, with an "English · Tiếng Việt" switch the browser remembers; `onecrew init --lang en|vi` saves the choice.

## v2.5.0.dev36: Command to upgrade the machine for another device (NANGMAY). The error in reading git is no longer “no tests” (BAOVETEST). The worker’s work page (TRANGCV). Three versions of CLI are installed (CLIPIN). Two tests have been fixed (A1A2).

- **NANGMAY, Install and upgrade on other machines:**
  - `scripts/upgrade-onecrew.ps1` Install or upgrade: Only testing is done by default. `-Apply` actually performs the installation. `-Rollback -Apply` Returns the last upgrade. Instructions to start using this script are `docs/GETTING-STARTED.en.md`.
- **BAOVETEST, Error in reading Git:**
  - Reading HEAD results in an error where the list of tests becomes empty: `plan lint` alerts `owned_tests_unknown`. The hook refuses to modify the file, as if it were a test within the scope of (`existing_test_unknown`), until the file can be read. See `docs/cam-sua-test-cu.vi.md`.
- **TRANGCV, Page of Worker’s Work:**
  - This page tracks the progress of each worker, the number of runs, and the results related to the plan. It also provides a summary of the deliverables. The headings indicate whether a worker has made mistakes or if the results are unclear.
- **CLIPIN, 3 copies of CLI are currently installed:**
  - `provider doctor` has correctly received three chains `codex-cli 0.171.0`, `2.1.331 (Claude Code)`, `kiro-cli 3.5.0`. Each of these copies has a proof file in `docs/`. The other copies have still been rejected. Script checks: `scripts/verify_provider_cli.py`, `scripts/verify_kiro_cli.py`.
- **A1A2, two tests to be performed:**
  - The verification process for `tests/test_g1_core.py` involves receiving the development version of each line of code. Additionally, tests are performed during `plan lint`, when two warnings from LINTTEST and VER60B are reported at the same time. The product code remains unchanged.
- **Packaging:** Five more modules added `onecrew.v2.tracking_activity*`.

<a id="v250dev35-mẫu-prompt-có-phiên-bản-qlmau-nhắc-tách-phiên-tachphien-sổ-quyết-định-của-chủ-theo-repo-sqd-cấm-sửa-test-có-sẵn-linttest-đo-ca-đỏ-nền-ngay-trong-lượt-kiểm-ver60b-một-trang-theo-dõi-nhiều-sổ-tranggop-mẫu-vai-đi-cùng-gói-cài-goivai-bản-xuất-kế-hoạch-khớp-sổ-banxuat"></a>

### As published in the README

- **NANGMAY:** one script, `scripts/upgrade-onecrew.ps1`, installs or upgrades OneCrew on another machine; it only says what it would do until you add `-Apply`, and `-Rollback -Apply` puts the last upgrade back.
- **BAOVETEST:** a failed git read no longer counts as "this project has no tests to protect": `plan lint` warns, and the hook refuses to change files that look like tests until the list can be read again.
- **TRANGCV:** the task page shows what each worker did, names a worker that failed or whose result is unknown in its headline, and shows what a review concluded.
- **CLIPIN:** `codex-cli 0.171.0`, Claude Code `2.1.331` and `kiro-cli 3.5.0` are accepted, each with an evidence file from a real run; other versions are still refused.
- **A1A2:** two test fixes: the packaging check accepts a dev build of any line, and a new test shows that one `plan lint` run reports both of the new test warnings.

## v2.5.0.dev35: The prompt has a version (QLMAU); it reminds to separate the sessions (TACHPHIEN); the decision logs for the owner according to the repo (SQD); it is forbidden to modify the existing tests (LINTTEST); it checks the background color immediately during the verification process (VER60B); one page for tracking multiple logs (TRANGGOP); the template for accompanying roles in the package (GOIVAI); a plan output that matches the logs (BANXUAT)

- **QLMAU, the prompt template has a version:**
  - Each template (task assignment, payment, six roles) begins with the line `onecrew-mau: ten=<tên> phien-ban=<số>`; the line `reminded` appears at the end of the task description, indicating the version of the template being used. The label for the template is located at the end of the task description.
  - `onecrew mau list` and `onecrew mau lint` read only sample files. See `docs/mau.vi.md`.
- **TACHPHIEN, note for separation of sessions:**
  - `hook prompt` reminds to start a new session when the context becomes large, or when the buffer memory is exceeded, or when the plan moves to a new stage. It is only reminded, and each session can be reminded up to 3 times. See `docs/tach-phien.vi.md`.
- **SQD, records of decisions made by the owner according to the repo:**
  - `onecrew decision add|list|show` (in the command that has been installed) records decisions within the scope specified; in accordance with the instructions given by the owner. It is effective when the list of decisions is opened. Regular plans for tasks that do not involve decisions should be noted, without being blocked. See `docs/quyet-dinh-chu.vi.md`.
- **LINTTEST, prohibited to modify existing tests:**
  - `plan lint` warns `owned_covers_existing_tests`; the hook refuses to modify the tests that are already in HEAD, unless the contract level is `authority {"edit": true, "edit_tests": true}`. See `docs/cam-sua-test-cu.vi.md`.
- **VER60B, patching the "false pass" hole in the verification kit:**
  - Template for `--base` and the red background check on the root node during the inspection process; `plan lint` indicates when the inspection script mentions a pre-stored background file (just an indication).
- **TRANGGOP, a page with multiple ledgers:**
  - `onecrew track open --so <sổ>` (or `track serve`) to view other ledgers of the machine on the same page; all open ledgers are read-only. See `docs/trang-gop.vi.md`.
- **GOIVAI, template for roles along with the installation package:**
  - The six templates are `onecrew/templates/role-*.md`. Therefore, the machine only has enough copies of the eight templates available in `onecrew mau list`. The template in `<dự án>/docs/vai3` wins against the same-name template from the package. See `docs/mau.vi.md` for more details.
- **BANXUAT, draft of the reconciliation plan:**
  - The acceptance and `owner close` record the output for the hook; `doctor` indicates that the output still holds the repo, while the ledger has been completed. The expired output is released when the repo’s ledger confirms that it has been accepted or closed. See `docs/ban-xuat.vi.md`.
- **Packaging:** Add `onecrew.v2.tach_phien`, `onecrew.v2.sqd`, `onecrew.v2.tracking_gop`, and six files labeled `onecrew/templates/role-*.md`.

<a id="v250dev34-26112026-plan-thường-trực-và-nhắc-lời-giao-việc-gsdp-a-mô-hình-3-vai-vai3-quan-sát-phiên-giữ-tóm-tắt-giao-việc-qsat-trang-theo-dõi-ở-địa-chỉ-cố-định-url9692-nhãn-vai-cho-việc-con-nhanvai-danh-sách-task-đọc-được-tentask-lệnh-chủ-đóng-việc-cũ-dongviec"></a>

### As published in the README

- **QLMAU:** every prompt template carries a name and a version; `onecrew mau list` shows them, `onecrew mau lint` checks them, and a delegation reminder says which template version it used.
- **TACHPHIEN:** when a session has grown large, has sat past the cache lifetime or its plan reaches a new stage, you are reminded to open a new session; it never blocks.
- **SQD:** `onecrew decision add|list|show` keeps the owner's decisions per repository, a new session lists the ones in force, and a standing plan's delegation that names none gets one reminder.
- **LINTTEST:** `plan lint` warns when a contract covers tests that already exist, and the hook refuses to change them unless the contract grants `edit_tests`.
- **VER60B:** the checker template measures the tests already failing on the base tree in the same run (`--base`), and `plan lint` points out a checker that names a saved baseline file.
- **TRANGGOP:** `onecrew track open --so <state root>` shows other ledgers of the machine on the same tracking page, all read-only.
- **GOIVAI:** the six role templates ship with the package, so an installed copy lists them; a project's `docs/vai3` overrides a template of the same name.
- **BANXUAT:** ending a plan rewrites the plan file the hook reads, `onecrew doctor` reports one that still holds a repository after the ledger ended it, and an expired one of an ended plan no longer locks the repository.

## v2.5.0.dev34 (26/11/2026): standing plan and task reminder (GSDP-A), three-role model (VAI3), observation of session holding task summary (QSAT), fixed-address tracking page (URL9692), role label for sub-task (NHANVAI), readable task list (TENTASK), owner command to close old task (DONGVIEC)

- **GSDP-A, for long-running orchestration run:**
  - The additional contract is valid for `"standing": true`: the deadline for approval is +`budget.time` minutes (up to 20 days; reissuance is not allowed). The “Stop” function does not block or record any lines during each operation. The plan remains the same as before.
  - `onecrew init --remind on` adds the item `hook remind`: Under normal plans, if the amount of the order is less than the standard `<sổ>\plans\mau-giao-viec.md`, then there is a line `reminded` and a reminder. Just a reminder, no blocking.
- **VAI3, 3-role model (owner, exchange, coordinator):**
  - Under the regular plan, the person who types directly into the session will be reminded to write down those instructions in the request sheet and report the session exchange. The sheet has a line `reminded` that does not contain any text. The reminder for corrections is at `<sổ>\plans\mau-loi-chu.md`, and the empty file is disabled.
  - Remind the budget according to the keywords only, regardless of the plan: information from other meetings and announcements from apps that are not enabled for reminder notifications.
  - Template for roles (vi, en) in `docs/vai3/`; trang `plan present` It is necessary to have a regular plan before approval.
- **QSAT, Claude’s observation team:**
  - A single assignment involves keeping a summary of the tasks completed (up to 160 characters, taken from the brief description). No assignments or messages are ever saved.
  - The integration with the project itself still occurs when reading or executing commands in other projects. The old versions of the records remain unintegrated.
- **URL9692, fixed address for the tracking page:**
  - If the ledger has `tracking.json` (`{"port": N}`), `track open` and `track serve` always open on that gate and the server does not auto-shutdown; if the ledger lacks the file, behavior is as before.
  - `--port` still overrides the file; if the gate is held by another program, an error is reported and execution stops.
- **NHANVAI, labels for the internal plan:**
  - The `"role"` field is optional; the tracking page displays a "Task list" block showing @role and status text. Labels are for display only; changing labels does not rerun the subtask.
  - The roles and file paths (optional) are indicated by markers. Do not block them. See `docs/nhan-vai.vi.md`.
- **TENTASK, a list of tasks that can be read (the main document for the acceptance phase, version 4, in the development log 26/11):**
  - The child can add a short name for the person (`"title"`), one line at a time, with a maximum of 80 characters.
  - The child does not have `"title"`: the page takes a short part of the goal when that part is readable; the goal is a machine-readable text, or the beginning part is just a verb. Then, the page names the action that the child performs, starting with “doing” (reading files, writing or editing files; integrating the number of actions that the child is waiting for). This name does not convey any information about the content.
  - The “Task List” uses the same short name for each item. When you open a line, you can see both the goal and the sub-task.
  - At the beginning of the Task List section, there is a summary line based on the ledger data.
- **DONGVIEC, the previous owner of the property:**
  - `onecrew owner close <plan> --reference "…" [--dry-run] [--human]`: The owner of the task is either approved or has stopped the task. There is one more entry in the ledger, with no deletions made. The attempt at session AI was rejected, even during the testing phase.
  - `--dry-run` is checked as if it were real, but nothing is recorded.
  - Just keep the process of the owner completing the tasks; the process of stopping with the “stop” command remains the same. See `docs/dong-viec.vi.md`.
- **Packaging:** Add module `onecrew.v2.giao_viec`.
- **Known limitations:** The invitation is based on the text layer of the app. The invitation is placed after a layer within the same iteration. If the app changes its format, it may cause an excessive number of invitations. The “self-service” switch in the coordination phase is just a text-based mechanism. The labels and roles remain unchanged. The user interface only changes when the app updates its version.

<a id="v250dev33-23112026-trang-theo-dõi-theo-mockup-uimock-trang-việc-đọc-đúng-trạng-thái-ui58-quan-sát-phiên-claude-obs3-review-ngoài-gắn-việc-sửa-rm1-tệp-phụ-thuộc-của-mốc-lệnh-ver60-chưa-nghiệm-thu-tài-liệu-cat14-chủ-nghiệm-thu-uimock-ui58-obs3-rm1-trên-sổ-phát-triển-2311"></a>

### As published in the README

### Standing plans for a coordinator session

A contract may set `"standing": true` for a long-running coordinator session. A standing plan expires at the owner's approval plus `budget.time` minutes (at most 20 days), and a re-export never extends that. Its Stop hook neither blocks nor writes a violation line per turn. Edits and commands are still judged as under a plain plan; once it has expired in enforce mode, they are blocked until the owner approves again. `plan present` and `owner approve --human` state that the plan is standing. A plain plan keeps the 24-hour expiry and the Stop block.

`onecrew init --remind on` adds a separate PreToolUse entry, `hook remind`. Under a standing plan, it records a `reminded` line when a delegation (Agent, Task, SendMessage, start_session, send_message) lacks an item of the owner's template `<state-root>/plans/mau-giao-viec.md`. It also tells Claude which items are missing. It only reminds and never blocks, and the reminder arrives after the tool has run. `init --remind off` removes the entry. `init --remind on` writes the template when it is missing, one item per line as `- name: keyword, keyword`; matching is by keyword only, so it shows that a heading is present, not that what follows is right.

The owner's way out is `onecrew owner enforce <plan> --mode log`. Deleting the project's hook block is not a way out: the user-scope hook still finds the plan through its copy in the state root. Details: [docs/RESUMING-WORK.en.md](RESUMING-WORK.en.md), section 8.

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

Details: [docs/multi-ledger-dashboard.en.md](multi-ledger-dashboard.en.md).

### Three roles: owner, exchange session, coordinator

The "3 vai" model separates talking with the owner from coordinating the work. Under a standing plan, words the owner types straight into the coordinator session get a reminder to log them and tell the exchange session; it never blocks, and its `reminded` line (rule `owner_prompt`) does not contain the typed words. The reminder comes from the `hook prompt` entry that `onecrew init` already writes (no `--remind on` needed). Text that starts with an app wrapper (another session's message, a system notice) is not reminded. Edit the reminder text in `<state-root>/plans/mau-loi-chu.md`; an empty file turns it off. The older budget keyword reminder (`prompt_keywords`) now follows the same source rule on every plan, standing or not. See the [English role templates](guides/README.en.md#session-roles) or the [project templates](vai3/); details in [docs/GETTING-STARTED.en.md](GETTING-STARTED.en.md) and section 9 of [docs/RESUMING-WORK.en.md](RESUMING-WORK.en.md).

### Role labels and short names for sub-tasks

A sub-task of an internal plan may carry a role label (`"role": "backend"`) and a short name for people (`"title"`, one line, at most 80 characters). Both are for display on the tracking page and change nothing about how the sub-task is run or checked. The page shows them in a "Danh sách task" block with status words and a one-line summary taken from ledger figures only; each row opens on the whole goal. Without `"title"`, the page names the sub-task itself: the short opening of its goal when that is readable, otherwise a name built from its work that starts with the action (folder read, number of files, file written). The task detail's table of sub-tasks uses the same names. An optional role table (`roles` in the file given to `onecrew engine revise`) only reports sub-tasks that write outside their role's area; it never blocks. See [docs/subtask-role-labels.en.md](subtask-role-labels.en.md).

### Session observation (optional)

`onecrew hook user install --observe` (an owner command) records, for sessions that run inside a registered project or in the worktree of a running plan (new in dev37), the owner's typed words (filtered), the questions the AI asks, background command names, paths of files written outside the project, and start and end times; it does not record file contents or command output. Every such row is labelled unverified. Observation exists since dev33; new in dev34, a hand-over keeps one masked summary line (at most 160 characters, never the prompt or message), and a session bound to its own project stays bound when it reads or runs commands in another one. `onecrew hook sessions` lists the local session bindings, including unbound sessions. It is not a security boundary.

### Closing old plans

`onecrew owner close <plan> --reference "…"` (an owner command; `--dry-run` writes nothing) closes a proposed, approved or stopped plan without deleting anything, and the hooks stop holding the repository to it. See [docs/closing-tasks.en.md](closing-tasks.en.md).

## v2.5.0.dev33 (23/11/2026): Page for tracking according to the mockup (UIMOCK); page for reading the correct status (UI58); observation of Claude’s session (OBS3); review outside of the fixing process (RM1); dependent files of the command milestone (VER60), not yet reviewed; document CAT14; main reviewers UIMOCK, UI58, OBS3, RM1 on the development log 23/11

- **UIMOCK, page for tracking purposes, similar to the mockup in 19/11:**
  - Column 4 contains 4 items (listed below on the phone). There are buttons for i / ? / interface light/dark mode, as well as descriptions and limitations.
  - Overview: 7 chips need attention, meeting cards, project cards, a 14-day chart, background and shared keys.
  - Work: A list of one item per line, with 6 status chips numbered. The task page has 4 fields: Output / Still In Progress / Next Step / Your Decision. There are also “See Later” rows instead of cards. Opening a task takes about 1 second.
  - The list being read is written in text; the browser is in a state of connection, and it does not print any errors in the window of the host.
- UI58, Reading status: Each check is compared to the current project status, which is `plan report`. The number of times the code was changed is recorded as “Needs recheck”. No results are recorded when the time limit expires. The next step is correct according to the owner’s instructions.
- **OBS3, observe Claude’s session (only when hooking up with observation):**
  - Only record the runs that are part of the project listed on the hook on that machine. Not all runs should be recorded.
  - It records the text entered by the user (after filtering it), the question AI and its selection, the command that runs in the background, the file path to which the output is written, as well as the time when it starts or ends. It does not record the content of the file or the results of the commands. Each line marked with “not verified” indicates that it has not yet been verified.
  - The page of the task has a direction related to the decision-making process.
- **RM1:** The results of the reviews are related to the correct implementation of the necessary corrections and rechecks. The page is reopened according to the specified scope. The queue order is maintained through various steps of the engine. The time spent waiting for the owner is not included in the budget.
- **VER60 (not yet reviewed):** The lint function is used to indicate the command line milestone. The milestone is marked with `inputs`. When the file is changed outside the specified range, the milestone remains marked with `inputs`. If the milestone isn’t marked, then the entire tree structure is still used as before. `track copy-view` The interface is checked on the copy of the database.
- **CAT14:** The documents are reset to their initial state. README provides instructions on how to install the update.
- **Test:** A old browser-based test (OBS-2C) produces a mockup of the layout. All assertions remain true, and the product code remains unchanged.
- **Check:** UIMOCK, UI58, OBS3, RM1 were accepted by the owner on the development ledger on 23/11. The first full test run for build 2.5 was divided into three parts, comparing each red case against the dev31 baseline using the same method; results and names of existing red tests are in the release notes.
- **Known limitations:** The temporary directory may accidentally delete the running checks. Deep paths can interfere with the tracking of changes. The message “Result not confirmed” from CLI indicates that the result has not been verified yet. VER60 has not yet been verified either.

<a id="v250dev31-19112026-theo-dõi-việc-nền-55-bg-a-không-review-trùng-36-khóa-tài-nguyên-dùng-chung-32-giao-skill-cho-worker-41-chủ-nghiệm-thu-dev31-trên-sổ-phát-triển-1911"></a>

## v2.5.0.dev31 (19/11/2026): Monitoring the backend (#55 BG-A), no duplicate reviews (#36), shared resource locking (#32), assigning skills to workers (#41); the acceptance of DEV31 is recorded in the development log 19/11.

- **#55 BG-A, monitoring subagents and the underlying processes:**
  - Read only. The host reports via the hook. OneCrew is recorded and displayed on the tracking page.
  - OneCrew does not start, stop, or resume any background processes.
  - If the parent run stops, its child task’s status is “unknown”. A stopped parent never marks the child “done”.
- #36: A request for verification means one reviewer’s judgment, one deduction from the budget. It’s important to keep track of any discrepancies, errors in order, reconnections, unclear results, crashes, and multiple paths taken through the process (candidate → verdict). Errors in the text, artifacts, or criteria are considered new requests.
- **#32, Shared resource keys for all machines:**
  - `resource_lease` refers to heavy resources that have been declared, and are shared among various plans and schedules.
  - Only tokens can be unlocked.
  - The engine holds the lock for the worker that has started the process, including the process tree within the Job.
  - It only stops when the process is confirmed to have failed, or when the log of running iterations is completed. Iterations that do not record PID will continue until the log of running iterations is completed.
  - The tracking page has a common key field. It never indicates that it is still “running” or “will be released” before confirmation.
- #41, Skill v1: It involves delivering a skill that has been approved and pinned to the worker’s native environment. It rejects any requests where there are issues related to wrong permissions, incorrect projects, outdated skills, modified skills, or skills that have been withdrawn from use. There is also a possibility of rolling back the process if necessary.
- **Verification:**
  - MA–MD are the verdicts for the artifact `655edbf4`; MO is the result of the testing and verification process.
  - Codex review: 10 rounds; the last round no longer includes P1/P2.
  - Before the Codex, there were several independent reviews conducted.
  - Not all gates executed.
- **Known limits:**
  - #55: It hasn’t been tested with the host Claude yet. BG-B hasn’t been opened yet.
  - #36: Failing to write in a different environment still counts as the same question.
  - #32: The controller is locked until it returns to its original position. If the running sequence is interrupted, the lock can be released. There is no command to resume the interrupted running sequence yet. PID; PID It’s locked by another process or by a worker on another machine.
  - **#41:** worker managed not connected.
  - Four issues remain open.

<a id="v250dev30-18112026-hook-người-dùng-25-chặn-lệnh-git-làm-mất-việc-hook30-12-các-bản-vá-theo-5-vòng-review-của-codex-chủ-nghiệm-thu-fix25b-trên-sổ-phát-triển-1811"></a>

## v2.5.0.dev30 (18/11/2026): Hook users (#25), stop Git commands to avoid losing work (HOOK30, #12), updates based on 5 rounds of Codex review; final acceptance FIX25B on development logs 18/11

- #25, Hooking users: `onecrew hook user install` installs a hook PreToolUse into the user’s Claude Code profile. Every session on the machine, including sessions where the application is not running and where subagents are involved, is considered part of the target project’s plan when it’s recorded in the project’s logs. Projects without a plan are not affected by this behavior. Uninstallation: `hook user uninstall` (Returns the settings to their original state; there’s also a version `.bak`). In session AI, attempts to install or uninstall hooks from the user’s profile are rejected, regardless of the way in which the same file is referenced.
- **HOOK30 (#12):** blocks git operations that discard uncommitted changes outside owned (`checkout -- f`, `restore`, `stash`, `reset --hard`, `clean -f`, ...), even if the command is nested after `cd`, inside `$( )`, backticks, `bash -c`, or a heredoc body.
- **List of each command (FIX25B–F):**
  - `$( )`, backticks, `bash -c` and the rest of the heredoc elements are considered in the directory when they are running. A `cd` appears after them, and it does not cause any changes to them.
  - `$( )` of PowerShell moves the entire session; Bash is a shell child.
  - `cd` is located in a Bash pipeline layer, and it does not move the parent shell.
  - The command that runs in the background (`&`) is for the “not certain” folder. It is considered for all possible folders, so it should be blocked more often.
- ** renaming/moving:** `mv`/`git mv`/`Move-Item`/`Rename-Item` – considering both the source and destination. The new name for `Rename-Item`/`ren` is located in the directory of the source.
- **Others:** `*>` is simply an operator of PowerShell. It’s a persistent record under the specified file name. Therefore, there is no loss of lines when multiple subagents run concurrently.
- **init (dev29):** The file is ignored; it’s stored in its own directory. The pointer to the end of the file points to README within GitHub.
- **Check:** M1 test, M2 full table HOOK30 665 cases and 43 check #25, M3 real E2E (5 sessions Claude Code, Sonnet 5.5, with subagent), M4 Codex review 5 rounds; last round no longer P1/P2. Probe 78 cases on wheel. Not yet run full gate.
- **Postponement of the next version:** `pkill`/`killall` and `perl -i` are blocked.

<a id="v250dev25-1112112026--hai-p1-của-review-fable-52-trên-dev24-chủ-duyệt-thiết-kế-1111-a--local-chưa-tagpushphát-hành"></a>

## v2.5.0.dev25 (11–12/11/2026— There’s a P1 for the review of Fable. 5.2 On dev24; the design is managed by the moderator. 11/11 ("A") — LOCALIt hasn’t been tagged, pushed, or released yet.

- **P1-1 has decreased in value. It’s not yet time to act. The system for making decisions isn’t a reliable way to make decisions by the owner.**
  - Every process OneCrew operates under the code of the project or model marked with `ONECREW_VERIFIER` (`ownership.child_env`): the control suite (`command.verifier_env`), reviewer/advisor/adapter (along with functions), and the conditional command at step 0 (`step0._run`).
  - The conditional command runs within `plan approve` of the host. Previously, it ran in the host’s environment. Therefore, a script AI can call the host’s commands (same origin, review not yet completed).
  - `ownership.in_ai_session()` considers that the mark is from the period AI, unless all the logs of the process have been placed in their temporary directories. The temporary directories are marked once during the import process, from `TMPDIR`/`TEMP`/`TMP`. This exception (D1) ensures that the tests used by OneCrew remain valid as a basis for verification.
  - `Ledger.__init__` and the three routing tables CLI, `cli.route`, `owner_cli`, `support_cli` store the state root (realpath) **before** making a decision to reject the request. If no socket is open, then the flag becomes invalid (closed when it’s unknown).
  - The environment-specific fingerprint is not marked with a “0”. Therefore, the receipt from dev24 can still be used.
  - It remains open with AI intentionally avoided. The script automatically removes the trailing characters (`os.environ.pop`). It also runs `onecrew` with `TEMP` being different from the previous values. It also opens the file through a hard link in the temporary directory. Alternatively, it can directly modify the sqlite file itself. The way it closes is determined by the decision made by the owner using AI. This decision is not valid (D4, roadmap; owner’s decision).
- **P1.c (Design review):** The process of executing `ONECREW_ACTOR` is different from that of `user|owner`. The worker OneCrew is placed at `onecrew`. This prevents the worker from executing the commands of the master. The rules are located at `ownership.owner_refused()`. All gates that reject the master’s commands are `refuse_in_ai_session`, `refuse_argv`, `hotfix._ai_session`, `support._ai_session`. The rules for changing the plan of the worker also apply here. Therefore, the worker cannot disable enforcements (`gate.set_enforced`), and it cannot execute `support rollback`/`target add`/`cleanup --venv`/`confirm`. `in_ai_session` (used to indicate who is responsible for making certain decisions) remains unchanged from the declared actor. The test is blocked by `test_wf_node_learning`, which prevents any such actions from happening.
- **P1-2: AI cannot be changed by the hook that is currently in place.**
  - One rule applies to the file naming (`active_plan.export` → `switch_refusal`): it applies to all paths: `hook export`, `plan amend`, `verdict run|record`, `findings`, `internal_plan`, `answer_effects`.
  - It was recorded at the time when the project did not have a specific plan for maintenance. The updates were done according to the existing plan (including plans that have already been approved). This applies even when the file’s expiration date has passed. The owner of the project changes (`plan approve`, `hook mode --plan`, both of which are after `require_owner`). The owner also chooses B day 12/11. A command executed from a process without any flags **does not** change the owner of the project. Or, the existing plan has expired, and a new plan takes effect instead (only further maintenance is required).
  - The file cannot be read: only the owner is involved. `hook export` of another plan involves exiting from point 2, along with the instructions from the owner.
  - `hook_cli.refreshed` is still recorded directly as `_write`, but it’s only being rebuilt according to the current plan.
- **Behavior change:** When both plans are active in a project, the decision-making process or the process of making changes is no longer determined by who is running the plan. The plan that takes the final decision is the one that is selected after evaluation. This can be either `enforce.ps1` or `hook mode enforce --plan`.
- The plan being monitored is identified as a “hook” (`hook_cli.govern`): the previous state-root, followed by the subsequent project state. Therefore, a corrupted version of the plan being monitored can still be updated.
- The test is locked `test_wf_r7_t46a`. The fixture is set to the running plan, which is equivalent to the master plan (`take_over=True`). It no longer operates as a single instance (`export`). A new line has been added, with an U1 version recorded by the master (`U1-20261112-DEV25-P2-2`). In case `e7_counter`, a package of resume data is still being exported as a resume file.
- **Test:** `tests/test_dev25_p1_owner_guard.py` (34 cases where `7052cee` is red in cases with errors; green in dev25). The class `LimitsAsKnown` confirms that both limits remain open.
- **Review `subprocess`:**
  - The commands that worker v1 executes through OneCrew, as well as the verification commands (`work_tools.environment`), have previously been ignored by the variable `ONECREW_*`/`CLAUDE*`. Therefore, they carry no flags. Now, they pass through `ownership.child_env` (for review of code dev25, P2-1).
  - CLI of the worker (`subscription.environment`) holds `ONECREW_ACTOR=onecrew`. Therefore, P1.c covers it.
  - The other lines related to creating a clean environment (`evaluation.clean_environment`, `sandbox_gate`, `cv_gate`, `preview`) do not have any symbols; they are indicated in `LOI-DA-BIET`.
- **Review of dev25 (P3):** The version recorded by the old version is compared with the version recorded by `anchor`. There is evidence that a pass was recorded by the code `7052cee`, and this pass was still considered valid for dev25. Therefore, there is no need to rerun the process (D2).
- **Tests on `7bbd18c` (code is the same as in the released version; only the version number differs):** Gate 277/286. There are 9 red errors that are inherited from the name, and 25 problems like those in gate dev24. The test covered 200 modules: 17 red errors, and 8 red errors due to excessive load on the machine. When running the tests separately, there were 5 green results, and 3 results that showed signs of failure, just like in `7052cee` (A/B with 3 cycles on each side).

<a id="v250dev24-10112026--gộp-dòng-verifier-mep-mep2mep7-vào-25-chủ-gộp-mep-rồi-gửi--local-chưa-tagpushphát-hành"></a>

## v2.5.0.dev24 (10/11/2026) – Combine the lines of the verifier MEP (mep2…mep7) into 2.5. Title: “Combine MEP and send it.” – LOCAL. Not yet tagged/pushed/published.

- **Combine** `claude/mep-field-fixes-0911` (`4836971`, containing `claude/hotfix-verifier-inputs`):
  - `verifier.config.inputs` (The checklist is used to record and photograph what is listed on it);
  - `inputs_unscanned`;
  - Program fingerprint (`input_scope.tool`), including the alias Windows;
  - The job object on Windows;
  - `verdict artifact` returns the inputs;
  - The page shows “Next milestone”.
- **All 2.5 decisions are preserved:** exact git bytes stored, symlinks are regular files, git 2.40, fixed time correction, `checkout_policy` and policy milestone, `before_verifier` catches `BaseException`, reviewer prepares before writing "started", section tag for owner.
- **Match:**
  - The receipt `inputs` also complies with the policy regulations.
  - Changing `inputs` or `inputs_unscanned` means changing the acceptance criteria (#9).
  - The errors before the command can be executed are marked as “not executed yet”.
- **Open both holes in mep7:**
  - (a) With the inspection, cleaning, and temporary directory creation process, the inspection of the directory, scope, and deadlines all fall within `before_verifier`: errors marked with “not started” cannot be run, cannot be dispatched, and cannot be run again without a release-run. The marker `dispatched` still indicates the state before calling the inspection process (such as T08a): errors not marked with this marker indicate that the issue is unresolved and remains unresolved.
  - (b) `tool_changed` retrieves the name from PATH and reads the destination of the alias again.
- **Dev24 P1 review (Kiro). On 10 November the owner requested an immediate fix.** An `inputs` pass can carry forward only if the program environment matches. The fingerprint covers the Python interpreter and installed packages (dist-info/egg-info including `RECORD`, `.pth` and `pyvenv.cfg`). A contract can declare `env_inputs` (1–20 absolute paths outside the repository, up to 20,000 files and 512 MB). Changing those inputs changes the acceptance criteria. An unreadable environment or a receipt without an environment fingerprint prevents carry-forward. The regression test failed on `e96e386` (`tests/test_dev24_p1_environment.py`).
- **Review `8172655` (Kiro, 2 P1 + 2 P2). The owner of 10/11 says: “Fix it immediately.”**
  - P1-a: The name `python` was found once on PATH of the checkers, and it ran along the correct absolute path (Windows does not search using PATH of the transfer environment for the child processes). The receipt was valid for the executed file. No matches were found: the milestone with `inputs` was rejected before the command ran. Other milestones for the receipt `executable_not_found` were as expected; no matches were found using PATH of OneCrew.
  - P1-b: `env_inputs` If the text is not readable, then the verification process will be rejected before the command is executed. And the pass cannot be carried over to the next step. `plan show`/Acceptance;
  - P2: `env_inputs` inside the repo (after resolving `..`, case sensitivity, junctions) or containing the repo is rejected at `plan propose`/`amend` and during execution; two names in the same location are rejected;
  - P2: Enforce the 20,000-file and 512 MB limits during traversal, including for the Python environment. Each `RECORD`, `.pth`, or `pyvenv.cfg` file is limited to 16 MB.
  - P3 (OneCrew was permanently disabled during the marking and command execution phases) is recorded in `LOI-DA-BIET.vi.md`.
  - Test red on `8172655`: `tests/test_dev24_p1b_review.py`.
- **Review phase 3 on `84ef359` (Kiro, 3 P1 + 8 P2 + 1 P3). The owner of 11/11 said: “Fix all the old bugs.”**
  - All receipts from the control module (with or without `inputs`) indicate the program that was executed (`program`: startup path, actual executable file, sha256, Python package). `env_inputs` indicates whether there was any disclosure of information. `plan show` indicates the verification and reuse of evidence (`proof_mismatch`). All of these are checked against a set of rules (`command.program_reasons`). The control module does not fall under this set of rules.
  - Method of copying to `exact-blob-bytes/3`: “pass” is used for this copy. This copy must be re-run once again for the plan that has not been finalized yet (main policy milestone). The plan that has been finalized remains unchanged.
  - Link: Python package for searching from the startup directory (venv POSIX contains `bin/python` as a symlink). During verification, the startup directory is recreated, so the symlink to the file or directory is updated to point to the correct location.
  - The program does not exist in reality (either as a name or as an absolute path). It was rejected before it could be executed, with all milestones also being rejected.
  - PATH refers to the checklists for managing directories in the repository that contain projects. These checklists are based on the path, not on the `cwd` of the milestone. They also do not use any prefixes.
  - The process starts from the file found (`executable=`), but `argv[0]` is still considered a valid contract. The name of the person does not appear in the current directory of OneCrew at all.
  - The number of directories that can be counted is limited. The search for site-packages is also limited. Adding or removing child directories in `env_inputs` is considered a “change”.
  - `env_inputs` is usable without `inputs`; both names occupy the same space in `propose`/`amend`; whether it’s in the repository or outside of it, it’s determined based on the repository that contains the project. It’s the same in `propose` and during execution.
  - P2 is connected to the internal `env_inputs`, and P3 deals with disputes that occur during the processing and recording phases in `LOI-DA-BIET.vi.md`.
  - Test red on `84ef359`: `tests/test_dev24_p1c_review.py`.
- **Review the entire `945afdc` (Kiro, 3 P1 + 3 P2 + 1 P3). The owner of 11/11 is: “Fix all old bugs.”**
  - P1 (workflow): tried applying the program rule to the recorded node check result, then removed in round 6 (master 11/11, option A): see round 6 line below. The lookup environment is only constructed when the program is bare name (hold);
  - P1: The path with `.`/`..` (command line and input content) is standardized before the actual tree pruning steps, including paths that do not yet have a standard.
  - P1: `inputs_unscanned` So, the names are already normalized (`./`, `..`). On Windows, when the program is running, the original lines of text are always scanned. This isn’t the case for the files that are checked by the tool that runs the program indirectly. See step 7 for more details.
  - P2: The program has a directory that is not present in the copy, and this directory was rejected before the command was executed.
  - P2: The tracking page for the acceptance process includes various milestones `inputs`. In the tree structure, inputs such as `verdict artifact` are included.
  - P2: The file’s fingerprint is stored based on factors such as the path, size, last modification time, and file identifier. One update of the page is performed every approximately 0,2 seconds, instead of 2,9 seconds.
  - P3: The milestones on the tracking page are based on the actual views used by the acceptance documents.
  - Test red on `945afdc`: `tests/test_dev24_p1d_review.py`.
- Review phase 5 on `1d29b43` (Kiro): `inputs_unscanned` is equal to, or below, a certain value on the command line (`pytest tool`, `pytest .`). These values were rejected by the contract, and were also abandoned during execution. The remaining P2/P3 values are recorded in `LOI-DA-BIET.vi.md` according to the stopping rules. The red color indicates `1d29b43`: `tests/test_dev24_p1e_review.py`.
- In Round 6, 11/11 chooses option A (“Okay, follow the advice”). The program’s rules are removed from the recorded results of the node checks. `engine.py`, `common_handoff.py`, `incidents.py`, `common_verification.py` are restored to their original state, just like `945afdc`. Thus, `engine.state`, handoff, and `next_action` operate like 2.5.0.dev23, with the same number of checks as before. Keep the program’s rules as they are for the entire plan (`plan show`, acceptance). Re-evaluate the proof when it’s reused (`proof_mismatch`). Keep the policy milestones (`exact-blob-bytes/3`), and any remaining corrections from Rounds 4–5. Record any known errors in `LOI-DA-BIET.vi.md`. These errors will be corrected separately, through a separate design process. The test P1-1 in `tests/test_dev24_p1d_review.py` now confirms the behavior of dev23.
- **Round 7 (Kiro on `2b85352`). The host 11/11 selects A. Only the following files need to be modified: `inputs_unscanned` does not protect the files. The tool can only scan or read these files indirectly. The selectors `file::test`, `@argfile`, automatic configuration, `addopts`, templates `*`, `pytest` do not include any lines. This is recorded as **P1**, with rules applied to the host (only data files need to be modified). The instructions only cover the lines where the original text is written. Two known errors are also noted: the tag for modifying contracts states “only changes or additions are allowed” when adding a milestone or reviewer criteria at the end of the process. Another error comes from dev22: after upgrading OneCrew, the progress of the multi-step process needs to be rechecked, but the automatic mode does not perform this check. `NANG-RUNTIME.vi.md` records the errors related to upgrades in section C0.**
- **Guide** `docs/mep-hotfix/HUONG-DAN-inputs.vi.md` has a section "Above 2.5": every command milestone records the program, how to find and run it, the Python package, `env_inputs`, limits, consequences of upgrading, and what remains uncovered. `NANG-RUNTIME.vi.md` section C0 records consequences of upgrading.

<a id="v250dev23-10112026--review-dev21dev22-b015155-kiro-có-p1--local-chưa-tagpushphát-hành"></a>

## v2.5.0.dev23 (10/11/2026) – Review of dev21+dev22 `b015155` (Kiro, with P1) – LOCAL. Not yet tagged/pushed/Released.

Test red on `b015155`: `tests/test_dev23_review_fixes.py`.
- **P1:** A node (`node.accepted`) is internally evaluated before the policy threshold. In the plan where no evaluation has been performed yet, it no longer matters. That node needs to be re-evaluated. In the `produced` state, `engine verify` can be used to re-evaluate it.
- **P1:** A handoff occurring before the specified threshold is no longer considered evidence of a valid handoff. `root_ready` rejects this scenario. Instead, the handoff continues to operate, rather than returning the previous result.
- **P2:**
  - The milestones are indicated both in `plan propose` and in the return paths (`publish_retained`, `adopt_managed`, `release_paused`, and `run_batch`).
  - From `plan show` to CLI, there are no more records kept in the ledger.
  - The copy of the work mode will stop completely when `git update-index --refresh` or `git status` fails or becomes dirty.
  - Reconcile the verdict at the top level, without recording the receipts for the other policies.
- **Known errors** (not corrected in 2.5; noted in `docs/obs2/su-dung/LOI-DA-BIET.vi.md`):
  - The receipt legacy is not considered to have an event of issuance. It is calculated based on the sequence number at the time of recording. This occurs only when two runtimes record the same ledger.
  - The observations of the investigation do not have a locked policy for recording (no permissions granted).

<a id="v250dev22-10112026--trả-lời-review-dev20-theo-quyết-định-của-chủ-đồng-ý-cả-3-1011--local-chưa-tagpushphát-hành"></a>

## v2.5.0.dev22 (10/11/2026) — responding to dev20 review per owner decision ("Agree to all 3", 10/11) — LOCAL, not tagged/pushed/released

Test red on `9d23ed4`: `tests/test_dev22_review_fixes.py`.
- **A-lite, policy milestones:**
  - The first write-up of the runtime into a plan for the event `checkout.policy_epoch` for the current copy policy (class A; one new value per milestone; command for reading only, no writing);
  - With a plan that has not yet been finalized, evidence prior to the milestone is not considered: The verdict at the top level is based on the sequence of `verdict.receipt_issued`, and the results of the nodes are based on the sequence of `node.verification`.
  - The stoppoints are: `plan.accept`, `engine.accept_node`, handoff, `root_ready`, `eligible` (via `engine.state`).
  - `plan show` and the tracking page states that “needs recheck”. The plan has been finalized without any changes.
  - Upgrade runbook (`NANG-RUNTIME.vi.md` C0) notes: If the open plan is still in progress, the verdict must be re-run.
- **(B) Working mode:** `work_tools.checkout_candidate` uses the exact-bytes core (`command.exact_bytes`). No attributes, no filters, no machine configuration. The symlink is a regular file. It’s fixed now. Git is rejected under 2.40. The repo’s configuration is set separately, and `info/attributes` ensures that `git status` remains clean.

<a id="v250dev21-10112026--review-lại-dev20-c0d62b3-kiro-fail-phần-không-cần-chủ-quyết--local-chưa-tagpushphát-hành"></a>

## v2.5.0.dev21 (10/11/2026— Review of dev20 `c0d62b3` (Kiro, FAIL: The parts that don’t need to be decided yet. LOCALIt hasn’t been tagged, pushed, or released yet.

Test red on `c0d62b3`: `tests/test_dev21_review_fixes.py`.
- **Issue #4:** All files and directories in the copy are assigned a fixed revision number (01/01/2000 00:00 UTC). The copy policy is set to `exact-blob-bytes/2`. As a result, the previous version of the policy becomes stale. Please note this point in the instructions.
- **Issue #2:** The reviewer Codex and Kiro find CLI before marking it as “running”. In other words, CLI is not considered to be running at all. This doesn’t count as a successful attempt. This applies both to the path with a root budget and to the old path itself.
- **Testing whether the caller is genuine:** The policies are checked using a set of rules (`prior_pass` and `_reused_row`).

<a id="v250dev20-10112026--review-lại-dev19-45ccc76-kiro-fail--local-chưa-tagpushphát-hành"></a>

## v2.5.0.dev20 (10/11/2026) – Review of dev19 `45ccc76` (Kiro, FAIL) – LOCAL. Not yet tagged/pushed/Released.

Test red on `45ccc76`: `tests/test_dev20_review_fixes.py`.
- Issue #4: Blocking at a common point. (Coordination phase: “Don’t patch each line separately.”)
  - All receipts that are recorded by the system carry the value `checkout_policy`: commands, reviewers, data/documents/operations, and receipts related to nodes.
  - One rule applies. `command.policy_current`, is used everywhere where reuse or publication is required: `proof_mismatch` (candidate `_reuse`, `_reused_row`, `verdict._reuse_candidate_pass`), `_reuse` On the receipt node, `publish_issued`, `receipt_assessment`;
  - Reviewers are no longer exempt from: the identification requirements and proof requirements for all types of verifiers, as specified in `checkout_policy`.
- **Issue #2:**
  - Claude CLI and the credentials were determined once (`reviewer.prepare`). The process worked as expected.
  - The reviewer who doesn’t have a root budget is preparing in `before_verifier`. Therefore, CLI is not yet implemented, and the run doesn’t have any issues.

<a id="v250dev19-10112026--review-lại-dev18-ad6b59e-kiro-fail--local-chưa-tagpushphát-hành"></a>

## v2.5.0.dev19 (10/11/2026) – Review of dev18 `ad6b59e` (Kiro, FAIL) – LOCAL. Not yet tagged/pushed/Released.

3 red tests on `ad6b59e` (`tests/test_dev19_review_fixes.py`).
- **Issue #4:**
  - The requirements for evidence and identification set by the candidate committee (`CandidateChecker`), as well as the identification requirements for the milestone (`review_dispatch`), now include `checkout_policy`: the receipt candidates cannot be used again in the old way.
  - `materialized_tree` initializes the repo according to the project object format (SHA-256 can also run).
- **Issue #2:** Does the reviewer have a budget to find Claude CLI before stating that it “has started”? If the machine doesn’t have CLI, then it should be marked as “did not start”, and no count should be recorded.

<a id="v250dev18-10112026--review-lại-dev17-b77966e-kiro-fail--local-chưa-tagpushphát-hành"></a>

## v2.5.0.dev18 (10/11/2026) – Review of dev17 `b77966e` (Kiro, FAIL) – LOCAL. Not yet tagged/pushed/Released.

5 red tests on `b77966e` (`tests/test_dev18_review_fixes.py`).
- **Issue #9:** approval card compares the fix version with the nearest **approved** version, not the immediately preceding one. Event `plan.amended` records `compared_with`.
- **Issue #4:**
  - The receipt is created in the old way, resulting in a “stale” state. This means that the proof provided by the verifier is no longer valid. The evidence related to the command and data/documents now contain `checkout_policy`.
  - The step of rebuilding the candidate (`materialized_tree`) runs git in a completely isolated environment from the source code: no attributes, no filters, no machine configuration, and the symlink is a regular file.
- **Issue #2:**
  - Reviewer `auth api` has a missing key under the root budget, and this does not count as a call. It is marked as “not started” before being recorded as “already started”.
  - Ctrl+C is triggered after the "Started" message is displayed, but before the model call is confirmed. This means that the result is still not known. The number of calls is still calculated according to the rules of Control: a single started call cannot be completed.

<a id="v250dev17-09112026--review-lại-dev16-5d7c289-kiro-fail-chủ-đồng-ý-kiểm-trên-đúng-nội-dung-git--local-chưa-tagpushphát-hành"></a>

## v2.5.0.dev17 (09/11/2026) – Review of dev16 `5d7c289` (Kiro, FAIL). The owner says “Agree” regarding the content in git – LOCAL. It hasn’t been tagged, pushed, or released yet.

Test red on `5d7c289`/`293db4a`: `tests/test_dev17_review_fixes.py`.
- **Issue #9:** A new milestone is merely an “additional check” when it lies behind all the previous milestones. Placing a new milestone in front of an already approved milestone means changing the outcome of that milestone.
- **Issue #2:** The reviewer has a budget. All steps before calling the model with `verifier_started=False` must be completed within this budget. The deadline for checking whether the process has started is before the “Started” status is marked. So, if the deadline passes, the call will not start, and no count will be recorded.
- Issue #4, reviewer 09/11 (“This is a test step that verifies that the code is indeed running on the correct content that’s locked in git. It’s the same on all machines.”)
  - The copy maintains the exact byte count of the blob. No attributes are applied, including `.gitattributes` in the tree structure (`--attr-source` is an empty tree).
  - The symlink is a file that typically contains the destination, across all operating systems.
  - The commit with ID 2.40 was rejected with a clear rejection message.
- **The guide** (`BAT-DAU-SU-DUNG`) documents two consequences. Files that require CRLF at runtime will have LF line endings. Projects that need real symlinks must exclude those symlinks from the artifact.

<a id="v250dev16-09112026--review-lại-dev15-cecd9c5-kiro-fail--local-chưa-tagpushphát-hành"></a>

## v2.5.0.dev16 (09/11/2026) – Review of dev15 `cecd9c5` (Kiro, FAIL) – LOCAL. Not yet tagged/pushed/Released.

4 red tests on `cecd9c5` (`tests/test_dev16_review_fixes.py`).
- **Issue #9:** Changing the order of milestones means changing the order in which they are executed. In other words, the milestones are executed in a list-based order.
- **Issue #2:** The overall budget for the root process refuses to call the model before writing `verifier_started=False`. Ctrl+C is also marked as a break point. It still counts as one break point.
- **Issue #4:** The copied file does not read the overall Git configuration or system settings. Therefore, `filter.<tên>.smudge` (like Git LFS) does not change the bytes. On Windows, `core.longpaths=true` and `core.symlinks=false` are set to fixed values.

<a id="v250dev15-09112026--review-lại-dev14-3662b47-kiro-fail--local-chưa-tagpushphát-hành"></a>

## v2.5.0.dev15 (09/11/2026) – Review of dev14 `3662b47` (Kiro, FAIL) – LOCAL. Not yet tagged/pushed/Released.

Each item has a red test mark on `3662b47` (`tests/test_dev15_review_fixes.py`).
- **Issue #9, criteria for reviewers:** Only changes to the whitespace around the criteria are considered “routine” changes. Any changes to other characters (such as punctuation marks, uppercase letters, or characters like `"safe-mode"` to `"safe mode"`), or changes in the order of criteria, or repeated use of the same criteria, are considered changes that require review by the editor. Any additional criteria added are still considered “routine” changes.
- **Issue #2: Areas that still need improvement:** Reading `ONECREW_SNAPSHOT_MINUTES` incorrectly. Verifying data/documents before calling the adapter is necessary (deadline, proof requirements, preparations). Reviewing the model before calling it is also important (checking directories, environment, proof requirements, temporary directories). All of these areas have been marked with `verifier_started=False`.
- **Issue #4: Sources of attributes outside the tree:** The copy is executed with an empty git directory. The object itself still belongs to the repo. `core.attributesFile` points to an empty file. The system’s attributes are disabled. `.git/info/attributes`, `core.attributesFile` of the repo or the user no longer change the bytes. `.gitattributes` remains unchanged in the tree.
- **Common words:** `docs/` (a list with `/` at the end), short flags `-v`. The file name has any suffix (`report.pdf`). This is now a warning, but it isn’t blocked.
- **Warning reappears** when `--reuse-existing` and during repeated approvals.

<a id="v250dev14-09112026--review-lại-dev13-698e118-kiro-fail-chủ-đồng-ý-lọc-hai-mức--local-chưa-tagpushphát-hành"></a>

## v2.5.0.dev14 (09/11/2026) – Review of dev13 `698e118` (Kiro, FAIL). The owner said “Agree”. Two levels of filtering are applied – LOCAL. It hasn’t been tagged, pushed, or released yet.

Each item has a red test mark on `698e118` (`tests/test_dev13_review_fixes.py`).
- **Filter out words that appear twice.**
  - **Block** (`owner_view_technical`) only for confirmed technical content:
    - Windows path or UNC, path that starts with `/ ./ ../ ~/`;
    - URL has a scheme, and the file name has a known suffix.
    - `--cờ`, the section within the brackets, hash code, system error name;
    - Code OneCrew is clearly defined in its context (`mốc M1`, `rev 2`, `v2.5`, `dev12`, `Sol6`).
  - **Warning** (`owner_view_maybe_technical`) for potentially technical text: `api/v2`, `src/app`, `Dockerfile`, `REQ-123`, `www.example.com`, `TEN_HANG`, bare codes like `U1`, `F7`. `plan lint` still exits 0; `propose`/`amend`/`approve` return with `warnings`; `owner approve --human` prints "Warning (non-blocking)".
  - **Medical text passed without false positives.** Examples include ICD codes (`F32.1`, `I10`, `J18.9`, `T39`), dosage strings (`5 mg/kg/ngày`, `1 mg/kg/24 giờ`), `vitamin D3/B12`, `phòng B12`, `SpO2 95%`, and `120/80 mmHg`.
- The libraries `propose`/`amend`/`--reuse-existing` reject any rules related to the terms of the contract that are approved by the authority. This includes rules like “fail if”.
- **`plan rules init` The owner-rules are stored under the ledger’s key. Therefore, the file cannot exist between the final approval step and the approval process itself.**
- **Issue #9 (from MEP); Topic: “Inserting”:** The classification of `plan amend` has been moved to the allowed list.
  - Any changes to the milestone, the verifier, the verifier’s configuration, or the scope of `owned` (whether it is narrowed down or expanded, or there is a different key for `scope`) are changes that require approval from the owner.
  - Only “routine” remains: the criteria for review have been added or simply changed in wording. The milestone has been added, and the title of the milestone has also been updated.
  - Previously, the verifier would manually count the lines or patterns in the data or documents. This new method of verification is different from the previous one. It involves using `auth` as another identifier for the reviewer, or `owned` to identify the entire repository. All of these methods are currently “only for identification purposes”.
- **Issue #2, additional notes for 2.5:** Any errors that occur before the call to the checkers (e.g., broken Git checks, `OSError`, `LedgerError` related to the environment, lack of working directories, inability to create temporary directories, deadlines not being met) are marked as `verifier_started=False`. This applies to both the command-based verifiers and the data/file-based verifiers. Therefore, the execution does not result in an “unknown outcome”, and there is no need to use `release-run`.
- **Issue #4:** The copy that the control panel runs on no longer supports line-breaking formatting. `core.autocrlf`/`core.eol` Of the machine’s capabilities; bytes that match the content of Git files. `.gitattributes` It’s still being applied. The instructions for recording the time when the file was modified aren’t being followed.

<a id="v250dev13-09112026--review-lại-dev12-b0d3bdb-kiro-fail-chủ-sửa-tiếp-hết--local-chưa-tagpushphát-hành"></a>

## v2.5.0.dev13 (09/11/2026) – Review of dev12 `b0d3bdb` (Kiro, FAIL). The owner says: “I’ll continue to fix everything.” – LOCAL. Not yet tagged/pushed/Released.

Each item has a red test mark on `b0d3bdb` (`tests/test_dev12b_review_fixes.py`).
- The reviewer must have “fail if” conditions in every direction. (Previously, it was only applicable to F3; now it’s corrected.) This includes lint, the `plan propose`/`plan amend` and `approve` commands (for libraries), as well as `plan approve` and `owner approve`. Additionally, `criterion_no_fail_clause` is also rejected.
- The plan has been approved according to current regulations: it is a repeat approval. `plan propose --reuse-existing` Please check the “owner” and “fail if” fields according to today’s rules. The rejection message will be displayed as follows: `plan amend` Add four more sentences, and then recheck the document. The previous checks are still kept as records.
- The libraries `propose`/`amend` refuse to provide any parts that belong to the owner (when there are owner-rules) or those that contain technical terms, before anything is written down.
- The race occurs when the owner-rules are introduced, during the validation process. In this case, the last transaction recorded for `approve` is checked for the owner’s rights. If there are any issues, it results in a “fail if” situation.
- **Receiving technical designs for reengineering:**
  - Keep the promises: `A/B/C`, `Q1/Q2`, `vitamin B12`, `phòng B12`, `A4`, `online/offline`.
  - The internal code OneCrew still follows the known prefixes (`M1`, `R3`, `U1`, `F7`, `P2`, `dev12`, ...). This is true, unless it is followed by a word or group identifier (`phòng`, `tầng`, `nhóm`, ...).
  - Added `src/app`, uppercase URL, mixed-case hash.
- The test is blocked by a kit-guard mechanism: 6 files are added to the “fail if” conditions in the test data. U1 runs a script.

<a id="v250dev12-09112026--sửa-các-lỗi-thật-của-review-độc-lập-trên-dev11-1fba2a4--local-chưa-tagpushphát-hành"></a>

## v2.5.0.dev12 (09/11/2026) – Fixing the actual errors in the independent reviews on dev11. `1fba2a4` – LOCAL. Not yet tagged/pushed/published.

Review: Kiro CLI (gpt-5.6-sol), only reading, conclusion FAIL. The reviewer revised it on 09/11. Each error has a red test mark on `1fba2a4` before the correction was made (`tests/test_dev12_review_fixes.py`).
- `--revision 0` exceeds the limit for the owner’s portion: `approve()` considers 0 to be the number of copies. Therefore, it is rejected, as it isn’t the latest version.
- **The section for the owner at every step of the process (Owner 09/11): “Unlock the test, enable everything”:** This section is a reason for step 0. Therefore, `approve()` rejects all calls to libraries, `plan approve`, and `owner approve`. The rejection reasons are combined with other reasons from step 0. It should be checked that the correct version is used, so there’s no race with the intermediate version. The contract for the template (`wfkit/program_contract.py`) includes this section. The test that’s locked needs to be unlocked by `tests/test_v2_advisor.py`. It requires U1 from the owner’s script. `tests/test_wf_program_transition.py` doesn’t need to be modified.
- **`plan propose --reuse-existing`:** Do not reuse the plan that is currently waiting to be reviewed by Lint. The plan has already been reviewed in its original version, but it still ends up being used as it was before.
- Received technical characters: The character `/` between regular words (`10 km/h`, `mg/kg`, `có/không`) is no longer blocked. Absolute paths, relative paths, Windows paths, URL, file extensions, errno names, constants, and uppercase letters have been added. Limitations: Two-character paths (`src/app`) are still not blocked.
- Please search for the information on the “Track” page. This includes searching within the “Owner” section, which refers to both the title and the description of the tag.
- **Outside the scope:** `criterion_no_fail_clause` still only serves as a note from lint (has been there since dev11).

<a id="v250dev11-08112026--gộp-dòng-sol64-vào-dòng-ui-dev10-khép-4-lỗi-dùng-thật--local-chưa-tagpushphát-hành"></a>

## v2.5.0.dev11 (08/11/2026) – Merge the lines Sol6.4 into the line UI dev10. Close the 4 errors that need to be fixed – LOCAL. It’s not yet tagged/pushed or released.

- **Aggregate:** `claude/sol6-close-s5` (`9df359a`, with beta supervision of Sol6.4), which already contains `claude/review-cycle2` and `9933bbf`. This is then combined into `main` (`f1205bc`). The only conflict is `docs/proposal-coverage.md`. The code that is combined here also contains duplicates of `9df359a`.
- **Not included:** `claude/mrr-r3` (background 2.4); semantic collision with Sol6’s reading mode: both sides have `GIT_OBJECT_DIRECTORY`); `claude/hotfix-verifier-inputs` (waiting for the next session MEP).
- **Completed:**
  - `owner enforce --human` indicates “not yet confirmed” + exit 1, even though the block has been disabled. This has been corrected in the Sol line. There was a red test on `main`, and the green results are combined.
  - `test_a_r13` maintains the node when both doors are open: The reason is that the manifest snapshot is recorded based on the content during the time when the other thread is reading the file (Windows refuses to replace the open file). `Snapshots.save` does not record the manifest that is already in the correct byte range.
  - stdout/stderr of the verifier’s command to open through `track evidence` and the tracking page; plan does not specify `--workflow` that there are no finding records.
  - The command `plan propose` rejects the request before listing the formal reasons for rejection that `plan lint` has reported. `owner approve` will also reject the request.
- **Changes to the contract – written for the person responsible for monitoring it (owner of the contract 08/11):** `presentation.request` (What does this do?), `user_sees` (What will you see after completing it?), `acceptance_steps` (How can we know if it’s successful?), `not_doing` (Do nothing). Usually, there’s no file name, path, command, error code, or internal code. It’s required that the state root has file owner-rules (`onecrew init` creates them); `plan lint`, commands `plan propose`/`plan amend`, and `plan approve`/`owner approve` all fail. The old contract can still be read. The monitoring page (lists and tables) uses this section as headings, descriptions, and the text “Waiting for your approval”. Technical details, plan names, and task codes are listed in the “Technical Details” section. The old contract remains as it was before, with a label indicating that there’s no description available for it.
- Not yet tested: The provider is real, the hook functions are also real. The repo size is around MEP. Check out the delivery in the dev11 package (outside the repo; not yet released).

## v2.5.0.dev10 (05/11/2026) — beta UI OBS-2 (prerelease)

**OBS-2 tracking interface prerelease beta, not stable 2.5 and not the full 2.5 roadmap** (MR-R, 2.5-A/B, RD-A, CP-1 missing). Tag `v2.5.0.dev10` → snapshot `c4951f6`; wheel SHA256 `57445419e7c616f8e7c9f00039c7ac1b8ccc384c4cf464a27e3bc04b9d6879a1`. Codex reviewed dev10, found no new blockers within the patch scope. Not yet accepted.

- **UI – For reference only.**
  - task board by stage;
  - Details of the card: options and changes, current output, verification results, verification/repair process.
  - Timeline and evidence;
  - The “Decision that You Need” has a command format. PowerShellIt only appears when the project hook matches the correct runtime and the page’s logs.
- It’s closed: P3 is focused on the replication process after the copy is made (dev9); P2 uses the results of the delayed replication from the previous replication process as a backup (dev10).
- **Known issues:** The clipboard is still waiting for the page to be redrawn. In such cases, it might be reported as “Unable to copy”. When the result is available, it should be updated properly.
- **Not checked:** native clipboard, pilot, and large ledger, real provider.
- **Document:**
  - Note the release and usage instructions (new repo; existing repo OneCrew: only open UI or increase runtime) at `docs/obs2/su-dung/`. Also include the package verification script, a description of the current state, and a copy of the ledger for safety purposes.
  - The documentation for the delivery of `docs/obs2/HANDOVER.vi.md` is as follows:

<a id="v240dev13-04112026--obs-1-p2-của-review-codex-trên-dev12-4cdb384-chi-tiết-task-đang-tải-mãi-khi-api-trả-lời-chậm-hơn-20-s--local-chưa-tagpush"></a>

## v2.4.0.dev13 (04/11/2026) — OBS-1: P2 of the Codex review on dev12 `4cdb384` (Task details are “loading” for now, as API is taking longer than 20 seconds to respond) — LOCAL, not yet tag/push

- **Reason:** The `loadDetail` of the page is waiting for more than 20 seconds for the detailed information to be loaded. The responses from the previous requests are being ignored. The response takes ~25 seconds to complete. The message “Loading details…” never ends. (Codex on wheel dev12: After 82,47 seconds, 4 requests have started, 3 responses have been completed, and UI is still loading.)
- **Fix (page, `onecrew/v2/tracking_web.py`):** each selected task has only one reading; poll (or re-click the correct task) waits for the current one, not replacing it; waits up to 45 s (the "loading" line counts the number of seconds it has been waiting); over 45 s → the page cancels that turn and says "over 45 s without reply"; after 3 overdue times, no response is shown → stop trying, show the "Retry" button; errors immediately returned (network, HTTP) do not count and do not delete that string, still try again after each refresh of the list as R4; only one response is shown to end the string; click on a task (including the task being viewed), press the button, or reconnect the connection to open a new string; during the retry, the status line and the top of the page write "retrying" with the number of seconds; after "Retry" with the keyboard, focus stays on the status line and then returns to the task header; change task or close the task canceling the current reading (reopening is a new turn, the late reply of the old turn never touches the page). Look for more when fixing, the same type of error: overview hangs, the page stays still under the badge "connect OK" → read overview now waits up to 5 minutes (overview only slows down as dev12; never responds, the badge indicates LOSS CONNECTION).
- **Verification:** The harness has a fake clock (`/?__fake=1`: clock settings, `Date`, `fetch` of the page; actual data from the server). It also has an real-time mode (`run(..., realtime=True)`, proxy `/__log`, `/__hold`, `/__fault` with `count`). The new scenarios are fk_fast, fk_slow25, fk_cycles, fk_switch, fk_timeout (1280, 390), fk_timeout1, fk_disc, fk_ovhang, fk_ovslow, fk_mixed, fk_reselect, fk_reconnect, rt_slow — in the browser testing and V14 of the package (evidence: `evidence/ux-fk_*/rt_*.json`).

<a id="v240dev12-0304112026--obs-1-beta-bốn-p2--một-p3-của-review-phát-hành-độc-lập-codex-trên-dev11-7c8bfca-nguồn-gốc-bằng-chứng-phạm-vi-project-lọc-bí-mật-chi-tiết-theo-lựa-chọn-lối-mởdừng-ghim-cứng"></a>

## v2.4.0.dev12 (03–04/11/2026) — OBS-1 beta: four P2s + one P3 from the independent review of Codex on dev11 `7c8bfca` (Source evidence, project scope, privacy settings, details based on user preferences, way to enable/disable sticky notes).

`2.4.0.dev12` = `2.4.0.dev11` + The revisions R1–R5 of the review that were published in the Codex. 03/11 ~20:57 (`D:\OneCrewRuns\codex-obs1-release-review\review.json`; maintain the direction Gantt/waterfall; No additional features are added. UI In addition to fixing errors, there is still no final review or approval from the Codex. The criteria for submitting before corrections are as follows: `docs/obs1/UX-OBS-1.vi.md` §5; Causes/Methods of Conclusion: `docs/obs1/GIAI-PHAP-OBS-1.vi.md` §10. Each finding has a red mark in the code dev11 before any corrections are made (log in). `D:\OneCrewRuns\obs1\logs\r15\`).

- **R1 — provenance evidence per usage:** `evidence_index` one entry per (seq event, key) with type, timestamp, task, generation, attempt (+ `attempt_basis`), role (`role`), and `output`; built from the full root + child task history, not from the display window; `attempt.*` derives (task, generation) from `node.started` of the attempt; new `timeline_limit`, `timeline_complete`, `evidence_basis`, `timeline[].evidence_count`, `gantt.rows[].inherits[].source_occurrence`; evidence gate membership check across full history (no longer calls `detail`: ~20 ms instead of 3–4 s); `evidence_index[].generation_basis`; `gantt.rows[].inherits` for EVERY row from `node.resumed` (`resumed_seq`; `retained_candidate` removed); only keys present in the store are evidence: blob or manifest snapshot (`evidence_index[].stored` = `blob`|`manifest`|null, `.blob` = present in store; `evidence_keys` only keys present in store; non-empty 64-hex identifiers are no longer entries; `estimate.*` is no longer usage count; timeline rows list only the event's own usage); open manifest snapshot returns JSON file list (`kind: manifest`, `files`, `verified`); `/api/evidence` and `track evidence` for keys not in store → 404 "Evidence not in store…" (previously 503, increased error counter); `track show` text when timeline is truncated applies only to `--json` and the page. Page: log/step/milestone/evidence tabs show usage of the correct event; inheritance and new output appear together; log states parts not loaded. Test `tests/test_obs1_r1_provenance.py`, scenario `prov`.
- **R2 – Scope of the project for the entire model:** The registry hook is located under the entry with the specified identifier (`tracking.project_identity`). Within this scope, only entries related to the project itself are present. The settings for all projects remain unchanged. Test `tests/test_obs1_r23_scope_secrets.py` (R2).
- **R3 – An output filter:** `tracking.outward` is applied to `diagnostics.redact_line` for all strings of overview/detail/evidence. There are two characters (`track list/show`). All elements of JSON in the server are processed (both `/api/health` and errors). JSON represents the error of CLI. JSON is the identifier of `track status/open/stop/serve` (marker, URL, PID, instance, table). This value remains unchanged, as the script uses these values correctly. The raw data is passed through `clean` (no cutting of id/ref: and `clean(value, limit=None)`). The tables remain unchanged. The strings are kept as they are, with each byte being preserved. Test R3 (+ enhanced when combined with other filters).
- **R4 — detail by selection:** detail data attached to selection (`detailFor`); status `loading/error/stale` (`window.__track.state()` adds `detailFor`, `detailState`, `detailError`, `detailOkAt`), `#dconn` and freshness warning `#dstatus`; network/HTTP/rendering errors no longer swallowed; old data command templates are marked. Merge: running detail requests are waited (detail slower than previous poll cycle never appears), late copy completion, "Since Approval" cell does not jump back. Scenario `stale_detail` (desktop, mobile), `slow_detail`; harness has error switch for testing only (`/__fault`, proxy).
- **R5 — hard pin/unpin path:** common script `mo-/dung-trang-obs1.ps1` with `-PinFile`; `track stop --url U --instance I --pid P [--started-at T]` stops exactly one server by identity (holds process handle before check, deletes marker only if marker matches that instance; missing any of three → exit 2, stops nothing); `track open` waits for server up to 30 s and does not leave a server when time expires; open refuses to start if a pin session with the same ledger is alive and unusable; hard pin script pair for release builds from package + verified run (`D:\OneCrewRuns\wf-dev-tools\obs1\tao-loi-vao-obs1.py`, dev tool, not in package); old folder scanner script marks obsolete. Cycle 5 (review integration candidate risks): `/api/health` queries directly, not via machine HTTP proxy (variable `HTTP_PROXY` previously caused `track open`/`stop` to miss server); `track open` child process receives absolute path (`--state-root` relative previously failed); ledger identity compared via `state_root_id` (SHA-256 of resolved path) in `/api/health` and marker, so path looks like a secret (masked by R3) without breaking reuse/stop; under `track open` key, re-read marker (reuse server just built by another open, delete only failed marker); script re-reads pin file immediately before writing and stops its own opened server if pin fails to write.
- **Review risks on integrated candidates (04/11, 4 directions + counter each finding):** V14 of the packet responds to the `prov_more` signal that harness sent (previously `prov` definitely corrupted in the packet); V17 is no longer satisfactory (command/request must be successful, positive control for the process list, `--release-review` write the correct checked wheel); server reads the request body (to 8 MiB) before returning 405 (Windows each resets the connection: WinError 10053); when an answer fails to draw, the page restores both the question note, copy status and the error string; manifest the packet describing the correct build.
- **Package verification:** V14 includes `stale_detail` (desktop, mobile), `slow_detail`, `prov` (end-of-process). The new step V17 checks R1/R2/R3/R5 from the installed wheel (CLI + actual server + script together with `-PinFile`). There is a valid proof of this verification.

<a id="v240dev11-03112026--obs-1-ba-p2--một-p3-của-review-codex-trên-dev10-5e66903-đồng-hồ-timeline-bằng-chứng-theo-thế-hệ-so-thời-gian-theo-giá-trị-bố-cục-1280--local-chưa-tagpush"></a>

## v2.4.0.dev11 (03/11/2026) — OBS-1: three P2s + one P3 of the Codex review on dev10 `5e66903` (timeline, evidence by generation, comparison by value, layout 1280) — LOCAL, not yet completed tag/push

**`2.4.0.dev11` = `2.4.0.dev10` + four fixes per Codex 03/11 ~16:00 review (evidence `D:\OneCrewRuns\codex-obs1-dev10-review\evidence\review.json`); maintain Gantt/waterfall direction; not released, not accepted, not reviewed by Codex again.** Pre-fix acceptance table: `docs/obs1/UX-OBS-1.vi.md` §4. Red negative control on wheel dev9 freezing `93ae9f31…` before fix: `D:\OneCrewRuns\obs1\red-on-dev10\results.json`.

- P2-A – The “current” segment of the timeline remains unchanged when `seq` does not change. `loadDetail` simply skips the rehydration process when there are no new events in the queue. This applies to the rest of the segments as well. However, the segment `to_now`, the “current” segment, and the end of the secondary axis that depends on `gantt.axis.now` of each reply server remain unchanged. Now, when the sequence doesn’t change, the system still receives `detailData` as new data. The timeline is simply rehydrated (`repaintGantt`). The steps of selecting, focusing, scrolling horizontally/vertically are also preserved. The segment that has been confirmed retains its original state. If the connection is lost, the timeline becomes frozen, and it is displayed with the message “Connection lost: Currently displaying old data, timer stopped”. Reconnect → follow `axis.now` of the new reply (without community clock, without double counting). The beginning of the timeline reads “current (… according to the server).” Harness `gantt_now`: three patterns ≥ 1,1 when the sequence is stable → `data-to` of `to_now` increases according to the server clock (compared to a direct read from `/api/task`). It’s exactly `axis.now` of the reply. On the right side of the bar, the left side has ended the process. The “current” line is at the end of the axis. No segments from “unconfirmed” to “confirmed”. Block `/api/*` → stand still + label. Reopen → continue. Red on dev10: `to` remains at a certain value over three patterns, without labels.
- **P2-B — old generation output details compartment for current turn:** `evidence_index` now has one item for each (key, job, generation, turn) — the content-defined-location blob so that two generations of the same output have the same key, each generation still has its own item — and all items of a job bring `generation` (event `attempt.*` take generation from table `attempts`). Details compartment filters by turn (if item has `attempt`) or by (job, generation) of the bar/landmark being selected; separates "Output of this turn (n generation)" (node.produced/verification/attempt.settled/receipt) from "Other proof of this turn"; running turn has no output stating "this time has no output (running)". Valid inheritance by engine mechanism (`node.resumed` with `resume_artifact`/`continues_attempt`, `retained_candidate`) separated in item "Inheritance" with generation/source turn and source field (`nodes[C].resume_artifact`), content opens; no filtering is lost. Trial data P9 (generation 1 continues from the output of generation 0 and has its own output); harness `evid` (P4 current turn new generation does not have item "generation 0 created output", stating no output; old turn has the correct output of generation 0; marker "generated output" leads to the same proof; P9 inheritance + separate output); unit `EvidenceByGeneration`. Red on dev10: item has no `generation`, current turn lists receipt generation 0, model has no `inherits`.
- P2-C – So, the string ISO differs from the offset according to the dictionary: `_timeline_spans` now corresponds to all timestamps with a specified format (`_at`, standard for UTC). The latest timestamp, starting/ending point, min/max is the axis, `now` is the end of the axis. The timestamp is set to `_iso`, which is the value parsed from the data. The broken timestamp is discarded; no fake timestamps are created. Unit `TimelineClock`: Observe `+07:00` with `now` UTC → End of axis = now. The execution ends at 08:01Z. The offset is negative, crossing midnight. Two ways of writing at the same time → Same order/length. observed_at ≠ received (take the observed value). observed_at broken → take the received value. `launched` broken → just set it to the current value. Red on dev10: Same data. `_timeline_spans` dev10 takes the end of the axis = string `+07:00` (larger than the dictionary standard), instead of now.
- P3-D – Timeline with a limited/trimmed width of 1280×720: The columns are wider when reading (`minmax(220px,1fr) minmax(420px,3.4fr)`). The bar width is 170 pixels. The `min-width` hard borders of the chart are removed when the chart size is ≥ 900 pixels. Below 900 pixels, the elements still scroll within a separate area. The spacing between elements extends down to 1400 pixels. From 1400 pixels onwards, the right column becomes 300 pixels wide. The labels don’t slide out of the chart’s boundaries. This prevents 27 pixels of horizontal scrolling. The bar width is ≥ 12 pixels across all sizes. For the desktop version, `gantt` is used. For P8 and P4, `.gscroll.scrollWidth ≤ clientWidth` is used. The bar width is ≤ 180 pixels. The chart size should be ≥ 500 pixels. For ux08, 390/390 remains unchanged. In dev10, `scrollWidth` is 667, while `clientWidth` is 540. The bar width is 210 pixels.
- **Test data:** P9 (unit fixture + package script `ux`); additional harnesses `gantt_now`, `evid` (V14 = 22 script executions); `OBS1_UX_ONLY` is used to run part of the process during development.
- **Verifier (third snapshot of dev11):** `powershell_template()` uses only the filtered environment `AI_MARKERS`. Previously, it used the original environment of the shell. Therefore, the shell uses `CLAUDECODE` as the verb that is guarded during the session AI. This results in `p2a`/V16 being corrupted during the coordination process, even though the page is correct. The package can now be executed from a signed shell. The product code remains unchanged.
- **Limitation:** Chrome headless runs on virtual time (`--virtual-time-budget`), so all timing measurements in the harness compare against the server clock, not the page clock; package `onecrew-2.4.0.dev10-obs1-beta` (already reviewed by Codex) is not overwritten — new package `onecrew-2.4.0.dev11-obs1-beta`. Gate 2.2 is not rerun. Details in `docs/obs1/limits-obs1.md`.

<a id="v240dev10-03112026--obs-1-timeline-ganttwaterfall-làm-trung-tâm-màn-chi-tiết-hai-p2-của-dev9-câu-hỏi-bám-chỉ-số-quote-powershell--local-chưa-tagpush"></a>

## v2.4.0.dev10 (03/11/2026) — OBS-1: Timeline Gantt/waterfall serves as the central focus of the details; two P2s from dev9 (questions related to indicators, quotes PowerShell) — LOCAL, not yet tag/push

`2.4.0.dev10` = `2.4.0.dev9` + key design directions 03/11 ~ 13:30. Not yet released, not yet reviewed or approved by Codex. The acceptance table was written before the revisions were made: `docs/obs1/UX-OBS-1.vi.md` §3.

- **Gantt/waterfall timeline (`tracking.py` `_timeline_spans` → `detail.gantt`, page `gantt()`):** tree of *task section → turn* on the left (fold/unfold each task section; old turns folded as "history (n)", dimmed), bars on the **same time axis** in the middle (`reserved` slot = `attempts.created_at`→`attempt.launched`, `execution` = `attempt.launched`→`attempts.updated_at` when settled, `wait` = executor wait with `until`, `verification` = `node.produced`→`node.verification`, `to_now` = from latest data milestone to "now" for the running turn — striped, "unconfirmed"), ◆ milestone for instantaneous events (node.started/produced/verification/held/resumed, observe blocked; plan.approved/accepted/closed/questions on Plan row), "now" line, legend, range selection (all / last 1 hour / last 15 minutes), horizontal scroll only within timeline region; detail pane on the right (≥ 1100 px) or below: precise milestone, seconds, wait, check, hold reason, nearest observation, output/evidence of selected turn or event (view content immediately). Click/Tab+Enter to select bar or milestone; hold selection via poll and resize. Missing milestone → do not draw, note "undetermined"; no ETA/percentage/estimated wait. Detail pane order: top (name, status, step, need you) → Need you (fold) → **Timeline** → stats card → task section table → event log (fold) → technical.
- **P2-A (dev9) — reading question item jumps to another request when list changes:** `data-k` of the question card is now `need:<REQ id>:<revision>` (not just an index); open/focus/copy status follows this; when the open request disappears (answered/closed) or the build changes, the page shows a note "no longer waiting / build changed: old command template no longer valid" (hidden) and removes the copy status. Negative control harness `p2a` (answer question 1 while question 2 is open, then answer question 2 itself, via real CLI) is red on wheel dev9.
- **P2-B (dev9) — incorrect command quoting in PowerShell.** The supported shell is **PowerShell**. Use single-quoted arguments (`'` → `''`). Start the command with `& '<venv>\Scripts\onecrew.exe'` to identify the runtime explicitly, followed by `--project '…' --state-root '…' question answer … --reference '<…>'`. `reply_shell`. The unit test and V16 wheel check ran a real `powershell.exe` from `.ps1` with `$SDK = "CHANGED"` on the path `demo$SDK 'q' (a)&b``t`. The parser received the path intact and the test ledger recorded the answer. The dev9 double-quoted form changed the path to `demoCHANGED…` and was rejected.
- **Test data:** P8 consists of two tasks that are executed simultaneously through `engine.run_batch(slots=2)`, using the executor declared as `isolate`. There is an overlap between these tasks along the axis. The project PS contains special characters. The package script `ux` corresponds to this scenario.
- **Verification.** Unit checks `GanttSpans` and `PowerShellTemplate`. The `gantt` harness compared left/width for each segment with milestone JSON, within 0,6% of the axis. It covered overlap, `to_now`, milestone markers, the legend, selection during polling and resizing, suppressing P3/PB, P5 pending and a 15-minute interval. `p2a`. Package checks included V14 (20 runs) and V16 (real PowerShell with special paths). Gate 2.2 was not rerun.

<a id="v240dev9-03112026--obs-1-vòng-uiux-theo-review-codex-trên-dev8-hai-p2-đồng-hồ-mẫu-lệnh-trả-lời-tràn-402-px-ux-ad--local-chưa-tagpush"></a>

## v2.4.0.dev9 (03/11/2026) — OBS-1 rounds of UI/UX based on Codex review in dev8: two P2s (clock, response template), overflow of 402 px, UX A–D — LOCAL, not tag/push yet.

`2.4.0.dev9` = `2.4.0.dev8` + review Codex UX on dev8. It hasn’t been released yet, nor has it been reviewed by anyone. The acceptance table was written before the changes were made: `docs/obs1/UX-OBS-1.vi.md` §2.

- **P2-A — "Since approved (calendar)" clock stands when ledger has no new event:** page only rebuilds details when `seq` changes (correct), but clock adds `(now − lần poll cuối)` to the built value, so every poll without a seq change reverts the clock to the old value. Now the value carries the build milestone (`data-live-at`) and advances from that milestone via system clock; rebuild/reload task/reload takes the value with the new source + new milestone (no double counting); completed or unapproved tasks have no clock. Negative control: harness `clock` is red on wheel dev8 (`D:\OneCrewRuns\obs1\red-on-dev8\results.json`), green on dev9; test value with simulated time in model (`ElapsedClock`).
- **P2-B — reply command missing `--reference` (parser `questions.py` mandatory) and missing project/ledger:** `needs_user[].options[].reply_command` is now a **full command template** `onecrew --project "<p>" --state-root "<s>" question answer <id> --revision <rev> --choice <id> --reference "<lý do hoặc bằng chứng của bạn>"`; the `--reference` part is user-filled, marked (`mark`) and called the template, with a "Copy Template Command" button; `placeholders`, `reference_placeholder`, `reply_note`. Owner/version/AI-session guard remains. Check: unit test runs template via `onecrew.console` from cwd with spaces (missing `--reference` → exit 2, ledger unchanged; filled → writes test ledger, question detached "need you"); V16 package same lesson on CLI installed from wheel; harness `ux03` checks real clipboard content (`readText`) and reports copy failure with manual copy box.
- **Overflow at 402 px on 390 px (turn 11:06 of coordination session, not reproducible on turn 10:50):** cause is `<select>` project with option = long path (`…obs1 thu 2.4.0.dev8 20261103-110652\project with space`): `max-width:100%` of select calculated by `label` parent, while label (flex item, `min-width:auto`) is wide per content → page width 402 px. Root fix: `label{min-width:0;max-width:100%}`, `select{min-width:0}`; fixture/scenario uses long project folder name; harness `ux08` lists elements exceeding right edge (not just `scrollWidth`) and checks when opening command modal.
- UX A–D: Quick filtering of chips “requires your input/is blocked/is currently being processed”. When reading details of ≥ 900 pixels, the list of items is condensed (IDs/paths are hidden). The first part of the details includes: name + status + current step + “n questions waiting for your response” (links to the corresponding items). Numerical labels are placed before the items. The item “Requires your input” contains each question. `details` – Separate headings, not combined. This shows the reason/impact/options/command patterns. The status is updated through polling. The attempt table has a timer only when there’s an end point and measurement value (`measure.attempts[].execution_seconds`). When the attempt is ongoing, it’s marked as “undefined” (no timer). The Vietnamese language output is in `title`. The reason for the status is “reason (engine)”. There are symbols like ▶ ◔ ■ ✔ ✓ □ ? displayed outside the color box. `current_step` “Waiting for you to answer n questions”.
- **Check:** `test_obs1_ux` (+3), harness adds `clock`, `ux03b` (3 questions), fixes `ux03/05/06/07/08`; test data: P1 has 3 questions, task name is naturally long, project has a long folder name; packages V14 (17 runs) + new V16. Gate 2.2 is not rerun.

<a id="v240dev8-03112026--beta-obs-1-vòng-uiux-theo-hướng-blazo--định-danh-server-của-track-open-nhánh-claudeonecrew-obs1"></a>

## v2.4.0.dev8 (03/11/2026) – Beta version OBS-1 in UI/UX, following the Blazo approach and the server identification of `track open`. Branch `claude/onecrew-obs1`

Prerelease `2.4.0.dev8` = `2.4.0.dev7` + rounds UI/UX (review Codex UX On dev7: UX-01…UX-08+ P2 server identification; not yet reviewed or approved by Codex. Branch `claude/onecrew-2.4`, tag/package `v2.4.0.dev6` And… `v2.4.0.dev7` It doesn’t change. The matrix remains the same. UX Written before editing: `docs/obs1/UX-OBS-1.vi.md`.

- **Page (`tracking_web.py`), new layout:** overview (line-style list: status, name/objective, current step, relative update; ID/path/adapter dimmed; filter project + status + "needs you", search) → task details (title + current project, objective, question card with options and `--choice <id>` command to **copy**, status card/output/since approved (calendar)/attempt/wait/estimate, work item table) → timeline grouped by plan and each work item, old → new by seq, generation/attempt history and technical events collapsed, click a step to view evidence for that step → evidence has name/type/timestamp, view content directly on page. Two columns (≥ 900 px, fixed details scroll separately) / one column with "← List" (< 900 px); no horizontal page scroll, technical table scrolls in its own region. Select via mouse or keyboard (line `role=option tabindex=0`, ↑↓/Home/End/Enter/Esc), Enter moves focus to detail title; URL `?plan=&project_id=` follows selection (`pushState`/`popstate`), reload and Back maintain context. Details only rebuild when ledger `seq` changes; on rebuild, keep open items, focus element, scroll position, and selected step; relative time updates in place. Answering details of unselected tasks is ignored (token). Changing project closes details of tasks in other projects. Visible focus (`:focus-visible`), one default light + dark theme following OS. No task control buttons.
- **Model (`tracking.py`)**, with the same source as CLI/JSON:. `status.outcome` + a label for the three “completed” states (`OUTCOME_WORDS`: already delivered/checked, waiting for delivery/closed). Instead of “completed”, it’s used here. `elapsed.label` = “from the time of review (calendar time, including waiting time)”. CLI indicates “from the time of review”; “already running” is omitted. `current_step` (One line of steps at the current time, with a source). `needs_user[].options[].reply_command` (One command for each choice). `reason`/`impact`/`recommendation`. `evidence_index` (One blob per time point: the first event mentioned here – kind/at/node/attempt/label/stale).
- **P2 server identification (`track open`):** `/api/health` and marker `tracking/server.json` carry `instance` (nonce), `version` wheel, `state_root`, `project_id`, `pid`; `open_page` is reused only if `reusable()` matches all four plus PID, the marker lacks an instance (old wheel), the server does not respond, the gate is answered by a different process, or version/ledger/scope differ → open a new server, report `refused.reason`, do not kill anything; lock `tracking/open.lock` (O_EXCL, old > 60 s considered missed) for concurrent opening; marker writes atomically and is deleted only if it still belongs to itself. New: `track status` (marker + health + conclusion), `track stop` (stops only the server matching the marker: PID + ledger + instance; old/wrong markers are only deleted), `track open --no-browser`; `ONECREW_TRACK_MARKER_DIR` places markers/locks outside the ledger directory (real ledger has no extra files). Script packages: `verify/mo-trang-obs1.ps1`, `verify/dung-trang-obs1.ps1`.
- **Verification.** The 14 cases in `tests/test_obs1_ux.py` cover labels and outcomes, `current_step`, commands for the current selection, `evidence_index`, server identity using a real server and port, an old-wheel marker, a busy port, locking, concurrent opens using real child processes, and `stop`. `tests/test_obs1_browser.py`, `tests/obs1_ux_harness.py`, and `tests/obs1_ux_fixture.py` exercise the real page in headless Chrome with a same-origin harness. The 14 scenario/viewport runs include at least three polls, writes to the ledger while reading, reload, Back, races, lost/restored connections, and screenshots. Package checks include V14 (the installed wheel’s harness with the `ux` scenario) and V15 (real `track open` from the wheel). The four earlier P2 checks (`test_obs1_p2`) and the OBS-1 suite still passed. The full 2.2 gate was not rerun.
- **Limitations:** `claude` is a dummy value. The operation is performed by the harness (not a real user, nor a screen reader). It’s a Chrome headless scenario. Details: `docs/obs1/limits-obs1.md`

<a id="v240dev7-03112026--beta-obs-1-màn-hình-theo-dõi-chỉ-đọc-onecrew-track-nhánh-claudeonecrew-obs1"></a>

## v2.4.0.dev7 (03/11/2026) — Beta version OBS-1: Read-only monitoring interface (`onecrew track`), branch `claude/onecrew-obs1`

Pre-release `2.4.0.dev7` = `2.4.0.dev6` + OBS-1 (roadmap §0.9, design §2.10). Not the entire roadmap yet; MR-R and OBS-2 haven’t been finalized yet. The production version hasn’t been tested yet. It’s placed on the branch `claude/onecrew-obs1`, which is derived from `01b6f62`. The branch `claude/onecrew-2.4`, tag `v2.4.0.dev6`, and the dev6 package remain unchanged. The test point is `BAT-DAU-THU.vi.md` within the package OBS-1 (`verify/thu-goi-obs1.ps1`).

- **New:** The command group `onecrew track list|show|evidence|serve|open` operates within a read-only state model (`onecrew/v2/tracking.py`: plan.*, `engine.state`, table `attempts`, `executor.observed`, `requests`, `notice.exception`, `estimates`, `execution_mode.measure`, `hold_views`); a open table `mode=ro`; CLI and local web pages (`tracking_web.py`, `http.server` stdlib on 127.0.0.1); only GET, HTML per file, poll 2 s) read together with dict. States with sources (currently in progress/waiting/blocked/completed/undefined) are separated from the output level (not created/yet created/checked/submitted); old generations and old attempts do not change the state (timeline marked); overlap = union; ETA represents a range or “undefined”; external session OneCrew = “not tracked”; all strings through `diagnostics.redact_line`. No control buttons, no separate progress tables, no models.
- **Fix (review Codex 03/11 on snapshot `bf6994f`, 4 P2):** P2-01 closed plan (`plan.closed`) no longer "reviewed": output from node; P2-02 observed progress of old attempt to late no longer change attempt running status (progress clear according to current attempt; history tick `attempt cũ`); P2-03 recorded wait interval `until` (same attempt + ref) is history, not current wait; duplicate/late event does not reopen; wait interval of attempt ended no recorded `until` = "not clear end"; P2-04 server `--project-only` rejected (403) every other `project_id` on overview/task/evidence; all project mode is still narrowed.
- **Check:** `tests/test_obs1_p2.py` (10, red on `bf6994f` → green), `test_obs1_tracking` (18), `test_obs1_web` (7, Chrome headless), `test_obs1_installed` (1, wheel outside checkout); V13 packaging step (four negative controls from installed wheels via CLI/HTTP). Gate 2.2 fully complete, not rerun for this moment.
- **Limitations:** `claude` is a placeholder for all tests. The latency measurement is taken from small logs. Chrome headless mode is not supported. It’s not verified (127.0.0.1). The changes made in P2 have not yet been reviewed by the Codex. Details: `docs/obs1/limits-obs1.md`

<a id="v240dev6-02112026--beta-24-s1s2abc-xác-thực-api-cho-advisorreviewer-bộ-thử-trong-gói"></a>

## v2.4.0.dev6 (02/11/2026) — beta 2.4: S1/S2/A/B/C, API authentication for advisor/reviewer, test suite in package

**Beta version (prerelease) `2.4.0.dev6` of 2.4, not the stable `2.4.0`; not yet accepted for production.** Use on a project copy and private ledger; do not install automatically on runtime/real ledger. Entry point: `BAT-DAU-THU.vi.md` in the package (script `verify/thu-tay/`).

- **New (compared to 2.3.0.dev10/dev11):** S1 reports an error once, along with the diagnostic report (`support report|show|status|bundle|…`); S2 patches (OneCrew) from the report, continuing from where it left off (`support target|artifact|install|recheck|rollback`). It conducts tests on a copy of the system, moves the hook at a safe point, and retreats under certain conditions. Bytecode execution is not performed yet (`.pyc`). A worker reads the source code according to its permissions (`authority.read`, `sources`); B operates in a working context based on consumers (`knowledge.delivered`, delta, checkpoints, `wiki consumers`); C handles step 0 and the execution of nodes (`plan step0 show`, `execution-mode`, `engine measure`).
- **API authentication for advisor/reviewer Claude CLI** (hotfix 2.3 `2.3.0.dev11`, integrating original fix + negative control): `auth: subscription|api` on the contract, `plan advise --auth api`; key applies only to the CLI process; `credential_missing`; no fallback; **added in 2.4:** keys reflected by the provider are masked `[withheld]` in errors/blob/problem. No real API call during the mock build (CLI mock); `~/.claude/settings.json` on the machine may alter CLI authentication behavior.
- Errors have been corrected in versions from dev2 to dev6: F1 determines the identity of venv based on its content and creation date. F2 decides whether to move or retreat from the data that has been tested. F3 ensures that all dependencies are properly resolved; publishing is not done by default. P1 in dev3’s bytecode `.pyc` is executed incorrectly before being rejected. P1 in dev4 retreats from executing the bytecode after it has been modified. All programs in venv have read the bytecode from a separate empty directory; they do not receive `PYTHON*`. P3 involves handling the documents within the package. The test set is reviewed (registry is isolated, returns to A/B, the name of the output directory is cleaned up by removing only those files with ownership marks, dot-source is preserved, and the markers for the current session are kept AI).
- **Installation/Upgrade/Return:** README from package §2–3; `BAT-DAU-THU.vi.md` §2 (quarantine mode), §5 (return: A re-install the wheel; B after S2, only `support rollback` remains; refusal is correct). Upgrade from 2.3 (dev10/dev11) to maintain the database, plans, and history. The plan includes `auth`, which can be read in both directions (dev10 ignores `auth`).
- **Verification limits.** All checks used a fixture worker. Real models and providers, the pilot, owner acceptance and the manual S2 trial on the user’s machine were still outstanding. See `docs/limits-final.md` in the historical package.

<a id="v240dev5-02112026--bản-thử-24-sau-review-codex-trên-dev4-ứng-viên-beta-chưa-nghiệm-thu"></a>

## v2.4.0.dev5 (02/11/2026) — trial version 2.4 After reviewing the Codex on Dev4 (beta candidate, not yet finalized).

Fixed a Codex finding on `2.4.0.dev4` (`4f03e54`, wheel `8fa0dfde…`): 1 P1, negative control red on dev4 code before the fix (checkout test and run-check step on the dev4 package itself).

**P1 (2.4-S2) — bytecode modified after check still runs on rollback:** `_old_runtime` compares `.pyc` of old runtime, but the ledger read step (`_read_check`, `onecrew compat scan`/`plan show`/`engine …`) and event classification step (`event_classes`) run old runtime followed by `__pycache__` of venv, so `.pyc` is modified immediately after the comparison is executed (Codex: `marker_created true`, `reader_pair[0].problems []`). Now all venv programs checked while `hotfix` runs (identity check, ledger read step during rehearsal install/rollback and recheck, event classification step) run in `checked_run`: bytecode comes from a single empty separate directory (`PYTHONPYCACHEPREFIX`, `-X pycache_prefix` + `-B` for `-I` run), does not write bytecode, does not receive `PYTHON*` variables from terminal (same class: one `PYTHONPATH` loads onecrew different from checked runtime). The check immediately before writing hook sees and rejects modified `.pyc`. **Package verification kit:** add V31 (from installed wheel, via real caller `_rollback` on real ledger: `.pyc` modified immediately after comparison → ledger read and classification still run but marker file does not appear, pre-hook check rejects; old runtime intact reads and classifies). V31 FAIL on dev4 package. **Keep:** 2.3.0.dev10, 2.2, real ledger/hook/runtime; no push/tag/publish.

<a id="v240dev4-02112026--bản-thử-24-sau-review-codex-trên-dev3-ứng-viên-beta-chưa-nghiệm-thu"></a>

## v2.4.0.dev4 (02/11/2026) — trial version 2.4 After reviewing the Codex on dev3 (beta candidate, not yet finalized).

Fixed two Codex findings on `2.4.0.dev3` (`5a7a8ef`, wheel `35c78a49…`): 1 P1, 1 P3; each finding had a red negative control on the baseline before the fix (checkout test and run-check step on the dev3 package itself).

**P1 (2.4-S2) — incorrect bytecode still executes before being rejected:** `hotfix.identity` receives results from the interpreter's comparison of `.pyc` files and then runs `onecrew --version`, so modified bytecode executes before `verify_installed` reports an error. Now `onecrew --version` runs only when all `.pyc` files in the wheel have answers and match the compiled version (`unproven_caches`); if the interpreter does not answer, answers are missing, or `.pyc` is unreadable, execution stops there (`entry_blocked`). The check run reads bytecode from a separate empty directory (`PYTHONPYCACHEPREFIX`), so even if `.pyc` files are modified immediately after comparison, they do not run. Similar error behavior on rollback: all `.pyc` files of the old runtime (old runtime milestone ignores cache) are compared before running the old runtime (`_old_runtime`, `venv_caches`); a long list replaces the command line. **P3 — documentation in the package is out of sync:** dev3 package has `docs/limits-final.md` (section S2, B) differing from `limits-s2.md`/`limits-b.md` and containing old claims; README states "not reviewed by Codex" while limits state otherwise. Now packages built from snapshots have corrected documentation; test `test_v24_docs_sync` enforces that each limit item matches every line of the corresponding milestone limit file; README points to the review status line in the Limitations section. **Package verification kit:** adds V29 (from installed wheel: `.pyc` modified → rejected, marker file does not appear, `onecrew` of venv not run; old runtime on rollback also behaves this way; intact venv still runs) and V30 (documentation in package is consistent, README correctly states version/commit/wheel). Both FAIL on dev3 package. **Keep unchanged:** 2.3.0.dev10, 2.2, real ledger/hook/runtime; do not push/tag/publish.

<a id="v240dev3-02112026--bản-thử-24-sau-review-codex-vòng-1-trên-dev2-ứng-viên-beta-chưa-nghiệm-thu"></a>

## v2.4.0.dev3 (02/11/2026) — trial version 2.4 After reviewing Codex in Round 1 on dev2 (beta tester, not yet finalized).

Fixed four Codex findings on `2.4.0.dev2` (`61862e6`): 2 P1, 1 P2, 1 P3; each finding had a red negative control on the baseline before the fix, and four independent review loops on S2 after the Codex review (the fifth fix loop, `bb19222`, contained only tests, not a separate re-review), two loops on B (records: `D:/OneCrewRuns/v24/codex-r1/`).

**F1 (P1, 2.4-S2) — runtime fixes are still accepted as correct artifacts:** `verify_installed` hashes the CONTENT of each installed file against the RECORD of the checked wheel (does not trust RECORD in venv); checks `.pth` (read utf-8-sig), `.pyc`, links/junctions, and unknown files; the venv creation milestone (`pyvenv.cfg`, `Scripts/`, the rest of site-packages) is written to the ledger immediately after the first check; any reuse/recheck/rollback must match; no program in the venv is run before all static checks pass; real entrypoints are verified via `PYTHONVERBOSE`; a venv without a milestone in this ledger cannot be reused and cannot run; each ledger corresponds to one venv (`<venv>-<version>-<sha8>-<root8>`). The new owner command `support cleanup --venv` (rejected in the AI session, even with abbreviated options) deletes incomplete venvs in the exact shape of this ledger, without crossing links/junctions, and never deletes an already-declared target venv. **F2 (P1, 2.4-S2) — rollback uses data milestones after rehearsal:** fences and snapshots of attempts/actions are read in a SINGLE SQLite pass before writing, then compared immediately before the first hook write and after the last write; data changes between rehearsal and transition → `refused`/`refused_unsafe`, never `rolled_back`/`switched` on unrehearsed data; window violations (both sides) are no longer dead ends: the owner reruns `rollback`/`install` to re-rehearse current data; status reports follow the actually running hook; claims include pid/creation time/host, are renewed before each phase, and claims of dead processes on this machine are taken over; old venvs are compared against the write milestone recorded before installation prior to rollback; settings files already redirected to a third exe are not overwritten. **F3 (P2, 2.4-B) — long dependency chains leak retracted knowledge:** remove `INPUT_DEPTH`; `working_context.decide` traverses all producer attempts reachable via `node.started` (explicit stack, full memo, cycle blocking, `MAX_WALK` failure closes); producer attempts always fetch from the ledger via node + receipt + generation; if a receipt indicates a different attempt → "cannot verify" → `input_changed`, never default to `publish`; hold reasons explicitly state the unverifiable part. **F4 (P3) — records:** test counts separate total/pass/fail/skip/expected failure; gate `61862e6` records exactly 217 module runs for 2.097/2.097, shared log receipts do not double-count; S2 limits no longer record "alpha only S1/S2"; reports/contracts/wiki sync with dev3 package. **Package verification kit:** add V26 (6-node chain, retracted at start → `engine verify` refuses, independent nodes still verify), V27 (transferred venv with modified file keeping RECORD → recheck and reinstall refuse, hook unchanged), V28 (write to ledger after rehearsal rollback → no `rolled_back` on unrehearsed data); all three FAIL on dev2 package, pass on dev3 code; FINAL package checks 28 steps. **Keep unchanged:** 2.3.0.dev10, 2.2, real ledger/hook/runtime; no push/tag/publish.

<a id="v240dev2-01112026--bản-thử-24-đủ-năm-mốc-s1-s2-a-b-c-ứng-viên-beta-chưa-nghiệm-thu"></a>

## v2.4.0.dev2 (01/11/2026) — trial version 2.4 Five milestones have been reached: S1, S2, A, B, C (beta tester, not yet verified).

This is a set of tests based on this snapshot. The `2.4.0.dev1` items within `D:\OneCrewRuns\v24\pkg-trial` are merely tests to verify the functionality of the build/verification tools. Guidelines: `docs/v24/HUONG-DAN-SUPPORT.vi.md`, `HUONG-DAN-SOURCE.vi.md`, `HUONG-DAN-CONTEXT.vi.md`, `HUONG-DAN-BUOC-0.vi.md`. Report `docs/v24/BAO-CAO-2.4-2026-11-01.vi.md`.

**2.4-S1 – Report an error once:**
- `onecrew support report`: A code `FB-…`, which is idempotent with respect to `--key`. It can automatically assign plans/revisions/attempts/node/versions when necessary. It does not generate any false results.
- `support bundle`: local diagnostic archive per allow-list, manifest per source (included/missing/truncated/withheld/not_applicable…), line-by-line filtering, 256 KB/file limit, 200 events/tasks, 8 MB/archive; no upload, no program execution.
- The log/run-time is corrupted: The report is recorded in the spool (`support-spool/`, `python -I -m onecrew.v2.support_spool`), `support import-spool`. If nothing is recorded, then NOT is reported as “recorded”.
- `support classify/link/status/show/confirm` and the notification of the status change via outbox is available; `support confirm` is the command from the owner, which was rejected during the session AI.
- `install.doctor_facts()` separates from `doctor` (output `doctor` remains unchanged).
- **2.4-S2:** `support target add` (commands from the owner), `artifact` (byte wheel = sha manifest; commit = the tree that has been checked by the plan for correction), `install` (new version of venv compared to the old version; testing on a copy of the file; hook is set at a safe point; `support_install:<id>` permission is missing, so `blocked_by_authority` is also missing), `recheck` (checks are performed again using the engine; at the destination or in the copy with the specified name), `resume` (through the guard engine), `rollback` (only when the old runtime can read the current data), `learn` (lessons learned from the root plan for correction).
- Fix after independent S2 review (S2-R01–R12, S1-R21/R22): wheel must contain exactly the files of the checked commit (no surplus/missing, RECORD/METADATA correct); new venv `<venv>-<version>-<sha8>`, reuse only if wheel correct; `support rollback` is owner command requiring `support_install:<đích>` authority; "installed/checked at target" calculated by running hook; default lock includes version and image, re-occurrence after patch is new report; rollback only if old runtime readable, state calculable, and all new event types known; consumer unreadable rejects; intent before each transition, exclusive claim, check transition window; `target add` immutable (except `--replace`); add secret template; rehearsal copy contains only necessary blobs and is deleted, with `support cleanup`.
- Post-independent review S1 (R01–R08, P3) fix: filter secrets by replacing the exact secret portion (header, URL, `export`, `--password`, key format, PEM) within `feedback.json`; `--task` accepts only root/task child, profiles must not contain other reports; 8 MB limit applies to all sources (`over_cap`); "processing" status only when plan is approved and still open; spool retains version at report time, corrupted spool files go to `rejected/`, spool from subdirectories is imported; rule blocks `support confirm` in hook, `--by owner` is rejected in AI session; resubmitting with same content without `--key` receives correct code; task support never runs; versions 2.2.0.dev18/2.3.0.dev10 still read ledgers with support records.

Markings/Signposts 2.4-C (Instructions: `docs/v24/HUONG-DAN-BUOC-0.vi.md`):
- The proposal for step 0 (W47) includes three optional fields: `preserve`, `investigation`, and `estimate`. One of these fields is used to indicate whether the rule is enabled. This value remains unchanged during editing/ deletion operations. It can also indicate that there is insufficient data available. The proposal also includes fields for tracking the process, with clear directions and boundaries. The remaining fields are marked as “unknown” and are not used in the evaluation process. `plan step0 show <plan> [--json]` is used to indicate the type of card involved; it’s only used for reading purposes.
- The survey at step 0 was rejected when the investigation was completed. It was only read during the investigation process. If the unknown item is still open, then the review process continues.
- Optional capabilities `execution-mode`: selecting and recording `run_now` / `overlap` / `continue_worker` / `tools` / `wait` along with reasons (Q2, `node.started`, new events `workflow.mode` of class B); read↔write in the same file and with the same label `resources` should not run concurrently; the delivery cost is not yet measured, which is `unknown`, not 0; no need to check if the model is running alongside the worker, as no child tasks are created. No adapter holds the model state (`session.reuse: false`). The root does not declare any capabilities that run like 2.3.
- `engine measure <plan>`: Number from the ledger (read-only). Without observation, it’s `unknown`.

[Marks 2.4-A and 2.4-B] (Directions: `docs/v24/HUONG-DAN-SOURCE.vi.md`, `docs/v24/HUONG-DAN-CONTEXT.vi.md`)
- 2.4-A – A worker reads the source code according to the rights granted to it: The node declares `sources` {read, max_rounds, max_chars_per_round} for `list`/`search`/`read`/`page` using JSON along with `continuation`. The next iteration of the execution sequence on the working tree is performed during the first run. The file that needs to be modified and not yet committed is present. Hard links and junction points are rejected. The result page includes information about the source code, lines, blobs, coverage, `withheld`, and `next_cursor`. The root node has read rights granted by `authority.read` (if not available, then `scope.owned` + `understanding.target.paths`). Nodes that exceed their rights are rejected during revision. The limits are based on requirements, iteration count (Kiro 15,000 characters including the schema), and sequence numbers (`max_rounds` counts from the beginning, not reset when changing child tasks or controllers). Repeats are rejected, and only the next page is allowed. The node continues to report its results. The node does not declare `sources`, so the prompt, schema, and receipt of 2.3 remain unchanged. `onecrew.paging` and `onecrew.v2.source_tools` are added to the wheel. Instructions: `docs/v24/HUONG-DAN-SOURCE.vi.md`.
- 2.4 – An independent review: All valid Git names must be matched or listed in `withheld`. There must be a reason for `max_rounds` being present in every iteration of the node during the process. `rounds_exhausted` should still be present if there are any exceptions. `authority.read` also limits `read` of the node. The number of iterations should be based on actual requirements. The lines that are cut off should be marked with a symbol. All lines that match the file should be readable. The results should be recorded without any errors or issues during execution. If the sequence of bytes cannot be read, then the iteration should be rejected. The node that writes to the file must still write at least one file in the final response.”
- **2.4-B – Working context according to the consumer:** Each attempt to transfer knowledge or read files involves an event `knowledge.delivered` (class A). The next attempt involves receiving `delta` instead of the entire history of previous attempts. The candidate based on `must`/`fact` has been updated or replaced. The file has been changed, or the input is not published or verified as currently done. The node is rerun in the next generation within the remaining budget (up to 2 times), or it remains unchanged at `knowledge_changed`. The independent branch continues to run. The command is to read only `onecrew wiki consumers --plan P`. Guidelines: `docs/v24/HUONG-DAN-CONTEXT.vi.md`.

<a id="v230dev10-31102026--beta-23-sau-review-codex-trên-dev9"></a>

## v2.3.0.dev10 (31/10/2026) – Beta version 2.3 after reviewing the Codex on dev9

It’s a beta version – not yet reviewed or approved by Codex. It’s not a stable version yet. `2.3.0` The results, limitations, and test results are as follows: `docs/v23/BAO-CAO-2.3-DEV10-2026-10-31.vi.md`

Compared to the beta version `2.3.0.dev9`:
- **P1:** When a file is converted into a hard link, or a directory is converted into a junction point, during the time when OneCrew is checking and reading the data, those files or directories cannot be stored in Git’s repository, snapshots, or wiki pages. Git no longer processes the tree of files during the indexing process. Every file is opened, processed based on its handle, and remains open while Git reads the data.
- P2: The gate separation is achieved, but there is a failure. It’s considered a failure, but it’s not counted as a success. An unexpected success is never considered a success either. The exception U1 is limited to `U1-20261031-V23-GATECOUNT-1..3` according to the ownership rights of 31/10.
- The dev9 report corrects the execution source of the gate (source on the snapshot; 22/217 times have been recorded using the wheel), as well as the number of tests for B2 (13).

<a id="v230dev9-30102026--bản-beta-23"></a>

## v2.3.0.dev9 (30/10/2026) – Beta version 2.3

**Beta version (prerelease), not yet accepted, not reviewed by Codex; not the stable `2.3.0`.** Use on a project copy and separate ledger. Gate 2.2 runs fully on the correct snapshot of the package; results, limits, and test commands: `docs/v23/BAO-CAO-2.3-DEV9-2026-10-30.vi.md`.

Compared to alpha `2.3.0.dev8`:
- **B2:** Commands that only display status information (`plan show`, reports, evidence comparison, handoff) no longer break down the content of names that have hard links or are located after junction points within the repo’s object storage. These are markers from the data stat information. Therefore, the artifacts still appear as they were before. Sparse checkout does not re-open these paths for reading.
- The image of the node range is stored as bytes only when the two reads match each other (i.e., when one directory becomes a junction between the two reads, with nothing being left in the ledger).

<a id="v230dev8-30102026--bản-alpha-23"></a>

## v2.3.0.dev8 (30/10/2026) – Alpha version 2.3

This is the alpha version – it hasn’t been reviewed by Codex yet. The “gate” mechanism 2.2 isn’t yet activated in this snapshot. It should be used only on project copies and private logs. Alpha documentation: `docs/v23/ALPHA-2.3.0.dev8.vi.md` (Trial phase, expected results, limitations, list of blockers A/B/C). The rest of the process will be carried out during the beta phase.

Compared to `2.3.0.dev7` (no handover):
- **Do not read files with other names on the disk (AL-01):** The image of the node’s range for the worker (and the directory names that are not related to Git) rejects files with hard links. This is because the name of those files could be `.env`, home directory names, or some other name. In the past, this information was stored in the worker’s snapshots and prompts. The node does not run due to the name of the file.
- The wiki editor does not follow the links (AL-02). The pages are either hard links or symlinks, and cannot be read. Junctions in the wiki are not allowed. The directories in the wiki are also links, but they cannot be read. Each name listed in `problems` of `wiki pages` is such a link.
- The script attempts to execute a command with a alpha thread: `verify/thu-goi.ps1` runs in addition to `verify/alpha_flow.py` (init and wiki operations, knowledge for tasks, results have been verified as knowledge. The root is reused again, and the guard hard link is also used). It also leaves behind `feedback-alpha.zip` so that it can be sent back.
- The Race `.onecrew` of the index is temporarily not calculated, as the artifact (starting from 2.2) has been modified (`git rm --cached -f`).

<a id="v230dev7-30102026-không-bàn-giao-thay-bằng-230dev8--bản-thử-23-wiki-của-project-tri-thức-có-bằng-chứng-dọn-và-tiếp-quản"></a>

## v2.3.0.dev7 (30/10/2026, not delivered: replaced with 2.3.0.dev8) — trial version 2.3: project wiki, evidence-based knowledge, cleanup and takeover

**Test version (prerelease), not yet accepted, not reviewed by Codex.** Use on a project copy and separate ledger. Lacks full acceptance from the owner, real pilot, and real provider, so this is not the stable `2.3.0`. Built on beta 2.2 (`2.2.0.dev18`). Versions 2.2.0.dev4…dev19 have no entry here; their notes are in the report and handover package for each version.

What does the user have:
- **Wiki on init (2.3-A1, WI-01…05):** `onecrew init` creates wiki scaffold `docs/wiki/` (`README.md`, `project.md`, `lessons.md`), or reuses existing wiki or `wiki.paths` directory. Re-running does not change any bytes. Init does not overwrite, does not write outside repo or via link/junction. Broken `config.json` stops init and writes nothing (previous version overwrites it). Project already initialized with 2.2: re-init preserves ledger, config, plan, budget, and hook. Guide: `docs/HUONG-DAN-WIKI.vi.md` §0.
- **Reading and delivering knowledge (2.3-A1):** The worker of the engine receives a packet of knowledge that comes from the wiki and the database. This happens according to the permissions of the node, as well as the relevance and threshold requirements. The mandatory steps are carried out without any interruption. The worker continues to read the data using the pointer. The receipt is sealed correctly, corresponding to the package that was delivered. Command: `onecrew wiki show|read|pages`.
- **Recording of knowledge with evidence and reuse (2.3-A2):** If the checks for the node are passed, then it is recorded for the project. The new root and new processes are reused. Updates, replacements, and storage are effective for subsequent accesses. No loss of any version is incurred during the update process. The entities related to knowledge that have been recorded are two projects with `--key`. The command is `onecrew wiki record|withdraw|archive|summarize|export|history`.
- **Cleanup and takeover (2.3-B):** If the controller `engine step` is dead, then `onecrew executor recover` confirms that the cleanup has been completed. The next step is to keep the node running again, just once more within the same budget.
- **Hook and plan lint** (fixes issues in beta R15 B1, B2, B4, B6, as described in `2.2.0.dev19`): `Remove-Item Env:X -ErrorAction SilentlyContinue` is not considered a file record. `<`, `>`, and `|` in the string with brackets are not interpreted as redirects. `plan lint` clearly states that `budget.max_calls` should not be counted during the period under AI. The “hook” is triggered once when the waiting time reaches the owner’s limit.
- **Fix the errors:**
  - The findings are as follows: Codex review for dev2 (P2-01…03), dev3 (general record not applicable), dev5 (P2-A test script, P2-B knowledge key between projects, P2-C `.env.example`, P2-D `[S1][S2]`).
  - verifier: `ids` pattern has anchor or flag; with `(?i)` two ids differing only by case are one id; check `ids` fails if no id found; name 8.3 rejected immediately at proposal; Git-less directory with identifiable `.env` is allowed; forbidden file not read under different name (Git artifact with one name as hard link or via junction stops check and `plan approve` with reason, before Git reads content); bare source keeps leading dot and `./x`, `../x` counts only adjacent pages: previously missing source in parent directory could pass due to same-named file at repo root (bug since 2.2);
  - Knowledge: Requires reading through the upgrade instructions correctly for the correct subject; item 2.2 must not conflict with `lesson-`; `wiki history` must not reveal any secrets related to other projects; the item on the page outside the budget can be recovered.
- `onecrew --version`.

Changes to be noted: If `ids` does not find any IDs, then it does not pass. This applies even to plans that have been approved before this version. Remove `ids` from the milestone or add IDs. `plan approve` and the verifier reject Git working trees with hard links or junctions. This also applies to repos that deliberately keep duplicate files using hard links. Separate copies should be created and reviewed again.

Installation, testing, limitations, and how to return to 2.2: `docs/v23/BAO-CAO-2.3-DEV7-2026-10-30.vi.md` (§3.1, §4), `docs/v23/tools/limits-final.md`, `README.md` of the package.

<a id="v220dev3-v22-trust-fixes-sửa-các-lỗi-codex-tìm-ở-8383446-không-thêm-tính-năng"></a>

## v2.2.0.dev3 (v22-trust-fixes: Fixes errors found in Codex at 8383446. No additional features added.)

- **Mobile hook** (P0.1): lacks `--project`; the hook aggregates plans applicable to a call and blocks if **any plan enforce blocks**, considering two roles: **session plan** (`CLAUDE_PROJECT_DIR`) considering the call; **plan of another repo touched by the call** (repo containing the Edit/Write path — cwd is not the search location for Edit/Write —; for shell commands: repo containing cwd and repo of every writable path) considers only what the call does within that repo (write path lies in that repo, plus `bash_deny` and naming rules); its `stopped_with_report` plan only rejects calls writing to its repo. Each search location goes up to the repo root. Unapproved plans (accepted, proposed), in log mode or absent, never widen another plan's block. The hook's naming rule examines each segment of the command. (The first dev3 version only considered `CLAUDE_PROJECT_DIR`; the second version implemented "first found plan wins" and aggregated all plans considering the call, causing a sibling repo plan or parent checkout plan to mistakenly lock a worker session.) Intended consequence: scratch folders or nested worktrees inside another repo with an enforce plan are still blocked by that plan. The hook's naming rule only matches `.onecrew` (and `onecrew/plans`) when it is a path component, not a suffix of `11.OneCrew`. When a session lacks its own enforce plan, the plan of the repo containing cwd rejects both unresolvable write targets (`$PWD/x`), as in 2.1. Limitations (parking): a session opened in a subfolder of a project where AI writes a fake `.git` in a subfolder loses the project's plan; ledger registration locking is not absolutely atomic; plan lookup cost per hook call is not optimized; the way the hook reads shell commands as text leaves cases like: `cd x && …`, `Set-Location`, or `git -C` within the same command (cwd changes between commands), a junction created immediately within the same command, subcommands in `$(...)`, backticks, `Get-Content (...)` or `where { }`, and PowerShell's backtick escape character. Losing `<project>/.onecrew/active-plan.json`, or even `.onecrew/` (losing `config.json`), while the project's own state-root copy still exists, still finds and blocks: the `hook-projects.json` ledger (project → state-root, within the default state-root, outside the project) written by **the hook itself every time it reads `config.json`** and by `onecrew init`; the ledger resides in `permissions.deny` and the list of protected paths, written via key + renamed temp file, and does not remove entries for unmounted disks.
- **Reviewer** (P0.2, P0.3): reviewer tree = real index + modification of the file already in index (new file already `git add` in diff); that tree must be identical artifact (compared to the list of git paths): different places — unfollowed file not ignored, `git rm --cached`, `git add -f` file ignored not commit, assume-unchanged/skip-worktree, submodule not stage — as a landmark `inconclusive`, the reason for stating the path and the causes (`not_shown` in the receipt); artifact taken first, tree snaps once, diff cut from the right tree (recognition with `base_tracked` and `tracked_tree`); changes during review → `inconclusive`; artifact not built → receipt `inconclusive` with reason, not making `verdict run` error. Diff cut with `--ignore-submodules=none` (configuration `ignore=all` does not hide a submodule changed commit, and it is never a neutral change), `--submodule=short` (`diff.submodule=log` does not lose the header line), `--no-renames`, fixed prefix; each change path must have the correct line `diff --git a/<path> b/<path>` (compared to the whole line, as git writes the name with special characters). git path only shows `Binary files differ`: real binary file **** — EVERY existing copy (old and new) has byte NUL and none starting with BOM UTF-16/32 (image, jar) — has been named by diff and **not** blocked pass; all other cases (device `-diff`, diff driver binary or `core.bigFileThreshold` kept out of diff; binary is replaced by script; text is inserted NUL; text UTF-16/32) → `inconclusive` with name. Limit: the test is byte NUL, so the text file only has NUL (no BOM, one copy) is considered binary. git commands list the path running at the root of the repo (`diff.relative=true` does not hide the file when running from subdirectory).
- **Neutral** (P0.4): remove the default list (`NEUTRAL_DEFAULT`); only `scope.neutral` contracts self-declared are neutral, and a submodule (gitlink) commit change is never a neutral change, even if its path lies within `scope.neutral`. Change behavior compared to 2.2.0.dev2: commits that only modify `docs/**`, `*.md`, `CHANGELOG*` now re-run the `command` milestone if the contract is not declared.
- **Inheritance** (P0.6): The signature consists of the title, verifier, `covers`, and the full text of each output marker. The marker `reviewer` checks the rules for independence in the new revision. The remaining limitations are as follows: The output is identified by its position (`O<n>`). Therefore, an output is inserted at the beginning of all `O<n>`s that follow it. The markers themselves are re-run. There is no distinction between case-changing and meaning-changing operations.
- **Report** (P0.5): `plan report` uses the same milestone view as `plan show` and prints the correct status (milestone `stale` shows `cũ`, inherited milestone shows `pass (kế thừa từ bản N)`, including the conclusion line), without printing the final verdict result; the reviewer note for the inherited pass is included in the report. Accepted plans are read **from the `plan.accepted` record** (the latest verdict of each `receipts`), not recalculated by new rules and **no `kế thừa`/`trung lập`/`stale` text** (items that carried a pass are in the `carried` field of the event), so an accepted plan via 2.1 or old rules reads correctly as when accepted and its report **does not change byte**. The only exception: an accepted plan via dev2 due to inherited verdict — the old report incorrectly recorded "no verdict" for that milestone, now shows pass as it was accepted via. `accept` rejects artifacts with all zeros. `plan digest` does not change.
- UTF-8(P0.7): All commands that involve hooking operations. stdout/stderr UTF-8 And the module… `onecrew hook <verb>`); `init`/`merge_settings` Just replace the handler. OneCrew Cai: It’s the handler of other tools that also mention the module’s name.
- **Recognizing OneCrew hook handlers.** `onecrew init` updates only handlers whose command structure matches an installation form OneCrew supports. The parser recognizes the packaged executable and supported Python checkout forms, including quoted paths and explicit project or state-root arguments. It checks the handler type, entry point, arguments, hook verb and permitted options. Shell command strings receive stricter checks because the shell interprets their contents. Explicit argument arrays are handled separately. Unrelated tools, wrappers, modified entry points, ambiguous commands and sibling handlers are preserved. `onecrew doctor` uses the same tokenizer to locate the executable at the start of a command string.
- **Protected directory names and scratch paths.** The hook compares path components using Windows normalization rules, including case, separators, trailing spaces and trailing dots. Names that merely share a prefix with a protected directory are treated separately. A scratch exemption requires every supported interpretation of the argument to stay within the designated scratch directory. Other protected paths in the same command remain subject to checks. The regression suite covers normal paths, quoting, punctuation and ambiguous inputs. Two known cases can block legitimate work. Static inspection of shell text has limits where the final target is only known at execution time.
- **Tree code** (D3): The code for the tree, read from the input/sheet, should be in hexadecimal format 40/64. It should be followed by `--end-of-options`. There are no trees that can be used in “track-only” mode. Therefore, `inconclusive` has a valid purpose. `verdict run` does not cause any errors.
- Tests: `tests/test_v2_trust_fixes.py` (Each bug has a test that fails on the faulty code; `8383446` or the first version of `38e1703`); several tests ensure that the behavior is not changed in the old code. Four tests of `tests/test_v3_verify_cost.py` are changed according to D4/D5 (`test_the_default_neutral_paths_are_read_not_written`, `test_neutral_globs_do_not_cross_a_slash_except_double_star`, `test_an_untracked_file_is_never_in_the_diff_and_verdict_diff_makes_no_call_and_writes_nothing`, `test_the_same_after_a_pass_the_pass_remembers_the_tracked_tree_not_the_untracked_files`); two checks are changed to `2.2.0.dev3`. `docs/v2-verify-cost.vi.md`.

<a id="v220dev2-đợt-1-kiểm-rẻ-hơn-giữ-sáu-bất-biến"></a>

## v2.2.0.dev2 (Phase 1: Verification of cost-effectiveness, maintaining six invariants)

- Verdict is **inherited** to a new approved revision when the milestone (title + verifier) is byte-identical and the artifact is identical, or (milestone `command`) differs only in `scope.neutral`; `plan show` has `carried_from`, `neutral_diff`, `stale`; `verdict run` checks order and "passed" before running. No additional events/tables. `docs/v2-verify-cost.vi.md`.
- `scope.neutral` (By default, it is read as `docs/**`, `*.md`, `CHANGELOG*`; these values are not recorded in the contract). `accept` receives the inherited verdict through a neutral difference, and `carried` is recorded.
- Reviewer only reads tracked files: diff between two tracked-only trees pre-recorded in the ledger (`base_tracked` in the first `plan.approved`, `tracked_tree` in the reviewer receipt; base = the most recent pass of that same milestone with the same configuration, if none then `base_tracked`; if both missing then clear error, no fallback); `verdict diff --plan P --milestone M`, `verdict artifact --plan P`. `owner accept --artifact-sha` only accepts 40/64 hex codes and git accepts codes after `--end-of-options`.
- `plan lint`: `criterion_literal_present`, `criterion_vs_non_goal` (warning), `criterion_no_fail_clause` (rejection), `--ack-criteria`; `unknowns_missing` + `understanding.no_unknowns_because` in lint and approve. `examples/contract-template.json`.
- `plan report`: Item “Reviewer notes outside the criteria”.
- Tests: `tests/test_v3_verify_cost.py`. Two old assertions have been changed according to the new rules (listed here to avoid confusion): `test_a_verdict_does_not_survive_an_amendment` has now been changed to the main milestone M1 (milestones that remain unchanged will be inherited); `test_a_diff_over_the_cap_is_not_reviewed_in_part` has now become a large commit file (files that are not tracked are not included in the diff); both version checks have been changed to `2.2.0.dev2`.

<a id="v220dev1-g2-cài-xong-là-có-sổ-hook-và-lệnh-chủ-sở-hữu"></a>

## v2.2.0.dev1 (G2: Once installed, there will be a ledger, hooks, and ownership commands.)

- `onecrew init [--state-root P] [--shared] [--yes]`: Create a ledger, `plans/owner-rules.md` (template in the wheel), `.onecrew/config.json`. Also, combine the hook into `.claude/settings.local.json` (`--shared`: `settings.json`) according to the key. There is `.bak`, ask y/N. It doesn’t change any bytes during the second run. Check Claude CLI (found + logged in). If not logged in, still record it and exit with 1.
- The hook used in the init function uses the file `onecrew` that has been installed (`onecrew hook <verb>`). It does not store the path to the Python script, the repository, or `--project/--state-root`. The hook retrieves the project from `CLAUDE_PROJECT_DIR` and the ledger from `.onecrew/config.json`. `permissions.deny` adds `owner approve|accept|enforce|record`. `hook install --print` (checkout) maintains its original state, using the same list of denies.
- `onecrew doctor`: A line of PASS/WARN/FAIL for Python, git, Claude CLI, login, ledger, config.json, hook, and plan is open. Exit 1 occurs when FAIL occurs.
- `onecrew owner approve|accept|enforce|record`: Replace four scripts with `scripts/owner/*.ps1`. Fix `--by owner`, which was rejected during the AI session, just like the old verbs.
- Three new commands are in English. `ONECREW_LANG=vi` has been translated into Vietnamese (`onecrew/v2/messages.py`); the old output remains unchanged. `docs/README.en.md`.
- The template for rule `owner-rules.vi.md` + `owner-rules.en.md` is a package of data related to the wheel (`onecrew/templates`); `plan rules init` is read from it (default is the original version for the Vietnamese version, `ONECREW_LANG=en` for the English version). If `plan`/`verdict`/`owner` does not have `--state-root`, then `.onecrew/config.json` of the project is read.
- `tests/test_g2_install.py`.

<a id="v220dev0-g1-lõi-v2-cài-được-bằng-pip"></a>

## v2.2.0.dev0 (G1: Core v2 can be installed using pip)

- The Wheel consists of a core + `onecrew.v2` + `onecrew.v2.verifiers` (the list of `py-modules` is in `pyproject.toml`). The command `onecrew` for the Wheel is router v2 (`plan`, `verdict`, `hook`). `onecrew_cli.py` at the checkout is still a full router v1 + v2. Details: `docs/v2-core.vi.md`.
- Separate the core from v1 by moving the shared parts (one source; v1 re-imported): `budget_core` (read budget), `independence`, `task_intake` (`submit` of task neo, `outcomes`, `recommend`), `onecrew/v2/changes.py` → `onecrew/solution_changes.py`. The ledger, type, and event payload remain unchanged; the old ledger is read as before.
- Find Claude CLI by operating system (PATH), then `~/.local/bin`, npm global... All errors are listed wherever they were found. The default model (Opus 5.5) is located in a module (`onecrew/v2/claude_cli.py`). It has been overridden by `ONECREW_DEFAULT_MODEL`.
- `tests/test_g1_core.py`: Closure import, finding CLI (posix/nt simulation), metadata packaging, default model.
- No longer in the wheel: `onecrew-entry-mcp` (running from the checkout).

<a id="v210-20102026-có-gì"></a>

## v2.1.0 (20/10/2026) What’s that?

v2 = **Work contract for AI**: AI can only run within a contract that has been approved by the owner. There are six invariants: if there is no approved contract, then it cannot run; if it’s outside the specified range, it will be stopped; if the budget is exhausted, it will stop working; if there is no verdict yet, it won’t proceed; the author doesn’t review his own work; only humans can approve the work.

Core Part v2 (Sections L1–L2, Item 3, Item 4):
- The ledger records the invoices and verdicts for each milestone (L1).
- Hook for Claude Code: PreToolUse, UserPromptSubmit, Stop; `hook install --print` in configuration (L2).
- Verifier `command`: Execute the command to perform a clean checkout on L1.
- Verifier `reviewer`: The independent model checks the differences based on 3 criteria (item 3).
- Milestone `owner-manual`: The owner shall read and approve it by themselves (L1).
- `plan report` (4 lines of Vietnamese text + 7 items) and `plan digest` (item 4).

v2.1 Addition:
- Job 9: fields `origin`, `decisions`, `items[].source`, presentation fields; gate `approve` is strict when `<state-root>/plans/owner-rules.md` exists; `plan advise` (advises Opus, 3 fixed questions compared to the rules file; mandatory when `decisions` is not empty or size M/L); `plan rules init|show`.
- Job 11a: `plan lint`; verifier `command` fails to close (empty output, fast but silent operation, control characters missing, execution files missing → `inconclusive`); hook Stop releases when there are pending bills or when the owner question is open; `amend` after reviewing, freezes the changed milestones again.

Evidence: 14 actual jobs in `state-v2-real` (11 have been completed), approximately 290 tests.

<a id="giới-hạn-đã-biết"></a>

## Known limits

- Hook Stop only sees the invoice after the command has been executed. It requires an event called “start of execution” – ** presumably 11b**.
- `contract.validate` still accepts control characters in `argv`; only `plan lint` and the verifier can detect this.
- `command` milestone remains `inconclusive` even when passed: the check command must print the result.
- Verifier `command` from Flutter was unable to resolve the path dependencies for the brothers on a clean checkout; he performed a check in the worktree (like `run_flutter_checks.py`).
- The error rate of the advisor has not been measured yet.
- The R1 rule in `examples/owner-rules.vi.md` is incorrect. It should be “debug for testing purposes”. It’s correct to build the debug version during development. The release version should be built only after everything is completed, after the tests have been passed, and after the owner has tested it on the device. This issue is expected to be fixed in version 11b.
- The Hook only reads the text of the command; the Python script constructs the command by concatenating strings, which still happens through the Hook class (see `docs/v2-parking-lot.vi.md`).
- Reviewer: Each call costs approximately 9k tokens of cache; differences exceeding 120 KB are not allowed to be reviewed (`inconclusive`); it has not been checked whether `evidence.file` is included in the differences.
- `plan report` The number of commands/tokens has not been counted yet. There is no HTML yet.
- Some tests v1 are already available (for example, `test_sandbox_gate` when the worktree path is long); they are not caused by v2.

<a id="cách-chạy"></a>

## How to Run

CLI (From the repo folder):

```
<python> -X utf8 onecrew_cli.py --project <repo> --state-root <state-root> plan|verdict|hook ...
```

- Hook: `hook install --print` in configuration, attached to `.claude/settings.json` of the project.
- Running the verifier: `verdict run --plan <tên> --milestone <Mx>`.
- Report: `plan report`, `plan digest`.
- The verbs of the owners (`approve`, `accept`, `enforce`, `verdict record --by owner`) are only entered from the terminal of the respective owner, not from the session AI.
- The ledger and contracts are located in `<state-root>` (`ledger.sqlite3`, `plans/`, `policy.json`); `.onecrew/active-plan.json` in the project is a template for reading.
