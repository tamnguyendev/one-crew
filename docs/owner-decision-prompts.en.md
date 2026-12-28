<a id="chủ-chỉ-bấm-khi-có-quyết-định-thật"></a>

# Asking the owner to act when a decision is needed

Since dev49, `plan propose` and `plan amend` add `record-minor` amendments and `visible` acceptance to a contract that omits `owner_gate`, when it has an owner-manual milestone, exactly one question and no `auto` block. To be asked about every change, write `approve-all`. Otherwise omitting `owner_gate` keeps the old default: amendments require owner approval and completed work requires owner acceptance.

```json
"owner_gate": {"amendments": "record-minor", "acceptance": "visible"}
```

Supply both keys. Choose `record-minor`, `record-same-goal` or `approve-all` for amendments and `visible` or `internal` for acceptance. Changing this policy requires owner approval. Automatic recording requires `record-minor` or `record-same-goal` in both the last owner-approved revision and the proposed revision.

<a id="bản-sửa-được-ghi-sổ"></a>

## Changes recorded without asking you

Since dev48. OneCrew compares the proposed amendment with the **last revision the owner approved**, so small steps add up.

The owner is asked when the change touches: the words of the goal or of the owner's quote; a result or item reworded or removed; a removed decision, option or review question; a changed or removed "not doing" line; what the owner sees or does when trying; more rights or money; a hook, key, settings or similar file added to the scope; a new AI service; the release version; a removed or visibly narrowed check; writer and reviewer no longer shown to be from different companies; a role added, removed or changed beyond its model or tool; a review moved to a seat not approved for reviewing or to a model not shown to be as strong (by the tier word in its name); or limits past the margin: time and plan-wide limits at most twice the approved ones, a milestone at most 2 more repair rounds.

Recorded at once: less money or time, lower stop limits, up to 2 more repair rounds on a review milestone, a number inside a range the contract declared in `adjust`, a return to exactly the approved contract, and a swap to an approved reviewing model after the machine recorded the reviewer's usage limit.

Everything else waits for an exchange: `onecrew plan exchange <plan>` asks an advisor from another company than the lead and the writers; the lead answers open points with `--answers <file>`. Agreement within 3 advisor turns records the revision; otherwise the owner decides. After 5 revisions recorded this way the owner is asked.

A change of roles alone sent with `--role-review` keeps the earlier role-review rule: a model of another company must agree, at most 2 such records per plan.

`record-same-goal` additionally refuses to run a check whose file outside the project changed since the approved or recorded revision.

A recorded revision is a `plan.amend_recorded` event, never an approval. `onecrew plan present <plan>` shows what changed. The owner goes back with `onecrew owner revert-record <plan> --reference "<reason>"`; code already written is not undone. No recording on stopped, accepted or closed plans, legacy roots, engine workflows or invalid contracts.

<a id="nghiệm-thu-và-xem-gộp"></a>

## Acceptance and consolidated view

Visible work requires an owner-manual milestone and exactly one question in `presentation.acceptance_steps`. Internal work requires a reviewer milestone and excludes owner-manual milestones. Lint rejects an inconsistent declaration and warns when owner rules exist but the contract omits `owner_gate`.

```
onecrew --project <repo> --state-root <sổ> plan batch
onecrew --project <repo> --state-root <sổ> owner batch-confirm --reference "<lời của bạn>" --page-sha <sha> --human
```

Run `plan batch` to read unseen recorded amendments and eligible internal work. From your own terminal, confirm the displayed page hash. A changed page requires a fresh read. Confirmation records which revisions you saw and applies the normal acceptance checks to internal work. Refused items stay on the page. A machine-recorded revision must be seen before acceptance.
