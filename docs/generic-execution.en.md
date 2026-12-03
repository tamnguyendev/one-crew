<a id="nền-thực-thi-chung-hợp-đồng-công-việc-job---mode-work--13102026"></a>

# Common execution environment: work contract (`job --mode work`) — 13/10/2026

> Historical checkout workflow or design. See the [installed v2 architecture](README.en.md#current-architecture) and the [development roadmap](README.en.md#development-roadmap) for current status.

Users define **goals, scope, things that must be kept intact, output criteria, budget, and the rights to apply the results**. OneCrew conducts self-assessment, planning, tool selection, implementation, technical issue resolution, verification, and delivery. This is a common approach, rather than having each task follow a separate mode or recipe. The old modes (audit/change/delivery/branch) and delivery autopilot remain unchanged.

<a id="khảo-sát-năng-lực-đã-có-và-điểm-chặn-quá-cứng-trước-đợt-này-c3a35dc"></a>

## Survey at c3a35dc, before this work

Existing capabilities at that revision included the following.
- In the observe/act loop, a Codex, Claude, or Kiro worker without native tools returns a JSON action. The core executes it.
- Compare-and-swap checkpoints, immutable receipts, durable action records with reconciliation to prevent duplicate effects, a background runner, and a question inbox.
- Model review at completion, detection of stalled work, call and deadline budgets, and a Windows Job object for subprocesses.

Constraints at that revision:
1. Permissions were tied to the mode. Only `change` could edit files and it required a Docker image. Tests were limited to Python unittest in a container. There was no tool to run commands or builds on the host.
2. Git imposed the following restrictions.
   - Branch names had to match `onecrew/...`.
   - A branch could be created only before a historical commit (`branch_before`), not at HEAD.
   - Only delivery supported push. Intake rejected the SRM `production` target outright.
3. Kiro was pinned to exactly 2.28.0. The machine had 2.29.0, so that provider could not be used.
4. The core did not independently verify the contract. It neither reran the worker’s verification commands nor checked test integrity.

<a id="phương-án"></a>

## Design

1. **Work contract.** Seal `--contract FILE` (schema 1) into the task payload. It contains:
   - `goal`, `scope` (a repository within the project and the editable path prefixes), `preserve`, and `acceptance`.
   - Optional machine-verifiable `checks` over refs or commands.
   - `authority` for `edit`, `commands`, `local_branches` (exact names), `branch_at`, `apply_to_project`, and `edit_tests`.
   - `authorized_by` records the source and reference of the grant. It supplies provenance, not authentication. Budgets continue to use `--max-calls/--max-seconds`. For this mode the user-authorized contract replaces separate SOL approval. If the task has a SOL, its revision is still bound as before.
2. **Pin the repository when enabling work mode.** Record HEAD, the checked-out branch, the hash of the uncommitted state, and the stash hash. Recheck at completion. Checkout, source, and stash must match the pin except for changes covered by a receipted `apply`.
3. **Isolated workspace.** Use `git clone --shared` at the pinned commit and remove the remote. The original repository is preserved. Tools operate in this workspace:
   - list/search/read/write/edit;
   - `run` executes argv with its working directory inside the workspace, a Job object, a deadline, and bounded output. It rejects arguments pointing at the original project or ledger.
   - `process` manages background processes.
4. **Git actions run through the core and produce receipts.**
   - `create_branch` accepts only a name in `local_branches`, at the pinned commit, using compare-and-swap. It never overwrites a ref. If the ref already exists, it only
     reports its SHA.
   - `workspace_commit` and `export_branch` put the workspace changes on a local branch.
   - `apply` copies changes into the project only with the required grant. It uses compare-and-swap and retains a rollback copy.
   - This mode refuses push. The receipt identifies OneCrew core as the executor and the worker provider/model as the requester.
5. **Independent verification at `finish`.**
   - The core reruns the verification commands declared by the worker and executes the contract checks.
   - When the test framework is recognized, require more than zero tests.
   - Existing tests cannot be deleted or modified without a grant. No new skips may be added.
   - The original repository must still match its pin, with every action verified. Model review follows as before. Handover includes the diff, changed files, rerun results, and rollback instructions.
6. **Scoped reuse.** A command the core verified in a completed task becomes a project fact. Later tasks in the same project see it as a suggestion. It grants no authority.
7. **Technical error:**
   - An exit code other than 0 indicates that the worker has made a diagnosis and has taken appropriate actions to correct the issue.
   - Core classification of rights/vironments/productivity;
   - Refused the right to reproduce → Blocked `permission`
   - The command and its results → blocked `no_progress`.
8. **Kiro 2.29.0:** Verifies the flag CLI. Validates the agent. It requires at least one call with the correct argv and parser of the adapter. Only when there is evidence available will it be added to the list of supported versions. It’s not just about changing numbers. The prompt Kiro ≤ 16,000 characters: This indicates that the core part of the process is based on evidence provided by the provider.

<a id="tiêu-chí-nghiệm-thu"></a>

## Acceptance Criteria

- Red regression on c3a35dc and green after fix:
  - create a branch with an arbitrary name at the pinned commit (do not overwrite if it exists, refuse if the name is invalid);
  - run/edit In the workspace, the original project is not touched.
  - Independent verification failed. The report was deemed false. The test results were deleted/skipped. A red flag was raised during the verification process.
  - Restarting in the middle doesn’t have any effect.
  - The provider has not changed at all.
- Evaluation before/since… harnesses, oracle, and the environment. Keep the old results.
- Stop all revisions, and just get things done according to the contract.
  - SRM `production` (Kiro);
  - The branch names are specified in the commit message.
  - Fixing errors along with testing them.
  - Find a way by myself test/build.
  - Environmental recovery errors can be corrected.
  - Continued after the coordinator is interrupted.
  - Refused because it exceeds the limits of authority.
  - Unused articles retained during development.
- It shows the number of tasks completed, the number of questions asked, the number of times of intervention, the costs involved, and the limits. It also handles runtime during each iteration, ensuring that failures are avoided and new iterations are executed.

<a id="đợt-sửa-theo-review-codex-13102026-gx-p1-0103-gx-gap-04--thiết-kế-quyết-định-tiêu-chí"></a>

## The revisions made to the Codex 13/10/2026 (GX-P1-01..03, GX-GAP-04) – design, decisions, criteria

The four Codex probes correctly reproduce on 8603e74 (`D:\OneCrewEvals\gxp1-20261013\probes\baseline-8603e74.txt`). General principle: **core verifies consequences, not tools** — all change-creation paths pass through the same gate, all evidence attaches to the correct deliverable.

1. Implementation boundaries (GX-P1-01) The commands issued by the worker (`run`), the background process, and the core’s verification commands are, by default, executed in a “contained” mode. The token is limited; only Administrators have the ability to deny access to certain resources. The integrity level is set to Low. Only the workspace, temporary directories, and cache of tasks are allowed to be written to this storage mechanism. Projects, state/ledger OneCrew, user profiles, and all other repositories are denied access to this storage mechanism. This has been tested on this machine: Python, Node.js, npm, Git, and dart.exe can be executed. `flutter.bat` fails because Flutter writes to the cache of SDK. Tools that need to be stored outside the workspace can only be executed when the user has the `authority.unconfined_commands` permission in the contract (user permissions, not determined by the model itself). There is no hidden fallback mechanism. The remaining limitations are as follows: The contained process can still read user files and use the network. This is the boundary for storing data, not a sandbox for reading/writing data (AppContainer). Assigning permissions via ACL/accounts is necessary.
2. The gates change according to delta (GX-P1-01). The core calculates the delta between the workspace and the commit using a separate index for the core. This does not depend on any command that generates it. A path is only transferred when `edit` exists, and it lies within `scope.paths`. Additionally, with available tests, `edit_tests` must also be present. The receipt of each `run` records the paths of commands that have changed, as well as any excess rights. `workspace_commit`, `export_branch`, and `apply` are rejected if there is any excess rights in the delta. `finish` is considered a “finding”. The action `restore` brings the path back to the commit state (useful when only the right to execute commands is involved). Outputs generated by the command itself are discarded. If the command modifies the candidate file, then the file is returned as a candidate, and that is considered a finding. Files that are ignored by `.gitignore` of the repo are considered as output, but they are not transferred. The Git configuration of the workspace (config, info/, hooks) belongs to the core. If a command changes these settings, the core restores and records them.
3. **Persistent intent and reconciliation (GX-P1-02).** Before any actions that have side effects, the core writes `intent` into the checkpoint (step, action, parameter fragments, runner, log, previous workspace tree). If the intent is not received, then it is *reconciled*, but not replayed. `run` is never automatically run again. The core confirms that the old process tree has died, reads the log and delta, and writes `outcome_unknown` to allow the worker to make a decision. The verification command is interrupted, and the worker must restart. write/edit is only run again when CAS proves that there are no side effects. `restore` and Git/apply use the existing reconciliation mechanisms. No model calls are required, no budget changes are made, and the user is not asked for anything.
4. **Verification related to actual output (GX-P1-03)** `verify` calculates the fingerprint of the candidate branch. The verification is performed on that specific branch. Then, it’s necessary to compare the actual values at that time: the ref of all branches that have been merged into the candidate branch, all files in each path within the candidate branch, and all files that have been applied. The rest of the user’s repository should be compared with the candidate branch, but only those files that have been applied should be considered valid. `finish` After the review, it’s necessary to recheck everything: the candidate branch, its ref, the files that have been applied, and the files that have been merged into the candidate branch. If there are any differences, the evidence becomes invalid, and the process needs to be rechecked. `apply` The files that have been applied during this process are updated accordingly (CAS from the blob where the receipt was recorded). As for `export_branch`, it refers to the branches created by the job itself. The final result is a patch from the verified candidate branch.
5. The host remains active throughout the chat session (GX-GAP-04). `onecrew host` is a user-based coordinator (an instance with a heartbeat). This process is initiated by the Windows Task Scheduler when a user logs in. It’s a user-level task, at level LeastPrivilege. There’s no need for administrative intervention. It isn’t a child process of the chat process. The entry simply records the request `host.dispatch` in the ledger. The host receives the request, checks if the task hasn’t completed yet, and if there’s no running runner. It then starts the runner, monitors it, and restarts it if the runner fails. It also handles cancellations, pausing, and pending questions. It also sends notifications via the Windows window, just like before. If there’s no host, `job start` will be reported clearly, without pretending to run in the background. Setting up Windows tasks is a persistent configuration on the user’s machine. So, this needs to be done once. The rest of the processes work independently.

Criteria for verification:
- Probe Codex and variants (verification command, background process, formatter, new file, exclude config change, ref change after export/in review, wrong apply then fix, file outside receipt, crash before/after run and verification effects) show red on 8603e74, green after fix; positive control: valid work (fix within scope, test, export, apply, re-apply after fix) still completes.
- Evaluate with dual-sided harness, preserving all failures/capability_unavailable.
- The revision is frozen. The new task has not been used during development yet. The code is being tested and submitted through the host. The entry is actually closed. The job related to this entry is canceled. The runner is killed at the boundary of action/reception. The assistance is recorded separately, with entry/setup/task/model. included.

<a id="kết-quả-đợt-sửa-13102026-runtime-cuối-6028118-chưa-được-codex-review"></a>

### Results of the debugging phase: (13/10/2026, final runtime value: 6028118). This has not yet been reviewed by the Codex.

Complete submission: `D:\TamNT\Workspace\9.VMAgent\HANDOVER-CODEX-REVIEW-ONECREW-GX-P1-FIXES-2026-10-13.txt`.
- Commit runtime: b01a5b8 (GX-P1-01..03), 808610b (host, GX-GAP-04), then four fixes from the acceptance round: d45fb68 (host outside AppData — Claude Desktop is an MSIX package, writing to %LOCALAPPDATA% is redirected), 02199f6 (unregistered runner is not considered dead), bbef812 (token contained has default owner/DACL as user — under Task Scheduler with UAC disabled, all contained commands fail with 0xC0000142; Windows exit code name), 6028118 (do not rerun failed commands when command and workspace are unchanged; calling a non-existent path; masking execution time when comparing repeated results).
- Probe Codex: all four probes reproduced on 8603e74 and all caught on the new runtime (`D:\OneCrewEvals\gxp1-20261013\probes`).
- The entry is actually closed. It runs under the “Job kill-on-close” mechanism, which prevents it from being interrupted during the breakaway process (as required by Claude Desktop’s constraints). As a result, the runner that is initiated by the host (Task Scheduler) doesn’t belong to that specific job. It continues to run anyway. Before the fix: `job start` in that job → WinError 5, no runner.
- Kill real runner at the boundary: when the `run` command is executing (receipt `outcome: unknown`, not rerun), after intent `export_branch`, `workspace_commit` (effect executes exactly once), `apply` (see handover). Host restarts within 1–3 seconds.
- Live evaluations and remaining limits: see the results of each round (table of each round, credits Kiro, questions that haven’t been answered yet).

<a id="đợt-2-theo-review-codex-trên-6028118-13102026--thiết-kế-quyết-định-tiêu-chí"></a>

## Phase 2, based on the reviews of the Codex in 6028118 (13/10/2026) – design, decisions, criteria

Reproduced on 6028118 (`D:\OneCrewEvals\gxp2-20261013\repro`): (1) The command contained in task A is recorded in the workspace of task B, receipt A `changed_paths=[]`. (2) The package `calc/` is not included in `calc.py` due to the .gitignore rule → findings=[] However, the branch containing `a*b` is still valid. (3) There are two requests…
+ One retry before the runner registers and launches it 3 times. (4) 76 regressions with tokens that have administrators as their owners. These are tokens related to Codex Desktop processes and Task Scheduler on this machine. There are exactly 9 failures and 6 errors reported by Codex.

1. The boundaries are determined by the tasks. The token contains the following elements: SIDs – the groups that are currently active for the token, the user, `S_task` (SID resources, `S-1-9-1-1-…` derived from the state root), and `C` (`S-1-9-1-0`, all processes contained within it). The directory of the task (workspace, tmp, cache, verification directory) is protected by DACL. The order of protection is as follows: ALLOW `S_task` – full control; DENY `C` – all write permissions; ALLOW user/SYSTEM/Administrators – labels of “Low” level. Task X can write to the directory of X itself (ACE matches), but cannot write to the directory of Y (due to DENY `C`). The core can write to both directories (the core doesn’t have `C`). The rights no longer depend on the default owner. ACL It’s a continuation of the parent directory’s behavior. Therefore, it operates when the default owner is a user (Claude) or Administrators (Codex, Task Scheduler). This is the root cause of issue (4). The token is rechecked after creation. It’s missing. `S_task`/`C` For example, if the “cha” token is restricted, then it refuses to run. It doesn’t run within the boundaries of a weaker boundary. Reading is still not restricted. The Windows common directory is used for this purpose.LocalLowIt remains a common channel for connecting various tasks. The boundaries of this channel are clearly defined.
2. **Verify a clean candidate.** The core creates a fresh verification directory from the exact candidate tree using checkout-index and a private index. The worker declares the `setup` commands needed to recreate dependencies and generated files. The core runs these commands in the verification directory and records each command, its exit status and the ignored paths it created. The handover identifies the verification directory and inputs. Files from a dirty workspace never enter the verification directory.
3. **Admission is denied.** Each task has a record of its launch in the state root. This record is stored before the task is executed, and the runner’s location is updated immediately afterward. Admission is denied in the following situations: when the runner is already registered and alive; when the runner is alive but not yet registered; when the runner’s token is being held; or when a launch is still in progress during the waiting period. Multiple requests for the same task during a single scan will only result in one execution of the task.
4. **Evidence package review (N4).** The review must include `core_facts` as required, based on the core data provided by the candidate. The list of files that have been changed compared to the original files is provided. The differences between each file are also listed (with limitations; the source code is included with the report). The tests are either unchanged or new. The results of the verification are also provided (where they were carried out, the commands used, the number of tests performed, and the setup used). The output provided is also preserved. The raw receipt data is truncated. `core_facts` is never omitted. The reviewer still makes the final decision.
5. **Survey of manifests (N2).** The core reads the manifest/CI common scripts (package.json scripts, pyproject/setup.cfg/tox), Makefile, pubspec, go.mod, Cargo.toml, Maven/Gradle, .github/workflows. It then uses these values as parameters in the prompt. It also identifies errors related to “invalid paths” and “directories passed where file/module is required”. It also points to the command used to declare the project.

Criteria: The probes should be red before the fix, and green after the fix. The positive control should be green, indicating that everything is working properly and the toolchain can be used. There should be 76+ regressions, all of which should be green, regardless of whether the token owner is “User” or “Administrators”. The evaluation should be done before and after using the harness. The results should be reported for that specific revision, with new Node tasks involved. The tasks require a large amount of review. There should be no duplicates in the dispatch process. The entry should be closed at the boundary between action and receipt. All support measures taken should be recorded.

**After three rounds of adversarial reviews (56 issues were identified, 10 P1s were corrected, and all of them had red markings added during the previous review process) — final runtime 07d7ad6:**
- Verification: The “clean checkout” is a separate Git work tree, located at the commit of the candidate tree. temp/cache Verification is performed each time a new commit is created. The contents of the candidate file are compared after each command is executed (including those with the same size, as well as those that return the same time). Entries that do not belong to the candidate tree are considered “finding”. Paths that point outside the checkout area are rejected (including `..`). Paths that are not absolute paths, or paths that are relative to a certain directory, are also rejected. The command that is rejected results in a failure, without causing any damage to the process.
- User Decisions 13/10/2026: No use of personal identification for verification. Reason: Python 3.13 It’s necessary to have the right to make corrections. ACL It’s also possible to create a separate directory for storing various files, such as tempfile, pip, and venv. This is sufficient to handle all the files that are associated with the task. The test should be run under the identity of the task in a clean checkout. Note: The code used for testing should be able to read the paths specified in the code.
- Host: Atomic admission between processes. If the launch fails, the task will be blocked along with the reason for the failure (the entry may have already been closed). If the restart still fails, it will still be counted. Waiting for the runner to start is optional, so that other commands won’t be delayed.
- `core_facts` has a size limit of 300 files. The diff files are separated and marked as “untrusted”. The verification results of runtime/quy are not reusable. The old review notes were removed during the re-verification process. There’s also a rule regarding the identification of test files.

<a id="kết-quả-nghiệm-thu-13102026-và-giới-hạn"></a>

## Results of the evaluation (13/10/2026) and limits

Complete submission: `D:\TamNT\Workspace\9.VMAgent\HANDOVER-CODEX-REVIEW-ONECREW-GENERIC-EXECUTION-2026-10-13.txt`. This submission has not yet been reviewed by the Codex.

The results show that 17 runs were performed on the frozen revisions (4e00059 → 8603e74). The sandbox was located at D:\OneCrewRuns\gx-acc.
- **Completed:** SRM `production` (Kiro), branch with a specified name at a specified commit, bug fix with regression test, self-discovered test/build path, recoverable environment error (runtime fixed after two failed attempts), continued after coordinator interruption.
- **Correctly refused:** request to push/deploy without authority → OneCrew asks one question.
- **Held-out:** H2 and H3 achieved the first round of results immediately. H1 did not achieve the first round of results. I’ve fixed the runtime issue; when I ran the program again, it worked, but it’s no longer considered a “held-out” result.
- **Costs:** 163 calls, 7,23 credits for Kiro. Each call involves 1 environmental impact assessment for the entry.
- **Final Evaluation** (harness 11a30da): c3a35dc 100/106 → 8603e74 106/106. No cases are skipped. The evaluation also caught some old Python bytecode errors (possible false positives). These errors have been corrected in 5b4370e.

Limitations:
- The detached runner cannot be launched from the Claude Desktop tool (Job does not allow breakaway, WinError 5). The entry must launch `python -m onecrew.runner`, and closing the chat stops the runner.
- The command to run on the host is not a sandbox environment OS.
- Project facts did not reduce the number of calls.
- Kiro updates itself automatically, so each new version needs to be verified again. The number of characters allowed for the prompt “Kiro” is limited to 16,000 characters.

<a id="đợt-p4-14102026-deep-review-p3-của-codex"></a>

## Phase P4 (14/10/2026): A thorough review of P3 from Codex

- **Host reads the queue files:** It identifies files that are missing, corrupted, or temporarily unreadable (due to Windows locks or I/O errors). The event `host.dispatch` in the ledger serves as a backup for requests. If a file is unreadable or corrupted, the host will follow the ledger’s decision. If a decision has already been made (admitted/refused/failed), then the file is simply removed from the queue, without any further action being taken. If `supervised.json` indicates that a file cannot be read, then a retry attempt is made, but no overwriting occurs. If the launch record cannot be read/written, then the process is not initiated, and no block is created. When all attempts fail, a block is created, along with a reason for the failure.
- **Pagination:** The model receives a page of results (only the values are cut off; JSON remains valid). This includes `page`: offset, delivered, total, eof. `next` represents the exact position where the next piece of data should be retrieved (`read` for the file cursor; `receipt {index, field, offset}` for all other results; stdout/stderr reads from the full log, starting from the end). `_fit` collects evidence before moving to the next page. The prompt is always displayed at the Kiro level.
- **A shared workspace:** The candidate tree + files that are ignored by Git (path, size, content with restrictions). Remove log/cache/bytecode.. This is used for debugging purposes. It allows for rerunning of commands that cause errors. Only those files that are ignored will be rerun up to 2 times on the same tree. It also caches errors that occur during reading. The command itself is the same as the result, but with a changed format of the argv. It still involves repeated execution.
- A resume is essentially a restoration of the state of the process. The prompt always contains `recovery`, which represents the checkpoint from the previous stop. It also includes information about recent errors, verification/reviewer actions, deadlines, and the current state of the counter compared to the threshold. A warning message is displayed at the threshold of -1. The resume does not reset the counter, nor does it change the budget/permissions. It also rejects jobs that have been canceled. Each time a block occurs, the core writes down the details of the blocker (`handover/blocker-<bước>.{md,json,patch}`) and points to the corresponding checkpoint. Therefore, the available Windows windows for the blocked job are updated once.

<a id="đợt-p5p6-1415102026-ngân-sách-prompt-phân-trang-và-bằng-chứng-cho-reviewer"></a>

## Phases P5–P6 (14–15/10/2026): Budget for prompt generation, page arrangement, and evidence for reviewers.

Reason: The live S1 version was blocked because the fixed part of the prompt “Kiro” (contract 6,120 characters) does not leave enough space for the results of the tool’s operations.

- **P5 (1e3d27a): The entire prompt is included in this budget allocation.** `_fit_work` constructs the fixed parts of the prompt first (the long contract is cut with a pointer; action `contract {section,index}` is performed in its entirety). Scope, checks, and authorities are never cut off. The remaining space is then allocated entirely to the latest results. A valid request must have at least `paging.MIN_PAGE` (1.000) characters in the content of the result itself (or the entire remaining part). Page entries, notes, and receipts are not considered. If there is no valid request, then `PromptBudgetError`, `recovery.kind=prompt_budget` are skipped, as they take up space. The prompt never contains notes `does_not_fit`. There is a pre-check at the beginning of the prompt, both for the working prompt and for the final review of the prompt. The receipts of receipts do not overlap with each other.
- **P5b (d83b834):** `contract plan` executes the plan correctly, as indicated by the prompt (`state['plan_before']`). Each step is executed once, and the process continues after a restart. The continuation within a list item (`item_offset`) always continues from the character that was processed previously, regardless of any changes in the budget.
- **P6, minimum usable page size.** If complete items contribute fewer than `MIN_PAGE` characters to a list page, try including the beginning of the next item. `page.item.index` identifies it, and `next` points to `{offset: item.index, item_offset: số ký tự đã giao}`, where item_offset is the number of characters already delivered. The page that finishes a split item may be shorter than `MIN_PAGE`, at most once per split item. Previously a small item before a large one produced a 27-character page and the core blocked the job. Try this rule only **after** the complete-item page is found too short. Keep the prefix only if it makes the page valid (final page or at least `MIN_PAGE`). It competes for space with other fields in the same result, so never replace a valid P5b page with a worse one (probe L1). If reallocation exceeds the budget by a few characters, subtract the excess and retry. A larger budget must not produce a smaller page (L2). Only `paging.content` defines the content measured against `MIN_PAGE`.
- P6: Strong evidence from the reviewer: `evidence_requests` indicates that the receipt was received, or `{index, field, offset, item_offset}` indicates that it was copied from `next` on the page that was received. The receipts are not complete for each page, as indicated by `paging.view` from the worker. (`evidence.requested_pages`: page number, `blob`: details of the receipt, `field_sha256`: details of each field). Each round requires requesting a page that hasn’t been requested yet (`review_seen`). The maximum number of pages that can be requested is `MAX_ROUNDS` = 10. If the limit is reached or the requested page is already requested, then `ReviewEvidenceIncomplete`: the task cannot be accepted, and it isn’t considered a mistake. The job is blocked (`recovery.kind=review_evidence`). There is no cost involved in calling the worker again. The reviewer has evidence that the product is defective, so they can simply say “no” without providing any further instructions. This is a true rejection. The worker remains unchanged. Another system `work` maintains the old rules (3 rounds).
- P6: The lifecycle of a bug (F2/F3 of the probe, followed by R1–R3 of the Codex review d5a0c43). The reviewer has no status; what it finds is related to JOB, not related to any review. Previously, the bug existed only within one review: when it was rejected, it disappeared (R1: reject → finish without any changes → acceptance = completed). Only 12 bugs were tracked, and the 13th bug wasn’t blocked (R2). The text remains as 2,000, with the identifier being 2.000. There’s no way to retrieve it using its ID (R3). Now, the core maintains a “register” `review_register` in the checkpoint. No reviews, rejections, changes to candidates, or restarts have caused this to become empty.
  - `findings`: `RF<n>` (indicates an increase), `status` (`open`/`resolved`), `review`, `round`, `candidate` at the time of recording, `receipts_at`, `chars`.
    `head` (≤500 characters), `blob` (Full text, exactly as written by the reviewer, within the snapshot), `norm` (SHA of the entire text)
    whitespace: two common prefix errors are two errors, case differences are two errors), `source` (receipt extraction, reviewer pages currently
    When closing: `resolution` {review, round, receipt, `kind` `new_evidence`}|`earlier_evidence`, candidate at that time. Reason: (blob)}
    `notes`: `N<n>` is similar to that in the blob. There is no limit on the number of “12 errors per review”. What’s not maintainable is the text itself.
    > `MAX_TEXT`=200,000 characters, exceeding `MAX_TRACKED`=500 errors. The error log shows blob errors. It’s a non-perfect review (`ReviewEvidenceIncomplete`). The job is not completed.
    It rejects `review_evidence`. It doesn’t accept or record any part of that response at all. Its errors are contained within a “blob” with a specified name.
  - **Gate.** There are still errors in the logs (regardless of the reviews that have been recorded). Therefore, all the errors related to the workers are now marked as “rejections”. It’s necessary to check these errors again.
    Defense at the head of the branch `finish` of `_work_tool`… Even if a previous acceptance is saved before re-starting, it still won’t work.
    The error is only reported when `resolved` `"RF<n>:<receipt>:<lý do>"`. This happens when the error is still open and has been assigned to the reviewer in this review.
    `open_findings` of the prompt or in page `RF<n>`/`RF`), the receipt has been included in this review, and it is not the receipt `finish`.
    (The reason for rejecting it is not a proof of that mistake. Also, the reason isn’t empty. There’s no need to modify the code for this case. The candidate doesn’t change.)
    `candidate_changed=false`). Reposting that claim along with its corresponding response is a new type of mistake. It’s just another example of a mistake that can be made by simply rejecting the claim without any further explanation.
    `findings`) is registered as `feedback`. This constitutes a `source.kind=feedback` error. Don’t forget to keep this in mind for future reviews of the candidate.
    The answer is “not valid” (requiring proof that the claim is false). Still, the system keeps reporting those errors. It doesn’t actually do anything.
  - **Traceability.** `evidence_requests[].index` also accepts `"RF3"` (field `claim`, with `resolution_text`), `"N2"` (field `text`), `"RF"`
    (List of items; columns `open`/`resolved`). Pagination is done using the correct value of `paging.view` for receipt (`blob`, `field_sha256`, `next`). Id doesn’t have any values.
    It was indeed answered with a single error message in the prompt. Many requests couldn’t be processed at all.
    The items that haven’t been served yet have `deferred`. It’s possible to ask for them again separately. The list with `RF` will be updated after each submission, resulting in a new page being generated.
  - **Prompt** to receive the output with limited constraints (`MEMORY_TIERS` 900/400/120): `open_findings` (id, followed by the claim just above it + `chars`).
    Cut off; when it’s too crowded, there’s only id left. Then, there’s one window for id, and `open_more` and `review_notes` from this review. (+ One line to list the names of the notes.)
    Previous reviews), `findings_closed` of this review. The decision is not dependent on the prompt.
  - **Workers and operators.** The receipt for the rejection of errors contains the original errors: in `error`, when `LISTING` equals 400 characters, otherwise…
    So, `error` is a short line, and `findings` is a full-line item. The budget for `RECEIPT_BYTES` is also full-line. The remaining part of the line consists only of a head and an ID + blob.
    The field doesn’t conflict with any of the fields in the worker’s prompt. The record `reviews[]` only contains an ID and a pointer, as per the errors reported in previous reviews.
    `handover.json` (and handover when it is blocked) has `review_findings`: the number of errors, the status of each error, resolution, candidate, and blob.
  - Honesty limit: the core tracks only what the reviewer declares (`findings`) or the rejection reason; an acceptance with an error is recorded only in
    `feedback` is unknown. The checkpoint for the intermediate version d5a0c43 (`review_findings`/`review_notes`), and the text cut from 2,000 characters…
    It’s important to receive notifications when the next review starts (and if it hasn’t been received yet, then the error that caused it still remains active, and it cannot be closed). A task has been assigned to a branch.
    Before reviewing and correcting the candidates that are rejected due to core issues (“Branch… carries…, not the verified workspace candidate”): There are limitations.
    Yes, within the scope of this change.
- **P6, review budget (probe F1).** Before sending the first review prompt, check that the largest receipt field the reviewer can request would still yield a valid page, using the smallest memory tier and the same `field` request used in later rounds. Previously, a long finish report could fit the first prompt but leave no valid second-round page. The system called the reviewer and then counted the refusal as a review rejection. Now it refuses before the call and states the maximum report length, calculated for the next review’s state with a safety margin. Keep the refusal short because it becomes a worker receipt in the next review’s manifest.
