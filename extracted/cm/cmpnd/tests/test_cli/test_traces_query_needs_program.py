"""`cmpnd traces list -q` names one program.

Serve runs ``q`` only inside one program and refuses a search with ``q`` and no
program filter. The CLI refuses the same search before it sends anything, in the
flags the user typed. Each test drives a real ``httpx.Client`` over an
``httpx.MockTransport`` and asserts on the requests it captured.
"""

from __future__ import annotations

import argparse
import json

import httpx
import pytest

from cmpnd.cli import api_client
from cmpnd.cli.commands import traces


@pytest.fixture
def sent(monkeypatch: pytest.MonkeyPatch) -> list[httpx.Request]:
    """Every request a client builds goes to a mock transport that answers one trace."""
    seen: list[httpx.Request] = []

    def answer(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"traces": [{"trace_id": "t1"}], "total": 1})

    original = httpx.Client
    monkeypatch.setattr(
        httpx,
        "Client",
        lambda *args, **kwargs: original(*args, transport=httpx.MockTransport(answer), **kwargs),
    )
    return seen


def _cli_list(*flags: str) -> object:
    parser = argparse.ArgumentParser(prog="cmpnd")
    traces.register(parser.add_subparsers(dest="resource"))
    args = parser.parse_args(["traces", "list", *flags])
    return args.func(api_client.ApiClient(api_key="ct_test_key", endpoint="https://example.test"), args)


def test_dash_q_without_a_program_exits_before_any_request(sent):
    with pytest.raises(api_client.CliError, match=r"-q searches inside one program.*--program"):
        _cli_list("-q", "charged twice", "--since", "7d")
    assert sent == []


def test_dash_q_with_a_program_posts_both(sent):
    _cli_list("--program", "support-triage", "-q", "charged twice")
    (request,) = sent
    assert request.method == "POST" and request.url.path == "/api/v1/traces/search"
    body = json.loads(request.content)
    assert body["q"] == "charged twice" and body["program_name"] == "support-triage"


def test_the_query_help_says_it_needs_a_program():
    parser = argparse.ArgumentParser()
    traces._add_list_args(parser)
    query = next(action for action in parser._actions if "--query" in action.option_strings)
    assert "--program" in (query.help or "")
