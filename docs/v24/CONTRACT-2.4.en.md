<a id="onecrew-24--hợp-đồng-triển-khai-truy-vết-và-kiểm-chứng"></a>

# OneCrew 2.4 — implementation contract, traceability and verification

Claude prepared this execution record on 1 November 2026 (Fable 5.1 as lead, with Opus/Sonnet agents assigned by task). The user’s instruction in Claude Code was to take over and complete the agreed 2.4-S1, S2, A, B and C features. Scope comes from `outputs/onecrew-as-qc/ROADMAP.vi.md` §§0.2 and 0.8 (Codex, 31 October), design §§2.1, 2.2, 2.4a, 2.4b, 2.4e, 2.9, 3 and 7, and `ROADMAP-CLAUDE-HANDOFF.vi.md` (2.4-S1/S2, new milestones and the 31 October step 0). The roadmap and the 92 beta tasks retain their scope and definitions of done. The 2.4 tasks have separate `T24-*` identifiers.

<a id="1-baseline-và-cách-ly"></a>

## 1. Baseline and isolation

| Item | Value |
|---|---|
| Code baseline | `fb3333b` (2.3.0.dev10, tag `v2.3.0.dev10`). The 2.4 branch starts at record-only commit `fe0a044`, whose code is byte-for-byte identical to `fb3333b`. |
| Worktree / branch | `D:\TamNT\Workspace\11.OneCrew\wf-v24`, `claude/onecrew-2.4`. Local only. This task did not authorize a push or tag (§8). |
| Preserved 2.2 and 2.3 installations | Checkouts `wf-codex` (`1753f77`) and `wf-v23` (`fe0a044`). Packages `D:\OneCrewRuns\wf-handover-34eb7c4-hs2` (2.2 beta) and `D:\OneCrewRuns\v23\pkg\onecrew-2.3.0.dev10-beta` (wheel `8ab065c3…`). Tags `v2.3.0.dev8/dev9/dev10` and receipts in `D:\OneCrewRuns\v23`. |
| 2.4 run directory | `D:\OneCrewRuns\v24\`: Python 3.13.15 `venv`, test ledger in `state`, copied projects in `projects`, plus `tmp`, `pkg`, `logs` and `design`. Auxiliary tools in `D:\OneCrewRuns\wf-dev-tools\v24\`. |
| User configuration | Every `init`, hook and test command uses process-local `LOCALAPPDATA`, `APPDATA` and `TEMP`. Leave machine-wide variables and the live `%LOCALAPPDATA%\OneCrew\hook-projects.json` (initial SHA-256 `884335df…`) untouched. |
| In-use runtime | Leave it at its current version. Run install, upgrade, rollback and continuation checks using a separate venv and ledger copy in `D:\OneCrewRuns\v24`. |
| Version | Each milestone alpha increments N in `2.4.0.devN`. A 2.4 beta requires all of S1, S2, A, B and C (§8). |
| v1 reference | `e76c703` (`D:\TamNT\Workspace\11.OneCrew\onecrew`) provides historical context. The implementation inspected the corresponding v1 code in `wf-v24/onecrew/*.py` before reusing it. |

At startup on 1 November around 02:15, other Claude/Codex sessions, KiroCrew and the live OneCrew host were observed only. None was stopped. The real `state-v2-real` ledger was neither read nor written.

At 08:11 on 1 November, the live hook registry `%LOCALAPPDATA%\OneCrew\hook-projects.json` showed an 08:01 change (842 bytes, SHA-256 `23ec9033…`). Two new entries, `d:\onecrewruns\copies\signsdk-dev10-test` and `…\signsdk-dev10-upgrade`, pointed to `D:\OneCrewRuns\states\…`. Another session was testing dev10 on signsdk copies and created those directories between 07:59 and 08:04. Every 2.4 run used its own `LOCALAPPDATA` at `D:\OneCrewRuns\v24\tmp-int\lad`. The 2.4 team left the registry as found and used that hash as the baseline for subsequent runs.

<a id="11-tồn-đọng-23-đã-biết-phân-loại-cho-24"></a>

### 1.1 Known 2.3 issues and their relevance to 2.4

| Open issue | Classification | Treatment in 2.4 |
|---|---|---|
| The two-second `tests.test_wf_metered_verifier…root_deadline…` test is load-sensitive. Both dev9 and dev10 fail on a slow machine. | Directly affects the 2.4 gate, which runs this module. | Record it. Change it only if the 2.4 checks require it and within the narrow U1 granted on 1 November (hash, reason, negative control). Preserve the runtime guard. |
| 23 open acceptance, pilot and provider gaps in 2.2 | External conditions (E) | Retain their status without delaying 2.4. |
| B4/B5: two frozen 2.2 tests call real Claude or write to the real hook registry when run without isolation. | Independent | Retain their status, isolate `LOCALAPPDATA` for every 2.4 run and exclude `tests.test_v2_reviewer`. |
| F4 (duplicate knowledge IDs across projects), known POSIX P1 limitation and init junction gap. | Independent, documented as dev10 limitations | No backport. B uses the same knowledge reader and inherits its limitation. Record it again in §9. |
| The version-pin test in `tests/test_g1_core.py` accepts only `2.3.0.devN`. | Direct dependency: 2.4 needs `2.4.0.devN`. | Use a narrow U1 on the 2.4 branch for exactly one regex line, via the same `wfkit/u1` mechanism as `U1-20261029-V23-PIN-1`. |

<a id="2-chiến-lược-alphabeta-và-điều-kiện-kiểm-chốt-trước-code"></a>

## 2. Verification strategy and conditions agreed before implementation

- **An alpha per milestone.** Each of S1, S2, A, B and C gets a `2.4.0.devN` package built with `docs/v24/tools/build_milestone.py` from 2.3. Verify the artifact in a venv and working directory outside the checkout. Keep 2.3 checks V1–V16 as regression coverage and add V17 onward for new milestones. State alpha limitations explicitly. Do not claim automatic hotfixes or that a real model understands the context.
- **Before each group of changes.** Define the failure case or negative control first. If it represents an existing defect, require a failing assertion on baseline `fb3333b`. Implement the change, rerun that case, run the affected modules listed for the milestone in §4, then check the necessary integrations.
- **Gate frequency.** Run the full, multi-hour 2.2 snapshot gate once on the 2.4 beta snapshot. Rerun it only if that snapshot changes. For each alpha, run the 2.3 regression set (`tests/test_v23_*`, `tests/test_v24_*`), the 2.2 modules affected by the change, and the package checks.
- **Evidence reuse.** Inherit results only when code commit, wheel hash, harness and execution conditions are identical and recorded. Do not copy a previous snapshot’s PASS onto a new one.
- **Fixtures and real providers.** All checks use a fake `claude` worker (`tests/v23_fake_claude.py`) and make no paid provider calls. Mark any claim requiring a real model as unproven.
- **2.4 beta.** Require integrated code for all five milestones, passing tests and negative controls, a usable package, full required regression coverage, and every executable 2.2 gate check passing on the final snapshot.

<a id="3-phân-loại-tái-sử-dụng-trước-code"></a>

## 3. Classification for reuse (before the code)

The three code maps were written at 08:08–08:09 before implementation, against `fe0a044` (code `fb3333b`): `D:\OneCrewRuns\v24\design\map-s.md`, `map-ab.md`, and `map-c.md`. The “Additions” column was checked against the final code at `7767982`. **A** means missing code, **B** missing integration, **C** missing evidence, and **E** an external prerequisite. “Existing” means reused without modification. No second table, store, scheduler, or engine was added. New modules live under `onecrew/v2/` (`onecrew/paging.py` already existed). The corresponding entries in `pyproject.toml` under `py-modules` are `paging`, `support`, `support_cli`, `support_spool`, `diagnostics`, `hotfix`, `source_tools`, `working_context`, and `execution_mode`.

<a id="31-s1-s2-báo-lỗi-bản-vá"></a>

### 3.1 S1, S2 (bug report, patch)

| Capability | Pre-available 2.4 (map-s) | Type | Additions |
|---|---|---|---|
| One Error, One Code | `Ledger.create_request` ledger.py:333, `key_field` ledger.py:63; `feedback.py:8` is v1, in addition to wheel, only borrow idempotent semantics | A | `support.report`; one anchor task per project, lock `support:records` (support.py:26); class A `support.feedback` events |
| Auto-attach plan/attempt/version | `plans.derive`, table `attempts`, `importlib.metadata`, `interventions.runtime_revision` interventions.py:101 | B | `_derive`, probe runtime; the version of the previous run is not in the ledger 2.3, so record `unknown` (map-s §6) |
| Local Diagnostic Records | windows, `attempts/<id>/stdout|stderr.txt`, blob receipt, `violations.jsonl`, `install.doctor` install.py:522, `display_core.safe` display_core.py:9 (display filter) | A | `diagnostics.py`: Allow list of refs. Manifest each source, filter each line. Limit to 256 KB / 200 events / 8 MB. `install.doctor_facts()` (`1407528`) |
| Temporarily save when ledger or runtime fails | `hook_cli.record` hook_cli.py:83; `durable_write` snapshots.py:133 sample spool | A | `support_spool.py` uses only stdlib; `support import-spool` |
| Classification, splicing the correction | `recovery_core.POLICY` (`runtime_bug` only v1 used), `findings.record_review` | A | event `support.classified`, `support.linked`; no edit `POLICY` |
| Column separation status, notification | `notification_core.pull` :24, `exceptions.message` :195, outbox desktop | B | `support.status`; `support.message` grafted after `exceptions.message` in `notification_cli` |
| Identify, install, transfer, reverse patch | `compat_scan.scan` (only reader `d3120c6`), `wfkit/rollback_cli`, `upgrade_drill` (out of wheel, import `tests.*`, always `swapped: false`), `package_check` | A | `hotfix.py`: target, artifact, install, recheck, resume, rollback, learn, cleanup. The parts that need to be rewritten are indicated in `onecrew/v2`. Do not import `wfkit`/`tests`. |
| Installation rights | `authority.decide/enforce` :359/:421, `granted_actions` | B | handler `_support_install` (authority.py): only `support_install:<đích>` permissions of edit plan |
| Continue the old job | `engine.resume_held` :961, `reconcile_orphans` :471, `Control.reserve/finish` | Available | `support resume` just passing this way |
| Package Proof | `build_milestone.py`, `verify_milestone.py` of 2.3 (V1–V16) | C | `docs/v24/tools/*`: step V17–V19(S1), V20–V22(S2) |
| Real users, real models, commissioning | — | E | not doing in this turn (§8) |

<a id="32-a-worker-tự-đọc-nguồn"></a>

### 3.2 A (worker reads the source by itself)

| Capability | Available (map-ab) | Type | Additions |
|---|---|---|---|
| Root read permissions | no: `read` of node not checked with root permissions (map-ab §2 section 7) | A | option key `authority.read` (authority.py `READ`); if not declared, `scope.owned` ∪ `understanding.target.paths`, never project |
| Read on pinned source | `discovery` (reads the tree structure, with the cursor pointing to a numerical value). `command.artifact_sha` :44. `worker_tools` (v1; prohibited from being moved to the “wheel” position). | A | `source_tools.py`: `ls-tree`/`cat-file` on the pin once per string |
| Result page, no cutting JSON | `paging.py` enough but not yet in wheel (contract 2.3 §2 says "put in wheel"; map-ab line 13: not yet done) | B | `onecrew.paging` into wheel, not fixing |
| Round asking → paying | engine continuation loop (`node.resumed`); `REPORT_SCHEMA` without `continuation` | B | `source.requests` accompanied by `continuation`; report node also continues to be |
| Tran by provider | `owned._cap` (v1); Kiro 16 000 in adapter, executor only counts 80 000 | B | Kiro ceiling 15 000 − frame − schema |
| Count turns, anti-repetition through restart | `progress_core`; child task ceiling resets each generation | A | `max_rounds` counts on every node receipt |
| Real model using the correct protocol | — | E | Not yet proven. |

### 3.3 B (working context by consumer)

| Capability | Available (map-ab) | Type | Additions |
|---|---|---|---|
| Select, deliver, consider the source of change, withdraw at the new reading | `knowledge.py` 2.3 (`_collect`, `_decide`, `for_native`) | Available (Regression) | — |
| Identifies packages delivered by attempt | `receipt.knowledge`, intent `dispatching` of the managed executor | B | class A `knowledge.delivered` event, once per attempt |
| Consumer affected | There isn’t any. | A | `knowledge.affected_consumers`; `onecrew wiki consumers --plan` (read only) |
| Delta at the safe point. | re-select all attempts | A | `delta` in package (`withdrawn`, `changed`, `added_mandatory`) |
| Check before publication or check | no (`rebuild_context` published unchecked, map-ab §4) | A | `working_context.decide` in `engine.step`, at candidate receipt, `engine.verify` |
| Retain the model session | no adapters | E | not a B |

<a id="34-c-bước-0-cách-chạy"></a>

### 3.4 C (step 0, run way)

| Capability | Available (map-c) | Type | Additions |
|---|---|---|---|
| Step 0 Card | `step0.evaluate` :290, `proposal.check` :260, `survey` | B | three optional fields on the W47, `step0.card`, `plan step0 show` proposal; `contract.FIELDS` remain the same |
| Investigation ceiling for both plan | ceiling of each survey; `DEFAULT_SPEC` read `.` | A | `survey.open_in` check the ceiling, reject `.` |
| Choose how to run for a reason | `engine._ready`, `dependency_core.ready_batch` (only compare write file; `resources` no one reads) | A | `execution_mode.choose`, capability `execution-mode`, event `workflow.mode` class B |
| Type without model, run next to worker | verifier `command` | B | mode `tools`, flag `--checks` |
| Metric | event, receipt available | B | `engine measure` (read only) |
| Retain the model session | All adapters operate in a non-interactive manner (`--no-session-persistence`). | E | always `reuse: false` |

<a id="4-thiết-kế-đã-chọn-đã-triển-khai-chi-tiết-trong-docstring-và-docsv24huong-dan-vimd"></a>

## 4. Selected design (implemented; details in docstring and `docs/v24/HUONG-DAN-*.vi.md`)

- **S1:** The report is an event that occurs on the task neo `support:records` of the project (support.py:26). It is created through `task_intake.submit`; `Control.configure` refuses to process this task, so it never gets executed (`b6b300c`, test p3a). The root has been closed, but no records are kept. The default key is taken from the string when `--key` is not present. The expected results, references, runtime version, and SHA-256 hash of the image are also recorded. Each time, a new code is proposed for the map. The review S1-R08 indicates that this is a decision made by the owner. The key is selected based on the content (`b6b300c`). Then, it is modified according to S2-R05 before being updated to a new report (`58c740d`) – see §8. The privacy filtering is more extensive than `display_core.safe`. It replaces the privacy settings for the line (S1-R01). The router is sent to the spool before `route()`.
- **S2:** `hotfix.py`. The rights to install and rollback are only valid for the plan that has been approved. The plan remains open and is recorded as `support_install:<đích>`. The budget is checked, and no deductions are made (limits-s2.md). After reviewing S2-R01, `support artifact` checks the content of the wheel compared to the committed content (for each file, RECORD, METADATA). It doesn’t involve checking the SHA-256 hash values. The wheel isn’t rebuilt. The new environment `<venv>-<version>-<sha8>` is compared with the old environment. Each target has a time limit of 15 minutes (hotfix.py:59 `CLAIM_SECONDS = 900`). `support rollback` is the command from the owner (S2-R03). “Installed and checked at the target” is calculated based on the hook that is currently running (S2-R04). This list of processes is only available on Windows. On other systems, it’s `unknown`. Therefore, the transfer is rejected.
- **A:** A module `source_tools.py`. The tree of hooks is `artifact_sha(verified=True)` (no files have been committed yet; hard links and junction points are not allowed). This map is used to connect the tracked tree with the working tree. `authority.read` is a new optional key for `authority.normalize` (extends the schema). Wheel 2.3 refuses to accept contracts with this key. HUONG-DAN-SOURCE §6. The protocol is a continuation loop: the worker returns `continuation` + `source.requests` (up to 8 values). The requests are encrypted. After processing them in the tree, the results are returned to the prompt. After review: `max_rounds` is the hard limit (A-R02). Counts all receipts of each node (A-R04). When the root node declares `authority.read`, the `read` of that node is also declared (A-R03). If a node does not declare `sources`, then the prompt and receipts remain the same as each byte of 2.3 (sa11, sa11b).
- **B:** `working_context.py`. `knowledge.delivered` is recorded before startup, once per attempt; delta appears only at a safe point (no channel during execution). A `decide` function is used for the publication gate, checked before delivery and the view command (B-R01, B-R07); consider only the files the worker has seen (initial check on the working tree, B-R01); recheck immediately within the write transaction `node.verification` (B-R02); if input changes, hold immediately without calling the model (B-R03); maximum 2 rechecks per node (working_context.py:29), exceeding this sets `node.held` `knowledge_changed`.
- **C.** No new contract fields. Three optional proposal fields, `preserve`, `investigation` and `estimate`, activate rules in `proposal.RULES`, so the existing approval gate applies without a second approval. Fix the investigation cap at the first successful validation (C-R02). An open unknown may not be dropped without ledger evidence of closure (C-R01). `execution_mode.choose` is pure. The opt-in `execution-mode` capability requires `sequential-engine` (namespaces.py). Records appear in Q2, `node.started` and `workflow.mode`. Differences from the map: omit the `budget_exhausted` wait. A tight budget runs as in 2.3 and records `budget_tight` (C-R05). In `tools` mode a claim holds the node (C-R03). Session retention requires a previous attempt in the same chain with the same session ID and pin (C-R06).
- General: two test packages S1, S2 with the same version `2.4.0.dev1` (§2 N-increment timer for each alpha package); two packages distinguished by commit and sha wheel — see §8. All checks use `LOCALAPPDATA`, `APPDATA`, `TEMP` separately (`D:\OneCrewRuns\wf-dev-tools\v24\run_regress.sh`); the real hook window hash `23ec9033…` is the same before and after each check (the last line of each log).

<a id="5-requirement--tái-dùng--task--testcase--bằng-chứng"></a>

## 5. Requirement → Reuse → Task → Testcase → Evidence

Log in `D:\OneCrewRuns\v24\logs\` (shorten name, remove `reg-` and `.txt`). "Red first" = test written before code, corrupted on previous version. All workers are `claude` dummy; no real model proof.

| Req | Request (shortened) | Reuse | Task | Test case / negative control | Evidence |
|---|---|---|---|---|---|
| SF-01 | An input, a code; no closed task or root received; no merge, no false errors | ledger requests, `task_intake` | T24-S1 | `test_v24_s1_intake` (8: resend/restart a copy, same key as content, root closed, old revision, different version not merged, no fake receipt, only attach proven refs); review r02, r08, s2_r05 | red front `s1-red` (27/28 broken on `913e798`); V17 package |
| SF-02 | Local profile with manifest, filter, ceiling; spool when broken | log attempt, receipt, doctor | T24-S1 | `test_v24_s1_bundle` (9), `test_v24_s1_spool` (5); review r01 ×2, r03, p3e, r05, r06, r13, p3c, s2_r11 | `s1-red`; V17, V18 package |
| SF-03 | Sort; connect correct grant; text in log does not change permissions | findings, authority | T24-S1, T24-S2 | `test_v24_s1_status` (error class, text in log, finding receipt); review r04, r07, p3a; `test_v24_s2_apply` (project edit permissions not allowed; valid policy not asked again) | V19, V21 Package |
| SF-04 | Patch → artifact → target setting → root check → continue; no unknown effect playback, no budget reset | engine, Control, compat_scan | T24-S2 | `test_v24_s2_apply` (12: The source code is incorrect, the environment is fake, the scan baseline is different. The process/effect/consumer/data is altered during transmission. Crashes occur between steps. Rollbacks cannot be performed. Independent branches. Rechecks at the destination or in a backup copy. Lessons learned); `test_v24_s2_installed` (1) | red front `s2-red` (16/16 bug on `1c81f5d`); ca review `s2r-h1` (12/12 corrupted, HEAD `65ef023`, tree is fixing); V20–V22 package |
| SF-05 | Evidenced column separation status; notification only when changing; owner confirmation is private signal | notification_core, outbox | T24-S1, T24-S2 | `test_v24_s1_status` (one notification per transfer; pull/restart/ACK no reply; confirm denied during session AI); s2_apply (recheck, lesson) | V19, V22 Package |
| S-package | Run from wheel outside checkout; old version reads logs with support | `wf_wheel`, `boundary` | T24-S1, T24-S2 | `test_v24_s1_installed` (2), `test_v24_s1_oldreaders` (1, wheel 2.2.0.dev18 and 2.3.0.dev10 real), `test_v24_s2_installed` (1) | review-s2.md item "S1 review fixes — checked" (P3b); package V2, V3 |
| 2.4a-1 | Read permissions write-delimiter; root ∧ node; dependency in read permissions | — (new) | T24-A | sa01, sa01b, sa01c; a_r03; a_r13 (defaultgrant) | red before `v24a-red`, `v24a-red2` (16/17 error on `5c34f4a`) |
| 2.4a-2 | Pin source; change tree, old cursor expires | `command.artifact_sha` | T24-A | sa04, sa04b, sa02c (junction → `unavailable`), a_r04b | `aff-test_v24_a_sources-br` (18/18, `c5b78e9`) |
| 2.4a-3 | The results include sources, streams, blobs, and coverage levels. The parts that remain are not considered “none”. | reading rule of `discovery` | T24-A | sa02, sa02b, sa03, sa05; a_r01, a_r01b, a_r06, a_r11, a_r13 (absolute path) | `aff-test_v24_a_review-br` (17/17); red review `v24a-review-red` (14/17) |
| 2.4a-4 | Page; receipt enough; indicate relevant page to prompt | paging | T24-A | sa03, sa09, a_r07 | As above |
| 2.4a-5 | Each turn counts towards root budget; bare turn and memory iteration via restart; next page is not blocked | `progress_core`, Control | T24-A | sa06, sa07; a_r02, a_r02b, a_r04, a_r05, a_r08, a_r13 (two continuations simultaneously) | As above |
| 2.4a-6 | Private limits by provider, turn, request | formula `owned._cap` | T24-A | sa10, sa10b, a_r09 | As above |
| 2.4a-7 | The content of the source remains unchanged. | khung prompt 2.3 | T24-A | sa08 | As above |
| 2.4a-8 | A protocol for coding and non-coding; opt-in; wheel not importing v1 | — | T24-A | sa09, sa11, sa11b, a_r10; sa12 (wheel fastening, `claude` dummy) | `aff-test_v24_a_installed-br` (1/1) |
| 2.4b-1 | Real packages assigned by attempt and consumer; restart does not record, does not reset budget | receipt, `executor.managed` | T24-B | sb01, sb01b, sb05, b_r04b | red front `v24b-red` (11/13 on `26a86e7`; sb01b, sb09 held from 2.3); `aff-test_v24_b_context-br` (21/21) |
| 2.4b-2 | Source → check, only node reads the file | applicability 2.3 | T24-B | sb07, b_r05, b_r06 | as above; red review `v24b-review-red` (7/21 on `58b863f`) |
| 2.4b-3 | Revoke or replace affected consumers; independent branch runs on | `dependency_core` | T24-B | sb02, sb08, b_r07, `test_wiki_consumers_lists_delivery_and_delta_status` | As above |
| 2.4b-4 | Delta at a safe point, or recheck before intake/publication; reclaimed items do not revive | engine gate | T24-B | sb03, sb04, sb04b, sb06, b_r01, b_r02, b_r03, b_r04 | as above; `aff-test_v24_b_installed-br` (sb04 on wheel install) |
| 2.4b-5 | Late results after generation change are not published; two roots (regression 2.3) | generation of engine | T24-B | sb09, sb10 | As above |
| 2.1 | Step 0 tags: target, smallest way, hold, test, unknown, estimated or "insufficient data"; stop-over investigation ceiling | step0, proposal, survey | T24-C | `test_v24_c_step0_card` (13); `test_v24_c_review` r01 ×3, r02, r02_r16 | `c-after-review-extra-fix1` (63 OK, `21b6a56`); red review `c-review-red-a67bb19` (20/23) |
| 2.2 | Choose worker continuation, overlap, tool execution or waiting and give the reason. Preserve the budget and pin. Do not claim session retention without evidence. Opt-in. | Engine, Control, executors | T24-C | `test_v24_c_execution_mode` (15), `test_v24_c_review` r03–r18 (19) | Baseline case 4: `c-case4-baseline5c34f4a-red` (3/3 failed on `5c34f4a`). After merge: `merge-c-65ef023` (72 passed). |
| U1 | Two tests of the checker to change for 2.4 | `wfkit/u1` | T24-0, T24-U1-DL | `test_g1_core` (pin version); `test_wf_metered_verifier` (root time) | `u1-pin-red` → `u1-pin-green`; `D:\OneCrewRuns\v24\probe-mv\bde505b\probe-mv.json` (4/4 broken) → `deadline-green1-dirty`, `deadline-green2-dirty`, `deadline-module-dirty` (4/4) |
| Integration | All five landmarks on a tree; regression 2.3 and 2.2 involved | — | T24-INT | `tests/test_v24_*` (170 test) and 34 modules 2.2/2.3 are affected | `int-v24-bde505b`: `Ran 170 tests in 2346.975s`, `OK`; `int-aff-bde505b`: `Ran 448 tests in 3151.847s`, `OK (skipped=1)`; last package `2.4.0.dev2` 25/25 from artifact (`D:\OneCrewRuns\v24 thu 2.4.0.dev2\verify\verify-report.json`) |

<a id="6-task-dependency-thực-tế"></a>

## 6. Task, dependency, reality

It’s the time of the commit (`git log --format="%h %ci"`), the time of creating the branch (`git reflog`), and the time of writing the code (file/log). The date (01/11) is also recorded at this time. None of the tasks (2.4) have any estimated time for code writing. Therefore, the column for estimated writing time is marked as “No Writing”. Every commit has a contributor (`NUC`) associated with it. There isn’t any agent who writes the code in these commits; instead, it’s reported that the review was done by someone who reviewed the code themselves.

| Task | Output | Dependencies | Worktree / branch | Estimate | Practical |
|---|---|---|---|---|---|
| T24-0 | Isolation, version `2.4.0.dev1`, U1 pin version, contract §1–2, three maps | — | `wf-v24` / `claude/onecrew-2.4` (create 07:54 from `fe0a044`) | No writes | run directory 07:54; `5c34f4a` 08:04; map 08:08–08:09; `913e798` 08:15 |
| T24-S1 | `support report/show/status/classify/link/bundle/import-spool/confirm`, tutorial | T24-0 | `wf-v24` | No writes | red 08:20; `1407528`, `97306c9`, `1c81f5d` 08:54 |
| T24-S1R | Independent review and fixes | T24-S1 | review: agent Opus 5.5 on `git archive`; edit: `wf-v24` | No writes | review write 09:21 (P1 1, P2 7, P3 14); edit `b6b300c` 09:52 |
| T24-S2 | Patch Chain `hotfix.py` | T24-S1 | `wf-v24` | No writes | Red 09:16; `8577db4` 10:24 |
| T24-S2R | Independent review and fixes | T24-S2 | review: agent Opus 5.5; edit: `wf-v24` | No writes | review write 11:21 (P1 5, P2 7, P3 9); edit `58c740d` 12:04 |
| T24-A | `source_tools`, `authority.read`, paging to wheel, sa12 | T24-0 | `wf-v24-a` / `claude/onecrew-2.4-a` (create 08:11) | No writes | red 08:30; `5c7da07`–`a4d7924` 08:57; `1074e61` 09:05; `2ec0904` 09:13; `26a86e7` 09:35 |
| T24-AR | Independent review and fixes | T24-A | Independent review agent (model unrecorded). Fixes by `wf-v24-a`. | Unrecorded | Review logged at 11:03 (1 P1, 3 P2, 9 P3). `dd3e2c4`, `cb42bfa` at 11:27. |
| T24-B | `working_context`, `knowledge.delivered`, delta, port, `wiki consumers` | T24-A | `wf-v24-a` | No writes | red 10:56; `ab59b54` 11:00; `0609eef` 11:07; `58b863f` 11:31 |
| T24-BR | Independent review and fixes | T24-B, T24-AR | Independent review agent (model unrecorded). Fixes by `wf-v24-a`. | Unrecorded | Review logged at 12:14 (1 P1, 3 P2, 7 P3). `4eb72bf` at 12:20, `c5b78e9` at 12:31. |
| T24-C | Step Card 0, `execution_mode`, `engine measure`, `--checks` | T24-0 | `wf-v24-c` / `claude/onecrew-2.4-c` (create 08:11) | No writes | red ca 4 08:32; `a303713` 08:33... `a67bb19` 08:42; regression affects 08:42–09:42 (`c-affected-t1`, 315 OK) |
| T24-CR | Independent review and fixes | T24-C | Independent review agent (model unrecorded). Fixes by `wf-v24-c`. | Unrecorded | Review logged at 10:14 (1 P1, 5 P2, 12 P3). `4648f21` at 10:33, `21b6a56` at 10:54. |
| T24-PKG | Packet builder and tester 2.4; S1 and S2 test packages | T24-S1 (S2 cho V20–V22) | `wf-v24-pkg` / `claude/onecrew-2.4-pkg` (create 09:06 from `1c81f5d`) | No writes | `1cc0940` 09:16; S1 09:16 package, check 09:17–09:31 (19/19), test script 09:32–09:44; `281747a` 09:32; `0c94f9a` 12:13; S2 12:13 package, check 12:13–12:18 (22/22) |
| T24-U1-DL | U1 for root limit test | T24-INT | `wf-v24` | No writes | probe red 12:40–12:42; blue 12:45–12:47; `7767982` 12:47 |
| T24-INT | Integrated regression and integration | all tasks on | `wf-v24` | No writes | `ba42e22`, `65ef023` 11:01 (72 OK, 11:01–11:04); `bde505b` 12:40; two parallel turns on `bde505b`: 2.4 12:41–13:20 (170/170), affect module 12:41–13:34 (448, 1 skip) |
| T24-FINAL | End package, one-time gate 2.2, handover records | T24-INT | `wf-v24-pkg` (included in `claude/onecrew-2.4` by dispatcher) | No writes | Steps V23–V25 `a039d1f` 13:02; modify the limits and `ships_paging` `d9d3075` 13:20 (merge into `d5f0815`); snapshot `61862e6` (`2.4.0.dev2`) 13:34; build, verify 25/25 and test the script `DAT`/0 13:34–13:45; gates 2.2 13:46:05–16:39:35 on `61862e6`: 286/286 checks execution, `refused` only for the 23 empty spaces to be verified against dev10 (BAO-CAO-2.4 §4) |
| T24-CX-F1 | Codex F1 (P1): vev identity from file contents and vev creation landmark, no running before static check; `support cleanup --venv` | T24-FINAL | `wf-v24` / `claude/onecrew-2.4` | No writes | Red 21:22 on `953096a` (`s2/red-953096a.txt`); `58cfb24` 21:53 (code); `0af3482` 21:53 (docs); Round 2: `7253969`, `a7964a3` 22:55; Round 3: `9c2600a`, `550f40a` 23:53; Round 4: `f171ac9`, `daa3caa` 01:04 (02/11); Round 5: `bb19222` 01:29 (02/11); Review for Round 2: 22:11 (P1 3, P2 5, P3 5); Review for Round 3: 23:05 (2/3/4); Review for Round 4: 00:02 (2/2/4); Review for Round 5: 01:09 (0/1/4) |
| T24-CX-F2 | Codex F2 (P1): Decisions regarding transfer/retreat are related to the data that has been practiced. There are windows for both directions of transfer. Violations are not considered to be dead ends. The claims have a time limit. | T24-CX-F1 (along with `hotfix.py`) | `wf-v24` / `claude/onecrew-2.4` | No writes | And also the commits and reviews from T24-CX-F1 (one round of corrections for both findings). |
| T24-CX-F3 | Codex F3 (P2): It checks all input sequences. It never defaults to `publish`. The attempt to generate the sequence is taken from the list. | T24-FINAL | `wf-v24-a` / `claude/onecrew-2.4-a` | No writes | Red 21:44 (`b/red-test_v24_b_review2-12-953096a.txt`); `3bc739e`, `3cf5b30`, `155ed60` 21:46; Review 21:57 (P1 1, P2 0, P3 4); P1-1: `8ed6040` (red), `8424336`, `31baabf` 22:26; Review again 23:13 (0/0/4); Round P3: `5b24fca`, `d2f1c5f` 23:25 |
| T24-CX-F4 | Codex F4 (P3): Synchronization of reports, contracts, limitations, and wiki-related activities with dev3. Steps involved: V26–V28. Integration process. Snapshot `2.4.0.dev3` | T24-CX-F1, -F2, -F3 | `wf-v24-pkg` / `claude/onecrew-2.4-pkg` (Documents for parts 1 `9e9de4d` 21:06 in `claude/onecrew-2.4`) | No writes | `9151e86` 22:16 (V26–V28), `576ba00` 00:13 (review with `fe495c1`); combine `da9c913` 21:56, `830af1a` 22:56, `fe495c1` 23:53, `34709d5` 01:05; snapshot `5a7a8ef` 01:30 (02/11); documentation for part 2 (this commit); packages and gates for dev3 are not available yet (§7) |

<a id="7-nhật-ký"></a>

## 7. Diaries

| At (01/11) | Task | Evidence |
|---|---|---|
| ~02:10 | Instructions to the user: Take over and complete 2.4-S1/S2/A/B/C. | Chat with Claude Code; excerpt from the beginning of the file. |
| ~02:15 | Observe the resources that are currently in use; keep track of the hooks SHA256 `884335df…` | §1 |
| 02:15–07:54 | There are no commits or logs available for 2.4. The log file does not indicate any reasons for this. | `git reflog` – Creating a directory now. |
| 07:54–08:04 | T24-0: worktree `wf-v24`, directory `D:\OneCrewRuns\v24`, version `2.4.0.dev1`, U1 PIN-1 | `5c34f4a`; `u1-pin-red`, `u1-pin-green` |
| 08:01 | Different version changed the real ledger hook (SHA256 `23ec9033…`); no conflict | §1, `913e798` |
| 08:08–08:09 | Three maps that can be reused: S, A/B, C | `D:\OneCrewRuns\v24\design\map-*.md` |
| 08:11 | Create worktrees A and C from `5c34f4a`. | `git reflog` |
| 08:20–08:54 | S1: Red test 27/28 → Code → Instructions | `s1-red`; `97306c9`, `1c81f5d` |
| 08:29–08:42 | C: Red test result for step 4 → `execution_mode`, card step 0, `engine measure` | `c-case4-baseline5c34f4a-red`; `a303713` … `a67bb19` |
| 08:30–09:35 | A: Test Red 16/17 → `source_tools` → sa12 → Guidance | `v24a-red`; `909b757` … `26a86e7` |
| 09:06–09:44 | Package construction/verification; test package S1 (code `1cc0940` = S1 before modification of the review) 19/19. Test script: verification of 19/19, first task 23/23, alpha phase 5/5. | `D:\OneCrewRuns\v24\pkg-trial\logs\verify-trial1.txt`, `thugoi-trial1.txt` |
| 09:21 | Review S1: P1 1, P2 7, P3 14 | `D:\OneCrewRuns\v24\review-s1\review-s1.md` |
| 09:52 | Repair S1-R01…R08, and P3a–e. | `b6b300c` |
| 09:16–10:24 | S2: Red test 16/16 → `hotfix.py` | `s2-red`; `8577db4` |
| 10:14 | Review C: P1 1, P2 5, P3 12 | `D:\OneCrewRuns\v24\review-c\review-c.md` |
| 10:19–10:54 | Probe review of C turned out to be a test result (red 20/23) → corrections for C-R01…R18 | `c-review-red-a67bb19`; `4648f21`, `21b6a56` |
| 10:56–11:31 | B: Red test results 11/13 → `working_context` → sb04 on the wheel | `v24b-red`; `ab59b54`, `0609eef`, `58b863f` |
| 11:01 | Merge bundle branch (`ba42e22`) and branch C (`65ef023`); regression after merge 72 OK | `merge-c-65ef023` |
| 11:03 | Review A: P1 1, P2 3, P3 9 | `D:\OneCrewRuns\v24\review-a\review-a.md` |
| 11:13–11:27 | Probe review: A becomes a test result (red 14/17) → fix A-R01…R13 | `v24a-review-red`; `dd3e2c4`, `cb42bfa` |
| 11:21 | Review of S2 and the revised version of S1: P1 5, P2 7, P3 9 | `D:\OneCrewRuns\v24\review-s2\review-s2.md` |
| 11:36–12:04 | The review for S2 is not complete yet. (12/12 is broken, and the system is being repaired right now). So, we need to fix S2-R01…R12, and also S1-R21/R22. | `s2r-h1`; `58c740d` |
| 12:13–12:18 | Steps V20–V22; Test package S2 (code `0c94f9a`) 22/22 | `D:\OneCrewRuns\v24\pkg-trial\work-verify-s2\verify-report.json` |
| 12:14 | Review of version B and the revised version A: P1 1, P2 3, P3 7 | `D:\OneCrewRuns\v24\review-b\review-b.md` |
| 12:16–12:31 | The probe review of B turned out to be a test result (red 7/21). Therefore, corrections need to be made to B-R01…R08. 11 modules met the requirement of `c5b78e9`. | `v24b-review-red`; `4eb72bf`, `c5b78e9`; `aff-*-br` |
| 12:40 | Merge A/B (`bde505b`): all milestones on one branch | `bde505b` |
| 12:40–12:47 | The test of the 4/4 root is broken under load on `bde505b`. → U1 DEADLINE-1 → 2/2. And the module 4/4 is functioning properly. | `probe-mv.json`; `deadline-*-dirty`; `7767982` |
| 12:41–13:34 | Integrated regression analysis on `bde505b`: 170/170 test 2.4 (completed at 13:20). 448 tests were conducted across 34 modules 2.2/2.3. Of these, 447 tests were successful, 1 test was skipped, and 0 tests failed (completed at 13:34). | `int-v24-bde505b`, `int-aff-bde505b` |
| 13:02 | Steps V23–V25 (A, B, C); boundaries A/B/C; summary | `a039d1f` |
| 13:20 | The S1 limit is rewritten according to the current code. `ships_paging` reads from `py-modules`. README clearly states that the package `pkg-trial` is a test version of the tool. | `d9d3075` is combined with `d5f0815`. |
| 13:34 | Final Snapshot `61862e6`: Version `2.4.0.dev2` (Only the version and CHANGELOG have changed compared to `d5f0815`). | `61862e6` |
| 13:34–13:45 | Package `D:\OneCrewRuns\v24\pkg\onecrew-2.4.0.dev2-beta` (wheel `383df81d…`, `SHA256SUMS`, 62/62); check from package 25/25 (13:34–13:39, idle machine); try script `DAT`/0 (13:39–13:45); run again with the same directory → code 2 | `pkg-build-2.4.0.dev2`, `pkg-verify-2.4.0.dev2`, `pkg-wrapper-2.4.0.dev2`, `pkg-wrapper-2.4.0.dev2-reuse` |
| 13:46:05–16:39:35 | Gate snapshot 2.2 on `61862e6`. It runs alone: 286/286 checks that the execution is successful. 2,097 tests are successful (0 failures, 0 expected failures). `refused` Only 23 empty spaces were checked. It’s the same as dev10. Kit-guard `ok` | `gate-snapshot-61862e6`, `gates-tmp\wf-snapshot-gate-20261101-61862e6\gate\decision.json` |
| 14:08:57 | The hook list has been changed a second time due to another session. There are additional copies of `signsdk-dev10-thu-20261101`. It’s not the 2.4 session. It cannot be restored. | §1 |

<a id="review-codex-vòng-1-trên-dev2--dev3-0111-2055--0211"></a>

### Review Codex Phase 1 on dev2 → dev3 (01/11 20:55 – 02/11)

Now, take the values from `git log --date=format:%H:%M` from `wf-v24-pkg`. Also, save the report and log files in `D:/OneCrewRuns/v24/codex-r1/` and `D:/OneCrewRuns/v24/logs/`. The “Time” column indicates the time of day.

| Time | Task | Evidence |
|---|---|---|
| 01/11 ~20:55 | Master directive: correct 2 P1 (F1 runtime corrected still via identity, F2 rollback taking milestone after rehearsal), 1 P2 (F3 `INPUT_DEPTH=3`), 1 P3 (F4 report/limit wrong or old) from Codex review round 1 on `2.4.0.dev2` (code `61862e6`, document `953096a`) | chat Claude Code; probe Codex `D:/OneCrewRuns/codex-v24-progress-29e140be/` |
| 01/11 21:03–21:12 | Table of findings → Experimental results → Expectations; Recreating the baseline `953096a`: `rollback_probe` leads to `rolled_back`, with `data_changed_since_drill true` involved; `depth_probe` and `chain_integration` lead to `E publish`. | `codex-r1/plan.md`; `baseline/rollback_probe-953096a.json`; `b/probe-before-953096a.txt` |
| 01/11 21:06 | F4 part 1: gate number `61862e6`, 447+1 skip, `limits-s2` | `9e9de4d` |
| 01/11 21:22–21:46 | Red tests at baseline: S2 – 20 tests (16 failed, 1 error); B – 12 tests (10 failed, 2 errors) | `s2/red-953096a.txt`; `b/red-test_v24_b_review2-12-953096a.txt`; `3bc739e` |
| 01/11 21:46–21:53 | F3 edit and docs; F1/F2 edit and docs; merge | `3cf5b30`, `155ed60`; `58cfb24`, `0af3482`; `da9c913` 21:56 |
| 01/11 21:57 | Independent review of F3: P1 = 1, P2 = 0, P3 = 4. (P1-1: If a node attempts to receive data from another node, then the attempt fails.) | `review-b/review-f3.md` |
| 01/11 22:11 | Independent Review S2 r2: P1 3, P2 5, P3 5 | `review-s2/review-s2-r2.md` |
| 01/11 22:13–22:16 | V26–V28 package steps written; all three FAIL on dev2 package | `9151e86`; `pkg/v26-on-dev2.txt`, `v27-on-dev2.txt`, `v28-on-dev2.txt` |
| 01/11 22:26 | F3 P1-1: Red test on `155ed60`. Need to be corrected. (All attempts are taken from the log.) Documents. | `8ed6040`, `8424336`, `31baabf` |
| 01/11 22:55–23:22 | S2 Phase 2: This is the stage where the environment is created, and it’s necessary to conduct tests before proceeding. Any violations can be corrected. The claims have a limited time limit. This stage includes `830af1a`. Integrated regression analysis is performed for 2.4 and 228/228 (22:56:30–23:22:36). | `7253969`, `a7964a3`; `logs/reg-int-v24-830af1a.txt` |
| 01/11 23:05 | Independent review S2 r3: P1 2, P2 3, P3 4 | `review-s2-r3/review-s2-r3.md` |
| 01/11 23:13–23:25 | Review of F3: P1 0, P2 0, P3 4; P3 round of F3 | `review-b-r2/review-f3-r2.md`; `5b24fca`, `d2f1c5f` |
| 01/11 23:53 | S2 round 3: No dead ends. There are windows between the beginning and end of each file hook. There is no continuation of the venv without a starting point. Each window has its own venv. `fe495c1` combined together. | `9c2600a`, `550f40a` |
| 01/11 23:54 – 02/11 00:29 | Integrated regression 2.4 on `fe495c1`: 238/238, 0 skip | `logs/reg-int-v24-fe495c1.txt` |
| 02/11 00:02 | Independent review S2 r4: P1 2, P2 2, P3 4 | `review-s2-r4/review-s2-r4.md` |
| 02/11 00:10–00:13 | V26–V28: Check with `fe495c1` (it’s a rollback command; venv has been updated for corrections). FAIL on the dev2 package has been successfully deployed from `fe495c1`. | `576ba00`; `pkg/v26-on-dev2-r2.txt` … `v28-on-dev2-r2.txt`; `D:/OneCrewRuns/v24 thu v2x fe495c1` |
| 02/11 01:04–01:05 | S2 round 4: `cleanup --venv` is on the correct path. Two types of directories are involved. Check them all in one read. There’s a rule regarding blocking the owner. Combine `34709d5`. | `f171ac9`, `daa3caa` |
| 02/11 01:09 | Independent review of S2 r5: P1 0, P2 1 (`--ven` is within the allowed range), P3 4 | `review-s2-r5/review-s2-r5.md` |
| 02/11 01:29 | S2 round 5: `allow_abbrev=False`, rule blocks all options starting `--v`; module S2 has 183 tests, 1 failure pre-existing (`test_g2_install`) | `bb19222`; `s2/round5-green.txt` |
| 02/11 01:30 | Snapshot `2.4.0.dev3` (version and CHANGELOG) | `5a7a8ef` |
| 02/11 (document) | §8 Reports, §6–§8 Contracts, `limits-final.md`, wiki | commit "2.4 docs: Codex round 1 (F1–F4) section ..." |
| None yet | Package `onecrew-2.4.0.dev3-beta` (28 steps), check from package, test script | <!-- v24:dev3-pkg --> |
| None yet | Gate 2.2 and regression 2.4 on `5a7a8ef` | <!-- v24:dev3-gate --> |

<a id="review-codex-trên-dev3--dev4-0211-claude-opus-55-tài-khoản-mới"></a>

### Reviewing Codex on dev3 → dev4 (02/11, Claude Opus 5.5, new account)

| Time | Task | Evidence |
|---|---|---|
| 02/11 ~01:55 | Master directive: fix 1 P1 (badbytecode running before rejected) and 1 P3 (document in dev3 package out of sync). Takeover from wiki, `wf-v24-pkg` HEAD `7e61b46` (document after `5a7a8ef`), no 2.4 checks are running | Codex proof `D:/OneCrewRuns/codex-dev3-review-c2a9a088/` |
| 02/11 02:03 | Negative control P1 on real venv: 7/8 red on `7e61b46` | `logs/reg-p1-bytecode-red-7e61b46.txt` |
| 02/11 02:04–02:06 | Fixing P1: (`identity` stops before `entry_run`). The old runtime occurs when going back. 8/8 is green. | `logs/reg-p1-bytecode-green-p1fix3.txt` |
| 02/11 02:09–02:10 | V30, V29 written; both FAIL on dev3 package | `logs/pkg-red-dev3-V30-s2-docs.txt`, `pkg-red-dev3-V29-s2-bytecode.txt` |
| 02/11 02:20:51 | The hook list has actually changed: there’s an additional entry for `d:\tamnt\workspace\1.vimes\9.signsdk\sources\signsdk` → `D:\OneCrewRuns\projects\signsdk-9SignSDK\state-23` in another session. The number of times 2.4 is recorded as `tmp-int\lad`, and the last recording is 01:26. It cannot be restored. | `logs/reg-v24-all-p1fix3.txt` (hash before/after) |
| 02/11 02:38–02:43 | `test_v24_s2_installed` broken (the fix doesn’t change the version from dev3); fixed the tests; updated the list of caches through stdin (the old tempfile directory of the process). 12/12 | `logs/reg-s2-installed-fix-stdin.txt` |
| 02/11 02:43 | Commit `0b4f539` (P1), `704857c` (P3 + V29/V30), snapshot `4f03e54` (`2.4.0.dev4`); `claude/onecrew-2.4` fast-forward | git |
| 02/11 02:43–03:18 | Recurrence 2.4 on `4f03e54` is clean 259/259. The dev4 package is 30/30. The test script is DAT. The hash value is 62/62. | `logs/reg-v24-all-4f03e54.txt`, `logs/pkg-*-2.4.0.dev4.txt` |
| 02/11 03:10 | Codex probe on wheel dev4: `marker_created false`, `entrypoint_exit null` | `D:/OneCrewRuns/v24/codex-probe-dev4b/bytecode-result.json` |
| 02/11 03:18–06:02 | Gate 2.2 on `4f03e54` (runs alone): 286/286 checks that the execution is successful; 2.097/2.097 tests; 0 skips. `refused` is only checked because there are 23 empty spaces that need to be verified, just like in Gate `61862e6`. | `logs/gate-snapshot-4f03e54.txt`, `gates-tmp/wf-snapshot-gate-20261102-4f03e54/decision.json` |

<a id="review-codex-trên-dev4--dev5-0211-claude-opus-55"></a>

### Review Codex from dev4 → dev5 (02/11, Claude Opus 5.5)

| Time | Task | Evidence |
|---|---|---|
| 02/11 ~07:15 | Instructions: Close P1 rollback (the bytecode is replaced after the execution step in the read/listing/partitioning phase). Complete the local checklist. The new beta version is ready. HEAD `a0ac49d` are clean in `wf-v24-pkg` and `wf-v24`. No runs are currently in progress in 2.4. | `D:/OneCrewRuns/codex-dev4-review-af11587c/` |
| 02/11 07:26–07:32 | Negative control via real caller `_rollback`; 4/14 red on `hotfix.py` dev4 (marker). Exposed same class: terminal `PYTHONPATH` as step for reading onecrew ledger intake | `logs/reg-p1rb-red-final-a0ac49d.txt` |
| 02/11 07:31 | Fix (`checked_run` for all vev programs checked), 14/14 | `logs/reg-p1rb-green2-p1rb-fix1.txt` |
| 02/11 07:32–07:47 | S2+ documentation 93/93; V31 FAIL groups on dev4 package | `logs/reg-s2-group-p1rb-fix1.txt`, `logs/pkg-red-dev4-V31-s2-rollback-bytecode.txt` |
| 02/11 07:48 | Commit `ad3b970` (P1), snapshot `387d3cb` (`2.4.0.dev5`, V31, Document); `claude/onecrew-2.4` fast-forward | git |
| 02/11 07:48–08:22 | Regression 2.4 on clean `387d3cb` 265/265; dev5 31/31 package, script test DAT, hash 62/62 | `logs/reg-v24-all-387d3cb.txt`, `logs/pkg-*-2.4.0.dev5.txt` |
| 02/11 ~08:15 | Codex probe on wheel dev5 (clean vev, path with spaces): `marker_created false`, `marker_after_classifier false` | `logs/codex-probes-dev5.txt` |
| 02/11 08:22–11:27 | Gate 2.2 on `387d3cb` (running parallel to the hotfix package 2.3 at 10:17). 286/286 checks for successful execution; 2.107/2.107 tests. 0 skips. `refused` There are 23 issues that overlap with each gate in dev4. | `logs/gate-snapshot-387d3cb.txt`, `gates-tmp/wf-snapshot-gate-20261102-387d3cb/decision.json` |

<a id="8-quyết-định-vượt-quyền-và-điều-cần-codex-hay-chủ-sở-hữu"></a>

## 8. Decide what is beyond the rights and what is needed by Codex or the owner

- **Do not release 2.4.** Do not push branches, do not tag, do not publish any 2.4 package; do not upgrade the runtime currently in use (`%LOCALAPPDATA%\OneCrew`, venv and real hook); do not read/write `state-v2-real`. Release is the owner's decision after Codex review.
- The model hasn’t been actually run yet. All the evidence uses `claude` as a fake value (`tests/v23_fake_claude.py`), and the results are provisional. The real worker uses the correct protocol to read the input data, understands the delta, and makes the correct decision at step 0. This hasn’t been proven yet.
- **Expanding the contract schema:** The lock is optional `authority.read` (authority.py). This unlocked contract remains unchanged. However, this contract with a lock has been rejected by 2.3 (`authority: unknown fields read`). Therefore, it needs to be sent back to 2.3. A root is required to handle this situation. It’s necessary to check whether this contract needs to be changed in order to allow the host to proceed with it.
- The “Task neo `support:records`” is currently in an old version. The wheels 2.2.0.dev18 and 2.3.0.dev10 are actually running on `plan show`, `compat scan`, and `notifications pull`. This is recorded in the log with the timestamp S1 (`test_v24_s1_oldreaders`); also, it’s recorded in the review-s2 P3b. What hasn’t been checked yet is the old version of the log, which records timestamps S2 (`support.install_*`), `knowledge.delivered`, and `workflow.mode`. The old tool v1 lists “Task neo” as a job (S1-R14).
- The default password for reports is S1-R08. The reviewer noted that this password is determined based on the content, version, and images of the report (§4). This decision is made in accordance with technical requirements. However, this decision is not yet final.
- **Capability `execution-mode` in the fixture:** 7 tests 2.3 are used to create roots using `list(namespaces.CAPABILITIES)`. These tests run along the path 2.4-C (C-R17). The path without this capability is maintained using separate tests and `OptIn`. The tests 2.3 are not modified.
- **Two narrowly scoped U1 grants on branch 2.4** followed section 6 of the 1 November directive. `U1-20261101-V24-PIN-1` covers one version regex in `tests/test_g1_core.py`. `U1-20261101-V24-DEADLINE-1` covers the deadline window measured from a named run in `tests/test_wf_metered_verifier.py`. All assertions and the runtime guard remain in force. These were the only U1 grants. The template pin `2.2.0.dev3` in `test_g2_install` was left intact.
- **Version:** There are two test packages along with `2.4.0.dev1`. They differ from §2 in that “each alpha package increases by N”. The delivered packages are `2.4.0.dev2` (`61862e6`). The two packages `2.4.0.dev1` within `pkg-trial` are test versions of the tool itself; they are not delivered.
- **Required Codex or owner:** A review of the final package (list of risks in the submitted report); decisions regarding issuance; testing in a real-world environment; acceptance of the results. No reviews or acceptances are recorded during this phase.
- In Codex 1 on dev2 (02/11), there were no new issues that required action beyond what was within the scope of this phase. All four issues were resolved within this phase. The tasks related to the owner remain unchanged: Codex review dev3; decisions regarding pushing/tagging and releasing; final approval. The tests in `test_g2_install` (and `2.2.0.dev3`) still have issues, and there is no U1. The new errors in the code 2.4 are never reported as being outside the scope of this phase.
