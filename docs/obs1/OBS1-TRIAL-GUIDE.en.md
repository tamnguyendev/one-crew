<a id="bắt-đầu-thử-obs-1--màn-hình-theo-dõi-chỉ-đọc-beta-version"></a>

# Trying the OBS-1 read-only monitor (beta @@VERSION@@)

The only point of entry to try it out. OBS-1This version is still in the beta stage. `@@VERSION@@` Of the stream 2.4 Constructed from branches `@@BRANCH@@` (snapshot `@@COMMIT@@`) = `2.4.0.dev6` + visible OBS-1 (Read-only monitoring screen) + Four revisions of Codex P2 03/11 (dev7) + rounds UI/UX 03/11 In the direction of Blazo.UX-01…UX-08, Server identification `track open`, `track status|stop`; dev8) + rounds UI/UX Second on the list, according to the reviews from Codex on dev8: clocks, and the response patterns are sufficient. `--reference`390 pixels in size. The questions are folded together, and there’s some filtering applied to the data. dev9) + timeline Gantt/waterfall serves as the central element of the details panel. The command pattern is PowerShell. There’s also a question related to identification (dev10). Additionally, there are four revisions based on the Codex reviews on dev10: the timeline is based on servers. Evidence is provided for each generation/iteration. Time is compared based on values. The layout is 1280 pixels in size (dev11). There are also revisions based on the Codex reviews that were released independently on dev11. Evidence is provided for each use case (generation/iteration, inheritance, creation, etc.). The history is long enough to avoid having “no output” situations. The project scope covers the entire model. There’s a secret filter for all outputs. Details are always related to the currently selected task when loading/erroring/returning. The way of opening/stopping is fixed, and it’s based on identification `track stop` (dev12). The branches `claude/onecrew-2.4`, tags, and packages `2.4.0.dev6`/`dev7`/`dev8` remain unchanged. It’s only installed for testing purposes. It’s only used for reading logs or as a copy.

| Item | Value |
|---|---|
| Package | `@@PACKAGE@@` (frozen; `manifest.json`, `SHA256SUMS`) |
| Wheel · SHA256 | `wheel\@@WHEEL@@` · `@@WHEEL_SHA@@` |
| Python | `C:\Users\NUC\AppData\Local\Programs\Python\Python313\python.exe` (Does not use `python` as a cover) |
| Status | beta OBS-1 (pre-release version; not stable, no runtime improvements made); the dev12 versions **have not yet been reviewed by the Codex team, and they haven’t been tested yet**; `manifest.json` → `claims`; Release notes: `docs\RELEASE-NOTES-OBS-1.vi.md`; Limitations: `docs\limits-obs1.md` |

<a id="1-có-gì-để-xem"></a>

## 1. What’s there for viewers to see?

`onecrew track` – commands that only allow read-only access to the same state model (`onecrew/v2/tracking.py`):

| Command | What do you see? |
|---|---|
| `track list [--json] [--all-projects]` | One line per plan: The status of the plan (currently in progress, waiting, blocked, checked, waiting for approval, approved, completed, not determined yet). The output level (not yet created, created, checked, approved). The current step. The time since the review started (calendar). Updates and final evidence. What needs to be done. Finally, there’s the section labeled “not yet tracked”. |
| `track show <plan> [--json]` | Node / Generation / Attempt, Root-Child, Wait, Hold, ETA (has some basis or is “not determined yet”); Time of Attempt and Wait (union, not additive); Timeline (events of previous generations marked); Open evidence blobs. |
| `track evidence <plan> <key>` | It’s a piece of evidence that supports the events described in the plan. This piece of evidence has been filtered out, with a maximum of 64 KiB elements remaining. |
| `track serve` / `track open [--no-browser]` | Local website `http://127.0.0.1:<cổng>/` (only GET); poll 2 seconds: Overview (filter by project/status, search for “needed by you”) → Task details (goals, questions with multiple choices + commands for copying, status/output/conditions during execution/waiting/estimated time, task list) → Team timeline by task/attempt (old history and detailed technical information; click on a step to see evidence for that step) → Evidence with name/type/date, viewable on the page. Use mouse or keyboard to navigate (Tab/↑↓/Enter/Esc), URL `?plan=…&project_id=…` keep context when reload/Back is active; narrow screen (split window, phone) to switch between list and details. `serve` runs in the current window (Ctrl+C closes the window); `open` runs the server separately (exit after 30 minutes if no one opens it), and opens the default browser – only reuse the running server when `/api/health` is properly identified (instance of marker, version wheel, window, scope). |
| Question: “I need you.” | Each command in the details section has a reason/impact/choice associated with it. **PowerShell** `& '<venv>\Scripts\onecrew.exe' --project '…' --state-root '…' question answer … --choice … --reference '<lý do hoặc bằng chứng của bạn>'`: The part `<…>` is filled in by you (the owner’s name, up to 500 characters). Then, it’s executed in your **PowerShell**. `$` remains unchanged, as does the space between characters. The command isn’t executed, and no response is given. |
| timeline | In detail: The “parts” are arranged in a certain order. The “steps” are located on the same timeline. There are markers ◆, and “current” lines. There are also bars indicating “until now, not yet confirmed” for the steps that are currently being executed. The old history is also displayed. By clicking on the bar/marker, you can switch between different parts (exact markers, seconds, reasons, evidence). You can select a specific time range: whole hour, 1 hour, or 15 minutes. You can also scroll horizontally within a specific area. |
| `track status` / `track stop` | `status`: The markers `<sổ>\tracking\server.json` + `/api/health` of it. It’s concluded whether they can be reused or not. Why not? `stop`: Stopping the server that matches the marker (PID, table, identifier). If there’s an old/misused marker, then only the marker needs to be removed. The process itself isn’t stopped. `stop --url … --instance … --pid …` (dev12): It stops exactly one server according to the identifier. Even if the marker belongs to a different server. The screen is stopped, but the tasks aren’t stopped. |

The web UI and CLI **lack control buttons**: no read, click, open unapproved evidence, reply, or stop/continue task. Closing the page or shutting down the server does not stop the worker.

<a id="2-kiểm-gói-tự-động-claude-giả-không-gọi-model"></a>

## 2. Check the package (automatically, with `claude` as a placeholder; no model is called).

A single command: check hash, install wheel into a new venv (outside checkout), run a real task on a temporary ledger (root → node → attempt via NativeExecutor + `claude` mock), then check CLI, server, write→page latency (cap 5 s), restart server, kill server mid-worker, filter secrets, untracked parts, four Codex P2 negative controls (V13), **UX loop** (V14: real page in Chrome headless, harness same origin click/type/scroll/reload/Back, ≥ 3 polls and one ledger write while reading, at 1280×720, 640×720, 390×844; images `evidence\ux-*.png`), **`track open` identification** (V15: reuse correct server, wrong marker not reused and does not stop other processes, two simultaneous opens = one server, `track stop`) and web render (V11):

```powershell
powershell -ExecutionPolicy Bypass -File "@@PACKAGE@@\verify\thu-goi-obs1.ps1"
```

Pass when printing `DAT: …` and exiting with code 0 (17 steps; V16 = sample command response run via CLI installed from the wheel on the test ledger; V17 = negative control R1/R2/R3/R5 of the Codex release review run from the installed wheel — CLI, real server, and shared script with `-PinFile` — with valid control); report `verify-report.json` and `ux-results.json` (per UX scenario: checks/notes/poll counts) in the results directory (default `D:\OneCrewRuns\obs1 thu @@VERSION@@ <giờ>`), images at `evidence\ux-overview-desktop.png`, `ux-detail-P4-desktop.png`, `ux-detail-P1-desktop.png`, `ux-detail-P1-split.png`, `ux-overview-mobile.png`, `ux-detail-P4-mobile.png` (+ `obs1-list.png`, `obs1-detail-P1.png`, `obs1-disconnected.png`). If no headless browser can run the script, V11/V14 are `skipped` and the result is `partial` (pages and actions not seen on that machine). Takes about 15–20 minutes (V14 runs 26 scenario iterations in Chrome headless).

<a id="3-tự-xem-bằng-tay-sổ-thử-của-bạn"></a>

## 3. View it by yourself (your own test results)

Install into venv, then open the page on a **ledger replica** or test ledger (do not point to the live ledger currently processing work):

```powershell
$py = "C:\Users\NUC\AppData\Local\Programs\Python\Python313\python.exe"; $pkg = "@@PACKAGE@@"; $venv = "D:\OneCrewRuns\obs1 thu tay\venv"; & $py -m venv $venv; & "$venv\Scripts\python.exe" -I -m pip install --no-index --no-build-isolation "$pkg\wheel\@@WHEEL@@"; & "$venv\Scripts\onecrew.exe" --version
```

```powershell
powershell -ExecutionPolicy Bypass -File "@@PACKAGE@@\verify\mo-trang-obs1.ps1" -Venv "D:\OneCrewRuns\obs1 thu tay\venv" -Project <project> -StateRoot <sổ thử> -PinFile "<file ghim, đặt ngoài venv, ngoài sổ và ngoài gói>"
```

= `onecrew --project <project> --state-root <sổ thử> track open`; Stopping occurs at the exact moment it starts. `dung-trang-obs1.ps1` and the same parameters, along with `-PinFile`, are also stopped. The stop occurs according to the specified criteria (`track stop --url … --instance … --pid …`): the server is stopped only when it responds correctly to that instance and pid. This applies even if the marker belongs to a different server. No other processes are stopped. If there is no marker, or if the marker is incorrect, then nothing is stopped, and a reason is given for the stop. The script stops with `-PinFile`. This happens before anything else is started. The file that stores the marker still holds a live instance of the same session, but this session cannot be reused in this opening. This violates vi/version. This version has a pair of fixed markers: `mo-trang-obs1-dev12.ps1` / `dung-trang-obs1-dev12.ps1`. These markers are used to connect to the correct package, with the wheel already installed. There’s no need to enter any parameters. If `-PinFile` isn’t present, then `dung-trang-obs1.ps1` operates as usual: the server is stopped, but the marker of the referenced session remains active.

Then, create a task in that spreadsheet. For example, create a task for the task `task đầu tiên` from the package 2.4, with `claude` as a placeholder. Or, you can create a real plan for yourself. Then, observe what happens with its status: *Waiting for processing* → *Waiting for a worker* → *Processing in progress* → *Waiting for output to be created, waiting for verification* → *Verified, waiting for approval* → *Approved* (The plan is now closed; it’s grayed out, not approved yet). Click on a row to see more details, the timeline, and the evidence. Close the page and reopen it: the data is recreated from the spreadsheet. There’s no loss of data, and there are no duplicates.

The actual files of 2.4 (for example, `D:\OneCrewRuns\v24\state`) should only be viewed using `track list` / `track serve`. This command is meant for reading purposes only. However, the actual version being tested is OBS-1, not the version that is currently in use.

<a id="4-dùng-với-project-đang-có-onecrew-đọc-sổ--nâng-runtime"></a>

## 4. Used with the project that currently has OneCrew (reading the log does not improve runtime performance).

There are two differences between these two things:

- Only viewing the file (safe, no changes made): venv tries OBS-1 (item 3) + `track list|show|serve|open --project <project> --state-root <sổ>` to open the file in read-only mode (`mode=ro`). No records are written, and no locks are set. Only `track open|status|stop` writes the marker `tracking\server.json` (+ temporary lock). By default, the file is stored in the folder where it resides. For actual files, `ONECREW_TRACK_MARKER_DIR=<thư mục ngoài sổ>` is set to ensure that there are no additional files in the folder. The script SignSDK handles this. The runtime of the project is currently running (2.3 `venv-23` of SignSDK). Nothing is changed. hook/registry remains unchanged. It’s recommended to refer to the copy of the folder when the file is being processed. The file 2.3/2.4 can be read because the read-only model is available: `tasks/requests/events/attempts`.
- Upgrading the runtime to `@@VERSION@@` (so that the worker/hook of the project can run this version) is a separate decision. It doesn’t fall under this test, and it shouldn’t be done by anyone without proper authorization. The upgrade/rollback process should be carried out using the methods provided by 2.4 (`support …`, `BAT-DAU-THU` of package 2.4) after the Codex has reviewed and approved it.

<a id="5-dừng-màn-hình-và-quay-về-bản-trước"></a>

## 5. Stop the screen and return to the previous state.

- **Stop**: `track serve` → Ctrl+C or close window; session opened with script using `-PinFile` → script stops with `-PinFile` (stops by pinned identity); `track open` → `track stop` (or `verify\dung-trang-obs1.ps1`): stops the correct server that marker `<sổ>\tracking\server.json` points to after its `/api/health` matches PID/ledger/identity; old marker or gate already used by another process only deletes the marker, does not stop anything. Also auto-exits after 30 minutes without requests. Stopping the screen **does not** stop any worker or task.
- **Back to the previous state** (under certain conditions): If only the venv test is used (as described in section 3), then simply deleting the venv directory is sufficient. There’s nothing else to do. If this wheel has been installed over another venv, then reinstall the old wheel using `pip install --no-index --force-reinstall <wheel cũ>`, and then run `onecrew --version` to confirm the process. The log file doesn’t need to be refreshed, as this version doesn’t record any information in the log file. Only go back to the previous state **after** all the `track serve/open` commands have been executed.

<a id="6-giới-hạn-cần-biết"></a>

## 6. Limitations that need to be known

Read `docs\limits-obs1.md` and `docs\RELEASE-NOTES-OBS-1.vi.md` before making any conclusions. Summary: `claude` is a fake model (no real model). Only those root/node/attempt that are listed in the inventory are being tracked. In the session Claude/Codex, those outside of OneCrew are marked as “not yet tracked”. ETA is only used when there is an estimate available for the inventory. The server only listens to 127.0.0.1; it does not validate anything (personal devices). The changes made in dev12 have not yet been reviewed by the Codex team, and they have not been approved yet. There are no changes made to the branches/tags/packages 2.4.0.dev6–dev8 or packages dev9–dev11.
