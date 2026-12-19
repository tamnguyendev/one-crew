# The optional `release` block

The `release` block is optional on a v2 contract. A contract with no release block, whose title does not start with `REL` and a digit, keeps today's lint output and today's plan-advise prompt, byte for byte.

`onecrew/v2/release.py` normalizes the block. `contract.validate` keeps it under the key `release`.

## Fields

- `version`: the release version.
- `previous_tag` (optional): the previous release tag.
- `works`: at most 20 works. Each work has:
  - `plan`: the plan name. `plan-ns:<name>` is read as `<name>`.
  - `project` (optional): required when the same plan name exists in two worktrees.
  - `commit` and `tree`: 40 or 64 hex characters.
  - `need`: `accepted` or `passed`.
  - `milestones`: when `need` is `passed`, the milestones that must have passed.
  - `trials` (optional): trial codes.
  - `no_trial_because` (optional): why there is no trial.
- `trial_milestone` (optional): a milestone id of this contract.
- `known_limits` (optional): a list of `{"trial", "text"}`. A later slice reads this; this slice does not.

Example:

    {
      "version": "2.5.0",
      "works": [
        {
          "plan": "foundation",
          "commit": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
          "tree": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
          "need": "accepted",
          "trials": ["T1"]
        }
      ],
      "trial_milestone": "M-pkg"
    }

## `onecrew release check`

`onecrew release check <plan> [--ref <commit>] [--json]` is read-only.

It reads the release block of the latest revision the owner approved. An unapproved amendment is ignored.

For each work, either the work is `accepted` on the pinned tree, or the listed milestones have `passed` on the pinned tree at that work's latest approved revision. The commit has the pinned tree and is an ancestor of `--ref`.

The command searches every project of the same ledger. A name that exists in two projects is `ambiguous` until the work names its `project`.

It writes nothing. Exit 0 only when every work passes. Text output is one line per work, for the owner. `--json` adds one JSON line at the end, for a checker.

## Three lint reminders

Warnings only. The `plan lint` exit code does not change, and nothing is added to the refusal reasons.

- `release_trial_missing`: the contract has a release block and either has no `trial_milestone`, or the milestone it names is not a `command` verifier.
- `release_work_no_trial`: one warning per work that has neither `trials` nor `no_trial_because`, naming that work's plan.
- `release_block_missing`: there is no release block and the title matches `REL` plus a digit at the start (for example `REL44: ...`, `REL43B ...`). Any other contract gets nothing, including one that owns `pyproject.toml` or `docs/CHANGELOG.md`.

## The plan reviewer (`plan advise`)

`plan advise` sees the release block and the reminders in the JSON material: version, each work (plan, need, milestones, trials, no_trial_because, only the keys that are present), `trial_milestone` and that milestone's verifier type, `known_limits`, and `lint_reminders`. Q1, Q2 and Q3 are unchanged. A contract with no release block whose title does not start with `REL` and a digit keeps the old prompt, byte for byte.

## No new gate

A failing `release check` never refuses approval or acceptance. A release milestone's checker must call the command itself, with the real repository as `--project`, because milestone checks run in a copy without `.git`.

`release trial` and `known_limits` are read by a later slice.
