"""VONG1: `onecrew auto run <PLAN> --backend <name>`: ONE round of a plan the owner approved. One lead session in the sandbox (model pinned), the safe
carry home (auto_carry), then the milestones in order while the checks only read; a code task stops before them. It calls no owner verb and refuses
inside an AI session. Exit: waiting_owner, waiting_check 0; needs_question 3; failed, refused, quota, stopped 1; a refusal or misuse 2.
A reply that names a closed call is dropped as stale_call."""
import json
import sys
from pathlib import Path

from ..ledger import LedgerError
from . import auto_block, auto_carry, ownership, plan as plans, sandbox_run, verdict
from .engine_role import new_call_id

STATES = ('waiting_owner', 'waiting_check', 'needs_question', 'failed', 'refused', 'quota', 'stopped')
EXIT = {'waiting_owner': 0, 'waiting_check': 0, 'needs_question': 3}


def _rows(ledger, task_id, kind):
    with ledger.transaction() as conn:
        return [json.loads(r['payload']) for r in conn.execute('SELECT payload FROM events WHERE task_id=? AND kind=? ORDER BY seq', (task_id, kind))]


def take_reply(ledger, name, call_id, text):
    """{'ok': True} for the reply of an open call; {'ok': False, 'code': 'stale_call'} (and a row) for a closed one, 'unknown_call' for none."""
    with ledger.transaction() as conn:
        task = plans.derive(ledger, conn, name)['task_id']
    if any(p.get('call_id') == call_id for p in _rows(ledger, task, 'auto.closed')):
        sandbox_run._emitter(ledger, task)('auto.reply_dropped', {'plan': name, 'call_id': call_id, 'code': 'stale_call', 'length': len(text or '')})
        return {'ok': False, 'code': 'stale_call'}
    if not any(p.get('call_id') == call_id for p in _rows(ledger, task, 'auto.started')): return {'ok': False, 'code': 'unknown_call'}
    return {'ok': True}


def _refuse():
    if ownership.owner_refused(): raise LedgerError(f'auto_refused: {ownership.why()}. The owner runs it in a terminal of their own.')


def run(ledger, plan, backend, minutes=None):
    _refuse()
    with ledger.transaction() as conn:                 # the auto_unsafe check comes first, so each of its four codes shows (read only)
        seen = plans.derive(ledger, conn, plan)
    if seen is not None and seen['status'] == 'approved':      # no plan / not approved: refuse_plan says so as before
        reasons = auto_block.lint_reasons(plans.load(ledger, seen)[0])
        if reasons:
            old = f' (sandbox_no_assignment: plan {plan} has no assignment block.)' if any(c == 'auto_no_assignment' for c, _ in reasons) else ''
            raise LedgerError(f'auto_unsafe: plan {plan} is not fit to run unseen: ' + '; '.join(f'[{c}] {t}' for c, t in reasons) + old)
    state, contract, sha, block = sandbox_run.refuse_plan(ledger, plan)
    approved = state.get('approved') or {}
    if approved.get('recorded') or approved.get('by') != 'owner': raise LedgerError(f'auto_not_owner_approved: plan {plan} was not approved by the owner.')
    auto = contract.get('auto')
    if not auto: raise LedgerError(f'auto_no_block: plan {plan} has no auto block.')
    if auto['max_rounds'] != 1: raise LedgerError('auto_rounds: this version runs one round.')
    project = Path(ledger.project)
    ref = auto_carry.git(project, 'symbolic-ref', '-q', 'HEAD')       # a branch, not a detached HEAD
    head, call_id, task = auto_carry.head_of(project), new_call_id(), state['task_id']
    emit = sandbox_run._emitter(ledger, task)
    emit('auto.started', {'plan': plan, 'call_id': call_id, 'head': head, 'rounds': 1, 'lead_model': auto['lead_model'],
                          'checks_run_project_code': auto['checks_run_project_code']})
    sink = {}
    carry = auto_carry.make(ledger, plan, call_id, head, sink, lambda c, t: take_reply(ledger, plan, c, t), emit, ref)
    status, reason, passed = 'stopped', None, []
    try:
        limit = min(auto['max_hours'] * 60, contract['budget']['time'])
        rec = sandbox_run.run(ledger, plan, backend, minutes=min(minutes or limit, limit),model=auto['lead_model'], untracked=True, carry=carry, max_usd=auto['max_usd'])
        note, last = rec.get('apply_note') or '', str(rec.get('last_text') or '')
        if rec['state'] in ('refused', 'quota'): status, reason = rec['state'], last[:200]
        elif note.startswith('needs_question') or last.lstrip().startswith('NEEDS_QUESTION:'): status, reason = 'needs_question', last[:300]
        elif rec['state'] != 'done' or not rec['applied']: reason = (note or rec['state']) if rec['changed'] or rec['removed'] else 'no_change'
        elif sink.get('commit') is None: reason = note or 'not_committed'
        else:
            status = 'waiting_owner'
            for m in contract['milestones']:
                kind = m['verifier']['type']
                if kind == 'owner-manual': break
                if kind == 'command' and auto['checks_run_project_code']:
                    status, reason = 'waiting_check', 'code task: the checks wait for the owner to let them run'
                    break
                verdict.run(ledger, plan, m['id'])
                got = [p.get('result') for p in _rows(ledger, task, 'verdict.recorded') if p.get('milestone') == m['id']]
                if got[-1:] != ['pass']:
                    status, reason = 'failed', f'milestone {m["id"]}: {(got or ["no verdict"])[-1]}'
                    break
                passed.append(m['id'])
    finally:
        emit('auto.closed', {'plan': plan, 'call_id': call_id, 'status': status, 'commit': sink.get('commit'), 'reason': reason})
    return {'plan': plan, 'status': status, 'reason': reason, 'call_id': call_id, 'commit': sink.get('commit'), 'passed': passed}


def main(argv=None):
    import argparse
    args = list(sys.argv[1:] if argv is None else argv)
    if 'auto' in args: args.remove('auto')
    parser = argparse.ArgumentParser(prog='onecrew auto', allow_abbrev=False)
    parser.add_argument('--project', type=Path, default=Path.cwd())
    parser.add_argument('--state-root', type=Path)
    one = parser.add_subparsers(dest='command', required=True).add_parser('run', allow_abbrev=False)
    one.add_argument('plan')
    one.add_argument('--backend')
    one.add_argument('--minutes', type=float)
    try:
        parsed = parser.parse_args(args)
    except SystemExit:
        return 2
    try:
        from ..ledger import Ledger
        from . import where
        _refuse()
        ledger = Ledger(parsed.project, where.state_root_for(parsed.project, parsed.state_root))
        approved = ((sandbox_run.refuse_plan(ledger, parsed.plan)[1].get('auto')) or {}).get('sandbox')
        if approved and parsed.backend and parsed.backend != approved:
            raise LedgerError(f'auto_sandbox: plan {parsed.plan} was approved for the sandbox {approved}, not {parsed.backend}.')
        if not (parsed.backend or approved): raise LedgerError('auto_sandbox: no --backend was given and the plan names no sandbox.')
        chosen = sandbox_run.backend(parsed.backend or approved)
        value = run(ledger, parsed.plan, chosen, parsed.minutes)
    except (LedgerError, OSError, ValueError, TypeError) as error:
        print(json.dumps({'error': str(error), 'type': type(error).__name__}, ensure_ascii=False))
        return 2
    print(json.dumps(value, ensure_ascii=False, indent=2))
    return EXIT.get(value['status'], 1)


if __name__ == '__main__':
    sys.exit(main())
