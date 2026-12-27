"""DUYETMUC47: may a revision run on without asking the owner? Pure: no ledger, no file, no model call.

Owner's rule (25/12): a change that does not change the purpose runs on by itself; one that touches the goal is asked again.
  owner     always asked, found by the machine alone: the words of restated_goal or of the owner's quote; a result or item reworded, replaced or removed, a decision or criterion removed
            (or an item no longer 'must'); what the owner must do or sees when trying; rights, approval or security; more money, calls or attention;
            a check removed or loosened in a way the machine can see (a named test, module or group no longer run); writer and reviewer no longer shown to differ. Anything not recognised is here too.
  judge     recorded when the lead answered every point and an advisor of another vendor than the lead and the writers confirms, on this very
            revision, that the goal is unchanged, nothing passes now that the APPROVED words caught, and no approved choice is turned round:
            a title, wording, a reworded or added question or decision, an added item or result, a risk, a changed base or check file, more time or
            retries
            inside twice what was approved. No agreement within the rounds: the owner chooses between the new revision and the approved one.
  incident  no advisor: the machine's own receipt says the reviewer's provider refused for quota, and only that reviewer is swapped for a model
            the owner already approved.
  auto      as before this change: less money or time, more review rounds (at most 2), a renamed review, a turn of an approved number.
The owner is asked by rule, no advisor involved, for another target or folder to run in, a new result, the option he picked rewritten, and new data
read from outside the project, but for a new version of a pinned file shown to the advisor (goal_exchange). The advisor answers three direct
questions; no or nothing is the owner's at once.
`before` is ALWAYS the owner's approved contract, never an earlier record, so small steps add up to what they really are."""
import re

from . import providers
from .amend_gate import _models
from . import contract as contracts

GATES = ('record-minor', 'record-same-goal')       # contracts that let the machine record at all; 'approve-all' never
DIRECT = {'data_same': 'are the data sources, whether real or private data is used, and where data goes all unchanged?',
          'policy_not_loosened': 'is every policy, right and prohibition at least as strict as before?',
          'owner_view_same': 'is what the owner sees or does unchanged?'}
CHECKS = ('goal_same', 'deliverable_same', 'no_new_right', 'no_outbound_or_secret', 'proof_still_enough', 'nothing_weaker', 'no_choice_reversed', *DIRECT)
MAX_ADVISOR_TURNS = 3       # one first reading and two reconsiderations; a fourth only spends credit
MAX_RECORDS = 5             # records an advisor confirmed since the owner's last approval
TIME_FACTOR = 2             # a time limit grows at most to this multiple of what the owner approved
MAX_MORE_REPAIRS = 2        # per milestone; stop.max_repairs_total still binds the whole plan, records included
OWNER_FIELDS = ('origin', 'owner_gate', 'standing', 'auto', 'review_policy', 'release', 'models', 'profile_version', 'schema_version',
                'size', 'solution_ref', 'advisor')       # 'advisor': who judges is never changed by the one being judged
JUDGE_FIELDS = ('execution', 'title', 'options')
_NONE = object()

# files of the same repository whose addition to the scope stays the owner's: hooks, rights, machine settings, keys, the ledger, this gate
GUARDED_DIRS = ('.git', '.claude', '.onecrew', '.github', '.kiro', '.codex', '.vscode', '.husky', '.gitlab', '.circleci')
GUARDED_ENDS = ('.pem', '.pfx', '.p12', '.key', '.sqlite', '.sqlite3', '.db', '.jsonl', '.config', '.jks', '.keystore', '.kdbx', '.ppk', '.p8')
GUARDED_NAMES = {'.mcp.json', 'claude.md', 'claude.local.md', 'agents.md', 'gemini.md', '.cursorrules', '.npmrc', '.pypirc', '.netrc', '.gitattributes',
                 '.gitmodules', '.gitlab-ci.yml', 'jenkinsfile.groovy', 'google-services.json'}
GUARDED_WORDS = {'hook', 'hooks', 'secret', 'secrets', 'credential', 'credentials', 'token', 'tokens', 'key', 'keys', 'password', 'permission',
                 'permissions', 'settings', 'config', 'env', 'install', 'ledger', 'auth', 'authority', 'ownership', 'owner', 'gate', 'appsettings'}
GUARDED_ACTORS = {'service', 'provider', 'handler', 'store', 'manager', 'controller', 'middleware', 'filter', 'validator', 'hasher',
                  'generator', 'client'}                                     # authService, TokenValidator: the thing that handles it
GUARDED_ONECREW = {'plan', 'plan_cli', 'plan_rounds', 'step0', 'contract', 'verdict', 'engine_role', 'boundary', 'auto_block', 'compat', 'standing'}


def is_test(path):
    parts = path.replace('\\', '/').casefold().split('/')
    return 'tests' in parts[:-1] or parts[-1].startswith('test_') or parts[-1] == 'conftest.py'


def guarded(path):
    """True: only the owner may add this to the scope. Anything that is not one plain file inside the repository is guarded."""
    if not isinstance(path, str) or path != path.rstrip(' .'): return True      # Windows drops them: another name than the one written
    p = path.replace('\\', '/').casefold()
    parts = p.split('/')
    name = parts[-1]
    if p.startswith('/') or ':' in p or any(c in p for c in '*?[') or any(x in ('', '.', '..') for x in parts) or '.' not in name: return True
    if any(x in GUARDED_DIRS for x in parts) or name in GUARDED_NAMES or name.endswith(GUARDED_ENDS) or name.startswith('.env'): return True
    if is_test(p): return False
    stem = name.rsplit('.', 1)[0]
    if parts[0] == 'onecrew' and stem in GUARDED_ONECREW: return True
    written = path.replace('\\', '/').rsplit('/', 1)[-1].rsplit('.', 1)[0]      # authService, TokenProvider, APIKey: words inside a name
    spaced = re.sub(r'(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])', '_', written)
    if GUARDED_WORDS & set(re.split(r'[_.\-]+', stem)): return True
    camel = [w for w in re.split(r'[_.\- ]+', spaced.casefold()) if w]      # KeyResponse is data about a key; APIKey and KeyStore are the key
    return bool(camel) and (camel[-1] in GUARDED_WORDS or bool(GUARDED_WORDS & set(camel)) and bool(GUARDED_ACTORS & set(camel)))


class _Triage:
    def __init__(self):
        self.owner, self.judge, self.auto, self.checks = [], [], [], []      # checks: what proves the goal and was touched


def _keys(a, b):
    return sorted(set(a) | set(b))


def _dicts(*values):
    out = tuple({} if v is _NONE or v is None else v for v in values)
    return out if all(isinstance(v, dict) for v in out) else None


def _number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _not_raised(old, new):
    """True when `new` asks for no more than `old`, key by key; anything that is not a lowered number is False."""
    if old == new: return True
    if _number(old) and _number(new): return new <= old
    if isinstance(old, dict) and isinstance(new, dict) and set(old) == set(new): return all(_not_raised(old[k], new[k]) for k in old)
    return False


def _narrowed(old, new):
    """Rights: True -> False, or a list that lost entries."""
    if old == new: return True
    if old is True and new is False: return True
    if isinstance(old, list) and isinstance(new, list): return all(v in old for v in new)
    if isinstance(old, dict) and isinstance(new, dict) and set(new) == set(old):      # a key left out may mean its default: not 'less'
        return all(_narrowed(old[k], new[k]) for k in new)
    return False


def _appended(old, new):
    old = [] if old is _NONE else old
    return isinstance(old, list) and isinstance(new, list) and len(new) > len(old) and new[:len(old)] == old


def providers_of(contract):
    """The outside vendors a contract already sends the code to."""
    found = {((m.get('verifier') or {}).get('config') or {}).get('provider') for m in contract.get('milestones') or []}
    found |= {r.get('engine') for r in (contract.get('assignment') or {}).get('roles') or []}
    return found - {None, 'claude'}


def maker(engine, model):
    """Who makes the model, or None. A claude role with no model of its own runs the session's Claude model; any other tool without one is unknown."""
    if not model: return 'claude' if engine in (None, 'claude') else None
    return providers.model_vendor(model)


def _reviews(role):
    """A read role of another tool, or one whose name or description says it reviews."""
    return _mode(role) == 'read' and (role.get('engine') not in (None, 'claude') or _says_review(role))


def _says_review(role):
    words = f'{role.get("name") or ""} {role.get("description") or ""}'.casefold()
    return bool(re.search(r'review|so[aá]t', words))


def _reading(role):
    """It reviews: a read review role, or a role with no tool list whose name says so. writers() counts neither as a writer."""
    return _reviews(role) or role.get('tools') is None and _says_review(role)


def writers(contract):
    """The makers of the models that write (None: unknown)."""
    block = contract.get('assignment') or {}
    edits = lambda r: {'Edit', 'Write'} & set(r.get('tools') or ()) or (r.get('tools') is None and not _says_review(r))
    found = {maker(r.get('engine'), m) for r in block.get('roles') or [] if edits(r) for m in (_models(r) or [None])}
    lead = block.get('lead') or {}
    run = contract.get('execution') or {}                             # they lead or write too
    others = [lead.get('helper_model'), *((run.get(seat) or {}).get('model') for seat in ('lead', 'workers')), *(t.get('lead_model') for t in block.get('tiers') or [])]
    return (found or {maker(None, lead.get('model'))}) | {maker(None, m) for m in others if m}


def _options_kept(old, new):
    ids = lambda block: {o.get('id') for o in (block or {}).get('items') or []} if block is not _NONE else set()
    return new is not _NONE and ids(old) <= ids(new)


def _words(contract):
    """{where: text} of every sentence of a contract whose loosening the machine cannot see."""
    out = {'title': contract.get('title'), 'non_goals': contract.get('non_goals'), 'output': contract.get('output')}
    for d in contract.get('decisions') or []: out[f'decisions.{d.get("id")}'] = d.get('choice')
    for i in contract.get('items') or []: out[f'items.{i.get("id")}'] = i.get('title')
    for o in (contract.get('options') or {}).get('items') or []: out[f'options.{o.get("id")}'] = o.get('summary')
    for key, value in (contract.get('presentation') or {}).items():
        if key in ('request', 'not_doing', 'guard', 'risk'): out['presentation.' + key] = value
    for m in contract.get('milestones') or []:
        out[f'milestones.{m.get("id")}.title'] = m.get('title')
        for c in _config(m).get('criteria') or []: out[f'milestones.{m.get("id")}.{c.get("id")}'] = c.get('question')
        rest = {k: v for k, v in _config(m).items() if k not in ('criteria', 'argv', 'env_inputs')}
        _sentences(out, f'milestones.{m.get("id")}.config', rest)
    for key in ('decisions', 'items', 'options', 'execution', 'release', 'preconditions', 'rehearsal', 'understanding'):
        _sentences(out, key, contract.get(key))
    block = contract.get('assignment') or {}
    _sentences(out, 'assignment.guide', block.get('guide'))
    for role in block.get('roles') or []: _sentences(out, f'assignment.roles.{role.get("name")}', role)
    _sentences(out, 'assignment.tiers', block.get('tiers'))
    return out


def _sentences(out, where, value):
    """Every string under `value`, keyed by its path (a row by its id); only a text with a space is a sentence, ids and names are not."""
    if isinstance(value, str):
        twice = (where.startswith('decisions.') and where.endswith('.choice') or where.startswith('items.') and where.endswith('.title')
                 or where.startswith('options.items.') and where.endswith('.summary'))
        if ' ' in value.strip() and not twice: out[where] = value          # by path: two places may hold the same words
    elif isinstance(value, dict):
        for k, v in value.items(): _sentences(out, f'{where}.{k}', v)
    elif isinstance(value, list):
        for i, v in enumerate(value): _sentences(out, f'{where}.{v.get("id", i) if isinstance(v, dict) else i}', v)


def reworded(approved, contract):
    """[{where, approved, now}]: each approved sentence that now reads otherwise, against the owner's words and never against a later record."""
    old, new = _words(approved), _words(contract)
    return [{'where': k, 'approved': old[k], 'now': new.get(k)} for k in sorted(old) if old[k] is not None and old[k] != new.get(k)]


def mixed(contract):
    """Writer and reviewer must be of different makers, over every model and fallback model of each side. -> None, or why that is not shown."""
    block = contract.get('assignment') or {}
    roles = block.get('roles') or []
    of = lambda role: [(role.get('name'), maker(role.get('engine'), m)) for m in (_models(role) or [None])]
    both_sides = {r.get('name') for r in roles if _reading(r) and not _reviews(r)}      # a review role with no tool list may write and does review
    writers = [seat for r in roles if _mode(r) == 'write' for seat in of(r)]
    if {name for name, _ in writers} <= both_sides: writers.append((None, maker(None, (block.get('lead') or {}).get('model'))))      # the lead writes
    reviewers = [seat for r in roles if _reading(r) for seat in of(r)]
    reviewers += [(('check', m.get('id')), maker(_config(m).get('provider'), _config(m).get('model')))
                  for m in contract.get('milestones') or [] if _type(m) == 'reviewer']
    if None in [v for _, v in writers + reviewers]: return 'the maker of a writer or reviewer model is unknown'
    if not reviewers: return None
    both = sorted({v for a, v in writers for b, w in reviewers if v == w and a != b and not (a in both_sides and b in both_sides)})
    return 'writer and reviewer are of the same maker: ' + ', '.join(both) if both else None


def _who_runs_changed(before, after):
    """A role, its tool, its models, or the model of a reviewer check is not what the owner approved."""
    def seats(contract):
        roles = (contract.get('assignment') or {}).get('roles') or []
        return ([(r.get('name'), _mode(r), r.get('engine'), r.get('model'), r.get('fallback_models')) for r in roles],
                [(m.get('id'), _config(m).get('provider'), _config(m).get('model')) for m in contract.get('milestones') or [] if _type(m) == 'reviewer'])
    return seats(before) != seats(after)


def _dearer(approved, model):
    """True unless `model` is one the owner approved there, or is shown to be of no higher tier than one that is. No model named is not known."""
    if model in approved: return False
    known = [rank(m) for m in approved if rank(m) is not None]
    return rank(model) is None or not known or rank(model) > max(known)


def _costs(t, before, after):
    """More money without one of the money fields moving: over twice the parallel sessions or cost factor, a lead of a higher tier than theirs, a
    writer or helper above every tier approved for leading or writing, a larger tier cap, a new review paid by another credential."""
    a, b = (c.get('assignment') or {} for c in (before, after))
    x, y = (c.get('execution') or {} for c in (before, after))
    lead = (a.get('lead') or {}).get('model')
    at = lambda block, seat, key, other: (block.get(seat) or {}).get(key, other)
    top = [lead, at(x, 'lead', 'model', None), at(x, 'workers', 'model', None)]      # the tiers the owner approved for leading or writing
    top += [m for r in a.get('roles') or [] if _mode(r) == 'write' and not _reading(r) for m in _models(r)]      # only a writer's model raises it
    top = [m for m in top if m]
    for seat, key in (('workers', 'count'), ('limits', 'max_parallel'), ('limits', 'cost_multiple')):
        old, new = at(x, seat, key, 1), at(y, seat, key, 1)
        if old != new and not (_number(old) and _number(new) and new <= old * 2): t.owner.append(f'execution.{seat}.{key} (more than twice)')
    for seat in ('lead', 'workers'):
        old, new = at(x, seat, 'model', lead), at(y, seat, 'model', None)
        if seat in y and old != new and _dearer([old] if seat == 'lead' else [old, *top], new):
            t.owner.append(f'execution.{seat}.model (a dearer or unknown model)')
    for key in ('model', 'helper_model'):
        old, new = ((c.get('lead') or {}).get(key) for c in (a, b))
        if old != new and _dearer([old] if key == 'model' else [old, *top], new): t.owner.append(f'assignment.lead.{key} (a dearer or unknown model)')
    tiers = {r.get('id'): r for r in a.get('tiers') or []}
    if any('max_usd' in r and i not in {x.get('id') for x in b.get('tiers') or []} for i, r in tiers.items()):
        t.owner.append('assignment.tiers (a capped tier removed)')                     # removed, or renamed to take a higher cap
    for row in b.get('tiers') or []:
        was = tiers.get(row.get('id')) or {}
        if 'lead_model' in row and _dearer([was.get('lead_model', lead)], row['lead_model']): t.owner.append('assignment.tiers (a dearer lead model)')
        if 'max_usd' in was and not (_number(row.get('max_usd')) and row['max_usd'] <= was['max_usd']): t.owner.append('assignment.tiers (a higher cap)')
    roles = {r.get('name'): r for r in a.get('roles') or []}
    for role in b.get('roles') or []:
        base = roles.get(role.get('name'))
        if base is None or _reviews(role): continue      # a new role is the owner's already; a reviewing seat is one they approved (reviewer_owner)
        if any(_dearer(_models(base) + top, m) for m in _models(role) if m not in _models(base)) or base.get('model') and not role.get('model'):
            t.owner.append(f'assignment.roles.{role.get("name")} (a dearer or unknown model)')
    paid = {'subscription'} | {_config(m).get('auth') for m in before.get('milestones') or [] if _type(m) == 'reviewer' and _config(m).get('auth')}
    ids = {m.get('id') for m in before.get('milestones') or []}
    for m in after.get('milestones') or []:
        if m.get('id') not in ids and _config(m).get('auth') and _config(m)['auth'] not in paid: t.owner.append(f'milestones.{m.get("id")}.auth')


def _places(contract):
    """(program, folder) of every command the owner approved: a command check or a command precondition."""
    found = [_config(m) for m in contract.get('milestones') or [] if _type(m) == 'command']
    found += [p['args'] for p in contract.get('preconditions') or [] if (p.get('args') or {}).get('argv')]
    return [((c.get('argv') or [])[:1], c.get('cwd') or '.') for c in found]


def _elsewhere(t, before, after):
    """A new check or command precondition that runs a program or in a folder no approved command has, or an approved command precondition whose
    program or folder moves: the owner's, as for an approved check. So is a command newly granted to an adapter check (authority.commands)."""
    granted = lambda ms: {tuple(c) for m in ms for c in (_config(m).get('authority') or {}).get('commands') or []}
    had = granted(before.get('milestones') or [])
    for m in after.get('milestones') or []:
        if granted([m]) - had: t.owner.append(f'milestones.{m.get("id")}.authority.commands (a program you did not approve)')
    commands = [p for p in before.get('preconditions') or [] if str(p.get('check')).startswith('command')]
    places = _places(dict(before, preconditions=commands))      # a program approved only to print its version is not one approved to run a check
    new = {m.get('id') for m in after.get('milestones') or []} - {m.get('id') for m in before.get('milestones') or []}
    for m in after.get('milestones') or []:
        if m.get('id') in new and _type(m) == 'command' and _places({'milestones': [m]})[0] not in places:
            t.owner.append(f'milestones.{m.get("id")} (a program or folder you did not approve)')
    was = before.get('preconditions') or []
    own = {p.get('id'): p for p in was if (p.get('args') or {}).get('argv')}
    for p in after.get('preconditions') or []:
        if p in was or not (p.get('args') or {}).get('argv'): continue
        mine = own.get(p.get('id'))
        allowed = _places({'preconditions': [mine]}) if mine else places
        if mine and mine.get('check') == 'sdk_version' and (p.get('check') != 'sdk_version' or p['args']['argv'] != mine['args']['argv']): allowed = [x for x in allowed if x in places]      # version only until now
        if _places({'preconditions': [p]})[0] not in allowed:
            t.owner.append(f'preconditions.{p.get("id")} (a program or folder you did not approve)')


def triage(before, after, known_providers=()):
    t = _Triage()
    for field in _keys(before, after):
        old, new = before.get(field, _NONE), after.get(field, _NONE)
        if old == new: continue
        if field in OWNER_FIELDS: t.owner.append(field)
        elif field == 'options' and not _options_kept(old, new): t.owner.append('options (a choice removed)')
        elif field in JUDGE_FIELDS: t.judge.append(field)
        elif field == 'release': _release(t, old, new)
        elif field == 'non_goals':             # one more "not doing" is judged; no rule tells a rewording from a narrowing: the owner's
            was = [] if old is _NONE else old
            (t.judge if isinstance(new, list) and isinstance(was, list) and all(v in new for v in was) else t.owner).append('non_goals')
        elif field == 'decisions': _decisions(t, old, new)
        elif field == 'stop': _stop(t, old, new)
        elif field in ('preconditions', 'rehearsal'): _prechecks(t, field, old, new)
        elif field == 'budget': _budget(t, old, new)
        elif field == 'attention':
            (t.judge if old is not _NONE and new is not _NONE and _not_raised(old, new) else t.owner).append(field)
        elif field == 'authority': _authority(t, old, new)
        elif field == 'scope': _scope(t, old, new)
        elif field == 'understanding': _understanding(t, old, new)
        elif field == 'items': _items(t, old, new)
        elif field == 'output': t.owner.append('output')          # a result added, reworded or removed is another thing to receive
        elif field == 'presentation': _presentation(t, old, new)
        elif field == 'assignment': _assignment(t, old, new)
        elif field == 'milestones': _milestones(t, old, new, (before.get('budget') or {}).get('time'), (after.get('budget') or {}).get('time'))
        else: t.owner.append(field)
    _costs(t, before, after)
    _elsewhere(t, before, after)
    fresh = providers_of(after) - providers_of(before) - set(known_providers)
    if fresh: t.owner.append('providers.' + ','.join(sorted(fresh)))
    why = mixed(after) if _who_runs_changed(before, after) else None
    if why: t.owner.append('writer-reviewer (' + why + ')')
    t.owner += [p + ' (a reviewer you did not approve for reviewing, or not shown to be as strong)' for p in reviewer_owner(before, after)]
    t.owner += [p + ' (a model of a maker you did not approve for this seat)' for p in vendor_owner(before, after)]
    return t


def _authority(t, old, new):
    if old is _NONE or new is _NONE or not (isinstance(old, dict) and isinstance(new, dict)): return t.owner.append('authority')
    (t.judge if _narrowed(old, new) else t.owner).append('authority')     # fewer rights: still read by the advisor, never recorded unread


def _prechecks(t, field, old, new):
    """A check that runs before the work: one may be added or rewritten (the advisor reads it), none dropped."""
    if field == 'rehearsal' and new is not _NONE and rehearsal_kept(None if old is _NONE else old, new): return _judged(t, field)
    if field == 'preconditions' and isinstance(new, list) and isinstance(old, (list, type(_NONE))):
        kept = {p.get('id') for p in new if isinstance(p, dict)}
        if old is _NONE or all(p.get('id') in kept for p in old): return _judged(t, field)
    t.owner.append(field + ' (removed)')


def _judged(t, path):
    t.judge.append(path)
    t.checks.append(path)


def _release(t, old, new):
    """What is shipped: a work dropped or another version is the owner's."""
    pair = _dicts(old, new)
    if pair is None or not all(pair): return t.owner.append('release')
    old, new = pair
    plans = lambda r: {w.get('plan') for w in r.get('works') or [] if isinstance(w, dict)}
    if plans(old) - plans(new) or old.get('version') != new.get('version'): return t.owner.append('release')
    t.judge.append('release')


def _decisions(t, old, new):
    """A choice may be reworded or added (the advisor says whether one is turned round); none disappears. A decision cannot lose its choice field
    and keep its id: contract._decision requires id, choice, alternative and cost."""
    try:
        kept = {d['id'] for d in new}
        same = len(kept) == len(new) and all(d['id'] in kept for d in ([] if old is _NONE else old))
    except (TypeError, KeyError):
        same = False
    (t.judge if same else t.owner).append('decisions')


def _stop(t, old, new):
    """The stop limits: lower is free; up to twice the approved number is judged (a busy machine eats rounds); more is the owner's."""
    pair = _dicts(old, new)
    if pair is None or not all(pair) or set(pair[0]) != set(pair[1]): return t.owner.append('stop')
    old, new = pair
    moved = [k for k in old if old[k] != new[k]]
    if all(_not_raised(old[k], new[k]) for k in moved): return t.auto.append('stop')
    (t.judge if all(_not_raised(old[k], new[k]) or _longer(old[k], new[k]) for k in moved) else t.owner).append('stop')


def _longer(old, new):
    return _number(old) and _number(new) and old < new <= old * TIME_FACTOR


def _budget(t, old, new):
    pair = _dicts(old, new)
    if pair is None or not all(pair): return t.owner.append('budget')
    old, new = pair
    moved = [k for k in _keys(old, new) if old.get(k, _NONE) != new.get(k, _NONE)]
    if all(k in old and k in new and _not_raised(old[k], new[k]) for k in moved): return t.auto.append('budget')
    if all(k == 'time' and _longer(old.get(k), new.get(k)) or k in old and k in new and _not_raised(old[k], new[k]) for k in moved):
        return t.judge.append('budget.time')
    t.owner.append('budget')                       # money, calls or a time over the cap


def _scope(t, old, new):
    pair = _dicts(old, new)
    if pair is None: return t.owner.append('scope')
    old, new = pair
    for key in _keys(old, new):
        if old.get(key, _NONE) == new.get(key, _NONE): continue
        if key != 'owned' or not new.get(key):                # an empty list is not 'narrower', and 'neutral' is the owner's
            t.owner.append('scope.' + key)
            continue
        was = old.get(key) or []
        added, gone = sorted(set(new[key]) - set(was)), sorted(set(was) - set(new[key]))
        stop = [p for p in added if guarded(p)]
        t.owner += ['scope.owned:' + str(p) for p in stop]
        # An existing test added here stays unwritable: lint.frozen_state lists the test files scope.owned covers and hook_cli.judge_path refuses
        # them, unless the contract already holds authority.edit_tests; granting that is the owner's (_authority).
        if (added and not stop) or gone:
            _judged(t, 'scope.owned') if gone or any(is_test(p) for p in added) else t.judge.append('scope.owned')


def _understanding(t, old, new):
    pair = _dicts(old, new)
    if pair is None: return t.owner.append('understanding')
    old, new = pair
    for key in _keys(old, new):
        if old.get(key, _NONE) != new.get(key, _NONE):
            (t.owner if key in ('restated_goal', 'target') else t.judge).append('understanding.' + key)      # target: what is worked on, and where


def _items(t, old, new):
    """An item is something the owner receives: one may be added; a reworded, replaced or removed one is the owner's, as is one that stops being a
    'must'. The rest of a row (where it is done) is judged."""
    try:
        news = {i['id']: i for i in new}
        same = len(news) == len(new) and all(news[i['id']]['title'] == i['title'] and news[i['id']]['tier'] in (i['tier'], 'must') for i in old)
    except (TypeError, KeyError):
        same = False
    _judged(t, 'items') if same else t.owner.append('items')


def _presentation(t, old, new):
    """What the owner sees and tries is the owner's; the other words about the work are judged."""
    pair = _dicts(old, new)
    if pair is None: return t.owner.append('presentation')
    old, new = pair
    for key in _keys(old, new):
        if old.get(key, _NONE) == new.get(key, _NONE): continue
        # 'request' is what the owner reads as the purpose of the work ("Việc này làm gì"): theirs. A written "not doing" never changes unasked.
        judged = key in ('guard', 'risk') or key == 'not_doing' and not old.get(key)
        (t.judge if judged else t.owner).append('presentation.' + key)


def _mode(role):
    tools = role.get('tools')
    return 'write' if tools is None or {'Edit', 'Write'} & set(tools) else 'read'


JUDGE_ASSIGNMENT = ('guide', 'tiers', 'lead')      # read by the advisor; _costs() holds the money and the models in them


def _assignment(t, old, new):
    pair = _dicts(old, new)
    if pair is None or not all(pair): return t.owner.append('assignment')
    old, new = pair
    for key in _keys(old, new):
        if key == 'roles' or old.get(key, _NONE) == new.get(key, _NONE): continue
        a, b = old.get(key), new.get(key)
        if key in ('max_usd', 'max_tokens'): (t.auto if _number(a) and _number(b) and b <= a else t.owner).append('assignment.' + key)
        elif key in JUDGE_ASSIGNMENT: t.judge.append('assignment.' + key)
        else: t.owner.append('assignment.' + key)      # which models may be used or swapped unasked (models, a table of equals), and any key unknown here
    olds = {r.get('name'): r for r in old.get('roles') or []}
    news = {r.get('name'): r for r in new.get('roles') or []}
    for name, role in news.items():
        base = olds.get(name)
        if base == role: continue
        # The owner's roles stand: only who runs one moves here, its model or its tool (a role review of VAICODINH46 is the other way, plan._amend_gate).
        # A tool change that makes a role start or stop reviewing is another role. Who reviews follows reviewer_owner(), makers follow mixed().
        free = {'model', 'fallback_models'} | ({'engine'} if base and _reviews(base) == _reviews(role) else set())
        same = base is not None and all(base.get(k, _NONE) == role.get(k, _NONE) for k in set(base) | set(role) if k not in free)
        (t.judge if same else t.owner).append(f'assignment.roles.{name}')
    if set(olds) - set(news): t.owner.append('assignment.roles (a role removed)')


def _config(m):
    return (m.get('verifier') or {}).get('config') or {}


def _type(m):
    return (m.get('verifier') or {}).get('type')


def _knob(config, at, old, new):
    """`config.adjust` = [{at: index in argv, or "max_minutes", min, max}], approved by the owner with the contract."""
    for k in config.get('adjust') or []:
        if isinstance(k, dict) and k.get('at') == at and _number(k.get('min')) and _number(k.get('max')):
            if at != 'max_minutes' and not (isinstance(old, str) and old.isdigit() and isinstance(new, str) and new.isdigit()): return False
            return k['min'] <= int(new) <= k['max']
    return False


def _criteria(t, path, old, new):
    """A criterion may be reworded (same id) or added; it is never removed and its other settings never move."""
    try:
        olds, news = {c['id']: c for c in old or []}, {c['id']: c for c in new or []}
        same = len(news) == len(new or []) and all(cid in news and {**c, 'question': 0} == {**news[cid], 'question': 0} for cid, c in olds.items())
    except (TypeError, KeyError):
        same = False
    if not same: t.owner.append(path + ' (a criterion removed or replaced)')
    return same


# What a command check NAMES: the groups, modules and tests it runs. Read from the words of its command line, never from what a lead says.
SELECTORS = ('-k', '-m', '--deselect', '--ignore', '--ignore-glob', '--skip', '--only', '--exclude', '--nhom', '--group', '--groups', '--phan', '--chon',
             '--select', '--filter', '--tests', '--test', '--module')                     # each narrows what runs
PARAMETERS = ('--goc', '--repo', '--ref', '--base', '--head', '--sha', '--out', '--nguon', '--root', '--project', '--py313', '--workers', '--jobs',
              '--limit-minutes', '--timeout')                                            # where, on what and how fast: the advisor reads a change
SCRIPT_ENDS = ('.py', '.ps1', '.psm1', '.sh', '.bash', '.js', '.mjs', '.ts', '.cmd', '.bat', '.rb', '.pl')
DATA_ENDS = ('.json', '.txt', '.lst', '.yaml', '.yml', '.toml', '.ini', '.cfg', '.patch', '.xml', '.csv')
HARMLESS = ('-v', '--verbose', '-q', '--quiet')                                              # how much is printed
PYTHON = re.compile(r'py|python[\d.]*w?')
TEST_NAME = re.compile(r'(?:^|[\\/._-])tests?(?:$|[\\/._-])|::', re.I)


def _named(config):
    """(runner, names, selectors) of one command. A word that is not clearly a parameter, a number, a commit, a data file or an outside path is a
    name. The checker file itself is not (its path and bytes are judged), unless it is a test file of the repository."""
    argv = [str(w) for w in config.get('argv') or []]
    declared = {p.replace('\\', '/').casefold() for p in config.get('env_inputs') or []}
    base = lambda w: w.replace('\\', '/').rsplit('/', 1)[-1]
    start, runner = 1, base(argv[0]).casefold().removesuffix('.exe') if argv else ''
    names, selectors = set(), set()
    for i in range(1, len(argv)):
        if argv[i] == '-m' and i + 1 < len(argv) and PYTHON.fullmatch(runner):      # another program's -m narrows what it runs
            start, runner = i + 2, runner + ' -m ' + argv[i + 1]
            break
        if argv[i].casefold().endswith(SCRIPT_ENDS):
            start = i + 1
            if argv[i].replace('\\', '/').casefold() not in declared and TEST_NAME.search(base(argv[i])): names.add(argv[i].replace('\\', '/'))
            break
    words, i = argv[start:], 0
    while i < len(words):
        word, value = words[i], None
        i += 1
        if word.startswith('-'):
            flag, eq, inline = word.partition('=')
            if flag in SELECTORS or flag in PARAMETERS:
                if eq: value = inline
                elif i < len(words) and not words[i].startswith('-'): value, i = words[i], i + 1
                if flag in SELECTORS: selectors.add((flag, value))
            elif word not in HARMLESS: selectors.add((word, None))     # a flag nobody knows may narrow the run
            continue
        path = word.replace('\\', '/')
        if re.fullmatch(r'\d+(\.\d+)?', word) or re.fullmatch(r'(?=.*\d)[0-9a-fA-F]{7,64}', word) or path.casefold() in declared: continue
        if path.casefold().endswith(DATA_ENDS) or (path[1:3] == ':/' or path.startswith('/')) and not TEST_NAME.search(base(path)): continue
        names.add(path)
    return runner, names, selectors


def dropped_checks(old, new):
    """Paths of the approved command checks that lose a group, a module or a test: a name no machine check runs any more (moved to another command
    check that runs it the same way is not lost; moved to the owner's step, a reviewer or nowhere is), a selector added or changed (it narrows), a
    check removed whose names cannot be followed, or fewer counted groups."""
    checks = lambda ms: {m['id']: _config(m) for m in ms if _type(m) == 'command'}
    before, after = checks(old), checks(new)
    hosts = [_named(c) for c in after.values()]
    lost = []
    for mid, config in before.items():
        runner, names, selectors = _named(config)
        kept = after.get(mid)
        gone = [n for n in names if not any(r == runner and n in found and chosen <= selectors for r, found, chosen in hosts)]
        narrowed = kept is not None and not _named(kept)[2] <= selectors
        unfollowed = kept is None and not names
        fewer = _number(config.get('groups')) and not (kept and _number(kept.get('groups')) and kept['groups'] >= config['groups'])
        if gone or narrowed or unfollowed or fewer: lost.append(f'milestones.{mid}.tests')
    return lost


def _milestones(t, old, new, ceiling, raised):
    """`ceiling`: budget.time the owner approved, `raised`: the one asked for now; all time limits together stay inside TIME_FACTOR times `ceiling`."""
    try:
        olds, news = {m['id']: m for m in old}, {m['id']: m for m in new}
        if len(olds) != len(old) or len(news) != len(new): return t.owner.append('milestones')
    except (TypeError, KeyError):
        return t.owner.append('milestones')
    total = sum(_config(m).get('max_minutes') or 0 for m in new)
    if _number(ceiling) and total > ceiling * TIME_FACTOR: t.owner.append('milestones.max_minutes')
    manual = lambda ms: [m for m in ms if _type(m) == 'owner-manual']
    if manual(old) != manual(new): t.owner.append('milestones.owner-manual')
    if [i for i in olds if i in news] != [i for i in news if i in olds]: t.judge.append('milestones (order)')
    for mid in _keys(olds, news):
        a, b = olds.get(mid), news.get(mid)
        if a == b or (a and _type(a) == 'owner-manual') or (b and _type(b) == 'owner-manual'): continue
        path = 'milestones.' + mid
        if b is None:
            t.owner.append(path + ' (removed)')
            continue
        if a is None:
            _judged(t, path)
            continue
        ca, cb = _config(a), _config(b)
        if _type(a) != _type(b): t.owner.append(path + '.type')
        if ca.get('adjust') != cb.get('adjust'): t.owner.append(path + '.adjust')
        if ca.get('auth') != cb.get('auth'): t.owner.append(path + '.auth')          # how a call is signed in and paid is security
        if ca.get('cwd') != cb.get('cwd'): t.owner.append(path + '.cwd')             # the folder the check runs in
        x, y = ca.get('argv') or [], cb.get('argv') or []
        if x[:1] != y[:1]: t.owner.append(path + '.program')   # another program runs on the owner's machine
        if len(cb.get('env_inputs') or []) < len(ca.get('env_inputs') or []): t.owner.append(path + '.env_inputs (fewer)')
        if set(a.get('covers') or []) - set(b.get('covers') or []): t.owner.append(path + '.covers (fewer)')
        rest = [k for k in _keys(a, b) if k != 'verifier' and a.get(k) != b.get(k)]
        rest += ['config.' + k for k in _keys(ca, cb) if k not in ('argv', 'max_minutes', 'adjust') and ca.get(k) != cb.get(k)]
        if 'config.criteria' in rest and not _criteria(t, path, ca.get('criteria'), cb.get('criteria')): rest.remove('config.criteria')
        if x != y:
            moved = [i for i in range(len(x)) if i < len(y) and x[i] != y[i]]
            if len(x) == len(y) and all(_knob(ca, i, x[i], y[i]) for i in moved): t.auto += [f'{path}.argv[{i}]' for i in moved]
            else: rest.append('config.argv')
        minutes, more = ca.get('max_minutes'), cb.get('max_minutes')
        if minutes != more:
            if (_number(minutes) and _number(more) and more < minutes) or _knob(ca, 'max_minutes', minutes, more): t.auto.append(path + '.max_minutes')
            elif _longer(minutes, more) or (_number(minutes) and _number(more) and _number(ceiling) and total <= ceiling): t.judge.append(path + '.max_minutes')
            else: t.owner.append(path + '.max_minutes')
        if 'max_repairs' in rest:
            before, after = a.get('max_repairs'), b.get('max_repairs')
            rest.remove('max_repairs')
            if not (_number(before) and _number(after)) or after - before > MAX_MORE_REPAIRS: t.owner.append(path + '.max_repairs')
            elif after < before or _type(a) == 'reviewer': t.auto.append(path + '.max_repairs')
            else: t.judge.append(path + '.max_repairs')
        if rest: _judged(t, path)
    if [i for i in olds if i in news] != [i for i in news if i in olds]: t.judge.append('milestones.order')
    t.owner += dropped_checks(old, new)


def _vendor(turn):
    provider, model = turn.get('provider'), turn.get('model')
    if provider not in providers.PROVIDERS or not isinstance(model, str) or not model.strip(): return None
    theirs = providers.model_vendor(model)           # the maker of the model, never the tool: an unknown maker is no second opinion
    return theirs if provider in ('kiro', theirs) else None


def exchange(turns, sha, lead_vendor, must_judge=(), written_by=(), *, allowed):
    """The lead and the advisor, as the ledger holds them in order:
      {'who': 'advisor', 'provider', 'model', 'sha', 'checks': {CHECKS: bool}, 'judged': [paths], 'points': [{'id', 'state': 'open'|'accepted', 'text'}]}
      {'who': 'lead', 'sha', 'answers': [{'id', 'action': 'fixed'|'declined', 'reason'}]}
    -> {'state': 'advisor' (its turn) | 'lead' (answers missing) | 'accepted' | 'owner', 'open': [{'id','advisor','lead'}], 'turns', 'why'}.
    A point stays open until the advisor itself writes 'accepted' for it: an answer closes nothing, and neither does leaving it out.
    `must_judge`: the checks the revision touches; the advisor's last turn must name each one it looked at."""
    points, said, seat, spoken, answered, last = {}, {}, None, 0, set(), None

    def result(state, why=''):
        return {'state': state, 'why': why, 'turns': spoken,
                'open': [{'id': i, 'advisor': p['text'], 'lead': said.get(i, '')} for i, p in points.items() if p['state'] != 'accepted']}

    for turn in turns:
        if turn.get('who') == 'lead':
            for a in turn.get('answers') or []:
                reason = str(a.get('reason') or '').strip()
                if a.get('action') in ('fixed', 'declined') and reason:
                    answered.add(a.get('id'))
                    said[a.get('id')] = reason[:300]
            continue
        if turn.get('who') != 'advisor': return result('owner', 'a turn of nobody known')
        if seat is None:
            seat = (turn.get('provider'), turn.get('model'))
            if _vendor(turn) is None or _vendor(turn) == lead_vendor or _vendor(turn) in written_by or allowed and not allowed(*seat):
                return result('owner', 'the advisor is not an allowed one of another vendor than the lead and the writers')
        elif seat != (turn.get('provider'), turn.get('model')):
            # 'after_failure' is written by the machine only, when the earlier advisor could not be called (the lead writes answers, never a turn)
            if turn.get('after_failure') is not True: return result('owner', 'the advisor was swapped during the exchange')
            seat = (turn.get('provider'), turn.get('model'))
            if _vendor(turn) is None or _vendor(turn) == lead_vendor or _vendor(turn) in written_by or allowed and not allowed(*seat):
                return result('owner', 'the advisor is not an allowed one of another vendor than the lead and the writers')
        if [i for i, p in points.items() if p['state'] != 'accepted' and i not in answered]:
            return result('owner', 'the advisor was asked again before every open point had an answer')
        spoken += 1
        if spoken > MAX_ADVISOR_TURNS: return result('owner', 'the rounds are used up')
        for p in turn.get('points') or []:
            if not isinstance(p, dict) or p.get('id') is None or p.get('state') not in ('open', 'accepted'): return result('owner', 'an unreadable point')
            points[p['id']] = {'state': p['state'], 'text': str(p.get('text') or points.get(p['id'], {}).get('text') or '')[:300]}
            if p['state'] == 'open': answered.discard(p['id'])
        last = turn
        given, reasons = (turn.get(k) if isinstance(turn.get(k), dict) else {} for k in ('checks', 'reasons'))
        missed = [c + (f' ({reasons[c]})' if reasons.get(c) else '') for c in DIRECT if given.get(c) is not True]
        if missed: return result('owner', 'the advisor does not confirm ' + '; '.join(missed))       # at once: no round to talk it round
    if last is None: return result('advisor', 'not asked yet')
    checks = last.get('checks') if isinstance(last.get('checks'), dict) else {}
    if checks.get('goal_same') is False or checks.get('deliverable_same') is False: return result('owner', 'the advisor says the goal or the deliverable changed')
    open_ids = [i for i, p in points.items() if p['state'] != 'accepted']
    unseen = set(must_judge) - set(last.get('judged') or ())
    if last.get('sha') == sha and not open_ids and not unseen and all(checks.get(c) is True for c in CHECKS): return result('accepted')
    if spoken >= MAX_ADVISOR_TURNS: return result('owner', 'no agreement within the rounds')
    if [i for i in open_ids if i not in answered]: return result('lead', 'open points without an answer')
    if last.get('sha') != sha or open_ids: return result('advisor', 'the advisor has not seen this revision or the answers')
    if unseen: return result('advisor', 'not every touched check was judged: ' + ', '.join(sorted(unseen)))
    return result('owner', 'a check is not confirmed and there is no point to discuss')


SWAP = {'provider', 'model'}             # never 'auth': how the call is paid and signed in is the owner's or the advisor's
ROLE_SWAP = {'engine', 'model', 'fallback_models'}


def _differs(a, b):
    return {k for k in set(a) | set(b) if a.get(k, _NONE) != b.get(k, _NONE)}


def rehearsal_kept(old, new):
    """True: every rehearsal step, rehearsed milestone and scenario of `old` is still in `new`, each with its evidence, tests and data groups."""
    def held(block):
        rows = lambda key: (block or {}).get(key) or []
        found = {('step', r.get('id')) for r in rows('steps')}
        for key, at, lists in (('rehearses', 'milestone', ('evidence',)), ('scenarios', 'step', ('tests', 'data_groups'))):
            for r in rows(key):
                found |= {(key, r.get(at))} | {(key, r.get(at), name, re.sub(r'\.r\d+(?=\.)', '', str(v)))          # a new version of a checker file
                                              for name in lists for v in r.get(name) or []}                          # is not another test
        return found
    return held(old) <= held(new)


def approved_seats(contract):
    """(provider, model) pairs the owner approved for REVIEWING: a review check's, or a reviewing role's with its fallbacks. A seat approved only for
    writing is not one (roles do not change), and a model known only under one tool is not approved under another."""
    found = {(_config(m).get('provider'), _config(m).get('model')) for m in contract.get('milestones') or [] if _type(m) == 'reviewer'}
    for role in (contract.get('assignment') or {}).get('roles') or []:
        if _reviews(role): found |= {(role.get('engine'), m) for m in _models(role)}
    return {(p, m) for p, m in found if m and providers.model_vendor(m)}


# How strong a model is, by the tier its own maker names. An id that names no tier here cannot be ranked, and an unranked swap is the owner's.
TIERS = {'claude': {'haiku': 1, 'sonnet': 2, 'opus': 3, 'fable': 4}, 'codex': {'nano': 1, 'mini': 1, 'luna': 1, 'terra': 2, 'sol': 3}}


def rank(model):
    """1 (smallest) to 4, or None."""
    if not model: return None
    words = TIERS.get(providers.model_vendor(model), {})
    return next((words[w] for w in re.split(r'[-.]', str(model).casefold()) if w in words), None)


def _weaker(old, new):
    """True unless `new` is the same model or is shown to be at least as strong."""
    return old != new and (rank(old) is None or rank(new) is None or rank(new) < rank(old))


def reviewer_owner(before, after):
    """Paths where the one who reviews moves to a seat the owner did not approve for reviewing, or to a model not shown to be as strong. A writer's
    model is not here: the advisor reads that."""
    seats = {(p or 'claude', m) for p, m in approved_seats(before)}
    out = []
    old = {m.get('id'): m for m in before.get('milestones') or [] if _type(m) == 'reviewer'}
    for m in after.get('milestones') or []:
        if _type(m) != 'reviewer': continue
        was = _config(old[m.get('id')]) if m.get('id') in old else None
        now = _config(m)
        if was is not None and (was.get('provider'), was.get('model')) == (now.get('provider'), now.get('model')): continue
        if (now.get('provider') or 'claude', now.get('model')) not in seats or was is not None and _weaker(was.get('model'), now.get('model')):
            out.append(f'milestones.{m.get("id")}')
    roles = {r.get('name'): r for r in (before.get('assignment') or {}).get('roles') or []}
    for role in (after.get('assignment') or {}).get('roles') or []:
        base = roles.get(role.get('name'))
        if not _reading(role) or base == role: continue
        engine = role.get('engine') or 'claude'
        kept = set(_models(base)) if base and _reading(base) and (base.get('engine') or 'claude') == engine else set()      # a writer's seat is not kept
        moved = [m for m in _models(role) if m and m not in kept]
        if base and role.get('model') != base.get('model'): moved.append(role.get('model'))
        if any((engine, m) not in seats or base and _weaker(base.get('model'), m) for m in moved):
            out.append(f'assignment.roles.{role.get("name")}')
    return out


def vendor_owner(before, after):
    """Paths where a writing or leading seat moves to a maker the owner did not approve for it: the project's code goes to another company, also
    through an approved tool. A maker in the owner-approved table of models of the same level (assignment.equivalent_models) counts as approved.
    A reviewing seat is reviewer_owner()'s."""
    a, b = (c.get('assignment') or {} for c in (before, after))
    table = {providers.model_vendor(m) for group in a.get('equivalent_models') or [] for m in group}

    def leading(c):
        block, run = c.get('assignment') or {}, c.get('execution') or {}
        named = [(block.get('lead') or {}).get(k) for k in ('model', 'helper_model')] + [t.get('lead_model') for t in block.get('tiers') or []]
        named += [(run.get(seat) or {}).get('model') for seat in ('lead', 'workers')]
        return {providers.model_vendor(m) for m in named if m}

    made = lambda role: {maker(role.get('engine'), m) for m in _models(role) or [None]}
    named = (a.get('lead') or {}).get('model') or ((before.get('execution') or {}).get('lead') or {}).get('model')
    led = leading(before) | (set() if named else {'claude'})        # no lead model named: the Claude session leads
    out = ['assignment.lead'] if leading(after) - led - table else []
    roles = {r.get('name'): r for r in a.get('roles') or []}
    anyone = led.union(*(made(r) for r in roles.values()))          # a new role: any maker the contract already sends the code to
    for role in b.get('roles') or []:
        base = roles.get(role.get('name'))
        if base == role or _reviews(role): continue
        if made(role) - (made(base) if base else anyone) - table: out.append(f'assignment.roles.{role.get("name")}')
    return out


def remedies(before, after, path, incidents):
    """True: `path` only swaps, for an approved model, the reviewer of a check whose LAST verdict, by the machine's own receipt, the provider refused
    for quota (or the model of the role that reads with it). Another provider error is not here: what is sent for review could cause one, and a swap
    would then choose the reviewer. A time-out is not here: the code under test can cause one. `incidents`: {milestone id: kind}, read from the
    ledger by the machine; no contract field and no caller text is one."""
    quota = [mid for mid, kind in incidents.items() if kind == 'quota']
    if path.startswith('milestones.'):
        mid = path[len('milestones.'):]
        a, b = ({m['id']: m for m in c.get('milestones') or []}.get(mid) for c in (before, after))
        if mid not in quota or a is None or b is None or _type(a) != 'reviewer' or _type(b) != 'reviewer' or _differs(a, b) - {'verifier'}:
            return False
        return _differs(_config(a), _config(b)) <= SWAP and (_config(b).get('provider'), _config(b).get('model')) in approved_seats(before)
    if quota and path.startswith('assignment.roles.'):
        name = path[len('assignment.roles.'):]
        a, b = ({r.get('name'): r for r in (c.get('assignment') or {}).get('roles') or []}.get(name) for c in (before, after))
        if a is None or b is None or not _reviews(a) or not _reviews(b): return False     # a writer is never swapped by a quota receipt
        refused = {(_config(m).get('provider'), _config(m).get('model'))             # the tool that hit its limit, not the model name alone
                   for m in before.get('milestones') or [] if m.get('id') in quota and _type(m) == 'reviewer'}
        chosen = {(b.get('engine'), m) for m in _models(b) if m}      # no model left is no swap to an approved one
        was, now = ([(r.get('engine') or 'claude', m) for m in _models(r)] for r in (a, b))
        moved = [old for old, new in zip(was, now) if old != new]     # seat by seat: only a refused one moves unasked, the others stay as they were
        return bool(chosen and moved and len(was) == len(now) and set(moved) <= refused) and _differs(a, b) <= ROLE_SWAP and chosen <= approved_seats(before)
    return False


def summary(before, after, paths):
    """One line of what changed, in the owner's words, made from the two contracts and never from what the lead says."""
    words = {'title': 'đổi tên hợp đồng', 'options': 'sửa phần phương án', 'decisions': 'viết rõ hay thêm lựa chọn', 'non_goals': 'thêm câu không làm',
             'release': 'sửa nội dung bản phát hành', 'stop': 'đổi trần số lần trượt', 'attention': 'bớt số câu máy được hỏi bạn', 'presentation.request': 'sửa lời tóm tắt yêu cầu',
             'presentation.not_doing': 'thêm câu không làm', 'presentation.guard': 'sửa lời tả cách kiểm', 'presentation.risk': 'sửa câu rủi ro', 'items': 'viết rõ hay thêm việc phải làm', 'output': 'viết rõ hay thêm đầu ra',
             'preconditions': 'sửa điều kiện trước khi chạy', 'rehearsal': 'sửa bước diễn tập', 'budget': 'bớt chi phí', 'scope.owned': 'đổi danh sách tệp được sửa', 'budget.time': 'tăng giới hạn giờ',
             'assignment.guide': 'sửa hướng dẫn cho lead', 'milestones.order': 'đổi thứ tự phép kiểm'}
    of = lambda c: {m['id']: m for m in c.get('milestones') or []}
    olds, news, out = of(before), of(after), []
    for path in paths:
        if path in words: out.append(words[path])
        elif path.startswith('understanding.'): out.append('sửa phần giả định')
        elif path.startswith('check-file:'): out.append(f'sửa tệp bộ kiểm của {path[len("check-file:"):]}')
        elif path.startswith('assignment.roles'):
            names = lambda c: [r.get('name') for r in (c.get('assignment') or {}).get('roles') or []]
            was, now, name = names(before), names(after), path[len('assignment.roles.'):]
            if not name: out += ['bỏ vai ' + str(n) for n in was if n not in now]
            elif name not in was: out.append('thêm vai ' + name)
            else: out.append('đổi model hoặc công cụ của vai ' + name)
        elif path.startswith('milestones.'):
            mid, _, field = path[len('milestones.'):].partition('.')
            a, b = olds.get(mid), news.get(mid)
            if a is None: out.append('thêm phép kiểm ' + mid)
            elif field: out.append(f'{mid}: ' + {'max_minutes': 'đổi giới hạn giờ', 'max_repairs': 'đổi số lượt sửa', 'title': 'đổi tên phép soát'}.get(field, 'đổi số chạy'))
            else:
                qa, qb = ({c['id']: c.get('question') for c in _config(m).get('criteria') or []} for m in (a, b))
                said = [f'viết lại câu soát {i}' for i in qa if i in qb and qa[i] != qb[i]] + [f'thêm câu soát {i}' for i in qb if i not in qa]
                if (_config(a).get('provider'), _config(a).get('model')) != (_config(b).get('provider'), _config(b).get('model')):
                    said.append(f'đổi người soát sang {_config(b).get("model")}')
                out.append(f'{mid}: ' + (', '.join(said) or 'đổi cách chạy phép kiểm'))
        else: out.append(path)
    return '; '.join(dict.fromkeys(out)) or ('trở về đúng bản bạn đã duyệt' if before == after else 'đổi thứ tự, không thêm bớt nội dung')


def decide(before, after, turns, *, sha, lead_vendor, records=0, known_providers=(), diff_complete=False, changed_files=(), incidents=None,
           data_read=(), picked=None, unbacked=()):
    """{'gate': 'record' | 'exchange' (go on talking, the owner is not asked yet) | 'approve', 'tier': 'auto'|'judge'|'owner', ...}.
    `records`: records an advisor confirmed since the owner's approval. `diff_complete`: the machine could show the advisor every changed byte of every
    check file, against the copy kept when the owner approved. `changed_files`: check files whose bytes differ from that copy; a changed check
    file is judged even when no contract field says so. `data_read`: paths outside the project that a check newly reads data from."""
    if any((c.get('owner_gate') or {}).get('amendments') not in GATES for c in (before, after)):
        return {'gate': 'approve', 'tier': 'owner', 'why': 'this contract keeps the rule it was approved with'}
    t = triage(before, after, known_providers)
    t.owner += ['data:' + p for p in data_read]
    t.owner += unbacked      # said as the owner's, or closed, with nothing in the ledger (goal_exchange)
    option = lambda c: [o for o in (c.get('options') or {}).get('items') or [] if o.get('id') == picked]
    if picked and option(before) != option(after): t.owner.append(f'options.{picked} (the option you picked)')
    for name in changed_files:
        t.judge.append('check-file:' + name)
        t.checks.append('check-file:' + name)
    base = {'owner_paths': t.owner, 'judge_paths': t.judge, 'auto_paths': t.auto, 'check_paths': t.checks}
    if t.owner: return dict(base, gate='approve', tier='owner', why='only you may change: ' + ', '.join(t.owner))
    if not t.judge and (t.auto or before == after):      # or back to exactly what you approved; a difference nobody sorted is the advisor's
        return dict(base, gate='record', tier='auto', why='nothing you care about changed')
    if t.judge and all(remedies(before, after, p, incidents or {}) for p in t.judge):
        return dict(base, gate='record', tier='incident', why='only the remedy of an incident the ledger holds')
    if records >= MAX_RECORDS: return dict(base, gate='approve', tier='owner', why=f'{MAX_RECORDS} revisions recorded since your approval')
    if not diff_complete: return dict(base, gate='approve', tier='owner', why='a check file has no kept copy or cannot be shown whole')
    if lead_vendor is None: return dict(base, gate='approve', tier='owner', why='the maker of the lead model is unknown')
    leads = [(c.get('assignment') or {}).get('lead') or {} for c in (before, after)]
    written_by = writers(before) | writers(after) | ({maker(None, leads[1].get('model'))} if leads[0] != leads[1] else set())
    if None in written_by: return dict(base, gate='approve', tier='owner', why='the maker of a writing model is unknown')
    result = exchange(turns, sha, lead_vendor, t.checks, written_by, allowed=lambda p, m: contracts.model_allowed(before, p, m))
    if result['state'] == 'accepted': return dict(base, gate='record', tier='judge', why='the lead and the advisor agree', exchange=result)
    if result['state'] == 'owner': return dict(base, gate='approve', tier='owner', why=result['why'], exchange=result)
    return dict(base, gate='exchange', tier='judge', why=result['why'], exchange=result)
