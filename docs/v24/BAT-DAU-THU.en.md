<a id="bắt-đầu-thử-onecrew-version-beta-thử-cách-ly"></a>

# Trying OneCrew @@VERSION@@ in an isolated environment (beta)

The only entry point to try out the beta 2.4. Reading this page is enough to get started; contracts and technical reports are needed only when digging deep. Everything to use is in this very package (`verify\`, `verify\thu-tay\`, `docs\`).

| Item | Value |
|---|---|
| Package | `@@PACKAGE@@` (frozen; `manifest.json`, `SHA256SUMS`) |
| Test Script (in package) | `@@PACKAGE@@\verify\thu-tay\` — `chuan-bi.ps1`, `vao-moi-truong.ps1`, `roi-lab.ps1`, `don-dep.ps1` |
| Version · code | `@@VERSION@@` · snapshot `@@COMMIT@@` (branch `claude/onecrew-2.4`) |
| Wheel · SHA256 | `wheel\@@WHEEL@@` · `@@WHEEL_SHA@@` |
| Rollback wheel | `wheel\previous\@@PREVIOUS@@` · `@@PREVIOUS_SHA@@` |
| Python | `C:\Users\NUC\AppData\Local\Programs\Python\Python313\python.exe` (Does not use `python` as a cover) |
| Status | Beta version (pre-release). **Not yet reviewed for production use**. `manifest.json` → `claims` to accurately reflect the actual state of the system. Limits: README of package §4, `docs\limits-final.md`. |

<a id="1-bản-này-có-gì-mới-và-bạn-kiểm-được-gì"></a>

## 1. What's new in this and what do you test?

Five milestones for 2.4 and API verification, run on a project copy and separate ledger:

| Milestone | What the user sees | Exercise |
|---|---|---|
| S1: report a failure once | `support report` for one code `FB-…`, send back the same key without generating a new code; `support bundle` write diagnostic records to your machine (secrecy filter by pattern), no downloads | 3 |
| S2: OneCrew patch | report → patch → install new venv at destination → check for root errors → move hook to safe point; conditional back and forth; bytecode `.pyc` not checked never runs | 1 (automatic), 6 |
| A: the worker reads the source itself | root declaration `authority.read`, node declaration `sources`; receipt write tree, result, number of turns | 1 (automatic) |
| B working context | `knowledge.delivered` for each attempt; knowledge is revoked when the node is running and the candidate does not publish; `wiki consumers` indicates the node is affected | 5 |
| C: step 0 and node execution mode | `plan step0 show` is enough to explain why it hasn’t been done yet. `engine measure` measures the time needed for taking the first useful action. | 5 |
| Authenticate API for advisor/reviewer | `plan advise <plan> --auth api` or `"auth": "api"` in the contract: terminal key `ANTHROPIC_API_KEY` points to Claude process CLI; missing key → `credential_missing`; key is mirrored by the provider but masked `[withheld]` | 1 (auto, CLI dummy), 8 (real model, you run) |

<a id="2-chuẩn-bị-môi-trường-cách-ly-một-lệnh-dot-source"></a>

## 2. Prepare the isolation environment (one command, dot-source)

`onecrew init` write the registry hook to `%LOCALAPPDATA%\OneCrew\hook-projects.json` of the running account. To prevent the test from touching the real registry, `chuan-bi.ps1` change `LOCALAPPDATA`, `APPDATA`, `TEMP`, `TMP` to PowerShell, only in the window will type the test command to `<lab>\env\…` (not change the level variable User/Machine; not touch `CLAUDECODE`/`CLAUDE_CODE_CHILD_SESSION`, so guard owner of OneCrew still works), write lab property marks (`<lab>\.lab-thu-dev5.json` + item in `%USERPROFILE%\.onecrew-thu-tay\labs.json`), create test venv, independent project copy, `init`, `doctor`, and check: test registry in `<lab>\env`, real registry not change hash, test exe pointer copy hook; finally leave the window in the test environment. Script finds the package at two levels above it (`verify\thu-tay` → package) and reads version/wheel from `manifest.json`.

Since the environment only lives in PowerShell processes that have loaded scripts, must be dot-source (dots and bullet points), not run `powershell -File`. Paste in the PowerShell window you will use for all tests:

```powershell
. "@@PACKAGE@@\verify\thu-tay\chuan-bi.ps1"
```

(Another way, a run command: `powershell -NoExit -ExecutionPolicy Bypass -Command ". '@@PACKAGE@@\verify\thu-tay\chuan-bi.ps1'"` opens a nested PowerShell in the same terminal, already in the test environment; type the test in it, `exit` to leave.)

- By default lab = `D:\OneCrewRuns\v24 thu tay dev5` (must not yet exist; other name: `-Lab "<thư mục mới>"`; at least three levels `D:\<thư mục>\<lab>`), Git template project a script-generated file. Try on your project copy: `-Source "<repo Git>"` — `git clone --no-hardlinks`, remove remote, delete `.onecrew` and `.claude\settings.local.json` if they are committed.
- **PASS** = last two lines `DAT: dang o moi truong thu (cua so nay): lab=…, onecrew @@VERSION@@` and `DAT: moi truong thu san sang tai <lab>…`; `$labOk` is `True`; `$exe $proj $state $lab $venv` set. **NO PASS** = `KHONG DAT: …` and "Dung tai day": stop at corrupt step, `$labOk` is `False`, variable deleted — do not type test in that window.
- `init` asks `claude auth status` of the real CLI (read only, no login); no model calls.
- Open new window or continue the test session: dot-source `vao-moi-truong.ps1`; it only receives lab created by `chuan-bi.ps1` (with ownership mark), checks `onecrew.exe`, config, windows, registry test and resets variables; other directories are rejected and never turned into lab:

```powershell
. "@@PACKAGE@@\verify\thu-tay\vao-moi-truong.ps1" -Lab "D:\OneCrewRuns\v24 thu tay dev5"
```

Correct signs: `DAT: dang o moi truong thu (cua so nay)` and `LOCALAPPDATA=<lab>\env\LocalAppData`. See `KHONG DAT` as the window is still in the real registry — don't type in `init` or a test command.

<a id="3-kiểm-gói-tự-động-cli-giả-không-gọi-model"></a>

## 3. Check the package (automatically, with CLI as a placeholder; no model is called).

Single command, run from your terminal (not in session AI):

```powershell
powershell -ExecutionPolicy Bypass -File "@@PACKAGE@@\verify\thu-goi.ps1"
```

- The result is written to a new directory `D:\OneCrewRuns\v24 thu cua anh @@VERSION@@ <yyyyMMdd-HHmmss>`; the exact path is printed in the first and last lines `thu muc ket qua:`. To name: `-Work "<thư mục trống>"`.
- **PASS** = last line starts with `DAT: goi @@VERSION@@ ... @@STEPS@@/@@STEPS@@ buoc ...` and exit code 0. **NO PASS** = `KHONG DAT:` and code other than 0; reason in the lines `- ` right above; code 2 is refusal to run (result directory has already file, missing file).
- Proof: `<kết quả>\verify\verify-report.json` (@@STEPS@@ step, `result: pass`), `<kết quả>\task dau tien\first-task-drill-log.json`, `<kết quả>\alpha\alpha-flow-log.json` and `feedback-alpha.zip`.
- It takes about 25 minutes. Run once for this version; do not re-run after each test.

<a id="4-các-bài-thử"></a>

## 4. Tests

**Automated** (`TĐ`) uses a fixture CLI or model. **Manual** (`TT`) means you perform the steps without a model. **Live provider** (`MT`) requires a real provider. Run manual commands in the test shell from section 2, where `$exe`, `$proj`, `$state` and `$lab` are already set.

| # | Exercise | Type | Action | Expected result | Evidence to inspect |
|---|---|---|---|---|---|
| 1 | Package verification | Automated | Section 3 | `DAT … @@STEPS@@/@@STEPS@@` | `verify-report.json` |
| 2 | Test environment + `init` copy | Manual (dot-source the script) | Section 2 | `DAT: dang o moi truong thu` + `DAT: moi truong thu san sang`; `$labOk` True; `doctor` 0 FAIL; The registry doesn’t change at all. | `<lab>\env\LocalAppData\OneCrew\hook-projects.json` contains the entry of the copy; `<lab>\project\.onecrew\config.json`; `<lab>\.lab-thu-dev5.json` |
| 3 | S1: report a failure once | Manual | `& $exe --project $proj --state-root $state support report --text "Buoc kiem M1 bao sai du file dung" --key k1 --json` (twice); `$fb = (& $exe --project $proj --state-root $state support list --json \ | ConvertFrom-Json)[0].id`; `$out = (& $exe --project $proj --state-root $state support bundle $fb --out "$lab\bundle" \ | ConvertFrom-Json).export` | same code `FB-…` (second time `duplicate: true`); `support show $fb --json` → `status: reported`, replay `unknown`; `$out` = `<lab>\bundle\<FB-…>-<12 ký tự>`, `manifest.json` including `uploaded: false`; `support confirm` rejected in session AI | directory `$out`: `manifest.json`, `files\feedback.json`, `files\doctor.txt` (filtered secretly) |
| 4 | First task | Part A: automated. Part B: real provider. | `examples\first-task\README.vi.md` (A was running automatically in post 1; B: real model) | A: node C runs, receipt, check reaches; B: README §6B | `first-task-drill-log.json` (A) |
| 5 | Inspect step 0, measurements and consumers on the rehearsal ledger | Manual | on `<kết quả bài 1>\task dau tien\task dau tien thu`: `onecrew.exe` in `venv\Scripts`, `--project "project mau" --state-root "so thu"`: `plan show P1`, `plan step0 show P1`, `engine measure P1`, `wiki consumers --plan P1 --json`, `support list --json` | step 0 card "enough to do: not yet" with the reason `no_proposal_check` (sample plan does not declare step 0, correct design); `measure` yes `time_to_first_useful_action_seconds`; `consumers: []`; `support list` `[]` | JSON output. Commands write only to the test ledger. |
| 6 | S2: patch sequence | Automated (V20–V22, V27–V31). Manual procedure **not ready yet**. | auto already run in post 1; manual post needs `support target add` (master command), approved edit plan has `support_install:<đích>`, wheel patch: no manual script checked | V21 `blocked_by_authority` when missing permissions; V22 `rollback` → `rolled_back`; V29/V31 reject when old `.pyc` runtime is replaced | `verify-report.json` |
| 7 | A: sources. B: withdrawal. C: execution mode. | Automated (V23–V26) | Already run in exercise 1 | V23 out of range denied; V24/V26 node denied `input_changed`, no model called; V25 barely investigated | `verify-report.json` |
| 8 | API authentication for advisor | TD (V32, CLI fake) · **MT** you run | TD: V32 from installed wheel (subscription does not see key; api sees key, does not enter ledger/argv; missing key `credential_missing`; wrong key 401 on one call; `--auth api` in CLI). MT: on ledger test after lesson 2, with `ANTHROPIC_API_KEY` in terminal (your User variable is sufficient): create plan (lesson 4A or `examples\first-task`), then `& $exe --project $proj --state-root $state plan advise P1 --auth api` | TD: V32 pass. MT: `plan.advised` has `auth: api`, `usable: true` (or real provider error, no key in error) | TD: `verify-report.json`; MT: `plan show P1` → `advice`; receipt does not contain key |

When a post is wrong: write the typed command, output, and attach the proof file in the last column (section 6). No need to re-run post 1.

<a id="5-kết-thúc-tiếp-tục-quay-về-chỉ-trong-môi-trường-cách-ly"></a>

## 5. Finish, resume, return (only in isolated environment)

- Continue the test session: new window → dot-source `vao-moi-truong.ps1 -Lab "<lab>"` (section 2); test window in `<lab>\so` remains the same.
- Finish: from a window PowerShell that is not in the lab (the window that is in the lab is rejected, as it will delete at my feet). No other window? Leave the lab in the currently used window with `. "@@PACKAGE@@\verify\thu-tay\roi-lab.ps1"` (return `LOCALAPPDATA/APPDATA/TEMP/TMP` to the remembered true value, delete `$exe…`, print `DAT: da roi moi truong thu`), and run:

  ```powershell
  powershell -ExecutionPolicy Bypass -File "@@PACKAGE@@\verify\thu-tay\don-dep.ps1" -Lab "<lab>"
  ```

  `don-dep.ps1` only delete the exact lab that `chuan-bi.ps1` created: absolute path after normalization, not in/containing package, at least three levels deep, not passing link/junction in the lab or parent folder, having `.lab-thu-dev5.json` write this path with the same nonce item in `labs.json` (this script never created those two things), the right lab structure. No passing check → `KHONG DAT … (khong xoa gi)` code 2. **PASS** = `DAT: da xoa <lab> (kiem: khong con); registry that … khong doi`, code 0. The resulting folder of lesson 1 keeps or deletes it up to you (`don-dep.ps1` refuses to delete it).
- **Return to the previous version — two different cases, not using the same command:**
  - **A. Only wheel settings are needed for testing (Lesson 2–5.8; not running `support install`):** the copy hook still points to `$venv`; overriding the previous one on the venv itself is sufficient:

    ```powershell
    & "$venv\Scripts\python.exe" -I -m pip install --no-index --no-build-isolation --force-reinstall "$pkg\wheel\previous\@@PREVIOUS@@"; & $exe --version
    ```

    Re-upload: same command as `$pkg\wheel\@@WHEEL@@`. The previous version can read the ledger written by this version within the rehearsal scope (verification kit V7 and V16; plan has `auth` readable, previous version ignores `auth`).
  - B. Hooks passed by S2 (`support install … --target <đích>` to `switched`): hooks point to new venv next to old venv; overrides `$venv` without passing the hook back, and if `$venv` is the old runtime S2 has set a benchmark, changes its contents to make the official redirection rejected. Only path: `support rollback` (master command, private terminal, rejected in AI session), keeps the old runtime:

    ```powershell
    Get-Content "$proj\.claude\settings.local.json"            # exe nào đang được hook gọi, trước và sau
    & $exe --project $proj --state-root $state support status FB-… --json
    & $exe --project $proj --state-root $state support rollback FB-…
    & $exe --project $proj --state-root $state support status FB-… --json
    ```

    Expected: hook pointing back to old runtime, `installed: false`, `rolled_back: true`. **Rejected** (`refused`: old runtime changed from benchmark, `.pyc` not source compilation, data changed after rehearsal, not at safe point) is correct result: keep the same, send reason for feedback; **no** override venv to pass. Rehearsal checker from package: V22 successfully backed up, V31 rejected. Full manual of B is not ready (Lesson 6).

<a id="6-gửi-feedback"></a>

## 6. Send feedback

- Send: command typed, full output, proof file of post (section 4), `feedback-alpha.zip` of post 1 if related, folder `export` of post 3 (`manifest.json`, `files\…`) **after you read**.
- Do not send: `ANTHROPIC_API_KEY` or any token, `~/.claude`, real `hook-projects.json`, real ledger. `support bundle` profile filters secrets by pattern, not guaranteed — read before sending.
- Attach: version (`onecrew --version`), result directory path, time.

<a id="7-bằng-chứng-của-bản-này"></a>

## 7. Proof of this copy

Evidence for the verification of this package: README from the package (hash, verification step); `docs\BAO-CAO-2.4-2026-11-01.vi.md` (items of the `@@VERSION@@`); `docs\CHANGELOG.md`. The result of step 1 on your machine serves as your proof of verification (directory `thu muc ket qua`).

<a id="8-giới-hạn-cần-biết-trước-khi-thử"></a>

## 8. Limits to know before trying

- What the tester proves is the path, label, receipt with fake CLI/model; does not prove the real model understand wiki or user operation reached. Posts 4B and 8 (MT) need real provider and your account; post S2 manual (6, 5B) does not have the script checked.
- Authentication API: only advisor/reviewer provider `claude`; worker native (`engine step`), quota feed and v1 stream remain subscription only; `~/.claude/settings.json` machine (`--setting-sources user`) can change how CLI authentication is done.
- Do not use this package to upgrade real runtime/ledger/project; real upgrades are owner decisions after acceptance.
- Freeze pack: real error detected when trying will be fixed in the next version, do not override this pack.
