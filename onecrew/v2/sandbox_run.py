"""PHANCONG part A: `onecrew sandbox run <PLAN> --backend <name>` runs ONE lead session of an approved plan with an assignment block inside a
sandbox, through the pinned backend interface below (D18, D20). Part A ships no backend: the real one is its own contract (it only adds
onecrew/v2/sandbox_<name>.py, which calls register_backend when it is imported). Without a usable backend the run is refused
`sandbox_unavailable` before any process starts and before any copy is made.

The run copies the project's tracked files into a folder under the state root, places the guide as CLAUDE.local.md and the roles as
.claude/agents/<name>.md, gives the lead the general rules through --append-system-prompt-file (outside the work folder, read-only), and reads
the lead's stream-json from outside the sandbox (D5): every write to a lead file is an assignment.changed event, every helper call an
assignment.call and, exactly once, an assignment.call_done (status, report LENGTH, usage; never the report text, D19). The words themselves
(the lead's delegation, a role's report, every result line, the lead's text, a role's text and the steps of the lead and of each role) go only through
the shared exchange gate (L0, HOITHOAI: Talk), whole and masked. The run holds the time, usage and model limits itself (D6: it stops the lead), reads
the stream until the lead exits (or is silent IDLE_TAIL seconds after a result that left nothing pending), ends a turn by the three-condition rule
(every task_started has its task_notification, a result follows the last close, no owner message is pending) applied to the LAST result (SUALOI), records the start and end role sets,
and keeps CLAUDE.local.md, doi-vai.md and untracked role files out of the diff it brings back.
"""
import datetime as dt
import difflib
import hashlib
import importlib
import json
import os
import re
import shutil
import subprocess
import threading
import time
import uuid
from pathlib import Path
from typing import Callable, Iterator, Mapping, Optional, Protocol

from ..ledger import LedgerError
from . import assignment, authority, exchange, plan as plans

LEAD_ARGV = ('claude', '-p')
ALIASES = ('opus', 'sonnet', 'haiku')
MAX_TEXT = 4000                 # the lead's last text kept in the ledger
TAIL_WAIT = 30                  # seconds the run waits for the lead to go once it exited or was stopped
IDLE_TAIL = 60                  # HOITHOAI D10: silence after a result with no role pending, then the lead stops


# ---- the pinned interface (D18, D20) ----------------------------------------------------------------------------------------------------

class LeadProcess(Protocol):
    def lines(self) -> Iterator[str]: ...                          # stdout, one stream-json line at a time (text, no newline); ends with the process
    def write(self, text: str) -> None: ...                        # the lead's stdin; part A never calls it (kept for part B)
    def stop(self) -> None: ...                                    # stop the lead and every process it started
    def wait(self, timeout: Optional[float]) -> Optional[int]: ...  # exit code, None while it still runs after `timeout`


class SandboxSession(Protocol):
    def launch(self, argv: list, env: Mapping[str, str], limit_s: Optional[float]) -> LeadProcess: ...
    def fetch(self, into: Path) -> None: ...                        # copy the work folder back into `into` (plain files, no links)
    def close(self) -> None: ...                                   # remove the sandbox; may be called more than once


class SandboxBackend(Protocol):
    def available(self) -> Optional[str]: ...                      # None = usable; a text = why not (it goes into sandbox_unavailable)
    def open(self, workdir: Path, readonly_files: Mapping[str, Path]) -> SandboxSession: ...
    # workdir: the copy with CLAUDE.local.md, .claude/agents and the project files; readonly_files: name -> file (the general rules), placed
    # read-only OUTSIDE the work folder; an argv word "{ro:<name>}" is replaced by that file's path inside the sandbox.


REGISTRY: dict = {}


def register_backend(name: str, factory: Callable[[], SandboxBackend]) -> None:
    """A backend module (onecrew/v2/sandbox_<name>.py) calls this when it is imported."""
    if not isinstance(name, str) or not name.isidentifier() or not callable(factory): raise ValueError('register_backend(name, factory): a name and a factory.')
    REGISTRY[name] = factory


class Unavailable(LedgerError):
    """sandbox_unavailable: no process was started and no copy was made."""


def backend(name):
    """The backend `--backend <name>` names, or Unavailable: the module onecrew.v2.sandbox_<name> is imported (it registers the name), the name
    must be registered, and its available() must return None."""
    if not name: raise Unavailable('sandbox_unavailable: no --backend was given; part A has no sandbox of its own (the real one is its own contract).')
    if not str(name).isidentifier(): raise Unavailable(f'sandbox_unavailable: {name!r} is not a backend name.')
    try:
        importlib.import_module(f'{__package__}.sandbox_{name}')
    except ImportError as error:
        if name not in REGISTRY: raise Unavailable(f'sandbox_unavailable: backend {name} is unknown ({error}).') from error
    if name not in REGISTRY: raise Unavailable(f'sandbox_unavailable: backend {name} did not register itself.')
    chosen = REGISTRY[name]()
    reason = chosen.available()
    if reason is not None: raise Unavailable(f'sandbox_unavailable: {reason}')
    return chosen


# ---- the general rules the lead receives -----------------------------------------------------------------------------------------------

RULES = '''# OneCrew rules for this run (read-only; you cannot change them)

You are the lead of this task. Finish the task; then end your turn with a short summary of what you did and what you changed in the roles.

Scope: change only these files of the project: {owned}. Never push, tag or publish. The limits on time, usage and models are held from outside:
when one is reached the run is stopped.

Your guide is CLAUDE.local.md and your helpers are the roles in .claude/agents/. You may edit CLAUDE.local.md, and you may add or edit roles.

Where roles go: write every NEW role and every EDITED role in the file doi-vai.md at the root of the work folder, never under .claude/
(Claude Code refuses writes under .claude/agents, measured 8/12/2026). For each one write a section:

    ## vai <name>
    lý do: <one line: why you added or changed it>
    model: <model id, if not the lead's>
    <the role's text>

A role file is not reloaded in the middle of a session: a role you add or edit now is not known by its name in this session. Call a new or
edited role through the general-purpose helper, with a description that opens "vai <name>:" (name in a-z, 0-9 and -) and the role's text at the
start of the prompt. A role of the approved set that you did not change is called by its own name.

Never run a role in the background (no run_in_background): call one role at a time and wait for its report before you go on.

Models you may give a helper: {models}.
'''


def rules_text(contract, block):
    models = assignment.allowed_models(block)
    return RULES.format(owned=', '.join(contract['scope']['owned']), models=', '.join(models) if models else 'the lead\'s own model')


def task_text(contract):
    """The lead's task (the -p text): the contract's goal, its must items, its non-goals. No key, no path of this machine."""
    lines = [f'Task: {contract["title"]}', '', contract['understanding']['restated_goal'], '', 'Must:']
    lines += [f'- {i["id"]}: {i["title"]}' for i in contract['items'] if i['tier'] == 'must']
    if contract['non_goals']: lines += ['', 'Not in this task:'] + [f'- {g}' for g in contract['non_goals']]
    return '\n'.join(lines)


def lead_argv(contract, block, model=None):
    argv = [*LEAD_ARGV, task_text(contract), '--output-format', 'stream-json', '--verbose', '--append-system-prompt-file', '{ro:rules}',
            '--permission-mode', 'bypassPermissions']
    if block.get('max_usd'): argv += ['--max-budget-usd', f'{block["max_usd"]:g}']
    if model: argv += ['--model', model]
    return argv


# ---- what the lead and its roles tell each other (L0), through the shared exchange gate

# L0: this module's one writer; D13: it keeps whole texts (masked, stored by sha256)
WRITER = exchange.Writer('sandbox_run', vendor='anthropic', token_unit='tokens', whole=True)
RUN_CAP = 64_000_000            # D13: bytes of whole texts one run may store; past it a row keeps its head
ROW_CAP = 2000                  # D13/I11: text and step rows a run may write, then counted (left_out); delegations, reports, results always written
HANDBACK = '[Subagent hand-back]'


def unwrapped(text):
    """The report inside the harness's "[Subagent hand-back]" frame (the lines after "The report follows:", indented by two, up to the
    agentId/usage trailer); a text without the frame is returned as it is."""
    if not isinstance(text, str) or not text.startswith(HANDBACK): return text
    head, mark, body = text.partition('The report follows:\n')
    if not mark: return ''
    for stop in ('\nagentId: ', '\n<usage>'):
        body = body.split(stop, 1)[0]
    return '\n'.join(line[2:] if line.startswith('  ') else line for line in body.split('\n')).strip()


def _blocks_text(content):
    """The text of a tool_result's content: a string, or the text blocks of a list."""
    if isinstance(content, str): return content
    return '\n'.join(b['text'] for b in content if isinstance(b, dict) and b.get('type') == 'text' and isinstance(b.get('text'), str)) if isinstance(content, list) else ''


def _keyed(text):
    """The scrubber of a backend that gives the run a key but cannot take it out of a text: it fails, so Talk.hide lets nothing through."""
    raise LookupError('the backend gives a key it cannot scrub')


class Talk:
    """The writer of a run's exchange records (the lead's words and steps, its delegations, the roles' words, steps and reports), one per run. Nothing here
    decides anything about the run: a record the door refuses, or a write that fails, is counted in `refused` and the run goes on."""

    def __init__(self, ledger, task_id, run, scrub=None):
        self.ledger, self.task_id, self.run, self.scrub, self.refused = ledger, task_id, run, scrub, []
        self.room, self.rows, self.left_out = exchange.Room(RUN_CAP), 0, 0

    def hide(self, value):
        """The run's own Claude key out of one text, verbatim, before the gate's masks; a scrubber that fails lets nothing of the text through."""
        if self.scrub is None or not isinstance(value, str): return value
        try:
            return str(self.scrub(value))
        except Exception:
            return '[withheld]'

    def say(self, direction, key, sender, receiver, text, *, model=None, when=None, spent=None, host=None, capped=False):
        if not isinstance(text, str) or not text.strip(): return
        if capped and self.rows >= ROW_CAP:      # D13/I11: only texts and steps count
            self.left_out += 1
            return
        hide = self.hide           # every text the lead could have written: words, role name, model, call id
        text, key, model = hide(text), hide(str(key)), hide(model)
        sender, receiver = ({k: hide(v) for k, v in party.items()} for party in (sender, receiver))
        if isinstance(when, str) and when.endswith('Z'): when = when[:-1] + '+00:00'      # the stream's UTC mark, for every Python the package allows
        try:
            dt.datetime.fromisoformat(when)
        except (TypeError, ValueError):
            when = None
        fields = {'session': self.run, 'direction': direction, 'from': sender, 'to': receiver, 'keys': [f'{self.run}:{key}'], 'text': text,
                  'model': model if isinstance(model, str) and 0 < len(model) <= 120 else None, 'observed_at': when, 'once': [direction, key],
                  'host': {k: hide(v) for k, v in dict({'run': self.run, 'task': self.task_id}, **(host or {})).items()}}
        if type(spent) is int: fields.update(spent=spent, unit=WRITER.token_unit)
        try:
            if exchange.record(self.ledger, self.task_id, WRITER, {k: v for k, v in fields.items() if v is not None}, room=self.room) and capped: self.rows += 1
        except Exception as error:      # refused or failed: the words are only shown, the run never depends on them
            self.refused.append(getattr(error, 'code', None) or type(error).__name__)


LEAD = {'role': 'lead', 'id': 'lead', 'name': 'lead'}
OWNER = {'role': 'session', 'id': 'owner', 'name': 'owner'}


def role_party(name):
    return {'role': 'subagent', 'id': name, 'name': name}


# ---- reading the stream -------------------------------------------------------------------------------------------------------------

def _usage_tokens(usage):
    usage = usage if isinstance(usage, dict) else {}
    return sum(v for k in ('input_tokens', 'output_tokens', 'cache_creation_input_tokens') for v in [usage.get(k)] if type(v) is int)


def model_allowed(model, allowed):
    """A helper's model is allowed when the list is empty, it inherits, or it is listed (an alias such as sonnet matches claude-sonnet-...)."""
    if not model or not allowed or model == 'inherit' or model in allowed: return True
    return model in ALIASES and any(m.startswith(f'claude-{model}-') or f'-{model}-' in m for m in allowed)


class Stream:
    """The run's reading of one lead's stream-json: it records events through `emit(kind, payload)` and says when to stop."""

    def __init__(self, emit, run, start_files, start_roles, allowed, max_tokens=None, max_usd=None, talk=None):
        self.emit, self.run, self.allowed, self.max_tokens, self.max_usd = emit, run, allowed, max_tokens, max_usd
        self.talk, self.lead_model, self.returned, self.sent = talk, None, set(), 0       # talk: a Talk, or None (nothing is told to the exchange gate)
        self.texts = dict(start_files)                          # lead file -> text as the stream says it is now
        self.models = {r['name']: r.get('model') for r in start_roles}
        self.root = None                                       # the lead's cwd from its init line
        self.writes, self.calls, self.started, self.closed = {}, {}, {}, set()
        self.aliases, self.answered = {}, set()                 # task_id -> tool_use_id; calls whose tool_result came
        self.lead_tokens, self.task_tokens = {}, 0
        self.last_result, self.ended, self.limit, self.order, self.seen_tools = None, False, None, [], set()
        self.ending, self.heard, self.said, self.tools = None, time.monotonic(), 0, {}   # HOITHOAI: how the run ended, the last line's time, steps
        self.lock = threading.RLock()                           # the time limit stops from its own thread

    def tokens(self):
        return sum(self.lead_tokens.values()) + self.task_tokens

    def _stop(self, kind, detail):
        with self.lock:
            if self.limit is None and self.ending is None:       # HOITHOAI D11: once the run's ending is decided no limit changes it
                self.limit = {'limit': kind, 'detail': detail}
                self.emit('sandbox.limit', {'run': self.run, 'limit': kind, 'detail': detail})

    def _key(self, obj):
        """A task's call id: its tool_use_id, or the tool_use_id its task_started gave for that task_id."""
        task = obj.get('task_id')
        return obj.get('tool_use_id') or self.aliases.get(task) or task

    def _rel(self, path):
        if not isinstance(path, str) or not path: return None
        path = path.replace('\\', '/')
        root = (self.root or '').replace('\\', '/').rstrip('/')
        if root and path.lower().startswith(root.lower() + '/'): return path[len(root) + 1:]
        if path.startswith('/') or (len(path) > 1 and path[1] == ':'): return None      # outside the work folder
        return path[2:] if path.startswith('./') else path

    def feed(self, line):
        try:
            obj = json.loads(line)
        except ValueError:
            return
        if not isinstance(obj, dict): return
        with self.lock:
            if self.limit is not None or self.ending is not None: return      # nothing after a stop is recorded
            self.heard = time.monotonic()
            kind = obj.get('type')
            if self._new_turn(obj): self.ended = False             # SUALOI: the lead went on after a result; only a later result ends it
            if kind == 'system' and obj.get('subtype') == 'init': self.root, self.lead_model = obj.get('cwd') or self.root, obj.get('model') or self.lead_model
            elif kind == 'assistant': self._assistant(obj)
            elif kind == 'user': self._user(obj)
            elif kind == 'system' and obj.get('subtype') == 'task_started':
                if obj.get('task_id') and obj.get('tool_use_id'): self.aliases[obj['task_id']] = obj['tool_use_id']
                self.started.setdefault(self._key(obj), {'description': obj.get('description'), 'subagent_type': obj.get('subagent_type')})
                self.ended = False                                 # HOITHOAI: a task started after a result reopens the turn
            elif kind == 'system' and obj.get('subtype') == 'task_notification': self._notification(obj)
            elif kind == 'result': self._result(obj)

    @staticmethod
    def _new_turn(obj):
        """A line that opens or goes on with a lead turn: its init, a line of the lead itself, a helper that starts."""
        if obj.get('type') == 'assistant': return obj.get('parent_tool_use_id') is None
        return obj.get('type') == 'system' and obj.get('subtype') in ('init', 'task_started')

    def _assistant(self, obj):
        message = obj.get('message') or {}
        if obj.get('parent_tool_use_id') is not None:              # a helper's own line: its writes and calls are not the lead's; its words and steps
            return self._role(obj['parent_tool_use_id'], message, obj.get('timestamp'))       # are rows of its call (HOITHOAI D1)
        if message.get('id'):
            self.lead_tokens[message['id']] = _usage_tokens(message.get('usage'))
            if self.max_tokens and self.tokens() > self.max_tokens:
                self._stop('usage', f'{self.tokens()} tokens, over the ceiling {self.max_tokens}')
                return
        for block in message.get('content') or []:
            if self.limit is not None: return
            if not isinstance(block, dict): continue
            if block.get('type') == 'text':                         # HOITHOAI: the lead's words between calls (thinking blocks give no record)
                self._words(LEAD, block.get('text'), message.get('model') or self.lead_model, obj.get('timestamp'), {}, True)
            if block.get('type') != 'tool_use' or block.get('id') in self.seen_tools: continue
            self.seen_tools.add(block.get('id'))
            data = block.get('input') or {}
            if block.get('name') in ('Agent', 'Task'):
                self._call(block.get('id'), data, obj.get('timestamp'))
                continue
            if block.get('name') in ('Write', 'Edit', 'MultiEdit'): self._write(block.get('id'), block['name'], data)
            self._step(LEAD, block, None, obj.get('timestamp'), self.lead_model, True)        # HOITHOAI: the lead's own tool call (a step: ROW_CAP)

    def _words(self, party, text, model, when, host, capped):
        self.said += 1
        self._tell('internal', f'text-{self.said}', party, party, text, model=model, when=when, host=dict(host, part='text'), capped=capped)

    def _step(self, party, block, call, when, model, capped):
        """HOITHOAI: one step: a tool call (its name and input) or its result, of the lead (call None) or of the role of `call`."""
        tool = block.get('tool_use_id') if block.get('type') == 'tool_result' else block.get('id')
        if block.get('type') == 'tool_use':
            self.tools[tool] = name = str(block.get('name') or '')
            text, part = name + ' ' + json.dumps(block.get('input'), ensure_ascii=False), 'use'
        else:
            name, text, part = self.tools.get(tool, ''), _blocks_text(block.get('content')), 'result'
        host = {'part': part, 'tool': name, 'call': call, 'is_error': 'true' if block.get('is_error') else None}
        self._tell('internal', f'{part}-{tool}', party, party, text, model=model, when=when, host={k: v for k, v in host.items() if v}, capped=capped)

    def _role(self, call, message, when, user=False):
        """HOITHOAI D1: a line of the role of `call` (parent_tool_use_id): its text and its tool calls (assistant), its tool results (user), as rows
        of that call; thinking gives none. A line whose call is unknown (a role a role started) gives none."""
        info = self.calls.get(call)
        if info is None: return
        model = message.get('model') or info['resolved'] or info['model']
        model = self.lead_model if model == 'inherit' else model
        party = role_party(info['role'])
        for block in message.get('content') if isinstance(message.get('content'), list) else []:
            kind = block.get('type') if isinstance(block, dict) else None
            if kind == 'text' and not user: self._words(party, block.get('text'), model, when, {'call': call}, True)
            elif kind == ('tool_result' if user else 'tool_use'): self._step(party, block, call, when, model, True)

    def _call(self, call, data, when):
        subagent = data.get('subagent_type') or 'general-purpose'
        role = assignment.role_of_call(subagent, data.get('description'), self.models)
        model = data.get('model') or (self.models.get(subagent) if subagent != 'general-purpose' else None)
        self.calls[call] = {'role': role, 'model': model, 'done': False, 'resolved': None, 'background': bool(data.get('run_in_background')), 'late': None}
        self.order.append(call)
        self.ended = False                                       # HOITHOAI: a call after a result reopens the turn
        self._tell('delegate', call, LEAD, role_party(role), data.get('prompt'), model=model, when=when, host={'call': call})
        self.emit('assignment.call', {'run': self.run, 'call': call, 'role': role, 'model': model, 'description': str(data.get('description') or '')[:300],
                                      'subagent_type': subagent, 'background': bool(data.get('run_in_background')), 'time': when})
        if not model_allowed(model, self.allowed): self._stop('model', f'call {call} of {role} asked for model {model}, not in the list ({", ".join(self.allowed)})')

    def _write(self, tool, name, data):
        rel = self._rel(data.get('file_path'))
        if rel is None or assignment.lead_file_kind(rel) is None: return
        before = self.texts.get(rel)
        after = None
        if name == 'Write': after = data.get('content') if isinstance(data.get('content'), str) else None
        else:
            edits = data.get('edits') if name == 'MultiEdit' else [data]
            after = before
            for edit in edits or []:
                old, new = (edit or {}).get('old_string'), (edit or {}).get('new_string')
                if after is None or not isinstance(old, str) or not isinstance(new, str) or old not in after:
                    after = None
                    break
                after = after.replace(old, new) if edit.get('replace_all') else after.replace(old, new, 1)
        self.writes[tool] = (rel, before, after)

    def _user(self, obj):
        if obj.get('parent_tool_use_id') is not None:              # a tool result inside a helper: a step of its call (HOITHOAI D1)
            return self._role(obj['parent_tool_use_id'], obj.get('message') or {}, obj.get('timestamp'), user=True)
        content = (obj.get('message') or {}).get('content')
        for block in content if isinstance(content, list) else []:
            if not isinstance(block, dict) or block.get('type') != 'tool_result': continue
            tool = block.get('tool_use_id')
            if tool in self.calls: self.answered.add(tool)
            else: self._step(LEAD, block, None, obj.get('timestamp'), self.lead_model, True)       # HOITHOAI: the result of the lead's own tool call
            if tool in self.writes and not block.get('is_error'):
                rel, before, after = self.writes.pop(tool)
                self.texts[rel] = after
                self.emit('assignment.changed', {'run': self.run, 'file': rel, 'before': before, 'after': after, 'time': obj.get('timestamp')})
            elif tool in self.writes:
                self.writes.pop(tool)
            elif tool in self.calls and isinstance(obj.get('tool_use_result'), dict):
                # a foreground report: its text is the "[Subagent hand-back]" wrapper here and the summary in task_notification; only the model
                # it ran on is kept here (D19); its words go to the exchange gate below (L0)
                self.calls[tool]['resolved'] = obj['tool_use_result'].get('resolvedModel') or self.calls[tool]['resolved']
            result = obj.get('tool_use_result') if isinstance(obj.get('tool_use_result'), dict) else {}
            if tool in self.calls and result.get('status') == 'async_launched':   # L0: the harness ran it in the background: this is the launch acknowledgement
                self.calls[tool]['background'] = True
                if self.calls[tool]['late']: self._report(tool, *self.calls[tool]['late'])
            if tool in self.calls and not self.calls[tool]['background']:        # L0: a foreground call's report is this tool_result, without the frame
                text = _blocks_text(result.get('content')) or unwrapped(_blocks_text(block.get('content')))
                self._report(tool, text, 'failed' if block.get('is_error') else str(result.get('status') or 'completed'),
                             result.get('totalTokens'), obj.get('timestamp'), result.get('resolvedModel'))

    def _notification(self, obj):
        key = self._key(obj)
        self.closed.add(key)
        usage = obj.get('usage') if isinstance(obj.get('usage'), dict) else {}
        call = self.calls.get(key)
        if call is None:                                        # its Agent line was not seen: the role from task_started
            info = self.started.get(key) or {}
            call = self.calls[key] = {'role': assignment.role_of_call(info.get('subagent_type'), info.get('description'), self.models),
                                      'model': None, 'done': False, 'resolved': None, 'background': True, 'late': None}
            self.order.append(key)
        if call['done']: return
        call['done'] = True
        if type(usage.get('total_tokens')) is int: self.task_tokens += usage['total_tokens']
        summary = obj.get('summary') if isinstance(obj.get('summary'), str) else ''
        if call['background']: self._report(key, summary, str(obj.get('status') or 'unknown'), usage.get('total_tokens'), obj.get('written_at') or obj.get('timestamp'))
        else: call['late'] = (summary, str(obj.get('status') or 'unknown'), usage.get('total_tokens'), obj.get('written_at') or obj.get('timestamp'))
        self.emit('assignment.call_done', {'run': self.run, 'call': key, 'role': call['role'], 'status': str(obj.get('status') or 'unknown'),
                                           'report_length': len(summary), 'usage': usage, 'time': obj.get('written_at') or obj.get('timestamp')})
        if self.max_tokens and self.tokens() > self.max_tokens: self._stop('usage', f'{self.tokens()} tokens, over the ceiling {self.max_tokens}')

    def _result(self, obj):
        self.last_result = obj
        self.sent += 1                                           # L0: the lead's words to the owner at a turn's end
        if self.talk is not None:
            self._tell('send', f'result-{self.sent}', LEAD, OWNER, obj.get('result'), model=self.lead_model, when=obj.get('timestamp') or obj.get('written_at'),
                       host={'subtype': str(obj.get('subtype') or ''), 'is_error': 'true' if obj.get('is_error') else 'false',
                             'api_error_status': None if obj.get('api_error_status') is None else str(obj.get('api_error_status'))})
        cost = obj.get('total_cost_usd')
        if self.max_usd and isinstance(cost, (int, float)) and cost > self.max_usd: self._stop('usage', f'{cost:.4f} USD, over the ceiling {self.max_usd}')
        # a result after the last close (every started task closed, every helper call answered); no owner message in part A
        # HOITHOAI and SUALOI: the stream is read on; the last result decides
        self.ended = set(self.started) <= self.closed and all(c in self.closed or (c in self.answered and not i['background']) for c, i in self.calls.items())  # D12: a background role is pending until it closes

    def _tell(self, direction, key, sender, receiver, text, **extra):
        if self.talk is not None: self.talk.say(direction, key, sender, receiver, text, **extra)

    def _report(self, call, text, status, tokens, when, resolved=None):
        """L0: the report of one call, once: a role's words to the lead. A call whose report has no text yet is not marked: its notification's
        summary can still be told (close_open_calls)."""
        if call in self.returned or call not in self.calls or not (isinstance(text, str) and text.strip()): return
        self.returned.add(call)
        info = self.calls[call]
        model = resolved or info['resolved'] or info['model']             # the model it ran on first, then the one it asked for
        if model == 'inherit': model = self.lead_model
        self._tell('return', call, role_party(info['role']), LEAD, text, model=model, when=when, spent=tokens,
                   host={'status': status, 'call': call, **({'background': 'true'} if info['background'] else {})})

    def close_open_calls(self):
        """Every call without its call_done gets one (status no_report), so each call has exactly one."""
        for call in self.order:                                  # L0: no tool_result came: its notification's words
            if self.calls[call]['late'] and call not in self.returned: self._report(call, *self.calls[call]['late'])
        for call in self.order:
            if not self.calls[call]['done']:
                self.calls[call]['done'] = True
                self.emit('assignment.call_done', {'run': self.run, 'call': call, 'role': self.calls[call]['role'], 'status': 'no_report',
                                                   'report_length': 0, 'usage': {}, 'time': None})


# ---- the run ------------------------------------------------------------------------------------------------------------------------------

def _git(where, *args):
    done = subprocess.run(['git', '-C', str(where), *args], capture_output=True)
    if done.returncode: raise LedgerError(f'git {args[0]} failed: ' + done.stderr.decode('utf-8', 'replace').strip()[:300])
    return done.stdout


def tracked(project):
    return [p.decode('utf-8') for p in _git(project, 'ls-files', '-z').split(b'\0') if p]


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _files(root):
    root = Path(root)
    return {p.relative_to(root).as_posix(): p for p in root.rglob('*') if p.is_file() and '.git' not in p.relative_to(root).parts}


def _emitter(ledger, task_id):
    def emit(kind, payload):
        with ledger.transaction(write=True) as conn:
            plans.emit(ledger, conn, task_id, kind, payload)
    return emit


def refuse_plan(ledger, name):
    """(state, contract, sha, block) of an approved plan with an assignment block in a project that does not track a lead file, or LedgerError
    with the code first. Nothing is created."""
    with ledger.transaction() as conn:
        state = plans.derive(ledger, conn, name)
    if state is None: raise LedgerError(f'Unknown plan {name}.')
    if state['status'] != 'approved': raise LedgerError(f'sandbox_plan_not_approved: plan {name} is {state["status"]}: the latest revision is not approved.')
    contract, sha = plans.load(ledger, state)
    block = contract.get('assignment')
    if not block: raise LedgerError(f'sandbox_no_assignment: plan {name} has no assignment block.')
    files = set(tracked(ledger.project))
    lead = [f for f in (assignment.LOCAL_GUIDE, assignment.CHANGES_FILE) if f in files]
    if lead: raise LedgerError(f'sandbox_tracked_lead_file: the repository tracks {", ".join(lead)} at its root; the lead keeps its own copy there. '
                               'Rename the repository file, then run again.')
    taken = [f'{assignment.AGENTS_DIR}/{r["name"]}.md' for r in block['roles'] if f'{assignment.AGENTS_DIR}/{r["name"]}.md' in files]
    if taken: raise LedgerError(f'sandbox_tracked_lead_file: the repository tracks {", ".join(taken)}, the role file of a role of the block. Rename the role.')
    return state, contract, sha, block


def run(ledger, name, chosen, *, minutes=None, model=None, untracked=False, carry=None, max_usd=None):
    """Run ONE lead session of plan `name` through the backend `chosen` (a SandboxBackend, from backend()). Returns the finished record.
    VONG1: `model` pins the lead's model, `untracked` also copies the files git does not track (not the ignored ones), `carry(ctx) -> (applied, note)`
    replaces the plain copy home and makes an error result `refused` or `quota` instead of done (see _finish)."""
    state, contract, sha, block = refuse_plan(ledger, name)
    if max_usd is not None:                  # the effective ceiling is the smaller of the block's and the caller's
        block = {**block, 'max_usd': min(v for v in (block.get('max_usd'), max_usd) if v)}
    limit_minutes = contract['budget']['time']
    if minutes is not None:
        if type(minutes) not in (int, float) or not 0 < minutes <= limit_minutes: raise LedgerError(f'--minutes: above 0 and at most the contract\'s {limit_minutes}.')
        limit_minutes = minutes
    run_id = time.strftime('%Y%m%d-%H%M%S') + '-' + uuid.uuid4().hex[:6]
    folder = Path(ledger.state_root) / 'sandbox' / name / run_id
    work, result = folder / 'work', folder / 'result'
    names = tracked(ledger.project) + (_untracked(ledger.project) if untracked else [])
    work.mkdir(parents=True)
    manifest = {}
    for rel in names:
        source = Path(ledger.project) / rel
        if not source.is_file() or source.is_symlink(): continue
        target = work / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        manifest[rel] = _sha(target)
    start_files = assignment.generated(block)
    for rel, text in start_files.items():
        (work / rel).parent.mkdir(parents=True, exist_ok=True)
        (work / rel).write_bytes(text.encode('utf-8'))
    rules = folder / 'rules.md'
    rules.write_bytes(rules_text(contract, block).encode('utf-8'))
    start = assignment.snapshot(start_files)
    emit = _emitter(ledger, state['task_id'])
    allowed = assignment.allowed_models(block)
    argv = lead_argv(contract, block, model)
    emit('sandbox.started', {'plan': name, 'run': run_id, 'revision': state['latest'], 'sha': sha, 'folder': str(folder),
                             'limits': {'minutes': limit_minutes, 'max_usd': block.get('max_usd'), 'max_tokens': block.get('max_tokens'), 'models': allowed},
                             'argv': [a if i != 2 else '<task>' for i, a in enumerate(argv)]})
    emit('assignment.snapshot', {'run': run_id, 'which': 'start', **start})
    stream = Stream(emit, run_id, start_files, start['roles'], allowed, block.get('max_tokens'), block.get('max_usd'),
                    talk=Talk(ledger, state['task_id'], run_id, getattr(chosen, 'scrub', None) or (_keyed if hasattr(chosen, 'take_key') else None)))
    # D18/D20: docker gives the lead a key and has scrub; take_key without scrub lets no text through; neither: the gate's masks alone
    session = chosen.open(work, {'rules': rules})
    try:
        # HOITHOAI D1: the roles' text reaches the stream only with this variable
        held = []           # D11: armed before the launch, the timer owns the cap
        def cap():
            stream._stop('time', f'{limit_minutes:g} minutes are over')
            with stream.lock: stop = list(held) if stream.ending is None else []
            for p in stop: p.stop()
        timer = threading.Timer(limit_minutes * 60, cap)
        timer.daemon = True
        due = time.monotonic() + limit_minutes * 60
        timer.start()
        # D11: our timer starts before launch, the backend's equal deadline inside it, so ours fires first; a stream closed past `due` is 'limit'
        process = session.launch(argv, {'LANG': 'C.UTF-8', 'ONECREW_SANDBOX_RUN': run_id, 'CLAUDE_CODE_FORWARD_SUBAGENT_TEXT': '1'}, limit_minutes * 60)
        with stream.lock:
            held.append(process)
            late = stream.limit is not None                      # the cap fired while the lead was being launched
        if late: process.stop()

        def quiet():                                             # D10: IDLE_TAIL seconds silent after a result, nothing pending
            with stream.lock:
                if not (stream.ended and stream.ending is None and stream.limit is None and time.monotonic() - stream.heard >= IDLE_TAIL - 0.05): return
                stream.ending = 'idle'
            process.stop()
        idle = None
        try:
            for line in process.lines():                           # D10: read until the lead exits or a limit stops it
                stream.feed(line)                                    # a line read after a stop is not recorded
                if stream.limit is not None or stream.ending is not None: break
                if idle is not None: idle.cancel()
                if stream.ended:
                    idle = threading.Timer(IDLE_TAIL, quiet)
                    idle.daemon = True
                    idle.start()
            # D10/D11: a closed stream is not an exit: the lead is waited for while the cap and the idle tail stay armed
            if stream.ending is None and stream.limit is None: process.wait(max(0.0, due - time.monotonic()))
            if idle is not None: idle.cancel()
            timer.cancel()                                           # a lead that exited is not stopped by the cap afterwards
            if time.monotonic() >= due: stream._stop('time', f'{limit_minutes:g} minutes are over')      # D11: the cap was due (a no-op once set)
            with stream.lock:
                stream.ending = stream.ending or ('limit' if stream.limit is not None else 'exited')      # D11
            if stream.ending != 'exited': process.stop()
            process.wait(TAIL_WAIT)
        finally:
            timer.cancel()
            if idle is not None: idle.cancel()
        stream.close_open_calls()
        session.fetch(result)
    finally:
        session.close()
    return _finish(ledger, name, state, contract, block, run_id, folder, result, manifest, start, stream, emit, carry)


def _finish(ledger, name, state, contract, block, run_id, folder, result, manifest, start, stream, emit, carry=None):
    got = _files(result) if result.is_dir() else {}
    end_files = {rel: path.read_bytes().decode('utf-8', 'replace') for rel, path in got.items() if _lead_file(rel, manifest)}
    end = assignment.snapshot(end_files)
    changes = assignment.set_diff(start, end)
    seen_all = all(stream.texts.get(rel) == text for rel, text in end_files.items()) and all(rel in end_files for rel, t in stream.texts.items() if t is not None)
    emit('assignment.snapshot', {'run': run_id, 'which': 'end', **end, 'diff': changes, 'stream_complete': seen_all})
    # the work: every file but the lead files, against what was copied in (git-ignored new files, such as __pycache__, left out)
    changed = sorted(rel for rel, path in got.items() if not _lead_file(rel, manifest) and manifest.get(rel) != _sha(path))
    removed = sorted(rel for rel in manifest if rel not in got)
    added = [rel for rel in changed if rel not in manifest]
    ignored = set(_ignored(ledger.project, added))
    changed = [rel for rel in changed if rel not in ignored]
    match = _in_scope if carry is not None else authority.owned_match
    outside = [rel for rel in changed + removed if not match(rel, contract['scope']['owned'])]
    patch = []
    for rel in changed + removed:
        old = (Path(ledger.project) / rel).read_bytes().decode('utf-8', 'replace').splitlines(keepends=True) if rel in manifest and (Path(ledger.project) / rel).is_file() else []
        new = got[rel].read_bytes().decode('utf-8', 'replace').splitlines(keepends=True) if rel in got else []
        patch += difflib.unified_diff(old, new, 'a/' + rel, 'b/' + rel)
    (folder / 'changes.patch').write_bytes(''.join(patch).encode('utf-8'))
    failed = _lead_failure(stream.last_result) if carry is not None else None      # only a round of `auto run` tells an error result from done
    applied, note = False, None
    if outside: note = 'outside_scope'
    elif changed or removed:
        moved = [rel for rel in changed + removed if rel in manifest and (not (Path(ledger.project) / rel).is_file() or _sha(Path(ledger.project) / rel) != manifest[rel])]
        moved += [rel for rel in added if (Path(ledger.project) / rel).exists()]
        if moved: note = 'project_changed: ' + ', '.join(moved[:5])
        elif carry is not None:
            if failed: note = 'lead_' + failed
            else:
                applied, note = carry({'contract': contract, 'got': got, 'changed': changed, 'removed': removed, 'manifest': manifest, 'patch': ''.join(patch),
                                       'last_text': str((stream.last_result or {}).get('result') or '')})
        else:
            for rel in changed:
                (Path(ledger.project) / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(got[rel], Path(ledger.project) / rel)
            for rel in removed: (Path(ledger.project) / rel).unlink()
            applied = True
    last = stream.last_result or {}
    # HOITHOAI: how the lead ended (D11), whether it concluded (it exited and its last result came after the last report), background
    # calls (D12), rows left out (D13); the lead is never asked again
    finished_state = 'stopped' if stream.limit else 'done' if stream.ended else 'incomplete'
    if outside and finished_state == 'done': finished_state = 'outside_scope'
    if failed and (carry is not None or not stream.limit): finished_state = failed
    record = {'plan': name, 'run': run_id, 'state': finished_state, 'turn_ended': stream.ended, 'limit': stream.limit,
              'last_text': str(last.get('result') or '')[:MAX_TEXT], 'cost_usd': last.get('total_cost_usd'), 'tokens': stream.tokens(),
              'resolved_models': {c: v['resolved'] for c, v in stream.calls.items() if v['resolved']},
              'changed': changed, 'removed': removed, 'outside': outside, 'applied': applied, 'apply_note': note,
              'ending': stream.ending, 'concluded': stream.ending == 'exited' and stream.ended,
              'background': [c for c in stream.order if stream.calls[c]['background']], 'left_out': stream.talk.left_out if stream.talk else 0}
    emit('sandbox.finished', record)
    from . import report
    for lang in ('vi', 'en'):
        (folder / f'report.{lang}.md').write_bytes(report.render_assignment(ledger.state_root, name, run_id, lang, project_id=ledger.project_id).encode('utf-8'))
    return dict(record, folder=str(folder))


def _lead_file(rel, manifest):
    """CLAUDE.local.md, doi-vai.md and a role file the repository does not track: the lead's own, never in the diff (D3)."""
    kind = assignment.lead_file_kind(rel)
    return kind in ('guide', 'changes') or (kind == 'role' and rel not in manifest)


def _ignored(project, paths):
    if not paths: return []
    done = subprocess.run(['git', '-C', str(project), 'check-ignore', '--no-index', '--stdin', '-z'], input=b'\0'.join(p.encode('utf-8') for p in paths),
                          capture_output=True)
    return [p.decode('utf-8') for p in done.stdout.split(b'\0') if p]


def _untracked(project):
    return [p.decode('utf-8') for p in _git(project, 'ls-files', '-z', '--others', '--exclude-standard').split(b'\0') if p]


def _lead_failure(last):
    """'refused' or 'quota' when the lead's last result is an error (a refused key, a spent allowance): such a session is not done."""
    if not isinstance(last, dict): return None
    status = last.get('api_error_status')
    http_error = type(status) in (int, float) and status >= 400
    if not last.get('is_error') and not http_error: return None
    quota = status == 429 or re.search(r'usage limit|rate limit|quota|credit', str(last.get('result') or ''), re.I)
    return 'quota' if quota else 'refused'


def _in_scope(rel, owned):
    """authority.owned_match; for a name it refuses (a [ ] name such as [slug].tsx) the match of auto_carry."""
    try:
        return authority.owned_match(rel, owned)
    except LedgerError:
        from . import auto_carry
        return auto_carry.in_scope(rel, owned)


# ---- what the ledger holds about the runs -----------------------------------------------------------------------------------------------

KINDS = ('sandbox.started', 'assignment.snapshot', 'assignment.changed', 'assignment.call', 'assignment.call_done', 'sandbox.limit', 'sandbox.finished')


def events(conn, task_id):
    """[(kind, payload)] of the runs of one plan, oldest first (read only)."""
    marks = ','.join('?' * len(KINDS))
    return [(r['kind'], json.loads(r['payload'])) for r in conn.execute(
        f'SELECT kind, payload FROM events WHERE task_id=? AND kind IN ({marks}) ORDER BY seq', (task_id, *KINDS))]


def summary(rows, run=None):
    """The record of one run (the last when `run` is None) from its events, or None: what the final report and the Phân công block show."""
    runs = [p['run'] for k, p in rows if k == 'sandbox.started']
    if not runs: return None
    if run is not None and run not in runs: raise LedgerError(f'No sandbox run {run} for this plan (runs: {", ".join(runs)}).')
    run = runs[-1] if run is None else run
    mine = [(k, p) for k, p in rows if p.get('run') == run]
    started = next(p for k, p in mine if k == 'sandbox.started')
    snaps = {p['which']: p for k, p in mine if k == 'assignment.snapshot'}
    finished = next((p for k, p in mine if k == 'sandbox.finished'), None)
    calls, per_role = {}, {}
    for k, p in mine:
        if k == 'assignment.call': calls[p['call']] = dict(p, done=None)
        elif k == 'assignment.call_done': calls.setdefault(p['call'], {'call': p['call'], 'role': p['role'], 'model': None, 'description': ''})['done'] = p
    resolved = (finished or {}).get('resolved_models') or {}
    start_models = {r['name']: r.get('model') for r in (snaps.get('start') or {}).get('roles', [])}
    for call in calls.values():
        role = per_role.setdefault(call['role'], {'role': call['role'], 'calls': 0, 'models': [], 'helper': call['role'] == assignment.HELPER,
                                                  'descriptions': []})
        role['calls'] += 1
        model = call.get('model') or resolved.get(call['call'])
        if model and model not in role['models']: role['models'].append(model)
        if role['helper'] and call.get('description'): role['descriptions'].append(call['description'])
    model_changed = [{'role': r, 'start': start_models[r], 'used': v['models']} for r, v in per_role.items()
                     if r in start_models and start_models[r] and any(m != start_models[r] and not model_allowed(m, [start_models[r]]) for m in v['models'])]
    reasons = {c['name']: c.get('reason') for c in (snaps.get('end') or {}).get('diff', [])}
    edits = [dict(p, reason=reasons.get(Path(p['file']).stem) if assignment.lead_file_kind(p['file']) == 'role' else None) for k, p in mine if k == 'assignment.changed']
    return {'run': run, 'started': started, 'start': snaps.get('start'), 'end': snaps.get('end'), 'finished': finished, 'calls': list(calls.values()),
            'per_role': sorted(per_role.values(), key=lambda v: (v['helper'], v['role'])), 'model_changed': model_changed, 'edits': edits,
            'set_changes': (snaps.get('end') or {}).get('diff', []), 'limits': [p for k, p in mine if k == 'sandbox.limit'],
            'stream_complete': (snaps.get('end') or {}).get('stream_complete')}


def talk(conn, task_id, run):
    """L0: the exchange records this module wrote for one run (delegations, reports, result lines; HOITHOAI: the lead's text, a role's text and
    the steps, `call` naming the call a row belongs to), in the order they were written, as the Phân công block shows them. Read only."""
    out = []
    for (payload,) in conn.execute("SELECT payload FROM events WHERE task_id=? AND kind=? AND json_extract(payload,'$.source')=? "
                                   "AND json_extract(payload,'$.session')=? ORDER BY seq", (task_id, exchange.KIND, WRITER.name, run)):
        row = json.loads(payload)
        host = row.get('host') or {}
        out.append({'direction': row.get('direction'), 'at': row.get('observed_at'), 'from': row.get('from'), 'to': row.get('to'), 'text': row.get('text'),
                    'cut': bool(row.get('cut_from')), 'length': row.get('cut_from'), 'sha': row.get('sha'), 'capped': row.get('capped'),
                    'model': row.get('model'), 'status': host.get('status'), 'tokens': row.get('spent'), 'unit': row.get('unit'), 'call': host.get('call'),
                    'part': host.get('part'), 'tool': host.get('tool'), 'background': host.get('background') == 'true',
                    'task': host.get('task'), 'subtype': host.get('subtype'), 'is_error': host.get('is_error') == 'true' if 'is_error' in host else None,
                    'api_error_status': host.get('api_error_status')})
    return out


def read(ledger, name, run=None):
    with ledger.transaction() as conn:
        state = plans.derive(ledger, conn, name)
        if state is None: raise LedgerError(f'Unknown plan {name}.')
        return summary(events(conn, state['task_id']), run)


# ---- the keep-template question at acceptance (I7) ----------------------------------------------------------------------------------------

def keep_template(ledger, name, answer):
    """The acceptance question "keep the final role set as the template of this repository?" (typed, no default). yes: the end set (the approved
    roles, their edits and the roles of doi-vai.md) is stored under the state root by repository; no: nothing is stored. Only on an accepted plan."""
    if answer not in ('yes', 'no'): raise LedgerError('--answer: yes or no (no default).')
    with ledger.transaction() as conn:
        state = plans.derive(ledger, conn, name)
        if state is None: raise LedgerError(f'Unknown plan {name}.')
        rows = events(conn, state['task_id'])
    if state['status'] != 'accepted': raise LedgerError(f'template_not_accepted: plan {name} is {state["status"]}; the question is asked at acceptance.')
    contract = plans.load(ledger, state, state['accepted']['revision'])[0]
    if not contract.get('assignment'): raise LedgerError(f'sandbox_no_assignment: plan {name} has no assignment block.')
    emit = _emitter(ledger, state['task_id'])
    if answer == 'no':
        emit('assignment.template_declined', {'plan': name})
        return {'plan': name, 'kept': False}
    done = summary(rows)
    end_files = {rel: v['text'] for rel, v in ((done or {}).get('end') or {}).get('files', {}).items()}
    block = assignment.template_block(contract['assignment'], end_files)
    path = assignment.template_path(ledger.state_root, ledger.project_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(json.dumps({'plan': name, 'run': (done or {}).get('run'), 'block': block}, ensure_ascii=False, indent=1, sort_keys=True).encode('utf-8'))
    emit('assignment.template_kept', {'plan': name, 'file': str(path), 'roles': [r['name'] for r in block['roles']]})
    return {'plan': name, 'kept': True, 'file': str(path), 'roles': [r['name'] for r in block['roles']]}


# ---- the command --------------------------------------------------------------------------------------------------------------------------

def main(argv=None):
    """`onecrew [--project P] [--state-root S] sandbox run <PLAN> --backend <name> [--minutes M] | report <PLAN> [--run R] [--lang vi|en] |
    keep-template <PLAN> --answer yes|no | key show|new|forget`. JSON out; exit 0 done, 1 not done, 2 refused (sandbox_unavailable: on stderr,
    before the plan is read). `key` (LUUKHOA) is sandbox_key.main: the stored Claude key, no plan and no ledger."""
    import argparse
    import sys
    args = list(sys.argv[1:] if argv is None else argv)
    if 'sandbox' in args: args.remove('sandbox')
    parser = argparse.ArgumentParser(prog='onecrew sandbox')
    parser.add_argument('--project', type=Path, default=Path.cwd())
    parser.add_argument('--state-root', type=Path)
    sub = parser.add_subparsers(dest='command', required=True)
    for word in ('run', 'report', 'keep-template'): sub.add_parser(word).add_argument('plan')
    sub.choices['run'].add_argument('--backend')
    sub.choices['run'].add_argument('--minutes', type=float)
    sub.choices['report'].add_argument('--run')
    sub.choices['report'].add_argument('--lang', choices=['vi', 'en'], default='vi')
    sub.choices['keep-template'].add_argument('--answer', required=True)
    sub.add_parser('key').add_argument('action', choices=['show', 'new', 'forget'])      # LUUKHOA (D5): the stored Claude key
    parsed = parser.parse_args(args)
    if parsed.command == 'key':                                 # the key store only: no plan, no ledger
        from . import sandbox_key
        return sandbox_key.main([parsed.action])
    if parsed.command == 'run':
        try:
            chosen = backend(parsed.backend)                    # right after the arguments, before the plan is read
        except Unavailable as error:
            print(str(error), file=sys.stderr)
            return 2
    try:
        from ..ledger import Ledger
        from . import where
        ledger = Ledger(parsed.project, where.state_root_for(parsed.project, parsed.state_root))
        if parsed.command == 'report':
            from . import report
            print(report.render_assignment(ledger.state_root, parsed.plan, parsed.run, parsed.lang, project_id=ledger.project_id), end='')
            return 0
        value = run(ledger, parsed.plan, chosen, minutes=parsed.minutes) if parsed.command == 'run' else keep_template(ledger, parsed.plan, parsed.answer)
        print(json.dumps(value, ensure_ascii=False, indent=2))
        return 0 if parsed.command != 'run' or value['state'] == 'done' else 1
    except (LedgerError, OSError, ValueError, TypeError) as error:
        print(json.dumps({'error': str(error), 'type': type(error).__name__}, ensure_ascii=False))
        return 2
