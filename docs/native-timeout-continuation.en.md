<a id="tiếp-tục-phiên-claude-sau-timeout--10102026"></a>

# Continuing a Claude session after a timeout, 10 October 2026

Requirements: 600 second native session must be able to continue work within the given task budget, keep test/review/handover and notifications. Applies to recipe `native_change.execution=workspace`; does not extend to audit, reviewer or other provider.

600 seconds is the slice of time of a call. Root budget, deadline, write permissions, solution revision, question and cancel remain valid. Deadline or quota is not considered a self-passing timeout.

Runtime handles receipt timeouts right during the runtime, or when a user resumes an old blocked task:

1. Confirm attempt settled and entire process tree stopped; no more attempts running.
2. Check session in stream, permissions, external scope files, compiler inputs, approvals, and budgets. Terminal result requires reconciliation; do not pay for another run when the final result is not processed.
3. Compare the hash file of the scope and test results with the previous baseline/checkpoint timeout. If there is no change or return to the checkpoint, the checkpoint is blocked and the proof is kept.
4. Save checkpoints, receipts and sessions; end pending attempts exactly once. Used counts, unobserved usage remains unknown.
5. Next pass `--resume` with session/workspace with the next prompt and new test command. Check that no one changed the file after the checkpoint. Test cap eight times per invocation; history of the last three tests keeps the same errors from repeating through invocations.
6. Worker completes patch and runs recipe by himself. Runtime still runs independent verification, review and apply; timeout checkpoints are not acceptance results. Reviewer must reject skip/empty mandatory tests.

This is the checkpoint of file/session/receipt, not restoring the execution pointer of a shell command being killed. Only permissioned recipe tests can be rerun; not extended to commands that work outside the workspace. CLI permissions do not replace OS sandboxes.

Testing: `tests/test_workspace_timeout.py` has 14 cases of serial/idempotency, resume session, budget, unfinished process, bad session, terminal result, question, deadline guard, external file scope, drift and no-progress/test repetition; simulates timeout → worker result → verification → review → apply. `tests/test_owned_handoff.py` checks outputs and receipt/ACK after apply. Fixture model/gate/host receipt is only proof of regression; not actual device testing or notification.

Practical test: continue `TASK-b9a0c151d7274e97b5515f8318ad44e2` in `ca-e2e-1010`, keep limit of 100 calls/7200 seconds and deadline 16:36:32 day 10/10 (Asia/Saigon). Used a timeout invocation. Fixed runtime after dispatch, so assisted must be noted; entry does not fix source product or run the test on behalf of the runner. Real result and delivery receipt must be verified after the runner is complete; do not consider successful restart as completed task.
