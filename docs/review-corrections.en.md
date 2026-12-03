<a id="review-từng-phần-và-yêu-cầu-sửa"></a>

# Reviewing work in stages and requesting corrections

`work review --decision feedback` takes note even when other branches are running. For specific editing, see output and current state and use `request-changes` at checkpoint stopped/reconcile workers:

```powershell
.\onecrew.ps1 --project D:\MyProject work outputs TASK-... --full
.\onecrew.ps1 --project D:\MyProject work status TASK-... --json
.\onecrew.ps1 --project D:\MyProject work request-changes TASK-... --revision <workflow-revision> --output <output-revision> --affected config --request-id review-config-1 --comment "Sửa phần config theo tiêu chí đã chốt"
.\onecrew.ps1 --project D:\MyProject work start TASK-...
```

`--revision` is the hash of the entire checkpoint. `--output` is the version that has been viewed. `--affected` is ID, which represents the tasks that have been completed as planned. These are two different hashes. The request ID and the payload that is returned as a receipt for the old version are used. The content of ID is used for the rejected requests.

It’s checked whether the bytes of the reviewed part are correct. The relevant dependency/ownership values have been calculated. Then, **one repair operation is performed in the old state**. This only involves fixing those files. The independent branches remain unchanged. The work continues according to DAG after the correction is completed. There’s no need to wait for the entire function to be completed before proceeding with the repairs. However, mutations must be performed at a safe checkpoint. No repairs should be done while a worker is still writing data. Feedback can be recorded during this waiting period.

Comment is a fixing guide in the closed requirements. It does not replace profile, gate, scope, model, calls, deadline or repair cap. If behavior/critical is changed, use [work amend](requirement-amendment.en.md); if budget is needed, use [work extend](budget-extension.en.md). Do not manually change a comment to feature permissions.

Old related output passes stale; new output must still pass the common gate before acceptance. Receipt `candidate_produced` means candidate created, not acceptance or root source fixed. schema/overshoot scope/no-progress error stops by the existing mechanism; pending correction cannot be ignored by recheck or amend. When repair cap is over, no more passes are granted.

Seven tests that check the beginning and then continue, keep sibling, crash after a model callback receipt, dedup/conflict/stale feedback, scope escape, gate failure, budget/deadline/active-writer/cancel, rollback and dependency closure. There is no live model trial for review correction; this proof is the fixture controller.
