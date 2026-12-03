<a id="nâng-runtime-onecrew-của-một-repo-lên-250dev10-hướng-dẫn-riêng"></a>

# Upgrading a repository’s OneCrew runtime to 2.5.0.dev10

**No need to read this page to use the new UI.** Viewing only UI will do item A of [Repo in use OneCrew](EXISTING-ONECREW-REPOSITORIES.en.md), which will not change the repo.

This page is for the case that you want the hook and worker of the repo to run 2.5.0.dev10 version. This version is a prerelease beta, so the lifting is the decision of the repo owner.

In Release:
- the process below is not implemented on any real repo;
- commands that have been rehearsed on a test repo in the lab (page end);
- lifting path from your specific version is not proven until you try it yourself on the copy (C2 item).

<a id="c0-khi-nào-chưa-nên-nâng"></a>

## C0. When should not be lifted

- Running: plan approved or enforced but not yet accepted, or open run. Finish or pause first; no one checks the lift in the middle of a milestone.
- Venv or the window of the repo that you share with other repo but have not checked all of them (C1 entry).
- Just want to see UI: use item A, no lift.

Old proof of open plan must be checked (from 2.5.0.dev22, master approval 10/11):
- Policy milestones. First time a new runtime writes to a plan (running verdict, engine step/verify/accept/handoff, or takeover), it writes a milestone `checkout.policy_epoch` for the current artifact transcription. Read-only commands (`plan show`, `plan digest`, tracking page) write nothing.
- Evidence available before the checkpoint is no longer counted, for all untested plans: verdict of the checkpoint, test result of each work piece (node), and handoff.
  - `plan show` and the tracking page writes "required to check" instead of "passed".
  - `plan accept` refuses, stating reasons.
  - Dependency jobs are not started; nodes are not accepted; no handoffs are made.
  - A node that has been internally tested before the benchmark must also test again (`engine verify`), then test again (from 2.5.0.dev23).
  - A handoff done before the marker is no longer counted: after checking the nodes, run the handoff again (from 2.5.0.dev23).
- **Plan has tested it to retain its history.**
- So it's best to only upgrade when the repo is no longer open plan. If it is, after lifting, run verdict again for each milestone (and `engine verify` for each checked job), then take over.
- Each time the transcription is changed (a new `checkout_policy` value), a new marker is written, and the above rule is applied.
- Plan workflow is in progress (known error, from 2.5.0.dev22): After lifting, a step has been marked "rechecked" but the auto-run mode does not check it, and the instruction screen says "input proof does not match"; the root is stationary. How to: Run `engine verify` for each of those steps (see `LOI-DA-BIET.vi.md`).
- **From 2.5.0.dev25:**
  - no test results to rerun: `ONECREW_VERIFIER` not counted against fingerprints; constant window and file formats; dev24 returned (two blocking classes lost);
  - A set of checks, reviewers, or conditional commands that call the commands of the owner (`plan approve|accept|enforce`, `hook mode`, `support ...`) on a temporary directory. This operation is currently being rejected. **Before proceeding**, check whether the argv of each check and each command `command_ok` in step 0 of the repo actually calls `onecrew`.
  - when two plans are in effect in a project, checks or corrections (whoever runs them) no longer change the plan that the hook is monitoring; hooks to the last selected master plan (`plan approve` or `enforce.ps1`). After lifting, run `scripts/owner/enforce.ps1 -Plan <plan đang làm>` to be sure;
  - worker OneCrew (`ONECREW_ACTOR=onecrew`), same command that worker v1 runs through OneCrew (carries `ONECREW_VERIFIER`), no longer disables enforce or runs `support` of the master;
  - **this remains a soft layer:** code written by AI that intentionally evades (self-deletes markers, changes `TEMP`, hardlinks, edits sqlite directly) still passes. "Owner approve only" **has not** been enforced by cryptography. See `LOI-DA-BIET.vi.md`.
- From 2.5.0.dev24 the copy is `exact-blob-bytes/3`: all receipts of the checker write additionally the program that was run and its Python package. Consequently, when lifting from the previous version: all pass of the checker on the untested plan must be run again once, with or without `inputs`. The tested plan remains the same.

<a id="c1-kiểm-trước-chỉ-đọc"></a>

## C1. Pre-check (read only)

Set variables of item A0 in [Repo in use OneCrew](EXISTING-ONECREW-REPOSITORIES.en.md). Then do A1, A2 and A3: separate venv 2.5.0.dev10, status quo `$Truoc`, copy of ledger `$BanSao`.

1. **The work is running and the contract is open.** See on copy:

   ```powershell
   & "$Venv\Scripts\onecrew.exe" --project $DuAn --state-root $BanSao track list --all-projects
   ```

   Each plan is a line with status. Plans that are being implemented, waiting for you, or checked but not yet accepted are processed first.
2. **Who shares venv and ledger.** The machine's ledger registry lists the repos and their ledgers:

   ```powershell
   Get-Content -Raw -Encoding UTF8 -LiteralPath "$env:LOCALAPPDATA\OneCrew\hook-projects.json"
   ```

   Repo that points to the same window `$So`, or has the same call hook `onecrew.exe` (runs `hien-trang.ps1` for each repo), is affected when lifting. Check these scripts or schedules for calls to the venv.
3. **Data compatibility.** `sao-chep-so.ps1` prints the ledger schema version. Step A4 checks whether the new UI can read that ledger.

<a id="c2-thử-nâng-trên-bản-sao"></a>

## C2. Try lifting on copy

Open a new window PowerShell, only for testing. Reset variable A0, then change the host data directory of this window, so that `init` can try not to write to the real registry:

```powershell
$Lab = "$Goc\thu nang"
$env:LOCALAPPDATA = "$Lab\local"
$env:APPDATA = "$Lab\roaming"
```

Backing repo: only the committed part, to another directory. Real repo is unchanged:

```powershell
git clone $DuAn "$Lab\repo"
```

Window. Read `$So` from the current status file, since `$env:LOCALAPPDATA` of this window has changed:

```powershell
$So = (Get-Content -Raw -Encoding UTF8 -LiteralPath $Truoc | ConvertFrom-Json).state_root
```

```powershell
powershell -ExecutionPolicy Bypass -File "$SuDung\sao-chep-so.ps1" -Venv $Venv -Nguon $So -Dich "$Lab\so"
```

New runtime inspection can read old work from the ledger. This is a read-only command; `<plan>` is the name of a plan in the ledger:

```powershell
& "$Venv\Scripts\onecrew.exe" --project $DuAn --state-root "$Lab\so" continue <plan>
```

Attach the new runtime to the repo, then check:

```powershell
& "$Venv\Scripts\onecrew.exe" --project "$Lab\repo" --state-root "$Lab\so" init --yes
```

```powershell
& "$Venv\Scripts\onecrew.exe" --project "$Lab\repo" --state-root "$Lab\so" doctor
```

Expected: `doctor` has a hook line PASS. A small job can be run on the backup repo, under section 6 of [Start using](GETTING-STARTED.en.md), for a head-to-end view.

The project log is in the path. So the backup repo (`$Lab\repo`) is a new project in the backup log; the old plans are still in the path of the real repo. The command `continue` above reads them in the same path, read only.

<a id="c3-nâng-thật-khi-đã-quyết-lúc-không-có-việc-chạy"></a>

## C3. Apply the approved upgrade while no tasks are running

1. Backing up, each to a new folder with date and time:
   - Ledger: use `sao-chep-so.ps1` with a new destination for `-Dich`.
   - files `$DuAn\.claude\settings.local.json`, `$DuAn\.claude\settings.json` (if any) and `$DuAn\.onecrew\config.json`;
   - record old venv path and old `onecrew --version`. File `$Truoc` already has this information.
2. Keep the old venv. Install 2.5.0.dev10 onto a new venv (`$Venv`); do not override.
3. Point hook to new runtime:

   ```powershell
   & "$Venv\Scripts\onecrew.exe" --project $DuAn --state-root $So init
   ```

   `init` lists work to be done and asks Y/N. If the ledger, rules, and config already exist, leave them unchanged; hooks in `settings.local.json` are pointed to the new `onecrew.exe`.
4. Verification:

   ```powershell
   & "$Venv\Scripts\onecrew.exe" --project $DuAn --state-root $So doctor
   ```

   Expected: hook PASS. Then open a new Claude Code session in repo.

<a id="c4-quay-về"></a>

## C4. Return

- Hooks: Copy the settings and config files backed up in C3, or run `init` of the old runtime. Then run `hien-trang.ps1 … -SoSanh $Truoc` to confirm that the hook has recalled the old runtime.
- **Data: no commitment to return by resetting the old wheel.** If the new runtime has written what the old runtime can't read, resetting the wheel does not delete it. Returning to the log backup in C3 will lose what was written after that. It is the repo owner's decision; after returning, check the old runtime's `doctor` before proceeding.
- Only delete old venv when the new runtime is live and you have accepted it.

<a id="không-làm"></a>

## Do Not Do

- Do not use owner terminal to bypass contract or finalize authority. Example: do not approve just to let AI pass blocked step; do not use `owner record` or `owner enforce --mode log` to bypass checks.
- Do not manually fix the hook to unlock the command on UI.
- Do not raise the repo or runtime of another project "by the way" when trying this beta.
- Runtime from 2.4 has a path `support target | artifact | install | rollback` for the patch associated with an error message. This beta is not released along that path, and that path has not been rehearsed for the upgrade step 2.5.0.dev10.

<a id="đã-diễn-tập-khi-phát-hành"></a>

## Rehearsed on release

Rehearse 05/11/2026 date on a repo lab, not real repo, run runtime 2.3.0.dev11. This is the same turn 42/42 as recorded in [Repo in use OneCrew](EXISTING-ONECREW-REPOSITORIES.en.md). Path has whitespace, real registry remains unchanged.

- **C1:** `track list --all-projects` on the copy of the plan; read the lab register.
- **C2:** runs in a separate window, with `LOCALAPPDATA` and `APPDATA` pointing to the lab.
  - `git clone`, then copy the ledger;
  - `continue <plan>` can read old work from the ledger;
  - `init --yes` on the repo copy, `doctor` for the hook PASS;
  - The original repo and the registration records for the main window remain unchanged.
- **C3:** backs up the window and settings files, config. `init` of the new runtime that merges the hook (has hold `.bak`). `doctor` for the hook PASS. `hien-trang.ps1` shows the hook moved to 2.5.0.dev10.
- **C4:** copy backed up settings and config. `hien-trang.ps1 -SoSanh` in DAT, which means the hook is backed up 2.3.0.dev11. `doctor` of the old runtime for the hook PASS.

**Not rehearsed:**
- return to data (restore log backup) after the new runtime has logged work;
- raise runtime on repo running;
- road `support install | rollback`;
- upgraded from another version 2.3.0.dev11.
