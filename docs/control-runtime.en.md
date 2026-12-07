<a id="p1b--admission-ngân-sách-và-supervisor"></a>

# P1b admission, budgets and supervision

Update P3: `core migrate` Currently, it’s in a state of improvement. v1/v2 It’s in schema v3 with a backup. The active ownership is based on the work unit, and the root budget remains the same. Check it out. [DAG song song](parallel-dag.en.md)The evidence v2 below describes the initial state of P1b. The core has some primitive functions that are useful for maintaining certain states: reserving resources before invocation, charging resources when launching, keeping reservations in place until the outcome is known, and blocking new workers when an old attempt fails to reconcile. The counters are not reset during this process. configure/restartAbsolute deadline, and a maximum of two active attempts. DBEach root only has one active attempt at a time. Inboxes that are pending block both the reserve and launch attempts. Requests to cancel are already processed, and those requests that have been canceled have been confirmed.

This is API controller and the infrastructure is validated using real subprocess/fake workload. No plan or model calls from the task ledger have been made. The local permissions of P1a have not been raised to execution grant. The core does not re-call external actions because of the handler timeout: write unknown, compare with observer before validation.

## CLI

```powershell
.\onecrew.ps1 core migrate --json
.\onecrew.ps1 core status TASK-<id> --json
.\onecrew.ps1 core cancel TASK-<id> --json
.\onecrew.ps1 core reconcile ATT-<id> --json
```

Add `--project <path>` and `--state-root <path>` before `core`, if necessary. `migrate` serves as a backup for SQLite in `state-root/backups`. The writer lock is maintained during the backup process. The schema is changed from v1 to v2. The migration process does not replace any data. Do not enable any tasks, nor reallocate the budget. `status/cancel` must be executed after being configured by the controller. Task P1a can only be submitted; no execution has yet taken place, so it cannot be considered fully configured.

Migration is only from v1 to v2. The application does not automatically downgrade the database. To try restoring the database, use a backup copy in the same state root directory and with the same project path. Do not overwrite the current state of the database. The future schema is not supported. Old data can still be read through task queue/connect after the migration.

<a id="bảo-đảm-và-giới-hạn"></a>

## Ensuring and Limiting

- Reservations, attempt/generation, counters, and event commits are all part of the same transaction. Both key/operation attempt to perform the same operation. However, different operations indicate conflicts. One CLI invocation can contain multiple model calls within it. This counter isn’t a hard limit on the number of calls that can be made.
- Unknown holds capacity/budget.. It does not use a timeout lease as a way to indicate that the process has died. PID is associated with the creation time and host, in order to avoid PID reuse.
- The Windows supervisor creates a suspended process. It attaches a Job Object before resuming the process, and records the launch time before starting the process. The “Job kill-on-close” feature stops the process when the supervisor terminates. The “stop” function is used to stop the process, while the “test” function is used to test the descendant processes. PIDEven if the parent exits successfully, it still stops the remaining descendants from continuing their journey.
- Windows Store execution aliases and venv redirectors are rejected. The helpers stdlib uses native Python in `sys.base_prefix/python.exe`. The interpreter is not changed for projects that require venv dependencies. Adapter/gate requires its own way of running properly.
- Crashes during the process of creating processes → identity commits may not be ready for launch yet. Keep the reservations and request reconciliation; do not dispatch them again. No automatic recovery mechanism has been announced for any crash situations.
- The Job Object does not replace the sandbox for access control file/network or the external broker. The executables must be from verified adapters. The worker artifact/read-only will have its own set of tools at P1c.
- Authorize/finish/action is a API trusted controller. It isn’t yet an endpoint for workers. The Reply inbox doesn’t authorize actions automatically. The Action Verifier must return a boolean value; a value of false is not allowed.

The tests in `tests/test_control.py` include real subprocesses, kill supervisor, timeout with a descendant, PID reuse, transaction failures, budget restart/concurrency, and actions that are unknown. This is not yet a live test Codex/Claude/Kiro, nor is it a 8-hour soak test. See [coverage](proposal-coverage.en.md) for the results at the end of the cycle.
