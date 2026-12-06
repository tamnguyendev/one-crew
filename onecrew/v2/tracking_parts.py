"""TRANGTHAT P1: the runs of one plan, read from what its ledger already holds. Read-only: nothing here writes.

A run is one `parts run`; runs are numbered by the time their `parts.started` rows say they started. Everything comes from the plan's anchor task (the parts.*
rows, the hand-overs and replies of the parts, the token rows of the sessions bound to the plan) and from the ids of its child tasks. What the
ledger does not hold stays None: the page says it is not recorded. Tokens are never turned into money and never added to what was spent.
"""
import datetime as dt
import json
import re
from decimal import ROUND_HALF_UP, Decimal

CHILD = re.compile(r'wf:(.+):parts-(r[0-9a-f]{8})-([a-z][a-z0-9-]*):g1$')     # the request key of the task of one part (or of the check) of one run
KINDS = ('parts.started', 'parts.part_finished', 'parts.merged', 'parts.checked', 'parts.finished', 'parts.recovered', 'parts.exchange',
         'hook.exchange', 'hook.usage')
# what the runner records of a part -> what the page tells apart
STATES = {'done': 'done', 'failed': 'failed', 'unknown': 'unknown', 'outside_scope': 'outside_scope', 'no_change': 'no_change',
          'stopped': 'interrupted', 'not_started': 'failed'}


def _part(ident, title, model):
    return {'part': ident, 'task_id': None, 'attempt': None, 'state': 'unknown', 'seconds': None, 'spent': None, 'unit': None, 'model': model,
            'brief': None, 'answered': False, 'title': title, 'reason': None, 'tokens': None}


def _span(start, end):
    try: return round((dt.datetime.fromisoformat(end) - dt.datetime.fromisoformat(start)).total_seconds(), 3)
    except (TypeError, ValueError): return None


def usd(amount):
    """'0,0035 USD': four decimals, a half goes up. The task page's script (runUsd) rounds by the same rule, so both pages write one amount
    the same way: by the written digits of the number, after dropping what a float sum adds past ten decimals."""
    return f'{Decimal(repr(round(float(amount), 10))).quantize(Decimal("0.0001"), ROUND_HALF_UP)}'.replace('.', ',') + ' USD'


def child_of(request_key):
    """(root task id, run, part or 'check') of the task of a part, or None for any other task."""
    found = CHILD.match(request_key or '')
    return found.groups() if found else None


def _in_start_order(started):
    """The `parts.started` payloads, given in seq order, in the order of their numbers (D3): by the time each says the run started. Equal times
    stay in seq order; a row without a readable time takes the time of the row before it, so it stays where seq put it."""
    keyed, at = [], float('-inf')
    for seq, payload in enumerate(started):
        try: at = dt.datetime.fromisoformat(payload.get('at')).timestamp()
        except (TypeError, ValueError, OverflowError, OSError): pass
        keyed.append((at, seq, payload))
    return [payload for _, _, payload in sorted(keyed, key=lambda k: k[:2])]


def numbers(conn, root):
    """run -> (its number, when it started), for the runs of one plan."""
    rows = conn.execute("SELECT payload FROM events WHERE task_id=? AND kind='parts.started' ORDER BY seq", (root,))
    return {p['run']: (n, p.get('at')) for n, p in enumerate(_in_start_order([json.loads(r[0]) for r in rows]), 1)}


MOVING = ('completed', 'running', 'recovering', 'paused', 'waiting', 'waiting_input', 'queued', 'created', 'pending', 'cancelled', 'cancelling')


def needs_you(item):
    """What the reader has to do about one row, or None when nothing: the ONE rule the Work page, the dashboard and the head of a task page
    count with. A task of the plans: the kind of the first thing it needs (`needs_user`). A job: its open question or its waiting acceptance,
    or 'stuck' for a status nobody moves on from without a look. A part of a run is never stuck for the reader: its run says what happened
    to it, and the plan says what the reader does."""
    needs = item.get('needs_user')
    if needs is not None: return needs[0]['kind'] if needs else None
    if item.get('needs_owner'): return 'accept' if item.get('acceptance') == 'pending' else 'request'
    if item.get('run') or item.get('acceptance') == 'accepted': return None
    return None if item.get('execution') in MOVING else 'stuck'


def part_view(conn, request_key, project_id):
    """For the task of a part (or of the check) of a run: the run's number, start, state and check, and what the lead handed THAT part and what
    it answered in THAT run. None for any other task."""
    found = child_of(request_key)
    if not found: return None
    root, run, part = found
    anchor = conn.execute('SELECT request_key FROM tasks WHERE id=? AND project_id=?', (root, project_id)).fetchone()
    entry = next((r for r in (view(conn, root, project_id) or {}).get('runs', []) if r['run'] == run), None) if anchor else None
    if entry is None: return None
    mine = next((p for p in entry['parts'] if p['part'] == part), None)
    talk = []
    for kind, payload in conn.execute("SELECT kind, payload FROM events WHERE task_id=? AND kind IN ('hook.exchange','parts.exchange') ORDER BY seq", (root,)):
        row = json.loads(payload)
        if kind == 'hook.exchange':
            if row.get('session') != run or row.get('direction') not in ('delegate', 'return'): continue
            told = row['direction'] == 'delegate'
            if ((row.get('to') if told else row.get('from')) or {}).get('id') != part: continue
            talk.append({'told': told, 'at': row.get('observed_at'), 'text': row.get('text'), 'stderr': row.get('label') == 'stderr'})
        elif row.get('run') == run and row.get('part') == part:      # a run of an older release
            talk.append({'told': row.get('direction') == 'to_part', 'at': row.get('at'), 'text': row.get('text'), 'stderr': False})
    return {'run': run, 'number': entry['number'], 'started_at': entry['started_at'], 'state': entry['state'], 'check': entry['check'],
            'part': part, 'title': (mine or {}).get('title'), 'talk': talk, 'root': root, 'selector': anchor[0], 'key': entry['key']}


MESSAGES_SHOWN = 200


def _party_state(view, ran):
    """The state a party shows for one of its milestones: passed, failed, owner (stopped: it waits for the owner), unknown (not compared with
    the project), recheck (it ran, and that no longer counts) or none (it never ran on this revision)."""
    if view.get('state') in ('passed', 'failed'): return view['state']
    if view.get('state') == 'stopped': return 'owner'
    if view.get('current_unknown'): return 'unknown'
    return 'recheck' if ran else 'none'


def review_events(conn, task_id, providers):
    """(number, payload, time) of every verdict recorded for one of the reviewer milestones in `providers` (milestone -> provider), oldest first.
    The number is what the review screen is opened by; the parties block and the reviews answer count the same way."""
    out = []
    for payload, at in conn.execute("SELECT payload, created_at FROM events WHERE task_id=? AND kind='verdict.recorded' ORDER BY seq", (task_id,)):
        row = json.loads(payload)
        if row.get('milestone') in providers: out.append((len(out) + 1, row, at))
    return out


def _s(value, limit):
    return value[:limit] if isinstance(value, str) else ''


def owner(conn, task_id):
    """What the reader said in this plan's own ledger, oldest first: the words of each approval and acceptance (with the revision, and the option
    chosen when the reader chose one) and each question the reader answered. Nothing else is read."""
    said = []
    for kind, payload, at in conn.execute("SELECT kind, payload, created_at FROM events WHERE task_id=? AND kind IN ('plan.approved','plan.accepted') ORDER BY seq", (task_id,)):
        row = json.loads(payload)
        said.append({'at': at, 'what': 'approved' if kind == 'plan.approved' else 'accepted', 'revision': row.get('revision') if type(row.get('revision')) is int else None,
                     'choice': _s(row.get('chosen'), 100) or None, 'text': _s(row.get('reference'), 500)})
    for payload, answer, at in conn.execute("SELECT payload, answer, updated_at FROM requests WHERE task_id=? AND state='answered' ORDER BY updated_at, id", (task_id,)):
        try: asked, given = json.loads(payload), json.loads(answer or 'null')
        except ValueError: continue
        said.append({'at': at, 'what': 'answered', 'revision': None, 'question': _s((asked or {}).get('question') if isinstance(asked, dict) else None, 300),
                     'choice': _s((given or {}).get('choice') if isinstance(given, dict) else None, 100) or None,
                     'text': _s((given or {}).get('text') if isinstance(given, dict) else None, 500)})
    return sorted(said, key=lambda s: s['at'] or '')


TOKEN_NAMES = (('input', ('input_tokens',)), ('output', ('output_tokens',)), ('cache_write', ('cache_creation_input_tokens',)),
               ('cache_read', ('cache_read_input_tokens', 'cached_input_tokens')))


def _tokens(usage):
    """The token counts a provider reported for one review (the counters sit at the top of the usage or under one more key, by provider), or
    None when it reported none."""
    found = {}

    def walk(value, depth):
        if depth > 3 or not isinstance(value, dict): return
        for name, keys in TOKEN_NAMES:
            for key in keys:
                if type(value.get(key)) is int and name not in found: found[name] = value[key]
        for inner in value.values(): walk(inner, depth + 1)
    walk(usage, 0)
    return {name: found.get(name, 0) for name, _ in TOKEN_NAMES} if found else None


def _receipt(store, state, row):
    """The reviewer receipt a recorded verdict names, or None when it is not the one `verdict run` issued for that plan, revision and milestone
    (the same binding the Work page checks): what is not proven is not shown."""
    from ..ledger import LedgerError
    key = row.get('receipt')
    if not isinstance(key, str) or (row.get('revision'), row.get('milestone'), key) not in state['issued']: return None
    try: body = json.loads(store.read_blob(key))
    except (LedgerError, OSError, ValueError, TypeError): return None
    wanted = {'kind': 'reviewer-receipt', 'plan': row.get('plan'), 'revision': row.get('revision'), 'plan_sha': row.get('plan_sha'),
              'milestone': row.get('milestone'), 'artifact_sha': row.get('artifact_sha')}
    if not isinstance(body, dict) or any(body.get(k) != v for k, v in wanted.items()): return None
    return body if body.get('plan_sha') == (state['revisions'].get(row.get('revision')) or {}).get('sha') else None


def _answered(store, body):
    """The criteria of a receipt with the question the contract asked, the verdict and the file:line notes; and the answer's own words."""
    from ..ledger import LedgerError
    config = body.get('config') if isinstance(body.get('config'), dict) else {}
    asked = {c.get('id'): c.get('question') for c in config.get('criteria') or [] if isinstance(c, dict)}
    rows = []
    for c in body.get('criteria') or []:
        if not isinstance(c, dict): continue
        rows.append({'id': _s(c.get('id'), 100), 'question': _s(asked.get(c.get('id')), 4000),
                     'verdict': c.get('verdict') if c.get('verdict') in ('pass', 'fail', 'inconclusive') else None,
                     'evidence': [{'file': _s(e.get('file'), 300), 'line': e.get('line') if type(e.get('line')) is int else None, 'note': _s(e.get('note'), 2000)}
                                  for e in c.get('evidence') or [] if isinstance(e, dict)]})
    raw = None
    if isinstance(body.get('answer'), str):
        try: raw = store.read_blob(body['answer']).decode('utf-8', 'replace')
        except (LedgerError, OSError, ValueError, TypeError): raw = None
    return rows, raw


def reviews(conn, store, state, contract, task_id):
    """Every review recorded for the reviewer milestones of a plan, oldest first: when, how long, who answered, the tokens, each question with its
    verdict and file:line notes, the answer's own words (the first RAW_SHOWN characters), and the review before and after of the same milestone.
    A review whose receipt is not proven is listed with its recorded result and nothing else."""
    providers = {m['id']: (m['verifier'].get('config') or {}).get('provider') or '' for m in contract['milestones'] if m['verifier']['type'] == 'reviewer'}
    out, before = [], {}
    for n, row, at in review_events(conn, task_id, providers):
        body = _receipt(store, state, row)
        review = {'n': n, 'at': at, 'milestone': row['milestone'], 'revision': row.get('revision'), 'result': row.get('result'), 'proven': body is not None,
                  'provider': _s((body or {}).get('provider') or row.get('provider') or providers[row['milestone']], 60) or None,
                  'model': _s((body or {}).get('model') or row.get('model'), 100) or None, 'started': _s((body or {}).get('started'), 40) or None,
                  'seconds': (body or {}).get('seconds') if type((body or {}).get('seconds')) in (int, float) else None,
                  'tokens': _tokens((body or {}).get('usage')), 'criteria': [], 'answer': None, 'answer_cut': False,
                  'previous': before.get(row['milestone']), 'next': None}
        if body:
            review['criteria'], raw = _answered(store, body)
            if raw is not None: review['answer'], review['answer_cut'] = raw[:RAW_SHOWN], len(raw) > RAW_SHOWN
        if review['previous']: out[review['previous'] - 1]['next'] = n
        before[row['milestone']] = n
        out.append(review)
    return out


RAW_SHOWN = 20000


def parties(conn, task_id, contract, milestones, verdicts, revision):
    """The parties of a plan under contract that was not run as parts: one reviewer for each provider its reviewer milestones name, with every
    review recorded; its command milestones; and the messages the sessions bound to the plan sent and received, under the names the ledger
    recorded, the first 200 characters of each (the newest MESSAGES_SHOWN, oldest first)."""
    from .tracking_sessions import _key
    seen = {m['id']: m for m in milestones}
    ran = {v.get('milestone') for v in verdicts if v.get('revision') == revision}
    reviewers, commands, provider_of = {}, [], {}
    for m in contract['milestones']:
        kind, mine = m['verifier']['type'], seen.get(m['id'])
        if mine is None or kind not in ('reviewer', 'command'): continue
        state = {'id': m['id'], 'state': _party_state(mine, m['id'] in ran)}
        if kind == 'command':
            commands.append(state)
            continue
        provider = provider_of[m['id']] = (m['verifier'].get('config') or {}).get('provider') or ''
        reviewers.setdefault(provider, {'provider': provider, 'milestones': [], 'reviews': []})['milestones'].append(state)
    for n, row, at in review_events(conn, task_id, provider_of):
        reviewers[provider_of[row['milestone']]]['reviews'].append({'n': n, 'at': at, 'milestone': row['milestone'], 'result': row.get('result')})
    messages = []
    for (payload,) in conn.execute("SELECT payload FROM events WHERE task_id=? AND kind='hook.exchange' "
                                   "AND json_extract(payload,'$.direction') IN ('send','receive') ORDER BY seq", (task_id,)):
        row = json.loads(payload)
        text = row.get('text') or ''
        messages.append({'at': row.get('observed_at'), 'from': {k: (row.get('from') or {}).get(k) for k in ('role', 'id', 'name')},
                         'to': {k: (row.get('to') or {}).get(k) for k in ('role', 'id', 'name')},
                         'text': text[:200], 'more': len(text) > 200 or bool(row.get('cut_from')), 'key': _key(row.get('session') or '')})
    messages.sort(key=lambda m: m['at'] or '')
    return {'reviewers': list(reviewers.values()), 'commands': commands, 'messages': messages[-MESSAGES_SHOWN:],
            'older': max(0, len(messages) - MESSAGES_SHOWN)}


def view(conn, root, project_id, words=True):
    """The runs of the plan whose anchor task is `root`, or None when no run was ever started on it. words=False: the records that hold a
    hand-over or a reply are not read, so every part comes without its `brief` and `answered` (for a page that may show neither)."""
    kinds = KINDS if words else tuple(k for k in KINDS if k not in ('hook.exchange', 'parts.exchange'))
    marks = ','.join('?' for _ in kinds)
    events = [(r[0], json.loads(r[1])) for r in conn.execute(f'SELECT kind, payload FROM events WHERE task_id=? AND kind IN ({marks}) ORDER BY seq',
                                                              (root, *kinds))]
    started = _in_start_order([p for kind, p in events if kind == 'parts.started'])
    if not started: return None
    number = {p['run']: n for n, p in enumerate(started, 1)}
    runs, sessions, totals = {}, {}, {}
    for kind, p in events:
        if kind == 'parts.started':
            runs[p['run']] = {'number': number[p['run']], 'run': p['run'], 'started_at': p.get('at'), 'finished_at': None, 'state': 'running',
                              'recovered': False, 'cause': None, 'check': {'state': 'none', 'seconds': None},
                              'parts': {i['id']: _part(i['id'], i.get('title'), p.get('model')) for i in p['parts']}}
            continue
        if kind == 'hook.usage':
            sessions[p.get('session')] = {'session': p.get('session'), 'model': p.get('model'), 'tokens': p.get('tokens')}     # the latest row wins
            continue
        if kind == 'hook.exchange':
            run = runs.get(p.get('session'))
            if run is None: continue            # a message between sessions, not a hand-over or reply of a part
            told = p.get('direction') == 'delegate'
            part = run['parts'].get(((p.get('to') if told else p.get('from')) or {}).get('id'))
            if part is None: continue
            if told: part['brief'] = p.get('text')
            elif p.get('label') != 'stderr': part['answered'] = True      # what a failed part left on stderr is not its reply
            part['attempt'] = part['attempt'] or (p.get('host') or {}).get('attempt')
            continue
        run = runs.get(p.get('run'))
        if run is None: continue
        if kind == 'parts.exchange':          # a run of an older release
            part = run['parts'].get(p.get('part'))
            if part is None: continue
            if p.get('direction') == 'to_part': part['brief'] = p.get('text')
            else: part['answered'] = True
            part['attempt'] = part['attempt'] or p.get('attempt')
        elif kind == 'parts.part_finished':
            part = run['parts'].get(p.get('part'))
            if part is None: continue
            part.update(state=STATES.get(p.get('state'), 'unknown'), attempt=p.get('attempt') or part['attempt'], seconds=p.get('seconds'),
                        spent=p.get('spent'), unit=p.get('unit'), reason=p.get('reason'), tokens=p.get('tokens'))
            if type(p.get('spent')) in (int, float): totals[p.get('unit')] = totals.get(p.get('unit'), 0) + p['spent']
        elif kind == 'parts.merged':
            for ident in p.get('conflicts') or []:
                if ident in run['parts']: run['parts'][ident].update(state='failed', reason='merge_conflict')
        elif kind == 'parts.checked':
            run['check'] = {'state': p.get('state') or 'unknown', 'seconds': p.get('seconds')}
        elif kind == 'parts.finished':
            state = p.get('state')
            run.update(finished_at=p.get('at'), state=state if state in ('done', 'interrupted') else 'failed', cause=p.get('cause') or run['cause'])
        elif kind == 'parts.recovered':
            run.update(recovered=True, cause=p.get('cause') or run['cause'])
            for entry in p.get('parts') or []:
                settled = entry.get('state') == 'settled'      # else recovery could not prove the tree stopped: the part stays unknown
                if entry.get('id') == 'check':
                    if run['check']['state'] in ('none', 'unknown'): run['check'] = {'state': 'stopped' if settled else 'unknown', 'seconds': None}
                    continue
                part = run['parts'].get(entry.get('id'))
                if part is None: continue
                part['attempt'] = part['attempt'] or entry.get('attempt')
                if entry.get('tokens'): part['tokens'] = entry['tokens']
                if settled and part['state'] == 'unknown': part.update(state='interrupted', reason=part['reason'] or 'stopped_by_recovery')
    for ident, key in conn.execute('SELECT id, request_key FROM tasks WHERE project_id=? AND request_key LIKE ?', (project_id, f'wf:{root}:parts-%')):
        found = child_of(key)
        part = runs.get(found[1], {}).get('parts', {}).get(found[2]) if found else None
        if part is not None: part['task_id'] = ident
        elif found and found[2] == 'check' and found[1] in runs: runs[found[1]]['check_task_id'] = ident
    from .tracking_sessions import _key          # the name the Sessions page gives a session: a run is one there
    ordered = sorted(runs.values(), key=lambda r: r['number'])
    for run in ordered:
        run['parts'] = list(run['parts'].values())
        run['key'] = _key(run['run'])
    ended = [r['finished_at'] for r in ordered if r['finished_at']]
    return {'agents': len({p['part'] for r in ordered for p in r['parts'] if p['attempt']}),     # AI sessions: parts that had one; not the check
            'runs': ordered,
            'spent': [{'unit': unit, 'total': round(total, 10)} for unit, total in totals.items()],
            'seconds': _span(ordered[0]['started_at'], max(ended)) if ended else None,
            'passed_runs': [r['number'] for r in ordered if r['check']['state'] == 'passed'],
            'sessions': list(sessions.values())}
