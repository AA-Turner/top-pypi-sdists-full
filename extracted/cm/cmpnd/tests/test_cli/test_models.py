"""Unit tests for `cmpnd models`."""

from __future__ import annotations

import argparse

import pytest

from cmpnd.cli import api_client
from cmpnd.cli.commands import models


def _run(mock_client, *argv: str):
    parser = argparse.ArgumentParser(prog="cmpnd")
    models.register(parser.add_subparsers(dest="resource"))
    args = parser.parse_args(["models", *argv])
    return args.func(mock_client, args)


class TestList:
    def test_no_flags_take_the_servers_defaults(self, mock_client):
        mock_client.get.return_value = {"window": "all", "models": [], "count": 0}
        result = _run(mock_client, "list")
        mock_client.get.assert_called_once_with("/api/v1/models", params={})
        assert result["count"] == 0

    def test_flags_become_the_routes_query(self, mock_client):
        mock_client.get.return_value = {"models": []}
        _run(mock_client, "list", "--window", "7d", "--order-by", "cost", "--asc", "--limit", "20", "--cursor", "after")
        mock_client.get.assert_called_once_with(
            "/api/v1/models",
            params={"window": "7d", "order_by": "cost", "order_direction": "asc", "limit": "20", "cursor": "after"},
        )

    @pytest.mark.parametrize("limit", ["0", "501"])
    def test_a_limit_out_of_range_is_refused_before_the_request(self, mock_client, limit):
        with pytest.raises(api_client.CliError, match="--limit"):
            _run(mock_client, "list", "--limit", limit)
        mock_client.get.assert_not_called()

    def test_an_unknown_window_is_refused_by_the_parser(self, mock_client):
        with pytest.raises(SystemExit):
            _run(mock_client, "list", "--window", "1d")


def test_the_cli_registers_models():
    from cmpnd.cli import build_parser

    args = build_parser().parse_args(["models", "list"])
    assert args.func is models.handle_list
