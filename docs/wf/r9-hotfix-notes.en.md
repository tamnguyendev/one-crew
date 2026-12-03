<a id="round-9--hotfix-d1d4-từ-bài-thử-sdk-2610"></a>

# Round 9 — hotfix D1–D4 from test SDK 26/10

Authorization: owner, chat Claude Code 26/10/2026 ~09:50: "Make hotfix contract OneCrew for D1–D4 on wf-codex, pass gate, then rerun test SDK on new wheel." Source of error: `docs/wf/SDK-TRIAL-2026-10-26.vi.md` §3, proof `D:\OneCrewRuns\sdk-trial\evidence\`.

<a id="phạm-vi"></a>

## Scope
- D1–D3 (`onecrew/common_verification.py`, possibly `onecrew/v2/verifiers/command.py`): compare the candidate tree without using `git add -A` of the new repo; build the index from the sealed tree and refresh content with `core.filemode=false`, applying no ignore (even global), keeping the gitlink entry. Actual file changes must still produce a different tree (negative control).
- D4 (`onecrew/common_executor.py` / `onecrew/artifact_core.py`): the next resume `continuation` returns `files: []` without continuation = partial candidate is sufficient → produced with file of artifact resume; the empty return without resume is still rejected.
- New test registered: `tests/test_wf_r9_candidate_tree_fidelity.py`, `tests/test_wf_r9_resume_empty_files.py` (check `check.r9_candidate_fidelity_resume`).
- Do not change contracts, acceptance or other registry; do not touch the real window.

<a id="quy-trình"></a>

## Processes
1. Sonnet implements red-first (agent), Fable review diff + runs targeted tests.
2. U1 record for each edit file (`wfkit/u1/U1-20261026-R9-*`).
3. Snapshot 2.2.0.dev9, full gate background (no code correction when gate runs), package + verify from artifact.
4. Rerun the SDK test on wheel dev9 (new venv) with the two approved roots from rev 4.

<a id="kết-quả"></a>

## Result
(fill in when real results are available)

<a id="phát-hiện-thêm-khi-chạy-lại-trên-dev9-10381050"></a>

## Additional detection when rerunning on dev9 (10:38–10:50)
- D1–D4 exhausted: `engine verify` runs on both repo (node-verifier-receipt), M1 command executed in checkout.
- M1 fails as designed: worker writes `publish.yml:32` (filename is empty) → "file:dong not working". Fixed node instruction (full path is the same as the key in source).
- **D6 (new, runtime):** after verify fail opens finding RF1, a `engine revise` changes the deleted node generation `verification_receipt` → `engine repair` rejects ("Repair requires the latest node verification receipt"), `findings resolve` needs a newer pass receipt but all nodes are blocked → stuck by RF1. Exit usable: change the punctuation/lowercase in the node spec check (wording-only, not U1) to register finding stale marking. Fixed: repair/resolve must accept the last failed receipt of the previous generation, or revise after fail must manually switch finding to stale/superseded.
- Deadline root not extended by revision 4 (budget.group keeps `source_approval` rev 1): sdk to 12:55, sample to 11:55; estimate must be forced down [30,200]/[30,150].
- Inherited node sequence prompts to exceed 80.000: `input_artifacts` of the previous node carries the source file of the previous cluster (context of the entire manifest), not just the write file. Change to a standalone node (read cluster + two small frame files, write `parts/Kxx.md`); K01 (sdk), K01+K02 (sample) keeps verified status.
- D7 (runtime, design limit): Integration nodes must depend on all nodes and receive the context of all producers inline → with repo ≥ several hundred KB, KZ always exceed 80,000 characters (held). Need: integration only receives producer's record (not read file), or worker has a read tool.
- D8 (runtime): `engine revise` verified `sum(budget_calls của MỌI node) ≤ calls còn lại`, even verified node → root end cannot fix the built-in node ("needs 23 calls but the root has 15 left").
- **D9 (runtime).** `budget.group` still points to revision 1 of `source_approval`. The 60 calls and 480 minutes approved in revisions 3–4 therefore do not apply. The sample still shows 40 calls and an 11:55 deadline.
- The real result comes to 11:25: sample 21/21 node cluster verified (M1 pass), KZ held (conflict writes two frames between K01/K02 → needs KZ owned, but revise is blocked by D8); sdk 16/34 verified, running.
