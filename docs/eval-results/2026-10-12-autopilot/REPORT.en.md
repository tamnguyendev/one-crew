<a id="delivery-autopilot--bằng-chứng-12102026-cập-nhật-sau-review-codex-p1"></a>

# Delivery autopilot — evidence from 12 October 2026, updated after Codex’s P1 review

The report evaluates runtime tests, real tasks, and entry assistance separately. Passing tests cannot substitute for evidence of autonomous completion. At this point no live trial had completed the entire workflow autonomously. [Design and criteria](../../delivery-autopilot.en.md)

Final delivery runtime: `153c553`. Commit `923ceb0` only adds a scorecard column identifying who sent the reply. The final harness and corpus are at `803aa2f` (35 cases, 112 probes).

<a id="trục-1--test-runtime"></a>

## 1. Runtime tests

- Full suite on `803aa2f` (runtime `153c553`): **821 tests, 820 passed**. One pre-existing error remained (`test_incremental` requires the Codex CLI and the error was reproduced before this round). At `923ceb0`, all 19 related tests passed.
- On `d7410c1` (the parent of the fix, in a temporary worktree), the 14 P1 regression tests in `tests/test_codex_review_p1.py` produced 6 behavioral failures (deadline stop/retry, partial scorecard, device permission expiry during install or after a step, and reconciliation), 4 errors from missing fields or functions (two scorecard levels, preflight `permission_left`, and the actor introduced in `923ceb0`), and 4 passing guards (continue after extension and three Delivery branches). On `153c553`/`923ceb0`, all 14 passed.
- **Final evaluation, using one harness and one corpus:** `--harness-ref 803aa2f --repeat 2`
  - Release comparison: before (`356fb82`), **32/70** passed, with 12 `assertion_failed` outcomes showing behavioral failures and 26
    `capability_unavailable` outcomes because the new modules were absent. After (`153c553`), **70/70** passed, with no regressions.
    `D:\OneCrewEvals\autopilot-20261012-v3\compare.md`
  - Historical comparison for the three P1 cases against `d7410c1`, the parent of the fix: **0/6 → 6/6**.
    Results in `D:\OneCrewEvals\autopilot-20261012-v3\compare-p1-historical.md`. On `d7410c1`, the individual probes broke down as follows.
    Behavioral failures: `RED-DEADLINE-STOP`, `RED-DEADLINE-RETRY`, `RED-SCORECARD-PARTIAL`, `RED-DEVICE-WINDOW`
    (twice), and reconciliation after expiry. Three probes errored while reading new fields (KeyError/ValueError). Four guards
    passed on both revisions (continue after extension and three Delivery branches with simulated receipts), so they do not distinguish the revisions.
- Behavioral failures reproduced on release baseline `356fb82`: P1 IME, P2 pubspec, transient-retry, ask-once, crash-replay-once (the real coordinator was terminated), and flutter-reporter-red. The remaining cases at `356fb82` were `capability_unavailable`. They establish the addition of capabilities, not reproduction of old defects.
- **Superseded runs were excluded from the totals.** Harness `6982749` produced 50/62 after `8207d61`, with `USERNAME` missing from the probe environment. Harness `b39c502` produced 62/64 after `2d46da3`, with one probe dependent on the Claude CLI. Neither result describes the final runtime.

<a id="trục-2--task-thực-tế-sandbox-settings_trial-emulator-không-dùng-a54"></a>

## 2. Live tasks in the `settings_trial` sandbox on an emulator (no A54)

Each run had the same task-level goal and envelope. AC1 required code, a failing baseline test, and review. AC2 required a debug APK and audit. AC3 covered optional device E2E. The budget was 40 calls, 2 hours, and 2 repairs. At dispatch the entry created the conversation/SOL, recorded delegated approval, and used `delivery submit --solution --goal`. It did not write the plan, recipe, tests, or scenario. The runs were rescored with `923ceb0`, which separates completion from assistance. Call counts come from the task budget ledger.

| Trial | Runtime | Where it stopped | AC1 | AC2 | AC3 | Calls | Completion | Assistance |
|---|---|---|---|---|---|---|---|---|
| 1 `TASK-fd13e281` | Before 8207d61, 3 runtime versions during the run | `product` question → entry replied stop | Not met | Not met | Not met | 13 | incomplete | assisted |
| 2 `TASK-03a6a3a9` | 8207d61, 3 versions due to commits in another session | `product` question → entry replied stop | Not met (review protocol error) | Not met | Not met | 13 | incomplete | assisted |
| 3 `TASK-e991ebeb` | 2d46da3, 2 versions due to a commit in another session | `device_assertion` question → entry replied stop | Technical checks passed | Technical checks passed | Unverified | 6 | incomplete | assisted |

None of the three runs qualified as `autonomous_complete` or `partial_complete`. All ended as `cancelled` after the entry replied stop. All three preceded `153c553`. No live trial had yet used the final runtime.

Trial 3 took two planning rounds. The first code fix passed, the regression test failed on the baseline for the expected behavioral reason, and review passed. During the build the entry deliberately terminated the coordinator. The keeper restarted it after about 3 seconds, the build replayed once, and audit passed. E2E failed: System UI stopped responding, the scenario selector did not match Flutter’s `content-desc`, and the port field lacked a `resource-id`. After four automatic attempts, OneCrew produced **one** question and **one** Windows window.

Live runs exposed several runtime defects that were subsequently fixed and covered by tests and eval cases: `parse_tests` discarded `print`, an old child generation was left open, regression used `--no-test-assets`, a valid review citing the wrong ref was misclassified as a code defect, and device handling had problems with ANR, stream locking, and Flutter labels. Codex review identified three P1 issues: a reply after the deadline was not applied, the scorecard labeled a partial task autonomous_complete, and `valid_until` was checked only at startup.

<a id="trục-3--entry-còn-phải-làm"></a>

## 3. Work the entry still performed

| Entry action | Trial | Category |
|---|---|---|
| Agreed the envelope and recorded SOL approval | 1–3 | Delegated decision |
| Prepared the sandbox, warmed up Gradle, and started the emulator | Before dispatch | Environment |
| Diagnosed problems from logs and fixed the runtime | 1–3 | Runtime |
| Replied retry or stop (the scorecard attributed 4/4 replies to `claude` and 0 to the user) | 1–3 | Decision on the user’s behalf |
| Dismissed the emulator’s ANR dialogs and used a read-only UI dump for diagnosis | 3 | Environment and diagnosis |
| Deliberately terminated the coordinator (fault injection) | 1, 3 | Testing |

The entry no longer had to specify the plan, recipe, owned files, tests, expected failing behavior, SDK, signer, or scenario. It no longer called `delivery resume`, restarted the coordinator, ran tests/build/E2E, or wrote the handover report. Remaining gaps included calibrating scenario selectors against the real UI before sealing the scenario. Runtime diagnosis and repair still required the entry. Concurrent sessions committing to one branch also changed the runtime during trials, recorded as `runtime_changed`.

Scorecard: `D:\OneCrewEvals\autopilot-20261012-v3\scorecard-trial*`.
