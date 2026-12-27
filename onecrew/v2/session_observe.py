"""User-level Claude observations. A session binds to one project and plan: a registered project, or its own project with an exported active plan.

The binding lives outside all checkouts. Only a bound event gets a filtered payload.
Tool calls append to a private outbox. At the end of a turn (or via hook sync) the
outbox is imported into the ledger. Replaying a batch after a crash is idempotent.

The install key (S7 review P2-1, P2-1b, P2-2) is a guard against naive and accidental forging, NOT a security boundary.
`hook user install --observe` mints a random key per settings file, puts it in the handler's arguments (`hook observe --install-key <key>`) and keeps
its hash in OneCrew's machine state (where.observation_keys_file). observe() and flush() do nothing without a key whose hash is there, and every
outbox line carries an HMAC made with the key. That stops what a careless or naive caller does: `hook observe` / `hook sync` run by hand, `python -c`,
a script, `python -m onecrew.v2.hook_cli`, `onecrew_cli.py`, importlib, an in-process observe() call without the key, a line appended to the outbox.
It does NOT stop a determined AI that runs as the same OS account, which can still forge rows: it can replace the check in its own Python process,
point LOCALAPPDATA at a folder (even under .onecrew/scratch) holding its own key file and a copy of the project registry, strip CLAUDE* in a script
and call install.user_hook('install', <its own settings>, observe=True) to mint a key, build the settings path at run time to read the key (the
shell check only sees commands that name the file; the user hook does not judge Read), or read it from the command line of a running hook process.
What bounds the harm is elsewhere and holds for forged rows too: every session row is labelled "Ghi nhận trong phiên Claude (chưa xác thực)", and no
session row can clear the "Bản sửa chưa rõ nguồn lời chủ" warning (goal_history), approve, accept or record a verdict.
CLAUDE_CODE_ENTRYPOINT (input_source) is a label of how the host says it was started, not proof of who typed: the desktop app also reports
claude-desktop for prompts it sends itself (scheduled tasks, session_send).
"""
import datetime as dt
import hashlib
import hmac
import itertools
import json
import os
import re
import time
import uuid
from pathlib import Path

from . import exchange, giao_viec, hook_cli, where

SESSION_SOURCE = 'claude_session'
# Keep the historical observation keys so that links and replay IDs remain stable.
SESSION_INPUT_LABELS = dict.fromkeys(('owner_prompt', 'owner_choice'), 'Ghi nhận trong phiên Claude (chưa xác thực)')
MACHINE_SOURCE = 'claude_machine'
MACHINE_LABEL = 'Máy gửi trong phiên Claude'


def input_label(record):
    if record.get('source') == MACHINE_SOURCE:
        return MACHINE_LABEL
    return SESSION_INPUT_LABELS[record['observation']]

OBSERVE_EVENTS = ('SessionStart', 'UserPromptSubmit', 'PreToolUse', 'PostToolUse', 'PostToolUseFailure',
                  'SubagentStart', 'SubagentStop', 'Stop', 'SessionEnd')

# The masking of what is said (TRAODOI) lives in the shared door of the exchange records; these names stay here as the same objects.
_masked = exchange.masked
SECRET_MASKS = exchange.SECRET_MASKS
_clean = exchange.clean


def _digest(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


# ---- the install key (P2-1): only the handler OneCrew installed carries it --------------------------------------------------------------------
KEY_FLAG = '--install-key'
KEY_MIN = 32
# P2-4: only a prompt typed in an interactive session can later be cited as the owner's words. Absent = older hosts and the test fixtures.
INTERACTIVE_ENTRYPOINTS = frozenset(('cli', 'claude-desktop'))


def key_id(key):
    """The hash of an install key, as the key file keeps it (never the key itself)."""
    return hashlib.sha256(b'onecrew-observation-key\0' + key.encode('utf-8')).hexdigest()


def registered_keys():
    """{settings file (normal form): key id} of every observation handler `hook user install --observe` wrote; {} when unreadable."""
    try:
        value = json.loads(where.observation_keys_file().read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    installs = value.get('installs') if isinstance(value, dict) else None
    return {k: v for k, v in installs.items() if isinstance(k, str) and isinstance(v, str)} if isinstance(installs, dict) else {}


def accepted(key):
    """The key id when `key` is the key of an installed observation handler, else None."""
    if not isinstance(key, str) or len(key) < KEY_MIN: return None
    wanted = key_id(key)
    return wanted if any(hmac.compare_digest(wanted, known) for known in registered_keys().values()) else None


def _seal(item, key):
    body = json.dumps(item, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    return hmac.new(key.encode('utf-8'), body, hashlib.sha256).hexdigest()


def sealed(item, key):
    """The outbox form of one row: the row, the id of the key that wrote it, and an HMAC over both made with that key."""
    item = dict(item, kid=key_id(key))
    return dict(item, mac=_seal(item, key))


def input_source(entrypoint=None):
    """SESSION_SOURCE for a prompt or answer of an interactive session (CLAUDE_CODE_ENTRYPOINT cli, claude-desktop, or absent), MACHINE_SOURCE for
    every other entrypoint (sdk-cli = `claude -p`, sdk-ts, sdk-py, scheduled runs, anything new)."""
    value = os.environ.get('CLAUDE_CODE_ENTRYPOINT') if entrypoint is None else entrypoint
    return SESSION_SOURCE if not value or value in INTERACTIVE_ENTRYPOINTS else MACHINE_SOURCE


def _sessions():
    return where.default_state_root() / 'claude-session-bindings'


def bindings():
    result = []
    for path in _sessions().glob('*.json'):
        try:
            result.append(json.loads(path.read_text(encoding='utf-8')))
        except (ValueError, OSError):
            continue
    return result


def _active(project, state_root):
    copy = hook_cli.state_copy(state_root, project)
    if copy is None: return None
    plan, error = hook_cli.load_plan(copy)
    if error or plan.get('status') != 'approved' or not plan.get('anchor_task'): return None
    return {'project': os.path.normcase(str(Path(project).resolve())), 'state_root': os.path.normcase(str(Path(state_root).resolve())),
            'plan': plan['plan'], 'anchor': plan['anchor'], 'task': plan['anchor_task'], 'revision': plan['revision']}


# QSWT: what the two copies of one export must agree on before the project copy of an unregistered project is believed
EXPORT_KEYS = ('plan', 'revision', 'plan_sha', 'anchor', 'anchor_task', 'project')


def _exported(folder):
    """QSWT: the active target of a project that is NOT in the registry (a worktree nobody ran init in), from its exported active plan; else None.
    The project copy only names a ledger: it must be the default one or one the registry already holds, and that ledger must keep its own copy of
    this very project that says the same. Reads only. For the session's own project (and its previous target), never a place a call only reaches."""
    try:
        root = Path(folder).resolve()
        here = os.path.normcase(str(root))
        projects = where._read_registry(where.registry_file())
        if here in projects: return None
        plan, error = hook_cli.load_plan(root / '.onecrew' / hook_cli.FILE)
        if error or os.path.normcase(str(Path(plan['project']).resolve())) != here: return None
        state_root = os.path.normcase(str(Path(plan['state_root']).resolve()))
        known = {os.path.normcase(str(Path(value).resolve())) for value in (where.default_state_root(), *projects.values())}
        if state_root not in known: return None
        copy = hook_cli.state_copy(state_root, root)
        if copy is None: return None
        kept, error = hook_cli.load_plan(copy)
        if error or any(plan.get(k) != kept.get(k) for k in EXPORT_KEYS) or hook_cli.tampered(plan, kept): return None
        return _active(root, state_root)
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _session_export(folder, projects):
    """QSWT: _exported of the session's own folder or of a parent of it inside its repository, nearest first; None when one of them is registered."""
    try:
        folders = where.repository_dirs(folder)
    except (OSError, ValueError):
        return None
    if any(os.path.normcase(str(d)) in projects for d in folders): return None
    return next(filter(None, map(_exported, folders)), None)


def _targets(event):
    """([the active target of every registered project this call reaches], the active target of the session's own project or None).
    QSAT: the session's own project is the registered project of CLAUDE_PROJECT_DIR when it has an active plan (a `cd` that persists in the
    session's shell moves the hook process directory, not the project Claude was started in); else the SESSION place of candidate_dirs (the hook
    process directory). Both are looked up in the owner profile's registry, never in a .onecrew folder of the working directory.
    QSWT: only when the session's own project (CLAUDE_PROJECT_DIR, else the hook process directory) is not in the registry, its exported active
    plan is looked up (_exported); a place the call only reaches never is."""
    # Use the owner profile's project registry and the external export. A plan
    # or config planted in a tool's working directory cannot select a ledger.
    projects = where._read_registry(where.registry_file())
    places = hook_cli.candidate_dirs(None, event, session_dir=event['cwd'])
    targets, own = {}, None
    for place, role in places:
        for directory in where.repository_dirs(place):
            key = os.path.normcase(str(directory))
            if key in projects and key not in targets:
                targets[key] = _active(key, projects[key])
                if role == hook_cli.SESSION: own = targets[key]
                break
    declared = os.environ.get('CLAUDE_PROJECT_DIR')
    started = None
    if declared:
        try:
            folders = where.repository_dirs(declared)
        except (OSError, ValueError):
            folders = []
        key = next((k for k in (os.path.normcase(str(d)) for d in folders) if k in projects), None)
        started = (targets[key] if key in targets else _active(key, projects[key])) if key else None
        if started: own = started
    if not started:        # QSWT: the same order for an unregistered one: CLAUDE_PROJECT_DIR, else the SESSION place (never a cwd or limited one)
        session_place = next((place for place, role in places if role == hook_cli.SESSION), None)
        exported = _session_export(declared, projects) if declared else (_session_export(session_place, projects) if session_place else None)
        if exported: own = exported
    return [target for target in targets.values() if target], own


def _binding(event, session):
    folder = _sessions()
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / (_digest(event['session_id']) + '.json')
    with hook_cli.appending(path.with_suffix('.lock'), wait=0.25, required=True):
        try:
            prior = json.loads(path.read_text(encoding='utf-8'))
        except FileNotFoundError:
            prior = {}
        if prior.get('ambiguous'): return None      # any record marked ambiguous stays so, an older release's (no cause) included (giu-ban-ghi-cu)
        previous = prior.get('target')
        candidates, own = _targets(event)
        # QSAT D3: when the session's own project is registered and has an active plan, that plan alone is the candidate; the projects the call
        # only reaches (a Read, an Edit, a shell command in another repository) add no identity. A plan switch in the session's project still
        # makes the session ambiguous (previous below), and a session outside every registered project keeps the earlier rule.
        if own: candidates = [own]
        if previous and not any(t['task'] == previous['task'] and t['state_root'] == previous['state_root'] for t in candidates):
            registered = where.registered_state_root(previous['project'])
            current = (_active(previous['project'], registered)
                       if registered and os.path.normcase(str(registered.resolve())) == previous['state_root'] else None)
            if (prior.get('reason') == 'exported active plan'        # QSWT: only a target the export lookup bound, of a project still unregistered
                    and os.path.normcase(str(Path(previous['project']).resolve())) not in where._read_registry(where.registry_file())):
                current = _exported(previous['project'])
                if current and os.path.normcase(str(Path(current['state_root']).resolve())) != os.path.normcase(str(Path(previous['state_root']).resolve())):
                    current = None
            if current: candidates.append(current)
        reached = {(t['state_root'], t['project'], t['task']) for t in candidates}
        identities = set(reached)
        if previous: identities.add((previous['state_root'], previous['project'], previous['task']))
        ambiguous = len(identities) > 1
        target = candidates[0] if candidates and not ambiguous else None
        record = {'session': session, 'target': target, 'ambiguous': ambiguous,
                  'status': 'bound' if target else 'unbound',
                  'reason': 'registered active plan' if target else ('multiple plans' if ambiguous else 'no active target')}
        if target and os.path.normcase(str(Path(target['project']).resolve())) not in where._read_registry(where.registry_file()):     # QSWT D4
            record['reason'] = 'exported active plan'
        if ambiguous:       # QSAT D4: a record written by this release says why, so it stays apart from an older release's record
            record['cause'] = 'plan_changed' if len({identity[1] for identity in identities}) == 1 else 'places'
        if record != prior:
            from .install import write_text
            write_text(path, json.dumps(record, ensure_ascii=False))
        return target


# QSAT: the short field each hand-over tool already has, kept as the row's one-line summary (PreToolUse only). The app's send_message has none.
SUMMARY_FIELDS = {'Agent': 'description', 'Task': 'description', 'SendMessage': 'summary', 'mcp__ccd_session__start_session': 'title'}


def _rows(event, session, target):
    name = event['hook_event_name']
    tool = _clean(event.get('tool_name'), 120)
    tool_id = _clean(event.get('tool_use_id'), 200)
    inputs = event.get('tool_input') or {}
    base = {'session': session, 'cwd': _clean(event.get('cwd'), 1024), 'project': target['project'], 'plan': target['plan'],
            'revision': target['revision'], 'anchor': target['anchor'], 'task': target['task'], 'hook': name,
            'recorded_at': dt.datetime.now(dt.timezone.utc).isoformat(), 'tool': tool, 'tool_use_id': tool_id,
            'agent_id': _clean(event.get('agent_id'), 200), 'agent_type': _clean(event.get('agent_type'), 120)}
    # P2-4: an allowlist. Print mode (sdk-cli), the SDKs and scheduled runs are machine input, not words typed in a session.
    source_of_input = input_source()

    def row(kind, source='host', **values):
        # A tool call has a stable identity even if the host retries it.
        identity = [session, base['agent_id'], tool_id, name, kind, values.get('question_index')]
        return dict(base, observation=kind, source=source,
                    spool_id=_digest(json.dumps(identity)) if tool_id else uuid.uuid4().hex, **values)

    if name == 'UserPromptSubmit':
        # a message the app delivers is an exchange (_exchanges), never words typed in the session
        if isinstance(event.get('prompt'), str) and not _app_message(event['prompt']):
            yield row('owner_prompt', source_of_input, text=_clean(event['prompt'], None))
    elif tool == 'AskUserQuestion' and name in ('PreToolUse', 'PostToolUse'):
        response = event.get('tool_response')
        answers = response.get('answers') if isinstance(response, dict) else None
        for i, q in enumerate(inputs.get('questions') or []):
            if not isinstance(q, dict) or not isinstance(q.get('question'), str): continue
            question = q['question']
            link = _digest(json.dumps([session, base['agent_id'], tool_id, i])) if tool_id else None
            if name == 'PreToolUse':
                options = [_clean(o.get('label'), 500) for o in q.get('options', []) if isinstance(o, dict)]
                yield row('ai_question', 'ai_claim', question_index=i, question_id=link, text=_clean(question, 2000), options=options)
            elif isinstance(answers, dict) and isinstance(answers.get(question), str):
                yield row('owner_choice', source_of_input, question_index=i, question_id=link, text=_clean(answers[question], 2000))
    elif name == 'PostToolUse' and tool in hook_cli.SHELL_TOOLS and inputs.get('run_in_background') is True:
        yield row('background_shell', label=_clean(inputs.get('description'), 160))
    elif name == 'PostToolUse' and tool in ('Write', 'Edit', 'NotebookEdit'):
        # Only the destination of a completed file edit, never its content or tool output.
        path = inputs.get('file_path') if tool != 'NotebookEdit' else inputs.get('notebook_path')
        if isinstance(path, str) and path and isinstance(event.get('cwd'), str):
            location = Path(os.path.normpath(os.path.join(event['cwd'], path)))
            if location.is_absolute() and not location.is_relative_to(target['project']):
                yield row('external_artifact', label=_clean(str(location), 1024))
                return
        yield row('tool_call')
    elif name == 'PreToolUse' and tool in giao_viec.TOOLS:
        # QSAT D1/D2: one short line of a hand-over, from the field the tool already has; masked and capped, never the prompt or message itself
        field = SUMMARY_FIELDS.get(tool)
        raw = inputs.get(field) if field and isinstance(inputs, dict) else None
        summary = _clean(raw, 160) if isinstance(raw, str) and raw.strip() else None
        # QLMAU: which delegation template, and which version of it, was in force (None: its header says none)
        yield row('tool_call', template='mau-giao-viec', template_version=giao_viec.delegation_version(target['state_root']),
                  **({'summary': summary} if summary else {}))
    else:
        yield row({'SubagentStart': 'subagent_start', 'SubagentStop': 'subagent_stop',
                   'SessionStart': 'session_start', 'SessionEnd': 'session_end', 'Stop': 'turn_end'}.get(name, 'tool_call'))


# ---- TRAODOI: what the agents tell each other --------------------------------------------------------------------------------------------------
# One record per exchange, in its own event kind, with words no single tool owns (a Codex or Kiro writer later fills the same fields):
# schema, source, session, direction, from/to {role, id, name}, keys, observed_at, text, cut_from, label; what only Claude names is under `host`.
# direction: delegate (given to a sub-agent), return (its reply), send (to another or a new session), receive (from one), internal (no text: it
# only joins two keys). Records that share a key belong to one exchange.
EXCHANGE = 'exchange'                  # the observation of an outbox line that flush() writes as EXCHANGE_KIND, never as hook.observed
EXCHANGE_KIND = exchange.KIND
EXCHANGE_CUT = exchange.CUT
MASK_WINDOW = exchange.MASK_WINDOW
WRITER = exchange.Writer('claude', vendor='claude')       # source 'claude' as since TRAODOI: the door fills source and vendor from this
# PreToolUse: tool -> (direction, the fields that hold the text, first one wins)
_SENDS = {'Agent': ('delegate', ('prompt',)), 'Task': ('delegate', ('prompt',)), 'SendMessage': ('send', ('message', 'content')),
          'mcp__ccd_session__start_session': ('send', ('prompt',)), 'mcp__ccd_session_mgmt__send_message': ('send', ('message',))}
_CROSS_SESSION = re.compile(r'<cross-session-message((?:\s+[\w-]+="[^"]*")*)\s*>')


def _short(value, limit):
    """A name or identifier: masked, then cut; None when there is none."""
    return _masked(value)[0].strip()[:limit] or None


def _party(role, ident=None, name=None):
    """A party as the shared door takes it: the words as they are (the door masks and cuts them), None for what is not text."""
    return {'role': role, 'id': ident if isinstance(ident, str) else None, 'name': name if isinstance(name, str) else None}


# The two tags the app opens a prompt with when it delivers a message: a background task's notification and another session's message. A prompt
# that OPENS with one of them is an exchange, never owner words. Every other prompt, one that opens with <system-reminder> included, stays the
# owner's words (owner_prompt), but the forms SUALOI adds below. This is a deliberate choice: only a prompt that opens with exactly the app's
# wrapper becomes an exchange, so words typed in the session are never taken from the owner because they quote one further down.
_APP_TAGS = ('task-notification', 'cross-session-message')
_OPENING_TAG = re.compile('[' + chr(0xFEFF) + r' \t\r\n]*<([\w-]+)(?=[\s/>]|$)')      # only a byte-order mark and blank space may stand before the tag


# SUALOI: the other messages the app or another agent delivers, as seen in real sessions (D2: only these forms; any other opening stays the
# owner's). After any number of the app's <system-reminder> blocks (they hold the notes of a started session) comes ONE of: an app event or a
# teammate's message as one whole block with nothing after it, an app notice "[Cross-session ...", or the first message of a session that another
# session started. Words typed after a reminder or after an event, and words that quote these marks further down, stay the owner's.
_APP_EVENTS = ('side-sessions-event', 'ci-monitor-event', 'agent-message')
_APP_HEADS = ('[Cross-session ', 'Background (from the session that started this one):', 'Task (from the session that started this one):')
_BLANK = chr(0xFEFF) + ' \t\r\n'
_REMINDER = re.compile(r'<system-reminder>.*?</system-reminder>', re.S)
_EVENT = re.compile(r'<(' + '|'.join(_APP_EVENTS) + r')(?=[\s>])[^>]*>.*?</\1>', re.S)       # one whole block, to its first closing tag


def _app_message(prompt):
    """(kind, the text to record) when the prompt is a message the app or another agent delivers; None for every other prompt. kind is an
    _APP_TAGS tag (the prompt from it on), an _APP_EVENTS tag (the whole prompt, reminders and all; an agent-message from its tag on) or 'app'
    for an _APP_HEADS opening (from it on)."""
    if not isinstance(prompt, str): return None
    found = _OPENING_TAG.match(prompt)
    if found and found.group(1) in _APP_TAGS: return found.group(1), prompt[found.start(1) - 1:]
    rest = prompt.lstrip(_BLANK)
    while (block := _REMINDER.match(rest)) is not None: rest = rest[block.end():].lstrip(_BLANK)
    if rest.startswith(_APP_HEADS): return 'app', rest
    event = _EVENT.match(rest)
    if event is None or rest[event.end():].strip(_BLANK): return None       # no app event, or words typed after it: the owner's
    return event.group(1), rest if event.group(1) == 'agent-message' else prompt


def _tagged(text, tag):
    found = re.search(f'<{tag}>(.*?)</{tag}>', text, re.S)
    return found.group(1).strip() if found else None


def _keys(**named):
    """The keys that join records, made from each identifier AS IT IS (it is not exchange content; masking or cutting it could make two calls
    one): a short plain identifier that no mask would change is kept, any other becomes the SHA-256 of the whole of it."""
    return [f'claude:{kind}:' + (value if re.fullmatch(r'[A-Za-z0-9_-]{1,200}', value) and _masked(value)[0] == value
                                 else 'sha256:' + hashlib.sha256(value.encode('utf-8', 'surrogatepass')).hexdigest())
            for kind, value in named.items() if isinstance(value, str) and value]


def _last_words(event):
    """The last assistant text of the session's transcript (only its tail is read), for a Stop event that carries no last_assistant_message;
    None when the path is not a session log of a Claude folder, cannot be read, or holds no assistant text."""
    path = event.get('transcript_path')
    if not isinstance(path, str): return None
    try:
        from . import diagnostics
        target = Path(path)
        if not any(diagnostics._inside(target, folder / 'projects') is None for folder in hook_cli.claude_folders()): return None
        with target.open('rb') as stream:
            stream.seek(max(0, target.stat().st_size - 400000))
            lines = stream.read().decode('utf-8', 'replace').splitlines()
    except (OSError, ValueError):
        return None
    for line in reversed(lines):
        try:
            row = json.loads(line)
        except ValueError:
            continue
        message = row.get('message') if isinstance(row, dict) and row.get('type') == 'assistant' else None
        content = message.get('content') if isinstance(message, dict) else None
        if not isinstance(content, list): continue
        texts = [block['text'] for block in content
                 if isinstance(block, dict) and block.get('type') == 'text' and isinstance(block.get('text'), str)]
        if any(text.strip() for text in texts): return '\n'.join(texts)
    return None


def _exchange_found(event):
    """(direction, from, to, keys, text, label) of the exchange one hook event shows, all still unmasked but the parties and keys; else None."""
    name, tool, call = event['hook_event_name'], event.get('tool_name'), event.get('tool_use_id')
    inputs = event.get('tool_input') if isinstance(event.get('tool_input'), dict) else {}
    agent = event.get('agent_id')
    caller = _party('subagent', agent, event.get('agent_type')) if agent else _party('lead')
    if name == 'PreToolUse' and tool in _SENDS:
        direction, fields = _SENDS[tool]
        text = next((inputs[f] for f in fields if isinstance(inputs.get(f), str) and inputs[f].strip()), None)
        if text is None: return None
        if direction == 'delegate':
            label = inputs.get('description')
            receiver = _party('subagent', name=label or inputs.get('subagent_type'))
        elif tool == 'mcp__ccd_session__start_session':
            label = inputs.get('title')
            receiver = _party('new_session', name=label)
        else:
            label = inputs.get('summary')
            to = inputs.get('session_id') if tool != 'SendMessage' else inputs.get('to') or inputs.get('recipient')
            receiver = _party('lead' if to == 'main' else 'session', to)
        return direction, caller, receiver, _keys(call=call), text, label
    if name == 'PostToolUse' and tool in ('Agent', 'Task'):
        response = event.get('tool_response') if isinstance(event.get('tool_response'), dict) else {}
        child, content = response.get('agentId'), response.get('content')
        if isinstance(content, list):
            content = '\n'.join(c['text'] for c in content if isinstance(c, dict) and isinstance(c.get('text'), str))
        # a background launch answers with the prompt and no reply: only its two identifiers are kept
        reply = content if isinstance(content, str) and response.get('status') != 'async_launched' else ''
        if not reply.strip():
            if not (isinstance(child, str) and child): return None
            reply = ''
        return 'return' if reply else 'internal', _party('subagent', child), caller, _keys(call=call, agent=child), reply, inputs.get('description')
    if name == 'SubagentStop':
        text = event.get('last_assistant_message')
        if not (isinstance(text, str) and text.strip()): return None
        return 'return', _party('subagent', agent, event.get('agent_type')), _party('lead'), _keys(agent=agent), text, None
    if name == 'Stop':
        text = event.get('last_assistant_message')
        if not (isinstance(text, str) and text.strip()): text = _last_words(event)
        if not text: return None
        who = event.get('session_id')
        return 'return', _party('session', who), _party('lead'), _keys(session=who), text, None
    message = _app_message(event.get('prompt')) if name == 'UserPromptSubmit' else None
    if not message: return None
    wrapper, head = message
    if wrapper == 'agent-message':                              # a teammate in the same session
        sender = re.match(r'<agent-message\s[^>]*?\bfrom="([^"]*)"', head)
        return 'receive', _party('subagent', sender.group(1) if sender else None), _party('lead'), [], head, None
    if wrapper == 'app' or wrapper in _APP_EVENTS:              # the app: a started session's notes or brief, an event, a notice
        return 'receive', _party('session'), _party('lead'), [], head, None
    if wrapper == 'cross-session-message':
        opening = _CROSS_SESSION.match(head)
        sender = dict(re.findall(r'([\w-]+)="([^"]*)"', opening.group(1))) if opening else {}
        body = head[opening.end():] if opening else head
        text = ''.join(body.rsplit('</cross-session-message>', 1)).strip()       # what follows the closing tag is kept too
        return 'receive', _party('session', sender.get('from'), sender.get('from-name')), _party('lead'), [], text, None
    start, end = head.find('<result>'), head.rfind('</result>')
    result = head[start + len('<result>'):end].strip() if 0 <= start < end else ''
    outer = head[:start] if result else head                    # a result may quote these tags: the identifiers are read before it
    task, summary = _tagged(outer, 'task-id'), _tagged(outer, 'summary')
    keys = _keys(call=_tagged(outer, 'tool-use-id'), agent=task)
    return 'return', _party('subagent', task), _party('lead'), keys, result or summary or head, summary


def _exchanges(event, session, target):
    """The outbox rows of the exchange one hook event shows (none or one). The shared door (exchange.prepare) masks the text first and only then
    cuts it to EXCHANGE_CUT, so no unmasked text and no half of a secret reaches the outbox; cut_from is the length of the masked text when it
    was cut (approximate for a text longer than MASK_WINDOW). The row is the door's record plus the target the session is bound to."""
    found = _exchange_found(event)
    if not found: return []
    direction, sender, receiver, keys, text, label = found
    name, call = event['hook_event_name'], _short(event.get('tool_use_id'), 200)
    word = lambda value: value if isinstance(value, str) else None
    # from the whole identifiers, as the keys: cut ones would make the second of two long calls look like a replay, and drop it
    once = [word(event.get('agent_id')), word(event.get('tool_use_id')), name, EXCHANGE, direction] if call else None
    if name == 'Stop': once = [word(event.get('session_id')), name, EXCHANGE, direction, hashlib.sha256(text.encode('utf-8', 'surrogatepass')).hexdigest()]
    if not keys:
        one = uuid.uuid4().hex
        keys, once = [f'claude:one:{one}'], [one]
    fields = {'session': session, 'direction': direction, 'from': sender, 'to': receiver, 'keys': keys, 'text': text, 'label': word(label),
              'host': {'hook': name, 'tool': word(event.get('tool_name')), 'tool_use_id': word(event.get('tool_use_id')),
                       'agent_id': word(event.get('agent_id')), 'agent_type': word(event.get('agent_type'))}, 'once': once}
    try:
        record = exchange.prepare(WRITER, fields)
    except exchange.Refused:
        return []
    return [dict(record, observation=EXCHANGE, project=target['project'], plan=target['plan'], revision=target['revision'],
                 anchor=target['anchor'], task=target['task'])]


# ---- TRANGTHAT: the tokens of the session ---------------------------------------------------------------------------------------------------
USAGE = 'usage'                  # the observation of an outbox line that flush() writes as USAGE_KIND, never as hook.observed
USAGE_KIND = 'hook.usage'


def _usage(event, session, target):
    """The outbox row of the tokens the session's log holds so far (a total, not a difference); none when there is no log, it cannot be read
    or records no usage. A log past the read limit, or not read in time, gives a row with no tokens, so that an earlier total is not shown as the last one. The
    adapter table reads the log; nothing else of it is kept. The hook is never stopped by it."""
    path = event.get('transcript_path')
    if not isinstance(path, str) or not path: return []
    try:
        from . import adapters
        began = time.monotonic()
        found = adapters.read_usage(path)
        if not found:
            slow = time.monotonic() - began >= adapters.READ_SECONDS * 0.9          # the wait may end a timer tick early
            if not slow and os.path.getsize(path) <= adapters.LOG_LIMIT: return []
            found = {'model': None, 'tokens': None}
        return [{'observation': USAGE, 'session': session, 'model': _short(found['model'], 120) if found['model'] else None,
                 'tokens': found['tokens'], 'unit': 'tokens', 'recorded_at': dt.datetime.now(dt.timezone.utc).isoformat(),
                 'spool_id': uuid.uuid4().hex, 'project': target['project'], 'plan': target['plan'], 'revision': target['revision'],
                 'anchor': target['anchor'], 'task': target['task']}]
    except Exception:
        return []


def _outbox(project, state_root):
    return Path(state_root) / 'claude-observations' / _digest(os.path.normcase(str(Path(project).resolve())))


def observe(event, key=None):
    """Record one hook event. `key`: the install key the handler carries (`hook observe --install-key <key>`); without an accepted key nothing is
    read, bound or written, and nothing is said."""
    if not accepted(key): return
    session = _clean(event.get('session_id'), 200)
    if not session or event.get('hook_event_name') not in OBSERVE_EVENTS: return
    event = dict(event, cwd=str(Path.cwd()))
    target = _binding(event, session)
    if not target: return
    if event['hook_event_name'] == 'PostToolUse':
        from . import owner_results
        owner_results.hook(dict(target, anchor_task=target['task']), target['project'], event)
    rows = list(_rows(event, session, target)) + _exchanges(event, session, target)
    if event['hook_event_name'] in ('Stop', 'SessionEnd'): rows += _usage(event, session, target)
    if not rows: return
    folder = _outbox(target['project'], target['state_root'])
    folder.mkdir(parents=True, exist_ok=True)
    with hook_cli.appending(folder / 'append.lock', wait=0.25, required=True):
        with (folder / 'pending.jsonl').open('a+b') as stream:
            if stream.tell():
                stream.seek(-1, os.SEEK_END)
                if stream.read(1) != b'\n': stream.write(b'\n')  # isolate a partial append left by an interrupted hook
            for item in rows: stream.write((json.dumps(sealed(item, key), ensure_ascii=False) + '\n').encode('utf-8'))
    if event['hook_event_name'] in ('Stop', 'SessionEnd'):
        from ..ledger import Ledger
        flush(Ledger(target['project'], target['state_root']), key)


TARGET_FIELDS = ('project', 'plan', 'revision', 'anchor', 'task')      # where an outbox row was bound; the door's record does not name them
HELD_FLUSHES = 20     # a line that names another installed key is put back at most this many times, then dropped (its signature cannot be checked here)
# SONAP: the Stop hook has 10 s. flush stops between chunks once FLUSH_SECONDS have passed and resumes a partial batch from its side file
# <batch>.done; the index of the dedup query below is created inside its own INDEX_SECONDS (rolled back when late: nothing is imported then).
FLUSH_SECONDS = 6
INDEX_SECONDS = 4
INDEX_STEPS = 1000    # SQLite virtual machine steps between two looks at the clock while the index is built
CHUNK = 64
SPOOL_INDEX = 'events_spool_id'
INDEX_SQL = f"CREATE INDEX IF NOT EXISTS {SPOOL_INDEX} ON events(task_id, kind, json_extract(payload, '$.spool_id'))"
DEDUP_SQL = "SELECT 1 FROM events WHERE task_id=? AND kind=? AND json_extract(payload,'$.spool_id')=?"    # the same expression: it uses the index
_clock = time.monotonic


def _opened(line, key, mine, known):
    """(row, held): the row of an outbox line sealed with `key`, else None. held is the line to put back (with its count raised) when it names
    another installed key that has not imported it yet, else None (the line is rejected)."""
    try:
        r = json.loads(line)
    except ValueError:
        return None, None
    if not isinstance(r, dict): return None, None
    held = r.pop('held', 0)               # outside the signature: only the flushes that put the line back add it
    if r.get('kid') != mine:
        if not (isinstance(r.get('kid'), str) and r['kid'] in known) or not isinstance(held, int) or isinstance(held, bool) or not 0 <= held < HELD_FLUSHES:
            return None, None
        return None, (json.dumps(dict(r, held=held + 1), ensure_ascii=False) + '\n').encode('utf-8')
    mac = r.pop('mac', None)
    if not isinstance(mac, str) or not hmac.compare_digest(mac, _seal(r, key)): return None, False
    r.pop('kid')
    return r, False


def _spool_index(ledger, deadline):
    """Create the index of DEDUP_SQL in a short write transaction of its own. False when it could not be built before `deadline`: the
    transaction is rolled back, so the ledger is unchanged."""
    import sqlite3
    with ledger.transaction() as conn:              # once it exists, no write lock is taken for it
        if conn is not None and conn.execute("SELECT 1 FROM sqlite_master WHERE type='index' AND name=?", (SPOOL_INDEX,)).fetchone(): return True
    try:
        with ledger.transaction(write=True) as conn:
            if conn.execute("SELECT 1 FROM sqlite_master WHERE type='index' AND name=?", (SPOOL_INDEX,)).fetchone(): return True
            conn.set_progress_handler(lambda: 1 if _clock() > deadline else 0, INDEX_STEPS)
            try:
                conn.execute(INDEX_SQL)
            finally:
                conn.set_progress_handler(None, 0)      # never interrupt a later statement on this connection
    except sqlite3.OperationalError as error:
        if 'interrupt' in str(error).lower(): return False
        raise
    return True


def _put_back(folder, lines):
    """Append lines of another installed handler (another settings file) to pending.jsonl, where that handler's flush finds them."""
    if not lines: return
    with hook_cli.appending(folder / 'append.lock', wait=0.25, required=True):
        with (folder / 'pending.jsonl').open('a+b') as stream:
            if stream.tell():
                stream.seek(-1, os.SEEK_END)
                if stream.read(1) != b'\n': stream.write(b'\n')
            stream.writelines(lines)


def _side(batch):
    return batch.with_suffix('.done')


def _resume(batch):
    """(byte offset already imported, damaged so far) from the side file of `batch`; (0, False) without a readable one."""
    try:
        value = json.loads(_side(batch).read_text(encoding='utf-8'))
        offset, damaged = value['offset'], value['damaged']
        if isinstance(offset, int) and not isinstance(offset, bool) and offset >= 0 and isinstance(damaged, bool): return offset, damaged
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return 0, False


def _write_side(batch, offset, damaged):
    """The side file, written atomically (a temporary file, then a replace)."""
    temp = batch.with_suffix('.done.part')
    temp.write_text(json.dumps({'offset': offset, 'damaged': damaged}), encoding='utf-8')
    os.replace(temp, _side(batch))


def _import_line(ledger, conn, line, key, mine, known, held):
    """One outbox line inside the chunk's transaction: 1 when a row was written, 0 when not (already there, or a line of another installed
    handler, which goes to `held`), None when the line is damaged."""
    from . import namespaces, plan
    r, other = _opened(line, key, mine, known)
    if r is None:
        if other: held.append(other)
        return 0 if other else None
    try:
        anchor = namespaces.resolve(ledger, conn, r['anchor'])
        if not anchor or anchor['id'] != r['task'] or r['project'] != ledger.project_path:
            raise ValueError('Observation target mismatch')
        spool_id = r['spool_id']
        if r.get('observation') in SESSION_INPUT_LABELS and r.get('source') != MACHINE_SOURCE:
            r['source'] = SESSION_SOURCE  # also covers a sealed row in the older 'owner' spelling (unsealed lines never get here)
    except (ValueError, KeyError, TypeError):
        return None
    kind = 'hook.observed'
    if r.get('observation') == EXCHANGE:
        del r['observation']
        target = {k: r.pop(k) for k in TARGET_FIELDS if k in r}
        try:             # the shared door checks the line, as it would one it prepared itself
            return int(exchange.write(ledger, conn, anchor['id'], r, target))
        except exchange.Refused:
            return None
    if r.get('observation') == USAGE:      # TRANGTHAT: its own kind, without the target it was bound by
        kind = USAGE_KIND
        for field in ('observation', *TARGET_FIELDS): r.pop(field, None)
    if conn.execute(DEDUP_SQL, (anchor['id'], kind, spool_id)).fetchone(): return 0
    plan.emit(ledger, conn, anchor['id'], kind, r)
    return 1


def flush(ledger, key=None):
    """Import the outbox of this ledger's project. `key`: as for observe(); without an accepted key nothing is moved or imported (0).
    SONAP: the import stops between chunks once FLUSH_SECONDS have passed (the rest waits for the next flush); returns the rows imported."""
    start = _clock()
    deadline = start + FLUSH_SECONDS
    mine = accepted(key)
    if not mine: return 0
    known = set(registered_keys().values())
    folder = _outbox(ledger.project, ledger.state_root)
    if not folder.is_dir(): return 0
    imported = 0
    # A second drainer leaves the batch to the first. Appenders only wait for
    # the rename, never for SQLite. A crash leaves a replayable batch on disk.
    with hook_cli.appending(folder / 'import.lock', wait=0.05, required=True):
        for side in [*folder.glob('*.done'), *folder.glob('*.done.part')]:      # left by a death after its batch ended, or by a 2.5.0.dev38 flush
            if not (folder / (side.name.split('.')[0] + '.batch')).exists(): side.unlink(missing_ok=True)
        if not (folder / 'pending.jsonl').exists() and not any(folder.glob('*.batch')): return 0
        if not _spool_index(ledger, min(start + INDEX_SECONDS, deadline)): return 0     # late: the ledger is unchanged, the outbox waits
        with hook_cli.appending(folder / 'append.lock', wait=0.25, required=True):
            pending = folder / 'pending.jsonl'
            if pending.exists(): pending.rename(folder / (uuid.uuid4().hex + '.batch'))
        for batch in sorted(folder.glob('*.batch'), key=lambda p: p.stat().st_mtime_ns):
            offset, damaged = _resume(batch)
            with batch.open('rb') as stream:
                stream.seek(offset)
                while True:
                    if _clock() >= deadline: return imported         # the batch and its side file wait for the next flush
                    lines = list(itertools.islice(stream, CHUNK))
                    if not lines: break
                    held = []
                    with ledger.transaction(write=True) as conn:
                        for line in lines:
                            done = _import_line(ledger, conn, line, key, mine, known, held)
                            if done is None: damaged = True
                            else: imported += done
                    offset += sum(len(line) for line in lines)
                    # held lines go back before the side file moves past them; a death in between puts them back twice, and the
                    # other handler's dedup by spool_id keeps one event
                    _put_back(folder, held)
                    _write_side(batch, offset, damaged)
            # the side file only held the offset: it goes with its batch (a .rejected batch is whole, and old readers count *.rejected)
            if damaged: batch.rename(batch.with_suffix('.rejected'))
            else: batch.unlink()
            _side(batch).unlink(missing_ok=True)
    return imported
