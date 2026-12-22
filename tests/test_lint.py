import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent_memory_lint import lint, main  # noqa: E402

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"
TODAY = date(2026, 12, 22)


class LintTests(unittest.TestCase):
    def test_clean_memory_passes(self):
        self.assertEqual(lint(EXAMPLES / "clean-memory", 180, TODAY), [])
        self.assertEqual(main([str(EXAMPLES / "clean-memory")]), 0)

    def test_messy_memory_is_flagged(self):
        findings = lint(EXAMPLES / "messy-memory", 180, TODAY)
        rules = {f.rule for f in findings}
        # exact dup, near dup, secret, stale, overlong, undated ratio
        self.assertTrue(
            {"AML001", "AML002", "AML003", "AML004", "AML005", "AML007"}
            <= rules)
        self.assertEqual(main([str(EXAMPLES / "messy-memory")]), 1)
        # Secret evidence must be masked, never printed in full.
        for f in findings:
            self.assertNotIn("FAKEEXAMPLE000000000000", f.evidence)

    def test_missing_path_is_usage_error(self):
        self.assertEqual(main(["/nonexistent/path"]), 2)


if __name__ == "__main__":
    unittest.main()
