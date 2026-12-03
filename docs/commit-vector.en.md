<a id="kiểm-chứng-tương-thích-giữa-nhiều-repo"></a>

# Verifying compatibility across repositories

```powershell
.\onecrew.ps1 --project D:\RepoA work vector TASK-A --revision <goal-budget-revision> --file vector-recipe.json
.\onecrew.ps1 --project D:\RepoA work outputs TASK-A --full
```

Tasks must be in the same [budget group](goal-budget.en.md), completed/verified and stop all workers. Each repo needs a verified delivery receipt from `work branch` or `work merge`; no self-declared commits without evidence.

The recipe contains `members` and `check`. Each member consists of `task_id`, `project`, `alias`, `snapshot`, `ref`, and `commit`. The list must cover all the correct groups. The alias is short and unique. The file `settings.json` of the alias `left` appears in the container at `/work/left/settings.json`. The total scope is still limited to a maximum of 200 files/16 MB according to the snapshot contract.

`check` is equivalent to container_test in terms of the workflow. It also has `acceptance: ["AC-VECTOR"]`. The test entry must be in read-only mode, and it must be sealed by the owner. For example, `left/compat.py`. The argv contains `/work/left/compat.py`, and the image is stored as SHA-256. The test code cannot be modified by the worker to pass the test automatically. The operator selects image/command when issuing the vector command. The system still operates without any network connectivity, with read-only mounting, and with resource limits imposed by the container’s settings.

The core reads each member from the named Git commit, builds a combined snapshot, runs the compatibility check, then verifies the refs again. A ref change during verification makes the result stale and prevents a passing receipt. Members can pass their individual checks and still fail the combined check.

Receipt reuse requires the same recipe and commit vector with valid task, delivery and ref bindings. Recheck mutable refs before using a recorded result. The command does not update refs or perform an atomic transaction across repositories. It checks an explicitly selected set of commits. It spends no model calls itself. Calls used to produce the member outputs remain charged to their original budget.

The recorded trials used real Git and Docker, a pinned image, read-only mounts and deterministic fixture workers. Two compatible members passed. A mismatch between worker counts 2 and 3 failed the combined check after both individual checks passed. Both containers were cleaned up. No live model ran in these trials. [Trial receipts](commit-vector-evidence.json)
