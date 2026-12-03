<a id="bước-0-của-hợp-đồng-v2-lát-l3"></a>

# Step 0 of the v2 contract (L3)

Until Step 0 is complete, `plan approve` refuses the plan and the L1 dispatch gate stays closed. The code enforces this requirement.

<a id="hợp-đồng-có-thêm-gì"></a>

## Contract fields added in Step 0
- `size` is `S`, `M`, or `L`. An **S** plan may omit `options` and uses a short `understanding` (at most 600 characters and 3 assumptions). **M/L** plans require `options` (2–5 alternatives) and at least one assumption. Every size requires at least one entry in `preconditions`.
- `understanding`: `restated_goal`, `target {repo, ref, paths[]}`, `assumptions[{text, evidence}]`, `confidence` (high|medium|low), `unknowns[{id, question, status, closed_by, evidence}]`.
- `options` (M/L): `{recommended, reason, items[{id, summary, evidence[], strengths[], weaknesses[], unknowns[], cost, risk}]}`. The contract has no `chosen` field. Only the `plan.approved` event records the owner’s selection.
- `preconditions[]`: `{id, check, args, why}`. Supported values for `check` are `repo_exists`, `ref_resolves`, `path_exists`, `command_ok` (argv and a time limit in minutes), and `sdk_version` (argv and a regular expression).
- `milestones[].covers` lists output IDs (`O1`, `O2`, and so on, in order). If any output lacks a covering milestone, `propose` refuses the plan.

<a id="lệnh"></a>

## Commands
```
onecrew plan precheck <plan>                       # chạy tiền kiểm + kiểm đích, 0 call AI, không duyệt
onecrew plan brainstorm table <plan>               # bảng options ≤30 dòng
onecrew plan unknown close <plan> <id> --by doc|poc|owner --evidence <blob|url|file:dòng|lời của owner>
onecrew plan poc record <plan> <id> --answer ... --evidence <file> --confidence high|medium|low [--by poc|owner] [--poc-contract f.json]
onecrew plan approve <plan> --by owner --reference ... [--choose <option>]
```
`unknown close` and `poc record` record events (`unknown.closed`, `poc.answered`) **and** create a revision (“unknown <id> closed”) in the same transaction. Verdicts for the old revision become stale, as with any amendment. A PoC with `low` confidence records only the answer and leaves the unknown open. A PoC with `apply_to_project`, `local_branches`, or `push` is refused.

<a id="khi-nào-plan-approve-từ-chối-trả-tất-cả-lý-do"></a>

## When `plan approve` refuses a plan (all reasons are returned)
Refusal codes are `confidence_low`, `unknown_open`, `unknown_unrecorded` (the file says closed but the ledger has no event), `assumption_no_evidence` / `assumption_evidence_invalid`, `options_not_chosen` / `choose_unknown` / `option_no_evidence` / `option_evidence_invalid` / `choose_without_options`, `target_repo` / `target_ref` / `target_path`, and `precondition_red`. Success records `plan.step0_closed` with the closed unknowns and their evidence, the selection, and precheck receipts. Every precheck records `precondition.recorded` and a receipt blob, even if it fails. To change a selection after approval, use `plan amend` (CREQ) and approve the new revision.

<a id="sau-review-opus-gói-v2-fix-c11-c12-c13"></a>

## Follow-up to the Opus review (v2-fix C11, C12, C13)
- **Evidence for assumptions and options (C12).** `understanding.assumptions[].evidence` and **every** `options.items[].evidence[]` use the same rule as closing an unknown (`step0.evidence_kind`): a blob present in the store, a URL, or a file and line reference. Unsupported prose (“trust me”) is rejected, and the reason names the field (`understanding.assumptions[1].evidence`, `options.items[A].evidence[1]`). Prose is permitted only when the **owner** authored the revision content, as recorded by `content_author` in `plan.proposed` or `plan.amended`. Closing an unknown preserves the previous revision’s `content_author`. It does not attribute AI-written text to the owner. An AI session cannot use `--author owner|user` with `plan propose|amend`.
- Who runs commands (C11): `plan.require_owner` rejects when `CLAUDE_CODE_CHILD_SESSION` variable is present, so `plan approve|accept`, `plan unknown close --by owner`, `plan poc record --by owner`, `verdict record --by owner`, `plan enforce`, `hook mode` are rejected both when calling `python -m onecrew.v2.plan_cli` or calling Python functions. AI is still `plan unknown close --by doc|poc` and `plan poc record` (default `--by poc`, proof file is proof). Events `plan.approved`, `plan.accepted`, `unknown.closed`, `poc.answered` write `actor_env` (value `ONECREW_ACTOR`) and `ai_session`: `true` (have session variable AI), `false` (no variable and declaration process `ONECREW_ACTOR=user|owner`), `"unknown"` (no variable, no declaration: AI removed variable also looks the same so no confirmation).
- **Hook/permission** (C13): `bash_deny` has laws for `plan unknown close … --by owner`, `plan poc record … --by owner` (both `--by=owner`, `--b owner` are argparse - accepted, quote - off, down - line prefixes) and for `python -c "import onecrew.v2…; approve(…)"`; `permissions.deny` is born with `plan unknown close*owner*`, `plan poc record*owner*`.

<a id="giới-hạn-đã-biết"></a>

## Known limits
The `command_ok` precheck runs the contract command with the permissions of the person invoking `plan approve` or `precheck`. The owner inspects `plan show` before approval. Evidence validation checks that a reference points somewhere (a stored blob, URL, or `file:dòng`). The approver must still read it to determine whether it supports the claim. See `docs/v2-parking-lot.vi.md`.

<a id="bãi-đỗ-l3-phát-hiện-chưa-làm"></a>

## Open L3 issues at the time of this specification
- L2/L4: `size` is self-declared by AI; AI may declare `S` to omit `options`. The owner sees `size` in `plan show`, but there is no external rule yet (e.g., size inferred from file count/budget) or approval screen reminder.
- L2: `command_ok` and `sdk_version` run contract-specified argv with the approving or prechecking user’s permissions. The historical implementation had no command sandbox, allowlist, or pinned command hash.
- L3.1: `unknown close`/`poc record` read the latest revision and then amend; an amend between two steps is overwritten (amend only checks "identical", not the original revision).
- L3.1: An `unknown.closed` event matches the ID and evidence, without checking the question text. Changing the question after closure leaves it marked closed.
- L3.1: Evidence checks recognize a blob, URL, or file and line reference. They do not reread and compare the cited line to verify the claim.
- L3.1: A `low`-confidence PoC records `poc.answered`, but `plan show` does not yet display that answer.
- L3.1: `plan.step0_closed`, `precondition.recorded`, `unknown.closed`, and `poc.answered` are outside `plan.KINDS` and `derive`. `show` reads them separately. L5 reporting must read them too.
- L3.1: Entries in `target.paths` must already exist. New files belong in `scope.owned`. The two sections are not yet cross-checked.
- L3.1: The existing `native_change.prepare_test_environment` offline Flutter check was not reused because it only runs in a native workspace. CTS requires its own `command_ok` or `sdk_version` check, such as `flutter --version` with a regular expression.
- L3.1: On precheck timeout, only the Windows implementation terminates the process tree, using `taskkill`. Linux and macOS rely on `Popen.kill` and child processes may survive.
- L3.1: `brainstorm table` truncates text at 112 characters. Read `plan show` for the full text of long options.

<a id="plan-lint-và-amend-chỉ-đóng-băng-mốc-bị-đổi-job-11a"></a>

## `plan lint` and freezing only changed milestones during amendment (job 11a)

`onecrew plan lint --file <json> [--author <id>]` reports all formal errors that `propose` or `approve` would reject in one pass, one coded reason per line. Examples include `[text_over_limit]`, `[schema]`, `[assumption_evidence_invalid]`, `[target_path]`, `[author_not_model_id]`, `[argv_control_char]`, `[origin_missing]`, `[item_without_source]`, and `[unknown_decision]`. It exits 1 for lint errors, 0 for a clean result (`lint: clean`), and 2 for an unreadable file. It reuses `contract.validate`, `step0.evaluate(run=False)` (target, evidence, provenance, and strict mode when `owner-rules.md` or the new fields are present), and the reviewer’s `MODEL_LIKE`. Its only additional check is for control characters in each `argv` element of `command` milestones and preconditions. Approval decisions such as open unknowns, unchosen options, missing advice, or failed preconditions are outside lint. Lint opens the ledger via `ReadOnlyLedger`, which rejects writes. It does not execute preconditions, call `sync_refusals`, or create a state directory. A test compares the state before and after.

With a new revision awaiting approval, `verdict run` can still run a milestone on the approved revision if its title and verifier configuration are identical in both revisions. A changed or deleted milestone is refused by name until the owner approves the new revision. `plan show` exposes a `frozen` object ({approved_revision, pending_revision, frozen, runnable}) and a `frozen` flag on each milestone. Invariant 1 still applies: nothing runs without an approved revision or once that revision has stopped. The `command` verifier also fails closed. Exit 0 with empty stdout and stderr yields `suspicious: empty_output`, or `suspicious: fast_and_silent` if it also finishes in under two seconds. A fast command that produces output can genuinely pass, as device checks can take only 1–2 seconds. Suspicious empty output, a control character in `argv`, or a program not found (including code 127 or 9009) yields an `inconclusive` verdict, and the receipt records `suspicious: <luật>`.
