<a id="worker-codex-kiro-và-claude"></a>

# Codex, Kiro and Claude workers

`onecrew provider doctor --json` checks CLI/version and the status of authentication. No models are called, and no personal information/tokens are printed. Native Windows is supported: Codex 0.160.0, Kiro 2.28.0/2.29.0/2.30.0, Claude Code 2.1.286. The value CLI/OS needs to be verified again. Full access is not enabled automatically. Kiro updates itself (13/10/2026: 2.29.0 → 2.30.0 over several minutes). The unverified versions are blocked until `scripts/verify_kiro_cli.py` provides evidence (flag CLI, agent not using tools, model, at least one call that meets the correct argv/parser of the adapter) is recorded in `docs/kiro-cli-<version>-evidence.json`. Tasks that are running but have CLI changed will stop at `Provider capability changed`.

Profile workflow has optional fields `provider`: `codex` (default), `kiro`, `claude`; `model` must be provider. All three adapters have run the actual artifact workflow. Claude Code 2.1.286 uses the completed subscription, transfers checkpoints to Codex to complete tasks and pass Docker gates; private cancellation confirms the stopped process. [Evidence Claude](claude-live-evidence.json) records exactly 3 managed calls for both trials, no retry. Signs in with Claude Code, does not send keys to chat. Adapter Claude does not manually switch to paid API.

Log in to Claude Desktop/the unauthenticated Claude Code worker browser CLI. `provider doctor claude --json` show the `executable` and `login_argv` paths to avoid logging in to the wrong installation. For the current native, run PowerShell:

```powershell
& "$env:USERPROFILE\.local\bin\claude.exe" auth login --claudeai
.\onecrew.ps1 provider doctor claude --json
```

Complete the authentication step in your browser and wait for terminal to tell you if it's successful. Doctor must have `authenticated=true`, `subscription_auth=true`, `available=true` before running the worker. This is a login proof, not a live thi/cancel authentication. Do not copy credential Desktop to the ledger or send tokens to chat.

Kiro uses its own agents in worker IO, `tools: []`, `allowedTools: []`, `resources: []`, `mcpServers: {}`, `includeMcpJson: false`, empty hooks; CLI validate config before launch. According to [configuration reference by Kiro](https://kiro.dev/docs/custom-agents/configuration-reference/), tools and MCP are separate configurations. Models are checked against CLI to block implicit fallback to default model. V2 streams are checked for terminal success, truncation and tool calls, then parsed JSON. Quotas are written according to metering credits if CLI pays; context usage is not taken as the remaining credits.

Claude uses empty `--restricted --tools "" --permission-mode dontAsk`, strict MCP, disabled hooks/skills and no session saving. [Claude's priority order settings](https://code.claude.com/docs/en/settings) still has managed settings; live trial uses additional safe mode, strict settings and filtered environment API credentials. Header version and auth status do not prove all runtime capability; evidence only applies to runtime instances.

<a id="credential-cho-advisorreviewer-claude-cli-hotfix-23-230dev11-có-trong-24-từ-240dev6"></a>

## Credential for advisor/reviewer Claude CLI (hotfix 2.3 `2.3.0.dev11`, included in 2.4 from `2.4.0.dev6`)

The Claude CLI call of advisor (`plan advise`) and reviewer (destination `verifier.type: reviewer`, `provider: claude`) runs in filtered check environment (no variable `ANTHROPIC_*`, `PYTHON*`, `GIT_*`...), so before this hotfix can only use subscription login that CLI is holding; key set in terminal not to CLI. Now the host specifies for each call:

| How to choose | `subscription` (default) | `api` |
|---|---|---|
| Contracts, advisors | `"advisor": {"provider": "claude", "model": "...", "auth": "subscription"}` or drop field | `"auth": "api"` |
| Contract, reviewer | `"config": {"provider": "claude", "model": "...", "criteria": [...]}` | add `"auth": "api"` |
| Command Line | `onecrew plan advise P1` | `onecrew plan advise P1 --auth api` (override contract) |
| Credential | login of CLI (`claude auth login --claudeai`, see above) | `ANTHROPIC_API_KEY` in the environment of the process `onecrew` (set in the terminal running the command, for that command only) |

Rules:
- Key points to the Claude process CLI of the selected call `api`. The general check environment, project check command (`verifier.type: command`), proof attachment environment, receipt, event, blob and command line never have key; receipt and event write only `auth: api|subscription`.
- Key missing when selecting `api`: inconclusive result type `credential_missing`, variable name reason; not running CLI. Key rejected (401): error of CLI, inconclusive, correct call. Never try the other credential yourself (no fallback subscription → API with charge, and vice versa).
- From `2.4.0.dev6`: the key that the provider mirrors (error message 401 extracts x-api-key, stderr, stdout not JSON) is replaced by `[withheld]` before error writing, raw blob or problem line; `support bundle` also masks the key and assignment line `ANTHROPIC_API_KEY`.
- `api` only for `claude`. Codex/Kiro keeps its own login mechanism (`auth: api` with them denied at contract proposal).
- Engine native workers (`engine step`), `provider doctor`, quota feed and v1 streams remain subscription only; hotfixes do not change them.
- Unchecked with real API account in hotfix build (no permissions/budget): test uses CLI to assume that the key is/is not visible. The first run of real `api` by the host is missing proof; real CLI receives the key via `ANTHROPIC_API_KEY` according to the Claude Code document, and real `~/.claude/settings.json` (`--setting-sources user`) can change the way authentication is done (CLI, `apiKeyHelper`, `forceLoginMethod`, `env`).

<a id="đổi-worker-tại-checkpoint"></a>

## Change worker at checkpoint

```powershell
.\onecrew.ps1 --project D:\MyProject work status TASK-...
.\onecrew.ps1 --project D:\MyProject work switch TASK-... --revision <workflow_revision> --provider kiro --model claude-haiku-4.5
.\onecrew.ps1 --project D:\MyProject work run TASK-...
```

The switch command is an explicit decision of the local operator, binding the current workflow hash. Changes are only made after all attempts have settled and no pending output. If the worker is running, pause/cancel matches and reconcile; no writers are granted. Scope/checks/spec/counters/deadline remains the same; no native session provider is passed. Handoff uses snapshot + plan + published progress.

After parser error corrected, `work resume TASK-... --reuse-output` reprocess settled receipt, not re - call worker for that receipt. `resume` defaults to drop failure output to retry in granted ceiling. Not for resume/switch when old process has not been reconcile.

Evidence: [provider-evidence.json](provider-evidence.json). Kiro/Haiku complete routing JSON with 2 calls, approx. 0,0214884 credits; parser envelope initially corrected and reread receipt. Run Codex planner → Kiro implementation using a total of 2 calls, keeping deadline and dirty source bytes, verification pass but acceptance still pending. These articles have not verified mid-write handoffs, multiple entry validated or long soak. Trial Claude used the provided plan, checked four groups of behavior of the timesheet aggregator function and checked the documentation content after the handoff. Claude reported `num_turns=3` times in a managed call; token report was kept unchanged, not deducing the remaining subscription or quota. Cancellation only confirms the local process tree stops, does not refund or the request commitment on the server has been revoked.

Codex/Claude/Kiro as an entry can be used with local CLI `task connect`, `request list`, `work status/outputs`; only project and task ID are needed. Changing chats does not re - create tasks. Do not treat `--source` as authentic, and do not grant this CLI to artifact workers without tools. Set skill/agent separately for each host and verify interactive entry is still in incomplete P2.

Workers can use [tools qua core](worker-tools.en.md) when profile/grant is specified. Native tools of CLI are disabled; schema passes read/search/check requests to core, not shell/MCP hosts. Brokers have fixture and Docker evidence; live model-tool flow is not considered verified because the artifact adapter was ever run.
