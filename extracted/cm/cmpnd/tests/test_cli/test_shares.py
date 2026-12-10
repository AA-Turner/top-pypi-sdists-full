"""An agent shares a trace or an optimization run, and lists what its org shares, without a browser."""

from __future__ import annotations

import argparse
from unittest import mock

import httpx
import pytest

from cmpnd.cli.api_client import ApiClient, CliError
from cmpnd.cli.commands import optimizations, shares, traces

TRACE_ID = "3f2a8c1e-0000-4000-8000-0000000000aa"
RUN_ID = "op_000000000001"


def _parse(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers()
    traces.register(sub)
    optimizations.register(sub)
    shares.register(sub)
    return parser.parse_args(argv)


class TestShareCommands:
    def test_traces_share_puts_the_trace_share_and_returns_its_link(self, mock_client):
        share = {
            "id": "sh_1",
            "kind": "trace",
            "resource_id": TRACE_ID,
            "url": f"https://x.example/ui/traces/{TRACE_ID}",
        }
        mock_client.put.return_value = share
        args = _parse(["traces", "share", TRACE_ID])
        assert args.func(mock_client, args) == share
        mock_client.put.assert_called_once_with(f"/api/v1/shares/trace/{TRACE_ID}")

    def test_traces_share_resolves_a_prefix_first(self, mock_client):
        mock_client.get.return_value = {"trace_ids": [TRACE_ID], "has_more": False}
        mock_client.put.return_value = {"id": "sh_1"}
        args = _parse(["traces", "share", "3f2a8c1e"])
        args.func(mock_client, args)
        mock_client.put.assert_called_once_with(f"/api/v1/shares/trace/{TRACE_ID}")

    def test_traces_unshare_deletes_the_trace_share(self, mock_client):
        args = _parse(["traces", "unshare", TRACE_ID])
        assert args.func(mock_client, args) == {"unshared": TRACE_ID}
        mock_client.delete.assert_called_once_with(f"/api/v1/shares/trace/{TRACE_ID}")

    def test_optimizations_share_and_unshare_name_the_run(self, mock_client):
        mock_client.put.return_value = {"id": "sh_2", "kind": "optimization", "resource_id": RUN_ID}
        args = _parse(["optimizations", "share", RUN_ID])
        assert args.func(mock_client, args)["resource_id"] == RUN_ID
        mock_client.put.assert_called_once_with(f"/api/v1/shares/optimization/{RUN_ID}")
        args = _parse(["optimizations", "unshare", RUN_ID])
        assert args.func(mock_client, args) == {"unshared": RUN_ID}
        mock_client.delete.assert_called_once_with(f"/api/v1/shares/optimization/{RUN_ID}")

    def test_shares_list_asks_for_the_kind_and_page(self, mock_client):
        mock_client.get.return_value = {"shares": []}
        args = _parse(["shares", "list", "--kind", "optimization", "--limit", "10", "--cursor", "c1"])
        args.func(mock_client, args)
        mock_client.get.assert_called_once_with(
            "/api/v1/shares", params={"limit": "10", "kind": "optimization", "cursor": "c1"}
        )


class TestSharesOnTheWire:
    """What `share` sends, and how a refusal reaches the agent, over a real client."""

    def _over_the_wire(self, answer: httpx.Response):
        sent: list[httpx.Request] = []

        def handle(request: httpx.Request) -> httpx.Response:
            sent.append(request)
            return answer

        real = httpx.Client
        return sent, mock.patch(
            "httpx.Client",
            lambda **kwargs: real(**kwargs, transport=httpx.MockTransport(handle)),
        )

    def test_share_sends_a_bodyless_put_and_prints_the_link(self):
        client = ApiClient(api_key="test-key", endpoint="http://localhost:3000")
        link = f"http://localhost:3000/ui/traces/{TRACE_ID}"
        sent, transport = self._over_the_wire(
            httpx.Response(200, json={"id": "sh_1", "kind": "trace", "resource_id": TRACE_ID, "url": link})
        )
        args = _parse(["traces", "share", TRACE_ID])
        with transport:
            share = args.func(client, args)
        assert share["url"] == link
        assert sent[0].method == "PUT"
        assert sent[0].url.path == f"/api/v1/shares/trace/{TRACE_ID}"
        assert sent[0].content == b""

    def test_unsharing_what_the_org_does_not_share_names_the_list_command(self):
        client = ApiClient(api_key="test-key", endpoint="http://localhost:3000")
        _, transport = self._over_the_wire(
            httpx.Response(
                404,
                json={
                    "error": "Your organization does not share this optimization; "
                    "list what it shares with `cmpnd shares list`",
                    "error_code": "share_not_found",
                    "kind": "optimization",
                    "resource_id": RUN_ID,
                    "remedy": {"steps": [{"kind": "command", "command": "cmpnd shares list"}]},
                },
            )
        )
        args = _parse(["optimizations", "unshare", RUN_ID])
        with transport, pytest.raises(CliError, match="cmpnd shares list"):
            args.func(client, args)
