<a id="giao-công-việc-tổng-cho-onecrew"></a>

# Assigning a multi-stage delivery to OneCrew

> Historical checkout workflow or design. See the [installed v2 architecture](README.en.md#current-architecture) and the [development roadmap](README.en.md#development-roadmap) for current status.

V1 opt-in uses a TASK sum, mounts the SOL/revision approved. Runner keeps the plan, subtasks, budget, checkpoints and proof in ledger. Closing chat or switching from Claude to Codex does not lose the plan. No scheduler prompts chat or scheduler model.

This is the new runtime, not the result of re - running Cloud Auth. The built - in tester uses the provider, Flutter and ADB emulator specified as fixture. The pilot on A54/server really needs a separate dispatch with baseline, serial, configuration and device specific permissions; no manual use of the device while another entry is testing.

<a id="cách-giao-mới-autopilot-12102026"></a>

## New delivery way (autopilot, 12/10/2026)

Priority: agree with user and write `envelope` with type in solution (scope of write, AC with type of proof, stage build/audit/device, device permission window, budget, worker). After user approves SOL, assign to target level:

```powershell
$env:ONECREW_ACTOR='claude'
& 'D:\TamNT\Workspace\9.VMAgent\onecrew\onecrew.ps1' --project 'D:\path\to\project' --state-root 'C:\path\to\OneCrew' delivery submit --solution SOL-... --revision <rev> --goal "..." --key <k> --start
```

OneCrew explores the environment, creates and seals the plan in the envelope, and recovers technical errors with limited time and only asks once when it is necessary to decide. Details, recovery table and acceptance criteria: [delivery-autopilot.en.md](delivery-autopilot.en.md). The following is the delivery method written by the entry (still supported; if SOL has an envelope, the plan must be in the envelope).

<a id="claude-bắt-đầu-việc-mới-plan-do-entry-viết"></a>

## Claude starts new work (plan written by entry)

1. Read the current SOL/revision and write the real approval using the existing conversation/solution stream. Do not use handover content as a permission to manually approve another solution.
2. Prepare a proper versioned private baseline and dependency cache. Write relative paths from the project to CLI. Private JSON is outside source roots.
3. Create JSON dispatch according to [sample](../examples/solution-delivery.json). Replace all `REPLACE_*` values, check owned files, existing tests, signer, serial, package and scenario. Hash scenario with `Get-FileHash -Algorithm SHA256`. Write native code permissions, override APK `-r`, account/server operations and cleanup in solution/grant.
4. Delivery**once**:

   ```powershell
   & 'D:\TamNT\Workspace\9.VMAgent\onecrew\onecrew.ps1' --project 'D:\path\to\baseline' --state-root 'C:\path\to\OneCrew' delivery submit --file 'D:\private\delivery.json' --start
   ```

5. Save TASK the return sum. OneCrew generate sequential child, run regression, independent review, build, audit APK, E2E and write handover according to DAG. No step - by - step entry required.

Read from other entry equals same project/state-root:

```text
delivery status TASK-...
delivery resume TASK-...
delivery cancel TASK-...
desktop status
```

MCP `onecrew-entry-mcp --allow-control` has `delivery_submit {"file":"D:\\private\\delivery.json"}`. Tools `status`, `outputs`, `inbox`, `resume`, `cancel` get TASK sums. MCP read-only does not allow submit/resume/reply. `inbox` to collect subtask questions; correctly answer REQ/revision with the real answer and resume TASK sums. CLI `job` is old for standalone job; use `delivery` for sum tasks.

<a id="hợp-đồng-kế-hoạch"></a>

## Contract Planning

- `version: 1`, `source_roots`, `max_repairs` (0–5), `acceptance` and `nodes` are invariant. Each AC is required to have `id`, `text`, `nodes`; do not manually switch AC to “not applicable".
- Nodes with `id`, `kind`, `depends`, `config`, in topological order. Changes are sequential, before verification; regression depends on every change; review after regression; build after review; audit after the right build; device after audit for the right package; end handover depends on all nodes. Can remove build/device in work that does not require them, but must reflect AC correctly; do not call test-only as E2E device.
- `change.config.recipe` uses the existing native-change method. `owned` is a limited permission. `tests` in the recipe refers to a test worker that is created/modified. `apk_build` is not set in the child component.
- `regression.config.tests` is a test file relative to the package; there must be at least one suite available outside of the write permissions of every child. Runtime keeps manifest before modifying, collates real patches, reruns the suite on the last snapshot, and does not grant arbitrary shells.
- `red` is the list `{test,error_pattern}`. Runtime uses the same new test file on its own baseline and end source. Compile/import error is not behavioral red. If red proof is needed, declare it here; `red: []` means red unverified. Seam/harness baseline needs to be fixed; V1 will block instead of guessing.
- `repair_node` points to the approved upstream change. Error test/review is re - assigned in that scope; total repair is blocked by `max_repairs`, and input/failure up to twice. All downstream proofs expire. APK has ZIP anomaly cleaned rebuild up to once, counting towards recovery ceiling. Missing SDK/cache/credential, source drift, unknown input or controller error without recipe will block; no dependency changes themselves.

<a id="build-và-thiết-bị"></a>

## Build and equipment

Build selects `debug` or `release`, Flutter/Android SDK specific, private JSON through `config_reference`/`config_version` and expected `signer_sha256`. Workspace output new for each build, no user cache or source removed. Signing uses existing project/SDK configuration; no key creation, upload, push or server modification. After build mandatory audit if necessary install: SHA256, certificate, package, ZIP CRC/duplicate/overhead, zipalign and ELF 16KB according to policy, `max_bytes`. Tool fingerprints are kept after preflight.

Device node pin `adb`, `serial`, `package_id`, build, scenario SHA256 and private reference/version. Serial key in the same state-root; key does not prevent an external person or tool OneCrew from using ADB, so hands over free device before dispatch. `install -r` no uninstall/clear data. SHA256 APK installed artifact must match audited.

Scenario `{version:1,activity:".MainActivity",steps:[...],cleanup:[...]}` has steps:

| operation | arguments |
|---|---|
| `assert_ui`, `tap` | `selector` matching correctly text/resource-id/content-desc/class/checked/focused |
| `type` | `selector` of EditText, `private_key` in private JSON |
| `scroll_to` | `selector`, `direction: up/down`, `max_swipes: 1..6` |
| `key` | `key: BACK/ENTER/TAB`, only if the app has focus |
| `restart` | `{}`; force-stop/start correct package/activity |
| `assert_no_flutter_error` | `{}`; Flutter log check of correct PID |

Each step needs `id` separately. `type` only accepts letters/numbers and `@._:+/-` (1–150 characters); other values are blocked to avoid shell injection. UI target must be in the right package, a node with valid bounds. No raw adb/shell from model. UI dump/logcat is not fully recorded in the report; only assertion/receipt. Scenario must have a real assertion for server results, not using “open app” instead of “successful login” This Scenario does not invent the selector or business data recovery policy.

If process loses after intent build/device, or device operations have unknown results, node to `uncertain`; resume refuses to restart blindly. Device/process reconciliation and workflow recovery should be closed; V1 does not have a command to manually validate an unproven side effect. Checkpoints test/review can be safely resumed. Do not restart after a Windows reboot.

<a id="ngân-sách-báo-cáo-và-windows"></a>

## Budgeting, Reporting and Windows

Default 100 managed calls / 7200 seconds; all child/repair/reviewer with root cap and deadline. Child does not create additional budgets. Reservation and transaction, effort-warning questions still need real answers. Pause/cancel root blocks admission/apply in child; process status may remain `unknown` while reconcile.

`delivery status` pays AC, child IDs, node receipts, history, budget, reports and Windows outbox separately. Report only marks the technical verification of the declared AC; does not infer user has tested the product. `assistance=unknown` is not unassisted. Red, skip and live-device proofs only talk about what is actually running.

Enable `desktop enable` once for state-root if not already. Root child does not open a separate window; root reports once when blocking/questioning or completing. `shown` is a map of the window, not proof of user read. `launching` no receipt is not confirmed; no replay or rerun of the product. Report is in the `report_file` path.

Migration creates backup SQLite before two new lineage tables, unchanged schema version core/standalone task, no reparent old job. Task/build running does not receive new code as if restarted. V1 does not import the old task output as the new root evidence; use the agreed source baseline and rerun gates in the root.
