from pathlib import Path
import shutil
import subprocess
import unittest

import onecrew


class HandbackView(unittest.TestCase):
    def test_reviewer_reports_survive_refresh_and_reopen(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node runtime unavailable")
        plugin = Path(onecrew.__file__).resolve().parents[1]/"plugins/onecrew/hooks/register.tsx"
        harness = Path(__file__).parent/"fixtures/handback/replay.cjs"
        result = subprocess.run([node, str(harness), str(plugin)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
