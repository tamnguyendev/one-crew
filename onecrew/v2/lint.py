"""`onecrew plan lint --file <json> [--author <id>]`: every refusal that propose + approve would raise for the *form* of a contract, listed
at once, before anything is written (v2.1 job 11a).

Nothing here is a copy of a rule: `contract.validate` (schema, text limits), `step0.check_target` / `step0._bad_evidence` /
`step0.check_provenance` (target paths, evidence, origin and item sources) and the reviewer's `MODEL_LIKE` are the functions the
real path calls. What lint adds is only the list, the typed codes, and the argv control-character check.

It is read-only on purpose: the ledger is opened through `ReadOnlyLedger`, whose `transaction(write=True)` raises, and
`step0.evaluate(run=False)` neither runs a precondition nor stores a receipt. No ledger event and no file is written.
"""
import os
import re
import subprocess
from contextlib import contextmanager
from pathlib import Path

from ..ledger import Ledger, LedgerError, content_hash, text_field
from . import auto_block, contract as contracts, execution, step0
from .plan import refuse_owner_author
from .ownership import OWNER_ACTORS
from .verifiers import command
from .verifiers.reviewer import MODEL_LIKE

# The reasons of evaluate() that are about the form of the contract. The rest (unknowns open, options not chosen, advice, preconditions)
# belong to the approval itself and say nothing about a typo, so lint leaves them to approve.
FORM_CODES = ('target_repo', 'target_ref', 'target_path', 'assumption_no_evidence', 'assumption_evidence_invalid', 'option_evidence_invalid',
              'origin_missing', 'item_without_source', 'unknown_decision', 'unknowns_missing')


class ReadOnlyLedger(Ledger):
    """The ledger of a lint run: reads work, a write is an error (not a convention)."""

    @contextmanager
    def transaction(self, write=False):
        if write: raise LedgerError('plan lint is read-only: it never writes the ledger.')
        with super().transaction() as conn:
            yield conn


def _argv_lists(raw):
    """(where, argv) for every command verifier and every command precondition of the raw JSON, as far as it is shaped like a contract."""
    found = []
    if not isinstance(raw, dict): return found
    for m in raw.get('milestones') if isinstance(raw.get('milestones'), list) else ():
        verifier = m.get('verifier') if isinstance(m, dict) else None
        config = verifier.get('config') if isinstance(verifier, dict) and verifier.get('type') == 'command' else None
        if isinstance(config, dict) and isinstance(config.get('argv'), list): found.append((f'milestone {m.get("id")}', config['argv']))
    for p in raw.get('preconditions') if isinstance(raw.get('preconditions'), list) else ():
        args = p.get('args') if isinstance(p, dict) else None
        if isinstance(args, dict) and isinstance(args.get('argv'), list): found.append((f'precondition {p.get("id")}', args['argv']))
    return found


def _control_chars(raw):
    reasons = []
    for where, argv in _argv_lists(raw):
        for number, element in enumerate(argv):
            if isinstance(element, str) and command.CONTROL.search(element):
                reasons.append(('argv_control_char', f'{where}: argv[{number}] contains a control character ({element[:40]!r}); '
                                                     'the command would not run as written.'))
    return reasons


def _author(author):
    if author is None: return []
    try:
        text_field(author, 'author', 100)
        refuse_owner_author(author)
    except LedgerError as error:
        return [('author_invalid', str(error))]
    if author not in OWNER_ACTORS and not MODEL_LIKE.fullmatch(author):
        return [('author_not_model_id', f'author "{author}" is not a model id (like claude-sonnet-5-5), so a reviewer cannot tell whether it is independent.')]
    return []


def lint(ledger, raw, author=None):
    """[(code, text)] in the order a reader fixes them; empty when the contract would pass the form checks of propose and approve."""
    reasons = _author(author) + _control_chars(raw)
    try:
        contract = contracts.validate(raw)
    except LedgerError as error:
        code = ('text_over_limit' if 'at most' in str(error) and 'characters' in str(error)
                else 'authority' if str(error).startswith('authority') else 'schema')
        return reasons + [(code, str(error))]
    verdict = step0.evaluate(ledger, 'lint', 0, content_hash(contract), contract, {}, choose=contract['options']['recommended'] if contract['options'] else None,
                             run=False, author=author)
    return reasons + [r for r in verdict['reasons'] if r[0] in FORM_CODES] + owner_view(ledger, contract) + no_fail_clause(raw) + execution.adapter_reasons(contract) + auto_block.lint_reasons(contract)


# ---- dev11: the owner part of a contract ---------------------------------------------------------------------------------------------
# presentation.request / user_sees / acceptance_steps / not_doing: the four sentences the tracking page shows whoever follows the work.
# Required once the owner-rules file exists in the state root (the owner's own setup, as for the provenance rules); plain words whenever given.
OWNER_PARTS = (('request', 'Việc này làm gì'), ('user_sees', 'Xong bạn thấy gì'), ('acceptance_steps', 'Làm sao biết đạt'), ('not_doing', 'Không làm gì'))
OWNER_CODES = ('owner_view_missing', 'owner_view_technical', 'owner_gate_internal_owner_manual', 'owner_gate_internal_no_review',
               'owner_gate_visible_no_owner_step', 'owner_gate_visible_question')
# dev14 (owner 09/11 "Đồng ý": refuse only what is certainly technical, warn on what may be). Two levels, because the same shapes are everyday
# Vietnamese, medical above all: ICD codes (F32.1, I10, J18.9), doses (5 mg/kg/ngày, 1 mg/kg/24 giờ), vitamins and rooms (D3, phòng B12), choices
# (A/B/C, Q1/Q2). A pattern list that refuses every ambiguous shape never stops growing; a warning lets the author look and the owner decide.
# CERTAIN (owner_view_technical, refused): a Windows/UNC path; a path starting with / ./ ../ ~/; a URL with a scheme; a file name with a known
# extension; a --flag; text in backticks; a hash; a system error name; a OneCrew code in its own context (mốc M1, rev 2, v2.5, dev12, Sol6, OBS-1).
_EXT = (r'py|pyc|json|md|ps1|psm1|txt|js|mjs|cjs|jsx|ts|tsx|vue|html?|css|scss|less|ya?ml|toml|ini|cfg|conf|env|sqlite3?|db|sql|whl|exe|dll|so|'
        r'dylib|msi|msix|sh|bat|cmd|cs|csproj|sln|java|kt|kts|gradle|go|rs|c|h|cpp|hpp|rb|php|swift|xml|plist|proto|csv|log|apk|aab|ipa|jar|'
        r'zip|tar|gz|tgz|7z|lock|ipynb|pem|crt|pfx|p12')
CERTAIN = (
    ('đường dẫn', re.compile(r'(?<![\w])[A-Za-z]:\\[^\s,;]*|\\\\[^\s,;]+|(?<![\w\\])[\w.-]+(?:\\[\w.-]+)+')),
    ('đường dẫn', re.compile(r'(?<![\w/.~])(?:~|\.\.?)/[A-Za-z0-9_.][A-Za-z0-9_.-]*(?:/[A-Za-z0-9_.-]+)*'
                             r'|(?<![\w/.~])/[A-Za-z_.][A-Za-z0-9_.-]*(?:/[A-Za-z0-9_.-]+)+')),
    ('địa chỉ web', re.compile(r'\b[A-Za-z][A-Za-z0-9+.-]*://\S+')),
    ('tên file', re.compile(rf'(?<![\w.])[\w/-]*[\w-]\.(?:{_EXT})\b|(?<![\w.])\.(?:env|git|gitignore|venv|vscode|claude|onecrew)\b', re.I)),
    ('cờ lệnh', re.compile(r'(?<![\w-])--[A-Za-z][\w-]*')),
    ('mã lệnh', re.compile(r'`[^`]+`')),
    ('mã băm', re.compile(r'\b(?=[0-9A-Fa-f]*\d)(?=[0-9A-Fa-f]*[A-Fa-f])[0-9A-Fa-f]{7,64}\b')),
    ('mã lỗi', re.compile(r'\b(?:Errno|errno|WinError)\b(?:\s*\d+)?|\bTraceback\b|\bexit (?:code|status)\s*-?\d+|\b0x[0-9A-Fa-f]{2,}\b'
                          r'|\bE(?:ACCES|NOENT|PERM|EXIST|INVAL|BUSY|ISDIR|NOTDIR|NOSPC|AGAIN|TIMEDOUT|CONNREFUSED|CONNRESET|PIPE|MFILE|NOTEMPTY|ROFS|XDEV)\b'
                          r'|\bSIG(?:KILL|TERM|INT|SEGV|ABRT|HUP)\b')),
    ('mã nội bộ', re.compile(r'(?i:\b(?:mốc|milestone)\s+)M\d+\b|\brev(?:ision)?\s*\d+\b|\bv\d+\.\d+(?:\.\d+)*\b|\bdev\d+\b|\bSol\d+(?:\.\d+)?\b'
                             r'|\b(?:OBS|MR|RD|CP)-[A-Z0-9]+\b')),
)
# MAYBE (owner_view_maybe_technical, a warning): a slash between words that are not numbers, units, letters with a number, everyday words or a
# date format; a web address without scheme; a CONSTANT_NAME; a ticket-like code (REQ-123); a build file name; a bare OneCrew-like code with
# one digit (U1, F7, R3) not after a word that names a place, group or substance.
_SLASHED = re.compile(r'(?<![\w/.~])[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)+(?![\w/])')
_UNITS = frozenset('mg kg g mcg ug ml l dl cl km m cm mm h s min mmol mol iu ui mmhg bpm kcal cal mg% mmhg l/ph'.split())
_EVERYDAY = frozenset('online offline input output email sms web mobile desktop tablet android ios windows mac linux video audio text yes no on '
                      'off in out am pm male female nam nu'.split())
_DATE = re.compile(r'(?:dd|mm|yy|yyyy|hh)(?:/(?:dd|mm|yy|yyyy|hh))+', re.I)
_PLACE = frozenset('phòng giường buồng tầng lầu khu dãy lớp nhóm tổ khoa vitamin khổ mẫu đơn số quý hạng loại cỡ size bàn ghế ô hộp kệ tủ '
                   'xe tuyến đường lô block căn nhà máu type typ tuýp'.split())
_BUILD = re.compile(r'\b(?:Dockerfile|Makefile|Jenkinsfile|Procfile|Gemfile|Rakefile|Vagrantfile|CMakeLists|README|LICENSE|CHANGELOG)\b')
MAYBE = (
    ('địa chỉ web', re.compile(r'\bwww\.[\w.-]+\w|\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|net|org|io|vn|dev|app|ai|info)\b')),
    ('tên hằng', re.compile(r'\b[A-Z][A-Z0-9]*_[A-Z0-9_]+\b')),
    ('mã phiếu', re.compile(r'\b[A-Z]{2,}-\d{3,}\b')),
    ('tên file', _BUILD),
    ('mã nội bộ', re.compile(r'\b(?:M|R|U|F|P|T|W|G|D|I|O|S|L)\d[a-z]?\b')),
    # review of dev14: a short command flag (-v, -rf; not a Vietnamese word after a dash: "-Không"), a file name with any short lower-case extension
    # (report.pdf; a person may write it too, hence a warning). A folder written with a trailing slash (docs/) is checked in maybe_technical_word.
    ('cờ lệnh', re.compile(r'(?<![\w-])-[A-Za-z][A-Za-z0-9-]*(?![^\W\d_])')),
    ('tên file', re.compile(r'(?<![\w.])[A-Za-z0-9_-]+\.[a-z][a-z0-9]{1,3}(?!\w)(?!\.\w)')),
)
_FOLDER = re.compile(r'(?<![\w/.~])([A-Za-z0-9_.-]+)/(?![\w/])')


def _plain_segment(part):
    p = part.strip('.,;:').lower()
    return (not p or p.isdigit() or re.fullmatch(r'\d+(?:[.,]\d+)?', p) is not None or re.fullmatch(r'[a-z]\d{0,2}', p) is not None
            or p in _UNITS or p in _EVERYDAY)


def _slash_may_be_path(token):
    token = token.strip('.,;:')
    if _DATE.fullmatch(token): return False
    return not all(_plain_segment(p) for p in token.split('/'))


def _previous_word(text, at):
    words = re.findall(r'[^\W\d_]+', text[:at])
    return words[-1].lower() if words else ''


def technical_word(text):
    """(kind, word) of the first CERTAIN technical token in an owner sentence, else None (a refusal: owner_view_technical)."""
    for kind, pattern in CERTAIN:
        found = pattern.search(text)
        if found: return kind, found.group(0).strip().rstrip('.,;:')
    return None


def maybe_technical_word(text):
    """(kind, word) of the first token that MAY be technical, else None (a warning only: owner_view_maybe_technical)."""
    for match in _SLASHED.finditer(text):
        if _slash_may_be_path(match.group(0)): return 'đường dẫn', match.group(0).strip('.,;:')
    for match in _FOLDER.finditer(text):
        if not _plain_segment(match.group(1)): return 'đường dẫn', match.group(0)
    for kind, pattern in MAYBE:
        for match in pattern.finditer(text):
            if kind == 'mã nội bộ' and _previous_word(text, match.start()) in _PLACE: continue
            return kind, match.group(0).strip('.,;:')
    return None


def _owner_texts(shown, key):
    value = shown.get(key)
    if isinstance(value, str): return [value] if value.strip() else []
    if isinstance(value, list): return [v for v in value if isinstance(v, str) and v.strip()]
    return []


def owner_view(ledger, contract):
    """[(code, text)] for the owner part: missing parts (only once the owner-rules file exists), and technical words (whenever present)."""
    shown = contract.get('presentation') or {}
    reasons = []
    missing = [label for key, label in OWNER_PARTS if not _owner_texts(shown, key)]
    if missing and step0.rules_path(ledger).exists():
        reasons.append(('owner_view_missing', 'Hợp đồng thiếu phần viết cho người theo dõi: ' + ', '.join(f'"{m}"' for m in missing)
                        + '. Mỗi phần là một hai câu lời thường, tiếng Việt, không tên file hay mã lệnh (presentation.request, user_sees, '
                          'acceptance_steps, not_doing). Trang theo dõi dùng đúng các câu này làm tiêu đề và mô tả của thẻ.'))
    for key, label in OWNER_PARTS:
        for text in _owner_texts(shown, key):
            hit = technical_word(text)
            if hit:
                reasons.append(('owner_view_technical', f'Phần "{label}" có {hit[0]} «{hit[1][:60]}»: người theo dõi không đọc được chữ này. '
                                                        'Viết lại bằng lời thường (nói việc và kết quả, không nêu tên file, đường dẫn, cờ lệnh, mã lỗi hay mã nội bộ).'))
                break
    return reasons + owner_gate_rules(contract)


def owner_gate_rules(contract):
    """BAMTHAT: milestones and question that do not fit the declared acceptance."""
    gate = contract.get('owner_gate')
    if not gate: return []
    types = [m['verifier']['type'] for m in contract['milestones']]
    out = []
    if gate['acceptance'] == 'internal':
        if 'owner-manual' in types:
            out.append(('owner_gate_internal_owner_manual', 'owner_gate.acceptance là internal (việc nội bộ, xem gộp) nên không được có mốc owner-manual.'))
        if 'reviewer' not in types:
            out.append(('owner_gate_internal_no_review', 'owner_gate.acceptance là internal nên phải có ít nhất một mốc reviewer soát độc lập.'))
        return out
    if 'owner-manual' not in types:
        out.append(('owner_gate_visible_no_owner_step', 'owner_gate.acceptance là visible (chủ tự nhìn thấy) nên phải có một mốc owner-manual.'))
    steps = (contract.get('presentation') or {}).get('acceptance_steps') or []
    if len(steps) != 1 or not steps[0].rstrip().endswith('?'):
        out.append(('owner_gate_visible_question', 'owner_gate.acceptance là visible nên presentation.acceptance_steps phải đúng một câu hỏi, kết thúc bằng "?".'))
    return out


def owner_view_warnings(contract):
    """dev14: [(code, text)] warnings (never refusals) for words of the owner part that MAY be technical; plan lint prints them and exits 0,
    propose and approve go on and return them as `warnings`. A sentence already refused for a certain technical word is not warned twice."""
    shown = contract.get('presentation') or {}
    out = []
    for key, label in OWNER_PARTS:
        for text in _owner_texts(shown, key):
            hit = None if technical_word(text) else maybe_technical_word(text)
            if hit:
                out.append(('owner_view_maybe_technical', f'Phần "{label}" có chữ có thể là {hit[0]} «{hit[1][:60]}». Chỉ là cảnh báo, không chặn: '
                                                          'nếu người theo dõi không hiểu chữ này thì viết lại bằng lời thường.'))
                break
    return out


QUOTED =(re.compile(r"'([^'\n]{4,}?)'"), re.compile(r'"([^"\n]{4,}?)"'), re.compile(r'`([^`\n]{4,}?)`'))
WORD = re.compile(r'[^\W\d_]{6,}')
SHARED = 6                      # letters two words must share at the start to count as the same word (message / messages, translated / translating)


def _criteria(raw):
    """(milestone id, criterion id, question) of every reviewer criterion of the raw JSON, as far as it is shaped like a contract."""
    found = []
    for m in raw.get('milestones') if isinstance(raw, dict) and isinstance(raw.get('milestones'), list) else ():
        verifier = m.get('verifier') if isinstance(m, dict) else None
        config = verifier.get('config') if isinstance(verifier, dict) and verifier.get('type') == 'reviewer' else None
        for c in config.get('criteria') if isinstance(config, dict) and isinstance(config.get('criteria'), list) else ():
            if isinstance(c, dict) and isinstance(c.get('question'), str): found.append((m.get('id'), c.get('id'), c['question']))
    return found


def _in_base_tree(project, literal):
    """Does `git grep -F` find `literal` in HEAD of the project? False when it cannot be asked (no repository, no commit)."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith('GIT_')}
    try:
        done = subprocess.run(['git', '-C', str(project), 'grep', '-F', '-q', '-e', literal, 'HEAD'], capture_output=True, env=env, timeout=60,
                              creationflags=0x08000000 if os.name == 'nt' else 0)
    except (OSError, subprocess.SubprocessError):
        return False
    return done.returncode == 0


def no_fail_clause(raw):
    """dev12 (review K1): one rule for lint, the propose command and approve (step0.evaluate); `raw` may be the validated contract."""
    return [('criterion_no_fail_clause', f'milestone {m} criterion {c}: the question has no "fail if ..." clause, so nobody can tell what would make it fail; '
                                         'say what a fail looks like (the reviewer answers pass or fail, never "pass with remarks").')
            for m, c, question in _criteria(raw) if 'fail if' not in question.lower()]


def _warnings(ledger, raw, contract):
    """Two checks that can be wrong in both directions, so they only warn: a quoted literal the base tree already contains (the reviewer would
    fail a criterion the work cannot change), and a word a criterion shares with a non_goal (the criterion may ask for what the contract excludes)."""
    out = []
    for m, c, question in _criteria(raw):
        seen = set()
        for pattern in QUOTED:
            for literal in pattern.findall(question):
                if literal in seen: continue
                seen.add(literal)
                if _in_base_tree(ledger.project, literal):
                    out.append(('criterion_literal_present', f'milestone {m} criterion {c}: "{literal[:60]}" already appears in the base tree (HEAD); '
                                                              'a criterion that fails on it fails before any work. Ask about what the diff adds or removes.'))
        stems = {w.lower()[:SHARED] for w in WORD.findall(question)}
        for goal in contract['non_goals']:
            shared = sorted(stems & {w.lower()[:SHARED] for w in WORD.findall(goal)})
            if shared:
                out.append(('criterion_vs_non_goal', f'milestone {m} criterion {c} shares "{shared[0]}..." with the non_goal "{goal[:80]}"; '
                                                      'check the criterion does not ask for what the contract excludes.'))
    return out


def _command_operands(argv):
    """Literal operands only. Executables have their own fingerprint, and inline programs are opaque."""
    words = iter(argv[1:])
    for word in words:
        if word in ('-c', '-e', '--eval') or word.lower() == '-command':
            next(words, None)
        elif word.startswith('-'):
            if '=' in word:
                yield word.split('=', 1)[1]
        else:
            yield word


def _command_input_warnings(project, contract):
    milestones = contract['milestones']
    if len(milestones) < 2:
        return []
    commands = [(m['id'], m['verifier']['config']) for m in milestones if m['verifier']['type'] == 'command']
    if not commands:
        return []
    root = Path(command.project_top(project))
    # Different test targets (including named modes of a shared verifier) can have separate dependencies.
    # This is a prompt to inspect them. The argv cannot establish a complete set of imports.
    targets = set()
    for _, config in commands:
        operands = frozenset(_command_operands(config['argv']))
        program = Path(config['argv'][0])
        local_program = program if not program.is_absolute() and len(program.parts) > 1 else None
        targets.add((config['cwd'] or '.', local_program, operands))
    warnings = []
    for mid, config in commands:
        if len(targets) > 1 and not config.get('inputs'):
            warnings.append(('command_inputs_missing',
                             f'{mid}: nếu các mốc dùng tệp tách nhau, hãy khai inputs gồm test, test hồi quy, '
                             'mọi gói test import và các tệp dựng gói nếu lệnh dựng gói. '
                             'Để trống khi cần kiểm cả cây mã.'))
        declared = [Path(os.path.normpath(p)) for p in config.get('env_inputs', ())]
        missing = set()
        for word in _command_operands(config['argv']):
            path = Path(word)
            if not path.is_absolute() and '..' not in path.parts:
                continue
            path = Path(os.path.normpath(Path(project) / (config['cwd'] or '.') / path))
            if not path.is_relative_to(root) and not any(path.is_relative_to(p) for p in declared):
                missing.add(str(path))
        for path in sorted(missing):
            warnings.append(('command_env_input_missing', f'{mid}: đường dẫn ngoài repo «{path}» trên dòng lệnh. '
                             'Nếu kết quả phụ thuộc vào tệp này, hãy khai tệp hoặc thư mục chứa nó trong env_inputs.'))
    return warnings


# ---- LINTTEST: test files that already exist ------------------------------------------------------------------------------
# D1: a test file is a file of HEAD under a folder named test, tests or __tests__ (at any level), or named test_*, *_test or *_tests.
TEST_FOLDERS = ('test', 'tests', '__tests__')
SHOWN_TESTS = 3


def is_test_path(path):
    """LINTTEST (D1): a project-relative posix path that names a test file (case-folded)."""
    parts = str(path).replace('\\', '/').casefold().split('/')
    stem = parts[-1].split('.', 1)[0] if parts[-1] else ''
    return any(p in TEST_FOLDERS for p in parts[:-1]) or stem.startswith('test_') or stem.endswith(('_test', '_tests'))


def edit_tests_granted(contract):
    """LINTTEST: the contract lets the work change existing tests: authority {edit: true, edit_tests: true} (the switch authority.py already reads)."""
    grant = contract.get('authority') if isinstance(contract, dict) else None
    return isinstance(grant, dict) and grant.get('edit') is True and grant.get('edit_tests') is True


def _git_read(project, *args):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith('GIT_')}
    return subprocess.run(['git', '-C', str(project), *args], capture_output=True, env=env, timeout=120,
                          creationflags=0x08000000 if os.name == 'nt' else 0)


_HEAD_CONTENT = re.compile(rb'(?:ref: (?P<ref>refs/[^\r\n]+)|[0-9a-f]{40}|[0-9a-f]{64})(?:\r?\n)?\Z')      # a HEAD file as git writes it
# what a ref name may not hold (git check-ref-format): "..", "@{", control characters, blanks, ~^:?*[\, an empty part, a part that starts with
# "." or ends with ".lock", and a final "." or "/"
_BAD_REF = re.compile(rb'\.\.|@\{|[\x00-\x20\x7f~^:?*\[\\]|//|(?:\A|/)\.|\.lock(?:/|\Z)|[./]\Z')
_HEAD_LIMIT = 4096
_LOOSE_FOLDER = re.compile(r'[0-9a-f]{2}\Z')
_LOOSE_NAME = re.compile(r'(?:[0-9a-f]{38}|[0-9a-f]{62})\Z')


def _repository_at(place):
    """True when `place` carries a repository by its files: a .git entry, also a link whose target is gone (lstat does not follow it), or the layout
    of a bare repository: objects/, refs/ and a HEAD file that says "ref: refs/..." or a commit id (an ordinary folder with such names is not
    one). A place that cannot be looked into (permission or any other file-system error) shows no mark, so a plain folder is never flagged; the
    price is that a real repository whose marks cannot be read passes as outside git, a state that is never reused."""
    try:
        try:
            os.lstat(place / '.git')
            return True
        except (FileNotFoundError, NotADirectoryError):
            pass
        if not ((place / 'HEAD').is_file() and (place / 'objects').is_dir() and (place / 'refs').is_dir()): return False
        with open(place / 'HEAD', 'rb') as stream:
            content = stream.read(_HEAD_LIMIT + 1)                  # the whole file is judged: a longer one is not a HEAD git wrote
    except OSError:
        return False
    found = _HEAD_CONTENT.match(content) if len(content) <= _HEAD_LIMIT else None
    return found is not None and (found['ref'] is None or _BAD_REF.search(found['ref']) is None)


def _entries(folder):
    """The entries of a folder; a read error raises (unlike glob and rglob, which take an unreadable folder for an empty one)."""
    with os.scandir(folder) as found:
        return list(found)


def _holds_a_file(folder):
    return any(_holds_a_file(entry.path) if entry.is_dir(follow_symlinks=False) else True for entry in _entries(folder))


def _surely_no_commit(project):
    """True only when nothing in the repository can hold a commit, so "no commit yet" is certain: object enumeration succeeds and shows no commit
    and nothing missing; git enumerated exactly the loose object files that are there (a folder it could not read would hide some); there is no
    pack file (a pack without its index is not enumerated) and no borrowed object store; and there is no ref (a new repository has none: a ref,
    readable or not, means there was a commit). Staged files before the first commit keep it True. A folder that cannot be read raises OSError."""
    every = _git_read(project, 'cat-file', '--batch-all-objects', '--batch-check=%(objecttype)')
    listed = every.stdout.split()
    if every.returncode != 0 or b'error:' in every.stderr or {b'commit', b'missing'} & set(listed): return False
    found = _git_read(project, 'rev-parse', '--git-common-dir')
    if found.returncode != 0: return False
    # only the line end git adds is removed: spaces at either end belong to the folder's name
    common = Path(project) / found.stdout.decode('utf-8', 'surrogateescape').rstrip('\r\n')
    if not common.is_dir(): return False                         # a folder that cannot be found has not been looked into
    loose = 0
    for entry in _entries(common / 'objects'):
        if entry.name == 'pack':
            if any(item.name.endswith('.pack') for item in _entries(entry.path)): return False
        elif entry.name == 'info':
            if any(item.name == 'alternates' for item in _entries(entry.path)): return False
        elif _LOOSE_FOLDER.match(entry.name):
            loose += sum(1 for item in _entries(entry.path) if _LOOSE_NAME.match(item.name))
    if loose != len(listed): return False
    try:
        packed = (common / 'packed-refs').read_bytes()
    except FileNotFoundError:
        packed = b''
    if any(line and not line.startswith(b'#') for line in packed.splitlines()): return False
    return not _holds_a_file(common / 'refs')


def head_state(project):
    """BAOVETEST: (state, files of HEAD under the project folder, project-relative posix paths). state is
    'ok'; 'no_repo' (outside git: git gives no answer and there is no repository, plain or bare, at or above the folder); 'no_commit' (a repository
    where nothing can hold a commit, see _surely_no_commit);
    or 'error' (a repository is there and could not be read: git cannot be started, times out or fails). files is [] unless 'ok'. A failed read is
    never reported as an empty repository, so it is never taken for "there are no tests"."""
    answered = False                             # git itself said there is a repository
    try:
        head = _git_read(project, 'rev-parse', '--verify', '-q', 'HEAD')
        answered = head.returncode in (0, 1)
        if head.returncode == 0:
            done = _git_read(project, '-c', 'core.quotepath=false', 'ls-tree', '-r', '--name-only', '-z', 'HEAD')
            if done.returncode != 0: return 'error', []
            return 'ok', [p for p in done.stdout.decode('utf-8', 'replace').split('\0') if p]
        if head.returncode == 1:
            # HEAD names no commit. Quiet only when that is certain: a deleted or torn branch, an orphan branch or a damaged object store leaves
            # something behind, and then this is a failed read, not "no commit".
            return ('no_commit' if _surely_no_commit(project) else 'error'), []
    except (OSError, subprocess.SubprocessError):
        if answered: return 'error', []
    # git refused, is missing or too slow. A file-system look only: with a repository at or above the folder it could not be read; without one the
    # folder is outside git. A wrong guess here is never kept: a 'no_repo' list is never reused (active_plan).
    try:
        folder = Path(project).resolve()
    except OSError:
        return 'no_repo', []                     # nowhere to look: no mark was seen
    return ('error' if any(_repository_at(place) for place in (folder, *folder.parents)) else 'no_repo'), []


def head_files(project):
    """The files of HEAD under the project folder, project-relative posix paths; [] unless `head_state` says 'ok'."""
    return head_state(project)[1]


def _owned_tests(files, owned):
    """The test files among `files` that `owned` covers (the write hook's own matching: exact, directory prefix or glob, case-folded), sorted."""
    from .authority import owned_match
    found = []
    for path in files:
        if not is_test_path(path): continue
        try:
            if owned_match(path, list(owned or [])): found.append(path)
        except LedgerError:
            continue
    return sorted(found)


def existing_tests(project, owned):
    """LINTTEST: the test files of HEAD that scope.owned covers, sorted; [] when HEAD gives no files (see head_state)."""
    return _owned_tests(head_files(project), owned)


def frozen_state(project, contract):
    """BAOVETEST: (files, state): the existing test files the hooks refuse to change, and how HEAD was read (head_state: 'ok', 'no_repo',
    'no_commit' or 'error'; the list was read when 'ok', and 'error' means it is not known at all). ([], None) without any read when the
    contract grants authority {edit, edit_tests}."""
    if edit_tests_granted(contract): return [], None
    state, files = head_state(project)
    return _owned_tests(files, ((contract or {}).get('scope') or {}).get('owned') or []), state


def frozen_tests(project, contract):
    """LINTTEST (option canh-bao-va-chan): the existing test files the hooks refuse to change: those scope.owned covers, or [] when the contract
    grants authority {edit, edit_tests}."""
    return frozen_state(project, contract)[0]


def existing_test_warnings(project, contract):
    """LINTTEST (I1, I2): warning owned_covers_existing_tests when scope.owned covers test files already in HEAD and edit_tests is not granted;
    nothing when the tests are new, when edit_tests is granted, or outside git. BAOVETEST: warning owned_tests_unknown instead when git cannot be
    read. A warning only: plan lint still exits 0."""
    found, state = frozen_state(project, contract)
    if state == 'error':
        return [('owned_tests_unknown',
                 'git không đọc được HEAD của dự án, nên chưa biết scope.owned có trùm test nào đã có. Chạy `git -C <dự án> ls-tree -r HEAD` để '
                 'thấy lỗi, sửa git rồi chạy lại plan lint. Khi git còn lỗi lúc xuất cho hook, bản xuất ghi frozen_tests_unknown và hook từ chối '
                 'sửa mọi tệp trông như test trong scope.owned (rule existing_test_unknown) cho tới lần xuất đọc được.')]
    if not found: return []
    shown = ', '.join(found[:SHOWN_TESTS]) + (f' (và {len(found) - SHOWN_TESTS} tệp nữa)' if len(found) > SHOWN_TESTS else '')
    return [('owned_covers_existing_tests',
             f'scope.owned trùm {len(found)} tệp test đã có trong HEAD: {shown}. Hợp đồng chưa cấp quyền sửa test cũ, nên hook sẽ từ chối sửa '
             'các tệp này (test mới vẫn viết được). Nếu việc này thật sự phải sửa test cũ, khai authority {"edit": true, "edit_tests": true}; '
             'nếu không, thu hẹp scope.owned về đúng tệp test mới.')]


_SCRIPT_TYPES = ('.py', '.pyw', '.ps1', '.sh', '.cmd', '.bat', '.js', '.mjs', '.cjs', '.ts', '.rb', '.pl')
# VER60B: a data file named "...baseline..." is the usual shape of a saved list of red tests. A source file or a test id is not one.
_SAVED_BASELINE = re.compile(r'(?<![\w.{}-])[\w.{}-]*baseline[\w.{}-]*\.(?:json|jsonl|txt|csv|tsv|ya?ml|toml|ini|cfg|log|lst|list|dat|xml|'
                             r'db|sqlite3?|pickle|pkl)(?![\w-])', re.I)


def _saved_baseline_warnings(project, contract):
    """VER60B: one warning per verifier script that names a saved baseline file (never a refusal). A script that is missing or cannot be
    read says nothing; the match is by name only, so a list saved under another name is not seen."""
    found = {}
    for m in contract['milestones']:
        if m['verifier']['type'] != 'command':
            continue
        config = m['verifier']['config']
        for word in (config['argv'][0], *_command_operands(config['argv'])):
            if not word.lower().endswith(_SCRIPT_TYPES):
                continue
            path = os.path.normpath(Path(project) / (config['cwd'] or '.') / word)
            found.setdefault(path, []).append(m['id'])
    warnings = []
    for path, milestones in found.items():
        try:
            if not os.path.isfile(path):
                continue
            with open(path, encoding='utf-8', errors='replace') as handle:
                named = _SAVED_BASELINE.search(handle.read(2_000_000))
        except (OSError, ValueError):
            continue
        if named:
            warnings.append(('command_saved_baseline',
                             f'{", ".join(dict.fromkeys(milestones))}: bộ kiểm «{path}» nhắc tệp «{named.group(0)}». Nếu đó là danh sách ca đỏ nền '
                             'lưu sẵn thì lỗi thật ở những ca trong danh sách sẽ lọt qua: hãy đo nền ngay trong lượt kiểm trên cây gốc (mẫu bộ '
                             'kiểm với --base, trong onecrew/templates/command-inputs.vi.md). Chỉ là lời nhắc, không chặn.'))
    return warnings


_RELEASE_TITLE = re.compile(r'REL\d')


def release_warnings(contract):
    """KHAIBAN: [(code, text)] reminders for the optional release block. Warnings only: plan lint still exits 0, and nothing is added to reasons."""
    release = contract.get('release') if isinstance(contract, dict) else None
    if not release:
        title = contract.get('title') if isinstance(contract, dict) else None
        if isinstance(title, str) and _RELEASE_TITLE.match(title):
            return [('release_block_missing',
                     'Hợp đồng trông như hợp đồng phát hành (tiêu đề bắt đầu bằng REL và một số) nhưng chưa liệt kê các việc trong khối release. '
                     'Chỉ là lời nhắc, duyệt vẫn như cũ.')]
        return []
    out = []
    trial = release.get('trial_milestone')
    kind = next((m['verifier']['type'] for m in contract['milestones'] if m['id'] == trial), None)
    if kind != 'command':
        out.append(('release_trial_missing',
                    'Hợp đồng phát hành chưa có mốc thử như người dùng trên gói (trial_milestone trỏ một mốc lệnh máy); chỉ là lời nhắc, duyệt vẫn như cũ.'))
    for work in release.get('works') or []:
        if not work.get('trials') and not work.get('no_trial_because'):
            out.append(('release_work_no_trial',
                        f'Việc «{work.get("plan")}» trong khối phát hành chưa nêu trials hay no_trial_because. Chỉ là lời nhắc, duyệt vẫn như cũ.'))
    return out


def check(ledger, raw, author=None, ack_criteria=False):
    """(reasons, warnings): reasons make `plan lint` exit 1, warnings are printed and change nothing. `ack_criteria` silences the two criteria
    warnings (the author has read them); the missing "fail if" is a reason either way."""
    reasons = lint(ledger, raw, author)
    try:
        contract = contracts.validate(raw)
    except LedgerError:
        return reasons, []
    warnings = [] if ack_criteria else _warnings(ledger, raw, contract)
    if step0.needs_advice(ledger, contract):
        warnings.append(('advice_required', 'Trước khi chủ duyệt, chạy onecrew plan advise <tên kế hoạch>.'))
    if not contract.get('owner_gate') and step0.rules_path(ledger).exists():      # BAMTHAT: a warning only
        warnings.append(('owner_gate_missing', 'Hợp đồng chưa khai owner_gate {amendments, acceptance}: mọi bản sửa chờ chủ duyệt và kết quả chờ chủ '
                                               'nghiệm thu. Khai owner_gate nếu muốn bản sửa nhỏ ghi sổ hay việc nội bộ duyệt gộp.'))
    return reasons, (warnings + owner_view_warnings(contract) + _command_input_warnings(ledger.project, contract)
                     + existing_test_warnings(ledger.project, contract)
                     + _saved_baseline_warnings(ledger.project, contract) + assignment_warnings(raw) + lead_warnings(contract) + release_warnings(contract)
                     + rehearsal_warnings(ledger, contract))


def rehearsal_warnings(ledger, contract):
    """DIENTAP (D2): the rehearsal codes on the validated contract, only when the ledger has an owner-rules file. Warnings only: plan lint still
    exits 0; plan propose of a new contract refuses them only while the owner's switch plans/dien-tap.json is on (plan.refuse_form)."""
    if not step0.rules_path(ledger).exists(): return []
    from . import dientap
    return dientap.warnings(contract)


def assignment_warnings(raw):
    """PHANCONG: a long guide and a role name that is not the name of a role are warnings (assignment.lint_warnings); nothing without the block."""
    if not isinstance(raw, dict) or 'assignment' not in raw: return []
    from . import assignment
    return assignment.lint_warnings(raw)


def lead_warnings(contract):
    """LEADVAI0 (D1): a plan with edits and no helper role, on the validated contract. A warning here and in every result; plan propose and amend
    refuse it only while the owner's switch is on (plan.refuse_form)."""
    from . import delegation
    if not delegation.roleless(contract): return []
    return [(delegation.CODE,
             'Plan có việc sửa (authority.edit, scope.owned) nhưng chưa khai vai nào: thêm ít nhất một vai vào assignment.roles rồi giao việc cho '
             'vai đó (lead + subagent). Khi công tắc plans/lead-subagent.json bật, plan propose và plan amend từ chối hợp đồng này.')]


def notes(raw):
    """Facts about the host, not about the contract (beta report B4, 29/10): `plan lint` prints them on stderr, so they never change the exit code
    or the `lint: clean` line. Today one: an AI session that works under the hooks has no call counter, so budget.max_calls limits nothing there."""
    budget = raw.get('budget') if isinstance(raw, dict) else None
    calls = budget.get('max_calls') if isinstance(budget, dict) else None
    if type(calls) is not int: return []
    return [('budget_calls_untracked', f'budget.max_calls ({calls}) is not counted for an AI session that works under the hooks: nothing deducts its '
                                       'tool calls and plan report shows the calls as not counted; only runs that OneCrew executes itself are metered. '
                                       'Read it as a note for the reviewer, not as a limit.')]


def render(reasons, warnings=()):
    lines = [f'[{code}] {text}' for code, text in list(reasons) + list(warnings)]
    return '\n'.join(lines) if lines else 'lint: clean'
