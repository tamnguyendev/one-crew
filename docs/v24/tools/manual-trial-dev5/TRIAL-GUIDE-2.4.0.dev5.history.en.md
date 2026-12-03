<a id="bắt-đầu-thử-onecrew-240dev5-beta-thử-cách-ly"></a>

# Trying OneCrew 2.4.0.dev5 in an isolated environment (beta)

The only entry point for beta testing 2.4. Reading this page is enough to get started; contracts and technical reports are needed only when digging deep. This page and help scripts are located outside the icing pack; the pack is constant.

| Item | Value |
|---|---|
| Package | `D:\OneCrewRuns\v24\pkg\onecrew-2.4.0.dev5-beta` (frozen; `manifest.json`, `SHA256SUMS`) |
| Helper script (outside package) | `D:\OneCrewRuns\v24\pkg\thu-tay-dev5\` — `chuan-bi.ps1`, `vao-moi-truong.ps1`, `roi-lab.ps1`, `don-dep.ps1` (test: `thu-tay-tests.ps1` in `docs/v24/tools/thu-tay-dev5/`) |
| Version · code | `2.4.0.dev5` · snapshot `387d3cb` (branch `claude/onecrew-2.4`; profile after snapshot: `1d111e0`, `e8bc1c4` and commit of this page) |
| Wheel · SHA256 | `wheel\onecrew-2.4.0.dev5-py3-none-any.whl` · `6ed8ab8a8568d271d4fd7d4b89f7bbb5ed98c8b387898f109c2f9b73ae409655` |
| Rollback wheel | `wheel\previous\onecrew-2.3.0.dev10-py3-none-any.whl` · `8ab065c3bc6d2863888314952e3743b031d44ea44c1e92cd740abba385a1b4f7` |
| Python | `C:\Users\NUC\AppData\Local\Programs\Python\Python313\python.exe` (Does not use `python` as a cover) |
| Status | beta, **untested, not yet released**. Codex reviewed dev4→dev5 changes (section 7). |

<a id="1-bản-này-có-gì-mới-và-bạn-kiểm-được-gì"></a>

## 1. What's new in this and what do you test?

Five milestones for 2.4, executed on a project copy and a separate ledger:

| Milestone | What the user sees | Exercise |
|---|---|---|
| S1: report a failure once | `support report` for a code `FB-…`, send it back with the same key, no new code generated; `support bundle` write the diagnostic record to your computer, no downloads | 3 |
| S2: OneCrew patch | report → patch → install new venv at destination → check for root errors → switch hooks at safe point; conditional retry. After dev5: bytecode `.pyc` is replaced after check for no longer running at the finding Codex dev4 step | 1 (automatic), 6 |
| A: the worker reads the source itself | root declaration `authority.read`, node declaration `sources`; receipt write tree, result, number of turns | 1 (automatic) |
| B working context | `knowledge.delivered` for each attempt; knowledge is revoked when the node is running and the candidate does not publish; `wiki consumers` indicates the node is affected | 5 |
| C: step 0 and node execution mode | `plan step0 show` is enough to explain why it hasn’t been done yet. `engine measure` measures the time needed for taking the first useful action. | 5 |

Two things are not included in dev5 (item 8): authentication API for advisor/reviewer (hotfix 2.3) and raising runtime SDK.

<a id="2-chuẩn-bị-môi-trường-cách-ly-một-lệnh"></a>

## 2. Prepare the isolation environment (one command)

`onecrew init` write registry hook to `%LOCALAPPDATA%\OneCrew\hook-projects.json` of the running account (choose `LOCALAPPDATA`, not `--state-root`). To prevent the test from touching the real registry, script `chuan-bi.ps1` changes `LOCALAPPDATA`, `APPDATA`, `TEMP`, `TMP` to `<lab>\env\…`, only in the window PowerShell will type test command (not change level variable User/Machine; not touch `CLAUDECODE`/`CLAUDE_CODE_CHILD_SESSION`, so guard owner of OneCrew still works), write lab property mark (`<lab>\.lab-thu-dev5.json` + item in `thu-tay-dev5\labs.json`), create test venv, independent project copy, `init`, `doctor`, and check: test registry in `<lab>\env`, real registry constant hash, test exe pointer copy hook; finally leave the window in the test environment.

Since the environment only lives in the script loaded PowerShell process, it must be dot-source (dots and bullet points), not run `powershell -File` (subprocess ends, your window receives nothing). Paste in the PowerShell window you will use for all tests:

```powershell
. "D:\OneCrewRuns\v24\pkg\thu-tay-dev5\chuan-bi.ps1"
```

(Another way, if you want a command to run: `powershell -NoExit -ExecutionPolicy Bypass -Command ". 'D:\OneCrewRuns\v24\pkg\thu-tay-dev5\chuan-bi.ps1'"` open a nested PowerShell in the same terminal, already in the test environment; type the tests in it, `exit` to leave.)

- By default lab = `D:\OneCrewRuns\v24 thu tay dev5` (must not yet exist; alternative name: `-Lab "<thư mục mới>"`; at least three levels of `D:\<thư mục>\<lab>` are required), Git template project a script-generated file. Want to try on your project clone: add `-Source "<repo Git>"` — script `git clone --no-hardlinks`, remove remote, delete `.onecrew` and `.claude\settings.local.json` if they are committed (non-reusable copy config/hook/remote of the original).
- **PASS** = last two lines `DAT: dang o moi truong thu (cua so nay): lab=…, onecrew 2.4.0.dev5` and `DAT: moi truong thu san sang tai <lab>…`; `$labOk` is `True`; `$exe $proj $state $lab $venv` set. **NO PASS** = line `KHONG DAT: …` and "Dung tai day": script stops at the corrupt step, does not run the next step, `$labOk` is `False`, variables are deleted — do not type a test command in that window (the window is not closed).
- `init` asks `claude auth status` of the real CLI (read - only, not logged in) to print the line "Claude CLI: found ... logged in"; do not call model.
- Open a new window or continue the test session: dot-source `vao-moi-truong.ps1`; it only receives lab created by `chuan-bi.ps1` (with ownership mark), checks `onecrew.exe`, `project\.onecrew\config.json`, `so\ledger.sqlite3`, registry tests, and resets variables; other directories are rejected and never turned into lab:

```powershell
. "D:\OneCrewRuns\v24\pkg\thu-tay-dev5\vao-moi-truong.ps1" -Lab "D:\OneCrewRuns\v24 thu tay dev5"
```

Correct signs: `DAT: dang o moi truong thu (cua so nay)` and `LOCALAPPDATA=<lab>\env\LocalAppData`. See `KHONG DAT` as the window is still in the real registry — don't type in `init` or a test command.

<a id="3-kiểm-gói-tự-động-cli-giả-không-gọi-model"></a>

## 3. Check the package (automatically, with CLI as a placeholder; no model is called).

Single command, run from your terminal (not in session AI):

```powershell
powershell -ExecutionPolicy Bypass -File "D:\OneCrewRuns\v24\pkg\onecrew-2.4.0.dev5-beta\verify\thu-goi.ps1"
```

- The result is written to a new directory `D:\OneCrewRuns\v24 thu cua anh 2.4.0.dev5 <yyyyMMdd-HHmmss>`; the exact path is printed on the first line `thu muc ket qua:` and repeated on the last line. To name: `-Work "<thư mục trống>"`.
- GET = last line starting with `DAT: goi 2.4.0.dev5 ... 31/31 buoc ...` and exit code 0. DON'T GET = line `KHONG DAT:` and code other than 0; reason in lines `- ` right above; code 2 is refusal to run (result directory has file, missing file) — not running anything.
- Proof: `<kết quả>\verify\verify-report.json` (31 steps, `result: pass`), `<kết quả>\task dau tien\first-task-drill-log.json`, `<kết quả>\alpha\alpha-flow-log.json` and `feedback-alpha.zip`.
- It takes about 25 minutes. Just run once for this version; you have run it (item 7); do not re-run after each test.

<a id="4-các-bài-thử"></a>

## 4. Tests

**Automated** (`TĐ`) uses a fixture CLI or model. **Manual** (`TT`) means you perform the steps without a model. **Live provider** (`MT`) requires a real provider. Run manual commands in the test shell from section 2, where `$exe`, `$proj`, `$state` and `$lab` are already set.

| # | Exercise | Type | Action | Expected result | Evidence to inspect |
|---|---|---|---|---|---|
| 1 | Package verification | Automated | Section 3 | `DAT … 31/31` | `verify-report.json` |
| 2 | Test environment + `init` copy | Manual (dot-source the script) | Section 2 | `DAT: dang o moi truong thu` + `DAT: moi truong thu san sang`; `$labOk` True; `doctor` 0 FAIL; The registry doesn’t change at all. | `<lab>\env\LocalAppData\OneCrew\hook-projects.json` contains the entry of the copy; `<lab>\project\.onecrew\config.json`; `<lab>\.lab-thu-dev5.json` |
| 3 | S1: report a failure once | Manual | `& $exe --project $proj --state-root $state support report --text "Bước kiểm M1 báo sai dù file đúng" --key k1 --json` (twice); `support show FB-… --json`; `support bundle FB-… --out "$lab\bundle"` | same code `FB-…` both times (second time `duplicate: true`); `status: reported`, re-enactment `unknown`; `bundle` print JSON have `export` = `<lab>\bundle\<FB-…>-<12 ký tự>` and `uploaded: false`; `support confirm` rejected in session AI | code `FB-…`; in folder `export`: `manifest.json`, `files\feedback.json`, `files\doctor.txt` (filtered secretly) |
| 4 | First task | Part A: automated. Part B: real provider. | `examples\first-task\README.vi.md` (A: `claude` dummy on top of PATH of a window; autopilot in post 1) · B: real model, not implemented | A: node C runs, receipt, check reach; B: see README §6B | `first-task-drill-log.json` (A) |
| 5 | Inspect step 0, measurements and consumers on the rehearsal ledger | Manual | on `<kết quả bài 1>\task dau tien\task dau tien thu`: `onecrew.exe` in `venv\Scripts`, `--project "project mau" --state-root "so thu"`: `plan show P1`, `plan step0 show P1`, `engine measure P1`, `wiki consumers --plan P1 --json`, `support list --json` | step 0 tags print "enough to do: not yet" with the reason (sample plan does not declare step 0); `measure` print `time_to_first_useful_action_seconds`; `consumers: []`; `support list` `[]` | JSON output. Commands write only to the test ledger. |
| 6 | S2: patch sequence | Automated (V20–V22, V27–V31). Manual procedure **not ready yet**. | auto already run in post 1; manual post needs `support target add` (master command), approved edit plan has `support_install:<đích>`, wheel patch: no manual script checked for user yet | V21 `blocked_by_authority` when missing permissions, `installed`/`verified_at_target` by running hook; V22 `rollback` → `rolled_back`; V29/V31 reject when old `.pyc` runtime is changed, not running any of its programs | `verify-report.json` those steps |
| 7 | A: sources. B: withdrawal. C: execution mode. | Automated (V23–V26) | Already run in exercise 1 | V23 out of range denied; V24/V26 node denied `input_changed`, no model called; V25 barely investigated | `verify-report.json` those steps |

When a post is wrong: write the typed command, output, and attach the proof file in the last column (section 6). No need to re-run post 1.

<a id="5-kết-thúc-tiếp-tục-quay-về-chỉ-trong-môi-trường-cách-ly"></a>

## 5. Finish, resume, return (only in isolated environment)

- Continue the test session: new window → dot-source `vao-moi-truong.ps1 -Lab "<lab>"` (section 2); test window in `<lab>\so` remains the same.
- Finish: from a window PowerShell that is not in the lab (the window that is in the lab is rejected, as it will delete at my feet). No other window? Leave the lab in the currently used window with `. "D:\OneCrewRuns\v24\pkg\thu-tay-dev5\roi-lab.ps1"` (return `LOCALAPPDATA/APPDATA/TEMP/TMP` to the remembered true value, delete `$exe…`, print `DAT: da roi moi truong thu`), and run:

  ```powershell
  powershell -ExecutionPolicy Bypass -File "D:\OneCrewRuns\v24\pkg\thu-tay-dev5\don-dep.ps1" -Lab "<lab>"
  ```

  `don-dep.ps1` only delete the exact lab that `chuan-bi.ps1` created: absolute path after normalization, not in/containing package, at least three levels deep, not passing link/junction in the lab or parent folder, having `.lab-thu-dev5.json` write this path with the same nonce item in `labs.json` (this script never created those two things), the right lab structure. No pass check → `KHONG DAT … (khong xoa gi)` code 2. **PASS** = `DAT: da xoa <lab> (kiem: khong con); registry that … khong doi`, code 0 (check lost directory, real registry keeps hash, lab item removed from `labs.json`). No manual editing of real registry. The resulting directory 1 keeps or deletes it as you like (it's not a lab; `don-dep.ps1` refuses to delete it).
- **Return 2.3.0.dev10 — two different cases, not using the same command:**
  - A. Only wheel settings are tried (Lesson 2–5, not running `support install`): Copy hook still points to `$venv`; dev10 overrides the venv itself. Checked: dev10 reads the S1 record (`test_v24_s1_oldreaders`); dev10 has not rehearsed read the S2 record.

    ```powershell
    & "$venv\Scripts\python.exe" -I -m pip install --no-index --no-build-isolation --force-reinstall "$pkg\wheel\previous\onecrew-2.3.0.dev10-py3-none-any.whl"; & $exe --version
    ```

    dev5 restart: same command as `$pkg\wheel\onecrew-2.4.0.dev5-py3-none-any.whl`.
  - B. Hooks have been moved by S2 (`support install … --target <đích>` to `switched`): The copy's hook now points to the new venv next to the old venv, no longer to `$venv`; override `$venv` does not move the hook, and if `$venv` is the old runtime S2 has set a benchmark, change the contents so that it makes an official backwards turn (OneCrew against the old runtime with the setting before the backwards turn). The only way: `support rollback` (master command, private terminal, rejected in session AI), keep the old runtime:

    ```powershell
    Get-Content "$proj\.claude\settings.local.json"            # exe nào đang được hook gọi, trước và sau
    & $exe --project $proj --state-root $state support status FB-… --json
    & $exe --project $proj --state-root $state support rollback FB-…
    & $exe --project $proj --state-root $state support status FB-… --json
    ```

    Expected: after rollback hook pointing back to old runtime, `installed: false`, `rolled_back: true`. **Rejected** (`refused`, reason: old runtime changed from benchmark, `.pyc` not compile from source, data changed after rehearsal, not at safe point) is the correct result of protection: keep the same, send reason for feedback; **no** override venv to pass. Rehearsed from package (not hand operation): V22 successfully backed up (`rolled_back`), V31 backed up rejected when `.pyc` old runtime was replaced (Section 7). Full manual of case B is not ready (Lesson 6).

<a id="6-gửi-feedback"></a>

## 6. Send feedback

- Send: the typed command, the full output, the proof file of the post (section 4), `feedback-alpha.zip` of post 1 if relevant, and the folder `export` of post 3 (`<lab>\bundle\<FB-…>-<12 ký tự>\`: `manifest.json`, `files\…`) **after you read**.
- Do not send: `ANTHROPIC_API_KEY` or any token, `~/.claude`, real `hook-projects.json`, or real ledger. The `support bundle` profile filters secrets by pattern, not as a guarantee — read before sending.
- Attach: version (`onecrew --version`), result directory path, time.

<a id="7-bằng-chứng-đã-có-cho-bản-này-không-cần-chạy-lại"></a>

## 7. Evidence is available for this release (no rerun required)

| Source | Result |
|---|---|
| **Exercise 1 run by you** 02/11 13:20 (`D:\OneCrewRuns\v24 thu cua anh 2.4.0.dev5 20261102-132042`) | `DAT`: verified package 31/31; first task 23/23 mandatory steps (+2 info steps), `owner_step_mode: real`, `in_ai_session: false`, on test ledger; alpha 5/5 with simulated worker; `package_unchanged: true`. "Owner step real" means the plan approval step was performed by your real terminal on the test ledger — not proof of a real provider or acceptance |
| Build Package Check, 02/11 07:48–08:11 (`D:\OneCrewRuns\v24\logs\pkg-verify-2.4.0.dev5.txt`, `pkg-wrapper-2.4.0.dev5.txt`) | 31/31; `DAT`; rerun with rejected directory; `SHA256SUMS` 62/62 |
| Regression `tests/test_v24_*` on `387d3cb` (`reg-v24-all-387d3cb.txt`) | 265/265, 0 skip |
| Gate 2.2 on `387d3cb` (`gate-snapshot-387d3cb.txt`) | 286/286 check, 2.107/2.107 test; `refused` because 23 known test spaces, same dev4 |
| Codex probe on wheel dev5 (`D:\OneCrewRuns\v24\codex probe dev5`) | bytecode modified, not running at identity, ledger read step, classification step |
| Rehearsal 3 on separate lab, 02/11 15:23 (`guide-drill-bai3.txt`) | `report` → `FB-…`, `bundle` exit 0, `export` = `<lab>\bundle\FB-…-920127c03e51` with `manifest.json` (`uploaded: false`, 3 sources `included`, 5 `not_applicable` for a reason), no load goes anywhere |
| Rehearsals sections 2 and 5 of this page, 02/11 14:06 (`guide-drill-chuan-bi.txt`, script before review) | `chuan-bi.ps1` → `DAT` on new lab: registry try to create in `<lab>\env`, real registry keep hash, hook pointer copy exe try; new window dot-source `vao-moi-truong.ps1` → `doctor` 0 FAIL, `support list` `[]`; `don-dep.ps1` → `DAT`, real registry keep hash |
| **Review Codex script suite (1 P1 + 2 P2) and tests of the final script**, 02/11 15:44–15:50 (`thu-tay-tests-old.txt`, `thu-tay-tests-new.txt`; `D:\OneCrewRuns\v24\thu-tay-tests new\results.json`) | 11 real cases (PowerShell child process, real filesystem under a dedicated check folder; simulated only: AI marker values `fixture-marker` and "lab-like" folders): old script `c17e465` **2/11** (deleted non-lab folders, removed AI markers, dot-sourced to close process); final script **11/11**: rejected lab-like folders without ownership markers / fake ownership markers lacking `labs.json` entry / shallow paths, inside a package / via junction / from a window already inside a lab; dot-sourced `chuan-bi` to place the window inside a lab (`$exe`, `$labOk`); new window `vao-moi-truong` + `support report` harmlessly wrote to the test ledger; non-lab folders were rejected by `vao-moi-truong`, variables unset; AI markers remained and `support confirm` was rejected by guard owner before writing; cleaned lab correctly, verified loss, rejected on second attempt; real registry kept hash throughout test run (`aacad058…` before and after). Drill `roi-lab.ps1` 16:0x (`guide-drill-roi-lab.txt`): inside lab `don-dep` rejected code 2 → dot-sourced `roi-lab` → real variables restored, `$exe` deleted → `don-dep` same window `DAT`, lab lost. Incident in run: one `chuan-bi` version 16:02 wrote `labs.json` in wrong format (PowerShell 5.1 `ConvertTo-Json` quirk) losing lab `…dev5 b` entry; fixed write/read method and restored entry from lab ownership marker (duplicate nonce from prior record), log `repair_labs_json*.ps1` |
| Backwards from the package | Success: Step V22 in **Chapter 1 of your program** (inheritance; `support rollback` → `rolled_back`, `installed: false`). Step V22 can only be executed after Step V21 in the same iteration. Therefore, it cannot be executed independently. Iterations `--only V22`, 02/11, 14:05 were rejected for valid reasons; they aren’t counted. Rejection: Step V31 can be executed independently for 02/11, 14:06, `pkg-only-V31-s2-rollback-bytecode-dev5-guide.txt`, `partial-pass 4/4`. `.pyc`’s old runtime was replaced after the check. Thus, it was rejected before any of its steps could be executed. |
| **Review Codex on dev5** (02/11) | Codex verified: package 62/62 hash; gate 286/286, 23 items `refused` matching dev4; contents of each file in the wheel gate and wheel handover are identical; regression log 265 OK, package check 31/31; three independent negative controls on the dev5 wheel block old bytecode/rollback errors; snapshot code unchanged after check, HEAD after snapshot only updates records. Codex conclusion: P1 rollback dev4 is closed within checked scenarios; no new blockers detected in the reviewed changes; dev5 can be handed over for isolation testing. **Not** full product acceptance, real provider verification, or absolute safety certification. Review guidance for testing (02/11): 2 P2 (manual tasks not yet isolated in registry; revert command does not distinguish re-installing venv from rolling back after S2) and 1 P3 (result folder name) — fixed in this build |

Specification: `docs\BAO-CAO-2.4-2026-11-01.vi.md` (§10 for dev5), milestone - by - milestone limit: `docs\limits-final.md` in the package.

<a id="8-giới-hạn-cần-biết-trước-khi-thử"></a>

## 8. Limits to know before trying

- There is no validation for advisor/reviewer. with API. In dev5, Claude CLI of advisor/reviewer is called using the subscription credentials of CLI. `plan advise --auth api` is not supported in dev5 yet. The option `--auth` doesn’t exist yet. On the devices where the subscription is disabled, the call to advisor/reviewer provider `claude` goes to `inconclusive`. Since these posts don’t require a model, they aren’t affected at all.
- Do not use dev5 to raise the runtime SDK used by 2.3 dev11 and API; the runtime remains the same.
- Hotfix 2.3 (authenticated API) is integrated with separate task after hotfix findings are closed and verified; no separate cherry-pick `a3d6a15` in this turn.
- What the tester proves is the path, label, receipt with dummy CLI/model; no proof of real model understood wiki or user operation reached. The part that needs real provider (Lesson 4B) has not run; manual S2 (Lesson 6.5B) has no tested script.
- Freeze pack: real error detected when trying will be fixed in the next version, do not override this pack.
