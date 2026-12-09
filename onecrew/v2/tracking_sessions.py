"""Task-scoped Claude sessions on the read-only tracking server (UIMOCK: the mockup's "Phiên Claude" page).

The page goes straight to the task's session: a strip of numbers (steps, commands, edits, agent branches, failed commands, tokens, cost), the
lane chart "Claude đã làm gì" (main session, each sub-agent, background commands; a list of timed steps on a phone), Claude's self-reported
task list and the charts "Token, loại bước, suy luận". Steps come from the hook observations in the ledger; the session transcript (models,
tokens, cost, the self-reported list, reasoning summaries) is read only for the ONE session the reader picked in the session bar (never
before a pick: a private file is opened on the reader's request only). Before a pick the page shows the ledger's steps of all the task's
sessions. Without any observed session every frame stays and says "chưa quan sát".
"""
import datetime as dt
import functools
import hashlib
import heapq
import json
import re
from collections import Counter, defaultdict
from html import escape
from urllib.parse import urlencode

from ..ledger import LedgerError
from . import exchange, owner_results, report, session_transcript, tracking, tracking_dashboard, tracking_parts, tracking_text
from .session_observe import SESSION_INPUT_LABELS, input_label
from .tracking_dashboard import chip, icon

KINDS = ('hook.observed', 'hook.logged', 'hook.blocked', 'hook.stop_blocked')
# TRAODOI: the directions of an exchange record that are shown -> (the page's data-chieu mark, its word); an 'internal' record only joins keys
EXCHANGE_WORDS = {'delegate': ('giao', 'Giao việc'), 'return': ('tra', 'Trả về'), 'send': ('gui', 'Gửi'), 'receive': ('nhan', 'Nhận')}
EXCHANGES_SHOWN = 200
# TRANGTHAT: the word the session bar gives a run, by the state the ledger records for it
RUN_RESULTS = {'done': 'Đạt', 'failed': 'không đạt', 'interrupted': 'bị dừng', 'running': 'chưa xong'}
LABELS = {**SESSION_INPUT_LABELS, 'ai_question': 'Câu hỏi của Claude',
          'subagent_start': 'Agent bắt đầu', 'subagent_stop': 'Agent kết thúc', 'background_shell': 'Mở lệnh nền',
          'session_start': 'Mở phiên', 'session_end': 'Kết thúc phiên', 'turn_end': 'Kết thúc lượt',
          'external_artifact': 'Ghi tệp ngoài dự án',
          'hook.logged': 'Hook ghi nhận', 'hook.blocked': 'Hook đã chặn', 'hook.stop_blocked': 'Hook đã chặn dừng',
          'PreToolUse': 'Gọi công cụ', 'PostToolUse': 'Công cụ trả về', 'PostToolUseFailure': 'Công cụ báo lỗi'}
STATES = {'pending': 'Chờ', 'in_progress': 'Đang làm', 'completed': 'Đã làm'}
STATE_ICONS = {'pending': ('todo', 'idle'), 'in_progress': ('play', 'run'), 'completed': ('ok', 'ok')}
READ_TOOLS = ('Read', 'Grep', 'Glob', 'LS', 'WebFetch', 'WebSearch', 'NotebookRead')
EDIT_TOOLS = ('Write', 'Edit', 'MultiEdit', 'NotebookEdit')
SHELL_TOOLS = ('Bash', 'PowerShell')
WINDOWS = (('1h', '1 giờ', 3600), ('6h', '6 giờ', 6 * 3600), ('all', 'Cả khung', None))
LANE_CAP = 12       # SONAP: sub-agent lanes drawn at most; the others share one lane "Agent con khác (n)" (the step list below keeps every lane)
STEPS_SHOWN = 300   # S9: the "Tất cả" page lists the newest steps only (one session's page lists all of its steps)
# S9: a name (tool, agent id) is redacted once per process, not once per row and drawing
_cleaned = functools.lru_cache(maxsize=1024)(lambda value: session_transcript.clean(value))
_name = lambda value: _cleaned(value) if isinstance(value, str) else ''


def _key(session):
    return hashlib.sha256(session.encode()).hexdigest()


def _url(path, **query):
    return escape(tracking_text.href(path + '?' + urlencode(query)), quote=True)


def _show(value):
    return escape(session_transcript.clean(value))


def _note(note):
    """session_transcript's fixed note in this view's language (that module unchanged): one sentence, then maybe the missing sub-agent logs."""
    if not tracking_text.en(): return note
    missing = re.search(r' Thiếu nhật ký của (\d+) agent con\.$', note)
    head = note[:missing.start()] if missing else note
    out = tracking_text.t(head) if head else ''
    if missing:
        out += tracking_text.t(' Thiếu nhật ký của {n} agent con.').format(n=missing[1])
    return out


def _clock(value):
    stamp = tracking._at(value)
    return stamp.astimezone().strftime('%H:%M:%S · %d/%m/%Y') if stamp else tracking_text.t('Chưa rõ giờ')


def _hm(value):
    stamp = tracking._at(value)
    return stamp.astimezone().strftime('%H:%M') if stamp else '--:--'


def plan_name(selector):
    """The name the owner knows (UI58), never the ledger's namespaced selector."""
    text = str(selector or '')
    for prefix in ('plan-ns:', 'plan:'):
        if text.startswith(prefix): return text[len(prefix):]
    return text


def category(row):
    """The shape of a step on the chart: read, edit, command, check, agent, talk or other."""
    kind = row.get('observation') or row['kind']
    tool = row.get('tool') or ''
    if kind in ('background_shell',) or tool in SHELL_TOOLS: return 'cmd'
    if kind == 'external_artifact' or tool in EDIT_TOOLS: return 'edit'
    if tool in READ_TOOLS: return 'read'
    if kind in ('subagent_start', 'subagent_stop') or tool in ('Agent', 'Task'): return 'agent'
    if kind in ('owner_prompt', 'owner_choice', 'ai_question', 'turn_end') or tool == 'AskUserQuestion': return 'talk'
    if kind in ('hook.blocked', 'hook.stop_blocked'): return 'check'
    return 'other'


def lane_of(row):
    """A row's lane, raw agent id (R5); `_lane_text` redacts what is printed."""
    agent = row.get('agent_id') or ''
    kind = row.get('observation') or row['kind']
    if kind == 'background_shell': return tracking_text.t('Lệnh nền')
    return tracking_text.t('Agent con') + ' · ' + str(agent) if agent else tracking_text.t('Phiên chính')


def _lane_text(lane):
    """A lane's printed name: a sub-agent id redacted (cached)."""
    head = tracking_text.t('Agent con') + ' · '
    return head + _name(lane[len(head):]) if lane.startswith(head) else lane


def _lane_order(name):
    """Main session first, background commands last, the sub-agents between them."""
    return name != tracking_text.t('Phiên chính'), name == tracking_text.t('Lệnh nền'), name


def label_of(row):
    kind = row.get('observation') or row['kind']
    label = LABELS.get(kind) or LABELS.get(row.get('hook')) or 'Sự kiện'
    if kind in SESSION_INPUT_LABELS: label = input_label(row)
    if kind == 'tool_call' and row.get('hook') == 'PostToolUseFailure': label = LABELS['PostToolUseFailure']
    return tracking_text.t(label)


def _normal(event):
    row = json.loads(event['payload'])
    row.update(kind=event['kind'], time=row.get('recorded_at') or row.get('at') or event['created_at'])
    row['clock'] = _hm(row['time'])
    row['what'] = label_of(row)
    return row


def stats(rows):
    """Counts of one set of observed rows: steps (one per tool call, its before/after rows counted once), commands, edits, agent branches,
    failed tool calls."""
    steps, commands, edits, errors = set(), set(), set(), 0
    for i, r in enumerate(rows):
        ident = (r.get('agent_id'), r.get('tool_use_id')) if r.get('tool_use_id') else ('row', i)
        steps.add(ident)
        cat = category(r)
        if cat == 'cmd': commands.add(ident)
        if cat == 'edit': edits.add(ident)
        if r.get('hook') == 'PostToolUseFailure' or r['kind'] in ('hook.blocked',): errors += 1
    agents = {r.get('agent_id') for r in rows if r.get('agent_id')}
    return {'steps': len(steps), 'commands': len(commands), 'edits': len(edits), 'agents': len(agents), 'errors': errors}


def _read(state_root, selector, project_id, selected=None):
    reader, source = tracking._source(state_root)
    if source['status'] != 'ok':
        raise LedgerError(tracking_text.t(source['detail']))
    with reader.transaction() as conn:
        if conn is None:
            raise LedgerError(tracking_text.t('Sổ không mở được.'))
        task = tracking._find(conn, reader, selector, project_id)
        revision = owner_results.latest_revision(conn, task['id'])
        args = (task['id'], *KINDS)
        where = (" FROM events WHERE task_id=? AND kind IN (?,?,?,?) "
                 "AND json_type(payload,'$.session')='text' AND json_extract(payload,'$.session')<>''")
        sessions = conn.execute("SELECT json_extract(payload,'$.session') AS sid, count(*) AS total, "
                                "max(seq) AS last_seq, max(created_at) AS last_at" + where
                                + " GROUP BY sid ORDER BY last_seq DESC", args).fetchall()
        sessions = [dict(r, hooked=True) for r in sessions]
        # a session that only has exchange records (a run no hook saw) is listed and opens too, after the hook's own
        listed = {r['sid'] for r in sessions}
        sessions += [dict(r, hooked=False) for r in conn.execute(
            "SELECT json_extract(payload,'$.session') AS sid, count(*) AS total, max(seq) AS last_seq, max(created_at) AS last_at FROM events "
            "WHERE task_id=? AND kind=? AND json_type(payload,'$.session')='text' AND json_extract(payload,'$.session')<>'' "
            "GROUP BY sid ORDER BY last_seq DESC", (task['id'], exchange.KIND)) if r['sid'] not in listed]
        session = None
        if selected is not None:
            session = next((r['sid'] for r in sessions if _key(r['sid']) == selected), None)
            if session is None:
                raise LedgerError(tracking_text.t('Phiên chưa được ghi nhận cho việc này.'))
        records = conn.execute('SELECT kind, payload, created_at' + where + (" AND json_extract(payload,'$.session')=?" if session else '')
                               + ' ORDER BY seq', (*args, session) if session else args).fetchall()
        view = tracking_parts.view(conn, task['id'], task['project_id'], words=False)       # TRANGTHAT: the runs, without what was said in them
        exchanges = [json.loads(e['payload']) for e in conn.execute(
            "SELECT payload FROM events WHERE task_id=? AND kind=? AND json_extract(payload,'$.session')=? ORDER BY seq",
            (task['id'], exchange.KIND, session))] if session else []
    rows = sorted((_normal(e) for e in records), key=lambda r: r['time'])
    return task, revision, sessions, session, rows, exchanges, view


def observed(state_root, selector, project_id):
    """The ledger's view of a task's latest observed session (no transcript): rows, counts and time range (the overview's card)."""
    task, _revision, sessions, _session, rows, _exchanges, _view = _read(state_root, selector, project_id)
    sessions = [s for s in sessions if s['hooked']]
    if sessions:
        latest = sessions[0]['sid']
        rows = [r for r in rows if r.get('session') == latest]
    return {'rows': rows, 'stats': stats(rows), 'last_at': rows[-1]['time'] if rows else '',
            'range': tracking_text.t('từ {first} đến {last}').format(first=_hm(rows[0]['time']), last=_hm(rows[-1]['time'])) if rows else ''}


# ---- drawing -----------------------------------------------------------------------------------------------------------------------------

def _ms(value):
    stamp = tracking._at(value)
    return stamp.timestamp() if stamp else None


def _glyph(cat, x, y, err=False):
    stroke = ' stroke="var(--fail)" stroke-width="2"' if err else ''
    shapes = {'read': f'<circle cx="{x:.1f}" cy="{y}" r="5" fill="var(--c-doc)"{stroke}/>',
              'edit': f'<rect x="{x - 4.5:.1f}" y="{y - 4.5}" width="9" height="9" fill="var(--c-sua)"{stroke}/>',
              'cmd': f'<path d="M{x:.1f} {y - 6}l5.5 10.5h-11z" fill="var(--c-lenh)"{stroke}/>',
              'check': f'<path d="M{x:.1f} {y - 6}l6 6-6 6-6-6z" fill="var(--c-kiem)"{stroke}/>',
              'agent': f'<path d="M{x:.1f} {y - 6}l5.2 3v6l-5.2 3-5.2-3v-6z" fill="var(--c-agent)"{stroke}/>',
              'talk': f'<path d="M{x - 6:.1f} {y - 5}h12l-6 11z" fill="var(--c-giao)"{stroke}/>',
              'other': f'<path d="M{x - 1.5:.1f} {y - 6}h3v4.5h4.5v3h-4.5v4.5h-3v-4.5h-4.5v-3h4.5z" fill="var(--c-khac)"{stroke}/>'}
    return shapes[cat]


def lanes_svg(rows, window=None, lanes=None, listed=None):
    """The lane chart: one band per lane (main session first), a mark per step at its time, an hour axis. `window`: the last N seconds.
    `lanes` (S9): lane_of of each row; `listed`: ids of listed rows (R5: only their dots name the tool), None = all."""
    times = [t for t in (_ms(r['time']) for r in rows) if t is not None]
    if not times: return ''
    t1 = max(times)
    t0 = max(min(times), t1 - window) if window else min(times)
    if t1 - t0 < 60: t0, t1 = t0 - 30, t1 + 30
    groups = defaultdict(list)       # SONAP: lane_of once per row (raw ids; R5), rows kept in their order
    for r, lane in zip(rows, map(lane_of, rows) if lanes is None else lanes): groups[lane].append(r)
    fixed = (tracking_text.t('Phiên chính'), tracking_text.t('Lệnh nền'))
    agents = [lane for lane in groups if lane not in fixed]
    if len(agents) > LANE_CAP:       # the LANE_CAP sub-agents with most steps keep a lane (O(A log cap), no full sort); the rest share one, after them
        kept = heapq.nsmallest(LANE_CAP, agents, key=lambda lane: (-len(groups[lane]), _lane_order(lane)))
        chosen = set(kept)
        merged = [lane for lane in agents if lane not in chosen]
        other = tracking_text.t('Agent con khác ({n})').format(n=len(merged))
        taken = {id(r) for lane in merged for r in groups[lane]}
        groups[other] = [r for r in rows if id(r) in taken]
        lanes = ([fixed[0]] if fixed[0] in groups else []) + sorted(kept, key=_lane_order) + [other] + ([fixed[1]] if fixed[1] in groups else [])
    else:                            # at most LANE_CAP + 2 lanes: sorting them is cheap
        lanes = sorted(groups, key=_lane_order)
    W, L0, R, top, lane_h = 1000, 170, 16, 26, 34
    H = top + lane_h * len(lanes) + 8
    x = lambda t: L0 + (t - t0) / (t1 - t0) * (W - L0 - R)
    chart_name = tracking_text.t('Các bước theo thời gian: {steps} bước, {lanes} làn').format(steps=len(rows), lanes=len(lanes))
    g = [f'<svg class="lanes" viewBox="0 0 {W} {H}" role="img" aria-label="{chart_name}">']
    span = t1 - t0
    step = next((s for s in (60, 300, 600, 900, 1800, 3600, 7200, 14400, 21600, 43200, 86400) if span / s <= 8), 86400)
    tick = (int(t0 // step) + 1) * step
    while tick < t1:
        g.append(f'<line class="gridl" x1="{x(tick):.1f}" x2="{x(tick):.1f}" y1="{top - 6}" y2="{H - 6}"/>'
                 f'<text x="{x(tick):.1f}" y="{top - 10}" text-anchor="middle">{dt.datetime.fromtimestamp(tick).strftime("%H:%M")}</text>')
        tick += step
    for i, lane in enumerate(lanes):
        y, name = top + i * lane_h + lane_h / 2, _lane_text(lane)       # R5: only the drawn lanes' names are redacted
        g.append(f'<g class="lane-g"><rect class="lane-band" x="{L0 - 4}" y="{y - 11}" width="{W - L0 - R + 8}" height="22" rx="4"/>'
                 f'<text class="lname" x="4" y="{y + 4}">{escape(name[:24] + ("…" if len(name) > 24 else ""))}</text>')
        for r in groups[lane]:
            t = _ms(r['time'])
            if t is None or t < t0: continue
            err = r.get('hook') == 'PostToolUseFailure'
            title = escape(r['clock'] + ' ' + r['what'] + (' · ' + _name(r.get('tool')) if r.get('tool') and (listed is None or id(r) in listed) else ''))
            g.append(f'<g class="ev-g"><title>{title}</title>{_glyph(category(r), x(t), y, err)}</g>')
        g.append('</g>')
    g.append('</svg>')
    return ''.join(g)


def legend_row():
    return ('<ul class="legend-row">' + ''.join(f'<li>{tracking_dashboard._shape(k)}{tracking_text.t(w)}</li>' for k, w in tracking_dashboard.STEP_KINDS)
            + '</ul>')


def step_list(rows, reading, names=None):
    """Every step of `rows`, in their order, grouped by lane (main session first), with its time and, when the transcript names it, what it
    worked on. `names` (S9): lane_of of each row, when the caller has it already."""
    lanes = defaultdict(list)
    for r, lane in zip(rows, map(lane_of, rows) if names is None else names):
        agent = r.get('agent_id') or ''
        tool = escape(_name(r.get('tool')))
        detail = (_show(r.get('text') or r.get('label') or r.get('reason'))
                  or (escape(reading.details.get((agent, r.get('tool_use_id')), '')) if reading else ''))
        title = (f'<time title="{_clock(r["time"])}">{r["clock"]}</time> {tracking_dashboard._shape(category(r))}<b>{escape(r["what"])}</b>'
                 + (f' · {tool}' if tool else ''))
        content = f'<details><summary>{title}</summary><p>{detail}</p></details>' if detail else f'<span class="st1">{title}</span>'
        lanes[lane].append('<li>' + content + '</li>')
    return ''.join(f'<section class="lane-list"><h3>{escape(_lane_text(lane))}</h3><ol class="plain slist">{"".join(items)}</ol></section>'
                   for lane, items in sorted(lanes.items(), key=lambda pair: _lane_order(pair[0])))


def per_quarter_svg(rows):
    """Steps per 15 minutes (bars), from the observed rows."""
    times = sorted(t for t in (_ms(r['time']) for r in rows) if t is not None)
    if not times: return ''
    start = times[0] - times[0] % 900
    buckets = Counter(int((t - start) // 900) for t in times)
    n = max(buckets) + 1
    W, H, L0, B, T = 600, 150, 34, 20, 12
    top = max(buckets.values())
    bw = max(2, min(26, (W - L0 - 8) / n * .7))
    slot = (W - L0 - 8) / n
    chart_name = tracking_text.t('Số bước mỗi 15 phút; cao nhất {top}').format(top=top)
    g = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-label="{chart_name}">',
         f'<line class="base" x1="{L0}" x2="{W - 8}" y1="{H - B}" y2="{H - B}"/><text x="{L0 - 6}" y="{T + 4}" text-anchor="end">{top}</text>'
         f'<text x="{L0 - 6}" y="{H - B + 4}" text-anchor="end">0</text>']
    for i in range(n):
        v = buckets.get(i, 0)
        if not v: continue
        h = v / top * (H - B - T)
        g.append(f'<rect x="{L0 + i * slot + (slot - bw) / 2:.1f}" y="{H - B - h:.1f}" width="{bw:.1f}" height="{h:.1f}" rx="1.5" fill="var(--c-doc)">'
                 f'<title>{dt.datetime.fromtimestamp(start + i * 900).strftime("%H:%M")}: {tracking_text.t("{n} bước").format(n=v)}</title></rect>')
    for i in sorted({0, n // 2, n - 1}):
        g.append(f'<text x="{L0 + i * slot + slot / 2:.1f}" y="{H - 5}" text-anchor="middle">{dt.datetime.fromtimestamp(start + i * 900).strftime("%H:%M")}</text>')
    return ''.join(g) + '</svg>'


def by_kind_svg(rows):
    counts = Counter(category(r) for r in rows)
    if not counts: return ''
    top = max(counts.values())
    W, row_h = 600, 24
    H = row_h * len(tracking_dashboard.STEP_KINDS) + 4
    g = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-label="{tracking_text.t("Số bước theo loại")}">']
    colors = {'read': 'c-doc', 'edit': 'c-sua', 'cmd': 'c-lenh', 'check': 'c-kiem', 'agent': 'c-agent', 'talk': 'c-giao', 'other': 'c-khac'}
    for i, (k, word) in enumerate(tracking_dashboard.STEP_KINDS):
        y = i * row_h + 4
        w = counts[k] / top * (W - 220)
        g.append(f'<text x="0" y="{y + 13}">{tracking_text.t(word)}</text><rect x="110" y="{y + 3}" width="{W - 220}" height="12" rx="3" fill="var(--idle-bg)"/>'
                 f'<rect x="110" y="{y + 3}" width="{max(0, w):.1f}" height="12" rx="3" fill="var({"--" + colors[k]})"/><text x="{W - 4}" y="{y + 13}" text-anchor="end">{counts[k]}</text>')
    return ''.join(g) + '</svg>'


# ---- TRAODOI: what was exchanged in the picked session. Only the source-neutral fields of a record are read, never its `host` ---------------

def _part_of(r):
    """The part of a run one of its records was handed to or answered by."""
    return ((r.get('to') if r['direction'] == 'delegate' else r.get('from')) or {}).get('id')


def _run_name(run):
    return ' · '.join((tracking_text.t('Lượt {n}').format(n=run['number']), _hm(run['started_at']),
                       tracking_text.t(RUN_RESULTS[run['state']], 'run')))


def exchange_items(records, parts=None):
    """[(record, the name its exchange was handed over to)], oldest first, the newest EXCHANGES_SHOWN. Records that share a key (also through
    a record that is not shown) are one exchange, and an exchange shows one reply, the first recorded. Order and time pair nothing.
    `parts` (TRANGTHAT): the part ids of a run in their order; what the page shows with one time (to the minute) follows that order."""
    parent = {}

    def top(key):
        while parent.setdefault(key, key) != key:
            parent[key] = parent[parent[key]]
            key = parent[key]
        return key

    for r in records:
        first = top(r['keys'][0])
        for other in r['keys'][1:]: parent[top(other)] = first
    handed = {}
    for r in records:
        if r['direction'] == 'delegate': handed.setdefault(top(r['keys'][0]), r['to']['name'])
    shown, replied = [], set()
    for r in records:
        if r['direction'] not in EXCHANGE_WORDS: continue
        group = top(r['keys'][0])
        if r['direction'] == 'return':
            if group in replied: continue
            replied.add(group)
        shown.append((r, handed.get(group)))
    if parts is None:
        return sorted(shown, key=lambda pair: pair[0]['observed_at'])[-EXCHANGES_SHOWN:]
    place = {ident: n for n, ident in enumerate(parts)}
    return sorted(shown, key=lambda pair: (pair[0]['observed_at'][:16], place.get(_part_of(pair[0]), len(place)),
                                           pair[0]['observed_at']))[-EXCHANGES_SHOWN:]


def _party_words(party, name=None):
    name = name or party['name'] or (party['id'] if party['role'] in ('session', 'worker') else None)
    if party['role'] == 'lead': return tracking_text.t('Phiên chính')
    if party['role'] == 'subagent': words = tracking_text.t('Agent con')
    elif party['role'] == 'new_session': words = tracking_text.t('phiên mới')
    elif party['role'] == 'worker': words = tracking_text.t('Phần việc')
    else: return _show(name) if name else tracking_text.t('Phiên khác')
    return words + (' · ' + _show(name) if name else '')


def _spent(spent, unit):
    if unit == 'usd':
        return tracking_text.t('đã dùng {money}').format(money=tracking_parts.usd(spent))
    return tracking_text.t('đã dùng {spent:g} {unit}').format(spent=spent, unit=_show(unit))


def _exchange_item(r, handed, marked=None):
    """`marked`: the part of a run the reader asked to see (`part=`); its items carry data-phan."""
    direction, sender, receiver, text = r['direction'], r['from'], r['to'], r['text']
    if direction != 'return':
        who = _party_words(sender)
    elif handed or sender['name']:
        who = _party_words(sender, handed)
    else:                   # a reply nobody here handed over and with no name: a background task's notification
        who = tracking_text.t('Tác vụ nền')
    label = r['label'] if r['label'] not in (None, handed, sender['name'], receiver['name']) else None
    cut = (f'<p class="small mut">{tracking_text.t("đã cắt, còn {n} ký tự").format(n=r["cut_from"] - len(text))}</p>'
           if r['cut_from'] else '')
    mark, word = EXCHANGE_WORDS[direction]
    more = ''.join(' · ' + part for part in (
        _show(r.get('model')) if r.get('model') else '',
        tracking_text.t('mục {items}').format(items=_show(', '.join(r['items']))) if r.get('items') else '',
        _spent(r['spent'], r.get('unit')) if direction == 'return' and isinstance(r.get('spent'), (int, float)) and not isinstance(r['spent'], bool) else '')
        if part)
    own = f' data-phan="{escape(marked, quote=True)}" class="of-part"' if marked and _part_of(r) == marked else ''
    return (f'<li data-chieu="{mark}"{own}><span class="st1"><time title="{_clock(r["observed_at"])}">{_hm(r["observed_at"])}</time> '
            f'<b>{tracking_text.t(word, "chieu")}</b> · {who} → {_party_words(receiver)}'
            + (' · ' + _show(label) if label else '') + more + f'</span><p>{escape(text)}</p>{cut}</li>')


def exchange_panel(records, run=None, part=None):
    """The panel of the exchanges, or nothing at all when the session has none (an older ledger looks as it did). One chip for each writer
    whose records are shown. `run` (TRANGTHAT): the run these records are of; `part`: the part to mark in it."""
    ids = [p['part'] for p in run['parts']] if run else None
    items = exchange_items(records, ids)
    if not items: return ''
    name = tracking_text.t('Trao đổi')
    writers = dict.fromkeys(r['source'][:1].upper() + r['source'][1:] for r, _handed in items if isinstance(r.get('source'), str) and r['source'])
    chips = ''.join(chip(tracking_text.t('{nguon} ghi lại, chưa xác thực').format(nguon=who), 'wait') for who in writers)
    marked = part if ids and part in ids else None          # only a part id the ledger recorded is ever written back
    return (f'<section class="panel" aria-label="{name}" style="margin-top:12px"><h3 class="ptitle">{icon("robot", "sm")}<span class="grow">{name}</span>'
            f'{chips}</h3><div class="steps-box"><ol class="plain slist">' + ''.join(_exchange_item(r, handed, marked) for r, handed in items)
            + '</ol></div></section>')


def runs_list(runs, scope, name, part=None):
    """TRANGTHAT (`runs=`): every run of a task, oldest first: its label, one line for each of its parts with the recorded money, and a link
    to the run's own page (`session=`), which is where its exchange is. Nothing that was said in a run is passed in or written here.
    `part`: a part id to mark in the runs that have it; every link keeps it."""
    say = tracking_text.t
    out = [f'<p class="range" data-moi-luot>{say("Cả {n} lượt của {name}").format(n=len(runs), name=escape(name))} · '
           f'<a href="{_url("/sessions", **scope)}">{say("Tất cả")}</a></p>']
    marked = part if any(p['part'] == part for r in runs for p in r['parts']) else None  # only a part id the ledger recorded is written back
    for run in runs:
        lines = []
        for p in run['parts']:
            spent = p.get('spent')
            money = _spent(spent, p.get('unit')) if isinstance(spent, (int, float)) and not isinstance(spent, bool) else say('chưa ghi trong sổ')
            own = f' data-phan="{escape(marked, quote=True)}" class="of-part"' if marked == p['part'] else ''
            short = p['part'] + (' · ' + p['title'] if p.get('title') else '')
            lines.append(f'<li{own}><span class="st1"><b>{_show(short)}</b> · {money}</span></li>')
        label = escape(_run_name(run))
        opened = _url('/sessions', **scope, session=run['key'], **({'part': marked} if marked else {}))
        out.append(f'<section class="panel" data-nhom-luot="{run["number"]}" aria-label="{label}" style="margin-top:12px"><h3 class="ptitle">'
                   f'{icon("robot", "sm")}<span class="grow">{label}</span><a href="{opened}">{say("Xem trao đổi")}</a></h3>'
                   f'<ol class="plain slist">{"".join(lines)}</ol></section>')
    return ''.join(out)


STYLE = r'''
main{padding:12px 16px 24px}.pc{max-width:1400px;margin:0 auto}
.range{margin:0 0 10px;font-size:13px;color:var(--ink2)}
.strip{display:flex;flex-wrap:wrap;align-items:stretch;gap:8px;margin:0 0 12px}
.swho{display:flex;flex-direction:column;justify-content:center;gap:2px;padding:4px 12px 4px 0;min-width:0}.swho b{display:flex;align-items:center;gap:6px;font-size:16px}
.swho span{font-size:12.5px;color:var(--ink2)}
.picker{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:0 0 12px;font-size:13px}
.pgrid{display:grid;grid-template-columns:minmax(0,1fr) 320px;gap:12px;align-items:start}
.ctl{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:0 0 8px}.wlabel{font-size:12.5px;color:var(--ink2);margin-left:auto}
svg.lanes{display:block;width:100%;height:auto;user-select:none}svg.lanes text{fill:var(--ink2);font-size:11px;font-family:inherit}svg.lanes .lname{font-size:12.5px;fill:var(--ink)}
.lane-band{fill:var(--band)}.gridl{stroke:var(--rule);stroke-width:1}.ev-g path,.ev-g rect,.ev-g circle{stroke:var(--sheet);stroke-width:1}
.lane-list h3{margin:10px 0 4px;font-size:13px;font-weight:600;color:var(--ink2)}
.slist li{display:block;padding:4px 2px;border-bottom:1px solid var(--rule);font-size:13.5px;min-width:0;overflow-wrap:anywhere}
.slist li:last-child{border-bottom:0}.slist summary{cursor:pointer;list-style:none}.slist summary::-webkit-details-marker{display:none}
.slist time{color:var(--ink2);font-size:12.5px;margin-right:4px}.slist .shape{vertical-align:-2px;margin-right:4px}.slist p{margin:4px 0 2px 46px;white-space:pre-wrap;color:var(--ink2)}
.steps-box{max-height:420px;overflow:auto;margin-top:8px}
.slist li.of-part{background:var(--idle-bg);border-left:3px solid var(--c-agent);padding-left:8px}
.prow{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,7fr);gap:12px;margin-top:12px;align-items:start}
.steps{list-style:none;margin:0 0 10px;padding:0;display:grid;gap:6px}.steps li{display:flex;align-items:center;gap:8px;font-size:13.5px;min-width:0}
.chart{display:block;width:100%;height:auto;margin:6px 0 8px}.chart text{fill:var(--ink2);font-size:11px;font-family:inherit}.chart .base{stroke:var(--rule)}
h4.sub{margin:12px 0 6px;font-size:12.5px;font-weight:600;color:var(--ink2);display:flex;align-items:center;gap:6px}
.think{margin:0;padding:8px 10px;border-left:3px solid var(--c-agent);background:var(--idle-bg);border-radius:0 6px 6px 0;font-size:13.5px}.think p{margin:0 0 6px}
.owner-results{list-style:none;margin:0;padding:0;display:grid;gap:6px;font-size:13.5px}.owner-results small{display:block;color:var(--ink2)}
article,section.panel{overflow-wrap:anywhere}
@media (max-width:1000px){.prow{grid-template-columns:minmax(0,1fr)}}
@media (max-width:899px){.pgrid{grid-template-columns:minmax(0,1fr)}svg.lanes,.ctl .wlabel{display:none}.steps-box{max-height:none}}
@media (max-width:760px){.ntile{flex:1 1 calc(33% - 8px)}.swho{width:100%}}
@media (max-width:420px){.ntile{flex:1 1 calc(50% - 8px)}}
'''

SCRIPT = r'''
document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('[data-window]');if(!b)return;var w=b.getAttribute('data-window');
  document.querySelectorAll('[data-window]').forEach(function(x){x.setAttribute('aria-pressed',String(x===b))});
  document.querySelectorAll('[data-lanes]').forEach(function(x){x.hidden=x.getAttribute('data-lanes')!==w})});
'''


def page(state_root, selector, project_id, selected, *, comparison=True, runs=None, part=None):
    """`runs` (TRANGTHAT): the id of this task, to list its runs (a picked session comes first; any other value lists nothing).
    `part`: a part id of a run, to mark its lines or items."""
    task, revision, sessions, session, rows, exchanges, view = _read(state_root, selector, project_id, selected)
    by_run = {r['run']: r for r in view['runs']} if view else {}
    listed = view['runs'] if view and session is None and runs == task['id'] else []         # the runs a runs= address lists
    name = plan_name(task['request_key'])
    scope = dict(plan=selector, project_id=task['project_id'])
    reading = None
    if session is not None and any(s['sid'] == session and s['hooked'] for s in sessions):      # a session of exchange records only has no log to read
        rows = [r for r in rows if r.get('session') == session]
        reading = (session_transcript.read(session, rows) if comparison else
                   session_transcript.Reading(note='Bản sao sổ chỉ hiển thị sự kiện đã ghi nhận.'))
    s = stats(rows)
    empty = not rows
    first, last = (rows[0]['time'], rows[-1]['time']) if rows else (None, None)
    say = tracking_text.t
    head = (f'<div class="vhead"><h2>{say("Phiên Claude")}</h2>{tracking_dashboard.source_chip(dt.datetime.now(dt.timezone.utc), "Phiên Claude")}'
            + chip(say('{n} phiên đã quan sát').format(n=len(sessions)) if sessions else say('chưa quan sát phiên nào'), None, 'eye')
            + f'<a class="chip t-run" href="{tracking_text.href("/sessions")}" title="{say("Chọn việc khác")}">{icon("list", "sm")}'
            + say('Lọc theo việc {name} ×').format(name=escape(name)) + '</a></div>')
    if rows:
        window_text = (say('Khung giờ của phiên đang xem: từ {first} đến {last}. Bước lấy từ quan sát của hook trong sổ.') if session else
                       say('Khung giờ của các phiên: từ {first} đến {last}. Bước lấy từ quan sát của hook trong sổ.'))
        head += '<p class="range">' + window_text.format(first=_clock(first), last=_clock(last)) + '</p>'
    else:
        head += ('<p class="range">' + say('Chưa quan sát phiên Claude nào gắn với việc {name}: hook quan sát chưa ghi gì vào sổ cho việc này.')
                 .format(name=escape(name)) + '</p>')
    if reading is not None and reading.note:
        head += f'<p role="status" class="empty-st">{icon("warn", "sm", "wait")}<span>{escape(_note(reading.note).strip())}</span></p>'
    models = ', '.join(escape(m) for m in sorted(reading.models)) if reading and reading.models else ''
    tokens = sum(reading.usage.values()) if reading and reading.usage else None
    cost = None
    if reading is not None and reading.cost is not None:
        cost = f'{reading.cost:,.4f} USD' + ' · ' + (say('từ {date}').format(date=escape(reading.cost_since)) if reading.cost_since
                                                      else say('chưa rõ thời điểm bắt đầu'))
    tile = lambda name_, value, word, bad=False: (f'<div class="ntile{" bad" if bad else ""}">{icon(name_)}<span><b>{value}</b><small>{word}</small></span></div>')
    dash = '–'
    strip = (f'<div class="swho"><b>{icon("robot")}{models or (say("Chưa có model") if session else say("Model: chọn một phiên"))}</b>'
             f'<span>{say("Số dưới đây: {first} đến {last}").format(first=_hm(first), last=_hm(last)) if rows else say("Chưa quan sát")}</span></div>'
             + tile('steps', dash if empty else s['steps'], say('bước', 'count')) + tile('code', dash if empty else s['commands'], say('lệnh', 'count'))
             + tile('pencil', dash if empty else s['edits'], say('sửa', 'count')) + tile('robot', dash if empty else s['agents'], say('nhánh agent'))
             + tile('warn', dash if empty else s['errors'], say('lệnh lỗi', 'count'), bool(s['errors']))
             + tile('out', f'{tokens:,}' if tokens is not None else dash, say('token (vào, ra, đệm)'))
             + tile('coin', escape(cost.split(' · ')[0]) if cost else dash, say('chi phí ước tính')))
    picker = ''
    if sessions:
        links = ''.join(f'<a href="{_url("/sessions", **scope, session=_key(r["sid"]))}"' + (' aria-current="page"' if r['sid'] == session else '')
                        + f'>{escape(_run_name(by_run[r["sid"]])) if r["sid"] in by_run else _show(r["sid"])}</a>' for r in sessions)
        picker = (f'<nav class="picker" aria-label="{say("Chọn phiên")}">{icon("eye", "sm")}<span class="mut">'
                  + say('{n} phiên', 'bar').format(n=len(sessions)) + ':</span><span class="segs">'
                  f'<a href="{_url("/sessions", **scope)}"' + ('' if session or listed else ' aria-current="page"') + f'>{say("Tất cả")}</a>{links}</span></nav>')
    if empty:
        did = (f'<p class="empty-st">{icon("eyeoff", "sm", "idle")}<span>'
               + say('Chưa quan sát: không có bước nào của Claude được ghi cho việc này, nên chưa có làn phiên chính, agent con hay lệnh chạy ngầm.')
               + '</span></p>')
    else:
        names = [lane_of(r) for r in rows]          # S9: once per row, for the three drawings and the list
        cut = {id(r) for r in rows[-STEPS_SHOWN:]} if session is None and len(rows) > STEPS_SHOWN else None
        svgs = ''.join(f'<div data-lanes="{key}"' + ('' if key == 'all' else ' hidden') + f'>{lanes_svg(rows, window, names, cut)}</div>'
                       for key, _w, window in WINDOWS)
        shown, more = (rows, names), ''
        if session is None and len(rows) > STEPS_SHOWN:   # S9: "Tất cả" lists the newest STEPS_SHOWN steps, newest first; one session lists all
            shown = (rows[::-1][:STEPS_SHOWN], names[::-1][:STEPS_SHOWN])
            pick = lambda key, word: f'<button type="button" data-window="{key}" aria-pressed="false">{say(word)}</button>'
            one = f'<a href="{_url("/sessions", **scope, session=_key(sessions[0]["sid"]))}">{say("một phiên")}</a>' if sessions else say('một phiên')
            more = ('<p class="range" data-buoc-moi>' + say('Danh sách có {shown} bước mới nhất, mới nhất trước, trên tổng {n} bước. '
                    'Xem khung {h1} hoặc {h6}, hoặc mở {one} để thấy mọi bước của nó.').format(
                    shown=STEPS_SHOWN, n=len(rows), h1=pick('1h', '1 giờ'), h6=pick('6h', '6 giờ'), one=one) + '</p>')
        did = (f'<div class="ctl"><span class="segs" role="group" aria-label="{say("Khung giờ")}">'
               + ''.join(f'<button type="button" data-window="{key}" aria-pressed="{str(key == "all").lower()}">{say(word)}</button>' for key, word, _ in WINDOWS)
               + f'</span><span class="wlabel">{_hm(first)}–{_hm(last)}, {say("{n} bước").format(n=s["steps"])}</span></div>{svgs}{legend_row()}'
               f'{more}<div class="steps-box">{step_list(shown[0], reading, shown[1])}</div>')
    timeline = (f'<section class="panel" aria-label="{say("Dòng thời gian")}"><h3 class="ptitle">{icon("clock", "sm")}<span class="grow">{say("Claude đã làm gì")}</span></h3>{did}</section>')
    summaries = ''.join('<p>' + escape(x) + '</p>' for x in reading.summaries) if reading else ''
    thought = say('Tóm tắt suy luận')
    hidden = '<p>' + say('Bị che · chưa có tóm tắt.') + '</p>'
    side = (f'<section class="panel side" aria-label="{thought}"><h3 class="ptitle">{icon("brain", "sm")}<span class="grow">{thought}</span></h3>'
            + (f'<div class="think">{summaries or hidden}</div>' if reading else
               f'<p class="empty-st">{icon("eyeoff", "sm", "idle")}<span>{say("Chưa quan sát.") if empty else say("Chọn một phiên để đọc tóm tắt suy luận từ nhật ký của nó.")}</span></p>'))
    if revision:
        scoped_reader = report._Reader(state_root, task['project_id'], task['project_path'])
        receipts = owner_results.status(scoped_reader, task['id'], revision)
        if session is not None:
            receipts = [r for r in receipts if r['session'] == session]
        if receipts:
            side += f'<h4 class="sub">{icon("person", "sm")}{say("Kết quả lệnh chủ")}</h4><ul class="owner-results">' + ''.join(
                f'<li>{_show(say(owner_results.LABELS[r["kind"]]))} {_show(r["detail"])} · {_show(say(owner_results.STAGES[r["stage"]]))}'
                f'<small>{_show(r["host"] or "")} {_show(r["session"] or "")}</small></li>' for r in receipts) + '</ul>'
    side += '</section>'
    if reading is not None and reading.tasks:
        items = ''.join(f'<li class="{escape(status)}">{icon(STATE_ICONS.get(status, ("question", "unknown"))[0], "sm", STATE_ICONS.get(status, ("question", "unknown"))[1])}<span>{escape(text)} · {escape(say(STATES.get(status, status)))}</span></li>'
                        for text, status in reading.tasks)
        plan_list = f'<p class="small mut">{say("Lần cập nhật")} {_clock(reading.tasks_at)}</p><ul class="steps">{items}</ul>'
    elif reading is not None:
        plan_list = f'<p class="empty-st">{icon("list", "sm", "idle")}<span>{say("Chưa có bước tự báo trong nhật ký phiên này.")}</span></p>'
    else:
        plan_list = f'<p class="empty-st">{icon("eyeoff", "sm", "idle")}<span>{say("Chưa quan sát: chưa có danh sách việc Claude tự báo.") if empty else say("Chọn một phiên để đọc danh sách việc Claude tự báo.")}</span></p>'
    tasks_panel = (f'<section class="panel" aria-label="{say("Danh sách việc Claude tự báo")}"><h3 class="ptitle">{icon("list", "sm")}<span class="grow">{say("Danh sách việc")}</span>'
                   f'{chip(say("Claude tự báo"), "wait")}</h3>{plan_list}</section>')
    none = say('Chưa có số liệu')
    estimate = ('<p class="small mut">' + say('Ước tính theo nhật ký của phiên · Model: {model} · Token: {tokens} (tổng vào, ra và bộ nhớ đệm) · Chi phí ước tính theo giá niêm yết: {cost}')
                .format(model=models or none, tokens=f'{tokens:,}' if tokens is not None else none, cost=cost or none)
                + '</p>' if reading is not None else '')
    charts = (f'<p class="empty-st">{icon("eyeoff", "sm", "idle")}<span>{say("Chưa quan sát: chưa có token, loại bước hay khối suy luận để vẽ.")}</span></p>' if empty else
              f'{estimate}<h4 class="sub">{icon("chart", "sm")}{say("Bước mỗi 15 phút")}</h4>{per_quarter_svg(rows)}<h4 class="sub">{icon("steps", "sm")}{say("Bước theo loại")}</h4>{by_kind_svg(rows)}'
              + (f'<h4 class="sub">{icon("brain", "sm")}{say("Khối suy luận")}</h4><p class="small">'
                 + say('{n} tóm tắt suy luận trong nhật ký; phần suy luận gốc bị che.').format(n=len(reading.summaries)) + '</p>' if reading is not None else ''))
    measures = say('Token, loại bước, suy luận')
    charts_panel = (f'<section class="panel" aria-label="{say("Biểu đồ")}"><h3 class="ptitle">{icon("chart", "sm")}<span class="grow">{measures}</span></h3>{charts}</section>')
    # D8 and design §3 (revision 10): runs=<task> is a list of the task's runs; hand-overs and replies are read and shown only for a picked
    # session= (neither the bare page nor a runs= address has any).
    exchanged = runs_list(listed, scope, name, part) if listed else exchange_panel(exchanges, by_run.get(session), part)
    body = (f'<div class="pc">{head}<div class="strip" aria-label="{say("Tóm tắt phiên")}">{strip}</div>{picker}<div class="pgrid">{timeline}{side}</div>'
            f'{exchanged}<div class="prow">{tasks_panel}{charts_panel}</div></div>')
    return tracking_dashboard.document('Phiên Claude', 'sessions', body, STYLE, scope=scope, script=SCRIPT)


def picker_page(state_root, project_id=None, target='/sessions'):
    """/sessions or /direction without a task: the tasks of the ledger, those with observed sessions first, each opening its own page."""
    value = tracking._overview(state_root, project_id=project_id, reuse_seconds=tracking.REUSE_SECONDS, rhythm=True)
    value = tracking.outward(value)
    seen = value.get('session_tasks', {})
    tasks = [t for group in value['projects'] for t in group['tasks'] if t.get('selector')]
    tasks.sort(key=lambda t: (-(seen.get(t.get('id')) or 0), str((t.get('last_update') or {}).get('at') or t.get('created_at') or '')), reverse=False)
    title = 'Phiên Claude' if target == '/sessions' else 'Hướng đi'
    rows = ''.join(f'<li><a href="{_url(target, plan=t["selector"], project_id=t["project_id"])}">{icon("robot" if seen.get(t.get("id")) else "eyeoff", "sm", "run" if seen.get(t.get("id")) else "idle")}'
                   f'<span>{escape(t.get("row_title") or plan_name(t["selector"]))}</span></a> '
                   + (chip(tracking_text.t('{n} phiên').format(n=seen[t["id"]]), 'run') if seen.get(t.get('id')) else chip(tracking_text.t('chưa quan sát')))
                   + '</li>' for t in tasks)
    nothing = '<li>' + tracking_text.t('Sổ chưa có việc nào.') + '</li>'
    body = (f'<div class="pc"><div class="vhead"><h2>{tracking_text.t(title)}</h2>{tracking_dashboard.source_chip(value["generated_at"])}</div>'
            f'<p class="range">{tracking_text.t("Chọn một việc. Việc có phiên Claude đã quan sát đứng trước.")}</p><ul class="plain picklist">{rows or nothing}</ul></div>')
    style = STYLE + '.picklist{display:grid;gap:6px}.picklist a{display:inline-flex;align-items:center;gap:6px;text-decoration:none}.picklist a:hover{text-decoration:underline}'
    return tracking_dashboard.document(title, 'sessions' if target == '/sessions' else 'direction', body, style)
