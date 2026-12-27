"""KIROLOI46: a kiro `runError` keeps kiro's words and an account limit is quota_exhausted (the ladder then changes the model inside the SAME role); a model
never reviews its own work (plan reviewer, advisor, and a read role of `engine-role run` over a patch this plan kept), also when its id names no vendor, and
a model of no known vendor is never called another vendor.

The user's path: the real CLI (`engine-role run|next`, `plan advise`) in a child process and `verdict.run`, with a fake kiro reached only through
ONECREW_KIRO_CLI. The InvalidModelError event is the shape kiro-cli 3.13.0 really sent; the two usage-limit error types were read in its code, not seen live."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from onecrew.ledger import Ledger, LedgerError
from onecrew.v2 import engine_role, exchange, plan as plans, providers, verdict
from onecrew.v2.verifiers import reviewer
from tests import test_mohinh45b as mh
from test_wf_rp_providers import ProviderFixture, reviewer_answer, row

FB = ['qwen3-coder', 'glm-5']
KWF = {'name': 'kiro-w', 'description': 'd', 'prompt': 'p', 'engine': 'kiro', 'model': 'grok-4.7', 'fallback_models': FB}
ASK = 'onecrew-viec: t-1\nsua a.txt'
BAD_MODEL = "The model 'glm-99' is not available. Please select a different model and try again. (Request ID: x) (code -32000)"


def run_error(kind, message): return {'type': 'runError', 'data': {'sessionId': 's', 'stage': 'prompt', 'message': message, 'errorType': kind, 'retryErrorType': 'CLIENT_ERROR'}}


CHUNK = {'type': 'sessionUpdate', 'data': {'update': {'sessionUpdate': 'agent_message_chunk', 'content': {'type': 'text', 'text': mh.GOODW}}}}
DONE = {'type': 'runFinished', 'data': {'status': 'success', 'finalTextTruncated': False}}
FAKE = r'''import json, sys
from pathlib import Path
here = Path(__file__).parent
if '--version' in sys.argv: print('fake'); sys.exit(0)
spec = json.loads((here / 'spec.json').read_text(encoding='utf-8'))
with open(here / 'asked.txt', 'a') as log: log.write('x')
for event in spec['events']: print(json.dumps(event))
sys.exit(spec['code'])
'''


class EngineRoleTests(unittest.TestCase):
    def setUp(self):
        keep = patch.object(mh, 'KW', KWF); keep.start(); self.addCleanup(keep.stop)
        self.lab = mh.Lab()
        self.addCleanup(self.lab.close)
        (self.lab.fakes / 'fake_cli.py').write_text(FAKE, encoding='utf-8')
        self.assertIn('fake_cli.py', self.lab.env['ONECREW_KIRO_CLI'])        # every child process reaches the fake only, never a real model

    def says(self, *events, code=1):
        (self.lab.fakes / 'spec.json').write_text(json.dumps({'events': list(events), 'code': code}), encoding='utf-8')

    def run_role(self):
        _, out, tail = self.lab.run('engine-role', 'run', 'P1', '--role', 'kiro-w', '--ask', ASK, '--files', 'a.txt')
        self.assertIn('status', out, tail)
        return out

    def step(self):
        rc, out, tail = self.lab.run('engine-role', 'next', 'P1', '--task', 't-1')
        self.assertEqual(rc, 0, tail)
        return out.get('step'), out.get('role'), out.get('model')

    def usage_limit(self, kind, message):
        self.says(run_error(kind, message))
        out = self.run_role()
        self.assertEqual(out['status'], 'quota', out['report'])
        self.assertIn(message, out['report'])
        self.assertEqual(self.step(), ('switch', 'kiro-w', 'qwen3-coder'))

    def test_usage_limit_error_changes_the_model_inside_the_role(self):
        self.usage_limit('UsageLimitReachedError', "You've reached your monthly usage limit.")

    def test_overage_limit_error_changes_the_model_inside_the_role(self):
        self.usage_limit('OverageLimitReachedError', "You've reached your overage limit.")

    def test_a_usage_limit_told_only_in_words_is_quota_too(self):
        self.says(run_error('SomeOtherError', 'You are out of credits.'))
        self.assertEqual(self.run_role()['status'], 'quota')

    def test_a_refused_model_keeps_kiros_words_and_is_not_quota(self):
        self.says(run_error('InvalidModelError', BAD_MODEL))
        out = self.run_role()
        self.assertEqual(out['status'], 'model_refused', out['report'])
        self.assertIn('InvalidModelError', out['report'])
        self.assertIn("The model 'glm-99' is not available", out['report'])
        step = self.step()[0]
        self.assertEqual(step, 'report')
        print('\nTHAY ten-sai|trang thai %s, buoc tiep %s, cau cua Kiro: %s' % (out['status'], step, ' '.join(out['report'].split())[:160]))

    def test_busy_is_not_a_usage_limit(self):
        self.says(run_error('ModelThrottleError', 'The model is experiencing high traffic. Try again.'))
        out = self.run_role()
        self.assertEqual(out['status'], 'error', out['report'])
        self.assertIn('high traffic', out['report'])

    def test_a_run_error_is_never_a_pass_even_with_a_successful_end(self):
        for events in ((CHUNK, run_error('InternalError', 'boom'), DONE), (CHUNK, DONE, run_error('InternalError', 'boom'))):
            self.says(*events, code=0)
            out = self.run_role()
            self.assertEqual(out['status'], 'error', out['report'])
            self.assertNotIn('patch', out)

    def advise(self, name, author, model):
        self.says(CHUNK, DONE, code=0)
        with self.lab.ledger.transaction() as conn: known = plans.derive(self.lab.ledger, conn, name)
        if known is None:
            raw = mh.sourced(mh.plan_json(), decisions=[mh.DECISION])
            plans.propose(self.lab.ledger, name, raw, author)
        before = len(self.lab.events())
        rc, out, tail = self.lab.run('plan', 'advise', name, '--provider', 'kiro', '--model', model)
        asked = (self.lab.fakes / 'asked.txt').exists()
        return rc, tail, [p for k, p in self.lab.events()[before:] if k == 'plan.advised'], asked

    def test_plan_advise_refuses_the_authors_own_model_of_no_known_vendor(self):
        for name, author, model in (('A1', 'grok-4.7', 'grok-4.7'), ('A2', 'glm-5', 'GLM-5'), ('A3', 'qwen3-coder-next', 'qwen3.coder.next'), ('A5', 'kiro-grok-4.7', 'grok-4.7'), ('A6', 'm-9', 'm-9')):
            with self.subTest(author):
                rc, tail, advised, asked = self.advise(name, author, model)
                self.assertEqual((rc != 0, advised, asked), (True, [], False), tail)
                self.assertIn('would be the author', tail)

    def test_plan_advise_by_another_unknown_model_is_not_called_another_vendor(self):
        rc, tail, advised, asked = self.advise('A4', 'm-9', 'glm-5')          # DUYETMUC47 knows grok and glm; m-9 says no maker
        self.assertEqual(([p['independence'] for p in advised], asked), (['unknown_author_vendor'], True), tail)
        print('\nTHAY khac-hang|m-9 viet ke hoach, glm-5 soat: OneCrew ghi muc %s, khong ghi cross_vendor' % advised[0]['independence'])


KRF = {'name': 'kiro-r', 'description': 'd', 'prompt': 'p', 'engine': 'kiro', 'model': 'grok-4.7', 'tools': ['Read'], 'fallback_models': ['glm-5']}


class ReadRoleTests(unittest.TestCase):
    """The write role kiro-w (grok-4.7) leaves a patch of a.txt; the read role kiro-r runs grok-4.7 too."""
    def setUp(self):
        for name, value in (('KW', KWF), ('KR', KRF)):
            keep = patch.object(mh, name, value); keep.start(); self.addCleanup(keep.stop)
        self.lab = mh.Lab()
        self.addCleanup(self.lab.close)
        (self.lab.fakes / 'fake_cli.py').write_text(FAKE, encoding='utf-8')
        self.assertIn('fake_cli.py', self.lab.env['ONECREW_KIRO_CLI'])        # every child process reaches the fake only, never a real model
        (self.lab.fakes / 'spec.json').write_text(json.dumps({'events': [CHUNK, DONE], 'code': 0}), encoding='utf-8')

    def write(self, *tail):
        rc, out, said = self.lab.run('engine-role', 'run', 'P1', '--role', 'kiro-w', '--ask', ASK, '--files', 'a.txt', *tail)
        self.assertEqual(rc, 0, said)
        return out['patch_file']

    def read(self, *tail):
        before = len(self.lab.events()), (self.lab.fakes / 'asked.txt').read_text()
        rc, out, said = self.lab.run('engine-role', 'run', 'P1', '--role', 'kiro-r', '--ask', 'soat', *tail)
        return rc, out, said, before == (len(self.lab.events()), (self.lab.fakes / 'asked.txt').read_text())

    def refused(self, *tail):
        rc, out, said, untouched = self.read(*tail)
        self.assertEqual((rc, untouched), (2, True), said)
        self.assertIn('would be the author', out.get('error', ''))
        return out['error']

    def test_the_model_that_wrote_a_patch_cannot_review_it(self):
        kept = self.write()
        print('\nTHAY tu-soat|' + ' '.join(self.refused('--diff-file', kept).split())[:200])
        self.refused('--files', 'a.txt')
        (self.lab.root / 'a.txt').write_bytes(b'two\n')
        self.refused('--base', 'HEAD')

    def test_another_model_of_the_role_or_other_files_are_reviewed(self):
        kept = self.write()
        for tail in (('--diff-file', kept, '--fallback', '1'), ('--files', 'b.py'), ()):
            rc, out, said, _ = self.read(*tail)
            self.assertEqual(rc, 0, said)

    def test_a_diff_of_another_shape_is_refused_to_the_writer_and_read_by_another_model(self):
        self.write()
        given = self.lab.base / 'given.diff'
        for text in ('diff --git a/a.txt b/a.txt\nold mode 100644\nnew mode 100755\n', 'Binary files a/a.txt and b/a.txt differ\n', '@@ -1 +1 @@\n-one\n+two\n'):
            given.write_bytes(text.encode('utf-8'))
            self.refused('--diff-file', str(given))
            rc, out, said, _ = self.read('--diff-file', str(given), '--fallback', '1')
            self.assertEqual(rc, 0, said)
        given.write_bytes(b'diff --git a/b.py b/b.py\nold mode 100644\nnew mode 100755\n')
        rc, out, said, _ = self.read('--diff-file', str(given))
        self.assertEqual(rc, 0, said)

    def test_the_model_counted_is_the_one_that_wrote(self):
        kept = self.write('--fallback', '2')                                  # glm-5 wrote
        rc, out, said, _ = self.read('--diff-file', kept)                     # grok-4.7 reads
        self.assertEqual(rc, 0, said)
        self.refused('--diff-file', kept, '--fallback', '1')                  # glm-5 reads


class ReviewerTests(ProviderFixture):
    def test_a_reviewer_of_the_authors_own_unknown_model_costs_no_call(self):
        self.start_review('kiro', 'grok-4.7', 'grok-4.7')
        self.reply(reviewer_answer(row('R1'), row('R2')))
        try:
            verdict.run(self.ledger, 'P1', 'M1', self.root)
        except LedgerError as refusal:
            self.assertIn('would be the author', str(refusal))
        else:
            self.fail('the author reviewed its own work')
        self.assertEqual(self.calls(), [])
        self.assertNotIn('verdict.recorded', self.kinds())

    def test_a_reviewer_that_hits_a_usage_limit_is_inconclusive_with_the_reason(self):
        self.start_review('kiro', 'gpt-5.6-sol')
        script = self.fake / 'limit.py'
        script.write_text('import json\nprint(json.dumps(%r))\nraise SystemExit(1)\n' % run_error('OverageLimitReachedError', "You've reached your overage limit."), encoding='utf-8')
        import os, sys
        with patch.dict(os.environ, {providers.CLI_ENV['kiro']: json.dumps([sys.executable, str(script)])}):
            verdict.run(self.ledger, 'P1', 'M1', self.root)
        recorded, receipt = self.review_receipt()
        self.assertEqual(recorded['result'], 'inconclusive')
        self.assertIn('quota_exhausted', json.dumps([recorded, receipt], ensure_ascii=False))


class ParseAndIndependenceTests(unittest.TestCase):
    """Pure rules: no ledger, no process, no approval."""

    def parse(self, *events):
        return providers.parse_kiro(''.join(json.dumps(event) + '\n' for event in events))

    def test_run_error_keeps_kiros_words(self):
        self.assertEqual(self.parse(CHUNK, run_error('InvalidModelError', BAD_MODEL), DONE)[::2], ('', 'model_refused: kiro refused the model (InvalidModelError): ' + BAD_MODEL))
        self.assertEqual(self.parse({'type': 'runError'})[::2], ('', 'kiro run failed (no error type): no message'))
        self.assertEqual(self.parse({'type': 'runError', 'data': 'x'}, DONE)[0], '')
        self.assertTrue(self.parse(run_error('Other', 'x' * 900 + ' END'))[2].endswith(' END'))
        self.assertTrue(self.parse(run_error('UsageLimitReachedError', 'x' * 900 + ' END'))[2].endswith(' END'))

    def test_only_an_account_limit_is_quota(self):
        for event in (run_error('UsageLimitReachedError', 'a'), run_error('OverageLimitReachedError', 'b'), run_error('Other', 'You are out of credits.')):
            self.assertEqual(providers.error_kind(self.parse(event)[2]), 'quota_exhausted', event)
        self.assertEqual(providers.error_kind(self.parse(run_error('InvalidModelError', 'high traffic'))[2]), 'model_refused')
        for kind in ('ModelThrottleError', 'ThrottlingException'):
            self.assertEqual(providers.error_kind(self.parse(run_error(kind, 'high traffic'))[2]), 'provider_unavailable', kind)

    def test_the_authors_own_model_is_refused_whatever_its_vendor(self):
        for author, author_model, model in (('lead', 'grok-4.7', 'GROK-4.7'), ('grok-4.7', None, 'grok-4.7'), ('Kiro-glm-5', None, 'glm-5')):
            with self.assertRaisesRegex(LedgerError, 'would be the author'):
                providers.independence(author, author_model, 'kiro', model)
        # DUYETMUC47: grok is xai and glm is zhipu now; a model id that says no maker is still never "another vendor"
        self.assertEqual(providers.independence('lead', 'grok-4.7', 'kiro', 'glm-5')['level'], 'cross_vendor')
        self.assertEqual(providers.independence('lead', 'grok-4.7', 'kiro', 'grok-4.5')['level'], 'same_vendor_other_model')
        self.assertEqual(providers.independence('lead', 'm-9', 'kiro', 'glm-5')['level'], 'unknown_author_vendor')

    def test_an_unknown_reviewer_of_a_known_author_is_not_recorded_as_another_vendor(self):
        level = reviewer.check_independence({'author': 'claude', 'author_model': 'claude-opus-5-5'}, {'provider': 'kiro', 'model': 'm-9'})['level']
        self.assertEqual(level, 'unknown_author_vendor')


class KeptPatchTests(unittest.TestCase):
    """The rule of the read role on its own: a proposed plan in a temporary ledger and one kept-patch row; no engine, no approval."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        root, state = Path(temp.name) / 'project', Path(temp.name) / 'state'
        root.mkdir()
        self.ledger = Ledger(root, state)
        plans.propose(self.ledger, 'P1', mh.sourced(mh.plan_json(), decisions=[mh.DECISION]), mh.AUTHOR)
        with self.ledger.transaction() as conn: self.task = plans.derive(self.ledger, conn, 'P1')['task_id']
        party = {'role': 'subagent', 'id': 'kiro-w', 'name': 'kiro-w'}
        exchange.record(self.ledger, self.task, exchange.Writer('engine_role', vendor='kiro', token_unit='tokens', whole=True), {
            'session': 'engine-role:P1', 'direction': 'return', 'from': party, 'to': engine_role.LEAD, 'keys': ['engine-role:c1'], 'text': 'ok', 'label': 'l',
            'model': 'grok-4.7', 'host': {'status': 'ok', 'patch': 'p'}, 'once': ['c1', 'return']})
        self.patch_file = state / 'engine-role' / 'P1' / 'c1.patch'
        self.patch_file.parent.mkdir(parents=True)
        self.patch_file.write_bytes(mh.DIFF.encode('utf-8'))

    def check(self, model, asked):
        engine_role._refuse_own_work(self.ledger, 'P1', self.task, model, asked)

    def test_only_the_writing_model_is_refused_for_the_files_it_wrote(self):
        with self.assertRaisesRegex(LedgerError, 'would be the author'):
            self.check('GROK-4.7', {'a.txt', 'b.py'})
        self.check('glm-5', {'a.txt'})
        self.check('grok-4.7', {'b.py'})
        self.check('grok-4.7', set())

    def test_a_kept_patch_that_is_gone_counts_as_touching(self):
        self.patch_file.unlink()
        with self.assertRaisesRegex(LedgerError, 'would be the author'):
            self.check('grok-4.7', {'b.py'})

    def test_the_paths_a_diff_names(self):
        renamed = 'diff --git a/x b/y\nrename from x\nrename to y\n'
        self.assertEqual(engine_role._touched(renamed + mh.DIFF)[0] - {'a/a.txt', 'b/a.txt'}, {'x', 'y', 'a.txt'})
        self.assertEqual(engine_role._touched('--- /dev/null\n+++ b/new.py\t2026\n@@ -0,0 +1 @@\n+--- a/no\n')[0] - {'b/new.py'}, {'new.py'})
        utf16 = ('diff --git a/a.txt b/a.txt\r\n' + mh.DIFF).encode('utf-16').decode('utf-8', 'replace')
        self.assertEqual((engine_role._touched(utf16)[0] - {'a/a.txt', 'b/a.txt'}, engine_role._touched(utf16)[1]), ({'a.txt'}, False))

    def test_a_diff_whose_paths_cannot_be_read_is_refused_to_the_writer_only(self):
        with self.assertRaisesRegex(LedgerError, 'would be the author.*cannot|would be the author.*can be read'):
            engine_role._refuse_own_work(self.ledger, 'P1', self.task, 'grok-4.7', set(), True)
        engine_role._refuse_own_work(self.ledger, 'P1', self.task, 'glm-5', {'a.txt'}, True)
        with self.assertRaisesRegex(LedgerError, 'would be the author'):
            self.check('grok-4.7', {'A.TXT'})


class DiffShapeTests(unittest.TestCase):
    """Every shape of diff names its files, or is told apart as unreadable. Pure text, and diffs real git writes."""

    def test_header_shapes(self):
        g = 'diff --git a/a.txt b/a.txt\n'
        cases = {
            'mode only': g + 'old mode 100644\nnew mode 100755\n',
            'empty file added': g + 'new file mode 100644\nindex 0000000..e69de29\n',
            'empty file deleted': g + 'deleted file mode 100644\nindex e69de29..0000000\n',
            'binary patch': g + 'index 1..2 100644\nGIT binary patch\nliteral 3\nKcmZ\n\n',
            'binary differ': 'Binary files a/a.txt and b/a.txt differ\n',
            'binary new': 'Binary files /dev/null and b/a.txt differ\n',
            'crlf': (g + 'old mode 100644\nnew mode 100755\n').replace('\n', '\r\n'),
            'no prefix': 'diff --git a.txt a.txt\nold mode 100644\nnew mode 100755\n',
            'mnemonic prefix': 'diff --git c/a.txt w/a.txt\nold mode 100644\nnew mode 100755\n',
            'long prefix': 'diff --git old/a.txt new/a.txt\nold mode 100644\nnew mode 100755\n',
            'plain diff -u': '--- a.txt 2026-01-01 10:00:00\n+++ a.txt 2026-01-02 10:00:00\n@@ -1 +1 @@\n-one\n+two\n',
            'merge': 'diff --cc a.txt\nindex 1,2..3\n--- a/a.txt\n+++ b/a.txt\n@@@ -1,1 -1,1 +1,1 @@@\n--- a/no\n++b\n',
            'hunk lookalikes': g + '--- a/a.txt\n+++ b/a.txt\n@@ -1,2 +1,2 @@\n--- a/no\n+++ b/no\n x\n',
        }
        for name, text in cases.items():
            with self.subTest(name):
                found, blind = engine_role._touched(text)
                self.assertEqual((found & {'a.txt', 'no', 'a/no', 'b/no'}, blind), ({'a.txt'}, False), found)

    def test_renames_copies_spaces_quotes_and_several_commits(self):
        quoted = '"a/t\\303\\240i li\\341\\273\\207u.txt"'
        both = 'diff --git ' + quoted + ' ' + quoted.replace('"a/', '"b/') + '\nold mode 100644\nnew mode 100755\n'
        self.assertEqual(engine_role._touched(both), ({'tài liệu.txt'}, False))
        self.assertIn('my file.txt', engine_role._touched('diff --git a/my file.txt b/my file.txt\nold mode 100644\n')[0])
        for verb in ('rename', 'copy'):
            found, blind = engine_role._touched(f'diff --git a/old name b/new name\nsimilarity index 100%\n{verb} from old name\n{verb} to new name\n')
            self.assertEqual((found >= {'old name', 'new name'}, blind), (True, False), found)
        mails = ''.join(f'From 0 Mon\nSubject: [PATCH] {n}\n\n@@ -1,9 +1,9 @@ said in words\n---\n 1 file changed\n\ndiff --git a/{n} b/{n}\n--- a/{n}\n+++ b/{n}\n'
                        '@@ -1 +1 @@\n-one\n+two\n-- \n2.43.0\n' for n in ('a.txt', 'b.py'))
        self.assertEqual(engine_role._touched(mails)[0] & {'a.txt', 'b.py'}, {'a.txt', 'b.py'})
        long_count = '--- a/x\n+++ b/x\n@@ -1,9 +1,9 @@\n-one\n+two\n--- a/a.txt\n+++ b/a.txt\n@@ -1 +1 @@\n-one\n+two\n'
        self.assertTrue(engine_role._touched(long_count)[1])
        self.assertTrue(engine_role._touched(long_count.replace('1,9', '1,2'))[1])
        glued = '--- a/x\n+++ b/x\n@@@ -1,1 -1,1 +1,1 @@@\n++b\n' + mh.DIFF
        self.assertTrue(engine_role._touched(glued)[1])
        self.assertIn('a.txt', engine_role._touched(mh.DIFF + '\ufeffdiff --git a/a.txt b/a.txt\nold mode 100644\n')[0])

    def test_content_without_a_readable_path_is_not_taken_as_touching_nothing(self):
        for text in ('@@ -1 +1 @@\n-one\n+two\n', ' a.txt | 2 +-\n', '\x1b[1mdiff --git a/a.txt b/a.txt\x1b[m\n', 'diff --git a/x b/y\n',
                     mh.DIFF + 'diff --git a/x b/y\n', 'diff --git "a/x b/x\n'):
            with self.subTest(text[:40]):
                self.assertTrue(engine_role._touched(text)[1], text)
        for text in ('', '\n', '  \r\n'):
            self.assertEqual(engine_role._touched(text), (set(), False))

    def test_the_diffs_git_writes(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)

        def git(*args):
            return subprocess.run(['git', '-C', str(root), '-c', 'user.name=T', '-c', 'user.email=t@l', '-c', 'core.autocrlf=false', *args], check=True, capture_output=True).stdout

        def save(name, data):
            (root / name).write_bytes(data)
            git('add', '--', name)

        names = ['my file.txt', 'tài liệu.txt', 'bin.dat', 'mode.sh', 'gone.txt', 'moved.txt']
        git('init', '-q')
        for name in names: save(name, b'\0one' if name == 'bin.dat' else f'{name}\n'.encode())
        git('commit', '-qm', 'base')
        for name in names[:2]: save(name, b'two\n')
        save('bin.dat', b'\0two')
        save('empty.txt', b'')
        git('update-index', '--chmod=+x', 'mode.sh')
        git('rm', '-qf', 'gone.txt')
        git('mv', 'moved.txt', 'new place.txt')
        want = {*names, 'empty.txt', 'new place.txt'}
        for options in ((), ('--no-prefix',), ('--binary',), ('--src-prefix=old/', '--dst-prefix=new/')):
            with self.subTest(options):
                found, blind = engine_role._touched(git('diff', '--cached', '-M', *options).decode('utf-8'))
                self.assertEqual((want - found, blind), (set(), False), found)
        for name in ('mode.sh', 'bin.dat', 'empty.txt', 'tài liệu.txt'):
            with self.subTest(name):
                found, blind = engine_role._touched(git('diff', '--cached', '--', name).decode('utf-8'))
                self.assertEqual((name in found, blind), (True, False), found)
        git('commit', '-qm', 'one')
        save('my file.txt', b'three\n')
        git('commit', '-qm', 'two')
        for args in (('format-patch', '--stdout', '-2'), ('log', '-p', '-2')):
            found, blind = engine_role._touched(git(*args).decode('utf-8'))
            self.assertEqual((want - found, blind), (set(), False), found)


if __name__ == '__main__':
    unittest.main()
