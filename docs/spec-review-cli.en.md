<a id="cli-duyệt-spec--lát-đầu-của-onecrew"></a>

# The first OneCrew specification review CLI

<a id="yêu-cầu-và-phạm-vi"></a>

## Requirements and scope

Source: user request date 08/10/2026: spec list, quick verbal review easy to understand, approve via CLI; file still contains details for AI.

Status after fix 2: SR01–SR08 has implementation and verification; 24 tests passed, including 8 new regression tests. Error spec isolated and history separated from current file reading. Runtime coordination and worker isolation approval permissions have not yet been implemented.

A Markdown file has two parts: `Duyệt nhanh` and `Chi tiết cho AI`. The quick part is the contract for the results, scope, layoffs, commissioning, notes, budget, and questions. The details describing the implementation, interface, and testing; no self - adding product obligations are not stated in the quick part. CLI cannot fully self - verify the semantic consistency between the two parts.

| ID | Acceptance requirement |
|---|---|
| SR01 | A file containing both a quick and detailed version; the quick version contains seven entries, up to 350 words separated by spaces; no content cut out to fit the screen |
| SR02 | `spec list` show ID, name, status; `--pending` filter the spec has not been approved properly the current content; error message spec is not valid and still list the valid spec, not assign approved to the error spec |
| SR03 | `spec review ID` show quick section and version code; `--full` show file as well; read commands do not call model or write state; other specs are wrong formatting; ID valid, ID duplicate targets are rejected |
| SR04 | `spec approve ID --revision HASH` Record the decisions correctly. SHA-256 Record the content, the time, and the person who recorded it. Reject the old hash values and the questions that haven’t been resolved yet. |
| SR05 | `spec request-changes ID --revision HASH --comment TEXT` write request for correction; do not delete spec or lose previous decision |
| SR06 | `spec diff ID` fast comparison with the latest decision, separately report if details change; `--full` for full diff; `spec history ID` read saved decision even if current spec file is malformed; error state repository must still report errors |
| SR07 | Bad file format, duplicate ID, project exit path and error state are not interpreted as approved; fix the file after approval as the state to review |
| SR08 | Runs on Windows using standard Python, no service/model required; has launcher, sample spec and test flow using |

Beyond this slice: dispatch agent, auto-import old nursing-assistant spec, user authentication, isolated approval warehouse, dashboard, multiple machines. The approve command here is a local decision ledger, not a permission boundary against an agent with full filesystem access. The approver name is a declared label or OS account name, not yet verified identity.

Approve acknowledges spec approval, does not run AI, does not certify functions has been reached and does not allow deployment. The old spec contents remain the same.

<a id="cách-chạy"></a>

## How to Run

From directory OneCrew, using Python 3.10 or above:

```powershell
python -m onecrew spec list
python -m onecrew spec review SPEC-001
python -m onecrew spec review SPEC-001 --full
python -m onecrew spec diff SPEC-001
python -m onecrew spec approve SPEC-001 --revision <mã-vừa-hiện>
python -m onecrew spec request-changes SPEC-001 --revision <mã-vừa-hiện> --comment "Chỉ làm luồng đọc và duyệt trước"
python -m onecrew spec history SPEC-001
```

Windows Launcher: `./onecrew.ps1 spec list`. It uses `.venv/Scripts/python.exe` of OneCrew if available, or `python.exe` of PATH. Can set `ONECREW_PYTHON` to select interpreter; no global settings are required. Launcher keeps the directory as it is, unless the user specifies the project:

```powershell
./onecrew.ps1 --project "D:\duong dan\project" spec list --pending
```

Commands support `--json`. `--by "Tên người duyệt"` is an option on two decision-writing commands. Revision code is the first 12 characters of SHA-256; the ledger stores the full hash. If content changes even in details, the old version is no longer approved for the new one. `diff` helps avoid re-reading everything. Pure CRLF/LF line ending changes are normalized; other content changes are not ignored.

If there are formatted, unreadable or duplicate specs ID, `list` still show valid specs and each error separately; `--pending` do not hide those errors. JSON return `specs` for valid copies and `errors` including `id`, `path`, `error` for error files (`id` can be null if the file name is invalid). Exit code is 2 when errors are still present, 0 when read in full; scripts must consider both exit code and data. ID duplicate is excluded from the valid list even if a file in the group is still written badly. Review/approve/diff another ID is not blocked by this error group.

`history` reads the decision ledger by ID and remains usable if the current spec file is malformed or has been deleted. A well-formed ID with no decisions returns an empty list without creating a database. A malformed ID or damaged decision store returns an error. If the current file is invalid, `list` must not display it as approved on the basis of a previously stored approval.

Specs reside in `specs/SPEC-*.md`. The SQLite decision ledger is at `.onecrew/spec-reviews.sqlite3`, located outside Git; each decision retains a content snapshot. SQLite is the local decision store, not a scheduler. The CLI only hashes this spec file and does not track linked document content.

<a id="quy-ước-viết"></a>

## Writing conventions

Use [Spec sample](../specs/SPEC-001-duyet-spec.md). Quick response:

1. What will users do?
2. What's this time?
3. What to later?
4. How to try to achieve?
5. What changes/risks should be known?
6. Budget or work limits?
7. What other decisions are n't finalized?

Item `Cần quyết định` uses `Không có.` or checklist `- [ ]` / `- [x]`. Unchecked cells cannot be approved. All other items must have content. If the quick copy exceeds 350 words, CLI will give an error so that the author can shorten or split it; do not hide the condition.

The author updates both sections before requesting approval. Do not summarize via a single LLM call each time a screen opens: the CLI displays the full quick section in the correct file being reviewed, so reading/approving does not consume model tokens.

After approval, keep the spec stable. Write the deployment plan and progress in a separate artifact with reference to the approved revision; do not include the operation log in the spec. When the request/binding/testing is actually changed, update both the quick and detailed version and approve the new revision. CLI has not verified the semantic consistency between artifacts.
