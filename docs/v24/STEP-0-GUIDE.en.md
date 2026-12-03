<a id="bước-0-đủ-để-làm-và-cách-chạy-node-mốc-24-c"></a>

# Step 0 prerequisites and node execution modes (milestone 2.4-C)

Short guide for 2.4-C landmark on `claude/onecrew-2.4-c` branch. Design: `outputs/onecrew-as-qc/ROADMAP-DESIGN-20261026.vi.md` §2.1, §2.2, §2.9, §7 (line 2.4-C). Stepping 0 root: `docs/v2-step0.vi.md`.

<a id="1-thẻ-bước-0"></a>

## 1. Step 0 Card

The contract adds no fields (`contract.FIELDS` remains the same). The card is a read-only view from the `plan proposal check` (W47) results and plan surveys.

The W47 proposal has three additional fields optional:

```json
{"preserve": [{"id": "K1", "text": "Báo cáo mới và API của nó giữ nguyên"}],
 "investigation": {"cap": {"minutes": 4, "calls": 4}, "paths": ["src/report", "docs/report.md"], "stop_when": "có câu trả lời trỏ file:dòng, hoặc hết trần"},
 "estimate": {"range": [600, 1800], "evidence": ["src/report/export.py:12"]}}
```

`estimate` can also be `{"status": "not_enough_data", "missing": "chưa có lần gỡ export nào được đo"}`.

If none of these three fields are used, they are checked **exactly as before**. Using one field enables additional card rules (within `proposal.RULES`, so the `plan approve` gate currently applies automatically; no second approval round):

| Code | When to be rejected |
|---|---|
| `preserve_missing` | change `modify`/`delete` without stating the same |
| `estimate_missing` / `estimate_unsourced` / `estimate_zero` | missing estimate; ceiling number without interval; interval without pointing basis; interval starting from 0; giving interval while unknown that estimate must wait |
| `investigation_unscoped` / `investigation_cap` / `investigation_over_cap` / `investigation_missing` | survey both project (`.`); ceiling outside 1–120 minutes, 1–50 turns; survey has over-ceiling; have unknown blocking options without declaring the survey |
| `unknown_open` | still unknown while approval must wait (`required_by: approval`) |
| `unknown_dropped_without_evidence` | unknown change is a decision that the previous check (the same request) recorded as open, now abandoned or self-recorded `closed` without proof of closing (`unknown.closed`, survey `answered`, decision of the owner `scope: unknown:<id>`) |
| `investigation_widened` | the next check the ceiling or investigation path has been fixed |

When enough cards are given (`enough: true`): the test result is `ok` (a priority option with a reason, any acceptance changes, correct destructive semantics, the holds, grounded estimates or "insufficient data"), no longer unknown changes are decided (`option_choice`, `approval`) are open, and the survey has not yet expired. The clear, in-right (`in_authority`) no additional options, mockups or questions are needed for the owner (`owner_requests: 0`).

View card (do not record anything in the ledger):

```
onecrew plan step0 show <plan>          # vài dòng tiếng Việt
onecrew plan step0 show <plan> --json   # đủ trường
```

The card estimate never becomes a running or budget ceiling: `plan approve` still writes `estimate.baseline` in `--estimate-file` as before.

<a id="2-trần-điều-tra-và-điểm-dừng"></a>

## 2. Investigation Ceiling and Stops

The survey ceiling is fixed by the first check that the declaration `investigation` is valid; the next time it is only kept or lowered. Declarations that are rejected by law are never used; cards without a valid survey do not open any surveys (never read the whole project).

When suggesting declaration `investigation`, each survey of step 0 reads only in the declaration `paths`, ends in `stop_when`, and the default ceiling of the survey is retrieved with the rest. The survey is rejected (nothing is written) when the total ceiling of surveys opened on the plan is no longer available. Total calculated on the whole plan, not on a revision: a survey whose answers are closed unknown by a new revision.

Investigation stops when no more unknowns can be decided, when the cap is reached, or when a survey ends `blocked`; the card records `stopped_because`. High unknown risks remaining open **stay open**: approval remains held at step 0, and after approval `onecrew unknown open --plan <plan> <key> --file <f.json>` (field `required_by` lists nodes) keeps required nodes, independent nodes still run. Nothing auto-closes unknowns.

<a id="3-chọn-cách-chạy-node-capability-execution-mode"></a>

## 3. Select how to run the node (capability `execution-mode`)

Root adds capability `execution-mode` (needs `sequential-engine`; `parallel-engine` for 2 slots) when `plan propose --workflow`. If root does not add capability, the engine will run as 2.3, no more writing.

For capability root, before each run the node worker engine select and write the reason:

| Modes | Meaning |
|---|---|
| `run_now` | run a node as usual; for second slot, "not yet, wait for turn" |
| `overlap` | run in parallel with other nodes in 2 slots, when two nodes are independent: other file write, not read file write other node, not shared label `resources` |
| `continue_worker` | continue attempt sequence of the node itself (after an unfinished result): no budget reset, keep proof; not keep model session |
| `tools` | run model-free checks (milestone only `command` or read-only adapters that don't issue calls/commands) of the produced node, don't create subtasks, don't occupy slots; model reviewer and master hand checks are never `tools`. Each run holds the node with a record `claimed`/`released` in the same transaction: the second run receives `tools_in_progress` at the same time. Respect labels `resources` and read↔write with the running worker (conflicts `wait`). Checker errors are re-tested up to 2 times each (node, generation, artifact), then use `engine verify` |
| `wait` | blocked; `reasons` state blocked (dependency, proprietary resources, unknown old attempt, out of budget, out of capacity) |

The order of consideration: permissions/dependency/proprietary resources/budget/old tempt/capacity → sufficient context packets → overlapping benefits against the delivery cost → running through existing admission. The delivery cost is calculated only when measured (preparation speed observed on the root × context of the previous node); if not measured, it is `unknown`, not 0, so it does not receive benefits (`handover_unknown`). Small nodes that receive large context do not occupy the second slot (`handover_exceeds_gain`) and the record advises to merge nodes when planning. A branch that receives nothing from another node can run in parallel under the specified assumption.

The record is in: action Q2 in `decision.recorded` (lock `mode-<inputs_sha>`), `node.started` (`mode`, `mode_reasons`, `mode_inputs_sha`, `session`, `context.restored_from`), and event `workflow.mode` (class B) for wait, capacity, unused second slot and run `tools`. Review only at step/batch.

Budget: engine does not wait for itself when the remaining budget is less than `budget_calls` of the node; it runs as 2.3 (the child receives the rest) and writes the reason `budget_tight`.

The record says exactly what happened: `node.started` record `overlap` but the next node is not running, then there is a record `workflow.mode` corrected (`corrects` = attempt, `run_now`, `partner_skipped:<node>`); the capacity wait at reserve hash calculated on the wait itself.

Commands: `onecrew engine step <plan> [--checks]`, `onecrew engine batch <plan> [--slots 1|2] [--checks]`, `--checks` on root with no capability are rejected, not run; `onecrew engine measure <plan>` (read only: time to first useful result, admission/preparation/execution segments, wait, check, redo; missing observation is `unknown`, overlapping branches merge, not add).

<a id="4-giữ-phiên-model"></a>

## 4. Hold Model Session

Currently no adapters keep sessions: all records have `session.reuse: false`, and `context.restored_from` which tells where context was reconstructed from (`source_snapshot`, `input_artifacts`, `resume_artifact`, `knowledge`). Never write "from resume_pack" restore (this is plan-level package). `reuse: true` is written only when the adapter declares capability `resume_session`, this attempt continues an earlier attempt of the same node string, the previous attempt session code is written at launch with this attempt code launch and receipt returned, the pin (provider, model, role) is constant and the role is worker (never reviewer). An attempt that manually reports a session code is not session keeping. No other adapters have been assigned this.

<a id="5-giới-hạn"></a>

## 5. Limitations

- Fixture proves laws and records, does not prove the proposed real model is right or runs faster; has not measured on the real provider.
- `size`, `in_authority` are still declared by AI themselves; the card is not considered "smallest" proof.
- The label `resources` is exclusive to one root; two different roots do not see each other's labels.
- The fixtures and scripts that use `list(namespaces.CAPABILITIES)`, answer_atomicity, answer_effects, evidence_binding, installed_features, installed_notifications, installed_unknowns, and wf_scenarios_r01_r04 are now also activated for `execution-mode`. Therefore, the path 2.4-C is also enabled. This path is not capable of functioning properly (all roots are currently not functional). This issue is addressed through separate tests performed by 2.3 and `OptIn`.
- Handover cost is model (preparation rate × observed context of worker first), not directly measure the node part after receiving.
- Capacity based on root state (max 2 attempts); do not consider CPU/RAM. Pipeline based on dependency as 2.5-B.
