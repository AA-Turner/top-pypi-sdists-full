"""`cmpnd deploy --from-candidate op_RUN/ca_CANDIDATE` states the candidate a deploy runs.

The value travels as the create body's ``from_candidate``. A value that names no candidate
is refused before anything is staged or sent. The upload goes only after the platform
echoes the candidate, and the platform's refusal of an edited instruction reaches the user
whole.
"""

from __future__ import annotations

import argparse
import json
import sys

import httpx
import pytest

from cmpnd import cli, deployment
from cmpnd.cli import api_client
from cmpnd.cli.commands import top
from tests.test_cli.test_top import _cli_client, _deploy_args
from tests.test_deploy import _CREATE_BODY, _platform, _Script

_RUN = "op_KPuid0d4UHWR"
_CANDIDATE = "ca_5OYLW5LuRlGa"
_ECHO = {"run_id": _RUN, "candidate_id": _CANDIDATE}


def _parse(argv: list[str]) -> argparse.Namespace:
    return cli.parse(cli.build_parser(), argv)


def _program(tmp_path) -> str:
    path = tmp_path / "program.py"
    path.write_text('import dspy\nprogram = dspy.Predict("question -> answer")\n')
    return str(path)


def _args(source: str, value: str | None) -> argparse.Namespace:
    args = _deploy_args(source, program_name=None)
    args.from_candidate = value
    return args


def test_the_flag_parses():
    assert _parse(["deploy", "f.py", "qa", "--from-candidate", f"{_RUN}/{_CANDIDATE}"]).from_candidate == (
        f"{_RUN}/{_CANDIDATE}"
    )
    assert _parse(["deploy", "f.py", "qa"]).from_candidate is None


@pytest.mark.parametrize("value", [_RUN, f"{_RUN}/", _CANDIDATE, f"{_CANDIDATE}/{_RUN}", f"{_RUN}/{_CANDIDATE}/x"])
def test_a_value_that_names_no_candidate_is_refused_before_staging(tmp_path, value):
    script = _Script()
    with _platform(script), pytest.raises(api_client.CliError, match="--from-candidate: .*op_RUN/ca_CANDIDATE"):
        top.cmd_deploy(_cli_client(), _args(str(tmp_path / "missing.py"), value))
    assert script.requests == []


def test_the_candidate_reaches_the_create_body(tmp_path, capsys):
    script = _Script(
        post=[httpx.Response(201, json={**_CREATE_BODY, "source_format": "authored", "from_candidate": _ECHO})],
        get=[httpx.Response(200, json={"deployment_id": "dep-123", "status": "ready"})],
    )
    with _platform(script):
        top.cmd_deploy(_cli_client(), _args(_program(tmp_path), f"{_RUN}/{_CANDIDATE}"))
    [create] = script.sent("POST")
    assert json.loads(create.content)["from_candidate"] == _ECHO
    assert script.count("PUT") == 1
    assert f"deploy: runs candidate {_CANDIDATE} of optimization {_RUN}" in capsys.readouterr().err


def test_a_create_answer_without_the_echo_stops_the_upload(tmp_path):
    script = _Script(post=[httpx.Response(201, json={**_CREATE_BODY, "source_format": "authored"})])
    with _platform(script), pytest.raises(RuntimeError, match=f"did not record candidate {_CANDIDATE}"):
        top.cmd_deploy(_cli_client(), _args(_program(tmp_path), f"{_RUN}/{_CANDIDATE}"))
    assert script.count("PUT") == 0


def test_the_refusal_of_an_edited_instruction_reaches_the_user(tmp_path):
    message = (
        'the uploaded program\'s instruction for "answer" differs from candidate ca_5OYLW5LuRlGa. The '
        'candidate\'s starts "Answer with the word `correct`.", and the upload\'s starts "Answer briefly.". '
        "Copy the instruction from `cmpnd optimizations candidates op_KPuid0d4UHWR --full`"
    )
    script = _Script(
        post=[httpx.Response(201, json={**_CREATE_BODY, "source_format": "authored", "from_candidate": _ECHO})],
        put=[httpx.Response(422, json={"error": message, "error_code": "candidate_mismatch", "component": "answer"})],
    )
    with _platform(script), pytest.raises(RuntimeError) as caught:
        top.cmd_deploy(_cli_client(), _args(_program(tmp_path), f"{_RUN}/{_CANDIDATE}"))
    assert str(caught.value) == f"Failed to upload deployment ZIP: HTTP 422\n  {message}"


def test_from_candidate_body_reads_one_candidate():
    assert deployment.from_candidate_body(f" {_RUN}/{_CANDIDATE} ") == _ECHO
    with pytest.raises(ValueError, match="names no candidate"):
        deployment.from_candidate_body(_RUN)


def test_candidates_full_prints_each_instruction_exactly(monkeypatch, capsys):
    """A user copies an instruction from `candidates --full`, so the output keeps every
    character the candidate stores: long lines, inner newlines and a trailing newline."""
    stored = "Answer with the word `correct`.\n\n" + "Think step by step. " * 20 + "\n"
    payload = {"candidates": [{"candidate_id": _CANDIDATE, "instructions": {"answer": stored, "topic": "Name it."}}]}

    def get(self, path, params=None):
        assert params == {"include": "instructions"}
        return payload

    monkeypatch.setattr(api_client.ApiClient, "get", get)
    monkeypatch.setattr(api_client, "resolve_config", lambda args: ("ct_test_key", "http://localhost:3000"))
    monkeypatch.setattr(sys, "argv", ["cmpnd", "optimizations", "candidates", _RUN, "--full"])
    cli.main()
    printed = json.loads(capsys.readouterr().out)
    assert printed["candidates"][0]["instructions"] == {"answer": stored, "topic": "Name it."}
