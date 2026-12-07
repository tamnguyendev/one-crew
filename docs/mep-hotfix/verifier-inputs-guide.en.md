<a id="verifier-khai-inputs-hotfix-cho-repo-lớn"></a>

# Declaring verifier `inputs` — a hotfix for large repositories

`2.5.0.dev24`, `inputs` are present in the line 2.5. (Combined into one item: mep7.) This is a test version; it has not yet been verified. The items “Add from mep…” below represent the history of the hotfix updates. The item “On 2.5” below represents the current state of the update.

<a id="trên-25-từ-250dev24"></a>

## On 2.5 (from 2.5.0.dev24)
- **The copy matches the exact byte content of the git commit** (owner decision, 09/11): no line-ending conversion, filtering, or `.gitattributes` applied. Symlinks are treated as regular files. Fixed file timestamps are now set to 01/01/2000. Requires git 2.40 or later. The «Checkout does not match working tree» section below has therefore **been changed**: EOLs are no longer offset, and mtime no longer reflects the copy time.
- Every checkpoint recorded by the tool indicates that the program has been executed. This applies whether or not there is an `inputs` (reviewed by dev24c; owner 11/11: “Fixed all old bugs”). The old checkpoints can only be used again when the program, the Python package, and `env_inputs` remain unchanged from when they were executed. This rule applies to `plan show` and the corresponding pages in the tracking system. It also applies whenever an old checkpoint is reused (including the checkpoints related to nodes in the plan workflow). However, this rule does not apply to the results of nodes that have already been recorded in the plan workflow. A checkpoint that has been successfully verified can still be trusted, even after the library, Python, or `env_inputs` have changed, as long as 2.5.0.dev23 (owner 11/11 chooses option A; see `LOI-DA-BIET.vi.md`). The tool that performs the checks does not fall under this rule.
- **The program is recorded in two lines:**
  - The path used for starting up (`invoked`). It remains unchanged, and no connections are broken.
  - The file actually runs (`path`): it resolves all symlinks of files and directories, as well as junction points and aliases in Windows. It also includes the SHA256 hash of the file.
  - Upon re-check, OneCrew re-finds the startup path (searches PATH for bare names, keeps absolute paths), resolves symlinks, then compares both paths and bytes. A symlink now pointing to a different version (e.g., `python` → `python-3.12` while `python-3.11` still exists) is considered a "change".
- **Name: `python`**
  - It was found once. PATH Of the inspection team, only those who are involved in the inspection process are counted. PATH No, never in the current directory. OneCrew;
  - The process is started from the exact file that was found. However, `argv[0]` is still considered a valid contract (for example, `python`). The files `.bat`/`.cmd`, on Windows, are started using their absolute paths.
  - The PATH of the build tool is the PATH of the machine. All directories that are part of the repository containing the project should be removed. This applies to all directories, regardless of their prefixes. The `C:\repo-tools` remains in the repository if the repository is set to `C:\repo`. Similarly, temporary directories should also be removed. Therefore, a `.venv` within the repository cannot be used, even if the shell has been activated. This applies even when the execution point is in a subdirectory. To use venv, you need to specify the absolute path to the Python installation within `argv`. Alternatively, venv can be placed outside the repository.
- In programs that don’t actually exist (i.e., those whose names aren’t listed on PATH, whose absolute paths have been lost, or whose relative paths have directories like `tools/check`, but which aren’t included in the copy), the check attempts are rejected before the command is executed. In other words, no check is performed, and it’s not considered as one attempt at checking. This applies to all milestones. Previously, milestones without `inputs` received a “ inconclusive” receipt.
- **Python Package** (Review by dev24, P1; Owner 10/11: “Fix it immediately”)
  - When the program is a Python interpreter (the file name starts with `python`), OneCrew reads more from the disk. No other operations are performed: all `*.dist-info`/`*.egg-info` in the site-packages directory (with the version and sha256 values of `RECORD`), as well as all files `.pth` and `pyvenv.cfg`, are processed.
  - Site-packages are found **in the same way as Python does:** they are located there. `pyvenv.cfg` Next to the startup path, that’s where the venv is located. It uses the site-packages of venv, even when… `bin/python` venv is a symlink to the Python system environment (venv on the system). Linux/macOSIf there isn’t one, then find the actual file that can be executed. Venv has it. `include-system-site-packages = true` Then, the original installation sites are also taken into account.
  - Installing, removing, or upgrading a package is a "change": old passes are invalid, re-run the milestone.
- **`env_inputs`:** Files or directories that are located outside of the repository, and from which the command relies for its execution. These can be plugins, tool directories, or configuration files.
  - In the contract, for example, `"env_inputs": ["C:/tools/plugin", "C:/tools/rules.txt"]` represents a range of values from 1 to 20 in absolute terms. This range can be used **even when there is no `inputs` present**.
  - Their bytes are broken down into individual components. Changes, additions, or deletions of a file, or the addition or removal of a subdirectory, can be considered as “changes”. Changing `env_inputs` means changing the payload, just like changing `inputs`.
  - **Must be outside the project repository** after resolving the real path (`..`, case sensitivity on Windows, junctions, symlinks). Paths inside the repo, or directories containing the entire repo, are rejected during `plan propose`/`plan amend` and execution, in the same manner. Repo files must be declared in `inputs`. Two names pointing to the same location are also rejected, both during `propose`/`amend`.
  - **Unable to read or process:** The check fails before the command is executed. In other words, the command isn’t executed yet, and no records are kept. When `plan show` is evaluated, the path that fails is marked as “needs recheck”. The evaluation is blocked.
  - **Internal links within a directory `env_inputs`** (symlinks, junction points): OneCrew specifies where the link points to, but it doesn’t actually read the content of the destination directory. See `LOI-DA-BIET.vi.md` for more details.
- The path with `.` or `..` (for example, `D:\work\.\repo\out.txt` or `/home/a/x/../repo/cfg`) is normalized before checking. This is done both in the command line and within the input parameters. The pointer to the working tree is rejected in its normal form, even when the file doesn’t exist yet (review dev24d).
- **`inputs_unscanned`: only raw command-line paths are scanned** (a file, a directory, `.`, `--rootdir=...`), regardless of variations (`tool/./check.py`, `tool/x/../check.py`, case differences on Windows). Names that match, lie under, or lie above such a path are contractually rejected and ignored at runtime (review dev24e). **Files that the tool runs or reads indirectly are not protected** (owner 11/11, plan A; see `LOI-DA-BIET.vi.md`): for example `pytest tests/x.py::test_a`, `pytest @args.txt`, files found by `pytest.ini`/`pyproject.toml`/`conftest.py` or `addopts`, `--doctest-glob` and `*` patterns, or `pytest` without any path. **Only data files are exempt; never exempt a test, script, or configuration file.**
- **Fingerprints are remembered** by path, size, modification time (to nanosecond), and file hash: re-examine plan or tracking page without re-reading unchanged files. Directory lists are re-read each time.
- **Hash limit, count immediately during approval** (each file, each folder, each link is an item):
  - Up to 20,000 items, with 512 MB for both `env_inputs`.
  - It also includes 20,000 items and 512 MB for the Python environment of the program. This includes all the directories `lib/python3*` that were scanned as well.
  - One of `RECORD`, `.pth`, or `pyvenv.cfg` can be up to 16 MB.
  - If the limit is exceeded, the request will be rejected before it even starts to run. At the moment when `plan show`/n is reached, the request cannot be passed through.
- The receipt does not indicate the program involved. It also shows that the document is not readable. It should not be carried over. The copy should be made into `exact-blob-bytes/3`. Therefore, any passes that were given before this version of the plan must be rechecked once again. This is a key policy requirement: `NANG-RUNTIME.vi.md` item C0. The plan has already been approved; therefore, it remains unchanged.
- It’s not yet covered: DLL or the program libraries that can be loaded from other locations, outside of site-packages and `env_inputs` (e.g., system directories, PATH). The site-packages that are installed by each user of Python from the Microsoft Store should also be considered. The compiler doesn’t have a name of its own: `python*` (e.g., `py.exe`). If necessary, these directories should be specified in `env_inputs`. See also `docs/obs2/su-dung/LOI-DA-BIET.vi.md`.
- **Changing `inputs` or `inputs_unscanned` is an acceptance change:** `plan amend` requires re-approval.
- **Policy milestones:** The receipt `inputs` must be processed before changing the way it’s recorded. This is similar to all other receipts. See `docs/obs2/su-dung/NANG-RUNTIME.vi.md`, section C0.
- The errors that occur before the command is executed include those related to the working directory, the creation or cleanup of temporary directories, the checkout process, scope, and deadlines. In other words, the execution doesn’t get stuck; it can be rerun immediately, without any need for `verdict release-run`.
- **`inputs` is not used in the plan workflow** (sequential-engine): Its handoff takes into account the artifacts involved.
- mep2 = mep1 + three points in the “Add from mep2” section.
- mep3 = mep2 + two points in the “Add from mep3” section.
- mep4 = mep3 + item “Add from mep4”; mep5 + item “Add from mep5”; mep7 + item “Add from mep7” (mep6 simply changes the page for tracking purposes).

<a id="vấn-đề"></a>

## Problem

With the verifier command, `verdict run` splits the entire working tree into pieces. The objects are then stored in `.git` of the project. The entire tree is copied to a temporary directory, and then it’s split again. Repoing a lot of data that hasn’t been committed takes time and disk space, even though the command only reads a few files.

<a id="cách-dùng"></a>

## Usage

In the contract, it is necessary to state exactly what was read out.

```json
{"type": "command", "config": {"argv": ["python", "tool/check.py"], "max_minutes": 15, "inputs": ["tool", "spec/a.txt"]}}
```

- `inputs`: A file or directory, along with a relative path from the root of the repo. No wildcards allowed. Maximum length: 200.
- If `inputs` is not disclosed, then keep the old route as it is: the entire tree, the contract, and the receipt remain as they were.
- Add `inputs` to the existing plan: to modify the contract: `plan amend`. Then, have the approval process be rechecked again.
- `owned` is the range that needs to be modified, not the input itself. Whatever command is used for reading, it must be specified, including the configuration and data.

<a id="thay-đổi-khi-có-inputs"></a>

## What changes when `inputs` are supplied

|  | Existing path | There is `inputs`. |
|---|---|---|
| Take pictures before and after | Entire tree | Just input the values for the `.gitattributes` values above them. |
| Objects to be recorded in `.git` | All of the data has not been committed yet. | Inputs only |
| Checkout | Entire tree | Inputs only |
| The evidence remains valid. | When the entire tree remains unchanged. | When input is given, `.gitattributes` above remains unchanged, and the program’s output also remains unchanged. |
| Approved (when all the milestones are met) | Approved for the entire tree; records the object. | No full tree traversal is performed. The files that are being monitored are still being processed. |

The receipt also contains `input_scope`: the path to the file, the number of bytes, HEAD, and the hash of the program that was executed. Only the runtime version can read the information contained in `inputs`.

<a id="khi-nào-bị-từ-chối-verifier-chưa-chạy-chạy-lại-được-ngay"></a>

## When a refusal happens before verification and you can retry immediately

- The input is missing, or the entire input has been ignored by Git.
- The command specifies a path that exists in the repo, but does not belong to either `inputs` or `.`.
- The command specifies the absolute path to the actual tree.
- Hard links or junction points in the input.
- The work list isn’t included in the input.
- Root workflow (engine): Currently not supported yet `inputs`. This is because handoff and testing the integrity of all artifacts need to be carried out first.
- There aren’t enough disks available for the checkout process. This issue applies to both the old routes as well.

<a id="thêm-từ-mep2"></a>

## Add mep2 as well.

- The absolute path to the actual tree is rejected before the verifier runs it. This is not just a warning message. There are two places where this happens.
  - Every word in the command line, including those that do not exist yet, and the form `--ra=<đường dẫn>`.
  - The content of all text files in the checkout of inputs.

  The ways in which these words are written can be identified.
  - `\` and `/`, as well as `\\` within the source code sequence.
  - The writing disk is either `C:`, `/c`, `/mnt/c`, or `/cygdrive/c`.
  - Name: 8.3
  - It doesn’t make any difference whether it’s a flower or something else on Windows.

  Folders that contain brothers with a prefix (`...\mep-cu`) are not considered to be actual trees. Binary files (with byte NUL, and no BOM or UTF-16) are not scanned. The receipt indicates the number of files that were scanned, as well as the number of files that were not scanned, in `input_scope.live_tree_scan`.
- In Windows, commands and all related processes are contained within a single “job object” (`KILL_ON_JOB_CLOSE`).
  - The command to start the process is executed in a suspended state. It is added to the job list, and then the process is actually started.
  - OneCrew It’s dead. Even if someone is killed, the operating system completely shuts down everything involved.
  - If the time runs out, or if the process is interrupted, then the job will be terminated.
  - The child process also stops running when the main process exits.
  - `snapshot.contained` and `snapshot.left_running` represent the information recorded in the receipt.
  - This applies to both the old roads as well.
- The test also includes cases where the input was changed by someone else while the program was running on the `inputs` path. In such cases, the results are inconclusive; it doesn’t pass the test.

<a id="thêm-từ-mep3"></a>

## Add mep3 as well.

Both points apply to both the old line and the line `inputs`.

- **All temporary checkouts are deleted. This includes those with names that exceed 260 characters, as well as those files that can only be read in a read-only mode.**
  - In the past, errors were simply ignored. The label `owner.json` (short name) was removed first, so the subsequent runs also didn’t result in any changes.
  - In the lab, each iteration of the process results in 646 files, and 65 MB files.
  - The parts that still cannot be deleted (for example, files that are still open) are marked with a special symbol. This way, they can be deleted during the next `verdict run` process after this process ends.
- **`snapshot.left_running` There are no more errors in counting.**
  - The console command runs without creating any windows. As a result, the console process of the operating system remains active for several milliseconds after the user exits the program. Therefore, mep2 writes `1` for each iteration.
  - Wait for a maximum of 0,5 seconds until this number becomes 0. Only then can it be recorded.
  - The process is still running. It can still be counted, and it will eventually be completed.

<a id="thêm-từ-mep4-inputs_unscanned"></a>

## Also, add mep4: `inputs_unscanned`

**Why it’s necessary.** On the repo MEP, the 4 inputs of the M1 checker indicate the path to the repository itself: the cycle, the limit register, a review, and a replay script. The checker only checks whether those files exist; it doesn’t read their contents. But mep3 still refuses to process any of them.

```json
{"type": "command", "config": {"argv": ["python", "tool/check.py", "spec/a.md"], "inputs": ["tool", "spec"], "inputs_unscanned": ["spec/so.md"]}}
```

**Rules:**
- It can be used only when `inputs` is present. Each item is either an input or belongs to one of the inputs. There can be a maximum of 200 items, and no two items can have the same value.
- It is not allowed to write the original text directly in the command lines (files, directories, `.`, `--rootdir`). This applies to directories that contain these files, as well as those that are part of these directories. This includes `cwd` as well. These lines are always scanned, and the command lines themselves are also always scanned. There is no protection for files that are used by the editor or for reading them indirectly (using selectors `file::test`, `@argfile`, `pytest.ini`/`pyproject.toml`/`conftest.py`, `addopts`, patterns `*`, `pytest`). Only data files are protected; tests, scripts, or configuration files are not protected. (See `LOI-DA-BIET.vi.md` for more details.)
- **Review of each item:** Each item is part of the contract. Therefore, `owner approve` also accepts the option to exempt those items from the contract. Adding or removing any items from the contract would be considered an amendment to the contract.
- **Receipt details:** `input_scope.live_tree_scan` contains `unscanned` (number of files omitted), and `unscanned_paths`.
- Exempted files remain input: modifying them invalidates prior evidence.
- It’s only the files that the command doesn’t follow along with. Text files, notes, and other such files simply exist as mere objects. It’s only the configuration file that the command uses to determine the path to open. In other words, the command uses this file to determine the path to open mep1.

<a id="thêm-từ-mep5-nghiệm-thu-plan-nhiều-mốc-khai-inputs"></a>

## Adding mep5: processing the plan at multiple stages `inputs`

**Why it’s necessary.** A plan of level 4 is required for a trial project that uses M1, M2, and M3. Each of these milestones must be achieved. `inputs` Two things meet here:
- `artifact_sha` in the receipt is merely an input for that specific point in time.
- `owner accept` Consider **every** point in a single tree.

Therefore, the request to use SHA for verifying the receipt of M3 was rejected, with the reason being “M1: a declared input has changed”. There wasn’t any actual change that could have caused this issue. `verdict artifact` At that time, it was all about capturing the entire tree. And that’s what happened on the repo. MEP It’s a bunch of trees, each one of them is quite large. GB.

**Changes:**
- `verdict artifact --plan <tên>`: When **all** the milestones of the latest version are commands with specified `inputs` (Git repo, not the workflow root), then the command that generates the tree of **all** inputs is used. The function used to generate the tree is `scoped_tree`. The function `verdict run` is also used. The result includes `"scope": "inputs"` and a list of `inputs`.
  - It’s sufficient to have a non-legal milestone, or even no such milestone at all. In that case, the command to “take the entire tree” still applies as before.
- The rejection message from `owner accept` also includes a reference to `verdict artifact --plan <tên>`, when the plan has a deadline of `inputs`.

**No changes.**
- No matter what the input for any of those milestones is, `owner accept` still refuses to accept that milestone.
- The tree remains unchanged regardless of any external input changes.
- The tree still stores objects in `.git`, but it only provides inputs.

<a id="thêm-từ-mep7-alias-python-của-windows-lời-từ-chối-chỉ-đường-checkout"></a>

## Also, add “mep7”: it’s like Python for Windows. It’s a tool for providing directions and checking out files.

Windows’ implementation of aliases (`%LOCALAPPDATA%\Microsoft\WindowsApps\python.exe`, issue #2):
- Before mep7, `verdict run` throws `OSError [Errno 22]` when it reads the bytes of the alias, in order to obtain the program’s fingerprint. The result is “unknown outcome”, and `verdict release-run` must be handled manually.
- From mep7, OneCrew reads the destination of the alias from the reparse data, and also decompresses the exe file.
  - `input_scope.tool.path` is the target exe.
  - `input_scope.tool.alias` is an alias path.
- If the program cannot be read, then there is no longer any possibility of making a mistake during the process. The receipt indicates `sha256: null` and `unreadable`. The pass at that point cannot be carried over to the next stage.
- Any errors that occur before calling the watchdog mechanism are already known (`phase: before_dispatch`). They can be corrected immediately, without the need for `release-run`.

Use aliases for the paths; do not use the paths with their actual version numbers. (Issue #3)
- The target path is located in the installation directory of the Store. It has the format `…\WindowsApps\<gói Python, có số phiên bản>\python3.13.exe`. This path is lost when the Store is updated. If it’s recorded in the contract, then every time the Store is updated, it needs to be amended and re-reviewed.
- If the path is recorded, then the contract remains unchanged. When the Store updates, the fingerprint changes. The old password reports “the program’s command has changed”. All that’s left to do is to run the process again from the starting point.

The rejection message “spells the live tree” for an input now simply adds to `inputs_unscanned`. This also includes an issue related to issue #5. If the file is removed from `inputs`, then the checkout will be incomplete due to the missing file. If `inputs` is removed completely, then OneCrew will scan the entire tree.

The checkout behavior doesn’t match that of the tree during mtime operations. EOL is an issue #4. Mep7 only records this issue, but doesn’t change the behavior related to it. On 2.5, the behavior has been changed. See the section “On 2.5”.
- **mtime:** All files in the checkout have a mtime that corresponds to the time they were copied. The condition “file newer than X” is always true in the checkout, so it isn’t a valid condition to use as proof.
- **EOL:** The file has not yet been committed through `update-index`, `checkout-index`, `.gitattributes`, and `core.autocrlf`. A file named LF on the disk can become CRLF during the checkout process. Therefore, the sha256 value of the raw byte is incorrect.
- The verification process should take the timestamp from the content itself (e.g., the timestamp in XML junit). The SHA-256 hash should be calculated on the standardized content in EOL, or on the Git blob (`git hash-object`). The hash should not be calculated on raw bytes.

<a id="giới-hạn-phải-biết"></a>

## It’s important to know the limits.

- Failing to open the file is the responsibility of the person who wrote the contract. If the file is not opened through the correct method, it won’t be visible at all. This usually results in an error message being displayed.
  - From mep2, the absolute path to the actual tree is **prepared** in the command line or in the text file of the inputs. This path is rejected.
  - It still doesn’t work to block the paths that the program uses to find itself while running from other locations. This includes changing the environment, using files from external repos (such as the registry entries that list the project paths), using names as junction points, or using strings that are part of the binary file. The reason is that the verifier doesn’t run within the sandbox of the operating system.
- The command for writing out the input on the real tree: The old path is detected through the scan, but the path `inputs` is not. Writing using the default path is rejected as described above. Writing using the path that is determined during execution is also not allowed. Only `inputs` can be used for commands that involve reading or writing to the working directory.
- The absolute path to the outside of the repo (for example, `<thư mục làm việc ngoài repo>`) is not rejected. It doesn’t fall under the scope of the evidence, unless it is specified in `env_inputs` (from 2.5.0.dev24). The same applies to the old path. If it isn’t specified, then the evidence loses its effectiveness when those files change.
- **Program:** The “exe” file with the fingerprint is launched. In the case of Python, the installed packages are also activated (see “On 2.5”). The libraries loaded from other sources can only be activated when `env_inputs` is set. Whatever is in the repository can be activated by setting `inputs`.
- “Data from external sources doesn’t constitute evidence that the old rules are still valid.” That’s exactly the purpose of this approach. It’s only used when it’s certain that the command doesn’t depend on that particular part of the data.
- **Acceptance:** `--artifact-sha` must be a tree containing the input of **all** milestones, exactly as during inspection; the `artifact_sha` of a receipt is sufficient only when the plan has a milestone. From mep5, `verdict artifact` returns the correct tree when all milestones declare `inputs`; mixed plans still capture the entire tree.
- The plan involves marking both plants with and without `inputs`. Plants without the mark are still photographed as a whole. When checking the status of these plants, it’s necessary to go through the entire plant.
- **Killed hard processes:**
  - Temporary directories bearing the ownership marker are cleaned up on the next `verdict run`.
  - On Windows, from the mep2 process, the verifier’s child process terminates with OneCrew.
  - In addition to Windows, when the operating system refuses to accept a job (`contained: false`), the child process can still continue to run.
- **Child process holds the command's output stream** (inheriting stdout/stderr): it waits for it to exit or `max_minutes` elapses, as in the old version. Only child processes that do not hold the output stream may terminate immediately when the main command exits.
  - The temporary catalog of the old version doesn’t have any marks or indicators. It isn’t automatically cleaned up either.

<a id="thử-cách-ly"></a>

## Isolation attempts

1. Install the wheel in a separate environment. Do not change the hook or runtime of the repo at all.
2. Create a small copy that contains exactly the same inputs as the original. Or, use a composite repo. Do not run on the actual repo during the first iteration.
3. Monitor `.git`, the temporary directory, and `snapshot` in the receipt.
