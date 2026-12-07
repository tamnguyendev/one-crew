<a id="onecrew-revision-9--triển-khai-và-chạy-thử"></a>

# OneCrew revision 9 implementation and trials

Date 09/10/2026. Scope: general conversation, solution before implementation, consultation through provider and peg changes. Keeps intact Windows runner, ledger, recipe, grants and old task history.

<a id="luồng-đã-có"></a>

## Existing workflow

1. Entry creates/choose `CONV-`, reads solution/decision/question and delta before exchanging. Append receives `MSG-`/seq/ACK; no task or model calls are generated.
2. `solution propose` saves a fast version of up to 350 words and a detailed version with hash. Suggestions are kept separate; select the current version using compare-and-swap.
3. No provider specified: entry is continuing the reply. “Ask Claude review” is a private consultation request, pin solution and provider; do not change worker preference or assistant at the next turn.
4. Consultation uses its own CLI session, tools are disabled, only solution and question are provided. Runner returns ID immediately, up to a invocation/10–600 second interval, no fan-outs or self-fallbacks. Results have provenance, usage and stale flags; no approve or implement.
5. Users latching `SOL-`/hash; `job submit` mode change/delivery/branch must have bindings approved. Audit plain-reading is not forced to approve deployment solutions. The new workflow spec also needs to decide on the right hash; task before upgrading to the old authority.
6. Worker calls `solution_change` when to change entry vi/API/scope/acceptance. Native change puts a mandatory question into this gate. `CREQ-` keeps the task concerned; entry only suggests, not replies. Apply/publish/admission checks the gate. The running process may need to settle before writing a decision.
7. Reply `continue_unchanged`, `stop` or `revise_solution` requires hash request and reference for real answers. Do not manually increase budget, reset calls or launch. Stop remains active before task is enable. After changing solution, old candidate/session is removed from execution path; evidence remains.
8. Output/task question/consultation returns CONV and notification batch is available. ACK only marks received. No heartbeat AI at idle.

## CLI

Common commands `--project <repo> --state-root <state>` before the command group. Example PowerShell:

```powershell
$oc = 'D:\TamNT\Workspace\9.VMAgent\onecrew\onecrew.ps1'
& $oc --project 'D:\your\repo' conversation create --title 'Chức năng A' --key 'feature-a' --source codex
& $oc --project 'D:\your\repo' conversation read CONV-ID --after 0
& $oc --project 'D:\your\repo' solution propose CONV-ID --file solution.json --key solution-v1 --source codex
& $oc --project 'D:\your\repo' solution review SOL-ID
& $oc --project 'D:\your\repo' solution approve SOL-ID --revision HASH --source operator --reference 'Câu trả lời duyệt thực tế'
& $oc --project 'D:\your\repo' consultation submit --file review.json --start
& $oc --project 'D:\your\repo' consultation show CONSULT-ID
```

`solution.json`:

```json
{"brief":"Hành vi sẽ thay đổi và ví dụ chính.","detail":"Thiết kế, repo/contract, test và ràng buộc chi tiết.","acceptance":["Ví dụ kiểm chứng được"],"non_goals":["Phần không làm"],"assumptions":[],"questions":[]}
```

`review.json`:

```json
{"conversation":"CONV-ID","key":"review-1","solution":"SOL-ID","revision":"HASH","question":"Phản biện solution, chỉ ra rủi ro có căn cứ; không implement.","entry":"codex","reference":"Người dùng yêu cầu hỏi Claude review","provider":"claude","model":"sonnet","max_seconds":180}
```

`job submit` adds `--solution-id SOL-ID --solution-revision HASH` along with the granted grant/recipe. Approving a solution does not automatically grant shell access, Git push, native tests, or adding files to scope. `conversation question/reply --file ...` accepts API typed parameters; MCP exposes equivalent operations. `consultation route --file ...` reads rules only; `jev=true` is an opt-in exception to call an external evaluator, not dispatch a worker.

<a id="review-từng-phần-và-công-việc-liên-quan"></a>

## Review each part and related work

Owned/native defaults to a writer living on an SOL; no more jobs created with contracts for faster execution. Tasks independently use their own solution. Use the existing DAG workflow when parallel with ownership, dependencies and integration checks are sealed.

`solution bind --file binding.json` mounts legacy DAG before the first model call. JSON includes `task`, `task_revision`, `solution`, `revision`; the detail must embed the submitted spec hash. When extending in parallel, runtime checks the first slice and creates REQ review snapshot; no more model calls are made without reply. Approval only applies to the current pattern/contract; amendment invalidates the old review mark. `tests/test_solution_slices.py` check A → wait for real approval → B/C in parallel → D.

With a DAG changing the solution: approve the new spec, `work amend` to invalidate the correct dependency/ownership closure, then reply `revise_solution` with the new SOL containing the pin hash of that spec. Original code/grants/budget remain unchanged; published/applied candidates require separate reconciliation; do not automatically rollback user source. No scheduler exists to automatically create multi-repo graphs from natural language or native parallel writers without a sealed plan.

<a id="mcp-và-khả-năng-host"></a>

## MCP and host capability

Run `onecrew.mcp_entry --allow-discussion --source <host>`. Add `--allow-control` for the entry to be believed to write the actual decision or submit/resume; do not pass operator server to worker. Read/append do not dispatch itself; `consultation_submit` is a separate dispatch operation.

Verified two real CLI (Claude Code 2.1.286, Codex CLI 0.160.0) and read/append CONV, ACK stored under separate source. Script: `scripts/verify_mcp_hosts.py`; evidence: `revision9-live-evidence.json`. This is a privately configured CLI session; it does not mean that every Desktop window has automatically connected, or that every private message has automatically synced. Hosts must actually call the tool and receive ACK.

On this machine, MCP child uses Python native `C:/Users/NUC/AppData/Local/Programs/Python/Python313/python.exe`. Python Store runs smoke tests from terminal but host child returns Access denied. Launcher needs to import package OneCrew (install package or set PYTHONPATH). Claude `--safe-mode` disables MCP so it is not used for entry with MCP; worker consultation remains safe mode and operator tools are not allowed.

Codex for approval configuration by MCP tools. Only two read/append actions of fixture are given in live test; global approval or permissions solution/submit. [Official MCP Document](https://learn.chatgpt.com/docs/extend/mcp?surface=cli) are not changed. `scripts/verify_mcp_hosts.py` contains the run configuration; `docs/entry-mcp.vi.md` has a general entry guide.

<a id="routing-jev-và-học-từ-kết-quả"></a>

## Routing, JEV and learning from the results

Discussion does not read Claude-first preference of implementation. Explicit provider/model wins auto; consultation default alias is Claude `sonnet`/Codex `gpt-6-luna`, Kiro must specify model. Host only sends intent `consult` for real request; quotes/mentions saves as data. No classifier keyword calls model itself because of Claude.

Auto needs policy/workload/candidates clear. Filter rule auth/capability/tier/quota fresh before dispatch; quota unknown keeps unknown. JEV optional **shadow**, no override pin/rule or permissions. Intent evaluator persists before API call; loses result keeps unknown and does not retry charge itself. Do not send source/full transcript/credentials. separately JEV; usage/cost without then null. Exchange price CLI reported is not considered subscription invoice.

`consultation feedback --file ...`: `cid`, `reference`, `accepted` (boolean), `missed`/`rework` (non-negative), `evidence`. Feedback has a source for consultation/route/usage/latency for first-review acceptance and rework evaluation; does not self-transform into instruction/skill or promote policy. Actual benchmark between model and permission to enable JEV auto-apply is the latter; this version does not enable auto-apply.

<a id="giới-hạn-nghiệm-thu"></a>

## Acceptance limit

- Live Claude review solution compilation is complete; not testing client applications or proving every review is correct.
- Recovery, stale revision, hold required question, gate task, notification ACK, DAG slice gate checked with fixture; see coverage for the final set of tests.
- Kiro uses an existing adapter CLI, but live MCP conversations on Kiro have not been confirmed in this turn.
- Callback inserts itself into an unavailable Desktop; use conversation/inbox/feed when attaching or asking for status. Do not re - enable heartbeat schedules.
- Attribution local does not require multiple user authentication. Do not read private chat history/hidden reasoning.
- No eight-hour soak, model optimization benchmark or guaranteed detection of any semantic bias. Next test task must have a clear scope and test example.

<a id="bài-học-từ-nâng-cấp"></a>

## Lessons from Upgrades

Check with ACK in ledger, don't believe model answer that sync. Separate startup capability MCP from inference capability. Provider's successful receipt only proves generated output, not tool/AC achieved. Keep smoke failures and reasons; don't cover them with same retry ID or reset budget. Windows read/atomic replace receipt has short, finite retry for sharing violation; don't retry model just because file is busy.
