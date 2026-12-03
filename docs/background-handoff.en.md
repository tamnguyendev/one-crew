<a id="giao-việc-nền-và-chờ-quyết-định--09102026"></a>

# Assigning foundational tasks and awaiting decisions — 09/10/2026

Updated 09/10, after revision 9: [Life cycle notification for the current moment](notification-watch.en.md). Fixed Windows temporary file that made batch not delivered. Host watch only follows Tasks ID associated with chat, ACK makes it possible to pause when the user is finished. Entry re-enabled when dispatch/resume. This is a limited scheduled checking, not a direct callback; it is necessary to distinguish test lifecycle from a real host send and pause. Pull/ack/inbox remains the same.

Scope: Comments related to returning chat messages after dispatch, building the terminal verbose output for agents, as well as notifications and skipping questions. This does not involve expanding the routing model or modifying the product itself SRM.

| ID | Acceptance requirement |
|---|---|
| BG01 | By default, Android dispatches to the Windows background process. CLI returns task/key/PID, and the status of the command after the handshake is limited. No waiting is required during the build process. The process becomes foreground-only only when a request is made explicitly. |
| BG02 | At most one native build can exist in the same state-root at the same time. This includes multiple projects and different foreground paths. The queue does not call the model. |
| BG03 | Both key/config instances do not run concurrently. The other configuration was rejected. The individual builds were canceled. The runner was reported as interrupted, and it did not attempt to replay the process. Both the deadline queue and the individual builds are limited in duration. |
| IN01 | The question must be saved before it is displayed in the chat. defer/skip keeps it in a pending state, along with its revisions. It doesn’t automatically recommend any answers. Answers from other entries still use the same revision. |
| IN02 | Feed sustainable notifications about results, blocked messages, and questions. Read the notifications without any loss of data. restart/retry does not cause any data loss. |
| IN03 | The bridge reports on the current chat state using the capabilities supported by the host. It does not promise immediate callback responses, as is the case with only polling. |
| UX01 | The terminal is used to monitor the build process, the agent of the team project/task/unit, as well as the questions and commands that need to be executed. The viewer is closed, but the runner continues to run. |

The entry must be completed after confirming the dispatch. No further polling rounds should be held in the chat. When asking for status information, read it once. Optional questions continue as previously stated, within the existing rules. Obligatory questions must be preceded by `request create`; when the chat tab is dismissed, `request defer` should be used. Questions marked with UI are not related to approval processes.

The current deadline workflow still includes waiting for users. There’s no ability to extend the budget automatically. If the deadline passes, the tasks become blocked, and any remaining questions remain pending. If responses are delayed, it’s necessary to check the deadline. resume/extension has the permission to do this. The build process also has its own waiting queue, so that time isn’t wasted just waiting for the slot to become available.

The status of implementation and the test evidence show that `proposal-coverage.md` is a contract, not a statement indicating that the task has been completed.
