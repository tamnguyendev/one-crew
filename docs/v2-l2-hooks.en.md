<a id="v2-l2--hook-cho-claude-code-cưỡng-bức-khi-làm"></a>

# v2 L2 enforcement hooks for Claude Code

Objective: AI in Claude Code is blocked on the spot when outside the scope of the approved contract, and does not automatically say "done" when the benchmark has no verdict. This is only applicable to sessions with hooks; other sessions are still "uncontrolled".

<a id="chủ-sở-hữu-bật-một-lần-cho-mỗi-project"></a>

## Owner turns on (once per project)

1. `onecrew --project P --state-root S plan enforce on --by owner --reference "..."` (dispatch gate, existing since L1).
2. `onecrew ... hook install --print > hook-settings.json`, read and paste `hooks` and `permissions.deny` into `.claude/settings.json` (OneCrew does not manually edit the settings file).
3. After `plan approve`, file `<project>/.onecrew/active-plan.json` (and copy in `<state-root>/plans/<tên>/`) is exported. Default `mode: log` (write only, no blocking). Switch to block: `onecrew ... hook mode enforce --by owner --reference "..." --plan <tên>`.

<a id="hook-làm-gì"></a>

## What Hooks Do

| Command | Events & Events | Behavior |
|---|---|---|
| `hook check` | PreToolUse (`Edit\|Write\|MultiEdit\|NotebookEdit\|Bash\|PowerShell`) | External file repair `owned` or match `non_goals` (path type), hook/ ledger/`plans/`/sqlite file, matching command `bash_deny` (push, tag, `rm -rf`, `pip install`, `plan approve/accept/enforce`, `verdict record --by owner`, `ONECREW_ACTOR`, `hook mode`), write file via shell (`>`, `tee`, `Set-Content`, `Out-File`, `cp/mv`, `sed -i`) out `owned` → exit 2 with rules and how to change (`plan amend`). Internal error: blocked in `enforce`, allowed to pass in `log`. Plan file corrupted or expired: considered as `enforce`. |
| `hook prompt` | UserPromptSubmit | see keywords ("hour", "skip", "untest", ...) prompt a line; never block |
| `hook stop` | Stop | only for a session that did work of the plan: current marker has no verdict pass → `decision: block`; pass up to 2 times per session and write `stop_cap` |
| `hook session` | SessionStart | contract summary ≤ 25 lines do `additionalContext` |
| `hook sync` | (tay) | enter `violations.jsonl` in ledger: `hook.blocked|logged|reminded|stop_blocked` |
| `hook box` | PreToolUse and PostToolUse (`ExitPlanMode`), only with `onecrew init --box on` | an ordinary plan (not starting with `OneCrew XIN DUYỆT`): silent. A OneCrew card: before the box, the box shows only when the session is in plan mode, a ready record of `owner card` is under 15 minutes old, the card rebuilt from the ledger matches character for character, the plan is still the latest revision, the owner typed a turn in the last 15 minutes (a message of another session does not count) and no settings file can answer the box for the owner; otherwise a deny with the reason. After the box: only the PostToolUse with the same `tool_use_id` (the owner clicked "Accept and use auto mode" or "Accept") records the approval, once, then enforce; "Reject" sends no event, so nothing is recorded. A plan that edits the approval machinery never goes through the box: the owner types their words. A shell command that runs `hook box` is blocked |
| `hook export P` / `hook mode` | (hand; `hook mode` of owner) | `hook export P` only refresh the plan that is currently running the project (anyone, even if the file expires); change to another plan only through `hook mode enforce --plan P` or `plan approve` of the owner; checks, corrections or `hook export` of another plan do not change the plan, no matter who runs it (2.5.0.dev25). Exception: the plan that is running has been accepted, then an effective plan is taken the right to align. `hook mode` change `log`↔`enforce` |

User-level Hooks (#25): `onecrew hook user install|status|uninstall` (runs by itself, rejected in session AI when editing `~/.claude/settings.json`) adds a correct entry PreToolUse to run `hook check --scope user` in user settings, so that the Claude Code session is open outside the project and its subagent is considered by the target project plan when written to it (the same reviewer, the same places: the session plan, the cwd and the repo that the command writes to; `cd` before the command also counts as the place to run the command). Record `violations.jsonl` has `agent_id`, `agent_type`, `tool_use_id`, `scope`; user hooks write only when the session project does not have its own hook OneCrew. The body of the heredoc is not the letter of the shell (except when given to `bash`/`sh`); code given to python/node/perl/ruby via heredoc, `-c`, `-e` or here-string is read for file write commands, the path calculated at runtime is rejected where the watch plan is located. Excluded: other AI tools, programs that write without the above tools, operating system sandboxes.

Real limit: Bash is not a security boundary (the Hooks read the command, no scripts are seen); the hard layer is `permissions.deny`. See `docs/v2-parking-lot.vi.md` (L2 label) for the unmade part.

<a id="ngân-sách-theo-mục-và-creq-có-hạn-cổng-v2-bật"></a>

## Per-item budgets and time-limited CREQs with the v2 gate enabled

- `Control.reserve` receives `operation.item`: `wont` and `should` items must not be ticked when approving without running; `should` does not deduct the `repair_reserve` portion (20%); each item has a maximum equal share; if a `must` item hits the ceiling, stop the item and ask the owner **one** question (`v2.item_budget`, counted collectively in `attention.questions`); if a `should` item hits the ceiling, stop and move to the next item.
- `solution_gate.question` of type `solution_change` requires `delta` (`add|drop|budget_delta`) and `reason` ≤ 200 characters; the third request is rejected and the plan is set to `stopped_with_report`.

<a id="sau-review-opus-lần-1-r2"></a>

## After the first review of Opus (r2)

- The hook finds the plan in two places: `<project>/.onecrew/active-plan.json` and the copy in `<state-root>/plans/<tên>/` (print configuration has `--state-root`). Deleting `.onecrew/` does not force the hook to close: the hook restores the project instance from state-root; a project instance that deviates from state-root is considered to be fixed and blocked.
- `plan approve|accept|enforce`, `verdict record --by owner`, `hook mode` are rejected when the process has `CLAUDE_CODE_CHILD_SESSION` (Claude Code sets for the tool's shell and hook; the owner's terminal IDE has only `CLAUDECODE`). The owner runs these commands in a separate terminal.
- Verifier `command` runs on checkout using `git read-tree` + `checkout-index` (not `git archive`), with the environment being a permission list (uncheck `PYTHON*`, `GIT_*` and any unknown variables).
- Ceiling Stop: 2 stops per stop; after the pass the counter goes to 0.
- Limit on requests sent to the owner (CREQ): all question types count toward the limit of 2 and all require `reason` ≤ 200 characters when the gate is enabled.

<a id="sau-review-opus-lần-2-gói-v2-fix-c9-c10-c13-stop"></a>

## After the second review of Opus (package v2-fix: C9, C10, C13, stop)

- Git (C9): push rule for receiving `git`, `git.exe`, with or without full path and brackets (test hooks for unbracketed form), plus `push`, `send-pack`, `http-push`, `git -C d push`, `git config alias.*`. `permissions.deny` with `*git.exe*push*`, `*send-pack*`, `*http-push*`.
- Write nested file in string (C10): write target is found on the root command, on the form of unquote/backtick/exponent, and (recursively ≤3 cascades) in each paragraph in brackets: `iex '…'`, `powershell -c "…"`, `cmd /c "…"`, `bash -c '…'`. Paths with spaces in brackets may be cut at the spaces, and errors in the direction of blocking. It is still the reading of the command, not the security boundaries.
- **Owner's verbs** (C11/C13): `plan.require_owner` rejects itself when there is a session variable AI (see `docs/v2-step0.vi.md`); `ownership.refuse_argv` and `bash_deny` overlay `plan unknown close --by owner`, `plan poc record --by owner` (including abbreviations `--b`).
- Stop ceiling (`stop`): contract has `stop {max_stuck, max_repairs_total}` (default 3 and 8; `max_stuck` 2–10, `max_repairs_total` 1–50; old revision has no fields, default). `max_stuck`: consecutive number of failures of a marker on the same artifact (AI rerun without change); stop ceiling. `max_repairs_total`: total verdict failed on all markers of revision; stop ceiling. Order of reasons: `max_repairs` of marker, then `max_repairs_total`, then `max_stuck`. Stop = event `milestone.stopped` (has `reason`), plan `stopped_with_report`, correct question `v2.plan_stopped` (included in `attention.questions`). AI fails to unlock ceiling: change ceiling is amend + re-appraise.

<a id="kế-hoạch-stopped_with_report-job-4-bản-4"></a>

## Plan `stopped_with_report` (Job 4, Version 4)

When the plan stops, the hook blocks all: Edit/Write/MultiEdit/NotebookEdit and EVERY Bash/PowerShell commands exit 2, including `cat` and `git status`; there is no allowlist. A shell command allowlist (tryed in job 4) always has a way past an apostrophe, `cd`, a path with the same program name or command parameter, so the owner chooses to discard it altogether. To read the proof (receipt, diff, file) when stopping, use the Read, Grep and Glob tools: they do not pass through this hook. The block message says so. The status `accepted` is not blocked by the hook before.

<a id="hook-stop-biết-chờ-job-11a"></a>

## Hook `Stop` knows to wait (job 11a)

`Stop` blocks an unfinished plan up to `STOP_BLOCK_CAP` times per session, then releases it. If the plan is waiting on something outside the session, the hook releases immediately (exit 0) and records `logged` with `rule: stop_waiting` instead of `stop_blocked`. This happens when (1) a milestone in the active revision has a `verdict.receipt_issued` event with no subsequent `verdict.recorded`, or (2) the anchor task has a `pending` owner question. `active_plan.build` writes these conditions to the active plan’s `waiting` field (`receipt_without_verdict`, `open_questions`). The hook reads the field after refreshing it from the ledger. Receipts appear only after a command finishes. While a background `verdict run` is executing, the ledger has nothing for the hook to observe. The hook can detect an open question or the usually brief interval between receipt and verdict.

## Which sessions Stop may hold (issue #62)

- A session belongs to the plan once a call of it that the hook allowed writes a file inside `owned`, or runs `onecrew verdict run`, `plan amend|advise|respond`, `engine-role run|next` or `engine step|verify` naming the plan (its subagents included). It is noted under `.onecrew/plan-sessions/`. Stop never holds another session; the write block (`hook check`) is unchanged.
- Reminder wording: for an `owner-manual` milestone, one that is inconclusive or out of repairs, or a revision waiting for approval, it only says it waits for the owner. For a machine milestone it names `verdict run` and says not to run it when the owner does or the work is unfinished. After `stop_cap` lets the session go, the count starts again.
