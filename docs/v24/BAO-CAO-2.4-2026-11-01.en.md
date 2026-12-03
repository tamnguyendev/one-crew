<a id="onecrew-24--báo-cáo-bàn-giao-01112026"></a>

# OneCrew 2.4 handover report, 1 November 2026

Writer: Claude (clue 2.4), 01/11/2026, as per user directives dated 01/11 ~02:10 ("Take over and complete all locked feature of OneCrew 2.4 according to the general roadmap: 2.4-S1, S2, A, B, C"). Full scope, design and traceability: [Contract 2.4](HOP-DONG-2.4.en.md) §3–§8. Here are author's and independent agent's self-tests: Codex reviewed dev2 round 1 (four findings, fixed in dev3, see §8); dev3 has not been reviewed by Codex, has not been accepted by the owner, has not been released. All tests use pseudo `claude` and temporary ledger, no real model turns.

**Summary (decision made previously):**
- **Latest (02/11): dev2 → dev3 after Codex review round 1.** Four findings fixed on the branch, with red negative controls before and green after; snapshot `2.4.0.dev3` = `5a7a8ef`: F1 (P1) runtime accepting modified files as correct artifacts; F2 (P1) rollback retrieving data milestones post-drill; F3 (P2) long dependency chain knowledge retraction; F4 (P3) incorrect or outdated reporting/limits. Independent review: S2 four runs (final P1 0/P2 1/P3 4, P2 fixed), B two runs (final P1 0/P2 0/P3 4). Regression 2.4 on `fe495c1` (pre-S2 rounds 4–5): 238/238, 0 skip. dev3 and gate packages on `5a7a8ef`: not yet available, see §8.5–§8.6. The following bullet points and §1–§7 describe dev2 (`61862e6`).
- For all five milestones, there is code and testing done on one tree. The results are combined into one file `bde505b`. The final snapshot is `61862e6`, and the version is `2.4.0.dev2`. Each milestone has its own review. The reviews are written as red flags before any corrections are made.
- The last set consists of five elements: `D:\OneCrewRuns\v24\pkg\onecrew-2.4.0.dev2-beta` (wheel SHA256 `383df81d…`); checking from package 25/25; script test `DAT`/0 (checkpoint 25/25, first task 25/25, alpha thread 5/5). Gate 2.2 on `61862e6`: 286/286 checks that execution is successful; `refused` only because 23 empty checks have been passed; matching the beta list 2.3 (§4).
- Integrated regression on `bde505b`: 170/170 tested against 2.4. 448 tests were conducted on 34 modules 2.2/2.3. The results are as follows: 447 tests were successful, 1 test was skipped, and 0 tests failed.
- It’s the responsibility of the owner to review the final package of Codex; make a decision regarding its release; and, if desired, test it with a real model. After that, there’s no need to push anything, tag anything, or increase the runtime of the currently used model.

Log is located at `D:\OneCrewRuns\v24\logs\` (write the short name here; remove `reg-` and `.txt`). The review is located at `D:\OneCrewRuns\v24\review-*\`.

**Version:** The report in `docs\` of the package is the version at the time of package creation. The results of the package, integration, and gates are only available in the checkout version `wf-v24-pkg`, as recorded after verification. The package does not self-certify itself.

<a id="1-kết-quả-từng-mốc"></a>

## 1. Results at each stage

| Milestone | What do users get? (One line) | Status | Evidence (file: test: receipt) |
|---|---|---|---|
| S1 | Report a problem once and receive one `FB-…` ID and a diagnostic record on the machine. Reporting still works if the ledger is damaged. | Implemented, tested, and packaged | `onecrew/v2/support.py`, `diagnostics.py`, `support_spool.py`. 47 `test_v24_s1_*` tests. Final package checks V17–V19 (`D:\OneCrewRuns\v24 thu 2.4.0.dev2\verify\verify-report.json`). |
| S2 | The patch OneCrew has been properly labeled and installed in the new environment at a safe point. The original errors have been fixed. The process continues as before. If there are any permissions issues, it will stop right there. | Code, tests and package available | `onecrew/v2/hotfix.py` : `test_v24_s2_apply` (12), `test_v24_s2_installed` (1) : Last group, V20–V22 |
| A | Worker x should read the files one by one, page by page, from the source that has been copied. Don’t put the entire repo into the prompt. | Code, tests and package available (final package only) | `onecrew/v2/source_tools.py`, `authority.py` (`read`) : `test_v24_a_sources` (18), `test_v24_a_review` (17), `test_v24_a_installed` (1) : `aff-test_v24_a_*-br` (`c5b78e9`); Final string: V23 |
| B | The node receives the knowledge that has changed (delta) at the safe point. The results of this construction based on the knowledge that has been retrieved are not published as they currently are. | Code, tests and package available (final package only) | `onecrew/v2/working_context.py` : `test_v24_b_context` (21), `test_v24_b_installed` (1) : `aff-test_v24_b_*-br` (`c5b78e9`); final package: V24 |
| C | Is the “Step 0” label sufficient to describe what needs to be done? Does it explain why the engine is running in parallel? Does it indicate that the engine continues to run, regardless of the model used, or does it indicate that the engine waits until a certain condition is met? | Code, tests and package available (final package only) | `onecrew/v2/execution_mode.py`, `step0.py`, `proposal.py`, `survey.py` : `test_v24_c_*` (52) : `c-after-review-extra-fix1` (63 OK, `21b6a56`); Last group: V25 |

The overall limits for all five milestones are as follows: There is no actual model available yet. All new capabilities are opt-in-based. The old root system still operates like 2.3. The limits for each milestone are set at `docs/v24/limits-s1.md`, `limits-s2.md`, `limits-a.md`, `limits-b.md`, and `limits-c.md` (all grouped together in `limits-final.md`). There is also a guideline at `docs/v24/HUONG-DAN-*.vi.md` regarding these limits.

<a id="2-mapping-tái-sử-dụng-v123-và-phần-mới"></a>

## 2. Mapping the reutilization of v1/2.3 and the new parts

| Milestone | Reused (does not need to be written again) | The new section |
|---|---|---|
| S1 | Events, tasks, `task_intake`, log attempts, blob receipts, `violations.jsonl`, `doctor`, outbox notifications; the semantic idempotence of `feedback.py` v1 (not imported) | task neo `support:records`, 5 types of events `support.*`. The file has a manifest file, and the spool contains stdlib. |
| S2 | `engine.resume_held`, `reconcile_orphans`, Control, `compat scan`, `authority.enforce` | `hotfix.py` (The naming convention follows the content of the commit messages. New environment variables are used. Practice is done on a backup copy of the system. The hook is set at a safe point. Retreat is possible under certain conditions.) Rights of `support_install:<đích>`. 6 types of events. |
| A | `paging.py` v1 (added to the wheel, no modifications made). The reading rules for `discovery` and `command.artifact_sha`. The continuation of the engine’s operation. | `source_tools.py`, optional parameter `authority.read`, node field `sources` |
| B | select/deliver/collect knowledge from 2.3 (`knowledge.py`), `dependency_core`, engine generations | `working_context.py`, `knowledge.delivered` event, `delta`, recheck gate, `wiki consumers` |
| C | `step0.evaluate`, proposed W47, `survey`, `engine._ready`, Control, executors | The proposed options are: `step0.card`, `execution_mode.py`, capability `execution-mode`, event `workflow.mode`, `engine measure`. |

Details of each ability (available in a file with lines and categories A/B/C/E): Contract §3.

<a id="3-gói-thử-snapshothash-lệnh-càithửquay-về"></a>

## 3. Test package, snapshot/hash, install/test/rollback commands

| Package | Code | Wheel SHA256 | Verification steps | Notes |
|---|---|---|---|---|
| `D:\OneCrewRuns\v24\pkg-trial\onecrew-2.4.0.dev1-S1-trial` | `1cc0940` (subset of S1; S1 **before** the review was revised `b6b300c`) | `c7fb832c0ffe2dd53e1f19ba0b0cc1c9ac3a6cb28d0b9d2d9600c095fc874ebc` | 19/19 (09:17–09:31); Script test: Check 19/19. First task completed: 23/23. Alpha thread: 5/5. `DAT`/0 (`pkg-trial\logs\thugoi-trial1.txt`); Try again in the old directory → rejected. Code 2 (`thugoi-reuse.txt`) | It now has only historical value. It lacks the corrections from versions S1-R01…R08. |
| `D:\OneCrewRuns\v24\pkg-trial\onecrew-2.4.0.dev1-S2-trial` | `0c94f9a` (S1 + S2 have been revised; the C code has been combined, but no verification steps have been performed yet; A/B is not available yet.) | `98339b88f972bc9df4ee0f134e3ff4ed0e6309e5d26669804362118846222332` | 22/22 (12:13–12:18, `pkg-trial\verify-s2.log`); The script hasn’t been run on this package yet. | |
| `D:\OneCrewRuns\v24\pkg\onecrew-2.4.0.dev2-beta` (**Delivery package**, beta version, S1/S2/A/B/C) | `61862e6e26d339bf4df03f116428e9f922103e72` | `383df81d49d7d13adcc1d8c5cee11d0e1fc6258246898b94274ee90a510f151a` | 25/25 from the package (13:34:36–13:39:25); machine is idle; `pkg-verify-2.4.0.dev2`. The script tries `DAT`/0 (13:39:25–13:45:20). The check is performed by 25/25. The first task is 25/25, which is mandatory. The alpha thread is 5/5 (the step of reviewing the plan: fixture). It runs again in the same directory → `KHONG DAT`. The code is 2 (`pkg-wrapper-2.4.0.dev2`, `-reuse`). | `SHA256SUMS` 62 lines. Compatible with 62/62. Manifest `ships_paging: true` |

The two packages in `pkg-trial` (`2.4.0.dev1`) are test versions of the build/verification tools. They are not the final deliverables. The final deliverable is `2.4.0.dev2`. Each package contains `wheel\previous\onecrew-2.3.0.dev10-py3-none-any.whl` (SHA256 `8ab065c3bc6d2863888314952e3743b031d44ea44c1e92cd740abba385a1b4f7`), which correspond to each byte of the beta package 2.3. Additionally, each package also contains `wheel\regression\onecrew-2.2.0.dev18-py3-none-any.whl` (`0346577e…`).

Try the entire package. (Hash check, set of checks, first task, alpha thread in the new directory with a temporary log; successful when printing `DAT:` and exiting with 0).

```bash
powershell -ExecutionPolicy Bypass -File "D:/OneCrewRuns/v24/pkg/onecrew-2.4.0.dev2-beta/verify/thu-goi.ps1"
```

Install it in the venv environment to test it. The path includes a space, and no network is required. Check the version:

```powershell
$py = "C:\Users\NUC\AppData\Local\Programs\Python\Python313\python.exe"; $pkg = "D:\OneCrewRuns\v24\pkg\onecrew-2.4.0.dev2-beta"
$venv = "D:\OneCrewRuns\v24 thu tay 2.4.0.dev2\venv"; & $py -m venv $venv; & "$venv\Scripts\python.exe" -I -m pip install --no-index --no-build-isolation "$pkg\wheel\onecrew-2.4.0.dev2-py3-none-any.whl"
& "$venv\Scripts\onecrew.exe" --version
```

**Back to 2.3.0.dev10:** `& "$venv\Scripts\python.exe" -I -m pip install --no-index --no-build-isolation --force-reinstall "$pkg\wheel\previous\onecrew-2.3.0.dev10-py3-none-any.whl"`. It has been checked that wheels 2.2.0.dev18 and 2.3.0.dev10 can indeed be read from the records with the label S1 (`test_v24_s1_oldreaders`). The old copies can be read from the records with labels S2, `knowledge.delivered`, and `workflow.mode`. The root claim regarding `authority.read` was rejected by 2.3. Before returning to the actual records, it’s necessary to use `compat scan` to read the old copies from the copies of the records.

<a id="4-số-test-đạtfailskipexpected-failure-và-giới-hạn-thực-tế"></a>

## 4. The number of tests that succeeded/failed/skipped, and the actual limits encountered.

**Test 2.4** (Number of tests: `grep "def test_"`; Total: 170)

| File | Number of tests | The most recent visits are recorded here. | Result |
|---|---|---|---|
| `test_v24_a_sources` / `_a_review` / `_a_installed` | 18 / 17 / 1 | `aff-test_v24_a_*-br` (`c5b78e9`, clean tree) | 18/18, 17/17, 1/1; 0 skip |
| `test_v24_b_context` / `_b_installed` | 21 / 1 | `aff-test_v24_b_*-br` (`c5b78e9`) | 21/21, 1/1; 0 skip |
| `test_v24_c_execution_mode` / `_c_review` / `_c_step0_card` | 15 / 24 / 13 | `c-after-review-extra-fix1` (`21b6a56`, clean tree): 63 tests OK | There isn’t a unique number assigned to each file. These logs and `int-v24-bde505b` only contain dots, with no names of tests being displayed. All three files are located in 170/170 within `int-v24-bde505b`. |
| `test_v24_s1_intake` / `_bundle` / `_spool` / `_status` / `_review` / `_installed` / `_oldreaders` | 8 / 9 / 5 / 7 / 15 / 2 / 1 | `s1all-h6` (68 OK), `s2rest-h6` (58 OK), `s2inst-h6` (1 OK). These files are being processed on the tree that is currently being modified before committing `58c740d`. | Clean: Located within 170/170 of `int-v24-bde505b` (clean trees, `bde505b`). There are no individual file numbers for each file. The log does not include the names of the tests. |
| `test_v24_s2_apply` / `_s2_installed` | 12 / 1 | As above | As above |
| All of `tests/test_v24_*` are located within `bde505b`. | 170 | `int-v24-bde505b` (12:41–13:20) | `Ran 170 tests in 2346.975s`, `OK`: 170 units achieved, 0 failures, 0 skips, 0 expected failures |

**Module 2.3/2.2 is affected:**

| Run | Code | Result |
|---|---|---|
| 11 module A/B (`aff-*-br`: a1/a2 knowledge, review_dev7, candidate_handoff, engine, engine_managed, …) | `c5b78e9` | Achieved completely; 1 skip in `test_v23_review_dev7` (conditional skip based on the environment during testing; no log is recorded for the reason) |
| 22 modules in `aff-*-b1` | `58b863f` | Achieved everything (with 1 skip) |
| 17 modules in `aff-*-a2` | `26a86e7` | It’s achieved, except for 1 error that existed in `test_search_recovery` (below). |
| The regression of the influence of C (`c-affected-t1`) | `a67bb19` | 315/315 |
| `finalB-8577db4` / `finalA-8577db4` / `g2l2-58c740d` | `8577db4`, `58c740d` | 186/186; 117 with 1 malfunction; 100 with 1 malfunction (same test, conducted previously). |
| Compound posterior regression C (`merge-c-65ef023`) | `65ef023` | 72/72 |
| Module 34 2.2/2.3 is affected (`int-aff-bde505b`, 12:41–13:34). Module number 34 is indicated by the coordinator. The names of the modules are not printed in the log. | `bde505b` | `Ran 448 tests in 3151.847s`, `OK (skipped=1)`: 447 units are functioning properly. 0 units are broken. 1 unit was skipped during the process. |

**Pre-existing bug, not caused by 2.4, not fixed:**
- `tests.test_g2_install.PackagingTests.test_the_templates_are_package_data_and_the_examples_keep_a_copy`: ghim `version = "2.2.0.dev3"` in the pattern; it fails both on `913e798` and before any code S1 (`g2tpl-base`). There is no U1 for this test.
- `tests.test_search_recovery.CTSCheckpointContinuationTests.test_C_real_build_delivers_a_valid_page_via_minimal_recovery_trim`: `PromptBudgetError` is below the Kiro 15,000 level; it’s also damaged on the copies `5c34f4a` (`v24a-sr-base`).
- Expected failure: None of the 2.4 instances reported `expected failures`.

**From `bde505b` to the final snapshot `61862e6`** only changed `tests/test_wf_metered_verifier.py` and `wfkit/u1/U1-20261101-V24-DEADLINE-1.json` (`7767982`), the version line in `pyproject.toml` (`61862e6`), documentation, and packaging tools (`a039d1f`, `d9d3075`) (`git diff --stat bde505b 61862e6`). The integration result on `bde505b` is used for the code of `61862e6` according to this condition; the gate below runs on `61862e6` itself.

**Gate snapshot 2.2** (started 13:46:05 on `61862e6`, log `gate-snapshot-61862e6`): 286/286 execution checks passed, `failed []` (217 distinct modules: 2,097 tests run, 2,097 passed, 0 fail, 0 skip, 0 expected failure, 0 unexpected success — aggregated from separate logs, as 99 of 286 receipts reuse 30 common logs; receipts record separately `tests_run/passed/skipped/expected_failures/unexpected_successes/errors`); decision `refused` due to 23 acceptance/release gaps (13 `acceptance-partial`, 10 `acceptance-blocked`; excluding `release-evidence`/`acceptance-audit`/`external-pilot`), list matches gate beta 2.3 dev10 `fb3333b` run 2 exactly (comparing release/testcase/kind): requires owner to run acceptance verb, real release receipt, and external pilot; kit-guard `ok` with two U1 2.4s; ran 13:46:05–16:39:35 (2 h 53, solo); wheel rebuilt in gate `304615a7…` differs from package wheel `383df81d…` because builder is not byte-reproducible (known since 2.2), same code `61862e6`; record `D:\OneCrewRuns\v24\gates-tmp\wf-snapshot-gate-20261101-61862e6\gate\decision.json`, log `gate-snapshot-61862e6`. During gate execution, the real hook ledger changed twice at 14:08:57 (SHA256 `23ec9033…` → `8ecf0fda…`, adding a copy line `d:\onecrewruns\copies\signsdk-dev10-thu-20261101` → `D:\OneCrewRuns\states\signsdk-dev10-thu-20261101`): this was a different session testing dev10 on a copy, not run 2.4 (gate log did not touch registry, path is dev10 copy); not recoverable.

**U1 test for root limits:** On `bde505b`, the old test is broken (4/4, `D:\OneCrewRuns\v24\probe-mv\bde505b\probe-mv.json`). After U1, there are DEADLINE-1: 2/2 (`deadline-green1-dirty`, `-green2-dirty`), and also the module 4/4 (`deadline-module-dirty`).

<a id="5-kết-quả-đo"></a>

## 5. Results of the measurements

Only observable indicators are available. There is no comparison between conditions before and after the same conditions are met. Therefore, it’s not possible to make any conclusions regarding whether the process is faster or slower.

| Metric | Value | Source | Notes |
|---|---|---|---|
| User actions to report a bug (S1) | 1 command `onecrew support report` | `docs/v24/HUONG-DAN-SUPPORT.vi.md` §1; V17 package | Counting according to the design instructions. It doesn’t measure the actual size of the user. |
| Time for reporting errors + reviewing the files + checking (V17) | 2,0 seconds in the last package (when the machine is idle); 6,8 seconds / 5,5 seconds / 2,6 seconds in the test packages | `D:\OneCrewRuns\v24 thu 2.4.0.dev2\verify\verify-report.json`; S1 test suite, S1 test scripts, S2 test suite | There are differences in the way devices are loaded between different iterations. |
| The spool is broken when the cover is damaged (V18) | 1,7 s in the last package; 4,3 s / 2,6 s / 2,3 s in the test packages | As above |  |
| S2 patch series: V20 / V21 / V22 | 24,4 s / 21,8 s / 8,4 s in the final package; 33,6 s / 30,5 s / 13,0 s in the S2 test package | Verify the final package; `pkg-trial\work-verify-s2\verify-report.json` | It involves creating temporary repos, building wheels, and setting up Venv. `claude` Simulation |
| Steps A/B/C of the final package: V23/V24/V25 | 27,6 s / 7,7 s / 7,3 s | Verify the final package. | Fake workers |
| The entire set of 25 steps/scripts has been tested. | 13:34:36–13:39:25 (~4 minutes and 49 seconds) / 13:39:25–13:45:20 (~5 minutes and 55 seconds) | `pkg-verify-2.4.0.dev2`, `pkg-wrapper-2.4.0.dev2` | A machine that’s free from tasks. |
| Pre-command execution validation (`verified_sha`, checkout, verification of evidence) | 4–9 seconds under load | The reason is indicated in `wfkit/u1/U1-20261101-V24-DEADLINE-1.json`. Probe: Both tests 7,5–8,6 and (`probe-mv.json`) | In the U1 record, there isn’t any number assigned to it yet. |
| Prompt character with/without `sources` | unknown | — | not measured |
| `engine measure` on the fixture C | To achieve the first useful result 2,75 s; total attempts (combined, without counting duplicates) 0,69 s; waiting time 1,55 s | `c-samples.txt` | Fake worker, 4 nodes; This only demonstrates how the calculations are performed, not the actual performance. |
| It’s been confirmed that the conditions have been met again. There’s a duplicate report, and there’s also an error that needs to be fixed. In the coming time, we’ll conduct tests on the actual errors. | unknown | — | There isn’t any actual error that has occurred at S1/S2 during this round. |

<a id="6-việc-thực-sự-ngoài-quyền-và-việc-local-chưa-làm"></a>

## 6. Work outside the grant and local work still outstanding

**In addition to the rights of this round of voting (which require the ownership of the Codex):**
- Push any of the 2.4 packages, tag them, and publish them.
- Increase the runtime that is currently in use (`%LOCALAPPDATA%\OneCrew`). Use the actual venv and hook functions. Read/write data from `state-v2-real`.
- Running real models or providers (may incur costs, requires authority).
- Codex review; review by the owner; confirmation that `support confirm` is indeed valid.
- U1 includes two additional entries besides the ones already recorded (`U1-20261101-V24-PIN-1`, `U1-20261101-V24-DEADLINE-1`). For example, it includes a test for the template `2.2.0.dev3`.
- The decision to keep the report in its default format, based on its content, is a matter for the owner of the system. This was chosen through technical decisions made by the reviewer S1-R08.

**Local, in terms of rights, hasn’t been done yet. To be honest…**
- The actual model of the A/B/C: worker actually uses a protocol for reading the source code. It understands delta values. The steps at step 0 are correct – this has not been proven yet.
- Linux/POSIX: listing S2 processes returns `unknown`, so the transition is rejected; case sensitivity (`src/` and `SRC/`) has not been tested; all runs are on Windows.
- Saving/removing data: A diagnostic file can contain up to 8 MB blobs at a time. There is no general policy regarding whether these blobs should be saved or removed. `support cleanup` Only copies of the test data are removed (HUONG-DAN-SUPPORT §5, item 10).
- The old version reads the records as S2, `knowledge.delivered`, `workflow.mode`. It hasn’t been practiced yet.
- It’s been closed in this round.`d9d3075`): `limits-s1.md` And… `limits-final.md` rewritten according to current coding standards (simulated reading of old records, filtering by line). `ships_paging` Read from the beginning. `py-modules`, Manifest final version of the script `true`.
- The number of tests per file S1/S2/C during the integration process: None (log does not display the names of the tests). There is only a total count 170/170.
- The budget for the fix isn’t deducted when installing the updates. The hook used for the transition uses the settings from the runtime environment. The second patch also requires that the target be moved back to `--replace` or `limits-s2.md`.

<a id="7-danh-sách-để-codex-review"></a>

## 7. List of items for Codex review

- **S1: Filtering secrets** — `onecrew/v2/diagnostics.py` (`redact_line`): Not guaranteed. See `test_v24_s1_review` r01, s2_r11.
- **S1: Default key and invalid spool** — `support.py`, `support_spool.py`: Reoccurred issues; different version; the spool file is already installed. `test_v24_s1_review` r08, s2_r05, r06.
- **S2 Dedicated Wheel** — `hotfix.py` (`artifact`): This indicates that the content of the wheel has been checked, and no recompilation is required. `test_v24_s2_apply` `test_wrong_wheel_hash_source_or_unchecked_pair_refused`, `test_venv_reuse_planted_or_other_wheel_refused`.
- **S2 Rights and Safety Measures** — `authority.py` `_support_install`, `hotfix.py` (15 minutes for claiming, listing the processes involved, data protection measures): `test_project_edit_grant_does_not_allow_onecrew_fix_or_install`, `test_running_process_unknown_effect_shared_consumer_or_changed_data_blocks_switch`.
- S2 crash and rollback – `hotfix.py` intent/`switched_one`. The rollback function “can be read” but “cannot be executed”: `test_crash_between_prepare_install_switch_resume_no_double_effect`, `test_unreadable_by_old_refuses_rollback_and_keeps_new_ledger`.
- **Task neo `support:records` with an older version** — `support.py:26`, `control_core.py` (configuration rejection): `test_v24_s1_oldreaders`, `test_p3a_the_support_anchor_is_never_executable`.
- **The right to read** — `authority.py` (`read`, extended schema), `source_tools.py` `Scope`: `test_sa01b…`, `test_a_r03_a_declared_read_grant_binds_node_read`, `test_a_r01_…`.
- Count the number of times it restarts, and do it at the same time: `source_tools.py`, `engine.py` (`rounds_exhausted`): `test_sa07…`, `test_a_r04_…`, `test_a_r13_two_concurrent_continuations_run_one_attempt`.
- **B. Publication points** — `working_context.decide`. The points in `engine.py` (step, candidate selection, verification during transactions): `test_b_r01…`, `test_b_r02…`, `test_sb05…`.
- **B consumers are affected** — `knowledge.affected_consumers`: `test_sb02…`, `test_sb08…`, `test_b_r07…`.
- **C point of stop at 0** — `proposal.py` (new rules), `survey.open_in`: `test_v24_c_review` r01 ×3, r02.
- **C: System `tools` and maintaining sessions** — `execution_mode.py`, `engine.py` (claim tools, `resources`): `test_r03_…`, `test_r04_…`, `test_r06_reuse_needs_the_previous_attempt_session_the_same_id_and_the_same_pin`. Note: C-R17 (fixture `list(namespaces.CAPABILITIES)`).


**New risks that arise after the dev3 cycle is completed (for Codex’s review):**

- **S2: The markers for creating the environment are listed in the list.** — `hotfix.py` (The markers `support.install` are indicated after the initial check: `pyvenv.cfg`, `Scripts/`. The rest of `site-packages` is left blank.) The person who records the list or folder `support-work` has both the markers and the actual markings (recorded in `limits-s2.md`). The markers do not prove that `python -m venv` has indeed created the environment correctly. Tests: `test_v24_s2_review2`, `R2_*`, `R3_02`, `R3_04`.
- **S2 is committed in the transition window** — `_window`, `_settled`, `events_in_window`, `attempts_in_window`: These are the windows from the immediately preceding capture to the immediately following capture. A process hook that is activated before the final capture can still be recorded after that capture. This hook is counted as part of the new runtime. Multiple file hooks don’t allow distinguishing who is responsible for recording between the beginning and the end of the file. If the project is busy, it’s possible to perform a pre-check before the first capture is rejected. Tests: `R3_03`, `R4_02a/b`, `InstallWindow`, `RollbackWindow`.
- **S2 `support cleanup --venv`** — `cleanup_venv`, `_cleanable`, `_reparse`, `ownership.refuse_argv`, `hook_cli.OWNER_DENY`: These are two types of directories in this list. They are never deleted from the list. There are no links or junctions between them. The rule for blocking the session is AI, including its abbreviation (`--v*`). The rest of the directories between the root and the path are replaced with junctions after certain checks (R5-02, as indicated in `limits-s2.md`). The verbs used to handle various types of denials are `R4_01`, `R4_03`, `R4_04`, `R4_06`, `R5_01`.
- The input sequence is fully checked, and the result is “not checked”. This means that `working_context._walk`, `_edge`, `_attempt_of`, `decide` are attempts to generate values from the queue, based on the nodes, boundaries, and generation processes. However, none of these attempts are successful. In all cases, nothing is checked properly. The boundaries are not properly received, or the attempts are not recorded in the queue. This results in `MAX_WALK` becoming `input_changed`. The cost of checking is stored in the key (measured by `8424336`: 0,18 s at node 2, and 0,50 s at node 12 of the 12-node sequence). Tests: `test_f3_a` … `test_f3_o`.

**P3 remains from the last two reviews. (It isn’t blocked; Codex should know this.)**

- From `review-s2-r5.md` (S2, 0 P1/1 P2/4 P3; P2 R5-01 has been corrected in `bb19222`): R5-02 TOCTOU of `cleanup_venv` (changes the directory between the root and the path after checking; no corrections needed, just recorded the errors); R5-03 `_norm` fails to close properly (if the path is in the format of `\\?\`, the name 8.3, and the drive `subst` don’t match, then it fails; the error message says “please use the correct path as `install`”). R5-04 checks before making any changes to the path when there are any changes to the project being worked on (safe, reruns the process; already recorded). R5-05 The phrase “second iteration” is synonymous with “second read” (already corrected).
- From `review-f3-r2.md` (B, 0 P1/0 P2/4 P3); it has been processed in `5b24fca` and `d2f1c5f`. P3-1: The advice “re-open the producer” from `node.held` applies to all `input_changed`. The reasons for this are not yet known. The error messages are incorrect, and it’s necessary to correct them using the executor of the node that generated those errors. P3-2: `f3_m` has been fixed more thoroughly, while `f3_o` is still in need of further improvement. P3-3: There’s no constraint regarding `generation` taking the latest results from the node that generated those errors. `limits-b.md` should be recorded accordingly. P3-4: The costs associated with the review process have been re-measured.
- From `review-f3.md` (B in round 1), P3-1: **Not processed yet, and not recorded in `limits-b.md`**. `decide` returns `publish` when the root cannot resolve or open the database. `_own` cancels all verification processes for newly created nodes that are no longer within the current definition. The reviewer believes that these two paths cannot be reached from the current points of the engine. The document still states that “it should always be closed when verification fails”.
- S2 took five repair rounds because each round exposed another lifecycle gap (LL-37 in `wiki/LESSONS.vi.md`). Outside scope were Linux/POSIX (process enumeration returns `unknown`, so switching is refused), old versions reading S2 records, and anything requiring a live model.

<a id="8-review-codex-vòng-1-trên-dev2--dev3-0211"></a>

## 8. Review Codex Phase 1 from dev2 → dev3 (02/11)

Chief Directive 01/11 ~20:55 following Codex round 1 review on `2.4.0.dev2` (code `61862e6`, docs `953096a`): fix 2 P1 (F1, F2), 1 P2 (F3), 1 P3 (F4). Each finding has a red negative control on baseline `953096a` before the fix. Snapshot after fix: `2.4.0.dev3` = `5a7a8ef`. Finding → test case → expectation table: `D:/OneCrewRuns/v24/codex-r1/plan.md`. Sections §1–§7 above still describe dev2 (`61862e6`), not rewritten; all dev3 changes are here.

**Previous decisions:** All four findings have been corrected in the branch. There is a test result of “red → green”. There are also independent reviews. Only F4 is a document-based case; no separate reviews have been conducted yet. There is no Codex review for dev3 yet. There are no results for the dev3 and gate packages either. No push, no tagging, and no release.

<a id="81-bảng-finding"></a>

### 8.1 Table of findings

Line number is for the first edit (round 1); rounds 2–5 have moved lines, function name remains the same. Proof path is below `D:/OneCrewRuns/v24/codex-r1/` (unless `logs/`, is `D:/OneCrewRuns/v24/logs/`).

| Finding | Change (file:line, loop 1) | Red before / Green after | Test | Independent review (rounds, final results) |
|---|---|---|---|---|
| **F1 P1, S2:** runtime modifications are still accepted as correct artifacts | `onecrew/v2/hotfix.py`: `identity()` :211 hashes content of each file according to the RECORD of the checked wheel (does not read RECORD in venv); `interpreter()` :141, `entry_run()` :151 (`PYTHONVERBOSE`); `verify_installed()` :990 used in `_install` :1073 (new venv and reused venv), :1050 (already moved), :1280 (recheck). Rounds 2–5: venv creation milestone recorded in ledger, static check before running anything from venv, `.pth` reads utf-8-sig, one venv per ledger, `support cleanup --venv` (owner command) | Red: probe Codex `runtime_probe` on `953096a`: fix `diagnostics.py`, keep RECORD, `before []`/`after []`; `s2/red-953096a.txt` (20 tests, 16 failed + 1 error, including F2). Green: `s2/codex-probes/runtime_probe-fixed.txt` (`after_problems` lists `onecrew/v2/diagnostics.py`); `s2/green-final.txt` (103 OK) … `s2/round5-green.txt` | `tests/test_v24_s2_review2.py`: `RealVenvIdentity` (`test_f1_*`; real venv and wheel: intact, byte concatenation, modified, deleted, extra files, `.pth`, fake `.pyc`, wrong entrypoint), `RealVenvRound2` (`R2_01*`, `R2_03`–`R2_05`, `R2_11`), `Round2`–`Round4` (`R2_*`, `R3_*`, `R4_*`), `R5_01`; add to `test_v24_s2_installed.py`, `test_v24_s2_apply.py`; V27 package step | 4 rounds (r2–r5): r2 P1 3/P2 5/P3 5; r3 2/3/4; r4 2/2/4; **r5 (final) 0/1/4**; r5 P2 (abbreviated `--ven` slipped through block rule) fixed in `bb19222`, not reviewed separately |
| **F2 P1, S2:** rollback takes a data snapshot after the drill | `hotfix.py`: `_fenced()` :593 (fence and hash data in a single read), `_drill_copy()` :624 (fence each state root before copying; the copy must match that data), `_window()` :841 (verify after hook pointer), `_rollback()` :1169, new crash point `rollback_after_drill` :1201. Rounds 2–5: window calculated from the snapshot immediately before the first hook write to the snapshot immediately after the last hook write; violations are no longer dead ends; claims have expiration, renewal, and takeover when the process holding the claim dies | Red: `baseline/rollback_probe-953096a.json`: `result rolled_back` with `data_changed_since_drill true`; `s2/red-953096a.txt` (7/7 cases `RollbackWindow` and 2 cases `InstallWindow` failed). Green: `s2/codex-probes/rollback_probe-fixed.txt`: `result refused`; green as F1 | `RollbackWindow`, `InstallWindow` (`test_f2_*`; insert writes at every boundary, two consumers share one state root, crash after drill, control case unchanged), `rollback_window` in `test_v24_s2_installed.py` (real runtime), `R2_02*`, `R3_01`, `R4_02*`; step V28 package | as F1 (same 4 review rounds, same function) |
| F3 P2, B: A long chain of knowledge that has been lost or forgotten (`INPUT_DEPTH=3`) | `onecrew/v2/working_context.py`: Remove `INPUT_DEPTH`. `MAX_WALK=10000`: 34; `_walk`: 316 (each attempt is checked once). `_facts`: 279; `_edge`: 260; `_attempt_of`: 239; `_upstream`: 294; `_decision`: 228; `decide`: 342. If it’s not possible to check everything, then `input_changed`. Never try to check `publish`. After review: attempts are always taken from the list (`8424336`). The reason for holding is that it’s not possible to check everything (`5b24fca`). | Red: `b/probe-before-953096a.txt` (Probe Codex `chain_integration`: Recheck required. D `input_changed`, E `publish`, `verify E` were accepted); `b/red-test_v24_b_review2-12-953096a.txt` (12 tests: 10 failed, 2 errors); `b/red-p1-misattributed-155ed60.txt`; `b/red-r2-hold-text-31baabf.txt`. Green: `b/probe-after-fix.txt` (E `input_changed`, `verify E` were rejected); `b/depth_probe-after-fix.json`, `b/green-test_v24_b_review2-12.txt`, `logs/reg-r2-review2-r2.txt` | `tests/test_v24_b_review2.py`: `test_f3_a` … `test_f3_o` (15 tests): 7-node chain, order/memory, restart, new version of required items, fan-in/fan-out, unreadable receipts, receipts from other executors, 40-node chain, loop, missing start records, threshold `MAX_WALK`, incorrect receipts for attempts (`f3_m`, `f3_n`, `f3_o`); V26 package step | 2 attempts: `review-b/review-f3.md` P1 1/P2 0/P3 4 (P1-1: If a node attempts to send a message, but fails, then the attempt is abandoned. This issue has been fixed.) **`review-b-r2/review-f3-r2.md` (End) 0/0/4 P3**. These issues have been handled in `5b24fca`, `d2f1c5f`. |
| **F4 P3:** incorrect or outdated reporting/limits | Part 1 `9e9de4d`: gate count `61862e6` correct (217 runs, 2.097/2.097, 0 skip/xfail), 447 passed + 1 skip of 448, `limits-s2` no longer states "alpha S1/S2 only". Part 2 (this run): section 8 here, contract §6–§8, `limits-final.md` synchronized with `limits-s2.md`, `limits-b.md`, wiki; `docs/CHANGELOG.md` dev3 entry (`5a7a8ef`) | Red: read documentation `953096a` (`plan.md` F4 row). Green: documentation at `5a7a8ef` and this commit | None (documentation) | No dedicated independent review; Codex reviews in next run |

<a id="82-chủ-dự-án-thấy-gì-sau-khi-sửa"></a>

### 8.2 What the project owner sees after the fix

- **F1:** `support install` and `support recheck` no longer receive any events after the file has been modified. However, RECORD remains unchanged within the file. Check the contents of each file using the specified tools. Also, check for any strange files, `.pth`, `.pyc`, links, and junctions before running any commands related to the file. If the file doesn’t have a creation timestamp recorded in this log, then it shouldn’t be used again. The owner of the file should clean up the incomplete files using `support cleanup --venv` (the owner’s command, which was rejected in session AI). The hook doesn’t change when the command is rejected.
- **F2:** If the data changes during the training phase or when the hook is changed or the process is interrupted, the command (`refused`/`refused_unsafe`) is issued, and no hook is recorded. The results `rolled_back` or `switched` only occur when the data is correct as it was during the training phase. If the data changes after the first hook is recorded, then the recording command violates the transition window. However, there is no deadlock anymore. If the main program issues `rollback` or `install`, then the training is repeated using the current data. The state indicates that the hook is still active, and it is necessary to restart the Claude Code session.
- **F3:** If knowledge is required or the source is retrieved at the beginning of a long chain of nodes, then all nodes that follow behind it remain retained (`input_changed`). They are not published or verified, regardless of the length of the chain. Independent nodes continue to operate as usual. When it is not possible to complete the verification (due to insufficient data or incorrect attempts, loops, or violations of `MAX_WALK`), the result is that the nodes remain retained, and they are never published. The reason for retaining them is that verification cannot be completed.
- **F4:** The reports, contracts, and limitations mentioned are accurate regarding what exists and doesn’t exist in Dev3. There are no changes in behavior.

<a id="83-số-test"></a>

### 8.3 Number of tests performed

Read from the log tail (`Ran N tests`, `OK`, `OK (skipped=…)` or `FAILED`). None of the following logs contain the line `skipped`: 0 skip.

| Run | Code | Result |
|---|---|---|
| Integrated regression 2.4 (`logs/reg-int-v24-830af1a.txt`, 22:56:30–23:22:36) | `830af1a` (after round 2 of S2, F3 fixed P1-1) | `Ran 228 tests in 1565.184s`, `OK`: 228 units achieved, 0 units damaged, 0 skips |
| Integrated regression 2.4 (`logs/reg-int-v24-fe495c1.txt`, 23:54:15–00:29:50) | `fe495c1` (after round 3 of S2 and round P3 of B) | `Ran 238 tests in 2133.359s`, `OK`: 238 successful attempts, 0 failures, 0 skips |
| S2: Red on the baseline (`s2/red-953096a.txt`) | `953096a` | 20 tests: 16 failed, 1 error, 3 passed. |
| S2, Green Round 1 (`s2/green-final.txt`) | `0af3482` | 103 tests (one module S2, with `test_v24_s1_*`, `test_g1_core`): OK, 0 skip |
| S2, round 2: Red `round2/red-da9c913.txt`, Green `round2/green-r2final.txt` (under `s2/`) | `da9c913` → `a7964a3` | Red: 43 tests (16 defective, 2 with errors); Green: 142 tests OK |
| S2, round 3: `round3/red-830af1a.txt`, `round3/green-r3final.txt` | `830af1a` → `550f40a` | Red: 10 tests failed (6 broken, 4 with errors); Green: 151 tests passed OK |
| S2, round 4: `round4/red-fe495c1.txt`, `round4/green-r4final.txt`, `round4/green-r4fix.txt` | `fe495c1` → `daa3caa` | red 9 tests (7 failed); green 340 tests, 2 failed: 1 is an assertion of `R3_02` (fixed in this round, rerun in `green-r4fix.txt`), 1 is `test_g2_install` (below) |
| S2, round 5: `s2/round5-green.txt` | `34709d5` + Fix `bb19222` | 183 tests passed, 1 failed (only `test_g2_install`). 182 tests were completed, 0 skipped. The list of modules is not printed in the log. |
| B is red at the baseline level (`b/red-test_v24_b_review2-12-953096a.txt`). | `953096a` | 12 tests: 10 failed, 2 errors |
| B, green ring 1 (`b/green-test_v24_b_review2-12.txt`) | `3cf5b30` | 12 test OK |
| B, P1-1: Red `b/red-p1-misattributed-155ed60.txt`; Green `logs/reg-p1-green2-p1fix.txt` | `155ed60` → `8424336` | 2 tests were red (1 failed); 2 tests were green OK. |
| B, Round P3: Red `b/red-r2-hold-text-31baabf.txt`; Green `logs/reg-r2-review2-r2.txt` (Module `test_v24_b_review2`) | `31baabf` → `5b24fca` | Red: 4 tests failed (3 failed); Green: 15 tests passed OK; 0 tests skipped. |
| B. Regression of related modules (`logs/`) | `3cf5b30`, `8424336`, `5b24fca` | `reg-f3-b1-fix1` 125 OK; `reg-f3-b2-fix1` 146 OK; `reg-p1-b1-p1fix` 41 OK; `reg-p1-b2-p1fix` 146 OK; `reg-r2-b1-r2` 42 OK |
| Steps for package V26–V28 within the dev2 package (`pkg/v26-on-dev2-r2.txt`, `v27-on-dev2-r2.txt`, `v28-on-dev2-r2.txt`) | Dev2 package | All three of them FAIL (V26 93,2 s, V27 58,4 s, V28 67,5 s) |
| V26–V28 on the wheel, constructed from `fe495c1` (`D:/OneCrewRuns/v24 thu v2x fe495c1`) | `fe495c1` | Achieved (the number of times the tool agent operates) |

It’s broken from the beginning; no repairs were done. The 2.2 unit is also locked. `tests.test_g2_install.PackagingTests.test_the_templates_are_package_data_and_the_examples_keep_a_copy` is stuck with version `2.2.0.dev3`. The same problems occur in `61862e6` and `fe495c1` (`s2/round4/g2-packaging-on-fe495c1.txt`: `Ran 1 test`, `FAILED (failures=1)`). There’s no U1 available for this test.

<a id="84-cách-ly"></a>

### 8.4 Isolation

All turns (implementer, reviewer, regression, probe) run with `TEMP`, `LOCALAPPDATA`, `APPDATA` under `D:/OneCrewRuns/v24/tmp-int` and use fake `claude` or fake worker. Real hook ledger SHA256 `8ecf0fda5097d187…` identical before and after each agent turn and each regression (reported by implementer, reviewer, and regression log). Do not touch worktree 2.3, real ledger, currently used runtime, `state-v2-real`; no push, no tag.

<a id="85-gói-dev3"></a>

### 8.5 Dev3 package

Package `D:/OneCrewRuns/v24/pkg/onecrew-2.4.0.dev3-beta` (snapshot `5a7a8ef`, 28 steps): wheel SHA256. Results of the tests for this package are available (28 steps, time-consuming). The script has been tested, and it can be run again in the same directory. Not yet implemented.

<!-- v24:dev3-pkg -->

<a id="86-gate-và-hồi-quy-trên-dev3"></a>

### 8.6 Gates and regression on dev3

Gate 2.2 on `5a7a8ef`, and integrated regression 2.4 on `5a7a8ef`: not yet implemented. The two integrations in §8.3 are carried out on `830af1a` and `fe495c1`. This happens during rounds 4–5 of S2 (`f171ac9`, `bb19222`). Only during rounds 4–5 do separate modules of S2 get implemented.

<!-- v24:dev3-gate -->

<a id="9-review-codex-trên-dev3--dev4-0211"></a>

## 9. Reviewing the Codex from dev3 → dev4 (02/11)

Marks for Codex review: code `5a7a8ef`, `2.4.0.dev3`, package `D:/OneCrewRuns/v24/pkg/onecrew-2.4.0.dev3-beta`, wheel `35c78a4927dabc5a30ea2f6394362537731abac54e7ed240b4f5fc6188f92c29`. Documents checked out after the snapshot of the package: `c6f83e3`, `7e61b46`. Evidence of Codex: `D:/OneCrewRuns/codex-dev3-review-c2a9a088/` (`bytecode_probe.py`, `bytecode-result.json`: `marker_created true`, `entrypoint_exit 0`). The dev3 package remains unchanged; no modifications were made.

<a id="91-bảng-finding"></a>

### 9.1 Table of findings

| Finding | Cause | Fixing issues in the file: lines in snapshot dev4 | Negative control fails before the fix and passes afterward |
|---|---|---|---|
| P1 (S2). Execution started before invalid bytecode was rejected. | `identity` recorded the interpreter’s `.pyc` verdict but still called `entry_run` (`onecrew --version`). `verify_installed` reported the error only after execution. Rollback had the same sequencing problem when checking and running the old runtime (drill, `event_classes`). | In `onecrew/v2/hotfix.py`, see `unproven_caches` at 192, the pre-execution check in `identity` at 411–416, `verify_installed` reporting `entry_blocked` at 1310, the private `PYTHONPYCACHEPREFIX` for `entry_run` at 172–188, rollback checks in `_old_runtime` and `venv_caches` at 205 and 1558–1564, and the cache list on stdin at 165. | `tests/test_v24_s2_bytecode.py` used a real virtual environment with the checkout’s wheel installed by pip. On `7e61b46`, 7/8 tests failed (`reg-p1-bytecode-red-7e61b46.txt`). After the fix, 8/8 passed (`reg-p1-bytecode-green-p1fix3.txt`). Package step V29 still failed when run against the actual dev3 package (`pkg-red-dev3-V29-s2-bytecode.txt`). |
| P3 documentation in the package is out of sync | Dev3 package built from `5a7a8ef`; consolidated documentation updated after snapshot (`c6f83e3`) not included in package. In package: S2, B section of `limits-final.md` differs from `limits-s2.md`, `limits-b.md`; old claim line; README "not reviewed by Codex" differs from first line of limits | Dev4 snapshot contains updated documentation; `.pyc` line in "Trust Boundary" (`limits-s2.md`, `limits-final.md`), `HUONG-DAN-SUPPORT.vi.md`; README points to review line of Limits section (`build_milestone.py`) | `tests/test_v24_docs_sync.py` (each consolidated limits section = milestone file; claim states pid + creation time + renewal; trust line states `.pyc`). Step V30 package on dev3 package: FAIL for three reasons (`pkg-red-dev3-V30-s2-docs.txt`) |

<a id="92-hành-vi-mới"></a>

### 9.2 New behaviors

- `onecrew --version` of the verification process only works when all `.pyc` values from the source code in the wheel have a response of `same` (or `other interpreter`). If tag/magic is different, or if `.pyc` is not readable, or there is no response from the compiler, then `entry_blocked` is triggered. In this case, `exit` is left empty (meaning no program runs to produce an exit code).
- That execution `onecrew --version` reads bytecode from a separate empty directory (`PYTHONPYCACHEPREFIX`). It is deleted after execution. `.pyc` is replaced immediately after the comparison operation. It doesn’t run during the verification process. The next check (just before writing the hook and rechecking) will detect it.
- Back to the topic: After the old runtime version is matched with the new one, all `.pyc` values that have sources in `site-packages` of the old runtime version will be compared by the compiler of `-I -S` with their respective sources. If this comparison fails, then the old runtime version will be rejected before it can be executed. A long list of values is passed through the file as a substitute for the command line input (Windows has a limit of 32,000 characters per line).
- The remaining limitations: The comparison operation compares the code `.pyc` with the code generated from the source code. It does not detect any malicious code that might be present in the source code of the old runtime environment. The original Python and standard libraries are still considered valid, just as before.

<a id="93-kiểm"></a>

### 9.3 Verification

Do Claude run in this iteration (log under `D:/OneCrewRuns/v24/logs/`), unless otherwise indicated.

| Check | Snapshot / artifact | Result |
|---|---|---|
| P1 evidence, code not yet corrected | `7e61b46` (code = `5a7a8ef`) | `reg-p1-bytecode-red-7e61b46.txt`: 7 broken / 8 (Behavior: a marked file was created; `onecrew` of venv was executed); 1 control group achieved success. |
| P1 negative control, after fix | checkout | `reg-p1-bytecode-green-p1fix3.txt` 8/8; same process as S2 install and documentation `reg-s2-installed-fix-stdin.txt` 12/12 |
| V29, V30 within the dev3 package | Dev3 package | `pkg-red-dev3-V29-s2-bytecode.txt`, `pkg-red-dev3-V30-s2-docs.txt`: Both FAIL are valid reasons. |
| The probe of Codex simply changes the path of the wheel + version. | Wheel Dev4, clean Venv | `D:/OneCrewRuns/v24/codex-probe-dev4b/bytecode-result.json`: `before_problems []`, `cache_verdict differs`, **`marker_created false`, `entrypoint_exit null`** (dev3: `true`, `0`). The directory `codex-probe-dev4` represents an error in the path of the wheel (compared to RECORD in dev3). This isn’t taken into account. |
| Recover all modules `tests/test_v24_*` | `4f03e54`, `wf-v24` are clean. | `reg-v24-all-4f03e54.txt`: **259/259 achieved, 0 skips** (02:43:40–03:18:06) |
| Verify from the package | Dev4 package | `pkg-verify-2.4.0.dev4.txt` 30/30(V1–V16 recursive steps) 2.3V17–V30 years as a milestone; V29 19,5 s, V30 achieved); `pkg-wrapper-2.4.0.dev4.txt` `DAT` (the first task) 25/25, alpha 5/5); Run again with the same directory. `KHONG DAT` exit 2 (properly designed); `SHA256SUMS` 62/62 Joints`pkg-run-2.4.0.dev4.txt`) |

The recursive call on the tree being modified (`reg-v24-all-p1fix3.txt`, 255/256) isn’t considered valid evidence. The documents, the package, and the version have changed during this process. The only error in this call is `test_v24_s2_installed` (the fix wasn’t updated to the correct version). This issue has been fixed since the upgrade to dev3. The version is only updated when `pyproject.toml` matches `2.4.0.dev1`. The issue with `0b4f539` has also been fixed; the regex replaces all lines with the version information.

Don’t run: provider/model is true (no need for two findings); POSIX.

<a id="94-gói-dev4"></a>

### 9.4 Dev4 package

`D:/OneCrewRuns/v24/pkg/onecrew-2.4.0.dev4-beta` – Snapshot. `4f03e543118d4795578f5e90d8f4b7b36acbbb54`, version `2.4.0.dev4`, wheel `onecrew-2.4.0.dev4-py3-none-any.whl` SHA256 `8fa0dfde7698ca135dc591989e2c923b4ce4eb3b0a318c3f62322af90d3c8587`. Built using `D:/OneCrewRuns/wf-dev-tools/v24/run_final_package.sh 4f03e54 2.4.0.dev4` in the worktree of `wf-v24-final` (02:43:42). The dev3 package remains intact for traceability purposes.

The synchronized documents within the main package are as follows: `docs/limits-final.md` (each item = `docs/limits-<mốc>.md`; check using V30). `docs/limits-s2.md` and `docs/HUONG-DAN-SUPPORT.vi.md` (follow the rules specified in `.pyc`). README (The “Limit” field should be set to `limits-final.md` and version/commit/wheel must match the manifest. The review line points to the first item in the “Limit” field). `docs/CHANGELOG.md` (Dev4). Reports and contracts are included in the snapshot version. This item is added after the snapshot; see the checkout version for more details.

Test command (PowerShell, terminal of the owner):

```
powershell -ExecutionPolicy Bypass -File "D:\OneCrewRuns\v24\pkg\onecrew-2.4.0.dev4-beta\verify\thu-goi.ps1"
```

Running completes with line `DAT: goi 2.4.0.dev4 ... 30/30 buoc ...` indicating pass.

<a id="95-gate-22-trên-dev4"></a>

### 9.5 Gate 2.2 on dev4

Snapshot 2.2 on `4f03e54` (`D:/OneCrewRuns/wf-dev-tools/v24/run_gate.sh`, 02/11 03:18:18–06:02:28). It runs alone. Output: `D:/OneCrewRuns/v24/gates-tmp/wf-snapshot-gate-20261102-4f03e54`. Logs: `D:/OneCrewRuns/v24/logs/gate-snapshot-4f03e54.txt`. 286/286 Execution check passed. `failed []` Snapshot is intact. (`snapshot.intact true`, clean worktree at the commit point. File and Python fingerprints: `3.13.15`). Kit-Guard is functioning properly. 217 separate modules were tested: 2,097 passed, 2,097 passed, 0 failures, 0 errors, 0 skips, 0 expected failures, 0 unexpected successes (plus the logs for each individual test). Decisions made: `refused`, `release_delivery false`. Only 23 tests failed due to 13 partial failures and 10 blocked tests. These tests were related to items in gate `61862e6`. Gate is a testing tool: 2.2. Test 2.4 was executed in the regression phase §9.3 (259/259). The list of hooks remains unchanged during the testing process (`8d339faddcf7881…` before and after).

<a id="96-cách-ly"></a>

### 9.6 Isolation

Every iteration using `TEMP`, `LOCALAPPDATA`, `APPDATA` under `D:/OneCrewRuns/v24/tmp-int` (regression), the directory of each step of the package checking process, or `D:/OneCrewRuns/v24/gates-tmp` (gate). SHA256 is equal to `8ecf0fda5097d18…` before and after each iteration (log recording). Neither `wf-v23`, 2.2, nor `state-v2-real` are involved. There is no pushing or tagging involved. provider/model. is not called either.

<a id="10-review-codex-trên-dev4--dev5-0211"></a>

## 10. Reviewing Codex from dev4 → dev5 (02/11)

Marks for Codex review: Snapshot `4f03e54`, `2.4.0.dev4`, package `D:/OneCrewRuns/v24/pkg/onecrew-2.4.0.dev4-beta`, wheel `8fa0dfde7698ca135dc591989e2c923b4ce4eb3b0a318c3f62322af90d3c8587`. Evidence of Codex: `D:/OneCrewRuns/codex-dev4-review-af11587c/` (`rollback_caller_probe.py` → `rollback-caller-result.json`: `all_proven true`, `marker_created true`, `reader_pair[0].problems []`; `rollback_race_probe.py` → `rollback-race-result.json`: `guard_problems []`, `marker_after_classifier true`). The test of Codex uses wheel/process/SQLite as the actual value. There are no fake feedbacks/rights/leases; the process stops before the hook is written. It’s not a rollback during runtime. The dev4 package remains unchanged; no modifications have been made.

<a id="101-việc-local-còn-thiếu-lập-đầu-lượt-từ-hợp-đồng-2-và-finding"></a>

### 10.1 Outstanding local work identified at the start of the round from contract §2 and the findings

| The local aspect of things | Criteria for completion | Evidence |
|---|---|---|
| P1: The bytecode is replaced after the execution phase during the rollback process. | The steps for reading the logs and categorizing the events related to the rollback are not executed. `.pyc` is not replaced. The old runtime continues to read/categorize the events. There is no response provided, so it doesn’t form any path. The check before writing the hook is rejected. | `reg-p1rb-red-final-a0ac49d.txt` 4/14 red (marker) → `reg-p1rb-green2-p1rb-fix1.txt` 14/14. V31 FAIL in the dev4 package has improved in the dev5 package. The probe Codex in the wheel dev5 package is `marker_created false`. |
| Direct same-level error | Same program execution gate of the checked venv: step reads the ledger during drill install, recheck; terminal `PYTHONPATH` does not alter the checked runtime | `test_drill_reader_never_loads_the_venv_caches`, `test_drill_reader_runs_the_checked_venv_not_a_package_on_pythonpath` (red on dev4, green); install drill and recheck pass through the same `_onecrew` |
| S2 regression, and also 2.4 (S1, A, B, C remain unchanged in terms of code, but the snapshots change). | `tests/test_v24_*` Achieved on clean snapshot dev5. | `reg-s2-group-p1rb-fix1.txt` 93/93 (checkout); `reg-v24-all-387d3cb.txt` **265/265, 0 skip** on `387d3cb` is clean. |
| New beta version. Please check the artifacts. | The check for the package has been completed; the test script for the host `DAT` has been executed. However, the execution with the same directory was rejected. `SHA256SUMS` matches. The files in the synchronized package are [V30]. | `pkg-verify-2.4.0.dev5.txt` **31/31**; `pkg-wrapper-2.4.0.dev5.txt` `DAT`; run again in the same directory `KHONG DAT` exit 2; `SHA256SUMS` 62/62 (`pkg-run-2.4.0.dev5.txt`) |
| Final wheel in clean venv, path with whitespace | Negative control and control from wheel; module origin, entrypoint, version, hash; do not use checkout source | `codex-probes-dev5.txt`: SHA256 wheel = manifest; `onecrew` loaded from `D:/OneCrewRuns/v24/codex probe dev5/venv/Lib/site-packages`; `onecrew --version` = `2.4.0.dev5`; three Codex probes (unchanged copy) as §10.4 |
| Gate 2.2 in the final snapshot | All checks have been passed. `refused` is only due to the known gaps in the acceptance criteria. Each item has been checked individually. | §10.6 |
| Documents/Records | README, limits, guidelines, changelogs in the package; reports/contracts/wiki after the snapshot, with the package’s hash value included. | This section, contract §7, wiki CURRENT/LESSONS |

### 10.2 Finding

| Finding | Cause | Fixing issues in the file: lines in snapshot dev5 | Negative control fails before the fix and passes afterward |
|---|---|---|---|
| P1(S2) bytecode is replaced after the execution phase during the rollback process. | `_old_runtime` is equivalent to `.pyc` from the old runtime. Then, `_read_check` (`onecrew compat scan`, `plan show`, `engine …`) and `event_classes` run under the old runtime, with `__pycache__` from venv being used. Only `onecrew --version` of the identity has a separate bytecode directory (dev4). The same class: `_onecrew` inherits all the variables from terminal. Therefore, `PYTHONPATH` serves as a step to read the log files, which are processed by a different runtime. | `onecrew/v2/hotfix.py`: `checked_run` :174–188; `entry_run` is used:191–196; `_onecrew` (steps for reading logs during training, rechecks):445–448; `event_classes` (`-I -B -X pycache_prefix`):455–459. Tests: `tests/test_v24_s2_bytecode.py` :166–270. Package verification: `V31_PROBE` :1499; `v31_rollback_bytecode` :1564 (`docs/v24/tools/verify_milestone.py`) | It’s actually a wheel of checkout, pip. Through caller `_rollback`, there’s a task that gets recorded after the transfer. False: feedback, rights, reading records, leases, final events. `safe_point` stops before hooking up (like in Codex). Red on `hotfix.py` of `a0ac49d` (= dev4), with the final test file being 4/14. It fails due to markers (reading records, `PYTHONPATH`, classification steps, callers). 3 verifications and 7 cases from dev4 were successful (`reg-p1rb-red-final-a0ac49d.txt`). Green on 14/14 (`reg-p1rb-green2-p1rb-fix1.txt`). V31 on the main dev4 package: FAIL `DEFECT (Codex dev4 P1)` (`pkg-red-dev4-V31-s2-rollback-bytecode.txt`) |

<a id="103-hành-vi-mới"></a>

### 10.3 New behaviors

- All programs of venv have been checked. `hotfix` runs the identity’s `onecrew --version`. The steps of reading the log during testing, as well as the rechecking process, are carried out in `checked_run`. The bytecode is stored in a single empty directory (`PYTHONPYCACHEPREFIX`). The `-I` step of the classification process uses `-X pycache_prefix` and `-B`. Since `-I` ignores variable `PYTHON*`, there is no bytecode written to disk, and no variable `PYTHON*` is received from the terminal. The output `utf-8` is read correctly according to `run`. The directory is deleted after the execution is completed.
- `.pyc` is replaced immediately after the non-running operation. Those programs have been compiled from valid source code. The check that occurs just before writing the hook (`_old_runtime` in `check()`) shows that `.pyc` is replaced, but the operation is rejected with the message: “rollback refused, nothing switched”.
- Rights, data, and states: None of the rights or states change. The runtime remains intact, and it can still read and classify data properly (verification). The rewind records confirm that what has been done is indeed correct. If the cache changes during the writing process, the operation is rejected before writing the hook.
- Limitations: The source `.py` is modified during the comparison process. During runtime, it is only caught during the next verification step (before the hook is called). After the hook is called, it runs like Python does normally (with `__pycache__`). There is no need to keep checking continuously. The original Python and standard libraries are still considered valid.
- To correct §9.2: The line “long list passes through the temporary file” describes the intermediate state. Snapshots of dev4 (and dev5) transfer the cache list through the interpreter’s stdin, rather than through the temporary file.

<a id="104-kiểm"></a>

### 10.4 Verification

Does Claude run in this round? (Log under `D:/OneCrewRuns/v24/logs/`)

| Check | Snapshot / artifact | Result |
|---|---|---|
| Negative control P1, code dev4 | `a0ac49d` (code = `4f03e54`) + new test | `reg-p1rb-red-final-a0ac49d.txt`: 4 failed / 14, all due to a marked file being created |
| Negative control P1, after fix | checkout | `reg-p1rb-green2-p1rb-fix1.txt` 14/14 |
| Group S2 + documents | checkout (code = snapshot) | `reg-s2-group-p1rb-fix1.txt` 93/93 (07:32–07:47) |
| V31 within the dev4 package | Dev4 package, with V31 in the verification suite. | `pkg-red-dev4-V31-s2-rollback-bytecode.txt`: FAIL is correct. The verification has been successful. |
| Recover all `tests/test_v24_*` | `387d3cb`, `wf-v24` are clean. | `reg-v24-all-387d3cb.txt`: **265/265, 0 skip** (07:48–08:22) |
| Verify from the package | Dev5 package | **31/31** (V29 20,7 seconds, V30, V31 25,0 seconds achieved); script test `DAT` (first task 25/25, alpha 5/5); re-run with the same directory `KHONG DAT` exit 2; `SHA256SUMS` 62/62 |
| The Probe Codex on wheel dev5 has a clean environment, with a lot of white space around it. | wheel `6ed8ab8a…` | `codex-probes-dev5.txt`, `D:/OneCrewRuns/v24/codex probe dev5/`: Rollover caller `all_proven true`, **`marker_created false`**, `reader_pair[0].problems []`. Stop at a safe point. Race `guard_problems []`, **`marker_after_classifier false`**, consecutive operations are rejected `compat.pyc`. Probe bytecode dev3 `marker_created false`, `entrypoint_exit null` |

The string `real_paths` within `rollback-caller-result.json` indicates “installed dev4 wheel”. This is a fixed value in the Codex’s script. The actual value of “wheel” is dev5 (as indicated in lines `origin`/`version` of the log). It doesn’t actually run: provider/model is indeed true; POSIX is also true. Rollover on runtime/hook is also true.

<a id="105-gói-dev5"></a>

### 10.5 Dev5 package

`D:/OneCrewRuns/v24/pkg/onecrew-2.4.0.dev5-beta` – Snapshot. `387d3cbff8e74bebc760a2a178d95b58273f1d2e`, version `2.4.0.dev5`, wheel `onecrew-2.4.0.dev5-py3-none-any.whl` SHA256 `6ed8ab8a8568d271d4fd7d4b89f7bbb5ed98c8b387898f109c2f9b73ae409655`. Built using `D:/OneCrewRuns/wf-dev-tools/v24/run_final_package.sh 387d3cb 2.4.0.dev5` in the worktree, separated by `wf-v24-final` (07:48). The dev4 package remains unchanged.

The synchronized files in the package are: `docs/limits-s2.md`, `docs/limits-final.md`. The “Confidence Limit” line indicates that all programs in venv have read the bytecode from a separate empty directory. The first line indicates the review status dev4/dev5. V30 checks for consistency. There are also files `docs/HUONG-DAN-SUPPORT.vi.md`, README (version, commit, wheel according to the manifest). Finally, there’s `docs/CHANGELOG.md` (dev5). This section and the contract log are written after the snapshot. They aren’t included in the package.

The test command (PowerShell, the terminal of the owner; copies and keeps a copy in the new result directory):

```
powershell -ExecutionPolicy Bypass -File "D:/OneCrewRuns/v24/pkg/onecrew-2.4.0.dev5-beta/verify/thu-goi.ps1"
```

Running completes with line `DAT: goi 2.4.0.dev5 ... 31/31 buoc ...` indicating pass.

<a id="106-gate-22-trên-dev5"></a>

### 10.6 Gate 2.2 on dev5

The 2.2 gate snapshot on `387d3cb` (`run_gate.sh`, 2 November, 08:22:39–11:27:30) recorded **286/286 executed checks passed, `failed 0`, `receipted 286`**. The snapshot was intact (`intact true`, Python `3.13.15`). Output: `D:/OneCrewRuns/v24/gates-tmp/wf-snapshot-gate-20261102-387d3cb`. Log: `D:/OneCrewRuns/v24/logs/gate-snapshot-387d3cb.txt`. Counting every log containing a `Ran` line gives 219 logs and 2,107 tests for both dev5 and dev4 (`4f03e54`), with zero failures, errors, or skips on dev5. Section 9.5 reported 217 logs and 2,097 tests for dev4 after grouping duplicate logs. The decision remained `refused`, with `release_delivery false`, `pilot_passed false`, and `owner_acceptance false`. **All 23 issues matched dev4 item for item** in the two `decision.json` files’ `problems` lists. The only gaps were the known acceptance gaps for live providers, the pilot, and a previous real delivery. The run took 3 h 05 versus 2 h 44 on dev4 because the owner chose to build the 2.3 hotfix package concurrently (10:17–10:40). No test failed under load. The live hook ledger hash remained `8d339faddcf7881…`.

<a id="107-cách-ly-và-điều-kiện-bên-ngoài"></a>

### 10.7 Isolation and external conditions

All uses of `TEMP`, `LOCALAPPDATA`, `APPDATA` are isolated (`D:/OneCrewRuns/v24/tmp-int`, per-step package verification directory, `D:/OneCrewRuns/v24/codex probe dev5`, `D:/OneCrewRuns/v24/gates-tmp`). The SHA256 of the real hook ledger `8d339faddcf7881…` is identical before and after every run of dev5 (logged; last change at 02:20:51, from a different session, §9). `wf-v23` remains at `fe0a044`; no conflict with 2.2, the runtime currently in use, `state-v2-real`; no push, no tag; no provider/model invocation. One Python process (pid 21388, created 03:57:50, waiting for file `D:/OneCrewRuns/v24/gate`) existed prior to this run; its origin is unknown, and it is not terminated.

The remaining external conditions (not within this scope of authority): Codex review dev5; decision to release it; testing with real models; piloting; acceptance by the client. The acceptance gaps for the gates are discussed in §10.6.

<a id="108-ghi-nhận-review-codex-trên-dev5-0211-do-chủ-dự-án-chuyển-lại"></a>

### 10.8 Notes regarding the Codex on dev5 (02/11), as transferred by the project owner.

Codex verified: dev5 package 62/62 hashes match; gate 286/286 checks error-free, 23 `refused` items match dev4; contents of each file in the gate wheel and delivery wheel are identical; regression log 265 tests OK, package verification 31/31; three independent negative controls on dev5 wheel block old bytecode/rollback errors; snapshot code unchanged after verification, HEAD after snapshot only updates records.

The conclusions of Codex are correct: the P1 rollback performed by dev4 has been completed within the specified time frames. No new blockers have been identified in the changes that were reviewed. Dev5 can be submitted for testing. This **does not** mean that the entire product has been approved. It’s still necessary to verify the provider’s functionality and ensure that it’s completely safe. Dev5 package…`docs/limits-final.md` In the package labeled “dev5 has not been reviewed by the Codex yet”, keep it as it is. Do not make any changes to it. Try to get it tested. `docs/v24/BAT-DAU-THU-2.4.0.dev5.vi.md` (Aside from the package contents) This conclusion and these limitations should be noted: dev5 currently lacks any form of validation. API Of the hotfixes 2.3 (`plan advise --auth api` Not supported yet. Do not use dev5 for runtime support. SDK, hotfix 2.3 Integration using separate tasks. No cherry-picking. `a3d6a15` This time around.

<a id="109-review-codex-trên-hướng-dẫn-thử-0211-2-p2--1-p3-đã-sửa"></a>

### 10.9 Review of Codex according to the instructions in (02/11): 2 P2 + 1 P3. It has been corrected.

| Finding | Edit | Evidence |
|---|---|---|
| P2: Handmade items that are not yet isolated from the registry. (`init` indicates `%LOCALAPPDATA%\OneCrew\hook-projects.json` is true; `where.py` is selected based on `LOCALAPPDATA`). | Script outside of the package `thu-tay-dev5/chuan-bi.ps1` (replace `LOCALAPPDATA/APPDATA/TEMP/TMP` of the window with `<lab>/env`. Test the version. Independent copy of the project, `init`, `doctor`. Check the registry for errors. `vao-moi-truong.ps1` (new window). `don-dep.ps1`. Source code: `docs/v24/tools/thu-tay-dev5/`. Instructions: §2, §5. | `logs/guide-drill-chuan-bi.txt` 14:06: `DAT`. The registry is tested in the lab. The actual registry stores the hash values `aacad058…`. New windows have been created `doctor` 0 FAIL. Everything is cleaned up `DAT`. |
| P2 command returns no distinction between reinstalling the environment and going back after S2. (`hotfix.py` compares the runtime with the point before going back.) | Guidance §5: Separate A (only install wheel: pip overrides dev10). Also, separate B (already `switched`): only `support rollback`. Read hook/`support status`. The result is correct; no overrides are needed. Lesson 6 states that “the technique is not yet ready”. | Success: V22 of Lesson 1 is successful. It’s a successor to V21. `--only V22` doesn’t work because it requires V21. Rejection: V31 works independently. `logs/pkg-only-V31-s2-rollback-bytecode-dev5-guide.txt` `partial-pass 4/4` |
| P3: Name of the result folder | §3: `D:\OneCrewRuns\v24 thu cua anh 2.4.0.dev5 <yyyyMMdd-HHmmss>` is equivalent to `thu-goi.ps1` in the line `thu muc ket qua:`. | Comparison with `thu_goi.ps1` and the number of runs performed by the host 13:20 |

Do not rerun the gate, regression, or task 1; the dev5 package and task 1 results of the owner remain unchanged (`SHA256SUMS` 62/62 after the round).

<a id="1010-review-codex-bộ-script-thử-0211-1-p1--2-p2-đã-sửa"></a>

### 10.10 Review of the trial script (02/11): 1 P1 + 2 P2. It has been corrected.

| Finding | Previous (`c17e465`) | Edit | Evidence |
|---|---|---|---|
| P1 `don-dep.ps1` removes directories that are not related to the lab. Only `env\LocalAppData` is checked, along with `Remove-Item -Recurse` and `-Lab`. In the Codex, the directory with `keep.txt` is removed, while `DAT` remains unchanged. | `don-dep.ps1:8,12` | The ownership markers are set by `chuan-bi.ps1`: `<lab>\.lab-thu-dev5.json` (absolute path + nonce) **and** the item with the same nonce in `thu-tay-dev5\labs.json`. `don-dep.ps1` normalizes the path. It rejects items that contain packages, those that are more than 3 levels away from the root, link/junction is located in the lab or its parent directory. There are no ownership markers for `labs.json`. The structure is incorrect. The window is currently in the lab. After deleting the lost checksums, the actual registry stores the hash values. `vao-moi-truong.ps1` also only accepts items that have ownership markers. | `thu-tay-tests.ps1`: Old 2/11, new 11/11 (`logs/thu-tay-tests-old.txt`, `-new.txt`); `D:/OneCrewRuns/v24/thu-tay-tests new/results.json`: All these items related to lab, dummy, farming, etc. are set to `KHONG DAT (khong xoa gi)` for code 2. `keep.txt` is still present. The actual lab is cleaned up in `DAT`. It’s a second attempt to reject this request. |
| P2 instructs the execution of `powershell -File chuan-bi.ps1` (the child process). Then, it instructs that “both windows” should be used for the process (Codex: `PARENT_EXE_DEFINED=False`). | Instructions §2; `chuan-bi.ps1` uses `exit`, so it cannot be compiled using dot-source. | `chuan-bi.ps1` and `vao-moi-truong.ps1` are written for **dot-source**. `exit` (try/catch, `return`) isn’t used. `$labOk` and the variables within the window are called. If there’s a failure, then `KHONG DAT` is executed. The variables are deleted, and the window doesn’t close. `chuan-bi` ends with dot-source `vao-moi-truong` (recheck in the lab). The instructions in §2 are attached to `. "…\chuan-bi.ps1"`. Alternatively, a command `powershell -NoExit … -Command ". '…'"` can be used to open the shell that’s already in the lab. | Test `p2_dot_source_chuan_bi_leaves_the_window_in_the_lab`, `p2_new_window_dot_source_vao_then_harmless_report`, `p2_vao_refuses_a_folder_that_is_not_a_lab`; Practice the shell loop `-NoExit` (`logs/guide-drill-nested-noexit.txt`): `NESTED_LABOK=True`, `NESTED_EXE=True`, `NESTED_ENV=True` |
| P2 `vao-moi-truong.ps1:18` removes `CLAUDECODE` and `CLAUDE_CODE_CHILD_SESSION` (the indicator of the session AI of `ownership.py`) | The marker has been deleted (Codex: `AI_MARKER_AFTER=False`) | Delete that line. The script only changes 4 directories. And remember to check `ONECREW_LAB_REAL_LOCALAPPDATA` as well. | Test `p2_ai_markers_kept_and_owner_verb_refused` (The marker `fixture-marker` remains unchanged; `support confirm` is rejected in the test log due to “running inside an AI tool session”. Code 2 is displayed before the data is written to the file). Practice shell looping: `MARKER=fixture-marker` |

Fake parts in the test: AI marker values and "lab-like" directories; real parts: PowerShell child processes, filesystem, `onecrew init/doctor/support report/support confirm` of wheel dev5 on the test ledger. Do not rerun gate/regression/task 1; dev5 package `SHA256SUMS` 62/62 and the owner's task 1 results (`…20261102-132042`) remain unchanged; real registry `aacad058…` keeps the pre- and post-round hash (observe current state, do not infer "unchanged throughout history"). Script source: `docs/v24/tools/thu-tay-dev5/` (with `thu-tay-tests.ps1`), outside-package version `D:/OneCrewRuns/v24/pkg/thu-tay-dev5/`.
