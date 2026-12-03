<a id="thông-báo-onecrew-theo-vòng-đời-task"></a>

# Notifications throughout a OneCrew task

Selected and implemented alternative channel 10/10/2026: [Windows result window](desktop-notifications.en.md) is emitted by workflow according to events, prevent duplicate sending and save report/receipt on D:. Scheduler remains PAUSED. Do not apply heartbeat restart steps in the history document below; close the window without replying or resume task.

Changes as requested by users, 10/10/2026 15:52: Turn off the iterative check schedule `onecrew-k-t-qu-v-c-u-h-i`; does not re-enable itself when resumed according to the old procedure below. Users only want a result when completed, or an error/question that can be handled when blocked. The mechanism for direct callback from the runner to the chat is not available; no statement has been made replacing the scheduler with callback. Final heartbeat 15:51 on task b9a0c151d7274e97b5515f8318ad44e2 was observed through host history (marker 563ca3556686184c), but users reported that no useful notifications were seen. This receipt only demonstrates content in history; does not demonstrate the ability to attract attention or OS toast. Batch was confirm/ACK; task and CREQ remained blocked/pending, not answered or resumed by the turn off of the schedule.

Date 09/10/2026. Replaces the checklist for the entire history continuously. The status/batch read is code, not calls to the worker; host Codex only runs the track when entry has the schedule enabled for the mounted task.

<a id="lỗi-đã-sửa"></a>

## Fixed error

The handover-reading task finished at 22:55 but its batch remained pending. The result path was 238 characters. Repeating the full hash name in the old temporary filename increased the path to 272 characters, too long for Python on that Windows machine. `durable_write` now uses a short sibling filename while preserving the atomic write, fsync and replace sequence and the batch ID. Acknowledge the batch only after a successful write. `notifications feed` also returns pending_batch and last_error. A sink failure must neither fail the task nor count as delivery to chat.

CREQ uses conversation_questions table to check revision/pending before delivery; not misplaced because it is found in task requests table.

<a id="quy-trình-entry-khi-giao-hoặc-tiếp-tục-task"></a>

## Entry process when assigning or continuing tasks

1. Start the runner and get Task ID. Keep terminal/background flow.
2. Find the heartbeat of the chat using automation_update and configure it in CODEX_HOME/automations; update existing automation, do not create duplicates. A chat uses a separate consumer. Use only the host tool to change the calendar, do not manually write automation.toml.
3. Add a new Task ID to the list `--task` in the prompt; keep other tasks active. If the consumer is keeping a batch ACK, handle it before changing the list. Do not re - initialize the consumer to unnotify.
4. Enable heartbeat if a task was just dispatched or a notification has not been delivered. Each run executes exactly one `notifications watch`. Empty batches are ACKed immediately. Batches with notifications: the scheduler run calls `begin-delivery` with content, thread, and automation; log the returned `message` verbatim at final then end the run, **do not ACK or pause before logging**. Do not run worker, modify source, or self-reply/approve/resume from the watch run.
5. Next scheduler reads the chat history using `read_thread`. Only the final of a heartbeat session is completed, correct automation/thread, correct all content and markers are received by `confirm-delivery`. Manual status messages, commentary, tool output, truncated content and ACK self - declaration are not sufficient. Then ACK with a list of tasks returned `should_pause`. When true, host updates the heartbeat itself to PAUSED. If unread or the runner is alive, keep the schedule to the next session. When needed by the user and no independent work is running, report the question already PAUSE; the question is still pending. Entry pops up after the real answer and actually resumes.
6. CLI/bridge error: no ACK, one time report and PAUSE to avoid error loop. If message has started but not found in history, call `delivery-missing`; up to three checks and pause with error, keep batch unallocated. Do not manually log a loop when you do not know if message has been sent before.
7. When a user requests to replay an omitted message, use `redeliver --task ... --reason ...` to re - create the current status message, keeping the cursor and history intact. Do not create a new consumer or backtrack the cursor to play back the history as well.

Examples of data commands (parameter project/state-root set before notifications):

```text
notifications watch --consumer <chat-consumer> --all-projects --task TASK-A --task TASK-B
notifications begin-delivery --consumer <chat-consumer> --all-projects --batch <batch-id> --thread <thread-id> --automation <automation-id> --file <body.txt>
notifications confirm-delivery --consumer <chat-consumer> --all-projects --batch <batch-id> --evidence-file <read-thread-response.json>
notifications ack --consumer <chat-consumer> --all-projects --task TASK-A --task TASK-B --batch <batch-id>
```

`watch` only sends events of specified tasks (and conversation questions with affected_tasks respectively), old error checkpoint type has been replaced by new state. If runner is no longer alive without end result, tell to check once; do not re-run. ACK record assigned warning, do not change grant, deadline or decision. Unread check after ACK avoid off-schedule if task just finished between read and confirmation.

<a id="cấu-hình-chat-hiện-tại-và-giới-hạn"></a>

## Configure current chat and limits

Heartbeat `onecrew-k-t-qu-v-c-u-h-i`, consumer `codex-onecrew-active-20261009`, uses a one minute beat when tasks are being reported. On/off status is managed by the host tool. Empty runs while tasks are active are still host sessions, even if no messages are sent; when PAUSED there is no idle check. Latency depends on scheduler/app/protocol; not instant callback.

Plain CLI, Claude/Kiro outside this chat do not automatically enable Codex calendar: entry requires task mount and call host's calendar adapter. There is no API callback directly from the runner to Desktop. Independent Consultation is not part of this `--task` watch; use conversation/inbox or separate adapter, do not enter CONSULT-ID like TASK-ID.

Set up user-managed OS/app notifications: [OpenAI Docs — Notifications](https://learn.chatgpt.com/docs/notifications). The chat message does not prove OS is toast.

<a id="kiểm-chứng"></a>

## Verification

Tests: Python Store equivalent long path; sink batch hold error; record same batch then ACK; error seen; CREQ delivered; running → completed → one-time indicator → pause; completed between pull/ACK; unanswered questions; other tasks still running; dead/unknown runner; filtering unrelated tasks and old error checkpoints. Live: batch handover `723eb2c54b878119d1054d9635620367eef1dd82c56c3b16e987d916bc75f2b3` recorded and ACK successful after fix; tool host accepts new heartbeat configuration. Actual scheduled delivery and self pause need to be collated next tick, not inferred from unit tests.

Live host lifecycle: automation_update confirmed ACTIVE and PAUSED. In editing, entry reads and delivers event 814 of Cloud Auth, ACK batch b4012a435d254472ceac62d5f8977bc944a977041bb53337c1fa1c866a14de05 returns active=false/unread=false/should_pause=true; host tool confirms PAUSED. This is a test of host operation in the current turn, not having to observe a scheduler wakes up by itself. 82 regression tests passed, after adding pause/build/race conversation processing, 23 focused tests passed. No task model is run for notification tests.

<a id="sửa-nhận-định-sai-về-giao-thông-báo"></a>

## Correction of incorrect assumptions about notification delivery

ACK event 814 in previous edit was internal processing confirmation, not proof of automatic notification. Host status ACTIVE → PAUSED previously only proof of configuration change. New latch ND05–ND07 forbids using that to consume batch watch content. Local file feed is still used ACK because file recording confirmation does not mean sending chat.

Receipts have host thread/turn/message ID, proof hash and time of confirmation, saved as last_delivery after ACK. Source is the real response of read_thread provided by a reliable adapter; CLI does not have the right to self - query host and does not authenticate by data cryptography entered by the same OS user. Do not consider receipts as proof that OS has shown toast or that the user has read.

Current proofs: 50 tests notification/watch/delivery/discussion passed, including read/unprepared ACK, manual/commentary/false thread/sai automation/missing content are rejected, restore between sending and ACK, limit when receipt is not seen, and redelivery does not reverse cursor. An actual scheduler turn still needs to occur after the end of the edit; keep scheduler ACTIVE and batch unfilled ACK until that proof is available.
