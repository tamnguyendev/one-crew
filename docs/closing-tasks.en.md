<a id="đóng-việc-cũ-onecrew-owner-close"></a>

# Closing old tasks with `onecrew owner close`

There may be many more tasks that you don’t intend to complete anymore. There are tasks that have been proposed but not yet approved, tasks that have been approved but then abandoned, and tasks that have been paused until you decide what to do with them. The `owner close` command allows you to close each of these tasks, along with your comments about them. Closing a task doesn’t actually delete it from the list of tasks. It simply adds a line to the list indicating that the task has been closed.

<a id="lệnh"></a>

## Orders/Instructions

```
onecrew --project <repo> --state-root <sổ> owner close <tên việc> --reference "<lời của bạn>" [--dry-run] [--human]
```

- `<tên việc>`: The name of the plan is the same as in `plan digest`.
- `--reference`: Necessary. Write down why you are closing it. Use your own words to describe it. For example, “Closing 26/11: Not doing the old things anymore.” This statement should be recorded in the records.
- `--dry-run`: It’s a test run. The commands are executed as expected. The current state of the process is printed out, but nothing is actually recorded. Neither the log nor the file hook has any changes.
- `--human`: In the result, it is expressed in Vietnamese words instead of JSON.

This command is similar to `plan close --by owner`.

<a id="ai-chạy-được"></a>

## Who can run?

It’s just you, in your own terminal. The command is rejected when it’s executed during session AI (Claude Code, Codex…), or during the self-provisioning process AI. The trial run is also rejected during session AI. AI isn’t able to complete any tasks at all.

<a id="việc-gì-đóng-được"></a>

## Which tasks can be closed?

| The state of this matter/thing | `owner close` |
|---|---|
| Still being proposed/under consideration | Can be closed |
| Approved. | Can be closed |
| It’s stopped. Wait for you to make a decision (stopped_with_report). | Can be closed |
| Has been accepted/accepted by the recipient. | Refused without writing anything |
| Closed | Refused without writing anything |

There are two other cases that were also rejected. Nothing was recorded regarding those cases.

- It’s a very old thing, created by… OneCrew Before there was a root. `plan-ns:`. The versions OneCrew I still read such things. So, the instructions aren’t written down in those places.
- Incorrect task name.

<a id="sau-khi-đóng-thì-sao"></a>

## What happens after closure?

- The record also includes an event `plan.closed`. This event is recorded by the owner, your words, the state at the time of recording, and a mark `closed_by: owner_close`.
- History, evidence, and files remain unchanged. `plan show` and `plan report` can still be read. There is also a line that says “READY”.
- `plan digest` no longer appears in the list of actions to be performed. It’s listed at the end of the list, under the heading “…Owner Payment”.
- It seems that the process is now complete. It no longer remains in the “running” or “waiting” state.
- There’s nothing more that can be done regarding that matter: the engine doesn’t perform any operations at all. `verdict run`, `plan amend`, and `plan approve` all refuse to function.
- It’s not possible to close it again. The door can’t be opened anymore. If you want to do it again, you need to create a new task.
- Just keep that up, Hook.
  - Closing the hook read file (`active-plan.json`) records its closed state with the `owner_close` marker. From then on, the hook no longer blocks file edits or command execution in that task's repo, as with an accepted task.
  - The repo operates normally, until you navigate to or enable a hook for some other function related to that repo (`owner approve`, `owner enforce`).
- The process of responding with “stop” to the questions posed by OneCrew (`owner answer … --choice stop`) remains the same: The hook still refuses any modifications to its repository.

<a id="đóng-nhiều-việc-một-lần-script-của-bạn"></a>

## Do many things at once: your script

`owner close` performs one task at a time. If you want to perform multiple tasks, you need to write a script PowerShell that calls this command for each task in the list you’ve selected. Test it first to make sure everything is working properly before actually completing the tasks.

```powershell
$onecrew = 'D:\OneCrewRuns\runtime-moi\Scripts\onecrew.exe'     # bản OneCrew đã có lệnh owner close
$so = 'D:\duong\dan\so'                                         # sổ cần dọn
$loi = 'dọn sổ 26/11: việc cũ không làm nữa'
$viec = @(
    @{ ten = 'viec-cu-1'; repo = 'D:\repo\mot' },
    @{ ten = 'viec-cu-2'; repo = 'D:\repo\hai' }
)
$that = $args -contains '-ApDung'                                # không có -ApDung thì chỉ chạy thử
foreach ($v in $viec) {
    $them = if ($that) { @('--human') } else { @('--dry-run', '--human') }
    & $onecrew --project $v.repo --state-root $so owner close $v.ten --reference $loi @them
    if ($LASTEXITCODE -ne 0) { Write-Host ('KHONG DAT: ' + $v.ten) -ForegroundColor Red }
}
```

- It was the first time I tried to run without `-ApDung`. I printed one line for each task: “Trial run: will close…”, or a reason for rejection. Nothing has been recorded yet.
- Once it’s done properly, then go back to `-ApDung`. For every task that says “Completed…”, it’s actually done correctly.
- Then, run `plan digest`: the list of tasks that need to be completed exactly the same number of times as those that have already been completed.
- The script must be run in your terminal, not in the AI session.

<a id="giới-hạn"></a>

## Limitations

- It’s not possible to reopen the closed state again.
- There is no command that can be used to complete multiple tasks at once. Use the script as described above.
- Do not clean up temporary files, branches, or worktrees of the task; they remain in their original locations.
- The old version of OneCrew doesn’t know about the `owner_close` command. It still considers the situation where there’s no engine as being open, even if the hook is still running on the old version. So, it’s necessary to install the new version before cleaning up the old ones.
- The hook keeps the task active only when it’s actually a hook-related task for that repo. If the repo is involved in another task, then that task continues to keep the repo active as before.
