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


def silent_line(shown_name, since=None):
    at = clock(since)
    return 'Trợ lý im lặng giữa lượt · ' + shown_name + (f' · từ {at}' if at else '')


def line(kind, name, revision=None, milestone=None, since=None):
    """The one sentence of a message: 'Tới lượt bạn: <action> · <name>' and ' · chờ từ HH:MM' when the time is known (a silent session or sub-agent has its
    own sentence). name already passed task_name."""
    if kind not in KINDS: raise ValueError('Loại tin Slack không có')
    since_at = clock(since)
    if kind == 'worker_silent': return silent_line(escape(name), since)     # an alarm, not a turn
    if kind == 'approve': action = f'duyệt bản {revision}' if isinstance(revision, int) and not isinstance(revision, bool) and revision >= 1 else 'duyệt bản'
    elif kind == 'request': action = 'trả lời câu hỏi'
    elif kind == 'owner_try': action = f'thử rồi ghi kết quả mốc {milestone}' if isinstance(milestone, str) and MILESTONE.fullmatch(milestone) else 'thử rồi ghi kết quả mốc'
    elif kind == 'accept': action = 'nghiệm thu'
    else: action = 'việc dừng cần bạn xem'
    return 'Tới lượt bạn: ' + action + ' · ' + escape(name) + (f' · chờ từ {since_at}' if since_at else '')


BELL_WORDS = {'approve': 'tới lượt bạn duyệt', 'request': 'tới lượt bạn trả lời', 'owner_try': 'tới lượt bạn thử', 'accept': 'tới lượt bạn nghiệm thu', 'stopped': 'việc dừng, bạn xem', 'worker_silent': 'trợ lý im lặng, bạn xem'}


def minutes(kind):
    return DOING.get(kind, OTHER_DOING)[2]


def silent_words(since):
    at = clock(since)
    return 'trợ lý im lặng' + (f' từ {at}' if at else '') + ', bạn xem'


def bell_line(kind, title, plan, since=None):
    """The lock-screen sentence: '<job code> · <what to do> · ~<minutes> phút', at most 100 characters. The code is the title's code prefix, else the plan name, else 'Việc'."""
    from . import slack_board
    code = task_name(None, None, plan)
    found = CODE_PREFIX.match(unicodedata.normalize('NFC', title).strip()) if isinstance(title, str) else None
    if found and re.fullmatch(r'[A-Z][A-Z0-9_-]{1,15}', found.group().rstrip()[:-1]): code = found.group().rstrip()[:-1]
    return slack_board.bell(code, silent_words(since) if kind == 'worker_silent' else BELL_WORDS.get(kind, 'tới lượt bạn xem'), minutes(kind))     # an alarm, not a turn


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


SECRET_WORDS = ('[withheld]', '[đã che khóa', '[đã che email', '[đã che khoá', '[key hidden]', '[private key hidden]', '[email hidden]')
PATH_WORDS = ('[đã che đường dẫn]', '[path hidden]')
INTERNAL_STEP = re.compile(r'\b(?:M\d{1,3}[a-z]?|MR|R\d{1,2}|I\d{1,2}|D\d{1,2})\b')
SPAN = re.compile(r'`[^`]*`|`')
MARKUP = re.compile(r'[*#|>\[\]{}<~^]+')
_ROOT = r'(?<![A-Za-z])[A-Za-z]:[\\/]|file:|(?<![\w:/])//\w|\\\\\w|(?<![\w/.:\\-])[\\/](?:home|users|mnt|media|srv|var|opt|tmp|data|root|etc|volumes|[a-z])[\\/]|(?:%\w+%|\$env:\w+|~)[\\/]'
ROOTED, PATHISH = re.compile(_ROOT, re.I), re.compile(_ROOT + r'|\\', re.I)
FILE_END = re.compile(r'\.(?:txt|md|py|js|ts|json|ya?ml|toml|ps1|cmd|bat|sh|log|csv|xlsx|docx|pdf|html|css|png|jpg|zip|sqlite|exe|dll|ini|xml)$', re.I)
QUOTED = re.compile(r'(?<!\w)["\'`“]([^\s"\'`“”][^"\'`“”\n]*?)(?<!\s)["\'`”](?!\w)')


def _hide_paths(text):
    """Quoted paths become '…'. None when a path is left whose end is not certain: it may run on over spaces into a person's name."""
    shown = QUOTED.sub(lambda m: ' … ' if PATHISH.search(m[1].split()[0]) else m[0], text)
    parts = shown.split()
    for i, word in enumerate(parts):
        if not PATHISH.search(word): continue
        core, later = word.lstrip('(["\'`“').rstrip('.,;:!?)]"\'`”…'), parts[i + 1:]
        if not ROOTED.match(core): return None
        if later and (not FILE_END.search(core) or any(('/' in w or '\\' in w) and not ROOTED.match(w.lstrip('(["\'`“')) for w in later)): return None
    return shown


SYMBOLS = str.maketrans(dict.fromkeys('+=«»“”‘’→≤≥×', ' '))
SHORT_PAIR = re.compile(r'\d{1,3}[/:]\d{1,3}(?:/\d{4})?')
EMOJI = re.compile('[\u200d\ufe0f\u2300-\u27bf\u2b00-\u2bff\U0001f000-\U0001faff]')


def _fragment(word, blocked):
    """A model name becomes 'AI'; a word result_line.allowed refuses, a hash, a mention or an internal code becomes '…'."""
    from . import result_line
    core = word.strip('.,;:!?()%\'"·…-–—')
    if not core: return word
    head, tail = word[:word.index(core)], word[word.index(core) + len(core):]
    low = core.casefold()
    if any(name in low for name in VENDORS + tuple(blocked)): return head + 'AI' + tail
    shown = word.rstrip('.,;:!?)%\'"·…-–—').translate(SYMBOLS).strip()
    bare = core.strip('«»“”‘’')
    pair = bare.split('/')
    if SHORT_PAIR.fullmatch(bare) or (len(pair) == 2 and all(p.isalpha() and not p.isascii() for p in pair)): shown = re.sub('[/:]', ' ', shown)
    hexed = HEX_WORD.fullmatch(core) is not None and (len(core) > 15 or any(c.isdigit() for c in core))
    named = word.lstrip('("\'').startswith('@')
    if (shown and not result_line.allowed(shown)) or named or '_' in core or hexed or INTERNAL_STEP.search(core): return head + '…' + tail
    return word


def secret(text):
    """A key, a token or an e-mail in the text as written: asked before any cut."""
    from . import result_line
    from .tracking_gop import mask
    masked = mask(text, 20000)
    return any(mark in masked for mark in SECRET_WORDS) or bool(result_line._EMAIL.search(text))


DATE = re.compile(r'(?<![0-9])(?:[0-9]{1,2}[/.-][0-9]{1,2}[/.-](?:19|20)[0-9]{2}|(?:19|20)[0-9]{2}-[0-9]{2}-[0-9]{2})(?![0-9])')
NUMBER_RUN = re.compile(r'(?<![0-9])(?:[0-9][ .()\u2010-\u2015\u2212-]{0,2}){4,}[0-9]')          # five digits or more, spaced or not: a phone, a patient or account number
HOST = re.compile(r'(?<![0-9])(?:[0-9]{1,3}\.){3}[0-9]{1,3}(?![0-9])|(?<![0-9a-f:])(?:[0-9a-f]{1,4}:){4,}[0-9a-f]{1,4}', re.IGNORECASE)
MACHINE_ID = re.compile(r'(?<![0-9a-f])[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}(?![0-9a-f])|\b(?=[0-9a-f]*[a-f])[0-9a-f]{7,}\b', re.IGNORECASE)   # hidden word by word later
SECRET_TALK = re.compile(r'token|khóa|khoá|mật khẩu|password|passwd|mã xác|mã truy cập|tài khoản|cổng|\botp\b|\bpin\b', re.IGNORECASE)


PATIENT = re.compile(r'bệnh nhân|người bệnh', re.IGNORECASE)


def doubtful(text):
    """True when a sentence may carry an address, a person's number or a token. It is then dropped whole, never cut around. This is a
    net of shapes: it does not know what a sentence is about, so a name or a patient's condition written in plain words passes."""
    plain = MACHINE_ID.sub(' ', DATE.sub(' ', text))
    if HOST.search(plain) or NUMBER_RUN.search(plain): return True
    if PATIENT.search(unicodedata.normalize('NFC', text)) and any(c.isdigit() for c in text): return True     # an age, a bed, a date, a record code
    near = SECRET_TALK.search(plain) is not None
    for word in (w.strip('.,;:!?()[]"\'…') for w in plain.split()):
        mixed = any(c.isdigit() for c in word) and any(c.isalpha() for c in word)
        if mixed and near and len(word) >= 4: return True
        if mixed and len(word) >= 8 and any(c.isupper() for c in word) and any(c.islower() for c in word): return True
    return False


def words(text, blocked=(), limit=200):
    """What of a text may be shown, or None. A key, token, e-mail or a doubtful shape (`doubtful`) drops the WHOLE text; paths, codes and model names hide that word only."""
    from . import result_line
    from .tracking_gop import mask
    if not isinstance(text, str) or secret(text): return None
    while True:
        cut = HOST_TAIL.sub('', text)
        if cut == text: break
        text = cut
    text = unicodedata.normalize('NFC', text)
    if doubtful(text): return None
    text = _hide_paths(text)
    if text is None: return None
    masked = mask(text, 20000)
    for mark in PATH_WORDS: masked = masked.replace(mark, ' … ')
    text = ' '.join(masked.split())
    if not text: return None
    if any(len(w) >= result_line.KEY_LENGTH and not any(c in w for c in '/\\._-') and any(c.isdigit() for c in w) and any(c.isalpha() for c in w) for w in text.split()): return None
    text = MARKUP.sub(' ', SPAN.sub(' … ', text))
    for name in blocked:    # a several-word model hides as one phrase
        parts = [re.escape(part) for part in re.split(r'[\s_-]+', name) if part]
        if len(parts) > 1: text = re.sub(r'[\W_]*'.join(parts), 'AI', text, flags=re.IGNORECASE)
    text = ' '.join(_fragment(w, blocked) for w in EMOJI.sub(' ', text).split())
    text = re.sub(r'…(?:\s*…)+', '…', text)
    text = re.sub(r'\bAI(?: AI)+\b', 'AI', text)
    if len(text) > limit:
        at = max(text.rfind('. ', 0, limit), text.rfind('; ', 0, limit))
        text = text[:at + 1] if at > limit // 3 else text[:text.rfind(' ', 0, limit) if ' ' in text[:limit] else limit].rstrip(' ,;:-') + '…'
    if sum(1 for w in text.split() if any(c.isalpha() for c in w) and w.strip('.,;:…()') != 'AI') < 2: return None
    return escape(text)


def plain_name(task, blocked=()):
    """The name of a task in plain words: the owner's one-line request, else the title without its code prefix; unsafe words hidden; 'một việc' when nothing is left."""
    view = task.get('owner_view') if isinstance(task.get('owner_view'), dict) else {}
    for value in (view.get('request'), task.get('headline'), task.get('title'), task.get('row_title')):
        if not isinstance(value, str) or secret(value): continue
        value = unicodedata.normalize('NFC', value).strip()
        found = CODE_PREFIX.match(value)
        if found: value = value[found.end():]
        shown = words(value, blocked, 80)
        if shown: return shown.rstrip('.')
    return 'một việc'


def step_words(code):
    """A milestone code in plain words: M2 is 'bước 2', MR 'bước soát', anything else 'bước kiểm'."""
    found = re.fullmatch(r'M(\d{1,3}[a-z]?)', code) if isinstance(code, str) else None
    if found: return 'bước ' + found.group(1)
    return 'bước soát' if code == 'MR' else 'bước kiểm'


DOING = {'approve': ('duyệt bản kế hoạch', 'đọc bản kế hoạch rồi duyệt hoặc nói chỗ chưa được', 5), 'request': ('trả lời câu hỏi', 'đọc câu hỏi rồi chọn một phương án', 2),
         'owner_try': ('thử rồi ghi kết quả', 'thử theo các bước rồi ghi đạt hay chưa', 10), 'accept': ('nghiệm thu', 'xem kết quả rồi nghiệm thu hoặc nói chỗ chưa được', 5),
         'stopped': ('xem việc đã dừng', 'đọc lý do dừng rồi quyết làm tiếp hay bỏ', 3),
         'worker_silent': ('xem trợ lý im lặng giữa lượt', 'mở phiên đó xem trợ lý còn chạy không', 2)}


OTHER_DOING = ('xem việc đang chờ bạn', 'mở phiên Claude xem việc này đang cần gì', 5)


def doing(kind, revision=None):
    if kind == 'approve' and isinstance(revision, int) and revision >= 1: return f'duyệt bản {revision}'
    return DOING.get(kind, OTHER_DOING)[0]


def reminder(user_id, item, replies=False):
    """The reminder posted inside the task's thread: it mentions the owner and reads alone (what, which job, how long, how to try)."""
    kind = item['kind']
    head = silent_line(item['name'], item.get('since')) if kind == 'worker_silent' else f"Tới lượt bạn: {doing(kind, item.get('revision'))} · {item['name']}"
    lines = [channel_line(user_id, head),
             f'Cần làm: {DOING.get(kind, OTHER_DOING)[1]}. Khoảng {minutes(kind)} phút.']
    if kind in ('accept', 'owner_try'):
        steps = [s for s in (item.get('steps') or []) if isinstance(s, str) and s.strip()]
        if steps: lines.append('Các bước:')
        for number, step in enumerate(steps[:6], 1):
            shown = words(re.sub(r'^\s*(?:(?:bước|Bước)\s*)?\d{1,2}\s*[.):]\s*', '', step), item.get('blocked') or (), 240)
            lines.append(f"{number}. {shown or 'xem bước này trong phiên Claude'}")
        if len(steps) > 6: lines.append(f'Còn {len(steps) - 6} bước nữa, xem trong phiên Claude.')
    lines.append('Làm trong phiên Claude trên máy. Chữ bạn gõ ở đây chỉ là lời nhắn cho lead, không phải lời duyệt hay nghiệm thu.' if replies
                 else 'Làm trong phiên Claude: Slack chỉ để báo, trả lời ở đây không tới được OneCrew.')
    return '\n'.join(lines)
