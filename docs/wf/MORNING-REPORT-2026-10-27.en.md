<a id="báo-cáo-sáng-27102026--onecrew-workflow-chung-khép-phần-local-sau-review-codex-lượt-11"></a>

# Shared workflow program, 27 October 2026 morning report — local work completed following Codex review round 11

Single-line state: There is a test installed, CHECKED from artifact: package `D:\OneCrewRuns\wf-handover-572fd18` (2.2.0.dev13, commit `572fd18`, wheel sha256 `b6c61aa4…d7a838`). Gate 275/275 check passed (0 skip), manually checked documentation 0 issues, bundle 10/11 (RP wait for W45), verify 26/26 + legacy 15/15 in clean venv running with checkers located in the package, command PowerShell installed test 10/10 as expected. The year of finding A–E of Codex has corrected red-before/green-after and is confirmed on the final build itself (gate 572fd18 runs 3 new R11 checks). No final codex review, no pre-acceptance, no delivery; W45/pilot/acceptance is your job and Codex's.

Delegation: instruction for round 11 to paste 26/10 ~19:40 ("I delegate you to split tasks, choose fixes, run appropriate agents, add tests, handle errors, commit locally, and build/check packages… Do not ask me to approve every file, task, test, or commit."). No push/tag/publish, no overwriting the active environment, no writing to the real ledger, no changing the pin provider, no resetting budgets, no self-acceptance.

<a id="1-bản-bàn-giao"></a>

## 1. Handover note

| Item | Value |
|---|---|
| Commit snapshot | `572fd18` (branch `codex/wf-development`, worktree `D:\TamNT\Workspace\11.OneCrew\wf-codex`); fix R11 in `1750c8d`, fix literal test in `572fd18` |
| Version | 2.2.0.dev13 |
| Package | `D:\OneCrewRuns\wf-handover-572fd18` (647 files, `manifest.json` kind development-handover-package, `SHA256SUMS`, verifier 4 files in `verify/`); old package `wf-handover-73d6c77`, `-abb570a`, `-4b1b7b1` remained the same |
| Wheel sha256 | `b6c61aa4f932ea1aaed8312ffe79a711d04bebd23ee581eeb4f8f3d2b4d7a838` (`wheel/onecrew-2.2.0.dev13-py3-none-any.whl`); wheel previous version pin `wheel/previous/onecrew-2.2.0.dev8-py3-none-any.whl` sha `c3692aa1…`, commit `4b1b7b1`, provenance source = manifest.json of dev8 package (no handwriting) |
| Gate snapshot | `refused` by design because acceptance 14 partial / 10 blocked (pilot, real provider, acceptance); **performance check 275/275 receipt (272 old + 3 check R11), 0 red, 0 skip, 2,265 test pass, document-selfcheck pass (0 issue), snapshot intact** — `gate/decision.json`, run 27/10 00:46–02:4x (machine time) |
| Bundle T54 (11 release) | **10/11 pass once** (R01–R08, RX1, RX2: T54.1–T54.5 + INPUTS(bootstrap), same wheel `b6c61aa4…`); **RP refused** "needs --matrix: six provider cells must be real receipts (W45)" — included in packages at `bundles/RP/bundle-result.json` and in tables README (not hidden) |
| Verify the package from its artifact | **verify_package PASS 26/26 steps**, **legacy_continuation PASS 15/15 steps** (count from `steps` in report JSON), run `python -I` from `D:\OneCrewRuns\wf v\572fd18` with verifier copy in package, no PYTHONPATH, new venv, temporary ledger; report: `D:\OneCrewRuns\wf v\572fd18\vp\verification\verify-report.json`, `…/lc/verification/legacy-continuation-report.json`; log `D:\OneCrewRuns\wf-dev-logs\vp-572fd18.txt`, `lc-572fd18.txt` |
| Cross Checking in Package | 647/647 line SHA256SUMS matches, no extra file; wheel + wheel before matches sha; audit-92.json/AUDIT-92.md commit `572fd18`; gate decision/build.json commit + wheel matches; 275/275 bundle same commit; 10/10 bundle same commit + wheel; verifier `source_commit` = 572fd18, 4 files match hash manifest; README in bundle writes correctly 275/275, 62/26/4, 11 release / 10 bundle, RP refused |

<a id="2-năm-finding-của-codex--trạng-thái-trên-bản-dựng-cuối"></a>

## 2. Codex finding year — state on last build

| # | Finding | Files changed | Red first → blue after | On gate 572fd18 |
|---|---|---|---|---|
| A | Guard output does not block deleted/empty files | `common_verification.required_outputs/output_expectations/output_check`: write = permissions; required output = path stated verbatim in `output`; declared content (including "") must match, `null` = must be absent; extra permissions vs. parent snapshot → fail | `tests.test_wf_r11_output_guard` 11 test: 10 red → 11/11 (via engine.step + artifact API real) | R05/check.r11_output_guard_refs **pass** |
| B | `Dockerfile:999999` Pass M1 | `output_refs`: Optional extension. The token without a dot serves as a reference when the file is part of a tree structure, or when it has a generic name or a neo-tree name. In other cases, it’s represented by `ignored` (counting separately). | `tests.test_wf_r11_output_refs` 12 red → green; 55 artifacts. SDK Rechecked: 31/55 unchanged. The reference numbers for each node remain the same as in the baseline. | same check on, **pass** |
| C | D8 counts completed nodes | `internal_plan._beyond_deadline(nodes, counted, remaining)` on the set still to run; check at decision and in publish transaction, mismatch → reject; do not extend deadline | `tests.test_wf_r11_d8_deadline` 3 red → 8/8; regression d6/d7/d8/engine/root_budget green | R04/check.r11_d8_deadline **pass** |
| D | Package snapshot mismatch (audit abb570a, hardcode d3120c6, RP missing, mixed identities, 60fdf15) | `build_package.check_one_build` (+`--audit`, `--previous-evidence`) rejects audit/bundle/receipt/snapshot differing from commit or wheel; `previous_provenance` from evidence; `run_bundles.keep_result` writes bundle-result.json; `package_check.identity_problems` in judge; previous-wheel branch selected via METADATA + declared version | `tests.test_wf_r11_build_package`, `test_wf_package_check` (+PackageIdentityStepTests 8, PreviousWheelIsWhatItClaimsTests) red → green; old package 73d6c77 rejected by identity step (by design) | PL/check.r11_build_package **pass**; package 572fd18 passes its own identity step |
| E | Anchor broken 00:469; K-OWNER misreported ROADMAP:46/:345, HANDOFF:46 | Outside checkout (one-time exception granted): `00-THIET-KE…:469` → new anchor §2; self-check block in `06-TRUY-VET… §7`: remove narrow negative clause, add `commit`, narrow whitelist; +3 controls, +5 negative controls; pin `doc:wf-doc-check` switched to U1-20261027-DOCCHECK-OWNERNEG. ROADMAP/HANDOFF unchanged | PROBLEMS 4 → 0; 155/155 negative controls, 18/18 controls | **document-selfcheck pass** on gates 1750c8d and 572fd18 |

Arising in the night: gate dev12 `1750c8d` red 1/275 — `test_build_package_no_longer_hard_codes_the_inputs_sentence` finds literal string `inputs_sentence(bundles)` while agent D renames variable (correct behavior). Fix test get both names (not extended), U1-20261027-R11-4-1, dev13, gate rerun → 275/275. Old lesson repeated: criterion by behavior, not by form.

<a id="3-92-task-bảng-trong-gói-cùng-snapshot"></a>

## 3. 92 tasks (table in package, same snapshot)
`audit_merge.py 572fd18 <gate 572fd18> D:\OneCrewRuns\wf-handover-572fd18` → **Done 62 · Partial 26 · Blocked 4**, 0 status changed compared to 73d6c77 (R11 fixes errors in Done tasks, remains unchanged DoD). Classify 30 lines not yet Done by cause: **code missing: 0**; **external proof missing only (E): 25** (21 Partial + 4 Blocked — pilot, real provider, takeover, real delivery); **test/external proof missing (C+E): 5** (WK04a, WK05a, WKP, W40-RP, WKPL). Table: `docs/AUDIT-92.md` in the package (commit test `572fd18`).

<a id="4-bài-thử-sdk-sổ-riêng-không-gọi-model"></a>

## 4. SDK trial on a separate ledger without model calls
Check 55 artifacts using R11 checker: Sdk 16/34, sample 15/21 = 31/55, unchanged. Failed because: 21 clusters of filenames are missing, 3 clusters of paths cut between trees, 1 exceeds EOF, 1 "316-ish". Passed level: output 55/55 · reference 31/55 · integration KZ 0/2 · M2 0/55 · 7 large files (18 slice) not reviewed. Block: Two roots are overdue, no valid extension verb (guard D9); as directed do not create new roots, do not edit SQL/approval. Detail `docs/wf/SDK-TRIAL-2026-10-26.vi.md` §8, `D:\OneCrewRuns\sdk-trial\reverify-r11`.

<a id="5-w45--pilot--nghiệm-thu"></a>

## 5. W45 / pilot / acceptance
W45 does not run on new wheel: permissions in session mounted with wheel 6366137 (25/10), expensive claude cell → RP hold Partial/Blocked, bundle RP refused properly. Pilot and takeover do not write themselves.

<a id="6-lệnh-powershell-đã-chạy-thật-venv-riêng-donecrewrunsps-check-572fd18-không-chạm-sổ-thật"></a>

## 6. Command PowerShell is live (venv separately `D:\OneCrewRuns\ps-check 572fd18`, not live window)

| # | Command | Exit code |
|---|---|---|
| A1 | `Get-FileHash -Algorithm SHA256 $whl` → `B6C61AA4F932EA1A…`, contained in SHA256SUMS | 0 |
| A2 | `& $py -m venv "…\venv wf 572fd18"` (path with spaces) | 0 |
| A3 | `& "$venv\Scripts\python.exe" -m pip install --no-index --no-build-isolation $whl` | 0 |
| A4 | `& "$venv\Scripts\onecrew.exe" --help` (ONECREW_LANG=vi, DO NOT set PYTHONUTF8) | 0 |
| A5/A6 | `verify_package.py` / `legacy_continuation.py` no parameter → usage | 2 (by design) |
| A7/A8 | `… --self-check-only` → self-check-ok | 0 / 0 |
| B1 | `onecrew.exe --project … --state-root <tạm> plan --help` | 0 |
| B2 | `python -c "import onecrew; version"` from venv → 2.2.0.dev13 | 0 |

Block for you to paste (PowerShell 5.1; use full Python path because `python` bare can be stub Store):

```powershell
$py   = "C:\Users\NUC\AppData\Local\Programs\Python\Python313\python.exe"
$pkg  = "D:\OneCrewRuns\wf-handover-572fd18"
$venv = "D:\OneCrewRuns\venv wf 572fd18"
$whl  = "$pkg\wheel\onecrew-2.2.0.dev13-py3-none-any.whl"
Get-FileHash -Algorithm SHA256 $whl
& $py -m venv $venv
& "$venv\Scripts\python.exe" -m pip install --no-index --no-build-isolation $whl
& "$venv\Scripts\onecrew.exe" --help
```

Check the full package (long, create venv + temporary; working directory must be NEW):

```powershell
$py  = "C:\Users\NUC\AppData\Local\Programs\Python\Python313\python.exe"
$pkg = "D:\OneCrewRuns\wf-handover-572fd18"
Set-Location "D:\OneCrewRuns\wf v"
& $py -I "$pkg\verify\verify_package.py" $pkg "D:\OneCrewRuns\wf v\thu-cua-anh-572fd18"
& $py -I "$pkg\verify\legacy_continuation.py" $pkg "D:\OneCrewRuns\wf v\lc-cua-anh-572fd18"
```

<a id="7-quyết-định-cần-anh"></a>

## 7. Decided to need you.
1. Extension of two test roots SDK: approve verb owner-only design `plan extend-budget <root> --max-calls --deadline --reason` (write new budget.group, keep used/reserved, don't reset) — or remove two roots, create a new root after you approve the new contract. Without this, 24 clusters + KZ + M2 + 7 large files cannot run again.
2. **W45 on wheel dev13** (charged claude ~0,18 USD; codex CLI still not available → max 4/6): for running or keeping RP Partial.
3. **Codex review** version 572fd18 (R11+ 60fdf15 rechecked) and two codex management documents I have minimally corrected under the exception he gave (00:469, self-check block 06 §7; ROADMAP/HANDOFF remained unchanged).
4. Acceptance / delivery: not self - written; package is development.

Honest note: legacy_continuation has 15 steps (not 16); gate `refused` is by external acceptance (pilot/provider/takeover), not code error; W45, pilot, takeover has no real proof on this wheel.
