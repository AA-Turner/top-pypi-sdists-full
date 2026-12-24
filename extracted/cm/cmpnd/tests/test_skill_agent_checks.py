"""The skill agent test's checks treat a program the agent has not created yet as a stage
to retry. The agent test itself needs a platform and a real model, so its reading of the
CLI is tested here against a stand-in `cmpnd`.
"""

from __future__ import annotations

import datetime
from pathlib import Path
from typing import Any, cast

import pytest

from tests.real_models import test_skill_agent as skill_agent


def _run() -> skill_agent.Run:
    return skill_agent.Run(cast(Any, None), "triage", datetime.datetime.now(datetime.UTC))


def _cli_refuses(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, message: str) -> None:
    cli = tmp_path / "cmpnd"
    cli.write_text(f"#!/bin/sh\ncat >&2 <<'EOF'\nError: {message}\nEOF\nexit 1\n")
    cli.chmod(0o755)
    monkeypatch.setattr(skill_agent, "CMPND", cli)


@pytest.mark.parametrize(
    ("check", "refusal"),
    [
        (skill_agent.check_local_traces, 'no program named "triage"'),
        (skill_agent.check_deployment, "no program in your organization is named 'triage'"),
    ],
)
def test_a_program_that_does_not_exist_yet_is_a_problem_to_retry(monkeypatch, tmp_path, check, refusal):
    _cli_refuses(monkeypatch, tmp_path, refusal)
    problem = check(_run(), cast(Any, None))
    assert problem and "triage" in problem


@pytest.mark.parametrize("check", [skill_agent.check_local_traces, skill_agent.check_deployment])
def test_any_other_refusal_still_fails_the_check(monkeypatch, tmp_path, check):
    _cli_refuses(monkeypatch, tmp_path, "the API key is not valid")
    with pytest.raises(AssertionError, match="the API key is not valid"):
        check(_run(), cast(Any, None))
