<a id="recipe-native_change-cho-nodetypescript-toolchain-node"></a>

# The native_change recipe for Node and TypeScript

Date 10/10/2026 (SOL-22fcd61f, entry self-approved via user overnight authority; see `vm-agent/bao-cao/onecrew-approvals-2026-10-10.md`).

<a id="recipe-làm-gì"></a>

## What does the recipe do?
Recipe shares a stream `native_change` with Flutter, consisting of the steps work → verify → review → apply.
- Worker Claude reads only snapshots and returns the full file.
- Runtime builds a separate proof workspace, consisting of snapshots, candidates, and files that are locally available. Local files never enter prompt.
- The installed `node_modules` of the project is mounted by junction and removed immediately after the run.
- Runtime runs three fixed steps using `node.exe`:
  1. `tsc --noEmit -p .`
  2. `vitest run --reporter=json --no-cache <test owned + regression_tests>`
  3. `node <build_script>`

Results are only **passed** when all the following conditions are met:
- all three exit steps 0;
- Vitest reports > 0 test, 0 fail, and each test owned has at least one passed assertion;
- There is `dist/manifest.json`.
- `node_modules/.package-lock.json` remains unchanged.

When the failure is not met, feedback sends the worker a list of each assertion fail along with the first few lines of the error message.

<a id="ví-dụ-đã-chạy-thật-task-443d73868fef49f3aee0f96d398f51c6"></a>

## Example (real run: TASK-443d73868fef49f3aee0f96d398f51c6)
```json
{"toolchain":"node","source_roots":["extension","shared"],"package":"extension",
 "owned":["extension/src/content-floating/index.ts","extension/manifest.json","extension/test/panel-layout.test.ts"],
 "tests":["extension/test/panel-layout.test.ts"],
 "regression_tests":["extension/test/floating-chat-ui.test.ts","extension/test/panel-floating-shell.test.ts"],
 "extra_sources":{},"node_exe":"C:/Program Files/nodejs/node.exe","build_script":"scripts/build-demo.mjs",
 "reference":"<SOL đã duyệt>","trusted_native":true}
```
`job submit --mode change --native-change-config recipe.json --solution-id SOL-… --solution-revision … --start`

<a id="ràng-buộc"></a>

## Bound
- `owned` must be within `package` and has a tail `.ts/.tsx/.mts/.cts/.js/.mjs/.cjs/.css/.html/.json`.
- The worker must not own the following files, as these are the configurations held by the operator: `package.json`, lockfile, `.npmrc`, `tsconfig*.json`, `vite/vitest config`, and directory `dist`/`build`/`out`/`coverage`/`node_modules`.
- `tests` must be the file owned under `<package>/test/`.
- `regression_tests` read - only.
- `build_script` must not be owned.
- No `npm install`. Missing `typescript/vitest` in `node_modules`, task is blocked by environment, not opening correction loop with AI.
- Original file uses CRLF, patch keeps CRLF. Diff sends reviewer to ignore differences CRLF/LF.
- Patches that lack mandatory testing or production changes are a content type correction loop (ceiling 2), not blocking hard.

<a id="giới-hạn-công-bố"></a>

## Limits (announced)
Reliability model like recipe Flutter: this is code provided by the project and allowed by the operator, running within time limits, output and environment variables.
- This is not a sandbox OS.
- Do not block network access.
- Allow child processes, as esbuild needs.
- No proof of behavior on real browser or live system. Chrome Probe if available is sub-proof due to entry running itself.

<a id="kiểm-chứng"></a>

## Verification
- `tests/test_node_change.py` consists of 11 tests, running `node.exe` real with tsc/vitest/build simulator. Cases: pass and apply, test fail with assertion in feedback, empty test, type error, missing dist, missing dependency, `node_modules` changed, overtime and junction still removed, keep CRLF, patch missing file.
- Regression `test_native_change`, `test_native_audit`, `test_owned`, `test_native_review_context`: 72 ok.
- The real run of the script revealed three errors; each error was fixed and the task resumed:
  - feedback without assertion: `e184895`;
  - patch missing hard blocked files: `e184895`;
  - raw diff is bulged because CRLF: `6436aed`.
