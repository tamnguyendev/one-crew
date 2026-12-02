"""BONOI: how a contract says its work runs (one session, parallel sessions, an agent team), what the machine recommends, and the line the owner reads.

Pure: nothing here reads the adapter table, so a contract written before a table change still reads back. The adapter checks (what an adapter
declared) are in `adapter_reasons`. The core asks declarations only, never a vendor's name.
"""
import re

from ..ledger import LedgerError, text_field

SHAPES = ('single', 'parallel', 'team')
FACTS = ('same_files', 'agree_midway', 'checks_per_part', 'heavy_build', 'unattended')
FALLBACKS = ('single', 'parallel')
MAX_PARALLEL, MAX_COST = 6, 10
ADAPTER = re.compile(r'[a-z][a-z0-9_.-]{0,59}')
WORDS = {'vi': {'single': 'một phiên', 'parallel': 'nhiều phiên song song', 'team': 'đội agent'},
         'en': {'single': 'one session', 'parallel': 'parallel sessions', 'team': 'an agent team'}}


def recommend(facts, size):
    """(shape, rule id) from the five facts and the size; a pure rule, no model."""
    said = {name: facts[name]['answer'] for name in FACTS}
    if said['agree_midway'] and not said['unattended']: return 'team', 'team-agree'
    if not said['same_files'] and said['checks_per_part'] and (said['heavy_build'] or size in ('M', 'L')): return 'parallel', 'parallel-split'
    return 'single', 'single-default'


def _int(value, name, low, high):
    if type(value) is not int or not low <= value <= high: raise LedgerError(f'execution.{name}: expected an integer {low}-{high}.')
    return value


def _keys(value, name, keys):
    if not isinstance(value, dict) or set(value) != set(keys): raise LedgerError(f'execution.{name}: expected exactly {", ".join(keys)}.')
    return value


def _seat(value, name, extra=()):
    from .contract import MODEL
    seat = _keys(value, name, ('adapter', 'model') + extra)
    if not isinstance(seat['adapter'], str) or not ADAPTER.fullmatch(seat['adapter']): raise LedgerError(f'execution.{name}.adapter: a short adapter name (lower-case letters, digits, _ . -).')
    if not isinstance(seat['model'], str) or not MODEL.fullmatch(seat['model']): raise LedgerError(f'execution.{name}.model: expected a model id.')
    return {'adapter': seat['adapter'], 'model': seat['model']}


def normalize(value, size):
    """The checked block, or LedgerError. `deviation` is there when, and only when, the shape is not the machine's recommendation."""
    if not isinstance(value, dict) or not {'shape', 'facts', 'lead', 'workers', 'limits'} <= set(value) <= {'shape', 'facts', 'lead', 'workers', 'limits', 'deviation'}:
        raise LedgerError('execution: expected shape, facts, lead, workers, limits (and deviation when the shape is not the machine\'s).')
    if value['shape'] not in SHAPES: raise LedgerError('execution.shape: one of ' + ', '.join(SHAPES) + '.')
    facts = _keys(value['facts'], 'facts', FACTS)
    facts = {name: {'answer': _keys(facts[name], 'facts.' + name, ('answer', 'why'))['answer'], 'why': text_field(facts[name]['why'], f'execution.facts.{name}.why', 200)}
             for name in FACTS}
    if any(type(facts[name]['answer']) is not bool for name in FACTS): raise LedgerError('execution.facts: each answer is true or false.')
    lead = _seat(value['lead'], 'lead')
    workers = _seat(value['workers'], 'workers', ('count',))
    workers['count'] = _int(value['workers']['count'], 'workers.count', 1, MAX_PARALLEL)
    limits = _keys(value['limits'], 'limits', ('max_parallel', 'cost_multiple', 'fallback'))
    cost = limits['cost_multiple']
    if type(cost) not in (int, float) or not 1.0 <= cost <= MAX_COST: raise LedgerError(f'execution.limits.cost_multiple: a number 1-{MAX_COST}.')
    if limits['fallback'] not in FALLBACKS: raise LedgerError('execution.limits.fallback: ' + ' or '.join(FALLBACKS) + '.')
    limits = {'max_parallel': _int(limits['max_parallel'], 'limits.max_parallel', 1, MAX_PARALLEL), 'cost_multiple': float(cost), 'fallback': limits['fallback']}
    if workers['count'] > limits['max_parallel']: raise LedgerError('execution.workers.count: at most limits.max_parallel.')
    if value['shape'] == 'single' and workers['count'] != 1: raise LedgerError('execution.workers.count: a single session has count 1.')
    recommended = recommend(facts, size)[0]
    if (value['shape'] != recommended) != ('deviation' in value):
        raise LedgerError(f'execution.deviation: give it when, and only when, the shape differs from the machine\'s recommendation ({recommended}).')
    return {'shape': value['shape'], 'facts': facts, **({'deviation': text_field(value['deviation'], 'execution.deviation', 300)} if 'deviation' in value else {}),
            'lead': lead, 'workers': workers, 'limits': limits}


def adapter_reasons(contract):
    """[(code, text)]: what the block asks that the adapter table says its adapters did not declare. Asks declarations, never a name."""
    block = contract.get('execution')
    if not block: return []
    from . import adapters, contract as contracts, executors
    reasons, seen = [], {}
    for seat in ('lead', 'workers'):
        found = adapters.TABLE.get(block[seat]['adapter'])
        if found is None: reasons.append(('execution_adapter_unknown', f"execution.{seat}.adapter {block[seat]['adapter']} is not in the adapter table ({', '.join(sorted(adapters.TABLE))})."))
        else: seen[seat] = executors.declaration_of(found)
    need = [('lead', 'peer_messaging')] * (block['shape'] == 'team') + [('workers', 'unattended')] * (block['shape'] == 'parallel')
    if block['facts']['unattended']['answer']: need += [('lead', 'unattended'), ('workers', 'unattended')]
    for seat, feature in dict.fromkeys(need):
        if seat in seen and not seen[seat].has(feature):
            reasons.append(('execution_capability_missing', f"execution.{seat}: adapter {seen[seat].name} did not declare {feature}, which this contract's "
                            f"{'team' if feature == 'peer_messaging' else 'way of working'} needs."))
    for seat, declared in seen.items():
        if contract.get('models') and not (declared.provider and contracts.model_allowed(contract, declared.provider, block[seat]['model'])):
            reasons.append(('execution_model_not_allowed', f"execution.{seat}: model {block[seat]['model']} is not in the contract's models list under provider {declared.provider}."))
    return reasons


def owner_line(contract, lang='vi'):
    """The line the owner reads at approval, or None when the contract has no block."""
    block = contract.get('execution')
    if not block: return None
    words, count = WORDS[lang], block['workers']['count']
    shape = words[block['shape']] + (f' ({count} phiên)' if lang == 'vi' else f' ({count})') * (block['shape'] == 'parallel')
    machine = words[recommend(block['facts'], contract['size'])[0]]
    cost = f"{block['limits']['cost_multiple']:g}"
    if lang == 'vi':
        return (f"Cách làm: {shape}, bộ nối {block['workers']['adapter']}; máy khuyên: {machine}; dự kiến tốn khoảng {cost.replace('.', ',')} lần một phiên."
                + (f" Lý do chọn khác máy: {block['deviation']}" if 'deviation' in block else ''))
    return (f"How it runs: {shape}, adapter {block['workers']['adapter']}; the machine recommends: {machine}; expected cost about {cost} times one session."
            + (f" Why not the machine's choice: {block['deviation']}" if 'deviation' in block else ''))
