"""KHUON1: take the one ```diff block of an engine's answer and set right what is only form, never what is said.

take_diff(answer) -> {'v': 1, 'ok': bool, 'patch': str | None, 'fixed': [str], 'code': str | None, 'detail': str}.
Fixes (named in `fixed`): fence_indent, fence_title, blank_context, hunk_recount. Codes of a refusal: no_block, many_blocks, empty_block, bad_hunk.
No line is changed in any other way (trailing spaces stay); the patch returned ends with one newline.
"""
import re

VERSION = 1
CODES = ('no_block', 'many_blocks', 'empty_block', 'bad_hunk')
_OPEN = re.compile(r'^([ \t]*)```diff(.*)$')
_OTHER = re.compile(r'^[ \t]*```')
_CLOSE = re.compile(r'^[ \t]*```[ \t]*$')
_HUNK = re.compile(r'^@@ -(\d{1,9})(?:,(\d{1,9}))? \+(\d{1,9})(?:,(\d{1,9}))? @@(.*)$')


def _result(ok, patch=None, fixed=(), code=None, detail=''):
    return {'v': VERSION, 'ok': ok, 'patch': patch, 'fixed': list(fixed), 'code': code, 'detail': detail}


def _blocks(answer):
    """[(indent, title, lines)] of every closed ```diff block; other fences are skipped whole."""
    found, lines, i = [], answer.split('\n'), 0
    while i < len(lines):
        line = lines[i].rstrip('\r')
        opened = _OPEN.match(line)
        if opened or _OTHER.match(line):
            j = i + 1
            while j < len(lines) and not _CLOSE.match(lines[j].rstrip('\r')): j += 1
            if j < len(lines):
                if opened: found.append((opened.group(1), opened.group(2).strip(), lines[i + 1:j]))
                i = j
        i += 1
    return found


def _starts_header(lines, k):
    line = lines[k]
    return (line.startswith('@@ ') or line.startswith('diff --git ')
            or (line.startswith('--- ') and k + 2 < len(lines) and lines[k + 1].startswith('+++ ') and lines[k + 2].startswith('@@ ')))


def take_diff(answer):
    blocks = _blocks(answer if isinstance(answer, str) else '')
    if not blocks: return _result(False, code='no_block', detail='the answer holds 0 diff blocks, not exactly one')
    if len(blocks) > 1: return _result(False, code='many_blocks', detail=f'the answer holds {len(blocks)} diff blocks, not exactly one')
    indent, title, lines = blocks[0]
    fixed = []

    def note(name):
        if name not in fixed: fixed.append(name)
    if indent:
        lines = [l[len(indent):] if l.startswith(indent) else l for l in lines]
        note('fence_indent')
    if title: note('fence_title')
    while lines and not lines[-1].rstrip('\r'): lines.pop()
    if not lines: return _result(False, code='empty_block', detail='the ```diff block holds no line')
    out, k = [], 0
    while k < len(lines):
        line = lines[k]
        text, cr = (line[:-1], '\r') if line.endswith('\r') else (line, '')
        if not text.startswith('@@ '):
            out.append(line)
            k += 1
            continue
        match = _HUNK.match(text)
        if not match: return _result(False, code='bad_hunk', detail=f'line {k + 1}: a hunk header that cannot be read')
        k += 1
        body = []
        while k < len(lines) and not _starts_header(lines, k):
            body.append(lines[k])
            k += 1
        old = new = 0
        for n, b in enumerate(body):
            if not b.rstrip('\r'):
                body[n] = ' ' + b
                note('blank_context')
                old, new = old + 1, new + 1
            elif b[0] in ' ':
                old, new = old + 1, new + 1
            elif b[0] == '-': old += 1
            elif b[0] == '+': new += 1
            elif b[0] == '\\': pass
            else: return _result(False, code='bad_hunk', detail=f'a hunk line starts with {b[0]!r}: {b[:60]!r}')
        a, b_, c, d_, rest = match.groups()
        if (int(b_) if b_ is not None else 1) != old or (int(d_) if d_ is not None else 1) != new:
            out.append(f'@@ -{a},{old} +{c},{new} @@{rest}{cr}')
            note('hunk_recount')
        else: out.append(line)
        out.extend(body)
    return _result(True, '\n'.join(out) + '\n', fixed, None, 'fixed: ' + ', '.join(fixed) if fixed else '')
