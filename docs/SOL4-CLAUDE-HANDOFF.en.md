<a id="bàn-giao-sửa-f1f11--sol4-05112026"></a>

# Handover fix F1–F11 — Sol4, 05/11/2026

Scope: Fixing errors in Claude’s reviews for Sol3. Reusing the existing engines, ledgers, finding/recheck, snapshots, notifications, and learning mechanisms. No additional features are added to the roadmap. No full gate implementation is carried out. No actual runtime installation is done. No pushing/tagsging or submission of results is performed. This is a version that can be reviewed by Claude again.

## Snapshot

- Code: `40d7ba7e5d431bb7f2b65c5175daca3f5746d6ad`, branch `sol/close-existing-workflow`, checkout `C:/OneCrewRuns-sol/wf`.
- Wheel: `2.5.0.dev10+sol4.1`, SHA256 `03293bd8a6149dc6fcb2674b9f58594ca04a59836ee4d9d95eebd49008c3e1e8`.
- Package: `C:/OneCrewRuns-sol/final4b`. Source zip file along with the commit record; see `identity-result.json`, `verification.json`, `SHA256SUMS`.
- `final3` and lab Claude `C:/OneCrewRuns-rv` remain unchanged. `evidence/claude-original` is a copy of the original source review/probe. It isn’t a command that can be executed in Sol4.

<a id="đối-chiếu-finding"></a>

## Finding comparison

| Finding | Behavior after fix | Negative control/check on wheel |
|---|---|---|
| F1 | The command fails to find `check_failure`. The corrections are correct, and they are still valid as long as they remain in `close_from_recheck`. The reviewer cannot close the finding process by itself; it cannot be verified by itself either. | `test_sol_command_findings`: The red receipts were not properly sealed. The green receipts, after being corrected, were sealed correctly. This allowed for the acceptance of the items listed in the temporary records. There were no infrastructure-related errors that could be attributed to any bugs. |
| F2 | The engine, digest, and tracking use the same steps for the next stage: checking nodes → handoff → determining the verdict → the owner confirms the results. If there are still rights that need to be applied, that’s also taken into consideration. | `test_sol4_operator_flow`: C7 has reached its limit. There is no grant available anymore. The budget has been exhausted. The guidance information isn’t recorded in the system at all. |
| F3 | Reuse the proof candidate that is valid on request/tree/config/env. Perform the current handoff. The verdict is based on the original proof. There is no need to call the verifier again, nor is there any need to re-evaluate the budget or time involved. The receipt reviewer keeps track of the number of calls made with the original proof. new_calls/event equals 0. The integrity is still maintained. | `test_sol4_verification`: Command and doc/data reach the solution. The environment needs to be changed again. Verify the receipt after publication. `R02OldPass`: Failures prevent the old pass from being used anymore. |
| F4 | If there are errors in the snapshot, and the verifier has not yet been executed, then the claim should be set to `not_dispatched`. This allows for retrying the process. The results are still unknown at this point. | Both F4s have multiple milestones that are related to the part that has already been received. There is no overlap between these milestones. |
| F5 | The plan was followed before making the changes. The error in the export process occurs after changing the mode. It’s clearly stated in the description, not “not yet recorded”. | C15 JSON/human – The plan does not exist/is not approved yet. There are errors in the export process, and there’s also a problem with the guard session AI. |
| F6 | The snapshot entrypoint uses a limited budget that has been configured. The root deadline remains limited. The time taken to execute the verifier is not counted towards the snapshot duration. Command/reviewer/adapter manages the timing of the execution process. | The default Ca F6 budget/incorrect values result in longer snapshot durations compared to cap verifier. There are also limitations regarding root, pipe, and view operations. Non-snapshot Git still has its own set of limitations regarding steps. |
| F7 | The projections used during a single recording share the same observation. The subsequent operations involve further splitting of data. There is no long-term caching, and the size of the data is not reduced to `owned`. | Ca F7 allows for a maximum of 3 updates to the update-index function for normal verdicts. Previously, this limit was 5. The dependencies that are not owned by any component are now recognized. The Fixture 5,002 file is handled separately. |
| F8 | There are reasons for the timeout. The “receipt” stops the process, and the direction of the revision is determined based on the budget or the decision regarding the owner when the budget expires. The “notice” is sent through the old outbox, without repetition, and is suppressed after the revision is completed. | The C14 process is actually happening in the lab. The diagnosis is CLI; notice/outbox. It doesn’t retry automatically. The desktop currently shows that the process isn’t yet completed. |
| F9 | `reuse-existing` refused to proceed with plan stopped/terminal. They didn’t pretend to continue with the plan and achieve success. | Ca F9 stops when the budget for updates is reached. No new events are triggered. |
| F10 | The error message that appears before starting the run is not a valid request. It doesn’t even make it to the next step of processing. | Ca F10: Identity, called once; 0 command; 0 run_started. |
| F11 | correction: The error “Get-FileHash” refers to the environment PSModulePath during the test phase. It isn’t because the machine lacks commands. | The old test owner-wrapper is red in color. The actual wrapper is green. Windows PowerShell is running, with the system module path included in the process lab settings. No changes were made to the overall system configuration. |

The new cases are based on C1/C2/C3/C7/C8/C11/C13/C14/C15 in the Claude probe. Not all of them are considered “red” on Sol3: F10 was originally just a code reading process; the negative results were added later. Logs of both the “red” cases due to the fixture issues and those where corrections were made are kept. These cases are not counted as PASS. The old checkview method, which used an implicit timeout mechanism, has been replaced with a limited configuration based on F6. The timeout mechanism is still used.

<a id="kiểm-chứng"></a>

## Verification

- Last wheel: **22/22 test passed**, 0 skips, 647.236 seconds; `wheel-tests.json` and `.log`.
- The smoke is independent: **38 checks passed**, 124.164 seconds; it has completed the entire managed sequence in the temporary queue. The number of walks in the verdict root is 4.
- Fixture **5002 file**: It’s successful. The dependencies that are not owned by the current owner are replaced with old evidence. The number of actual verifiers has been counted using markers. Time taken: {"admission_seconds": 49.993, “first_verdict_seconds”: 61.293, “changed_dependency_verdict_seconds”: 70.019}.
- Identifiers: 145 payload files match the Git archive. wheel/venv is the correct version. There are 4 protection points that keep the hash values unchanged.
- The regression source t08a/t08b along with the cases adapter/F1: and 9/9; the source operator is 6/6. These values are not added to the total number of test wheels.
- The intermediate package `final4` does not include any reviews. There is a lack of information regarding the reuse of reviewers. This issue has been addressed and resolved in final4b. The intermediate snapshots have been checked and recorded separately in verification.json.

The tests are loaded from the wheel that contains all the modules distributed from the venv of the package. Some old fixtures require modules that aren’t included in the wheel. These modules are read from the source zip file along with the snapshots. `wheel-tests.json` lists these helper modules separately, and it’s checked that none of the deployed product modules have been replaced with the source code. Smoke only uses the wheel and local processes. It goes through the process of failing, then fixing, then learning, then continuing with the nodes, then handoff, then evaluation, and finally evaluating the **fixture**. It doesn’t evaluate your own results.

<a id="giới-hạn-trung-thực"></a>

## The limits of honesty

- There is no real live provider/Claude. No plugins are installed, and neither are any hooks or runtime settings SignSDK.
- The development of this version of the software has not been monitored by OneCrew. The logs within the package are merely examples of product testing; they cannot be considered as evidence of dogfooding.
- The large fixture contains 5,002 files. It isn’t a repo; it’s just MEP 108.897 untracked files. The speed performance hasn’t been tested yet on MEP. I’ve kept all the dependency identities intact. I haven’t removed any files from the owned directory in order to speed up the testing process.
- The reduction in the number of evaluations does not necessarily mean a decrease in wall time. The number of evaluations per fixture at the end of the process is 61,293 seconds (verifier: 0,22 seconds). In other conditions, the time taken for the Sol3 fixture is 25,477 seconds. This is not a benchmark that measures performance under load conditions. The overhead associated with snapshots is still significant, so it cannot be claimed that there has been an overall increase in performance.
- It isn’t possible to run all gates according to the instructions. This is a regression check based on the influence and the agreed-upon terms for review. No announcement has been made regarding the release or approval of this process.
- Correction: `final3/verification.json`“Windows Host” PowerShell cannot resolve Get-FileHashIt’s not necessary to explain the reasons for this. It’s better to keep the old package unchanged. Instead, use F11 as the conclusion here.

## Prompt giao Claude

```text
Review the independent versions of F1–F11 in Sol4. Read C:/OneCrewRuns-sol/final4b/HANDOVER.vi.md and verification.json first. Consider the baseline version of Sol3 e6d58bb, the code for Sol4 40d7ba7, and the wheel-related parts SHA256 03293bd8a6149dc6fcb2674b9f58594ca04a59836ee4d9d95eebd49008c3e1e8.

Read the wiki entry for OneCrew, and also refer to the category Sol4 that is related to CURRENT. Verify the snapshot information. Do not consider the wiki as a substitute for code/test or its rights.

Compare each F1–F11 with the original review/probe in C:/OneCrewRuns-rv, and also with the copy evidence/claude-original.. Reuse test/probe. Do not reconstruct the entire process again. Check the last step in the lab using git diff e6d58bb..40d7ba7 to narrow down the scope of the problem. Do not run the entire process; do not use a paid provider. Do not modify final3/final4. Use the actual runtime, hooks, registry, or tables. There’s no need to check each step of the process within this scope.

Priorities: Reuse of receipts still blocks the processing of old/other proofs environment/newer. It doesn’t self-deny after publication. The command finding is correct after rechecking. F2 goes through completely handoff/verdict/owner. Timeout occurs before sending out other messages; unknown at what point snapshot/cap/root. The notifications don’t overlap. Enforcements don’t report any errors in the parts that have been marked. Check both doc/data and the lessons that are currently available. Don’t consider fixture/provider as a real session or verification process.

Pay the F1–F11 forms Closed/Partial/Open With the file, line, scenario, and results… The errors are only mentioned if there is evidence and impact within the scope of the issue. If there are no more local errors, then it’s possible to try the approach within the actual limits. Only reviews are done; no code is corrected, nor is the runtime improved. The roadmap isn’t expanded.
```
