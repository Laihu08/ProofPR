"""Command-line interface for ProofPR."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence, TextIO

from . import __version__
from .evidence import InputError, compare_reports, render_markdown


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="proofpr",
        description="Compare trusted baseline and candidate JUnit XML reports.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--before", required=True, type=Path, help="baseline JUnit XML")
    parser.add_argument("--after", required=True, type=Path, help="candidate JUnit XML")
    parser.add_argument("--focus", required=True, help="exact test identity, CLASS::NAME")
    parser.add_argument("--base", required=True, help="baseline label")
    parser.add_argument("--head", required=True, help="candidate label")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    return parser


def main(
    argv: Sequence[str] | None = None,
    *,
    stdout: TextIO | None = None,
    stderr: TextIO | None = None,
) -> int:
    out = stdout if stdout is not None else sys.stdout
    err = stderr if stderr is not None else sys.stderr
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
        report = compare_reports(
            before_path=args.before,
            after_path=args.after,
            focus=args.focus,
            base=args.base,
            head=args.head,
        )
    except InputError as exc:
        print(f"proofpr: input error: {exc}", file=err)
        return 2

    if args.format == "json":
        payload = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=True) + "\n"
    else:
        payload = render_markdown(report)
    # Redirected stdout can default to a legacy code page. Emit UTF-8 at the
    # shell boundary without replacing an explicitly supplied text stream.
    if stdout is None and hasattr(out, "buffer"):
        out.buffer.write(payload.encode("utf-8"))
    else:
        out.write(payload)
    return 0 if report["verified"] else 1
