<a id="cấm-sửa-test-có-sẵn"></a>

# Do not modify existing tests

The available tests serve as a measure of what’s new. During a session of updating an existing test, the system still displays a green light, but nothing is actually measured. Therefore, OneCrew doesn’t allow updating of existing tests by default, unless the contract specifies otherwise.

<a id="test-có-sẵn-là-gì"></a>

## What are the available tests?

It’s a file that’s included in the commit HEAD of the project. It satisfies either of the two conditions mentioned below.

- It lies under a folder named `test`, `tests`, or `__tests__`. It can be at any level of the directory structure.
- It can have names in the format `test_*`, `*_test`, or `*_tests`. The extension can be whatever it wants.

The test files that aren’t already in HEAD are new tests. New tests can always be written and modified.

<a id="cảnh-báo-của-plan-lint-owned_covers_existing_tests"></a>

## Warnings from `plan lint`: `owned_covers_existing_tests`

`plan lint` in a warning state `owned_covers_existing_tests` when:

- `scope.owned` of the contract name should be available for at least one test. This can be either a file name like `tests/`, a glob pattern like `src/**`, or simply the name of the test file itself.
- The contract has not granted any rights for testing purposes yet. (See below.)

A warning is issued regarding the number of files. A maximum of 3 files are allowed. This is just a warning. `plan lint` still ends with a code of 0. The contract is still proposed and can be approved.

Warnings do not appear when:

- `scope.owned` only mentions the test files that aren’t already in HEAD (new tests).
- The contract has granted the right to conduct tests.
- The project doesn’t have any Git commits. Or, if there are commits, they haven’t been committed yet. No errors have been reported.

When a warning is displayed, the person who creates the content chooses one of the two options:

- It narrows down `scope.owned` to exactly those new test files.
- If this task truly requires modifying an existing test, grant the authority to modify tests as detailed below.

<a id="cấp-quyền-sửa-test-cũ-edit_tests"></a>

## Grant the authority to modify existing tests: `edit_tests`

Which contracts actually need to be tested for compliance with existing regulations? It should be indicated as `authority` for both `edit` and `edit_tests`.

```json
"authority": {"edit": true, "commands": true, "edit_tests": true, "self_decide": []}
```

- Both `"edit": true` and `"edit_tests": true` are required. Having only `edit_tests` is not considered to be sufficient.
- This is a built-in contract switch; no new fields are added.
- Declaring `authority` also causes the contract to be evaluated under the "subtask within authority" rule when OneCrew decides autonomously. The contract approver implicitly approves this authority.

<a id="hook-chặn-sửa-test-cũ-luật-existing_test"></a>

## Hook up and fix the old tests: rule `existing_test`

When the plan is sent to the hook (during the server-side processing, `owner enforce`, `hook export`), the file `active-plan.json` adds `frozen_tests`: a list of available tests, with `scope.owned` being the winner.

- The list of commits from HEAD is displayed when the commit is first committed. The output is recorded as `frozen_tests_state`. When the status is `ok` (readable), or `no_commit` (no commits yet), then the same list is maintained during subsequent commits, including the new commits made using the “Stop” hook. This ensures that a new test that is written and committed remains a new test, and it can still be modified. In other cases (see “When git cannot read HEAD”), HEAD is always read during each commit.
- When a new version is reviewed, the list is taken from HEAD at that time.
- If the contract has been granted `edit_tests`, then the list is empty.

Hook filename against a list, avoiding git calls on every write:

- In `enforce` mode: modifying a file in the list (via file-edit tool or shell command with a writable hook destination) is rejected by the `existing_test` rule. The rejection states how to handle it: write a new test, or request contract owner with `edit_tests`.
- In `log` mode: the hook does not block, only records `existing_test` violations into `.onecrew/violations.jsonl`, like other rules.
- The new tests and other files within `scope.owned` can still be corrected as before.
- The plan outlined in OneCrew before this change does not include `frozen_tests`. The hook is still considered as before; no additional restrictions are imposed.
- A copy in the project (`.onecrew/active-plan.json`) that omits or alters `frozen_tests` compared to the ledger version is considered modified. In `enforce` mode, all write commands are blocked until a re-export occurs.

<a id="khi-git-không-đọc-được-head"></a>

## When git cannot read HEAD

OneCrew Distinguish the four states when reading the file list of HEAD.

| Status | Meaning | Behavior |
|---|---|---|
| Can be read. | git returns the list of names | As mentioned in the above items. |
| In addition to git… | Git cannot respond to requests (it refuses to process the request, or there’s nothing available). There are no directories in the project directory or above it. There’s no entry for `.git` (a broken link is also considered to be present). The layout of the bare directory is complete: both `objects/` and `refs/` are present, along with file `HEAD`. The maximum size is 4096 bytes. There’s also an entry for `ref: refs/…`, or a commit message. | Silence: no flags, no warnings, the list is empty. |
| No commits have been made yet. | Certainly, there cannot be any commits. There are no objects to commit. Git lists all the files that are currently available. There’s no file named `*.pack`. There are no borrowed objects (`alternates`). There aren’t any references either. All the related directories are readable. The new repository is `git init`. Even after `git add`, it still falls into this category. | It’s quiet as above. |
| read error | has git repo but cannot read: git fails, timeout, or returns error | see below |

The lists of `ok` and `no_commit` are kept for each printing session. `no_repo`, errors in reading, and the printouts created by the old version of OneCrew (without `frozen_tests_state`) are read again during each printing session. Two consequences of this:

- The contract is approved when the project is outside of the git repository. If, after that, the project becomes a git repository with commits, then all tests that are currently active in HEAD will be frozen. This includes both the tests that were written during the current session, as well as those that were committed to the repository.
- After raising OneCrew midway through an operation: the next time it’s necessary to retrieve the list from HEAD at that moment.

When git doesn’t respond, a directory that cannot be accessed is considered to have no tags. Such directories are usually not marked as having problems. In other words, if a directory really doesn’t have any tags, then it remains unchanged, rather than being marked as having problems. This result isn’t stored. When git does respond, indicating that there are tags available, then the problem still lies in the inability to read those tags.

Limit: The repository has been cleaned up of all committed objects. The action of accepting the repository when git refuses to do so is merely a guess based on the files involved: a bare repository that is broken `HEAD`, a repository that has been lost `HEAD`, or a directory `refs/` that is considered to be outside of git’s control. During this time, the hook does not stop this process; as a result, this behavior is not recorded.

The error in reading no longer counts as “no test available”.

- `plan lint` Warning `owned_tests_unknown` (Just a warning; exit code is 0).
- The export for the hook records `frozen_tests_unknown: true` along with an empty `frozen_tests`, in both the project copy and the ledger folder copy. Such an export cannot be reused: the next export (Stop or SessionStart refresh, verdict, `hook export`) reads HEAD again. Previously read lists are retained, even if the subsequent git export fails.
- Hook refuses to modify any files that resemble test files. This is the same rule as described in the section “What are the available tests?” for `scope.owned`. This applies under the rule `existing_test_unknown`. Only when a file can be read correctly under HEAD will Hook allow modification. Meanwhile, tests that cannot be distinguished from regular files are also rejected. Other files can still be modified. The mode `log` simply records any violations and then allows them to proceed.
- A copy within the project that omits this flag is considered a modified version.
- If the contract has been issued for `edit_tests`, then there is no need to read the git files, no flags are required, and it doesn’t have any impact on the situation.

Solution: Run `git -C <dự án> ls-tree -r HEAD` to identify the error. Then, fix the issue using git. Finally, rerun the plan (`onecrew hook export <plan>`) or open a new session.

In a repository where there were commits, HEAD does not point to any commits at all. In such cases, the branch `git switch --orphan`, the deleted or corrupted branch, is considered an error in reading until HEAD can be read.

<a id="giới-hạn"></a>

## Limitations

- The hook simply blocks the path where it can be read. It’s a tool for editing files. The shell commands have a target that the hook can read. For example, it can redirect `>` or `>>` to a specified path. However, if the hook doesn’t read the target (such as `python -c "open(...).write(...)"`, `sed -i`, `cat > ...` through variables), it still works. The M1 check for each contract still requires the same old tests. This is the second layer of checks.
- OneCrew was not checked against `git diff` when the report was completed. The plans marked as `--workflow` have already undergone thorough testing. The plans marked as `--workflow` have already been thoroughly tested.
- The list contains images that were taken during the test phase in HEAD. These images were committed by someone else. They can only be frozen when the editor makes a new commit.
- `plan lint` only warns; `plan propose` and `plan approve` do not repeat this warning. The orchestrator reads the warning before handing to the approver.
