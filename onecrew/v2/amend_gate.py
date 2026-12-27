"""BAMTHAT: record or owner approval? classify() compares a revision with the owner's last approved contract. Pure.

An allow-list; every other difference needs the owner:
  cau-soat   a review question reworded (same id, order, keys; still "fail if")
  luot-soat  1-2 more review repair rounds, an added criterion, one review milestone appended (never a change in `stop`)
  su-viec    an appended risk, a renamed review milestone (not a decision: R7)
  them-vai   VAICODINH46: a role added to `assignment` no wider than ONE approved role (engine, mode, tools, skill), on models approved for that engine, when a model
             of ANOTHER vendor than the lead and than every model of the new role read the evidence and agreed (`review`); never without that review
  doi-model  VAICODINH46: the `model` or `fallback_models` of an approved role changed to models approved for its engine, the same way
Everything else in `assignment` (an approved role's tools, prompt, description, engine or mode; a removed role; the lead; the budget; the model list) needs
the owner, and so does the third machine record of a plan, a missing review, a "no", or a reviewer of the vendor of the lead or of the role."""
from . import contract as contracts
from . import providers

KINDS = ('cau-soat', 'luot-soat', 'su-viec', 'them-vai', 'doi-model')
MAX_EXTRA_REPAIRS = 2
MAX_AUTO = 2          # machine records of a role change per plan; the third asks the owner (a loop of added roles stops here)
ROLE_CHECKS = ('mode', 'tools', 'models', 'budget', 'evidence')      # the fixed list the reviewing model answers, each true or false
# top-level fields that are never a record
FIELD_CATEGORY = {
    'authority': 'quyen', 'owner_gate': 'quyen', 'review_policy': 'quyen', 'standing': 'quyen', 'auto': 'quyen',
    'non_goals': 'pham-vi', 'items': 'pham-vi', 'output': 'pham-vi', 'understanding': 'pham-vi', 'preconditions': 'pham-vi', 'origin': 'pham-vi',
    'budget': 'chi-phi', 'attention': 'chi-phi',
    'options': 'phuong-an', 'title': 'phuong-an', 'size': 'phuong-an', 'decisions': 'phuong-an'}
_MISSING = object()


class _Result:
    def __init__(self):
        self.kinds, self.reasons, self.roles = set(), [], {}

    def need(self, category, path, why):
        self.reasons.append({'category': category, 'path': path, 'why': why})

    def done(self):
        value = {'gate': 'approve' if self.reasons else 'record', 'kinds': [k for k in KINDS if k in self.kinds], 'reasons': self.reasons}
        if self.roles and not self.reasons: value['roles'] = self.roles
        return value


def classify(before, after, review=None, used=0):
    """Both as contracts.validate returns them. `review`: what the reviewing model said of THIS amendment ({verdict 'ok'|'no', provider, model, reason, evidence,
    checks}), or None; `used`: how many role changes the machine recorded in this plan already. `before` is the owner's approved contract, never an earlier amendment."""
    out = _Result()
    _milestones(out, before, after)
    for field in sorted(set(before) | set(after)):
        old, new = before.get(field, _MISSING), after.get(field, _MISSING)
        if field == 'milestones' or old == new: continue
        if field == 'presentation': _presentation(out, old, new)
        elif field == 'stop': _stop(out, before, after)
        elif field == 'scope': _scope(out, old, new)
        elif field == 'assignment': _assignment(out, old, new, review, used, after)
        elif field in FIELD_CATEGORY: out.need(FIELD_CATEGORY[field], field, f'{field} changed')
        else: out.need('phuong-an', field, f'{field}: a field this classifier does not know changed')
    return out.done()


def mode_of(role):
    tools = role.get('tools')
    return 'write' if tools is None or {'Edit', 'Write'} & set(tools) else 'read'


def _models(role):
    return [role.get('model'), *(role.get('fallback_models') or [])]


def _within(role, base):
    """One approved role covers the new one: the tools of two roles are never added up (Edit of one with Bash of another is a right nobody approved)."""
    return (role.get('engine') == base.get('engine') and mode_of(role) == mode_of(base)
            and (base.get('tools') is None or role.get('tools') is not None and set(role['tools']) <= set(base['tools']))
            and ('skill' not in role or (role['skill'], role.get('skill_revision')) == (base.get('skill'), base.get('skill_revision'))))


def _assignment(out, old, new, review, used, whole=None):
    """VAICODINH46: an added role of an approved kind, or a model change inside an approved role, is recorded only when another vendor's model agreed."""
    pair = _objects(out, 'phuong-an', 'assignment', old, new)
    if pair is None: return
    old, new = pair
    if not old or not new: return out.need('phuong-an', 'assignment', 'an assignment block was added or removed')
    start = len(out.reasons)
    for key in sorted((set(old) | set(new)) - {'roles'}):
        if _differs(old, new, key):
            out.need('chi-phi' if key in ('max_usd', 'max_tokens') else 'quyen' if key == 'lead' else 'phuong-an', 'assignment.' + key, f'assignment.{key} changed')
    olds = {r.get('name'): r for r in old.get('roles') or [] if isinstance(r, dict)}
    news = {r.get('name'): r for r in new.get('roles') or [] if isinstance(r, dict)}
    added, changed = [n for n in news if n not in olds], []
    for name, role in olds.items():
        if name not in news: out.need('quyen', f'assignment.roles.{name}', 'an approved role was removed')
        elif news[name] != role:
            other = sorted({k for k in set(role) | set(news[name]) if role.get(k, _MISSING) != news[name].get(k, _MISSING)} - {'model', 'fallback_models'})
            if other: out.need('phuong-an', f'assignment.roles.{name}', 'an approved role changed (' + ', '.join(other) + '): only its model may')
            else: changed.append(name)
    if len(out.reasons) == start and not (added or changed): return out.need('phuong-an', 'assignment', 'assignment changed in a way this gate does not know')
    approved = list(olds.values())
    for name in added + changed:
        role = news[name]
        path, engine = f'assignment.roles.{name}', role.get('engine')
        if name in added and not any(_within(role, base) for base in approved):
            out.need('quyen', path, 'wider than every approved role (engine, mode, tools or skill)')
        listed = {m for r in approved if r.get('engine') == engine for m in _models(r) if m}      # approved per engine
        if engine in (None, 'claude'): listed |= set(old.get('models') or [])                     # the block's list is of claude models
        for model in _models(role):
            if model not in listed: out.need('chi-phi', path, f'the model {model} is not one the owner approved for this engine')
    if used >= MAX_AUTO: out.need('chi-phi', 'assignment', f'the machine recorded {used} role changes of this plan already: the owner decides the next')
    lead = (new.get('lead') or {}).get('model')
    lead_vendor = providers.model_vendor(lead) if lead else 'claude'       # unknown is None and agrees with nobody
    touched = [news[n] for n in added + changed]
    if not isinstance(review, dict): out.need('phuong-an', 'assignment', 'no model of another vendor reviewed this role change')
    elif review.get('problem'): out.need('phuong-an', 'assignment', 'the role review does not count: ' + str(review['problem'])[:200])
    else:
        provider, model = review.get('provider'), review.get('model')
        # pure function, so judged again here: a provider OneCrew does not run, no model id, or a model of another vendor than the provider claims is no review
        known = provider in providers.PROVIDERS and isinstance(model, str) and bool(model.strip())
        theirs = providers.reviewer_vendor(provider, model) if known else None
        if theirs and (providers.model_vendor(model) or theirs) != theirs: theirs = None
        checks = review.get('checks') if isinstance(review.get('checks'), dict) else {}
        if review.get('verdict') != 'ok': out.need('phuong-an', 'assignment', 'the reviewing model does not agree: ' + str(review.get('reason') or 'no reason')[:200])
        if review.get('evidence') is not True: out.need('phuong-an', 'assignment', 'the reviewing model did not read the evidence of the ledger')
        if [c for c in ROLE_CHECKS if checks.get(c) is not True]: out.need('phuong-an', 'assignment', 'the reviewing model did not confirm every check: ' + ', '.join(c for c in ROLE_CHECKS if checks.get(c) is not True))
        if not str(review.get('reason') or '').strip(): out.need('phuong-an', 'assignment', 'the reviewing model gave no reason')
        reviewed = {providers.reviewer_vendor(r.get('engine') or 'claude', m) for r in touched for m in _models(r)}
        if not theirs or not lead_vendor or None in reviewed or theirs == lead_vendor or theirs in reviewed:
            out.need('phuong-an', 'assignment', 'the reviewing model is of the vendor of the lead or of the role it reviews')
    if len(out.reasons) == start:
        from . import goal_gate                  # DUYETMUC47: writer and reviewer of different makers, over every fallback model
        why = goal_gate.mixed(whole) if whole is not None else None
        if why: out.need('phuong-an', 'assignment', why)
    if len(out.reasons) == start:
        if added: out.kinds.add('them-vai')
        if changed: out.kinds.add('doi-model')
        out.roles = {'them-vai': added, 'doi-model': changed}


def _differs(old, new, key):
    """Absent is not null."""
    return old.get(key, _MISSING) != new.get(key, _MISSING)


def _objects(out, category, path, old, new):
    """Both as dicts (absent = empty), else ask the owner and return None."""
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


def _stop(out, before, after):
    if _objects(out, 'chi-phi', 'stop', before.get('stop', _MISSING), after.get('stop', _MISSING)) is None: return
    old, new = contracts.stop_limits(before), contracts.stop_limits(after)      # the defaults filled in; unknown keys are kept
    for key in sorted(set(old) | set(new)):
        if _differs(old, new, key): out.need('chi-phi', 'stop.' + key, f'stop.{key} changed')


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
    old_list, new_list = list(before.get('milestones') or []), list(after.get('milestones') or [])
    old = {m['id']: m for m in old_list}
    new = {m['id']: m for m in new_list}
    if len(old) != len(old_list) or len(new) != len(new_list):
        if old_list != new_list: out.need('phuong-an', 'milestones', 'a milestone id appears twice')
        return
    for mid, m in old.items():
        if mid not in new: out.need('phuong-an', 'milestones.' + mid, 'a milestone was removed')
        else: _milestone(out, mid, m, new[mid])
    order = [m['id'] for m in new_list]
    if [i for i in order if i in old] != [i for i in (m['id'] for m in old_list) if i in new]:
        out.need('phuong-an', 'milestones', 'the milestones were reordered')
    added = [i for i in order if i not in old]
    if added:
        last_old = max((n for n, i in enumerate(order) if i in old), default=-1)
        if len(added) > 1: out.need('chi-phi', 'milestones', 'more than one milestone added')
        for mid in added: _added_milestone(out, before, new[mid], order.index(mid) > last_old)


def _added_milestone(out, before, milestone, is_last):
    """One last review, of approved outputs, by an approved reviewer."""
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
    path = 'milestones.' + mid
    review = _type(old) == 'reviewer' and _type(new) == 'reviewer'
    for key in sorted(set(old) | set(new)):
        before, after = old.get(key, _MISSING), new.get(key, _MISSING)
        if key == 'verifier' or before == after: continue
        if key == 'title' and review: out.kinds.add('su-viec')
        elif key == 'max_repairs':
            more = after - before if isinstance(before, int) and isinstance(after, int) else None
            if review and more is not None and 0 < more <= MAX_EXTRA_REPAIRS and after <= contracts.MAX_REPAIRS_CAP:
                out.kinds.add('luot-soat')
            else:
                out.need('chi-phi', path + '.max_repairs', 'max_repairs changed beyond 2 more review rounds')
        else:
            out.need('phuong-an', path + '.' + key, f'the milestone field {key} changed')
    pair = _objects(out, 'phuong-an', path + '.verifier', old.get('verifier', _MISSING), new.get('verifier', _MISSING))
    if pair is None: return
    old_v, new_v = pair
    for key in sorted((set(old_v) | set(new_v)) - {'config'}):
        if _differs(old_v, new_v, key): out.need('phuong-an', f'{path}.verifier.{key}', f'the verifier {key} changed')
    pair = _objects(out, 'phuong-an', path + '.verifier.config', old_v.get('config', _MISSING), new_v.get('config', _MISSING))
    if pair is None: return
    old_c, new_c = pair
    for key in sorted(set(old_c) | set(new_c)):
        before, after = old_c.get(key, _MISSING), new_c.get(key, _MISSING)
        if before == after: continue
        if key == 'criteria' and review: _criteria(out, path, old_c.get('criteria') or [], new_c.get('criteria') or [])
        elif key == 'max_minutes' or (review and key in ('provider', 'model', 'auth')): out.need('chi-phi', f'{path}.{key}', f'{key} changed')
        else: out.need('phuong-an', f'{path}.{key}', f'the verifier setting {key} changed')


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
