<a id="onecrew-250dev10sol64--beta-thử-có-giám-sát"></a>

# OneCrew 2.5.0.dev10+sol6.4 — beta test with monitoring

**This is a prerelease for monitoring testing, not stable.** Starts at [Start using](GETTING-STARTED.en.md): a page for downloading, checking, installing, testing, upgrading, returning and submitting comments.

| Item | Value |
|---|---|
| Version | `2.5.0.dev10+sol6.4` |
| Tag | `v2.5.0.dev10-sol6.4-beta` → reviewed code `16b47d7453aa5a59d7a9986c737d4e579b4d7ef9` |
| Test-only commit | `c0404506d6989d1094f470ea8fde881eb62859ed` (No changes to the product) |
| Records reviewed | `af7a2665fd1b58b3f996dc2687edc6022f8b5932` |
| Wheel | `onecrew-2.5.0.dev10+sol6.4-py3-none-any.whl`, SHA256 `4f25c3991dc503aaa61ab31573fa99e948670b66e591e0e2bf68dbecd024a64f` |
| Downloads | `onecrew-2.5.0.dev10-sol6.4-beta.zip` and `SHA256SUMS-release.txt`. Wheel is in zip, correct byte reviewed: GitHub change character `+` in attachment name, which pip needs correct wheel name |

<a id="sửa-gì-và-được-gì"></a>

## What to fix and what to get

Compared to `v2.5.0.dev10`, this includes a previously integrated cycle 2 review and workflow revisions. The main benefit lies in the root engine after red last verdict:

- No more jams when fixing multiple loops. Many findings open, fix sliding and fixing, fixing one marker to red the other marker can go forward to acceptance. Repeat the repair command when there is no new error, do not increase generation.
- **Each state leads to a command that can be run, or a state that stops for a reason.** Replans can be run; after a replan is red, stop clearly, not repeated. The question for the owner indicates the choice to do it; `continue` does not grant Q5 itself.
- Root multiple nodes to re-run only the affected part and report the full cost before changing anything.
- Track page lightened. Track, digest, list no more tree hashing: `track show` on project 5,000 file about 1 second.
- **Read commands do not write to project.** `plan show`, report, `verdict diff` and instruct `engine.next_action` to compute tree code using temporary object stores.
- Expiration, missing call, old root: instruction says supported path; old root `plan:` does not report error after green verdict; acceptance from another terminal and after expiration is still reached when proof is sufficient.

<a id="thay-đổi-hành-vi-cần-biết"></a>

## Behavior Changes to Know

- **Read command can be stopped with error.** When temporary object store cannot be set up, `plan show`, `plan report`, `plan present`, `verdict diff` return a clear error, code 2. `engine.next_action` returns `inspect/blocked`. Previous version still returns the result, with a report that reached without tree checking.
- Really corrupted repo (`.git` wrong pointer) now makes those commands error, not print report as before.
- "Stopped" status separates from "blocked" on CLI, tracking and digest pages; stopped root is still in the open list.
- **Expiration without proof is terminated.** No renewal order; the term and call number are sealed from the first approval.

<a id="bằng-chứng"></a>

## Evidence

**Codex independent check on this wheel:**

- 145/145 wheel file matches commit and installation.
- Normal read: no objects written to project.
- Timeout or error code for finding object archive: clear stop, no objects written.
- Baseline Sol6.3 still reproduces writing of 2 objects.

The original result of the Codex is in the same byte in `evidence/codex/` of the package.

**The builder checks himself on this wheel. No turns are completely green, and two turns don't add up to one:**

| Run | Scope | Passed | Failures | Errors | Skipped |
|---|---|---|---|---|---|
| 1 | 30 affected groups | 395 | 0 | 1 | 0 |
| 2 | 4 module | 65 | 1 | 0 | 0 |

- **Error in turn 1 was a mock error of the tester: ** test simulated `subprocess.run` on the whole process, so new steps were entangled. After fixing harness, `test_v2_report` ran again reaching 25/25 in turn 2; assertion remained the same.
- **Failure in turn 2** is a test that requires a checkout environment (`test_v24_s1_bundle…test_version_hash_unknown_when_not_installed`), which is red on the baseline when running from the wheel. Do not fix this test.
- **Also:** smoke 38/38 (fixture), 21/21 condition collation. On 45 readings with injection error, Sol6.3 write object 35 times and successfully report 43 times; this one writes 0 times and clearly stops all 45.
- **Not for full gate.** The 727 test is on Sol6.3 wheel, not for this wheel.

**Proof crash.** During the self-test, a builder run overwrote the previous baseline result file of Codex (`codex-review-20261106-c/read-fault-result.json`), as the path change command in the copy probe did not work. The file was recovered from the original log and specified in the record. Then Codex ran a new independent control, located in a new directory; it was the result attached to the package, not the recovered file.

<a id="giới-hạn-beta"></a>

## Beta Limits

- It hasn’t been proven yet: whether the provider or model is real, whether the hook in Claude Code is real, and whether the terminal belonging to the owner is real. The repo size is MEP (108,897 files). The worker in the lab is a local process; the owner is a fixture.
- `plan show` and `engine.next_action` still hash the tree 1 time per call, like Sol4, so slow on large repo.
- Stoppage status checked by test and syntax JS, not checked by browser.
- Error of temporary storage is injected in the step of determining storage; the real case does not inject only `.git` wrongly pointed.
- Development of this version was not under v2 contract and OneCrew was unsupervised.
- Known, not fixed: root engine has `owner-manual` not reached handoff; `engine replan` missing `TypeError` return parameter of JSON form.
- Instructional exercises in the lab, including lifting from 2.3.0.dev11 and 2.5.0.dev10. Lifting from another version, and returning to data after the new runtime has been logged, have not been checked.

No real repo was raised during this release: runtime, hook, registry and real logs of SignSDK, MEP remained the same.

<a id="góp-ý"></a>

## Feedback

See section 8 of [Start using](GETTING-STARTED.en.md#8-gửi-góp-ý).
