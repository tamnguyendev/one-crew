<a id="cửa-sổ-kết-quả-onecrew-trên-windows"></a>

# The OneCrew results window on Windows

Request 10/10/2026: report once when completion or processing is required; unschedule continuous chat reminders. User selects OneCrew window on Windows. This is an event-based local channel, not a callback to Codex chat and not a model call.

<a id="hành-vi"></a>

## Behavior

- The “Owned” and “Legacy Workflow” processes call for delivery after committing the checkpoint. `completed`, `failed`, `cancelled`, `blocked`, `waiting`, `paused`… Or, there are pending questions that require generating reports and opening windows. The checkpoint is running normally, and no windows are being opened.
- The same task/stake only opens once whether checkpoint, runner-finally or entry callback. Questions with ID/revision are combined with pending/blocked status. After resume, the result is notified separately. Only use the latest checkpoint, no restored error playback.
- The window has Task ID, status, error/question/options/revision, worker report if available, test/verification/review/apply/handover proof, assistance and timeout checkpoints. The contents are plain text filtered secretly; there is no button approve/resume or command execution from the report.
- Closing the window records only `closed`, without answering questions. `shown` requires an actual Tk Map event. Receipt does not prove the user has read. The window floats to the top for the first 2 seconds, then behaves like a normal window without self-reminders.

<a id="cấu-hình-và-sử-dụng"></a>

## Configuration and usage

Use the same launcher and `--state-root` for the task. Set the global options before the group.

```powershell
& .\onecrew.ps1 --project '<project>' --state-root '<state-root>' desktop enable
& .\onecrew.ps1 --project '<project>' --state-root '<state-root>' desktop status
& .\onecrew.ps1 --project '<project>' --state-root '<state-root>' desktop show --task TASK-ID
& .\onecrew.ps1 --project '<project>' --state-root '<state-root>' desktop retry --id <notification-id>
& .\onecrew.ps1 --project '<project>' --state-root '<state-root>' desktop disable
```

Enable it once for the state-root. It applies to all project/runner devices that use the same configuration. The first enable operation is done to avoid triggering a bunch of old results. `show --task` ensures that the current results are stored in the same anti-duplication mechanism. When enabled again, the state and receipt remain unchanged. The results are not deleted, and the tasks are not canceled.

The default mailbox is `<thư mục cài OneCrew>/.onecrew/desktop/<state-root-hash>/`. This is on D:, separated from the full ledger on C:. Can set `ONECREW_DESKTOP_HOME` to a local directory with write permissions before running CLI/runner; the same value must be used when enable and dispatch. Each result is `.txt` and `.json`; `desktop status` for path and status. No need to write to the ledger to display notifications.

Entry to maintain the heartbeat `onecrew-k-t-qu-v-c-u-h-i` PAUSEDIt doesn’t turn back on when… dispatch/resume. The old runner loaded the code before the change occurred. It didn’t recognize the new module at all. The new runner uses the enabled channel. The task is currently blocked, and it cannot be resumed due to this configuration.

<a id="giao-tin-và-lỗi"></a>

## Messages and Errors

`launching → claimed → shown → closed`. Write outbox/report before the spawn. Lock the thread to prevent other processes from claiming the resource. Before it becomes visible, UI reads the checkpoint and the questions from the ledger. The result of the error is stored as `superseded`. These states are not recorded in the execution log.

- It’s necessary to know the error before opening the window `pending`. Try again at the next event or `desktop retry`. There’s no background timer to remind you to retry. If the task has been paused and there are no new events, it’s necessary to retry explicitly. The report can still be read on D:.
- If the process is killed during claim/mapping/receipt, the state may still be in `launching`/`claimed`/`uncertain`. It won’t restart automatically, as it’s not known whether the previous state was actually achieved or not. `retry` is a deliberate choice; it’s rejected when the window is still open, or when the receipt has reached `shown`/`closed`. There’s no guarantee of “exact-once” during any crash between UI and the filesystem.
- The error in the outbox process means that the task fails. There is no ACK host for chatting, and no call models are consumed. If even the outbox cannot be recorded, it’s impossible to ensure that receipts are saved. It’s necessary to restore the disk and try again.
- It’s necessary to have Windows desktop interaction, and Tkinter is being used in the Python program that’s running OneCrew. Service/session doesn’t interact with the user interface; therefore, it’s not considered as a valid user interface notification. This channel is used for workflow checkpoints. No promises are made regarding notifications for independent programs that don’t trigger checkpoints.

<a id="kiểm-chứng-10102026"></a>

## Verification of 10/10/2026

- 17 new regression tests: By default, these tests are disabled. They also remain silent during execution. dedup/restart/concurrencyBlocked → Resume → Completed. The status is “blocked” in the new phase. There are errors related to C errors, errors related to outbox messages, and other issues. launch/UIThe result of the retry is still unclear. The question remains unanswered. REQ/CREQFilter out the secrets, get the receipts after mapping, and close the process if it isn’t approved.
- 58 tests out of desktop/delivery/owned/workflow passed. This includes 17 tests on the desktop environment. The tests were conducted using fixtures. There were no failures in the Cloud Auth-related tests. The suite consists of ResourceWarning tests from an older subprocess fixture.
- Live: real state-root enabled from sequence 970; `desktop show` for TASK-b9a0c151d7274e97b5515f8318ad44e2 creates notice `84c92ce5ec4abfc5238bf3da5e08ef20`. Receipt `shown` at 2026-10-10T09:05:22Z, PID 42052, Windows MainWindowHandle 34873020, title matches Task ID. Calling show again: `launched: []`.
- The report shows that checkpoint 967 is blocked. CREQ-517c64d4eadc4ecd8a04261ff975b590 is pending verification. checks/applied/deliveries is empty. There are 2 timeout checks. Assistance is needed for runtime repairs. The trial has not been considered complete, nor has it been assisted.
