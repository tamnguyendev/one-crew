"""LFIX: doctor treats the machine-dependent deny rules by KIND (a project moved to another machine stays PASS), says which rules are missing and the
right init command per settings file, and `onecrew init` refreshes the file that already holds the OneCrew hook."""
import contextlib, io, json, os, subprocess, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

from onecrew.v2 import hook_cli, install, messages, where

BOX_OLD = 'Edit(**/plans/**)'
PROJECT_RULES = ['Edit(.claude/settings*.json)', 'Edit(.onecrew/config.json)', 'Edit(.onecrew/hook-state.json)', 'Edit(.onecrew/violations.jsonl)',
                 'Edit(.onecrew/active-plan.json)']
# the eight machine kinds: (verb, text the rule ends with)
KINDS = [('Edit', '/OneCrew/hook-projects.json)'), ('Edit', '/OneCrew/observation-keys.json)'), ('Read', '/settings.json)'), ('Edit', '/settings.json)'),
         ('Edit', '/settings.local.json)'), ('Edit', '/dev-mods/**)'), ('Edit', '/plugins/**)'), ('Edit', '/projects/*/*.jsonl)')]


def of_kind(rule, kind):
    return rule.startswith(kind[0] + '(') and rule.endswith(kind[1])


class Lfix(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name).resolve()
        patcher = patch.dict(os.environ)
        patcher.start()
        self.addCleanup(patcher.stop)
        os.environ['ONECREW_LANG'] = 'en'
        self.exe = self.base / 'bin' / 'onecrew.exe'
        self.exe.parent.mkdir(); self.exe.write_bytes(b'')
        self.state = self.base / 'ledger-now'
        self.proj = self.base / 'proj'
        self.proj.mkdir()
        subprocess.run(['git', 'init', '-q', str(self.proj)], check=True, capture_output=True)
        self.machine('A')

    def machine(self, name):
        folder = self.base / ('machine-' + name)
        (folder / 'local').mkdir(parents=True, exist_ok=True); (folder / 'claude').mkdir(parents=True, exist_ok=True)
        os.environ['LOCALAPPDATA'] = os.environ['APPDATA'] = str(folder / 'local')
        os.environ['CLAUDE_CONFIG_DIR'] = str(folder / 'claude')
        self.assertTrue(str(where.registry_file()).lower().startswith(str(self.base).lower()))      # never the real registry

    def path(self, shared=False):
        return self.proj / '.claude' / ('settings.json' if shared else 'settings.local.json')

    def run_init(self, shared=False, yes=True, ask=None, box=None):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = install.init(project=self.proj, state_root=self.state, shared=shared, yes=yes, exe=self.exe, ask=ask or (lambda prompt: 'y'),
                                claude=lambda: ('ok', 'x', ''), lang='en', box=box)
        return code, out.getvalue()

    def load(self, shared=False):
        return json.loads(self.path(shared).read_text(encoding='utf-8'))

    def edit(self, shared, change):
        data = self.load(shared)
        change(data)
        self.path(shared).write_text(json.dumps(data, indent=2), encoding='utf-8')

    def drop(self, shared, predicate):
        self.edit(shared, lambda data: data['permissions']['deny'].__setitem__(slice(None), [r for r in data['permissions']['deny'] if not predicate(r)]))

    def hook(self):
        name = messages.t('doctor.hook')
        lines = install.doctor_facts(project=self.proj, state_root=self.state, exe=self.exe, claude=None)
        return next((level, detail) for level, key, detail in lines if key == name)


class L3Kinds(Lfix):
    def test_l3_moved_machine_is_pass_with_its_own_words(self):
        self.run_init()
        same = self.hook()
        self.assertEqual(same[0], 'PASS')
        self.machine('B')
        level, detail = self.hook()
        self.assertEqual(level, 'PASS', detail)
        self.assertIn('doctor.hook_ok_moved', messages.TEXT)
        self.assertNotEqual(detail, same[1])
        self.assertIn('onecrew init', detail)
        self.assertIn(str(self.path()), detail)

    def test_l3_machine_kind_and_tails_exist(self):
        self.assertTrue(install.MACHINE_TAILS)
        rules = hook_cli.deny_rules(self.state)
        kinds = {install.machine_kind(r) for r in rules} - {None}
        self.assertGreaterEqual(len(kinds), len(KINDS))
        self.assertIsNone(install.machine_kind('Edit(.claude/settings*.json)'))
        self.assertIsNone(install.machine_kind('Bash(git push:*)'))
        self.assertIsNone(install.machine_kind('Read(/settings.json)'))      # not the `//` form rule_path writes: compared exactly
        self.assertIsNone(install.machine_kind('Edit(/plugins/**)'))

    def test_l3_dropping_a_whole_kind_is_not_pass_on_either_machine(self):
        self.run_init()
        saved = self.path().read_text(encoding='utf-8')
        for kind in KINDS:
            for machine in ('A', 'B'):
                with self.subTest(kind=kind, machine=machine):
                    self.path().write_text(saved, encoding='utf-8')
                    before = self.load()['permissions']['deny']
                    self.assertTrue([r for r in before if of_kind(r, kind)], kind)       # the kind is there at all
                    self.drop(False, lambda r: of_kind(r, kind))
                    self.machine(machine)
                    level, detail = self.hook()
                    self.assertNotEqual(level, 'PASS', detail)

    def test_l3_one_rule_of_a_kind_missing_on_the_same_machine_is_not_pass(self):
        self.run_init()
        saved = self.path().read_text(encoding='utf-8')
        for kind in KINDS[2:]:
            rules = [r for r in self.load()['permissions']['deny'] if of_kind(r, kind)]
            self.assertGreaterEqual(len(rules), 2, kind)      # the home Claude folder and CLAUDE_CONFIG_DIR (the registry kinds have one rule)
        for kind in KINDS[2:]:
            for victim in [r for r in self.load()['permissions']['deny'] if of_kind(r, kind)]:
                with self.subTest(rule=victim):
                    self.path().write_text(saved, encoding='utf-8')
                    self.drop(False, lambda r: r == victim)
                    level, detail = self.hook()
                    self.assertNotEqual(level, 'PASS', detail)

    def test_l3_the_warn_names_the_rule_that_is_missing_not_one_that_is_there(self):
        self.run_init()
        rules = [r for r in self.load()['permissions']['deny'] if of_kind(r, ('Edit', '/plugins/**)'))]
        self.assertEqual(len(rules), 2, rules)
        victim = rules[-1]      # the CLAUDE_CONFIG_DIR one
        self.drop(False, lambda r: r == victim)
        level, detail = self.hook()
        self.assertEqual(level, 'WARN', detail)
        self.assertIn(victim, detail)
        self.assertNotIn(rules[0], detail)

    def test_l3_the_rule_of_the_own_ledger_stays_exact_even_when_the_folder_is_named_plugins(self):
        self.state = self.base / 'plugins'
        self.run_init()
        current = hook_cli.deny_rules(self.state, registered=False)[0]
        self.assertTrue(current.endswith('/plugins/**)'), current)
        self.assertEqual(self.hook()[0], 'PASS')
        self.drop(False, lambda r: r == current)
        level, detail = self.hook()
        self.assertEqual(level, 'WARN', detail)
        self.assertIn(current, detail)

    def test_l3_missing_project_rule_on_the_other_machine_warns(self):
        self.run_init()
        self.drop(False, lambda r: r == 'Edit(.claude/settings*.json)')
        self.machine('B')
        self.assertEqual(self.hook()[0], 'WARN')
        self.assertIn('Edit(.claude/settings*.json)', self.hook()[1])

    def test_l3_the_fence_keeps_blocking_on_both_sides(self):
        self.run_init()
        before = self.load()['permissions']['deny']
        self.machine('A')
        mine = [r for r in hook_cli.deny_rules(self.state, registered=False) if install.machine_kind(r)]
        self.machine('B')
        theirs = [r for r in hook_cli.deny_rules(self.state, registered=False) if install.machine_kind(r)]
        self.assertNotEqual(set(mine), set(theirs))               # the two machines write different rules ...
        self.assertTrue(all(r in before for r in mine))           # ... the file still blocks A's
        self.assertEqual(self.hook()[0], 'PASS')
        self.assertEqual(self.load()['permissions']['deny'], before)   # doctor writes nothing; init under B adds B's rules next to them
        self.run_init()
        after = self.load()['permissions']['deny']
        self.assertTrue(all(r in after for r in mine + theirs))
        self.assertEqual(self.hook()[0], 'PASS')


class L4Words(Lfix):
    def missing_case(self, shared):
        self.run_init(shared=shared)
        self.drop(shared, lambda r: r in PROJECT_RULES)
        return self.hook()

    def test_l4_warn_names_at_most_three_rules_and_the_command(self):
        for shared in (False, True):
            with self.subTest(shared=shared):
                self.setUp()
                level, detail = self.missing_case(shared)
                self.assertEqual(level, 'WARN')
                named = [r for r in PROJECT_RULES if r in detail]
                self.assertTrue(1 <= len(named) <= 3, detail)
                if shared: self.assertIn('onecrew init --shared', detail)
                else:
                    self.assertIn('onecrew init', detail)
                    self.assertNotIn('--shared', detail)

    def test_l4_warn_words_differ_between_english_and_vietnamese(self):
        self.run_init()
        self.drop(False, lambda r: r in PROJECT_RULES)
        en = self.hook()[1]
        os.environ['ONECREW_LANG'] = 'vi'
        vi = self.hook()[1]
        self.assertNotEqual(en, vi)
        self.assertIn('onecrew init', vi)
        self.assertTrue([r for r in PROJECT_RULES if r in vi])

    def half_box(self, shared):
        self.run_init(shared=shared, box='on')
        def change(data):
            for entry in data['hooks']['PostToolUse']:
                entry['hooks'] = [h for h in entry['hooks'] if not (install.is_ours(h) and 'box' in (install.handler_words(h)[0] or [])[1:])]
            data['hooks']['PostToolUse'] = [e for e in data['hooks']['PostToolUse'] if e['hooks']]
        self.edit(shared, change)

    def test_l4_half_box_fails_with_the_command_of_the_file(self):
        for shared in (False, True):
            for lang in ('en', 'vi'):
                with self.subTest(shared=shared, lang=lang):
                    self.setUp()
                    os.environ['ONECREW_LANG'] = lang
                    self.half_box(shared)
                    level, detail = self.hook()
                    self.assertEqual(level, 'FAIL', detail)
                    self.assertIn('onecrew init', detail)
                    self.assertEqual('--shared' in detail, shared, detail)
                    self.assertIn(str(self.path(shared)), detail)
                    if lang == 'vi':
                        os.environ['ONECREW_LANG'] = 'en'
                        self.assertNotEqual(detail, self.hook()[1])

    def test_l4_old_plans_rule_fails_with_the_command_of_the_file(self):
        for shared in (False, True):
            for lang in ('en', 'vi'):
                with self.subTest(shared=shared, lang=lang):
                    self.setUp()
                    os.environ['ONECREW_LANG'] = lang
                    self.run_init(shared=shared, box='on')
                    self.edit(shared, lambda data: data['permissions']['deny'].append(BOX_OLD))
                    level, detail = self.hook()
                    self.assertEqual(level, 'FAIL', detail)
                    self.assertIn(str(self.path(shared)), detail)
                    self.assertEqual('--shared' in detail, shared, detail)
                    if lang == 'vi':
                        os.environ['ONECREW_LANG'] = 'en'
                        self.assertNotEqual(detail, self.hook()[1])

    def test_l4_old_plans_rule_in_both_files_names_one_file_and_its_command(self):
        self.run_init(box='on')
        self.run_init(shared=True, box='on')
        for shared in (False, True):
            self.edit(shared, lambda data: data['permissions']['deny'].append(BOX_OLD))
        level, detail = self.hook()
        self.assertEqual(level, 'FAIL', detail)
        shared_named = str(self.path(True)) in detail and str(self.path(False)) not in detail
        self.assertEqual('--shared' in detail, shared_named, detail)


class L5Refresh(Lfix):
    def stale(self, shared):
        self.drop(shared, lambda r: r in PROJECT_RULES[:2])

    def have(self, shared):
        deny = self.load(shared)['permissions']['deny']
        return all(r in deny for r in PROJECT_RULES[:2])

    def test_l5_hook_in_settings_json_is_refreshed_there_with_a_reason(self):
        self.run_init(shared=True)
        self.stale(True)
        self.assertFalse(self.have(True))
        seen = []
        out = io.StringIO()
        real = install.write_text

        def spy(path, text):
            if Path(path).name == 'settings.json': seen.append(str(self.path(True)) in out.getvalue())
            return real(path, text)
        with patch.object(install, 'write_text', spy), contextlib.redirect_stdout(out):
            code = install.init(project=self.proj, state_root=self.state, shared=False, yes=True, exe=self.exe, ask=lambda p: 'y',
                                claude=lambda: ('ok', 'x', ''), lang='en')
        self.assertIn(code, (0, 1))
        self.assertTrue(self.have(True))
        self.assertFalse(self.path(False).exists())
        self.assertEqual(seen, [True])        # the reason (with the settings.json path) was printed before the file was written, although yes=True

    def test_l5_hook_in_both_files_refreshes_both(self):
        self.run_init(shared=False)
        self.run_init(shared=True)
        for shared in (False, True): self.stale(shared)
        self.run_init(shared=False)
        self.assertTrue(self.have(True))
        self.assertTrue(self.have(False))

    def test_l5_owner_settings_json_without_our_hook_is_not_touched(self):
        self.path(True).parent.mkdir(parents=True)
        raw = b'{\n  "permissions": {"allow": ["Bash(ls)"]},\r\n  "model": "x"\n}\n'
        self.path(True).write_bytes(raw)
        code, out = self.run_init()
        self.assertIn(code, (0, 1))
        self.assertEqual(self.path(True).read_bytes(), raw)
        self.assertTrue(self.path(False).exists())
        self.assertTrue(install.our_entries(self.load(False)))
        self.assertFalse(self.path(True).with_name('settings.json.bak').exists())

    def test_l5_new_project_writes_only_settings_local_json(self):
        self.run_init()
        self.assertTrue(self.path(False).exists())
        self.assertFalse(self.path(True).exists())

    def test_l5_answer_n_writes_nothing(self):
        self.run_init(shared=True)
        self.stale(True)
        raw = self.path(True).read_bytes()
        code, out = self.run_init(yes=False, ask=lambda prompt: 'n')
        self.assertEqual(code, 2)
        self.assertEqual(self.path(True).read_bytes(), raw)
        self.assertFalse(self.path(False).exists())

    def test_l5_second_run_has_nothing_to_do(self):
        self.run_init(shared=True)
        self.stale(True)
        self.run_init()
        code, out = self.run_init()
        self.assertIn(messages.t('init.nothing'), out)
        self.assertFalse(self.path(False).exists())


class Unclassified(Lfix):
    def known(self):
        home = Path.home() / '.claude'
        return {'Edit(' + hook_cli.rule_path(self.state).rstrip('/') + '/**)',
                'Edit(' + hook_cli.rule_path(home / 'CLAUDE.md') + ')', 'Edit(' + hook_cli.rule_path(home / 'agents') + '/**)'}

    def absolute(self, rule):
        for verb in ('Edit(', 'Read('):
            if rule.startswith(verb): return rule[len(verb):].startswith('/')
        return False

    def test_unclassified_every_absolute_deny_rule_has_a_kind(self):
        for name in ('A', 'B'):
            self.machine(name)
            for registered in (False, True):
                with self.subTest(machine=name, registered=registered):
                    odd = [r for r in hook_cli.deny_rules(self.state, registered=registered)
                           if self.absolute(r) and install.machine_kind(r) is None and r not in self.known()]
                    self.assertEqual(odd, [])

    def test_unclassified_new_absolute_rule_is_never_pass(self):
        self.run_init()
        original = hook_cli.deny_rules

        def more(state_root, registered=True):
            return [*original(state_root, registered), 'Read(D:/lfix-chua-phan-loai/**)']
        self.assertEqual(self.hook()[0], 'PASS')
        self.assertIsNone(install.machine_kind('Read(D:/lfix-chua-phan-loai/**)'))
        with patch.object(hook_cli, 'deny_rules', more):
            for name in ('A', 'B'):
                with self.subTest(machine=name):
                    self.machine(name)
                    level, detail = self.hook()
                    self.assertNotEqual(level, 'PASS', detail)


if __name__ == '__main__':
    unittest.main()
