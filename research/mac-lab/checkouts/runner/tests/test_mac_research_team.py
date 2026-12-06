"""Public Mac runner entry points; provider replies are fixtures in this suite."""
import hashlib
import importlib
import json
from unittest.mock import patch

from onecrew.control import migrate
from onecrew.ledger import LedgerError
from onecrew.owned_intake import submit
from tests.v2_fixture import Fixture


class ResearchTeam(Fixture):
    def setUp(self):
        super().setUp()
        self.assertIsNotNone(importlib.util.find_spec('onecrew.v2.team_runner'), 'Missing team executor')
        self.runtime = importlib.import_module('onecrew.v2.team_runner')
        migrate(self.ledger)
        self.packet = self.root/'revisions/v2'
        self.source = self.save(self.root,'corpus/notes.md','Tám hộp.\n')
        self.files = {'sources.json': self.save(self.root,'sources.json',[dict(path='corpus/notes.md',sha256=self.source,
                        bytes=len('Tám hộp.\n'.encode()))])}
        for name,value in {'CLAUDE.md':'Tổng hợp.', 'onecrew-context.md':'Bài thử.',
                           '.claude/agents/doc.md':'Kiểm số lượng.', '.claude/agents/soat.md':'Soát bản cuối.',
                           'batches.json':[dict(id='A',role='doc',input_bytes=len('Tám hộp.\n'.encode()),parts=[['corpus/notes.md',1,1]])]}.items():
            self.files[name]=self.save(self.packet,name,value)
        self.sha=self.save(self.packet,'team-plan.json',dict(revision=2,roles=['doc','soat'],files=self.files))
        self.addCleanup(patch.stopall)
        patch('onecrew.v2.team_capacity.window',return_value=272000).start()
        patch('onecrew.v2.team_runner.shutil.which',return_value='/codex').start()

    @staticmethod
    def save(base,name,obj):
        path=base/name
        path.parent.mkdir(parents=True,exist_ok=True)
        raw=(obj if isinstance(obj,str) else json.dumps(obj,ensure_ascii=False)).encode()
        path.write_bytes(raw)
        return hashlib.sha256(raw).hexdigest()

    def task(self, authorized=True):
        contract=dict(schema_version=1,goal='Đếm số hộp.',scope=dict(repository='.',paths=['corpus','revisions']),
            acceptance=[self.runtime.dispatch_clause(self.sha) if authorized else 'Trình phân công trước khi chạy.'],
            preserve=['Giữ nguồn.'],authority=dict(edit=False,commands=False,local_branches=[],apply_to_project=False,edit_tests=False),
            authorized_by=dict(source='test',reference='fixture'))
        return submit(self.ledger,None,'fixture-team',mode='work',provider='codex',model='mock',contract=contract)['id']

    def test_reopen_after_final_without_new_calls(self):
        task=self.task()
        replies=['Có tám hộp.',json.dumps(dict(report='Tám hộp.',citations=[dict(batch='A',point='Tám hộp.',quote='tám hộp')],unused={})),
                 json.dumps(dict(sha256=hashlib.sha256('Tám hộp.'.encode()).hexdigest(),verdict='PASS',note='Đúng.'))]
        with patch('onecrew.v2.team_transport.call',side_effect=[dict(answer=x,usage={},turns=1) for x in replies]) as call:
            record=self.runtime.execute(self.ledger,task,'revisions/v2')
            self.assertEqual(self.runtime.execute(self.ledger,task,'revisions/v2'),record)
            self.assertEqual(self.runtime.job_output(self.ledger,task)['report'],'Tám hộp.')
            self.assertEqual(call.call_count,3)
            self.assertEqual(self.ledger.task(task)['budget']['used_calls'],3)

    def test_no_authority_and_changed_source_stop_before_call(self):
        task=self.task(False)
        with patch('onecrew.v2.team_transport.call') as call:
            with self.assertRaisesRegex(LedgerError,'quyền'):
                self.runtime.execute(self.ledger,task,'revisions/v2')
            self.save(self.root,'corpus/notes.md','Chín hộp.')
            with self.assertRaisesRegex(LedgerError,'Nguồn đã đổi'):
                self.runtime.execute(self.ledger,task,'revisions/v2')
            call.assert_not_called()
            self.assertEqual(self.ledger.task(task)['budget']['used_calls'],0)

    def test_unknown_attempt_is_never_launched_again(self):
        task=self.task()
        with patch('onecrew.v2.team_transport.call',side_effect=OSError('lost')) as call:
            with self.assertRaises(OSError):
                self.runtime.execute(self.ledger,task,'revisions/v2')
            with self.assertRaisesRegex(LedgerError,'đối soát'):
                self.runtime.execute(self.ledger,task,'revisions/v2')
            self.assertEqual(call.call_count,1)
            self.assertEqual(self.ledger.task(task)['budget']['used_calls'],1)

    def test_resolve_source_lines_without_changing_raw_reply(self):
        sources = {'a.md': ['again\n', 'outside\n', 'unique unique\n', 'again\n']}
        parts = [['a.md', 1, 1], ['a.md', 3, 4]]
        raw = [['a.md', 50, 'unique'], ['a.md', 4, 'again']]
        expected = json.loads(json.dumps(raw))
        checked, changes = self.runtime.resolve_citations(sources, parts, raw)
        self.assertEqual(checked, [['a.md', 3, 'unique'], ['a.md', 4, 'again']])
        self.assertEqual(changes, [dict(index=0, reported=50, resolved=3)])
        self.assertEqual(raw, expected)

    def test_refuse_ambiguous_unassigned_or_invalid_citations(self):
        sources = {'a': ['same', 'beyond', 'same'], 'b': ['other']}
        parts = [['a', 1, 1], ['a', 3, 3]]
        for row in (['a', 2, 'same'], ['a', 2, 'beyond'], ['b', 1, 'other'], ['a', 1, 'other'],
                    ['a', True, 'same'], ['a', 1, ''], ['a', 1, 'same\n'], ['a', 1]):
            with self.subTest(row=row), self.assertRaises(LedgerError):
                self.runtime.resolve_citations(sources, parts, [row])

    def test_restore_verbatim_markdown_bullet_and_retain_original(self):
        original = '* [Web] Confirm before rewind'
        source = r'* \[Web] Confirm before rewind'
        rows = [['notes', 1, original]]
        checked, changes = self.runtime.resolve_citations({'notes': ['other', source]}, [['notes', 1, 2]], rows)
        self.assertEqual(checked, [['notes', 2, source]])
        self.assertEqual(rows, [['notes', 1, original]])
        self.assertEqual(changes, [dict(index=0, reported=1, resolved=2, reported_quote=original, source_quote=source)])
        for lines, end in (([source, source], 2), (['other', source], 1),
                           (['other', source.replace('before', 'after')], 2)):
            with self.subTest(lines=lines, end=end), self.assertRaises(LedgerError):
                self.runtime.resolve_citations({'notes': lines}, [['notes', 1, end]], rows)

    def test_only_repair_unescaped_whitespace_in_json(self):
        from onecrew.v2.team_recovery import decode
        self.assertEqual(decode('{"note":"one\ntwo"}'), {'note': 'one\ntwo'})
        for bad in ('{"note":"x\x00y"}', '{"note":"x"', '{"note":"x\ny",}'):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                decode(bad)

    def test_markdown_restore_never_invents_a_source_or_discards_negation(self):
        source = '* **Before you confirm**: check the host and folder.'
        quote = 'Before you confirm, check the host and folder.'
        lines = {'notes': [source]}
        checked, changes = self.runtime.resolve_citations(lines, [['notes', 1, 1]], [['notes', 8, quote]])
        self.assertEqual(checked, [['notes', 1, source]])
        self.assertEqual(changes[0]['reported_quote'], quote)
        for bad, rows in ((quote, [source, source]), (quote.replace('check', 'do not check'), [source]),
                          ('[link](wrong)', ['[link](right)'])):
            with self.assertRaises(LedgerError):
                self.runtime.resolve_citations({'notes':rows}, [['notes', 1, len(rows)]], [['notes', 8, bad]])

    def test_bad_handoff_repaired_once_then_reused_with_source_and_budget_intact(self):
        from onecrew.v2.team_capacity import DATA
        import re
        path = 'corpus/notes.md'
        lines = ['Desktop shows an approval prompt.\n', 'The report shows the final result.\n']
        content = ''.join(lines).encode()
        self.source = self.save(self.root, path, content.decode())
        self.files['sources.json'] = self.save(self.root, 'sources.json', [
            dict(path=path, sha256=self.source, bytes=len(content))])
        self.files['batches.json'] = self.save(self.packet, 'batches.json', [
            dict(id=ident, role='doc', input_bytes=len(line.encode()), parts=[[path,n,n]])
            for n,(ident,line) in enumerate(zip(('A','B'),lines),1)])
        self.sha = self.save(self.packet,'team-plan.json',dict(revision=2,roles=['doc','soat'],files=self.files))
        task = self.task()
        responses = []
        def respond(model,prompt,timeout):
            data = json.loads(prompt.split(DATA,1)[1])
            if not responses:
                answer = '{"answer":'
            elif 'parts' in data:
                part = data['parts'][0]
                n, ident = re.match(r'^\[(\d+) (@[a-f0-9]+)\]',part['text']).groups()
                self.assertEqual(part['text'].split('] ',1)[1], lines[int(n)-1])
                answer = json.dumps(dict(answer='Đã đọc.', coverage=[[path,int(n),int(n),'đủ']],
                                         evidence=[[path,int(n),ident]]))
            elif 'anchors' in data or 'source_index' in data:
                answer = json.dumps(dict(sections=[dict(text='Kết quả.',uses=['A#1','B#1'])], unused={}))
            elif 'sha256' in data:
                answer = json.dumps(dict(sha256=data['sha256'],verdict='PASS',note='Checked.'))
            else:
                answer = 'Tổng hợp hai nguồn.'
            responses.append(answer)
            return dict(answer=answer,turns=1,usage={})
        with patch('onecrew.v2.team_transport.call', side_effect=respond):
            result = self.runtime.execute(self.ledger,task,'revisions/v2')
            self.assertEqual(result,self.runtime.execute(self.ledger,task,'revisions/v2'))
        self.assertEqual(len(responses),6)
        self.assertEqual(self.ledger.task(task)['budget']['used_calls'],6)
        self.assertEqual(result['reading']['A']['evidence'],[[path,1,lines[0].strip()]])
        self.assertEqual(result['handoffs'][0]['original_reply'],hashlib.sha256(responses[0].encode()).hexdigest())
        self.assertEqual(result['handoffs'][0]['repair'],'repair-A-1')

    def test_source_ids_require_corroboration_and_partial_results_keep_only_verified_lines(self):
        from onecrew.v2.team_recovery import checked_reader, partial_reader
        packet = {'sources': {'a': ['One verified sentence.'], 'b': ['Other evidence.']}}
        batch = {'parts': [['a', 1, 1], ['b', 1, 1]]}
        anchors = {'@0123456789ab': ('a', 1, 'One verified sentence.')}
        coverage = [[*r,'đủ'] for r in batch['parts']]
        def reply(rows):
            return json.dumps(dict(answer='Original unverified interpretation.',coverage=coverage,evidence=rows))
        for row in (['a',1,'0123456789ab'],['b',1,'@0123456789ab'],['a',1,'@0123456789ac']):
            _, evidence, _ = checked_reader(reply([row]),packet,batch,self.runtime.resolve_citations,anchors)
            self.assertEqual(evidence, [['a',1,'One verified sentence.']])
        for row in (['outside',1,'@0123456789ab'],['b',2,'@0123456789ab'],['a',1,'@0022456789ab']):
            with self.assertRaises(LedgerError):
                checked_reader(reply([row]),packet,batch,self.runtime.resolve_citations,anchors)
        original = reply([['a',1,'@0123456789ab'],['b',1,'Not in the source.']])
        read,evidence,_ = partial_reader(original,packet,batch,self.runtime.resolve_citations,anchors,
                                         'Incorrect quote.')
        self.assertEqual(read['coverage'],[['a',1,1,'đủ'],['b',1,1,'một phần']])
        self.assertEqual(evidence,[['a',1,'One verified sentence.']])
        self.assertNotIn('Original unverified interpretation.',read['answer'])
