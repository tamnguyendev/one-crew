<a id="autonomy-đợt-2--bằng-chứng-12102026"></a>

# Autonomy round 2 — evidence from 12 October 2026

The goal was to fix the scorecard defect Codex found, recover from emulator hangs and selectors that failed to match Flutter UI elements, and run regression tests and before-and-after evaluations on the same harness and corpus. Each end-to-end trial used a pinned runtime, a task-level goal, and OneCrew-owned handover and notification. Runtime tests, live trials, and entry assistance are reported separately. Passing tests alone cannot establish live behavior. [Delivery autopilot design](../../delivery-autopilot.en.md)

<a id="commit-nhánh-claudedelivery-runtime-recovery-cục-bộ-chưa-push-cha-277033c"></a>

## Commits on local branch `claude/delivery-runtime-recovery` (parent `277033c`, not pushed)

| Commit | Change | How the need was identified |
|---|---|---|
| `9e97460` | Attribute decisions to the user, a relay, the entry, or an unknown actor. Check and recover devices within the grant (Wait, keyguard, emulator in the envelope). Record selector matching by tier, support `hint` and `assert_absent`, capture UI on a failed step, and bound scenario calibration. | Codex review and trial 3 |
| `218f010` | Four eval cases | |
| `a9a5020` | When System UI repeatedly hangs after boot, allow a bounded settling period before restarting the emulator. | Live emulator smoke test before the trial |
| `39cfc47` | case `boot-settle` | |
| `c113c10` | Treat a terminated app as crash evidence. Classify a Java crash as a product issue. For a native crash on an approved emulator, restart once. Attribute the decision correctly in the notification. | Trial 5 |
| `011ff53` | case `app-crash-evidence` | |
| `fe94a63` | When the production code is correct but the regression test fails to demonstrate the original bug, give the child task specific feedback and allow a **test-only fix**. Production must remain byte-for-byte identical. | Trial 6 |
| `f01e9ce` | Added the `red-only-repair` case (42 cases, 148 probes in the corpus). **Final runtime** used in trial 7. | |
| `87712a1` | Final harness. The `boot-settle` test reproduces the live smoke-test result and fails before `a9a5020`. Import `delivery_calibrate` lazily. The runtime remains at `f01e9ce`. | Historical eval |

<a id="trục-1--test-runtime"></a>

## 1. Runtime tests

- Full suite on `f01e9ce`: **857 tests, 856 passed**. One pre-existing error remained (`test_incremental` requires the Codex CLI).
- Added 35 tests in `tests/test_autonomy_round2.py`. The XML fixture comes from the trial app’s real UI dump, and the crash buffer uses an actual line from trial 5. Existing device fixtures gained responses for `pidof` and focus because the runtime now checks whether the app is alive. No assertion was changed in those fixtures. One existing scorecard expectation changed deliberately. Its “autonomous” fixture had used a reply from `codex` without identifying who decided, precisely the defect Codex found. It now uses the user’s own reply and adds `entry_decided`, `relayed`, and `unattributed` fixtures.
- **Evaluation with the same harness, `87712a1`, and two repetitions:**
  - Release comparison, from `277033c` to `87712a1` (runtime `f01e9ce`): **68/84 → 84/84**. No regressions.
    Before: 68 passed, 2 assertion_failed, 2 runtime_error, 12 capability_unavailable.
    Classification: 12 `capability_added` (new capabilities: live-ui-selectors, device-environment-recovery, boot-settle,
    scenario-calibration, app-crash-evidence, red-only-repair); 2 `recovered` decision-provenance; 2 `recovered`
    intervention-recording changed **solely because the test expectation was deliberately updated** (reply details now record `decided_by`). This was not a behavioral fix.
    `D:\OneCrewEvals\round2-20261012\compare.md`
  - Historical comparison against the commit immediately before each case’s fix, by probe:
    - `decision-provenance` on `277033c` (the Codex finding): **4 assertion failures**. The old scorecard awarded autonomous_complete for an entry decision, a relayed answer, and a decision with unknown
      provenance. The fourth probe tested the three new scorecard fixtures. One runtime_error occurred because the CLI lacked `--decided-by`.
      One guard passed both before and after (a reply from the user who made the decision).
    - `boot-settle` on `218f010`: **assertion failure**. The old runtime restarted the emulator while System UI was still settling.
    - `app-crash-evidence` on `39cfc47` (trial 5): **4 assertion failures**, 1 unavailable capability (`crash_summary`), and 1 runtime_error.
    - `red-only-repair` on `011ff53` (trial 6): **the main probe failed its assertion**, with 1 unavailable capability (`red_only`) and 2 runtime_error results.
    - `live-ui-selectors`, `device-environment-recovery`, and `scenario-calibration` on `277033c` returned capability_unavailable or runtime_error.
      These results show new capabilities. They do not establish reproduction of a behavioral defect.
    `D:\OneCrewEvals\round2-20261012\historical\`
- **Superseded runs were excluded from the totals.** The run on harness `218f010` stopped when the runtime changed. Harness `f01e9ce` completed (68/84 → 84/84), but the historical comparison showed that its `boot-settle` probe already passed before the fix. The weak probe was corrected in `87712a1`. Earlier results remain in `D:\OneCrewEvals\round2-20261012\superseded-*`.

<a id="trục-2--trial-thực-tế-sandbox-emulator-onecrew_cloudauth_freshemulator-5554-không-a54"></a>

## 2. Live sandbox trials on emulator `OneCrew_CloudAuth_Fresh` / `emulator-5554` (no A54)

Each trial used a fresh sandbox from the original, unfixed code. The envelope specified `device.required: true` and `device.emulator`. The budget was 40 calls, 2 hours, and 2 repair rounds. Each trial ran from a worktree pinned to one commit throughout. The scorecard records one runtime per trial.

| Trial | Runtime | Goal | Outcome | Calls | Elapsed time | Scorecard |
|---|---|---|---|---|---|---|
| 4 `TASK-5f843e4047db4d2298a8063c51cc6a28` | `39cfc47` | Port range 1–65535 (same goal as trials 1–3) | **Completed**, 3/3 acceptance criteria | 5 | 6 min 32 s | **complete + autonomous = autonomous_complete** |
| 5 `TASK-dc9d90b913cc40e290ccfe800c682362` | `39cfc47` | Server address (new goal) | Stopped at one environment question | 7 | 13.5 min to question | incomplete + assisted (entry_decision, assistance_recorded) |
| 6 `TASK-71ae16559f61457591163283bf30b256` | `011ff53` | Same as trial 5 | Stopped at one product question | 10 | 6 min to question | incomplete + assisted (entry_decision) |
| 7 `TASK-c37881073b1046cc94a0553ca936bbce` | `f01e9ce` | Same as trial 5 | **Completed**, 3/3 acceptance criteria | 5 | 20 min 44 s | **complete + autonomous = autonomous_complete** |

**Trial 4 (all steps from the ledger).** The planner took one round to produce an 11-step scenario using content descriptions, hints, and `assert_absent`. Child task change-1 completed. Regression passed 10/10 and six tests failed on the baseline for the expected behavioral reason. Review accepted the change. OneCrew built debug APK `d11061c6…`, audited the debug signature, package, and ZIP, booted and unlocked the emulator, installed the APK, and matched its hash. All 11 steps passed with `exact` selector matches. OneCrew cleaned up, shut down the emulator, completed handover, and recorded **one** Windows window as `shown`. Review missed a product defect: `int.tryParse` accepts `+80` and hexadecimal `0x50`.

**Trial 5.** The trial reached the real emulator UI. It booted, dismissed the keyguard five times, and selected Wait twice when System UI stopped responding. Step s7 failed because its selector required `focused:false` while the field still had focus. The UI capture redacted private values as `<private>`. **Model-driven calibration** removed `focused`. The validator accepted the change because only the failed step changed and exactly one node matched. On rerun with scenario revision 1, the app crashed on every launch (native SIGSEGV on Flutter’s raster thread). OneCrew misclassified the launcher gaining focus as “another window holds focus,” retried twice, and raised a question. Fixed in `c113c10`.

**Trial 6.** The production change was correct and 6/6 tests passed, but the failing baseline test did not expose the original behavior. It called the new `isValidHost` function and could not load on the original code. Two repair generations were refused with “No production fix in patch” because the correct repair changed only the test. OneCrew raised a question. Fixed in `fe94a63`.

**Trial 7.** Planning took one round. The tests showed the expected behavioral failure immediately (13/13 tests). Review accepted the change, followed by build and audit. On the first device attempt, OneCrew booted the emulator, handled the keyguard 13 times, and selected Wait 32 times during roughly 11 minutes of System UI hangs. It restarted the emulator once and passed s1, then `uiautomator` returned no UI tree. OneCrew classified this as transient, retried after 15 seconds, passed all 10 steps and cleanup, completed handover, and recorded one Windows window as `shown`. The entry was running the full suite concurrently (17:36–17:50), overloading the host. Neither `c113c10` nor `fe94a63` was exercised in trial 7: there was no crash or missing behavioral failure. Those fixes have test/eval coverage only. Selector calibration did run live in trial 5.

<a id="trục-3--entry-còn-làm"></a>

## 3. Work the entry still performed

| Entry action | Trial | Category |
|---|---|---|
| Drafted the SOL and envelope under delegated authority and recorded approval as `claude-entry-delegated`. The user had not personally read the revisions. | 4–7 | Delegated decision |
| Prepared a sandbox from the trial 3 app after `pub get`, restored `lib/` and `test/` to the original code, supplied private inputs, and enabled desktop notifications. | 4–7 | Pre-dispatch environment |
| Submitted the goal via `delivery submit`. | 4–7 | Handoff |
| Development smoke test: booted the emulator, installed the trial 3 APK, and ran the new `device()`. The trial 3 app remained installed. | Before trial 4 | Development |
| Replied `stop` with `--decided-by entry` to preserve the failed result. | 5, 6 | Entry decision (scored as assisted) |
| Ran read-only diagnostics (`dumpsys`, `logcat`) and tried one emulator restart. Logged via `eval assistance`. | 5 | Diagnostics |
| Ran the full test suite concurrently with the device stage. | 7 | Host load |
| Shut down the emulator that OneCrew left running (the passing trial was not the one that booted it) | After trial 7 | Environment cleanup |
| Fixed the runtime between trials. No trial changed runtime mid-run. | 5→6→7 | Runtime |

The entry no longer had to write a plan, recipe, test, or scenario for the task, start the emulator, dismiss ANR dialogs, fix a selector, call `resume`, restart the coordinator, run tests, build or perform E2E, write the handover, or open the notification window.

<a id="đính-chính-sau-codex-review-1210-review-trên-742a139"></a>

## Correction following Codex review on 12 October (reviewed at 742a139)

- The round 2 runtime did **not** support the claim that calibration preserved assertion strength. The validator required only that the old label be a substring of the new label. It still accepted removal of `checked` or a change to an `assert_absent` label (P1-1).
- Before install, input, or shutdown, the runtime did not verify that the emulator at the specified serial was the approved AVD (P1-2). On retry it lost ownership of the emulator it had booted, leaving it running. This P2 defect explains the entry’s manual shutdown after trial 7.
- These defects were fixed in round 3. Trials 4–7 ran on the **pre-fix runtime**. See `docs/eval-results/2026-10-12-autonomy-round3/REPORT.vi.md`.

<a id="kết-luận"></a>

## Conclusions

- OneCrew **completed the full workflow autonomously in 2 of 4 trials** in this round: planning, code change, tests demonstrating the baseline failure, review, APK, E2E on an emulator it booted, handover, and one Windows notification. Neither successful task raised a question or needed in-task entry intervention. Trial 4 used a familiar goal. Trial 7 used a new goal after two between-trial runtime fixes. Trials 5 and 6 failed and remain in the evidence.
- This small sample used one test app and one emulator. It cannot establish a general success rate. The entry still approved the envelope under delegation and prepared the sandbox.
- `TASK-5f472cdf04e34a6f99cd8ca703f1993b` has not been resumed. No A54 was used. Both valid device permission and a live deadline are required.

Scorecard: `D:\OneCrewEvals\round2-20261012\scorecard-trial-{4,5,6,7}`. Eval: `D:\OneCrewEvals\round2-20261012\`.
