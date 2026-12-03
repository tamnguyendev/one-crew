<a id="round-11--khép-phần-local-theo-review-codex-2610-lượt-11-đêm-2627102026"></a>

# Round 11 — local fixes following Codex’s 26 October review, overnight 26–27 October 2026

Authorization: owner, chat Claude Code 26/10/2026 ~19:40, paste verbatim round 11 instruction ("I authorize you to split tasks, choose fixes, run appropriate agents, add tests, handle errors, commit locally, and build/verify packages within the scope below. Do not ask me to approve each file, task, test, or commit."). One-time exception: minimal fix to Codex management docs + verification kit docs for three K-OWNER warnings and broken links. All technical decisions per authorization, not direct signature. Input: dev11 snapshot `73d6c77`, report `b0c1fe0`, package `D:\OneCrewRuns\wf-handover-73d6c77`. Scope 2.2; do not pull features 2.3–2.7.

<a id="tách-việc"></a>

## Separate jobs
| Agent | Model | Finding | File |
|---|---|---|---|
| V | Opus | A (guard output blocks delete/empty files) + B (references do not extend M1) | onecrew/common_verification.py, onecrew/v2/verifiers/output_refs.py, docs/wf/audit/tools/reverify_nodes.py, tests/test_wf_r11_output_guard.py, tests/test_wf_r11_output_refs.py, tests/test_wf_r10_output_refs.py |
| C | Opus | C (D8 check deadline by node done) | onecrew/v2/internal_plan.py, tests/test_wf_r11_d8_deadline.py |
| D | Sonnet | D (package deviation snapshot, provenance wheel front, bundle refused missing, mix identifier, 60fdf15) | docs/wf/audit/tools/{build_package,run_bundles}.py, wfkit/package_check.py, tests/test_wf_package_check.py, tests/test_wf_package_verifier_shipped.py, tests/test_wf_r11_build_package.py |
| E | Sonnet | E (anchor failure 00:469; K-OWNER misleading ROADMAP:46/:345, HANDOFF:46) | outside checkout: workflow-chung/00-THIET-KE...:469, 06-TRUY-VET... §7 (self-checking block); in checkout: wfkit/u1/U1-20261027-DOCCHECK-OWNERNEG.json |
| Point of contact | Fable | integration, registry (R05 check.r11_output_guard_refs, R04 check.r11_d8_deadline, PL check.r11_build_package), U1 R11-1..3, dev12, snapshot, gate, checkback 55 artifacts, bundles, audit, package, verify/legacy, report | — |

<a id="bảng-lỗi--tái-hiện--đỏ-trước--sửa--xanh-sau"></a>

## Error table → reproduce → red first → fix → green later
| # | Reproduction | Test failed before the fix | Edit | Passed after the fix |
|---|---|---|---|---|
| A | Worker deleted `a.txt` in permissions → "declared output missing or empty"; intentional empty file also fails; manifest deleted file outside permissions (compressed API) again PASS | `tests.test_wf_r11_output_guard` 11 test: 9 fail + 1 error (test_a, b, c, d KeyError, e–i, k) | `common_verification.required_outputs/output_expectations/output_check`: `write` = permissions; output REQUIRED = write path stated verbatim in `output` of node/contract; declared content (including "") must match (git hash-object), `null` = must be absent; out of permissions vs parent snapshot → fail | 11/11 via engine.step + artifact API + real engine.verify |
| B | Report contains `Dockerfile:999999`, tree without → 0 reference, PASS | `tests.test_wf_r11_output_refs`: 11 fail + 1 error; `test_h_report_citing_a_missing_dockerfile_fails_m1` 'pass' != 'fail' | `output_refs._CANDIDATE` (optional extension), `_one` subfamily, `check.promoted()`: non-dotted token as reference when it is a file in the tree / generic name (Dockerfile, Makefile, LICENSE...) / has `/` anchor to the top directory / same basename file in the tree (offender); remaining → `ignored` (count separately, no offender); control URL, host:port, 12:30, 16:9, image tag, C:\, prose | Green; Smoke sample 15/21 remains unchanged. Counting references to each node using the old baseline. |
| C | A/B verified cap 600 s, I cap 30 s, root 100 s → revise I rejected | `tests.test_wf_r11_d8_deadline` 7 run, 1 fail + 2 error (repro, b2, d) | `internal_plan._beyond_deadline(nodes, counted, remaining)` use `_to_come` file, check both at decision and in publish transaction (counting must be identical, deviation → rejection); no deadline/refund/reset | 8/8; regression d8/d6/d7/engine/root_budget/w20/parallel/kn + 6 other modules green |
| D1 | Package 73d6c77: audit-92 pins abb570a | `test_audit_of_another_commit_is_refused_before_anything_is_written` | `build_package.check_one_build` + `--audit`; reject before writing | test package refused correctly; consistent package has tasks_92_commit=73d6c77 |
| D2 | hardcode `d3120c6` for front wheel | `PreviousWheelProvenanceTests` | `previous_provenance`: `--previous-evidence` → sidecar → manifest previous package → METADATA; sha/version deviation → reject | previous_wheel = dev8, commit 4b1b7b1..., source "previous package manifest.json" |
| D3 | RP refused not in package | `RunBundlesKeepsRefusalTests`, `BundlesKeepEveryResultTests` | `run_bundles.keep_result` writes `bundle-result.json`; manifest 11 entry has decision/produced/reason | 11 bundles in manifest |
| D4 | bundle/receipt/snapshot commit or other wheel | `ConsistencyTests`, `PackageIdentityStepTests` (8) | builder rejects; `package_check.identity_problems` in `package_scope` → judge rejects mixer package | old package 73d6c77 rejected (3 reasons), test package r11check pass |
| D5 | 60fdf15 two branches | `PreviousWheelIsWhatItClaimsTests` (real dev3 wheel, real dev8, renamed dev8, def version) | branch selected by METADATA of wheel pin + version declared; deflection → rejected | Passed |
| E | anchor `#2-hiện-trạng…` no longer exists; K-OWNER reports 3 negative sentences | self-check: PROBLEMS 4; CX-OWNER9 (near-miss) FILTER at first run | 00:469 → `#2-baseline-lịch-sử-2210-và-giới-hạn-xác-minh`; `k_owner` remove narrow negative statements `không (hỏi|thêm|cần) … (duyệt|nghiệm thu)`; add `commit`; narrow whitelist `duyệt một lần(?! … | mà)`; 3 new controls + 5 new contradictions | PROBLEMS 0; 155/155 counter -, 18/18 control; pin `doc:wf-doc-check` a2ef6c0a... → 482bf8a3... via U1 |

<a id="ghi-chú-trung-thực"></a>

## Honest Notes
- legacy_continuation dev11 has **15** steps (previous R10 report recorded 16 — fixed).
- W45: permissions in session ("for running W45", "for re-running W45 on wheel 6366137") attached to wheel 6366137; not running paid matrix on new wheel → RP hold Partial/Blocked, write decision to owner.
- Packages `wf-handover-73d6c77` and older packages DO NOT pass the new identity step (audit miscommit) — as designed; the handover package is a new package from snapshot dev12.
- The remaining risks (from the agent): The required output can only be identified when the output path appears directly in the output node/contract. References without extension cannot be linked to the tree structure. `ignored` It doesn’t fail at all. It’s in the whitelist. K-OWNER Old `không (…|cần|phải) … duyệt` It remains loose (no further tightening is needed); U1 R10-2/R10-8 It was reported by KitGuard that there is a shortage. `old_sha256` When verifying in a dirty gate… 73d6c77 It still maintains a kitguard level. Check it again at gate dev12.

## Gate 1750c8d (dev12, 26/10 22:25 – 27/10 00:0x)
`%TEMP%\wf-snapshot-gate-20261027-1750c8d`, log `D:\OneCrewRuns\wf-dev-logs\snapshot-gate-1750c8d.txt`, wheel sha256 `6b49aaf6e3b3fde41f98d1b39a8903e7081141eee6f0500998554e78d4fb14d9`: 275 check (272 + 3 R11), **274 pass, 1 red** `R01/check.release_bootstrap`; 2,265 test pass, 0 skip; snapshot intact; **document-selfcheck 0 problem** (finding E closed on the real gate); acceptance partial 14 / blocked 10. Red check: `test_build_package_no_longer_hard_codes_the_inputs_sentence` finds literal string `inputs_sentence(bundles)` in build_package.py, while agent D renames variable to `produced_results` (sentence INPUTS from the bundle created — correct behavior). Criteria by form, not by behavior (lesson G1 repeated). Fixed test receiving both variable names (not by behavior), U1-20261027-R11-4-1, version 2.2.0.dev13, snapshot **`572fd18`**; gate rerun from 00:1x. dev12 package is not built (gate with red check).

<a id="gate-572fd18-dev13--gói--kết-quả-cuối-2710-00460330"></a>

## Gate 572fd18 (dev13) + package — end result (27/10 00:46–03:30)
Gate `%TEMP%\wf-snapshot-gate-20261027-572fd18`, wheel sha256 `b6c61aa4f932ea1aaed8312ffe79a711d04bebd23ee581eeb4f8f3d2b4d7a838`: **275/275 check passed**, 2,265 test pass, 0 skip, document-selfcheck pass, intact; `refused` only because acceptance partial 14 / blocked 10. Bundles 10/11 pass once (RP refused missing W45, keep in index+package). audit_merge 572fd18: 62/26/4, 0 changed. Package `D:\OneCrewRuns\wf-handover-572fd18` (647 files; previous wheel dev8 with provenance from manifest dev8). verify_package 26/26 PASS, legacy_continuation 15/15 PASS from verifier in package (`D:\OneCrewRuns\wf v\572fd18`). Cross check SHA256SUMS/manifest/audit/gate/bundle/verifier: matches all. PowerShell test installed 10/10 as expected (`D:\OneCrewRuns\ps-check 572fd18`). Report: `BAO-CAO-SANG-2026-10-27.vi.md`.
