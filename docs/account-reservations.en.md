<a id="giữ-quota-giữa-các-worker"></a>

# Reserving quota across workers

OneCrew can check quota before admitting a **worker that has already been selected**. Selecting or switching models automatically is outside the scope of this feature. Workflows without a quota binding continue to use their existing grants. They do not automatically protect subscription quota.

```powershell
.\onecrew.ps1 --project D:\MyProject work status TASK-... --json
.\onecrew.ps1 --project D:\MyProject work quota TASK-... --revision <workflow-revision> --file quota-binding.json
.\onecrew.ps1 --project D:\MyProject work run TASK-...
```

The binding file specifies `account` (an alias containing neither an email address nor a token), `bucket`, `provider`, `model` and `quota` under the [routing contract](routing-policy.en.md). The `quota` object contains `source`, `observed_at`, `expires_at` and `windows`. Each window has a `name`, `remaining`, `reserved`, `keep_for_chat`, `estimated_call` and `resets_at`. Quota amounts use the same 0–100 percentage scale, and the estimate must be positive. Once the caller chooses the bucket, windows and reserve, `quota.routing_quota` converts the Codex observation into this contract. Token counts and credits cannot substitute for percentages.

The operator maps the account, bucket and applicable windows. All projects sharing an account must use **the same state root and the same alias**. A self-reported alias does not verify account identity. The binding cannot protect quota across independent ledgers or applications outside OneCrew. The task pins the provider’s account, bucket and set of windows so a refresh cannot bypass an existing reservation.

OneCrew reads the binding within the admission transaction. Root calls, capacity, the attempt and dispatch intent, the quota reservation and the checkpoint all commit or roll back together. Two tasks or branches cannot reserve the same remaining quota. The binding must match the current worker. Refreshing or switching requires a stopped or reconciled checkpoint. OneCrew checks freshness again before launch. Expired data cannot trigger a model call or an API switch.

OneCrew refunds a reservation only after confirming the worker never launched. Running attempts and attempts with an unknown outcome retain their reservation across restarts and resets. A completed call retains its estimate until the next reset if it finished before that reset. A call that spans the reset keeps its reservation because its usage window is unclear. A new observation may already account for that usage. The core still reserves the estimate, so it may stop before the real quota runs out. The settlement feed cannot yet establish when it is safe to release this reservation. Enforcement uses conservative estimates rather than an exact token or credit limit.

Both `work status --json` and `work outputs --json` expose `usage_summary`. OneCrew deduplicates receipts for the same attempt. Cached Codex input is part of input usage, so total tokens equal input plus output. Kiro credits are counted separately. Missing or conflicting reports, or multiple cumulative reports whose session or event boundaries are unclear, are reported as unknown. Claude totals are not normalized because the format has yet to be verified live. After a handoff, legacy records with no provider keep that field unset.

Two equal counters do not establish that two records represent one event. If a receipt contains several token or metering records without verified identities or accounting rules, the summary reports unknown. Merging them by value could understate usage.

Fixtures exercise concurrent root tasks, admission rollback, freshness at launch, refunds for confirmed non-launches, unknown and cross-reset outcomes, pinned mappings and the workflow through the core. Usage tests cover replay, cached input, conflicting signals and missing receipts. The Codex feed has separate live evidence. This admission test cycle made no model calls. Automatic refresh across providers, cumulative settlement and calibrated routing or fallback remain open under OC10.
