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
    None}, in the order they were returned."""
    observed = edits = runs = calls = 0
    helpers, returns, writes, patches, engine_seen = set(), set(), set(), {}, False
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
                lines = {line.strip() for line in str(payload.get('text') or '').splitlines()}
                for sha in patches:                                  # only patches returned before this row
                    said = [v for v in VERDICTS if f'SOAT {sha[:12]} {v}' in lines]
                    if said: patches[sha] = said[0] if len(said) == 1 else None    # the latest row wins; both lines: no verdict
    work, delegations = edits + len(writes), len(helpers) + len(returns)
    if not (observed or runs or engine_seen): state = 'blind'
    elif not (work or runs): state = 'no_work'
    elif not (delegations or calls): state = 'none'
    elif None in patches.values(): state = 'unreviewed'
    else: state = 'ok'
    return {'state': state, 'delegations': delegations, 'sandbox_calls': calls, 'sandbox_runs': runs, 'work_rows': work,
            'observed_rows': observed, 'patches': patches}
