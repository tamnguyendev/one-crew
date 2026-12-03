<a id="onecrew-23--hợp-đồng-triển-khai-truy-vết-và-kiểm-chứng"></a>

# OneCrew 2.3 — implementation contract, traceability and verification

Claude (Opus 5.5), the implementation lead, prepared this record on 28 October 2026 under the user’s instruction in Claude Code to take over and complete OneCrew 2.3, including A1, A2 and B. Scope comes from §0.2 of `outputs/onecrew-as-qc/ROADMAP.vi.md` (Codex update of 28 October), design §§2.4c, 2.4d (MEM-01…05), 2.5, 4 (L1, L2) and 7, and the Claude handover. This is an execution record. It leaves the roadmap and the definitions of done for the 92 beta tasks intact and does not add to that count.

<a id="1-baseline-và-cách-ly"></a>

## 1. Baseline and isolation

| Item | Value |
|---|---|
| Code baseline | `34eb7c4` (2.2.0.dev18). The 2.3 branch starts at documentation commit `95bb7a6`, whose code is byte-for-byte identical to `34eb7c4`. |
| Worktree / branch | `D:\TamNT\Workspace\11.OneCrew\wf-v23`, `claude/onecrew-2.3`. Local through dev6. At release, dev7 was pushed to `origin` with its tag (§10.5). |
| Preserved beta | Clean `wf-codex` checkout at `95bb7a6`, package `D:\OneCrewRuns\wf-handover-34eb7c4-hs2`, wheel `0346577e…07323ef9bd2`. |
| 2.3 run directory | `D:\OneCrewRuns\v23\` for the venv, fixture project, state root, temporary files and package. Auxiliary tools in `D:\OneCrewRuns\wf-dev-tools\v23\`. |
| User configuration | Every `init`, hook and test command uses `LOCALAPPDATA`, `APPDATA` and `TEMP` scoped to its test process. No machine-wide variables change. |
| Version | Prerelease `2.3.0.devN`. Dev1 is the A1 package. Later builds cover A2, B and the final package. |

At startup on 28 October around 13:40, the live OneCrew host (`pythonw -m onecrew.host run`, PID 6804), other Claude/Codex sessions and KiroCrew were observed only. None was stopped. The real `state-v2-real` ledger was neither read nor written.

<a id="2-phân-loại-tái-sử-dụng-trước-code"></a>

## 2. Reuse assessment before implementation

| Capability | It’s true… (already read) | Classification | Additions |
|---|---|---|---|
| Sourced knowledge base with label, 2 scopes | `onecrew/v2/context.py` (`add`, `observe`, `retrieve`), class A event `context.entry` | Present, used directly | payload adds optional fields (applicability, visibility scope, replace/derive); no new table, no new kind |
| The lessons have been reviewed and corrected. The root guard has been removed. | `onecrew/v2/lessons.py` (`record`, `withdraw`, `refine_context`, `_still_open`) | Already implemented, integration missing | Reuse it through the root of the project; retrieve it from the derived version. |
| The data page contains offset/next/eof. It doesn’t intersect with JSON. | `onecrew/paging.py` (v1) | Yes, there is a lack of packaging. | Put it into the wheel (only depends on `ledger`); use it to cut long entries. |
| The package has revision/provenance. It refuses to be recorded according to the old context. | `onecrew/entry.py` (v1) | Already implemented, reuse its semantics | The knowledge package includes revisions. It is updated along with the base data. However, there are discrepancies between the base data and the actual situation. These discrepancies are not addressed. |
| Summary: No verification of meaning. | `onecrew/conversations.py` `summarize` (v1: `event_ids`, `covered_seq`, `semantic_verification=unverified`) | Already implemented, reuse its semantics | Summary of knowledge held by `derived_from`. The label does not indicate any higher level of knowledge compared to the source. No conversations are included in this summary. It depends on the module v1 outside of the wheel. |
| Don’t worry about the results of the green tests. | `onecrew/v2/incidents.py` `finalize` | Already available | `cause` = Not established yet, when only the green test is performed. |
| Assign the task to the worker who has the receipt. | `onecrew/common_executor.py` `NativeExecutor.prepare/finish`, receipt `native-node-receipt` | Already implemented, integration missing | The knowledge package is included in the prompt. The blob package is included in the receipt. It’s necessary to check the usage declarations. |
| Assign context properly, without losing any authority during compression. | `onecrew/owned.py` `_fit_work` (v1) | Already implemented, reuse its semantics | The mandatory items should not be cut off secretly. If the limit is exceeded, then stop before calling the model. |
| Controlled experiments under the same conditions | `onecrew/evaluation.py` `replay/compare` (v1), `onecrew/evaluation_core.py` | Already implemented, integration missing | Is it a condition for using Wiki? |
| Resume pack for the new session | `onecrew/v2/resume_pack.py` | Already available | Display the knowledge package along with the same selection set. |
| Cleanup/Continuation of (2.3-B) | process_core, host, managed_executor, Control, recovery | Individual survey: `D:\OneCrewRuns\v23\survey-B.md` | According to the survey results |

No memory store, ledger, router, scheduler, or second engine is created. Wiki serves as a presentation/access layer. ledger/Control is responsible for maintaining the rights and state of the system.

<a id="3-thiết-kế-đã-chọn-tóm-tắt-chi-tiết-trong-docstring-module"></a>

## 3. Selected design (see module docstrings for detail)

- **Canonical knowledge sources.** Read (1) project Markdown wiki pages, by default under `docs/wiki/` and configurable via `wiki.paths` in `.onecrew/config.json`, and (2) ledger entries of type `context.entry` and `learning.lesson`. For directories outside the repository, pin the SHA-256 digest and store delivered content as a blob. One reader normalizes both sources into the same entry model. A wiki page exported from the ledger carries `ledger_id` and `derived_from`. On reread, the ledger state prevails, so a copied page cannot revive a withdrawn entry.
- **Authority.** Enforce the project boundary and existing `general` rules. Working memory marked `root` is visible only to that root. Other roots in the same project can read a `project` entry only if all its file sources lie within the consumer’s readable scope (the node’s read and write scopes combined).
- **Applicability (MEM-01).** A changed source blob, including an uncommitted change, a condition known to be false, or a condition that cannot be checked disqualifies an entry as a current fact. Mark it `recheck` (lead) or `not_applicable` (history). A refuted entry whose source changes reopens as a lead. There is no blanket TTL. Unchanged entries can be reused immediately.
- **Selection and limits (MEM-04).** Score path overlap between applies_to or sources and the node scope, and keyword overlap with the goal, criteria and checks. Deliver mandatory entries first. If they exceed the cap, stop before calling the model and record that execution did not start. List omitted optional entries with a reason, total and continuation pointer.
- **Reading more.** The CLI supports `onecrew wiki read --cursor`. A native worker returns `knowledge.requests` with `continuation` so its next invocation receives exactly the requested entries.
- **Delivery evidence.** The `knowledge-package` blob contains the exact text put in the prompt. The node receipt records its blob key, delivered IDs and character count. No new event kind is introduced.
- **Checking use.** The worker declares `knowledge.used/rejected`. The core verifies that each declared ID was delivered, required entries were acknowledged and leads were not cited as facts. The receipt stores `knowledge_use`. This is a structural check. The node’s own checks establish correct behavior.
- **A2 evidence-backed writes.** Record `context.entry` with `evidence.status`, `verified_property`, `cause`, `visibility`, `conditions`, `supersedes`/`withdraws`, `derived_from` and `base` at the point where evidence exists. A worker assertion remains an observation or hypothesis until a check verifies it. Preserve both versions as a conflict if a write uses an outdated base. Do not write to a closed root. Record a sourced correction on an authorized open root.

<a id="4-requirement--tái-dùng--task--testcase--bằng-chứng"></a>

## 4. Requirements, reused components, tasks, tests and evidence

The “Evidence” column represents the number of times the code was executed at the end. `bba3da6` (The measurements above) `4182ee5`, along with the code): log 2.3 = `D:\OneCrewRuns\v23\logs\final-bba3da6-v23.txt` (Every module) `tests/test_v23_*` + `test_g1_core` + `test_wf_r7_t51b` + `test_wf_r03a_executors`: 154/154); measurements within `docs/v23/evidence/` mang id commit.

After reviewing Codex on day 28/10 within package `2.3.0.dev2` (§7), the final code is `6a8421d` (package `2.3.0.dev3`). The table below contains evidence from dev2. Additional evidence for A1-R3, A1-R4, A1-R9, A1-R10, A2-R5, A2-R6, A2-R8, and PK-R1 can be found in §7. The results of the package and gates are shown in `BAO-CAO-2.3-DEV3-2026-10-29.vi.md`.

| Req | Requirements (abbreviated from instructions + design) | Reuse | Task | Test case / negative control | Evidence |
|---|---|---|---|---|---|
| A1-R1 | The source of this information comes from tasks and revisions. | context.retrieve, snapshots | T23-A1-1 | KA-01 The source/revision/blob field is present for all items. KA-02 The wiki page has been updated to a new revision. | KA-01, KA-02 (`test_v23_a1_knowledge`) — log 2.3; V4 package (receipt of the package) |
| A1-R2 | According to consumer rights; no disclosure of root/project is required. | context scopes, namespaces | T23-A1-1 | KA-03 No other projects found. KA-04 Sources outside the read-only scope were not accessible. KA-05 The root directory itself cannot be moved to another directory. | KA-03…05; T51b rebuilt into 4/4 (`test_wf_r7_t51b`); review of r1 p03/p05, r3 R3-1 — logs 2.3; package V5a |
| A1-R3 | The level of relevance + context constraints; no silent constraints involved | Owned._fit_work (Semantic meaning) | T23-A1-2 | KA-06 >200 unrelated items do not cause the old mandatory items to be removed. KA-07 Mandatory items that exceed the limit are stopped before the model is updated. KA-08 The option with the list is removed, along with the total count. | KA-06…08; Review r1 p13a/p13b/p18 — Log 2.3; Package V5c (stopped before the model, fake 0 times) |
| A1-R4 | History ≠ applies to the present; it needs to be re-evaluated when the sources/conditions change. | context._stale_reason, lessons.refine_context | T23-A1-2 | KA-09 Refuted with a changed source → Source is not valid. KA-10 The source remains unchanged, but the configuration/dependencies have changed → Not used as a valid source. KA-11 The conditions have not been verified yet → Source is not valid. KA-12 Nothing has changed → Reused, no further verification needed. | KA-09…12; review r1 p12/p19/p24 — log 2.3; V5b package (lead/recheck) |
| A1-R5 | The text continues when there is a lack of text to read. | paging v1 | T23-A1-3 | KA-13 The pointer points to the next page. It doesn’t stop working when there’s still more to go. KA-14 The source becomes the old pointer, causing it to lose its effectiveness. KA-15 The worker requests the item that was removed. It will receive the correct item next time. | KA-13…15; review r1 p14/p15 — log 2.3 |
| A1-R6 | The gateway supports adapters. Records of the actual transactions are stored as evidence. | NativeExecutor, receipt | T23-A1-3 | KA-16 The receipt points to the blob package that corresponds to the correct part of the prompt. KA-17 There’s an error in the wiki class. The source code is valid. However, the node still isn’t running. An error message is displayed. | KA-16, KA-17; `test_v23_a1_installed` (wheel installation, process Claude fake/real) — log 2.3; Package V4 |
| A1-R7 | It’s not considered correct to assume that reading has been done properly. | — | T23-A1-3 | KA-18 Using an ID that wasn’t assigned → violation of rules; KA-19 Using the given information as truth → warning; checks the nodes that are responsible for making decisions. | KA-18/19 — log 2.3; KE-01 `evidence/ke01-4182ee5.json` (`violations` of the actual model) |
| A1-R8 | Contrasts that are not wiki / wiki are correct / wiki are incorrect – old-fashioned. | evaluation v1 | T23-A1-5 | KE-01 involves 3 conditions together with task/input/acceptance/config. It includes the measured time, the context of the characters, the number of times it was repeated, and the number of times it was misused. The provider is actually available, and it’s recorded separately. | KE-01 `evidence/ke01-4182ee5.json` (Claude fake + Claude Code CLI real) |
| A1-R9 | Cost of obtaining information: measuring the costs involved in obtaining the necessary information. | context.retrieve | T23-A1-4 | KS-01 measures 1k/10k/50k items. There are multiple projects involved. The measurement values are recorded. No declarations are made until the measurement is completed. | KS-01 `evidence/ks01-scale-4182ee5.json` |
| A1-R10 | A package that can be installed without the need for a checkout process for the author’s machine v1/wiki | tests/wf_wheel, verify_package | T23-A1-6 | KP-01 Clean venv, `-I`. The path is outside the console. There’s some white space in the path. The origin module is located on the wiki page. KP-02 cp1252 console. | `test_v23_a1_installed` (2 tests), `test_g1_core` – log 2.3. Packages V2, V3, V6 |
| A1-R11 | A1 hasn’t updated the content on the wiki yet. | — | T23-A1-3 | KA-20 When running A1, it does not create or edit any wiki pages or new knowledge items. It only generates a receipt. | KA-20 – log 2.3; V4 protocol (`page_unchanged`) |
| A2-R1 | Record when there is evidence, without waiting for feedback or the end of the root process. | engine context hooks, incidents→lessons | T23-A2-1 | KB-01 It has been checked that there is a source code from before the completion of the root stage. KB-02 The role of the worker is merely to observe/assume certain assumptions. | KB-01, KB-02, KB-02b; review r1 extra 24/25/32/10b, r2 N3 — log 2.3; package V8 |
| A2-R2 | Project/general, scope, sources, status of evidence, conditions | context scopes, propose_general | T23-A2-1 | KB-03 The general doesn’t contain any specific details. The project doesn’t become a general on its own. | KB-03; review r1 p02/p11 — log 2.3 |
| A2-R3 | The summary isn’t very convincing. The green tests don’t prove the cause. | conversations.summarize, incidents.finalize | T23-A2-2 | KB-04 The summary has been repeated several times, yet it still hasn’t been finalized yet. KB-05 The source and verified/hypothesis haven’t been verified yet. KB-06 The copies from the same source don’t have any additional information added to them. | KB-04/05, KB-06; review r1 p04, extra 33b, r2 N1 — log 2.3 |
| A2-R4 | Revision/provenance; prevent loss of concurrent updates | ledger BEGIN IMMEDIATE, entry v1 | T23-A2-2 | KB-07 two processes write same target on old base → no version lost, conflict remains explicit | KB-07 (two process OS); review r1 p05–p08, r2 N13, r3 R3-3; CLI `test_cli_correction_after_a_withdrawal_uses_state_version` — log 2.3 |
| A2-R5 | The fixes/revisions take effect on the wiki/summary page when accessed next time. They don’t get restored from the sao/cache version. | lessons.refine_context | T23-A2-3 | KB-08 After summarizing S → root, S is no longer considered valid. KB-09 The wiki page that is generated contains L →, but L does not intersect with L. KB-10 The valid source verification still works. | KB-08/10, KB-09, NoResurrection; review r1 p22, extra 26, r2 N16 — log 2.3 |
| A2-R6 | Life cycle: collection, replacement, storage; not deleted ledger/receipt | — | T23-A2-3 | KB-11 The storage device does not shut down the power supply, nor does it resume the recovery process for the recovered items. The number of events/receptions does not decrease. | KB-11; CLI `test_record_history_summarize_withdraw_archive_export`; review r2 N2 — log 2.3 |
| A2-R7 | Root A is no longer needed. Now, root B is in charge. The new process can be managed independently. | lessons guard, resume | T23-A2-4 | KB-12 It’s required to have two processes on the wheel: two roots, separate budgets, no manual copying, no caching A. KB-13 Two nodes with the same root cannot be counted as one instance. | KB-12 + KB-13 (`test_v23_a2_installed`: two interpreters `-I`), two roots. B is created after A is completed. — log 2.3; Package V8 |
| A2-R8 | It cannot be read or disclosed outside of the rights granted to root/project. | context scopes | T23-A2-4 | KB-14 There is a lack of permissions to access the source. Project P2 is not visible. The root directory of A does not point to B. | KB-14; KB-12 narrow roots; review r2 N5/N19, r3 R3-1/R3-2 — log 2.3 |
| A2-R9 | Effective proof of the extension (recorded by oneself, then used with the root). | harness KE | T23-A2-5 | KE-02 Additional conditions for self-recording knowledge; recording the leading lines sai/chi costs | KE-02 `evidence/ke02-4182ee5.json` |
| A2-R10 | Keep the guard after the root is terminated. | lessons._still_open | T23-A2-1 | KB-15 The attempt to write to root A failed. Please try again from the currently open root. | KB-15; KB-12 (late rejection); review r1 extra 24 — log 2.3 |
| B-R1…R7 | Cleanup/Continued security management (L1) | According to the survey | T23-B-* | Design §7: Sections 1–7, 14, and 15 in the actual process. | `test_v23_b_takeover` (T1, T2, T3, T3b, T5, T6, T8, T9, Q4, F1–F5, F10, N1–N4, R3-1, R3-2), `test_v23_b_apply` (T7b), `test_v23_b_copy` (T10, Q6, khai executor), `test_v23_b_installed` – log 2.3; package V9; review B in 4 rounds (`D:\OneCrewRuns\v23\review-b*.md`) |
| PK-R1 | Per milestone: snapshot, version, artifact; verify from real wheel | build_package/verify_package | T23-PK-* | KP-03 guides install/hash; first task runnable; roll back to 2.2 per compatibility evidence | package `D:\OneCrewRuns\v23\pkg\onecrew-2.3.0.dev2-final`: verify from artifacts V1–V9 (`D:\OneCrewRuns\v23 thu final\verify\verify-report.json`), rehearse README; gate snapshot 2.2 on same commit (`(gate: xem BAO-CAO-2.3 §4)`) |

## 5. Task, dependency, timebox

| Task | Output is verified | Dependencies | Estimate | In fact/Note |
|---|---|---|---|---|
| T23-0 | Worktree/Individual directory; this contract applies to this directory. | — | 0,5 h | xong 13:45; ~0,2 h |
| T23-A1-1 | Shared reader (wiki + ledger), consumer authority | T23-0 | 2 h | done `4eb76b7` 14:59 (merged A1-1…3 into a single selection) |
| T23-A1-2 | Apply/Choose/Threshold | A1-1 | 2 h | xong `4eb76b7` 14:59 |
| T23-A1-3 | Giao qua NativeExecutor, receipt, verification of usage, continue reading, CLI | A1-2 | 2,5 h | xong `4eb76b7`/`22e596d` 15:11; corrected according to reviews r1–r4 to `9307ade` 18:21 |
| T23-A1-4 | Measuring the costs involved in retrieving items when the warehouse is full | A1-1 | 1 h | xong 15:53 (`ks01-scale-41ad32e`); Re-measurement on the final version `ks01-scale-4182ee5` 19:42 |
| T23-A1-5 | A harness that checks three conditions: a fixture + reality in terms of rights. | A1-3 | 2 h | xong 15:53 (`ke01-41ad32e`, 8 times Claude really); measure again `ke01-4182ee5` 19:46 (8 times) |
| T23-A1-6 | A1 test suite (2.3.0.dev1). It checks for artifacts. | A1-3, A1-4 | 2 h | Package `2.3.0.dev1` from time 16:08 to time `1077c7d`. Check 7/7. If errors are found during the review, then mark package A1 as unusable (BAO-CAO-A1 §9). |
| T23-A2-1…5 | Evidence recording, summary, simultaneous, retrieval, life cycle, ca 2 root | A1 | 7 h | xong `eb13cba` 15:38 … `e7a2aa9` 16:15; 4 rounds of reviews until reaching `9307ade` 18:21; ~3 hours |
| T23-B-* | According to the survey | T23-0 | 6–8 h | Individual agents: `wf-v23-b` `72b1b22` 17:39. 4 rounds of reviews until reaching `3c393d0` 19:29. ~5 hours |
| T23-PK-F | The last package 2.3Regression analysis, artifact checking, reports | All | 4 h | Replay 19:42–19:54; Package, check from artifact, gate: BAO-CAO-2.3 §4 |
| T23-CX-1 | P2-01: The package continues. `context retrieve` and `wiki history` make the same decisions as the knowledge package. | T23-PK-F | 2 h | `581fbca` 22:3x; The review process has been updated to `6a8421d`. |
| T23-CX-2 | P2-02: There are mandatory constraints related to reading limits, the order of names, and damaged pages. It’s necessary to keep the nodes in front of the model when it’s not possible to establish them. | T23-PK-F | 3 h | `581fbca`: Review score of 18 points → `989eb9c`, 10 points for r2 → `522a6c9`, 3 points for r3 → `6a8421d` |
| T23-CX-3 | P2-03: first task runnable with package alone (sample contract/node, command, path, rehearsal from package) | T23-PK-F | 2 h | dedicated agent (worktree `wf-v23-ft`): `263cd3b`; merge `ff8452b` |
| T23-PK-F3 | Package `2.3.0.dev3`: Regression, artifact checking (11 steps), practice README + first task, gate snapshot 2.2 | T23-CX-* | 4 h | BAO-CAO-2.3-DEV3 |
| T23-CX-4 | Review Codex dev3 P2: general ledger does not apply or cannot verify condition not appearing as truth in `context retrieve` | T23-PK-F4 | 2 h | `6a8e400`; negative control `tests/test_v23_codex_review_dev3.py`, V12 |
| T23-U1 | U1 is too narrow for 3 sticky notes 2.2. It has been modified to fit 2.3. The ownership rights have been granted in writing by 29/10. | — | 0,5 h | `26a51c5` |
| T23-PK-F4 | Package `2.3.0.dev4`: Regression, artifact checking (12 steps), practice README + first task, gate snapshot 2.2 | T23-CX-4, T23-U1 | 4 h | It’s still under construction and needs to be reviewed. More errors need to be identified. The process of reviewing and fixing these issues is still ongoing. |
| T23-CX-5 | Independent review of the revised version of T23-CX-4: F1/F1b (the general section has been replaced). F2/F3/r03 (The results of the evaluation for borrowing between records with the same ID). | T23-PK-F5 | 1,5 h | `9a2b453`; `tests/test_v23_review_dev4.py`; F4 (this item overlaps with the project). It’s still open. |
| T23-PK-F5 | Package `2.3.0.dev5`: Regression, artifact checking (12 steps), practice README + first task, gate snapshot 2.2 | T23-CX-5 | 4 h | BAO-CAO-2.3-DEV5 |
| T23-CX-6 | Codex review package `2.3.0.dev5`: P2-A script test, P2-B duplicate knowledge key between project, P2-C `.env.example`, P2-D `[S1][S2]` | T23-PK-F6 | 6 h | §9; BAO-CAO-2.3-DEV6 §2 |
| T23-CX-7 | Independent review of the revised version of T23-CX-6 (three rounds of review): R1–R15, D1–D8 | T23-PK-F6 | 4 h | §9; `D:\OneCrewRuns\v23\review-dev6\review-p2b.md` |
| T23-PK-F6 | Package `2.3.0.dev6`: regression, artifact inspection (14 steps), README walkthrough + first task + trial script, negative control on installed wheel, legacy data, gate snapshot 2.2 | T23-CX-7 | 5 h | BAO-CAO-2.3-DEV6 §5 |
| T23-WI-1 | `init` Creates or reuses the wiki in a safe manner (WI-01…05, KW-01…15); `onecrew --version` | §10.3 | 3 h | `33a4064` 21:57; updated according to the reviews from dev7 `1c0c0f4`, `89b01eb` 01:09 |
| T23-WI-2 | The first task that uses the wiki created by init is to create a directory, without copying any pages. | T23-WI-1 | 0,5 h | `7633bb6`, `2dc19e9` |
| T23-WI-3 | Package verification: V15 (init → wiki → reader); V16 (the execution of 2.2 allows the execution of 2.3 to continue). | T23-WI-1 | 1 h | `33a4064`, `7633bb6`; The test suite `7633bb6`: checks 16/16, README, 9/9. The first task stops at step `init` (line CRLF of PowerShell). → `2dc19e9` |
| T23-KN | KN-1…KN-4 | §10.4 | 1,5 h | `fb9a0b2` 22:07; review dev7 |
| T23-R15B | R15 B1, B2, B4, B6 (4 files of the same type `e432be2`) | §10.4 | 0,5 h | `f865ee2` 22:57 (Agent Sonnet), combined into `845c714` |
| T23-FX | FX-1…FX-4 | §10.4 | 3 h | `04ae80b` 01:18 (Agent Sonnet; 3 separate reviews by agents), combined into `4f6a707` |
| T23-DX | The source text has a trailing period. This is an error that dates back to the original writing. 2.2Seen during the process of doing it. FX) | T23-FX | 0,5 h | `1cc9419` 30/10 ~03:00; review with FX |
| T23-RFX | Fixed according to the verifier’s review: FX-R01 Hard link in the Git artifact. FX-R02 Checked. `ids` Empty. FX-R04 `(?i)`. FX-R05 The name isn’t in Unicode format. DX-R01 `./x`. DX-R02 The characters have a period at the end. | T23-RV7 | 1 h | `7a1ce5c` 03:41; FX-R03, R06, R07, R08 are now within the limits. |
| T23-RFX2 | Fix per re-review `7a1ce5c`: D-R01 milestone status, D-R02 approve plan, D-R03 junction, D-R04 real index, D-R05 `.onecrew` and subsequent identification, D-R06, D-R08, D-R09 | T23-RFX | 1 h | `376654d`; D-R07 becomes release note, clean filter becomes limit |
| T23-RFX3 | Fixed the following issues in order: `376654d`. E-R01 retains the results of the checks. E-R02 represents a junction. E-R04 has a long name. E-R05 selects the actual path to be used. | T23-RFX2 | 0,5 h | `726aacf` 05:17; E-R03 becomes a boundary. |
| T23-RFX4 | Fix it by checking `726aacf` and `3f3edb7` in turn: For F-R01, check that the path is correct. For G-R01 and G-R02, do the same. | T23-RFX3 | 0,3 h | `3f3edb7` 05:31, `0c6074f` 05:41 |
| T23-RV7 | Independent risk-based reviews: WI/KN for two rounds; FX and DX after merging them together. Then, `7a1ce5c`, `376654d`, and `726aacf` are reviewed again. | T23-WI-1, T23-KN, T23-FX, T23-DX | 2 h | `D:\OneCrewRuns\v23\review-dev7\review-wi.md`, `review-fx.md` |
| T23-RACE | The race `.onecrew` of the index is temporary when calculating artifacts. This can be seen from the first snapshot. | T23-PK-F7 | 0,2 h | `01c5831` 09:26 |
| T23-AL | Blocker alpha AL-01, AL-02: reproduce case first, fix, negative control from package (S5) | alpha directive | 1 h | `6d504c0` |
| T23-ALPHA | Alpha version `2.3.0.dev8`: The alpha stream from the package, the separate alpha file, and the release of the alpha version. | T23-AL | 3 h | ALPHA-2.3.0.dev8 |
| T23-B2 | Identity for view commands that do not read names with hard links or after junctions (B2), independent 3-round review | T23-ALPHA | 1.5 h | `a0354ff` |
| T23-BETA | Beta version `2.3.0.dev9`: Snapshot, regression, packages, gates 2.2 can run independently. Released. | T23-B2 | 6 h | BAO-CAO-2.3-DEV9 |
| T23-CX-P1 | P1 review Codex dev9: It’s a situation where both checking and reading are done simultaneously (git, snapshots, wiki). Independent reviews are conducted in 4 rounds. | T23-BETA | 5 h | `6d48333`, `26eb8fc`, `570c64e`, `1cf3112`, `3265147` |
| T23-CX-P2 | P2 review Codex dev9: Gate counter (U1 is narrow GATECOUNT-1..3) | T23-BETA | 1 h | `563e0a4`, `e88b250` |
| T23-CX-DOC | P2 review Codex dev9: The source of execution for the gate mechanism. The number of tests for B2 in the dev9 report, as well as the contract details. | T23-BETA | 0,3 h | `3a0d834` |
| T23-BETA2 | Beta version `2.3.0.dev10`: Snapshot, regression, packages, gates 2.2 can run independently. Released. | T23-CX-* | 6 h | BAO-CAO-2.3-DEV10 |
| T23-PK-F7 | Package `2.3.0.dev7`: Integrated regression, package validation (16 steps), rehearsal README + first task + test script, verification, old data, gate snapshot 2.2. Release the test version. | All | 5 h | BAO-CAO-2.3-DEV7 |

<a id="6-nhật-ký-tiến-độ"></a>

## 6. Progress log

| The time period | Task | Notes |
|---|---|---|
| 28/10 ~13:45 | T23-0: worktree `wf-v23` from `95bb7a6`, directory `D:\OneCrewRuns\v23` | beta unchanged |
| 28/10 14:59–16:20 | A1: Reading, delivery, receipt, CLI, package A1. A2: Recording with evidence, lifecycle, two root nodes. | `4eb76b7` … `3312f61` |
| 28/10 16:37–18:21 | independent review A1/A2 four rounds: 22 → 7 → 3 → 0 detected P1/P2 (round 1 total 33 including P3) | `a9b1d1d`, `8709bfa`, `1db1507`, `9307ade` |
| 28/10 17:39–19:29 | 2.3-B and four rounds of review B: 3 → 1 → 0 → 0. P1/P2 was detected. | `72b1b22`, `d55e4a7`, `f38d118`, `3c393d0`; combine `bba3da6` |
| 28/10 19:42–19:54 | Re-evaluate KS-01, KE-01, KE-02 in the final code (16 times using Claude). | `4182ee5` |
| 28/10 ~21:45 | Codex review package `2.3.0.dev2` (`38981bd`): 3 finding P2 (P2-01...P2-03); verifier of Codex 9/9 from package | `D:\OneCrewRuns\codex-v23-review-20261028` |
| 28/10 22:04–22:30 | Red testcase for P2-01/P2-02 on `38981bd` (9/12 failed, 3 controls succeeded); fix | `581fbca` |
| 28/10 ~23:00 | Stop the gate baseline at `38981bd` in 155/286 (both pass; no decision is made; not considered as a success). | `logs\gate-38981bd-stopped.txt` |
| 28/10 23:00–29/10 00:40 | The number of independent reviews is reduced from 18 to 10, and then to 3 points. (P1: 0; P2: 11 → 3 → 0) | `989eb9c`, `522a6c9`, `6a8421d` |
| 29/10 00:38–01:40 | package `2.3.0.dev3` from `0594a43`: verify from artifacts 11/11, rehearse README 9/9, first task 23/23; KS-01 parallel, KE-01/KE-02 | `66eed3a`, `cbc18d9`; BAO-CAO-2.3-DEV3 §5 |
| 29/10 00:45–04:19 | Gate snapshot 2.2 on `0594a43`: 286/286 checks passed (2,097 tests, 0 skips); decisions made in `refused`: 23 empty spaces, similar to beta mode + kit-guard. (3 tests have been corrected; needs to be fixed by the owner.) | `D:\OneCrewRuns\v23\gates-tmp\wf-snapshot-gate-20261029-0594a43`; BAO-CAO-2.3-DEV3 §5.5 |
| 29/10 ~09:00 | Codex review package `2.3.0.dev3` (`0594a43`): 1 finding P2 (general knowledge not considered applicable in `context retrieve`) | Instructions 29/10 |
| 29/10 09:18–09:34 | Red test cases on `0594a43` (8 tests, 12 red subtests); corrections needed | `6a8e400` |
| 29/10 09:37 | Record 3 exceptions under U1, in accordance with the written authorization 29/10 (only the branch 2.3). | `26a51c5` |
| 29/10 09:41–10:55 | package `2.3.0.dev4` Check/Verify 12/12The gate above `84940f7` Stop here. 16/286 Because it’s an independent review for F1–F3. | Not to be handed over |
| 29/10 10:55–11:41 | Repairs for F1–F3. Regression test 331 (3 expected failures for F4). Tools included in the dev5 package. Snapshot available. | `9a2b453`, `cecc09b`, `b3ecc57` |
| 29/10 11:41–11:50 | `2.3.0.dev5`: Check from the artifact 12/12. Practice README 9/9. First task 23/23. CLI installs dev3 8 → dev4 2 → dev5 0 errors. | BAO-CAO-2.3-DEV5 §5 |
| 29/10 11:41–15:43 | Gate snapshot 2.2 on `b3ecc57`: 286/286 checks passed (2,097 tests, 0 skips); Decision `refused`: 23 empty spaces as in beta; Kit-Guard passed (U1) | `D:\OneCrewRuns\v23\gates-tmp\wf-snapshot-gate-20261029-b3ecc57`; BAO-CAO-2.3-DEV5 §5.5 |
| 29/10 15:58–16:02 | The owner runs the `2.3.0.dev5` package from their terminal. Check 12/12. The first task 21/21 is executed with the plan being run in the temporary window (not for submission). | `D:\OneCrewRuns\v23 thu cua anh dev5 20261029-155825` |
| 29/10 17:02 | Codex review package `2.3.0.dev5` (`b3ecc57`): 4 finding P2 (P2-A script test, P2-B knowledge key between project, P2-C `.env.example`, P2-D `[S1][S2]`) | Instructions 29/10; §9 |
| 29/10 17:11–20:26 | Fixing P2-A…P2-D. Three independent reviews were conducted, along with one final review. The snapshot version is `2.3.0.dev6`. | `b32ae19` … `ab25e1c`, `4bb41b3`; §9 |
| 29/10 20:30–21:14 | Regression on `4bb41b3` (304 + 246 tests); package `2.3.0.dev6`: checking from packages 14/14, README, 9/9. The first task is 23/23. The test script is `DAT`/0. The directory is reused → 2. There are 0 errors in the Codex through CLI. The dev5 table is satisfactory. | BAO-CAO-2.3-DEV6 §5 |
| 29/10 21:16–30/10 00:02 | The `4bb41b3` gate stops at 155/286: `metered_verifier` (time-limited test). This failed twice when the machine ran parallel to the agents dev7. This does not count as a successful outcome. The dev6 package was not delivered at all. | `D:\OneCrewRuns\v23\gates-tmp\wf-snapshot-gate-20261029-4bb41b3`; BAO-CAO-2.3-DEV6 §5 |
| 29/10 21:16–21:32 | Follow the instructions specified in 29/10: conduct a review of the takeover process (§10.1); §10: contracts prior to the code. | `dededc5` |
| 29/10 21:39 / 23:00 | In one of Claude’s tests, `LOCALAPPDATA` wasn’t set separately. Instead, an additional item was added to `hook-projects.json`. Agent R15 detected this issue. The incorrect item was removed, and the file was restored one byte at a time. | BAO-CAO-2.3-DEV7 §5 |
| 29/10 21:57–23:11 | WI-01…05 + `--version`, KN-1…KN-4, V15/V16. The first task uses the wiki of init (the trial package `7633bb6`: 16/16). R15 B1, B2, B4, B6 (agent Sonnet) | `33a4064`, `fb9a0b2`, `7633bb6`, `2dc19e9`; `f865ee2` |
| 29/10 22:49–30/10 00:56 | independent review WI/KN on `7633bb6` (14 points: 5 P2, 9 P3) and replay `1c0c0f4` (no new P1/P2, 6 P3) | `review-dev7\review-wi.md`; correct `1c0c0f4`, `89b01eb` |
| 29/10 23:25 / 30/10 02:35 | One of the probes from the agent review didn’t set `LOCALAPPDATA` separately. Instead, an additional item was added to `hook-projects.json`. Claude noticed this when comparing SHA256. The incorrect item was removed, and the file was restored one byte at a time. | `D:\OneCrewRuns\v23\dev7\incidents` |
| 30/10 01:18 | FX-1…FX-4 (Agent Sonnet, 3 separate reviews); ~01:51 a test of `tests.test_v2_reviewer`. Claude was called once (subscription, hopefully 0,066 USD). | `04ae80b`; BAO-CAO-2.3-DEV7 §5 |
| 30/10 01:09–02:23 | Combine WI/KN, R15, FX into `claude/onecrew-2.3`. | `845f7cd`, `845c714`, `4f6a707` |
| 30/10 ~03:00 | DX: The source of the text has no trailing period. This is similar to what’s done in 2.2. The agent FX decides to keep it as it is. There are 5 red marks on `4f6a707` → 7/7. These can be combined after integration. | `1cc9419`; `D:\OneCrewRuns\v23\dev7\logs\dx-red-4f6a707.txt` |
| 30/10 02:24–03:51 | Integrated regression analysis on `4f6a707`: 460 tests were conducted on 2.3. Of these, 452 tests were successful, and 8 tests were abandoned. Additionally, 965 tests were conducted on 2.2. Out of these, 964 tests were successful, and 1 test failed (a test from an older version). | `D:\OneCrewRuns\v23\dev7\logs` (`int-v23-4f6a707.txt`, `int-22-4f6a707.txt`) |
| 30/10 02:23–03:24 | Independent reviews FX (after merging) and DX: none P1; 3 P2 (FX-R01, FX-R02, DX-R01); 7 P3 | `review-dev7\review-fx.md` |
| 30/10 03:24–03:41 | According to the reviews: The reviewer’s probe remains as a test. The color at `1cc9419` is red (23 failures + 3 errors, including all subtests). The colors at FX-R03, R06, R07, and R08 are within the acceptable range. | `7a1ce5c`; `D:\OneCrewRuns\v23\dev7\logs\rfx-red-1cc9419.txt` |
| 30/10 03:52 | Combine DX and the number of corrections made into `claude/onecrew-2.3`. | `fdcc2e9` |
| 30/10 03:53–04:37 | Regression analysis on `fdcc2e9`: 489 tests conducted 2.3. There were 8 red subtests in one control test FX-1 (both errors D-R09 were observed by the reviewer at the same time). The part 2.2 stopped at 04:37 because the code was changed. | `D:\OneCrewRuns\v23\dev7\logs\int-v23-fdcc2e9.txt` |
| 30/10 03:42–04:28 | re-review `7a1ce5c`: no P1; 4 P2 (D-R01, D-R02, D-R03, D-R09), 5 P3 | `review-dev7\review-fx.md` |
| 30/10 04:29–04:55 | Fixed the third iteration: The reviewer’s probe remains as a test. There are 10 red marks on `7a1ce5c` → green. D-R07 has been marked as a note for future reference. The clean filter has been set to a limit. | `376654d`; `D:\OneCrewRuns\v23\dev7\logs\rfx2-red-7a1ce5c.txt` |
| 30/10 04:56 | merge three fix rounds into `claude/onecrew-2.3`; regressions stopped twice there (05:01, 05:10) because subsequent review changed code | `10bdfb7`; `D:\OneCrewRuns\v23\dev7\logs\int-v23-10bdfb7-stopped2.txt` |
| 30/10 04:57–05:07 | re-verify `376654d`: no P1; 1 P2 (E-R01: subsequent identification after a rejected check loses the result and holds the milestone), 4 P3 | `review-dev7\review-fx.md` |
| 30/10 05:08–05:17 | Fixed the fourth iteration: 5 red tests on `376654d` → turned green; E-R03 became a boundary. | `726aacf`; `D:\OneCrewRuns\v23\dev7\logs\rfx3-red-376654d.txt` |
| 30/10 05:17 | Combine all the corrections into `claude/onecrew-2.3`. | `1c09994` |
| 30/10 05:18–05:24 | re-verify `726aacf`: no P1; 1 P2 (F-R01: a source line with a missing path in the preceding description still passes due to another existing character); E-R01, E-R02, E-R04 closed | `review-dev7\review-fx.md` |
| 30/10 05:25–05:31 | Fixing F-R01: 6 red lines on `726aacf` → now green. | `3f3edb7`; `D:\OneCrewRuns\v23\dev7\logs\rfx4-red-726aacf.txt` |
| 30/10 05:17–06:10 | regression on `1c09994`, sequential: 504 v2.3 tests run, 492 pass, 9 skipped, 3 known errors (expected failure); 361 tests of 11 v2.2 modules outside gate, 360 pass, 1 fail (pinned old version test) | `D:\OneCrewRuns\v23\dev7\logs\int-v23-1c09994.txt`, `int-22-1c09994.txt` |
| 30/10 05:32–05:38 | check `3f3edb7`: F-R01 closed; no P1/P2; 2 P3: G-R01 text with `/` (CI/CD, km/h) before path taken as path (reported error, never fails incorrectly), G-R02 `.env.example` missing still passes due to real `.gitignore` | `review-dev7\review-fx.md` |
| 30/10 05:36–05:41 | Fixing G-R01 and G-R02: 6 red lines on `3f3edb7` → turned green. The reviewer’s probe check4 worked on the repaired versions: g01–g03 were fixed. There were 18 red lines on g04, just like in `3f3edb7`. No further reviews were done (only P3 was reviewed). | `0c6074f`; `D:\OneCrewRuns\v23\dev7\logs\rfx5-red-3f3edb7.txt`, `check4-on-round5.log` |
| 30/10 06:11 | Combine `3f3edb7` and `0c6074f` into `claude/onecrew-2.3` (final code). Re-run the verifier modules to check the documents and tests. Out of 255 tests, 3 failed as expected. | `30f65c9`; `D:\OneCrewRuns\v23\dev7\logs` (`final-doc-*.txt`) |
| 30/10 06:18–06:28 | First snapshot `c6d8477` (version `2.3.0.dev7`); modules that read the version and documentation: 264/265 (tested the old version) | `c6d8477`; `D:\OneCrewRuns\v23\dev7\logs\snap-c6d8477.txt` |
| 30/10 06:28–06:44 | Package `c6d8477` (wheel `82bc6e25…`): check packages 16/16, README, 9/9. The first task is 25/25. The test script is `DAT`/0. Use the same directory again → 2. The Codex is installed through CLI. There are 0 errors. The data for dev5 is correct. For V15, it’s installed through CLI. There are 11 errors in dev6. For dev7, there are 0 errors. No delivery required: replace with the package from the second snapshot. | `D:\OneCrewRuns\v23\pkg\onecrew-2.3.0.dev7-final-c6d8477-superseded` |
| 30/10 06:45–09:22 | gate on `c6d8477` stops at 179/286: `R03/check.t41_gaps` corrupted (running separately: corrupted 2 out of 3 times). Cause: hook records `.onecrew/active-plan.json` between `git add` and `git rm --cached .onecrew` of temporary index, git rejects, checks are left unfinished (race has from 2.2; new hard link checks expand the gap) | `D:\OneCrewRuns\v23\gates-tmp\wf-snapshot-gate-20261030-c6d8477`; `D:\OneCrewRuns\v23\dev7\logs\t41-alone-c6d8477.txt` |
| 30/10 09:22–09:26 | Fixing the race: `git rm --cached -f` is temporarily listed in the index (`artifact_sha`, `tracked_tree`). The red race is listed at `0c6074f` → it’s green. `t41_gaps` runs independently of 6/6. | `01c5831` is combined with `7e91d8c`. `D:\OneCrewRuns\v23\dev7\logs\t41-after-fix.txt` |
| 30/10 09:28–10:11 | regression on `6cbcaa9`, sequential: 510 v2.3 tests run, 498 pass, 9 skipped (machine condition), 3 known errors (expected failure FX-R03, R06, R08); 361 tests of 11 v2.2 modules outside gate, 360 pass, 1 fail (pinned old version test) | `D:\OneCrewRuns\v23\dev7\logs` (`int-v23-6cbcaa9.txt`, `int-22-6cbcaa9.txt`) |
| 30/10 10:11–10:24 | package `2.3.0.dev7` from `6cbcaa9` (wheel `1275988a…`): check from package 16/16, README 9/9, first task 25/25, test script `DAT`/0 and reusable directory → 2, CLI 0 error, dev5 pass, V15 dev6 11 → dev7 0. No release (line below) | `D:\OneCrewRuns\v23\pkg\onecrew-2.3.0.dev7-final` |
| 30/10 10:24–11:42 | `6cbcaa9`: The stop is done with the purpose of checking 141/286. Neither of the checks fails. Only the process of that particular iteration is stopped. The log and receipt remain unchanged. It’s recorded as a cancellation. It’s not a success, it’s not a failure. It’s not counted as another snapshot. | `D:\OneCrewRuns\v23\gates-tmp\wf-snapshot-gate-20261030-6cbcaa9\CANCELLED.json` |
| 30/10 ~11:30 | User instructions: ALPHA should be ready for use as soon as possible, and BETA should be completed. Decentralized decision-making is required for solving, modifying, testing, packaging, and releasing the alpha version at the designated destination. | ALPHA-2.3.0.dev8 |
| 30/10 11:35–11:45 | Comparison results according to the code: AL-01 (images taken within the range of nodes that read files with hard links); AL-02 (wiki reading process using links). This is the alpha blocker. For `tests/test_v23_alpha_links.py`: 8 red dots on `01c5831`; 10/10 is green after correction. FX-R06 is closed. | `6d504c0`; `D:\OneCrewRuns\v23\alpha\logs` (`red-01c5831.txt`, `green-al.txt`) |
| 30/10 11:47–12:20 | alpha flow `alpha_flow.py` (5 stages) into trial script; on package `2.3.0.dev7`: S0–S4 passed, S5 failed (secret file into `snapshots/blobs` and `attempts/…/stdin.txt`) = negative control for AL-01/AL-02 | `dd52cf5`; `D:\OneCrewRuns\v23\alpha\try10 dev7` |
| 30/10 | `7455621`: Snapshot Alpha: Version `2.3.0.dev8`. Documentation: `ALPHA-2.3.0.dev8.vi.md`, CHANGELOG. Limits: Dev7 is not to be delivered. | ALPHA-2.3.0.dev8 |
| 30/10 12:05–12:41 | Recursive on… `7455621`: 2.3 520 runs were completed; 446 results were obtained. 9 results were skipped. There were 2 known errors. 63 results were faulty. This was across 3 test groups. It seems that the test script’s dummy package was missing some necessary elements during testing. `alpha_flow.py` (59) The spy reads the files through. `Path.read_bytes` (2) There are two counter-evidences. FX-R06 Old (2); Stop that process, fix the test.`1c378e6`), combined `fab7389` = snapshot alpha | `D:\OneCrewRuns\v23\dev7\logs\int-v23-7455621.txt` |
| 30/10 12:48–13:32 | In `fab7389`: 2.3 522 units were run; 511 units were successful. 9 units were skipped due to errors. There were 2 known errors. In 2.2, 417 units were run; 414 units were successful. 3 units failed due to old versions of the modules. In `test_owned`, there were environmental-related issues, similar to those in `6cbcaa9`. 2 modules had to be re-run because of incorrect names. In total, 51 units were run; 51 units were successful. | ALPHA §6 |
| 30/10 | Alpha package `onecrew-2.3.0.dev8-alpha` (wheel `878e8744…`): set of checks 16/16, README, 9/9. First task: 25/25. Test script: `DAT`/0. Alpha thread: 5/5. Use the same directory again → 2. CLI 0 errors. Dev5 is completed. V15 dev6 → dev8 0. Alpha thread dev7 S5 red → dev8 green. | ALPHA §6 |
| 30/10 13:54 | Release Alpha: Tag `v2.3.0.dev8` on `fab7389`, and branch `claude/onecrew-2.3` to `origin` (private repo); read the updates again. | ALPHA §1 |
| 30/10 13:56–14:10 | B2: It seems that `tests/test_v23_beta_identity.py` and 4/6 are red on `1c378e6`. Please correct this. The affected modules are: 234 are running, 230 have achieved success, 2 were skipped, and 2 issues have been identified. | `D:\OneCrewRuns\v23\beta\logs` (`b2-red-1c378e6.txt`, `b2-affected.txt`) |
| 30/10 14:00–15:00 | Independent reviews in 3 rounds (B2, AL-01/AL-02): P2-1, P1 sparse checkout; P2 actual sparse checkout; 4 P3 corrections. The remaining P3 cases are considered as limitations. | `a0354ff`, `d705001`; `D:\OneCrewRuns\v23\beta\review-b2.md` |
| 30/10 | Snapshot beta: version `2.3.0.dev9`, report `BAO-CAO-2.3-DEV9`, CHANGELOG, limitations | BAO-CAO-2.3-DEV9 |
| 30/10 14:42–15:37 | Regression on snapshot beta `d35b810`, sequential: 2.3 536 run, 525 hit, 9 ignored, 2 known errors (expected failure); 467 run, 465 hit, 2 failures of 24 modules 2.2 (pinned old version; `test_owned` environment error) | BAO-CAO-2.3-DEV9 §3.4 |
| 30/10 15:37–15:52 | Beta package `2.3.0.dev9`: Check from package 16/16. Alpha stream 5/5 in the test script. Alpha stream dev7 S5 is red → dev9 is green. README 9/9. First task 25/25. Test script `DAT`/0. Use the same directory again → 2. V15 passes through CLI. Dev6 has 11 errors → Dev7 has 0 errors. Codex dev5 has 0 errors. Dev5’s list is complete. | BAO-CAO-2.3-DEV9 §3.3 |
| 30/10 15:57–19:48 | Gate snapshot 2.2 on `d35b810`. It runs alone: 286/286 checks passed (2,097 tests, 0 skips); `refused`: 23 empty spaces have been verified as beta. The kit-guard has passed (U1). | `D:\OneCrewRuns\v23\gates-tmp\wf-snapshot-gate-20261030-d35b810`; BAO-CAO-2.3-DEV9 §3.5 |
| 30/10 19:54 | Beta release: tag `v2.3.0.dev9` on `d35b810`, and branch `claude/onecrew-2.3` on `origin` (private repo). Read from `origin` again. | BAO-CAO-2.3-DEV9 §1 |
| 31/10 10:45–10:56 | Review of Codex dev9, P1 and P2: There are red markings on `d705001`. P1 6/8 is damaged, and P2 has 10 damaged items. There are also corrections made to `06f55e5` and `563e0a4`. U1 `GATECOUNT-1`, `-2` (`1254b56`) also require repairs. | `D:\OneCrewRuns\v23\beta2\logs` (`p1-red-d705001.txt`, `p2-red-d705001.txt`) |
| 31/10 10:58 | P2 Review Codex dev9: Report on dev9, and corrections to the source implementation of gate, along with the number of tests for B2 (13). | `3a0d834` |
| 31/10 11:00–12:33 | Independent reviews for 4 rounds for P1/P2. P1 was redesigned (the file remains open while Git reads it) `6d48333`. Then `26eb8fc`, `570c64e`, `1cf3112`, `3265147`. For P2, it’s `e88b250`. For U1, it’s `GATECOUNT-3` (`3c1687a`). Each round includes a test failure in the previous version. | `D:\OneCrewRuns\v23\beta2\review-p1p2.md`; logs `p1r3-*`, `p1r4-*`, `p1r5-*`, `r17-red-26eb8fc.txt` |
| 31/10 | Snapshot Beta 2: Version `2.3.0.dev10`, report `BAO-CAO-2.3-DEV10`, CHANGELOG, limitations, notes WK00 Table 92 | BAO-CAO-2.3-DEV10 |
| 31/10 12:41–14:19 | regression on beta snapshot `fb3333b`, sequentially: 2.3 565 ran, 553 passed, 10 skipped, 2 known errors (expected failure); 467 ran, 465 passed, 2 failed from 24 modules 2.2 (pinned old version; `test_owned` environment error) | BAO-CAO-2.3-DEV10 §3.4 |
| 31/10 14:21–14:41 | Beta package `2.3.0.dev10`: Check from package 16/16. Alpha stream 5/5 in the test script: Alpha stream dev7 S5 is red → dev10 is green. Test P1 on the wheel with dev9 is red → dev10 is green. README 9/9. First task 25/25. Test script `DAT`/0. Use the same directory again → 2. V15 passes through CLI. Dev6 has 11 errors → dev10 has 0 errors. Codex dev5 has 0 errors. Dev5’s results are satisfactory. | BAO-CAO-2.3-DEV10 §3.3 |
| 31/10 14:52–22:49 | Gate snapshot 2.2 on `fb3333b`. Attempt 1. No counts: 283/286 passes the check. 3 failures mean it’s a 2-second test by `test_wf_metered_verifier`. The machine is slow. (Dev9 also fails when measured at the same time.) The test isn’t corrected. It needs to be run again. | `D:\OneCrewRuns\v23\gates-tmp\wf-snapshot-gate-20261031-fb3333b`; BAO-CAO-2.3-DEV10 §3.5 |
| 31/10 23:06 – 01/11 02:02 | gate snapshot 2.2 on `fb3333b`, turn 2, run alone: 286/286 check pass (2 097 test, 0 skip); `refused`: 23 acceptance gaps as beta; kit-guard pass (U1) | `D:\OneCrewRuns\v23\gates-tmp\wf-snapshot-gate-20261031-fb3333b-run2`; BAO-CAO-2.3-DEV10 §3.5 |
| 01/11 02:06 | Beta 2 release: Tags `v2.3.0.dev10` on `fb3333b` and branches `claude/onecrew-2.3` on `origin` (private repo). Read from `origin` again. | BAO-CAO-2.3-DEV10 §1 |

<a id="7-review-codex-2810-và-sửa"></a>

## 7. Review Codex 28/10 and corrections

Source finding: user directive late 28/10 (pasted in session), Codex evidence at `D:\OneCrewRuns\codex-v23-review-20261028` (`installed-continue-probe.json`, `knowledge-probes.json`, `artifact\verify-report.json`). Codex result 9/9 only proves cases ran, does not close these negative controls.

| Finding | Affected requirement | Code fix | Test fails before the fix and passes afterward | Evidence from the package |
|---|---|---|---|---|
| P2-01 continuation package outputs old knowledge as verified | A1-R4, A2-R5, A2-R6, A2-R8 | `context.for_pack`/`judged`, `knowledge.for_root` (along with `_collect`/`_decide` for the package), `records` following the lifecycle of root, `context retrieve` following root/commit | `tests/test_v23_codex_review` (Continue, ContinueCli): red on `38981bd` (log `D:\OneCrewRuns\v23\logs\codex-red-38981bd.txt`), green after | V11 (`verify/scenario_codex.py continue`, CLI installed from wheel) |
| P2-02: Limits the number of pages, thereby eliminating any constraints `must` | A1-R3, A1-R9, A1-R6 | `wiki.pages/parse` for all pages, `undelivered`; `knowledge._established` (KnowledgeIncomplete), `declares_mandatory`, measure the page | `tests/test_v23_codex_review` (Mandatory): Red 6/8 on `38981bd`; green after that; KS-01 represents the number of pages in the sequence. | V10 (`scenario_codex.py beyond_pages / undeliverable / optional_broken`, actual dispatch path; Claude is a fake name.) |
| P2-03: The first task doesn’t run automatically from the package. | A1-R10, PK-R1 | `docs/v23/examples/first-task/` (contract.json, nodes.json, fake-policy.json, README), `tools/first_task_drill.py` | Red: README is from the dev2 package. It’s still in the “path” stage (`D:\OneCrewRuns\v23\p2-03\red`). Green: It’s in the testing phase (23/23, `D:\OneCrewRuns\v23\p2-03\drill run 2`). | Practice on the final packet (BAO-CAO-2.3-DEV3) |

Independent review of the modified version (agent Opus 5.5). The probe is recorded as a test. A comparison is also conducted against the previous version.

| Loop | Reviewed revision | Result | Edit | Probe |
|---|---|---|---|---|
| r1 | `581fbca` | 18 points: 11 P2, 7 P3, 0 P1; 6 points due to errors made by the player himself. | `989eb9c` (+ guidance from `930bcf0`) | `tests/test_v23_review_codex_r1.py` 23/25 failed → 25/25 |
| r2 | `989eb9c` | 10 points: 3 P2, 7 P3; 4 points due to r1. | `522a6c9` | `tests/test_v23_review_codex_r2.py` 11/14 fail first → 14/14 |
| r3 | `522a6c9` | 3 P3, 0 P1/P2; Both of these 3 are caused by r2. | `6a8421d` | `tests/test_v23_review_codex_r3.py` 3/4 failed → 4/4 |

Review reports: `D:\OneCrewRuns\v23\review-codex-r1.md`, `-r2.md`, `-r3.md`. The design decisions have been finalized after going through various rounds of evaluation: if there are mandatory constraints that cannot be satisfied, or if the probe exceeds the allowed limits, then the node is retained. If there are errors related to the content of the configuration files (e.g., corrupted configuration files, unreadable pages), then an error message is sent in the package/receipt. Independent tasks are not blocked. For unexpected errors in the selection of nodes, only those nodes with mandatory properties are retained. The reasons for the errors are recorded: r1-17 (no `--plan`, `context retrieve` in the project list, as per 2.2 and `wiki history`); r1-c2 (item 2.2 is retained during the error checking process, according to R2-09); KB-06 and R2-04b also meet the requirements (the title is only counted in the signature field where it’s mandatory).

<a id="8-review-codex-2910-trên-gói-230dev3-và-sửa"></a>

## 8. Review Codex 29/10 from package `2.3.0.dev3`, and make corrections.

Source of information: Instructions for the user 29/10 (attached during the session). Evidence from the Codex is located at `D:\OneCrewRuns\codex-v23-dev3-review-20261029`, `installed-general-condition-probe.json`, `installed-general-condition-control.json`, and `general-condition-probe.json`. Correction: In §7, line P2-01, and in report dev3 §2, it is stated that the lines used are “based on the same decision”. This is true only according to the knowledge provided by project/root. The general records can only be considered over the lifetime of the system.

| Finding | Affected requirement | Cause | Code fix | Test fails before the fix and passes afterward | Evidence from the package |
|---|---|---|---|---|---|
| P2 General: The value of `context retrieve` for the general record is either incorrect or cannot be verified. The value is `verified`. | A1-R4, A2-R2 | `context.judged` only uses the results from `knowledge.for_root` for the scope project. The general category is only compared with `status_by_id` (lifecycle). | `knowledge.for_root` Consider the general record for the reader (the root of `--plan`, or the project without a root when there’s no `--plan` present). Remember the results of each root in the memo. `context.judged(plan=)` Use those results for the general purpose. If the record 2.3 isn’t considered, then it doesn’t appear as it does currently. CLI Pass `--plan`. | `tests/test_v23_codex_review_dev3.py`: 4 red flags in code dev3 (12 subtests, `'verified' != 'stale'`); log `D:\OneCrewRuns\v23\dev4\logs\red-0594a43.txt`. 4 controls met both criteria. CLI has been installed in wheel dev3: 8 errors were detected. Controls met (`D:\OneCrewRuns\v23\dev4\cli red dev3\general-cli.json`). | V12 (`verify/scenario_codex.py general`, CLI) are installed from the wheel of the package. |

U1 (exception to the kit-guard rule) applies to exactly three tests 2.2 that have been corrected by 2.3, in accordance with the written authorization given by the owner in instruction 29/10 (section 3): `wfkit/u1/U1-20261029-V23-PIN-1..3.json` (`26a51c5`). This applies only to the branch 2.3. Before committing the changes, it must be ensured that the hash of `95bb7a6` matches the current version of the code. Each file has only one commit from `95bb7a6` (`f045a0b`, `72b1b22`, `3d96f5b`). The diff does not delete any tests, and there is no need for an oracle. In the kit-guard development process, exactly three files were rejected earlier, and they were re-approved after (`D:\OneCrewRuns\v23\dev4\u1\kitguard-before.json`, `kitguard-after.json`).

Independent review of the modified version (`6a8e400`), agent Opus 5.5, and the probe that operates on both the modified version and the version before modification (`D:\OneCrewRuns\v23\review-dev4\review-dev4.md`):

| Finding | Severity | New or pre-existing | Fix | Test result before and after the fix |
|---|---|---|---|---|
| F1/F1b: The general item is recorded as a project file that serves as a substitute for the original file. However, when the reader tries to read this substitute file, it fails to work properly. (Not `--plan`) | P1/P3 | New | `9a2b453`: `context.judged` considers the lifecycle of the previous project for shared use purposes. | `tests/test_v23_review_dev4.py` r01/r01b/r01c: are red on `6a8e400`. CLI is installed: The wheel from dev4 has 2 errors. → The wheel from dev5 is functioning properly. V12 |
| F2/F3/r03/r03b. A judgment for a different record with the same knowledge ID was applied to the wrong record. | P1/P2 | Old and new | At `9a2b453` each judgment carries its `version` and `scope` and applies only to the matching record. A duplicate ID becomes `stale`, “not judged”. | r02a/r03/r03b failed on `6a8e400` and passed after the fix. |
| F4: There are two projects that use the same `--key` for their general records. They overlap each other’s records. They cannot be retrieved separately from each other. | P2 | Old | It hasn’t been fixed yet (the contract hasn’t been changed). It never will be like it is now. | r02b/r02c/r02d: Expected failure; it failed. |

<a id="9-review-codex-2910-trên-gói-230dev5-và-sửa"></a>

## 9. Review Codex 29/10 from package `2.3.0.dev5`, and make corrections.

Source of information: Instructions for the user 29/10 (attached during the session). Evidence from the Codex is located at `D:\OneCrewRuns\codex-dev5-handover-review-20261029`, `wrapper-reused-log.txt`, `installed-collision.json`, and `installed-verifier.json`. Correction: The report in dev5 §1 states that “the local part is completed”. This is incorrect. F4 is actually a local error, not a limitation.

| Finding | Affected requirement | Cause | Code fix | Test fails before the fix and passes afterward | Evidence from the package |
|---|---|---|---|---|---|
| P2-A: The script used to generate the report uses the old log format. | package/PL (owner's try) | The script dev5 reads the report, but it doesn’t correspond to the actual execution of the program. | `fca2813`: `verify\thu-goi.ps1` (from `docs/v23/tools/thu_goi.ps1`) | `tests/test_v23_owner_wrapper.py` 22 tests; copy of script dev5: `DAT`/0 → new script: rejected/2 | Testing the script from the package (§5 of the dev6 report) |
| P2-B: There are two projects that share the same `--key` for the general record. Both projects involve a subject. | A2-R2, A2-R4 (life cycle), A1-R4 | `ledger_id` doesn’t have any projects. | `ebcfa20`, `926bdcf`, `4516cc5`, `3cfe327`, `ab25e1c` | r02b–d (expected failure on `b3ecc57`) → succeeded; `test_v23_codex_review_dev5` 10, `test_v23_review_dev6` 17, `test_v23_review_dev6_delta` 14 | V13: Install it via CLI. The file is written by wheel dev5. It’s read using the new wheel. |
| P2-C: `.env.example` stops the verifier from processing the documents. | RX1 doc (2.2, accepting 2.3) | `Port.files()` refuses to use any names that are prohibited from being mentioned during the listing process. | `b32ae19` (= R15 `e432be2`, 3 file), `a87389f` | `test_v23_r15_port` 22 (9F+7E → 0), `test_v23_review_dev6_port` 20 (15 → 0) | V14 is installed on the wheel. |
| P2-D: `[S1][S2]` is reported as a reference link. | RX1 doc | I can’t remember the format of the citation. | `b32ae19`, `a87389f` | Like P2-C | V14 |

Not received from R15 (apart from the findings mentioned above): B1, B2, B4, B6 (hook, plan lint).

Independent review (agent Opus 5.5, probe runs on the modified version and the previous version of the code; `D:\OneCrewRuns\v23\review-dev6\review-p2b.md`):

| Loop | Reviewed revision | Result | Edit |
|---|---|---|---|
| 1 | `ebcfa20`, `b32ae19` | 15 points: 1 P1, 9 P2, 5 P3 (7 due to revisions, 8 from earlier times). | `926bdcf` (R1–R8, R11, R12, R15), `a87389f` (R9, R10, R13, R14) |
| 2 | `926bdcf` | 8 new points: 2 P2, 6 P3 (D1–D8) | `4516cc5` |
| 3 | `4516cc5`, `a87389f` | No more P1/P2. 4 points for P3 (E1–E4) | E1–E3 are located at `3cfe327`. E4 is a hard link; it’s been around since before that. It serves as a boundary. |
| control | `3cfe327` | There is no P1/P2. Only 1 point for P3 is displayed (F1). | `ab25e1c` |

<a id="10-hoàn-tất-23-và-phát-hành-bản-thử-chỉ-thị-người-dùng-2910-tối"></a>

## 10. Completed 2.3, and released the beta version. User instructions for 29/10 are also provided.

Source: Instructions for action during the Claude Code session 29/10 (“Continue with the current tasks, complete all the areas specified in OneCrew 2.3, and release the document 2.3 after self-verification…”). The areas mentioned are those specified in the three official Codex documents 29/10 17:31–17:36: Roadmap §0.2 and the wiki-init target (`../../../outputs/onecrew-as-qc/ROADMAP.vi.md#wiki-init`, historical reference), Design WI-01…05 (`../../../outputs/onecrew-as-qc/ROADMAP-DESIGN-20261026.vi.md#wiki-init`, historical reference), Handing over (`../../../outputs/onecrew-as-qc/ROADMAP-CLAUDE-HANDOFF.vi.md#wiki-init-handoff`, historical reference). Claude read these instructions around ~21:20 29/10. In addition to these areas: OA-01…OA-04 (Owner: 29/10: not yet revised), MR-WORKSPACE, 2.4 and beyond. There are also new proposals regarding progress reports, maps tool/harness, reduced coordination steps, and fast mode.

<a id="101-điểm-tiếp-quản-kiểm-2910-2116"></a>

### 10.1 Points of takeover (check 29/10 21:16)

| | |
|---|---|
| Branch / HEAD | `claude/onecrew-2.3` in `4bb41b3` has not changed yet; it hasn’t been committed yet. |
| The current package available is… | `2.3.0.dev6` (`4bb41b3`, wheel `f4819c5a…`): test from package 14/14, README 9/9, first task 23/23, script test `DAT`/0 and reject reusable directory (2), codex shift through CLI setting 0 error, dev5 → dev6 → 2.2 pass; regression 304 test 2.3 + 246 test 2.2 related pass. Gate on `4bb41b3` run as early test, not as proof of last version |
| Beta | Checkout `wf-codex` at `1753f77` is clean. Packages `2.2.0.dev18` and `2.2.0.dev19` have not been touched at all. |
| Worktree this time | `wf-v23-wi` (WI, knowledge), `wf-v23-r15b` (R15), `wf-v23-fx` (verifier). Together with `4bb41b3`, they are combined into `claude/onecrew-2.3` before the final snapshot is taken. |

<a id="102-còn-thiếu-phân-loại-a-thiếu-code-b-thiếu-đường-nốicấu-hình-c-thiếu-bằng-chứng-e-điều-kiện-ngoài"></a>

### 10.2 Remaining gaps by category (A: code, B: integration or configuration, C: evidence, E: external prerequisites)

| Item | Type | Task |
|---|---|---|
| WI-01…05: `init` creates or reuses the wiki in a safe manner. | A | T23-WI-1 |
| The first task involved creating a new wiki folder and copying the pages there. | B | T23-WI-2 |
| The package has not yet taken the init step → wiki → reader steps. | C | T23-WI-3 (Step V15) |
| `onecrew --version` There is a lack of data regarding the friction experienced by the test subjects during the beta testing phase, as mentioned in Report R15, Section 3. | B | T23-WI-1 |
| The fixes for beta R15 B1, B2, B4, and B6 are not yet available in 2.3 (B3 and B5 have been received from `b32ae19`). | A | T23-R15B |
| Verifier: The template `ids` has a link; the name 8.3 is proposed at the moment; there’s a hard link to the prohibited file (E4); the directory does not have a Git tag for `.env` (D8 of beta version). | A | T23-FX |
| Knowledge: requests related to upgrades; item `context add` 2.2 is locked with `lesson-`; `wiki history` represents the complete project code of another project. It also involves retrieving items from the wiki page that are not within the budget limits. | A | T23-KN |
| 23 empty spaces to be filled in. The pilot and provider of 2.2 | E | Don’t do it this time; §10.5 |

<a id="103-testcase-wi-chốt-trước-code"></a>

### 10.3 Test case WI (code before the fix)

| ID | WI | Ca | Expected result |
|---|---|---|---|
| KW-01 | WI-01 | The new repo doesn’t have a wiki yet → `init --yes` | Create `docs/wiki/README.md`, `project.md`, `lessons.md`. The first line contains the bracket symbol. `wiki pages`: 3 pages, 0 items, no errors. The plan for init has a wiki entry. If N is answered, then nothing is recorded. |
| KW-02 | WI-02 | Second attempt after editing `project.md` | No files were recorded. The hash values of the pages have been changed, but they remain unchanged. There is nothing to change. |
| KW-03 | WI-02 | `docs/wiki` already has a user page. | Reused. No additional framework files added. |
| KW-04 | WI-02 | `wiki.paths` is a directory within the repo. | If there isn’t one yet, create a framework for it. If there already exists one, then use it again. Don’t create `docs/wiki` anymore. |
| KW-05 | WI-02 | multiple directories, or directories outside the repo (absolute, or `/x`: drive root, such as the reader) | reuse only; missing a directory causes init to refuse (code 2), with no logging; never write outside the repo |
| KW-06 | WI-02 | `config.json` cannot be read, or `wiki` is in the wrong format. | Reject (code 2); bytes `config.json` remain unchanged; no tables, hooks, or wikis are created. |
| KW-07 | WI-02 | `docs/wiki`, or the parent directory is link/junction. | Whether it’s a empty directory or not: rejected (code 2). Not recorded in either the directory or the repository. It’s a wiki that already has a page for this topic. No additional information is recorded here (review dev7 R7-09). It’s never recorded through any links. |
| KW-08 | WI-02 | `docs/wiki` is a file. The file name refers to the directory where the file is located. | Reject (code 2), or ignore that name. No overrides are performed. |
| KW-09 | WI-02 | Initialization failed (only part of the framework was initialized). | The pages with the correct “init” text, or the parts that make up those texts (incomplete or empty). Create additional pages where needed. Keep the bytes of the existing pages intact. Do not rewrite any incomplete pages. The pages with corrected headers belong to the user (R7-10, R7-15). |
| KW-10 | WI-02 | Highlighting errors in the middle of the process (simulation) | All other steps have been completed. The exit code is 3. The recorded files and any errors are displayed. If the process is run again, it will be successful. |
| KW-11 | WI-03 | Rhythmic patterns/beats | No items were assigned to any category. This is not a fact, nor is it a must. The layout page doesn’t generate any items at all. This is true, even in the example from README within the layout. |
| KW-12 | WI-03 | Another item with a source from wiki, created by init → The first task. | The node has the right to receive the correct item (practice the first task). The node does not have the right to refuse to receive it (KA-04, V5). |
| KW-13 | WI-05 | project initialized by 2.2 → initialize 2.3 | keep `config.json` (other keys remain unchanged), ledger unchanged byte-wise, plan and budget retained; hook merged into new command; add wiki frame |
| KW-14 | WI-05 | To install or upgrade the wheel. | No projects or logs were modified. (Pip does not run the init command.) |
| KW-15 | WI-04 | root A writes → root B newly reused (V8, KB-12) | wiki frame unchanged after A writes; knowledge resides in the ledger, no second repository |

Check the items on the wheel in the clean environment. The path outside the checkout is separated by a space. `LOCALAPPDATA`/`APPDATA` are separate (this is step V15 of the package verification process and the first step in testing the task). Test the unit `tests/test_v23_wiki_init.py` for both the error recording and the simulation scenarios.

<a id="104-lỗi-mở-khác-kỳ-vọng-người-sửa-tự-chọn-giải-pháp"></a>

### 10.4 Another error in opening: expectations (the person who fixes the issue will choose a solution themselves.)

| ID | Error | Expected result |
|---|---|---|
| R15-B1/B2/B4/B6 | The fixes for beta dev19 (`e432be2`) aren’t present in 2.3. | 4 files `hook_cli`, `active_plan`, `lint`, `plan_cli` are similar to `e432be2`. The beta tests show that B1, B2, B4, and B6 are red on `4bb41b3`, while B6 is green. |
| FX-1 | `ids` sample with anchor (`^REQ-\d+$`) used as `ids` check finds no IDs | ID used but not defined, or defined twice, always reported with every valid sample; unusable samples are rejected at proposal; never pass empty |
| FX-2 | `validate_config` from data/ops has been given the short name 8.3. | Handle it immediately upon proposal (reject it, state the reasons for rejection). Do not reject names that are valid. |
| FX-3 | The file is inaccessible due to a blocked hard link (E4). | Do not read the prohibited files under any name that the operating system identifies as being the same file. The report has not been verified yet; it doesn’t cause any damage. |
| FX-4 | The bibliography does not contain any `.env` identifiers. It’s not labeled as D8 in the beta version. | Like `Port.files()` after B5: Remove the prohibited names from the designation. Do not read or compress them. Clearly indicate that they have been removed. link/junction remains disabled. The limit of 200 files remains unchanged. |
| KN-1 | Requests to upgrade the previous versions of other projects using the same ID. | It continues to deliver the items to the correct recipient, who is the worker who requested them. This is done through the original packaging process, just like in the case of the previous refusal. It doesn’t deliver the same items twice for the same project. |
| KN-2 | The general item is marked with `context add` 2.2, and the password is `lesson-`. This is read as a lesson. | That item is the subject of the project that has been recorded. Its ID does not match that of any actual lesson or other items related to that project. |
| KN-3 | `wiki history` Represents the complete code for another project. | Other projects only display 12 characters (like in “id”). They don’t display the full code. |
| KN-4 | The pages that were recovered from the external budget are only 2,000 pages in total. The pages that were rejected are still not recovered. | If id is actually true, then accept it. But if id doesn’t point to anything at all, then it still needs to be rejected. |
| DX (Add 30/10 after detecting the error) | The writing source is incorrect in the section where the leading punctuation mark is missing. (`../x` becomes `/x`, `.github/x` becomes `github/x`. There’s also a word like 2.2.) | `../x`, `./x`, `.github/x`, `.env.example` remain unchanged. The source is missing, and it never reaches the desired destination through the file with the same name in another place. The name that is prohibited from being used is still “not verified”. It cannot be read. |

<a id="105-điều-kiện-phát-hành"></a>

### 10.5 Conditions for issuance

| Condition | Source | Status at lock (fill when releasing) |
|---|---|---|
| All requirements 2.3 (§4, §10.3, §10.4) have corresponding code, tests, and evidence documented in the final snapshot. | §4, §10 | Reached above `fb3333b`: §10.6, BAO-CAO-2.3-DEV10 §7 |
| The regression 2.3 and the module 2.2 are related to the final snapshot. | roadmap §8.2 | Achieved on `fb3333b`: 565 tests on 2.3; 467 tests on 24 modules in 2.2 that did not pass the test. There were also 56 modules in 2.2 that did not pass the test. 4 modules did not function properly. In total, 49 modules passed the test, and 49 failed. There were 2 errors related to previous versions and environments (BAO-CAO-2.3-DEV10 §3.4). |
| Gate 2.2 on the final snapshot: All checks have been passed. The kit-guard is also functioning properly. | §1. Rules regarding previous versions | Achieved: 286/286. The kit-guard has been achieved. The decision `refused` was made due to 23 empty spaces that need to be filled in, just like in the case of beta. |
| Check the package from that snapshot: V1–V15, README. The first task, the test script, old data. Go back to 2.2. | roadmap §3.3, §8.3–5 | Achieved: 16/16 (plus V16), README 9/9. First task completed: 25/25. Test script: `DAT`/0. Data from dev5. Back to 2.2 (V7, README). |
| Release note, installation/testing instructions, limitations, directions for use | roadmap §8.5 | Achieved: `docs/CHANGELOG.md`, BAO-CAO-2.3-DEV10 §3.1 and §4, `README.md` of the package |
| The results are satisfactory from the owners, the pilots, and the providers. Everything is complete. | Roadmap §3.2, §10; R1 of the owner | Not yet: Not sufficient conditions for stability. |

Release type: prerelease `2.3.0.devN` according to §1 conventions ("prerelease 2.3.0.devN ... the following dev for A2/B/end"). Test pin `tests/test_g1_core.py` only receives `2.3.0.devN` (U1-20261029-V23-PIN-1), and the authorization of that U1 specifies not to include release; this turn does not automatically grant a new U1 to change the label to `b`/`rc`. Release target: as `v2.1.0` (commit version + changelog, annotated tag, push branch and tag up `origin` `git@github.com:tamnguyendev/one-crew.git`, private repo); no registry, PyPI or GitHub Release is configured.

<a id="106-sửa-test-và-bằng-chứng"></a>

### 10.6 Fixing, testing, and providing evidence

| Item | Commit | Test fails before the fix and passes afterward | Evidence from the package |
|---|---|---|---|
| KW-01…KW-12 (WI-01…03) | `33a4064`, `7633bb6`, `1c0c0f4`, `89b01eb` | `tests/test_v23_wiki_init.py` (18), `tests/test_v23_review_dev7.py` (34), `tests/test_v23_review_dev7_delta.py` (18): The values of init are red in the code `4bb41b3` (`D:\OneCrewRuns\v23\dev7\logs\wi-red-4bb41b3.txt`). | V15; first task (`init`, `wiki-empty`) |
| KW-13, KW-14 (WI-05) | `33a4064`, `7633bb6` | `tests/test_v23_wiki_init.py` | V15, V16 |
| KW-15 (WI-04) | The roads are available. | KB-12 | V8 |
| KN-1…KN-4 | `fb9a0b2`, `1c0c0f4`, `89b01eb` | `tests/test_v23_open_knowledge.py` (7): Red on `4bb41b3` (`kn-red-4bb41b3.txt`) | Regression |
| R15 B1, B2, B4, B6 | `f865ee2` | `tests/test_v23_r15_hooks.py` (14): 10 red colors on `4bb41b3` (`r15b-red-4bb41b3.txt`) | Regression |
| FX-1…FX-4 | `04ae80b` | `tests/test_v23_open_verifier.py` (65): 44 red colors on `4bb41b3` (`fx-red-4bb41b3.txt`) | Regression, gates, V14 |
| DX | `1cc9419` | `tests/test_v23_doc_locators.py` (7): 5 red colors on `4f6a707` (`dx-red-4f6a707.txt`) | Regression checks and gate |
| Review verifier (FX-R01, R02, R04, R05, DX-R01, R02) | `7a1ce5c` | `tests/test_v23_review_fx.py` (22): Red on `1cc9419` (`rfx-red-1cc9419.txt`); FX-R03, R06, R08 are expected to fail (within certain limits). | Regression checks and gate |
| Let’s review `7a1ce5c` again: D-R01…R06, R08, R09. | `376654d` | `tests/test_v23_review_fx.py` (plus 10 more): Red on `7a1ce5c` (`rfx2-red-7a1ce5c.txt`); `tests/test_v23_open_verifier.py` is blue again (D-R09) | Regression checks and gate |
| Let’s review `376654d` again: E-R01, R02, R04, R05. | `726aacf` | `tests/test_v23_review_fx.py` (plus 5 more): red on `376654d` (`rfx3-red-376654d.txt`) | Regression checks and gate |
| Reviewing `726aacf` (F-R01) once again | `3f3edb7` | `tests/test_v23_review_fx.py` RoundFourDocs.test_f01: Red on `726aacf` (`rfx4-red-726aacf.txt`) | Regression checks and gate |
| Check `3f3edb7` (G-R01, G-R02) | `0c6074f` | `tests/test_v23_review_fx.py` RoundFiveDocs: Red on `3f3edb7` (`rfx5-red-3f3edb7.txt`); The reviewer’s probe check4 has passed. | Regression checks and gate |
| Race `.onecrew` (gate above `c6d8477`, `R03/check.t41_gaps`) | `01c5831` | `tests/test_v23_review_fx.py` OnecrewRace: Red on `0c6074f` (`race-red-0c6074f.txt`); `t41_gaps` separately: 2/3 is broken → 6/6 | gate |
| AL-01 Images of the nodes’ boundaries. AL-02 Reader for the wiki (blocker alpha). FX-R06 | `6d504c0` | `tests/test_v23_alpha_links.py` (10): 8 red points on `01c5831` (`red-01c5831.txt`); `tests/test_v23_review_fx.py` x04 as a regression test. | Alpha stream S5 (red in the dev7 package, green in the alpha package) |
| Alpha workflow in the trial script | `dd52cf5` | `alpha_flow.py` in package dev7: S0–S4 are satisfactory; S5 is defective. | `verify/thu-goi.ps1` Step 4 |
| B2 identifies the commands for viewing data; it saves the bytes after two reads. | `a0354ff`, `d705001` | `tests/test_v23_beta_identity.py` (13): b01–b03, b06 are red in `1c378e6` (`b2-red-1c378e6.txt`); b07–b13 are from the review (b12 is red in the alpha code; b13 is cone-sparse, from reviewer’s probe15; corrected in `d705001`); `tests/test_v23_alpha_links.py` a06 is red in the alpha code. | Regression checks and gate |
| P1 from Codex’s dev9 review: gap between the check and the read | `06f55e5` (First version; rejected by reviewers). `6d48333` (Redesign: pinned for further consideration). `26eb8fc`, `570c64e`, `1cf3112`, `3265147` | `tests/test_v23_beta2_race.py` (22): r01–r06 are red in `d705001` (`p1-red-d705001.txt`). r11–r15 are red in `3c1687a` (`p1r3-red-3c1687a.txt`). r17 is red in `26eb8fc`. r18–r19 are red in `570c64e`. r20 is red in `1cf3112`. The reviews are independent of each other (CRLF, `text=auto`). The files are large in size (`;`, MAX_PATH). The filter is clean. The files are moved to the correct directory. Symlinks are used to link directories. The files are converted into repos. Junctions or directories with `.git` errors are not considered valid. | Recursion, gates, and package checking |
| P2 from Codex’s dev9 review: gate counts | `563e0a4`, `e88b250`; U1 `GATECOUNT-1..3` | `tests/test_v23_gate_counts.py` (7): Red on `d705001` (`p2-red-d705001.txt`). c07 is also red on `563e0a4`. | gate |
| P2 Review Codex dev9: Execution source, number of tests for B2 | `3a0d834` | — (Corrected text) | Report Dev9 §3.5, §7 |

FX-3 (§10.4) with the Git artifact: According to the reviews FX-R01 and D-R03, a name like “hard link” or something similar is not allowed. Similarly, `plan approve` is rejected along with its reasons, rather than being left unchecked and not causing any problems. This is a limitation that has been established (`docs/v23/tools/limits-final.md`), not something that can be changed. Similarly, FX-R08 also prohibits the use of directories without a Git name.

Independent review (based on risk factors: identification, rights, lifecycle of knowledge, logic of decision-making): BAO-CAO-2.3-DEV7 §8. R15 does not perform individual reviews: 4 files are compared byte by byte. `e432be2` Have passed through the gate. 2.2 In beta dev19), 2.3 Don’t fix them at all.
