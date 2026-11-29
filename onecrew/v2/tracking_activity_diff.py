"""Show a v1 edit from its recorded intent and receipt. Never open the source or workspace."""
import difflib
import json

from ..ledger import LedgerError, content_hash
from ..snapshots import bytes_hash, check_alone, scoped_path
from . import tracking
from .diagnostics import redact


MAX_TEXT = 24000
MAX_LINES = 600
MAX_READS = 16


def receipt_result(store, key, action):
    if not isinstance(key, str) or not tracking.HEX64.fullmatch(key):
        return None
    path = store.root / 'blobs' / key
    try:
        if path.resolve() != path or path.stat().st_size > tracking.EVIDENCE_CAP:
            return None
        with path.open('rb') as stream:
            check_alone(stream.fileno(), path, 'Tracking receipt')
            data = stream.read(tracking.EVIDENCE_CAP + 1)
        if len(data) > tracking.EVIDENCE_CAP or bytes_hash(data) != key:
            return None
        record = json.loads(data)
        if isinstance(record, dict) and record.get('action') == action and isinstance(record.get('result'), dict):
            return record['result']
    except (OSError, ValueError, RuntimeError, LedgerError, RecursionError):
        pass
    return None


def text_hash(text):
    return bytes_hash(text.encode('utf-8'))


def _diff(path, before, after):
    # Redact whole documents, so a hunk starting inside a private-key block cannot expose its body.
    for text in (before, after):
        if len(text) > MAX_TEXT or len(text.splitlines()) > MAX_LINES:
            return None
        _, policy = redact(text)
        if policy['lines_withheld'] or policy['lines_cut'] or any(not c.isprintable() and c not in '\n\r\t' for c in text):
            return None
    if redact(path)[0] != path:
        return None
    lines = difflib.unified_diff(before.splitlines(keepends=True), after.splitlines(keepends=True),
                                 fromfile='a/' + path, tofile='b/' + path)
    display = ''.join(line if line.endswith('\n') else line + '\n\\ No newline at end of file\n' for line in lines)
    return display if 0 < len(display) <= MAX_TEXT else None


def _original(conn, store, row, path, expected, old):
    if text_hash(old) == expected:
        return old  # An exact full-file replacement needs no separate read receipt.
    # Reads are scoped by the task's preceding checkpoint, the path, and an independently hashed full image.
    reads = conn.execute("""SELECT json_extract(r.value,'$.blob') FROM events p, json_each(p.payload,'$.receipts') r
                            WHERE p.seq=? AND json_extract(r.value,'$.action')='read'
                              AND json_extract(r.value,'$.successful')=1
                            ORDER BY CAST(r.key AS INTEGER) DESC LIMIT ?""", (row['prior'], MAX_READS))
    for entry in reads:
        result = receipt_result(store, entry[0], 'read')
        if result and result.get('path') == path and result.get('sha256') == expected:
            text = result.get('text')
            if isinstance(text, str) and len(text) <= MAX_TEXT and text_hash(text) == expected:
                return text
    return None


def edit_diff(conn, store, row, path, candidate):
    """The preceding checkpoint must have sealed this exact replacement before a single new receipt."""
    encoded = row['arguments']
    if not isinstance(encoded, str) or len(encoded) > tracking.EVIDENCE_CAP:
        return None
    try:
        scoped_path(path)
        args = json.loads(encoded)
        if not isinstance(args, dict) or args.get('path') != path or content_hash(args) != row['intent_hash']:
            return None
        old, new, expected = args.get('old'), args.get('new'), args.get('expected_sha256')
        if not isinstance(old, str) or not old or not isinstance(new, str) or len(old) + len(new) > MAX_TEXT:
            return None
        if not isinstance(expected, str) or not tracking.HEX64.fullmatch(expected):
            return None
        before = _original(conn, store, row, path, expected, old)
        if before is None or before.count(old) != 1:
            return None
        after = before.replace(old, new, 1)
        if text_hash(after) == candidate:
            return _diff(path, before, after)
    except (ValueError, TypeError, LedgerError, RecursionError):
        pass
    return None
