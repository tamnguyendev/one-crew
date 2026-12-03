<a id="runtime-tự-vận-hành-local--spec-004"></a>

# Runtime self-operates locally — SPEC-004

OneCrew already has a controller that executes local tasks through CLI: Conductor → policy selection → worker backend/frontend → gate HTTP independently. After that, there’s a review step, followed by corrections with certain limitations. Finally, the results are committed and handed over. This is a moment to verify the profile form CV. It’s not yet the time for the general executor to handle everything repo/backend..

<a id="giao-việc"></a>

## Assign tasks

```powershell
cd D:\TamNT\Workspace\9.VMAgent\onecrew
.\onecrew.ps1 task run --autonomous `
  --brief examples\cv-autonomous-brief.vi.md `
  --output D:\TamNT\Workspace\9.VMAgent\cv-autonomous-new `
  --max-seconds 1200 --max-calls 8 --max-repairs 2
```

The output must be a directory that doesn’t exist yet. `--autonomous` grants permissions to the entire technical process in brief/profile and the budget. It doesn’t create approval specifications or customer submissions itself. Permissions for deployment, adding services, retrieving secrets, or increasing the budget cannot be revoked using this mechanism. This call represents a new execution grant. It cannot be used to bypass the budget of a task that is currently running.

```powershell
.\onecrew.ps1 task list
.\onecrew.ps1 task status RUN-YYYYMMDD-HHMMSS-xxxxxx
.\onecrew.ps1 task outputs RUN-YYYYMMDD-HHMMSS-xxxxxx
.\onecrew.ps1 task cancel RUN-YYYYMMDD-HHMMSS-xxxxxx
```

Read/cancel commands do not call AI. `cancel_requested` is a request only; wait for `status=cancelled` to confirm that the controller has stopped the subprocess. There is no pause/resume/reorder in this slice. When the controller dies, the status is shown `interrupted`, not rerunning itself or indicating that all resources have been stopped; see PID/resource record before restoring.

<a id="model-và-giới-hạn"></a>

## Models and Limitations

| Task | Policy local-v1 |
|---|---|
| Create brief/plan It has a schema. | gpt-6-luna, medium |
| Ordinary Frontends | gpt-6.1-sol, medium |
| Backend issues, reviews, repairs, or high risks | gpt-6.1-sol, high |

The conductor evaluates risk/dependency according to the schema. The code sets the minimum level of requirements per type of task. This is a task-based routing method. There are no benchmarks to prove its cost-effectiveness. The requested model is also not specified. It’s assumed that CLI returns a model-resolved ID, but this isn’t actually the case.

The deadline and the number of participants calls/repairs Let the controller hold it; change it. role/model Not reset. Maximum context. 80,000 The character before the dispatch is an artifact, with a maximum size of 400. KBEach default model has a maximum of 240 seconds. `--step-seconds` It allows for a pre-scheduling of the run time ranging from 1 to 600 seconds. The overall deadline is not exceeded. The model is not called. counter/status/test. Use of events together CLI The newspaper; there’s a lack of proper usage or proper formatting of the information provided. It doesn’t even mention that it’s free of charge. USD Unknown; the timeout does not ensure that the provider stops charging fees immediately.

The model only accepts snapshots and returns JSON files. shell/apps/plugins/hooks/multi-agent is disabled. Codex operates in read-only mode. The host checks the schema, ownership, path, and size of the files before writing them to disk. Workers are not allowed to return package/gate/policy/state values. They do not commit or dispatch tasks directly.

<a id="gate-sửa-và-bàn-giao"></a>

## Repair and delivery of the gate

The host holds API and contract/profile, as well as a gate outside the product’s workspace. It also stores the hash values from the initial run. After each iteration, ZIP and the manifest are saved. Gate HTTP is used to run the actual server. session/origin/challenge/permit is used to check the status. Replay is performed simultaneously, along with the payload, file/rate limit, lock mode, and source/data is not made public.

Red gate is sent with the same error to repair worker. Green gate calls semantic reviewer. Only finding blocking that mounts valid AC and evidence blocks; requests outside the scope are backloged. Same error and artifact that does not progress or budget is stopped, not replaced AC/test.. Each fix is stale evidence; before/after review and delivery check manifest.

Only when gate and review are reached, new host git-init/stage creates `delivery.json`. Status `ready_for_review` separates from `verification=passed` and `acceptance=pending_user_review`. No deployment and no self-opening of web servers after gate. The way to run is in README created by the worker.

<a id="sandbox-và-giới-hạn-thực"></a>

## Sandboxes and real limits

Windows uses `codex sandbox -P :workspace`: OS write-blocking off-workspace. Node permission flags add read/write limits and child process bans. Preflight uses sentinel off-workspace to keep sentinel permissions and verification unchanged; does not run if probe fails. Server's env removes common variables named token/secret/password/API-key; this is not a complete secret detector.

Native adapters are not environments for malicious intentional code: Nodes describe permission model as an unintended-attack layer, not a security boundary against malicious code; Windows sandboxes need baseline root reading. Do not include real-time operational/secret data in this test. Refer to [Node permissions](https://nodejs.org/api/permissions.html) and [Codex permissions](https://learn.chatgpt.com/docs/permissions).

Docker adapter uses official image Node, pin image ID, non-root, read-only root/source, tmpfs data, cap-drop, no mount socket or secrets and internal network. No live Docker verification on this machine because Engine cannot connect; do not manually configure/reset Docker.

There are still several issues that need to be addressed: automatic recovery after crashes, proper handling of resources when multiple people are working on the same task. repo/backendsMulti-user control rights, Docker live testing, router benchmarking, live mode. Turnstile/AV/edge And the effectiveness of the agent-bot is also important. It cannot be said that the entire roadmap is functioning at 100%.

<a id="kết-quả-kiểm-chứng-hiện-tại"></a>

## Current verification results

The controller has passed 51 tests. No products were created during the live testing phase: The conductor works fine, but the backend fails to return artifacts within 240/600 seconds. Another attempt encountered a problem with the Windows file encryption. This issue has been resolved, and a regression test has been added. No new apps were delivered, and no successes were achieved during the live testing phase gate/review. See [There is still a lack of evidence and examples regarding usage.](autonomous-coverage.md). The checkpoint/delivery issues described above are behaviors that have been tested using fixtures, not statements indicating that the live testing phase was successful.
