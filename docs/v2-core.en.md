<a id="lõi-v2-và-gói-cài-đặt-onecrew-22-bước-g1"></a>

# The v2 core and installation package (OneCrew 2.2, step G1)

A sentence: `pip install` a wheel is a command `onecrew plan | verdict | hook` that runs on Windows and Linux, without checkout; section v1 (job, work, delivery, etc.) still runs from checkout as before.

<a id="lõi-là-gì-có-trong-wheel"></a>

## What is the core (included in the wheel)

| Team | Module | What to do |
|---|---|---|
| Ledger | `ledger`, `snapshots`, `specs` | SQLite, blob, hash; schema remains unchanged |
| Read Budget | `budget_core` | `local_current`, `current`, `remaining`, `group`, `shared`, `cancellation_status` (previously located in `budget`, `goal_budget`, `delivery_store`) |
| Get Jobs | `task_intake`, `model_preferences`, `routing` | `submit` write line `tasks` + event `task.submitted`; v2 use it to create plan anchor task (only `audit` mode) |
| Independent reviewer | `independence` | `NATIVE_REVIEWERS`, `independence()` (previously located in `qc_gate`) |
| Contract/Check | `work_contract`, `qc_intake` | `argv_value`, `git`, `locate`, `_commit` |
| v2 | `onecrew.v2.*` and `onecrew.v2.verifiers.*` | plan, gate, hook, verdict, report, lint, step0, `claude_cli` (find Claude CLI + default model), `cli` (router) |

The correct list is in `[tool.setuptools] py-modules` in `pyproject.toml`. `tests/test_g1_core.py` check: all imports (including lazy imports in functions) of the module in the list point to the list; no v1-only modules are included; each import module is unique to a directory that only contains them.

<a id="v1-only-là-gì-không-có-trong-wheel"></a>

## What is v1-only (not in wheel)

All remaining modules of `onecrew/`: `workflow`, `owned*`, `delivery*`, `solution_*`, `native_*`, `android_*`, `runner`, `supervisor`, `host`, `qc_gate`, `learning`, `budget`, `goal_budget`, `cli` (full router)... They import the core; the core **does not** import them. Moving from v1 to core: v1 `import`s names from core (single source, no copy): `budget`/`goal_budget`/`delivery_store` ← `budget_core`; `qc_gate` ← `independence`; `learning.outcomes` and `budget_policy.recommend`/default constants ← `task_intake`; `owned_intake.submit` = `task_intake.submit` with v1 extensions (work contract, native/QC/Android, delivery sub, attached to solution). `onecrew/v2/changes.py` (hook of v2 gate into v1 solution flow) renames to `onecrew/solution_changes.py`.

<a id="lệnh-onecrew-của-wheel"></a>

## Wheel `onecrew` command

`onecrew = onecrew.console:main` (from turn 10, declare in `[project.scripts]` of `pyproject.toml`; wheel writes this entry correctly from 2.2.0.dev18, previous wheels write `onecrew.v2.cli:main`, executable ignores wrapping UTF-8): squeeze stdout/stderr to UTF-8 and run `onecrew.v2.cli:main`, only three groups `plan`, `verdict`, `hook`; other group reports errors and only about `onecrew_cli.py`. Checkout keeps router full (`onecrew/cli.py`), shares `route` function of `onecrew/v2/cli.py` for three groups v2.

<a id="tìm-claude-cli-và-model-mặc-định"></a>

## Find Claude CLI and default model

`onecrew/v2/claude_cli.py` is the only place:
- `cli_argv`: `shutil.which('claude')` on PATH of the filter environment; if not found, try operating system — Windows: `~\.local\bin\claude.exe`, `~\.claude\local\claude.exe`, `%APPDATA%\npm\claude.cmd|exe` (and `NPM_CONFIG_PREFIX`); Linux/macOS: `~/.local/bin/claude`, `~/.claude/local/claude`, `$NPM_CONFIG_PREFIX/bin/claude`, `~/.npm-global/bin/claude`, `/usr/local/bin`, `/opt/homebrew/bin`, `/usr/bin`. Failed to list all found.
- `DEFAULT_MODEL` (value is in `claude_cli.py`, not elsewhere), overwritten with the environment variable `ONECREW_DEFAULT_MODEL`. `plan advise` (without `--model`) and `advisor.advise` use it. The model of the reviewer each landmark is still specified by the contract.

## Build wheel

At root of checkout (need network to pip retrieve `setuptools`):

```bash
python -m pip wheel --no-deps -w dist .
python -m venv /tmp/v && /tmp/v/bin/pip install dist/onecrew-2.2.0.dev3-py3-none-any.whl
/tmp/v/bin/onecrew --help
```

The current version is `2.2.0.dev3` (not a release number). No CI, PyPI (step G3) available.

<a id="chạy-v1-từ-checkout"></a>

## Run v1 from checkout

```bash
python onecrew_cli.py --project <repo> job submit ...     # hoặc: python -m onecrew ...
```

`onecrew_cli.py` keeps router full v1 + v2. Command `onecrew-entry-mcp` is no longer in wheel; run `python -m onecrew.mcp_entry` from checkout.

<a id="từ-220dev1-g2"></a>

## From 2.2.0.dev1 (G2)

- `onecrew init`, `onecrew doctor`, `onecrew owner approve|accept|enforce|record` are in wheel (module `install`, `owner_cli`, `messages`, `where`); one page guide in English: `docs/README.en.md`.
- The rule template is package data (`onecrew/templates/owner-rules.{vi,en}.md`, copy at `examples/`); `plan rules init` read from wheel.
- Hooks written by `init` call the installed `onecrew` file directly; the project comes from `CLAUDE_PROJECT_DIR`, and the ledger from `<project>/.onecrew/config.json`. `hook install --print` from a checkout still records the checkout path.
