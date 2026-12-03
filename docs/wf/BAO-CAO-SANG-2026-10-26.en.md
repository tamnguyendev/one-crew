<a id="báo-cáo-sáng-26102026--onecrew-workflow-chung-bản-test-lượt-8"></a>

# Shared workflow program, 26 October 2026 morning report — round 8 trial build

**Single-line status:** **Test install is READY and VERIFIED from artifact** (`D:\OneCrewRuns\wf-handover-4b1b7b1`, 2.2.0.dev8, commit `4b1b7b1`, wheel `c3692aa…`): gate 268/268 checks passed, bundle 10/11 (RP waiting for new W45), verify 26/26 + legacy 15/15 in clean venv. SDK test: two plan workflows were accepted by OneCrew (dev8) on the real ledger in **proposed, awaiting approval** state — AI cannot approve; after typing the approve command (section 6), the engine runs. Codex review of final version not done, not yet accepted, not yet delivered.

<a id="1-bản-bàn-giao"></a>

## 1. Handover note

| Item | Value |
|---|---|
| Commit snapshot | `4b1b7b1` (branch `codex/wf-development`, worktree `D:\TamNT\Workspace\11.OneCrew\wf-codex`) |
| Version | 2.2.0.dev8 |
| Package | `D:\OneCrewRuns\wf-handover-4b1b7b1` (642 files, `manifest.json` kind development-handover-package, `SHA256SUMS`, verifier in `verify/`) |
| Wheel sha256 | `c3692aa11d71d6e81b5ad2aaf6f57ddcb22679fc5ae0beba5b12d09c940e2929` (`wheel/onecrew-2.2.0.dev8-py3-none-any.whl`; wheel front pin `wheel/previous/onecrew-2.2.0.dev3-py3-none-any.whl`, baseline d3120c6) |
| Gate snapshot | `refused` by design because acceptance 14 partial / 10 blocked; **implementation 268/268 receipt, 0 red, 0 skip**, 2 143 test passes, 1 756 test id, snapshot intact (`gate/decision.json`; run 00:50–03:25 26/10) |
| Bundle T54 (11 release) | **10/11 pass** T54.1–T54.5 + INPUTS(bootstrap) (R01–R08, RX1, RX2); **RP refused T54.5 "comparison missing"**: W45 matrix is from wheel 6366137, not rerun on this wheel (paid provider, out of authority) → provider cell records "needs recheck". R05/R07 rerun once because another OneCrew task wrote to the real ledger in the first run (section 5). `bundles/<R>/release-check.json` |
| Verify the package from its artifact | **PASS** — `verify/verify_package.py` 26/26 steps (venv cleanly installs wheel from package, hash matches SHA256SUMS, root code propose → approve → `verdict run` M1 via venv console script, all modules `onecrew.*` loaded from venv, rollback rejected correctly on copy with blocker — 0 pip command, installation constant; roll-forward keeps data; old copy reads old root, does not read root `plan-ns:`), `verify/legacy_continuation.py` 15/15 (old root schema 2 runs old semantics on new wheel, baseline writes once, commit no rejected); both exit 0, run with `python -I` from `D:\OneCrewRuns\wf v` (no PYTHONPATH, path with space), `verifier-origin.json` confirm module loaded from `verify/` of package. True test `tests.test_wf_package_check_real` + `test_wf_legacy_continuation_real` with WF_PACKAGE: 2 OK. Report: `D:\OneCrewRuns\wf-handover-4b1b7b1\verification\` |

This is a test development: no codex review, no commissioning, no delivery. All data is from the receipt in the package.

<a id="2-cài-và-thử-chỉ-dùng-file-trong-gói-sổ-tạm"></a>

## 2. Install and try (only use package files, temporary windows)

Check the hash and install clean venv outside checkout (supported spaced path):

PowerShell 5.1 (block paste; wrapped spaced path `& "..."`; `python` bare on this machine may be Windows Store stub, use full path):

```powershell
$py   = "C:\Users\NUC\AppData\Local\Programs\Python\Python313\python.exe"
$pkg  = "D:\OneCrewRuns\wf-handover-4b1b7b1"
$venv = "D:\OneCrewRuns\venv wf 4b1b7b1"
$whl  = "$pkg\wheel\onecrew-2.2.0.dev8-py3-none-any.whl"
Get-FileHash -Algorithm SHA256 $whl
& $py -m venv $venv
& "$venv\Scripts\python.exe" -m pip install --no-index --no-build-isolation $whl
$env:PYTHONUTF8 = "1"
& "$venv\Scripts\onecrew.exe" --help
```

Line `$env:PYTHONUTF8 = "1"` is only needed for wheel dev8/dev9 built: console scripts have not pressed UTF-8, so printing in Vietnamese via cp1252 will error `UnicodeEncodeError` (fixed at turn 10 in source code, `onecrew/console.py`; wheel built from this branch does not need that line). `Get-FileHash` must output `C3692AA11D71D6E8…` (compared to Wheel sha256 line in section 1).

Short test script on the DATABASE window (no touch `state-v2-real`): verifier of the self-created venv package, install wheel, run a root code (propose → approve → `verdict run` → `plan present`) on the temporary git project + DATABASE window, check every module loaded from venv, and rehearse rollback/roll-forward on the DATABASE SAO window; run from any empty directory, no PYTHONPATH:

```powershell
$py  = "C:\Users\NUC\AppData\Local\Programs\Python\Python313\python.exe"
$pkg = "D:\OneCrewRuns\wf-handover-4b1b7b1"
Set-Location "D:\OneCrewRuns\wf v"
& $py -I "$pkg\verify\verify_package.py" $pkg "D:\OneCrewRuns\wf v\thu-cua-anh"
```

(working directory `thu-cua-anh` must be NEW, does not exist). Continue to root the old on the copy of the window:

```powershell
& $py -I "$pkg\verify\legacy_continuation.py" $pkg "D:\OneCrewRuns\wf v\lc-cua-anh"
```
 Tonight's results for these two commands: item 1 (Packet check line from artifact) and `D:\OneCrewRuns\wf v\4b1b7b1\`.

<a id="3-finding-đã-khép-đêm-nay-lượt-7--8"></a>

## 3. Finding closed tonight (7+8)

| Finding | Fix | Negative control red before → green |
|---|---|---|
| P1. The bundle handover gate accepted an invalid result (`decision=pass`, `T54.1=False`). Removing the conditions also produced a pass. | The writer and gate now share one rule in `release_check.judge_verdict`. Identity is always checked, and the reason names every failing check. | All 61 cases that had reported `'pass' != 'refused'` now pass. |
| Test p90 false error (directory name `tmp90_…`) | estimated volume check + masked page identifier; true statement still captured | log gate 734acdc → green, identifier containing p90 reached |
| P2. Layer 1 used inconsistent job populations for J3 (1/9). | The numerator, denominator, and computed_from now use one set of jobs. The checker recomputes the metric from the per-job cells. | The test that reported `(1, 9, 0.111) != (0, 9, 0.0)` now passes. |
| T35c E29. The link between a SKIP and its finding had no record. | `findings.link_skip` writes decision.recorded in one transaction. `skip_view` exposes the link, and the measurement returns both IDs. | The test that reported `no attribute link_skip` now passes. |
| Q5/Q8/Q10 authority (Codex, 23:44) | Q5 non-delivery creates U3, a hold, and a card, without repair. Q8 applies a safe hold and U3. Q10 records proposal-only evidence. | The test that reported `LedgerError not raised` now passes. |
| T40c E30, contract decision before and after | The RP bundle records six cells, the source of each pin and the before/after hashes. T54.5 compares them. | Five initial failures (`'pass' != 'refused'`) subsequently passed. |
| Engine race. Two executor bodies ran for one attempt (gate 73be6ee). | `step` no longer dispatches an attempt that it did not admit. | The test that reported `['A','B'] != ['A']` now passes. |
| New code could not read DUPk. | The old anchor now reads the file for the correct project. | The test that reported `revision 1 does not match the recorded hash` now passes. |
| Card hold lacks evidence/limit; missing HD-05 Q5/Q8/Q10; RP cell lacks reason; hash hook not phase-aligned | branch D | each red case → green |
| T49d E5/E16 | `rollback_cli` exit code + rollback report + check | — (new) |

File details:line, test, red letters: `docs/wf/TAKEOVER-CLAUDE-2026-10-24.md` §11–§13 and `docs/wf/r7-*-notes.md`, `docs/wf/r8-*-notes.md`.

## 4. 92 task

Table 92 tasks on commit `4b1b7b1` (`docs/wf/audit/AUDIT-92.md`, a source: registry + overrides): **Done 62 · Partial 26 · Blocked 4**.

| Team | Done | Partial | Blocked | The rest because |
|---|---|---|---|---|
| Feature (60) | 59 | 1 | 0 | W06: T37 E3/E6 pending O4 decision (outside) |
| Checker WK (17) | 3 | 14 | 0 | each WK lists T54x in DoD → waits for bundle on artifact (release - evidence); WK01 adds T33b (true verb), WK04a T37 (O4), WK05a T28 E1 (hand - run proof), WKP T40b (W45) |
| Release W40-Rnn (11) | 0 | 11 | 0 | CG-Rnn gate requires acceptance complete + independent review record (Codex) — external |
| Real provider (1) | 0 | 0 | 1 | W45: the Codex CLI was not installed. The pin came from the program kit because the contract had not been approved. |
| Pilot/ commissioning (3) | 0 | 0 | 3 | W38b/c/d: real pilot, tested U3/U4 |

Classification of causes for the remaining 30 lines (`audit-92.json`, after 10th pass review): **A missing code: 0 · B connection path not established: 0 · C missing local test/evidence: 5 lines** (WK05a: T28 E1 has only manual run evidence 114/114 pre/post split, not yet a check gate; WKP and W40-RP: no W45 matrix comparison for current wheel; WK04a, WKPL: pilot/O4 evidence part has conditions outside) · **D old status: 0 in remaining 30 lines** (10th pass updated old notes for 31 lines: 7 lines Done (W32a, W33b, W07, W08, W09, W17, W18) and 24 lines WK/W40 where bundle ran but notes still said "run bundle"; details `docs/wf/r10-c-notes.md`) · **E external conditions: 30 lines** (independent review, acceptance, first delivery, O4, W45 paid/codex CLI, real pilot, real acceptance verb). Bundle T54 on artifact `4b1b7b1` already exists for all 11 releases (10 pass, RP refused T54.5), so T54a–k remain partial due to missing independent review + first delivery, not due to lack of measurement. Partial: WK01, W40-R01, WK02, W40-R02, WK03, W40-R03, WK04a, WK04b, W06, W40-R04, WK05a, WK05b, W40-R05, WK06, W40-R06, WK07, W40-R07, WK08, W40-R08, WKP, W40-RP, WKX1, W40-RX1, WKX2, W40-RX2, WKPL. Blocked: W45, W38b, W38c, W38d.

Differentiation: Done task ≠ acceptance complete ≠ gate pass ≠ package verified ≠ pilot/owner acceptance Registry acceptance: 74 complete / 14 partial / 10 blocked (before night: 55/33/10). 14 partial = 11 T54a–k (measured by bundle on artifact, outside gate), T33b (true acceptanceverb), T37 (O4), T28 (E1 hand-run proof 114/114 before–after split). 10 blocked = T40b (W45 outside) + 9 case PL (true pilot).

<a id="4b-bài-thử-sdk-onecrew-dev8-sổ-thật-state-v2-real"></a>

## 4b. SDK trial on OneCrew dev8 using the live `state-v2-real` ledger

| Item | Value |
|---|---|
| Runtime | venv `D:\OneCrewRuns\sdk-trial\venv dev8` installs from wheel `c3692aa…` (same bytes as package); only v2 group (`plan/engine/...`) — group `job` v1 is not in the installation (`owned` is not in wheel) so contract v1 `job --mode work` is not usable from artifact; uses generic workflow v2 |
| Plan 1 | `sdk-trial-vn-sign-sdk-20261026` — TASK-c7ebc86471a2438caa4590b8cbf0d9f5, 1 sha `ea675cb6…`, **proposed** (lint clean, `--workflow`); project clone clean `D:\OneCrewRuns\sdk-trial\vn-sign-sdk` @ bef6476 |
| Plan 2 | `sdk-trial-vn-sign-sample-20261026` — TASK-2197a8c7fd194096bf9b541f57337cce, 1 sha `b1b8bb8b…`, **proposed**; clean clone `…\vn-sign-sample` @ 9344983 |
| Provider/model | worker `claude` (default preference codex/gpt-6-luna but codex CLI not installed — not added), reviewer M2 (model review pinned in plan), M1 verifier command (checks that two reports have all entries and that all file:lines exist) |
| Updated Repo | no local repo: signsdk dirty + 10 stash + divergence 105/165; vn-sign-sample conflict UU/UD; vn-sign-sdk remote force-push → use clone checkout for both remotes; local remains the same |
| hms_signature_sign | clue survey: not in tracked/history file; variant only in snapshot IDE not tracked — plan requires OneCrew to find variant and report range, no speculation |
| Real status | **not running**: waiting for your verb approve (section 6); runner engine does not resume after chat ends (needs `engine step` or OneCrew host) |
| Checkpoint | plan JSON: `D:\OneCrewRuns\sdk-trial\plan-*.json`; backup v1 contract (validate OK, not submitted from artifact): `contract-*.json`; survey: `<clone>/docs/onecrew-review/SURVEY-DAU-MOI.md` |

<a id="5-giới-hạn-thực-tế-và-điều-kiện-ngoài"></a>

## 5. Actual limits and conditions beyond

- W45: The only real provider matrix running is wheel 6366137 (running 25/10 02:22Z; 4/6 usable, codex missing CLI; previous same result in ceb46c6); NO matrix or comparison for wheel dev8 (4b1b7b1) nor dev9 (da96db8); not rerun because it is a permissions - side paid provider → "need to check" state in bundle RP.
- Real pilot PL-A/PL-B, T14c, acceptance U3/U4: not available; local tool (generator, checker, link SKIP) checked on fixture synthetic.
- Gate `ae8a67f` stopped 23:47 (interrupted/partial, 137/266) — just proof of regression of that snapshot.
- Windows MAX_PATH: use short working directory when checking packages.
- First bundle run on 4b1b7b1: R05 and R07 refused `INPUTS(bootstrap): live state or monitor changed` because a different OneCrew task (`ux-review-3`, TASK-4dfecc…, cwd `D:\OneCrewRuns\cts-port\app\flutter_vimes`, different version) wrote a verdict to the real ledger at 03:38–03:44 while the two bundles measured "unchanged real ledger" — not a product defect; re-run those two bundles on the same wheel gate (results in section 1). The real ledger was not touched by this version.

<a id="6-quyết-định-thực-sự-cần-anh"></a>

## 6. Decisions requiring the owner

1. **Approve two SDK test plans** (owner verb, run from brother's terminal, not in AI session). Each plan: version 1, sha recorded in `plan present`. Commands (PowerShell/cmd, one line per command):

```powershell
$env:PYTHONUTF8 = "1"
& "D:\OneCrewRuns\sdk-trial\venv dev8\Scripts\onecrew.exe" --project "D:\OneCrewRuns\sdk-trial\vn-sign-sdk" --state-root "D:\TamNT\Workspace\11.OneCrew\state-v2-real" plan approve sdk-trial-vn-sign-sdk-20261026 --revision 1 --by owner --reference "chat Claude Code 26/10: duyệt bài thử SDK"
```

```powershell
$env:PYTHONUTF8 = "1"
& "D:\OneCrewRuns\sdk-trial\venv dev8\Scripts\onecrew.exe" --project "D:\OneCrewRuns\sdk-trial\vn-sign-sample" --state-root "D:\TamNT\Workspace\11.OneCrew\state-v2-real" plan approve sdk-trial-vn-sign-sample-20261026 --revision 1 --by owner --reference "chat Claude Code 26/10: duyệt bài thử SDK"
```

   Then instruct me (or have you type) `… engine step sdk-trial-vn-sign-sdk-20261026` repeatedly until the milestone is reached; worker provider `claude` (codex CLI not available on the machine), reviewer is the model review pinned in the plan. If you wish to change the source (review the local dirty version instead of a clean clone), do not approve and specify clearly.
2. **O4 (T37)**: step 3 only runs when you answer 'yes' — no reply, W06/T37 keeps partial.
3. **W45**: install codex CLI + rerun two codex cells and matrix on wheel dev8 (paid provider) — or accept "retest required" for this test.
4. **Q5/Q8/Q10 on root not authorized**: fixed by authority rule (U3 + hold + card, not repair); Codex has run 23 tests passed. No further decision needed, just know the new behavior.
5. **cp1252 console defect fixed in source in round 10, still present in the installed dev8/dev9 wheels.** The Windows `onecrew` console script crashed under cp1252 when printing Vietnamese (`--help` with `ONECREW_LANG=vi`, or `plan lint`) without `PYTHONUTF8=1`. The new `onecrew.console:main` entry point sets stdout and stderr to UTF-8 (`errors=replace`). See `tests.test_wf_r10_console_utf8`. For the installed dev8/dev9 wheels, set `$env:PYTHONUTF8 = "1"` in PowerShell, as in the commands above.

<a id="7-không-ghi"></a>

## 7. No record

Codex reviewed, you've got it, release delivered, W45 6/6 on the new wheel, real pilot: not yet.
