"""BANDUYET: the owner approves a revision by typing the approval words in the Claude chat.

Claude then runs `onecrew owner approve <plan> --revision N --reference "<words>"`; the PreToolUse hook answers "ask" (the app shows Allow) and
writes an "asked" record (hook_cli.write_asked_record). owner_cli sends the verb here when the process is an AI session. Before anything is
written this module requires, in this order: the asked record of this session, plan, revision and words, at most 15 minutes old; the words as a
whole turn the owner typed in this session's transcript (turnOrigin human), at most 15 minutes old; an ask rule and no allow rule for the verb in
the Claude settings; the read-only checks of an approval (latest revision, step 0, one option, env_inputs shas, tracked files, doctor). Then it
records the approval and switches the hook to enforce, the only exemption of an AI session from the owner guard (ownership).

Not a security boundary, said plainly: an environment variable, a transcript and a file under the state root are claims. The Allow box is the main
gate; the other checks keep words that the owner did not type, and an approval the owner was not asked for, out of the ledger.
"""
import contextlib
import datetime as dt
import hashlib
import io
import json
import os
import re
import subprocess
from pathlib import Path

from ..ledger import LedgerError
from . import hook_cli, ownership, where

WINDOW = 15 * 60          # seconds an asked record and a typed turn stay usable
SKEW = 60                 # seconds a time may lie in the future (two clocks, rounding)
WORDS_MAX = 500           # the limit of a reference (plan.approve)
REMINDER = re.compile(r'\A\s*<system-reminder>.*?</system-reminder>', re.S)
ALLOWS = re.compile(r'owner[^)]*approve', re.I)        # `owner --human approve` too


class Refused(Exception):
    pass


def _option(glob, name):
    for index, word in enumerate(glob):
        if word == name and index + 1 < len(glob): return glob[index + 1]
        if word.startswith(name + '='): return word.split('=', 1)[1]
    return None


def _recent(text):
    """True when the ISO time `text` lies inside the window that ends now."""
    try:
        at = dt.datetime.fromisoformat(str(text).replace('Z', '+00:00'))
        age = (dt.datetime.fromisoformat(hook_cli.now()) - at).total_seconds()      # the clock the hook stamps the asked record with
    except (ValueError, TypeError):
        return False
    return -SKEW <= age <= WINDOW


def check_asked(state, session, plan, revision, words):
    wanted = (session, plan, revision, hook_cli.words_sha256(words))
    for path in (Path(state) / hook_cli.ASKED).glob('*.json'):
        try:
            record = json.loads(path.read_text(encoding='utf-8'))
            found = (record['session_id'], record['plan'], record['revision'], record['words_sha256'])
        except (OSError, ValueError, KeyError, TypeError):
            continue
        if found == wanted and _recent(record.get('time')): return
    raise Refused(f'no "asked" record of the OneCrew hook for this session, plan {plan}, revision {revision} and these words within the last '
                  '15 minutes: the command runs as one single command, under a hook that asks (onecrew init)')


def typed_words(content):
    """The text of a user turn without the leading system-reminder blocks and outer white space; None for a turn that is not typed text."""
    if isinstance(content, list):
        if not all(isinstance(block, dict) and block.get('type') in ('text', 'image', 'document') for block in content): return None
        content = '\n'.join(str(block.get('text', '')) for block in content if block.get('type') == 'text')
    if not isinstance(content, str): return None
    text = content.replace('\r\n', '\n')
    while True:
        found = REMINDER.match(text)
        if not found: return text.strip()
        text = text[found.end():]


def transcripts(session):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,127}', session): return []
    return [path for folder in hook_cli.claude_folders() for path in (folder / 'projects').glob(f'*/{session}.jsonl')]


def check_words(session, words):
    """The words are a whole turn the owner typed in this session within the window: type user, turnOrigin human, not a meta turn. A turn of
    another session, of a background task, of a scheduled wake-up or of the app is not the owner's."""
    wanted = words.replace('\r\n', '\n').strip()
    files = transcripts(session)
    if not files: raise Refused(f'no transcript of this session ({session or "no CLAUDE_CODE_SESSION_ID"}.jsonl) under the Claude folder')
    for path in files:
        with open(path, encoding='utf-8', errors='replace') as handle:
            for line in handle:
                if '"turnOrigin"' not in line: continue
                try:
                    entry = json.loads(line)
                    if (entry.get('type') != 'user' or entry.get('turnOrigin') != 'human' or entry.get('isMeta') or entry.get('isSidechain')
                            or entry.get('wakeupSource') or entry.get('sessionId') != session or not _recent(entry.get('timestamp'))):
                        continue
                    if typed_words((entry.get('message') or {}).get('content')) == wanted: return
                except (ValueError, AttributeError):
                    continue
    raise Refused('the words are not a turn the owner typed in this session within the last 15 minutes (the whole turn, word for word, as the '
                  'transcript holds it with turnOrigin human): the owner types the approval words alone, then the command runs')


def check_settings(project):
    """An ask rule for the verb is in the settings that apply (user, project, local, CLAUDE_CONFIG_DIR; for a linked git worktree also the .claude of its
    main checkout) and no file there allows it by name."""
    folders = list(hook_cli.claude_folders())
    for start in (project, Path.cwd(), os.environ.get('CLAUDE_PROJECT_DIR')):
        if not start: continue
        folders.append((where.git_root(start) or Path(start)) / '.claude')
        main = where.linked_main(start)
        if main is not None: folders.append(main / '.claude')
    asked = False
    for folder in dict.fromkeys(Path(f).resolve() for f in folders):
        for name in ('settings.json', 'settings.local.json'):
            path = folder / name
            if not path.is_file(): continue
            try:
                permissions = json.loads(path.read_text(encoding='utf-8-sig')).get('permissions') or {}
                allow, ask = list(permissions.get('allow') or []), list(permissions.get('ask') or [])
            except (OSError, ValueError, AttributeError, TypeError) as error:
                raise Refused(f'the settings file {path} cannot be read ({type(error).__name__}), so its allow rules are unknown') from error
            if any(ALLOWS.search(str(rule)) for rule in allow):
                raise Refused(f'{path} holds an allow rule naming owner approve: remove it, an approval is always asked')
            asked = asked or any(rule in ask for rule in hook_cli.ask_rules())
    if not asked:
        raise Refused('no settings file holds the ask rule for owner approve (' + ', '.join(hook_cli.ask_rules()) + '): run onecrew init')


def read_plan(ledger, name, revision):
    """(state, contract, sha, closed unknowns, proposal check) of the latest revision `revision`, read only; the reads of plan.approve in its order."""
    from . import plan as plans, root_writer, solution_link, step0
    plans.check_assignment_view(ledger, name, revision)
    with ledger.transaction() as conn:
        if conn is None: raise Refused(f'there is no ledger in {ledger.state_root}')
        state = plans.anchor_events(ledger, conn, name)
        if state['status'] == 'closed': raise Refused('the root is closed')
        if revision != state['latest']: raise Refused(f'only the latest revision ({state["latest"]}) can be approved, not revision {revision}')
        contract, sha = plans.load(ledger, state, revision)
        closed = step0.closed_events(conn, state['task_id'])
        unsupported = plans._inputs_unsupported(state, contract)
        if unsupported: raise Refused(unsupported)
        solution_link.validate_root(ledger, conn, state, contract, sha, revision)
        proposal = step0.latest_proposal_check(conn, state['task_id'], revision)
        root_writer.check_approval(ledger, conn, state, contract)
    return state, contract, sha, closed, proposal


def chosen_option(contract, words, given):
    ids = [str(item['id']) for item in (contract.get('options') or {}).get('items') or ()]
    if not ids: return given
    named = [i for i in ids if re.search(r'(?<![\w-])' + re.escape(i) + r'(?![\w-])', words)]
    if len(named) != 1 or given not in (None, named[0]):
        raise Refused(f'the plan has the options {", ".join(ids)}: the words must name exactly one of them (and --choose, when given, that one)')
    return named[0]


def check_step0(ledger, name, revision, contract, sha, state, closed, proposal, choose):
    """The step 0 gate as plan.approve judges it, preconditions included, with nothing recorded."""
    from . import step0
    written_by = state['revisions'][revision].get('content_author') or state['revisions'][revision].get('author')
    verdict = step0.evaluate(ledger, name, revision, sha, contract, closed, choose, run=False, author=written_by,
                             advice=state['advice'].get(revision), proposal_check=proposal)
    reasons = list(verdict['reasons'])
    for pre in contract['preconditions']:
        result = step0.run_precondition(ledger, pre)
        if not result['ok']: reasons.append(('precondition_red', f'precondition {result["id"]} is red: {result["detail"]}'))
    if reasons: raise Refused('step 0 is not done: ' + '; '.join(f'[{code}] {text}' for code, text in reasons))


def check_env_inputs(project, contract):
    """A sha256 a milestone title pins is the sha256 of one of the files its command declares in env_inputs."""
    for milestone in contract['milestones']:
        config = milestone['verifier'].get('config') or {}
        files = config.get('env_inputs') if milestone['verifier']['type'] == 'command' else None
        if not files: continue
        pinned = re.findall(r'(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])', milestone['title'])
        if not pinned: continue
        found = set()
        for name in files:
            path = Path(name) if Path(name).is_absolute() else Path(project) / name
            if not path.is_file(): raise Refused(f'env_inputs of milestone {milestone["id"]}: {name} is not a file, so its sha cannot be checked')
            found.add(hashlib.sha256(path.read_bytes()).hexdigest())
        wrong = [sha for sha in pinned if sha not in found]
        if wrong:
            raise Refused(f'the title of milestone {milestone["id"]} pins sha256 {wrong[0]}, which is not the sha256 of its env_inputs file')


def check_tracked(project):
    try:
        done = subprocess.run(['git', '-C', str(project), '--no-optional-locks', 'status', '--porcelain', '--untracked-files=no'], capture_output=True, text=True,
                              encoding='utf-8', errors='replace', timeout=120)
    except (OSError, subprocess.SubprocessError) as error:
        raise Refused(f'git status cannot run in {project} ({type(error).__name__})') from error
    if done.returncode != 0: raise Refused(f'git status fails in {project}: {done.stderr.strip()[:300]}')
    changed = done.stdout.splitlines()
    if changed: raise Refused(f'{len(changed)} tracked file(s) are modified (git status): ' + ', '.join(line[3:] for line in changed[:5]))


def check_doctor(project, state):
    """The doctor lines; refused on any FAIL and without the PASS line of the hook."""
    from . import install
    lines = install.doctor_facts(project, state, claude=None)
    failed = [f'{name}: {detail}' for level, name, detail in lines if level == 'FAIL']
    if failed: raise Refused('doctor has FAIL lines: ' + '; '.join(failed[:3]))
    hook = install.t('doctor.hook')
    if not any(level == 'PASS' and name == hook for level, name, _ in lines):
        raise Refused('doctor has no PASS line for the hook: ' + '; '.join(f'{level} {detail}' for level, name, detail in lines if name == hook))
    return lines


def _captured(run, argv):
    """(exit code, the JSON object a command printed or {'error': its output})."""
    output = io.StringIO()
    with contextlib.redirect_stdout(output): code = run(argv)
    try:
        value = json.loads(output.getvalue())
    except ValueError:
        value = None
    return code, value if isinstance(value, dict) else {'error': output.getvalue().strip()[:2000]}


def _approve(glob, parsed):
    from . import hook_cli as hooks, install, lint, plan_cli
    from .owner_cli import translate
    if ownership.declared_ai_actor() or ownership.started_by_check():
        raise Refused('a process that declares another actor, or that a OneCrew check started, never approves')
    name, revision, words = parsed.plan, parsed.revision, parsed.reference
    if revision is None: raise Refused('--revision N is required')
    if parsed.tick or parsed.estimate_file: raise Refused('--tick and --estimate-file are not part of an approval in chat')
    if not words.strip() or len(words) > WORDS_MAX: raise Refused(f'the words are empty or longer than {WORDS_MAX} characters')
    project = Path(_option(glob, '--project') or Path.cwd()).resolve()
    state_root = Path(where.state_root_for(project, _option(glob, '--state-root')) or where.default_state_root()).resolve()
    session = os.environ.get('CLAUDE_CODE_SESSION_ID') or ''
    check_asked(state_root, session, name, revision, words)
    check_words(session, words)
    check_settings(project)
    ledger = lint.ReadOnlyLedger(project, state_root)
    state, contract, sha, closed, proposal = read_plan(ledger, name, revision)
    choose = chosen_option(contract, words, parsed.choose)
    check_step0(ledger, name, revision, contract, sha, state, closed, proposal, choose)
    check_env_inputs(project, contract)
    check_tracked(project)
    check_doctor(project, state_root)
    # the checks above can take minutes (preconditions): what the owner was asked about is read again right before the write
    check_asked(state_root, session, name, revision, words)
    check_words(session, words)
    if read_plan(ledger, name, revision)[2] != sha: raise Refused('the plan changed while it was being checked')
    check_tracked(project)
    argv = translate(type(parsed)(**dict(vars(parsed), choose=choose)))[1]
    with ownership.chat_approval_exemption():
        code, result = _captured(plan_cli.main, glob + argv)
        if code != 0 or result.get('error'):
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return code or 2
        # The approval is recorded. Nothing below is a refusal of it: a step that fails is a warning of a command that succeeded.
        try:
            enforce_code, enforced = _captured(hooks.main, glob + ['hook', 'mode', 'enforce', '--by', 'owner', '--plan', name, '--reference', words])
        except Exception as error:                     # noqa: BLE001 - reported below, never as "nothing was approved"
            enforce_code, enforced = 2, {'error': f'{type(error).__name__}: {error}'}
    report = [f'hook mode: {enforced.get("mode")} ({name} revision {revision})']
    try:
        report += [f'{level} {label}: {detail}' for level, label, detail in install.doctor_facts(project, state_root, claude=None)]
    except Exception as error:                         # noqa: BLE001 - the same: the approval stands
        report.append(f'doctor cannot run: {type(error).__name__}: {error}')
    result['chat_approval'] = {'chosen': choose, 'enforce': enforced, 'report': report}
    if enforce_code != 0 or enforced.get('exported') is not True:
        result['warning'] = (f'the approval of {name} revision {revision} IS recorded, but the hook was NOT switched to enforce: '
                             f'{enforced.get("error")}. The owner switches it in a terminal of their own: onecrew owner enforce {name} '
                             '--mode enforce')
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def approve(glob, parsed):
    """`owner approve` of an AI session: `glob` the global options given before `owner`, `parsed` the arguments of owner_cli."""
    try:
        return _approve(list(glob), parsed)
    except (Refused, LedgerError, ValueError, KeyError, OSError) as error:
        cause = str(error) if isinstance(error, (Refused, LedgerError)) else f'{type(error).__name__}: {error}'
        marked = any(name in os.environ for name in ownership.AI_MARKERS)
        why = ownership.why() if marked else 'this process runs inside an AI tool session'
        print(json.dumps({'error': f'owner approve refused: {why}. Approving in chat needs this: {cause}. Nothing was approved; the owner can also '
                                   'run the command in a terminal of their own.', 'type': 'LedgerError'}, ensure_ascii=False))
        return 2
