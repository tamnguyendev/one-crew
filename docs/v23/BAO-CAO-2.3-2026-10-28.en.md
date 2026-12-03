<a id="onecrew-23--báo-cáo-bàn-giao-a1--a2--b-để-codex-review-tổng-thể"></a>

# OneCrew 2.3 handover for Codex review of A1, A2 and B

Author: Claude (Opus 5.5). The initial implementation was done by 2.3 and 28/10/2026. This is a **self-review by the author, along with independent reviews conducted by agents**. It has not yet been reviewed by Codex. The overall roadmap has not been changed. 2.3 was not added to task 92. Also, push/tag/publish. was not included.

There’s already a subsequent version available: this package `2.3.0.dev2` marks the milestone of Codex review on day 28/10 (3 findings, P2). The revised version is in package `2.3.0.dev3`: [BAO-CAO-2.3-DEV3-2026-10-29](BAO-CAO-2.3-DEV3-2026-10-29.en.md). The content below remains unchanged as it was handed over to dev2.

**Version:** The version in `docs/` of the package represents the version at the time of package creation. The results of the package verification from the artifact and gate (§4.4, §4.5) are only available in the checkout state. After verification, the package does not self-certify itself.

| | |
|---|---|
| Code | `bba3da6` (local branch `claude/onecrew-2.3`, worktree `D:\TamNT\Workspace\11.OneCrew\wf-v23`); origin `95bb7a6` (= beta code `34eb7c4`) |
| Version | `2.3.0.dev2` |
| Trial package | `D:\OneCrewRuns\v23\pkg\onecrew-2.3.0.dev2-final` (Wheel and hash: `README.md`, `manifest.json` of the package) |
| Test 2.3 | 154/154 achieved, 0 skips, on `bba3da6` (`D:\OneCrewRuns\v23\logs\final-bba3da6-v23.txt`) |
| Metric | KS-01, KE-01, KE-02 on `4182ee5` (code is similar to `bba3da6`): `docs/v23/evidence/*-4182ee5.json` |

<a id="1-người-dùng-làm-được-gì-thử-thế-nào"></a>

## 1. What can users do, and how do they try it out?

- **A1 — wiki sourced to worker.** Write Markdown pages in `docs/wiki/` (one heading per item; `onecrew` block for type, label, pinned revision source, conditions, `must`). When the engine runs native nodes, workers receive knowledge packages according to the node's read authority, applicability (comparing blob on node's view), relevance, and character limit. Mandatory constraints must not be silently truncated: exceeding the limit stops the node before calling the model. Receipt seals the correct text portion in the prompt and declares worker usage. `onecrew wiki pages|show|read` to view and read further via pointer.
- **A2 — learning with evidence, reused via new root.** Worker declares `knowledge.new`: claim as root observation, published to project immediately when node check proves success (no wait for root completion, no wait for response). New root, new process of the same project auto-claims per authority. `onecrew wiki record|withdraw|archive|summarize|export|history`: summary not stronger than source; concurrent updates do not lose any version (old becomes `contested`); withdrawal/archival effective on next read, even via summary, wiki copy, continuation package; ledger and receipt not deleted.
- **B — cleanup before takeover.** Controller `engine step`/`batch` dead or hung: `onecrew executor recover <attempt>` (or next `engine step` iteration) stops the correct process tree of that attempt, confirming stop before release. Crash without stop command → rerun exactly once within old budget; stop/cap/deadline exceeded → node held, takeover via revise. Late output from old owner never published; state root copy never kills original root work.

Try the package (PowerShell, according to `README.md` of the package): §1: Hash the data and perform 9 steps of verification. §2: Install it in the environment, and run the first task `examples/first-task/` or `verify/scenario_a1.py`, `scenario_a2.py`, `scenario_b.py`. §3: Return to 2.2, and then continue. Instructions: `docs/HUONG-DAN-WIKI.vi.md` (A1 §1–5, A2 §6, limitations §7), `docs/B-NOTES.vi.md`.

<a id="2-trạng-thái-từng-yêu-cầu"></a>

## 2. The status of each request

Traceability requirements → Reuse → Tasks → Test cases → Evidence: [HOP-DONG-2.3.vi.md](HOP-DONG-2.3.en.md) §4. Details: [BAO-CAO-A1](BAO-CAO-A1-2026-10-28.en.md) §2 (Package A1, history), [BAO-CAO-A2](BAO-CAO-A2-2026-10-28.en.md) §2, [B-NOTES](B-NOTES.en.md) §2.

| Req | Status | The main evidence |
|---|---|---|
| A1-R1: source, revision and hash | Passed | KA-01/02; V4 package |
| A1-R2: consumer authority without exposing root or project data | Passed | KA-03…05, T51b; reviews r1–r3; V5a package |
| A1-R3: relevance and limits without silently dropping constraints | Passed | KA-06…08; V5c package (discontinued before the model’s release) |
| A1-R4: historical record distinct from current applicability | Achieved (based on certain conditions; no analysis of semantics involved) | KA-09…12; V5b package |
| A1-R5 continues to read. | Passed | KA-13…15 |
| A1-R6: delivery through the adapter with evidence of delivery | It’s achieved for the native worker of the engine (Claude Code CLI). | KA-16/17, `test_v23_a1_installed`; V4 package |
| A1-R7: reading an entry does not establish correct use | Achieving structural integrity, `proves_semantics: false` | KA-18/19; KE-01 |
| A1-R8: controls with no wiki, a correct wiki and an incorrect or stale wiki | Dad has limits. Only 1 small task, and a few attempts at it. | KE-01 `evidence/ke01-4182ee5.json` |
| A1-R9 calculates the costs when the inventory level increases. | Dated (has been measured; not yet optimized, no indexing yet) | KS-01 `evidence/ks01-scale-4182ee5.json` |
| A1-R10: the package runs without the author’s checkout or machine-local wiki | Passed | `test_v23_a1_installed`, `test_g1_core`; V2, V3, V6 packages |
| A1-R11: A1 does not write to the wiki | Passed | KA-20; V4 package |
| A2-R1 indicates that evidence is available, so it doesn’t wait for the root process to finish. | Passed | KB-01/02/02b; V8 package |
| A2-R2 project/general, scope, sources, status, conditions | Passed | KB-03 |
| A2-R3 summarizes the lack of any improvement in terms of stability. | Passed | KB-04/05/06 |
| A2-R4 revision/provenance, simultaneously | Pass | KB-07 (two OS processes), review r3 R3-3, test CLI `state_version` |
| A2-R5 has been retired through wiki/summary. It’s no longer available. | Passed | KB-08/09/10, NoResurrection |
| A2-R6 in its lifetime, not deleting ledger/receipt | Passed | KB-11 |
| A2-R7 is mandatory: The root A process has ended. Now, a new root B process has been created. | Passed | KB-12 + KB-13 on the wheel; V8 package |
| A2-R8: no disclosure outside the grant | Passed | KB-14; review r2 N5/N19, r3 R3-1/R3-2 |
| A2-R9: extended control cases | Passed with limitations | KE-02 `evidence/ke02-4182ee5.json` |
| A2-R10: guard against a root that has already finished | Passed | KB-15 |
| B-R1…R7 are responsible for maintaining/ensuring safety measures. (Design section 7, sections 1–7, 14, 15) | It’s achieved for ManagedExecutor and the process tree of `engine step`. Only Windows is involved. | 29 tests for B (actual processes, actual jobs), `test_v23_b_installed`; package V9; review B over 4 rounds |
| PK-R1 It’s a package that needs to be checked from the wheel. | Passed | 9/9 from artifacts; README 9/9 (§4.4) |

<a id="3-tái-dùng-v122-và-code-mới"></a>

## 3. Reuse v1/2.2 and the new code

- There is no second kho/ledger/router/engine. All records of knowledge are represented as `context.entry` (class A) in the available ledger. No additional event types are added, and the schema remains unchanged. B uses the available `attempt.unknown`, `node.held`, and `node.resumed`.
- **Direct use:** `context.add/retrieve` (plus `extra`, `expect_latest`, `lifecycle_target`), `lessons._still_open`/`refine_context`, `Snapshots` (blob package), `NativeExecutor`/`ClaudeArtifact`/`Supervisor`. Also, transactions involving `BEGIN IMMEDIATE`, engine verify/receipt, `recovery_core.decide('interrupted')`, `Control` (attempts, unknown, fence generation). Additionally, `budget_core.group`, Job object of `process_core`, `compat scan`, `tests/wf_wheel`.
- Reuse the semantics. Do not package module v1. They work with record tool/harness, or when importing from outside the wheel: `paging`, `owned._fit_work`, `entry` (revision/provenance), `evaluation.replay/compare`, `conversations.summarize`, `incidents.finalize`.
- **New code** (`git diff 95bb7a6 bba3da6`): 16 files in `onecrew/` + `pyproject.toml`, +2 538/−68 lines; most in `onecrew/v2/knowledge.py` (new, 1 233), `onecrew/v2/wiki.py` (new, 274), `process_core.py` (+373, B), `engine.py` (+232), `context.py` (+141), `managed_executor.py` (+119), `common_executor.py` (+71); group CLI `wiki`. Test: 18 files, +3 127 lines. No additional modules in wheel.

<a id="4-kết-quả-kiểm"></a>

## 4. Results of the testing

### 4.1 Test

| Run | Result | Source |
|---|---|---|
| All modules `tests/test_v23_*` + `test_g1_core`, `test_wf_r7_t51b`, `test_wf_r03a_executors` on `bba3da6` | 154/154, 0 skips, 11,5 minutes | `D:\OneCrewRuns\v23\logs\final-bba3da6-v23.txt` |
| The list of 14 required modules for the B survey (after the final editing phase) | 118 OK, 1 skip (venv redirector) | `D:\OneCrewRuns\v23\b-evidence\green-round3-mandatory.txt` |
| The v1 modules call `Supervisor.reconcile` (parallel, workflow, discussion, solution_delivery, parallel_native, t08b, t18b). | 78/78 | `b-evidence\green-round3-reconcile-callers.txt` |
| Broad regression of 101 modules importing code B (above `72b1b22`) | 890 tests; 3 `test_provider_fallback` errors fixed (54/54 rerun), 1 environment-dependent error (`test_workspace_worker` assumes TEMP on C:, 12/12 when TEMP is on C:) | `b-evidence\broad-regression-101-modules.txt` |
| Broad regression of 492 tests after A1/A2 reviews r1 (tree changed during execution). | 2 errors of type T51b → Rebooting again on the current tree 4/4. There’s also 1 incorrect module name in my list. | `D:\OneCrewRuns\v23\logs\regress-r1.txt` |
| Gate snapshot 2.2 (286 checks) in the commit of the package | View the version in the checkout section (4.5) | — |

<a id="42-số-đo-ks-01--chi-phí-chọn-gói-khi-kho-tăng"></a>

### 4.2 Measurements KS-01 – Costs associated with choosing a package when the warehouse is expanded

`evidence/ks01-scale-4182ee5.json` (Completely commit `4182ee5`; 20% of the file is committed; 3 measurements taken, with minimum and maximum values recorded; The machine is shared among multiple users, and some processes run in parallel.)

| Project entry | Entry from another project | Wiki entry | Candidate | Package Selection(s) | `context.retrieve` 200 new entries / copy 2.2(s) |
|---|---|---|---|---|---|
| 100 | 0 | 0 | 100 | 0,06–0,10 | 0,05 / 0,06 |
| 1 000 | 1 000 | 200 | 1 200 | 0,33–0,38 | 0,08 / 0,09 |
| 5 000 | 5 000 | 1 000 | 6 000 | 0,78–0,90 | 0,15 / 0,22 |
| 20 000 | 20 000 | 2 000 | 22 000 | 2,5–2,7 | 0,54 / 0,67 |

The cost increases almost linearly with the number of items. The number of readings for package A1 (`41ad32e`, with heavier loaders) is 22,000 items for ranges 2,8–12,2. The new filter SQL doesn’t slow down more than 2.2 when reading 200 items. There is no separate index yet; no reduction in tokens or latency has been reported.

<a id="43-đối-chứng-ke-01-và-ke-02-claude-giả--claude-code-cli-thật-claude-haiku-5-5"></a>

### 4.3 Controls KE-01 and KE-02 (claude fake + Claude Code CLI real, `claude-haiku-5-5`)

KE-01 – same task, four conditions for wiki (`evidence/ke01-4182ee5.json`):

| Condition | Claude pseudo ×2 (fixed policy) | Claude is really ×2. |
|---|---|---|
| no wiki | 2 wrong (default value), need to redo | 1 result is incomplete. 1 file is not valid. |
| wiki right | Both runs passed immediately | Both runs passed immediately |
| old wiki (source changed → assigned as `lead`/`recheck`) | 2 is not misdirected, 2 is wrong | 2 errors occurred (used the old category, even though the label was `lead`). Checked for errors. |
| wiki sai (source unchanged) | Both runs were misled and the check caught the error | Both runs were misled and the check caught the error |

Prompt text: No wiki entries for 715. There are wiki entries for 2,863–2,927 (knowledge packages: 2,135–2,169).

KE-02 – The root A is self-documented; root B is reused. (`evidence/ke02-4182ee5.json`); details: [BAO-CAO-A2](BAO-CAO-A2-2026-10-28.en.md) §3. Claude is truly ×2 – the reused 2/2 is equivalent to root A. The source was changed: 2/2 is achieved; the source is read again. Retracted: the item doesn’t reach B. Fresh: 0/2 is achieved. Claude’s fake version in the “changed” category is tested using a double test. The limitations of this test are explained in BAO-CAO-A2 §3.

**How to interpret the results.** A correct wiki entry helped immediately. An incorrect entry consistently led the model astray, and only the node check caught the error. The `lead` label did not guarantee source verification. With stale KE-01 knowledge, 2/2 runs were misled in this measurement, compared with 0/2 in the A1 package and 1/2 in the uncommitted run. In the changed KE-02 case the model rechecked the source in 2/2 runs. One small task and a few runs provide no statistical basis for generalization. Across 2.3 there were 40 real `claude-haiku-5-5` calls via Claude Code CLI 2.1.286 using the machine’s signed-in subscription: 16 for A1, 8 for the first KE-02 run and 16 for the final measurement. The adapter removed the API key. No paid API was enabled and no task’s provider/model pin changed.

<a id="44-gói-thử-kiểm-từ-artifact"></a>

### 4.4 A set of tests and checks for artifacts.

Package `D:\OneCrewRuns\v23\pkg\onecrew-2.3.0.dev2-final`: built from clean commit `38981bd` (code identical to `bba3da6`) via `docs/v23/tools/build_milestone.py --milestone FINAL`; 27 files (26 lines in `SHA256SUMS` plus itself). Wheel `onecrew-2.3.0.dev2-py3-none-any.whl` SHA256 `68ee776e4262611f2369013b5d1a6ff075503f86ccdb83a41ad5b00f16b846f4`; wheel rolled back to `wheel/previous/onecrew-2.2.0.dev18-py3-none-any.whl` SHA256 `0346577e…ef9bd2`, identical byte-for-byte to the beta package. `manifest.json` → `claims` all `false` (not handed over, not Codex reviewed, not accepted, not released).

Artifact inspection results: 9/9 passed (28/10 20:03–20:04); `python -I` for Python 3.13.15; cwd and the working directory outside of the checkout directory; path with spaces separated; `LOCALAPPDATA` private; report `D:\OneCrewRuns\v23 thu final\verify\verify-report.json`, logs `D:\OneCrewRuns\v23\logs\verify-final-38981bd.txt`:

| Step | Result |
|---|---|
| V1: identity | 26 files match `SHA256SUMS`. There is no shortage or excess of files. The manifest is correct, and the hash values are also correct. |
| V2: installation | new venv (path with spaces), `pip install --no-index` → `2.3.0.dev2` |
| V3: module origin | `onecrew.v2.knowledge`, `wiki` – executors that load from the env variable. They don’t use the checkout function. `--help` has `wiki`. |
| V4: first task | `examples/first-task`: The engine is real. → ClaudeArtifact → Supervisor → Process `claude` is fake. The constraint `a-value` is `fact`/`applies`. The check confirms that everything is correct. The package is sealed properly. The wiki page remains unchanged. |
| V5: negative control | Sources outside the readership → not shared, no names given; sources that are changed → shared `lead`/`recheck`. There are 22 025 characters that exceed the allowed limit of 14 072. Therefore, the process should be stopped before reaching the model (`native_preflight`). Claude has been simulated 0 times. |
| V6 console cp1252 | `--help` exit 0; `wiki pages` in the correct Vietnamese title. |
| V7: revert to 2.2 | Wheel 2.2.0.dev18 is set to `plan show`, `engine state`. It exits from the V4 window with a status of 0. `compat scan` has no read block. The continue block `B1` is similar to the test window, as it is also recorded by 2.2. Finally, 2.3: `wiki show` is executed. |
| V8 two roots | root A (process 50248) publishes `verified`/`project` item while `approved` is still active, then accepted by owner fixture; root B new (process 51740) correctly receives that item as `fact`, declares usage, check passes; narrow root cannot read source → does not accept (`source_outside_read_scope`), fail; writing to ended root A is rejected; budget A unchanged (2 turns) |
| V9: takeover | controller `engine step` installs dead (exit 41) when worker + child is running; `onecrew executor recover` installs: `cleanup: confirmed`, no candidate, no replay; attempt settle `supervisor_interrupted`; next step holds node and then runs again 1 time (generation 1), `budget_reset: false`, 2 launches in total, 2 charging |

**Practice README** (the blocks PowerShell of `README.md` are almost identical; only the folder names have been changed. `D:\TamNT\Workspace\9.VMAgent\onecrew` – checking out the folders `onecrew/` and `onecrew.egg-info`. `LOCALAPPDATA`/`APPDATA` are separate. `D:\OneCrewRuns\v23 drill final\drill.txt` – logging. R1: Hash matches the manifest. R2: Verification process 9/9. R3: The path with spaces, installing wheels. `--help` is not required. `PYTHONUTF8` contains `wiki`. R4: Back to `2.2.0.dev18`. R5: Repeating `2.3.0.dev2` – 9/9 steps to exit 0.

### 4.5 Gate snapshot 2.2

Check the version in the checkout page.

<a id="5-cách-ly"></a>

## 5. Isolation

- **For 2.3:** worktree `wf-v23` (branch `claude/onecrew-2.3`), `wf-v23-a1`, `wf-v23-b`. All temporary directories, logs, packages, and test directories are located in `D:\OneCrewRuns\v23\`. The new environment is created in the test directory. Tests are executed using `TEMP`, `LOCALAPPDATA`, `APPDATA` separately. `D:\OneCrewRuns\v23\isolated\…` is not used. `CLAUDECODE`, `CLAUDE_CODE_CHILD_SESSION`, `ONECREW_ACTOR`, `PYTHONUTF8`, `PYTHONIOENCODING` are omitted, as they are only needed for the test process. The environment variables, hooks, registry, PATH, and provider configuration remain unchanged.
- **Beta 2.2 unchanged (verified):** package `D:\OneCrewRuns\wf-handover-34eb7c4-hs2` 687/687 lines in `SHA256SUMS` match, wheel `onecrew-2.2.0.dev18` SHA256 `0346577e…ef9bd2`, no files modified after 13:30 on October 28 (before starting 2.3); clean checkout `wf-codex` at `95bb7a6`.
- **Real ledger:** no 2.3 tool or test points to `state-v2-real` (searched all scripts); `%LOCALAPPDATA%\OneCrew\hook-projects.json` real contains only entries for other tasks (`signsdk`, `signsdk-hayhv` at 16:29 of another beta session, `cts-port`, `vimes.ehr`), no 2.3 trial project.
- **Process:** No processes are terminated except those created by test/probe itself. The reviewer confirms that no processes are left behind.
- **Limitations:** The machines used are shared among multiple users. They operate in parallel throughout the entire duration of the process. The measurement of time is somewhat inaccurate. No promises are made regarding “no impact on performance”.

<a id="6-review-độc-lập-agent-opus-55-chỉ-đọc-chạy-trên-bản-git-archive"></a>

## 6. Independent review (agent Opus 5.5). To be read only; runs on version `git archive`.

| Loop | Scope | Result |
|---|---|---|
| A1/A2 r1 | `e7a2aa9` | 33 discoveries (9 P1, 13 P2, 11 P3). The 21/23 probe is reappearing. Need to correct it in `a9b1d1d`. |
| A1/A2 r2 | `a9b1d1d` | 29/33 is closed; 3 P1 + 4 P2 gives `8709bfa`. |
| A1/A2 r3 | `8709bfa` | r2 is closed; 1 P1 + 2 P2 results in `1db1507`. |
| A1/A2 r4 | `1db1507` | **0 P1/P2**; 1 P3 document → `9307ade` |
| B r1 | `a34eb12` | 1 P1 (a copy of the state root, which kills the actions of the root itself), 2 P2, 7 P3 → `d55e4a7` |
| B r2 | `c690f3a` | F1–F6, F10 closed; 1 new P2 (Windows session ended → attempt stuck) + 3 P3 → `f38d118` |
| B r3 | `ee7d012` | **0 P1/P2**; 3 P3 → `3c393d0` |
| B r4 | `bba3da6` | Closed; 2 optional notes P3 (already a limit in B-NOTES §5) |

Review reports: `D:\OneCrewRuns\v23\review-a1a2*.md`, `review-b*.md`. Each finding was corrected by including a test result (red in the previous commit, green after correction). The tests conducted by the reviewer are listed in `tests/test_v23_review_r*.py` and `tests/test_v23_b_*.py`. Package A1 (`2.3.0.dev1`) was reviewed before r1, and errors were identified during the review process. It was decided not to use this package anymore (BAO-CAO-A1 §9).

<a id="7-blocker-thật-và-quyết-định-cần-chủ-sở-hữu"></a>

## 7. It’s a real blocker, and the decision needs to be made by the owner.

- There are no blockers within the authorized range: A1, A2, and B have all completed their tasks, and they have conducted self-checks.
- It does not fall under the authority of the issuer. For the owner/Codex: A comprehensive review of this package is required. Approval is needed. push/tag/publish. Use 2.3 in the actual records, or migrate the actual records.
- **There isn’t any decision that is currently blocking anything.**

<a id="8-dùng-lần-đầu-và-quay-về-an-toàn"></a>

## 8. Used for the first time, and returned safely.

1. The hash wheel and the checks performed on the package (`README.md` §1) are just for verification purposes. The checks are simply recorded in the working directory that you provide.
2. Create a new environment for testing purposes. Install `pip install --no-index` (`README.md` §2). Do not install it in the environment that is currently in beta mode.
3. It’s used in **replica** projects with a **separate root state**. It doesn’t use `state-v2-real` or the tables of the running tasks. `onecrew init` stores `%LOCALAPPDATA%\OneCrew\hook-projects.json` of the executor. So, for projects that have been initialized using 2.2, it’s sufficient to simply install the wheel in the env file.
4. The first task: `examples/first-task/` (template wiki page + contract + node). Examine the package using `onecrew wiki show`. Execute `engine step`.
5. **Return to 2.2:** To ensure that all attempts are completed. `pip install --force-reinstall` and 2.2 are within `wheel/previous/` (similar to the beta version’s settings). They are all stored in the same environment for testing purposes. `compat scan` is present in the previous version of the log, before using that log with 2.2. 2.2 doesn’t know the lifecycle of this information (the item has been marked as “not recovered”). It’s not possible to restore the unfinished attempts that are locked with `knowledge`. The attempt that was resolved by 2.3-B is still considered as `unresolved`. The V7 mechanism has been tested and is now functional again. Outside of this range, the log stored in 2.3 cannot be read by 2.2.

<a id="9-giới-hạn"></a>

## 9. Limitations

- The adapter has evidence of communication capabilities: it only interacts with native workers of the engine. Claude Code’s CLI is correct for the specified version 2.1.286. Subscriptions are not used, and there is no need for a fallback mechanism, which would incur costs. Codex/Kiro adheres to the constraints set by 2.2. Claude Code’s interactions are only read-only, using `onecrew wiki show|read`.
- Application = so blob on the worker’s view + type condition; the free text condition is always `unknown`. No semantic analysis is performed. The label `lead` does not ensure that the model can verify the source code (KE-01). `wiki show` has no nodes that are considered in the working tree.
- Claims are declared as follows: OneCrew checks for ID verification, checks the source and file permissions, and ensures that the checks are successful. It does not check whether the claims actually reflect what was claimed (`cause: not_established`).
- The cost of choosing the incremental package is linear (4.2). There is no index yet.
- Root is not running with updates enabled during the process. `context retrieve` (the raw reader 2.2) still processes all `context.entry` according to the old rules.
- B: Windows only; no background watchdog; stop/cap/deadline → hold node (takeover via revise); auto replay only if crash untriggered and scanned within cap window; exclusive by state root (copy/root moved only observes); 8.3 names rejected by shape; Job uses user default DACL; crash after worker done may rerun 1 provider call; intermediate build tokens (never handed off) stuck pending. Full: `B-NOTES.vi.md` §5.
- The test set uses `claude` as a dummy value. This is used to demonstrate the path, labels, and receipts. However, it does not demonstrate whether the model is using the correct knowledge.
