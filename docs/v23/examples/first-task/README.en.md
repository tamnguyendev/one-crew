<a id="task-đầu-tiên-với-wiki-23-a1"></a>

# First task using the wiki (2.3-A1)

Objective: an engine node writes `a.txt` according to the conventions specified in the project wiki; checks `M1` of the node checking the results; the receipt of the run shows which knowledge packets have been assigned to the worker.

Just handover package (directory with `README.md`, `wheel\`, `verify\`, `examples\`, `docs\`) and, on Windows, Python 3.10+, Git and Windows PowerShell. This file is in `<gói>\examples\first-task\`; all relative paths in this file are from that directory and in the package (wiki guide: [`../../docs/HUONG-DAN-WIKI.vi.md`](../../HUONG-DAN-WIKI.en.md); checker stream: [`../../verify/scenario_a1.py`](../../tools/scenario_a1.py); README of the package: `../../README.md` (`../../README.md`, historical reference)).

| Files in this folder | What is the |
|---|---|
| `docs/wiki/rules.md` | Template for the wiki page: 2 items with the format (`a-value`, `no-two-lines`), and 1 note without any source information. In step 2, these items are added to the wiki page created by `onecrew init`. The value of `"revision": "HEAD"` is replaced by the full commit message. |
| `contract.json` | contract (plan `P1`): milestone `M1` is check by command `a.txt == "right"`. Contains `PYTHON_EXE`: step 3 replaced by Python of venv |
| `nodes.json` | node definition for `engine revise`: `C` write `a.txt` (pin `claude` / `claude-haiku-5-5`), `I` integrated (read only) |
| `fake-policy.json` | policy of `claude` dummy (part A only) |

<a id="hai-cách-chạy--đừng-nhầm"></a>

## Two ways to run — don't be mistaken

- Part A — rehearsal with a dummy `claude`. No model calls, no login required. Prove the following commands are correct and the path is: wiki → node → worker → receipt → check. The dummy `claude` always writes the exact value that item `a-value` says, so it doesn't prove a model understands the wiki. The result `9/9` of `verify_milestone.py` is also not proof that each step in this file is correct; proof for this file is `verify\first_task_drill.py` (the end of the file), which runs the PowerShell command blocks themselves here.
- **Part B — with real model.** Need Claude Code CLI subscription logged in (step 6B). Auto-rehearsals do not run this part; the commands after step 6B are the same as part A.

Each time trying a new `$work` (Part A and Part B use different folders, different PowerShell windows): `engine step` writes to ledger, cannot rerun on same ledger.

<a id="1-chuẩn-bị-biến-venv-cài-wheel"></a>

## 1. Preparation: turning, venv, setting wheel

PowerShell, in the same window until the end of the file. Fix the first three lines for your machine.

<!-- drill: prelude id=vars -->
```powershell
$py   = "C:\Users\NUC\AppData\Local\Programs\Python\Python313\python.exe"
$pkg  = "D:\duong-dan\goi-onecrew"
$work = "D:\OneCrewRuns\task dau tien thu"
$ex      = "$pkg\examples\first-task"
$venv    = "$work\venv"
$proj    = "$work\project mau"
$ledger  = "$work\so thu"
$onecrew = "$venv\Scripts\onecrew.exe"
```

<!-- drill: run id=venv -->
```powershell
New-Item -ItemType Directory -Force $work | Out-Null
& $py -m venv $venv
$wheel = (Get-ChildItem "$pkg\wheel\onecrew-*.whl").FullName
& "$venv\Scripts\python.exe" -I -m pip install --no-index --no-build-isolation $wheel
& $onecrew --help
& "$venv\Scripts\python.exe" -I -c "import importlib.metadata as m; print(m.version('onecrew'))"
```

Expected: `pip` says `Successfully installed onecrew-...`, `--help` lists group `wiki`, last line is version number of package.

<a id="2-repo-thử-bản-sao-không-phải-project-thật-onecrew-init-và-wiki"></a>

## 2. Repo tester (duplicate, not real project), `onecrew init` and wiki

Commit first with `a.txt` (`core.autocrlf false` so the test repo doesn't depend on your machine's downstream configuration). `.gitignore` ignores `.onecrew/` and `.claude/`: these two machine directories that `init` writes to.

<!-- drill: run id=repo -->
```powershell
New-Item -ItemType Directory -Force $proj | Out-Null
git -C $proj init -q
git -C $proj config user.name "task dau tien"
git -C $proj config user.email "task-dau-tien@localhost"
git -C $proj config core.autocrlf false
[IO.File]::WriteAllText("$proj\a.txt", "base`n")
[IO.File]::WriteAllText("$proj\.gitignore", ".onecrew/`n.claude/`n")
git -C $proj add .
git -C $proj commit -q -m "base"
```

`onecrew init` installs project: ledger, owner rules, `.onecrew\config.json`, Claude Code hook in `.claude\settings.local.json`, and **wiki**: if none exists, create framework `docs\wiki\` (`README.md` writing guide, `project.md` project context, `lessons.md` lessons); if exists, use as is. Init does not overwrite any file and does not commit. Exit code 0 means done; 1 means done but Claude CLI not logged in (Part A does not need it); 2 means nothing written (reason printed); 3 means done except wiki framework.

<!-- drill: run id=init -->
```powershell
& $onecrew init --project $proj --state-root $ledger --yes; $initCode = $LASTEXITCODE; $global:LASTEXITCODE = 0
"init: $initCode"
Get-ChildItem "$proj\docs\wiki" -Name
```

Expected: init prints the plan with `create the wiki skeleton in docs/wiki (README.md, project.md, lessons.md)`, then `init: 0` (or `1`), then those three filenames. The new wiki has no entries, so nothing is assigned to the worker:

<!-- drill: run id=wiki-empty -->
```powershell
& $onecrew --project $proj --state-root $ledger wiki pages
```

Expectations: 3 pages, each `"entries": []`, and `"problems": []`.

Add project conventions to wiki: template page `rules.md` extracts `a.txt` from a full commit (40 characters), so `"HEAD"` in the page is replaced with the commit just created; leave `HEAD` intact, then `wiki pages` gives error and the entry is just a clue.

<!-- drill: run id=wiki-page -->
```powershell
$sha = git -C $proj rev-parse HEAD
$page = [IO.File]::ReadAllText("$ex\docs\wiki\rules.md", [Text.Encoding]::UTF8).Replace('"revision": "HEAD"', '"revision": "' + $sha + '"')
[IO.File]::WriteAllText("$proj\docs\wiki\rules.md", $page, (New-Object Text.UTF8Encoding $false))
git -C $proj add docs
git -C $proj commit -q -m "wiki"
Select-String -Path "$proj\docs\wiki\rules.md" -Pattern '"revision"'
```

Expectations: two lines `"revision": "<40 ký tự hex>"`, no more `HEAD`.

See how wikis are read (read only):

<!-- drill: run id=wiki-pages -->
```powershell
& $onecrew --project $proj --state-root $ledger wiki pages
```

Expectations: 3 items, all in `rules.md` (`a-value` `verified`, `no-two-lines` `refuted`, a note `unverified`); three pages frame still `"entries": []`; `"problems": []`.

<a id="3-hợp-đồng-plan-p1"></a>

## 3. Contract (plan P1)

Copy `contract.json` to `$work`. Replace `PYTHON_EXE` with the Python code from venv. Check that `M1` is executed using the same Python interpreter. Verify the form, and then register version 1 of the plan. (Not yet reviewed.)

<!-- drill: run id=contract -->
```powershell
$vpy  = "$venv\Scripts\python.exe".Replace('\', '/')
$text = [IO.File]::ReadAllText("$ex\contract.json", [Text.Encoding]::UTF8).Replace('PYTHON_EXE', $vpy)
[IO.File]::WriteAllText("$work\contract.json", $text, (New-Object Text.UTF8Encoding $false))
& $onecrew --project $proj --state-root $ledger plan lint --file "$work\contract.json"
```

<!-- drill: run id=propose -->
```powershell
& $onecrew --project $proj --state-root $ledger plan propose P1 --file "$work\contract.json" --author "first-task-example" --workflow --capability namespaced-storage --capability root-budget --capability internal-plan --capability sequential-engine
```

Since `init` wrote owner rules (`<sổ>\plans\owner-rules.md`), approval step requires contract with `origin` (owner's original statement: who, when, what) and each item has `source`; contract template already has those two fields. Expectation: `lint: clean`; `propose` prints plan with `"status": "proposed"`. Contract grants `claude` authority to modify `a.txt` (and run check command); it **does not** grant `apply_to_project`: result is candidate in ledger, project's `a.txt` remains `base`.

<a id="4-chủ-sở-hữu-duyệt-plan"></a>

## 4. Owner approves plan

Read the decision page (read-only), then approve:

<!-- drill: run id=present -->
```powershell
& $onecrew --project $proj --state-root $ledger plan present P1
```

Approval is the **owner's** job: run the command below **in your own terminal**. The command is rejected in an AI session (with `CLAUDE_CODE_CHILD_SESSION` variable), by design; AI does not approve. If you are following this file in an AI session, stop here, run this block in your terminal (with the same variables as step 1), then continue from step 5.

<!-- drill: owner id=approve -->
```powershell
& $onecrew --project $proj --state-root $ledger owner approve P1 --reference "owner approves the first-task example"
```

Expectations: `"status": "approved"`.

<a id="5-định-nghĩa-node-và-gói-node-c-sẽ-nhận"></a>

## 5. Definition of the node and package C node will receive

<!-- drill: run id=revise -->
```powershell
& $onecrew --project $proj --state-root $ledger engine revise P1 --file "$ex\nodes.json"
```

<!-- drill: run id=show-package -->
```powershell
& $onecrew --project $proj --state-root $ledger wiki show --plan P1 --node C --text
```

Expected: `a-value` is `[sự thật · bắt buộc]` (`verified; applies`), `no-two-lines` is `[hướng đã loại]`, note `[đầu mối]`. This is a package viewed on the working tree; at real time the engine views the file in the node prompt.

<a id="6-chạy-node"></a>

## 6. Run node

<a id="6a-diễn-tập-đặt-claude-giả-lên-đầu-path-chỉ-trong-cửa-sổ-này"></a>

### 6A. Maneuver: put the dummy `claude` on top of the PATH (only in this window)

`claude` acts as a test double (`verify\onecrew_fake_claude.py`), without a model. Build its wheel, install it into **this test's venv** (do not install elsewhere), then place the venv `Scripts` directory at the front of the `PATH` **of this PowerShell window** — closing the window ends it, without affecting your machine's PATH or Claude Code configuration.

<!-- drill: run id=fake-install -->
```powershell
& $py -I "$pkg\verify\make_fake_claude_wheel.py" "$work\fake"
& "$venv\Scripts\python.exe" -I -m pip install --no-index --no-build-isolation "$work\fake\onecrew_fake_claude-0.1-py3-none-any.whl"
```

<!-- drill: prelude id=fake-env -->
```powershell
$env:PATH = "$venv\Scripts;" + $env:PATH
$env:ONECREW_FAKE_POLICY = "$ex\fake-policy.json"
$env:ONECREW_FAKE_LOG = "$work\fake.jsonl"
```

<!-- drill: run id=fake-check -->
```powershell
(Get-Command claude).Source
claude --version
```

Expected: `claude` point to `...\venv\Scripts\claude.exe` and print `2.1.286 (Claude Code)` (the number of copies the adapter requires; the dummy declares the correct number).

**If the header is not `claude.exe` in your `venv\Scripts`, stop, don't run 6.1.** Adapter finds `claude` on PATH and then `%USERPROFILE%\.local\bin\claude.exe`; if the machine has a real Claude Code but `claude` assumes no header PATH, `engine step` calls the real model via your subscription.

<a id="6b-với-model-thật-không-nằm-trong-diễn-tập-tự-động"></a>

### 6B. With real model (not in auto rehearsal)

Open a new PowerShell window (no dummy `claude` on PATH), redo steps 1–5 with another `$work` (e.g. `D:\OneCrewRuns\task dau tien that`), ignore 6A. Adapter (`onecrew\artifact_provider_core.py`) checks the first three things by itself and only runs when all three are correct; the fourth thing is account work. No fallback to paid API (variable `ANTHROPIC_*`, `OPENAI_*` is removed from worker environment):

1. Windows, and has the command `claude` on PATH (or `%USERPROFILE%\.local\bin\claude.exe`).
2. `claude --version` prints `2.1.286 (Claude Code)` correctly. Another copy is rejected by the adapter before running anything: `engine step` prints `"state": "held"` with `"reason": "claude: Pinned Windows CLI capability unavailable."` (exit code remains 0). This package does not install Claude Code, you installed it the same way you did.
3. Log in to your subscription in terminal: `claude auth login --claudeai`. `claude auth status --json` must have `"loggedIn": true` and `"authMethod"` either `claude.ai` or `oauth`. Desktop/browser only login is not sufficient.
4. The account must have access to the model pinned in `nodes.json`, `claude-haiku-5-5`. The adapter does not check availability or switch models automatically. Changing `provider` or `model` in that file changes the pin.

Check before running (do not call model):

<!-- drill: real id=real-check -->
```powershell
(Get-Command claude).Source
claude --version
claude auth status --json
```

The command `engine step` at 6.1 will call model 1 times for node `C` (and another time for node `I`). There is no information available regarding the time or stability of part B during this experiment. Each call is interrupted after 180 seconds (`execution_cap_seconds` in `nodes.json`).

<a id="61-chạy-node-c-xem-receipt-kiểm"></a>

### 6.1 Run C node, see receipt, check

<!-- drill: run id=step-c -->
```powershell
$out = (& $onecrew --project $proj --state-root $ledger engine step P1) -join "`n"
$out
$step = $out | ConvertFrom-Json
$receipt = Get-Content -Raw -Encoding UTF8 "$ledger\snapshots\blobs\$($step.receipt)" | ConvertFrom-Json
$receipt.knowledge | Select-Object delivered, chars, omitted_total, problems | Format-List
$receipt.knowledge_use | Select-Object used, violations, leads_used, must_unacknowledged, proves_semantics | Format-List
$package = Get-Content -Raw -Encoding UTF8 "$ledger\snapshots\blobs\$($receipt.knowledge.package)" | ConvertFrom-Json
$package.entries | ForEach-Object { "{0,-30} {1,-9} {2}" -f $_.id, $_.use, $_.applicability.state }
```

Receipt is file in ledger: `<sổ>\snapshots\blobs\<khóa>` (key printed in `receipt`). Read result:

- `knowledge.delivered`: assigned ids; `knowledge.package` is the package as the worker received it (endline: each item with usage `fact`/`rejected`/`lead`).
- `knowledge_use`: used/rejected worker declaration; empty `violations` meaning no ids outside the package; empty `proves_semantics` always `false`.
- True or false is determined by the node's check, not the declaration. Expected section A `used: a-value`, `violations` is empty; `a-value` is `fact`.

<!-- drill: run id=verify-c -->
```powershell
& $onecrew --project $proj --state-root $ledger engine verify P1 C
```

Expected: `"result": "pass"` at the end and check `M1` `pass` (check run `a.txt == "right"` on node candidate).

Node `I` is the built - in node (read only, not write file); run node to end node plan:

<!-- drill: run id=step-i -->
```powershell
& $onecrew --project $proj --state-root $ledger engine step P1
```

<!-- drill: run id=verify-i -->
```powershell
& $onecrew --project $proj --state-root $ledger engine verify P1 I
```

<!-- drill: run id=state -->
```powershell
& $onecrew --project $proj --state-root $ledger engine state P1 | Select-String '"state"|verification_result'
Get-Content "$proj\a.txt"
```

Expectations: Both nodes `verified` / `pass`; `a.txt` in the project remain `base` (the candidate is on the list; `engine handoff` is rejected because the contract does not grant `apply_to_project`). In section A, `Get-Content "$work\fake.jsonl"` contains exactly 2 rows: node `C` with `"how": "fact"`, and node `I` with `"how": "report"`.

<a id="7-khi-gặp-lỗi"></a>

## 7. When errors occur

| Signs | Common causes |
|---|---|
| `wiki pages` has `problems` revision | not replaced `HEAD` with full commit (step 2) or commit before replacement |
| `init` print `Nothing was changed` and code 2 | `.onecrew\config.json` cannot be read, or `wiki.paths` the specified directory is not accessible (link, file, outside the repository): Please correct it according to the text printed in the “init” line. |
| `owner approve refused: ... AI tool session` | run in session AI; run in owner terminal |
| `engine step` print `"state": "held"` and `"reason": "claude: ..."` (escape code 0) | `claude` not copy `2.1.286` or unsigned subscription: conditions 2–3 of 6B |
| `engine step` tells node to be held for required knowledge | item `must` over the package ceiling; see `docs\HUONG-DAN-WIKI.vi.md` §3 |
| `plan propose` says plan `P1` already exists | old window already has `P1` (top rework `$work`): use new `$work` for each try |

<a id="diễn-tập-tự-động-phần-a"></a>

## Rehearsal (Part A)

`verify\first_task_drill.py` takes PowerShell command blocks from this file itself, runs them on a temporary directory (spaced path, new venv, separate TEMP/APPDATA, dummy `claude`) and writes each command, exit code and main output to a JSON file. Step 4 (`owner approve`) in session AI is replaced by fixture browsing on the temporary and specified as step instead; running in the terminal of the owner, the command in this file runs verbatim. Instructions: `../../README.md` (`../../README.md`, historical reference) (first task item).

<!-- drill: show id=drill-cmd -->
```powershell
& $py -I "$pkg\verify\first_task_drill.py" $pkg "D:\OneCrewRuns\task dau tien drill"
```

Then read `first-task-drill-log.json` in that directory (`result` must be `pass`). The rehearsal only proves part A.
