"""TRANGE3: the one-line result a helper role opens its last reply with, and how a page shows it.

The rule (RULE_VI / RULE_EN): the role's final reply opens with exactly one line `Kết quả: <one Vietnamese sentence, at most 140 characters>`.
`line(text)` takes the first non-empty line of a reply, which must start with 'Kết quả:', and keeps the sentence after it only when `allowed()` says it is plain words (letters, digits, usual
punctuation; no path, code, long number, e-mail or web address). `shown(text)` is what a page prints: that sentence (raw False), or else the
reply's own words with secrets and paths masked, one line, at most 200 characters (raw True, printed in italics). Nothing is read or written
here beyond the string given; no ledger field is added by it.
"""
import re
import string
import unicodedata

PREFIX = 'Kết quả:'
LIMIT = 140
RAW_LIMIT = 200
KEY_LENGTH = 16            # a word this long that mixes letters and digits looks like a key or a hash, not a word
RULE_VI = ('Trong mỗi lần giao việc bằng Agent hoặc Task, dặn vai phụ mở lời trả cuối bằng đúng một dòng: '
           '`Kết quả: <một câu tiếng Việt ≤140 ký tự nói kết quả; không đường dẫn, mã, bí mật, tên người>`.')
RULE_EN = ('In every Agent or Task hand-over, tell the helper role to open its final reply with exactly one line: '
           '`Kết quả: <one sentence in Vietnamese, at most 140 characters, stating the result; no path, code, secret or person name>`.')

_VIETNAMESE = 'àáảãạăằắẳẵặâầấẩẫậđèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵ'
_LETTERS = frozenset(string.ascii_letters + _VIETNAMESE + _VIETNAMESE.upper())      # Latin and the Vietnamese accents: no Greek, Cyrillic, CJK...
_DIGITS = frozenset(string.digits)
_PUNCTUATION =frozenset(".,;:!?()-–—%'\"·…")
_LONG_NUMBER = re.compile(r'\d{6,}')
_EMAIL = re.compile(r'\S+@\S+')
# No address of any form, without chasing each one: a full stop right before a letter (accented or not: example.com, ví.vn, a.b, www.x, TP.HCM)
# and a colon followed by anything but a space or the end (http://x, data:,x, mailto:x) are refused. 'Xong. Đã', 'bản 2.5', 'Xong.' and 'kiểm 2.5:' pass.
_WEB = re.compile(r'\.(?=[' + re.escape(''.join(sorted(_LETTERS))) + r'])|:(?! |$)')


def allowed(sentence):
    """True when `sentence` is plain words of 1..140 characters: letters (Vietnamese included), digits, the plain space (no tab, line break or odd space) and the usual punctuation only;
    no '/', backslash or backtick, no run of 6 digits, no e-mail and no address (no full stop right before a letter, no colon before anything but a space)."""
    if not isinstance(sentence, str): return False
    sentence = unicodedata.normalize('NFC', sentence)
    if not sentence.strip() or len(sentence) > LIMIT: return False
    if not all(c in _LETTERS or c in _DIGITS or c == ' ' or c in _PUNCTUATION for c in sentence): return False
    if _LONG_NUMBER.search(sentence) or _EMAIL.search(sentence) or _WEB.search(sentence): return False
    if any(len(w) >= KEY_LENGTH and any(c.isdigit() for c in w) and any(c.isalpha() for c in w) for w in sentence.split()): return False   # a key-like word
    from .tracking_gop import mask          # late: it pulls the tracking modules in; the page's own mask also catches long letter-digit keys
    return mask(sentence, 1000) == sentence


def line(text):
    """The sentence a reply opens with: its first non-empty line must start with 'Kết quả:'; what follows, stripped, when `allowed()`; else None."""
    first = next((row.strip() for row in unicodedata.normalize('NFC', str(text or '')).splitlines() if row.strip()), '')      # the NFC text is what allowed() checks and what is returned
    if not first.startswith(PREFIX): return None
    sentence = first[len(PREFIX):].strip()
    return sentence if allowed(sentence) else None


def plain(text):
    """The words of `text` as one line, secrets, keys, e-mails and paths masked, at most 200 characters ('…' when cut)."""
    from .tracking_gop import mask          # the page's own mask (secrets, keys, e-mails, paths); late: it pulls the tracking modules in
    words = ' '.join(mask(str(text or ''), 20000).split())
    return words if len(words) <= RAW_LIMIT else words[:RAW_LIMIT - 1] + '…'


def shown(text):
    """{'text', 'raw'}: the result sentence of a reply (raw False), else its masked words (raw True); nothing at all gives ('', raw True)."""
    if not text or not str(text).strip(): return {'text': '', 'raw': True}
    sentence = line(text)
    return {'text': sentence, 'raw': False} if sentence else {'text': plain(text), 'raw': True}
