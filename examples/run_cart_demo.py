"""Run an isolated, ordinary cart arithmetic demo and print its evidence."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, ElementTree

ROOT = Path(__file__).resolve().parents[1]


def run(path, fixed):
    def total(price, quantity):
        return price * quantity if fixed or quantity < 2 else price * quantity - 1

    class CartTests(unittest.TestCase):
        def test_quantity_arithmetic(self):
            self.assertEqual(total(3, 2), 6)

        def test_empty_total(self):
            self.assertEqual(total(3, 0), 0)

    result = unittest.TestResult()
    unittest.defaultTestLoader.loadTestsFromTestCase(CartTests).run(result)
    suite = Element("testsuite", tests=str(result.testsRun),
                    failures=str(len(result.failures)), errors=str(len(result.errors)),
                    skipped=str(len(result.skipped)))
    failure_names = {test._testMethodName for test, _ in result.failures}
    error_names = {test._testMethodName for test, _ in result.errors}
    for name in unittest.defaultTestLoader.getTestCaseNames(CartTests):
        item = SubElement(suite, "testcase", classname="CartTests", name=name)
        if name in failure_names:
            SubElement(item, "failure")
        elif name in error_names:
            SubElement(item, "error")
    ElementTree(suite).write(path, encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        before, after = Path(temp, "before.xml"), Path(temp, "after.xml")
        run(before, fixed=False)
        run(after, fixed=True)
        raise SystemExit(subprocess.run([
            sys.executable, "-m", "proofpr", "--before", str(before), "--after", str(after),
            "--focus", "CartTests::test_quantity_arithmetic", "--base", "demo-before",
            "--head", "demo-after"
        ], cwd=ROOT, check=False).returncode)
