"""Review rounds of a plan (LAPKH). A round is a revision that has at least one usable plan.advised event.
The lead's answers to that review's gaps are recorded; they inform the owner and decide nothing.
THONGNHAT: `disagreement` says whether the advisor and the lead agree; the first answer to a gap is kept."""
import difflib
import unicodedata

from ..ledger import LedgerError
from . import dientap

MAX_ROUNDS = 2                                  # repair rounds; the review after the last repair is the one past them
ACTIONS = ('fixed', 'declined')
MAX_REASON = 300
MAX_REVIEWS = MAX_ROUNDS + 1                    # reviews shown before a plan is over the repair rounds
CARD_REASON = 100                               # how much of a lead's reason a decision card keeps
SAME_GAP = 0.8                                  # difflib ratio from which two gaps are the same gap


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
    return {'round': rnd, 'max_rounds': MAX_ROUNDS, 'max_reviews': MAX_REVIEWS,
            'over_rounds': rnd is not None and rnd > MAX_REVIEWS, 'responses': _responses(state, event),
            'disagreement': {'kind': found['kind'], 'open_gaps': found['open_gaps'], 'reraised': found['reraised']}}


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
                if first and gap in merged: continue
                merged[gap] = {'gap': gap, 'action': item.get('action'), 'reason': item.get('reason')}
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
    """{kind, open_gaps, reraised} for the review `event` of `revision`; kind is none, agree, over_rounds, reraised, pending or answered
    (first that fits, in this order). `open_gaps`: gap numbers with no answer of this review; `reraised`: numbers of the gaps of this
    review that equal (after normalizing) a gap of the previous review which the lead declined."""
    state = state or {}
    gaps = event.get('gaps') if isinstance(event, dict) else None
    if not isinstance(event, dict) or event.get('usable') is not True or not isinstance(gaps, list):
        return {'kind': 'none', 'open_gaps': [], 'reraised': []}
    answers = {item['gap']: item for item in _responses(state, event)}
    open_gaps = [n for n in range(1, len(gaps) + 1) if n not in answers]
    reraised = []
    before = _previous(state, revision)
    if before is not None and gaps:
        declined = {item['gap'] for item in _responses(state, before) if item.get('action') == 'declined'}
        old = [_norm(g) for n, g in enumerate(before['gaps'], 1) if n in declined]
        reraised = [n for n, g in enumerate(gaps, 1) if any(_same(_norm(g), o) for o in old)]
    rnd = _round(state, revision)
    if not gaps: kind = 'agree'
    elif rnd is not None and rnd > MAX_REVIEWS: kind = 'over_rounds'
    elif reraised: kind = 'reraised'
    elif open_gaps: kind = 'pending'
    else: kind = 'answered'
    return {'kind': kind, 'open_gaps': open_gaps, 'reraised': reraised}


def respond(ledger, name, responses, author):
    """Record the lead's answers to the gaps of the latest revision's latest usable review. Every check runs before
    the write; a bad answer raises LedgerError and records nothing. The first answer to a gap of a review is kept: a different
    action or reason for it is refused (answer_conflict), the same one writes nothing. Returns plan show."""
    from . import plan as plans
    with ledger.transaction() as conn:
        state = plans.anchor_events(ledger, conn, name)
    revision, advice = _reviewed(state, name)
    out = _checked(responses, advice.get('gaps'), ledger.project, {item['gap'] for item in _responses(state, advice, first=True)})
    receipt = advice.get('receipt')
    with ledger.transaction(write=True) as conn:
        current = plans.anchor_events(ledger, conn, name)
        now = (current.get('advice') or {}).get(current.get('latest'))
        if current.get('latest') != revision or not isinstance(now, dict) or now.get('receipt') != receipt:
            raise LedgerError(f'Plan {name} changed while the gaps were being answered; read the review and answer it again.')
        kept = {item['gap']: item for item in _responses(current, now, first=True)}
        for item in out:                    # `out` names each gap once: _checked refuses a gap answered twice in one command
            old = kept.get(item['gap'])
            if old and (old['action'], old['reason']) != (item['action'], item['reason']):
                raise LedgerError(f'answer_conflict: gap {item["gap"]} already has the answer {old["action"]} ("{old["reason"]}") for this review; '
                                  'the first answer is kept. Nothing was written.')
        fresh = [item for item in out if item['gap'] not in kept]
        if fresh:
            plans.emit(ledger, conn, current['task_id'], 'plan.gaps_answered',
                       {'plan': current['name'], 'revision': revision, 'sha': now.get('sha'), 'receipt': receipt, 'responses': fresh, 'by': author})
    return plans._show(ledger, name)


def _reviewed(state, name):
    """The latest revision's latest review, when it is usable and names at least one gap."""
    revision = state.get('latest')
    advice = (state.get('advice') or {}).get(revision)
    gaps = advice.get('gaps') if isinstance(advice, dict) else None
    if not isinstance(advice, dict) or advice.get('usable') is not True or not isinstance(gaps, list) or not gaps:
        raise LedgerError(f'Plan {name} revision {revision} has no usable review with gaps to answer.')
    return revision, advice


def _checked(responses, gaps, project_root=None, answered=()):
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
        found = [] if gap in answered else dientap.decline_codes({'angle': angle}, item, project_root or '.')
        if found:                           # an answer already kept (written before DIENTAP) is judged by answer_conflict, as before
            raise LedgerError(f'decline_needs_evidence: {", ".join(found)}: gap {gap} ({angle}) is declined without evidence '
                              'files [{"path", "sha256"}] that exist with that sha256; fix it or give the evidence. Nothing was written.')
        keep = action == 'declined' and angle in dientap.TRIAL_ANGLES and gap not in answered
        out.append({'gap': gap, 'action': action, 'reason': reason.strip(), **({'evidence': item['evidence']} if keep else {})})
    return out
