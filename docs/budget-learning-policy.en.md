<a id="ngân-sách-task-mới-và-bài-học-sau-thực-thi"></a>

# Budgets for new tasks and lessons after execution

On 10 October 2026 the user selected an initial budget of 100 calls over two hours, a review at 70%, and history-based advice for later tasks. These defaults provide neither a benchmark estimate nor a completion guarantee. BP01–BP04 followed proposal-driven development and preserved the grant of the Cloud Auth work already in progress.

<a id="chính-sách-đã-triển-khai"></a>

## The policies have been implemented.

- **BP01.** Without explicit limits, `job submit` defaults to 100 managed invocations and 7,200 seconds through the CLI, Python and MCP. Explicit parameters take precedence. Replaying the same key uses the saved grant, model and policy. Later defaults or newly observed history do not change the task. Older tasks without budget_policy keep the old policy.
- **BP02.** Seal policy version 2 in the submission payload. At a checkpoint with no active attempt, crossing 70% of **either** the call or time budget creates a REQ for review. It includes the snapshot, test passes and failures, outputs, stage and repair rounds, and the worker plan. For the default budget, the thresholds are 70 calls or 84 minutes. They measure budget consumed, not percent of work completed. Only older tasks retain the 20-call/10-minute policy. The hard deadline includes waiting. When the hard budget is exhausted, the gate blocks dispatch without offering an unfunded continuation.
- **BP02.** The REQ offers continue, pause or stop. Continue only sets the next warning at 70% of the remaining budget. It does not enlarge the grant, answer another approval or change the solution. Silence and deferral do not answer the request. Existing gates for repeated data, failed repair loops and solution changes still apply before 70%. An effort warning does not interrupt an active model call or build.
- **BP03.** Record the effective grant, model, observed usage, call count, tests, repair rounds and timing in the outcome. `wall_seconds` includes waiting from submission to checkpoint. `settled_attempt_seconds` measures reservation to settlement, including startup. Active compute and time per wait reason are unmeasured and remain null. Identical checkpoint results do not duplicate history. Each outcome generates a **proposed** retrospective linked to the outcome event and snapshot. It establishes neither root cause, an optimal model nor skill approval.
- **BP04.** `learning budget` considers at most 200 outcomes from the same project, retaining the latest per task. Require at least three tasks with exactly the same goal, mode, provider and model. All must be completed with verification passed or evidence_collected and no request for rework. Recommend the largest observed usage plus 50% headroom, with a floor of 20 calls and 10 minutes and a ceiling of 10,000 calls and eight hours. Missing data or a failure returns the 100-call/two-hour default with classification insufficient_history. This does not establish that environments matched or that a customer accepted the work. Advice does not change the job budget. The entry may set explicit limits after review.

New tasks store budget_advice so later reviewers can see why a limit was chosen. This policy does not use JEV to calculate budgets or call AI for each tool or status read. A job need not consume its entire grant. Split large tasks into milestones with verifiable outputs and one shared root budget. Do not create tasks to reset the cap. Propose a skill only when a recurring process meets the existing skills policy.

## CLI

```text
onecrew job submit --goal "Yêu cầu đã làm rõ" --key unique-key
onecrew job submit --goal "Yêu cầu đã làm rõ" --key another-key --max-calls 150 --max-seconds 10800
onecrew learning outcomes
onecrew learning lessons
onecrew learning budget --goal "Yêu cầu đã làm rõ" --mode audit --provider claude --model sonnet
```

The audit submission example illustrates budgeting. A job that writes source still requires solution approval and runtime authority under the entry contract. A managed-call cap does not impose a hard token cap on the underlying CLIs.
<a id="bỏ-deadline-cho-một-task-theo-yêu-cầu-người-dùng"></a>

# Removing one task’s deadline at the user’s request

`job remove-deadline TASK-ID --revision <budget-revision> --key <unique-key> --reference <câu yêu cầu thật>` removes the overall deadline for the specified enabled task. It neither resumes it nor increases or resets calls, changes scope or answers a request. It refuses terminal tasks, shared goals, pending requests and unsettled attempts. After checking the receipt, use `job resume TASK-ID` only if the user requested continuation.

The effective budget stores `time_unlimited=true` and `max_seconds=null`. A year-9999 timestamp is an internal compatibility sentinel for older gates. History retains the original grant and deadline. Elapsed-time warnings stop. Call-count warnings, the hard call cap, cancel/pause, scope, credential scanning, test/review and subprocess limits still apply. After a worker timeout, observed progress can continue through the existing checkpoint mechanism. Lack of progress cannot trigger unlimited retries. Only an explicit operator action selects this mode. Finite deadlines remain the default.
