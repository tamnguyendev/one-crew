# OneCrew incremental runtime — SPEC-005

I have completed the execution of the script from the empty directory `cv-guard-onecrew-v4`: OneCrew. I created 10 files, performed tests, made necessary modifications to the router, reviewed the results, and committed the changes to `ad3c7481ad837445e1c66cb9ad1b67f255cdb877`. The execution of `RUN-20261008-232057-1d06d8` was successful, reaching `ready_for_review`. The client has not yet reviewed the results. I did not use the source code from any of the apps CV for this task.

Demo local: http://127.0.0.1:3201/ (A process preview must be running). SPEC-005 IA01–IA05: 5/5 Complete within the scope of the profile. CV/local/Codex. Not the entire roadmap. OneCrew, JEV Routing or anti-bot certification is not available in production.

<a id="cách-chạy"></a>

## How to Run

```powershell
$env:ONECREW_PLAYWRIGHT_MODULE = 'C:\Users\NUC\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\node_modules\playwright'
.\onecrew.ps1 task run --autonomous --brief examples\cv-autonomous-brief.vi.md --output D:\TamNT\Workspace\9.VMAgent\cv-guard-next --max-seconds 1800 --max-calls 32 --max-repairs 4 --step-seconds 120
```

The output must not yet exist. The Playwright path mentioned above refers to the runtime that is bundled with this machine. Other machines use their own Playwright modules, and the browser is already installed (`ONECREW_BROWSER_CHANNEL`). By default, it’s msedge on Windows. Preflight checks the sandbox and the browser before making model calls. The old profile is only used for comparison through `--profile cv-upload-legacy`. The new profile is incremental in nature.

The controller retains the API/response unchanged. SPEC-004 And the implementation is divided into 10 files, each with clear interfaces and dependencies. The Planner selects valid IDs/orders from the graph. It’s not allowed to add features on its own. Each worker processes only one raw text file at a time. 24KB/400 It’s not paid. JSON It also includes the backend. The host checks the syntax and stores it. ZIP/manifest Each file is considered to be incomplete. Therefore, checkpoints that are not fully completed cannot be considered as completed products.

Policy v4: planner, HTML/CSS/README To use gpt-6-luna/medium. Security modules, storage, routers, client flows… everything. repair/triage And try again. gpt-6.1-sol/medium. Independent reviewers use this method. gpt-6.1-sol/medium. This is an experimental policy. The small model does not self-verify its own code. HTTP + The browser gate and independent reviewers are still required. No optimal cost-benefit analysis has been conducted yet. JEV No permissions have been granted for dispatch yet.

Error provider/JSON/syntax only allows one retry for that unit. Files that have already been processed are not rerun. Retry and repair functions are used together with calls/deadline.. Canceling the process or running out of budget also results in runtime/contract. Tampering with the system does not trigger a retry. The usage is interrupted at an unknown point. This is a recovery process within a controller that is still running. It doesn’t involve resuming after a crash or balancing multiple machines.

Cycle 3 refuses to repair the source before the checkpoint, even if the path/ports have changed. Regression tests are performed to check for no-op operations and routing issues. task/retry. Windows DATA_DIR It’s necessary to use a filesystem path. Also, clarify the concept of the global quota and ensure that it’s done in a secure manner. APP_ORIGIN.

Gate fails → maximum of 4 files are assigned for triage. The worker fixes each file individually. Then, the entire system’s Gate process is rerun. No changes are made to the green status of the Gate. The Gate browser performs the form processing properly. Mobile devices are not overflowed. preview/edit keeps the files. The files are sent through API. The receipts match each other. There are screenshots available. The external Turnstile/AV/edge has not been verified yet.

## Coverage

Proposal: `specs/SPEC-005-incremental-autonomy.md`. Baseline `fab38d2`.

| ID | Implementation | Verification | Status |
|---|---|---|---|
| IA01 | incremental_profile.py, plan validator | DAG/ownership/dependency tests | Complete |
| IA02 | incremental.py produce/accept_file; runtime raw output support | 10 checkpoint fixture; Node syntax reject/retry; size cap; raw CLI adapter test | Complete |
| IA03 | produce bounded retry + shared Runner controls | Timeout only retries failed file, permanent failure preserves checkpoint, cancel not retried | Complete |
| IA04 | repair triage and file workers; sealed HTTP/browser gates | Targeted repair fixture + live repair-1:server.mjs; 19 gates and independent review passed | Complete |
| IA05 | Live from-empty run, preview, manifest audit | RUN-20261008-232057-1d06d8; all 10 files match model outputs; preview HTTP200 | Complete |

Full suite after controller cycle 3: 69 tests passed (57 prior +12 incremental). Browser launch preflight passed with installed Edge. Simulated lifecycle tests are not live product delivery evidence. Local delivery evidence follows; runtime commit is recorded below.

<a id="các-lượt-kiểm-chứng"></a>

## The number of verifications performed

- `RUN-20261008-225223-b59fc6`: From the empty directory `cv-guard-fresh`, 10 files were created by the workers. There were 24 model calls, and 3 rounds of editing processes. This took 467.48 seconds. The old HTTP/browser gate had 13 checks. The reviewer identified 4 errors that were mandatory. The process stopped because the repair budget was exhausted, and there was no way to deliver the results. Usage: 417,080 input / 22,380 output tokens. The 120,576 input was cached. No USD was generated.
- The check does not call the model `RUN-20261008-230504-b8c34a` to perform any new gates on the copies of the old artifacts in the regression folder. It triggers 5 red checks, corresponding to 4 findings: SSR banner, private cache, body cap, nonce quota, global anonymous quota. This is a regression fixture from the old output; it isn’t a source of the new product.
- `RUN-20261008-230744-48f5d2`: from empty directory `cv-guard-delivery`, no old code copied; budget 1,800 seconds / 32 calls / 4 repairs, 120 seconds/call. Stopped after 372.57 seconds, 21 calls / 4 repairs; 17 gate checks passed but reviewer found 2 mandatory errors (global quota not cumulative, Secure cookie depends on proxy). No delivery. Usage 303,250 input / 20,977 output, cached input 53,760. Two repairs returned old code, wasting budget; do not count as progress.

- `RUN-20261008-231956-b72c57`: Regression does not call the model. It accurately reproduces the two new findings in the failed output copies. 17 old checks still pass, while 2 new checks are red. The original data is not changed.
- `RUN-20261008-232057-1d06d8`: policy v4, new source `cv-guard-onecrew-v4`, no old artifacts copied. Same budget 1,800 seconds / 32 calls / 4 repairs, 120 seconds/call. Success after 585.21 seconds (9 minutes 45 seconds), 14 calls, 1 repair, 11 checkpoints; no provider retry. First gate 18/19 passed, oversized upload caused early connection drop. Triage auto-selected server.mjs, worker auto-fixed, second gate 19/19 passed and independent review had no findings. Controller auto-committed product `ad3c7481ad837445e1c66cb9ad1b67f255cdb877`. Successful run usage: 178,939 input / 19,959 output, cached input 31,488. Total 3 live runs SPEC-005: 59 calls, 899,269 input / 63,316 output, cached input 205,824; no unknown usage. Cached input is part of input, not added. Do not convert to USD or merge tokens of this coordination conversation; old SPEC-004 runs have separate reports. This is repair and verification cost, no benchmark savings yet.

Cycle 2 clarifies the role of the “worker” that processes the text. The “host” retains the right to write data. The `model_instructions_file` parameter is used according to [Codex configuration reference](https://learn.chatgpt.com/docs/config-file/config-reference). It remains read-only, and the tools are disabled. The sandbox is not removed to prevent errors caused by the worker’s refusal to write data. Syntax errors no longer override valid files. The test continues to use the old file/checkpoint value. The “gate” is only added after the previous round of operations is completed. The history of the “gate” is preserved.

<a id="bằng-chứng-bàn-giao"></a>

## Evidence provided for submission

In `.onecrew/runs/RUN-20261008-232057-1d06d8/`:

- `state.json`, `grant.json`, `events.jsonl`: budget/model/timing/checkpoints. 4 calls use Luna, and 10 calls use Sol. All efforts are of medium level.
- `gate-00.json`, `repair-plan-01.json`, `gate-01.json`: Failure occurs. Need to fix just one file. 19 tests have been passed. gate/runtime remains unchanged during the run.
- `review-01.json`: No findings found; external services have not been verified yet.
- `delivery.json`, `authorship-verification.json`: Hash all 10 files to ensure they match the output of the workers. The host only creates package.json/.gitignore/.gitattributes and orchestration/gates. The assistant does not modify the product files at all.
- `browser-01/ui-desktop.png`, `ui-mobile.png`, `ui-preview.png`, `ui-receipt.png`: UI is true. I have also viewed desktop/mobile. The layout isn’t overflowing.
- `preview.json`: Open with OneCrew CLI, HTTP `/api/config`. The mode is “demo”. The product will be cleaned up after the preview is completed.

The logs contain task data, so they are stored outside of Git. This report keeps the aggregated results. Source of the product: `D:\TamNT\Workspace\9.VMAgent\cv-guard-onecrew-v4`.

Limitations: Windows local preview mode. No resume after a crash occurs. Multiple repos are supported. Claude/Kiro worker or JEV semantic dispatch are available. Turnstile/domain/edge, AV/retention. The effectiveness of these benchmarks in preventing bots from being deployed/used has not been fully tested yet. The approval rights belong to the customer. `ready_for_review` does not approve tasks automatically.

<a id="xem-và-dừng-từng-phần-khi-đang-chạy"></a>

## View and pause each part while it’s running.

```powershell
.\onecrew.ps1 task list
.\onecrew.ps1 task status RUN-YYYYMMDD-HHMMSS-xxxxxx
.\onecrew.ps1 task outputs RUN-YYYYMMDD-HHMMSS-xxxxxx
.\onecrew.ps1 task cancel RUN-YYYYMMDD-HHMMSS-xxxxxx
```

`status` contains information about phase, calls, repairs, deadlines, task states, and usage. `outputs` Recovers checkpoints along with archive/hash, allowing us to examine each part of the task before the entire task is completed. These commands do not involve calling the model. Checkpoints are just the parts that have been created; they do not mean that gate/reviewer has been verified. `cancel` Halts the process tree, but does not delete artifacts or history. This version does not support resuming operations after a crash.

<a id="xem-sản-phẩm-được-bàn-giao"></a>

## View the products that have been delivered.

```powershell
.\onecrew.ps1 task preview RUN-YYYYMMDD-HHMMSS-xxxxxx --demo --port 3201
```

The preview does not call the model. It only receives `ready_for_review` and the manifest, along with the correct hash value. It runs the Windows sandbox on a loopback interface. This is a demo with fake data. The actual preview data is stored in `.data-preview`. This does not change the source data that has been approved. The process is stopped using Ctrl+C. If the manifest changes, the program refuses to open it, asking for a re-verification.

<a id="commit-của-chu-kỳ"></a>

## The commitments of the cycle

- OneCrew Implementation and coverage IA01–IA05: `bf2e673cad3116fcd89891decc819363153a2f3c` – 69 tests passed. Live runs and preview evidence are shown above.
- Product source committed by OneCrew: `ad3c7481ad837445e1c66cb9ad1b67f255cdb877` in repo `cv-guard-onecrew-v4`.
- I have rechecked all of SPEC-005: IA01–IA05. All restrictions related to areas outside of the scope of control have been clearly indicated. I did not change runtime/gate during the live run. Any changes to the user’s documentation are kept outside of the commit process; no pushing was done.
