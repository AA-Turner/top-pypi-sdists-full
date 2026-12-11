"""Unit tests for `cmpnd notices`."""

from __future__ import annotations

import argparse

import pytest

from cmpnd.cli.commands import notices


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cmpnd")
    sub = parser.add_subparsers(dest="resource")
    notices.register(sub)
    return parser


def _run(mock_client, *argv: str):
    args = _build_parser().parse_args(["notices", *argv])
    return args.func(mock_client, args)


class TestList:
    def test_a_program_id_lists_its_notices(self, mock_client):
        mock_client.get.return_value = {"notices": []}
        _run(mock_client, "list", "p_0123456789Ab")
        mock_client.get.assert_called_once_with("/api/v1/notices", params={"program_id": "p_0123456789Ab"})

    def test_a_program_name_is_looked_up_first(self, mock_client):
        mock_client.get.side_effect = [{"program_id": "p_0123456789Ab", "trashed": False}, {"notices": []}]
        _run(mock_client, "list", "trend-spotter")
        assert mock_client.get.call_args_list[0].args == ("/api/v1/programs/by-name/trend-spotter",)
        assert mock_client.get.call_args_list[1].args == ("/api/v1/notices",)
        assert mock_client.get.call_args_list[1].kwargs == {"params": {"program_id": "p_0123456789Ab"}}

    def test_deployment_narrows_the_list(self, mock_client):
        mock_client.get.return_value = {"notices": []}
        _run(mock_client, "list", "p_0123456789Ab", "--deployment", "d_0123456789Ab")
        mock_client.get.assert_called_once_with(
            "/api/v1/notices", params={"program_id": "p_0123456789Ab", "deployment_id": "d_0123456789Ab"}
        )

    def test_kind_limit_and_cursor_page_the_list(self, mock_client):
        mock_client.get.return_value = {"notices": []}
        _run(
            mock_client,
            "list",
            "p_0123456789Ab",
            "--kind",
            "eval_failed",
            "--limit",
            "20",
            "--cursor",
            "1765400000.dn_x",
        )
        mock_client.get.assert_called_once_with(
            "/api/v1/notices",
            params={"program_id": "p_0123456789Ab", "kind": "eval_failed", "limit": "20", "cursor": "1765400000.dn_x"},
        )

    def test_an_unknown_kind_is_refused_before_any_call(self, mock_client, capsys):
        with pytest.raises(SystemExit):
            _build_parser().parse_args(["notices", "list", "p_0123456789Ab", "--kind", "exploded"])
        assert "invalid choice" in capsys.readouterr().err
        mock_client.get.assert_not_called()

    def test_the_answer_is_the_servers(self, mock_client):
        answer = {"notices": [{"id": "dn_1", "kind": "eval_failed"}]}
        mock_client.get.return_value = answer
        assert _run(mock_client, "list", "p_0123456789Ab") == answer


class TestMarkSeen:
    def test_one_notice(self, mock_client):
        mock_client.post.return_value = {"id": "dn_0123456789Ab", "seen_at": "2026-11-25T21:00:00Z"}
        _run(mock_client, "mark-seen", "dn_0123456789Ab")
        mock_client.post.assert_called_once_with("/api/v1/notices/dn_0123456789Ab/seen")

    def test_every_notice_on_a_deployment(self, mock_client):
        mock_client.post.return_value = {"marked": 0}
        _run(mock_client, "mark-seen", "--deployment", "d_0123456789Ab")
        mock_client.post.assert_called_once_with("/api/v1/deployments/d_0123456789Ab/notices/seen")

    @pytest.mark.parametrize("argv", [["mark-seen"], ["mark-seen", "dn_1", "--deployment", "d_1"]])
    def test_names_exactly_one_target(self, argv, capsys):
        with pytest.raises(SystemExit):
            _build_parser().parse_args(["notices", *argv])
        err = capsys.readouterr().err
        assert "is required" in err or "not allowed with" in err
