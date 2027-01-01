"""No ``${{ }}`` expression inside a ``run:`` script.

An expression is substituted into the script before the shell sees it, so text
derived from the spec, a PR title or a branch name can run as commands
(docs.github.com/en/actions/reference/security/secure-use). Values reach
scripts through ``env:`` and are read as shell variables instead.
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import yaml

WORKFLOWS = Path(__file__).resolve().parent.parent / ".github" / "workflows"


def _steps(workflow: str) -> list[dict[str, Any]]:
    doc = yaml.safe_load((WORKFLOWS / workflow).read_text())
    return [step for job in doc["jobs"].values() for step in job.get("steps", [])]


def test_no_expression_in_any_run_script() -> None:
    offenders = [
        f"{path.name}: {step.get('name') or step.get('id') or step['run'][:40]}"
        for path in sorted(WORKFLOWS.glob("*.yml"))
        for step in _steps(path.name)
        if "run" in step and "${{" in step["run"]
    ]
    assert offenders == []


def test_message_step_keeps_a_hostile_report_literal(tmp_path: Path) -> None:
    step = next(s for s in _steps("regenerate.yml") if s.get("id") == "message")
    pwned = tmp_path / "pwned"
    report = f"removed `GET /x`\n$(touch {pwned})\nEOF\nbody_x"
    out = tmp_path / "output"
    out.touch()
    result = subprocess.run(  # noqa: S603
        ["bash", "-e", "-c", step["run"]],  # noqa: S607
        cwd=tmp_path,
        env={
            "PATH": "/usr/bin:/bin",
            "GITHUB_OUTPUT": str(out),
            "BREAKING": "true",
            "REPORT": report,
        },
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert not pwned.exists()
    assert f"removed `GET /x`\n$(touch {pwned})\nEOF\nbody_x\n" in out.read_text()
