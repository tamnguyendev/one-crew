#!/usr/bin/env python3
import json, os, subprocess, sys, time, shlex
from pathlib import Path

here=Path(__file__).resolve().parent
lab=here.parents[1]
product=lab/'.local/product-docker-runner'
source=lab/'onecrew-plan/tong-hop-he-thong-docker/source'
state=lab/'.local/ledger'
selector='plan-ns:tong-hop-repair-1'
root_sha='93a96329bea3c8322c212424a103446545aa80d131809afb5c859ef85a944e1b'
parent=["TASK-d69e242f946346b1b03066fb1c981843","ATT-d9ae9018ea0f45ab9928151bb2c677e4","8a87162a-c355-44fb-8b02-e784ed355bec"]
def cli(module,*args,check=True):
    q=subprocess.run([sys.executable,'-B','-m',module,'--project',str(source),'--state-root',str(state),*args],
                     cwd=product,text=True,capture_output=True)
    if check and q.returncode:
        raise SystemExit(q.stdout or q.stderr)
    return q

v=json.loads(cli('onecrew.console','plan','show',selector).stdout)
if v['sha']!=root_sha or v['revision']!=1: raise SystemExit('Bản trình đã đổi.')
req=json.loads((here/'request.json').read_bytes())
print("OneCrew · sửa đúng 3 lỗi từ bản 17b90628 của tong-hop-he-thong")
print("4 tệp trích dùng lại · 1 lượt lead · 1 lượt review · tối đa 120 phút")
print("Sau khi lưu hồ sơ, OneCrew xóa container rồi mở /onecrew ở phần diff.")
print("Yêu cầu "+req['id']+" · bản 1")
if not sys.stdin.isatty(): raise SystemExit('Cần Terminal tương tác.')
reference='Chủ dự án nhập A trong Terminal cho '+req['id']+'; sửa ba lỗi, một vòng soát.'
if v['status']!='approved':
    while True:
        answer = input("Gõ A rồi nhấn Enter để chạy (Enter trống để hoãn): ").strip()
        if answer.startswith("\x1b[200~") and answer.endswith("\x1b[201~"):
            answer = answer[6:-6].strip()
        if answer.lower() == "a":
            break
        if not answer:
            raise SystemExit("Đã hoãn. Yêu cầu vẫn chờ trong sổ.")
        print("Terminal nhận ký tự khác A. Vui lòng gõ lại ngay tại đây.", flush=True)
    cli('onecrew.console','owner','approve',selector,'--revision','1','--choose','A','--reference',reference)
v=json.loads(cli('onecrew.console','plan','show',selector).stdout)
if not v['approved_by_owner'] or v['approved_revision']!=1 or v['sha']!=root_sha or v['step0']['chosen']!='A':
    raise SystemExit('Chưa thấy biên nhận phù hợp.')
rq=json.loads(cli('onecrew','request','show',req['id'],'--json').stdout)
if rq['state']=='pending':
    reply=cli('onecrew','request','reply',req['id'],'--revision',req['revision'],'--choice','approve_A',
              '--decided-by','user','--source','owner terminal','--reference',reference,'--json')
    (here/'owner-reply.json').write_text(reply.stdout)
elif (rq.get('answer') or {}).get('choice')!='approve_A':
    raise SystemExit('Câu trả lời không khớp.')
print('Đã duyệt. OneCrew bắt đầu lượt sửa trong Docker.',flush=True)
result=cli('onecrew.console','engine','synthesis-repair',*parent,check=False)
(here/'result.json').write_text(result.stdout)
r=json.loads(result.stdout)
if r.get('status') not in ('PASS','REVIEW_BLOCKED') or r.get('cleanup')!='removed':
    raise SystemExit('OneCrew: '+str(r.get('error') or r.get('status') or result.stderr[:240]))
ids=[r[k] for k in ('task_id','attempt','session_id')]
out=lab.joinpath('runs',*ids)
cli('onecrew.console','engine','synthesis-open',*ids,str(out))
print('Kết quả',r['status'],'·',out,flush=True)
sid='oc-repair-'+ids[0][5:13]
process=subprocess.run(['screen','-U','-dmS',sid,'env','LANG=en_US.UTF-8','LC_ALL=en_US.UTF-8','TERM=xterm-256color','/opt/homebrew/bin/claude','--plugin-dir',str(product/'plugins/onecrew')],cwd=out,check=True)
def sc(*args):subprocess.run(['screen','-S',sid,'-p','0','-X',*args],check=True)
time.sleep(4)
sc('encoding','UTF-8','UTF-8');sc('width','190','50');sc('stuff','/onecrew');time.sleep(.5);sc('stuff','\r');time.sleep(1)
os.execvp('screen',['screen','-U','-r',sid])
