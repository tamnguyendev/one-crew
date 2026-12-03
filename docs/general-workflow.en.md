<a id="chạy-công-việc-theo-spec-và-review-từng-phần"></a>

# Running work from a specification and reviewing it in stages

There are already Windows/Codex/Kiro: specifications saved. The details of the constraints, plans, files, artifacts, snapshots, gates, and output are all ready for review. There are also two JSON items in [general-workflow-evidence.json](general-workflow-evidence.json). We’re testing the behavior of individual orders and inserting CSV into the container in [functional-evidence.json](functional-evidence.json). The evidence provided is specific to certain situations; it doesn’t guarantee that all applications will work properly.

<a id="giao-việc"></a>

## Assign tasks

Create specifications according to the template CLI that exists in the target project. The profile represents the contract of the operator: `context` lists the files that are read; `owned` represents the subset of files that are modified; `acceptance` represents the criteria; `checks` represents the checks performed by the host. `model`, timeout, and the number of repairs to be performed are set before the process starts. Files that do not exist are declared in context/owned.. Workers are not allowed to add files outside of the list or to change the checks themselves.

For example, [profile](../examples/workflow-profile.json) and [grant](../examples/workflow-grant.json) are used for creating the routing file JSON. Please modify the contents to match the specifications before submitting it. Do not use the template profile to test another feature.

```powershell
# Put --project and --state-root before the command group. The state must be located outside of the project.
.\onecrew.ps1 --project D:\MyProject spec review SPEC-101 --json
.\onecrew.ps1 --project D:\MyProject task submit --spec SPEC-101 --revision <spec-sha256> --request-id routing-v1 --grant .\examples\workflow-grant.json
.\onecrew.ps1 --project D:\MyProject work enable TASK-... --revision <task-sha256> --profile .\examples\workflow-profile.json
.\onecrew.ps1 --project D:\MyProject work run TASK-...
```

Take `task-sha256` from submit/status. This is different from the hash of spec. `enable` is a local operator that has the authority to execute the profile based on `artifact.generate`. It doesn’t automatically elevate the response to the level of an executable command. Currently, the entry CLI uses the account OS for local operations. It isn’t yet verified by multiple users.

`run` Runs in the terminal until it finishes. The blocker or limit that was set is respected. `--steps 1` Stops at the next checkpoint, making it convenient for review. To be independent of terminal/chat, use [Work starts – The controller runs in the background.](background-runner.en.md). Each worker is still managed by the native Windows supervisor. The Windows service does not restart after a reboot.

<a id="xem-review-và-điều-chỉnh"></a>

## View, review, and make adjustments

`work status` shows the current status: progress, calls, deadlines, whether something is ready, any issues, and the revisions that need to be addressed. `work outputs` shows each card with summary/revision/gate/review information. Add `--full` to view diff/evidence or `--json` for the connector. No model is called to summarize the information.

```powershell
.\onecrew.ps1 --project D:\MyProject work status TASK-...
.\onecrew.ps1 --project D:\MyProject work outputs TASK-...
.\onecrew.ps1 --project D:\MyProject work review TASK-... --revision <output-sha256> --decision feedback --comment "Phần A cần đổi nhãn."
.\onecrew.ps1 --project D:\MyProject work pause TASK-...
.\onecrew.ps1 --project D:\MyProject work resume TASK-...
.\onecrew.ps1 --project D:\MyProject work run TASK-...
.\onecrew.ps1 --project D:\MyProject work reorder TASK-... --revision <plan-sha256> --order task-b task-a
.\onecrew.ps1 --project D:\MyProject work review TASK-... --revision <latest-verified-output-sha256> --decision accept --comment "Đã review các checks được cấu hình."
.\onecrew.ps1 --project D:\MyProject work export TASK-... --revision <output-sha256> --to D:\Review\new-directory
```

The output card contains summaries, differences, snapshots, verifications, acceptances, and backlogs. Feedback related to revisions is recorded even when the controller is processing other tasks. To request corrections, use [work request-changes](review-corrections.en.md) at the checkpoint: the core maintains scope/caps and incorporates the feedback into a repair process with a limit on the number of repairs that can be performed at once. Acceptances only apply to snapshots that have passed the necessary checks. Export creates new directories; no overwriting of the source repository occurs. `reorder` requires that all ID tasks are completed before proceeding. Tasks that are dependent on other tasks are given priority. The core still waits for the completion of these dependencies.

It pauses the running worker and retains the published snapshot. calls/deadline. Resume involves an explicit retry process with certain limitations: it’s necessary to know which previous attempts were stopped. The result of JSON is not complete yet. In cases where the launch fails due to issues with identity, the reservation remains intact. It’s necessary to reconcile these issues before having a new worker available. In cases of crashes after receipt has been logged, the runtime reads the old output instead of calling the model again.

<a id="phạm-vi-gate-và-giới-hạn"></a>

## The scope and limitations of the gate

[container_test](container-gates.en.md) has been added to the functional tests based on the snapshot. There is live Docker evidence for this. `work recheck TASK-... --revision <snapshot>` Only those candidates that have met the implementation requirements were tested. The model repair process was not invoked. Infrastructure-related errors were not considered as code errors, so no tokens were burned.

Gate v1: `json_equal`, `text_equal`, `text_contains`, `python_syntax`, `absent`. All AC must have checks; strict data type, `true` different `1`. Syntax/text checks do not prove the program is running correctly. `completed` means pipeline is complete and pass checks are configured; acceptance remains `pending`. No arbitrary test commands provided by AI on host.

The planner uses the enum schema to handle AC/path. correctly, while JSON/schema is handled incorrectly. The repair process doesn’t progress, or it fails repeatedly. Out-of-scope outputs are rejected. The execution configuration and root budget aren’t reset by enable/retry. The deadline is calculated from the submission time, including the waiting time. `max_calls` limits the number of CLI invocations. Not all internal requests from the provider are processed. The usage comes from events CLI. There isn’t yet a routing mechanism based on quota subscriptions.

Adapter pin Codex CLI 0.160.0 On Windows, set it to read-only and disable it. shell/apps/plugins/hooks/multi-agent. CLI Running in the directory IO Specifically, the context is sent via stdin. The worker simply processes it. JSONThe core code is the only part that applies bytes to the snapshot. No other parts do this. ledger/control Choose the right model. Other versions need to be tested before being enabled. Do not use the full-access mode by default.

Kiro worker/handoff has been added as the backend controller. The Git branch review/target has been merged. The inbox branch has been updated according to the reviews. See the instructions in README. DAG consists of two independent branches that are connected via parallel=true. The budget group and commit-vector mechanism have been fixed to support tasks in multiple repos. The Quota Codex is now read-only, and optional account reservations are also available. There’s still a lack of Claude live functionality (waiting for login). Entries are verified, and there’s a dynamic cross-repo scheduler. Automatic routing/fallback and eight-hour soak periods are also implemented. The current trial versions aren’t used to mark all P1–P4 tasks as completed.
