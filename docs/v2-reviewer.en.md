<a id="v2-mốc-do-reviewer-kiểm-verifier-reviewer"></a>

# Reviewer-verified milestones in v2 (the `reviewer` verifier)

A declarative datum `verifier: {"type": "reviewer", "config": {...}}` (one verifier for each datum; two for both the command and the reviewer). Example: `examples/v2-reviewer-milestone.json`.

```json
{"provider": "claude", "model": "claude-haiku-5-5", "max_minutes": 10,
 "criteria": [{"id": "R1", "question": "Trong onecrew/v2/verdict.py, run() có gọi reviewer.check_independence trước reviewer.run không?"}]}
```

<a id="chạy-thế-nào"></a>

## How to run
`verdict run --plan P --milestone M` is called `claude -p` once only (no tools involved, no backups, empty cwd). The prompt shows the difference between the two “underlying” Git trees. The first tree is `tracked_tree` from the previous pass of that particular milestone (with the same reviewer configuration). If it doesn’t exist yet, then `plan.approved.base_tracked` is used to represent the state at the beginning of the scan. There’s no backup available using artifacts or previous commits during the scan. In such cases, `inconclusive` is generated for reasons related to the situation. The second tree represents the actual index along with any modifications to the files that are already in the index. New files that are included in the diff are marked as `git add`. This is done by taking a snapshot of the state during the scan and then extracting the differences from that snapshot. The file isn’t being tracked, but it isn’t ignored either. The git status shows `Binary files differ` as the current state, with `inconclusive` as the next state, along with a list of changes. The report from the author, the commit message, and the text in “plan” don’t appear in the prompt. Details of each rule: `docs/v2-verify-cost.vi.md`. Before calling: `qc_gate.independence`. If the author uses the same brand and model, or if the author belongs to the same brand but the model isn’t specified, then rejection occurs; no calls are made. The author takes values from `author` and `content_author` of the revision. The author’s model is `author_model` of the event, or the author’s name itself, if it’s a model number (`--author claude-sonnet-5-5`).

<a id="kết-luận"></a>

## Conclusion
- `pass` only if EVERY criterion returns `pass` with proof `{file, line, note}`; there is criterion `fail` → `fail`; the remainder `inconclusive`.
- `inconclusive` (never pass): JSON corrupt, criterion missing, strange verdict, pass/fail no file, timeout, CLI error, diff empty or over 120 KB, tree changed during review.
- `outside_criteria` is stored in the receipt. The conclusion remains unchanged. The criteria outside of the contract are not considered.

<a id="viết-criterion-trả-lời-được-bằng-filedòng"></a>

## Write criterion that can be answered with file:line
A question has a yes/no answer, pointing to the file or type of change. Schema rejects questions without `/`, file extensions, or text such as test, assert, diff, file, line, line.

| Good... | Bad |
|---|---|
| "In tests/test_x.py, does each new test assert to the result (not just run error - free)?" | Is the test good? |
| "Does the diff delete any lines from onecrew/v2/gate.py?" | "Is there a security issue?" |
| "Is there a branch in a.py that returns pass when JSON fails?" | Is the code clean? |

Tip: a criterion is an affirmation; if it says something, `fail` ("fail if seen..."); do not ask about anything outside diff (reviewer only sees diff, not repo).

<a id="giới-hạn-đã-biết"></a>

## Known limits
Reviewer only has Claude (contract to reject other provider). Receipt saves diff, prompt, original answer, token and price (blob in state-root). The root tree is an unreferenced Git object; `git gc` after a few weeks of deletion, the diff in the receipt remains.

<a id="diff-rỗng-so-với-cây-đã-duyệt-job-4"></a>

## Empty diff compared to the approved tree (job 4)

When the reviewing tree is exactly the same as the reviewing owner tree (`base_source == "first_approval"` and `base_artifact == artifact_sha`, the diff is empty), there is nothing to review and nothing to correct: verdict is `pass`, receipt writes `note: "no change since approval"`, `calls: 0`, each criterion `pass` with `evidence` empty. Verdict `pass` is not an error, so it is not included in `repairs_used`/`failures`. This is the branch DUY BEST pass without calling the model: `expected_result` treats a pass `calls: 0` as `inconclusive` without that note, if the base does not come from approval, or if the tree is different from the base. Base takes from "last commit before review" (old plan) and the empty diff is still `inconclusive`, calling nothing (as before). The non-empty diff still calls the reviewer.

<a id="cây-gốc-của-reviewer-bản-3-của-job-4"></a>

### Reviewer's root tree (version 3 of job 4)

The root tree is the one recorded in the FIRST `plan.approved` event of the plan (`base_source: "first_approval"`), or artifact of the last accept if available (`base_source: "accepted"`). Midway amendments and revisions never move the root tree, so what was done before the next revision remains in the reviewed diff. `verdict.run` selects the event (`reviewer.base_event`); without `base_artifact`, returns to the last commit before the first revision (predictions, not pass when the diff is empty). The pass branch that does not call the model only applies to `first_approval`; the `approval` source of old receipts is no longer believed.

Modify after review M2 (version 3): only `first_approval` passes when the diff is empty without calling the model. For base `accepted` or base guesses, the empty diff is still `inconclusive` and the empty diff calls the reviewer; `expected_result` recalculates this so a receipt `calls: 0` with another `base_source` cannot pass.
