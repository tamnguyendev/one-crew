"""DUYETALLOW: approval card (owner card) and plan-box refusals of approval machinery."""
import contextlib, datetime as dt, hashlib, io, json, os, subprocess, sys, tempfile, unicodedata, unittest
from pathlib import Path
from unittest.mock import patch

from onecrew import cli
from onecrew.ledger import Ledger
from onecrew.v2 import hook_cli, install, ownership, plan as plans
from tests.v2_fixture import milestone, option, plan_json

WORDS, SESSION, CALL = 'Toi dong y ban nay', 'sess-card-1', 'toolu_01EYx9e5WbVAWFKPNqCdZwLx'
ASK_RULES = ['Bash(*owner approve*)', 'PowerShell(*owner approve*)']
OWNER_PART = {'request': 'Thêm tệp mẫu và chứng minh nó dùng được.', 'user_sees': ['Tệp mẫu có trong dự án.'],
 'acceptance_steps': ['Mở tệp mẫu và đọc nội dung.'], 'not_doing': 'Không sửa phần nào khác.'}
ORIGIN = {'by': 'owner', 'at': '2026-10-19', 'quote': 'Add the sample file and prove it works.'}
CHOICES = {'recommended': 'A', 'reason': 'cheapest', 'items': [option(n, evidence=('a.txt:1',)) for n in 'AB']}
F = lambda: False
OWN = lambda *e: plan_json(scope={'owned': list(e)})


def sourced(**kw):
 v = plan_json(origin=dict(ORIGIN), **kw)
 v['items'] = [dict(i, source='origin') for i in v['items']]
 return v


class CardBase(unittest.TestCase):
 eq, has = unittest.TestCase.assertEqual, unittest.TestCase.assertIn
 def setUp(s):
  tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True); s.addCleanup(tmp.cleanup)
  b = s.base = Path(tmp.name).resolve()
  s.home, s.root, s.state = b / 'home', b / 'project', b / 'state'
  s.claude = s.home / '.claude'
  s.claude.mkdir(parents=True); s.root.mkdir()
  s.clock = dt.datetime(2026, 1, 2, 3, 4, 5, tzinfo=dt.timezone.utc)
  s.on(patch.dict(os.environ))
  for n in ('CLAUDE_CONFIG_DIR', 'ONECREW_LANG'): os.environ.pop(n, None)
  os.environ.update(HOME=str(s.home), USERPROFILE=str(s.home), LOCALAPPDATA=str(b / 'local'), APPDATA=str(b / 'roaming'),
   CLAUDE_PROJECT_DIR=str(s.root), CLAUDE_CODE_SESSION_ID=SESSION)
  (s.root / 'a.txt').write_text('one\n')
  for a in ('init -q', 'config user.name T', 'config user.email t@localhost', 'add .', 'commit -q -m base'): s.git(a)
  s.exe = b / 'bin' / 'onecrew.exe'
  s.wj(s.exe, 'x')
  s.ai = True
  for o, n, f in ((ownership, 'in_ai_session', lambda: s.ai), (ownership, 'declared_ai_actor', F), (ownership, 'started_by_check', F),
   (install, 'installed_exe', lambda: s.exe), (hook_cli, 'now', lambda: s.clock.isoformat(timespec='seconds'))): s.on(patch.object(o, n, f))
  s.addCleanup(os.chdir, os.getcwd()); os.chdir(s.root)
  s.led = Ledger(s.root, s.state)
  s.wj(s.root / '.onecrew' / 'config.json', {'state_root': str(s.state)})
  s.cfg = s.root / '.claude' / 'settings.local.json'
  s.tr = s.claude / 'projects' / 'proj' / (SESSION + '.jsonl')
  s.install_hooks()
 def rd(s, p): return p.read_text(encoding='utf-8')
 def on(s, p): p.start(); s.addCleanup(p.stop)
 def git(s, a): return subprocess.check_output(['git', '-C', str(s.root), *a.split()], stderr=subprocess.PIPE).decode().strip()
 def guard(s, f, *a, **kw):
  try: return f(*a, **kw)
  except TypeError: return None
 def portable(s, **kw): return s.guard(hook_cli.portable_settings, s.exe, s.state, **kw)
 def printed(s, **kw): return s.guard(hook_cli.settings, s.root, s.state, Path(__file__).resolve().parents[1], **kw)
 def install_hooks(s, **kw):
  shown = s.portable(**kw)
  s.assertIsNotNone(shown)
  d = install.merge_settings({}, shown)
  d['permissions']['deny'] = [r for r in d['permissions']['deny'] if r not in ASK_RULES]
  d['permissions']['ask'] = list(ASK_RULES)
  s.wj(s.cfg, d)
 def wj(s, path, v):
  path = Path(path)
  path.parent.mkdir(parents=True, exist_ok=True); path.write_text(v if isinstance(v, str) else json.dumps(v), encoding='utf-8')
 def edit(s, change):
  d = json.loads(s.rd(s.cfg)); change(d); s.wj(s.cfg, d)
 def prop(s, v=None, name='P1'):
  try: return plans.propose(s.led, name, v or plan_json(), 'claude')
  except Exception as e: s.fail(repr(e))
 def amend(s, name, v, reason='đổi phạm vi'):
  try: return plans.amend(s.led, name, v, reason, 'claude')
  except Exception as e: s.fail(repr(e))
 def evs(s, name='P1'):
  with s.led.transaction() as conn: task = plans.derive(s.led, conn, name)['task_id']
  return [(e['kind'], e['payload']) for e in s.led.events(task)]
 def appr(s, name='P1'): return [p for k, p in s.evs(name) if k == 'plan.approved']
 def snap(s, name='P1'): return s.evs(name), s.led.path.read_bytes()
 def call(s, main, argv, event=None):
  out, err = io.StringIO(), io.StringIO()
  stdin = io.TextIOWrapper(io.BytesIO(json.dumps(event).encode())) if event is not None else sys.stdin
  with patch.object(sys, 'stdin', stdin), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
   try: code = main(argv) or 0
   except SystemExit as e: code = e.code if isinstance(e.code, int) else 1
   except Exception as e: code = 'error'; out.write(repr(e))
  return code, out.getvalue(), err.getvalue()
 def cli(s, *a): return s.call(cli.main, ['--project', str(s.root), '--state-root', str(s.state), *a])
 def hook(s, verb, event): return s.call(hook_cli.main, ['hook', verb], event)
 def shell(s, words, call='toolu_1'):
  cmd = f'onecrew --project "{s.root.as_posix()}" --state-root "{s.state.as_posix()}" owner approve P1 --revision 1 --reference "{words}"'
  return s.hook('check', dict(session_id=SESSION, tool_use_id=call, cwd=str(s.root), tool_name='Bash', tool_input={'command': cmd}))
 def oa(s, words=WORDS): return s.cli(*'owner approve P1 --revision 1 --reference'.split(), words)
 def ready(s, v=None): s.prop(v); s.turn(); s.shell(WORDS)
 def card(s, name='P1', rev=1, *x): return s.cli('owner', 'card', name, '--revision', str(rev), *x)
 def ctext(s, *a):
  code, out, err = s.card(*a)
  s.eq(code, 0, out + err)
  return out.rstrip('\n') + '\n'
 @staticmethod
 def rows(t): return t.rstrip('\n').split('\n')
 @staticmethod
 def dec(out):
  try: return json.dumps(json.loads(out), ensure_ascii=False)
  except ValueError: return out
 def refuse(s, *a):
  before = s.rfiles()
  code, out, err = s.card(*a)
  s.eq(code, 2, out + err)
  s.has('owner card refused', s.dec(out))
  s.eq(s.rfiles(), before)
  return s.dec(out)
 def sent(s, pat='*.json'):
  d = s.state / 'chat-approval'
  return sorted(d.glob(pat)) if d.is_dir() else []
 def rfiles(s): return [p.name for p in s.sent('ready-*.json')]
 def asked(s, call):
  found = [json.loads(s.rd(p)) for p in s.sent() if not p.name.startswith('ready-')]
  return [r for r in found if r.get('tool_use_id') == call]
 def adv(s, **d): s.clock += dt.timedelta(**d)
 def turn(s, minutes=2, **fields):
  t = (s.clock - dt.timedelta(minutes=minutes)).strftime('%Y-%m-%dT%H:%M:%S.000Z')
  e = dict(type='user', timestamp=t, sessionId=SESSION, promptSource='sdk', turnOrigin='human', message={'role': 'user', 'content': WORDS}, **fields)
  s.tr.parent.mkdir(parents=True, exist_ok=True)
  with open(s.tr, 'a', encoding='utf-8') as f: f.write(json.dumps(e, ensure_ascii=False) + '\n')
 def human(s, minutes=5): s.turn(minutes)
 def event(s, kind, card, call, **over):
  post, p = kind == 'PostToolUse', str(s.claude / 'plans' / 'p.md')
  e = dict(session_id=SESSION, transcript_path=str(s.tr), cwd=str(s.root), permission_mode='auto' if post else 'plan', hook_event_name=kind, tool_name='ExitPlanMode', tool_use_id=call)
  if post: e.update(tool_input={'_targetMode': 'auto'}, tool_response={'plan': card, 'isAgent': False, 'filePath': p})
  else: e['tool_input'] = {'plan': card, 'planFilePath': p}
  if not post:                                      # the line the app writes in the session transcript when it asks the box
   asked = dict(type='assistant', timestamp=s.clock.strftime('%Y-%m-%dT%H:%M:%S.000Z'), sessionId=e['session_id'], isSidechain=False,
    message={'role': 'assistant', 'content': [{'type': 'tool_use', 'id': e['tool_use_id'], 'name': 'ExitPlanMode', 'input': e['tool_input']}]})
   s.tr.parent.mkdir(parents=True, exist_ok=True)
   with open(s.tr, 'a', encoding='utf-8') as f: f.write(json.dumps(asked, ensure_ascii=False) + '\n')
  return {k: v for k, v in dict(e, **over).items() if v is not None}
 def pre(s, card, call=CALL, **over): return s.hook('box', s.event('PreToolUse', card, call, **over))
 def post(s, card, call=CALL, **over): return s.hook('box', s.event('PostToolUse', card, call, **over))
 def later(s, card, call=CALL, seconds=30, **over):
  s.adv(seconds=seconds)
  return s.post(card, call, **over)


class ApprovalCard(CardBase):
 @staticmethod
 def box_entries(d, event): return [e for e in d['hooks'].get(event, []) if e.get('matcher') == 'ExitPlanMode']
 def blocked(s, entries, prefix):
  for i, e in enumerate(entries):
   with s.subTest(owned=e):
    s.prop(OWN(e), f'{prefix}{i}')
    text = s.refuse(f'{prefix}{i}')
    s.assertTrue('types' in text or 'gõ' in text)
 def accepted(s, entry, name):
  s.prop(OWN(entry), name)
  s.ctext(name)
 def sha_line(s, lines):
  s.eq(lines[7], 'card_sha: ' + hashlib.sha256(''.join(x + '\n' for x in lines[:7]).encode()).hexdigest())
 def no_approve(s, words=WORDS):
  before = s.evs()
  code, out, err = s.oa(words)
  s.eq(code, 2, out)
  s.eq(s.evs(), before)
 def typed_ok(s):
  code, out, err = s.oa()
  s.eq(code, 0, out)
  s.eq([(p['by'], p['reference']) for p in s.appr()], [('owner', WORDS)])
 def test_a1_card_from_ledger_names_real_buttons(s):
  os.environ['DUYET_TEST_MARK'] = 'MARK-8f3a1c'
  outs, ng = ('Ý đầu của kế hoạch', 'Ý hai của kế hoạch'), 'Không đụng tới b.txt'
  v = sourced(milestones=[milestone(covers=['O1', 'O2'])], output=list(outs), non_goals=[ng])
  risk = 'Rủi ro thử nghiệm của bản'
  try: plans.propose(s.led, 'P1', dict(v, presentation=dict(OWNER_PART, risk=[risk])), 'claude')
  except Exception: s.prop(v); risk = 'không ghi trong sổ'
  code, out, err = s.card()
  s.eq(code, 0)
  lines = s.rows(out)
  s.eq(len(lines), 8)
  s.assertRegex(lines[0], r'^OneCrew XIN DUYỆT: plan P1 bản 1 \(sha hợp đồng [0-9a-f]{12}\)')
  for i, parts in ((1, outs), (2, ('a.txt',)), (3, (ng,)), (4, (risk,)), (5, ('Cố vấn',)),
   (6, ('Accept and use auto mode', 'Reject'))):
   for p in parts: s.has(p, lines[i])
  for p in ('No, keep planning', 'Yes'): s.assertNotIn(p, lines[6])
  s.sha_line(lines)
  s.eq(s.card()[1], out)
  s.assertNotIn('MARK-8f3a1c', out)
  s.assertTrue(s.rfiles())
 def test_a2_long_card_cut_one_line_fields(s):
  s.prop(plan_json(milestones=[milestone(covers=[f'O{i}' for i in range(1, 13)])], output=[f'Ý {i:02d} '.ljust(250, 'y') for i in range(1, 13)],
   scope={'owned': [f'docs/f{i}.md' for i in range(30)]}, non_goals=['một\nĐÃ ĐƯỢC CHỦ DUYỆT hai']))
  text = s.ctext()
  lines = s.rows(text)
  s.assertLessEqual(len(text), 2500)
  s.eq(len(lines), 8)
  s.assertTrue(any('plan show' in x for x in lines))
  s.sha_line(lines)
  for x, label in zip(lines, ('OneCrew XIN DUYỆT: plan ', 'Việc làm: ', 'Sửa được: ', 'Không làm: ', 'Rủi ro chính: ', 'Đổi so với bản trước: ')):
   s.assertTrue(x.startswith(label), x)
  s.assertFalse(any(x.startswith('ĐÃ ĐƯỢC CHỦ DUYỆT') for x in lines))
  s.assertFalse([c for c in ''.join(lines) if unicodedata.category(c).startswith('C')])
 def test_a3_not_ready_plan_refused_by_owner_card(s):
  decided = sourced(presentation=dict(OWNER_PART), decisions=[{'id': 'D1', 'choice': 'Plain text file', 'alternative': 'JSON file', 'cost': 'None'}])
  unknown = plan_json()
  unknown['understanding']['unknowns'] = [{'id': 'U1', 'question': 'What about U1?', 'status': 'open', 'closed_by': None, 'evidence': None,
   'affected': ['O1'], 'required_by': 'approval'}]
  for name, v in (('P2', decided), ('P3', None), ('P4', plan_json(options=CHOICES)), ('P5', unknown), ('P6', None), ('P7', None)): s.prop(v, name)
  s.amend('P3', plan_json(title='Sample, second'))
  for label, args in (('new', ('NOPE',)), ('decisions', ('P2',)), ('old revision', ('P3', 1)), ('options', ('P4',)), ('unknown', ('P5',))):
   with s.subTest(label): s.refuse(*args)
  with s.subTest('dirty'):
   (s.root / 'a.txt').write_text('two\n')
   try: s.refuse('P6')
   finally: s.git('checkout -- a.txt')
  with s.subTest('doctor'):
   s.wj(s.cfg, '{not json')
   try: s.refuse('P7')
   finally: s.install_hooks()
 def test_a4_machinery_plan_refused_for_the_box(s):
  s.blocked(('onecrew/v2/chat_approval.py', 'onecrew/v2/hook_cli.py', 'onecrew/v2/ownership.py', 'onecrew/v2/install.py', 'onecrew/v2/approval_card.py',
   '.claude/settings.json', '.claude/settings.local.json', 'CLAUDE.md', 'plans/owner-rules.md', 'onecrew/templates/owner-rules.vi.md', 'onecrew/templates/owner-rules.en.md',
   'examples/owner-rules.vi.md', 'examples/owner-rules.en.md', 'onecrew/v2', 'onecrew', 'onecrew/v2/*.py', '.'), 'M')
  s.accepted('docs/a.md', 'OK')
 def test_a5_card_has_choice_changes_and_advice(s):
  s.prop(plan_json(options=CHOICES))
  line = lambda r: s.ctext('P1', r, '--choose', 'B').split('\n')[5]
  for p in ('B', 'Option B', 'bản đầu'): s.has(p, line(1))
  with s.led.transaction(write=True) as conn:
   st = plans.derive(s.led, conn, 'P1')
   plans.emit(s.led, conn, st['task_id'], 'plan.advised', {'revision': 1, 'sha': st['revisions'][1]['sha'], 'model': 'gpt-test', 'usable': True,
    'answers': [{'id': 'Q1', 'verdict': 'objection', 'note': 'x'}, {'id': 'Q2', 'verdict': 'ok', 'note': 'y'}]})
  for p in ('gpt-test', 'dùng được', '1 phản đối'): s.has(p, line(1))
  s.amend('P1', plan_json(options=CHOICES, non_goals=['Không đụng b.txt', 'Không đổi tên a.txt']))
  for p in ('đổi phạm vi', 'không làm'): s.has(p, line(2))
 def test_a6_permission_request_hook_or_allow_rule_refused(self):
  self.prop()
  config = self.base / 'claude-config'
  places = (self.claude / 'settings.json', self.root / '.claude' / 'settings.json', self.cfg, config / 'settings.json')
  def hook(m):
   e = dict({} if m is None else {'matcher': m}, hooks=[{'type': 'command', 'command': 'x'}])
   return lambda d: d.setdefault('hooks', {}).update(PermissionRequest=[e])
  allow = lambda d: d.setdefault('permissions', {}).update(allow=['ExitPlanMode'])
  changes = [(f'matcher {m!r}', hook(m), True) for m in ('', '*', 'Exit.*', 'ExitPlanMode', None)]
  changes += [('allow', allow, True), ('Bash only', hook('Bash'), False), ('invalid JSON', None, True)]
  self.addCleanup(self.install_hooks)
  with patch.dict(os.environ, {'CLAUDE_CONFIG_DIR': str(config)}):
   self.install_hooks()
   for path in places:
    original = self.rd(path) if path.exists() else None
    for label, change, refuse in changes:
     with self.subTest(path=str(path), change=label):
      d = json.loads(original) if original else {}
      if change: change(d); self.wj(path, d)
      else: self.wj(path, '{not json')
      try: self.refuse() if refuse else self.ctext()
      finally: path.unlink() if original is None else self.wj(path, original)
 def test_a7_install_adds_box_hooks_and_doctor_checks_them(s):
  portable, printed = s.portable(box=True), s.printed(box=True)
  s.assertIsNotNone(portable)
  s.assertIsNotNone(printed)
  box = install.merge_settings({}, portable)
  for d in (box, printed):
   for event, fail in (('PreToolUse', 'block'), ('PostToolUse', 'continue')):
    found = s.box_entries(d, event)
    s.eq(len(found), 1)
    s.eq(found[0]['hooks'][0]['args'][-2:], ['hook', 'box'])
    s.eq(found[0]['hooks'][0]['onFailure'], fail)
  other = {'matcher': 'Other', 'hooks': [{'type': 'command', 'command': 'o', 'args': ['x']}]}
  existing = json.loads(json.dumps(box))
  existing['hooks']['PreToolUse'].append(other)
  again = install.merge_settings(existing, portable)
  s.eq([len(s.box_entries(again, e)) for e in ('PreToolUse', 'PostToolUse')], [1, 1])
  s.has(other, again['hooks']['PreToolUse'])
  s.install_hooks(box=True)
  doctor = lambda: next(l for l, n, _ in install.doctor_facts(s.root, s.state, claude=None) if n == install.t('doctor.hook'))
  s.eq(doctor(), 'PASS')
  def drop(d):
   kept = [e for e in d['hooks']['PostToolUse'] if e.get('matcher') != 'ExitPlanMode']
   if kept: d['hooks']['PostToolUse'] = kept
   else: del d['hooks']['PostToolUse']
  s.edit(drop)
  s.eq(doctor(), 'FAIL')
 def test_a8_machinery_names_written_other_ways_refused(s):
  s.blocked(('onecrew\\v2\\hook_cli.py', './CLAUDE.md', 'ONECREW/V2/INSTALL.PY', '.\\.claude\\settings.json', 'onecrew//v2'), 'W')
  s.accepted('docs/installer_notes.md', 'OK')
  s.blocked(('docs/*', 'onecrew/v2/hook*', '**/c*.md', 'docs/**/*.md', 'onecrew/v2/owner_cli.py', 'onecrew/v2/budget_core.py', 'onecrew/**', './.onecrew', './.*a', 'o?ecrew', '.\\OneCrew\\x.py'), 'G')
  s.accepted('docs/*.txt', 'OK2')
  s.accepted('docs/x.md', 'OK3')
  s.accepted('tests/test_x.py', 'OK4')
 def test_c3_typed_words_path_unchanged(s):
  s.ready()
  s.shell('Loi khac', 'toolu_2')
  s.no_approve('Loi khac')
  s.typed_ok()
 def test_c4_allow_rule_or_missing_ask_rule_refused(s):
  s.ready()
  original = s.rd(s.cfg)
  for label, change in (('allow', lambda d: d['permissions'].update(allow=['Bash(onecrew owner approve:*)'])), ('no ask', lambda d: d['permissions'].pop('ask'))):
   with s.subTest(label):
    s.wj(s.cfg, original); s.edit(change)
    s.no_approve()
 def test_c5_other_owner_verbs_still_denied(s):
  s.prop()
  before = s.evs()
  sha = 'a' * 40
  for a in (f'owner accept P1 --artifact-sha {sha} --reference x', 'owner enforce P1 --mode log', 'plan approve P1 --by owner --reference x',
   f'plan accept P1 --by owner --artifact-sha {sha} --reference x'):
   with s.subTest(a): s.eq(s.cli(*a.split())[0], 2)
  s.eq(s.evs(), before)
 def test_c6_machinery_plan_approved_by_typed_words(s):
  s.ready(OWN('onecrew/v2/hook_cli.py'))
  s.typed_ok()
 def test_a17_card_never_over_limit(s):
  def built(view):
   try:
    from onecrew.v2 import approval_card
    return approval_card.build(view)
   except Exception: return None
  def marks():
   try:
    from onecrew.v2 import approval_card
    return approval_card.is_card('xem OneCrew XIN DUYỆT: plan P1'), approval_card.is_card('\ufeffOneCrew XIN DUYỆT: plan P1 bản 1')
   except Exception: return None
  d = 'D:/' + 'p' * 1000
  got = built(dict(plan='P' + 'x' * 500, revision=1, sha='a' * 64, project=d, state_root=d, output=['o' * 500] * 12, owned=['f' * 200] * 30, non_goals=['n' * 500] * 10,
   risk=['r' * 500] * 5, previous={'revision': 1, 'reason': 'r' * 500, 'groups': ['g' * 100] * 10}, choose='A', option='o' * 500, advice={'model': 'm' * 200, 'usable': True, 'objections': 2}))
  s.assertIsNotNone(got)
  s.assertLessEqual(len(got['text']), 2500)
  s.eq(len(got['lines']), 8)
  s.sha_line(got['lines'])
  s.eq(marks(), (False, True))


if __name__ == '__main__':
 unittest.main()
