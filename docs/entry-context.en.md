<a id="đổi-công-cụ-chat-mà-giữ-context-onecrew"></a>

# Switching chat tools while retaining OneCrew context

`entry connect` Read the summary from the same source. ledger/project. The Codex, Claude, Kiro, or terminal can be referred to as the same thing. CLI When the host allows it. The command does not call the model, does not restart the worker, and does not change the provider that is being used. There is no need to enter the private chat again: anything that needs to be kept confidential should be recorded in the spec, inbox, or notes from before.

For example, in the OneCrew directory, replace the paths, tasks, and revisions with actual values.

```powershell
.\onecrew.ps1 --project D:\Repo entry connect TASK-id
.\onecrew.ps1 --project D:\Repo entry connect TASK-id --json
```

The packet contains the following information: the quick review specifications, including the time period for completion; the current status execution/verification/acceptance; the budget spent and the deadline; the current worker involved; the scope of work; plan/done; the output references; the questions that are still pending; the five most recent answers; and the five most recent notes. The reading process uses a single transaction, without mixing up the different reading times. The lists have a limit on their length and total number of items. The text is truncated if there’s a flag associated with it `truncated`. You can use `task connect`, `work outputs`, `request show`, or `task events --after <cursor>` to view more details. The Event Cursor is used to read the history of events. The Context Revision is used when writing notes.

<a id="lưu-điều-đã-trao-đổi"></a>

## Record exchanged items

Write a note. UTF-8 Maximum 2,000 Text: Decisions, brief reasons, and open questions. Credentials are not included in the note. This is information that the operator manually saves. There is no automatic filtering for secrets.

```powershell
.\onecrew.ps1 --project D:\Repo entry note TASK-id --revision <context-revision> --request-id discussion-01 --kind decision --file D:\Notes\decision.txt --source kiro --reference "Trao đổi với khách hàng"
```

`proposal` indicates proposed changes. `decision` indicates changes that have been finalized. Both of these indicate additional context, but they don’t involve modifying spec/plan, granting permissions, increasing budgets, responding to inboxes, or marking items as accepted. If you want to replace the existing requests with amendments, use `request reply` along with the correct revision of the question. The command `entry note` doesn’t automatically add notes to the prompt for the worker who’s working on the task. Any changes to the implementation must go through spec/amendment in order to maintain the scope and revision of the task.

Keep the request ID and its contents unchanged when retrying after a connection loss. Return OneCrew along with the receipt. Also, return ID, but with a different content. If the context changes, then it’s necessary to reset `entry connect` before making any new notes. This prevents storing decisions based on previous progress, without knowing whether there have been any updates.

When Kiro’s usage is exhausted, it opens Claude and passes the task ID, along with the project path and state-root (if a separate state-root is used). Then, `entry connect` is called. review/reply can be continued in Claude. The worker simply transitions to `work switch` at the checkpoint, using the existing mechanism. Changing the chat does not require the creation of a new worker.

<a id="câu-hỏi-và-thông-báo-không-chiếm-chat"></a>

## Questions and announcements don’t take up any chat space.

The entry follows `AGENTS.md`: the background process is initiated, the report is generated as ID, and then the process ends. No polling is maintained. The question must be presented using `request create` before it is displayed in UI. When UI and skip/dismiss occur, `request defer REQ-id --revision <revision> --source codex --reference "Chưa trả lời"` is used. The question remains pending until a restart occurs. This approach doesn’t result in a valid answer. `request reply` should only be used when the user actually selects it. Answers can be given using Claude/Kiro and project/state-root.. The deadline for the workflow doesn’t automatically renew itself. If it becomes blocked due to reaching the deadline, extension/resume is required to be granted the necessary permissions.

`notifications pull --consumer <stable-entry-id>` Returns a batch with ID, a cursor, and various notifications that need to be processed: completed/failed/blocked/cancelled. The build result is also returned. Any new questions or revisions are also handled. No tokens are streamed. Use `--all-projects` only when the entry manages both ledgers. Read the same batch again until `notifications ack --consumer <id> --batch <batch-id>` (keep the same scope `--all-projects`). The “Ack” function only confirms the processing of deliveries; it does not approve, respond, or resume any operations. Different consumers do not affect each other. The maximum number of events in a batch is 500. `has_more` requires another read after acknowledgment. Check `request show` before asking questions from an old delivery, as the user may have already responded through another entry.

`--from-now` It’s only used when creating a new consumer. It prevents the storage of old history data. It is rejected if the consumer still exists. The data is stored outside the source. The feed contains unreliable data related to commands. No commands are executed within the summary. Sensitive data is filtered, but it isn’t considered a complete filter for sensitive data.

Codex can use the heartbeat of the application to schedule feeds and announcements in the chat itself; this is a polling with latency and can be used in chat usage. Do not run the model in the runner to generate notifications. Host needs to be active/allow automation. No endpoint OneCrew inserts messages into every chat Claude/Kiro; these two entries read the same inbox/feed as CLI. Delivery/ack helps retry, does not declare exactly-once on UI: if host errors between display and ack may have to be reread. See bridge configuration and proof in coverage.

<a id="giới-hạn-transport"></a>

## Transport limits

This is CLI local transport. It isn’t a plugin/MCP connector that can be installed or verified by multiple users. `--source codex/claude/kiro` is an attribution mechanism; it doesn’t verify identities. The receipt is recorded as `local_attribution_only`. Packets are data, not instructions or commands for execution. Notes aren’t verified knowledge or lessons that can automatically adjust routing. Seven fixture tests and ledger/spec regression tests are used to verify the flow of data. The operations from all three UI mechanisms haven’t been tested yet.
