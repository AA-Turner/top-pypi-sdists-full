"""Every command that can print JSON takes ``--json``, and a bad flag names its command.

A user who learns ``--json`` on one command expects it on every other, even
where JSON is already the default, as on ``cmpnd traces show``. The walk below
covers the whole argparse tree, so a command added later cannot miss the flag.
"""

from __future__ import annotations

import argparse
from collections.abc import Iterator

import pytest

from cmpnd import cli
from cmpnd.cli import api_client, credentials


def _commands(parser: argparse.ArgumentParser, path: tuple[str, ...] = ()) -> Iterator[tuple[str, ...]]:
    """The path of every parser that runs a handler, aliases included."""
    if parser.get_default("func") is not None:
        yield path
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            for name, child in action.choices.items():
                yield from _commands(child, (*path, name))


def _parser_at(root: argparse.ArgumentParser, path: tuple[str, ...]) -> argparse.ArgumentParser:
    parser = root
    for name in path:
        sub = next(a for a in parser._actions if isinstance(a, argparse._SubParsersAction))
        parser = sub.choices[name]
    return parser


def _options(parser: argparse.ArgumentParser) -> set[str]:
    return {option for action in parser._actions for option in action.option_strings}


@pytest.fixture
def root() -> argparse.ArgumentParser:
    # The operator commands register only for a key `cmpnd login --admin` stored;
    # they print JSON too.
    credentials.save(api_client.resolve_endpoint(None), "k", org_id="o_ops", admin=True)
    return cli.build_parser()


def test_every_command_takes_json_unless_it_has_no_json_form(root: argparse.ArgumentParser) -> None:
    commands = list(_commands(root))
    assert len(commands) > 100, "the walk missed the tree"
    without_json = {tuple(name.split()) for name in cli.COMMANDS_WITHOUT_JSON}
    missing = [
        " ".join(path)
        for path in commands
        if path not in without_json and "--json" not in _options(_parser_at(root, path))
    ]
    assert missing == [], f"these commands print JSON but refuse --json: {missing}"


def test_every_command_without_json_exists_and_takes_no_json(root: argparse.ArgumentParser) -> None:
    commands = set(_commands(root))
    for name in cli.COMMANDS_WITHOUT_JSON:
        path = tuple(name.split())
        assert path in commands, f"{name!r} is listed as having no JSON form but is no command"
        assert "--json" not in _options(_parser_at(root, path)), f"{name!r} has no JSON form but takes --json"


@pytest.mark.parametrize(
    "argv",
    [
        ["traces", "show", "t_1", "--json"],
        ["deployments", "show", "d_0123456789Ab", "--json"],
        ["inspect", "d_0123456789Ab", "--json"],
        ["org", "members", "pending", "--json"],
    ],
)
def test_json_is_accepted_where_it_is_the_default(root: argparse.ArgumentParser, argv: list[str]) -> None:
    assert cli.parse(root, argv).json is True


def test_a_bad_flag_prints_the_subcommands_usage(
    root: argparse.ArgumentParser, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit) as caught:
        cli.parse(root, ["traces", "show", "t_1", "--bogus"])
    assert caught.value.code == 2
    err = capsys.readouterr().err
    assert "usage: cmpnd traces show" in err
    assert "cmpnd traces show: error: unrecognized arguments: --bogus" in err


def test_a_bad_flag_on_a_group_prints_the_groups_usage(
    root: argparse.ArgumentParser, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit):
        cli.parse(root, ["org", "members", "pending", "--bogus"])
    assert "usage: cmpnd org members pending" in capsys.readouterr().err
