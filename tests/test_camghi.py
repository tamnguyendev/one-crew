"""CAMGHI: `onecrew init` no longer writes `Edit(**/plans/**)` (it also matched ~/.claude/plans, the plan file Claude Code writes, so the plan box showed
no card). The ledgers are protected by absolute rules: the current one and every state root in the project registry. init removes the old rule from
a settings file, and doctor says so when it is still there with the box on."""
import contextlib, copy, io, json, os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

from onecrew.v2 import hook_cli, install, ownership, where

OLD = 'Edit(**/plans/**)'
OWNER = 'Edit(//d/cua-chu/**)'


class Isolated(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name).resolve()
        self.saved = {name: os.environ.get(name) for name in ('LOCALAPPDATA', 'APPDATA')}
        os.environ['LOCALAPPDATA'] = os.environ['APPDATA'] = str(self.base / 'appdata')
        (self.base / 'appdata').mkdir()
        registry = where.registry_file()
        self.assertTrue(str(registry).lower().startswith(str(self.base).lower()), registry)       # never the real registry
        self.registry = registry
        self.state = self.base / 'ledger-now'
        self.exe = self.base / 'bin' / 'onecrew.exe'            # a file that exists, so doctor sees no stale command
        self.exe.parent.mkdir(); self.exe.write_bytes(b'')

    def tearDown(self):
        for name, value in self.saved.items():
            if value is None: os.environ.pop(name, None)
            else: os.environ[name] = value

    def register(self, mapping, flat=False):
        self.registry.parent.mkdir(parents=True, exist_ok=True)
        self.registry.write_text(json.dumps(mapping if flat else {'projects': mapping}), encoding='utf-8')

    def rule(self, root):
        return 'Edit(' + hook_cli.rule_path(root).rstrip('/') + '/**)'


class DenyRules(Isolated):
    def test_no_rule_reaches_the_claude_plans_folder(self):
        self.register({str(self.base / 'proj'): str(self.base / 'ledger-other')})
        deny = hook_cli.deny_rules(self.state)
        self.assertNotIn(OLD, deny)
        self.assertFalse([rule for rule in deny if '**/plans' in rule])
        plans = 'Edit(' + hook_cli.rule_path(Path.home() / '.claude' / 'plans')
        self.assertFalse([rule for rule in deny if rule.startswith(plans)])
        self.assertEqual(deny[0], self.rule(self.state))               # the current ledger stays first
        self.assertIn('Edit(**/*.sqlite*)', deny)

    def test_registered_ledgers_get_a_rule_in_both_registry_shapes(self):
        other = self.base / 'ledger-other'
        for flat in (False, True):
            with self.subTest(flat=flat):
                self.register({str(self.base / 'proj'): str(other), str(self.base / 'proj2'): ''}, flat=flat)
                deny = hook_cli.deny_rules(self.state)
                self.assertEqual(deny[1], self.rule(other))            # right after the current-ledger rule
                self.assertEqual(deny.count(self.rule(other)), 1)
                self.assertEqual(len(deny), len(set(deny)))

    def test_no_duplicate_when_the_current_ledger_is_registered(self):
        self.register({str(self.base / 'a'): str(self.state), str(self.base / 'b'): str(self.state), str(self.base / 'c'): str(self.base / 'ledger-other')})
        deny = hook_cli.deny_rules(self.state)
        self.assertEqual(len(deny), len(set(deny)))
        self.assertEqual(deny.count(self.rule(self.state)), 1)
        self.assertIn(self.rule(self.base / 'ledger-other'), deny)

    def test_a_root_equal_to_a_fixed_folder_makes_no_duplicate(self):
        other = self.base / 'ledger-other'
        for folders in (('plugins',), ('agents',), ('plugins', 'agents')):
            with self.subTest(folders=folders):
                mapping = {str(self.base / ('p-' + name)): str(Path.home() / '.claude' / name) for name in folders}
                mapping[str(self.base / 'p-other')] = str(other)
                self.register(mapping)
                deny = hook_cli.deny_rules(self.state)
                self.assertEqual(len(deny), len(set(deny)))
                plain = hook_cli.deny_rules(self.state, registered=False)
                self.assertEqual(deny, [plain[0], self.rule(other), *plain[1:]])      # only the other registry rule is added
                for name in folders:
                    self.assertEqual(deny.count(self.rule(Path.home() / '.claude' / name)), 1)

    def test_a_root_above_claude_plans_gets_no_rule(self):
        for root in (Path.home(), Path.home() / '.claude', Path.home() / '.claude' / 'plans'):
            with self.subTest(root=str(root)):
                self.register({str(self.base / 'proj'): str(root)})
                deny = hook_cli.deny_rules(self.state)
                self.assertNotIn(self.rule(root), deny)
                self.assertEqual(len(deny), len(set(deny)))

    def test_a_missing_or_garbled_registry_adds_nothing(self):
        self.assertEqual(hook_cli.registered_state_roots(), [])
        self.registry.parent.mkdir(parents=True, exist_ok=True)
        for text in ('{broken', '[1, 2]', '"x"', '{"projects": 5}', '{"a": 1}'):
            self.registry.write_text(text, encoding='utf-8')
            self.assertEqual(hook_cli.registered_state_roots(), [], text)
        self.assertEqual(hook_cli.deny_rules(self.state)[0], self.rule(self.state))

    def test_a_root_with_the_verbatim_prefix_gets_no_rule_when_it_covers_claude_plans(self):
        if os.name != 'nt': self.skipTest('the \\\\?\\ prefix is a Windows form')
        root = '\\\\?\\' + str(Path.home())
        self.assertTrue(hook_cli.covers_claude_plans(root))
        self.assertTrue(hook_cli.covers_claude_plans('\\\\?\\' + str(Path.home() / '.claude')))
        self.assertFalse(hook_cli.covers_claude_plans('\\\\?\\' + str(self.base / 'ledger-other')))
        self.register({str(self.base / 'proj'): root})
        self.assertNotIn(self.rule(root), hook_cli.deny_rules(self.state))
        plans = 'Edit(' + hook_cli.rule_path(Path.home() / '.claude' / 'plans') + ')'
        self.assertNotIn(plans, hook_cli.deny_rules(self.state))

    def test_a_relative_root_or_a_filesystem_anchor_gets_no_rule(self):
        anchor = Path(self.base.anchor)
        for root in ('state', 'ledger\\sub' if os.name == 'nt' else 'ledger/sub', '.', str(anchor), str(anchor).rstrip('\\/') or '/'):
            with self.subTest(root=root):
                self.register({str(self.base / 'proj'): root, str(self.base / 'proj2'): str(self.base / 'ledger-other')})
                deny = hook_cli.deny_rules(self.state)
                self.assertEqual(hook_cli.registered_deny_rules(), [self.rule(self.base / 'ledger-other')])
                self.assertFalse([rule for rule in deny if rule.startswith('Edit(//state/') or rule == self.rule(anchor) or rule in ('Edit(///**)', 'Edit(//**)')])

    def test_a_root_with_a_glob_character_gets_no_rule(self):
        anchor = str(Path(self.base.anchor))
        for root in (str(Path.home() / '.c*'), anchor + '*', str(self.base / 'led[1]'), str(self.base / 'led?'), str(self.base / '{a,b}')):
            with self.subTest(root=root):
                self.register({str(self.base / 'proj'): root, str(self.base / 'proj2'): str(self.base / 'ledger-other')})
                self.assertEqual(hook_cli.registered_deny_rules(), [self.rule(self.base / 'ledger-other')])

    def test_a_root_with_dot_dot_gets_the_rule_of_the_normalised_path(self):
        clean = self.base / 'state'
        dotted = str(self.base / 'a' / '..' / 'state')
        self.register({str(self.base / 'p1'): dotted})
        self.assertEqual(hook_cli.registered_deny_rules(), [self.rule(clean)])
        self.assertFalse([rule for rule in hook_cli.registered_deny_rules() if '..' in rule])
        self.register({str(self.base / 'p1'): dotted, str(self.base / 'p2'): str(clean)})
        self.assertEqual(hook_cli.registered_deny_rules(), [self.rule(clean)] * 2)      # the same rule twice here ...
        deny = hook_cli.deny_rules(self.state)
        self.assertEqual(deny.count(self.rule(clean)), 1)      # ... and once in the list
        self.assertEqual(len(deny), len(set(deny)))
        self.register({str(self.base / 'p1'): str(Path.home() / 'x' / '..' / '.claude')})      # .. that lands on the Claude folder
        self.assertEqual(hook_cli.registered_deny_rules(), [])
    @unittest.skipUnless(os.name == 'nt', 'Windows trims trailing dots and spaces of a name')
    def test_a_trailing_dot_or_space_gets_the_rule_of_the_trimmed_folder(self):
        clean = self.base / 'state'
        for root in (str(clean) + '.', str(clean) + ' ', str(clean) + '. .', str(clean) + ' . '):
            with self.subTest(root=root):
                self.register({str(self.base / 'p1'): root})
                self.assertEqual(hook_cli.registered_deny_rules(), [self.rule(clean)])
                self.register({str(self.base / 'p1'): root, str(self.base / 'p2'): str(clean)})
                self.assertEqual(hook_cli.registered_deny_rules(), [self.rule(clean)] * 2)
                self.assertEqual(hook_cli.deny_rules(self.state).count(self.rule(clean)), 1)      # no duplicate in the list

    @unittest.skipUnless(os.name == 'nt', 'Windows trims trailing dots and spaces of a name')
    def test_a_name_that_is_only_dots_and_spaces_or_a_drive_gets_no_rule(self):
        for root in (str(self.base) + '\\ ', str(self.base) + '\\ . ', str(self.base / 'a') + '\\ .', self.base.anchor + ' ', self.base.anchor + '. '):
            with self.subTest(root=root):
                self.register({str(self.base / 'p1'): root, str(self.base / 'p2'): str(self.base / 'ledger-other')})
                self.assertEqual(hook_cli.registered_deny_rules(), [self.rule(self.base / 'ledger-other')])

    def test_registered_false_is_the_list_without_the_registry_rules(self):
        other = self.base / 'ledger-other'
        self.register({str(self.base / 'proj'): str(other)})
        full, bare = hook_cli.deny_rules(self.state), hook_cli.deny_rules(self.state, registered=False)
        self.assertNotIn(self.rule(other), bare)
        self.assertEqual(bare[0], self.rule(self.state))
        self.assertEqual(bare, [rule for rule in full if rule not in hook_cli.registered_deny_rules() or rule == self.rule(self.state)])
        self.assertEqual(hook_cli.deny_rules(self.state, registered=True), full)
        self.register({})
        self.assertEqual(hook_cli.deny_rules(self.state), bare)


class Merge(Isolated):
    def test_init_drops_the_old_rule_and_keeps_the_owner_rules(self):
        existing = {'permissions': {'deny': [OLD, OWNER, 'Bash(rm -rf *)']}}
        ours = hook_cli.portable_settings(self.exe, self.state)
        merged = install.merge_settings(copy.deepcopy(existing), ours)
        deny = merged['permissions']['deny']
        self.assertNotIn(OLD, deny)
        self.assertIn(OWNER, deny)
        self.assertIn('Bash(rm -rf *)', deny)
        self.assertIn(self.rule(self.state), deny)


    def test_the_user_hook_install_keeps_the_old_rule_the_owner_wrote(self):
        existing = {'permissions': {'deny': [OLD, OWNER]}}
        ours = {'hooks': {}, 'permissions': {'deny': ['Edit(//d/x/**)']}}
        kept = install.merge_settings(copy.deepcopy(existing), ours, drop_old_plans=False)['permissions']['deny']
        self.assertEqual(kept, [OLD, OWNER, 'Edit(//d/x/**)'])
        self.assertNotIn(OLD, install.merge_settings(copy.deepcopy(existing), ours)['permissions']['deny'])
        self.assertNotIn(OLD, install.merge_settings(copy.deepcopy(existing), ours, drop_old_plans=True)['permissions']['deny'])

    def test_the_user_hook_install_itself_keeps_the_old_rule_and_the_owner_rules(self):
        home, config = self.base / 'home', self.base / 'claude-config'
        home.mkdir(); config.mkdir()
        exe = self.base / 'userbin' / ('onecrew.cmd' if os.name == 'nt' else 'onecrew')
        exe.parent.mkdir()
        exe.write_bytes(b'@exit /b 0\r\n' if os.name == 'nt' else b'#!/bin/sh\nexit 0\n')
        exe.chmod(0o755)
        settings = config / 'settings.json'
        settings.write_text(json.dumps({'permissions': {'deny': [OLD, 'Bash(rm *)']}}), encoding='utf-8')
        out = io.StringIO()
        with patch.dict(os.environ, HOME=str(home), USERPROFILE=str(home), CLAUDE_CONFIG_DIR=str(config)):      # nothing real is touched; restored before tearDown
            with contextlib.redirect_stdout(out), patch.object(ownership, 'claude_session', lambda: False):      # the owner installs it, not a session
                code = install.user_hook('install', settings, exe)
        self.assertEqual(code, 0, out.getvalue())
        data = json.loads(settings.read_text(encoding='utf-8'))
        self.assertTrue(install.user_handlers(data))      # the hook was written
        deny = data['permissions']['deny']
        self.assertIn(OLD, deny)
        self.assertIn('Bash(rm *)', deny)

    def test_the_user_hook_test_leaves_the_environment_as_it_found_it(self):
        names = ('LOCALAPPDATA', 'APPDATA', 'HOME', 'USERPROFILE', 'CLAUDE_CONFIG_DIR')
        before = {name: os.environ.get(name) for name in names}
        suite = unittest.TestSuite([Merge('test_the_user_hook_install_itself_keeps_the_old_rule_and_the_owner_rules')])
        result = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
        after = {name: os.environ.get(name) for name in names}
        self.assertEqual(after, before)
        self.assertTrue(result.wasSuccessful(), result.failures + result.errors)


class Doctor(Isolated):
    def setUp(self):
        super().setUp()
        self.root = self.base / 'proj'
        (self.root / '.claude').mkdir(parents=True)
        self.file = self.root / '.claude' / 'settings.local.json'

    def write(self, box, old, file=None):
        data = install.merge_settings({}, hook_cli.portable_settings(self.exe, self.state, box=box))
        if box:                                                    # what init does with the plan box: the ask rules leave the deny list
            data['permissions']['deny'] = [r for r in data['permissions']['deny'] if r not in data['permissions'].get('ask', [])]
        if old: data['permissions']['deny'].append(OLD)
        (file or self.file).write_text(json.dumps(data), encoding='utf-8')

    def check(self):
        return install.check_hooks(self.root, self.state, self.exe)

    def test_doctor_fails_on_the_old_rule_when_the_box_is_on(self):
        self.write(box=True, old=True)
        level, detail = self.check()
        self.assertEqual(level, 'FAIL', detail)
        self.assertIn('remove that rule from that file', detail)
        self.assertLess(detail.index('remove that rule'), detail.index('onecrew init'))      # the safer fix first
        self.assertIn('onecrew init', detail)
        self.assertIn(OLD, detail)

    def test_doctor_passes_without_the_old_rule(self):
        self.write(box=True, old=False)
        level, detail = self.check()
        self.assertEqual(level, 'PASS', detail)

    def test_doctor_leaves_a_project_without_the_box_alone(self):
        self.write(box=False, old=True)
        level, detail = self.check()
        self.assertNotEqual(level, 'FAIL', detail)
        self.assertNotIn('plan box shows no card', detail)

    def test_a_ledger_registered_after_init_does_not_break_doctor(self):
        self.write(box=True, old=False)                            # as init wrote it
        self.assertEqual(self.check()[0], 'PASS')
        self.register({str(self.base / 'late-proj'): str(self.base / 'ledger-late')})
        self.assertIn(self.rule(self.base / 'ledger-late'), hook_cli.deny_rules(self.state))
        level, detail = self.check()
        self.assertEqual(level, 'PASS', detail)

    def test_doctor_still_warns_when_a_fixed_rule_is_missing(self):
        self.write(box=True, old=False)
        data = json.loads(self.file.read_text(encoding='utf-8'))
        data['permissions']['deny'].remove('Edit(**/*.sqlite*)')
        self.file.write_text(json.dumps(data), encoding='utf-8')
        self.assertEqual(self.check()[0], 'WARN')

    def test_doctor_fails_on_the_old_rule_in_the_other_file(self):
        other = self.root / '.claude' / 'settings.json'
        for box_file, old_file in ((self.file, other), (other, self.file)):
            with self.subTest(old=old_file.name):
                for path in (self.file, other):
                    if path.exists(): path.unlink()
                self.write(box=True, old=False, file=box_file)
                old_file.write_text(json.dumps({'permissions': {'deny': [OLD]}}), encoding='utf-8')
                level, detail = self.check()
                self.assertEqual(level, 'FAIL', detail)
                self.assertIn(str(old_file), detail)
                self.assertIn(OLD, detail)
                self.assertIn('remove that rule from that file', detail)
                self.assertNotIn('onecrew init', detail)      # no OneCrew hook in that file: init --shared would add the hook set to it
                old_file.write_text(json.dumps({'permissions': {'deny': ['Bash(rm -rf *)']}}), encoding='utf-8')
                self.assertNotEqual(self.check()[0], 'FAIL')

    def test_doctor_offers_init_when_the_file_with_the_old_rule_holds_the_hooks(self):
        other = self.root / '.claude' / 'settings.json'
        self.write(box=True, old=True, file=other)
        level, detail = self.check()
        self.assertEqual(level, 'FAIL', detail)
        self.assertIn(str(other), detail)
        self.assertTrue(detail.endswith('remove that rule from that file, or run onecrew init --shared again'), detail)
        other.unlink()
        self.write(box=True, old=True)
        self.assertTrue(self.check()[1].endswith('remove that rule from that file, or run onecrew init again'), self.check()[1])

    def test_the_old_rule_in_another_file_is_ignored_without_the_box(self):
        self.write(box=False, old=False)
        (self.root / '.claude' / 'settings.json').write_text(json.dumps({'permissions': {'deny': [OLD]}}), encoding='utf-8')
        level, detail = self.check()
        self.assertNotEqual(level, 'FAIL', detail)


class PlanFile(Isolated):
    """L2: once a plan is enforced, the plan file Claude Code writes (`<Claude folder>/plans/<name>.md`) is not refused as outside the owned scope."""
    def setUp(self):
        super().setUp()
        self.root = self.base / 'proj'; self.root.mkdir()
        self.cfg = self.base / 'cfg'; self.cfg.mkdir()
        self.plan = {'plan': 'P1', 'revision': 1, 'owned': ['docs/a.md']}

    def judge(self, path):
        return hook_cli.judge_path(self.plan, self.root, Path(path), 'Refused.')

    def test_the_plan_file_in_each_claude_folder_is_allowed(self):
        with patch.dict(os.environ, {'CLAUDE_CONFIG_DIR': str(self.cfg)}):
            for folder in (self.cfg, Path.home() / '.claude'):
                self.assertIsNone(self.judge(folder / 'plans' / 'x.md'), folder)
            self.assertIsNone(self.judge(self.cfg / 'plans' / 'X.MD'))

    def test_everything_else_is_still_refused(self):
        with patch.dict(os.environ, {'CLAUDE_CONFIG_DIR': str(self.cfg)}):
            for path in (self.cfg / 'plans' / 'sub' / 'x.md', self.cfg / 'plans' / 'x.txt', self.cfg / 'plans' / 'x.md.txt', self.cfg / 'plans.md',
                         self.cfg / 'other' / 'x.md', self.root / 'plans' / 'x.md', self.base / 'else' / 'x.md', self.root / 'docs' / 'b.md'):
                verdict = self.judge(path)
                self.assertIsNotNone(verdict, path)
                self.assertEqual(verdict[0], 'outside_owned', path)
            self.assertIsNotNone(self.judge(self.cfg / 'settings.json'))
            self.assertEqual(self.judge(Path.home() / '.claude' / 'settings.json')[0], 'protected')

    def test_a_symlink_in_plans_to_a_file_outside_is_refused(self):
        with patch.dict(os.environ, {'CLAUDE_CONFIG_DIR': str(self.cfg)}):
            (self.cfg / 'plans').mkdir()
            (self.base / 'else').mkdir()
            secret = self.base / 'else' / 'secret.md'; secret.write_text('x', encoding='utf-8')
            link = self.cfg / 'plans' / 'link.md'
            try:
                os.symlink(secret, link)
            except OSError as exc:
                self.skipTest(f'no symlink privilege: {exc}')
            verdict = self.judge(link)
            self.assertIsNotNone(verdict)
            self.assertEqual(verdict[0], 'outside_owned')

    def test_a_project_that_is_the_claude_folder_keeps_its_own_scope(self):
        self.root = self.cfg
        with patch.dict(os.environ, {'CLAUDE_CONFIG_DIR': str(self.cfg)}):
            verdict = self.judge(self.cfg / 'plans' / 'x.md')
            self.assertIsNotNone(verdict)
            self.assertEqual(verdict[0], 'outside_owned')


if __name__ == '__main__':
    unittest.main()
