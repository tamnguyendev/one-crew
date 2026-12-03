<a id="task-breakdown--chương-trình-workflow-chung-wf-chia-theo-release"></a>

# Shared workflow program (WF) — tasks by release

**Status.** All tasks are in the `thiết kế` (design) state. They have been defined but work has not started. Revision 3 (23 October) groups them by roadmap release (R00–R08, RP and RX, see @0) and incorporates findings F1–F6 from the 23 October review (see @1). It supersedes revision 2’s WF-M1–WF-M5 milestone sequence. The [mapping at the end](#ánh-xạ-62-id-task-cũ) covers all former task IDs.
- **One program authorization and one final acceptance decision** (see @0). Each release defines a delivery scope. Delivering a trial build, passing a release gate or passing an integration check does not trigger a new approval or request. Work starts after program contract approval. The exception is WK0, which is written during submission because its SHA-256 digest belongs in the contract.
- This is an **internal plan**. After program approval the coordinator may split, merge or reorder tasks, or reorder releases within their dependencies (Q1), without further approval. The coordinator must log the reason and preserve the acceptance criteria, granted authority, total budget and mandatory gates (see @0).
- A task need not correspond to a single agent or model call. The worker chooses how to perform the task (Q3).
- Estimates give a range of execution times for one worker. The proposed two-hour cap per task (HD-13) is to be reassessed in the pilot. It is not a benchmark. If the upper estimate equals the cap, the “Stop or split when” column must explain how to split the task.
- No task resets the budget or deadline (HD-14).

<a id="quy-ước-chung"></a>

## General conventions

**Dependency on the verification kit.** Each implementation task depends, possibly transitively, on the kit containing its definition-of-done (DoD) test cases. Those cases must be executable before implementation begins (HD-39). Each release has its own kit (WKnn).
- Preparing tests depends only on the acceptance criteria, so kit preparation can proceed alongside investigation and work on other releases.
- Independent review starts on the release’s `produced` artifact (HD-16). It need not wait for every program task to finish.

**Evidence by change type (HD-39).** Each test-case part in [05](05-TESTCASES.en.md) declares one of the four types below. Each type has its own evidence requirements.

| Change type | Required evidence | Insufficient evidence |
|---|---|---|
| `sửa lỗi` (bug fix) | The assertion fails on the **unfixed** code for the specified defect (its behavior or error message), then passes on the fixed commit’s artifact. | An import failure, missing environment, broken harness or infrastructure timeout. |
| `năng lực mới` (new capability) | The assertion passes on the implementation and fails on at least one negative control that violates that specific assertion, such as a mutant or a stub that returns the wrong value. | A missing module, or a passing fixture without a negative control. |
| `tái sử dụng/hồi quy` (reuse or regression) | Existing component tests pass before and after. For a new connection, an integration test must pass when wired correctly and fail when miswired or when the reused function is never called. | Forcing an already correct baseline to fail, or copying logic into another module and calling it reuse. |
| `kiến trúc/tài liệu` (architecture or documentation) | A specified check, such as a review against stated criteria or a script, detects a deliberately introduced violation. | A claim that the review was done without criteria or a negative control. |

- Classify an import, environment, harness or infrastructure failure as ERROR. It counts as neither an assertion failure nor a pass.
- A kit self-test checks that the verifier rejects both an incomplete fix and an overbroad fix. That evidence establishes the quality of the kit. The product still needs its own evidence.

**Common definition of done for implementation tasks**
1. Every test-case part meets the evidence requirement for its change type on the artifact from that commit.
2. Existing tests for affected components show no new failures (see “Reuse” and @0). Record known baseline failures separately.
3. The component documentation and CHANGELOG describe the new behavior accurately.
4. Record task decisions as specified in HD-05. In transitional mode, use the program decision log.
5. Reusing a v1/v2 component requires neither a rewrite nor a failing baseline. Its existing tests must pass. Any new wiring must pass an integration check that also detects incorrect wiring.
6. Run the release’s packaging task (W40-Rnn, or W40 and W41 for R00) after all other tasks **in that release**. Packaging must finish before delivery.

**Do not mark done when:**
- the evidence required for the change type is missing;
- the evidence comes from a different artifact;
- the test case was weakened or the implementation worker modified the verification kit;
- an ERROR was counted as a pass or an assertion failure;
- a mock was counted as integration evidence.

Completing a task does not make the release deliverable. The release must pass its own delivery gate (see @0).

**Evidence to collect for every implementation task.** Record the commit, artifact, verification receipt (including the kit hash or manifest), tests run and their results, and the decision record.

**Definition of done for investigation tasks (S)**
- Answer the question with evidence or identify the blocker (HD-10).
- Time-box the investigation. It is read-only and permits no installation or paid model call.
- Record the result in source document 00, 01 or 02 with a file and line reference (`file:dòng`).
- A conclusion that contradicts the initial hypothesis still counts as a successful investigation.

**Definition of done for verification-kit tasks (WK)**
- Make every test-case part for the release executable. Require the evidence specified for its change type in the table above.
- Self-test the verifier. For bug fixes and new capabilities it must catch both an incomplete fix and an overbroad one. For reuse or regression it must catch incorrect wiring.
- An ERROR does not count as a failing assertion.
- Register the kit and its SHA-256 manifest with kit-guard (WK0). After the freeze, only additions with recorded provenance are allowed.
- Each kit command must finish within 50 minutes on this machine. The v2 limit is 60 minutes per command, after which a timeout yields `inconclusive`. If the kit exceeds its time allowance, split it into two commands in the same release. Keep every case in its original release.
- Mocks are allowed for parts labeled “interface or authority only.” Integration checks must exercise the real components.
- Leave product code untouched.
- The coordinator or a kit worker prepares the kit. The release’s implementation worker may not do so.

**Default stopping conditions for every task.** The “Stop or split when” column specifies the defaults or adds task-specific conditions.
1. When the commit artifact meets the DoD, stop. Put optional improvements outside the acceptance criteria in the backlog.
2. At the time limit, stop at a safe point, record completed work and evidence, and split the task as the column specifies (Q1, no new approval required).
3. If evidence shows a blocker (missing authority, a blocking unknown or an environment failure), hold dependent work and continue independent work. Ask the owner only for U1–U4 decisions.
4. If the proposed function cannot be reused, document why and replan within the existing grant. Do not build a second engine or store.

**Who owns each test-case part?** Every part has exactly one owner from the following four categories.
- **Task DoD.** Listed first under “Test cases before implementation.” The part must pass by task completion. Every other task under “Required capabilities” must be a direct or transitive prerequisite of the owning task. The task under test may itself appear there.
- **Pilot entry gate** (PL-A or PL-B). Listed after “entry gate.” The part must pass before the stage starts and cannot require that stage’s task or any of its dependants.
- **Release delivery gate** (CG-Rnn) or **final gate** (CG-KET). See the gates table below. A shared check covering multiple tasks in one release runs after all the tasks it requires have finished.
- **Integration check** (KN-…). The part requires capabilities from two releases, neither of which is an ancestor of the other. It runs when the build includes both releases. The final gate requires it. Neither release owns it as a task DoD or delivery gate. Tasks that supply capabilities to someone else’s part list it after “shared check.” Each implementation task owns at least one DoD part of its own. K-DOD verifies this (see @0).

**Release dependencies.** Tasks and test-case parts in release X may require only tasks in X or its ancestor releases. An earlier release cannot implicitly depend on a later one, and a program release cannot depend on a deferred branch. K-REL checks this. “Dependencies” names individual tasks. A dash means none.

---

<a id="release-và-dependency"></a>

## Releases and dependencies

This table must match the roadmap in both directions (K-REL, see @0). RX has two independently deliverable slices, RX1 for documents and RX2 for data and operations. R00’s P0 and P0b are two contracts already in progress outside this task list.

| Release | Type | Prerequisites | Deliverable | Gate |
|---|---|---|---|---|
| R00 | release | — (P0/P0b are outside WF) | The WF portion provides an event-type registry, plan-name validation, `compat scan` for `plan:` roots, typed advisor errors and decisions attributed to the correct actor. Package the release and rehearse the 2.1 → 2.2.x upgrade on a ledger copy. The separate P0/P0b contracts cover the rest of R00. | CG-R00 |
| R01 | release | R00 | A short step 0 produces one evidence-backed proposal sized to the need, a common decision card, a time-boxed investigation, `plan present` and a handover organized by acceptance criterion. | CG-R01 |
| R02 | release | R00 | Update context during work with sources and trust labels. Use one mechanism for two knowledge scopes. Record outcomes and interventions and produce a continuation package. | CG-R02 |
| R03 | release | R00, R01 | Record `verdict.run_started` and four possible outcomes, sourced observations, the baseline, remaining and additional work, and the basis for the ETA. Notify the owner when action is needed and report exceptions. Record answers with the selected option (R05 applies them to state). Derive metrics from the ledger. | CG-R03 |
| R04 | release | R00 | Keep the grant and internal plan in one root. Run tasks sequentially according to state, scope each unknown and preserve the budget. Use the `plan-ns:` namespace, one approval source and one writer. | CG-R04 |
| R05 | release | R04, R03 | Prepare checks before implementation. Tie findings to their artifacts. Fix the failing case first, then check affected cases. Detect repair loops that make no progress without stopping productive work. Make review decisions by rule, reconcile before retrying and apply answers as state changes on the `plan-ns:` root. | CG-R05 |
| R06 | release | R02, R05 | Link an incident to its finding, attempts and rejected hypotheses. Once the fix is verified, its lesson is available even while the root is still running. | CG-R06 |
| R07 | release | R02 | From an issue image or description, list candidate files or methods, the evidence for each and the next check. Report insufficient data when appropriate. | CG-R07 |
| R08 | release | R03, R04, R05 | Run development, testing and review in parallel on a DAG. Review fixed snapshots, track generations and handle late results. Provide the full executor interface and persist intent across crashes. | CG-R08 |
| RP | release | R00 | Run reviewers and advisors through read-only provider CLIs (Claude, Codex and Kiro) with the provider and model pinned. Exercise all six matrix cells in real runs. | CG-RP |
| RX1 | release | R00 | For documents, adapters check sources, structure, links and IDs using the v2 verifier interface. The core enforces the adapter’s authority limit. | CG-RX1 |
| RX2 | release | R00, RX1 | For data and operations, provide schema, reconciliation and sampling checks, preconditions, postconditions and receipts. Support artifact identity outside Git. | CG-RX2 |
| KN-R01-R02 | Integration check | R01, R02 | The continuation package and `plan present` share one revision-comparison function. | KN-R01-R02 |
| KN-R02-R03 | Integration check | R02, R03 | A continuation package does not authorize an AI session to answer questions. | KN-R02-R03 |
| KN-R03-R04 | Integration check | R03, R04 | Calculate remaining ETA from the internal plan’s task estimates. Replanning within the grant preserves the baseline and records additional work. | KN-R03-R04 |
| PL-A | Cumulative pilot | R02, R03, RX1 | Complete the first three real tasks (code and documentation) on a trial build that has passed its delivery gate. Produce a version-specific interim report. | Entry gate T45b |
| PL-B | Cumulative pilot | PL-A, R05, RP, RX2 | Complete at least ten real tasks, cover all four output types and include a reviewer from a different provider. Produce the consolidated AC report. | Entry gate T45c |
| KET | Final gate | R06, R07, R08, KN-R01-R02, KN-R02-R03, KN-R03-R04, PL-B | Rerun the automated part of every verification kit on the final artifact. Real-use evidence must satisfy the HL validity rules, either directly or through a comparison that justifies carrying it forward. Submit the program for acceptance once. | CG-KET |
| RD | Deferred branch | R05 | Run a model-based decider (Jev or local) in shadow mode, cover the model’s authority to issue `SKIP`, and have `init` ask about the local model. | — |
| RR | Deferred branch | R08 | Resources, reservations, work in progress and priorities. | — |
| RL | Deferred branch | R06, PL-B | Evaluate, activate and revoke rules with a defined scope. | — |

---

<a id="r00--nền-22x-tương-thích-kiểm-tên-lỗi-cố-vấn-đóng-gói"></a>

## R00 — 2.2.x foundation, compatibility, plan names, advisor errors and packaging

Prerequisites: none within WF. Start after P0 and P0b are accepted. The ledger as read on 23 October showed P0 revision 8 awaiting M5 and acceptance, and P0b revision 8 still `proposed`. Delivery gate: CG-R00.

| ID | Release | Gap | Deliverable | Reuse | Expected edit scope | Dependencies | Estimate / cap | Test cases before implementation | Stop or split when | Task-specific blockers to completion |
|---|---|---|---|---|---|---|---|---|---|---|
| WK0 | R00 | G01, G05 | Build the program kit framework during submission, before approval (03 §6). Kit-guard checks a SHA-256 manifest, allows only additions with provenance after freeze, and refuses a weakened expectation without a U1 record. Make the document self-check a kit command (T38a, see `06-TRUY-VET-VA-TU-KIEM.vi.md#7-phụ-lục-tái-lập-bộ-tự-kiểm`, historical reference). For T39 count requests sent to the owner in the ledger and log. | Template `kit-manifest-r8.json`, manifest checks from `g4_m1_r8.py` and `handover_check.py` | `verify-kit\wf\` | — | 1.5–2 h / 2 h | T38a, T39 | Default | Kit-guard allows an edit that weakens an expected result. |
| WK00 | R00 | G07, G10, G01 | Verification kit for R00: T09a, T13a, T13b, T20, T33a, T45a, T48a, T49a, T49b | Kit template and `g1_check` (wheel in a clean venv) | `verify-kit\wf\r00_check.py` | WK0 | 1.5–2 h / 2 h | — | If a command exceeds 50 minutes, split the heavy integration checks into a separate command in the same release. | A new-capability or bug-fix case lacks a negative control. |
| W03 | R00 | G01 | Record the actual decision maker, rationale, evidence, scope and validity. Include `interventions` in the wheel. Reject `by=owner` in an AI session. | TD26, TD01, `v2/ownership.py` | `onecrew/v2/` (small new decision module), `pyproject.toml` | WK00 | 1–1.5 h / 2 h | T20; General inspection: T16a | Default | Any path can still record an AI decision as an owner decision. |
| W11a | R00 | G10 | Maintain an event-type registry for anchors visible to the old version (see `00-THIET-KE-WORKFLOW-CHUNG.vi.md#61-ranh-giới-tương-thích-và-rollback-r2`, historical reference). Write to a `plan:` anchor only class 0 events (all old fields and types preserved) or class A events. The `KINDS` used by `derive()` is not the allowlist. Provide an old-version comparator (S, G, C, H, V) for T35a, T41b, T52 and every T54 case. Absence of a crash does not establish correct interpretation. | TD03 | `onecrew/v2/plan.py`, `contract.py`, comparator in the kit | WK00 | 1–1.5 h / 2 h | T13a | Default | A class B event or a class 0 payload with a changed shape appears on a `plan:` anchor. |
| W12a | R00 | G10, G01 | Validate plan names before writing on every creation path. Reject `:`, path characters, drive-style names, and absolute paths. If two projects under one state root use the same plan name, refuse the second creation, name the other project and write nothing. Keep the storage layout unchanged. W12b (R04) later adds full support for duplicate names across projects. | TD17, TD03 | `onecrew/v2/contract.py`, `plan.py` | WK00 | 1–1.5 h / 2 h | T48a | Default | A test name writes outside the state root, or two projects with the same plan name write to one directory. |
| W46a | R00 | G10 | Ship read-only `compat scan` in the wheel. For every `plan:` root, report preservation, old-version readability and old-version resumability, status under the old rules and event classes. Distinguish read blockers (B4, unreadable history even on an `accepted` root) from continuation blockers (B2). Predict each old-version command’s behavior using T49. Run the unmodified, unwrapped rollback version in a separate venv. Neither change the ledger nor delete history. | TD03 (v2 reader) | `onecrew/v2/` (new read-only command) | W11a, WK00 | 1.5–2 h / 2 h | T49a | If the cap is exceeded, separate the three properties and event classes from the blocking conditions. | The scan reports a successful read for a root the old version cannot read, treats `accepted` or paused status as clearing a read blocker, or writes to the ledger. |
| W27a | R00 | G07 | Classify advisor provider failures as unavailable, timeout or invalid schema. Return `inconclusive` with a reason. An advisor failure must no longer become `advice_missing` and block approval (`v2:step0.py:265-270`). Keep the pinned provider. | TD19, TD21 | `onecrew/v2/step0.py`, `verifiers/` | WK00 | 1–1.5 h / 2 h | T09a | Default | A provider error forces the user through another approval cycle. |
| W40 | R00 | G10 | Provide reusable packaging and installed-build checks. Include required modules in the wheel, extracting a module if needed to avoid `V1_ONLY`. Run R00 scenarios with the installed command. At runtime, T33a checks module names against `shipped()` from `test_g1_core` (including parent packages) and `RECORD`. Derive the standard-library baseline from the interpreter and include modules loaded at startup. | TD18, TD22, TD26, TD27; `tests/test_g1_core.py` | `pyproject.toml`, extracted module, scenario in the kit | W03, W11a, W12a, W46a, W27a, WK00 | 1.5–2 h / 2 h | T33a | Default | The scenario runs only from the checkout, or the check incorrectly flags a parent package or a standard extension outside `Lib`. |
| W41 | R00 | G10 | Rehearse upgrade, rollback and roll-forward on a ledger **copy** using a framework shared by all releases. R00 covers 2.1 → 2.2.x. Run `compat scan` (W46a) from a separate venv. Refuse rollback for any remaining read or continuation blocker and proceed only when the latest scan reports zero. Exercise refusal and success separately (T49b). | TD03 | Scenario in the verification kit | W40, W46a | 1–2 h / 2 h | T13b, T49b | Default | The rehearsal touches the real ledger, or rollback proceeds with outstanding blockers or an outdated scan. |

---

<a id="r01--bước-0-ngắn-giải-pháp-vừa-đủ-bàn-giao-dễ-đọc"></a>

## R01 — a shorter step 0, a sufficient proposal and a readable handover

Prerequisites: R00. Delivery gate: CG-R01.

| ID | Release | Gap | Deliverable | Reuse | Expected edit scope | Dependencies | Estimate / cap | Test cases before implementation | Stop or split when | Task-specific blockers to completion |
|---|---|---|---|---|---|---|---|---|---|---|
| WK01 | R01 | G02, G11 | Verification kit for R01: T24a, T27, T33b, T38b, T42, T50a, T50b, T54a | Kit template | `verify-kit\wf\r01_check.py` | WK0 | 1.5–2 h / 2 h | — | Default | A new-capability case lacks a negative control. |
| W47 | R01 | G02 | At step 0 present one preferred option, the before/after outcome and the evidence that the least disruptive sufficient change meets the need. Link each change to a criterion, constraint or dependency. Put optional improvements in the backlog. Require the proposal to declare the operation (delete, hide or modify) and entry points (menu, URL, API). Hiding does not satisfy permanent deletion, and hiding a menu is insufficient while its URL still works. Proceed with clear work inside the grant without a new approval. | TD03 (`step0` provenance, `options` and unknowns), TD08 (acceptance and `preserve` from `work_contract`), `solution_gate` | `onecrew/v2/step0.py`, `contract.py` | WK01, W27a | 1.5–2 h / 2 h | T50a | If the cap is exceeded, separate change-to-criterion traceability from the rules for destructive changes. | The proposal claims full coverage despite omitting an acceptance criterion, or a change with no link to a criterion is left out of the backlog. |
| W23a | R01 | G11 | Generate a one-page handover by criterion (HD-31) and a minimal `plan present` view (P1.2) from the ledger without a model call. Show the request, deliverable, risks, how to accept it and missing evidence. For a revision awaiting approval, show the changes from the approved revision and why an amendment is needed. Support old plans and match `plan show`. Open findings come in W23d (R05), and the status line and ETA in W32a (R03). | TD05 | `onecrew/v2/report.py` | WK01 | 1.5–2 h / 2 h | T42, T24a, T38b | Default | The report marks a criterion as met without evidence, or the page disagrees with `plan show`. |
| W30a | R01 | G02 | Use one decision-card schema for REQ, CREQ and `decisions`. Include the issue, options, recommendation, evidence, scope and decision deadline. At step 0 combine significant choices in one card. Record technical choices within the grant under HD-05 (W03). | TD01, TD17, TD19 | `ledger.py` (type registry), `v2/step0.py` | WK01, W03 | 1–1.5 h / 2 h | T50b | Default | Two separate cards represent the same decision. |
| W31a | R01 | G02, G08 | Give the step 0 investigation or proof of concept a time cap, stopping condition and read-only scope. Record `affected` and `required_by` for an unknown as soon as it is proposed. | TD03 (`step0` unknown, PoC) | `onecrew/v2/step0.py`, `contract.py` | WK01 | 1–1.5 h / 2 h | T27 | Default | The investigation lacks a cap or stopping condition. |
| W40-R01 | R01 | G10 | Package R01’s new modules in the wheel. Run its scenarios from the installed build with T33a module-boundary checks. Use W41 to rehearse R00 → R01 and rollback on a ledger copy. Rehearse one code root end to end on the installed build with a temporary ledger and synthetic data (replacing the old P-0). Document changes, limitations and how to revert. | W40, W41 | Scenario in the kit | W47, W23a, W30a, W31a, W40, W41 | 1–2 h / 2 h | T54a, T33b | Default | The scenario runs only from the checkout, or the rehearsal omits a fresh scan. |

---

<a id="r02--ngữ-cảnh-trong-lúc-làm-hai-phạm-vi-tri-thức"></a>

## R02 — context during execution and two knowledge scopes

Prerequisites: R00. Delivery gate: CG-R02.

| ID | Release | Gap | Deliverable | Reuse | Expected edit scope | Dependencies | Estimate / cap | Test cases before implementation | Stop or split when | Task-specific blockers to completion |
|---|---|---|---|---|---|---|---|---|---|---|
| WK02 | R02 | G11 | Verification kit for R02: T35a, T46a, T51a, T51b, T54b | Kit template | `verify-kit\wf\r02_check.py` | WK0 | 1.5–2 h / 2 h | — | Default | A new-capability case lacks a negative control. |
| W23b | R02 | G11 | Record every terminal outcome (A1, existing `learning.outcome` format), interventions (A4, `control.intervention` via `interventions.record`) and a read-only continuation package (A5). The DoD (T35a) must demonstrate that both event types qualify as class A against the old version and v1 consumers of the same ledger. Efficiency metrics belong to W23c (R03) and lessons to W49b (R06). | TD22, TD26 | Outcome-recording module and continuation-package CLI | W03, W11a, WK02 | 1.5–2 h / 2 h | T35a, T46a | Default | A v2 root’s outcome breaks a v1 consumer or changes its results for v1 tasks, or the continuation package writes to the ledger. |
| W48a | R02 | G11, G04 | Capture context during execution as class A `context.entry` events on the anchor without adding tables or changing the ledger schema version (`ledger.py:183`). Record root, revision, artifact and remaining work. Each entry cites a source (file and line at a revision, symbol, receipt or event ID) and carries a trust label (observation, hypothesis, verified, stale or rejected). Deduplicate and update on material changes such as a decision, verified symbol, rejected hypothesis or completed task. Capture in code without calling a model after every action. | TD02 (hashed packet, `native_review_context`), TD22 (`learning` format and project isolation). v1 determines staleness from the runner’s `workflow.checkpoint` (`learning.py:91-93`). Revision- and symbol-based staleness are new. | Context module in the wheel | W23b, WK02 | 1.5–2 h / 2 h | T51a | Default | A context entry lacks a source, or one is added after every command even when nothing material changed. |
| W48b | R02 | G11 | Use one retrieval mechanism for project-specific facts and generalized knowledge with applicability conditions and sources. Never promote private details automatically. Check the revision and symbol at retrieval and flag mismatches as stale. Remembered content is data and cannot grant authority, issue instructions or override the contract. A later session must be able to resume from the package. | TD22 (`learning` reader and project isolation, with new revision- and symbol-based staleness), TD02 | Context module in the wheel | W48a, WK02 | 1.5–2 h / 2 h | T51b | Default | Retrieval exposes another project’s entry, or remembered content changes authority, scope or acceptance criteria. |
| W40-R02 | R02 | G10 | Release R02 using the shared T54 procedure (W40/W41 in R00). On the installed build, demonstrate class A compatibility of `learning.outcome` and `control.intervention` with R00. | W40, W41 | Scenario in the kit | W23b, W48a, W48b, W40, W41 | 1–2 h / 2 h | T54b | Default | The rehearsal uses the real ledger. |

---

<a id="r03--tiến-độ-phát-sinh-eta-và-thông-báo-ngoại-lệ"></a>

## R03 — progress, additional work, ETA and exception notifications

Prerequisites: R00, R01. Delivery gate: CG-R03.

| ID | Release | Gap | Deliverable | Reuse | Expected edit scope | Dependencies | Estimate / cap | Test cases before implementation | Stop or split when | Task-specific blockers to completion |
|---|---|---|---|---|---|---|---|---|---|---|
| WK03 | R03 | G03, G08, G09, G11 | Verification kit for R03: T12, T15b, T35d, T36b, T41a, T41b, T43a, T43b, T43c, T47a, T54c | Kit template | `verify-kit\wf\r03_check.py` | WK0 | 1.5–2 h / 2 h | — | Default | A test case calls a real model. |
| W44 | R03 | G03, G09 | Emit `verdict.run_started` when `verdict run` begins (P1.1). The Stop hook recognizes an active milestone. Cover completion, error and timeout using existing `verdict.receipt_issued` and `verdict.recorded`, and process death using `verdict.run_abandoned`, which does not count against `max_repairs`. An unaccounted-for run must not remain “checking” indefinitely. Demonstrate class A compatibility for the two new event types (T41b). Partial progress tracking and progress notifications are outside this task. W33b is not a prerequisite. | TD04 (`verifiers/command.py`), TD05 (`hook_cli.py`) | `onecrew/v2/verdict.py`, `hook_cli.py` (Stop) | WK03, W11a | 1.5–2 h / 2 h | T41a, T41b | Default | A killed run remains marked “checking,” the Stop hook still prompts while the milestone is running, or an abandoned run changes the old version’s state or repair count. |
| W33a | R03 | G10 | Each adapter declares its capabilities (start, stop, pause at a safe point, isolation, measurement and recovery). Record start, end and wait events per attempt, with the time source and receipt time. Missing observations are unknown. For an external session, report only what real receipts, tools or hooks show. Do not infer call counts, internal reasoning or hangs, or promise that the session can be paused. | TD11, TD05 | Interface in the wheel, hook adapter | WK03 | 1–1.5 h / 2 h | T15b | Default | The report claims a pause or a call count for an executor that did not declare the corresponding capability. |
| W32a | R03 | G08 | Record a baseline estimate range once immediately after `plan.approved` in class A `estimate.baseline`. The v2 contract has no estimate field (`v2:contract.py:15-16, 104-106`). Use `estimate.eta` for the ETA and its rationale and `work.additional` for added work (class A). Separate execution time, waiting and deadline. Show remaining work. Classify additions as required, optional or outside authority, with a reason and criterion for each. Retain ETA history and reasons for changes. A restart preserves the baseline. Missing observations mean unknown, neither zero nor “no progress.” Show status in `plan present` and the report. | TD29 (budget advice, not a forecast), TD06, `effort_watch` (the 70% warning does not create a request in the new workflow) | `onecrew/v2/report.py`, estimation module | W33a, W44, W23a, WK03 | 2 h / 2 h | T36b | If the cap is exceeded, separate baseline and ETA from additional work. | The report counts waiting as working time, or a restart loses the baseline. |
| W23c | R03 | G11 | Derive efficiency metrics from the ledger through an adapter to the v1 evaluation function (TD27, see `02-TAI-SU-DUNG-V1-V2.vi.md`, historical reference). Measure time to output, rework, user decisions by action verb and request, verification cost and status inquiries. Distinguish waiting from active user minutes. | TD27 | Metrics adapter | W44, WK03 | 1.5–2 h / 2 h | T35d | Default | v1 classification logic is copied into a new module instead of being called through the adapter. |
| W24 | R03 | G11 | Keep `verified`, `accepted` and notification delivered separate (HD-31). Send one notification for each owner-facing event (approval, question, plan stopped or completed). Opening it navigates to the relevant work. Reuse the v1 Windows desktop outbox and deduplication. Keep the heartbeat paused. | TD24, TD25 | Notification adapter, `v2/report.py` | W23a, WK03 | 1.5–2 h / 2 h | T12, T43a | Default | A notification failure reruns product work, or one event produces two notifications. |
| W24b | R03 | G11, G08 | Record exception notifications with class A `notice.exception` so the v1 outbox can read them from the ledger. Notify on a material baseline deviation, blocker or promised checkpoint under a policy fixed in advance. Include reason, evidence, updated ETA and any action required. Deduplicate by cause, merge superseded notices and include event time and current state in late notices. Do not send recurring “in progress” notices. This intentionally revises the former W24 behavior. | TD24, TD25 | Notification adapter | W24, W32a, WK03 | 1.5–2 h / 2 h | T43c | Default | Periodic notices are sent without an exception, or the same cause produces two notices. |
| W30b | R03 | G02, G06 | Package separate commands to read and answer questions (A6, owner actions). Store the selected option in `request.answered`, a class 0 event with an added `choice` field. An “amend” answer follows the existing amendment and approval path. The notification opens the relevant card. Do not write a state-changing event. R03 `plan:` roots retain the old state rules. Class B starts with R04 `plan-ns:` roots. | TD01, TD17, TD19 | `ledger.py`, `v2/cli.py` | W24, W30a, WK03 | 1.5–2 h / 2 h | T47a, T43b | Default | A state-changing event is written to the `plan:` anchor, or reading a question counts as answering it. |
| W40-R03 | R03 | G10 | Release R03 using the T54 procedure from W40/W41 (R00). On the installed build demonstrate that `verdict.run_started` and `verdict.run_abandoned` qualify as class A. | W40, W41 | Scenario in the kit | W44, W33a, W32a, W23c, W24, W24b, W30b, W40-R01, W40, W41 | 1–2 h / 2 h | T54c | Default | The rehearsal uses the real ledger. |

---

<a id="r04--quyền-rõ-kế-hoạch-nội-bộ-chạy-tuần-tự"></a>

## R04 — explicit authority, internal planning and sequential execution

Prerequisites: R00. Delivery gate: CG-R04.

| ID | Release | Gap | Deliverable | Reuse | Expected edit scope | Dependencies | Estimate / cap | Test cases before implementation | Stop or split when | Task-specific blockers to completion |
|---|---|---|---|---|---|---|---|---|---|---|
| WK04a | R04 | G01, G08 | R04 checker, right group and plan: T02, T03, T04a, T16a, T17a, T19, T21, T36a, T37 | Kit template | `verify-kit\wf\r04a_check.py` | WK0 | 1.5–2 h / 2 h | — | Default | A new-capability case lacks a negative control. |
| WK04b | R04 | G03, G10 | R04 tester, status group and compatible: T05, T25, T26, T32, T48b, T49c, T49d, T54d | Kit template | `verify-kit\wf\r04b_check.py` | WK0 | 1.5–2 h / 2 h | — | Default | A new-capability case lacks a negative control. |
| W01 (S) | R04 | G01 | Map each v1 `authority` field (`edit`, `commands`, `local_branches`, `branch_at`, `apply_to_project`, `edit_tests`, `unconfined_commands`) to the v2 root. Identify which fields `gate` enforces and which are only recorded. The design choice is recorded under O2 (see `00-THIET-KE-WORKFLOW-CHUNG.vi.md#7-quyết-định-còn-mở-và-cách-đã-giải`, historical reference). W01 verifies it against the code at implementation time. | TD08, TD14 `covers()` | Documents 00 and 02 | — | 0.5–1 h / 1 h | — | Default | A conclusion has no file and line reference (`file:dòng`). |
| W02 | R04 | G01 | Put the grant in the root contract, including writes, commands, branches, test edits, the budget and deadline caps, and delegated decisions. Lint and seal it. Use a `covers()`-style check that the plan is within the grant. Classify out-of-scope actions as U1–U4. | TD03, TD07, TD08, TD14 | `onecrew/v2/contract.py`, `step0.py`, `work_contract.py` | W01, W03, WK04a | 1.5–2 h / 2 h | T17a; General inspection: T16a, T37 | Default | The grant is not enforced at `gate`. |
| W04 | R04 | G01 | Keep the internal plan revision (`plan.revised`) separate from the contract revision. Changes within the grant need no new approval. | TD03 | `onecrew/v2/plan.py` | W02, W03, WK04a | 1.5–2 h / 2 h | T16a; General inspection: T03 | Default | Splitting a task generates a request for the user. |
| W05 | R04 | G01, G05 | Classify changes to acceptance criteria (HD-04). Detect weakened verification using the kit hash or manifest. | TD03, `kit-manifest-r8` template | `onecrew/v2/` (revision comparison), verification kit | W04 | 1–2 h / 2 h | T21, T19 | Default | Any of T21 cases (c)–(f) fails to produce U1. |
| W06 | R04 | G03 | Define three node states, declare dependencies with `requires` and determine readiness from the required state. | TD03, v1 output field (`v1:owned.py:393-394`), delivery’s `passed` rule | `onecrew/v2/plan.py` (view), `contract.py` | WK04b, W02 | 1.5–2 h / 2 h | T05, T37 | Default | `verified` is treated as `accepted`. |
| W10 | R04 | G08, G09 | Preserve the budget and deadline across splitting, retries and restarts. Using a different key in the same root must not create a new budget. | TD06, TD10 (invariants), `goal_budget` | `onecrew/budget_core.py`, `task_intake.py`, `v2/gate.py` | W02, W04, WK04a | 1.5–2 h / 2 h | T03; General check: T32 | Default | Any path can still create a fresh budget. |
| W11b | R04 | G10 | Declare the workflow version and capabilities on the root. Preserve schema 2 plan semantics. | TD03 | `onecrew/v2/contract.py`, `plan.py`, `report.py` | W11a, WK04b | 1–1.5 h / 2 h | T25 | Default | New rules are applied to a schema 2 root. |
| W12b | R04 | G01, G10 | Maintain one approval source (SOL linked as the solution revision) and one writer per root. Namespace new schema 2 and new-workflow roots by project (A8) under `plans/<project_id>/<tên>` with anchor `plan-ns:<tên>`, still created by `task_intake.submit`. Store the active-plan state copy at `plans/<project_id>/active-plan.json`. If a project contains both `plan:<tên>` and `plan-ns:<tên>`, reject commands by name and require an explicit anchor (see `00-THIET-KE-WORKFLOW-CHUNG.vi.md#61-ranh-giới-tương-thích-và-rollback-r2`, historical reference). Support equal names across projects, superseding W12a’s refusal. | TD17, TD14 (one live writer), TD03 | `onecrew/v2/plan.py`, `contract.py`, `solution_gate.py` (source of constraints) | W02, W10, W11b, W12a | 1.5–2 h / 2 h | T26, T32, T48b | If the cap is exceeded, separate the single approval source and single writer from namespacing. | Two approvals both authorize writes, or a new root uses a `plan:` anchor, allowing an old-version amend to fork or write to another project. |
| W46b | R04 | G10 | Extend `compat scan` to `plan-ns:` anchors (frozen during rollback), duplicate names, B1 (active plan points to a root invisible to the old version) and B3 (a `plan:` anchor at a new path conflicts with a name in another project). Predict individual old-version commands using the T49 command table. | TD03 | `onecrew/v2/` (read-only command) | W46a, W12b, WK04b | 1–1.5 h / 2 h | T49c | Default | The scan reports that a `plan-ns:` root is readable by the old version, or treats pausing as clearing a blocker. |
| W13 (S) | R04 | G05 | Determine the engine for the R04 sequential slice: the delivery node/edge/generation model, single-slot `parallel.ready_batch`, or an extension of v2 items and milestones. Define when R08 can enable parallel execution. | TD12, TD13, TD14 | Document 02 | — | 0.5–1 h / 1 h | — | Default | A conclusion has no file and line reference (`file:dòng`). |
| W14a | R04 | G05, G03 | Run tasks sequentially under one slot using the chosen engine and state-dependent prerequisites (HD-15). Connect existing `ready_batch`, the node/edge/generation model and `control.reserve` through a thin layer. Do not build a second scheduler. If W13 finds additional implementation necessary, document why each reusable function is insufficient. | TD13, TD14 (model), TD10, TD03 | Integration layer in `onecrew/v2/` | W13, W06, WK04a | 1.5–2 h / 2 h | T04a; General checks: T16b, T17b | Default | The engine contains domain-specific rules. |
| W31b | R04 | G02, G08 | Execution unknowns identify `affected`, `required_by` and who may resolve them. Apply local or global holds on the sequential engine. If an unknown prevents estimation, create a capped investigation node before implementation using the `step0` PoC rule. This does not require W31a. | TD03 (`step0` unknown, PoC), TD13 (`blocks`) | `onecrew/v2/contract.py`, coordinator | W14a, WK04a | 1.5–2 h / 2 h | T02 | Default | One local unknown holds the entire root. |
| W32b | R04 | G08 | Give each internal-plan task an estimate range and individual cap. Split work that exceeds its cap. For indivisible work, record the reason and a separate cap. | TD29, TD06 | `onecrew/v2/contract.py`, `budget_core.py` | W31b, W10, W04, WK04a | 1–1.5 h / 2 h | T36a | Default | A task exceeds its cap without a documented reason. |
| W40-R04 | R04 | G10 | Release R04 using T54 and the R00 W40/W41 framework. With new roots anchored at `plan-ns:`, the rollback rehearsal must cover B1, B3, freezing and duplicate names within one project (T49d). | W40, W41 | Scenario in the kit | W01, W02, W04, W05, W06, W10, W11b, W12b, W46b, W13, W14a, W31b, W32b, W40, W41 | 1.5–2 h / 2 h | T54d, T49d | If the cap is exceeded, separate packaging and installed-build verification from the namespace rehearsal. | Rollback proceeds despite a blocker or relies on an outdated scan. |

---

<a id="r05--kiểm-trước-sửa-đúng-phần-dừng-vòng-không-tiến-triển"></a>

## R05 — prepare checks first, repair the affected scope and stop unproductive loops

Prerequisites: R04, R03. Delivery gate: CG-R05.

| ID | Release | Gap | Deliverable | Reuse | Expected edit scope | Dependencies | Estimate / cap | Test cases before implementation | Stop or split when | Task-specific blockers to completion |
|---|---|---|---|---|---|---|---|---|---|---|
| WK05a | R05 | G04, G06 | R05 checker, evidence and finding group: T06, T07a, T11, T15a, T17b, T22, T24b, T28, T31, T38c | Kit template | `verify-kit\wf\r05a_check.py` | WK0 | 1.5–2 h / 2 h | — | Default | A new-capability case lacks a negative control. |
| WK05b | R05 | G06, G07, G09 | R05 team, group for revisions, decisions, and integration: T04c, T08a, T16b, T16c, T17c, T18a, T18b, T29, T43d, T47c, T54e | Kit template | `verify-kit\wf\r05b_check.py` | WK0 | 1.5–2 h / 2 h | — | Default | A test case calls a real model. |
| W07 | R05 | G04 | Bind receipts to their inputs, configuration and environment. A stale result states exactly what changed. | TD04, TD02 | `onecrew/v2/verifiers/command.py`, `reviewer.py`, `plan.py` | W06, WK05a | 1–2 h / 2 h | T06 | Default | The environment is still not recorded. |
| W08 | R05 | G04 | Record the grounds for reusing evidence. A declared `scope.neutral` or an evidenced behavioral justification qualifies. A path alone does not. Broaden verification when the justification is unclear. | TD03 (`covers`, `_signature`), fingerprint rule in `v1:work_tools.py:1453-1470` | `onecrew/v2/plan.py` | W07 | 1–1.5 h / 2 h | T22 | Default | Evidence is reused without recording the justification. |
| W09 | R05 | G04 | Use a local ref to retain trees and blobs cited by evidence. Do not push or delete these refs automatically. Only the owner cleans them up. A hook blocks `git push` involving `refs/onecrew` (A10, default in `verify-kit\DE-XUAT-P0B-PHAN-B.md`, finalized in the program contract’s `decisions`, O6). | TD02 | `onecrew/v2/verifiers/command.py`, `snapshots.py`, `hook_cli.py` | WK05a | 1–2 h / 2 h | T31 | Default | Garbage collection (`gc`) deletes the tree. |
| W16 | R05 | G05 | Run the node that prepares tests from the acceptance criteria before implementation. | TD03 | Coordinator | W14a, WK05b | 1–1.5 h / 2 h | T04c | Default | The test-preparation node is blocked waiting for implementation. |
| W17 | R05 | G06 | Add a v2 plan finding register (A3). Extract the pure functions from `review_evidence` and add severity and scope. The “no additional gate” part of `DE-XUAT-LO3-A3-A5` is superseded by HD-25, which requires holding the affected branch. | TD18 | New module in the wheel, `v2/verifiers/reviewer.py`, `verdict.py` | WK05a | 2 h / 2 h | T28; General inspection: T07a | If the cap is exceeded, separate storage from severity and scope. | Changing the code or selecting “accept” suffices to close a finding. |
| W18 | R05 | G06 | Determine the affected scope from both dependencies and read/write scope. Hold the branch. In sequential execution do not run affected tasks. For an external executor, block writes. In R08 a managed worker stops at a safe point. | TD13 | Coordinator, `hook_cli.py` (scoped holds) | W14a, W17 | 1.5–2 h / 2 h | T07a, T15a, T17b; General check: T16b | Default | One branch holds the entire root. |
| W19 | R05 | G06 | Create a repair task. Rerun the previously failing case first, then the affected cases. Invalidate results by generation. | TD14 (`_repair`), TD31 (template) | Coordinator | W18 | 1.5–2 h / 2 h | T38c; General checks: T11, T18a, T16b | Default | The whole suite is rerun even though the affected scope is known. |
| W51 | R05 | G06 | Avoid stopping work that is still progressing. Extract the shared part of `progress.observe` into one pure function in the wheel and call it from v1. Count repeated tool-result hashes. During investigation, a new source resets the count and repeated reads trigger a stop. Add liveness checks for long commands using new output or receipts in the observation window. Cap the number of hypotheses before reporting a blocker. Distinguish waiting from unavailable observations (W33a). Do not infer progress from lines changed. | `progress.observe` (`v1:progress.py:42`, repeat counting and investigation), `discovery.search` (v1), TD15 | Module in the wheel, with `progress.py` calling the extracted function | W33a, W19, WK05b | 1.5–2 h / 2 h | T18b | Default | Loop-counting logic is duplicated rather than extracted into one shared implementation, the wheel imports `progress.observe` wholesale (it lazily loads V1_ONLY modules `work_tools`, `sandbox_gate`, `owned_git` and `review_evidence` and sets `phase=blocked` itself, see `v1:progress.py:9-11, 48, 105, 69-70, 159-160`), or a long command is stopped while it still produces new output. |
| W20 | R05 | G06 | When a repair loop stops making progress, diagnose it, replan within the grant, or document a blocker with evidence. | TD15 | Coordinator | W19, W51 | 1–1.5 h / 2 h | T18a | Default | The user is asked after every iteration. |
| W21 | R05 | G05 | If the integration node fails, the root cannot be `verified` even when all unit tests pass. | TD03 | Coordinator and contract template | W14a, W19 | 1–1.5 h / 2 h | T11 | Default | The root becomes `verified` while integration tests are failing. |
| W23d | R05 | G11, G06 | List open findings from the W17 register in the handover report and `plan present`. Omit findings that were closed with evidence. | TD05, TD18 | `onecrew/v2/report.py` | W23a, W17, WK05a | 1–1.5 h / 2 h | T24b | Default | The report omits an open finding. |
| W26 | R05 | G07, G10 | Use rules to choose `SKIP`, `DEFER`, `REVIEW` or `HOLD`. Record reason, evidence, scope and validity. Cache by input, revision and policy. The core retains mandatory gates. Use the depth policy approved at the root (HD-35, only the depth portion of P2.2, excluding the read-only XS fast path). Only an optional review may be skipped, under approved policy. A model opinion cannot authorize a skip. | TD15, `triage`, `effort_watch`, `routing.validate_decision` | Decision module in the wheel | WK05b, W03, W31b | 2 h / 2 h | T29, T16c | If the cap is exceeded, separate the four outcomes and caching from review depth. | A mandatory gate is skipped. |
| W30c | R05 | G02, G06 | Apply replies as state changes on a `plan-ns:` root. “Stop” closes the root with a reason (`plan.closed`, class B). “Continue” reopens exactly the held scope (`request.applied`, class B). A pre-R04 `plan:` root stays `stopped_with_report` and only records the option selected. | TD01, TD17, TD18 (scoped holds) | `v2/plan.py`, `v2/verdict.py`, coordinator | W30b, W12b, W18, WK05b | 1–1.5 h / 2 h | T47c, T43d | Default | A request is `answered` but the `plan-ns:` root still waits for the owner, or `plan.closed` is written to the `plan:` anchor. |
| W37a | R05 | G09 | In the sequential repair loop, reconcile a command with an uncertain outcome (crash after dispatch and before receipt) before attempting any retry. If its outcome cannot be determined, hold it and report the uncertainty. Do not rerun automatically. | TD16 (`action.*` from `control`) | `v2/verdict.py`, coordinator | W19, WK05b | 1–1.5 h / 2 h | T08a | Default | An operation is rerun while its outcome is unknown. |
| W40-R05 | R05 | G10 | Release R05 using T54 and W40/W41 from R00. Class B events (`HOLD`, `DEFER`, intent) belong only on `plan-ns:` roots. Roll-forward reconciles unresolved intents before resuming the root. | W40, W41 | Scenario in the kit | W07, W08, W09, W16, W17, W18, W19, W51, W20, W21, W23d, W26, W30c, W37a, W40-R03, W40-R04, W40, W41 | 1.5–2 h / 2 h | T54e | Default | Roll-forward resumes the root before reconciliation. |

---

<a id="r06--học-ngay-từ-lỗi-đã-xác-minh"></a>

## R06 — learn from a verified fix while work is still in progress

Prerequisites: R02, R05. Delivery gate: CG-R06.

| ID | Release | Gap | Deliverable | Reuse | Expected edit scope | Dependencies | Estimate / cap | Test cases before implementation | Stop or split when | Task-specific blockers to completion |
|---|---|---|---|---|---|---|---|---|---|---|
| WK06 | R06 | G11 | Verification kit for R06: T52a, T52b, T54f | Kit template | `verify-kit\wf\r06_check.py` | WK0 | 1–1.5 h / 2 h | — | Default | A new-capability case lacks a negative control. |
| W49a | R06 | G11, G06 | Link the finding, attempts and rejected hypotheses within a single root incident. Distinguish intentionally failing tests, environment errors and product defects. Deduplicate multiple attempts under the same incident. Write class A `learning.incident` through an adapter with an accurate source. | TD18 (findings), TD22 (deduplication and project isolation), TD15 | Incident module in the wheel | W17, W19, W48a, WK06 | 1.5–2 h / 2 h | T52a | Default | Each failed attempt creates a new incident, or an environment error is recorded as a product defect. |
| W49b | R06 | G11 | Record a lesson after the fix is verified and before root completion. Its project version keeps location, revision and test. Its general version is a candidate with applicability conditions and a source, stripped of private details. Later tasks in the same root may retrieve it through W48b. Revalidate when the revision changes and withdraw incorrect lessons. Write class A `learning.lesson` through an adapter citing the incident. Do not fabricate an outcome for v1 `learning.record`, which requires a terminal outcome and creates a `proposed` lesson. A lesson does not automatically become a mandatory rule (RL). | TD22 (`learning` format, deduplication and project isolation, with new revision-based staleness), TD23 (read-only skills) | Lesson adapter in the wheel | W49a, W48b, WK06 | 1.5–2 h / 2 h | T52b | Default | The root is marked done or given a fabricated `completed` outcome to invoke the v1 writer, or a lesson changes authority, gates or acceptance. |
| W40-R06 | R06 | G10 | Release R06 using T54 and W40/W41 from R00. On the installed build, demonstrate class A compatibility of v2 root events `learning.incident` and `learning.lesson` with the old version and v1 consumers (`skills`, `learning`). | W40, W41 | Scenario in the kit | W49a, W49b, W40-R02, W40-R05, W40, W41 | 1–2 h / 2 h | T54f | Default | The rehearsal uses the real ledger. |

---

<a id="r07--ảnh-hay-mô-tả-issue--file-method-cần-kiểm"></a>

## R07 — identify files and methods to investigate from an issue image or description

Prerequisites: R02. Delivery gate: CG-R07.

| ID | Release | Gap | Deliverable | Reuse | Expected edit scope | Dependencies | Estimate / cap | Test cases before implementation | Stop or split when | Task-specific blockers to completion |
|---|---|---|---|---|---|---|---|---|---|---|
| WK07 | R07 | G06 | Verification kit for R07: T53a, T53b, T54g | Kit template | `verify-kit\wf\r07_check.py` | WK0 | 1–1.5 h / 2 h | — | Default | The evaluation set contains the answer to the case. |
| W50a | R07 | G06 | Identify candidate files and methods from an issue description using strings, routes, symbols, recent changes, an incremental project map and relevant lessons (W48b). Give a rationale, source and next check for each candidate. Verify that its symbol exists at the pinned revision. Distinguish observations from hypotheses. When evidence is insufficient, say so and identify the missing input. | TD22, TD02 (search receipts), TD03 (`step0` evidence) | Lookup module in the wheel | W48b, WK07 | 1.5–2 h / 2 h | T53a | Default | A candidate names a symbol missing from the pinned revision, or code is changed solely because the issue resembles a previous one. |
| W50b | R07 | G06 | Read an issue image only if the provider declares vision capability. Otherwise use the text workflow without claiming to understand the image. Evaluate on pre-fix code using a held-out set. Keep solutions out of memory. Measure top-k and time to identify the cause. | W50a, TD19 (provider capability) | Image adapter and evaluation scenario | W50a, WK07 | 1.5–2 h / 2 h | T53b | Default | The report claims that a provider without vision capability read an image, or the evaluation set leaks the answer. |
| W40-R07 | R07 | G10 | Release R07 using T54 and the W40/W41 framework from R00. | W40, W41 | Scenario in the kit | W50a, W50b, W40-R02, W40, W41 | 1–2 h / 2 h | T54g | Default | The rehearsal uses the real ledger. |

---

<a id="r08--review-có-chiến-lược-devtestreview-theo-dag"></a>

## R08 — review strategy and a DAG for development, testing and review

Prerequisites: R03, R04, R05. Delivery gate: CG-R08.

| ID | Release | Gap | Deliverable | Reuse | Expected edit scope | Dependencies | Estimate / cap | Test cases before implementation | Stop or split when | Task-specific blockers to completion |
|---|---|---|---|---|---|---|---|---|---|---|
| WK08 | R08 | G05, G06, G09, G10 | Verification kit for R08: T01, T04b, T04d, T07b, T08b, T15c, T30, T54h | Kit template | `verify-kit\wf\r08_check.py` | WK0 | 1.5–2 h / 2 h | — | Default | A test case calls a real model. |
| W14b | R08 | G05 | Run independent DAG nodes in multiple slots through `ready_batch` once single-slot behavior is correct (W14a). A held branch must not stop independent work. Reuse the scheduler. | TD13, TD14, TD10 | Integration layer in `onecrew/v2/` | W14a, W18, WK08 | 1.5–2 h / 2 h | T04d | Default | Two nodes write to the same scope concurrently. |
| W15 | R08 | G05, G04 | Run reviews and tests on a fixed snapshot while development continues on a different version. | TD04 | `onecrew/v2/verifiers/reviewer.py`, coordinator | W14b, W26 | 1–2 h / 2 h | T04b, T01 | Default | The review diff includes changes made after the snapshot. |
| W33b | R08 | G10 | Complete the executor interface for stop, pause at a safe point, isolation and recovery according to the capabilities declared in W33a. Provide the Windows supervisor adapter and the Claude Code hook adapter. | TD11, TD05 | Interface in the wheel, v1 adapter | W33a, WK08 | 1.5–2 h / 2 h | T15c | Default | A pause command is sent to an executor that did not declare the capability. |
| W36 | R08 | G06, G09 | Track generations, record and disregard late or duplicate results, and pause managed workers at a safe point. | TD10 (fencing), TD18 (late closure) | `control.py` (extracted part), coordinator | W33b, W18 | 1.5–2 h / 2 h | T07b | Default | The same work is charged twice. |
| W37b | R08 | G09, G03 | Persist intent, preserve idempotency and reconcile at all four crash points. Distinguish checkpoint recovery from automatic startup after a reboot. | TD16, TD11 (`host` does not resurrect workers) | `v2/verdict.py`, coordinator | W33b, W37a | 1.5–2 h / 2 h | T08b, T30 | Default | An operation with an unknown outcome is rerun, or a saved receipt is lost. |
| W40-R08 | R08 | G10 | Release R08 using T54 and W40/W41 from R00. The new pause state (class B) applies only to `plan-ns:` roots. | W40, W41 | Scenario in the kit | W14b, W15, W33b, W36, W37b, W40-R03, W40-R04, W40-R05, W40, W41 | 1–2 h / 2 h | T54h | Default | The rehearsal uses the real ledger. |

---

<a id="rp--reviewer-và-cố-vấn-đa-provider"></a>

## RP — reviewers and advisors across providers

Prerequisites: R00. Delivery gate: CG-RP.

| ID | Release | Gap | Deliverable | Reuse | Expected edit scope | Dependencies | Estimate / cap | Test cases before implementation | Stop or split when | Task-specific blockers to completion |
|---|---|---|---|---|---|---|---|---|---|---|
| WKP | RP | G07 | Verification kit for RP: T40a, T40b, T40c, T54i | Kit template | `verify-kit\wf\rp_check.py` | WK0 | 1–1.5 h / 2 h | — | Default | A fake-CLI matrix cell counts as a real run. |
| W43 | RP | G07 | For reviewers and advisors (P1.0), the contract names `provider` (`claude`, `codex` or `kiro`) and `model`. Use a read-only CLI for each provider and record provider and model in the receipt. Assess independence by vendor. If quota is exhausted, report an inconclusive verdict without switching providers. Retain the owner-manual milestone. Start with a short PoC for headless CLI execution, JSON output and no file writes. The model-based decider belongs to RD. | TD04 (`verifiers/reviewer.py`), TD19, TD21 | `onecrew/v2/verifiers/`, `contract.py` | WKP, W27a | 2 h / 2 h | T40a; General inspection: T40b | If the cap is exceeded, separate the proof of concept and Codex work from Kiro and the independence rules. | Changing the provider requires a code edit instead of a contract-field change, or a receipt omits the provider. |
| W45 | RP | G07 | Exercise each of the six provider/role cells (R3): `claude`, `codex`, `kiro` × reviewer or advisor. From the installed build, use the real CLI on a read-only sample artifact with the provider and model pinned in the program contract. Record each receipt and build hash. If an account, quota or tool is missing, mark that cell unverified and keep the pin. Completion requires an accurate six-row matrix regardless of how many cells passed (`đạt`, see `03-HOP-DONG-DRAFT.vi.md#51-provider-ba-điều-kiện-tách-riêng`, historical reference). | W43 | Scenario in the verification kit | W43, W40, WKP | 1–2 h / 2 h | T40b | Default | A fake-CLI cell counts as passing, a missing cell is marked `đạt` (passed), a matrix row or build hash is missing, or P1.0 is declared complete while any cell has yet to pass. |
| W40-RP | RP | G10 | Release RP using T54 and W40/W41 from R00. Ship the real-tested subset (T40c). In the notes and accompanying matrix, mark only cells usable on the delivered build as `dùng được` under the HL validity rules (see `03-HOP-DONG-DRAFT.vi.md#52-bằng-chứng-qua-nhiều-phiên-bản-và-artifact-cuối`, historical reference). Give each other cell’s status for this build and the reason. One usable cell suffices for delivery. Full P1.0 completion is not required. Ship the shared HL/NL validity evaluator in the kit for later gates, without provider-specific branching. | W40, W41 | Scenario in the kit | W43, W45, W40, W41 | 1–2 h / 2 h | T54i, T40c | Default | The release notes claim an unverified cell passed, the published subset includes a receipt from a different build, or RP is held solely because some cells have not yet passed (`đạt`). |

---

<a id="rx1--adapter-kiểm-đầu-ra-tài-liệu"></a>

## RX1 — verification adapters for document outputs

Prerequisites: R00. Delivery gate: CG-RX1.

| ID | Release | Gap | Deliverable | Reuse | Expected edit scope | Dependencies | Estimate / cap | Test cases before implementation | Stop or split when | Task-specific blockers to completion |
|---|---|---|---|---|---|---|---|---|---|---|
| WKX1 | RX1 | G10 | Verification kit for RX1: T14a, T23, T54j | Kit template | `verify-kit\wf\rx1_check.py` | WK0 | 1–1.5 h / 2 h | — | Default | A new-capability case lacks a negative control. |
| W22 | RX1 | G10 | Provide v2 verifier adapters for document outputs, checking sources, structure, links and IDs. The core enforces the adapter’s authority limit. R04’s engine is not required. | TD04 (plugin interface) | `onecrew/v2/verifiers/` (new adapter) | WKX1 | 1.5–2 h / 2 h | T14a, T23 | Default | The core contains a document-specific branch (`if loại == tài liệu`). |
| W40-RX1 | RX1 | G10 | Release the RX1 document adapter under T54 using W40/W41 from R00. Rehearse one document root end to end on the installed build (the document portion of the former P-0). | W40, W41 | Scenario in the kit | W22, W40, W41 | 1–2 h / 2 h | T54j | Default | The rehearsal runs from the checkout. |

---

<a id="rx2--adapter-kiểm-đầu-ra-dữ-liệu-và-vận-hành"></a>

## RX2 — verification adapters for data and operations outputs

Prerequisites: R00, RX1. Delivery gate: CG-RX2.

| ID | Release | Gap | Deliverable | Reuse | Expected edit scope | Dependencies | Estimate / cap | Test cases before implementation | Stop or split when | Task-specific blockers to completion |
|---|---|---|---|---|---|---|---|---|---|---|
| WKX2 | RX2 | G10, G04 | Verification kit for RX2: T14b, T54k | Kit template | `verify-kit\wf\rx2_check.py` | WK0 | 1–1.5 h / 2 h | — | Default | A new-capability case lacks a negative control. |
| W39 | RX2 | G10, G04 | Provide adapters for data outputs (schema, reconciliation and samples) and operational outputs (preconditions, postconditions, receipts and reconciliation). Identify non-Git artifacts. | TD04, TD32 (lease structure) | `onecrew/v2/verifiers/` (adapter) | W22, WKX2 | 2 h / 2 h | T14b | If the cap is exceeded, separate data work from operations work. | The core branches on the type of work. |
| W40-RX2 | RX2 | G10 | Release the RX2 data and operations adapters under T54 using W40/W41 from R00. Give non-Git artifacts an identity. | W40, W41 | Scenario in the kit | W39, W40-RX1, W40, W41 | 1–2 h / 2 h | T54k | Default | A non-Git artifact lacks an identity. |

---

<a id="kiểm-tích-hợp-pilot-tích-lũy-và-cổng-cuối"></a>

## Integration checks, cumulative pilot and final gate

- **Integration checks (KN).** Run each part as soon as the build contains both releases, during the delivery gate of whichever release finishes later. Record its result separately. It does not determine either release’s task DoD. The final gate requires every KN.
- **Per-release trials.** After a release passes its delivery gate, use the pilot grant (03 §2.2) to install that build in an isolated venv and state root for suitable real tasks. Pin the version for each task and collect data automatically where possible. Trying one release does not hold up the next.
- **PL-A and PL-B.** These are the two formal measurement points in the cumulative pilot (at least ten real tasks covering all four output types). Neither holds a release. The final gate requires PL-B.

| ID | Release | Gap | Deliverable | Reuse | Expected edit scope | Dependencies | Estimate / cap | Test cases before implementation | Stop or split when | Task-specific blockers to completion |
|---|---|---|---|---|---|---|---|---|---|---|
| WKN | KN | G11, G08 | Build the cross-release integration kit for T36c, T46b and T47b. Run each part when the build contains both of its releases. | Kit template | `verify-kit\wf\kn_check.py` | WK0 | 1–1.5 h / 2 h | — | Default | A cross-release integration part is counted in the DoD of one release. |
| WKPL | PL | G10, G11 | Build the pilot and final-gate kit for T14c, T35b, T35c, T45b, T45c, T45d, T45e, T40d and T55a. | Kit template and report-validation script | `verify-kit\wf\pl_check.py` | WK0 | 1.5–2 h / 2 h | — | Default | A simulated receipt counts as a pilot result. |
| W38b | PL-A | G11 | **PL-A.** Run the first three actual tasks (code and documentation), selected by the owner, on an isolated installation with its own venv and state root. The trial build must include R02, R03 and RX1 and have passed their delivery gates. Pin the version for each task and measure according to `00-THIET-KE-WORKFLOW-CHUNG.vi.md#9-số-đo-hiệu-quả-và-baseline`, historical reference. Record trials from earlier versions with their versions. They do not replace PL-A. | W23b, W23c, TD27 | Measurement sheet `DO-10-VIEC.csv` | W40-R01, W40-R02, W40-R03, W40-RX1, WKPL | over several days; each entry ≤ 0.5 h | T35b; entry gate: T45b | If a real task fails because of the trial build, record the failure and follow the release instructions to revert. Do not fix the build within the pilot task. | Waiting time is counted as user time, or AC3 is credited with covering all four output types. |
| W38c | PL-B | G11 | **PL-B.** Accumulate at least ten real tasks including at least one data task and one operations task. For work selected by the owner, use an independent reviewer from another vendor and a genuinely passing (`đạt`) cell in RP’s tested subset (T40b, T40c). Report acceptance by version and stage (03 §5). Each item of evidence records the build hash on which it ran (03 §5.2). | W23b, W23c, TD27 | Measurement sheet | W38b, W40-RX2, W40-RP, W40-R05, WKPL | over several days | T35c, T14c; entry gate: T45c | Same as W38b. | The report claims an acceptance criterion was met when the completed pilot stage does not demonstrate it. |
| W38d | KET | G11, G10 | Compare pilot evidence with the final artifact (see `03-HOP-DONG-DRAFT.vi.md#52-bằng-chứng-qua-nhiều-phiên-bản-và-artifact-cuối`, historical reference). All gates on that artifact use the comparison through W40-RP’s shared evaluator. CG-KET combines all KQ1–KQ7 conditions in 03 §5.3, exercised by T55’s CK cases. Analyze changes since the pilot hash by mapping changed wheel files to the dependencies of each acceptance item and propagating impact through the closure function extracted from v1. Unaffected items retain their evidence and original hashes. Run additional checks on the final artifact for affected items. Record remaining gaps. Do not rerun the whole pilot or relabel historical evidence with a new hash. | TD13 (`v1:amendment.py:23`, `affected_tasks`, extracted in W14a), W41 (T13b and T49b on a pilot ledger copy), W45 (rerun affected provider cells) | `verify-kit\wf\pl_check.py` (comparison), dependency map in the pilot report | W38c, W40-R06, W40-R07, W40-R08 | 1–2 h / 2 h | T45e, T55a | If the cap is exceeded, separate impact analysis from additional verification. | The process inherits evidence without analysis, changes the hash of historical evidence, skips an additional check for an affected item, or reruns the entire pilot by default. |

---

<a id="hoãn-nhánh-có-điều-kiện-giữ-yêu-cầu-và-testcase"></a>

## Deferred branches — entry conditions, requirements and test cases

These branches are outside program acceptance. No program task depends on them, directly or transitively (K-REL). Their requirements, clauses and test cases remain in the `thiết kế` (design) state. Each branch opens under a separate root when its conditions are met (see @0). Roadmap items DT1–DT3, RF and RW have no tasks here. R02 and R03 collect the data for DT1.

| ID | Release | Gap | Deliverable | Reuse | Dependencies | Test cases before implementation | Entry condition or reason for deferral |
|---|---|---|---|---|---|---|---|
| WK-D | RD | G07 | Verification kit for T09b, T09c, T44a and T44b. Use a fake adapter for tests and run the real benchmark separately. | Kit template | W26 | — | Same as W25. |
| W25 (S) | RD | G07 | Investigate local model and runtime candidates suitable for the machine. Design the benchmark according to @0. No installations, downloads or paid calls. | TD20 | W26 | — | The WF program has been accepted and the pilot shows enough optional reviews to justify reducing them. |
| W25b | RD | G07 | Run the real benchmark on a labeled set. Installing the runtime and downloading the model require U2 authority when RD opens. | — | W25, WK-D | T44a | W25 conditions plus permission to install and download. |
| W27b | RD | G07 | Configure the decider adapter according to the user’s preferences, for example Jev first and a local model as fallback. The order is a configuration choice, independent of model quality. Pin the decision role, bound the fallback chain, classify errors and record intent before each call. | TD19, TD20, TD21, TD09 | W25, W26, WK-D | T09b | Same as W25. |
| W28 | RD | G07 | Run the decider in shadow mode alongside the rules and measure false SKIPs as defined in 00 §8. Enable model-issued `SKIP` only when the rate is below the predefined threshold. | TD27 (evaluation axes) | W27b, W25b | T44b | Same as W25. |
| W29 | RD | G07 | Have `init` ask once about the local model and save the choice. Handle a missing runtime or model, a failed download and user refusal. Do not download models in tests. | TD05 (`install.py`) | W27b | T09c | Same as W25. |
| WK-R | RR | G09 | Verification kit for T10a and T10b. | Kit template | W33b | — | Same as W34. |
| W34 | RR | G09 | Share admission and reservation logic. Distinguish a model call from a CPU-only command. Apply CPU, RAM, provider and device limits, limit work in progress, queue verification and measure per-item budgets at the executor boundary (A7b). | TD10, TD32, TD06 | W33b, WK-R | T10a | A single-user machine must work with one slot in `ready_batch` order. Open this branch when the pilot records resource waits or actual concurrent execution. |
| W35 | RR | G09 | Unblock stalled work first, increase priority with time spent waiting and acquire resources in a fixed order. Preserve single-slot correctness. | TD13 (`ready_batch`) | W34 | T10b | Same as W34. |
| WK-L | RL | G11 | Verification kit for T34a and T34b. | Kit template | W49b | — | Same as W42. |
| W42 | RL | G11 | Evaluate a rule before activation. An advisory rule may activate automatically only under an existing grant (O5). A rule that changes authority, budget or gates requires U2. | TD23, TD22 | W49b, W38c, WK-L | T34a, T34b | After PL-B, and only if evaluation shows that the same error or rule still needs repeated reminders (ROADMAP §5, RL row, A2 condition). Recording a lesson in R06 does not depend on RL. |

Consolidating the SOL and plan revision stores is also deferred to avoid a mid-program migration (HD-37, ROADMAP §9).

---

<a id="cổng"></a>

## Gates

The cases below span several tasks or two releases. A gate owns each case. Every CG-Rnn delivery gate also requires a passing release kit against the `git archive` build, successful packaging by W40-Rnn (W40 and W41 in R00) on the **same build hash**, an independent review of the release diff, and a document self-check reporting `PROBLEMS: 0` (see @0).

| Gate | Test-case parts | When it runs or passes |
|---|---|---|
| CG-R00 | T45a | Before delivering the trial build, the T33a, T13b and T49b receipts must exist and identify the same build hash. |
| CG-R05 | T16b, T17c | After all R05 tasks finish. T16b needs W14a, W17, W18 and W19 together. T17c needs W18 branch holds and W30c answer application. |
| KN-R01-R02 | T46b | The build includes both R01 and R02. |
| KN-R02-R03 | T47b | The build includes both R02 and R03. |
| KN-R03-R04 | T36c | The build includes both R03 and R04. |
| CG-KET | T45d, T40d | Combine KQ1–KQ7 (03 §5.3). All delivery gates, integration checks, PL-B and the final-artifact comparison (W38d) must pass. Real-use evidence must be valid for the final artifact under HL, the entry-gate history must be correct and the hook unchanged. Require the provider capabilities in KQ6. Published claims must stay within the evidence. The P1.0 row states full or partial coverage according to the matrix (T40d). That row does not hold the gate. |

<a id="đồ-thị-và-đường-tới-bản-dùng-thử-đầu-tiên"></a>

## Dependency graph and path to the first trial build

```
P0/P0b (contracts in progress) ─▶ R00 ─┬─▶ R01 ─┬─▶ R03 ─┬─▶ R05 ─┬─▶ R06 (requires R02)
                                       │        │        │  (R04)─┘  └─▶ R08 (requires R03, R04)
                                       ├─▶ R02 ─┴─ KN-R01-R02, KN-R02-R03 (integration checks)
                                       │   └──▶ R07
                                       ├─▶ R04 ─── KN-R03-R04
                                       ├─▶ RP
                                       └─▶ RX1 ─▶ RX2

Cumulative pilot: (R02, R03, RX1) ─▶ [T45b] PL-A ─▶ (R05, RP, RX2) ─▶ [T45c] PL-B ─▶ (R06, R07, R08) ─▶ W38d compares pilot evidence with the final artifact ─▶ CG-KET (T45d, T40d) ─▶ Program acceptance
Deferred side branches: R05 ─▶ RD; R08 ─▶ RR; R06 + PL-B ─▶ RL
```

- **First trial with WF features (R01).** The dependency closure of W40-R01 contains 15 tasks, all in R00 and R01. Revision 2 required 47 tasks before P-A, including executor and recovery work. The path is WK0 → WK00 → W03 → W11a → W12a → W46a → W27a → W40 → W41 → WK01 → W47 → W23a → W30a → W31a → W40-R01 → delivery gate CG-R01. Use the pilot grant to install the build in an isolated venv and try it. No additional approval is required.
- **R00 trial build.** Deliver 2.2.x with `compat scan`, plan-name validation and typed advisor errors in the same way after CG-R00.
- **Default execution order.** Roadmap priorities give R00 → R01 → R02 → R03 → R04 → R05 → R06 → R07 → R08. Insert RP after R00 if providers actually block work. Start RX1 and RX2 when their output types are first needed. The coordinator chooses the order within dependencies (Q1). This sequence creates no new dependencies.
- **One writer at a time.** Tasks touching `onecrew/v2/plan.py` must run sequentially, even across releases otherwise running in parallel: W11a → W46a (R00), W06 → W04 → W11b → W12b (R04), then W08 (R05).
- Investigation tasks (S) are read-only and may run earlier.

<a id="ánh-xạ-62-id-task-cũ"></a>

## Mapping the 62 former task IDs

Each revision 2 task ID (night of 22 October) appears exactly once. “Keep” retains both ID and placement. “Move” retains the ID but changes the release. “Split” assigns the work to several tasks with related ID suffixes. “Replace” transfers the obligation to another task. “Defer” moves the work to a conditional branch. Every acceptance criterion is retained, and each old task’s test-case parts follow its successor (see @0). K-MAP62 checks this table and the corresponding column in ROADMAP §7.

| Former ID | Former milestone | Action | New ID | New release | Reason |
|---|---|---|---|---|---|
| WK-D | WF-D | Defer | WK-D | RD | Deferred branch RD is outside program scope. See ROADMAP §5 and the entry conditions above. |
| WK-L | WF-L | Defer | WK-L | RL | Deferred branch RL is outside program scope. See ROADMAP §5 and the entry conditions above. |
| WK-R | WF-R | Defer | WK-R | RR | Deferred branch RR is outside program scope. See ROADMAP §5 and the entry conditions above. |
| WK0 | WF-M1 | Keep | WK0 | R00 | Kit-guard and the document self-check underpin every verification kit and are still prepared during submission. |
| WK1a | WF-M1 | Split | WK00, WK04a, WK04b | R00, R04 | Split the kit by the release being verified. T20 and T48a belong to R00, authority to R04. |
| WK1b | WF-M1 | Split | WK00, WK04a, WK04b, WK05a | R00, R04, R05 | T13a and T49a in R00, T03, T05 and T25 in R04, and T06, T22 and T31 in R05. |
| WK2a | WF-M2 | Split | WK03, WK04a, WK05a, WK05b, WK08 | R03, R04, R05, R08 | T41 in R03, T04a in R04, findings and repairs in R05, and T04b and parallel execution in R08. |
| WK2b | WF-M2 | Split | WK01, WK02, WK03, WK05a, WKX1, WKP, WKN | R01, R02, R03, R05, RX1, RP, KN | R01 presents the proposal. R02 covers outcomes and continuation packages, R03 notifications, R05 findings in the handover, RX1 documents, RP providers, and KN the R01–R02 integration. |
| WK3 | WF-M3 | Split | WK00, WK01, WK03, WK04a, WK05b, WK08, WKN | R00, R01, R03, R04, R05, R08, KN | T09a in R00, T27 in R01, T43b and T47a in R03, T02 and T36a in R04, decisions in R05, T01 in R08, and T36c and T47b in KN. |
| WK4 | WF-M4 | Split | WK03, WK05b, WK08 | R03, R05, R08 | T15b in R03, T08a in R05, and T07b, T08b, T15c and T30 in R08. |
| WK5 | WF-M5 | Split | WK00, WK01, WK04b, WKP, WKX2, WKPL | R00, R01, R04, RP, RX2, PL | Each release has its own packaging and rehearsal. WKPL covers the pilot and final gate. |
| W01 | WF-M1 | Move | W01 | R04 | R04 depends on root-level authority. This investigation is read-only. |
| W02 | WF-M1 | Move | W02 | R04 | The root contract’s grant and lint checks form part of R04’s core. |
| W03 | WF-M1 | Move | W03 | R00 | R01 (HD-05 records in T50b), R02, R03 and R04 all require decisions attributed to the correct actor. R00 is their only common ancestor (ROADMAP §7 updated). |
| W04 | WF-M1 | Move | W04 | R04 | R04 separates internal plan revisions from contract revisions. |
| W05 | WF-M1 | Move | W05 | R04 | R04 checks for weakened acceptance criteria alongside authority checks. |
| W06 | WF-M1 | Move | W06 | R04 | R04 provides the three node states and `requires` for the sequential engine. |
| W07 | WF-M1 | Move | W07 | R05 | R05 binds evidence to artifacts. Earlier slices only read existing v2 evidence. |
| W08 | WF-M1 | Move | W08 | R05 | R05 introduces the justification for reusing evidence alongside findings and rechecks. |
| W09 | WF-M1 | Move | W09 | R05 | R05 is the first release that uses long-lived evidence for findings and repairs. |
| W10 | WF-M1 | Move | W10 | R04 | In R04, splitting, retrying or restarting must preserve the budget. |
| W11 | WF-M1 | Split | W11a, W11b | R00, R04 | R00 provides the event-type registry and old-version comparator needed by every later release that writes events. Workflow versioning belongs to R04. |
| W12 | WF-M1 | Split | W12a, W12b | R00, R04 | R00 validates names and refuses duplicates without changing storage paths. R04 introduces namespacing, one approval source and one writer. |
| W13 | WF-M2 | Move | W13 | R04 | R04 selects the single-slot engine before parallel execution is enabled. |
| W14 | WF-M2 | Split | W14a, W14b | R04, R08 | R04 runs sequentially in one slot. R08 adds parallel execution. |
| W15 | WF-M2 | Move | W15 | R08 | R08 needs snapshots while development proceeds concurrently. Sequential execution already uses v2 artifact pinning. |
| W16 | WF-M2 | Move | W16 | R05 | R05 runs the test-preparation node before implementation on the sequential engine. |
| W17 | WF-M2 | Move | W17 | R05 | R05 adds the v2 plan finding register. |
| W18 | WF-M2 | Move | W18 | R05 | R05 handles the sequential case. W33b and W36 in R08 stop a worker at a safe point. |
| W19 | WF-M2 | Move | W19 | R05 | R05 fixes the failing case first, then checks the affected cases. |
| W20 | WF-M2 | Move | W20, W51 | R05 | R05 retains the repair-loop work. W51 separately handles false stops while work is progressing. |
| W21 | WF-M2 | Move | W21 | R05 | R05’s integration node blocks the `verified` state when integration fails. |
| W22 | WF-M2 | Move | W22 | RX1 | RX1 uses a v2 verifier-style document adapter without requiring the engine. |
| W23a | WF-M2 | Split | W23a, W32a, W23d | R01, R03, R05 | R01 covers presentation and handover by acceptance criterion. R03 adds the status line and ETA (W32a). R05 adds handover by finding. |
| W23b | WF-M2 | Split | W23b, W48a, W48b, W23c, W49a, W49b | R02, R03, R06 | R02 covers outcomes, interventions, continuation packages and context. R03 adds metrics, R06 incidents and lessons. |
| W24 | WF-M2 | Split | W24, W24b | R03 | R03. Exception notifications are a new policy (RV08). |
| W25 | WF-D | Defer | W25 | RD | Deferred branch RD is outside program scope. See ROADMAP §5 and the entry conditions above. |
| W25b | WF-D | Defer | W25b | RD | Deferred branch RD is outside program scope. See ROADMAP §5 and the entry conditions above. |
| W26 | WF-M3 | Move | W26 | R05 | R05 supplies rule-based review decisions. R08 reuses them. |
| W27a | WF-M3 | Move | W27a | R00 | R00 fixes the 2.2 defect. Both RP and R01 use the fix. |
| W27b | WF-D | Defer | W27b | RD | Deferred branch RD is outside program scope. See ROADMAP §5 and the entry conditions above. |
| W28 | WF-D | Defer | W28 | RD | Deferred branch RD is outside program scope. See ROADMAP §5 and the entry conditions above. |
| W29 | WF-D | Defer | W29 | RD | Deferred branch RD is outside program scope. See ROADMAP §5 and the entry conditions above. |
| W30 | WF-M3 | Split | W30a, W30b, W30c | R01, R03, R05 | R01 provides decision cards. R03 records the answer and selection. R05 applies the selection to state, which requires class B events on the `plan-ns:` roots introduced in R04. |
| W31 | WF-M3 | Split | W31a, W31b | R01, R04 | R01 caps investigation at step 0. R04 scopes unknowns during execution. |
| W32 | WF-M3 | Split | W32a, W32b | R03, R04 | R03 handles the baseline, ETA and additional work. R04 sets the cap and task-splitting rules. |
| W33 | WF-M4 | Split | W33a, W33b | R03, R08 | R03 provides observations and capability declarations. R08 provides the full executor interface. |
| W34 | WF-R | Defer | W34 | RR | Deferred branch RR is outside program scope. See ROADMAP §5 and the entry conditions above. |
| W35 | WF-R | Defer | W35 | RR | Deferred branch RR is outside program scope. See ROADMAP §5 and the entry conditions above. |
| W36 | WF-M4 | Move | W36 | R08 | R08 needs generation tracking and late-result handling for parallel execution. |
| W37 | WF-M4 | Split | W37a, W37b | R05, R08 | R05 reconciles before retry. R08 persists intent across crashes. |
| W38a | WF-M5 | Replace | W40-R01, W40-RX1 | R01, RX1 | Rehearse every build. W40-R01 covers the code root (T33b), W40-RX1 the document root, and each W40-Rnn its own release scope. |
| W38b | WF-M5 | Move | W38b | PL-A | PL-A covers the first three actual tasks on a trial build containing R02, R03 and RX1. |
| W38c | WF-M5 | Move | W38c | PL-B | PL-B accumulates ten pilot tasks across all four output types. |
| W39 | WF-M5 | Move | W39 | RX2 | RX2 adds data and operations adapters when these output types are first used. |
| W40 | WF-M5 | Split | W40, W40-R01, W40-R02, W40-R03, W40-R04, W40-R05, W40-R06, W40-R07, W40-R08, W40-RP, W40-RX1, W40-RX2 | R00, R01, R02, R03, R04, R05, R06, R07, R08, RP, RX1, RX2 | R00 supplies the framework. Each release packages its components and verifies the installed build. |
| W41 | WF-M5 | Split | W41, W40-R01, W40-R02, W40-R03, W40-R04, W40-R05, W40-R06, W40-R07, W40-R08, W40-RP, W40-RX1, W40-RX2 | R00, R01, R02, R03, R04, R05, R06, R07, R08, RP, RX1, RX2 | R00 provides the rehearsal framework (2.1 → 2.2.x). Each release rehearses upgrade and rollback for its own scope. |
| W42 | WF-L | Defer | W42 | RL | Deferred branch RL is outside program scope. See ROADMAP §5 and the entry conditions above. |
| W43 | WF-M2 | Move | W43 | RP | RP provides per-provider reviewers and advisors and can ship early after R00. |
| W44 | WF-M2 | Move | W44 | R03 | R03 provides `verdict.run_started` and the four outcomes (P1.1). |
| W45 | WF-M5 | Move | W45 | RP | RP exercises all six provider/role cells in real runs. |
| W46 | WF-M1 | Split | W46a, W46b | R00, R04 | R00 scans `plan:` roots and distinguishes read blockers from continuation blockers. R04 adds namespaces, B1 and B3. |
