<a id="v2-nguồn-yêu-cầu-quyết-định-và-cố-vấn-job-9"></a>

# Request sources, decisions and advice in v2 (job 9)

The v2 contract has additional OPTIONS fields (old contracts are still readable): `origin` {by, at, quote ≤500}, `decisions` [{id D1.., choice, alternative, cost}] (0–10), `items[].source` (`origin` or decision id), `presentation` (the words of two messages sent to the product owner). `plan show` in origin, decisions, the source of each item and the latest advice.

<a id="khi-nào-approve-từ-chối-mã-lý-do-có-kiểu"></a>

## When approve rejection (reason code with type)
- `origin_missing`: no `origin`. `item_without_source`: have item no `source`. `unknown_decision`: `source` pointer id not in `decisions` (always check).
- `advice_missing`: `decisions` is non-empty, OR size is M/L, but the current revision lacks a usable `plan.advised` event. Size S without decisions does not require advice.
- The first three reasons and the size rule M/L apply to contracts using any new field, and to EVERY contract when the rule file is already in state-root. Old contracts in state-root `plan rules init` are not required (keep the old test). Advisor objections are never blocked; only the lack of a valid advisor is blocked.

<a id="ba-câu-hỏi-cố-định-plan-advise----model-"></a>

## Three fixed questions (`plan advise <tên> [--model <mã model>]`)
One call `claude -p` as reviewer (no tools, empty directory, JSON). Each answer `{verdict: ok|objection, note ≤300}`; only review by rule file.
- Q1: Does the contract do more than `origin.quote` requires?
- Q2: is there a decision (or lack of a decision for an obvious default) that conflicts with a rule in the file?
- Q3: Is the order of the items/points in this hierarchy not following any rules? (For example, is it possible to release something before the test is carried out?)

Independence: same `qc_gate.independence` as reviewer, for author of revision; same model or unknown model author → reject before calling (author name must be model code, e.g. `claude-fable-5-1`). Result write `plan.advised` {revision, sha, model, independence, answers, usable, receipt}; receipt is blob containing prompt, raw output and analyzed answer. Broken answer → `inconclusive`, unusable.

<a id="file-quy-tắc"></a>

## Rule File
`examples/owner-rules.vi.md` (R1..R6 and 5 item model) → `plan rules init` copy to `<state-root>/plans/owner-rules.md` if not available (never overwrite); `plan rules show` print. Missing file: `plan advise` write advice `inconclusive` with the note "no owner-rules file", do not call model and do not count as having advice. Hook UserPromptSubmit adds a line stating the file path when it exists.
