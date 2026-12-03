<a id="kết-quả-eval-onecrew--12102026"></a>

# OneCrew evaluation results, 12 October 2026

OneCrew now has a reusable evaluation harness, a corpus of 10 previously encountered cases, and evidence for a before-and-after comparison. The current runtime passed all 10 cases in both runs. These **contract and workflow fixtures** measure behavior under test. The rate at which OneCrew completes real product work independently remains unknown.

<a id="đo-trướcsau-trên-cùng-harness"></a>

## Before-and-after results on the same harness

The evaluation pinned harness `d24cc52` and ran 20 probe tests across 10 cases, twice per case. Both sides used Python 3.13 on Windows with a 120-second timeout per probe. The oracle mocked the native commands required by the fixtures. The runs made no calls to a model, Flutter, ADB, or a real server.

| Measurement | Before | After | What the evidence supports |
|---|---:|---:|---|
| Runtime revisions `3c3de4a` → `4e8253f` | 6/10 cases, 12/20 case-trials | 10/10 cases, 20/20 case-trials | Four additional groups of end-to-end workflow contracts passed. The original six still passed. |
| Separate baseline immediately before each fix | 0/10 cases | 10/10 cases | Two historical defects were reproduced. Eight baselines lacked the required API. These figures cannot establish a release-to-release improvement rate. |
| Real product tasks completed without entry assistance | No comparable reference sample | No comparable reference sample | The available data establish neither an autonomy rate nor a causal effect. |

Both runs of each case produced the same result. Repeating the fixtures checks harness repeatability. It does not measure variation between model runs. Probe duration cannot establish task duration, model cost, or end-to-end speed.

See the [release comparison](release-comparison.en.md) and the [comparison against each case’s historical baseline](historical-comparison.en.md). The full results preserve digests, individual probes, commits, and diagnostics. [Release baseline](release-before.json) · [Historical baselines](historical-before.json) · [After](after.json)

<a id="case-nào-đã-chứng-minh-điều-gì"></a>

## What did each case establish?

| Case | Historical baseline evidence | Current result and limits |
|---|---|---|
| Backlog handover | Reproduced the exact `KeyError: 'backlog'` in `Workflow.outputs` | The outputs reader can now read owned-task state. |
| Missing cache | A missing `test_api` failed to raise `GateUnavailable` | The runtime stops before invoking the compiler and preserves the candidate. It does not automatically restore the cache. |
| Timeout checkpoint | The baseline lacked the checkpoint API | The fixture verifies resume with the same session and budget, and refusal to continue without progress. The provider and compiler are fixtures. |
| Metadata >2 MB | The baseline lacked the evidence and chunk APIs | The checks cover the round trip, hash, and source size limit. |
| Review >80k | The baseline lacked the paging module | The full diff and tests are retained, and altered evidence is rejected. Reviewer reasoning quality was not measured. |
| One-time Windows notification | The baseline lacked the desktop module | Deliveries are deduplicated by outcome. Replay used a mock launcher and opened no real window. |
| Parent checkpoint | The baseline lacked the parent module | The fixture covers preservation of verified nodes, invalidation, and side effects with an unknown outcome. |
| Parent handover | The baseline lacked the parent module | The parent ran the child → gates → report lifecycle using model, Flutter, and ADB fixtures. |
| Review gate | The baseline lacked the parent module | The gate blocks a conditional review or a review missing mandatory evidence. |
| APK/device gate | The baseline lacked the device module | Fixtures check APK identity, signer, ZIP structure, and the foreground application. |

The eight `capability_unavailable → passed` cases show that the new capability can run the current oracle. They do **not** show eight independent reproductions of the original product defects. The oracle includes tests used during development. The entire corpus is `known_case`, and has no held-out cases. Keep the original criteria and denominator after seeing the results.

<a id="đối-chiếu-bốn-task-thật"></a>

## Evidence from four real tasks

The ledger was inspected read-only. No tasks were resumed, notifications acknowledged, or tests rerun. The four tasks were selected because they came up in this discussion. They are not a representative sample of OneCrew work. The records include event sequence numbers, hashes, and gate details. [Full observations](observed.json) · [Summary](observed.en.md)

| Task | Recorded calls | Timeout checkpoints | Recorded assistance | What the ledger establishes |
|---|---:|---:|---|---|
| `TASK-8c1aa253…` | 2 | 0 | Unknown | Code, test, review, apply, and report recorded. No corresponding build, device, or Windows receipt. |
| `TASK-b9a0c151…` | 5 | 2 | Runtime repaired by the entry, 1 repair record | Code, test, review, apply, report, and a Windows receipt recorded. No build or device evidence in this task. |
| `TASK-726bd48f…` | 3 | 1 | Runtime repaired by the entry, 3 repair records. The entry checked the device and server. | Debug APK and Windows receipts exist. The device evidence belongs to the entry. |
| `TASK-1e6d37de…` | 3 | 1 | Unknown | Code, test, review, apply, report, and a Windows receipt recorded. No build or device evidence in this task. |

All four tasks have `phase=completed`. None has sufficient evidence under the rubric to certify that **OneCrew completed the entire product without entry assistance**. An evidence gap alone cannot establish that a task failed.

The `entry-runtime-repair` records do not reliably identify Codex or Claude as the actor. An absent note leaves assistance unknown. Older test receipts lack structured totals for tests and skips, so a report that says “passed” cannot establish that every criterion was met. This observation did not recheck artifacts or devices. A Windows `closed/shown` receipt does not establish that the user read the notification.

<a id="còn-cần-hỗ-trợ-và-cải-thiện-ở-đâu"></a>

## Where is further work needed?

1. **Environment.** The correct cache, SDK, and configuration versions still require preparation or approved recovery. The oracle currently establishes only that OneCrew preserves data and blocks correctly when prerequisites are missing.
2. **Runtime errors outside the recipe.** Earlier timeout, review, and snapshot incidents required entry intervention. The new runtime passes the related contract tests. A complete live run is still needed to establish whether those interventions are still necessary.
3. **Independent product tests.** Geometry and keyboard defects, as well as real sign-in, need checks independent of the worker’s report. “Review accepted” cannot be the sole criterion.
4. **Pinned E2E environment.** The workflow includes build and device nodes. A paired live pilot still needs a pinned baseline, signer, device serial, scenario, configuration, and an available device. No such pilot has run.
5. **Assistance log.** The new `eval assistance` command records the actor, category, and checkpoint when the entry intervenes. Parent observations aggregate child tasks and calls. This captures who did each step while the evidence is available.

The [evaluation guide](../../evals.en.md) gives the next acceptance steps and commands for Claude. Live held-out evaluation (EV07) remains blocked pending unseen tasks and authorized, pinned device dispatch for a comparable pair of runs. Do not restart the Cloud Auth task owned by another entry or use these results to approve lessons, skills, or routing automatically.

<a id="chất-lượng-của-chính-harness"></a>

## Checks on the harness

Two harness defects were found and fixed before the final measurement. One treated the Python Store alias as a PE file. The other caused profile and temporary-directory isolation to fall back to the home directory on long paths. The preliminary results in `D:\OneCrewEvals\2026-10-12` were excluded from the comparison above. The final run is in `D:\OneCrewEvals\2026-10-12-final`.

Grader tests cover corpus, harness, and environment mismatches, missing or duplicate cases, skips, expected failures, false passes, accidental runtime imports from the harness, timeouts, read-only ledger access, stale receipts, privacy projections, and assistance idempotency. The final suite recorded **120 tests passed, 0 skipped, in 39.662 seconds**. All six evidence JSON files passed their digest checks. Both comparisons were recomputed from raw results and matched exactly. The EV section of `docs/proposal-coverage.md` records the evidence commits.

Implementation commits were `fb14591` (EV01–EV05), `18888ab` (Python Store fingerprint), and `d24cc52` (isolation, probe grading, and assistance). No commits were pushed and no product tasks were changed.
