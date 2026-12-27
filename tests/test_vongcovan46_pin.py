"""VONGCOVAN46: the owner's side holds only for the words the owner read. A code whose words changed needs V1=lead@<pin>.
Pure functions on a hand-made state: no ledger, no project. test_a_* fail on a tree without the pin."""
import argparse
import contextlib
import inspect
import io
import json
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from onecrew.ledger import LedgerError
from onecrew.v2 import approval_card, goal_exchange, amend_gate, plan_rounds, report, step0
from onecrew.v2 import chat_approval, hook_cli, session_observe, slack_cli, slack_config, slack_filter, slack_inbox, slack_send, slack_thread, slack_turns
from onecrew.v2 import plan as plans
from onecrew.v2.verifiers import reviewer

GAP = {'angle': None, 'what': 'W', 'why': 'Y', 'suggestion': 'S'}
ROW = {'code': 'V1', **GAP, 'action': None, 'reason': None, 'ref': None, 'seen': False, 'verdict': None, 'note': None, 'held': None}


def review(receipt, **row):
    return {'revision': 1, 'usable': True, 'receipt': receipt, 'gaps': [GAP], 'codes': ['V1'], 'issues': [dict(ROW, **row)]}


def state(*reviews, answer='R'):
    said = [{'receipt': 'r1', 'responses': [{'gap': 1, 'action': 'declined', 'reason': answer}]}]
    return {'reviews': list(reviews), 'gap_answers': said}


FIRST = state(review('r1'))
KEPT = state(review('r1'), review('r2', action='declined', reason='R', seen=True, verdict='keep', note='NEW ARGUMENT'))


class Pin(unittest.TestCase):
    def refused(self, state_, sides):
        with self.assertRaises(LedgerError) as caught:
            plan_rounds.check_sides(state_, 1, sides)
        self.assertIn('side_required', str(caught.exception))
        return str(caught.exception)

    def test_c_words_that_never_changed_need_no_pin(self):
        self.assertEqual(plan_rounds.check_sides(FIRST, 1, ['V1=lead']), {'V1': 'lead'})

    def test_c_the_same_words_said_again_need_no_pin(self):
        self.assertEqual(plan_rounds.check_sides(state(review('r1'), review('r1')), 1, ['V1=lead']), {'V1': 'lead'})

    def test_a_a_new_argument_under_the_same_code_is_not_chosen(self):
        said = self.refused(KEPT, ['V1=lead'])
        pin = said.split('--side V1=<lead or covan>@')[1][:6]
        self.assertEqual(plan_rounds.check_sides(KEPT, 1, [f'V1=lead@{pin}']), {'V1': 'lead'})
        self.assertIn(f'V1=lead@{pin}', '\n'.join(plan_rounds.table_lines(KEPT, 1)))

    def test_a_a_pin_of_older_words_is_not_chosen(self):
        old = plan_rounds.side_pin(plan_rounds.open_sides(FIRST, 1)[0])
        self.refused(KEPT, [f'V1=lead@{old}'])
        self.refused(FIRST, ['V1=lead@000000'])

    def test_a_the_leads_answer_is_part_of_the_words(self):
        old = plan_rounds.side_pin(plan_rounds.open_sides(FIRST, 1)[0])
        self.refused(state(review('r1'), answer='ANOTHER REASON'), [f'V1=lead@{old}'])

    def test_a_the_chat_words_carry_the_pin(self):
        from onecrew.v2 import chat_approval
        self.assertEqual(chat_approval.word_sides('duyet, v1 theo Lead@1F2E3D', ['V1=lead@1f2e3d']), ['V1=lead@1f2e3d'])


class TableCell(unittest.TestCase):
    def test_a_no_control_character_reaches_the_table(self):
        cell = plan_rounds._cell('x\x1b[2K\x1b[1Gco\u202e | y\x08')
        self.assertEqual([c for c in cell if not c.isprintable() or c == '|'], [], repr(cell))

    def test_c_vietnamese_words_stay(self):
        self.assertEqual(plan_rounds._cell('đã sửa  lỗi\nrồi'), 'đã sửa lỗi rồi')


class Words(unittest.TestCase):
    """A side is written in words; A and B are the options of a plan and of the exchange, never a side."""

    def test_a_the_side_is_words(self):
        for said in ('V1=lead', 'v1=theo lead'):
            self.assertEqual(plan_rounds.check_sides(FIRST, 1, [said]), {'V1': 'lead'}, said)
        for said, code in (('V1=A', 'side_invalid'), ('V1=B', 'side_invalid'), ('V1=covan', 'side_advisor'), ('V1=theo cố vấn', 'side_advisor')):
            with self.assertRaises(LedgerError) as caught:
                plan_rounds.check_sides(FIRST, 1, [said])
            self.assertIn(code, str(caught.exception), said)

    def test_a_the_chat_reads_words_and_never_a_report_about_the_lead(self):
        from onecrew.v2 import chat_approval
        self.assertEqual(chat_approval.word_sides('duyet, V1 theo lead. V2 theo cố vấn', []), ['V1=lead', 'V2=covan'])
        self.assertEqual(chat_approval.word_sides('duyet, V1 lead chua tra loi; V2 à', []), [])

    def test_a_a_sentence_that_does_not_clearly_pick_is_asked_again(self):
        from onecrew.v2 import chat_approval
        for said in ('V1 theo lead hay theo cố vấn?', 'đừng làm V1 theo lead', 'V1=lead là sai, theo cố vấn', 'không V1 theo lead', 'V1 theo lead?',
                     'khoan, V1 theo lead', 'chưa chắc V1 theo lead', 'dung lam V1 theo lead', 'khong V1 theo lead', 'V1 theo lead hay theo co van',
                     'chua, V1 theo co van', "don't go V1 lead, V1 = lead", 'not V1=lead', 'duyet V1 theo lead. Khong, thoi', 'V1 theo lead. Đúng không nhỉ',
                     'V1 theo lead. Nhầm, theo cố vấn', 'V1 theo lead, V1 theo cố vấn', 'nếu test xanh thì V1 theo lead',
                     'V1 theo lead à', 'V1 theo lead hả', 'V1 theo lead ư', 'V1 theo lead chăng'):
            with self.subTest(said=said):
                with self.assertRaises(chat_approval.Refused) as caught:
                    chat_approval.word_sides(said, [], ['V1'])
                self.assertIn('V1 theo lead', str(caught.exception))

    def test_c_a_plain_pick_is_taken_and_other_sentences_do_not_count(self):
        from onecrew.v2 import chat_approval
        for said in ('toi dong y, V1=covan', 'đồng ý. V1 theo lead. Cảm ơn nhé.', 'duyet, V1 theo lead; V2 theo co van'):
            self.assertTrue(chat_approval.word_sides(said, [], ['V1', 'V2']), said)
        self.assertEqual(chat_approval.word_sides('duyet v1 a', [], None), ['V1=A'])

    def test_a_a_code_that_is_not_asked_is_never_dropped_in_silence(self):
        from onecrew.v2 import chat_approval
        for said, asked, named in (('Đồng ý. V1 theo cố vấn.', [], 'V1'), ('V1 theo lead. V2 theo cố vấn.', ['V1'], 'V2'),
                                   ('V1 theo lead. V2 theo lead.', ['V1'], 'V2'), ('duyet v2 a, khong sao', ['V1'], 'V2'),
                                   ('V2 thì theo cố vấn', [], 'V2'), ('Đồng ý. V1 thì theo cố vấn.', ['V2'], 'V1'),
                                   ('V1 theo lead, còn V2 thì theo cố vấn', ['V1'], 'V2')):
            with self.subTest(said=said):
                with self.assertRaises(chat_approval.Refused) as caught:
                    chat_approval.word_sides(said, [], asked)
                self.assertIn(named, str(caught.exception))
        self.assertEqual(chat_approval.word_sides('đồng ý bản này', [], []), [])

    def test_a_following_the_advisor_without_a_code_is_asked_again(self):
        from onecrew.v2 import chat_approval
        for said, asked in (('Đồng ý, theo cố vấn hết.', []), ('Đồng ý, việc 1 theo cố vấn', []), ('tôi chọn cố vấn', []),
                            ('dong y, nghe co van', []), ('duyet, theo ý advisor', ['V1'])):
            with self.subTest(said=said):
                with self.assertRaises(chat_approval.Refused):
                    chat_approval.word_sides(said, [], asked)
        for said in ('đồng ý, cố vấn đã soát rồi', 'đồng ý bản này'):
            self.assertEqual(chat_approval.word_sides(said, [], []), [], said)

    def test_a_a_condition_or_a_wait_is_asked_again(self):
        from onecrew.v2 import chat_approval
        for said in ('đợi V1 theo lead', 'chờ V1 theo lead', 'V1 theo lead trừ khi hỏng', 'V1 theo lead tru khi hong', 'doi V1 theo lead',
                     'cho V1 theo lead', 'V1 theo lead unless red', 'except V1=lead', 'without V1=lead', 'wait, V1 theo lead', 'if green, V1 theo lead', 'nếu xanh thì V1 theo lead',
                     'V1 theo lead. Đợi đã', 'V1 theo lead. Cho da',
                     'V1 theo lead được chứ', 'V1 theo lead duoc chu', 'V1 theo lead chứ nhỉ', 'V1 theo lead. Chứ sao'):
            with self.subTest(said=said):
                with self.assertRaises(chat_approval.Refused):
                    chat_approval.word_sides(said, [], ['V1'])
        self.assertEqual(chat_approval.word_sides('đồng ý cho V1 theo lead', [], ['V1']), ['V1=lead'])

    def test_a_only_a_pick_standing_on_its_own_is_a_choice(self):
        from onecrew.v2 import chat_approval
        for said in ('without V1=lead', 'đừng V1=lead', 'nếu V1=lead', 'không chọn V1=lead', 'V1=lead?', 'tôi bảo V1 theo lead',
                     'V1 theo lead mai tính', 'tính sau: V1 theo lead', 'V1 theo lead, mai tính', 'V1 theo lead (tạm)', 'V1 theo lead. Để mai',
                     'chọn đại V1 theo lead', 'V1 theo lead và thế thôi',
                     'V1 theo lead. Thật ra V1 tôi còn phải nghĩ thêm'):
            with self.subTest(said=said):
                with self.assertRaises(chat_approval.Refused) as caught:
                    chat_approval.word_sides(said, [], ['V1'])
                self.assertIn('V1 theo lead', str(caught.exception))
        for said in ('V1=lead', 'chọn V1=lead', 'duyệt V1 theo lead', 'duyet, V1 theo lead nhé', 'đồng ý V1 theo lead và V2 theo lead',
                     'dong y, V1=lead, V2=lead', 'approve and V1=lead and V2=lead', 'ok, V1 theo lead đi', 'chon V1 theo lead; chon V2 theo lead',
                     'chọn: V1 theo lead', 'tôi đồng ý, V1 theo lead. Tôi đồng ý bản này nhé.', 'duyet\nV1 theo lead\nV2 theo lead',
                     'đồng ý cho V1 theo lead', 'choose V1=lead', 'V1 theo lead, duyet'):
            with self.subTest(said=said):
                self.assertIn('V1=lead', chat_approval.word_sides(said, [], ['V1', 'V2']))

    def test_a_a_longer_sentence_beside_the_pick_is_never_guessed(self):
        from onecrew.v2 import chat_approval
        for said in ('V1=lead. Thôi để tôi xem lại đã', 'duyet V1 theo lead. khoan da de toi xem lai', 'V1 theo lead. Không duyệt bản này nữa',
                     'V1 theo lead. Nhầm, ý tôi là bên kia', 'V1 theo lead. À nhầm, tôi chọn cv nhé', 'V1 theo lead. toi doi y roi, lam ben kia',
                     'V1 theo lead. Riêng V 1 tôi rút lại', 'V1=lead. Please do not approve yet', 'V1=lead. Wait, I want to reread it',
                     'V1 theo lead. Để sau tôi trả lời hẳn', 'V1 theo lead. Tôi chưa chốt đâu nhé', 'V1 theo lead. Nhưng mà đợi tôi hỏi đã',
                     'V1 theo lead. Tôi nghĩ lại chuyện này', 'V1 theo lead. Hold on for a moment', 'V1 theo lead. I am not sure about this',
                     'V1 theo lead. Cái này tính kỹ, để mai tôi nói',
                     'V1 theo lead. Không phải lựa chọn của tôi', 'V1 theo lead. do chua phai y cua toi'):
            with self.subTest(said=said):
                with self.assertRaises(chat_approval.Refused):
                    chat_approval.word_sides(said, [], ['V1'])
        # wordings no list foresaw; the last three are orders about other work: they go in a message of their own, asked again and never guessed
        for more in ('À, khoan đã nhé em', 'Tôi vừa gõ nhầm đấy', 'Tôi thấy cái này chưa hợp lý', 'Không được đâu, sửa lại đi', 'Đừng làm theo cách đó',
                     'Giờ tôi muốn đổi lại', 'Lúc nãy tôi chọn vậy, giờ tôi bỏ', 'Đó là câu mẫu tôi chép lại', 'Sửa xong rồi tôi mới duyệt',
                     'Làm tiếp phần còn lại cho xong', 'Không cần hỏi thêm tôi nữa', 'Phần chưa làm thì để đợt sau'):
            for said in (f'V1 theo lead. {more}', f'{more}. V1 theo lead'):
                with self.subTest(said=said):
                    with self.assertRaises(chat_approval.Refused):
                        chat_approval.word_sides(said, [], ['V1'])

    def test_a_ok_at_the_start_and_a_few_common_openings_are_a_choice(self):
        from onecrew.v2 import chat_approval
        for said in ('ok V1 theo lead', 'ok dong y V1 theo lead', 'ok đồng ý V1 theo lead nhé', 'ok V1 theo lead va V2 theo lead',
                     'da duyet, V1 theo lead', 'đã duyệt, V1 theo lead', 'tôi chọn V1 theo lead', 'toi chon V1 theo lead', 'toi dong y V1 theo lead'):
            with self.subTest(said=said):
                self.assertIn('V1=lead', chat_approval.word_sides(said, [], ['V1', 'V2']))
        for said in ('ok không V1 theo lead', 'ok ko V1 theo lead', 'ok thì V1 theo lead', 'chưa ok V1 theo lead', 'not ok V1 theo lead',
                     'không, ok V1 theo lead', 'ok V1 theo lead chứ', 'ok V1 theo lead ko', 'ok V1 theo lead?', 'ok V1 theo lead. ok không',
                     'ok lead noi V1 theo lead', 'ok ok V1 theo lead', 'tôi V1 theo lead'):
            with self.subTest(said=said):
                with self.assertRaises(chat_approval.Refused):
                    chat_approval.word_sides(said, [], ['V1', 'V2'])

    def test_a_answers_sent_to_the_wrong_command_name_the_right_one(self):
        for call, items, right in ((lambda: plan_rounds.respond(None, 'P1', [{'id': 'P1', 'action': 'fixed', 'reason': 'x'}], 'm'), 0, 'plan exchange P1 --answers'),
                                   (lambda: goal_exchange.answer(None, 'P1', [{'gap': 1, 'action': 'fixed', 'reason': 'x'}]), 0, 'plan respond P1')):
            with self.assertRaises(LedgerError) as caught:
                call()
            self.assertIn(right, str(caught.exception))

    def test_a_the_exchange_says_why_it_did_not_record(self):
        state_ = dict(KEPT, latest=1, owner_approved={'revision': 1}, approved=None)
        with patch.object(plans, 'anchor_events', lambda *a: state_):
            said = goal_exchange._result(Ledger(), 'P1', 2, {'gate': 'record', 'why': 'the advisor agreed'}, False)
        self.assertIn('disagree on V1', said['why'])
        self.assertEqual((said['state'], said['recorded']), ('waiting_for_owner_choice', False))

    def test_a_an_agreement_with_a_choice_still_open_is_not_called_accepted(self):
        chosen = {'V1': plan_rounds.side_pin(plan_rounds.open_sides(KEPT, 1)[0])}
        for words, decision, row, recorded, want in (({}, 'exchange', {'result': 'accepted'}, False, 'waiting_for_owner_choice'),
                                                     (chosen, 'exchange', {'result': 'accepted'}, False, 'accepted'),
                                                     (chosen, 'record', None, False, 'record'),
                                                     ({}, 'exchange', {'result': 'accepted'}, True, 'recorded')):
            state_ = dict(KEPT, latest=1, owner_approved={'revision': 1, 'side_words': words}, approved=None)
            with patch.object(plans, 'anchor_events', lambda *a: state_):
                said = goal_exchange._result(Ledger(), 'P1', 2, {'gate': decision, 'why': 'the advisor agreed'}, recorded, row)
            self.assertEqual(said['state'], want, (words, decision, recorded))


class Beside(unittest.TestCase):
    """Beside a pick every sentence is a pick or plain approval (decided by the lead): the two sets the reviewer wrote, and more."""
    CANCEL = tuple((
        '^Mà thôi, tính lại đi|^À, khoan đã nhé em|^Ừm, khoan, để tôi hỏi anh Nam đã|v1 theo lead. ma khoan da nhe|'
        'V1=lead. Ấy chết tôi gõ nhầm rồi|^Tôi vừa gõ nhầm đấy|^go nham, bo qua cau tren nhe|^Bỏ qua câu trên giúp tôi|'
        '^Tôi thấy cái này chưa hợp lý|^toi thay khong hop ly lam|^Tôi vẫn thấy chưa yên tâm|^Nhưng tôi không thích cách đó|'
        '^Mà tôi có thích cách đó đâu|^Cách kia hay hơn thì làm|^Làm theo bên phản đối đi|^Codex nói đúng hơn, sửa đi|'
        '^Sửa xong rồi tôi mới duyệt|^Chờ tôi tối nay trả lời|^Cứ chờ tôi tối nay trả lời|^cho toi toi nay tra loi|'
        '^Mai tôi trả lời chính thức|^Đấy là câu ví dụ thôi|^Tôi chỉ thử xem máy nhận không|^Giả sử tôi gõ thế thì sao|'
        '^Tôi hỏi là nên thế à|^Như vậy có đúng không nhỉ|^nhu vay co on khong|^Đừng làm gì vội nhé|^dung ghi gi ca nhe|'
        '^Tạm thời thế, chưa ghi vội|^Chưa được đâu nhé em|^Không được đâu, sửa lại đi|^khong duoc dau sua lai di|'
        '^Tôi không đồng tình với nó|^Giờ tôi muốn đổi lại|^Tôi muốn chọn cái còn lại|^Hủy lời vừa rồi của tôi|'
        '^Tôi hủy lời vừa rồi nhé|^Lead giải thích rõ hơn đã|^giai thich ro hon cho toi da|^Hỏi lại cố vấn xem sao|'
        '^Tôi cần đọc kỹ hơn đã|^Cái này để chủ nhật quyết|^Để tối tôi xem kỹ|^Tạm dừng việc này lại đã|'
        '^Rút lời đó lại nhé|^toi rut loi do lai|^Tôi phân vân quá, hỏi thêm đã|^Nếu test xanh hết thì mới tính|'
        '^Chỉ khi nào giá giảm thôi|^Với điều kiện sửa phần giá trước|^Trừ phần gửi Slack ra|^Đó là ý của lead, tôi khác|'
        "^don't record this one please|^I changed my mind about it|^On second thought use the other|^Scratch that, do the opposite|"
        'Tôi chưa quyết gì cả. V1 theo lead|Lead bảo tôi gõ câu này. V1 theo lead|Đây là câu bạn dặn tôi gõ. V1 theo lead|'
        'Câu mẫu của bạn là thế này: V1 theo lead|không V1 theo lead|đâu có V1 theo lead|V1 theo lead à|V1 theo lead hả|V1 theo lead?|'
        'v1 theo lead chu|V1 theo lead thì sao|V1 theo lead hay cố vấn|chưa V1 theo lead|khong phai V1 theo lead|đừng duyệt V1 theo lead|'
        'để sau V1 theo lead|nếu V1 theo lead|V1 theo lead, nhưng để mai|V1 theo lead, V1 theo cố vấn|V1 theo lead và V2 thì chưa|'
        'đợi đã, V1 theo lead|tại sao V1 theo lead|V1 theo cố vấn|^sai rồi|^thôi bỏ|V1 theo lead\nV2 để tôi nghĩ|V1 theo lead không|'
        'ok không V1 theo lead|đồng ý cho V1 theo lead sao|duyệt V1 theo lead chắc sai|^Ai bảo duyệt thế này|^Tôi nghi ngờ con số đó|'
        '^Thế này thì hỏng mất|^Hơi vội, bàn thêm chút nữa'
    ).replace('^', 'V1 theo lead. ').split('|'))
    CANCEL_AFTER_A_PICK = tuple((
        'dung lam the nhe em|Đừng làm theo cách đó|Không làm thế được đâu|Làm cách khác cho tôi|Dùng phương án còn lại|'
        'Ghi là tôi từ chối|Báo lại là tôi từ chối|Sửa theo ý bên phản bác|Hỏi anh Nam trước nhé|Viết lại cho tôi hiểu|'
        'Kiểm tra lại giúp tôi trước|Đừng ghi lời tôi vừa gõ|Không ghi lựa chọn của tôi|Dùng cách bên ấy cho chắc|'
        'Gửi lại câu hỏi cho rõ|Sửa hợp đồng xong trình lại|Làm rõ thêm rồi trình tôi|Hãy để tôi suy nghĩ thêm|'
        'Tôi rút, làm theo hướng ngược lại|Còn tôi thì không theo'
    ).split('|'))
    PLAIN = tuple((
        'V1 theo lead|duyệt, V1 theo lead|ok V1 theo lead nhé|ok, V1 theo lead|đồng ý, V1 theo lead|dong y v1 theo lead|oke V1 theo lead luôn|'
        'V1=lead|toi chon V1 theo lead'
    ).split('|'))
    WITH_AN_ORDER = tuple((
        '^Không cần hỏi lại tôi nữa|^khong can hoi toi nua|^Phần chưa làm thì để đợt sau|^phan chua lam thi de dot sau|'
        '^Làm tiếp đợt 6 luôn|^Đừng đẩy lên GitHub vội|^Không đụng máy bệnh viện|^Đừng mở thêm phiên mới|'
        '^Nhớ chạy đủ bài kiểm|^Xong thì nhắn tôi trên Slack|^Tối nay chạy luôn nhé em|^Dùng Sonnet cho việc phụ|'
        '^Không dùng Kiro nữa nhé|^Không phát hành hôm nay, mai hãy phát hành|^Chưa cần làm giao diện vội|'
        '^Sửa luôn mấy lỗi nhỏ còn lại|^Làm nhanh lên, đang chậm rồi|^Báo cáo ngắn thôi, đừng dài dòng|'
        '^Không để lỗi cũ lặp lại|^Bật máy ảo rồi chạy thử|^Ghi rõ giới hạn vào README|^Cái nào chưa xong thì báo tôi|'
        '^Không có gì thêm nữa đâu|^Cứ làm như kế hoạch nhé|^Nhớ gửi tôi bản tóm tắt|'
        '^Tiếp tục chạy bộ kiểm trên máy chủ|^Dọn ổ D giúp tôi luôn|^lam tiep cac viec con lai|^chay song song cho nhanh nhe|'
        '^Đợt sau nhớ gom việc nhỏ|^Tối nay tôi ngủ sớm nhé|^Cảm ơn em đã làm nhanh|^Cập nhật lộ trình giúp tôi'
    ).replace('^', 'V1 theo lead. ').split('|'))
    ODD = tuple((
        'V1 THEO LEAD. KHÔNG DUYỆT|V1 theo lead\nthôi bỏ đi|V1 theo lead\r\nkhoan|V1 theo lead — chưa|V1 theo lead (đùa thôi)|'
        'V1 theo lead... mà thôi|V1 theo lead… chưa đâu|V1 theo lead; NOT approved|V1 theo lead! no way|^ok?? nope|V1 theo lead ¿|^👎|'
        'V1 theo lead 🙅|^/cancel|^---huy---|"V1 theo lead" la cau mau|> V1 theo lead\ntoi khong dong y|^toi ko dong y nhe|V1 theo lead, ok nhung khoan|'
        '^OK but not yet|^yes... actually no|^Đã duyệt đâu|^Duyệt sau|^được cái gì mà được|^roi toi se xem|^tối duyệt|'
        'V1 theo lead.\n\nJK, do not record|^ạ không|V1 theo lead~ chưa chốt|V1 theo lead *chưa*|V1 theo lead\tkhông|^đồng ý: không|^No. OK.|'
        'KHOAN!!! V1 theo lead|PLEASE HOLD. V1=lead'
    ).replace('^', 'V1 theo lead. ').split('|'))

    def taken(self, said):
        from onecrew.v2 import chat_approval
        try:
            return 'V1=lead' in chat_approval.word_sides(said, [], ['V1', 'V2'] if 'V2' in said else ['V1'])
        except chat_approval.Refused:
            return False

    def test_a_nothing_that_disagrees_or_waits_is_taken(self):
        said = self.CANCEL + tuple('V1 theo lead. ' + t for t in self.CANCEL_AFTER_A_PICK) + self.ODD
        said += tuple(t + '. V1 theo lead' for t in self.CANCEL_AFTER_A_PICK)
        self.assertEqual([t for t in said if self.taken(t)], [])

    def test_a_plain_approval_is_taken_and_an_order_beside_a_pick_is_asked_again(self):
        self.assertEqual([t for t in self.PLAIN if not self.taken(t)], [])
        self.assertEqual([t for t in self.WITH_AN_ORDER if self.taken(t)], [])

    def test_a_allowed_words_in_an_order_that_puts_the_approval_off_are_not_taken(self):
        for more in ('Rồi tôi duyệt', 'roi toi duyet', 'Được kế hoạch rồi tôi duyệt', 'ke hoach duoc roi toi duyet', 'Duyệt kế hoạch rồi mình chọn',
                     'ok rồi tôi duyệt luôn nhé', 'toi roi', 'toi roi roi', 'ke hoach roi', 'ban nay roi', 'Minh duyệt'):
            for said in (f'V1 theo lead. {more}', f'{more}. V1 theo lead', f'V1 theo lead, {more}'):
                with self.subTest(said=said): self.assertFalse(self.taken(said))
        for more in ('Duyệt rồi', 'toi duyet roi', 'đồng ý rồi nhé', 'được rồi', 'duoc roi', 'tôi chọn rồi ạ', 'da duyet roi'):
            with self.subTest(more=more): self.assertTrue(self.taken(f'V1 theo lead. {more}'))

    def test_a_common_unmarked_agreements_are_taken_and_their_neighbours_are_not(self):
        one = 'V1 theo lead di|V1 theo lead ok|ok V1 theo lead di|V1 theo lead ok nhé|vâng, V1 theo lead|vang, V1 theo lead|V1 theo lead, vâng ạ'
        for said in one.split('|'):
            with self.subTest(said=said): self.assertTrue(self.taken(said))
        both = 'V1, V2 theo lead|V1 và V2 theo lead|V1 va V2 theo lead|v1,v2 Theo Lead ok|duyệt. V1, V2 theo lead di|V1 and V2 theo lead'
        from onecrew.v2 import chat_approval
        for said in both.split('|'):
            with self.subTest(said=said): self.assertEqual(chat_approval.word_sides(said, [], ['V1', 'V2']), ['V1=lead', 'V2=lead'])
        no = ('V1 theo lead ok không|V1 theo lead ok chưa|V1 theo lead ok?|V1 theo lead di khong|V1 theo lead, di|V1 theo lead. toi vang|'
              'vang toi duyet, V1 theo lead|V1 theo lead. vâng nhưng khoan|không V1, V2 theo lead|bỏ V1, V2 theo lead|V1 thì không, V2 theo lead|'
              'V1, V2 theo lead không|V1, V2 theo lead?|V1, còn V2 theo lead|V1. V2 theo lead|V1\nV2 theo lead|duyệt, V1, V2 theo lead|'
              'V1, V2 theo lead@1f2e3d|V1, V2 theo cố vấn|V1 theo cố vấn. V1, V2 theo lead')
        for said in no.split('|'):
            with self.subTest(said=said): self.assertFalse(self.taken(said))
        with self.assertRaises(chat_approval.Refused) as caught:
            chat_approval.word_sides('V1, V2 theo lead', [], ['V2'])
        self.assertIn('choose on V1', str(caught.exception))

    def test_a_words_that_pick_nothing_are_told_what_to_type_the_first_time(self):
        from onecrew.v2 import chat_approval
        for said in ('V1 lead', 'V1 cứ theo lead', 'V1 theo ý lead', 'đồng ý'):
            with self.subTest(said=said):
                with self.assertRaises(chat_approval.Refused) as caught:
                    chat_approval.every_code(chat_approval.word_sides(said, [], ['V1']), ['V1'])
                self.assertIn('"V1 theo lead."', str(caught.exception))
        self.assertIsNone(chat_approval.every_code(['V1=lead', 'V2=covan'], ['V1', 'V2']))
        self.assertIn('every_code(sides, disputed, line)\n', inspect.getsource(chat_approval.owner_words))

    def test_a_the_refusal_names_the_sentence_and_where_an_order_goes(self):
        from onecrew.v2 import chat_approval
        for said, sentence in (('V1 theo lead. Chạy tiếp Đợt 6 nhé', 'Chạy tiếp Đợt 6 nhé'), ('duyệt, V1 theo lead mai tính', 'duyệt, V1 theo lead mai tính'),
                               ('V1 theo lead.\nTôi phải xem V1=covan đã', 'Tôi phải xem V1=covan đã')):
            with self.subTest(said=said):
                with self.assertRaises(chat_approval.Refused) as caught:
                    chat_approval.word_sides(said, [], ['V1'])
                self.assertIn('not understood: "%s"' % sentence, str(caught.exception))
                self.assertIn('a message of its own', str(caught.exception))

    def test_a_without_a_disagreement_an_order_beside_the_approval_stays(self):
        from onecrew.v2 import chat_approval
        for said in ('duyệt. Chạy tiếp đợt 6 ngay sau đó', 'đồng ý, làm tiếp đi. Không cần hỏi thêm tôi nữa', 'toi dong y. Nho chay du bai kiem'):
            for asked in ([], None):
                with self.subTest(said=said, asked=asked):
                    self.assertEqual(chat_approval.word_sides(said, [], asked), [])


class Plans(unittest.TestCase):
    """What _approve does with the words (owner_words, then check_sides), for every kind of plan."""
    def plan(self, points):
        if not points: return {'name': 'P', 'latest': 1}
        gaps = [{'angle': 'scope', 'what': f'W{i}', 'why': 'Y', 'suggestion': 'S'} for i in range(points)]
        plan = {'name': 'P', 'latest': 1, 'reviews': [], 'gap_answers': [], 'reads': 0}
        plan['reviews'] = [{'revision': 1, 'receipt': 'r', 'usable': True, **plan_rounds.advance(plan, 1, gaps, {}, [], 'cross_vendor')}]
        said = [{'gap': i + 1, 'action': 'declined', 'reason': 'R'} for i in range(points)]
        plan['gap_answers'] = [{'receipt': 'r', 'responses': said}]
        return plan

    def approve(self, options, plan, said, codes):
        contract = {'options': {'items': [{'id': i} for i in options]}} if options else {}
        sides, choose = chat_approval.owner_words(contract, plan, 1, said, [], None)
        self.assertEqual(choose, options[0] if options else None, said)
        self.assertEqual(plan_rounds.check_sides(plan, 1, sides) if codes else sides, {c: 'lead' for c in codes} if codes else [], said)

    def shown_lines(self, options, plan, said, codes):
        with self.assertRaises(chat_approval.Refused) as caught:
            self.approve(options, plan, said, codes)
        lines = re.findall(r'"([^"]+\.)"', str(caught.exception))
        self.assertTrue(lines, str(caught.exception))
        for line in lines: self.approve(options, plan, line, codes)

    def test_a_every_kind_of_plan_takes_a_short_line_and_the_line_it_shows(self):
        short = {0: 'duyệt|duyet|đồng ý|dong y', 1: 'V1 theo lead|duyệt, V1 theo lead|duyet, V1 theo lead',
                 2: 'V1, V2 theo lead|V1 và V2 theo lead|V1 va V2 theo lead'}
        for options in ([], ['A', 'B']):
            for points in (0, 1, 2):
                plan, codes = self.plan(points), [f'V{i + 1}' for i in range(points)]
                good = short[points].split('|')
                if options:
                    good = ['chọn A', 'chon A', 'duyệt A'] if not points else [t + end for t in good for end in ('. chọn A', '. chon A')]
                for said in good:
                    with self.subTest(options=options, points=points, said=said): self.approve(options, plan, said, codes)
                bad = ['V9 theo lead'] + (['đồng ý'] if options or points else [])
                bad += ['V1 lead', 'V1 theo lead?', 'duyệt, theo cố vấn'] if points else []
                bad += ['V1 theo lead. A', 'V1 theo lead. không chọn A'] if options and points else []
                bad += ['V1 theo lead'] if points == 2 or options and points else []
                for said in bad:
                    with self.subTest(options=options, points=points, refused=said): self.shown_lines(options, plan, said, codes)

    def test_a_words_that_changed_are_named_in_the_line_shown(self):
        for options in ([], ['A', 'B']):
            said = 'chọn A, V1 theo lead' if options else 'V1 theo lead'
            with self.subTest(options=options): self.shown_lines(options, dict(KEPT, latest=1), said, ['V1'])
        with self.assertRaisesRegex(chat_approval.Refused, 'read plan present again before you choose.*theo cố vấn'):
            chat_approval.owner_words({}, dict(KEPT, latest=1), 1, 'V1 theo cố vấn', [], None)

    def test_a_the_line_keeps_the_option_the_owner_named(self):
        with self.assertRaisesRegex(chat_approval.Refused, '"chọn B, V1 theo lead."'):
            chat_approval.owner_words({'options': {'items': [{'id': 'A'}, {'id': 'B'}]}}, self.plan(1), 1, 'chọn B và V1 theo lead', [], None)

    def test_a_an_option_is_chosen_beside_a_pick(self):
        sides = lambda said: chat_approval.word_sides(said + ', V1 theo lead', [], ['V1'], ['A', 'B'])
        for said in ('chọn A', 'duyet A', 'Tôi chọn phương án A nhé', 'ok A'): self.assertEqual(sides(said), ['V1=lead'], said)
        for said in ('A', 'chọn a', 'không A', 'A hay B', 'chọn A để mai', 'duyệt A rồi tôi xem', 'chọn A?'):
            with self.subTest(said=said), self.assertRaises(chat_approval.Refused): sides(said)
        self.assertIn('= owner_words(contract, state, revision, words, parsed.side, parsed.choose)', inspect.getsource(chat_approval._approve))


class Ledger:
    @contextlib.contextmanager
    def transaction(self, write=False):
        yield None


class MachineRecord(unittest.TestCase):
    """VONGCOVAN x DUYETMUC47: a machine record never passes a disagreement the owner has not chosen on."""

    def state_(self, words):
        owner = {'revision': 1, 'sha': 's', **({'side_words': words} if words else {})}
        return dict(KEPT, latest=1, owner_approved=owner, approved=owner, revisions={1: {'sha': 's'}}, recorded=[], stopped={},
                    selector='plan-ns:P1', status='approved', accepted=None, exchange=[], owner_approval_seq=0)

    def blocked(self, words):
        same = {'owner_gate': {'amendments': 'record-minor'}}
        judged = {'gate': 'record', 'tier': 'auto', 'why': ''}          # what DUYETMUC47 would record by itself
        with patch.object(step0, 'contract_rules', lambda *a: []), patch.object(amend_gate, 'classify', lambda *a: {'gate': 'record', 'kinds': [], 'reasons': []}), \
                patch.object(goal_exchange, 'evaluate', lambda *a: (judged, None, None, None)):
            view = plans._amend_gate(None, self.state_(words), same, same)
        return view['gate'], ' '.join(view.get('not_recorded_because') or [])

    def read(self):
        return {'V1': plan_rounds.side_pin(plan_rounds.open_sides(KEPT, 1)[0])}

    def test_a_an_unchosen_disagreement_waits_for_the_owner(self):
        for words in (None, {'V1': '000000'}):
            gate, why = self.blocked(words)
            self.assertEqual(gate, 'approve', words)
            self.assertIn('disagree on V1', why)

    def test_c_the_words_the_owner_chose_on_are_recorded_as_before(self):
        self.assertEqual(self.blocked(self.read()), ('record', ''))


    def test_a_a_new_point_the_lead_has_not_answered_is_not_recorded(self):
        state_ = {'name': 'P1', 'latest': 1, 'owner_approved': {'revision': 1}, 'reviews': [], 'gap_answers': [], 'reads': 0}
        ObjectionOnItsOwn.review_(self, state_, 1, 'r1')
        ObjectionOnItsOwn.review_(self, state_, 1, 'r2', gaps=[GAP])
        state_ = dict(self.state_(None), reviews=state_['reviews'], gap_answers=[])
        self.state_ = lambda words: state_
        gate, why = self.blocked(None)
        self.assertEqual(gate, 'approve')
        self.assertIn('not answered V1', why)
        with patch.object(plans, 'anchor_events', lambda *a: state_):
            said = goal_exchange._result(Ledger(), 'P1', 1, {'gate': 'record', 'why': 'the advisor agreed'}, False)
        self.assertEqual(said['state'], 'waiting_for_lead_answer')

    def test_a_the_ledger_keeps_the_whole_hash_and_an_old_short_one_asks_again(self):
        kept = plan_rounds.chosen_words(KEPT, 1, {'V1': 'lead'})['V1']
        self.assertEqual(len(kept), 64)
        self.assertEqual(self.blocked({'V1': kept[:6]})[0], 'approve')
        self.assertEqual(self.blocked({'V1': kept})[0], 'record')

    def test_a_two_words_shown_that_share_six_characters_are_not_guessed(self):
        fake = lambda row: 'aaaaaa' + ('1' if row.get('verdict') == 'keep' else '2') * 58
        with patch.object(plan_rounds, 'side_pin', fake):
            with self.assertRaises(LedgerError) as caught:
                plan_rounds.check_sides(KEPT, 1, ['V1=lead@aaaaaa'])
            self.assertIn('side_ambiguous', str(caught.exception))
            self.assertIn('plan advise', str(caught.exception))
            self.assertEqual(self.blocked({'V1': 'aaaaaa' + '2' * 58})[0], 'approve')


    def test_a_an_amend_before_the_answer_is_refused_where_the_machine_could_record_it(self):
        state_ = {'name': 'P1', 'latest': 1, 'owner_approved': {'revision': 1}, 'reviews': [], 'gap_answers': [], 'reads': 0}
        ObjectionOnItsOwn.review_(self, state_, 1, 'r1', gaps=[GAP])
        for amendments, refused in (('record-minor', True), ('record-same-goal', True), ('approve-all', False), (None, False)):
            said = plan_rounds.amend_refusal(state_, {'owner_gate': {'amendments': amendments}} if amendments else {})
            self.assertEqual(bool(said), refused, amendments)
        said = plan_rounds.amend_refusal(state_, {'owner_gate': {'amendments': 'record-minor'}})
        for part in ('answer_required', 'V1', 'plan respond P1', 'Nothing was written'):
            self.assertIn(part, said)
        self.assertIn('plan respond P1', plan_rounds.repeat_refusal(state_, 1, []))
        self.assertEqual(plan_rounds.amend_refusal(dict(state_, owner_approved=None), {'owner_gate': {'amendments': 'record-minor'}}), '')
        state_['gap_answers'] = [{'receipt': 'r1', 'responses': [{'gap': 1, 'action': 'fixed', 'reason': 'R'}]}]
        self.assertEqual(plan_rounds.amend_refusal(state_, {'owner_gate': {'amendments': 'record-minor'}}), '')

class ObjectionBlocksTheRecord(unittest.TestCase):
    """The same through the gate every machine record goes through (amend and the lead-reviewer exchange)."""

    def test_a_an_open_objection_is_not_recorded(self):
        record = MachineRecord()
        state_ = record.state_(None)
        event = plan_rounds.advance({'reviews': [], 'gap_answers': []}, 1, [], {}, [], 'cross_vendor', ['lech'])
        state_.update(reviews=[dict(event, revision=1, usable=True, receipt='r1')], gap_answers=[], latest=1)
        record.state_ = lambda words: state_
        gate, why = record.blocked(None)
        self.assertEqual(gate, 'approve')
        self.assertIn('V1', why)


class TenQuestions(unittest.TestCase):
    """The shared review questions R0-R9 of this release: a reply that skips one, or passes one without naming a file, is never a pass."""
    ASKED = [{'id': f'R{n}', 'question': f'Changed lines of the diff, part {n}. Cite file:line.'} for n in range(10)]

    def judged(self, rows):
        found, _, problems = reviewer.parse_answer(json.dumps({'criteria': rows}), self.ASKED)
        return reviewer.overall(found, problems, None, False, True)

    def answer(self, **change):
        return [{'id': c['id'], 'verdict': 'pass', 'evidence': [{'file': 'a.py', 'line': 1, 'note': 'seen'}], **change} for c in self.ASKED]

    def test_c_each_of_the_ten_questions_needs_an_answer(self):
        self.assertEqual(self.judged(self.answer()), 'pass')
        for n in range(10):
            with self.subTest(skipped=f'R{n}'):
                self.assertEqual(self.judged(self.answer()[:n] + self.answer()[n + 1:]), 'inconclusive')

    def test_c_each_of_the_ten_answers_names_a_file(self):
        for n in range(10):
            for evidence in ([], [{'line': 1, 'note': 'no file'}]):
                rows = self.answer()
                rows[n]['evidence'] = evidence
                with self.subTest(question=f'R{n}', evidence=evidence):
                    self.assertEqual(self.judged(rows), 'inconclusive')


def kept(revision, action, verdict):
    """Two reviews: the lead answered the first, the advisor was asked again and the issue is still open in the second."""
    first = {'revision': 1, 'usable': True, 'receipt': 'r1', 'gaps': [GAP], 'codes': ['V1'], 'issues': [dict(ROW)]}
    again = {'revision': revision, 'usable': True, 'receipt': 'r2', 'gaps': [GAP], 'codes': ['V1'],
             'issues': [dict(ROW, action=action, reason='R', seen=verdict is not None, verdict=verdict, note='N' if verdict else None)]}
    said = [{'receipt': 'r1', 'responses': [{'gap': 1, 'action': action, 'reason': 'R'}]}]
    reviews = [dict(first, **{}), again]
    return {'reviews': reviews, 'gap_answers': said, 'advice': {1: first, revision: again}, 'advised_all': [(1, True, 'r1'), (revision, True, 'r2')]}, again


class StillKept(unittest.TestCase):
    """V1: an issue the lead answered and the advisor keeps in a new review waits for the owner: not for the lead, and never agreement."""

    def check(self, revision, action, verdict):
        state, event = kept(revision, action, verdict)
        self.assertEqual([r['code'] for r in plan_rounds.open_sides(state, revision)], ['V1'])
        seen = plan_rounds.view(state, revision, event)
        self.assertEqual(seen['disagreement']['open_gaps'], [], seen)
        self.assertIn(seen['disagreement']['kind'], ('answered', 'reraised'), seen)
        self.assertEqual([r for r in seen['responses'] if not r.get('carried')], [])
        text = approval_card.reviewer_text(dict(seen, provider='p', model='m', usable=True, independence='cross_vendor', gaps=event['gaps']))
        self.assertNotIn('chưa trả lời', text)
        self.assertNotIn('đồng ý', text)
        self.assertFalse(plan_rounds.waits_for_lead(seen), 'the bell has to ring')

    def test_a_declined_reviewed_again_same_revision(self): self.check(1, 'declined', 'keep')
    def test_a_declined_no_reply(self): self.check(1, 'declined', None)
    def test_a_fixed_reviewed_new_revision(self): self.check(2, 'fixed', 'keep')

    def test_c_an_unanswered_issue_still_waits_for_the_lead(self):
        event = {'revision': 1, 'usable': True, 'receipt': 'r2', 'gaps': [GAP], 'codes': ['V1'], 'issues': [dict(ROW)]}
        seen = plan_rounds.view({'reviews': [event], 'gap_answers': [], 'advice': {1: event}}, 1, event)
        self.assertEqual((seen['disagreement']['kind'], seen['disagreement']['open_gaps']), ('pending', [1]))


class ObjectionOnItsOwn(unittest.TestCase):
    """The advisor objects and names nothing to change: an issue of its own, talked over with the lead, else the owner chooses."""

    def review_(self, state_, revision, receipt, replies=None, objections=(), gaps=(), level='cross_vendor', **more):
        asked = plan_rounds.to_judge(state_, revision)[0]
        found = plan_rounds.advance(state_, revision, list(gaps), replies or {}, asked, level, list(objections), **more)
        state_['reviews'].append(dict(found, revision=revision, usable=True, receipt=receipt))
        return found

    def first(self):
        state_ = {'name': 'P1', 'latest': 1, 'owner_approved': {'revision': 1}, 'reviews': [], 'gap_answers': [], 'reads': 0}
        self.assertEqual(self.review_(state_, 1, 'r1', objections=['lệch mục tiêu'])['codes'], ['V1'])
        return state_

    def answer(self, state_, action, receipt='r1'):
        state_['gap_answers'].append({'receipt': receipt, 'responses': [{'gap': 1, 'action': action, 'reason': 'LY DO'}]})
        return state_

    def test_a_while_unanswered_nothing_passes_it(self):
        state_ = self.first()
        self.assertIn('lệch mục tiêu', state_['reviews'][-1]['gaps'][0]['what'])
        with self.assertRaises(LedgerError) as caught:
            plan_rounds.check_sides(state_, 1, [])
        self.assertIn('answer_required', str(caught.exception))
        self.assertEqual(plan_rounds.unchosen(state_), ['V1'])                  # the machine record

    def test_a_a_declined_one_is_the_owners_choice(self):
        state_ = self.answer(self.first(), 'declined')
        self.assertEqual(plan_rounds.unchosen(state_), ['V1'])
        for sides, code in (([], 'side_required'), (['V1=covan'], 'side_advisor')):
            with self.assertRaises(LedgerError) as caught:
                plan_rounds.check_sides(state_, 1, sides)
            self.assertIn(code, str(caught.exception))
        self.assertEqual(plan_rounds.check_sides(state_, 1, ['V1=lead']), {'V1': 'lead'})

    def test_a_the_advisor_agreeing_next_round_closes_it(self):
        state_ = self.answer(self.first(), 'fixed')
        self.assertEqual(plan_rounds.unchosen(state_), ['V1'])                  # "fixed" and not read again is still open
        self.assertEqual(self.review_(state_, 1, 'r2', {'V1': ('accept', '')})['codes'], [])
        self.assertEqual(plan_rounds.unchosen(state_), [])
        self.assertEqual(plan_rounds.check_sides(state_, 1, []), {})

    def test_a_objecting_again_keeps_the_one_code_for_the_owner(self):
        for words in ('lệch mục tiêu', 'van lech'):
            for replies in ({'V1': ('keep', 'van lech')}, {}, {'V1': ('accept', '')}):
                with self.subTest(words=words, replies=replies):
                    state_ = self.answer(self.first(), 'fixed')
                    found = self.review_(state_, 1, 'r2', replies, objections=[words])
                    self.assertEqual((found['codes'], [r['code'] for r in found['issues']]), (['V1'], ['V1']))
                    self.assertEqual(plan_rounds.unchosen(state_), ['V1'])

    def test_a_new_words_void_the_answer_and_the_owners_choice(self):
        state_ = self.answer(self.first(), 'declined')
        state_['owner_approved']['side_words'] = plan_rounds.chosen_words(state_, 1, {'V1': 'lead'})
        self.assertEqual(plan_rounds.unchosen(state_), [])
        found = self.review_(state_, 1, 'r2', objections=['thiếu sao lưu trước khi xóa sổ'])
        self.assertIn('thiếu sao lưu', found['gaps'][0]['what'])
        self.assertIn('thiếu sao lưu', '\n'.join(plan_rounds.table_lines(state_, 1)))
        self.assertEqual((plan_rounds.silent(state_, 1), plan_rounds.unchosen(state_)), (['V1'], ['V1']))
        self.answer(state_, 'declined', receipt='r2')
        self.assertEqual(plan_rounds.unchosen(state_), ['V1'])
        with self.assertRaises(LedgerError):                                    # what was typed for the old words is not taken for the new
            plan_rounds.check_sides(state_, 1, ['V1=lead'])

    def test_c_never_stuck_the_owner_can_still_choose(self):
        spent = self.answer(self.first(), 'fixed')                              # the advisor broke down or the rounds are used up
        spent['reads'] = plan_rounds.MAX_EXCHANGE
        self.assertEqual(plan_rounds.check_sides(spent, 1, ['V1=lead']), {'V1': 'lead'})
        unread_amend = dict(self.first(), latest=2)                             # amended, nobody reviewed: the lead cannot answer
        self.assertEqual(plan_rounds.check_sides(unread_amend, 2, ['V1=lead']), {'V1': 'lead'})
        with self.assertRaises(LedgerError):
            plan_rounds.check_sides(unread_amend, 2, [])

    def test_c_a_review_recorded_before_this_rule_blocks_nothing(self):
        old = {'revision': 1, 'usable': True, 'receipt': 'r1', 'gaps': [], 'codes': [], 'issues': [], 'answers': [{'verdict': 'objection', 'note': 'N'}]}
        state_ = {'latest': 1, 'owner_approved': {'revision': 1}, 'reviews': [old], 'gap_answers': []}
        self.assertEqual((plan_rounds.unchosen(state_), plan_rounds.check_sides(state_, 1, [])), ([], {}))

    def test_a_an_objection_beside_a_named_gap_is_an_issue_too(self):
        state_ = {'name': 'P1', 'latest': 1, 'owner_approved': {'revision': 1}, 'reviews': [], 'gap_answers': [], 'reads': 0}
        found = self.review_(state_, 1, 'r1', objections=['lech'], gaps=[dict(GAP, angle='other')])
        self.assertEqual(found['codes'], ['V1', 'V2'])
        self.assertEqual(found['issues'][1]['with'], ['V1'])


class ObjectionWithGaps(unittest.TestCase):
    """One point, one question: an objection that came with gaps is asked inside them while they are asked, and closes with them."""

    def first(self):
        state_ = {'name': 'P1', 'latest': 1, 'owner_approved': {'revision': 1}, 'reviews': [], 'gap_answers': [], 'reads': 0}
        ObjectionOnItsOwn.review_(self, state_, 1, 'r1', objections=['lech'], gaps=[dict(GAP, angle='other')])
        return state_

    def answer(self, state_, *actions, receipt='r1'):
        state_['gap_answers'].append({'receipt': receipt, 'responses': [{'gap': n, 'action': a, 'reason': 'LY DO'} for n, a in enumerate(actions, 1) if a]})
        return state_

    def asked(self, state_):
        return [r['code'] for r in plan_rounds.open_sides(state_, state_['latest'])]

    def test_a_the_owner_is_asked_once(self):
        state_ = self.answer(self.first(), 'declined', 'declined')
        self.assertEqual(self.asked(state_), ['V1'])
        self.assertEqual(plan_rounds.check_sides(state_, 1, ['V1=lead']), {'V1': 'lead'})
        self.assertIn('lech', '\n'.join(line for line in plan_rounds.table_lines(state_, 1) if line.startswith('CHỌN')))
        state_['owner_approved']['side_words'] = plan_rounds.chosen_words(state_, 1, {'V1': 'lead'})
        self.assertEqual(plan_rounds.unchosen(state_), [])

    def test_a_new_words_of_the_objection_are_chosen_again(self):
        state_ = self.answer(self.first(), 'declined', 'declined')
        before = plan_rounds.side_pin(plan_rounds.open_sides(state_, 1)[0])
        ObjectionOnItsOwn.review_(self, state_, 1, 'r2', {'V1': ('keep', 'n')}, objections=['another objection'])
        self.answer(state_, None, 'declined', receipt='r2')
        self.assertNotEqual(plan_rounds.side_pin(plan_rounds.open_sides(state_, 1)[0]), before)

    def test_a_an_objection_the_advisor_keeps_is_not_closed_by_a_quiet_review(self):
        state_ = self.answer(self.first(), 'declined', 'declined')
        ObjectionOnItsOwn.review_(self, state_, 1, 'r2', {'V1': ('accept', ''), 'V2': ('keep', 'vẫn sai mục tiêu')})
        self.assertEqual(self.asked(state_), ['V2'])
        self.assertEqual(ObjectionOnItsOwn.review_(self, state_, 1, 'r3')['codes'], ['V2'])
        self.assertEqual((self.asked(state_), plan_rounds.unchosen(state_)), (['V2'], ['V2']))
        with self.assertRaises(LedgerError):
            plan_rounds.check_sides(state_, 1, [])

    def test_a_it_closes_when_its_gaps_are_settled_and_the_advisor_agrees(self):
        state_ = self.answer(self.first(), 'fixed', None)
        self.assertEqual(ObjectionOnItsOwn.review_(self, state_, 1, 'r2', {'V1': ('accept', '')})['codes'], [])
        self.assertEqual((plan_rounds.unchosen(state_), plan_rounds.check_sides(state_, 1, [])), ([], {}))

    def test_a_a_gap_fixed_and_not_read_again_leaves_the_objection_asking(self):
        state_ = self.answer(self.first(), 'fixed', 'fixed')
        self.assertEqual(self.asked(state_), ['V2'])

    def test_a_it_still_asks_when_the_advisor_takes_the_gap_and_still_objects(self):
        state_ = self.answer(self.first(), 'fixed', 'fixed')
        ObjectionOnItsOwn.review_(self, state_, 1, 'r2', {'V1': ('accept', ''), 'V2': ('keep', 'n')}, objections=['lech'])
        self.assertEqual(self.asked(state_), ['V2'])

    def test_a_an_unreviewed_revision_names_what_the_lead_has_not_answered(self):
        state_ = dict(self.first(), latest=2)
        self.assertIn('2 việc lead chưa trả lời (V1, V2)', plan_rounds.card_note(state_, 2))
        self.assertIn('V1 lead chưa trả lời', '\n'.join(plan_rounds.table_lines(state_, 2)))

    def test_a_unanswered_it_is_not_passed(self):
        state_ = self.answer(self.first(), 'fixed', None)
        with self.assertRaises(LedgerError) as caught:
            plan_rounds.check_sides(state_, 1, [])
        self.assertIn('answer_required', str(caught.exception))
        self.assertEqual(plan_rounds.unchosen(state_), ['V2'])


class HeldWords(unittest.TestCase):
    """Words the advisor has not accepted are never replaced by other words: both are shown, and the lead answers again."""
    first, answer, review_ = ObjectionOnItsOwn.first, ObjectionOnItsOwn.answer, ObjectionOnItsOwn.review_

    def shown(self, state_):
        return state_['reviews'][-1]['gaps'][0]['what'], '\n'.join(plan_rounds.table_lines(state_, 1))

    def test_a_kept_and_objected_to_something_else_in_one_review(self):
        state_ = self.answer(self.first(), 'declined')
        self.review_(state_, 1, 'r2', {'V1': ('keep', 'vẫn xóa sổ thật')}, objections=['chữ hơi dài'])
        what, table = self.shown(state_)
        for words in ('chữ hơi dài', 'lệch mục tiêu'): self.assertIn(words, what)
        self.assertIn('vẫn xóa sổ thật', table)
        self.assertEqual(plan_rounds.silent(state_, 1), ['V1'])
        self.answer(state_, 'declined', receipt='r2')
        self.assertEqual([r['code'] for r in plan_rounds.open_sides(state_, 1)], ['V1'])

    def test_a_a_same_vendor_advisor_only_adds_words(self):
        state_ = self.answer(self.first(), 'declined')
        self.review_(state_, 1, 'r2', {'V1': ('keep', 'GIU-KHAC-HANG')})
        self.review_(state_, 1, 'r3', objections=['chữ hơi dài'], level='same_vendor')
        what, table = self.shown(state_)
        for words in ('chữ hơi dài', 'lệch mục tiêu'): self.assertIn(words, what)
        self.assertIn('GIU-KHAC-HANG', table)
        self.answer(state_, 'declined', receipt='r3')
        self.review_(state_, 1, 'r4', {'V1': ('keep', 'CUNG-HANG')}, level='same_vendor')
        for words in ('GIU-KHAC-HANG', 'CUNG-HANG'): self.assertIn(words, self.shown(state_)[1])
        self.answer(state_, 'fixed', receipt='r4')
        self.review_(state_, 1, 'r5', {'V1': ('accept', '')}, level='same_vendor')
        self.assertEqual(plan_rounds.unchosen(state_), ['V1'])

    def test_c_accepted_words_are_not_carried_along(self):
        state_ = self.answer(self.first(), 'fixed')
        self.review_(state_, 1, 'r2', {'V1': ('accept', '')}, objections=['chữ hơi dài'])
        self.assertNotIn('lệch mục tiêu', self.shown(state_)[0])

    def test_a_words_past_the_cut_count_too(self):
        from onecrew.v2.verifiers import advisor
        def read(tail):
            body = {'answers': [{'id': q, 'verdict': 'objection' if n == 0 else 'ok', 'note': 'n' * 400 + tail} for n, (q, _) in enumerate(advisor.QUESTIONS)]}
            return advisor.parse_answer(json.dumps(body))[0][0]
        state_ = {'name': 'P1', 'latest': 1, 'owner_approved': {'revision': 1}, 'reviews': [], 'gap_answers': [], 'reads': 0}
        for receipt, tail, again in (('r1', ' giữ sổ', True), ('r2', ' GIỮ SỔ.', False), ('r3', ' xóa sổ', True)):
            entry = read(tail)
            self.review_(state_, 1, receipt, objections=[entry['note']], marks=[entry.get('mark')])
            self.assertEqual(plan_rounds.silent(state_, 1) == ['V1'], again, receipt)
            self.answer(state_, 'declined', receipt=receipt) if again else None
        self.assertIn('…', self.shown(state_)[0])
        self.assertTrue(approval_card.more_objection(state_['reviews'][-1]['gaps']))


class Repeat(unittest.TestCase):
    def test_a_an_approval_said_again_is_refused_when_something_is_open(self):
        chosen = {'V1': plan_rounds.side_pin(plan_rounds.open_sides(KEPT, 1)[0])}
        for words, side, refused in ((chosen, [], False), (chosen, ['V1=covan'], True), ({}, [], True), ({}, ['V1=lead'], True)):
            said = plan_rounds.repeat_refusal(dict(KEPT, latest=1, owner_approved={'revision': 1, 'side_words': words}), 1, side)
            self.assertEqual(('still stands' in said, bool(said)), (refused, refused), (words, side))
        self.assertIn('V1', plan_rounds.repeat_refusal(dict(KEPT, latest=1, owner_approved={}), 1, []))

    def test_a_an_approval_said_again_after_a_new_point_nobody_answered_is_refused(self):
        state_ = {'name': 'P1', 'latest': 1, 'owner_approved': {'revision': 1}, 'reviews': [], 'gap_answers': [], 'reads': 0}
        ObjectionOnItsOwn.review_(self, state_, 1, 'r1')
        ObjectionOnItsOwn.review_(self, state_, 1, 'r2', gaps=[GAP])
        self.assertEqual((plan_rounds.silent(state_, 1), plan_rounds.unchosen(state_)), (['V1'], []))
        for side in ([], ['V1=lead']):
            self.assertIn('Still open with the advisor: V1.', plan_rounds.repeat_refusal(state_, 1, side))


class InboxTable(unittest.TestCase):
    def test_a_a_table_that_cannot_be_read_is_never_written_over(self):
        with tempfile.TemporaryDirectory() as root, patch.dict(os.environ, {'LOCALAPPDATA': root}):
            slack_inbox.start(root, '1.0')
            path = slack_inbox._path(root)
            kept, locked = path.read_bytes(), PermissionError('locked')
            with patch.object(Path, 'read_bytes', side_effect=locked), patch.object(Path, 'read_text', side_effect=locked):
                with self.assertRaises(OSError):
                    slack_inbox.start(root, '2.0')
            self.assertEqual(path.read_bytes(), kept)
            path.write_text('{bad')
            slack_inbox.start(root, '3.0')
            self.assertEqual(path.with_name('inbox.json.bad').read_text(), '{bad')


class CutObjection(unittest.TestCase):
    def test_a_the_pages_say_there_is_more_and_where(self):
        for words, cut in (('dài ' * 100, True), ('ngắn', False)):
            state_ = {'name': 'P1', 'latest': 1, 'reviews': [], 'gap_answers': [], 'reads': 0}
            ObjectionOnItsOwn.review_(self, state_, 1, 'r1', objections=[words])
            for text in ('\n'.join(report._advisor_table({'state': state_, 'revision': 1})), approval_card.reviewer_text(state_['reviews'][0])):
                self.assertEqual(('còn nữa' in ' '.join(text.split()), 'plan show P1' in text or 'plan show,' in text), (cut, cut), text)


class SameVendorAccept(unittest.TestCase):
    def test_a_the_card_says_another_vendor_must_reread(self):
        held = {'reviews': [review('r1', held='cross_vendor', action='fixed', ref='c1')]}
        self.assertIn('cần cố vấn khác hãng xem lại', plan_rounds.card_note(held, 1))


class Rounds(unittest.TestCase):
    """H4: a reading whose every reply is ignored is not one of the three rounds."""

    def test_a_ignored_accept_is_not_counted(self):
        held = dict(ROW, held='cross_vendor', action='fixed')
        self.assertFalse(plan_rounds.counted([held], {'V1': ('accept', '')}, 'same_vendor'))

    def test_c_other_readings_count(self):
        held = dict(ROW, held='cross_vendor', action='fixed')
        self.assertTrue(plan_rounds.counted([held], {'V1': ('keep', 'n')}, 'same_vendor'))
        self.assertTrue(plan_rounds.counted([held], {'V1': ('accept', '')}, 'cross_vendor'))
        self.assertTrue(plan_rounds.counted([held], {}, 'same_vendor'))
        self.assertFalse(plan_rounds.counted([], {}, 'cross_vendor'))



class AdvisorSaysNo(unittest.TestCase):
    """A review recorded before objections got a code of their own (no issue for them): it still never reads as agreeing."""

    def event(self, verdict='objection', note='lệch mục tiêu của chủ', independence='cross_vendor', **row):
        issues = [dict(ROW, **row)] if row else []
        return {'revision': 1, 'usable': True, 'receipt': 'r1', 'gaps': [], 'codes': [], 'issues': issues, 'provider': 'kiro', 'model': 'm',
                'independence': independence, 'answers': [{'id': 'Q1', 'verdict': verdict, 'note': note}]}

    def shown(self, event):
        state = {'reviews': [event], 'gap_answers': [], 'advice': {1: event}}
        view = plan_rounds.view(state, 1, event)
        card = approval_card.reviewer_text(dict(view, provider='kiro', model='m', usable=True, independence=event['independence'],
                                                gaps=event['gaps'], answers=event['answers']))
        page = ' '.join(report._reviewer_lines({'state': state, 'revision': 1}))
        return view['disagreement'], card, page, '\n'.join(plan_rounds.table_lines(state, 1))

    def test_a_an_objection_without_a_gap_is_not_agreement(self):
        for note in ('lệch mục tiêu của chủ', ''):
            found, card, page, table = self.shown(self.event(note=note))
            self.assertNotEqual(found['kind'], 'agree')
            for text in (card, page, table):
                self.assertIn('phản đối', text)
                for wrong in ('đồng ý', 'không thấy thiếu', 'không nêu vấn đề'):
                    self.assertNotIn(wrong, text)
                self.assertIn(note or 'chưa nêu lý do', ' '.join(text.split()))

    def test_c_no_objection_still_reads_as_agreement(self):
        found, card, page, table = self.shown(self.event(verdict='ok', note=''))
        self.assertEqual(found['kind'], 'agree')
        self.assertIn('Cố vấn đồng ý', card)
        self.assertIn('không nêu vấn đề nào', table)
        self.assertNotIn('chưa soát khác hãng', card)

    def test_a_an_accept_with_a_note_shows_the_note(self):
        found, card, _, _ = self.shown(dict(self.event(verdict='ok', note=''), issues=[dict(ROW, action='fixed', reason='R', seen=True, verdict='accept', note='vẫn thiếu bài kiểm thật')]))
        self.assertEqual(found['kind'], 'agree')
        self.assertIn('vẫn thiếu bài kiểm thật', card)

    def test_a_the_same_vendor_keeps_its_warning(self):
        _, card, _, _ = self.shown(self.event(verdict='ok', note='', independence='same_vendor'))
        self.assertIn('chưa soát khác hãng', card)


# ---- SLACK3C: what of a typed reply may be kept, and who reads the notes. No Slack, no ledger, no real session. ----------------------------

OWNER, PARENT = 'U0OWNER0001', '1700000000.000001'


def kept_reply(text):
    return slack_inbox._words({'user': OWNER, 'ts': '1700000000.000002', 'text': text}, OWNER, PARENT, PARENT)


class TypedReply(unittest.TestCase):
    def test_a_an_address_typed_as_the_label_of_a_mention_is_not_kept(self):
        for typed in ('&lt;@U0ABC|ai.do@example.com&gt; xem nhé', 'xem &lt;@U0ABC123|xoxb-111111111111-abcdefabcdefabcdefabcdef&gt;'):
            self.assertEqual(kept_reply(typed), slack_inbox.HIDDEN, typed)

    def test_c_a_mention_of_a_person_is_no_address(self):
        for typed in ('<@U0BOT000001> nhờ xem giúp', '<@U0BOT000001|lan> nhờ xem giúp'):
            self.assertEqual(kept_reply(typed), typed)

    def test_c_another_author_is_not_taken(self):
        self.assertIsNone(slack_inbox._words({'user': 'U0OTHER0001', 'ts': '1700000000.000002', 'text': 'x'}, OWNER, PARENT, PARENT))


class Reading(unittest.TestCase):
    """Who may read the notes with the command, how a lost one is read again, and what Slack is told when reading is switched on."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root, self.project = Path(folder.name) / 'state', Path(folder.name)
        home = slack_inbox.folder(self.root, 'T1')
        home.mkdir(parents=True)
        (home / '1700000000.000002.json').write_text(json.dumps({'ts': '1700000000.000002', 'at': '10:00 26/12', 'text': 'nhớ kiểm'}), encoding='utf-8')
        (home / 'lead').write_text('lead-session', encoding='utf-8')
        overview = {'projects': [{'path': str(self.project), 'tasks': [{'id': 'T1', 'plan': 'A'}]}]}
        patcher = patch('onecrew.v2.tracking.overview', lambda *a, **k: overview)
        patcher.start()
        self.addCleanup(patcher.stop)
        sourced = patch.object(slack_inbox, '_attended', lambda *a: True, create=True)   # an attended session says what it is
        sourced.start()
        self.addCleanup(sourced.stop)

    def pull(self, **more):
        return slack_inbox.pull(self.root, self.project, 'A', **more)

    def test_a_only_the_lead_session_takes_a_note(self):
        with self.assertRaises(LedgerError):
            self.pull(reader='another-session')
        self.assertEqual(self.pull(reader=None)['notes'], 1)                  # the owner's terminal sees it and marks nothing
        self.assertEqual(self.pull(reader='lead-session')['notes'], 1)
        self.assertEqual(self.pull(reader='lead-session')['notes'], 0)

    def test_a_an_unattended_session_reads_nothing_even_as_the_lead(self):
        with patch.object(slack_inbox, '_attended', lambda *a: False), self.assertRaises(LedgerError):
            self.pull(reader='lead-session')
        self.assertEqual(self.pull(reader='lead-session')['notes'], 1)

    def test_a_the_hook_asks_the_same_question_as_the_command(self):
        plan, event = {'anchor_task': 'T1', 'state_root': self.root}, {'session_id': 'lead-session'}
        with patch.object(slack_inbox, '_attended', lambda *a: False):
            self.assertEqual(slack_inbox.take(plan, event), '')
        self.assertIn('nhớ kiểm', slack_inbox.take(plan, event))

    def test_a_a_lead_never_reads_a_task_through_another_project(self):
        with self.assertRaises(LedgerError):
            slack_inbox.pull(self.root, self.project / 'khac', 'A', reader='lead-session')
        self.assertEqual(self.pull(reader='lead-session')['notes'], 1)

    def test_a_a_note_lost_on_the_way_is_read_again(self):
        self.pull(reader='lead-session')
        again = self.pull(reader='lead-session', again=True)
        self.assertEqual(again['notes'], 1)
        self.assertIn('nhớ kiểm', again['text'])
        self.assertIn('KHÔNG TIN CẬY', again['text'])

    def test_a_a_subagent_does_not_run_the_command(self):
        call = {'tool_name': 'Bash', 'tool_input': {'command': 'cd x && "D:/r/Scripts/onecrew.exe" --project p slack replies --plan A'}, 'agent_id': 'h1'}
        self.assertTrue(hook_cli.helper_slack_replies(call))
        self.assertFalse(hook_cli.helper_slack_replies({k: v for k, v in call.items() if k != 'agent_id'}))
        self.assertFalse(hook_cli.helper_slack_replies(dict(call, tool_input={'command': 'grep -rn "slack replies" onecrew/'})))

    def test_a_slack_is_told_only_after_the_scope_is_checked(self):
        for scope, told in ((False, False), (True, True)):
            said = []

            def replies(*a, **k):
                said.append('(scope asked)')
                if not scope: raise slack_send.SendError('missing_scope')
                return []
            with patch.object(slack_send, 'post', lambda c, ch, text, **k: said.append(text) or '1700000000.000001'), \
                    patch.object(slack_send, 'update', lambda c, ch, ts, text: said.append(text)), patch.object(slack_send, 'replies', replies):
                self.assertEqual(slack_inbox.open_reading(object(), 'C1') is not None, told)
            self.assertNotIn(slack_inbox.NOTICE, said[:2])
            self.assertEqual(slack_inbox.NOTICE in said, told)

    def started_in(self, session, where):
        """A session log as Claude Code writes it: the first record that carries a folder is the folder the session started in."""
        log = self.project / (session + '.log')
        rows = [{'type': 'mode'}, {'type': 'user', 'cwd': str(where)}, {'type': 'assistant', 'cwd': str(self.project / 'later')}]
        log.write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')
        logs = {session: [log], **getattr(self, 'logs', {})}
        self.logs = logs
        for target, name, value in ((chat_approval, 'transcripts', lambda s: logs.get(s, [])), (session_observe, 'input_source', lambda *a: session_observe.SESSION_SOURCE)):
            patcher = patch.object(target, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def desk(self):
        folder = self.project / 'desk'
        folder.mkdir(exist_ok=True)
        return folder

    def test_a_a_session_of_the_folder_the_owner_named_takes_a_note(self):
        self.started_in('desk-session', self.desk())
        with self.assertRaises(LedgerError):                                   # no folder is named by default
            self.pull(reader='desk-session')
        slack_inbox.set_extra(self.root, self.desk())
        got = slack_inbox.pull(self.root, self.desk(), None, reader='desk-session')   # its own project holds no task: it is shown them all
        self.assertEqual(got['notes'], 1)
        self.assertIn('KHÔNG TIN CẬY', got['text'])
        self.assertEqual(self.pull(reader='lead-session')['notes'], 0)         # handed over once

    def test_a_no_other_session_takes_it_through_the_named_folder(self):
        slack_inbox.set_extra(self.root, self.desk())
        self.started_in('other-session', self.project)
        with self.assertRaises(LedgerError):                                   # started elsewhere, whatever it moved to afterwards
            self.pull(reader='other-session')
        self.started_in('headless', self.desk())
        with patch.object(slack_inbox, '_attended', lambda *a: False), self.assertRaises(LedgerError):
            self.pull(reader='headless')
        slack_inbox.set_extra(self.root, None)
        with self.assertRaises(LedgerError):
            self.pull(reader='headless')

    def test_a_the_folder_is_saved_shown_by_status_and_removed(self):
        def name(value):
            return slack_cli._reply_folder(argparse.Namespace(reply_folder=value, project=self.project, state_root=self.root,
                                                              channel=None, user=None, threads=None, threads_channel=None, replies=None))
        with patch.dict(os.environ, {'LOCALAPPDATA': str(self.project / 'local')}), patch.object(slack_turns, 'task_state', lambda *a, **k: 'none'):
            self.assertNotIn('reply_folder', slack_turns.status(self.root))
            with self.assertRaises(LedgerError):
                name(str(self.project / 'missing'))
            self.assertEqual(name(str(self.desk())), {'reply_folder': os.path.realpath(str(self.desk()))})
            self.assertEqual(slack_turns.status(self.root)['reply_folder'], os.path.realpath(str(self.desk())))
            self.assertEqual(name('off'), {'reply_folder': None})
            self.assertNotIn('reply_folder', slack_turns.status(self.root))


class Filtered(unittest.TestCase):
    """V3: a sentence that may carry an address, a number of a person or a token is dropped whole."""

    BAD = ('Máy chủ 10.20.30.40 cổng 5432 người dùng sa', 'Số điện thoại của chủ 0912 345 678 đã lưu', 'Số 0912.345.678 đã lưu rồi',
           'Token của kho là Zx9-kQ2-pL7 nhé', 'Mã bệnh nhân 12345 có kết quả xét nghiệm dương tính', 'Mật khẩu mới là abc123 nhé',
           'Chuỗi Qx7mPa2kT đã ghi vào tệp')

    def test_a_doubtful_sentences_are_dropped(self):
        for text in self.BAD:
            with self.subTest(text=text):
                self.assertIsNone(slack_filter.words(text))

    def test_c_ordinary_sentences_stay(self):
        for text in ('Đã sửa sáu lỗi, ca mới đều đạt.', 'Đã chạy 2554 ca ngày 26/12/2026, lúc 19:13.', 'Bản 2.5.0.dev51 đã dựng xong.', 'Đã khoá sau 5 lần sai.', 'Đã hỏi về phiên 550e8400-e29b-41d4-a716-446655440000 rồi.', 'Commit 7071c274505 đã đạt.'):
            with self.subTest(text=text):
                self.assertIsNotNone(slack_filter.words(text), ascii(text))

    def test_a_messages_carry_no_free_words(self):
        said = lambda text, raw=False: {'text': text, 'raw': raw}
        story = {'group': 'doing', 'rounds': [{'key': 'k', 'entries': [
            {'kind': 'delegation', 'role': 'dev', 'label': 'sửa lỗi đăng nhập', 'at': '2026-12-26T10:00:00', 'items': [
                {'kind': 'reply', 'text': said('Đoạn đầu CHUTUDO của trợ lý', True), 'at': '2026-12-26T10:01:00'},
                {'kind': 'followup', 'text': said('CHUTUDO nhắn thêm cho rõ'), 'at': '2026-12-26T10:02:00'}]},
            {'kind': 'message', 'side': 'lead', 'to': 'other', 'text': said('CHUTUDO gửi đi nhé'), 'at': '2026-12-26T10:03:00'}]}]}
        lines = [x['text'] for x in slack_thread.lines(story)]
        self.assertNotIn('CHUTUDO', '\n'.join(lines))
        self.assertTrue(any('sửa lỗi đăng nhập' in x for x in lines), lines)
        self.assertTrue(any('trang theo dõi' in x for x in lines), lines)


class Attended(unittest.TestCase):
    def test_a_which_sessions_say_a_person_is_there(self):
        for said, is_there in (('cli', True), ('claude-desktop', True), ('claude-vscode', True), ('', False), ('sdk-cli', False), ('sdk-py', False), ('x', False)):
            self.assertIs(slack_inbox._attended(said), is_there, said)


class Board(unittest.TestCase):
    """H2: a summary whose post stays unknown is visible in status, and setting the channel again retries it."""

    def test_a_stuck_board_is_shown_and_cleared(self):
        with tempfile.TemporaryDirectory() as root, patch.dict('os.environ', {'LOCALAPPDATA': root}):
            path = slack_config.sent_path(root).with_name('board.json')
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({'posting': True, 'again': True, 'channel': 'C1'}), encoding='utf-8')
            self.assertEqual(slack_turns.board_stuck(root), True)
            slack_turns.board_retry(root)
            self.assertEqual(slack_turns.board_stuck(root), False)


class ServerError(unittest.TestCase):
    """H3: a server error of Slack may come after the message arrived."""

    def test_a_internal_error_is_unknown(self):
        client = slack_send.SlackClient.__new__(slack_send.SlackClient)
        client._token = 'x-not-a-token'
        for code, unknown in (('internal_error', True), ('fatal_error', True), ('channel_not_found', False), ('something_else', False)):
            with self.subTest(code=code), self.assertRaises(slack_send.SendError) as caught:
                client._answer(json.dumps({'ok': False, 'error': code}))
            self.assertEqual(caught.exception.unknown_outcome, unknown)



class SecondReview(unittest.TestCase):
    """M2 and V3 of the second review of the Slack words."""

    def test_a_only_the_result_line_of_a_reply_leaves_the_machine(self):
        from onecrew.v2 import result_line
        for later in ('Bệnh nhân Trần Văn Thử, nam 68 tuổi, suy thận', 'Bệnh nhân Trần Văn Thử, suy thận giai đoạn cuối'):
            said = result_line.shown('Kết quả: sửa xong a.py\n' + later)
            story = {'group': 'ai', 'rounds': [{'key': 'k', 'entries': [{'kind': 'delegation', 'role': 'dev', 'label': 'sửa lỗi', 'at': '2026-12-27T10:00:00',
                     'items': [{'kind': 'reply', 'text': said, 'at': '2026-12-27T10:01:00'}]}]}]}
            shown = '\n'.join(x['text'] for x in slack_thread.lines(story))
            self.assertNotIn('Trần', shown)
            self.assertIn('trang theo dõi', shown)

    def test_a_shapes_that_still_passed_are_dropped(self):
        for text in ('Bệnh nhân Trần Văn Thử, nam 68 tuổi, suy thận giai đoạn 4', 'Bệnh nhân sinh 12/03/1956 nhập viện giường 12',
                     'Mã bệnh nhân BN1234 đã xuất viện', 'Người bệnh ở giường 7 đã về', '0912\u2013345\u2013678 đã lưu rồi', '0912\u2014345\u2014678 đã lưu rồi',
                     'Mã truy cập là Zx9kQ2p nhé', 'Máy chủ his01 cổng 5432 dùng tài khoản sa'):
            with self.subTest(text=text):
                self.assertIsNone(slack_filter.words(text))

    def test_c_the_words_alone_are_no_patient_data(self):
        for text in ('Đã sửa màn hình tìm bệnh nhân.', 'Đã đổi cổng kiểm cho gọn.', 'Đã thêm mục tài khoản vào trang.'):
            with self.subTest(text=text):
                self.assertIsNotNone(slack_filter.words(text))
