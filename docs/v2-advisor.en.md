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

## Goal-based gaps (plan reviewer, dev44)
The same `plan advise` call also asks for at most 8 `gaps` judged against the pinned goal, each `{angle, what, why, suggestion}` (angles `missing_work`, `real_trial`, `test_environment`, `interaction`, `other`; the first four are hints, not rules; texts cut at 300 characters; an unknown angle becomes `other`). The reviewer also gets the preconditions, acceptance steps, roles, the check kind of each milestone and up to 20 open contracts of the same repository (every worktree; other repositories are not sent; at most 20 files each; `open_contracts_dropped` counts the rest). Those and the contract are data, not orders.
- `plan.advised` and the receipt always carry `gaps` (`null` when the answer had none). A gaps part that is not a list, or an entry missing a non-empty `angle`, `what`, `why` or `suggestion`, makes the whole advice `invalid_response`. Gaps never block approval: the gate (`step0`) is unchanged. Events recorded before this change have no `gaps` and render exactly as before.
- The approval card has one line `Người soát kế hoạch <provider> <model>` with at most 3 gaps (100 characters each) and "và N chỗ thiếu nữa", plus "chưa soát khác hãng" when the review is not usable or not cross-vendor. `plan show` prints all the gaps and the independence; `plan present` shows the same block.
- Limit: the reviewer has no tools to read code, so it can be vague. Try it with `scripts/thu-soatkh.ps1`.

## Default reviewer and the review rounds
The default `plan advise` reviewer: when the contract does not pin an advisor, there is no `--provider`/`--model`/`--auth` flag, and the revision author (`author` or `content_author`) is Claude, it is Kiro gpt-5.6-sol (`kiro` / `gpt-5.6-sol`). A non-Claude author keeps the old claude default. A pin and the flags work as before. If Kiro fails (not installed, out of quota, timeout, error) the review is inconclusive, provider `kiro`, and the reason names Kiro and how to pin another reviewer or run with `--provider`/`--model`. It never falls through to Claude on its own.

Review turns count revisions that have usable advice. At most 2 revise rounds means 3 review turns; a 4th turn is not blocked, and the card says "quá 2 vòng sửa". The approval card shows "lượt soát k/3", "lead: đã sửa", "lead không sửa: <lý do>", "lead chưa trả lời". `onecrew plan respond <name> --file <json> --author <model>` with `{"responses": [{"gap": n, "action": "fixed"|"declined", "reason": "..."}]}` (`gap` from 1, `reason` 1-300 characters) records the lead's answer to each gap (event `plan.gaps_answered`, indicator only).
