"""pytest file-level entries: whole modules skipped or broken during collection.

pytest writes these as ``<testcase classname="" name="tests.test_module">`` with a
``<skipped message="collection skipped">`` or ``<error message="collection failure">``
child. The shapes below were copied from pytest 9.2.0 JUnit output.
"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from proofpr.evidence import InputError, parse_report

ROOT = Path(__file__).resolve().parents[1]
FOCUS = "tests.test_cart::test_quantity"
SKIPPED_MODULE = (
    '<testcase classname="" name="tests.test_optional" time="0.000">'
    '<skipped message="collection skipped">could not import \'optional_lib\'</skipped></testcase>'
)
BROKEN_MODULE = (
    '<testcase classname="" name="tests.test_broken" time="0.000">'
    '<error message="collection failure">ModuleNotFoundError</error></testcase>'
)


def suite(*cases: str, failures=0, errors=0, skipped=0) -> str:
    return (
        f'<?xml version="1.0" encoding="utf-8"?><testsuites name="pytest tests">'
        f'<testsuite name="pytest" errors="{errors}" failures="{failures}" skipped="{skipped}" '
        f'tests="{len(cases)}">{"".join(cases)}</testsuite></testsuites>'
    )


def case(name: str, outcome: str = "") -> str:
    classname, _, test = name.partition("::")
    body = {"": "", "failure": '<failure message="assert 1 == 2"/>'}[outcome]
    return f'<testcase classname="{classname}" name="{test}">{body}</testcase>'


BEFORE = suite(case(FOCUS, "failure"), case("tests.test_cart::test_empty"), SKIPPED_MODULE,
               failures=1, skipped=1)
AFTER = suite(case(FOCUS), case("tests.test_cart::test_empty"), SKIPPED_MODULE, skipped=1)


class FileLevelEntries(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)

    def write(self, name: str, xml: str) -> Path:
        path = self.directory / name
        path.write_text(xml, encoding="utf-8")
        return path

    def invoke(self, before: str, after: str):
        return subprocess.run([
            sys.executable, "-m", "proofpr", "--before", str(self.write("before.xml", before)),
            "--after", str(self.write("after.xml", after)), "--focus", FOCUS,
            "--base", "base", "--head", "fix", "--format", "json",
        ], cwd=ROOT, capture_output=True, text=True, check=False, timeout=8)

    def test_skipped_module_is_parsed_as_skipped(self):
        tests = parse_report(self.write("r.xml", AFTER))
        self.assertEqual(tests[("", "tests.test_optional")], "skipped")

    def test_broken_module_is_parsed_as_error(self):
        tests = parse_report(self.write("r.xml", suite(case(FOCUS), BROKEN_MODULE, errors=1)))
        self.assertEqual(tests[("", "tests.test_broken")], "error")

    def test_module_skipped_in_both_runs_still_verifies(self):
        result = self.invoke(BEFORE, AFTER)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertTrue(report["verified"])
        self.assertEqual(report["summary"]["after"]["skipped"], 1)

    def test_module_broken_after_is_not_verified(self):
        after = suite(case(FOCUS), case("tests.test_cart::test_empty"), BROKEN_MODULE, errors=1)
        result = self.invoke(BEFORE, after)
        self.assertEqual(result.returncode, 1, result.stderr)
        checks = {check["id"]: check["passed"] for check in json.loads(result.stdout)["checks"]}
        self.assertFalse(checks["candidate_clean"])

    def test_passing_tests_whose_module_is_skipped_after_are_regressions(self):
        after = suite(case(FOCUS), '<testcase classname="" name="tests.test_cart_extra">'
                      '<skipped message="collection skipped"/></testcase>', SKIPPED_MODULE, skipped=2)
        before = suite(case(FOCUS, "failure"), case("tests.test_cart_extra::test_total"),
                       SKIPPED_MODULE, failures=1, skipped=1)
        result = self.invoke(before, after)
        self.assertEqual(result.returncode, 1, result.stderr)
        checks = {check["id"]: check for check in json.loads(result.stdout)["checks"]}
        self.assertFalse(checks["no_pass_regressions"]["passed"])
        self.assertEqual(checks["no_pass_regressions"]["affected_count"], 1)

    def test_empty_classname_cannot_be_a_pass_or_failure(self):
        for body in ("", '<failure message="x"/>'):
            xml = suite(f'<testcase classname="" name="tests.test_mod">{body}</testcase>',
                        failures=1 if body else 0)
            with self.subTest(body=body), self.assertRaisesRegex(InputError, "non-empty"):
                parse_report(self.write("r.xml", xml))

    def test_empty_name_is_still_rejected(self):
        xml = suite('<testcase classname="" name=" "><skipped/></testcase>', skipped=1)
        with self.assertRaisesRegex(InputError, "non-empty"):
            parse_report(self.write("r.xml", xml))

    def test_duplicate_file_level_entries_are_rejected(self):
        xml = suite(SKIPPED_MODULE, SKIPPED_MODULE, skipped=2)
        with self.assertRaisesRegex(InputError, "duplicate"):
            parse_report(self.write("r.xml", xml))


if __name__ == "__main__":
    unittest.main()
