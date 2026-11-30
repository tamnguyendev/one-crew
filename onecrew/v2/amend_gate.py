"""BAMTHAT: is an amendment only a record, or does the owner have to approve it? classify(before, after) compares a revision with the contract
of the owner's last approval and answers {'gate': 'record'|'approve', 'kinds': [...], 'reasons': [{'category', 'path', 'why'}]}.

An allow-list: only the three kinds below are a record; every other difference, a field nobody listed included, needs the owner.
  cau-soat   a review question reworded (same criterion id, same order, same other keys; the new text still says "fail if")
  luot-soat  a review milestone with 1 or 2 more repair rounds than the owner approved (stop.max_repairs_total raised by no more than that),
             a criterion added to a review milestone, one review milestone added after all the approved ones
  su-viec    a risk appended to presentation.risk, a review milestone renamed (an added or changed decision is NOT: owner rule R7)
The reasons name their category: quyen, pham-vi, chi-phi, phuong-an. Pure functions: no ledger, no model. acceptance_diff.classify_contract
(issue #9) is a different question and is not changed."""
from . import contract as contracts

KINDS = ('cau-soat', 'luot-soat', 'su-viec')
MAX_EXTRA_REPAIRS = 2
# the category of a changed top-level contract field that is never a record
FIELD_CATEGORY = {
    'authority': 'quyen', 'owner_gate': 'quyen', 'review_policy': 'quyen', 'standing': 'quyen',
    'non_goals': 'pham-vi', 'items': 'pham-vi', 'output': 'pham-vi', 'understanding': 'pham-vi', 'preconditions': 'pham-vi', 'origin': 'pham-vi',
    'budget': 'chi-phi', 'attention': 'chi-phi',
    'options': 'phuong-an', 'title': 'phuong-an', 'size': 'phuong-an', 'decisions': 'phuong-an'}
_MISSING = object()


class _Result:
    def __init__(self):
        self.kinds, self.reasons = set(), []

    def need(self, category, path, why):
        self.reasons.append({'category': category, 'path': path, 'why': why})

    def done(self):
        return {'gate': 'approve' if self.reasons else 'record', 'kinds': [k for k in KINDS if k in self.kinds], 'reasons': self.reasons}


def classify(before, after):
    """`before` is the contract the owner approved last, `after` the amended one (both as contracts.validate returns them)."""
    out = _Result()
    raised = _milestones(out, before, after)
    for field in sorted(set(before) | set(after)):
        old, new = before.get(field, _MISSING), after.get(field, _MISSING)
        if field == 'milestones' or (old == new and field != 'stop'): continue
        if field == 'presentation': _presentation(out, old, new)
        elif field == 'stop': _stop(out, before, after, raised)
        elif field == 'scope': _scope(out, old, new)
        elif field in FIELD_CATEGORY: out.need(FIELD_CATEGORY[field], field, f'{field} changed')
        else: out.need('phuong-an', field, f'{field}: a field this classifier does not know changed')
    return out.done()


def _differs(old, new, key):
    """A key that is absent is not a key that says null: every comparison goes through _MISSING."""
    return old.get(key, _MISSING) != new.get(key, _MISSING)


def _objects(out, category, path, old, new):
    """Both values as dicts (absent = empty); None, after asking for the owner, when one of them is something else, null included."""
    if any(value is not _MISSING and not isinstance(value, dict) for value in (old, new)):
        if old != new: out.need(category, path, f'{path} changed')
        return None
    return tuple({} if value is _MISSING else value for value in (old, new))


def _presentation(out, old, new):
    pair = _objects(out, 'phuong-an', 'presentation', old, new)
    if pair is None: return
    if not (pair[0] or pair[1]): return out.need('phuong-an', 'presentation', 'presentation changed')     # an empty block added or removed
    old, new = pair
    for key in sorted(set(old) | set(new)):
        if not _differs(old, new, key): continue
        if key == 'risk' and _appended(old.get(key, _MISSING), new.get(key, _MISSING)): out.kinds.add('su-viec')
        else: out.need('phuong-an', 'presentation.' + key, f'presentation.{key} changed' + (' (not only an added risk)' if key == 'risk' else ''))


def _appended(before, after):
    before = [] if before is _MISSING else before
    return isinstance(before, list) and isinstance(after, list) and len(after) > len(before) and after[:len(before)] == before


def _stop(out, before, after, raised):
    if _objects(out, 'chi-phi', 'stop', before.get('stop', _MISSING), after.get('stop', _MISSING)) is None: return
    old, new = contracts.stop_limits(before), contracts.stop_limits(after)      # the defaults filled in; unknown keys are kept
    for key in sorted(set(old) | set(new)):
        if not _differs(old, new, key): continue
        was, now = old.get(key), new.get(key)
        if key == 'max_repairs_total' and isinstance(was, int) and isinstance(now, int) and 0 < now - was <= raised: out.kinds.add('luot-soat')
        else: out.need('chi-phi', 'stop.' + key, f'stop.{key} changed beyond the extra review rounds')


def _scope(out, old, new):
    pair = _objects(out, 'pham-vi', 'scope', old, new)
    if pair is None: return
    old, new = pair
    if _differs(old, new, 'owned'):
        before, after = old.get('owned') or [], new.get('owned') or []
        wider = sorted(set(after) - set(before))
        if wider: out.need('quyen', 'scope.owned', 'owned scope widened: ' + ', '.join(wider))
        else: out.need('pham-vi', 'scope.owned', 'owned scope changed')
    for key in sorted((set(old) | set(new)) - {'owned'}):
        if _differs(old, new, key): out.need('pham-vi', 'scope.' + key, f'scope.{key} changed')


def _type(milestone):
    return (milestone.get('verifier') or {}).get('type')


def _config(milestone):
    return (milestone.get('verifier') or {}).get('config') or {}


def _asks_for_a_fail(question):
    return isinstance(question, str) and 'fail if' in question.lower()


def _milestones(out, before, after):
    """Judge the milestones; returns the number of repair rounds added to existing review milestones (what stop.max_repairs_total may follow)."""
    old_list, new_list = list(before.get('milestones') or []), list(after.get('milestones') or [])
    old = {m['id']: m for m in old_list}
    new = {m['id']: m for m in new_list}
    if len(old) != len(old_list) or len(new) != len(new_list):
        if old_list != new_list: out.need('phuong-an', 'milestones', 'a milestone id appears twice')
        return 0
    raised = 0
    for mid, m in old.items():
        if mid not in new: out.need('phuong-an', 'milestones.' + mid, 'a milestone was removed')
        else: raised += _milestone(out, mid, m, new[mid])
    order = [m['id'] for m in new_list]
    if [i for i in order if i in old] != [i for i in (m['id'] for m in old_list) if i in new]:
        out.need('phuong-an', 'milestones', 'the milestones were reordered')
    added = [i for i in order if i not in old]
    if added:
        last_old = max((n for n, i in enumerate(order) if i in old), default=-1)
        if len(added) > 1: out.need('chi-phi', 'milestones', 'more than one milestone added')
        for mid in added: _added_milestone(out, before, new[mid], order.index(mid) > last_old)
    return raised


def _added_milestone(out, before, milestone, is_last):
    """One more review, after everything the owner approved, over outputs that exist, with a reviewer the owner already approved to pay for."""
    path = 'milestones.' + milestone['id']
    if _type(milestone) != 'reviewer': return out.need('phuong-an', path, 'an added milestone that is not a review')
    problems = []
    if not is_last: problems.append(('phuong-an', 'added before an approved milestone'))
    if set(milestone) - {'id', 'title', 'verifier', 'mode', 'max_repairs', 'covers'}: problems.append(('phuong-an', 'it has an unknown field'))
    if set(milestone.get('verifier') or {}) - {'type', 'config'}: problems.append(('phuong-an', 'its verifier has an unknown key'))
    if None in milestone.values() or None in _config(milestone).values(): problems.append(('phuong-an', 'it has a null value'))
    if set(milestone.get('covers') or []) - set(contracts.output_ids(before.get('output') or [])): problems.append(('pham-vi', 'it covers a new output'))
    if milestone.get('mode', 'once') != 'once': problems.append(('phuong-an', 'its mode is not once'))
    rounds = milestone.get('max_repairs', 1)
    if not isinstance(rounds, int) or rounds > MAX_EXTRA_REPAIRS: problems.append(('chi-phi', 'it allows more than 2 repair rounds'))
    config = _config(milestone)
    if set(config) - {'provider', 'model', 'criteria', 'max_minutes', 'auth'}: problems.append(('phuong-an', 'its config has an unknown key'))
    reviewers = [_config(m) for m in before.get('milestones') or [] if _type(m) == 'reviewer']
    if (config.get('provider'), config.get('model'), config.get('auth')) not in {(c.get('provider'), c.get('model'), c.get('auth')) for c in reviewers}:
        problems.append(('chi-phi', 'its provider, model or auth is not one the owner approved for a review'))      # none approved: none matches
    if reviewers and (config.get('max_minutes') or 0) > max(c.get('max_minutes') or 0 for c in reviewers):
        problems.append(('chi-phi', 'its max_minutes is higher'))
    criteria = config.get('criteria') or []
    if not criteria or len({c.get('id') for c in criteria}) != len(criteria) or len(criteria) > contracts.MAX_CRITERIA:
        problems.append(('phuong-an', 'its criteria are missing, given twice or too many'))
    if not all(_asks_for_a_fail(c.get('question')) and set(c) == {'id', 'question'} for c in criteria):
        problems.append(('phuong-an', 'a criterion without "fail if" or with an unknown key'))
    for category, why in problems: out.need(category, path, 'added review milestone: ' + why)
    if not problems: out.kinds.add('luot-soat')


def _milestone(out, mid, old, new):
    """One milestone present in both; returns the repair rounds added to it when it is a review."""
    path, raised = 'milestones.' + mid, 0
    review = _type(old) == 'reviewer' and _type(new) == 'reviewer'
    for key in sorted(set(old) | set(new)):
        before, after = old.get(key, _MISSING), new.get(key, _MISSING)
        if key == 'verifier' or before == after: continue
        if key == 'title' and review: out.kinds.add('su-viec')
        elif key == 'max_repairs':
            more = after - before if isinstance(before, int) and isinstance(after, int) else None
            if review and more is not None and 0 < more <= MAX_EXTRA_REPAIRS and after <= contracts.MAX_REPAIRS_CAP:
                out.kinds.add('luot-soat'); raised = more
            else:
                out.need('chi-phi', path + '.max_repairs', 'max_repairs changed beyond 2 more review rounds')
        else:
            out.need('phuong-an', path + '.' + key, f'the milestone field {key} changed')
    pair = _objects(out, 'phuong-an', path + '.verifier', old.get('verifier', _MISSING), new.get('verifier', _MISSING))
    if pair is None: return raised
    old_v, new_v = pair
    for key in sorted((set(old_v) | set(new_v)) - {'config'}):
        if _differs(old_v, new_v, key): out.need('phuong-an', f'{path}.verifier.{key}', f'the verifier {key} changed')
    pair = _objects(out, 'phuong-an', path + '.verifier.config', old_v.get('config', _MISSING), new_v.get('config', _MISSING))
    if pair is None: return raised
    old_c, new_c = pair
    for key in sorted(set(old_c) | set(new_c)):
        before, after = old_c.get(key, _MISSING), new_c.get(key, _MISSING)
        if before == after: continue
        if key == 'criteria' and review: _criteria(out, path, old_c.get('criteria') or [], new_c.get('criteria') or [])
        elif key == 'max_minutes' or (review and key in ('provider', 'model', 'auth')): out.need('chi-phi', f'{path}.{key}', f'{key} changed')
        else: out.need('phuong-an', f'{path}.{key}', f'the verifier setting {key} changed')
    return raised


def _criteria(out, path, old_list, new_list):
    path += '.criteria'
    old = {c.get('id'): c for c in old_list}
    new = {c.get('id'): c for c in new_list}
    if len(old) != len(old_list) or len(new) != len(new_list): return out.need('phuong-an', path, 'a criterion id appears twice')
    if [i for i in old if i in new] != [i for i in new if i in old]: out.need('phuong-an', path, 'the criteria were reordered')
    for cid, c in old.items():
        if cid not in new:
            out.need('phuong-an', f'{path}.{cid}', 'a criterion was removed'); continue
        if c == new[cid]: continue
        if {k: v for k, v in c.items() if k != 'question'} != {k: v for k, v in new[cid].items() if k != 'question'}:
            out.need('phuong-an', f'{path}.{cid}', 'a criterion setting changed')
        elif not _asks_for_a_fail(new[cid].get('question')):
            out.need('phuong-an', f'{path}.{cid}', 'the new question has no "fail if"')
        else:
            out.kinds.add('cau-soat')
    for cid in (i for i in new if i not in old):
        if _asks_for_a_fail(new[cid].get('question')) and set(new[cid]) == {'id', 'question'}: out.kinds.add('luot-soat')
        else: out.need('phuong-an', f'{path}.{cid}', 'an added criterion without "fail if" or with an unknown key')
