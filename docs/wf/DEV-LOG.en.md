<a id="dev-log--development-chương-trình-workflow-chung"></a>

# Development log for the shared workflow program

<a id="claude-tiếp-quản-từ-codex--2410-chiều-cùng-nhánh-codexwf-development"></a>

## Claude takes over from Codex — 24/10 dimension, same branch `codex/wf-development`

- The takeover point `f2cc7f4` + uncommitted part of the Codex, latch status quo at `2bfc223` (backup `D:\OneCrewRuns\wf-codex-handoff-backup-20261024`). Codex stopped; Sonnet agent of the morning turn (branch `wf/*`) cut because of the spending limit, their results do not merge into this branch.
- Ownership: a Claude on worktree `wf-codex`; no sub-agent after limit reset because the integration queue is a bottleneck, not a code throughput.
- The ghost has gone: candidate reviewer/reuse (A) → W15/W36/W37b/hook holds (B, C) → fixes existing Codex bugs → registry + T39 → freeze manifest → gate integrates a wheel.
- Takeover report, handoff reconciliation table, limits and package for Codex review: [TAKEOVER-CLAUDE-2026-10-24.md](TAKEOVER-CLAUDE-2026-10-24.en.md). Scope → testcase → status: [FEATURE-SCOPE.md](FEATURE-SCOPE.en.md) (born from registry).
- Log test: `D:\OneCrewRuns\wf-dev-logs\*.txt` (takeover-*, fixA-*, fixB-*, fixC-*, fixE-*, regress-*, groupE-*, t39-*, dev-gate-*, cg-r00-*).
- Real blocker left: Real W45 provider (need to allow cost), PL-A/PL-B real job, acceptance of owner. Not called complete the whole program.

<a id="codex-tiếp-quản-development--2410-nhánh-riêng"></a>

## Codex takeover development — 24/10, separate branch

- Branch `codex/wf-development`, worktree `D:\TamNT\Workspace\11.OneCrew\wf-codex`, base `d3120c6`; Claude and real ledger worktrees remain unchanged.
- Sol: implementation/test by module (retention/namespace/binding; findings/discovery). Astra: proof of handover, permissions, review of patches and rollback. Parent: integration, report/policy, check installation. Up to three sub-agents in this session.
- Re - use committed W30a/W47; W23a and W31a use snapshots with hash from Claude branch and check independently. Do not consider the change being made in the source branch complete.
- Checked commits: `230089a` (identity CLI), `53e07f1` (CG-KET from bundle real data; fixture is not real pilot), `038a0b3` (root permissions, fixing false bypass lines).
- Namespace/retention/findings and policy pairing; review has re - created and fixed the old pass to close finding after new fail. Connection of job to root is verified and scan rollback is checked.
- Integrated checkpoints: R01 40 cases; R02 57 cases (fixed fixture/helper errors and only re-run the corrupted case); R03 observation 34 cases +7 narrowly corrected cases; metrics 20 cases; root budget 9+2 cases and goal v1 10 cases; RX1 79 cases are collated, generic finding 4 cases. The counts by suite, can overlap, not add up to a completion rate.
- Offline temporary install: Git flow passed approval→verdict→retention→context→accept→outcome→metrics→resume. Out-of-Git data case detected step0 error requiring Git; target `ref=snapshot` fixed, case rerun from passing wheel. Did not use fake approval emit to mask this error.
- A P6 prompt-cap case of the long v1 kit failed right at the baseline before extraction; kept the log, constant test to pass. The register 26 before/26 after and learning 3 before/3 after reached.
- Continue development: engine/internal revision/coordination; outbox v1 notification; incident/lesson/localization. This checkpoint is not considered complete WF.
- Detailed evidence and parts not yet completed: `docs/proposal-coverage.md`. Log at `D:\OneCrewRuns\wf-dev-logs\codex-*.txt`. Not yet issued or fully accepted WF.
- Next checkpoint: sequential engine using Control/ready_batch v1, private pin worker provider/model; core progress/recovery and outbox are separated to use one source for v1/v2. Reply stops closing root, keeps root/budget and generation checks. Receipt expires when input/config/environment is changed. Errors that are fixed have incidents and lesson projects before root is finished.
- 55 cases passed the integration check; the barrier of late results after root closure was checked in 19 cases. The notification and stale evidence installation was run offline; provider/window used fixture, not real certificate. Continue candidate checker/handoff, unknown, repair and DAG in parallel; do not stop at this checkpoint.

Short, updated by checkpoint. Scope and status of each task: [FEATURE-SCOPE.md](FEATURE-SCOPE.en.md).

<a id="quyết-định-ảnh-hưởng-implementation"></a>

## Implementation Impact Decisions

| Dates | Decision | Reason / Source |
|---|---|---|
| 24/10 | Development performed directly on branch `wf/dev` (worktree `D:\TamNT\Workspace\11.OneCrew\wf-dev`), agent assistant on separate branch `wf/<task>`, merged into `wf/dev`. Did not pass through v2 contract on real ledger, did not record approve/accept. | Directed owner 24/10 (one-time development authority; no self-approve/accept; real ledger unchanged) |
| 24/10 | Reused R00 by KiroCrew (`wf/r00@c3ad00a`, 7 tasks); not reworked. Worktree `wf-r00`, `wf-integration` by KiroCrew remained the same, not written to. | Check on `wf/dev@c3ad00a`: 57/57 test WF R00 reached (36 s), log `D:\OneCrewRuns\wf-dev-logs\r00-wf.txt` |
| 24/10 | Per-release verification kits (WK*) placed in repo (`tests/test_wf_*.py` + gate commands in repo), not in `verify-kit\wf\` (directory without Git). Kit-guard uses sha256 manifest of test files. | To ensure tests have the same version as code and are reviewable |
| 24/10 | Document editing loop L (CG-KET) stops; missing parts (valuation set KQ1–KQ7 from receipt/artifact/reference/history) become code requests of W38d/T45d in KET. | Steering 24/10 §6 |

<a id="tài-nguyên-đo-2410-093x"></a>

## Resources (measured 24/10 09:3x)

i5-1340P 12 cores/16 streams, load ~2%; RAM 31,6 GB, blank 16,6 GB; C: blank 21,8 GB, D: blank 43,9 GB. Others running: Codex app, Claude Code processes; no stop. Sub-agent: max 6–7 simultaneous (memory, integrated keep up).

<a id="đường-găng"></a>

## Glove line

R00 (done) → R04 (16 task) → R05 (17) → R08 (7) → KET. R03 needs R01. Phase 1 runs in parallel: R01, R02, R04 part 1, RP (W43), RX1.

## Agent / task / ownership

| Agent | Branch / worktree | Task | Main file (owner) | Status |
|---|---|---|---|---|
| r01-step0 (Sonnet) | `wf/r01-step0`, `D:\OneCrewRuns\wf\r01-step0` | W30a, W47, W31a | `v2/step0.py`, new card/suggestion module | working from 09:5x |
| r01-report (Sonnet) | `wf/r01-report`, `D:\OneCrewRuns\wf\r01-report` | W23a | `v2/report.py`, command `plan present` | In progress |
| r02 (Sonnet) | `wf/r02`, `D:\OneCrewRuns\wf\r02` | W23b, W48a, W48b | module outcome/continuation package/new context | In progress |
| r04a (Sonnet) | `wf/r04a`, `D:\OneCrewRuns\wf\r04a` | W01, W02, W06, W04, W05, W10 | `v2/contract.py`, `plan.py`, `gate.py`, `lint.py`, `budget_core.py`, `task_intake.py` | doing (glove line) |
| rp-w43 (Sonnet) | `wf/rp-w43`, `D:\OneCrewRuns\wf\rp-w43` | W43 | `v2/verifiers/reviewer.py`, `advisor.py`, `claude_cli.py`, adapter provider | In progress |
| rx1 (Sonnet) | `wf/rx1`, `D:\OneCrewRuns\wf\rx1` | W22 | `v2/verifiers/doc.py` (new) | In progress |
| kit (Sonnet) | `wf/kit`, `D:\OneCrewRuns\wf\kit` | WK0, WK00 (T45a, T38a) | `wfkit/` (new), `tests/test_wf_kit.py` | In progress |
| r03a (Sonnet) | `wf/r03a`, `D:\OneCrewRuns\wf\r03a` | W44, W33a, W23c | `v2/verdict.py`, `hook_cli.py` (Stop), new observation/measurement module | In progress |
| Main (Opus) | `wf/dev`, `wf-dev` | integrated, retest, W40-Rnn | — | — |

Files shared between branches (minor edit, plus, combined main agent): `v2/contract.py`, `step0.py`, `plan.py`, `cli.py`, `compat.py`, `pyproject.toml`.

<a id="hàng-đợi-tích-hợp"></a>

## Built-in Queues

(drum)

## Checkpoint

- 24/10 ~09:40: `wf/dev@c3ad00a` = R00. FEATURE-SCOPE born from 04 (hash 04 c1d8f8ae40cd).
- 24/10 dark (Claude, takeover and complete): 20 task feature Partial → Done with code that connects the user path + 36 new tests (W48a, W50b, W33a, W37a, W21, W26, W20, W05, W14b, W15, W23d, W49b, W32a, W30b, W24, W24b, W06, W03, W17, W44); registry +19 check, 9 case complete; manifest development frozen in `0d296fe` (307 pin); 92 task table: Done 57 · Partial 31 · Blocked 4 (`docs/wf/audit/AUDIT-92.md`); release notes 11 release (`docs/wf/release-notes/`); gate development on `0d296fe` running. Details and decisions need owner: `docs/wf/TAKEOVER-CLAUDE-2026-10-24.md` §5.
- 24/10 ~22:45 (Claude, finishing turn 2): 13 feature Partial end → Done (W12a/W18/W36 at owner's B1–B3 decision, W51 liveness, W23a three task states, W39, W11a, W46a/b, W40, W41 finding in drill, W37b host guard + counter-test E6, W01); registry: T07a/T18b/T07b/T30/T38b/T14b + 9 testcase R03/R04 complete at audit matrix; common release frame `wfkit.release_bundle` (5 T54 articles on real observation, INPUTS = external condition), drill adapter installation (RX1/RX2), provider matrix x1–x7, T55 ca, checker report pilot; manifest freezes 361 pin at `ceb46c6`; gate snapshot end runs on `ceb46c6` (`%TEMP%\wf-snapshot-gate-20261024-ceb46c6`). Table 92: Done 72 · Partial 5 · Blocked 15.
- 25/10 ~00:10 (Claude): gate snapshot `ceb46c6` 195/195 reached (1 541 test, 0 skip); 11 bundle T54 reached T54.1–T54.5 (INPUTS out); W45 real run 4/6; package handover `D:\OneCrewRuns\wf-handover-ceb46c6` test from artifact pass. Table 92: Done 73 · Partial 5 · Blocked 14.
- 25 October (Claude, rounds 3 and 4 after Codex review `a2476ab`). Fixed 4 P1 and 2 P2 findings (TAKEOVER §9.1). Bundle `c95f603` revealed T54.1 failures on R05–R08 caused by the task token “W17:”. Updated 25 scenario strings and the template rule, and aligned the gate test with the validator’s parser (delegated U1-20261025-SCN-TASKS). Verified continuation of an old root **from the package** using `legacy_continuation.py`, a gate test of the judge, and a real test with WF_PACKAGE. The manifest pinned 395 entries and was frozen again at `6366137`. The gate snapshot at `6366137` **passed 213/213 checks** (1,716 test executions, 1,351 test IDs, 0 skips). Acceptance remained refused solely because 49 items were partial and 10 were blocked. T54.1–T54.4 passed for all 11 bundles. T54.5 passed for 10/11. RP reported “comparison missing”: W45 needs checking against the new artifact and no paid provider was run. INPUTS remained external. The package at `D:\OneCrewRuns\wf-handover-6366137` passed 26/26 verification checks and 14/14 legacy continuation checks from the artifact. The first attempt was refused because the judge looked for the wrong text, which was then fixed. The real test passed. The 92-item table remained at 73 Done, 5 Partial, and 14 Blocked. Codex round-4 review, acceptance, and delivery were still outstanding.
- 25/10 (Claude, W45 re-permission by owner): W45 matrix on wheel `6366137` (`D:\OneCrewRuns\wf-w45-matrix-6366137`) 4/6 usable (codex missing CLI); bundle RP T54.1–T54.5 reached; bundle `wf-handover-6366137` rebuilt with new matrix and checked from artifact.
- 25/10 (Claude, round 5 after Codex confirmation of 3 P1 + 2 P2): P1-1 oracle package_check/legacy judge; P1-2 reply+validity of a transaction for every entry; P2-1 temporal semantics + time-to-deadline + 70% warning in authority; P2-2 mail package directory verify/ pin hash; P1-3 re-verify 92 tasks: 21 behavior errors (20 fixed with pre-fail negative control, W11b wait owner), 11 tasks added evidence [E], pilot local tool (W38b/d), bootstrap first delivery INPUTS(bootstrap) + baseline d3120c6 pin + gate CG-Rnn (refused on partial acceptance). Registry +26 checks, 14 partial→complete testcases (54/34/10), manifest 447 pins, U1-20261025-R5-* per delegation. Table 92 (single source, five distinct levels): Done 60 · Partial 29 · Blocked 3 — old table 73/5/14 was over-reported; re-verify before fix 30/61/1. Commit snapshot `c18c46e` (2.2.0.dev4); gate running `%TEMP%\wf-snapshot-gate-20261025-c18c46e`. Not yet: Codex review round 5, acceptance, delivery.
- 25/10 (Claude, turn 6 after Codex confirms 3 P1 + 1 P2 on c18c46e): P1-1 wheel dev4 missing budget_policy → watch_policy on budget_core (one deployment, v1 re-export), closure 163→87 module, script installed + test from wheel clean, check.wheel_closure on gate; P1-2 global error classification/acceptance one place in development_gate, delivery_gate fail-closed; P1-3 package check range from manifest/artifact + binding identity; P2 generator synthesized T35c (synthetic) + verify. Contractual self-determination: W11b (T19 only root workflow → old root running old semantics, tool/bundle/test updated), T26 E4 (SOL-linked, complete), T49c (reads_other_root = warning, bargaining DUPa). Registry 55/33/10, manifest 455 pin, U1-20261025-R6-* (16). Table 92: Done 61 · Partial 27 · Blocked 4. Commit snapshot `73be6ee` (2.2.0.dev5); gate c18c46e stopped (evidence of error kept at wf-dev-logs/evidence-c18c46e); gate 73be6ee running. No: Codex review, acceptance, delivery.
- 25/10 (Claude, turn 6b after gate 73be6ee): gate snapshot `73be6ee` 3 red checks (R08 w33b, R01 release_bootstrap, R01 delivery_gate; proof `D:\OneCrewRuns\wf-dev-logs\evidence-73be6ee`). Real engine error: `Control.reserve` idempotent returns the running attempt of another caller to `step` read stale → two executor bodies for one attempt; fix `engine.step` does not dispatch attempt I do not admit, counter-proof re-appears the correct order of gate (old red engine). Error harness: Producer pinned write wheel baseline to the used-log of gate → `build_source(record_used)`; guard gate unchanged. Commit `734acdc` (2.2.0.dev6), manifest 455 pin, U1-20261025-R6B-* (3). Gate 734acdc running (`%TEMP%\wf-snapshot-gate-20261025-734acdc`). Not yet: Codex review, acceptance, delivery.
- 25/10 (Claude, iteration 7 – instructions for parallel processing during the execution of 734acdc): 6 separate worktrees: A: gates for evaluating verdicts using rule release_check + testing the p90 value for content estimation; B: layer merging index on a job set + linking SKIP to generate product records; C1/C2: auditing matrix E 20 cases; D: cards with evidence and deadlines; HD-05 for Q5/Q8/Q10, reasons for each cell RP, hash hook according to phases; E: old anchors reading files from the correct project – DUPk can be read. Summary of the process, correction of reasons for cutting off at 600 characters, and link_skip one transaction. Registry 55/33/10 → 72/16/10 (17 cases completed, 12 checks still pending). Manifest: 496 pins. U1-20261025-R7-* (11). Commit integration `e61b2c2` (2.2.0.dev7). Gate 734acdc: 1 red check (p90, F2) – indicates regression from an earlier snapshot. This isn’t a new certification. Table 92 is temporarily completed: 62 done, 26 partially completed, 4 blocked (WKN done; 6 lines in WK notes updated). Branch F (T49d E5/E16 script rollback + report) is still running. The final gate is processed during the commit phase. Pending: Codex review, approval, and delivery.
- 25/10 (Claude, turn 7 — snapshot lock): branch F merged (rollback_cli exit code + rollback report + check; T49d complete); registry 73 complete / 15 partial / 10 blocked, manifest 500 pin; final snapshot `ae8a67f` (2.2.0.dev7), gate running `%TEMP%\wf-snapshot-gate-20261025-ae8a67f` (log D:\OneCrewRuns\wf-dev-logs\snapshot-gate-ae8a67f.txt). Pre-gate on e61b2c2: 141 + 73 green tests (install scenario, parallel engine, drill, bundle, compat). Pending: Codex review, acceptance, handover.
- 25/10 23:47 (Claude, turn 8 — night directive): gate `ae8a67f` HUNG (interrupted/partial: 137/266 actually run passed; evidence evidence-ae8a67f) because Codex confirmed Q5/Q8/Q10 authority errors remain in the snapshot. Branches G (Q5/Q8/Q10 authority per distinct semantics, negative control outside authority via real caller) and H (T40c E30 decides contract before/after in bundle RP) run in parallel from ae8a67f. Registry: T28 E1 links manual-run evidence, T33b records test verb ≠ owner acceptance. After merge: snapshot dev8, final gate, bundle, package, verify from artifact, morning report.
- 26/10 ~00:50 (Claude, turn 8 — lock): branches G (Q5/Q8/Q10 authority by layer; 6 fixture pins added only Q5 — U1-R8-Q5) and H (T40c E30) merged; registry 74 complete / 14 partial / 10 blocked, manifest 503 pin, U1-20261026-R8-* (10); install/scenario tests 17 green. Final snapshot `4b1b7b1` (2.2.0.dev8), gate running `%TEMP%\wf-snapshot-gate-20261026-4b1b7b1` (log D:\OneCrewRuns\wf-dev-logs\snapshot-gate-dev8.txt). Pending: Codex review, acceptance, handover.
- 26/10 03:25–04:30 (Claude): gate `4b1b7b1` 268/268 passed, 0 skip, 2 143 tests (refused only because acceptance 14/10). Bundle 10/11 pass (RP T54.5 comparison missing — old W45); R05/R07 rerun because other tasks recorded real. Package `D:\OneCrewRuns\wf-handover-4b1b7b1` (wheel c3692aa...). Table 92 born again: Done 62 · Partial 26 · Blocked 4. Check from artifact running. Not yet: Codex review, acceptance, delivery.
- 26/10 04:30–05:20 (Claude): check package from artifact PASS (verify 26/26, legacy 15/15, real test 2 OK; clean venv, `python -I`, path with spaces). Test SDK: 3 local repo not updated (dirty/conflict/force-push) → clean clone bef6476 + 9344983; two plan v2 proposed on real window by dev8 (TASK-c7ebc864..., TASK-2197a8c7...), wait for owner approve; job group v1 not in wheel. New error: console script cp1252. Morning report: docs/wf/BAO-CAO-SANG-2026-10-26.vi.md.
