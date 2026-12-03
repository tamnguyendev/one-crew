<a id="onecrew-230dev8--bản-alpha"></a>

# OneCrew 2.3.0.dev8 alpha

The author: Claude (Opus 5.5). The starting points are 2.3, 30/10/2026. Following the instructions given by the user 30/10 ~ 11:30: delivering the usable alpha version as soon as possible, and then completing the beta version.

This is the alpha version of the documentation that was submitted. This document is written separately.
- The overall roadmap is not being revised (as it is managed by Codex).
- The conditions for issuance remain unchanged. beta/stable Terms of the contract 2.3 (`HOP-DONG-2.3.vi.md` §10.5);
- It isn’t a verification process, and it doesn’t replace the verification done by the owner.

Alpha has demonstrated that the wiki flow operates from the package, as well as from the template project and the individual logs. Alpha **does not** have any demonstrations regarding the following aspects:
- The whole 2.3.
- It can be used with any provider.
- usage with a real ledger.

The version in `docs/` of the package represents the version at the time of package creation. Items §1 and §6 only exist in the version at the time of checkout (`D:\TamNT\Workspace\11.OneCrew\wf-v23\docs\v23\ALPHA-2.3.0.dev8.vi.md`). They are recorded after the checks are completed.

<a id="1-bản-nào-tải-và-cài-ở-đâu"></a>

## 1. Which version? Where should I download and install it?

It’s the alpha version `2.3.0.dev8` (pre-release), not the stable version `2.3.0`. It will be released in 13:54 and 30/10, just as was done with `v2.1.0`.
- The tag `v2.3.0.dev8` (with annotations) is present in the snapshot `fab7389187cd909c768fb65239b098d0571f7722`. It has been pushed to `origin` and `git@github.com:tamnguyendev/one-crew.git` (private repo; checked `isPrivate: true`). Read from `origin`: The tag points to `fab7389187cd`.
- The branch `claude/onecrew-2.3` has been pushed up to `origin` (new branch, no force applied). The first push was to `origin`, with 257 commits. Before pushing, any additional lines were removed from the branch. None of the lines resembled the secret key.
- **Package:** `D:\OneCrewRuns\v23\pkg\onecrew-2.3.0.dev8-alpha`. Command to try one command: `powershell -ExecutionPolicy Bypass -File "D:\OneCrewRuns\v23\pkg\onecrew-2.3.0.dev8-alpha\verify\thu-goi.ps1"`. Install the tool `pip install --no-index "D:\OneCrewRuns\v23\pkg\onecrew-2.3.0.dev8-alpha\wheel\onecrew-2.3.0.dev8-py3-none-any.whl"` into a new environment (README of package §2). Wheel SHA256 `878e87442f246246c7f315bb4d4c1fac175041eff18f15b4bfe38e4c93d1bf57`.
- **Don’t do anything:** No registry settings are configured, nor are any PyPI or GitHub releases created. The permissions for the repo are not changed either. No tags or artifacts are overwritten.

<a id="2-bạn-thử-gì-5-bước"></a>

## 2. What can you try? (5 steps)

1. Open **PowerShell of your own**, not during the AI session. Execute the command: `powershell -ExecutionPolicy Bypass -File "<gói>\verify\thu-goi.ps1"`. This command creates a new directory for the results, with its own environment, template project, and temporary tables. It doesn’t touch any real tables. The hook is still in use, PATH or the provider configuration is involved.
2. Read the last line. It’s time to press the `DAT: goi 2.3.0.dev8 qua bo kiem 16/16 buoc, task dau tien tu goi …, luong alpha 5/5 chang …` key and exit the program with code 0.
3. Open `<thư mục kết quả>\alpha\logs\` to view the actual commands for each stage. The output is stored in each individual file. Three files that deserve special attention:
   - `wiki-show-P1-C-text`: Node C accepts the rule that wiki rules are mandatory.
   - `wiki-history-1`: The results that have been checked by C are recorded as `verified`.
   - `wiki-show-P2-D-text`: The new root P2 indeed receives the information as recorded.
4. If you want to create a hand: follow `examples/first-task/README.vi.md` within the package. It’s necessary to use a **copy** of the project, along with a new state root.
5. Please provide feedback: The file `<thư mục kết quả>\alpha\feedback-alpha.zip` should be accompanied by a few lines describing what you see. The zip file contains logs for each command executed, the contents of each page on the wiki, and the results of each step taken. There are no environment variables, and there are no files related to your own work.

<a id="3-kết-quả-mong-đợi"></a>

## 3. Expected results

| Stage/Segment | You will see that… |
|---|---|
| S1 init and wiki | `init` creates `docs/wiki` (`README.md`, `project.md`, `lessons.md`). New wiki: 3 pages, 0 items, 0 issues. `init` doesn’t change any bytes in its second iteration. After adding `rules.md`, the wiki has items `a-value` and `no-two-lines`. There are 0 issues. |
| S2 tasks involve acquiring knowledge related to rights. | Plan P1 has been approved. Node C reads `a.txt`, `b.txt`, `spec.txt`; it writes `a.txt`. The value `a-value` is considered to be a **mandatory requirement**. |
| S3 result verified as knowledge | Worker of C declares a finding with source `spec.txt`, linked to check M1. Check M1 runs truly on C's candidate and passes. `wiki history` records `verified`, visible at project level, with evidence (receipt of the run and of the check). The initial declaration was a private observation of root, replaced by this record. Result of P1 is handed to the sample project |
| S4 root has been re-used. | Node D of the new plan P2 recognizes that this is a **valid application**. The old wiki rules (which require checking `a.txt` before making any changes) are now just a starting point that needs to be reviewed. Node D’s worker, which is incorrect by default, uses this recognition. Node E of P3 only reads `c.txt`, so it doesn’t receive any recognition or rules regarding this situation. |
| S5 guard hard link | A wiki page is a hard link to an external file within the project. It cannot be read. The name of the file along with the reason for creating the hard link is also provided. Files within a node become hard links after being processed. The node doesn’t execute any commands. The command that is used to create the hard link is “hard link”. There’s nothing from that file in the list of files. |

`hook-projects.json` is true, and `.claude\settings.json` is also true. These values can only be used to compare SHA256 before and after the process. The result line reads “khong doi”.

<a id="4-giới-hạn-và-cách-gửi-feedback"></a>

## 4. Limitations and ways of providing feedback

- The “Worker” is a `claude` dummy object. It serves as a test double; it doesn’t have a real model, and it doesn’t call any providers. It’s used to demonstrate the paths, labels, rights, and guards. It does not demonstrate whether the actual model is properly understood or used correctly. The actual model of the first task (part B in `examples/first-task/README.vi.md` §6B) isn’t executed in this version yet. That’s your task – to do so through subscriptions.
- **Review step:** When running in your terminal, the command is actually `onecrew owner approve` (`owner_step=real`). When running in session AI, this step is replaced by the fixture labeled `fixture` in the temporary window.
- **This version hasn’t been checked yet.**
  - The gate 2.2 is fully completed (286 checks) in the snapshot alpha.
  - Codex reviewed again.
  - usage with a real ledger or a real project;
  - Other providers than Claude Code CLI 2.1.286;
  - pilot.
- The limits specified for 2.3 remain unchanged. However, the items related to alpha have been completed (§5): `README.md` for package §4, and `docs/v23/tools/limits-final.md`.
- **Feedback:** Sent `feedback-alpha.zip` And those sentences that you hope for, and those sentences that you actually see. Meet… `KHONG DAT` So, send it along with the entire line. `- …` It’s already there above it.

<a id="5-danh-sách-blocker-duy-nhất"></a>

## 5. The only list of blockers

Classified according to the effects and evidence, not according to labels P1/P2/P3:
- A: Block alpha.
- B: There is no blocking of alpha versions. However, beta versions must be processed according to the contract.
- C: It will be improved later.

Each finding is compared with the current code and tests. It’s not defaulted to either open or closed status.

| # | Issue | Effects, evidence | Type | Status |
|---|---|---|---|---|
| A1 | **AL-01:** Images of the nodes’ ranges (`Snapshots.capture`). The source of these images is the engine, and the files are from the worker. The entire file is read, including any files that have hard links. | Data that is not within the scope of the provider’s authority: files that are outside of the project. Or, `.env` – which is what the snapshot rules prevent from being stored by the worker. These files are included in the snapshot under their normal names. In the `2.3.0.dev7` package, the confidential content of the file is located in `snapshots/blobs` and `attempts/…/stdin.txt` (the prompt is sent to the worker). The log is stored in `D:\OneCrewRuns\v23\alpha\try10 dev7\alpha-flow-log.json`. | A | **End:** `6d504c0`. Ca `tests/test_v23_alpha_links.py` (5 ca a01–a05) are red on `01c5831`. The colors have been corrected. Route S5 is shown in the alpha package (§6). |
| A2 | **AL-02:** Reads the wiki content using symlinks. It goes through junction points and reads the pages that have hard links. | Transferring data outside of one’s rights: The content of files located elsewhere becomes knowledge that is transferred to the node. | A | **End:** `6d504c0`. The w01–w05 cases are marked in red on `01c5831`. The green ones have been corrected. Stage S5 is located in the alpha package. |
| A3 | **FX-R06:** The directory name does not include the Git version number. The file is copied to another location using hard links (refer to `.env` for more details). | Data that are not allowed to be entered into the database | A | **Closed by AL-01:** The test `x04` has changed from an expected failure to a regression test. |
| A4 | The number “achieved” in the report includes both the tests that were skipped and those that resulted in expected failures. | The results were incorrect. For example, it was reported that “504 tests were successful”, but in reality, only 492 tests were successful. | A | **Conclusion:** Contract §6 has been revised to include two additional lines. From this version onwards, the terms “run” / “achieve” / “skip” / “known errors” are always included in the text (§6). The verification process for the counting steps is complete; there is no need to skip any steps. |
| A5 | Test or probe writes to a real hook registration ledger (twice on 29/10, each byte restored) | Make change to real environment | A | **close alpha flow via isolated verified:** `alpha_flow.py` and `thu-goi.ps1` run all commands with isolated `LOCALAPPDATA`/`APPDATA`/`TEMP` and compare SHA256 of two real files before and after; the continuation package verification kit is also isolated. Test repo part: B4 |
| A7 | The old gate is broken, and the Git system isn’t working either. | The race `.onecrew` temporarily becomes `R03/check.t41_gaps` bad on `c6d8477`. | A | **Conclusion:** `01c5831` – tested both red and green colors. `t41_gaps` and 6/6 also passed the test. The gate at `6cbcaa9` stopped at 141/286 without any issues. No errors were detected. It was marked as “disabled” (`CANCELLED.json`). This cannot be used as proof for the alpha snapshot. |
| B1 | Gate 2.2 is fully implemented in the final snapshot (286 checks, kit-guard). | Conditions of §10.5 | B | To make it beta. |
| B2 | The commands that only display the status of files (`plan show`, reports) still break the working tree. Git can store the blobs of files after hard links are created in the repo’s object store. | The content doesn’t go beyond the repo. No adapter reads it at all. It still violates the rule that “files with hard links cannot be read at all”. | B | Fix it before beta release. |
| B3 | The expected failure rate for Gate is to reach (`wfkit/gate.parse_unittest`). | Currently, none of the modules in the gate have any expected failures. `wfkit` belongs to a locked kit. | B | Consideration of beta before beta testing (kit-guard, exceptional mechanisms) |
| B4 | The test 2.2 has been locked (`test_g2_install`, `test_v2_trust_fixes`). This information is recorded in the hook registration table when running in debug mode. | It’s only harmful when running with no support. The runners in this round are always isolated from each other. | B | It’s necessary to have an exception for U1, or a guard at 2.3. Choose beta first. |
| B5 | `tests.test_v2_reviewer.RealCliTests` calls Claude out loud when there’s `claude.exe` involved. This happens once during the period from ~0,07 to USD, through subscriptions like 29/10. | It isn’t located in the alpha stream: the gate doesn’t have this module enabled. The receipt gates `b3ecc57`, `6cbcaa9` are not present. The package doesn’t contain this module either. So, this module is omitted in this iteration of the recursion. | B | The test is locked: a U1 exception from the owner or a clear “on” flag is required. |
| B6 | Create a real model for the first task and the alpha phase. The Codex will be reviewed again. | There is no evidence to support the existence of a real model. | B | Steps taken by the owner |
| B7 | 23 empty spaces for evaluation, pilot, and provider roles for 2.2 | Stable conditions | B | Leave it as it is. |
| C1 | Verifier: FX-R03, FX-R08, FX-R07 (junction has been fixed); name 8.3; rules for writing from the top; check `ids` when there is no ID; clean the filter in `.git/config`. | The report contains errors or refuses to provide safety information. It never makes any errors. | C | Documented limitation |
| C2 | Init and wiki: The time between the last step of checking the path and the moment when the file is created is quite short. A junction point is set at the right time during this process. | It’s necessary to have a process that runs at the right time. | C | Documented limitation |
| C3 | The imported tools from the package are written in Python. They are stored in the package itself (`__pycache__`). These tools are my own tools (`pair_v15`). | Add another file to the `SHA256SUMS` list. | C | The tool runs with `-B`. `alpha_flow` is used to compare the packets before and after processing. |

<a id="6-điều-kiện-giao-alpha-kiểm-trên-artifact-cuối"></a>

## 6. Conditions for providing alpha, and checking the artifact at the end.

Check the package `D:\OneCrewRuns\v23\pkg\onecrew-2.3.0.dev8-alpha` (construct 2026-10-30 and 13:32:17 from the snapshot `fab7389`). Do this step by step, without overlapping operations. Count the results: executed, successful, skipped, known errors, and errors related to writing operations.

| Alpha conditions | Result | Evidence |
|---|---|---|
| The version, commit, wheel, and manifest are all consistent. | Achieved: `2.3.0.dev8`, commit `fab7389187cd`, `stage: alpha`, wheel `onecrew-2.3.0.dev8-py3-none-any.whl` SHA256 `878e87442f246246c7f315bb4d4c1fac175041eff18f15b4bfe38e4c93d1bf57` File compatibility; `claims` All of them `false`; `SHA256SUMS` It doesn’t work. There’s nothing that works. `__pycache__` After all these steps have been taken | `manifest.json`; `D:\OneCrewRuns\v23\alpha\logs\package-intact-dev8.txt` |
| Clean up the entrypoint and have it run properly. | Achieved: The check is done 16/16 (new V2 version of venv; V3 version from source module `site-packages`). README 9/9 (venv with a space between elements; `--help`, return to 2.2, re-execute). | `D:\OneCrewRuns\v23\alpha\logs\verify-dev8-fab7389.txt`, `D:\OneCrewRuns\v23\alpha\logs\readme-drill-dev8.txt` |
| The wiki has announced that it will run from the wheel, outside of the checkout area. | It achieves: executing a command `DAT`, exiting with status 0 (13:39–13:43). In this process, the alpha thread is at step 5/5, the iteration counter is `fixture`. The first task is 25/25. It then re-enters the same directory where it was rejected earlier. The exit status is 2. | `D:\OneCrewRuns\v23\alpha\logs\wrapper-dev8.txt`; `D:\OneCrewRuns\v23 thu script dev8 claude\alpha` |
| Negative controls for blockers | passed: same `alpha_flow.py` of the alpha package on package `2.3.0.dev7`: S5 failed (5 conditions; secret file into `snapshots/…`, `attempts/…`); on alpha package: 5/5. V15 via CLI install: dev6 11 errors → dev8 0; Codex dev5 case via CLI install 0 errors | `D:\OneCrewRuns\v23\alpha\pair alpha dev7`, `D:\OneCrewRuns\v23\alpha\pair alpha dev8`, `D:\OneCrewRuns\v23\alpha\pair v15 dev6`, `D:\OneCrewRuns\v23\alpha\pair v15 dev8` |
| Isolate the project, logs, configuration, and provider. | Achieved: All commands with `TEMP`/`LOCALAPPDATA`/`APPDATA` individually. The template and temporary tables are also created. `claude` on PATH is a fake version of venv (checked before running the node). `hook-projects.json` is real, and `.claude\settings.json` remains unchanged (SHA256 is the same before and after). The dev5 → dev8 → 2.2 table is usable. | `alpha-flow-log.json` (`real_files`); `D:\OneCrewRuns\v23\alpha\logs\compat-dev5-ledger-dev8-package.txt` |
| Regression on snapshot `fab7389` | 2.3: 522 ran, 511 passed, 9 skipped, 2 known errors (expected failure). 2.2 (11 modules outside gate and 13 modules using the snapshot repository most): 417 ran, 414 passed, 3 failed, including: 1 pinned test version `2.2.0.dev3` from before; 1 environment error, `test_owned…survives_launcher_and_cancel` cannot create a process separate from the Job object in this session (`Access is denied`, fails identically on `6cbcaa9`), not counted as passed; 1 module name error due to my file list merging two names, those two modules run separately: 51 ran, 51 passed | `D:\OneCrewRuns\v23\dev7\logs\int-v23-fab7389.txt`, `D:\OneCrewRuns\v23\dev7\logs\int-22-fab7389.txt`, `D:\OneCrewRuns\v23\dev7\logs\int-22b-fab7389.txt`, `D:\OneCrewRuns\v23\alpha\logs\owned-6cbcaa9.txt` |
| The limits and areas that have not yet been checked are clearly indicated. | Achieved: §4, §5 (B, C), `README.md` of package §4 | — |
| Beta 2.2 and running | No changes: package `wf-handover-34eb7c4-hs2` 687/687 line `SHA256SUMS` matches, 0 files need to be corrected after 28/10 13:30. `hook-projects.json` is true, SHA256 `884335df…` is like 29/10 17:05. The process of the other session is not stopped (only the process gate of this iteration is stopped). | `D:\OneCrewRuns\v23\dev4\beta-check\after-alpha.json` |

**No:** The gate 2.2 is not fully covered in this snapshot (B1). The actual model is B6. The solution is also not available.

After the beta phase (30/10 19:50): there are 4 modules 2.2 that touch the “edit” area, but the gates do not function. These modules are `test_v2_report`, `test_wf_compat_scan`, `test_wf_packaging`, and `test_wf_plan_names`. The alpha regression does not function for these 4 modules. They operate independently in the beta snapshot `d35b810` (with all of alpha’s code included): 49 modules are active, and 49 modules achieve results (`D:\OneCrewRuns\v23\dev7\logs\int-22c-d35b810.txt`). There is no need to retrieve alpha again.

<a id="7-phần-còn-lại-để-lên-beta"></a>

## 7. The rest to beta

B1–B7 above, in order. The range A1/A2/B of 2.3 remains the same. The beta will:
- It’s built from a new snapshot, with the necessary modifications from B2 to B4. It’s still necessary for the owner to make a decision regarding the tests that are locked at B4 and B5.
- run full gate 2.2 on the same snapshot;
- check back from the package, including alpha stream.
