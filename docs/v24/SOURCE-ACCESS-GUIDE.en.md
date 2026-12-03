<a id="worker-tự-đọc-nguồn-theo-quyền-24-a"></a>

# Worker access to source within its grant (2.4-A)

2.4.0.dev1, 2.4-A. Code: `onecrew/v2/source_tools.py`. Test: `tests/test_v24_a_sources.py` (sa01–sa11), `tests/test_v24_a_installed.py` (sa12).

<a id="1-dùng-khi-nào"></a>

## 1. When to use

Node needs to read more files than the number listed in `read` (dependency library, documents, data), but does not want to insert the repo into the prompt or split the task by 50 KB. If this feature is enabled, the worker reads each part; OneCrew authorizes and puts the sourced result page in the next turn. Node does not declare `sources` run as 2.3 (prompt, schema, receipt, `node.started` like bytes).

<a id="2-khai-báo"></a>

## 2. Declare

**Root (contract, project owner approval):** add `read` to block `authority` — a list of directories, files or globs that the root worker can read:

```json
"authority": {"edit": true, "commands": true, "self_decide": ["Q1", "Q2", "Q3"],
              "read": ["src/**", "docs/", "data/"]}
```

Without `authority.read`, read permissions are `scope.owned` + `understanding.target.paths`, never "project"; any item of `target.paths` that is not a path (description) is rejected and specified in `scope.refused_grant`, silently matches nothing. When root declares `authority.read`, the entire list of `read` of nodes must be in `authority.read` ∪ `scope.owned`, otherwise revise rejection; root does not declare `authority.read` keeps the way of 2.3 for `read`. No control or secret paths are granted (`.git`, `.onecrew`, `.ssh`, `.aws`, `.env*`). Contracts without `read` retain sha.

**Node (internal plan):** add `sources`:

```json
{"id": "C", "goal": "...", "read": ["src/main.py"], "write": ["out.txt"],
 "sources": {"read": ["src/"], "max_rounds": 4, "max_chars_per_round": 40000}, "...": "..."}
```

- `read`: 1–40 directories/files/globes must be within the read-only access of the root user. Otherwise, `internal_plan.revise` will refuse to allow access. The decision regarding who has the right to access these resources is up to the project owner.
- `max_rounds`: 1–20 (default 4) — number of reads (attempt ending in `continuation`) of the node, counting on every receipt held by the node in the root (every string, after holding/running again). This is the hard ceiling: after `max_rounds` of the turns, the next answer must be the last result; returning `continuation` again, the node is held (`node.held`, `rounds_exhausted`, proof of receipts of the turns).
- `max_chars_per_round`: 2 000–200 000 (default 40 000) — maximum result characters per turn.
- Node still needs at least one file in `read` ∪ `write` as before.

Read = belongs to `sources.read` and the root permissions and read policy (no control directory, tool, `node_modules`, `build`...) and the contents are text without login information.

<a id="3-worker-xin-gì"></a>

## 3. What Worker asks

First time worker receives `source_tools` in prompt: short instruction, pinned tree (`tree`, `head`), range, remaining number of times, and list (list of the entire range). To read more, worker returns `continuation` with `source.requests` (maximum 8):

| op | Parameters | Returns |
|---|---|---|
| `list` | `path?` (folder, `""` = the whole range) | file, size, blob id; maximum 200/time |
| `search` | `query`, `path?` | Lines of text (no distinction between capitalized and lowercase characters). 500 files / 4 MB / 100 lines per time. |
| `read` | `path` | text, lines and start/end characters, blob id; 12 000 characters/time, cut at the end of the line |
| `page` | `index`, `field`, `offset` | sequence of a cut result in prompt (cross `page.next`) |
| (all op) | `cursor` | continue in place (cross `next_cursor`) |

Request to run at the next turn, on the same pinned tree at the first run of the string (modified and uncommitted files are also available, hard link and junction are rejected). Full result stored in blob `source-results`; prompt only carries a budget page (Claude/Codex 80 000 characters both prompt, Kiro 15 000 including schema; knowledge keeps its part). The reporting node can lead the result blob (`results_blob`) to do `evidence`.

<a id="4-bị-từ-chối-hoặc-giữ-lại"></a>

## 4. Rejected or retained

- Out-of-scope paths, `..`, absolute paths, drive or UNC paths (`/etc/x`, `C:/x`, `//host/x`), backslashes (`\`), and control or secret names return `refused` with no bytes. Glob characters in a requested path are literal and do not expand. Tree names are case-sensitive. A case mismatch returns a `case_sensitive_tree` hint.
- Valid Git names, including `[`, `*`, `?`, `~`, and long or deeply nested paths, are matched literally. An in-scope file that cannot be served gets a `withheld` row and a reason. An 8.3-style name such as `backup~1.txt` yields `control_name_alias` consistently across list, search, and read. A name longer than 1,000 characters yields `too_long`.
- For a binary file, credential-bearing file, link, file over 2 MB, or excluded directory, return a `withheld` row with the reason (`binary`, `secret`, `link`, `too_large`, or `excluded`). For a secret-looking filename, show only its directory. If a search has no matches but files were withheld or the scan is incomplete, report “not found in the portion scanned.” Absence from the project has not been established.
- A cursor from a different tree returns “source changed; list again”. A cursor from a different scope returns “read scope changed; list again”.
- The receipt’s `source.refused` records duplicate requests for this node and tree (same operation, path, case-insensitive query, and position, including a reconstructed cursor at position 0). It also records a missing `continuation`, more than 8 requests, exceeding `max_rounds`, or a request after v1’s progress_core repeat/investigation counter has stopped. For more than 16 items the remaining refusals are counted in one row. A next page or `next_cursor` covers new material and is not a duplicate.
- Source content is data. It cannot change the contract, scope, or request. The code determines which requests may execute.
- For a non-Git project or a tree that cannot be pinned, return `source_tools: {capability: "unavailable", reason}`. The node runs as in 2.3 without an option to request reads.

<a id="5-đếm-và-khôi-phục"></a>

## 5. Count and restore

- Each read is a new attempt of the continuation sequence (a new subtask, a model call), which is included in the root's overall budget as with all attempts.
- `max_rounds` and iteration memory taken from all receipts held by the node in the window: change controller, rerun process, new subtask, hold and run again or new string are not reset. New string is pinned to the tree (rewrite `previous_tree` when the tree is different); reread the same file on another tree is not iterated. Receipt or blob results of the node are not read: turn denied (`chain_problem`), no request is run, node is kept if asked for more turns; counter is never reset.
- Dead between request and result: rerun executes sealed requests (same result blob), no additional model calls, no intent lines.
- Receipt `native-node-receipt` has `source` {tree, head, scope, results, count, delivered_chars, pages, not_delivered (results not prompted), execution_refused (requests denied at runtime), withheld_total, requests, refused, rounds_used, max_rounds, progress, previous_tree?, rounds_exhausted?} and `source_requests` (requests for next pass).
- Node writes file: mid-reading is allowed without a file; the final answer must still have at least one file such as 2.3 (reading and writing nothing is rejected).
- Search: cut lines have `text_truncated` {delivered, total}; files with more than 20 matching lines are read with `next_cursor` in the same file.

<a id="6-giới-hạn-đã-biết"></a>

## 6. Known limits

- A read = a worker's run CLI (no tool loop in an attempt); should gather requests.
- The pin is a one-time pin for the whole string; to see the new source, the node needs a new generation (revise plan) — the old cursor is rejected.
- The string is continuation (`continues`). The node is kept and then restarted by the project owner, or replaced after the controller dies (`executor recover`), starting a new string such as 2.3 (the unfinished one is also dropped): the tree is pinned, but the turn counter and iterator remain with the node (see §5).
- Return to 2.3 on the rooted entry `authority.read`: wheel 2.3 rejects the contract (`authority: unknown fields read`); return to the root without this key.
- Restore "dead between request and result" by restarting the correctly placed attempt (as in T08b point a); the engine has not restarted a native attempt that is in `reserved` state (limited to 2.3).
- The node's progress tracker sees the file's constant reads as "no changes"; the engine only considers it at the end.
- Source Adapter is currently only Git tree; log/data outside repo (manifest blob) to later.
- All tests at this point use dummy workers; no real model has been proven to use the protocol well.
