"""TRANGE3 part 2: the script and styles of the task page's story (the work list in three groups, the turn box, the five steps, who gave what to
whom, the rounds, the phone drawer). They are joined to the page by tracking_web (`STORY_JS` after the work script, `STORY_CSS` last in the style).
The words of the ledger enter the page only through textContent. The old task page is kept whole, folded under "Chi tiết cũ"."""

STORY_CSS = r'''
:root{--blk:var(--wait);--pen:#1d4ed8;--pen-bg:#e6edff;--m-need:#1d4ed8;--fail:#a41212;--fail-bg:#fde4e4;--m-fail:#a41212}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--pen:#8fb0ff;--pen-bg:#1c2a4d;--m-need:#6f97ff;--fail:#ff8a8a;--fail-bg:#3b1f1f;--m-fail:#ff6b6b}}
:root[data-theme=dark]{--pen:#8fb0ff;--pen-bg:#1c2a4d;--m-need:#6f97ff;--fail:#ff8a8a;--fail-bg:#3b1f1f;--m-fail:#ff6b6b}
main#main.st-on[data-view],main#main.st-on[data-view][data-runs]{display:grid;grid-template-columns:260px minmax(0,1fr);gap:0;padding:0;align-items:start}
main#main.st-on[data-view=list] #detailpane,main#main.st-on[data-view=detail]:not(.st-all) #listpane{display:none}
main#main.st-on[data-view=list] #listpane{display:block;grid-column:2;grid-row:1}
main#main.st-on[data-view=detail] #detailpane{display:block;grid-column:2;grid-row:1}
main#main.st-on.st-all[data-view] #listpane{display:block;grid-column:1/-1}
main#main.st-on.st-all[data-view] #detailpane,main#main.st-on.st-all #st-nav,main#main.st-on.st-all #st-bar{display:none}
#st-back{display:none}main#main.st-on.st-all #st-back{display:block}
#st-back,#st-all{border:0;background:none;color:var(--run);text-decoration:underline;font:inherit;cursor:pointer;min-height:36px;padding:4px 8px;text-align:left}
#st-nav{grid-column:1;grid-row:1;position:sticky;top:0;align-self:start;max-height:100vh;overflow:auto;background:var(--band);border-right:1px solid var(--rule);padding:10px 8px;min-width:0}
#st-nav h2{font-size:15px;margin:4px 8px 10px}
#st-nav h3{font-size:12px;color:var(--ink2);margin:14px 8px 4px;font-weight:600}
#st-nav p.st-empty{margin:0 8px;font-size:13px;color:var(--ink2)}
.st-task{display:flex;gap:8px;align-items:center;width:100%;border:0;background:none;text-align:left;border-radius:6px;padding:6px 8px;min-height:40px;color:inherit;font:inherit;cursor:pointer}
.st-task:hover{background:var(--sel)}
.st-task[aria-current=true]{background:var(--ink);color:var(--paper)}
.st-task>span.st-text{flex:1;min-width:0;line-height:1.3}
.st-task.st-needs .st-name{font-weight:700}
.st-sub{display:block;font-size:12px;color:var(--ink2)}
.st-task[aria-current=true] .st-sub{color:inherit;opacity:.85}
.st-dot{width:9px;height:9px;border-radius:50%;flex:none;background:var(--pen)}
#st-nav button:focus-visible,#st-bar button:focus-visible,#story summary:focus-visible{outline:2px solid var(--focus);outline-offset:1px}
#st-bar{display:none}
#st-shade{display:none}
#story{max-width:820px;margin:0 auto}
#story [hidden]{display:none!important}
#st-head h1{font-size:21px;margin:0 0 2px}
.st-subline,.st-meta{color:var(--ink2);font-size:13px}
.st-turn{background:var(--sheet);border:1px solid var(--rule);border-left:6px solid var(--pen);border-radius:10px;padding:13px 18px;margin:12px 0}
.st-turn.ai{border-left-color:var(--run)}.st-turn.done{border-left-color:var(--ok)}
.st-turn>b{display:block;font-size:19px;color:var(--pen)}.st-turn.ai>b{color:var(--run)}.st-turn.done>b{color:var(--ok)}
.st-how{border-top:1px solid var(--rule);margin-top:8px;padding-top:6px;font-size:14px}
.st-how p,.st-how ol{margin:4px 0}.st-how ol{padding-left:22px}
.st-more{display:none;border:0;background:none;padding:0;color:var(--run);font-weight:600;min-height:32px;font:inherit}
#st-steps{display:flex;gap:4px;list-style:none;margin:0 0 16px;padding:0}
#st-steps li{flex:1;min-width:0;border-top:6px solid var(--rule);padding-top:5px;font-size:13px}
#st-steps li b{display:block;font-size:14px}
#st-steps li.done{border-color:var(--ok)}#st-steps li.now{border-color:var(--pen)}#st-steps li.now b{color:var(--pen)}#st-steps li.failed{border-color:var(--fail)}
#story em.st-bad{display:block;font-style:normal;color:var(--fail);font-size:12.5px;font-weight:600}
#story h2{font-size:16px;margin:16px 0 4px}
.st-who-list{background:var(--sheet);border:1px solid var(--rule);border-radius:10px;margin:6px 0 16px;padding:2px 12px}
.st-who-row{display:flex;gap:10px;justify-content:space-between;border-top:1px solid var(--rule);padding:7px 0;font-size:14.5px}
.st-who-row:first-child{border-top:0}.st-who-row time{white-space:nowrap}
details.st-round{background:var(--sheet);border:1px solid var(--rule);border-radius:10px;margin:8px 0}
#story summary{list-style:none}#story summary::-webkit-details-marker{display:none}
.st-row{display:flex;gap:6px 10px;align-items:center;flex-wrap:wrap;padding:11px 14px;min-height:46px;cursor:pointer}
.st-row::before,details.st-group>summary::before{content:"\25B8";color:var(--ink2);width:12px;flex:none}
details[open]>.st-row::before,details.st-group[open]>summary::before{content:"\25BE"}
.st-row strong{flex:1;min-width:190px}
.st-body{border-top:1px solid var(--rule);padding:4px 12px 10px;border-radius:0 0 10px 10px}
.st-line,details.st-group{border-top:1px solid var(--rule)}
.st-body>:first-child{border-top:0}
.st-line{display:grid;grid-template-columns:44px minmax(0,1fr);gap:8px;padding:8px 2px;font-size:14.5px}
#story time{color:var(--ink2);font-size:12.5px;padding-top:2px}
details.st-group>summary{display:grid;grid-template-columns:44px minmax(0,1fr);gap:8px;padding:8px 2px;cursor:pointer;position:relative;font-size:14.5px}
details.st-group>summary::before{position:absolute;left:38px;top:9px}
.st-inner{margin-left:52px;border-left:3px solid var(--rule);padding-left:10px}
.st-inner .st-line{font-size:13.5px;grid-template-columns:40px minmax(0,1fr)}
.st-w{font-weight:700}
.st-line>div,details.st-group>summary>div,.st-who-row>div{min-width:0;overflow-wrap:anywhere}
.st-turn,#st-head{overflow-wrap:anywhere}
#story b,#story em,#story strong,#story span,#story div,#story p{white-space:normal;overflow-wrap:anywhere}.st-say{white-space:pre-wrap!important}
.st-raw{display:block;color:var(--ink2);font-style:italic}
.st-say{display:block;white-space:pre-wrap;overflow-wrap:anywhere}
.st-vi{background:var(--ok-bg);border-left:3px solid var(--ok);padding:2px 8px;margin-top:3px}
.st-tag{display:inline-block;border-radius:6px;padding:0 8px;font-size:12px;font-weight:700;white-space:nowrap}
.st-tag.ok{background:var(--ok-bg);color:var(--ok)}.st-tag.bad{background:var(--fail-bg);color:var(--fail)}
.st-tag.wait{background:var(--run-bg);color:var(--run)}.st-tag.old{background:var(--idle-bg);color:var(--ink2)}
#st-hidden{color:var(--ink2);font-size:12.5px;margin:14px 2px}
details#st-old{margin:18px 0;border:1px dashed var(--rule);border-radius:10px}
#st-old>summary{cursor:pointer;font-weight:600;padding:10px 14px}
.st-old-body{padding:4px 12px 12px}
details#st-old:not([open])>.st-old-body{display:none}
@media(max-width:760px){
 main#main.st-on[data-view],main#main.st-on[data-view][data-runs]{display:block}
 #st-nav{position:fixed;top:0;bottom:0;left:0;width:min(300px,84vw);max-height:none;z-index:30;transform:translateX(-101%);visibility:hidden;transition:transform .15s,visibility .15s}
 #st-nav.open{transform:none;visibility:visible}
 #st-shade.open{display:block;position:fixed;inset:0;background:rgba(20,28,45,.4);z-index:29}
 #st-bar{display:block;position:sticky;top:0;z-index:5;background:var(--paper);padding:6px 12px}
 #st-bar button{border:1px solid var(--rule);background:var(--sheet);color:var(--ink);border-radius:6px;padding:4px 10px;min-height:40px;font:inherit}
 #story{padding:0 12px 24px}
 .st-turn{padding:10px 12px;margin:8px 0}
 #st-steps li{font-size:0}#st-steps li b{font-size:11px;line-height:1.25}#st-steps li em.st-bad{font-size:11px}
 .st-inner{margin-left:8px}
 .st-clip{display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
 .st-more{display:inline-block}
 .st-who-row{flex-direction:column;gap:0}
}
/* D6: red means a real failure only. Lost connection, held, stale, out-of-zone and unfinished runs are amber (--blk is now amber); a stale "needs you" is blue. */
.ms.failed{border-color:var(--fail);color:var(--fail)}.msitem.failed{border-left-color:var(--fail)}.seg.chk.fail,.milestone-bar .failed{background:var(--fail)}
.mk.fail,.msrow .mk.fail{color:var(--fail)}.tile4.v-failed{border-color:var(--fail)}.loop li.fail{border-left-color:var(--fail)}
.hstat,#dconn.bad,#conn.bad{color:var(--wait)}#conn.bad,.dstatus.err,.dstatus.stale,.stale-tpl{background:var(--wait-bg);color:var(--wait)}
.tl-st.bad,.tl-out,.act-diff .del{color:var(--wait)}table.mx td.bad{background:var(--wait-bg)}
.stale-need{background:var(--pen-bg);color:var(--pen)}
@media(prefers-reduced-motion:reduce){#st-nav{transition:none}}
'''

STORY_JS = r'''
/* TRANGE3: work list in three groups, task story, phone drawer. Ledger words go in only through textContent. */
var ST={data:null,key:'',at:0,tok:0,pend:'',es:'[]',navSig:'',full:false};
var stW={
 navTitle:'OneCrew · việc',navLabel:'Danh sách việc',gNeed:'Cần bạn ({0})',gAi:'AI đang làm ({0})',gDone:'Xong gần đây',
 none:'Chưa có việc nào ở nhóm này.',all:'Tất cả việc · Tìm việc',back:'← Việc đang theo dõi',menu:'☰ Việc · {0} cần bạn',
 sNeed:'chờ bạn từ {0}',sRun:'đang chạy máy kiểm',sWait:'chờ AI từ {0}',sTodo:'chưa bắt đầu',sDone:'xong lúc {0}',
 load:'Đang đọc diễn biến của việc…',fail:'Chưa đọc được diễn biến của việc này.',upd:'cập nhật {0}',
 tOwner:'Đến lượt bạn: {0}',tOwner0:'Đến lượt bạn',tAi:'Đến lượt AI: {0}',tAi0:'Đến lượt AI',tDone:'Đến lượt: không ai, việc đã xong',
 since:'Chờ bạn từ {0}.',test:'Cách thử:',more:'Xem đủ cách thử',viewOnly:'Trang này chỉ để xem: trả lời trong phiên AI.',
 sApprove:'Duyệt',sWork:'Làm',sVerdict:'Máy kiểm',sReview:'Soát độc lập',sTry:'Bạn thử',
 nRev:'bản {0}',nAsk:'chờ bạn duyệt bản {0}',nGiven:'{0} lần giao',nPass:'đạt',nRun:'đang chạy',nPrior:'trước đó trượt {0} lần',nFail:'trượt {0} lần',
 nNoMs:'không có mốc này',nWait:'đang chờ',nAccepted:'đã nghiệm thu',
 whoH:'Ai đã giao gì cho ai',replied:'đã trả lời',working:'đang làm',passed:'đạt',failed:'trượt',unsure:'chưa kết luận',notRun:'chưa chạy',
 cPass:'đạt {0} lần',cFail:'trượt {0} lần',cUnsure:'chưa kết luận {0} lần',
 talkH:'Diễn biến, mới nhất ở trên',legend:'Lead: phiên AI nhận việc. Vai: AI phụ mà Lead giao một phần. Phiên khác: phiên đã giao việc cho Lead. Soát độc lập: AI soát độc lập.',
 noTalk:'Sổ chưa ghi diễn biến nào của việc này.',rPlan:'Đề xuất bản {0}',rRound:'Lần {0} · Bản {1}',tFail:'trượt {0} lần',tOld:'bản {0} đã thay',tAsk:'chờ bạn duyệt',
 hContract:'Hợp đồng',hYou:'Bạn',hMachine:'Máy',ePlan:'Đề xuất bản {0}',eOk:'Duyệt bản {0}',eMach:'Máy ghi lại lời duyệt bản {0}',
 vRun:'Máy kiểm chạy {0} lần',rRun:'Soát độc lập chạy {0} lần',mile:'mốc {0}',follow:'Lead nhắn thêm {0} lần',reply:'trả lời {0} lần',
 role:'Vai {0}',hid:'Đã ẩn {0} tin trùng và thông báo lệnh chạy nền đã có lời trả.',cut:'Mỗi lời sổ chỉ giữ 2.000 ký tự đầu.',
 old:'Chi tiết cũ',eMile:'mốc {0} trượt {1} lần',earlier:'Ở bản trước đã có lần kiểm không đạt: {0}. Bản đang xem chưa có lần nào không đạt.'};
function stF(s){var a=arguments;return String(s).replace(/\{(\d)\}/g,function(m,i){return a[+i+1]==null?'':a[+i+1]}).replace(/\b1 (more )?(hand-over|time|message)s\b/g,'1 $1$2')}   // English singular for 1
function stKey(x){return String(x==null?'':x).replace(/[^\w.:-]/g,'_')}   // a key that is safe in a selector
function stEl(tag,cls,text){var n=document.createElement(tag);if(cls)n.className=cls;if(text!=null)n.textContent=text;return n}
function stAdd(p){for(var i=1;i<arguments.length;i++){var c=arguments[i];if(c!=null&&c!==false)p.appendChild(typeof c==='string'?document.createTextNode(c):c)}return p}
function stHm(t){var d=t?new Date(t):null;if(!d||isNaN(d))return '';var h=d.toLocaleTimeString('vi-VN',{hour:'2-digit',minute:'2-digit',hour12:false});
  return d.toDateString()===new Date().toDateString()?h:h+' '+d.toLocaleDateString('vi-VN',{day:'2-digit',month:'2-digit'})}
function stClock(t){var d=t?new Date(t):null;return d&&!isNaN(d)?d.toLocaleTimeString('vi-VN',{hour:'2-digit',minute:'2-digit',hour12:false}):''}
function stRange(a,b){var x=stClock(a),y=stClock(b);return x&&y&&x!==y?x+'–'+y:(x||y)}
function stShort(t){var s=String((t&&(t.short_name||t.headline||t.title))||''),p=s.split(':').map(function(x){return x.trim()}).filter(Boolean);
  if(p.length>1&&/^[A-Z0-9][A-Z0-9._-]*$/.test(p[0]))p=p.slice(1);var n=p[0]||String((t&&t.plan)||'');return n.length>80?n.slice(0,79)+'…':n}
function stParty(s){s=String(s==null?'':s);var m=/^(?:Vai|Role) (\d+)$/.exec(s);return m?stF(stW.role,m[1]):s}   // the ledger's own party words are shown as the API gives them
function stSub(sub,since){var h=stHm(since)||'--:--';return sub==='waiting_owner'?stF(stW.sNeed,h):sub==='running'?stW.sRun:sub==='waiting_ai'?stF(stW.sWait,h):sub==='todo'?stW.sTodo:sub==='done'?stF(stW.sDone,h):''}
function stCol(t){var g=groupOf(t),a=sit(t).activity||{},lu=(t.last_update||{}).at;
  if(g==='need')return {g:'need',sub:stSub('waiting_owner',((t.needs_user||[])[0]||{}).asked_at||lu)};
  if(g==='done')return {g:'done',sub:stSub('done',lu),at:lu};
  if(g==='todo')return {g:'ai',sub:stSub('todo')};
  return {g:'ai',sub:a.running?stSub('running'):stSub('waiting_ai',lu)}}
function stSelKey(){return selected&&!selected.job&&!selected.review?[selected.plan,selected.project||'',selected.so||''].join('|'):''}
function stTag(cls,text){return stEl('span','st-tag '+cls,text)}
/* ---- the list of tasks in three groups ---- */
function stDrawer(open){var n=$('#st-nav'),s=$('#st-shade'),m=$('#st-menu');if(!n)return;n.classList.toggle('open',open);s.classList.toggle('open',open);if(m)m.setAttribute('aria-expanded',String(open));
  if(open){var f=n.querySelector('.st-task[aria-current=true]')||n.querySelector('.st-task');if(f)f.focus({preventScroll:true});else n.focus()}}   // opening moves the focus into the task column
function stAll(on){$('#main').classList.toggle('st-all',on);if(on){stDrawer(false);window.scrollTo(0,0)}}
function stOk(){return typeof document!=='undefined'&&typeof document.createElement==='function'&&typeof document.getElementById==='function'}
function paintNav(){var nav=stOk()&&$('#st-nav');if(!nav)return;
  var G={need:[],ai:[],done:[]};tasks().forEach(function(t){var c=stCol(t);G[c.g].push({t:t,c:c})});
  G.done.sort(function(a,b){return (Date.parse(b.c.at)||0)-(Date.parse(a.c.at)||0)});G.done=G.done.slice(0,6);
  var sig=JSON.stringify([!!last,['need','ai','done'].map(function(g){return G[g].map(function(x){return [x.t.selector,x.t.project_id,soOf(x.t),stShort(x.t),x.c.sub]})}),selected?[selected.plan,selected.project,selected.so]:0,G.need.length]);
  var menu=$('#st-menu');if(menu)menu.textContent=stF(stW.menu,G.need.length);
  if(sig===ST.navSig)return;ST.navSig=sig;
  var a=document.activeElement,keep=a&&a.classList&&a.classList.contains('st-task')?[a.getAttribute('data-plan'),a.getAttribute('data-project')]:null,y=nav.scrollTop;
  nav.replaceChildren(stEl('h2',null,stW.navTitle));
  [['need',stF(stW.gNeed,G.need.length)],['ai',stF(stW.gAi,G.ai.length)],['done',stW.gDone]].forEach(function(p){
    var sec=stEl('section','st-group');sec.setAttribute('data-group',p[0]);sec.appendChild(stEl('h3',null,p[1]));
    if(!G[p[0]].length)sec.appendChild(stEl('p','st-empty',stW.none));
    G[p[0]].forEach(function(x){var b=stEl('button','st-task'+(p[0]==='need'?' st-needs':''));b.type='button';b.setAttribute('data-plan',x.t.plan||x.t.selector);b.setAttribute('data-selector',x.t.selector);b.setAttribute('data-project',x.t.project_id||'');
      if(soOf(x.t))b.setAttribute('data-ledger',soOf(x.t));b.title=fullName(x.t);
      var me={plan:x.t.selector,project:x.t.project_id,so:soOf(x.t)};b.setAttribute('aria-current',String(sameSel(selected,me)));
      var tx=stEl('span','st-text');stAdd(tx,stEl('span','st-name',stShort(x.t)),stEl('span','st-sub',x.c.sub));b.appendChild(tx);
      if(p[0]==='need')b.appendChild(stEl('span','st-dot'));sec.appendChild(b)});
    nav.appendChild(sec)});
  var all=stEl('button',null,stW.all);all.type='button';all.id='st-all';nav.appendChild(all);
  nav.scrollTop=y;
  if(keep){var again=Array.prototype.find.call(nav.querySelectorAll('.st-task'),function(b){return b.getAttribute('data-plan')===keep[0]&&b.getAttribute('data-project')===keep[1]});if(again)again.focus({preventScroll:true})}}
/* ---- the story of one task ---- */
function stLatest(d){var m=Date.parse(d.since)||0,at=function(s){var v=Date.parse(s)||0;if(v>m){m=v}};
  (d.rounds||[]).forEach(function(r){(r.entries||[]).forEach(function(e){at(e.at);at(e.end)})});return m?new Date(m).toISOString():null}
function stChecks(d,kind){var out=[];(d.rounds||[]).forEach(function(r){(r.entries||[]).forEach(function(e){if(e.kind===kind)out.push(e)})});
  out.sort(function(a,b){return (Date.parse(a.at)||0)-(Date.parse(b.at)||0)});return out}
function stFails(d,kind){return stChecks(d,kind).reduce(function(n,e){return n+(e.failures||0)},0)}
function stWords(parent,r,plain){if(!r||!r.text)return;if(plain){parent.appendChild(stEl('span','st-say',r.text));return}
  parent.appendChild(r.raw?stEl('span','st-raw',r.text):stEl('div','st-vi',r.text))}
function stHead(d,t){var h=$("#st-head"),h1=h.querySelector("h1"),sub=h.querySelector(".st-subline");
  var name=d?stShort(d):stShort(t),parts=[];if(d)parts.push(stSub(d.sub,d.since));
  var up=d?stHm(stLatest(d)):'';if(up)parts.push(stF(stW.upd,up));if(!d)parts.push(ST.err&&ST.err===stSelKey()?stW.fail:stW.load);
  if(!h1){h1=stEl("h1");h1.id="dtitle";h1.setAttribute("data-k","dtitle");h1.tabIndex=-1}h1.textContent=name;      // the task heading keeps its node (and the focus) when the story arrives
  if(!sub)sub=stEl("div","st-subline");sub.textContent=parts.filter(Boolean).join(" · ");if(h1.parentNode!==h||sub.parentNode!==h)h.replaceChildren(h1,sub)}
function stTurn(d){var box=$('#st-turn');box.replaceChildren();if(!d){box.hidden=true;return}box.hidden=false;
  var t=d.turn||{},w=t.who;box.className='st-turn '+(w==='owner'?'st-needs':w==='ai'?'ai':'done');
  stAdd(box,stEl('b',null,w==='owner'?(t.what?stF(stW.tOwner,t.what):stW.tOwner0):w==='ai'?(t.what?stF(stW.tAi,t.what):stW.tAi0):stW.tDone));
  if(w==='owner'&&t.since)box.appendChild(stEl('div',null,stF(stW.since,stHm(t.since))));
  if(w==='ai'){var s=stSub(d.sub,d.since);if(s)box.appendChild(stEl('div',null,s.charAt(0).toUpperCase()+s.slice(1)+'.'))}
  var how=stEl('div','st-how'),steps=t.how_to_test||[];
  if(steps.length){var box2=stEl('div',ST.full?'':'st-clip');box2.appendChild(stEl('p',null,stW.test+(steps.length===1?' '+steps[0]:'')));
    if(steps.length>1){var ol=stEl('ol');steps.forEach(function(s){ol.appendChild(stEl('li',null,s))});box2.appendChild(ol)}
    how.appendChild(box2);
    if(!ST.full){var more=stEl('button','st-more',stW.more);more.type='button';more.onclick=function(){ST.full=true;box2.classList.remove('st-clip');more.remove()};how.appendChild(more)}}
  how.appendChild(stEl('p',null,stW.viewOnly));box.appendChild(how)}
function stSteps(d){var ol=$('#st-steps');ol.replaceChildren();if(!d){ol.hidden=true;return}ol.hidden=false;
  var label={approve:stW.sApprove,work:stW.sWork,verdict:stW.sVerdict,review:stW.sReview,try:stW.sTry},mark={done:'✓',now:'●',failed:'✕',todo:'○'};
  (d.steps||[]).forEach(function(s){var li=stEl('li',s.state);li.setAttribute('data-key',s.key);
    var n=(/\d+/.exec(s.note||'')||[''])[0],note='',bad='';
    if(s.key==='approve')note=s.state==='now'?stF(stW.nAsk,n):stF(stW.nRev,n);
    else if(s.key==='work')note=n?stF(stW.nGiven,n):'';
    else if(s.key==='try')note=s.state==='now'?stW.nWait:s.state==='done'?stW.nAccepted:'';
    else{var f=stFails(d,s.key),seen=stChecks(d,s.key).length;
      if(s.state==='done'){note=seen?stW.nPass:stW.nNoMs;if(f)bad=stF(stW.nPrior,f)}
      else if(s.state==='failed'){if(f)bad=stF(stW.nFail,f)}
      else if(s.state==='now'){note=stW.nRun;if(f)bad=stF(stW.nPrior,f)}}
    li.appendChild(stEl('b',null,mark[s.state]+' '+label[s.key]));if(note)li.appendChild(document.createTextNode(note));
    if(bad)li.appendChild(stEl('em','st-bad',bad));ol.appendChild(li)})}
function stResultTag(r){return r==='pass'?['ok',stW.passed]:r==='fail'?['bad',stW.failed]:r==='inconclusive'?['wait',stW.unsure]:['old',stW.notRun]}
function stWho(d){var box=$('#st-who');box.replaceChildren();if(!d){box.hidden=true;return}box.hidden=false;
  var list=stEl('div','st-who-list');
  (d.who||[]).forEach(function(w){var row=stEl('div','st-who-row'),body=stEl('div');row.setAttribute('data-kind',w.kind);var when='';
    if(w.kind==='role'){var tg=w.replies?['ok',stW.replied]:['wait',stW.working];
      stAdd(body,stEl('span','st-w','Lead → '+stParty(w.to)),' · '+(w.label||'')+' ',stTag(tg[0],tg[1]));stWords(body,w.result);when=stRange(w.start,w.end)}
    else{var es=stChecks(d,w.kind),last=es.length?es[es.length-1].result:null,tg2=stResultTag(last),parts=[];
      if(w.failures)parts.push(stF(stW.cFail,w.failures));if(w.passes)parts.push(stF(stW.cPass,w.passes));if(w.inconclusive)parts.push(stF(stW.cUnsure,w.inconclusive));
      stAdd(body,stEl('span','st-w',w.kind==='verdict'?stW.sVerdict:stW.sReview),' · '+parts.join(', ')+' ',stTag(tg2[0],tg2[1]));
      when=es.length?stRange(es[0].at,es[es.length-1].at):''}
    row.append(body,stEl('time',null,when));list.appendChild(row)});
  box.replaceChildren(stEl('h2',null,stW.whoH),list)}
function stLine(at,who,tag,body){var d=stEl('div','st-line'),c=stEl('div');d.appendChild(stEl('time',null,stClock(at)));
  stAdd(c,stEl('span','st-w',who),' ');if(tag)c.appendChild(stTag(tag[0],tag[1]));if(body)c.appendChild(body);d.appendChild(c);return d}
function stEntry(r,e,i){
  if(e.kind==='proposal'){var b=stEl('span','st-say',e.text?'“'+e.text+'”':'');return stLine(e.at,stW.hContract+' · '+stF(stW.ePlan,e.revision),null,e.text?b:null)}
  if(e.kind==='approval'){var m=e.by==='machine',t=e.text?stEl('span','st-say','“'+e.text+'”'):null;return stLine(e.at,(m?stW.hMachine:stW.hYou)+' · '+(m?stF(stW.eMach,e.revision):stF(stW.eOk,e.revision)),null,t)}
  if(e.kind==='verdict'||e.kind==='review'){var word=e.kind==='verdict'?stW.sVerdict:stW.sReview,title=e.runs>1?stF(e.kind==='verdict'?stW.vRun:stW.rRun,e.runs):word,tg=stResultTag(e.result),meta=[];
    if(e.milestone)meta.push(stF(stW.mile,e.milestone));if(e.runs>1){if(e.passes)meta.push(stF(stW.cPass,e.passes));if(e.failures)meta.push(stF(stW.cFail,e.failures))}
    return stLine(e.at,title,tg,meta.length?stEl('div','st-meta',meta.join(' · ')):null)}
  if(e.kind==='delegation'){var g=stEl('details','st-group'),s=stEl('summary'),c=stEl('div'),tg3=e.replies?['ok',stW.replied]:['wait',stW.working];
    g.setAttribute('data-k','st-g:'+stKey(e.start)+':'+stKey(e.role));s.appendChild(stEl('time',null,stClock(e.start)));
    stAdd(c,stEl('span','st-w','Lead → '+stParty(e.role)),' · '+(e.label||'')+' ',stTag(tg3[0],tg3[1]));
    var meta2=[stRange(e.start,e.end)];if(e.followups)meta2.push(stF(stW.follow,e.followups));if(e.replies)meta2.push(stF(stW.reply,e.replies));
    c.appendChild(stEl('div','st-meta',meta2.filter(Boolean).join(' · ')));stWords(c,e.result);s.appendChild(c);g.appendChild(s);
    var inner=stEl('div','st-inner');(e.items||[]).forEach(function(x){var rep=x.kind==='reply',who=rep?stParty(e.role)+' → Lead':'Lead → '+stParty(e.role),bd=stEl('span');stWords(bd,x.text,!rep);inner.appendChild(stLine(x.at,who,null,bd))});
    g.appendChild(inner);return g}
  var bd2=stEl('span');stWords(bd2,e.text,e.side!=='role');
  return stLine(e.at,stParty(e.from)+' → '+stParty(e.to),null,bd2)}
function stTalk(d){var box=$('#st-talk'),open={};box.querySelectorAll('details[data-k]').forEach(function(x){open[x.getAttribute('data-k')]=x.open});box.replaceChildren();
  if(!d){box.hidden=true;return}box.hidden=false;stAdd(box,stEl('h2',null,stW.talkH),stEl('div','st-subline',stW.legend));
  if(!(d.rounds||[]).length)box.appendChild(stEl('p','st-meta',stW.noTalk));
  (d.rounds||[]).forEach(function(r){var det=stEl('details','st-round'),s=stEl('summary','st-row'),ats=(r.entries||[]).map(function(e){return e.at}).filter(Boolean).sort();
    det.setAttribute('data-key',r.key);det.setAttribute('data-k','st-r:'+stKey(r.key));
    s.appendChild(stEl('strong',null,r.kind==='approved'?stF(stW.rRound,r.number,r.revision):stF(stW.rPlan,r.revision)));
    s.appendChild(stEl('span','st-subline',stRange(ats[0],ats[ats.length-1])));
    if(r.failures)s.appendChild(stTag('bad',stF(stW.tFail,r.failures)));
    if((r.tags||[]).length>(r.failures?1:0))s.appendChild(stTag('old',stF(stW.tOld,r.revision)));
    if(r.kind==='proposed')s.appendChild(stTag('wait',stW.tAsk));
    det.appendChild(s);var body=stEl('div','st-body');(r.entries||[]).forEach(function(e,i){body.appendChild(stEntry(r,e,i))});det.appendChild(body);
    var k='st-r:'+stKey(r.key);det.open=Object.prototype.hasOwnProperty.call(open,k)?open[k]:!!r.open;box.appendChild(det)});
  box.querySelectorAll('details.st-group').forEach(function(g){var k=g.getAttribute('data-k');if(Object.prototype.hasOwnProperty.call(open,k))g.open=open[k]})}
function stFoot(d){var p=$('#st-hidden');p.textContent='';if(!d){p.hidden=true;return}p.hidden=false;p.textContent=(d.hidden?stF(stW.hid,d.hidden)+' ':'')+stW.cut}
function stPaint(){var box=$('#story');if(!box)return;var k=stSelKey(),d=ST.key===k?ST.data:null;
  if(!d&&ST.err===k){var oo=$('#st-old');if(oo)oo.open=true}   // no story (error or 404): open the old details so the page is not empty
  stHead(d,headOf(selected)||{});stTurn(d);stSteps(d);stWho(d);stTalk(d);stFoot(d)}
function stFold(){var det=$('#detail');if(!det||!stSelKey()||det.querySelector('#story'))return;var old=stEl('details'),body=stEl('div','st-old-body'),box=stEl('div'),st=det.querySelector('#dstatus');
  old.id='st-old';old.setAttribute('data-k','st-old');old.appendChild(stEl('summary',null,stW.old));
  if(st)st.remove();while(det.firstChild)body.appendChild(det.firstChild);old.appendChild(body);box.id='story';
  var o=body.querySelector('#dtitle');if(o){o.id='dtitle-old';o.removeAttribute('data-k')}
  [['div','st-head'],['div','st-turn'],['ol','st-steps'],['div','st-who'],['div','st-talk'],['p','st-hidden']].forEach(function(p){var n=stEl(p[0]);n.id=p[1];box.appendChild(n)});
  box.appendChild(old);if(st)det.appendChild(st);det.appendChild(box)}
function stEarlier(){var d=ST.key===stSelKey()?ST.data:null,e=d&&d.earlier_failures;if(!d)return null;   // null: no story yet (loading or failed), so the repair row claims nothing. Plain text, not HTML: its one caller, workEmpty(), escapes it (esc)
  return e&&e.length?stF(stW.earlier,e.map(function(x){return stF(stW.eMile,x.milestone,x.failures)}).join('; ')):''}
function stLoad(force){var k=stSelKey();if(!k||ST.pend===k)return;if(!force&&ST.key===k&&Date.now()-ST.at<3000)return;
  var sel=selected,tok=++ST.tok,ctl=new AbortController(),tm=setTimeout(function(){ctl.abort()},typeof DETAIL_TIMEOUT==='number'?DETAIL_TIMEOUT:45000);ST.pend=k;
  fetch('/api/story?plan='+encodeURIComponent(sel.plan)+(sel.project?'&project_id='+encodeURIComponent(sel.project):'')+soq(sel),{cache:'no-store',signal:ctl.signal})
  .then(function(r){return r.json().then(function(j){return [r.ok,j]})}).then(function(x){clearTimeout(tm);if(ST.pend===k)ST.pend='';if(stSelKey()!==k)return;
    if(!x[0]||!x[1]||x[1].error){if(ST.key!==k){ST.err=k;stPaint()}return}
    var same=ST.key===k,sig=JSON.stringify(x[1]),was=same?ST.es:'[]',es=JSON.stringify(x[1].earlier_failures||[]),changed=!same||sig!==ST.sig;
    if(!same)ST.full=false;ST.data=x[1];ST.key=k;ST.at=Date.now();ST.sig=sig;ST.err='';ST.es=es;
    if(changed)stPaint();
    if(es!==was||!same){var v=viewData();if(v){var s=snapshot();renderDetail(v);restore(s)}}})
  .catch(function(){clearTimeout(tm);if(ST.pend===k)ST.pend='';if(stSelKey()===k&&ST.key!==k){ST.err=k;stPaint()}})}
/* ---- joined to the page ---- */
var stHooked=typeof renderDetail==='function'&&typeof render==='function'&&typeof select==='function',stRenderDetail,stRender,stSelect;   // the node test harnesses load only a slice of the page script
if(stHooked){stRenderDetail=renderDetail;
renderDetail=function(d){stRenderDetail(d);if(!stOk()||!stSelKey())return;stFold();stPaint();stLoad()};
stRender=render;
render=function(force){stRender(force);paintNav()};
stSelect=select;
select=function(sel,opts){if(!stOk())return stSelect(sel,opts);var main=$("#main");
  if(main.classList.contains("st-all")){if(sel&&!selected&&!(opts&&Number.isFinite(opts.listY)))opts=Object.assign({},opts,{listY:window.scrollY});main.classList.remove("st-all")}
  var r=stSelect(sel,opts);paintNav();return r}}
if(stHooked&&typeof openDeep==='function'){var stOpenDeep=openDeep;openDeep=function(k){var o=stOk()&&$('#st-old');if(o)o.open=true;return stOpenDeep(k)}}      // a deep row sits in the folded old part: open that part first
(function(){if(!stOk()||!stHooked)return;var main=$('#main'),nav=stEl('nav'),bar=stEl('div'),menu=stEl('button',null,stF(stW.menu,0)),shade=stEl('div'),lp=$('#listpane'),back=stEl('button',null,stW.back);
  nav.id='st-nav';nav.setAttribute('aria-label',stW.navLabel);bar.id='st-bar';menu.id='st-menu';menu.type='button';menu.setAttribute('aria-expanded','false');menu.setAttribute('aria-controls','st-nav');nav.tabIndex=-1;bar.appendChild(menu);
  shade.id='st-shade';back.id='st-back';back.type='button';lp.insertBefore(back,lp.firstChild);
  main.insertBefore(shade,main.firstChild);main.insertBefore(nav,main.firstChild);main.insertBefore(bar,main.firstChild);main.classList.add('st-on');
  menu.addEventListener('click',function(){stDrawer(true)});shade.addEventListener('click',function(){stDrawer(false)});back.addEventListener('click',function(){stAll(false)});
  nav.addEventListener('click',function(e){var t=e.target,b=t&&t.closest?t.closest('button'):null;if(!b)return;
    if(b.id==='st-all'){stDrawer(false);if($('#main').getAttribute('data-view')==='list'){var q=$('#q');if(q){q.scrollIntoView({block:'center'});q.focus({preventScroll:true})}}else stAll(true);return}
    if(b.classList.contains('st-task')){stDrawer(false);select({plan:b.getAttribute('data-selector'),project:b.getAttribute('data-project')||'',so:b.getAttribute('data-ledger')||''})}});
  document.addEventListener('keydown',function(e){if(e.key==='Escape'&&nav.classList.contains('open')){e.preventDefault();e.stopImmediatePropagation();stDrawer(false);menu.focus()}},true);
  setInterval(function(){if(selected&&stSelKey()&&!document.hidden)stLoad()},5000);
  var qs0=new URLSearchParams(location.search);if(qs0.has('stage')||qs0.has('project'))stAll(true)})();
if(stHooked)paintNav();
'''
