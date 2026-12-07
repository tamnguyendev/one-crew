<a id="một-ngân-sách-cho-nhiều-taskrepo"></a>

# Sharing a budget across tasks and repositories

`work group` connects an enabled and privately approved task set to the same managed ceiling calls/deadline.. Used when tasks serve a single target, so as not to multiply budgets by splitting tasks. Repositories must be used together `state-root`; group does not grant additional read/edit permissions.

```powershell
.\onecrew.ps1 --project D:\RepoA work status TASK-A --json
.\onecrew.ps1 --project D:\RepoB work status TASK-B --json
.\onecrew.ps1 --project D:\RepoA work group TASK-A --revision <workflow-A> --file goal-budget.json
```

File includes `members`, `max_calls`, `deadline`, `reason`. Each member includes `task_id`, `project` (repo path), `workflow_revision` just viewed. Owner TASK-A must be in the list. From 2 to 20 tasks, no duplicate, no other group; all checkpoint stopped/reconcile, no longer pending result/question.

The group ceiling does not exceed the owner's grant and is not lower than the used/held calls of the entire group. Deadline is within the owner's grant and is up to eight hours from the earliest submission in the group. Each task remains subject to its own grant/scope/cap; valid deadline is the earlier milestone between the task and the group. Splitting a task, restarting, retrying, handoff or extending a task separately does not reset the group ceiling.

The “Admission” value calculates the total of used/reserved for all members involved in the same transaction. The values of budget/unknown for each attempt are only counted once. No duplicate counters are created, to avoid errors. `work status` and `task connect` are currently equal to group/owner, and their sums have been accounted for. The remaining portion of the group is used for retry attempts.

Canceling the owner (`work cancel TASK-A`) sets a flag to cancel all members within a transaction. The supervisor of each repo stops its workers. The owner is set to `cancelled` only when there are no more attempts to perform reserved/running/unknown.. If there is a loss of confirmation during the stop process, the owner remains set to `cancelling`. The current owner cannot get the task refunded automatically. Canceling a child task only cancels that specific task; pausing still has an effect on the specified task.

This group is not yet a multi-repo scheduler. The workers run based on the commands given. start/run It’s not a system that automatically creates a cross-repo. DAG Or performing Git transactions across multiple repos. Check compatibility using the appropriate command. `work vector` It’s only the approved contracts that are considered. No additional members or renewals of the group have taken place after creation. The group remains unchanged; it cannot be deleted and then recreated to avoid CAPT. The operations are performed exactly according to the specified payload for that group. Other payloads are rejected.

The test involves using two projects with the same ledger. The parameters include concurrent reserve, restart/counter retention, prior usage/unknown, group reset/stale/project/authority rejection, deadline at reserve/launch, rollback, and local extensions that do not exceed the group limit. There are no errors in the retry attempts. The test also includes scenarios where tasks are canceled due to unknown reasons, rollback, individual task cancellations, and complete shutdown of Windows processes in the repository. There are no model calls during this cycle. The tests do not result in prolonged delays or issues in multiple repositories functioning properly.
