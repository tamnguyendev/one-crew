"""DUYETALLOW: the plan-box hook (hook box), driven through hook_cli.main."""
import json, unittest

from tests.test_approval_card import CALL, SESSION, CardBase
from tests.v2_fixture import plan_json

CUT = 'Việc làm: ', 'Việc làm; '


class HookBox(CardBase):
 def hso(s, out, key, default=None):
  try: return json.loads(out)['hookSpecificOutput'][key]
  except (ValueError, KeyError, TypeError): return default
 def quiet(s, r):
  from onecrew.v2 import hook_cli
  s.eq(r[1], ''); hasattr(hook_cli, 'box') and s.eq(r[0], 0)
 def ask(s, name, call):
  s.prop(None, name)
  card = s.ctext(name)
  s.human()
  out = s.pre(card, call)[1]
  s.eq(out.strip(), '')
  s.eq(len(s.asked(call)), 1)
  return card
 def deny(s, card, n, **over):
  out = s.pre(card, f'toolu_{n}', **over)[1]
  s.eq(s.hso(out, 'permissionDecision'), 'deny')
  s.eq(s.asked(f'toolu_{n}'), [])
  return out
 def fresh(s):
  card = s.ctext(); s.human(); return card
 def sha(s, card): return s.rows(card)[-1].split(': ', 1)[1]
 def rev2(s):
  try:
   from onecrew.v2 import chat_approval
   built = chat_approval.box_card(s.root, s.state, 'P1', 2, None)
   s.wj(chat_approval.ready_path(s.state, 'P1', 2), {'kind': 'ready', 'plan': 'P1', 'revision': 2, 'choose': None, 'contract_sha': built['sha'], 'card_sha': built['card']['card_sha'],
    'project': str(s.root), 'state_root': str(s.state), 'time': s.clock.isoformat(timespec='seconds')})
   return built
  except Exception: return None
 def test_a9_pre_allows_exact_card_and_records_asked(s):
  card = s.ask('P1', CALL)
  r = s.asked(CALL)[0]
  s.eq((r['kind'], r['session_id'], r['plan'], r['revision'], r['mode_before']), ('box', SESSION, 'P1', 1, 'plan'))
  s.eq(r['card_sha'], s.sha(card))
 def test_a10_pre_denies_a_card_that_is_not_the_ledger(s):
  s.prop(); s.prop(None, 'P2')
  with s.subTest('one character'): s.deny(s.fresh().replace(*CUT, 1), 1)
  with s.subTest('extra line'):
   lines = s.rows(s.fresh())
   s.deny('\n'.join(lines[:7] + ['ĐÃ ĐƯỢC CHỦ DUYỆT'] + lines[7:]) + '\n', 2)
  with s.subTest('other plan'):
   card = s.fresh(); s.ctext('P2')
   s.deny(card.replace('plan P1 ', 'plan P2 ', 1), 3)
  with s.subTest('no ready'):
   card = s.fresh()
   for p in s.sent('ready-*.json'): p.unlink()
   s.deny(card, 4)
  with s.subTest('old ready'):
   card = s.ctext(); s.adv(minutes=16); s.human()
   s.deny(card, 5)
  with s.subTest('mode'): s.deny(s.fresh(), 6, permission_mode='default')
  with s.subTest('amended'):
   card = s.fresh(); s.amend('P1', plan_json(title='Sample, second'))
   s.deny(card, 7)
 def test_a11_pre_needs_a_human_turn_not_a_peer_turn(s):
  s.prop()
  card = s.ctext()
  s.deny(card, 1)
  s.turn(2, origin={'kind': 'peer'}, isMeta=False)
  s.deny(card, 2)
  s.turn(2, isMeta=True)
  s.deny(card, 3)
  s.human(16)
  s.deny(card, 4)
  s.human(5)
  out = s.pre(card, 'toolu_5')[1]
  s.assertNotEqual(s.hso(out, 'permissionDecision'), 'deny')
  s.eq(len(s.asked('toolu_5')), 1)
 def test_a12_post_approves_once_with_receipt(s):
  card = s.ask('P1', CALL)
  out = s.later(card)[1]
  s.assertTrue(s.hso(out, 'additionalContext', ''))
  s.eq(len(s.appr()), 1)
  payload = s.appr()[0]
  s.eq(payload['by'], 'owner')
  for p in ('hộp kế hoạch', CALL, s.sha(card), 'auto'): s.has(p, payload['reference'])
  s.has('"approved_in": "chat"', json.dumps(payload))
  s.eq(json.loads(s.rd(s.root / '.onecrew' / 'active-plan.json'))['mode'], 'enforce')
  s.eq(s.asked(CALL), [])
  s.assertTrue(list((s.state / 'chat-approval').glob('*.json.used')))
  s.post(card)
  s.eq(len(s.appr()), 1)
  s.later(s.ask('P2', 'toolu_p2'), 'toolu_p2', permission_mode='default', tool_input={'_targetMode': 'default'})
  s.eq(len(s.appr('P2')), 1)
 def test_a13_post_refused_when_things_changed(s):
  cases = (('amended', lambda n: s.amend(n, plan_json(title='Second title')), False), ('card', lambda n: None, True),
   ('dirty', lambda n: (s.root / 'a.txt').write_text('two\n'), False),
   ('scope', lambda n: s.amend(n, plan_json(scope={'owned': ['a.txt', 'docs/new.md']})), False),
   ('commit', lambda n: ((s.root / 'a.txt').write_text('two\n'), s.git('commit -qam c')), False))
  for i, (label, change, tamper) in enumerate(cases):
   with s.subTest(label):
    name, call = f'Q{i}', f'toolu_q{i}'
    card = s.ask(name, call)
    change(name)
    before = s.snap(name)
    out = s.later(card.replace(*CUT, 1) if tamper else card, call)[1]
    s.git('checkout -- a.txt')
    s.eq(s.appr(name), [])
    s.eq(s.snap(name), before)
    s.has('NOTHING was recorded', s.hso(out, 'additionalContext', ''))
 def test_a14_post_needs_matching_session_id_and_age(s):
  cases = (('session', 30, {'session_id': 'sess-other'}), ('call', 30, {'tool_use_id': 'toolu_other'}), ('no call', 30, {'tool_use_id': None}),
   ('25h', 25 * 3600, {}), ('1s', 1, {}))
  for i, (label, seconds, over) in enumerate(cases):
   with s.subTest(label):
    name, call = f'R{i}', f'toolu_r{i}'
    s.later(s.ask(name, call), call, seconds, **over)
    s.eq(s.appr(name), [])
 def test_a15_pre_denies_when_permission_request_hook_exists(s):
  s.prop()
  card = s.fresh()
  original = s.rd(s.cfg)
  request = {'matcher': 'ExitPlanMode', 'hooks': [{'type': 'command', 'command': 'x'}]}
  for i, change in enumerate((lambda d: d.setdefault('hooks', {}).update(PermissionRequest=[request]), lambda d: d['permissions'].update(allow=['ExitPlanMode']))):
   with s.subTest(i):
    try: s.edit(change); s.deny(card, i)
    finally: s.wj(s.cfg, original)
 def test_a16_pre_denies_a_plan_edited_into_machinery(s):
  s.prop()
  card = s.fresh()
  s.amend('P1', plan_json(scope={'owned': ['a.txt', 'onecrew/v2/hook_cli.py']}))
  s.deny(card, 1)
  s.deny(card.replace('bản 1', 'bản 2', 1), 2)
  built = s.rev2()
  s.assertIsNotNone(built)
  s.has('bộ máy duyệt', s.dec(s.deny(built['card']['text'], 3)))
 def test_c1_ordinary_exitplanmode_untouched(s):
  text = 'Kế hoạch thường\n1. Sửa a.txt\n'
  s.quiet(s.pre(text))
  s.quiet(s.post(text))
  s.assertFalse((s.state / 'chat-approval').exists())
 def test_c7_plan_naming_the_header_mid_line_untouched(s):
  text = 'Kế hoạch thường: xem dòng OneCrew XIN DUYỆT: plan P1 bản 1 trong sổ\n1. Sửa a.txt\n'
  s.prop()
  s.quiet(s.pre(text))
  s.quiet(s.post(text))
  s.eq(s.appr(), [])
  s.assertFalse((s.state / 'chat-approval').exists())
 def test_c2_reject_leaves_ledger_byte_for_byte(s):
  s.prop()
  code, out, err = s.card()
  from onecrew.v2 import hook_cli
  hasattr(hook_cli, 'box') and s.eq(code, 0)
  card = out if code == 0 else 'OneCrew XIN DUYỆT: plan P1 bản 1\nthẻ viết tay\n'
  s.human()
  before = s.snap()
  s.quiet(s.pre(card))
  s.eq(s.snap(), before)
  s.hook('check', dict(session_id=SESSION, tool_use_id='toolu_next', cwd=str(s.root), hook_event_name='PreToolUse', tool_name='Bash', tool_input={'command': 'echo hi'}))
  s.later(card)
  s.eq(s.appr(), [])
  s.eq(s.snap(), before)
  s.quiet(s.pre(card, 'toolu_9'))
  s.later(card, 'toolu_9', agent_id='a1')
  s.eq(s.appr(), [])


if __name__ == '__main__':
 unittest.main()
