"""A1A2: one `plan lint` call reports the two warnings of LINTTEST and VER60B together.

owned_covers_existing_tests: scope.owned covers a test file already in HEAD and edit_tests is not granted.
command_saved_baseline: the script a command verifier runs names a saved baseline file.
Both are warnings (no reason, so lint still exits 0). Real temporary repository and ledger (tests.v2_fixture); no provider, no network.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))          # test_v2_l2 imports test_v2_l1 by its plain name
from test_v2_l2 import HookFixture                              # noqa: E402

from onecrew.v2 import lint                                     # noqa: E402
from tests.v2_fixture import AUTHOR, PY, milestone, plan_json, sourced   # noqa: E402

EXISTING = 'owned_covers_existing_tests'
BASELINE = 'command_saved_baseline'


class TestTwoWarnings(HookFixture):
    def setUp(self):
        super().setUp()
        (self.root / 'tests').mkdir()
        (self.root / 'tests' / 'test_a.py').write_text('def test_a():\n    assert True\n', encoding='utf-8')
        self.git('add', '.'); self.git('commit', '-qm', 'an existing test')

    def lint_of(self, owned, script):
        """lint.check once, on a contract owning `owned` whose M1 verifier runs check.py with the text `script`."""
        (self.root / 'check.py').write_text(script, encoding='utf-8')
        value = sourced(plan_json([milestone(argv=[PY, 'check.py'])], scope={'owned': owned}))
        reasons, warnings = lint.check(lint.ReadOnlyLedger(self.root, self.ledger.state_root), value, AUTHOR)
        self.assertEqual(reasons, [], 'warnings only, never a refusal')
        return warnings, [code for code, _ in warnings]

    def test_both_warnings_from_one_check(self):
        warnings, codes = self.lint_of(['a.txt', 'tests/test_a.py'], 'KNOWN_RED = "baseline-red.json"\n')
        self.assertIn(EXISTING, codes, warnings)
        self.assertIn(BASELINE, codes, warnings)
        self.assertIn('tests/test_a.py', dict(warnings)[EXISTING])
        self.assertIn('baseline-red.json', dict(warnings)[BASELINE])

    def test_no_warning_for_a_contract_without_either(self):
        warnings, codes = self.lint_of(['a.txt', 'tests/test_new.py'], 'print("ok")\n')
        self.assertNotIn(EXISTING, codes, warnings)
        self.assertNotIn(BASELINE, codes, warnings)
