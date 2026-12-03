<a id="onecrew-23--bản-thử-230dev7-hoàn-tất-phạm-vi-23-phát-hành-prerelease"></a>

# OneCrew 2.3.0.dev7 trial prerelease — completion of the 2.3 scope

> **No handover.** Replaced with alpha `2.3.0.dev8` ([ALPHA-2.3.0.dev8](ALPHA-2.3.0.dev8.en.md)). Instruction 30/10 ~11:30 shifted priority to alpha; two alpha blockers (AL-01, AL-02) changed code, so gate on `6cbcaa9` was stopped intentionally at 141/286 check (no corrupt check; `D:\OneCrewRuns\v23\gates-tmp\wf-snapshot-gate-20261030-6cbcaa9\CANCELLED.json`). Package `onecrew-2.3.0.dev7-final` (from `6cbcaa9`) reached all check steps from package but not released; no tag `v2.3.0.dev7`.

Writer: Claude (Opus) 5.5), Implementation Points 2.3, 30/10/2026According to the user’s instructions, it’s best to follow these guidelines. 29/10 “Continue with the current tasks, and complete the entire scope of work.” OneCrew 2.3 It has been finalized and released. 2.3 After self-verification is completed…). Scope: three common documents of the Codex. 29/10 17:31–17:36 (roadmap §0.2Design and deliver the wiki-init module. WI-01…05) and [Contract 2.3](HOP-DONG-2.3.en.md) §10. This is a **self-review by the author, along with an independent review by the agent**. It is not yet a Codex review or final approval process. Previous reports: [BAO-CAO-2.3-DEV6](BAO-CAO-2.3-DEV6-2026-10-29.en.md)The dev6 package wasn’t delivered at all. The dev7 package replaced it.

**Version:** The version in `docs/` of the package represents the version at the time of package creation. §1, §3 (results), §5 (the “after” section), and §6 are only available in the version in `D:\TamNT\Workspace\11.OneCrew\wf-v23\docs\v23\BAO-CAO-2.3-DEV7-2026-10-30.vi.md`, as recorded after verification. The package does not self-certify itself.

| | |
|---|---|
| Branch | `claude/onecrew-2.3`; push to `origin` along with the tag when it’s released (§1) |
| Version | `2.3.0.dev7`, prerelease by convention `2.3.0.devN` of contract §1 |
| Package | `D:\OneCrewRuns\v23\pkg\onecrew-2.3.0.dev7-final` (package of the first snapshot `c6d8477` not handed over, rename `…-c6d8477-superseded`: gate on it sees a race, §7) |
| Release target | tag `v2.3.0.dev7` and branch on `origin` (`git@github.com:tamnguyendev/one-crew.git`, private repo), like `v2.1.0` |

<a id="1-đã-phát-hành-loại-bản-nào-ở-đâu"></a>

## 1. Which version has been released, and where?

Not applicable: this version is not handed over (see the header).

<a id="2-người-dùng-dùng-được-gì"></a>

## 2. What can users use?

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

Not applicable: this version is not handed over (see the header).

<a id="31-giới-hạn-còn-lại-đã-ghi-không-tính-là-đã-khép"></a>

### 3.1 Remaining limits (recorded, not considered as completed)

- **Trial version:** Not yet reviewed or tested in a real environment. The Codex has not been reviewed yet. There are 23 empty fields that need to be filled before testing can begin. The pilot and provider of 2.2 will remain unchanged.
- **Fake Worker:** It’s used for training purposes using `claude` as a fake element. It’s used to demonstrate the path, labels, and receipts. It doesn’t actually help in understanding the real model. Part B (the real model) hasn’t been executed yet in this round of training.
- **Init and wiki:** There is still a very short time gap between the time when the path is evaluated and the time when the file is created. A junction point can be added at that time without any restrictions. The item 2.2 corresponds to the key `lesson-<mã>` of the lesson in another project. In that case, the ID of that lesson is used (the hash code must be known in advance). Details: `docs/HUONG-DAN-WIKI.vi.md` §7.
- **Verifier:**
  - The artifact “Git” has a name that refers to it being a hard link or a junction point. The request to check doc/data/ops/command was denied, along with the reason for the denial (reviewer: `inconclusive`). The link was also not displayed during the check process, as indicated by receipt `inconclusive`. Additionally, `plan approve` was also denied. Instead of simply indicating that the file hasn’t been checked yet and needs to be checked again, the request was completely denied. This applies even when the plan doesn’t have any nodes to be checked (only the owner-manual method is used). It also applies when the repository deliberately keeps two identical files using hard links. The solution is to replace the link with a copy of the file, or to remove the file from the working directory and then re-run the process.
  - state-view only commands (`plan show`, report) still hash the working tree like 2.2 to see if artifacts change: Git can write to object store an unreferenced blob of the file after hard link or junction; no adapter reads it, no tree pins it;
  - A clean filter in `.git/config` can introduce other contents into the tree (from 2.2). It’s necessary to modify the configuration of the repo, so that workers won’t be able to write anything there.
  - non-Git directory with a forbidden name (`.env`...): any hard link, including between two regular files, stops the identifier; hard link to a forbidden file outside the identifier directory, or below `.onecrew`, is identified as before; junction deep in a forbidden directory (after the first file) does not stop the identifier, but nothing is read through it;
  - The check `ids` on the document does not pass, as there is no ID associated with it. This applies even to plans that have been approved before this revision. The behavior has changed: `ids` is removed from the markers, or an ID is added instead. For `(?i)`, the ID is compared based on regular characters, just like how regex works. For `(?i:..)`, the ID is compared exactly as it is written.
  - The pattern `ids` has a “neo” that is part of the selection group (`(?:^|\W)REQ-\d+`). This means that all characters preceding the “neo” are included in the ID. Therefore, an error message is displayed: “ID not defined” (never occurs). The pattern `\bREQ-\d+` is rejected when proposed. A pattern with a numbered backreference, or a pattern with a flag between patterns, is also rejected. The pattern `^\s+REQ-\d+` reports an error clearly, rather than being empty.
  - The file actually has a name in the format 8.3 (`data~1.csv`). This information cannot be disclosed in the contract.
  - The source lines that don’t contain `./`, `../` (but contain `README.md`) are identified by checking the edge of the page. If there isn’t such an edge, then `./README.md` is used to indicate that it’s a page edge. If a line doesn’t contain any links, but instead has a path specified in the first character of the line (e.g., `/` or a file extension), or if a word ends with `/`, or if a name ends with a file extension, then OneCrew is used to check that the path is correct. This applies even if other names are mentioned in the line. If no path is specified, then we try each word that starts with a period (`.env`, `.gitignore`). If none of them match, then the first one that doesn’t match is reported as not found.
- **Photo of project tree for worker** (from 2.2, 2.3 unchanged): not consider hard link. Verifier of 2.3 refuses to read file with hard link.
- The package is still sealed with versions dev1–dev5. It’s a test version, not yet released. The requirement is to be able to read the content according to the title. If it cannot be read, then the request will be rejected. It’s also important to ensure that the right person is being served the package.

<a id="4-lệnh-cài-và-bài-thử-ngắn"></a>

## 4. Instructions for installation and a short test

A command does all three things: checks the hash, runs the 16-step checker, runs the first task on a new directory with a clipboard. Reaches print `DAT:` and exits 0:

```powershell
powershell -ExecutionPolicy Bypass -File "D:\OneCrewRuns\v23\pkg\onecrew-2.3.0.dev7-final\verify\thu-goi.ps1"
```

Install it in the environment and create a copy of the project.

```powershell
$py = "C:\Users\NUC\AppData\Local\Programs\Python\Python313\python.exe"; $pkg = "D:\OneCrewRuns\v23\pkg\onecrew-2.3.0.dev7-final"
$venv = "D:\OneCrewRuns\v23 thu final\venv"; & $py -m venv $venv; & "$venv\Scripts\python.exe" -I -m pip install --no-index --no-build-isolation "$pkg\wheel\onecrew-2.3.0.dev7-py3-none-any.whl"
& "$venv\Scripts\onecrew.exe" --version
& "$venv\Scripts\onecrew.exe" init --project "<bản sao project>" --yes
& "$venv\Scripts\onecrew.exe" --project "<bản sao project>" wiki pages
```

Back to 2.2: `& "$venv\Scripts\python.exe" -I -m pip install --no-index --no-build-isolation --force-reinstall "$pkg\wheel\previous\onecrew-2.2.0.dev18-py3-none-any.whl"`. This wheel is similar to the bytes used in the beta version of the package. 2.2 can read the data stored in 2.3, within the range of step V7 that has been practiced. There is no commitment to return the data beyond that range.

<a id="5-beta-22-và-công-việc-đang-chạy"></a>

## 5. Beta 2.2 and the ongoing work

- Before performing (29/10 17:05): The package `D:\OneCrewRuns\wf-handover-34eb7c4-hs2` matches 687/687 in the line `SHA256SUMS`. `hook-projects.json` is indeed SHA256 `884335df…`. The checkout `wf-codex` is at `1753f77`, and it’s clean.

Not applicable: this version is not handed over (see the header).

- **There were two instances where errors were made in the registration of hooks. I’ve already corrected each of those errors, one byte at a time.**
  - 29/10 21:39: One iteration of running `tests.test_g2_install` + `tests.test_v2_trust_fixes`. `LOCALAPPDATA` is not set separately. `%LOCALAPPDATA%\OneCrew\hook-projects.json` contains a pointer to a temporary directory called `v23\dev7\tmp-wi`. Agent R15 detected this. 23:00 removed the correct item from that directory.
  - 29/10 23:25: A probe by the agent review WI also runs without `LOCALAPPDATA` itself. Additionally, an entry is added to `v23\review-dev7\tmp`. I noticed this at 30/10 02:35, when comparing SHA256. I corrected the incorrect entry immediately (error and report details: `D:\OneCrewRuns\v23\dev7\incidents`).
  - After each operation, the file size returns to exactly 636 bytes. SHA256 and `884335df…` are the same as they were at 17:05. Only the time taken to modify the file is changed. The two entries that point to the temporary directory have been deleted. This list is used only to hook into the state of the root node when the project is lost `config.json`. The actual entries of the project remain unchanged.
- Once, a call to Claude was actually unintended: 30/10 ~01:51. The agent modified the verifier to run a recursive process with `tests.test_v2_reviewer`. The test `RealCliTests` of that module called Claude CLI when the machine had `claude.exe`. Once, `claude-haiku-5-5` was called, and CLI reported the estimated cost of 0,066 and USD. This went against the requirement of “not calling the model”. The directory was empty, and the call that was made in `~/.claude/projects` was not valid. The gate did not run this module; subsequent recursive processes also removed it from the list.

<a id="6-quyết-định-vượt-quyền"></a>

## 6. A decision to override authority

Not applicable: this version is not handed over (see the header).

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

Review report: `D:\OneCrewRuns\v23\review-dev7\review-wi.md`, `review-fx.md`. The reviewer's probe is kept as a test; any probe that changes expectations according to the design decision, docstring tells the reason.

Table 92: The tasks for beta version (`wf-codex/docs/wf/audit/AUDIT-92.md`) remain unchanged. There is no new evidence for the task 2.2 this time. The feature 2.3 does not appear in this table. The checkout process for the beta version has not been changed either.
