<a id="bắt-đầu-sử-dụng-onecrew-250dev10sol64-beta-thử-có-giám-sát"></a>

# Start using OneCrew 2.5.0.dev10+sol6.4 (monitored beta test)

This page is the only entry point: download, check, install, try, upgrade, return, send comments.

This is a prerelease, not stable. Limits and proof: [Release Notes](RELEASE-NOTES-sol6.4.en.md). Try on the copy first; don't lift the real repo just to see.

| Do you have | Follow |
|---|---|
| The repo has not been used yet OneCrew | Section 1 → 5 |
| Repo in use OneCrew | Section 1 → 4, then Section 6. Only do Section 7 when you have decided to lift |

<a id="0-cần-có"></a>

## 0. Prerequisites

- Windows 10/11, PowerShell 5.1 or later.
- Python 3.10 or later, installation from python.org. `py -0p` indicates the path. Do not use Microsoft Store alias `python`.
- Git on PATH. The repo must be a Git repo with at least one commit.
- Claude Code CLI logged in: only needed when giving AI real work.

<a id="1-đặt-biến"></a>

## 1. Set Variables

Paste in a new PowerShell window, modifying the value for your machine. Paths with spaces will still work.

```powershell
$env:ONECREW_LANG = 'vi'
$Python  = "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe"
$Goc     = "D:\OneCrew thu"
$TaiVe   = "$Goc\tai ve"
$Goi     = "$Goc\onecrew-2.5.0.dev10-sol6.4-beta"
$Venv    = "$Goc\venv sol6.4"
$OneCrew = "$Venv\Scripts\onecrew.exe"
$DuAn    = "D:\du an\repo cua toi"
$BanSao  = "$Goc\ban sao\repo"
$So      = "$Goc\ban sao\so"
$env:LOCALAPPDATA = "$Goc\ban sao\may\local"
$env:APPDATA      = "$Goc\ban sao\may\roaming"
```

The last two lines are only valid in this window. This will prevent `init` from being written to the actual register when trying to write it. Line `$Python` must be in front of them. Open a new window and paste the whole block.

<a id="2-tải-và-kiểm"></a>

## 2. Load and Check

```powershell
New-Item -ItemType Directory -Force $TaiVe | Out-Null; foreach ($f in 'onecrew-2.5.0.dev10-sol6.4-beta.zip', 'SHA256SUMS-release.txt') { Invoke-WebRequest -UseBasicParsing -Uri "https://github.com/tamnguyendev/one-crew/releases/download/v2.5.0.dev10-sol6.4-beta/$f" -OutFile "$TaiVe\$f" }
```

No login required, as the repo is public. It is also possible to load those 2 files in [Release page](https://github.com/tamnguyendev/one-crew/releases/tag/v2.5.0.dev10-sol6.4-beta) into `$TaiVe`.

Check download file with `SHA256SUMS-release.txt`:

```powershell
Get-Content -LiteralPath "$TaiVe\SHA256SUMS-release.txt" | ForEach-Object { $h, $n = $_ -split '\s+\*?', 2; $ok = (Get-FileHash -Algorithm SHA256 -LiteralPath (Join-Path $TaiVe $n)).Hash -eq $h; '{0}  {1}' -f $(if ($ok) { 'DAT' } else { 'SAI' }), $n }
```

Pass when there is 1 line and that line is `DAT`. If `SAI` is present, stop and reload.

Extract, then check each file inside the package:

```powershell
Expand-Archive -LiteralPath "$TaiVe\onecrew-2.5.0.dev10-sol6.4-beta.zip" -DestinationPath $Goc
```

```powershell
powershell -ExecutionPolicy Bypass -File "$Goi\tools\kiem-goi.ps1" -Goi $Goi
```

Reach print `DAT: goi … | onecrew 2.5.0.dev10+sol6.4 | commit 16b47d7… | … sha256 4f25c399…`. Script checks all files according to `SHA256SUMS` of the package, including instructions and scripts, and reports if there are unknown files.

<a id="3-cài-vào-venv-riêng"></a>

## 3. Install into a separate venv

Do not install venv which hooks of repo are calling.

```powershell
& $Python -m venv $Venv
```

```powershell
& "$Venv\Scripts\python.exe" -m pip install --no-index "$Goi\wheel\onecrew-2.5.0.dev10+sol6.4-py3-none-any.whl"
```

```powershell
& $OneCrew --version
```

Print success `onecrew 2.5.0.dev10+sol6.4`. Wheel has no dependencies, offline settings are possible. Hooks will call `$OneCrew` correctly, so keep this venv in place.

<a id="4-chạy-smoke"></a>

## 4. Running Smoke

```powershell
powershell -ExecutionPolicy Bypass -File "$Goi\tools\thu-goi.ps1" -Goi $Goi -Python $Python -Thu "$Goc\thu smoke"
```

Reach when the last line starts with `DAT:` and has `38 dieu kien smoke`, after about 2–3 minutes. Script creates its own venv and directory. This is a local fixture, not a model call and not a takeover.

<a id="5-thử-trên-bản-sao-project-sổ-riêng"></a>

## 5. Test on a project copy with a separate ledger

Clone the repo, only the committed parts, to another directory. The real repo remains unchanged:

```powershell
git clone $DuAn $BanSao
```

Attach OneCrew to a copy with a separate ledger. The command lists what will be written and prompts `y/N`; type `y`:

```powershell
& $OneCrew --project $BanSao --state-root $So init
```

The command writes only the following files:

- `$So\ledger.sqlite3` and `$So\plans\owner-rules.md`.
- In the copy: `.onecrew\config.json`, `.claude\settings.local.json` (hook calls `$OneCrew`); the old file is copied to `.bak`. The frame is `docs\wiki\`.
- A row `hook-projects.json` within the range `LOCALAPPDATA` of this window.

Escape code: 0 – completed; 1 – data has been recorded, but Claude CLI is not available or has not logged in yet; 2 – no data was recorded; 3 – completed, except for the wiki section.

```powershell
& $OneCrew --project $BanSao --state-root $So doctor
```

It’s not possible to achieve anything without `FAIL`. The conditions on the machine are sufficient: `0 FAIL, 0 WARN, 9 PASS`. The two lines `WARN` related to Claude CLI indicate that AI isn’t yet functional.

Try the sample contract. The command does not call the model; `--author` is the model code that will be used. This helps the reviewers to know who wrote the contract.

```powershell
& $OneCrew --project $BanSao --state-root $So plan lint --file "$Goi\tools\mau-hop-dong.json" --author claude-sonnet-5-5
```

```powershell
& $OneCrew --project $BanSao --state-root $So plan propose xin-chao --file "$Goi\tools\mau-hop-dong.json" --author claude-sonnet-5-5
```

```powershell
& $OneCrew --project $BanSao --state-root $So plan report xin-chao
```

When lint is in `lint: clean`, propose `"status": "proposed"`, and report it on the page.

Let AI work properly: The Claude Code only loads the hooks at the beginning of each session. It opens a new session in `$BanSao`. This window is used to maintain the environment variables.

```powershell
Set-Location -LiteralPath $BanSao; claude
```

Approving, enforcing, and verifying are tasks that belong to you. You should do these tasks in your terminal, not during the AI session. During the AI session, these commands are rejected.

```powershell
& $OneCrew --project $BanSao --state-root $So owner approve xin-chao --reference "<lý do của bạn>" --human
```

```powershell
& $OneCrew --project $BanSao --state-root $So owner enforce xin-chao --human
```

After testing the results, replace `<sha>` with the tree code mentioned in the report.

```powershell
& $OneCrew --project $BanSao --state-root $So owner accept xin-chao --artifact-sha <sha> --reference "<đã thử gì>"
```

<a id="6-repo-đang-dùng-onecrew-kiểm-trên-bản-sao"></a>

## 6. Repo is using OneCrew: Check it on the copy.

This section does not change the runtime, hooks, or the actual database of the repo. Add another variable in the same window as in section 1.

```powershell
$Truoc = "$Goc\hien trang truoc.json"
$Sau   = "$Goc\hien trang sau.json"
```

**Step 1. Record the current version, runtime, and current state of the database (for reference only).**

```powershell
powershell -ExecutionPolicy Bypass -File "$Goi\tools\hien-trang.ps1" -DuAn $DuAn -Ra $Truoc
```

Script in `hook goi: <onecrew.exe> | onecrew <version đang chạy> | sha256 …` and `so (state root): …`. Exit 2 means unused repo OneCrew: use item 5.

```powershell
$SoThat = (Get-Content -Raw -Encoding UTF8 -LiteralPath $Truoc | ConvertFrom-Json).state_root
```

An empty `$SoThat` means the hook uses the default ledger, typically `%LOCALAPPDATA%\OneCrew` on the machine. In that case, set `$SoThat` to the full path of that folder, because `LOCALAPPDATA` for this window has changed.

**Step 2. Create a backup of the safe. The script opens the source file in read-only mode. It uses SQLite for backup and API for consistency. Therefore, the backup is consistent even when the file is being written to. Do not copy the file manually using `ledger.sqlite3`.**

```powershell
powershell -ExecutionPolicy Bypass -File "$Goi\tools\sao-chep-so.ps1" -Venv $Venv -Nguon $SoThat -Dich $So
```

When printing `DAT: ban sao o … schema …; N task; M su kien`, `-Dich` must be a directory that doesn’t already exist.

**Step 3. Check if the new runtime can read old work on the ledger.** This is a read-only command:

```powershell
& $OneCrew --project $DuAn --state-root $So track list --all-projects
```

`<plan>` is the name of a plan that I just saw.

```powershell
& $OneCrew --project $DuAn --state-root $So continue <plan>
```

Source errors such as `Unsupported ledger schema` indicate incompatibility: stop and submit feedback; do not upgrade to "fix".

**Step 4. Try to integrate the new runtime into the repository and its repository of copies.**

```powershell
git clone $DuAn $BanSao
```

```powershell
& $OneCrew --project $BanSao --state-root $So init --yes
```

```powershell
& $OneCrew --project $BanSao --state-root $So doctor
```

It’s achieved when there is a flow of `PASS hook`. The project records are kept along the path of the flow. Therefore, a copy of the repo represents a new project in the records. The old plans still remain part of the actual repo path.

**Step 5. Confirm that the repo is indeed not a change.**

```powershell
powershell -ExecutionPolicy Bypass -File "$Goi\tools\hien-trang.ps1" -DuAn $DuAn -Ra $Sau -SoSanh $Truoc
```

Achieved when printing `DAT: runtime, hook va config khong doi so voi lan truoc.`

<a id="7-nâng-runtime-của-repo-thật-quyết-định-riêng-của-chủ-repo"></a>

## 7. Increase the runtime of the repo for real purposes (a decision made by the repo owner).

No need to do this to try. Do not lift when:

- Section 6 is not yet reached.
- There are plans that have been approved, but they haven’t yet been finalized. Or, there are also instances where the processes are still in progress. It’s not yet known whether these plans can be implemented or not.
- Venv or the account used for sharing with other repos that you haven’t yet checked out completely: check `hook-projects.json` within `%LOCALAPPDATA%\OneCrew`.

**What will change when lifting:**

- The hook in `.claude\settings.local.json` is now pointing to `onecrew.exe`. The list, rules, and configuration remain unchanged. `init` asks `y/N` first.
- The Claude Code session that is currently open still uses the old hook until a new session is opened.
- The new runtime also records all of the new events. **There is no guarantee that the old wheel will be able to read the new data**, and this has not been tested yet.
- The new behaviors listed in the “Change Behavior” section of the notes have become effective.

The steps, in a new window PowerShell, remain unchanged `LOCALAPPDATA`. This is true when there is no activity occurring.

1. The backup is stored in a new folder with a date and time stamp: the file is named `sao-chep-so.ps1`. The files `.claude\settings.local.json`, `.claude\settings.json` (if they exist), and `.onecrew\config.json` from the repo are also included in the backup. The old versions remain unchanged. `$Truoc` contains the old path and version information.
2. Install the wheel into a new environment, as described in point 3. Do not install the wheel into the existing environment.
3. Point hook to new runtime:

   ```powershell
   & $OneCrew --project $DuAn --state-root $SoThat init
   ```

4. Check, then open a new Claude Code session in the repo:

   ```powershell
   & $OneCrew --project $DuAn --state-root $SoThat doctor
   ```

**Return to previous version:**

- **Hook:** It copies the settings and configurations from the saved files. Running `hien-trang.ps1 -DuAn $DuAn -Ra <file mới> -SoSanh $Truoc`: `DAT` means that the hook has called back the old runtime.
- **Data:** The old wheel is reinstalled, but nothing is deleted from the data that was stored by the new runtime. If the old runtime cannot read the database, it must be restored using a backup of the database from step 1. The subsequent writes must be done again. This approach has not been tested yet.
- Only delete old venv when the new runtime is live and you have accepted it.

<a id="8-gửi-góp-ý"></a>

## 8. Suggestions/Comments

It’s a public repo, so **no records, keys, tokens, `.env`, account settings, or source code** should be attached to the issue. Create the issue at <https://github.com/tamnguyendev/one-crew/issues/new>. The title should start with `[sol6.4]`. Also, include:

- `& $OneCrew --version` and the steps taken.
- The result `doctor`, and the line `DAT` or `KHONG DAT` of the script are run.
- It’s possible to include `$Truoc` and `$Sau` after re-reading the text. They have a repo path, and there’s also a SHA256 file, but it doesn’t contain any content.

It’s possible to create a filtered diagnostic package, which can be saved only on your own machine: `& $OneCrew --project $BanSao --state-root $So support report --text "<mô tả>"`, and also `support bundle <mã báo lỗi> --out <thư mục ngoài sổ>`. Read the package again before sending it.

<a id="9-gỡ-bản-thử"></a>

## 9. Uninstall trial

In the window, it was tested that the repo wasn’t actually changed at all. When the window is closed, the `$Goc` folder is also deleted. If the repo has been updated (item 7), then proceed with the steps to go back to the previous state.

<a id="đã-diễn-tập-khi-phát-hành"></a>

## Rehearsed on release

The training was conducted on day 06/11/2026 in the lab, using a package-building machine. All commands were executed as described above. Only the values of the variables were changed. All paths had white spaces in them. `LOCALAPPDATA`, `APPDATA`, and `TEMP` pointed to the lab. The registration list remained unchanged (checked). Result: **57/57 was successfully tested** on the test package. The number of iterations on the file downloaded from the release page is recorded in the release documentation.

| Part | Verified |
|---|---|
| Items 2–4 | Downloaded files match checksums; `kiem-goi.ps1` passes and rejects when instructions are modified; wheel has correct reviewed bytes; offline install; smoke 38 conditions |
| Section 5 | `git clone`, `init`, `doctor`, `plan lint`, `plan propose`, `plan report`; the original repository remains unchanged |
| Section 6, on repo lab run 2.3.0.dev11 and 2.5.0.dev10 | `hien-trang.ps1`, `sao-chep-so.ps1` – The runtime can now read the old plans from the database. `init` and `doctor` are present in the copy. The runtime, hooks, configuration, source code, and registration tables remain unchanged. |
| Section 7, same two lab repo | Backup: `init` points to the new runtime. `doctor` returns to the hook state. The old runtime is stored in `doctor`, and its plan can be read. |

**Not rehearsed:**

- `owner approve`, `enforce`, `accept`: in session AI these commands are rejected, and the rehearsal has checked for that rejection.
- AI real work, `verdict run` real model, Claude Code load hook in new session.
- The old runtime reads the logs after the new runtime has completed its tasks. It then retrieves the data from the backup copy. It also upgrades from one version to two versions above. It also upgrades to a real repository or a large repository.
