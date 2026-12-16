"""TRANGE3 (part 2): the tracking page after the E3 mock-up, in a real headless Chrome or Edge (the CDP driver of tests/test_ui33_task_first.py).

Cases B01..B08 are new behaviour: on a tree without the new page they fail BY ASSERTION (#story is not there, so the first assert of each case says so).
A missing browser or Node.js is a failed case (drive() raises AssertionError), never a silent pass. No hook is installed, no provider or remote tool is called.

One sample ledger (two: Vietnamese words and English words) is built once in setUpModule on a temporary project and state root; the three browser
sessions (desktop 1280x900, phone 390x844, English desktop) run once each, lazily, and the cases read their facts. Each session waits (polls, with a
time limit) until #story has content and the task column holds the six sample tasks before it measures anything.

Assumed DOM (front-end's frame): #story holds #st-head (h1, .st-subline), #st-turn, ol#st-steps (li[data-key] approve|work|verdict|review|try),
#st-who (.st-who-row[data-kind]), #st-talk (details.st-round with span.st-tag), #st-hidden, details#st-old (summary "Chi tiết cũ"); the task column
#st-nav holds [data-group] need|ai|done with an h3 and button.st-task (data-plan, .st-name, .st-sub, aria-current); #st-all opens the old list;
at 390 px #st-bar holds button#st-menu, #st-nav.open and #st-shade.open show the drawer; .st-vi is the Vietnamese result line, .st-raw the raw words.
Red means (computed colour, alpha above 0.3): R >= 120, G <= 90, B <= 90 and R - max(G, B) >= 70; blue: B >= 150, B - R >= 80, B - G >= 40.
"""
import datetime
import os
import re
import tempfile
import unittest
import urllib.parse
from pathlib import Path

from onecrew.v2 import plan as plans, tracking, verdict
from tests import test_trange3 as t3
from tests.test_ui33_task_first import Served, drive
from tests.v2_fixture import BAD, OK, milestone

VI = re.compile('[àáảãạăắằẳẵặâấầẩẫậđèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵ]')
PLANS = ('P1', 'W1', 'F1', 'T1', 'R1', 'D1')
WORDS = {
    'vi': {'titles': {'P1': 'XA1: Việc hai lần trượt: phần phụ', 'W1': 'XB1: Việc chờ duyệt: phần phụ', 'F1': 'XC1: Việc kiểm trượt: phần phụ',
                      'T1': 'XD1: Việc chưa bắt đầu: phần phụ', 'R1': 'XE1: Việc đang kiểm: phần phụ', 'D1': 'XF1: Việc đã xong: phần phụ'},
           'role': t3.ROLE, 'guide': '# Việc\n', 'pres': None,
           'd1': ('Hãy soát trang mới', 'Soát trang', 'Kết quả: Đã soát xong phần đầu của trang.\nChi tiết: nhiều việc nhỏ.'),
           'd2': ('Viết ca thử cho trang', 'Viết thử', 'Done editing the page and the checks for it. Nothing else is left to do here.'),
           'note': 'Làm xong phần đầu', 'reason': 'sửa lại lệnh kiểm'},
    'en': {'titles': {'P1': 'XA1: Failed twice then fixed: part', 'W1': 'XB1: Waits for approval: part', 'F1': 'XC1: Check failed: part',
                      'T1': 'XD1: Not started: part', 'R1': 'XE1: Check running: part', 'D1': 'XF1: Finished: part'},
           'role': {'name': 'front-end', 'description': 'Edits files', 'tools': ['Read', 'Edit'], 'model': 'claude-sonnet-5-5', 'prompt': 'You edit files.'},
           'guide': '# Work\n',
           'pres': {'request': 'Add the sample file and prove it works.', 'user_sees': ['The sample file is in the project.'],
                    'acceptance_steps': ['Open the sample file and read it.'], 'not_doing': 'No other part is changed.'},
           'd1': ('Review the new page', 'Review page', 'Reviewed the first part of the page.\nDetails: many small things.'),
           'd2': ('Write checks for the page', 'Write checks', 'Done editing the page and the checks for it. Nothing else is left to do here.'),
           'note': 'First part is done', 'reason': 'fixed the check command'},
}


def fill(case, w):
    """The sample: P1 (revision 1 failed twice, revision 2 approved and passed, two deliveries, a duplicate note) waits for the owner to try;
    W1 waits for approval; F1 failed a check; T1 is not started; R1 has a check running; D1 is accepted."""
    def contract(ms, name, roles=None):
        value = case.raw(ms, roles=[w['role']] if roles else None, title=w['titles'][name])
        if w['pres']: value['presentation'] = dict(w['pres'])
        if roles: value['assignment']['guide'] = w['guide']
        return value
    case.propose('P1', contract([milestone('M1', BAD, max_repairs=3)], 'P1', roles=True))
    case.owner_ok('P1', 1)
    case.go('P1', 'M1', 2)
    case.amend('P1', contract([milestone('M1', OK, max_repairs=3)], 'P1', roles=True), reason=w['reason'])
    case.owner_ok('P1', 2)
    case.go('P1', 'M1')
    (t1, l1, r1), (t2, l2, r2) = w['d1'], w['d2']
    case.put('P1', case.delegate('c1', t1, label=l1), case.returned('c1', 'a1', r1, label=l1),
             case.delegate('c2', t2, label=l2), case.returned('c2', 'a2', r2, label=l2))
    case.put('P1', case.note_to('S2', w['note']))
    case.put('P1', case.note_to('S2', w['note']))
    case.propose('W1', contract([milestone('M1', OK, max_repairs=3)], 'W1'))
    case.propose('F1', contract([milestone('M1', BAD, max_repairs=3)], 'F1'))
    case.owner_ok('F1', 1)
    case.go('F1', 'M1')
    case.propose('T1', contract([milestone('M1', OK, max_repairs=3)], 'T1'))
    case.owner_ok('T1', 1)
    case.propose('R1', contract([milestone('M1', OK, max_repairs=3)], 'R1'))
    case.owner_ok('R1', 1)
    started = datetime.datetime.now(datetime.timezone.utc)
    case.put('R1', ('verdict.run_started', {'plan': 'R1', 'revision': 1, 'milestone': 'M1', 'run_id': 'run-live-1', 'kind': 'command', 'pid': os.getpid(),
                                             'host': verdict.this_host(), 'started': started.isoformat(), 'max_minutes': 15,
                                             'deadline': (started + datetime.timedelta(minutes=30)).isoformat()}))
    case.propose('D1', contract([milestone('M1', OK, max_repairs=3)], 'D1'))
    case.owner_ok('D1', 1)
    case.go('D1', 'M1')
    with case.ledger.transaction() as conn:
        state = plans.derive(case.ledger, conn, 'D1')
    last = state['verdicts'][-1]
    case.put('D1', ('plan.accepted', {'plan': 'D1', 'revision': 1, 'sha': state['revisions'][1]['sha'], 'by': 'owner', 'reference': 'fixture: accepted',
                                      'artifact_sha': last['artifact_sha'], 'receipts': {'M1': last['receipt']}}))


class Built:
    cases, temp, facts = {}, None, {}


def setUpModule():
    Built.temp = tempfile.TemporaryDirectory(prefix='t3b-', ignore_cleanup_errors=True)
    for lang in ('vi', 'en'):
        case = t3.TestTrange3('test_rounds_split_by_approved_revision')
        case.setUp()
        if lang == 'en': (case.ledger.state_root / 'tracking.json').unlink()
        fill(case, WORDS[lang])
        Built.cases[lang] = case


def tearDownModule():
    for lang in ('en', 'vi'):
        if lang in Built.cases: Built.cases[lang].doCleanups()
    if Built.temp: Built.temp.cleanup()


# ---- the JavaScript run in the page (every step waits for the data, none throws: a section that fails reports its error) ---------------------------------
HELP = r'''
const wait=async(f,ms)=>{try{return await until(f,ms||25000,'')}catch(e){return null}};
const norm=s=>String(s==null?'':s).replace(/\s+/g,' ').trim();
const all=(s,r)=>Array.from((r||document).querySelectorAll(s));
const vis=e=>{if(!e)return false;const cs=getComputedStyle(e);return e.getClientRects().length>0&&cs.visibility!=='hidden'&&cs.display!=='none'};
const out={story:false,errors:{}};
const sec=(k,f)=>{try{f()}catch(e){out.errors[k]=String(e&&e.message||e)}};
const ready=await wait(()=>{const s=$('#story');return s&&s.children.length>0&&norm(s.textContent).length>20&&all('#st-nav button.st-task').length>=6});
if(!ready)return out;
out.story=true;await sleep(800);
'''
COLOR = r'''
const parse=s=>{const m=/rgba?\(([^)]+)\)/.exec(s||'');if(!m)return null;const p=m[1].split(/[ ,\/]+/).filter(Boolean).map(Number);return {r:p[0],g:p[1],b:p[2],a:p.length>3?p[3]:1}};
const isRed=c=>!!c&&c.a>0.3&&c.r>=120&&c.g<=90&&c.b<=90&&c.r-Math.max(c.g,c.b)>=70;
const isBlue=c=>!!c&&c.a>0.3&&c.b>=150&&c.b-c.r>=80&&c.b-c.g>=40;
const paint=e=>{const cs=getComputedStyle(e),f=[];
  if(Array.from(e.childNodes).some(n=>n.nodeType===3&&n.nodeValue.trim()))f.push(['color',parse(cs.color)]);
  f.push(['background',parse(cs.backgroundColor)]);
  for(const s of ['Top','Right','Bottom','Left'])if(parseFloat(cs['border'+s+'Width'])>0&&!/none|hidden/.test(cs['border'+s+'Style']))f.push(['border',parse(cs['border'+s+'Color'])]);
  return f};
const under=r=>r?[r].concat(all('*',r)).filter(vis):[];
const tone=(els,test)=>els.filter(e=>paint(e).some(p=>test(p[1])));
const brief=e=>(e.tagName+'.'+String(e.className)+'#'+e.id+' '+norm(e.textContent).slice(0,40));
'''
DESKTOP = HELP + COLOR + r'''
sec('b01',()=>{
  const ids=['st-head','st-turn','st-steps','st-who','st-talk','st-hidden','st-old'],els=ids.map(i=>document.querySelector('#story #'+i));
  out.ids=ids.map((i,n)=>els[n]?i:null);
  out.order=els.every(Boolean)&&els.every((e,n)=>n===0||!!(els[n-1].compareDocumentPosition(e)&Node.DOCUMENT_POSITION_FOLLOWING));
  out.h1=norm((document.querySelector('#st-head h1')||{}).textContent);out.subline=!!document.querySelector('#st-head .st-subline');
  out.steps=all('#st-steps li').map(l=>l.dataset.key);out.who=all('#st-who .st-who-row').map(r=>r.dataset.kind);
  out.rounds=all('#st-talk details.st-round').length;out.hidden=norm((document.querySelector('#st-hidden')||{}).textContent);
  out.groups=all('#st-nav [data-group]').map(g=>({group:g.dataset.group,h3:norm((g.querySelector('h3')||{}).textContent),
    tasks:all('button.st-task',g).map(b=>({plan:b.dataset.plan,name:norm((b.querySelector('.st-name')||{}).textContent),sub:norm((b.querySelector('.st-sub')||{}).textContent),cur:b.getAttribute('aria-current')}))}));
  out.allLink=norm((document.querySelector('#st-all')||{}).textContent)});
sec('b03',()=>{
  const reds=tone(all('body *').filter(e=>!/^(SCRIPT|STYLE|TEMPLATE|HEAD)$/.test(e.tagName)&&vis(e)),isRed);
  const where=e=>{const p=[];for(let n=e;n&&n!==document.body;n=n.parentElement)p.unshift(n.tagName.toLowerCase()+(n.id?'#'+n.id:'')+String(n.className&&n.className.baseVal===undefined?n.className:'').split(' ').filter(Boolean).map(c=>'.'+c).join('')+Array.from(n.attributes).filter(a=>/^data-(plan|key|kind|group|fail)$/.test(a.name)).map(a=>'['+a.name+'='+a.value+']').join(''));return p.join(' > ')+' :: '+norm(e.textContent).slice(0,50)};
  // The failures of the sample that the selected task (P1) shows: revision 1 failed milestone M1 twice. Each is named by a data-key of its own
  // block (the step "Máy kiểm", the round of revision 1), never by the general class alone.
  const KNOWN={step:{sel:'#story #st-steps li[data-key=verdict] em.st-bad',text:'trước đó trượt 2 lần'},
    round:{sel:'#story #st-talk details.st-round[data-key=rev-1] > summary .st-tag.bad',text:'trượt 2 lần'},
    line:{sel:'#story #st-talk details.st-round[data-key=rev-1] > .st-body .st-line .st-tag.bad',text:'trượt',ctx:'M1'}};
  const found={};for(const k of Object.keys(KNOWN))found[k]=all(KNOWN[k].sel).filter(vis);
  const owners=e=>Object.keys(found).filter(k=>found[k].some(m=>m.contains(e)));
  const off=reds.filter(e=>owners(e).length!==1);
  out.known={};for(const k of Object.keys(KNOWN)){const ms=found[k];
    out.known[k]={n:ms.length,text:ms.map(m=>norm(m.textContent)),ctx:ms.map(m=>norm((m.closest('.st-line')||m).textContent)),red:ms.map(m=>tone(under(m),isRed).length>0)}}
  out.knownWant=KNOWN;
  const turn=under($('#story #st-turn')),tryLi=under($('#story #st-steps li[data-key=try]'));
  out.red={where:reds.map(where),count:reds.length,offenders:off.slice(0,8).map(where),turnFound:turn.length>0,turnBlue:tone(turn,isBlue).length>0,turnRed:tone(turn,isRed).map(brief),
    tryFound:tryLi.length>0,tryBlue:tone(tryLi,isBlue).length>0,tryRed:tone(tryLi,isRed).map(brief),tryClass:((document.querySelector('#story #st-steps li[data-key=try]')||{}).className||'')}});
sec('b06',()=>{
  out.vi=all('.st-vi').map(e=>({text:norm(e.textContent),visible:vis(e),inWho:!!e.closest('#st-who')}));
  out.raw=all('.st-raw').map(e=>({text:norm(e.textContent),italic:getComputedStyle(e).fontStyle,inWho:!!e.closest('#st-who')}))});
sec('b05',()=>{
  out.verdictStep=norm((document.querySelector('#st-steps li[data-key=verdict]')||{}).textContent);
  out.roundTags=all('#st-talk details.st-round').map(d=>({title:norm((d.querySelector('summary')||{}).textContent),tags:all('.st-tag',d).map(t=>norm(t.textContent))}))});
sec('b04',()=>{
  const old=document.querySelector('details#st-old');
  out.old={found:!!old,tag:old?old.tagName:null,open:old?old.open:null,summary:norm(old&&old.querySelector('summary')?old.querySelector('summary').textContent:''),
    has:{}};
  if(old)for(const [k,s] of [['tiles','.tiles4'],['run','[data-dau-trang]'],['parties','[data-cac-ben]'],['need','details.need'],['deep','section.deep'],['deepScope','#deep-scope'],['deepRepair','#deep-repair']])out.old.has[k]=old.querySelectorAll(s).length});
const rep=()=>$('#st-old #deep-repair');    // the page redraws and replaces the node: look it up again at every poll
if(rep()){if(!rep().open)rep().querySelector('summary').click();
  const settled=await wait(()=>{const x=rep();if(!x)return false;const t=norm(x.textContent);return x.open&&t.length>0&&!/Mở mục này để trang đọc đủ|Đang lấy chi tiết/.test(t)},40000);
  out.repair={settled:!!settled,text:norm((rep()||{}).textContent)};out.oldText=norm(($('details#st-old')||{}).textContent)}
return out;'''
CLICK_ALL = r'''
const a=document.querySelector('#st-all');if(!a)return {found:false};a.click();return {found:true};'''
OLD_LIST = r'''
const wait=async(f,ms)=>{try{return await until(f,ms||25000,'')}catch(e){return null}};
const all=(s,r)=>Array.from((r||document).querySelectorAll(s));
const vis=e=>{if(!e)return false;const cs=getComputedStyle(e);return e.getClientRects().length>0&&cs.visibility!=='hidden'&&cs.display!=='none'};
const q=await wait(()=>{const e=$('#q');return e&&vis(e)&&all('#list li.task').length>=6});
return {q:!!q,rows:all('#list li.task').length,chips:all('.fchip').length,filters:!!$('#kind')};'''
PHONE = HELP + r'''
const nav=$('#st-nav'),shade=$('#st-shade'),menu=$('#st-menu');
const hidden=()=>{if(!nav)return null;const cs=getComputedStyle(nav),r=nav.getBoundingClientRect();return cs.display==='none'||cs.visibility==='hidden'||r.right<=1||r.left>=innerWidth};
const open=()=>({nav:!!(nav&&nav.classList.contains('open')),shade:!!(shade&&shade.classList.contains('open'))});
out.found={nav:!!nav,shade:!!shade,menu:!!menu};
out.closedHidden=hidden();out.menuText=norm(menu&&menu.textContent);out.menuVisible=vis(menu);
if(menu){menu.click();await sleep(600);out.opened=open();out.openedHidden=hidden();
  key(document.body,'Escape');await sleep(600);out.afterEscape=open();
  menu.click();await sleep(600);out.reopened=open();
  if(shade)shade.click();await sleep(600);out.afterShade=open()}
return out;'''
ENGLISH = HELP + r'''
all('details').forEach(d=>{d.open=true});await sleep(4000);all('details').forEach(d=>{d.open=true});await sleep(2000);
all('a').filter(a=>/^(Tiếng Việt|English)$/.test(norm(a.textContent))).forEach(a=>{a.style.display='none'});   // the language switcher is not page text
out.text=document.body.innerText;out.length=out.text.length;out.nav=all('#st-nav button.st-task').length;
return out;'''
# Run last in the desktop session (it breaks the page's connection on purpose). The connection is cut inside the page: every /api/ request is refused,
# the next poll of the page then writes "MẤT KẾT NỐI" into #health (.hstat.bad) and #conn. The "held" states have no source in the sample ledger, so the
# page's own held/stale/blocked classes are put on probe elements; the page's style sheet decides their colours.
LOST = r'''
const wait=async(f,ms)=>{try{return await until(f,ms||25000,'')}catch(e){return null}};
const norm=s=>String(s==null?'':s).replace(/\s+/g,' ').trim();
const all=(s,r)=>Array.from((r||document).querySelectorAll(s));
const vis=e=>{if(!e)return false;const cs=getComputedStyle(e);return e.getClientRects().length>0&&cs.visibility!=='hidden'&&cs.display!=='none'};
''' + COLOR + r'''
const out={errors:{}};
const real=window.fetch;window.fetch=function(u){const s=String((u&&u.url)||u);if(s.indexOf('/api/')>=0)return Promise.reject(new Error('refused by the test'));return real.apply(this,arguments)};
try{
  const h=await wait(()=>{const x=$('#health');return x&&x.classList.contains('bad')&&vis(x)&&/MẤT KẾT NỐI/.test(x.textContent)&&x},90000);
  await sleep(500);
  const on=[...all('#health,#conn,#dconn,.hstat,.gstale,.dstatus')].filter(vis);
  out.lost={health:!!h,text:norm(h&&h.textContent).slice(0,40),cls:h?h.className:'',n:on.length,
    red:on.map(e=>tone(under(e),isRed).map(brief)).filter(x=>x.length),connBad:!!document.querySelector('#conn.bad')}
}catch(e){out.errors.lost=String(e&&e.message||e)}
try{
  const box=document.createElement('div');box.id='probe-hold';
  box.innerHTML='<div class="dstatus stale">held: showing old data</div><div class="dstatus err">held: could not load</div><div class="stale-need">held: an old request</div>'
    +'<span class="stale-tpl">held: old command</span><div class="tl-out">held: blocked output</div><span class="tl-st bad">blocked</span>'
    +'<table class="mx"><tr><td class="bad">held cell</td></tr></table><span class="hstat bad">held</span><span style="color:var(--blk);border:1px solid var(--blk)">held amber</span>';
  document.body.appendChild(box);await sleep(300);
  const els=all('#probe-hold > *, #probe-hold td').filter(vis);
  out.hold={n:els.length,want:10,red:els.map(e=>tone(under(e),isRed).map(brief)).filter(x=>x.length)}
}catch(e){out.errors.hold=String(e&&e.message||e)}
return out;'''
# B08: the page has no story (the request failed, or never finishes); the repair row of "Xem sâu" must claim nothing about earlier failures
REPAIR = HELP + r'''
// The script of the page is closed (no ST, no renderDetail from outside): the page is put in "no story for this task" by refusing (or never answering) /api/story
// and then opening D1, a task that never failed and whose story was not read; with the real story its repair row says "Chưa có lần kiểm nào không đạt".
const mode='@MODE@';
const rep=()=>$('#st-old #deep-repair');
const loaded=t=>t.length>0&&!/Mở mục này để trang đọc đủ|Đang lấy chi tiết/.test(t);
const drawn=async ms=>wait(()=>{const x=rep();if(!x)return false;if(!x.open){const s=x.querySelector('summary');if(s)s.click();return false}return loaded(norm(x.textContent))},ms);
const realFetch=window.fetch;
if(mode!=='real')window.fetch=function(u){const s=String((u&&u.url)||u);if(s.indexOf('/api/story')>=0)return mode==='err'?Promise.reject(new Error('refused by the test')):new Promise(function(){});return realFetch.apply(this,arguments)};
const btn=$('#st-nav button.st-task[data-plan=D1]');out.button=!!btn;
if(btn){btn.click();
  out.shown=!!await wait(()=>/Việc đã xong/.test(norm((document.querySelector('#st-head h1')||{}).textContent)),40000);
  const o=$('#st-old');if(o)o.open=true;
  await wait(()=>rep(),40000);
  const settled=await drawn(40000);await sleep(mode==='real'?800:2500);
  const x=rep();out.mode=mode;
  out.repair={found:!!x,settled:!!settled,open:!!(x&&x.open),text:norm((x||{}).textContent)};
  out.noStory={turnHidden:!!($('#st-turn')&&$('#st-turn').hidden),stepsHidden:!!($('#st-steps')&&$('#st-steps').hidden),whoHidden:!!($('#st-who')&&$('#st-who').hidden)}}
return out;'''


def spots(text):
    return ['...' + text[max(0, m.start() - 30):m.end() + 30].replace('\n', ' ') + '...' for m in list(VI.finditer(text.lower()))[:6]]


class TrangeBrowser(unittest.TestCase):
    def link(self, lang, server, name):
        task = next(t for p in tracking.overview(Built.cases[lang].ledger.state_root)['projects'] for t in p['tasks'] if t['plan'] == name)
        return server.url.rstrip('/') + '/?plan=' + urllib.parse.quote(task['selector']) + '&project_id=' + task['project_id'] + ('&lang=en' if lang == 'en' else '')

    def facts(self, which):
        """The facts of one browser session (run once; a failure of the session stays a failure of every case that reads it)."""
        if which not in Built.facts:
            try:
                Built.facts[which] = self.session(which)
            except AssertionError as error:
                Built.facts[which] = error
        if isinstance(Built.facts[which], AssertionError): raise AssertionError('the browser session ' + which + ' failed: ' + str(Built.facts[which])[:600])
        return Built.facts[which]

    def session(self, which):
        lang = 'en' if which == 'english' else 'vi'
        with Served(Built.cases[lang].ledger.state_root) as server:
            page = self.link(lang, server, 'P1')
            if which == 'phone': return drive(Built.temp.name, [{'nav': page}, {'eval': PHONE}], 390, 844)[0]
            if which == 'english': return {'main': drive(Built.temp.name, [{'nav': page}, {'eval': ENGLISH}], 1280, 900)[0]}
            if which == 'repair':
                steps = []
                for mode in ('err', 'hang', 'real'): steps += [{'nav': page}, {'eval': REPAIR.replace('@MODE@', mode)}]
                refused, hanging, real = drive(Built.temp.name, steps, 1280, 900)
                return {'main': refused, 'hang': hanging, 'real': real}
            task = next(t for p in tracking.overview(Built.cases['vi'].ledger.state_root)['projects'] for t in p['tasks'] if t['plan'] == 'P1')
            status, api = server.json('/api/task?plan=' + urllib.parse.quote(task['selector']) + '&project_id=' + task['project_id'])
            main, clicked, listing, lost = drive(Built.temp.name, [{'nav': page}, {'eval': DESKTOP}, {'eval': CLICK_ALL}, {'eval': OLD_LIST}, {'eval': LOST}], 1280, 900)
            main['api'] = {'status': status, 'parts': bool(api.get('parts')), 'parties': bool(api.get('parties')), 'needs': len(api.get('needs_user') or [])}
            main['click'], main['listing'], main['conn'] = clicked, listing, lost
            return main

    def story(self, which, key=None):
        found = self.facts(which)
        if which in ('english', 'repair'): found = found['main']
        self.assertTrue(found.get('story'), '#story is not on the page (or has no content, or the task column holds fewer than six tasks) after 25 s')
        if key: self.assertNotIn(key, found['errors'], 'the script of the page could not be measured: ' + str(found['errors'].get(key)))
        return found

    # ---- B01 ---------------------------------------------------------------------------------------------------------------------
    def test_desktop_order_and_groups(self):
        f = self.story('desktop', 'b01')
        self.assertTrue(all(f['ids']), 'blocks of #story missing: ' + str(f['ids']))
        self.assertTrue(f['order'], 'the blocks are not in the order head, turn, steps, who, talk, hidden, old')
        self.assertIn('Việc hai lần trượt', f['h1'])
        self.assertTrue(f['subline'], '#st-head has no .st-subline')
        self.assertEqual(f['steps'], ['approve', 'work', 'verdict', 'review', 'try'])
        self.assertTrue({'role', 'verdict', 'review'} <= set(f['who']), f['who'])
        self.assertGreaterEqual(f['rounds'], 2, 'one details.st-round per round')
        self.assertIn('tin trùng', f['hidden'], 'the count of hidden duplicates')
        self.assertEqual([g['group'] for g in f['groups']], ['need', 'ai', 'done'])
        self.assertEqual([g['h3'] for g in f['groups']], ['Cần bạn (2)', 'AI đang làm (3)', 'Xong gần đây'])
        by = {g['group']: {t['plan']: t for t in g['tasks']} for g in f['groups']}
        self.assertEqual({k: sorted(v) for k, v in by.items()}, {'need': ['P1', 'W1'], 'ai': ['F1', 'R1', 'T1'], 'done': ['D1']})
        subs = {'P1': r'chờ bạn từ \d\d:\d\d', 'W1': r'chờ bạn từ \d\d:\d\d', 'F1': r'chờ AI từ \d\d:\d\d', 'T1': r'chưa bắt đầu', 'R1': r'đang chạy máy kiểm', 'D1': r'xong lúc \d\d:\d\d'}
        for group in by.values():
            for name, task in group.items():
                self.assertRegex(task['sub'], subs[name], (name, task))
                self.assertTrue(task['name'], name)
                self.assertEqual(task['cur'] == 'true', name == 'P1', (name, task['cur']))
        self.assertIn('Việc kiểm trượt', by['ai']['F1']['name'])
        self.assertIn('Tìm việc', f['allLink'])

    # ---- B02 ---------------------------------------------------------------------------------------------------------------------
    def test_phone_drawer_and_counter(self):
        f = self.story('phone')
        self.assertEqual(f['found'], {'nav': True, 'shade': True, 'menu': True}, 'the task column, #st-shade and #st-menu must exist')
        self.assertTrue(f['closedHidden'], '#st-nav is not hidden at 390 px')
        self.assertTrue(f['menuVisible'], '#st-menu is not visible')
        found = re.search(r'Việc · (\d+) cần bạn', f['menuText'])
        self.assertTrue(found and int(found.group(1)) == 2, f['menuText'])
        self.assertEqual(f['opened'], {'nav': True, 'shade': True}, 'a click on the menu button opens #st-nav and #st-shade')
        self.assertFalse(f['openedHidden'], 'the opened drawer is not on screen')
        self.assertEqual(f['afterEscape'], {'nav': False, 'shade': False}, 'Escape closes the drawer')
        self.assertEqual(f['reopened'], {'nav': True, 'shade': True})
        self.assertEqual(f['afterShade'], {'nav': False, 'shade': False}, 'a click on the shade closes the drawer')

    # ---- B03 ---------------------------------------------------------------------------------------------------------------------
    def test_red_only_on_failures(self):
        whole = self.story('desktop', 'b03')
        f, known = whole['red'], whole['known']
        # (a) every visible red element is one of the known failures of the sample (revision 1 of P1 failed milestone M1 twice), found by its own data-key
        self.assertEqual(f['offenders'], [], 'a visible element is red (R>=120, G<=90, B<=90) and is not one failure of the sample (exactly one of: ' + str(sorted(known)) + ')')
        # (b) every known failure shown on the page is red, and says what failed
        for name, want in whole['knownWant'].items():
            seen = known[name]
            self.assertGreaterEqual(seen['n'], 1, 'the failure "' + name + '" of the sample is not on the page: ' + want['sel'])
            self.assertTrue(all(seen['red']), 'the failure "' + name + '" is on the page but not red: ' + str(seen))
            self.assertTrue(all(want['text'] in t for t in seen['text']), (name, seen['text']))
            if want.get('ctx'): self.assertTrue(all(want['ctx'] in t for t in seen['ctx']), (name, seen['ctx']))
        self.assertGreaterEqual(f['count'], 3, 'the sample holds a real failure: something must be red')
        # the failure of F1 is not on this page (the page shows P1): its button in the task column must not be red either (covered by the offenders above)
        self.assertIn('F1', [b for g in whole['groups'] for b in [t['plan'] for t in g['tasks']]])
        # (c) lost connection and held states are not red
        self.assertNotIn('lost', whole['conn']['errors'], str(whole['conn']['errors']))
        lost = whole['conn']['lost']
        self.assertTrue(lost['health'], 'after every /api/ request is refused the header never shows "MẤT KẾT NỐI" (.hstat.bad)')
        self.assertTrue(lost['connBad'], '#conn does not get the class "bad" after the connection is lost')
        self.assertGreaterEqual(lost['n'], 1)
        self.assertEqual(lost['red'], [], 'the lost-connection state is red')
        self.assertNotIn('hold', whole['conn']['errors'], str(whole['conn']['errors']))
        hold = whole['conn']['hold']
        self.assertEqual(hold['n'], hold['want'], 'a probe element of a held state is not visible: ' + str(hold))
        self.assertEqual(hold['red'], [], 'a held/blocked/stale state is red')
        self.assertTrue(f['turnFound'] and f['turnBlue'], 'the owner turn box is not blue')
        self.assertEqual(f['turnRed'], [], 'the owner turn box holds red')
        self.assertTrue(f['tryFound'] and f['tryBlue'], 'the step "Bạn thử" (now) is not blue: ' + f['tryClass'])
        self.assertEqual(f['tryRed'], [], 'the step "Bạn thử" holds red')
        self.assertNotIn('failed', f['tryClass'].split())

    # ---- B04 ---------------------------------------------------------------------------------------------------------------------
    def test_old_parts_kept_folded(self):
        f = self.story('desktop', 'b04')
        old, api = f['old'], f['api']
        self.assertTrue(old['found'] and old['tag'] == 'DETAILS', 'details#st-old is missing')
        self.assertIs(old['open'], False, '"Chi tiết cũ" must be closed by default')
        self.assertEqual(old['summary'], 'Chi tiết cũ')
        self.assertEqual(api['status'], 200)
        has = old['has']
        self.assertGreaterEqual(has['run'] if api['parts'] else has['tiles'], 1, 'the old summary tiles (or the runs block of a plan with runs) are not inside "Chi tiết cũ"')
        self.assertGreaterEqual(has['deep'], 1, 'the old "Xem sâu" is not inside "Chi tiết cũ"')
        self.assertGreaterEqual(has['deepScope'], 1)
        if api['parties']: self.assertGreaterEqual(has['parties'], 1, 'the old parties block is not inside "Chi tiết cũ"')
        if api['needs']: self.assertGreaterEqual(has['need'], 1, 'the old needs-you cards are not inside "Chi tiết cũ"')
        self.assertTrue(f['click'].get('found'), '#st-all ("Tất cả việc · Tìm việc") is missing')
        lst = f['listing']
        self.assertTrue(lst['q'], 'the old list (search box and rows) does not open from #st-all')
        self.assertGreaterEqual(lst['rows'], 6)
        self.assertTrue(lst['filters'] and lst['chips'] >= 1, 'the filters of the old list are missing')

    # ---- B05 ---------------------------------------------------------------------------------------------------------------------
    def test_earlier_failures_shown_not_hidden(self):
        f = self.story('desktop', 'b05')
        self.assertIn('trước đó trượt 2 lần', f['verdictStep'], 'the step "Máy kiểm" must say the earlier revision failed twice')
        first = [r for r in f['roundTags'] if 'Bản 1' in r['title'] and 'Lần 1' in r['title']]
        self.assertEqual(len(first), 1, f['roundTags'])
        self.assertTrue([t for t in first[0]['tags'] if 'trượt 2 lần' in t], 'the round of revision 1 is not tagged "trượt 2 lần": ' + str(first[0]))
        self.assertIn('repair', f, 'no "Xem sâu" repair row to read (the old part is missing)')
        self.assertTrue(f['repair']['settled'], 'the repair row of "Xem sâu" did not load in 40 s: ' + f['repair']['text'][:200])
        said = 'Chưa có lần kiểm nào không đạt'
        self.assertNotIn(said, f['repair']['text'])
        self.assertNotIn(said, f['oldText'])
        self.assertIn('mốc M1 trượt 2 lần', f['repair']['text'], 'the repair row of P1 must name the earlier failure (milestone M1 failed twice in the revision before): ' + f['repair']['text'][:300])

    # ---- B08 ---------------------------------------------------------------------------------------------------------------------
    def test_repair_claims_nothing_without_story(self):
        f = self.story('repair')
        more = self.facts('repair')
        said, earlier = 'Chưa có lần kiểm nào không đạt', 'Ở bản trước'
        for mode, x in (('real', more['real']), ('err', f), ('hang', more['hang'])):
            self.assertTrue(x.get('story'), '#story is not on the page (mode ' + mode + ')')
            self.assertTrue(x.get('button'), 'no task button D1 in the task column (mode ' + mode + ')')
            self.assertTrue(x.get('shown'), 'the page did not open task D1 (mode ' + mode + ')')
            self.assertTrue(x['repair']['found'] and x['repair']['settled'], 'the repair row of D1 did not draw (mode ' + mode + '): ' + x['repair']['text'][:200])
            if mode == 'real':   # control: with the story, D1 (never failed) says so, so this row does reach the sentence the other two modes must not print
                self.assertIn(said, x['repair']['text'], x['repair']['text'][:300])
                continue
            self.assertTrue(x['noStory']['turnHidden'] and x['noStory']['stepsHidden'] and x['noStory']['whoHidden'], 'the story of D1 is on the page, so the case is not in "no story" (' + mode + '): ' + str(x['noStory']))
            self.assertNotIn(said, x['repair']['text'], 'no story yet (' + mode + '): the row must not claim there was no failure')
            self.assertNotIn(earlier, x['repair']['text'], 'no story yet (' + mode + '): the row must not name an earlier failure')

    # ---- B06 ---------------------------------------------------------------------------------------------------------------------
    def test_result_line_or_raw_italic(self):
        f = self.story('desktop', 'b06')
        line = 'Đã soát xong phần đầu của trang.'
        shown = [x for x in f['vi'] if line in x['text']]
        self.assertTrue(shown, 'no .st-vi holds the result line: ' + str(f['vi']))
        self.assertTrue([x for x in shown if x['inWho'] and x['visible']], 'the result line is not visible in the table "Ai đã giao gì cho ai"')
        self.assertFalse([x for x in f['vi'] if 'Done editing' in x['text']], 'a reply with no line must not be shown as a result line')
        raw = [x for x in f['raw'] if 'Done editing the page' in x['text']]
        self.assertTrue(raw, 'no .st-raw holds the raw words of the reply with no line: ' + str(f['raw']))
        self.assertTrue([x for x in raw if x['inWho']], 'the raw words are not in the table "Ai đã giao gì cho ai"')
        self.assertEqual({x['italic'] for x in f['raw']}, {'italic'}, 'the raw words are not in italics')

    # ---- B07 ---------------------------------------------------------------------------------------------------------------------
    def test_english_page_has_no_vietnamese(self):
        f = self.story('english')
        self.assertGreater(f['length'], 400, 'the English page is nearly empty')
        self.assertEqual(spots(f['text']), [], 'Vietnamese words on the English page')


if __name__ == '__main__':
    unittest.main()
