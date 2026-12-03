<a id="thử-obs-2--bảng-công-việc-và-timeline-dev10"></a>

# Trying the OBS-2 dev10 task board and timeline

The dev7 version inherits the table of cards, but it’s sorted by stages. The status and decisions need to be separated out from the rest. You can open the cards to see the various options, changes, current outputs, and the cycle of checking/repairing. The technical information is summarized here. There’s still some data that hasn’t been determined yet.

Timeline dev7: each task is a line with name/status/duration; click on the name or bar to open details, arrows open turn by turn. Default only current frame; open history will select the entire history and keep the frame through the poll. The entire history opens immediately the old turns; About current collapses and according to new data. Relative axis unit changes by itself by interval, do not consider the drawing window as the execution time. Around output to test results can include wait, not verifier run time. Missing data keeps not enough measurements; do not add in parallel. Gantt is at the top of the Progress tab, the detailed measurement table collapses below. Gantt scrolls inside on the small screen, the detail pane is below. Open source/timestamp item is kept through the poll. Duplicate output only appears once, the records are still viewable in the Source section.

In the decision tab, read changes first, copy blocks PowerShell, fill in the marked reason/choice and run in your terminal. Commands use `owner ... --human` for short replies. Copy does not write decisions; does not run on behalf of the session AI. JSON defaults to the tool. Takeover is only prompted when the benchmarks and proofs handed over in the log are qualified; the private node pass is not sufficient. This is the state according to the recorded proof, not the current project check; the takeover command checks the state before writing. The write command appears only when the project hook matches the runtime viewer and the log itself. No hooks, runtime/log differences or corrupt configurations are available: the page states the reason, does not provide a write pattern including for each question selection. Do not manually change the hook or raise the runtime to unlock the copy button.

Sample data is not needed to be viewed UI. The created one is used for quarantine testing; the handover instructions outside the package provide a specific open/stop command.

This is a test package UI OBS-2A/2B, using aggregated data in a separate directory. No runtime, hook, registry or window is used; no provider calls, no push/tag, no acceptance certificates. MRR is not a test condition OBS-2A.

Script builds get specified full commits via `git archive`, then reuses `tests/wf_wheel.py` on that output. Uncommitted changes to checkout do not go to the wheel. Only build after commits contain interfaces, data, module declarations in `pyproject.toml` and these scripts. Each time use a new package directory and test directory, which are outside of checkout.

```powershell
$Python = 'C:\Users\NUC\AppData\Local\Programs\Python\Python313\python.exe'
& $Python docs/obs2/tools/build_obs2.py --commit <SHA-40-ký-tự> --out D:\OneCrewRuns\obs2\pkg\<tên-gói-mới>
& $Python -I -X utf8 -B D:\OneCrewRuns\obs2\pkg\<tên-gói-mới>\verify\verify_obs2.py D:\OneCrewRuns\obs2\pkg\<tên-gói-mới> D:\OneCrewRuns\obs2\trial-<tên-mới>
```

Select Python paths that are usually real on the machine, avoiding Microsoft Store aliases when registry collation is needed with PowerShell: such aliases can shift `%LOCALAPPDATA%` to `Packages/.../LocalCache` even though the path string looks the same. The report records both the requested path, resolved path and interpreter; the hash only proves the observed interval of the correct file.

Verifier checks hash package/wheel/module, installs offline into new venv, compares installed import source and hash `direct_url.json`; creates two roots CODE and DOC with existing workflow/Control/receipt. CODE has an unsatisfactory assertion on candidates lacking content, finding, repair, new candidates checking, integrated checking and revision 2 pending approval. DOC creates text, keeps old checks and creates technical retests with new output not checked. This is the assertion and actor of the fixture, not the real provider or client project.

Then verifier opens the server of the installed wheel, reads `/api/task`, compares `detail.work` with CLI, opens the correct evidence, checks ledger/project with no bytes and the real registry hash remains unchanged; reopens must use the same instance. Measure 10 reads CODE/DOC, writes each time, p50 and max; each time must be ≤ 2 seconds on this small fixture, no large window performance impairment. Stops with URL + instance + PID + start time. Marker is outside the test window, in `trial-...\markers`. Results are in `verify-report.json`, `code-detail.json`, `doc-detail.json`; `manifest.json` and `SHA256SUMS` in the package. Results `pass` of this verifier cover only the above steps.

Reopen to view the interface using the default browser:

```powershell
powershell -ExecutionPolicy Bypass -File D:\OneCrewRuns\obs2\pkg\<tên-gói-mới>\verify\mo-trang-obs2.ps1 -Package D:\OneCrewRuns\obs2\pkg\<tên-gói-mới> -Work D:\OneCrewRuns\obs2\trial-<tên-mới>
powershell -ExecutionPolicy Bypass -File D:\OneCrewRuns\obs2\pkg\<tên-gói-mới>\verify\dung-trang-obs2.ps1 -Package D:\OneCrewRuns\obs2\pkg\<tên-gói-mới> -Work D:\OneCrewRuns\obs2\trial-<tên-mới>
```

Script pairs accept only the consolidated ledger created by the verifier, check version/hash/commit, then reuse the existing OBS-1 pair with the `viewer-pin.json` pin mechanism. Do not scan directories, do not stop by process name, do not point to the real ledger. Closing an unresponsive browser, approving or stopping a task; the script stops only the pinned viewer.

In the page, select CODE/DOC and then view the five tabs Overview, Solution, Change, Results & Verification, Progress. The check/fix sequence is in Results & Verification. Check the target and Vietnamese part names, the current version against the new proposal, the result/receipt, finding source is closed by check after editing and the new document output is not checked. Secret/project boundary continues to go through the existing read-only door. Missing testcase/actor/link, the display is undefined; check/finding does not self-repair, attempt does not self-repair.

Small verifier does not open Chrome/Edge or take a snapshot desktop/mobile.. The package `verify/tests/obs1_ux_harness.py`, `obs2_ux_harness.py` and the namespace are separated so that the external browser checks the harness of the snapshot. After the verifier has been reached, it is possible to run the separate browser check on the installed wheel:

```powershell
& $Python -I -X utf8 -B D:\OneCrewRuns\obs2\pkg\<tên-gói-mới>\verify\obs2_artifact_browser.py D:\OneCrewRuns\obs2\pkg\<tên-gói-mới> D:\OneCrewRuns\obs2\trial-<tên-mới>
```

Runner needs Chrome or Edge available, interactive check at 1280×720 and 390×844, write `trial-...\browser\browser-report.json` with Solution/Results image; no browser is considered qualified. Browser proof is written separately on wheel/package at handover; without that proof, do not call OBS2-T8 complete. Do not re-run full gate 2.2 just to try this UI.

Check entrypoint owner on wheel (only test refusal, keep AI session marker, do not record approval): `verify/check_owner_human.py <trial> <thư-mục-kết-quả-mới>`. Success means owner checked via fixture with label in source; actual owner action not considered checked.

Dev6 fixed column sorting for pending review, acceptance conditions, runtime binding, finding description, text evidence, initial plan labels, and multi-day axes. Negative control from wheel: use Python in venv test with `-I -X utf8 -B <gói>/verify/check_review_fixes.py <thư-mục-thử-mới>`. Script generates only aggregated data; fixture hook exists only in new projects, not registered in the real registry.

Dev7 closes dev6 review feedback: no empty copy frame when hooks are missing/misaligned; milestone-style plans with verdicts do not call unstarted items; truncated JSON findings still have descriptions; initial plans have separate content. Test DOM from wheel using Python venv trial: `-I -B -X utf8 <gói>/verify/check_unbound_browser.py <thư-mục-mới>`. Verification kit using new project/ledger is only proposed, not approved; check missing/other-runtime/other-state/bound on desktop and mobile.

Dev8 closes dev7 review. (1) Binding the hook while the page is open without new events: at the next reading, the "What you need" tab updates itself (without binding, there are no write commands, copy buttons or copy notifications; re-binding only shows current commands), holds tasks, tabs and reading positions; clicks copy on the drawing card before the command change data does not copy has expired. (2) The milestone plan has verdict, check or run, including failed verdict, no longer shows "Not started"; state clearly states the milestone has not reached and milestone is waiting for verdict; acceptance conditions are unchanged. Check DOM change the binding between sessions from wheel using Python venv test: `-I -B -X utf8 <gói>/verify/check_binding_live.py <thư-mục-mới>` (each case self-confirms the precondition: initially mounted hook, command and copy notification; missing hook / different runtime / different window on desktop and mobile; two more real-time shifts read slowly when changing tasks).

Dev9 closes P3 focus of dev8 review: after copying (successful or failed) focus stays on the right button of the right choice in the right tag; node no longer (loss binding, change copy) is about the title of the tag, the no longer card is about the task title; the copying result is late, not pulling the focus or the reading position back to the old place. Ca `focus-desktop`/`focus-mobile` in `verify/check_binding_live.py` uses a controlled pseudo-clipboard (headless for real clipboards).

Dev10 closes P2 of dev9 review: if a single copy is no longer the current one (a newer copy exists, task changed even when rolling back, binding lost, or current data changed version/command/card) and the browser returns a late result, the page does not attempt a fallback copy, does not update the new copy notification, does not pull focus or read position. The current copy remains as before: success; if rejected, attempt a fallback copy; if fallback also fails, report clearly for manual copy. Clipboard operations sent to the browser are irreversible. Cases `late-desktop`/`late-mobile` in `verify/check_binding_live.py` use fake clipboard and log every fallback copy; each case creates a new P3 fix (fixture author, not the owner's command) to test version change cases; the ledger changes only in those fixes.
