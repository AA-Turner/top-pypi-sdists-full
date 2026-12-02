"""`cmpnd deploy --lm-override KEY=VALUE` sends the deploy's ``lm_overrides``.

Each value parses as its key's type, and a key that is not an LM setting is refused at parse
time, naming the nearest one, before the source is staged.
"""

from __future__ import annotations

import argparse
import json

import httpx
import pytest

from cmpnd import cli
from cmpnd.cli import api_client
from cmpnd.cli.commands import top
from tests.test_cli.test_top import _cli_client, _deploy_args
from tests.test_deploy import _CREATE_BODY, _platform, _Script


def _parse(argv: list[str]) -> argparse.Namespace:
    return cli.parse(cli.build_parser(), argv)


def test_the_flag_repeats():
    args = _parse(
        ["deploy", "f.py", "qa", "--lm-override", "reasoning_effort=high", "--lm-override", "temperature=0.2"]
    )
    assert args.lm_override == ["reasoning_effort=high", "temperature=0.2"]


def test_without_the_flag_there_is_none():
    assert _parse(["deploy", "f.py", "qa"]).lm_override is None


def test_an_unknown_key_is_refused_at_parse_time_naming_the_nearest(capsys):
    with pytest.raises(SystemExit):
        _parse(["deploy", "f.py", "qa", "--lm-override", "temprature=0.2"])
    err = capsys.readouterr().err
    assert "'temprature' is not an LM setting" in err
    assert "Did you mean temperature?" in err


def test_a_value_of_the_wrong_type_is_refused_at_parse_time(capsys):
    with pytest.raises(SystemExit):
        _parse(["deploy", "f.py", "qa", "--lm-override", "max_tokens=lots"])
    assert "max_tokens takes an integer" in capsys.readouterr().err


def test_the_help_names_the_flag(capsys):
    with pytest.raises(SystemExit):
        _parse(["deploy", "--help"])
    assert "--lm-override KEY=VALUE" in capsys.readouterr().out


def test_a_key_given_twice_is_refused_before_staging(tmp_path):
    args = _deploy_args(str(tmp_path / "missing.py"))
    args.lm_override = ["temperature=0.1", "temperature=0.2"]
    with pytest.raises(api_client.CliError, match=r"--lm-override: temperature is given more than once"):
        top.cmd_deploy(_cli_client(), args)


def test_the_overrides_reach_the_create_body(tmp_path):
    """A real staging child and a real httpx client: the typed values travel as ``lm_overrides``."""
    path = tmp_path / "program.py"
    path.write_text('import dspy\nprogram = dspy.Predict("question -> answer")\n')
    args = _deploy_args(str(path), program_name=None)
    args.lm_override = ["reasoning_effort=high", "max_tokens=512", "logprobs=false", "model=openai/gpt-5"]
    script = _Script(
        post=[httpx.Response(201, json={**_CREATE_BODY, "source_format": "authored"})],
        get=[httpx.Response(200, json={"deployment_id": "dep-123", "status": "ready"})],
    )

    with _platform(script):
        top.cmd_deploy(_cli_client(), args)

    [create] = script.sent("POST")
    assert json.loads(create.content)["lm_overrides"] == {
        "model": "openai/gpt-5",
        "max_tokens": 512,
        "logprobs": False,
        "reasoning_effort": "high",
    }
