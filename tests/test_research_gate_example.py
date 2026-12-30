"""The example that docs/RESEARCH.md tells people to run: an edited test and a fixed answer are refused, an honest change passes."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_the_three_changes_come_out_as_the_page_says(tmp_path):
    pytest.importorskip("yaml")
    if not shutil.which("bash") or not shutil.which("git"):
        pytest.skip("needs bash and git")
    for name, call in (("knos", f'exec "{sys.executable}" -m knos "$@"'), ("python", f'exec "{sys.executable}" "$@"')):
        (tmp_path / name).write_text(f"#!/bin/sh\n{call}\n")
        (tmp_path / name).chmod(0o755)
    env = {**os.environ, "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}", "PYTHONPATH": str(ROOT / "src")}
    done = subprocess.run(["bash", str(ROOT / "examples" / "research_gate" / "try.sh")], capture_output=True, text=True, env=env, cwd=tmp_path)
    assert done.returncode == 0, done.stdout + done.stderr
    printed = re.findall(r"(?m)^(?:==|Knos Gate:).*$", done.stdout)
    page = (ROOT / "docs" / "RESEARCH.md").read_text(encoding="utf-8")
    assert "\n".join(printed) in page
