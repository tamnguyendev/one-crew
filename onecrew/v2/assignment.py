"""PHANCONG part A: the `assignment` block of a contract (a guide and the roles of the lead's helpers, with the model list), what OneCrew
writes from it, the view folder the owner reads before approving, and the role sets a sandbox run starts from and ends with.

The block is kept inline in the contract, so the revision sha seals its text. Without the block nothing here runs and the contract is
byte-identical to release 38. Pure apart from the view folder and the template files under the state root; no ledger row is written here.
Owner 6/12 19:48, 7/12 16:44 and 7/12 "toi muon doc truoc roi moi chay" (decisions D1, D3, D17).
"""
import hashlib
import json
import re
from pathlib import Path

from ..ledger import LedgerError, text_field
from .claude_cli import DEFAULT_MODEL
from .providers import PROVIDERS

KEYS = ('guide', 'roles', 'models', 'max_usd', 'max_tokens', 'tiers', 'lead', 'equivalent_models')
ROLE_KEYS = ('name', 'description', 'tools', 'engine', 'model', 'fallback_models', 'prompt', 'skill', 'skill_revision')
MAX_FALLBACKS = 4
ROLES_FILE = 'assignment-roles.json'     # the user's own role set, under the state root: offered, never applied
ROLE_NAME = re.compile(r'[a-z0-9](?:[a-z0-9-]{0,38}[a-z0-9])?')
TOOL = re.compile(r'[A-Z][A-Za-z0-9]{1,39}')
MODEL = re.compile(r'[A-Za-z0-9][A-Za-z0-9._:-]{0,79}')
SKILL = re.compile(r'[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?')
REVISION = re.compile(r'[A-Za-z0-9._:@/+-]{1,128}')
DEVICE = re.compile(r'(?:con|prn|aux|nul|com[0-9]|lpt[0-9])')          # a role file named like this would be a Windows device
MAX_GUIDE, GUIDE_WARN, MAX_PROMPT, MAX_ROLES, MAX_TOOLS = 100000, 6000, 20000, 16, 20
GUIDE_FILE, LIST_FILE, SUMS_FILE = 'CLAUDE.md', 'subagents.md', 'SHA256SUMS'
LOCAL_GUIDE, CHANGES_FILE, AGENTS_DIR = 'CLAUDE.local.md', 'doi-vai.md', '.claude/agents'
HELPER = 'trợ lý chung'          # a general-purpose call with no "vai <name>:" prefix (D17)
HELPER_EN = 'general helper'
# A placeholder, a number or a session id is not the name of a role (owner 8/12 02:24: "ten phai dien cho 1 PIC nao do vi du front-end,
# back-end, researcher, dev, test... khong ghi kieu local_04573449-…"): lint warns, never refuses.
NOT_A_ROLE = re.compile(r'(?:(?:sub-?)?agent|helper|worker|assistant|bot|role|vai|tro-ly|ai|session|task|local)(?:[-_]?[0-9a-f-]*)?|local[-_].*|(?=.*[0-9])[0-9a-f-]+|.*[0-9]{3,}.*')
# The role set OneCrew offers when a repository has no kept template; named after a person in charge (front-end, back-end, ...).
SHIPPED_ROLES = (
    {'name': 'researcher', 'description': 'Reads the code and the documents and reports facts with file and line.', 'tools': ['Read', 'Glob', 'Grep'],
     'model': 'claude-sonnet-5-5', 'prompt': 'You find facts in the repository. Report each fact with the file and line it comes from. Change nothing.'},
    {'name': 'back-end', 'description': 'Changes server-side code inside the contract scope.', 'tools': ['Read', 'Glob', 'Grep', 'Edit', 'Write', 'Bash'],
     'model': 'claude-sonnet-5-5', 'prompt': 'You change server-side code. Stay inside the files the lead names. Run the tests you touched.'},
    {'name': 'front-end', 'description': 'Changes pages and their scripts inside the contract scope.', 'tools': ['Read', 'Glob', 'Grep', 'Edit', 'Write', 'Bash'],
     'model': 'claude-sonnet-5-5', 'prompt': 'You change pages and their scripts. Escape every text you show. Stay inside the files the lead names.'},
    {'name': 'tester', 'description': 'Writes and runs tests for the change.', 'tools': ['Read', 'Glob', 'Grep', 'Edit', 'Write', 'Bash'],
     'model': 'claude-sonnet-5-5', 'prompt': 'You write and run tests for the change. Report each failure with its output.'},
    {'name': 'reviewer', 'description': 'Reviews the diff and reports defects with file and line.', 'tools': ['Read', 'Glob', 'Grep', 'Bash'],
     'model': DEFAULT_MODEL, 'prompt': 'You review the diff. Report each defect with the file, the line and a failing case. Change nothing.'},
)


# ---- the block ----------------------------------------------------------------------------------------------------------------------

def outside(role):
    """The engine of a role that another CLI runs (codex or kiro); None for a claude role (no engine, or engine claude)."""
    return role.get('engine') if role.get('engine') != 'claude' else None


def _role(value, index, names, models):
    where = f'assignment.roles[{index}]'
    if not isinstance(value, dict): raise LedgerError(f'{where}: expected an object with name, description, prompt and, if wanted, tools and model.')
    unknown = sorted(set(value) - set(ROLE_KEYS))
    if unknown: raise LedgerError(f'{where}: unknown key {", ".join(unknown)} (a role takes {", ".join(ROLE_KEYS)}).')
    name = value.get('name')
    if not isinstance(name, str) or not ROLE_NAME.fullmatch(name):
        raise LedgerError(f'{where}.name: 1 to 40 characters a-z, 0-9 and -, such as front-end ({name!r}).')
    where = f'assignment.roles[{name}]'
    if DEVICE.fullmatch(name): raise LedgerError(f'{where}.name: {name} is a device name on Windows; choose another name.')
    if name in names: raise LedgerError(f'assignment.roles: duplicate role name {name}.')
    names.add(name)
    for key in ('description', 'prompt'):
        if key not in value: raise LedgerError(f'{where}.{key}: required.')
    description = text_field(value['description'], where + '.description', 300)
    if '\n' in description or '\r' in description: raise LedgerError(f'{where}.description: one line.')
    role = {'name': name, 'description': description.strip()}
    if 'tools' in value:
        tools = value['tools']
        if (not isinstance(tools, list) or not 1 <= len(tools) <= MAX_TOOLS or not all(isinstance(t, str) and TOOL.fullmatch(t) for t in tools)
                or len(set(tools)) != len(tools)):
            raise LedgerError(f'{where}.tools: a list of 1 to {MAX_TOOLS} different tool names such as Read, Edit, Bash.')
        role['tools'] = list(tools)
    if 'engine' in value:
        if value['engine'] not in PROVIDERS: raise LedgerError(f'{where}.engine: one of {", ".join(PROVIDERS)} (absent: claude).')
        role['engine'] = value['engine']
    if outside(role) and 'model' not in value: raise LedgerError(f'{where}.model: required for a {outside(role)} role (none is assumed).')
    if 'model' in value:
        model = value['model']
        if not isinstance(model, str) or not MODEL.fullmatch(model): raise LedgerError(f'{where}.model: a model id such as claude-sonnet-5-5.')
        if models is not None and not outside(role) and model not in models:      # the list is of claude models
            raise LedgerError(f'{where}.model: {model} is not in the model list ({", ".join(models)}).')
        role['model'] = model
    if 'fallback_models' in value:      # VAICODINH46: the models this SAME role changes to when one runs out; the role, its tools and its engine stay
        listed = value['fallback_models']
        if not isinstance(listed, list) or not 1 <= len(listed) <= MAX_FALLBACKS or len(set(map(str, listed))) != len(listed):
            raise LedgerError(f'{where}.fallback_models: a list of 1 to {MAX_FALLBACKS} different model ids of this role, in the order to try.')
        for item in listed:
            if not isinstance(item, str) or not MODEL.fullmatch(item):
                raise LedgerError(f'{where}.fallback_models: only model ids (strings); a fallback cannot carry tools or an engine, so it cannot turn a read role into a write role or the reverse.')
            if models is not None and not outside(role) and item not in models: raise LedgerError(f'{where}.fallback_models: {item} is not in the model list ({", ".join(models)}).')
        if 'model' not in value or role['model'] in listed: raise LedgerError(f'{where}.fallback_models: needs the role\'s own model, which is not one of them.')
        role['fallback_models'] = list(listed)
    role['prompt'] = text_field(value['prompt'], where + '.prompt', MAX_PROMPT)
    if 'skill' in value or 'skill_revision' in value:
        if role.get('engine') != 'kiro': raise LedgerError(f'{where}.skill: only a kiro role takes a skill.')
        skill, revision = value.get('skill'), value.get('skill_revision')
        if not isinstance(skill, str) or not isinstance(revision, str): raise LedgerError(f'{where}.skill: skill and skill_revision come together.')
        if not SKILL.fullmatch(skill): raise LedgerError(f'{where}.skill: a skill id of 1 to 64 characters a-z, 0-9 and -, such as web-search.')
        if not REVISION.fullmatch(revision): raise LedgerError(f'{where}.skill_revision: a revision of 1 to 128 characters A-Za-z0-9._:@/+- (a sha, tag or version).')
        role['skill'], role['skill_revision'] = skill, revision
    return role


TIER_IDS = ('easy', 'medium', 'hard')
TIER_KEYS = ('id', 'when', 'roles', 'lead_model', 'max_usd')
TIER_WORDS = {'easy': ('dễ', 'easy'), 'medium': ('vừa', 'medium'), 'hard': ('khó', 'hard')}
MAX_TIER_ROLES, MAX_TIER_WHEN = 6, 200


def _tiers(value, names, allowed, block_usd):
    """THONGNHAT (V4): the table of tiers of the block, or LedgerError naming the field. Which helper roles and which lead model suit an easy,
    a medium or a hard task; only declared and shown to the owner here, nothing is enforced while a run goes."""
    if not isinstance(value, list) or not 1 <= len(value) <= 3: raise LedgerError('assignment.tiers: a list of 1 to 3 tiers (easy, medium, hard).')
    out, seen = [], set()
    for i, item in enumerate(value):
        where = f'assignment.tiers[{i}]'
        if not isinstance(item, dict): raise LedgerError(f'{where}: expected an object with id, when, roles and, if wanted, lead_model and max_usd.')
        unknown = sorted(set(item) - set(TIER_KEYS))
        if unknown: raise LedgerError(f'{where}: unknown key {", ".join(unknown)} (a tier takes {", ".join(TIER_KEYS)}).')
        tier = item.get('id')
        if tier not in TIER_IDS: raise LedgerError(f'{where}.id: one of {", ".join(TIER_IDS)} ({tier!r}).')
        if tier in seen: raise LedgerError(f'assignment.tiers: duplicate tier {tier}.')
        seen.add(tier)
        where = f'assignment.tiers[{tier}]'
        when = text_field(item.get('when'), where + '.when', MAX_TIER_WHEN)
        if '\n' in when or '\r' in when: raise LedgerError(f'{where}.when: one line.')
        roles = item.get('roles')
        if not isinstance(roles, list) or not 1 <= len(roles) <= MAX_TIER_ROLES or not all(isinstance(r, str) for r in roles):
            raise LedgerError(f'{where}.roles: a list of 1 to {MAX_TIER_ROLES} role names of the block.')
        stray = [r for r in roles if r not in names]
        if stray: raise LedgerError(f'{where}.roles: {", ".join(stray)} is not a role of the block ({", ".join(sorted(names)) or "no role"}).')
        entry = {'id': tier, 'when': when.strip(), 'roles': list(roles)}
        if 'lead_model' in item:
            model = item['lead_model']
            if not isinstance(model, str) or not MODEL.fullmatch(model): raise LedgerError(f'{where}.lead_model: a model id as in claude_cli.')
            if allowed is not None and model not in allowed: raise LedgerError(f'{where}.lead_model: {model} is not in the model list ({", ".join(allowed)}).')
            entry['lead_model'] = model
        if 'max_usd' in item:
            usd = item['max_usd']
            if type(usd) not in (int, float) or not 0 < usd <= 1000: raise LedgerError(f'{where}.max_usd: a number above 0 and at most 1000.')
            if block_usd is not None and usd > block_usd: raise LedgerError(f'{where}.max_usd: {usd} is above the block\'s max_usd {block_usd}.')
            entry['max_usd'] = usd
        out.append(entry)
    return out


def _equivalent(value):
    """DOIMODEL47: the owner's table of models of the same level: groups of model ids, a model in one group only. Nothing is guessed from a name or a price."""
    flat = [m for g in value if isinstance(g, list) for m in g] if isinstance(value, list) else []
    if (not isinstance(value, list) or not 1 <= len(value) <= 8 or not all(isinstance(g, list) and 2 <= len(g) <= 6 for g in value)
            or not all(isinstance(m, str) and MODEL.fullmatch(m) for m in flat) or len(set(flat)) != len(flat)):
        raise LedgerError('assignment.equivalent_models: 1 to 8 groups, each a list of 2 to 6 model ids of the same level; a model is in one group only.')
    return [list(g) for g in value]


def equivalent_sentence(block, lang='vi'):
    """'' without a table, so a block without one reads as it always did."""
    groups = '; '.join(' = '.join(g) for g in block.get('equivalent_models') or [])
    if not groups: return ''
    return (f'Model ngang bậc, được tự đổi trong cùng vai: {groups}.' if lang == 'vi'
            else f'Models of the same level, changed without asking inside one role: {groups}.')


def tier_lines(block):
    """The lines of the tier table in subagents.md; [] without tiers (the file is then the one it always was)."""
    if not block.get('tiers'): return []
    lines = ['## Bảng bậc (tiers)', '']
    for tier in block['tiers']:
        lines.append(f'- {tier["id"]}: {tier["when"]} -> vai {", ".join(tier["roles"])}' + (f'; lead model {tier["lead_model"]}' if tier.get('lead_model') else '')
                     + (f'; tối đa {tier["max_usd"]} USD' if tier.get('max_usd') else ''))
    return lines + ['']


def tier_sentence(block, lang='vi'):
    """'Bậc: dễ [roles]; vừa [roles]; khó [roles].' (en: 'Tiers: easy [...]'); '' without tiers."""
    tiers = {t['id']: t for t in block.get('tiers') or []}
    if not tiers: return ''
    parts = [f'{TIER_WORDS[i][0 if lang == "vi" else 1]} [{", ".join(tiers[i]["roles"])}]' for i in TIER_IDS if i in tiers]
    return ('Bậc: ' if lang == 'vi' else 'Tiers: ') + '; '.join(parts) + '.'


LEAD_KEYS = ('model', 'helper_model')


def _lead(value, allowed):
    """MOHINH45A: the `lead` key of the block, {model, helper_model?}, as declared (no default is put in), or LedgerError naming assignment.lead."""
    if not isinstance(value, dict): raise LedgerError('assignment.lead: an object {"model": ..., "helper_model": ...}.')
    unknown = sorted(set(value) - set(LEAD_KEYS))
    if unknown: raise LedgerError(f'assignment.lead: unknown key {", ".join(unknown)} (it takes {", ".join(LEAD_KEYS)}).')
    if 'model' not in value: raise LedgerError('assignment.lead.model: required.')
    out = {}
    for key in LEAD_KEYS:
        if key not in value: continue
        model = value[key]
        if not isinstance(model, str) or not MODEL.fullmatch(model): raise LedgerError(f'assignment.lead.{key}: a model id as in claude_cli.')
        if allowed is not None and model not in allowed: raise LedgerError(f'assignment.lead.{key}: {model} is not in the model list ({", ".join(allowed)}).')
        out[key] = model
    return out


def normalize(value, contract_models=None):
    """The block as the contract keeps it, or LedgerError naming the field. `contract_models` is the contract's own `models` list of the
    claude provider (MODELCAP), when it has one: a role's model must be in it too."""
    if not isinstance(value, dict): raise LedgerError('assignment: expected {"guide": ..., "roles": [...]} and, if wanted, models, max_usd, max_tokens.')
    unknown = sorted(set(value) - set(KEYS))
    if unknown: raise LedgerError(f'assignment: unknown key {", ".join(unknown)} (the block takes {", ".join(KEYS)}).')
    if 'guide' not in value: raise LedgerError('assignment.guide: required (the text of CLAUDE.md).')
    guide = text_field(value['guide'], 'assignment.guide', MAX_GUIDE)
    models = None
    if 'models' in value:
        listed = value['models']
        if (not isinstance(listed, list) or not 1 <= len(listed) <= 20 or not all(isinstance(m, str) and MODEL.fullmatch(m) for m in listed)
                or len(set(listed)) != len(listed)):
            raise LedgerError('assignment.models: a list of 1 to 20 different model ids such as claude-sonnet-5-5.')
        models = list(listed)
        stray = [m for m in models if contract_models is not None and m not in contract_models]
        if stray: raise LedgerError(f'assignment.models: {", ".join(stray)} not in the contract\'s models list ({", ".join(contract_models)}).')
    roles = value.get('roles')
    if not isinstance(roles, list) or len(roles) > MAX_ROLES: raise LedgerError(f'assignment.roles: a list of 0 to {MAX_ROLES} roles.')
    names, allowed = set(), models if models is not None else contract_models
    block = {'guide': guide, 'roles': [_role(r, i, names, allowed) for i, r in enumerate(roles)]}
    if models is not None: block['models'] = models
    if 'max_usd' in value:
        usd = value['max_usd']
        if type(usd) not in (int, float) or not 0 < usd <= 1000: raise LedgerError('assignment.max_usd: a number above 0 and at most 1000.')
        block['max_usd'] = usd
    if 'max_tokens' in value:
        tokens = value['max_tokens']
        if type(tokens) is not int or not 1 <= tokens <= 10 ** 9: raise LedgerError('assignment.max_tokens: an integer from 1 to 1000000000.')
        block['max_tokens'] = tokens
    if 'tiers' in value: block['tiers'] = _tiers(value['tiers'], names, allowed, block.get('max_usd'))
    if 'lead' in value: block['lead'] = _lead(value['lead'], allowed)
    if 'equivalent_models' in value: block['equivalent_models'] = _equivalent(value['equivalent_models'])
    return block


def allowed_models(block):
    """The models a run lets a helper use: the block's list, else the models its claude roles name. Never empty when any is named."""
    if block.get('models'): return list(block['models'])
    # VAICODINH46: the approved fallback models of a claude role are models the run may use too (else the sandbox stops the very change of model the owner approved)
    return sorted({m for r in block['roles'] if r.get('model') and not outside(r) for m in [r['model'], *(r.get('fallback_models') or [])]})


def name_looks_like_role(name):
    """False for a placeholder, a number or a session id (agent1, local_…, helper-2): the name of a role says who does the work."""
    return isinstance(name, str) and not NOT_A_ROLE.fullmatch(name.lower())


DELEGATING = {'Agent', 'Task', 'SendMessage', 'mcp__ccd_session__start_session', 'mcp__ccd_session_mgmt__send_message'}


def delegating_roles(block):
    out = []
    for r in (block or {}).get('roles') or []:
        t = r.get('tools') if isinstance(r, dict) else None
        if t and DELEGATING & set(t): out.append(r['name'])
    return sorted(out)


def lint_warnings(raw):
    """[(code, text)] warnings, never refusals: a guide over GUIDE_WARN characters (it costs context in every session) and a role name that is
    not the name of a role. Read from the raw block (lint only reaches it when the block passed the form check)."""
    block = raw.get('assignment') if isinstance(raw, dict) else None
    if not isinstance(block, dict): return []
    out = []
    guide = block.get('guide')
    if isinstance(guide, str) and len(guide) > GUIDE_WARN:
        out.append(('assignment_guide_long', f'assignment.guide: {len(guide)} ký tự (trên {GUIDE_WARN}); mỗi phiên đọc cả hướng dẫn, nên tốn ngữ cảnh.'))
    for role in block.get('roles') or []:
        name = role.get('name') if isinstance(role, dict) else None
        if isinstance(name, str) and not name_looks_like_role(name):
            out.append(('assignment_role_name', f'assignment.roles[{name}]: «{name}» không phải tên vai; đặt tên theo người phụ trách '
                                                'như front-end, back-end, researcher, tester.'))
    for role in block.get('roles') or []:     # VAICODINH46: a write role must have a model to change to when its own runs out, so the role never has to change
        if isinstance(role, dict) and (role.get('tools') is None or {'Edit', 'Write'} & set(role['tools'] if isinstance(role['tools'], list) else [])) and not role.get('fallback_models'):
            out.append(('role_fallback_missing', f'assignment.roles[{role.get("name")}]: vai viết chưa có fallback_models; khi model hết hạn mức, vai không được đổi, chỉ đổi model.'))
    for name in delegating_roles(block): out.append(('role_delegates', f'assignment.roles[{name}]: vai khai cong cu giao viec tiep hay nhan tin.'))
    roles = block.get('roles')
    if isinstance(block.get('lead'), dict):      # MOHINH45A: with a lead file every Claude role must say its model (its file is written from it)
        for role in roles if isinstance(roles, list) else []:
            if isinstance(role, dict) and role.get('engine') in (None, 'claude') and not role.get('model'):
                out.append(('role_model_missing', f'assignment.roles[{role.get("name")}]: vai Claude không khai model; khi khối có lead, tệp vai cần model.'))
    if isinstance(roles, list) and len(roles) >= 2 and 'tiers' not in block:
        out.append(('tiers_missing', 'assignment.tiers: khối có từ 2 vai trở lên mà chưa có bảng bậc (dễ, vừa, khó); chủ cần biết việc nào dùng vai nào và model nào.'))
    return out


# ---- the files OneCrew writes ------------------------------------------------------------------------------------------------------

YAML_WORD = re.compile(r'(?i:null|~|true|false|yes|no|on|off|y|n|\.nan|\.inf|[-+]?\.inf)|[-+]?(?:[0-9][0-9_.:]*|\.[0-9][0-9_]*)(?:[eE][-+]?[0-9]+)?|0[xob][0-9a-fA-F_]+')


def _yaml(text):
    """A frontmatter value that reads back as the same string: as it is when plain, else JSON-quoted (a valid YAML double-quoted scalar; every
    character outside printable ASCII escaped, so U+2028 or U+0085 cannot become a line break)."""
    plain = (text and text.isprintable() and not YAML_WORD.fullmatch(text) and not re.search(r'[:#\[\]{}&*!|>\'"%@`,\\]|^[-?\s]|\s$', text))
    return text if plain else json.dumps(text, ensure_ascii=not text.isprintable())


def role_file(role):
    """The text of .claude/agents/<name>.md: frontmatter name, description, tools, model; the prompt as the body."""
    head = ['---', f'name: {_yaml(role["name"])}', f'description: {_yaml(role["description"])}']
    if role.get('tools'): head.append('tools: ' + ', '.join(role['tools']))
    if role.get('model'): head.append(f'model: {_yaml(role["model"])}')
    return '\n'.join(head + ['---', '', role['prompt'].rstrip('\n'), ''])


EDIT_TOOLS = ('Edit', 'Write', 'MultiEdit', 'NotebookEdit')     # a role with one of these, or with no tools list, may edit (engine_role.py)


def engine_lines(plan_name, block):
    """The `onecrew engine-role run` lines of the block's outside roles (I2): a read role reviews a diff, a write role reads files.
    [] when no role has an engine, so a claude-only block stays byte-identical."""
    lines = []
    for role in block['roles']:
        if not outside(role): continue
        line = f'- onecrew engine-role run {plan_name} --role {role["name"]} --ask "<what to do>"'
        if role.get('tools') and not any(tool in EDIT_TOOLS for tool in role['tools']):
            line += ' --diff-file <file with the diff to review> (or --base <commit>)'
        else:
            line += ' --files <files it reads>'
        lines.append(line)
    if not lines: return []
    return ['## Calling the outside roles', '', 'Answers and asks go into the ledger; never call kiro-cli or codex directly.', ''] + lines + ['']


def list_file(block):
    """subagents.md: every role, its description, tools, model, then its prompt as written."""
    lines = ['# subagents', '']
    if not block['roles']: lines += ['(không có vai)', '']
    for role in block['roles']:
        lines += [f'## {role["name"]}', '', f'- description: {role["description"]}', f'- tools: {", ".join(role["tools"]) if role.get("tools") else "(mọi công cụ)"}',
                  f'- model: {role.get("model") or "(như lead)"}' + (f' (engine {outside(role)})' if outside(role) else '') + (f', skill {role["skill"]}@{role["skill_revision"]}' if role.get('skill') else '')
                  + (f'; model dự phòng cùng vai: {", ".join(role["fallback_models"])}' if role.get('fallback_models') else ''), '', role['prompt'].rstrip('\n'), '']
    lines += tier_lines(block)
    if block.get('equivalent_models'): lines += [equivalent_sentence(block), '']
    lines += engine_lines('<PLAN>', block)
    return '\n'.join(lines)


def generated(block):
    """{relative path: text} of what a run places in the copy: CLAUDE.local.md is the guide, each claude role a Claude Code role file."""
    extra = engine_lines('<PLAN>', block)
    files = {LOCAL_GUIDE: block['guide'] + ('\n\n' + '\n'.join(extra) if extra else '')}
    for role in block['roles']:
        if not outside(role): files[f'{AGENTS_DIR}/{role["name"]}.md'] = role_file(role)
    return files


def view_files(block):
    """{name: bytes} of the view folder, made only from the sealed block: CLAUDE.md, subagents.md, SHA256SUMS."""
    files = {GUIDE_FILE: block['guide'].encode('utf-8'), LIST_FILE: list_file(block).encode('utf-8')}
    sums = ''.join(f'{hashlib.sha256(data).hexdigest()}  {name}\n' for name, data in sorted(files.items()))
    return dict(files, **{SUMS_FILE: sums.encode('utf-8')})


def view_dir(state_root, project_id, name, revision):
    """<state_root>/assignment/<project id>/<PLAN>/r<n>/ (per project, as plans are): outside every repository and worktree (the state root is the owner's)."""
    return Path(state_root) / 'assignment' / str(project_id) / name / f'r{revision}'


def view_differs(state_root, project_id, name, revision, block):
    """The names of the view files that are missing or differ by one byte from the sealed block; [] when the folder is right."""
    folder, wrong = view_dir(state_root, project_id, name, revision), []
    for file, data in view_files(block).items():
        try:
            if (folder / file).read_bytes() != data: wrong.append(file)
        except OSError:
            wrong.append(file)
    return wrong


def write_view(state_root, project_id, name, revision, block):
    """Write the view folder of one revision from its sealed block (again when a file is missing or differs). Returns the folder."""
    folder = view_dir(state_root, project_id, name, revision)
    if not view_differs(state_root, project_id, name, revision, block): return folder
    folder.mkdir(parents=True, exist_ok=True)
    for file, data in view_files(block).items():
        (folder / file).write_bytes(data)
    return folder


def check_view(state_root, project_id, name, revision, block):
    """owner approve: LedgerError assignment_view_mismatch when the folder is not the sealed text, before anything is recorded."""
    wrong = view_differs(state_root, project_id, name, revision, block)
    if wrong:
        raise LedgerError(f'assignment_view_mismatch: the view folder {view_dir(state_root, project_id, name, revision)} differs from the sealed revision '
                          f'{revision} ({", ".join(wrong)}); nothing was approved. Run `onecrew plan present {name}` (it writes the folder again '
                          'from the sealed text), read it, then approve.')


def summary_line(block, lang='vi'):
    """One line for the approval card: the guide's length and each role (name, tools, model); never the text itself."""
    def one(role):
        tools = ', '.join(role['tools']) if role.get('tools') else ('mọi công cụ' if lang == 'vi' else 'all tools')
        model = role.get('model') or ('như lead' if lang == 'vi' else 'as the lead')
        return f'{role["name"]} ({tools}; {outside(role) + " " if outside(role) else ""}{model})'
    roles = '; '.join(one(r) for r in block['roles']) or ('không có vai' if lang == 'vi' else 'no role')
    tail = ' '.join(filter(None, (tier_sentence(block, lang), equivalent_sentence(block, lang))))
    if lang == 'vi': return f'Phân công: hướng dẫn {len(block["guide"])} ký tự; {len(block["roles"])} vai: {roles}.' + (' ' + tail if tail else '')
    return f'Assignment: guide of {len(block["guide"])} characters; {len(block["roles"])} roles: {roles}.' + (' ' + tail if tail else '')


def card_lines(state_root, project_id, name, revision, block):
    """The approval card's lines: the summary, the view folder (written again when missing or different), the sha of each file."""
    folder = write_view(state_root, project_id, name, revision, block)
    shas = {file: hashlib.sha256(data).hexdigest() for file, data in view_files(block).items() if file != SUMS_FILE}
    return [summary_line(block), f'Thư mục xem (đọc trước khi duyệt): {folder}'] + [f'  {file}: sha256 {sha}' for file, sha in sorted(shas.items())]


# ---- role sets: what a run starts from and ends with ----------------------------------------------------------------------------------

def parse_role_file(text):
    """(fields, body) of a Claude Code role file; fields {} when the frontmatter is missing."""
    match = re.match(r'---\r?\n(.*?)\r?\n---\r?\n?(.*)\Z', text or '', re.S)
    if not match: return {}, text or ''
    fields = {}
    for line in match.group(1).splitlines():
        key, sep, rest = line.partition(':')
        if not sep: continue
        rest = rest.strip()
        if rest.startswith('"'):
            try: rest = json.loads(rest)
            except ValueError: pass
        fields[key.strip()] = rest
    return fields, match.group(2).lstrip('\n')


CHANGE_HEAD = re.compile(r'^#{1,6}\s*vai\s+([^\s:]+)\s*:?\s*(.*)$', re.I)
REASON = re.compile(r'^\s*(?:lý do|ly do|reason)\s*:\s*(.+)$', re.I)
MODEL_LINE = re.compile(r'^\s*model\s*:\s*(\S+)\s*$', re.I)


def parse_changes(text):
    """The roles the lead wrote in doi-vai.md (D17): each section `## vai <name>` with a `lý do:` line, an optional `model:` line, then the
    role text. {name: {name, reason or None, model or None, prompt, valid_name}} in the order written; a later section of a name replaces it."""
    roles, current = {}, None
    for line in (text or '').splitlines():
        head = CHANGE_HEAD.match(line)
        if head:
            name = head.group(1).lower()
            current = roles[name] = {'name': name, 'reason': None, 'model': None, 'lines': [], 'valid_name': bool(ROLE_NAME.fullmatch(name))}
            continue
        if current is None: continue
        reason, model = REASON.match(line), MODEL_LINE.match(line)
        if reason and current['reason'] is None: current['reason'] = reason.group(1).strip()
        elif model and current['model'] is None: current['model'] = model.group(1)
        else: current['lines'].append(line)
    return {n: {'name': r['name'], 'reason': r['reason'], 'model': r['model'], 'prompt': '\n'.join(r['lines']).strip(), 'valid_name': r['valid_name']}
            for n, r in roles.items()}


def lead_file_kind(rel):
    """'guide', 'changes' or 'role' for a lead file path relative to the copy's root (forward slashes), else None."""
    rel = rel.replace('\\', '/').lstrip('/')
    if rel == LOCAL_GUIDE: return 'guide'
    if rel == CHANGES_FILE: return 'changes'
    if rel.startswith(AGENTS_DIR + '/') and rel.endswith('.md') and '/' not in rel[len(AGENTS_DIR) + 1:]: return 'role'
    return None


def snapshot(files):
    """A role set from {relative path: text} of the lead files: the files (sha and text) and the roles they define (role files first, then the
    sections of doi-vai.md, which replace a role of the same name)."""
    view = {path: {'sha': hashlib.sha256(text.encode('utf-8')).hexdigest(), 'text': text} for path, text in sorted(files.items()) if text is not None}
    roles = {}
    for path, text in sorted(files.items()):
        if text is None or lead_file_kind(path) != 'role': continue
        fields, body = parse_role_file(text)
        name = Path(path).stem
        roles[name] = {'name': name, 'model': fields.get('model') or None, 'tools': fields.get('tools') or None,
                       'description': fields.get('description') or '', 'prompt_sha': hashlib.sha256(body.encode('utf-8')).hexdigest(), 'source': path}
    for name, change in parse_changes(files.get(CHANGES_FILE)).items():
        before = roles.get(name) or {}
        roles[name] = {'name': name, 'model': change['model'] or before.get('model'), 'tools': before.get('tools'), 'description': before.get('description', ''),
                       'prompt_sha': hashlib.sha256(change['prompt'].encode('utf-8')).hexdigest(), 'source': CHANGES_FILE, 'reason': change['reason']}
    return {'files': view, 'roles': [roles[n] for n in sorted(roles)]}


def set_diff(start, end):
    """What changed from the start set to the end set: [{kind: added|edited|removed|guide, name, reason, model_before, model_after, source}].
    A change with no reason line in doi-vai.md has reason None (the report says so; nothing is refused)."""
    before, after = {r['name']: r for r in start['roles']}, {r['name']: r for r in end['roles']}
    out = []
    for name in sorted(set(before) | set(after)):
        a, b = before.get(name), after.get(name)
        if a and not b: out.append({'kind': 'removed', 'name': name, 'reason': None, 'model_before': a.get('model'), 'model_after': None, 'source': a['source']})
        elif b and not a: out.append({'kind': 'added', 'name': name, 'reason': b.get('reason'), 'model_before': None, 'model_after': b.get('model'), 'source': b['source']})
        elif (a['prompt_sha'], a.get('model'), a.get('tools'), a.get('description')) != (b['prompt_sha'], b.get('model'), b.get('tools'), b.get('description')):
            out.append({'kind': 'edited', 'name': name, 'reason': b.get('reason'), 'model_before': a.get('model'), 'model_after': b.get('model'), 'source': b['source']})
    guide_a, guide_b = start['files'].get(LOCAL_GUIDE), end['files'].get(LOCAL_GUIDE)
    if (guide_a or {}).get('sha') != (guide_b or {}).get('sha'):
        out.append({'kind': 'guide', 'name': LOCAL_GUIDE, 'reason': None, 'model_before': None, 'model_after': None, 'source': LOCAL_GUIDE})
    return out


def role_of_call(subagent_type, description, known):
    """The role a helper call is recorded under (D17): a call of a role in the set keeps it; a general-purpose call takes the name after
    `vai <name>:` at the start of its description when the name is a-z0-9-, else HELPER. Any other built-in type keeps its own name."""
    if subagent_type and subagent_type != 'general-purpose':
        return subagent_type
    match = re.match(r'\s*vai\s+([^\s:]+)\s*:', description or '', re.I)
    if match and ROLE_NAME.fullmatch(match.group(1)): return match.group(1)
    return HELPER


# ---- templates (I7) ------------------------------------------------------------------------------------------------------------------

def template_path(state_root, project_id):
    return Path(state_root) / 'assignment-templates' / f'{project_id}.json'


def template_block(start_block, end_files):
    """The block kept as a template: the approved roles, the role files the lead edited and the roles of doi-vai.md (added or edited there),
    with the guide as it ended. Never written into a repository."""
    roles = {r['name']: dict(r) for r in start_block['roles']}
    for path, text in sorted(end_files.items()):
        if text is None or lead_file_kind(path) != 'role': continue
        fields, body = parse_role_file(text)
        name = Path(path).stem
        if not ROLE_NAME.fullmatch(name) or not body.strip(): continue
        role = {'name': name, 'description': (fields.get('description') or roles.get(name, {}).get('description') or name)[:300], 'prompt': body.strip()}
        tools = [t.strip() for t in (fields.get('tools') or '').split(',') if TOOL.fullmatch(t.strip())]
        if tools: role['tools'] = tools
        if fields.get('model') and MODEL.fullmatch(fields['model']): role['model'] = fields['model']
        roles[name] = role
    for name, change in parse_changes(end_files.get(CHANGES_FILE)).items():
        if not change['valid_name'] or not change['prompt']: continue
        role = dict(roles.get(name) or {'name': name, 'description': (change['reason'] or name)[:300]})
        role['prompt'] = change['prompt']
        if change['model'] and MODEL.fullmatch(change['model']): role['model'] = change['model']
        roles[name] = role
    guide = end_files.get(LOCAL_GUIDE) or start_block['guide']
    extra = engine_lines('<PLAN>', start_block)
    tail = '\n\n' + '\n'.join(extra) if extra else ''
    if tail and guide.endswith(tail): guide = guide[:-len(tail)]
    return {'guide': guide, 'roles': [roles[n] for n in sorted(roles)]}


def offered_template(state_root, project_id):
    """The block kept for this repository at an acceptance, else the user's role set (<state_root>/assignment-roles.json), else None. A
    contract is only offered it: the owner reads and approves it again."""
    for path, key in ((template_path(state_root, project_id), 'block'), (Path(state_root) / ROLES_FILE, None)):
        try:
            value = json.loads(path.read_text(encoding='utf-8-sig'))
            return normalize(value[key] if key else value)
        except (OSError, ValueError, KeyError, TypeError, LedgerError):     # a broken file is not offered; it never breaks a propose
            pass
    return None
