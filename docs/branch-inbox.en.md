<a id="một-nhánh-chờ-việc-độc-lập-vẫn-chạy"></a>

# Continuing independent work while a branch waits

In the `parallel: true` profile, the errors of one unit are stored separately in `branch_errors`. The core generates an inbox with a list of tasks that are affected by these errors. For example, A→(B,C)→D. In this case, E depends only on C. When B fails, B/D waits, and C/E continues to process the tasks. If not all AC conditions are met, then the root cannot be completed or accepted.

```powershell
.\onecrew.ps1 --project D:\MyProject work status TASK-...
.\onecrew.ps1 --project D:\MyProject request list --pending
.\onecrew.ps1 --project D:\MyProject request show REQ-...
.\onecrew.ps1 --project D:\MyProject request reply REQ-... --revision <question-revision> --choice retry
```

The running controller will be applied at the next checkpoint; if the controller has stopped, use `work start TASK-...`. `work triage TASK-...` creates/handles only inboxes, does not call models. When the independent work is finished, the status is `waiting_branches`; token-free wait and deadline are still running.

Reply mounts failure/attempt, plan revision and budget revision. Retry only after the old attempt has settled, in root grant/deadline and the remaining retry cap. Writer unknown keeps capacity; independent branch uses only the empty slot. If an answer has been given but not reconcile, the answer is still saved, not applied; `request show` distinguishes answer from controller_effect. Reply iterates without making the unit run again. `stop` in this question stops all root, keeps outputs.

No-progress or full retry cap only inspect/stop. Retry cap uses root, not a new cap for each branch. The usual global/manual question still blocks all branches. Root budget and limit of two workers and ledger remain the same. When amend requested, invalidated branch error is removed from the current state after pending questions have resolved; error/answer history remains.

This is the boundary defined by graph/ownership. It refers to local operators and workers who are only involved in creating artifacts. It cannot be assumed that all tasks that “seem to be independent” are actually independent. The lack of dependencies in the plan still needs to be reviewed. Error disk/checkpoint at the core level should not be considered as a product issue that can be ignored.

Five tests for B/D are waiting while C/E is being completed. After restarting, there’s no response from the unknown writer. Two errors have occurred, but they are handled according to the rules. The global issue isn’t ignored, and the background controller continues to function properly for one branch. The tests use a fixture worker. The live parallel Kiro evidence in document DAG is a separate test.
