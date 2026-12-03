<a id="chủ-chỉ-bấm-khi-có-quyết-định-thật"></a>

# Asking the owner to act when a decision is needed

In dev37, omitting `owner_gate` keeps the default: amendments require owner approval and completed work requires owner acceptance.

```json
"owner_gate": {"amendments": "record-minor", "acceptance": "visible"}
```

Supply both keys. Choose `record-minor` or `approve-all` for amendments and `visible` or `internal` for acceptance. Changing this policy requires owner approval. Automatic recording requires `record-minor` in both the last owner-approved revision and the proposed revision.

<a id="bản-sửa-được-ghi-sổ"></a>

## The changes are recorded in the register.

OneCrew compares the proposed amendment with the **last revision the owner approved**. Small changes accumulate across machine-recorded revisions. Eligible changes fall into three groups:

- Reword an existing review criterion while retaining its “fail if” condition.
- Add one or two reviewer repair rounds, add a review criterion, or append one reviewer milestone using an already approved provider and model.
- Append a risk or rename a reviewer milestone.

Changes to scope, authority, cost or approach need approval. Examples include changing the reviewer model, verifier command, milestone order or `stop.max_repairs_total`.

Automatic recording is unavailable for stopped, accepted or closed plans, legacy roots, engine workflows, invalid contracts, a pending amendment, or a new reviewer milestone without a previously approved reviewer.

A `plan.amend_recorded` event retains the existing grant and failure counts. In `plan show`, `approved_revision` identifies the owner’s approval and `recorded_revision` identifies the running machine-recorded revision. The owner can explicitly approve that revision.

<a id="nghiệm-thu-và-xem-gộp"></a>

## Acceptance and consolidated view

Visible work requires an owner-manual milestone and exactly one question in `presentation.acceptance_steps`. Internal work requires a reviewer milestone and excludes owner-manual milestones. Lint rejects an inconsistent declaration and warns when owner rules exist but the contract omits `owner_gate`.

```
onecrew --project <repo> --state-root <sổ> plan batch
onecrew --project <repo> --state-root <sổ> owner batch-confirm --reference "<lời của bạn>" --page-sha <sha> --human
```

Run `plan batch` to read unseen recorded amendments and eligible internal work. From your own terminal, confirm the displayed page hash. A changed page requires a fresh read. Confirmation records which revisions you saw and applies the normal acceptance checks to internal work. Refused items stay on the page. A machine-recorded revision must be seen before acceptance.
