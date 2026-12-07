<a id="gia-hạn-công-việc-có-kiểm-soát"></a>

# Controlled task renewal

Root keeps the total managed CLI invocations used and the absolute deadline through retry, restart, worker change or branch. `work extend` is the private local operator command to grant a new root, not to delete the counter or grant unlimited.

```powershell
.\onecrew.ps1 --project D:\MyProject work status TASK-... --json
# Please read the contents of control.budget.revision, as well as the number of calls that have been used before selecting a new threshold.
.\onecrew.ps1 --project D:\MyProject work extend TASK-... --revision <budget-revision> --request-id extension-1 --max-calls 12 --deadline "2026-10-09T18:00:00+07:00" --reason "Hoàn thiện AC còn lại trong phạm vi đã giao"
.\onecrew.ps1 --project D:\MyProject work resume TASK-...
.\onecrew.ps1 --project D:\MyProject work start TASK-...
```

Timestamp above is for illustration only, it is necessary to select the future deadline of the real task. The new Deadline is no more than **eight hours from the original submit**, including all the timeouts; max_calls maximum 10.000. No old ceiling reduction, no scope/provider/repair cap and no self resume. Tasks already cancel/completed/failed are not renewed. Attempts must be stopped/reconcile; pending questions must be resolved before budget revisions are changed.

A renewal is an event that involves revisions and receipts in SQLite. The original task/grant remains unchanged. Both the request-id and the proposal are sent back to the old receipt. Any new proposals or revisions will be blocked. The number used, reserved/unknown, and the history do not change. The status shows the valid budget. The task handoff still contains the original grant for auditing purposes. The old triage response does not grant any rights to proceed with the new revision budget.

This is the authority for the OS account. It hasn’t yet been verified for multi-application approval. The worker artifact doesn’t have any control tools. There’s no automatic renewal, no need to purchase token/API, nor any commitment to ensure that all functions are performed within eight hours. The managed invocation doesn’t strictly limit any requests made by each CLI provider.

Tests exhaustion→extension→restart→dispatch, old/new deadline, absolute limit, false type data, unknown attempt, rollback, competitive revision and stale inbox reply. Time simulation does not replace the real eight-hour soak.

<a id="chạy-lại-sau-khi-hết-hạn-qua-ngày-cr04-10102026"></a>

## Run back after the deadline has passed on the day (CR04, 10/10/2026)

By default, the deadline remains eight hours from the time of submission. When the user explicitly requests a retry for a task that has already reached its deadline, an entry can be added with `--restart-expired` to `work extend`. This means that the new deadline is a maximum of eight hours from this reattempt. By default, no more than eight hours are granted. The Cloud Auth only grants a maximum of 30 minutes. Neither the worker nor the heartbeat mechanism can trigger this option automatically.

The option to set a new deadline has been exhausted. There is no shared budget, and there are no unresolved issues or pending questions. This applies to task terminal/cancelled. The cumulative used/reserved, old call limits, scope, original grant, and checkpoint remain unchanged. The receipts are recorded as authorized_at, previous_deadline, and seconds. request-id/revision still prevents duplicates and conflicts. It does not resume automatically. `max_seconds` in the active budget remains the time from submission to the new deadline (it can exceed eight hours due to the waiting time). restart_window.seconds is a new window that has been granted. This is an exception that allows for retries on different days. It does not automatically renew when the process is restarted.
