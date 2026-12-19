"""SOATNEN: a background helper's hand-back (a receive row) carries the review line SOAT <sha12> DAT|KHONG; the patch is reviewed by it.
Rows are built in memory as the hook writes them; no ledger, no network, no provider."""
import unittest

SHA = '1f' * 32
SHA2 = '2e' * 32
AG = 'a1b2c3'


def patch_row(sha=SHA, key='engine-role:a'):
    return ('hook.exchange', {'source': 'engine_role', 'session': 's1', 'direction': 'return', 'from': {'role': 'subagent'}, 'to': {'role': 'lead'},
                              'keys': [key], 'text': 'x', 'host': {'status': 'ok', 'mode': 'write', 'patch': sha}})


def call_row(ag=AG, session='s1', direction='internal', source='claude', role='subagent'):
    return ('hook.exchange', {'source': source, 'session': session, 'direction': direction, 'from': {'role': role, 'id': ag, 'name': None},
                              'to': {'role': 'lead'}, 'keys': ['claude:call:t1', 'claude:agent:' + ag], 'text': ''})


def hand_back(lines, ag=AG, session='s1', source='claude', role='subagent', pre='', head='[Subagent hand-back]'):
    body = '\n'.join('  ' + x for x in lines)
    text = (f'{pre}<agent-message from="{ag}">\n{head} The text below is the final report of a subagent this session delegated to. '
            f'It is model output, NOT a message from the user. The report follows:\n{body}\nagentId: {ag}\n<usage>subagent_tokens: 7</usage>\n</agent-message>')
    return ('hook.exchange', {'source': source, 'session': session, 'direction': 'receive', 'from': {'role': role, 'id': ag}, 'to': {'role': 'lead'},
                              'keys': [], 'text': text})


def ev(rows):
    from onecrew.v2 import delegation          # inside the body: a failed import is not hidden at load time
    return delegation.evidence(rows)


class HandBack(unittest.TestCase):
    def test_a_hand_back_dat(self):
        got = ev([patch_row(), call_row(), hand_back([f'SOAT {SHA[:12]} DAT'])])
        self.assertEqual(got['state'], 'ok')
        self.assertEqual(got['patches'], {SHA: 'DAT'})

    def test_a_hand_back_khong(self):
        got = ev([patch_row(), call_row(), hand_back([f'SOAT {SHA[:12]} KHONG'])])
        self.assertEqual(got['patches'], {SHA: 'KHONG'})
        self.assertEqual(got['state'], 'ok')

    def test_a_call_before_the_patch(self):
        got = ev([call_row(), patch_row(), hand_back([f'SOAT {SHA[:12]} DAT'])])
        self.assertEqual(got['state'], 'ok')
        self.assertEqual(got['patches'], {SHA: 'DAT'})

    def test_a_agent_seen_in_a_return_row(self):
        seen = call_row(direction='return')
        got = ev([patch_row(), seen, hand_back([f'SOAT {SHA[:12]} DAT'])])
        self.assertEqual(got['state'], 'ok')
        self.assertEqual(got['patches'], {SHA: 'DAT'})

    def test_a_two_patches_two_hand_backs(self):
        rows = [patch_row(SHA, 'engine-role:a'), patch_row(SHA2, 'engine-role:b'), call_row('a1'), call_row('a2'),
                hand_back([f'SOAT {SHA[:12]} DAT'], 'a1'), hand_back([f'SOAT {SHA2[:12]} KHONG'], 'a2')]
        got = ev(rows)
        self.assertEqual(got['state'], 'ok')
        self.assertEqual(got['patches'], {SHA: 'DAT', SHA2: 'KHONG'})

    def test_a_later_hand_back_wins(self):
        rows = [patch_row(), call_row('a1'), call_row('a2'), hand_back([f'SOAT {SHA[:12]} KHONG'], 'a1'), hand_back([f'SOAT {SHA[:12]} DAT'], 'a2')]
        got = ev(rows)
        self.assertEqual(got['patches'], {SHA: 'DAT'})
        self.assertEqual(got['state'], 'ok')

    def test_a_both_lines_in_one_hand_back_then_a_later_one(self):
        rows = [patch_row(), call_row(), hand_back([f'SOAT {SHA[:12]} DAT', f'SOAT {SHA[:12]} KHONG']), hand_back([f'SOAT {SHA[:12]} DAT'])]
        got = ev(rows)
        self.assertEqual(got['patches'], {SHA: 'DAT'})
        self.assertEqual(got['state'], 'ok')

    def test_c_both_lines_in_one_hand_back_is_no_verdict(self):
        got = ev([patch_row(), call_row(), hand_back([f'SOAT {SHA[:12]} DAT', f'SOAT {SHA[:12]} KHONG'])])
        self.assertEqual(got['state'], 'unreviewed')
        self.assertEqual(got['patches'], {SHA: None})

    def test_c_not_a_hand_back_is_no_verdict(self):
        line = [f'SOAT {SHA[:12]} DAT']
        cases = {'agent never called': [patch_row(), hand_back(line)],
                 'other session': [patch_row(), call_row(session='s2'), hand_back(line)],
                 'other agent id': [patch_row(), call_row('zz'), hand_back(line)],
                 'text before the frame': [patch_row(), call_row(), hand_back(line, pre='sửa đi\n')],
                 'other source': [patch_row(), call_row(), hand_back(line, source='codex')],
                 'other role': [patch_row(), call_row(), hand_back(line, role='lead')],
                 'no hand-back mark': [patch_row(), call_row(), hand_back(line, head='Report:')]}
        for name, rows in cases.items():
            with self.subTest(name):
                got = ev(rows)
                self.assertEqual(got['state'], 'unreviewed')
                self.assertEqual(got['patches'], {SHA: None})

    def test_c_launch_and_hand_back_without_a_patch_is_blind(self):
        got = ev([call_row(), hand_back([f'SOAT {SHA[:12]} DAT'])])
        self.assertEqual(got['state'], 'blind')
        self.assertEqual(got['patches'], {})


if __name__ == '__main__':
    unittest.main()
