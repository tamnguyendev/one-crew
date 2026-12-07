<a id="rd-a1--adapter-gợi-ý-chưa-nối-runtime"></a>

# RD-A1 — recommendation adapter, not yet connected to the runtime

Baseline `bdb13bf` (product dev7 `6cb2fa9`). Scope assigned: a callable slice isolated, reusable Jev v1 client, fake provider on check; unchanged CLI/hook/engine/UI or real runtime. Baseline: roadmap/design/handoff `review-responsibilities-20261104`, design `work-history-jev-20261104` §RD-A and RV-T5. Do not consider this slice to be complete RD-A.

<a id="kết-quả"></a>

## Result

`onecrew.v2.review_advice.suggest` suggests the method/test point in the control options provided, common to step 0 (`stage='step0'`) and review boundary (`stage='review'`). Not the function to select the whole solution, not to read the source/self-investigate, not to conclude the work reached. No runtime path calls it itself in this slice.

- The background policy is still calculated by `review_policy.evaluate`; `effective_action` always keeps that value. Model only has `proposal_only`, no dispatch, no automatic application, no quality correction.
- Mandatory and policy standard/deep do not send a selection SKIP to the model. Unknown/finding/not-ready keep HOLD/DEFER and do not call. Policy light is suggested REVIEW with greater caution but does not apply itself, nor does it use the suggestion to reduce the number of reviews.
- Lack of configuration/rights/budget or below two useful options: no credential read, no network call. Right/budget is the information the caller transmits, not the adapter verifies the grant or budget booking.
- A request is up to 16KB, response64KB, timeout15s, no redirect/retry. Errors auth/timeout/schema resulting in policy fallback; no provider or key notifications are disclosed. Call count is the number of attempts HTTP, not the provider's charge proof.
- Return revision/contract/input/policy/budget identity and context hash for caller to access. Not cache/persist/reconcile; caller is not considered to return an identity as proof of identity valid at the time of application.

<a id="tái-sử-dụng"></a>

## Reuse

`decision_client_core.py` separates credential reader/DPAPI, transport and choice validator from Jev/model_advisor v1; `jev.py` and configure/doctor wrapper, `model_advisor.py` keeps old model and API choices, shares core. Do not include CLI v1 in wheel, do not remove guard v1-only. Adapter uses existing `routing.validate_decision`, `review_policy.evaluate`, `discovery.scan_text`, canonical/hash. Scan raw fields before JSON, add block Authorization/credential URL at adapter outbound.

Option set consists of only `{id,label,action,method,checkpoint}`, max16; method is command/bounded_review/investigation. This is the provided method, **not executable certified**. No field changes provider/model the pin of the task. Sources max64, brief2000 characters, context sum12KB. Validity includes positive revision, contract/input/policy SHA256 and budget_revision; policy hash must match the actual policy introduced into the function.

<a id="kiểm-chứng-của-nhánh"></a>

## Verification of branches

- Before code: new test failed to import adapter (Missing), do not call it behavioral counter-test on dev7.
- First time 23 test:22 reached, generic Authorization Bearer case has not been captured by the available filter. Added outbound check before network, keep that case.
- After editing: `python -B -X utf8 -m unittest tests.test_review_advice tests.test_decision_client_core tests.test_model_advisor tests.test_jev -v`: 28/28, 0 skip. Provider/credential are all fake; ca DPAPI v1 only roundtrips the fake value in memory, not reading or writing the real credential.
- Limited regression `test_wf_review_policy.PurePolicyTests`, `test_discussion`, `test_routing`: 33 tests were successful. 0 skips occurred. This includes all the base conversation tests. These 33 tests are not considered as new tests. The no-replay behavior continues after the unclear outcome of v1.
- `docs/review/verify_rda.py`: stand - alone script10check, only import modules are shipped; parent runs Python wheel outside checkout. Do not label the wheel as reached only because the source is reached.
- Do not run full gate, real provider, migration or check UI; do not edit real register/registry/runtime.

<a id="tích-hợp-do-parent-sở-hữu"></a>

## Integration owned by the parent

Add `onecrew.decision_client_core` and `onecrew.v2.review_advice` correctly to py-modules, run closures and script wheels. Do not ship `onecrew.jev` or `onecrew.model_advisor`; shared core depends only on standard library, adapter depends on core/v2 already. No need to unprotect `test_g1_core.V1_ONLY`.

<a id="phần-chưa-làm-không-báo-hoàn-tất"></a>

## Unfinished part, no completion notification

- Runtime caller verifies grant, reserve/charge budget, idempotency and unknown-outcome/restart over existing lifecycle (connects 2.5-A/B).
- Save tips to decision/receipt provenance, cache/revalidation according to input/revision/policy/budget and handle input changes during calls. Adapter currently has no private cache.
- Select the full solution, attach the proposal to step0/advisor and UI, API/CLI users.
- Benchmark labeled/false-SKIP, measures latency/chi pre-fee/quality automatically reduced review; real provider, local backup.

Not a dependency of the patch OBS-2; does not change the order of release, product version, publish permissions, or 92 tasks.
