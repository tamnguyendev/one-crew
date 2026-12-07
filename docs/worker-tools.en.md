# How workers use tools through OneCrew

Worker Codex/Claude/Kiro can request tools via schema for OneCrew execution. Native shell, browser, MCP, and CLI hooks remain disabled. This is an artifact workflow with core-managed tools, not a workspace agent with host command execution authority.

| Tool | Permission and scope |
|---|---|
| `read_file` | `tool.read`; reads the correct file from the assigned immutable snapshot, up to 6000 characters, reports truncated if longer |
| `search` | `tool.read`; searches for literals in text snapshots, returning up to 20 results with path/line numbers; does not read files outside context |
| `run_check` | Requires `tool.check`. Runs a check identified in the sealed profile against a candidate that changes only the assigned file. Runtime code executes through the configured `container_test`. |

Profile adds optional fields:

```json
"tools": {"allowed": ["read_file", "search", "run_check"], "max_requests": 6}
```

At submission, grant `artifact.generate` and the corresponding `tool.read` or `tool.check` permission. Use a sequential profile by omitting `parallel` or setting it to false. The existing two-worker artifact workflow is still available. Multiple tasks can share a core. Each tool-enabled conversation runs sequentially. This workflow does not provide browser access, external MCP servers, dependency installation or an arbitrary shell.

The core lists file names and lengths. The worker can request source text, search for content or submit a candidate for a trial check. The response includes `action`, `argument` and `artifact` (summary, files and backlog). The final `submit` must include every intended change. A `run_check` candidate is temporary. Read and search requests cannot carry edits. Workers cannot change grants, gates or the ledger. After a tool check passes, the core still runs the final gates and evaluates acceptance separately.

Each model call counts against the existing managed-call budget. A separate limit of 1–20 tool requests applies across the entire task, including repairs and handoffs. The core blocks repeated identical requests. It checkpoints the intended action before execution and stores a receipt afterward. If the receipt is lost, it can repeat a read or a check against the snapshot without calling the model again or raising the limit. These tools have no authority to produce external side effects. The container has a read-only source mount and no network access, ledger, credentials or Docker socket.

The core checks cancellation, pauses and deadlines before and after tool execution and within the container client. A pending tool request blocks worker changes, amendments, change requests and grouping. Resuming continues the same recorded action. Status and outputs show tool counts, pending requests and receipts without calling a model.

Eight tests cover permissions and scope, read/search/check/submit, request limits and lack of progress, a crash during receipt handling, cancellation and truncation. A fixture worker exercised the broker with a real Docker run and zero live model calls. Whether all three models independently select the appropriate tool remains to be verified on a real task once the user specifies its scope. [Native Docker evidence](worker-tools-evidence.json)
