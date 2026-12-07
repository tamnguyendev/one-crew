<a id="ghi-chú--onecrew-240dev13-obs-1-beta-local-bản-vá-p2-theo-review-codex-trên-dev12-chưa-tagpush-chưa-nghiệm-thu"></a>

# OneCrew `2.4.0.dev13` — local OBS-1 beta with the P2 fix from Codex’s dev12 review (not yet tagged, pushed or accepted)

**dev13:** local patch on dev12 `4cdb384` (released). The "Release" line just below is that of dev12.

**Release:** Beta version has been released 04/11/2026 03:30 – with tag `v2.4.0.dev12` (annotated with `838b780`). The snapshot is `4cdb384`. The branch `claude/onecrew-obs1` on the origin is `148873c` (previously `6050b89`). The push was not forced. Then, this commit was made. Tags `v2.4.0.dev6`/`dev7`/`dev8` and the branch `claude/onecrew-2.4` remain unchanged. This was confirmed by `git ls-remote` after the push: `D:\OneCrewRuns\obs1\release-dev12\release-verify.json`. Not yet reviewed. Not stable. No runtime improvements have been made. The codex has not been reviewed yet by dev12.

Snapshot, wheel and SHA256 of this package: `manifest.json` next to this file (and the first line `BAT-DAU-THU.vi.md`). This note is only true for that snapshot/wheel.

<a id="có-gì"></a>

## What is there?

- `2.4.0.dev6` (beta 2.4 released 03/11, tag `v2.4.0.dev6`) + tiles **OBS-1**: `onecrew track list|show|evidence|serve|open` — read-only monitor (task list, details + timeline, proof, local site).
- Four revisions after the Codex review 03/11 (P2-01 closed ≠ takeover; P2-02 old attempt observation; P2-03 wait period ended; P2-04 server project limit) — from `2.4.0.dev7`.
- **New in dev8 — Blazo-oriented UI/UX loop** (review Codex UX on dev7, UX-01…UX-08): overview → task details → timeline by task/attempt → evidence for each step; two columns on wide screens, list ↔ details on narrow screens; read/focus/scroll sections remain consistent across poll rounds; change project closes details of other projects; questions now show full options with copy commands (no auto-answer); keyboard selection, details in view, URL retains task on reload/Back; three "done" types with three labels/colors (accepted / inspected, pending acceptance / closed); time labels correct in magnitude (since approval – schedule / execution – attempt / pending); old timeline → new, old attempt history and technical events collapsed; evidence has name/type/timestamp. **P2 server identification**: `track open` only reuses server matching instance/version/ledger/scope, does not stop strange processes, locks on simultaneous open; add `track status`, `track stop`, `track open --no-browser`; scripts `verify\mo-trang-obs1.ps1` / `dung-trang-obs1.ps1`. Details: `docs/CHANGELOG.md`, `BAO-CAO-OBS-1.vi.md`, matrix `UX-OBS-1.vi.md`.
- **New in dev11 (review Codex on dev10 `5e66903`, 3 P2 + 1 P3): ** passage "to now" / current line / last axis forwards according to server clock per poll even if the window is silent (disconnect → stand + label); detail pane shows only output / proof of the correct turn or (job, generation) selected, "no output" specified, valid inheritance separately from the source; all timeline comparisons by value (not compared other offset strings); at 1280×720 see full axis does not scroll horizontally (tree 170 px, detail pane under the chart to 1400 px).
- **New on dev12 (independent Codex release review on dev11 `7c8bfca`, 4 P2 + 1 P3):** R1 evidence correctly attaches to event/task/generation/iteration of each use (two generations with same bytes do not mix labels; both inheritance and new creation appear simultaneously; history longer than download window never becomes "no output", logs state unloaded parts); R2 server/CLI exposes only one project, never leaking paths or ledgers of other projects in any field; R3 one secret filter gate for all outputs (ledger unchanged); R4 details always belong to the selected task during load/error/late/recovery, overview and detail freshness display separately, slow details still appear within poll cycle; R5 open/stop pinning hard to package + verified run, stops correct viewer opened. Details `docs/CHANGELOG.md`, `GIAI-PHAP-OBS-1.vi.md` §10, table `UX-OBS-1.vi.md` §5.
- **New in dev13 (review Codex on dev12 `4cdb384`, one P2):** each selected task allows only one read attempt; polling (or re-clicking the correct task) waits for the running attempt without switching; maximum wait is 45 seconds (the "loading" line counts elapsed seconds); exceeding 45 seconds cancels that attempt and displays "45 s timeout, no response"; after three consecutive timeouts without any response, automatic retries stop and a "Retry" button appears; immediate errors (network, HTTP) are not counted and do not clear the sequence, retries continue on every list refresh as in R4; only one response displayed ends the sequence; clicking a task (including the currently viewed one), pressing the button, or reconnecting opens a new sequence; during retry, the status line and page header show "retrying" with elapsed seconds; after "Retry" via keyboard, focus remains on the status line then moves to the task title; switching or closing a task cancels the running read attempt (reopening starts a new attempt, late responses from old attempts never reach the page). Search for similar errors when fixing: if overview hangs, the page freezes under the "connection OK" badge → reading overview now waits up to 5 minutes (slow overview still runs like dev12; if never responds, the badge reports "CONNECTION LOST").
- Nothing changed at runtime 2.4: only modules `onecrew/v2/tracking*.py`, command groups `track` and tests were added; no logs, no hooks, no models.

- Just started working on dev9 (reviewing the Codex on dev8). In P2-A, the “From the moment of rendering” timer works correctly when the window doesn’t change. In P2-B, the response message is complete (including project, window, and `--reference` fields for the user to fill in). There’s a 402-pixel overflow at 390 pixels, with a long project path that needs to be corrected. The filtering process is fast, and there’s a numerical display. The list is condensed when reading details. There’s a current step in the header, along with “n questions waiting for you”. The questions are numbered. There’s a countdown when there’s a measurement. There are labels in Vietnamese. There’s a badge with symbols. Details `docs/CHANGELOG.md`.

- New in dev10 (key to design): timeline-centric verbose screen Gantt/waterfall: task tree → turn (left), timeline top bar (center), step verbose pane (right); placement/execution/wait/check/to-now-at distinction; landmark; fold old history; annotation; select interval. P2-A: sticky question entry `REQ id + revision`, request disappearance/change with notes. P2-B: command template PowerShell with apostrophe exe venv. verbose `docs/CHANGELOG.md`.

<a id="không-có--chưa-chứng-minh"></a>

## No / Not Proven

- Not the full roadmap: MR-R (multi-repo read) is developed on a separate branch and not part of this package; OBS-2, CP-1, and subsequent features are not yet available. No task control from the screen (no approve/stop/edit).
- All checks use pseudo `claude`; no real provider. Latency measured on a small window. Browser checks: Chrome headless (operations played by harness in real page, no real user/screen-reader).
- Codex independently reviewed dev11 `7c8bfca` (03/11 ~20:57) and specified R1–R5; dev12 fixes have not been reviewed by Codex; no beta has been accepted; beta is not stable and no runtime has been raised. Full Gate 2.2 is not rerun for this slice (only module tracking and cli imports this slice).

<a id="bằng-chứng-gắn-snapshot"></a>

## Snapshot Mounting Proof

`verify/thu-goi-obs1.ps1` run the full rerun (V1–V17, including V14 manipulation UX in Chrome headless, V15 identifier `track open` and V17 counter-test R1/R2/R3/R5 of the release review) on your machine and record `verify-report.json` + `ux-results.json` + photo `evidence\ux-*.png` stating correct version/commit of the package; handover report `docs/BAO-CAO-OBS-1.vi.md` record the package builder check result on the same snapshot.

<a id="cài-dừng-quay-về"></a>

## Set, stop, go back

`BAT-DAU-THU.vi.md` §3 (install venv for testing, open the screen via `mo-trang-obs1.ps1 -PinFile` or the hard-pinned pair `mo-trang-obs1-dev12.ps1`), §4 (read the ledger of a project with OneCrew without upgrading the runtime — e.g., SignSDK retains runtime 2.3), §5 (stop the screen via `track stop`/`dung-trang-obs1.ps1`; revert to the previous conditional build).
