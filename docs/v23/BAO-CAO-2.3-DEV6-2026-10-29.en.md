<a id="onecrew-23--bàn-giao-230dev6-sau-codex-review-gói-dev5"></a>

# OneCrew 2.3.0.dev6 handover following Codex’s review of the dev5 package

Writer: Claude (Opus 5.5), lead deployment 2.3, 29/10/2026, as per user directive 29/10 ("Continue to improve OneCrew 2.3 from Codex review dev5..."). This is an author's self-test, not a Codex review, not a pre-acceptance, not a release, not a general roadmap push/tag. and 92 beta tasks not fixed; not calling real providers. Previous report: [BAO-CAO-2.3-DEV5-2026-10-29](BAO-CAO-2.3-DEV5-2026-10-29.en.md) (added a correction at the beginning: the sentence "local section closed" there is incorrect).

> No handover; replaced by `2.3.0.dev7`: [BAO-CAO-2.3-DEV7-2026-10-30](BAO-CAO-2.3-DEV7-2026-10-30.en.md).

The `docs/` version of the package is the one that was built at the time of the package build. Sections §1, §5, §7 (the "after") and §8 are only available in the checkout `D:\TamNT\Workspace\11.OneCrew\wf-v23\docs\v23\BAO-CAO-2.3-DEV6-2026-10-29.vi.md` version, written after the checkout. The package does not certify itself.

| | |
|---|---|
| Codex milestone review | package `2.3.0.dev5`(`b3ecc57`, wheel `da500499…`), proof `D:\OneCrewRuns\codex-dev5-handover-review-20261029` |
| Code | local branch `claude/onecrew-2.3`: P2-C/P2-D `b32ae19`, P2-B `ebcfa20`, package engine `844b1e5`, P2-A `fca2813` (combined `80b9ff9`), post-review fixes independent `926bdcf`, `a87389f` (combined `98eb283`), `4516cc5`, `3cfe327`, `ab25e1c`; snapshot `4bb41b3` |
| Version | `2.3.0.dev6` (dev2...dev5 package remains the same, no overwriting) |

<a id="1-đã-sẵn-sàng-test-chưa-trong-phạm-vi-nào"></a>

## 1. What is ready to test?

**No handover.** Package `2.3.0.dev6` passes every check from package (§5), but gate on `4bb41b3` stops at 155/286 check (§5) and dark directive 29/10 extends range 2.3 ( wiki creation when `init`, points are open at §3) before gate runs. Alternatives: `2.3.0.dev7`, [BAO-CAO-2.3-DEV7-2026-10-30](BAO-CAO-2.3-DEV7-2026-10-30.en.md).

Test ranges such as dev5: A1, A2, B on private project copy and root state, Windows, native worker of engine; rehearsals using dummy `claude`. Not for real or task windows.

<a id="2-bốn-lỗi-của-codex-review-dev5"></a>

## 2. Four bugs of Codex review dev5

<a id="21-p2-a--script-thử-báo-đạt-bằng-log-cũ"></a>

### 2.1 P2-A — old log test script

- Cause: `D:\OneCrewRuns\v23\thu-goi-dev5.ps1` reads reports without checking which run they belong to. Codex puts the reached log in the resulting directory and reruns: first task rehearsal refuses to run because the directory is not empty (exit 1), but script still reads old log, prints 21/21 and "DAT", exits 0.
- **Fix:** new script `docs/v23/tools/thu_goi.ps1`, package named `verify\thu-goi.ps1` (`fca2813`, written by a Sonnet agent, logical score reached by my independent review).
  - Read version, commit, wheel from `manifest.json` of the package; check hash wheel; check manifest, wheel and two matching tools `SHA256SUMS`.
  - The resulting directory has something rejected before running (code 2).
  - Run both tools, check exit codes one by one. Reports are received only when: not available before the tool is run; start time and write time are not earlier than run time; write the correct package, version, commit (checker: both name and hash wheel; rehearsal: working directory, installed version, `package_unchanged`); all required steps reached, counted from the step list itself.
  - Print only `DAT:` and exit 0 when no problems exist; exit 1 when run but fail.
- **Red → Green:** `tests/test_v23_owner_wrapper.py` (22 tests, fake package). Codex case: exact copy of dev5 script in `DAT`, exit 0; new script rejects, exit 2. Real run on dev5 package (read-only): passes 12/12 and 23/23 (AI step should be `fixture`); re-run same directory: rejects, exit 2.
- **Remaining:** valid owner test (`D:\OneCrewRuns\v23 thu cua anh dev5 20261029-155825`) and dev5 script (proof of error) not fixed.

<a id="22-p2-b--hai-project-dùng-chung-một-khóa-tri-thức"></a>

### 2.2 P2-B — two projects share a knowledge key

- Cause: `knowledge.ledger_id` set id `ctx-<key>` without project. Two projects with the same root state write general with the same `--key`, then become one subject: new copy covers old copy, this project recovers its own copy as the other project's copy disappears, the other project cannot recover its own copy (`installed-collision.json`).
- **Edit (`ebcfa20`, then `926bdcf`, `4516cc5`, `3cfe327`, `ab25e1c` after review):**
  - The subject of the project recorded it. The project's own copy retains the id, so data from a project reads as before. The general copy of a different project is `ctx-<key>@<12 ký tự>`; the 12 characters are taken from the first task of that project in the ledger (random), so the path cannot be inferred. The key cannot contain `@`, so the id of another project cannot be simulated.
  - Targets for retrieval/storage and references (`supersedes`, `derived_from`, `conflict_with`, `contradicts`) are read by the namespace of the recorded project. Only the host project can be retrieved; id `…@<dấu của mình>` is understood as its own copy; ids that do not point to a record, lesson or wiki entry are rejected.
  - The pre-revision reference (format ≤ 2) keeps the write meaning: the latest subject carries that key that the project sees when writing. Worker rejections from the package before upgrading are mapped through the original event. The wiki has no timeline: the plain id reads by the project, and any plain ids that the other project's general matches are reported (`wiki pages` and the package) with the id to write.
  - In a project, a “key” represents a subject: that is, the record of that subject in the other scope is rejected. The old data has both scopes: the other project still receives the published version of the data (nothing is mentioned about the version that isn’t shared). The owner sees this version in `published` within `wiki history`. The retrieval of a record from one project and a neutral record are combined, and this combination is valid for all projects. `ctx-<key>@<dấu của chính project>` specifies its own version.
  - The key starting with `lesson-` is for lesson: the new record cannot be retrieved; the old 2.3 records carry that key under project rules.
- **Red → Green:** r02b, r02c, r02d (`tests/test_v23_review_dev4.py`) were expected failures on dev5, now are regular tests and passed; `tests/test_v23_codex_review_dev5.py` (10), `tests/test_v23_review_dev6.py` (17), `tests/test_v23_review_dev6_delta.py` (14). Via the CLI of the installed wheel, same scenario: wheel dev5 has 14 errors, fixed wheel has no errors (§5).
- **Legacy data:** ledger written by wheel dev5 (two projects sharing a lock, retracted, old `--supersedes` type), read by new wheel: version of A reappears, version B remains retracted, old `--supersedes` retains meaning, A can retract its own version (dev5 refuses); wheel 2.2 can still read that ledger (§5).

<a id="23-p2-c-và-p2-d--verifier-tài-liệu"></a>

### 2.3 P2-C and P2-D — document verifier

- **Causes:** `Port.files()` stops the entire process when the name being checked out is considered to be prohibited from being read (`.env.example`…). The error message displayed is “outside of the checkout” (P2-C). With the provided example text, `[S1][S2]` is interpreted as a reference link `[s2]`, which is not defined yet (P2-D).
- **Fixed:**
  - Selectively receive R15 beta fixes (`e432be2`): correct three files `onecrew/snapshots.py`, `onecrew/v2/verifiers/port.py`, `onecrew/v2/verifiers/doc.py` (branch 2.3 have not changed them; after receiving the same line `e432be2`) and the test B5/B3 accompanying (`b32ae19`). Other fixes of R15 (B1, B2, B4, B6: hook, plan lint) do not fall under this error, do not receive.
  - Independent review found four more points in this area, corrected in `a87389f`: citation pattern with anchor (`^S\d+$`) covering undefined `[S1][S9]`; `[S1][ S9 ]` not reported; file banned from reading by short name 8.3 (`ENV~1.EXA`, preexisting); link/junction bearing banned name no longer stops the run. Now a common citation definition for source and link checking; short name is blocked after resolution; link bearing banned name is still a violation of scope.
- **Red → Green:** `tests/test_v23_r15_port.py` (22 tests: 9 failed + 7 errors on dev5, passed), `tests/test_v23_review_dev6_port.py` (20 tests: 15 red, passed). After installing wheel: wheel dev5 has 4 errors, fixed wheel has no errors (§5).

<a id="24-review-độc-lập"></a>

### 2.4 Independent Review

Risk-based review (instructive 29/10): the identification/rights/knowledge lifecycle and logical scoring of the test script are reviewed independently; the verbatim reception from R15 is checked by the test of R15 and reviewed collectively.
- Round 1 (Agent Opus, on `ebcfa20` and `b32ae19`): 15 points (1 P1, 9 P2, 5 P3). 7 points due to corrections. 8 points from previous rounds – corrections are made in `926bdcf` and `a87389f`.
- Round 2 (with the same agent, on `926bdcf`): 8 new points (2 P2, 6 P3). Most of these points were due to the correction of R7 – which was corrected at `4516cc5`.
- Round 3 (the same agent, on `4516cc5` and `a87389f`): no more P1/P2 points; 4 P3 points (E1–E4). E1–E3 edited on `3cfe327`: the id with the project's own seal, D6 according to the second option of the review (the owner sees the published version; the other project sees nothing about the unshared version, does not read more); E4 (hard link, pre-existing) recorded in §3. 708 test of the reviewer on `4516cc5` reached, except for 2 environmental errors (no Codex CLI; a test needs TEMP on C:). Short check on `3cfe327`: no P1/P2; `published` only appears in `wiki history` of the owner (no packet, no other project); a P3 point displayed (F1: `published` and the recovered version) edited on `ab25e1c`.
- Report and probe: `D:\OneCrewRuns\v23\review-dev6\review-p2b.md`. The probes are kept as tests; whichever probe changes expectations according to the selected design, the test docstring tells the reason.

<a id="3-còn-mở-ngoài-bốn-lỗi"></a>

## 3. Open, in addition to four bugs

- An attempt sent before the upgrade requests a general copy of another project using the old id: the next time it can receive the same project key.
- The general entry is written in `context add` type 2.2 with the key `lesson-…` still read as lesson.
- Check `ids.pattern` The verifier of the documents has the same drawbacks as the template. (Apart from R9–R14, everything else remains unchanged.)
- `validate_config` of adapter data/ops still receives short name 8.3 at suggested time (no checkout for resolution); at runtime rejected at read.
- `wiki history` presents full project code of another project record (preexisting; not in the worker package).
- Files are forbidden to read through hard links in checkout (E4, pre-existing); Git checkout and snapshots do not create hard links.
- The acceptance, pilot, and provider spaces of 2.2 (Partial/Blocked) remain the same.

<a id="4-lần-thử-dev5-của-chủ-sở-hữu-giữ-nguyên-làm-bằng-chứng"></a>

## 4. Owner dev5 test (stay as proof)

- 29/10 15:58–16:02, from the owner's terminal: check package 12/12; first task 21 steps required, plus 2 steps for information only.
- `owner_step_mode=real` only proves that the `onecrew owner approve` command runs truly on the **ledger of the exercise**; the worker remains `claude` simulated.
- In the AI iteration, there are 23 required steps. This is because the polling steps have been replaced by three check/fixture steps.
- No turn is a real provider, acceptance, or approval on the real ledger.

<a id="5-gói-kiểm-từ-artifact-gate"></a>

## 5. Package, check from artifact, gate

- **Package:** `D:\OneCrewRuns\v23\pkg\onecrew-2.3.0.dev6-final`, build 21:06 from snapshot `4bb41b3`, wheel SHA256 `f4819c5a6276ccd1c55873b4f624942a298c067ffbedcb5c7cc1fc08c345695e`.
- **Regression on `4bb41b3`** (sequential): 304 test 2.3 (20:30–20:52) and 246 test 2.2 related (20:52–21:06) reached; log `D:\OneCrewRuns\v23\dev6\logs\regress-v23-4bb41b3.txt`, `D:\OneCrewRuns\v23\dev6\logs\regress-22-4bb41b3.txt`.
- **Verification of the package:** The verification suite is 14/14; README 9/9. The first task 23/23 is mandatory. The package remains unchanged. The script test `verify\thu-goi.ps1` is printed `DAT`. The process ends with a exit code of 0 (21:11–21:14). If the process is repeated in the same directory, it will be rejected. The exit code is 2. The Codex-related tasks (collision, docverify, general) are handled by CLI of the wheel package. There are 0 errors found. The data is read by wheel dev5, and then continued to be used by wheel dev6. Finally, it’s read by wheel 2.2. The log is stored in `D:\OneCrewRuns\v23\dev6\logs`.
- **Gate snapshot 2.2 on `4bb41b3`: stop, not counted as reached.** Starting 21:16; 155/286 check with receipt; `check.metered_verifier` failed twice (R04 at 22:36, R05 at 23:31) with error "The original root deadline elapsed before verifier command dispatch": this test has a time limit, and at that time the machine is running in parallel with dev7's agents. Stop command at 00:02 (30/10). Results: `D:\OneCrewRuns\v23\gates-tmp\wf-snapshot-gate-20261029-4bb41b3`.

<a id="6-cách-cài-thử-và-quay-về"></a>

## 6. How to install, try and return

According to `README.md` of the package:
1. a command that does both hash check, the 14 - step checker, and the first task on the new directory, the clipboard: `powershell -ExecutionPolicy Bypass -File "<gói>\verify\thu-goi.ps1"` (reaches `DAT:` and exits 0);
2. or do step by step: check hash wheel; run `verify\verify_milestone.py`; create new test venv and `pip install --no-index` wheel;
3. first task: section A with dummy `claude`; section B with real Claude Code CLI logged into subscription (owner - run plan approval step in his terminal).

Return 2.2: wheel `wheel\previous\`, same as each beta packet byte.

<a id="7-bảo-toàn-beta-và-cách-ly"></a>

## 7. Beta conservation and isolation

- **Before doing (29/10 17:05):** package `D:\OneCrewRuns\wf-handover-34eb7c4-hs2` 687/687 line `SHA256SUMS` match, 0 file edit after 28/10 13:30; `hook-projects.json` real SHA256 `884335df…` (last edit 28/10 16:29); checkout `wf-codex` at `1753f77` (other session), no changes not committed.

- After doing: no separate check for dev6; last check is at BAO-CAO-2.3-DEV7 §5.

- Isolation: Private worktree (`wf-v23`, `wf-v23-p2a`, `wf-v23-verifier`, `wf-v23-review6`), new venv outside checkout, `TEMP`/`LOCALAPPDATA`/`APPDATA` separate for test process, temporary window, no real provider calls, unchanged PATH, registry, provider config, hook, shared Claude configuration.

<a id="8-còn-blocked-và-quyết-định"></a>

## 8. And Blocked and Decided

- No handover (§1). The remaining open points in §3 are continued in dev7: BAO-CAO-2.3-DEV7 §2, §3.1 and §6.
