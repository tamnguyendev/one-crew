"""Review rounds of a plan (LAPKH). A round is a revision that has at least one usable plan.advised event.
The lead's answers to that review's gaps are recorded; they inform the owner and decide nothing.
THONGNHAT: `disagreement` says whether the advisor and the lead agree; the first answer to a gap is kept."""
import difflib
import hashlib
import re
import json
import unicodedata

from ..ledger import LedgerError
from . import dientap

MAX_ROUNDS = 2                                  # repair rounds; the review after the last repair is the one past them
ACTIONS = ('fixed', 'declined')
MAX_REASON = 300
MAX_REVIEWS = MAX_ROUNDS + 1                    # reviews shown before a plan is over the repair rounds
CARD_REASON = 100                               # how much of a lead's reason a decision card keeps
OBJECTION = 'objection'                           # angle of the issue made for an objection that names no gap; no advisor reply can carry it
SAME_GAP = 0.8                                  # difflib ratio from which two gaps are the same gap
MAX_EXCHANGE = 3                                # VONGCOVAN: times the advisor reads the lead's answers


def _round(state, revision):
    """How many revisions r <= `revision` have at least one usable plan.advised (None when none)."""
    seen = set()
    if type(revision) is int:
        for row in state.get('advised_all') or ():
            rev, usable = row[0], row[1]
            if usable is True and type(rev) is int and rev <= revision: seen.add(rev)
    return len(seen) or None


def view(state, revision, event):
    """{round, max_rounds, max_reviews, over_rounds, responses, disagreement} for the review `event` of `revision`.

    `round` is how many revisions r <= `revision` have at least one usable plan.advised (a repeat on the same revision
    adds none; an unusable review adds none and erases none). No such revision: round is None. `responses` are the
    lead's answers whose receipt is this review's, one per gap, later answers winning, ordered by gap. `event` None: {}."""
    if not event: return {}
    state = state or {}
    rnd = _round(state, revision)
    found = disagreement(state, revision, event)
    waiting = {key: found[key] for key in ('unread', 'notes') if found.get(key)}
    return {'round': rnd, 'max_rounds': MAX_ROUNDS, 'max_reviews': MAX_REVIEWS,
            'over_rounds': rnd is not None and rnd > MAX_REVIEWS, 'responses': sorted([*_responses(state, event), *_carried(state, event)], key=lambda item: item['gap']),
            'disagreement': {'kind': found['kind'], 'open_gaps': found['open_gaps'], 'reraised': found['reraised'], **waiting}}


def _carried(state, event):
    """The gaps of this review that are disagreements the lead answered in an earlier one: the advisor still holds them, so what they
    wait for is the owner's side, not another answer. Marked `carried`; an answer given to this review wins."""
    if not isinstance(event, dict) or 'issues' not in event: return []
    codes, given = event.get('codes') or [], {item['gap'] for item in _responses(state, event)}
    rows = {r['code']: r for r in issues(state, event)}
    return [{'gap': n, 'action': rows[c]['action'], 'reason': rows[c]['reason'], 'carried': True} for n, c in enumerate(codes, 1)
            if n not in given and c in rows and rows[c]['action'] and needs_side(rows[c])]


def waits_for_lead(stand):
    """Of a `view`: True while the next move is the lead's, so the owner's bell waits: gaps without an answer, or an answer "fixed" given to
    this review (a new revision is promised). An answer carried from an earlier review promises nothing."""
    kind = ((stand or {}).get('disagreement') or {}).get('kind')
    return kind == 'pending' or (kind == 'answered' and any(r.get('action') == 'fixed' and not r.get('carried') for r in stand.get('responses') or ()))


def counted(asked, replies, level):
    """Whether this reading is one of the exchange rounds: not when every row sent got an `accept` that a less independent advisor cannot give."""
    return any(not (row.get('held') == 'cross_vendor' and level != 'cross_vendor' and (replies.get(row['code']) or ('',))[0] == 'accept') for row in asked)


def _responses(state, event, first=False):
    """Answers for this review's receipt only: event order, one per gap, the newest kept (the first with `first`, as respond keeps
    it: a ledger written before THONGNHAT may hold several answers to one gap), then by gap number."""
    receipt = event.get('receipt') if isinstance(event, dict) else None
    merged = {}
    for payload in state.get('gap_answers') or ():
        if not isinstance(payload, dict) or payload.get('receipt') != receipt: continue
        for item in payload.get('responses') or ():
            if isinstance(item, dict) and 'gap' in item:
                gap = item['gap']
                old = merged.get(gap)
                if first and old and (old.get('ref') or not item.get('ref')       # VONGCOVAN: only a missing ref can still be added
                                      or (item.get('action'), item.get('reason')) != (old['action'], old['reason'])): continue
                merged[gap] = {'gap': gap, 'action': item.get('action'), 'reason': item.get('reason'), **({'ref': item['ref']} if item.get('ref') else {})}
    return [merged[gap] for gap in sorted(merged)]


def _norm(gap):
    """A gap's text to compare: lower case, no punctuation or symbol, single spaces."""
    text = gap.get('what') if isinstance(gap, dict) else gap
    text = ''.join(' ' if unicodedata.category(c)[0] in 'PSZC' else c for c in str(text or '').casefold())
    return ' '.join(text.split())


def _same(left, right):
    return bool(left) and bool(right) and (left == right or difflib.SequenceMatcher(None, left, right).ratio() >= SAME_GAP)


def _previous(state, revision):
    """The usable review (with a gaps list) of the largest revision below `revision`, or None. A repeat review of the same revision is
    not compared on purpose: the state keeps only the newest review of a revision (plan.py), and 'raised again' means the advisor still
    objects after the lead's revision; a repeat on unchanged text is answered afresh under its own receipt (and the card shows the answers)."""
    advice = state.get('advice') or {}
    for rev in sorted((r for r in advice if type(r) is int and type(revision) is int and r < revision), reverse=True):
        event = advice[rev]
        if isinstance(event, dict) and event.get('usable') is True and isinstance(event.get('gaps'), list): return event
    return None


def disagreement(state, revision, event):
    """{kind, open_gaps, reraised} for the review `event` of `revision`; kind is none, agree, unread, over_rounds, reraised, pending or
    answered (first that fits, in this order). agree: no gap and the advisor accepted every issue's latest answer; unread: no gap but
    not so. `unread` (key only when not 0): the answers "fixed" the advisor has not read. `open_gaps`: gap numbers with no answer of this review; `reraised`: numbers of the gaps of this
    review that equal (after normalizing) a gap of the previous review which the lead declined."""
    state = state or {}
    gaps = event.get('gaps') if isinstance(event, dict) else None
    rows = issues(state, latest_review(state, revision))
    waiting = {'unread': len(unread(rows))} if unread(rows) else {}     # also under an unusable review: nobody has read them
    if not isinstance(event, dict) or event.get('usable') is not True or not isinstance(gaps, list):
        return {'kind': 'none', 'open_gaps': [], 'reraised': [], **waiting}
    answers = {item['gap']: item for item in [*_carried(state, event), *_responses(state, event)]}
    open_gaps = [n for n in range(1, len(gaps) + 1) if n not in answers]
    reraised = []
    before = _previous(state, revision)
    if before is not None and gaps:
        declined = {item['gap'] for item in _responses(state, before) if item.get('action') == 'declined'}
        old = [_norm(g) for n, g in enumerate(before['gaps'], 1) if n in declined]
        reraised = [n for n, g in enumerate(gaps, 1) if any(_same(_norm(g), o) for o in old)]
    rnd = _round(state, revision)
    # an objection with no gap and no issue of its own is only in a review recorded before advance() made one: shown, never blocking
    if not gaps: kind = 'agree' if all(accepted(r) for r in rows) and not objected(event) else 'unread'
    elif rnd is not None and rnd > MAX_REVIEWS: kind = 'over_rounds'
    elif reraised: kind = 'reraised'
    elif open_gaps: kind = 'pending'
    else: kind = 'answered'
    notes = [r['note'] for r in rows if accepted(r) and r['note']] if kind == 'agree' else []
    return {'kind': kind, 'open_gaps': open_gaps, 'reraised': reraised, **waiting, **({'notes': notes} if notes else {})}


def objected(event):
    """What the advisor wrote on each question it objects to ('' when it gave no words). An objection is not agreement, gap or no gap."""
    answers = event.get('answers') if isinstance(event, dict) else None
    return [str(a.get('note') or '').strip() for a in answers or [] if isinstance(a, dict) and a.get('verdict') == 'objection']


def respond(ledger, name, responses, author):
    """Record the lead's answers to the gaps of the latest revision's latest usable review. Every check runs before
    the write; a bad answer raises LedgerError and records nothing. The first answer to a gap of a review is kept: a different
    action or reason for it is refused (answer_conflict), the same one writes nothing. Returns plan show."""
    from . import plan as plans
    if isinstance(responses, list) and any(isinstance(r, dict) and 'id' in r and 'gap' not in r for r in responses):
        raise LedgerError(f'These answer open points of the exchange: use onecrew plan exchange {name} --answers <file>. Nothing was written.')
    with ledger.transaction() as conn:
        state = plans.anchor_events(ledger, conn, name)
    revision, advice = _reviewed(state, name)
    out = _checked(responses, advice.get('gaps'), ledger.project)
    receipt = advice.get('receipt')
    with ledger.transaction(write=True) as conn:
        current = plans.anchor_events(ledger, conn, name)
        now = latest_review(current, current.get('latest'))
        if current.get('latest') != revision or not isinstance(now, dict) or now.get('receipt') != receipt:
            raise LedgerError(f'Plan {name} changed while the gaps were being answered; read the review and answer it again.')
        kept = {item['gap']: item for item in _responses(current, now, first=True)}
        for item in out:                    # `out` names each gap once: _checked refuses a gap answered twice in one command
            old = kept.get(item['gap'])
            if old and ((old['action'], old['reason']) != (item['action'], item['reason'])
                        or (old.get('ref') and item.get('ref') and old['ref'] != item['ref'])):
                raise LedgerError(f'answer_conflict: gap {item["gap"]} already has the answer {old["action"]} ("{old["reason"]}") for this review; '
                                  'the first answer is kept. Nothing was written.')
        fresh = [item for item in out if item['gap'] not in kept or (item.get('ref') and not kept[item['gap']].get('ref'))]
        if fresh:
            plans.emit(ledger, conn, current['task_id'], 'plan.gaps_answered',
                       {'plan': current['name'], 'revision': revision, 'sha': now.get('sha'), 'receipt': receipt, 'responses': fresh, 'by': author})
    return plans._show(ledger, name)


def _reviewed(state, name):
    """The latest revision's latest USABLE review, when it names at least one gap. An unusable call after it (the advisor broke down)
    takes nothing away: the lead can still answer, so an unanswered issue never locks the approval (VONGCOVAN)."""
    revision = state.get('latest')
    advice = latest_review(state, revision)
    if advice is None or advice.get('revision') != revision or not advice.get('gaps'):
        raise LedgerError(f'Plan {name} revision {revision} has no usable review with gaps to answer.')
    return revision, advice


def _checked(responses, gaps, project_root=None):
    """The answers, normalized, or LedgerError. A bool is not a gap number. DIENTAP (D12): a decline of a real_trial or test_environment gap
    needs evidence [{path, sha256}] of real files (dientap.decline_codes), always, switch or not; the evidence is kept with the answer."""
    if type(responses) is not list or not responses:
        raise LedgerError('responses: expected a non-empty list.')
    n, seen, out = len(gaps), set(), []
    for item in responses:
        if type(item) is not dict:
            raise LedgerError('responses: each answer must be an object with gap, action and reason.')
        gap, action, reason = item.get('gap'), item.get('action'), item.get('reason')
        if type(gap) is not int or gap < 1 or gap > n:
            raise LedgerError(f'gap: expected an integer from 1 to {n}.')
        if gap in seen:
            raise LedgerError(f'gap {gap} is answered more than once.')
        if action not in ACTIONS:
            raise LedgerError('action: expected fixed or declined.')
        if type(reason) is not str or not reason.strip() or len(reason.strip()) > MAX_REASON:
            raise LedgerError(f'reason: expected 1 to {MAX_REASON} characters.')
        seen.add(gap)
        angle = gaps[gap - 1].get('angle') if isinstance(gaps[gap - 1], dict) else None
        found = dientap.decline_codes({'angle': angle}, item, project_root or '.')
        if found:                           # every decline is checked, a repeat of an answer written before DIENTAP too
            raise LedgerError(f'decline_needs_evidence: {", ".join(found)}: gap {gap} ({angle}) is declined without evidence '
                              'files [{"path", "sha256"}] that exist with that sha256; fix it or give the evidence. Nothing was written.')
        keep = action == 'declined' and angle in dientap.TRIAL_ANGLES
        ref = item.get('ref')
        if ref is not None and (type(ref) is not str or not ref.strip() or len(ref.strip()) > MAX_REASON):
            raise LedgerError(f'ref: expected 1 to {MAX_REASON} characters (where it was fixed, or the proof of the refusal).')
        out.append({'gap': gap, 'action': action, 'reason': reason.strip(), **({'ref': ref.strip()} if ref else {}), **({'evidence': item['evidence']} if keep else {})})
    return out


# ---- VONGCOVAN: one issue code per objection, carried from review to review --------------------------------------------------------------

def latest_review(state, revision):
    """The newest usable review (with a gaps list) recorded for `revision` or a lower one, or None. Repeat reviews of a revision count.
    A review with an issue list wins over a later one without (an older OneCrew wrote it), so no issue is dropped that way."""
    seen = [e for e in (state or {}).get('reviews') or [] if type(revision) is int and e.get('revision') <= revision]
    return next((e for e in reversed(seen) if 'issues' in e), seen[-1] if seen else None)


def issues(state, event):
    """The issues of one review with the lead's answers to that review laid on them. `seen`: the advisor has read this answer;
    `verdict`: the advisor's last word (accept, keep, None), kept until the advisor changes it. An old review has no issue list: its gaps."""
    if not event: return []
    gaps = event.get('gaps') or []
    codes = event.get('codes') or [f'V{n}' for n in range(1, len(gaps) + 1)]
    rows = {r['code']: dict(r) for r in event.get('issues') or [_row(c, g) for c, g in zip(codes, gaps)]}
    for item in _responses(state, event):
        if 0 < item['gap'] <= len(codes):
            rows[codes[item['gap'] - 1]].update(action=item['action'], reason=item['reason'], ref=item.get('ref'), seen=False)
    return list(rows.values())


def _row(code, gap):
    return {'code': code, 'what': gap['what'], 'why': gap['why'], 'suggestion': gap['suggestion'], 'angle': gap['angle'],
            'action': None, 'reason': None, 'ref': None, 'seen': False, 'verdict': None, 'note': None, 'held': None}


def to_judge(state, revision):
    """(rows the advisor must judge now, the review they come from): the answered, not accepted issues the advisor has not read,
    while the answers of this plan were read fewer than MAX_EXCHANGE times."""
    event = latest_review(state, revision)
    if not event or (state or {}).get('reads', 0) >= MAX_EXCHANGE: return [], event
    return [r for r in issues(state, event) if r['action'] and not r['seen'] and r['verdict'] != 'accept'], event


def _answer(row):
    return row.get('action'), row.get('reason'), row.get('ref')


def advance(state, revision, gaps, replies, asked, level, objections=(), marks=()):
    """What a usable review records: {issues, gaps, codes}. `replies` = {code: (accept|keep, note)}, counted only for a row of `asked`
    (what the prompt carried) whose answer is still the one sent. Open gaps: every disagreement and unanswered issue, then the new
    ones; a fixed answer not read yet stays in the issue list. `objections`: the advisor's notes on the questions it objects to, one issue of
    their own with the same code for as long as the plan is reviewed. The gaps named with it are its `with`: it is asked inside them while they
    are asked, and closes when a later review without objections finds them all accepted. A new gap with the words of a known issue keeps that code. An issue a cross-vendor advisor holds is not closed by a less independent one."""
    sent = {r['code']: _answer(r) for r in asked}
    event = latest_review(state, revision)
    due = {r['code'] for r in to_judge(state, revision)[0] if sent.get(r['code']) == _answer(r)}
    rows = issues(state, event)
    for row in rows:
        if row['code'] not in due or row['code'] not in replies: continue
        verdict, note = replies[row['code']]
        if row.get('held') == 'cross_vendor' and level != 'cross_vendor':   # a less independent advisor only adds words: it closes and replaces none
            if verdict == 'accept': continue
            if row.get('note') and note not in row['note']: note = f'{note} · trước đó: {row["note"]}'
        row.update(verdict=verdict, note=note, seen=True)
    opened = [r for r in rows if needs_side(r) or (not r['action'] and r['verdict'] != 'accept')]
    number = max([int(r['code'][1:]) for r in rows] or [0])
    old = list(rows)                                 # two new gaps of one review are two issues, however alike their words
    objections = list(objections)
    marks = [m or text_mark(n) for n, m in zip(objections, list(marks) or [None] * len(objections))]     # of each note's whole text, cut or not
    if objections: gaps = [*gaps, _objection_gap(objections)]              # last: the gaps it came with have their codes by then
    named = []
    for gap in gaps:
        known = next((r for r in old if (r['angle'] == OBJECTION if gap['angle'] == OBJECTION else _norm(gap) == _norm(r['what']))), None)
        if known is None:
            number += 1
            known = _row(f'V{number}', gap)
            if gap['angle'] == OBJECTION: known['heard'] = marks
            rows.append(known)
        elif gap['angle'] == OBJECTION and set(marks) - set(known.get('heard') or ()):   # new words: the answer and any choice were about others
            lower = known.get('held') == 'cross_vendor' and level != 'cross_vendor'
            if accepted(known) and not lower:
                known.update(what=gap['what'], heard=marks, verdict=None, note=None)
            else:                                                   # words not accepted stay beside the new ones, a hold stays a hold
                known.update(what=f'{gap["what"]} · trước đó: {known["what"]}', heard=[*(known.get('heard') or ()), *marks])
                if known['verdict'] != 'keep': known.update(verdict=None, note=None)
            known.update(action=None, reason=None, ref=None, seen=False)
        elif known not in opened:                                               # accepted once, raised again
            known.update(verdict='keep', note=known['note'] if known.get('held') == 'cross_vendor' != level else None)
        if level == 'cross_vendor' or not known.get('held'): known['held'] = level
        if known not in opened: opened.append(known)
        if gap['angle'] != OBJECTION: named.append(known['code'])
        else:
            before = {r['code'] for r in opened}                             # an earlier company still open stays
            known['with'] = sorted({*named, *(c for c in known.get('with') or () if c in before)}, key=lambda c: int(c[1:]))
    if not objections: opened = _close_company(rows, opened, replies, due, level)
    return {'issues': rows, 'codes': [r['code'] for r in opened],
            'gaps': [{k: r[k] for k in ('angle', 'what', 'why', 'suggestion')} for r in opened]}


def _close_company(rows, opened, replies, due, level):
    """A review without objections: an objection issue whose accompanying gaps are all accepted is accepted with them. One the advisor keeps
    is closed only by asking about that very row and hearing it agree; one asked about now is closed by that reply alone. Returns the rows
    still open."""
    by = {r['code']: r for r in rows}
    for row in rows:
        company = [by[c] for c in row.get('with') or () if c in by]
        if not company or not all(accepted(r) for r in company): continue
        code = row['code']
        if row.get('verdict') == 'keep' or (code in due and (replies.get(code) or ('',))[0] != 'accept'): continue
        if row.get('held') == 'cross_vendor' and level != 'cross_vendor': continue
        row.update(verdict='accept', seen=True)
        opened = [r for r in opened if r is not row]
    return opened


def text_mark(text):
    """What tells one objection from another: its whole text, without case, punctuation or spacing."""
    return hashlib.sha256(_norm(text).encode('utf-8', 'replace')).hexdigest()[:16]


def _objection_gap(notes):
    said = ' · '.join(n for n in notes if n)
    what = 'Phản đối chưa nêu chỗ cần sửa: ' + said if said else 'Phản đối chưa nêu lý do'
    return {'angle': OBJECTION, 'what': what if len(what) <= MAX_REASON else what[:MAX_REASON - 1] + '…', 'why': 'cố vấn không nêu chỗ cần sửa',
            'suggestion': 'lead hỏi lại cố vấn chỗ cần sửa và trả lời, rồi chạy lại plan advise'}


def _open_objections(state, revision):
    """The objection issues the lead has not answered and the advisor has not accepted, with the review that holds them."""
    event = latest_review(state, revision)
    if not event or 'issues' not in event: return [], event
    return [r for r in issues(state, event) if r['angle'] == OBJECTION and not r['action'] and not accepted(r)], event


def accepted(row):
    """The advisor accepted this issue, and the lead has given no answer it has not read since."""
    return row['verdict'] == 'accept' and not (row['action'] and not row['seen'])


def unread(rows):
    """The issues the lead says are fixed and the advisor has not read (no reply, or a reply that could not be used)."""
    return [r for r in rows if r['action'] == 'fixed' and not r['seen']]


def needs_side(row):
    """A real disagreement: the advisor keeps its objection, or the lead declined and the advisor has not accepted. An objection that
    named no gap is one as soon as the lead has answered it, until the advisor accepts: "fixed" points at nothing the advisor asked for."""
    return (row['verdict'] == 'keep' or (row['action'] == 'declined' and row['verdict'] != 'accept')
            or bool(row.get('angle') == OBJECTION and row['action'] and not accepted(row)))


def open_sides(state, revision):
    """The rows the owner has to choose on. Only reviews that carry an issue list: a plan reviewed before this feature is as before."""
    event = latest_review(state, revision)
    if not event or 'issues' not in event: return []
    orphans, _ = _open_objections(state, revision) if event.get('revision') != revision else ([], None)     # amended: the lead cannot answer
    return _asked(issues(state, event), {r['code'] for r in orphans})


def _asked(rows, orphans=()):
    """The rows that are questions to the owner. An objection that came with gaps is no question of its own while one of them is asked:
    that one carries its words (`also`), so the owner is asked once and reads both."""
    wanted = [dict(r) for r in rows if needs_side(r) or r['code'] in orphans]
    for row in list(wanted):
        host = next((r for r in wanted if r['code'] in (row.get('with') or ())), None)
        if host is None: continue
        host['also'] = [row.get(k) for k in ('code', 'what', 'action', 'reason', 'ref', 'verdict', 'note')]
        wanted.remove(row)
    return wanted


def chosen_words(state, revision, sides):
    """{code: pin} of the disagreements the owner just chose on: what they had read."""
    return {r['code']: side_pin(r) for r in open_sides(state, revision) if r['code'] in (sides or {})}


def unchosen(state):
    """The disagreements open now that the owner's approval does not carry, or carries for other words."""
    words = (state.get('owner_approved') or {}).get('side_words') or {}
    asked = open_sides(state, state.get('latest'))
    found = [r['code'] for r in asked if words.get(r['code']) != side_pin(r)]
    carried = {r['also'][0] for r in asked if r.get('also') and words.get(r['code']) == side_pin(r)}   # chosen inside another question
    silent_ones, _ = _open_objections(state, state.get('latest'))       # not answered yet: not the owner's turn, and no machine record either
    return found + [r['code'] for r in silent_ones if r['code'] not in {*found, *carried} and words.get(r['code']) != side_pin(r)]


def repeat_refusal(state, revision, side):
    """Why saying an approval again is not answered "approved": '' when it may. It records nothing either way."""
    late = unchosen(state)
    late += [c for c in silent(state, revision) if c not in late]
    if not late and all(way(str(s).partition('=')[2].partition('@')[0]) != 'covan' for s in side or ()): return ''
    return (f'already_approved: revision {revision} was approved before and that approval still stands; nothing new was recorded. '
            + (f'Still open with the advisor: {", ".join(late)}. ' if late else '')
            + (f'The lead answers {", ".join(silent(state, revision))} with onecrew plan respond {state.get("name")} --file <answers.json> '
               '--author <model>. ' if silent(state, revision) else '')
            + 'To follow the advisor or to record a choice, the lead writes the next revision (plan amend).')


def amend_refusal(state, approved_contract):
    """Why `plan amend` is refused before anything is written: '' when it may go on. Where the machine may record a revision by itself, a
    point the advisor raised and the lead has not answered would leave the new revision waiting for the owner. Answering is always open then:
    `silent` names only points of a review of the latest revision."""
    late = silent(state, state.get('latest'))
    gate = (approved_contract.get('owner_gate') or {}).get('amendments')
    if not late or not state.get('owner_approved') or gate not in ('record-minor', 'record-same-goal'): return ''
    return (f'answer_required: the lead has not answered {", ".join(late)} of the advisor on revision {state.get("latest")}; changing the contract '
            f'first would leave the new revision waiting for the owner. Answer first: onecrew plan respond {state.get("name")} --file '
            '<answers.json> --author <model>, then run plan amend again. Nothing was written.')


def silent(state, revision):
    """The codes the lead has not answered and still can (`plan respond`: a usable review of this very revision carries them). Only reviews
    with an issue list. After an amend nobody reviewed, the answer cannot be given: nothing blocks, card_note says it."""
    event = latest_review(state, revision)
    if not event or 'issues' not in event or event.get('revision') != revision or not event.get('gaps'): return []
    return [r['code'] for r in issues(state, event) if not r['action'] and r['verdict'] != 'accept']


def card_note(state, revision):
    """What the card and the page say is still open beside the gaps: '' when nothing is."""
    event = latest_review(state, revision)
    if not event or 'issues' not in event: return ''
    rows = issues(state, event)
    counts = ((sum(1 for r in rows if not r['action'] and r['verdict'] != 'accept'), 'việc lead chưa trả lời'),
              (len(unread(rows)), 'việc lead nói đã sửa, cố vấn chưa xem lại'),
              (sum(1 for r in rows if r['action'] and not r['ref'] and not accepted(r)), 'việc thiếu chỗ sửa hoặc bằng chứng'))
    parts = [f'{n} {words}' for n, words in counts if n]
    silent_codes = [r['code'] for r in rows if not r['action'] and r['verdict'] != 'accept']
    if silent_codes: parts[0] += f' ({", ".join(silent_codes)})'                 # named, so a revision nobody reviewed shows which
    if any(r.get('held') == 'cross_vendor' for r in unread(rows)): parts.append('cần cố vấn khác hãng xem lại')
    if parts and event.get('revision') != revision: parts.append('cố vấn chưa xem bản này')
    return ' · '.join(parts)


def side_pin(row):
    """The hash of what the owner reads of one disagreement (the advisor's words and the lead's answer). The ledger keeps and compares the whole
    of it; the owner sees and types its first six characters. A shorter value an older ledger holds matches nothing: the owner is asked again."""
    said = [row.get(k) for k in ('code', 'what', 'why', 'suggestion', 'action', 'reason', 'ref', 'verdict', 'note')]
    if row.get('also'): said.append(row['also'])
    return hashlib.sha256(json.dumps(said, ensure_ascii=False).encode('utf-8', 'replace')).hexdigest()


def _shown(state, revision, code):
    """(pin of today's words or None, pins of every words this code was shown open with)."""
    pins, answers = set(), list((state or {}).get('gap_answers') or ())
    for event in (state or {}).get('reviews') or ():
        if 'issues' not in event or type(revision) is not int or event.get('revision') > revision: continue
        for k in range(len(answers) + 1):               # every state a page could have shown: before and after each answer
            pins |= {side_pin(r) for r in _asked(issues(dict(state, gap_answers=answers[:k]), event)) if r['code'] == code}
    now = next((side_pin(r) for r in open_sides(state, revision) if r['code'] == code), None)
    return now, pins


def side_hint(state, revision, code):
    """'' while this code was only ever shown open with today's words, so whatever the owner read is what is chosen. Else '@<six>' of
    today's words: a choice that does not name it may be for words the owner read before they changed."""
    now, pins = _shown(state, revision, code)
    return '' if now is None or pins <= {now} else '@' + now[:6]


# The owner writes a side in words, never a letter: A and B are the options of a plan and of `plan exchange`, a second meaning invites a wrong choice.
WAYS = {'lead': 'lead', 'covan': 'covan', 'cốvấn': 'covan', 'advisor': 'covan'}
ASK_WAY = '<lead or covan>'


def way(text):
    """'theo cố vấn', 'covan', 'advisor' as 'covan'; 'theo lead' as 'lead'; anything else unchanged in upper case, so it is refused."""
    said = re.sub(r'^theo[\s_-]*', '', unicodedata.normalize('NFC', str(text)).strip().lower())
    return WAYS.get(re.sub(r'[\s_-]+', '', said), str(text).strip().upper())


def check_sides(state, revision, sides):
    """{code: 'lead'} for every open disagreement, from ['V2=lead', ...]; else LedgerError. The advisor's way approves nothing.
    A choice holds only for the words the owner read: where they changed it is written V2=lead@<pin> (side_hint)."""
    chosen, named = {}, {}
    for text in sides or ():
        code, _, letter = str(text).partition('=')
        letter, _, pin = letter.partition('@')
        code, letter = code.strip().upper(), way(letter)
        if pin: named[code] = '@' + pin.strip().lower()
        if letter not in ('lead', 'covan'):
            raise LedgerError(f'side_invalid: {text}: expected <code>=lead (theo lead) or <code>=covan (theo cố vấn). A and B are not used here.')
        if chosen.setdefault(code, letter) != letter: raise LedgerError(f'side_invalid: {code} is given both ways.')
    waiting = silent(state, revision)
    if waiting:
        raise LedgerError(f'answer_required: the lead has not answered {", ".join(waiting)} of the advisor; record the answers first: '
                          f'onecrew plan respond {state.get("name")} --file <answers.json> --author <model>. Nothing was written.')
    wanted = [r['code'] for r in open_sides(state, revision)]
    extra = sorted(set(chosen) - set(wanted))
    if extra: raise LedgerError('side_unknown: ' + ', '.join(extra) + ' is not an open disagreement of this plan.')
    missing = [c for c in wanted if c not in chosen]
    if missing:
        raise LedgerError('side_required: lead and advisor still disagree on ' + ', '.join(missing) + '; approving picks no side by itself. '
                          'Read plan present, then add ' + ' '.join(f'--side {c}={ASK_WAY}{side_hint(state, revision, c)}' for c in missing) + ' (lead = theo lead, covan = theo cố vấn). Nothing was written.')
    alike = []
    for c in wanted:
        now, pins = _shown(state, revision, c)
        if any(p != now and p[:6] == now[:6] for p in pins): alike.append(c)
    if alike:
        raise LedgerError('side_ambiguous: two different words shown for ' + ', '.join(alike) + ' have the same six characters, so the one you '
                          'read cannot be told and nothing is guessed: run onecrew plan advise again and the lead answers the new review in other words '
                          '(plan respond). Nothing was written.')
    hints = {c: side_hint(state, revision, c) for c in wanted}
    stale = [c for c in wanted if named.get(c, '') != hints[c] and (hints[c] or c in named)]
    if stale:
        now = {r['code']: '@' + side_pin(r)[:6] for r in open_sides(state, revision)}
        raise LedgerError('side_required: the words of ' + ', '.join(stale) + ' are not the ones your choice names (the advisor or the lead said '
                          'something else since), so nothing is chosen there. Read plan present again, then run approve again with '
                          + ' '.join(f'--side {c}={ASK_WAY}{now[c]}' for c in stale) + '. Nothing was written.')
    against = [c for c, letter in chosen.items() if letter == 'covan']
    if against:
        raise LedgerError('side_advisor: you chose the advisor on ' + ', '.join(against) + ': not approved. The lead changes the contract '
                          'the way the advisor asks and asks again. Nothing was written.')
    return chosen


def _cell(text):
    """One cell of the table: no line break, control character or column mark, so no text of the lead or the advisor fills another column."""
    shown = ''.join(c if c.isprintable() else ' ' for c in str(text or ''))          # a terminal escape or a reading-order mark moves words too
    return ' '.join(shown.split()).replace('|', '/')


def table_lines(state, revision):
    """The Vietnamese block of the approval and acceptance page, one string per line; [] when no review of this kind exists."""
    event = latest_review(state, revision)
    if not event or 'issues' not in event: return []
    level = str(event.get('independence'))
    who = ('khác hãng với người soạn' if level == 'cross_vendor' else 'CÙNG HÃNG với người soạn: KHÔNG độc lập' if level.startswith('same')
           else 'không rõ hãng: chưa chứng minh được độc lập')
    checks = event.get('checks') or {}
    out = [f'Cố vấn {event.get("provider")} {event.get("model")} (bản {event["revision"]}), {who}; đã đọc trả lời {state.get("reads", 0)}/{MAX_EXCHANGE} vòng.',
           'Người dùng thấy gì: ' + (_cell(checks.get('user_sees')) or 'cố vấn không trả lời'),
           'Thời gian/công thừa: ' + (_cell(checks.get('effort')) or 'cố vấn không trả lời')]
    rows = issues(state, event)
    against = [] if event.get('gaps') else ['Cố vấn phản đối, chưa nêu chỗ cần sửa: ' + (_cell(note) or 'chưa nêu lý do') for note in objected(event)]
    if not rows: return out + (against or ['Cố vấn không nêu vấn đề nào.'])
    out += against
    out.append('Cố vấn nêu | Lead đã làm | Cố vấn chấp nhận?')
    missing = []
    for r in rows:
        if r['action']:
            lead = ('đã sửa: ' if r['action'] == 'fixed' else 'từ chối: ') + _cell(r['reason']) + (f' [{_cell(r["ref"])}]' if r['ref'] else '')
        else: lead = 'CHƯA TRẢ LỜI'
        if r['action'] and not r['seen']: said = 'chưa xem câu trả lời' + {'keep': ' (trước đó: không)', 'accept': ' (trước đó: có)'}.get(r['verdict'], '')
        else: said = {'accept': 'có', 'keep': 'KHÔNG'}.get(r['verdict'], '-') + (f': {_cell(r["note"])}' if r['note'] else '')
        out.append(f'{r["code"]} {_cell(r["what"])} | {lead} | {said}')
        if accepted(r): continue
        if not r['action']: missing.append(f'{r["code"]} lead chưa trả lời')
        elif not r['ref']: missing.append(f'{r["code"]} thiếu ' + ('chỗ sửa' if r['action'] == 'fixed' else 'bằng chứng'))
        elif not r['seen']: missing.append(f'{r["code"]} cố vấn chưa xem')
    if unread(rows): out.append(f'{len(unread(rows))} việc lead nói đã sửa, cố vấn chưa xem lại')
    if missing: out.append('CÒN THIẾU: ' + '; '.join(missing))
    for r in _asked(rows):
        hint = side_hint(state, revision, r['code'])
        also = r.get('also')
        out.append(f'CHỌN {r["code"]}: "{r["code"]} theo lead" (được duyệt) = ' + (_cell(r['reason']) or 'giữ như đang viết')
                   + f' | "{r["code"]} theo cố vấn" (chưa duyệt, lead sửa rồi trình lại) = {_cell(r["suggestion"])}'
                   + (f' | kèm: {_cell(also[1])}' + (f' (lead: {_cell(also[3])})' if also[3] else '') if also else '')
                   + (f' | lời đã đổi, ghi đúng: {r["code"]}=lead{hint} hoặc {r["code"]}=covan{hint}' if hint else ''))
    return out
