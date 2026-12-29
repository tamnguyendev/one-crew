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
import time
import unicodedata
from pathlib import Path

from ..ledger import LedgerError
from . import approval_card, hook_cli, ownership, where

WINDOW = 15 * 60          # seconds an asked record and a typed turn stay usable
SKEW = 60                 # seconds a time may lie in the future (two clocks, rounding)
WORDS_MAX = 500           # the limit of a reference (plan.approve)
REMINDER = re.compile(r'\A\s*<system-reminder>.*?</system-reminder>', re.S)
ALLOWS = re.compile(r'owner[^)]*approve', re.I)        # `owner --human approve` too
READY_WINDOW = WINDOW     # seconds a ready record of an approval card stays usable
BOX_WINDOW = 24 * 3600    # seconds the plan box of Claude Code may stay open
CALL_POLL = 0.1           # seconds between two looks for the line of a plan-box call
GROUPS = {'output': 'đầu ra', 'items': 'mục', 'scope': 'phạm vi', 'non_goals': 'không làm', 'milestones': 'mốc', 'decisions': 'quyết định', 'presentation': 'trình bày', 'budget': 'ngân sách', 'authority': 'quyền', 'assignment': 'giao việc', 'preconditions': 'điều kiện', 'options': 'phương án', 'understanding': 'hiểu việc'}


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


# a side is words (V2=lead, V2 theo cố vấn); the old letters are still caught, so they are refused and never read as a plan option
SIDE = re.compile(r'(?<![\w-])([Vv]\d+)(?:(?:\s*[=:]\s*|\s+)([AaBb])|(?:\s*[=:]\s*(?:[Tt]heo[\s_-]+)?|\s+[Tt]heo[\s_-]+)'
                  r'((?i:lead|cố[\s_-]*vấn|co[\s_-]*van|advisor)))(?:@([0-9A-Fa-f]{6}))?(?![\w-])')


def side_form(text):
    """'v2=Theo Lead@1F2E3D' as 'V2=lead@1f2e3d'."""
    from . import plan_rounds
    head, at, pin = str(text).partition('@')
    code, equals, side = head.partition('=')
    return code.strip().upper() + equals + (plan_rounds.way(side) if equals else '') + at + pin.lower()


SIDE_WORD = re.compile(r'(?<!\w)(?:lead|cố[\s_-]*vấn|co[\s_-]*van|advisor|covan)(?!\w)')


# "theo cố vấn" tied to no code: a wish to follow the advisor, which approves nothing
ADVISED = re.compile(r'(?<!\w)(?:theo|chọn|chon|nghe|follow|take)\s+(?:(?:ý|y|kiến|kien|the)\s+)*(?:cố[\s_-]*vấn|co[\s_-]*van|advisor|covan)(?!\w)')


# A pick counts only in words this list allows, so a wording nobody thought of is asked again, never taken. A part (between commas or colons) of a
# sentence that holds a pick is either picks, each at the start of the part or after a choice word or another pick, or plain approval words.
_PICK = '\x01'
_CHOICE = r'(?:chọn|chon|duyệt|duyet|đồng ý cho|đồng ý|dong y|và|va|choose|approve|and)'
_PICKS = re.compile(rf'(?:(?:ok|oke|okay) )?(?:(?:tôi|toi) (?={_CHOICE} ))?(?:{_CHOICE} )*{_PICK}(?: (?:{_CHOICE} )*{_PICK})*(?: (?:nhé|nhe|nha|ạ|đi|di|luôn|luon|ok|oke|okay))*')
# "rồi" only closes one of these at the end ("duyệt rồi"): before a verb it puts the approval off ("kế hoạch được rồi tôi duyệt"), and "toi roi" is
# "tôi rối" as well. "minh" without marks is also a name. "vâng" stands alone only: "toi vang" reads "tôi vắng" too.
_DONE = r'(?:đã duyệt|da duyet|duyệt|duyet|chọn|chon|đồng ý|dong y|được|duoc) (?:rồi|roi)(?=(?: (?:nhé|nhe|nha|ạ))*$)'
_APPROVAL = re.compile(rf'(?:vâng|vang)(?: ạ)?|(?:(?:{_DONE}|ok|oke|okay|đồng ý|dong y|duyệt|duyet|chọn|chon|approve|approved|yes|tôi|toi|mình|được|duoc|bản này|ban nay|'
                       r'kế hoạch|ke hoach|đã duyệt|da duyet|nhé|nhe|nha|ạ|luôn|luon|cảm ơn|cam on|thanks)(?: |$))+')


# an option of the plan beside a pick ("chọn A, V1 theo lead"): the id as the contract writes it, after a choice word; a bare "A" may be an "À"
_OPTION = '\x02'
_CHOSEN = re.compile(rf'(?!{_OPTION})(?:(?:ok|oke|okay) )?(?:(?:tôi|toi|mình) )?(?:{_CHOICE} )*(?:(?:phương án|phuong an) )?{_OPTION}(?: (?:nhé|nhe|nha|ạ|đi|di|luôn|luon))*')
# "V1, V2 theo lead", "V1 và V2 theo lead": bare codes alone at the start of a sentence share the "theo lead" of the last one
_GROUP = re.compile(r'(?<![^.;!\n\u2026])\s*((?:v\d+(?:[ \t]*,[ \t]*|[ \t]+(?:và|va|and)[ \t]+))+)(?=v\d+[ \t]+theo[ \t]+lead(?![\w@-]))', re.I)


def grouped(text):
    """The codes a shared "theo lead" covers besides the one it follows."""
    return [code.upper() for m in _GROUP.finditer(text) for code in re.findall(r'[Vv]\d+', m[1])]


def example(codes, options=(), choose=None, hint=lambda code: ''):
    """The line a refusal shows: typed as it is, it is taken."""
    parts = [f'chọn {choose if choose in options else options[0]}'] if options else []
    return '"' + (', '.join(parts + [f'{code} theo lead{hint(code)}' for code in codes]) or 'duyệt') + '."'


def unclear_pick(words, picks, options=()):
    """'' when every code of `picks` is a clear choice in the words; else the sentence that is not understood, as the owner typed it (the whole
    words when both sides are chosen for one code). Every sentence is picks, the choice of an option or plain approval words: whether another wording takes the pick back,
    waits or is an order about other work is not guessed."""
    text = unicodedata.normalize('NFC', words)
    typed = [m[0] for m in SIDE.finditer(text)]
    used = 0
    for sentence in re.split(r'[.;!\n\u2026]+', SIDE.sub(f' {_PICK} ', text)):
        low = sentence
        if options: low = re.sub(rf'(?<![\w-])(?:{"|".join(map(re.escape, options))})(?![\w-])', _OPTION, low)
        low = low.lower()
        if _PICK in low and typed[used].lower().split()[1:] == ['theo', 'lead']:
            low = re.sub(rf'^\s*(?:v\d+(?:\s*,\s*|\s+(?:và|va|and)\s+))+(?={_PICK})', '', low)
        parts = [p for p in (' '.join(part.split()) for part in re.split(r'[,:]', low)) if p]
        if not all((_PICKS if _PICK in p else _CHOSEN if _OPTION in p else _APPROVAL).fullmatch(p) for p in parts):
            for pick in typed[used:used + sentence.count(_PICK)]: sentence = sentence.replace(_PICK, pick, 1)
            return ' '.join(sentence.split())
        used += sentence.count(_PICK)
    said = {side_form(f'{m[1]}={m[2] or m[3]}') for m in SIDE.finditer(text)} | {f'{code}=lead' for code in grouped(text)}
    return ' '.join(text.split()) if any(sum(1 for side in said if side.startswith(code + '=')) > 1 for code in picks) else ''


def word_sides(words, given, disputed=None, options=(), line=None):
    """VONGCOVAN: the sides the owner typed (V2=lead or V2 theo cố vấn); a --side of the command must be among them.
    `disputed` = the codes that are asked now (None: every code): words that do not clearly pick one of them, and words that choose on a
    code that is not asked, are refused, never guessed and never dropped."""
    text = unicodedata.normalize('NFC', words)
    found = SIDE.findall(text) + [(code, '', 'lead', '') for code in grouped(text)]
    picks = {code.upper() for code, *_ in found}
    if disputed is not None:
        asked = set(disputed) | {side_form(s).partition('=')[0] for s in given or ()}
        outside = picks - asked
        if len(SIDE_WORD.findall(text.lower())) > sum(1 for m in SIDE.finditer(text) if m[3]):        # "V2 thì theo cố vấn" names no pick
            outside |= {code.upper() for code in re.findall(r'(?<![\w-])[Vv]\d+(?![\w-])', text)} - asked
        if outside:
            raise Refused(f'your words choose on {", ".join(sorted(outside))}, which is not a question asked now (asked: '
                          f'{", ".join(sorted(disputed)) or "none"}), so nothing is chosen and nothing is approved: read plan present again and '
                          'type your words for the codes it asks')
        picks &= asked
    unclear = unclear_pick(words, picks, options) if picks else ''
    if unclear:
        raise Refused(f'your words do not clearly pick a side for {", ".join(sorted(picks))}; not understood: "{unclear[:200]}". Type each pick as a sentence or comma part of its '
                      f'own, for example {line or example(sorted(disputed or picks), options)}. In that sentence write only picks and '
                      'approval words (chọn, duyệt, đồng ý, và), each code with its own side, no question and no other mention of the lead or the advisor; an '
                      'order about other work goes in a message of its own')
    if disputed is not None and ADVISED.search(SIDE.sub(' ', text).lower()):
        raise Refused(f'your words follow the advisor without naming a code (asked: {", ".join(sorted(disputed)) or "none"}), so nothing is chosen '
                      'and nothing is approved: following the advisor means the plan changes first; to approve, type your words without it')
    typed = [side_form(f'{code}={letter or word}' + (f'@{pin}' if pin else '')) for code, letter, word, pin in found]
    if any(side_form(s) not in typed for s in given or ()): raise Refused('a --side that your words do not say: type it in words')
    return sorted(set(typed))


def every_code(sides, disputed, line=None):
    """An approval needs a pick for each code that is asked: said here, so the first refusal already says what to type."""
    missing = [c for c in disputed if not any(s.startswith(c + '=') for s in sides)]
    if missing:
        raise Refused(f'your words pick no side for {", ".join(missing)}: type a pick for each code, for example {line or example(disputed)}')


def owner_words(contract, state, revision, words, side, choose):
    """What _approve reads in the words: (sides, option). A refusal shows one line for this plan that is taken as it is."""
    from . import plan_rounds                       # VONGCOVAN: a side of an open disagreement is never read as a plan option
    disputed = [r['code'] for r in plan_rounds.open_sides(state, revision)]
    options = [str(item['id']) for item in (contract.get('options') or {}).get('items') or ()]
    named = [i for i in options if re.search(r'(?<![\w-])' + re.escape(i) + r'(?![\w-])', words)]
    line = example(disputed, options, choose or (named[0] if len(named) == 1 else None), lambda code: plan_rounds.side_hint(state, revision, code))
    try:
        sides = word_sides(words, [side_form(s) for s in side or ()], disputed, options, line)     # a pick on a code that is not asked is refused there
        every_code(sides, disputed, line)
        stale = [c for c in disputed if plan_rounds.side_hint(state, revision, c)
                 and not any(x.startswith(c + '=') and x.endswith(plan_rounds.side_hint(state, revision, c)) for x in sides)]
        if stale: raise Refused(f'the words of {", ".join(stale)} changed since an earlier page: read plan present again before you choose; the six characters after @ say which words you read')
        rest = SIDE.sub(lambda m: ' ' if m[1].upper() in disputed else m[0], unicodedata.normalize('NFC', words))
        return sides, chosen_option(contract, rest, choose)
    except Refused as error:
        said = str(error) if line in str(error) else f'{str(error).rstrip(".")}. Typed as it is, this line is taken: {line}'
        if disputed or len(options) > 1: said = said.removesuffix('.') + '. It shows how to type, not what to choose: another option, or theo cố vấn (which approves nothing), is typed the same way'
        raise Refused(said) from error


def check_step0(ledger, name, revision, contract, sha, state, closed, proposal, choose, commands=True):
    """The step 0 gate as plan.approve judges it, preconditions included, with nothing recorded. commands=False leaves out the preconditions that
    hold an argv."""
    from . import step0
    written_by = state['revisions'][revision].get('content_author') or state['revisions'][revision].get('author')
    verdict = step0.evaluate(ledger, name, revision, sha, contract, closed, choose, run=False, author=written_by,
                             advice=state['advice'].get(revision), proposal_check=proposal)
    reasons = list(verdict['reasons'])
    for pre in contract['preconditions']:
        if not commands and 'argv' in pre['args']: continue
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


def git_head(project):
    """The commit HEAD names in `project` (a 40/64-hex string), or '' when git cannot tell (no commit, git missing): read only."""
    try:
        done = subprocess.run(['git', '-C', str(project), '--no-optional-locks', 'rev-parse', '--verify', '-q', 'HEAD'], capture_output=True, text=True,
                              encoding='utf-8', errors='replace', timeout=60)
    except (OSError, subprocess.SubprocessError):
        return ''
    if done.returncode != 0: return ''
    return done.stdout.strip()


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
    sides, choose = owner_words(contract, state, revision, words, parsed.side, parsed.choose)     # VONGCOVAN: the sides are never read as options
    check_step0(ledger, name, revision, contract, sha, state, closed, proposal, choose)
    check_env_inputs(project, contract)
    check_tracked(project)
    check_doctor(project, state_root)
    # the checks above can take minutes (preconditions): what the owner was asked about is read again right before the write
    check_asked(state_root, session, name, revision, words)
    check_words(session, words)
    if read_plan(ledger, name, revision)[2] != sha: raise Refused('the plan changed while it was being checked')
    check_tracked(project)
    argv = translate(type(parsed)(**dict(vars(parsed), choose=choose, side=sides)))[1]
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


def settings_paths(project, extra=()):
    """The settings.json and settings.local.json that exist in the folders check_settings walks, plus those of the `extra` starting points."""
    folders = list(hook_cli.claude_folders())
    for start in (project, Path.cwd(), os.environ.get('CLAUDE_PROJECT_DIR'), *extra):
        if not start: continue
        folders.append((where.git_root(start) or Path(start)) / '.claude')
        main = where.linked_main(start)
        if main is not None: folders.append(main / '.claude')
    found = []
    for folder in dict.fromkeys(Path(f).resolve() for f in folders):
        for name in ('settings.json', 'settings.local.json'):
            if (folder / name).is_file(): found.append(folder / name)
    return found


def reaches_box(matcher):
    """True when a hook matcher can match the tool ExitPlanMode (no matcher, '*' and an unreadable pattern count as matching)."""
    if not isinstance(matcher, str) or matcher.strip() in ('', '*'): return True
    matcher = matcher.strip()
    try:
        if re.search(matcher, 'ExitPlanMode'): return True     # Claude Code's matcher is not anchored
    except re.error:
        return 'exitplanmode' in matcher.casefold()
    return 'ExitPlanMode' in [part.strip() for part in matcher.split('|')]


def check_box_settings(project, extra=()):
    """No settings file answers the plan box for the owner: no allow rule naming ExitPlanMode, no PermissionRequest hook that reaches it."""
    for path in settings_paths(project, extra):
        try:
            data = json.loads(path.read_text(encoding='utf-8-sig'))
            if not isinstance(data, dict): raise TypeError('the top level is not an object')
        except (OSError, ValueError, TypeError) as error:
            raise Refused(f'the settings file {path} cannot be read ({type(error).__name__}), so its hooks are unknown') from error
        permissions = data.get('permissions')
        allow = permissions.get('allow') if isinstance(permissions, dict) else None
        if any('exitplanmode' in str(rule).casefold() for rule in (allow if isinstance(allow, list) else [])):
            raise Refused(f'{path} holds an allow rule naming ExitPlanMode: it would answer the plan box for the owner; remove it')
        hooks = data.get('hooks')
        entries = hooks.get('PermissionRequest') if isinstance(hooks, dict) else None
        if entries is None: continue
        if not isinstance(entries, list) or any(not isinstance(e, dict) or reaches_box(e.get('matcher')) for e in entries):
            raise Refused(f'{path} holds a PermissionRequest hook whose matcher reaches ExitPlanMode: it could answer the plan box for the owner; remove it')


def ready_path(state_root, name, revision):
    """The one ready record of a plan and revision under the asked folder."""
    return Path(state_root) / hook_cli.ASKED / ('ready-' + hashlib.sha256(f'{name}\0{revision}'.encode('utf-8')).hexdigest()[:32] + '.json')


def read_ready(state_root, name, revision):
    """The ready record of this plan and revision, or None (never an exception)."""
    try:
        record = json.loads(ready_path(state_root, name, revision).read_text(encoding='utf-8'))
    except (OSError, ValueError, TypeError):
        return None
    if isinstance(record, dict) and record.get('kind') == 'ready' and record.get('plan') == name and record.get('revision') == revision: return record
    return None


def box_card(project, state_root, name, revision, choose):
    """Read only: the approval card of a plan revision and what the gates need (nothing is recorded)."""
    from . import lint, plan as plans
    ledger = lint.ReadOnlyLedger(project, state_root)
    state, contract, sha, closed, proposal = read_plan(ledger, name, revision)
    approved = state.get('owner_approved')
    if approved and approved.get('revision') == revision: raise Refused(f'plan {name} revision {revision} is approved already')
    previous = None
    if revision > 1:
        with ledger.transaction() as conn:
            old, _ = plans.load(ledger, state, revision - 1)
            previous = {'revision': revision - 1, 'reason': (state['revisions'].get(revision) or {}).get('reason'),
                        'groups': [GROUPS.get(k, k) for k in sorted(set(contract) | set(old)) if contract.get(k) != old.get(k)]}
    option = None
    for item in (contract.get('options') or {}).get('items') or ():
        if str(item['id']) == choose: option = item.get('summary')
    event = state['advice'].get(revision)
    advice = None if not event else {'model': event.get('model'), 'usable': bool(event.get('usable')) and event.get('sha') in (None, sha),
                                     'objections': sum(1 for a in (event.get('answers') or []) if isinstance(a, dict) and a.get('verdict') == 'objection')}
    if event and 'gaps' in event:
        from onecrew.v2 import plan_rounds
        rounds = plan_rounds.view(state, revision, event)
        advice.update(independence=event.get('independence'), provider=event.get('provider'), gaps=event.get('gaps'), answers=event.get('answers'),
                      round=rounds.get('round'), over_rounds=rounds.get('over_rounds'), responses=rounds.get('responses'),
                      disagreement=rounds.get('disagreement'))
    presentation = contract.get('presentation') or {}
    view = dict(plan=name, revision=revision, sha=sha, project=str(project), state_root=str(state_root), output=contract.get('output') or [],
                owned=(contract.get('scope') or {}).get('owned') or [], non_goals=contract.get('non_goals') or [], risk=presentation.get('risk'),
                previous=previous, choose=choose, option=option, advice=advice,
                commands=[(p['id'], p['args']['argv'], p['args'].get('cwd', '.')) for p in contract['preconditions'] if 'argv' in p['args']])
    from onecrew.v2 import plan_rounds               # VONGCOVAN: what is still open with the advisor, also for a revision nobody reviewed
    note = plan_rounds.card_note(state, revision)
    if note: (advice if event and 'gaps' in event else view)['open_note'] = note
    return dict(card=approval_card.build(view), machinery=approval_card.machinery(view['owned']), ledger=ledger, state=state, contract=contract, sha=sha,
                closed=closed, proposal=proposal)


def _owner_card(glob, parsed):
    if ownership.declared_ai_actor() or ownership.started_by_check():
        raise Refused('a process that declares another actor, or that a OneCrew check started, never makes a card')
    name, revision, choose = parsed.plan, parsed.revision, parsed.choose
    project = Path(_option(glob, '--project') or Path.cwd()).resolve()
    state_root = Path(where.state_root_for(project, _option(glob, '--state-root')) or where.default_state_root()).resolve()
    built = box_card(project, state_root, name, revision, choose)
    from . import plan_rounds
    waiting = plan_rounds.silent(built['state'], revision)
    if waiting: raise Refused('answer_required: the lead has not answered ' + ', '.join(waiting) + f' of the advisor; record the answers first: onecrew plan respond {name}')
    disputed = [r['code'] for r in plan_rounds.open_sides(built['state'], revision)]
    if disputed: raise Refused('lead and advisor still disagree on ' + ', '.join(disputed) + ': the box cannot carry your choice; approve in chat or by command, saying for each code theo lead or theo cố vấn')
    if built['machinery']:
        raise Refused(f'plan {name} edits the approval machinery ({", ".join(built["machinery"][:5])}): it is never approved by the plan box. The owner types '
                      f'their own approval words in the chat, then: onecrew owner approve {name} --revision {revision} --reference <their words> (kế hoạch sửa bộ máy duyệt: chủ gõ lời duyệt của mình)')
    state, contract, sha, closed, proposal = built['state'], built['contract'], built['sha'], built['closed'], built['proposal']
    ids = [str(i['id']) for i in (contract.get('options') or {}).get('items') or ()]
    if ids and choose not in ids: raise Refused(f'the plan has the options {", ".join(ids)}: give --choose with one of them')
    if not ids and choose: raise Refused('the plan has no options: no --choose')
    check_step0(built['ledger'], name, revision, contract, sha, state, closed, proposal, choose, commands=False)     # the card lists them
    check_env_inputs(project, contract)
    check_tracked(project)
    check_doctor(project, state_root)
    check_box_settings(project)
    card = built['card']
    folder = state_root / hook_cli.ASKED
    if not state_root.is_dir(): raise Refused(f'{state_root} is not a folder')
    folder.mkdir(exist_ok=True)
    record = {'kind': 'ready', 'plan': name, 'revision': revision, 'choose': choose, 'contract_sha': sha, 'card_sha': card['card_sha'],
              'project': str(project), 'state_root': str(state_root), 'time': hook_cli.now()}
    temporary = folder / f'.ready-{os.getpid()}-{os.urandom(4).hex()}.tmp'
    try:
        temporary.write_text(json.dumps(record, ensure_ascii=False), encoding='utf-8')
        os.replace(temporary, ready_path(state_root, name, revision))
    except BaseException:
        with contextlib.suppress(OSError): temporary.unlink()
        raise
    print(card['text'], end='')
    return 0


def owner_card(glob, parsed):
    """`owner card` (DUYETALLOW): read only; the approval card of the plan box and one ready record."""
    try:
        return _owner_card(list(glob), parsed)
    except (Refused, LedgerError, ValueError, KeyError, OSError) as error:
        cause = str(error) if isinstance(error, (Refused, LedgerError)) else f'{type(error).__name__}: {error}'
        print(json.dumps({'error': f'owner card refused: {cause}. No card was made and nothing was written.', 'type': 'LedgerError'}, ensure_ascii=False))
        return 2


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


def check_present(session):
    """The owner is at the session: a turn the owner typed in this session's transcript within the window (type user, turnOrigin human; not a
    meta, sidechain or wake-up turn; not a message of another session, whose origin kind is peer; typed words that are not empty)."""
    files = transcripts(session) if isinstance(session, str) else []
    if not files: raise Refused(f'no transcript of this session ({session}.jsonl) under the Claude folder')
    for path in files:
        with open(path, encoding='utf-8', errors='replace') as handle:
            for line in handle:
                if '"turnOrigin"' not in line: continue
                try:
                    entry = json.loads(line)
                    origin = entry.get('origin')
                    if (entry.get('type') != 'user' or entry.get('turnOrigin') != 'human' or entry.get('isMeta') or entry.get('isSidechain')
                            or entry.get('wakeupSource') or (isinstance(origin, dict) and origin.get('kind') == 'peer')
                            or entry.get('sessionId') != session or not _recent(entry.get('timestamp'))):
                        continue
                    if typed_words((entry.get('message') or {}).get('content')): return
                except (ValueError, AttributeError):
                    continue
    raise Refused('no turn the owner typed in this session within the last 15 minutes (a message of another session, of a schedule or of the '
                  'system does not count): the box is shown only while the owner is here')


def _call_lines(session, call, card):
    """(time of the line that asked the plan box `call` in this session, time of its result line), None where there is none. A line of this call
    that holds another card is refused at once."""
    asked = answered = None
    now = dt.datetime.fromisoformat(hook_cli.now().replace('Z', '+00:00'))
    for path in transcripts(session):
        with open(path, encoding='utf-8', errors='replace') as handle:
            for line in handle:
                if call not in line: continue
                try:
                    entry = json.loads(line)
                    blocks = entry['message']['content']
                except (ValueError, KeyError, TypeError):      # also a line the app has not finished writing
                    continue
                own = entry.get('sessionId') == session and not entry.get('isSidechain')
                for block in blocks if isinstance(blocks, list) else ():
                    if not isinstance(block, dict): continue
                    if block.get('type') == 'tool_use' and block.get('id') == call:
                        given = block.get('input')
                        if isinstance(given, dict) and 'plan' in given and not approval_card.same(given['plan'], card):
                            raise Refused('the transcript of this session holds another card for this plan-box call (bản ghi phiên ghi thẻ khác)')
                        if not (own and entry.get('type') == 'assistant' and block.get('name') == 'ExitPlanMode'): continue
                        try:
                            age = (now - dt.datetime.fromisoformat(str(entry.get('timestamp')).replace('Z', '+00:00'))).total_seconds()
                        except (ValueError, TypeError):
                            continue
                        if -SKEW <= age <= BOX_WINDOW: asked = entry['timestamp']
                    elif own and entry.get('type') == 'user' and block.get('type') == 'tool_result' and block.get('tool_use_id') == call:
                        answered = entry.get('timestamp')
    return asked, answered


def check_called(session, call, card, wait=5.0):
    """The transcript of this session holds the plan-box call `call` with this card, asked within 24 hours by the main thread. The app may write the
    line late, so it is looked for up to `wait` seconds. Returns how long that took and the times of the call line and of its result line."""
    started = looked = time.monotonic()
    while True:
        try:
            (asked, answered), problem = _call_lines(session, call, card), ''
        except OSError as error:
            asked, problem = None, f'; it cannot be read ({type(error).__name__})'
        # the wait is counted to the start of the look that saw the line: a line there at the first look waited 0, however long reading takes
        if asked is not None: return {'call_seen_seconds': round(looked - started, 3), 'call_line_at': asked, 'result_line_at': answered}
        waited = time.monotonic() - started
        if waited >= wait:
            raise Refused(f'this plan box was not found as asked in the transcript of this session within {wait:g} seconds{problem} (không thấy lần '
                          'hỏi hộp này trong bản ghi của phiên)')
        time.sleep(min(CALL_POLL, wait - waited))
        looked = time.monotonic()


def _approve_box(event, plan):
    from . import hook_cli as hooks, plan_cli
    if ownership.declared_ai_actor() or ownership.started_by_check():
        raise Refused('a process that declares another actor, or that a OneCrew check started, never approves')
    session, call = event.get('session_id'), event.get('tool_use_id')
    if not (isinstance(session, str) and session and isinstance(call, str) and call):
        raise Refused('a PostToolUse without session_id or tool_use_id')
    head = approval_card.parse_head(plan)
    if head is None: raise Refused('the first line of the card cannot be read')
    called = check_called(session, call, plan)
    name, revision = head['plan'], head['revision']
    state_root, project = Path(head['state']), Path(head['project'])
    path = hook_cli.box_asked_path(state_root, session, call)
    used = path.with_name(path.name + '.used')
    try:
        os.rename(path, used)                          # the one use of the asked record
    except (FileNotFoundError, FileExistsError) as error:
        raise Refused('no asked record of the box for this session and tool_use_id, or it was used already') from error
    record = json.loads(used.read_text(encoding='utf-8'))
    if not isinstance(record, dict) or (record.get('kind'), record.get('session_id'), record.get('tool_use_id'), record.get('plan'),
                                        record.get('revision')) != ('box', session, call, name, revision):
        raise Refused('the asked record of the box is not the one of this session, tool_use_id, plan and revision')
    asked = dt.datetime.fromisoformat(str(record.get('time')).replace('Z', '+00:00'))
    age = (dt.datetime.fromisoformat(str(hook_cli.now()).replace('Z', '+00:00')) - asked).total_seconds()
    # the time spent waiting for the transcript line is not time the box was open
    if age - called['call_seen_seconds'] < 2: raise Refused('Accept came less than 2 seconds after the box opened: a hook or a rule may have answered the box, not the owner')
    if age > BOX_WINDOW or age < -SKEW: raise Refused('the box was asked more than 24 hours ago')
    built = box_card(project, state_root, name, revision, record.get('choose'))
    if built['machinery']: raise Refused(f'plan {name} edits the approval machinery: it is never approved by the plan box')
    if not approval_card.same(plan, built['card']['text']) or built['card']['card_sha'] != record.get('card_sha'):
        raise Refused('the card the box showed is not the card of the ledger now')
    if built['sha'] != record.get('contract_sha'): raise Refused('the plan changed since the box was asked')
    check_tracked(project)
    if git_head(project) != record.get('head'): raise Refused('a commit was made in the project since the box was asked (HEAD changed)')
    tool_input = event.get('tool_input')
    target = tool_input.get('_targetMode') if isinstance(tool_input, dict) else None
    at = hook_cli.now()
    card_sha = built['card']['card_sha']
    # written by OneCrew, never by the AI
    reference = f'duyệt bằng hộp kế hoạch: chủ bấm Accept lúc {at} (nút {target}), tool_use_id {call}, thẻ sha {card_sha}, phiên {session}'[:WORDS_MAX]
    glob = ['--project', str(project), '--state-root', str(state_root)]
    argv = ['plan', 'approve', name, '--by', 'owner', '--reference', reference, '--revision', str(revision)] + (['--choose', record['choose']] if record.get('choose') else [])
    with ownership.chat_approval_exemption():
        code, result = _captured(plan_cli.main, glob + argv)
        if code != 0 or result.get('error'): raise Refused(f'plan approve refused it: {result.get("error")}')
        # The approval is recorded. Nothing below is a refusal of it.
        try:
            enforce_code, enforced = _captured(hooks.main, glob + ['hook', 'mode', 'enforce', '--by', 'owner', '--plan', name, '--reference', reference])
        except Exception as error:                     # noqa: BLE001 - reported below, never as "nothing was recorded"
            enforce_code, enforced = 2, {'error': f'{type(error).__name__}: {error}'}
    record.update(called, approved_at=at, reference=reference, target_mode=target, enforce=enforced.get('mode'))
    with contextlib.suppress(OSError):
        used.write_text(json.dumps(record, ensure_ascii=False), encoding='utf-8')
    message = (f'OneCrew: plan {name} revision {revision} is APPROVED by the plan box (ĐÃ DUYỆT bằng hộp kế hoạch, thẻ sha {card_sha[:12]}); '
               f'hook mode {enforced.get("mode")}. The session permission mode is now {target}: tell the owner in one line.')
    if enforce_code != 0 or enforced.get('exported') is not True:
        message += (' BUT the hook was NOT switched to enforce: ' + str(enforced.get('error')) + '. The owner runs onecrew owner enforce ' + name
                    + ' --mode enforce in a terminal of their own.')
    return message


def approve_box(event, plan):
    """DUYETALLOW: the PostToolUse of the plan box after the owner clicked Accept; the text for the AI. It never raises (except a bug)."""
    try:
        return _approve_box(event, plan)
    except (Refused, LedgerError, ValueError, KeyError, OSError, TypeError) as error:
        cause = str(error) if isinstance(error, (Refused, LedgerError)) else f'{type(error).__name__}: {error}'
        return (f'OneCrew: the owner clicked Accept on the plan box but NOTHING was recorded (KHÔNG có gì được ghi): {cause}. Tell the owner in one '
                'line; to ask again run onecrew owner card, then the box.')
