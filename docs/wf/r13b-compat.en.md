<a id="r13b--tương-thích-làm-tiếp-việc-tạo-bởi-bản-trước-r13-mục-review-2-27102026"></a>

# R13b compatibility — continuing tasks created before R13 (review item 2), 27 October 2026

Scope: only check and write proof; no runtime editing, no migration, no new recovery features. No model calls (pseudoexecutor), no real windows, no old data editing (all operations on the copy). Running code: checkout `5b1fd7a` (2.2.0.dev15), `onecrew/` clean at runtime, Python 3.13.15. **Not running on wheel dev15** (no wheel); rerun command on wheel at §4.

<a id="0-đọc-nhanh-5-mức-theo-từng-bộ-dữ-liệu-thêm-28102026"></a>

## 0. Quick read: 5 levels, by data set (add 28/10/2026)
Five levels are five different results; the previous level does not deduce the latter. The results below are the same when running from checkout (27/10) and on wheel dev16 installed from the package (27/10 21:50).

| Level | A: running root | B: root xong | X: expired | dev9 SDK: expired, node held |
|---|---|---|---|---|
| 1. Read ledger | Yes | Yes | Yes | Yes |
| 2. Preserve artifact, fix uncommitted | Yes | Yes | Yes | Yes |
| 3. Continue task (new attempt) | Yes: D, E, F, I run new attempt and verify pass | Yes: only re-issue node integration I | **No**: block expires before attempt | **No**: expired, node held |
| 4. Authenticate old attempt | No: unverifiable | No: unverifiable | No attempt | No: 55/55 unverifiable |
| 5. Handoff/delivery of results | **No**: refused because b.txt has an uncommitted change in the read scope | **Yes**: `delivered` after re-issue integration | No | No |

"Drill exit 0" and "4/4 duplicate results" means that the script runs out and each step gives the expected result, including rejections. Does not mean that all four sets are deliverable. Do not self-validate old attempt, do not renew root: renew is the decision of the owner.

The level of independence of drill: wheel-based, all `onecrew` loaded from venv (`python -I`), no checkouts; harness `D:\OneCrewRuns\wf-dev-tools\compat` is outside checkouts and packages; dummy executor, no actual model or provider called.

<a id="1-kết-luận"></a>

## 1. Conclusion
- No code regression error. R13 performed as designed: attempt/candidate before R13 **readable, unchanged, but never authenticated**: result is `candidate provenance unverifiable: no engine-recorded source capture for this attempt (node.started written before R13)` → fail, not pass. Receipt R12 is not reused.
- Continue via **new attempt** on root with remaining limit: new attempt has capture (`node.started.source`) and verify pass. **Cannot continue original attempt**: old candidate re-verify still fails, already verified node is rejected by engine for re-verify, step targeting old node returns `waiting` (no re-run).
- Root expired but still blocked: `The shared workflow root deadline is exhausted.` (task_intake.py:236) before attempt; no extension.
- Limit to know (not regression): node not integrated is already `verified` because the old version is still considered verified (the dependency node runs on it). The barrier is that the integration runs on R13 again (capture) + the handoff checks the integration according to R13 rules. In the drill, the old candidate of C reverted the user's uncommitted change (P1-S hole, dev14 for pass) — that change does not enter the R13 integration (b.txt of I = user content) and the handoff does not touch the project.

<a id="2-bảng-bằng-chứng--4-mức-của-e"></a>

## 2. Evidence Table — 4 levels of (e)
| Data | (1) Readable ledger | (2) History/artifact/uncommitted changes preserved | (3) Continue work (new attempt) | (4) Continue ORIGINAL attempt |
|---|---|---|---|---|
| dev9 SDK trial — root `sdk-trial-vn-sign-sdk-20261026-engine` (35 node), `…-sample-…` (22 node) | **Yes**: `engine.state` 35/22 node, 0 has capture; CLI `engine state`/`engine ready`/`plan report`/`plan digest` (64 plans)/`compat scan` exit 0 | **Yes**: window copy: all lines + all original files intact (added only 1 event `workflow.recovery_decided`); original project unchanged (hash all tree before / after equal) | **No** (not executable, not error): `ready=[]` (node left `held`, KZ wait), step → `waiting`; sdk deadline 26/10 05:55Z, sample 04:55Z passed → `stop_at_ceiling` = `blocked` deadline, "only the owner can extend"; use 41/60 and 25/40 call, unchanged | **No**: 55/55 artifact node → OUT fail unverifiable (R13 §10, `D:\OneCrewRuns\sdk-trial\reverify-r13\{sdk,sample}\inventory.*`) |
| Fresh dev14 — A (active root). C verified by dev14 (candidate restored b.txt), E partial, F produced but unverified, D/I pending. Project has an uncommitted edit to b.txt and untracked u.txt. | **Yes.** State readable, all 5 CLI commands exited 0, and dev14 reread the ledger after dev15 wrote to it. | **Yes.** All 49/49 original events, 3 attempts, 4 tasks, and original state files survived. Added 87 events and 4 attempts. b.txt retained `USER UNCOMMITTED CONTENT`, u.txt remained, and HEAD was unchanged. | **Yes.** D (new), E (new attempt with `continues` pointing to the old attempt and retaining partial content), F (failure → W19 repair → generation 1), and I each had one new captured attempt that passed verification. C did not rerun. Calls rose from 3 to 7 out of 100, before the deadline. Handoff refused with `Candidate includes changes outside its internal write provenance.` because uncommitted b.txt was in the read scope. This was the existing rule in common_handoff.py, unchanged since f71ba51. | **No.** Verifying old F twice failed as unverifiable (recovery = `repair`). The R13 checker failed on old C. `engine.verify C` returned “Only the current produced node can be verified.” A step targeting F/C returned `waiting`. |
| dev14 new — B (root complete: C, I verified by dev14, not yet handed off) | **Yes** (+ dev14 re-reads later: ok) | **Yes** (all original lines/files remain) | **Yes**: `internal_plan.revise` only changes node integration → I generation 1 → step (new attempt with capture) → verify pass → handoff `delivered`; C not re-run; call 2 → 3 | **No**: old integration handoff → "The actual final candidate failed its approved root checks; project unchanged." (project re-check: unchanged) |
| dev14 new — X (about 1 minute, no running) | **Yes** | **Yes** | **No**: step → `The shared workflow root deadline is exhausted.`, 0 attempt, executor not called; `stop_at_ceiling` = blocked deadline, `grants_authority: false`, `resets_budget: false` | — |

Note X: step recorded `decision.recorded` (Q2) + `context.entry` before rejection at submit — decision record for a non-opportunity; harmless, this order is not changed by R13.

<a id="3-legacy-continuation-đã-ship-chứng-minh-gì--không"></a>

## 3. Legacy-continuation ship proved what/no
`verify/legacy_continuation.py` (15 steps, run from package): root **schema-2 legacy (not workflow)** created by the old wheel runs forward on the new wheel in the legacy sense (`verdict run` → M1 passed, no integrity), handover page O1, guard `verdict baseline` (AI rejected, strange commit rejected, owner recorded once), root identity unchanged, legacy version readable, module from venv. **Not** covered: root workflow (sequential-engine), `node.started.source`, attempt/partial/repair/handoff, candidate before R13. That part = this drill (from checkout; [added 28/10] repeated on wheel dev16 installed from package, see end of §4) + `tests/test_wf_r13b_compat.py`.

<a id="4-lệnh-script-kết-quả"></a>

## 4. Commands, scripts, results
Script: `D:\OneCrewRuns\wf-dev-tools\compat\` — `compat_common.py` (pseudoexecutor = how NativeExecutor.prepare builds base), `gen_dev14.py`, `run_dev15.py`, `read_dev14.py`, `run_all.sh`, `show.py`, `mutant_fallback.py`. Results: `D:\OneCrewRuns\wf v\compat-r13b\` — `dev14-orig\gen-report.json` (dev14 = 2.2.0.dev14 from `wf-handover-f71ba51\wheel`, C verify **pass** though reverting b.txt: re-implement P1-S hole on real wheel), `dev14-pristine\` (original never opens with engine), `dev9-pristine\`/`dev9-work\` (two dev9 windows clones), `results-checkout\{A,B,X,dev9}.json` + `*-read-by-dev14.json` + `run-*.log`.
```
# create data before R13 (once; venv is available: "D:\OneCrewRuns\wf v\compat-r13b\venv-dev14")
"D:/OneCrewRuns/wf v/compat-r13b/venv-dev14/Scripts/python.exe" -I -X utf8 D:/OneCrewRuns/wf-dev-tools/compat/gen_dev14.py "D:/OneCrewRuns/wf v/compat-r13b/dev14-orig"
# then copy dev14-orig -> dev14-pristine (shutil.copytree). Each run restores dev14-orig from pristine.
# run drill on checkout
sh D:/OneCrewRuns/wf-dev-tools/compat/run_all.sh D:/TamNT/Workspace/11.OneCrew/wf-codex C:/Users/NUC/AppData/Local/Programs/Python/Python313/python.exe results-checkout
# rerun wheel dev15 (when available): newly installed wheel, then
sh D:/OneCrewRuns/wf-dev-tools/compat/run_all.sh installed "<venv-dev15>/Scripts/python.exe" results-wheel
```
Note the time limit: root A/B expires 27/10 13:54Z/13:55Z (120 minutes after creation); rerun after that time must re-create data with `gen_dev14.py` to a new directory. Test: `tests/test_wf_r13b_compat.py` — 5 test, OK (≈40 s), no skip, no external data. Simulate engine before R13 with `_source_capture → (None, None)` (payload without capture, no capture error — like dev14) and verdict dev14 with event `node.verification` rule R12. Red test: `mutant_fallback.py` (verifier takes new project capture when missing capture) → 3/5 fail.

<a id="lặp-lại-trên-wheel-cuối-dev16-2710-2150"></a>

### Repeat on dev16 end wheel (27/10 21:50)
The data before R13 is created by using wheel dev14 in `D:\OneCrewRuns\wf v\compat-r13b-wheel-b71cea4\` (dev14-orig + pristine; dev9 is copied from dev9-pristine). The new venv is installed in `onecrew-2.2.0.dev16` from package `wf-handover-b71cea4` (`onecrew` is loaded from venv). It runs using `run_all_d.sh installed <venv-dev16 python> results-wheel <drill dir>`. A, B, X, dev9: exit 0 (drill completes its task, with all expected failures; the level of communication is as per §0). The results of each step are consistent with those from the checkout process (0 differences). All lines in the log and state files remain unchanged. The original project SDK remains unchanged. dev14 reads back A/B/X after drill exits 0.

<a id="5-hướng-dẫn-tương-thích-cho-beta-và-giới-hạn"></a>

## 5. Compatibility Guide for beta (and limits)
1. Old Attempt/candidate: Readable, unmodified, unmodified. Checked under R13 = *unverifiable* (fail), not pass; no valid way to pass it (no R12 receipt reusable, no other baseline selected). Checked in batch: `docs/wf/audit/tools/reverify_nodes.py <state> <project> <plan> --mode out` on copy.
2. Continuing the process = attempting again on the root node that still has time left. This is done using the existing mechanism: node pending → `engine step`; node partially processed → `engine step` (new attempt from the candidate node, `continues` = old attempt); nodes that have been processed but not yet verified → `engine verify` (failure) → repair W19 (`repair_tasks.prepare`), which requires a call in the grant phase; integration has been verified by the old version → `engine revise`. Only the node integration needs to be changed. Next step: verify → handoff. All calls are still counted; each new attempt requires 1 call from the root node.
3. Nodes are usually verified by the old version: kept verified (no re-sampling, no "conformity" — re-checks fail). Delivery safety is based on integration R13 + handoff. If any node has provenance R13, it must be re-issued with internal revision — which requires re-running the dependency node (cost call); W19 repair is not usable because direct re-checks do not write `node.verification` fail.
4. **Root expired/discontinued call**: still blocked, no renewal, no new root created; `stop_at_ceiling` write blocked; renewal is the owner's decision (guard D9, no renewal verb). Two dev9 roots are in this category.
5. Uncommitted user changes in handoff readout (as before R13): commit/stash before handover. The Executor that is not NativeExecutor building the base by itself will be stale if `source_snapshot` is not used.
6. Could not be done in drill: NativeExecutor real on old data (node dev14 does not pin executor; drill uses base emulator executor like NativeExecutor.prepare), root held needs owner to reply (dev9), wheel dev15.

<a id="6-hồi-quy"></a>

## 6. Recurrence
None. No code correction suggested.
