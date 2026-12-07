<a id="khi-onecrew-gặp-vấn-đề"></a>

# Responding when OneCrew encounters a problem

Controller `work start` generates short questions when the workflow stops due to an error. The questions include information about the reason for the error, the impact of the error, the number of calls remaining, and options to choose from. The waiting time for the response is calculated based on the read-only ledger data, without calling any models. This waiting time is still included in the root deadline. After closing the chat window, opening another tool still allows for continued processing of the same request ID.

```powershell
.\onecrew.ps1 --project D:\MyProject request list --pending
.\onecrew.ps1 --project D:\MyProject request show REQ-...
.\onecrew.ps1 --project D:\MyProject request reply REQ-... --revision <question-revision> --choice retry
```

`retry` Continues within the scope of the tasks assigned by the local operator. It maintains the model, counters, and deadlines. The core component checks for any errors. Previous attempts have been stopped, and the retry limit and budget are respected. Late responses do not exceed these limits. `stop` Requests to cancel tasks, but the output is still retained. When safe retry is not possible, `inspect` is used to determine the cause of the issue. Workers are not called directly.

If `work run` is used in the foreground, then `work triage TASK-...` can be used to create/process questions. Alternatively, `work start TASK-...` can be used for the controller to wait and continue automatically. The commands for reading status/outputs and making requests do not require LLM. `request show` has `controller_effect` after the controller has applied the response. The initial receipt only confirms that the response has been stored. Effects and checkpoints are committed together with the transaction.

This is a local operator’s thread. The identity of the user has not been verified yet for each chat application. It cannot automatically elevate the response to a more open scope, purchase API, change the provider, or increase the budget. Any modifications outside of the scope require task/grant. Triage is currently paused; each branch is handled separately. It’s still necessary to develop this functionality further. If the deadline passes, the controller will stop working, and the reason for the stop will be recorded. There’s no need to wait indefinitely.

Verification: tests/test_triage.py Reboot the system. Wait without calling any models. Rollback the receipt. Handle conflicts. The state changes between reading and locking. The deadline has passed. Stop the idempotent process, and the controller continues after responding. This is a verification test for the core component along with the worker. It’s not a live entry test. Claude/Kiro.
