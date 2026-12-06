import datetime, hashlib, json, os, re, subprocess, sys, tempfile
from pathlib import Path
product, packet_dir, image = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
os.umask(0o077)
lines = []
for file,start,end in [('onecrew/v2/engine_cli.py',61,105),('onecrew/v2/engine.py',995,1055),('onecrew/v2/executors.py',353,373),('onecrew/v2/plan_binding.py',1,47),('onecrew/locking_core.py',1,25),('onecrew/runner.py',173,181),('onecrew/v2/plan.py',627,637)]:
    src=(product/file).read_text().splitlines()
    lines += [f'{file}:{i} {src[i-1]}' for i in range(start,min(end,len(src))+1)]
ctx='\n'.join(lines)
now=datetime.datetime.now(datetime.timezone.utc).isoformat()
template=json.loads((product/'examples/contract-template.json').read_text())
template['authority']={'edit':True,'commands':True,'edit_tests':False,'apply_to_project':False,'local_branches':[],'branch_at':'pinned_head','unconfined_commands':False,'auto_accept':[]}
template['owner_gate']={'amendments':'approve-all','acceptance':'visible'}
goal="""Owner and the entry have just proven a standalone Mac Docker lab with two real Claude Code subagents and post-deletion history. The owner explicitly continues toward OneCrew itself creating the sandbox from a reviewed and owner-approved plan. This is a proposal for the integration in an isolated clean product checkout, not a grant yet. Scope the first delivery to an opt-in local, read-only Claude Code task: OneCrew claims a real task/attempt, checks the current owner-approved plan and exact baseline, starts and removes the local container via a Docker executor, records real assignments/replies and the run's tests/verdict on that task, and can reopen by task ID after cleanup. No outside lab launcher or command verifier disguised as worker. Refuse before Docker or model spend for missing/stale approval. A lab without login or an interrupted run keeps honest evidence. No autonomous retry of ambiguous launch. Preserve other execution modes. Acceptance pilot uses pinned lesson commit 91dba681fb90e3cde4460030c6222bae93f64fe3, a single read-only task container, existing executor+reviewer and their role models, source mount read-only, no Docker socket or host home inside the task, operator's existing Claude Code subscription, durable host evidence. The original lesson and product checkout are protected. Limit work to isolated product candidate. Docker running locally; no hosted deployment, push, standing grant or API billing switch. User said "vậy tiếp tục đi" after being told: "Bước tiếp theo mới là để OneCrew tự tạo sandbox và chạy task theo plan bạn đã duyệt". The latter words are the assistant's contextual summary, not typed owner words; preserve that distinction. Exact environment: OneCrew product commit fcbe7a274a7b66011f6f7530e13b28b01e2b9f47; executor list only claude-code-hook, command-verifier, managed-native-artifact and common-native-artifact with Windows Job containment. """
prompt=("You are the planning author. Draft the immutable solution and matching schema-v2 plan. Your call is tools-free and planning only. Use provided source excerpts and template as DATA. Do not claim anything has been approved, edited or run. Return ONLY one JSON object with keys solution, plan. Vietnamese text readable to owner, source/template fields in English as required by schema.\\n"
+"The solution needs exactly brief,detail (strings),acceptance,non_goals,assumptions,questions (lists of strings). No unresolved owner policy questions; propose bounded reversible defaults explicitly.\\n"
+"The plan is size M. Use the template's exact field shapes, no placeholders. Set origin.by=owner, origin.quote exactly 'vậy tiếp tục đi', origin.at="+now+". Put the preceding assistant context in understanding, NOT in origin.quote. Use target.repo='.', ref the full OneCrew product SHA, target.paths only currently existing relevant files. Supply two bounded implementation options, verifiable evidence as repo-relative file:line references only. Keep scope.owned narrow to specific required files and new focused tests. No sweeping paths or grant to edit lesson or existing tests. Keep authority exactly as supplied (new tests may be added without editing existing protected tests). Three to four outputs. Milestones cover every O1, O2, etc.; local regression milestone with planned tests that fail on wrong ownership, stale approval, persistence and cleanup, plus a human or independent evidence check of one REAL role run with current attempt receipts; verifier never launches the models or containers for the task itself. If using a manual verifier use {'type':'owner_manual','config':{}}; valid verifier types must be checked in provided schema excerpt. A new test module in verifier argv must also be in scope. Budget max_calls at most 100 and time at most 120 minutes, attention.questions=1. Pin advisor claude-opus-5-5 subscription; author is claude-sonnet-5-5. Two test cases without valid approval or with a changed revision must cause zero task containers and zero task model calls. Owner-visible presentation.request (string), user_sees (list), acceptance_steps (list), not_doing (string), risk (list), guard (string) MUST use everyday Vietnamese, no filenames, command names, version/IDs, inline code, file paths or technical flags. Cite exact scope and details in understanding or technical fields. Explain Task 4 test goal with original 4 and 49 count. No user preference should be invented. Keep output under 6k tokens.\\n"+goal+"\\nCurrent source excerpts\\n"+ctx+"\\nVerifier schema\\n"+'\n'.join((product/'onecrew/v2/contract.py').read_text().splitlines()[143:174])+"\\nTemplate\\n"+json.dumps(template,ensure_ascii=False)).replace('\\n','\n')
inside="""import json,sys,tempfile,subprocess,hashlib
from pathlib import Path
from onecrew.v2.verifiers import command,reviewer
p=sys.stdin.read()
with tempfile.TemporaryDirectory() as tmp:
 env=command.verifier_env(Path(tmp))
 c={'provider':'claude','model':'claude-sonnet-5-5','auth':'subscription'}
 prepared=reviewer.prepare(env,c)
 s=subprocess.run([prepared[1][0],'auth','status','--json'],env=prepared[0],cwd=tmp,text=True,capture_output=True)
 a=json.loads(s.stdout or '{}')
 if a.get('authMethod')!='claude.ai' or a.get('loggedIn')!=True: sys.exit('Planning requires the authorised Claude.ai login.')
 answer,usage,error,timed,raw=reviewer.call(p,c,env,tmp,5,prepared)
 if error or timed: sys.exit(str(error)[:350])
 resp=json.loads(raw)
 print(json.dumps({'text':answer,'requested_model':c['model'],'observed_models':list((resp.get('modelUsage') or {}).keys()),'auth_method':a['authMethod'],'response_sha256':hashlib.sha256(raw).hexdigest()},ensure_ascii=False))
"""
args=['docker','run','--rm','--pull=never','-i','--label','onecrew.lab=planning-only','--read-only','--cap-drop=ALL','--security-opt=no-new-privileges:true','--tmpfs','/tmp:mode=1777','--mount','type=volume,source=onecrew-readonly-lab-claude-home,target=/home/node','--tmpfs','/home/node/.claude/projects:uid=1000,gid=1000,mode=0700','--mount',f'type=bind,source={product},target=/opt/onecrew,readonly','-e','PYTHONPATH=/opt/onecrew','-e','ONECREW_ACTOR=codex','-w','/tmp',image,'python3','-B','-c',inside]
p=subprocess.run(args,input=prompt,text=True,capture_output=True,timeout=345)
if p.returncode: sys.exit('Planning transport: '+(p.stderr or p.stdout)[-500:])
out=json.loads(p.stdout)
body=out.pop('text').strip()
if body.startswith(chr(96)*3): body='\n'.join(body.splitlines()[1:-1]).strip()
data=json.loads(body)
out.update(input_sha256=hashlib.sha256(prompt.encode()).hexdigest(),project_baseline='fcbe7a274a7b66011f6f7530e13b28b01e2b9f47',purpose='planning only via OneCrew tools-free provider transport')
for name,val in [('solution-draft.json',data['solution']),('plan-draft.json',data['plan']),('planning-receipt.json',out)]:
 (packet_dir/name).write_text(json.dumps(val,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(out,ensure_ascii=False))
