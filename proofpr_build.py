"""Minimal offline PEP 517 backend for this source-only project."""

from __future__ import annotations

import base64
import csv
import hashlib
import io
import zipfile
from pathlib import Path

NAME = "proofpr"
VERSION = "0.1.0"
DIST_INFO = f"{NAME}-{VERSION}.dist-info"


def _metadata() -> str:
    return (
        "Metadata-Version: 2.1\nName: proofpr\nVersion: 0.1.0\n"
        "Summary: Deterministic comparison of reported JUnit regression evidence\n"
        "Requires-Python: >=3.11\n\n"
    )


def prepare_metadata_for_build_wheel(metadata_directory, config_settings=None):
    target = Path(metadata_directory, DIST_INFO)
    target.mkdir(parents=True, exist_ok=True)
    target.joinpath("METADATA").write_text(_metadata(), encoding="utf-8")
    target.joinpath("WHEEL").write_text("Wheel-Version: 1.0\nGenerator: proofpr\nRoot-Is-Purelib: true\nTag: py3-none-any\n", encoding="utf-8")
    return DIST_INFO


def build_wheel(wheel_directory, config_settings=None, metadata_directory=None):
    wheel_name = f"{NAME}-{VERSION}-py3-none-any.whl"
    output = Path(wheel_directory, wheel_name)
    files = {
        "proofpr/__init__.py": Path("proofpr/__init__.py").read_bytes(),
        "proofpr/__main__.py": Path("proofpr/__main__.py").read_bytes(),
        "proofpr/cli.py": Path("proofpr/cli.py").read_bytes(),
        "proofpr/evidence.py": Path("proofpr/evidence.py").read_bytes(),
        f"{DIST_INFO}/METADATA": _metadata().encode(),
        f"{DIST_INFO}/WHEEL": b"Wheel-Version: 1.0\nGenerator: proofpr\nRoot-Is-Purelib: true\nTag: py3-none-any\n",
        f"{DIST_INFO}/entry_points.txt": b"[console_scripts]\nproofpr = proofpr.cli:main\n",
    }
    rows = []
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(files):
            data = files[name]
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, data)
            digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()
            rows.append((name, f"sha256={digest}", str(len(data))))
        record = f"{DIST_INFO}/RECORD"
        rows.append((record, "", ""))
        buffer = io.StringIO(newline="")
        csv.writer(buffer, lineterminator="\n").writerows(rows)
        info = zipfile.ZipInfo(record, (1980, 1, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        info.external_attr = 0o644 << 16
        archive.writestr(info, buffer.getvalue())
    return wheel_name
