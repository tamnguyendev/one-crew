<a id="thay-đổi-yêu-cầu-mà-không-làm-lại-mọi-việc"></a>

# Change requirements without redoing everything

After discussion and finalizing changes, update the spec/profile and use `work amend`. This is a decision by the **local operator to approve a new request**, not spontaneously generated from an idea in output or comment feedback. Only modify acceptance/checks within the already-granted file set; adding files, increasing authority, changing models, or expanding repair caps requires a separate workflow.

```powershell
.\onecrew.ps1 --project D:\MyProject spec review SPEC-101 --json
.\onecrew.ps1 --project D:\MyProject work status TASK-... --json
.\onecrew.ps1 --project D:\MyProject work amend TASK-... --revision <workflow-revision> --spec-revision <reviewed-spec-revision> --profile revised-profile.json --affected B --reason "Đã chốt thay đổi hành vi của B"
.\onecrew.ps1 --project D:\MyProject work start TASK-...
```

Before amend, all workers must stop/reconcile, no pending questions, and source/index of the file worker to be modified must match the captured baseline. Scope context/owned, IDs of AC, provider/model, timeout and repair cap remain the same. Deadline/counters does not reset; if calls/time is added, explicit grant extensions must be used. The amend command does not start the new controller.

Core takes the selected tasks, adds tasks with AC/check changes, and calculates closures according to dependencies and intersecting ownership. For example A→(B,C)→D: select B will redo B/D and keep A/C. Select A will redo the graph. Affected files return to the baseline bytes, independent branch keeps the candidate done. Profile/spec is saved permanently; subsequent workers receive the new one. Test/context operator-edited reads are captured into the new baseline, and the original source is not overwritten by OneCrew.

Operators must specify tasks affected by semantic changes in prose/read-only context that the graph has not yet represented. Core deprecates dependencies from plan/AC/path declared, not promising to understand all implicit relationships in the repository. Tasks IDs and graph remain the same in this operation; add a branch or function beyond the new plan/grant.

Old output and old decisions are in history; affected are marked stale. Verification/acceptance of new candidate on pending; old accept/reorder does not apply to new revision. `task connect --json` shows `accepted_amendment`, in addition to the invariant root handoff, so that new entry sees the request in effect. Git review branch checks for new and correct profiles baseline/candidate.

Five tests check closure/overlap, B/D rerun hold A/C and budget, self-added tasks with checks, old revision rejection, source/running-writer guards, readonly-context refresh and rollback when checkpoint errors occur. No model calls for closure or review display. [Blocker by branch](branch-inbox.en.md) already has its own stream. If only corrections are made in old requirements, use [request-changes](review-corrections.en.md); pending corrections must be completed before amendments.
