"""Review rounds of a plan (LAPKH). A round is a revision that has at least one usable plan.advised event.
The lead's answers to that review's gaps are recorded; they inform the owner and decide nothing."""
from ..ledger import LedgerError

MAX_ROUNDS = 2                                  # repair rounds; the review after the last repair is the one past them
ACTIONS = ('fixed', 'declined')
MAX_REASON = 300
MAX_REVIEWS = MAX_ROUNDS + 1                    # reviews shown before a plan is over the repair rounds
CARD_REASON = 100                               # how much of a lead's reason a decision card keeps


def view(state, revision, event):
    """{round, max_rounds, max_reviews, over_rounds, responses} for the review `event` of `revision`.

    `round` is how many revisions r <= `revision` have at least one usable plan.advised (a repeat on the same revision
    adds none; an unusable review adds none and erases none). No such revision: round is None. `responses` are the
    lead's answers whose receipt is this review's, one per gap, later answers winning, ordered by gap. `event` None: {}."""
    if not event: return {}
    state = state or {}
    seen = set()
    if type(revision) is int:
        for row in state.get('advised_all') or ():
            rev, usable = row[0], row[1]
            if usable is True and type(rev) is int and rev <= revision: seen.add(rev)
    count = len(seen)
    rnd = count or None
    return {'round': rnd, 'max_rounds': MAX_ROUNDS, 'max_reviews': MAX_REVIEWS,
            'over_rounds': rnd is not None and rnd > MAX_REVIEWS, 'responses': _responses(state, event)}


def _responses(state, event):
    """Answers for this review's receipt only: event order, one per gap, the newest kept, then by gap number."""
    receipt = event.get('receipt') if isinstance(event, dict) else None
    merged = {}
    for payload in state.get('gap_answers') or ():
        if not isinstance(payload, dict) or payload.get('receipt') != receipt: continue
        for item in payload.get('responses') or ():
            if isinstance(item, dict) and 'gap' in item:
                gap = item['gap']
                merged[gap] = {'gap': gap, 'action': item.get('action'), 'reason': item.get('reason')}
    return [merged[gap] for gap in sorted(merged)]


def respond(ledger, name, responses, author):
    """Record the lead's answers to the gaps of the latest revision's latest usable review. Every check runs before
    the write; a bad answer raises LedgerError and records nothing. Returns plan show."""
    from . import plan as plans
    with ledger.transaction() as conn:
        state = plans.anchor_events(ledger, conn, name)
    revision, advice = _reviewed(state, name)
    out = _checked(responses, advice.get('gaps'))
    receipt = advice.get('receipt')
    with ledger.transaction(write=True) as conn:
        current = plans.anchor_events(ledger, conn, name)
        now = (current.get('advice') or {}).get(current.get('latest'))
        if current.get('latest') != revision or not isinstance(now, dict) or now.get('receipt') != receipt:
            raise LedgerError(f'Plan {name} changed while the gaps were being answered; read the review and answer it again.')
        plans.emit(ledger, conn, current['task_id'], 'plan.gaps_answered',
                   {'plan': current['name'], 'revision': revision, 'sha': now.get('sha'), 'receipt': receipt, 'responses': out, 'by': author})
    return plans._show(ledger, name)


def _reviewed(state, name):
    """The latest revision's latest review, when it is usable and names at least one gap."""
    revision = state.get('latest')
    advice = (state.get('advice') or {}).get(revision)
    gaps = advice.get('gaps') if isinstance(advice, dict) else None
    if not isinstance(advice, dict) or advice.get('usable') is not True or not isinstance(gaps, list) or not gaps:
        raise LedgerError(f'Plan {name} revision {revision} has no usable review with gaps to answer.')
    return revision, advice


def _checked(responses, gaps):
    """The answers, normalized, or LedgerError. A bool is not a gap number."""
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
        out.append({'gap': gap, 'action': action, 'reason': reason.strip()})
    return out
