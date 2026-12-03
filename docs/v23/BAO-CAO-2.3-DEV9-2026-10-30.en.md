<a id="onecrew-23--bản-beta-230dev9-hoàn-tất-phạm-vi-23-phát-hành-prerelease-beta"></a>

# OneCrew 2.3.0.dev9 beta prerelease — completion of the 2.3 scope

Author: Claude (Opus 5.5). The implementation was carried out according to user instructions 2.3, 30/10/2026. According to the instructions 29/10, “The current task should be continued. All areas OneCrew 2.3 have been finalized, and the version 2.3 should be released after proper verification has been completed.” The scope includes three main documents: Codex revisions 29/10 17:31–17:36 (roadmap §0.2, design and delivery of wiki-init: WI-01…05), and [Contract 2.3](HOP-DONG-2.3.en.md) §10. This is a self-verification by the author, along with an independent review by an agent. It has not yet been reviewed or approved by the Codex. Previous reports: [BAO-CAO-2.3-DEV6](BAO-CAO-2.3-DEV6-2026-10-29.en.md). The dev6 package was not delivered; dev7 replaced it. The alpha version `2.3.0.dev8` has been delivered earlier, according to instructions 30/10 ~11:30 (“Deliver ALPHA as soon as possible, then complete BETA”; documentation `ALPHA-2.3.0.dev8.vi.md`). This version is the beta version: it includes additional corrections from B2, along with all necessary gates 2.2 for the correct snapshot of the package.

**Version:** The version in `docs/` of the package represents the version at the time of package creation. §1, §3 (results), §5 (the “after” section), and §6 are only available in the version in `D:\TamNT\Workspace\11.OneCrew\wf-v23\docs\v23\BAO-CAO-2.3-DEV9-2026-10-30.vi.md`, as recorded after verification. The package does not self-certify itself.

| | |
|---|---|
| Branch | `claude/onecrew-2.3`; push to `origin` along with the tag when it’s released (§1) |
| Version | `2.3.0.dev9` is a pre-release **beta** version, in accordance with the conventions set forth in `2.3.0.devN` of Contract §1. |
| Package | `D:\OneCrewRuns\v23\pkg\onecrew-2.3.0.dev9-beta` |
| Release target | tag `v2.3.0.dev9` and the branch above `origin` (`git@github.com:tamnguyendev/one-crew.git`, private repo). Also, `v2.1.0` and alpha `v2.3.0.dev8`. |

<a id="1-đã-phát-hành-loại-bản-nào-ở-đâu"></a>

## 1. Which version has been released, and where?

It’s a beta version `2.3.0.dev9` (pre-release), not a stable version `2.3.0`. It will be released in 19:54 30/10, according to the methods used by `v2.1.0`. It’s also an alpha version `v2.3.0.dev8`.
- Tagged with `v2.3.0.dev9` (with annotations) in the commit snapshot `d35b8108ea19a40eaac349210803b1edfb4318c6`. Pushed to `origin` and `git@github.com:tamnguyendev/one-crew.git` (private repo). Read from `origin`: the tag object is `fabcda96db8e`, which points to `d35b8108ea19`.
- The `claude/onecrew-2.3` branch is pushed up to `origin` (fast-forward, no force applied). There are 7 new commits that are pushed up to `origin` compared to the alpha version. Before pushing, the lines that were added were checked: none of the lines resembled any secret keys.
- Packages: `D:\OneCrewRuns\v23\pkg\onecrew-2.3.0.dev9-beta` (local), `manifest.json` commit `d35b8108ea19`, and `onecrew-2.3.0.dev9-py3-none-any.whl` and SHA256 `cbd8bc8bd171c50c3fb2ec07ce6d06b0f3d180a3b352eaa34b7d7877f2bbb549`. The existing files are matched accordingly.
- **Don’t do anything:** No registry, PyPI or GitHub Release is configured. Therefore, nothing is created. The permissions for the repo are not changed. No tags or artifacts are overwritten.

<a id="2-người-dùng-dùng-được-gì"></a>

## 2. What can users use?

- From alpha `2.3.0.dev8`: It’s an image of the nodes that are being processed by the worker. The wiki reader doesn’t read files with different names on the disk, whether they’re hard links, symlinks, or junction points (AL-01, AL-02). The nodes aren’t running, and the pages aren’t being read. A reason is also provided. Previously, the content of `.env` could be entered into the worker’s prompt. The script attempts to execute an additional alpha 5 stage of processing (init and wiki, knowledge for tasks, results have been verified, new root values are used again, hard link protection is applied). This results in `feedback-alpha.zip` being left behind.
- B2 (beta): Commands that only display status information (`plan show`, reports, so evidence, handoff) no longer compress the content of the filenames that have hard links or are located after junction points. In the tree structure, there’s a marker that indicates the size, the time of modification, and the file ID. Therefore, even if the artifact changes, the content doesn’t actually get stored in the repository’s object storage.

- **Wiki immediately on init (2.3-A1, WI-01…05).** `onecrew init` creates `docs/wiki/` scaffold with `README.md` (how to write), `project.md`, and `lessons.md`. If wiki exists, `wiki.paths` or shared wiki via link already has pages, init reuses. Re-run changes no bytes. Init does not overwrite, does not write outside repo or via link, does not write to `.git`/`.onecrew`/`.claude` regardless of naming. Broken `config.json` stops init and writes nothing (previous version overwrites it). Scaffold generates no knowledge items. Guide: `docs/HUONG-DAN-WIKI.vi.md` §0.
- **Reading and delivering knowledge (2.3-A1).** The worker of the engine receives a package of knowledge that comes from the wiki and the database. This knowledge is delivered according to the permissions of the node, as well as the relevance and threshold requirements. The mandatory steps are carried out without any interruption. The worker continues to read the information using the pointer. The receipt confirms that the delivered package is indeed the correct one. Command: `onecrew wiki show|read|pages`.
- **Knowledge is recorded with evidence, and it can be reused through the root node (2.3-A2).** When the checks performed by the node confirm something, that information is recorded for the project. The new root node and new processes are reused. Updates, replacements, and storage are effective for subsequent accesses. No resources are lost during the update process. The entities responsible for storing this knowledge belong to the project. Two projects with `--key` are considered as such entities. The command is `onecrew wiki record|withdraw|archive|summarize|export|history`.
- **Cleanup and takeover of (2.3-B).** If controller `engine step` is dead, then `onecrew executor recover` confirms that the cleanup has been completed. The next step is to keep the node running again, once more within the same budget.
- It’s old-fashioned. The project is already outdated. `init` By… 2.2: Running `onecrew init` This version has been tested once. The logs, configuration files, and budget remain unchanged. The hook is now pointed to a new command. A new wiki framework has been added. The plan is reviewed and executed. 2.2 This version can continue to run (step V16 of the verification process). Back to the previous state. 2.2 By the wheel in the package (§4).
- **Hook and plan lint** (fixes from beta R15, as in version `2.2.0.dev19`): `Remove-Item Env:X -ErrorAction SilentlyContinue` is no longer considered a file marker. `<`, `>`, and `|` in the string with brackets are no longer interpreted as redirects. `plan lint` clearly states that `budget.max_calls` should not be counted during the period under AI. The “hook” function is called once when the owner’s timeout occurs, and it does not prevent the process from continuing after that timeout.
- Fixing errors from the Codex reviews (dev2, dev3, dev5), as well as from the verifier.
  - The template `ids` contains either a “neo” or a “flag”. For `(?i)`, there are two IDs that differ only in whether they are uppercase or lowercase. The check for `ids` indicates that no ID was found. Previously, it was possible to pass the test without any checks.
  - The short name 8.3 was rejected right when it was proposed. The directory does not have any `.env` identifiers.
  - forbidden files not read under different names: for Git artifacts, a name in the working tree being a hard link or passing through a junction (even if in index and `.onecrew`) stops the check run and halts the plan approval command, stating reason, before Git reads content (previously `.env` or `~/.ssh` content could enter receipt and tree be pinned);
  - The text source (`- [S1] ../x.md — …`) retains a leading period. Meanwhile, (`./x`, `../x`) only account for the page borders. The missing source no longer exists in the file with the same name in the repository. This error originates from (2.2).

  Knowledge: It is required to continue reading after the upgrade, with the target being the correct subject. The item 2.2 with the key `lesson-` does not match any actual lesson. `wiki history` does not reveal any information about other projects. The item on the page outside the budget can be recovered. Add `onecrew --version` as well.

<a id="3-kết-quả-kiểm-và-giới-hạn-còn-lại"></a>

## 3. Results of the checks and remaining limits

<a id="30-tóm-tắt"></a>

### 3.0 Summary

- **Check the package `2.3.0.dev9`** (snapshot `d35b810`, wheel `cbd8bc8b…`): the check package is 16/16; README 9/9. The first task is 25/25, which is mandatory. The script attempts to execute the print command `DAT`. It then exits with status 0. If it tries to run again in the same directory, it will be rejected. It exits with status 2.
- **Negative control via CLI install:** init creates wiki (V15): wheel dev6 package 11 errors → wheel dev9 0; Codex dev5 case: wheel dev5 14 + 4 errors → wheel dev9 0.
- **Data and previous actions:** The records written by wheel dev5 are read and used by wheel dev9. Then, wheel 2.2 also reads those records. Plan 2.2 can be executed, and 2.3 can continue to be executed (V16).
- Regression on snapshot `d35b810`: 536 tests 2.3 and 467 tests of 24 modules 2.2 (11 outside gate, 13 use snapshot repository the most); 56 other modules 2.2 touch the edit area running in the gate on the same snapshot (§3.5); 4 gate modules can not run separately on the snapshot: 49 run, 49 pass. Two errors of the regression 2.2 are pre-existing: a version pin test, an environmental error of this session (§3.4).
- **Gate 2.2 on `d35b810`:** 286/286 checks are passed; the decision `refused` is made only because there are 23 empty spaces that need to be filled, just like in beta.

<a id="32-gói"></a>

### 3.2 Package

`D:\OneCrewRuns\v23\pkg\onecrew-2.3.0.dev9-beta`: 46 files (45 lines of `SHA256SUMS` plus itself), built 2026-10-30 15:37:27 from snapshot `d35b810` via `docs/v23/tools/build_milestone.py` in a separate checkout `wf-v23-dev4`. `manifest.json`: version `2.3.0.dev9`, commit `d35b8108ea19`, wheel `onecrew-2.3.0.dev9-py3-none-any.whl` SHA256 `cbd8bc8bd171c50c3fb2ec07ce6d06b0f3d180a3b352eaa34b7d7877f2bbb549`, wheel rolled back to `onecrew-2.2.0.dev18-py3-none-any.whl` SHA256 `0346577e…ef9bd2` (identical byte-for-byte to the beta package), `claims` all `false`. Dev5 and Dev6 packages remain unchanged (39/39 and 41/41 lines of `SHA256SUMS` match after reconciliation).

<a id="33-kiểm-từ-gói"></a>

### 3.3 Checking the package

- **Checklist – 16/16 (15:37–15:43, `python -I`); the directory `D:\OneCrewRuns\v23 thu dev9\verify` is outside the checkout area, and there’s a space between them. `LOCALAPPDATA`/`APPDATA` are separate items. Report `D:\OneCrewRuns\v23 thu dev9\verify\verify-report.json`.** V1–V14 are similar to dev6. New:
  - **V15 init-wiki:** `pass`. CLI of the installed wheel: new repo has a 3-page frame and 0 sections; second initialization does not change bytes; reuse existing wiki, `wiki.paths` directory, multiple directories; reject broken `config.json`, junctions outside, files in the directory without logging; complete the unfinished frame; keep the modified frame page; project 2.2 re-initialization preserves the ledger, config, and hook.
  - **V16 old-work:** `pass`. The plan has been approved and executed using the wheel 2.2. This wheel is then lifted up, and `init` is also executed. Then, the process continues until it’s completed. The old events remain unchanged, with each byte being preserved as it was. `compat scan` of 2.3 is the same as 2.2.
- **README of the package — 9/9** (log `D:\OneCrewRuns\v23 drill dev9\drill.txt`): hash match, check 16/16, venv with a space, then wheel + `--help` with `wiki`. Return to `2.2.0.dev18`, and repeat `2.3.0.dev9`.
- The first task from the package is 25/25 – a mandatory step. There are also 2 steps that simply involve recording information; log `D:\OneCrewRuns\v23 task dau tien dev9 ai\drill\first-task-drill-log.json`. There’s also step `init` (a wiki template created by init), and `wiki-empty` (a template that doesn’t create any entries). The user-added entries are then assigned to the node with the necessary permissions. This process occurs during session AI. The step of reviewing the plan `onecrew owner approve` is replaced by a fixture with the label (`owner_step_mode=fixture`). This isn’t an action performed by the owner.
- **Script attempts to execute a command (`verify\thu-goi.ps1`, 15:48–15:52), to the new directory `D:\OneCrewRuns\v23 thu script dev9 claude`. Result: `DAT: goi 2.3.0.dev9 qua bo kiem 16/16 buoc, task dau tien tu goi 25/25 buoc bat buoc va luong alpha 5/5 chang (buoc duyet plan: fixture). Day khong phai nghiem thu.`. Exit code 0; log `D:\OneCrewRuns\v23\beta\logs\wrapper-dev9.txt`. Re-run in the same directory: `KHONG DAT`. “Chua chay gi”, exit code 2; log `D:\OneCrewRuns\v23\beta\logs\wrapper-dev9-reuse.txt`.**
- **Negative control init via CLI install, same V15 oracle of package:** wheel dev6 package (`f4819c5a…`, no wiki when init) 11 errors; wheel dev7 package 0 errors. Results `D:\OneCrewRuns\v23\beta\pair v15 dev6\v15-pair.json`, `D:\OneCrewRuns\v23\beta\pair v15 dev9\v15-pair.json`.
- **Ca of Codex dev5 via CLI installed:** same script `scenario_codex.py` as red times on wheel dev5 (BAO-CAO-2.3-DEV6): wheel dev5 collision 14, docverify 4, general 0 error; wheel dev9 0, 0, 0 (module loaded from `site-packages`). Results `D:\OneCrewRuns\v23\beta\cli green dev9 package\cases-cli.json`.
- **Old data:** The temporary records for two projects are stored using wheel dev5. They can be read and used with wheel dev9. Additionally, they can be read using wheel 2.2: `pass`. The results are `D:\OneCrewRuns\v23\beta\compat dev5 ledger dev9 package\compat-dev5-ledger.json`.

<a id="34-hồi-quy"></a>

### 3.4 Regression Analysis

The environment is similar to a “gate” (where `CLAUDECODE`, `CLAUDE_CODE_CHILD_SESSION` are set to `TEMP`, `LOCALAPPDATA`, `APPDATA` during the running phase). There are no consecutive runs, and no overlapping runs occur.
- All modules `tests/test_v23_*` on the snapshot `d35b810`: 536 are running; 525 have succeeded; 9 have been skipped due to errors. There are 2 known failures (14:42–15:06). The log for `D:\OneCrewRuns\v23\dev7\logs\int-v23-d35b810.txt` indicates that 9 tests were skipped due to certain conditions. These conditions include: no second Windows session, no ability to create symlinks, and the drive not having a name (8.3).
- 24 modules 2.2 (11 touch modified regions that gate does not run: install, plan, verifier, lint, snapshot; 13 use snapshot repo most), on snapshot `d35b810`: 467 run, 465 pass, 2 fail, 15:06–15:37; `test_native_owned_runner_survives_launcher_and_cancel`: environment error: this AI session does not allow creating a process separate from Job object (`Access is denied`); fails identically on `6cbcaa9`, log D:\OneCrewRuns\v23\alpha\logs\owned-6cbcaa9.txt; not counted as pass; `test_the_templates_are_package_data_and_the_examples_keep_a_copy`: pinned `version = "2.2.0.dev3"` from build 2.2.0.dev3; fails identically on beta `2.2.0.dev18` (`34eb7c4`) and on `4bb41b3`, log D:\OneCrewRuns\v23\dev7\logs\pin-g2-install.txt; not part of gate; log `D:\OneCrewRuns\v23\dev7\logs\int-22-d35b810.txt`. 56 other modules 2.2 touch modified regions present in gate: they run once, on snapshot, in gate (§3.5), not rerun here. 4 modules thought to be in gate but gate does not run (`tests.test_v2_report`, `tests.test_wf_compat_scan`, `tests.test_wf_packaging`, `tests.test_wf_plan_names`) are run separately on snapshot: 49 run, 49 pass, log `D:\OneCrewRuns\v23\dev7\logs\int-22c-d35b810.txt`; alpha run and prior runs did not run them. Remove `tests.test_v2_reviewer` (calls real Claude when `claude.exe` exists).
- Number of tests performed on `1c09994` (before the two final revisions: `3f3edb7` for the document verifier, `01c5831` race `.onecrew`): 504 tests 2.3 `OK (skipped=9, expected failures=3)`; 361 tests 2.2 for the same test with a corrupted version. Logs: `D:\OneCrewRuns\v23\dev7\logs\int-v23-1c09994.txt`, `D:\OneCrewRuns\v23\dev7\logs\int-22-1c09994.txt`.
- Number of tests conducted on `4f6a707` (before the revisions in DX and subsequent revisions by the review verifier): 460 tests for 2.3 `OK (skipped=8)`, and 965 tests for 2.2. The same test was performed for all versions with faulty code. Logs for `D:\OneCrewRuns\v23\dev7\logs\int-v23-4f6a707.txt` and `D:\OneCrewRuns\v23\dev7\logs\int-22-4f6a707.txt` are also available.

### 3.5 Gate snapshot 2.2

30/10 15:57–19:48 (3 hours and 51 minutes), runs alone. The command `wfkit.development_gate snapshot` is present in the commit `d35b810` within the separate worktree.
- Result: `D:\OneCrewRuns\v23\gates-tmp\wf-snapshot-gate-20261030-d35b810`; log of the command `D:\OneCrewRuns\v23\dev7\logs\gate-snapshot-d35b810.txt`.
- The previous gate rounds: On `c6d8477`, it stops at 179/286 because of the race at `.onecrew`. The index is temporarily adjusted to `01c5831`. On `6cbcaa9`, it stops at 141/286. No errors were detected. When the indicators 30/10 ~ 11:30 switch to alpha (`CANCELLED.json`), no receipts from either of those rounds are counted for this snapshot.
- **Snapshot:** `intact: true`; build `dirty: []`; Python 3.13.15.
- **Check:** 286/286 has a receipt. `failed: []`: 217 runs on different modules. 2,097 tests were successful. 0 skips occurred. 0 errors were reported. All receipts include the commit `d35b810` and the wheel of the gate.
- The wheel of the gate is different from the wheel of the package in terms of bytes. In terms of content, they are similar: the wheel of the gate is `2312a896192c519ca634acfeb23d4ba76d92ca66d41c72ae333ecbee0d2abbba`, and the wheel of the package is `cbd8bc8b…`. They have the same commit and version. The files within 132/132 are identical in every byte. The value of 3.3 corresponds to the wheel of the package. Edit 31/10 (Review Codex): The old statement “The gate operates on the wheel of the gate” is incorrect. Please refer to the actual execution code below.
- **Installation and source code:** The installation steps for the module show that the module is loaded from the Venv of the gate. The checkout attempt fails, just as expected. This result is only true for the installation steps alone.
- Source of execution for each unittest (correction) 31/10): `wfkit/gate.py` (`run_unittests`) Running `python -m unittest` Using Python systems, with… `PYTHONPATH` And… `cwd` It’s placed in the checkout of the snapshot. This is a regression against the code of the snapshot itself, not a check against the wheel.
  - 22/217 Number of times the wheel was used (`wheel_used`). Also includes tests related to the self-installation of the wheel in the gate.
  - There are 195 attempts that have not been recorded. The absence of records doesn’t mean that those attempts failed. It simply means that those attempts couldn’t prove that the source of those attempts was indeed a “wheel”.
  - The checks on the package or CLI are located in §3.3. All workers in both locations are considered “fixtures” (`claude` is a dummy). This time, no actual provider is running.
  - The number of successes is 2,097. This is correct. All 217 logs ended with `OK`. There were no failures or unexpected failures. The Codex has confirmed this by checking the data again.
- **Self-check documentation T38a:** pass, 155 negative controls and 18 controls.
- **kit-guard: passed.** U1 exception `U1-20261029-V23-PIN-1..3` used correctly for three pinned files as in dev5 (3 uses); namespace lineage passed.
- The decision gate: `refused`, 23 issues. All of these are empty spaces that need to be filled in: 13 `acceptance-partial` and 10 `acceptance-blocked`. This is similar to the “beta gate” mechanism. The “execution check passed” is different from the final decision of the gate.

<a id="31-giới-hạn-còn-lại-đã-ghi-không-tính-là-đã-khép"></a>

### 3.1 Remaining limits (recorded, not considered as completed)

- **Trial version:** Not yet reviewed or tested in a real environment. The Codex has not been reviewed yet. There are 23 empty fields that need to be filled before testing can begin. The pilot and provider of 2.2 will remain unchanged.
- **Fake Worker:** It’s used for training purposes using `claude` as a fake element. It’s used to demonstrate the path, labels, and receipts. It doesn’t actually help in understanding the real model. Part B (the real model) hasn’t been executed yet in this round of training.
- **Init and wiki:** There is still a very short time gap between the time when the path is evaluated and the time when the file is created. A junction point can be added at that time without any restrictions. The item 2.2 corresponds to the key `lesson-<mã>` of the lesson in another project. In that case, the ID of that lesson is used (the hash code must be known in advance). Details: `docs/HUONG-DAN-WIKI.vi.md` §7.
- **Verifier:**
  - The artifact “Git” has a name that refers to it being a hard link or a junction point. The request to check doc/data/ops/command was denied, along with the reason for the denial (reviewer: `inconclusive`). The link was also not displayed during the check process, as indicated by receipt `inconclusive`. Additionally, `plan approve` was also denied. Instead of simply indicating that the file hasn’t been checked yet and needs to be checked again, the request was completely denied. This applies even when the plan doesn’t have any nodes to be checked (only the owner-manual method is used). It also applies when the repository deliberately keeps two identical files using hard links. The solution is to replace the link with a copy of the file, or to remove the file from the working directory and then re-run the process.
  - The commands that only display the status of files (`plan show`, reports) break down the working tree, but they do not read the names of files that have hard links or are located after junctions. Those markers are based on the file size, the time of modification, and the file ID (B2). The fake markers are represented by a normal file, which contains exactly the same content as the original file. However, when the content is changed while keeping the size and modification time unchanged, no changes are detected. This only affects the commands that display the information. The verifier rejects trees that have links. The processing time is approximately 2,4 times longer (3,000 files: 1,6 seconds → 3,7 seconds). There is a delay between the time when the link is checked and the time when Git reads the file. `.gitignore` is located after the junction, and it exists from before that time.
  - A clean filter in `.git/config` can introduce other contents into the tree (from 2.2). It’s necessary to modify the configuration of the repo, so that workers won’t be able to write anything there.
  - A directory that isn’t a Git directory: Any hard link can serve as a directory, along with a reason for doing so (`2.3.0.dev8`, AL-01). This used to only apply when the directory name was prohibited. `.onecrew` cannot be read as it was before. The junction point lies deep within a prohibited directory (after the first file). It doesn’t stop directory naming, and nothing can be read through it.
  - The check `ids` on the document does not pass, as there is no ID associated with it. This applies even to plans that have been approved before this revision. The behavior has changed: `ids` is removed from the markers, or an ID is added instead. For `(?i)`, the ID is compared based on regular characters, just like how regex works. For `(?i:..)`, the ID is compared exactly as it is written.
  - The pattern `ids` has a “neo” that is part of the selection group (`(?:^|\W)REQ-\d+`). This means that all characters preceding the “neo” are included in the ID. Therefore, an error message is displayed: “ID not defined” (never occurs). The pattern `\bREQ-\d+` is rejected when proposed. A pattern with a numbered backreference, or a pattern with a flag between patterns, is also rejected. The pattern `^\s+REQ-\d+` reports an error clearly, rather than being empty.
  - The file actually has a name in the format 8.3 (`data~1.csv`). This information cannot be disclosed in the contract.
  - The source lines that don’t contain `./`, `../` (but contain `README.md`) are identified by checking the edge of the page. If there isn’t such an edge, then `./README.md` is used to indicate that it’s a page edge. If a line doesn’t contain any links, but instead has a path specified in the first character of the line (e.g., `/` or a file extension), or if a word ends with `/`, or if a name ends with a file extension, then OneCrew is used to check that the path is correct. This applies even if other names are mentioned in the line. If no path is specified, then we try each word that starts with a period (`.env`, `.gitignore`). If none of them match, then the first one that doesn’t match is reported as not found.
- Images showing the scope of nodes for workers and the wiki reader (from `2.3.0.dev8`): Do not read files that have hard links, symlinks, or junction points. Only the names of files that are read through the correct handle are considered. The status of a file after reading does not affect its content.
- The package is still sealed with versions dev1–dev5. It’s a test version, not yet released. The requirement is to be able to read the content according to the title. If it cannot be read, then the request will be rejected. It’s also important to ensure that the right person is being served the package.

<a id="4-lệnh-cài-và-bài-thử-ngắn"></a>

## 4. Instructions for installation and a short test

It’s a command that performs all four tasks: checking the hash value, running the 16-step verification process, executing the first task, and running the alpha thread 5 times in the new directory, with a temporary log file being created during this process. It’s successful when `DAT:` is printed out, and 0 is returned.

```powershell
powershell -ExecutionPolicy Bypass -File "D:\OneCrewRuns\v23\pkg\onecrew-2.3.0.dev9-beta\verify\thu-goi.ps1"
```

Install it in the environment and create a copy of the project.

```powershell
$py = "C:\Users\NUC\AppData\Local\Programs\Python\Python313\python.exe"; $pkg = "D:\OneCrewRuns\v23\pkg\onecrew-2.3.0.dev9-beta"
$venv = "D:\OneCrewRuns\v23 thu beta\venv"; & $py -m venv $venv; & "$venv\Scripts\python.exe" -I -m pip install --no-index --no-build-isolation "$pkg\wheel\onecrew-2.3.0.dev9-py3-none-any.whl"
& "$venv\Scripts\onecrew.exe" --version
& "$venv\Scripts\onecrew.exe" init --project "<bản sao project>" --yes
& "$venv\Scripts\onecrew.exe" --project "<bản sao project>" wiki pages
```

Back to 2.2: `& "$venv\Scripts\python.exe" -I -m pip install --no-index --no-build-isolation --force-reinstall "$pkg\wheel\previous\onecrew-2.2.0.dev18-py3-none-any.whl"`. This wheel is similar to the bytes used in the beta version of the package. 2.2 can read the data stored in 2.3, within the range of step V7 that has been practiced. There is no commitment to return the data beyond that range.

<a id="5-beta-22-và-công-việc-đang-chạy"></a>

## 5. Beta 2.2 and the ongoing work

- Before performing (29/10 17:05): The package `D:\OneCrewRuns\wf-handover-34eb7c4-hs2` matches 687/687 in the line `SHA256SUMS`. `hook-projects.json` is indeed SHA256 `884335df…`. The checkout `wf-codex` is at `1753f77`, and it’s clean.

- After performing (19:48 30/10): the package `D:\OneCrewRuns\wf-handover-34eb7c4-hs2` 687/687 matches the line `SHA256SUMS`. The 0 files are corrected after 28/10 13:30. `hook-projects.json` is indeed SHA256 `884335df…`, just like at 17:05. The final correction is done with 30/10 02:35 (second rollback, below). The checkout is done at `wf-codex` in `1753f77`, just like at 17:05. The changes made here are from another session; I didn’t touch them.
- **Evidence from the owner of dev5:** The directory `D:\OneCrewRuns\v23 thu cua anh dev5 20261029-155825` contains no files that are listed after 16:02 and 29/10.
- **What’s happening now:** It doesn’t stop, nor does it change the process of the next iteration. There’s no reading/writing of any logs either. `state-v2-real`; unchanged PATHThe configuration of the provider being used.

- **There were two instances where errors were made in the registration of hooks. I’ve already corrected each of those errors, one byte at a time.**
  - 29/10 21:39: One iteration of running `tests.test_g2_install` + `tests.test_v2_trust_fixes`. `LOCALAPPDATA` is not set separately. `%LOCALAPPDATA%\OneCrew\hook-projects.json` contains a pointer to a temporary directory called `v23\dev7\tmp-wi`. Agent R15 detected this. 23:00 removed the correct item from that directory.
  - 29/10 23:25: A probe by the agent review WI also runs without `LOCALAPPDATA` itself. Additionally, an entry is added to `v23\review-dev7\tmp`. I noticed this at 30/10 02:35, when comparing SHA256. I corrected the incorrect entry immediately (error and report details: `D:\OneCrewRuns\v23\dev7\incidents`).
  - After each operation, the file size returns to exactly 636 bytes. SHA256 and `884335df…` are the same as they were at 17:05. Only the time taken to modify the file is changed. The two entries that point to the temporary directory have been deleted. This list is used only to hook into the state of the root node when the project is lost `config.json`. The actual entries of the project remain unchanged.
- Once, a call to Claude was actually unintended: 30/10 ~01:51. The agent modified the verifier to run a recursive process with `tests.test_v2_reviewer`. The test `RealCliTests` of that module called Claude CLI when the machine had `claude.exe`. Once, `claude-haiku-5-5` was called, and CLI reported the estimated cost of 0,066 and USD. This went against the requirement of “not calling the model”. The directory was empty, and the call that was made in `~/.claude/projects` was not valid. The gate did not run this module; subsequent recursive processes also removed it from the list.

<a id="6-quyết-định-vượt-quyền"></a>

## 6. A decision to override authority

- **It requires ownership by the owner (apart from the right to develop it).**
  - Exception U1 applies to tests 2.2 that are already locked. If modification is desired: `tests.test_v2_reviewer.RealCliTests` calls Claude when `claude.exe` is present (B5); `test_g2_install` and `test_v2_trust_fixes` record the actual hook state when running in an isolated environment (B4); `wfkit/gate.parse_unittest` counts the expected number of failures to be achieved (B3. Currently, no modules in the gate have any failures). This iteration does not trigger U1.
  - The Codex has been reviewed again for package `2.3.0.dev9`. It can be finalized if desired. I didn’t keep any notes regarding the finalization process this time.
  - Part B of the first task and the alpha flow with real Claude: plan approval step `onecrew owner approve` is an action by the owner in their own terminal (command in `README.md` of the package).
  - The stable solution `2.3.0` requires additional solutions, as well as complete pilots and providers. There are still 23 empty slots in 2.2.
- No further decisions need to be made regarding this beta version. The version, tags, and release date are in accordance with §1 and §10.5 of the contract. It’s similar to the alpha version `v2.3.0.dev8`.

<a id="7-truy-vết-yêu-cầu--code--test--bằng-chứng"></a>

## 7. Tracking of traces → Code → Testing → Evidence

| Requirement (contract §10) | Code | Test (test count) | Evidence from the package |
|---|---|---|---|
| KW-01…KW-12 (WI-01…03): Initializes or reuses the wiki. Disables security measures. The framework does not generate any items. | `onecrew/v2/install.py` (`wiki_plan`, `_path_problem`, `write_wiki`), `messages.py`, `wiki.py`, `cli.py` (`--version`) | `tests/test_v23_wiki_init.py` (18), `tests/test_v23_review_dev7.py` (34), `tests/test_v23_review_dev7_delta.py` (18) | V15 (New repository. Used again. Ran again. Rejected). The first task: steps `init`, `wiki-empty`. Then, the user-added items are processed. |
| KW-13, KW-14 (WI-05): rerun init on a 2.2 project. Installing the wheel alone leaves the project unchanged. | `install.py` (The init path is available.) | `tests/test_v23_wiki_init.py` | V15 (2.2 project), V16 (start a plan on 2.2, upgrade, continue on 2.3) |
| KW-15 (WI-04): root A writes the entry and a new root B reuses it | Existing ledger | KB-12 (`test_v23_a2_*`) | V8 |
| KN-1…KN-4: Knowledge through upgrades. Locked with `lesson-`, `wiki history`. Recover from outside the budget. | `onecrew/v2/knowledge.py`, `context.py` | `tests/test_v23_open_knowledge.py` (7), `tests/test_v23_review_dev7*.py` | Regression checks and V12–V14 (existing paths unchanged) |
| R15 B1, B2, B4, B6: hook, plan lint | `onecrew/v2/hook_cli.py`, `active_plan.py`, `lint.py`, `plan_cli.py` (each of these corresponds to a byte `e432be2`) | `tests/test_v23_r15_hooks.py` (14) | Regression analysis (this test does not belong to the gate: `wfkit` remains unchanged) |
| FX-1…FX-4: verifier | `onecrew/v2/verifiers/doc.py`, `port.py`, `data.py`, `ops.py`, `artifact.py`, `onecrew/snapshots.py` | `tests/test_v23_open_verifier.py` (65) | Regression checks, gate (2.2 verifier checks), and V14 |
| DX: a bare source reference retains its leading dot | `onecrew/v2/verifiers/doc.py` (`_entries`) | `tests/test_v23_doc_locators.py` (7) | Regression checks and gate (2.2 document-verifier checks) |
| Review verifier: FX-R01 hard link trong artifact Git, FX-R02 Check/Verify `ids` No ID was found. FX-R04 `(?i)`, FX-R05 The name isn’t in Unicode format. DX-R01 `./x`, DX-R02 Letters with a period at the end. Rechecking: D-R01 – status of the marker; D-R02 – review of the plan; D-R03 – junction point; D-R04 – actual index; D-R05 `.onecrew` And in the next identification steps, D-R06, D-R08, D-R09. In the next check step: E-R01 – the results of the checks are retained. E-R02 – only junctions are checked. E-R04 – names are long. E-R05 – the correct path is selected. F-R01 – if there’s a path, then that path is indeed checked. | `onecrew/v2/verifiers/command.py` (`hard_links`, `refuse_hard_links`, `verified_sha`, `_lstat`), `artifact.py` (`verified_identity`), `port.py`, `reviewer.py`, `doc.py` (`_bare_candidates`), `onecrew/v2/plan.py` (refresh the plan) | `tests/test_v23_review_fx.py` (37: 3 expected failure cho FX-R03, FX-R06, FX-R08) | Regression checks and gate |
| Race `.onecrew` when calculating artifacts (gate on the first snapshot `c6d8477`) | `onecrew/v2/verifiers/command.py` (`artifact_sha`, `tracked_tree`: `git rm --cached -f` on the index temporarily) | `tests/test_v23_review_fx.py` OnecrewRace; `tests/test_wf_t41_gaps.py` | gate (`R03/check.t41_gaps`) |
| AL-01: The image of the node’s range does not read a file with a different name on the disk. (Blocker alpha) | `onecrew/snapshots.py` (`_alone`) | `tests/test_v23_alpha_links.py` a01–a06; `tests/test_v23_review_fx.py` x04 (FX-R06 closed); `tests/test_v23_open_verifier.py` two controls according to the new decision. | S5 alpha workflow (failed on dev7, passed on this package) |
| AL-02: the wiki reader must not follow links, junctions or hard links (alpha blocker) | `onecrew/v2/wiki.py` (`_listing`, `_through`, `_is_link`, `pages`) | `tests/test_v23_alpha_links.py` w01–w05; `tests/test_v23_review_codex_r2.py` c1 | S5 alpha workflow |
| Alpha workflow in the trial script | `docs/v23/tools/alpha_flow.py`, `thu_goi.ps1` | `tests/test_v23_owner_wrapper.py` (Step 4, errors) | Script test `DAT`, Alpha stream 5/5 |
| B2: Identifying commands that do not read names, but instead use hard links or junctions. | `onecrew/v2/verifiers/command.py` (`artifact_sha`, `_add_without`) | `tests/test_v23_beta_identity.py` (13): b01–b03, b06 is red in `1c378e6`. b07–b13 is from the review (b12 is sparse in code alpha; b13 is cone-sparse, with final revisions in `d705001`). | Regression checks and gate (2.2 verifier, evidence and handoff checks) |
| A1, A2, B and PK from previous versions | As specified in contract §4 and §§7–9 | As specified in the contract | V1–V14 |

<a id="8-review-độc-lập-theo-rủi-ro"></a>

## 8. Independent review (based on risk factors)

| Part | Reviewed revision | Reviewer | Result | Edit |
|---|---|---|---|---|
| WI, KN, V15/V16 | `7633bb6` | Opus agent, read-only code review | 14 findings: 5 P2, 9 P3, no P1 | `1c0c0f4` |
| WI and KN (recheck) | `1c0c0f4` | Same agent | No P1 or P2 findings. Closed 13/14. R7-14 was partially closed. Six new P3 findings. | `89b01eb`. R7-17 and the junction-handling gap were recorded as limitations. |
| FX during implementation | Previous versions `04ae80b` | Separate read-only agent, three rounds | Round 1: nine findings. Round 2: three. Round 3: one wording issue. | trong `04ae80b` |
| FX after the merge, and DX | `4f6a707`, `1cc9419` | A different Opus agent | Not P1; 3 P2 (FX-R01 hard link in the Git artifact; FX-R02 checks `ids` results are empty; DX-R01 `./x` retrieves the file from the source). 7 P3 | `7a1ce5c`, FX-R03, FX-R06, FX-R07, FX-R08 constitute a boundary (§3.1). |
| Recheck | `7a1ce5c` | Same agent | No P1; 4 P2: In D-R01, if there is a hard link, the status of the artifact changes. In D-R02, when a hard link is present, the base of the reviewer is lost during the review process. In D-R03, files from outside the repo are added to the tree structure (starting from 2.2). In D-R09, one test case 2.3 is marked as red. 5 P3 | Edited three times (§7); D-R07 has been changed to a note of issuance. The “clean filter” has been replaced with a limit. |
| Recheck | `376654d` (Number of corrections made) | Same agent | Not P1; 1 P2: E-R01. When the subsequent identification attempts fail, the result is lost, and the checkpoint is retained. 4 P3 | I’ve made several corrections to `726aacf`. Now, E-R03 has been changed to “limit”. |
| Recheck | `726aacf` (Number of corrections made) | Same agent | Not P1; 1 P2: F-R01 – the previous description of the input stream still works, even though there’s a missing path. This is possible because there’s another file with the same name that can be used instead. E-R01, E-R02, E-R04 are closed. | `3f3edb7` |
| Check | `3f3edb7` | Same agent | F-R01 is closed; no P1/P2. In 2 P3: G-R01, characters with `/` (CI/CD, km/h) are considered as valid paths. G-R02 has `.env.example` missing, but it still works because there’s `.gitignore` present. | `0c6074f` |
| — | `0c6074f` (Fixing G-R01 and G-R02) | No further review (P3 only) | The probe check4 performed on the revised version works fine. The lines from G01 to G03 are correct. The other 18 lines also yield the correct results as shown in `3f3edb7`. | — |
| R15 | `f865ee2` | No separate review | 4 files are identical in every byte `e432be2` (already passed the gates 2.2 287/287 in beta dev19); 2.3 has not been modified in these 4 files. It’s verified by 14 tests in R15. | — |

| B2: identity for read-only commands | The changes haven’t been committed yet in `1c378e6`. | Separate Opus agent, read-only code review and probes in a temporary directory | Not P1; 1 P2: P2-1. The name with a hard link is located in an area that is ignored. This results in an error message being displayed. 6 P3 | `a0354ff`; P3-4, P3-6, P3-7 are within the limits. |
| B2 recheck and AL-01/AL-02 review | Revision round 1; `6d504c0` | Same agent | 4 old points closed; 1 new P1: When sparse checkout is enabled, the files after hard links are recompiled. AL: No P1/P2, 3 P3 | `a0354ff` (Sparse Checkout, Snapshot). The gap between the read-only state of the junction and the state where the Git directory doesn’t stop working when there are hard links is limited. |
| Recheck | `a0354ff` | Same agent | P1 and P3 snapshots are closed. There’s only one P2 snapshot left. In a true sparse checkout scenario, files that are outside the designated area are considered to have been deleted. | `d705001` |
| — | `d705001` | No further review: only one Git configuration setting changed | The probe15 of the reviewer is running again: 4/4 The configuration is not exposed, and the files outside of the protected area remain unchanged. | — |

Review reports: `D:\OneCrewRuns\v23\review-dev7\review-wi.md`, `review-fx.md`, `D:\OneCrewRuns\v23\beta\review-b2.md`. The probes are kept as tests. For any probe whose expectations are changed due to design decisions, the docstring explains the reasons for that change.

Table 92: The tasks for beta version (`wf-codex/docs/wf/audit/AUDIT-92.md`) remain unchanged. There is no new evidence for the task 2.2 this time. The feature 2.3 does not appear in this table. The checkout process for the beta version has not been changed either.
