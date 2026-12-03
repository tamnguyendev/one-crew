<a id="trang-gộp-một-trang-theo-dõi-xem-mọi-sổ-trên-máy"></a>

# Viewing all ledgers on a machine from one tracking page

The existing monitoring page can also show other ledgers on the same machine. Every ledger is opened **read-only**. The page cannot approve or close work and writes to neither ledgers nor files.

<a id="mở-trang"></a>

## Open Page

```powershell
onecrew --project <repo> --state-root <sổ chính> track open --so <sổ thứ hai> --so <sổ thứ ba>
```

`--so <thư mục sổ>` is usable for `track serve` and `track open`, and can be repeated. The directory must contain ledgers; if not, the command reports an error and does not open the page. `track open` only reuses a running server when that server has exactly the ledgers specified by `--so`.

To avoid retyping, write to `tracking.json` in the main ledger's directory:

```json
{
  "port": 9692,
  "so": ["D:\\thu-muc\\so-phat-trien", {"path": "D:\\thu-muc\\so-dieu-phoi", "ten": "điều phối"}],
  "de_xuat_tu": "D:\\thu-muc\\ROADMAP.vi.md",
  "phien_claude_thu_muc": ["C:\\Users\\ten\\.claude\\projects\\<thư mục dự án>"]
}
```

| Internal key tracking.json | Meaning |
|---|---|
| `port` | Fixed gates (not required) |
| `so` | Additional ledgers to display. Each entry is a path or a `{"path", "ten"}` object with a display label. |
| `de_xuat_tu` | your markdown file; bullet points are now at "Suggest awaiting you" |
| `phien_claude_thu_muc` | Claude session log directories are allowed to be read; not listed is not read |

The file is read again each time the page loads. Without `--so` and without three keys `so`, `de_xuat_tu`, `phien_claude_thu_muc` the page stays the same as before.

<a id="trang-có-gì"></a>

## What's on this page

Top Filter Window: All, or each window. The window label is taken from the folder name (the folder name `state` is taken the name of the parent folder).

**Tasks** (`#viec`): a list of tasks from all ledgers, each line recording its ledger. Clicking a task opens the correct task in the correct ledger. Tasks under the `plan:` key of the old OneCrew version are marked as **old format**. The list loads once in full (no "Load more") and does not compare inspection results with the current project version; opening a task compares it as before.

**Claude Session** (`#phien`):

- Job Range: unrecognized and unclosed jobs of the currently viewed windows. Old-style jobs are not in this range (cannot be closed by a closing command); they remain in the Jobs tab.
- Session Grid Card: each session observed, name, status (working: last step less than 2 minutes; free: less than 1 hour; remaining finished), last step, number of steps.
- What Claude did: lanes and number ranges of the most recent observation session. Tokens and expenses are on the session's own page (click "open lanes, numbers, tokens"), as the log is only open for the session of your choice.
- Job assignments: assignments and messages, last before last, divided by date. "job (guess)" is the name of the job found in the summary or first three lines of the message; it is guessing, not a log.
- Agent Self - Alert Step: lines `BƯỚC:`.
- **Proposed waiting for you**: bullet points from the `de_xuat_tu` file.

<a id="dòng-bước"></a>

## Step Line

Agent writes a separate line starting with `BƯỚC: <định làm gì>` before every major step. The page reads that line in the main session and sub-agent text, only in directories in `phien_claude_thu_muc`, and next to the command immediately after it, the self-declared, unverified agent label. This line is only for the purpose of seeing if it is not reached, completed or scheduled. Engine workers do not apply this rule (their products must be verbatim).

<a id="che-dữ-liệu"></a>

## Cover Data

All text from logs, ledgers, and proposal files is masked before display: keys, passwords, tokens, emails, and paths. Your typed input, tool output, and lowercase agent text are not uploaded to the page. Masking is based on patterns and is not absolute: only the project directories you accept to appear on screen are listed.

The aggregate page is only open for the browser on this machine itself. The log reads only edited files for 14 days, up to the latest 60 files.

<a id="quay-lại"></a>

## Back to the

Remove three keys `so`, `de_xuat_tu`, `phien_claude_thu_muc` from `tracking.json` (or delete the file if the file only has them) and reopen without `--so`.
