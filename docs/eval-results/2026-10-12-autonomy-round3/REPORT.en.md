<a id="vòng-3--sửa-ba-phát-hiện-codex-review-đợt-2-12102026"></a>

# Round 3 — fixes for three findings from the second Codex review (12 October 2026)

Source: `D:\TamNT\Workspace\9.VMAgent\REVIEW-CODEX-ONECREW-ROUND2-742a139-2026-10-12.txt` (review on `742a139`). Branch `claude/delivery-runtime-recovery`, local commit, **not pushed, not tagged**.

| Commit | Content |
|---|---|
| `742a139` | Previously pushed and still awaiting Codex approval. Real-device mode added exact selector matching, redacted evidence and recovery within granted authority. |
| `b19b35e` | Fixed P1-1, P1-2 and P2, added regression coverage in `tests/test_codex_review_round2.py`, and corrected the documentation. |
| `67e2365` | Harness: 4 case eval (`calibration-equivalence`, `emulator-identity`, `emulator-ownership`, `device-exact-mode`), corpus 46/163 |

<a id="phát-hiện--sửa--bằng-chứng"></a>

## Findings, fixes and evidence

**P1-1. Calibration weakened assertions.** In `delivery_calibrate.equivalence()`, only the locator may change in an affected step, including the failed step, subsequent steps and cleanup. The expected label must remain verbatim, whether it moves between text, content-desc and hint, or appears intact inside a combined label. `class` and `resource-id` may change. Preserve `checked` in every step and `focused` in assertion steps. Never change `assert_absent` or retarget a selector that has no label. On `742a139`, both Codex examples returned `findings=[]`. After the fix, both were rejected (`condition checked='true' must stay exactly` and `an absence check is never recalibrated`).

**P1-2. The Android Virtual Device (AVD) was not verified.** Before any emulator mutation, `delivery_android.verify()` checks `adb emu avd name` and `boot_id`. This check runs in `prepare`, before a restart and before shutdown. If the AVD is wrong or its identity cannot be read, OneCrew returns a `permission` error without installing, sending input or shutting down the emulator. The Codex probe on `742a139` recorded `identity_queried=false, kill_sent=true, passed=true`. After the fix it recorded `identity_queried=true, kill_sent=false, install_sent=false, input_sent=false` and the error “is AVD OtherUserAVD, not the approved AVD ApprovedTrial”.

**P2. Ownership was lost across retries.** When OneCrew boots an emulator it saves the AVD and `boot_id` in the task directory as `emulator-<serial>.json`. The record survives retries and coordinator restarts. Only a matching instance (`owned`) may be restarted or shut down. A user-started or replacement instance is `borrowed`, even if the AVD name matches. The receipt records `environment.emulator_cleanup` separately. A cleanup failure is reported as a handover gap.

<a id="kiểm-thử"></a>

## Testing

- On `742a139` in a temporary worktree, 8 of the 10 regression tests in `tests/test_codex_review_round2.py` failed by assertion. Four covered P1-1 (dropping checked, changing assert_absent, later steps and cleanup, and a locator without a label), three covered P1-2 and one covered P2. One test errored because `emulator_cleanup` did not yet exist. The guard for a valid label move passed on both versions. All 10 passed after the fix.
- Existing tests were updated without removing assertions. Restart after a crash now requires an emulator instance booted by OneCrew. A new `borrowed` variant verifies that a borrowed instance is left running. The calibration example uses a labeled selector because a selector containing only `resource-id` is now rejected.
- Full suite on `b19b35e`: **877 of 878 tests passed**. The one pre-existing error was in `test_incremental`, which requires the Codex CLI.
- **Eval with the same harness (`67e2365`), two repetitions:**
  - Release comparison, `742a139` → `b19b35e`: **86/92 → 92/92**, with no regressions. The baseline recorded 86 passes, four assertion failures and two runtime errors.
    The six `recovered` runs cover exactly three review cases: calibration-equivalence and emulator-identity had failed by assertion, and emulator-ownership
    had reported a runtime error because the new field was absent. See `D:\OneCrewEvals\round3-20261012\compare.md`.
  - Historical comparison: use `742a139` for the review cases and `62925f2` for `device-exact-mode`. Calibration-equivalence had four assertion failures and one passing guard.
    Emulator-identity had three assertion failures. Emulator-ownership had one assertion failure and one runtime error. Device-exact-mode returned capability_unavailable
    because that capability was introduced in `742a139`. See `D:\OneCrewEvals\round3-20261012\historical\`.

<a id="phạm-vi-chưa-kiểm-chứng"></a>

## What remains unverified

- No new live trial was run. Trials 4–7 ran on the runtime **before the fixes**.
- The only live check used the `OneCrew_CloudAuth_Fresh` sandbox emulator. It verified the command output format: `adb emu avd name` returned the AVD name followed by an `OK` line with carriage returns, and `boot_id` returned a UUID. Both `parse_avd_name` and `parse_boot_id` parsed the output correctly. No OneCrew device stage ran in this check, and it did not use an A54.
- Codex had not approved `742a139` (real-device mode), and the change had not run on A54/HIS. Passing tests and mocks do not establish live A54/HIS success.
- `release/1.0.0` (`5625c41`) contains neither `742a139` nor `b19b35e`. Its release note still incorrectly claims that calibration “does not weaken assertions.”
- `TASK-5f472cdf04e34a6f99cd8ca703f1993b` was not resumed. No A54 was used, and the sealed plan was neither extended nor modified.
