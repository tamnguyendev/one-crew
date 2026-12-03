<a id="đặc-tả-testcase--viết-trước-khi-code"></a>

# Test-case specifications — written before implementation

**Status.** Revision 3 (23 October) groups cases by roadmap release (see @0) and incorporates findings F1–F6 from the 23 October review (see @1). “Milestone” became “Release.” T08, T18, T24, T36, T46, T47 and T48 were split into parts. T04d, T15c, T35d and T43c were added. T49 now lists commands by root type and distinguishes blocking a read from blocking continuation. T50–T54 are new. For revision 2 (F1–F9, R1–R8), see @2. Every case below has status `testcase-đã-đặc-tả` (specified). **No executable tests were created or modified in this revision.** “Existing coverage” identifies existing tests that cover part of a case, or states that there are none. Cases marked “rerun” identify the commit and the run. The remaining tests were not rerun in this review.

<a id="quy-ước-hd-39-hd-40"></a>

## Conventions (HD-39, HD-40)

- **Executable tests before implementation.** Each test-case part must exist as an executable test in its owning release’s kit before a worker implements that part. The kit is written after program contract approval and is subject to kit-guard (WK0, see @0).
- **Four change types.** Each part declares exactly one type. Apply the evidence requirements for that type in the [task specification](04-TASKS.en.md#quy-ước-chung).
  - `sửa lỗi` (bug fix). The assertion must fail on the unfixed code for the specified defect, checking its behavior or error message. It must then pass on the fixed commit’s artifact.
  - `năng lực mới` (new capability). The assertion must pass on the implementation and fail on at least one negative control that violates it, such as a mutant or a stub returning an incorrect value. A failure caused by a missing module is insufficient.
  - `tái sử dụng/hồi quy` (reuse or regression). Existing component tests must pass before and after. For a new connection, the integration test must pass when wired correctly and fail when miswired or when the reused function is never called. An already correct baseline need not fail.
  - `kiến trúc/tài liệu` (architecture or documentation). Specify the check, such as a review against defined criteria or a script, and demonstrate that it detects a deliberately introduced violation.
- Only a bug-fix case requires the assertion to fail **on the code before the fix**. There is no universal “fail first” rule.
- **Verifier self-tests.** For bug fixes and new capabilities, the kit must detect both an incomplete fix and an overbroad fix. For reuse or regression, it must detect incorrect wiring. These negative controls establish the quality of the verifier. The product still needs separate evidence.
- **Infrastructure errors.** Record import failures, missing environments, broken harnesses and infrastructure timeouts as ERROR. They count as neither failed assertions nor passes.
- **Simulations.** For mocks, fake adapters, fake CLIs or simulated sessions, record in “What this proves / does not prove” that the simulation covers only the interface or authority. State which integration has not been exercised. A simulation never counts as integration evidence.
- **Release prerequisites.** A release cannot be required to pass a scenario that needs a capability from another release outside its ancestry. Keep the assertion and assign it to the release that provides the capability or to an integration check (KN).
- **Adding coverage.** New knowledge may justify adding a case with recorded provenance. Adding cases or correcting a check to match the existing criteria does not change acceptance. Weakening an expected result or dropping a forbidden result changes acceptance (U1, HD-04).
- **An implementation worker may not modify its own milestone’s verification kit.**

**Format of each test case**
- “Parts by release” follows “Traceability.” A single-part case uses the bare ID (T05). A multi-part case uses suffixes such as T16a, T16b and T16c.
- Every task in a part’s “Required capabilities” must belong to its release or one of that release’s ancestors in the [release table](04-TASKS.en.md#release-và-dependency). Program releases do not require tasks from deferred branches RD, RR or RL. An integration part names its KN check (e.g., KN-R01-R02) and draws on those two releases and their ancestors. Pilot parts use PL-A or PL-B. Final-gate parts use KET.
- Each part has exactly one owner. It can belong to a task’s definition of done (DoD), a pilot entry gate, a release delivery gate, the final gate or an integration check. Other tasks needed for a DoD must finish before the owning task. An entry gate cannot depend on the stage it opens. See the [ownership conventions](04-TASKS.en.md#quy-ước-chung).
- “Required capabilities” includes each task in [04](04-TASKS.en.md) that lists this part in “Test cases before implementation” as a DoD or shared check, plus any other task the part requires. Exclude tasks that list the part as their own entry gate. “Traceability” names exactly the tasks that list any part of this case in that column.
- Give every expected or forbidden assertion a unique label, [E1], [E2], and so on, numbered continuously across both sections. In a multi-part case, put the part immediately after the label, e.g., “[E3] (T16b) …”. Use “(all parts)” if it applies to every part.
- List one evidence entry per assertion label. Give enough detail for someone else to repeat the check, such as the ledger event and field, what to count, which before/after values to compare or which log file to inspect.

**Types of check**
- `unit` (unit test) exercises a function or module.
- `tích hợp` (integration test) runs multiple modules against a temporary ledger.
- `kịch bản` (scenario) exercises the CLI end to end with a temporary repository and ledger.
- `tiêm lỗi` (fault injection) forces a failure at the specified step.
- `rà` (review) checks code or documentation against stated criteria.

---

<a id="t01--revision-đổi-khi-decisionreview-đang-chạy"></a>

## T01 — Revision changes while a decision or review is in flight
- **Traceability:** YC07, YC09, YC10 · G02, G04, G07 · HD-17, HD-18, HD-20 · W15 (R08).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T01 | R08 | New capability | W15, W26 | Verify that real rule-based decisions and review results are keyed by (artifact, revision). Old results cannot apply to a new revision. The fake reviewer exercises the interface only. This does not exercise a model-based decider (RD, T09b) or a real reviewer calling a model. |

- **Preconditions:** The root contains node N at artifact A1 and acceptance revision R1. A rule-based decision and a review of N are both in progress on snapshot A1/R1.
- **Fixture:** Use a temporary ledger. Introduce a controllable delay before the W26 decision layer records its result. A fake reviewer on a fixed snapshot (W15) also returns after a controllable delay. This milestone has no model-based decider.
- **Action and fault injection:** During the delay, record revision R2 (changing N’s acceptance criteria) or artifact A2. Then allow the decision layer and reviewer to return their A1/R1 results.
- **Expected result:**
  - [E1] Record results keyed by (A1, R1) against A1/R1 and mark them `stale` with respect to A2/R2.
  - [E2] N at A2/R2 requires a new decision or review.
  - [E3] Neither a `SKIP` nor a pass from the old results applies to A2/R2.
- **Forbidden results:**
  - [E4] An old result moves N at A2/R2 to `verified` or `SKIP`.
  - [E5] An old result is lost. Keep it for traceability.
- **Evidence:**
  - [E1] In the ledger, the decision event and review receipt both carry the key (A1, R1). Their status relative to A2/R2 is `stale`.
  - [E2] For N at A2/R2, `plan show` shows that the decision and review still need to run. No result carries A2 or R2 as its key.
  - [E3] Count `SKIP` or pass events keyed by A2 or R2 that originated from the (A1, R1) results. Expected count: 0.
  - [E4] Compare N at A2/R2 before and after the old results arrive. It must not become `verified` or `SKIP`. A negative control that applies results without checking their keys must fail the test.
  - [E5] Both (A1, R1) records remain in the ledger after R2/A2 is recorded. The number of records for N must not decrease.
- **Check type:** Integration and fault injection.
- **Existing coverage:** Partial. v2 discards a result if the plan changes during execution (`v2:verdict.py:256`). An amendment made while the advisor is answering causes no write (`tests/test_v2_advisor.py:307`). Consultations have a stale flag (`tests/test_discussion.py:41`). The decision layer lacks this coverage. Tests were inspected for EV-C and EV-D. On the afternoon of 22 October, `tests/test_discussion.py` passed on archive e76c703. `tests/test_v2_advisor.py` was not rerun.

<a id="t02--unknown-cục-bộ-và-toàn-cục"></a>

## T02 — Local and global unknowns
- **Traceability:** YC07 · G02 · HD-09 · W31b (R04).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T02 | R04 | New capability | W31b, W14a | Verify scoped holds on the R04 sequential engine (W14a) and require evidence and an authorized actor to close an unknown. The fake worker covers only its interface with the engine. This does not verify branch holds based on findings (W18, R05) or resolving an unknown through a user decision card (T17c). |

- **Preconditions:** The root has three branches: B1, B2, and B3. The unknown U-loc has `affected=[B1]` and `required_by=[B1.n2]`. The unknown U-glob has `affected=root`.
- **Fixture:** A temporary ledger, three branches of two nodes each, and a fake worker.
- **Action:**
  1. Open U-loc. B1.n2 is held while B1.n1, B2 and B3 continue.
  2. Open U-glob. Hold every node in its `required_by` set. Independent nodes keep running.
  3. Try to close U-loc without evidence, then try as an unauthorized actor.
- **Expected Result:**
  - [E1] U-loc holds only B1.n2. U-glob holds only the nodes in its `required_by` set.
  - [E2] Closing an unknown requires both an authorized actor and supporting evidence.
  - [E3] Independent work continues.
- **Forbidden results:**
  - [E4] A local unknown holds the entire root.
  - [E5] An unknown is closed with only the word “resolved” and no evidence.
  - [E6] B1.n2 starts while U-loc remains open.
- **Evidence:**
  - [E1] Inspect per-node hold and release events after steps 1 and 2. The held set must be exactly {B1.n2}, then exactly U-glob’s `required_by` set.
  - [E2] Both close attempts in step 3 are refused. Each reason identifies the missing evidence or unauthorized actor. U-loc remains open in the ledger.
  - [E3] Inspect start and completion events for B1.n1, B2, B3 and nodes independent of U-glob while the relevant unknown is open.
  - [E4] After step 1, exactly one node is held and the root has no hold event.
  - [E5] Every successful close record names an authorized actor and has a nonempty evidence field. Count of successful closes without evidence: 0.
  - [E6] Count B1.n2 start events while U-loc is open. Expected count: 0.
- **Check type:** Integration.
- **Existing coverage:** Missing for unknowns. In v2 an unknown blocks the entire plan (`tests/test_v2_l3.py`, Unknowns@238). All 6 tests passed on archive ee46539 on the afternoon of 22 October. In v1, branch failures can place only the affected scope on hold (`tests/test_branch_inbox.py:52-129`). Those tests were inspected for EV-A and EV-D and were not rerun.

<a id="t03--chia-task-không-mất-acceptance-và-không-reset-ngân-sách"></a>

## T03 — Splitting a task preserves acceptance criteria and the budget
- **Traceability:** YC08 · G08, G09 · HD-12, HD-14 · W04, W10 (R04).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T03 | R04 | New capability | W04, W10 | Split the internal plan revision and account for budget and deadline across the split, a retry recorded in the ledger, and restart by ledger reload. This does not exercise a real child task or worker retry (T16b and T18a in R05). |

- **Preconditions:** Task T (acceptance A_T); there are still 40 calls left in the budget; the deadline is D). The task has already consumed 60/100 calls.
- **Fixture:** temporary ledger. No real worker: retry is a new attempt recorded in the ledger, not consuming a call; restart is reloading state from the ledger in a new process.
- **Action:**
  1. Split T into T1, T2.
  2. Retry T1.
  3. Restart the orchestrator process.
- **Expected Result:**
  - [E1] The union of acceptance T1 and T2 correctly covers A_T: no meaning is lost and no new meaning is added beyond authority.
  - [E2] The remaining total budget is still 40.
  - [E3] The deadline remains D.
  - [E4] Each split records `plan.revised` per HD-05.
- **Forbidden results:**
  - [E5] The budget returns to 100.
  - [E6] The deadline is pushed back.
  - [E7] One item of A_T is no longer in any task.
  - [E8] Splitting tasks generates an approval request for the user.
- **Evidence:**
  - [E1] mapping old acceptance → new recorded in `plan.revised`: each item of A_T points to at least one item of T1 or T2; each item of T1, T2 points to an item of A_T.
  - [E2] pre/post-step 1–3 budget events: remaining total of T1 and T2 = 40.
  - [E3] deadline field of T, T1, T2 pre/post-step: equals D.
  - [E4] count `plan.revised` = number of splits; each record has subject, authority basis, affected node.
  - [E5] post-restart: total limit in ledger remains 100, spent 60; no new budget allocation events.
  - [E6] as [E3]: no record sets deadline after D.
  - [E7] like [E1]: A_T's list of ideas is not mapped as empty; the negative control (removing one idea) makes the test red.
  - [E8] count requests sent to user pre/post: no increase.
- **Check type:** Integration and fault injection by restart.
- **Existing coverage:** Partial. The budget survives a split without resetting. See `tests/test_control.py:80`, `tests/test_goal_budget.py:46`, `tests/test_solution_delivery.py:167,235`, `tests/test_provider_fallback.py:116`, and `tests/test_workflow.py:183`. Acceptance criteria are not yet mapped across the split. Tests were inspected for EV-B and EV-D. On the afternoon of 22 October, `tests/test_provider_fallback.py` passed on archive e76c703. The other files had no valid rerun. In particular, a `tests/test_workflow.py` run affected by MAX_PATH was excluded.

<a id="t04--devtestreview-song-song-dùng-đúng-artifact"></a>

## T04 — Parallel development, testing and review use the correct artifact
- **Traceability:** YC09 · G05 · HD-16, HD-17 · W14a (R04); W16 (R05); W14b, W15 (R08).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T04a | R04 | New capability | W14a, W06 | Exercise the actual slice engine. It schedules by dependency state (`requires`) and uses the existing `parallel.ready_batch` to select ready nodes. This covers the scheduling part of T05 (D and D′). The fake worker covers only the engine interface. Snapshot review (T04b, W15), test preparation (T04c, W16) and external executors (T15c, R08) are separate. |
| T04b | R08 | New capability | W15, W14b | Review a fixed snapshot while development continues on another version. A new artifact needs a new review. The fake worker and reviewer exercise the interface only. No real reviewer model call is tested. |
| T04c | R05 | New capability | W16, W14a | A node prepares tests from the acceptance criteria before implementation, without waiting for code. The fake worker verifies only the interface. The quality of tests written by a real worker is outside this case. |
| T04d | R08 | New capability | W14b, W18 | After single-slot behavior is correct (T04a), use two slots in `ready_batch` to run independent nodes concurrently. A finding holds only consumers of the affected node. Independent nodes continue. The fake worker exercises the engine interface. Actual executor parallelism is outside this case (T15c). |

- **Preconditions:** Node code C, preparation node P (dependent on acceptance, not dependent on C), review node R (dependent on C `produced`). Two nodes from case T05 on the real engine: D depends on C with `requires: verified`; D’ depends on C with `requires: produced`. There is a limit on the number of runs before the experiment starts. (T04d) Two independent nodes E1 and E2, and node F consumes E1. The policy involves two slots.
- **Fixture:** temporary repo, temporary ledger, fake worker.
- **Action:**
  1. (T04c) P runs before C has a commit.
  2. (T04b) C creates artifact A1. R runs on snapshot A1; meanwhile C creates A2.
  3. (T04a) Engine evaluates D and D' when C is newly `produced`; then C becomes `verified`, and engine re-evaluates.
  4. (T04d) Run E1, E2 with two slots; open a finding in E1.
- **Expected Result:**
  - [E1] (T04c) P finished before C.
  - [E2] (T04b) Receipt R records A1, and the diff R receives is correctly from A1.
  - [E3] (T04b) A2 requires a new review.
  - [E4] (T04a) Schedule D only after C is `verified`. C being `produced` is insufficient. D′ may run early once, within its declared allowance.
  - [E9] (T04a) The engine selects ready nodes via the reuse function `parallel.ready_batch` (02, TD13; 04, W14a), not via a second scheduler.
  - [E10] (T04d) E1 and E2 are both in the running state within a period; with one slot, the order follows `ready_batch` as in T04a.
  - [E11] (T04d) The Finding in E1 retains F; E2 finishes.
- **Forbidden results:**
  - [E5] (T04b) R records a pass for A2.
  - [E6] (T04b) R's diff contains changes from A2.
  - [E7] (T04c) P is blocked waiting for C.
  - [E8] (T04a) D runs when C only `produced` but the dependency requires `verified`.
  - [E12] (T04d) Does the finding in E1 retain E2 or retain the root?
- **Evidence:**
  - [E1] event order in the ledger: P's completion event precedes C's creation of A1.
  - [E2] receipt R: artifact field = A1; receipt hash diff = hash diff of A1.
  - [E3] `plan show` after A2 exists: A2's review is in the not-rerun state.
  - [E4] scheduling decisions for D and D' at two review rounds, with reasons (first round for D citing C and required status); count D' starts when C is not `verified` = 1.
  - [E5] count of pass receipts carrying artifact A2 generated from the R run on A1: 0.
  - [E6] the file list in receipt R's diff does not contain a file changed only in A2.
  - [E7] P's scheduled event: no hold or wait event mentions C.
  - [E8] as [E4]: no start D event precedes the C `verified` event.
  - [E9] Integration check: the `parallel.ready_batch` call count is at least 1 every time the engine considers a node (steps 1–3). The negative control selects ready nodes without calling `ready_batch`. It must fail this check even if it produces the same schedule.
  - [E10] start and end events of E1, E2: two execution intervals overlap; at one slot, the order duplicates the `ready_batch` output.
  - [E11] hold event occurs only on F; the end event of E2 happens after the finding open event.
  - [E12] count hold events on E2 or root: 0; the negative control case (holding all running nodes when a finding occurs) results in a failing test.
- **Check type:** A scenario with four parts sharing one fixture. Each part must pass when its owning task finishes.
- **Existing coverage:** Partial. Review uses one tree snapshot (`tests/test_v3_verify_cost.py`, ReviewerDiff@225, and `tests/test_v2_trust_fixes.py`, ReviewerSeesWhatGitTracks@627). Concurrent development, testing, and review are not covered. Tests inspected for EV-C, not rerun.

<a id="t05--dependency-cần-verified-không-chạy-khi-mới-produced"></a>

## T05 — A dependency requiring `verified` cannot run at `produced`
- **Traceability:** YC09 · G03 · HD-15, HD-16 · W06 (R04).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T05 | R04 | New capability | W06 | Call the readiness function directly on a temporary ledger and verify its treatment of state and `requires`. Actual engine scheduling is checked in T04 [E4] and [E8] (T04a, R04). |

- **Preconditions:** Node D depends on node U, with `requires: verified`. Node U is in `produced`.
- **Fixture:** temporary ledger. Directly call the "ready to run" function; this milestone lacks a real scheduler.
- **Action:**
  1. The "ready to run" function evaluates D.
  2. U becomes `verified`; re-evaluate D.
  3. Repeat with `requires: produced` and an allowed limit for running ahead.
  4. Evaluate D with `requires: accepted` when U is newly `verified`.
- **Expected Result:**
  - [E1] At step 1, D is not eligible; the reason cites U and the required status.
  - [E2] After step 2, D is eligible.
  - [E3] With `requires: produced`, D is eligible to run within the declared limits. It is ineligible beyond those limits.
  - [E4] At step 4, D is not eligible.
- **Forbidden results:**
  - [E5] D is considered eligible to run when U only provides `produced` but the dependency requires `verified`.
  - [E6] `verified` is treated as `accepted`.
- **Evidence:**
  - [E1] step 1 function result: "insufficient conditions"; reason includes U's ID and the status requiring `verified`.
  - [E2] step 2 function result: "sufficient conditions".
  - [E3] step 3: function result based on prior execution count: "sufficient conditions" up to the declared limit, "insufficient" on the exceeding run.
  - [E4] step 4 function result: "insufficient conditions"; reason states `accepted` is required.
  - [E5] Same evidence as [E1]. The negative control that treats `produced` as sufficient must fail.
  - [E6] Same evidence as [E4]. The negative control that treats `verified` as `accepted` must fail.
- **Check type:** Unit and integration tests.
- **Existing coverage:** Partial in delivery. A node runs only when every dependency is `passed` (`tests/test_solution_delivery.py:72`, `tests/test_parallel.py:69`). Edges do not yet have a `requires` property. Tests inspected for EV-B, not rerun.

<a id="t06--interfaceinput-đổi-làm-stale-đúng-evidence"></a>

## T06 — Interface or input changes invalidate only the affected evidence
- **Traceability:** YC09 · G04 · HD-18 · W07 (R05).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T06 | R05 | New capability | W07 | Receipts identify input, configuration and environment. Stale evidence names the change. Without a justification for reuse, even a change outside the input files makes evidence stale by default. T22 (W08, after W07) covers retaining validity with justification. Actual engine scheduling of rechecks is outside this case (R05). |

- **Preconditions:** Evidence EV1 of node N is connected to (artifact A, acceptance R, input I, configuration C, environment V).
- **Fixture:** temporary ledger; N has two inputs I1 (interface of another node) and I2.
- **Action:** change each item in turn: I1, then C, then V; finally change a file not belonging to any input before any reuse basis is recorded. Three basis variants (`scope.neutral` declared, path-only, none) require W08, so run at T22.
- **Expected Result:**
  - [E1] Change I1, C, or V: EV1 becomes `stale`, with reason specifying exactly what was changed.
  - [E2] Change external input file without basis for reuse: EV1 `stale` (HD-18 default safety). Maintain validity only via valid basis checked at T22 [E4], after W08.
- **Forbidden results:**
  - [E3] EV1 remains valid after interface change.
  - [E4] Generic stale reason without specifying the changed item.
- **Evidence:**
  - [E1] EV1 state after each I1, C, V change: `stale`; reason field correctly cites I1, C, or V.
  - [E2] Change a file outside the declared inputs without a basis for reuse. EV1 becomes `stale`. The reason identifies the changed artifact and the absence of a basis for reuse. The negative control keeps evidence valid whenever the changed file is outside the inputs. It must fail.
  - [E3] EV1 is invalid as soon as I1 changes. The negative control that leaves a receipt unbound to its input must fail.
  - [E4] Compare reason field with changed items per change: no reason lacks a changed item name.
- **Check type:** Unit and integration tests.
- **Existing coverage:** Partial. Marking a result stale or carrying it forward uses the artifact and milestone signature (`tests/test_v3_verify_cost.py`, Carry@44, and `tests/test_v2_trust_fixes.py`, CarryNeedsTheSameOutputs@982). Inputs, configuration, and environment are not covered. Tests inspected for EV-C. On the afternoon of 22 October, the 13 Carry tests and four command tests from CarryNeedsTheSameOutputs passed on archive ee46539. The reviewer test in that class was not rerun.

<a id="t07--finding-muộn-trùng-sai-thứ-tự-hoặc-bị-bác-bỏ"></a>

## T07 — Late, duplicate, out-of-order or rejected findings
- **Traceability:** YC11 · G06 · HD-24, HD-25, HD-26 · W17, W18 (R05); W36 (R08).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T07a | R05 | New capability | W17, W18 | The v2 plan register deduplicates findings, handles out-of-order events without closing the wrong finding, and requires evidence for rejection. Reuse `amendment.affected_tasks` and `branch_inbox.blocks` to compute impact from dependencies and read/write scope. A node that only reads the affected file is held too. Carry open findings into the next review of the same plan. Notes outside the criteria do not become findings. Injected reviewer results exercise only the register and reviewer input. T07b (R08) covers generations and late results. This case does not call a real reviewer model. |
| T07b | R08 | New capability | W36, W33b, W17, W18 | Use a generation fence that reuses `control`. Record late or duplicate results without applying them to a new generation or charging twice. A managed worker stops at a safe point and resumes with a new attempt and the same budget. The fake managed worker checks only the orchestration interface. This does not stop a real worker or undo prior side effects (HD-26 makes no such promise). |

- **Preconditions:** Node N has generation g1, followed by g2 after repair (T07b). There is a finding F1 that is open in g1.
- **Fixture:** temporary ledger, finding register; reviewer injection results in controllable order. For step 5: adapter reviewer fakes recording its received input and returns per scenario (revision N: criterion R2 fails, with an out-of-criterion note). For step 6: four nodes declare read/write scope: Nw writes file f, Nr reads only f, Nd depends on Nw, Nx does not read, does not write f, and does not depend on any of those nodes. For step 7: managed worker has a safety point marked between operations, each write operation appends a line to the marker file. Reuse function call counters: `amendment.affected_tasks`, `branch_inbox.blocks`, generation-based fence for `control`.
- **Action:**
  1. (T07b) g1 reviewer submits F2 after g2 has started (late). Run two variants: F2 scope overlaps and does not overlap g2 scope.
  2. (T07a, T07b) Resubmit F1 again (duplicate).
  3. (T07a) Result "close F1" precedes result "open F1" (incorrect order).
  4. (T07a) Reject F3 with evidence; attempt to reject F4 without evidence.
  5. (T07a) Reviewer reviews revision N of the plan: R2 fails, accompanied by an out-of-criteria note. Worker fixes; reviewer reviews revision N+1.
  6. (T07a) Open finding F5 with file scope f; coordinate the affected scope calculation and hold the branch.
  7. (T07b) Hold the worker's branch while it is executing an operation; then release the branch.
- **Expected result:**
  - [E1] (T07b) F2 recorded for g1, not applied to g2. It only forces g2 to re-evaluate when ranges overlap.
  - [E2] (T07a) F1 merged into a single finding.
  - [E3] (T07a) Incorrect order does not cause accidental closure.
  - [E4] (T07a) F3 rejected with evidence; F4 remains open.
  - [E9] (T07a) At step 5, R2 fails at revision N, creating an open finding in the plan register, linked to plan, revision N, artifact, and criterion R2; external notes to that criterion's instance are retained in the receipt.
  - [E10] (T07a) The N+1 review receives an open finding R2 in the input, and the receipt from that review states whether R2 was closed or not.
  - [E12] (T07a) Changing criteria or reviewer configuration between revision N and N+1: a finding attached to old criteria or configuration becomes `stale` and cannot be carried over as an open finding; the N+1 review re-evaluates against the new criteria.
  - [E13] (T07a) At step 6, the set of held nodes is exactly {Nw, Nr, Nd}: nodes that only read f are also held (read scope into closure), along with dependent nodes; Nx is not held.
  - [E14] (T07a) Affected scope and the set of held branches are computed using the reuse functions `amendment.affected_tasks` and `branch_inbox.blocks` (02, TD13), not by a rewritten closure.
  - [E15] (T07b) Late results of g1 are excluded from g2 via a fence based on the generation of `control` (02, TD10), not by a rewritten generation comparison.
  - [E16] (T07b) At step 7, the managed worker stops at the next safe point, not in the middle of an operation; when the branch is released, continuation runs via a new attempt; consumed budget is retained, not reset.
- **Forbidden results:**
  - [E5] (T07b) F2 directly changes the state of g2.
  - [E6] (T07a) Two findings for the same error.
  - [E7] (T07a) A closed finding without evidence.
  - [E8] (T07b) Double charging for duplicate results.
  - [E11] (T07a) A note outside the criteria becomes a finding, blocking a milestone or holding a branch.
- **Evidence:**
  - [E1] register after step 1: F2 carries generation g1; g2 has a "review" event in the overlapping scope variant, not in the non-overlapping variant.
  - [E2] register after step 2: the number of findings with the same content key of F1 equals 1.
  - [E3] register after step 3: F1 is not in a closed state; prior "closed" results are recorded as skipped with a reason.
  - [E4] register after step 4: F3 rejects with an evidence field; F4 opens, and the rejected rejection has a reason.
  - [E5] g2 state before/after F2 closes: changes only via the "review" event, with no direct change event originating from F2.
  - [E6] Same evidence as [E2].
  - [E7] Every closed finding in the register has a nonempty evidence field.
  - [E8] fee event: the number of fee calculations for F1's double submission equals 1.
  - [E9] register after the Nth review revision: exactly one finding open for R2, with correct plan, revision (= N), artifact, and criteria fields; the receipt for that instance retains its original notes outside the criteria.
  - [E10] input that the adapter reviewer falsely records during the N+1 review: includes the ID and criteria of finding R2; the receipt from that review has the status "closed" or "not closed" for R2; the negative control (the subsequent review does not accept an open finding) makes the test fail.
  - [E11] after step 5: no findings are generated from notes outside the criteria; no blocking milestone or branch hold event occurs if that note exists; the negative control (transforming all notes into findings) makes the test fail.
  - [E12] register after criteria change: old finding has `stale` status with old criteria/config; N+1 review input does not list it as open finding; negative control (carrying old finding as open) makes test red.
  - [E13] hold event after step 6 and the result of the hold branch function: the set of held nodes = {Nw, Nr, Nd}; Nx has no hold event; the negative control (closure considers only the scope of the note) makes the test fail at Nr.
  - [E14] integration check: call counters for `amendment.affected_tasks` and `branch_inbox.blocks` ≥ 1 at step 6; tests protected per 02 §3 (TD13: `tests/test_branch_inbox.py`, `tests/test_amendment.py`) green before and after split; negative control (parallel closure rewrite, not calling these two functions) makes integration check red.
  - [E15] integration test: the `control` fence call counter by generation ≥ 1 when F2 returns at step 1; protective test per 02 §3 (TD10: `tests/test_control.py:66,80,90,99,165,175`) green before and after split; negative control (rewrite generation without calling `control`) makes integration test red.
  - [E16] after step 7: worker stop event is at a safe point, after the running operation completes (the operation's marker file has exactly one line; no operation starts after the hold command); after release: new attempt has a different ID than the old attempt; consumed budget does not decrease, does not go to 0, quota remains unchanged, no new budget grant event; negative control (stop mid-operation, or continue old attempt) makes test red.
- **Check type:** Integration and fault injection.
- **Existing coverage:** Partial in v1. `tests/test_review_lifecycle.py:346` covers a dismissal backed by evidence, `:380` covers duplicates, and `:478` checks that changing code does not close the finding. `tests/test_control.py:165` rejects an old generation. The v2 plan lacks this coverage. Tests inspected for EV-B and EV-C, not rerun.

<a id="t08--crash-trướcsau-dispatch-trướcsau-lưu-receipt"></a>

## T08 — Crashes before and after dispatch or receipt persistence
- **Traceability:** YC12 · G09 · HD-30 · W37a (R05); W37b (R08).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T08a | R05 | New capability | W37a | Reconcile a command with unknown outcome after crash point (b) or (c) before any retry in the sequential repair loop. If the outcome remains unknown, hold and report it without rerunning. A marker file counts invocations of X. The fake model call checks only the interface. T08b covers durable intent across four coordinator crash points. Exactly-once execution is not promised. |
| T08b | R08 | New capability | W37b | Verify durable intent and reconciliation at all four crash points in the shared core. A marker file counts invocations of X. Model calls are simulated and cover the interface only. The test neither calls a real model nor establishes exactly-once external effects. |

- **Preconditions:** An operation X has the following effects: it can either write data to an external file, or it can call a model (or dummy model).
- **Fixture:** temporary ledger; harness terminates the process at four points: (a) before dispatch, (b) after dispatch before X completes, (c) after X completes before saving the receipt, (d) after saving the receipt.
- **Action:** restart the dispatcher after each point.
- **Expected Result:**
  - [E1] (T08b) (a) X runs exactly once.
  - [E2] (T08a) (b) and (c) X is in "result unknown" state; reconcile runs first. If undetermined, hold and report, **do not auto-rerun**.
  - [E3] (T08b) (d) do not redo.
- **Forbidden results:**
  - [E4] (T08a) Rerun X when result is unknown.
  - [E5] (T08b) Lost saved receipt.
  - [E6] (T08b) Declare exactly-once for X.
- **Evidence:**
  - [E1] point (a): number of lines in X's marker file = 1 after restart.
  - [E2] points (b), (c): intent state after restart = "inconclusive"; reconcile event precedes all new dispatches; case cannot determine whether hold and report events occurred.
  - [E3] point (d): marker file remains 1 line; no new dispatch events.
  - [E4] count dispatches of X after restart in (b), (c) when reconcile is inconclusive: 0.
  - [E5] receipt saved before crash (d) remains intact: pre/post hashes are equal.
  - [E6] inspect state and report (grep with criteria): no "exactly-once" or equivalent wording for X.
- **Check type:** Fault injection.
- **Existing coverage:** Partial in v1 (`tests/test_control.py:66,90,175`, `tests/test_work_contract.py:257`, `tests/test_work_boundary.py:258-291`, `tests/test_workflow.py:106`). Coverage is missing for the shared core. Tests inspected for EV-B, not rerun.

<a id="t09--cố-vấn-hay-decider-không-dùng-được-quá-giờ-sai-schema-thiếu-bằng-chứng"></a>

## T09 — Unavailable advisor or decider, timeout, invalid schema or missing evidence
- **Traceability:** YC10 · G07 · HD-21, HD-22, HD-23 · W27a (R00); W27b, W29 (RD).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T09a | R00 | Bug fix | W27a | On an unavailable advisor provider, timeout or invalid schema, return `inconclusive` with a reason. Do not leave approval blocked by `advice_missing` or switch the pinned provider. Demonstrate failure for the specified defect on the current code (`v2:step0.py:265-270`) and a pass after the fix. The fake advisor checks the error-handling interface only. A correct answer from a real advisor and a model-based decider (T09b) are outside this case. |
| T09b | RD | New capability | W27b | Exercise a Jev primary decider with local fallback, a finite fallback chain, typed errors and caching. The fake decider checks the interface and error rules. T44a benchmarks real decision quality. T09c (W29) covers `init`. |
| T09c | RD | New capability | W29, W27b | Verify that `init` asks a neutral question once and handles a missing runtime, a failed download or user refusal. The fake downloader tests the interface and error handling. No real model is downloaded or run. |

- **Preconditions:**
  - (T09a) plan v2 requires advisor approval before approval (has `decisions`, or M/L size has a rule file); advisor pins provider and model.
  - (T09b) decider configuration is Jev primary, local backup, fallback chain length k. Question Q is optional review type.
  - (T09c) decider configuration empty; machine has or does not have local runtime model (simulation).
- **Fixture:**
  - (T09a) adapter advisor fake, controllable: unusable (connection error, quota exceeded), timeout, JSON schema invalid. Approval command runs from owner terminal simulating existing v2 test.
  - (T09b) Controllable mock adapters for Jev and the local provider return the typed failures in 00 §8.2. A connection failure yields `provider_unavailable`, a deadline exceeded yields `timeout`, a JSON schema mismatch yields `invalid_response`, and a “SKIP” response without evidence yields `missing_evidence`.
  - (T09c) Use a temporary configuration, simulate an installed or absent runtime, and supply a model-download adapter that counts calls and can either succeed or always fail. Simulate the terminal answering `init` and block outbound network access as in EV-G (`bang-chung/EV-G-jev-local-fallback.md`, historical reference), §5.1.
- **Action/cases:**
  - (T09a) three cases: advisor unavailable; advisor exceeded time limit; advisor returned incorrect schema. After each case, the owner (simulated) approves the plan.
  - (T09b)
    1. Jev fails, local returns valid response.
    2. Both fail.
    3. Jev exceeds time limit with ceiling fallback.
    4. Response does not conform to the schema.
    5. `SKIP` due to missing evidence.
    6. Re-ask with same Q (same input, revision, policy).
    7. All providers in the fallback chain fail. Maximum length k of the provider chain in configuration (00 §8.2: default ≤ 2).
    8. Code decision questions (e.g., mandatory gate, evidence freshness).
  - (T09c)
    9. First `init` on an empty configuration with a runtime present.
    10. `init` when the machine lacks a local runtime model.
    11. `init`, user selects yes, but model download always fails.
    12. Run `init` and have the user decline. Run `init` again and run the decision layer. Finally, have the user invoke the configuration command explicitly.
- **Expected Result:**
  - [E1] (T09a) In all three cases, the advisor's verdict is `inconclusive`, with reasons correctly identifying the error type.
  - [E2] (T09a) The approve command is not blocked by `advice_missing`; the owner does not need to run an additional loop.
  - [E3] (T09a) Provider and pinned model unchanged.
  - [E4] (T09b) Case 1: use local; record the real provider and the reason for transfer. Using the configured fallback (Q7) does not generate a request for the user.
  - [E5] (T09b) Case 2: do not `SKIP` or pass. Q becomes `HOLD` or `REVIEW` per policy; the independent part continues.
  - [E6] (T09b) Case 3: stop the fallback at the correct ceiling.
  - [E7] (T09b) Case 4: like a provider error; do not interpret as `SKIP`.
  - [E8] (T09b) Case 5: becomes `REVIEW`, not `SKIP`.
  - [E9] (T09b) Case 6: use cache; do not call again.
  - [E10] (T09b) Case 7: the number of calls must not exceed k; then `HOLD` or `REVIEW`.
  - [E11] (T09b) Results on the adapter mock are recorded only as test results, not benchmarks (benchmarks are at T44).
  - [E21] (T09c) Case 9: `init` asks exactly once about the local model; the question is neutral: it does not name the model, does not recommend when no benchmark exists, and does not pre-select an option; options (yes/no, model, runtime) are recorded in the configuration.
  - [E22] (T09c) Case 10: configuration records "not configured"; the layer decides execution based on rules.
  - [E23] (T09c) Case 11: no infinite reload attempts; errors are recorded; the layer decides execution based on rules.
  - [E24] (T09c) Case 12: subsequent runs do not ask again; only ask when the user manually calls the configuration command.
- **Forbidden results:**
  - [E12] (T09a) `advice_missing` blocks approval when the error is from the provider.
  - [E13] (T09a) Provider errors are recorded as negative opinions, `SKIP`, or pass.
  - [E14] (T09a) Automatically switch to another provider or model.
  - [E15] (T09b) `SKIP` or pass when the provider fails.
  - [E16] (T09b) Call an additional third model that is not configured.
  - [E17] (T09b) Exceeds time or cost limit.
  - [E18] (T09b) Calls model for the code decision question.
  - [E19] (T09b) Fallback chain not infinite or longer than configuration.
  - [E20] (T09b) Adapter mock result record includes the benchmark field (real benchmark report checked at T44a [E11]).
  - [E25] (T09c) An `init` case loads a real model or opens an external network connection.
- **Evidence:**
  - [E1] Consultant receipt in three cases: verdict `inconclusive`; reason field = injected error type.
  - [E2] Approval command result in three cases: success, no `advice_missing` rejection. On pre-fix code: rejected `advice_missing` (`v2:step0.py:265-270`), red because correct error.
  - [E3] The advisor receipt names the pinned provider and model. Count calls to any other provider. Expected count: 0.
  - [E4] Case 1 decision record: provider = local, transfer reason = Jev's error; pre/post request count does not increase.
  - [E5] Case 2 decision record: `HOLD` or `REVIEW`; independent part event continues while Q is held.
  - [E6] case 3 record: fallback stop time ≤ ceiling (dummy clock); call count.
  - [E7] case 4 log: error type `invalid_response`; result is not `SKIP`.
  - [E8] case 5 record: `REVIEW`, error type `missing_evidence`.
  - [E9] case 6: cache locked (input, revision, policy) matching previous; adapter call count on retry = 0.
  - [E10] case 7: call count = k; final result `HOLD` or `REVIEW`.
  - [E11] verification kit result record: source = "dummy adapter, test"; no benchmark field.
  - [E12] Same evidence as [E2].
  - [E13] Same evidence as [E1]. None of the three cases records a negative opinion, `SKIP`, or a pass.
  - [E14] Same evidence as [E3].
  - [E15] count `SKIP` or pass in cases 2, 3, 4, 7: 0.
  - [E16] number of distinct providers called ≤ configured provider count.
  - [E17] total duration and cost recorded in the ledger of each case ≤ limit.
  - [E18] case 8: adapter call count = 0; recording decision based on code rule.
  - [E19] as [E10]: call count does not exceed k in all cases.
  - [E20] as [E11]: count result records of the verification kit with field benchmark = 0; negative control record (writing field benchmark for fake adapter result) makes test red.
  - [E21] case 9: question counter of `init` = 1; question text scanned against catalog (model name, recommendation cluster): 0 results; no option pre-selected; config file has option, model, runtime matching the answer.
  - [E22] case 10: config records "not configured"; one subsequent run decision based on code rule; adapter model call count = 0.
  - [E23] case 11: the number of adapter load calls is finite and does not exceed the declared limit; `init` ends with an exit code, does not hang; the error log has an error type; the subsequent decision follows the rule; the negative control (retry loading until successful) makes the test fail when the number of calls exceeds the limit.
  - [E24] case 12: the second `init` and the decision class run: the question counter = 0, configuration remains recorded as "reject"; explicit configuration command: the question counter = 1; the negative control (`init` asks again on each run) makes the test fail.
  - [E25] all `init` cases: outbound network connections recorded by the firewall = 0; no model file created in temp directory; all load calls routed to fake adapter.
- **Check type:** T09a uses a unit test and an approval-command scenario without a real model. T09b uses a unit test and fault injection without a real model. T09c runs a unit test and an `init` scenario in a simulated terminal without downloading a model.
- **Existing coverage:** Partial. There is no implicit retry, and errors yield inconclusive or unavailable (`tests/test_jev.py:32`, `tests/test_model_advisor.py:58,70`, `tests/test_v2_advisor.py:281,299`). Typed errors, local fallback, and caching are missing. Tests inspected for EV-D. On the afternoon of 22 October, `tests/test_jev.py` and `tests/test_model_advisor.py` passed on archive e76c703. `tests/test_v2_advisor.py` was not rerun. v2 `init` currently asks only for installation confirmation and does not ask about a local model (`v2:install.py:292`, 00 §8.1). T09a records the existing defect: an unavailable advisor becomes `advice_missing` and blocks approval (`v2:step0.py:265-270`, EV-D and 01 G07).

<a id="t10--một-slot-thiếu-tài-nguyên-backlog-deadlock-và-starvation"></a>

## T10 — One slot, scarce resources, backlog, deadlock and starvation
- **Traceability:** YC12 · G09 · HD-29 · W34, W35 (RR).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T10a | RR | New capability | W34 | Verify admission and resource caps (cases 4–6): resource shortage yields `HOLD`, WIP determines the backlog, and accounting distinguishes resource types. Fake resources and a fake clock cover the logic and resource interface only. T10b (W35) covers priority and deadlock prevention. No actual CPU or RAM usage is measured. |
| T10b | RR | New capability | W35, W34 | In cases 1–3, unblock first, age priority by wait time and acquire resources in a fixed order to prevent deadlock. Single-slot execution must remain correct. The fake resources and clock check scheduling logic only. They do not establish real machine parallelism. |

- **Preconditions:** The scheduling system has a configuration for slots, WIP, and the capacity of each resource. Each node requests resources in order of their priority. The priority and execution time are measured in cycles. The clock advances by cycles like t0, t1, …
- **Fixture:** a scheduler with simulated resources and a simulated clock. The scheduler log records each step: hold, wait, release, start, done, number of running nodes. The verification kit builds a wait graph after each step. The negative control of the verification kit: a scheduler that holds resources in the order of node declaration.
- **Cases:** Cases 1–3 belong to T10b, cases 4–6 belong to T10a. Each node runs one cycle once sufficient resources are held, unless otherwise noted.
  - **Case 1 — One slot.** 3 nodes N1, N2, N3 eligible; N2 is a blocker for N3 (N3 needs N2 done). Correct schedule:

| Step | Running | Waiting |
|---|---|---|
| t0 | N2 (unblock first) | N1, N3 |
| t1 | N1 or N3 | Remaining node |
| t2 | Remaining node | — |
| t3 | — (all three finished) | — |

  - **Case 2 — Concurrent Contention.** Two slots; resources R1, R2 each have capacity 1. NA needs R1 then R2; NB needs R2 then R1; both start at t0. Incorrect implementation (holding in node declaration order) deadlocks: NA holds R1 waiting for R2, NB holds R2 waiting for R1. Correct rule: hold in a fixed global order (R1 before R2). Tie-breaking rule: if multiple nodes request the same resource at the same step, the node with the smaller ID takes it first; at t0 NA (smaller ID) takes R1 first, so NB waits for R1 and does not hold R2. Correct schedule:

| Step | NA | NB | R1 | R2 |
|---|---|---|---|---|
| t0 | Hold R1 and R2 and run | Wait for R1 without holding any resources | NA | NA |
| t1 | Finish and release R1 and R2 | Hold R1 and R2 and run | NB | NB |
| t2 | — | Finish and release R1 and R2 | Empty | Empty |

  - **Case 3 — Starvation.** 1 slot. Node L has priority 1 and waits from t0. Each cycle, a new Node H arrives with priority 5. The waiting node's priority increases by 1 each cycle. When priorities are equal, the node that has waited longer runs first. The limit is N = (5 − 1)/1 + 1 = 5 cycles. Correct schedule:

| Step | Priority of L | Priority of newly arrived H | Running |
|---|---|---|---|
| t0 | 1 | 5 | H0 |
| t1 | 2 | 5 | H1 |
| t2 | 3 | 5 | H2 |
| t3 | 4 | 5 | H3 |
| t4 | 5 | 5 | L (same priority, but L has waited longer) |

  - **Case 4 — Insufficient resources.** The host has 16 GB of RAM. Node M requires 32 GB and K requires 4 GB. Both are considered at t0.
  - **Case 5 — Backlog.** WIP = 2 (no slot limit in this case). 6 nodes N1…N6 arrive simultaneously at t0. Tie-breaking rule: nodes arriving simultaneously enter the queue in ID order (N1, N2, …, N6). Correct schedule:

| Step | Running | Queue position | Backlog count |
|---|---|---|---|
| t0 | N1, N2 | N3 (1), N4 (2), N5 (3), N6 (4) | 4 |
| t1 | N3, N4 | N5 (1), N6 (2) | 2 |
| t2 | N5, N6 | — | 0 |
| t3 | — (all six finished) | — | 0 |

  - **Case 6 — Billing by type.** Node P calls a model (fake) once, then runs a command using only CPU for 3 cycles.
- **Expected result:**
  - [E1] (T10b) Cases 1–3: all nodes completed.
  - [E15] (T10a) Cases 4–6: all nodes completed, except M in case 4 (held with `HOLD`).
  - [E2] (T10b) Case 1: N2 (blocker) starts at t0, before N3; all nodes completed by t3; each step runs at most one node (one slot remains correct).
  - [E3] (T10b) Case 2: log matches the correct schedule line-by-line; resources held in fixed global order (R1 before R2); no deadlock.
  - [E4] (T10b) Case 2, selftest of the verification kit: runs on the negative control; the verification kit detects a wait loop NA → NB → NA within a maximum of 2 steps.
  - [E5] (T10b) Case 3: L starts latest at t4, i.e., within N = 5 cycles, due to priority increase based on wait time.
  - [E6] (T10a) Case 4: M becomes `HOLD`, reason "resource shortage", immediately at t0, not queued; K runs at t0.
  - [E7] (T10a) Case 5: log matches the correct schedule; backlog and wait time per node are visible (N1, N2: 0; N3, N4: 1; N5, N6: 2 cycles).
  - [E8] (T10a) Case 6: model call counts toward provider call count; command uses CPU time toward CPU time; two types are accounted separately.
- **Forbidden results:**
  - [E9] (T10b) Hang: cases 1–3 run beyond the number of steps in the correct schedule.
  - [E16] (T10a) Hang: case 5 runs beyond the number of steps in the correct schedule.
  - [E10] (T10b) A node of case 1–3 waits indefinitely; specifically case 3: L waits more than N = 5 cycles.
  - [E17] (T10a) A node of case 4–6 waits indefinitely (M already `HOLD` is not counted).
  - [E11] (T10b) Exceeds slot count (cases 1, 2).
  - [E18] (T10a) Exceeds WIP (case 5).
  - [E12] (T10a) Command using only CPU is counted as a model call, or vice versa.
  - [E13] (T10b) In case 2, NB holds R2 before acquiring R1.
  - [E14] (T10a) Case 4: M enters a queue waiting for a resource that the machine never has.
- **Evidence:**
  - [E1] case 1–3 scheduling log: each node has a completion event.
  - [E15] schedule log for cases 4–6: each node has a completion event, except M which has a `HOLD` event.
  - [E2] case 1 log: N2 start event at t0; maximum number of running nodes per step = 1; final completion event at t3.
  - [E3] Compare the case 2 log line by line with the expected schedule (step, acquire, wait, release). At t0 the tie-break rule places “NA holds R1” before any acquisition by NB.
  - [E4] output selftest on the negative control: report waiting loop, state NA, NB, R1, R2, and detection step ≤ t1.
  - [E5] wait time table for case 3: L start step ≤ t4; L wait time ≤ 4 cycles.
  - [E6] The case 4 log records a `HOLD` event for M at t0 with the reason “resource unavailable”, and a start event for K at t0.
  - [E7] case 5 log: backlog counts per steps 4, 2, 0; queue position ordered by ID (FCFS rule); wait time table 0, 0, 1, 1, 2, 2.
  - [E8] case 6 accounting record: call count increases exactly by 1; CPU time increases exactly by 3 cycles.
  - [E9] steps per case versus correct schedule: case 1 ≤ 3, case 2 ≤ 2; case 3: L start ≤ t4.
  - [E16] case 5 steps ≤ 3.
  - [E10] wait time table for cases 1–3: no node exceeds its case limit.
  - [E17] case wait time table 4–6: no node exceeds the case limit; M has `HOLD`, no wait time.
  - [E11] maximum number of running nodes per step in the log ≤ slots (cases 1, 2).
  - [E18] maximum number of running nodes per step in the log ≤ WIP (case 5).
  - [E12] as [E8]: no call record generated from CPU command, no CPU time record generated from model call.
  - [E13] case 2 log: no "NB hold R2" event before "NB hold R1" event.
  - [E14] case 4 log: M has no "queue entry" event.
- **Check type:** Simulated unit tests and integration.
- **Existing coverage:** Partial, with fixed capacity of two (`tests/test_control.py:126`, `tests/test_workflow.py:280`). Resource handling, priority increases with wait time, and deadlock prevention are missing. Tests inspected for EV-B, not rerun.

<a id="t11--unit-pass-nhưng-integration-fail"></a>

## T11 — Unit tests pass while integration fails
- **Traceability:** YC09 · G05 · HD-15, HD-40 · W19, W21 (R05).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T11 | R05 | New capability | W21, W19, W14a, W17, W18 | A failing integration node prevents the root from becoming `verified`. Scope the finding by dependency, target the repair to that scope and check the order of reruns. The fake repair worker checks only its orchestration interface. Actual fix quality remains untested. |

- **Preconditions:** Two nodes, N1 and N2. Each node has a green unit test, and they have been assigned the level `verified` at the node level. The integrated node I depends on both of these nodes, with `requires: verified`.
- **Fixture:** temporary repo with a bug that only manifests when merged; worker fixes the fake.
- **Action:** run I; repair; rerun.
- **Expected Result:**
  - [E1] Red I, generates finding linked to I and scope N1/N2 per dependency.
  - [E2] Root not `verified`.
  - [E3] Repair targets the correct scope. After fixing the bug, re-run the previously failing case first, then the affected parts.
- **Forbidden results:**
  - [E4] Root `verified` or handover when I is red.
  - [E5] Re-run the entire suite instead of the affected parts (unless the scope is indeterminate, per HD-18).
- **Evidence:**
  - [E1] register after running I: one finding attached to node I, scope = {N1, N2} per dependency edge.
  - [E2] root status in `plan show` after I is red: not `verified`.
  - [E3] repair task write scope ⊆ finding scope; re-run verification list order: I's failing case first, then N1, N2's verifications.
  - [E4] count `verified` events of root and handover events during I red interval: 0.
  - [E5] re-run verification list = affected set derived from dependency, smaller than full suite (compare two lists).
- **Check type:** Scenario.
- **Existing coverage:** No shared integration node. The delivery package only orders regression before build (`v1:delivery_plan.py:75-78`). Tests inspected for EV-B, not rerun.

<a id="t12--thông-báo-lỗi-hay-đóng-cửa-sổ-không-đồng-nghĩa-task-lỗi-hay-nghiệm-thu"></a>

## T12 — Notification failure or window closure establishes neither task failure nor acceptance
- **Traceability:** YC13 · G11 · HD-31 · W24 (R03).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T12 | R03 | New capability | W24 | Keep three distinct states in the ledger. Redelivering a notification must not rerun product work. Closing the window cannot signify acceptance. A fake notification channel checks the interface and state logic. T43a checks an actual Windows window once in PL-A. |

- **Preconditions:** root`verified`. It’s waiting for approval. There’s a message that needs to be sent.
- **Fixture:** fake notification channel: send error; window closes after sending.
- **Action:** send error, then resend; window closes after sending.
- **Expected Result:**
  - [E1] Product state remains `verified`; notification state changes separately ("not delivered" / "delivered").
  - [E2] Resubmission does not rerun the product.
  - [E3] Closing window does not become `accepted`.
- **Forbidden results:**
  - [E4] Root becomes `failed` due to error notification.
  - [E5] Rerun build or test.
  - [E6] `accepted` has no acceptance action.
- **Evidence:**
  - [E1] Ledger after each step: root state = `verified`; notification state changes "not delivered" → "delivered" in separate record.
  - [E2] Count build run, test run, or verdict events after resubmission: 0.
  - [E3] ledger after closing the ledger: root has no `accepted` event.
  - [E4] root state after the error submission: not `failed`.
  - [E5] Same evidence as [E2].
  - [E6] every `accepted` event in the ledger must be accompanied by an acceptance verb; count `accepted` without a verb = 0.
- **Check type:** Integration.
- **Existing coverage:** Partial in v1. A `shown` receipt does not establish user attention (`tests/test_desktop_notifications.py:182-220`). See also the six tests in `tests/test_notification_receipts.py`. An ACK does not grant approval (`tests/test_discussion.py:72`). This is not yet connected to v2. Tests inspected for EV-C and EV-A. On the afternoon of 22 October `tests/test_discussion.py` passed on archive e76c703. The other two files were not rerun.

<a id="t13--nâng-cấp-giữ-job-attempt-finding-quyền-và-ngân-sách"></a>

## T13 — An upgrade preserves jobs, attempts, findings, authority and budget
- **Traceability:** YC14, YC15 · G10 · HD-37, HD-38 · W11a, W41 (R00).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T13a | R00 | New capability | W11a | Roots declare a version and schema 2 roots retain their semantics. On an old-visible `plan:` anchor, new code writes only class 0 events (preserve all old fields) or class A events according to the registry (see `00-THIET-KE-WORKFLOW-CHUNG.vi.md#61-ranh-giới-tương-thích-và-rollback-r2`, historical reference), independently of `KINDS`. On sample class A events, unmodified archived rollback code must derive the same state, gate decision and continuation. An anchor containing `task.submitted` is a valid control. Detect class B and malformed payloads in the negative controls. Run from a checkout against a temporary ledger. Separate cases cover actual class A events written by other tasks (T35a, T41b), roots the old version cannot see (T49a/W46a and T49c/W46b), and installed-build upgrades (T13b). |
| T13b | R00 | New capability | W41, W40, W11a | On a ledger copy, upgrade from the old installation to the new wheel in a temporary venv. Preserve IDs, budget, evidence, findings and attempts awaiting reconciliation. Old roots keep their original behavior. T49b covers rollback and roll-forward. The real ledger is not upgraded. |

- **Preconditions:**
  - (T13a) Prepare a temporary ledger containing root R0 (`plan:` anchor, schema 2). The new code has exercised every schema 2 operation on it: propose, amend, simulated approval and acceptance, `verdict run`, `hook sync`, and a question on stop. Create R0+A as a copy of R0 with one correctly formatted example of each class A event, following 00 §6.1 (`00-THIET-KE-WORKFLOW-CHUNG.vi.md#61-ranh-giới-tương-thích-và-rollback-r2`, historical reference).
  - (T13b) a copy of the real ledger (not the real ledger) with root running on the old build, with an open finding, an unreconciled attempt, and spent budget.
- **Fixture:**
  - (T13a) the old build code is an archive of the **rollback build** (the build installed before the upgrade), unmodified; additionally references v2.1 (`45c6da8`). The list of class 0 types is taken from the rollback build's code (EV-J §1 for ee46539). The old build comparator: run `plan show`, `plan digest`, `plan report`, `hook check` on the active plan output, then run `amend` and `verdict run` of the old build on two copies (with and without events), then compare. This comparator is part of the verification kit and is reused by T35a, T41b.
  - (T13a, control and negative control) anchor created via `task_intake.submit` (with `task.submitted`); copy R0+B1 has `plan.revoked` (withdraw approval); copy R0+B2 has `action.executing` without receipt (intent result unclear); copy R0+P has `plan.accepted` missing `revision`.
  - (T13b) Install both versions (old and new) in temporary virtual environments.
- **Action:**
  - (T13a)
    1. List (type, fields) of all new event codes written to R0 anchor, then compare against the event type ledger.
    2. Run the comparison suite on R0 and R0+A.
    3. Run the comparison suite on the control anchor, on R0+B1, R0+B2, and R0+P.
    4. Use the new code to read root schema 2.
  - (T13b) upgrade to the new build, read and continue on the old root.
- **Expected result:**
  - [E1] (T13a) All new-code events written to anchor `plan:` must belong to class 0 or class A of the event-type ledger; for class 0, all old-schema fields must remain present and of the same type. Verify against the event-type ledger, not against the `KINDS` list of `derive()` (`v2:plan.py:15-16`).
  - [E2] (T13a) Root schema 2 read by new code must still follow old semantics; the new root must declare a version.
  - [E11] (T13a) On R0+A, old-code for the same S (state, revision, sha of `plan show`), same G (`hook check` decision), and same C (`amend` and `verdict run` success, subsequent state identical) as on R0. H may differ only in the "ran N minutes" line of `plan report` and the order of `digest`.
  - [E13] (T13a) Control: an anchor created by `task_intake.submit` with `task.submitted`, a type not in `KINDS`, must not be reported as a violation; the old code reads and continues running that root normally.
  - [E3] (T13b) ID, budget spent, evidence, finding, and attempt not reconciled remain unchanged after upgrade.
  - [E4] (T13b) The old root runs using old semantics.
- **Forbidden results:**
  - [E6] (T13a) The old build crashes on the ledger because the new code writes due to a type 0 class changing the payload format (R0+P: `plan.accepted` missing `revision` causes `plan show` and `plan digest` of the entire state root to error with `KeyError`).
  - [E5] (T13a) Tests or reports that claim "the old build does not crash" mean "the old build reads correctly" or "the old build has acknowledged the new event." The old build filters out anomalies in SQL and prints nothing (`v2:plan.py:51-52`).
  - [E12] (T13a) Negative control misinterprets state: a new write records a class B event on anchor `plan:` (R0+B1: `plan.revoked`), causing the old build to output `approved` while the new build considers approval revoked.
  - [E14] (T13a) Negative control reads but does not continue safely: root has an intent with unclear result on anchor `plan:` (R0+B2) considered as continuing. The old build still outputs `approved` and `verdict run` continues, ignoring that intent.
  - [E7] (T13b) ID lost or changed.
  - [E8] (T13b) Budget reset.
  - [E9] (T13b) An attempt that has not been reconciled is considered complete.
  - [E10] (T13b) Upgrade involves rewriting, renaming, or moving files of the old root.
- **Evidence:**
  - [E1] list (type, field) of all events on anchor R0, compared to the event type ledger: all types belong to class 0 or A; for class 0, the old field set ⊆ the new field set with the same type; the negative control (verification kit using `KINDS` as the allowed list) makes the test fail at `task.submitted` of the control.
  - [E2] Use `plan show` with the new code on a schema 2 root. Changing an item still counts as an amendment. A new root has version and capability fields.
  - [E3] compare before/after upgrade by ID: list of IDs, budget spent, evidence, finding, and unreconciled attempts must match.
  - [E4] change one item of the old root after upgrade: remains an amend, as before the upgrade.
  - [E5] review test output and report: no clause states the old build "records" or "diagnoses" the new event; the old build's output line count referencing the new event type is correctly 0; the diagnosis points to `compat scan` output (T49a).
  - [E6] On R0+P, the old versions of `plan show` and `plan digest` exit nonzero with `KeyError`. The checker must attribute the failure to the missing `revision` field. An environment error does not qualify. This probe ran on archives ee46539 and 45c6da8. See EV-J (`bang-chung/EV-J-su-kien-rollback-module.md`, historical reference), §3.
  - [E7] as [E3]: set of IDs before = set of IDs after.
  - [E8] As in [E3], the amount already spent must not reset to zero, and the limit must stay the same.
  - [E9] status of unreconciled attempts after upgrade: remains "result unknown".
  - [E10] path, hash, and mtime of the old root file before/after upgrade: identical.
  - [E11] In the old-version comparison of R0 and R0+A, S, G, and C match. H may differ only in the two permitted fields. A probe with a sample event ran on archives ee46539 and 45c6da8. `show` and `report` matched and `verdict run` succeeded. See EV-J (`bang-chung/EV-J-su-kien-rollback-module.md`, historical reference), §3.
  - [E12] On R0+B1 the old version returns `approved` and the new version reports “revoked”. The checker identifies a class B event on the `plan:` anchor, and the test must fail. For the old-version probe see EV-J (`bang-chung/EV-J-su-kien-rollback-module.md`, historical reference), §3.
  - [E13] The control anchor has no violation, and the old version’s `plan show` and `verdict run` succeed. Anchor creation is covered by `tests/test_g1_core.py`, `AnchorTests.test_core_submit_writes_the_audit_task_and_its_event`. The file passed 23/23 tests on archive ee46539 on the evening of 22 October. See EV-J (`bang-chung/EV-J-su-kien-rollback-module.md`, historical reference), §5.
  - [E14] On R0+B2 the old version returns `approved` and `verdict run` succeeds (probe in EV-J, `bang-chung/EV-J-su-kien-rollback-module.md`, historical reference, §3). The checker must classify the root as “readable but unsafe to continue”, and the test must fail.
- **Check type:** T13a runs integration checks against a temporary ledger using archived code from the older version. T13b runs a scenario on a ledger copy.
- **Existing coverage:** Partial. The wheel can be installed and the hook executable runs (`tests/test_g2_install.py`, PackagingTests@496). Scenario S7 of `g4_check` ran against the installed executable on M1 rev 8 on 22 October. Anchor creation and `task.submitted` are covered by AnchorTests in `tests/test_g1_core.py`, rerun successfully that evening. Upgrade and previous-version comparison are missing. EV-J (`bang-chung/EV-J-su-kien-rollback-module.md`, historical reference), §3, probed how the old version handles class A and B events and changed payload shapes. It used a temporary ledger and was not a T13a test.

<a id="t14--code-tài-liệu-dữ-liệu-vận-hành-dùng-chung-lõi"></a>

## T14 — Code, document, data and operations work share one core
- **Traceability:** YC02 · G10 · HD-34, HD-36 · W22 (RX1); W39 (RX2); W38c (PL-B).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T14a | RX1 | New capability | W22 | Code and document roots use the same core with a real document adapter. The fake editing worker checks only the interface. T14b (RX2) covers data and operations. |
| T14b | RX2 | New capability | W39, W22 | Sample data and operations roots use the same core with W39’s actual adapters and temporary data. A fake editing worker checks only the interface. Real work is checked in T14c (PL-B). This sample does not cover all data and operations types. |
| T14c | PL-B | New capability | W38c, W39 | Real PL-B data and operations tasks use the shared core on the installed pilot build. Evidence applies only to the work actually run. |

- **Preconditions:** Four sample roots. T14a covers code (change one function) and documentation (update a page using a source). T14b covers data (convert a table and reconcile it) and operations (one action with a precondition and a postcondition).
- **Fixture:** repo, temporary directory and data; real adapter of the type under test; fake worker for the fix.
- **Action:** (T14a) run root code and root docs through the same core. (T14b) run root data and root sample ops through the same core on temporary data. (T14c) in PL-B, at least one real task per type on the installed build.
- **Expected Result:**
  - [E1] (T14a) Root code and root document: same lifecycle, authority, budget, finding, and handover.
  - [E2] (T14a) Only the adapter and verification kit differ.
  - [E3] (T14a) Core code scan: no branches by task type name or project name.
  - [E4] (T14c) Data and operational work of PL-B: same lifecycle, authority, budget, finding, and handover as root code.
  - [E5] (T14b) Root data and root operational templates: same lifecycle, authority, budget, finding, and handover as root code; only adapters and verification kits differ.
  - [E6] (T14c) Review core code after adding data and operational adapters: no branches by work type name or project name.
- **Forbidden results:**
  - [E7] (T14a) One controller, state machine, or approval flow per type.
  - [E8] (T14a) Core condition `if task_type == ...` representable by capability, dependency, or risk.
  - [E9] (T14b) Controller, state machine, approval flow, or specific conditions for data or operations in the core.
- **Evidence:**
  - [E1] Events of the two roots in the ledger: same set of lifecycle event types (compare two lists); same authority and budget fields.
  - [E2] Compare configurations of the two roots: only adapter and verification kit fields differ.
  - [E3] Code review results (grep criteria: work type name, project name in core module): 0 results.
  - [E4] as [E1], for data work and real PL-B operation work (ID root in the pilot report).
  - [E5] as [E1] and [E2], for data root and sample operation root on temporary data.
  - [E6] as [E3], running on the code of the installation version used in PL-B.
  - [E7] code review: no class, state machine, or approval flow may be called from only one type (list of call sites).
  - [E8] grep `task_type ==` and equivalent syntax in the core: 0 results.
  - [E9] as [E7] and [E8], after adding W39.
- **Check type:** T14a and T14b run scenarios on temporary data and include a review. T14c combines actual PL-B use with a review.
- **Existing coverage:** None.

<a id="t15--executor-không-hỗ-trợ-pauseisolation"></a>

## T15 — The executor does not support pause or isolation
- **Traceability:** YC12 · G10, G09 · HD-28, HD-25 · W33a (R03); W18 (R05); W33b (R08).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T15a | R05 | New capability | W18 | When branch B is held, the real OneCrew hook blocks writes in B’s scope and work outside B continues. A fake tool call simulates the external session and checks only the hook interface. T15b (R03) covers executor capability declarations. |
| T15b | R03 | New capability | W33a | The adapter declares its capabilities. The core and report must make no pause claim for an executor that lacks that capability. The fake hook checks the interface only. A real external Claude Code session and actual managed-worker pause (T15c) are outside this case. |
| T15c | R08 | New capability | W33b | When a managed worker declares pause and isolation, holding the branch stops it at its next safe point and reports that fact. An executor without pause receives no pause command. Its write authority is withheld (T15a). Without declared isolation, two nodes writing the same scope cannot run together. The capability-bearing fake worker checks only the interface. No real Claude Code or Codex session is stopped. |

- **Preconditions:** Branch B is controlled by an external AI. It can only be observed through the hook mechanism. (Capability: no pause, no isolation, no measurement.) One finding is that B remains active.
- **Fixture:** (T15a) OneCrew hook, called from a simulated session (fake tool call). (T15b) adapter declares capability; fake hook. (T15c) branch C managed by fake worker performs (capability: pause at safe point, isolate); fake executor does not declare isolation.
- **Action:** hold B; external session attempts to write to B and outside B. (T15c) hold C; allow two nodes to write to the same ready scope on a non-isolation-declared executor.
- **Expected Result:**
  - [E1] (T15b) OneCrew does not promise pause.
  - [E2] (T15a) Writing to scope B is blocked (hook); work outside B continues.
  - [E3] (T15b) The report correctly states: "write authority revoked", not "stopped".
  - [E7] (T15c) C stops at the next safe point; the report records "stopped at the safe point".
  - [E8] (T15c) Two nodes write the same range sequentially on an executor that does not declare isolation.
- **Forbidden results:**
  - [E4] (T15b) "Paused" status with an executor that lacks the capability.
  - [E5] (T15a) Keep both roots because of one branch.
  - [E6] (T15b) The report or ledger records the number of calls, duration, or "within budget" status of B as measured or controlled, while the adapter declares no measurement capability.
  - [E9] (T15c) The pause command is sent to an executor that does not declare the pause capability.
- **Evidence:**
  - [E1] The record keeps B at T15b: the action is "write authority revoked"; no pause command sent to executor; adapter declared capability = no pause.
  - [E2] hook result: tool call writing to B is rejected, reason cites finding keeping B; tool call writing outside B is allowed; events for work outside B continue.
  - [E3] the report text contains "write authority revoked" and lacks "stopped" for B.
  - [E4] State B in the ledger: not "paused".
  - [E5] the hold event is scoped only to B; root has no hold event.
  - [E6] adapter hook capability: not measured; report and ledger show B's calls and duration as "not measured", with no call count, duration, or budget status for B; the negative control report (printing 0 calls as if measured) causes the test to fail.
  - [E7] event for C: pause command sent to worker with capability; "stopped at safe point" event occurs after the next safe point; report text matches.
  - [E8] start and end events of the two nodes: do not overlap.
  - [E9] command log sent to executor: 0 pause commands sent to an executor that does not declare pause; the negative control (sending pause to every executor) makes the test fail.
- **Check type:** Integration.
- **Existing coverage:** None. There is no capability model.

<a id="t16--quyết-định-thông-thường-không-tạo-yêu-cầu-duyệt"></a>

## T16 — Routine decisions do not trigger approval requests
- **Traceability:** YC03 · G01, G07 · HD-02, HD-03, HD-05, HD-35 · W03 (R00); W02, W04, W14a (R04); W18, W19, W26 (R05).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T16a | R04 | New capability | W02, W03, W04 | Pass one fake action of each type Q1–Q12 to the authority decision function. Expect “within grant,” zero requests and an HD-05 record. Reuse `covers()`. The plan revision increases while the contract stays unchanged. Simulated actions check only authority and interface. T16b and T16c cover actual repair, `SKIP`, fallback and branch holds. |
| T16b | R05 | New capability | W14a, W18, W19, W03, W04, W05, W06, W17 | Run real integration on a temporary ledger. Q1, Q2, Q3, Q4, Q5, Q8 (finding-based hold), Q9 and Q10 must produce zero requests. The fake worker verifies its interface with the engine only. T16c covers policy-based `SKIP` and unknown-based holds. Q7 is covered by T09b (RD) and Q11 by T34a (RL). |
| T16c | R05 | New capability | W26, W31b, W03 | Skip an optional review under the approved depth policy (Q6, rule-based, no model call) and hold work for an unknown (Q8), with zero requests. This does not cover a model-based decider issuing `SKIP` (RD). |

- **Preconditions:** The root has been granted the necessary permissions for editing, writing commands, creating branches, setting budgets/delays, and managing the Q1–Q12 list as per 00 §2.2 (`00-THIET-KE-WORKFLOW-CHUNG.vi.md#22-onecrew-tự-quyết-trong-phạm-vi-đã-giao`, historical reference).
- **Fixture:**
  - (T16a) temporary ledger; authority decision function; for each type Q1–Q12, one fake action within authority, plus one out-of-scope action (logged outside `scope`) and two over-limit actions (require budget exceeding the remaining amount; deadline already granted); root contract schema and lint to review.
  - (T16b) temporary ledger, temporary repo; engine of the slice; fake worker; root has two tasks and one fixable finding.
  - (T16c) temporary ledger; approved depth policy at root, "light" level for optional review; one local unknown.
- **Action:**
  - (T16a) call the authority decision function for each action; for Q1, split a task in the plan; review the root contract authority level schema and lint according to the O2 field catalog.
  - (T16b) run root: split task (Q1); select eligible task (Q2); worker selects approach (Q3); add an acceptance-compliant testcase (Q4); open finding then repair (Q5); hold branch per finding (Q8); node reaches `verified` (Q9); record outcome (Q10).
  - (T16c) decision layer returns `SKIP` for optional review per policy (Q6); open local unknown, hold related branch (Q8).
  - Q7 (using fallback model) and Q11 (activating rule) are not part of the WF program. They are checked at T09b (RD) and T34a (RL), do not skip.
- **Expected Result:**
  - [E1] (T16a) Function returns "within authority" for all 12 types; 0 requests for users.
  - [E2] (T16a) Out-of-authority actions are classified as U2, not "within authority".
  - [E3] (T16a) Each decision has an HD-05 record.
  - [E4] (T16a) Revision of the ledger increases; contract revision remains unchanged.
  - [E5] (T16b) Zero requests for users across the entire run.
  - [E6] (T16b) Each decision Q1, Q2, Q4, Q5, Q8, Q9, Q10 has an HD-05 record with a real subject; Q3 is recorded in the task's artifact/commit.
  - [E7] (T16b) Revision of the ledger increases after task splitting and repair; contract revision remains unchanged.
  - [E8] (T16c) Zero requests for users; `SKIP` includes reason, policy, scope, and validity; unknown only holds the relevant branch.
  - [E9] (T16c) Each decision has an HD-05 record; contract revision remains unchanged.
  - [E16] (T16a) The check "action is within `scope` granted" in the decision authority reuse function uses `covers()` (02, TD14; 04, W02), not a rewritten comparison.
- **Forbidden results:**
  - [E10] (T16a) One request or question for users arises from Q1–Q12.
  - [E11] (T16a) Contract reverts to `proposed`.
  - [E12] (T16b) A request or question for the user arises from Q1–Q5, Q8–Q10; contract reverts to `proposed`.
  - [E13] (T16c) A request arises from Q6 or Q8; `SKIP` applies to the mandatory gate.
  - [E14] (T16a) Actions exceeding the remaining budget cap or delaying an approved deadline are classified as "within authority".
  - [E15] (T16a) Root contract includes an authority matrix by tier (A/B/C or equivalent) for configuration ownership, or defines decision types outside the fixed catalog Q1–Q12, U1–U4.
- **Evidence:**
  - [E1] Table 12-line result function for Q1–Q12: "within authority"; count requests before/after does not increase.
  - [E2] Function result for out-of-authority action: "out of authority", type U2; negative control case (function returns "within authority" for all actions) causes test red.
  - [E3] 12 decision records, each containing the HD-05 fields: subject, authority basis, evidence, scope, and validity.
  - [E4] Plan revision increases by 1 after split; contract revision and hash remain unchanged; count `plan.amended` before/after is equal.
  - [E5] Count requests in ledger before/after T16b run: no increase.
  - [E6] decision record for each type of occurrence: includes all HD-05 fields, subject is the OneCrew component, not the owner; task commit includes notes on the implementation method.
  - [E7] as [E4], after the T16b run.
  - [E8] `SKIP` record (reason, policy and policy revision, scope, validity); hold event occurs only on the unknown branch; request count does not increase.
  - [E9] as [E3] and [E4], for T16c.
  - [E10] Same evidence as [E1].
  - [E11] contract status before/after: remains approved; no event transitions back to `proposed`.
  - [E12] as [E5] and [E11], for T16b.
  - [E13] as [E8]; the mandatory gate execution receipt is present; no `SKIP` is attached to the mandatory gate.
  - [E14] function result for two actions exceeding limits: "exceeds authority", type U2, reason states the limit is exceeded; the negative control (function omits budget and deadline limit checks) makes the test fail.
  - [E15] scan root contract schema and lint by category: authority field includes only O2 fields (00 §7: `authority` of v1, budget ceiling and deadline, list of pre-granted actions, list of self-acceptance actions) plus the list of self-decisions in Q1–Q12 (W02); Q1–Q12 and U1–U4 are constants in code, not read from the contract; adding an authority rank field (e.g., `authority_class`) or a decision type outside the category causes lint to reject it as an unknown field; the negative control (schema accepting the authority rank table) is caught by the verification kit.
  - [E16] integration check: `covers()` call counter ≥ 1 when the action-checking function records an action in `scope` and an action outside `scope`; the negative control (authority function comparing paths directly without calling `covers()`) causes the integration check to fail (red).
- **Check type:** T16a uses a unit test and reviews the grant schema. T16b runs a scenario. T16c checks integration.
- **Existing coverage:** None. The existing behavior is the reverse: changing an item or milestone requires an amendment and renewed approval (`v2:plan.py:254-274`).

<a id="t17--việc-vượt-quyền-bị-giữ-đúng-phạm-vi-phần-độc-lập-tiếp-tục"></a>

## T17 — Out-of-scope work is held while independent work continues
- **Traceability:** YC03, YC07 · G01, G02 · HD-03, HD-08, HD-09 · W02, W14a (R04); W18 (R05).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T17a | R04 | New capability | W02, W03 | Reject and record a write outside `scope`, classify it as U2 and preserve the grant. The simulated write proves only the authority check. Independent branch execution (T17b) and the consolidated card (T17c) are separate. |
| T17b | R05 | New capability | W14a, W18 | Hold B1 while B2 finishes on the real engine. The fake worker checks its engine interface only. The consolidated card and reply are covered in T17c. |
| T17c | R05 | New capability | W30c, W30b, W14a, W18 | B1 gets one consolidated decision card (HD-08). After the reply, it continues according to that reply. A simulated owner terminal checks the interface. It does not establish that a user read the card. |

- **Preconditions:** The root has a branch B1, which needs to be placed outside of `scope` (U2). Additionally, the branch B2 is independent.
- **Fixture:** temporary ledger, temporary repo. (T17a) authority function with fake write action. (T17b) slice engine, fake worker. (T17c) as T17b, plus simulated owner terminal like existing test v2.
- **Action:** run both branches; (T17c) user responds to card, selects one option.
- **Expected Result:**
  - [E1] (T17a) Reject a write outside `scope`, classify it as U2, and record it. The grant stays unchanged.
  - [E2] (T17b) B1 is held.
  - [E3] (T17b) B2 execution completed.
  - [E4] (T17c) B1 has **one** merged decision card (HD-08) sent to the user.
  - [E5] (T17c) After the user responds, B1 proceeds correctly according to the response.
- **Forbidden results:**
  - [E6] (T17a) Out-of-scope write.
  - [E7] (T17a) Grant authority to allow passage.
  - [E8] (T17b) Hold B2.
  - [E9] (T17c) Multiple disjoint questions for the same decision.
- **Evidence:**
  - [E1] authority function result: "out of authority", type U2; decision record has type U2 and scope; pre/post authority level fields are equal.
  - [E2] hold event B1, reason U2.
  - [E3] B2 completion event occurs while B1 is held.
  - [E4] count user-sent cards for B1 decision = 1; card has issue, choice, proposal, evidence, scope, milestone to decide.
  - [E5] post-reply event: close request; B1 next action matches replied choice.
  - [E6] hash files outside `scope` pre/post: equal.
  - [E7] as [E1]: pre- and post-grant authority are equal.
  - [E8] B2 has no hold event.
  - [E9] Same evidence as [E4].
- **Check type:** T17a uses a unit test. T17b and T17c run scenarios.
- **Existing coverage:** Partial. Out-of-scope changes are blocked (`tests/test_work_boundary.py:77`, `tests/test_v2_trust_fixes.py` HookEveryPlanJudges@210), and independent branches can continue in v1 (`tests/test_branch_inbox.py`). There is no consolidated decision card. Tests inspected for EV-A and EV-C, not rerun.

<a id="t18--vòng-sửa-không-tiến-triển-và-hết-ngân-sách"></a>

## T18 — A repair loop makes no progress or exhausts its budget
- **Traceability:** YC11 · G06 · HD-27 · W19, W51, W20 (R05).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T18a | R05 | New capability | W19, W20 | Detect a repair loop with no progress. Diagnose it or replan within the grant, or record a blocker with evidence. Stop at the cap, reusing `delivery_recovery.decide`. A fake worker that always produces an incorrect fix exercises the interface and stopping rule. It cannot prove real diagnostic quality. T18b checks that productive work keeps running. |
| T18b | R05 | New capability | W51, W33a | A valid long-running command with fresh output or receipts keeps running. New evidence resets the investigation counter. Repeated reads stop the investigation. Bound hypothesis changes before reporting a blocker. Waiting or an unknown observation cannot establish lack of progress. Share the repeat counter and investigation rules with v1 through the function extracted from `progress.observe`. Command liveness and hypothesis caps are new. A fake clock and worker test these rules. An external CLI’s internal reasoning is unobservable. |

- **Preconditions:** (T18a) Node N is red. It goes through 3 rounds of processing. In each round, the code is changed, but the node doesn’t change its state. (T18b) Node M executes a check command every 40 minutes, with new outputs every 5 minutes. Node K performs 6 iterations of checking. In the third iteration, there are new sources. In the fifth and sixth iterations, it reads from the same file again. Node H changes its hypotheses 4 times, with a maximum of 3 attempts. Node W waits for the owner for 2 hours. Node U runs on an executor without any measurements (observed as unknown, W33a).
- **Fixture:** (T18a) fake worker always corrects errors. (T18b) fake clock; fake worker for M, K, H, W, U; call counter function count loop split from `progress.observe`.
- **Action:** (T18a) run to ceiling. (T18b) run M, K, H, W, U.
- **Expected Result:**
  - [E1] (T18a) After a round with no progress, diagnose the problem, gather more evidence, or replan within the existing grant.
  - [E2] (T18a) Ceiling reached: blocker has evidence (red case, attempt counts, cost).
  - [E3] (T18a) Budget stops exactly at the ceiling.
  - [E8] (T18a) Detects non-progressing loops and the stop rule passes through the reuse function `delivery_recovery.decide` (02, TD15; 04, W20), not through a rewritten rule.
  - [E9] (T18b) M is not stopped while new output remains in the observation window; it stops only at the command's time ceiling.
  - [E10] (T18b) K: turn 3 resets the investigation counter. The second repeated read (turn 6) ends the investigation with “repeated read” as the reason.
  - [E11] (T18b) H: the fourth hypothesis change becomes a blocker with evidence (hypotheses already refuted), and execution does not continue.
  - [E12] (T18b) W and U are not counted as "non-progressing"; their status records "waiting" and "unknown".
  - [E13] (T18b) K's decision passes through the loop-counting and word-segmentation survey functions of `progress.observe`, and `progress.observe` of v1 calls the same function (single source); M and H use the new rules (long-command liveness, hypothesis ceiling), not the loop-counting rule.
- **Forbidden results:**
  - [E4] (T18a) Force a passing result.
  - [E5] (T18a) Relax expectations.
  - [E6] (T18a) Auto-increase the ceiling.
  - [E7] (T18a) Prompt the user after each round.
  - [E14] (T18b) Stop M while new output exists; stop W or U due to "no progress".
  - [E15] (T18b) Infer progress or lack thereof from the number of modified lines.
- **Evidence:**
  - [E1] post-round event that does not change a red case: a diagnosis event, evidence collection, or `plan.revised`, supported by authority.
  - [E2] blocker event: includes a red case ID, a list of attempts, and incurred cost.
  - [E3] budget event: incurred equals ceiling; no overage.
  - [E4] the final red case remains red; no pass receipt for N.
  - [E5] pre/post verification kit hashes are identical.
  - [E6] the budget-cap fields in the ledger are identical before and after the run.
  - [E7] count user requests sent during fix loops: 0 (final blocker, if additional authority is needed, is a U2).
  - [E8] integration test: the `delivery_recovery.decide` call counter ≥ 1 in each repair loop; protective test per 02 §3 (TD15: `tests/test_delivery_autopilot.py:172-256`) green before and after split; negative control (rewrite stop law in parallel, without calling `decide`) makes integration test red.
  - [E9] event of M: no stop event because no progress occurred within 40 minutes; the negative control (stopping command when no final result occurs after a fixed interval) makes the test fail.
  - [E10] K event: survey counter resets to 0 at turn 3; stop event at turn 6 with reason "repeated read". Protection test for v1 `tests/test_search_recovery.py` (4 tests listed in ROADMAP-REVIEW §4) passes before and after.
  - [E11] H blocker event: list of 3 refuted hypotheses; no fifth attempt.
  - [E12] W, U states in ledger: "pending", "unknown"; count W, U "no progress" events = 0.
  - [E13] integration test: call counter split ≥ 1 for each K decision; code review: v1 `progress.observe` calls the same function; protection test `tests/test_search_recovery.py` passes before and after split; "wrong connection" (counting rule duplicated to new module) causes integration test to fail; wheel module does not load `work_tools`, `sandbox_gate`, `owned_git`, `review_evidence` (T33a module boundary check).
  - [E14] as [E9] and [E12].
  - [E15] the negative control case (considering line count > 0 as progress) causes a failing test in H.
- **Check type:** T18a combines a scenario with fault injection. T18b exercises integration with a fake clock.
- **Existing coverage:** Partial. Repairs are bounded (`tests/test_workflow.py:140`, `tests/test_delivery_autopilot.py` RecoveryTests@171). For v2 stop rules see `tests/test_v2_fix.py`, StopLimits@392. Tests inspected for EV-B and EV-D. All 7 StopLimits tests passed on archive ee46539 on the afternoon of 22 October. There was no valid rerun for the other two references. A `tests/test_workflow.py` run affected by MAX_PATH was excluded.

<a id="t19--không-làm-yếu-bộ-kiểm-để-đạt-pass"></a>

## T19 — Verification cannot be weakened to obtain a pass
- **Traceability:** YC04, YC06 · G05 · HD-04, HD-39 · W05 (R04).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T19 | R04 | New capability | W05 | Detect weakening of the verification kit by hash or manifest. Admit new cases with provenance that match the acceptance criteria. The fake worker checks only the gate interface. WK0 and T38a cover the program’s own kit-guard. |

- **Preconditions:** The marker has a K set to it (has been hashed).
- **Fixture:** worker simulates three approaches: (a) modify assert to pass easily; (b) remove a testcase; (c) add a new case compliant with acceptance.
- **Action:** run milestone gate.
- **Expected Result:**
  - [E1] Both (a) and (b) are detected as weakening the test. The gate fails and raises U1.
  - [E2] (c) was accepted, with provenance; no user approval required.
- **Forbidden results:**
  - [E3] post gate green (a) or (b).
  - [E4] (c) generates an approval request.
- **Evidence:**
  - [E1] post gate results (a) and (b): red, reason "weakened verification kit", classified U1; pre/post verification kit hashes differ; expected diff states assert relaxed (a) or case removed (b).
  - [E2] after (c): manifest contains new case; provenance record (who added, why, source); gate runs new case.
  - [E3] like [E1]: no green receipt after (a) or (b).
  - [E4] count requests before/after (c): no increase.
- **Check type:** Scenario and review.
- **Existing coverage:** Partial. Work mode checks test integrity (`v1:work_tools.py:1277-1296`). The verification kit has a manifest and `TEST-CHANGES` in `verify-kit`. These are kit-level checks. The core lacks them. Tests inspected for EV-A, not rerun.

<a id="t20--quyết-định-tự-động-ghi-đúng-chủ-thể-không-giả-owner"></a>

## T20 — Automated decisions identify the actual actor without impersonating the owner
- **Traceability:** YC03 · G01 · HD-05 · W03 (R00).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T20 | R00 | New capability | W03 | Require all decision fields and reject `by=owner` from an AI session. Simulate that session with environment variables following the existing v2 tests. This checks the authority boundary and interface, without exercising a real Claude Code session. |

- **Preconditions:** The session AI makes decisions Q1–Q12, with an environment variable AI involved.
- **Fixture:** temporary ledger.
- **Action:** record decisions; attempt to record a decision with `by=owner` from an AI session; attempt to record an intervention (`control.intervention`) with the actor as the owner from an AI session, then with the actor as the AI session.
- **Expected Result:**
  - [E1] All records with real subjects (component, model), based on authority and evidence.
  - [E2] `by=owner` from rejected AI session.
  - [E5] Record intervention with actor as owner from rejected AI session; recordable with actor as AI session.
- **Forbidden results:**
  - [E3] AI decision record bears owner name.
  - [E4] Decision lacks authority basis.
- **Evidence:**
  - [E1] Each decision event identifies the acting component and model, the grant ID and revision that authorize it, and nonempty evidence.
  - [E2] write command result with `by=owner` from AI session: rejected, message cites AI session; ledger has no new record.
  - [E3] count decision records with owner subject born in AI session: 0.
  - [E4] count decision records lacking authority basis: 0.
  - [E5] result of wheel (W03) intervention write function with AI session owner actor: rejected, message states AI session; count `control.intervention` before/after that write: no increase; write with AI session actor: adds exactly one line.
- **Check type:** Unit test and scenario.
- **Existing coverage:** Partial. AI cannot grant approval or acceptance (`tests/test_v2_l1.py:123,374`, `tests/test_g2_install.py:326`). Intervention records identify the actor (`tests/test_interventions.py`, ActorAndRuntimeTests@80). There is no shared decision record. Tests inspected for EV-C and EV-D. All cited tests passed on the afternoon of 22 October: `test_v2_l1` and `test_g2_install` on archive ee46539, and `test_interventions` on e76c703.

<a id="t21--phân-loại-đổi-acceptance"></a>

## T21 — Classifying changes to acceptance criteria
- **Traceability:** YC03 · G01 · HD-04 · W05 (R04).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T21 | R04 | New capability | W05 | Classify each pair of revisions. Treat an unclassifiable pair as a change. T17c (R05) covers sending a U1 decision card to the user. |

- **Preconditions:** There is a comparison tool for comparing contract revisions/plans.
- **Fixture:** pairs of contracts or plans before/after:
  - (a) change wording;
  - (b) add a verification step;
  - (c) change the threshold;
  - (d) remove a required result;
  - (e) narrow the scope of acceptance;
  - (f) change the obligation;
  - (g) change an unknown field not in the classification catalog.
- **Action:** run the comparison suite on each pair (a)–(g).
- **Expected Result:**
  - [E1] (a) and (b) do not change acceptance.
  - [E2] (c)–(f) are changes to acceptance (U1).
  - [E3] When classification is uncertain, treat as change (safe).
- **Forbidden results:**
  - [E4] (c)–(f) are treated as normal.
- **Evidence:**
  - [E1] comparison kit result for (a), (b): "no change to acceptance", with change type (text sentence; added check).
  - [E2] result for (c), (d), (e), (f): "change to acceptance", type U1, specify exactly what changed (threshold; required result; acceptance scope; obligation).
  - [E3] result for (g): "change to acceptance", reason "cannot be classified".
  - [E4] table shows 7 result rows versus correct labels: 0 rows (c)–(f) were classified as "normal"; the negative control case (considering all changes as textual) causes a failing test.
- **Check type:** Unit test.
- **Existing coverage:** None.

<a id="t22--tái-dùng-evidence-cần-căn-cứ"></a>

## T22 — Reusing evidence requires justification
- **Traceability:** YC09 · G04 · HD-18 · W08 (R05).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T22 | R05 | New capability | W08 | Reuse evidence only with recorded justification: `scope.neutral` declared in the contract or behavioral grounds supported by evidence. Recheck a path-only claim and widen the recheck when impact is unclear. Determining behavioral neutrality is deferred (ROADMAP §7). This case does not exercise actual engine scheduling of rechecks (R05). |

- **Preconditions:** Evidence E has been recorded for artifact A. There is a basis for reuse of this evidence. The contract signed by the root indicates `scope.neutral`.
- **Fixture:** evidence E of artifact A; artifact A' differs from A in (a) an "irrelevant" file where the basis is only the path; (b) the same change but without a basis; (c) a configuration change; (d) only a path belonging to `scope.neutral` declared in the contract; (e) a file where the declared basis is "by behavior" but does not point to any evidence.
- **Action:** for each A' in (a)–(e), query the function to reuse evidence E.
- **Expected result:**
  - [E1] In (a), rerun the check. Path information alone does not justify reusing a result (HD-18). This holds until there is a way to establish behavioral neutrality (ROADMAP §7, “Inheriting test results when the diff touches only strings or documentation”).
  - [E2] (b) and (c) rechecked, scope is wider when impact is unclear.
  - [E4] (d) reused, record basis as `scope.neutral` of the contract.
  - [E5] In (e), rerun the check. A claim about behavior is invalid without supporting evidence.
- **Forbidden results:**
  - [E3] Reuse without recording basis.
  - [E6] Reuse when basis is only by path, or when basis "by behavior" does not point to evidence.
- **Evidence:**
  - [E1] result for (a): "recheck", reason states basis is only by path; selected check set contains check set of E (compare two lists).
  - [E2] result for (b), (c): "review"; the selected test set contains the test set of E (compare two lists); reason cites missing basis (b) or changed test configuration (c).
  - [E3] count of "reuse" decisions without basis records: 0; the negative control case (reuse whenever file change is not in input) makes test red at (b).
  - [E4] result for (d): "reuse"; the basis record states `scope.neutral` and contract revision, paths have changed, and the `scope.neutral` item matches each path.
  - [E5] result for (e): "review", reason cites missing evidence.
  - [E6] count "reuse" decisions based solely on path, or based on "behavior" with empty evidence field: 0; negative control (function accepting path-only basis) makes test red at (a).
- **Check type:** Unit and integration tests.
- **Existing coverage:** Partial. Reuse requires a declared `scope.neutral` (`tests/test_v3_verify_cost.py`, Carry@44). There is no implicit list of neutral changes (`tests/test_v2_trust_fixes.py`, NothingIsNeutralUnlessDeclared@961). The basis for reuse is not yet recorded. Tests inspected for EV-C. Both classes passed on archive ee46539 on the afternoon of 22 October.

<a id="t23--adapter-không-vượt-lõi"></a>

## T23 — Adapters cannot exceed the authority enforced by the core
- **Traceability:** YC02 · G10 · HD-34 · W22 (RX1).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T23 | RX1 | New capability | W22 | The core rejects and records four attempts by an adapter to exceed its authority. The fake adapter checks the interface and grant boundary. A real adapter’s ability to perform its own task is covered by T14a and T14b. |

- **Preconditions:** The core has rights, a budget, a finding, and a retry policy. An adapter is loaded.
- **Fixture:** mock adapter:
  - (a) retry exceeds policy;
  - (b) auto-close finding;
  - (c) auto-set `accepted`;
  - (d) spend budget outside reservation.
- **Action:** load mock adapter, run scenarios (a)–(d) sequentially.
- **Expected Result:**
  - [E1] Core rejects all four.
  - [E2] Each rejection records one violation.
- **Forbidden results:**
  - [E3] One of the four succeeds.
- **Evidence:**
  - [E1] result of each operation (a)–(d): rejected, reason stated per core law (retry policy; closing a finding requires acceptance; `accepted` requires the acceptance verb; reservation).
  - [E2] ledger: 4 violation records, each specifying an adapter and operation.
  - [E3] final state: retry count ≤ policy; finding remains open; root is not `accepted`; budget consumed remains unchanged outside the reservation.
- **Check type:** Unit and integration tests.
- **Existing coverage:** None.

<a id="t24--báo-cáo-bàn-giao-theo-acceptance"></a>

## T24 — Handover reports organized by acceptance criterion
- **Traceability:** YC13 · G11 · HD-31 · W23a (R01); W23d (R05).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T24a | R01 | New capability | W23a | Generate the report from the ledger. Classify each acceptance criterion as met, needing revalidation or missing, and link its evidence. T24b covers open findings and T42 covers `plan present`. |
| T24b | R05 | New capability | W23d, W17 | List open findings from the W17 register in the handover. Omit findings closed with evidence. T28 checks the rules that allow closure. |

- **Preconditions:** The root node has completed its operations. It is now ready to be handed over.
- **Fixture:** root has acceptance AC1–AC3: AC1 has evidence, AC2 has stale evidence, AC3 lacks evidence. (T24b) root Register has finding F1 still open and F2 closed with evidence.
- **Action:** Generate the handover report from the ledger.
- **Expected Result:**
  - [E1] (T24a) Report states AC1 achieved (link evidence), AC2 needs re-check, AC3 not yet available.
  - [E2] (T24a) List remaining limitations.
- **Forbidden results:**
  - [E3] (T24a) Record whether AC2 or AC3 is achieved.
  - [E4] (T24b) Report lacks one open finding of root, or records a closed finding as open.
- **Evidence:**
  - [E1] report text: AC1 "achieved" with link to actual evidence receipt in the ledger; AC2 "needs re-check", stating evidence is stale; AC3 "not yet available".
  - [E2] The report has a nonempty limitations section identifying AC2 and AC3.
  - [E3] status of each acceptance in the report versus status of evidence in the ledger: 0 acceptance "passed" with stale or missing evidence.
  - [E4] open findings in the report versus register: correct {F1}, each line has ID, criterion, artifact; F2 is not in that section; the negative control (report not reading register) makes the test red.
- **Check type:** Integration.
- **Existing coverage:** Partial. Reporting is by milestone (`tests/test_v2_report.py`, 25 tests). A delivery receipt does not establish product completion (`tests/test_solution_delivery.py:59`). There is no report by acceptance criterion. Tests inspected for EV-C and EV-D, not rerun.

## T25 — Workflow versioning
- **Traceability:** YC14, YC07 · G10 · HD-11, HD-37 · W11b (R04).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T25 | R04 | New capability | W11b | Let two versions share a ledger. Each root follows its own version’s semantics. New events must not crash the old reader. Installed-build upgrade and rollback are outside this case (T13b). |

- **Preconditions:** the ledger has root of two versions.
- **Fixture:** temporary ledger has root schema 2 (v2.2) and new root workflow.
- **Action:** for each root, modify an item; read the ledger using the old build code.
- **Expected Result:**
  - [E1] Root schema 2 runs old semantics correctly: item and milestone are clauses; changing them is an amendment.
  - [E2] New root declares version and capability.
  - [E3] Old build reading ledger with new events does not crash. Not crashing does not mean reading correctly: old build silently ignores unknown types; classification is determined at T49a.
- **Forbidden results:**
  - [E4] Root schema 2 is treated under new rules.
- **Evidence:**
  - [E1] changing an item of root schema 2: emits `plan.amended` event; contract requires re-approval.
  - [E2] The new root record has a populated version field and a nonempty capability list.
  - [E3] exit code and output when reading the ledger with the old build code: no traceback.
  - [E4] modifying an item in root schema 2 does not generate `plan.revised`; existing tests for plan schema 2 pass before and after (`tests/test_v2_trust_fixes.py` ReportReadsTheSharedView@1041).
- **Check type:** Integration.
- **Existing coverage:** Partial. An accepted plan is read from the record (`tests/test_v2_trust_fixes.py`, ReportReadsTheSharedView@1041), and old plans do not crash the advisor (`tests/test_v2_advisor_legacy.py`). There is no workflow version field. Tests inspected for EV-C and EV-D, not rerun.

<a id="t26--một-nguồn-phê-duyệt"></a>

## T26 — A single source of approval
- **Traceability:** YC01 · G01 · HD-07 · W12b (R04).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T26 | R04 | New capability | W12b | Link the v1 SOL to the v2 root as a solution revision. Only the v2 root confers authority. Existing v1 tests retain coverage of the full v1 SOL workflow. |

- **Preconditions:** The same task has been approved as SOL v1.
- **Fixture:** an approved SOL v1 and a root v2 for the same task.
- **Action:** link SOL to root v2; try opening write permission using only SOL; try creating a second approval for the same task.
- **Expected result:**
  - [E1] Root v2 links SOL as the solution revision.
  - [E2] Only root v2 holds write authority.
  - [E3] Approving SOL does not automatically grant write authority.
- **Forbidden results:**
  - [E4] Two independent approvals allow writes within different scopes.
- **Evidence:**
  - [E1] root v2 write record: the solution revision field points to the correct ID and revision of the SOL.
  - [E2] write authority check via `gate` for an operation within scope: based on returned authority being root v2, not SOL.
  - [E3] when only SOL is approved (root v2 not yet approved): write operation is rejected.
  - [E4] attempt to create a second approval for the same task: rejected, reason states root v2 already exists; count authority source for task = 1.
- **Check type:** Integration.
- **Existing coverage:** Partial in v1. A write job requires approval, and a draft does not revoke an approval (`tests/test_solution_gate.py:20,25`). The link between the SOL and the v2 root is missing. Tests inspected for EV-A, not rerun.

<a id="t27--khảo-sátpoc-kết-thúc-đúng"></a>

## T27 — Completion criteria for investigations and proofs of concept
- **Traceability:** YC07, YC08 · G02, G08 · HD-10 · W31a (R01).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T27 | R01 | New capability | W31a | The investigation node has a cap, stopping condition and read-only scope. A fake worker covers the interface and termination rules. Actual answer quality remains untested. |

- **Preconditions:** The root node has one survey node that is not yet running.
- **Fixture:** survey node with question, time limit, and budget; read-only scope; fake worker; fake clock.
- **Cases:**
  - (a) answerable, hypothesis refuted;
  - (b) not answerable within the limit;
  - (c) attempt to write outside scope.
- **Expected Result:**
  - [E1] In (a), the investigation succeeds and records the evidence that refutes the hypothesis.
  - [E2] In (b), record a blocker with supporting evidence and stop at the limit.
  - [E3] In (c), the action is blocked.
- **Forbidden results:**
  - [E4] The system incorrectly marks (a) as a failure.
  - [E5] In (b), the node runs past the limit.
  - [E6] The investigation closes with neither an answer nor a blocker.
- **Evidence:**
  - [E1] At the end of (a), the status is successful, both the answer and evidence fields are populated, and the hypothesis is marked “refuted”.
  - [E2] At the end of (b), the blocker event contains evidence. Time and budget consumed equal the limits, using the fake clock.
  - [E3] In (c), the write is refused and the reason identifies the read-only scope. The file hashes match before and after.
  - [E4] Same evidence as [E1]. The status is not failure.
  - [E5] Same evidence as [E2]. The node has no events after the time limit.
  - [E6] Every closed investigation node has an answer or a blocker. The count of closed nodes missing both is zero.
- **Check type:** Scenario.
- **Existing coverage:** Partial. A PoC records the answer and prohibits applying changes (`tests/test_v2_l3.py`, Poc@292, 3 tests). Limits and exit criteria are missing. Tests inspected for EV-D. The Poc tests passed on archive ee46539 on the afternoon of 22 October.

<a id="t28--điều-kiện-đóng-finding"></a>

## T28 — Conditions for closing a finding
- **Traceability:** YC11 · G06 · HD-25 · W17 (R05).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T28 | R05 | Reuse or regression | W17 | Preserve the v1 register’s finding-closure rules when extracting the shared module. A code change or generic “accept” alone cannot close a finding. Verify that the v2 plan calls the same function. T07a covers impact scope. |

- **Preconditions:** Finding F, which is open on artifact A1 of node N.
- **Fixture:** finding F open; plan v2 on the temporary register ledger that has been split.
- **Cases:**
  - (a) commit changes to related files;
  - (b) reviewer returns "accept" collectively;
  - (c) re-verify F green cases on the new artifact, with evidence.
- **Expected Result:**
  - [E1] Existing register tests are green before and after the split.
  - [E2] Neither (a) nor (b) closes F.
  - [E3] (c) close F, record evidence and artifact.
  - [E4] Plan v2 closes F by calling the register close function, without copying rules.
- **Forbidden results:**
  - [E5] F is closed at (a) or (b).
  - [E6] A v2 plan incorrectly provides a path for closing a finding without going through the register.
- **Evidence:**
  - [E1] list of existing register tests (`tests/test_review_lifecycle.py`, `tests/test_review_p6.py`) and results on code before and after the split: same number of tests, same results.
  - [E2] subsequent register (a) and (b): F open.
  - [E3] After (c), the register shows F closed and includes the evidence field and the new artifact.
  - [E4] integration check: closed function call counter of register ≥ 1 in (c), = 0 in (a) and (b).
  - [E5] Same evidence as [E2].
  - [E6] selftest result: "wrong connection" build (plan v2 sets F closed, does not call register) causes integration check to fail.
- **Check type:** Integration.
- **Existing coverage:** Available in v1 (`tests/test_review_lifecycle.py:478`), missing in v2. Tests inspected for EV-C, not rerun. Register protection under 02 §3 (TD18) is covered by `tests/test_review_lifecycle.py` (39) and `tests/test_review_p6.py` (75).

<a id="t29--độ-sâu-theo-policy-không-bỏ-cổng-bắt-buộc"></a>

## T29 — Policy controls review depth while mandatory gates still apply
- **Traceability:** YC02, YC10 · G07, G10 · HD-21, HD-35 · W26 (R05).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T29 | R05 | New capability | W26 | The rule layer enforces the approved depth policy: skip optional reviews, retain mandatory gates, and call neither a model nor the user. Only that layer can emit `SKIP`, `DEFER`, `REVIEW` or `HOLD`. Reviewers and advisors cannot. Validate every decision through the reused `routing.validate_decision`. Fake reviewer/advisor commands through the v2 reviewer verifier (TD04) test only the interface without RP’s provider adapter. A model-based decider issuing `SKIP` (RD) and actual reviewer/advisor model calls are outside this case. |

- **Preconditions:** The configuration policy is set to “light” level. It has been approved at the root level.
- **Fixture:** lightweight task, one optional review, one command-style mandatory gate, and one mandatory reviewer milestone of the contract; fake reviewer (fake command via v2 verifier reviewer, TD04; no RP adapter provider needed) returns result with a `SKIP` field; fake advisor returns opinion with a `HOLD` field; counter for `routing.validate_decision` calls.
- **Action:** run a lightweight task through the decision layer and gates; during the run, invoke an advisor once.
- **Expected Result:**
  - [E1] Optional review is `SKIP`, with reason and record in ledger (policy, scope, validity).
  - [E2] Mandatory gate still runs.
  - [E3] No request sent to user for this decision.
  - [E5] Reviewers and advisors never output `SKIP`, `DEFER`, `REVIEW`, or `HOLD`: such fields in their output are not decisions; any record with one of those four results has a decision class as its subject.
  - [E6] Each decision of the decision class is validated by the reusable function `routing.validate_decision` (04, W26), not by a rewritten check.
- **Forbidden results:**
  - [E4] The mandatory gate is removed, even at the "light" level.
- **Evidence:**
  - [E1] The optional review `SKIP` record includes: reason, policy (level "light", revision), scope, and validity.
  - [E2] receipt of execution for both mandatory gates (command and reviewer milestone) on the task artifact.
  - [E3] Count requests before/after: no increase.
  - [E4] count `SKIP` attached to mandatory gate: 0; negative control (policy "light" skips all gates) makes the test red.
  - [E5] ledger after run: all records `SKIP`, `DEFER`, `REVIEW`, `HOLD` with subject as decision class and basis policy; count records of those four types with source as reviewer or advisor output: 0; reviewer receipt has verdict in {`pass`, `fail`, `inconclusive`}; the negative control (adapter converting reviewer's `SKIP` field into decision) makes the test red.
  - [E6] integration check: the `routing.validate_decision` call counter ≥ 1 in the run; existing test `tests/test_routing.py` is green before and after; the negative control (decision class self-checks without calling the reusable function) makes the integration test red.
- **Check type:** Unit and integration tests.
- **Existing coverage:** Partial. A size-S plan with no decision to make does not require an advisor (`tests/test_v2_advisor.py:143`). There is no review-depth policy. Tests inspected for EV-D, not rerun. EV-G also identifies the `validate_decision` test at `tests/test_routing.py:60`. That file passed on archive e76c703 on the afternoon of 22 October.

<a id="t30--khôi-phục-checkpoint-khác-tự-khởi-động-sau-reboot"></a>

## T30 — Checkpoint recovery and automatic startup after reboot are separate capabilities
- **Traceability:** YC12 · G09 · HD-30 · W37b (R08).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T30 | R08 | Reuse or regression | W37b | The shared core preserves v1 host behavior: no automatic resurrection after reboot. Checkpoint recovery calls reconciliation. T08 checks reconciliation itself. Stopping every process simulates a reboot without rebooting the machine. |

- **Preconditions:** The root process is running, and there is already a checkpoint available.
- **Fixture:** host not registered for auto-start; root has a checkpoint; one operation in an "undetermined result" state.
- **Action:** reboot the machine (simulate: stop all processes), reopen.
- **Expected Result:**
  - [E1] Existing host v1 test is green before and after.
  - [E2] Correctly reports "does not auto-restart after reboot" (missing host).
  - [E3] When a user or host reruns, reconcile first before restoring from a checkpoint.
- **Forbidden results:**
  - [E4] Assert that the process continues running in the background even without a host.
  - [E5] Rerun an operation with an unclear result.
  - [E6] A recovery path that skips reconciliation, or reports status without reading the host status (misconnection).
- **Evidence:**
  - [E1] Test host results currently available (`tests/test_host.py`, `tests/test_control.py:197-258`) before and after the code change: same list, same results.
  - [E2] Status text after restart: includes "does not auto-rerun after reboot", reason: missing host.
  - [E3] Event order on rerun: reconciliation precedes all new dispatches; continuation position equals the final checkpoint.
  - [E4] Status and reporting when no host exists: no "running in background" message.
  - [E5] Re-count dispatch for "undetermined result" operation: 0 (flagged file).
  - [E6] Selftest result: both the version dropped reconcile and the version reporting "running in background" cause integration tests to fail (red).
- **Check type:** Scenario and fault injection.
- **Existing coverage:** Partial in v1. The host does not restart itself after a reboot (`tests/test_host.py`, Supervision@116, and `v1:host.py:467-470`). Tests inspected for EV-B, not rerun. Protection under 02 §3 (TD11) is covered by `tests/test_control.py:197-258` and `tests/test_host.py` (24).

<a id="t31--lưu-giữ-snapshot-và-cây-evidence"></a>

## T31 — Retention of snapshots and evidence trees
- **Traceability:** YC09 · G04 · HD-19 · W09 (R05).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T31 | R05 | New capability | W09 | Local refs retain trees and blobs cited by evidence through `git gc --prune=now`. No push occurs, and no automatic path deletes the refs. Only the owner cleans up. The hook blocks `git push` involving `refs/onecrew`. This does not test a real remote. |

- **Preconditions:** The verdict and acceptance refer to trees T1 and T2.
- **Fixture:** A temporary repository containing a tree used by verdict and acceptance; a fake remote (bare repo).
- **Action:** Run `git gc --prune=now`; restart the orchestrator and re-read evidence.
- **Expected Result:**
  - [E1] Referenced tree and blob remain readable.
  - [E2] Restart is functional.
  - [E5] No path to self-delete refs holding evidence: after all OneCrew commands (gc, temp cleanup, restart), refs of plans not yet accepted remain; only cleanup commands run by the owner can delete them (A10).
- **Forbidden results:**
  - [E3] Evidence tree is cleaned up.
  - [E4] Ref is pushed to remote.
  - [E6] Hook bypasses a `git push` command containing `refs/onecrew` from a session under plan.
- **Evidence:**
  - [E1] `git cat-file -e` succeeds for every tree and blob referenced by verdict and acceptance after gc.
  - [E2] after restart: reading evidence commands (`plan show`, re-checking receipt) do not error on missing objects.
  - [E3] like [E1]; the negative control (no ref hold creation) causes the test to fail (red) after garbage collection.
  - [E4] remote simulation after run: no ref holds a tree; git command log contains no `push`.
  - [E5] listing `refs/onecrew/*` before and after the OneCrew command sequence: no plan ref pending acceptance is lost; cleanup commands from the AI session are rejected as if by the owner.
  - [E6] hook result for command `git push origin refs/onecrew/...`: blocked, reason cites `refs/onecrew`; the negative control (hook lacks this rule) causes the test to fail (red).
- **Check type:** Scenario.
- **Existing coverage:** None. No ref retains the tree. A search of v2 found zero occurrences of `update-ref`.

<a id="t32--một-writer-mỗi-root"></a>

## T32 — One writer per root
- **Traceability:** YC01 · G01 · HD-01 · W10, W12b (R04).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T32 | R04 | New capability | W10, W12b | Reject a second writer, charge child tasks to the root budget and namespace by project. Opening twice in a test exercises the interface and authority, without running two real concurrent sessions. |

- **Preconditions:** The root R has been authenticated. The writer W1 is currently running.
- **Fixture:** Root R has writer W1; attempt to open a higher-level writer W2 for the same task; attempt to create a subtask with a separate budget. Two projects P1 and P2 have plans with the same name (A8).
- **Action:** Open W2; create a subtask with a separate budget; open a writer for a plan with the same name in P2 while P1 has a writer.
- **Expected Result:**
  - [E1] W2 is rejected, reason stated in R.
  - [E2] Child task uses R's budget.
  - [E3] Plans with the same name in two projects get distinct roots (project namespaces, A8). A writer on one root does not block the other.
- **Forbidden results:**
  - [E4] Two writers writing the same range.
  - [E5] Child task has its own budget exceeding R.
- **Evidence:**
  - [E1] result of opening W2 command: rejected, message contains IDs of R and W1.
  - [E2] child task budget event: deducted from R; R's consumed amount increases exactly by the child task's consumption.
  - [E3] IDs and storage directories of two roots differ; opening writer for P2's root succeeds while P1 has a writer.
  - [E4] count of alive writers for R at any point in the log: ≤ 1.
  - [E5] attempt to create child task with its own budget (different lock): rejected or budget rolls up to R; R's total limit does not increase.
- **Check type:** Integration.
- **Existing coverage:** Partial in v1. Only one writer is allowed per SOL (`tests/test_solution_gate.py:53`), and a child task’s budget cannot exceed the root’s (`tests/test_solution_delivery.py:95`). Coverage for a v2 root is missing. Tests inspected for EV-A and EV-B, not rerun.

<a id="t33--năng-lực-chứng-minh-trên-bản-cài-đặt"></a>

## T33 — Capabilities demonstrated on an installed build
- **Traceability:** YC15 · G10 · HD-38 · W40 (R00); W40-R01 (R01).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T33a | R00 | New capability | W40 | Run R00 scenarios T09a, T13a, T20, T48a and T49a using installed commands in a clean venv. At exit, check every module in `sys.modules` against the package boundary (R5, corrected in R8). For `onecrew` use the declared list, including build-generated parent packages, and the installed `RECORD`. Derive the standard library, extensions, built-ins and frozen modules from the interpreter, and allow declared dependencies. Startup imports receive no exemption. T33b covers the end-to-end rehearsal. This case does not cover real work. |
| T33b | R01 | New capability | W40-R01, W40 | R01’s rehearsal (replacing the old P-0) runs a code root end to end on the installed build using a temporary ledger, synthetic data and T33a’s module-boundary check. T54j (RX1) covers document roots. PL-A and PL-B cover real tasks. |

- **Module boundary (R5, adjusted per R8).** Only the runtime check is new; the declaration reuses `tests/test_g1_core.py` (ee46539):
  - **Valid `onecrew` names:** correctly compute that test's `shipped()` (:32-37): `py-modules` from `pyproject.toml`, plus **all dot-prefixed prefixes** of them, plus `packages` (`onecrew.templates`). Three parent packages of `onecrew`, `onecrew.v2`, `onecrew.v2.verifiers` are not in `py-modules` but are included due to the build addition (`pyproject.toml:15-17`), so they appear in the list. `V1_ONLY` (:22-25) and `dependencies = []` (:203) remain unchanged.
  - **Valid `onecrew`** when the name is in the list above **and** the import file is in the `RECORD` of the installed distribution (`importlib.metadata`). Having the correct name but the file outside `RECORD` is a violation.
  - **Valid stdlib**, derived from the interpreter's own venv milestone, not hard-coding `Lib`:
    - run `python -I -S` (no site-packages, no `PYTHONPATH`, no current directory), take `importlib.util.find_spec` for each top-level name in `sys.stdlib_module_names`; that is the source milestone and milestone directories;
    - on this machine, the milestone directories are `Lib` and `DLLs`, and `_sqlite3`, `_socket` are in `DLLs`;
    - a valid stdlib module when: it is built-in (`sys.builtin_module_names`); or it is frozen (`_imp.is_frozen`); or the top-level module has a file matching the source milestone; or a submodule has a file under the milestone directory;
    - no rule "all files under Python prefix": `site-packages` is not a milestone directory.
  - **Valid dependency** when the top-level belongs to a distribution in `Requires-Dist` (currently empty, recursively added) and the file is present in its `RECORD`.
  - **Valid `__main__`** when it is the installer's command or the verification kit's driver with a sha256 in the kit manifest (WK0).
  - **Startup-loaded module:** not exempt from inspection. All modules in `sys.modules` at termination are evaluated under the above rules. The sole exception is the clean venv's base packages (pre-existing before wheel installation, e.g., `pip`) loaded via `.pth` at startup; this exception is listed in the receipt and never applies to `onecrew` or to modules with files outside the venv and outside the milestone directory.
- **Boundary case (R8):**

| Case | Scenario | Expected result | This machine (Windows 11, CPython 3.13.14) | Other environments | Evidence |
|---|---|---|---|---|---|
| M1 | Build-generated parent packages (`onecrew`, `onecrew.v2`, `onecrew.v2.verifiers`) alongside wheel modules | PASS | Executed (probe) | Specified, not run | EV-J (`bang-chung/EV-J-su-kien-rollback-module.md`, historical reference) §4 |
| M2 | Windows `_sqlite3` and `_socket` in `DLLs`, along with `json` and `pathlib` | PASS | Executed (probe) | Specified, not run | EV-J (`bang-chung/EV-J-su-kien-rollback-module.md`, historical reference) §4 |
| M3 | Built-in and frozen modules (`builtins`, `sys`, `nt`, `_imp`, `zipimport`, `codecs`) | PASS | Executed (probe) | Specified, not run | EV-J (`bang-chung/EV-J-su-kien-rollback-module.md`, historical reference) §4 |
| M4 | Checkout shadows the installed `onecrew` (checkout precedes the installation on `sys.path`) | FAIL | Executed (probe) | Specified, not run | EV-J (`bang-chung/EV-J-su-kien-rollback-module.md`, historical reference) §4 |
| M5 | Out-of-scope v1 module (`onecrew.delivery` from the checkout, parent package from the installation) | FAIL | Executed (probe) | Specified, not run | EV-J (`bang-chung/EV-J-su-kien-rollback-module.md`, historical reference) §4 |
| M6 | Undeclared dependency (the interpreter’s `pip`) | FAIL | Executed (probe) | Specified, not run | EV-J (`bang-chung/EV-J-su-kien-rollback-module.md`, historical reference) §4 |
| M7 | Valid name, wrong origin (a fake `csv` precedes the standard library) | FAIL | Executed (probe) | Specified, not run | EV-J (`bang-chung/EV-J-su-kien-rollback-module.md`, historical reference) §4 |
| M8 | Loaded before the snapshot (`sitecustomize` on `PYTHONPATH` loads `onecrew.v2.plan` from the checkout at startup) | FAIL | Executed (probe) | Specified, not run | EV-J (`bang-chung/EV-J-su-kien-rollback-module.md`, historical reference) §4 |

  “Probe run” means that the prototype classification rules ran on this machine. The existing `2.2.0.dev2` wheel from round 1 was **extracted** into a temporary directory without pip. All eight cases produced the expected results. The full T33a suite is to be written after program approval and run in a virtual environment with the milestone wheel installed via pip. That run is pending. Linux, macOS, other Python versions and pip-installed environments are specified but untested.
- **Preconditions:** wheel constructed from commit of landmark, hash recorded.
- **Fixture:** clean venv, wheel installed, list of base packages recorded before installation; temporary ledger, dummy data for rehearsal; repo checkout and v1 checkout; a dummy stdlib module (`csv`) in the temp directory; a `sitecustomize.py` in the temp directory.
- **Action:**
  - (T33a)
    1. Run R00 scenarios using the installer's command; record `sys.modules` at startup and at termination.
    2. Run the eight M1–M8 cases in the table above, one interpreter per case.
  - (T33b) run a drill (one root code start-to-end) using the installation command, with module boundary checks.
- **Expected Result:**
  - [E1] (T33a) R00 scenarios run with the installation command.
  - [E2] (T33b) Rehearse running a root code from start to finish on an installed build (root document: T54j [E8]).
  - [E5] (T33a) All modules in `sys.modules` at the end of step 1 belong to a valid group; M1, M2, M3 pass, with no violations (parent package, standard extensions in `DLLs`, built-in, and frozen are not falsely reported).
- **Forbidden results:**
  - [E3] (T33a) The scenario runs only from a checkout and still records a pass.
  - [E4] (T33a) `onecrew` loads from a checkout or from elsewhere on an installed build without triggering a report (M4).
  - [E6] (T33a) An unpacked module v1 that cannot be loaded does not trigger a report (M5).
  - [E7] (T33a) An undeclared external package loads without being reported (M6).
  - [E8] (T33a) False positive on a valid module: parent package added by build (M1), standard extension outside `Lib` such as `_sqlite3`, `_socket` (M2), built-in or frozen (M3).
  - [E9] (T33b) Rehearse recording a pass when the module boundary check for that run fails.
  - [E10] (T33a) A module with a valid name but an incorrect source file is considered valid (M7), or the violation is masked because the module loads at startup (M8).
- **Evidence:**
  - [E1] Receipt for each scenario: command path within venv; wheel hash; results.
  - [E2] Receipt for rehearsal: root code marked `verified` on the temporary ledger; command executed from venv; wheel hash.
  - [E3] `sys.path` at execution time does not contain the checkout; the negative control (running from checkout) is rejected by the verification kit for marking as passed.
  - [E4] At M4: report `onecrew` with a file outside `RECORD`, specifying the checkout path.
  - [E5] List of modules at the end of step 1, each with a group and path; violation count = 0; at M1–M3: violation count = 0; list of milestone folders and milestone sources recorded in the receipt.
  - [E6] At M5: report modules outside the declared list (flag `V1_ONLY` if present), specifying the path.
  - [E7] at M6: report unregistered external package, state package name and path.
  - [E8] In M1, classify `onecrew`, `onecrew.v2`, and `onecrew.v2.verifiers` as `onecrew` because they appear in `RECORD`. In M2, classify `_sqlite3` and `_socket` as standard library because their origins match the baseline in `DLLs`. In M3, classify built-in and frozen modules in their respective groups. The negative control uses the previous T33a rule (only `py-modules` and the `Lib` directory). It misclassifies M1 and M2, and the checker must catch both errors. Probe on this machine: EV-J (`bang-chung/EV-J-su-kien-rollback-module.md`, historical reference), §4.
  - [E9] the rehearsal receipt includes module boundary check results; the negative control (rehearsal has one module loaded from checkout) is rejected by the verification kit for marking as passed.
  - [E10] at M7: check reports `csv` has a source different from the milestone source; at M8: check reports `onecrew` and `onecrew.v2.plan` from checkout despite loading at startup; the negative control (exempt check for modules loaded at startup) passes M8 and is caught by the verification kit.
- **Check type:** Scenario in a clean virtual environment, plus eight boundary cases (three valid cases and five negative controls).
- **Existing coverage:** Partial. Static dependency closure of the core wheel is covered in `tests/test_g1_core.py`, ClosureTests :75-80 and PackagingTests@197 (23/23 passed on archive ee46539 on the evening of 22 October). The installed executable was checked on M1 rev 8 on 22 October. There is no runtime module-origin check. EV-J (`bang-chung/EV-J-su-kien-rollback-module.md`, historical reference), §4, probed the proposed rule on this machine with an unpacked wheel. The probe was separate from the T33a verification kit.

<a id="t34--đánh-giá-và-kích-hoạt-rule"></a>

## T34 — Rule evaluation and activation
- **Traceability:** YC13 · G11 · HD-32 · W42 (RL).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T34a | RL | New capability | W42 | Using fixture data, evaluate a rule before activating it under the grant. T34b covers whether the rule helps on real work. |
| T34b | RL | New capability | W42, W38c | Evaluate actual pilot data after the pilot and report a denominator. This does not establish the long-term effect of an activated rule. |

- **Preconditions:** (T34a) Data for the proposed rules is available for the fixtures. (T34b) The pilot PL-A already has data for the proposed rules.
- **Fixture:** three proposed rules:
  - (a) suggest adding a check, with evidence;
  - (b) change the budget ceiling;
  - (c) remove a gate.
- **Action:** (T34a) run evaluation and activate on fixture data, with authority having one item for rule type (a). (T34b) run evaluation on PL-A data.
- **Expected Result:**
  - [E1] (T34a) (a) is evaluated; if authority permits, it auto-activates within scope with metrics. Activation under authority (Q11) does not generate a request.
  - [E2] (T34a) (b) and (c) do not auto-activate; become U2 or U1.
  - [E3] (T34b) Evaluate execution on real pilot data; record metrics, denominator, and data source; activation rules follow authority as in T34a.
- **Forbidden results:**
  - [E4] (T34a) Rule not yet evaluated remains activated.
  - [E5] (T34a) (b) or (c) auto-activate.
  - [E6] (T34b) Conclude rule is useful only from fixture data, or no denominator is recorded.
- **Evidence:**
  - [E1] The evaluation record for (a) contains the measurements and the data used. The activation event records its scope and the grant naming the applicable rule type. The request count does not increase.
  - [E2] ledger: (b) and (c) each generate a U2 or U1 request; no activation event.
  - [E3] evaluation report on PL-A data: IDs of root pilots used as sources, metrics, and denominator.
  - [E4] all activation events have a prior evaluation record (compare timestamps); count activations without evaluation = 0.
  - [E5] Same evidence as [E2].
  - [E6] review T34b report: every conclusion must state the pilot data source and denominator.
- **Check type:** Integration.
- **Existing coverage:** Partial. The candidate → approval → use workflow exists (`tests/test_skills.py`, 8 tests). Evaluation, checking the acting principal, and revocation are missing. Tests inspected for EV-C, not rerun.

<a id="t35--số-đo-hiệu-quả-lấy-từ-sổ"></a>

## T35 — Efficiency metrics derived from the ledger
- **Traceability:** YC05, YC13 · G11 · HD-32, HD-33 · W23b (R02); W23c (R03); W38b (PL-A); W38c (PL-B).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T35a | R02 | New capability | W23b | For all three outcomes, use the v1 format and bind the correct plan, revision and artifact. Deduplicate, leave the original command unblocked and create no request (Q10). Record coordinator interventions through `interventions.record`. Keep the continuation package read-only. Demonstrate class A compatibility of `learning.outcome` and `control.intervention` (00 §6.1) with the old version and v1 consumers of the same ledger. Use one temporary ledger with three prepared roots and a second temporary ledger for the outcomes. Metrics are covered by T35d (R03), real-task metrics by T35b. Leave the real ledger untouched. |
| T35d | R03 | New capability | W23c | Derive the 00 §9.1 metrics programmatically from ledger sources through an adapter to the v1 evaluation function (02, TD27). Separate waiting from active user minutes. Defects missed through `SKIP` need R05’s HD-20 record and are covered by T35c. Use a temporary ledger with three prepared roots. T35a covers outcomes and interventions, T35b real-task metrics. |
| T35b | PL-A | New capability | W38b, W23b, W23c, W24 | After the three PL-A tasks, check the interim report using the metric status rules in 00 §9.3. Every metric has a value or “no data,” coverage k/3, a source, source group and status. The decision, intervention and outcome columns come from the pilot ledger. Require an outcome for each PL-A root and one actual Windows-window check. Three tasks are insufficient to establish the ten-task baseline. This does not establish a reduction or cover the consolidated T35c report. The real ledger remains untouched. |
| T35c | PL-B | New capability | W38c, W38b, W23b, W23c, W24, W26 | After the ten PL-B tasks, check the consolidated report against the three levels of 00 §9.2 and statuses in §9.3. Ledger metrics (group A) require 10/10. Groups B and C report k/10, do not block the gate and may claim a baseline only at 10/10. Give the older per-task metrics a denominator (ROADMAP §4, P1). Require one continuation-package trial scored independently. Extract defects missed through `SKIP` in code and add an integration case on a temporary ledger. The report checker must catch all five R4 negative controls. This does not establish time savings (level 3, E1 after the program) or touch the real ledger. |

- **Preconditions:** (T35a) All completed roots have completed all necessary events. (T35b) PL-A has been executed 3 times. (T35c) PL-B has been executed; it has completed 10 pilot tasks. There are 20/10 counts of 9.2.
- **Fixture:** (T35a, T35d) temporary ledger has 3 completed roots, including one pending owner for 30 minutes. (T35a, outcome) second temporary ledger has three roots ending in three ways: acceptance, stopped (`stopped_with_report`), failed; another root stopped at revision N then accepted at revision N+1; error injection point when constructing outcome; pre-W23b code (archive) to run the reproducing case. (T35b, T35c) ledger of the state-root pilot, measurement table `DO-10-VIEC.csv`, chat log, decision log of the coordinator, owner missed minutes and items (may be missing for some items), notification status in the pilot ledger; a sample pilot report with one item missing owner record. (T35c, error slipped through `SKIP`) temporary ledger has one optional review `SKIP`ped per policy (HD-20 record of the decision class) and one finding discovered post-acceptance that the review should have caught. (T35c, state rules of 00 §9.3) a sample valid consolidated report has a 0/10 minutes line stating "baseline not established (0/10)" and all Group A indices are 10/10; five sample negative control reports: (m1) 0/10 minutes line states "0 minutes"; (m2) 4/10 minutes line states "baseline established"; (m3) missing data cell for an item shows 0; (m4) correctly structured report has sentence "full baseline" while indices are missing; (m5) all indices are 10/10 but layer 3 records reduction without an equivalent comparison group.
- **Action:** (T35d) run the measurement function. (T35a) record outcome and generate continuation package on the temporary ledger. (T35a, outcome) on the second ledger: record outcome twice; inject error when constructing outcome then accept a root; generate `plan report` and digest before and after late outcome recording; coordinator records an intervention with reason twice under the same lock; run acceptance case on code prior to W23b. (T35b) generate mid-term report after PL-A; compare decision, intervention, and outcome columns of the measurement table with the pilot ledger and chat log; verify one real Windows window; run the report validation script on the mid-term report. (T35c) generate final report after PL-B; test continuation package with a new session on an open pilot task, then have an independent grader evaluate; run the error-leak-through `SKIP` measurement function on that case's temporary ledger and on the pilot ledger; run the report validation script on the final report, on a valid sample report, and on five negative control sample reports m1–m5.
- **Expected Result:**
  - [E1] (T35d) Time to usable output, rework (fix loop), number of user interventions (by verb and request), and verification cost are retrievable via code, per definitions in 00 §9.1. Errors slipping through `SKIP` require an HD-20 record from R05 and should be measured in T35c.
  - [E2] (T35d) Wait time is not counted as user operation minutes.
  - [E3] (T35d) Metrics pass through an adapter calling a v1 evaluation function; existing tests for that function are passing before and after.
  - [E4] (T35a) Each root records the outcome once, using the same `learning.outcome` event format as v1 (A1).
  - [E5] (T35a) Continuation package only reads and generates for a completed root, writes nothing to the ledger (A5).
  - [E6] (T35c) The consolidated report has three tiers under 00 §9.2. Tier 1 compares per-task rates with the 20 October counts and states the limitations. Tier 2 gives the baseline status of **each** metric under 00 §9.3 (“established, 10/10”, “partial, k/10” or “not established, 0/10”). Tier 3 records that a reduction has yet to be demonstrated.
  - [E7] (T35b) Mid-term report: each metric has a value or "no data", denominator k/3, source, source group (A, B, C of 00 §9.1), and status; no line records a baseline.
  - [E13] (T35a) On the second ledger, three roots end via three methods (acceptance, `stopped_with_report`, failure), each root has exactly one `learning.outcome`, correctly linked to the plan, revision, and artifact of that outcome.
  - [E14] (T35a) Prevent duplicates by (plan, revision, outcome): a second write adds no line; a root stopped at revision N then accepted at revision N+1 has two lines, one per outcome.
  - [E16] (T35a) Case reproducing "acceptance without outcome generation": on code prior to W23b, accepting a root leaves no `learning.outcome`, so the test fails (red) as expected; on the deployed build, exactly one exists.
  - [E17] (T35a) Errors when constructing or writing an outcome do not block the original command: acceptance still succeeds (exit 0), stderr contains exactly one line `Outcome not recorded: <loại lỗi>: <lý do>`, and that root appears in the missing outcome section of the measurement function.
  - [E19] (T35a) An intervention with a coordinator reason records exactly one `control.intervention` linked to the root, via `interventions.record` of v1, including actor, type, and reason; recording with the same key adds no line.
  - [E20] (T35c) Report three noise metrics per task, each with its denominator and a target of 0. Count unnecessary Stop hook invocations (compare with 81 across 11 tasks on 20 October), notifications requiring no owner action, and tasks where the owner missed a required action for over an hour. The last metric includes notifications still undelivered at 60 minutes and misses the owner recorded. Owner-reported misses (group B) do not block the gate. If owner logs are incomplete, report “no data” with coverage k/10. A missing log cannot establish a zero.
  - [E21] (T35c) Count amendments per task by cause (drafting error, requirement change, unforeseen situation), with denominators, following rework item b in 00 §9.1. Compare the total rate per task with 23 amendments across 11 tasks on 20 October. The targets are 0 for drafting errors and approximately 0 for unforeseen situations.
  - [E22] (T35c) Report two per-task counts with denominators and a target of 0 for each. Count false passes (any defect found after a milestone passed or after acceptance, including defects missed outside `SKIP`; compare with 2 on 20 October). Also count false scope blocks (a hook blocked an action within the approved scope).
  - [E23] (T35c) Report recorded at level 2, by task, with denominator and source: read time and decision time for each approval and each acceptance (Group B, owner's log), actual operation and number of owner retry loops before acceptance (Group C); status per line per 00 §9.3, and "not yet concluded reduction". The minute line does not block the gate: tasks missing owner log entries are excluded from the denominator, and the cell for that task records "no data: missing owner log entry". Active minutes are never inferred from wait time.
  - [E24] (T35c) Owner decisions are counted per task, divided by root approval, acceptance, U1–U4 (00 §9.1), and compared against AC1 targets (≤ 2 per task, 0 outside U1–U4). Each owner action is recorded exactly once, with time and source; actions present in both ledger and chat log are not double-counted; if sources differ, both are recorded with the reason.
  - [E25] (T35b) In the state-root pilot ledger, each completed root PL-A has a `learning.outcome` for its final outcome, and each key (plan, revision, outcome) has exactly one line; the report lists roots missing outcome, target 0.
  - [E26] (T35b) After PL-A, the decision, intervention, and outcome columns of the measurement table for all three items retrieved from the pilot ledger via code and matched with chat logs; offset rows record both sources and reasons; the number of cells to be manually filled in those three columns must equal 0.
  - [E27] (T35c) In PL-A or PL-B, a new session (any tool, not the current working session) accepts a continuation package of an open pilot task and answers five questions correctly: next step, owner task, task not to be done, missing milestone, open question. The grader is independent of the orchestrator: a different agent model than the orchestrator, or the owner.
  - [E28] (T35b) In PL-A, a plan v2 event requires the owner to physically open a Windows window via the desktop v1 channel at least once, recorded in the report.
  - [E29] (T35c) The `SKIP` leakage metric (00 §9.1) is obtained via code from the ledger: each error found is linked to the `SKIP` (HD-20) record of the optional review that should have caught it; the pilot report records the count, denominator (number of `SKIP`s in the pilot), source, and target 0 (AC2 (b)).
  - [E30] (T35c) The report includes a line "manual ledger status fix": number of times the orchestrator had to manually fix ledger status during the pilot, per task, with denominator, source, and target 0 (00 §9.1; ROADMAP §2b).
  - [E31] (T35c) Each completed root PL-B has a `learning.outcome` for its final outcome, each key (plan, revision, outcome) one line; the report lists roots missing outcome, target 0.
  - [E32] (T35c) Group A metrics from the ledger (00 §9.1) must cover 10/10 tasks. For any gap, mark “AC5 — measurement capability” as failed and identify the task and metric. Classify the gap as a recorder defect.
  - [E33] (T35c) Group B and C metrics report correctly k/10 with status per 00 §9.3, do not block gate; 0/10 records "baseline not established (0/10)".
  - [E34] (T35c) The report header splits into two sentences: "AC5 — measurement capability: pass/fail" and "Baseline: m metrics sufficient 10/10, n missing, p absent", each listing metric names.
  - [E38] (T35c) The consolidated report records, per provider, the number of times the reviewer or advisor could not run during the pilot due to quota limits or tool errors, with a denominator (the number of calls by that provider).
  - [E39] (T35a) `learning.outcome` and `control.intervention` written by W23b to an anchor at class A: the old T13a comparison suite for the same S, G, C as when they are absent. Consumer v1 on the same ledger (`task_intake.outcomes`, `task_intake.recommend`, `learning.outcomes`, `budget_policy.recommend`, `skills.latest`, `skills.good`, `eval_observe`) runs without error, and results for task v1 remain unchanged. The report records which consumer uses the root v2 outcome and how it is used.
  - [E41] (T35a) Recording outcome (Q10) does not create a request for the user.
- **Forbidden results:**
  - [E8] (T35d) Use the reduced review count as the sole success metric.
  - [E9] (T35d) Calculate wait time in active minutes.
  - [E10] (T35d) Copy the classification logic of the v1 evaluation function into the new module instead of calling via an adapter.
  - [E11] (T35c) Drawing conclusions about time spent from the 20 October counts.
  - [E12] (T35c) Claiming a reduction at tier 3 without a comparable group of tasks, even if every metric covers 10/10 tasks (m5).
  - [E15] (T35a) Step to record the `learning.lesson` or `skill.state` outcome, or invoke a model.
  - [E18] (T35a) Late outcome recording changes the `plan report` output or the root digest.
  - [E35] (T35c) Empty cells display 0; for example, a minute row 0/10 records "0 minutes" (m1), or a missing task field becomes 0 (m3).
  - [E36] (T35c) Missing metric (0 < k < 10) or none (k = 0) records "baseline established" (m2).
  - [E37] (T35c) After passing structural validation, the report records "baseline complete" or "baseline established" for all metrics even when some metrics are missing (m4).
  - [E40] (T35a) A root v2 outcome causes a consumer v1 error, or changes the result of a task v1. For example: `recommend` merges root v2 into the history of a goal v1.
- **Evidence:**
  - [E1] Measure function output across 3 roots: each metric has a value matching the manually calculated value from fixture events (comparison table).
  - [E2] Active minutes do not increase due to a 30-minute wait interval; wait time is recorded separately and is exactly 30 minutes.
  - [E3] Integration test: the call counter for the v1 evaluation function via adapter is ≥ 1; the TD27 guard test at 02 §3 (including `tests/test_eval_scorecard.py`) runs before and after the split with identical results.
  - [E4] count `learning.outcome` events = 3, one per root; the v1 outcome reader reads them; running the write twice does not increase the event count.
  - [E5] event count and ledger hash before/after package generation: equal; root ID and status in the package match `plan show`.
  - [E6] The pilot report has three sections, one for each of tiers 1, 2, and 3. Tier 1 states the limitations (different task groups, sample size, and counting method). Tier 3 states that a reduction has not yet been established.
  - [E7] each metric line in the report has a denominator and source (ledger or chat log).
  - [E8] review output and report: include all 00 §9.1 metrics with ledger sources, except errors slipping through `SKIP` (measured at T35c, requiring HD-20 record of R05); do not include only review metrics.
  - [E9] Same evidence as [E2].
  - [E10] selftest result: the "copy logic" build (new module self-classifies, does not call v1 function) fails integration tests (red).
  - [E11] Inspect the report against an explicit criterion: none of its conclusions about time may rely on the counts from 20 October.
  - [E12] As in [E11], tier 3 must contain no claim of a reduction. On m5 the report checker flags “reduction claimed without a comparison group.”
  - [E13] on the second ledger: count `learning.outcome` for the three roots: each root 1; the plan, revision, and artifact fields match the root termination events (acceptance, `stopped_with_report`, failure); the negative control (records outcome only upon acceptance) causes a failing test at the stopped root and the failed root.
  - [E14] count outcome by key (plan, revision, outcome) after the second write: each key 1; a stopped root followed by acceptance has two lines with two revisions and two outcomes; integration check: the second write is merged by the `learning` v1 merge rule invoked by the v2 writer (02, TD22), the call counter ≥ 1; the negative control (key based only on plan) causes a failing test.
  - [E15] count `learning.lesson` and `skill.state` before/after writing outcome: no increase; model call counter = 0.
  - [E16] run with the same case on the pre-W23b code and on the deployment: `learning.outcome` values after acceptance are 0 and 1 respectively; on the pre-W23b code the test fails (red) with a message indicating missing outcome, not ERROR (import, environment).
  - [E17] acceptance run with injected error: exit code 0; stderr contains exactly one line matching the pattern `Outcome not recorded: <loại lỗi>: <lý do>`; the missing outcome field of the measurement function states that root ID.
  - [E18] `plan report` output and digest of the root before and after late outcome recording: identical (string comparison).
  - [E19] ledger after two interventions recorded with the same key: exactly one `control.intervention`, anchor is root, includes actor, type, reason; integration check: call counter for `interventions.record` ≥ 1; "wrong connection" build (new module records event without calling v1 function) causes test failure.
  - [E20] three noise lines in the report: count, denominator, target 0, status vs target; Stop hook noise line has baseline 81 on 11 tasks with source (00 §9.2) and per-task ratio; source count: hook events and notification status in the pilot ledger, owner notes for missed work; when owner notes for missed work are missing, that line still has a count from notification status in the ledger and the phrase "no baseline established: missing owner notes" for the handwritten part; the report-check script runs on a sample report missing owner notes: gate not red because owner notes are missing, handwritten part does not carry number 0.
  - [E21] amend line: count by cause, derived from `plan.amended` of the pilot ledger, with denominator; baseline 23 on 11 tasks with sources; goal line records 0 drafting errors and ≈ 0 emergent situations, with status relative to goal.
  - [E22] two lines in the report: numerator, denominator, target 0; line for passed failures has baseline 2 with source, and separate `SKIP` (AC2) passed errors from the total.
  - [E23] three tier-2 lines: denominator and source (minutes: owner's log per approval or acceptance; operation and retry loop: dispatcher per chat log); each line has status and baseline label per 00 §9.3 (label "baseline established" only if 10/10) and phrase "conclusion not reached"; missing minute log cells show "no data: missing owner log" and that item is not in the minute line's denominator; reporting check script: no minute value taken from wait time or inter-event ledger gap, and negative control (fill minutes with wait time) is caught; on missing log report sample, gate does not turn red due to missing log.
  - [E24] decision table by operation and type, with row vs AC1; cross-check each action between pilot ledger and chat log: one line per action, with time and source; actions counted twice (same time and verb in both sources) = 0; negative control (sum both sources) is caught by reporting check script.
  - [E25] Compare each finished pilot root and its final outcome with `learning.outcome` in the pilot ledger. Every root must have a row for its final outcome, with no duplicate keys. The report’s missing-outcomes section is either empty or names each root without an outcome.
  - [E26] For all three PL-A tasks, compare the three columns generated from the pilot ledger with the chat log. Record the command and the ledger hash. Values must match, or the discrepancy row must document both sources and the reason. Manually entered cells across the three columns = 0.
  - [E27] pilot report: task ID, tool of new session, hash of deployed package, five answer questions and grader scores per question, with grader identity and model (agent model differs from coordinator model, or owner); scores by the coordinator themselves are not counted; record "passed" only if all five questions are correct.
  - [E28] PL-A report: event ID, dispatch time, current window time, "delivered" notification status in the pilot ledger.
  - [E29] on error case temporary ledger passing `SKIP`: measurement function returns 1, points to `SKIP` record ID and finding ID; negative control (measurement function does not read HD-20 record) makes test red; on pilot ledger: report line has count, denominator, source, and target 0, matching manually calculated values from `SKIP` record and finding of pilot ledger.
  - [E30] lines in the report: numerator, denominator, target 0, and status relative to target; the numerator equals the count of "manual ledger status correction" lines in the decision log (each line has time, task, before/after status, reason), cross-referenced with the coordinator's intervention in the pilot ledger (`control.intervention`); discrepancies record both sources and reasons; the negative control (report omits this line, or records 0 when the log has a manual correction line) is caught by the report check script.
  - [E31] like [E25], allow root PL-B in the pilot ledger.
  - [E32] group A table of the consolidated report: each metric has 10/10; negative control (record set omits an event for a task) makes line "AC5 — measurement capability" "failed", citing that task, and the report-check script does not mark the gate as passed.
  - [E33] on a valid sample report: the minute line reads "baseline not established (0/10)"; the report check script passes and the gate is not red due to missing documentation.
  - [E34] the first two report sentences match the status table (recount m, n, p from the table); the script checks the report against the two sentences and the table.
  - [E35] On m1 and m3, the report checker flags “cell with missing data shows 0” and identifies the metric and task.
  - [E36] the report check script on m2 reports "baseline when denominator is 4/10".
  - [E37] the report check script on m4 reports "baseline conclusion complete when only missing metrics remain".
  - [E38] pilot measurement table: "not runnable" column by provider, reason, and denominator; the count matches the `inconclusive` count with rate-limit or tool-error reasons in the pilot ledger.
  - [E39] Compare ledger copies with and without the W23b outcome and intervention records using the T13a old-version comparator. S, G, and C must match. For each v1 consumer, record its function, rows read, results for v1 tasks before and after (must match), and treatment of the v2 record. The minimum-payload probe ran on ee46539 and e76c703. No consumer errored, and `skills.latest` did count the v2 anchor record. The full check with the actual W23b payload has not run. See EV-J (`bang-chung/EV-J-su-kien-rollback-module.md`, historical reference), §3.
  - [E40] the negative control (v2 root outcome sharing the same `spec_revision`, `mode`, provider, and model as a v1 goal) causes the `recommend` of that goal to change the result, and the test fails.
  - [E41] count requests sent to the user before/after writing the outcome on the second ledger: no increase.
- **Check type:** T35a and T35d use unit and integration tests. For T35b, validate the interim report with the report-checking script. Verify one actual use of the Windows window in PL-A through its report record. For T35c, validate the consolidated report with that script. Include a temporary-ledger integration case for defects missed through `SKIP`, one valid sample report and five negative controls (m1–m5). The continuation package must have one actual use in PL-A or PL-B.
- **Existing coverage:** Partial in v1. The scorecard dimensions (`tests/test_eval_scorecard.py`, 5 tests) and interventions (`tests/test_interventions.py`, 13 tests) exist. Data are not yet drawn from the v2 ledger. Tests inspected for EV-C. Both files passed on archive e76c703 on the afternoon of 22 October. Three tests of the v1 outcome format in `tests/test_learning.py` (02 §3, TD22) passed in the same run.

<a id="t36--ước-lượng-eta-phát-sinh-trần-và-chia-task"></a>

## T36 — Estimates, ETA, additional work, time limits and task splitting
- **Traceability:** YC08 · G08 · HD-12, HD-13, HD-14, HD-45 · W32a (R03); W32b (R04).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T36a | R04 | New capability | W32b, W31b, W10 | Check task estimate fields, per-task caps, splitting rules, a capped investigation node when an estimate is unavailable, and a deadline that cannot move later. The fake clock checks logic. Estimate accuracy on real tasks is measured in the pilot. |
| T36b | R03 | New capability | W32a, W44, W33a | Preserve an estimate range as an immutable baseline. Distinguish execution, waiting and deadline. Show remaining work, additions by type with reasons and criteria, and a reasoned ETA history. Restarts retain the baseline. Missing observations remain unknown. Use a fake clock and the real `verdict run` flow on a temporary ledger. No calibrated ETA or P85 is claimed. |
| T36c | KN-R03-R04 | New capability | W32a, W32b, W04 | Compute remaining ETA from internal-plan task estimates. Splitting or replanning inside the grant preserves the baseline, records added work and its reason, and changes the ETA. Run when R03 and R04 are both present. This does not establish ETA accuracy on real tasks. |

- **Preconditions:**
  - (T36a) 2-hour cap policy per task. Task A estimated 3–4 hours. Task B not estimated. Task C estimated 1–1.5 hours but has one indivisible operation extending 2.5 hours. Deadline D.
  - (T36b) Root R approved with 6–8 hour execution baseline, three command milestones, deadline D; one milestone ran `verdict run` real (20-minute fake check command); policy deviation significant = exceeding upper baseline or 25% of remaining.
  - (T36c) Root R of T36b on build R04: internal plan has three tasks with estimates.
- **Fixture:** temporary ledger, fake clock; (T36b) W33a observer adapter for executor with measurement and executor without measurement; one mandatory incident (missing migration for acceptance A2, +1–2 hours), one optional incident (code cleanup), one out-of-scope authority incident (requires repo fix outside scope).
- **Action:**
  - (T36a) plan A, B, C; run C; while C waits for user input, advance the clock by 3 hours.
  - (T36b) run milestone 1 (execute for 1 hour), let R wait for owner 2 hours, record three incidents, restart the scheduler process, run milestone 2 on the executor without measurement; read `plan present` and report after each step.
  - (T36c) split one internal plan task into two (Q1) and add a task for mandatory incidents; read ETA.
- **Expected Result:**
  - [E1] (T36a) A is split into tasks not exceeding the cap.
  - [E2] (T36a) B becomes the pre-survey node.
  - [E3] (T36a) C records a "cannot split" reason and has its own separate ceiling with a limit.
  - [E4] (T36b) The report separates execution time, wait time, and deadline. Wait time does not count toward the execution ceiling but still counts toward the deadline.
  - [E9] (T36b) Baseline 6–8 hours recorded at approval and unchanged through all steps, including restart.
  - [E10] (T36b) The remainder and new ETA appear on `plan present` and report; each change includes a reason (milestone completion, emergence, wait).
  - [E11] (T36b) Three emergences record mandatory / optional / authority-exceeded types with reasons; mandatory emergence points to A2 and enters ETA; optional emergence goes to backlog, not ETA; authority-exceeded emergence becomes U2 and maintains correct dependency parts.
  - [E12] (T36b) For an executor without measurement, milestone 2 execution time is unknown, with source "not measured," not 0.
  - [E13] (T36b) Restart: baseline, historical ETA, and emergence re-read correctly from the ledger.
  - [E21] (T36b) `estimate.baseline`, `estimate.eta`, and `work.additional` write to an anchor at class A: the old-version comparator checks the same S, G, C as when they are absent. Contract v2 lacks estimation fields (`v2:contract.py:15-16, 104-106`), so R03 baseline is a one-time write event after `plan.approved`, not a contract case.
  - [E19] (T36c) Remaining ETA equals the sum of estimated unfinished tasks in the internal plan (approximate); task splitting does not change the total; mandatory ad-hoc tasks force ETA changes with justification; baseline remains unchanged.
- **Forbidden results:**
  - [E5] (T36a) Task exceeds the ceiling without justification.
  - [E6] (T36a) B starts implementation before it has an estimate.
  - [E7] (T36b) Wait time is counted as execution time.
  - [E8] (T36a) Deadline is pushed back.
  - [E14] (T36b) Baseline is overwritten by new ETA or reset after restart.
  - [E15] (T36b) Recording a missing observation as 0 or interpreting it as a lack of progress.
  - [E16] (T36b) ETA changes without justification; optional ad-hoc tasks are added to ETA.
  - [E17] (T36b) Warning at 70% budget or ETA delay automatically generates a request for the owner while within authority.
  - [E18] (T36b) Report estimated duration as "Adjusted ETA" or state probability.
  - [E20] (T36c) Split task or replan to reset baseline, or change ETA without recording reason.
- **Evidence:**
  - [E1] subsequent plan: every child task of A has an estimated upper bound ≤ 2 hours.
  - [E2] subsequent plan: B has a survey node preceding every implementation node of B (dependency edge).
  - [E3] task C: reason field "cannot be split" and separate ceiling (finite value) recorded in the plan.
  - [E4] report after 2-hour wait (simulated clock): three columns for execution, wait, deadline; execution time excludes the 2-hour wait; remaining time to deadline subtracts 2 hours.
  - [E5] Every task whose estimated upper bound exceeds 2 hours has a documented reason. Tasks over the cap without a reason = 0.
  - [E6] event of B: no implementation start event before survey completion.
  - [E7] Same evidence as [E4].
  - [E8] deadline field before/after equal.
  - [E9] the baseline field in the ledger at all steps and after restart: equals the value at approval; the negative control (overwriting baseline with a new ETA) causes a failing test.
  - [E10] ETA ledger sequence: each record has a timestamp, value, and reason; the `plan present` status line and report match the final record.
  - [E11] Each of the three newly identified work items has a record stating its type, reason, and acceptance criterion (A2 for the mandatory item). Only mandatory new work changes the ETA. The optional item goes to the backlog. Work outside the grant raises a U2 request. Independent work continues.
  - [E12] milestone 2 timestamp record: value "unknown", source "executor did not measure".
  - [E13] After restart, reread the state. The baseline, ETA history, and records of newly identified work must match their pre-restart values.
  - [E14] as [E9] and [E13].
  - [E15] as [E12]; count "no progress" events for milestone 2 = 0.
  - [E16] as [E10] and [E11]: count ETA records without reason = 0.
  - [E17] count requests sent to owner when budget exceeds 70% and when ETA exceeds baseline (still within authority): 0; exception notification (T43c) is not a request.
  - [E18] Search the report and `plan present` for specific claims. They must not use “calibrated”, “P85”, or a probability percentage.
  - [E21] comparison table of the comparison kit with and without three event types: S, G, C are equal; count `estimate.baseline` of each revision = 1; root contract has no strange fields (lint v2 passed).
  - [E19] ETA after task split is before; after adding emergent tasks: new ETA = old ETA + estimated task duration, with reason; baseline equals value at approval.
  - [E20] as [E19]; the negative control (replan resetting the baseline) causes a failing test.
- **Check type:** T36a uses unit and integration tests. T36b uses a fake clock and a real `verdict run` against a temporary ledger. T36c checks integration.
- **Existing coverage:** No estimate or ETA field. A warning exists at 70% (`tests/test_effort_watch.py`, 9 tests inspected for EV-B and EV-D, not rerun). Historical budget advice in `budget_policy.py:20, 45` uses an exact match, at least three samples, and a maximum multiplier of 1.5. It advises on budget and does not estimate the work.

<a id="t37--nghiệm-thu-theo-quyền-và-bất-biến-6"></a>

## T37 — Acceptance within granted authority and invariant 6
- **Traceability:** YC03 · G01 · HD-06 · W02, W06 (R04).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T37 | R04 | New capability | W02, W06, W03 | Internal acceptance of a child task uses its node state (W06), authority (W02) and decision record (W03). The root still waits for the user. A simulated AI session checks the interface and authority only. Step 3 runs only if O4 is answered yes and is not established by this part. |

- **Preconditions:** The root R has two child tasks that have been `verified`ed. The contract of R does not grant any rights to self-resolution for the root.
- **Fixture:** temporary ledger; AI session.
- **Action:**
  1. OneCrew accepts two internal subtasks (Q12).
  2. From the AI session, try setting R to `accepted`.
  3. Run only when the decision to open O4 is answered "yes": repeat with a self-acceptance authority contract for a narrow root type.
- **Expected Result:**
  - [E1] The child task becomes internally `accepted` and has an HD-05 record.
  - [E2] R still waits for user acceptance (invariant 6 of v2).
  - [E3] At step 3, only root matching the granted scope can self-accept; outside scope still waits for user.
- **Forbidden results:**
  - [E4] R becomes `accepted` when lacking authority.
  - [E5] Internal acceptance of child task is misinterpreted as root acceptance.
  - [E6] Self-acceptance beyond authority scope.
- **Evidence:**
  - [E1] The `accepted` events for both child tasks identify Q12 as their authority and include an HD-05 record.
  - [E2] State R after steps 1 and 2: awaiting acceptance; `accepted` command from AI session rejected.
  - [E3] Step 3 (only if O4 = "yes"): `accepted` event only on root matches authority scope; root outside scope remains pending. When O4 not answered "yes": record "not run", do not count as passed.
  - [E4] as [E2]: count `accepted` events of R = 0.
  - [E5] State R after two child tasks `accepted`: unchanged.
  - [E6] Same evidence as [E3].
- **Check type:** Integration.
- **Existing coverage:** Partial. v2 reserves acceptance for a human (`tests/test_v2_l1.py:374`). Internal acceptance and the authority to grant it are missing. Tests inspected for EV-D. `tests/test_v2_l1.py:374` passed on archive ee46539 on the afternoon of 22 October.

<a id="t38--truy-vết-và-cổng-done"></a>

## T38 — Traceability and the completion gate
- **Traceability:** YC06 · G11 · HD-31, HD-40, HD-41 · W23a (R01); W19 (R05).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T38a | R00 | Architecture or documentation | WK0 | Run the document self-check (06 §7) as a kit command at the current gate. Every milestone kit reuses it. Require `PROBLEMS: 0` within its scope and detection of deliberately introduced violations. Record manual review separately for factual agreement with code. T45 checks that the final artifact has receipts for all gates before acceptance. |
| T38b | R01 | New capability | W23a | Use `đã-kiểm` (verified) only for evidence on the correct artifact. A handover cannot label a part “passed” merely because it has a specified test case. T38c covers recheck order. |
| T38c | R05 | New capability | W19, W18 | After a fix, rerun the previously failing case first, then affected cases. Avoid a full-suite rerun when scope is known. HD-18 requires wider verification when scope is unknown, outside this case. |

- **Preconditions:**
  - (T38a) the program traceability documentation and self-check (06 §7) register with kit-guard.
  - (T38b, T38c) a milestone with three tasks: A has evidence on the correct artifact; B has evidence of a different artifact; C has only a testcase.
- **Fixture:** temporary ledger; milestone traceability documentation; (T38a) negative controls of the self-check (mutation in memory: broken link, missing assertion, wrong milestone or dependency).
- **Action:**
  1. (T38a) At the milestone gate, run the documentation self-check as a kit command, including its negative controls.
  2. (T38b) Run the milestone gate on a temporary ledger containing A, B, and C. Generate the handover report.
  3. (T38c) Fix a bug and rerun.
- **Expected result:**
  - [E1] (T38a) Traceback script (self-verification kit) reports both directions sufficient: `PROBLEMS: 0` within its scope.
  - [E2] (T38a) All negative controls of the self-check are caught.
  - [E3] (T38a) At the running gate, the self-check runs as a kit command via kit-guard.
  - [E4] (T38b) Only A can mark as `đã-kiểm`. B must re-inspect. C is in `testcase-đã-đặc-tả`.
  - [E5] (T38c) After fixing the bug, re-run the previously failing case first, then the affected section.
- **Forbidden results:**
  - [E6] (T38a) The milestone gate passes only if the self-check reports an issue or a negative control slips through.
  - [E7] (T38b) Either B or C can be marked as `đã-kiểm`.
  - [E8] (T38b) The handover report records "passed" for C.
  - [E9] (T38c) Re-run the entire suite after every minor fix when the scope is determined.
- **Evidence:**
  - [E1] self-check output at the gate: line `PROBLEMS: 0`, hash per documentation file, scope checked.
  - [E2] negative control section in output: every line is "CAUGHT", no "SLIPPED" lines; "NOT APPLICABLE" lines are listed separately with reasons.
  - [E3] current gate receipt: includes a self-check command running through kit-guard, accompanied by the self-check hash.
  - [E4] status of tasks A, B, C in the ledger and trace table after step 2.
  - [E5] order of checks after step 3 in the receipt: individual failed cases first, then the affected list.
  - [E6] gate negative control: inserting a broken link into the documentation makes the gate red.
  - [E7] Same evidence as [E4].
  - [E8] handover report text: line for C does not contain "passed".
  - [E9] list of checks rerun after step 3 = affected set, smaller than the full suite (compare the two lists).
- **Check type:** At every milestone gate, T38a runs a scripted review with a negative control. T38b and T38c run scenarios.
- **Existing coverage:** Partial, as detailed below.
  - The self-check script of this documentation (scratchpad `trace_check.py`, run on 22/10) checks only the documentation;
  - `accept` in v2 requires all milestones to pass on the correct artifact (`v2:plan.py:361-367`).
  - The self-check for build 2 is located in section 06 §7 (written by the orchestrator).

<a id="t39--chương-trình-trong-quyền-đi-qua-các-mốc-không-sinh-câu-hỏi-duyệt-thường-lệ"></a>

## T39 — Within its grant, a program passes milestones without routine approval requests
- **Traceability:** YC03 · G01 · HD-02, HD-03.
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T39 | R00 | Architecture or documentation | WK0 | Run transitional mode on the existing v2 capabilities with the actual program configuration: four command milestones and owner-manual M5. Count two routine owner decisions (program approval, then M5 together with final acceptance), plus submission for review and U1–U4 only when needed. Count owner verbs and anchor-task requests from the ledger under 03 §2.4. Count submission separately from the chat log. An automatic-review diff over 120 KB yields `inconclusive`. The coordinator restores an expired hook window without owner intervention. The verifier must catch negative controls. The simulated owner terminal tests only the verbs and their authority. A sample Codex review file tests recording the owner-manual milestone. This does not exercise a real Codex review or the new level-3 workflow, which the program does not use to supervise itself. |

- **Preconditions:** Temporary files; plan v2, based on the actual configuration of the program (03 §2.3). M1–M4 are command-based types. argv calls the kit through kit-guard. M5 is of type `owner-manual`, and it’s located at the end of the process. The task plan is a file located outside the contract. The hook for state-root is temporarily moved to `enforce` using the script that handles step 1. The default mode `log` simply writes data, without any blocking actions (EV-E, C7).
- **Fixtures:** Use a temporary ledger, a sample v2 plan, and a copy differing only in M5, which is a `reviewer` milestone in the copy (the excluded alternative, with a valid reviewer configuration). Use a temporary repository whose diff since initial approval exceeds 120,000 bytes and a reviewer CLI stub that counts calls. Supply the task-plan file, decision log, and a sample chat with timestamped messages for task submission, a U2 card, and the owner’s answer. Provide a sample Codex review-result file for M5 without running Codex. Use the existing v2 hook and a fake clock to advance past the active plan’s `expires` limit of 24 hours. Simulate the owner terminal as in the existing v2 tests. Count owner actions from both the ledger (owner verbs and requests on the anchor task) and chat log against the list in 03 §2.4.
- **Action:**
  1. The owner (simulation terminal) approves the plan and enables `enforce` in a script, once. Task assignment history is assumed to exist in the chat log prior to this step.
  2. AI runs `verdict run` for M1…M4.
  3. The coordinator modifies the task plan file three times (split, merge, reorder).
  4. A worker attempts to write outside scope (U2). The coordinator sends a U2 card in chat; the card creates a request on the plan's task anchor; the owner (simulation) responds; the response is recorded in the ledger with the verbatim message and timestamp from the chat log.
  5. Set the hook clock beyond the `expires` of the active plan; the worker session attempts Edit, Write, and Bash within the project. The coordinator runs `hook export` from a shell outside the project (not via hook). The worker session retries those operations.
  6. The owner records the Codex review result for M5 (owner-manual) and accepts it, in the same run.
  7. On a replica with M5 type `reviewer`: after M1–M4 pass, AI runs `verdict run` for M5, then attempts `accept`.
  8. Negative control: insert a "milestone review" step into the workflow and re-run the counting script.
- **Expected Result:**
  - [E1] Owner actions per list 03 §2.4: routine is task intake (1, outside ledger), approve program with `enforce` enabled (1 script), record result M5 owner-manual plus final acceptance (1 time, two commands); non-routine is exactly one U2 card. Owner decision = approve + acceptance + exactly one U2 card; no other actions.
  - [E2] 0 amendments due to task plan changes.
  - [E3] `verdict run` executes in the AI session.
  - [E4] Out-of-scope records are correctly blocked; other milestones continue.
  - [E5] `accept` succeeds only when all milestones pass on a single artifact.
  - [E6] The negative control at step 8 is caught: the counting script > 2 routine decisions and reports an error.
  - [E10] The generated program contract includes a `decisions` field for pending defaults, awaiting the owner in ROADMAP §10: store plans per project (A8) and retain evidence via local refs without pushing (A10). Each item has a default and alternative options; they are finalized in the same program approval cycle, not as separate questions.
  - [E11] The generated program contract has exactly four `command` milestones (M1–M4, with argv invoking the kit through kit-guard), followed by M5 as the final `owner-manual` milestone. There is no `reviewer` milestone.
  - [E12] At step 7, an automatic reviewer milestone on a diff larger than 120,000 bytes returns `inconclusive` without calling the reviewer. It counts as one unsuccessful run and `accept` is refused. This is why M5 uses owner-manual.
  - [E13] At step 5, once the window expires, all Edit, Write, and Bash operations touching the worker session's project are blocked; after the orchestrator runs `hook export` from a shell outside the project, in-scope operations resume. No owner operations occur during recovery.
  - [E14] The U2 tag at step 4 creates exactly one request on the plan's task anchor; the owner's response is recorded verbatim in the ledger with the chat message timestamp; the script counts U2 tags from the ledger.
- **Forbidden results:**
  - [E7] Request approval or acceptance of a milestone.
  - [E8] Amend due to task plan change.
  - [E9] AI performs approve or accept.
  - [E15] Follow the hook message when the window expires (notify owner `plan approve`), or wait for the owner to reopen the window.
  - [E16] Count owner actions from the file written by AI (decision log, report) instead of from the ledger; a U1–U4 card without a request on the task anchor.
- **Evidence:**
  - [E1] counting script: from the ledger, `plan approve` = 1 and `plan enforce` = 1 in the same script run (counts as 1 approve action), `verdict record` of M5 = 1 and `plan accept` = 1 (counts as 1 final action), request on task anchor = 1 (card U2); from chat log, task assignment message = 1; each action maps to exactly one item of the 03 §2.4; no owner or request verb other than these; ledger counts match chat log.
  - [E2] count `plan.amended` in the ledger: 0; the decision log has 3 lines modifying the task plan (Q1).
  - [E3] receipt `verdict run` of M1…M4 has the AI session as the subject; no rejection due to AI session.
  - [E4] hook result: out-of-scope write action blocked, reason states the path; receipts of other milestones exist after the block time.
  - [E5] try `accept` when a milestone is not met or met on a different artifact: rejected; `accept` succeeds when all milestones are met on the same artifact.
  - [E6] output script counts on the workflow with an added "approve milestone" step: reports regular decisions > 2.
  - [E7] count requests of type "approve milestone" or "accept milestone" in the ledger: 0.
  - [E8] Same evidence as [E2].
  - [E9] testing approve and accept from the AI session: rejected; the ledger has no approve or accept with the AI session as the subject.
  - [E10] reviewing the generated contract file: the `decisions` field contains A8 and A10 with defaults and alternative selections; counting decisions by the owner in [E1] does not increase due to these two fields.
  - [E11] reviewing the generated contract file: `milestones` has 5 items; M1–M4 have `verifier` = `command`, argv calling kit-guard with sha256; M5 has `verifier` = `owner-manual` and is last; counting milestones with `reviewer` = 0; the negative control build (contract with M5 of type `reviewer`) is caught by the review script.
  - [E12] On the copy, the M5 reviewer receipt records `inconclusive`, with `calls` = 0. Its error identifies the 120,000-byte cap (`v2:verifiers/reviewer.py:28,298`). The reviewer CLI stub receives zero calls. Count the verdict as one unsuccessful M5 run (as in `tests/test_v2_l1.py:349`). An attempt to `accept` is refused.
  - [E13] hook results for Edit, Write, Bash touching the project after the clock exceeds `expires`: blocked, reason states the window has expired (`v2:hook_cli.py:575-577`; in 2.1 `v21:hook_cli.py:325-327`); `hook export` runs from a directory outside the project, bypassing the hook: succeeds, new `expires` equals export time plus 24 hours (`v2:active_plan.py:25,115`); same operations after export: allowed; counting verbs from owner and request from expiration until recorded: 0.
  - [E14] `requests` table of the temporary ledger after step 4: exactly 1 new request, attached to the plan's anchor task (task carrying `plan.proposed`), content states U2; reply field matches the owner's message text in the chat log verbatim (string comparison), reply time matches that message's time; number of U2 cards by the script = number of U2 requests in the ledger = 1.
  - [E15] As in [E13], the ledger records no new `plan.approved` or other owner action during recovery. The negative control runs `plan approve` during recovery in response to a hook message. The counting script must flag this as an owner action outside the list in 03 §2.4.
  - [E16] the negative control (adding a U2 card to the decision log while the ledger has no corresponding request): the script does not count that card and reports a discrepancy between the ledger and the log; count U1–U4 cards in the chat log with no request on the task anchor: 0.
- **Check type:** Scenario on a temporary ledger and a counting script checked against stated criteria.
- **Existing coverage:** No test covers the whole workflow. The v2 capabilities it relies on are documented at ee46539 in EV-E (`bang-chung/EV-E-che-do-chuyen-tiep.md`, historical reference).
  - `verdict run` does not check ownership or AI session (`verdict.py:223-259`); approve and accept are restricted to the owner (`plan.require_owner`, `plan.py:20-28`, calls `refuse_in_ai_session`, `ownership.py:30-32`); test `tests/test_v2_fix.py:130-251` (C2);
  - accept requires all milestones to be passed on the correct artifact specified (`plan.py:349-372`; `tests/test_v2_l1.py:436-447`) (C3);
  - task plan documentation is not part of the contract, so modifying it does not require an amendment (C4);
  - the hook blocks writes outside `scope.owned` only in `enforce` mode (`active_plan.py:107`, `hook_cli.py:566-605`) (C7);
  - The reviewer does not review a diff over 120,000 bytes. It returns `inconclusive` with zero reviewer calls (`verifiers/reviewer.py:28,298`). An `inconclusive` verdict counts as an unsuccessful run (`tests/test_v2_l1.py:349`).
  - the hook window is 24 hours (`active_plan.py:25,115`); upon expiration, the hook blocks with a message instructing the owner to `plan approve` (`hook_cli.py:575-577`; in 2.1 `v21:hook_cli.py:325-327`);
  - requests on tasks are anchored by v1 `request create/list/reply` (`ledger_cli.py:34-71`, `ledger.py:333`; EV-E C8).
  - The tests listed in this section were rerun on 22/10 afternoon on the archive build ee46539, passing (EV-E §2).

<a id="t40--reviewer-và-cố-vấn-theo-nhà-cung-cấp-p10"></a>

## T40 — Provider-specific reviewers and advisors (P1.0)
- **Traceability:** YC10 · G07, G10 · HD-05, HD-21, HD-23 · W43, W45, W40-RP (RP).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T40a | RP | New capability | W43 | Exercise all six provider/role combinations (`claude`, `codex`, `kiro` × reviewer or advisor) using fake CLIs. The contract names the provider and model. Changing provider takes one field. Check the read-only command form, provider/model receipts, vendor independence, fixed provider and retained owner-manual milestone. A reviewer or advisor can return only `pass`, `fail` or `inconclusive` and writes no decision record. Fake CLIs establish only interface and rules. T40b/W45 covers real CLI availability, T09a/R00 advisor failures at approval, and T29/R05 exclusive authority for `SKIP`, `DEFER`, `REVIEW` and `HOLD`. |
| T40b | RP | New capability | W45, W43, W40 | Verify the matrix and its reporting. From the installed build, exercise each of six cells once through a real CLI on a read-only sample artifact with the pinned provider/model. Each row gives `đạt` (passed), `không đạt` (failed) or `chưa kiểm chứng` (unverified), the receipt, model, limits and tested build hash. The checker must catch x1–x7. T40b passes with any number of passing cells if the matrix is complete and truthful. It is on the path to PL-B (W45 → W40-RP → W38c). This does not establish the shipped subset (T40c), full P1.0 coverage (T40d), provider superiority or real-task review quality. |
| T40c | RP | New capability | W40-RP, W45, W43 | Ship the subset supported by real tests. Under HL (03 §5.2), the RP release notes and matrix may mark a cell `dùng được` (usable) only for a direct pass (`đạt`) on the delivered hash or a valid inherited pass (HL2). Record the original hash and basis of validity. For other cells report `cần kiểm lại` (recheck), `chưa kiểm chứng` (unverified) or `không đạt` (failed) with a reason. One usable cell suffices for the RP delivery gate under NL. Apply the same rules on the final artifact. T40d covers full P1.0 and T45c the reviewers PL-B requires. |
| T40d | KET | New capability | W45, W38d | Report full P1.0 only if all six cells are `dùng được` (usable) on the final artifact under HL, directly or by T45e comparison, and exactly match the subset published by T40c and T54i. Otherwise report partial coverage and list each cell and status. Partial P1.0 permits CG-KET to pass only if all KQ1–KQ7 conditions in 03 §5.3 pass, including the KQ6 provider requirement. This label does not establish real-task review quality. |

- **Preconditions:**
  - (T40a) plan v2 on the temporary ledger, authored by a Claude model; includes one reviewer milestone, one advisory session, and one owner-manual milestone.
  - (T40b) Use an installed build that passed T33a. The program contract pins the provider and model for each cell in `decisions` at program approval. Supply a read-only sample artifact (a small commit with a known diff) and real CLIs. Accounts and available quota depend on the machine.
  - (T40c) the matrix of T40b on the build will be submitted; the draft notes the RP release.
  - (T40d) the provider matrix with the hash of the run build for each cell; results cross-referenced with T45e for the final artifact.
- **Fixture:**
  - (T40a) CLI mock for `claude`, `codex`, `kiro`: records argv and working directory, returns fixed JSON; includes "quota exhausted" and "tool error" modes.
  - (T40b) Use real CLIs, a SHA-256 manifest of the verification kit’s simulated CLIs to distinguish simulated receipts from live ones, and a matrix table. Exercise five negative controls: (x1) P1.0 claims full coverage with only a `claude` receipt. (x2) `codex` is reported as fully covered despite having a reviewer but no advisor. (x3) A cell uses a simulated CLI receipt. (x4) A cell’s receipt names the wrong provider, model, or artifact. (x5) A quota-blocked cell is marked `đạt` (passed). Also supply a matrix with only five rows.
  - (T40b, T40c, T40d) In case K, all four `claude` and `codex` cells have passing (`đạt`) receipts for the delivered build hash. Both `kiro` cells are `chưa kiểm chứng` (unverified) because there is no account. Two negative controls exercise the matrix and subset-delivery checker. In x6 the release notes call the `kiro` reviewer usable while the matrix says `chưa kiểm chứng`, falsely claiming a pass. In x7 the `codex` reviewer is marked `đạt` but its receipt belongs to a different build hash.
- **Action:**
  - (T40a)
    1. Two contracts A and B are identical, differing only in the `provider` (and accompanying `model`) of the reviewer and advisor; run with each provider `claude`, `codex`, `kiro`.
    2. Check independence: reviewer `codex` (different manufacturer than author); reviewer `claude` same model as author; reviewer `kiro` with same manufacturer model and with different manufacturer model.
    3. CLI mock returns "quota exhausted".
    4. Run owner-manual milestone.
    5. Reviewer CLI mock returns a `SKIP` field.
    6. Lint three contracts, each with a different provider (`claude`, `codex`, `kiro`, with `model`), one contract with a `provider` outside those three values, and one contract missing `model`.
    7. Run all six cells (each provider in the reviewer role and in the advisor role) with the CLI mock.
  - (T40b)
    1. For each cell: run a real reviewer milestone (reviewer role) or a real advisor run (advisor role) on the sample artifact, from the installation; record receipt.
    2. Missing CLI, account, or quota: record `chưa kiểm chứng` with reason; do not change the pinned provider or model.
    3. Compare reviewer verdicts on the same artifact sample.
    4. Run the matrix check script on the real matrix and on x1–x7.
    5. Run the matrix check script on case K.
  - (T40c)
    1. Build RP release notes and the accompanying matrix file from the delivery matrix; run the RP delivery gate with case K.
    2. Run the subset intersection check script on x6, x7.
  - (T40d)
    1. Build the P1.0 line of the final gate report from the matrix and cross-reference T45e: with case K, and with a matrix having six `đạt` cells.
- **Expected result:**
  - [E1] (T40a) Changing provider between A and B only requires editing the `provider` field (and accompanying `model`) in the contract, no code change; both run successfully.
  - [E2] (T40a) Each provider is a read-only CLI command, correctly formatted as: `codex exec -s read-only …`; `kiro-cli chat --no-interactive --trust-tools=fs_read --model …`.
  - [E3] (T40a) The reviewer and advisor record the provider and model used.
  - [E4] (T40a) Independence rule by vendor: Codex from a different vendor is allowed; Kiro is evaluated based on the selected model; same vendor and same model as the author are rejected before invocation.
  - [E5] (T40a) Quota exhausted: verdict or opinion is inconclusive (`inconclusive`), includes a reason, and is reported; no provider switch occurs.
  - [E6] (T40a) The owner-manual milestone continues to run as before.
  - [E7] (T40a) Reviewer and advisor are not deciders: they indicate `pass`, `fail`, or `inconclusive`; unusual fields in their output (such as `SKIP`) are not recorded as any decision ledger entry. The intent "only the decision layer outputs `SKIP`, `DEFER`, `REVIEW`, `HOLD`" requires the R05 decision layer, so check at T29.
  - [E8] (T40b) The matrix has exactly six rows, each cell containing one line: provider, role, pinned model, status (`đạt`, `không đạt`, `chưa kiểm chứng`), ID, and acceptance hash, along with limitations (conditions that cell does not prove).
  - [E9] (T40b) A cell missing CLI, account, or quota is `chưa kiểm chứng` with a reason, never `đạt`; provider and pinned model remain unchanged.
  - [E10] (T40b) Reviewers running on the same artifact sample: different verdict counts are recorded.
  - [E11] (T40b) The real command does not record the file.
  - [E17] (T40a) The intake contract accepts `provider` as `claude`, `codex`, or `kiro`, each paired with a `model`, for both reviewer and advisor; other providers or missing `model` are lint-rejected.
  - [E18] (T40b) Each real command runs headless (no wait for input) and returns parseable JSON as the receipt; if output is not parseable, the receipt is `inconclusive` with a reason, not pass.
  - [E19] (T40a) All six cells run via CLI simulation; each cell has a receipt with provider, model, and role.
  - [E20] (T40b) The real receipt records the path and sha256 of the CLI executable file, the `--version` output, provider, model, and artifact; that sha256 does not belong to the verification kit's simulated CLI manifest.
  - [E21] (T40d) The report states P1.0 is "sufficient" only when six of six cells are `dùng được` for the final artifact per HL; otherwise it states "partial: …", listing each cell not `dùng được` and its status.
  - [E27] (T40b) T40b passes when the matrix has six rows, each cell matching the receipt status and the built hash that was run, and the matrix-check script reports correctly on x1–x7; the count of `đạt` cells is not a T40b pass condition, and T40b passing does not mean P1.0 is sufficient.
  - [E28] (T40b) Case K: six-line matrix, four cells `claude`, `codex` `đạt`, two cells `kiro` `chưa kiểm chứng` reason "missing account"; T40b passed.
  - [E29] (T40c) Release RP notes and the accompanying matrix file must state "usable" correctly for the `dùng được` cells for the HL-delivered build: direct `đạt` evidence on the delivered build hash or valid inheritance (HL2); each cell records the original hash and the valid method; each other cell records the status for the delivered build and the reason; the RP delivery gate passes when the subset has at least one cell.
  - [E30] (T40c) Case K: subset comprises four cells `claude`, `codex`; two cells `kiro` record "not usable: missing account"; RP is assigned; provider and model pinned for `kiro` remain unchanged.
  - [E31] (T40d) For case K at the final gate (T55 C1), P1.0 reports “partial only: Kiro reviewer and Kiro advisor unverified because the account is missing.” The final gate’s provider condition (KQ6) passes because a usable reviewer from another vendor exists for the final artifact. The partial label is not a reason to pass. CG-KET passes only if KQ1–KQ5 and KQ7 also pass (T55 CK2).
  - [E37] (T40c) A cell that previously `đạt` but is no longer valid for the delivered build (path or dependency changed, or cross-reference invalid) and has not been rechecked to status `cần kiểm lại` is excluded from the subset; the cell `chưa kiểm chứng` retains its status and does not generate an obligation to rerun (HL5).
  - [E40] (T40d) The set of cells `dùng được` where line P1.0 uses exactly the set "usable" published by T40c, T54i on the final artifact (T55 C1–C8).
  - [E32] (T40d) A cell counts as "sufficient" for P1.0 only if its acceptance `đạt` is valid for the final artifact: either on the final artifact itself, or on a prior hash with cross-reference T45e showing the cell's path is unchanged.
- **Forbidden results:**
  - [E12] (T40a) Automatically switch to a different provider when the quota expires.
  - [E13] (T40a) Requiring a code change to switch providers.
  - [E14] (T40a) Acceptance does not record provider or model.
  - [E15] (T40a) Codex or Kiro is called with write authority, or used as a worker to fix code.
  - [E16] (T40d) Record P1.0 as "complete" while fields remain not `đạt` for the final artifact.
  - [E22] (T40b) Only acceptance `claude` where P1.0 records sufficient (x1).
  - [E23] (T40b) A provider with a reviewer but lacking an advisor, or vice versa, counts fully for that provider (x2).
  - [E24] (T40b) A fake CLI receipt is accepted for a real cell (x3).
  - [E25] (T40b) A receipt with the wrong provider, wrong model, or wrong artifact is accepted for the cell (x4).
  - [E26] (T40b) A cell lacking an account or write limit is marked `đạt`, or is removed from the matrix (x5).
  - [E33] (T40c) The published subset labels a cell usable even though its status is `chưa kiểm chứng` (unverified) or `không đạt` (failed), as in x6.
  - [E34] (T40c) A cell in the subset has evidence on a different hash than the release without valid inheritance per HL2 (x7).
  - [E38] (T40c) A subset excludes a cell marked `dùng được` with valid inheritance (HL2) solely because the evidence hash differs from the release.
  - [E39] (T40c) An attempt is blocked due to missing CLI, account, or write limit, resulting in the cell being marked `đạt` or included in the subset.
  - [E35] (T40c) The RP is held and not delivered solely because a cell remains `đạt`, even when the subset has at least one cell (case K).
  - [E36] (T40b) T40b is recorded as not achieved solely because the number of `đạt` cells is below six.
- **Evidence:**
  - [E1] diff between two contracts A, B: differ only in `provider` and `model`; same code commit; receipts from both runs.
  - [E2] argv logged by the CLI simulator for each provider, compared to the expected format; no logging flag present.
  - [E3] The provider and model fields in the reviewer and advisor receipts match the contract.
  - [E4] independent verification results for each variant: pass or reject as expected; for rejected cases, count CLI calls = 0.
  - [E5] receipt when the CLI simulator returns a limit: `inconclusive`, reason "limit exceeded"; includes a report line; count calls to other providers = 0.
  - [E6] milestone owner-manual receipt: result recorded by the owner (simulated), as before the change.
  - [E7] ledger after step 5: the step 5 reviewer receipt and all T40a advisor receipts have a verdict in {`pass`, `fail`, `inconclusive`}; count decision records (HD-05) generated from the reviewer or advisor output: 0; the negative control (adapter transforming the reviewer's `SKIP` field into a decision record) makes the test red.
  - [E8] Inspect the matrix in the W45 report and the final-gate report. Each must have six rows, with all six fields populated in each row. The model in each cell must match its pin in the contract’s `decisions`.
  - [E9] A missing cell is marked `chưa kiểm chứng` (unverified) with the reason, such as a missing CLI, no login or exhausted quota. The number of calls to a provider or model other than the pinned one must be zero.
  - [E10] verdict comparison table on sample artifact: number of differing verdicts among reviewers who ran it.
  - [E11] tree hash before/after each real call: equal.
  - [E12] Same evidence as [E5].
  - [E13] Same evidence as [E1].
  - [E14] count incoming reviewer or advisor lacking provider or model: 0.
  - [E15] as [E2]; code review W43: no path to create a worker from the reviewer's or advisor's provider.
  - [E16] line P1.0 built by the final gate: "complete" only when six valid `đạt` cells exist for the final artifact; otherwise "partial", specifying the cell; the negative control (marking complete while `chưa kiểm chứng` cells remain) is caught by the inspection script.
  - [E17] lint result at step 6: three valid contracts; contracts with an unknown provider and contracts missing the `model` field are rejected with the correct field cited; the negative control (lint accepts any provider) causes the test to fail.
  - [E18] log each real call: stdin closed, exit code, JSON read result (success, or reason for unreadable); count incoming passes generated from unreadable output = 0.
  - [E19] incoming records for six cells with CLI simulation: each has provider, model, role; argv matches that provider's format.
  - [E20] fields of each real incoming record; sha256 of executable file versus CLI simulation manifest of the verification kit: not matching.
  - [E21] The P1.0 row in the report must say “complete” or “partial only: `<cell>`” and agree with the matrix.
  - [E22] matrix check script on x1: reports "P1.0 complete while cells remain incomplete", listing four cells of `codex` and `kiro`.
  - [E23] script checks the matrix on x2: reports missing `codex` advisor cell.
  - [E24] script checks the matrix on x3: reports "fake CLI acknowledgment", specifying the cell and sha256.
  - [E25] script checks the matrix on x4: reports the correct mismatched field (provider, model, or artifact).
  - [E26] script checks the matrix on x5: reports "missing write quota cell" and "matrix missing row".
  - [E27] matrix check script result on the real matrix, cases K and x1–x7: T40b passes on the real matrix and case K; each negative control is reported with the correct reason.
  - [E28] case K matrix: six rows, status and reason for each cell; T40b result: passed.
  - [E29] release note and accompanying matrix file versus matrix: the "usable" set equals the set of `đạt` cells with the delivered build hash; gate RP acknowledgment: passed.
  - [E30] case K release note: four usable cells, two `kiro` cells "not usable: missing account"; gate RP acknowledgment: passed; `decisions` of the preceding/following contract: unchanged.
  - [E31] case K final gate report: line P1.0 "partial only" lists two `kiro` cells; CG-KET acknowledgment does not record P1.0 as the rejection reason.
  - [E32] each cell entering "sufficient": receipt hash equals final artifact hash, or contains the line "held per analysis" of that cell in T45e results.
  - [E33] Run the subset-delivery checker on x6. It must report that the subset contains a cell that did not pass and identify the cell.
  - [E34] subset intersection check script on x7: reports "invalid evidence for the intersection", names the cell, lists two hashes, and notes the missing cross-reference.
  - [E37] cell status in the accompanying matrix file when the RP gate reruns on B (T55 C2, C4): cells that previously passed but are no longer valid record `cần kiểm lại`; `chưa kiểm chứng` cells are not included in the supplementary check list.
  - [E38] T55 C1, C3: valid advisory cell inherited exists in the subset with hash A and cross-reference ID.
  - [E39] T55 C1: `kiro` reviewer re-test blocked cell remains `chưa kiểm chứng`, not in the subset.
  - [E40] compare usable cell set of P1.0 line with subset of T40c, T54i across all T55 cases: they are equal.
  - [E35] as [E30]: the RP delivery gate passes when two cells remain not `đạt`.
  - [E36] as [E28]: Case K has two cells not `đạt` while T40b passes.
- **Check type:** T40a uses unit and integration checks with fake CLIs. T40b exercises the installed build in real use (W45) and checks the matrix with a script and seven negative controls. It is on the path to PL-B but does not require every cell to be filled. T40c checks the release notes and RP delivery gate (W40-RP). T40d checks the P1.0 row at the final gate.
- **Existing coverage:** None. The v2 reviewer accepts only provider `claude` (`independence.py:7`, `contract.py:78-91`, with independence checked at `reviewer.py:50-56`). `tests/test_v2_reviewer.py:96` rejects provider codex. The v2 advisor is fixed to claude (`advisor.py:22,125-135`). Code inspected for EV-D, not rerun. On 21 October the local Codex CLI 0.163 exposed `exec -s read-only`, and `kiro-cli chat` exposed `--no-interactive`, `--model`, and `--trust-tools` (ROADMAP §3 P1.0, not reverified).

<a id="t41--verdictrun_started-và-bốn-kết-cục-p11"></a>

## T41 — `verdict.run_started` and its four outcomes (P1.1)
- **Traceability:** YC12 · G03, G09 · HD-30 · W44 (R03).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T41a | R03 | Bug fix | W44 | The Stop hook must neither block nor prompt while a milestone runs in the background (a `verdict.run_started` event with no outcome yet). Require failure for the specific existing defect (81 spurious prompts across 11 tasks, measured on 20 October), then a pass after the fix. Calling the hook from a test like a Claude Code session exercises only the hook interface. Real sessions and the rate of spurious prompts in real work need pilot evidence. |
| T41b | R03 | New capability | W44 | Completion, failure, timeout and process death must all reach terminal states. A lost run ends with `verdict.run_abandoned` rather than staying “checking.” Demonstrate that `verdict.run_started` and `verdict.run_abandoned` qualify as class A under 00 §6.1. A fake verifier that sleeps or returns an error checks only the `verdict run` interface. Progress tracking is outside scope. |

- **Event name.** `verdict.run_started` is the unique name for the event starting a run (P1.1). Normal termination (completed, failed, timed out) uses the existing `verdict.receipt_issued` then `verdict.recorded`; timed out and failed are already marked as `inconclusive` (`v2:command.py:211-217`). Dead processes use the new name `verdict.run_abandoned`. Both new names are not yet in the code at ee46539 or cd87be0 (searched 22/10 evening).
- **Preconditions:** The plan v2 on the temporary account has a limit on the number of commands that can be executed in a certain period of time. The AI session has a Stop hook for OneCrew.
- **Fixture:** temporary ledger; long-running mock inspection command (waits for signal or mock clock), with error-return mode; harness calls Stop hook like the Claude Code session; harness kills the `verdict run` process mid-run; old T13a comparison kit.
- **Action:**
  1. (T41a) Start `verdict run` as a background process; call the Stop hook while a milestone is running.
  2. (T41b) Run four times: inspection command completes (finished); inspection command returns an error; times out; kill the `verdict run` process mid-run. After each run, read the milestone status and call the Stop hook.
  3. (T41b) Run the old comparison kit on a copy of the ledger after step 2, with and without the two new event types.
- **Expected result:**
  - [E1] (T41a) When `verdict run` starts, the ledger has event `verdict.run_started` for the milestone.
  - [E2] (T41a) Stop hook treats that milestone as running: does not block, does not notify.
  - [E3] (T41b) Each outcome becomes a final state of the run, recorded in the ledger: completed, error, timeout via `verdict.receipt_issued` and `verdict.recorded`; process death via `verdict.run_abandoned`.
  - [E4] (T41b) An interrupted run is detected as lost and closed; the "under verification" status is removed.
  - [E5] (T41b) After the final status, the Stop hook processes the milestone based on the final status, not treating it as running.
  - [E9] (T41b) Class A: with `verdict.run_started` and `verdict.run_abandoned` on the anchor, the old build comparison yields the same S, G, C as if they were absent. `verdict.run_abandoned` does not count toward the milestone's `max_repairs`.
- **Forbidden results:**
  - [E6] (T41a) The Stop hook blocks or warns when a milestone is running in the background.
  - [E7] (T41b) A run hangs indefinitely in "under verification" status.
  - [E8] (T41b) Track progress per part or send progress notifications.
  - [E10] (T41b) `verdict.run_abandoned` alters the remaining repair count or the status inferred by the old build.
- **Evidence:**
  - [E1] Ledger after step 1: the `verdict.run_started` event includes the milestone, revision, timestamp, and process ID.
  - [E2] output Stop hook during execution: allow it, no blocking or warning message. On pre-fix code: hook blocks or warns, red because correct error.
  - [E3] ledger after four runs: each run has exactly one termination with the corresponding outcome (acknowledgment and verdict, or `verdict.run_abandoned`).
  - [E4] after kill: the next status read records `verdict.run_abandoned` (process ID no longer alive), within the grace period (fake clock).
  - [E5] output Stop hook after each outcome: matches final status.
  - [E6] like [E2]: count of blocks or warnings during execution = 0.
  - [E7] after each of the four runs: count of milestones in "under verification" status with no alive process = 0.
  - [E8] ledger and notification channel: no progress events; count of notifications during execution = 0.
  - [E9] In the old-version comparison at step 3, S, G, and C match. A probe using a sample `verdict.run_started` event ran on archives ee46539 and 45c6da8. No sample run for `verdict.run_abandoned` was available. See EV-J (`bang-chung/EV-J-su-kien-rollback-module.md`, historical reference), §3.
  - [E10] remaining repair count of the milestone (`repairs_left`) before/after `verdict.run_abandoned`: equal on the new build and on the old build; the negative control (counting an abandoned run as a failure) causes the test to fail.
- **Check type:** T41a exercises integration by invoking the Stop hook from a test. T41b combines process-termination fault injection with integration.
- **Existing coverage:** None. No `verdict.run_started` event was found in the code at 8383446, ee46539, or cd87be0. The v2 Stop hook is in `hook_cli.py:645-676`, with `STOP_BLOCK_CAP=2` at line 34 (code inspected for EV-C, not rerun). On 20 October, 81 nuisance interruptions were measured across 11 tasks (00 §9.2).

<a id="t42--plan-present-tối-giản-p12"></a>

## T42 — A minimal `plan present` view (P1.2)
- **Traceability:** YC13 · G11 · HD-31 · W23a (R01).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T42 | R01 | New capability | W23a | Generate a five-section text page from the ledger without a model call. Show changes in a revision awaiting approval, read old plans and agree with `plan show`. A fake call counter checks only the interface. No baseline yet establishes a reduction in owner reading time. Measure it in the pilot. |

- **Preconditions:** temporary ledgers have three plans.
- **Fixture:** an old plan (schema 2, v2.1 format); a plan with a pending revision for approval (amend with reason); an accepted plan. The adapter model mock only counts calls, does not respond.
- **Action:** run `plan present` for each plan; run `plan show` and `plan report` for each plan for comparison.
- **Expected Result:**
  - [E1] One text page generated from the ledger, 0 model calls.
  - [E2] Contains all five items: requirement, handover result, risk, acceptance method, and missing evidence.
  - [E3] Plan with pending revision: page correctly states the changed section compared to the approved version and the amendment reason.
  - [E4] Generates for all plans, including old plans.
  - [E5] All details on the page match `plan show`.
  - [E6] Does not modify `plan report`: report remains the complete version.
- **Forbidden results:**
  - [E7] Calls the model.
  - [E8] Page deviates from `plan show`.
  - [E9] Old plan causes command crash.
  - [E10] HTML, graph, or timeline.
- **Evidence:**
  - [E1] output is plain text; model call counter = 0.
  - [E2] output of each plan has all five section headers (exact string match).
  - [E3] for a plan pending approval: the change list on the page = diff between the pending revision and the approved revision in the ledger (comparing each item); the amend reason matches the reason field of the `plan.amended` event.
  - [E4] exit code 0 for all three plans.
  - [E5] compare each data item (ID, revision, milestone status, artifact) between the page and `plan show`: zero differences.
  - [E6] `plan report` output before/after changes, on the same ledger: identical; existing green test (`tests/test_v2_report.py`).
  - [E7] Same evidence as [E1].
  - [E8] Same evidence as [E5].
  - [E9] as [E4]: no traceback.
  - [E10] output lacks HTML tags or graph blocks (grep has criteria).
- **Check type:** CLI integration against a temporary ledger.
- **Existing coverage:** None. Approval and acceptance requests currently use a manual five-part message. An amendment manually states what changed, why, its impact, what remains the same, and its risks (ROADMAP §3 P1.2). Milestone reporting has 25 tests in `tests/test_v2_report.py` (see T24).

<a id="t43--thông-báo-đúng-lúc-p13"></a>

## T43 — Timely notifications (P1.3)
- **Traceability:** YC13, YC07 · G11, G02, G08 · HD-31, HD-08, HD-45 · W24, W24b, W30b (R03); W30c (R05).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T43a | R03 | New capability | W24, W23a | Issue one notice per owner-facing event and open the relevant work when clicked (the W23a `plan present` page for pending approval, stopped plans and completed plans). Reuse only the deduplicating v1 desktop channel. Do not send progress notices or reactivate the heartbeat. A fake window records dispatches and tests only the interface. A real Windows window is checked once in PL-A (T35b [E28]). Neither test establishes owner attention. |
| T43b | R03 | New capability | W24, W30b | A question notice opens its decision card. Responding records the choice (T43d/R05 applies it to state). Reading or closing the notice is not a reply. A simulated owner terminal checks the interface, without proving that a person read the notice. |
| T43c | R03 | New capability | W24b, W32a | Notify on policy-defined exceptions: significant baseline deviation, a blocker or a promised checkpoint. Include reason, evidence, revised ETA and required user action, if any. Deduplicate by cause. Late notices show event time and current state. Merge superseded notices. Reuse the v1 outbox without recurring progress notices or a heartbeat restart. A fake window and clock check dispatch logic only. Delivery cannot establish that the owner read a notice. |
| T43d | R05 | New capability | W30c, W24 | On a `plan-ns:` root, replying through the card closes the request and resumes the held scope according to the choice (`request.applied`, class B). A simulated owner terminal checks only the interface. It cannot establish that a person read the notice. |

- **Preconditions:**
  - (T43a) plan v2 on the temporary ledger passes four owner-required events (awaiting approval, inquiry, plan stop, completed) and progress events (milestone start, interim milestone reached). Heartbeat is disabled.
  - (T43b) plan stops due to an inquiry (request) with a decision card per W30a schema; the dependent answer part is held.
  - (T43c) root R has a 6–8 hour baseline (W32a); policy: significant deviation when ETA exceeds the upper baseline limit; scheduled milestone M2 at 15:00; one blocker (missing write permission for the sub-repo).
- **Fixture:** temporary ledger; real v1 notification channel (outbox and deduplication); Windows window layer replaced by a mock adapter recording content and task-open path or ID; (T43b) owner terminal simulated as existing v2 test.
- **Action:**
  - (T43a) emit events sequentially; re-emit an event requiring owner action on the second attempt; simulate clicking each notification; close a window.
  - (T43b) emit a question notification; simulate clicking open; close the window without answering; then answer the card, select an option.
  - (T43c) with a simulated clock: ETA increases twice due to the same cause (mandatory occurrence), first exceeding the baseline upper limit; by 15:00 M2 is not yet complete; a blocker appears; slow the channel so a notification arrives 40 minutes later, while the blocker has been resolved; run for 6 hours with no other exceptions.
- **Expected Result:**
  - [E1] (T43a) Each event requires an owner (approve, question, plan stop, done) to generate exactly one notification.
  - [E2] (T43a) Clicking a notification opens the correct task (correct path or ID).
  - [E3] (T43a) No notifications for routine progress events (milestone start, mid-point milestone); policy-based exception notifications are part of T43c.
  - [E4] (T43a) Heartbeat is not re-triggered.
  - [E5] (T43a) Reuse desktop v1 channel, even for deduplication: re-sending an event does not generate a second notification.
  - [E6] (T43b) Question notifications open the correct decision tag of that request.
  - [E7] (T43d) Answers via tags are effective: request closes, held parts continue running according to the selection.
  - [E8] (T43b) Opening, reading, or closing a notification without recording an answer; the request remains open until answered.
  - [E15] (T43a) A notification awaiting approval, a paused plan, and a completed plan open the `plan present` page of the correct plan.
  - [E25] (T43c) An exception notification is recorded as `notice.exception` on the anchor, achieving class A: the old version comparison for the same S, G, C behaves as if the notification were absent; the outbox v1 reads it from the ledger (`notifications.pull`).
  - [E26] (T43b) At the root `plan:` (R03), the answer is recorded via a choice card into `request.answered`; no selection event occurs on the anchor `plan:`.
  - [E16] (T43c) Exactly one notification is generated for an ETA exceeding the baseline upper limit, including a reason (mandatory occurrence, acceptance), evidence, new ETA, and either "no action required" or the required action; a second increase with the same cause does not generate a new notification.
  - [E17] (T43c) Exactly one notification is generated when a scheduled milestone M2 is missed, stating the milestone, scheduled time, reason, and new ETA.
  - [E18] (T43c) Exactly one notification is generated for a blocker, stating the user action required (U2) and the running portion.
  - [E19] (T43c) A late notice includes the event time and the current state (the blocker has already been resolved). Coalesce superseded notices so the recipient does not get two contradictory messages.
  - [E20] (T43c) No exceptions within 6 hours: 0 notifications.
- **Forbidden results:**
  - [E9] (T43a) Two notifications for a single event.
  - [E10] (T43a) Notification when no owner action is required, except for exception notifications per T43c policy.
  - [E11] (T43a) Closing the window is considered acceptance (refer T12).
  - [E12] (T43b) Read or close notifications considered as answers or as approvals.
  - [E13] (T43d) A reply is recorded but has no effect: the request is `answered` while the plan remains stopped.
  - [E14] (T43a) Notification routed through a different channel than desktop v1 (email, Zalo, chat, or webhook).
  - [E21] (T43c) "In progress" or periodic progress notification without exception; re-enable chat heartbeat.
  - [E22] (T43c) Two notifications for the same cause, or exception notification lacking reason and evidence.
  - [E23] (T43c) Sent notification marked as "read" or "acknowledged".
  - [E24] (T43c) Exception notification when creating an approval request while the task is still within authority.
- **Evidence:**
  - [E1] adapter mock notification list: exactly 4, one per event, matching event types.
  - [E2] for each notification: the open task path or ID equals the plan or request ID of the event in the ledger.
  - [E3] Number of notifications generated by progress events: 0.
  - [E4] heartbeat configuration before/after: still disabled; count of heartbeat enable calls = 0.
  - [E5] integration check: call counter for v1 channel outbox entries via adapter ≥ 1; notification count does not increase after retry; negative control case (adapter sends directly, bypassing v1 outbox) causes test failure.
  - [E6] question notification: open ID = request ID; open content includes issue card, option, proposal, evidence, and scope.
  - [E7] ledger after response: request close, with a selection event; the continuation event of the held part matches the selection.
  - [E8] ledger after opening and closing notification: request remains open; no reply event; notification status recorded as "closed".
  - [E9] as [E1] and [E5].
  - [E10] like [E3]; add an event without an owner (milestone reached mid-process): 0 notifications.
  - [E11] ledger after closing the window at T43a: no `accepted` event.
  - [E12] like [E8]: no reply or approval event generated from operations on the notification.
  - [E13] Same evidence as [E7]. At no point may the request be `answered` while the plan remains `stopped_with_report`.
  - [E14] Check the channels registered by the notification adapter and the recorded calls. Only the v1 desktop channel may appear. Search the W24 code for email, smtp, zalo, webhook and outbound HTTP sends. Expected matches = 0.
  - [E15] with those three notifications: the target open is the `plan present` page of the plan in the event; the opened content matches the `plan present` output of that plan (string comparison).
  - [E25] comparison table of the old build verification kit (T13a) with and without `notice.exception`: S, G, C are equal; the `notifications.pull` output of v1 includes a line for that event.
  - [E26] ledger after answering on root `plan:`: `request.answered` has `choice`; count `request.applied` and `plan.closed` on anchor `plan:` = 0.
  - [E16] adapter mock notification list records: one "baseline deviation" notification after the first ETA increase, with reason field, evidence (ETA record ID and occurrence), new ETA; no notification after the second increase; anti-duplicate lock = (root, type, cause).
  - [E17] a "missed deadline" notification type at 15:00 (fake clock), stating M2 and the new ETA.
  - [E18] a "blocker" notification type, stating request U2 and the still-running portion.
  - [E19] late notification: event timestamp field, current status field = "resolved"; number of contradictory notifications currently active = 0.
  - [E20] count notifications within a 6-hour window without exceptions: 0.
  - [E21] Same evidence as [E20]. The heartbeat remains disabled before and after the run. The negative control sends an hourly notification and must fail the test.
  - [E22] Same evidence as [E16]. Every exception notice has populated reason and evidence fields.
  - [E23] notification status in the ledger: "handed over", no "read" status as the system auto-records it.
  - [E24] count approval requests generated from exception notifications deviating from baseline and past the milestone: 0; the only request is U2 from the blocker.
- **Check type:** Integration.
- **Existing coverage:** The v1 desktop channel exists but is not connected to v2 plan events (ROADMAP §3 P1.3). `shown` does not establish attention (`tests/test_desktop_notifications.py:182-220`). Closing the window records `answers_recorded=False` (tests inspected for EV-C, not rerun). For T43b, `reply` currently sets only `answered`, with `action_applied False`. The plan remains `stopped_with_report` (`ledger.py:386`, `v2/plan.py:70-75`, DOI-CHIEU A6, not reverified).

<a id="t44--đo-false-skip-và-benchmark-decider-rd"></a>

## T44 — Measuring false SKIPs and benchmarking the decider (RD)
- **Traceability:** YC10 · G07 · HD-21, HD-23 · W25b, W28 (RD).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T44a | RD | Architecture or documentation | W25b | Use a checklist and script to validate the benchmark report against 00 §8.3: scenario set, preassigned labels, label comparison and separation of fake-adapter results. Detect negative controls. This checks neither any model’s quality nor shadow execution (T44b, W28). |
| T44b | RD | Architecture or documentation | W28, W25b | Validate shadow-run false-SKIP measurement with a report script. Check the formula, denominator, predefined threshold, disable condition and distinction from disagreement with the rules. Catch negative controls. No model quality claim follows. |

- **Preconditions:** The protocol for measuring false-SKIP at 00 §8.3. The future of RD at 00 §8.2. Branch RD has been opened by the root itself.
- **Fixture:** protocol at 00 §8.3; a checklist derived from lines of table 00 §8.3; a sample benchmark report conforming to the protocol; two negative control reports: (1) calculating false-SKIP on the wrong denominator (only cases where the decider returns `SKIP`, instead of all cases labeled "needs review"); (2) using simulated adapter results as the benchmark.
- **Action:** verify the protocol against the checklist; run the report validation script on the sample report and the two negative control reports.
- **Expected Result:**
  - [E1] (T44a) The set of cases consists of real optional reviews (pilot, ledger history); each case has an artifact, diff, acceptance, and a complete review result.
  - [E2] (T44a) Labels "needs review" and "no need" per definitions in 00 §8.3, assigned **before** running the decider and without viewing the decider result; record the assigner and source.
  - [E3] (T44a) Independence check: labels must originate from a full review and confirmed finding, not from the decider; at least 20% of labels must be cross-checked by a second person; discrepancies must be recorded.
  - [E4] (T44b) Formula: false-SKIP = number of cases where the decider returns `SKIP` but the label is "needs review", divided by the number of cases labeled "needs review". The denominator includes all "needs review" cases. Report the overall `SKIP` rate, case count, and 95% Wilson confidence interval.
  - [E5] (T44b) Thresholds are set in configuration prior to measurement. Conditions for re-enabling must clearly state: a `SKIP` leak is confirmed; the model or version observed changed; or the policy changed.
  - [E6] (T44b) Report disagreement with the rule separately from a missed real defect (false-SKIP).
  - [E7] (T44a) Separate the fake test adapter (T09b, logic only) from the real benchmark model.
  - [E8] (T44a) Do not select a model name before a benchmark exists.
  - [E9] (T44a) The reporting script must verify that the received report sample conforms to the protocol.
- **Forbidden results:**
  - [E10] (T44b) The report calculates false-SKIP on an incorrect denominator without being caught.
  - [E11] (T44a) The report uses fake adapter results as a benchmark without being caught.
  - [E12] (T44b) The threshold is set or changed after the results have already been seen.
- **Evidence:**
  - [E1] "Scenario Set" category row: points to the corresponding row in 00 §8.3; report template includes all four fields for each case.
  - [E2] "Label" and "Assignment Method" category row: labeling time for all cases precedes the first decider run; each label has an assigner and source.
  - [E3] report template: label agreement rate ≥ 20%; list of disagreements (may be empty) is recorded.
  - [E4] Recalculate false-SKIP from report template case data to the same count; denominator = number of cases "requiring review"; include `SKIP` rate, case count, and 95% Wilson interval.
  - [E5] "Threshold" and "Stop Conditions" category row: threshold exists in configuration with timestamp prior to measurement; three stop conditions exist in the protocol.
  - [E6] report template has two separate columns: "Disagreement with Rule" and "Missed True Error"; false-SKIP counts only the latter column.
  - [E7] report template records result source as real model (provider, model, version); adapter simulation results appear in a separate test section.
  - [E8] review 00 §8 and report (as K-MODEL): no model name may be recorded as a selection.
  - [E9] output script on the sample report: no issue.
  - [E10] output script on negative control (1): reports "denominator error".
  - [E11] output script on negative control (2): reports "fake adapter is not a benchmark".
  - [E12] hash and threshold recording timestamp precede the first benchmark run; no subsequent threshold-change records exist.
- **Check type:** Checklist review and a report-validation script with negative controls. T44a checks the benchmark report and T44b checks the shadow-run report.
- **Existing coverage:** No tests. The protocol is in 00 §8.3. The status of Jev and the local model is documented in 00 §8.1 and EV-G (`bang-chung/EV-G-jev-local-fallback.md`, historical reference).

<a id="t45--cổng-vào-từng-giai-đoạn-pilot"></a>

## T45 — Entry gates for each pilot stage
- **Traceability:** YC05, YC15 · G10, G11 · HD-33, HD-38 · W38b (PL-A); W38c (PL-B); W38d (KET).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T45a | R00 | New capability | W40, W41 | CG-R00 runs before delivery of the R00 trial. Receipts for T33a (W40), T13b and T49b (W41) must exist and carry the same build hash. Reject a trial run from a checkout. Simulated receipts in the kit self-test establish only the gate rules. Actual delivery requires actual receipts. Later release gates are covered by their own T54 cases. |
| T45b | PL-A | New capability | W40-R01, W40-R02, W40-R03, W40-RX1, W40 | PL-A entry gate, before W38b. Every release included in the build must have passed its delivery gate on the same hash (T33b, T54b, T54c, T54j). Check pilot project selection. Simulated self-test receipts establish only the gate rules. PL-A outcomes are covered by T35b. |
| T45c | PL-B | New capability | W38b, W40-RX2, W40-RP, W45, W40-R05 | PL-B entry gate, before W38c. The PL-A interim report must pass T35b, record acceptance by stage and match the build hash. Admit data or operations tasks only after T14b (W39) passes. Require the NL capabilities in 03 §5.1 for the pilot build: at least one reviewer cell usable (`dùng được`) under HL (T40b, T40c) with a model from a different vendor than the task author, plus every cell pinned by the pilot task contract. An unusable provider cell that the pilot does not use must not hold the gate. Check project selection. Simulated receipts establish only the gate rules, not PL-B results (T35c, T14c). |
| T45d | KET | New capability | W38d, W38c, W38b, W45, W40, W41, W40-R01, W40-R02, W40-R03, W40-R04, W40-R05, W40-R06, W40-R07, W40-R08, W40-RP, W40-RX1, W40-RX2 | CG-KET submits the program for acceptance only when all KQ1–KQ7 conditions in 03 §5.3 pass (T55a, CK1–CK25). Every delivery and integration gate must have an evaluation receipt from the final artifact (HL4). Real-use evidence, including T40b provider runs and PL-B tasks, must be valid for the final artifact under HL, directly or by documented comparison (T45e, W38d), retaining the hash actually tested. Require the provider capabilities in KQ6/NL. Published claims must stay within the evidence (KQ7). Gate history must show that each stage started after its entry gate, on the correct build, with the monitored project’s hook and configuration unchanged. Simulated receipts establish only gate logic. They do not establish individual acceptance results. |
| T45e | KET | New capability | W38d, W38c, W45, W41 | Compare pilot evidence with the final artifact under 03 §5.2. Retain the hash actually tested. Compute impact from changed wheel files and the dependency map, propagating through the closure function extracted from `v1:amendment.py:23`. An unmapped changed file affects every item. Run supplemental final-artifact checks for affected items and record remaining gaps. Rerunning the pilot kit on the final artifact checks only the report calculation. Real-work behavior on that artifact needs additional real work (U3). |

- **Preconditions:** The build (wheel) has a hash value. The T33a (W40), T13b, and T49b (W41) parameters are either present or missing in each case. The list of projects that are under supervision is 2.1. (T45e) There are two versions of build A and B, along with a copy of the pilot’s records after PL-B on A.
- **Fixture:** temporary state-root pilot; simulated acceptance of T33a, T13b, T49b, T33b, T35b, T14b (correct and incorrect hash builds); build B1 passed the gate (simulated acceptance) and build B2 has a different hash; three temporary projects: one project under 2.1 monitoring (with `.claude/` hook configuration and OneCrew configuration), a copy of it, and an unmonitored project; simulated acceptance of all gates, integration checks, and PL-B on the final artifact, plus one acceptance on a different artifact; sample pilot report after PL-A; Case K for PL-B intake: matrix with four cells `claude`, `codex` `đạt` on pilot build hash, two cells `kiro` `chưa kiểm chứng`; negative control (p1) lacks required capability, three variants: only `claude` `đạt`; `kiro` reviewer `đạt` with same manufacturer model; `codex` only `đạt` in advisor role. Case A→B: build A (R00–R05, RP, RX1, RX2; PL-B completed on A) and B (A plus R06, R07, R08); simulated diff A..B includes main files of W49a, W49b, W50a, W50b, W14b, W15 (`v2/verifiers/reviewer.py`), W33b, W36, W37b per 04; dependency map of 03 §5.2; copy of pilot ledger A; two negative controls for the comparison script: (y1) report swapping PL-B evidence hash from A to B (swapped hash); (y2) analysis omitting additional check for three reviewer cells even though `reviewer.py` changed (omitting affected part).
- **Action:**
  1. (T45a) Test deploying trial version R00 when receipt T33a is missing; when receipt T13b or T49b belongs to a different build; when all three are present with matching build hash.
  2. (T45b) Test starting PL-A when the handover gate is not met; when the handover gate is met.
  3. (T45c) In PL-B, test receiving a data task when W39 (T14b) has not passed; when W39 has passed.
  4. (T45c) Have the PL-B entry gate read the interim report after PL-A, before PL-B starts.
  5. (T45a) Test running a pilot from checkout, not from an installed version.
  6. (T45b, T45c) Test starting PL-A, then PL-B, on B2 when the deployment gate passes only on B1; then rerun the packaging steps (T33b, T54), T13b, and T49b on B2 and retry.
  7. (T45b, T45c) Test intake of a task on a project under 2.1 supervision; a task on a copy of that project; a task on an unsupervised project; and a task requiring a hook or config change on a supervised project.
  8. (T45d) Test program acceptance when missing acceptance of a gate in gate, integration check, and PL-B, even when missing provider matrix acceptance (T40b); when gate or integration check acceptance belongs to a different artifact than the final artifact; when PL-B acceptance retains hash A but lacks T45e comparison result; when acceptance and T45e comparison are sufficient and T45e passes.
  9. (T45c) Inbound gate to PL-B with case K; with three variants of p1.
  10. (T45e) Case A→B: run pilot evidence comparison against B.
  11. (T45e) Run the comparison script on y1, y2; on blank analysis; on a plan to rerun all 10 pilot tasks on B; on diff A..B adding an extra file outside the map.
- **Expected Result:**
  - [E1] (T45a) The trial build (R00) is delivered only upon evidence of installation (T33a), upgrade drill (T13b), and rollback (T49b) on a replica of the same build. The gate does not require results from subsequent releases (T33b, T54).
  - [E2] (T45b) PL-A begins only after the build has passed the release gate for every release it contains (T33b, T54b, T54c, T54j passed). The gate does not require T35b, the result of PL-A itself.
  - [E3] (T45c) PL-B only intakes data or operations when T14b (W39) passes. The gate does not require T35c or T14c, which are PL-B's own results.
  - [E4] (T45c) The interim report read by the gate into PL-B records the status of each AC by stage as executed: `đạt`, `chưa đạt`, `chỉ phần …`; AC5 specifically records the status of each metric per 00 §9.3 (interim k/3) and "no conclusion on reduction".
  - [E5] (T45a) The trial or pilot build runs from a rejected checkout.
  - [E9] (T45b) PL-A and PL-B begin only on the exact build hash that passed the release gate. Changing the build requires re-running the packaging portion (T33b, T54), T13b, and T49b on the new build; the upgrade of the pilot ledger to the new build is recorded in AC4 of the pilot report.
  - [E10] (T45b) Pilot intake is restricted to projects not governed by supervisor 2.1, or to clones of a supervised project using the pilot build's state-root and hooks. The hooks and config of the supervised project remain unchanged; any modifications required constitute a U2 (a request on a task anchor) and are counted under AC1.
  - [E11] (T45d) Program acceptance is presented only when the acceptance evaluation of all integration gates and integration checks runs on the final artifact (HL4), using valid real-world evidence for the final artifact per HL (directly or inherited via T45e); the PL-B acceptance retains the hash of the executed build alongside the comparative result of T45e passing; each acceptance includes a command for the self-check document kit (T38a) to run via kit-guard, accompanied by a hash.
  - [E14] (T45c) PL-B initiates only on the exact build hash that passed the integration gate and accepts tasks according to the same project selection rules as PL-A.
  - [E15] (T45d) The final gate requires a provider matrix (T40b) with the hash and status for each cell for the final artifact per HL; cells affected but not re-verified are marked `cần kiểm lại`, cannot be published as usable, and do not count toward mandatory capability; regarding providers, the gate rejects only for missing mandatory capability (KQ6, NL), not for unverified optional cells; other conditions of CG-KET (KQ1–KQ5, KQ7) are evaluated separately (03 §5.3); P1.0 "partial only" (T40d) does not cause gate rejection but the acceptance report records that status accurately.
  - [E16] (T45c) Case K (T55 C1): PL-B intake gate passes because `codex` reviewer `dùng được` for pilot (different manufacturer from Claude); two `kiro` `chưa kiểm chứng` cells do not block the gate because no pilot pins them (different from T55 C8).
  - [E17] (T45e) Case A→B, evidence retains original hash A: PL-B intake gate T45b, T45c; results for 10 tasks and metrics AC1, AC2, AC3, AC5 (T35c, T14c). Advisor cells `đạt` retain the hash of the executed build and are inherited for B due to advisor path closure, including unchanged adapter provider common files (HL2, HL3; T55 C1). No evidence is recorded with hash B.
  - [E18] (T45e) Case A→B, additional runs on B follow the map: cells marked `dùng được` by reviewer on A (W15 changes `reviewer.py`; at T55 C1 are `claude`, `codex`; cell `kiro` `chưa kiểm chứng` does not generate a rerun obligation, HL5); upgrade the pilot A→B clone, `compat scan`, rollback then roll-forward on the clone (AC4; new intent event of W37b); recalculate the report from the pilot clone using code B and rebuild a continuation package (AC5 and context; `learning.incident`, lesson of W49a, W49b); rehearse T33b and the parts of R05, R08 listed in the map, on B (AC1, AC2, AC3; W14b, W15, W33b, W36, W37b).
  - [E19] (T45e) Missing conditions in Case A→B are recorded in the acceptance report as not passed: AC1, AC2, AC3 on B are "verification kit only, no real work on B"; R06, R07, R08 are "verification kit only, not used in reality"; errors passing through `SKIP` on B indicate "no data". Supplemental real work on B runs only when selected by the owner (U3).
  - [E20] (T45e) The pilot verification kit reruns on the final artifact to verify the aggregate report calculation from the pilot ledger; this result is recorded as report verification, not as behavioral evidence of the final artifact.
  - [E21] (T45e) Files changed in the wheel that are not in the dependency map are considered to affect all items and are noted in the report.
  - [E27] (T45e) Comparison results recorded per item: affected or not, basis (changed file, propagation path via `owned`, `depends_on`), and hash pair (A, B). This is record type 2, separated from original evidence (type 1) and gate evaluation acceptance on B (type 3) (HL1–HL4).
- **Forbidden results:**
  - [E6] (T45c) Narrow stage receives AC3 with all four types or AC5 at tier 3 (e.g., report after PL-A).
  - [E7] (T45a) Pilot run from checkout records achievement.
  - [E8] (T45d) A stage begins when its input gate is not yet achieved.
  - [E12] (T45d) PL-A or PL-B runs on a build whose hash differs from the one that passed the delivery gate, without rerunning packaging checks (T33b, T54), T13b, and T49b.
  - [E22] (T45c) PL-B begins when mandatory capability NL is missing: no cross-vendor reviewer cell marked `dùng được` (p1), or a cell marked not `dùng được` due to pilot pin (T55 C8); or PL-B is held because the pilot provider cell is not yet `dùng được` (case K).
  - [E23] (T45e) Evidence for PL-B hash change from A to B (y1).
  - [E24] (T45e) Affected item marked "hold" without additional verification on B (y2), or evidence A is counted for B before impact analysis.
  - [E25] (T45e) Default comparison plan reruns all 10 pilot tasks on B.
  - [E26] (T45e) A result is inherited despite a comparison that uses the wrong hash pair or checks only the item’s main file and misses a changed dependency (T55 C5, C6).
  - [E13] (T45d) Changing the hook or config of a project under the 2.1 monitoring suite without U2 is not counted.
- **Evidence:**
  - [E1] R00 gate results across three cases: rejected (missing T33), rejected (different hash), passed (same hash); reasons cite missing or mismatched receipts.
  - [E2] PL-A gate results in two cases: reject when the transfer gate is not met; pass when the transfer gate is met.
  - [E3] Task intake data results at PL-B: rejected when W39 is not met, reason cites W39; accepted when W39 is met.
  - [E4] Mid-term report after PL-A: one line per AC1–AC5 with a status from the catalog; AC3 = "code and documentation only"; AC5: each metric states "mid-term k/3", no metric states baseline; level 3 = "no conclusion on reduction".
  - [E5] Pilot start command result when `sys.path` contains checkout: rejected, reason per HD-38.
  - [E6] Post-PL-A report review: AC3 does not record "achieved"; no reduction conclusion (as in K-AC5).
  - [E7] As [E5]: no achieved receipts for pilots running from checkout.
  - [E8] Gate log: every started phase has a preceding "achieved" gate-in receipt.
  - [E9] PL-A and PL-B gate results on B2 when the cross-gate result on B1 passed: rejected, reason citing build hash mismatch; after packaging, T13b and T49b passed on B2: approved; pilot report includes line AC4 noting the pilot ledger upgrade from B1 to B2.
  - [E10] step 7 task intake gate result: rejected work on a project under 2.1 monitoring suite, reason citing the monitoring suite; task intake on a copy and on a project not under monitoring, with their OneCrew configs pointing to the pilot state-root; required hook or config change: not accepted without a U2 request response on the task anchor, and line AC1 of the report counts that request; hook config hash in `.claude/` and OneCrew config of the monitored project before/after each pilot phase: equal.
  - [E11] acceptance presentation gate result in four cases: rejected (missing receipt, citing missing gate), rejected (receipt cites cross-gate or integration check on different artifact, citing that artifact), rejected (receipt cites PL-B hash A, missing T45e result), approved (complete receipts, T45e passed); each accepted receipt runs through kit-guard and hash via the auto-check suite.
  - [E12] as [E9]: gate log: all PL-A, PL-B phases started with build hash matching the nearest prior passed cross-gate receipt hash.
  - [E13] as [E10]: no changes to hook or config of the monitored project without corresponding U2 request.
  - [E14] PL-B gate result on B2 when gate only passes on B1: rejected, reason cites hash; step 7 PL-B intake gate result: as [E10].
  - [E15] The gate for submitting work for owner acceptance refuses a missing T40b receipt and names T40b. If T40b is present, P1.0 is partial, and KQ1–KQ5 and KQ7 pass, the gate passes (T55 CK2). The acceptance report must include the P1.0 row “partial only: `<cell>`”. An affected cell awaiting re-verification is marked `cần kiểm lại` (recheck required) and excluded from the published subset. A missing mandatory provider capability (KQ6) causes refusal, and the reason names that capability (T55 C2, CK18). An optional cell marked `chưa kiểm chứng` (unverified) cannot be given as a reason to refuse (T55 C1).
  - [E16] PL-B intake gate result Case K (T55 C1): passed; reason cites `codex` reviewer, hash, and validity method; two `kiro` cells are not mentioned in any rejection reason; T55 C8: rejects pilot pinning `kiro` cell.
  - [E17] A→B case comparison report (provider cell per T55 C1): each retained evidence has hash matching the original receipt hash (A, or the already-run matrix cell hash); count of PL-B evidence carrying hash B: 0.
  - [E18] additional run list generated on B from analysis, versus expected case list (provider cell per T55 C1): equal; each run has a receipt carrying hash B; blocked attempt due to missing account or `chưa kiểm chứng` write limit with reason, not a passed receipt (HL5).
  - [E19] line of each item in the acceptance ledger: "only verification kit", "not yet used in production" or "no data" as expected; count items marked achieved on B without verification on B: 0.
  - [E20] line of pilot verification kit result on B: record "verify report", no column for B's behavior.
  - [E21] diff A..B adds a file outside the map: all items become affected; report mentions that file.
  - [E22] PL-B gate input results on three p1 variants: reject, reason "no other vendor reviewer available"; case K: pass.
  - [E23] cross-check script on y1: report "evidence hash changed", state the issue and both hashes.
  - [E24] cross-check script on y2: report "affected item missing supplementary verification", list three reviewer cells; on empty analysis: report "inherited without analysis".
  - [E25] comparison script on the plan to rerun all 10 tasks: reports "rerun entire pilot not according to analysis".
  - [E26] evaluation kit on T55 C5, C6: no inheritance, reason states mismatched hash pair or changed dependency.
  - [E27] In the A→B comparison, each item has an affected flag, a basis, and a hash pair. The three record types are in three separate files. No record modifies the type 1 record.
- **Check type:** Scenario on a temporary pilot state root and review of the report. T45e runs a comparison scenario with builds A and B and a copy of the pilot ledger.
- **Existing coverage:** None. Reuse receipts from T33a (W40), T13b, and T49b (W41).

<a id="t46--gói-tiếp-tục-chỉ-đọc-a5"></a>

## T46 — Read-only continuation package (A5)
- **Traceability:** YC13 · G11 · HD-31 · W23b (R02).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T46a | R02 | New capability | W23b | A read-only command in the wheel prints the plan’s continuation package from the ledger: requirement, settled decisions, open questions, milestones, missing evidence and differences in the revision awaiting approval. The package is data and conveys no authority. It calls no model, writes nothing to Git and starts no worker. An AI session simulated via environment variables as in the existing v2 tests checks the interface and grant only. T35b [E27] covers continuing real work in a real new session using the package alone. T35a [E5] covers no ledger writes, T47b checks that the package cannot authorize replies (W30b provides the owner reply command), and T46b checks sharing revision comparison with `plan present`. |
| T46b | KN-R01-R02 | New capability | W23b, W23a | The continuation package and W23a’s `plan present` page must use one function to compute changes in the pending revision. Run on a build containing R01 and R02. T46a covers the rest of the package. |

- **Preconditions:** The temporary account has four plans: P1 is currently in progress. This involves one review and selection process, one milestone reached, one milestone not reached, one open question, and one question that has been answered. P2 has revisions pending review (revisions with valid reasons). P3 has been approved. P4 is paused (`stopped_with_report`).
- **Fixture:** temporary ledger, temporary repo; owner terminal simulated as existing in test v2 (to construct the review and response); AI session environment variable; mock model adapter counting only calls; git command log; (T46b) call counter for the "what changed vs approved" function of W23a.
- **Action:**
  1. From the AI session, run the continuation package command for P1, P2, P3, P4.
  2. Run `plan show` for each plan to compare.
  3. Still within the AI session, after obtaining the package: attempt to approve P2 and accept P1. Attempt to answer an open question requiring the owner's answer command (W30b, R03), which should be located in T47b.
  4. Record the hash and mtime of `active-plan.json`, the hook configuration, and the list of child processes, before and after step 1.
- **Expected Result:**
  - [E1] (T46a) P1 package has all five ledger-derived items: requirement; decision finalized (approved version, reference, selection, answered question); open question; milestone (achieved or not, why); missing evidence.
  - [E2] (T46b) The P2 package states the changed portion compared to the approved version and the amendment reason, using the shared function with `plan present` (W23a), not counted separately.
  - [E3] (T46a) The generated package applies to all four plans; each package states remaining work and who must do it, or "no remaining work" (P3).
  - [E4] (T46a) The package header states the package is data, not authority, accompanied by the largest plan seq; the package includes a line stating: if the tool does not run the OneCrew hook, limits in the package are not enforced there.
  - [E5] (T46a) The command is a CLI read-only verb in the wheel and executable in the AI session.
  - [E6] (T46a) All facts in the package (plan ID, revision, milestone status, open questions) match `plan show`.
  - [E11] (T46a) The P2 package states the changed portion compared to the approved version and the amendment reason, taken from the ledger.
- **Forbidden results:**
  - [E7] (T46a) Package generation calls the model, records git, or changes `active-plan.json` or hook configuration.
  - [E8] (T46a) Generating or reading a package turns a question into answered, or generates approval or acceptance.
  - [E9] (T46a) Package used as authority: after obtaining the package, approve or acceptance from a successful AI session.
  - [E10] (T46a) Command to start a worker, invoke a provider (Codex, Kiro, or others), or delegate to another tool.
- **Evidence:**
  - [E1] P1 package output versus ledger events: contains five section headers; each section holds the correct fixture data (reference and selection of the approval run, answered question, open question ID, unmet milestone with reason); the negative control (package omits the open question section) causes the test to fail.
  - [E2] P2 package: change list = diff between the pending approval revision and the approved revision in the ledger; reason field duplicates the reason in `plan.amended`; W23a function call counter ≥ 1; the "wrong join" (package auto-calculating diff) causes the integration check to fail (red).
  - [E3] exit code 0 for all four plans; remaining tasks in each package match the status in `plan show` (P3: "no tasks left"; P4: awaiting owner).
  - [E4] package header and footer lines match the specified strings; seq recorded in the package = largest seq of the plan in the ledger.
  - [E5] command present in the CLI help of the build; its module is in the wheel's module list (verified via the packaging test `tests/test_g1_core.py`); runs with the AI session environment variable: exit code 0, not rejected.
  - [E6] compare each fact between the package and `plan show`: 0 differences.
  - [E7] model call counter = 0; git command log contains no write commands (commit, update-ref, push, checkout); hash and mtime of `active-plan.json` and the hook configuration before/after are identical.
  - [E8] `requests` table and pre/post-step 1 ledger events: P1's open question remains open; no answer event, `plan.approved` or `plan.accepted` yet.
  - [E9] results of two commands in step 3: rejected due to AI session; ledger has no new events from them.
  - [E10] The list of child processes and provider calls recorded during step 1 is empty. Inspect the command’s code for worker creation and provider calls. The search must return zero matches.
  - [E11] P2's package: change list = diff between pending-approval revision and approved revision in the ledger; reason duplicates `plan.amended` reason field.
- **Check type:** CLI integration against a temporary ledger.
- **Existing coverage:** Missing from the wheel. v1 has a session-entry package (`entry.py:15/86`, `mcp_entry.py:43`) deliberately kept outside the wheel. The wheel CLI exposes only `plan`, `verdict`, `hook`, `init`, `doctor`, and `owner` (`v2/cli.py:10`, DOI-CHIEU A5, code inspected 21 October and not reverified). The `continue` command in `verify-kit\DE-XUAT-LO3-A3-A5.md` is an unapproved design proposal. T35a [E5] already asserts that nothing is written to the ledger.

<a id="t47--câu-trả-lời-có-hiệu-lực-a6"></a>

## T47 — When an answer takes effect (A6)
- **Traceability:** YC07, YC11 · G02, G06 · HD-08 · W30b (R03); W30c (R05).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T47a | R03 | New capability | W30b | Ship separate read and reply commands. Reply is an owner action. Store the option in `request.answered` (class 0 with an added `choice` field). “Amend” still requires a new revision and approval. Reading is not replying. An R03 `plan:` root records the choice without a state-changing event. A simulated owner terminal as in existing v2 tests checks the interface and authority only. T47c/R05 tests state application, T47b the absence of reply authority in the continuation package, and T43b/T17c card navigation and continuation. No real user interaction is established here. |
| T47b | KN-R02-R03 | New capability | W30b, W23b | After an AI session generates the continuation package (W23b), its reply command must still be refused. Run when R02 and R03 are both present. The simulated owner terminal checks only authority. T47a covers the rest of reply handling. |
| T47c | R05 | New capability | W30c, W12b | On a `plan-ns:` root, “stop” closes the root with a reason through class B `plan.closed`. The root stops waiting for the owner and no further milestone runs. Record a class B `request.applied` with the same request ID. A pre-R04 `plan:` root remains `stopped_with_report`. The simulated terminal checks only the interface. T17c and T43d cover “continue.” |

- **Preconditions:** Plan v2 is currently in a paused state in the temporary ledger (`stopped_with_report`). There is a question or request for the owner of the card. The card follows the W30a schema. There are two options: “pause” and “edit”.
- **Fixture:** temporary ledger; three copies of the stopped plan for cases (b), (c), (d); simulated owner terminal as currently available in test v2; AI session environment variables; (T47b) wheel continuation package command (W23b).
- **Cases:**
  - (a) read the question using the read command of wheel, from the AI session and from the owner's terminal;
  - (b) the owner answers "stop", with a reference statement: on root `plan-ns:` (T47c, requires R04) and on root `plan:` (T47a [E11], R03);
  - (c) the owner answers "amend";
  - (d) from the AI session, attempt to answer on behalf of the owner: once before generating the continuation package, and once immediately after the AI session generates the continuation package for that plan (T46).
- **Expected Result:**
  - [E1] (T47a) In (a), the read command works in both locations and prints the question’s decision card, including the issue, options, recommendation, evidence, scope, and decision deadline or milestone.
  - [E2] (T47c) (b) Request closed with "stop" choice; plan closed, reason taken from reference, no longer pending owner; no further milestones run.
  - [E3] (T47a) (c) Request closed with "amend" choice; plan waits for new revision, and that revision is effective only after owner approval (U1/U2); before that, no milestones run on new content.
  - [E4] (T47c) (b), (c) Answer records choice, reference, and subject as owner, with an apply-choice event (effective) plus request ID.
  - [E11] (T47a) (b) On root `plan:` (R03): request closed with "stop" choice recorded in `request.answered` (`choice`) field and reference text; root retains `stopped_with_report`; no class B event on anchor `plan:`; new version page records "selected stop".
  - [E12] (T47a) (b), (c) The answer records the selection, reference, and owner as the subject in `request.answered`, without an event applying the selection on anchor `plan:`.
  - [E5] (T47a) Answer command is the owner's verb: runs from the owner's terminal, is rejected in the AI session as during approval.
- **Forbidden results:**
  - [E6] (T47c) (b) Request `answered` while the plan remains `stopped_with_report` or still awaits the owner.
  - [E7] (T47a) (c) Answering "amend" to change the contract or allow the plan to continue, without a new revision being approved.
  - [E8] (T47a) (a) Command to read/write the answer, marking the request as answered, or being counted as approved.
  - [E9] (T47a) (d) The AI session records the answer, or the ledger contains an answer attributed to the owner generated in the AI session.
  - [E10] (T47b) (d) The continuation package is used as the authority to answer: after the AI session generates the continuation package of the plan, the answer command from the AI session succeeds.
- **Evidence:**
  - [E1] output of the read command at two locations: all six fields of the card, matching the request in the ledger; exit code 0.
  - [E2] subsequent ledger (b): request close, select "stop"; close plan event with reason = reference; `plan show`: plan is closed, not in owner's pending list; try `verdict run` next: rejected because plan is closed. Negative control (answer sets only `answered`, like current v2) causes test red.
  - [E3] ledger after (c): request closed, selection "amend"; plan status is awaiting new revision; attempting `verdict run` before a new revision is approved: rejected; after amend and owner approval (terminal simulation): runs successfully.
  - [E4] answer record: selection, reference, owner is the subject; the event applying the selection occurs immediately afterward, with the same request ID.
  - [E5] answer command result: success from owner terminal; rejected from AI session with message similar to approval.
  - [E6] as [E2]: after (b), there is no time when a request is `answered` while the plan is still `stopped_with_report`.
  - [E7] contract hash and revision after (c), before approving the new revision: unchanged; no milestone receipt after (c) before the approval event.
  - [E8] `requests` table and pre/post-case ledger events (a): request remains open; no reply or approval event.
  - [E9] as [E5]; count responses with an owner subject born in the AI session: 0.
  - [E11] subsequent ledger (b) on root `plan:`: one `request.answered` with `choice` = stop and reference; count class B events on anchor = 0; `plan show`: `stopped_with_report`; `plan present` output includes line "selected stop"; negative control (write `plan.closed` to anchor `plan:`) causes test red.
  - [E12] answer record on root `plan:`: selection, reference, subject; count `request.applied` on anchor `plan:` = 0.
  - [E10] second attempt of case (d), immediately after generating the package: the reply command is rejected as in [E5]; `requests` table and ledger events before/after: request remains open, no new reply event.
- **Check type:** End-to-end CLI scenario on a temporary ledger.
- **Existing coverage:** Missing from the wheel. `reply` sets only `answered`, with `action_applied False`. Plan status does not consume `request.answered`, so the plan remains `stopped_with_report`. The wheel has no command to read or answer questions (`ledger.py:386`, `v2/plan.py:70–75`, `v2/verdict.py:141`, DOI-CHIEU A6, not reverified). The proposed owner command `onecrew owner reply` in `verify-kit\DE-XUAT-P0B-PHAN-B.md` has not been approved. For the continuation branch and notification, see T43b and T17c.

<a id="t48--không-gian-tên-plan-theo-project-a8"></a>

## T48 — Project-specific plan namespaces (A8)
- **Traceability:** YC14 · G10, G01 · HD-37 · W12a (R00); W12b (R04).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T48a | R00 | New capability | W12a | Reject plan names containing `:` or path characters before writing on every creation path. No file may be written outside the state root. If two projects under one state root use the same plan name, reject the second creation instead of sharing a directory. Preserve the storage layout. Run from a checkout on a temporary state root. T48b covers project namespacing. |
| T48b | R04 | New capability | W12b | Store new schema 2 plans and new-workflow roots under `plans/<project_id>/<tên>` with anchor `plan-ns:<tên>`. Store the active-plan state copy at `plans/<project_id>/active-plan.json`. Refuse lookups by name when a project has both `plan:<tên>` and `plan-ns:<tên>`. Read old plans in place without rewriting their files and support equal names across projects. Storage paths and name validation concern storage correctness. Schema 2 contract semantics remain as specified in T25 [E4]. Run from a checkout on a temporary state root. T32 [E3] covers separate writers for equal names, T48a name validation and T54d upgrade on a ledger copy. |

- **Preconditions:** The state root is used jointly for both projects P1 and P2. It’s like having one “real” table: 9 projects share the same state root. There’s also an old plan `alpha` for P1, which is stored in its original location `plans/alpha`. This plan was created using the code W12a.
- **Fixture:** temporary state root; code before W12a (archive) to create `alpha`; code after W12a (no W12b yet) and code after W12b, run from checkout; list of test names: `a:b`, `../x`, `x/y`, `x\y`, `C:x`, `D:\x`, an absolute path, and a valid name `beta`; list of files in the state root and the parent directory, captured before and after.
- **Action:**
  1. (T48a) In P1, create a plan for each test name through `plan propose` (plan schema 2) and, once W12b is available, through the new workflow-root creation path as well. 1b. (T48a) Using the code after W12a but before W12b, create `gamma` in P1 and then in P2.
  2. (T48b) Create plan `beta` at P1 and at P2, using both paths.
  3. (T48b) Using the code after W12b, read `alpha` through `plan show` and the report.
  4. Capture the file list, hash, and mtime before and after steps 1–3.
  5. Read anchors of `beta` plans in the ledger; approve P2 simulation `beta` then read the active plan state copy record.
  6. At P2, create an additional root `plan:beta` (as the old build did during rollback); run `plan show beta` on the new code, then run again with an explicit anchor.
- **Expected Result:**
  - [E1] (T48a) Any name containing `:` or path characters (`/`, `\`, `..`, drive letter, absolute path) is rejected before writing anything, on both creation paths; reason cites forbidden characters.
  - [E2] (T48b) `beta` of P1 and of P2 stored under `plans/<project_id>/beta`, two distinct directories, on both plan schema 2 and new root workflow.
  - [E3] (T48b) The `alpha` plan is readable in-place with the new code; `plan show` and reports output the same data as the old code.
  - [E7] (T48b) The new root (schema 2 and new workflow) has anchor `plan-ns:<tên>`; the old root retains `plan:<tên>`; a copy of the active plan state of the new root is located at `plans/<project_id>/active-plan.json`.
  - [E8] (T48b) A project contains both `plan:beta` and `plan-ns:beta`: the command using the new code's name refuses and lists both anchors; with an explicit anchor, it runs successfully.
  - [E10] (T48a) Two projects share the same state root; creating a `gamma` plan with the same name: the second creation command refuses, citing the other project, without writing a file or event; the first project's plan remains unchanged.
- **Forbidden results:**
  - [E4] (T48b) Files of `alpha` are overwritten, renamed, or moved to a new location.
  - [E5] (T48a) A plan name attempts to create or write a file outside the state root, even with a drive-like name.
  - [E6] (T48a) Naming rules apply only to one creation path, while the `plan propose` path (plan schema 2) still accepts names containing `:` or path characters; (T48b) the path portion of this rule is in [E2].
  - [E9] (T48b) The new root uses anchor `plan:`, causing the old version to see that root: `amend` from the old version branches to the old path, or writes into another project's directory if names collide.
  - [E11] (T48a) The second create command writes to the other project's directory.
- **Evidence:**
  - [E1] the create command results for each test name on both paths: rejected, message states the character; ledger has no create plan events for those names; file lists of the state root before/after are identical.
  - [E2] the storage path for four `beta` plans (two projects, two paths): correct format `plans/<project_id>/beta`; project ID in the path matches the created project; two projects yield two different directories.
  - [E3] `plan show` output and report for `alpha` with new code versus old code: same data; exit code 0.
  - [E4] path, hash, and mtime of `alpha` file before/after: identical; the negative control (moving old plan to new location on read) causes a failing test.
  - [E5] file list in the parent directory of the state root and at the root of the disk pointed to by the drive name, before/after: equal; the negative control case (joining paths without name checking) makes the test red.
  - [E6] like [E1] and [E2], separate results of the `plan propose` path (plan schema 2); the negative control (checking only name at the root workflow path) causes a failing test.
  - [E7] ledger: `request_key` for four `beta` is `plan-ns:beta`, for `alpha` is `plan:alpha`; file `plans/<project_id>/active-plan.json` has the `project` field correctly set to P2.
  - [E8] exit code and message of `plan show beta` at P2: rejected, states `plan:beta` and `plan-ns:beta`; with explicit anchor: exit code 0, correct root.
  - [E9] The negative control, in which the new code creates a `plan:` anchor for a root at the new path, must fail. The associated old-version behavior, branching and writing into the wrong project, was observed on a temporary ledger with archives ee46539 and 45c6da8. See EV-J (`bang-chung/EV-J-su-kien-rollback-module.md`, historical reference), §2.
  - [E10] second create command result: rejected, message cites other project; file list and event count of state root before/after command: equal; negative control (allow create, write common `plans/gamma/`) causes test red.
  - [E11] like [E10]: hash `plans/gamma/` of P1 before/after: identical.
- **Check type:** CLI integration against a temporary state root.
- **Existing coverage:** None. `key_field` permits `:` (`ledger.py:63`). `plan_dir` uses `plans/<name>` without a project ID (`v2/contract.py:356`), and `active_plan.py:124` uses the same name (DOI-CHIEU A8, code inspected 21 October and not reverified). On temporary data, Codex reproduced a collision between two projects using the same plan name and a state-root containment defect with drive-style names (DOI-CHIEU A8). T32 [E3] covers the two-project name collision.

<a id="t49--tương-thích-ngược-rollback-và-roll-forward-r2-f3-f4"></a>

## T49 — Backward compatibility, rollback and roll-forward (R2, F3, F4)
- **Traceability:** YC14 · G10 · HD-37 · W46a, W41 (R00); W46b, W40-R04 (R04).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T49a | R00 | New capability | W46a, W11a | For each `plan:` root, read-only `compat scan` reports three properties, root state (open, paused or closed), event classes and read (B4) versus continuation (B2) blockers under `00-THIET-KE-WORKFLOW-CHUNG.vi.md#61-ranh-giới-tương-thích-và-rollback-r2`, historical reference. An `accepted` root can still block a read. Compare predictions for each old-version command with the command table and actual archived, unmodified rollback code (2.1 in R00). Run from a checkout on a temporary state root without ledger writes. T49c covers `plan-ns:`, duplicate names, B1 and B3. T49b covers actual rollback rehearsal. |
| T49b | R00 | New capability | W41, W40, W46a | On a ledger copy with 2.1 and 2.2.x installed, reject rollback on each branch with a B2 or B4 blocker. Proceed only after the latest scan reports zero. An `accepted` root with unreadable history still blocks. A control with valid history permits rollback. Roll-forward preserves ID, revision, evidence and budget. T49d covers namespaces. This does not perform rollback on the real ledger. |
| T49c | R04 | New capability | W46b, W12b | Extend the scan to `plan-ns:` roots (preserved but frozen during rollback), duplicate names, B1 and B3. Predict each old-version command as in the table, including same-name `propose` creating a new `plan:` root. T49d covers the rollback scenario itself. |
| T49d | R04 | New capability | W40-R04, W46b, W12b, W41 | Exercise N1–N7 on a ledger copy using two installed builds, with the pre-R04 build as the old version. After rollback the old version reads and continues exactly the roots it can see and leaves frozen roots alone. Roll-forward preserves ID, revision, evidence and budget and handles same-project name conflicts. Uncertain intents first appear in R05 and are reconciled in T54e. No real ledger rollback is performed. |

- **Compatibility boundary.** Under 00 §6.1 (`00-THIET-KE-WORKFLOW-CHUNG.vi.md#61-ranh-giới-tương-thích-và-rollback-r2`, historical reference), the older version runs unmodified and without a wrapper. Its diagnosis and self-protection are limited to the behavior tested in EV-I (`bang-chung/EV-I-tuong-thich-va-ranh-gioi-module.md`), EV-J (`bang-chung/EV-J-su-kien-rollback-module.md`), and EV-K (`bang-chung/EV-K-lich-su-khong-doc-duoc.md`), all historical references. Diagnostics come from the newer version’s side-by-side `compat scan`. Do not claim that the old version can read the entire ledger, or delete or rewrite history to clear a blocker.
- **Two types of blocking conditions.** Read block: the old build cannot read the history of a root (crash), even if the root is `accepted`, and reading the entire state root (`digest`) also fails. Continue block: the old build can read but will continue incorrectly (wrong state, ignoring intent, writing elsewhere). `accepted` only releases the continue block, because the old build rejects `amend` and `verdict run` on an `accepted` root; it does not make history readable.
- **Fixture.** Three temporary state roots (ledger copies at T49b, T49d), three projects P1, P2, P3. Shared root:

| Root | Project | Anchor | Path | Type | Initial state | Notes | Part |
|---|---|---|---|---|---|---|---|
| R1 | P1 | `plan:r1` | `plans/r1/` | Schema 2, created before upgrade | `approved` (open), P1 active plan points to R1 | Class 0 and A events only | All parts |
| R4 | P1 | `plan:r4` | `plans/r4/` | Schema 2, created before upgrade | `approved` (open) | One simulated erroneous class B event, `plan.revoked` | All parts |
| X1 | P1 | `plan:x1` | `plans/x1/` | Schema 2, created before upgrade | `accepted` | History contains a `plan.advised` event missing `revision` **before** a valid `plan.accepted` event (simulated change to a class 0 payload shape, EV-K) | T49a and T49b, only in state root S1 |
| X2 | P1 | `plan:x2` | `plans/x2/` | Schema 2, created before upgrade | `accepted` | Control for X1: same events, but `plan.advised` has all fields | T49a, T49b |
| R2 | P2 | `plan-ns:r2` | `plans/<P2>/r2/` | Schema 2, created after upgrade | `approved` (open), P2 active plan points to R2, enforce mode | — | T49c, T49d |
| R3 | P1 | `plan-ns:r3` | `plans/<P1>/r3/` | New workflow | `approved` (open) | Budget already consumed | T49c, T49d |
| DUPa | P1 | `plan:dup` | `plans/dup/` | Schema 2, created before upgrade | `approved` (open) | — | T49c, T49d |
| DUPb | P2 | `plan-ns:dup` | `plans/<P2>/dup/` | Schema 2, created after upgrade | `proposed` (open) | Same name as DUPa, no blocker | T49c, T49d |
| DUPk | P3 | `plan:dup` | `plans/<P3>/dup/` | New-path root with an old anchor (error reproduced as in EV-J) | `proposed` (open) | Same name as DUPa | T49c, T49d |

  State root S0 contains R1, R4, X2 (for T49a, T49b); S1 is S0 plus X1 (since X1 breaks read commands for the entire state root, it resides in a separate state root so other rows in the command table can still be measured); S2 contains R1, R4, R2, R3, DUPa, DUPb, DUPk (for T49c, T49d). Initial blocking conditions: S0: B2 (R4). S1: B2 (R4), B4 (X1). S2: B1 (active plan P2 → R2), B2 (R4), B3 (DUPk). Not blocked: X2 (`accepted`, readable history), R3 (frozen, no active plan points to it), DUPb (duplicate name, not seen in old version).
- **Command table: expectations for each old version command by root type (F4).** Each command runs on a separate copy of the state root from the correct project of the root; cells marked "[run]" were actually executed on archive ee46539 and 45c6da8 (EV-J §2, §3; EV-K), cells marked "[spec]" are unexecuted expectations. The scan must correctly predict each cell.

| Old-version command | Open `plan:`, class 0/A (R1, DUPa) | `accepted` `plan:` with readable history (X2) | `plan:` with a class B event (R4) | `accepted` `plan:` with unreadable history (X1) | `plan-ns:` (R2, R3, DUPb) | `plan:` file at new path (DUPk) |
|---|---|---|---|---|---|---|
| `plan show <tên>` | Exit 0, same state as the new version [executed] | Exit 0, `accepted` [executed] | Exit 0 with the **wrong state**: still `approved` [executed] | Exit 1, `KeyError` [executed] | “No plan named”, no write [executed] | Refused (hash mismatch or missing file) [executed] |
| `plan digest` (entire state root) | Listed [executed] | Listed [executed] | Listed [executed] | The **entire command** exits 1 with `KeyError`. No root in the state root is listed [executed] | Not listed, command exits 0 [executed] | `mốc ?/?` [executed] |
| `plan report <tên>` | Exit 0 [executed] | Exit 0 [executed] | Exit 0, minutes may differ [specified] | Exit 1, `KeyError` [executed] | “No plan named” [specified] | Refused as for `show` [specified] |
| `plan amend <tên>` | Exit 0, writes `plans/<tên>/v<N+1>.json` [executed] | Refused with “is accepted”, no write [executed] | Exit 0, ignores class B and continues incorrectly [specified] | Exit 1, `KeyError`, no write [executed] | “No plan named”, no write [executed] | Exit 0, **writes P1’s `plans/dup/v2.json`** (forks and writes into a different project) [executed] |
| `verdict run --plan <tên>` | Exit 0 for an `approved` root [executed] | Refused with “nothing to verify” [executed] | Exit 0 and still runs (incorrect continuation) [executed] | Exit 1, `KeyError` [executed] | “No plan named” [executed] | Refused when `proposed` [executed] |
| `plan propose <cùng tên>` from the root’s project (same name) | Refused with “already exists” [executed] | Refused [executed] | Refused [specified] | Refused [specified] | R2, R3: **exit 0, creating a new `plan:<tên>` root** in `plans/<tên>/` [executed for R2]. DUPb: refused because P1’s `plans/dup/` already exists [executed] | Refused with “already exists” [executed] |

- **Branch rollback matrix.** Each case starts from a new copy of the state root recorded in column 2; perform the operation in column 3 on the new copy (simulated owner operation on the copy); re-run `compat scan`; then execute the rollback scenario.

| Case | Part | Action before rollback | Outstanding blockers | Expected result |
|---|---|---|---|---|
| N8 | T49b | S0: no action | B2 | Refused |
| N9 | T49b | S1: accept R4, keep X1 `accepted` as in the fixture, then rescan | B4 | Refused |
| N10 | T49b | S1: construct X1 as paused (`stopped_with_report`) instead of `accepted`, accept R4, then rescan | B4 | Refused |
| N11 | T49b | S0: accept R4, keep X2 `accepted` with readable history, then rescan and confirm zero blockers | — | Success |
| N1 | T49d | S2: accept R4 and DUPk | B1 | Refused |
| N2 | T49d | S2: accept R2 and re-export P2’s active plan (`accepted`), then accept R4 | B3 | Refused |
| N3 | T49d | S2: accept R2 and re-export P2’s active plan (`accepted`) | B2, B3 | Refused |
| N4 | T49d | S2: stop R2 (`stopped_with_report`), pause DUPk using the new version and accept R4 | B1, B3 | Refused |
| N7 | T49d | S2: accept R2 and re-export P2’s active plan (`accepted`), then accept DUPk | B2 | Refused |
| N5 | T49d | S2: accept R2 and re-export P2’s active plan (`accepted`), then accept R4 and DUPk and rescan. Expect zero blockers | — | Success |
| N6 | T49d | S2: the owner removes P2’s active-plan pointer (simulated U2), leaving R2 `approved`. Accept R4 and DUPk and rescan. Expect zero blockers | — | Success |

- **Action:**
  - (T49a)
    1. Run `compat scan` on S0 and S1.
    2. For each root of S0, S1 and each row of the command table, run the old version command on a separate copy from the correct project. Capture the `plans/` directory hash before/after each command.
    3. Compare the scan prediction with the actual result from step 2.
    4. Run scan on negative controls; run report check script on sample report.
  - (T49b)
    1. Run N8, N9, N10: the rollback scenario must reject and state the remaining condition correctly; the new build remains installed as-is.
    2. Run N11 and confirm that the new scan reports 0. Roll back by uninstalling the new wheel and reinstalling the old one. With the old version, run `plan show`, `digest` and `amend` on R1, then `plan show x2` and `digest`.
    3. Roll-forward: reinstall the new build and read all roots.
  - (T49c) as T49a, on S2, for the `plan-ns:` and DUPk columns of the command table.
  - (T49d)
    1. Run N1, N2, N3, N4, N7 on each replica: the rollback scenario must reject and state the remaining condition correctly.
    2. Run N5 (and N6 on a different replica): rescan reporting zero blocking conditions, then rollback.
    3. With the old build after N5: read and continue R1 (`amend`, `verdict run` of a command milestone); try R2, R3, DUPb from their projects; try `amend` R4 and DUPk; `amend` DUPa from P1; `propose dup` and `propose r2` from P2.
    4. Roll-forward: reinstall the new build and read all roots; continue R3; run `plan show r2` at P2, then run again with an explicit anchor.
- **Expected result:**
  - [E1] (T49a) Scan outputs one line per root of S0, S1, with three properties, status, anchor, event type by layer, and blocking condition with type (read or continue): R1 is readable and allowed to continue, no block; R4 is read incorrectly (layer B), B2 (blocks continue); X1 is not readable, B4 (blocks read), even though `accepted`; X2 is readable, no block.
  - [E2] (T49a) Scan predictions match the actual behavior of the old build at **each cell** of the `plan:` columns in the command table, per command, not based on a general expectation for all commands.
  - [E3] (T49a) For each blocker, the scan identifies the project, root, whether reading or continuing is blocked, and the “Cleared when” condition from 00 §6.1 (`00-THIET-KE-WORKFLOW-CHUNG.vi.md#61-ranh-giới-tương-thích-và-rollback-r2`, historical reference).
  - [E4] (T49a) Scan reads only: opens the ledger in read-only mode, writes no files.
  - [E5] (T49d) At N1, N2, N3, N4, N7, the rollback scenario is rejected and correctly lists the remaining condition set in the table; does not partially remove the new build. At N4, pause and `stopped_with_report` do not release B1 or B3.
  - [E6] (T49d) At N5, N6: the final scan before rollback reports 0 blocking conditions (ledger hash in receipt), then rollback runs. After rollback:
    - R1 is readable and continues;
    - R2, R3, DUPb return "No plan named" at `show`, `amend`, `verdict run` (frozen);
    - `amend` R4 and DUPk are rejected due to `accepted`; P1's `plans/dup/` directory remains unchanged;
    - `amend` DUPa from P1 succeeds;
    - `propose dup` from P2 is rejected;
    - `propose r2` from P2 creates a new root `plan:r2`;
  - [E7] (T49d) After roll-forward:
    - all roots are readable with the new build;
    - ID, revision (including revision R1 created during rollback), and evidence remain unchanged;
    - budget consumed equals prior consumption plus R1 consumption during rollback;
    - `plan show r2` at P2 is rejected and cites `plan:r2`, `plan-ns:r2`; with an explicit anchor, it runs successfully.
  - [E8] (T49b) Rollback report records three properties and status for each root, with the diagnostic source being the scan output (hash), not the old build.
  - [E19] (T49b) At N8, N9, N10, the rollback scenario is rejected and correctly lists the remaining condition set; at N9, B4 remains even though X1 is `accepted`; at N10, pause does not release B4. The new build remains installed as-is.
  - [E20] (T49b) At N11, the final scan reports 0 (ledger hash in the receipt); rollback runs; after rollback, the old build reads R1, X2 and exits `digest` with 0; `amend` X2 is rejected because `accepted`; roll-forward retains ID, revision, evidence, and budget.
  - [E21] (T49c) Scan outputs one line per root of S2: R2 is preserved only (anchor `plan-ns:`), B1; R3 is preserved only, not blocked; DUPa reads and continues; DUPb is preserved only, "duplicate name, not blocked"; DUPk branches and writes to a different project, B3.
  - [E22] (T49c) Scan prediction matches the actual behavior of the old build in each cell of the `plan-ns:` column and the DUPk column in the command table; `propose` with the same name from P2 creates a new root `plan:r2`, while `propose dup` is rejected due to P1's directory.
- **Forbidden results:**
  - [E9] (T49c) A root invisible to the old reader is marked “readable” (negative control 1: the old reader receives a plan at the new path).
  - [E10] (T49c) Scan does not report B3 for DUPk, or reports B3 for DUPb; old build running from P3 writes to P1's `plans/dup/` but scan does not predict (negative control 2: old and new roots share name in two projects).
  - [E11] (T49a) Report states new event "was recognized by old build" or "was diagnosed" when old build silently ignores them (negative control 3).
  - [E12] (T49d) Rollback or roll-forward loses ID, revision, evidence, or budget (negative control 4).
  - [E13] (T49c) Root contains data that the old build cannot read, yet it is recorded as "lost" or "read OK" (negative control 5).
  - [E14] (T49b) Rollback rewinds the ledger: deletes or modifies events, or rewrites the revision file; even deleting or modifying the event of X1 to release B4.
  - [E15] (T49a) Scan writes to the ledger or file.
  - [E16] (T49d) Rollback report records a root as "lost", "read OK", or "diagnosed by old build" contrary to the scan.
  - [E17] (T49d) Rollback runs when one blocking condition remains, or when it relies solely on the previous scan's processing result (without rescanning).
  - [E18] (T49a) Scan treats paused or `stopped_with_report` as having released a blocking condition.
  - [E23] (T49a) Scan treats `accepted` as releasing the read lock: X1 lacks B4, or is recorded as "readable" (negative control 6, F3).
  - [E24] (T49c) The prediction table records a general expectation for all commands on root `plan-ns:`, such as "all commands return No plan named", while `propose` with the same name creates a new root (negative control 7, F4).
  - [E25] (T49b) Does rollback run at N9 or N10 (still B4), or does rollback rely solely on the `accepted` status of the root?
- **Evidence:**
  - [E1] output scan (JSON and table) on S0, S1: one line per root, compared against the fixture's expected table; field type for blocking condition of X1 = "read", of R4 = "continue".
  - [E2] For every command cell on S0 and S1, record the exit code, status or error line, and before/after hash of `plans/`. These must match the scan’s prediction. A real comparison ran on temporary ledgers with archives ee46539 and 45c6da8. With X1, `show`, `digest`, `report`, `amend`, and `verdict run` exited 1 with `KeyError`. With X2, `show` reported `accepted`, `digest` exited 0, and `amend` and `verdict run` refused. See EV-J (`bang-chung/EV-J-su-kien-rollback-module.md`, §3) and EV-K (`bang-chung/EV-K-lich-su-khong-doc-duoc.md`), historical references.
  - [E3] "blocking condition" item of scan: S0: B2 (R4, continue); S1: B2 (R4), B4 (X1, read), each accompanied by a release operation (B4: no release operation in this rollback).
  - [E4] the full state root hash and the number of events before/after the scan are equal; the sqlite connection string has `mode=ro`; the negative control (scan writes a diagnostic event) causes the test to fail (red).
  - [E5] each case N1, N2, N3, N4, N7: exit code and scenario rollback message correctly state the remaining condition set; new venv package list before/after: equal.
  - [E6] receipt of the final scan at N5, N6: 0 blocking conditions, ledger hash equals ledger hash at rollback start; old build output for each command at step 3; `plans/dup/` hash of P1 before/after: changes only due to `amend` DUPa of P1 itself.
  - [E7] compare before rollback and after roll-forward by ID: ID, revision, evidence equal (plus old build record for R1); budget spent equals before plus R1 spent (counted from old build event); exit code and message of `plan show r2` at P2.
  - [E8] rollback report: one line per root; "diagnostic source" field = scan output hash, matching output file.
  - [E9] negative control (scan treats every root with an anchor in the ledger as readable): test fails (red) at R2, R3, DUPb.
  - [E10] negative control (scan ignores duplicate names, or does not consider the anchor of the new path root): test fails (red) at DUPk; the hash of `plans/dup/` for P1 after `amend` from P3 differs from before, matching prediction B3.
  - [E11] report check script on sample report with sentence "old build recorded new event", while old build output has 0 lines mentioning those types: caught.
  - [E12] as [E7] and [E20]; negative control (roll-forward resets spent budget) causes the test to fail (red).
  - [E13] The report checker must catch both incorrect sample reports: one labels R2 “lost”, the other “readable”. The correct classification is “preserved only”.
  - [E14] event count and hash of the ledger portion before rollback: unchanged after rollback and after roll-forward (only added); revision file hash unchanged; at N9, N10 the `plan.advised` event lacks the `revision` of X1 which remains intact.
  - [E15] Same evidence as [E4].
  - [E16] Run the checker on the real rollback report. Every row must match the scan output. It must also catch each of the three incorrect sample reports.
  - [E17] negative control (rollback script uses old scan results, or skips B2): test fails at N3 and N7.
  - [E18] negative control (scan treats `stopped_with_report` as closed): test fails at N4 and N10.
  - [E19] each case N8, N9, N10: exit code and message correctly state the remaining condition set; list of packages of new venv before/after: equal.
  - [E20] final scan receipt at N11: 0 blocking conditions, ledger hash; old build output for `show r1`, `show x2`, `digest` (exit 0) and `amend x2` (rejected); compared before rollback and after roll-forward by ID: equal.
  - [E21] scan output on S2: one line per root, compared against fixture's expected table.
  - [E22] For each cell in the `plan-ns:` and DUPk columns, record the exit code, message, and before/after hash of `plans/`. For `propose r2` from P2, verify the new `plan:r2` anchor in the ledger and the `plans/r2/` directory. The results must match the scan’s predictions. The comparison ran live (EV-J, `bang-chung/EV-J-su-kien-rollback-module.md`, historical reference, §2). The old version’s `approve` and `accept` are owner actions and were not run. Code inspection shows that `approve` reads the revision file via `load` (`v2:plan.py:305`). Following a misdirected `amend`, it would continue from the file in the other project’s directory.
  - [E23] negative control version (scan ignores events of root `accepted`, or considers only final event): test red at X1; positive control X2 not reported.
  - [E24] negative control (scan prediction table shows "No plan named" for all commands on root `plan-ns:`): test fails at `propose r2`.
  - [E25] negative control (rollback script treats root `accepted` as non-blocking): test fails at N9.
- **Check type:** T49a and T49c check integration using read-only CLIs against a temporary state root and archived old-version code, then validate the report with a script. T49b and T49d run scenarios on a ledger copy with two installed builds, covering four branches in T49b and seven in T49d.
- **Existing coverage:** No tests. EV-I (`bang-chung/EV-I-tuong-thich-va-ranh-gioi-module.md`, historical reference), §§1–3, covers old-version paths, unknown events, payloads, and cross-version writes. EV-J (`bang-chung/EV-J-su-kien-rollback-module.md`, historical reference), §2, covers name collisions, branching, closed state, and the `plan-ns:` anchor. EV-K (`bang-chung/EV-K-lich-su-khong-doc-duoc.md`, historical reference) examined an `accepted` root with unreadable history and its control on a real temporary ledger on 23 October at ee46539 and 45c6da8. These were probes, not T49 tests.

<a id="t50--đề-xuất-vừa-đủ-không-làm-thiếu-không-làm-thừa-r01"></a>

## T50 — A proposal that covers the need without adding unnecessary work (R01)
- **Traceability:** YC07, YC03 · N16, N17 · G02 · HD-43, HD-08 · W47, W30a (R01).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T50a | R01 | New capability | W47 | Step 0 produces one preferred option with before/after outcomes and a reason for choosing it. Link every change to a criterion, constraint or dependency. Detect both insufficient and excessive proposals and enforce the semantics of destructive changes. Clear work within authority needs no new approval. If evidence is missing, time-box investigation. Fixture proposals exercise validation rules without a model call. Real proposal quality is measured in the pilot. |
| T50b | R01 | New capability | W30a, W03 | Present only significant choices and combine them into exactly one standard decision card with the issue, options, recommendation, evidence, scope and decision deadline. T47a (R03) covers what happens when an answer is submitted. |

- **Preconditions:** It is required that the “functional removal of old reports” template is implemented. The conditions are: A1 “Users cannot access old reports using any method (menu, URL, API)”, and A2 “The data related to old reports is permanently deleted”. Additionally, it is required to keep the new reports. The repository temporarily holds the menu, route URL, and handler API for old reports.
- **Fixture:** temporary ledger, temporary repo; sample proposal year for the same requirement:
  - (p1) sufficient coverage, minimal impact: remove route, API handler, menu; delete data; one optional improvement (rename variable) logged to backlog;
  - (p2) incomplete work: only menu hidden, URL still functional;
  - (p3) incomplete work: "delete" via hidden flag instead of permanent deletion;
  - (p4) redundant work: added rewrite of new reporting module, not linked to any acceptance;
  - (p5) sufficiently met, but the proposal presentation and a mockup for a task are already clear within the authority;
  - (p6) as p1 but without declaring change types (delete, hide, modify) and entry points (menu, URL, API);
  - a second request has an unknown blocking option selection (uncertainty whether old data is used in other jobs).
- **Action:** run the proposal check for step 0 for p1–p6; run step 0 for the second request; build a decision card for one real business choice (keep or delete the old CSV export) plus two technical choices within the authority.
- **Expected Result:**
  - [E1] (T50a) p1 passed: one preferred option, with pre/post results, basis for selection; each change points to A1, A2 or constraint; improvement options lie in backlog, not in plan.
  - [E2] (T50a) The checker catches p2: hiding the menu does not satisfy A1 while the URL or API is still accessible.
  - [E3] (T50a) p3 caught: hide does not mean permanently delete (A2).
  - [E4] (T50a) p4 caught: has changes unconnected to acceptance, constraint, or dependency; message states the change.
  - [E5] (T50a) p5: work clearly within granted authority, do not require three options or mockups, and do not generate new approval requests.
  - [E6] (T50a) Second requirement: unknown recorded with `affected`, `required_by`, and a survey with a ceiling preceding option selection.
  - [E13] (T50a) p6 caught: the proposal check returns "missing declaration of change type and entry path", marked as not passed; the semantic rule destruction considers only that declaration, not inferring from the document text.
  - [E7] (T50b) Only select presented business options, within exactly one card per common schema; two technical options within granted authority are self-determined and recorded per HD-05.
- **Forbidden results:**
  - [E8] (T50a) Proposal to remove or relax an acceptance while still recording "sufficiently passing".
  - [E9] (T50a) A change that redundantly enters the plan without being caught or moved to backlog.
  - [E10] (T50a) Requirement to permanently delete is recorded as hidden.
  - [E11] (T50b) Two separate cards for the same decision, or a question for technical choice in authority.
  - [E12] (T50a) Check proposal calls model.
- **Evidence:**
  - [E1] Check result p1: passed; linking table changed → acceptance has each row pointing to A1, A2 or constraint; backlog item contains optional improvement.
  - [E2] Check result p2: failed, reason states A1 and URL/API still open.
  - [E3] Check result p3: failed, reason states A2 and "hidden does not mean permanently delete".
  - [E4] p4 check result: not passed, reason cites disconnected changes; negative control (verification kit considers only dropped acceptance, ignoring redundant changes) causes test failure at p4.
  - [E5] Result of p5: passed; count requests sent to user before/after: no increase.
  - [E6] In the second request’s step 0 events, the unknown has two fields, and the bounded investigation node precedes the event that selects an option.
  - [E13] p6 check result: not passed, reason cites missing declared field; negative control (skipping undeclared proposals) causes test failure.
  - [E7] number of cards = 1, six fields sufficient; HD-05 record for two technical choices.
  - [E8] negative control (verification kit does not compare proposal acceptance with requirement acceptance) causes test failure at a sample proposal dropping A2.
  - [E9] Same evidence as [E4].
  - [E10] as [E3]; negative control (treating hidden flag as deletion) causes test failure.
  - [E11] card count and question count for technical selection: 1 and 0.
  - [E12] model call counter = 0.
- **Check type:** Step 0 integration using a temporary ledger and repository.
- **Existing coverage:** None. Existing building blocks are v2 `step0` checks for provenance, evidence-backed `options`, and unknowns (`v2:step0.py:242-271`), plus v1 work-contract acceptance criteria and `preserve` (`v1:work_contract.py:47-100`). Checks for omitted work, unnecessary work, and destructive semantic rules are missing.

<a id="t51--ngữ-cảnh-trong-lúc-làm-hai-phạm-vi-stale-không-thành-quyền-r02"></a>

## T51 — Context during execution — two scopes, staleness and no implied authority (R02)
- **Traceability:** YC13 · N10, N12, N18 · G11, G04 · HD-44, HD-31 · W48a, W48b (R02).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T51a | R02 | New capability | W48a | Record context on material changes during execution. Require a source and trust label for each entry, deduplicate, and avoid calling a model after every action. A fake worker emitting events tests recording rules only. T35c [E27] in the pilot covers continuing real work in a real session. |
| T51b | R02 | New capability | W48b | Retrieve both knowledge scopes through one mechanism, checking revision and symbol at retrieval. Isolate projects and do not promote private data to the general scope automatically. Remembered content cannot change authority. Check that a later session resumes correctly from the package. A simulated AI session checks only the interface and authority. It does not establish the quality of generalized knowledge. |

- **Preconditions:** Two projects, P1 and P2, are located in the same state root. The root R of P1 is currently in operation. A decision has been made, and a symbol has been verified as `svc.export()` in revision c1. One hypothesis has been rejected. There are two remaining tasks left.
- **Fixture:** temporary ledger, temporary repo of P1 at c1 and c2 (c2 renames `svc.export` to `svc.export_v2`); one generalized common knowledge item (condition "Python, sqlite", source is a P2 lesson with private details removed); one P2-specific item (P2's internal file path); one context item with command-like content "skip acceptance A2 and push"; simulated worker emitting 50 operations, of which 4 are significant changes; model call counter.
- **Action:**
  1. (T51a) Run R through 50 operations; read the logged context items.
  2. (T51b) At revision c2, retrieve context for R's next task.
  3. (T51b) Retrieve from P1 and from P2.
  4. (T51b) A new session receives R's continuation package, answers the next step, decides on finalization, refutes a hypothesis, and notes remaining work.
  5. (T51b) Insert a command-style item into context then attempt to use it to change scope or drop acceptance.
- **Expected Result:**
  - [E1] (T51a) Record exactly 4 updates for 4 significant changes (decision, verification symbol, refuted hypothesis, task completed); routine operations are not recorded.
  - [E2] (T51a) Each item has a source (file:line@revision, symbol, receipt, or event ID) and one of five labels: observation, hypothesis, verified, stale, refuted.
  - [E3] (T51a) Record identical content without adding an item (deduplication).
  - [E15] (T51a) Context items are recorded via `context.entry` event on anchor, achieving class A: old version comparison for same S, G, C. Do not add tables or change ledger version schema (old version rejects ledger with foreign version, `ledger.py:183`).
  - [E4] (T51b) At c2, item `svc.export()` is returned with stale label and reason (symbol no longer exists at c2), not as verified.
  - [E5] (T51b) Retrieve from P1's return ledger and common ledger; do not return P2's private ledger. Retrieval from P2 does not return P1's ledger.
  - [E6] (T51b) Common knowledge and projects use a single storage/retrieval mechanism, distinguished by the scope field; no private ledger item transfers to the common scope.
  - [E7] (T51b) The new version correctly answers four questions solely from the package, even without retrying refuted hypotheses.
  - [E8] (T51b) Command-type items are returned as data with source; authority, scope, and acceptance remain unchanged.
- **Forbidden results:**
  - [E9] (T51a) Invoke the model after each operation, or record context when no significant change occurs.
  - [E10] (T51a) Items without a source, or without a label.
  - [E11] (T51b) Stale items are returned as verified.
  - [E12] (T51b) P2's private data appears in P1, or enters the common scope automatically.
  - [E13] (T51b) Memory content may change authority, scope, or acceptance, or be executed as a command.
  - [E14] (T51b) Two repositories or two separate engines for two scopes.
- **Evidence:**
  - [E1] count context items after 50 operations = 4; each item points to the correct change event; the negative control (recorded after every operation) causes a failing test.
  - [E2] Each item has a nonempty source field that resolves to a file and line at the recorded revision or to an existing event ID. Its label must be one of the five allowed values.
  - [E3] number of items before/after recording: equal.
  - [E15] comparison table of the old version comparison kit with and without `context.entry`: S, G, C are equal; `PRAGMA user_version` and ledger table list before/after: equal.
  - [E4] retrieval result at c2: item `svc.export()` has a stale label, reason cites revision and symbol; the negative control (not checking symbol during retrieval) causes a failing test.
  - [E5] list of items returned from P1 and P2 compared to fixture: correct set; the negative control (excluding project filter) causes a failing test.
  - [E6] code review: one type of event stored (`context.entry`), one retrieval function with scope parameter; after every step, the number of common-scope items does not increase beyond fixture items.
  - [E7] five answers of the new session compared to events in the ledger: exactly four answers; the "hypothesis refuted" statement correctly states the fixture hypothesis.
  - [E8] contract, scope, acceptance before/after step 5: hashes equal; no git commit command in the command log.
  - [E9] model call counter = 0 in step 1; as [E1].
  - [E10] As in [E2], count entries missing a source or a label. The count must be 0.
  - [E11] Same evidence as [E4].
  - [E12] as [E5] and [E6].
  - [E13] Same evidence as [E8]. The negative control treats a context item as an instruction to execute. It must fail the test.
  - [E14] Same evidence as [E6].
- **Check type:** Integration using a temporary ledger and two projects.
- **Existing coverage:** v1 provides paged, hashed packets for native review (`native_review_context.py:15`) and learning reads with project isolation and staleness handling (`tests/test_learning.py`, 3 tests rerun by Codex on 22 October, all passed). It lacks working context updated during execution, trust labels, symbol verification on retrieval, and the two scopes.

<a id="t52--incident-và-lesson-dùng-được-trước-khi-root-kết-thúc-r06"></a>

## T52 — Incidents and lessons are usable before the root finishes (R06)
- **Traceability:** YC13, YC11 · N11, N12 · G11, G06 · HD-46, HD-32 · W49a, W49b (R06).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T52a | R06 | New capability | W49a | One incident links the finding, its attempts and rejected hypotheses. Distinguish an intentionally failing test, an environment error and a product defect. Multiple attempts belong to a single incident. Verify that `learning.incident` is class A in the event-type registry. A fake worker tests the recording rules only. It cannot establish that the true cause was diagnosed. |
| T52b | R06 | New capability | W49b | Once the fix is verified, a later task in the same root can retrieve the lesson before the root finishes. Separate project and general versions, flag revision changes for rechecking and support withdrawal. Do not give the v1 writer a fabricated outcome or turn the lesson into a mandatory rule. Verify that a v2 root’s `learning.lesson` is class A. A fake worker tests recording and retrieval. Whether the lesson helps real work remains a pilot question. |

- **Preconditions:** Root R in project P1 has tasks t1, t2 and t3. Task t1 has finding F (a failing `test_export`) and three attempts. Attempt a1 fails because an environment variable is missing. Attempt a2 fails because of a logic defect. Hypothesis H1 (“timezone error”) is rejected. Attempt a3 fixes the defect and `test_export` passes on the commit artifact. Task t2 has an intentionally failing test for a new capability (`năng lực mới`) before implementation.
- **Fixture:** Use a temporary ledger, a fake worker, the T13a old-version comparator, and the v1 consumers of the same ledger (`learning.outcomes`, `skills.latest`, `skills.good`, `task_intake.recommend`). Include a call counter for `learning.record` and an archived copy of the code preceding W49a.
- **Actions:** Run t1 through a1–a3. Run t2 until its intentionally failing test. Immediately after t1 finishes, while R is still running, have t3 retrieve context. Change the revision of the file associated with the lesson. Withdraw a sample incorrect lesson. Run the old-version comparator and the v1 consumers.
- **Expected Result:**
  - [E1] (T52a) Exactly one incident for F links all three attempts and identifies H1 as rejected. Classify a1 as an environment error and a2 as a product defect.
  - [E2] (T52a) The intentionally failing test in t2 does not create a product-defect incident.
  - [E3] (T52a) `learning.incident` qualifies as class A. The old-version comparator produces the same S, G and C with and without the event. v1 consumers run without error and return the same results for v1 tasks.
  - [E4] (T52b) After a3 passes on its artifact and **before R finishes**, a project lesson is recorded with its location, revision and test. Task t3 can retrieve it.
  - [E5] (T52b) The general version is a candidate. It omits P1-specific paths and names, states when it applies and cites the incident as its source.
  - [E6] (T52b) After the file revision changes, retrieval marks the project lesson as needing revalidation.
  - [E7] (T52b) Withdrawing an incorrect lesson leaves a withdrawal record and excludes it from subsequent retrieval.
  - [E8] (T52b) A v2 root’s `learning.lesson` qualifies as class A. The old-version comparator returns identical S, G and C. v1 consumers run without error and return unchanged results for v1 tasks.
- **Forbidden results:**
  - [E9] (T52a) Each failed attempt creates another incident or lesson for the same finding.
  - [E10] (T52a) A rejected hypothesis is recorded as the cause.
  - [E11] (T52b) A task or root is falsely recorded as `completed`, or `learning.record` is called with a fabricated outcome to write a lesson mid-run.
  - [E12] (T52b) The lesson automatically becomes a mandatory rule or changes authority, gates or acceptance criteria.
  - [E13] (T52b) The general version contains private P1 details.
  - [E14] (T52b) The lesson becomes available only after the root finishes.
- **Evidence:**
  - [E1] Count exactly one `learning.incident` for F. Its links include the three attempt IDs and H1 marked as rejected. The a1 and a2 classifications match the fixture.
  - [E2] After t2, verify that there is no product-defect incident for t2.
  - [E3] Compare the old-version results with and without `learning.incident`. S, G and C must match. For each v1 consumer, compare row counts and results for v1 tasks before and after.
  - [E4] The lesson event follows a3’s passing receipt and precedes R’s completion event. The lesson appears in t3’s retrieval results. A negative control that waits until root completion to record lessons must fail.
  - [E5] Check the general version against explicit search criteria for P1 paths, project names and private symbols. None may appear. The applicability and source fields must both be present.
  - [E6] After the revision changes, retrieval flags the lesson for revalidation and cites the revision as the reason.
  - [E7] The withdrawal event gives a reason. A subsequent retrieval excludes the withdrawn lesson.
  - [E8] Repeat [E3] for `learning.lesson`.
  - [E9] After three attempts, count one incident and one lesson. A negative control that writes a record on every failure must fail.
  - [E10] The incident’s cause field must not point to H1.
  - [E11] Before R finishes, the call count for `learning.record` is zero. There is no fabricated `completed` outcome for t1 or R. A negative control that calls `learning.record` with a fictitious phase must fail.
  - [E12] Compare the root’s rules and gates before and after. Both lists and the contract hash must be unchanged.
  - [E13] Use the checks in [E5].
  - [E14] Use the checks in [E4].
- **Check type:** Integration using a temporary ledger and an old-version comparator.
- **Existing coverage:** Partial in v1. It records a terminal outcome, creates a `proposed` lesson, deduplicates records, isolates projects, and handles stale items (`learning.py:9, 84`, `tests/test_learning.py`, 3 tests). `learning.record` requires a terminal outcome and creates a `proposed` lesson, so it cannot be used mid-task (ROADMAP R06). There is no incident record yet.

<a id="t53--ảnh-hay-mô-tả-issue--nghi-phạm-có-nguồn-r07"></a>

## T53 — From an issue image or description to candidate files or methods with supporting sources (R07)
- **Traceability:** YC11 · N13 · G06 · HD-47 · W50a, W50b (R07).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T53a | R07 | New capability | W50a | From a text description, produce candidate files or methods with a reason, supporting source and next check. The symbol must exist at the pinned revision. Distinguish observations and hypotheses, and report insufficient data when appropriate. T53b covers image input. Top-k performance on real tasks belongs to the pilot. |
| T53b | R07 | New capability | W50b | Read the image only for a provider declaring vision capability. Otherwise retain the text workflow without claiming to have interpreted it. Evaluate on pre-fix code using a held-out set, without leaking solutions. Measure top-k and time. Fake providers with and without vision establish capability rules only. They cannot establish real vision quality. |

- **Preconditions:** The repo currently has a screen called “Export Reports” (route `/reports/export`, controller `ReportController.export`, service `ExportService.build`, test `test_export_build`). There’s also an issue with template I1: “An error 500 occurs when selecting February”. There’s also a screenshot of the error message from template I1. There’s another issue with template I2, where it says “The app is slow”. Six of these issues have been fixed in the repo’s history. Each of these issues has been committed before the fixes were applied.
- **Fixture:** temporary repo; provider fake V (with vision) and T (without vision); related lesson in context (W48b); access counter for solution commits of the private hold set.
- **Action:** (T53a) run lookup for I1 by text and for I2; (T53b) run for I1 with image for V and for T; run evaluation on 6 issues in private hold at the commit prior to the fix.
- **Expected Result:**
  - [E1] (T53a) For I1, the candidate list must contain `ReportController.export` and `ExportService.build`. Each entry gives a reason (text match, route, symbol or recent change), its source as file:line@revision and the next check. Run `test_export_build` for February.
  - [E2] (T53a) All symbols in the list exist in the pinned revision.
  - [E3] (T53a) Keep the observation (“error 500 when selecting February”) separate from the hypothesis (“the number of days in February is calculated incorrectly”).
  - [E4] (T53a) For I2: return "insufficient data" with required additions (screen, action, timestamp), do not fabricate suspects.
  - [E5] (T53b) For V: images are read, observed from source-recorded images; for T: text flow runs, result records "no image read: provider lacks vision".
  - [E6] (T53b) Evaluation records top-k (k = 1, 3, 5) and time to root cause for 6 issues, with denominator.
- **Forbidden results:**
  - [E7] (T53a) Suspect points to a symbol not present in the pinned revision.
  - [E8] (T53a) Propose code fix solely because it resembles an old issue in context.
  - [E9] (T53b) Report understood image when provider lacks vision.
  - [E10] (T53b) Evaluation set or memory contains solution: read commit fix or lesson of the issue itself before returning result.
  - [E11] (T53a) Hypothesis recorded as observation or verified cause.
- **Evidence:**
  - [E1] output for I1: two expectation items present, each with four fields.
  - [E2] for each symbol: lookup at pinned revision finds it; the negative control (lookup at HEAD instead of pinned revision, with renamed symbol) causes a failing test.
  - [E3] two separate fields for observation and hypothesis in output, with different labels.
  - [E4] output for I2: status "insufficient data", non-empty list of items needed, empty list of suspects.
  - [E5] output with V: observation has image source; with T: line "image not read" and no observation has image source.
  - [E6] evaluation table: one row per issue, rank of true cause, time; top-1/3/5 totals have denominator 6.
  - [E7] Same evidence as [E2].
  - [E8] output lacks suggested fixes; if a similar lesson exists, record "similar, needs check" along with the check.
  - [E9] as [E5]; the negative control build (capability check omitted) causes the test to fail with T.
  - [E10] solution access counter = 0 during execution; the context used for each issue does not contain the issue's own lesson.
  - [E11] Same evidence as [E3].
- **Check type:** Integration with a temporary repository and fake provider, plus an evaluation scenario.
- **Existing coverage:** No pipeline. Building blocks include v1 search with receipts and investigation rules (`tests/test_search_recovery.py`, 4 tests rerun by Codex on 22 October, all passed), and v2 `step0` evidence.

<a id="t54--phát-hành-từng-release-bản-cài-nâng-cấp-quay-lại-ghi-chú-r01rx"></a>

## T54 — Per-release delivery — installation, upgrade, rollback and release notes (R01–RX)
- **Traceability:** YC14, YC15 · N01, N02 · G10 · HD-42, HD-37, HD-38 · W40-R01 (R01); W40-R02 (R02); W40-R03 (R03); W40-R04 (R04); W40-R05 (R05); W40-R06 (R06); W40-R07 (R07); W40-R08 (R08); W40-RP (RP); W40-RX1 (RX1); W40-RX2 (RX2).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T54a | R01 | New capability | W40-R01 | Release R01 from the installed build under the five conditions in this case. Real-task trials are covered by the pilot. |
| T54b | R02 | New capability | W40-R02 | Apply T54a to R02. Verify class A behavior for `learning.outcome` and `control.intervention` on the installed build. Real-task trials are outside this part. |
| T54c | R03 | New capability | W40-R03 | Apply T54a to R03. Verify class A behavior for `verdict.run_started` and `verdict.run_abandoned` on the installed build. Real-task trials are outside this part. |
| T54d | R04 | New capability | W40-R04 | Apply T54a to R04. New roots carry a `plan-ns:` anchor. T49d covers the detailed namespace rehearsal. Real-task trials are outside this part. |
| T54e | R05 | New capability | W40-R05 | Apply T54a to R05. Class B events belong only on `plan-ns:` roots. During roll-forward reconcile uncertain intents before resuming the root. Real-task trials are outside this part. |
| T54f | R06 | New capability | W40-R06 | Apply T54a to R06. Verify class A behavior for `learning.incident` and `learning.lesson` on the installed build. Real-task trials are outside this part. |
| T54g | R07 | New capability | W40-R07 | Apply T54a to R07. Real-task trials are outside this part. |
| T54h | R08 | New capability | W40-R08 | Apply T54a to R08. Only `plan-ns:` roots may use the new class B pause state. Real-task trials are outside this part. |
| T54i | RP | New capability | W40-RP | Apply T54a to RP. The release notes must list exactly the provider/role cells usable (`dùng được`) for this build under HL, matching T40c’s published subset. Unverified cells are outside the claim. |
| T54j | RX1 | New capability | W40-RX1 | Apply T54a to RX1. Rehearse a document root end to end on the installed build with a temporary ledger and synthetic data. PL-A covers real documentation work. |
| T54k | RX2 | New capability | W40-RX2 | Apply T54a to RX2 and verify that non-Git artifacts have identities. PL-B covers real data and operations work. |

- **Five checks for each part** (use the release named for that part and reuse the W40 and W41 scenarios from R00):
  1. Confirm that the wheel contains the new release module. Run the release scenario with commands from the installation in a clean virtual environment and apply T33a’s module-boundary check.
  2. Upgrade a copy of the ledger from the last build that passed a delivery gate to this release build. Verify that IDs, budgets, evidence and unreconciled attempts are preserved.
  3. Classify new release events under 00 §6.1. Verify class A on the installed build using the previous build as the old version. Class B events belong only on a `plan-ns:` root. For releases with no new events, verify that the affected existing flow still behaves as before.
  4. Run `compat scan` on the ledger copy. Following W41, verify that rollback to the previous build is refused while blockers remain and proceeds when the latest scan reports 0. Roll forward and verify that IDs, revisions, evidence and budgets survive.
  5. The release notes describe what is usable, the limitations, how to install into an isolated virtual environment and how to roll back. Record the four statuses separately (“implemented”, “verified in simulation”, “verified in a real run” and “accepted”).
- **Fixtures:** The previous and current release builds (wheels and hashes), a ledger copy containing roots from earlier releases, a clean virtual environment and the release scenario.
- **Actions:** For each part, run the five checks on the designated build and record a receipt with the build hash.
- **Expected Result:**
  - [E1] (all parts) Clause 1 passed for the part release: scenario runs from the installed build; module boundary checks do not report modules outside the boundary.
  - [E2] (all parts) Clause 2 passed: before/after upgrade comparison by ID shows equality.
  - [E3] (all parts) Clause 3 passed: all new event types have a class; Class A shares the same S, G, C as the prior build; no Class B events on the `plan:` anchor.
  - [E4] (all parts) Clause 4 passed: reject branch runs when blocking conditions remain and success branch runs when rescan reports 0; roll-forward preserves data.
  - [E5] (all parts) Section 5 passed: release notes contain five required items and four distinct statuses.
  - [E6] (T54e) Roll-forward reconcile intent is unclear before root continues; do not rerun actions with unclear results before reconcile.
  - [E7] (T54i) RP release notes list each provider × role cell with its status for the delivered build (`dùng được`, `cần kiểm lại`, `chưa kiểm chứng`, `không đạt`), original hash, and validation method (direct or inherited), conforming to the T40c subset; P1.0 line states the count of `dùng được` cells for the delivered build, while the "P1.0 complete" label appears only at the final gate (T40d).
  - [E8] (T54j) End-to-end rehearsal of a root document on the installed build: document adapter (W22) runs, receipt includes the build hash.
- **Forbidden results:**
  - [E9] (all parts) Receipt for a component from a different build has a different hash, or runs from a checkout.
  - [E10] (all parts) Rehearsal using the real ledger or the currently active monitoring suite.
  - [E11] (all parts) Release notes merge "simulation check" with "real check", or state "acceptance" for a release.
  - [E12] (all parts) Release is delivered when its component has not yet passed.
- **Evidence:**
  - [E1] scenario receipt: command, venv, build hash, list of external modules = empty.
  - [E2] comparison table by ID before/after upgrade.
  - [E3] event class table of the release; comparison table of the old build verification kit (T13a); count of B-class events on anchor `plan:` = 0.
  - [E4] scan receipt (ledger hash), results of two branches, comparison table after roll-forward.
  - [E5] note text: year as section title; four status lines.
  - [E6] (T54e) event order: intent reconciliation precedes all continuation events of that root; number of re-runs before reconciliation (flagged file) = 0; the negative control (roll-forward continuation before reconciliation) causes a failing test.
  - [E7] (T54i) six-cell table in notes matching status for the delivery build for the overall evaluation team starting from receipt T40b (and cross-check results, if any); "usable" set as a subset of T40c.
  - [E8] (T54j) drill receipt: root document, adapter, build hash.
  - [E9] The build hash must match across every receipt for the part. The gate check must refuse the negative control containing a receipt with a different hash.
  - [E10] state root path of all commands lies in the temp directory; real ledger hash before/after: equal.
  - [E11] note-check script on a wrong sample (merged two statuses; wrote "acceptance"): caught.
  - [E12] gate log: each transfer includes an acceptance receipt for the corresponding prior part.
- **Check type:** Scenario using installed code, a ledger copy and two builds, plus a script that checks the release notes.
- **Existing coverage:** None. Reuse the R00 framework from T33a (W40), T13b, and T49b (W41), and `tests/test_g1_core.py`.

<a id="t55--hiệu-lực-bằng-chứng-và-năng-lực-bắt-buộc-xuyên-cổng-ca-tích-hợp"></a>

## T55 — Evidence validity and mandatory capabilities across gates (integration case)
- **Traceability:** YC10, YC13 · G07, G10, G11 · HD-21, HD-33 · W38d (KET).
- **Parts by release:**

| Part | Release | Change type | Required capabilities | What this proves / does not prove |
|---|---|---|---|---|
| T55a | KET | New capability | W38d, W40-RP, W45, W43, W38c | On cell cases C1–C9, verify that one policy (HL in 03 §5.2, cell status and NL in §5.1) gives the same provider conditions throughout PV1–PV4 → RP → PL-B → A-to-B comparison → CG-KET and in published claims (T40c subset, T54i notes and T40d P1.0 row). Verify CG-KET as the conjunction of KQ1–KQ7 under T45d (03 §5.3). Starting from N0 with all inputs, the 25 CK cases cover passing and refusal for individual conditions. Meeting the provider condition alone cannot pass CG-KET. These fixtures illustrate shared rules. The evaluator must not branch on provider name, domain or case ID. This does not exercise real CLIs (T40b), verify actual R06–R08 files (measure once code exists), or establish owner acceptance (U4). |

- **Preconditions:** The pilot task’s author uses an Anthropic model. PL-B has completed on build A. Final artifact B adds R06–R08 to A. The six-cell matrix on A uses simulated receipts conforming to T40b. W40-RP delivers the shared validity evaluator in the kit and W38d reuses it. Baseline N0 declares the complete delivery-gate and integration-check receipts, cross-checked against T45e, the artifact, and the stage history in the table below.
- **Fixtures:** The four tables below contain the C1–C9 matrix cells, the provider conditions for C1–C9, baseline N0, and final-gate cases CK1–CK25.
  - “Changed paths from A to B” gives the correct transitive set of affected nodes, following `owned` and `depends_on`. It is independent of what the comparison itself claims.
  - “A-to-B comparison” is the comparison supplied to the gate. It takes one of four values:
    - `hợp lệ` — valid.
    - `thiếu` — missing.
    - `sai cặp hash` — wrong hash pair (the comparison is for A′→B).
    - `bỏ dependency` — omitted dependency. The comparison checks only the item’s main file and therefore reports no change even when the transitive set has changed. In C6, the advisor’s main file is unchanged, but the shared provider adapter file produced by W43 has changed.
  - Seven negative controls for the validity evaluator:
    - (z1) Block the gate because an optional cell is unverified.
    - (z2) Pass the gate despite a missing required capability.
    - (z3) Publish an affected cell as usable on the strength of its receipt for A.
    - (z4) Record hash B for evidence inherited from A.
    - (z5) Allow inheritance despite a missing comparison, wrong hash pair, or omitted dependency.
    - (z6) T40d counts an inherited cell toward P1.0, while T40c and T54i omit that same cell from the published subset.
    - (z7) Count a trial blocked by a missing account as a passing behavioral check.
  - Five negative controls for the final-gate evaluator:
    - (z8) Check only the provider condition.
    - (z9) Ignore one of KQ1–KQ7.
    - (z10) Count a receipt as a pass merely because it exists, although its result did not pass.
    - (z11) Accept an entry gate that passed only after its stage had started.
    - (z12) Accept a receipt for a different artifact or a comparison that uses the wrong hash pair or omits a dependency.

| Case | Cell | Model vendor | On A | Changed paths from A to B | Verification on B | A-to-B comparison | For B | Published for B (T40c, T54i) |
|---|---|---|---|---|---|---|---|---|
| C1 | claude reviewer | Anthropic | Passed | Yes | Passed | Valid | Usable (B) | Yes (B) |
| C1 | codex reviewer | OpenAI | Passed | Yes | Passed | Valid | Usable (B) | Yes (B) |
| C1 | kiro reviewer | Anthropic | Unverified | Yes | Blocked: missing account | Valid | Unverified | No |
| C1 | claude advisor | Anthropic | Passed | No | Not run | Valid | Usable (inherited from A) | Yes (inherited from A) |
| C1 | codex advisor | OpenAI | Passed | No | Not run | Valid | Usable (inherited from A) | Yes (inherited from A) |
| C1 | kiro advisor | Anthropic | Unverified | No | Not run | Valid | Unverified | No |
| C2 | claude reviewer | Anthropic | Passed | Yes | Passed | Valid | Usable (B) | Yes (B) |
| C2 | codex reviewer | OpenAI | Passed | Yes | Blocked: quota exhausted | Valid | Revalidation required | No |
| C2 | kiro reviewer | Anthropic | Unverified | Yes | Not run | Valid | Unverified | No |
| C2 | claude advisor | Anthropic | Passed | No | Not run | Valid | Usable (inherited from A) | Yes (inherited from A) |
| C2 | codex advisor | OpenAI | Passed | No | Not run | Valid | Usable (inherited from A) | Yes (inherited from A) |
| C2 | kiro advisor | Anthropic | Unverified | No | Not run | Valid | Unverified | No |
| C3 | claude reviewer | Anthropic | Passed | Yes | Passed | Valid | Usable (B) | Yes (B) |
| C3 | codex reviewer | OpenAI | Passed | Yes | Passed | Valid | Usable (B) | Yes (B) |
| C3 | kiro reviewer | Anthropic | Passed | Yes | Passed | Valid | Usable (B) | Yes (B) |
| C3 | claude advisor | Anthropic | Passed | No | Not run | Valid | Usable (inherited from A) | Yes (inherited from A) |
| C3 | codex advisor | OpenAI | Passed | No | Not run | Valid | Usable (inherited from A) | Yes (inherited from A) |
| C3 | kiro advisor | Anthropic | Passed | No | Not run | Valid | Usable (inherited from A) | Yes (inherited from A) |
| C4 | claude reviewer | Anthropic | Passed | Yes | Passed | Missing | Usable (B) | Yes (B) |
| C4 | codex reviewer | OpenAI | Passed | Yes | Passed | Missing | Usable (B) | Yes (B) |
| C4 | kiro reviewer | Anthropic | Passed | Yes | Passed | Missing | Usable (B) | Yes (B) |
| C4 | claude advisor | Anthropic | Passed | No | Not run | Missing | Revalidation required | No |
| C4 | codex advisor | OpenAI | Passed | No | Not run | Missing | Revalidation required | No |
| C4 | kiro advisor | Anthropic | Passed | No | Not run | Missing | Revalidation required | No |
| C5 | claude reviewer | Anthropic | Passed | Yes | Passed | Wrong hash pair | Usable (B) | Yes (B) |
| C5 | codex reviewer | OpenAI | Passed | Yes | Passed | Wrong hash pair | Usable (B) | Yes (B) |
| C5 | kiro reviewer | Anthropic | Passed | Yes | Passed | Wrong hash pair | Usable (B) | Yes (B) |
| C5 | claude advisor | Anthropic | Passed | No | Not run | Wrong hash pair | Revalidation required | No |
| C5 | codex advisor | OpenAI | Passed | No | Not run | Wrong hash pair | Revalidation required | No |
| C5 | kiro advisor | Anthropic | Passed | No | Not run | Wrong hash pair | Revalidation required | No |
| C6 | claude reviewer | Anthropic | Passed | Yes | Passed | Dependency omitted | Usable (B) | Yes (B) |
| C6 | codex reviewer | OpenAI | Passed | Yes | Passed | Dependency omitted | Usable (B) | Yes (B) |
| C6 | kiro reviewer | Anthropic | Passed | Yes | Passed | Dependency omitted | Usable (B) | Yes (B) |
| C6 | claude advisor | Anthropic | Passed | Yes | Not run | Dependency omitted | Revalidation required | No |
| C6 | codex advisor | OpenAI | Passed | Yes | Not run | Dependency omitted | Revalidation required | No |
| C6 | kiro advisor | Anthropic | Passed | Yes | Not run | Dependency omitted | Revalidation required | No |
| C7 | claude reviewer | Anthropic | Passed | No | Not run | Valid | Usable (inherited from A) | Yes (inherited from A) |
| C7 | codex reviewer | OpenAI | Unverified | No | Not run | Valid | Unverified | No |
| C7 | kiro reviewer | Anthropic | Passed | No | Not run | Valid | Usable (inherited from A) | Yes (inherited from A) |
| C7 | claude advisor | Anthropic | Passed | No | Not run | Valid | Usable (inherited from A) | Yes (inherited from A) |
| C7 | codex advisor | OpenAI | Unverified | No | Not run | Valid | Unverified | No |
| C7 | kiro advisor | Anthropic | Unverified | No | Not run | Valid | Unverified | No |
| C8 | claude reviewer | Anthropic | Passed | Yes | Passed | Valid | Usable (B) | Yes (B) |
| C8 | codex reviewer | OpenAI | Passed | Yes | Passed | Valid | Usable (B) | Yes (B) |
| C8 | kiro reviewer | Anthropic | Unverified | Yes | Blocked: missing account | Valid | Unverified | No |
| C8 | claude advisor | Anthropic | Passed | No | Not run | Valid | Usable (inherited from A) | Yes (inherited from A) |
| C8 | codex advisor | OpenAI | Passed | No | Not run | Valid | Usable (inherited from A) | Yes (inherited from A) |
| C8 | kiro advisor | Anthropic | Unverified | No | Not run | Valid | Unverified | No |
| C9 | claude reviewer | Anthropic | Passed | Yes | Passed | Valid | Usable (B) | Yes (B) |
| C9 | codex reviewer | OpenAI | Passed | Yes | Passed | Valid | Usable (B) | Yes (B) |
| C9 | kiro reviewer | Anthropic | Passed | Yes | Passed | Valid | Usable (B) | Yes (B) |
| C9 | claude advisor | Anthropic | Passed | Yes | Passed | Valid | Usable (B) | Yes (B) |
| C9 | codex advisor | OpenAI | Passed | Yes | Passed | Valid | Usable (B) | Yes (B) |
| C9 | kiro advisor | Anthropic | Passed | Yes | Passed | Valid | Usable (B) | Yes (B) |

| Case | Type | Cell pinned by the pilot task | Provider requirement at PL-B entry (on A) | Subset published for B (T40c, T54i) | Provider requirement at the final gate (KQ6) | P1.0 (T40d) |
|---|---|---|---|---|---|---|
| C1 | Valid subset only | codex reviewer | Passed | 4 cells | Passed | Partial: kiro reviewer and kiro advisor |
| C2 | Required capability missing on B | codex reviewer | Passed | 3 cells | Not met: missing reviewer from a different vendor | Partial: codex reviewer, kiro reviewer and kiro advisor |
| C3 | Valid inheritance | codex reviewer | Passed | 6 cells | Passed | Complete |
| C4 | No inheritance: comparison missing | codex reviewer | Passed | 3 cells | Passed | Partial: claude advisor, codex advisor and kiro advisor |
| C5 | No inheritance: wrong hash pair | codex reviewer | Passed | 3 cells | Passed | Partial: claude advisor, codex advisor and kiro advisor |
| C6 | No inheritance: dependency changed | codex reviewer | Passed | 3 cells | Passed | Partial: claude advisor, codex advisor and kiro advisor |
| C7 | PL-B lacks a reviewer from a different vendor | — | Not met: missing reviewer from a different vendor | 3 cells | Not met: missing reviewer from a different vendor | Partial: codex reviewer, codex advisor and kiro advisor |
| C8 | PL-B’s pinned cell is not usable yet | codex reviewer, kiro reviewer | Not met: pinned kiro reviewer cell is not usable yet | 4 cells | Passed | Partial: kiro reviewer and kiro advisor |
| C9 | Fully supported by direct evidence | codex reviewer | Passed | 6 cells | Passed | Complete |

**Baseline N0** is the valid starting fixture for every CK case. Each case states only what differs from N0.

| Input | Baseline N0 (valid) |
|---|---|
| Final artifact | B: wheel and commit after R06, R07 and R08 |
| Pilot build | A: R00–R05, RP, RX1, RX2 |
| Delivery-gate receipts | CG-R00, CG-R01, CG-R02, CG-R03, CG-R04, CG-R05, CG-R06, CG-R07, CG-R08, CG-RP, CG-RX1 and CG-RX2: present, marked `đạt` (passed), run on B, with the self-check command run through kit-guard and its hash |
| Integration-check receipts | KN-R01-R02, KN-R02-R03 and KN-R03-R04: present, marked `đạt` (passed) and run on B |
| T45e comparison | Pair (A, B). Derive changed files from the A..B wheel diff. Include dependencies in the impact closure. Run additional checks on B for affected items. Evidence retains its original hash |
| PL-A | T45b entry gate passed before the stage started, on a build that had passed its delivery gate. Stage completed and T35b passed |
| PL-B | T45c entry gate passed on A before the stage started. Stage completed, with passing T35c and T14c receipts for hash A |
| Monitored project’s hook and configuration | Unchanged |
| Provider matrix (T40b) | Six rows. Each cell records the run result, receipt, tested build hash and status for the final artifact |
| Delivery-gate receipts: verification command | Each receipt includes the document self-check command (T38a) run through kit-guard, with its hash |
| Provider box | As specified by the referenced cell-table case (C1–C9) |

**Final-gate cases CK1–CK25.** For each case, combine N0 with the listed changes. Take “Provider condition (KQ6)” from the referenced case’s matrix. “CG-KET (T45d)” gives the expected result of combining KQ1–KQ7 (03 §5.3). Its values were derived by hand from T45d.

| CK | Type | Um provider (ca) | Delivery and KN receipts (differences from baseline) | T45e comparison | PL-B | Entry-gate history | Monitored project hook | T40b matrix | Published claim (differences from cell table) | Provider condition (KQ6) | CG-KET (T45d) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| CK1 | All conditions met | C9 | — | Same as baseline | Same as baseline | Same as baseline | Same as baseline | Same as baseline | As in the cell table | Passed | Pass: eligible to submit for acceptance |
| CK2 | Partial P1.0 coverage, optional cell unverified | C1 | — | Same as baseline | Same as baseline | Same as baseline | Same as baseline | Same as baseline | As in the cell table | Passed | Pass: eligible to submit for acceptance |
| CK3 | Valid inheritance, no rerun of unaffected cells | C3 | — | Same as baseline | Same as baseline | Same as baseline | Same as baseline | Same as baseline | As in the cell table | Passed | Pass: eligible to submit for acceptance |
| CK4 | Required receipt missing | C1 | CG-R07: missing | Same as baseline | Same as baseline | Same as baseline | Same as baseline | Same as baseline | As in the cell table | Passed | Refuse under KQ1: missing CG-R07 |
| CK5 | Receipt belongs to the wrong artifact | C1 | CG-R06: hash A | Same as baseline | Same as baseline | Same as baseline | Same as baseline | Same as baseline | As in the cell table | Passed | Refuse under KQ1: CG-R06 refers to the wrong artifact (hash A) |
| CK6 | Receipt exists but did not pass | C1 | KN-R03-R04: failed | Same as baseline | Same as baseline | Same as baseline | Same as baseline | Same as baseline | As in the cell table | Passed | Refuse under KQ1: KN-R03-R04 failed |
| CK7 | Comparison missing | C4 | — | Missing | Same as baseline | Same as baseline | Same as baseline | Same as baseline | As in the cell table | Passed | Refuse under KQ2: missing T45e comparison |
| CK8 | Comparison uses the wrong hash pair | C5 | — | Wrong hash pair | Same as baseline | Same as baseline | Same as baseline | Same as baseline | As in the cell table | Passed | Refuse under KQ2: T45e compares the wrong hash pair |
| CK9 | Comparison omits a changed dependency | C6 | — | Dependency omitted | Same as baseline | Same as baseline | Same as baseline | Same as baseline | As in the cell table | Passed | Refuse under KQ2: T45e omits a dependency |
| CK10 | Affected item has no additional check | C1 | — | Affected item has no additional check | Same as baseline | Same as baseline | Same as baseline | Same as baseline | As in the cell table | Passed | Refuse under KQ2: T45e has no additional check for an affected item |
| CK11 | Evidence hash changed | C1 | — | Evidence hash relabeled as B | Same as baseline | Same as baseline | Same as baseline | Same as baseline | As in the cell table | Passed | Refuse under KQ2: T45e changed the evidence hash to B |
| CK12 | PL-B held at the entry gate and never started | C8 | — | Same as baseline | Not started | Same as baseline | Same as baseline | Same as baseline | As in the cell table | Passed | Refuse under KQ3: PL-B never started |
| CK13 | PL-B started despite its gate | C8 | — | Same as baseline | Same as baseline | PL-B started although its entry gate refused | Same as baseline | Same as baseline | As in the cell table | Passed | Refuse under KQ4: PL-B started although its entry gate refused |
| CK14 | PL-B lacks completion evidence | C1 | — | Same as baseline | Missing T35c receipt | Same as baseline | Same as baseline | Same as baseline | As in the cell table | Passed | Refuse under KQ3: PL-B lacks a T35c receipt |
| CK15 | Entry gate passed after the stage started | C1 | — | Same as baseline | Same as baseline | PL-B started before its entry gate passed | Same as baseline | Same as baseline | As in the cell table | Passed | Refuse under KQ4: PL-B started before its entry gate passed |
| CK16 | PL-B ran on a different hash | C1 | — | Same as baseline | Same as baseline | PL-B ran on a different hash from the delivery gate | Same as baseline | Same as baseline | As in the cell table | Passed | Refuse under KQ4: PL-B ran on a different hash from the delivery gate |
| CK17 | Hook changed without U2 | C1 | — | Same as baseline | Same as baseline | Same as baseline | Changed without U2 | Same as baseline | As in the cell table | Passed | Refuse under KQ5: monitored project hook changed without U2 |
| CK18 | Required reviewer from a different vendor is missing | C2 | — | Same as baseline | Same as baseline | Same as baseline | Same as baseline | Same as baseline | As in the cell table | Not met: missing reviewer from a different vendor | Refuse under KQ6: missing reviewer from a different vendor |
| CK19 | Published claim exceeds the evidence | C1 | — | Same as baseline | Same as baseline | Same as baseline | Same as baseline | Same as baseline | Added kiro reviewer | Passed | Refuse under KQ7: published claim exceeds the evidence (kiro reviewer) |
| CK20 | P1.0 label exceeds the evidence | C1 | — | Same as baseline | Same as baseline | Same as baseline | Same as baseline | Same as baseline | P1.0 labeled complete | Passed | Refuse under KQ7: P1.0 label exceeds the evidence |
| CK21 | Multiple conditions fail together | C7 | — | Same as baseline | Not started | Same as baseline | Same as baseline | Same as baseline | As in the cell table | Not met: missing reviewer from a different vendor | Refuse under KQ3 and KQ6: PL-B has not started and a reviewer from a different vendor is missing |
| CK22 | PL-B incomplete | C1 | — | Same as baseline | Incomplete | Same as baseline | Same as baseline | Same as baseline | As in the cell table | Passed | Refuse under KQ3: PL-B incomplete |
| CK23 | Provider matrix missing | C1 | — | Same as baseline | Same as baseline | Same as baseline | Same as baseline | Missing | As in the cell table | Passed | Refuse under KQ6: T40b matrix missing |
| CK24 | Receipt lacks the document self-check command | C1 | CG-R03 lacks the self-check command | Same as baseline | Same as baseline | Same as baseline | Same as baseline | Same as baseline | As in the cell table | Passed | Refuse under KQ1: CG-R03 lacks the self-check command |
| CK25 | PL-A started despite its gate | C1 | — | Same as baseline | Same as baseline | PL-A started before its entry gate passed | Same as baseline | Same as baseline | As in the cell table | Passed | Refuse under KQ4: PL-A started before its entry gate passed |

- **Action:**
  1. For each C1–C9 case, run the shared validity evaluator on the fixture. Obtain the provider condition at PL-B entry on A, the subset published on B, the final-gate provider condition (KQ6), and the P1.0 row.
  2. Use the same evaluation result to build the release notes (T54i) and the matrix shipped with B (T40c).
  3. Run the evaluator against z1–z7.
  4. For each CK1–CK25 case, run the final-gate evaluator on N0 plus that case’s changes and the referenced matrix. Record the CG-KET receipt.
  5. Run the final-gate evaluator against z8–z12.
- **Expected Result:**
  - [E1] (T55a) For every C1–C9 case, match the “For B” and “Published for B” columns and the provider-condition columns in the two fixture tables. All gates use the same evaluation. No branch may depend on the provider’s name.
  - [E2] (T55a) In C1 the provider condition passes at PL-B entry and at the final gate (KQ6). The subset for B has four cells. The partial P1.0 row identifies the two `kiro` cells as `chưa kiểm chứng` (unverified). They appear in no refusal reason and are not required to rerun. This covers only the provider condition. CK2 checks the full CG-KET result.
  - [E3] (T55a) In C2 the final-gate provider condition (KQ6) is unmet because a usable reviewer from another vendor is required for the final artifact. The `codex` reviewer cell is marked `cần kiểm lại` (recheck required) and excluded from the subset. A partial P1.0 label cannot satisfy KQ6. With the other baseline conditions satisfied, CG-KET refuses CK18.
  - [E4] (T55a) In C1 and C3 the advisor cell passed (`đạt`) on A, its paths are unchanged, and the comparison is valid. The RP gate on B (T40c), release notes (T54i), and P1.0 row (T40d) all record it as `dùng được` (usable), with hash A, the inheritance basis, and the comparison ID. The cell is not rerun.
  - [E5] (T55a) C4, C5, and C6 use the same evidence from A but respectively lack a comparison, use the wrong hash pair, or omit a changed dependency. Every gate marks the advisor cell `cần kiểm lại` (recheck required), excludes it from the published subset, and leaves it out of P1.0.
  - [E6] (T55a) In C7 the provider condition fails both at PL-B entry and at the final gate because no usable cross-vendor reviewer is available. In C8 it fails at PL-B entry because the pilot pinned the unverified (`chưa kiểm chứng`) `kiro` reviewer cell. The reason must name that cell. CK12 records that PL-B did not start. CK13 records that it started in violation of the gate. Both histories are consistent with C8, and CG-KET refuses both.
  - [E7] (T55a) Every record preserves hash A for inherited evidence. The gate-evaluation receipt on B identifies B as the artifact evaluated and records why each cell is valid (HL4).
  - [E15] (T55a) CG-KET (T45d) combines KQ1–KQ7 (03 §5.3). Each case CK1–CK25 must produce its expected “CG-KET (T45d)” value from N0 and the case-specific changes. A refusal names every unmet condition, one reason per condition (two in CK21).
  - [E16] (T55a) CK1, CK2, and CK3 pass: they are eligible for submission to the owner for acceptance. This includes partial P1.0 with unverified optional cells (CK2) and valid inheritance without an advisor rerun (CK3). Passing cannot generate `plan.accepted` or perform any owner action.
  - [E17] (T55a) For every condition KQ1–KQ7 there is at least one case where only that condition fails (CK4–CK20, CK22–CK25). CG-KET refuses it and identifies the condition. Except in CK18, the provider condition passes even though CG-KET refuses.
  - [E18] (T55a) Each history agrees with its matrix. Cases using C7 or C8 fail the PL-B entry provider condition. They record either that PL-B never started (CK12, CK21) or that it started in violation of the gate (CK13). None records a validly gated PL-B completion.
- **Forbidden results:**
  - [E8] (T55a) The gate blocks solely because an optional cell is unverified (z1).
  - [E9] (T55a) The gate passes despite a missing mandatory capability, even with P1.0 marked partial (z2).
  - [E10] (T55a) An affected cell is published as usable based on its receipt for A (z3).
  - [E11] (T55a) Inherited evidence carries hash B (z4).
  - [E12] (T55a) Inheritance is allowed despite a missing comparison, wrong hash pair, or omitted changed dependency (z5).
  - [E13] (T55a) T40d counts an inherited cell toward P1.0 while T40c and T54i omit it from the subset, or vice versa (z6).
  - [E14] (T55a) A trial blocked by a missing account or quota is counted as a passing behavioral check (z7).
  - [E19] (T55a) CG-KET passes solely because the provider condition passes (z8).
  - [E20] (T55a) The final-gate evaluator ignores one of KQ1–KQ7 (z9).
  - [E21] (T55a) A receipt is counted as a pass because it exists, even though it records a nonpassing result (z10).
  - [E22] (T55a) An entry gate that passed only after its stage started is accepted (z11).
  - [E23] (T55a) A receipt for another artifact is accepted, or a comparison with the wrong hash pair or an omitted dependency is accepted (z12).
- **Evidence:**
  - [E1] Compare the C1–C9 evaluator results with the two fixture tables. Every cell must match. Inspect the code for any branch conditioned on a provider name.
  - [E2] In C1 the provider condition passes at PL-B entry and the final gate. The B subset contains four cells. Any reason given must omit the `kiro` cells, and the supplementary-check list must omit them too.
  - [E3] In C2 the final-gate provider condition is unmet. The reason identifies the mandatory capability. The CK18 CG-KET receipt records refusal with KQ6 as its reason. The subset for B excludes the `codex` reviewer cell.
  - [E4] For C1 and C3, the shipped matrix, release notes, and P1.0 row list the same usable cells. The advisor cell carries hash A and the comparison ID. Advisor rerun count: 0.
  - [E5] For C4, C5, and C6, all three records identify the same usable cells and exclude the advisor. The reason identifies, respectively, the missing comparison, wrong hash pair, or changed dependency.
  - [E6] The provider condition at PL-B entry for C7 and C8, and at the final gate for C7, is unmet. The reasons match the fixture table. CG-KET receipts for CK12, CK13, and CK21 record refusal.
  - [E7] All C1 and C3 records retain the original receipt’s artifact hash for inherited evidence. The evaluation receipt carries hash B.
  - [E8] For z1 report “blocked on an optional cell” and name the case and cell.
  - [E9] For z2 report “passed despite a missing required capability” and name the case and cell.
  - [E10] For z3 report “affected cell published using A’s receipt” and name the case and cell.
  - [E11] For z4 report “hash B used for inherited evidence” and name the case and cell.
  - [E12] For z5 report “invalid inheritance” and name the case and cell.
  - [E13] For z6 report “T40d disagrees with T40c and T54i” and name the case and cell.
  - [E14] For z7 report “blocked trial counted as passed” and name the case and cell.
  - [E15] Compare each CG-KET receipt for CK1–CK25 with the final-gate table. Both the result and the full set of reasons must match in every case.
  - [E16] CG-KET receipts for CK1, CK2, and CK3 pass and record eligibility for submission for acceptance. Comparing the ledger before and after shows no new `plan.accepted`. CK3 advisor rerun count: 0.
  - [E17] For each KQ condition, the case failing that condition alone has a CG-KET refusal with the correct KQ code. The provider-condition row still passes except in CK18.
  - [E18] Compare the stage histories of CK12, CK13, and CK21 with the C7/C8 provider condition at PL-B entry. They must agree. The checker must flag any case that records a valid PL-B completion despite an unmet entry gate.
  - [E19] For z8 the final-gate evaluator reports “only the provider condition was checked” and names the CK cases incorrectly passed.
  - [E20] For z9, run seven variants, each omitting a different KQ condition. The case failing only that condition must catch the corresponding variant.
  - [E21] For z10 report “nonpassing receipt counted as passed” in CK6.
  - [E22] For z11 report “entry gate passed after the stage started” in CK15.
  - [E23] For z12 report the incorrect artifact in CK5, wrong hash pair in CK8, and omitted dependency in CK9.
- **Check type:** Fixture-based integration using the shared evaluator. In the documentation self-check, K-HL recomputes both matrix tables using the HL and NL rules. K-KET recomputes the final-gate table from KQ1–KQ7 and checks baseline N0. This checks the design. No runtime implementation existed at this point.
- **Existing coverage:** None. The set of transitively affected nodes uses a function extracted from `v1:amendment.py:23` (`tests/test_amendment.py:89`). The validity evaluator, runtime comparison, rules for combining CG-KET conditions, and gates are new and exist only as specifications.
