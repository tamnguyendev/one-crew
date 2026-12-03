<a id="controller-chạy-nền-trên-windows"></a>

# The Windows background controller

In many TASK projects that use shared state-roots, multiple tasks can run simultaneously. At most, two managed workers can be involved in each ledger. The third task waits for capacity to be available; it doesn’t report any failures or call the model to ask for further instructions. Once a slot becomes available again, the controller continues its operations. Unknown attempts to occupy a slot are allowed until reconciliation occurs. This limitation applies to new workflows. For older runtimes CVRUN, admission of ledgers isn’t shared. Set parallel=true in the profile to allow up to two disjoint branches to run with the same root. See instructions DAG for more details.

After `work enable`, use:

```powershell
.\onecrew.ps1 --project D:\MyProject work start TASK-...
.\onecrew.ps1 --project D:\MyProject work runner TASK-...
.\onecrew.ps1 --project D:\MyProject work status TASK-...
.\onecrew.ps1 --project D:\MyProject work outputs TASK-...
```

`start` creates a standalone Python process, independent of the launcher’s job. It doesn’t open any console windows. If OS is set to “breakaway”, then an error message is displayed. The process doesn’t run in the background until it can be separated from the original process. The process has its own lock for each task. The time PID/creation is recorded, and each checkpoint is processed using the same workflow and ledger. The start command is called repeatedly until the controller is alive. No second worker is created. stdout/stderr is within state/runners. The path to this location is specified in the receipt.

When the task pauses or there are pending requests, the controller simply reads SQLite and waits. It doesn’t call the model to poll. After the pending requests are resolved, the controller continues with the parts that have been granted permission. The response doesn’t open any scopes, increase the budget, or change the provider. The task has been blocked due to an error, and it needs `work resume` according to the policy. It has also been blocked again, and `work start` has been reached. No self-generated questions have been created for any of the errors yet.

`core cancel TASK-...` Requests to pause the process. The status is “settle attempt” only after the supervisor confirms that the process tree has been paused. `work pause` Keeps the checkpoint and budget in place. Pausing does not cause any loss of worker output. `work resume` Allows the controller to continue working. If the pause causes workers to be interrupted, then the receipt needs to be processed according to the workflow instructions. Do not use JSON as the result is not valid.

The original deadline includes the time spent waiting for the user/queue/pause. When the deadline is reached, the process stops, and a reason for the stop is recorded. No additional 8 hours are granted after resuming the process. `work runner` Check the saved identities. No need for further consideration. PID It’s an old process. This is a local controller that operates based on tasks. It isn’t a Windows service that automatically restarts after a reboot. It also doesn’t run when the machine goes into sleep mode.

Evidence BG01–BG02: The launcher process actually exits, but the controller remains alive. The process continues to run with the same identity. Canceling the operation results in the controller being terminated, with zero model calls when paused. The test clock continues to run for an additional 8 hours, proving that there is no prolongation of the grant period, and no calls to models occur. This is a fault/time simulation; it’s not yet possible to simulate a 8-hour period in a live environment.
