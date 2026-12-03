<a id="rd-a2--nối-lời-khuyên-vào-vòng-đời-chu-kỳ-2"></a>

# RD-A2 — integrating recommendations into the task lifecycle (cycle 2)

Base `01b10e1` (adapter RD-A1 `suggest` + shared Jev v1 client). Range: `review_advice.py`, `decision_client_core.py`, `step0.py`, a block CLI in `cli.py`, a neutral line in `compat.py`. No fix dispatcher/engine/verdict/hook (2.5-B). Only fake provider; not calling real Jev.

<a id="kiểm-kê-cái-đã-có-cái-thiếu"></a>

## Inventory (what exists, what is missing)

| Requirement | Already in RD-A1 | Missing (do at RD-A2) |
|---|---|---|
| Hint at step 0 / previous review option | `suggest(stage=step0\|review)`, stateless | call to root: `advise`, `advise_step0`, `advise_optional` read approved root, build true validity |
| Limit options by rights/policy/data | mandatory/standard does not send SKIP; option exact-fields, no provider/model | filter by grant of root (`command` need `authority.commands`, `investigation` need `authority.read`), write `withheld` + reason; external call permissions = `granted_actions: review_advice:suggest` |
| Budgets | caller passed `remaining_calls` (not proof) | admission + charge via `metered_verifier.ProviderCall` (Control attempt, root's common budget); no common budget / unchecked = no call; never take last call |
| Life cycle/idempotency | No | event neutral `review.advice_started` / `review.advice`, lock by (stage,node,review,validity); same input = record return; started no result = unknown, no playback |
| Cache/Save | No | receipt blob (`review-advice`) + event; reused only if revision/input/policy/budget matches; old version = `stale`, not reused |
| Entrances | No | `onecrew review advise` (`--show`, `--stage`, `--refresh`) a block in cli.py |
| Timeout/error/missing configuration | fallback policy holder | retain + no retry, no asking the user; `advise_optional` never throw operational errors into dispatcher |
| Provenance + short reason | `model`, `context_sha` | `provenance` full (revision, contract/policy/input/budget id, attempt Control, actor), `explain` short |
| Controlled Assessment | 28 test | labeled shift set, measure false-SKIP/call/delay (test `test_review_rda2_eval`) |

<a id="hành-vi-mong-đợi-viết-trước-khi-code"></a>

## Expected behavior (written before code)

1. Original approved, general budget, `granted_actions` has `review_advice:suggest`, ≥2 valid options, and ≥2 times: 1 call, 1 time counted into the original budget, record `started` then `review.advice` + receipt; pay `status=proposal`, `effective_action` = background policy.
2. Callback same input: 0 calls, `cache=hit`, same receipt.
3. Change revision/contract, policy, input (facts/options/brief) or budget (group revision): new key, old version says `stale`, not reused.
4. Mandatory/standard/deep: never has a choice of SKIP to be sent. The model requires SKIP (ID not provided) = incorrect schema = fallback.
5. Option needs root permissions not granted (command when `commands=false`) to be removed before sending, stating the reason; <2 useful = no calls, no fees.
6. No `granted_actions`, no general budget, root unchecked, lock not configured, remaining <2 turns: 0 calls, 0 ledger event calls, paid `skipped` + reason; background policy continues.
7. Timeout/error/bad scheduling: `fallback`, count 1 timeout (tryed HTTP), no retry, re-call with old record return input; `--refresh` new re-call, and only if previous timeout was not unknown.
8. Process dies midway through (has `started`, has no result): state `unknown`, never plays back (also blocked by Control's unknown attempt).
9. Root changes during an active call: the record writes `current=false` and is never reused.
10. All records: `grants_authority=false`, `authority=proposal_only`, no auto-reach, change reviewer or change provider.

<a id="phản-chứng-counterexample-phải-có"></a>

## Counter-complication (counterexample) must have

- SKIP requires mandatory milestone/policy standard; option field `provider`/`model`/`PASS`; model returns option out of set; probability of wrong sum; response contains key API.
- Two callers simultaneously with the same key: 1 call.
- Cache from old revisions is not used after the contract is changed (not only different key: check at read).
- Receipt blob wrong hash: not used, not implicitly recalled.
- There’s still 1 call left in the budget: no calls will be made during this time. The last call will be made for actual purposes.
- Do not write `review.advice*` to old `plan:` root (kind neutral class A, `compat.check_write` accepted).

<a id="giới-hạn-nói-thẳng"></a>

## Limit, say it out loud

- Fake provider does not prove the suggested quality of the real model; false-SKIP = 0 here proves structure (SKIP without path to `effective_action`), not Jev's judgment.
- Step 0 before approval does not have the original budget to charge: `advise_step0` runs only on the approved original with the general budget; the remaining pays `skipped: root_not_approved` (see decision to open D-RDA2-1).
- Label Control: calls to Jev pass through `ProviderCall` so Control labels provider `claude` / model `jev-advice` as a hold; real transport is Jev. So generalize this label in 2.5-B/session owner (don't edit `metered_verifier.py` here).

<a id="điểm-nối-cho-phiên-chính-không-sửa-file-của-25-b-ở-đây"></a>

## Connection point for main session (do not edit file of 2.5-B here)

`review_dispatch.optional`, immediately after `decision['action'] == 'REVIEW'` and checking facts, before `_request(...)`:

```python
result['advice'] = review_advice.compact(review_advice.advise_optional(ledger, root['selector'], node, review_id, facts=facts))
```

(add `review_advice` to `from . import ...` line of the file). The function never throws an error and does not change the dispatcher's decision; missing permissions/budget/locks returns `skipped` with a reason without calling anything. `tests/test_review_rda2_dispatch.py` runs this exact sequence using the engine's real facts (`review_dispatch._context`) and calls the real `optional`.

Step 0: `step0.advise_checks(ledger, name)` (hand call or from `plan_cli` after `plan step0 show`); step 0 (`step0.show_card`/`render_card`) tags show only the most recent save, no network calls, and remain `enough`/`not_enough`.

CLI: `onecrew review advise show --plan P [--node N]` (read), `onecrew review advise request --plan P --stage step0|review [--node N --review-id R --facts-file F] [--refresh]` (max. 1 turn of the original budget, only if the contract has approved level `granted_actions: review_advice:suggest`). Need Jev key (`TYPESAFE_API_KEY` or credential v1): not running at this cycle.

<a id="kết-quả-kiểm-fake-provider-log-trong-donecrewrunscycle2rdalogs"></a>

## Check result (fake provider; log in `D:\OneCrewRuns\cycle2\rda\logs`)

- Before code: `red-old-base.log` — run lifecycle test suite on base code: 23 `AttributeError` errors (missing functions, **not** negative control of behavior) + 1 behavior fail (no lifecycle call path to catch `entered`). Negative control of old core behavior: `StatelessLeaf` — two identical `suggest` requests are two calls, leaving no trace (old behavior, kept as is, this is why `advise` is needed).
- Following code: `tests.test_review_rda2_lifecycle` 25, `_dispatch` 5, `_surface` 7, `_eval` 13 (including total test). Narrow regression see table in the last report.
- Labeled evaluation (`rda2-eval.json`): 14 cases, 12 calls, 2 times the model requires SKIP to be blocked, false-SKIP 0, stale-reuse 0; all calls are through the original budget (charged == calls). Extra delay (loading machine): 230–1600 ms calls (mostly ledger recording + one attempt Control), ~15 ms retrieval. **No extrapolation for real model.**

<a id="quyết-định-mở-ngoài-phạm-vi-được-giao"></a>

## Opening Decision (outside the assigned scope)

- D-RDA2-1: step 0 before approval does not have a base budget; to suggest there, you need to set a limit before approval (second budget if you rush) or accept only after approval. Show: `skipped: root_not_approved`.
- D-RDA2-2: Control label `claude/jev-advice` for Jev calls (see Limit); should allow a provider explicit label at `ProviderCall` when 2.5-B is complete.
- D-RDA2-3: retained level `KEEP_CALLS=1` and permissions `review_advice:suggest` are my default selection; master can change.
