"""TRANGDAU47: the light read of the task head (`/api/task?part=head`) has a time limit and leads to the reading path that retries and offers
"Thử lại". The shipped page script runs under Node with a stubbed DOM, a test clock and reads that answer only when the test says so."""
import json
import subprocess
import unittest

from tests import dev31_page_js as page_js

SETUP = r'''
var TIMERS=[],CALLS=[],ANSWER={},LIST=[],HEADS=[],NOW=1000,LOST=false;Date.now=function(){return NOW};
setTimeout=function(f,ms){TIMERS.push({f:f,ms:ms});return TIMERS.length};clearTimeout=function(i){if(i)TIMERS[i-1]=null};
fetch=function(u,o){u=String(u);var head=u.indexOf('part=head')>=0;if(u.indexOf('/api/task?')>=0)CALLS.push(head?'head':'full');if(head)HEADS.push(o.signal||{});
  var list=u.indexOf('/api/overview')>=0;
  return new Promise(function(ok,no){if(list&&LOST)return no(new Error('lost'));var a=list?{generated_at:'2026-12-25T00:00:00Z',source:{status:'ok'},projects:[{path:'repo',tasks:LIST}],untracked:{},list:null,server:{}}:ANSWER[head?'head':'full'];
    if(o&&o.signal)o.signal.addEventListener('abort',function(){no(new Error('abort'))});
    if(a)ok({ok:true,status:200,json:function(){return Promise.resolve(a)},text:function(){return Promise.resolve(JSON.stringify(a))}})})};
var els={},el=function(){return {hidden:false,innerHTML:'',value:'',options:[],style:{},className:'',textContent:'',scrollTop:0,setAttribute:function(){},
  getAttribute:function(){return null},querySelector:function(){return null},add:function(){},focus:function(){}}};
$=function(k){return els[k]||(els[k]=el())};document.body=el();document.activeElement=null;
var SEL={plan:'plan-ns:P1',project:'p1',so:''};
var ROW={selector:'plan-ns:P1',plan:'P1',project_id:'p1',project:'repo',title:'P1: sample',status:{kind:'waiting',label:'x'},needs_user:[]};
function tick(){return new Promise(function(r){setImmediate(r)})}
async function expire(){var due=TIMERS.map(function(t,i){return [t,i]}).filter(function(x){return x[0]&&x[0].ms===DETAIL_TIMEOUT});
  due.forEach(function(x){TIMERS[x[1]]=null;x[0].f()});await tick();await tick()}
function open(){renderDetail=function(){};render=function(){};select(SEL,{silent:true})}
async function refresh(){fetchList();for(var i=0;i<6;i++)await tick()}                  // one poll of the list, as the page itself does it
async function flap(){LOST=true;await refresh();LOST=false;await refresh()}          // the connection drops, then answers again
function seen(){return {open:HEADS.filter(function(s){return !s.aborted}).length,calls:CALLS,pane:$('#detail').innerHTML,limits:TIMERS.filter(function(t){return t&&t.ms===DETAIL_TIMEOUT}).length}}
'''


@unittest.skipUnless(page_js.node(), 'Node needed to run the page script')
class HeadRead(unittest.TestCase):
    def run_page(self, scenario):
        page = page_js.PAGE
        body = page[page.index('<script>') + 8:page.rindex('</script>')].replace('@@INTERVAL@@', '2000').replace('(function(){', '', 1)
        body = body[:body.rindex('})();')]
        code = page_js.STUB + body + SETUP + '(async function(){' + scenario + 'console.log(JSON.stringify(seen()))})();'
        out = subprocess.run([page_js.node(), '-'], input=code, text=True, encoding='utf8', capture_output=True, timeout=90)
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        self.assertTrue(out.stdout.strip(), out.stderr[-2000:])
        return json.loads(out.stdout.strip().splitlines()[-1])

    def test_a_head_read_that_never_answers_gives_way_to_the_full_read(self):
        got = self.run_page('open();NOW=5000;await expire();')
        self.assertEqual(got['calls'], ['head', 'full'])
        self.assertIn('data-state="loading"', got['pane'])
        self.assertIn('data-live-at="5000"', got['pane'])                 # the line counts from the new read

    def test_a_head_answered_with_an_error_gives_way_to_the_full_read(self):
        got = self.run_page("ANSWER.head={error:'x'};open();NOW=5000;for(var i=0;i<4;i++)await tick();")
        self.assertEqual(got['calls'], ['head', 'full'])
        self.assertIn('data-live-at="5000"', got['pane'])

    def test_going_to_another_task_and_back_leaves_one_head_read_open(self):
        got = self.run_page("open();var A=SEL;SEL={plan:'plan-ns:P2',project:'p1',so:''};select(SEL,{silent:true});select(A,{silent:true});await tick();")
        self.assertEqual((got['calls'], got['open']), (['head', 'head', 'head'], 1))

    def test_closing_the_task_cancels_its_head_read_and_opening_it_again_reads_anew(self):
        got = self.run_page("open();document.querySelector=function(){return null};window.scrollTo=function(){};select(null,{silent:true});select(SEL,{silent:true});await tick();")
        self.assertEqual((got['calls'], got['open']), (['head', 'head'], 1))

    def test_after_the_tries_the_page_says_so_and_offers_a_retry(self):
        got = self.run_page("open();await expire();for(var i=0;i<4;i++){await expire();await refresh()}")
        self.assertEqual(got['calls'], ['head', 'full', 'full', 'full'])
        self.assertIn('data-state="error"', got['pane'])
        self.assertIn('id="dretry"', got['pane'])

    def test_an_answered_head_leaves_no_timer_and_starts_no_full_read(self):
        got = self.run_page('ANSWER.head=Object.assign({},ROW);open();await tick();await tick();await tick();')
        self.assertEqual((got['calls'], got['limits']), (['head'], 0))

    def test_a_row_of_the_list_stays_and_no_full_read_starts(self):
        got = self.run_page("last={projects:[{tasks:[ROW]}]};open();await expire();")
        self.assertEqual(got['calls'], ['head'])

    def test_a_row_of_the_list_asks_the_head_again_a_bounded_number_of_times(self):
        got = self.run_page("LIST=[ROW];last={projects:[{tasks:[ROW]}]};open();for(var i=0;i<5;i++){await expire();await refresh()}")
        self.assertEqual(got['calls'], ['head', 'head', 'head'])

    def test_a_head_answered_on_the_second_try_is_not_asked_again(self):
        got = self.run_page("LIST=[ROW];last={projects:[{tasks:[ROW]}]};open();await expire();ANSWER.head=Object.assign({},ROW);for(var i=0;i<4;i++)await refresh();")
        self.assertEqual(got['calls'], ['head', 'head'])

    def test_a_poll_waits_for_the_head_read_in_flight(self):
        got = self.run_page("ANSWER.head=Object.assign({},ROW);open();await tick();await tick();await tick();delete ANSWER.head;for(var i=0;i<3;i++)await refresh();")
        self.assertEqual((got['calls'], got['limits']), (['head', 'head'], 1))

    def test_the_limit_of_a_task_left_behind_does_nothing(self):
        got = self.run_page("open();SEL={plan:'plan-ns:P2',project:'p1',so:''};ANSWER.head={selector:'plan-ns:P2',project_id:'p1',status:{},needs_user:[]};"
                            "select(SEL,{silent:true});await tick();await tick();await tick();await expire();")
        self.assertEqual(got['calls'], ['head', 'head'])

    def test_a_connection_that_keeps_dropping_still_ends_with_the_retry_button(self):
        got = self.run_page('open();await expire();for(var i=0;i<12;i++){await expire();await flap()}')
        self.assertIn('id="dretry"', got['pane'])
        self.assertEqual(got['calls'].count('full'), 4, got['calls'])     # 1 try before the one new series, 3 in it (at most 2 + 3)

    def test_one_reconnection_after_the_stop_starts_a_new_series_and_a_click_allows_another(self):
        stop = 'for(var i=0;i<4;i++){await expire();await refresh()}'
        got = self.run_page('open();await expire();' + stop + 'await flap();' + stop + 'await flap();')
        self.assertEqual(got['calls'].count('full'), 6, got['calls'])
        got = self.run_page('open();await expire();' + stop + 'await flap();' + stop + 'select(SEL,{silent:true});await tick();'
                            + 'await expire();' + stop + 'await flap();')
        self.assertGreater(got['calls'].count('full'), 9, got['calls'])


# The rows of "Xem sâu" as a browser holds them: a redraw makes new closed elements, and every change of `open`, the one a redraw puts back too,
# fires `toggle` a moment later. The page draws and restores with its own code.
CAPTURE = r'''
var HANDLERS={};document.addEventListener=function(n,f){(HANDLERS[n]=HANDLERS[n]||[]).push(f)};
'''
ROWS = r'''
var DEEP={};
function row(k){var shown=false,o={classList:{contains:function(c){return c==='deep-d'}},getAttribute:function(a){return a==='data-k'?k:null}};
  Object.defineProperty(o,'open',{get:function(){return shown},set:function(v){v=!!v;if(v===shown)return;shown=v;
    setImmediate(function(){if(DEEP[k]===o)HANDLERS.toggle.forEach(function(f){f({target:o})})})}});return o}
function blank(){DEEP={'deep-scope':row('deep-scope'),'deep-loop':row('deep-loop')}}
function keyed(q){var m=/details\[data-k="(deep-[a-z]+)"\]/.exec(q);return m?DEEP[m[1]]:null}
var anyOne=document.querySelector;document.querySelector=function(q){var k=keyed(q);if(k)return k;var o=anyOne(q);o.focus=function(){};return o};
document.querySelectorAll=function(q){return q.indexOf('#detail details[data-k]')===0?Object.keys(DEEP).map(function(k){return DEEP[k]}):[]};
window.scrollTo=function(){};
async function ticks(){for(var i=0;i<12;i++)await tick()}
async function start(){LIST=[ROW];last={projects:[{tasks:[ROW]}]};ANSWER.head=Object.assign({},ROW);var draw=renderDetail;renderDetail=function(d){draw(d);blank()};
  render=function(){};select(SEL,{silent:true});await ticks()}
async function open_(k){DEEP[k||'deep-scope'].open=true;await ticks()}
async function close_(k){DEEP[k||'deep-scope'].open=false;await ticks()}
async function lapse(n){for(var i=0;i<n;i++){await expire();await ticks();await refresh();await ticks()}}
async function retry(){HANDLERS.click.forEach(function(f){f({target:{id:'dretry',closest:function(){return null}}})});await ticks()}
function full(){return CALLS.filter(function(c){return c==='full'}).length}
var SEEN=[];function note(){SEEN.push([full(),detailTimeouts,$('#detail').innerHTML.indexOf('id="dretry"')>=0,DEEP['deep-scope'].open])}
'''


@unittest.skipUnless(page_js.node(), 'Node needed to run the page script')
class DeepRow(unittest.TestCase):
    def run_page(self, scenario):
        page = page_js.PAGE
        body = page[page.index('<script>') + 8:page.rindex('</script>')].replace('@@INTERVAL@@', '2000').replace('(function(){', '', 1)
        body = body[:body.rindex('})();')]
        code = page_js.STUB + CAPTURE + body + SETUP + ROWS + '(async function(){await start();' + scenario + 'console.log(JSON.stringify(SEEN))})();'
        out = subprocess.run([page_js.node(), '-'], input=code, text=True, encoding='utf8', capture_output=True, timeout=90)
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        self.assertTrue(out.stdout.strip(), out.stderr[-2000:])
        return json.loads(out.stdout.strip().splitlines()[-1])

    def test_a_row_opened_on_a_hung_read_stops_after_the_tries_and_keeps_the_button(self):
        got = self.run_page('await open_();await lapse(3);note();await lapse(5);note();')
        self.assertEqual(got, [[3, 3, True, True], [3, 3, True, True]])

    def test_a_redraw_starts_no_read(self):
        got = self.run_page('await open_();await expire();await ticks();note();')
        self.assertEqual(got, [[1, 1, False, True]])                            # the next try waits for the next poll of the list

    def test_a_quick_error_is_asked_again_once_a_poll_not_at_once(self):
        got = self.run_page("ANSWER.full={error:'x'};await open_();await ticks();note();await refresh();await ticks();note();")
        self.assertEqual([x[0] for x in got], [1, 2])

    def test_quick_errors_between_hung_reads_still_stop(self):
        got = self.run_page("await open_();await expire();await ticks();ANSWER.full={error:'x'};await refresh();await ticks();"
                            "delete ANSWER.full;await refresh();await ticks();await lapse(2);note();await lapse(3);note();")
        self.assertEqual(got, [[4, 3, True, True], [4, 3, True, True]])          # three hung reads and the one quick error

    def test_the_button_starts_a_new_series_that_stops_again(self):
        got = self.run_page('await open_();await lapse(4);await retry();note();await lapse(6);note();')
        self.assertEqual((got[0][:2], got[1]), ([4, 0], [6, 3, True, True]))

    def test_opening_the_row_again_or_another_row_reads_anew(self):
        got = self.run_page("await open_();await lapse(4);await close_();note();await open_();note();await lapse(6);note();await open_('deep-loop');note();")
        self.assertEqual([x[:2] for x in got], [[3, 3], [4, 0], [6, 3], [7, 0]])

    def test_two_rows_open_share_one_read(self):
        got = self.run_page("await open_();await open_('deep-loop');note();await lapse(5);note();")
        self.assertEqual([x[:2] for x in got], [[1, 0], [3, 3]])

    def test_an_answer_ends_the_series(self):
        got = self.run_page('await open_();await lapse(1);await expire();await ticks();ANSWER.full=Object.assign({},ROW);await refresh();await ticks();note();')
        self.assertEqual(got[0][:3], [3, 0, False])                          # two hung reads, then the answered one

    def test_another_task_and_back_reads_only_when_a_row_is_opened(self):
        got = self.run_page("await open_();await lapse(4);var A=SEL;SEL={plan:'plan-ns:P2',project:'p1',so:''};select(SEL,{silent:true});select(A,{silent:true});"
                            "await ticks();note();await lapse(2);note();blank();await open_();note();")
        self.assertEqual([x[:2] for x in got], [[3, 0], [3, 0], [4, 0]])

    def test_closing_the_task_and_opening_it_again_starts_fresh(self):
        got = self.run_page('await open_();await lapse(4);select(null);select(SEL,{silent:true});await ticks();note();blank();await open_();note();')
        self.assertEqual([x[:2] for x in got], [[3, 0], [4, 0]])


if __name__ == '__main__':
    unittest.main()
