"""Independent review gates for incomplete and ambiguous evidence."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
BEFORE = '<testsuite tests="2" failures="1"><testcase classname="Cart" name="quantity"><failure/></testcase><testcase classname="Cart" name="empty"/></testsuite>'
AFTER = '<testsuite tests="2" failures="0"><testcase classname="Cart" name="quantity"/><testcase classname="Cart" name="empty"/></testsuite>'


class IndependentGates(unittest.TestCase):
    def invoke(self, before=BEFORE, after=AFTER, head="fix", focus="Cart::quantity"):
        with tempfile.TemporaryDirectory() as temp:
            before_path, after_path = Path(temp, "before.xml"), Path(temp, "after.xml")
            before_path.write_text(before, encoding="utf-8")
            after_path.write_text(after, encoding="utf-8")
            return subprocess.run([
                sys.executable, "-m", "proofpr", "--before", str(before_path), "--after",
                str(after_path), "--focus", focus, "--base", "base", "--head", head,
                "--format", "json",
            ], cwd=ROOT, capture_output=True, text=True, check=False, timeout=8)

    def test_duplicate_within_nested_suites_is_invalid(self):
        after = '<testsuites>' + AFTER + AFTER + '</testsuites>'
        self.assertEqual(self.invoke(after=after).returncode, 2)

    def test_suite_error_is_not_a_false_green(self):
        self.assertEqual(self.invoke(after=AFTER.replace("</testsuite>", "<error/></testsuite>")).returncode, 2)

    def test_inconsistent_declared_totals_are_not_a_false_green(self):
        after = AFTER.replace('failures="0"', 'failures="1"')
        self.assertEqual(self.invoke(after=after).returncode, 2)

    def test_unknown_retry_result_does_not_count_as_pass(self):
        after = AFTER.replace('name="quantity"/>', 'name="quantity"><flakyFailure/></testcase>')
        self.assertEqual(self.invoke(after=after).returncode, 2)

    def test_missing_focus_is_not_a_false_green(self):
        after = '<testsuite><testcase classname="Cart" name="empty"/></testsuite>'
        result = self.invoke(after=after)
        self.assertEqual(result.returncode, 1)
        self.assertFalse(json.loads(result.stdout)["verified"])

    def test_baseline_error_is_not_a_regression_failure(self):
        before = BEFORE.replace('failures="1"', 'errors="1"').replace('<failure/>', '<error/>')
        self.assertEqual(self.invoke(before=before).returncode, 1)

    def test_same_labels_after_trim_do_not_qualify(self):
        self.assertEqual(self.invoke(head="base ").returncode, 1)

    def test_parametrized_focus_preserves_double_colon(self):
        before = BEFORE.replace('name="quantity"', 'name="quantity[val::2]"')
        after = AFTER.replace('name="quantity"', 'name="quantity[val::2]"')
        self.assertEqual(self.invoke(before=before, after=after, focus="Cart::quantity[val::2]").returncode, 0)

    def test_previously_passing_test_that_skips_fails_gate(self):
        after = AFTER.replace('name="empty"/>', 'name="empty"><skipped/></testcase>')
        result = self.invoke(after=after)
        self.assertEqual(result.returncode, 1)
        checks = {check["id"]: check["passed"] for check in json.loads(result.stdout)["checks"]}
        self.assertFalse(checks["no_pass_regressions"])

    def test_demo_generates_real_before_and_after_reports(self):
        result = subprocess.run([sys.executable, "examples/run_cart_demo.py"], cwd=ROOT,
                                capture_output=True, text=True, check=False, timeout=8)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Before: 1 pass, 1 failure", result.stdout)
        self.assertIn("After: 2 pass, 0 failure", result.stdout)
