"""DUYETALLOW: the approval card of the plan box, built from the ledger alone."""
import fnmatch
import hashlib
import json
import re
import unicodedata

HEAD = 'OneCrew XIN DUYỆT'
LIMIT = 2500
BUTTONS = ('Bấm "Accept and use auto mode" (hay "Accept" trong menu) = duyệt plan này trong phạm vi trên '
           'và bật enforce; phiên này đổi chế độ quyền. Bấm "Reject" = không ghi gì vào sổ.')
HEAD_LINE = re.compile(
    r'^OneCrew XIN DUYỆT: plan (?P<plan>\S+) bản (?P<revision>[0-9]{1,6}) \(sha hợp đồng (?P<sha>[0-9a-f]{12})\) '
    r'\| dự án (?P<project>.+?) \| sổ (?P<state>.+)$')
MACHINERY = ('.claude/settings.json', '.claude/settings.local.json', 'claude.md', 'examples/owner-rules.vi.md',
             'examples/owner-rules.en.md', 'plans/owner-rules.md')
MACHINERY_NAMES = ('claude.md',)
DIRS = tuple({p.rsplit('/', 1)[0] for p in MACHINERY if '/' in p} | {'onecrew'})


def one_line(value, limit):
    text = '' if value is None else str(value)
    # control, format and separator characters (not a plain space) become a space
    text = ''.join(' ' if c != ' ' and unicodedata.category(c)[0] in 'CZ' else c for c in text)
    text = re.sub(' +', ' ', text).strip()
    if len(text) > limit:
        text = text[:max(limit - 1, 0)] + '…'
    return text


def listing(items, each, most, word, plan):
    items = [items] if isinstance(items, str) else (items or [])
    texts = [t for t in (one_line(i, each) for i in items) if t]
    if not texts:
        return ''
    out = ' · '.join(texts[:most])
    if len(texts) > most:
        out += f' · và {len(texts) - most} {word} nữa (xem onecrew plan show {plan})'
    return out


def more_objection(rows, plan=None, reviews=()):
    """'' unless an objection among `rows` (issues or gaps) was cut when its row was made: then that there is more, and where all of it is.
    `reviews`: the plan's, to name the receipt of the last one that objected."""
    if not any(isinstance(r, dict) and r.get('angle') == 'objection' and '…' in str(r.get('what')) for r in rows or ()): return ''
    receipt = next((str(e.get('receipt'))[:12] for e in reversed(list(reviews or ()))
                    if any(isinstance(a, dict) and a.get('verdict') == 'objection' for a in e.get('answers') or ())), None)
    return ('Phản đối còn nữa (bị cắt bớt): đọc đủ bằng onecrew plan show' + (f' {plan}' if plan else '') + ', mục advice → answers; câu còn bị cắt ở đó '
            'thì bản gốc nằm trong biên nhận của lượt soát' + (f' ({receipt})' if receipt else ''))


def reviewer_text(advice):
    """THONGNHAT: the reviewer's block by how the advisor and the lead stand (advice['disagreement'], from plan_rounds.view): agree is one line
    that names the advisor and the round, no gap; over_rounds or reraised starts with BẤT ĐỒNG and then the whole old text, plus the number of
    gaps the lead declined and the advisor raised again; any other kind, or no key, is the old text byte for byte."""
    found = advice.get('disagreement') if isinstance(advice, dict) else None
    kind = found.get('kind') if isinstance(found, dict) else None
    if kind == 'agree':
        who = ' '.join(w for w in (one_line(advice.get('provider') or '', 20), one_line(advice.get('model'), 60)) if w)
        text = 'Cố vấn đồng ý' + (': ' + who if who else '')
        if advice.get('round'): text += ' · lượt soát ' + str(int(advice['round'])) + '/3'
        if not (advice.get('usable') and advice.get('independence') == 'cross_vendor'): text += ' (chưa soát khác hãng)'
        notes = found.get('notes') or []
        if notes: text += ' · có ghi chú: ' + ' · '.join(one_line(n, 100) for n in notes[:3]) + (f' · và {len(notes) - 3} ghi chú nữa' if len(notes) > 3 else '')
        return text
    old = _reviewer_text_old(advice)
    more = more_objection(advice.get('gaps') if isinstance(advice, dict) else None)
    if more: old += ' · ' + more
    if kind in ('over_rounds', 'reraised'):
        again = len(found.get('reraised') or [])
        return 'BẤT ĐỒNG: ' + old + (f' · cố vấn nêu lại {again} chỗ lead đã bác' if again else '')
    return old


def _reviewer_text_old(advice):
    """The plan reviewer's block (SOATKH): who, whether cross-vendor, at most 3 gaps and the count of the rest. One line. With LAPKH (advice
    carries round/over_rounds/responses from plan_rounds.view) the head also names the review round k/3 and, past the two repair rounds,
    'quá 2 vòng sửa'; the gaps the lead declined come first and each shown gap carries the lead's answer right after it (no separator between)."""
    from onecrew.v2 import plan_rounds
    gaps = advice.get('gaps')
    head = 'Người soát kế hoạch ' + one_line(advice.get('provider') or '', 20) + ' ' + one_line(advice.get('model'), 60)
    head = head.replace('  ', ' ')
    review_round = advice.get('round')
    if review_round:
        head += ' lượt soát ' + str(int(review_round)) + '/3'
    if advice.get('over_rounds'):
        head += ' · quá 2 vòng sửa'
    if not (advice.get('usable') and advice.get('independence') == 'cross_vendor' and isinstance(gaps, list)):
        head += ' (chưa soát khác hãng)'
    waiting = str(advice.get('open_note') or '')   # VONGCOVAN: what is still open (plan_rounds.card_note) is never shown as nothing missing
    if not isinstance(gaps, list): return head + (': ' + waiting if waiting else '')
    against = plan_rounds.objected(advice)
    if not gaps and against:
        said = ' · '.join(one_line(n, 100) for n in against[:3] if n) or 'chưa nêu lý do'
        return f'{head}: cố vấn phản đối {len(against)} câu, chưa nêu chỗ cần sửa: {said}' + (' · ' + waiting if waiting else '')
    if not gaps: return head + ': ' + (waiting or 'không thấy thiếu')
    answered = {}
    if review_round:
        for entry in (advice.get('responses') or []):
            if isinstance(entry, dict) and isinstance(entry.get('gap'), int) and not isinstance(entry.get('gap'), bool): answered[entry['gap']] = entry
    ordered = sorted(enumerate(gaps, 1), key=lambda item: 0 if (answered.get(item[0]) or {}).get('action') == 'declined' else 1)
    shown = []
    for n, gap in ordered[:3]:
        part = one_line(gap.get('what') if isinstance(gap, dict) else gap, 100)
        if review_round:
            entry = answered.get(n)
            if entry is None: part += ' (lead chưa trả lời)'
            elif entry.get('action') == 'declined': part += ' (lead không sửa: ' + one_line(entry.get('reason'), plan_rounds.CARD_REASON) + ')'
            else: part += ' (lead: đã sửa, cố vấn vẫn giữ)' if entry.get('carried') else ' (lead: đã sửa)'
        shown.append(part)
    text = head + ' thấy thiếu: ' + ' · '.join(shown)
    return text + (f' · và {len(gaps) - 3} chỗ thiếu nữa' if len(gaps) > 3 else '') + (' · ' + waiting if waiting else '')


def command_word(word):
    """One word of a command, whole. As it is when it has no space, double quote, control, format or separator character and is not empty; else
    in double quotes in JSON form (backslash and quote escaped, Vietnamese kept), those characters as \\uXXXX or the short JSON escapes.
    Two different words never print the same."""
    word = str(word)
    if word and not any(c in ' "' or unicodedata.category(c)[0] in 'CZ' for c in word): return word
    return '"' + ''.join(json.dumps(c, ensure_ascii=c != ' ' and unicodedata.category(c)[0] in 'CZ')[1:-1] for c in word) + '"'


def build(view):
    plan = one_line(view['plan'], 100)
    project = one_line(view['project'], 300)
    root = one_line(view['state_root'], 300)
    sha = one_line(view['sha'], 64)[:12]
    none = 'không ghi trong sổ'
    prev, choose, advice = view.get('previous'), view.get('choose'), view.get('advice')
    if prev is None:
        change = 'bản đầu'
    else:
        groups = prev.get('groups') or []
        if isinstance(groups, str):
            groups = [groups]
        change = (f'bản {one_line(prev.get("revision"), 20)}: ' + one_line(prev.get('reason') or 'không ghi lý do', 200)
                  + '; nhóm đổi: ' + (', '.join(one_line(g, 40) for g in groups) or 'không'))
    picked = 'không có phương án'
    if choose:
        picked = one_line(choose, 40) + (' (' + one_line(view.get('option'), 160) + ')' if view.get('option') else '')
    adv = 'chưa có'
    if advice is not None:
        adv = (f'{one_line(advice.get("model"), 60)} ' + ('dùng được' if advice.get('usable') else 'không dùng được')
               + f', {int(advice.get("objections") or 0)} phản đối')
    lines = [
        f'{HEAD}: plan {plan} bản {int(view["revision"])} (sha hợp đồng {sha}) | dự án {project} | sổ {root}',
        'Việc làm: ' + (listing(view.get('output'), 160, 6, 'ý', plan) or none),
        'Sửa được: ' + (listing(view.get('owned'), 160, 8, 'tệp', plan) or none),
        'Không làm: ' + (listing(view.get('non_goals'), 160, 5, 'ý', plan) or none),
        'Rủi ro chính: ' + (listing(view.get('risk'), 200, 3, 'rủi ro', plan) or none),
        'Đổi so với bản trước: ' + change + ' | Phương án đã chọn: ' + picked + ' | Cố vấn: ' + adv,
        BUTTONS]
    if advice is not None and 'gaps' in advice: lines.insert(6, reviewer_text(advice))
    elif view.get('open_note'):                     # VONGCOVAN: this revision has no review; issues of an earlier one are still open
        lines.insert(6, 'Người soát kế hoạch: ' + str(view['open_note']))
    commands = view.get('commands') or ()          # (id, argv, cwd): printed whole, never cut; cwd only when it is not the project folder
    lines[-1:-1] = [f'Lệnh sẽ chạy khi bạn duyệt (chưa chạy) {one_line(i, 64)}: ' + ' '.join(command_word(w) for w in argv)
                    + ('' if cwd == '.' else f' (trong thư mục {command_word(cwd)})') for i, argv, cwd in commands]
    for i in range(1, 6):
        if '…' in lines[i] and 'plan show' not in lines[i]:
            lines[i] += f' (xem onecrew plan show {plan})'
    labels = {3: 'Không làm: ', 5: 'Đổi so với bản trước: ', 4: 'Rủi ro chính: ', 2: 'Sửa được: ', 1: 'Việc làm: '}
    tail = f' … (bớt; đủ ở onecrew plan show {plan})'
    fixed = len('card_sha: ') + 64 + 1  # the card_sha line and its line break
    for i in (3, 5, 4, 2, 1):
        total = sum(len(l) + 1 for l in lines) + fixed
        keep = max(len(lines[i]) - (total - LIMIT), len(labels[i]) + len(tail))
        if total > LIMIT and keep < len(lines[i]):
            lines[i] = lines[i][:keep - len(tail)] + tail
    if sum(len(l) + 1 for l in lines) + fixed > LIMIT:
        raise ValueError('the card does not fit in 2500 characters' + (
            ': every command the plan runs must be printed whole; shorten the commands, or approve by typing your words in the chat' if commands else ''))
    card_sha = hashlib.sha256(''.join(l + '\n' for l in lines).encode('utf-8')).hexdigest()
    lines.append('card_sha: ' + card_sha)
    return {'lines': lines, 'text': '\n'.join(lines) + '\n', 'card_sha': card_sha}


def same(shown, text):
    return isinstance(shown, str) and shown.replace('\r\n', '\n').rstrip('\n') == text.rstrip('\n')


def _first(text):
    return text.lstrip().lstrip('\ufeff').lstrip().split('\n', 1)[0]


def is_card(text):
    return isinstance(text, str) and _first(text).startswith(HEAD + ': plan ')


def parse_head(text):
    if not is_card(text):
        return None
    m = HEAD_LINE.match(_first(text).rstrip('\r'))
    if not m:
        return None
    d = m.groupdict()
    return dict(d, revision=int(d['revision']))


def _ends(toks, v):
    """The glob tokens match v or some path ending in '/' + v ('*', '?' and sets also match '/')."""
    f = [[False] * (len(v) + 1) for _ in range(len(toks) + 1)]
    for i in range(len(toks) + 1):
        t = toks[i - 1] if i else None
        for j in range(len(v) + 1):
            if j == 0:
                f[i][0] = i == 0 or t == '*' or fnmatch.fnmatchcase('/', t)
            elif t == '*':
                f[i][j] = f[i - 1][j] or f[i][j - 1]
            elif t:
                f[i][j] = fnmatch.fnmatchcase(v[j - 1], t) and f[i - 1][j - 1]
    return f[-1][-1]


def _hit(norm):
    if norm in ('', '.', '*', '**'):
        return True
    parts = norm.split('/')
    name = parts[-1]
    if '..' in parts:
        return True
    if parts[0] == 'onecrew':
        return True
    # a '.claude' part also covers settings.json and settings.local.json beside it
    if name in MACHINERY_NAMES or name.startswith('owner-rules') or '.claude' in parts:
        return True
    if any(p.startswith(norm + '/') for p in MACHINERY):
        return True
    if not any(c in norm for c in '*?['):
        return False
    toks = re.findall(r'\*|\[!?\]?[^\]]*\]|.', norm)
    names = MACHINERY_NAMES + ('owner-rules.md', 'owner-rules.vi.md', 'owner-rules.en.md')
    return (any(_ends(toks, n) or _ends(toks, n + '/') for n in names) or _ends(toks[::-1], 'werceno')
            or any(fnmatch.fnmatchcase(c, norm) or fnmatch.fnmatchcase(c + '/', norm) for c in MACHINERY + DIRS))


def machinery(owned):
    entries = [owned] if isinstance(owned, str) else (owned or [])
    found = []
    for entry in entries:
        raw = str(entry).replace('\\', '/').strip().casefold()
        # also the form hook_cli.under matches: lstrip('./') eats the dots of the next name too
        forms = ('/'.join(s for s in f.split('/') if s not in ('', '.')) for f in (raw, raw.lstrip('./')))
        if any(_hit(f) for f in forms) and entry not in found:
            found.append(entry)
    return found
