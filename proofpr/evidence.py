"""Strict JUnit parsing and deterministic evidence comparison."""

from __future__ import annotations

import re
import stat
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

MAX_REPORT_BYTES = 5 * 1024 * 1024
MAX_DEPTH = 64
_SUITE_TAGS = {"testsuite", "testsuites"}
_METADATA = {"properties", "system-out", "system-err"}
_CASE_METADATA = {"properties", "system-out", "system-err"}
_COUNT_KEYS = {"tests": None, "failures": "failure", "errors": "error", "skipped": "skipped", "disabled": "skipped"}
_OUTCOMES = {"pass", "failure", "error", "skipped"}
_FILE_LEVEL_OUTCOMES = {"error", "skipped"}
_ATTRIBUTE_OUTCOMES = {
    "pass": "pass",
    "passed": "pass",
    "success": "pass",
    "successful": "pass",
    "failure": "failure",
    "failed": "failure",
    "error": "error",
    "errored": "error",
    "skip": "skipped",
    "skipped": "skipped",
    "disabled": "skipped",
    "notrun": "skipped",
    "not run": "skipped",
}
_NEUTRAL_ATTRIBUTES = {"", "run", "completed"}


class InputError(ValueError):
    """The requested comparison cannot be made safely and unambiguously."""


def _local_name(tag: object) -> str:
    if not isinstance(tag, str):
        return ""
    return tag.rsplit("}", 1)[-1]


class _NoDTD(ET.TreeBuilder):
    def doctype(self, name, pubid, system):
        raise InputError("DTD declarations are not supported")


def _read_limited(path: Path) -> str:
    try:
        if not stat.S_ISREG(path.stat().st_mode):
            raise InputError("JUnit input must be a regular file")
        with path.open("rb") as handle:
            data = handle.read(MAX_REPORT_BYTES + 1)
    except (OSError, ValueError) as exc:
        if isinstance(exc, InputError):
            raise
        raise InputError("cannot read JUnit report") from None
    if len(data) > MAX_REPORT_BYTES:
        raise InputError(f"report exceeds the {MAX_REPORT_BYTES}-byte limit")
    try:
        source = data.decode("utf-8-sig")
    except UnicodeError:
        raise InputError("JUnit input must be UTF-8") from None
    if "\x00" in source:
        raise InputError("JUnit input must be UTF-8 without NUL bytes")
    return source


def _attribute_signal(testcase: ET.Element) -> str | None:
    signals: set[str] = set()
    for attribute in ("status", "result"):
        if attribute not in testcase.attrib:
            continue
        value = testcase.attrib[attribute].strip().lower()
        if value in _NEUTRAL_ATTRIBUTES:
            continue
        outcome = _ATTRIBUTE_OUTCOMES.get(value)
        if outcome is None:
            raise InputError(f"unsupported testcase {attribute} value")
        signals.add(outcome)
    if len(signals) > 1:
        raise InputError("testcase has contradictory status attributes")
    return next(iter(signals), None)


def _outcome(testcase: ET.Element) -> str:
    children = [_local_name(child.tag) for child in testcase]
    if any(tag not in _CASE_METADATA | {"failure", "error", "skipped"} for tag in children):
        raise InputError("testcase has an unsupported element; outcome is ambiguous")
    child_signals = [tag for tag in children if tag in {"failure", "error", "skipped"}]
    if len(child_signals) > 1:
        raise InputError("testcase has repeated or contradictory outcomes")
    child_signal = next(iter(child_signals), None)
    attribute_signal = _attribute_signal(testcase)
    if child_signal and attribute_signal and child_signal != attribute_signal:
        raise InputError("testcase outcome element contradicts its status attribute")
    outcome = child_signal or attribute_signal or "pass"
    if outcome not in _OUTCOMES:  # defensive: keep the accepted set explicit
        raise InputError("testcase has an unsupported outcome")
    return outcome


def parse_report(path: Path) -> dict[tuple[str, str], str]:
    source = _read_limited(path)
    try:
        root = ET.fromstring(source, parser=ET.XMLParser(target=_NoDTD()))
    except (ET.ParseError, UnicodeError, LookupError):
        raise InputError("invalid XML in JUnit report") from None
    if _local_name(root.tag) not in _SUITE_TAGS:
        raise InputError("JUnit root must be testsuite or testsuites")

    tests: dict[tuple[str, str], str] = {}

    def visit(suite: ET.Element, depth: int) -> dict[str, int]:
        if depth > MAX_DEPTH:
            raise InputError("JUnit suite nesting exceeds the limit")
        counts = {outcome: 0 for outcome in _OUTCOMES}
        for child in suite:
            tag = _local_name(child.tag)
            if tag in _SUITE_TAGS:
                nested = visit(child, depth + 1)
                for outcome, count in nested.items():
                    counts[outcome] += count
            elif tag == "testcase" and _local_name(suite.tag) == "testsuite":
                classname = child.attrib.get("classname", "")
                name = child.attrib.get("name", "")
                if not name.strip():
                    raise InputError("testcase classname and name must be non-empty")
                outcome = _outcome(child)
                if not classname.strip():
                    # pytest records a module skipped or broken at collection time as
                    # classname="" name="<module>". Accept only those file-level
                    # outcomes: they can never count as a pass or match a focus.
                    if outcome not in _FILE_LEVEL_OUTCOMES:
                        raise InputError("testcase classname and name must be non-empty")
                    classname = ""
                identity = (classname, name)
                if identity in tests:
                    raise InputError("duplicate testcase identity")
                tests[identity] = outcome
                counts[outcome] += 1
            elif tag not in _METADATA:
                raise InputError("unsupported or non-testcase outcome in JUnit suite")
        for key, outcome in _COUNT_KEYS.items():
            if key not in suite.attrib:
                continue
            size = suite.attrib[key]
            expected = counts[outcome] if outcome else sum(counts.values())
            if not re.fullmatch(r"[0-9]{1,9}", size) or int(size) != expected:
                raise InputError(f"JUnit suite {key} count contradicts its testcases")
        return counts

    visit(root, 1)
    if not tests:
        raise InputError("JUnit report contains no testcases")
    return tests


def _parse_focus(focus: str) -> tuple[str, str]:
    classname, sep, name = focus.partition("::")
    if not sep or not classname.strip() or not name.strip():
        raise InputError("focus must use CLASS::NAME with a non-empty name")
    return classname, name


def _counts(tests: dict[tuple[str, str], str]) -> dict[str, int]:
    return {outcome: sum(value == outcome for value in tests.values()) for outcome in sorted(_OUTCOMES)}


def compare_reports(
    *, before_path: Path, after_path: Path, focus: str, base: str, head: str
) -> dict[str, Any]:
    identity = _parse_focus(focus)
    base, head = base.strip(), head.strip()
    if not base or not head:
        raise InputError("base and head labels must be non-empty")
    before = parse_report(before_path)
    after = parse_report(after_path)

    focus_present = identity in before and identity in after
    focus_fixed = focus_present and before.get(identity) == "failure" and after.get(identity) == "pass"
    regressed = sorted(
        test for test, outcome in before.items() if outcome == "pass" and after.get(test) != "pass"
    )
    candidate_clean = all(outcome not in {"failure", "error"} for outcome in after.values())
    checks = [
        {
            "id": "labels_differ",
            "passed": base != head,
            "claim": "Baseline and candidate labels differ.",
        },
        {
            "id": "focus_present",
            "passed": focus_present,
            "claim": "The exact focus test is present once in both reports.",
        },
        {
            "id": "focus_fixed",
            "passed": focus_fixed,
            "claim": "The focus reports failure before and pass after.",
        },
        {
            "id": "no_pass_regressions",
            "passed": not regressed,
            "claim": "Every previously passing test remains present and passing.",
            "affected_count": len(regressed),
        },
        {
            "id": "candidate_clean",
            "passed": candidate_clean,
            "claim": "The candidate reports no failures or errors.",
        },
    ]
    verified = all(check["passed"] for check in checks)
    return {
        "schema_version": "proofpr-report-0.1",
        "verified": verified,
        "status": "verified" if verified else "not_verified",
        "base": base,
        "head": head,
        "focus": {"class": identity[0], "name": identity[1]},
        "checks": checks,
        "summary": {"before": _counts(before), "after": _counts(after)},
    }


def _markdown_text(value: str) -> str:
    """Keep user-supplied labels and test names literal in GFM and terminals."""
    cleaned = "".join(
        f"\\u{ord(ch):04x}" if unicodedata.category(ch).startswith("C") or ch in "<>\u2028\u2029" else ch
        for ch in value
    )
    fence = "`" * (max((len(match) for match in re.findall(r"`+", cleaned)), default=0) + 1)
    return f"{fence} {cleaned} {fence}"


def render_markdown(report: dict[str, Any]) -> str:
    status = "VERIFIED" if report["verified"] else "NOT VERIFIED"
    focus = report["focus"]
    lines = [
        "# ProofPR evidence report",
        "",
        f"Status: **{status}**",
        "",
        f"- Reported base: {_markdown_text(report['base'])}",
        f"- Reported head: {_markdown_text(report['head'])}",
        f"- Focus class: {_markdown_text(focus['class'])}",
        f"- Focus name: {_markdown_text(focus['name'])}",
        "",
        "## Qualification checks",
        "",
    ]
    for check in report["checks"]:
        mark = "x" if check["passed"] else " "
        detail = ""
        if "affected_count" in check and check["affected_count"]:
            detail = f" Affected tests: {check['affected_count']}."
        lines.append(f"- [{mark}] {check['claim']}{detail}")
    lines.extend(["", "## Reported outcome counts", ""])
    for phase in ("before", "after"):
        counts = report["summary"][phase]
        lines.append(
            f"- {phase.title()}: {counts['pass']} pass, {counts['failure']} failure, "
            f"{counts['error']} error, {counts['skipped']} skipped."
        )
    lines.extend(
        [
            "",
            "This result compares reported JUnit evidence; it does not independently run, prove, or sandbox the tests.",
            "",
        ]
    )
    return "\n".join(lines)
