#!/usr/bin/env python3
"""Read the research task's recorded assignments and handbacks from the Mac lab."""
import argparse
import json
import re
import select
import sqlite3
import sys
from pathlib import Path

lab = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(lab / '.local/product-docker-runner'))
from onecrew.snapshots import Snapshots
from onecrew.v2.team_capacity import DATA
from onecrew.v2.team_runner import parsed

task = 'TASK-ec3153b1cfe8444db1a9430184f70e12'
root = lab / '.local/ledger'
store = Snapshots(root)

def safe(text):
    return ''.join(c for c in str(text) if c in '\t\n' or c.isprintable())

def show(row):
    key, state, operation, result = row
    op = json.loads(operation)
    title = key.replace('read-B', 'Lô ').replace('supplement-B', 'Bổ sung lô ')
    print('\n' + '─' * 54)
    print(safe(title + ' · ' + op['role'].replace('-', ' ')))
    prompt = store.read_blob(op['prompt']).decode()
    instructions, _, body = prompt.partition(DATA)
    data = json.loads(body)
    if instructions.startswith('---\n'):
        instructions = instructions.partition('\n---\n')[2].strip()
    print('\nLỜI GIAO\n' + safe(instructions))
    if isinstance(data, dict):
        for part in data.get('parts', []):
            print(safe(f"  {part['path']} · dòng {part['start']}–{part['end']}"))
    if not result:
        print('\nĐang chờ lời trả.' if state in ('running','reserved') else '\nTrạng thái lượt: ' + safe(state))
        return
    receipt = json.loads(result)
    if receipt.get('error'):
        print('\nLỗi từ lượt gọi: ' + safe(receipt['error']))
    if not receipt.get('reply'):
        return
    raw = store.read_blob(receipt['reply']).decode()
    try:
        value = parsed(raw)
    except ValueError:
        value = None
    if isinstance(value,dict):
        answer = value.get('answer') or value.get('report') or value.get('note')
        if not answer and isinstance(value.get('sections'),list):
            answer = '\n\n'.join(s.get('text','') for s in value['sections'])
    else:
        answer = None
    print('\nLỜI TRẢ\n' + safe(answer or raw))

def snapshot(db):
    db.execute('BEGIN')
    try:
        rows = list(db.execute("""SELECT request_key,status,operation,result FROM attempts
                WHERE task_id=? AND json_extract(operation,'$.adapter')='research-team-v1'
                ORDER BY rowid""", (task,)))
        event = db.execute("""SELECT seq,kind,payload FROM events WHERE task_id=? AND
                kind IN ('team.result','team.stopped','attempt.launched','attempt.settled')
                ORDER BY seq DESC LIMIT 1""", (task,)).fetchone()
        return rows, event
    finally:
        db.rollback()

def view(db, batch=None, once=False):
    seen = {}
    last_event = None
    print('Bản 2 · Lời giao và lời trả')
    print('Nhập số lô rồi nhấn Enter để xem lại. Nhấn Enter trên dòng trống để theo dõi lượt mới.')
    while True:
        rows, event = snapshot(db)
        selected = [r for r in rows if r[0] in (f'read-B{batch:02}',f'supplement-B{batch:02}')] if batch else rows
        changed = selected if batch else (selected[-1:] if not seen else selected)
        for row in changed:
            if seen.get(row[0]) != row[1]:
                show(row)
        if not selected and not seen:
            print('Chưa có lời giao cho lô này.' if batch else 'Chưa có lời giao.')
        seen = {r[0]:r[1] for r in selected} or {'empty':None}
        if event and last_event != event[0] and event[1] in ('team.result','team.stopped'):
            info = json.loads(event[2])
            print('\n' + safe('Task đã dừng · ' + info['reason'] if event[1]=='team.stopped' else 'Đã có kết quả cuối.'))
        last_event = event[0] if event else None
        sys.stdout.flush()
        if once:
            return
        if select.select([sys.stdin],[],[],5)[0]:
            line = sys.stdin.readline()
            if not line:
                return
            choice = line.strip()
            if not choice or (re.fullmatch(r'[0-9]{1,2}',choice) and 1<=int(choice)<=68):
                batch = int(choice) if choice else None
                seen, last_event = {}, None
            else:
                print('Nhập số từ 1 đến 68, hoặc nhấn Enter để theo dõi.')
                sys.stdout.flush()

if __name__ == '__main__':
    args = argparse.ArgumentParser()
    args.add_argument('--lo',type=int,choices=range(1,69))
    args.add_argument('--once',action='store_true')
    opts = args.parse_args()
    try:
        with sqlite3.connect((root/'ledger.sqlite3').as_uri()+'?mode=ro',uri=True) as db:
            view(db,opts.lo,opts.once)
    except KeyboardInterrupt:
        pass
