"""The approval card lists the commands a plan runs; an AI session does not run them before the approval.

The command of each case is a committed script that appends its first word to a file outside the project, so "not run" is that file not being there."""
import hashlib
import json
import sys
import unittest

from tests.test_approval_box_session import add_line, call_line
from tests.test_approval_card import CALL, CardBase
from tests.v2_fixture import plan_json

SCRIPT = '''import pathlib, sys
with open(pathlib.Path(__file__).resolve().parent.parent / 'ran.txt', 'a') as f: f.write(sys.argv[1] + chr(10))
print('tool 9.9.1')
sys.exit(3 if sys.argv[1].startswith('red') else 0)
'''
NOT_RUN = 'chưa chạy'
HERE = {'id': 'P1', 'check': 'path_exists', 'args': {'path': 'a.txt'}, 'why': 'the file to work on is there'}


def argv(*words):
    return [sys.executable, 'check_tool.py', *words]


def command_ok(pid='P2', *words):
    return {'id': pid, 'check': 'command_ok', 'args': {'argv': argv(*(words or ('ok-first', 'second-word', '--level=7')))}, 'why': 'the tool runs'}


def sdk_version(pid='P3', *words):
    return {'id': pid, 'check': 'sdk_version', 'args': {'argv': argv(*(words or ('sdk-first', '--print-version'))), 'pattern': r'tool 9\.9'},
            'why': 'the tool is the expected one'}


def plan(*pres):
    return plan_json(preconditions=[HERE, *pres])


class Commands(CardBase):
    def setUp(s):
        super().setUp()
        (s.root / 'check_tool.py').write_text(SCRIPT, encoding='utf-8')
        s.git('add check_tool.py')
        s.git('commit -q -m tool')

    def runs(s):
        path = s.base / 'ran.txt'
        return path.read_text().split() if path.exists() else []

    def card_of(s, value, name='P1'):
        s.prop(value, name)
        return s.ctext(name)

    def listed(s, text, pre):
        """The one line of the card for this precondition: every word of its command, marked as not run."""
        words = pre['args']['argv']
        found = [x for x in s.rows(text) if NOT_RUN in x.casefold() and words[2] in x]
        s.eq(len(found), 1, f'no line of the card lists the command of {pre["id"]} as not run:\n{text}')
        line = found[0].replace('\\\\', '\\')
        for word in words: s.has(word, line)

    def whole(s, text):
        lines = s.rows(text)
        s.assertLessEqual(len(text), 2500)
        s.eq(lines[-1], 'card_sha: ' + hashlib.sha256(''.join(x + '\n' for x in lines[:-1]).encode()).hexdigest())

    def test_card_lists_a_command_and_does_not_run_it(s):
        pre = command_ok()
        text = s.card_of(plan(pre))
        s.eq(s.runs(), [], 'making the card ran the command')
        s.listed(text, pre)
        s.whole(text)
        s.assertTrue(s.rfiles())

    def test_card_lists_a_version_check_and_does_not_run_it(s):
        pre = sdk_version()
        text = s.card_of(plan(pre))
        s.eq(s.runs(), [], 'making the card ran the command')
        s.listed(text, pre)
        s.whole(text)

    def test_card_adds_one_line_for_each_command_and_keeps_the_others(s):
        plain = s.rows(s.card_of(plan(), 'P1'))
        pres = (command_ok(), sdk_version())
        text = s.card_of(plan(*pres), 'P2')
        lines = s.rows(text)
        s.eq(s.runs(), [])
        s.eq(len(plain), 8)
        s.assertFalse([x for x in plain if NOT_RUN in x.casefold()])
        s.eq(len(lines), 10, text)
        for pre in pres: s.listed(text, pre)
        s.eq([x for x in lines[1:-1] if NOT_RUN not in x.casefold()], plain[1:-1])
        s.whole(text)

    def test_card_is_made_for_a_command_that_would_fail(s):
        pre = command_ok('P2', 'red-first')
        text = s.card_of(plan(pre))
        s.eq(s.runs(), [])
        s.listed(text, pre)

    def test_card_names_the_folder_a_command_runs_in(s):
        (s.root / 'tools-dir').mkdir()
        elsewhere = command_ok('P2', 'there-first')
        elsewhere['args'].update(argv=[sys.executable, '../check_tool.py', 'there-first'], cwd='tools-dir')
        here = command_ok('P3', 'here-first')
        text = s.card_of(plan(elsewhere, here))
        s.eq(s.runs(), [])
        s.listed(text, elsewhere)
        s.listed(text, here)
        line = {w: next(x for x in s.rows(text) if w in x) for w in ('there-first', 'here-first')}
        s.has('tools-dir', line['there-first'])
        s.assertNotIn('tools-dir', line['here-first'])
        s.assertNotIn('thư mục', line['here-first'])
        s.whole(text)

    def test_card_holds_a_long_word_whole(s):
        pre = command_ok('P2', 'long-first', 'y' * 400, 'last-word')
        text = s.card_of(plan(pre))
        s.eq(s.runs(), [])
        s.listed(text, pre)
        s.whole(text)

    def test_command_that_does_not_fit_makes_no_card(s):
        s.prop(plan(command_ok('P2', *[f'w{i:02d}-' + 'z' * 100 for i in range(30)])))
        s.refuse()
        s.eq(s.rfiles(), [])
        s.eq(s.runs(), [])

    # ---- the approval itself still runs every command -----------------------------------------------------------------

    def box(s, pre):
        card = s.card_of(plan(pre))
        s.eq(s.runs(), [], 'making the card ran the command')
        s.turn()
        code, out, err = s.pre(card)
        s.eq((code, out), (0, ''), err)
        s.eq(s.runs(), [], 'showing the box ran the command')
        add_line(s.tr, call_line(s.clock, card))
        code, out, err = s.later(card)
        s.eq(code, 0, out + err)
        return out

    def test_box_approval_runs_the_command(s):
        out = s.box(command_ok())
        s.has('APPROVED by the plan box', out)
        s.eq(len(s.appr()), 1)
        s.assertIn('ok-first', s.runs())

    def test_box_approval_with_a_failing_command_records_nothing(s):
        out = s.box(command_ok('P2', 'red-first'))
        s.has('NOTHING was recorded', out)
        s.eq(s.appr(), [])
        s.assertIn('red-first', s.runs())

    def typed(s, pre):
        s.card_of(plan(pre))
        s.eq(s.runs(), [], 'making the card ran the command')
        s.turn()
        s.shell('Toi dong y ban nay')
        return s.oa()

    def test_typed_approval_runs_the_command(s):
        code, out, err = s.typed(command_ok())
        s.eq(code, 0, out + err)
        s.eq(len(s.appr()), 1)
        s.assertIn('ok-first', s.runs())

    def test_typed_approval_with_a_failing_command_records_nothing(s):
        code, out, err = s.typed(command_ok('P2', 'red-first'))
        s.eq(code, 2, out + err)
        s.eq(s.appr(), [])
        s.assertIn('red-first', s.runs())

    # ---- plan precheck ------------------------------------------------------------------------------------------------

    def precheck(s):
        code, out, err = s.cli('plan', 'precheck', 'P1')
        s.eq(code, 0, out + err)
        return out

    def recorded(s):
        return [p for k, p in s.evs() if k == 'precondition.recorded'][-1]

    def shown(s):
        """What `plan show` says about the last precondition run."""
        code, out, err = s.cli('plan', 'show', 'P1')
        s.eq(code, 0, out + err)

        def find(v):
            if isinstance(v, dict):
                if isinstance(v.get('step0'), dict): return v['step0']
                v = list(v.values())
            for x in v if isinstance(v, list) else ():
                got = find(x)
                if got is not None: return got

        return find(json.loads(out))['preconditions']

    def row(s, out, pid):
        found = [x.strip() for x in out.split('\n') if pid in x.replace(':', ' ').split()]
        s.assertTrue(found, f'precheck says nothing about {pid}:\n{out}')
        return found[0]

    def not_run(s, out, pres, gone=()):
        s.eq(s.runs(), [], 'precheck in an AI session ran the command')
        record = s.recorded()
        results = {r['id']: r for r in record['results']}
        s.eq(sorted(results), sorted(['P1', *[p['id'] for p in pres], *gone]))
        s.eq(record['ok'], False)
        s.eq(results['P1']['ok'], True)
        s.assertTrue(s.row(out, 'P1').startswith('GREEN'), out)
        for pre in pres:
            s.eq(results[pre['id']]['ok'], False)
            s.has(NOT_RUN, results[pre['id']]['detail'].casefold())
            s.has(NOT_RUN, s.row(out, pre['id']).casefold())
            s.assertFalse(s.row(out, pre['id']).startswith('GREEN'), out)
        s.eq(s.shown()['ok'], False)
        return results

    def test_precheck_in_an_ai_session_does_not_run_commands_or_record_success(s):
        pres = (command_ok(), sdk_version())
        s.prop(plan(*pres))
        s.not_run(s.precheck(), pres)

    def test_precheck_in_an_ai_session_still_runs_the_other_checks(s):
        missing = {'id': 'P4', 'check': 'path_exists', 'args': {'path': 'missing.txt'}, 'why': 'a file that is not there'}
        pre = command_ok()
        s.prop(plan(pre, missing))
        out = s.precheck()
        results = s.not_run(out, (pre,), ('P4',))
        s.eq(results['P4']['ok'], False)
        s.has('does not exist', results['P4']['detail'])
        s.assertTrue(s.row(out, 'P4').startswith('RED'), out)

    def test_precheck_in_the_owner_terminal_runs_every_command(s):
        pres = (command_ok(), sdk_version())
        s.prop(plan(*pres))
        s.not_run(s.precheck(), pres)
        s.ai = False
        out = s.precheck()
        s.eq(sorted(s.runs()), ['ok-first', 'sdk-first'])
        s.eq(s.recorded()['ok'], True)
        for pre in pres: s.assertTrue(s.row(out, pre['id']).startswith('GREEN'), out)
        s.eq(s.shown()['ok'], True)


if __name__ == '__main__':
    unittest.main()
