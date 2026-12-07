from __future__ import annotations

import io
import json
import tempfile
import unittest
from pathlib import Path

from proofpr import __version__
from proofpr.cli import main
from proofpr.evidence import InputError, MAX_REPORT_BYTES, compare_reports, parse_report


ROOT = Path(__file__).resolve().parents[1]
BEFORE = ROOT / "examples" / "cart-before.xml"
AFTER = ROOT / "examples" / "cart-after.xml"
FOCUS = "shop.tests.CartTests::test_quantity_arithmetic"


class TempReports(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)

    def report(self, name: str, xml: str | bytes) -> Path:
        path = self.directory / name
        path.write_bytes(xml if isinstance(xml, bytes) else xml.encode())
        return path


class ComparisonTests(TempReports):
    def test_example_qualifies(self):
        report = compare_reports(
            before_path=BEFORE, after_path=AFTER, focus=FOCUS, base="main", head="fix"
        )
        self.assertTrue(report["verified"])
        self.assertEqual(report["summary"]["before"], {"error": 0, "failure": 1, "pass": 1, "skipped": 1})

    def test_unchanged_labels_do_not_qualify(self):
        report = compare_reports(
            before_path=BEFORE, after_path=AFTER, focus=FOCUS, base="same", head="same"
        )
        self.assertFalse(report["verified"])
        self.assertFalse(report["checks"][0]["passed"])

    def test_missing_previously_passing_test_is_regression(self):
        after = self.report(
            "after.xml",
            '<testsuite><testcase classname="shop.tests.CartTests" name="test_quantity_arithmetic"/></testsuite>',
        )
        report = compare_reports(before_path=BEFORE, after_path=after, focus=FOCUS, base="a", head="b")
        check = next(item for item in report["checks"] if item["id"] == "no_pass_regressions")
        self.assertFalse(check["passed"])
        self.assertEqual(check["affected_count"], 1)

    def test_skip_is_not_a_pass(self):
        after = self.report(
            "after.xml",
            '<testsuite><testcase classname="shop.tests.CartTests" name="test_quantity_arithmetic"><skipped/></testcase></testsuite>',
        )
        report = compare_reports(before_path=BEFORE, after_path=after, focus=FOCUS, base="a", head="b")
        self.assertFalse(report["verified"])

    def test_candidate_failure_is_not_clean(self):
        after = self.report(
            "after.xml",
            '<testsuite><testcase classname="shop.tests.CartTests" name="test_quantity_arithmetic"/>'
            '<testcase classname="Other" name="broken"><failure/></testcase>'
            '<testcase classname="shop.tests.CartTests" name="test_empty_total"/></testsuite>',
        )
        report = compare_reports(before_path=BEFORE, after_path=after, focus=FOCUS, base="a", head="b")
        self.assertFalse(report["verified"])

    def test_focus_must_be_exact_and_present(self):
        report = compare_reports(
            before_path=BEFORE,
            after_path=AFTER,
            focus="shop.tests.CartTests::similar_name",
            base="a",
            head="b",
        )
        self.assertFalse(report["verified"])


class ParserTests(TempReports):
    def test_namespaced_junit_and_status_attributes(self):
        path = self.report(
            "namespaced.xml",
            '<j:testsuites xmlns:j="urn:junit"><j:testsuite>'
            '<j:testcase classname="C" name="pass" status="passed"/>'
            '<j:testcase classname="C" name="skip" result="notrun"/>'
            '</j:testsuite></j:testsuites>',
        )
        self.assertEqual(parse_report(path), {("C", "pass"): "pass", ("C", "skip"): "skipped"})

    def test_duplicate_identity_is_rejected(self):
        path = self.report(
            "duplicate.xml",
            '<testsuite><testcase classname="C" name="n"/><testcase classname="C" name="n"/></testsuite>',
        )
        with self.assertRaisesRegex(InputError, "duplicate"):
            parse_report(path)

    def test_incomplete_identity_is_rejected(self):
        path = self.report("incomplete.xml", '<testsuite><testcase name="n"/></testsuite>')
        with self.assertRaisesRegex(InputError, "non-empty"):
            parse_report(path)

    def test_contradictory_elements_are_rejected(self):
        path = self.report(
            "contradictory.xml",
            '<testsuite><testcase classname="C" name="n"><failure/><skipped/></testcase></testsuite>',
        )
        with self.assertRaisesRegex(InputError, "contradictory"):
            parse_report(path)

    def test_contradictory_attribute_is_rejected(self):
        path = self.report(
            "contradictory.xml",
            '<testsuite><testcase classname="C" name="n" status="passed"><failure/></testcase></testsuite>',
        )
        with self.assertRaisesRegex(InputError, "contradicts"):
            parse_report(path)

    def test_unknown_status_is_rejected(self):
        path = self.report(
            "unknown.xml", '<testsuite><testcase classname="C" name="n" status="mystery"/></testsuite>'
        )
        with self.assertRaisesRegex(InputError, "unsupported"):
            parse_report(path)

    def test_invalid_xml_is_rejected(self):
        path = self.report("invalid.xml", "<testsuite>")
        with self.assertRaisesRegex(InputError, "invalid XML"):
            parse_report(path)

    def test_non_junit_root_and_empty_suite_are_rejected(self):
        wrong = self.report("wrong.xml", "<report/>")
        empty = self.report("empty.xml", "<testsuite/>")
        with self.assertRaises(InputError):
            parse_report(wrong)
        with self.assertRaises(InputError):
            parse_report(empty)

    def test_doctype_and_entity_declarations_are_rejected(self):
        for index, declaration in enumerate(("<!DOCTYPE testsuite>", '<!ENTITY x "text">')):
            path = self.report(f"forbidden-{index}.xml", declaration + "<testsuite/>")
            with self.subTest(declaration=declaration), self.assertRaises(InputError):
                parse_report(path)

    def test_utf16_doctype_is_rejected(self):
        path = self.report(
            "utf16.xml",
            '<?xml version="1.0" encoding="UTF-16"?><!DOCTYPE testsuite><testsuite/>'.encode("utf-16"),
        )
        with self.assertRaises(InputError):
            parse_report(path)

    def test_size_limit_is_enforced(self):
        path = self.report("large.xml", b" " * (MAX_REPORT_BYTES + 1))
        with self.assertRaisesRegex(InputError, "exceeds"):
            parse_report(path)

    def test_invalid_focus_is_rejected(self):
        for focus in ("missing", "::name", "Class::"):
            with self.subTest(focus=focus), self.assertRaisesRegex(InputError, "focus"):
                compare_reports(before_path=BEFORE, after_path=AFTER, focus=focus, base="a", head="b")


class CliTests(unittest.TestCase):
    def invoke(self, extra=()):
        stdout, stderr = io.StringIO(), io.StringIO()
        args = [
            "--before", str(BEFORE), "--after", str(AFTER), "--focus", FOCUS,
            "--base", "main", "--head", "fix", *extra,
        ]
        code = main(args, stdout=stdout, stderr=stderr)
        return code, stdout.getvalue(), stderr.getvalue()

    def test_markdown_is_deterministic_and_has_no_raw_logs(self):
        first = self.invoke()
        second = self.invoke()
        self.assertEqual(first, second)
        self.assertEqual(first[0], 0)
        self.assertIn("Status: **VERIFIED**", first[1])
        self.assertNotIn("stack trace", first[1])

    def test_version_matches_release(self):
        self.assertEqual(__version__, "0.2.1")

    def test_json_is_valid_and_deterministic(self):
        first = self.invoke(("--format", "json"))
        second = self.invoke(("--format", "json"))
        self.assertEqual(first, second)
        self.assertTrue(json.loads(first[1])["verified"])

    def test_markdown_escapes_html_and_markdown_in_labels(self):
        stdout, stderr = io.StringIO(), io.StringIO()
        code = main(
            ["--before", str(BEFORE), "--after", str(AFTER), "--focus", FOCUS,
             "--base", '<script>alert(1)</script>', "--head", "[click](javascript:bad)"],
            stdout=stdout,
            stderr=stderr,
        )
        self.assertEqual(code, 0)
        output = stdout.getvalue()
        self.assertNotIn("<script>", output)
        self.assertIn("` [click](javascript:bad) `", output)
        self.assertIn(chr(92) + "u003cscript" + chr(92) + "u003e", output)

    def test_input_error_returns_two_without_report(self):
        stdout, stderr = io.StringIO(), io.StringIO()
        code = main(
            ["--before", "missing.xml", "--after", str(AFTER), "--focus", FOCUS,
             "--base", "a", "--head", "b"],
            stdout=stdout,
            stderr=stderr,
        )
        self.assertEqual(code, 2)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("input error", stderr.getvalue())

    def test_valid_but_unqualified_evidence_returns_one(self):
        stdout, stderr = io.StringIO(), io.StringIO()
        code = main(
            ["--before", str(BEFORE), "--after", str(AFTER), "--focus", FOCUS,
             "--base", "same", "--head", "same", "--format", "json"],
            stdout=stdout,
            stderr=stderr,
        )
        self.assertEqual(code, 1)
        self.assertFalse(json.loads(stdout.getvalue())["verified"])
        self.assertEqual(stderr.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
