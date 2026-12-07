<a id="kiểm-thử-chức-năng-trong-container"></a>

# Running functional tests in a container

The profile also includes `container_test` to run tests on the correct snapshots of the candidates. The test entries must belong to `context`, but not to `owned`. The worker should only modify the product code; it should not modify the commands, images, expected checks, or test entries. The test/dependency support should also be limited to read-only contexts.

For example, using a check to replace the image with ID, which is actually available on Docker Desktop.

```json
{
  "id": "functional",
  "acceptance": ["AC-01"],
  "kind": "container_test",
  "path": "tests/acceptance.py",
  "expected": {
    "image": "sha256:<64 hex characters of installed image ID>",
    "argv": ["/usr/local/bin/python", "-B", "/work/tests/acceptance.py"],
    "timeout_seconds": 60
  }
}
```

Testing self-importing/ calling applications within `/work` And return a different exit code than 0 when there is a failure. It can be used as a test. HTTP It involves starting both the server and the client within the same container. The dependencies are already included in the image. OneCrew No pull/build/install Or, it can be set to automatically connect to the network. The image is trusted by the operator, and persistent volumes are not declared. The profile is checked for errors before enabling it, so that unnecessary processing is avoided. Docker/image There is a shortage.

The runtime pins Docker Desktop’s Linux Engine transport to a local named pipe on Windows. The container runs offline as UID 65534 with a read-only root filesystem and snapshot mount. It drops Linux capabilities, prevents privilege gains, limits CPU, RAM, PIDs and logs, and uses an ephemeral tmpfs for `/tmp`. The original source, ledger, credentials and Docker socket are never mounted. [Docker container runtime](https://docs.docker.com/engine/containers/run/).

The Gate checks the exit state of the container and releases resources before saving the receipt. The receipt includes a snapshot, hash check, image ID, engine version, exit code, and logs related to the process. Gate also runs on the Git candidate before creating a review branch. The error engine/timeout/cleanup has not been resolved yet, so the workflow is blocked. The AI repair process is not triggered automatically. Resume only allows the Gate process to run again on the candidate that has been saved. Only those tests that fail can go through the repair process.

The resource name is saved before creation. Restart the gateway to clean up the old container before rerunning it. There are no external side effects, as the container has no network connectivity and only uses tmpfs for storage. If the controller completely fails, the container may still continue to run until controller/gate is restarted. This isn’t a guarantee that cleanup will occur after reboot/host fails. Docker Engine needs to be running in order to ensure proper cleanup. This mechanism isn’t considered a sandbox against any malicious vulnerabilities kernel/image.

On day 09/10/2026: After the user started Docker Desktop, the Engine 28.3.2 and the main Python image were officially tested. The image ID, logs, snapshots, and costs are stored in [functional-evidence.json](functional-evidence.json). Two functions were tested: handling individual orders (5 test methods, Kiro), and inputting CSV (4 test methods, Codex regression). Boundary checks were not performed in mount/rootfs. There were no Docker socket/host canaries in the environment, and no external network connections were established. This is a test of the current configuration settings. It does not cover all possible types of kernel escapes.

First Docker logging driver failure; core classified wrong and required one repair per task. Added `compress=false` and distinguished startup error from test failure. Rechecked order failed without calling new model. CSV detected true Unicode digit error, original task still blocked at 3 calls; a separate regression referenced the old task, plan provided by operator, using 1 Codex call to fix. Total of three trials: 7 managed calls, including full failed turns; no counter reset or cost hiding. Two results reached acceptance=pending. Source/index remained the same, all attempts settled, no gate containers.

After completing the infrastructure modifications, use `work recheck TASK-... --revision <snapshot>` to re-evaluate the completed candidates. The command only performs the necessary steps, without calling AI or attempting self-repair, even in case of test failures. Keep budget/deadline set, and return any previous acceptances to the pending state. Also, request a revision for the current state. The gates still need to have their deadlines remain valid. After all modifications are completed, add recheck/card: 173 tests that are successful within 71.702 seconds.
