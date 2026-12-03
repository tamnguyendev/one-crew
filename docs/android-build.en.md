<a id="build-apk-debug-từ-nhánh-lịch-sử"></a>

# Building a debug APK from a historical branch

On 9 October 2026, the user requested an Android APK with the UI as it stood before two August changes, to try before deciding whether to integrate new functionality. If no library version is pinned, use the internal library at the last commit before the old UI milestone.

<a id="phạm-vi-chu-kỳ-ab01ab03"></a>

## The range of the cycle is AB01–AB03.

- AB01: The command `android build` retrieves the commit from the completed branch. It also checks that the reference numbers are correct. SHA is not accepted because the selected entry is incorrect. The Git tree is exported to a short directory `~/OneCrewBuilds/<id>/source`. checkout/index remains unchanged.
- AB02: Fixed command `flutter build apk --debug`. Time limit: 10–1800 seconds. Windows Job Manager is used to manage the process tree. log/exit is the code/threshold value. APK must be present. ZIP is valid. There are manifest/classes and SHA-256 values. Exit 0, or report that the success condition is not met. The request key does not rerun automatically. APK changes after the threshold value is rejected.
- AB03: Build the actual flutter_vimes based on the results of historical tasks. Submit APK when the artifact is verified. If there are any errors, keep the log and mark it as “Blocked”. The unit tests of the adapter are not considered as part of a successful application build.

This is an **operator adapter for the native build of reliable projects**. It does not open the shell for the model, and it’s not a filesystem sandbox. Gradle/pub can use networks, caches, and user-defined configurations. Source code doesn’t act as a security barrier for build scripts. The agent-influenced container tools of SPEC-007 still follow the same limitations. New commands aren’t called directly from the worker’s protocol. Access to build operations requires user permissions. Then, OneCrew executes the predefined recipes.

## CLI

```powershell
.\onecrew.ps1 --project <repo> android build --from-task <TASK-id> --key <build-id> --flutter-root D:\flutter --android-sdk <sdk-path> --max-seconds 1200 --dependency-policy as-of --dependency-root <authorized-parent> --allow-trusted-native-build
.\onecrew.ps1 --project <repo> android status --from-task <TASK-id> --key <build-id>
```

`as-of` selects the commit based on the first-parent history of each dependency repo's HEAD, with a committer date not later than the app commit. This is a heuristic with a boundary, not an assertion that the library used in the original build. `head` is an explicit alternative. Only block YAML path dependencies within the source parent directory are supported, with each dependency being a separate repo. With `as-of` and `--dependency-root`, Git dependencies on mobile branches are re-selected according to the local repo at the same time as the app; explicit SHA in pubspec is preserved. The lockfile is a fallback if the dependency has no local repo in scope. OneCrew finds the repo in that scope by remote identity (HTTPS/SSH equivalent), selects first-parent as-of, checks the declared version matches, then creates `pubspec_overrides.yaml` only in the build copy. Keep original dependency overrides. If no matching revision is found, stop clearly naming the package. Remaining pub dependencies are resolved by Flutter from pubspec and exported lockfile. Do not auto-upgrade versions or change sources to resolve errors.

The command `android build` runs Windows in the background. After the handshake, task/key/identity is returned. This process takes a maximum of 3 seconds (apart from the startup time of CLI). Add `--terminal` to open/reuse the agent’s viewer and build process. Use `--foreground` only when you want to wait directly. Both paths use the same “build slot” in the state-root. This applies to all entries. Separate state-roots have their own limitations, but not the limitations of the entire system.

`--queue-seconds` limits how long a build waits for a slot or input (default 1800, maximum 28800 seconds). After it gets a slot, `--max-seconds` limits the recipe to 10–1800 seconds. Waiting makes no AI calls. `android cancel --from-task TASK-id --key build-id` cancels only that build. The build guard also checks whether the source task was cancelled via `job cancel`. Cancellation returns `cancelling` until the controller confirms the stop. An interrupted Gradle build does not automatically resume. Address the cause and use a new key. Reusing the same key and configuration returns the existing state. A different configuration is refused. If the process exits unexpectedly, `status` reports `interrupted`. The notification feed reconciles the state and records the missing runner.

The build that hasn’t yet been executed will wait for the required questions to be answered. If questions arise during the build process, the guard will stop the build without silently continuing the process that depends on those questions. This is a safe way to stop the build, not something that can be done by suspend/resume Gradle. It doesn’t involve any approval or adjustment of the deadline. The runner build is a reliable recipe operator, not a worker that can be used to perform tasks.

The changes are recorded in the ledger as events (`android.build`) and `android-builds/<id>/receipt.json`. The full log is stored in `stdout.log`/`stderr.log`. When a timeout occurs, the process log is stored in `.out`/`.err`. No SDK is installed, no license agreement is signed, no release is signed, no pushing is done, and no modifications to the source code are made.

Verification: The fixture should test the exact commit export, checkout/index preservation, idempotency, artifact tampering, missing artifact/nonzero exits, moved branches, missing native authority, dependencies pin/boundary, and archive traversal/symlink.. The Live build and any modifications to the adapter must be documented separately in the proposal coverage.

<a id="kết-quả-live-ngày-09102026"></a>

## Results from the live session on day 09/10/2026

Successfully built `old-ui-apk-07`. APK is in debug mode. 263720252 bytes have been processed. Exit code: 0. SHA-256 `83bb80cd349f85d91497ff3b2f8ed709e9a4b2da1ca50bfd80696507c7c356a7`. App: `5e6a897`; Base: `ecac13a6`; Hmscore: `100a7800`. [Processing the results of each attempt](android-build-evidence.json) retains both errors and chat-related interventions. This cannot be considered a “no-support-needed” execution. Not tried on Android devices yet.
