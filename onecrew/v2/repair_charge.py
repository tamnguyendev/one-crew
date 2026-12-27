"""DUYETMUC47C: which verdict that did not pass uses up no repair round, because the machine was out of room and nothing failed. Pure.

Two cases only, read from the machine's receipt of the run, never from what a lead or a contract says:
- a reviewer call that ended on a usage limit, with no answer;
- a command check that ran out of time, after its script reported at least one group PASS and no group FAIL.
The script reports groups only when the contract declares config.groups = n and the script lies outside the repository (env_inputs): OneCrew then
gives the run a nonce in ONECREW_GROUP_NONCE and counts the lines "ONECREW-GROUP <nonce> <k> PASS|FAIL". The script removes the variable before
it starts the code under test and flushes every line. Output that cannot be read whole is charged, as before.
Code that hangs for ever also ends on a time limit with no FAIL: MAX_FREE is what stops that from repeating. The result stays inconclusive."""
import os
import re
from pathlib import Path

from . import providers
from ..ledger import LedgerError

ENV = 'ONECREW_GROUP_NONCE'
MAX_GROUPS = 60
SCRIPTS = ('.py', '.ps1', '.psm1', '.sh', '.bash', '.js', '.mjs', '.ts', '.cmd', '.bat', '.rb', '.pl')
MAX_FREE = 2            # per milestone since the owner's approval; from the third such verdict on it is charged as any other
QUOTA_REASON = 'người soát hết hạn mức'
TIMEOUT_REASON = 'hết giờ, chưa nhóm nào FAIL'


def outside_script(argv, env_inputs):
    """True: the script that is run (the first argument that names a script) is declared in env_inputs, so the counting script is not the
    candidate's. Code given inline or as a module is never counted, nor is a program named by a relative path (it is the candidate's)."""
    known = {os.path.normcase(os.path.normpath(p)) for p in env_inputs or []}
    program = str(argv[0]) if argv else ''
    if ('/' in program or '\\' in program) and not Path(program).is_absolute(): return False
    for i, a in enumerate(argv):                   # the program itself may be the script
        if i and a.casefold() in ('-c', '-m', '-command', '-encodedcommand', '/c'): return False
        if Path(a).suffix.casefold() in SCRIPTS: return Path(a).is_absolute() and os.path.normcase(os.path.normpath(a)) in known
    return False


def own_program(argv, roots):
    """True: the program is named by an absolute path inside the project, so it is the candidate's and may not report groups."""
    program = str(argv[0]) if argv else ''
    if not Path(program).is_absolute(): return False
    at = os.path.normcase(os.path.realpath(program))
    return any(at.startswith(os.path.normcase(os.path.realpath(r)) + os.sep) for r in roots)


def count(out, nonce, groups, err=b''):
    """{'groups': n, 'passed': [k], 'failed': bool, 'readable': bool} from the whole stdout of the run.
    Not readable: the output stops inside a line, or a line holds the nonce without being exactly a group line (glued to other output), or the nonce shows on stderr: a FAIL written there would be missed."""
    passed, failed, readable = set(), False, (not out or out.endswith(b'\n')) and nonce.encode() not in err
    for line in out.decode('utf-8', 'replace').splitlines():
        if nonce not in line: continue
        found = re.fullmatch(r'ONECREW-GROUP ' + re.escape(nonce) + r' ([0-9]{1,3}) (PASS|FAIL)[ \t]*', line)
        if not found or not 1 <= int(found[1]) <= groups: readable = False
        elif found[2] == 'PASS': passed.add(int(found[1]))
        else: failed = True
    return {'groups': groups, 'passed': sorted(passed), 'failed': failed, 'readable': readable}


RAW_CAP = 1_000_000      # the reviewer receipt keeps the last bytes of stdout: a full blob may have lost the start of an answer


def answered(receipt, read):
    """True: the reviewer of this receipt said something: a parsed answer, or words in the raw output of a call that then failed. `read` gives
    the bytes of a blob; what cannot be read counts as an answer."""
    if receipt.get('answer') or any(c.get('verdict') in ('pass', 'fail') for c in receipt.get('criteria') or []): return True
    if not receipt.get('raw'): return False
    try:
        raw = read(receipt['raw'])
    except (OSError, LedgerError, TypeError):
        return True
    return len(raw) >= RAW_CAP or providers.said(receipt.get('provider'), raw)


def mark(result, receipt, state, milestone_id, revision, read=None):
    """The fields the verdict event gets: none when it is charged. The ceiling is counted since the OWNER's approval: a record gives nothing back."""
    floor = state['owner_approved']['revision'] if state.get('owner_approved') else 0      # no owner approval: nothing resets the count
    used = sum(1 for v in state['verdicts'] if v['milestone'] == milestone_id and v['revision'] >= floor and not v.get('charged', True))
    why = uncharged(result, receipt, used, read)
    return {'charged': False, 'uncharged': why} if why else {}


def uncharged(result, receipt, free_used, read=None):
    """The reason this verdict uses up no repair round, or None: it is charged. `receipt`: the machine's receipt of this run; `free_used`: how
    many verdicts of the milestone were not charged since the owner's approval."""
    r = receipt or {}
    if result != 'inconclusive' or free_used >= MAX_FREE or r.get('artifact_sha') != r.get('artifact_sha_after'): return None
    if r.get('kind') == 'reviewer-receipt':
        quota = str(r.get('provider_error') or '').startswith(providers.QUOTA)
        return QUOTA_REASON if quota and not r.get('timed_out') and not answered(r, read) else None      # any answer may hold a FAIL
    groups = r.get('groups')
    if (r.get('kind') == 'command-receipt' and r.get('timed_out') and not r.get('error') and r.get('output_truncated') is False and groups
            and groups['readable'] and groups['passed'] and not groups['failed']):
        return TIMEOUT_REASON
    return None
