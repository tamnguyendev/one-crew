"""LEADVAI0: a plan with edits (authority.edit true and a non-empty scope.owned) runs as lead + helper roles.

Pure: it reads a contract, the rows of the plan anchor task and the owner's switch file; it writes nothing and imports no engine module. The rows
of every revision are summed, so an amendment neither hides earlier work nor asks for a new delegation. The rows are unauthenticated: a process
of the same account can forge them, so the rule only stops forgetting.
"""
import json
import re
from pathlib import Path

CODE = 'lead_subagent_no_assignment'
SWITCH = ('plans', 'lead-subagent.json')                             # under the state root
KINDS = ('hook.observed', 'hook.exchange', 'sandbox.finished', 'assignment.call')     # the event kinds evidence() reads
EDIT_TOOLS = ('Edit', 'Write', 'MultiEdit', 'NotebookEdit')          # a shell command is not an edit: a read and a write look the same
HELPER_TOOLS = ('Agent', 'Task')
VERDICTS = ('DAT', 'KHONG')                                          # a review line: SOAT <first 12 of the patch sha> DAT | KHONG
_SHA256 = re.compile('[0-9a-fA-F]{64}')
_AGENT_TAG = re.compile(r'\s*<agent-message\b[^>]*>')
_HAND_BACK = '[Subagent hand-back]'


def _agent_key(payload):
    """(session, agent id) of a Claude subagent row, or None when the source, role, id or session does not fit."""
    if payload.get('source') != 'claude': return None
    sender = payload.get('from') or {}
    if sender.get('role') != 'subagent': return None
    agent, session = sender.get('id'), payload.get('session')
    if isinstance(agent, str) and agent and isinstance(session, str) and session: return (session, agent)
    return None


def _hand_back_text(text):
    """The text of a hand-back framed as <agent-message ...> then '[Subagent hand-back]'; None when it is not framed so."""
    text = str(text or '')
    tag = _AGENT_TAG.match(text)
    if tag and text[tag.end():].lstrip().startswith(_HAND_BACK): return text
    return None


def _read_review(patches, text):
    """Set the verdict of every patch already returned from the SOAT lines of `text`."""
    lines = {line.strip() for line in str(text or '').splitlines()}
    for sha in patches:                                              # only patches returned before this row
        said = [v for v in VERDICTS if f'SOAT {sha[:12]} {v}' in lines]
        if said: patches[sha] = said[0] if len(said) == 1 else None    # the latest row wins; both lines: no verdict


def has_edits(contract):
    """D1: the rule binds a plan with edits only; a read-only plan and a plain answer are exempt."""
    contract = contract or {}
    return (contract.get('authority') or {}).get('edit') is True and bool((contract.get('scope') or {}).get('owned'))


def roleless(contract):
    """A plan with edits that names no helper role (no assignment block, or `roles` empty)."""
    return has_edits(contract) and not (contract.get('assignment') or {}).get('roles')


def required(state_root):
    """The owner's switch: True only while <state_root>/plans/lead-subagent.json says {"require": true}; missing, unreadable or else: off."""
    try:
        value = json.loads(Path(state_root, *SWITCH).read_text(encoding='utf-8-sig'))     # -sig: Windows PowerShell writes a BOM
    except (OSError, ValueError):
        return False
    return isinstance(value, dict) and value.get('require') is True


def evidence(events):
    """What the rows of one plan show. `events`: (kind, payload) of its anchor task in ledger order, every revision.

    state: blind (nothing observed: it is not known whether work happened), no_work (rows, but no edit and no sandbox run), none (work and no
    delegation), unreviewed (a patch of an outside engine with no later verdict of a Claude role) or ok. `patches`: {sha: 'DAT' | 'KHONG' |
    None}, in the order they were returned. A background subagent's hand-back (direction 'receive', an <agent-message> wrapping the
    '[Subagent hand-back]' frame) is read for SOAT lines only, when the same session and agent id were seen earlier as an internal or
    return row of a Claude subagent; it counts as no work, no delegation and no observation."""
    observed = edits = runs = calls = 0
    helpers, returns, writes, patches, engine_seen = set(), set(), set(), {}, False
    seen = set()                                                      # (session, agentId) of Claude subagents already launched or returned
    for kind, payload in events:
        if kind == 'sandbox.finished': runs += 1
        elif kind == 'assignment.call': calls += 1
        elif kind == 'hook.observed':
            observed += 1
            hook, tool = payload.get('hook'), payload.get('tool')
            if hook == 'PostToolUse' and tool in EDIT_TOOLS: edits += 1
            elif hook == 'PreToolUse' and tool in HELPER_TOOLS: helpers.add(payload.get('tool_use_id'))
        elif kind == 'hook.exchange' and payload.get('direction') == 'return':
            if payload.get('source') == 'engine_role':                # an outside engine as a role (Codex, Kiro), by the shared row shape
                engine_seen = True                                   # a return of any status is evidence
                host = payload.get('host') or {}
                if host.get('status') != 'ok': continue
                keys = tuple(payload.get('keys') or ())
                returns.add(keys)
                if host.get('mode') == 'write':
                    new = keys not in writes                          # the same return imported twice keeps its verdict
                    writes.add(keys)
                    sha = host.get('patch')
                    if isinstance(sha, str) and _SHA256.fullmatch(sha) and (new or sha not in patches):
                        patches[sha] = None                           # a patch returned again needs a review after it
            elif payload.get('source') == 'claude' and (payload.get('from') or {}).get('role') == 'subagent':
                key = _agent_key(payload)
                if key: seen.add(key)
                _read_review(patches, payload.get('text'))
        elif kind == 'hook.exchange' and payload.get('direction') in ('internal', 'receive'):
            key = _agent_key(payload)
            if key and payload.get('direction') == 'internal': seen.add(key)      # the lead launched this agent in this session
            elif key and key in seen and _hand_back_text(payload.get('text')) is not None:
                _read_review(patches, _hand_back_text(payload.get('text')))       # a background agent's hand-back: only a SOAT line is read
    work, delegations = edits + len(writes), len(helpers) + len(returns)
    if not (observed or runs or engine_seen): state = 'blind'
    elif not (work or runs): state = 'no_work'
    elif not (delegations or calls): state = 'none'
    elif None in patches.values(): state = 'unreviewed'
    else: state = 'ok'
    return {'state': state, 'delegations': delegations, 'sandbox_calls': calls, 'sandbox_runs': runs, 'work_rows': work,
            'observed_rows': observed, 'patches': patches}
