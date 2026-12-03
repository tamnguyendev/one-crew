<a id="terminal-theo-dõi-onecrew"></a>

# Monitoring OneCrew in the terminal

Requirement 09/10/2026: when starting OneCrew, it is possible to open the terminal that displays the task and the group of agents running, so that the main chat does not have to wait for log.

<a id="phạm-vi-tm01tm03"></a>

## Scope TM01–TM03

- TM01: `job submit/start/resume --terminal` starts the background runner and opens a separate Windows console. Returns state after limited handshake; same range reuses live viewers. Error opening terminal fails to restart or aborts worker.
- TM02: project → task → worker/unit group from ledger. Displays provider/model, status, calls and pending questions. If the operation does not write a model, specify the model from the current configuration. Do not create budget groups or enable agent parallelism; display the units that are actually there. Each unit displays the last call, prioritizing the one that is still running.
- TM03: verbose mode with plan, notification, tool receipt IDs/actions, event and log build endings. Read ledger by transaction read-only, limit number task/log; filter terminal control string and identifiable secret forms. Do not stream provider's own or all prompt/response inferences. Close console/Ctrl+C only stop viewer, do not cancel tasks.

<a id="sử-dụng"></a>

## Uses

```powershell
.\onecrew.ps1 --project <repo> job submit --goal "Kiểm tra chức năng..." --key <unique-key> --terminal
.\onecrew.ps1 --project <repo> job start <TASK-id> --terminal
.\onecrew.ps1 --project <repo> work start <TASK-id> --terminal
.\onecrew.ps1 --project <repo> monitor --all-projects --verbose --terminal
.\onecrew.ps1 --project <repo> monitor --task <TASK-id> --verbose
.\onecrew.ps1 --project <repo> monitor --all-projects --once --json
```

`job ... --terminal` Opens a common viewer for all projects within the same ledger. Verbosity is enabled by default. `monitor --terminal` Opens a separate window. The flag is set to “true” so that the information can be displayed directly in the current terminal window. `--limit` There are 1–100 tasks (default value: 12). Tasks that haven’t been completed are given priority. The header shows the number of tasks that have been processed/completed. `--interval` Time limits range from 1 to 60 seconds (default value: 2). task/workers Changes are read from the ledger, without calling any models. Not every line represents a new agent.

Chat entry requires only start, confirms the runner has started, and responds to the user. Do not call `wait` to keep the chat open for monitoring consoles only. Review with `monitor --once` or `job outputs`. Stop tasks with `job cancel`, reply via `request reply`; terminal does not approve itself.

Viewers are separate processes and do not keep the process handle that controls the worker. Scope/global filters only change the view, not the task budget/dependency. The console can contain project information; secret filters provide additional protection, but do not guarantee the recognition of any sensitive data.

Limitations: This is a logical group within a console. It doesn’t apply to the tab/pane Windows Terminal for each agent. The default Android build has a separate background runner, a viewer that displays queue/input/running/final, and it’s possible to monitor liveness. There’s also a tail log when the verbose mode is enabled. The question has options/revisions/commands for response; the viewer doesn’t respond to these options. The feed `notifications pull/ack` and the bridge of the chat are independent of the viewer. See [background task assignment](background-handoff.en.md) for more details. Closing the terminal doesn’t terminate task/build..
