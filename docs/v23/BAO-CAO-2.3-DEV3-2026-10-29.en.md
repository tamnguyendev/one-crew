<a id="onecrew-23--bàn-giao-230dev3-sau-review-codex-a1--a2--b"></a>

# OneCrew 2.3.0.dev3 handover after Codex review (A1, A2 and B)

Writer: Claude (Opus 5.5), lead deployment 2.3, night 28–29/10/2026, according to night user directive 28/10 ("Continue to do OneCrew 2.3 until morning, prioritize correcting all finding Codex reviewed..."). This is an author's self-test plus independent review by agent, not Codex reviewed, not commissioned. Common roadmap not corrected; 2.3 not added to 92 beta tasks; not push/tag/publish. Pre-report (package `2.3.0.dev2`, Codex review milestone): [BAO-CAO-2.3-2026-10-28](BAO-CAO-2.3-2026-10-28.en.md).

**Correction 29/10 (after reviewing the Codex for this package):** The following two statements are longer than the actual behavior of the package `2.3.0.dev3`.
- §2, row P2-01 (“uses the same decision as the knowledge package”) applies only to the knowledge of project/root. `context retrieve`. It refers to the general record, which is used together during the lifecycle, without considering the conditions under which it can be applied. The general record `verified` still has the condition `platform: linux`. This condition still causes `verified` to appear on Windows, while `wiki show --plan` marks it as `not_applicable`. The code is reflected through CLI of wheel dev3, which has been installed (`D:\OneCrewRuns\codex-v23-dev3-review-20261029\installed-general-condition-*.json`). Therefore, P2-01 is not fully completed in this package.
- §1 and §8 (“Only the owner of U1 remains”) are incorrect. There are still errors in those sections.

The revised version, U1, and the replacement package `2.3.0.dev5` (the dev4 package is not delivered): [BAO-CAO-2.3-DEV5-2026-10-29](BAO-CAO-2.3-DEV5-2026-10-29.en.md). The details below remain unchanged from when dev3 was delivered.

**Version:** The version in `docs/` of the package represents the version at the time of package creation. The results of the package verification from the artifact, rehearsals, and gates (§5) are only available in the checkout version. After verification, the package does not self-certify itself.

| | |
|---|---|
| Code | `6a8421d` (local branch `claude/onecrew-2.3`, worktree `D:\TamNT\Workspace\11.OneCrew\wf-v23`); Codex review milestone `38981bd` |
| Version | `2.3.0.dev3` (package `2.3.0.dev2` remains the same, no overwriting) |
| Trial package | `D:\OneCrewRuns\v23\pkg\onecrew-2.3.0.dev3-final` (constructed from `0594a43`; the code is similar to that of `6a8421d`) |
| Wheel | `onecrew-2.3.0.dev3-py3-none-any.whl` SHA256 `30e6b7e67d7a2701451f460a2d4dbf5af824fc713d90b2a75eb539ff9ac0ec43` |

<a id="1-đã-sẵn-sàng-test-chưa-trong-phạm-vi-nào"></a>

## 1. What is ready to test?

Ready for Codex to review it again, and to test it on the project’s copies and the root state. (The scope is as described below.) Not yet ready for release or use in the actual ledger. All necessary checks have been completed.
- Verification from the artifact 11/11.
- Practice README 9/9, and the first task 23/23 from the package.
- The recursive call at the end of the code has been completed.
- The gate snapshot 2.2 on `0594a43` has completed its execution. **286/286 check passed** (2,097 tests completed, 0 skips, 0 errors).

The decision of gate is `refused`. Gate beta is also `refused`. This is because, during the development process, it’s not possible to achieve a satisfactory result without having actual feedback from the pilot. There are two groups of problems involved in this situation.
- There are 23 empty spaces that need to be filled by the owner, pilot, or provider. This is similar to the situation with each “beta version” of the system.
- Another issue related to 2.3 is related to the kit-guard. Three test files that were included in the kit 2.2 have been modified in branch 2.3. There are no exceptions for U1 (§5.5). This requires the decision-making by the owner of the kit (§8).

Scope of the test: A1 (reading wiki content, selecting/giving context with appropriate permissions, ability to apply it, handling edge cases, continued reading). A2 (writing with evidence, managing the lifecycle of objects, reusing objects through new roots/processes). B (cleaning up, ownership, safe handling of objects) – on **project copies and separate state roots**. Windows, native worker of the engine (Claude Code CLI 2.1.286, subscription). Practice using `claude` as a dummy. The first task in section B uses Claude Code CLI as a real tool. Not applicable to real databases or databases of running tasks.

<a id="2-ba-finding-codex-đã-khép-thế-nào"></a>

## 2. How the three Codex findings were resolved

Complete traceability: [HOP-DONG-2.3](HOP-DONG-2.3.en.md) §7.

| Finding | How was it fixed? | Failed before the fix | Passed after the fix |
|---|---|---|---|
| **P2-01** continuation package (`onecrew continue`) outputs old knowledge as verified | Continuation, `context retrieve`, and `wiki history` use the **same decision** as the knowledge package (`knowledge.for_root` on same `_collect`/`_decide`): items withdrawn/stored/replaced (even private notes replaced by new notes) do not appear; items with pinned files or changed sources no longer applicable, different root recorded newer version, or (record 2.3) unverifiable → `stale` with reason; `wiki history` records `superseded`. Item 2.2 keeps rule 2.2. History remains unchanged. | `tests/test_v23_codex_review` on `38981bd`: 3/4 cases P2-01 fail (log `D:\OneCrewRuns\v23\logs\codex-red-38981bd.txt`) | 4/4; V11 from package (§5) |
| **P2-02**: A limit of 2,000 pages. This eliminates any restrictions. `must` | All pages are checked for required items/alternatives. Items that exceed the limit are still assigned. Items that cannot be assigned are: pages with more than 2 items MB, not belonging to UTF-8/UTF-16, incorrect metadata, IDs that conflict with other content, items that don’t belong to any category, or items that cannot be read. Pages with a size greater than 256 MB also cannot be assigned. If there’s a record associated with an item, the page becomes unreadable. When a project has required knowledge points, the node is retained before calling the model, due to reasons specified in the page/line. Errors that result in the inability to access the content include: configuration files being missing, incorrect configuration settings, or pages that cannot be read. In such cases, a report `wiki.complete: false` is generated, along with an error message. Independent tasks are not blocked. If the requirements for readability are met, but the page still exceeds the limit, the node is retained as before. | 6/8 P2-02 failed on `38981bd` (2 tests were successful). | 8/8; V10 from the package (§5) |
| **P2-03**: The first task doesn’t run automatically from the package. | `examples/first-task/`: `contract.json`, `nodes.json`, `fake-policy.json`, README. The command block PowerShell is specific to this situation. The path lies within the package. Part A is tested against the dummy value `claude`. Part B uses the actual Claude Code CLI. `verify/first_task_drill.py` executes the commands of README correctly from within the package. | README is an old version from the dev2 package. The paths `../../tools/scenario_a1.py` and `../../HUONG-DAN-WIKI.vi.md` do not exist. There are 0 files for JSON, and 0 commands for `D:\OneCrewRuns\v23\p2-03\red\`. | Practice 23/23 on the test suite of the agent (`D:\OneCrewRuns\v23\p2-03\drill run 2`); in the final suite: §5 |

Independent Review of revision (agent Opus 5.5, probe recorded as test, run control on previous version): r1 on `581fbca` 18 points (11 P2, 7 P3; 6 caused by revision) → `989eb9c`; r2 10 points (3 P2, 7 P3; 4 caused by r1) → `522a6c9`; r3 3 P3 (caused by r2), 0 P1/P2 → `6a8421d`. No round has P1. Probe: `tests/test_v23_review_codex_r1.py` (25), `_r2.py` (14), `_r3.py` (4), all reached on `6a8421d`. Report: `D:\OneCrewRuns\v23\review-codex-r1.md`, `-r2.md`, `-r3.md`.

<a id="3-a1a2b-còn-requirement-nào-chưa-đạt"></a>

## 3. A1/A2/B Are there any other requirements that haven’t been met yet?

There are no more requirements related to A1, A2, or B that haven’t been met within the scope of the contract ([HOP-DONG-2.3](HOP-DONG-2.3.en.md) §4, §7). The limits have been clearly defined in §9 of the dev2 report, and also in `README.md` of the package. This is a change compared to the dev2 version.

- **A1-R3** (no silent constraint removal): dev2 build wrong on page limit (P2-02) — now passes, even for broken/encoded/derived/copy pages (3 review rounds).
- **A1-R4, A2-R5, A2-R6, A2-R8** on the **continuation** path: dev2 was incorrect (P2-01) — now passing.
- A1-R9: The contract requires 1k/10k/50k items. Currently, there are 100 → 52,000 items, and 1,001 → 10,001 pages (§5.4).
- A1-R10, PK-R1: The dev2 version lacks the first task template (P2-03). It’s now fixed, and there’s also a test run from the package.
- **B-R1…R7**: unchanged. The regression is performed at the end of the code.

<a id="4-tái-dùng-và-code-mới-đợt-này"></a>

## 4. Reused and new code for this round

- No additional kho/ledger/engines are added. The changes are made on `onecrew/v2/wiki.py`, `knowledge.py`, `context.py`, and `evidence_cli.py`. The package continues with `resume_pack`. The selection set is reused for A1/A2.. There is no change to the schema, and no additional event types are added.
- New tests: `tests/test_v23_codex_review.py` (12), `_review_codex_r1/r2/r3.py` (43). Tools for packaging: `docs/v23/tools/scenario_codex.py` (V10, V11), `first_task_drill.py`, `make_fake_claude_wheel.py`; `measure_scale.py` plus 10k/50k, along with the number of pages in the sequence.

<a id="5-gói-kiểm-từ-artifact-gate"></a>

## 5. Package, check from artifact, gate

<a id="51-gói"></a>

### 5.1 Package

`D:\OneCrewRuns\v23\pkg\onecrew-2.3.0.dev3-final`: 34 files (33 lines `SHA256SUMS` + itself). `manifest.json` → version `2.3.0.dev3`, commit `0594a43`, wheel SHA256 `30e6b7e6…ac0ec43`. The wheel is returned to `onecrew-2.2.0.dev18` SHA256 `0346577e…ef9bd2` (same as each byte of the beta package). `claims` is all `false`. Package `2.3.0.dev2` remains unchanged (`onecrew-2.3.0.dev2-final`, codex review milestone).

<a id="52-kiểm-từ-artifact--1111-đạt"></a>

### 5.2 The artifact has been checked. — 11/11 has been achieved.

29/10 00:38–00:44, `python -I` of Python 3.13.15. The working directory is `D:\OneCrewRuns\v23 thu dev3\verify` (separated by a space). There are also separate directories `LOCALAPPDATA`/`APPDATA`. Reports are `D:\OneCrewRuns\v23 thu dev3\verify\verify-report.json`, and logs are `D:\OneCrewRuns\v23\logs\verify-dev3-0594a43.txt`.

| Step | Result |
|---|---|
| V1: identity | 33 files match `SHA256SUMS`. There is no shortage or excess of files. The manifest is correct, and the hash values are also correct. |
| V2: installation | new venv (path with spaces), `pip install --no-index` → `2.3.0.dev3` |
| V3: module origin | `onecrew.v2.knowledge`, `wiki` – executors that load from the env variable. `--help` has `wiki`. |
| The first V4 task (fixture pipeline) | The engine is actually ClaudeArtifact. Then, there’s the supervisor. The process `claude` is fake. The constraints `a-value` are related to `fact`. The check confirms that everything is correct. The package is sealed properly. |
| V5: negative control | Sources outside of the scope of authority → no transfer, no mention of names; source replacement → `lead`/`recheck`; mandatory 22 025 characters beyond the limit of 14 536 → stop before the model. |
| V6 console cp1252 | `--help` exit 0; `wiki pages` in the correct Vietnamese title. |
| V7: revert to 2.2 | Wheel 2.2 can be read as a V4 file. (`plan show`, `engine state`, `compat scan` have no read values. The continue block is similar to the reference file (2.2). 2.3 is also executed again. |
| V8 two roots | root A (process 12716) declares target `verified`/`project`; root B new (process 49184) uses correct target `fact`, passes; narrow root not accepted; write to ended root rejected |
| V9: takeover | real dead controller (exit 41); `executor recover` clean confirmation; hold node and run again 1 time (generation 1), 2 launches, 2 charging |
| **V10 is mandatory (P2-02)** | 2,000 pages remain before reaching the page with the constraint `a-value`. In this case, the node continues to run. The pages without constraints are not subject to the constraint UTF-8 → stop before the model (`native_preflight`, Claude simulated 0 times). If the optional page fails, then the node continues to run. The results are recorded as `wiki.complete: false`, `unreadable: 1`. |
| **V11 continues (P2-01)** | CLI writes `continue --json` and `context retrieve` into `verified`. Then, `stale` (“a.txt changed since blob…”) is written when a.txt changes. The individual notes are not displayed. `wiki history` writes `superseded`. The new notes are still `verified`. The notes from the root are not displayed either. |

<a id="53-diễn-tập"></a>

### 5.3 Practice sessions

- **README of the package — 9/9** (the blocks PowerShell are nearly identical; cwd `D:\TamNT\Workspace\9.VMAgent\onecrew` is available for `onecrew/` and `onecrew.egg-info`); `LOCALAPPDATA`/`APPDATA` are separate; log `D:\OneCrewRuns\v23 drill dev3\drill.txt`: hash match, check 11/11, venv with a space, then wheel + `--help` with `wiki`. Back to `2.2.0.dev18`, and then `2.3.0.dev3`.
- The first task from the package is 23/23 (`verify/first_task_drill.py` operates correctly on the blocks PowerShell of `examples/first-task/README.vi.md`. The new environment is `claude`. The package remains unchanged; the log is `D:\OneCrewRuns\v23 task dau tien dev3 ai\drill\first-task-drill-log.json`. The only step that needs to be changed is the evaluation of the plan. The command `onecrew owner approve` in README was rejected during the session AI (as designed). Instead of evaluating the plan, it’s better to evaluate the fixture in the temporary logbook and record it as `substituted`.
- It should be noted that this iteration was not used as evidence. The first iteration (`D:\OneCrewRuns\v23 task dau tien dev3\drill`, 21/21) was executed, with the flag variable AI being set to a certain value. However, the command `owner approve` of README was not actually executed in the “temporary log” of the iteration. It wasn’t a real decision made by the owner of the process. It was simply executed again, following the correct sequence of steps (23/23 above).

<a id="54-test-và-số-đo"></a>

### 5.4 Testing and measurement

| Run | Result | Source |
|---|---|---|
| Regression on final code `6a8421d`: all `tests/test_v23_*` tests (including 55 from Codex negative controls and three review rounds), plus `test_g1_core`, `test_wf_r03a_executors`, `test_wf_r02_resume/retrieval/boundaries`, `test_wf_r06_learning`, `test_wf_r07_localization`, `test_wf_r7_t46a/t46b`, `test_wf_node_learning`, `test_wf_runtime_unknowns`, and `test_wf_w49b/w50a_evidence` | 268/268 passed, 0 skipped. `test_wf_r7_t51b` initially failed to import because the run left `tests` out of `PYTHONPATH`. Its rerun passed 4/4. | `D:\OneCrewRuns\v23\logs\final-regress-6a8421d.txt`, `final-t51b-6a8421d.txt` |
| Gate snapshot 2.2 (286 checks) on `0594a43` | 286/286 Passed the check (217 module runs, 2,097 tests, 0 skips, 0 errors). Decision made for `refused`: 23 empty spaces (similar to beta version). Also, the kit-guard was used (3 tests were corrected). | §5.5 |

KS-01 (Choose the package, seconds, and min-max values for the 3 iterations. Measure the **parallel** code.) `38981bd` And new code… `0594a43` At the same time, the machine is running in gate mode. Therefore, the absolute number is higher than that in normal mode. `4182ee5` When the machine is free—22,000 items at that time. 2,5–2,7 s):

| Kho | Old Code `38981bd` | New Code `0594a43` |
|---|---|---|
| 100 items | 0,18–0,30 | 0,18–0,36 |
| 1,200 items | 0,78–4,5 | 0,84–4,6 |
| 6,000 items | 1,8–6,6 | 1,9–6,7 |
| 11,000 items | 5,3–10,5 | 5,4–10,1 |
| 22,000 items | 8,9–10,4 | 9,0–11,5 |
| 52,000 items | 20,7–27,3 | 21,3–28,1 |
| 2,001 pages on Wiki. There are restrictions on the last page. | 0,6–5,2 – **It’s a binding constraint.** | 0,9 – It represents a constraint in the communication process. |
| 10 001 trang wiki | 1,4–5,1 – **It’s a binding constraint.** | 3,1–10,1 – This represents a communication constraint. `wiki.not_read: 8000` |

The new code isn’t any slower than the previous version, in the same range of page sizes. However, for wikis with more than 2,000 pages, the speed is slower because all pages need to be scanned. This is an improvement over version P2-02. Source: `docs/v23/evidence/ks01-scale-0594a43.json`, `ks01-scale-side-38981bd.json`. There is no indexing system; every time the page is read, the entire page has to be read again.

KE-01/KE-02 on `0594a43` (Claude fake + Claude Code CLI real `claude-haiku-5-5`, subscription, no API fees): The knowledge package is identical to that of `4182ee5` (2 135/2 with 169 characters; KE-02 2 484/2 with 526 characters). The results are either correct or incorrect, depending on the conditions. Otherwise: KE-01 “No wiki” for the real Claude 2/2 is retained (invalid file list). Source: `docs/v23/evidence/ke01-0594a43.json`, `ke02-0594a43.json`. Number of calls to the real provider tonight: 16 (KE) + 1 unexpected call from agent P2-03 (22,7 s, sample data; not counted as evidence).

### 5.5 Gate snapshot 2.2

29/10 00:45–04:19 (3 hours and 34 minutes; the machine is currently under load during another session). The command `wfkit.development_gate snapshot` operates on the commit `0594a43` (code = `6a8421d`) within a separate worktree.
- Result: `D:\OneCrewRuns\v23\gates-tmp\wf-snapshot-gate-20261029-0594a43` (`decision.json`, `gate\kitguard.json`, `gate\receipts\`, `gate-run.log`).
- Command log: `D:\OneCrewRuns\v23\logs\gate-snapshot-0594a43.txt`.

- **Snapshot:** `intact: true` (The code tree and documentation files remain unchanged during execution); build `dirty: []`; Python 3.13.15.
- **Check:** 286/286 has a receipt. `failed: []`: 217 runs on different modules. 2,097 tests were successful. 0 skips occurred. 0 errors were reported. All receipts include the commit `0594a43` and the wheel of the gate.
- The wheel of the gate is different from the wheel of the package in terms of bytes. However, they are similar in terms of content. The gate always generates its own wheel based on the snapshot.
  - Wheel of the gate: `bc43c37e47458fa73ca03440942c6b9d2f3e6f8f494b4236b24935de41cb19ff`; erected at 00:45.
  - The wheel of the package is `30e6b7e6…ac0ec43`. The structure 00:38 is built using `build_milestone.py`.

  Both wheels commit to `0594a43` and version `2.3.0.dev3`. The files within 132/132 are identical byte-for-byte. The only difference lies in the time stamp when they were recorded in the zip file. Gate runs on wheel `bc43c37e…`. The artifact (§5.2) and the training process (§5.3) run on the wheel of package `30e6b7e6…`.
- **Installation and source code:** The wheel is installed in the environment of the gate. The module is loaded from the environment. The checkout fails, just as expected (`gate\install.json`).
- **Self-check documentation T38a:** passed, 155/155 negative controls and 18/18 controls (block `482bf8a3…`). The `document-selfcheck` issue of beta gate `34eb7c4` is resolved.
- **Decision gate: `refused`. 24 issues:**
  - There are 23 empty fields that need to be filled in: 13 `acceptance-partial` (R01–R08, RP, RX1, RX2) and 10 `acceptance-blocked` (PL, RP). Each of these empty fields requires action from the owner: either issuing a command to complete the task, or using a pilot, or contacting the external provider (W45). The content of each field is similar to the corresponding beta value (`D:\OneCrewRuns\wf-handover-34eb7c4-hs2\gate\decision.json`). No empty fields can remain unfilled during development.
  - **1 new issue: `kit-guard`.** The kit 2.2 has the hash values of the tests that have been passed. Branch 2.3 has corrected 3 files that were marked as “pinned”. All three changes are from before the Codex review period, and they are all part of the dev2 package.

| File ghim | Release | Fix commit | Why make changes? | Oracle |
|---|---|---|---|---|
| `tests/test_g1_core.py` | PL | `f045a0b` | Version `2\.2\.0\.dev\d+` → `2\.3\.0\.dev\d+` | The other constraints of the metadata remain unchanged. |
| `tests/test_wf_r03a_executors.py` | R03 | `72b1b22` (2.3-B) | `executor list` Now, there are 2 more executor runtimes available for the engine to use when it starts up. | It still matches the list correctly. |
| `tests/test_wf_r7_t51b.py` | R02 | `3d96f5b` (2.3-A1) | The filter for projects now includes an additional layer SQL. Mutations that remove both layers are also considered. Additionally, tests are conducted to verify that each layer can maintain its own integrity. | tighter |

  No file has been updated by Oracle. But since this kit doesn’t have any exceptions for U1, it refuses to update those files. That’s just how it’s designed. Reverting these files to version 2.2 doesn’t solve the problem. In version 2.3, those three checks will still fail due to version 2.3. The new list of executors and the class mutation no longer reveal any data. Therefore, there’s no technical way to fix this problem without the owner’s permission.

  I didn’t create any exceptions for U1, and I didn’t modify the manifest of the kit either. This requires the owner’s approval (§8). The date R00 (`tests/test_wf_plan_names.py`) has been changed, just like in the beta version. This change is also accepted by the namespace lineage, just like in the beta version (`lineage_valid: true`).
- **Gate baseline on `38981bd`:** It remains at 155/286. No decision is made; therefore, it is not considered to be achieved.

<a id="6-cách-cài-và-chạy-task-đầu-tiên"></a>

## 6. How to install and run the first task

Per `README.md` of the package and `examples/first-task/README.vi.md`: verify wheel hash, run 11-step verification kit, create new venv (arbitrary path), `pip install --no-index` wheel, execute first task part A (fake claude) then part B (real Claude Code CLI logged in with subscription; plan approval `onecrew owner approve` run by owner in their terminal). Return to 2.2: wheel `wheel/previous/` (identical byte-for-byte to beta package).

<a id="7-bảo-toàn-beta-và-cách-ly"></a>

## 7. Beta conservation and isolation

- The “Beta” remains unchanged. 29/10 ~01:30**Packages** `D:\OneCrewRuns\wf-handover-34eb7c4-hs2` 687/687 stream `SHA256SUMS` Latest files, updated files. 28/10 12:34; wheel `2.2.0.dev18` SHA256 `0346577e…`; checkout `wf-codex` Clean in… `95bb7a6`.
- **Real environment:** `%LOCALAPPDATA%\OneCrew\hook-projects.json` remains unchanged from 28/10 to 16:29 (during another beta phase). There are no test projects related to 2.3. PATH, registry, provider configuration, hooks, or the executable itself remain unchanged. None of the tools related to 2.3 use `state-v2-real`. Both mentions refer to warnings/stoppages.
- The isolation of each run: worktree (`wf-v23`, `wf-v23-ft`, `wf-v23-r2`, `wf-v23-r3`); the temporary worktree that has been deleted. The new env in the checkpoint directory is `TEMP`/`LOCALAPPDATA`/`APPDATA`. It’s a temporary environment only for the test process.
- **Process:** The process stops when I run it myself. The gate baseline is at `38981bd`. Both 155/286 and `D:\OneCrewRuns\v23\logs\gate-38981bd-stopped.txt` pass; there is no decision made – therefore, it’s not considered a successful outcome. The three regression steps are also stopped. The regression steps that are stopped result in a series of errors, such as `0xC0000142`. Git cannot start up when the process is stopped. This isn’t a product-related issue, so it shouldn’t be considered a valid result.
- **Observation limits:** The machines are shared among different users. Time measurements are affected by noise. There is no guarantee that this will not affect performance.

<a id="8-quyết-định-cần-chủ-sở-hữu"></a>

## 8. The decision needs to be made by the owner.

- **It is necessary to make a decision regarding the exceptions for the kit-guard for the 3 test pins (5.5).**
  - What is being changed: three records of U1 are recorded (the old hash values are replaced with the new ones). This is done for `tests/test_g1_core.py`, `tests/test_wf_r03a_executors.py`, and `tests/test_wf_r7_t51b.py`. This process only occurs on the branch 2.3.
  - Why? This test 2.2 checks the version of 2.2, the list of executors of 2.2, and a mutation in a class. 2.3 changes exactly those three things.
  - Impact: It runs back to the gate (~3,5 h). After that, the gate only has 23 empty spaces left, just like in beta.
  - No changes: beta and the kit of `wf-codex`. Other tests, oracle.
  - Risk: If not checked, gate 2.3 will always be in `refused` state due to the kit-guard mechanism. The Codex can still perform its review functions.
  - I haven’t done anything related to this yet.
- In addition to the above, no other decisions have been made that could hinder the work within the scope of the delegated authority.
- It is the responsibility of the owner/Codex (apart from the rights already granted): to send the Codex back for review. `2.3.0.dev3`; Evaluation/Review; push/tag/publish; Used 2.3 It’s really good to have a list of things to do. Or, rather, it’s a good idea to keep a list of things that need to be done.
- Record for the owner to know: a rehearsal run `owner approve` on the temporary ledger (§5.3); an unintended real Claude run by agent P2-03 (§5.4).
