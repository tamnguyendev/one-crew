#!/usr/bin/env python3
import datetime
import json
import sqlite3
import sys
import time
from pathlib import Path

lab = Path(__file__).resolve().parents[2]
database = lab / '.local/ledger/ledger.sqlite3'
task = 'TASK-ec3153b1cfe8444db1a9430184f70e12'

def progress(db):
    db.execute('BEGIN')
    try:
        rows = db.execute('SELECT request_key,status FROM attempts WHERE task_id=? ORDER BY rowid', (task,)).fetchall()
        event = db.execute("""SELECT kind,payload FROM events WHERE task_id=?
            AND kind IN ('team.stopped','team.result','attempt.launched','attempt.settled')
            ORDER BY seq DESC LIMIT 1""", (task,)).fetchone()
        questions = db.execute("SELECT payload FROM requests WHERE task_id=? AND state='pending'", (task,)).fetchall()
    finally:
        db.rollback()
    returned = sum(key.startswith('read-') and status == 'settled' for key, status in rows)
    print('Nghiên cứu tài liệu Claude · Bản 2')
    print('Đã kết thúc lượt đọc của %d/68 lô.' % returned)
    if questions:
        for (payload,) in questions:
            print('Chờ bạn quyết định. ' + json.loads(payload)['question'])
    if event and event[0] == 'team.stopped':
        print('Đã dừng. ' + json.loads(event[1])['reason'])
    elif event and event[0] == 'team.result':
        result = json.loads(event[1])
        print('Đã có báo cáo. Kết luận review: ' + result['review']['verdict'])
        if result.get('partial'):
            print('Một phần tài liệu được ghi nhận là chưa đọc đủ.')
    else:
        for key, status in rows:
            if status in ('running','reserved'):
                action = 'Đang chạy' if status == 'running' else 'Chuẩn bị chạy'
                if key.startswith('read-B'):
                    print(action + ' lượt đọc lô ' + str(int(key[6:])) + '/68.')
                elif key.startswith('supplement-B'):
                    print(action + ' lượt bổ sung cho lô ' + str(int(key[12:])) + '.')
                else:
                    print(action + ' · ' + key)
                break
        else:
            print('Chưa ghi nhận lượt đang chạy.')
    print('Cập nhật lúc ' + datetime.datetime.now().strftime('%H:%M:%S') + ' · Ctrl+C để đóng.')

with sqlite3.connect(database.as_uri() + '?mode=ro', uri=True, timeout=5) as db:
    try:
        while True:
            if sys.stdout.isatty():
                print('\033[2J\033[H', end='')
            progress(db)
            if '--once' in sys.argv:
                break
            time.sleep(5)
    except KeyboardInterrupt:
        pass
