<a id="cho-claude-giao-việc-bằng-task-tổng-onecrew"></a>

# Claude handover guide for OneCrew parent delivery tasks

It has been updated. `delivery` trong runtime OneCrewRead it. [Directions and Limitations](solution-delivery.en.md), used [JSON Template](../examples/solution-delivery.json)Do not use the placeholder values for your own purposes.

Next: Unify specific work with user, SOL/revision and executable permissions; prepare a separate baseline and dispatch a TASK sum. Do not continue the string “OneCrew edit Dart, Claude self test/build/ADB” and then report that is OneCrew self-completed.

```powershell
& 'D:\TamNT\Workspace\9.VMAgent\onecrew\onecrew.ps1' --project 'D:\REPLACE_baseline' --state-root 'C:\REPLACE_state_root' delivery submit --file 'D:\private\REPLACE_delivery.json' --start
```

Keep TASK as the total return value. `delivery status TASK-...` and MCP `status/outputs/inbox` read the status of sustainability from other entries. There’s no need to use session history. After the actual response or workaround for the blocker is provided, use `delivery resume TASK-...`. Do not submit any new tasks to avoid calls/deadline. Worker/reviewer/repair with the same original budget.

Runtime auto-connects declared nodes: child change → regression → structured review → debug/release → APK audit → install/E2E per scenario → handover. Known errors within scope are fixed with limits; lack of authority/SDK/private config/device, source drift, or unclear side effects will block. No authority to modify running runtime or arbitrarily change dependencies, passwords, signers, or backends to bypass gates.

Windows: Keep the heartbeat chat PAUSED open. Use `desktop enable/status` with the correct state-root. The child task does not open a separate window. The root process reports either a blocker episode or the result once. The report remains valid if the window has not been confirmed yet. `shown` does not prove that the user has read the information.

Cloud Auth not rerun, A54 not installed, server not called in this runtime upgrade. Live known-case pilot is the next acceptance step, requiring baseline/serial/scenario/private config/signing lock and free device at dispatch. Do not infer authority or credentials from old conversation segments. SD05/SD06/SD10 remain Blocked on evidence verification within coverage.

Tests done: 40 new tests for delivery, including an integrated pipeline using provider/Flutter/ADB fixture, budget concurrency, checkpoint, invalidation, conditional review, private logs, APK identity and foreground guard. These are not test numbers for Cloud Auth and E2E on real phones.

The original version had a test monitor that called the capability Codex CLI. There were errors when CLI was not available. This issue was reproduced on `3c3de4a`. The provider was isolated during the test (the assertions regarding the background runner and monitor failures remained unchanged). The old containment tests reported ResourceWarning. It’s necessary to read the results of the entire suite of tests. No conclusions can be drawn from the warnings pass/fail..

Commit to branch `54c6653` within branch `codex/solution-delivery-v1`. The resulting integration and final results are recorded below. No pushing or changes to task/build is required. No recording or automatic notification to Claude is needed. The user should transfer this file to the next entry.

Full suite repo has run 649 tests: 648 hits, 1 skip ( Python environment without venv redirector), 352,609 seconds. Then 40 test delivery is run again for last keys: manifest save separately, no idle checkpoints, foreground/viewport, grant by stage, and Windows receipt for correct episodes. Not counting Android fixture as real device test.

It has been integrated into the main repo from `54c6653` + `3f5b162`. Check it again in the main repo: **119 tests passed, 0 skips**. This includes deliveries and related old paths. The Launcher `onecrew.ps1 delivery submit --help` is working properly. The changes that haven’t been committed are available in `docs/proposal-coverage.md`. The files that are outside the scope of this integration remain unchanged.
