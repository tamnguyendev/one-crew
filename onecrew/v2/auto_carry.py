"""VONG1: carrying a lead's work home safely: key scan, dangerous paths, scope, intent record, commit from a private index (no push, no tag, no hook)."""
import base64
import binascii
import fnmatch
import hashlib
import os
import re
import shutil
import subprocess
import tempfile
import urllib.parse
from pathlib import Path

from ..ledger import LedgerError

AUTHOR = 'onecrew-auto'
KEY = re.compile(r'sk-ant-[A-Za-z0-9_-]{16,}|sk-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{30,}')
DANGER = ('.onecrew', '.claude', '.githooks', '.husky', '.github', '.vscode', '.kiro', '.devcontainer', '.mcp.json', '.envrc', 'claude.md', 'claude.local.md', 'agents.md')


def _decoded(text):
    """The texts a key can hide in: the text, its %-decoding, every base64 run (any alignment) and every hex run decoded."""
    out = [text, urllib.parse.unquote(text)]
    for run in re.findall(r'[A-Za-z0-9+/_-]{20,}={0,2}', text):
        for skip in range(4):
            part = run[skip:].rstrip('=')
            for fix in (base64.b64decode, base64.urlsafe_b64decode):
                try:
                    out.append(fix(part + '=' * (-len(part) % 4)).decode('latin-1'))
                except (binascii.Error, ValueError):
                    pass
    for run in re.findall(r'[0-9a-fA-F]{24,}', text):
        for skip in (0, 1):
            part = run[skip:]
            out.append(bytes.fromhex(part[:len(part) // 2 * 2]).decode('latin-1'))
    return out


def scan(texts):
    """Names of the texts (a name -> text map) that hold a key: plain, base64, hex or URL-encoded."""
    return [name for name, text in texts.items() if any(KEY.search(form) for form in _decoded(text))]


def in_scope(rel, owned):
    """scope.owned by exact name, directory prefix or * ? glob, case-folded; [ ] is part of a name, never a character class."""
    rel = rel.replace('\\', '/').casefold()
    for p in owned:
        p = p.replace('\\', '/').strip('/').casefold()
        if p in ('', '.') or rel == p or rel.startswith(p + '/'): return True
        if any(c in p for c in '*?') and fnmatch.fnmatchcase(rel, re.sub(r'\[', '[[]', p)): return True
    return False


def forbidden(rel, owned):
    """A dangerous path at any depth, any case: `.git` itself never; the rest only if scope.owned names that very path."""
    rel = rel.replace('\\', '/').casefold()
    parts = rel.split('/')
    if '.git' in parts: return True
    bad = any(x in DANGER or x.startswith('.git') or re.search(r'~\d', x) for x in parts)
    from .auto_block import CONTROL
    bad = bad or parts[-1] in CONTROL or parts[-1].endswith('.pth')       # files that steer python/pytest/npm unseen
    return bad and not any(p.replace('\\', '/').strip('/').casefold() == rel for p in owned)


def in_head(project, head, rel):
    try:
        git(project, 'cat-file', '-e', f'{head}:{rel}')
        return True
    except LedgerError:
        return False


def git(project, *args, env=None, data=None):
    clean = {k: v for k, v in os.environ.items() if not k.upper().startswith('GIT_')}
    cmd = ['git', '-c', 'core.hooksPath=' + os.devnull, '-c', 'core.fsmonitor=false', '-C', str(project), *args]
    done = subprocess.run(cmd, capture_output=True, input=data, env={**clean, **(env or {}), 'PYTHONUTF8': '1'})
    if done.returncode: raise LedgerError(f'git {args[0]} failed: ' + done.stderr.decode('utf-8', 'replace').strip()[:300])
    return done.stdout.decode('utf-8', 'replace').strip()


def head_of(project):
    return git(project, 'rev-parse', 'HEAD')


def dirty(project, paths):
    """Tracked paths whose work-tree or index copy differs from HEAD (the user's own uncommitted or staged work)."""
    specs = [':(literal)' + p for p in paths]
    out = set()
    for extra in ((), ('--cached',)):
        out.update(n for n in git(project, 'diff', '--name-only', '-z', *extra, 'HEAD', '--', *specs).split('\0') if n)
    return sorted(out)


def escapes(project, rel):
    """True if `rel` (or a parent folder inside the project) is a symlink, or it resolves outside the project."""
    root = Path(project)
    target = root / rel
    cur = target
    while cur != root and root in cur.parents:
        if cur.is_symlink(): return True
        cur = cur.parent
    try:
        target.resolve().relative_to(root.resolve())
    except ValueError:
        return True
    return False


def commit(project, paths, message, expect, notes=None, ref=None):
    """Commit `paths` (written or removed in the work tree) on the current branch from a private index: HEAD plus those paths only.
    The branch moves only if HEAD is still `expect`; the real index is touched for those paths alone. Once the branch has moved a failing
    real-index update does not raise: the new commit is returned and `notes` (a list) gets 'index_not_updated'."""
    ref = ref or git(project, 'symbolic-ref', '-q', 'HEAD')
    if not _on(project, ref, expect): raise LedgerError('head_moved: HEAD is not where the round started.')
    who = {'GIT_AUTHOR_NAME': AUTHOR, 'GIT_AUTHOR_EMAIL': AUTHOR + '@localhost', 'GIT_COMMITTER_NAME': AUTHOR, 'GIT_COMMITTER_EMAIL': AUTHOR + '@localhost'}
    data = b'\0'.join(p.encode('utf-8') for p in paths) + b'\0'
    folder = tempfile.mkdtemp(prefix='auto-index-')
    try:
        env = {**who, 'GIT_INDEX_FILE': str(Path(folder) / 'index')}
        git(project, 'read-tree', expect, env=env)
        git(project, 'update-index', '--add', '--remove', '-z', '--stdin', env=env, data=data)
        tree = git(project, 'write-tree', env=env)
        new = git(project, 'commit-tree', tree, '-p', expect, '-m', message, env=who)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    if not _on(project, ref, expect): raise LedgerError('head_moved: the branch or HEAD changed before the commit.')
    try:
        git(project, 'update-ref', '-m', 'onecrew auto', ref, new, expect)
    except LedgerError as error:
        raise LedgerError('head_moved: ' + str(error)) from None
    try:
        git(project, 'update-index', '--add', '--remove', '-z', '--stdin', data=data)
    except LedgerError:
        if notes is not None: notes.append('index_not_updated')
    return new


class _Changed(Exception):
    """A file changed in the project while the round was writing."""


def _on(project, ref, head):
    """HEAD is still the branch `ref` at commit `head`."""
    try:
        return git(project, 'symbolic-ref', '-q', 'HEAD') == ref and head_of(project) == head
    except LedgerError:
        return False


def make(ledger, name, call_id, head, sink, take_reply, emit, ref=None):
    """The hook sandbox_run.run calls instead of copying: carry(ctx) -> (applied, note). `sink` receives 'commit'.
    `ref` is the branch the round started on (default: the branch now)."""
    project = Path(ledger.project)
    if ref is None: ref = git(project, 'symbolic-ref', '-q', 'HEAD')

    def carry(ctx):
        text = ctx['last_text']
        if not take_reply(call_id, text)['ok']: return False, 'stale_call'
        owned, paths = ctx['contract']['scope']['owned'], ctx['changed'] + ctx['removed']
        texts = {r: Path(ctx['got'][r]).read_bytes().decode('latin-1') for r in ctx['changed']}
        texts.update({'<last text>': text, '<changes.patch>': ctx['patch']})
        hits = scan(texts)
        if hits: return False, 'key_may_have_leaked: ' + ', '.join(hits[:5]) + ' (revoke the key, it may be exposed)'
        if text.lstrip().startswith('NEEDS_QUESTION:'): return False, 'needs_question'
        bad = [r for r in paths if forbidden(r, owned)]
        if bad: return False, 'forbidden_path: ' + ', '.join(bad[:5])
        bad = [r for r in paths if not in_scope(r, owned)]
        if bad: return False, 'outside_scope: ' + ', '.join(bad[:5])
        bad = [r for r in paths if escapes(project, r)]
        if bad: return False, 'forbidden_path: ' + ', '.join(bad[:5])
        if head_of(project) != head: return False, 'head_moved'
        bad = [r for r in ctx['removed'] if not in_head(project, head, r)]
        if bad: return False, 'untracked_removed: ' + ', '.join(bad[:5])
        bad = [r for r in ctx['changed'] if r in ctx['manifest'] and not in_head(project, head, r)]
        if bad: return False, 'untracked_changed: ' + ', '.join(bad[:5])
        bad = dirty(project, paths)
        if bad: return False, 'dirty_path: ' + ', '.join(bad[:5])
        emit('auto.intent', {'plan': name, 'call_id': call_id, 'files': [
            {'path': r, 'old': ctx['manifest'].get(r), 'new': hashlib.sha256(Path(ctx['got'][r]).read_bytes()).hexdigest() if r in ctx['got'] else None} for r in paths]})
        before = {r: ((project / r).read_bytes() if (project / r).is_file() else None) for r in paths}
        notes = []

        def untouched(r):               # the file is still what the round saw: nobody changed it in between
            now = (project / r).read_bytes() if (project / r).is_file() else None
            if now != before[r]: raise _Changed(r)
        try:
            if not _on(project, ref, head): raise LedgerError('head_moved: the branch or HEAD changed before the write.')
            for r in ctx['changed']:
                untouched(r)
                (project / r).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ctx['got'][r], project / r)
            for r in ctx['removed']:
                untouched(r)
                (project / r).unlink(missing_ok=True)
            sink['commit'] = commit(project, paths, f'onecrew auto: {name} ({call_id[:8]})', head, notes, ref)
        except (LedgerError, OSError, _Changed) as error:
            left = []
            for r, old in before.items():           # put back only what this round wrote; a file someone else changed is left alone
                path = project / r
                try:
                    now = path.read_bytes() if path.is_file() else None
                    mine = Path(ctx['got'][r]).read_bytes() if r in ctx['changed'] else None
                    if now == old: continue
                    if now != mine: left.append(r); continue
                    if old is None: path.unlink(missing_ok=True)
                    else: path.write_bytes(old)
                except OSError:
                    left.append(r)
            text = str(error)
            if isinstance(error, _Changed): text = 'project_changed: ' + text
            elif not text.startswith('head_moved'): text = 'head_moved: ' + text
            tail = '; left: ' + ', '.join(left[:5]) if left else ''
            return False, text[:200 - len(tail)] + tail
        return True, (notes[0] if notes else None)
    return carry
