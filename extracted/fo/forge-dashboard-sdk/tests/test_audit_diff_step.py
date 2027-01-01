"""The audit job's diff step, run against a stub ``git``.

In an ``if`` pipeline a failed ``git diff`` reads as "nothing changed", so the audit
is skipped and its required check passes.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest
import yaml

WORKFLOW = Path(__file__).resolve().parent.parent / ".github" / "workflows" / "ci.yml"


def run_diff_step(tmp_path: Path, git: str) -> tuple[int, str]:
    """Run the step as GitHub would: ``bash -e``, with the env: values it is given."""
    steps = yaml.safe_load(WORKFLOW.read_text())["jobs"]["audit"]["steps"]
    script = next(step["run"] for step in steps if "git diff" in step.get("run", ""))
    stub = tmp_path / "git"
    stub.write_text(f"#!/bin/sh\n{git}\n")
    stub.chmod(0o755)
    output = tmp_path / "output"
    output.write_text("")
    env = {
        **os.environ,
        "PATH": f"{tmp_path}:{os.environ['PATH']}",
        "GITHUB_OUTPUT": str(output),
        "EVENT_NAME": "pull_request",
        "BASE_SHA": "base",
    }
    done = subprocess.run(["bash", "-e", "-c", script], env=env, check=False)  # noqa: S603, S607
    return done.returncode, output.read_text()


def test_a_failed_git_diff_fails_the_step(tmp_path: Path) -> None:
    code, _ = run_diff_step(tmp_path, '[ "$1" != diff ]')
    assert code != 0


@pytest.mark.parametrize(("changed", "deps"), [("pyproject.toml", "deps=true"), ("README.md", "deps=false")])
def test_the_step_still_reads_the_diff(tmp_path: Path, changed: str, deps: str) -> None:
    assert run_diff_step(tmp_path, f'[ "$1" != diff ] || echo {changed}') == (0, f"{deps}\n")
