<a id="onecrew-23--bàn-giao-230dev5-sau-review-codex-dev3"></a>

# OneCrew 2.3.0.dev5 handover following Codex’s review of dev3

> **Correction (29/10, after Codex review of this package).** §1 states "the local part is closed". That statement is **incorrect**: Codex review of dev5 found 4 local P2 errors.
> - P2-A: The script attempts to report `D:\OneCrewRuns\v23\thu-goi-dev5.ps1` as having achieved success using the old log format.
> - P2-B: There are two projects that use the same `--key` for the general record. Section 4 below lists this error as a limitation. However, it’s actually a local error that hasn’t been fixed yet.
> - **P2-C:** `.env.example` acts as a verifier for the documents related to the suspension process.
> - P2-D: `[S1][S2]` is reported as a reference link that is missing.
>
> The four errors have been corrected in `2.3.0.dev6`. See [BAO-CAO-2.3-DEV6-2026-10-29](BAO-CAO-2.3-DEV6-2026-10-29.en.md) for more details. The rest of this report remains unchanged and will continue to serve as a reference document.
>
> The owner of the device, Dev5 (5.3), kept it as evidence. Please note the exact details:
> - The package verification has reached 12/12.
> - The first task has 21 mandatory steps that must be completed. Additionally, there are 2 steps that are only used to record information.
>
> `owner_step_mode=real` only proves that the command `onecrew owner approve` actually runs on the **mock database**. The worker remains `claude`, a dummy entity. In the iteration AI, there are 23 required steps. This is because the polling step is replaced by three check/fixture steps. None of these iterations involve any actual provider operations, evaluations, or polling on the real database.

Writer: Claude (Opus) 5.5), Implementation Points 2.3, 29/10/2026According to user instructions 29/10 “Continuing to improve.” OneCrew 2.3 The results from Codex review dev3… This is the author’s own review. It isn’t yet a final review by Codex. The overall roadmap and the 92 beta tasks haven’t been changed. push/tag/publishThis time, no actual provider was called. Previous reports: [BAO-CAO-2.3-DEV3-2026-10-29](BAO-CAO-2.3-DEV3-2026-10-29.en.md) (Added corrections at the beginning.) Package `2.3.0.dev4` It has been built and tested, but it has not been handed over yet. It’s still in the process of being reviewed and corrected for any errors that may exist. (§)2.2Its draft version: [BAO-CAO-2.3-DEV4-2026-10-29](BAO-CAO-2.3-DEV4-2026-10-29.en.md).

Which version: The version in `docs/` of the package is the one at build time: §1, §5 and §7 (the "later") are only available in the version in checkout `D:\TamNT\Workspace\11.OneCrew\wf-v23\docs\v23\BAO-CAO-2.3-DEV5-2026-10-29.vi.md`, written after checkout. The package does not certify itself.

| | |
|---|---|
| Code | Fix P2 at `6a8e400`. Fix it again after an independent review at `9a2b453`. Set U1 at `26a51c5`. The package tool (V12) is located at `a276462` + `cecc09b`. The local branch is `claude/onecrew-2.3` (worktree `D:\TamNT\Workspace\11.OneCrew\wf-v23`). The Codex review milestone is `0594a43` (package `2.3.0.dev3`; remain unchanged). |
| Version | `2.3.0.dev5` (package dev2/dev3/dev4 remains the same, no overwriting) |
| Trial package | `D:\OneCrewRuns\v23\pkg\onecrew-2.3.0.dev5-final` (commit, wheel and hash: `README.md`, `manifest.json` of package) |

<a id="1-đã-sẵn-sàng-test-chưa-trong-phạm-vi-nào"></a>

## 1. What is ready to test?

Ready for Codex review again. Within the scope of the following sections: The local part has been completed on the snapshot `b3ecc57`. All evidence related to the final package `2.3.0.dev5` (wheel `da500499…`) is also complete. The gate 2.2 on that snapshot is 286/286. The decision `refused` was made because 23 empty spaces were filled in like in the beta version. There are no more issues related to kit-guard. This is an internal review by the author, not approved or released by Codex. What remains to be done: F4 (§4) and the items in §8.

Test scope as dev3: A1, A2, B on private project copy and root state, Windows, native worker of engine (Claude Code CLI 2.1.286, subscription); manoeuvre using pseudo `claude`. Not for real or task windows.

<a id="2-p2-của-review-codex-dev3-tri-thức-general-và-khả-năng-áp-dụng"></a>

## 2. P2 of Codex dev3 review: general knowledge and applicability

<a id="21-lỗi-codex-và-bản-sửa-đầu"></a>

### 2.1 Errors in the Codex and the proposed corrections

**Error (Codex, 29/10):** On Windows, a general record `verified` occurs under certain conditions `platform: linux`.
- `wiki show --plan P1` marks it as `not_applicable`;
- `context retrieve --scope general` and `context retrieve --plan P1 --scope general` still pay `label: verified`, `stale_reason: null`.

Codex replayed via CLI of wheel dev3 installed (`D:\OneCrewRuns\codex-v23-dev3-review-20261029\installed-general-condition-probe.json`, `-control.json`).

Cause: `context.judged` (code dev3 `onecrew/v2/context.py:389`) only takes the review result of `knowledge.for_root` for scope item `project`. Item `general` is only compared to `knowledge.status_by_id` (`context.py:376`), i.e. life cycle (recall, storage, replacement), no review of condition or certainty. Report dev3 §2 so claims wider than real behavior.

**Fix (smallest solution, same reviewer, no extra selector or archive):**
- `onecrew/v2/knowledge.py:1222` `for_root` → `_for_reader` (`:1246`) considering the general record (`:1254`), which is equal to `_collect`/`_decide` of the knowledge packet, for the reader:
  - root of `--plan`;
  - or, when there is no `--plan` (`:1235`), the project has no root: no files, no nodes, the environment is the running process (`_environment`, `:116`).
- The review results of each root are remembered in the command memo (`:1273`), so `--plan` does not review the same root twice.
- The general record does not pass through the "root other than the newer record" branch (`:1259`), which is only for the root's knowledge.
- `onecrew/v2/context.py:358` `judged(…, plan=)` uses those results for the general purpose (`:374–377`, `:396–397`). A record 2.3 that does not meet the criteria for evaluation (i.e., it’s an error, not present in the results, or its ID coincides with that of another record) never appears as such (`:413`).
- `onecrew/v2/evidence_cli.py:109` passes `--plan` onto `judged`.

Post-edit behavior, in all forms `context retrieve` returns general scope (no/yes `--plan`, scope `general`/`both`, yes `--revision`):

| General-scope record | `wiki show --plan` | `context retrieve` |
|---|---|---|
| Condition false here | not assigned (`not_applicable`) | `stale`, "not applicable now: platform is win32, the entry holds for linux" |
| uncheckable condition (`model` without node, literal condition) | `lead` | `stale`, "cannot be checked now: …" |
| Condition true | `fact` | `verified` (unchanged) |
| It has been withdrawn/ replaced (including those that are not readable due to the format of the file). | Do not provide it. Or `lead` if the reader cannot read the alternative version of the text. Rule R3-2. | It doesn’t appear to be readable for anyone to read. `wiki history` holds `withdrawn`/`superseded` with the original labels. |
| Written with 2.2 (text condition, not evaluated by 2.2) | `lead` | Retain the 2.2 label under the existing R2-09 compatibility rule |
| There are discrepancies between the knowledge represented by these records and other records. For example, two projects use the same `--key` for their general records. | The latest version is the candidate. | The version is not evaluated: `stale`. “Not judged: Another record (event N) has the same knowledge ID…” – This version never becomes active. |

The original label stays at `stored_label`; source and condition remain the same. Project item, read permissions, project/root isolation, lifecycle and `onecrew continue` (project scope only) remain the same.

**Negative control red → green (same data, same expectation):**

| Run | Failed on dev3 | Passed after the fix |
|---|---|---|
| `tests/test_v23_codex_review_dev3.py` (8 tests via `onecrew.v2.cli.main`, temporary ledger) | code dev3 (= `0594a43`): 4 negative controls failed, 12 subtests, all `'verified' != 'stale'`; 4 controls passed (`D:\OneCrewRuns\v23\dev4\logs\red-0594a43.txt`) | `6a8e400`: 8/8 (`D:\OneCrewRuns\v23\dev4\logs\green-dev3tests.txt`) |
| CLI of wheel installed in clean venv outside checkout, `scenario_codex.py general`, oracle `verify_milestone.general_problems` | wheel dev3 package `30e6b7e6…ac0ec43`: 8 errors, correct those two records in 4 formats; all controls reached (`D:\OneCrewRuns\v23\dev4\cli red dev3\general-cli.json`) | wheel development `dfcc9c62…` (not artifact delivery): reaches (`D:\OneCrewRuns\v23\dev4\cli green dev\general-cli.json`); on the wheel of the package: step V12 (§5) |

<a id="22-review-độc-lập-bản-sửa-đầu-và-sửa-lần-hai"></a>

### 2.2 Independent review of the first and second rounds of revisions.

An Opus agent 5.5 performs a review on `6a8e400` (only reads the code and runs probes on the temporary logs. The probes also run on the code that has been corrected in `1a68ce3`, in order to separate new errors from old errors). Report: `D:\OneCrewRuns\v23\review-dev4\review-dev4.md`. The probes are kept as `tests/test_v23_review_dev4.py` (20 probes by the reviewer + `r03b` symmetric probes).

| Points | Level | Old vs. New | Content | Fixed at `9a2b453` |
|---|---|---|---|---|
| F1, F1b | P1 (reviewer), P3 | New, because of `6a8e400` | The general record is replaced by a project record that contains the file name (`stale`). This happens when there is no `--plan` (the reader isn’t a root user and therefore cannot read the file). Or, it happens when the plan doesn’t allow the replacement file to be read. | `context.judged` Consider the lifecycle of the project before using it for common purposes (`context.py:400`): It doesn’t appear to be available anymore. It’s not visible to anyone who reads this information. |
| F2 (r02a), r03, r03b | P1 | Old (also incorrect before the revision) | Another record has the same “borrowed” ID. This record is only valid on Linux. On Windows, `verified` is not valid. | The results of the evaluations for `version` and `scope` are only applicable to the exact record that was evaluated (`knowledge.py:1257`). They apply only to that specific record (`context.py:402–405`). |
| F3 (r02b, reasons for it) | P2 | New, because of `6a8e400` | The recorded version is valid `stale`, for reasons related to the other recorded versions. | As mentioned above: the reason for this is that “not judged: another record… has the same knowledge ID”. |
| F4 (r02b, r02c, r02d) | P2 | Old | Both projects use the same `--key` for their general records. They share the same ID. In other words, one project’s records affect the records of the other project. The records of the second project cannot be retrieved from the first project’s records. | It hasn’t been fixed yet. It’s still considered a potential failure during testing. This is noted in section 4. |

Second review, only the fix for `9a2b453` (same agent): **no new points**. Five additional probes (d01–d05: corrected versions after recall/storage, updated by a different root, reverted to the old version) all passed and were merged into the same test file. Known behavior per rule F1b: if a general record is replaced by a conditional project record with an incorrect condition here, the general record does not appear to all readers while the replacement shows as `stale`, so `context retrieve` has no current entry for that topic (`wiki show` still lists the general record as the reference). No entry is incorrectly displayed as current truth.

Red → Green. The same test, and the same expectations.
- **Reviewer’s tests** (`tests/test_v23_review_dev4.py`, 26 tests after adding d01–d05):
  - On `6a8e400`: 13 subtests failed (r01, r01b, r01c, r02a, r03, r03b). 3 failures were expected (`D:\OneCrewRuns\v23\dev5\logs\review-probes-6a8e400.txt`).
  - After corrections: everything is correct. The remaining 3 expected failures belong to the F4 group (`review-probes-fix.txt`).
- **CLI of the wheel has been installed**, along with `scenario_codex.py general` (plus the F1 category). And also, there’s an oracle involved.
  - wheel dev3 package `30e6b7e6…`: 8 errors (P2 Codex);
  - wheel dev4 package `b3a63d1f…`: 2 errors (F1, no `--plan`);
  - The wheel was developed from the Dev5 tree. It’s already completed.

  The results are shown in `D:\OneCrewRuns\v23\dev5\cli red dev3`, `cli red dev4`, `cli green dev`. On the wheel with the package dev5, it’s step V12 (§5).
- **Gate on `84940f7` (dev4 package):** I stopped it at 10:55 upon finding a bug; not counted as passed (`D:\OneCrewRuns\v23\dev4\logs\gate-84940f7-stopped.txt`). Before stopping, `R01/check.release_bundle` had 1 test fail, `test_e10…live_files_are_unchanged`: the hash of the **real ledger** `state-v2-real` changed during the test run, because another real write recorded to the ledger at 10:36:43 within the test window (query is read-only, counts only event types). This test is tuned so the gate never writes real files; it cannot distinguish who wrote them. Not a bug in 2.3, but still a check fail.

## 3. U1

Directive 29/10 Section 3 permits recording a narrow-scope U1 exception on branch 2.3 for exactly three Codex changes reviewed via diff. The current mechanism supports delegation: U1 is a file `wfkit/u1/<id>.json` with `authorized_by`, not an owner command on the ledger. Therefore, I recorded it, and no owner step was altered.

| U1 | File | Old → new hash (CRLF read as LF) | Fix commit | Reason |
|---|---|---|---|---|
| `U1-20261029-V23-PIN-1` | `tests/test_g1_core.py` | `8e824df8…` → `1d454de4…` | `f045a0b` | line version `2.2.0.devN` → `2.3.0.devN` |
| `U1-20261029-V23-PIN-2` | `tests/test_wf_r03a_executors.py` | `c02af0a5…` → `6fc526c5…` | `72b1b22` | real executor list (add 2 runtime executors), still matches the whole list |
| `U1-20261029-V23-PIN-3` | `tests/test_wf_r7_t51b.py` | `ee3f22ce…` → `10023df8…` | `3d96f5b` | Mutant removes both filter layers. Add controls to show each layer still works independently. |

Before writing checked:
- The hash of version `95bb7a6` and the current version match kit-guard;
- each file has only one correct commit from `95bb7a6`;
- diff does not delete checks, does not open oracle, does not make other changes.

Each record states `authorized_by` = directive 29/10 ( verbatim quote) and specifies that it is not the owner's direct signature, not the acceptance. Kit-guard development of gate: before writing rejects exactly 3 files, after writing pass (`D:\OneCrewRuns\v23\dev4\u1\kitguard-before.json`, `kitguard-after.json`). No U1 for other files. Do not change manifest kit, acceptance criteria or checkout `wf-codex`.

<a id="4-a1a2b-còn-requirement-nào-chưa-đạt"></a>

## 4. A1/A2/B Are there any other requirements that haven’t been met yet?

- **A1-R4, A2-R2** (history ≠ current application; project/general conditional): at dev3 wrong on line `context retrieve` for record general (§2); now reached.
- Left as dev3 §3 report. The root spaces thu/pilot/provider of 2.2 (Partial/Blocked) remain the same: this turn there is no new evidence for them.
- The old empty space remains open (F4, §2.2): Two projects that use the same `--key` for their general records have the same ID. As a result, one project’s changes affect the other project’s state. The second project cannot retrieve its own state. After fixing this issue, this situation won’t occur anymore. The default key consists of the project’s ID. This only happens when `--key` is set to the same value. It’s necessary to adjust the ID according to the project’s needs (changing the ID for retrieval/ replacement, history, receipt), so that the version is updated accordingly.
- Specify limit: general item in 2.2 keeps label 2.2 in `context retrieve` (uncheckable free text condition; knowledge package considered as clue). Cost of additional consideration for general record when there is no `--plan` not measured separately.

<a id="5-gói-kiểm-từ-artifact-gate"></a>

## 5. Package, check from artifact, gate

<a id="51-gói"></a>

### 5.1 Package

`D:\OneCrewRuns\v23\pkg\onecrew-2.3.0.dev5-final`: 40 files (39 lines `SHA256SUMS` + itself). `manifest.json` → version `2.3.0.dev5`, commit `b3ecc57`, wheel SHA256 `da500499a86daea1635b7ea61c9a77f40a203e2df87fd0653c1db707b7fd8b89`. The wheel is returned to `onecrew-2.2.0.dev18` SHA256 `0346577e…ef9bd2` (same as each byte of the beta package). `claims` is all `false`. The dev2, dev3, and dev4 packages remain unchanged.

<a id="52-kiểm-từ-artifact--1212-đạt"></a>

### 5.2 The artifact has been checked. — 12/12 has been achieved.

29/10 11:41–11:44, `python -I` of Python 3.13.15. The working directory is `D:\OneCrewRuns\v23 thu dev5\verify` (separated by a space). `LOCALAPPDATA`/`APPDATA` are separate. Reports are `D:\OneCrewRuns\v23 thu dev5\verify\verify-report.json`, and logs are `D:\OneCrewRuns\v23\dev5\logs\verify-dev5-b3ecc57.txt`. V1–V11 are the same as in dev3 (§5.2 of the dev3 report). The results are the same. New:

| Step | Result |
|---|---|
| **V12 general (P2 Codex dev3)** | CLI of the wheel: The general record has incorrect conditions. It’s impossible to verify whether it’s correct or not. It has been replaced by a record from the project. There are `--plan` and no `general`/`both`, `--revision HEAD`. Conditions that are incorrect or cannot be verified are indicated as `verified`. Records that have been replaced or removed are not indicated (case F1). Records that are correct remain as `verified`. `wiki show` and `context retrieve` lead to the same conclusion. The history of `superseded` and `verified` is also indicated. |

<a id="53-diễn-tập"></a>

### 5.3 Practice sessions

- **README of the package — 9/9** (blocks PowerShell of README; log `D:\OneCrewRuns\v23 drill dev5\drill.txt`): hash matching, check 12/12, venv with a space + wheel + `--help` with `wiki`, return to `2.2.0.dev18`, re-encode `2.3.0.dev5`.
- The first task from the package is 23/23 (`verify/first_task_drill.py`, part A with `claude` as a placeholder). The environment remains unchanged; the log for `D:\OneCrewRuns\v23 task dau tien dev5 ai\drill\first-task-drill-log.json` is also unchanged. This task is executed during the iteration AI. The step of reviewing plan `onecrew owner approve` for README is rejected as designed. Therefore, it needs to be replaced with a fixture labeled accordingly. This is not an action performed by the owner.
- The owner runs their own tasks from the terminal (29/10 15:58–16:02, `D:\OneCrewRuns\v23\thu-goi-dev5.ps1`). The result is `D:\OneCrewRuns\v23 thu cua anh dev5 20261029-155825`. The check 12/12 is also performed. The first task 21/21 is a mandatory step for `owner_step_mode: real`, `in_ai_session: false`. None of these steps are changed. The command `onecrew owner approve P1` of README is executed as written, in the “temporary log” of the exercise. The package remains unchanged. This run ends with the limitation “the step of ‘changing fixtures’ is replaced by a fixture” during the exercise phase in AI. This is a self-test by the owner, not a verification or evaluation of the plan in the actual log.

<a id="54-phản-chứng-p2-qua-cli-cài-cùng-kịch-bản"></a>

### 5.4 Negative control P2 via CLI install, same scenario

The script `docs/v23/tools/scenario_codex.py` corresponds to `general` (SHA256 `6ac0c7a1…`). It’s similar to the script in `verify/` of the package. The output is clean, with a space between the elements at the end of the output. The number of errors is counted using the oracle `general_problems` of V12.

| Wheel | SHA256 | Error |
|---|---|---|
| Dev3 package `2.3.0.dev3` | `30e6b7e6…` | 8 (Red: General records do not apply here `verified`) |
| Dev4 package `2.3.0.dev4` | `b3a63d1f…` | 2 (F1: The record was changed when it shouldn’t have been `--plan`) |
| Dev5 package `2.3.0.dev5` | `da500499…` | 0 |

Results: `D:\OneCrewRuns\v23\dev5\cli red dev3`, `cli red dev4`, `cli green dev5 package` (`general-cli.json`).

### 5.5 Gate snapshot 2.2

29/10 11:41–15:43 (4 h 02 m). Another session runs its gate 2.2 on `e432be2` at the same time (09:56–13:39), followed by the bundle; the same set of tests on this machine is about twice as slow as light 28/10. The command `wfkit.development_gate snapshot` runs on the commit `b3ecc57` in the separate worktree.
- Result: `D:\OneCrewRuns\v23\gates-tmp\wf-snapshot-gate-20261029-b3ecc57` (`decision.json`, `gate\kitguard.json`, `gate\receipts\`, `gate-run.log`); log of the command `D:\OneCrewRuns\v23\dev5\logs\gate-snapshot-b3ecc57.txt`.
- **Snapshot:** `intact: true`; build `dirty: []`; Python 3.13.15.
- **Check:** 286/286 has a receipt. `failed: []`: 217 runs on different modules. 2,097 tests were successful. 0 skips occurred. 0 errors were reported. All receipts include the commit `b3ecc57` and the wheel of the gate.
- **The gate wheel and packaged wheel differ at the archive byte level.** The gate built wheel `a59728f7d05f2f7d5833226bd6f020e574414670fb57dcabbe37a6a93eb5493e` from its snapshot. `build_milestone.py` produced package wheel `da500499…`. Both have the same commit and version `2.3.0.dev5`, and 132/132 files inside are byte-for-byte identical. The gate ran on its own wheel. Artifact verification (§5.2), the drill (§5.3), and CLI negative controls (§5.4) ran on the packaged wheel. Record them as distinct artifacts.
- **Installation and source code:** The module is loaded from the venv of the gate. The checkout attempt failed, just as expected (`gate\install.json`).
- **Self-check documentation T38a:** passed, 155 negative controls and 18 controls.
- **kit-guard: passed.** Three U1 exceptions `U1-20261029-V23-PIN-1..3` (§3) were used correctly for three pinned files; no other pinned files changed; namespace lineage passed. The dev3 gate kit-guard issue is resolved.
- The decision gate: `refused`, 23 issues. All of these are empty spaces that need to be filled in. There are 13 `acceptance-partial`s and 10 `acceptance-blocked`s. This is similar to the “beta gate” (`D:\OneCrewRuns\wf-handover-34eb7c4-hs2\gate\gate-decision.json`) and the “dev3 gate”. Each of these empty spaces needs to be filled in through proper development processes (commands from the owner of the contract, actual pilots, external providers). The “execution check passed” status mentioned above is different from the final decision of the gate. The final decision remains `refused`.
- **Gate on `84940f7` (dev4):** Stopped at 16/286 when the review found F1. Before stopping, 15 checks were successful, and 1 check failed. This is indeed the case: `R01/check.release_bundle`. It’s a test of how to handle situations where the actual project is recorded during testing. 2.2 and LL-16 are examples of lessons learned from this experience. On `b3ecc57`, this check was successful. The receipts `error` recorded after stopping are the results of that stoppage. They don’t count as successful or failed checks. `D:\OneCrewRuns\v23\dev4\logs\gate-84940f7-stopped.txt`

<a id="6-cách-cài-và-chạy-task-đầu-tiên"></a>

## 6. How to install and run the first task

According to `README.md` of the package and `examples/first-task/README.vi.md`:
1. check the wheel hash;
2. 12 step test jog;
3. create new test venv (optional path) and `pip install --no-index` wheel;
4. Complete the first task in part A with `claude` fake, then part B with the real Claude Code CLI logged into subscription (plan approval step `onecrew owner approve` run by the owner in their own terminal).

Return 2.2: wheel `wheel/previous/`, same as each beta packet byte.

<a id="7-bảo-toàn-beta-và-cách-ly"></a>

## 7. Beta conservation and isolation

- **Before doing (29/10 09:18):**
  - package `D:\OneCrewRuns\wf-handover-34eb7c4-hs2`: 687/687 line `SHA256SUMS` matches, 0 file modified after 28/10 13:30;
  - `hook-projects.json` true SHA256 `884335df…`, last modified 28/10 16:29;
  - checkout `wf-codex` in `95bb7a6` **hasn't been committed yet by another session** (7 file code + `tests/test_wf_r15_beta_signsdk.py`, edited 09:03–09:14 today, not mine; fingerprint `D:\OneCrewRuns\v23\dev4\beta-check\wf-codex-before.txt`). This time no read, no edit, no run in that checkout.
  - 09:46: `wf-codex` has been transferred to `e432be2` (“Round 15 … 2.2.0.dev19”). Another commit was made at 09:44. The beta version is still 687/687. 2.3 still relies on `95bb7a6` (dev18). The changes made by dev19 aren’t yet available in 2.3. The wheel version is still dev18 for the beta version.
  - While working, another phase operates its gate 2.2 on `e432be2` (`D:\OneCrewRuns\wf-gates\wf-snapshot-gate-20261029-e432be2`). I didn’t touch anything. Both gates are under load.
- **After doing (15:44 29/10):** package `D:\OneCrewRuns\wf-handover-34eb7c4-hs2` 687/687 line `SHA256SUMS` match, 0 file edit after 28/10 13:30; `hook-projects.json` still true SHA256 `884335df…`, last edit 28/10 16:29 (as before); checkout `wf-codex` at `1753f77` (at 09:46 is `e432be2`; another session commit more, I do not touch).

- **Isolate:**
  - private worktree `wf-v23`, `wf-v23-dev4` (regression on fixed commit);
  - new venv outside checkout;
  - `TEMP`/`LOCALAPPDATA`/`APPDATA` separate for test process;
  - temporary ledger;
  - do not call the real provider;
  - It doesn’t change anything related to PATH, the registry, the provider configuration, hooks, or the common Claude settings.

<a id="8-còn-blocked-và-quyết-định"></a>

## 8. And Blocked and Decided

- **It’s still open. It hasn’t been handed over as planned.**
  - F4 (§4): general record knowledge ID when two projects set the same `--key`; fix requires changing the contract ID to the next version. Three probes remain as expected failures.
  - 23 empty spaces that need to be filled in. The pilot and provider of these spaces are… 2.2 (Partial/BlockedLeave it as it is.
  - The fixes for `2.2.0.dev19` (`e432be2`, another session) are not available in 2.3 (2.3), based on dev18 `95bb7a6`.
  - The costs of the additional checks for the general record, when `--plan` is not present, have not been calculated yet.
- **It needs to be owned by someone.**
  - The Codex reviews the package `2.3.0.dev5` again.
  - Should dev19 be merged into branch 2.3 before the next round (changing baseline: must re-run gate and verify package)?
  - Measurement, push, tag, release: not done yet. It doesn’t belong to this round.
