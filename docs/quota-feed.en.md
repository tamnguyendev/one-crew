<a id="đọc-quota-codex"></a>

# Reading Codex quota information

```powershell
.\onecrew.ps1 provider quota codex --json
```

Reads the signed ChatGPT account via Codex CLI 0.160.0. Does not run model, does not use API backup key, does not buy credits or spend resets. Client only allows initialize, account/read and account/rateLimits/read; timeout 20 seconds and process tree containment.

Output contains only buckets, used/residual, window length and reset time. No email, token or credits resets. Multi-bucket map preferred; missing value unavailable. Do not assume primary is always 5 hours: actual response can set weekly window to primary.

Observation live at 2026-10-09T01:46:38Z: bucket codex, primary 10080 min, used 57%, remaining 43%, reset 2026-10-15T04:15:34Z; secondary unavailable. This is proof of protocol readability at that time, **not current quota**. Observation expires after two minutes.

The function `routing_quota` requires that the bucket and required windows be clearly specified. It also requires a positive budget and a mechanism for managing chat messages. All observable windows are transferred to the policy. If a window exceeds its quota, it will be blocked. If there are no required windows or spend-control observations, the request is rejected. `provider choose` continues to check freshness/reset, as well as rights/capabilities/tiers.

This feed has not selected a model or dispatch by itself. Mapped observations can be included in [binding quota of workflow](account-reservations.en.md), so that admission keeps estimates between workers using the same ledger. Estimates are not hard cap or real settlement. Claude/Kiro has no verified feed, not considered unlimited. Data cannot be used to add quota percentages to tokens or managed calls.

Compare schema generated from CLI installed on the machine and [Official App Server protocol](https://learn.chatgpt.com/docs/app-server). Test fixture checks bucket, week out even if the window is shorter, stale/missing/strict types, subscription-only and RPC read-only list. Live private probe writes zero model calls.
