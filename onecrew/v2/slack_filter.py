"""slack_filter: the only door between what the ledger says and the words sent to a phone.

A message is built from a status code, a number, a time and a task name that passed an allowlist. No other free text gets in, so no path, address,
key, e-mail or mention can leave the machine in a message."""
import datetime
import re
import unicodedata

CODE_PREFIX = re.compile(r'[A-Z][A-Z0-9_-]{1,15}:\s*')
KINDS = ('approve', 'request', 'owner_try', 'accept', 'stopped', 'worker_silent')
PUNCTUATION = frozenset('.,;-_()%+')                 # no question or exclamation mark: a title that asks is not sent
DIGITS = frozenset('0123456789')
LONG_DIGITS = re.compile(r'[0-9]{6}')
LONG_RUN = re.compile(r'[A-Za-z0-9]{20}')
ADDRESS = re.compile(r'://|www\.|[0-9]{1,3}(?:\.[0-9]{1,3}){3}', re.IGNORECASE)
NUMBER = re.compile(r'[0-9]+(?:\.[0-9]+)+')          # the only word that may hold a dot: 2.5, 1.2.3
EDGE = ',;()%+-_'                                   # punctuation around a word that is not part of it
KEYLIKE =re.compile(r'(?<![a-z0-9])(?:xox|sk-|ghp_|akia)', re.IGNORECASE)
MENTION = re.compile(r'<[!@#][^<>]*>|@(?:channel|here|everyone)', re.IGNORECASE)
MILESTONE = re.compile(r'M[0-9]{1,3}')
MILESTONE_CODE = re.compile(r'[A-Z][A-Z0-9]{0,7}[a-z]?')      # M1, M1b, MR, MQ: a milestone code of any contract (letters and digits only)


def _dot_free(word):
    """A word with a dot in it (a file name, a hidden file, a domain, a version with letters) is refused; only a plain number such as 2.5 or 1.2.3 may hold one.
    The punctuation around the word and the dots that end a sentence are not part of it."""
    core = word.strip(EDGE).rstrip('.').strip(EDGE)
    return '.' not in core or NUMBER.fullmatch(core) is not None


def task_name(title, number, code=None):
    """The task name allowed into a message, cut at the last space within 60 characters (with an ellipsis) when longer; when it does not pass: the title's code prefix, else `code` (the plan name), else 'Việc'."""
    fallback = code if isinstance(code, str) and re.fullmatch(r'[A-Z][A-Z0-9_-]{1,15}', code) else 'Việc'
    if not isinstance(title, str): return fallback
    text = unicodedata.normalize('NFC', title).strip()
    found = CODE_PREFIX.match(text)
    if found:
        prefix = found.group().rstrip()[:-1]
        if re.fullmatch(r'[A-Z][A-Z0-9_-]{1,15}', prefix): fallback = prefix
        text = text[found.end():]
    if any(c in text for c in '/\\`'): return fallback          # a path or a code span anywhere in the title: the whole title is refused
    text = ' '.join(text.split(':', 1)[0].split())
    cut = len(text) > 60
    if cut:
        at = text.rfind(' ', 0, 60)
        if at == -1: return fallback
        text = text[:at]
    if not 1 <= len(text) <= 60: return fallback
    if not all(c.isalpha() or c in DIGITS or c in PUNCTUATION or c == ' ' for c in text): return fallback
    if LONG_DIGITS.search(text) or LONG_RUN.search(text) or ADDRESS.search(text) or KEYLIKE.search(text): return fallback
    if any(not _dot_free(word) for word in text.split()): return fallback
    if any(len(word) >= 20 for word in text.split()): return fallback
    if cut:
        text = text.rstrip(' ,;-(')
        if not text: return fallback
        return text + '…'
    return text


def escape(text):
    """Drop @channel, @here, @everyone and every <!...>, <@...>, <#...> (nothing is left in their place), then escape & < >."""
    text = str(text)
    while True:
        cleaned = MENTION.sub('', text)
        if cleaned == text: break
        text = cleaned
    return text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def clock(iso_text):
    """'HH:MM' in the machine's local time of an ISO time text, or None when it is missing or not a time."""
    if not isinstance(iso_text, str) or not iso_text.strip(): return None
    text = iso_text.strip()
    if text[-1] in 'Zz': text = text[:-1] + '+00:00'
    try:
        return datetime.datetime.fromisoformat(text).astimezone().strftime('%H:%M')
    except (ValueError, OverflowError, OSError):
        return None


def line(kind, name, revision=None, milestone=None, since=None):
    """The one sentence of a message: 'Tới lượt bạn: <action> · <name>' and ' · chờ từ HH:MM' when the time is known (a silent session or sub-agent has its
    own sentence). name already passed task_name."""
    if kind not in KINDS: raise ValueError('Loại tin Slack không có')
    since_at = clock(since)
    if kind == 'worker_silent': return 'Trợ lý im lặng giữa lượt · ' + escape(name) + (f' · từ {since_at}' if since_at else '')     # an alarm, not a turn
    if kind == 'approve': action = f'duyệt bản {revision}' if isinstance(revision, int) and not isinstance(revision, bool) and revision >= 1 else 'duyệt bản'
    elif kind == 'request': action = 'trả lời câu hỏi'
    elif kind == 'owner_try': action = f'thử rồi ghi kết quả mốc {milestone}' if isinstance(milestone, str) and MILESTONE.fullmatch(milestone) else 'thử rồi ghi kết quả mốc'
    elif kind == 'accept': action = 'nghiệm thu'
    else: action = 'việc dừng cần bạn xem'
    return 'Tới lượt bạn: ' + action + ' · ' + escape(name) + (f' · chờ từ {since_at}' if since_at else '')


def milestone(code):
    """A milestone code that is plain letters and digits (M1, M1b, MR), else the neutral word 'mốc'."""
    return code if isinstance(code, str) and MILESTONE_CODE.fullmatch(code) else 'mốc'


VENDORS = ('codex', 'kiro', 'claude', 'anthropic', 'openai', 'gpt', 'gemini', 'grok', 'sonnet', 'opus', 'haiku')       # an engine or model name never reaches a line's words


HOST_TAIL = re.compile(r'\s*\((?:patch|soát|kỹ năng)\b[^()]*\)[.\s]*$')          # the stamp the task page appends to a reply: (patch <12 hex>), (soát ...), (kỹ năng id ...)
HEX_WORD = re.compile(r'[0-9a-fA-F]{7,}')


def ai_text(text, blocked=()):
    """A sentence an AI wrote, made safe for a line, or None (the caller then uses a fixed sentence): the machine stamps at its end are cut first; then only plain words
    of at most 140 characters (result_line.allowed: no path, code, long number, key, e-mail or address), no hash-like word (7+ hex characters with a digit), no
    engine or model name (the fixed list and `blocked`, the contract's own), mentions and & < > escaped."""
    from . import result_line
    if not isinstance(text, str): return None
    while True:
        cut = HOST_TAIL.sub('', text)
        if cut == text: break
        text = cut
    if not result_line.allowed(text): return None
    low = text.casefold()
    if any(name in low for name in VENDORS + tuple(blocked)): return None
    if any(HEX_WORD.fullmatch(w.strip('.,;:!?()-–—%\'"·…')) and any(c.isdigit() for c in w) for w in text.split()): return None
    return escape(text.strip())


def summary(count):
    """The one message of the first run: how many things already wait for the owner (a number, nothing else)."""
    if not isinstance(count, int) or isinstance(count, bool) or count < 1: raise ValueError('Số việc không đúng')
    return f'Đang có {count} việc cần bạn'


def channel_line(user_id, text):
    """The channel copy of a message: it starts with the owner's mention."""
    if not isinstance(user_id, str) or re.fullmatch(r'[A-Z0-9]{2,20}', user_id) is None: raise ValueError('Mã người dùng Slack không đúng dạng')
    return f'<@{user_id}> ' + text
