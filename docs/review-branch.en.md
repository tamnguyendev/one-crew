<a id="bàn-giao-bằng-nhánh-git-để-review"></a>

# Handing off a Git branch for review

When the current output has pass checks configured:

```powershell
.\onecrew.ps1 --project D:\MyProject work branch TASK-... --revision <output-sha256> --name feature-preview
```

OneCrew create `onecrew/feature-preview` in local repo. Do not checkout, merge to current branch, push, run Git hooks or fix user working tree/index. Existing name is not overwritten. Project does not have Git HEAD yet, use `work export` instead.

To merge an existing local branch that has not checked out, use [work merge](target-integration.en.md): expected target commit, conservative three-way at file level, gate on the correct merge and CAS update ref.

Candidate has two commits: snapshot bytes of user in known scope on HEAD (specify user edits), and artifact commit created by OneCrew. Git index is temporarily off-source. Blobs are created with no-filters, do not run clean/smudge hooks; reference hooks, fsmonitor and GPG signing are disabled for these commands. Git objects that have not been ref pointed to may remain if crashed; no user data cleanup.

Before branch is published, core checks HEAD/index/working bytes in the scope using the first snapshot, creates the tree, rereads the tree itself and runs profile checks on the rereaded content. Source changes or check fails do not publish the branch. This is still the configured gate: JSON/text/syntax checks are not equivalent to functional test of the whole app.

Action broker keeps payloads including ref/commit/tree/snapshot/evidence. If a ref has been created but lost an ack, the unknown state is controlled with the correct commit instead of blind re - creation. Calling back with task/revision/name returns the old receipt; the ref moved by someone else will give stale. Do not consider the receipt as user acceptance.

Evidence IB01–IB02: real Git test confirms checkout/index/dirty bytes intact, snapshot baseline keeps user bytes, candidate content correct, ref-hook not running; stale source/existing branch/gate failure blocked; fault after update-ref reconcile. No full automatic merge/rebase or vector integration repo/parallel DAG.
