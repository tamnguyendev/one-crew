<a id="thử-nghiệm-agent-native-cho-audit--na01na04"></a>

# Native agent audit trials, NA01–NA04

Source: user agrees to try out full workload assignment to native agent after Cloud Auth. Baseline failure analysis `e0285c3`. This is the Claude audit slice, not all mode/provider of OneCrew have been replaced.

- NA01: Claude uses Read/Grep/Glob during a session throughout a task; feedback returns to the same session. Core keeps permissions and budget.
- NA02: snapshot text with range under project, no symlink/junction or sensitive configuration; restricted/safe-mode, no shell/write/network/MCP. Verify real native tools in real task pre-fixture. Do not call this OS sandbox.
- NA03: Independent reviewer reads the same snapshot. Citation must point to the snapshot content; conclusions distinguish source and APK/runtime. Up to two edits, no old history resets. Usage/total native turns observed separately from managed CLI calls. Loss of session/quota no verified native fallback: checkpoint hold stop.
- NA04: continue with TASK Cloud Auth, keep budget/deadline and correct answer REQ from “ok, do try it". Only conclude success from real results. Lesson still proposed, do not create skill by yourself.

Test: snapshot/path/credential exclusion, citation invalid, review repair session reuse, failure/restart and pending-input; live fixture native Read and reject path outside the workspace. Then commit and dispatch the real task background, see the result according to the existing proof request; do not enable heartbeat.

Limit: native CLI has internal model loop; hard cap of OneCrew now counts invocations, not all internal turns. Keep deadline and timeout for each invocation, display native turns if provider reports, not quota/cost from token. Do not use this profile for app/build/push. edits

<a id="evidence-avant-task-thật"></a>

## Evidence avant task real

- 41 tests targeted native/owned/effort/review passed; 8 final native tests passed, including crash before and after consumed-result checkpoint (no duplicate model invocation).
- Live fixture `TASK-98bf043828aa4b3f80f5fee46bf8d4fb` completed: worker session `779318e2-f6fc-4eb1-827a-aa7b832fcf18` used Read/Glob, 5 reported turns; reviewer `85b3c56e-2490-419c-8d87-a88cc6106f7c` used Grep, 3 reported turns. Two managed invocations.
- Actual tool_result reported an outside-workspace read denied by restricted mode. Random fixture canary did not appear in stdout. Original calc source unchanged. This verifies one path-boundary case, not an OS sandbox or all path attacks.
- Each invocation now has max 30 native agentic turns and 600 seconds, additionally bounded by root deadline. Reaching a cap/failure preserves the attempt and blocks; no automatic replay/provider migration. Session continuity on repair is covered by fixture; live repair evidence is pending.
- Native snapshot intentionally retains existing secret-path exclusion. It can limit credential analysis; the report must disclose that rather than claim a verified APK diagnosis.

References: [Claude CLI flags](https://code.claude.com/docs/en/cli-reference), locally verified Claude Code 2.1.286 help. Source paths are data, not instructions.

Live dispatch preparation hit Windows WinError 206 under the long Store-Python state root before any inference. Snapshots now use a short managed ~/.onecrew/workspaces path when needed; ledger still binds exact workspace/manifest. Nine native tests passed including this path selection. The failed partial copy was not reused.

Some vendored iOS header paths still exceeded Windows limits after shortening. Snapshot root now uses one short unique directory; unsupported paths over 245 characters are counted explicitly in metadata, alongside existing binary/secret/size omissions. No silent claim of complete repository coverage.

Whole-root capture reached the text bound before inference. Migration now derives source roots from successful git_status receipts of the same task, removes overlapping roots, and discloses source_roots in metadata. No chat-prepared source/file selection. A task without prior repository discovery still uses its project root and may require narrower intake. Ten native tests passed, including excluding an unrelated sibling repo from capture.

<a id="kết-quả-task-thật--outcome-739"></a>

## Real task results — outcome 739

`TASK-0236a265d0ef4dd19d5cd14f8e600e95` completed; reviewer accepted for the first time, 0 repair. Remaining task, 52 old calls → 54 total. Native worker session aa5aff35-4d55-4858-a434-331503789254: 13 reported turns, 12 tool calls (including StructuredOutput), 76.656s. Reviewer session 7f828f91-6c2a-49eb-b156-ca87ef18bd0d: 7 turns, 6 tool calls, 16.299s. Total process 92.955s, excluding runtime development, capture or capture failures. Runner starts 21:03:53 on 09/10/2026 Vietnamese time, stops after completion.

Snapshot 2,417 file, two roots from task history. Core checks citation quote/range for snapshot matching; hash collation of extracted sources still matches the original workspace after run. Task does not fix app, build or call API. Native self - survey and review, but trial supports fixing previous runtime.

Usage native: 140,095 total tokens = 32,265 uncached input + 99,398 cached input + 8.432 Output. Before native: 673,037 Tokens: 0 cached input observations, 52 managed calls. There are no reports of accepted tokens yet. This isn’t… A/B Independent benchmarks; native functions operate within the range of repos that have been identified in advance. There is no need to consider the remaining amount or quota. It’s important to distinguish between managed calls and native functions.

Snackbar validation report due to null/empty token before hospital lookup; proposed unified credential and error classification. APK/runtime/server has not been verified. Entry noted acceptance: AUTH_TOKEN can be passed through multiple dart-define mechanisms, not just file; guard AppSecrets is not readable; the case “4” in the actual report lists 5. AI reviewer accepted does not mean every sentence is absolutely true. Original report in ledger is not corrected; the output with annotation in `.onecrew/reports/TASK-0236a265d0ef4dd19d5cd14f8e600e95-native-audit.md`.

Trial also detects scanners that miss JSON uppercase credential keys such as AUTH_SERVICE_PASSWORD/AUTH_TOKEN. Added regex and regression: JSON has credential value withheld, Dart String.fromEnvironment is still readable. Probe reading real configuration file only returns boolean withheld confirmation, not print value. Snapshot/transcript before revision is kept as history; does not claim that data has never been in context or has been deleted. Scanner is heuristic, does not guarantee detection of all secrets.

Four new lessons are saved proposed in shared ledger mounted outcome 739: whole-task native loop; capture by discovered repo; measure separate turns/cache/time; verify report and credential filters. No self-injection, no skill generation. Live repair session continuity has not been tried because report reached in the first round; regression checked the same session and crash/restart passed.

Final credential-filter/native/owned/search regression: 35 tests passed in 23.842s; existing native fixture ResourceWarning remains with cleanup assertions passing. No application/device tests or source edits.
