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

## v2.5.0.dev36: lệnh nâng cấp cho máy khác (NANGMAY), lỗi đọc git không còn thành "không có test" (BAOVETEST), trang Công việc của worker (TRANGCV), nhận ba bản CLI đang cài (CLIPIN), hai sửa test (A1A2)

- **NANGMAY, cài và nâng cấp trên máy khác:**
  - `scripts/upgrade-onecrew.ps1` cài mới hoặc nâng cấp: mặc định chỉ thử, `-Apply` mới làm thật, `-Rollback -Apply` trả lần nâng cấp gần nhất. Hướng dẫn bắt đầu (`docs/GETTING-STARTED.en.md`) dùng script này.
- **BAOVETEST, lỗi đọc git:**
  - Đọc HEAD lỗi không còn thành danh sách test rỗng: `plan lint` cảnh báo `owned_tests_unknown`, hook từ chối sửa tệp trông như test trong phạm vi (`existing_test_unknown`) cho tới khi đọc được. Xem `docs/cam-sua-test-cu.vi.md`.
- **TRANGCV, trang Công việc của worker:**
  - Trang theo dõi hiện việc của từng worker, các lượt chạy song song, kết luận soát gắn với bản của plan và tóm tắt bàn giao; tiêu đề nêu worker lỗi hoặc chưa rõ kết quả.
- **CLIPIN, ba bản CLI đang cài:**
  - `provider doctor` nhận đúng ba chuỗi `codex-cli 0.171.0`, `2.1.331 (Claude Code)`, `kiro-cli 3.5.0`, mỗi bản có một tệp bằng chứng trong `docs/`; bản khác vẫn bị từ chối. Script kiểm: `scripts/verify_provider_cli.py`, `scripts/verify_kiro_cli.py`.
- **A1A2, hai sửa test:**
  - Phép kiểm số bản của `tests/test_g1_core.py` nhận bản dev của mọi dòng; thêm test cho một lần `plan lint` báo cùng lúc hai cảnh báo của LINTTEST và VER60B. Không đổi mã sản phẩm.
- **Đóng gói:** thêm năm module `onecrew.v2.tracking_activity*`.

## v2.5.0.dev35: mẫu prompt có phiên bản (QLMAU), nhắc tách phiên (TACHPHIEN), sổ quyết định của chủ theo repo (SQD), cấm sửa test có sẵn (LINTTEST), đo ca đỏ nền ngay trong lượt kiểm (VER60B), một trang theo dõi nhiều sổ (TRANGGOP), mẫu vai đi cùng gói cài (GOIVAI), bản xuất kế hoạch khớp sổ (BANXUAT)

- **QLMAU, mẫu prompt có phiên bản:**
  - Mỗi mẫu (giao việc, lời chủ, sáu mẫu vai) mở đầu bằng dòng `onecrew-mau: ten=<tên> phien-ban=<số>`; dòng `reminded` và dòng bàn giao ghi phiên bản mẫu đang dùng. Nhãn mẫu nằm ở cuối lời nhắc giao việc.
  - `onecrew mau list` và `onecrew mau lint` chỉ đọc tệp mẫu. Xem `docs/mau.vi.md`.
- **TACHPHIEN, nhắc tách phiên:**
  - `hook prompt` nhắc mở phiên mới khi ngữ cảnh lớn, nghỉ quá hạn bộ nhớ đệm hoặc plan sang giai đoạn mới; chỉ nhắc, mỗi phiên nhiều nhất 3 lần. Xem `docs/tach-phien.vi.md`.
- **SQD, sổ quyết định của chủ theo repo:**
  - `onecrew decision add|list|show` (ở lệnh đã cài) ghi quyết định theo phạm vi, đúng lời chủ; lúc mở phiên liệt kê quyết định còn hiệu lực; plan thường trực giao việc mà không nêu quyết định thì được nhắc, không chặn. Xem `docs/quyet-dinh-chu.vi.md`.
- **LINTTEST, cấm sửa test có sẵn:**
  - `plan lint` cảnh báo `owned_covers_existing_tests`; hook từ chối sửa test đã có trong HEAD trừ khi hợp đồng cấp `authority {"edit": true, "edit_tests": true}`. Xem `docs/cam-sua-test-cu.vi.md`.
- **VER60B, vá lỗ "đạt giả" của bộ kiểm:**
  - Mẫu bộ kiểm nhận `--base` và đo ca đỏ nền trên cây gốc ngay trong lượt kiểm; `plan lint` nhắc khi script bộ kiểm nêu tệp nền lưu sẵn (chỉ nhắc).
- **TRANGGOP, một trang nhiều sổ:**
  - `onecrew track open --so <sổ>` (hay `track serve`) xem thêm các sổ khác của máy trên cùng trang, mọi sổ mở chỉ đọc. Xem `docs/trang-gop.vi.md`.
- **GOIVAI, mẫu vai đi cùng gói cài:**
  - Sáu mẫu vai là `onecrew/templates/role-*.md`, nên máy chỉ có bản cài vẫn thấy đủ tám mẫu ở `onecrew mau list`; mẫu trong `<dự án>/docs/vai3` thắng mẫu cùng tên mẫu của gói. Xem `docs/mau.vi.md`.
- **BANXUAT, bản xuất kế hoạch khớp sổ:**
  - Nghiệm thu và `owner close` ghi lại bản xuất cho hook; `doctor` báo bản xuất còn giữ repo trong khi sổ đã kết thúc; bản xuất hết hạn được thả khi sổ của repo nói đúng việc đó đã nghiệm thu hoặc đã đóng. Xem `docs/ban-xuat.vi.md`.
- **Đóng gói:** thêm `onecrew.v2.tach_phien`, `onecrew.v2.sqd`, `onecrew.v2.tracking_gop` và sáu tệp `onecrew/templates/role-*.md`.

## v2.5.0.dev34 (26/11/2026): plan thường trực và nhắc lời giao việc (GSDP-A), mô hình 3 vai (VAI3), quan sát phiên giữ tóm tắt giao việc (QSAT), trang theo dõi ở địa chỉ cố định (URL9692), nhãn vai cho việc con (NHANVAI), danh sách task đọc được (TENTASK), lệnh chủ đóng việc cũ (DONGVIEC)

- **GSDP-A, cho phiên điều phối chạy dài:**
  - Hợp đồng khai thêm được `"standing": true`: plan hết hạn lúc duyệt + `budget.time` phút (tối đa 20 ngày, xuất lại không kéo dài); Stop không chặn và không ghi dòng mỗi lượt. Plan thường như cũ.
  - `onecrew init --remind on` thêm mục `hook remind`: dưới plan thường trực, lời giao thiếu mục của mẫu `<sổ>\plans\mau-giao-viec.md` thì có một dòng `reminded` và lời nhắc. Chỉ nhắc, không chặn.
- **VAI3, mô hình 3 vai (chủ, phiên trao đổi, phiên điều phối):**
  - Dưới plan thường trực, chủ gõ thẳng vào phiên thì Claude được nhắc ghi lời đó vào sổ yêu cầu và báo phiên trao đổi; sổ có một dòng `reminded` không chứa chữ chủ. Chữ nhắc sửa ở `<sổ>\plans\mau-loi-chu.md`, tệp rỗng là tắt.
  - Nhắc ngân sách theo từ khóa chỉ xét chữ chủ gõ, ở mọi plan: tin của phiên khác và thông báo của app không bật nhắc.
  - Mẫu vai (vi, en) ở `docs/vai3/`; trang `plan present` nêu plan thường trực trước khi duyệt.
- **QSAT, bộ quan sát phiên Claude:**
  - Một lần giao việc giữ một dòng tóm tắt đã che (tối đa 160 ký tự, lấy từ trường mô tả ngắn); không bao giờ lưu lời giao hay tin nhắn.
  - Phiên gắn theo dự án của chính nó thì vẫn gắn khi đọc hay chạy lệnh ở dự án khác có plan. Bản ghi cũ chưa rõ vẫn để chưa gắn.
- **URL9692, địa chỉ cố định cho trang theo dõi:**
  - Sổ có `tracking.json` (`{"port": N}`) thì `track open` và `track serve` luôn mở ở cổng đó và server không tự tắt; sổ không có tệp thì như cũ.
  - `--port` vẫn đè lên tệp; cổng bị chương trình khác giữ thì báo và dừng.
- **NHANVAI, nhãn vai cho việc con của plan nội bộ:**
  - Trường `"role"` không bắt buộc; trang theo dõi có khối "Danh sách task" hiện @vai và chữ trạng thái. Nhãn chỉ để hiện, đổi nhãn không chạy lại việc con.
  - Bảng vai và vùng tệp (tùy chọn) chỉ báo, không chặn. Xem `docs/nhan-vai.vi.md`.
- **TENTASK, khối Danh sách task đọc được (chủ nghiệm thu bản 4 trên sổ phát triển 26/11):**
  - Việc con khai thêm được tên ngắn cho người (`"title"`, một dòng, tối đa 80 ký tự).
  - Việc con cũ không có `"title"`: trang lấy phần đầu ngắn của mục tiêu khi phần đó đọc được; mục tiêu là chữ máy hoặc phần đầu chỉ là một động từ thì trang đặt tên từ việc con làm, bắt đầu bằng việc làm (thư mục đọc, số tệp, tệp viết hay sửa; việc tích hợp nêu số việc con nó chờ). Tên này không nói được nội dung.
  - Bảng "Phần việc" dùng cùng tên ngắn, xuống dòng được; mở một dòng thì thấy cả mục tiêu và mã việc con.
  - Đầu khối Danh sách task có một dòng tóm tắt từ số liệu sổ.
- **DONGVIEC, chủ đóng việc cũ:**
  - `onecrew owner close <plan> --reference "…" [--dry-run] [--human]`: chủ đóng một việc đang đề xuất, đã duyệt hoặc đã dừng; sổ thêm một dòng ghi lời chủ, không xóa gì. Phiên AI bị từ chối, cả khi chạy thử.
  - `--dry-run` kiểm như thật nhưng không ghi gì.
  - Hook thôi giữ việc chủ đóng; việc đóng bằng câu trả lời "dừng" vẫn giữ như cũ. Xem `docs/dong-viec.vi.md`.
- **Đóng gói:** thêm module `onecrew.v2.giao_viec`.
- **Giới hạn đã biết:** việc nhận lời chủ dựa vào lớp bọc chữ của app (lời chủ nằm sau một lớp bọc trong cùng lượt không được nhắc; app đổi định dạng thì có thể nhắc thừa); lời nhắc không bảo đảm Claude làm theo; công tắc "tự làm" của phiên điều phối chỉ là chữ; nhãn và bảng vai không đổi quyền; hook người dùng của máy chỉ đổi khi chủ tự cài bản mới.

## v2.5.0.dev33 (23/11/2026): trang theo dõi theo mockup (UIMOCK), trang việc đọc đúng trạng thái (UI58), quan sát phiên Claude (OBS3), review ngoài gắn việc sửa (RM1), tệp phụ thuộc của mốc lệnh (VER60, chưa nghiệm thu), tài liệu CAT14; chủ nghiệm thu UIMOCK, UI58, OBS3, RM1 trên sổ phát triển 23/11

- **UIMOCK, trang theo dõi giống mockup duyệt 19/11:**
  - Thanh 4 mục (thanh dưới trên điện thoại), nút i / ? / giao diện sáng-tối, chú thích và giới hạn.
  - Tổng quan: 7 chip cần chú ý, thẻ phiên, thẻ dự án, biểu đồ 14 ngày, việc nền và khóa dùng chung.
  - Công việc: danh sách một dòng mỗi việc, 6 chip trạng thái có số; trang việc có 4 ô (Đầu ra / Còn tin được? / Bước tiếp / Bạn quyết) và các hàng "Xem sau" thay cho thẻ; mở việc nguội khoảng 1 giây.
  - Danh sách đang đọc thì nói bằng chữ; trình duyệt đóng kết nối giữa chừng không in lỗi ra cửa sổ của chủ.
- **UI58, trang việc đọc đúng trạng thái:** mỗi lần kiểm đạt được so với dự án hiện tại như `plan report`; lần đạt mà mã đã đổi ghi "Cần kiểm lại", không tính; hết giờ ghi "Chưa kết luận" kèm lý do; bước kế của chủ nói đúng là của chủ.
- **OBS3, quan sát phiên Claude (chỉ khi cài hook với quan sát):**
  - Chỉ ghi cho phiên chạy trong một dự án có trong danh sách dự án của hook trên máy đó, không phải mọi phiên.
  - Ghi lời chủ gõ (đã lọc), câu AI hỏi và lựa chọn, tên lệnh chạy nền, đường dẫn tệp ghi ra ngoài dự án, lúc bắt đầu/kết thúc; không ghi nội dung tệp hay kết quả lệnh; mỗi dòng nhãn "chưa xác thực".
  - Trang việc có hướng đi của việc gắn với quyết định.
- **RM1:** kết quả review ngoài gắn với việc sửa đúng phạm vi và lần kiểm lại; mở lại trang việc theo phạm vi; giữ thứ tự hàng đợi khóa qua các bước engine; thời gian chờ chủ không tính vào ngân sách.
- **VER60 (chưa nghiệm thu):** lint nhắc khai `inputs` cho mốc lệnh; mốc lệnh có khai `inputs` giữ lần đạt khi chỉ tệp ngoài phạm vi đổi (mốc không khai vẫn dùng cả cây như trước); `track copy-view` xem giao diện trên bản sao sổ.
- **CAT14:** tài liệu bắt đầu lại, README và hướng dẫn cài đặt cập nhật.
- **Test:** một test trình duyệt cũ (OBS-2C) đưa theo bố cục mockup, mọi khẳng định giữ, mã sản phẩm không đổi.
- **Kiểm:** UIMOCK, UI58, OBS3, RM1 do chủ nghiệm thu trên sổ phát triển 23/11. Lần đầu chạy toàn bộ test cho một bản 2.5, chia ba phần, so từng ca đỏ với nền dev31 đo cùng cách; kết quả và tên các test đỏ sẵn có trong ghi chú phát hành.
- **Giới hạn đã biết:** dọn thư mục tạm có thể xóa nhầm bản kiểm đang chạy; đường dẫn sâu làm hỏng ghi dấu vết kiểm ("cannot lock ref"); dòng "Chưa xác nhận được kết quả" của CLI; VER60 chưa nghiệm thu.

## v2.5.0.dev31 (19/11/2026): theo dõi việc nền (#55 BG-A), không review trùng (#36), khóa tài nguyên dùng chung (#32), giao skill cho worker (#41); chủ nghiệm thu DEV31 trên sổ phát triển 19/11

- **#55 BG-A, theo dõi subagent và việc nền:**
  - Chỉ đọc. Host báo qua hook, OneCrew ghi lại và hiện trên trang theo dõi.
  - OneCrew không bắt đầu, dừng hay chạy lại việc nền.
  - Lượt mẹ dừng thì việc con là "chưa rõ", không bao giờ thành "xong".
- **#36, một yêu cầu kiểm = một lượt reviewer, một lần trừ ngân sách:** giữ đúng khi trùng, sai thứ tự, kết nối lại, chưa rõ kết quả, crash, và đi qua nhiều cửa (candidate → verdict). Sai bản, sai artifact hay sai tiêu chí là một yêu cầu mới.
- **#32, khóa tài nguyên dùng chung cho cả máy:**
  - `resource_lease` cho các tài nguyên nặng đã khai báo, dùng chung giữa các sổ và plan.
  - Chỉ token mới nhả được khóa.
  - Engine giữ khóa cho worker đã khởi chạy, kể cả cả cây tiến trình trong Job.
  - Chỉ nhả khi tiến trình chết đã được xác nhận, hoặc khi sổ ghi lượt chạy đã kết thúc. Lượt khởi chạy mà không ghi PID thì giữ tới khi sổ ghi kết thúc.
  - Trang theo dõi có mục khóa dùng chung, không bao giờ ghi "còn chạy" hay "sẽ nhả" khi chưa xác nhận.
- **#41, skill v1:** giao một skill đã duyệt và đã ghim cho worker native. Từ chối khi sai quyền, sai dự án, skill cũ, bị sửa, bị thu hồi hoặc không hợp việc; có rollback.
- **Kiểm:**
  - MA–MD là verdict lệnh kiểm trên artifact `655edbf4`; MO do chủ thử và nghiệm thu.
  - Codex review 10 vòng; vòng cuối không còn P1/P2.
  - Trước Codex có các lượt review độc lập.
  - Chưa chạy toàn gate.
- **Giới hạn đã biết:**
  - **#55:** chưa chạy với host Claude thật; BG-B chưa mở.
  - **#36:** fail ghi ở môi trường khác vẫn tính là cùng câu hỏi.
  - **#32:** controller treo thì khóa giữ tới khi bước trả về; dòng lượt chạy bị xóa tay khỏi sổ thì khóa có thể bị nhả; chưa có lệnh chốt lượt khởi chạy thiếu PID; PID bị tiến trình khác dùng lại hay worker ở máy khác thì giữ khóa.
  - **#41:** worker managed chưa nối.
  - Bốn issue vẫn mở.

## v2.5.0.dev30 (18/11/2026): hook người dùng (#25), chặn lệnh git làm mất việc (HOOK30, #12), các bản vá theo 5 vòng review của Codex; chủ nghiệm thu FIX25B trên sổ phát triển 18/11

- **#25, hook người dùng:** `onecrew hook user install` cài một hook PreToolUse vào hồ sơ Claude Code của người dùng. Mọi phiên trên máy, kể cả phiên mở ngoài dự án và subagent, bị plan của dự án đích xét khi ghi vào một dự án đang enforce. Dự án không có plan không bị ảnh hưởng. Gỡ: `hook user uninstall` (trả settings về như cũ, có bản `.bak`). Trong phiên AI, lệnh cài/gỡ trên hồ sơ người dùng bị từ chối, với mọi cách viết đường dẫn của cùng tệp.
- **HOOK30 (#12):** chặn các dạng git làm mất thay đổi chưa commit ngoài owned (`checkout -- f`, `restore`, `stash`, `reset --hard`, `clean -f`, ...), kể cả khi lệnh nằm sau `cd`, trong `$( )`, backtick, `bash -c`, thân heredoc.
- **Thư mục của từng lệnh (FIX25B–F):**
  - `$( )`, backtick, `bash -c` và thân heredoc được xét ở thư mục lúc chúng chạy; một `cd` đứng sau không dời chúng.
  - `$( )` của PowerShell dời cả phiên; của Bash là shell con.
  - `cd` trong một tầng pipeline Bash không dời shell cha.
  - Lệnh có chạy nền (`&`) cho thư mục "không chắc": được xét ở mọi thư mục có thể, nên chỉ chặn nhiều hơn.
- **Đổi tên/di chuyển:** `mv`/`git mv`/`Move-Item`/`Rename-Item` xét cả nguồn lẫn đích; tên mới của `Rename-Item`/`ren` nằm trong thư mục của nguồn.
- **Khác:** `*>` chỉ là toán tử của PowerShell; bản ghi chặn ghi dưới khoá tệp, nên không mất dòng khi nhiều subagent chạy song song.
- **init (dev29):** tệp ignore ghi trong thư mục của chính nó; gợi ý cuối trỏ tới README trên GitHub.
- **Kiểm:** M1 test, M2 đủ bảng HOOK30 665 ca và 43 check #25, M3 E2E thật (5 phiên Claude Code, Sonnet 5.5, có subagent), M4 Codex review 5 vòng; vòng cuối không còn P1/P2. Probe 78 ca trên wheel. Chưa chạy toàn gate.
- **Hoãn sang bản sau:** chặn `pkill`/`killall` và `perl -i`.

## v2.5.0.dev25 (11–12/11/2026) — hai P1 của review Fable 5.2 trên dev24; chủ duyệt thiết kế 11/11 ("A") — LOCAL, chưa tag/push/phát hành

- **P1-1, đã GIẢM, CHƯA ĐÓNG: bộ kiểm chạy hộ không còn là đường vô ý để lấy quyết định của chủ.**
  - Mọi tiến trình OneCrew chạy hộ mã của dự án hay của model mang dấu `ONECREW_VERIFIER` (`ownership.child_env`): bộ kiểm lệnh (`command.verifier_env`), reviewer/advisor/adapter (cùng hàm), và lệnh tiền điều kiện bước 0 (`step0._run`).
  - Lệnh tiền điều kiện chạy cả trong `plan approve` của chủ: trước đây nó chạy bằng môi trường của chủ, nên một script AI viết gọi được lệnh của chủ (cùng gốc, review chưa nêu).
  - `ownership.in_ai_session()` coi dấu đó là phiên AI, trừ khi mọi sổ tiến trình đã mở nằm trong thư mục tạm của nó. Thư mục tạm được chốt một lần lúc import, từ `TMPDIR`/`TEMP`/`TMP`, không đọc lại. Ngoại lệ này (D1) giữ bộ test của OneCrew dùng được làm bộ kiểm.
  - `Ledger.__init__` và ba bộ định tuyến CLI (`cli.route`, `owner_cli`, `support_cli`) ghi state root (realpath) **trước** khi quyết định từ chối. Chưa mở sổ nào thì dấu có hiệu lực (đóng khi không biết).
  - Dấu không tính vào dấu vân tay môi trường (D2), nên receipt của dev24 vẫn dùng lại được.
  - **Còn mở với AI cố ý né:** script tự xóa dấu (`os.environ.pop`), khởi chạy `onecrew` với `TEMP` khác, mở sổ thật qua hardlink trong thư mục tạm, hay sửa thẳng tệp sqlite. Hướng đóng thật: ký quyết định của chủ bằng thứ AI không dùng được (D4, roadmap; chủ quyết).
- **P1.c (review thiết kế):** tiến trình khai `ONECREW_ACTOR` khác `user|owner` (worker OneCrew đặt `onecrew`) không chạy được lệnh của chủ. Quy tắc nằm ở `ownership.owner_refused()`, mà mọi cửa từ chối lệnh của chủ dùng chung: `refuse_in_ai_session`, `refuse_argv`, `hotfix._ai_session`, `support._ai_session`, và quy tắc đổi plan canh. Vì vậy worker không tắt được enforce (`gate.set_enforced`), và không chạy được `support rollback`/`target add`/`cleanup --venv`/`confirm`. `in_ai_session` (dùng để ghi ai là tác giả một quyết định thường) không đổi với actor khai báo; test bị khóa `test_wf_node_learning` giữ hành vi đó.
- **P1-2, đã sửa: AI không đổi được plan mà hook đang canh.**
  - Một quy tắc ở chỗ ghi tệp canh (`active_plan.export` → `switch_refusal`) áp cho mọi đường: `hook export`, `plan amend`, `verdict run|record`, `findings`, `internal_plan`, `answer_effects`.
  - Được ghi khi: dự án chưa có plan canh; làm mới đúng plan đang canh (kể cả plan đã nghiệm thu, và khi tệp hết hạn); chủ đổi (`plan approve`, `hook mode --plan`, cả hai sau `require_owner`; chủ chọn B ngày 12/11: một lệnh chạy từ tiến trình không mang dấu nào cũng **không** tự đổi); hoặc plan đang canh đã hết hiệu lực theo sổ và plan mới đang hiệu lực (chỉ làm canh chặt hơn).
  - Tệp canh không đọc được: chỉ chủ đổi. `hook export` của một plan khác trả exit 2 kèm lệnh của chủ.
  - `hook_cli.refreshed` vẫn ghi thẳng bằng `_write`, nhưng chỉ dựng lại đúng plan đang canh.
- **Đổi hành vi:** khi hai plan cùng hiệu lực trong một dự án, lượt kiểm hay lượt sửa không còn giành quyền canh, dù ai chạy. Plan canh là plan chủ chọn sau cùng: lúc duyệt, hoặc `enforce.ps1` (`hook mode enforce --plan`).
- **Plan đang canh được xác định như hook xác định** (`hook_cli.govern`): bản state-root trước, bản dự án sau. Vì vậy một bản dự án hỏng của chính plan đang canh vẫn được làm mới.
- **Test bị khóa `test_wf_r7_t46a`:** fixture đặt plan đang chạy làm plan canh bằng đường của chủ (`take_over=True`), không còn bằng một lần `export` thường. Đổi một dòng, có bản U1 do chủ ghi (`U1-20261112-DEV25-P2-2`). Ca `e7_counter` vẫn bắt một gói resume xuất lại tệp canh.
- **Test:** `tests/test_dev25_p1_owner_guard.py` (34 ca, đỏ trên `7052cee` ở các ca lỗi, xanh trên dev25). Lớp `LimitsAsKnown` khẳng định hai giới hạn còn mở.
- **Rà `subprocess`:**
  - lệnh mà worker v1 chạy qua OneCrew, và lệnh kiểm v1 (`work_tools.environment`), trước đây bị gột mọi biến `ONECREW_*`/`CLAUDE*`, nên không mang dấu nào. Nay chúng đi qua `ownership.child_env` (review mã dev25, P2-1);
  - CLI của worker (`subscription.environment`) giữ `ONECREW_ACTOR=onecrew`, nên P1.c phủ nó;
  - các đường v1 khác dựng môi trường sạch riêng (`evaluation.clean_environment`, `sandbox_gate`, `cv_gate`, `preview`) thì không mang dấu; ghi trong `LOI-DA-BIET`.
- **Review mã dev25 (P3):** bản canh do bản cũ ghi (không có `anchor`) được so theo tên plan. Đã có bằng chứng: một lượt pass do mã `7052cee` ghi vẫn "passed" với dev25 và chủ nghiệm thu được, không phải chạy lại (D2).
- **Kiểm trên `7bbd18c` (mã như bản phát hành, chỉ khác số phiên bản):** gate 277/286, đúng 9 đỏ kế thừa theo tên và 25 vấn đề như gate dev24; test rộng 200 module: 17 đỏ kế thừa, 8 đỏ do máy quá tải; chạy lại riêng thì 5 xanh, 3 chập chờn y như trên `7052cee` (A/B 3 vòng mỗi bên).

## v2.5.0.dev24 (10/11/2026) — gộp dòng verifier MEP (mep2…mep7) vào 2.5; chủ: "Gộp MEP rồi gửi" — LOCAL, chưa tag/push/phát hành

- **Gộp** `claude/mep-field-fixes-0911` (`4836971`, chứa `claude/hotfix-verifier-inputs`):
  - `verifier.config.inputs` (bộ kiểm lệnh chỉ chép và chụp những gì nó khai);
  - `inputs_unscanned`;
  - dấu vân tay chương trình (`input_scope.tool`, gồm alias Windows);
  - job object trên Windows;
  - `verdict artifact` trả hợp các input;
  - trang theo dõi hiện "Mốc tiếp theo".
- **Mọi quyết định của 2.5 được giữ:** đúng byte git lưu, symlink là tệp thường, git 2.40, giờ sửa cố định, `checkout_policy` và mốc chính sách, `before_verifier` bắt `BaseException`, reviewer chuẩn bị trước khi ghi "đã khởi chạy", thẻ phần cho chủ.
- **Khớp nhau:**
  - receipt `inputs` cũng qua quy tắc chính sách chép;
  - đổi `inputs` hay `inputs_unscanned` là thay đổi nghiệm thu (#9);
  - lỗi trước khi lệnh chạy được đánh dấu "chưa chạy".
- **Vá hai lỗ của mep7:**
  - (a) với bộ kiểm lệnh, dọn và tạo thư mục tạm, kiểm thư mục, scope, hạn chót đều nằm trong `before_verifier`: lỗi ở đó mang dấu "chưa khởi chạy", run được đóng là chưa dispatch và chạy lại được không cần release-run. Marker `dispatched` vẫn ghi trước khi gọi bộ kiểm (như T08a): lỗi không mang dấu đó là kết quả không rõ và bị giữ;
  - (b) `tool_changed` tìm lại tên trần trên PATH và đọc lại đích của alias.
- **P1 review dev24 (Kiro), chủ 10/11: "Sửa ngay":** pass của `inputs` không còn được mang sang khi môi trường của chương trình đổi. Trình thông dịch Python được băm cùng các gói đã cài (dist-info/egg-info kèm `RECORD`, `.pth`, `pyvenv.cfg`); hợp đồng khai được `env_inputs` (1–20 đường tuyệt đối ngoài repo, tối đa 20 000 tệp / 512 MB), đổi nó là thay đổi nghiệm thu. Receipt chưa có dấu vân tay môi trường, hay môi trường không đọc được, không được mang sang. Test đỏ trên `e96e386`: `tests/test_dev24_p1_environment.py`.
- **Review lại `8172655` (Kiro, 2 P1 + 2 P2), chủ 10/11: "Sửa ngay":**
  - P1-a: tên trần như `python` được tìm một lần trên PATH của bộ kiểm và chạy bằng đúng đường tuyệt đối đó (Windows không tìm theo PATH của môi trường truyền cho tiến trình con); receipt băm đúng tệp đã chạy. Không tìm thấy: mốc có `inputs` bị từ chối trước khi lệnh chạy; mốc khác cho receipt `executable_not_found` như trước, không tìm theo PATH của OneCrew;
  - P1-b: `env_inputs` thiếu hay không đọc được thì lượt kiểm bị từ chối trước khi lệnh chạy, và pass không được mang sang lúc `plan show`/nghiệm thu;
  - P2: `env_inputs` nằm trong repo (sau khi giải `..`, hoa/thường, junction) hay chứa repo bị từ chối ở `plan propose`/`amend` và lúc chạy; hai tên cùng một chỗ bị từ chối;
  - P2: giới hạn 20 000 tệp / 512 MB đếm ngay lúc duyệt, áp cả cho môi trường Python; một `RECORD`/`.pth`/`pyvenv.cfg` tối đa 16 MB;
  - P3 (OneCrew bị tắt cứng giữa lúc đánh dấu và lúc chạy lệnh) ghi vào `LOI-DA-BIET.vi.md`.
  - Test đỏ trên `8172655`: `tests/test_dev24_p1b_review.py`.
- **Review vòng 3 trên `84ef359` (Kiro, 3 P1 + 8 P2 + 1 P3), chủ 11/11: "Sửa cả lỗi cũ":**
  - **mọi receipt của bộ kiểm lệnh** (có hay không có `inputs`) ghi chương trình đã chạy (`program`: đường khởi động, tệp thật sự chạy, sha256, gói Python) và `env_inputs` khi có khai; `plan show`, nghiệm thu và việc dùng lại bằng chứng (`proof_mismatch`) đều kiểm lại chúng bằng một quy tắc (`command.program_reasons`). Bộ kiểm bằng mô hình không thuộc quy tắc này;
  - cách chép lên `exact-blob-bytes/3`: pass làm trước bản này trên plan chưa nghiệm thu phải chạy lại một lần (mốc chính sách); plan đã nghiệm thu giữ nguyên;
  - liên kết: gói Python tìm từ đường khởi động (venv POSIX có `bin/python` là symlink); lúc kiểm lại, đường khởi động được giải lại, nên symlink tệp hay thư mục nay trỏ chỗ khác là "đổi";
  - chương trình không có thật (tên trần hay đường tuyệt đối) bị từ chối trước khi lệnh chạy, với mọi mốc;
  - PATH của bộ kiểm bỏ các thư mục trong repository chứa project (theo thành phần đường, không theo `cwd` của mốc, không theo tiền tố chữ);
  - tiến trình khởi động từ tệp tìm được (`executable=`) nhưng vẫn thấy `argv[0]` như hợp đồng viết; tên trần không bao giờ tìm trong thư mục hiện tại của OneCrew;
  - giới hạn đếm cả thư mục; việc dò site-packages cũng bị giới hạn; thêm/bớt thư mục con trong `env_inputs` là "đổi";
  - `env_inputs` dùng được không cần `inputs`; hai tên cùng một chỗ bị từ chối ở `propose`/`amend`; trong repo hay ngoài repo được xét theo repository chứa project, giống nhau ở `propose` và lúc chạy;
  - P2 liên kết lồng bên trong `env_inputs` và P3 tranh chấp giữa lúc băm và lúc chạy ghi vào `LOI-DA-BIET.vi.md`.
  - Test đỏ trên `84ef359`: `tests/test_dev24_p1c_review.py`.
- **Review toàn bộ trên `945afdc` (Kiro, 3 P1 + 3 P2 + 1 P3), chủ 11/11: "Sửa cả lỗi cũ":**
  - P1 (workflow): đã thử áp quy tắc chương trình cho kết quả kiểm node đã ghi, rồi **gỡ ra ở vòng 6** (chủ 11/11, phương án A): xem dòng vòng 6 dưới đây. Môi trường tra cứu chỉ dựng khi chương trình là tên trần (giữ);
  - P1: đường có `.`/`..` (dòng lệnh và nội dung input) được chuẩn hóa trước các bước chặn cây làm việc thật, kể cả đường chưa có;
  - P1: `inputs_unscanned` so tên đã chuẩn hóa (`./`, `..`, hoa/thường trên Windows); lúc chạy, các đường viết nguyên văn trên dòng lệnh luôn được quét (tệp mà công cụ kiểm chạy gián tiếp thì không: xem vòng 7);
  - P2: chương trình tương đối có thư mục mà bản chép không có bị từ chối trước khi lệnh chạy;
  - P2: trang theo dõi trình nghiệm thu plan có các mốc khai `inputs` khác nhau, trên cây hợp các input như `verdict artifact`;
  - P2: dấu vân tay tệp được nhớ theo (đường, kích thước, giờ sửa ns, mã tệp): một lượt cập nhật trang theo dõi đo được khoảng 0,2 giây thay vì 2,9 giây;
  - P3: các dòng mốc trên trang theo dõi dùng đúng view sống mà thẻ nghiệm thu đã tính.
  - Test đỏ trên `945afdc`: `tests/test_dev24_p1d_review.py`.
- **Review vòng 5 trên `1d29b43` (Kiro):** `inputs_unscanned` bằng, nằm dưới **hay nằm trên** một đường viết nguyên văn trên dòng lệnh (`pytest tool`, `pytest .`) bị hợp đồng từ chối và bị bỏ miễn lúc chạy. Các P2/P3 còn lại ghi vào `LOI-DA-BIET.vi.md` theo quy tắc dừng. Test đỏ trên `1d29b43`: `tests/test_dev24_p1e_review.py`.
- **Vòng 6, chủ 11/11 chọn phương án A ("ok, làm theo lời khuyên"):** gỡ quy tắc chương trình khỏi kết quả kiểm node **đã ghi** của plan workflow. `engine.py`, `common_handoff.py`, `incidents.py`, `common_verification.py` trở lại đúng từng byte như `945afdc`, nên `engine.state`, handoff và `next_action` chạy như 2.5.0.dev23 với các lần kiểm đã ghi. Giữ nguyên: quy tắc chương trình trên plan thường (`plan show`, nghiệm thu), xét lại proof khi **dùng lại** (`proof_mismatch`), mốc chính sách `exact-blob-bytes/3`, các sửa còn lại của vòng 4–5. Ghi lỗi đã biết vào `LOI-DA-BIET.vi.md`; sẽ sửa bằng một việc riêng, thiết kế trước. Test P1-1 trong `tests/test_dev24_p1d_review.py` nay khẳng định hành vi dev23.
- **Vòng 7 (Kiro trên `2b85352`), chủ 11/11 chọn A, chỉ sửa tài liệu:** `inputs_unscanned` không bảo vệ tệp mà công cụ kiểm chạy hay đọc gián tiếp (selector `file::test`, `@argfile`, cấu hình tự tìm, `addopts`, mẫu `*`, `pytest` không kèm đường): ghi thành **P1 đã biết** với quy tắc cho chủ (chỉ miễn tệp dữ liệu). Hướng dẫn chỉ hứa quét các đường viết nguyên văn trên dòng lệnh. Ghi thêm hai lỗi đã biết: thẻ sửa hợp đồng ghi "chỉ đổi lời hay thêm kiểm" khi thêm một mốc ở cuối hay một tiêu chí reviewer (P2); và lỗi có từ dev22: sau khi nâng OneCrew, bước đã đạt của luồng nhiều bước bị "cần kiểm lại" mà chế độ tự chạy không kiểm lại (P2). `NANG-RUNTIME.vi.md` mục C0 ghi lỗi sau cho việc nâng cấp.
- **Hướng dẫn** `docs/mep-hotfix/HUONG-DAN-inputs.vi.md` có mục «Trên 2.5»: mọi mốc lệnh ghi chương trình, cách tìm và chạy chương trình, gói Python, `env_inputs`, giới hạn, hệ quả khi nâng, phần còn chưa phủ. `NANG-RUNTIME.vi.md` mục C0 ghi hệ quả khi nâng.

## v2.5.0.dev23 (10/11/2026) — review dev21+dev22 `b015155` (Kiro, có P1) — LOCAL, chưa tag/push/phát hành

Test đỏ trên `b015155`: `tests/test_dev23_review_fixes.py`.
- **P1:** nghiệm thu nội bộ một node (`node.accepted`) trước mốc chính sách, ở plan chưa nghiệm thu, không còn tính. Node đó "cần kiểm lại", ở trạng thái `produced`, nên `engine verify` kiểm lại được.
- **P1:** handoff có trước mốc không còn là bằng chứng. `root_ready` từ chối nó, và handoff chạy lại thay vì trả kết quả cũ.
- **P2:**
  - mốc được ghi cả ở `plan propose` và các đường hồi phục (`publish_retained`, `adopt_managed`, `release_paused`, đầu `run_batch`);
  - `plan show` qua CLI không còn ghi sổ;
  - bản chép của work mode dừng hẳn khi `git update-index --refresh` hay `git status` lỗi hoặc báo bẩn;
  - reconcile verdict top-level không ghi receipt của chính sách chép khác.
- **Lỗi đã biết** (chủ quyết không sửa trong 2.5, ghi ở `docs/obs2/su-dung/LOI-DA-BIET.vi.md`):
  - receipt legacy không có sự kiện cấp phát thì được tính theo seq lúc ghi nhận; chỉ xảy ra khi hai runtime cùng ghi một sổ;
  - observation của investigation không khóa chính sách chép (không cấp quyền).

## v2.5.0.dev22 (10/11/2026) — trả lời review dev20 theo quyết định của chủ ("Đồng ý cả 3", 10/11) — LOCAL, chưa tag/push/phát hành

Test đỏ trên `9d23ed4`: `tests/test_dev22_review_fixes.py`.
- **A-lite, mốc chính sách:**
  - lần ghi đầu tiên của runtime vào một plan ghi sự kiện `checkout.policy_epoch` cho chính sách chép hiện hành (lớp A; mỗi giá trị mới một mốc; lệnh chỉ đọc không ghi);
  - với plan chưa nghiệm thu, bằng chứng có trước mốc không tính: verdict top-level theo seq của `verdict.receipt_issued`, kết quả node theo seq của `node.verification`;
  - các chỗ chặn: `plan.accept`, `engine.accept_node`, handoff, `root_ready`, `eligible` (qua `engine.state`);
  - `plan show` và trang theo dõi ghi "cần kiểm lại"; plan đã nghiệm thu giữ nguyên;
  - runbook nâng cấp (`NANG-RUNTIME.vi.md` C0) ghi: còn plan mở thì phải chạy lại verdict.
- **(B) Chế độ work:** `work_tools.checkout_candidate` dùng lõi exact-bytes (`command.exact_bytes`): không attributes, không filter, không cấu hình máy, symlink là tệp thường, giờ sửa cố định, từ chối git dưới 2.40. Cấu hình riêng và `info/attributes` của repo kiểm giữ cho `git status` sạch.

## v2.5.0.dev21 (10/11/2026) — review lại dev20 `c0d62b3` (Kiro, FAIL): phần không cần chủ quyết — LOCAL, chưa tag/push/phát hành

Test đỏ trên `c0d62b3`: `tests/test_dev21_review_fixes.py`.
- **Issue #4:** mọi tệp và thư mục trong bản chép mang một giờ sửa cố định (01/01/2000 00:00 UTC). Chính sách chép lên `exact-blob-bytes/2`, nên receipt của chính sách trước thành stale. Hướng dẫn ghi rõ.
- **Issue #2:** reviewer Codex và Kiro tìm CLI trước khi ghi "đã khởi chạy", như Claude; thiếu CLI là chưa chạy, không tính lượt, ở cả đường có ngân sách root lẫn đường cũ.
- **Test qua caller thật:** quy tắc chính sách được kiểm qua bộ kiểm candidate (`prior_pass` rồi `_reused_row`).

## v2.5.0.dev20 (10/11/2026) — review lại dev19 `45ccc76` (Kiro, FAIL) — LOCAL, chưa tag/push/phát hành

Test đỏ trên `45ccc76`: `tests/test_dev20_review_fixes.py`.
- **Issue #4, chặn ở một chỗ chung** (phiên điều phối: "đừng vá từng đường nữa"):
  - mọi receipt bộ kiểm ghi ra đều mang `checkout_policy`: lệnh, reviewer, dữ liệu/tài liệu/vận hành, receipt của node;
  - một quy tắc duy nhất, `command.policy_current`, được áp ở mọi chỗ dùng lại hay publish: `proof_mismatch` (candidate `_reuse`, `_reused_row`, `verdict._reuse_candidate_pass`), `_reuse` trên receipt node, `publish_issued`, `receipt_assessment`;
  - reviewer không còn được miễn: định danh yêu cầu và ràng buộc bằng chứng của mọi loại verifier mang `checkout_policy`.
- **Issue #2:**
  - Claude CLI và credential được quyết một lần (`reviewer.prepare`), lời gọi chạy đúng cái đã tìm;
  - reviewer cũ (không có ngân sách root) chuẩn bị trong `before_verifier`, nên thiếu CLI là chưa chạy, run không bị giữ.

## v2.5.0.dev19 (10/11/2026) — review lại dev18 `ad6b59e` (Kiro, FAIL) — LOCAL, chưa tag/push/phát hành

3 test đỏ trên `ad6b59e` (`tests/test_dev19_review_fixes.py`).
- **Issue #4:**
  - ràng buộc bằng chứng và định danh yêu cầu của bộ kiểm candidate (`CandidateChecker`), cùng định danh yêu cầu của milestone (`review_dispatch`), nay mang `checkout_policy`: receipt candidate theo cách chép cũ không được dùng lại;
  - `materialized_tree` khởi tạo repo theo đúng định dạng đối tượng của dự án (SHA-256 cũng chạy được).
- **Issue #2:** reviewer có ngân sách tìm Claude CLI trước khi ghi "đã khởi chạy"; máy không có CLI thì chốt "không bắt đầu", không tính lượt.

## v2.5.0.dev18 (10/11/2026) — review lại dev17 `b77966e` (Kiro, FAIL) — LOCAL, chưa tag/push/phát hành

5 test đỏ trên `b77966e` (`tests/test_dev18_review_fixes.py`).
- **Issue #9:** thẻ duyệt so bản sửa với bản **đã duyệt** gần nhất, không phải bản ngay trước. Sự kiện `plan.amended` ghi `compared_with`.
- **Issue #4:**
  - receipt tạo theo cách chép cũ thành stale ("checker configuration changed"): ràng buộc bằng chứng của verifier lệnh và dữ liệu/tài liệu nay mang `checkout_policy`;
  - bước dựng lại candidate (`materialized_tree`) chạy git dưới cùng cách cô lập với bản chép: không attributes, không filter, không cấu hình máy, symlink là tệp thường.
- **Issue #2:**
  - reviewer `auth api` thiếu key dưới ngân sách root không bị tính lượt gọi (chốt "không bắt đầu" trước khi ghi "đã khởi chạy");
  - Ctrl+C sau khi ghi "đã khởi chạy" mà trước lời gọi model được chốt, không để "chưa rõ kết quả". Lượt gọi vẫn bị tính theo quy tắc của Control: một lượt đã khởi chạy không bao giờ được hoàn.

## v2.5.0.dev17 (09/11/2026) — review lại dev16 `5d7c289` (Kiro, FAIL); chủ: "Đồng ý" kiểm trên đúng nội dung git — LOCAL, chưa tag/push/phát hành

Test đỏ trên `5d7c289`/`293db4a`: `tests/test_dev17_review_fixes.py`.
- **Issue #9:** milestone mới chỉ là "thêm bước kiểm" khi nằm sau mọi milestone cũ; chèn trước một milestone đã duyệt là thay đổi nghiệm thu.
- **Issue #2:** reviewer có ngân sách: mọi bước trước khi gọi model mang `verifier_started=False`. Hạn chót được kiểm trước khi ghi "đã khởi chạy", nên khi hết hạn thì lượt gọi được chốt không bắt đầu, không tính lượt.
- **Issue #4, chủ duyệt 09/11** ("bước kiểm chạy trên đúng nội dung đã khóa trong git, giống hệt trên mọi máy"):
  - bản chép giữ đúng byte của blob, không áp attributes nào, kể cả `.gitattributes` trong cây (`--attr-source` là cây rỗng);
  - symlink là tệp thường chứa đích, trên mọi hệ điều hành;
  - git cũ hơn 2.40 bị từ chối với lời báo rõ.
- **Hướng dẫn** (`BAT-DAU-SU-DUNG`) ghi hai hệ quả: tệp cần CRLF lúc chạy sẽ thấy LF; repo cần symlink thật phải bỏ symlink khỏi artifact.

## v2.5.0.dev16 (09/11/2026) — review lại dev15 `cecd9c5` (Kiro, FAIL) — LOCAL, chưa tag/push/phát hành

4 test đỏ trên `cecd9c5` (`tests/test_dev16_review_fixes.py`).
- **Issue #9:** đổi thứ tự milestone là thay đổi nghiệm thu (milestone chạy theo thứ tự danh sách).
- **Issue #2:** ngân sách chung của root từ chối reviewer trước khi gọi model nay ghi `verifier_started=False`. Ctrl+C trước khi gọi bộ kiểm cũng được đánh dấu, và vẫn là một lần ngắt.
- **Issue #4:** bản chép không đọc cấu hình git toàn cục hay hệ thống, nên `filter.<tên>.smudge` (như Git LFS) không đổi byte. Trên Windows, `core.longpaths=true` và `core.symlinks=false` được đặt cố định.

## v2.5.0.dev15 (09/11/2026) — review lại dev14 `3662b47` (Kiro, FAIL) — LOCAL, chưa tag/push/phát hành

Mỗi mục có test đỏ trên `3662b47` (`tests/test_dev15_review_fixes.py`).
- **Issue #9, tiêu chí reviewer:** chỉ đổi khoảng trắng mới là "routine". Đổi bất kỳ ký tự nào khác (dấu câu, chữ hoa thường, chữ trong ngoặc như `"safe-mode"` thành `"safe mode"`), đổi thứ tự tiêu chí, hay một mã tiêu chí lặp lại đều là thay đổi nghiệm thu, cần chủ duyệt. Tiêu chí được thêm vẫn là "routine".
- **Issue #2, các chỗ còn sót:** đọc `ONECREW_SNAPSHOT_MINUTES` sai; verifier dữ liệu/tài liệu trước khi gọi adapter (hạn chót, ràng buộc bằng chứng, chuẩn bị); reviewer trước khi gọi model (kiểm thư mục, môi trường, ràng buộc bằng chứng, thư mục tạm). Tất cả nay mang dấu `verifier_started=False`.
- **Issue #4, nguồn attributes ngoài cây:** bản chép chạy với một thư mục git rỗng của riêng nó (đối tượng vẫn của repo), `core.attributesFile` trỏ vào tệp rỗng, tắt attributes hệ thống. `.git/info/attributes`, `core.attributesFile` của repo hay của người dùng không còn đổi byte. `.gitattributes` trong cây vẫn áp.
- **Lời thường:** `docs/` (thư mục có `/` cuối), cờ ngắn `-v`, tên file có đuôi bất kỳ (`report.pdf`) nay là cảnh báo, không chặn.
- **Cảnh báo hiện lại** khi `--reuse-existing` và khi duyệt lặp.

## v2.5.0.dev14 (09/11/2026) — review lại dev13 `698e118` (Kiro, FAIL); chủ: "Đồng ý" lọc hai mức — LOCAL, chưa tag/push/phát hành

Mỗi mục có test đỏ trên `698e118` (`tests/test_dev13_review_fixes.py`).
- **Lọc lời thường hai mức.**
  - **Chặn** (`owner_view_technical`) chỉ chữ chắc chắn kỹ thuật:
    - đường dẫn Windows hoặc UNC, đường dẫn bắt đầu bằng `/ ./ ../ ~/`;
    - URL có scheme, tên file có đuôi đã biết;
    - `--cờ`, đoạn trong backtick, mã băm, tên lỗi hệ thống;
    - mã OneCrew trong ngữ cảnh rõ (`mốc M1`, `rev 2`, `v2.5`, `dev12`, `Sol6`).
  - **Cảnh báo** (`owner_view_maybe_technical`) cho chữ có thể kỹ thuật: `api/v2`, `src/app`, `Dockerfile`, `REQ-123`, `www.example.com`, `TEN_HANG`, mã trần như `U1`, `F7`. `plan lint` vẫn exit 0; `propose`/`amend`/`approve` trả kèm `warnings`; `owner approve --human` in "Cảnh báo (không chặn)".
  - **Câu y tế qua sạch:** mã ICD (`F32.1`, `I10`, `J18.9`, `T39`), liều (`5 mg/kg/ngày`, `1 mg/kg/24 giờ`), `vitamin D3/B12`, `phòng B12`, `SpO2 95%`, `120/80 mmHg`.
- **Thư viện `propose`/`amend`/`--reuse-existing`** từ chối mọi quy tắc trên chữ của hợp đồng mà approve áp, gồm cả "fail if".
- **`plan rules init` ghi owner-rules dưới khóa ghi của ledger,** nên file không thể xuất hiện giữa lần kiểm cuối của approve và lúc ghi duyệt.
- **Issue #9 (từ MEP; chủ: "Đưa vào"):** bộ phân loại của `plan amend` chuyển sang danh sách cho phép.
  - Mọi thay đổi của milestone, của verifier và cấu hình verifier, của phạm vi (`owned` hẹp lại hay nới rộng, khóa khác của `scope`) là thay đổi nghiệm thu, cần chủ duyệt.
  - Chỉ còn "routine": tiêu chí review được thêm hay chỉ đổi chữ, milestone được thêm, tiêu đề milestone.
  - Trước đây, verifier dữ liệu hay tài liệu bỏ đếm dòng hoặc mẫu, một khóa miễn kiểm mới, `auth` khác của reviewer, hay `owned` nới ra cả repo đều hiện là "chỉ đổi chữ".
- **Issue #2, phần áp cho 2.5:** mọi lỗi xảy ra trước khi gọi bộ kiểm (checkout git hỏng, `OSError`, `LedgerError` của môi trường, thiếu thư mục làm việc, không tạo được thư mục tạm, hạn chót) đều mang dấu `verifier_started=False`, ở verifier lệnh và verifier dữ liệu/tài liệu. Run vì thế không bị giữ "unknown outcome" và không cần `release-run`.
- **Issue #4:** bản chép mà bộ kiểm lệnh chạy trên đó không còn đổi kiểu xuống dòng theo `core.autocrlf`/`core.eol` của máy; byte khớp nội dung git lưu, `.gitattributes` vẫn được áp. Hướng dẫn ghi rõ giờ sửa tệp không được giữ.

## v2.5.0.dev13 (09/11/2026) — review lại dev12 `b0d3bdb` (Kiro, FAIL); chủ: "Sửa tiếp hết" — LOCAL, chưa tag/push/phát hành

Mỗi mục có test đỏ trên `b0d3bdb` (`tests/test_dev12b_review_fixes.py`).
- **Tiêu chí reviewer phải có "fail if" ở mọi đường** (trước là F3, ngoài phạm vi; nay sửa): lint, lệnh `plan propose`/`plan amend` và `approve` (thư viện, `plan approve`, `owner approve`) cùng từ chối `criterion_no_fail_clause`.
- **Plan đã duyệt theo quy tắc hiện hành:** duyệt lặp và `plan propose --reuse-existing` kiểm phần cho chủ (và "fail if") theo quy tắc hôm nay. Lời từ chối chỉ cách gỡ: `plan amend` thêm bốn câu rồi duyệt bản mới. Lần duyệt cũ vẫn được ghi giữ.
- **Thư viện `propose`/`amend`** từ chối phần cho chủ thiếu (khi có owner-rules) hoặc có chữ kỹ thuật, trước khi ghi gì.
- **Race khi owner-rules ra đời giữa lúc duyệt:** giao dịch ghi cuối của `approve` kiểm lại phần cho chủ và "fail if".
- **Nhận chữ kỹ thuật thiết kế lại:**
  - giữ lời thường: `A/B/C`, `Q1/Q2`, `vitamin B12`, `phòng B12`, `A4`, `online/offline`;
  - vẫn bắt mã nội bộ OneCrew theo tiền tố đã biết (`M1`, `R3`, `U1`, `F7`, `P2`, `dev12`, ...), trừ khi đứng sau từ chỉ chỗ hay nhóm (`phòng`, `tầng`, `nhóm`, ...);
  - bắt thêm `src/app`, URL viết hoa, hash viết hoa thường lẫn lộn.
- **Test bị kit-guard khóa:** 6 file chỉ thêm "fail if" vào câu hỏi tiêu chí trong dữ liệu test. U1 do chủ chạy một script.

## v2.5.0.dev12 (09/11/2026) — sửa các lỗi thật của review độc lập trên dev11 `1fba2a4` — LOCAL, chưa tag/push/phát hành

Review: Kiro CLI (gpt-5.6-sol), chỉ đọc, kết luận FAIL. Chủ duyệt sửa ngày 09/11. Mỗi lỗi có test đỏ trên `1fba2a4` trước khi sửa (`tests/test_dev12_review_fixes.py`).
- **`--revision 0` vượt cổng phần cho chủ:** `approve()` coi 0 là số bản, nên từ chối vì đó không phải bản mới nhất.
- **Cổng phần cho chủ ở mọi đường duyệt (chủ quyết 09/11: "Mở khóa test, bật hết"):** phần cho chủ nay là một lý do của step 0. Vì vậy `approve()` từ chối ở mọi đường gọi: thư viện, `plan approve`, `owner approve`. Lời từ chối gộp chung với các lý do step 0 khác, và kiểm trên đúng bản sẽ ghi, nên hết race với bản amend chen giữa. Hợp đồng chương trình mẫu (`wfkit/program_contract.py`) có phần cho chủ. Sửa test bị khóa: `tests/test_v2_advisor.py`, cần U1 của chủ (script chủ chạy); `tests/test_wf_program_transition.py` không phải sửa.
- **`plan propose --reuse-existing`:** không dùng lại plan đang chờ duyệt mà lint từ chối. Plan đã được duyệt ở đúng bản đó vẫn vào lại như cũ.
- **Nhận chữ kỹ thuật:** dấu `/` giữa lời thường (`10 km/h`, `mg/kg`, `có/không`) không còn bị bắt. Thêm đường dẫn tuyệt đối, home và Windows tương đối, URL, đuôi file, tên errno, hằng và hash viết hoa. Giới hạn: đường dẫn hai đoạn toàn chữ (`src/app`) chưa bắt được.
- **Ô tìm kiếm trên trang theo dõi** tìm cả trong phần cho chủ, tức tiêu đề và mô tả của thẻ.
- **Ngoài phạm vi:** `criterion_no_fail_clause` vẫn chỉ là ghi chú của lint (có từ trước dev11).

## v2.5.0.dev11 (08/11/2026) — gộp dòng Sol6.4 vào dòng UI dev10; khép 4 lỗi dùng thật — LOCAL, chưa tag/push/phát hành

- **Gộp:** `claude/sol6-close-s5` (`9df359a`, beta giám sát Sol6.4, đã chứa `claude/review-cycle2` `9933bbf`) vào `main` (`f1205bc`). Xung đột duy nhất: `docs/proposal-coverage.md`. Code sau gộp trùng `9df359a`.
- **Không gộp:** `claude/mrr-r3` (nền 2.4, va chạm ngữ nghĩa với cách ly đọc của Sol6: hai bên cùng đặt `GIT_OBJECT_DIRECTORY`); `claude/hotfix-verifier-inputs` (chờ phiên MEP).
- **Đã khép:**
  - `owner enforce --human` báo "chưa xác nhận" + exit 1 dù đã bật chặn: đã sửa trong dòng Sol, test đỏ trên `main`, xanh sau gộp;
  - `test_a_r13` giữ node khi hai cửa chạy đua: nguyên nhân là ghi lại manifest snapshot định danh theo nội dung trong lúc luồng kia đang đọc (Windows từ chối thay file đang mở); `Snapshots.save` không ghi lại manifest đã đúng byte;
  - stdout/stderr của verifier lệnh mở được qua `track evidence` và trang theo dõi; plan không `--workflow` nói rõ không có sổ finding;
  - lệnh `plan propose` từ chối trước khi ghi các lý do hình thức mà `plan lint` báo và `owner approve` sẽ từ chối.
- **Thay đổi hợp đồng — phần viết cho người theo dõi (chủ giao 08/11):** `presentation.request` (việc này làm gì), `user_sees` (xong bạn thấy gì), `acceptance_steps` (làm sao biết đạt), `not_doing` (không làm gì), lời thường, không tên file, đường dẫn, cờ lệnh, mã lỗi hay mã nội bộ. Bắt buộc khi state root có file owner-rules (`onecrew init` tạo); `plan lint`, lệnh `plan propose`/`plan amend` và `plan approve`/`owner approve` cùng từ chối. Hợp đồng cũ vẫn đọc được. Trang theo dõi (danh sách và bảng cột) dùng phần này làm tiêu đề, mô tả và câu "đang chờ bạn"; mục tiêu kỹ thuật, tên plan, mã task vào "chi tiết kỹ thuật"; hợp đồng cũ hiện như trước với nhãn "chưa có mô tả cho chủ".
- **Chưa kiểm:** provider thật, hook phiên thật, repo cỡ MEP. Xem bàn giao trong gói dev11 (ngoài repo, chưa phát hành).

## v2.5.0.dev10 (05/11/2026) — beta UI OBS-2 (prerelease)

**Bản prerelease beta của giao diện theo dõi OBS-2, không phải bản ổn định 2.5 và không phải toàn bộ lộ trình 2.5** (MR-R, 2.5-A/B, RD-A, CP-1 không có). Tag `v2.5.0.dev10` → snapshot `c4951f6`; wheel SHA256 `57445419e7c616f8e7c9f00039c7ac1b8ccc384c4cf464a27e3bc04b9d6879a1`. Codex đã review dev10, không phát hiện blocker mới trong phạm vi bản vá. Chưa nghiệm thu.

- **UI chỉ đọc:**
  - bảng thẻ công việc theo giai đoạn;
  - chi tiết thẻ: phương án và thay đổi, đầu ra hiện hành, kết quả kiểm, vòng kiểm/sửa;
  - timeline và bằng chứng;
  - "Quyết định cần bạn" có mẫu lệnh PowerShell, chỉ hiện khi hook của project khớp đúng runtime và sổ của trang.
- **Đã khép:** P3 focus sau sao chép (dev9); P2 sao chép dự phòng từ kết quả trả muộn của lần sao chép cũ (dev10).
- **Vấn đề đã biết:** clipboard còn chờ mà trang vẽ lại thì có thể tạm báo "Không sao chép được"; khi có kết quả thì cập nhật đúng.
- **Chưa kiểm:** clipboard native, pilot và sổ lớn, provider thật.
- **Tài liệu:**
  - ghi chú phát hành và hướng dẫn sử dụng (repo mới; repo đang dùng OneCrew: chỉ mở UI hoặc nâng runtime) ở `docs/obs2/su-dung/`, cùng script kiểm gói, ghi hiện trạng và sao chép sổ an toàn;
  - hồ sơ bàn giao ở `docs/obs2/HANDOVER.vi.md`.

## v2.4.0.dev13 (04/11/2026) — OBS-1: P2 của review Codex trên dev12 `4cdb384` (chi tiết task "đang tải" mãi khi API trả lời chậm hơn 20 s) — LOCAL, chưa tag/push

- **Nguyên nhân:** `loadDetail` của trang thay lượt đọc chi tiết đang chờ quá 20 s bằng lượt mới ở mỗi poll; trả lời của lượt cũ bị bỏ. Trả lời ~25 s → lặp mãi, "đang tải chi tiết…" không bao giờ kết thúc (Codex trên wheel dev12: sau 82,47 s, 4 request đã bắt đầu, 3 trả lời đã xong, UI vẫn tải).
- **Sửa (trang, `onecrew/v2/tracking_web.py`):** mỗi task đang chọn chỉ có một lượt đọc; poll (hay bấm lại đúng task đó) chờ lượt đang chạy, không thay nó; chờ tối đa 45 s (dòng "đang tải" đếm số giây đã chờ); quá 45 s → trang hủy lượt đó và báo "quá 45 s không có trả lời"; sau 3 lần quá hạn mà chưa có trả lời nào được hiện → ngừng tự thử, hiện nút "Thử lại"; lỗi trả về ngay (mạng, HTTP) không đếm và không xóa chuỗi đó, vẫn thử lại sau mỗi lần làm mới danh sách như R4; chỉ một trả lời được hiện mới kết thúc chuỗi; bấm vào một task (kể cả task đang xem), bấm nút, hoặc nối lại kết nối mở chuỗi mới; trong lúc thử lại, dòng trạng thái và đầu trang ghi "đang thử lại" kèm số giây; sau "Thử lại" bằng bàn phím, focus ở lại dòng trạng thái rồi về tiêu đề task; đổi task hay đóng task hủy lượt đọc đang chạy (mở lại là lượt mới, trả lời muộn của lượt cũ không bao giờ chạm trang). Tìm thêm khi sửa, cùng loại lỗi: overview treo thì trang đứng yên dưới huy hiệu "kết nối OK" → đọc overview nay chờ tối đa 5 phút (overview chỉ chậm vẫn chạy như dev12; không bao giờ trả lời thì huy hiệu báo MẤT KẾT NỐI).
- **Kiểm:** harness có đồng hồ giả (`/?__fake=1`: bộ hẹn giờ, `Date`, `fetch` của trang; dữ liệu thật của server) và chế độ thời gian thực (`run(..., realtime=True)`, proxy `/__log`, `/__hold`, `/__fault` có `count`); kịch bản mới fk_fast, fk_slow25, fk_cycles, fk_switch, fk_timeout (1280, 390), fk_timeout1, fk_disc, fk_ovhang, fk_ovslow, fk_mixed, fk_reselect, fk_reconnect, rt_slow — trong test trình duyệt và V14 của gói (bằng chứng `evidence/ux-fk_*/rt_*.json`).

## v2.4.0.dev12 (03–04/11/2026) — OBS-1 beta: bốn P2 + một P3 của review phát hành độc lập Codex trên dev11 `7c8bfca` (nguồn gốc bằng chứng, phạm vi project, lọc bí mật, chi tiết theo lựa chọn, lối mở/dừng ghim cứng)

**`2.4.0.dev12` = `2.4.0.dev11` + các bản sửa R1–R5 của review phát hành Codex 03/11 ~20:57 (`D:\OneCrewRuns\codex-obs1-release-review\review.json`); giữ hướng Gantt/waterfall; không thêm tính năng UI ngoài sửa lỗi; chưa nghiệm thu, chưa Codex review lại.** Tiêu chí giao trước khi sửa: `docs/obs1/UX-OBS-1.vi.md` §5; nguyên nhân/cách khép: `docs/obs1/GIAI-PHAP-OBS-1.vi.md` §10. Mỗi finding có test đỏ trên code dev11 trước khi sửa (log trong `D:\OneCrewRuns\obs1\logs\r15\`).

- **R1 — nguồn gốc bằng chứng theo từng lần dùng:** `evidence_index` một mục cho mỗi (seq sự kiện, khóa) với loại, thời điểm, phần việc, thế hệ, lượt (+ `attempt_basis`), vai trò (`role`) và `output`; dựng từ toàn bộ lịch sử root + task con, không từ cửa sổ hiển thị; `attempt.*` lấy (phần việc, thế hệ) từ `node.started` của lượt; mới `timeline_limit`, `timeline_complete`, `evidence_basis`, `timeline[].evidence_count`, `gantt.rows[].inherits[].source_occurrence`; cửa bằng chứng kiểm thành viên trên toàn lịch sử (không gọi `detail` nữa: ~20 ms thay vì 3–4 s); `evidence_index[].generation_basis`; `gantt.rows[].inherits` cho MỌI dòng từ `node.resumed` (`resumed_seq`; không còn `retained_candidate`); chỉ khóa có trong kho là bằng chứng: blob hoặc ảnh chụp manifest (`evidence_index[].stored` = `blob`|`manifest`|null, `.blob` = có trong kho; `evidence_keys` chỉ khóa có trong kho; mã định danh 64-hex khác không còn là mục; `estimate.*` không còn là lần dùng; dòng timeline chỉ liệt kê lần dùng của chính sự kiện); mở ảnh chụp trả JSON danh sách tệp (`kind: manifest`, `files`, `verified`); `/api/evidence` và `track evidence` của khóa được nêu mà không có trong kho → 404 "Không có trong kho bằng chứng…" (trước: 503, tăng bộ đếm lỗi); chữ `track show` khi timeline bị cắt chỉ tới `--json` và trang. Trang: nhật ký/ngăn bước/dấu mốc/mục Bằng chứng dùng lần dùng của đúng sự kiện; kế thừa và đầu ra mới cùng hiện; nhật ký nói phần chưa tải. Test `tests/test_obs1_r1_provenance.py`, kịch bản `prov`.
- **R2 — phạm vi project cho toàn mô hình:** mục registry hook so theo định danh sổ (`tracking.project_identity`), dưới phạm vi chỉ còn mục của chính project; chế độ mọi project giữ nguyên. Test `tests/test_obs1_r23_scope_secrets.py` (R2).
- **R3 — một chốt lọc đầu ra:** `tracking.outward` áp `diagnostics.redact_line` cho mọi chuỗi của overview/detail/evidence, hai bản chữ (`track list/show`), mọi thân JSON của server (cả `/api/health` và lỗi) và JSON lỗi của CLI; JSON định danh của `track status/open/stop/serve` (marker, url, pid, instance, sổ) giữ nguyên vì script ghim dùng đúng các giá trị đó; trường thô qua `clean` (không cắt id/ref: `clean(value, limit=None)`); sổ không đổi; chuỗi thường giữ nguyên từng byte. Test R3 (+ tăng cường lúc gộp).
- **R4 — chi tiết theo lựa chọn:** dữ liệu chi tiết gắn lựa chọn (`detailFor`); trạng thái `loading/error/stale` (`window.__track.state()` thêm `detailFor`, `detailState`, `detailError`, `detailOkAt`), `#dconn` và cảnh báo độ mới `#dstatus`; lỗi mạng/HTTP/không vẽ được không còn bị nuốt; mẫu lệnh của dữ liệu cũ được đánh dấu. Gộp: yêu cầu chi tiết đang chạy được chờ (chi tiết chậm hơn chu kỳ poll trước đây không bao giờ hiện), bản sao chép xong muộn, ô "Từ khi duyệt" không nhảy lùi. Kịch bản `stale_detail` (desktop, mobile), `slow_detail`; harness có công tắc lỗi chỉ dùng trong test (`/__fault`, proxy).
- **R5 — lối mở/dừng ghim cứng:** script chung `mo-/dung-trang-obs1.ps1` có `-PinFile`; `track stop --url U --instance I --pid P [--started-at T]` dừng đúng một server theo định danh (giữ handle tiến trình trước khi kiểm, chỉ xóa marker khi marker nêu đúng instance đó; thiếu một trong ba → exit 2, không dừng gì); `track open` chờ server tới 30 s và không để lại server khi hết giờ; mở từ chối trước khi khởi động khi phiên ghim cùng sổ còn sống mà không dùng lại được; cặp script ghim cứng cho bản phát hành sinh từ gói + lần chạy đã nghiệm (`D:\OneCrewRuns\wf-dev-tools\obs1\tao-loi-vao-obs1.py`, công cụ phát triển, không nằm trong gói); script quét thư mục cũ đánh dấu lỗi thời. Vòng 5 (review rủi ro trên ứng viên tích hợp): `/api/health` hỏi thẳng, không qua proxy HTTP của máy (biến `HTTP_PROXY` từng làm `track open`/`stop` không thấy server); tiến trình con của `track open` nhận đường dẫn tuyệt đối (`--state-root` tương đối từng hỏng); định danh sổ so bằng `state_root_id` (SHA-256 đường dẫn đã resolve) trong `/api/health` và marker, nên đường dẫn trông như bí mật (bị che bởi R3) không làm hỏng dùng lại/dừng; dưới khóa `track open` đọc lại marker (dùng lại server vừa được lần mở khác dựng, chỉ xóa marker đã thất bại); script đọc lại file ghim ngay trước khi ghi và dừng server mình vừa mở khi không ghi được ghim.
- **Review rủi ro trên ứng viên tích hợp (04/11, 4 hướng + phản biện từng finding):** V14 của gói trả lời tín hiệu `prov_more` mà harness gửi (trước đó `prov` chắc chắn hỏng trong gói); V17 không còn đạt suông (lệnh/yêu cầu phải thành công, có đối chứng dương cho danh sách tiến trình, `--release-review` ghi đúng wheel đã kiểm); server đọc thân request (tới 8 MiB) trước khi trả 405 (Windows từng reset kết nối: WinError 10053); khi một trả lời không vẽ được, trang khôi phục cả ghi chú câu hỏi, trạng thái sao chép và chuỗi lỗi; manifest gói mô tả đúng bản dựng.
- **Kiểm gói:** V14 thêm `stale_detail` (desktop, mobile), `slow_detail`, `prov` (cuối); bước mới V17 kiểm R1/R2/R3/R5 từ wheel đã cài (CLI + server thật + script chung với `-PinFile`), có đối chứng hợp lệ.

## v2.4.0.dev11 (03/11/2026) — OBS-1: ba P2 + một P3 của review Codex trên dev10 `5e66903` (đồng hồ timeline, bằng chứng theo thế hệ, so thời gian theo giá trị, bố cục 1280) — LOCAL, chưa tag/push

**`2.4.0.dev11` = `2.4.0.dev10` + bốn bản sửa theo review Codex 03/11 ~16:00 (bằng chứng `D:\OneCrewRuns\codex-obs1-dev10-review\evidence\review.json`); giữ hướng Gantt/waterfall; chưa phát hành, chưa nghiệm thu, chưa Codex review lại.** Bảng acceptance viết trước khi sửa: `docs/obs1/UX-OBS-1.vi.md` §4. Phản chứng đỏ trên wheel dev10 đóng băng `93ae9f31…` trước khi sửa: `D:\OneCrewRuns\obs1\red-on-dev10\results.json`.

- **P2-A — đoạn "tới hiện tại" của timeline đứng yên khi `seq` không đổi:** `loadDetail` bỏ qua dựng lại khi sổ không có event mới (đúng cho phần còn lại), nhưng đoạn `to_now`, đường "hiện tại" và cuối trục phụ thuộc `gantt.axis.now` của *từng* reply server. Nay poll không đổi seq vẫn nhận `detailData` mới và chỉ dựng lại timeline (`repaintGantt`, giữ bước chọn/gập/focus/cuộn ngang/cuộn dọc); đoạn đã xác nhận giữ nguyên mốc có nguồn, lượt đã kết thúc không kéo; mất kết nối → timeline đóng băng và ghi "mất kết nối: đang hiện dữ liệu cũ lúc …, đồng hồ dừng"; nối lại → theo `axis.now` của reply mới (không cộng đồng hồ máy, không cộng đôi). Đầu timeline ghi "hiện tại (… theo server)". Harness `gantt_now`: ba mẫu cách ≥ 1,1 s khi seq đứng yên → `data-to` của `to_now` tăng theo đồng hồ server (so với một lần đọc trực tiếp `/api/task`), bằng đúng `axis.now` của reply, cạnh phải thanh đã kết thúc dịch trái (trục giãn), đường "hiện tại" ở cuối trục, không đoạn nào từ chưa-xác-nhận thành xác-nhận; chặn `/api/*` → đứng + nhãn; mở lại → tiến tiếp. Đỏ trên dev10: `to` đứng ở một giá trị qua ba mẫu, không nhãn.
- **P2-B — ngăn chi tiết hiện đầu ra của thế hệ cũ cho lượt hiện hành:** `evidence_index` nay một mục cho mỗi (khóa, phần việc, thế hệ, lượt) — blob nội dung-định-địa-chỉ nên hai thế hệ cùng đầu ra có cùng khóa, mỗi thế hệ vẫn có mục riêng — và mọi mục của một phần việc mang `generation` (sự kiện `attempt.*` lấy thế hệ từ bảng `attempts`). Ngăn chi tiết lọc theo lượt (nếu mục có `attempt`) hoặc theo (phần việc, thế hệ) của thanh/dấu mốc đang chọn; tách "Đầu ra của lượt này (thế hệ n)" (node.produced/verification/attempt.settled/receipt) khỏi "Bằng chứng khác của lượt này"; lượt đang chạy chưa có đầu ra ghi "lượt này chưa có đầu ra (đang chạy)". Kế thừa hợp lệ theo cơ chế engine (`node.resumed` với `resume_artifact`/`continues_attempt`, `retained_candidate`) hiện riêng ở mục "Kế thừa" với thế hệ/lượt nguồn và trường nguồn (`nodes[C].resume_artifact`), mở được nội dung; không bị lọc mất. Dữ liệu thử P9 (thế hệ 1 tiếp tục từ đầu ra dở thế hệ 0 và có đầu ra riêng); harness `evid` (P4 lượt hiện hành thế hệ mới không có mục "thế hệ 0 đã tạo đầu ra", nói rõ chưa có đầu ra; lượt cũ có đúng đầu ra thế hệ 0; dấu mốc "đã tạo đầu ra" dẫn tới cùng bằng chứng; P9 kế thừa + đầu ra riêng); unit `EvidenceByGeneration`. Đỏ trên dev10: mục không có `generation`, lượt hiện hành liệt kê receipt thế hệ 0, mô hình không có `inherits`.
- **P2-C — so chuỗi ISO khác offset theo từ điển:** `_timeline_spans` nay so mọi mốc bằng datetime có múi (`_at`, chuẩn về UTC): mốc mới nhất, bắt đầu/kết thúc, min/max trục, `now` so cuối trục, chờ/kiểm, sắp xếp dấu mốc; chuỗi phát ra là `_iso` của giá trị đã parse (giữ offset như sổ ghi); mốc hỏng bị bỏ, không bịa. Unit `TimelineClock`: quan sát `+07:00` với `now` UTC → cuối trục = now, đoạn thực thi kết thúc ở 08:01Z; offset âm qua nửa đêm; hai cách viết cùng thời điểm → cùng thứ tự/thời lượng; observed_at ≠ received (lấy observed); observed_at hỏng → lấy received; `launched` hỏng → chỉ đặt chỗ + tới hiện tại. Đỏ trên dev10: cùng dữ liệu, `_timeline_spans` dev10 lấy cuối trục = chuỗi `+07:00` (lớn hơn theo từ điển) thay vì now.
- **P3-D — timeline chật/cắt ở 1280×720:** cột chi tiết rộng hơn khi đang đọc (`minmax(220px,1fr) minmax(420px,3.4fr)`), cây 170 px, bỏ `min-width` cứng của biểu đồ ở ≥ 900 px (dưới 900 px vẫn cuộn trong vùng riêng), ngăn chi tiết bước nằm dưới biểu đồ cho tới 1400 px (từ 1400 px: cột phải 300 px), nhãn vạch đầu/cuối không lòi khỏi biểu đồ (từng gây 27 px cuộn ngang), chữ cây ≥ 12 px ở mọi cỡ. Harness `gantt` desktop: `.gscroll.scrollWidth ≤ clientWidth` cho P8 và P4 "toàn khoảng", cây ≤ 180 px, biểu đồ ≥ 500 px; ux08 vẫn 390/390. Đỏ trên dev10: `scrollWidth` 667 > `clientWidth` 540, cây 210 px.
- **Dữ liệu thử:** P9 (unit fixture + kịch bản gói `ux`); harness thêm `gantt_now`, `evid` (V14 = 22 lượt kịch bản); `OBS1_UX_ONLY` để chạy một phần khi phát triển.
- **Verifier (snapshot thứ ba của dev11):** `powershell_template()` chỉ dùng env đã lọc `AI_MARKERS` (trước đó hợp env nguyên của shell gọi, nên shell mang `CLAUDECODE` làm verb chủ bị guard phiên AI từ chối → `p2a`/V16 hỏng từ phiên điều phối dù trang đúng); kiểm gói nay chạy được từ shell có dấu; mã sản phẩm không đổi.
- **Giới hạn:** Chrome headless chạy theo thời gian ảo (`--virtual-time-budget`) nên mọi phép đo thời gian trong harness so với đồng hồ server, không so đồng hồ trang; gói `onecrew-2.4.0.dev10-obs1-beta` (Codex đã xem) không bị ghi đè — gói mới `onecrew-2.4.0.dev11-obs1-beta`. Gate 2.2 không chạy lại. Chi tiết `docs/obs1/limits-obs1.md`.

## v2.4.0.dev10 (03/11/2026) — OBS-1: timeline Gantt/waterfall làm trung tâm màn chi tiết; hai P2 của dev9 (câu hỏi bám chỉ số, quote PowerShell) — LOCAL, chưa tag/push

**`2.4.0.dev10` = `2.4.0.dev9` + hướng thiết kế chủ chốt 03/11 ~13:30; chưa phát hành, chưa nghiệm thu, chưa Codex review lại.** Bảng acceptance viết trước khi sửa: `docs/obs1/UX-OBS-1.vi.md` §3.

- **Timeline Gantt/waterfall (`tracking.py` `_timeline_spans` → `detail.gantt`, trang `gantt()`):** cây *phần việc → lượt* bên trái (gập/mở từng phần việc; lượt cũ gập "lịch sử (n)", mờ), các thanh trên **cùng trục thời gian** ở giữa (đoạn `reserved` đặt chỗ = `attempts.created_at`→`attempt.launched`, `execution` = `attempt.launched`→`attempts.updated_at` khi settled, `wait` = executor wait có `until`, `verification` = `node.produced`→`node.verification`, `to_now` = từ mốc dữ liệu mới nhất tới "hiện tại" cho lượt đang chạy — sọc, "chưa xác nhận"), dấu mốc ◆ cho sự kiện tức thời (node.started/produced/verification/held/resumed, quan sát blocked; plan.approved/accepted/closed/câu hỏi trên hàng Plan), đường "hiện tại", chú giải, chọn khoảng (toàn bộ / 1 giờ cuối / 15 phút cuối), cuộn ngang chỉ trong vùng timeline; ngăn chi tiết bên phải (≥ 1100 px) hoặc dưới: mốc chính xác, giây, chờ, kiểm, lý do giữ, quan sát gần nhất, đầu ra/bằng chứng của lượt hoặc sự kiện được chọn (xem nội dung ngay). Bấm/Tab+Enter chọn thanh hoặc dấu mốc; lựa chọn giữ qua poll và đổi kích thước. Thiếu mốc → không vẽ, ghi "chưa xác định"; không ETA/phần trăm/khoảng chờ suy đoán. Thứ tự màn chi tiết: đầu (tên, trạng thái, bước, cần bạn) → Cần bạn (gập) → **Timeline** → thẻ số liệu → bảng phần việc → nhật ký sự kiện (gập) → kỹ thuật.
- **P2-A (dev9) — mục câu hỏi đang đọc nhảy sang request khác khi danh sách đổi:** `data-k` của thẻ câu hỏi nay là `need:<REQ id>:<revision>` (không phải chỉ số); trạng thái mở/focus/sao chép bám theo đó; khi request đang mở biến mất (đã trả lời/đóng) hoặc đổi bản, trang hiện ghi chú "không còn chờ / đã đổi bản: mẫu lệnh cũ không còn hiệu lực" (ẩn được) và bỏ trạng thái sao chép. Phản chứng harness `p2a` (trả lời câu 1 khi đang mở câu 2, rồi trả lời chính câu 2, qua CLI thật) đỏ trên wheel dev9.
- **P2-B (dev9) — mẫu lệnh quote sai trong PowerShell:** shell hỗ trợ chốt là **PowerShell**; đối số bọc nháy đơn (`'`→`''`), lệnh bắt đầu bằng `& '<venv>\Scripts\onecrew.exe'` (runtime rõ) rồi `--project '…' --state-root '…' question answer … --reference '<…>'`; `reply_shell`. Kiểm bằng `powershell.exe` thật từ file `.ps1` với `$SDK = "CHANGED"` trên đường dẫn `demo$SDK 'q' (a)&b``t` (unit + V16 từ wheel): đường dẫn tới parser nguyên vẹn, câu trả lời ghi sổ thử; dạng dev9 (nháy kép) làm đường dẫn thành `demoCHANGED…` → từ chối.
- **Dữ liệu thử:** P8 hai phần việc chạy đồng thời qua `engine.run_batch(slots=2)` với executor khai báo `isolate` (chồng lấp thật trên trục), project PS có ký tự đặc biệt; kịch bản gói `ux` tương ứng.
- **Kiểm:** unit `GanttSpans`, `PowerShellTemplate`; harness `gantt` (so left/width từng đoạn với mốc JSON ≤ 0,6 % trục; chồng lấp; `to_now`; dấu mốc; chú giải; chọn + poll + resize; P3/PB không vẽ; P5 chờ; khoảng 15 phút), `p2a`; gói V14 (20 lượt) + V16 (PowerShell thật, đường dẫn đặc biệt). Gate 2.2 không chạy lại.

## v2.4.0.dev9 (03/11/2026) — OBS-1 vòng UI/UX theo review Codex trên dev8: hai P2 (đồng hồ, mẫu lệnh trả lời), tràn 402 px, UX A–D — LOCAL, chưa tag/push

**`2.4.0.dev9` = `2.4.0.dev8` + review Codex UX trên dev8; chưa phát hành, chưa nghiệm thu, chưa Codex review lại.** Bảng acceptance viết trước khi sửa: `docs/obs1/UX-OBS-1.vi.md` §2.

- **P2-A — đồng hồ "Từ khi duyệt (lịch)" đứng khi sổ không có event mới:** trang chỉ dựng lại chi tiết khi `seq` đổi (đúng), nhưng đồng hồ cộng `(now − lần poll cuối)` vào giá trị đã dựng, nên mỗi poll không đổi seq lại kéo đồng hồ về giá trị cũ. Nay giá trị mang mốc dựng (`data-live-at`) và tiến theo đồng hồ máy từ mốc đó; dựng lại/đổi task/reload lấy giá trị có nguồn mới + mốc mới (không cộng đôi); task đã kết thúc hay chưa duyệt không có đồng hồ. Phản chứng: harness `clock` đỏ trên wheel dev8 (`D:\OneCrewRuns\obs1\red-on-dev8\results.json`), xanh trên dev9; test giá trị với giờ giả ở model (`ElapsedClock`).
- **P2-B — lệnh trả lời do trang sinh thiếu `--reference` (parser `questions.py` bắt buộc) và thiếu project/sổ:** `needs_user[].options[].reply_command` nay là **mẫu lệnh đầy đủ** `onecrew --project "<p>" --state-root "<s>" question answer <id> --revision <rev> --choice <id> --reference "<lý do hoặc bằng chứng của bạn>"`; phần `--reference` là chỗ người dùng tự điền, được đánh dấu (`mark`) và gọi là mẫu, nút "Sao chép mẫu lệnh"; `placeholders`, `reference_placeholder`, `reply_note`. Guard chủ sở hữu/bản/AI-session giữ nguyên. Kiểm: unit test chạy mẫu qua `onecrew.console` từ cwd có khoảng trắng (thiếu `--reference` → exit 2, sổ không đổi; điền → ghi sổ thử, câu hỏi rời "cần bạn"); gói V16 cùng bài trên CLI cài từ wheel; harness `ux03` kiểm nội dung clipboard thật (`readText`) và copy hỏng báo hỏng kèm ô chép tay.
- **Tràn 402 px ở 390 px (lượt 11:06 của phiên điều phối, không tái lập ở lượt 10:50):** nguyên nhân là `<select>` project có option = đường dẫn dài (`…obs1 thu 2.4.0.dev8 20261103-110652\project with space`): `max-width:100%` của select tính theo `label` cha, mà label (flex item, `min-width:auto`) lại rộng theo nội dung → trang rộng 402 px. Sửa gốc: `label{min-width:0;max-width:100%}`, `select{min-width:0}`; fixture/scenario dùng tên thư mục project dài; harness `ux08` liệt kê phần tử vượt mép phải (không chỉ `scrollWidth`) và kiểm cả khi mở mẫu lệnh.
- **UX A–D:** chip lọc nhanh "cần bạn / bị chặn / đang thực hiện (n)" từ dữ liệu có sẵn; khi đang đọc chi tiết (≥ 900 px) cột danh sách thu gọn (ẩn dòng ID/đường dẫn); vùng đầu chi tiết: tên + trạng thái + **bước hiện tại** + "n câu hỏi chờ bạn" (liên kết xuống mục); thẻ số liệu đứng trước; mục **Cần bạn (n)** với từng câu hỏi gập (`details`, tiêu đề riêng, không gộp), mở ra thấy lý do/ảnh hưởng/lựa chọn/mẫu lệnh, trạng thái mở giữ qua poll; bảng attempt có thanh thời lượng chỉ khi attempt có mốc kết thúc và số đo (`measure.attempts[].execution_seconds`), đang chạy = "chưa xác định" (không thanh); pha/đầu ra phần việc tiếng Việt (mã gốc ở `title`), lý do giữ ghi "lý do (engine)"; badge có ký hiệu (▶ ◔ ■ ✔ ✓ □ ?) ngoài màu; `current_step` "chờ bạn trả lời n câu hỏi".
- **Kiểm:** `test_obs1_ux` (+3), harness thêm `clock`, `ux03b` (3 câu hỏi), sửa `ux03/05/06/07/08`; dữ liệu thử: P1 có 3 câu hỏi, tên task dài tự nhiên, project có tên thư mục dài; gói V14 (17 lượt) + V16 mới. Gate 2.2 không chạy lại.

## v2.4.0.dev8 (03/11/2026) — beta OBS-1 vòng UI/UX theo hướng Blazo + định danh server của `track open`, nhánh `claude/onecrew-obs1`

**Prerelease `2.4.0.dev8` = `2.4.0.dev7` + vòng UI/UX (review Codex UX trên dev7: UX-01…UX-08) + P2 định danh server; chưa nghiệm thu, chưa Codex review lại.** Nhánh `claude/onecrew-2.4`, tag/gói `v2.4.0.dev6` và `v2.4.0.dev7` không đổi. Ma trận UX viết trước khi sửa: `docs/obs1/UX-OBS-1.vi.md`.

- **Trang (`tracking_web.py`), bố cục mới:** tổng quan (danh sách dạng dòng: trạng thái, tên/mục tiêu, bước hiện tại, cập nhật tương đối; ID/đường dẫn/adapter mờ; lọc project + trạng thái + "cần bạn", tìm) → chi tiết task (tiêu đề + project đang xem, mục tiêu, thẻ câu hỏi với từng lựa chọn và lệnh `--choice <id>` để **sao chép**, thẻ trạng thái/đầu ra/từ khi duyệt (lịch)/thực hiện (attempt)/chờ/ước lượng, bảng phần việc) → timeline nhóm theo plan và từng phần việc, cũ → mới theo seq, lịch sử thế hệ/attempt cũ và sự kiện kỹ thuật gập lại, bấm một bước để xem bằng chứng của bước đó → bằng chứng có tên/loại/thời điểm, xem nội dung ngay trong trang. Hai cột (≥ 900 px, chi tiết cố định cuộn riêng) / một cột với "← Danh sách" (< 900 px); không cuộn ngang trang, bảng kỹ thuật cuộn trong vùng riêng. Chọn bằng chuột hoặc bàn phím (dòng `role=option tabindex=0`, ↑↓/Home/End/Enter/Esc), Enter đưa focus vào tiêu đề chi tiết; URL `?plan=&project_id=` theo lựa chọn (`pushState`/`popstate`), reload và Back giữ ngữ cảnh. Chi tiết chỉ dựng lại khi `seq` của sổ đổi; khi dựng lại giữ các mục đang mở, phần tử focus, vị trí cuộn và bước đang chọn; thời gian tương đối cập nhật tại chỗ. Trả lời chi tiết của task đã bỏ chọn bị bỏ qua (token). Đổi project đóng chi tiết của task thuộc project khác. Focus nhìn thấy (`:focus-visible`), một theme sáng mặc định + tối theo hệ điều hành. Không có nút điều khiển task.
- **Mô hình (`tracking.py`), cùng nguồn cho CLI/JSON:** `status.outcome` + nhãn riêng cho ba kiểu "xong" (`OUTCOME_WORDS`: đã nghiệm thu / đã kiểm, chờ nghiệm thu / đã đóng) thay "hoàn tất" chung; `elapsed.label` = "từ khi duyệt (thời gian lịch, gồm cả chờ)" (CLI in "từ khi duyệt", bỏ "đã chạy"); `current_step` (một dòng bước hiện tại có nguồn); `needs_user[].options[].reply_command` (mỗi lựa chọn một lệnh), `reason`/`impact`/`recommendation`; `evidence_index` (mỗi blob: sự kiện đầu tiên nêu nó — kind/at/node/attempt/label/stale).
- **P2 định danh server (`track open`):** `/api/health` và marker `tracking/server.json` mang `instance` (nonce), `version` wheel, `state_root`, `project_id`, `pid`; `open_page` chỉ dùng lại khi `reusable()` khớp cả bốn (+PID), marker không có instance (wheel cũ), server không trả lời, cổng do tiến trình khác trả lời, version/sổ/phạm vi khác → mở server mới, báo `refused.reason`, không kill gì; khóa `tracking/open.lock` (O_EXCL, cũ > 60 s coi là bỏ sót) cho mở đồng thời; marker ghi atomic và chỉ xóa khi còn là của mình. Mới: `track status` (marker + health + kết luận), `track stop` (chỉ dừng server khớp marker: PID + sổ + instance; marker cũ/sai chỉ bị xóa), `track open --no-browser`; `ONECREW_TRACK_MARKER_DIR` đặt marker/khóa ngoài thư mục sổ (sổ thật không có thêm file). Script gói: `verify/mo-trang-obs1.ps1`, `verify/dung-trang-obs1.ps1`.
- **Kiểm:** `tests/test_obs1_ux.py` (14: nhãn/outcome, `current_step`, lệnh theo lựa chọn, `evidence_index`, định danh server với server thật trên cổng thật, marker wheel cũ, cổng bị chiếm, khóa, hai lần mở đồng thời qua tiến trình con thật, `stop`); `tests/test_obs1_browser.py` + `tests/obs1_ux_harness.py` + `tests/obs1_ux_fixture.py` (trang thật trong Chrome headless, harness cùng origin: 14 lượt kịch bản × kích thước, ≥ 3 lượt poll, ghi sổ trong lúc đọc, reload, Back, race, mất/nối lại kết nối; ảnh); gói: V14 (harness từ wheel đã cài trên scenario `ux`), V15 (`track open` thật từ wheel). Bốn P2 cũ (`test_obs1_p2`) và bộ OBS-1 giữ xanh. Gate 2.2 đầy đủ không chạy lại.
- **Giới hạn:** `claude` giả; thao tác do harness phát (không phải người dùng thật, không screen-reader); Chrome headless; chi tiết `docs/obs1/limits-obs1.md`.

## v2.4.0.dev7 (03/11/2026) — beta OBS-1: màn hình theo dõi chỉ đọc (`onecrew track`), nhánh `claude/onecrew-obs1`

**Prerelease `2.4.0.dev7` = `2.4.0.dev6` + lát OBS-1 (roadmap §0.9, thiết kế §2.10); không phải toàn bộ roadmap (MR-R, OBS-2 chưa có); chưa nghiệm thu production.** Đặt trên nhánh `claude/onecrew-obs1` tách từ `01b6f62`; nhánh `claude/onecrew-2.4`, tag `v2.4.0.dev6` và gói dev6 không đổi. Điểm vào thử: `BAT-DAU-THU.vi.md` trong gói OBS-1 (`verify/thu-goi-obs1.ps1`).

- **Mới:** nhóm lệnh `onecrew track list|show|evidence|serve|open` trên một mô hình trạng thái chỉ đọc (`onecrew/v2/tracking.py`: plan.*, `engine.state`, bảng `attempts`, `executor.observed`, `requests`, `notice.exception`, `estimates`, `execution_mode.measure`, `hold_views`; sổ mở `mode=ro`); CLI và trang web local (`tracking_web.py`, `http.server` stdlib trên 127.0.0.1, chỉ GET, HTML một file, poll 2 s) đọc cùng dict. Trạng thái có nguồn (đang thực hiện / đang chờ / bị chặn / hoàn tất / chưa xác định) tách khỏi mức đầu ra (chưa có / đã tạo / đã kiểm / đã nghiệm thu); thế hệ cũ và attempt cũ không đổi trạng thái (timeline đánh dấu); overlap = union; ETA là khoảng hoặc "chưa xác định"; phiên ngoài OneCrew = "chưa được theo dõi"; mọi chuỗi qua `diagnostics.redact_line`. Không nút điều khiển, không sổ tiến độ riêng, không model.
- **Sửa (review Codex 03/11 trên snapshot `bf6994f`, 4 P2):** P2-01 plan đóng (`plan.closed`) không còn hiện "đã nghiệm thu": mức đầu ra lấy từ node; P2-02 quan sát tiến độ của attempt cũ đến muộn không đổi trạng thái attempt đang chạy (progress ràng theo attempt hiện hành; lịch sử đánh dấu `attempt cũ`); P2-03 khoảng chờ đã ghi `until` (cùng attempt + ref) là lịch sử, không phải chờ hiện hành; sự kiện trùng/đến muộn không mở lại; khoảng chờ của attempt đã kết thúc không ghi `until` = "chưa rõ kết thúc"; P2-04 server `--project-only` từ chối (403) mọi `project_id` khác trên overview/task/evidence; chế độ mọi project vẫn thu hẹp được.
- **Kiểm:** `tests/test_obs1_p2.py` (10, đỏ trên `bf6994f` → xanh), `test_obs1_tracking` (18), `test_obs1_web` (7, Chrome headless), `test_obs1_installed` (1, wheel ngoài checkout); bước gói V13 (bốn phản chứng từ wheel đã cài qua CLI/HTTP). Gate 2.2 đầy đủ không chạy lại cho lát này.
- **Giới hạn:** `claude` giả trong mọi kiểm; độ trễ đo trên sổ nhỏ; Chrome headless; không xác thực (127.0.0.1); bản sửa P2 chưa Codex review lại. Chi tiết `docs/obs1/limits-obs1.md`.

## v2.4.0.dev6 (02/11/2026) — beta 2.4: S1/S2/A/B/C, xác thực API cho advisor/reviewer, bộ thử trong gói

**Bản beta (prerelease) `2.4.0.dev6` của 2.4, không phải bản ổn định `2.4.0`; chưa nghiệm thu production.** Dùng trên bản sao project và sổ riêng; không tự cài lên runtime/sổ thật. Điểm vào thử: `BAT-DAU-THU.vi.md` trong gói (script `verify/thu-tay/`).

- **Mới (so với 2.3.0.dev10/dev11):** S1 báo lỗi một lần + hồ sơ chẩn đoán (`support report|show|status|bundle|…`); S2 bản vá OneCrew từ báo cáo tới tiếp tục việc cũ (`support target|artifact|install|recheck|rollback`, diễn tập trên bản sao, chuyển hook ở điểm an toàn, quay lui có điều kiện, không chạy bytecode `.pyc` chưa kiểm); A worker tự đọc nguồn theo quyền (`authority.read`, `sources`); B working context theo consumer (`knowledge.delivered`, delta, cổng kiểm lại, `wiki consumers`); C thẻ bước 0 và cách chạy node (`plan step0 show`, `execution-mode`, `engine measure`).
- **Xác thực API cho advisor/reviewer Claude CLI** (hotfix 2.3 `2.3.0.dev11`, tích hợp nguyên bản sửa + phản chứng): `auth: subscription|api` trên hợp đồng, `plan advise --auth api`; key chỉ vào tiến trình CLI; `credential_missing`; không fallback; **thêm ở 2.4:** key mà provider phản chiếu lại bị che `[withheld]` trong lỗi/blob/problem. Chưa gọi API thật trong lượt dựng (CLI giả); `~/.claude/settings.json` của máy có thể đổi cách CLI xác thực.
- **Lỗi đã sửa qua các bản dev2→dev6:** F1 danh tính venv theo nội dung và mốc tạo; F2 quyết định chuyển/quay lui gắn dữ liệu đã diễn tập, cửa sổ chuyển hai phía; F3 duyệt đủ chuỗi phụ thuộc, không mặc định publish; P1 dev3 bytecode `.pyc` sai chạy trước khi bị từ chối; P1 dev4 quay lui chạy bytecode bị thay sau phép kiểm (mọi chương trình của venv đã kiểm đọc bytecode từ thư mục trống riêng, không nhận `PYTHON*`); P3 tài liệu trong gói; review bộ thử (cách ly registry, quay về A/B, tên thư mục kết quả, dọn dẹp chỉ xóa lab có dấu sở hữu, dot-source, giữ marker phiên AI).
- **Cài/nâng cấp/quay về:** README của gói §2–3; `BAT-DAU-THU.vi.md` §2 (lab cách ly), §5 (quay về: A cài lại wheel; B sau S2 chỉ `support rollback`, từ chối là đúng). Nâng từ 2.3 (dev10/dev11) giữ sổ, plan, lịch sử; plan có `auth` đọc được ở cả hai chiều (dev10 bỏ qua `auth`).
- **Giới hạn / chưa thử thật:** model/provider thật (worker giả trong mọi kiểm), pilot, nghiệm thu; bài S2 thủ công trên máy người dùng; chi tiết `docs/limits-final.md`.

## v2.4.0.dev5 (02/11/2026) — bản thử 2.4 sau review Codex trên dev4 (ứng viên beta, chưa nghiệm thu)

Sửa một finding của Codex trên `2.4.0.dev4` (`4f03e54`, wheel `8fa0dfde…`): 1 P1, phản chứng đỏ trên code dev4 trước khi sửa (test của checkout và bước kiểm chạy trên chính gói dev4).

**P1 (2.4-S2) — bytecode bị thay sau phép kiểm vẫn chạy khi quay lui:** `_old_runtime` so `.pyc` của runtime cũ, nhưng bước đọc sổ (`_read_check`, `onecrew compat scan`/`plan show`/`engine …`) và bước phân loại sự kiện (`event_classes`) chạy runtime cũ sau đó với `__pycache__` của venv, nên `.pyc` bị thay ngay sau phép so được thực thi (Codex: `marker_created true`, `reader_pair[0].problems []`). Nay mọi chương trình của venv đã kiểm mà `hotfix` chạy (phép kiểm danh tính, bước đọc sổ khi diễn tập cài/quay lui và recheck, bước phân loại sự kiện) chạy trong `checked_run`: bytecode chỉ từ một thư mục trống riêng (`PYTHONPYCACHEPREFIX`, `-X pycache_prefix` + `-B` cho lần chạy `-I`), không ghi bytecode, không nhận biến `PYTHON*` của terminal (cùng lớp: một `PYTHONPATH` làm bước đọc sổ nạp onecrew khác runtime đã kiểm). Phép kiểm ngay trước khi ghi hook vẫn thấy và từ chối `.pyc` bị thay.
**Bộ kiểm gói:** thêm V31 (từ wheel đã cài, qua caller `_rollback` thật trên sổ thật: `.pyc` bị thay ngay sau phép so → bước đọc sổ và phân loại vẫn chạy nhưng file đánh dấu không xuất hiện, phép kiểm trước khi ghi hook từ chối; runtime cũ nguyên vẹn đọc và phân loại được). V31 FAIL trên gói dev4.
**Giữ nguyên:** 2.3.0.dev10, 2.2, sổ/hook/runtime thật; không push/tag/publish.

## v2.4.0.dev4 (02/11/2026) — bản thử 2.4 sau review Codex trên dev3 (ứng viên beta, chưa nghiệm thu)

Sửa hai finding của Codex trên `2.4.0.dev3` (`5a7a8ef`, wheel `35c78a49…`): 1 P1, 1 P3; mỗi finding có phản chứng đỏ trên baseline trước khi sửa (test của checkout và bước kiểm chạy trên chính gói dev3).

**P1 (2.4-S2) — bytecode sai vẫn được thực thi trước khi bị từ chối:** `hotfix.identity` nhận kết quả so `.pyc` của trình thông dịch rồi vẫn chạy `onecrew --version`, nên bytecode bị thay đã chạy trước khi `verify_installed` báo lỗi. Nay `onecrew --version` chỉ chạy khi mọi `.pyc` của nguồn trong wheel có câu trả lời và giống bản biên dịch (`unproven_caches`); trình thông dịch không trả lời, trả lời thiếu hay `.pyc` không đọc được cũng dừng ở đó (`entry_blocked`). Lần chạy của phép kiểm đọc bytecode từ thư mục trống riêng (`PYTHONPYCACHEPREFIX`), nên `.pyc` bị thay ngay sau phép so cũng không chạy. Cùng lớp lỗi ở quay lui: mọi `.pyc` của runtime cũ (mốc runtime cũ bỏ qua cache) được so trước khi chạy runtime cũ (`_old_runtime`, `venv_caches`); danh sách dài đi qua file thay cho dòng lệnh.
**P3 — tài liệu trong gói không đồng bộ:** gói dev3 có `docs/limits-final.md` (mục S2, B) khác `limits-s2.md`/`limits-b.md` và câu claim cũ; README ghi "chưa được Codex review" trong khi giới hạn ghi khác. Nay gói dựng từ snapshot có tài liệu đã sửa; test `test_v24_docs_sync` buộc mỗi mục của giới hạn tổng hợp đúng từng dòng file giới hạn của mốc; README trỏ về dòng trạng thái review trong mục Giới hạn.
**Bộ kiểm gói:** thêm V29 (từ wheel đã cài: `.pyc` bị thay → từ chối, file đánh dấu không xuất hiện, `onecrew` của venv không được chạy; runtime cũ khi quay lui cũng vậy; venv nguyên vẹn vẫn chạy) và V30 (tài liệu trong gói khớp nhau, README nêu đúng version/commit/wheel). Cả hai FAIL trên gói dev3.
**Giữ nguyên:** 2.3.0.dev10, 2.2, sổ/hook/runtime thật; không push/tag/publish.

## v2.4.0.dev3 (02/11/2026) — bản thử 2.4 sau review Codex vòng 1 trên dev2 (ứng viên beta, chưa nghiệm thu)

Sửa bốn finding của Codex trên `2.4.0.dev2` (`61862e6`): 2 P1, 1 P2, 1 P3; mỗi finding có phản chứng đỏ trên baseline trước khi sửa, và bốn vòng review độc lập trên S2 sau review Codex (vòng sửa thứ năm, `bb19222`, chỉ có test, chưa review lại riêng), hai vòng trên B (hồ sơ: `D:/OneCrewRuns/v24/codex-r1/`).

**F1 (P1, 2.4-S2) — runtime bị sửa vẫn được nhận là đúng artifact:** `verify_installed` băm NỘI DUNG từng file đã cài so với RECORD của wheel đã kiểm (không tin RECORD trong venv); kiểm `.pth` (đọc utf-8-sig), `.pyc`, link/junction, file lạ; mốc tạo venv (`pyvenv.cfg`, `Scripts/`, phần còn lại của site-packages) ghi vào sổ ngay sau lần kiểm đầu, mọi lần dùng lại/recheck/rollback phải khớp; không chạy chương trình nào trong venv trước khi mọi kiểm tĩnh đạt; kiểm entrypoint thật qua `PYTHONVERBOSE`; venv không có mốc trong sổ này không được dùng lại và không chạy; mỗi sổ một venv (`<venv>-<version>-<sha8>-<root8>`). Lệnh mới của chủ `support cleanup --venv` (bị từ chối trong phiên AI, kể cả viết tắt tùy chọn) xóa venv dở dang đúng hình dạng của sổ này, không qua link/junction, không bao giờ xóa venv đích đã khai.
**F2 (P1, 2.4-S2) — rollback lấy mốc dữ liệu sau khi diễn tập:** fence và ảnh chụp attempt/action đọc trong MỘT lượt SQLite trước khi chép, so lại ngay trước lần ghi hook đầu và sau lần ghi cuối; dữ liệu đổi giữa diễn tập và chuyển → `refused`/`refused_unsafe`, không bao giờ `rolled_back`/`switched` trên dữ liệu chưa diễn tập; vi phạm cửa sổ (hai phía) không còn là ngõ cụt: chủ chạy lại `rollback`/`install` thì diễn tập lại dữ liệu hiện tại; trạng thái báo theo hook đang chạy thật; claim có pid/thời điểm tạo/host, được gia hạn trước mỗi pha, claim của tiến trình đã chết trên máy này được tiếp quản; venv cũ được so với mốc ghi lúc cài trước khi rollback; không ghi đè file settings đã bị trỏ sang exe thứ ba.
**F3 (P2, 2.4-B) — chuỗi phụ thuộc dài bỏ lọt tri thức đã thu hồi:** bỏ `INPUT_DEPTH`; `working_context.decide` duyệt hết mọi attempt producer tới được qua `node.started` (stack tường minh, memo đầy đủ, chặn vòng, trần `MAX_WALK` thất bại đóng); attempt producer luôn lấy từ sổ theo node + receipt + generation, receipt nêu attempt khác → "không kiểm được" → `input_changed`, không bao giờ mặc định `publish`; lý do hold nêu rõ phần không kiểm được.
**F4 (P3) — hồ sơ:** số test tách total/pass/fail/skip/expected failure; gate `61862e6` ghi đúng 217 lượt module 2.097/2.097, receipt dùng chung log không cộng trùng; giới hạn S2 không còn ghi "alpha chỉ S1/S2"; báo cáo/hợp đồng/wiki đồng bộ với gói dev3.
**Bộ kiểm gói:** thêm V26 (chuỗi 6 node, thu hồi ở đầu → `engine verify` từ chối, node độc lập vẫn verify), V27 (venv đã chuyển bị sửa file giữ RECORD → recheck và install lại từ chối, hook không đổi), V28 (ghi vào sổ sau diễn tập rollback → không `rolled_back` trên dữ liệu chưa diễn tập); cả ba FAIL trên gói dev2, đạt trên code dev3; gói FINAL kiểm 28 bước.
**Giữ nguyên:** 2.3.0.dev10, 2.2, sổ/hook/runtime thật; không push/tag/publish.

## v2.4.0.dev2 (01/11/2026) — bản thử 2.4 đủ năm mốc S1, S2, A, B, C (ứng viên beta, chưa nghiệm thu)

**Gói thử dựng từ snapshot này** (các gói `2.4.0.dev1` trong `D:\OneCrewRuns\v24\pkg-trial` chỉ là lượt thử công cụ dựng/kiểm). Hướng dẫn: `docs/v24/HUONG-DAN-SUPPORT.vi.md`, `HUONG-DAN-SOURCE.vi.md`, `HUONG-DAN-CONTEXT.vi.md`, `HUONG-DAN-BUOC-0.vi.md`; báo cáo `docs/v24/BAO-CAO-2.4-2026-11-01.vi.md`.

**2.4-S1 — báo lỗi một lần:**
- `onecrew support report`: một mã `FB-…`, idempotent theo `--key`; tự gắn plan/revision/attempt/node/phiên bản khi chứng minh được; không tạo lỗi giả.
- `support bundle`: hồ sơ chẩn đoán local theo allow-list, manifest từng nguồn (included/missing/truncated/withheld/not_applicable…), lọc từng dòng, giới hạn 256 KB/file, 200 sự kiện/task, 8 MB/hồ sơ; không upload, không chạy chương trình.
- Sổ/runtime hỏng: báo cáo vào spool (`support-spool/`, `python -I -m onecrew.v2.support_spool`), `support import-spool` nhập đúng một lần; không ghi được thì báo NOT recorded.
- `support classify/link/status/show/confirm` và thông báo chuyển trạng thái qua outbox sẵn có; `support confirm` là lệnh của chủ, bị từ chối trong phiên AI.
- `install.doctor_facts()` tách khỏi `doctor` (output `doctor` không đổi).
- **2.4-S2:** `support target add` (lệnh của chủ), `artifact` (byte wheel = sha manifest, commit = cây đã kiểm của plan sửa), `install` (venv mới cạnh venv cũ, diễn tập trên bản sao, chuyển hook chỉ tại điểm an toàn, thiếu quyền `support_install:<id>` thì `blocked_by_authority`), `recheck` (check gốc chạy lại qua engine, tại đích hoặc bản sao có tên), `resume` (qua guard engine), `rollback` (chỉ khi runtime cũ đọc được dữ liệu hiện tại), `learn` (bài học trên root plan sửa).
- Sửa sau review độc lập S2 (S2-R01–R12, S1-R21/R22): wheel phải chứa đúng các file của commit đã kiểm (không thừa/thiếu, RECORD/METADATA đúng); venv mới `<venv>-<version>-<sha8>`, dùng lại chỉ khi đúng wheel; `support rollback` là lệnh của chủ và cần quyền `support_install:<đích>`; "đã cài/đã kiểm tại đích" tính theo hook đang chạy; khóa mặc định gồm phiên bản và ảnh, tái phát sau bản vá là báo cáo mới; quay lui chỉ khi runtime cũ đọc được, tính được trạng thái và biết mọi loại sự kiện mới; consumer không đọc được thì từ chối; intent trước mỗi lần chuyển, claim độc quyền, kiểm cửa sổ chuyển; `target add` không đổi được (trừ `--replace`); thêm mẫu bí mật; bản sao diễn tập chỉ chứa blob cần thiết và bị xóa, có `support cleanup`.
- Sửa sau review độc lập S1 (R01–R08, P3): lọc bí mật thay đúng phần bí mật (header, URL, `export`, `--password`, dạng khóa, PEM) cả trong `feedback.json`; `--task` chỉ nhận root/task con, hồ sơ không chứa báo cáo khác; giới hạn 8 MB áp cho mọi nguồn (`over_cap`); "đang xử lý" chỉ khi plan đã duyệt và còn mở; spool giữ phiên bản lúc báo, file spool hỏng vào `rejected/`, spool từ thư mục con được nhập; luật chặn `support confirm` trong hook, `--by owner` bị từ chối trong phiên AI; gửi lại cùng nội dung không `--key` nhận lại đúng mã; task support không bao giờ chạy được; bản 2.2.0.dev18/2.3.0.dev10 vẫn đọc được sổ có bản ghi support.

**Mốc 2.4-C** (hướng dẫn: `docs/v24/HUONG-DAN-BUOC-0.vi.md`):
- Đề xuất bước 0 (W47) có ba trường tùy chọn `preserve`, `investigation`, `estimate`; dùng một trường là bật luật thẻ (điều giữ nguyên khi sửa/xoá, ước lượng có căn cứ hoặc "chưa đủ dữ liệu", điều tra có đường dẫn rõ và trần, unknown mà việc duyệt chờ). Đề xuất không dùng thì kiểm như cũ. `plan step0 show <plan> [--json]` xem thẻ, chỉ đọc.
- Khảo sát bước 0 bị từ chối khi trần điều tra đã hết, và chỉ đọc trong đường dẫn điều tra; unknown còn mở thì vẫn giữ việc duyệt.
- Capability tùy chọn `execution-mode`: engine chọn và ghi `run_now` / `overlap` / `continue_worker` / `tools` / `wait` kèm lý do (Q2, `node.started`, sự kiện mới `workflow.mode` lớp B); đọc↔ghi cùng file và nhãn `resources` chung không được chạy song song; chi phí bàn giao chưa đo là `unknown`, không phải 0; kiểm không cần model chạy cạnh worker không tạo task con. Không adapter nào giữ phiên model (`session.reuse: false`). Root không khai capability chạy như 2.3.
- `engine measure <plan>`: số đo từ sổ (chỉ đọc), thiếu quan sát là `unknown`.

**Mốc 2.4-A và 2.4-B** (hướng dẫn: `docs/v24/HUONG-DAN-SOURCE.vi.md`, `docs/v24/HUONG-DAN-CONTEXT.vi.md`):
- **2.4-A — worker tự đọc nguồn theo quyền:** node khai `sources` {read, max_rounds, max_chars_per_round} xin `list`/`search`/`read`/`page` bằng JSON kèm `continuation`; lượt sau của chuỗi thực thi trên cây làm việc đã ghim ở lần chạy đầu (file sửa dở và chưa commit có mặt, hard link và junction bị từ chối) và đưa trang kết quả có nguồn, dòng, blob, coverage, `withheld`, `next_cursor`. Root cấp quyền đọc bằng `authority.read` (không có thì `scope.owned` + `understanding.target.paths`); node đọc ngoài quyền bị từ chối khi revise. Giới hạn theo yêu cầu, theo lượt (Kiro 15 000 ký tự tính cả schema), theo chuỗi (`max_rounds` đếm từ sổ, không reset khi đổi task con hay controller); yêu cầu lặp bị từ chối, trang tiếp được phép. Node báo cáo cũng tiếp tục được. Node không khai `sources` giữ nguyên prompt, schema và receipt của 2.3. `onecrew.paging` và `onecrew.v2.source_tools` vào wheel. Hướng dẫn: `docs/v24/HUONG-DAN-SOURCE.vi.md`.
- **2.4-A sau review độc lập:** mọi tên Git hợp lệ được khớp hoặc thành dòng `withheld` có lý do (không âm thầm biến mất, coverage nói rõ); `max_rounds` là trần cứng tính trên mọi lượt của node qua các chuỗi (vượt thì giữ `rounds_exhausted`); `authority.read` cũng giới hạn `read` của node; yêu cầu lặp so theo yêu cầu thực; dòng bị cắt có dấu, mọi dòng khớp của file dài đọc tiếp được; receipt ghi kết quả không giao và lỗi lúc chạy; bằng chứng chuỗi không đọc được thì từ chối lượt; node ghi file vẫn phải ghi ít nhất một file ở câu trả lời cuối.
- **2.4-B — working context theo consumer:** mỗi attempt được giao tri thức hay đọc file có sự kiện `knowledge.delivered` (lớp A); lượt tiếp theo nhận `delta` (thu hồi, đổi, mục bắt buộc mới) thay vì cả lịch sử; candidate dựng trên mục `must`/`fact` đã thu hồi hay đổi, file đã đọc đã đổi, hay đầu vào như vậy không được công bố hay kiểm như hiện hành: node chạy lại ở thế hệ mới trong ngân sách còn lại (tối đa 2 lần) hoặc bị giữ `knowledge_changed`; nhánh độc lập chạy tiếp. Lệnh chỉ đọc `onecrew wiki consumers --plan P`. Hướng dẫn: `docs/v24/HUONG-DAN-CONTEXT.vi.md`.

## v2.3.0.dev10 (31/10/2026) — beta 2.3 sau review Codex trên dev9

**Bản beta (prerelease), chưa nghiệm thu, chưa được Codex review lại; không phải bản ổn định `2.3.0`.** Kết quả, giới hạn và lệnh thử: `docs/v23/BAO-CAO-2.3-DEV10-2026-10-31.vi.md`.

So với beta `2.3.0.dev9`:
- **P1:** một file đổi thành hard link hay một thư mục đổi thành junction giữa lúc OneCrew kiểm và lúc đọc không còn lọt vào kho Git, kho snapshot, cây bàn giao hay trang wiki. Git không tự duyệt cây làm việc khi tính danh tính nữa: mỗi file được mở, xét trên handle và giữ mở trong lúc git đọc.
- **P2:** gate tách đạt, hỏng, bỏ qua, expected failure và unexpected success; expected failure không bao giờ được tính là đạt (chỉ được chấp nhận khi testcase khai rõ). Ngoại lệ U1 hẹp `U1-20261031-V23-GATECOUNT-1..3` theo quyền chủ sở hữu 31/10.
- Báo cáo dev9 đính chính nguồn thực thi của gate (source trên snapshot; 22/217 lượt có ghi nhận dùng wheel) và số test B2 (13).

## v2.3.0.dev9 (30/10/2026) — bản beta 2.3

**Bản beta (prerelease), chưa nghiệm thu, chưa được Codex review lại; không phải bản ổn định `2.3.0`.** Dùng trên bản sao project và sổ riêng. Gate 2.2 đầy đủ chạy trên đúng snapshot của gói; kết quả, giới hạn và lệnh thử: `docs/v23/BAO-CAO-2.3-DEV9-2026-10-30.vi.md`.

So với alpha `2.3.0.dev8`:
- **B2:** các lệnh chỉ xem trạng thái (`plan show`, báo cáo, so evidence, handoff) không còn băm nội dung tên có hard link hay nằm sau junction vào kho object của repo; chỗ đó là marker từ dữ liệu stat, nên artifact đổi vẫn thấy đổi. Sparse checkout không mở lại đường đọc này.
- Ảnh chụp phạm vi node chỉ lưu byte khi hai lần đọc khớp nhau (một thư mục thành junction giữa hai lần không để lại gì trong sổ).

## v2.3.0.dev8 (30/10/2026) — bản alpha 2.3

**Bản alpha (prerelease), chưa nghiệm thu, chưa được Codex review lại; gate 2.2 đầy đủ chưa chạy trên snapshot này.** Dùng trên bản sao project và sổ riêng. Hồ sơ alpha: `docs/v23/ALPHA-2.3.0.dev8.vi.md` (bước thử, kết quả mong đợi, giới hạn, danh sách blocker A/B/C, phần còn lại cho beta).

So với `2.3.0.dev7` (không bàn giao):
- **Không đọc file có tên khác trên đĩa (AL-01):** ảnh chụp phạm vi node cho worker (và định danh thư mục không Git) từ chối file có hard link, vì tên kia có thể là `.env`, thư mục home hay sổ; trước đây nội dung đó vào snapshot và prompt của worker. Node không chạy, lý do nêu tên file.
- **Trình đọc wiki không đi theo link (AL-02):** trang là hard link hay symlink không được đọc, junction trong wiki không được đi vào, thư mục wiki là link không được đọc; mỗi tên được nêu trong `problems` của `wiki pages`.
- **Script thử một lệnh có luồng alpha:** `verify/thu-goi.ps1` chạy thêm `verify/alpha_flow.py` (init và wiki, tri thức cho task, kết quả đã kiểm thành tri thức, root mới dùng lại, guard hard link) và để lại `feedback-alpha.zip` để gửi lại.
- Race `.onecrew` của index tạm khi tính artifact (có từ 2.2) đã sửa (`git rm --cached -f`).

## v2.3.0.dev7 (30/10/2026, không bàn giao: thay bằng 2.3.0.dev8) — bản thử 2.3: wiki của project, tri thức có bằng chứng, dọn và tiếp quản

**Bản thử (prerelease), chưa nghiệm thu, chưa được Codex review lại.** Dùng trên bản sao project và sổ riêng. Chưa có nghiệm thu của chủ sở hữu, pilot thật và provider thật đầy đủ, nên đây không phải bản ổn định `2.3.0`. Bản này dựng trên beta 2.2 (`2.2.0.dev18`). Các bản 2.2.0.dev4…dev19 không có mục ở đây; ghi chú của chúng nằm trong báo cáo và gói bàn giao từng bản.

Người dùng có gì:
- **Wiki khi init (2.3-A1, WI-01…05):** `onecrew init` tạo khung wiki `docs/wiki/` (`README.md`, `project.md`, `lessons.md`), hoặc dùng lại wiki đã có hay thư mục `wiki.paths`. Chạy lại không đổi byte nào. Init không ghi đè, không ghi ra ngoài repo hay qua link/junction. `config.json` hỏng thì init dừng và không ghi gì (bản trước ghi đè nó). Project đã init bằng 2.2: init lại giữ sổ, config, plan, ngân sách và hook. Hướng dẫn: `docs/HUONG-DAN-WIKI.vi.md` §0.
- **Đọc và giao tri thức (2.3-A1):** worker của engine nhận gói tri thức có nguồn từ wiki và sổ, theo quyền đọc của node, độ liên quan và trần. Mục bắt buộc không bị cắt âm thầm. Worker đọc tiếp bằng con trỏ. Receipt niêm phong đúng gói đã giao. Lệnh: `onecrew wiki show|read|pages`.
- **Ghi tri thức có bằng chứng và dùng lại (2.3-A2):** điều check của node chứng minh được thì được ghi cho project. Root mới, process mới dùng lại. Sửa, thay thế, thu hồi, lưu trữ có hiệu lực ở lần truy xuất sau. Cập nhật đồng thời không mất bản nào. Chủ thể tri thức thuộc project đã ghi: hai project cùng `--key` là hai chủ thể. Lệnh: `onecrew wiki record|withdraw|archive|summarize|export|history`.
- **Dọn và tiếp quản (2.3-B):** controller `engine step` chết thì `onecrew executor recover` xác nhận đã dọn trước. Bước sau giữ node, chạy lại đúng một lần trong ngân sách cũ.
- **Hook và plan lint** (sửa của beta R15 B1, B2, B4, B6, như `2.2.0.dev19`): `Remove-Item Env:X -ErrorAction SilentlyContinue` không bị coi là ghi file; `<`, `>`, `|` trong chuỗi có dấu nháy không bị đọc là chuyển hướng; `plan lint` nói rõ `budget.max_calls` không được đếm cho phiên AI dưới hook; hook Stop nhắc một lần khi mốc chờ chủ sở hữu.
- **Sửa lỗi:**
  - các finding Codex review dev2 (P2-01…03), dev3 (bản ghi general không áp dụng), dev5 (P2-A script thử, P2-B khóa tri thức giữa project, P2-C `.env.example`, P2-D `[S1][S2]`);
  - verifier: mẫu `ids` có neo hay cờ; với `(?i)` hai id chỉ khác chữ hoa/thường là một id; kiểm `ids` không thấy id nào thì không đạt; tên 8.3 bị từ chối ngay lúc đề xuất; thư mục không Git có `.env` định danh được; file bị cấm không bị đọc dưới tên khác (artifact Git có một tên là hard link hay đi qua junction thì lượt kiểm và `plan approve` dừng, nêu lý do, trước khi Git đọc nội dung); nguồn viết trần giữ dấu chấm đầu và `./x`, `../x` chỉ tính cạnh trang: trước đây nguồn thiếu ở thư mục cha có thể đạt nhờ file cùng tên ở gốc repo (lỗi có từ 2.2);
  - tri thức: yêu cầu đọc tiếp qua nâng cấp giao đúng chủ thể; mục 2.2 khóa `lesson-` không trùng lesson thật; `wiki history` không lộ mã project khác; thu hồi được mục ở trang ngoài ngân sách đọc.
- `onecrew --version`.

Thay đổi hành vi cần biết: kiểm `ids` không thấy id nào thì không đạt, kể cả với plan đã duyệt trước bản này (bỏ kiểm `ids` khỏi mốc hoặc thêm id); `plan approve` và verifier từ chối cây làm việc Git có hard link hay junction, kể cả repo cố ý giữ file trùng bằng hard link (tách thành bản sao rồi duyệt, kiểm lại).

Cài, thử, giới hạn và cách quay về 2.2: `docs/v23/BAO-CAO-2.3-DEV7-2026-10-30.vi.md` (§3.1, §4), `docs/v23/tools/limits-final.md`, `README.md` của gói.

## v2.2.0.dev3 (v22-trust-fixes: sửa các lỗi Codex tìm ở 8383446, không thêm tính năng)

- **Hook di động** (P0.1): không có `--project`, hook gom các plan áp dụng cho một lời gọi và chặn nếu **bất kỳ plan enforce nào chặn**, theo hai vai: **plan của phiên** (`CLAUDE_PROJECT_DIR`) xét cả lời gọi; **plan của repo khác mà lời gọi chạm tới** (repo chứa đường dẫn Edit/Write ghi — cwd không phải nơi tìm của Edit/Write —; với lệnh shell: repo chứa cwd và repo của mọi đường dẫn ghi đọc được) chỉ xét những gì lời gọi làm trong chính repo đó (đường dẫn ghi nằm trong repo ấy, cộng `bash_deny` và luật nhắc tên); plan `stopped_with_report` của nó chỉ từ chối lời gọi có ghi vào repo của nó. Mỗi nơi tìm chỉ lên tới gốc repo của nó. Plan chưa duyệt (accepted, proposed), ở chế độ log hay vắng mặt không bao giờ nới lệnh chặn của plan khác. Luật nhắc tên của hook xét từng đoạn của lệnh. (Bản dev3 đầu chỉ xét `CLAUDE_PROJECT_DIR`; bản thứ hai cho "plan tìm thấy đầu tiên thắng" rồi gom mọi plan xét cả lời gọi, nên plan của một repo anh em hay của checkout cha khóa nhầm một phiên worker.) Hệ quả có chủ ý: thư mục scratch hay worktree lồng nằm trong repo khác có plan enforce vẫn bị plan đó chặn. Luật nhắc tên chỉ khớp `.onecrew` (và `onecrew/plans`) khi đó là một thành phần đường dẫn, không phải đuôi của `11.OneCrew`. Khi phiên không có plan enforce của riêng nó, plan của repo chứa cwd từ chối cả đích ghi không giải được (`$PWD/x`), như 2.1. Giới hạn (bãi đỗ): phiên mở ở thư mục con của project mà AI ghi một `.git` giả trong thư mục con thì mất plan của project; khóa sổ đăng ký không nguyên tử tuyệt đối; chi phí tìm plan mỗi lần gọi hook chưa tối ưu; cách hook đọc lệnh shell là văn bản nên còn các ca: `cd x && …`, `Set-Location` hay `git -C` trong cùng lệnh (cwd đổi giữa lệnh), một junction tạo ngay trong cùng lệnh, lệnh con trong `$(...)`, dấu backtick, `Get-Content (...)` hay `where { }`, và ký tự thoát backtick của PowerShell. Mất `<project>/.onecrew/active-plan.json`, hay cả `.onecrew/` (mất `config.json`), mà bản sao state-root của chính project còn thì vẫn tìm thấy và vẫn chặn: sổ `hook-projects.json` (project → state-root, trong state-root mặc định, ngoài project) do **hook tự ghi mỗi khi đọc được `config.json`** và `onecrew init` cũng ghi; sổ nằm trong `permissions.deny` và danh sách đường dẫn được bảo vệ, ghi bằng khóa + file tạm đổi tên, và không xóa mục của ổ đĩa không gắn.
- **Reviewer** (P0.2, P0.3): cây reviewer = index thật + sửa đổi của file đã có trong index (file mới đã `git add` có trong diff); cây đó phải trùng artifact (so bằng danh sách đường dẫn của git): chỗ khác nhau — file chưa theo dõi không ignore, `git rm --cached`, `git add -f` file ignore chưa commit, assume-unchanged/skip-worktree, submodule chưa stage — làm mốc `inconclusive`, lý do nêu đường dẫn và các nguyên nhân (`not_shown` trong biên nhận); artifact lấy trước, cây chụp một lần, diff cắt từ đúng cây đó (biên nhận có `base_tracked` và `tracked_tree`); thay đổi trong lúc review → `inconclusive`; artifact không dựng được → biên nhận `inconclusive` có lý do, không làm `verdict run` lỗi. Diff cắt với `--ignore-submodules=none` (cấu hình `ignore=all` không giấu một submodule đổi commit, và nó không bao giờ là thay đổi trung lập), `--submodule=short` (`diff.submodule=log` không làm mất dòng tiêu đề), `--no-renames`, tiền tố cố định; mỗi đường dẫn đổi phải có đúng dòng `diff --git a/<path> b/<path>` (so cả dòng, theo cách git viết tên có ký tự đặc biệt). Đường dẫn git chỉ hiện `Binary files differ`: file **nhị phân thật** — MỌI bản đang có (cũ và mới) có byte NUL và không bản nào bắt đầu bằng BOM UTF-16/32 (ảnh, jar) — đã được diff nêu tên và **không** chặn pass; mọi trường hợp khác (chữ bị `-diff`, diff driver binary hay `core.bigFileThreshold` giữ ra khỏi diff; nhị phân bị thay bằng script; chữ bị chèn NUL; chữ UTF-16/32) → `inconclusive` kèm tên. Giới hạn: phép thử là byte NUL nên file chữ chỉ có NUL (không BOM, một bản) bị coi là nhị phân. Các lệnh git liệt kê đường dẫn chạy ở gốc repo (`diff.relative=true` không giấu file khi chạy từ thư mục con).
- **Trung lập** (P0.4): bỏ danh sách mặc định (`NEUTRAL_DEFAULT`); chỉ `scope.neutral` hợp đồng tự khai mới trung lập, và một submodule (gitlink) đổi commit không bao giờ là thay đổi trung lập, kể cả khi đường dẫn của nó nằm trong `scope.neutral`. Đổi hành vi so với 2.2.0.dev2: commit chỉ sửa `docs/**`, `*.md`, `CHANGELOG*` nay chạy lại mốc `command` nếu hợp đồng không khai.
- **Kế thừa** (P0.6): chữ ký gồm tiêu đề, verifier, `covers` và toàn văn từng output mốc phủ (sửa chữ output không phủ vẫn giữ pass); mốc `reviewer` kiểm lại luật độc lập cho revision mới. Giới hạn còn lại (bãi đỗ): output được nhận biết bằng vị trí (`O<n>`), nên chèn một output lên đầu đổi chữ của mọi `O<n>` sau nó và các mốc phủ chúng chạy lại; chưa phân biệt đổi chữ với đổi nghĩa.
- **Report** (P0.5): `plan report` dùng cùng view mốc với `plan show` và in đúng trạng thái đó (mốc `stale` hiện `cũ`, mốc kế thừa hiện `pass (kế thừa từ bản N)`, kể cả dòng kết luận), không in kết quả verdict cuối; ghi chú reviewer của lần pass được kế thừa có trong report. Plan đã nghiệm thu được đọc **từ bản ghi `plan.accepted`** (verdict ghi sau cùng của mỗi `receipts`), không tính lại bằng luật mới và **không có chữ `kế thừa`/`trung lập`/`stale`** (cái đã mang pass qua nằm trong `carried` của sự kiện), nên một plan đã nghiệm thu bằng 2.1 hay luật cũ vẫn đọc đúng như lúc nghiệm thu và report của nó **không đổi byte**. Ngoại lệ duy nhất: plan đã nghiệm thu bằng bản dev2 nhờ verdict kế thừa — report cũ ghi sai "chưa có verdict" cho mốc đó, nay hiện pass mà nó được nghiệm thu bằng. `accept` từ chối artifact toàn số 0. `plan digest` không đổi.
- **UTF-8** (P0.7): mọi lệnh hook ép stdout/stderr UTF-8 (module và `onecrew hook <verb>`); `init`/`merge_settings` chỉ thay handler do OneCrew cài, giữ handler của công cụ khác có nhắc tên module.
- **`init` nhận handler của mình theo cấu trúc** (sau review thứ năm và thứ sáu): `is_ours` không còn tìm chuỗi `from onecrew.v2.hook_cli import main` + `hook check` trong cả dòng lệnh (một `echo` hay `audit-tool python -c "<mã OneCrew>" hook check` bị `merge_settings` xóa nhầm). Nay tách dòng lệnh như shell (dấu nháy kép/đơn gom từ, `\"` trong nháy kép là một nháy, `\` còn lại là ký tự thường như trong đường dẫn Windows; chương trình lấy tên file sau khi bỏ nháy) và chỉ nhận các dạng OneCrew tự sinh: `onecrew[.exe|.cmd] hook <verb>` (chuỗi lệnh hay `args`), và `python [-u|-B|-E|-I|-s|-S] [-X <x>|-X<x>] -c "<đúng mã checkout>" [--project P] [--state-root S] hook <verb>` (mã sau `-c` phải khớp từng chữ với mã `hook install --print` sinh, 2.1 và 2.2; cả dạng `-X utf8` và `-Xutf8` của verify-kit, dạng cũ có `--project`/`--state-root`, đường dẫn python có dấu cách); mỗi tùy chọn tối đa một lần. Ở dạng chuỗi lệnh (không có `args`, nên một shell đọc nó), từ nào có `;` `&` `|` `<` `>` `$` hay backtick, hoặc dòng có xuống dòng, thì không phải của ta (`--project D:/p;audit-tool hook check`, `--project "$(audit-tool --log)"`); riêng từ mã sau `-c`, vốn có `;` và `(`, chỉ bị từ chối khi có `$` hay backtick. Không nhận: `echo`, công cụ audit/wrapper đứng trước, mã có thêm gì, verb lạ, tham số thừa hay lặp, handler chỉ nhắc tên module, handler khác trong cùng entry. Giới hạn: dạng lệnh OneCrew sinh ở bản sau phải được thêm vào `is_ours` (trước đó handler ấy được giữ, không bị xóa nhầm). `onecrew doctor` nay tìm chương trình của handler dạng chuỗi lệnh (từ đầu của dòng), không coi cả dòng là đường dẫn file (trước đó báo `hook_stale`).
- **Luật nhắc tên `.onecrew`** (sau review thứ năm và thứ sáu): `.onecrew` được tính là nhắc tới khi sau nó (và sau các dấu chấm cuối) KHÔNG có chữ, số, `_` hay `-`: nên `.onecrew.` và `.onecrew..` (Windows bỏ dấu chấm cuối), `.onecrew{,.bak}`, `.onecrew*`, `.onecrew,x`, `.onecrew)`, `.onecrew::$INDEX_ALLOCATION` đều là thư mục được bảo vệ, còn `.onecrew.bak`, `.onecrew-old`, `.onecrew_old`, `.onecrew.bak.`, `11.OneCrew/x` vẫn là tên khác. Phần miễn trừ `.onecrew/scratch/` không còn là `replace` mù: một đường dẫn `.onecrew/…` chỉ được miễn khi đọc được theo CẢ HAI cách — từ shell (tới khoảng trắng, ngoặc, `;`, `&`, `|`, `<`, `>`, nháy) và chuỗi dài nhất có thể (tới nháy hoặc backtick kế tiếp, hay hết đoạn lệnh; một đường dẫn trong chuỗi có thể chứa khoảng trắng, ngoặc và `;`) — mà vẫn nằm dưới `.onecrew/scratch/` theo từng thành phần, sau khi đổi `\` thành `/`, bỏ khoảng trắng và dấu chấm cuối của mỗi thành phần như Windows (một thành phần chỉ toàn dấu chấm là `.`/`..`) và gấp `..` như `posixpath.normpath`. Vì vậy `.onecrew/scratch/../config.json`, `.onecrew\scratch\..\config.json`, `.onecrew/scratch/a/../../config.json`, `.onecrew/scratchy/..`, `.onecrew/scratch /..`, `.onecrew/scratch/a(/../../config.json`, `.onecrew/scratch/a;/../../config.json` bị chặn, còn `.onecrew/scratch/x`, `.onecrew/scratch/a/../b`, đường dẫn scratch có khoảng trắng hay ngoặc mà không thoát ra, `pytest -o cache_dir=.onecrew/scratch/cache` vẫn qua. Chỉ từ chứa đường dẫn đó được cắt khỏi văn bản, nên một tên được bảo vệ khác đứng cạnh (`cp .onecrew/scratch/x policy.json`) vẫn bị bắt. Hệ quả: `.onecrew/scratch,out` (thư mục `scratch,out`, không phải scratch) bị chặn, và một đường dẫn scratch trong chuỗi không nháy, theo sau bởi một chuỗi khác mà gấp `..` lên khỏi scratch, có thể bị chặn thừa (đó là hai ca chặn thừa đã biết). Ca bỏ sót còn lại là giới hạn (cách hook đọc lệnh shell là văn bản, không chạy nó): đường dẫn tính lúc chạy (`'\x2e\x2e'`, `os.path.join('.onecrew/scratch/', '..', 'config.json')`, `'.one' + 'crew'`) và tên ngắn 8.3 không thấy được.
- **Mã cây** (D3): mã cây đọc từ biên nhận/sổ phải là hex 40/64 và đứng sau `--end-of-options`; plan không có cây tracked-only dùng được → biên nhận `inconclusive` có lý do, không làm `verdict run` lỗi.
- Tests: `tests/test_v2_trust_fixes.py` (mỗi lỗi có test thất bại trên mã có lỗi, `8383446` hoặc bản dev3 đầu `38e1703`; vài test bảo vệ hành vi không được đổi xanh cả trên mã cũ). Bốn test của `tests/test_v3_verify_cost.py` đổi kỳ vọng theo D4/D5 (`test_the_default_neutral_paths_are_read_not_written`, `test_neutral_globs_do_not_cross_a_slash_except_double_star`, `test_an_untracked_file_is_never_in_the_diff_and_verdict_diff_makes_no_call_and_writes_nothing`, `test_the_same_after_a_pass_the_pass_remembers_the_tracked_tree_not_the_untracked_files`); hai kiểm version đổi sang `2.2.0.dev3`. `docs/v2-verify-cost.vi.md`.

## v2.2.0.dev2 (đợt 1: kiểm rẻ hơn, giữ sáu bất biến)

- Verdict được **kế thừa** sang revision mới đã duyệt khi mốc (tiêu đề + verifier) byte-giống và artifact giống, hoặc (mốc `command`) chỉ khác ở `scope.neutral`; `plan show` có `carried_from`, `neutral_diff`, `stale`; `verdict run` kiểm thứ tự và "đã đạt" trước khi chạy. Không thêm sự kiện/bảng. `docs/v2-verify-cost.vi.md`.
- `scope.neutral` (mặc định đọc là `docs/**`, `*.md`, `CHANGELOG*`, không ghi vào hợp đồng); `accept` nhận verdict kế thừa qua khác biệt trung lập và ghi `carried`.
- Reviewer chỉ đọc file có theo dõi: diff giữa hai cây tracked-only ghi sẵn trong sổ (`base_tracked` ở `plan.approved` đầu tiên, `tracked_tree` ở biên nhận reviewer; cơ sở = lần pass gần nhất của chính mốc đó với cùng cấu hình, chưa có thì `base_tracked`; thiếu cả hai thì lỗi rõ, không có đường dự phòng); `verdict diff --plan P --milestone M`, `verdict artifact --plan P`. `owner accept --artifact-sha` chỉ nhận mã hex 40/64 và git nhận mã sau `--end-of-options`.
- `plan lint`: `criterion_literal_present`, `criterion_vs_non_goal` (cảnh báo), `criterion_no_fail_clause` (từ chối), `--ack-criteria`; `unknowns_missing` + `understanding.no_unknowns_because` ở lint và approve. `examples/contract-template.json`.
- `plan report`: mục "Reviewer ghi chú ngoài tiêu chí".
- Tests: `tests/test_v3_verify_cost.py`. Hai assert cũ đổi theo luật mới (nêu ở đây để không lẫn): `test_a_verdict_does_not_survive_an_amendment` nay đổi chính mốc M1 (mốc không đổi thì kế thừa); `test_a_diff_over_the_cap_is_not_reviewed_in_part` nay commit file lớn (file chưa theo dõi không vào diff); hai kiểm version đổi sang `2.2.0.dev2`.

## v2.2.0.dev1 (G2: cài xong là có sổ, hook và lệnh chủ sở hữu)

- `onecrew init [--state-root P] [--shared] [--yes]`: tạo sổ, `plans/owner-rules.md` (mẫu trong wheel), `.onecrew/config.json`, và gộp hook vào `.claude/settings.local.json` (`--shared`: `settings.json`) theo khóa; có `.bak`, hỏi y/N, chạy lần hai không đổi byte nào. Kiểm Claude CLI (tìm thấy + đã đăng nhập), không tự đăng nhập; thiếu thì vẫn ghi và exit 1.
- Hook do init ghi dùng chính file `onecrew` đã cài (`onecrew hook <verb>`), không ghi đường dẫn python, repo hay `--project/--state-root`; hook lấy project từ `CLAUDE_PROJECT_DIR` và sổ từ `.onecrew/config.json`. `permissions.deny` thêm `owner approve|accept|enforce|record`. `hook install --print` (checkout) giữ dạng cũ, dùng chung danh sách deny.
- `onecrew doctor`: một dòng PASS/WARN/FAIL cho Python, git, Claude CLI, đăng nhập, sổ, config.json, hook, plan đang mở; exit 1 khi có FAIL.
- `onecrew owner approve|accept|enforce|record`: thay bốn script `scripts/owner/*.ps1`; cố định `--by owner`, bị từ chối trong phiên AI như các động từ cũ.
- Ba lệnh mới nói tiếng Anh, `ONECREW_LANG=vi` đổi sang tiếng Việt (`onecrew/v2/messages.py`); output cũ không đổi. `docs/README.en.md`.
- Mẫu quy tắc `owner-rules.vi.md` + `owner-rules.en.md` là package data của wheel (`onecrew/templates`); `plan rules init` đọc từ đó (mặc định bản vi như trước, `ONECREW_LANG=en` cho bản en). Lệnh `plan`/`verdict`/`owner` không có `--state-root` thì đọc `.onecrew/config.json` của project.
- `tests/test_g2_install.py`.

## v2.2.0.dev0 (G1: lõi v2 cài được bằng pip)

- Wheel chỉ gồm lõi + `onecrew.v2` + `onecrew.v2.verifiers` (danh sách `py-modules` trong `pyproject.toml`); lệnh `onecrew` của wheel là router v2 (`plan`, `verdict`, `hook`), `onecrew_cli.py` ở checkout vẫn là router đầy đủ v1 + v2. Chi tiết: `docs/v2-core.vi.md`.
- Tách lõi khỏi v1 bằng cách dời phần dùng chung (một nguồn; v1 import lại): `budget_core` (đọc ngân sách), `independence`, `task_intake` (`submit` của task neo, `outcomes`, `recommend`), `onecrew/v2/changes.py` → `onecrew/solution_changes.py`. Sổ cái, loại và payload sự kiện không đổi; sổ cũ đọc y nguyên.
- Tìm Claude CLI theo hệ điều hành (PATH, rồi `~/.local/bin`, npm global...), lỗi nêu mọi nơi đã tìm; model mặc định (Opus 5.5) ở một module (`onecrew/v2/claude_cli.py`), ghi đè bằng `ONECREW_DEFAULT_MODEL`.
- `tests/test_g1_core.py`: closure import, tìm CLI (posix/nt giả lập), metadata đóng gói, model mặc định.
- Không còn trong wheel: `onecrew-entry-mcp` (chạy từ checkout).

## v2.1.0 (20/10/2026) có gì

v2 = **hợp đồng công việc cho AI**: AI chỉ chạy trong một hợp đồng đã được chủ sở hữu duyệt. Sáu bất biến cứng: không có hợp đồng đã duyệt thì không chạy; ngoài phạm vi thì bị chặn; hết ngân sách thì dừng; mốc chưa có verdict thì không qua; tác giả không tự duyệt việc của mình; chỉ con người mới nghiệm thu.

Phần lõi v2 (lát L1–L2, item 3, item 4):
- Sổ cái (ledger) ghi biên lai và verdict cho từng mốc (L1).
- Hook cho Claude Code: PreToolUse, UserPromptSubmit, Stop; `hook install --print` in cấu hình (L2).
- Verifier `command`: chạy lệnh kiểm trên checkout sạch (L1).
- Verifier `reviewer`: model độc lập duyệt diff theo 3 tiêu chí (item 3).
- Mốc `owner-manual`: chủ sở hữu tự đọc và nghiệm thu (L1).
- `plan report` (kết luận tiếng Việt 4 dòng + 7 mục) và `plan digest` (item 4).

v2.1 bổ sung:
- Job 9: trường `origin`, `decisions`, `items[].source`, trường trình bày; cổng `approve` chặt khi có `<state-root>/plans/owner-rules.md`; `plan advise` (cố vấn Opus, 3 câu hỏi cố định so với file quy tắc; bắt buộc khi `decisions` không rỗng hoặc cỡ M/L); `plan rules init|show`.
- Job 11a: `plan lint`; verifier `command` fail-closed (đầu ra rỗng, chạy nhanh mà im lặng, ký tự điều khiển, thiếu file thực thi → `inconclusive`); hook Stop nhả khi có biên lai chưa verdict hoặc câu hỏi chủ sở hữu đang mở; `amend` sau khi duyệt chỉ đóng băng lại các mốc bị đổi.

Bằng chứng: 14 job thật trong `state-v2-real` (11 đã nghiệm thu), khoảng 290 test.

## Giới hạn đã biết

- Hook Stop chỉ thấy biên lai sau khi lệnh chạy xong; cần sự kiện "bắt đầu chạy" — **dự kiến 11b**.
- `contract.validate` vẫn nhận ký tự điều khiển trong `argv`; chỉ `plan lint` và verifier bắt được.
- Mốc `command` im lặng luôn `inconclusive` dù đạt: lệnh kiểm phải in kết quả.
- Verifier `command` của Flutter không giải được path dependency anh em trên checkout sạch; chạy kiểm trong worktree (như `run_flutter_checks.py`).
- Tỉ lệ bắt lỗi của cố vấn chưa được đo.
- Quy tắc R1 trong `examples/owner-rules.vi.md` ghi sai ("debug cho chạy thử"); đúng: build debug khi đang phát triển, chỉ release khi đã xong, test đạt và chủ sở hữu đã thử trên thiết bị — **dự kiến sửa ở 11b**.
- Hook chỉ đọc chữ của lệnh; script Python dựng lệnh bằng ghép chuỗi vẫn qua lớp hook (xem `docs/v2-parking-lot.vi.md`).
- Reviewer: mỗi lần gọi tốn khoảng 9k token cache; diff quá 120 KB không được review (`inconclusive`); chưa kiểm `evidence.file` có nằm trong diff.
- `plan report` chưa đếm số lệnh/token, chưa có HTML.
- Một số test v1 đỏ sẵn có (ví dụ `test_sandbox_gate` khi đường dẫn worktree dài); không do v2.

## Cách chạy

CLI (từ thư mục repo):

```
<python> -X utf8 onecrew_cli.py --project <repo> --state-root <state-root> plan|verdict|hook ...
```

- Hook: `hook install --print` in cấu hình, dán vào `.claude/settings.json` của project.
- Chạy verifier: `verdict run --plan <tên> --milestone <Mx>`.
- Báo cáo: `plan report`, `plan digest`.
- Các động từ của chủ sở hữu (`approve`, `accept`, `enforce`, `verdict record --by owner`) chỉ gõ từ terminal của chính chủ sở hữu, không từ phiên AI.
- Sổ cái và hợp đồng nằm trong `<state-root>` (`ledger.sqlite3`, `plans/`, `policy.json`); `.onecrew/active-plan.json` trong project là bản xuất để hook đọc.
