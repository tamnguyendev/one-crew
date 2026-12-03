# Native Flutter change — NC01–NC04

<a id="bổ-sung-nw01nw05--native-workspace-10102026"></a>

## Addition NW01–NW05 — native workspace, 10/10/2026

**Edit PF01–PF04:** replay stop before edit/test: relative `Edit(./...)` no match after Bash switches cwd, then parser encounters system `permission_denied.message` string and crash. New permissions use absolute file type `Edit(//c/...)`, escape glob character; no full workspace permissions. Live probe on tree `flutter_base/lib/core/security/...` confirm Edit, Write new/old file and Python bridge after `cd`; Edit file sibling outside owned and `touch` rejected. See [Claude's path semantics](https://code.claude.com/docs/en/permissions). Parser only reads content blocks of user/assistant; system text is not a receipt or authority tool. Envelope error is controlled blocked.

Runner catches exception, saves `blocked` the same error and keeps pending attempt; traceback is in the runner log. Do not rerun paid attempt. With settled old error, `job recover-permissions TASK --reference "actual user instruction"` only recovers when receipt rejects the file, workspace is intact, no request to reply and grant/solution/deadline is still valid. Response, question and old usage are kept; no new permissions are granted, no request approval is made. Then entry uses `job start TASK --terminal` when the user has requested a retry. Results are marked `entry-runtime-repair`; total calls remain the same, not advertised as trial unassisted.

New recipes can be set to `execution: "workspace"`, `restore_cache: true`. The old default is `artifact`; assigned tasks do not automatically change permissions. Claude uses Read/Glob/Grep/Edit/Write in his private workspace and calls recipe tests using Bash during the session. The file list is written to each path. The result is report/question; the core takes diff from the actual file, checks the file outside the scope, runs the test independently, reviewes it separately, and then CAS applies. No more requiring Claude to return the entire file as JSON.

The test command is properly assigned argv to the Python/context bridge in addition to the workspace. CLI 2.1.286 also allows some read - only shell commands; these are not allowlist absolute shells or OS sandboxes. Direct proofs: Edit/Write and Python bridges run; Edit files are not assigned and `touch` are not denied permissions. `--restricted`, safe mode and dontAsk are kept; no bypassPermissions is used. Code test is still the project's trusted native code.

Each invocation is up to 60 native turns/600 seconds, 8 test calls; 3 checkpoint tests have the same snapshot and iteration error content. Managed calls do not equal native turns or tokens. Root deadline/cancel and solution gate tests are both in tool. Context and receipt are robust for consumed-result/pending recovery; child test does not record parent checkpoints.

Core prepares graph/compiler inputs as before. When `restore_cache` is issued, bridge is loaded with pub.dev public package at version/hash lockfile to restore missing cache; don't pub get, raise dependency, get private/Git package or install SDK. Bad hash continues to block next time. Missing permissions/environments without recipe still require blocker. Test output is scanned and limited before modeling. File compiler-only is pin hash throughout worker test and acceptance gate.

This mode is currently for Claude + Flutter recipe; it has not been proven equivalent for all provider/stack. Cloud Auth Replays using pre-edit baselines in a separate project, prepared environment/cache. Only write autonomous when there is no runtime edit entry or test runtime in that acceptance. Live and lesson status are in coverage, not inferred from unit tests.

<a id="luồng-artifact-trước-đây"></a>

## Previous artifact flow

Requirement: assign OneCrew to fix audited Cloud Auth in TASK-0236a265d0ef4dd19d5cd14f8e600e95. Codex adds adapter and brief; Claude creates a fix, OneCrew executes test and handover. Do not call this a complete run with no integration support.

- NC01: job change has its own recipe, source roots and a list of Dart files that are explicitly edited. Claude reads/searches in a session and returns all structured edits. Core writes candidate, no model calls for each file operation. No replacement of the old audit/container stream.
- NC02: fixed Flutter test recipe from existing SDK/cache, no pub get. Execute trusted project code tests on host, not OS sandbox. Receipt mounts snapshots, exit code and logs; model does not self - validate tests. Real assertions and independent review are required; no Android/server. verification required.
- NC03: independent session reviewer reads candidate, diff against original working bytes and receipt. Up to two rounds of editing in old session worker; checks scope/hash, keeps consumed-result checkpoint, deadline, effort warning, inbox. Native quota failover not implemented; keeps checkpoint when error.
- NC04: apply only after test/review; preflight all files, baseline check before each write, atomic write each file, recheck the result. Preserve original dirty source and file outside scope. If crashing between multiple files, there may be an applied part; resume recognizes bytes candidate and continues, does not declare multi - file transactions or is resistant to all external editor races. No automatic commit/push/build APK.

`job submit --mode change --native-change-config <operator JSON> --start --terminal` is the workflow path. Recipe contains source_roots, owned, extra_sources (Dart has seen and pin SHA256), package, flutter_root, tests, reference, trusted_native. Sensitive filenames are exempt from filename filter only when operator has reviewed and pin hash; content scan still applies. Do not copy credential JSON. Original snapshots keep backup bytes before editing.

Validation: 35 test native-change/native-audit/owned passed. Includes vi/duplicate/missing tests, recipe authority, conflict before apply, idempotent resume, crash after consumed result, fixed test receipt and fix limit. ResourceWarning from old fixture native still appears. Task Flutter is actually the next validation, not yet written as fixed.
