<a id="onecrew-23--bàn-giao-230dev4-sau-review-codex-dev3"></a>

# OneCrew 2.3.0.dev4 handover following Codex’s review of dev3

Writer: Claude (Opus 5.5), lead deployment 2.3, 29/10/2026, as per user directive 29/10 ("Continue to improve OneCrew 2.3 from Codex review dev3..."). This is an author's self-test, not a Codex review, not a pre-acceptance test. Common roadmap and 92 beta tasks not modified; no push/tag/publish; no real provider calls in this turn. Previous report: [BAO-CAO-2.3-DEV3-2026-10-29](BAO-CAO-2.3-DEV3-2026-10-29.en.md) (added corrections at the beginning).

**No handover (29/10 ~11:00):** built `2.3.0.dev4` package (`84940f7`, wheel `b3a63d1f…`) and checked from package 12/12, rehearsal README 9/9 and first task 23/23. Then independently reviewed the revision for additional errors: the general record was replaced now without `--plan`, and the review result was "lent" between two records with the same id. I stopped gate on `84940f7` (not counted as reached). Revision and replacement package: [BAO-CAO-2.3-DEV5-2026-10-29](BAO-CAO-2.3-DEV5-2026-10-29.en.md). The bottom is the draft at dev4 package build, remaining the same.

Which version: The version in `docs/` of the package is the one at build time: §1, §5 and §7 (the "later") are only available in the version in checkout `D:\TamNT\Workspace\11.OneCrew\wf-v23\docs\v23\BAO-CAO-2.3-DEV4-2026-10-29.vi.md`, written after checkout. The package does not certify itself.

| | |
|---|---|
| Code | fix P2 in `6a8e400`, U1 in `26a51c5`, package tool (V12) in `a276462`, local branch `claude/onecrew-2.3` (worktree `D:\TamNT\Workspace\11.OneCrew\wf-v23`); Codex review milestone `0594a43` (package `2.3.0.dev3`, unchanged) |
| Version | `2.3.0.dev4` (package dev2/dev3 remains the same, no overwriting) |
| Trial package | `D:\OneCrewRuns\v23\pkg\onecrew-2.3.0.dev4-final` (commit, wheel and hash: `README.md`, `manifest.json` of package) |

<a id="1-đã-sẵn-sàng-test-chưa-trong-phạm-vi-nào"></a>

## 1. What is ready to test?

<!-- dev4:verdict -->
_Record after checking package (copy in checkout)._

Test scope as dev3: A1, A2, B on private project copy and root state, Windows, native worker of engine (Claude Code CLI 2.1.286, subscription); manoeuvre using pseudo `claude`. Not for real or task windows.

<a id="2-p2-của-review-codex-dev3-tri-thức-general-và-khả-năng-áp-dụng"></a>

## 2. P2 of Codex dev3 review: general knowledge and applicability

**Error (Codex, 29/10):** On Windows, a general record `verified` occurs under certain conditions `platform: linux`.
- `wiki show --plan P1` excludes it (`not_applicable`);
- `context retrieve --scope general` and `context retrieve --plan P1 --scope general` still pay `label: verified`, `stale_reason: null`.

Codex replayed via CLI of wheel dev3 installed (`D:\OneCrewRuns\codex-v23-dev3-review-20261029\installed-general-condition-probe.json`, `-control.json`).

Cause: `context.judged` (code dev3 `onecrew/v2/context.py:389`) only takes the review result of `knowledge.for_root` for scope item `project`. Item `general` is only compared to `knowledge.status_by_id` (`context.py:376`), i.e. life cycle (recall, storage, replacement), no review of condition or certainty. Report dev3 §2 so claims wider than real behavior.

**Fix (smallest solution, same reviewer, no extra selector or archive):**
- `onecrew/v2/knowledge.py:1222` `for_root` → `_for_reader` (`:1246`) considering the general record (`:1254`), which is equal to `_collect`/`_decide` of the knowledge packet, for the reader:
  - root of `--plan`;
  - or, when there is no `--plan` (`:1235`), the project has no root: no files, no nodes, the environment is the running process (`_environment`, `:116`).
- The review results of each root are remembered in the command memo (`:1273`), so `--plan` does not review the same root twice.
- The general record does not pass through the "root other than the newer record" branch (`:1259`), which is only for the root's knowledge.
- `onecrew/v2/context.py:358` `judged(…, plan=)` uses that result for general (`:374–377`, `:396–397`). A general 2.3 record that the review step did not overlay (error, or not in the result) never appears as it currently is (`:405`).
- `onecrew/v2/evidence_cli.py:109` passes `--plan` onto `judged`.

Post-edit behavior, in all forms `context retrieve` returns general scope (no/yes `--plan`, scope `general`/`both`, yes `--revision`):

| General-scope record | `wiki show --plan` | `context retrieve` |
|---|---|---|
| Condition false here | not assigned (`not_applicable`) | `stale`, "not applicable now: platform is win32, the entry holds for linux" |
| uncheckable condition (`model` without node, literal condition) | `lead` | `stale`, "cannot be checked now: …" |
| Condition true | `fact` | `verified` (unchanged) |
| Revoked / Replaced | no delivery | not shown; `wiki history` keeps `withdrawn`/`superseded` with original label |
| Written with 2.2 (text condition, not evaluated by 2.2) | `lead` | Retain the 2.2 label under the existing R2-09 compatibility rule |

The original label stays at `stored_label`; source and condition remain the same. Project item, read permissions, project/root isolation, lifecycle and `onecrew continue` (project scope only) remain the same.

**Negative control red → green (same data, same expectation):**

| Run | Failed on dev3 | Passed after the fix |
|---|---|---|
| `tests/test_v23_codex_review_dev3.py` (8 tests via `onecrew.v2.cli.main`, temporary ledger) | code dev3 (= `0594a43`): 4 negative controls failed, 12 subtests, all `'verified' != 'stale'`; 4 controls passed (`D:\OneCrewRuns\v23\dev4\logs\red-0594a43.txt`) | `6a8e400`: 8/8 (`D:\OneCrewRuns\v23\dev4\logs\green-dev3tests.txt`) |
| CLI of wheel installed in clean venv outside checkout, `scenario_codex.py general`, oracle `verify_milestone.general_problems` | wheel dev3 package `30e6b7e6…ac0ec43`: 8 errors, correct those two records in 4 formats; all controls reached (`D:\OneCrewRuns\v23\dev4\cli red dev3\general-cli.json`) | wheel development `dfcc9c62…` (not artifact delivery): reaches (`D:\OneCrewRuns\v23\dev4\cli green dev\general-cli.json`); on the wheel of the package: step V12 (§5) |

## 3. U1

Directive 29/10 Section 3 permits recording a narrow-scope U1 exception on branch 2.3 for exactly three Codex changes reviewed via diff. The current mechanism supports delegation: U1 is a file `wfkit/u1/<id>.json` with `authorized_by`, not an owner command on the ledger. Therefore, I recorded it, and no owner step was altered.

| U1 | File | Old → new hash (CRLF read as LF) | Fix commit | Reason |
|---|---|---|---|---|
| `U1-20261029-V23-PIN-1` | `tests/test_g1_core.py` | `8e824df8…` → `1d454de4…` | `f045a0b` | line version `2.2.0.devN` → `2.3.0.devN` |
| `U1-20261029-V23-PIN-2` | `tests/test_wf_r03a_executors.py` | `c02af0a5…` → `6fc526c5…` | `72b1b22` | real executor list (add 2 runtime executors), still matches the whole list |
| `U1-20261029-V23-PIN-3` | `tests/test_wf_r7_t51b.py` | `ee3f22ce…` → `10023df8…` | `3d96f5b` | Mutant removes both filter layers. Add controls to show each layer still works independently. |

Before writing checked:
- The hash of version `95bb7a6` and the current version match kit-guard;
- each file has only one correct commit from `95bb7a6`;
- diff does not delete checks, does not open oracle, does not make other changes.

Each record states `authorized_by` = directive 29/10 ( verbatim quote) and specifies that it is not the owner's direct signature, not the acceptance. Kit-guard development of gate: before writing rejects exactly 3 files, after writing pass (`D:\OneCrewRuns\v23\dev4\u1\kitguard-before.json`, `kitguard-after.json`). No U1 for other files. Do not change manifest kit, acceptance criteria or checkout `wf-codex`.

<a id="4-a1a2b-còn-requirement-nào-chưa-đạt"></a>

## 4. A1/A2/B Are there any other requirements that haven’t been met yet?

- **A1-R4, A2-R2** (history ≠ current application; project/general conditional): at dev3 wrong on line `context retrieve` for record general (§2); now reached.
- Left as dev3 §3 report. The root spaces thu/pilot/provider of 2.2 (Partial/Blocked) remain the same: this turn there is no new evidence for them.
- Specify limit: general item in 2.2 keeps label 2.2 in `context retrieve` (uncheckable free text condition; knowledge package considered as clue). Cost of additional consideration for general record when there is no `--plan` not measured separately.

<a id="5-gói-kiểm-từ-artifact-gate"></a>

## 5. Package, check from artifact, gate

<!-- dev4:section5 -->
_Record after checking package (copy in checkout)._

<a id="6-cách-cài-và-chạy-task-đầu-tiên"></a>

## 6. How to install and run the first task

According to `README.md` of the package and `examples/first-task/README.vi.md`:
1. check the wheel hash;
2. 12 step test jog;
3. create new test venv (optional path) and `pip install --no-index` wheel;
4. Complete the first task in part A with `claude` fake, then part B with the real Claude Code CLI logged into subscription (plan approval step `onecrew owner approve` run by the owner in their own terminal).

Return 2.2: wheel `wheel/previous/`, same as each beta packet byte.

<a id="7-bảo-toàn-beta-và-cách-ly"></a>

## 7. Beta conservation and isolation

- **Before doing (29/10 09:18):**
  - package `D:\OneCrewRuns\wf-handover-34eb7c4-hs2`: 687/687 line `SHA256SUMS` matches, 0 file modified after 28/10 13:30;
  - `hook-projects.json` true SHA256 `884335df…`, last modified 28/10 16:29;
  - checkout `wf-codex` in `95bb7a6` **hasn't been committed yet by another session** (7 file code + `tests/test_wf_r15_beta_signsdk.py`, edited 09:03–09:14 today, not mine; fingerprint `D:\OneCrewRuns\v23\dev4\beta-check\wf-codex-before.txt`). This time no read, no edit, no run in that checkout.
- **After making:**

<!-- dev4:beta-after -->
_Record after checking package (copy in checkout)._

- **Isolate:**
  - private worktree `wf-v23`, `wf-v23-dev4` (regression on fixed commit);
  - new venv outside checkout;
  - `TEMP`/`LOCALAPPDATA`/`APPDATA` separate for test process;
  - temporary ledger;
  - do not call the real provider;
  - It doesn’t change anything related to PATH, the registry, the provider configuration, hooks, or the common Claude settings.

<a id="8-còn-blocked-và-quyết-định"></a>

## 8. And Blocked and Decided

<!-- dev4:blocked -->
_Record after checking package (copy in checkout)._
