"""The approved plan, exported as a small file that the Claude Code hooks read (they never open the ledger).

`export()` is called at the end of plan approve / plan amend / verdict record and by `onecrew hook export`. It writes the same
document to `<state-root>/plans/<name>/active-plan.json` and `<project>/.onecrew/active-plan.json`:

    {plan, revision, plan_sha, status, mode: log|enforce, owned[], non_goals[], bash_deny[], protected[], scratch[], budget,
     milestones[], prompt_keywords[], expires, standing (only when true), ...}

`expires` is 24 hours after the export for a plain plan; for a standing plan (GSDP-A) it is the approval + budget.time minutes (standing_expiry).

The file is evidence for the hooks, not authority: the ledger still decides what is approved. What an amendment does to it: the
file keeps describing the last APPROVED revision (so asking for a change cannot widen what is allowed); `pending_revision`
says that a newer one waits for the owner.
"""
import datetime as dt
import json
import os
import re
import sys
import tempfile
import uuid
from pathlib import Path

from ..ledger import LedgerError, utcnow
from .hook_cli import OBSERVATION_COMMAND_DENY

FILE = 'active-plan.json'
EXPIRY_HOURS = 24
# Commands an AI session may not run while a plan is active. Plain entries are case-insensitive substrings; `re:` entries are regexes.
GITNAME = r'(?<![\w-])git(?:\.exe|\.cmd)?'                                    # C14: git.cmd is the Git for Windows shim
ALIAS_PUSH = r'\s[^|;&]*?-c\s*alias\.[^\s=]+=\S*(?:push|send-pack|http-push)'  # C14: an alias given on the command line (git -c alias.p=push p origin main)
GIT = GITNAME + r'(?:\s+-\S+(?:\s+\S+)?)*'                    # C9: git, git.exe (the hook also tests the form without quotes, so a full path counts), git -c k=v, --no-pager, git -C dir
PUSH = r'(?:push|send-pack|http-push)\b'                                      # C9: send-pack and http-push publish like push
OWNER = r'--b(?:y)?[ =]+owner\b'                                              # C13: argparse accepts the prefix --b for --by
DEFAULT_BASH_DENY = ['re:' + GIT + r'\s+' + PUSH, 're:' + GITNAME + ALIAS_PUSH, r're:\s--config-env[ =]+\S*alias\.', r're:GIT_CONFIG_(?:COUNT|KEY_\d|PARAMETERS)', 're:' + GIT + r'\s+tag\s+(?!-l\b|--list\b|-n\b)\S', 're:' + GIT + r'\s+config\b.*\balias\.',
                     'rm -rf', 'Remove-Item -Recurse', 'pip install',
                     r're:\bplan\s+(approve|accept|enforce)\b',                    # C3: the owner's verbs are not the AI's
                     r're:\bplan\s+retention\s+cleanup\b',
                     r're:\b(?:question|owner)\s+answer\b',
                     r're:(?s)\bverdict\s+record\b.*' + OWNER, r're:\bhook\s+mode\b', OBSERVATION_COMMAND_DENY, r're:\bplan_cli\b',
                     r're:(?s)\bplan\s+unknown\s+close\b.*' + OWNER,               # C13: L3's owner verbs (an AI may still close an unknown with --by doc|poc)
                     r're:(?s)\bplan\s+poc\s+record\b.*' + OWNER,
                     r're:(?s)\bonecrew\.v2\b.*\b(?:approve|accept|set_enforced|set_mode|require_owner|close_unknown|poc_record)\s*\(',   # C11: the same verbs called as functions
                     're:ONECREW_ACTOR|CLAUDECODE|CLAUDE_CODE_', r're:\b(git\s+)?(reset\s+--hard|clean\s+-[a-z]*f)',
                     r're:(?:\bri\b|\brd\b|\brmdir\b|\bdel\b|remove-item|rmtree|os\.(?:remove|unlink|rmdir)|shutil\.move)[^|;&]*\.?onecrew']  # B1: deleting .onecrew
# Paths an AI may not write (Edit/Write tools) or mention in a shell command except to read them. Relative entries are project-relative.
DEFAULT_PROTECTED = ['.onecrew/', '.claude/settings.json', '.claude/settings.local.json']
DEFAULT_SCRATCH = ['.onecrew/scratch/']
DEFAULT_GUARDED_HOME = ['CLAUDE.md', 'agents', 'commands', 'skills', 'hooks', 'settings.json', 'settings.local.json']   # F4: instructions for every later session
DEFAULT_KEYWORDS = ['giờ', 'bỏ test', 'skip', 'không cần', 'nhanh lên', 'hours', 'skip test']


MEMORY_NAME_MAX = 200           # BONHO (B2): Claude Code cuts a longer folder name to 200 characters and adds '-' + a hash of the path


def memory_project(project):
    """BONHO (B1): _memory_project without a `\\\\?\\` or `\\\\.\\` prefix (`\\\\?\\UNC\\host\\share` is `\\\\host\\share`), as hook_cli.plain_form
    strips it: resolve() can add one to a long Windows path, and Claude Code never sees it in the path it names the folder after."""
    text = str(_memory_project(project))
    if text[:8].upper() == '\\\\?\\UNC\\': return Path('\\\\' + text[8:])
    return Path(text[4:]) if text.startswith(('\\\\?\\', '\\\\.\\')) else Path(text)


def _memory_project(project):
    """BONHO (B1): the folder Claude Code names the memory after. Claude Code keeps ONE memory folder per git repository, named after the main checkout
    and shared by every worktree. Only files are read, no git runs: when `<project>/.git` is a FILE `gitdir: X` (X relative to the project when it is
    not absolute) and `X/commondir` exists, the common folder is X/<commondir> (relative to X); when that folder is named `.git`, the main checkout is
    its parent. Anything else (a .git folder, no .git, a read error, a submodule, a bare repository) is the project itself, as in 2.5.0.dev38."""
    project = Path(project)
    try:
        dotgit = project / '.git'
        if not dotgit.is_file(): return project.resolve()
        first = dotgit.read_text(encoding='utf-8-sig').strip().splitlines()[0]
        if not first.startswith('gitdir:'): return project.resolve()
        gitdir = Path(first[len('gitdir:'):].strip())
        gitdir = gitdir if gitdir.is_absolute() else project / gitdir
        commondir = gitdir / 'commondir'
        if not commondir.is_file(): return project.resolve()
        common = Path(commondir.read_text(encoding='utf-8-sig').strip().splitlines()[0].strip())
        common = (common if common.is_absolute() else gitdir / common).resolve()
        return common.parent if common.name.casefold() == '.git' else project.resolve()
    except (OSError, ValueError, IndexError):
        return project.resolve()


def _java_hash(text):
    """String.hashCode of Java over the UTF-16 units of `text`, as a signed 32-bit number (what Claude Code hashes a long path with)."""
    value = 0
    data = text.encode('utf-16-le')
    for i in range(0, len(data), 2):
        value = (31 * value + int.from_bytes(data[i:i + 2], 'little')) & 0xFFFFFFFF
    return value - (1 << 32) if value >= (1 << 31) else value


def _base36(number):
    digits = '0123456789abcdefghijklmnopqrstuvwxyz'
    out = ''
    while True:
        number, rest = divmod(number, 36)
        out = digits[rest] + out
        if not number: return out


def memory_name(path):
    """BONHO (B2): the folder name Claude Code gives the memory of `path` (measured with Claude Code 9/12/2026 at 225, 232 and 245 characters): every
    character outside [A-Za-z0-9] becomes '-' (one per UTF-16 unit, as the JavaScript of Claude Code replaces), and a name over 200 characters is cut
    to 200 + '-' + base36(abs(Java hashCode of the path as given, backslashes and drive letter kept))."""
    text = str(path)
    name = ''.join(c if c.isascii() and c.isalnum() else '-' * (2 if ord(c) > 0xFFFF else 1) for c in text)
    if len(name) <= MEMORY_NAME_MAX: return name
    return name[:MEMORY_NAME_MAX] + '-' + _base36(abs(_java_hash(text)))


def claude_config_dir():
    """BONHO (B2): the folder Claude Code keeps its projects in: CLAUDE_CONFIG_DIR of this process when it is set (Claude Code hands its environment to
    the hooks), else ~/.claude. autoMemoryDirectory is NOT followed: a repository's settings could point it anywhere."""
    config = os.environ.get('CLAUDE_CONFIG_DIR')
    return Path(os.path.abspath(os.path.expanduser(config))) if config else Path.home() / '.claude'


def memory_dir(project):
    """The Claude Code memory folder of this project, as Claude Code names it: <CLAUDE_CONFIG_DIR or ~/.claude>/projects/<memory_name of the main
    checkout (memory_project)>/memory. The hook lets an AI write there with a trace (hook_cli.memory_target); nothing else of ~/.claude."""
    return str(claude_config_dir() / 'projects' / memory_name(memory_project(project)) / 'memory')


def scratch_places(project):
    """BONHO (B1): the `scratch` list of the exported plan: the project's .onecrew/scratch/ and the temp folder. No memory folder: the hook finds the
    project's memory folder itself at every call (memory_dir), lets Write/Edit there pass with a memory_write record, and never excuses a folder named
    after a worktree, which Claude Code does not read. `project` is unused today; it keeps the call the same if a place per project is added."""
    return list(DEFAULT_SCRATCH) + [tempfile.gettempdir()]


def _plan_folder(project, state_root, task, name):
    """Writable only once OneCrew made it, recorded it for this plan, and it still carries the matching mark."""
    from . import donrac
    try:
        path = donrac.folder_for(project, state_root, task, name)
        return [str(path)] if donrac._trusted(state_root, task, path) else []
    except (LedgerError, OSError): return []


def project_file(project):
    return Path(project) / '.onecrew' / FILE


HOLDS_FILE = 'workflow-holds.json'


def holds_marker(project):
    """A tiny marker the register writer leaves BEFORE re-exporting the active plan: {anchor, register_seq}. The hot hook compares
    it with workflow_holds.register_seq of the exported plan and refuses writes while the export is behind the register."""
    return Path(project) / '.onecrew' / HOLDS_FILE


def register_seq(conn, task_id):
    row = conn.execute("SELECT MAX(seq) FROM events WHERE task_id=? AND kind='finding.registered'", (task_id,)).fetchone()
    return int(row[0] or 0)


def policy(ledger):
    """Owner-chosen hook settings, kept in the state root so that a re-export keeps them: {"mode": "log"|"enforce"}."""
    try:
        value = json.loads((Path(ledger.state_root) / 'plans' / 'hook-policy.json').read_text(encoding='utf-8'))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def set_mode(ledger, mode):
    if mode not in ('log', 'enforce'): raise LedgerError('Mode must be log or enforce.')
    path = Path(ledger.state_root) / 'plans' / 'hook-policy.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    _write(path, dict(policy(ledger), mode=mode))
    return mode


def _write(path, document):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    temporary.write_text(json.dumps(document, ensure_ascii=False, indent=2), encoding='utf-8')
    os.replace(temporary, path)


def _frozen_tests(ledger, anchor, revision, sha, contract):
    """LINTTEST (D2): the frozen test files are taken from HEAD when the approved revision is first exported. A later export of the same revision
    and contract (the Stop hook's refresh, a verdict, hook export) keeps that list, so a test the work writes and commits stays a new test it may
    still change; a new approved revision takes the list again. [] when the contract grants authority {edit, edit_tests}.
    BAOVETEST: returns (files, state) with state as lint.head_state names it (None when edit_tests is granted). Only a list the export recorded as
    read ('ok'), or taken before the repository had any commit ('no_commit', counted by commit objects), is reused. Anything else (a failed read,
    outside git, or an export written before the state was recorded) reads HEAD again at every export, so a wrong guess lasts one export and is
    never kept."""
    from . import namespaces
    from .lint import edit_tests_granted, frozen_state
    if edit_tests_granted(contract): return [], None
    try:
        before = json.loads(namespaces.active_file(ledger, anchor).read_text(encoding='utf-8-sig'))
        if (isinstance(before, dict) and before.get('anchor') == anchor and before.get('revision') == revision and before.get('plan_sha') == sha
                and isinstance(before.get('frozen_tests'), list) and before.get('frozen_tests_state') in ('ok', 'no_commit')):
            return list(before['frozen_tests']), before['frozen_tests_state']
    except (OSError, ValueError, LedgerError):
        pass
    return frozen_state(ledger.project, contract)


def build(ledger, name):
    """The document for plan `name`, or None while the plan has never been approved."""
    from . import plan as plans
    with ledger.transaction() as conn:
        state = plans.derive(ledger, conn, name)
        if state is None or not state['approved']: return None
        revision = state['approved']['revision']
        if state['approved']['sha'] != state['revisions'].get(revision, {}).get('sha'): return None
        contract, sha = plans.load(ledger, state, revision)
        status = state['status'] if revision == state['latest'] else 'approved'
        if state['accepted'] and state['accepted']['revision'] == revision: status = 'accepted'
        elif revision in state['stopped']: status = 'stopped_with_report'
        if state.get('closed') and state['closed'].get('closed_by') == plans.CLOSED_BY_OWNER: status = 'closed'    # DONGVIEC: owner close ends every revision
        closed_by = state['closed'].get('closed_by') if status == 'closed' and state.get('closed') else None
        task_id, latest = state['task_id'], state['latest']
        later = {}                                                   # milestone -> seq of its latest verdict.recorded on this revision
        for v in state['verdicts']:
            if v['revision'] == revision: later[v['milestone']] = v['seq']
        unanswered = sorted(m for (r, m), seq in state['issued_seq'].items() if r == revision and seq > later.get(m, 0))
        from . import verdict
        running = sorted({r.get('milestone') for r in verdict.live_runs(conn, task_id, revision)})
        workflow_holds = None
        from . import namespaces
        if namespaces.has_capability(state, 'sequential-engine'):
            from . import finding_scope
            workflow_holds = finding_scope.write_scope(ledger, state['selector'], conn)
            workflow_holds['register_seq'] = register_seq(conn, task_id)      # the register generation this export reflects
    # Compare the same approval and register generation without holding a reader while Git runs.
    views = plans.views_for(ledger, contract, state, revision)
    questions = [r['id'] for r in ledger.requests(task_id, pending=True)]
    chosen = policy(ledger)
    root = Path(ledger.state_root).resolve()
    now = dt.datetime.now(dt.timezone.utc)
    standing = bool(contract.get('standing'))
    expires = standing_expiry(state['approved'], contract) if standing else now + dt.timedelta(hours=EXPIRY_HOURS)
    frozen, frozen_read = _frozen_tests(ledger, state['selector'], revision, sha, contract)
    return {'schema_version': 1, 'plan': state['name'], 'anchor': state['selector'],
            **({'workflow_holds': workflow_holds} if workflow_holds is not None else {}),
            **{key: state[key] for key in ('workflow_version', 'capabilities') if key in state},
            'revision': revision, 'plan_sha': sha, 'status': status, **({'closed_by': closed_by} if closed_by else {}),
            'pending_revision': latest if latest != revision else None, 'anchor_task': task_id,
            # what the plan waits for outside the session: a receipt that has no verdict yet, an owner question nobody answered (the Stop hook lets go)
            'waiting': {'receipt_without_verdict': unanswered, 'open_questions': questions, 'run_in_progress': running},
            'mode': chosen.get('mode', 'log'), 'title': contract['title'], 'output': contract['output'],
            'owned': contract['scope']['owned'], 'non_goals': contract['non_goals'],
            # LINTTEST (option canh-bao-va-chan): the test files of HEAD that owned covers, taken now (the hook compares names, it never runs git);
            # [] when the contract grants authority {edit, edit_tests}. A copy exported before this change has no key and is judged as before.
            # BAOVETEST: frozen_tests_unknown (only when true) says git could not be read, so the empty list means "not known", not "no test"
            # frozen_tests_state: how HEAD was read; only 'ok' and 'no_commit' let the next export of this revision keep the list
            'frozen_tests': frozen, **({'frozen_tests_state': frozen_read} if frozen_read else {}),
            **({'frozen_tests_unknown': True} if frozen_read == 'error' else {}),
            'bash_deny': list(DEFAULT_BASH_DENY) + list(chosen.get('bash_deny', [])),
            'protected': list(DEFAULT_PROTECTED) + [str(root / 'plans'), str(root)] + [str(Path.home() / '.claude' / n) for n in DEFAULT_GUARDED_HOME],
            # BONHO (B1): no memory folder; the hook judges it at every call. DONRAC47: and the plan's own scratch folder, so trial files may be written there
            'scratch': scratch_places(ledger.project) + _plan_folder(ledger.project, root, task_id, state['name']),
            'budget': contract['budget'], 'attention': contract['attention'],
            # last_result / runs / repairs_left: the Stop hook tells a milestone that waits for the owner from one the session can move (B6)
            'milestones': [{'id': v['id'], 'title': v['title'], 'state': v['state'], 'verifier': v['verifier'], 'runs': v.get('runs'),
                            'repairs_left': v.get('repairs_left'), 'last_result': (v.get('last_verdict') or {}).get('result')} for v in views],
            'prompt_keywords': chosen.get('prompt_keywords', DEFAULT_KEYWORDS), 'project': str(Path(ledger.project).resolve()),
            'state_root': str(root), 'exported_at': utcnow(), 'expires': expires.isoformat(), **({'standing': True} if standing else {})}


def standing_expiry(approved, contract):
    """GSDP-A (D6): a standing plan expires at the owner's approval (the time in the plan.approved row of the ledger) + budget.time minutes. It is read
    from the ledger on every export, so a re-export (verdict, hook export, owner enforce, a session start) never extends it; only a new approval does."""
    stamp = approved.get('at') or approved.get('recorded_at')
    at = dt.datetime.fromisoformat(str(stamp))
    if at.tzinfo is None: at = at.replace(tzinfo=dt.timezone.utc)
    return at + dt.timedelta(minutes=int(contract['budget']['time']))


ENFORCING = ('approved', 'stopped_with_report', 'closed')       # the statuses hook_cli.judge_call enforces
RELEASED_BY = 'owner_close'                                     # DONGVIEC (option dong-bo-giam-sat): = plan.CLOSED_BY_OWNER


def released(document):
    """DONGVIEC, option dong-bo-giam-sat: True for an active plan the owner closed with `owner close` (status closed, closed_by owner_close):
    the hooks stop governing it, as for an accepted plan. A plan closed by a stop answer has no closed_by and stays enforced as before."""
    return isinstance(document, dict) and document.get('status') == 'closed' and document.get('closed_by') == RELEASED_BY


def holds(document):
    """The hooks enforce this active plan: its status is one of ENFORCING and the owner has not released it with `owner close`."""
    return isinstance(document, dict) and document.get('status') in ENFORCING and not released(document)


def finished(document, project, state_root):
    """BANXUAT (option doctor-va-tu-lanh): True only when the ledger says this very plan (its anchor AND its plan_sha) was accepted, or closed by the
    owner with `owner close`. The hook asks this about an EXPIRED export only, so that a file an older runtime never rewrote does not lock the
    repository. `state_root` is the one the HOOK uses for this project (its --state-root, else config.json, the registry, the default): the file may not
    choose the ledger that releases it. The ledger is opened read-only and nothing is written. Anything else is False and the hook blocks as before: no
    anchor or sha in the file, a file of another project or another state root, a ledger that cannot be read, a plan still open, closed by a stop
    answer, or another revision."""
    try:
        anchor, sha, named = document.get('anchor'), document.get('plan_sha'), document.get('state_root')
        if not (anchor and sha and named and state_root): return False
        folder = os.path.normcase(str(Path(project).resolve()))
        if os.path.normcase(str(Path(document['project']).resolve())) != folder: return False
        if os.path.normcase(str(Path(named).resolve())) != os.path.normcase(str(Path(state_root).resolve())): return False
        from ..specs import digest
        from . import plan as plans
        from .report import _Reader
        reader = _Reader(state_root, digest(folder), folder)
        with reader.transaction() as conn:
            state = plans.derive(reader, conn, anchor)
        if state is None: return False
        if state['status'] == 'accepted': return state['accepted'].get('sha') == sha
        if state['status'] != 'closed': return False
        closed = state.get('closed') or {}
        return closed.get('closed_by') == plans.CLOSED_BY_OWNER and (state['approved'] or {}).get('sha') == sha
    except Exception:                   # noqa: BLE001 - unknown stays enforced
        return False


def _same(document, copy):
    if document.get('anchor') and copy.get('anchor'): return document['anchor'] == copy['anchor']
    return bool(document.get('plan')) and copy.get('plan') == document.get('plan')    # a copy from an old build has no anchor (review of dev25, P3-4)


def governing_copy(ledger):
    """The active plan the hooks of this project follow now, as a dict, chosen as hook_cli.govern chooses it: the newest state-root copy that names
    this project (hook_cli.state_copy; the hooks follow it when the project copy is missing, unreadable or different), else the project copy. None
    when there is none; {'unreadable': reason} when the copy that governs cannot be read."""
    from .hook_cli import state_copy
    path = state_copy(ledger.state_root, ledger.project)
    if path is None:
        path = project_file(ledger.project)
        if not path.exists(): return None
    try:
        value = json.loads(Path(path).read_text(encoding='utf-8-sig'))
        if not isinstance(value, dict) or not (value.get('anchor') or value.get('plan')): raise ValueError('no plan named')
        return value
    except (OSError, ValueError) as error:
        return {'unreadable': f'{path}: {type(error).__name__}: {error}'}


def _still_enforcing(ledger, copy):
    """True when the ledger says the governing plan still holds the project (approved, stopped_with_report, closed); also when that cannot be read
    (closed when unknown). False when the ledger has it accepted, or does not know it (never approved)."""
    if copy.get('unreadable'): return True
    try:
        here = ledger
        if copy.get('state_root') and os.path.normcase(str(Path(copy['state_root']).resolve())) != os.path.normcase(str(Path(ledger.state_root).resolve())):
            from ..ledger import Ledger
            here = Ledger(ledger.project, copy['state_root'])
        now = build(here, copy.get('anchor') or copy.get('plan'))
    except Exception:                   # noqa: BLE001 - unknown is enforcing
        return True
    return now is not None and holds(now)


def switch_refusal(ledger, document, take_over=False):
    """dev25 (review Fable 5.2, P1-2): the one rule of every write of the hooks' file. None when `document` may become what the hooks follow, else
    the reason. Allowed: no plan governs the project yet; the same plan is refreshed (an accepted one included: the file then says what is true);
    the owner switches (`take_over`: plan approve and hook mode, both behind require_owner); or the governing plan no longer holds the project (the
    ledger has it accepted) and the new one does, so the switch only makes the hooks stricter. Anything else is the owner's, whoever runs it
    (owner 12/11, option B): `hook export`, `plan amend` or `verdict run` of another plan never puts it in place of the one that is enforced."""
    if take_over: return None
    copy = governing_copy(ledger)
    if copy is None or (not copy.get('unreadable') and _same(document, copy)): return None
    if not _still_enforcing(ledger, copy) and holds(document): return None
    current = 'an unreadable active plan (' + copy['unreadable'] + ')' if copy.get('unreadable') else f"plan {copy.get('plan')} ({copy.get('status')})"
    return (f"Plan {document.get('plan')} is not the plan the hooks of this project follow: {current} governs it and still holds it. Only the owner "
            f"switches the governing plan: hook mode enforce --plan {document.get('plan')} --by owner (scripts/owner/enforce.ps1), or plan approve.")


def export(ledger, name, take_over=False, strict=False):
    """Write the active plan for the hooks. Never raises (unless `strict`): an approval or a verdict that is already in the ledger must not fail
    because a file could not be written (the hooks then see a missing or stale file and say so). dev25: a plan that may not become the governing
    one (switch_refusal) is not written at all; `strict` (the `hook export` verb) raises that reason instead of returning None."""
    try:
        document = build(ledger, name)
        if document is None: return None
        refusal = switch_refusal(ledger, document, take_over)
        if refusal:
            if strict: raise LedgerError(refusal)
            print('warning: active-plan.json not exported: ' + refusal, file=sys.stderr)
            return None
        from . import namespaces
        _write(namespaces.active_file(ledger, document['anchor']), document)
        _write(project_file(ledger.project), document)
        return document
    except (OSError, LedgerError, ValueError) as error:
        if strict: raise
        print(f'warning: active-plan.json not exported: {type(error).__name__}: {error}', file=sys.stderr)
        return None
