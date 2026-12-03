<a id="eval-onecrew--phạm-vi-được-người-dùng-giao-12102026"></a>

# Eval OneCrew — scope assigned by user on 12/10/2026

The user authorized implementation of the evaluation approach discussed on 12 October: replay previously encountered cases, compare independent completion before and after the changes, and identify where Codex assistance was still needed. The grant covers the harness, local replay and reading evidence for the assigned tasks. It does not authorize restarting product tasks, installing software on a phone or using a server assigned to another entry.

<a id="hợp-đồng"></a>

## Evaluation contract

- **EV01.** Version a corpus drawn from actual failures involving backlog handover, timeouts and checkpoints, metadata over 2 MB, reviews over 80k, missing caches, one-time notifications, aggregate workflows and APK/device gates. For each case record its source commit or task, criteria, measurement level, baseline and required assistance.
- **EV02.** Run the same frozen harness against immutable Git revisions in separate workspaces, with process timeouts and logs. Leave the real checkout and tasks untouched. Use no real model or ADB calls. Report missing imports, skips, harness errors and timeouts separately. None counts as a pass.
- **EV03.** Compare runs only when the corpus, harness, environment, cases and repetition count match. Historical mode uses the revision immediately before each fix. Release mode uses one shared baseline. Historical replay cannot measure improvement between two releases. Harness duration does not measure model latency, and a small regression suite cannot establish product autonomy.
- **EV04.** For the specified tasks, read a transactionally consistent ledger snapshot, deduplicate checkpoints and outcomes, and retain hashes, sequence numbers and limitations. Never infer passes from free-text reports. Count calls, timeout checkpoints, repairs, recorded gates and assistance. Unknown assistance stays unknown. Observation is read-only: no starts, acknowledgments, resumes, migrations or budget changes. Do not export credentials or raw prompts.
- **EV05.** Produce machine-readable and Markdown reports of before/after results, regressions, gaps and where assistance is needed. Skill or routing changes remain proposals. Test the grader against false passes, denominator changes, mismatched revisions, corpora and environments, and missing data.
- **EV06.** Benchmark the actual runtime on the historical cases and observe at least the identified Cloud Auth tasks. Publish results locally and provide a CLI and instructions for other entries.
- **EV07.** Measure product autonomy on unseen tasks and a live solution → APK → A54/server workflow. A development case cannot serve as held-out evidence, and fixtures cannot stand in for a real model or device here. At the time of the plan, there was no sealed held-out set or authorized, available device for matched runs. EV07 remains blocked. Generalization has not been measured.

<a id="vòng-thực-hiện"></a>

## Execution sequence

1. EV01–EV05: implement the harness, reader, scoring rubric and unit/integration checks in a separate commit.
2. EV06: replay both sides, read the actual ledger, compare evidence and write the report. Fix harness errors if found, rerun affected pairs and commit the report.
3. Keep EV07 separate. Prepare live acceptance instructions and report only actual measurements.

Preserve the user’s uncommitted historical artifacts. Harness tests do not add to the benchmark case count. An eval result does not automatically become an approved lesson or skill.
