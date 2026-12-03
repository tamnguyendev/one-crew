<a id="ghép-kết-quả-vào-nhánh-git-đích"></a>

# Integrating results into the target Git branch

```powershell
.\onecrew.ps1 --project D:\MyProject work merge TASK-... --revision <verified-output> --target refs/heads/integration-target --expected <exact-target-commit>
.\onecrew.ps1 --project D:\MyProject work outputs TASK-... --full
```

This is a local operator command that updates an unchecked local branch in any worktree. Target must exist and go from the captured Git base; expected commit must match. Do not checkout, push, run Git hooks/custom merge drivers, fix user source or index. If a preview is needed without updating the existing branch, use `work branch` to create a new review branch.

Core merges three sides at file level: Git base, verified snapshot, and current target. One side remains the same, changes to the other side; two sides with the same bytes/mode take that copy. If both fixes are different, write conflict list and stop. No line-merge, rename processing, or model calls to guess how to resolve conflict; candidate needs to be latched and verified. Outer scope file remains the same from target. Dirty bytes of snapshots are kept in source commit history; real source/index is not fixed.

Candidate is constructed using its own index; gate rereads the matched Git tree. If target changes the sealed test container entry, a new revision source/gate is required. Test fails to keep gate snapshot/evidence, not update ref. After pass, core reconciles source and expected target and CAS updates-ref; target changes at runtime without overwrite. Acknowledgment loss after update passes unknown and reconcile with exact commit, not merge blindly.

`work outputs` shows integration.conflict/integration.failed history and delivery status. Verification of the original snapshot, gate of the patch and user acceptance are different proofs; merge pass is not self-testing. This is a repo/reflection. [Commit vector](commit-vector.en.md) checks compatibility of multiple repo's own; no transaction updates refs through the repo or rebases itself.

Seven tests use real Git in temporary repo: target changed out of scope; keep dirty/index; conflict; gate failed due to contract target change; target race/checked-out rejection; lost acknowledgment not replayed; cancel block publish; source changed after authorize also block ref update. Do not call model in this cycle. External Git operations OneCrew are not task locked; checkout targets should be avoided simultaneously, CAS protects commit refs but cannot lock all other Git tools.
