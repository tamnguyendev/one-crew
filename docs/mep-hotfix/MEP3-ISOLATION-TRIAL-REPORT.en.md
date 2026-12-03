<a id="thử-cách-ly-hotfix-inputs-trên-máy-mep-07112026"></a>

# Isolation trial for the `inputs` hotfix on the MEP machine, 7 November 2026

Mode: **Delivery**. Trying to implement a way of isolating certain components. No need to touch the runtime, source code, hooks, tables, or plans MEP. Framework: Branch `claude/mep-hotfix-verifier-inputs-m2`; separated from `f204a33` (`claude/hotfix-verifier-inputs`).

This is the result of **testing the quarantine method**. It’s not that MEP has been upgraded. MEP still runs under `onecrew 2.5.0.dev10`. Plan M1 has not been activated yet. `inputs` hasn’t been activated either.

<a id="kết-luận"></a>

## Conclusion

- **M1 passes through `verdict run` with `inputs`. There is a receipt.**
  - In the lab (a partial copy from the repo MEP): 2,5 to 4,3 s, compared to 131 to 146 s on the old path.
  - `.git` Add 3 to 14 objects. The temporary directory still has 0 bytes left after this operation.
  - The approved plan includes `inputs`: 2,1 s. This is compared to 240 s on the old route.
- Reuse of the revised version of `f204a33` (mep1). No need to rewrite it again. There are seven additional places where changes need to be made.
  - mep2: four places.
  - mep3: There were two errors found during the testing in the lab.
  - An old test that was incorrect was rewritten.
- **Negative control case runs live via the wheel CLI:**
  - mep1 achieves **false** results when the command is used to read or write the actual tree using the absolute path.
  - mep2 and mep3 refused to participate before calling the verifier.

<a id="số-đo-lab-máy-mep-cùng-lab-cùng-ổ-c"></a>

## Measurements (lab, machine MEP), same lab, same C:)

Lab:
- 11,237 files, 2,30 GB. 129 files are being monitored.
- Take 10% of the file names in the repo MEP, and add the necessary inputs to M1.
- In addition to the harness, there isn’t any worktree, nor are there any hardlinks.

M1 has 26 input declarations. This results in 27 files being generated, namely 5,3, MB.

| Run | Version | Total (s) | Take a picture in front of it. | Checkout | Verifier | Take photos later. | Checkout file | `.git` Add it. | Still remaining |
|---|---|---|---|---|---|---|---|---|---|
| Existing path | mep1 | 131,5 | 19,5 | 26,1 | 0,1 | 66,1 | 11.246 | 0 | **65 MB** |
| Existing path, repeated immediately | mep1 | 145,7 | 20,1 | 26,0 | 0,1 | 57,6 | 11.249 | 0 | **67,5 MB** |
| Existing path, repeated immediately | mep3 | 140,8 | 19,9 | 25,6 | 0,1 | 56,3 | 11.249 | 0 | 0 |
| `inputs` | mep1 | 2,5 | 0,41 | 0,20 | 0,09 | 0,31 | 27 | +14 object | 0 |
| `inputs` | mep2 | 4,3 | 0,36 | 0,19 | 0,05 | 0,30 | 27 | +3 object | 0 |
| `inputs` | mep3 | 7,8 | 0,38 | 0,19 | 0,09 | 0,33 | 27 | +3 object | 0 |

- The buffer is warm. `owner approve` of the project owner has just chopped down all the trees in the area. Therefore, it hasn’t been cooled yet. If you want to measure the temperature, you need to restart the machine.
- mep3, `inputs` 7,8 steps: This is the first step of the new env. The steps within OneCrew are horizontal to mep2. The excess parts lie outside those steps.
- The first pass along the old path, mep3, lasted for 256,7 seconds. During this pass, 173 seconds were spent in capturing images.
  - When running together with mep1, both versions are equal (the table above). For mep3, there is no change in the captured code.
  - The number of visits 256,7 is kept within the range of `bang-chung-mep3/luot.json`.
- **Approval plan:** The project owner operates with mep1.
  - `lab-m1-inputs` 2,1 s; `lab-tien-trinh` 0,6 s; `lab-m1-cu` 240 s.
  - After three rounds of scanning, `.git` from 6,4 MiB has moved to 17,267 object. The result is 722 MiB. Almost all of this scanning involves scanning the same path over and over again.
- Each iteration has: `LOCALAPPDATA`, `APPDATA`, `TEMP` as separate elements. There is also an object `.git` before and after each iteration. The size of the temporary directory after each iteration is also specified.

The data for each iteration is complete and cleaned up: `bang-chung-mep3/luot.json` (44 iterations, including 17 E2E iterations).

<a id="ca-kiểm-qua-cli-của-wheel-đã-cài"></a>

## It has been checked that CLI of the wheel has been installed properly.

| Ca | mep1 (`f204a33`) | mep2 / mep3 |
|---|---|---|
| M1 has `inputs`. The receipt is valid. | Achieved, `input_scope` 27 files | Achieved; mep3: `live_tree_scan` 27/0, `contained` true, `left_running` 0 |
| Replace one input. | Not yet tried in the lab | mep2: M1 is directed to `pending` |
| Change the script that is used for verification purposes (which is also the input). | Not yet tried in the lab | mep2: M1 is directed to `pending` |
| Replace the existing files, or add additional files to the input. | Not yet tried in the lab | mep2: M1 is still `passed` (the purpose of this hotfix) |
| The **read** command reads the actual tree using the absolute path. | It’s achieved. The file has been converted into the content that serves as the command to move the cursor. The cursor remains at `passed` (achieved in a fake manner). | Refused before the verifier runs |
| The **write** command writes a real tree using the absolute path. | “Achieved” – The file that is outside the input range. There is no evidence to support this claim. | Refused before the verifier runs |
| Declared input is missing | Refused before the verifier runs | Refused before the verifier runs |
| The input was changed while the command was being executed (sleeping for 25 seconds). | `inconclusive` did not meet the requirements. | `inconclusive` did not meet the requirements. |
| After 1 minute, the command causes the child process to sleep for 600 seconds. | Both processes have ended. | Like mep1; mep3 records `left_running` 3 |
| Force-terminate the OneCrew process mid-run | Two of the “orphan processes” are still running after 10 seconds. They need to be stopped. | mep2: 0 processes are still alive after 10 seconds |
| `verdict run` Again, after successfully killing them. | Rejection: There is no clear result of the test. I couldn’t run the test myself. | Like mep1 |

- **Release of held runs.** Both forcibly terminated runs were released using `verdict release-run`. The lab ledger records the reasons and identifies the AI as the actor.
- **Plan `lab-tien-trinh` stops automatically:** After three attempts have been made to complete the task within the time limit `inconclusive` (mep1, mep2, mep3), it moves to `stopped_with_report` along its path `max_repairs`. The final step of the process occurs in plan `lab-e2e-mep3` (item E2E).
- **Plan not `inputs`:** Keep the old path. No trees should be removed `input_scope`. There are checks in the lab (measurement tables) and tests `test_without_inputs_the_old_path_is_unchanged`.

<a id="e2e-đủ-ca-trên-wheel-mep3-0811-plan-lab-lab-e2e-mep3"></a>

## E2E is sufficient for the wheel mep3 (08/11, plan lab `lab-e2e-mep3`).

According to the requirements of the project owner: E2E testing should be carried out for all cases on the final version before pushing the code.
- New plan for the lab: rev 1, sha `83b29e48c61248258726ae482c81b3b7b730ef1ba99a698628defc3e5a275538`.
- The project manager reviews using MEP3: 0,7 s.
- Every time `onecrew.exe` is passed through by venv, it installs the wheel mep3.
- **Result: All 5 milestones have been achieved `passed`.**

| Milestone | Ca | Result |
|---|---|---|
| M1 | The M1 inspection unit of MEP (copy version), 26 inputs | Achieved 4,6 s; 27 files; `live_tree_scan` 27/0; `left_running` 0; temporarily 0 bytes |
| M1 | Change the input file / change the input / change the script | It remains at `passed` / `pending` / `pending`. When it runs again, it reaches 4,2 s and 4,1 s. |
| M2 | The command to read the actual tree using the absolute path. | Refusing to comply with the verifier’s requirements; modifying the relative path to achieve the desired result. |
| M3 | The command for writing the actual tree using the absolute path. | Rejecting it before the verifier does not result in any files being written to the tree. Editing the entries in the working directory will work. |
| M4 | Declared input is missing | Reject it before the verifier does; create a file to achieve this. |
| M5 | Time has elapsed (1 minute). The command has a child process. | `inconclusive`; both processes have ended. `left_running` 3 |
| M5 | Force-terminate the OneCrew process mid-run | After 10 seconds, no verification process is ongoing anymore. Re-running it results in a rejection (the process is stuck). The release with `verdict release-run` has a valid reason for this. |
| M5 | The last run in `TEMP` | The list of names with the asterisks indicates the number of people who were killed. This list is stored in a space of about 1 s. After the `TEMP` element is removed… |
| M5 | The input was swapped during the iteration process. | `inconclusive` did not meet the requirements. |
| M5 | Exit command 0. The child process is still running. | Achieved; `left_running` 2 (child processes and their parent processes). After that, there are no more processes left. |

The problems are related to the person who tried it, not to mep3.
- M3: Re-running the sliding head (exit 1) because my `printf` damaged `ghi.py`. Costs 1/3 fixes; rewrites the file, hits.
- **M5:** One attempt to kill the target failed. The command went wrong and led to the wrong directory being executed. As a result, this attempt also ended after two hours.
- The hard kill gauge counts itself: its command line contains the name template. The two processes'live 'in `giet_cung_e2e_mep3.json` are the same tool. The tool's process has been removed and rerun: `giet_cung_e2e_mep3_c.json` writes 0 processes'live'.
- **`seconds` of the receipt:** There is also a waiting time for counting purposes (up to 0,5 seconds) while there are still child processes running. The number of times `con_roi_thoat` is recorded is 0,58 times.

Evidence:
- `bang-chung-mep3/luot.json`: 44 visits, of which 17 were to `E_*`.
- `bang-chung-mep3/giet_cung/`: four instances of “hard killing” (mep1, mep2; two instances of mep3).
- The “input exchange” operation simply takes CLI and `TEMP` from the order that was killed. Therefore, `luot.json` isn’t involved in this operation. The result is `50750e8b2c2a2766e032fbaf05f01365a78977790e14b1186c92b4e1d3e89b9c`.

<a id="thay-đổi-so-với-f204a33"></a>

## Changes compared to `f204a33`

**mep2**
1. The absolute path to the actual tree is rejected by the verifier. This applies to:
   - From the command line, including those lines that do not exist yet, as well as the `--ra=` format.
   - The content of the text file in the checkout of inputs.

   It accepts both `\`, `/`, `\\`, `/c/…`, `/mnt/c`, `/cygdrive/c`, 8.3. It doesn’t matter whether the characters are uppercase or lowercase. mep1 only considers lines that actually exist within the command line.
2. Windows: The command and all the processes within a job object (`KILL_ON_JOB_CLOSE`). The command is delayed until the job is started. If OneCrew fails, then the entire process fails as well.
3. **New test: The input has been changed during the `inputs` step. mep1 only tests this case on the original path.**
4. **`os.uname`** isn’t available on Windows. Use either `COMPUTERNAME` or `platform.node()`.

**mep3** (Found during testing in the lab)

5. The temporary checkout directory has been deleted, so there is no more clutter left. This error occurred during the previous hotfix (same issue as `9df359a`).
   - Each round of the old path resulted in 646 files being left behind. 65 MBThe name is longer than 260 characters.
   - `rmtree(ignore_errors=True)` ignore the silence.
   - The owner tag was deleted previously, so it will not be cleaned up next time.

   The `\\?\` prefix is removed, along with any properties related to readability. The parts that cannot be removed are reattached with the main symbol, so that they can be cleaned up during subsequent runs.
6. `left_running` of mep2 records 1 for every clean iteration. This is the console host process of the operating system. In addition, the job completes within 50 milliseconds after the command is executed.
   - Wait for a maximum of 0,5 seconds until this number becomes 0, and then record it.
   - Measurement: If you don’t wait, the test will fail 3/3 times.
7. **The test `tiến trình con còn chạy` for mep2 has failed for the following reasons:**
   - This process inherits the stdout pipe. Therefore, it waits for 120 seconds before proceeding.
   - In the receipt, number 1 refers to the console host, not the child processes.

   The test was re-written, with the child process not maintaining the pipe connection. It also didn’t wait for the pipe connection to be established.

**Mutation tests:**
- Return to the way of deleting the old ones: 3/3 The new test fails.
- Skip the waiting period: The new test failed 3/3 times during its execution.

## Wheel

| Version | Name | sha256 | Comparing with the checkout process |
|---|---|---|---|
| mep1 (rebuilt from `f204a33`) | `onecrew-2.5.0.dev10+sol6.4.mep1-py3-none-any.whl` | `fcfa66c28f3d829c07dc1360fdab940831fe141ac44770751b7569cd5d5ddae3` | All 145/145 files match |
| mep2 – Used only in laboratories. | `onecrew-2.5.0.dev10+sol6.4.mep2-py3-none-any.whl` | `4dcd6c703f6ce6631f432a54f679252512688f473dacfed482fee177b29236d2` | All 145/145 files match |
| **mep3 (end)** | `onecrew-2.5.0.dev10+sol6.4.mep3-py3-none-any.whl` | `964029b2df9b94ab52fd69cc696524c859626fe1049c43f44c28017e271d0330` | All 145/145 files match |

- **sha mep1 differs from the author's build** (`431f7696…`). Contents of 145 files match `f204a33`. No author wheel is available for comparison; the discrepancy may be due to timestamps in the zip, unverified.
- The “build” uses pip’s build isolation mechanism. The file `setuptools` is downloaded from PyPI.
- **No version has been released or tagged as such.**

<a id="test-tập-trung"></a>

## The test focuses on…

Eight modules:
- `test_hf_mep2_live_tree`, `test_hf_verifier_inputs`, `test_hf_snapshot_budget`;
- `test_sol_snapshot_cleanup`, `test_v2_verifier_rules`, `test_v2_l1`;
- `test_v2_trust_fixes`, `test_sol6_recovery`.

Results:
- **mep2:** 245 tests, 1 failure.
- **mep3:** 249 tests in 1.459 s; 1 failure. Summary is provided in `bang-chung-mep3/test_tap_trung.txt`.

The test result is `test_v2_l1.LatestVerdictTests.test_accept_needs_every_milestone_to_pass_on_the_accepted_artifact`. It fails on `f204a33` and `9df359a`. This issue existed since the previous hotfix, and no changes have been made here.

Don’t run the program with the full gate value.

<a id="chưa-kiểm-giới-hạn-còn-lại"></a>

## Not yet checked. The remaining limits…

- **The paths outside the lab:**
  - The absolute path to the file outside of the repository (for example, a directory on a different drive) is not rejected, and it isn’t considered part of the evidence. The same applies to the old path as well.
  - M1 truly tests the existence of those seven pathways.
- The path that is created during runtime, and which is not caught by the capture mechanism: it comes from the environment, from external files, through junctions, or within the binary file itself.
- **In Windows:** There is no job object. Therefore, the child process may still be running after OneCrew is terminated. I haven’t tried Linux or macOS yet.
- The child process keeps the command output open. It waits for it to arrive at `max_minutes`, just like in the old version.
- Not measured yet: the temperature of the buffer is cold. The repo MEP is indeed true.
- The [Plan] involves checking whether there are `inputs` elements in the plan, or not. This hasn’t been tested in the lab yet.
- What remains in `%TEMP%` are three directories created during the mutation testing process. The names of these directories are still intact; they haven’t been deleted yet, as per the rules regarding non-deletion during testing periods.

<a id="tác-động-lên-mep-thật"></a>

## The effects on MEP are indeed…

- So, the protection levels before and after (07/11 16:44); after 07/11 21:53; after E2E 08/11 00:16.
  - The actual runtime is still `onecrew 2.5.0.dev10`.
  - HEAD and the number of tracked files remain unchanged.
  - The plan is real, and the configuration of hooks and logs remains unchanged.
- The only file that changes is `.onecrew/active-plan.json`. This file is recreated by the actual hook function (in the `log` mode). Only the value of `exported_at` changes; the size of the file remains the same. The Lab does not record this file at all.

<a id="bước-tiếp-cần-chủ-dự-án"></a>

## Next, it’s necessary to have a project manager.

1. Let’s see which of these branches are actually merged together. AI isn’t merged at all; it doesn’t have any tags attached to it.
2. If you want M1 to be truly used for `inputs`, then…
   - `plan amend` Plan M1, with 26 inputs, as in the lab setting.
   - The project leader needs to review it again.
   - install wheel mep3 into a new venv and change the hook to it. This is private, not done yet.
3. Decisions are made with regard to the errors that exist in `test_v2_l1` from the past.
