# OneCrew 2.5.0.dev10 — beta UI OBS-2 (prerelease), 05/11/2026

**This is a prerelease (beta) of the OBS-2 monitoring interface**, not a stable 2.5 and not the entire 2.5 roadmap. MR-R, 2.5-A/B, RD-A and CP-1 are not included in this release. No pre-acceptance testing. Codex has reviewed dev10 and no new blockers are detected within the patch scope.

| Item | Value |
|---|---|
| Tag | `v2.5.0.dev10` → product snapshot `c4951f6ee1bc8ab41d055e0091246d95233fae28` |
| Version | `2.5.0.dev10` |
| Checked Package (Intact) | `onecrew-2.5.0.dev10-obs2-c4951f6.zip`: package directory with `manifest.json`, `SHA256SUMS` (18 files), `wheel/`, `verify/` |
| Wheel | `onecrew-2.5.0.dev10-py3-none-any.whl`, SHA256 `57445419e7c616f8e7c9f00039c7ac1b8ccc384c4cf464a27e3bc04b9d6879a1` (same file with wheel in package) |
| User Manuals | `onecrew-2.5.0.dev10-su-dung-<commit tài liệu>.zip`: Document and script, outside the freeze packet; identifier as document commit specified in `NGUON.json` |
| Checksum | `SHA256SUMS-release.txt`: SHA256 of each release file |

<a id="bắt-đầu"></a>

## Get started with

- Repo has not been used yet: OneCrew; [Start using](GETTING-STARTED.en.md).
- Repo in use OneCrew: [Only open new UI, or raise runtime](EXISTING-ONECREW-REPOSITORIES.en.md).

<a id="có-gì"></a>

## What is there?

Local web interface, read-only, open with `onecrew track open` or script open/stop pinned in package:

- Work card board by stage. Filter and sort are view-only. Status and "decision needed by you" display separately.
- Open a card to view: the solution options, current output, verification results, and the cycle of verification/repair.
- Timeline: each job a line, with name, status and duration. Click to see each turn and evidence of that step right in the page.
- The "Decisions you need" tab has a command template PowerShell to copy. The command template only works if the project hook matches the runtime of this page and window. If it doesn't match, the page states the reason and does not include a write command. Copying does not write decisions: you run the command yourself in your terminal.

<a id="đã-khép-trong-vòng-này"></a>

## Closed in this loop

- P3 (dev9): After copying, focus stays in the right node of the right choice. Late results do not drag focus or the reading position back to the old one.
- P2 (dev10): The old copy that returned a late error no longer backs up the old command. This is true even if there was a newer copy, a task was changed, a binding was lost, or the plan was changed to the new one. The current copy will still run as it was.

<a id="vấn-đề-đã-biết-không-chặn-beta"></a>

## Known issue (not beta blocking)

- When the clipboard is waiting for the browser to return the result that the page redraws (due to other data changes), the tag can temporarily say "Not copyable". When the result is available, the update message is correct.

<a id="phạm-vi-và-giới-hạn"></a>

## Range and Limits

- UI is read-only: no approve, no answer, no stop or continue task. Closing the page or stopping the UI does not stop the worker.
- Display only tasks with data in the OneCrew ledger. Do not automatically track all Claude or Codex sessions outside OneCrew.
- Server only listens `127.0.0.1` and is not authenticated: used on the personal machine.
- Unchecked in this turn: browser native clipboard (check only with controlled dummy clipboard); real pilot and large window; real provider/model; master commands that successfully run from the master terminal (check only the rejection of those commands in AI session).
- Do not rerun gate 2.2 entirely; release criteria remain unchanged.
- The `README.vi.md` in the frozen package is written for the build machine. It includes that machine's path examples, which are not required for other machines. Use the usage guide instead of those examples. The package does not contain the ledger, logs, or keys: the release run scanned secrets and ledger files within the package, wheel, and guide.

<a id="kiểm-đã-chạy"></a>

## Checks run

**Packet builder runs on package and end wheel by itself** (snapshot `c4951f6`):
- verify package 9/9; 142/142 file in wheel duplicate commit;
- browser OBS-2 150/150; static binding 56/56;
- binding shift between session + focus + late copy 196/196;
- reject master commands during session AI 2/2; open/stop the correct session 4/4;
- R7-2 (landmark state) same as previous version; OBS-1 ux03 and stale_detail same as previous version, each check.

**Codex self-checks when reviewing dev10:**
- 18/18 checksum; 140 Python files match snapshot and installation;
- binding, focus and late copy 196/196;
- Independent probe ever made dev9 red: 46/46.

**Inherited, not rerun** (code runs with identical bytes to the inspected version):
- 6 source modules 66/66 and 13 scripts OBS-1 70/70 of dev9;
- dev8's OBS-2 103/103 and OBS-1 96/96 groups.

**Practice instructions during the release process:** 42/42 is checked in the lab. The paths have white spaces between them. The registration form remains unchanged. The parts that have been practiced include:
- new repo;
- The repo is running runtime 2.3.0.dev11: only open the UI, copy the ledger, and view the ledger in read-only mode;
- raise runtime and return to the hook, on repo lab.

Steps need master or real model not rehearsed. Details in [Repo in use OneCrew](EXISTING-ONECREW-REPOSITORIES.en.md)'s "Rehearsed" section.

Causes, fixes and detailed proof: handover records `docs/obs2/HANDOVER.vi.md` in repo (dev8, dev9, dev10).

<a id="góp-ý"></a>

## Feedback

Attached:
- `onecrew --version` and commit in `manifest.json` of the package;
- result `onecrew doctor`;
- the steps done and the page screenshot.

You can create a secret filtered diagnostic package that is only saved on your computer: `onecrew support report --text "<mô tả>"`, then `onecrew support bundle <mã báo lỗi> --out <thư mục ngoài sổ>`. Read the package again before sending.

**Do not send:** windows (`ledger.sqlite3` or root directory), key/token, file `.env`, account configuration.
