"""The provider flags: `--provider`, `--lm-provider` and `--reflection-provider`.

They replace `--credential`, `--lm-credential` and `--reflection-credential` on
`cmpnd deploy`, `cmpnd optimize` and `cmpnd optimizations continue`. The old flags
keep working for the scripts that call them, print the CLI's deprecation notice, and
stay out of the default help. A command that gets both spellings of one flag refuses.
The MCP flags, `cmpnd tool-servers create --credential` and `credentials --kind mcp`,
keep their spelling.
"""

from __future__ import annotations

import argparse

import pytest

from cmpnd import cli
from cmpnd.cli import api_client, deprecation

RENAMED = [
    (["deploy", "f.py", "qa"], "--provider", "--credential", "provider", "credential", "openai"),
    (["optimize", "gepa", "f.py", "qa"], "--provider", "--credential", "provider", "credential", "openai"),
    (
        ["optimize", "gepa", "f.py", "qa", "--reflection-model", "openai/gpt-6"],
        "--reflection-provider",
        "--reflection-credential",
        "reflection_provider",
        "reflection_credential",
        "openai",
    ),
    (["optimizations", "continue", "op_1"], "--provider", "--credential", "provider", "credential", "openai"),
]


def _parse(argv: list[str]) -> argparse.Namespace:
    return cli.parse(cli.build_parser(), argv)


@pytest.mark.parametrize(("base", "new", "old", "dest", "old_dest", "value"), RENAMED)
def test_the_provider_flag_works_without_a_notice(capsys, base, new, old, dest, old_dest, value):
    args = _parse([*base, new, value])
    assert deprecation.renamed_value(args, dest, old_dest, new=new, old=old) == value
    assert "deprecated" not in capsys.readouterr().err


@pytest.mark.parametrize(("base", "new", "old", "dest", "old_dest", "value"), RENAMED)
def test_the_credential_flag_still_works_and_names_its_replacement(capsys, base, new, old, dest, old_dest, value):
    args = _parse([*base, old, value])
    assert deprecation.renamed_value(args, dest, old_dest, new=new, old=old) == value
    assert f"warning: '{old}' is deprecated; use '{new}' instead." in capsys.readouterr().err


@pytest.mark.parametrize(("base", "new", "old", "dest", "old_dest", "value"), RENAMED)
def test_both_spellings_at_once_are_refused(base, new, old, dest, old_dest, value):
    args = _parse([*base, new, value, old, value])
    with pytest.raises(api_client.CliError) as excinfo:
        deprecation.renamed_value(args, dest, old_dest, new=new, old=old)
    assert new in str(excinfo.value) and old in str(excinfo.value)


def test_the_lm_provider_flag_repeats(capsys):
    args = _parse(["optimize", "gepa", "f.py", "qa", "--lm-provider", "judge=typesafe", "--lm-provider", "c=openai"])
    value = deprecation.renamed_value(args, "lm_provider", "lm_credential", new="--lm-provider", old="--lm-credential")
    assert value == [("judge", "typesafe"), ("c", "openai")]
    assert "deprecated" not in capsys.readouterr().err


def test_the_lm_credential_flag_still_repeats_and_warns(capsys):
    args = _parse(
        ["optimize", "gepa", "f.py", "qa", "--lm-credential", "judge=typesafe", "--lm-credential", "c=openai"]
    )
    value = deprecation.renamed_value(args, "lm_provider", "lm_credential", new="--lm-provider", old="--lm-credential")
    assert value == [("judge", "typesafe"), ("c", "openai")]
    assert "warning: '--lm-credential' is deprecated; use '--lm-provider' instead." in capsys.readouterr().err


def test_lm_provider_and_lm_credential_together_are_refused():
    args = _parse(["optimize", "gepa", "f.py", "qa", "--lm-provider", "judge=typesafe", "--lm-credential", "c=openai"])
    with pytest.raises(api_client.CliError):
        deprecation.renamed_value(args, "lm_provider", "lm_credential", new="--lm-provider", old="--lm-credential")


@pytest.mark.parametrize(
    ("argv", "shown", "hidden"),
    [
        (["deploy", "--help"], ["--provider"], ["--credential"]),
        (
            ["optimize", "--help"],
            ["--provider", "--lm-provider", "--reflection-provider"],
            ["--credential", "--lm-credential", "--reflection-credential"],
        ),
        (["optimizations", "continue", "--help"], ["--provider"], ["--credential"]),
    ],
)
def test_the_help_shows_only_the_provider_flags(capsys, argv, shown, hidden):
    with pytest.raises(SystemExit):
        _parse(argv)
    out = capsys.readouterr().out
    for flag in shown:
        assert flag in out
    for flag in hidden:
        assert f"{flag} " not in out and f"{flag}\n" not in out


def test_the_tool_server_credential_flag_keeps_its_spelling(capsys):
    args = _parse(["tool-servers", "create", "--url", "https://mcp.example.com/mcp", "--credential", "exa-prod"])
    assert args.credential == "exa-prod"
    assert "deprecated" not in capsys.readouterr().err
