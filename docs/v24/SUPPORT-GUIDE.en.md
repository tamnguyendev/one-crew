<a id="báo-lỗi-một-lần-với-onecrew-support-24-s1"></a>

# Reporting a failure once with `onecrew support` (2.4-S1)

`2.4.0.dev1` version (alpha, untested). The goal: you report an error once, get a code response `FB-…`, and have a diagnostic record on your computer. You don't have to look for logs, task codes, or versions yourself.

<a id="1-báo-lỗi"></a>

## 1. Report Bugs

```
onecrew support report --text "Bước kiểm M1 báo sai dù file đúng" --expected "M1 đạt" --plan P1
```

- Print command `FB-…`. Add `--json` to get reader - like results.
- Other options: `--task TASK-…`, `--attempt ATT-…`, `--image anh.png`, `--key K`.
- Sending it back with `--key` does not create a new record, but returns the same old code. Sending it with `--key` but with different contents rejects the command.
- No `--key`: same message (description and expected result, no case sensitive and spaces, same `--plan/--task/--attempt`, same running version OneCrew, same image) in a project that gets the same old code back. Another one of those is a new report: another version is a new report `same_text_other_runtime`; the same content after the patch has been passed at the destination is a new report `recurrence_of` (recurrence), never merged. The report in the spool keeps its spool code as a key, so a plugged spool file does not take the key of the actual report; two identical reports are only suggested `possible_duplicates`.
- `--task` only receives the root of the plan or its subtasks; the "support" and other tasks are written to `refs_unresolved`, not mounted.
- No task, or closed root, reported. Reports are logged on a separate project "support" task. Closed root is not logged.

**OneCrew mounts itself what has been proved:**
- plan → revision and status at the time of notification;
- attempt → subtask, root and node;
- node is being held or corrupted, when the plan has exactly one such node;
- installed version and sha256 of RECORD (write `unknown` if not obtained, with explanation);
- hash code running, interpreter path, and running checkout or installation.

`refs_source` clearly marks each item as user-declared (`user`) or OneCrew-derived (`derived:…`). Items that cannot be matched go into `refs_unresolved`, for example attempts of another project.

A report is not a replayed error. It does not specify a check, finding, receipt or attempt. Its status is `reported`, the replay column is `unknown`.

Same errors are only *suggested* as duplicate (`possible_duplicates`), never merged. If different version or different plan/node, OneCrew do not suggest duplicate.

<a id="2-xem-phân-loại-liên-kết"></a>

## 2. View, sort, link

- `onecrew support show FB-… [--json]`: report, classification, linkage, records and status.
- `onecrew support status FB-… [--json]`: columns separated, each with proof: received, reproduced, processing, avoided, tested, installed, checked at destination, blocked, you confirmed. In S1, the tested, installed and checked at destination columns are always `false`; S2 will write these columns.
- `onecrew support classify FB-… --class task_result|environment|provider|onecrew_runtime|new_requirement|unclear --basis <bằng chứng>…`: the last classification is replaced with the previous one, the history is retained.
- `onecrew support link FB-…` with one of the following forms:
  - `--plan P [--project-id ID]`: connected to a plan.
  - `--finding RF1 [--plan P]`: only connected when finding has real receipt. Then column "replayed" to `yes`.
  - `--request REQ-…`: connected to a question.
- Errors of runtime OneCrew (`onecrew_runtime`) are only connected to the plan of the project OneCrew, with its own approval and budget. It is never connected to the plan, finding or budget of the project that is reporting the error.
- The text in the report or log is just data. No code lines turn that text into permissions, pins or answers.
- `onecrew support confirm FB-… --reference "…"` is the project owner's own signal: "bug is over for me." The command is rejected during AI, and `onecrew init` adds a `support confirm` block rule to Claude Code (the project init before: `doctor` tells the hook to be different from the current one until it is rerunned `init`). This doesn't mean OneCrew checked at the destination.
- `--by owner` (or `user`) of `classify`/`link` is rejected in AI (`CLAUDE_CODE_CHILD_SESSION` or `CLAUDECODE` session).
- "Proceeding" is only valid when the connected plan has been approved and is open; the proposed new plan, stopped, accepted or closed is currently in `linked` with the real state.

Notifications (`notifications pull`, desktop window) are only played when the status is actually changed: new classification, processing, re-entry, confirmation. Receiving notifications again, restarting, ACK or closing the window does not answer any questions, does not accept anything, and does not lose newer notifications.

<a id="3-hồ-sơ-chẩn-đoán"></a>

## 3. Diagnostic records

```
onecrew support bundle FB-… --out D:\chia-se
```

The profile only takes the sources inferred from the refs of the report:
- probe runtime;
- up to 200 latest events of root and subtasks, along with their attempts/requests lines;
- end section, up to 256 KB, of `attempts/<id>/stdout|stderr.txt`;
- the receipts that those events refer to;
- 200 last lines of `.onecrew/violations.jsonl` of plan;
- result `doctor`, except for the Claude call CLI.

`manifest.json` writes each source with `included`, `missing`, `truncated`, `withheld`, `unreadable`, `not_applicable` or `unknown` status, along with the original's byte and sha256 number. Log of runner/host v1 has `not_applicable` status, as that component is not in the installation.

Each line is filtered using a pattern. The confidential parts are replaced with `[withheld]`, while the rest of the line remains unchanged. The pattern consists of the header `Authorization`/`Cookie`/`X-Api-Key`, the value `Bearer`/`Basic`, user-info in URL (with or without a password), the assignment with names like `*SECRET*`, `*TOKEN*`, `*PASSWORD*`, `*API_KEY*`, `sig=` (including `export X=`, `$env:X =`, query string), the value of `--password`/`--token`, the format of the key AWS/GCP/GitHub/Slack/OpenAI/Anthropic and JWT, and also the PEM block containing the private key. The report (`feedback.json`) is also filtered in the same way. The number of lines that are filtered out is indicated by `lines_withheld` in the manifest. **Filtering by pattern is not a guarantee of security**. Therefore, please read the file carefully before sending it to anyone.

The image is never stored in the file system; only the sha256 hash of the image is stored. The directory `--out` should not be part of the state root. It should not be a link, and it should not contain `..`. If the size of the file exceeds 8 MB, then OneCrew will discard all sources. The oldest source will be used (events, attempts, requests, logs, receipts, hooks are all considered). The reason for discarding that source is also recorded in `truncated`. Only four files are never discarded: runtime files, reports, records of support related to those reports, and doctor files. If these four files alone exceed the limit, then `over_cap: true` is recorded in the manifest. The file system only contains records related to the report itself; other reports are not stored there.

OneCrew does not read all sources, windows, environment variables, or conversations. The record does not run any programs, calls models, and sends nothing to the network.

<a id="4-khi-runtime-hoặc-sổ-bị-hỏng"></a>

## 4. When runtime or windows are corrupted

If the `ledger.sqlite3` window is not readable, or `onecrew` cannot import its own module, the report is written to the spool. The print command `spooled: true` and the actual path of the file. OneCrew try the places in the following order:
1. `<state-root>\support-spool\`
2. `<project>\.onecrew\support-spool\`
3. `%TEMP%\onecrew-support-spool\`

If there isn’t any information recorded, then the command to return a different code of 0 is issued. This will display **NOT recorded**, and it will also list all the places where the same error occurred. For example, it would show that the disk is full.

When the `onecrew.exe` file itself fails, run:

```
python -I -m onecrew.v2.support_spool --project <project> report --text "…"
```

When the window is fixed, `onecrew support import-spool` is run. Each spool file is entered exactly once, with the code `FB-…` printed at the time of report, and then transferred to `imported\`. The report version is kept (`runtime_at_report`), the import version is recorded separately (`runtime_at_import`). Broken files or oversized fields are transferred to `rejected\` with the file `.reason.txt`; other files are still imported. The spool file is not authentic data (whoever records the spool directory can write the file), so only limited fields are imported. Spool reports from the subdirectory of the repo are still found when imported from the repo root. Spool is only a backup record, not a second state holder.

Reason spool states correct error type: `DatabaseError` (ledger unreadable), `LedgerError`, `OSError` (disk, permissions, path), `ImportError` (runtime cannot import) or `RuntimeError` (code error; report still held).

<a id="5-bản-vá-onecrew-24-s2-sửa-cài-tại-đích-kiểm-lại-lỗi-gốc-tiếp-tục"></a>

## 5. Patch OneCrew (2.4-S2): fix, install at destination, check for original errors, continue

Use when errors are classified `onecrew_runtime`. The correction is in a project plan OneCrew, with its own approval and budget. The error reporting project plan and budget are never used for this.

1. Project owner declares the target setting (the command of the owner, rejected when there is `CLAUDE_CODE_CHILD_SESSION` or `CLAUDECODE`):
   ```
   onecrew support target add --id lab --venv D:\venvs\onecrew [--python C:\...\python.exe] [--consumers <project> ...]
   ```
   The target code cannot be changed. The request is rejected, unless the user uses `--replace` (the previous declaration is recorded). `--consumers` lists the projects that use this environment, but these projects are not included in the registration list. They are also subject to verification.
2. Edit plan: `onecrew support link FB-… --plan FIX1 --project-id <id project OneCrew>`. Setup permissions (and back permissions) are only available when the approved contract of the edited plan `authority.granted_actions: ["support_install:lab"]` and the budget plan are still in place. Permission to edit a project, a report, a log line, a manifest or a text hash does not give setup permissions.
3. Patching: `onecrew support artifact FB-… --wheel <file.whl> --manifest <manifest.json>`. Manifest is proof only, only indicates which commit to check. OneCrew check the wheel contents main:
   - sha256 from the byte of the wheel must match sha in manifest;
   - every wheel file carried under `onecrew/` must be the same as every byte of that file in `code_commit` in the repo OneCrew (allow CRLF form of a Windows checkout), and the file must be exactly what `pyproject.toml` of that commit declares (py-modules, `__init__` of packages, `onecrew/templates/*.md`): no redundancy, no missing;
   - RECORD lists the correct files with the correct hash; METADATA writes `onecrew` and the correct version of the pyproject at that commit;
   - git tree of `code_commit` must be the one OneCrew checked for the edit plan: `plan.accepted.artifact_sha` if the plan has been accepted (but the accepted plan is closed, so it can't be installed anymore), if not, `milestone.passed.artifact_sha` of all milestone is in the approved revision.

   Limitation: build step cannot be repeated. It is proved that "this wheel contains the correct files of the checked commit".
4. **Insert:** `onecrew support install FB-… --target lab [--keep]`.
   - New vev next to old vev: `<venv>-<version>-<8 ký tự đầu sha wheel>-<8 ký tự sha của state root>`: each window (each project has its own root state) has its own vev and its own landmark, so two projects install the same wheel to the same target as two venv (review r3). Old vev is not fixed. OneCrew installs the same byte wheel saved, as `pip install --no-index --no-deps`.
   - If the directory is already available, it can only be reused if it is the wheel that is mounted. OneCrew reads the contents of each wheel file in venv's `site-packages` and compares the hash with the artifact wheel's RECORD; RECORD and the metadata written by venv is never proof (review Codex r1 F1). In addition, there are no links or junctions for files; no package directory contains any files that wheel does not contain; no `.pth` file that runs code on startup (read as `site.py`, UTF-8 has BOM; unreadable is also rejected).
   - **Marking points during creation (review r2):** OneCrew is created by itself. Immediately after `python -m venv`, `pip install`, and the first check is completed (`pyvenv.cfg` with `include-system-site-packages = false` and `home` are in the correct directory used for creating the venv). OneCrew is recorded as a marker: the sha256 of all files in the venv that are not covered by the wheel. This includes `pyvenv.cfg`, all files in `Scripts\` (`python.exe`, `pythonw.exe`, `onecrew.exe`), the launcher of pip, and all other items in `site-packages` (pip, `__pycache__`, `.pth`, etc.). Every time the venv is reviewed later on (for reuse, when the command to install the software has been executed, rechecking, and just before the hook is recorded), it must match this marker exactly. If a venv doesn’t have a marker in this list, it cannot be reused, and no programs can be run using it, regardless of whether there’s a marker or not. If the previous installation of this venv stops midway between `python -m venv` and the first check, then `onecrew support cleanup --venv <thư mục>` is used as the marker (the command used by the user, rejected during AI). The command to work on the correct path is executed. It doesn’t follow any links. The command is only executed when the directory is indeed the target directory that this window was created in (`<venv đích>-<version>-<sha8>-<state root8>` of a target that has been declared, or `support-work\<key>\trial-venv`). It never refers to the target directory itself. It and the directories it belongs to are not linked or connected to each other. The marker of this window is still valid (the file name and password are correct). This window doesn’t have any timestamps yet. There are no links or junctions in its tree structure. No processes are running from it, and there are no files that point to it. The command retains the claim of the target directory during the deletion process. If there are any updates or reversals in progress, the deletion is rejected. The deletion process is recorded in the window before actually deleting the directory. In session AI, the command is rejected, both in terms of the permissions for the hook (`support cleanup*--venv`). `support cleanup` can still be used even without `--venv`. The next update will create a new target directory.
   - **No running of venv before static checks.** Only if wheel, `.pth`, `pyvenv.cfg` and creation datum match, OneCrew run the program of venv: the interpreter (`-I -S`) compares each file `.pyc` with the source compilation, and `onecrew --version` (`PYTHONVERBOSE`) must be the correct version and only load onecrew from those files, in addition to the standard library. Only if all `.pyc` are correct (with the answer and the same as the compilation) does `onecrew --version` run; otherwise, venv is rejected and no program loading that bytecode is run. When backing up, `.pyc` of the old runtime is compared before running the old runtime. All vev programs that have checked that OneCrew run (`onecrew --version` of the check, rehearsal and recheck window reading, backing up event sorting) read bytecode from a separate empty directory, not from `__pycache__` of venv, and do not receive terminal variable `PYTHON*`; `.pyc` is replaced after the no-run comparison, the check just before the hook is written rejects it.
   - Trust boundary: The original python is written in the target (`--python`, otherwise `home` in the target's `pyvenv.cfg`, read as `site.py`) and its standard library is believed. `pyvenv.cfg` of the target is not read or there is no `home`, the command refuses, not using the running python OneCrew; re-declaring the target with `--python`. Every time a vev is considered, its `home` is compared to the original python. Everything in the venv is checked, either with the checked wheel, or with the creation datum. A program that lies about what it loads (`PYTHONVERBOSE`) is not captured; so there is the datum of `Scripts\`.
   - Only one installation, backwards or forwarding for each target at a time (a claim recorded in the logbook, 15 minutes in duration). The second is rejected "in progress". Claims are renewed before each step (exercise, safety point, hook recording); if the claim is lost (expired and another turn won) this turn is rejected before the hook recording. Claims are taken over when they have expired, or when the process holding them (with the host and the time of process creation) no longer runs on the host itself; the takeover is recorded in the new claim and in the installation or backwards record (`claim_taken_over_from`). Claims of other hosts, or no host process holding, are respected until they expire.
   - Rehearse on a copy of all root state sharing the installation. The copy includes the window, `plans/` and the correct blobs referenced by the roots; bytes are written; the copy is deleted after the rehearsal (unless `--keep` is present). New runtime `compat scan`, `plan show` all roots and `engine state`/`engine ready` all open root engines. Two cases are rejected: scans that are not copies of this copy, or scans with `read` blocks. `continue` blocks are marked for the scan baseline reader (d3120c6), so only recorded.
   - Common project (consumer): projects in the hook registry, project reporting errors and `--consumers` of the target. If the settings file or registry is not readable, or the handler cannot be defined, the transfer is rejected (`consumer unknown`), not ignored. Host services, configuration MCP or codex running the old one are not listed; the record specifies this (`not_enumerated`).
   - Transfers are only made at the safe point, checked in the claim, when all the following are true:
     - in all shared root state, no attempts `reserved|running|unknown` and no actions `executing|unknown`;
     - no more processes running from the old venv (except the installed process itself and its parent). Failure to list the processes results in `processes: unknown` and the transfer is rejected. An empty list only means that no processes are seen through the venv launcher; OneCrew does not stop any processes;
     - The data remains unchanged compared to the state during the training phase. The data for each state root is taken **before** the replication process is performed (once for each state root, even when multiple projects use the same state root). The copied data must contain exactly the same data as that which was originally used. Any changes in the data between the state root and the safe point are rejected, and the command is executed again to perform the training process again.
   - Right before writing the first hook file, OneCrew checks that fence is still matching the rehearsed data, the new venv matches the wheel and the creation landmark, and the claim is still of this turn. If something goes wrong, `refused_unsafe`, no file is written. A settings file that has been moved to a third program (not the old one, not the new one) at the time is not overwritten: stop and tell the file.
   - Before recording each hook of a project, OneCrew records `intent`. After the recording is completed, it’s recorded as `switched_one`. OneCrew captures attempts and actions just before the first recording of the hook and just after the last recording (review r3). If attempts or actions occur between those two recordings, or if the old runtime process continues to run, or if the claim is lost, then the result is `switch_window_violation`: nothing stops, and it’s considered that the process is still stuck. What happens after the recording of the hook immediately after the last recording of the runtime is not counted; it’s just recorded as `events_after_repoint`, `attempts_after_repoint`. This doesn’t constitute a violation. The recording includes both the fences during training and during the transition phase (`fences`). When `support install` is executed after a violation, and all the hooks have been executed during the new runtime, then no file is recorded. Therefore, there’s no need for a check before the first recording. The transition is associated with the fence at the safe point (review r4). Check immediately before the first read of “fence” and “attempt/action”. At the same time, check both the beginning and the end of the read. What changes between these two readings? `refused_unsafe` – nothing has been recorded yet. This process can be repeated on a busy project; it can be done again when the project is free. For `support cleanup --venv`, follow the instructions as written in the installation instructions. No prefixes like “`\\?\`”, no short names like “8.3”, and no “ports” like “`subst`”. A violation is never considered a complete failure. It’s important to specify which hook is being used during runtime, along with a detailed explanation of the violation. The developer can either `support install` (test the current data using the new runtime) or `support rollback` (test using the old runtime). Rechecks are not allowed until then. After each transfer, it’s necessary to remind the system to restart the Claude Code sessions that are currently open.
   - Interrupted, restart with the same command. In progress (`partially_switched`), the restart completes the switch at the specified permissions, even if permissions have been changed later (the log specifies). Do not create a second venv, do not install it twice.
   - Lack of permissions or out of budget: the preparation part is still done (venv try under `<state-root>\support-work\`, rehearsals, records). The result is `blocked_by_authority`, **not PASS**. OneCrew does not ask again and does not create questions.
5. **Recheck root error:** `onecrew support recheck FB-… [--keep]`. New runtime re-runs the correct check of the reporting node, via engine (a real `node.verification`). Recheck runs at destination only if hook lines **now** are running on the correct runtime transferred; otherwise, it runs on a copy named (`environment: copy`, copy deleted afterward unless `--keep`). An `intent` is recorded beforehand: if interrupted after engine ran, re-run uses that result instead of running twice.
6. Status: "set" and "checked at destination" are calculated according to what the hook is running at the moment. After reversing: `installed: false`, `rolled_back: true`; previous checks are only history (`at_runtime`, `current: false`), and the column "blocked" is correct.
7. **Continue:** `onecrew support resume FB-…`, only if recheck reaches the destination with the running runtime.
   - Node is not held: root runs itself through its engine steps.
   - Node is held: only forwarded through `engine.resume_held`, i. e. must have answer `continue` by the master (OneCrew never answered instead), attempt settled, budget and no longer finding open.
   - Roots that have ended or stopped are never reopened or renewed. Budgets are not reset.
8. **Return:** `onecrew support rollback FB-… [--keep]`. This is the master command (rejected in AI session), and needs correct permissions `support_install:<đích>` of the edit plan. OneCrew points to the old venv hook when the old runtime itself, on a copy of the current data:
   - read all roots (`compat scan` without `read` block, `plan show`);
   - run `engine state` and `engine ready` for all open root engines;
   - know all the events recorded since the transfer (read from the copy itself).

   Rollback decision tied to correct rehearsed data (review Codex r1 F2): fence taken before copying, copy must match fenced data, fence rechecked at safe point and after hook pointer. Data changed before safe point then `refused` (new runtime, ledger, permissions, budget unchanged); changed after safe point then `switch_window_violation` (hook returned to old runtime, no stop; re-run `support rollback` to rehearse current data and attach to it, or `support install` to switch back to new runtime). Never return `rolled_back` for unrehearsed data; `rolled_back` record carries `fences` (during rehearsal and switch, equal).

   Record states what was proven: "read and computed status via old runtime; continuation to end not proven". If not passed, refuse, keep new runtime and new ledger.
9. Lesson: `onecrew support learn FB-… --text "…"`, only after recheck reaches the target with running runtime, one lesson per report. Lesson written on the root of the editing plan, with receipt of recheck, level `verified`, cause `not_established`. No rules raised by themselves.
10. Clean: `onecrew support cleanup` deletes rehearsal, back and forth copies of the completed recheck under `support-work` (holds venv, wheel and record). This is the only hold/delete mechanism of S2; rejected when claiming.

The patch notification (installed, turned around, checked, blocked) has the number of loops, so it should be installed again after a turn around.

**S2 Limit:**
- The old venv's desktop outbox (`site-packages\.onecrew\desktop`) remains with the old venv. Set `ONECREW_DESKTOP_HOME` for both runtimes to share one outbox.
- Process listing is only available on Windows (Toolhelp). On other systems the result is `unknown`, so the transfer is rejected. A process running old venv code using native python (not via venv's launcher) is not recognizable.
- Claims are exclusive to each other only in the same root state. Claims of other processes that are still running, of other machines, or that are not recorded as holds, are respected until they expire (15 minutes); claims of processes that have stopped on the same machine are immediately taken over.
- When a second patch for the same target is installed after the previous one, the hooks are running the previous one, not the target's venv, so OneCrew does not see any project using the target: either backtrack first, or re-declare the target (`--replace`).
- The command records the hook using the settings pattern of the running runtime, not the new runtime.

<a id="6-chưa-làm"></a>

## 6. Pending

- Do not upload your profile to anywhere and do not send logs out.
- No rebuild wheel from commit (no rebuild); no settings outside declared target; no publish.
- Keep the pin, authority and budget unchanged. Do not extend the old root.
- Do not manually open the repair plan. The repair still goes through the approved plan of the corresponding project.
