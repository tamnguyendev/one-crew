<a id="repo-đang-dùng-onecrew-chỉ-mở-ui-mới-hay-nâng-runtime"></a>

# For an existing OneCrew repository, should you open the new UI or upgrade the runtime?

| You want to... | Follow |
|---|---|
| View repo jobs with new UI OBS-2, **remain** runtime, hooks, and running windows | **A** just below (recommended) |
| For hook and worker of repo to run version 2.5.0.dev10 | [Raise runtime](UPGRADING-THE-RUNTIME.en.md): discretionary, try on the previous copy |

To view UI, there’s no need to increase the runtime. Version 2.5.0.dev10 is a pre-release beta version ([Release notes](RELEASE-NOTES-2.5.0.dev10.en.md)). If the repository doesn’t use OneCrew, then it’s better to read [Start using](GETTING-STARTED.en.md).

<a id="a-chỉ-mở-ui-mới"></a>

## A. Only open UI new

Three principles:
- UI runs from a private venv with 2.5.0.dev10. No `pip install` to the venv the repo's hook is calling.
- Try the previous window's copy. The script copy uses the copy mechanism of OneCrew (SQLite backup API), not the handwritten `ledger.sqlite3` file that is being written.
- Do not change the hook, runtime, log or registry of the repo. Step A6 checks this.

<a id="a0-đặt-biến"></a>

### A0. Set variable

```powershell
$env:ONECREW_LANG = 'vi'
$Python = "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe"
$Goc    = "D:\OneCrew thu"
$TaiVe  = "$Goc\tai ve"
$Goi    = "$Goc\goi\onecrew-2.5.0.dev10-obs2-c4951f6"
$SuDung = "$Goc\onecrew-2.5.0.dev10-su-dung"
$Venv   = "$Goc\venv ui 2.5.0.dev10"
$DuAn   = "D:\du an\repo dang dung"
$BanSao = "$Goc\ban sao so\lan 1"
$Ghim   = "$Goc\ui\ghim repo dang dung.json"
$Truoc  = "$Goc\hien trang truoc.json"
$Sau    = "$Goc\hien trang sau.json"
```

- `$DuAn`: repo in use OneCrew.
- `$BanSao`: directory not available; copy with a new name.
- `$Truoc` and `$Sau`: two files recording the status quo before and after the test.

<a id="a1-tải-kiểm-cài-vào-venv-riêng"></a>

### A1. Download, inspect, install into separate venv

Make item 2 and item 3 of [Start using](GETTING-STARTED.en.md), with `$Venv` above. Expect: `kiem-goi.ps1` print `DAT`, and `& "$Venv\Scripts\onecrew.exe" --version` print `onecrew 2.5.0.dev10`.

<a id="a2-ghi-hiện-trạng-của-repo-chỉ-đọc"></a>

### A2. Record repo status (read only)

```powershell
powershell -ExecutionPolicy Bypass -File "$SuDung\hien-trang.ps1" -DuAn $DuAn -Ra $Truoc
```

Expectation:
- one line `hook goi: <đường dẫn onecrew.exe> | onecrew <version đang chạy> | sha256 …`;
- line `so (state root): …`;
- `DAT: da ghi hien trang.`

If exit 2 and report `khong co hook OneCrew`, this repo is not used OneCrew: read [Start using](GETTING-STARTED.en.md).

Get the ledger path from the recorded file:

```powershell
$So = (Get-Content -Raw -Encoding UTF8 -LiteralPath $Truoc | ConvertFrom-Json).state_root
```

If `$So` is empty (repo does not have `.onecrew\config.json`), the hook is using the default window: set `$So = "$env:LOCALAPPDATA\OneCrew"`.

<a id="a3-sao-chép-sổ-an-toàn"></a>

### A3. Make a safe copy of the ledger

```powershell
powershell -ExecutionPolicy Bypass -File "$SuDung\sao-chep-so.ps1" -Venv $Venv -Nguon $So -Dich $BanSao
```

Expectation: `DAT: ban sao o … (… byte; schema …; N task; M su kien). So nguon khong bi ghi.`

This script:
- Open the source ledger in read-only mode, copy via SQLite backup API, ensuring a consistent copy even while the ledger is being written to;
- Copy all other ledger directories intact;
- ignore `support-work`, `support-spool` and marker of the tracking page;
- reject if `$BanSao` already exists.

<a id="a4-mở-ui-trên-bản-sao"></a>

### A4. Open UI on Copy

```powershell
powershell -ExecutionPolicy Bypass -File "$Goi\verify\mo-trang-obs1.ps1" -Venv $Venv -Project $DuAn -StateRoot $BanSao -PinFile $Ghim
```

Expected: `DAT: trang theo doi (chi doc) o http://127.0.0.1:<cổng>/ …`, and the page shows the repo's plans.

"Decision needs you" tag still shows question and work needing approval, but **no copy command template**; page states reason ("Hook not verified…"). This is correct design: repo hook calls running runtime and real ledger, not this venv and copy. **Do not modify hook to unlock.** To run owner commands, use repo's running runtime as before.

Compatibility conclusions:
- Page opens correctly, showing the right plans and allowing details to open: the new UI can read this ledger.
- Source error page (e.g. "Unsupported ledger schema"): incompatible. Stop here and submit a comment (Section A8). Do not raise the runtime to "fix".

Rehearsed with the ledger written by runtime 2.3.0.dev11. Ledgers from other versions have not been rehearsed, so step A4 on the replica is a decisive test for them.

<a id="a5-dừng-ui"></a>

### A5. Stop UI

```powershell
powershell -ExecutionPolicy Bypass -File "$Goi\verify\dung-trang-obs1.ps1" -Venv $Venv -Project $DuAn -StateRoot $BanSao -PinFile $Ghim
```

Expected: `DAT: da dung dung phien da ghim …; worker/task khong bi anh huong`. Running again exits 2, which is normal. Stopping UI does not stop any repo worker or task.

<a id="a6-xác-nhận-runtime-hook-config-không-đổi"></a>

### A6. Confirmation that runtime, hooks, and configurations remain unchanged.

```powershell
powershell -ExecutionPolicy Bypass -File "$SuDung\hien-trang.ps1" -DuAn $DuAn -Ra $Sau -SoSanh $Truoc
```

Expectation: `DAT: runtime, hook va config khong doi so voi lan truoc.`

The ledger is not compared, because the real worker of the repo may still be writing; the page is read-only and does not write to the ledger.

<a id="a7-tùy-chọn-xem-sổ-thật-chỉ-đọc"></a>

### A7. Optional read-only inspection of the live ledger

Perform only after A4 has passed on the replica. Do it when the repo has no running tasks. The page reads the ledger in read-only mode, but each poll holds the read lock briefly, so when the ledger is being written heavily, use a new replica (A3).

Set the server marker UI outside the window directory, so that the window directory has no more files:

```powershell
$env:ONECREW_TRACK_MARKER_DIR = "$Goc\ui\marker"
```

```powershell
powershell -ExecutionPolicy Bypass -File "$Goi\verify\mo-trang-obs1.ps1" -Venv $Venv -Project $DuAn -StateRoot $So -PinFile $Ghim
```

Stop, in the same window (for marker variables):

```powershell
powershell -ExecutionPolicy Bypass -File "$Goi\verify\dung-trang-obs1.ps1" -Venv $Venv -Project $DuAn -StateRoot $So -PinFile $Ghim
```

Then run back to A6.

<a id="a8-gửi-góp-ý"></a>

### A8. Submission of suggestions

Attached:
- two files `$Truoc` and `$Sau`: they contain the repo path and SHA256 of the file, not the ledger content or key;
- `& "$Venv\Scripts\onecrew.exe" --version`;
- `code_commit` in `$Goi\manifest.json`;
- page screen shots and steps taken.

**Do not send** the ledger, ledger replica, key/token, or `.env` file.

<a id="a9-gỡ"></a>

### A9. Remove

- Stop UI (A5).
- Delete `$Venv`, `$BanSao` and pin files, markers.

Repo, hook, and runtime are running without any undoing, as they have not been changed.

<a id="đã-diễn-tập-khi-phát-hành"></a>

## Rehearsed on release

This table is used for [Start using](GETTING-STARTED.en.md), this page and [Raise runtime](UPGRADING-THE-RUNTIME.en.md).

Day 05/11/2026 rehearsal in a lab on a package builder:
- all paths have white space;
- The lab acts as “another machine”: `LOCALAPPDATA`, `APPDATA`, `TEMP` point to the lab itself. Therefore, the actual list of machines is unchanged (checked).
- use the instructions in the tutorial, only change the variable value.

Results: **42/42 satisfactory.**

| Part | Verified |
|---|---|
| Start using (new repo) | Three downloaded files match `SHA256SUMS-release.txt`. `kiem-goi.ps1` prints DAT (18 files, 2.5.0.dev10, `c4951f6`). Install offline, `onecrew 2.5.0.dev10`. `init` asks Y/N and records exactly the listed files. `doctor`: 0 FAIL, 0 WARN, 9 PASS. `plan lint` clean, `plan propose` sets proposed status. Page shows approve card with command pattern `owner approve`. Open and close the correct pinned session; second close exits with 2 |
| Repo currently using OneCrew (A) | Lab repo runs runtime 2.3.0.dev11, same wheel as a real repo in use. `hien-trang.ps1` shows hook calling 2.3.0.dev11. `sao-chep-so.ps1` prints DAT, and refuses destination directory if already exists. Read page gets the copy (overview and detailed plan); approval card has no copy command and states reason. Stop DAT; current state unchanged. View lab repo ledger in read-only mode, marker set outside ledger: ledger directory is identical byte-for-byte before and after |
| Raise runtime (C), on repo lab | View the last entry of [Raise runtime](UPGRADING-THE-RUNTIME.en.md) |
| Reload from release page | Check after release; result in the notes of the `v2.5.0.dev10` release on the Releases page and in the handover records |

**Not rehearsed**, for real owner or model:
- `owner approve`, `enforce`, `accept`: in session AI these commands are rejected, and the rehearsal has checked for that rejection;
- AI working and `verdict run`;
- Claude Code loads hooks in new session;
- browser opens the page itself (exercise using `-NoBrowser`);
- windows written by another runtime 2.3.0.dev11.
