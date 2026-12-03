<a id="sổ-quyết-định-của-chủ-theo-repo"></a>

# The owner decision log for each repository

Each repo has a logbook that records what the owner has decided: where to apply, what date to record, and what the owner said. The session reads the logbook so that it does not forget the decision, and does not apply a decision wider than its scope. The logbook only prompts, does not block anything.

<a id="khi-nào-ghi"></a>

## When to write

Write immediately when the owner states a decision. The orchestration side is the writer; this is not the owner's verb, the owner does not type commands. The owner views the ledger at any time and, if a write is incorrect, instructs replacing it with a new decision.

<a id="cách-ghi"></a>

## How to Record

```powershell
onecrew --project <repo> --state-root <thư mục sổ> decision add --scope "onecrew/v2/" --title "Giữ nguyên tên lệnh cũ" --quote "đừng đổi tên lệnh nào hết" --source "chủ gõ ở phiên điều phối, 26/11 16:00"
```

| Optional | Meaning |
|---|---|
| `--scope` | Required. `*` is both repo; or path pattern from repo root: correct file (`pyproject.toml`), directory (`onecrew/v2/`) or glob (`docs/*.md`). Compare without case sensitive. Specify the correct range of the host, not wider. |
| `--title` | Required. A short line, up to 120 characters. Lists and reminders only show this line. |
| `--quote` | It’s mandatory. The text must be in its original form. No paraphrasing is allowed. The maximum length is 500 characters. |
| `--source` | Should have. Where, when did it say it? |
| `--replaces SQD-n` | When this decision replaces an effective decision. |

The machine sets itself code (`SQD-1`, `SQD-2`, ...) and date. Missing range, title or word, too long range, range outside repo, or `--replaces` only one code that is not there or has been replaced: rejection command and write nothing.

When the writing is done, run `decision show SQD-n` to compare the verbatim text. Windows PowerShell 5.1 may lose the quotes inside the parameter when calling the program.

## Xem

```powershell
onecrew --project <repo> --state-root <thư mục sổ> decision list
```

```powershell
onecrew --project <repo> --state-root <thư mục sổ> decision list --path onecrew/v2/cli.py
```

```powershell
onecrew --project <repo> --state-root <thư mục sổ> decision show SQD-1
```

- `list` displays the valid decisions, one line each: code, title, range, date.
- `list --path <tệp>` only keeps decisions that have the same range as that file. The relative path counts from the repo root.
- `list --all` show the decision that was changed, specify which code was changed.
- `show SQD-n` printed fully: range, date, time, source, status, recorder and the verbatim subject.

"Writer" indicates who wrote (session AI or not, and the actor declared if any). This is not the session code.

<a id="đổi-ý-thay-quyết-định"></a>

## Change of mind: change of decision

Write a new decision with `--replaces SQD-n`. The old decision leaves the effective list, but the old line in the ledger does not change. There is no edit or delete command.

<a id="phiên-mới-thấy-gì"></a>

## What the new version shows

The plan session, when opened, is added with a list of repo decisions: one line each with code, title, range. Maximum 10 lines (10 latest ones, plus total). The verbatim text is not in the list; if necessary, run `decision show`. Repo without decisions does not add anything.

<a id="lời-giao-việc"></a>

## Job assignment

The assignment clearly states which decision applies to that work, with code: "Apply: SQD-2, SQD-5". If none applies, the sentence "no relevant decision" must be inscribed.

With the plan on permanently enabled task assignment prompt (`onecrew init --remind on`): repo with valid decision but the assignment does not have code `SQD-n` or the sentence above is prompted with a line, with code and title. The assignment goes. This prompt does not depend on the assignment template file `mau-giao-viec.md`.

<a id="sổ-nằm-ở-đâu"></a>

## Where the ledger is stored

`<thư mục sổ>/plans/quyet-dinh/<tên repo>-<mã>.jsonl`, each line a JSON format decision, only write additional. `decision add` print the full path.

- All worktree of the same repo share a single window.
- The records are located outside of the repository. Nothing is recorded in the project’s repository at all.
- Use `--state-root` as the repo plan is, otherwise the session will not see the decision. If `--state-root` is not given, use the window directory in `.onecrew/config.json`, then the default directory.
- The ledger is attached to the git folder location of the repo. Moving the repo elsewhere leaves the old ledger on disk, but the new repo does not automatically recognize it.
- The broken lines are ignored (the command to check for warnings is not executed). If the log files cannot be read, then nothing is done with them.

<a id="những-gì-sổ-không-làm"></a>

## Limits of the ledger

- No blocking.
- Do not check whether the decision is applied correctly: only know if the delivery contains a code or the sentence "no relevant decision".
- It does not automatically import past decisions (the ledger requires manual entry, per the owner's general rule).
- No change to the general rule of the owner (`owner-rules.md`) or contract.
- The ledger does not prevent someone from editing its files by hand.
- Do not appear on the follower page.
- Reminders and lists by repo of the session plan that is running, not by repo that the assignment will correct.
- The `decision` command is in the installed `onecrew` command. Running from the source code, use `python -m onecrew.v2.cli decision ...`, since `decision` is the old JEV command.
- The plan hook considers the text in the command line. If the master contains a forbidden phrase (for example, a code push command), the write command can be blocked: then stop and tell the master, not to try to slip.
