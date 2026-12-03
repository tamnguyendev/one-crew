<a id="p1a--task-và-inbox-lưu-bền"></a>

# P1a durable tasks and inbox

CLI has already recorded the tasks from the specification. It’s time to review the goals again, save the questions, modify the questions, and provide answers. After closing the terminal and reopening it, I still use the same ID. Right now, no workers are running, no plans are being executed, and no actions are being taken based on the responses received.

The ledger uses the SQLite schema v1 at `%LOCALAPPDATA%/OneCrew/ledger.sqlite3` on Windows, or `~/.onecrew/ledger.sqlite3` when LOCALAPPDATA is not available. DB contains multiple projects. query/mutation filters based on the hash of the project path that has been resolved. `--state-root <directory>` is used to group commands for testing in a separate environment. It’s necessary to use this setting outside of projects. The entries use the same project path and state root to perform the same operations. The position of the source is not automatically changed during migration.

<a id="dùng-thử-từ-thư-mục-onecrew"></a>

## Try using the terms from the OneCrew directory.

For example, creating a test record using SPEC-006 is a demonstration of how the system works with data in the inbox. It isn’t considered an additional scope of SPEC-006. The example provided doesn’t have any execution rights. The following commands don’t call any models or modify any specifications related to approvals.

```powershell
$review = .\onecrew.ps1 spec review SPEC-006 --json | ConvertFrom-Json
$task = .\onecrew.ps1 task submit --spec SPEC-006 --revision $review.revision --request-id ledger-demo-01 --grant examples/ledger-grant.json --json | ConvertFrom-Json
.\onecrew.ps1 task queue
.\onecrew.ps1 task status $task.id
.\onecrew.ps1 task connect $task.id

$request = .\onecrew.ps1 request create --task $task.id --request-id retention-demo-01 --file examples/ledger-question.json --json | ConvertFrom-Json
.\onecrew.ps1 request list --task $task.id --pending
.\onecrew.ps1 request show $request.id
.\onecrew.ps1 request reply $request.id --revision $request.revision --choice seven --source terminal --reference "Tôi chọn 7 ngày trong bản demo"
.\onecrew.ps1 task events $task.id --after 0 --json
```

All new commands have `--json` and `--help`. To read from another directory/tool, add `--project <đường-dẫn-source>` before `task` or `request`. `task connect` is for snapshot and inbox reading, not session opening or worker startup. No model call for submit/queue/status/connect/inbox/events.

`task queue` List the tasks in the ledger. ID `TASK-...`; `task list` Keep the runtime history unchanged. CV With ID `RUN-...`. `task status` Choose the right warehouse according to the type of goods. ID. `run/cancel/outputs/preview` It currently only serves during runtime. CVIt doesn’t run or delete the task ledger.

<a id="chống-trùng-và-revision"></a>

## Deduplication and revision

- Keep `--request-id` when retrying submit/create after a connection loss occurs. The same key and content are recorded again; however, the content is different in the case of a refusal. The deadline cannot be reclaimed during a retry.
- The “submit” function uses a full revision of 64 characters from the specified specification. When the new “submit” function is used instead of the old one, the old revision is rejected. The task has been acknowledged, and the snapshot is still retained. Retrying the old submission still results in the task being processed, even if the specification file has been changed or deleted. The hidden tasks are not updated based on the files that are outside the system.
- To change a pending question: edit the JSON and use `request revise <id> --revision <revision-vừa-xem> --file <file>`. All content/actions and task revisions are bound to the new revision; replies to the old revision are rejected. Version history resides in `task events`.
- The questions have not been corrected on the spot; instead, new requests are created with new keys. The replies that are the same as choice/revision receive the original responses. The other replies are conflicting. Both processes are sending responses to the same target, but only one of them commits the changes.
- There are many questions, but the tasks still remain pending until they are processed. The answers aren’t changed at all. verification/acceptanceIt does not apply any actions, nor does it grant any execution grants. Once the pending state is resolved, it simply returns the state to “queued”.

<a id="format-dữ-liệu-và-ranh-giới-của-p1a"></a>

## Data format and boundaries of P1a

The Grant intent consists of exactly `schema_version: 1`, `permissions` (a list of action names, which can be empty), `limits` (`max_calls` 1–10000, `max_seconds` 1–28800), and `source` (the source of the request). These numbers represent the quantities that should be stored in the task. The current runtime limit set by CV is not exceeded. The absolute deadline starts from the moment the request is submitted, including the waiting time. It shows that the deadline has expired, but since P1a has not been dispatched yet, there is no enforcement mechanism for workers yet. deadline/budget indicates that there is no enforcement mechanism for workers at this point.

The question involves selecting exactly the fields from [Example](../examples/ledger-question.json). There are 2–8 choices for ID. The recommendations must be from ID. JSON can have a maximum value of 64. KiB does not accept repeated keys or NaN/Infinity. The integer values do not accept boolean/string values. API and request/action are simply used to store data; they do not have any actual functionality. `action.type` is not used in this context.

The reply includes information related to the local login process, along with the declarations for source/reference. Additionally, `trust=local_attribution_only`, `action_applied=false`, and `dispatch_enabled=false`, `grant_status=unverified_local` are also included. This is not yet a confirmation of user authentication through Claude/Kiro/Codex, nor is it a confirmation of isolation from the process using OS as the user identifier. Future worker adapters will not use these records, as the execution grants have already been approved.

Set state outside source to reduce the risk of mistaken correction/commit, not create security boundary by yourself. Do not put secrets, real CV data or all private chats in spec/grant/question. Spec snapshot and the information delivered is in DB. The person with read state authority can read that data.

<a id="persistence-và-lỗi"></a>

## Persistence and mistakes

Mutation is performed using transactions SQLite `BEGIN IMMEDIATE`, in a synchronous manner FULL; task/request/reply. It also involves the use of events for committing changes. Reading is done using `mode=ro`. No initialization of DB is required, nor is it necessary to call the model. The state is empty; task/request does not belong to the current project, so it is rejected. Schema/app ID do not migrate or overwrite anything on their own. This is the initial version of the schema; upgrade/backup will be orchestrated later on.

Event has sequence and `--after`, up to 200 records/time; use `next_cursor` to read again. Poll can read repeatedly, consumer keeps cursor. No push notification/outbox delivery service. DB is record source, not rebuild task from event log.

CLI Returns exit code 0 upon success. Returns exit code 2 when input/revision/conflict/storage encounters an error. `--json` returns the object `error` due to an operational/Storage-related error. Syntax errors in CLI are reported by argparse, resulting in exit code 2. No alternative responses are attempted, and no success is reported when the transaction fails. If the process terminates before committing, the transaction is rolled back. If committing occurs but stdout is lost, record/receipt is used again to attempt the process.

<a id="bằng-chứng-và-bước-tiếp-theo"></a>

## Evidence and the next steps

`tests/test_ledger.py` Restarting using the process CLI Separately. submit/reply At the same time, there is a rollback when an error event is recorded, when a process dies before a commit is made, when the revision history is affected after a file is deleted, when project isolation is violated, and when newer schemas are rejected. This is a test of the local ledger. There are no workers available to verify this situation. supervisor/worker Or, a multi-provider handoff.

P1b: admission/reservation/action receipts and supervisors use the adapter to connect to the system. P1c: Now, the worker Codex is connected, along with boundary/process recovery. P1d: The general planner is also connected. See [backlog](mvp-backlog.en.md) and [coverage](proposal-coverage.en.md) for more details.
