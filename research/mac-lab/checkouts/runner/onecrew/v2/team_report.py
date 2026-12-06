"""Build a reader-facing appendix and validate the lead's use of source anchors."""
from collections import defaultdict

from .research_packet import require
from .team_recovery import decode


def coverage(reading):
    pages = defaultdict(list)
    for entry in reading.values():
        for path, first, last, state in entry['coverage']:
            pages[path].append(state)
    return {path: all(state == 'đủ' for state in states) for path,states in pages.items()}


def sections(raw, anchors, batches):
    lead = decode(raw)
    require(isinstance(lead,dict), 'Bản tổng hợp chưa phải đối tượng JSON.')
    sections = lead.get('sections')
    require(isinstance(sections,list) and sections, 'Thiếu các đoạn báo cáo cuối.')
    used = set()
    citations = []
    for n, section in enumerate(sections, 1):
        require(isinstance(section,dict) and isinstance(section.get('text'),str)
                and section['text'].strip() and isinstance(section.get('uses'),list),
                f'Đoạn {n} thiếu text hoặc uses.')
        for key in section['uses']:
            require(isinstance(key,str) and key in anchors, f'Đoạn {n} chọn căn cứ không tồn tại: {str(key)[:80]}')
            batch, _, _, quote = anchors[key]
            used.add(batch)
            citations.append(dict(point=section['text'],batch=batch,quote=quote))
    require(citations, 'Thiếu dẫn nguồn cho báo cáo.')
    unused = lead.get('unused')
    require(isinstance(unused,dict) and all(isinstance(v,str) and v.strip() for v in unused.values()),
            'Cần bảng unused với lý do dạng văn bản cho từng lô ngoài báo cáo.')
    if '*' in unused:
        default_reason = unused.pop('*')
        for key in sorted(set(batches)-used-set(unused)):
            unused[key] = default_reason
    missing = (set(batches)-used)-set(unused)
    extra = set(unused)-(set(batches)-used)
    require(not missing and not extra, f"unused thiếu {sorted(missing)}; thừa {sorted(extra)}")
    return lead, citations


def appendix(sections, anchors, urls, reading, unused):
    pages = coverage(reading)
    lines = ['## Phụ lục đối chiếu',
             f'{sum(pages.values())}/{len(pages)} trang có đủ mọi khoảng dòng.']
    if not all(pages.values()):
        lines.append('Trang còn thiếu một phần: '+', '.join(path for path, ok in pages.items() if not ok))
    for n, section in enumerate(sections,1):
        refs = []
        for key in dict.fromkeys(section['uses']):
            batch,path,number,_ = anchors[key]
            if path:
                url = urls.get(path)
                ref = f'[{path.removeprefix("corpus/")}, dòng {number}]({url})' if url else f'{path}, dòng {number}'
            else:
                ref = 'bàn giao thiếu căn cứ nguồn'
            refs.append(f'{batch} · {ref}')
        if refs:
            lines.append(f'- Đoạn {n}: '+ ' | '.join(refs))
    if unused:
        lines.extend(['', '### Bàn giao không trích trong đề xuất'])
        lines.extend(f'- {key} · {reason}' for key, reason in sorted(unused.items()))
    return '\n'.join(lines)


def provenance(handoffs, batches, blob_root):
    """Attach the original assignment and answers to the same batch IDs used in the report."""
    by_key = {h['key']: h for h in handoffs}
    lines = ['### Lời giao và lời trả của từng agent']
    for batch in batches:
        key = batch['id']
        first = by_key.get('read-'+key)
        if not first:
            lines.append(f"- {key} · {batch['role']} · chưa giao.")
            continue
        def link(label, ref):
            return f'[{label}](<{blob_root / ref}>)'
        pieces = [link('lời giao',first['assignment']),
                  link('lời trả gốc',first.get('original_reply',first['reply']))]
        if 'original_reply' in first and 'repair' not in first:
            pieces.append(link('bản đính chính',first['reply']))
        for step, handoff in by_key.items():
            if step == 'supplement-'+key or step.startswith('repair-'+key+'-'):
                pieces.extend([link('lời giao bổ sung',handoff['assignment']),
                               link('lời trả bổ sung',handoff['reply'])])
        lines.append(f"- {key} · {batch['role']} · "+' · '.join(pieces))
    return '\n'.join(lines)


def fit_source_index(instructions, data, max_bytes):
    """Fit an index for the lead; full reader answers and exact quotations stay archived."""
    from .team_capacity import prompt
    if len(prompt(instructions,data).encode()) <= max_bytes:
        return data
    for limit in (240,160,96,64):
        compact = {key:[path,line,text if len(text)<=limit else text[:limit]+'…']
                   for key,(path,line,text) in data['source_index'].items()}
        candidate = dict(data,source_index=compact,
                         excerpt_note='Dấu … cuối mục cho biết trích đoạn trong chỉ mục đã được rút gọn. '
                         'Chỉ dùng nếu phần đang thấy hỗ trợ kết luận; nguồn và bản bàn giao gốc đã lưu nguyên văn.')
        if len(prompt(instructions,candidate).encode()) <= max_bytes:
            return candidate
    return data
