"""The shared door of the exchange records (TDCHUNG): what the agents of a task tell each other, recorded by any writer the same way.

A writer (the session hook, a runner that opens the parts of a task, a later adapter) declares itself with a Writer: its name (the record's
`source`), the vendor it speaks for, the unit of the tokens it reports and whether it observes identity. The door checks a record against that
declaration, masks and cuts its words and writes it as an event of kind KIND. It refuses what the writer did not declare (a token count without
a declared unit, another unit, an observed identity, a vendor) and writes nothing then.

This module names no vendor and imports no module of one host; each writer reads its own events and hands the door plain fields.
The masking of the words (TRAODOI) lives here: `masked`, SECRET_MASKS and `clean`.
A writer that declares `whole` (HOITHOAI) keeps its whole texts: masked over all (`masked_whole`), stored by sha256 within WHOLE_CAP and a Room.
"""
import datetime as dt
import hashlib
import json
import math
import os
import re
import unicodedata
import uuid

from ..ledger import LedgerError

KIND = 'hook.exchange'
CUT = 2000
# Only this much of a text is masked: the shared filters take quadratic time on a long run without spaces, and the hook has 10 seconds.
MASK_WINDOW = 2 * CUT
WHOLE_CAP = 2_000_000       # bytes of a whole masked text (UTF-8) a writer may store: the store's file cap (snapshots.MAX_FILE)
DIRECTIONS = ('delegate', 'return', 'send', 'receive', 'internal')
ROLES = ('lead', 'subagent', 'session', 'new_session', 'worker')
IDENTITIES = ('declared', 'observed')
WRITER_NAME = re.compile(r'[a-z][a-z0-9_.-]{0,59}')
ITEM_CODE = re.compile(r'[A-Za-z][A-Za-z0-9_.-]{0,39}')
INPUT_FIELDS = frozenset(('session', 'direction', 'from', 'to', 'keys', 'text', 'label', 'model', 'vendor', 'identity', 'items', 'spent', 'unit',
                          'host', 'once', 'observed_at'))
# The record as written. The first group is what a record has had since TRAODOI; the second group came with TDCHUNG, and a record without
# them (an outbox line of the older release, an older ledger) reads as None.
OLD_FIELDS = ('schema', 'source', 'session', 'direction', 'from', 'to', 'keys', 'observed_at', 'text', 'cut_from', 'label', 'host', 'spool_id')
NEW_FIELDS = ('vendor', 'model', 'identity', 'items', 'spent', 'unit', 'sha', 'capped')


class Refused(LedgerError):
    """A record the door does not write; `.code` says why."""

    def __init__(self, code, detail=''):
        super().__init__(f'{code}: {detail}' if detail else code)
        self.code = code


# Chat can contain quoted config values spanning lines, or a credential on the
# line below its label. Mask these before running the shared per-line filter.
_CHAT_CREDENTIAL = re.compile(
    r"""(?ix)(\b[\w.-]*(?:password|passwd|pwd|token|secret|api[_-]?key|access[_-]?key|private[_-]?key|authorization)"""
    r"""["']?[ \t]*[:=][ \t]*)(?:"(?:\\.|[^"\\])*(?:"|\Z)|'(?:\\.|[^'\\])*(?:'|\Z)|\r?\n[ \t]*[^\r\n]+)""")

# The enclosed forms of a value after a password or credential name, one rule for the Vietnamese and the English pattern: a ``` or ~~~ block,
# whole; a YAML block ("|", ">-"), with the indented lines under it; a quoted value, straight or curly, with the rest of the line its quote ends
# on, or to the end of the text (no way of escaping a quote can leave a part).
#   Horizontal space is [^\S\n] everywhere, so a no-break space (U+00A0) counts as space.
#   After a quoted value's closing quote, the rest of its line goes; a quote of the same kind in that rest ("ab""cd", a quote left open) opens
# another quoted value, which goes to its closing quote, or, with none, to the next blank line or the end of the text.
_PARAGRAPH = r"""[^\n]*(?:\n(?![^\S\n]*(?:\n|\Z))[^\n]*)*"""


def _curly(opening, closing):
    """A value in curly or angle quotes, with the same rule after its closing quote: the opening quote met again opens another value."""
    return (opening + '[^' + closing + r']*(?:' + closing + r'|\Z)(?:[^\n' + opening + ']|' + opening + '(?:[^' + closing + ']*' + closing + '|'
            + _PARAGRAPH + '))*')


_ENCLOSED =(r"""(?:```[\s\S]*?(?:```|\Z)|~~~[\s\S]*?(?:~~~|\Z))[^\n]*"""
             r"""|[|>][-+0-9]*[^\S\n]*(?:#[^\n]*)?(?=\n|\Z)(?:\n(?:[^\S\n]+[^\n]*|(?=\n)))*"""
             r"""|\\*(?P<q>["'`])(?:\\[\s\S]|(?!(?P=q))[^\\])*(?:(?P=q)|\\?\Z)"""
             r"""(?:(?!(?P=q))[^\n]|(?P=q)(?:(?:\\[\s\S]|(?!(?P=q))[^\\])*(?P=q)|""" + _PARAGRAPH + r"""))*"""
             r"""|\\*(?:""" + '|'.join(_curly(*pair) for pair in ('“”', '‘’', '«»')) + r""")""")
# A value that starts on a line below its name goes with everything up to the next blank line (a list, a quote over lines, several lines), and on
# past blank lines for as long as what follows them still opens like a list or quote item
_BLOCK = _PARAGRAPH +r"""(?:\n(?:[^\S\n]*\n)+(?=[^\S\n]*(?:[-*+>]|\d+[.)]))""" + _PARAGRAPH + r""")*"""
_SEPARATOR = r"""["'`*\\]*[^\S\n]*(?::=|=>|[:=])"""
# the names, each with a few words allowed before the separator: "API key for admin:", "mật khẩu của tôi là:"; a Vietnamese one may carry a
# suffix ("mat_khau_admin", "matkhau1")
_ENGLISH_NAME = (r"""(?:password|passwd|pwd|token|secret|(?:api|access|private)(?:[^\S\n]|[_-])*key|authorization)s?"""
                 r"""(?:[^\S\n]+[^\s:=]+){0,4}""")
_VIETNAMESE_NAME = (r"""(?<![^\W_])(?:mật|mat)(?:[^\S\n]|[_-])*(?:khẩu|khau|mã|ma)(?![^\W\d_])(?:[\d_.-][\w.-]*)?"""
                    r"""(?:[^\S\n]+[^\s:=]+){0,8}""")


def _credential(name, bare):
    """The pattern of "name, separator, value"; group 1 is all but the value. A value on a line below goes with its whole block; on the name's
    own line an enclosed value goes, and `bare` says what an unquoted one takes ('(?!)': nothing)."""
    return re.compile(r'(?i)(' + name + _SEPARATOR + r'(?:[^\S\n]|\*)*(?P<below>\n[\s*]*)?)(?(below)(?=\S))(?:' + _ENCLOSED
                      + r'|(?(below)|' + bare + r'))(?(below)' + _BLOCK + r')')


# Secrets known by their own shape: a PEM block of any kind, whole; a key with a known prefix. For the exchange records they are masked FIRST
# (masked), before every pattern keyed on a name: such a pattern takes the first word of a value, which would eat the "-----BEGIN" of a block.
_PEM_BLOCK = re.compile(r'-----BEGIN[^\n]*?-----.*?(?:-----END[^\n]*?-----|\Z)', re.S)
# (a bare "sk-" must start a word and be followed by 20 or more key characters, so "task-..." and short words stay)
_PREFIXED_KEY = re.compile(r'(?:gh[pousr]_|github_pat_|sk-ant-|sk-proj-)[A-Za-z0-9_\-]*|(?<![A-Za-z0-9])sk-[A-Za-z0-9_\-]{20,}'
                           r'|AKIA[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9-]+|AIza[\w-]{35}')
# a bare value on a name's own line: its first word, and with "Bearer" or "Basic" the word after the scheme too
_BARE_VALUE = r'(?:(?:Bearer|Basic)[^\S\n]+)?\S+'
# The secrets the shared redaction does not cover: PEM blocks of any kind, the key prefixes of well-known services, e-mail addresses, a password
# named in Vietnamese. The merged page (tracking_gop) adds its path patterns to these; the exchange records keep file paths (owner choice, TRAODOI).
SECRET_MASKS = [
    # secrets known by their shape FIRST, for every user of this list (the merged page has no step before it): a name takes a value's first word
    (_PEM_BLOCK, '[đã che khóa riêng]'),
    (_PREFIXED_KEY, '[đã che khóa]'),
    # "mật khẩu: x", "mat khau=x", "mật mã: x"; the words without a separator are ordinary talk and stay
    (_credential(_VIETNAMESE_NAME, _BARE_VALUE), r'\1[withheld]'),
    # letters with marks too ("nguyễn.x@..."), and the other characters an address may have before the "@"; after it, any domain of two or more
    # labels (letters, digits, hyphens: punycode "xn--p1ai" too) or an address literal "[10.0.0.1]"
    (re.compile(r"""[\w.%+\-'/=!#$&*?^`{|}~]+[@＠](?:\[[^\]\s]+\]|[\w-]+(?:\.[\w-]+)+)"""), '[đã che email]'),
]


# Under an English credential name, for the exchange records (masked), in two passes. BEFORE the shared filters: an enclosed value and a value on
# the lines below, because those filters end a value at the first closing quote (a doubled quote "ab""cd" would leave the rest); and "Bearer x" or
# "Basic x" with both words, because they would take the scheme as the value and leave a short key. AFTER them: a bare value on the name's own
# line that they did not know ("tokens: x").
_QUOTED_CREDENTIAL = _credential(_ENGLISH_NAME, r'(?:Bearer|Basic)[^\S\n]+\S+')
_BARE_CREDENTIAL = _credential(_ENGLISH_NAME, _BARE_VALUE)


def clean(value, limit):
    from .diagnostics import redact
    if not isinstance(value, str): return None
    return redact(_CHAT_CREDENTIAL.sub(r'\1[withheld]', value), line_limit=None)[0][:limit]


def masked(value):
    """(text, length): `value` with its secrets masked (the shared redaction, then SECRET_MASKS), file paths kept; ('', 0) when it is not text.
    Of a text longer than MASK_WINDOW only that window is read. A secret the window's edge splits in two may go unrecognised, so the last
    CUT characters of the masked window are dropped too: nothing near the edge is kept. `length` is the length of the masked text;
    beyond the window it is only APPROXIMATE (the masked window plus the rest as it was)."""
    if not isinstance(value, str): return '', 0
    window = unicodedata.normalize('NFC', value[:MASK_WINDOW])       # a decomposed "mật khẩu" is the same name
    window = _PREFIXED_KEY.sub('[withheld]', _PEM_BLOCK.sub('[withheld]', window))       # secrets known by their shape go before any name
    # clean is the shared filter (not in this change): it adds the forms this file does not name (Bearer, headers, URL and flag passwords, ...)
    text = _BARE_CREDENTIAL.sub(r'\1[withheld]', clean(_QUOTED_CREDENTIAL.sub(r'\1[withheld]', window), None))
    for pattern, word in SECRET_MASKS: text = pattern.sub(word, text)
    text = text.encode('utf-8', 'replace').decode('utf-8')       # a lone surrogate must not stop the hook from writing its rows
    rest = len(value) - MASK_WINDOW
    if rest <= 0: return text, len(text)
    return text[:max(0, len(text) - CUT)], len(text) + rest


def _changed(window):
    """The stretches of `window` (positions in it) that masked() replaced by [withheld]."""
    out = masked(window)[0]
    if out == window: return []
    # the shared filter gives no positions: its kept pieces are found in the window in order (one linear scan), one stretch at each
    # [withheld], so what is shown is exactly what masked() shows; when they do not fit, all it changed is withheld
    kept, spans = out.split('[withheld]'), []
    at = len(kept[0]) if window.startswith(kept[0]) else -1
    for i, piece in enumerate(kept[1:], 1):
        end = (len(window) - len(piece) if i == len(kept) - 1 else window.find(piece, at + 1)) if at >= 0 else -1
        if end < at + 1 or not window.startswith(piece, end):
            at = -1
            break
        if window[at:end] != '[withheld]': spans.append((at, end))        # one the shapes put stays as it is
        at = end + len(piece)
    if at == len(window): return spans
    head = len(os.path.commonprefix([window, out]))
    return [(head, len(window) - len(os.path.commonprefix([window[head:][::-1], out[head:][::-1]])))]


def _spans(text):
    """The stretches of `text` (source positions, merged) that its windows withhold."""
    spans = []
    for start in range(0, len(text) - CUT, CUT):
        window = text[start:start + MASK_WINDOW]
        if start and '\n' not in text[start - 1:start + 1]:
            # mid-line: read after a neutral 'x ' (the window before reads its start in true context); its last 2 characters as it has them
            found = [(max(0, lo - 2), hi - 2) for lo, hi in _changed('x ' + window[:MASK_WINDOW - 2]) if hi > 2]
            if len(window) > MASK_WINDOW - 2: found += [s for s in _changed(window) if s[0] and s[1] > MASK_WINDOW - 2]
        else: found = _changed(window)
        spans += [(start + lo, start + hi) for lo, hi in found]
    out = []
    for lo, hi in sorted(spans):
        if out and lo <= out[-1][1] + 8: out[-1] = (out[-1][0], max(out[-1][1], hi))        # spans that touch, or keep under 8 characters between, are one
        else: out.append((lo, hi))
    return out


def masked_whole(value):
    """The whole of `value` masked ('' when it is not text): the shape forms over all of it, then masked() on windows of MASK_WINDOW source
    characters that start every CUT (each character lies in two, a secret of up to CUT characters whole in one). What any window changed,
    in source positions, is withheld; the rest is the source as it was."""
    if not isinstance(value, str): return ''
    text = unicodedata.normalize('NFC', value.encode('utf-8', 'replace').decode('utf-8'))
    text = _PREFIXED_KEY.sub('[withheld]', _PEM_BLOCK.sub('[withheld]', text))
    if len(text) <= MASK_WINDOW: return masked(text)[0]
    pieces, at = [], 0
    for lo, hi in _spans(text):
        pieces += [text[at:lo], '[withheld]']
        at = hi
    return ''.join(pieces) + text[at:]


# ---- the writer's declaration -----------------------------------------------------------------------------------------------------------------

class Writer:
    """What a writer says about itself. Whatever it does not say is refused by the door: it has no vendor, reports no tokens and observes no
    identity unless it says so."""

    def __init__(self, name, vendor=None, token_unit=None, observes_identity=False, whole=False):
        if not (isinstance(name, str) and WRITER_NAME.fullmatch(name)): raise Refused('bad_writer', 'the name: lower-case letters, digits, _ . -')
        for field, value in (('vendor', vendor), ('token_unit', token_unit)):
            if value is not None and not (isinstance(value, str) and 0 < len(value) <= 60): raise Refused('bad_writer', f'{field}: text of 1 to 60 characters')
        self.name, self.vendor, self.token_unit, self.observes_identity = name, vendor, token_unit, bool(observes_identity)
        self.whole = bool(whole)        # HOITHOAI: this writer keeps whole texts (masked over all, stored by sha256)


def writer_of(declaration):
    """The Writer an adapter's declaration describes, read by its attributes (an attribute it lacks is a promise it did not make): vendor =
    `provider`; token_unit only when it declares `token_report` and the unit is not 'unknown'; observes_identity when it declares
    `identity_observed`."""
    features = getattr(declaration, 'features', None)
    has = getattr(declaration, 'has', None)
    declares = lambda name: (name in features) if features is not None else bool(has(name)) if callable(has) else False
    unit = getattr(declaration, 'token_unit', None)
    return Writer(declaration.name, vendor=getattr(declaration, 'provider', None) or None,
                  token_unit=unit if declares('token_report') and unit and unit != 'unknown' else None,
                  observes_identity=declares('identity_observed'))


# ---- checking and preparing a record ------------------------------------------------------------------------------------------------------------

def _text(value, code, empty=False):
    if not isinstance(value, str) or (not empty and not value.strip()): raise Refused(code)
    return value


def _short(value, limit):
    """A name or identifier: masked, then cut; None when there is none."""
    return masked(value)[0].strip()[:limit] or None


def _party(value, field):
    if not isinstance(value, dict) or value.get('role') not in ROLES or set(value) - {'role', 'id', 'name'}:
        raise Refused('bad_party', field)
    for part in ('id', 'name'):
        if value.get(part) is not None and not isinstance(value[part], str): raise Refused('bad_party', f'{field}.{part}')
    return {'role': value['role'], 'id': _short(value.get('id'), 200), 'name': _short(value.get('name'), 200)}


def _keys(value):
    if not (isinstance(value, list) and 1 <= len(value) <= 20 and all(isinstance(k, str) and 0 < len(k) <= 300 for k in value)): raise Refused('no_keys')
    return list(value)


def _items(value):
    if value is None: return None
    if not (isinstance(value, list) and 1 <= len(value) <= 20 and all(isinstance(i, str) and ITEM_CODE.fullmatch(i) for i in value)): raise Refused('bad_items')
    return list(value)


def _number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0


def _host(value):
    if value is None: return None
    if not (isinstance(value, dict) and len(value) <= 10 and all(isinstance(k, str) and k and len(k) <= 60 for k in value)
            and all(v is None or isinstance(v, str) for v in value.values())):
        raise Refused('bad_host')
    return {k: (None if v is None else _short(v, 200)) for k, v in value.items()}


def _time(value):
    if value is None: return dt.datetime.now(dt.timezone.utc).isoformat()
    try:
        dt.datetime.fromisoformat(value)
    except (TypeError, ValueError):
        raise Refused('bad_text', 'observed_at') from None
    return value


def _spool(session, once):
    if once is None: return uuid.uuid4().hex
    once = [once] if isinstance(once, str) else once
    if not (isinstance(once, list) and once and all(o is None or isinstance(o, str) for o in once)): raise Refused('bad_text', 'once')
    return hashlib.sha256(json.dumps([session, *once]).encode('utf-8')).hexdigest()


def _whole(text, room):
    """(body, length, bytes to store or None, extra fields) of a text of a writer that keeps whole texts; `capped` says which cap kept the head only."""
    if len(text.encode('utf-8', 'replace')) > WHOLE_CAP:          # bytes, before any masking: its head only, CUT characters masked in full
        return masked_whole(text[:MASK_WINDOW + CUT]), len(text), None, {'capped': 'text'}
    body = masked_whole(text)
    if len(body) <= CUT: return body, len(body), None, {}
    data = body.encode('utf-8')
    sha = hashlib.sha256(data).hexdigest()
    cap = 'text' if len(data) > WHOLE_CAP else 'run' if room is not None and sha not in room.seen and len(data) > room.left else None
    if cap: return body, len(body), None, {'capped': cap}
    return body, len(body), data, {'sha': sha}


def prepare(writer, fields):
    """The record `writer` may write for `fields`: checked against the writer's declaration, filled, masked and cut. Writes nothing. Refused
    (with a code) when a field is wrong or says more than the writer declared."""
    return _prepare(writer, fields)[0]


def _prepare(writer, fields, room=None):
    """(record, whole masked text to store or None): prepare() and, for a writer that keeps whole texts, the bytes its `sha` names."""
    if not isinstance(fields, dict): raise Refused('unknown_field', 'fields')
    if set(fields) - INPUT_FIELDS: raise Refused('unknown_field', ', '.join(sorted(map(str, set(fields) - INPUT_FIELDS))))
    session = fields.get('session')
    if not (isinstance(session, str) and 0 < len(session) <= 200): raise Refused('bad_session')
    direction = fields.get('direction')
    if direction not in DIRECTIONS: raise Refused('bad_direction')
    sender, receiver = _party(fields.get('from'), 'from'), _party(fields.get('to'), 'to')
    keys = _keys(fields.get('keys'))
    text = _text(fields.get('text'), 'bad_text', empty=direction == 'internal')
    body, length, whole, extra = _whole(text, room) if getattr(writer, 'whole', False) else (*masked(text), None, {})
    label = fields.get('label')
    if label is not None: label = _short(_text(label, 'bad_text', empty=True), 160)
    model = fields.get('model')
    if model is not None:
        if not (isinstance(model, str) and 0 < len(model) <= 120): raise Refused('bad_model')
        model = masked(model)[0].strip() or None
    vendor = fields.get('vendor')
    if vendor is None: vendor = writer.vendor
    elif writer.vendor is None or vendor != writer.vendor: raise Refused('vendor_not_declared', f'{writer.name} declares no such vendor')
    identity = fields.get('identity')
    if identity is None: identity = 'declared' if vendor or model else None
    elif identity not in IDENTITIES: raise Refused('bad_identity')
    elif identity == 'observed' and not writer.observes_identity: raise Refused('identity_not_declared', f'{writer.name} does not observe identity')
    items = _items(fields.get('items'))
    spent, unit = fields.get('spent'), fields.get('unit')
    if spent is None:
        if unit is not None: raise Refused('bad_spent', 'a unit without an amount')
    else:
        if not _number(spent): raise Refused('bad_spent')
        if writer.token_unit is None: raise Refused('token_not_declared', f'{writer.name} declares no token unit')
        if unit != writer.token_unit: raise Refused('unit_mismatch', f'{writer.name} reports in {writer.token_unit}')
    return {'schema': 1, 'source': writer.name, 'vendor': vendor, 'model': model, 'identity': identity, 'session': session, 'direction': direction,
            'from': sender, 'to': receiver, 'keys': keys, 'observed_at': _time(fields.get('observed_at')), 'text': body[:CUT],
            'cut_from': length if length > len(body[:CUT]) else None, 'label': label, 'items': items, 'spent': spent, 'unit': unit,
            'host': _host(fields.get('host')), 'spool_id': _spool(session, fields.get('once')), **extra}, whole


def check(record):
    """The shape of a record that was prepared (a line read back from an outbox): Refused when it is not one the door would have written."""
    if not isinstance(record, dict): raise Refused('unknown_field', 'record')
    extra = set(record) - set(OLD_FIELDS) - set(NEW_FIELDS)
    if extra: raise Refused('unknown_field', ', '.join(sorted(map(str, extra))))
    if set(OLD_FIELDS) - set(record): raise Refused('unknown_field', 'missing: ' + ', '.join(sorted(set(OLD_FIELDS) - set(record))))
    if record['schema'] != 1 or isinstance(record['schema'], bool): raise Refused('unknown_field', 'schema')
    if not (isinstance(record['source'], str) and WRITER_NAME.fullmatch(record['source'])): raise Refused('bad_writer')
    if not (isinstance(record['session'], str) and 0 < len(record['session']) <= 200): raise Refused('bad_session')
    if record['direction'] not in DIRECTIONS: raise Refused('bad_direction')
    for side in ('from', 'to'):
        party = record[side]
        if not (isinstance(party, dict) and set(party) == {'role', 'id', 'name'} and party['role'] in ROLES
                and all(party[k] is None or (isinstance(party[k], str) and len(party[k]) <= 200) for k in ('id', 'name'))):
            raise Refused('bad_party', side)
    _keys(record['keys'])
    text = record['text']
    if not isinstance(text, str) or len(text) > CUT: raise Refused('bad_text')       # empty is fine: a long text can mask down to nothing near its edge
    if record['cut_from'] is not None and not (isinstance(record['cut_from'], int) and not isinstance(record['cut_from'], bool)
                                               and record['cut_from'] > len(text)): raise Refused('bad_text', 'cut_from')
    if record['label'] is not None and not (isinstance(record['label'], str) and len(record['label']) <= 160): raise Refused('bad_text', 'label')
    if not isinstance(record['observed_at'], str): raise Refused('bad_text', 'observed_at')
    _time(record['observed_at'])
    if not (isinstance(record['spool_id'], str) and record['spool_id']): raise Refused('bad_text', 'spool_id')
    if record.get('vendor') is not None and not (isinstance(record['vendor'], str) and 0 < len(record['vendor']) <= 60): raise Refused('vendor_not_declared')
    if record.get('identity') not in (None, *IDENTITIES): raise Refused('bad_identity')
    model = record.get('model')
    if model is not None and not (isinstance(model, str) and 0 < len(model) <= 120): raise Refused('bad_model')
    _items(record.get('items'))
    spent, unit = record.get('spent'), record.get('unit')
    if (spent is None) != (unit is None) or (spent is not None and not (_number(spent) and isinstance(unit, str) and unit)): raise Refused('bad_spent')
    host = record['host']
    if host is not None and not (isinstance(host, dict) and len(host) <= 10 and all(isinstance(k, str) for k in host)
                                 and all(v is None or isinstance(v, str) for v in host.values())): raise Refused('bad_host')
    if 'sha' in record and not (isinstance(record['sha'], str) and re.fullmatch('[0-9a-f]{64}', record['sha'])): raise Refused('bad_text', 'sha')
    if 'capped' in record and record['capped'] not in ('text', 'run'): raise Refused('bad_text', 'capped')


# ---- writing --------------------------------------------------------------------------------------------------------------------------------

def write(ledger, conn, task_id, record, extra=None):
    """Write a prepared record to the ledger as an event of KIND on `task_id`, inside the caller's write transaction. `extra`: more fields the
    writer keeps beside the record (the target a line was bound to), not checked here. True when written; False when the same `spool_id` is
    already there (the record is then not written again)."""
    from . import plan
    check(record)
    if conn.execute("SELECT 1 FROM events WHERE task_id=? AND kind=? AND json_extract(payload,'$.spool_id')=?",
                    (task_id, KIND, record['spool_id'])).fetchone(): return False
    plan.emit(ledger, conn, task_id, KIND, dict(record, **(extra or {})))
    return True


class Room:
    """What a run may still store of whole texts, in bytes."""

    def __init__(self, left):
        self.left, self.seen = left, set()


def record(ledger, task_id, writer, fields, room=None):
    """The door of a writer that runs in OneCrew: prepare, then write in one write transaction. The record written, or None when the same one
    (`once`) is already there. Refused (nothing written) when the writer may not say it. A whole text is stored before its row (within `room`)."""
    prepared, whole = _prepare(writer, fields, room)
    if whole is not None:
        from ..snapshots import Snapshots
        Snapshots(ledger.state_root).blob(whole)
        if room is not None and prepared['sha'] not in room.seen:      # a run pays once for each text it stores, wherever else it is stored
            room.seen.add(prepared['sha'])
            room.left -= len(whole)
    with ledger.transaction(write=True) as conn:
        return prepared if write(ledger, conn, task_id, prepared) else None
