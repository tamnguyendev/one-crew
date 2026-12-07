<a id="sol5--bản-sửa-local-l1l15-để-claude-kiểm-lại-trước-phát-hành"></a>

# Sol5 local fixes L1–L15 for Claude to recheck before release

> **Correction 06/11:** The sentence “L1–L15 have been closed” is incorrect for the root engine after the final red verdict. Independent reviews have found that S5-1…S5-8 are still active. See [Sol6](SOL6-CODEX-HANDOFF.en.md).

Code: `8f53170cd846ade7bf599345ede196f780755561`, Version: `2.5.0.dev10+sol5.2`, Baseline: `40d7ba7` (Sol4.1). Package: `C:/OneCrewRuns-sol/final5c`. Wheel: SHA256 `0e0a1def6828f66a663cf4a23dbd994be07e08908ecf1f80c7ac6a3c6bbe9513`.

The local errors have been fixed within the range of reviews from L1 to L15. However, push/tag has not been completed yet. The actual runtime testing hasn’t been carried out yet. There’s also no independent review from Claude for Sol5. This is just a draft for reviewing the final diff. It doesn’t mean that the entire roadmap has been released yet.

<a id="các-thay-đổi-có-bằng-chứng"></a>

## Changes with evidence

| Item | Results/Next Steps | Evidence |
|---|---|---|
| L1 | The owner has carefully observed and verified that all the necessary evidence has been completed by the deadline. The verification process is not used to initiate additional worker/verifier. Snapshots. The number of available snapshots is still limited. The request for the tree change was rejected for the right reasons. | `test_sol5_review` L1 and the original probe `p_deadline.py`: Wait for exactly one full minute. The owner API/CLI/human has reached the temporary list. |
| L2 | The verification uses the context recorded by the verifier. The PATH/TERM/SHELL of the host terminal is not taken as the new execution context. Python/platform, config, input, and artifact are still checked. This re-verification/repetition for execution still compares with the current environment. | L2; `p_ownerenv.py`; Recursion binding and candidate reuse. The terminal host is modeled as a child process. It has not been processed in the actual terminal yet. |
| L3 | The final verdict is `engine diagnose`. There’s a need for repair. A new generation is generated. Verification is carried out. Then, there’s a handoff to CAS. The verdict is determined. The process continues until rechecking is completed. Only the nodes that are marked as needing repair after Q5 can be freed for repair purposes. | For L3 cases: The entire cycle was completed. The fake markers were rejected. The missing Q5 markers were retained. The corrections made to the hand were not recorded. The file was sent back to its original state for review. For D6 cases, repair/revise/recurrence was checked again. |
| L4 | The node is set to redirection to diagnose/repair. If there is a budget/permission issue, then the owner’s decision should be taken. It’s not allowed to call the “verify” function while it’s still in the process of being executed. | `p_f2.py failed_node/budgets`, test Q5, and operator. |
| L5 | The check that is currently in use is not being changed to verification_required. It’s better to reconcile first. The unknown ones need to be released for a valid reason. | `test_r14` Originally developed by Claude. It runs on wheels. |
| L6 | Command/doc/data green closes finding via existing recheck gate; cases that cannot close return specific command. Reviewer still needs individual recheck, cannot assume reviewer pass means all findings fixed. | AdapterClosure, `test_review_b2_e2e`; `finding_actions` in output. |
| L7 | The worker has completed the code, and it’s known that there is an exit code, stderr/process for receipt, cleanup, and directions for revision in the grant. The worker does not retry itself. | The original probe `p_f8b.py` (worker exit 7), including the subsequent runs after “revise”. |
| L8 | The deadline passed before the verify/handoff/final verdict was announced by the owner. Therefore, the enforcement of the decision is no longer valid. Once there is sufficient evidence, we will still wait for the final approval. | L1, operator budget guard, and probe deadline are indeed valid. |
| L9 | If the remaining calls aren’t sufficient for recovery, then there’s no point in trying to make any mistakes in the revision process. | TimeoutOperator Additional tests remaining_calls=0; Probe budgets. |
| L10 | The “Project Drift” or “Handoff” mechanism no longer aims at finding incorrect inputs. The root cause doesn’t have any internal plans related to `engine revise`. Q5 hasn’t been assigned any owners yet. | L1 drift, L3 CAS negative, `p_f2.py drift/no_internal_plan`, Q5 module. |
| L11 | It refuses to restore the receipt for reuse in another environment. However, it provides a way to reconcile the old environment with the new one, as well as to handle any retained data. The provenance of these data isn’t known. | Probe `p_f3.py crash_recover`: The environment is rejected. The old environment cannot be restored, and the verifier does not function anymore. |
| L12 | Crash after green verdict before closing finding: re-call verdict gate only reconciles closure and exports status, does not rerun verifier. | ClosureRecovery simulates crash point correctly, mock verifier forbids rerun. |
| L13 | When the root limit is the only limit, it’s not recommended to increase the snapshot limit in order to exceed the root limit. | SnapshotDiagnostic Uses a controlled clock; budget is reallocated to Sol4. |
| L14 | Update the expected state to the correct one. Fix the T2 fixture so that it reads the prior proof in the correct environment where the proof was created. Keep all assertions that are not published/run in conflicts/accepting false proofs. | Module management, authority, tracking, and R14 operate on the last wheel. T2 is specifically monitored on the last wheel. |
| L15 | The “Enforce preflight” message indicates that the mode has not been changed yet. The “Export” error message indicates that the mode has been recorded, but there is an issue with the export process. The system does not report any “plan changed” messages. | EnforcePreflightTests + original probe `p_f5.py`, both JSON/human, and the guard for the current iteration AI. |

L2 refers to the results that were obtained in a specified environment. It does not confirm that the results have been verified in another terminal. L3 reuses the “repair”, “dependency”, “ledger”, and CASv1/v2 functions. No new engines or tables are added. When the budget is completely exhausted, the repair function continues to function, without any automatic renewal or reset mechanisms.

<a id="kiểm-chứng-trên-artifact"></a>

## Verification on artifacts

- Last wheel: **70/70 test passed**, 0 skips, 675.123 seconds; `wheel-tests.json` / `wheel-tests.log`.
- The Ca T2 was tested individually on the same wheel: **1/1 was achieved**, without any repetitions in the set above; `wheel-t2.json` / `.log`. Total **71 tests**, 0 fail/error/skip..
- Smoke only rotates: **38/38 checked**, 51.095 seconds have passed. It’s now time to fix the issue. Then, check again and submit the results to the supervisor for approval.
- Original Claude probe: **37/37 output conditions met**, 6 scripts; `probe-assessment.json` logs and scripts in raw byte format within the evidence.
- Identifier: **145/145 payload** matches the archive snapshot and installation file. **5/5** The protection mechanism preserves the hash value.


`run_wheel_tests.py` All product modules that are included in the distribution are installed using the wheel package. Some helper fixtures from version v1 are not included in the archive along with the snapshot. They are listed separately. `wrong_origin` It must be empty. Smoke only uses the wheel package and local workers. In the tests, approve/accept refers only to temporary fixtures, not to the final results of the tests.

Probe Claude copied byte-for-byte to `evidence/claude-original`, run with new `RV2_LAB` and AI version marker in lab process so probe guard conditions are met; `probe-assessment.json` checks result content instead of treating exit 0 as pass. `p_f2.py` and `p_f3.py` use original case selector to run only relevant parts. Log source contains red entries due to fixture import/context-manager/newline; retain history, do not add to final wheel PASS count. Intermediate snapshot checks halted on non-PASS replacements; final wheel metrics stored separately in `wheel-tests.json`. Script `large_wheel.py` retained for rehearsal but not rerun in this round.

<a id="giới-hạn-và-phát-hành"></a>

## Limitations and releases

- It doesn’t run all the gates within the specified range. It hasn’t actually run model/provider at all. The actual Claude session hasn’t taken place either. There’s no actual desktop notification or benchmark results for MEP and 108,897 files. It’s impossible to determine any overall performance improvements from these local tests.
- This revision **has not been monitored by OneCrew during development**. The lab reports are merely product testing results, not evidence of dogfooding.
- No changes to the runtime SignSDK, hooks, registry, actual databases, or any other components Sol3/Sol4.. This driver does not override the runtime that is currently in use, unless there is a separate upgrade step involved.
- Do not rerun gate solely for adding reports. Code/version/wheel frozen per `identity-result.json`; subsequent commits only change documentation.
- Next step: Claude will review L1–L15 and delta `40d7ba7..8f53170` from this package itself. If there are no more local blocking errors, then use those results to make a decision regarding the release of the product. Do not open up the entire roadmap again, and do not ask him to review each of the minor changes individually.

<a id="prompt-để-claude-kiểm-lại"></a>

## A prompt for Claude to review again.

```text
It’s a standalone review of the Sol5 version, which has been modified in sections L1–L15. No re-examination was carried out from scratch. Read the contents of C:/OneCrewRuns-sol/final5c/HANDOVER.vi.md, verification.json, and probe-assessment.json. The snapshot is 8f53170cd846ade7bf599345ede196f780755561; the wheel is SHA2560e0a1def6828f66a663cf4a23dbd994be07e08908ecf1f80c7ac6a3c6bbe9513; the baseline is 40d7ba7. Read the wiki entry and the related information about Sol5. However, code/test/receipt is used as evidence.

Reusing the review for C:/OneCrewRuns-rv2/REVIEW-SOL4.vi.mdIt probes the origins and results of the new wheels. 40d7ba7..8f53170 It’s the scope of products. All product modules need to be loaded from the wheel. Priority is given to… L1/L2 Evaluation after the deadline and with different terminals; L3 verdict is red → Q5 repair → recheck → CAS Handoffs; markers that are fake/lose permissions/are not properly handled are still being rejected. L12 crashes before the closure occurs, and the verifier is not called again. The instructions from L4 to L15 have been tested through actual doors, and the verification has been completed.

It doesn’t run through all the gates. It doesn’t call the provider, which incurs costs. It doesn’t modify the runtime/hook/registry/something else at all. It really doesn’t do anything like that. push/tag. Do not consider the owner fixture as a solution. Do not expand the roadmap. Do not review each step of the process. Just give up. Closed/Partial/Open There are errors in the code. Only those errors that have actual consequences and effects can be considered valid. If there are no more local errors left, then it’s possible to move on to the next stage of development. There are no requirements for self-repairing the code during this review process.
```
