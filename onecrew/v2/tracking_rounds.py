"""TRANGE3: the story of one plan for the task page, read-only. One short read transaction of the ledger gives the owner's turn, the five steps,
who handed what to whom, and the rounds (one per approved revision, plus one per proposed revision newer than the last approval) with the
approvals, hand-overs, replies and checks of each (rounds newest first; the entries of a round oldest first, as in the E3 mockup). A projection of records that already exist (plan.*, verdict.recorded,
hook.exchange): no ledger field is added, nothing is written, nothing is asked of a model. The answer passes tracking.outward.

Words that are not in the ledger are made here, in Vietnamese: the short name (the contract title without its code), the subtitle of a column
(`column`), the five step labels. The older answers of the page (`/api/overview`, `/api/task`) are not touched by this module.
"""
import datetime as dt
import json
import re

from ..ledger import LedgerError
from . import namespaces, plan as plans, result_line, tracking, tracking_list, tracking_text

EPOCH = dt.datetime.min.replace(tzinfo=dt.timezone.utc)
# every Vietnamese word below goes through tracking_text.t() where it is used (English table: "TRANGE3 part 1" block of tracking_text.PY)
NOTE = 'Trang này chỉ để xem: trả lời trong phiên AI'
STEPS = (('approve', 'Duyệt'), ('work', 'Làm'), ('verdict', 'Máy kiểm'), ('review', 'Soát độc lập'), ('try', 'Bạn thử'))
SUBTITLES = {'waiting_owner': 'chờ bạn từ {at}', 'running': 'đang chạy máy kiểm', 'waiting_ai': 'chờ AI từ {at}', 'todo': 'chưa bắt đầu',
             'done': 'xong lúc {at}'}
EXCHANGE_KINDS = ('hook.exchange',)
PLAN_KINDS = ('plan.proposed', 'plan.amended', 'plan.approved', plans.RECORD_KIND, 'verdict.recorded')
DUPLICATE_SECONDS = 60
CALL_KEY = 'claude:call:'          # the key of one call of a tool (the hook writes it on every row of that call); an agent key is shared by the calls of one agent


# ---- time and names ----------------------------------------------------------------------------------------------------------------------

def _stamp(*texts):
    """(datetime, iso text) of the first readable time among `texts`, else (None, None)."""
    for text in texts:
        when = tracking._at(text) if text else None
        if when: return when, tracking._iso(when)
    return None, None


def _hm(text):
    when = tracking._at(text) if text else None
    return when.astimezone().strftime('%H:%M') if when else ''


def short_name(title):
    """The contract title without its code: 'TRANGE3: trang theo dõi: cột…' gives 'trang theo dõi'. A title with no code keeps its first clause."""
    parts = [p.strip() for p in str(title or '').split(':') if p.strip()]
    if len(parts) > 1 and re.fullmatch(r'[A-Z0-9][A-Z0-9._-]*', parts[0]): parts = parts[1:]
    return tracking.short_title(parts[0], 80) if parts else ''


def _party(party):
    """The name of one side of an exchange as the page prints it."""
    party = party if isinstance(party, dict) else {}
    role, name = party.get('role'), party.get('name') or party.get('id')
    if role == 'lead': return 'Lead'
    if role == 'subagent': return name or tracking_text.t('Vai')
    return name or tracking_text.t('Phiên khác' if role in ('session', 'new_session') else 'Phần việc')


def _role_name(roles, *words):
    """The role of the contract's assignment a hand-over is for: its name equal to, or a word in, the target name (subagent_type) or the label;
    None when no role matches (the words handed over are not searched)."""
    for role in roles:
        if any(w and w.casefold() == role.casefold() for w in words): return role
    for w in words:
        for role in roles:
            if w and re.search(r'(?<![\w-])' + re.escape(role.casefold()) + r'(?![\w-])', w.casefold()): return role
    return None


def _effective(state):
    """The revision in force: the newest APPROVED one, or the latest when none is approved (the latest may be only a proposal)."""
    return (state.get('approved') or {}).get('revision') or state['latest']


# ---- the column of the list ----------------------------------------------------------------------------------------------------------

def _subtitle(sub, since):
    words = tracking_text.t(SUBTITLES[sub])
    return words.format(at=_hm(since) or '--:--') if '{at}' in words else words


def column(item, now=None):
    """{'group', 'sub', 'subtitle', 'since'} of one item of tracking.overview(): 'need' (waits for the owner), 'ai' (doing, checking, not started)
    or 'done', and what the line under the name says. `since` is the last time the ledger shows for it (a question's own time when asked)."""
    first = tracking_list.group(item)
    last = (item.get('last_update') or {}).get('at')
    activity = (item.get('situation') or {}).get('activity') or {}
    if first == 'need':
        sub, since = 'waiting_owner', ((item.get('needs_user') or [{}])[0].get('asked_at') or last)
    elif first == 'done': sub, since = 'done', last
    elif first == 'todo': sub, since = 'todo', None
    elif activity.get('running'): sub, since = 'running', activity.get('since') or last
    else: sub, since = 'waiting_ai', last
    return {'group': {'need': 'need', 'done': 'done'}.get(first, 'ai'), 'sub': sub, 'subtitle': _subtitle(sub, since), 'since': since}


# ---- what the ledger holds ----------------------------------------------------------------------------------------------------------

def _events(conn, task_id):
    """The plan, verdict and exchange events of the anchor task, oldest first, each with its readable time."""
    kinds = PLAN_KINDS + EXCHANGE_KINDS
    marks = ','.join('?' for _ in kinds)
    out = []
    for seq, kind, payload, created in conn.execute(f'SELECT seq, kind, payload, created_at FROM events WHERE task_id=? AND kind IN ({marks}) ORDER BY seq',
                                                    (task_id, *kinds)):
        p = json.loads(payload)
        if not isinstance(p, dict): continue
        when, at = _stamp(p.get('observed_at') if kind in EXCHANGE_KINDS else p.get('at'), created)
        out.append({'seq': seq, 'kind': kind, 'p': p, 'when': when, 'at': at})
    return out


def _contracts(rd, state):
    """{revision: contract} of every revision whose file can be read."""
    out = {}
    for revision in state['revisions']:
        try: out[revision] = plans.load(rd, state, revision)[0]
        except (LedgerError, OSError, ValueError, KeyError): pass
    return out


def _approvals(state, events):
    """{revision: first approving event}: the owner's plan.approved rows that match their revision and the machine's carried approvals."""
    carried = {r['seq'] for r in state['recorded']}
    found = {}
    for e in events:
        p, revision = e['p'], e['p'].get('revision')
        if revision not in state['revisions']: continue
        if e['kind'] == 'plan.approved' and (not p.get('sha') or p['sha'] == state['revisions'][revision].get('sha')) or \
                e['kind'] == plans.RECORD_KIND and e['seq'] in carried:
            found.setdefault(revision, e)
    return found


def _order(e):
    return e['when'] or EPOCH, e['seq']


# ---- rounds ---------------------------------------------------------------------------------------------------------------------------

def _make_rounds(state, events):
    """The rounds in opening order, one for EVERY revision: an approved one ('Lần n · Bản k', opens at its first approval) and a never-approved one
    ('Đề xuất bản k', opens at its proposal), the latter also when a newer revision was approved after it (the page tags it 'bản k đã thay')."""
    approved = _approvals(state, events)
    proposed = {}
    for e in events:
        if e['kind'] in ('plan.proposed', 'plan.amended'): proposed.setdefault(e['p'].get('revision'), e)
    rounds = [{'key': f'rev-{r}', 'kind': 'approved', 'revision': r, 'opens': approved[r]['when'] or EPOCH, 'loose': []} for r in sorted(approved)]
    for number, one in enumerate(rounds, 1): one['number'] = number
    rounds += [{'key': f'prop-{r}', 'kind': 'proposed', 'revision': r, 'number': None, 'loose': [],
                'opens': (proposed.get(r) or {}).get('when') or EPOCH} for r in sorted(state['revisions']) if r not in approved]
    rounds.sort(key=lambda one: (one['opens'], one['revision']))
    return rounds


def _place(rounds, revision, when):
    """The round a record belongs to: the one of its own revision when it has one, else the round open at its time (the first before any)."""
    own = next((one for one in rounds if one['revision'] == revision), None)
    if own is not None: return own
    best = rounds[0]
    for one in rounds:
        if one['opens'] <= (when or EPOCH): best = one
    return best


def _checks(entries):
    """Consecutive checks of one milestone and kind become one entry ('Máy kiểm chạy n lần'); the others are kept. `entries` oldest first."""
    out = []
    for e in entries:          # design D3: ONLY checks that follow one another merge; any entry between (another milestone's check too) starts a new one
        before = out[-1] if out else None
        if e['kind'] in ('verdict', 'review') and before and before['kind'] == e['kind'] and before['milestone'] == e['milestone']:
            before.update(runs=before['runs'] + 1, at=e['at'], result=e['result'], _w=e['_w'], _s=e['_s'])
            for key in ('passes', 'failures', 'inconclusive'): before[key] += e[key]
        else: out.append(e)
    for e in out:
        if e['kind'] in ('verdict', 'review'):
            word = 'Máy kiểm' if e['kind'] == 'verdict' else 'Soát độc lập'
            e['title'] = tracking_text.t(word) if e['runs'] == 1 else tracking_text.t(word + ' chạy {n} lần').format(n=e['runs'])
    return out


def _check_entry(e, kind):
    result = e['p'].get('result')
    return {'kind': kind, 'at': e['at'], 'milestone': e['p'].get('milestone'), 'runs': 1, 'passes': int(result == 'pass'), 'failures': int(result == 'fail'),
            'inconclusive': int(result == 'inconclusive'), 'result': result, 'title': '', '_w': e['when'], '_s': e['seq']}


def _kind_of(p, kinds, by_revision):
    """The verifier type of one run: the table of the contract of ITS revision, else what its receipt shows (an independence level = a reviewer), else the newest table."""
    own = by_revision.get(p.get('revision')) or {}
    if p.get('milestone') in own: return own[p['milestone']]
    if 'independence' in p: return 'reviewer'
    return kinds.get(p.get('milestone'), 'command')


def _plan_entries(events, kinds, by_revision):
    """[(revision or None, entry)] of the proposals, approvals and checks, in the order of the ledger. An owner-manual check has no entry."""
    out = []
    for e in events:
        p = e['p']
        if e['kind'] in ('plan.proposed', 'plan.amended'):
            entry = {'kind': 'proposal', 'at': e['at'], 'revision': p.get('revision'), 'text': tracking.clean(p.get('reason') or p.get('title'), 200) or ''}
        elif e['kind'] in ('plan.approved', plans.RECORD_KIND):
            entry = {'kind': 'approval', 'at': e['at'], 'revision': p.get('revision'), 'by': p.get('by') or 'machine',
                     'text': tracking.clean(p.get('reference'), 200) if p.get('reference') else ''}
        elif e['kind'] == 'verdict.recorded':
            mine = _kind_of(p, kinds, by_revision)
            if mine == 'owner-manual': continue
            entry = _check_entry(e, 'review' if mine == 'reviewer' else 'verdict')
        else: continue
        entry.update(_w=e['when'], _s=e['seq'])
        out.append((p.get('revision'), entry))
    return out


# ---- exchanges ------------------------------------------------------------------------------------------------------------------------

def _rows(events):
    """The hook.exchange records, oldest first, as flat rows."""
    rows = []
    for e in events:
        if e['kind'] != 'hook.exchange': continue
        p = e['p']
        rows.append({'seq': e['seq'], 'when': e['when'], 'at': e['at'], 'direction': p.get('direction'), 'from': p.get('from') or {}, 'to': p.get('to') or {},
                     'keys': [k for k in p.get('keys') or [] if isinstance(k, str)], 'text': p.get('text') or '', 'label': p.get('label'), 'hidden': False,
                     'host': p.get('host') if isinstance(p.get('host'), dict) else {}})
    rows.sort(key=_order)
    return rows


def _host_stamp(row):
    """The ' (patch … · soát … · kỹ năng …)' tag of one reply: which patch it returned, which diff it reviewed, which skill it used ('' when the
    row shows none). Plain text appended AFTER result_line.shown ran, so shown cuts nothing of it and tracking.outward keeps it as it is."""
    host = row.get('host') or {}
    parts = []
    if isinstance(host.get('patch'), str) and host['patch']: parts.append('patch ' + host['patch'][:12])
    if isinstance(host.get('reviewed'), str) and host['reviewed']: parts.append('soát ' + host['reviewed'][:12])
    if isinstance(host.get('skill'), str) and host['skill'] and isinstance(host.get('skill_sha'), str): parts.append('kỹ năng ' + host['skill'] + ' ' + host['skill_sha'][:12])
    return ' (' + ' · '.join(parts) + ')' if parts else ''


def _shown_stamped(row):
    """result_line.shown(row['text']) with the row's host tag appended to its 'text' (the dict keeps its 'raw' flag; no tag leaves the shown dict unchanged)."""
    s = result_line.shown(row['text'])
    return dict(s, text=s['text'] + _host_stamp(row))


def _identity(party):
    return party.get('role'), party.get('id') or party.get('name')


def _join(rows):
    """Group the rows that share a key (through any row, hidden or not) and hide the repeats (same sender, receiver and words within a minute of
    the one kept: their keys join its group; a hidden repeat points to the row kept in `dup`). A background launch that has its reply later in its
    group is hidden too, but it is not a repeat: it is not counted anywhere."""
    parent = {}

    def top(key):
        while parent.setdefault(key, key) != key:
            parent[key] = parent[parent[key]]
            key = parent[key]
        return key

    def union(a, b): parent[top(b)] = top(a)
    for r in rows:
        for key in r['keys'][1:]: union(r['keys'][0], key)
    kept = {}
    for r in rows:
        if r['direction'] == 'internal' or not r['text'].strip(): continue
        same = (_identity(r['from']), _identity(r['to']), r['text'])
        before = kept.get(same)
        if before and r['when'] and before['when'] and 0 <= (r['when'] - before['when']).total_seconds() < DUPLICATE_SECONDS:
            r['hidden'], r['dup'] = True, before
            if before['keys'] and r['keys']: union(before['keys'][0], r['keys'][0])
        else: kept[same] = r
    for r in rows: r['group'] = top(r['keys'][0]) if r['keys'] else None
    last_return = {r['group']: n for n, r in enumerate(rows) if r['direction'] == 'return' and r['group'] is not None}
    for n, r in enumerate(rows):
        if r['direction'] == 'internal' and last_return.get(r['group'], -1) > n:      # a background launch that has its reply: the reply says it all
            r['hidden'] = True


def _agents(members):
    """The ids of the sub-agent a group of rows speaks for: from the agent keys and the ids on the rows."""
    ids = {k.split(':', 2)[2] for r in members for k in r['keys'] if k.startswith('claude:agent:') and not k.startswith('claude:agent:sha256:')}
    ids |= {(r['from'] if r['direction'] == 'return' else r['to']).get('id') for r in members if r['direction'] in ('return', 'delegate')}
    return {i for i in ids if i}


def _delegations(rows, roles_at):
    """One delegation per visible delegate row (one call of Agent or Task, whatever keys it shares with others): the returns that carry its own
    keys (the call id, then the agent id a row of that call showed) and the follow-up messages and replies to its agent. Rows used are marked.
    `roles_at(row)`: the role names of the contract in force when the row was written. -> list oldest first."""
    found = [{'delegates': [r], 'replies': [], 'followups': [], 'members': [r], 'keys': set(r['keys']), 'start': r}
             for r in rows if r['direction'] == 'delegate' and not r['hidden']]
    kept = {id(d['start']): d for d in found}
    for r in rows:
        if r['direction'] == 'delegate' and r['hidden'] is True and id(r.get('dup')) in kept: kept[id(r['dup'])]['keys'].update(r['keys'])
    pending, progress = [r for r in rows if r['direction'] in ('return', 'internal')], True
    while progress:                 # a row that names only the agent finds its call through a row that names both
        progress = False
        for r in list(pending):
            hits = [d for d in found if d['keys'].intersection(r['keys'])]
            if not hits: continue
            own = [d for d in hits if any(k.startswith(CALL_KEY) and k in d['keys'] for k in r['keys'])]     # the id of its own call always wins
            if own: d = ([x for x in own if _order(x['start']) <= _order(r)] or own)[-1]
            elif len(hits) == 1: d = hits[0]
            else: d = ([x for x in hits if _order(x['start']) <= _order(r)] or hits)[-1]          # only a key shared by calls: the latest call before it
            if own or len(hits) == 1:
                taken = {k for x in found if x is not d for k in x['keys'] if k.startswith(CALL_KEY)}      # learn the agent key, never another call's own key
                d['keys'].update(k for k in r['keys'] if k not in taken)
            d['members'].append(r)
            pending.remove(r)
            progress = True
    for d in found:
        d['replies'] = [r for r in d['members'] if r['direction'] == 'return' and not r['hidden']]
        d['agents'] = _agents(d['members'])
    for r in rows:
        if r['hidden'] or r['direction'] not in ('send', 'receive'): continue
        sender, receiver = r['from'], r['to']
        mine = [d for d in found if (receiver if r['direction'] == 'send' else sender).get('id') in d['agents']
                and _order(d['start']) <= _order(r)]
        if not mine: continue
        d = mine[-1]
        r['hidden'] = None                      # used by a delegation: neither a message nor a repeat
        d['followups' if r['direction'] == 'send' else 'replies'].append(r)
    unmatched = 0
    for d in found:
        s = d['start']
        d['label'] = s.get('label') or s['to'].get('name') or ''
        d['role'] = _role_name(roles_at(s), s['to'].get('name'), s.get('label'))
        if d['role'] is None:
            unmatched += 1
            d['role'] = tracking_text.t('Vai {n}').format(n=unmatched)
    return found


def _delegation_entry(d):
    items = [(r, 'delegate') for r in d['delegates']] + [(r, 'followup') for r in d['followups']] + [(r, 'reply') for r in d['replies']]
    items.sort(key=lambda pair: _order(pair[0]))
    last = max(d['replies'], key=_order, default=None)
    return {'kind': 'delegation', 'at': d['start']['at'], 'role': d['role'], 'label': d['label'], 'start': d['start']['at'],
            'end': last['at'] if last else None, 'followups': len(d['followups']), 'replies': len(d['replies']),
            'result': _shown_stamped(last) if last else None,
            'items': [{'kind': kind, 'at': r['at'], 'text': _shown_stamped(r)} for r, kind in items],
            '_w': d['start']['when'], '_s': d['start']['seq']}


def _message_entry(r):
    sender = r['from']
    return {'kind': 'message', 'at': r['at'], 'from': _party(sender), 'to': _party(r['to']),
            'side': {'lead': 'lead', 'subagent': 'role'}.get(sender.get('role'), 'other'), 'text': _shown_stamped(r),
            '_w': r['when'], '_s': r['seq']}


# ---- the story ------------------------------------------------------------------------------------------------------------------------

def _earlier_failures(state):
    """[{'milestone', 'failures', 'revisions'}]: the 'fail' verdicts of the revisions before the one in force (the newest approved revision, or the
    latest when none is approved; a revision that is only proposed does not hide them), by milestone (inconclusive is not counted)."""
    found = {}
    for v in state['verdicts']:
        if v.get('result') == 'fail' and v.get('revision', 0) < _effective(state):
            one = found.setdefault(v['milestone'], {'milestone': v['milestone'], 'failures': 0, 'revisions': []})
            one['failures'] += 1
            if v['revision'] not in one['revisions']: one['revisions'].append(v['revision'])
    return [dict(one, revisions=sorted(one['revisions'])) for one in found.values()]


def _step(state, item, kinds, key, by_revision):
    """('state', 'note') of one check step ('verdict' or 'review') for the latest revision. The milestones of the latest revision take its
    verifier types; each past run takes the type of its own revision (`_kind_of`)."""
    wanted = 'reviewer' if key == 'review' else 'command'
    mine = [m for m in item.get('milestones') or [] if kinds.get(m['id'], 'command') == wanted]
    total = sum(1 for v in state['verdicts'] if _kind_of(v, kinds, by_revision) == wanted and v.get('result') == 'fail')
    word = tracking_text.t
    if not mine: return ('done' if state['status'] == 'accepted' else 'todo'), word('không có mốc này')
    if any(m['state'] in ('failed', 'stopped') and m.get('result') == 'fail' and not m.get('stale') for m in mine): return 'failed', word('trượt {n} lần').format(n=total)
    if all(m['state'] == 'passed' and not m.get('stale') and not m.get('needs_recheck') for m in mine):
        return 'done', word('đạt · trước đó trượt {n} lần').format(n=total) if total else word('đạt')
    ran = any(v['revision'] == state['latest'] and _kind_of(v, kinds, by_revision) == wanted for v in state['verdicts'])
    return ('now' if ran or ((item.get('situation') or {}).get('activity') or {}).get('running') else 'todo'), ''


def _steps(state, item, kinds, delegated, by_revision=None):
    """The five steps of the plan's latest revision: approve, work, verdict, review, try."""
    status, needs = state['status'], {n.get('kind') for n in item.get('needs_user') or []}
    approved = status != 'proposed' and bool(state['approved'] or status == 'accepted')
    verdict, review = _step(state, item, kinds, 'verdict', by_revision or {}), _step(state, item, kinds, 'review', by_revision or {})
    word = tracking_text.t
    given = word('{n} lần giao').format(n=delegated) if delegated else ''
    if not approved: work = ('todo', '')
    elif status == 'accepted' or verdict[0] == 'done' or verdict[0] == 'now': work = ('done', given)
    else: work = ('now', given)
    revision = state['latest']
    steps = {'approve': ('done', word('bản {k}').format(k=revision)) if approved else ('now', word('chờ bạn duyệt bản {k}').format(k=revision)), 'work': work,
             'verdict': verdict, 'review': review,
             'try': ('done' if status == 'accepted' else 'now' if needs & {'accept', 'owner_try'} else 'todo', '')}
    return [{'key': key, 'label': word(label), 'state': steps[key][0], 'note': steps[key][1]} for key, label in STEPS]


def _waiting_since(item, state, events):
    """When the owner's turn began: a question's own time, the proposal of the revision to approve, the check that made acceptance ready."""
    needs = item.get('needs_user') or []
    if not needs: return None
    need = needs[0]
    if need.get('kind') == 'request': return _stamp(need.get('asked_at'))[1]
    latest = state['latest']
    if need.get('kind') == 'approve':
        proposal = next((e for e in events if e['kind'] in ('plan.proposed', 'plan.amended') and e['p'].get('revision') == latest), None)
        return proposal['at'] if proposal else None
    if need.get('kind') in ('accept', 'owner_try'):
        passed = [e for e in events if e['kind'] == 'verdict.recorded' and e['p'].get('revision') == latest and e['p'].get('result') == 'pass']
        approval = _approvals(state, events).get(latest)
        return (passed[-1] if passed else approval or {}).get('at')
    return (item.get('last_update') or {}).get('at')


def _turn(item, col, waiting):
    """Whose turn it is and for what: the owner (with how to try it), the AI, or nobody when done."""
    needs = item.get('needs_user') or []
    if col['group'] == 'need':
        need = needs[0] if needs else {}
        steps = []
        if need.get('kind') == 'owner_try': steps = need.get('steps') or ([need['owner_ask']] if need.get('owner_ask') else [])
        steps = steps or (item.get('owner_view') or {}).get('acceptance_steps') or []
        return {'who': 'owner', 'what': tracking.clean(need.get('owner_ask') or need.get('question'), 300) or '', 'since': waiting or col['since'],
                'how_to_test': [tracking.clean(s, 300) for s in steps], 'note': tracking_text.t(NOTE)}
    situation = item.get('situation') or {}
    what = tracking.clean(situation.get('next') or situation.get('reason'), 300) or ''
    return {'who': 'ai' if col['group'] == 'ai' else None, 'what': what if col['group'] == 'ai' else '', 'since': col['since'], 'how_to_test': [],
            'note': tracking_text.t(NOTE)}


def _build(reader, conn, row, item):
    rd = tracking._Joined(reader.state_root, row['project_id'], row['project_path'], conn)
    state = plans.derive(rd, conn, row['request_key'])
    contracts = _contracts(rd, state)
    kinds, by_revision = {}, {}
    for revision in sorted(contracts):
        by_revision[revision] = {m['id']: m['verifier']['type'] for m in contracts[revision].get('milestones') or [] if isinstance(m.get('verifier'), dict)}
        kinds.update(by_revision[revision])          # the newest revision wins: the steps speak of the latest contract
    events = _events(conn, row['id'])
    approvals = _approvals(state, events)

    def roles_at(call):
        """The role names of the contract approved last before `call` (none when no revision was approved by then)."""
        before = [(a, revision) for revision, a in approvals.items() if _order(a) < _order(call)]
        if not before: return []
        found = (contracts.get(max(before, key=lambda pair: _order(pair[0]))[1]) or {}).get('assignment') or {}
        return [r['name'] for r in found.get('roles') or [] if isinstance(r, dict) and isinstance(r.get('name'), str)]
    rows = _rows(events)
    _join(rows)
    delegations = _delegations(rows, roles_at)
    rounds = _make_rounds(state, events)
    for revision, entry in _plan_entries(events, kinds, by_revision): _place(rounds, revision, entry['_w'])['loose'].append(entry)
    used = {id(x) for d in delegations for x in d['delegates'] + d['replies']}
    for d in delegations:
        entry = _delegation_entry(d)
        _place(rounds, None, entry['_w'])['loose'].append(entry)
    for r in rows:
        if r['hidden'] is False and r['direction'] != 'internal' and r['text'].strip() and id(r) not in used:
            _place(rounds, None, r['when'])['loose'].append(_message_entry(r))
    hidden = sum(1 for r in rows if r['hidden'] is True and r['direction'] != 'internal' and r.get('dup') is not None)
    col = column(item)
    waiting = _waiting_since(item, state, events) if col['group'] == 'need' else None
    if waiting: col = dict(col, since=waiting, subtitle=_subtitle('waiting_owner', waiting))
    if col['group'] == 'done':
        ended = (state.get('accepted') or state.get('closed') or {}).get('at')
        if ended: col = dict(col, since=ended, subtitle=_subtitle('done', ended))
    out_rounds = []
    for one in sorted(rounds, key=lambda x: (x['opens'], x['revision']), reverse=True):
        entries = _checks(sorted(one['loose'], key=lambda e: (e['_w'] or EPOCH, e['_s'])))
        fails = sum(e['failures'] for e in entries if e['kind'] in ('verdict', 'review'))
        word, k = tracking_text.t, one['revision']
        tags = [word('trượt {n} lần').format(n=fails)] if fails else []
        if k < _effective(state): tags.append(word('bản {k} đã thay').format(k=k))
        out_rounds.append({'key': one['key'], 'kind': one['kind'], 'revision': k, 'number': one['number'],
                           'title': word('Lần {n} · Bản {k}').format(n=one['number'], k=k) if one['kind'] == 'approved' else word('Đề xuất bản {k}').format(k=k),
                           'open': not out_rounds, 'failures': fails, 'tags': tags,
                           'entries': [{k: v for k, v in e.items() if not k.startswith('_')} for e in entries]})
    who = []
    for d in delegations:
        last = max(d['replies'], key=_order, default=None)
        who.append({'kind': 'role', 'from': 'Lead', 'to': d['role'], 'label': d['label'], 'start': d['start']['at'],
                    'end': last['at'] if last else None, 'followups': len(d['followups']), 'replies': len(d['replies']),
                    'status': 'replied' if d['replies'] else 'working',
                    'result': _shown_stamped(last) if last else None})
    for kind, name in (('verdict', 'Máy kiểm'), ('review', 'Soát độc lập')):
        mine = [e for one in out_rounds for e in one['entries'] if e['kind'] == kind]
        who.append({'kind': kind, 'from': 'Lead', 'to': tracking_text.t(name), **{k: sum(e[k] for e in mine) for k in ('passes', 'failures', 'inconclusive')}})
    title = item.get('headline') or item.get('title') or ''
    return {'plan': state['name'], 'project_id': row['project_id'], 'short_name': short_name(title), 'group': col['group'], 'sub': col['sub'],
            'subtitle': col['subtitle'], 'since': col['since'], 'turn': _turn(item, col, waiting), 'waiting_since': waiting,
            'steps': _steps(state, item, kinds, len(delegations), by_revision), 'earlier_failures': _earlier_failures(state), 'rounds': out_rounds, 'who': who,
            'hidden': hidden, 'hidden_text': tracking_text.t('Đã ẩn {n} tin trùng').format(n=hidden) if hidden else '', 'read_only': True}


def _exists(conn, plan, project_id):
    """Is there any root of that plan name (in the project, when given)?"""
    name, explicit = namespaces.parse(plan)
    keys = (explicit,) if explicit else (namespaces.LEGACY + name, namespaces.NAMESPACED + name)
    sql = f"SELECT 1 FROM tasks WHERE request_key IN ({','.join('?' for _ in keys)})" + (' AND project_id=?' if project_id else '')
    return conn.execute(sql, (*keys, *([project_id] if project_id else []))).fetchone() is not None


def story(state_root, plan, *, project_id=None, now=None, reuse_seconds=0, comparison=True):
    """The story of plan `plan` (see the module words), or None when the ledger has no such plan; any other LedgerError (a plan name in two
    projects, an unreadable ledger) is raised, as tracking.detail raises it. 'bản k đã thay' and `earlier_failures` compare with the revision in
    force (newest approved, else the latest). One read transaction; passes tracking.outward.
    `reuse_seconds` and `comparison` are the server's, as for tracking.head."""
    now = tracking._now(now)
    reader, source = tracking._source(state_root)
    if source['status'] != 'ok': raise LedgerError(source['detail'])

    def read(observe):
        with reader.transaction() as conn:
            if conn is None: raise LedgerError(tracking_text.t('Sổ không mở được.'))
            try: row = tracking._find(conn, reader, plan, project_id)
            except LedgerError:
                if _exists(conn, plan, project_id): raise          # two projects, a broken ledger: the caller answers as /api/task does
                return None
            return _build(reader, conn, row, tracking._item(reader, conn, row, now, observe=observe))
    value = tracking._observed(read, now, reuse_seconds, comparison=comparison)
    return None if value is None else tracking.outward(value)
