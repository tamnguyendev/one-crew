<a id="round-13--review-codex-trên-f71ba51-2-p1--1-p2-27102026-hướng-tới-beta-22"></a>

# Round 13 — Codex review of f71ba51 ahead of the 2.2 beta (two P1s and one P2), 27 October 2026

Authorization: The owner of the project, Claude Code 27/10/2026~15:45, gives full authority to the person who carries out the tasks described in step 13. This means that the person can decide how to fix errors, split agents, run tests, and handle any errors that arise within the scope of the project. There is no need to ask for my approval for each task. It’s not necessary to stop at just fixing the documentation or only running the known test cases that have turned green. The technical decisions are made based on this authorization, not through direct signatures. Baseline: Snapshot `f71ba51` (2.2.0.dev14), report `ff6f9f6`, package `D:\OneCrewRuns\wf-handover-f71ba51` (unchanged). HEAD at the beginning = ff6f9f6, clean tree. Scope: Fixing errors + checking deliverables; no features, no monitor/dogfooding, no changes to the roadmap. Keep the R12 policy: “HEAD changes during execution → rejected” (no further questions).

<a id="bất-biến-ghi-trước-khi-sửa"></a>

## Invariants (record before edit)
1. A single baseline, validated by the engine for runtime: the source tree that the engine captures when the node starts (commit HEAD observed + the working tree contents captured, including uncommitted changes, new files, deleted files) plus a valid inheritance from producer/attempt written. Candidates cannot manually select the baseline via parent chain; HEAD, the current working tree and producer are NOT "selectable" files so the old contents are replaced by the contents to be kept.
2. Out of permissions = different baseline: revert user's uncommitted changes, revive deleted files, lose new files in the baseline, replace producer with old content → fail. Keep the baseline out of permissions → pass.
3. Unable to authenticate → stale/unverifiable, keep candidate, do not silently select another baseline.
4. References to real paths in the tree are always checked, regardless of whether the name has a heuristic of the prose (`.1password:999999`, `.v1.2:999999` when the file exists → unresolvable). The string is obviously reference but unresolvable → fail, no "nothing to check". URL/host:port/time/ratio/version/image tag/proposals control is still not captured. As a general rule, no name whitelist.
5. The bundle proof string must be consistent by role: receipt current vs current (commit + wheel), receipt rollback/old vs. true old pin; required receipt missing/missing/false commit/sai wheel/sai hash reference → reject; applied both before build and in bundled verifier; bundle refused/blocked and valid historical proofs are kept. Checksum ≠ content consistency.
6. No old receipt/package correction, no old gate certifying new version, no lowering oracle/coverage to green, test registration no skip, no two gates simultaneously, no stopping the process of other things.
7. No push/tag/publish, no real log, no reset/gia root limit, no manual pilot/experiment thu/Codex review.

<a id="bảng-finding--tái-hiện--mong-đợi--test-đỏ-trước--bằng-chứng-sau"></a>

## Table finding → re-enactment → expectation → red test first → proof later
| # | Finding | Reproduction | Expected | Failed before the fix | After |
|---|---|---|---|---|---|
| P1-S | The candidate has made changes that haven’t been committed outside of the specified scope. Still, it’s possible to pass it (`_source_values` considers HEAD ∪ working tree as a valid baseline; the check `outside` is done at ~210). | node only fixes a.txt; b.txt working = "USER UNCOMMITTED CONTENT", HEAD = "keep me"; candidate returns b.txt to "keep me" → pass, outside_scope=[] | fail "changed outside the write scope: b.txt"; keep uncommitted change → pass; no retrieval of deleted/lost new file; producer true artifact/generation → pass, old/producer content invalid → fail; resume/integration valid still running; R12 counter-proof (parent intermediate, chain corrupted, HEAD changed) still pass | `tests.test_wf_r13_source_baseline` 17 test, 14 fail on ff6f9f6 (s1 ('pass','pass') != ('fail','fail'); s1b drop; s3 ×2; s3c; s4b; s4c; s5; s6; s6b; s7; s7b "node.started records the engine source capture"; s8 OUT_RULE constant) | `engine._source_capture` (capture read+write scope equals `Snapshots.capture` as soon as attempt is received → `node.started.source`, `source_error`), `common_executor.prepare` build on that capture, `common_verification._engine_source` (missing/missing/other capture/project/other HEAD → unverifiable, keep candidate), remove `_source_values`, baseline = capture + producer write current, compared to candidate Git tree (including path not in manifest), `OUT_RULE` r13. Green 17/17; 32 modules regression OK (Python 3.13). Risk: compared at Git tree level so difference only CRLF not seen; other executor NativeExecutor self capture can be stale; old root not `source` → unverifiable, receipt R12 not reused |
| P1-H | Dotfiles that do not match heuristic are ignored even in tree (`_one` 156–158: `.1password`, `.v1.2` → return []) | `.1password`, `.v1.2` exist 1 line; report lead `:999999` → pass, total=0, ignored=0 | reference to real file in tree always checked → unresolvable → fail; valid line → resolved; path does not exist as a rule; control keeps | `tests.test_wf_r13_output_refs_tree_names` 14 test, 14 fail (test_b ('pass',0,0,0,0) != ('fail',2,0,2,0); test_j CandidateChecker 'pass' != 'fail') | `_one` keep weak tokens (`ref~`/`unverifiable~`) instead of dropping; `check.anchored()` decide on tree anchors (files in tree / basename / root directory are in the right path / basename file in the tree / directory hides lowercase); no anchor → dropping, no counting; docstring §R13. Green 14/14; r12_dotfiles 14, r11_refs 11, r10_refs 18 (test host:port changed to check by check(), U1 R13-R-1); 143 reports .md/.txt/.rst in repo unchanged counting. Residue: real file name `.5`/`1.2.3`/`example.com` will be considered citation (fail-closed); weak tokens without anchors are dropped without writing |
| P2-B | Subrecipient in `bundles/<R>/receipts/*.json` is not checked for identity (`package_check` ~219 only checks manifest/release-check/receipt gate) | Package copy: change `wheel_sha256` in `bundles/R01/receipts/events.json` → `f`×64, record SHA256SUMS → reasons=[] | refuse to name receipt; rollback receipt/old against old pin → pass when true; missing/missing/false hash reference → reject; consistency set → pass; apply both `check_one_build` and verifier in package | `tests.test_wf_r13_bundle_receipts` 33 (later 35) test: 100 fail + 2 error (`test_codex_case_events_wheel_changed_and_checksums_rewritten` reasons=[]) | `package_check.bundle_receipt_problems(bdir, rel, commit, wsha, produced, previous_wheel, baseline, label)` call from `identity_problems` (→ package_scope → verifier in package) and `build_package.check_one_build`; required set = bundle.json `checks` (installed/upgrade/events/rollback/notes, path+sha256) + all receipts referenced by hash (rollback old/forward, notes.real_checks, gate_history, comparison originals); role current ↔ manifest commit+wheel, previous ↔ artifacts.previous = first_release.baseline = release-check = manifest; missing/missing/false hash/no one declared/other release/other role/previous no one pinned → refuse to state file; produced:false keeps the same and pass. Green 35/35; package_check 38, r12_package_identity 33, package_verifier_shipped 11, package_oracle 23, legacy_continuation_tool 23, release_check 22; original f71ba51 and 572fd18 real package: reasons=[]; copy f71ba51 with ca Codex: rejected (hash skewed + wheel not current build), verifier in package rejected before creating venv. Behavior change: bundle produced without bundle.json → rejected; old package ≤ f71ba51 keeps old pin verifier until rebuild |

<a id="tách-việc-quyền-sở-hữu-file"></a>

## Split jobs (file ownership)
| Agent | Model | Task | File |
|---|---|---|---|
| V2 | Opus | P1-S | onecrew/common_verification.py; if baseline capture representation is needed: onecrew/snapshots.py, onecrew/v2/engine.py / common_executor.py (minimum, specify); tests/test_wf_r13_source_baseline.py; adjust tests/test_wf_r12_parent_chain.py only if old expectations conflict 1–2 invariant |
| R2 | Opus | P1-H | onecrew/v2/verifiers/output_refs.py; tests/test_wf_r13_output_refs_tree_names.py |
| D2 | Sonnet | P2-B | wfkit/package_check.py; docs/wf/audit/tools/build_package.py; docs/wf/audit/tools/verify_kit.py (if necessary); tests/test_wf_r13_bundle_receipts.py; tests/test_wf_r12_package_identity.py |
| Point of contact | Fable | backtrace 3 finding → task/testcase/check (table 92), count test by receipt vs private log, registry/U1/manifest, integration, snapshot dev15, gate, bundles, audit, package, verify/legacy, 3 backtraces on last wheel, PowerShell, report | registry, u1, pyproject, docs |

<a id="đếm-test-của-gate-f71ba51--hai-cách-không-trộn"></a>

## Count test of gate f71ba51 — two ways, no mixing
From the package copy (`gate/receipts`, `gate/runs`): 280 receipts, total `tests_run` by receipt = 2,368; but only 212 separate commands/logs (212 files `runs/*.log`, total line `Ran N` = 1,981): 68 receipts re-use the log of another check with the same command (29 modules appear in >1 check). So "2,368 test runs" is the total by receipt (one module can be counted multiple times), "1,981 test runs / 212 runs" is the actual number of independent runs. R13 reports both, and does not call the re-use log receipt a new run. (The gate directory in %TEMP% has been cleared; the package copy is the source.)

<a id="truy-ngược-ba-finding--task--testcase--check-điền-trạng-thái-sau-khi-tích-hợp"></a>

## Backtrace three finding → task / testcase / check (fill status after integration)
| Finding | Task 92 | Testcase/acceptance | Related Check Gate | Perspective at f71ba51 |
|---|---|---|---|---|
| P1-S | W02 (R04: contract for write rights, "plan ⊆ rights"; T16a E2 "actions outside classified rights", T17a) + W07 (R05: stale stating the correct change, T06) | T16a, T17a, T06 | R05 check.r12_output_contract_chain, check.r11_output_guard_refs, check.r10_output_refs | Done at f71ba51 is SAI with Codex proof: enforce write permission on candidate with holes (revert uncommitted content beyond acceptable permissions) → type A (missing/wrong code) at f71ba51; done again on dev15 only when check pass |
| P1-H | W22 (RX1: adapters for output control — source/structure/link; T14a, T23) | T14a, T23 | R05 check.r12_output_refs_dotfiles, check.r11_output_guard_refs | Done at f71ba51 is SAI: reference to real file ignored in name → type A form at f71ba51 |
| P2-B | WK0 (R00: kit-guard/provenance, T38a/T39) + W40 (R00: packing and installation checker, T33a) + WKPL (PL: check.package_check) | T33a, T38a, T39 | PL check.package_check, check.r12_package_identity | Done at f71ba51 is SAI for bundle → type A proof string identity check at f71ba51 |

<a id="sự-cố-môi-trường-2710-1559"></a>

## Environmental incidents 27/10 15:59
Codex's Python 3.12 runtime (`C:/Users/NUC/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/`) lost its `Lib` directory (the cache directory was re-created at 15:59, not by this session; all calls to it died at startup with `ModuleNotFoundError: encodings`). From 16:20 every runtime (agent, regression, gate dev15, package) uses Python 3.13.15 as the official `C:/Users/NUC/AppData/Local/Programs/Python/Python313/python.exe` installer—the same interpreter that script PowerShell is trying to install and host OneCrew is using. Gate writes the python + sha path in decision.json so this difference is visible in receipt; gate f71ba51 (3.12.14) is not affected because it was done at 15:00. Startup death runs are not counted as a result.

<a id="lượt-13b--review-codex-trên-cây-r13-p2-chuỗi-tham-chiếu-mâu-thuẫn--kiểm-tương-thích-2710-1840"></a>

## Hit 13b — review Codex on tree R13 (P2 conflicting reference string + compatibility check), 27/10 ~18:40
Authorization: the owner pastes the 13b directive verbatim ("I authorize you to analyze, select solutions, modify code, add tests, assign tasks, commit local, and build/check packages. Do not ask me to approve each of these things."). Baseline: `5b1fd7a` (dev15), clean tree outside §10 SDK. Gate dev15 (start 17:36, 136/283 receipt) is stopped at 18:45 because the new snapshot must have its own gate and not run two gates simultaneously; directory `D:\OneCrewRuns\wf-gates\wf-snapshot-gate-20261027-5b1fd7a` remains as bad proof, not as a certificate.

<a id="bất-biến-bổ-sung-ghi-trước-khi-sửa"></a>

### Additional immutability (recorded before editing)
8. Each `{path, sha256}` reference is a separate clause: it is true if and only if the file bytes are equal to that sha. Two references to the same file with different shas cannot be true; the false must be named by location (`notes.json real_checks[i]`, `bundle.json gate_history[i]`, `comparison.items[i].original`, `checks.<x>`, `rollback.json forward_run/allowed.old_run`). It does not depend on the order of approval or the number of times the file is stated.
9. Uncheckable reference = rejected, not ignored (bundle produced): bad format, missing path/sha, sha not hex-64, pointing out of bundle.
10. Checksum (SHA256SUMS) only proves bytes; the proof string declared by bundle.json and the receipts themselves, must be consistent. Same function (`package_check.bundle_receipt_problems`) in the path before build and in the package verifier.
11. Bundle refused/blocked holds `bundle-result.json` and is not successfully presented; contradictions in its remaining receipt are still stated.
12. Compatibility: data created by pre-R13 builds (ledger, attempt, artifact, uncommitted changes) is preserved and readable; old evidence lacking `node.started.source` is *unverifiable* and cannot be validated; continue valid work via new attempts using existing mechanisms; do not re-run or re-execute completed tasks; do not renew root or budget. Distinguish 4 levels: read ledger · hold artifact · continue work · continue original attempt.

<a id="bảng-finding--tái-hiện--mong-đợi--đỏ-trước--sau"></a>

### Table finding → replay → expectation → red before → after
| # | Finding | Reproduction | Expected | Failed before the fix | After |
|---|---|---|---|---|---|
| P2-C | `bundle_receipt_problems.load()` remembers results by path (`if path in bodies: return`): second reference to same file with different sha is never compared to bytes; `real_checks` wrong format is silenced by `continue` | A copy of the package f71ba51: `notes.real_checks=[{events.json, 'a'×64}]`. Notes are recorded in bundle.json. SHA256SUMS is also recorded. → Verifier in the package `reasons=[]`. Variant `gate_history[0]` also gets through (`D:\OneCrewRuns\wf v\f71ba51\cx-r13b-1851\cx-r13b.json`). | refused stating wrong reference location; consistent iterated references still valid; external history `receipts/` only checks hash+read; refused bundle remains the same; same result before build and in bundle | `tests.test_wf_r13_bundle_receipts` +13 test (3 classes `ContradictoryReference*`): **22 fail** on 5b1fd7a (log `D:\OneCrewRuns\wf-dev-logs\r13b-p2-red.txt`); 3 valid green controls available | `load()` hash file once, compare all references to bytes (state `where`); `real_checks` bad format/out of bundle → rejected (produced). Module 48/48 green (`r13b-p2-green.txt`); real package counter-proof: old verifier PASS ×2 bad case, new code REFUSED ×2, counter-proof PASS ×2 |
| Compatible | risk, not error | agent C: dev9 data (`state-sdk-trial`) + new root created with wheel dev14 with dummy executor, check with code dev15/dev16 | 4 levels (e) have their own evidence; regression if available → file:line | — | xem `docs/wf/r13b-compat.md` |

<a id="tách-việc"></a>

### Separate jobs
| Ai | Model | Task | File |
|---|---|---|---|
| Point of contact | Fable | P2-C: red test → fix `load()` → real package proof → last harness wheel (+P2-C/P2-D) → registry/U1/refreeze → dev16 → gate → package | wfkit/package_check.py; tests/test_wf_r13_bundle_receipts.py; registry; u1; pyproject; docs |
| C | Opus | Check pre-R13 root/ledger compatibility (read code only; data snapshot; report regression, do not fix runtime) | docs/wf/r13b-compat.md; tests/test_wf_r13b_compat.py (if exists); D:\OneCrewRuns\wf-dev-tools\compat\; D:\OneCrewRuns\wf v\compat-r13b\ |

<a id="kết-quả-cuối-lượt-13b-dev16-b71cea4"></a>

### End result 13b (dev16 `b71cea4`)
- Gate `D:\OneCrewRuns\wf-gates\wf-snapshot-gate-20261027-b71cea4` (19:08–21:28, Python 3.13.15): 284/284 check passed, 0 skip; 2,452 test pass by receipt, 216 private runs / 2,065 test (= 2,065 test id); document-selfcheck pass; refused because acceptance partial 13 / blocked 10.
- Bundles `D:\OneCrewRuns\wf-gates\wf-bundles-b71cea4`: 10/11 (RP refused, W45).
- 92 tasks: Done 62 · Partial 26 · Blocked 4.0 status change; 0 citation check missing receipt.
- Package `D:\OneCrewRuns\wf-handover-b71cea4` (665 files, wheel `300de300…a6a57781b`, previous dev14 f71ba51): verify 26/26, legacy 15/15, counter-compact last wheel 12/12 (P1-S, P1-H, P2-B, P2-C, P2-D, counter-compact), PowerShell 10/10, cross check 665/665 SHA256SUMS + 284/284 receipt + 10/10 bundle match commit+wheel, `package_scope` in package reasons=[].
- Drill compatible on wheel dev16 (pre-R13 data re-created 21:45): 4/4 duplicate result set running from checkout, data remains the same (`D:\OneCrewRuns\wf v\compat-r13b-wheel-b71cea4\results-wheel\`).
- Report: `docs/wf/BAO-CAO-R13-2026-10-27.vi.md`.

<a id="đính-chính-2810-review-codex-trên-dev16-và-lượt-13c"></a>

### Maintenance 28/10 (review Codex on dev16) and turn 13c
- The “12/12 on the final wheel” result used a checkout-dependent fixture. The harness extended `onecrew.__path__` to the checkout. The seven runtime modules under test came from the wheel, while eleven support modules and `tests/` came from the checkout. The independent checks were `verify_package` and `legacy_continuation`, run from the package.
- "4/4 duplicate" is four duplicate drills, not four interchangeable: A handoff is rejected, B interchangeable after re-issue integration, X and dev9 expire blocked (`docs/wf/r13b-compat.md` §0).
- P2-C not closed for wrong container type: `notes.real_checks` is object/null, branch ignored and dev16 package verifier still passed. Fixed in dev17 `b522c24`; report `docs/wf/BAO-CAO-R13C-2026-10-28.vi.md`.
