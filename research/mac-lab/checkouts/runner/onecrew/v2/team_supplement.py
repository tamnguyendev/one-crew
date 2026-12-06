"""Recover a reader handoff using a separately recorded, source-numbered follow-up."""
import json

from . import team_capacity
from .research_packet import digest, require


def assignment(packet, batch, original):
    parts = []
    for path, first, last in batch['parts']:
        source = packet['sources'][path]
        numbered = ''.join(f'{i}: {source[i-1].rstrip(chr(13)+chr(10))}\n' for i in range(first, last+1))
        parts.append(dict(path=path, start=first, end=last, numbered_text=numbered))
    instructions = packet['files'][f".claude/agents/{batch['role']}.md"] + (
        '\nĐính bổ sung cho chính lời bàn giao được gửi kèm. Bên dưới mỗi dòng nguồn có tiền tố '
        'số dòng gốc rồi dấu hai chấm. Dùng chính số đó, chép nguyên văn một đoạn ngắn sau tiền tố '
        'trên cùng dòng. Kiểm lại các ví dụ trong lời cũ với đúng phạm vi. Bỏ hoặc đính chính ý '
        'không có căn cứ. Trả lại bàn giao hoàn chỉnh dạng JSON {answer, coverage, evidence}. '
        'answer bằng tiếng Việt, nhất quán với coverage. coverage gồm [path,start,end,status] '
        'cho từng khoảng (đủ/một phần/thiếu/lỗi). evidence gồm [path,line,quote]. Nếu đủ, bắt buộc '
        'có trích dẫn hỗ trợ phát hiện. Nếu thiếu, nói rõ phần thiếu và lý do.')
    return team_capacity.prompt(instructions, dict(batch=batch['id'], original=original, parts=parts))


def lookup(ledger, task, store, packet, batch, original):
    key = 'supplement-' + batch['id']
    with ledger.transaction() as db:
        row = db.execute('SELECT operation,result,status FROM attempts WHERE task_id=? AND request_key=?',
                         (task,key)).fetchone()
    if row is None:
        return None
    require(row['status']=='settled', 'Lượt bổ sung chưa có kết quả xác nhận.')
    op = json.loads(row['operation'])
    expected = assignment(packet, batch, original)
    require(op['packet']==packet['sha'] and op['role']==batch['role']
            and op['original']==digest(original.encode()) and store.read_blob(op['prompt'])==expected.encode(),
            'Lượt bổ sung không khớp lời giao hoặc bản gốc.')
    result = json.loads(row['result'])
    require(not result.get('error') and result.get('turns')==1, 'Lượt bổ sung không thành công.')
    return store.read_blob(result['reply']).decode(), dict(key=key,role=batch['role'],assignment=op['prompt'],
                                                           reply=result['reply'],original=op['original'])
