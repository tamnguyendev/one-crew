<a id="nhắc-tách-phiên"></a>

# Separate session reminder

The longer the session, the bigger the context. The model's cache only holds for a while; returning after an overdue break requires the entire context to be recorded from scratch, which is much more expensive. `hook prompt` prompts you at the right time to open a new session. It prompts only, never blocks.

<a id="khi-nào-có-lời-nhắc"></a>

## When there is a prompt

All three things:

- you type directly into the session (messages from other sessions and app notifications are not prompted);
- sessions are following a approved plan or have stopped waiting for you;
- read the Claude Code session log (`transcript_path` given by the Claude Code hook).

This hook was installed by `onecrew init` in the project (item `hook prompt`). The full-machine hook (`hook user install`) only considers commands and fixes files, without this prompt.

<a id="ba-loại-lời-nhắc"></a>

## Three types of reminders

| Type | When | What to say |
|---|---|---|
| `idle` | large context and last turn of AI older than caching term | next session will record the entire context; new session should be opened |
| `big` | Large context | should open new session |
| `boundary` | approved plan, a newly reached milestone, or enough milestones to be accepted, and over-floor context | suitable place to open a new session |

Each turn at most one prompt, in the order `idle`, `big`, `boundary`. Each stage switch only one prompt. Each session at most 3 prompts. Each prompt writes a line `reminded` (rule `split_session:<loại>`) in `.onecrew/violations.jsonl`, not the text you type.

The prompt goes into context for AI and thanks to AI tells you a short line; AI may not follow.

<a id="mang-việc-sang-phiên-mới"></a>

## Bringing the job to the new session

Available command prompts:

```
onecrew continue <plan>
```

The command is read-only: it prints the continuation package of the plan from the ledger. Add `--project` and `--state-root` if a new session does not auto-detect them. Open a new session, paste that package (or ask AI to run the command), then proceed. OneCrew does not automatically open, close, or change sessions.

<a id="ngữ-cảnh-lớn-đo-thế-nào"></a>

## How does "big context" measure

Take the last turn of AI in the session log: total token read in, write cache and read cache. Read only the last 512 KB of the file. Cannot read, no turns are seen in that paragraph, or the session has just compressed (compact) after that turn is silent.

<a id="chỉnh-ngưỡng-hoặc-tắt"></a>

## Adjust threshold or turn off

Create file `<sổ>\plans\tach-phien.json`:

```json
{"tokens": 200000, "ttl_seconds": 3600, "boundary_tokens": 60000, "max_reminders": 3, "off": false}
```

| Locking | Meaning | Defaults |
|---|---|---|
| `tokens` | context from this level is large | 200000 |
| `ttl_seconds` | caching limit, in seconds | 3600 |
| `boundary_tokens` | flooring to suggest at stage transition | 60000 |
| `max_reminders` | the most number of reminders per session | 3 |
| `off` | `true` is disabled | false |

Missing keys and values other than nonnegative integers use the default. If the file is corrupt, every setting reverts to its default. Disable with `{"off": true}`.

<a id="giới-hạn"></a>

## Limitations

- A change to the Claude Code transcript format can suppress reminders until the reader is updated.
- The one-hour default is an estimate from one field observation. Adjust `ttl_seconds` to fit your environment.
- Only prompt when you type; a background session without your type is never prompted.
- The reminder counter is in `.onecrew/hook-state.json`, this file holds the last 20 sessions.
