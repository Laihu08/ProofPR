"""Build-independent smoke test for a clean, offline ProofPR wheel install."""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import tempfile
import venv


BEFORE = """<testsuite tests="2" failures="1" errors="0" skipped="0">
<testcase classname="Cart Tests" name="quantity arithmetic"><failure/></testcase>
<testcase classname="Cart Tests" name="empty total"/>
</testsuite>
"""
AFTER = """<testsuite tests="2" failures="0" errors="0" skipped="0">
<testcase classname="Cart Tests" name="quantity arithmetic"/>
<testcase classname="Cart Tests" name="empty total"/>
</testsuite>
"""
FOCUS = "Cart Tests::quantity arithmetic"


def run(
    command: list[str], *, cwd: Path, io_encoding: str = "utf-8"
) -> subprocess.CompletedProcess[str]:
    env = {key: value for key, value in os.environ.items() if key.upper() not in {"PYTHONPATH", "PYTHONHOME"}}
    env["PYTHONIOENCODING"] = io_encoding
    return subprocess.run(
        command, cwd=cwd, env=env, encoding="utf-8", errors="replace",
        capture_output=True, check=False, timeout=30,
    )


def require(
    condition: bool,
    message: str,
    result: subprocess.CompletedProcess[str] | None = None,
) -> None:
    if condition:
        return
    if result is not None:
        message += f"\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}"
    raise RuntimeError(message)


def venv_commands(environment: Path) -> tuple[Path, Path]:
    if os.name == "nt":
        bindir = environment / "Scripts"
        return bindir / "python.exe", bindir / "proofpr.exe"
    bindir = environment / "bin"
    return bindir / "python", bindir / "proofpr"


def main() -> int:
    wheels = sorted(Path("dist").glob("proofpr-*.whl"))
    require(len(wheels) == 1, "expected exactly one ProofPR wheel in dist/")
    wheel = wheels[0].resolve()

    with tempfile.TemporaryDirectory(prefix="proofpr installed smoke ") as raw_temp:
        temp = Path(raw_temp)
        environment = temp / "clean environment"
        reports = temp / "test reports 日本語"
        reports.mkdir()
        before, after = reports / "before report.xml", reports / "after report.xml"
        before.write_text(BEFORE, encoding="utf-8")
        after.write_text(AFTER, encoding="utf-8")

        venv.EnvBuilder(with_pip=True).create(environment)
        python, proofpr = venv_commands(environment)
        installed = run(
            [str(python), "-m", "pip", "install", "--no-index", "--no-deps", str(wheel)], cwd=temp
        )
        require(installed.returncode == 0, "offline wheel installation failed", installed)

        common = [
            str(proofpr),
            "--before", str(before),
            "--after", str(after),
            "--focus", FOCUS,
            "--base", "demo before 測試",
            "--head", "demo after",
        ]
        markdown = run(common, cwd=temp, io_encoding="ascii")
        require(markdown.returncode == 0, "qualified Markdown exit status was not 0", markdown)
        require("Status: **VERIFIED**" in markdown.stdout, "Markdown result was not verified", markdown)

        require("demo before 測試" in markdown.stdout, "redirected Markdown was not UTF-8", markdown)

        structured = run([*common, "--format", "json"], cwd=temp)
        require(structured.returncode == 0, "qualified JSON exit status was not 0", structured)
        result = json.loads(structured.stdout)
        require(result["verified"] is True, "JSON result was not verified", structured)
        require(result["base"] == "demo before 測試", "JSON corrupted a Unicode label", structured)

        unqualified = run(
            [
                str(proofpr),
                "--before", str(before),
                "--after", str(after),
                "--focus", FOCUS,
                "--base", "same",
                "--head", "same",
                "--format", "json",
            ],
            cwd=temp,
        )
        require(unqualified.returncode == 1, "unqualified evidence exit status was not 1", unqualified)
        require(json.loads(unqualified.stdout)["verified"] is False, "exit 1 JSON was verified", unqualified)

        invalid = run(
            [
                str(proofpr),
                "--before", str(reports / "missing.xml"),
                "--after", str(after),
                "--focus", FOCUS,
                "--base", "a",
                "--head", "b",
            ],
            cwd=temp,
        )
        require(invalid.returncode == 2, "invalid input exit status was not 2", invalid)

        module = run([str(python), "-m", "proofpr", "--version"], cwd=temp)
        require(
            module.returncode == 0 and module.stdout.strip() == "proofpr 0.2.0",
            "module entry or version output failed",
            module,
        )

    print("installed wheel smoke passed: console Markdown/JSON, module entry, Unicode/spaced paths, UTF-8 Markdown, exits 0/1/2")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
