<a id="feature-scope--chương-trình-workflow-chung-development"></a>

# Feature scope for the shared workflow program (development)

Generated from `docs/wf/sources/04-TASKS.vi.md` (sha256 c1d8f8ae40cd) and `wfkit/development-testcases.json` (acceptance status per testcase; `python -m wfkit.development_gate list`). Status: `complete` = has evidence table per [E]; `partial` = has regression check, acceptance matrix, and full negative control of T-case not individually certified; `blocked` = needs real provider, pilot, or owner (outside development). R00 is checked by separate gate `wfkit/gate.py R00` (acknowledged PASS 24/10, D:\OneCrewRuns\wf-dev-logs\cg-r00).

## R00

| Task | Deliverable (abridged from 04) | Testcase | Registry status | Existing checks | Gap |
|---|---|---|---|---|---|
| WK0 | Work in proposal step, before approval (03 §6). Program kit framework: kit-guard (manifest sha256, only … | T38a | R00 gate (wfkit/gate.py R00) |  |  |
| WK0 | Work in the proposal step, before approval (03 §6). Program kit framework: kit-guard (manifest sha256, only … | T39 | complete | program_transition, snapshot_gate |  |
| WK00 | R00 Checker: T09a, T13a, T13b, T20, T33a, T45a, T48a, T49a, T49b | — | — | — | Verification kit (WK*) or investigation: no separate T-case |
| W03 | Decision Record (real subject, grounds, evidence, scope, validity); `interventions` on wheel; refusal ... | T20 | R00 gate (wfkit/gate.py R00) | test_wf_decisions |  |
| W03 | Decision Record (real subject, grounds, evidence, scope, validity); `interventions` on wheel; refusal ... | T16a | complete | engine, r04a_authority, t20_reply_guard |  |
| W11a | Event type registry on old version anchor seen (00 §6.1): only write class 0 (keep all old fields, same type) or class A to... | T13a | R00 gate (wfkit/gate.py R00) | test_wf_events |  |
| W12a | Check plan name before writing (reject `:`, path character, drive type, absolute path) at all creation lines; ... | T48a | R00 gate (wfkit/gate.py R00) | test_wf_plan_names |  |
| W46a | Read-only command `compat scan` in wheel: each root anchor `plan:` has three properties (retention, readable old version, ... | T49a | R00 gate (wfkit/gate.py R00) | test_wf_compat_scan |  |
| W27a | The error message from the advisor is of the following type: it cannot be used, it’s past the time limit, or there’s an error in the schema. The error message includes the verdict `inconclusive` along with the reason for the error, etc. | T09a | R00 gate (wfkit/gate.py R00) | test_wf_advisor_errors |  |
| W40 | Packaging and installation checker, reused for all releases: necessary modules to the wheel (or separate new modules to ... | T33a | R00 gate (wfkit/gate.py R00) | test_wf_packaging |  |
| W41 | Rehearsal framework for upgrade, rollback and roll-forward on windows clone, reused for all releases; at R00 is 2.1 → ... | T13b | R00 gate (wfkit/gate.py R00) | test_wf_rollback |  |
| W41 | Rehearsal framework for upgrade, rollback and roll-forward on windows clone, reused for all releases; at R00 is 2.1 → ... | T49b | R00 gate (wfkit/gate.py R00) | test_wf_rollback |  |

## R01

| Task | Deliverable (abridged from 04) | Testcase | Registry status | Existing checks | Gap |
|---|---|---|---|---|---|
| WK01 | R01 Tester: T24a, T27, T33b, T38b, T42, T50a, T50b, T54a | — | — | — | Verification kit (WK*) or investigation: no separate T-case |
| W47 | Propose just enough at step 0: a priority plan, the results before – after, the basis for choosing the least impactful plan that is sufficient ... | T50a | partial | r01_step0_proposal, r01_step0_compat, w47_proposal_binding | acceptance-audit |
| W23a | Handover report per acceptance (HD-31) and minimal `plan present` (P1.2): one page generated from ledger, no calls … | T42 | partial | r01_report | acceptance-audit |
| W23a | Handover report per acceptance (HD-31) and minimal `plan present` (P1.2): one page generated from ledger, no calls … | T24a | partial | r01_report | acceptance-audit |
| W23a | Handover report per acceptance (HD-31) and minimal `plan present` (P1.2): one page generated from ledger, no calls … | T38b | complete | r01_report, t38b_task_states |  |
| W30a | A decision card schema (REQ/CREQ/`decisions`): problem, selection, proposal, proof, scope, right landmark... | T50b | partial | r01_card, w30a_card_grant | acceptance-audit |
| W31a | Survey/PoC at step 0 has ceiling, end condition, read-only range; unknown write `affected`, `required_by`... | T27 | partial | r01_step0_survey, survey_worker, w31a_unknown_scope | acceptance-audit |
| W40-R01 | Release R01: new module to the wheel, script R01 runs from the installation with module boundary check of T33a; takes place on the ... | T54a | partial | installed_features, release_bundle, upgrade_drill, w41_guard_swap, release_bootstrap, delivery_gate | release-evidence |
| W40-R01 | Release R01: new module to the wheel, script R01 runs from the installation with module boundary check of T33a; takes place on the ... | T33b | partial | installed_features, installed_r00_scenarios, release_bundle | release-evidence |

## R02

| Task | Deliverable (abridged from 04) | Testcase | Registry status | Existing checks | Gap |
|---|---|---|---|---|---|
| WK02 | R02 Checker: T35a, T46a, T51a, T51b, T54b | — | — | — | Verification kit (WK*) or investigation: no separate T-case |
| W23b | Record outcome (A1, same format `learning.outcome`) for all outcomes, interventions (A4, `control.intervention` ... | T35a | partial | r02_outcome, w23b_outcome_window | acceptance-audit |
| W23b | Record outcome (A1, same format `learning.outcome`) for all outcomes, interventions (A4, `control.intervention` ... | T46a | partial | r02_resume | acceptance-audit |
| W48a | Context recorded during `context.entry` event (class A) on anchor, no table added or version changed... | T51a | complete | r02_context, context_wiring |  |
| W48b | Two contextual retrieval scopes by a mechanism: project (private data) and general (generalized content, ... | T51b | partial | r02_retrieval, r02_boundaries | acceptance-audit |
| W40-R02 | R02 release: follow the general process of T54 (frame W40, W41 in R00) for the part of R02; new class A... | T54b | partial | installed_features, upgrade_drill | release-evidence |

## R03

| Task | Deliverable (abridged from 04) | Testcase | Registry status | Existing checks | Gap |
|---|---|---|---|---|---|
| WK03 | R03 Checker: T12, T15b, T35d, T36b, T41a, T41b, T43a, T43b, T43c, T47a, T54c | — | — | — | Verification kit (WK*) or investigation: no separate T-case |
| W44 | `verdict.run_started` (P1.1): write start event when `verdict run` starts; Stop hook considers the marker running... | T41a | complete | r03a_run_started, t41_gaps |  |
| W44 | `verdict.run_started` (P1.1): write start event when `verdict run` starts; Stop hook considers the marker running... | T41b | complete | r03a_run_started |  |
| W33a | Observe the source: adapter declaration capability (start, stop, pause at safe point, isolation, measurement, recovery); record ... | T15b | complete | hold_report, observation_integration, r03a_executors, shared_worker_ports |  |
| W32a | Baseline estimates in intervals, written once immediately after `plan.approved` by `estimate.baseline` event (class A; ... | T36b | complete | estimates, r03a_executors, t36b_additional_u2, t36b_cli, t36b_gaps, t36b_time, exceptions, t43c_quiet |  |
| W23c | Effectiveness measurements taken from the ledger using the v1 evaluation function via adapter (02, TD27): time to output, rework, decision... | T35d | complete | r03a_metrics, t35_gaps, t35d_handover_findings |  |
| W24 | Three private states `verified` / `accepted` / delivered notifications (HD-31); correct one notification for each event ... | T12 | complete | exceptions, installed_notifications, t12_gaps |  |
| W24 | Three private states `verified` / `accepted` / delivered notifications (HD-31); correct one notification for each event ... | T43a | complete | exceptions, installed_notifications, t43a_channels |  |
| W24b | Exceptional message (purposefully changed compared to the old W24), written with `notice.exception` (class A) so that outbox v1 reads from... | T43c | complete | estimates, exceptions, t43_gaps, t43c_quiet |  |
| W30b | The answer is recorded correctly (A6, no changes in state). This involves the command to read and the command to respond to the questions in the wheel… | T47a | complete | questions, t47_gaps, t47a_answers |  |
| W30b | The answer is recorded correctly (A6, no changes in state). This involves the command to read and the command to respond to the questions in the wheel… | T43b | complete | exceptions, installed_notifications, questions, t43_gaps |  |
| W40-R03 | R03 release: according to the general process of T54 (frame W40, W41 in R00) for the part of R03; `verdict.run_started`, ... | T54c | partial | installed_notifications, upgrade_drill | release-evidence |

## R04

| Task | Deliverable (abridged from 04) | Testcase | Registry status | Existing checks | Gap |
|---|---|---|---|---|---|
| WK04a | R04 checker, right group and plan: T02, T03, T04a, T16a, T17a, T19, T21, T36a, T37 | — | — | — | Verification kit (WK*) or investigation: no separate T-case |
| WK04b | R04 tester, status group and compatible: T05, T25, T26, T32, T48b, T49c, T49d, T54d | — | — | — | Verification kit (WK*) or investigation: no separate T-case |
| W01 (S) | Answer: map each `authority` field of v1 (`edit`, `commands`, `local_branches`, `branch_at`, ... | — | — | — | Verification kit (WK*) or investigation: no separate T-case |
| W02 | The root contract has permissions to grant (write, command, branch, test fix, budget/deadline ceiling, self-determination list); lint and ... | T17a | complete | r04a_authority, w02_effective_authority |  |
| W02 | The root contract has permissions to grant (write, command, branch, test fix, budget/deadline ceiling, self-determination list); lint and ... | T16a | complete | engine, r04a_authority, t20_reply_guard |  |
| W02 | The root contract has permissions to grant (write, command, branch, test fix, budget/deadline ceiling, self-determination list); lint and ... | T37 | partial | engine, r04a_authority, t37_child_acceptance | acceptance-audit |
| W04 | Internal plan revision (`plan.revised`) separated from contract revision; no approval is required in permissions | T16a | complete | engine, r04a_authority, t20_reply_guard |  |
| W04 | Internal plan revision (`plan.revised`) separated from contract revision; no approval is required in permissions | T03 | complete | control_core, engine, metered_verifier, root_budget, t03_gaps, w10_allocation |  |
| W05 | Classify change acceptance (HD-04) and detect weakness of checker through hash/manifest | T21 | complete | acceptance_change, engine |  |
| W05 | Classify change acceptance (HD-04) and detect weakness of checker through hash/manifest | T19 | complete | engine, t19_counterexamples, t19_gaps, test_integrity, w05_acceptance_change |  |
| W06 | Three node states; dependency declaration `requires`; state - based "run - qualified" function | T05 | complete | engine, failed_dependency, w06_t05_evidence |  |
| W06 | Three node states; dependency declaration `requires`; state - based "run - qualified" function | T37 | partial | engine, r04a_authority, t37_child_acceptance | acceptance-audit |
| W10 | Budget and deadline not reset past chia/retry/restart; close the hole "lock another then new budget" in the same ... | T03 | complete | control_core, engine, metered_verifier, root_budget, t03_gaps, w10_allocation |  |
| W10 | Budget and deadline not reset past chia/retry/restart; close the hole "lock another then new budget" in the same ... | T32 | complete | control_core, namespace, plan_binding, root_budget, root_writer, w12b_cross_root_writer |  |
| W11b | Version workflow and capability deployed in root; plan schema 2 keeps semantics | T25 | complete | events, namespace, v2_trust_fixes, w05_acceptance_change, w11b_schema2_integrity |  |
| W12b | One source of approval (SOL linked as solution revision); one writer per root; namespace according to the project (A8): … | T26 | complete | installed_solution_link, solution_link, t26_e4_one_source, w12b_cross_root_writer |  |
| W12b | One source of approval (SOL linked as solution revision); one writer per root; namespace according to the project (A8): … | T32 | complete | control_core, namespace, plan_binding, root_budget, root_writer, w12b_cross_root_writer |  |
| W12b | One source of approval (SOL linked as solution revision); one writer per root; namespace according to the project (A8): … | T48b | complete | namespace, plan_binding |  |
| W46b | `compat scan` extension for anchor `plan-ns:` (freeze when rollback), duplicate name, B1 (active plan pointing to root version... | T49c | complete | namespace_compat, w46b_t49c_evidence |  |
| W13 (S) | Answer: engine for R04 sequential slice (model node/edge/generation of delivery, `parallel.ready_batch`... | — | — | — | Verification kit (WK*) or investigation: no separate T-case |
| W14a | Root runs tasks sequentially by the selected engine, dependency by state (HD-15), a slot. Thin layer joins the ... | T04a | complete | engine, engine_cli, installed_native, native_executor |  |
| W14a | Root runs tasks sequentially by the selected engine, dependency by state (HD-15), a slot. Thin layer joins the ... | T16b | partial | candidate_handoff, candidate_reviewer, native_executor, observed_handoff | acceptance-audit |
| W14a | Root runs tasks sequentially by the selected engine, dependency by state (HD-15), a slot. Thin layer joins the ... | T17b | partial | findings_integration, retention_integration | acceptance-audit |
| W31b | Unknown in execution have `affected`, `required_by`, solving subject; keep local or global on engine week... | T02 | complete | installed_unknowns, runtime_unknowns |  |
| W32b | Field estimate (approximate) for the task of internal planning; ceiling each task; division law (divided when exceeding the ceiling; the ... | T36a | complete | t36a_scenario, task_caps |  |
| W40-R04 | R04 release: follow the general procedure of T54 (frame W40, W41 in R00) for the part of R04; new root bearing anchor... | T54d | partial | installed_native, upgrade_drill | release-evidence |
| W40-R04 | R04 release: follow the general procedure of T54 (frame W40, W41 in R00) for the part of R04; new root bearing anchor... | T49d | partial | namespace_compat, upgrade_drill | acceptance-audit |

## R05

| Task | Deliverable (abridged from 04) | Testcase | Registry status | Existing checks | Gap |
|---|---|---|---|---|---|
| WK05a | R05 checker, evidence and finding group: T06, T07a, T11, T15a, T17b, T22, T24b, T28, T31, T38c | — | — | — | Verification kit (WK*) or investigation: no separate T-case |
| WK05b | R05 checker, correction ring group, decision, integration: T04c, T08a, T16b, T16c, T17c, T18a, T18b, T29, T43d, T47c, ... | — | — | — | Verification kit (WK*) or investigation: no separate T-case |
| W07 | Receipt adds input, configuration, environment; stale states the correct change | T06 | partial | evidence_binding, candidate_adapters, candidate_reuse_counter | acceptance-audit |
| W08 | The basis for re - use of evidence is recorded; the basis is only `scope.neutral` declared or based on the act with the certificate of ... | T22 | partial | evidence_binding, candidate_reuse_counter, handoff_reuse | acceptance-audit |
| W09 | Retention: local ref keeps tree and blob that evidence reference; no push; no self-deleting ref, only owner... | T31 | partial | retention, retention_integration | acceptance-audit |
| W16 | Node prepares test from acceptance before implementation | T04c | complete | test_preparation |  |
| W17 | Findings register for plan v2 (A3; the "no new gate" part of proposal `DE-XUAT-LO3-A3-A5` not followed, due to HD-25 … | T28 | partial | findings, adapter_findings, register_v1_guard, register_v1_guard_p6 | acceptance-audit |
| W17 | Finding register for plan v2 (A3; the "no gate" section of proposal `DE-XUAT-LO3-A3-A5` is not followed, because HD-25 … | T07a | complete | findings, findings_integration, adapter_findings, finding_scope, repair_tasks, t04d_finding_holds_branch, t11_integration_finding, t07a_e14_request_holds |  |
| W18 | Affect range by dependency + read/write range; keep branch (sequential: not running affected task; ... | T07a | complete | findings, findings_integration, adapter_findings, finding_scope, repair_tasks, t04d_finding_holds_branch, t11_integration_finding, t07a_e14_request_holds |  |
| W18 | Affect range by dependency + read/write range; keep branch (sequential: not running affected task; ... | T15a | complete | finding_scope, hook_holds_generation |  |
| W18 | Affect range by dependency + read/write range; keep branch (sequential: not running affected task; ... | T17b | partial | findings_integration, retention_integration | acceptance-audit |
| W18 | Affect range by dependency + read/write range; keep branch (sequential: not running affected task; ... | T16b | partial | candidate_handoff, candidate_reviewer, native_executor, observed_handoff | acceptance-audit |
| W19 | Repair task; restart previous corrupted shift, then affected part; disable by generation | T38c | complete | repair_tasks |  |
| W19 | Repair task; restart previous corrupted shift, then affected part; disable by generation | T11 | complete | engine, candidate_handoff, candidate_reviewer, t11_integration_finding |  |
| W19 | Repair task; restart previous corrupted shift, then affected part; disable by generation | T18a | complete | recovery_policy, t18a_blocker, w20_ceiling |  |
| W19 | Repair task; restart previous corrupted shift, then affected part; disable by generation | T16b | partial | candidate_handoff, candidate_reviewer, native_executor, observed_handoff | acceptance-audit |
| W51 | Do not mistakenly stop progressing. Split shared part of `progress.observe` (iterative counting by hash result... | T18b | complete | progress, t18b_liveness |  |
| W20 | Nonprogressive repair loop → self-diagnosis, replan in right, or evidenced blocker | T18a | complete | recovery_policy, t18a_blocker, w20_ceiling |  |
| W21 | Built - in node: green unit with red integration is not root yet `verified` | T11 | complete | engine, candidate_handoff, candidate_reviewer, t11_integration_finding |  |
| W23d | Handover by finding: report and `plan present` list open findings taken from register (W17), findings ... | T24b | partial | findings_report | acceptance-audit |
| W26 | Decision class by rules: `SKIP`/`DEFER`/`REVIEW`/`HOLD` with reasons, evidence, scope, validity; cache ... | T29 | complete | review_dispatch, installed_review_dispatch, review_optional_cli |  |
| W26 | Decision class by rules: `SKIP`/`DEFER`/`REVIEW`/`HOLD` with reasons, evidence, scope, validity; cache ... | T16c | complete | review_dispatch, review_optional_cli, review_policy, runtime_unknowns, w26_t16c_evidence |  |
| W30c | Pressing answer to status on root `plan-ns:`: answer "stop" closes root for a reason (`plan.closed`, class... | T47c | complete | answer_effects, answer_atomicity |  |
| W30c | Pressing answer to status on root `plan-ns:`: answer "stop" closes root for a reason (`plan.closed`, class... | T43d | complete | answer_effects, answer_atomicity |  |
| W37a | Reconcile minimum within the correction sequence: command with unknown result (crash after dispatch, before receipt) ... | T08a | complete | node_actions_cli, installed_node_actions, metered_verifier, t08a_reconcile, t08a_faults |  |
| W40-R05 | R05 release: according to the general process of T54 (frame W40, W41 in R00) for the part of R05; class B event (`HOLD`, ... | T54e | partial | installed_native, installed_node_actions, upgrade_drill | release-evidence |

## R06

| Task | Deliverable (abridged from 04) | Testcase | Registry status | Existing checks | Gap |
|---|---|---|---|---|---|
| WK06 | R06 Tester: T52a, T52b, T54f | — | — | — | Verification kit (WK*) or investigation: no separate T-case |
| W49a | Incident in root: concatenation finding, attempts, hypotheses rejected; discrimination red test purposely, lip error ... | T52a | complete | installed_node_learning, node_learning, r06_learning |  |
| W49b | Lesson after editing checked, before root ends: project keeps position, revision, test; common version is application ... | T52b | complete | installed_node_learning, r02_boundaries, r06_learning, t52b_lesson_limits, w49b_t52b_evidence |  |
| W40-R06 | R06 release: according to the general process of T54 (frame W40, W41 in R00) for the part of R06; `learning.incident`, ... | T54f | partial | installed_features, upgrade_drill | release-evidence |

## R07

| Task | Deliverable (abridged from 04) | Testcase | Registry status | Existing checks | Gap |
|---|---|---|---|---|---|
| WK07 | R07 Tester: T53a, T53b, T54g | — | — | — | Verification kit (WK*) or investigation: no separate T-case |
| W50a | Issue → suspect description: find string, route, symbol, recent changes; incremental project map; associated lesson ... | T53a | complete | installed_localization, r07_localization, w50a_t53a_evidence |  |
| W50b | Image issue: reads image only when provider declares capability vision; otherwise keeps text flow and does not declare capability vision.... | T53b | complete | installed_localization, issue_provider, r07_localization |  |
| W40-R07 | R07 release: according to the general process of T54 (frame W40, W41 in R00) for the part of R07 | T54g | partial | installed_localization, upgrade_drill | release-evidence |

## R08

| Task | Deliverable (abridged from 04) | Testcase | Registry status | Existing checks | Gap |
|---|---|---|---|---|---|
| WK08 | R08 Tester: T01, T04b, T04d, T07b, T08b, T15c, T30, T54h | — | — | — | Verification kit (WK*) or investigation: no separate T-case |
| W14b | DAG in parallel: multiple slots pass `ready_batch` after one slot has been right (W14a); independent part runs on when a... | T04d | complete | parallel_engine, parallel_native, t04d_finding_holds_branch |  |
| W15 | Review and test run on fixed snapshots; code continues on other versions | T04b | complete | candidate_adapters, parallel_engine, review_snapshot, review_snapshot_integration, w15_evidence |  |
| W15 | Review and test run on fixed snapshots; code continues on other versions | T01 | complete | parallel_engine, review_snapshot, w15_evidence |  |
| W33b | Full interface executor: stop, pause at safe point, isolate, recovery according to declared capability (W33a); ... | T15c | complete | managed_executor, managed_hold, w33b_t15c_evidence |  |
| W36 | Generation; late or duplicate results are recorded and ignored; pause at safe point for worker to be managed | T07b | complete | parallel_engine, managed_executor, managed_hold, engine_managed, findings, finding_scope, t04d_finding_holds_branch, t11_integration_finding, hook_holds_generation, t07b_e16_continuation |  |
| W37b | Durable intent, idempotency, reconcile over four crash points; restore other checkpoints booting automatically after reboot | T08b | complete | managed_executor, node_actions_cli, t08b_crash_before_dispatch, t08b_no_exactly_once, engine_managed |  |
| W37b | Durable intent, idempotency, reconcile over four crash points; restore other checkpoints booting automatically after reboot | T30 | complete | managed_executor, node_actions_cli, engine_managed, host_checkpoint, host_v1_guard, t08b_crash_before_dispatch, t30_counterexamples |  |
| W40-R08 | R08 release: follow the general procedure of T54 (frame W40, W41 in R00) for the part of R08; new pause (class B) only... | T54h | partial | installed_native, upgrade_drill | release-evidence |

## RP

| Task | Deliverable (abridged from 04) | Testcase | Registry status | Existing checks | Gap |
|---|---|---|---|---|---|
| WKP | Test Set RP: T40a, T40b, T40c, T54i | — | — | — | Verification kit (WK*) or investigation: no separate T-case |
| W43 | Reviewer and advisor by provider (P1.0): contract declaration `provider` (`claude`, `codex`, `kiro`) accompanied by ... | T40a | complete | rp_providers, metered_verifier, candidate_reviewer |  |
| W43 | Reviewer and advisor by provider (P1.0): contract declaration `provider` (`claude`, `codex`, `kiro`) accompanied by ... | T40b | blocked | finalgate, provider_matrix, rp_providers | acceptance-audit |
| W45 | Check real provider matrix (R3): run each cell of the provider matrix × roles (`claude`, `codex`, `kiro` × ... | T40b | blocked | finalgate, provider_matrix, rp_providers | acceptance-audit |
| W40-RP | Release RP: follow the general procedure of T54 (frame W40, W41 in R00) for the part of RP; deliver the verified subset truth... | T54i | partial | release_check, upgrade_drill | release-evidence |
| W40-RP | Release RP: follow the general procedure of T54 (frame W40, W41 in R00) for the part of RP; deliver the verified subset truth... | T40c | partial | release_check, finalgate | acceptance-audit |

## RX1

| Task | Deliverable (abridged from 04) | Testcase | Registry status | Existing checks | Gap |
|---|---|---|---|---|---|
| WKX1 | Test Set RX1: T14a, T23, T54j | — | — | — | Verification kit (WK*) or investigation: no separate T-case |
| W22 | Adapter check for v2's output document form verifier (source, structure, link/ID); adapter block core exceeds ... | T14a | complete | candidate_adapters, rx1_core, rx1_doc |  |
| W22 | Adapter check for v2's output document form verifier (source, structure, link/ID); adapter block core exceeds ... | T23 | complete | rx1_core |  |
| W40-RX1 | Release RX1: follow the general procedure of T54 (frame W40, W41 in R00) for adapter documentation; early-late rehearsals ... | T54j | partial | installed_adapters, installed_features, upgrade_drill | release-evidence |

## RX2

| Task | Deliverable (abridged from 04) | Testcase | Registry status | Existing checks | Gap |
|---|---|---|---|---|---|
| WKX2 | Test Set RX2: T14b, T54k | — | — | — | Verification kit (WK*) or investigation: no separate T-case |
| W39 | Adapter controls for data output (schema, control, sample) and operation (pre/postcondition, receipt, reconcile); ... | T14b | complete | rx2_adapters, candidate_adapters, t14b_same_core |  |
| W40-RX2 | Release RX2: follow the general procedure of T54 (W40, W41 frame at R00) for data and operation adapter; artifact... | T54k | partial | installed_adapters, installed_features, upgrade_drill | release-evidence |

## KN

| Task | Deliverable (abridged from 04) | Testcase | Registry status | Existing checks | Gap |
|---|---|---|---|---|---|
| WKN | Release checker built-in: T36c, T46b, T47b. Each part runs when the build has two releases of it | — | — | — | Verification kit (WK*) or investigation: no separate T-case |

## PL

| Task | Deliverable (abridged from 04) | Testcase | Registry status | Existing checks | Gap |
|---|---|---|---|---|---|
| WKPL | Pilot and terminal port tester: T14c, T35b, T35c, T45b, T45c, T45d, T45e, T40d, T55a | — | — | — | Verification kit (WK*) or investigation: no separate T-case |

## PL-A

| Task | Deliverable (abridged from 04) | Testcase | Registry status | Existing checks | Gap |
|---|---|---|---|---|---|
| W38b | PL-A: The first 3 real jobs (code, document) chosen by the owner, on the isolated installation (venv + state-root ... | T35b | blocked | pilot_report | release-evidence |
| W38b | PL-A: The first 3 real jobs (code, document) chosen by the owner, on the isolated installation (venv + state-root ... | T45b | blocked | finalgate | external-pilot |

## PL-B

| Task | Deliverable (abridged from 04) | Testcase | Registry status | Existing checks | Gap |
|---|---|---|---|---|---|
| W38c | PL-B: enough at least 10 real jobs accumulated, there is at least one data job and one operational job; reviewer different firms ... | T35c | blocked | pilot_report | release-evidence |
| W38c | PL-B: enough at least 10 real jobs accumulated, there is at least one data job and one operational job; reviewer different firms ... | T14c | blocked |  | external-pilot |
| W38c | PL-B: enough at least 10 real jobs accumulated, there is at least one data job and one operational job; reviewer different firms ... | T45c | blocked | finalgate | external-pilot |

## KET

| Task | Deliverable (abridged from 04) | Testcase | Registry status | Existing checks | Gap |
|---|---|---|---|---|---|
| W38d | Compare pilot evidence with final artifact (03 §5.2), then allow all gates running on the final artifact to use the results … | T45e | blocked | finalgate, t55_cases | acceptance-audit; external-pilot |
| W38d | Compare pilot evidence with final artifact (03 §5.2), then allow all gates running on the final artifact to use the results … | T55a | blocked | finalgate | external-pilot |

<a id="ngoài-chương-trình-hoãn-theo-nguồn"></a>

## Out of show (deferred to source)

RD, RR, RL (04 "Delay: conditional branch" entries), and Digital Twin are not included in this development.
