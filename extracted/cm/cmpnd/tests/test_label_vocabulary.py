"""The org's label vocabulary: list its keys and values, and hide or show a value.

`GET /api/v1/labels` lists keys and values with counts. `PUT` and `DELETE` on
`/api/v1/labels/hidden` hide a value from the picker and show it again, with a
`{"key", "value"}` body and a 204. The SDK's `Client.list_labels`,
`hide_label_value` and `show_label_value` and the CLI's `cmpnd labels list`,
`hide` and `show` call them.

Driven over a real `httpx.Client` on an `httpx.MockTransport`, as the wire is the subject.
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Callable
from typing import Any

import httpx
import pytest

import cmpnd
from cmpnd import _http
from cmpnd.cli import api_client
from cmpnd.cli.commands import labels as labels_command

VOCABULARY = {
    "keys": [
        {
            "key": "env",
            "trace_count": 3,
            "value_count": 2,
            "faceted": True,
            "values": [{"value": "prod", "trace_count": 2}, {"value": "staging", "trace_count": 1, "hidden": True}],
        }
    ]
}


@pytest.fixture
def wire(monkeypatch: pytest.MonkeyPatch) -> Callable[..., list[httpx.Request]]:
    def install(answer: Callable[[httpx.Request], httpx.Response] | None = None) -> list[httpx.Request]:
        seen: list[httpx.Request] = []

        def record(request: httpx.Request) -> httpx.Response:
            seen.append(request)
            if answer is not None:
                return answer(request)
            if request.method == "GET":
                return httpx.Response(200, json=VOCABULARY, request=request)
            return httpx.Response(204, request=request)

        original = httpx.Client
        monkeypatch.setattr(
            httpx,
            "Client",
            lambda *args, **kwargs: original(*args, transport=httpx.MockTransport(record), **kwargs),
        )
        return seen

    return install


def _client() -> cmpnd.Client:
    return cmpnd.Client(api_key="ct_test_key", endpoint="https://example.test")


def _cli(*argv: str) -> Any:
    parser = argparse.ArgumentParser(prog="cmpnd")
    labels_command.register(parser.add_subparsers(dest="resource"))
    args = parser.parse_args(["labels", *argv])
    return args.func(api_client.ApiClient(api_key="ct_test_key", endpoint="https://example.test"), args)


class TestTheSdk:
    def test_list_labels_reads_the_vocabulary(self, wire):
        seen = wire()
        assert _client().list_labels() == VOCABULARY["keys"]
        assert seen[0].method == "GET"
        assert seen[0].url.path == "/api/v1/labels"
        assert dict(seen[0].url.params) == {}

    def test_list_labels_narrows_to_a_key_and_asks_for_hidden_values(self, wire):
        seen = wire()
        _client().list_labels(key="env", include_hidden=True, after="prod", limit=50)
        assert dict(seen[0].url.params) == {"key": "env", "include_hidden": "true", "after": "prod", "limit": "50"}

    def test_list_labels_sends_an_empty_after_as_a_cursor(self, wire):
        """The empty string is a label value a page can end on, so ``after=""`` pages past it."""
        seen = wire()
        _client().list_labels(key="env", after="")
        assert dict(seen[0].url.params) == {"key": "env", "after": ""}

    def test_list_labels_follows_the_key_pages(self, wire):
        """An org with more keys than one answer holds answers next_after_key;
        list_labels reads every page and returns every key once."""
        pages = {
            None: {"keys": [{"key": "a", "values": []}], "next_after_key": "a"},
            "a": {"keys": [{"key": "b", "values": []}], "next_after_key": "b"},
            "b": {"keys": [{"key": "c", "values": []}]},
        }
        seen = wire(lambda r: httpx.Response(200, json=pages[r.url.params.get("after_key")], request=r))
        assert [k["key"] for k in _client().list_labels()] == ["a", "b", "c"]
        assert [r.url.params.get("after_key") for r in seen] == [None, "a", "b"]

    def test_after_key_pages_the_keys_and_takes_no_key(self, wire):
        seen = wire()
        with pytest.raises(ValueError, match="after_key takes no key"):
            _client().list_labels(key="env", after_key="a")
        assert seen == []

    def test_hide_and_show_send_the_key_and_value(self, wire):
        seen = wire()
        assert _client().hide_label_value("env", "staging") is None
        assert _client().show_label_value("env", "staging") is None
        assert [(r.method, r.url.path, json.loads(r.content)) for r in seen] == [
            ("PUT", "/api/v1/labels/hidden", {"key": "env", "value": "staging"}),
            ("DELETE", "/api/v1/labels/hidden", {"key": "env", "value": "staging"}),
        ]

    @pytest.mark.parametrize(("key", "value", "message"), [("a=b", "x", "'='"), ("env", "x" * 257, "257 bytes")])
    def test_a_value_no_label_can_hold_is_refused_before_sending(self, wire, key, value, message):
        seen = wire()
        with pytest.raises(ValueError, match=message):
            _client().hide_label_value(key, value)
        assert seen == []

    def test_after_needs_a_key(self, wire):
        seen = wire()
        with pytest.raises(ValueError, match="after needs key"):
            _client().list_labels(after="prod")
        assert seen == []

    def test_a_refusal_raises_the_servers_words(self, wire):
        wire(lambda request: httpx.Response(403, json={"error": "a run-scoped credential cannot change it"}))
        with pytest.raises(_http.ApiError, match="run-scoped credential"):
            _client().hide_label_value("env", "prod")


class TestTheCli:
    def test_list_prints_the_vocabulary(self, wire):
        seen = wire()
        assert _cli("list") == VOCABULARY
        assert seen[0].url.path == "/api/v1/labels"

    def test_list_takes_a_key_and_hidden_values(self, wire):
        seen = wire()
        _cli("list", "--key", "env", "--include-hidden", "--after", "prod", "--limit", "5")
        assert dict(seen[0].url.params) == {"key": "env", "include_hidden": "true", "after": "prod", "limit": "5"}

    def test_list_takes_a_key_cursor(self, wire):
        seen = wire()
        _cli("list", "--after-key", "env")
        assert dict(seen[0].url.params) == {"after_key": "env"}

    @pytest.mark.parametrize(("verb", "method"), [("hide", "PUT"), ("show", "DELETE")])
    def test_hide_and_show_take_key_equals_value(self, wire, verb, method):
        seen = wire()
        assert _cli(verb, "url=https://x/?a=b") == {"key": "url", "value": "https://x/?a=b", "hidden": verb == "hide"}
        assert (seen[0].method, json.loads(seen[0].content)) == (method, {"key": "url", "value": "https://x/?a=b"})

    @pytest.mark.parametrize("value", ["env", "=prod"])
    def test_a_pair_that_names_no_key_is_refused_at_the_edge(self, capsys, value):
        with pytest.raises(SystemExit):
            _cli("hide", value)
        assert "KEY=VALUE" in capsys.readouterr().err
