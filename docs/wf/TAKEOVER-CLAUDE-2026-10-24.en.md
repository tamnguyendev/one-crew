<a id="tiếp-quản-development-từ-codex--claude-24102026"></a>

# Claude’s development takeover from Codex, 24 October 2026

Branch `codex/wf-development`, worktree `D:\TamNT\Workspace\11.OneCrew\wf-codex`. Reception point: `f2cc7f44` plus the uncommitted parts of the Codex. The result is finalized as `2bfc223` (backup: `D:\OneCrewRuns\wf-codex-handoff-backup-20261024`). No reset, no overwriting of existing data. The actual ledger is intact, the worktree is different, and the running job isn’t affected. No pushing, no tagging, no publishing. No approve/accept in the actual ledger. No calling of the provider for fees.

Status (update 4, night of 24/10 ~22:45, "complete all development" turn): **all local work within the handed scope is done or explicitly marked as missing**; final code `ceb46c6`; final gate snapshot on `ceb46c6`: 195/195 implementation checks pass (item 8.5); handed package checked from artifact. Still Partial 5 verification kit tasks (missing tests/matrix, not external conditions — item 8.4) and Blocked 15 tasks requiring external conditions (real handover, real provider, pilot). No product acceptance yet; first Codex review (`9aca8be`) is complete, second review pending.

<a id="0-kết-quả-tóm-tắt-đọc-5-dòng"></a>

## 0. Summary result (5 lines)

- Task 92: **Completed 58 · Partially completed 30 · Blocked 4** at `bb177f0`. Today’s progress: 37 attempts, 51 attempts, 4 blocks. At noon, there were 57 attempts, 31 attempts, and 4 blocks before the 3 P1 tasks were completed and fixed. The groups involved are: feature 47/13/0; verification team 11/6/0; release team 0/11/0; actual provider 0/0/1; pilot/testing team 0/0/3.
- In this round, 20 tasks have been completed from the “Partial” state to the “Done” state. Each task has its own code, which is connected to the actual usage paths and new tests. There are 36 new tests, involving 15 files. Details can be found in section 2.
- Registry development: 19 new checks, 9 test cases added to `complete` (15 completed in total). The manifest is frozen at `0d296fe` (307 pins); the commit message was incorrectly recorded as 310.
- The last gate = gate SNAPSHOT on `bb177f0` (the working tree is completely separated; item 3/7): **Running**. The gates in the working tree (`b2cc754`, `eae44ce`, `0d296fe`) are now just labels for regression proofs; they no longer represent actual commit confirmations.
- What remains are actually: 11 tasks that need to be completed (requiring actual delivery of the documents in advance – E), W45/W38b-d (provider/pilot – E), and 14 features that are partially completed. Of these 7 features, they are either determined by the owner or by mutants/kits at the module level – see item 5.

<a id="1-commit-của-lượt-này-sau-5e1309f"></a>

## 1. Commit of this turn (after `5e1309f`)

| Commit | Content | Check |
|---|---|---|
| `b2cc754`, `eae44ce`, `a84b1fb`, `0bb3c95`, `c148057` | Round 1 (morning): NS_KINDS/`plan.closed`, U1 E8/PN, W05 (acceptance_diff, test_integrity). Guard reply: W03. W01/W13 for reconnaissance. | gate b2cc754 1 074/1 073; eae44ce see section 3 |
| `b225e5c` | W48a (Contextual data collected using codes), W50b (`--provider`, `issue evaluate`), W33a (`hold_views` + report), W37a (Reconciliation of runs with unclear results, `verdict release-run`), W21 (Finding from node engine; scope based on dependencies; repairing nodes that are not working), W26 (`engine review-optional`), W20 (Blocker with multiple attempts + costs; currently listed in the report); wheel +2 module W05 | 258 + 129 + 107 + 9 (installed) test, only r01_card E7 (flake hour, entry 5) |
| `c4cfede` | W14b (T04d), W15 (second review on A2), W23d (finding line with +artifact), W49b (lesson after root ends, file name before punctuation) | 34 test |
| `28f8fb0` | W32a (arising in excess of the right → 1 U2 + hold dependent), W30b (present/report stated owner's choice), W24 (test channel T43a) | 50 test |
| `602414f` | Registry: 18 checks, 9 case complete with matrix [E] | `development_gate list` |
| `0d296fe` | T08 E6 grep (W37b) + manifest development reclaim & refreeze (307 pin) | kitguard.verify via `layout()`: only 7 pin `registry` deviated before refreezing, no test file |
| `635c037` | Test 5 (T37/W06, T43c/W24b, T20 E5/W03 — not registered) + 92 task table + FEATURE-SCOPE | 3 module |
| `9aca8be` | Release notes 11 release, report (version 2), DEV-LOG, coverage, handoff — **codex milestone review** | — |
| `5f8d7b6` | P1 W05: test_integrity decorator/class/discovery/support, unproven → inconclusive | t19_counterexamples 5 + T19/T21 14 |
| `60658ec` | P1 W37a: reconciled(unknown) is hold, atom; complete from issued receipt; hold by revision | t08a_faults 5 + reconcile 4 + E6 2; regression verdict 11 module OK |
| `50820d6` | P1 W32a: CLI transmit nodes/still_running, check before write, hold error=error | t36b_cli 4 + 29 Neighbors |
| `bcc4d88` | P2: `development_gate snapshot --commit` (clean worktree, external source fingerprint, intact) | snapshot_gate 3 + kit 8 |
| `9107d61`, `165a190` | Registry +9 check (review + W03/W06/W24b + T08b(a) + T36a); manifest freezes (previous deviation: only snapshot registry + development_gate.py) | kitguard.verify qua layout() |
| `cafc5f2` | W37b point (a) real kill before dispatch → run exactly 1 time; W32b script T36a | 1 + 3 test, managed 15 OK |
| `10976ea`, `bb177f0` | §7 Report (5 finding), table 92 task at 165a190 | — |

<a id="2-chuyển-trạng-thái-có-bằng-chứng-partial--done-theo-loại-nguyên-nhân-của-bản-audit"></a>

## 2. Evidence-based state transfer (Partial → Done, according to the cause type of the audit)

| Task | Old type | Completed | Test / check |
|---|---|---|---|
| W48a | B | `authority.record` → context.entry `decision` (source = event decided, sterilized by topic); `engine.verify` pass → `task_done` (source = receipt) | test_wf_context_wiring (3); R02 check.context_wiring; T51a complete |
| W50b | B,C,E | `providers.vision()` capability declaration (no provider declares vision → image not opened, stating the reason); `issue localize --provider`; `issue evaluate --cases --oracle` | test_wf_issue_provider (4); R07; T53b complete |
| W33a | B,C | `managed_executor.hold_views` (hook: stop granting write permissions; managed: requested to stop, not confirmed) → `plan report`/handover | test_wf_hold_report (2); R03; T15b complete |
| W37a | A,C | durable marker `dispatched`/`receipt` according to run_id; `reconcile` before any new run; `verdict.run_reconciled/run_held/run_released` (class A); `verdict release-run --reason`; have receipt marker → issue old receipt, not rerun | test_wf_t08a_reconcile (4, kill real process), test_wf_t08b_no_exactly_once (2); R05; T08a complete |
| W21 | A,C | `findings.record_node_verification` (internal finding from node recipient, range = input that I integrate, pass closed); `finding_scope._release_repairs`; `engine._input_blocks` for dropped dependent; `repair_tasks.rerun_order` | test_wf_t11_integration_finding (3); R05; T11 complete |
| W26 | B,C | `engine review-optional` on CLI public | test_wf_review_optional_cli (2); R05; T29 complete |
| W20 | B,C | `recovery_policy.assess` record `attempts` + `spent`; report/handover in Blocker | test_wf_t18a_blocker (2); R05 |
| W05 | A,C | `acceptance_diff` (a–g), `test_integrity` (assert delete → red mark U1) | test_wf_acceptance_change (9), test_wf_test_integrity (5); R04; T21, T19 complete |
| W14b | C | finding at E1 hold E1/F/I, E2 done, no root (2 real slots) | test_wf_t04d_finding_holds_branch (1); R08; T04d complete |
| W15 | C | real reviewer on snapshot A1 when X and project tree change; A2 needs new review, diff is A2's | test_wf_review_snapshot_integration(1); R08; T04b matrix |
| W23d | C | open finding line with criterion + artifact; F1 open/F2 closed | test_wf_t35d_handover_findings (1); R03 |
| W49b | C | `lessons._still_open` (including `closed`); `_private_reasons` catch file name before punctuation | test_wf_t52b_lesson_limits (2); R06 |
| W32a | A,C | `estimates.additional(outside_authority, nodes)` → true 1 U2 + keep dependency over unknown; force on ETA for a reason; option on backlog | test_wf_t36b_additional_u2 (1); R03 |
| W30b | A,C | present/report: "Owner has chosen to stop/amend/continue («reference»)" | test_wf_t47a_answers (3); R03 |
| W24 | C | grep has criteria (channel, heartbeat), via desktop_core v1, opens the right page | test_wf_t43a_channels (2); R03 |
| W24b | C | 6 hours of silence = 0 notification; delivery status has no "read" | test_wf_t43c_quiet (2) — not registered |
| W06 | C | T37: two internal accepted subtasks with HD-05 Q12; root pending; AI accept rejected (step 3 not running: O4 not yet "yes") | test_wf_t37_child_acceptance (1) — not registered |
| W03 | A | guard `ledger.reply` (decided_by user / by owner) in session AI, API + CLI | test_wf_t20_reply_guard (2) — not registered |
| W17 | C | test register v1 (`test_review_lifecycle`, `test_review_p6`) registers to R05 for T28 E1 (slow, running in gate 0d296fe) | check.register_v1_guard(_p6) |
| W44 | C,D | E8 pressed U1; waiting for gate receipt 0d296fe | check.r03a_run_started |

Hit 1 closed (see previous report, kept in Git history): candidate reviewer + reusable rule, W15 snapshot, W36 auto pause, W37b rebuild, hook holds by generation, T39, boundary, NS_KINDS.

<a id="3-gate-development-một-wheel"></a>

## 3. Gate development one wheel

Command: `python -m wfkit.development_gate run R01,R02,R03,R04,R05,R06,R07,R08,RP,RX1,RX2,KN,PL --out <thư mục mới trong OS temp> --doc-dir <workflow-chung>`, run from shell without session marker AI (`env -u CLAUDE_CODE_CHILD_SESSION -u CLAUDECODE`).

- `b2cc754` (bright): 146 check, 1 074 test / 1 073 pass / 0 skip; rejected because acceptance partial + E8 (was U1) + installed flag (was U1).
- `eae44ce` noon: 146/146 Received; 3 red checks **because the gate was in use while Claude was still working on it**.`record()` no available `integrity`, `reconcile` It hasn’t been defined yet. — It’s not a bug in the code that was committed. `r01_card` E7 is red because of the flake issue right now (item 5). Boundary recognition: `C:\Users\NUC\AppData\Local\Temp\wf-dev-gate-20261024-eae44ce\`.
- `0d296fe` (dark): running on the working tree, **stopped at 55/165 receipt** after Codex review P2 (last gate must run on fixed snapshot). Receipt keeps the label.
- `9107d61` (night, first gate snapshot): stopped at 10/165 because it is no longer the last commit (W37b(a)/W32b later).
- `bb177f0` (Night, final gate snapshot): `python -m wfkit.development_gate snapshot R01,…,PL --commit bb177f0 --out <mới dưới OS temp> --doc-dir <workflow-chung>`; output `%TEMP%\wf-snapshot-gate-20261024-bb177f0\` (snapshot.json: commit, fingerprint of doc-dir + interpreter); gate\decision.json; decision.json total amount is `snapshot.intact`. Log `D:\OneCrewRuns\wf-dev-logs\snapshot-gate-bb177f0.txt`. Running (~3 hours, 170 checks, including both module register v1 checks). Results PASS/FAIL/SKIP that were checked are recorded in this section after completion. Expectations: `refused` since acceptance partial/blocked (as designed), all implementation checks are green, except for `r01_card` E7, if running between 10–19 UTC.

The regression has been calculated using this tree structure. `D:\OneCrewRuns\wf-dev-logs\`): `w48a-w50b-regress.txt` 258 tests. 5 F: 4 wheels are missing 2 W05 modules → The pyproject has been fixed, and the tests can be run again. `installed-regress-2.txt` 9/9; 1 r01_card flake), `w37a-regress.txt` 129 OK, `w21-regress.txt` 107 OKThe new modules run independently (item 1). They do not run together. `tests.test_v2_reviewer` (RealCliTests It’s a fake provider. No fees are charged by the provider. There’s no real account at all.

<a id="4-dùng-lại-lõi-v1-không-viết-lại"></a>

## 4. Reused v1 core (no rewriting)

`dependency_core.affected_tasks/ready_batch` (Scope of finding, repair, and slots), `control_core.Control` + Supervisor (attempts, fences, safe points), `budget_core.group` (Costs related to blockers), `finding_core` (Registers, close_finding), `recovery_core.decide` (Repair cycles), `progress_core.observe_counters`, `desktop_core/notifications` (Channels), `routing.validate_decision` (Decision layers), `admission_core` (Reading, not connected – item 5 W18), `amendment.affected_tasks` through `dependency_core`.

<a id="5-blocker-thật-và-quyết-định-cần-chủ-sở-hữu"></a>

## 5. It’s a real blocker, and the decision needs to be made by the owner.

1. **W45** (six provider × role cells equal to CLI real, with charge) and **W38b/c/d** (pilot PL-A/PL-B, CG-KET): not authorized → not running; harness/validator yes (`wfkit/provider_evidence.py`, `finalgate.py`, `release_check.py`).
2. 11 tasks have been issued under W40-R01…RX2. The T54 bundle requires a true delivery order. The start and end scenarios are as per the release schedule. The artifact has been frozen, and the receipt history indicates that no delivery orders have been issued yet. The release notes (5 items under T54.5) were generated at `release-notes/` with `Fixture checks: pending`, until the green gate was reached.
3. Small U1: `tests/test_wf_r01_card.py` E7 `assertNotIn('T1', json.dumps(shown))` time match ISO `…T11:…` → red in frame 10–19 UTC; correction is on card, not on JSON with timestamp. Pin file R01 → needs U1.
4. **W12a**: T48a E10 replaced by W12b (namespace per project); `plan.refuse_duplicate_name` orphaned; pin R00 `test_wf_plan_names.py` drifted per W12b lineage. Choose (a) U1 accepts replacement or (b) keep R00 meaning.
5. **W36 / T07b E16**: “Relinquish the branch → attempt new one” compared to “handoff C” where the candidate that has already been settled can be reused. There’s no such option for “the branch that’s still unfinished → attempt new one”. It’s necessary for the owner to clarify the meaning before adding this option (1–2 hours).
6. **W18 / T07a E14**: `branch_inbox.blocks` of v1 blocks all root paths for every pending request. This results in a reverse T16 if a straight connection is made. v2 maintains the branch using register finding + `affected_tasks`. Any deviations from this pattern should be justified, or special filters should be used.
7. Partial type C (mutant/blocker script): W11a, W46a, W46b, W40, W41, W23a, W32b, W39, W37b (real kill at (a)), W51 (liveness command at runtime), WK03/04a/04b/05b/P/PL.

<a id="6-hướng-dẫn-cho-codex-review-tổng-thể-một-lượt"></a>

## 6. Guide for Codex overall review one turn

- Baseline `2bfc223`, end of `635c037` (+ document submission): `git diff 2bfc223..HEAD --stat`; Phase 2: `git diff 5e1309f..HEAD --stat`.
- Read order: entry 0–2 of this file → `audit/AUDIT-92.md` → `FEATURE-SCOPE.md` → `wfkit/development-testcases.json` (matrix [E]) → gate receipt (item 3) → code: `onecrew/v2/{verdict,findings,finding_scope,engine,repair_tasks,recovery_policy,estimates,report,authority,managed_executor,providers,learning_cli,engine_cli,lessons,context,compat}.py`, `onecrew/common_verification.py`, `wfkit/{program_contract,owner_actions,development_gate,kitguard}.py`.
- Refactoring: `PYTHONPATH=.;tests` with python 3.12 of the Codex runtime, from a shell without session marker AI; each test module in section 2; gate as section 3 (new `--out` directory).
- Review questions: (1) Is there any path from `reconcile` back to X when the marker `dispatched` exists, without `release-run` being present? Also, does `_complete_from_marker` issue incorrect revision reports? (2) Are `record_node_verification`/`_release_repairs`/`_input_blocks` open to allowing dependent processes to run on inputs that are currently under investigation? (3) Does `_remember` cause any problems in making decisions? (4) Does `_outside_authority` create a second request or keep nodes in the wrong state? (5) Do `_still_open`/`_private_reasons` block paths in the wrong places? (6) Is there any deviation in the manifest development process at `0d296fe`? (Evidence: only 7 pins at `registry` deviate from the norm; no test files available.)
- No "Codex reviewed", "owner approved/commissioned", "release delivered": not yet occurred.

<a id="7-review-codex-tại-9aca8be--3-p1--2-p2-xử-lý-đêm-2410"></a>

## 7. Review Codex at `9aca8be` — 3 P1 + 2 P2 (night processing 24/10)

| # | Finding | Cause | Edit (commit) | Re-enactment before / after |
|---|---|---|---|---|
| P1 | W05. An approved test could be skipped while the milestone still reported PASS and `test_integrity = None`. | `test_integrity` hashed function bodies only and missed changes to decorators, classes, discovery, and helpers. | `analyse` now hashes the full definition, including decorators, and checks class-level skips/xfails and file-based discovery. A support hash can yield `insufficient`. In `verdict.integrity_result`, weakened tests fail (U1) and insufficient evidence or an error yields inconclusive (`5f8d7b6`). | Before the fix, 4/5 cases in `tests/test_wf_t19_counterexamples.py` failed. Afterward 5/5 passed, along with 14/14 existing T19/T21 tests. Coverage is limited to Python file-based discovery. Dynamic tests, `load_tests`, pytest.ini, and the code under test are outside this check. |
| P1 | W32a: CLI `estimate additional --file` quit `nodes`/`still_running`; hold failed | API get parameter but CLI don't transmit; `_outside_authority` try/except return `{'error'}` as success | `_node_lists` check before every write; open unknown first, error spread out; CLI pass and reject unknown fields; retry idempotent by key (`50820d6`) | `tests/test_wf_t36b_cli.py`: before fixing 4/4 red (U2 not hold, node sai/hold error remains exit 0); after 4/4; resolve unknown not changed permissions (write outside scope still U2, request still pending) |
| P1 | W37a: crash between `run_reconciled(unknown)` and `run_held` → run ignored, X rerun | two events in two transactions; `reconcile` filter by revision; marker deleted before writing verdict | `reconciled(unknown)` IS hold (a transaction with `run_held`); `_record_issued` complete verdict from issued receipt; marker deleted after write; hold by milestone through all revisions; `_begin_run` refuses while holding (`60658ec`) | `tests/test_wf_t08a_faults.py` (fault injection real through `plans.emit`, X count by file): before editing (i)(ii)(iv) red; after 5/5 + t08a_reconcile 4 + E6 2 |
| P2 | Gate runs on changing working tree, attaches input commit to receipt; `0d296fe` records dirty | `development_gate run` checks current checkout | `development_gate snapshot --commit <sha>`: clean detached worktree at commit, fingerprint doc-dir + interpreter, gate runs INSIDE snapshot, refuses if snapshot changes (`bcc4d88`); gate `0d296fe` stopped, old receipt keeps label "run on working tree" | `tests/test_wf_snapshot_gate.py` 3/3 (external fix does not reach snapshot; internal/HEAD change/doc change → refused). Real snapshot gate on `9107d61`: see section 3 |
| P2 | 92 task status: W05/W32a/W37a write Done while error;'done 'statement | tested with yes, no independent test | Lower to Partial at start, raise to Done only after editing + counter-testing; edit statement at the beginning of file; register W03/W06/W24b + 4 test review to registry (`9107d61`); table 92 regrow | `docs/wf/audit/AUDIT-92.md` at `9107d61`: Done 57·Partial 31·Blocked 4 (3 P1 back to Done with counter-indication) |

The manifest development is frozen at `9107d61` (321 pins). The deviation before freezing is determined by kitguard.verify at `layout()`: 4 snapshots at `registry` (R01/R03/R04/R05) + `wfkit/development_gate.py` (runner snapshot, `bcc4d88`). There are no test files for any pins.

<a id="8-lượt-2-đêm-2410--hoàn-thiện-development-chỉ-thị-tiếp-tục-onecrew-đến-khi-hoàn-thiện-toàn-bộ"></a>

## 8. 2 nights pass 24/10 — development completion (indicates "Continue OneCrew until full completion")

<a id="81-kết-quả-5-dòng"></a>

### 8.1 5 Lines Result

- 92 tasks at `ceb46c6`: **Completed 72 · Partially completed 5 · Blocked 15** (feature 60/0/0; set of checks 12/5/0; release 0/0/11; actual provider 0/0/1; pilot/testing phase 0/0/3). Full details: `docs/wf/audit/AUDIT-92.md` (One source: `overrides.json` + `tools/audit_merge.py`).
- 13 features: Partial completion → Done: W12a, W18, W36 according to the decisions B1–B3 of the owner; W51 – long command liveness (Supervisor → progress_track, with a counter for v1); W23a – three states for tasks; W39, W11a, W46a/b, W40, W41 (actual opening of the finding through rollback); W37b (host guard + verification E6); W01.
- In the shared release framework `wfkit/release_bundle.py`, the five T54 conditions run against a real installation and a copy of the ledger. Their results form a bundle for `release_check`. Trial runs for R01/R05/R08/RX1 passed T54.1–T54.4 with real receipts. INPUTS correctly refused because an external prerequisite, a previous delivery, was missing.
- Registry: T07a, T18b, T07b, T30, T38b, T14b and 9 testcases R03/R04 up `complete` according to matrix [E]→test audited (read test, not inference); 16 new checks; manifest freezes 361 pin. Testcases that lack E, the gap writes the list of E.
- Handover package: `docs/wf/audit/tools/build_package.py` + `verify_package.py` (install clean venv outside checkout from gate wheel, smoke through `onecrew.exe`, check module loaded from venv, rollback/roll-forward on the copy of the ledger). The real result is written in 8.5 after gate is finished.

<a id="82-commit-lượt-2-sau-9fc9a00"></a>

### 8.2 Commit turn 2 (after `9fc9a00`)

`bb177f0` (W05/W32a/W37a + snapshot gate, as mentioned in item 7) → `3fe7c7a` (W12a, W23a, W39, W01, U1 r01_card) → `e47bd65` (W18) → `0af3fd1` (W36 + W51) → `81f3c1d` (W11a/W46/W40 tests) → `9c49010` (W41 finding) → `07c8137` (Registry 6 test cases completed, 11 checks, U1 drills, tools) → `a398259` (release_bundle, installed adapters, provider matrix, package tools) → `ceb46c6` (Registry R03/R04 audit, T55 cases, pilot_report, manifest 361 pins).

<a id="83-quyết-định-đã-ghi-theo-ủy-quyền-không-phải-chữ-ký-chủ-sở-hữu"></a>

### 8.3 Decision stated under authorization (not owner's signature)

- `wfkit/u1/U1-20261024-CARD.json` (hash modified by kit-guard hashing), `U1-20261024-DRILL-KIT.json`, `U1-20261024-DRILL-TEST.json` — each record states the reason, evidence, authorization citation item A of the night directive 24/10.
- Owner's decision B1–B3 (W12a/W12b, W18, W36) is applied as closed; no re-questions are made.

<a id="84-còn-lại-thật-sự-không-giấu"></a>

### 8.4 True Remainder (not Hidden)

- **Partial 5 (verification kit, type C — missing tests, not external conditions):** WK03 (T12 E1/E3/E4/E6; T36b 9 E: restart, fake clock, 70% warning; T43b/T43c/T47a few E; T41a E2, T35d E3 reappear red), WK04a (T03 E1/E7, T19 E1 assert U1 for deleted test case, T37 waiting for O4), WK04b (T49d N1–N7 on S2 two installations; matrix T05/T25/T26/T32/T48b/T49c/T49d/T54d), WK05b (matrix T04c/T16b/T16c/T17c/T18a/T43d/T47c), WKPL (T14c module, input gates T45b/T45c independent, report section z1–z12).
- **Blocked 15 (external conditions, meeting 5 conditions of section G):** W40-R01…R08, RX1, RX2, RP — release_check INPUTS requires receipt of the previous version's CG gate; no release has been handed over yet; local parts (bundle, notes, drill) are complete. W45 (real CLI provider, paid). W38b/c/d (pilot).
- **Decisions that need to be made (recorded, not yet revised due to semantic issues):** (1) The old root doesn’t have any original artifacts. Therefore, the new version’s test (W05) couldn’t be completed properly. As a result, the command “pass” was recorded as `inconclusive` after the upgrade. This indicates a failure. It’s necessary for the owner to decide whether to keep the current state or consider this as a “pass” with a note. (2) T55 CK12/CK21/CK23: `finalgate.decide` rejected adding KQ4/KQ7 compared to the table. (3) `tests/test_control.py` has one skip in the environment (no redirector). Therefore, it’s not included in the gate. `tests/test_host.py` was registered instead (T30 E1). (4) O4 (T37 E3/E6) is still open.

<a id="85-gate-snapshot-cuối-bundle-gói-bàn-giao-kết-quả-thật"></a>

### 8.5 Gate snapshot end, bundle, package handover (true result)

- **Gate snapshot `ceb46c6`** (`%TEMP%\wf-snapshot-gate-20261024-ceb46c6`, log `D:\OneCrewRuns\wf-dev-logs\snapshot-gate-ceb46c6.txt`): **195/195 indicates successful validation. 1,541 tests performed; 0 skips, 0 failures**. The kit-guard function worked properly. The R00 pin `test_wf_plan_names.py` was corrected using lineage W12b; the mechanism worked as expected. The source code was valid. The control check failed. Self-validation of documents was successful. The snapshot is intact. `decision = refused` Due to 61 test cases that failed partially, along with 10 cases that were blocked in the registry, no release can be considered valid. This is not a code-related issue. Wheel `onecrew-2.2.0.dev3` has a sha256 value of `c44704da3585172e373f75f356f0942f3f702a782660a336af427c606294ac44`.
- 11 bundles of T54 (`wfkit.release_bundle`, located at wheel/commit of the gate; `%TEMP%\wf-bundles-ceb46c6`): R01…R08, RP, RX1, RX2 all fall under T54.1–T54.5, and they are located at the actual receiving points. INPUTS does not meet the criteria in all 11 cases, due to the “missing previous delivered gates” condition. (Exception: No gates have been released yet; previous state = d3120c6). RP contains the actual W45 matrix. (4/6 is usable; P1.0 = subset.)
- **Live W45 run** under authority delegated in chat on the night of 24 October. In `D:\OneCrewRuns\wf-w45-matrix-ceb46c6\matrix.md`, Claude passed in both reviewer and advisor roles (claude.exe 2.1.286, $0.18). Kiro also passed in both roles. kiro-cli updated itself from 2.30.0 to 2.34.0 between calls, and the two hashes were recorded separately. Both Codex cells remained unverified because its CLI was absent. The harness `wfkit/provider_matrix.py` was added **after** the gate commit. It belongs to the kit and is absent from the wheel.
- **Delivery package** `D:\OneCrewRuns\wf-handover-ceb46c6` (491 files + SHA256SUMS); `README.md` methods for installation/smoking/rolling back; `manifest.json`: wheel + previous versions of wheel; gate (decision, snapshot, kitguard, build, 195 received items, log); 11 bundles; provider matrix; documents (AUDIT-92, FEATURE-SCOPE, release notes, registry + manifest); `verification/verify-report.json`.
- **Checking artifacts** (`verify_package.py` → `D:\OneCrewRuns\wf-verify-ceb46c6`): **Pass**, 19 steps completed. SHA256SUMS matches; environment is clean outside of the checkout directory. Installing the wheel from the package. `onecrew --help`: A root code proposal → approved → `verdict run` through `onecrew.exe` of the environment reaches M1. `plan report`: All modules `onecrew.*` are loaded from the environment. The checkout directory isn’t in sys.path. `compat scan`: Only reading from the backup copy of the directory. Installing the previous version of the wheel (`plan digest` exit 2 — **SUPERSEDED 25/10: That’s the UnicodeEncodeError of the child process (cp1252). It’s not an issue related to namespace behavior. The script still shows “pass” even though some steps have been completed with “ok=false”. Review a2476ab P1; fix in section 9.**) Rolling forward to read the root directory again. The directory remains unchanged.
- Final 92 (`docs/wf/audit/AUDIT-92.md` at `ceb46c6`): Done 73 · Partial 5 · Blocked 14 (feature 60/0/0; checker 12/5/0; release 0/0/11; real provider 1/0/0; pilot 0/0/3).
- None: The owner’s approval has not been given yet. The Codex review for version 2 has not been completed yet. No release has been approved yet.

<a id="9-lượt-3-2510--review-codex-tại-a2476ab-4-p1--2-p2-sửa-và-kiểm-lại"></a>

## 9. Step 3 (25/10) – Reviewing the Codex at `a2476ab`: 4 P1 + 2 P2. Make corrections and recheck the results.

Instructions for the owner 25/10: Complete all the necessary steps. Run the gate again, and verify the package on the fixed snapshot. Do not ask for approval for each individual step. Step code 3: **`c95f603`**; Step code 4 (9.4): **`6366137`**; Step code 4 (9.4): **`6366137`** (Manifest 393 pin; U1-20261025-RC-VALIDATOR / -RC-TESTS / -RB-TEST are recorded according to the permissions assigned to the three files in the kit).

<a id="91-sáu-finding--nguyên-nhân-sửa-phản-chứng"></a>

### 9.1 Six findings — causes, corrections, counter-proofs

| # | Finding | Cause | Edit | Negative control before and after |
|---|---|---|---|---|
| P1-A | `verify_package.py` says PASS despite FAIL; `plan digest` exit 2 is encoding error; blocked scan branch still installs old version | The result is assigned unconditionally. The child process doesn’t have PYTHONUTF8. It’s a rollback branch. | `wfkit/package_check.py`: `judge()` inference result from forced step, inconsistent report rejection, encoding error, negative false reason, pip running in blocked branch; two copies of the window (blocked / unblocked); run UTF-8 | `tests/test_wf_package_check.py` 13: old report (ok=false + pass) rejected as "incoherent"; `UnicodeEncodeError` exit 0 rejected; block branch with pip>0 rejected; real package: refused on copy with B1, allowed on clean copy |
| P1-B | T54.1 allows import-only scenarios (R02/R04/R06/R07/R08/RP) | probe `import onecrew...` marked passed | Framework `tests/wf_scenarios.py` + 38 BEHAVIOR scenarios declared per release (W-task requirement → assertion → event); `release_check` T54.1 demands assertion passed, event recorded truly, module boundary, venv interpreter, all release tasks proven | `test_wf_release_check` T54.1: no scenario / import-only / feature off / silent / fake result / checkout hides module / wrong wheel / wrong interpreter / missing task → refused; `test_wf_scenarios` negative control framework |
| P1-C | T54.3 failed to check release events (R06 missing incident/lesson, R08 missing pause) | Producer chooses the so | `wfkit/release_events.json` = validator inventory; T54.3 compare inventory expectation with observations from the setup script, real event samples for each kind, compare S/G/C old versions for each kind class A (probe R0+A with real payload); release without kind must state the reason + regression script reached | unplayable kind / feature / wrong class / wrong anchor / missing from previous version / different inventory release / narrowed inventory → refused; further detected: `decision.hold/defer` no writer in product → not included in inventory (note) |
| P1-D | Old root stuck at `inconclusive` after upgrade due to missing baseline | Approve the old version without the original artifact; fixture lacks `at` and ledger line before every commit | `plan.derive` carries `recorded_at` (ledger time); `reviewer.base_tree`: base_artifact → baseline owner record → last commit before approval; `verdict baseline` (owner only, with evidence, no overwrite, AI version rejected); report provides guidance | `tests/test_wf_t13b_legacy_baseline.py` 3: (a) ledger time → pass; (b) no prior commit → inconclusive is justified, AI cannot record, owner records → pass, no overwrite, old binary still reads; (c) new root retains base_artifact; bundle: route first=inconclusive → baseline → passed |
| P2-A | Partial/Blocked local job | — | 8 module gap test (23) for R03/R04; kit pilot T14c/T45b/T45c (24); audit [E] R04/R05/R06/R07/R08/RX1/KN applied to registry (T04b/T15c lowered to partial because E6/E8 is not covered) | 9 testcase up complete with matrix; E missing write right in gaps (T36b E4/E7/E17 need to change products) |
| P2-B | Data/report conflict | — | `docs/wf/audit/tools/gate_numbers.py` (check, suite run, accumulated test run, unique test id); item 9.3; a state source (`overrides.json` → AUDIT-92) | — |

<a id="92-những-gì-không-đổi-và-những-gì-ghi-lại"></a>

### 9.2 What is NOT changed, and what is recorded

- Do not modify validator to receive import-only; do not extend acceptance; do not change old receipt; do not re-run paid provider (the W45 matrix is proof of wheel `ceb46c6`; with new artifact, validity law HL for `cần kiểm lại`, specified in bundle RP).
- The numbers 72/5/15 (23/10 23:00, ceb46c6 before W45) and 73/5/14 (25/10 00:10, after W45) are historical landmarks; the current landmark is in 9.3.
- Findings held for owner/Codex: T36b E4/E7/E17 (product change), CK12/CK21/CK23 (table vs gate), O4 (T37), `decision.hold/defer` is only a placeholder name.

<a id="93-gate-snapshot-c95f603-lượt-3--kết-quả-thật"></a>

### 9.3 Gate snapshot `c95f603` (3 times) — The results are indeed correct.

Gate `%TEMP%\wf-snapshot-gate-20261025-c95f603`: wheel sha256 `39578d4561859dda678c4cac318b9a19d0b83ac6c2bd0dc1f927d19348113b0d`; 212/212 check implementation reached (212 run of suite, 1 710 accumulated test runs, 0 skip, 146 modules, 1 345 unique test id); rejected only because acceptance-partial 49 + acceptance-blocked 10 (true expectation: gate does not accept itself).

Bundle on `c95f603` (`%TEMP%\wf-bundles-c95f603`, replaced): R01–R04 reached T54.1–T54.4; **R05–R08 rejected at T54.1** "release tasks without a behaviour scenario"; RP/RX1/RX2 error because script file was fixed mid-run (my process, not the product). Cause and fix at 9.4. No package built from `c95f603`.

<a id="94-lượt-4--từ-chối-bundle-r05r08-công-cụ-kiểm-tiếp-tục-root-cũ-từ-gói-gate-6366137"></a>

### 9.4 Step 4 – Rejection of bundles R05–R08. Tools are still being used to continue rooting the old packages from the bundle. `6366137`

Why does the validator reject it, while the gate test passes? `release_check` T54.1 reads the task of a script as the first token (separated by a space). The script files R05–RX2 contain `'W17: text'`, `'W36/W18: text'`. Therefore, the readable tokens are `W17:` / `W36/W18:`. There’s no match in the inventory for this task → “Release tasks without a behavior scenario”. The gate test `tests/test_wf_scenarios.py` only checks the script itself, not the way it’s read. So, it passes. Fix (commit `20916f5`, U1-20261025-SCN-TASKS according to the authorization rules. Manifest 395 pin, re-freeze `6366137`):
- 25 request strings in `tests/wf_scenarios_r05_rx2.py` are rewritten as `W17 text`; R05 adds the W26 request to the W26 (`r05-findings-holds-retained`) checked script.
- The `tests/wf_scenarios.register` frame rejects at the time of token declaration, which looks like task id but not (`W47:`, `W36/W18`).
- Gate test applies SAME validator reading: every task in release inventory must be proven by the head token of a requirement; two negative controls (`['W47: proposal check']`, `['W36/W18 holds']` → ValueError). Validator **unchanged**.

**Check to continue the old root FROM PACK (P1-D, mandatory item of the directive).** `docs/wf/audit/tools/legacy_continuation.py` (outside the pin kit) run the old one (`previous_wheel` in the package manifest) in a separate venv to create the real root `plan:` with line `plan.approved` before W05 (no `at`, no `base_artifact`, 2000-01-01), then the new one from the package: `verdict run` → `inconclusive` + classification `insufficient` + error "no approved baseline" + handover page directions `verdict baseline`, O1 not "passed"; `verdict baseline` rejected with `ONECREW_ACTOR=claude` and with commit not in repo (exit≠0, 0 write event); owner write → a `plan.baseline_recorded` with tree = `HEAD^{tree}`; rerun → `passed`; write again without overwriting; anchor/revision/approved unchanged; module input from venv. `judge()` resolve from 14 mandatory steps (negative must fail for the right reason, encoding error rejected, report self-pass for the right reason → incoherent). Check: `tests/test_wf_legacy_continuation_tool.py` 6 (testcase PL `check.legacy_continuation_tool`, in gate); `tests/test_wf_legacy_continuation_real.py` run on the built package with `WF_PACKAGE` (not in registry because skip is required when no package). Pre-test: run on the old package `wf-handover-ceb46c6` → refused at `legacy_inconclusive_not_passed` (the `ceb46c6` says "The plan has no approval time or base artifact...", no directions).

**Gate snapshot `6366137`** (`%TEMP%\wf-snapshot-gate-20261025-6366137`, log `D:\OneCrewRuns\wf-dev-logs\snapshot-gate-6366137.txt`): wheel sha256 `503f624f8912857f9fff2e51a725bcaa161c7c0c296dfade0ca271b7a4b31237`; **213/213 check implementation reached**, 213 suite runs, 1 716 cumulative tests, 0 skips, 147 modules, 1 351 unique test ids (`gate_numbers.py`); rejected only because acceptance-partial 49 + acceptance-blocked 10 (no check implementation failed; exit 1 of gate is "refused" by design).

**Bundle on `6366137`** (`%TEMP%\wf-bundles-6366137`, W45 matrix of `ceb46c6`): **11/11 bundles passed T54.1–T54.4 on real intake** (R05–R08 now pass T54.1 with correct token behavior scenario; RX1/RX2 passed); T54.5 passed 10/11 on the first run, **RP T54.5 failed: "comparison missing"** = HL validity rule correct by design: W45 matrix belongs to wheel `ceb46c6`, new artifact lacks comparison → record `cần kiểm lại`, do not rerun paid provider (outside authority to apply), do not change old receipt hash. INPUTS failed on all 11 ("previous delivered gate history missing": no release has been delivered; external condition). `simulated_receipts_used = false`. Release notes 12 files regenerated from gate + bundle (`docs/wf/release-notes/`).

**W45 rerun on wheel `6366137` (owner permission granted in chat 25/10: "Run W45 rerun on wheel 6366137")**: `wfkit.provider_matrix` from clean venv installs wheel of the package → `D:\OneCrewRuns\wf-w45-matrix-6366137` (matrix.json commit/wheel = 6366137, receipt per cell has sha CLI): claude reviewer/advisor usable, kiro reviewer/advisor usable, codex 2 cells unverified (CLI missing) → P1.0 = subset 4/6, as in `ceb46c6`. Bundle RP rerun with this matrix: **T54.1–T54.5 pass**, only INPUTS (outside) remain. Old matrix of `ceb46c6` remains unchanged, hash not altered. Package rebuilt with new matrix; previous build kept at `wf-handover-6366137-pre-w45`.

**Delivery Pack `D:\OneCrewRuns\wf-handover-6366137`** (526 files; wheel `onecrew-2.2.0.dev3-py3-none-any.whl` sha256 `503f624f…b31237`, previous version `ceb46c6`/d3120c6 in `wheel/previous/`, `manifest.json`, `SHA256SUMS`, gate+receipts, 11 bundle, W45 matrix of `ceb46c6`, 92 table, release notes). Check FROM ARTIFACT, clean venv outside checkout:
- `verify_package.py` → `D:\OneCrewRuns\wf-verify-6366137`: **Pass, 26/26 steps** (SHA256SUMS, hash wheel, venv, pip, smoke, verdict run, plan report, modules from venv. Checkout is not on the path. The backup has B1 → scan block. Pip does not run. Settings/backups do not change. Clean backup → uninstall the new version, install the old version. The old version can still be read. The old version does not have `plan-ns:` root. Backups do not change. Reinstall the new version = same build, roll-forward to read again. Backups do not change.)
- `legacy_continuation.py` → `D:\OneCrewRuns\wf-legacy-6366137`: **Passed. 14/14 steps are required.** The root `plan:` is actually created by an older version. After checking with W05, the new version is inconclusive/insufficient/ “no approved baseline”. The page to be submitted is only `verdict baseline`. AI was rejected due to exit 2. There were 0 events. The unusual commit was also rejected due to exit 2. There were 0 events. The owner recorded 1 `plan.baseline_recorded` tree = HEAD. Re-running it resulted in a pass. No additional records were added. anchor/revision/approved didn’t change. The module comes from venv.)
- `WF_PACKAGE=<gói> python -m unittest tests.test_wf_legacy_continuation_real` → **OK (1 test, ~28 s)**.
- Detected during real inspection (fixed in this round, outside the pin kit): the first run of `legacy_continuation.py` **refused** because my judge guessed the rejection phrase wrong (waiting for "owner"/"not in") while the product said "an AI cannot approve or accept" and "git rev-parse --verify failed: … Needed a single revision" (correct behavior, exit 2, 0 events). Fixed the needle to match the product phrase; the real test is catching this error. Note for Codex: the `verdict baseline` rejection of a strange commit is a raw git error, so state clearly "commit not in repo" (do not block).
- Check reports are copied to `<gói>/verification/` (not in SHA256SUMS, as in previous package).

No notes: The Codex has been reviewed 4 times. The owner has approved it. The release has been assigned to someone else’s responsibility. This hasn’t yet happened. Gate `decision = refused` is correct because the acceptance partial/blocked is in line with the design.

<a id="10-lượt-5-2510--codex-xác-nhận-3-p1--2-p2-đối-chiếu-lại-92-task-sửa-21-lỗi-hành-vi"></a>

## 10. Step 5 (25/10) — The Codex confirms 3 P1s and 2 P2s. It also checks 92 tasks again. 21 behavioral errors have been corrected.

Owner directive 25/10 (after review Codex package `wf-handover-6366137`): corrected 3 P1 + 2 P2, closed local part of 92 tasks, first bootstrap, new snapshots and artifact checks; no tasks reviewed. Code turn 5: **`c18c46e`** (wheel `2.2.0.dev4`, distinguished from all previous wheels). All U1 records this turn write "as authorized" (`wfkit/u1/U1-20261025-R5-*.json`).

<a id="101-năm-finding-codex--nguyên-nhân-sửa-phản-chứng-trước--sau"></a>

### 10.1 Five Codex findings, their causes and fixes, and negative controls before and after the fixes

| # | Finding | Cause | Edit | Negative control before and after |
|---|---|---|---|---|
| P1-1 | `package_check.judge` received wrong report to PASS (lower `mandatory`, change `expect`) | oracle reading from report | Oracle is a constant in the module: it’s a necessary step, a rule `ok`. Each step must be followed according to the observations recorded. The expected result is negative. The report only provides observations. Steps are refused, IDs are duplicated, facts are missing, `ok` facts are incorrect, expectations are changed, and exit 0 results in a negative outcome. The same rules apply to the judge’s actions `legacy_continuation.py`. | `tests/test_wf_package_oracle.py` 15 + `test_wf_package_check` 12 + `test_wf_legacy_continuation_tool` 12: Bypass 1, bypass 2, and 9 variants pass through the old judge. → Rejected. The actual package 6366137 still passes. |
| P1-2 | Responses and effectiveness without atoms | `ledger.reply` private commit already `answer_effects.apply` | `Ledger.reply(conn=)`/`_reply`; `answer_effects.reply_and_apply` a transaction for reply + force required; export/outcome after commit; EVERY entry (question answer, `request reply`, MCP) passes through the same helper; `reconcile` only corrects old version data | `tests/test_wf_answer_atomicity.py` 18: crash in effect → request still pending, 0 events; crash after commit → both committed; retry once; duplicate/old/conflict; provenance; stop + continue; invariant answered⇒applied on all routes (6 failed cases on old code) |
| P1-3 | Table 92 asserts Done with excessive evidence (73/5/14; 60/60 feature) | old status, "green module" = Done | Reconcile all 92 IDs (5 agent Opus + leads), discover **21 behavior errors** (see 10.2), fix all except W11b (owner decision); add correct type evidence for 11 missing tasks [E]; `audit_merge.py` prints FIVE LEVELS separately (task Done / acceptance complete / gate / package / owner acceptance) from one source | Before reconciliation 73/5/14 → after reconciliation, before fix **30/61/1** → after fix **Done 60 · Partial 29 · Blocked 3 (feature 58/2/0, verification kit 2/15/0, release 0/11/0, provider 0/0/1, pilot 0/1/2)**; full table `docs/wf/audit/AUDIT-92.md` |
| P2-1 | Pending time counted into execution; lack of time to deadline | `executors.summary` not minus wait; `wall_clock_remaining_seconds` always None | Fixed semantics: execute = (end−start) − combine cut waits in attempt (stacked/duplicated, unknown propagation, no guessing); wait = combine wait; `read(now=)` → separate time-to-deadline (`wall_clock_kind`, `deadline_passed`, no clamp); warning 70% budget = one `notice.exception budget_warning` in permissions, no request, no iteration | `tests/test_wf_t36b_time.py` 10 (CA Codex 08–12/09–11 → 2 h/2 h) + e4_e7 wait in attempt; E4/E7/E15/E17(70%) have test; E17 section "ETA late" has no separate test |
| P2-2 | Package missing check engine that README calls | verify_package in checkout, wfkit not in wheel | Directory `verify/` delivered in package (package_check.py, legacy_core.py, two launchers stdlib), hash pin in `manifest.verifier`+SHA256SUMS; launcher SELF-COVER hash first, load module only from `verify/`, write `verifier-origin.json`; README call only file contained in package, any cwd, with space | `tests/test_wf_package_verifier_shipped.py` 9: fix 1 byte / delete file / wrong manifest / strange file → refused, no venv generated; run from new cwd with whitespace, clean env → full origin under `verify/` |

<a id="102-đối-chiếu-92-task-21-lỗi-hành-vi-tìm-thấy-và-sửa-mỗi-lỗi-có-phản-chứng-fail-trước"></a>

### 10.2 Cross-check 92 tasks: 21 behavior errors found and fixed (each error has a pre-fail negative control)

W32a, W30c (both have Codex findings); W24b indicates repeated occurrences based on hash evidence → keys are determined based on deviations from the baseline, with all entries being combined together. W03: The decision/approval is recorded under the owner’s name in AI → rejected in decisions/conversations/skills/cards. W12a: Key `plan:` is not checked, while `NUL` and `x.` are checked before any records are made. The anchor and revision of a transaction are also checked. W41: `guard_swap` does not read the scan results from the installation process → rejected. W47: The requirement is not related to the plan → based on hash values. W30a: The “technical” option is selected for the grant, but the grant must be resolved properly. W31a: Unknown, without affected/required_by → mandatory according to the plan-ns. W23b: 200 outcome v2 pushes history v1 forward → windows are based on partitioning. W02: The root workflow has no `authority` for child jobs that are outside the scope → marked as effective. W05: Nodes are separated, checks are omitted, the module helper is weak, and the cwd-provider is changed to routine → U1/insufficient. W10: 3×100 calls under a single 100-level review → the total level is ≤ the review level. W12b: Two roots with one writer on the same file → rejected. W19: Marker for fixing stuck nodes → rebinding during revision. W37a: Reconciling messages with “error” reasons → previous markers, dispatched messages without receipt = held. W14b: `a.txt`/`A.txt` running parallelly → case-fold. W36+W37b: The candidate node that was already saved was discarded. Recomputation costs 2 → engine adopts it. W20: No blockers when reaching the limit → blocker spent == ceiling + authority_basis. W46b: (Based on new evidence) Compatible scan predicts “refused” for `plan report` of the old version, since the old version prints reports for different root projects → label `reads_other_root`. **W11b**: The rules of T19 apply to root schema-2. No changes are made; it needs to be handled by the owner.

Checker WK01–WKN: previously write Done only because of the "green module" to avoid errors on → Partial C until acceptance of the corresponding release is complete; new counterarguments are already in the kit.

<a id="103-bản-giao-đầu-tiên-inputs--kết-luận-có-bằng-chứng"></a>

### 10.3 First delivery (INPUTS) — conclusive evidence

There was no real delivery history. The only passing R00 gate receipt (`cg-r00`) belonged to build d467546 (wheel `0981dbd0…`), differed from the bundle’s previous version d3120c6 (the scanner only modeled d3120c6), and lacked a `gate` field. (1) The explicit bootstrap path in `release_check` records `first_release.baseline` (commit, wheel SHA, role compat-baseline, delivered=false, accepted=false). Its separate **`INPUTS(bootstrap)`** condition rejects any existing `gate_history`, a baseline differing from `artifacts.previous`, a drill receipt that fails to establish execution of that baseline, or a baseline marked delivered or accepted. The ordinary INPUTS rule is unchanged. `owner_acceptance` always remains false. (2) Baseline d3120c6 was pinned once in `D:\OneCrewRuns\wf-baseline-d3120c6\` (wheel and sidecar, each file checked against its Git blob). The producer reuses it via `--baseline-wheel`. (3) `gate.decide` records `gate: CG-<release>` and provenance so a passing gate can serve as history. `wfkit/delivery_gate.py` implements CG-Rnn for R01 onward under 03 §4 (the AI runs each delivery gate without owner action). It **refused** this snapshot because acceptance remained partial and no independent review record existed. `wfkit/gate_history.py derive` creates a historical receipt only when identity on disk can be established. Test counts: 38 and 11.

<a id="104-gate-snapshot-c18c46e--bằng-chứng-lỗi-không-phải-gate-đạt"></a>

### 10.4 Gate snapshot `c18c46e` — error proof, not gate reached

Gate `%TEMP%\wf-snapshot-gate-20261025-c18c46e` (wheel 2.2.0.dev4 sha `7be0cbba…b8727e`) exposes errors while running: `R01/check.scenarios` fails scripts R03/R04/R05/R06/R08 and `R04/check.installed_native` fails (node A/B `held`: "No module named 'onecrew.budget_policy'"). Original log kept at `D:\OneCrewRuns\wf-dev-logs\evidence-c18c46e\`. No package built from `c18c46e`; Codex review this snapshot for 3 P1 + 1 P2 → turn 6 (§11).

<a id="105-không-ghi"></a>

### 10.5 No record

Codex reviewed turn 5, owner accepted, release delivered, W45 6/6: not yet happened. Gate `refused` because acceptance partial/blocked is correct design.

<a id="11-lượt-6-2510--codex-xác-nhận-3-p1--1-p2-trên-c18c46e-khép-phần-local-còn-lại"></a>

## 11. Hit 6 (25/10) — Codex confirms 3 P1 + 1 P2 on `c18c46e`; closes the remaining local

Owner directive 25/10: fixed all, closed local 92 tasks, reused v1, checked packages on fixed snapshots; decided to "wait for owner" items if rights and contracts were sufficient. Code turn 6: **`73be6ee`** (wheel `2.2.0.dev5`). U1 this turn: `wfkit/u1/U1-20261025-R6-*.json` (as authorized).

<a id="111-bốn-finding--nguyên-nhân-sửa-phản-chứng-trước--sau"></a>

### 11.1 Four findings — cause, correction, and counter-regression before → after

| # | Finding | Cause | Files changed | Negative control before and after |
|---|---|---|---|---|
| P1-1 | Missing installation `onecrew.budget_policy` (budget warning) | `estimates.warn_budget` import module v1-only not in allow-list wheel; closure 163 module (~70 v1 leaks through budget_policy) | `watch_policy` move to `onecrew/budget_core.py` (already in wheel), `budget_policy.py` re-export same object (one deployment, v1/v2 same call); not swallow ImportError; closure left 87 modules all in wheel | Gate c18c46e: scenarios R03–R08 fail, installed_native held → `tests.test_wf_installed_native` 2 OK, `tests.test_wf_scenarios` 3 OK; new scenario `r04-budget-warning-on-installed-engine` (70% warning once, no request, node produced→verified→accepted→handoff, `budget_policy` no load); `tests.test_wf_installed_budget_warning` 2 new wheel words in clean venv `-I`; `check.wheel_closure` (test_g1_core, closure + a threshold source) now in gate |
| P1-2 | Delivery gate skips global snapshot errors | `delivery_gate.decide` reads only its own release acceptance | Classify in ONE place in `wfkit/development_gate.py`: GLOBAL (dirty-build, missing-build, kit-guard, document-selfcheck, installed-origin, implementation-checks, selected-only, snapshot-moved/dirty/external-source-changed) vs RELEASE (acceptance-*); `problem_scope()`; snapshot gate self-rejects unknown types; delivery_gate fail-closed: missing fields, unknown types, contradictions (pass with problems, refused without, commit mismatch, failed mismatch…) → refused; other acceptance releases do not block | 5 Codex types + 5 other types → pass first, refused later (all releases); combine; unknown types; missing fields; 10 contradictory cases; valid cases only blocked by other acceptance releases → pass; CLI subprocess refused exit 1; CLI receipt chain → gate_history → release_check (receipt with global error does not become history) |
| P1-3 | Self-reporting of rollback check obligations | forced step range read from `report.previous_wheel_present` | `package_scope(pkg)` From the manifest + file on the disk. (Kind `development-handover-package` → mandatory rollback with the correct sha for the wheel. `first-release-handover-package` → Only the original step, previous null. For other kinds/manifests that are corrupted → Unverifiable.) `judge(report, scope)` + `check_binding` (Package, kind, manifest sha, wheel sha, previous sha, verifier hashes). The runner records the identity. The launcher transmits the scope. The legacy judge follows the same rules. `build_package` Must choose either `--previous-wheel` or `--first-release`. | Bypass Codex (change flag + remove rollback step) pass → refused; keep contradictory rollback facts → refused; swap package/wheel/previous/verifier → refused; not manifest → refused; two bypasses turn 5 still refused; real package 6366137 still pass (2 real tests, 368 s); rebuilt trial package running launcher from cwd with whitespace → pass |
| P2 | No synthetic generator T35c | to wait for the real pilot | `pilot_tools report --kind aggregate` + `verify` (same pipeline with interim): 21 metric with source and denominator 10 jobs, skip records, provider fail table, continuation trial, U1–U4 read from real request, provenance synthetic|real, `figures_sha256`; `check_report` add identity law | 11 sub-tests (round-trip, missing data, duplicate, conflicting, artifact, scope, false number, synthetic real, CLI); 151 test pilot/finalgate/T55 green. The real pilot remains Blocked (W38c) |

<a id="112-ba-mục-chờ-chủ-sở-hữu-tự-quyết-theo-hợp-đồng-ghi-nguồn"></a>

### 11.2 Three sections "wait for owner" self-determination under the contract (sourced)

- **W11b**: The T19 test-integrity applies only to the root workflow (`verdict.integrity_applies`). Source: 00 §6 “Plan schema 2 remains unchanged”; 05 T25 [E4] prohibits “Root schema 2 from being treated according to the new rules”. T13b states that the old root workflow continues to operate according to its previous semantics. Important consequence: The old root workflow (`plan:`) on the new version **no longer has `inconclusive` waiting for the baseline** (the P1-D scenario in step 3 is an example of how the new rules are applied to the old root workflow). `verdict baseline` still exists (it refuses to be updated in the AI/commit phase; the owner records it once, but the verdict schema-2 remains unchanged). The tools continue to monitor the old root workflow, bundles, and the 3 tests that have been updated (legacy_continuation.py as a new step, `legacy_passed_old_semantics`, `legacy_handover_no_baseline_required`, `baseline_leaves_verdict_unchanged`, `old_build_reads_after`; bundle `legacy_semantics` + `old_build_continues`; test t13b b, t08a vii, w05 SharedHelper).
- **T26 E4**: "same task" = task with linked SOL (05 T26 fixtures; 00 HD-07 "v1 and v2 are not two independent approval sources for the same task"); `solution_link` rejected the second root at propose/amend/approve if the first root existed — 4 paths with tests (`tests/test_wf_t26_e4_one_source.py`); writer living law serves as defense for T32 E4. T26 → complete.
- **T49c**: `reads_other_root` is a warning. `blocking.total` is not counted. (00 §6.1/05 T49 defines the block for reading/continuing. E21 indicates that the name is already used, so it cannot be blocked. T49d N5/N6 still results in a rollback when DUPb is enabled. This is clearly indicated in the table `compat scan` and in the receipt drill. It’s predicted that the root legacy DUPa will also be affected. This is confirmed on the old binary version.) The values in the T49 table (DUPa `plan report` “exit 0”) deviate from the actual behavior. Therefore, it’s necessary to scan according to the actual behavior (E22). This information should be noted in the documentation.

<a id="113-snapshot-73be6ee-gate-bundle-gói-kiểm-từ-artifact"></a>

### 11.3 Snapshot `73be6ee`: gate, bundle, package, artifact check

Gate snapshot `73be6ee` (`%TEMP%\wf-snapshot-gate-20261025-73be6ee`, log `D:\OneCrewRuns\wf-dev-logs\snapshot-gate-73be6ee.txt`): **3 red check**, rest reached (refused more because acceptance partial/blocked as designed). Three proofs error remained in `D:\OneCrewRuns\wf-dev-logs\evidence-73be6ee\`.

| Check Red | Record gate symptoms | Real cause | Fix (sixth turn) | Negative control |
|---|---|---|---|---|
| R08/check.w33b_t15c_evidence | two `step` drops at once: no calls `produced`; one `held` "Attempt cannot launch from current state", one `held` already_adopted | **Errors in the engine**: `Control.reserve` Idempotency of the key returned indicates that the attempt being executed by caller A is still ongoing for caller B. In other words, B reads the nodes that are ready before A’s node.started is committed. `step` The second dispatch of the executor is also an issue. This means that two executors are used for one attempt, which violates T15c E8/T08a. | `onecrew/v2/engine.py` `step`: This attempt does not allow for any calls to be made. → Return to `waiting`, no dispatch. | `tests/test_wf_w33b_evidence.py`: Count the number of threads in the “stopped” state (= 1). `OneBodyPerAttemptTests`: Reproduce the sequence of gates in the correct order. (A blocks in the stopped state; B reads stale data.) Red color indicates problems with the old engine (`['A','B'] != ['A']`). Green color indicates that there are no issues after corrections. |
| R01/check.release_bootstrap, R01/check.delivery_gate | `test consumed a different wheel` (used-log with 2 SHA-2 algorithms) | **Error in harnessing**: The producer records the baseline values for reusable wheels PREVIOUS (target rollback). However, when `WF_WHEEL_USED_LOG` of the gate is still open, the compared wheels are recorded as being in the “locked” state. The gate guard is properly closed, but the failure to close the gate occurs. | `wfkit/upgrade_drill.build_source(record_used=)`, `release_bundle._build_pinned` are located to the left of `record_used=False`. The guard gate remains unchanged. | `test_two_producer_builds_...`: The used-log does not contain the sha baseline. It only contains the sha wheel current value. It’s red on the old harness. |

The Gate snapshot `734acdc` (2.2.0.dev6) has been completed in iteration 7. The results are stored in §12.1. There is a red check mark R03/check.t36b_gaps in iteration 7, indicating a finding of F2. This is not a product-related issue.

<a id="114-không-ghi"></a>

### 11.4 No record

The codex has been reviewed 6 times. The owner has approved it. The release has been assigned. W456/6 – the pilot version is still not available yet.

<a id="12-lượt-7-2510--codex-xác-nhận-p1-cổng-giao--p90-giả--p2-số-liệu-pilot-trên-734acdc-khép-phần-local-92-task-song-song"></a>

## 12. Step 7 (25/10) – The codex confirms that P1 is a valid gateway, and P90 is a fake value. Additionally, P2 represents pilot data on `734acdc`. This concludes the processing of task 92 in the local context.

Round 7 directive: run in parallel while gate `734acdc` executes; do not lower acceptance, do not record owner acceptance, do not write to real ledger, do not charge paid provider. Organization: 2 branches fixing findings (A, B) + 2 branches certifying matrix E (C1, C2) + 2 branches closing product errors discovered during audit (D, E), each branch in a separate worktree from `734acdc` (D, E from HEAD integration), merge point into `codex/wf-development`. Model: Opus for oracle/gate/semantics data/linking evidence; no branch runs build wheel, venv, or full suite while gate is running.

<a id="121-gate-734acdc-lượt-6b--kết-quả-thật"></a>

### 12.1 Gate `734acdc` (6b times) — The results are indeed as expected.

Gate snapshot `734acdc` (2.2.0.dev6; `%TEMP%\wf-snapshot-gate-20261025-734acdc`, log `D:\OneCrewRuns\wf-dev-logs\snapshot-gate-734acdc.txt`): **243/243 check with receipt, 1 red check** = R03/check.t36b_gaps (test find `p90` on the whole page, hit temporary directory name `tmp90_k9lpz` — find F2 in 12.2, not product error); 197 registration modules, 1 729 test id, 0 skip; decision `refused` (1 implementation-checks + acceptance 33 partial / 10 blocked according to the registry of that snapshot). Run 19:10 → 22:17 (slow because 4–6 branches run parallel tests). Evidence: `D:\OneCrewRuns\wf-dev-logs\evidence-734acdc\` (decision + red log check). This gate is proof of regression of the snapshot `734acdc`, does not certify the turn 7 handover.

<a id="122-finding--nguyên-nhân--sửa--phản-chứng-trướcsau"></a>

### 12.2 Finding → cause → fix → pre/post negative control

| # | Finding (Codex / gate) | Cause | Files changed | Negative control fails before the fix and passes afterward |
|---|---|---|---|---|
| F1 (P1) | `delivery_gate` is paid to `pass`, but `decision=pass` is not. The reasons for the failure of the installation scenario are recorded in `conditions["T54.1"]=False`. Deleting all of `conditions` still doesn’t solve the problem. | The gate only accepts verdicts from `decision` and identities from release/commit/wheel. | A general law `release_check.condition_codes/judge_verdict` (writer `decide()` Conditions are determined from the same list. There is a lack of conditions/False/No-bool/No conditions at all. Either no branches or no conditions at all. INPUTSThe reasons for failure below the pass were simply that they refused to do anything at all. They refused to take any action at all. `first_release`/baseline conflicts between branches INPUTS(bootstrap), owner’s acceptance, receipt of fixtures)`simulated_receipts_used` ≠ False). If the shape is incorrect, then it will be rejected. `delivery_gate` One reason for using packaging is to ensure that every detail is taken into account. The name of every item must be checked carefully. There are also red checkmarks indicating that certain items need to be checked (600 characters are excluded from the checkmark count). | `tests/test_wf_delivery_gate.py` PackagingVerdictTests (10) + GateReceiptRoundTripTests r7_a–d (actual output of release_check); T54.1 fails, but the labels are passed. First-release has a history. The sequence CLI → gate_history → release_check. There are 61 red points on 734acdc (`'pass' != 'refused'`). The green ones indicate acceptable results. The acceptance release is not blocked. |
| F2 (gate) | R03/check.t36b_gaps Red: Tests for `p90` throughout the page. The path of the fixture is `...\Temp\tmp90_k9lpz\project`. | The chain of custody is maintained throughout the entire process of identification. | The test involves estimating the level of accuracy (`report.forecast_lines`), along with the results from both renderers. This also includes the results after ensuring that all proper identifiers are correctly specified (project path, title, plan name, request key, task ID, sha). The list of prohibited items and the regex patterns remain unchanged. | T36bIdentifierPaths: The identifier containing p90/P85 is valid. P90/“already corrected”/“probability”/“80% chance”/p85 are inserted into the estimates. Or, P90 is placed in the risk category. It’s red, and the logic is still the same as that of the log gate (`'p85' unexpectedly found in '... tmp90_p85_...'`). Source evidence: `D:\OneCrewRuns\wf-dev-logs\evidence-734acdc` |
| F3 (P2) | Comparison of layers 1: `computed_from` = job that has all the required components. However, `pilot_count` contains all the components of all jobs. `pilot_jobs` = min(k). Removing amend_authoring_error from J3 still results in 1/9. The checker repeats the same formula. | The numerator/denominator/computed_from for three different sets of jobs. | Rules: This is a metric for counting the number of elements in a single job. Any job that lacks certain elements is excluded from both the total count and the analysis. The result is recorded as `missing`. If the value is 0, then it’s still considered a valid count. If the number of jobs is less than 10, then it’s considered a “partial comparison”. In such cases, it’s never possible to make a complete comparison. The checker then reconstructs the job and calculates the total number of elements for each part of the job. | `tests/test_wf_pilot_tier1.py` (10, expected number of iterations): `(1, 9, 0.111) != (0, 9, 0.0)`, `(9, 9, 1.0) != (4, 7, 0.571)`, `'pass' != 'refused'` are red on 734acdc. The actual value of J3 in the generator is: 1/9 → 0/9 |
| F4 (T35c E29) | The link SKIP leads to only `finding.node == skip.scope`. There is no record of any products related to this link. | There are no rules for indicating/reading relationships yet. | `findings.link_skip` (Decision recorded as `decisions.record`. Guards are present; rejecting others root/revision/contract sha/artifact. Making a decision before SKIP. Assigning SKIP to others. Repeating the recording once. Checking and recording one transaction at a time `decisions.record(conn=)`). `findings.skip_view` checks each link individually. `pilot_tools.skip_leak_of` returns the count + ID the record SKIP + ID the decision. The checker requires each link to point to the correct record SKIP for the correct job. | `tests/test_wf_findings.SkipLinkTests` (9, temporary record, review_policy.decide actual): red `no attribute link_skip`; cannot be read HD-20 → no result 1; error root/revision/artifact. The “finding” is irrelevant and is rejected. Two races SKIP lead to one “finding” → one link (`[(False, False)] != [(True, True)]` red before). |

**Branch D (product audit error C2 detected; commit `e622003`):** T17c E4 – The card hold `v2.workflow_hold` lacks evidence and a deadline. → `engine._hold_card` (6 cases like this `cards.validate_card`). The evidence refers to what caused the hold to be created. The deadline is calculated as the root deadline minus an estimated time for the node being held. If the root deadline is not known, then a null value is used along with an explanation. Red color indicates `'card' not found`. T16b E6 – There’s no HD-05 for Q5/Q8/Q10. → `internal_plan.self_decided` uses `decide()` from Q1/Q2/Q4/Q9. References are made to `repair_tasks` (Q5), `findings.hold_decided` (Q8), `outcome.record` (Q10). Q3 is recorded in the commit task. There’s no record in the log (explained in the test). Red color indicates `'Q5' not found`. T40c E29/E33 – All cells that don’t have `dùng được` have an explanation (`finalgate.evidence_status`). `provider_evidence.render` is one line/cell. X6 rejects the cell. The bundle is recorded as `provider-matrix/cells.md`. T45d E13 – KQ5 checks the hash hook/config at each stage. Every change requires a separate U2 check. U2 is counted exactly once in AC1. The old fixture is updated according to stricter rules. The assertion pass/refused remains unchanged.

**Branch E (audit C1 error detected; commit `f6706bb`):** root DUPk (P3, old anchor `plan:dup`, file `plans/<P3>/dup/`) not readable by new code — resolver maps all `plan:<name>` to common directory `plans/<name>/` of P1 → `namespaces.legacy_location`: common directory under earliest anchor `plan:<name>` (DUPa, R1, R4 unchanged), other projects read only `plans/<pid>/<name>/`, never read other project files even with same hash; missing file error correctly states project. 10 tests `tests/test_wf_r7_dupk.py` (red previously correct text `revision 1 does not match the recorded hash`), S/G/C old build T13a unchanged. **Branch F (T49d E5/E16; commit `50601e4`):** `python -m wfkit.rollback_cli` calls correct existing gate, exit code 0/3/2, message correctly lists remaining conditions (N1 B1, N2 B3, N3 B2+B3, N4 B1+B3, N7 B2, N5 allowed), does not remove new version (pip list + RECORD before/after identical in real venv); rollback report single line/root label `đọc OK`/`chỉ được bảo toàn` taken from scan output, `rollback_report_check` rejects labels `mất` and `đã chẩn đoán bởi bản cũ` (T49c E13, 00 §6.1 — old version diagnoses nothing) and three wrong samples, correctly stating root.

<a id="123-chứng-nhận-ma-trận-e-c1-c2--registry-trước--sau"></a>

### 12.3 Matrix certification for E (C1, C2) – Registry before → After

Before round 7: acceptance 55 complete / 33 partial / 10 blocked. C1 (R01/R02/KN/R04): T24a, T27, T42, T50a, T50b, T35a, T46a, T51b, T46b, T47b → complete (7 new modules `tests/test_wf_r7_*`, each E has test reading assertion, has mutant); T49d partial (E5 needs real install, E16 lacks rollback report per root, E7 → Branch E). C2 (R05/RP/PL): T06, T17b, T22, T24b, T31 → complete; T16b/T17c/T40c partial due to product error (→ Branch D); T28 partial E1 (run two v1 suites on commit before split `1b4f4c6^` — manual run 25/10 22:21–22:47: 114 tests on 54b802c (pre-split, git archive) and 114 tests on e61b2c2, same list (diff empty), same result OK — evidence outside gate, T28 kept partial in registry because E1 not runnable in gate (~50 min)); PL kept blocked (real pilot is outside) but all local kit laws have tests. Old registry notes corrected per audit (T27 "only w31a", T35a "missing E40").

Registry after round 7 (snapshot `ae8a67f`, 2.2.0.dev7): **73 complete / 15 partial / 10 blocked** (before round 7: 55/33/10). Remaining partials: 11 T54x release-evidence (T54a–k: five T54 conditions measured via bundle on real artifact, outside gate), T33b (acceptance verb on installed version at real terminal), T37 (O4), T28 (E1: compare two v1 suites registered before/after split — manual evidence `D:\OneCrewRuns\wf-dev-logs\t28-e1-before-split`, manual run 25/10 22:21–22:47: 114 tests on 54b802c (pre-split, git archive) and 114 tests on e61b2c2, same list (empty diff), same OK results — evidence outside gate, T28 remains partial in registry because E1 cannot run in gate (~50 minutes)), T40c (E30: RP bundle does not carry contract). Blocked: T40b (W45 outside), 9 PL cases (real pilot outside; all local kit laws have tests). Manifest 500 pins; 16 new checks `check.r7_*` + `check.pilot_tier1`; U1-20261025-R7-* (11) per authorization.

<a id="124-quyết-định-theo-ủy-quyền-ghi-nguồn"></a>

### 12.4 Decisions made under authorization (sources cited)

- F1: verdict constructed from fixture (`simulated_receipts_used` ≠ False) rejected by the gateway — real bundles on 6366137 all write False (directly checking 11 files), so this is tightening, not relaxing.
- F4: A recording SKIP It’s correct to have one root, one evaluation, one artifact, and one optional review. The findings that occur after that are not assigned any value. It’s more of a matter of missing or misreporting these findings. According to guideline number 7, section 7, “It’s not necessary to consider all findings or discoveries that occur in the same node.” SKIP It’s a mistake caused by… SKIP".
- F3: The missing part of the job is excluded from the composite index. Therefore, the deficiency is not considered to be 0 – according to §6.
- The report indicates a rollback. The summary provided by the lead person uses the words “lost” or “diagnosed by the old version”. Branch F refuses to follow T49c E13 and 00 §6.1. Yes, keep the way of reading it as F.
- Q5/Q8/Q10 does not grant any permissions to these classes on the root level. It currently does not record any information about these classes, and still allows for modifications to be made (just like in the previous iteration of step 7). The rule regarding permissions (classes that do not have permissions → U3) suggests that it’s necessary to escalate this issue. No changes have been made yet, as the behavior related to repairs on the root level remains unchanged. This information will be recorded in the final report, so that the owner/Codex can confirm it.
- DUPk (T49d E7): The old root P3 anchor `plan:dup` must be read using the new code. (05 T49 fixture table, N5 “passed R4 test”, DUPk – successful). T49c “duplicate name, not blocked”. → Fix the resolver. It’s not a matter of choosing a design option.
- WK03/06/07/08/X1/X2 in Table 92: The old notes are outdated compared to the registry data. All test cases have been completed; only T54x release-evidence remains. Update the text and status to “Partial”, as DoD lists T54x.

<a id="125-snapshot-cuối-gate-bundle-gói-kiểm-từ-artifact"></a>

### 12.5 Final snapshot, gate, bundle, package, verification from artifact.

Snapshot `ae8a67f` (2.2.0.dev7): Gate is running 22:48 → **STOP 23:47 according to the instructions** (Codex indicates that there is a permission error Q5/Q8/Q10 still present in the snapshot → it’s not the final version; CPU needs to be corrected). Before stopping: 137/266 checks whether the actual execution has been completed (R01, R02, R03; the first part of R04). The remaining 129 checks result in a “fail-closed” status. The status is **interrupted/partial – not passed**. Evidence: `D:\OneCrewRuns\wf-dev-logs\evidence-ae8a67f\` (decision + INTERRUPTED.md). This cannot be used to declare a commit after verification. The gate, bundle, and package of the final version: see §13.

<a id="126-không-ghi"></a>

### 12.6 No record

The codex has been reviewed 7 times. The owner has approved it. The release has been assigned to W45 on the new wheel. The pilot is indeed available… but it hasn’t happened yet. Gate `734acdc` is merely evidence of regression in that snapshot. It isn’t a confirmation that the item has been delivered as expected.

<a id="13-lượt-8-đêm-252610--chỉ-thị-đi-ngủ-bản-test-cài-được-kiểm-từ-artifact"></a>

## 13. Round 8 (Night 25 → 26/10) – Instructions to go to sleep: The test is installed properly. Check for any artifacts.

Codex 23:44: Snapshot `ae8a67f`. When `internal_plan.self_decided` is set to None, and Q5 is not delivered, the caller still makes corrections. Therefore, it’s not yet sufficient conditions for delivery. Gate `ae8a67f` is stopped (12.5). Two parallel branches from `ae8a67f`: **G** (rights Q5/Q8/Q10 follow their own semantics: Q5 is an action to change the plan → U3 + hold + card when it isn’t delivered; Q8 is to keep things safe → always keep them, record classifications; Q10 is to record evidence → always record them. lesson/rule is just a proposal. The root doesn’t have a grant workflow to maintain the old behavior. **H** (T40c E30: Bundle RP contains decisions regarding contracts, either before or after the decision is made. Key points: registry T28 (E1 is evidence that can be tested), T33b (tests the verb owner on temporary records ≠ owner acceptance). Table 92, instructions for installation/testing.

<a id="131-kết-quả-nhánh-g-h"></a>

### 13.1 Branch results G, H

**G — authority Q5/Q8/Q10 (commit `2ba58ef`, merge `9f37a71`).** Reason: `internal_plan.self_decided` returns None when class is unassigned and caller continues to modify. Fix per class semantics (00 §2.2): `self_decided` returns three-branch verdict — no grant workflow (no record, old behavior), assigned (HD-05), NOT assigned (record U3, return to caller for handling). Q5 (action change plan): repair NOT created (no blob, no plan.revised), affected node retained, ONE card `v2.workflow_hold` via `engine.hold_out_of_authority` (same path Q1/Q2), `prepare` raises `U3: Q5 is not delegated…`; owner `continue` only proceeds in grant, does not run rejected repair. Q8 (safety retention): always retained (from register), U3 records scope + reopen conditions (HD-25); no card because single card only has `continue`, and `continue` cannot open retention branch by finding (open via resolve/reject). Q10 (evidence): outcome always recorded, payload v1 unchanged, HD-05 records recorded=evidence / proposals=proposal_only / applied=[] (U3 when unassigned); `outcome.record` does not apply lesson/rule. Negative control via real caller `tests/test_wf_r8_authority_q5q8q10.py` (9): red on ae8a67f `LedgerError not raised` (repair created), Q8 `not enough values to unpack` (no record). 6 pinned test files only change fixture grant (add Q5) — U1-20261026-R8-Q5-1…6; 45 related modules (225 tests) green.

**H — T40c E30 (commit `7207625`, merged at `8c55e77`).** `provider_evidence.decisions()` records the provider, role, model, and vendor for all six cells, the verbatim `pins_source` from the W45 receipt (program kit, contract not yet approved), and the SHA-256. The RP producer captures the decisions before the subset and after the shared evaluator verdict. If they differ, it stops and names the cell. It writes `provider_bundle.decisions`, `provider-matrix/decisions.json`, and a note stating that the before/after contract decisions were unchanged, with the SHA-256. The T54.5 release check rejects a missing record, wrong hash, changed cell (naming the cell, field, and both values), a pins_source inconsistent with the receipt, a delivered row inconsistent with the record, or a missing note. The live W45 matrix had hash `be84aa5b…` and both Kiro pins were `claude-haiku-4.5`. Failures on ae8a67f were `'pass' != 'refused'` five times and `KeyError 'decisions'`. Two tests reading the real matrix moved to `tests/test_wf_r7_t40c_real.py` (unregistered). T40c was complete. After G and H the registry showed **74 complete / 14 partial / 10 blocked**, the manifest had 503 pins, and there were 10 U1-20261026-R8-* records.

<a id="132-snapshot-cuối-gate-bundle-gói-kiểm-từ-artifact"></a>

### 13.2 Final snapshot, gate, bundle, package, verification from artifact.

Snapshot at the end of **`4b1b7b1`** (2.2.0.dev8); wheel sha256 `c3692aa11d71d6e81b5ad2aaf6f57ddcb22679fc5ae0beba5b12d09c940e2929`. Gate `%TEMP%\wf-snapshot-gate-20261026-4b1b7b1` operates on 00:50 → 03:25: **268/268 checks for valid entries, 0 for red, 0 for skipping**. 200 modules registered, 1,756 test IDs, 2,143 tests executed. The snapshot is intact. Decision `refused` is based solely on acceptance of 14 partial results/10 blocked results (design-related). Evidence `D:\OneCrewRuns\wf-dev-logs\evidence-4b1b7b1\`, logs `snapshot-gate-dev8.txt`. The codex operates independently during 23 tests Q5/Q8/Q10 + T40c E30 on this snapshot. It’s successful (no changes to the gate). Notes in the registry: T28 still has two ambiguous entries (manual-evidence + old acceptance-audit). These will be corrected in the commit document later. No re-gate is required, as it’s just text-based data.

Bundle T54 on wheel gate (`%TEMP%\wf-bundles-4b1b7b1`, R05/R07 rerun at `…-b`): **10/11 pass** T54.1–T54.5 + INPUTS(bootstrap) (baseline d3120c6 pinned); RP refused T54.5 'comparison missing' (W45 matrix of wheel 6366137; do not rerun paid provider). Run 1 R05/R07 refused 'live state or monitor changed' due to different OneCrew task (`ux-review-3`, different version, cwd D:\OneCrewRuns\cts-port) writing to real ledger 03:38–03:44 — external, not a product bug; `run_bundles --only` in old directory rejected (must be NEW directory) so rerun in `-b` directory and merge index (`merge_bundles.py`, same wheel sha). Release notes regenerated from gate + index (12 files). Package **`D:\OneCrewRuns\wf-handover-4b1b7b1`** (642 files, kind development-handover-package, verifier in `verify/`, previous wheel pinned). Check from artifact (clean venv, `python -I`, no PYTHONPATH, cwd `D:\OneCrewRuns\wf v`): **PASS** — `verify/verify_package.py` 26/26 steps (clean venv installs wheel from package, hash matches SHA256SUMS, root code propose → approve → `verdict run` M1 via venv console script, all `onecrew.*` modules loaded from venv, rollback correctly rejected on copy with blocker — 0 pip commands, install unchanged; roll-forward preserves data; old version reads old root, does not read root `plan-ns:`), `verify/legacy_continuation.py` 15/15 (old root schema 2 runs on old semantics on new wheel, baseline recorded once, commit without change correctly rejected); both exit 0, run via `python -I` from `D:\OneCrewRuns\wf v` (no PYTHONPATH, path with spaces), `verifier-origin.json` confirms module loaded from `verify/` of package. Real tests `tests.test_wf_package_check_real` + `test_wf_legacy_continuation_real` with WF_PACKAGE: 2 OK. Report: `D:\OneCrewRuns\wf-handover-4b1b7b1\verification\`

<a id="134-bài-thử-sdk-chuẩn-bị-trong-lúc-gate-chạy-01000130"></a>

### 13.4 Test SDK (prepared during gate run, 01:00–01:30)

Review completed `D:\TamNT\Workspace\1.Vimes\10.vn-sign-sdk` (to be read only): **signsdk** feature/merchant-project@90c603c is dirty. (VERSION has been deleted; deployment/untracked; worktree .claude is nested). There are 10 stashes. Progress: 105 ahead / 165 behind → no updates. **vn-sign-sample** main@f679dcb is in merge conflict with UU/UD. Progress: 1 ahead / 65 behind → no updates. **vn-sign-sdk** feature/merchant-project@5118d5b only has docs/untracked status, but the remote branch has been force-pushed (5118d5b…bef6476). No need to fast-forward → no updates. Both signsdk and vn-sign-sdk are on the remote branch tamnguyendev/vn-sign-sdk.. No local changes were encountered. edits/stash/merge

Separate checkout for review: `D:\OneCrewRuns\sdk-trial\vn-sign-sdk` (origin feature/merchant-project @ **bef6476**, 03/08/2026) and `D:\OneCrewRuns\sdk-trial\vn-sign-sample` (origin main @ **9344983**, 08/10/2026). `hms_signature_sign`: not present in the tracked files of either branch nor origin/main, not in history (`git log -S`); only `hms_signature`/`hms_signature_id` appear in the IDE snapshot (not tracked in .vs/CopilotSnapshots of the local signsdk build) → contract requires OneCrew to identify the variant and report the scope, do not speculate.

Job contract v1`job submit --mode work --contract`, schema 1, validate OK By Loader Dev8): `D:\OneCrewRuns\sdk-trial\contract-vn-sign-sdk.json`, `contract-vn-sign-sample.json` — Authority: Edit false commands; commands remain true. It doesn’t have any branches or applies anything. — Preserve: Do not make any changes. source/push/deploy/production. Provider: Default preference `codex/gpt-6-luna` But… `provider doctor` reported that the Codex CLI was not installed → Use `claude` (Cached, subscription authentication) with the review model `<model Opus mặc định của claude_cli>`No additional installations were performed. Runtime: venv was installed from the wheel dev8 of the package that was already checked. It was only submitted after the package was checked. Status: two plans, v2 **proposed**, are listed in the real list.TASK-c7ebc864…, TASK-2197a8c7…; lint-free; clean group `job` v1 isn’t available in the installation package. Therefore, the contract v1 cannot be submitted from the artifact. It’s waiting for approval from the owner. Worker Claude, reviewer… <model Opus mặc định của claude_cli>New issue: The console script cp1252 crashes when printing Vietnamese text. PYTHONUTF8=1).

<a id="133-không-ghi"></a>

### 13.3 No record

The codex has been reviewed 8 times. The owner has approved it. The release has been assigned. W45 is on the new wheel. The pilot is real: it hasn’t happened yet.
