<a id="phát-hành-beta-ui-obs-2-250dev10--05112026-0250"></a>

# Beta release UI OBS-2 2.5.0.dev10 — 05/11/2026 ~ 02:50

It has been released in a pre-release phase on the project’s available channels: private repo `tamnguyendev/one-crew`. The privacy settings remain unchanged. This is the first time the project has used GitHub Release for its release process. Previous betas only had tags and branches. The rights to push, tag, and announce the beta version were granted on 05/11.

It’s not stable yet 2.5. It’s not even part of the entire path 2.5. It hasn’t been reviewed yet. Codex has reviewed dev10. There are no new blockers within the scope of this patch (`D:/OneCrewRuns/obs2-codex-review-dev10-20261105-021253`).

| Item | Value |
|---|---|
| Trang published | https://github.com/tamnguyendev/one-crew/releases/tag/v2.5.0.dev10 (Pre-release version; not a draft version, and not marked as the latest version.) |
| Tag | `v2.5.0.dev10` (annotated with `0f732cb`) → Product snapshot `c4951f6ee1bc8ab41d055e0091246d95233fae28`; Push without force |
| The branches from the origin point | `claude/obs2-dev8` (new branch). It was released at `5dbc229`. After that, this file was committed. |
| Old Tag | `v2.4.0.dev6`, `dev7`, `dev8`, `dev12` remain unchanged (ls-remote after pushing). |
| Package | `onecrew-2.5.0.dev10-obs2-c4951f6.zip`, SHA256, `d8fd97abbd01921c3aff9c5195507ac5a135ca7711b4577d4dd90a636c556818`: The directories containing the frozen packages. They remain intact, and the zip files are intact as well. |
| Wheel | `onecrew-2.5.0.dev10-py3-none-any.whl`, SHA256 `57445419e7c616f8e7c9f00039c7ac1b8ccc384c4cf464a27e3bc04b9d6879a1` |
| Instructions | `onecrew-2.5.0.dev10-su-dung-5dbc229.zip`, SHA256, `0e906a10e3b4c40d618ed63e5af2573c981b1dc33af330c25037fd5166e2cdb6`. In addition to these, the metadata for the document is also recorded in `5dbc229` (recorded in `NGUON.json`). |
| Checksum | `SHA256SUMS-release.txt`, SHA256 `fe2366e34d85b51044f8b8a9fca69ce8b62b3c6d020539c01b36808cd4e113d3` |
| Evidence | `D:/OneCrewRuns/obs2-release-dev10`: `release/` (receiving check/tag/push/verify, draft, publishing, reloading, quarantine). `assets-final/`, various training laboratories. `tools/` |

Two points for guidance:
- [Start using](user-guide/GETTING-STARTED.en.md), for a new repository.
- [Repo in use OneCrew](user-guide/EXISTING-ONECREW-REPOSITORIES.en.md) – to select only UI or [Increasing the runtime](user-guide/UPGRADING-THE-RUNTIME.en.md).

Release notes: [RELEASE-NOTES-2.5.0.dev10.en.md](user-guide/RELEASE-NOTES-2.5.0.dev10.en.md).

<a id="đã-kiểm-khi-phát-hành"></a>

## Checked upon release

- **Before pushing:**
  - It was possible to uncover secrets in each of the 46 commits that were published (from `ee801e4`, 6,246 lines of code): 0 secrets were discovered.
  - Delete the package, wheel, directions: There are no secrets, logs, or anything like that.
  - In the case of `README.vi.md` of that package, there are 14 examples of path sequences for the machine that constructs the package. Do not modify the package; note this clearly in the release notes.
- **Reload:**
  - The draft files are uploaded via API: 4/4 files are duplicates of SHA256. The package 18/18 files are compatible with each other; there are no strange files. Instructions for recording are provided in `5dbc229`.
  - The published version is in `gh release download` format. The results are the same. The tag on the origin point points to `c4951f6`.
- **Practice directions:** The path has white spaces. `LOCALAPPDATA`/`APPDATA`/`TEMP` points to the lab.
  - 42/42 is present in the build files before the release of the product.
  - 42/42 should be present in the files that are downloaded from the release page. This is done using the correct command `gh release download`, as indicated in the instructions.
  - The parts that have been practiced include: new repos; repos that run at runtime. 2.3.0.dev11 (shared wheel) SignSDK, venv lab) Only open UI, make sure to have a copy of the document, and use a marker outside of the document itself. Increase the runtime, and then return to the hook function in the repo lab.
  - Scripts and sample contracts in the guide package match the rehearsal version byte-for-byte.
  - The contract template needs to be revised in 5 areas according to `plan lint`. There are still some issues: `covers` is missing, `size` and `understanding` are in an old format, `preconditions` is also missing, and there’s no destination path specified. For example, `examples/v2-plan-l1.json` in the repo is outdated compared to the current schema, and it can’t be used as a template anymore.
- **Not rehearsed**, for real owner or model:
  - `owner approve`, `enforce`, `accept`: These are the items that indicate the reasons for rejection during the session AI.
  - AI is working, `verdict run`.
  - Claude Code loads hooks in new session;
  - The browser automatically opens the page.
  - The records from another version 2.3.0.dev11.
  - Returning to the data after the lifting is completed.
- **Isolation** (compared to the end of dev10, `release/baseline-after.json`):
  - The registry consists of `AACAD058…E01C`, SignSDK, `2.3.0.dev11`, and `state-23`. The test file is dev7. The value of `wf-obs2` in Codex remains unchanged.
  - dev6–dev10 package: each file matches, no unknown files;
  - The review catalog dev8/dev9/dev10 for Codex: No new files available.
  - There is no more progress in the process of issuing these items.
- **Don’t do:** Upgrading or changing the runtime, hooks, or databases of SignSDK or any other repository. Don’t modify old packages. Don’t change privacy settings. Don’t use force push or tag pushing. Don’t merge into protected branches. Don’t call paid providers. Don’t commit changes. Don’t publish to the stable version.

---

<a id="bàn-giao-obs-2-dev10--khép-p2-của-review-dev9-lần-sao-chép-cũ-trả-lỗi-muộn-không-còn-sao-chép-dự-phòng-05112026"></a>

# Submit OBS-2 dev10 – close P2 of review dev9. The old replication that causes delays in error reporting no longer exists; there is no longer any backup replication available. 05/11/2026

Ready for Codex to conduct independent testing. Not released yet, not reviewed yet. push/tagIt doesn’t actually improve the runtime performance at all. There are no reviews from Codex regarding this product on dev10.
- Created by: Claude (Opus 5.5).
- Source of the issue: Review of Codex on dev9, `D:/OneCrewRuns/obs2-codex-review-dev9-20261105-011254`. The results are as follows: `superseded_probe.py` 20/23 for each size; `late_reject_probe.py` 20/22 for each size. The backup copies of the commands are recorded as `owner answer`.

## Snapshot

| Item | Value |
|---|---|
| Branch | `claude/obs2-dev8` (continued), worktree `D:/TamNT/Workspace/11.OneCrew/wf-obs2-claude` |
| Product snapshot | `c4951f6ee1bc8ab41d055e0091246d95233fae28`, version `2.5.0.dev10`. One commit after `ba61298`: blocks stale copy actions, adds the `late` test case, package README, version. |
| Package | `D:/OneCrewRuns/obs2/pkg/onecrew-2.5.0.dev10-obs2-c4951f6`; SHA256SUMS; 18/18; 142/142 files in the wheel have the same commit number. The manifest matches the commit and version numbers. |
| Wheel SHA256 | `57445419e7c616f8e7c9f00039c7ac1b8ccc384c4cf464a27e3bc04b9d6879a1` (Duplicate of `direct_url.json` from the test version) |
| Trial build | `D:/OneCrewRuns/obs2/trial-c4951f6-1` |
| Evidence | `D:/OneCrewRuns/obs2-dev10` (`final/summary.txt`, `logs/`) |
| The old package | dev9`onecrew-2.5.0.dev9-obs2-cd567d3`, dev8, dev7, dev6 remain unchanged: Each file corresponds to SHA256SUMS of the package. There are no strange files (`logs/baseline-after.json`). |

<a id="mở-và-dừng-bản-thử"></a>

## Open and close the test version

```powershell
powershell -ExecutionPolicy Bypass -File "D:/OneCrewRuns/obs2/mo-obs2-dev10.ps1"
```

```powershell
powershell -ExecutionPolicy Bypass -File "D:/OneCrewRuns/obs2/dung-obs2-dev10.ps1"
```

The data is compiled and can only be read. Do not use the commands from the test version to perform actual operations. The lifecycle has executed exactly these two scripts: open → reopen with the same instance → stop at the correct time → stop again. The exit code is 2. The actual projects, tables, packages, and registry remain unchanged in terms of their byte values (`trial-c4951f6-1/lifecycle-report.json`).

<a id="kết-quả"></a>

## Result

| ID | Status | Location (snapshot `c4951f6`) | Cause | Edit |
|---|---|---|---|---|
| P2 – The old copies have delayed errors in their replication process. As a result, they are still being used as backups. | **Closed** | `onecrew/v2/tracking_web.py:1210-1213` (`copyText`, function `current`) | The error branch of `writeText` calls `fallback()` (`execCommand('copy')`). Then, `done()` checks the selected task. It only prevents the drawing process from continuing. It doesn’t check the number of copies, nor does it check the current command being executed. Therefore, the error from step A still causes command A to be executed after step B has already been completed. This happens when B is still waiting, after switching tasks, losing the binding, or having a new plan in place. This processing mechanism comes from OBS-1 dev12 (`770177e`, 03/11). It’s not a feedback mechanism from dev9. | Both branches of the result are called `current()` before any actions are taken. Conditions: The page must still maintain its state as in the previous case (`copied===c`). The task and data currently must still be present in the correct tags (`copiedStillValid`). If this condition is not met, then nothing should be done: no backup should be created, no notifications should be updated, and the focus or reading position should not be restored. The task should be reattached to its original state, or the binding should be reset. This won’t restore the previous state, as the page has lost its records when the task or data was changed. The current state should be maintained (successful if it works; if it fails, a backup should be created. If the backup fails, an error message should be displayed along with instructions for manual replication). The focus of dev9 should also be preserved. The clipboard actions that have been sent to the browser cannot be undone. |

<a id="đỏ-trên-dev9--xanh-trên-wheel-cuối-các-ca-đã-thực-sự-chạy"></a>

## Red on dev9 → Green on the last wheel (the cases that actually ran).

**Ca `late-desktop` / `late-mobile` is new in `verify/check_binding_live.py`.**
- Fixture: P3 has 2 question cards with 2 options each, along with a card for approval. The hook is already attached to the fixture.
- The fake clipboard is controllable: it determines whether the script will succeed or fail, and at what point it will stop. `execCommand` is replaced with a record of “backup copies” (the number of copies and their contents). The result is then sent by the chosen script.
- The conditions that must be met before evaluation are as follows: there must be enough cards and buttons available; the actual clicks must be directed to the clipboard with the correct commands. P2 must be displayed while A is still waiting. The binding must be recreated after the card is drawn. The revised version of the card must be displayed as the next revision.
- Cases:
  - V1–V3 (Control examples): Successful. Rejected, but a backup attempt was successful. Exactly 1 instance of recording, with content A. Both attempts failed; an error message was reported along with the command A. Focus on the correct button.
  - S1: The second attempt was more successful. Now, A has taken the blame for that failure.
  - S2: The order is reversed. Both options are successful. (B pays in advance, and A pays later.)
  - S3: The order is reversed. A compensates for B’s mistakes, while B succeeds.
  - T: Switch to P2. A makes a late apology. Go back to P3.
  - B: The binding is lost. A has delayed in returning the error message. Please reattach the binding again.
  - R: P3 is modified to the real new version (`plan.amend`, author `fixture`, not master's command) when the old approval command is waiting, then the error returns late. R2: copying the command of the new version still runs (1 redundant write, true new command).
  - `writeText` is called exactly once for each click.
- Table: Each case `late` has 1 event `plan.amended` related to the fixture. Apart from these corrections, the table remains unchanged (`events_outside_fixture_amendments` is empty, and the hash values before and after each correction are the same).

Results:
- **Wheel dev9** (venv `D:/OneCrewRuns/obs2-dev9/venv`, same code as `cd567d3`): **186/196**.
  - All the necessary conditions and proofs have been met.
  - Correctly red for 5 cases S1, S3, T, B, R on both sizes: `execCommand` receives old command (`owner answer …`, old revision approval command).
  - Log `D:/OneCrewRuns/obs2-dev10/red-dev9/run2/browser-binding-live.json`. The first run at `red-dev9/run` stopped at step R2 due to a problem with the checker. The button was redrawn when pressed. The checker has been fixed so that the button can be reclaimed just before pressing it. The log from the first run remains unchanged.
- **Last wheel** (venv `trial-c4951f6-1`): **196/196**, `late` 27/27 for each size.
  - In the previous version, there was no mention of any backups. The notification for the new version was also not updated. There was also no change in the focus or reading position.
  - Go back to the task, or reapply the binding settings so that it doesn’t fail again.
  - Log `D:/OneCrewRuns/obs2-dev10/final/binding-live/browser-binding-live.json`.

The original probe from Codex on dev9: no changes were made to the file. The probe that reads from the checker on dev9 has become frozen. Dev10 is running using the venv version from the dev10 build.
- `superseded_probe.py`: dev9 20/23 → **23/23**, in every size.
- `late_reject_probe.py`: dev9 20/22 → **22/22**, in every size.
- The three checks “independent: …” are present and have been passed (`D:/OneCrewRuns/obs2-dev10/final/codex-dev9-*`).

**Codex’s Probe Focus dev8**: The path is changed to “checker dev10”. The process stops if the replacement string does not match. The result is **16/16**. The focus remains on the correct button.

<a id="hồi-quy"></a>

## Regression tests

**Running on the last wheel by myself** (a trial version; not available outside of the checkout area):
- Verify the 9/9 package (whether it’s a real registry or not, before and after).
- Browser OBS-2 150/150 (75 + 75, no overflowing);
- Static binding 8 shifts 56/56;
- Binding changes between phases + focus + late 12 cases 196/196 (R7-1: 6 cases 90/90; slow reading time 12/12; focus dev9 40/40; late 54/54).
- Refusing to obey the commands of the master during session AI 2/2.
- lifecycle 4/4;
- R7-2 out of 5 records: Each line contains dev9 values. The only difference is the version number (`logs/r72-board-final.json`).

“Run it yourself before committing it.” This means that the checker is still active on the source worktree. 196/196 (`src-check/`); the flag `ok` is false by design, as no imports are made from the wheel.

Running the program from source `c4951f6` (version `git archive`, with a test version of the environment): Two scenarios OBS-1 have been copied, along with ux03 and stale_detail. Each scenario has been checked for consistency with dev9. No bad results were found.
- ux03: 6/10;
- stale_detail: 58/59 for each size.

The “red checks” represent outdated expectations that were categorized in dev9 (template `question answer`, preparation phase). The check “a failed copy is reported as a failure, with the text to be copied manually” still works. This check uses the clipboard of the headless browser itself, without any simulation (`logs/obs1-ux03-stale-compare.json`).

**Inherited, not rerun** (reason: dev10 changed only 2 lines in `copyText`; all JS segments cut by node test end before line 1140, and `tracking.py`, `tracking_work*.py` are byte-identical to dev9):
- 6 power modules 66/66 (dev9);
- 13 scenarios OBS-1 involve slow reading, task switching, timeouts, and connection loss 70/70 (dev9).
- The remaining scripts of the OBS-1 browser suite (dev9: 27/40);
- Group OBS-2 103/103, OBS-1 96/96, tool 2/2 (dev8).

**Not running:** probe `check_review_fixes.py` (the fixture is checked during the process, but it’s blocked during the session AI. The marker isn’t removed.) gate 2.2.

The number of certifications mentioned refers only to those cases that have been listed. It cannot be concluded that all products have been certified.

<a id="giới-hạn"></a>

## Limitations

- Clipboard: Only fake clipboard is used, and `execCommand` is replaced. The native clipboard of the browser has not been checked yet.
- The operation has been sent. The previous clipboard entries cannot be canceled. If the previous entry is still being processed by the browser, then the browser will decide the order in which the entries are written to the clipboard. This page ensures that no additional entries are written to the clipboard, no notifications are changed, and the focus is not changed either.
- **Observation: Not yet tested:** When reading the code, it seems that the current replication process is still in progress. If the page is redrawn due to changes in the data, then a message “Unable to replicate” will be displayed until the result is obtained. The reason for this is that `renderDetail` considers `ok:false` to be a bug. This issue has existed since dev10, and it’s not covered by P2. No tests have been conducted yet, so no corrections have been made yet.
- **Keyboard:** The keyboard is “headless” – it doesn’t simulate any keys that would trigger native actions.
- **Not checked yet:** The command to run the program from the terminal has been successful. All parameters are correct. The provider is valid. The pilot is SignSDK. The gate is 2.2. Everything is fine.

<a id="cách-ly"></a>

## Quarantine

Compared to the quarantine measures taken at the end of dev9: (`D:/OneCrewRuns/obs2-dev9/logs/baseline-after.json` → `D:/OneCrewRuns/obs2-dev10/logs/baseline-after.json`)
- The registry values remain unchanged: SHA256 `AACAD058F478898D41EB0294B619BE21191B83B488544961C080F4BFA0AEE01C`.
- SignSDK `venv-23` remain `2.3.0.dev11`. `state-23` remains unchanged.
- The test version of dev7 `trial-6cb2fa9-1` remains unchanged.
- The checkout `wf-obs2` of Codex (`codex/obs2`, HEAD, `bdb13bf`) is clean.
- Dev6, Dev7, Dev8, Dev9: Each of these files corresponds to SHA256SUMS of the package. There are no strange files among them.
- The review folder dev8/dev9 of Codex doesn’t contain any new files. The probe runs with `-B`, and the results are stored in a new folder named dev10.
- There is no more progress in the current iteration of the process. No viewer has been stopped, except for the dev10 version.

The fixture is only marked as `.claude/settings.local.json` in the temporary directory. The value `late` is used to modify the P3 of the fixture, with the author being `fixture`. No initialization is performed, no registration of the registry is done, no provider is called, and nothing else is done related to push/tag. There is also no recording of any results or evaluations.

---

<a id="bàn-giao-obs-2-dev9--khép-p3-focus-của-review-dev8-và-đính-chính-báo-cáo-dev8-05112026"></a>

# Submission of OBS-2 dev9 – closing the P3 focus of the review for dev8, and correcting the report for dev8. 05/11/2026

Ready for Codex to conduct independent testing. Not released yet, not reviewed yet. push/tagIt doesn’t actually improve the runtime performance at all. There are no reviews from Codex regarding this product on dev9.
- Created by: Claude (Opus 5.5).
- Source of the issue: Review of Codex on dev8, `D:/OneCrewRuns/obs2-codex-review-dev8-20261105-001551` (`focus_probe.py`: 15/16), with focus on SUMMARY.

## Snapshot

| Item | Value |
|---|---|
| Branch | `claude/obs2-dev8` (continued), worktree `D:/TamNT/Workspace/11.OneCrew/wf-obs2-claude` |
| Product snapshot | `cd567d3e99a5b895b12ae13a6d17cda96dd61a5c`, version `2.5.0.dev9`. One commit after `47ec37d`: fixes focus, case check, package README, version. |
| Package | `D:/OneCrewRuns/obs2/pkg/onecrew-2.5.0.dev9-obs2-cd567d3`; SHA256SUMS 18/18; 142 files in the wheel have the same commit. The manifest is correct commit/version. |
| Wheel SHA256 | `dd1fdce4dd8c1c23f29256e2584049ae36c7ed7828c2da084a3640d0889081df` |
| Trial build | `D:/OneCrewRuns/obs2/trial-cd567d3-1` |
| Evidence | `D:/OneCrewRuns/obs2-dev9` |
| dev8 package | keep `D:/OneCrewRuns/obs2/pkg/onecrew-2.5.0.dev8-obs2-1380006` |

<a id="mở-và-dừng-bản-thử-1"></a>

## Open and close the test version

```powershell
powershell -ExecutionPolicy Bypass -File "D:/OneCrewRuns/obs2/mo-obs2-dev9.ps1"
```

```powershell
powershell -ExecutionPolicy Bypass -File "D:/OneCrewRuns/obs2/dung-obs2-dev9.ps1"
```

The data is compiled and can only be read. Do not use the commands from the test version to perform actual operations. The lifecycle has executed exactly these two scripts: open → reopen with the same instance → stop at the correct time → stop again. The exit code is 2. The actual projects, tables, packages, and registry remain unchanged in terms of their byte values (`trial-cd567d3-1/lifecycle-report.json`).

<a id="kết-quả-1"></a>

## Result

| ID | Status | Location (snapshot `cd567d3`) | Cause | Edit |
|---|---|---|---|---|
| P3 — focus lost after copying | **Closed** | `onecrew/v2/tracking_web.py:1141` (`snapshot`), `:1146-1153` (`restore`), `:1210-1211` (`copyText`) | Three behaviors caused the bug. First, `restore` prioritized the parent `<details>` element, moving focus to SUMMARY instead of the copy button. Second, the copy-button branch selected the first button in the card instead of the one clicked. Third, when a copy completed late, `copyText` restored the focus and reading position captured at click time. **The product defect predated dev8.** | `restore` now prioritizes the element the user was on. It matches a button by the **same command**, including the evidence button, Retry button or link as applicable. If it cannot find the element, it uses the card heading, or the task heading if the card is gone. `copyText` captures the position when the result arrives. The same precedence fixes evidence buttons inside `<details>`. |
| Correction from dev8: | **Done** | The Dev8 section below shows the information related to the browser-based applications OBS-1. It also includes details regarding the time limits for updates. | Dev8 has submitted all 13 scripts. OBS-1 It’s a mistake to expect a certain pattern or arrangement just because both dev7 and dev8 are also red. It’s also promised that “at most one poll cycle” will be used. | Reclassify according to the evidence (see section below). Remove any time-related commitments. Keep the history intact, and mark it as “Corrected 05/11”. |

<a id="đỏ-trên-dev8--xanh-trên-wheel-cuối-các-ca-đã-thực-sự-chạy"></a>

## Red on dev8 → Green on the last wheel (the episodes that have actually been run).

**Ca `focus-desktop` / `focus-mobile` is new in `verify/check_binding_live.py`.**
- In the fixture, task P3 has 2 question cards. Each card contains 2 options, and each option has a “hook” attached to it.
- The fake clipboard is controllable: `writeText` returns a Promise as determined by the script; failure results in `execCommand` returning false.
- The conditions that must be met before evaluation are: sufficient cards and commands. The page is actually using a fake clipboard, and the user is actually scrolling.
- Cases:
  - A: Card 2, selection 2. The copy was successful.
  - B: Card 1, selection 1, failed copy.
  - C: The results are delayed, while the user has already moved the focus to the “Change” tab and scrolled through it.
  - D: The results are delayed after the conversion to P2 has been completed.
  - E: The results are delayed after the binding process is completed. Then, it’s reattached again.

Results:
- **Wheel dev8** (venv `trial-1380006-1`): **134/142**.
  - All preconditions met; 8 R7-1 cases still pass.
  - Red indicates that the focus is at points A and B (SUMMARY). At point C, the focus is shifted towards the tag. The reading position is shifted from 2179 to 176 on the desktop, and from 3594 to 476 on the mobile device.
  - Log `D:/OneCrewRuns/obs2-dev9/red-dev8/run/browser-binding-live.json`.
- **Last wheel** (venv `trial-cd567d3-1`): **142/142**, focus 20/20 for each size.
  - Focus on staying within the correct options for the correct card. The notifications for copying should only be displayed on that specific card.
  - The results show that there is no focus or position of reading at a later stage.
  - D: Do not mix the content of P3 with P2. If we go back to P3, there will be no longer any old notifications.
  - E: No resurrection of commands or notifications. Focus on the heading of the cell.
  - Log `D:/OneCrewRuns/obs2-dev9/final/binding-live/browser-binding-live.json`.

The original probe of Codex `focus_probe.py` (only the path to the checker is changed): dev8 15/16 (Codex) → the last wheel 16/16. The focus is on BUTTON, with the correct command (`D:/OneCrewRuns/obs2-dev9/final/codex-focus-probe/`).

The OBS-1 browser suite has a binding mechanism. (Source: same environment as dev8 392/435 → dev9 403/435).
- 11 green checkmarks: ux03 “focus on the copy button”. stale_detail desktop/mobile (Maintains the open state, focus, and reading position through the 3 previous polls. HTTP 503, and during recovery phase).
- No test worsened (`D:/OneCrewRuns/obs2-dev9/obs1-browser-dev9-bound/`).

<a id="phân-loại-các-kịch-bản-obs-1-còn-đỏ-thay-cho-kết-luận-dev8"></a>

## Classifying the remaining OBS-1 red scenarios (as an alternative to the conclusions drawn in dev8)

The fact that both lines are red on dev7 and dev8 only proves that it isn’t a regression test. It doesn’t prove that the test is outdated. We need to classify each test case separately and compare the assertions in `tests/obs1_ux_harness.py`. No assertions were missed or omitted.

**Product errors have been confirmed** (already reported in dev9). The issue occurs after copying or redrawing the focus, in ux03 and stale_detail×2. These issues have now been resolved.

**Testing outdated errors with evidence**: The expectation is that the behavior described by OBS-1 has been deliberately changed by OBS-2.
- ux03 (4 checks), stale_detail (preparation steps):
  - Please check the sample `question answer REQ-…`. The label should include “(id)”. The text should read “You can fill in it yourself” or “You need your own input”.
  - OBS-2 (`025c8ca`) sends the command `owner answer '…' --human` to each individual selection. Meanwhile, `<mark class="ph">` remains unchanged.
- slow_detail (Preparation steps): Check whether P6 needs to have no command templates. From dev6 (P2-2), P6 no longer has any tasks to perform when there isn’t enough evidence.
- ux05 (3 characters):
  - The status of “Badge P6: Checked, awaiting approval” has now changed to “Waiting for the next step” according to dev6.
  - The words “has been completed”/“has been handed over” have been changed to `workStatus`.
- ux03b (3 characters): “Need you (N)”, the current step in the summary (OBS-2 is in the tag state), “Because:” (OBS-2 is written as “Because:”).
- ux07 (1 check): “N task”, “You are needed (N)” has become “N tasks”, “You need to make a decision (N)”.

**Not classified yet**: There isn’t enough evidence to consider this as a bug or a product flaw. It requires separate testing.
- ux05: The “closed” and “accepted” tags are of the same color. The badge has no symbols on it. This is a requirement of UX-05 for OBS-1. It’s necessary to decide on the design of this feature.
- ux03b: The question mark is placed one line above the text. The summary and timeline are located below the first line of text.
- ux07: The path and ID display in a subtitle format.
- ux08mobile/split: starts at 354/276 px on the narrow screen. OBS-1 requires to be located in the upper part.
- ux01×2: The preparatory steps (focusing on summarizing the evidence) cannot be carried out on the layout OBS-2.
- Problem: The script fails to select the desired bar after the timeline is changed. The source data has not been verified using this script yet.

<a id="hồi-quy-1"></a>

## Regression tests

**Running on the last wheel by oneself** (either the test version or the standalone version, outside of the checkout process):
- Verify the 9/9 package (whether it’s a real registry or not, before and after).
- Browser OBS-2 150/150 (75 + 75, no overflowing);
- Static binding 8 shifts 56/56;
- binding changes between sessions + focus 10 cases 142/142;
- Refusing to obey the commands of the master during session AI 2/2.
- lifecycle 4/4;
- R7-2 out of 5 logs: The results are similar to those of dev8. The only failure point is when the system says “Processing”, but there is no verdict yet. The feedback provided remains unchanged.
- 13 scenarios OBS-1 (slow, task switching, timeout, connection loss, slow overview, real-time): 13/13, 70/70. This includes `rt_slow` real-time scenarios (`D:/OneCrewRuns/obs2-dev9/harness-dev13-on-dev9/summary.json`).

**Running on source dev9 by myself:**
- 6 module 66/66: `test_obs2_review_dev7`, `test_obs2_review_dev6`, `test_obs2_cards`, `test_obs2_web`, `test_obs2_timeline`, `test_obs1_web`.
- The browser settings OBS-1: 27/40 script (403/435).

**Inherited from dev8, not rerun:** OBS-2 group 103/103 and OBS-1 group 96/96 on `1380006`. Reason: dev9 changed only JS `snapshot/restore/copyText` in `tracking_web.py` (same checker, README, version); `tracking.py`, `tracking_work.py`, `tracking_work_web.py` unchanged from dev8.

**Not running:** probe `check_review_fixes.py` (the fixture is checked during the process, but it’s blocked during the session AI. The marker isn’t removed.) gate 2.2.

The number of certifications mentioned refers only to those cases that have been listed. It cannot be concluded that all products have been certified.

<a id="giới-hạn-1"></a>

## Limitations

- **Clipboard:** It doesn’t actually provide a clipboard at all. Whether it’s successful or not depends on the use of a fake clipboard that is under control. Therefore, it’s not possible to prove the actual behavior of the browser’s clipboard.
- **Keyboard:** The keyboard is “headless” and cannot simulate the actions of native keys. The focus confirmation is performed on the correct button, so that users can continue using the keyboard by pressing Tab/Enter. However, actual key input isn’t detected.
- **Update time:** No specific time commitment is made. The page is updated after receiving and processing the new data. Feedback may be delayed, and connection issues or retry mechanisms (such as waiting time, number of attempts, waiting for a “Try Again” button) can prolong this process. In the meantime, the page still displays the data that was received last.
- **Not checked yet:** The command has been successfully executed from your terminal. The log is complete. The provider is genuine. The pilot is SignSDK. The mutation test is complete. The gate is 2.2.

<a id="cách-ly-1"></a>

## Quarantine

Compared to the isolated check at the end of dev8 (`D:/OneCrewRuns/obs2-dev8/logs/baseline-after.json` → `D:/OneCrewRuns/obs2-dev9/logs/baseline-after.json`): the real registry SHA256 `AACAD058F478898D41EB0294B619BE21191B83B488544961C080F4BFA0AEE01C` is unchanged; SignSDK `venv-23` remains `2.3.0.dev11`, `state-23` unchanged; trial dev7 `trial-6cb2fa9-1` unchanged; checkout `wf-obs2` of Codex (`codex/obs2`, HEAD `bdb13bf`) is clean; SHA256SUMS for dev6, dev7 packages unchanged, dev8 package still 18/18; no lingering task process. Fixture binding only writes `.claude/settings.local.json` in the temp project; no init run, no registry registration. No provider call, no push/tag, no approval or acceptance recording.

---

<a id="bàn-giao-obs-2-dev8--khép-r7-1r7-2-của-review-dev7-04112026"></a>

# Submission of OBS-2 dev8 – closure of R7-1/R7-2 from review dev7, 04/11/2026

Ready for Codex to conduct independent testing. Not released yet, not reviewed yet, push/tag. Not actually optimized for runtime.
- The person who did this work is Claude (Opus 5.5). He took over the task according to the instructions given on day 04/11. He reviewed the work himself, made necessary corrections, and checked it himself.
- Source of the issue: review dev7 (`../../../outputs/onecrew-as-qc/REVIEW-OBS2-DEV7-20261104.vi.md`, historical reference). The Codex has been recreated in `D:/OneCrewRuns/obs2-codex-review-dev7` (`4435ec71/unbind`, `milestone`).
- **Edit:** Dev7 has been submitted with the note F1/F2 “Complete”. The review of Dev7 indicates that both of these tasks have been completed partially (R7-1, R7-2). Dev8 has completed both of those tasks.

## Snapshot

| Item | Value |
|---|---|
| Branch | `claude/obs2-dev8`, worktree `D:/TamNT/Workspace/11.OneCrew/wf-obs2-claude`, extract from `bdb13bf` of `codex/obs2`. The checkout of `wf-obs2` from Codex is not affected. |
| Product snapshot | `138000603828e919cd3472cb6fc4556ee0342146`, version `2.5.0.dev8` |
| Commits after `bdb13bf` | `672cf91` code, tests, and checkers. `9914711` package README. `1380006` fixture binding for two OBS-1 tests. |
| Code `onecrew/` | `1380006` duplicate bytes `672cf91` (`git diff 672cf91 1380006 -- onecrew/` empty) |
| Package | `D:/OneCrewRuns/obs2/pkg/onecrew-2.5.0.dev8-obs2-1380006`, SHA256SUMS 18/18 |
| Wheel SHA256 | `d5917af6678c260bbd414abf5e9af8a591d941137f7e8a3c162089b6da478fa2` |
| Trial build | `D:/OneCrewRuns/obs2/trial-1380006-1` |
| Evidence for this round | `D:/OneCrewRuns/obs2-dev8` |

<a id="mở-và-dừng-bản-thử-2"></a>

## Open and close the test version

```powershell
powershell -ExecutionPolicy Bypass -File "D:/OneCrewRuns/obs2/mo-obs2-dev8.ps1"
```

```powershell
powershell -ExecutionPolicy Bypass -File "D:/OneCrewRuns/obs2/dung-obs2-dev8.ps1"
```

The aggregated data CODE/DOC is for reading purposes only. Do not use the commands from the test version to perform actual operations. The lifecycle goes through these two scripts: open → reopen with the same instance (flag `reused` changes from false to true) → stop at the end of the session → stop again. Exit code: 2. The actual projects, databases, packages, and registry remain unchanged in terms of byte values (`trial-1380006-1/lifecycle-report.json`). This is consistent with dev7.

<a id="kết-quả-2"></a>

## Result

| ID | Status | Location (snapshot `1380006`) | Cause | Edit |
|---|---|---|---|---|
| R7-1 (P2) | **Closed** | `onecrew/v2/tracking_web.py:1182`, `:1054-1056`, `:1002`, `:1219-1221` | Page redraws details only when ledger `last_seq` changes. Binding hook lies outside ledger, so when removed or changed, old write command and copy notification persist until task reselected. | Beyond `last_seq`, also compare "copy surface" of need (`needsSig`: command, view command, binding, reason); if different, redraw via `paint` (keep task, tab, open item, read position). Copy notification remains only if latest data still provides that command (`copiedStillValid`), so removing binding hides it, reattaching does not show again. Copying on card before data change does not copy but redraws. |
| R7-2 (P3) | **Closed** | `onecrew/v2/tracking.py:955`, `:976`, `:496-503`; `tracking_work_web.py:55`, `:65` | Milestone-type roots never record `node.started`. The dev7 build relies on `m.last_verdict`, but the API does not return this field, so milestones with only a failed verdict are still labeled "Not Started". | `has_started` additionally counts attempts, recorded verdicts (all revisions), and inspection runs. `workStage` uses the milestone status directly from the API. The tag on milestone-type roots correctly indicates its step; the reason for separating the status "Milestone X inspection failed, awaiting fix and re-inspection" from "awaiting verdict of Milestone Y" is that acceptance criteria remain unchanged. |
| Related to A | **Closed** | `tests/test_obs1_web.py:189-204` | The page of OBS-1 has turned red from OBS-2A (`025c8ca`). It still displays messages like “Waiting for your response”, “Need your help”, “Copy the command template”, and the command `question answer`. There is no binding mechanism involved. The same situation occurs on `6cb2fa9` as well, in the same environment. | It’s necessary to apply binding to the temporary project (`tests/obs2_binding_fixture.py`). The expected value should be replaced with the tag OBS-2 (“Waiting for your response”, “1 decision requires your input”). The command `owner answer` should be used for each option with `--reference`. It’s important to maintain all necessary checks: tasks, states, connections, and no secrets should be exposed. |
| Related B | **Partial**, owing existing tests, out of scope R7 | `tests/test_obs1_browser.py:43-47` | The set of 40 OBS-1 browser scenarios has not been updated since OBS-2 changed the interface; the fixture lacks binding, so sample cases stop at the preparation step. | Binding granted for ux03, stale_detail, slow_detail, p2a to pass the preparation step (p2a now passes). 13 scenarios remain red, **identically red on dev7** (see Regression). **Correction 05/11:** being red only proves it is not a regression; among these are pre-existing product focus errors (closed at dev9) and cases not sufficiently classified, see classification at dev9 handover. Do not relax expectations; propose a separate task to migrate this set to OBS-2. |

<a id="đỏ-trên-dev7--xanh-trên-wheel-cuối"></a>

## Red on dev7 → Green on the last wheel

Each case self-asserts pre-money; any case with broken pre-money counts as red.

- **R7-1, browser** (`verify/check_binding_live.py`, new window only propose, 2 tasks, real write/remove hooks). 6 shifts binding between sessions (missing hook / other runtime / other window × desktop 1280 / mobile 390) and 2 real-time shifts (read more P1 slow 2,5 s, remove hook, change P1→P2→P1, remount).
  - Wheel dev7: **76/102**, all pre-conditions met (hook mounted, command, copy message; 3 times poll does not change, do not redraw). Red is correct: command writes still after losing binding, old copy message is still, do not see the reason for binding, remount, the old message returns; slow shift: remount without the command itself. Log `D:/OneCrewRuns/obs2-dev8/red-dev7/run/browser-binding-live.json`.
  - The last wheel (the result of the test): **102/102**. `last_seq` remains unchanged in all cases. API indicates “no command, not confirmed” before changing to “command given, confirmed”. The page remains the same in the next poll, without the need to re-select the task. There are no longer any old notifications. The task is still correct. The “Change” tab and the currently open item remain unchanged. The question related to this task never appears under the name of another task. The list and registry remain unchanged. Log `D:/OneCrewRuns/obs2-dev8/final/binding-live/browser-binding-live.json`, image `live-other-state-*-lost.png`.
- R7-1, R7-2, unit (`tests/test_obs2_review_dev7.py`, actual records in the fixture repo): on export `6cb2fa9` Red 3/7(2 helpers are still needed.) `has_started=False` When the milestone only results in a “failure verdict”); on the final green snapshot 7/7.
- R7-2 qua API of the wheel above, with 5 cards (`D:/OneCrewRuns/obs2-dev8/ledgers`, `wheel_board.py`). Read `/api/overview` + `/api/task` from the server’s wheel. Then, execute the actual `workStage/workStatus` of that wheel.
  - No verdict yet → “No proceedings have been initiated” in both versions.
  - Only M1 has failed: dev7 is in the “Not Running” state. dev8 is currently processing. The reason for this is that the M1 milestone has not been successfully verified yet (the latest verdict is “Not Passed”). We are waiting for corrections and re-verification before proceeding to the M2 milestone.
  - M1 has reached a certain level → “Waiting for the verdict regarding the milestone M2.” The milestones that have been reached vary for different artifacts → “Waiting for the enforcement team to inspect these milestones on the same document. The acceptance command is rejected.” Conditions are met → “Waiting for acceptance. Acceptance has been granted.”
  - Overview of duplicate details; records are not interchangeable. Logs: `logs/r72-board-dev7.json`, `logs/r72-board-final.json`.

<a id="hồi-quy-2"></a>

## Regression tests

- **The wheel is finally installed. It’s now ready for use after checking out.**
  - Verify the 9/9 package (whether it’s a real registry or not, before and after).
  - Browser OBS-2 150/150 (75 desktops + 75 mobile devices; no horizontal scrolling allowed)
  - Static binding 8 shifts 56/56;
  - Refusing to obey the commands of the master during session AI 2/2.
  - lifecycle 4/4;
  - 13 scenarios OBS-1 (slow/switch/timeout/disconnection/slow overview/time-of-real-time) 13/13, 70/70.
  - Results in `D:/OneCrewRuns/obs2-dev8/final/` and `harness-dev13-on-dev8/summary.json`.
- Source: Export snapshot at the end of `1380006`. Python versions with wheels in the venv: OBS-2 103/103 (`test_obs2_review_dev7`, `_dev6`, `_dev5`, `test_obs2_cards`, `_web`, `_work`, `_owner_human`, `_timeline`, `test_wf_observed_handoff`); OBS-1 96/96 (`test_obs1_ux`, `test_obs1_tracking`, `test_obs1_p2`, `test_obs1_r23_scope_secrets`, `test_obs1_web`, `test_obs1_r1_provenance`); Test of the packaging tool: 2/2. 0 skips (`logs/final-reg-{obs2,obs1,tools}.log`). Previously, on candidate `672cf91` (same code): OBS-2 103/103, OBS-1 84/85. There was 1 red test available (Related to A; modified in `1380006`).
- OBS-1`test_obs1_browser` Browser Configuration (40 scenarios; both versions run in the same environment):
  - Binding not attached: dev7 26/40 = dev8 26/40 (340/370).
  - Binding attached: dev7 27/40 = dev8 27/40 (392/435).
  - There is no difference in the scripts between dev7 and dev8. Therefore, the changes made do not cause any feedback effects. There are 13 red scripts available from before: ux01, ux03, ux03b×2, ux05, ux07, ux08×2, stale_detail×2, slow_detail, prov. Edit 05/11: The old wording referring to all of these scripts as “expectations regarding the text/structure/formulation of OBS-1” is incorrect. The checks related to “keeping the focus on the copy button after redrawing” (ux03), as well as those related to maintaining the open/focused state and reading position of stale_detail, are product defects from before (ended in dev9). The rest of the issues have been separated into tests with evidence, while those that have not been classified yet are still being processed. See dev9 for more details. Log `D:/OneCrewRuns/obs2-dev8/obs1-browser-dev{7,8}{,-bound}/`.

<a id="giới-hạn-và-chưa-kiểm"></a>

## The limits are not yet determined.

- `verify/check_review_fixes.py` (probe 24 ca) cannot be executed during the AI phase. Its fixture calls `plan.approve` right during the process. I haven’t removed the marker AI. The F1–F5 stations have been covered with a layer of material on the wheel (browser 150, binding at 56, R7-2 through API). The source code can be used to execute the probe again in the Codex environment.
- **Edit 05/11:** The commitment of “maximum one polling cycle” should be removed. The page only updates after receiving and processing the detailed data. Feedback may be delayed, or there may be connection issues or retry mechanisms that can prolong this process. During this time, the page still displays the data that was last received. From the next reading onwards, the tags and buttons will be updated according to the new data.
- Not checked yet: The clipboard is real. The “headless” mode rejects the clipboard. The “already copied” section only displays the code. The main command is executed successfully from your terminal. The log is large. The provider is real. The pilot SignSDK is working. The mutation test is complete. The gate 2.2 is fully operational. It doesn’t run according to the instructions.

<a id="cách-ly-2"></a>

## Quarantine

Before and after the run, compare `D:/OneCrewRuns/obs2-dev8/logs/baseline-{before,after}.json`: the real registry SHA256 `AACAD058F478898D41EB0294B619BE21191B83B488544961C080F4BFA0AEE01C` is unchanged; SignSDK `venv-23` remains `2.3.0.dev11`, and `state-23` is unchanged (mtime 03/11 13:45); the dev7 trial ledger `trial-6cb2fa9-1` has 109 events with an unchanged hash; checkout `wf-obs2` (`codex/obs2`, HEAD `bdb13bf`) is clean; SHA256SUMS for dev6 and dev7 packages are unchanged. The only change is in the shared repo: a new branch `claude/obs2-dev8` and worktree `wf-obs2-claude`.

In the temporary project, the fixture binding is only marked as `.claude/settings.local.json`. It doesn’t run the init process, nor is it registered in the registry. No provider is called, and there is no mention of push/tag. There is also no mention of any validation or verification processes.

---

<a id="bàn-giao-obs-2-dev7--khép-review-dev6-04112026"></a>

# Submit OBS-2 dev7 – close review of dev6. 04/11/2026

Trial **2.5.0.dev7**, product `6cb2fa9e7eea2f5f88a394be5cc5c291f7031d98`. Correct range 2 P2 + 3 P3 from dev6 review; no added feature roadmap. Old handovers below are historical, especially claim dev6 closed 7 findings that were corrected by independent review.

<a id="mở-bản-thử"></a>

## Open the trial version.

The test results are as follows: http://127.0.0.1:53495/ — dev7, read_only, pid10936, instance `336853f849a24542`. If the process exits after 30 minutes without making any requests, use the command below to re-launch it.

```powershell
powershell -ExecutionPolicy Bypass -File "D:/OneCrewRuns/obs2/mo-obs2-dev7.ps1"
```

Please stop trying to deceive the viewers.

```powershell
powershell -ExecutionPolicy Bypass -File "D:/OneCrewRuns/obs2/dung-obs2-dev7.ps1"
```

Aggregated CODE/DOC data, separate project/ledger/venv. No approval needed to view; UI remains read-only. Do not use trial commands to approve real work.

<a id="các-finding"></a>

## The findings

| Finding | Results and methods of evaluation |
|---|---|
| F1 P2 – a blank copy when the hook is missing or misplaced. | The options can still be read. No need to create copies or sets of buttons. The instructions for running or giving feedback to old copies are not required if there’s no command given. With binding enabled, it’s still possible to execute commands. Check the 4 modes missing/other-runtime/other-state/bound. Each mode has its own desktop/mobile settings. |
| F2 P3 – A plan in its initial stage, not yet implemented. | If a verdict or deadline has been set, then the work has already begun. The process of waiting for approval/verification is carried out under actual conditions. The two milestones mentioned above are tested on two different artifacts. Currently, there is no approval or verification process yet. It’s a situation where everything remains untouched and eligible for further processing. |
| F3 P3 — finding long JSON raw | The preview of object/list shows that the criteria are not met. Keep head/blob/source as it will be tested later. The control group still displays text. |
| F4 P3 – Initial adjustment. Also known as “adjustment”. | The content of the plan, the initial content, and the basis for individual rights are all important factors. No pairs are created between the initial version and the subsequent changes. The changes that occur later still have their own reasons and significance. |
| F5 P2 – 5 old tests have broken. | Three fixtures are used to set the binding settings in the temporary project. They only simulate the position of the executable fixture (no actual execution of the file is performed). Still, keep an eye on check_hooks. Also, ensure that PowerShell indicates whether it’s a special character, no response, or no masking. The two previous acceptance criteria have been changed to waiting for root proof. Keep an eye on the status and history of the wait process. |

No changes are made to the engine, rights, hooks, schemas, or ledgers. The renderer is reused. milestone/verdict is used to find the preview, and check_hooks is used for that purpose as well. The fixture does not perform any initialization or registration operations in the registry. When testing CLI, the executable fixture is replaced with a Python console, along with the same arguments as in the original test.

<a id="bằng-chứng-snapshot"></a>

## Evidence Snapshot

- Package `D:/OneCrewRuns/obs2/pkg/onecrew-2.5.0.dev7-obs2-6cb2fa9`.
- Wheel SHA256 `af63b151eed65c874865d0d40adc34cb577717d41809ea94d691725eb89282ba`.
- Trial `D:/OneCrewRuns/obs2/trial-6cb2fa9-1`: Verified **9/9**, browser **150/150** (75 for each size). Identity verification was successful. The images of the results and the mobile hook have been reviewed.
- In trial `lifecycle-report.json`, 4/4 is opened/used/stopped again. The identity is stable, and the flag for reused is false → true. state/project/package/registry remains unchanged. The package 17/17 checksum matches.
- `D:/OneCrewRuns/obs2/dev7-browser-binding/browser-binding.json`: 8 ca, 56/56 It’s possible to use a real renderer from the wheel in the new project. The tables and registries remain unchanged. Pictures… `other-state-mobile.png`, `other-state-desktop.png`.
- Also, check the browser on dev6: `dev7-browser-binding-dev6-red/browser-binding.json`. The red-colored **4/7** indicates a missing desktop component. This isn’t a problem related to loading/setup. The checker doesn’t stop at the first red-colored component; it doesn’t report that it’s completed processing all 8 components.
- The probe API/renderer operates on two wheels: `dev7-probe-dev6/probe/review-fixes.json` **18/24**, and dev7 `dev7-probe-dev7/probe/review-fixes.json` **24/24**. There are six red assertions, which correspond to three modes of binding, along with F2/F3/F4. The checks for dev6 still pass.
- Focused regression poll/response: `dev7-poll-regression/summary.json`, slow25/task change/timeout recovery **3 cases, 14/14**, using harness dev13 and wheel dev7. Do not rerun all 13 cases; receipt dev6 70/70 is history and does not attach as new evidence for dev7.
- `dev7-owner-refusal/owner-human-report.json`: **2/2**, JSON/human exit2 during the session AI. No decisions were recorded.
- Source before commit: 4 negative controls presentation red on dev6 (first run added 10 imported tests, not counted as 14 new tests); fix group focused on **9/9**; related verification **41/41**; after blocking old feedback copy, presentation **4/4**. First focused run failed 3 fixtures because executable fake basename was not recognized as OneCrew; fixed fixture to `onecrew.exe`, kept old log at `obs2-codex-review-dev6/dev7-focused.log`.
- Final regression snapshot: `D:/OneCrewRuns/obs2/dev7-regression/tests.log`, **116/116, 0 skip**, 367.827s, runnerexit0. Export the original commit values: 6cb2fa9. Use venv to install the correct wheeldev7. TEMP/APPDATA/LOCALAPPDATA is handled separately. Run all modules: `test_obs1_ux`, `test_obs1_tracking`, `test_obs1_p2`, `test_obs1_r23_scope_secrets`, `test_obs2_review_dev6`, `test_obs2_review_dev5`, `test_obs2_cards`, `test_obs2_web`. All five tests have been passed, and the decoy environment also works fine. No cases or variables were skipped during the process.

<a id="giới-hạn-2"></a>

## Limitations

It hasn’t been pushed/tagged or tested yet. The runtime hasn’t been upgraded either. No provider has been called, and no full gate has been completed. The clipboard and user’s command line haven’t been successfully verified from the terminal, pilot, or the main window. The success of the command line in the unit is determined by the fixture. This result only covers the scope of the patch UI. It doesn’t certify the entire roadmap2.5. The dev6 package remains unchanged. MR-R/CP-1 isn’t a requirement for delivery.

Runtime SignSDK is still **2.3.0.dev11**. The registry values SHA256 and `AACAD058F478898D41EB0294B619BE21191B83B488544961C080F4BFA0AEE01C` remain unchanged after the check.

---

<a id="bàn-giao-obs-2-dev6--sửa-cross-review-dev5-04112026"></a>

# Submit OBS-2 dev6 – fix issues related to cross-review dev5. 04/11/2026

**All 3 P2 and 4 P3 findings in the local scope were fixed.** Test build `2.5.0.dev6`, product `693f11493b53d4089077d6f06f2a13084e097e5a`. Not released/accepted; no real runtime upgrade. Dev5 and earlier handovers are historical.

<a id="mở-và-thử"></a>

## Open and try it out.

Try this: http://127.0.0.1:56815/ — health confirmed by dev6, read_only, pid27592, instance `cad819733d1c8c7f`. If the program exits after 30 minutes without any requests being made, re-launch it using the command below.

```powershell
powershell -ExecutionPolicy Bypass -File "D:/OneCrewRuns/obs2/mo-obs2-dev6.ps1"
```

Stop this viewer right now:

```powershell
powershell -ExecutionPolicy Bypass -File "D:/OneCrewRuns/obs2/dung-obs2-dev6.ps1"
```

Sample data isolated; no approval needed to view UI. Select CODE → Results & Verification to view readable findings; Changes distinguish from initial plan. Select DOC → Progress to view timeline. Copy buttons do not auto-execute decisions.

| Finding | Results of the editing process |
|---|---|
| P2 — Wrong Pending Check Column | Only enters column when there is actual pending output for inspection; inspected node + unrun node do not meet conditions |
| P2 – Received too early | The status, columns, and actions that require the user’s involvement depend on the evidence provided. Not all nodes have been verified yet. |
| P2 – Command to write data using a runtime viewer for a different project. | It is only provided when the hook confirms that the executable and the log are correct. If there are any discrepancies, the command template and explanations are hidden. Nevertheless, the data can still be viewed. |
| P3 — finding JSON | It seems that the description/checking didn’t pass. Please keep the source code for further evaluation. |
| P3 – Text-based evidence | It’s not considered a valid document to be JSON corrupted. The blob is still marked as corrupted. |
| P3 – The initial plan | It’s a separate label. There’s no need for any adjustments or modifications. |
| P3 — Multi-day Gantt | Day-count ticks are easy to read; includes negative control boundary 4.01–3650 days |

Reusing `check_hooks`, `milestone_views`, finding registers, and the handoff verification set v1. Separating the read of `handoff_evidence` from `root_ready`. The actual verification process still involves checking the working tree. The viewer only reflects the evidence that has been recorded; it does not verify the current working tree or record any verification events.

<a id="snapshot-và-kiểm-chứng"></a>

## Snapshot and verification

- Package: `D:/OneCrewRuns/obs2/pkg/onecrew-2.5.0.dev6-obs2-693f114`; SHA256SUMS **16/16**Joints.
- Wheel SHA256: `28d11a3f768ddc26286226254182b0b34e2aa94f866a203795e0cdf3956d7052`.
- Trial: `D:/OneCrewRuns/obs2/trial-693f114-1`.
- `verify-report.json`: **9/9**, install the wheel outside of the checkout process. Verify the 9 modules that make up the engine. CLI/API and ensure that the project/schema/registry are preserved.
- `browser/browser-report.json`: **146/146 assertion**. Desktop resolution: 1280×720; mobile resolution: 390×844. There are 73 images per size. I’ve already viewed the images and the timeline on the mobile device using the wheel interface. The images don’t overflow the screen.
- Regression of OBS-1 on the final wheel: **13 cases, 70/70 assertions**, runner exit0; `D:/OneCrewRuns/obs2/dev6-obs1-regression/summary.json`. Reused the dev13 package harness (SHA256 `b65423fc1c98c5023665b6c05c9a55022bdfd225b3388a3245971ac6548b47ff`): slow25, timeout desktop/mobile, task change, disconnect/reconnect, mixed data, slow overview, and real-time duration cases. The dedicated test server has been stopped; the viewer handover remains open on the sample ledger.
- In `check_review_fixes.py`, wheel dev5 **2/18 is achieved, while 16 are red** at `dev6-counterexample-dev5-v2/probe/review-fixes.json`. At `dev6-final-probe/probe/review-fixes.json`, wheel dev6 **18/18** is also achieved (both values are below `D:/OneCrewRuns/obs2`). This applies to all 7 findings. There is proper binding of the controls, and the values remain unchanged.
- `lifecycle-final.json`: open, reuse, stop and stop again all behaved correctly (**4/4**), with the same server identity and unchanged project, state, package and registry. The original `lifecycle-report.json` reported a false failure because it compared the entire pin, including `reused`, which must change from false to true. The original report was retained. The final report re-evaluates the same recorded responses against the stable identity, checks the flag transition separately and includes the original report’s hash.
- `dev6-owner-refusal/owner-human-report.json`: **2/2**, the command JSON/human was still rejected during the session AI. No records were kept of this action.
- Source: 9 new red cases on the baseline. 5 failures, 4 errors due to the new helper not being available yet. Green 9/9And corrections. Regression-related issues86/87, the remaining issues are those of old expectations that have led to incomplete evaluations. It’s necessary to correct these expectations and complete the final group work. 20/20This includes this one case, as well as all 9 new cases where handoffs are valid/possible. Tools used for this process…2/2. No descriptions of rounds are provided. 86/87 Once it’s done for once. 87/87.
- The first iteration of probe dev5 encountered an error with the schema fixture. It remains at `dev6-counterexample-dev5`, and no evidence is calculated. The second iteration was completed without any exceptions.

<a id="giới-hạn-và-cách-ly"></a>

## Bounds and isolation

It doesn’t run through all the gates. It doesn’t use push/tag. It doesn’t actually call the provider. It doesn’t increase the runtime. I haven’t tried using the command from the user’s terminal, or using the clipboard, or using the “pilot” or “big window” functions. The successful cases in the source code involve fixtures, not acceptance tests. Mobile allows scrolling horizontally within the Gantt chart.

SignSDK remains **2.3.0.dev11**. The real Registry retains SHA256 `AACAD058F478898D41EB0294B619BE21191B83B488544961C080F4BFA0AEE01C`. The dev5 package remains unchanged. Do not wait for MR-R, do not deploy OBS-2C/CP-1, and do not consider the entire feature 2.5 complete.

---

<a id="bàn-giao-timeline-obs-2-dev5--04112026"></a>

# Delivery timeline: OBS-2 dev5 – 04/11/2026

The current test version is 2.5.0.dev5. The code is `d2e592a4e99c3a79e69d7f627105200a92268803`. Five issues have been fixed within the local scope, and the final step of the process has been completed. It’s not yet released or tested as thu/provider. The sections dev4/dev3 below represent the history of the process.

<a id="mở-bản-thử-1"></a>

## Open the trial version.

http://127.0.0.1:55268/ – Health has confirmed that pid 27604 is valid. The instances 9648ed48bb2ea612 and read_only are also valid, according to dev5. If the viewer exits after 30 minutes without making any requests, then…

```powershell
powershell -ExecutionPolicy Bypass -File "D:/OneCrewRuns/obs2/mo-obs2-dev5.ps1"
```

Stop using this viewer for testing purposes.

```powershell
powershell -ExecutionPolicy Bypass -File "D:/OneCrewRuns/obs2/dung-obs2-dev5.ps1"
```

Choose either DOC or CODE → Progress. The table/project is the sample data. There’s no need to navigate to UI. The replication buttons do not store any decisions.

| Try it out. | Expected result |
|---|---|
| Open the Progress view | See Gantt charts first. The schedules and technical logs are summarized at the bottom. |
| Turn on the lights according to the labels. | The lines are straight, with the same length as the 0/50ms/… markers. There is no division into 25% segments. |
| Click on the name or the bar. | The name of each step, the exact state/amount of time required, and the output before the ID/version. |
| Open the details of the visit → Exact time of the visit | There is a original timestamp ISO. The opening/closure of the process is maintained during the polling process. |
| View the output DOC | Same artifact present 1 time; open Source still sees 2 times recorded with separate source |
| Select All History | Old turns open immediately; history frame remains static |
| Click “Current” | In summary, let’s go back to the current state of affairs and continue following the new data. |

<a id="snapshot-và-bằng-chứng"></a>

## Snapshots and evidence

- Package `D:/OneCrewRuns/obs2/pkg/onecrew-2.5.0.dev5-obs2-d2e592a`.
- Wheel SHA256 `6122d0a5ec3c1b979e11a95ea73ef82f4ce0e25f6a873993055cdccbed7bc20f`.
- Receipt root `D:/OneCrewRuns/obs2/trial-d2e592a-1`.
- `verify-report.json`: **9/9**, wheel/import correctly handles 8 modules, CLI/API/evidence, project/ledger and registry unchanged.
- `browser/browser-report.json`: **140/140 assertion**, 70 desktop resolution of 1280×720, and 70 mobile resolution of 390×844. This includes information related to the position of the Gantt chart after clicking, grid/tick, history, output sources, and evidence. `browser/timeline.png` and `timeline-mobile.png` have been reviewed. The harness does not automatically scroll to the Gantt chart during the capture process.
- `lifecycle-report.json`: **4/4**, open/use/repeat/stop again; proper exit code, same instance when reused; state/project/package/registry remains unchanged.
- Source: **49/49 unit**; 4 negative controls turned red on dev4 before the fix, green after. Source browser 140/140 passed.
- Negative control browser with the same harness on wheel dev4: `D:/OneCrewRuns/obs2/dev5-counterexample-dev4/report-complete.json`, **14/70 assertions red**, no exceptions, covering all 5 findings. The previous `report.json` remained unchanged and records an exception because the harness assumed new disclosures existed; the complete version records failure instead of stopping at missing elements.
- OBS-1 Regression analysis for the source component: Gantt 22 desktop + 20 mobile (`dev5-gantt-final`). Clock: 10; Evidence: 8; Slow25s: 5; Switch: 6 (`dev5-obs1-regression`). **71 assertions were successful**. The Gantt chart before the red color change was 2 assertions per case, due to the expectation that the historical data would still be displayed when “all” is selected. The behavior has been changed as expected. The oracle positions for bar/timesource were maintained, and Gantt was re-run separately. The number of assertions was not added together to form a total number of independent test cases.

No full gate runs; no changes to schemas, rights, engines, or evidence files. Reuse of snapshot/restore, data tracking, renderers, and the build/checking tools. The old packages/test versions remain unchanged. SignSDK remains 2.3.0.dev11, and the actual registry remains SHA256 `AACAD058F478898D41EB0294B619BE21191B83B488544961C080F4BFA0AEE01C`.

Limitation: aggregated fixture, no pilot/ledger/large provider or real user clipboard; mobile horizontal scrolling in charts, no full-page overflow. Negative control poll injects the live-axis flag in the test response, without ledger recording. Source/time/duration are observed intervals with provenance, not certain checker-CPU or ETA deductions. Not pushed/tagged/accepted; no wait for MR-R.

---

<a id="bàn-giao-timeline-obs-2-dev4--04112026"></a>

# Delivery timeline: OBS-2 by dev4 – 04/11/2026

Current version: **2.5.0.dev4**, product `525c36138eaf77d5d4ef482e193322ce4be7bf3d`. It has been tested on the last wheel. It hasn’t been released or submitted yet. The content of dev3 is related to history, not to any new commands being introduced.

<a id="mở-và-thử-timeline-mới"></a>

## Open and try the new timeline.

Page: http://127.0.0.1:51281/ (pid30604, instance `7a758b5c5d6572ce`). The health check was performed correctly for dev4. If the server exits after 30 minutes without any requests being made…

```powershell
powershell -ExecutionPolicy Bypass -File "D:/OneCrewRuns/obs2/mo-obs2-dev4.ps1"
```

Stop this viewer specifically:

```powershell
powershell -ExecutionPolicy Bypass -File "D:/OneCrewRuns/obs2/dung-obs2-dev4.ps1"
```

Select **DOC or CODE → Progress**. This is sample data, not real work/provider; no approval needed to view.

| Action | Expected |
|---|---|
| Open the Progress view | Each task has a name, a status, and a duration. The ID iterations do not occupy any space in the main list. |
| Click on the name of the task or the tab. | Please see the details. If there is any source or evidence that supports this claim, please provide it, along with the correct order/version and the original timestamp. |
| Open Arrow | View turns; old history opens separately, with source, without new output certification |
| Select the entire history. | The time window remains stationary during the poll. Select “Just the frame” to return to the current section. |
| Viewed in less than one second | The axis is relatively long, with a duration of several milliseconds. The window width isn’t actually a real-time duration. |
| Look at the narrow screen. | Scroll horizontally inside the chart. The details are located at the bottom, and the page doesn’t overflow horizontally. |

The **From Start to Result** field indicates the time it takes to complete the observation. This may include the time required for waiting. This time is not considered to be the actual time that the checker takes to complete its tasks. The lack of data is still recorded, but it’s not yet determined. The details of each section only appear after selection is made. The annotations only show the types of items that are currently available.

<a id="snapshot-và-kiểm-chứng-dev4"></a>

## Snapshot and verification of dev4

- Package: `D:/OneCrewRuns/obs2/pkg/onecrew-2.5.0.dev4-obs2-525c361`.
- Wheel SHA256: `e19b6639af8a266d68d1d0b57ff3f587a38c9b0c203e5b7bab50c7d2a52382d8`.
- Receipt: `D:/OneCrewRuns/obs2/trial-525c361-1`.
- `verify-report.json`: **9/9**, enter the eight modules that have the correct hash values from venv. CLI/API/evidence should also be isolated from the rest.
- `browser/browser-report.json`: The 108/108 assertion is present on the last wheel. It’s 54 in the desktop1280×720 resolution, and 54 again in the mobile390×844 resolution. I’ve already viewed the images `browser/timeline.png` and `browser/timeline-mobile.png`.
- `lifecycle-report.json`: **4/4**, open/use/repeat/stop again; exit0/0/0/2 is as expected. The state/project/package/registry remains unchanged during the test.
- Source: **45/45 test** timeline/cards/web/clock. OBS-1 Regression with valid ranges: Gantt Desktop22, Mobile20. Response times are slow, at 25s5. Task transfer is successful in 6 cases. There are 10 assertions that have been met. Two of the first clock cycles use the old setup with closed/annotated history. The setup has been corrected to UI. The geometry remains intact, and the test is successful in 10/10 cases at `dev4-live-clock`.
- It doesn’t use all of the gates. It doesn’t accept any real proof from the provider, nor does it use the user’s clipboard, or any other data from the template. It doesn’t check the owner-success in this iteration. The rights/backend remain unchanged.

The intermediate package `...dev4-obs2-1dcb7c7` remains unchanged; it isn’t the final delivery package. The additional part at 525c361 retains the original timestamp ISO, with offset/mili seconds included in the details. The old dev3 and viewer packages aren’t replaced. The reports generated after the build are not included in this package.

Runtime SignSDK remains `2.3.0.dev11`. The registry actually holds SHA256 and `AACAD058F478898D41EB0294B619BE21191B83B488544961C080F4BFA0AEE01C` during the dev4 phase. Neither the runtime, hook, nor the actual registry is upgraded. There is no push/tag, no waiting for MR-R, and no expansion of OBS-2C/CP-1.. The history of errors in the registry of dev3 is still stored below.

---

<a id="lịch-sử-bàn-giao-uiux-obs-2-dev3--04112026"></a>

# Historical OBS-2 dev3 UI/UX handover, 4 November 2026

The local test has been completed up to the last wheel. There is OBS-2A/2B on the background of OBS-1. No waiting for MR-R. SignSDK has not been raised yet, nor has push/tag been processed or the results have been received yet.

<a id="mở-bản-thử-2"></a>

## Open the trial version.

Current page: http://127.0.0.1:64836/. When the page exits after 30 minutes without any requests being made, the following action will be performed:

```powershell
powershell -ExecutionPolicy Bypass -File "D:/OneCrewRuns/obs2/mo-obs2-dev3.ps1"
```

Stop this specific viewer, not the workers.

```powershell
powershell -ExecutionPolicy Bypass -File "D:/OneCrewRuns/obs2/dung-obs2-dev3.ps1"
```

CODE and DOC are test data. There’s no need to process UI at all. Keep the versions of dev1/dev2 and OBS-1 as they were given by dev13.

<a id="những-gì-đã-đổi"></a>

## What has changed

- The table shows the status of tasks: Not started → Under processing → Waiting for verification → Waiting for approval → Completed. It also shows whether the tasks have been closed or not. This table is for reading purposes only; no dragging or switching of tasks is allowed. The column “Under processing” represents the current status of the tasks. The counter “Under execution” only counts the number of tasks that are currently being processed.
- The status is “waiting for someone’s approval”. We’re waiting for you to review the plan, and for you to give your response. There’s already an output that needs to be reviewed. The process has been completed, and now it’s time for final approval. The label “needs your decision” is independent of the stage at which it’s currently in. The new proposal hasn’t been approved yet, so it can’t be placed in the “approval pending” category. This is because the old proposal has already been approved.
- It’s clearly marked that certain tasks need to be processed first, updated, and scheduled for a specific date. There’s no indication of a deadline for these tasks. The budget isn’t converted into scheduled tasks right now.
- Decision card collapsed; expanding reveals content, rationale, impact, view-changes button, and PowerShell block with **Copy Command**. Runtime/project/ledger/revision paths are pinned. Reason/selection fields to be filled are marked; copying does not require approval.
- The command `owner ... --human` results in a short response, and the exit code is correct. The default value of JSON remains unchanged. No self-checking is performed during the session AI. Only the command is executed when the condition artifact/revision is met. If the condition is not met, an explanation is provided, and the command is sent for further processing.
- Overview, Solutions, Changes, Results & Verification, Progress/ Gantt chart using existing data. The current output is based on historical data. The process of verification → correction → re-verification is connected. The old passes do not verify the new output.

<a id="thử-nhanh"></a>

## Try it quickly.

| Action | Expected |
|---|---|
| Table → CODE | In progress, plan awaiting approval label; 1 decision requires your input |
| Table → DOC | Wait for confirmation. There’s no decision yet for you. |
| CODE → Planning Card | When seeing version 2, the content/ reasons/ impacts should be considered. Open “Changes” before making a decision. |
| Copying the command | There are some feedbacks related to replication. The forms are still waiting to be reviewed. Please fill in the blanks and then try to run the PowerShell program when you want to test the decision-making process using the sample forms. |
| CODE → Solution/Thay Replacement | Proposal 2 different from approved/performable 1; internal history has its own number |
| CODE → Results & Verification | At the beginning, scroll through fail/finding/giao to make corrections/checks. Do not consider the number of checks as a measure of bugs. |
| DOC → Results & Verification | The new output has not yet been verified. The old pass is now part of history. |

<a id="snapshot-và-bằng-chứng-1"></a>

## Snapshots and evidence

- Product commit: `ff81554de7f3a99ae0bdc9d0fc9ef1cfc0f791c9`; version `2.5.0.dev3`.
- Package: `D:/OneCrewRuns/obs2/pkg/onecrew-2.5.0.dev3-obs2-ff81554`.
- Wheel SHA256: `a3ef09d2c5ac16da2631dfafe0a078b084a0a89a83e0debc61adf95002fc3869`.
- Trial: `D:/OneCrewRuns/obs2/trial-ff81554-1`.
- `verify-report.json`: **9/9**; eight input modules from venv correct hash, CLI/API/evidence, read-only, open/reuse/stop; ten reads small fixture p50 0.053s, max 0.073s. No impairment of large ledger performance.
- `browser/browser-report.json`: **90/90**, 45 frames per second at resolutions of 1280×720 and 390×844. The image board/overview/solution/results/decision has been viewed directly. The browser stops working properly for that instance.
- `lifecycle-report.json`: **4/4**, open/use/stop/stop again with the expected exit code. The state/project/package/registry remains unchanged during the check period.
- `D:/OneCrewRuns/obs2/owner-human-wheel-ff81554-1/owner-human-report.json`: Two entrypoints JSON/human were rejected during session AI. No approval was given, and no records were updated. The actions performed by the main process were successful as verified by the fixture at the source. No real person has been involved in any operations on this wheel yet.
- Final source: renderer/cards **25/25**, plus G2 case isolated **1/1**. Suites owner13/13, data/acceptance/replay/negative control A-pass/B-fail achieved across focused runs; do not count duplicate runs as unique tests.
- Recurrence OBS-1 Source/Engine 18/18And six rounds. Gantt/slow25/switch/timeout It achieved ahead of the final adjustments regarding groups of cards, labels, and compression. The path… timeout/poll It doesn’t change afterwards. The final browser is located above the wheel at the very end. It doesn’t run the full gate. 2.2.

Manifest retains build-time state; receipt post-build lies outside the package. Two dev3 packages prior to `025c8ca` and `47fc8f3` remain as intermediate evidence, not this delivery. Review images revealed pending amendment cases sorted under old pass status and decision blocks occupying screen space; added negative controls and final checks.

<a id="cách-ly-và-sự-cố-test-đã-khôi-phục"></a>

## Isolate and troubleshoot recovered tests

Runtime SignSDK is still `2.3.0.dev11`. The hook/venv/schedule tasks are not being elevated. A historical test G2 has been registered in the registry for the project, as it cannot be isolated from LOCALAPPDATA. The calling path has been identified, and only the correct fixture type is being used. The original hash value is being restored exactly as it was before `AACAD058F478898D41EB0294B619BE21191B83B488544961C080F4BFA0AEE01C`. Now, the fixture G2 is isolated from LOCALAPPDATA/APPDATA. The issue causing the leak has been resolved, and the hash value of the host remains unchanged. Report: `D:/OneCrewRuns/obs2/isolation-recovery/recovery-report.json`. It is not reported that the registry has ever been accessed. The package/lifecycle is checked, and it is confirmed that the original hash value remains stable.

Limitations: The data is sample-based. There’s no provider/pilot data available yet. It hasn’t been proven that the browser clipboard is actually used by users. The system doesn’t handle actual browsing operations on the wheel. UI Only tracks the sources of data in the dashboard. It doesn’t track every chat session. The columns/headers aren’t a mechanism for switching roles. MR-R Keeps a separate checkpoint. CP-1 Not implemented yet in this iteration.
