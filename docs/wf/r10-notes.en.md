<a id="round-10--khép-22-theo-review-codex-2610-lượt-10"></a>

# Round 10 — closing 2.2 findings from Codex’s 26 October review

Authorization: owner, chat Claude Code 26/10/2026 ~13:30, paste Codex directive 10 verbatim ("I authorize this task once. Split tasks, fix code/test/config, run verifiable and handle errors within assigned scope; do not ask me to approve each task"). Technical decisions by authorization; not direct signature for each line. Read documents: ROADMAP-CLAUDE-HANDOFF.vi.md (26/10 09:53), ROADMAP-DESIGN-20261026.vi.md (26/10 09:54) §2.6/§4/§5/§7, ROADMAP.vi.md §0. This = 2.2 / L0; do not drag core-tools 2.4. Inputs: hotfix R9 aa466ce, snapshot dev9 da96db8 (gate running), docs 71c5b1f.

<a id="tách-việc-ownership-file"></a>

## Separation of work (ownership file)
| Agent | Model | Scope | File |
|---|---|---|---|
| A | Opus | D6 finding/repair passes revise; D7 context integrates output producer + end prompt gauge only; D8 barely revise according to rest run; D9 hold guard, find valid extension mechanism | onecrew/v2/{repair_tasks,findings,finding_scope,internal_plan,engine,recovery_policy}.py, common_executor.prepare, tests/test_wf_r10_d6/d7/d8 |
| B | Sonnet | Check output declaration + reference file:line in node output text (strict grammar, unresolvable/unverifiable = fail), negative control via real CandidateChecker, extra files outside sealed tree, tool rechecks 55 clusters on ledger copy | common_verification.py, v2/verifiers/output_refs.py, tests/test_wf_r10_output_refs, tests/test_wf_r10_tree_extra_file, docs/wf/audit/tools/reverify_nodes.py |
| C | Sonnet | cp1252 console, PowerShell command real run, README/provider matrix match wheel, AUDIT-92 consistent | entry console, README, BAO-CAO-SANG, docs/wf/audit/* |
| Point of contact | Fable | Separate test ledger (consistent copy), slice 7 large files, built-in + U1, snapshot dev10, gate, bundles, packages, legacy/rollback, recheck 55 clusters + KZ + M2 on the end wheel, 92 table, handover | — |

<a id="sổ-thử-riêng"></a>

## Separate test ledger
`D:\OneCrewRuns\sdk-trial\state-sdk-trial` = copy of state-v2-real at 13:35 (sqlite backup API + copytree plans/snapshots/attempts/worker-io; ORIGIN.txt). Real ledger does not write after 12:05. Trial project: existing clones `D:\OneCrewRuns\sdk-trial\vn-sign-{sdk,sample}` (same project_path in receipt, do not swap paths). Venv: `venv dev9` (will be replaced by venv dev10 from final package).

<a id="coverage-7-file-lớn"></a>

## Coverage 7 large files
The worker doesn’t have the necessary tools to read the data according to section (2.4). In 2.2, the starting point creates a slice that corresponds to the correct line of the source code. This is done without any modifications at `docs/onecrew-review/slices/<file>.L<a>-L<b><ext>` and INDEX.md. The new node reads the slice. The reference must include both the base address and the number of lines in the source code (as indicated by the offset in the goal). This way, the machine can correctly interpret the reference and locate it in the candidate tree.

<a id="kết-quả"></a>

## Result
See `BAO-CAO-R10-2026-10-26.vi.md` (single line status, §6, §8) and gate/package item below.

<a id="phát-hiện-trong-lúc-chạy"></a>

## Detection at runtime
- `tests.test_g1_core.test_the_model_id_is_written_in_one_module_only` (register, release R0x) is red from 3284941 commit because TAKEOVER §13.4 write literal model id → gate da96db8 will red this check (write correctly, do not edit the running gate). Edit the documentation for dev10 (replace literal with description). Agent C also reports 3 red test closures because agent B's new module `output_refs.py` has not been added yet `py-modules` → will connect when integrating.

<a id="gate-da96db8-dev9-10161418-song-song-bài-thử--defender-chưa-loại-trừ"></a>

## Gate da96db8 (dev9, 10:16–14:18, parallel test + Defender not excluded)
`%TEMP%\wf-snapshot-gate-20261026-da96db8`, log `D:\OneCrewRuns\wf-dev-logs\snapshot-gate-da96db8.txt`, wheel sha256 `1580e948…18c4e1a`: **refused** — 269 checks with receipts, 268 passes, 1 red `PL/check.wheel_closure` ("not a real passing test execution"), 1 document-selfcheck; 2,152 pass tests, 2.151 pass, 0 skip; acceptance partial 14 / blocked 10 as dev8. Proof of da96db8, no new revision certificate (R10). No dev9 (gate refused) package.

<a id="tự-kiểm-tài-liệu-t38a-chạy-lại-1425-read-only-problems-4--toàn-bộ-trong-tài-liệu-do-codex-quản-lý-ngoài-checkout"></a>

## Self-checking of T38a documents (rerun 14:25, read-only): PROBLEMS: 4 — all in Codex-managed documents (outside checkout)
- K-LINK: `00-THIET-KE-WORKFLOW-CHUNG.vi.md:469` anchor without `../ROADMAP.vi.md#2-hiện-trạng-và-giới-hạn-xác-minh` (ROADMAP 26/10 change title §2).
- K-OWNER ×3. ROADMAP.vi.md lines 46, 345 and one other line describe owner actions without linking them to U1–U4, approval or acceptance. The dev10 document self-check will refuse the gate until Codex updates ROADMAP/00. These Codex-owned documents are outside the entry’s scope (external E). Log: `D:\OneCrewRuns\wf-dev-logs\doccheck-r10.txt`.

## Gate abb570a (dev10, 14:26–16:06)
`%TEMP%\wf-snapshot-gate-20261026-abb570a`, log `D:\OneCrewRuns\wf-dev-logs\snapshot-gate-abb570a.txt`, wheel sha256 `78f0c73e109159066e148551dbd83af9eccfbadba3d3a6fbae211dacd48ed0f5`: **272/272 check implementation reached** (3 new R10 checks), 2,196 test pass, 2,196 pass, 0 skip, intact; decision `refused` only because of document-selfcheck (T38a: 4 issues in ROADMAP/00 managed by Codex) and acceptance partial 14 / blocked 10 (as dev8). Time 1 h 40 (after excluding Defender).

<a id="gói-dev10-abb570a--kiểm-từ-artifact-16301645"></a>

## dev10 package abb570a — check from artifact (16:30–16:45)
Bundles 10/11 pass (`--first-release`; R06 restarted because "live state or monitor changed"; RP refused: no W45 for this wheel). Package `D:\OneCrewRuns\wf-handover-abb570a` (632 files). **verify_package: refused** in `clear_old_digest` — previous version (dev8) listed root plan-ns `smoke approved` but oracle expects "not listed" (assuming previous version didn't have a namespace, right for dev3, wrong for dev8); steps 18 OK. **legacy_continuation: refused** in `legacy_root_built` — script inline `anchor()` got `None` (dev8 wrote anchor/key different from dev3). Two errors are in CONTROL in package, not wheel; assign agent D to fix red-first → need snapshot dev11 + gate + new package.

<a id="gate-73d6c77-dev11-17041853--gói"></a>

## Gate 73d6c77 (dev11, 17:04–18:53) + package
`%TEMP%\wf-snapshot-gate-20261026-73d6c77`, log `D:\OneCrewRuns\wf-dev-logs\snapshot-gate-73d6c77.txt`, wheel sha256 `448e8984fc26997b7e4932de5025f9d49c03fc014da1980a97899b1beedef9be`: **272/272 check passed**, 2,208 test / 2,208 pass / 0 skip, intact; decision `refused` just because document-selfcheck (Codex docs) + acceptance partial 14 / blocked 10. Bundles 10/11 pass once (RP refused: missing W45). Package `D:\OneCrewRuns\wf-handover-73d6c77` (632 files). **verify_package PASS (26 steps)**, **legacy_continuation PASS (15 steps)** from copy in package (`D:\OneCrewRuns\wf v\73d6c77`). audit_merge 73d6c77: 92 ID Done 62 · Partial 26 · Blocked 4.0 changed.
