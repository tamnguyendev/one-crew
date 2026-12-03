<a id="bắt-đầu-lại-onecrew-250dev31-phiên-mới--đổi-tài-khoản--đổi-máy"></a>

# Resuming work with OneCrew 2.5.0.dev31 after changing sessions, accounts or machines

<a id="1-onecrew-là-gì"></a>

## 1. What is OneCrew?
OneCrew gives the AI a work contract called a plan. The owner approves it, each milestone requires an independent verdict, and only a human can accept the result. Six invariants apply.
1. Work starts only after contract approval. 2. OneCrew blocks out-of-scope work. 3. Work stops when the budget runs out. 4. A milestone requires a verdict to pass. 5. Authors cannot approve their own work. 6. Only a human can accept the final result.

For the features and limits of each release, see the [changelog](CHANGELOG.en.md) and [GitHub release notes](https://github.com/tamnguyendev/one-crew/releases). See [Known issues](obs2/su-dung/LOI-DA-BIET.en.md) for limitations. For the design, see [Step 0](v2-step0.en.md), [reviewers](v2-reviewer.en.md), [advisors](v2-advisor.en.md), [hooks](v2-l2-hooks.en.md) and [reports](v2-report.en.md).

<a id="2-chương-trình-sổ-và-hook-nằm-đâu-máy-này"></a>

## 2. Where this machine stores the runtime, ledgers and hooks
- **Runtime.** `D:\OneCrewRuns\runtime-dev31\Scripts\onecrew.exe` is a Python 3.13 virtual environment with the released 2.5.0.dev31 wheel (tag `v2.5.0.dev31`). The user hook runs this executable. Removing or modifying the environment can break the hook and block every command in every Claude session on this machine. `D:\OneCrewRuns\runtime-dev30` holds version 2.5.0.dev30 for rollback and for projects whose hooks still use it.
- **Production ledger.** `D:\TamNT\Workspace\11.OneCrew\state-v2-real` contains `ledger.sqlite3` (the ledger), `plans` (contracts and `owner-rules.md`) and `snapshots\blobs` (receipts). Production projects including SRM, cts-port and PhòngKhám use this ledger. Each project hook runs its own runtime. Upgrading that runtime is a separate task.
- **OneCrew development ledger.** `D:\OneCrewRuns\onecrew-development\state` holds contracts for changes to OneCrew itself. When using this ledger, set `LOCALAPPDATA=D:\OneCrewRuns\onecrew-development\machine\local` and `APPDATA=D:\OneCrewRuns\onecrew-development\machine\roaming` to keep its registry separate from the production registry.
- **Project files.** `.onecrew/config.json` identifies the ledger, `.onecrew/active-plan.json` contains the active plan export read by the hook, and `.claude/settings.local.json` defines the project hook. `onecrew init` writes these files. Git ignores them.
- **User hook** (installed 18/11/2026 with dev30, switched to dev31 on 19/11/2026): `~\.claude\settings.json` has a PreToolUse hook pointing to the runtime above, installed via `hook user install`. All Claude Code sessions on the machine, including subagents and sessions opened outside the project, are subject to the destination project's plan when writing to a project under enforce. Check status: `hook user status`. Revert hook to dev30: admin runs `D:\OneCrewRuns\trien-khai-31\quay-ve-dev30.ps1`. Remove entirely: admin runs `D:\OneCrewRuns\trien-khai-25\go-hook-nguoi-dung-dev30.ps1`.
- **Project registry.** `%LOCALAPPDATA%\OneCrew\hook-projects.json` maps projects to ledgers. The hook registers projects when it encounters `.onecrew/config.json`.

<a id="3-cách-chạy"></a>

## 3. Running OneCrew
```
D:\OneCrewRuns\runtime-dev31\Scripts\onecrew.exe --project <repo> --state-root <sổ> <nhóm> <lệnh> ...
```
- Attach a repo to the ledger: `onecrew init` (write `.onecrew/config.json`, project hook, wiki framework; ask before writing). Check the machine and repo: `onecrew doctor` (each line PASS/WARN/FAIL).
- Team: `plan` (`lint`, `propose`, `show`, `advise`, `amend`, `report`, `digest`), `verdict` (`run`, `artifact`, `status`), `owner` (verb of the owner, item 5), `hook` (`check`, `export`, `user`), `track` (`open`: page for tracking), `wiki`. See all: `onecrew --help` and `<nhóm> --help`.
- The reviewer and advisor use the Claude CLI (`claude.exe`) in headless mode. Sign in under the current account with `claude login`. Without this login, `verdict run` for reviewer milestones and `plan advise` fail.
- Check the status: `plan digest` (one line per plan), `plan report <tên>`, `track open`.

<a id="4-quy-trình-một-việc"></a>

## 4. Workflow for a single task
**Step 0** (ask once before drafting the contract. List all the points that are not clear and suggest possible solutions): (a) Does it meet the requirements? Should more or less than the agreed amount be paid to the owner? (b) What is the scope and scope of the file? (c) Is the testing environment realistic? (d) Where will the delivered product be located (within the repository; outside the repository, with a person responsible for coordination)? (e) What type of build is required during its lifecycle? (f) Can changes be made during the process? (Record it as `decisions`). (g) How does the owner evaluate the results?

**Steps:** Step 0 → Write the contract JSON, which includes `origin` (the exact words of the owner), `decisions`, `items[].source`. The details are presented in plain language. → `plan lint --file <json> --author <model id>` → `plan propose <tên> --file <json> --author <model id>` → `plan advise <tên>`. When `decisions` is not empty, or when it’s of size M/L, then there’s a message saying “Please approve”. → The owner runs `owner approve` + `owner enforce` (the script `.ps1` is prepared by the coordinator). The document is then saved and encrypted. → Work continues under the hook. → `verdict run --plan <tên> --milestone <Mx>` → `plan report` / `plan digest`. There’s another message saying “Please submit the final approval”. → The owner runs `owner record` (a manual process) and `owner accept`.

**Six rules for the owner** (Full file: `<sổ>\plans\owner-rules.md`; Template: `examples/owner-rules.vi.md`): R1 is only applicable when developing DEBUG. RELEASE refers to the step that occurs after testing is completed, and the owner tests the product on actual devices. R2 means that each task must be completed in two steps. R3 means that all products delivered must follow a contract of type v2. R4 means that the owner’s commands should be read in less than ~5 steps. The owner’s verbs must be outside of type v2, but they must still be logged. R5 means that any actions other than those specified in type v2 require the owner’s approval. R6 means that the interface functionality should not be “reviewed” until it has been tested on actual devices.

**Two messages only**, each message following five items: *Request / User will see / How you accept / Do not do / Risk*, plus "My decision that you did not request" and the advisor line. Answer choices must be complete sentences with consequences. Maximum 6 lines for the report.

For contracts with multiple milestones, refer to [Template for reporting dependent files and the unittest verification kit](../onecrew/templates/command-inputs.vi.md). When the commands have different targets, lint reminds the author to consider `inputs`. For paths outside of the repo in the command line, lint reminds to specify `env_inputs`. Two warnings remain for contracts and the lint’s exit code.

Regression milestone does not use a pre-stored list of red cases: a measurement in an error environment will allow real errors to slip through. The verification kit in the sample above accepts `--base <cây gốc>`: it runs the same test suite on the root tree in the same run, using the same interpreter. Red cases on both sides are printed by name and excluded; newly red or skipped cases fail; if the root tree cannot be measured or has more than 3 red cases, it fails with the message "baseline error". Lint warns when the verification kit script mentions a data file whose name contains `baseline`; the warning does not block. How to create the root tree, change thresholds, and set limits is in the "Baseline Red Cases" section of the sample.

Test the developing interface with `onecrew --project <dự-án-nguồn> --state-root <sổ-nguồn> track copy-view --clone <bản-clone-Git> --scratch <thư-mục-tạm>`. Use a separate clone and a pre-existing temp directory, both detached from the project and source ledger. The command captures the ledger rollback journal, displays the project work with the clone path, then opens the page on this machine. The page bears the label "Disabled relative to current build". Stop with Ctrl+C to clean up the copy. Use `--no-browser` to print only the URL. When new data is needed from the ledger, reopen the copy.

<a id="5-động-từ-chỉ-chủ-sở-hữu-được-gõ"></a>

## 5. Commands the owner runs personally

In the session AI, use `onecrew owner help approve` or `onecrew owner help accept` to read the syntax correctly, even when the shell tool is applying a command-line blocking rule.

The session is waiting for the results of `onecrew notifications follow-owner --plan P --revision N --host claude --session ID` to be executed on the correct project and ledger. There are ID sessions provided by Claude Code. When the moderator responds or records the results, the next hook in the session will report the information and issue the confirmation command along with the receipt. The moderator only needs to execute the initial command. After the contract is updated, the session will register the new version.

Open the **Claude Session → Command Results** to view the events that have been recorded, sent, confirmed, and processed. The final step requires a tool that can start the session after confirmation, along with an appropriate event `PostToolUse` from the background hook or observation hook. When the session is idle or the host does not support this functionality, the results are stored in a queue.

The **Minutes to Budget** field in `plan report` indicates the time span from the proposal stage until the final approval of the task. It also includes the number of minutes that are counted towards the budget after review. Any overlapping wait times are counted only once. Two tasks that run simultaneously can contribute to the total time of the task within the same minute.

When it is necessary to pin the original text before the advisor reads version 1, the master type `onecrew plan goal-pin <tên> --words "<mục tiêu>"` while version 1 is pending approval. The master can pin only once. This command does not approve version 1. With the old contract only quoted by the editor, the original text is now “unknown".

When revising the plan, the editor can add `--goal-source <số sự kiện>` to `plan amend` to refer back to the original text or to make a choice during the Claude session. The page, directions, and Claude session are marked “Recorded in Claude session (not verified yet)” and are accompanied by AI to ask if there is any need for verification. The text that has been recorded and the options chosen during the review are the main goals, not just requests for changes: `plan amend` rejects using these as sources for the changes. Since OneCrew has not yet verified the source of the text for any revisions, all revisions after version 1 still have the warning “Revision has no verified source”; the citation from the hook shows that the text was indeed used as a source. Texts sent from the printing mode (`claude -p`), SDK, or from the running schedule are marked “Text sent during Claude session” and cannot be used as sources for revisions. This label is based on how Claude Code reports itself when it starts up; it does not prove who wrote the text: the desktop app also reports the text as coming from itself (based on the schedule, sent during the Claude session). See the comparison with version 1 using `plan present <tên>` before reviewing.

Observation hooks installed via `hook user install --observe` carry a unique install-time key (OneCrew retains only the key hash). Without the key, `hook observe`, `hook sync` input line observation, and direct observation function calls produce no logs, and manually inserted lines into the wait box do not enter the ledger. That install also blocks Claude's Read tool from accessing the config file containing the key. The key only prevents accidental or clumsy line injection (11 patterns already tested by auditors). It cannot stop an AI intentionally bypassing it, as the AI runs under the same machine account. Known bypass methods: modifying the check directly within its Python process; redirecting `LOCALAPPDATA` to a folder (even within `.onecrew/scratch`) containing a fake key file and a copy of the project registration ledger; writing a script to clear `CLAUDE*` variables then calling the observation hook install function on its own config file to auto-generate a key; constructing a path to the config file at runtime to read the key; reading the key from the hook process command line; and user hooks ignoring the Read tool in sessions where the Read block rule does not exist. The limitation on harm is: all lines from the Claude session carry an "unverified" label, and no line from the Claude session can clear the "Unverified amendment" warning, approve, accept, or record a verdict. Pre-change hooks produce no logs, and lines they queued do not enter the ledger: `doctor` reports this, and the owner must re-run `hook user install --observe`. The AI session cannot install the observation hook.

In enforce mode, Claude invokes the observation hook through its hook configuration. When Bash or PowerShell calls a temporary script outside the project, the verifier may reject it because the script could change before execution. `owner approve`, `owner accept`, `owner enforce`, `owner record`, `owner answer`, together with `hook mode` and `hook user`. Session AI is rejected. CLI recognizes an AI session using `CLAUDE_CODE_CHILD_SESSION`, processes started by the verifier or the OneCrew precondition command through `ONECREW_VERIFIER`, and processes declaring `ONECREW_ACTOR` other than `user|owner`. This is a soft control. See LOI-DA-BIET. Invariants 5–6 apply. A contract author cannot approve their own contract, and AI cannot accept its own work.
- The owner types in the terminal. Add `--human` to make it readable. `--human` sometimes reports “No result confirmed” even though the ledger has recorded the information. Read `plan show` again before running again.
- It’s a short script for four verbs. In `scripts/owner/`, there are the following actions: `approve.ps1` (verification), `enforce.ps1` (monitoring or simply recording), `record.ps1` (manual recording with a file for the approval process), and `accept.ps1` (reviewing the results on the verified artifacts). Each script calls `onecrew owner …` of the runtime dev30. By default, the database is set to the actual database, and the project directory is used as the target directory (`-Project`, `-StateRoot`, `-OneCrew` for switching purposes). `-MachineDir D:\OneCrewRuns\onecrew-development\machine` is used for the development database. Then, the script reads the database again and reports whether it’s successful or not. In the AI phase, the script stops without recording anything. There are instructions and examples at the beginning of each script. For each task, the coordinator can still create a separate script for each task, with a copy and SHA-256 hash being generated for each script.

<a id="6-phát-triển-chính-onecrew"></a>

## 6. Developing OneCrew itself

In the correct project and active ledger, run `onecrew track open --plan RM1` to open work RM1. Save this command for use after the page auto-exits. If using a separate ledger, keep `--project` and `--state-root` before `track`. Add `--port 8765` to reserve a gate for bookmarking. With `--no-browser`, the `task_url` field points to the work, and `url` points to the page header. The command opens only the local viewer.

When the engine is waiting for the declared resources, its position in the queue is associated with the corresponding ledger. It also tracks the steps involved in the process. You can open the shared resources or run `python -m onecrew.resource_lease status` to see who holds and who is waiting. If a task loses contact, the Supervisor will record the confirmation that the process has stopped through `Control.finish`, ensuring that the attempt and generation are correct. `python -m onecrew.resource_lease reconcile` checks the ledger and transfers tasks when there is evidence available. Re-running the process maintains the results that have been recorded.
- Workplace: worktree `D:\TamNT\Workspace\11.OneCrew\wf-dev30` (branch `claude/dev30`, separated from `main` = 2.5.0.dev30; `main` is currently 2.5.0.dev31). It has been `onecrew init` into the development log. The project hook for worktree runs runtime dev30; the user hook runs runtime dev31. Neither of these hooks is currently running the code that needs to be modified.
- The folder `D:\TamNT\Workspace\11.OneCrew\onecrew` contains the branch `main`. The old worktrees have been deleted on date 18/11/2026; their changes are stored in `D:\OneCrewRuns\luu-tru-worktree-20261118`.
- Release: Commit to release the version, build the wheel once, and run the script for release (push, tag, prerelease); AI does not push or tag.
- What is currently being waited for: `pkill`/`killall` and `perl -i` are blocked in the hook; steps 3–5 of `docs/GETTING-STARTED.en.md` are being run again on dev31; the rest of #55 and #32 (see notes for dev31); 23/11/2026 has been closed (not planned); #36, #41, and 12 other issues on the roadmap are also being processed; see #54 for details.

<a id="7-đổi-tài-khoản--đổi-máy-chép-gì"></a>

## 7. What to copy when changing accounts or machines
- There are two types of records: the actual records `D:\TamNT\Workspace\11.OneCrew\state-v2-real`, and the development records `D:\OneCrewRuns\onecrew-development\state`. Losing either of these records means losing all the historical data, contracts, and invoices.
- **Source code:** clone `https://github.com/tamnguyendev/one-crew` (branch `main`, tag `v2.5.0.dev31`). **Shared Wiki:** `D:\TamNT\Workspace\11.OneCrew\outputs\onecrew-as-qc\wiki`.
- **Claude’s Memory:** It’s a memory directory for the project, located at `~\.claude\projects\`.
- New machine: Download the wheel from the release page, check SHA256 with `SHA256SUMS`, create envs and install the wheel; run `claude login`; `onecrew init` for each project; `hook user install` if you want to hook up users. The path to the old machine is in the approved plan, and `active-plan.json` (fields `project`, `state_root`). Therefore, change the path so that the owner can review the approved plan again.
- The new meeting with Claude: read `CLAUDE.md` at the beginning of the repo, and then `plan digest`.

<a id="8-gắn-phiên-điều-phối-plan-thường-trực-standing-và-nhắc-lời-giao-việc"></a>

## 8. Setting up a coordinator session with a standing plan and delegation reminders

There is a file from version GSDP-A (#63 times). The runtime version has not been released yet.
- **Standing plan:** The contract states `"standing": true`.
  - The deadline is the time of final review + `budget.time` minutes (up to 28800 minutes, which is 20 days). The process of issuing a verdict, `hook export`, `owner enforce`, and opening a session does not have a specific deadline; only the final review has a deadline.
  - Stop does not block or record any violation logs.`violations.jsonl`) Each round. The tracking section still shows one line. `parent_stop` Each entry/transaction `.onecrew/background.jsonl`, just like with every meeting.
  - The edits and commands are still considered as normal plans. Once the deadline in the blocking mode is reached, all edits and commands from that session are blocked until the owner reviews them again.
  - The plan usually has a deadline of 24 hours, and the stop limit is the same as before. `budget.time` is also the time limit for the job under the plan: two tasks share the same number.
  - `owner approve --human` is clearly defined in terms of the regular plan, the expiration date, and the fact that the “Stop” does not have any restrictions.
- **Attachment method:**
  1. The coordination meeting has its own project (a git repo) and its own ledger.
  2. Run `onecrew --project <dự-án> --state-root <sổ> init --remind on`. Add an item PreToolUse separately for `hook remind`. It’s a reminder only; it never stops running. It also saves the template file `<sổ>\plans\mau-giao-viec.md` if it doesn’t already exist.
  3. The contract has `standing`; it is under review by the approval authority.
  4. The main mode of recording is `onecrew owner enforce <plan> --mode log`. In the first few days, only records are kept; the person who writes the diary then transfers the records to the archive.
- **Reminder for assigning tasks:** This applies when the plan for the session is ongoing, and the tasks assigned through Agents, Tasks, SendMessage, start_session, or send_message lack the necessary details in the template file.
  - Hook writes a line `reminded`, and Claude receives the list of missing items.
  - The reminder arrives **after** the tool has already run.
  - “Hook so” is written using keywords, without distinguishing between uppercase and lowercase characters, in every sequence of words. It only knows the title, and does not know whether the content is correct or incorrect.
  - The owner can edit the sample file at any time; if the file has no items, no reminder is shown.
  - Remove with `init --remind off`; `init` without flags preserves existing items.
  - The old runtime doesn’t know `hook remind`, so it’s necessary to remove the item before pointing the hook back to the old runtime.
- The correct way to escape is to type `onecrew owner enforce <plan> --mode log` in the terminal. (Just write that down.)
  - If there are any questions remaining in the plan: `onecrew owner answer <mã câu hỏi> --revision <bản> --choice stop`.
  - Delete the hook block from the project directory. It’s not a way to escape: the user will still find the plan through the copy in the ledger.
- **Pre-test:** `scripts/owner/gan-dieu-phoi.ps1` builds test directory `D:\OneCrewRuns\gsdp-a\thu-gan`, with persistent test ledger and test plan (approver in script). Coordination directory remains unchanged.
  - By default, it is in a trial mode, with no records being kept. `-ApDung` is the only one that is actually running.
  - `-TomTat` summarizes the logs of the test directory.
  - `-QuayVe` Uninstall the reminder module and return the hook to the runtime that has been released.

<a id="9-mô-hình-3-vai-chủ-sở-hữu-phiên-trao-đổi-phiên-điều-phối"></a>

## 9. Three-role model: owner, exchange session, coordination session

There is a version from the storage container VAI3. The runtime version that was released earlier does not include the following notes.

| Vai | Task | Template `CLAUDE.md` |
|---|---|---|
| Owner | State the requirements, review, responses, and final acceptance. | (Person, no template required) |
| The exchange of information | Place where the owner talks; record what the owner says; transfer the task. | [trao-doi.vi.md](vai3/trao-doi.en.md) |
| Coordination Meeting | Running under normal plans; by default, only tasks are assigned. | [dieu-phoi.vi.md](vai3/dieu-phoi.en.md) |

Add an independent verification phase when necessary: [kiem.vi.md](vai3/kiem.en.md). The English version is located next to (`*.en.md`). The three roles are documents and templates: OneCrew does not accept roles by code, does not push information between phases, and has unchangeable rights.

**Note when the owner types directly into the coordination phase:**
- Applies when the plan for the meeting is regular (item 8). It is necessary to hook `hook prompt` while `onecrew init` is still being recorded; `--remind on` is not required.
- Each keystroke: Claude receives a reminder to “write this down in the request ledger, report a line during the exchange, and then proceed”. And `violations.jsonl` has one line `reminded` of rule `owner_prompt`. This line does not contain any text from the keystroke. Nothing is blocked.
- No mention of: information from other sessions and events of the app. In other words, words that start with the classifiers `<cross-session-message>`, `<system-reminder>`, `<task-notification>`, `<side-sessions-event>`, or `<ci-monitor-event>`, or words that start with the app’s notification message `[Cross-session ` (e.g., `[Cross-session delivery notice]`, `[Cross-session idle notice]`). Any other words, including those with unusual classifiers, content, or attachments, are considered as noise.
- The reminder of the budget related to the keyword (`prompt_keywords`), which contains the word “before”, follows the same rules for source attribution. This applies to **every plan**, whether it’s a regular plan or not. The keyword that appears in the messages from other sessions or in the app’s notifications doesn’t get reminded. However, the keyword that appears in the text that the user types in still gets reminded.
- Limit: The receipt of sources is based on the encapsulation layer and notifications of the app. If the app changes its format, the information from previous meetings may be overwritten. Any comments or remarks that the app adds after the encapsulation layer or notifications in the same session should not be overwritten, even if they are marked with keywords.
- Note: The file is `<sổ>\plans\mau-loi-chu.md`. It can be edited at any time. In other words, the file itself serves as a reminder. If there is no file, then the default file name is used (`ONECREW_LANG=vi` for Vietnamese, and the rest for English). **An empty file is considered a disabled file.**

For a standing contract, `plan present` displays “THƯỜNG TRỰC” (“STANDING”) so the owner can see the flag before approving.

**Reminder line in the ledger.** Each reminder is a JSON line in `<dự-án>\.onecrew\violations.jsonl`: `event` = `reminded`, `rule` = `owner_prompt`, `tool` = `UserPromptSubmit`, with timestamp `at`, `plan`, `revision`, `mode`, and session ID `session`; `reason` is a fixed string, `subject` is empty. To compare "what the owner typed", match the line's timestamp against the requirement ledger `YEU-CAU-CHU.vi.md`. The `hook sync` imports these lines into the ledger like any other `reminded` line. This line only indicates the hook reminded, not whether Claude acted.

**Fix or disable the prompt.** The user opens (or creates) `<sổ>\plans\mau-loi-chu.md`, writes the prompt in their own characters, and saves it as UTF-8. The entire file is sent to Claude. The file can contain up to 4000 characters. Lines that start with `#` are also included. If the file is empty or contains only empty lines, it is disabled. The file is reset to its default settings after deletion. If the file is not readable, an error message is displayed.

The “self-managed” switch for the coordination session. By default, the coordination session only assigns tasks. To enable it to perform self-programming, add exactly one line to `CLAUDE.md` of the coordination session: `Điều phối được tự làm: bật` (English version: `Coordinator self-work: on`). Removing that line means disabling it. This is the rule set forth in the template: there are no hooks or restrictions, and the contracts, scope, and rights of the owner still apply as before.

**General limits:** Only reminders, never blocking. Claude can still ignore them. It’s not possible to prove that the text was typed by the owner. The message isn’t sent for further processing. There are no requests from the owner in the OneCrew list (the request file is a manual file).

**Test method.**
- Try it quickly on a project with a permanent contract approved: type a sentence, then read `.onecrew\violations.jsonl` and see a line of `owner_prompt`. Send a message to that session in another session, but there’s no new line.
- Try the test in a separate folder during the development of OneCrew: `scripts/owner/thu-vai3.ps1`. It runs in the terminal of the owner from the checkout VAI3, and has passed the M1 milestone. No switches are used; nothing is recorded. `-ApDung` builds the package and the test folder `D:\OneCrewRuns\vai3\thu`, then asks for approval for the test plan. `-TomTat` counts the lines of prompts. `-QuayVe -ApDung` points the hook of the test project to the runtime that has been released. The script includes the development machine’s path; it can be changed using parameters `-ThuGoc`, `-Python`, `-RuntimeCu`, `-SoPhatTrien`.

<a id="nhập-review-ngoài-và-kiểm-lại-finding"></a>

## Import external review and recheck findings

The plan is currently being reviewed, with capabilities of `finding-register` and `onecrew findings import-review P1 --file review.json` being utilized. Take `task_id` from `anchor_task`, and take `revision`, `milestone`, `receipt`, and `artifact_sha` from `onecrew plan show P1`. An example of a report would look like this.

```json
{"id":"review-7","reference":"Báo cáo độc lập số 7","result":"changes_requested",
 "task_id":"<anchor_task>","revision":1,"milestone":"M1","receipt":"<receipt>","artifact_sha":"<artifact_sha>",
 "findings":[{"criterion":"M1","paths":["src/output.py"],"claim":"Kết quả làm tròn sai ở biên 0.5","severity":"major"}]}
```

For the reviewer’s milestone, use ID as the criteria for approval. Each path must fall within the scope of editing and verification. The ledger holds the source review, comments, and initial verification reports. Enter the same content again using ID to return the findings that have been recorded. Other content is rejected using ID.

`onecrew findings list P1 --open-only` lists the points that are currently blocking the acceptance process. The workflow has an engine that uses the existing intersection lines for nodes that own the file. After the correction is applied, the milestone is run again using `onecrew findings recheck P1 RF1 --receipt <receipt>`. The correction must be within the scope of the findings, and the receipts must meet the criteria specified in the current version. The reports and tracking pages continue to display other findings that are still open.
