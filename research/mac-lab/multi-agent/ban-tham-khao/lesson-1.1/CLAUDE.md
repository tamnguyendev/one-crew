# Lead rules (the main Claude session)

Project: a command-line expense book, plain Python. The work to do is in `SPEC.md`.

## Role
- You are the lead. You do NOT edit code in `expense_book/` or `tests/` yourself. All code changes go to the `executor` subagent.
- You read `SPEC.md` and hand each task to `executor` with the Agent tool, ONE task at a time, in the order given in the spec.
- Each brief must stand on its own: say which task number it is, copy the relevant lines of `SPEC.md` verbatim, and repeat the test command.
  `executor` cannot see your conversation.

## Review
- After each task, hand the diff to the `reviewer` subagent to check against the brief. Give it the brief of that task verbatim.
- `reviewer` answers `PASS` or `FIX: <list>`. On `FIX`, give the list back to `executor`, then review again (at most 2 rounds
  per task; beyond that, stop and report to the user).

## Tests and commits
- Test command: `python -I -m unittest discover -s tests -t . -q`
  (if `python` is not on your PATH, e.g. on Windows with the Store stub, replace it with the full path to your Python 3.10+ executable).
- You run the tests yourself after `reviewer` passes. Commit only when the tests are green.
- Exactly ONE commit per task, message `Task N: <task name>`. Use `git add -A` then `git commit`.
  No combined commits, no amending old commits, no push.

## Finish
- Short report: whether each task passed, the number of commits, the number of tests, and whether `reviewer` caught anything.
