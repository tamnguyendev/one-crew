<a id="onecrew-v2-và-v1--cái-gì-thêm-cái-gì-còn-nguyên"></a>

# What changed between OneCrew v1 and v2

Owner's decision, 19/10/2026: start v2 but keep all v1 code; v2 is a separate option. The L1 slice of v2 is in the `onecrew/v2/` subpackage.

<a id="v2-thêm-gì-l1"></a>

## v2 add what (L1)
- One function: Work contract for AI — plan with milestones, owner approves, each milestone has verdict with receipt, owner commissions.
- New verbs `onecrew plan propose|show|approve|accept|amend|enforce` and `onecrew verdict record|run`. Contracts store invariant in `<state-root>/plans/<tên>/v<N>.json` (hash contents); status is only ledger event on task anchor `plan:<tên>`.
- Plan name = request key of the job to be executed (`job submit --key <tên>`); gate looks up by that key.
- Six invariants locked in the code at L1: no approved plan, no dispatch; no verdict milestones, no passing; all `max_repairs` stopped and asked the owner a question; approval and acceptance only by `--by owner` (shell declaration `ONECREW_ACTOR` is AI rejected). Scope (hook), independent reviewer: not available (L2, L4).
- Dispatch gate **default OFF**. Enable: `plan enforce on --by owner --reference ...` (or `ONECREW_V2_REQUIRE_PLAN=1`). When enabled, all dispatch paths passing through `solution_gate.check` require an approved plan, even `--mode work` (previously bypassed SOL).

<a id="v1-còn-nguyên-ở-đâu"></a>

## Where is the v1 intact?
- v1 code is the remainder of `onecrew/` (≈120 modules), unchanged behavior. Only two small changes: `solution_gate.check` (one call to `require_plan`, ineffective when gate is off) and router `cli.py` (verb `plan`, `verdict`).
- Branch: `feat/qc-intake-mvp1` (@6aac8ea, v1 + QC MVP-1, v2 starting point, `claude/delivery-runtime-recovery`.

<a id="chạy-chỉ-v1"></a>

## Run only v1
Do not use verb `plan`/`verdict` and do not enable `plan enforce`; all old commands (`job`, `delivery`, `qc`, `work`, ...) run as before. A state-root never having run `plan enforce on` has no v2 gate (`plans/policy.json` does not exist).

<a id="quay-lại-v1"></a>

## Back to v1
- Disable gate: `plan enforce off --by owner --reference ...` (plans and events remaining in the ledger do not affect v1).
- Remove v2: checkout `feat/qc-intake-mvp1` (or revert the two fixes and delete `onecrew/v2/`, `tests/test_v2_l1.py`). Task anchors `plan:*` are job audits that have never been run; they are only in the task list.

<a id="chưa-kiểm-soát-nói-thẳng"></a>

## Not yet under control (to be honest).
Forced only in OneCrew process. AI with shell can still type `--by owner` or edit files in state-root; hooks and permission deny rules are L2's job. See `docs/v2-parking-lot.vi.md`.
