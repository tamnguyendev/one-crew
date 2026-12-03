<a id="bàn-giao-development-cho-claude--24102026"></a>

# Development handover to Claude, 24 October 2026

The owner has asked Codex to stop and hand over to Claude. Codex stopped development; this file only records the status for takeover. There is no acceptance or certification of completion of the entire program.

<a id="điểm-tiếp-quản-bắt-buộc"></a>

## Required Takeover Points

- Worktree: `D:\TamNT\Workspace\11.OneCrew\wf-codex`.
- Branch: `codex/wf-development`.
- HEAD: `f2cc7f4486332cf0194a32b31326cc4353d258bb`.
- Previous development: `d3120c6`; committed checkpoints: `1b4f4c6`, `d473cd2`, `f2cc7f4`.
- **There are many uncommitted tracked and untracked changes after HEAD.** They are the latest implementation. No reset/clean, don't just get HEAD and then discard these files. Read `git status --short` and diff before doing this.
- Worktree/the real workbook and Claude's work elsewhere have not been modified, approved, validated or restarted by this development session.

<a id="phạm-vi-đã-giao"></a>

## Delivered Scope

Continue development of the entire locked feature WF; do not stop at MVP and do not reopen the roadmap debate. Source original range: `D:\TamNT\Workspace\11.OneCrew\outputs\onecrew-as-qc\workflow-chung\00` to `06`; the original byte of 04/05 is in `docs/wf/sources/`.

Use `docs/proposal-coverage.md` to read proofs of checkpoints 1–3. `docs/wf/FEATURE-SCOPE.md` and `status.json` are also early snapshots, not fully reflecting the new implementation. Cycle 4 has not been updated to proposal-coverage; the state below adds it.

Reuse v1: Control, budget, dependency/ready_batch, provider/process, snapshot/Git/CAS apply, finding, progress/recovery, context/outcome/learning, notification/outbox. Do not create separate workflows for each task or store/scheduler replace when the existing core meets.

Autonomously decide on task division, bug fixes, replanning, and writing/running tests and integration within the granted development scope without seeking approval for each item. Do not autonomously expand acceptance criteria, authority, or budget. Do not push/tag/deploy, change real providers, call paid models for certification, record approve/accept on the real ledger, or restart real jobs. For real blockers outside scope, preserve evidence, continue the independent portion, and report at the end.

<a id="phân-workflowmodel"></a>

## Workflow/model analysis

In turn Codex: Sol executes module/test; Astra checks for invariants across modules, compatibility, checkers and estimates; parent integration and installation checks. No deepest model is needed for all operations. Claude should parse similarly according to the actual capabilities of the environment; pin model/provider for each task and reviewer independent of the author.

Runtime is already `executor={role:worker,provider,model}` by node; reviewer has its own configuration in milestone, survey has provider/model explicit. Test providers are fixtures, **do not prove provider/model is working properly**. Do not manually change model when provider fails. R08 uses up to two slots of core v1; this is not a scheduler that adjusts itself CPU/RAM of the program RR.

<a id="phần-mới-chưa-commit"></a>

## Uncommitted new sections

| Team | Main files | Status / Evidence Available |
|---|---|---|
| Finding and branching errors | `v2/finding_scope.py`, `engine.py`, `internal_plan.py`, `active_plan.py`, `hook_cli.py`, `findings.py`, `review_dispatch.py` | Finding holds writer/reader/dependent and integration; hook blocks related branch writes. Known failed verification does not allow dependency to be produced only. Legacy hook 27 hits; scoped/engine 14 hits; two failed-dependency counter-complications hit. |
| Parallel / Independent Correction | `engine.py`, `engine_cli.py`, `internal_plan.py`, `repair_tasks.py` | Batch usage ready_batch/Control v1: Individual capabilities. It has been corrected that re-planning a branch results in the loss of the results of the other branches. valid_internal_revisions The results for the late nodes remain unchanged. A closure error that goes from the input integration to the independent producer has been tested. KN It’s necessary to detect and correct errors using directed dependencies. It’s also important to check the final checkpoint of the agent. |
| Managed process | `v2/managed_executor.py`, `managed_cli.py`, `host_status_core.py`, `host.py` | Pause only ACK after safe point with Supervisor receipt; stop check tree_stopped; candidate saved is reused without calling worker again. 8 managed + 2 host ca reached (14.746s); v1 host 24 before/24 after reached. Read-only status does not create a log. |
| Learning from a node | `v2/incidents.py`, `lessons.py`, hook in `engine.py` | When an actual command fails, is repaired and then passes, the system automatically records a project episode, incident and lesson. It needs neither a synthetic finding nor owner feedback. One installed-build case passed in 26.582 s. The source and preservation cases also passed. Promotion to a general rule is a separate decision. |
| Candidate adapter | `common_verification.py`, `git_candidate_core.py` | Command/doc/data/ops use native verifier on real Git candidate; fix CRLF with Git filters only on candidate path, default v1 is unchanged. 13 new cases + preservation reached 63, 631s; installed survey + doc/data + CAS 1 case reached 45, 340s. |
| Handover without changing files | `common_handoff.py` | No - change using actual Control observation receipt; no pseudo-receipt apply. 3 cases reached 70, 871s, including forged receipt/user edit. |
| Survey step 0 | `v2/survey_worker.py`, `plan_cli.py`, `compat.py` | Provider/model pinned; input has scope/cap, proof path:line and quote checked; intent before call, loss of receipt not blind retry. 5 first shift + additional shift cap reached; installed consumer reached. No statement OS/network isolation. |
| Metered reviewer / deadline | `v2/metered_verifier.py`, `verdict.py`, `verifiers/{reviewer,command,port}.py` | Reviewer uses Control/root budget; unknown calls are not refunded or blind recalls. Root/node command/adapter uses absolute deadline. 14 cases reach 32,678s; regression command/RX1-core/RX2 54 cases reach 189,210s. |
| KN estimates | `v2/estimates.py`, `report.py`, `exceptions.py`, hooks engine/revise | Baseline remains the same; progress/replan removes verified, remains unknown, does not count arising twice. Distinguishes execution_work from the time of schedule completion. 20 KN/estimates/registry shifts reach 41.473s; 16 exceptions shifts reach before adding last payload label. |
| Checker / rollback | `wfkit/development_gate.py`, `development-testcases.json`, `release_check.py`, `provider_evidence.py`, `upgrade_drill.py`, `namespace_lineage.py` | Actual install old→current→old→current on test window, scan/refusal/reconcile/preservation: 3 cases reached 80.629s. Release checker + finalgate 55 cases reached 19.646s. Registry/lineage selftests 11 cases reached. **No freeze development manifest, not running full gate last.** |

<a id="đang-dở--ưu-tiên-tiếp-theo"></a>

## In progress / next priority

1. **Candidate reviewer + reuse is in progress in `common_verification.py`.** There is a branch called reviewer.run, which uses metered ProviderCall, checks proposal authors and actual producing child model, takes approval for real Git objects via alternates in the temporary repo. Not considered fully verified.
2. Handoff called `CandidateChecker(..., previous_receipt=record['verification_receipt'])`. Two cases `tests/test_wf_handoff_reuse.py` reached **2 PASS, 32.026s**: exact evidence did not restart command; environment must be restarted with original check. This result does not close the missing raw proof checks below.
3. Review request open for `_reuse`: must compare wrapper.evidence_binding with observed binding; proof kind/milestone/config/plan_sha/revision with milestone approved, only reduce max_minutes in the recorded cap. Do not let receipt pass of another command/noop replace the real check. Keep diagnostic substring `approved command milestone` where the existing check is. Fix docstring that says reviewer is not supported when implementation is complete.
4. Agent retention reports final result completed before stopping: installed managed parallel 1 PASS, 54.243s — actual CLI → two local Supervisor processes → real per-node checks → integration → CAS two files → root verdicts → owner accept on fixture; strict installed clean boundary. No need to restart this case alone if no related code is changed; final combined wheel is not checked.
5. Add new tests to the development registry; check runners after lineage integration; check per-E acceptance for partials. Do not turn a green test unit into a pass for the entire T-case.
6. When code/test is stable, newly freeze manifest, update coverage, commit explicit paths and run the last one wheel gate. Do not edit the history hash to cover the replaced test.

The retention parts handed over are still open, must compare the requirement before completion:

- W15: The review snapshot remains unchanged, while the related code branches continue to develop without being fully finalized yet.
- When finding arrives, the dispatch managed pause has not been manually executed; the pause command is explicit and candidate consumption after pause has been executed.
- Recovery rebuilds candidate from original snapshot when process has settled before candidate checkpoint has done; currently unknown.
- Hot hook dependency active-plan cache export successful; no additional mechanism to safely reject generation of invalid caches.
- Directed-dependency adaptation is centrally tested; no combined reruns have been made since the last revision.

The end result retention: public CLI supervised parallel **1 PASS, 4.872s**; directed dependency + independent active repair **2 PASS, 3.949s**; parallel/recovery/failed-dependency **11 PASS, 24.580s**. These are different ranges, not plus a full suite certificate.

<a id="giới-hạn-phải-giữ-nguyên-khi-báo-cáo"></a>

## Limits must remain the same when reporting

- Managed process settled but no sustainable candidate is currently held `unknown`; there are also instances provider/schema of failure. Exact Supervisor result is held. No mechanism exists to prove that all instances are self - recovering; no full automatic retry statement.
- Native internal engine supports candidate file/Git. Root code/doc/data/ops which shares the verifier lifecycle; this does not mean that the engine executes all report/non-Git output by itself. T14/W22 does not require the writing of separate executors for each operation.
- W45 real provider×role, real vision, PL user pilots and untested owner acceptance. Fixture is not real certification.
- RD/RR/RL/Digital Twin is the deferred part of the latched range. Do not install local model or replace Jev yourself in this turn.
- Full source acceptance matrices remains partial/blocked; full release gate has not passed. Do not report 100% feature/release-ready based on the total number of tests.

<a id="lệnh-và-log-để-tiếp-tục"></a>

## Command and log to continue

Python used: `C:\Users\NUC\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe`; test environment `PYTHONPATH=.;tests`, cwd is always the upper worktree.

Preread: `git status --short`, `git diff --stat`, `python -m wfkit.development_gate list`.

After completing the unfinished part and freeze/commit, the integrated gate is expected to:

```text
python -m wfkit.development_gate run R01,R02,R03,R04,R05,R06,R07,R08,RP,RX1,RX2,KN --out <THU_MUC_MOI_TRONG_OS_TEMP>
```

Registry at handover has about 70 unique modules running, 10 installed checks; runners deduplication and pass along WF_WHEEL to the installation. List will increase when adding test reviewer. **Do not run all `tests.test_v2_reviewer`: class RealCliTests calls the real provider.** Use only the class pure or fixture selected.

Log parent: `D:\OneCrewRuns\wf-dev-logs\codex-*.txt`, especially `codex-metered-verifier-final.txt`, `codex-deadline-verifier-preservation.txt`, `codex-observed-handoff.txt`, `codex-installed-common-consumers.txt`. Counts between suites may overlap; do not add up to completion rate.

Log KN: `C:\Users\NUC\AppData\Local\Temp\codex-kn-final.txt`. Lineage: `C:\Users\NUC\AppData\Local\Temp\wf-dev-registry-smoke-20261024a\namespace-lineage-3\receipt.json`: 5 original frozen tests at `8e0d52c` + 5 successor tests from wheel reached. Runner total has not rerun after lineage splicing.

A prompt-budget CTS/P6 bug in v1 already exists in the baseline; keeping the log private, not writing it as a pass or sneaking assertion corrections. Control baseline has an environment skip venv redirector, which does not count skips as passes.

After development is complete: handover diff/commit, wheel hash, test receipts and real blocked parts for Codex to review overall one at a time. Do not send work back to Codex after each module.

<a id="xác-nhận-dừng-của-agent"></a>

## Confirm agent stop

- Inventory: no more private test process running. Sessions `74877`, `92349`, `18384`, `27655`, `98072`, `90823` are done; results in transcript tool, no private log file. Candidate reviewer has no private test; native learning does not support typed `candidate-reviewer-check` (keep unknown, do not pass).
- Retention: session `44246` finished with installed parallel PASS before poll stopped; no private session test running.
- Scope audit: no more private test run; handle `35594` is in KN 20-test run has ended OK. Development manifest has not been freeze; runner after lineage has not been restarted.
- Parent: session `54813` has confirmed exit 0 (54-test preservation). Only create/update handoff files after stop command; do not modify implementation or run new tests.

<a id="sau-tiếp-quản-claude-2410-tối"></a>

## Post-Takover (Claude, 24/10 Dark)

The A–F entries above have been collated and closed; the results, commits, gates and decisions pending for the owner are in `docs/wf/TAKEOVER-CLAUDE-2026-10-24.md` (table 92 tasks: `docs/wf/audit/AUDIT-92.md`). This file remains as the historical takeover point.
