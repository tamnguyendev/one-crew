<a id="đánh-giá-onecrew-bằng-bằng-chứng"></a>

# Evaluating OneCrew with execution evidence

> Historical checkout workflow or design. See the [installed v2 architecture](README.en.md#current-architecture) and the [development roadmap](README.en.md#development-roadmap) for current status.

The `eval` commands measure behavior independently. They do not modify tasks, answer requests, increase budgets, switch models, start workers, install APKs or redisplay notifications. They run without a scheduler.

<a id="hai-lớp-đo"></a>

## Two ways to measure behavior

1. **Runtime replay.** Each case in `onecrew/eval_corpus.py` records a previously observed problem, the commit before the fix, the expected behavior (the oracle) and the limits of the test. Git archives provide independent copies. The same committed harness runs against both revisions, with fixtures standing in for the provider, Flutter and ADB. Some cases specifically require the runtime to stop when a cache is missing or the outcome of a side effect is uncertain. Passing such a test demonstrates that the runtime stopped correctly. Cache repair and product completion would need separate evidence.
2. **Task observation.** The observer reads real checkpoints, outcomes, entry evidence and Windows receipts. It uses structured fields. A model writing “pass” in a report is insufficient. A `recorded_pass` is a historical ledger entry. A test receipt can cover multiple cases, and a missing skip count is recorded as unknown. Device checks performed by the entry are marked `entry_evidence_only`. Neither `assistance=unknown` nor `assistance=none` proves that a task ran unassisted.

The current corpus consists of `known_case` examples. It can measure the runtime's behavior on these examples. Measuring end-to-end product autonomy requires held-out tasks. A `product_autonomy_rate` of `null` means the rate has not been measured.

<a id="chạy-trướcsau"></a>

## Comparing two revisions

Run the commands from the OneCrew repository. Choose a harness commit containing `eval_probe.py` and use that same commit for both runs. Save the outputs on a drive with sufficient free space.

```powershell
python -m onecrew eval cases
# Pin a harness commit, for example the hash returned by git rev-parse HEAD.
python -m onecrew eval replay --ref historical --harness-ref <HARNESS_SHA> --repeat 2 --output D:\OneCrewEvals
python -m onecrew eval replay --ref <AFTER_SHA> --harness-ref <HARNESS_SHA> --repeat 2 --output D:\OneCrewEvals
python -m onecrew eval compare --before <BEFORE_RESULT.json> --after <AFTER_RESULT.json> --output D:\OneCrewEvals\comparison.json
```

With `historical`, each case uses its own baseline immediately before its fix. This measures individual capabilities. To compare releases, use one common baseline commit for every case. Both runs must use the same corpus, harness, Python version, operating system, timeout, case list and repeat count. Repeat `--case <id>` to select cases. Include failures and compare identical sets.

Results include each probe, status and diagnostic, the commit, corpus/harness/grader hashes, the environment and partial checkpoints. A digest detects corruption in the JSON. Anyone able to edit the entire file can also replace the digest. The comparator checks consistency and rejects partial results, missing or duplicate cases, false passes and changed revisions or oracles. `--ref` reads committed content. The runs preserve the working tree, index and live task ledger.

| Status | Meaning |
|---|---|
| `passed` | All assertions ran without skips or errors. |
| `assertion_failed` / `runtime_error` | The probe loaded. Inspect the diagnostic to distinguish a setup problem, an assertion failure and a runtime error. |
| `capability_unavailable` | The baseline could not load the API or module. The behavioral defect has yet to be reproduced. |
| `skipped` | The behavior was not tested. |
| `timed_out` | The probe reached its deadline and its process tree was stopped. |
| `harness_error` | The oracle or runner failed. The result cannot establish a runtime improvement. |

A `recovered` case changed from an error or failure to a pass. Inspect the logs to establish the cause. `capability_added` identifies a newly available API or capability. `regressed` includes a former pass that now skips. Replays make zero model calls. Their timings measure the probes. The harness runs reviewed selectors from the corpus and accepts no shell commands from external cases. Archived code and tests must be trusted local code.

<a id="quan-sát-các-task-thật"></a>

## Observing real tasks

```powershell
python -m onecrew --state-root C:\path\to\OneCrew eval observe --task TASK-<FULL_ID> --task TASK-<OTHER_FULL_ID> --output D:\OneCrewEvals\observed.json
```

A read-only SQLite transaction fixes one event sequence for the entire sample. Selected fields include task and project IDs, event sequences and hashes, phases, calls, timeout checkpoints, repairs, gates and assistance. The export excludes raw reports, prompts, configuration, passwords and logs. It retains entry evidence recorded after a checkpoint. When the snapshot or phase changes, an old terminal outcome cannot supply the current call count. Windows receipts must match the current episode. A `shown` receipt records that the window appeared. Whether the user read it remains unknown. The command refuses to overwrite an existing output file.

Record an intervention on the affected task as soon as the entry does work on its behalf or repairs its environment or runtime. A parent aggregates its children's assistance and shared calls.

```powershell
python -m onecrew --project D:\path\to\task-project --state-root C:\path\to\OneCrew eval assistance --task TASK-<FULL_ID> --key repair-cache-1 --actor codex --category environment --reason "Restored the approved cache; no product source changed."
```

The operator's record is tied to a checkpoint. It neither independently verifies the action nor grants authority to execute or resume. Keys are idempotent. Reusing a key with different content fails. The free-form reason is excluded from `observe` exports. A missing note leaves the amount of assistance unknown.

<a id="scorecard-ba-trục-autopilot-12102026"></a>

## Three-part autopilot scorecard, 12 October 2026

```powershell
python -m onecrew --state-root C:\path\to\OneCrew eval scorecard --task TASK-<ID> --replay-compare D:\OneCrewEvals\comparison.json --output D:\OneCrewEvals\scorecard
```

The scorecard reports three separate measures.

1. `runtime_tests` comes solely from the comparison file and measures the known fixture cases.
2. `task_completion` records the phase, acceptance criteria, gates, missing or `not_run` checks and the outcome class. Classes are `autonomous_complete`, `assisted_complete`, `correct_block`, `incomplete` and `unknown`. For autonomous completion, OneCrew must have produced the plan and completed the task without entry intervention or a runtime change.
3. `entry_dependencies` covers `control.intervention` events by actor and command, `eval assistance`, plan provenance, runtime changes, who restarted the coordinator and decision provenance in `decisions_by_source`.

Completion and assistance receive separate scores. Only `complete` combined with `autonomous` yields `autonomous_complete`. In the second round of the 12 October Codex review, the answer source has the following meanings.

| Source | Who decided | Effect on assistance |
|---|---|---|
| `user` | The user answered directly as actor `user`. | No assistance is attributed for the answer. |
| `relayed` | The entry relayed the user's decision with `--decided-by user`. Cite the original message in `--reference`. | Assisted. |
| `entry` | The entry decided under delegated authority using `--decided-by entry`. | Assisted. |
| `unknown` | An older record or unidentified sender prevents attribution. | Unknown unless other evidence establishes assistance. |

CLI and MCP interventions are recorded automatically using `ONECREW_ACTOR`. The runtime records its code hash in `runner.started`. Corpus v3 added two Codex review defects that failed assertions on `356fb82`, plus autopilot cases. If a probe imports an unavailable module at module level, the result is `capability_unavailable`. The behavioral test did not run.

<a id="mở-rộng-năng-lực-bằng-eval"></a>

## Expanding capability through evaluation

For each runtime, recipe or skill change, pin both revisions, run the corpus and inspect diagnostics for regressions and gaps before considering adoption. Evaluations cannot automatically approve or inject a lesson or skill. When adding a case, increment the corpus version or retain its new hash. Rerun both baseline and candidate with the new harness so both use the same rubric.

Measuring **unassisted completion** requires a separate acceptance run with the following conditions.

- Select a task held out from development. Seal its baseline, source, test oracle and environment. Identify known and held-out cases separately and prevent the worker from editing the oracle.
- Match the model, grants, call budget, deadline and prepared cache between runs. Repeat the trial to measure variation.
- The OneCrew parent executes every gate. The entry observes. If it intervenes, record the actor, reason, checkpoints before and after, changed commits or configuration and calls consumed. Retain failures and spent budget. Record preparation performed before dispatch separately.
- Use independent tests and assertions with skip counts. Bind the APK hash, signer and source to the run. Pin the serial, scenario and configuration of an available device. Verify the server and account are in scope.
- Score technical completion, product acceptance, known or unknown assistance, recovery, false acceptance, calls and time, the report and the Windows receipt separately.
- Keep any task already managed by Claude under that owner. Previous activity does not authorize device access for this run.

At the time of this report, no suitable paired live pilot on held-out tasks had been run. EV07 remained blocked. The first report can establish only what the replay and ledger demonstrate.
