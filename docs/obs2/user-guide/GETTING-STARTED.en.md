> **Note:** This is a guide for version 2.5.0.dev10 (zip package). For the current version, please refer to [README.md](../../../README.md) at the beginning of the repository.

<a id="bắt-đầu-sử-dụng-onecrew-250dev10-beta-ui-obs-2"></a>

# Getting started with OneCrew 2.5.0.dev10 (OBS-2 beta UI)

Points for entering into repos that are not yet in use OneCrew. Repo has been used OneCrew Then, read it. [Repo in use OneCrew](EXISTING-ONECREW-REPOSITORIES.en.md)There, choose to open it only. UI Or, it can be used to improve the runtime performance.

This version is a **pre-release beta version**. It is not yet a stable version 2.5. Release note: [RELEASE-NOTES-2.5.0.dev10.en.md](RELEASE-NOTES-2.5.0.dev10.en.md).

OneCrew is a contract of employment with AI.
- AI is only used within the plan that you have reviewed.
- Each milestone has its own independent verification steps.
- It’s just for you to evaluate it.

UI OBS-2 is a local website that is **only for reading purposes**. It allows users to view the tasks that are currently in the agenda of OneCrew.

<a id="0-cần-có"></a>

## 0. Prerequisites

- Windows 10/11, PowerShell 5.1 or later.
- Python 3.10 Go to the official Python.org page. Type in… `py -0p` To see the installed Python versions and their respective paths. Do not use aliases. `python` From the Microsoft Store.
- Use Git on PATH (`git --version`). The repo must be a Git repo that contains at least one commit.
- Claude Code CLI has already logged in. It’s necessary to do this when AI is working. If only UI is being viewed, then there’s no need to do this.
- The right to read the private repo `tamnguyendev/one-crew` in order to download the release `v2.5.0.dev10`.

<a id="1-đặt-biến-dán-một-lần-vào-cửa-sổ-powershell-các-bước-sau-dùng-lại"></a>

## 1. Set the variable to be assigned to the window PowerShell. The subsequent steps will use this variable again.

Fix the values for your machine. The path with the white space still works properly.

```powershell
$env:ONECREW_LANG = 'vi'
$Python  = "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe"
$Goc     = "D:\OneCrew thu"
$TaiVe   = "$Goc\tai ve"
$Goi     = "$Goc\goi\onecrew-2.5.0.dev10-obs2-c4951f6"
$SuDung  = "$Goc\onecrew-2.5.0.dev10-su-dung"
$Venv    = "$Goc\venv 2.5.0.dev10"
$OneCrew = "$Venv\Scripts\onecrew.exe"
$DuAn    = "D:\du an\repo cua toi"
$So      = "$Goc\so\repo cua toi"
$Ghim    = "$Goc\ui\ghim.json"
```

The meaning of the variables:
- `$Goc`: Your working directory.
- `$DuAn`: Yes, it’s the repo you want to place under the contract.
- `$So`: A state root, stored outside of the repository.
- `$Ghim`: The file is being written to UI. It is set to outside the environment, outside the database, and outside the package.

When opening a new window PowerShell, it’s necessary to seal this area back in place.

<a id="2-tải-và-kiểm-bản-phát-hành"></a>

## 2. Download and verify the released version.

Upload the 4 files from `v2.5.0.dev10` to `$TaiVe`. You can do this using a web browser (on the Releases page of the repository), or using GitHub and CLI.

```powershell
gh release download v2.5.0.dev10 --repo tamnguyendev/one-crew --dir $TaiVe
```

Check each file using `SHA256SUMS-release.txt`:

```powershell
Get-Content -LiteralPath "$TaiVe\SHA256SUMS-release.txt" | ForEach-Object { $h, $n = $_ -split '\s+\*?', 2; $ok = (Get-FileHash -Algorithm SHA256 -LiteralPath (Join-Path $TaiVe $n)).Hash -eq $h; '{0}  {1}' -f $(if ($ok) { 'DAT' } else { 'SAI' }), $n }
```

Expected: 3 lines (package, wheel, instructions). All lines should contain `DAT`. The wheel must have SHA256 and `57445419e7c616f8e7c9f00039c7ac1b8ccc384c4cf464a27e3bc04b9d6879a1`. If there’s a line with `SAI`, then stop and reload it; do not install it.

Unpack the package and follow the instructions:

```powershell
Expand-Archive -LiteralPath "$TaiVe\onecrew-2.5.0.dev10-obs2-c4951f6.zip" -DestinationPath "$Goc\goi"
```

```powershell
Expand-Archive -Path "$TaiVe\onecrew-2.5.0.dev10-su-dung-*.zip" -DestinationPath $Goc
```

Check the contents of the package. There are 18 files in total, as per the `SHA256SUMS` of the package. No strange files are present. The version, commit, and wheel information are correct.

```powershell
powershell -ExecutionPolicy Bypass -File "$SuDung\kiem-goi.ps1" -Goi $Goi
```

Wait for: `DAT: goi … | 18 file khop SHA256SUMS | onecrew 2.5.0.dev10 | commit c4951f6ee1bc8ab41d055e0091246d95233fae28 | wheel … sha256 57445419…`.

<a id="3-cài-vào-venv-riêng"></a>

## 3. Install into a separate venv

```powershell
& $Python -m venv $Venv
```

```powershell
& "$Venv\Scripts\python.exe" -m pip install --no-index "$Goi\wheel\onecrew-2.5.0.dev10-py3-none-any.whl"
```

```powershell
& $OneCrew --version
```

Wait for: `onecrew 2.5.0.dev10`. The wheel doesn’t have any dependent libraries. Therefore, it can be installed offline.

The hook of the repo will call `$Venv\Scripts\onecrew.exe` correctly. Therefore, **keep this setting as it is**: if you delete or move it, `doctor` will report that the hook failed.

<a id="4-chuẩn-bị-repo"></a>

## 4. Preparing for a repo

```powershell
git -C $DuAn log -1 --oneline
```

Wait for: a commit to occur. If `not a git repository` is reported, or there isn’t any commit yet, then handle it first.
- Your repo is in a different directory: correct `$DuAn` accordingly.
- This is a new project directory. It doesn’t have Git yet. We need to run `git init` **within that directory**, and then commit it once.
- Do **not** `git init` a parent directory containing multiple repos.

OneCrew 2.5.0.dev10 work with one repo at a time. Reading multiple repos simultaneously (MR-R) is not supported in this version.

<a id="5-gắn-onecrew-vào-repo-init"></a>

## 5. Attach OneCrew to the repo (`init`).

```powershell
& $OneCrew --project $DuAn --state-root $So init
```

The command is to list what will be recorded, and then ask for `Tiếp tục? [y/N]`. Type `y`. The files that will be recorded are:
- `$So\ledger.sqlite3`: If not yet available, then…
- `$So\plans\owner-rules.md`: Rules of the owner, from the template.
- `$DuAn\.onecrew\config.json`: Write the root state. This file contains the path to this machine. **Do not commit it.**
- `$DuAn\.claude\settings.local.json`: The hook of Claude Code. Call `$Venv\Scripts\onecrew.exe`. The hook and other privileges are still available. The old version is copied to `.bak` before any modifications are made.
- `$DuAn\docs\wiki\README.md`, `project.md`, `lessons.md`: The framework of the project’s wiki, if it doesn’t exist yet.
- One entry in `%LOCALAPPDATA%\OneCrew\hook-projects.json`: a register for storing information related to repos. It’s a shared register across multiple machines.

Exit code of `init`:
- 0: xong.
- 1: Write finished, but Claude CLI is unavailable or not logged in.
- 2: Nothing is recorded. It’s not a Git repo, and the file settings are corrupted. Or maybe you answered “N”.
- 3: Done. Now, just remove the borders from the wiki.

Running to `init` doesn’t result in any further changes.

Machine checks and repos:

```powershell
& $OneCrew --project $DuAn --state-root $So doctor
```

Wait: each line PASS/WARN/FAIL. is valid on the machine. The conditions for `0 FAIL, 0 WARN, 9 PASS` are met. The two lines WARN and CLI only mean that AI cannot be executed yet; UI is still usable. If FAIL is present, then `doctor` is set to 1. The correct line FAIL is read correctly.

Open a new Claude Code session in `$DuAn`. Claude Code only applies the hook at the beginning of a session. Therefore, sessions that have already been opened will not see the newly applied hook.

<a id="6-một-việc-nhỏ-từ-đầu-đến-cuối"></a>

## 6. A small thing from beginning to end.

1. **Assign tasks.** In the new Claude Code, you can express your intentions in words. Try it out for the first time: “Create a file docs/xin-chao.md with just one line: Hello OneCrew”.
2. **Contract.** AI writes the contract. The template for this purpose is `$SuDung\mau-hop-dong.json`. Fill in `origin` with the amount of money and the time by which you must deliver the goods. The contract should specify the objectives, the scope of work, the deliverables, and how each stage of the process should be monitored. AI checks and makes suggestions.

   ```powershell
   & $OneCrew --project $DuAn --state-root $So plan lint --file "$SuDung\mau-hop-dong.json" --author <model id>
   ```

   ```powershell
   & $OneCrew --project $DuAn --state-root $So plan propose xin-chao --file "$SuDung\mau-hop-dong.json" --author <model id>
   ```

   Wait for: `lint: clean` (the line `[note budget_calls_untracked]` is just a note/comment). Then, JSON has `"status": "proposed"`.
3. **Approval.** This is a necessary step at the beginning. It’s **your responsibility** to do this: run the command in your terminal, not in the AI session. In the AI session, this command will be rejected.

   ```powershell
   & $OneCrew --project $DuAn --state-root $So owner approve xin-chao --reference "<lý do của bạn>" --human
   ```

   ```powershell
   & $OneCrew --project $DuAn --state-root $So owner enforce xin-chao --human
   ```

   After `enforce`, it blocks any modifications that go beyond what is stipulated in the contract. The contract covers everything: within the scope of what has been approved, you don’t need to create new contracts or configure each individual operation again.
4. **Running.** AI operates during the Claude Code phase. Each checkpoint is checked independently.

   ```powershell
   & $OneCrew --project $DuAn --state-root $So verdict run --plan xin-chao --milestone M1
   ```

5. **View the results**, either using the command or through UI (section 7):

   ```powershell
   & $OneCrew --project $DuAn --state-root $So plan report xin-chao
   ```

6. **Results:** It’s your job to run the commands in your terminal. After checking the results, it should be `owner accept xin-chao --artifact-sha <sha> --reference "<đã thử gì>"`.

The script creates a sample dataset within the package (`verify\verify_obs2.py`). It only creates **compiled data** for viewing purposes (UI). Its “successful” results do not necessarily indicate that the actual model or provider has actually been executed.

<a id="7-mở-và-dừng-ui"></a>

## 7. Open and close UI

It’s open. The server runs independently, and it exits after 30 minutes when no one tries to access the page anymore.

```powershell
powershell -ExecutionPolicy Bypass -File "$Goi\verify\mo-trang-obs1.ps1" -Venv $Venv -Project $DuAn -StateRoot $So -PinFile $Ghim
```

Wait for: `DAT: trang theo doi (chi doc) o http://127.0.0.1:<cổng>/ …`. The browser will then open the page. Add `-NoBrowser` if you only want to print URL.

On the page:
- Plan `xin-chao` is located in the waiting column. The “Decision needs you” tag has a command template `owner approve` for copying it. This is because the hook of the repo calls the runtime of the page correctly.
- Copy **does not** require any authentication: You can execute that command directly in your terminal.

Stop right where you are now:

```powershell
powershell -ExecutionPolicy Bypass -File "$Goi\verify\dung-trang-obs1.ps1" -Venv $Venv -Project $DuAn -StateRoot $So -PinFile $Ghim
```

Expected: `DAT: da dung dung phien da ghim …; worker/task khong bi anh huong`. Run again, exit 2 with `khong co phien nao do script mo nay mo`: that's normal.

Stop UI separately from stopping the worker. Closing the page or stopping UI does not stop the ongoing tasks performed by AI. To stop a task, you need to close the Claude Code that’s currently running, or use `executor stop <attempt>` for the next iteration, as managed by OneCrew (see `& $OneCrew executor --help`).

<a id="8-lỗi-thường-gặp"></a>

## 8. Common errors

| Meetings/Conversations | What to do |
|---|---|
| `requires a different Python` when `pip install` | `$Python` is older than 3.10: select a different version from `py -0p`, then recreate the venv |
| `init` exit 2: "No git repository found" | `$DuAn` isn’t currently stored in Git: item 4 |
| `doctor`: hook FAIL "stale" | “venv” has been deleted or moved. It needs to be recreated as `$Venv`, or rerun as `init`. |
| `plan lint`: `[target_path] … does not exist` | `target.paths` in the contract must be a file or directory that **already exists**. |
| The card doesn’t have any commands. It simply says “Hook not verified”. | The hook for the repo calls the runtime that’s different from the venv of the page. It’s a well-designed approach. Don’t modify the hook manually to unlock it. |
| `mo-trang-obs1.ps1`: “The file ghim… is located within…” | Put `$Ghim` outside of env, outside of the list, and outside of the package. |
| It cannot be accessed after 30 minutes of being left unoccupied. | The server has escaped automatically: It’s running the command to open it again. |

The command line runs on a copy of the artifact, but not on the directory where it’s currently located. (From 2.5.0.dev14)
- **Bytes of the correct copy match the git content** (since 2.5.0.dev17, owner 09/11), identical on all machines.
  - No changes are applied to the bytes: no changes are made according to the Git configuration (`core.autocrlf`, `core.eol`, filter). There are also no changes made according to `.gitattributes`. Similarly, there are no changes made to `.gitattributes` in the repository. Therefore, there are no conversions to new lines (`eol`, `text`). There is no `filter` (even in Git’s LFS: the file only contains pointers). There is no `ident`, and there is no `working-tree-encoding` either.
  - **Consequence:** The file that needs CRLF when running, such as the file `.bat`, will also show LF if git saves LF. To get CRLF, commit CRLF directly into git.
- A symlink is a file that typically contains a path to the target directory. This concept is present on all operating systems.
  - The check tool doesn’t go beyond the copied file. All machines see the same file.
  - **Consequence:** repo needs real symlink during verification; remove symlink from artifact.
- It’s necessary to have at least 2.40 or more versions. The older versions were rejected with a clear message (“Update git”). The old methods of copying were not used anymore. This issue isn’t fixed yet; we need to upgrade to git and then try again.
- The **work mode (`work verify`) is identical to (2.5.0.dev22)**: It’s exactly the same as the Git repository. The symlink is a regular file. Now, it needs to be fixed. It’s necessary to use Git (2.40) for this purpose. The repository is set to `git status`. No files have been modified in this process.
- Evidence must be reviewed before any changes are made to the way it’s recorded. For plans that haven’t yet been approved, see `NANG-RUNTIME.vi.md`, section C0.
- The revision time is a fixed value (from 2.5.0.dev21): Every file and directory in the repository has a revision time of 01/01/2000 00:00 UTC. This time is stored every time the repository is updated, on every machine. Git doesn’t store the revision time, so the actual revision time isn’t available in the artifacts. Don’t rely on the revision time to determine which file is newer. This comparison always yields the same result, so it doesn’t provide any useful information. Instead, compare the content or the hash values of the files.

<a id="9-gửi-góp-ý"></a>

## 9. Suggestions/Comments

Attached:
- `& $OneCrew --version` and `code_commit` are within `$Goi\manifest.json`.
- result `doctor`;
- the steps done and the page screenshot.

You can create a secret filtered diagnostic package that is only saved on your computer: `support report --text "<mô tả>"`, then `support bundle <mã> --out <thư mục ngoài sổ>`. Read the package again before sending.

Do not send: `ledger.sqlite3`, or the directories `$So`, key/token, the file `.env`, or the account configuration settings.

<a id="10-gỡ"></a>

## 10. Unpack

- Remove OneCrew entries from `.claude\settings.local.json`, or restore `.bak` file.
- Delete `$DuAn\.onecrew`.
- Delete venv.

The `$So` record is yours to keep or delete as you see fit.

<a id="đã-diễn-tập-khi-phát-hành"></a>

## Rehearsed on release

See the last section of [Repo in use OneCrew](EXISTING-ONECREW-REPOSITORIES.en.md#đã-diễn-tập-khi-phát-hành): it’s a common table that applies to both directions.
