<a id="chủ-chỉ-bấm-khi-có-quyết-định-thật"></a>

# Asking the owner to act when a decision is needed

From 2.5.0.dev37. If `owner_gate` is not disclosed, then it’s the same as before: all revisions need to be reviewed first, and everything must be finalized before it can be approved.

```json
"owner_gate": {"amendments": "record-minor", "acceptance": "visible"}
```

Both keys present. `amendments`: `record-minor` or `approve-all`. `acceptance`: `visible` (you see it yourself) or `internal` (internal work). Changing `owner_gate` changes authority and requires approval. Write to the ledger only when your final approved version and the new version both declare `record-minor`.

<a id="bản-sửa-được-ghi-sổ"></a>

## The changes are recorded in the register.

`plan amend` compared to the last revision, so the smaller revisions add up. Only three types:

- Sentence correction: Write the sentence again. There’s still an “if” statement in it.
- Number of checks: 1–2 more checks are needed for the checkpoints. Add one more sentence, and one more checkpoint is needed at the end (already approved with the supplier and model).
- The situation: additional risks at the end. Also, the reference point needs to be changed.

The remaining pending approval, the machine states the type: Scope, rights (including `owner_gate`), cost (budget, time, control model, more than 2 revisions, all changes `stop.max_repairs_total`), options (decisions, check commands, order of landmarks, unknown machine fields).

No records are kept: the tasks have been completed, or the processes have been finalized. The old tasks (`plan:`) are either completed or the engine is running. There are no violations of the contract. There are still some tasks that need to be reviewed before they can be finalized. The previous versions of the tasks are still waiting to be reviewed.

The log is an event `plan.amend_recorded`: running on the old approval, no approval or acceptance recorded, the checks for failures are cumulative. `plan show`: `approved_revision` is the one you approve, the one running on `recorded_revision`, `approved_by_owner` is `false`. You can still approve it as usual.

<a id="nghiệm-thu-và-xem-gộp"></a>

## Acceptance and consolidated view

`visible` requires an owner-manual marker. `presentation.acceptance_steps` corresponds to one question. `internal` doesn’t have an owner-manual marker; therefore, a reviewer marker is needed. `plan lint` Refuses to admit any errors; also provides warnings when there’s a discrepancy between the owner’s records and the actual records. `owner_gate`

```
onecrew --project <repo> --state-root <sổ> plan batch
onecrew --project <repo> --state-root <sổ> owner batch-confirm --reference "<lời của bạn>" --page-sha <sha> --human
```

`plan batch` Only reading: The records have not been reviewed yet. The internal processes have been completed. The last line is `page-sha`. The confirmation command (or `plan batch-confirm --by owner`) is entered in your terminal. The session AI was rejected. If the page has been changed, then nothing is recorded. The internal processes were verified with the correct checks as specified in `plan accept`. The rejections remain on the table.
