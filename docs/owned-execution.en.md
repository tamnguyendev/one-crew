<a id="onecrew-sở-hữu-vòng-thực-thi--kế-hoạch-09102026"></a>

# OneCrew owns the execution loop — plan dated 09/10/2026

Baseline `ab25eeb`; proposal [SPEC-007](../specs/SPEC-007-owned-execution.md). This architecture fixes the gap seen in task CTS: entry had to select files, collect evidence and write adapters instead OneCrew. These trials are evidence assisted, not autonomous.

<a id="ranh-giới-trách-nhiệm"></a>

## Boundaries of responsibilities

- Entry (Codex/Claude/Kiro chat): clarify, submit goal/root/constraints/permissions/budget, query, reply, review. Do not make discovery or create executor instead of runtime.
- OneCrew: admission, task lifecycle, conductor/worker calls, tools, workspace, tests, Git effects, inbox, completion and recovery.
- Worker: Reads/suggests/corrects according to tools and core permissions. OneCrew can still use the Codex model; it does not depend on the Codex session being chatted.
- User: objectives, permissions and operational decisions; not filename/execution command.

<a id="các-chu-kỳ-triển-khai"></a>

## Deployment cycles

1. OE01–OE02: limited natural intake and discovery/read tools; same ledger control, no other scheduler. Commit after tests isolation/idempotency.
2. OE03–OE04: action protocol + generic loop, candidate edits, test runtime and evidence. No profile/test script required due to entry. Retry only in root cap; no-progress stops.
3. OE05–OE06: Git adapter reusable, background runner, inbox/restart and correct completion requested outcomes. Unknown effect does not replay itself.
4. OE07: three types of tasks via CLI in common; at least Codex live on sandbox repo; self-detection source/tests and keep original source. Report model calls, intervention, limitations and no claim eight-hour soak.

Each cycle updates coverage and commits. No JEV/KB/dashboard added on the gland. Provider native tools are optional after capability verification; core tools allow for a pre - implemented self - execution loop without removing existing isolation.

<a id="contract-tối-thiểu"></a>

## Minimum Contract

Input: goal text, project root, client request key, mode (audit/change/delivery), permissions, max calls, absolute deadline, provider/model, optional preinstalled container image. OneCrew manually save internal brief; do not write spec to client repo just for submitting.

Tools: metadata/discover/list/read/search, plan, write candidate, sandbox command, diff/Git inspect, Git delivery and ask/finish. Root/path allowlist, sensitive-path exclusions, content cap, read revisions, optimistic edit checks, budget and action policy are in the code. Metadata does not automatically grant access to secret. Tool result is sourced data and cursor; worker does not edit authority.

Context: target/right, current plan, task notes, summaries and bounded recent tool results; full receipts read in ID. Do not send both sources at each round, do not drop old evidence just because the last window is out. State and authority are outside source/candidate.

Tests: worker selects test entry; core selects argv of test adapter supported in the provided sandbox runtime; immutable image, no network, read-only candidate, finite resources/deadline. Do not run the shell model provided on the host. Snapshot/result mounts hash, exit code and command. Test entry is initially readonly when possible; test must be presented separately instead, not using the new test written by the worker as the only proof that meets the requirements.

Git: worker suggests repo/files/branch/message. Core permissions, sensitive data types, hash/source freshness, remote allowlist and new branch; create tree with temporary index. Each remote has its own action, partial delivery is visible; verify remote SHA before completed. Do not merge main or force push automatically. Checkout/index user remains the same.

Background: native controller process managed by OneCrew, task lock and existing Control admission. Chat closed without finishing task; machine sleep/reboot was not promised to run itself. Stop waiting for native worker settlement; resume used durable intent/receipt, model report did not prove side effect occurred.

Completion: audit requires report/evidence, implementation requires artifacts and real checks on candidate, delivery requires receipts of requested effects. User acceptance is independent. Infra error or lack of tools is blocker for a reason, not creating fake pass or calling iterated model.

<a id="điều-kiện-báo-người-dùng-giao-task-thật"></a>

## Conditions for telling users to give real tasks

OE01–OE07 must have appropriate evidence; if not, report the unsatisfactory part, do not call for upgrade completed. Do not use CTS/SRM as sandbox. Acceptance test only seed source/tests and assign target, do not seed evidence/file list/plan. Live limit: maximum 60 total calls, 20 per task, 20 minutes / task; do not call API paid beyond subscription.

<a id="cách-dùng-luồng-đã-triển-khai"></a>

## Using the implemented workflow

At directory OneCrew, assign tasks with target and project root; no need to create spec/profile JSON. `--key` is the assignment code: re - assign same content returned with the same task, change content with the same key rejected.

```powershell
.\onecrew.ps1 --project D:\Project job submit --key review-001 --goal "Review kiến trúc và các lỗi chức năng còn tồn tại" --mode audit --max-calls 20 --max-seconds 1200 --start
.\onecrew.ps1 --project D:\Project job status TASK-...
.\onecrew.ps1 --project D:\Project job outputs TASK-...
.\onecrew.ps1 --project D:\Project job cancel TASK-...
```

`job outputs` displays plan, report, diff candidate, proof test/Git, questions and usage. Can view each section while running. `--details` returns full checkpoints and blob references. `entry connect TASK-... --json` switches context to another chat; `entry note` saves exchanges, no permissions increased. Entry using the same project and state root will see the same task.

Fix code using `--mode change --image sha256:<image-id-có-sẵn>`. The result is in the separate candidate, the source is the same. If OneCrew wishes to fix and export the branch/push in the same task, add `--branch onecrew/<nhánh-mới> --remote origin`. With changes already in the source, use `--mode delivery` and branch/remote. Remote URL of each repo that is closed when enable; core does not allow new targeted self-selected models. Push only creates non-existent refs, with expected-empty lease competition checks; refs are not overwritten.

When it's time to make a decision, OneCrew creates a selectable inbox request. Use `request list --task TASK-... --pending --json`, `request show REQ-... --json`, and `request reply REQ-... --revision <revision> --choice <option>`. The live runner will continue after the response. After the runner stops or the machine restarts, use `job resume TASK-...`; the used deadline/calls is not reset. Git error has unknown result, keep intent; resume only compares the old action, not push back. If verification is not possible, blocked.

<a id="phạm-vi-đã-kiểm-chứng-và-giới-hạn"></a>

## Verified range and limits

- Runs in native Windows; provider adapters use subscription CLI and disables native tools. Core implements discovery, candidate, sandbox and Git. This is a protocol - based general flow, not task - specific scripting CTS.
- Discovery supports root and sub repo, list/read/search by page; up to 200 candidate files, 200 KB/file read, snapshot total by existing limit. Search is literal in each directory, worker manually goes down the tree. Control paths, credentials and links are blocked; secret scan is heuristic, not guaranteed to detect all sensitive data.
- Sandbox test of stream `job` currently supports Python unittest, running in installed Linux image, no network, candidate read-only. Native Flutter/Node/browser/MCP test is not opened in this stream. Capability deficiency must be blocked; unrunned test is not considered pass. New test or other framework requires next common adapter, no separate script for each task.
- Completed must be through deterministic testing of the core and a review report by model with a budget. Reviewer helps detect contradictions with evidence, not replace user test or prove the full correctness.
- Receipt, inventory discovered, original/candidate hashes and plan saved separately. Prompt of the running turn is locked to change notes without losing the ability to restore; new notes on the next turn. Three times the same tool result in the last six steps stops the no - progress loop. Provider failure settled is retryed up to once in the same budget.
- Git uses temporary index, correct latch bytes/HEAD/index/remote/ref, keeps root checkout/index. Live proof uses local bare remote; no verification GitHub network/auth required on a real user repo.
- Eight-hour soak not yet tested, all task/language types, auto-routing/JEV/learning or authenticated native entry integration. This is milestone OE01–OE07; old backlog OC/LR still keeps its own status.

Evidence live is recorded at [owned-execution-evidence.json](owned-execution-evidence.json); implementation and tests history at [proposal coverage](proposal-coverage.en.md).

<a id="tìm-mốc-lịch-sử-và-tách-nhánh-local"></a>

## Find historical landmarks and local branch

`job submit --mode branch --branch onecrew/<tên-mới> --goal "Tìm đợt thay đổi UI gần nhất và tạo nhánh trước đợt đó" --start` grant local branch permissions, not commit/push/checkout. Do not pass remotes in this mode.

Worker has `git_log` (first-parent, paging, message literal filtering) and `git_show` (metadata, file list, diff by file/page). HEAD is locked at the first history read; only inspect commits in that ancestry. Worker defines the change itself; if the boundary is unknown, ask inbox. Message commits do not replace diff proofs.

`branch_before` must have diff of the selected commit and through model review evidence before core creates ref. Core takes the correct first parent of the commit, checks that HEAD is unchanged, creates a new branch using compare-and-swap and writes action receipt. Ref already exists without overwriting. Unknown results are reconcile only; update-ref is not rerunned. Working files, checkouts and indexes are not changed. The final report is reviewed and ref verified.

<a id="hợp-đồng-công-việc-chung---mode-work-13102026"></a>

## General Work Contract (`--mode work`, 13/10/2026)

From 13/10/2026, the new uses a generic mode instead of a separate mode/recipe; see [generic-execution.vi.md](generic-execution.en.md).

The contract states the objectives, scope, things to be kept unchanged, output criteria and rights. Core:
- Pin HEAD, checkout, uncommitted status, stash, and repo refs before the first worker call;
- working in the private clone at the pin commit, removed the remote;
- for worker to read/find/edit files, run commands on host (Job object, deadline, output limit), manage background processes;
- execute Git with receipt: local branch name correct at pin commit, no overwriting; output branch from workspace; `apply` with CAS and copy to return;
- when `finish`, rerun the proof and check commands, checks are not deleted/edited/skip, the original repo checks remain the same, then review with model;
- write handover (`handover/`: patch, `handover.json`, `report.md`, how to return).

Commands verified by core in the completed job are suggested to the final job of the project.

Run commands on a non - sandbox host OS. Core blocks arguments pointing to the original project or state OneCrew, `git push/remote/config --global` and secret environment variables; the program can still write outside the workspace or on the network.
