<a id="chọn-model-từ-công-việc-và-quota"></a>

# Choosing a model for the task and available quota

Revision 9: [discussion routing DR01–DR06](discussion-routing.en.md) separates the consultation option from the worker execution. Default chat is the current host; user pin wins; JEV only if auto/shadow is allowed. The provider and evidence commands below are the existing background, not demonstrating consultation routing has been integrated. Do not apply the job's Claude-first preference to all chats.

Revision 6 adds [preference and JEV shadow](skills-routing.en.md): provider priority after hard gates and then cost_rank; `--jev --brief ...` is opt-in to an external request evaluator, not dispatch. Without `--jev`, it runs entirely in code. Preference and reset hint do not replace quota evidence or benchmark. CLI `provider prefer/preference` manage defaults for new jobs.

`onecrew provider choose --file policy.json --json` is decision layer deterministic, not model. Input is `workload` and `candidates`; code is `onecrew/routing.py`. This is a proposal for a reason, not reserve quota subscription or dispatch/switch.

The workload has `complexity` 1–3, `risk` low/medium/high and a list of authorized providers. Each candidate has ID/provider/model, tier 1–3, `cost_rank` provided by policy, boolean capability_verified, auth_mode=subscription and quota evidence. Tier minimum is max(complexity, risk floor); only after reaching permissions/capability/tier/quota can cost_rank be selected as lowest. Do not consider small models always appropriate, or expensive models always necessary. Tier/cost_rank requires calibration for the actual workgroup; not proven benchmarks.

Quota evidence needs the observed/discontinued time, source and all applicable windows. Each window uses the same percentage: remaining, reserved, keep_for_chat, estimated_call, resets_at. Existing windows are rejected even if the window is short; quota unknown/stale or resetted requires new data, not unlimited. Do not accept estimate=0 for unknown costs. Current data provided by operator/connector; CLI has not read the entire subscription quotas manually.

`validate_decision` is the boundary for optional AI/JEV proposal: action must be in the given core set, confidence is a finite real number, reason is short, evidence only references ID are real. Output is always `proposal_only`; low confidence needs review. Do not turn classification AI into permission, do not deploy JEV at all steps. No benchmark or hook JEV into automatic routing.

Example shape (replace timestamps/data with new evidence before use):

```json
{
  "workload": {"complexity": 1, "risk": "low", "allowed_providers": ["codex"]},
  "candidates": [{
    "id": "small", "provider": "codex", "model": "gpt-6-luna",
    "tier": 1, "cost_rank": 1, "capability_verified": true, "auth_mode": "subscription",
    "quota": {
      "observed_at": "2026-10-09T00:00:00+00:00", "expires_at": "2026-10-09T00:05:00+00:00",
      "source": "operator-provided example, not actual account usage",
      "windows": [{"name": "weekly", "remaining": 50, "reserved": 2,
        "keep_for_chat": 10, "estimated_call": 1, "resets_at": "2026-10-12T00:00:00+00:00"}]
    }
  }]
}
```

Six recommendation tests checked risk/complexity floor, multiple quota windows, unknown/stale/reserve, permissions/capability/API, strict data type and AI failed to self-create authority/evidence. [Account reservation](account-reservations.en.md) appended optional binding to Control and dedup attempt usage; [feed Codex](quota-feed.en.md) read subscription. Recommendation still failed to dispatch itself. Authoritative cumulative settlement, calibrated auto-routing/fallback and feed Claude/Kiro were missing to complete OC10.

<a id="bổ-sung-cần-triển-khai-hiệu-chỉnh-từ-lịch-sử"></a>

## Additional to implement: edit from history

[Item Architecture 9.1–9.3](architecture.en.md) and LR01–LR05 in [SPEC-006](../specs/SPEC-006-portable-orchestration.md) stipulate decision/result documentation, knowledge project, lessons with evidence, post-task evaluation and benchmark/promotion/rollback policy. T31–T35 in the backlog are expected acceptance cases.

The current executable model is still determined by the profile or explicit switch command. No self-generated tier/cost_rank from history; no lessons store used by the router. The selector tests only prove rule compliance, not optimal rule. Efficiency must be measured on the same task/configuration type by the total cost to the achieved result, including bug fixes/reviews and interventions; missing data is not considered free. The proposed lesson AI is not fact, and a successful attempt is not enough to replace the policy. JEV is not in the dispatch path.
