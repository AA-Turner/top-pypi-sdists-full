"""Tests for `cmpnd feedback` and `cmpnd admin feedback`."""

from __future__ import annotations

import json
import os
from collections.abc import Callable
from typing import Any
from unittest import mock

import httpx
import pytest

from cmpnd.cli import build_parser, credentials, main

DISABLED = "This Cmpnd does not accept feedback."
PROBLEM_THANKS = "Thanks! We'll investigate and reach out."
IDEA_THANKS = "Thanks! We appreciate it."
_REAL_CLIENT = httpx.Client


def _run(
    argv: list[str], answer: Callable[[httpx.Request], httpx.Response], monkeypatch, *, admin: bool = False
) -> list[httpx.Request]:
    """Run `cmpnd argv` against a captured transport and return the requests sent."""
    sent: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        sent.append(request)
        return answer(request)

    def client(**kw: Any) -> httpx.Client:
        # The injected transport carries its own routing, as network.client_kwargs
        # gives a test's transport: proxy mounts would route ahead of it.
        kw.pop("mounts", None)
        return _REAL_CLIENT(**kw, transport=httpx.MockTransport(handle))

    monkeypatch.setattr(httpx, "Client", client)
    env = {"CMPND_API_KEY": "k", "CMPND_ENDPOINT": "http://serve.test"}
    clean = {k: v for k, v in os.environ.items() if k not in ("CMPND_API_KEY", "CMPND_ENDPOINT")}
    with mock.patch("sys.argv", ["cmpnd", *argv]), mock.patch.dict(os.environ, {**clean, **env}, clear=True):
        if admin:
            # The operator commands are listed for a key `cmpnd login --admin` stored.
            credentials.save("http://serve.test", "k", org_id="o_ops", admin=True)
        try:
            main()
        except SystemExit as exit_:
            sent_code = exit_.code
            if sent_code not in (0, None):
                raise
    return sent


def _created(kind: str, message: str) -> Callable[[httpx.Request], httpx.Response]:
    return lambda _r: httpx.Response(
        201, json={"id": "pf_1", "kind": kind, "received_at": "2026-11-17T10:00:00Z", "message": message}
    )


def test_feedback_requires_exactly_one_kind(monkeypatch):
    for argv in (["feedback"], ["feedback", "--problem", "a", "--idea", "b"]):
        with pytest.raises(SystemExit) as exit_:
            _run(argv, _created("problem", PROBLEM_THANKS), monkeypatch)
        assert exit_.value.code == 2


def test_feedback_posts_problem(monkeypatch, capsys):
    sent = _run(["feedback", "--problem", "The chart is empty"], _created("problem", PROBLEM_THANKS), monkeypatch)
    assert [(r.method, r.url.path) for r in sent] == [("POST", "/api/v1/product-feedback")]
    body = json.loads(sent[0].content)
    assert body["kind"] == "problem"
    assert body["text"] == "The chart is empty"
    assert body["client_version"]
    assert capsys.readouterr().out.strip() == PROBLEM_THANKS


def test_feedback_posts_idea(monkeypatch, capsys):
    sent = _run(["feedback", "--idea", "Compare runs"], _created("idea", IDEA_THANKS), monkeypatch)
    assert json.loads(sent[0].content)["kind"] == "idea"
    assert capsys.readouterr().out.strip() == IDEA_THANKS


def test_feedback_json_prints_the_submission(monkeypatch, capsys):
    _run(["feedback", "--idea", "Compare runs", "--json"], _created("idea", IDEA_THANKS), monkeypatch)
    out = json.loads(capsys.readouterr().out)
    assert out["id"] == "pf_1"
    assert out["kind"] == "idea"


def test_feedback_when_disabled(monkeypatch, capsys):
    answer = lambda _r: httpx.Response(404, json={"error": DISABLED})  # noqa: E731
    with pytest.raises(SystemExit) as exit_:
        _run(["feedback", "--idea", "x"], answer, monkeypatch)
    assert exit_.value.code != 0
    assert DISABLED in capsys.readouterr().err


def test_feedback_when_route_unmounted(monkeypatch, capsys):
    answer = lambda _r: httpx.Response(  # noqa: E731
        404, json={"error": "Cmpnd has no route at this path.", "error_code": "route_not_found"}
    )
    with pytest.raises(SystemExit) as exit_:
        _run(["feedback", "--problem", "x"], answer, monkeypatch)
    assert exit_.value.code != 0
    err = capsys.readouterr().err
    assert DISABLED in err
    assert "no route" not in err


def test_feedback_help_points_to_assessments():
    parser = build_parser()
    sub = next(a for a in parser._actions if hasattr(a, "choices") and a.choices and "feedback" in a.choices)
    text = sub.choices["feedback"].format_help()
    assert "cmpnd assessments create" in " ".join(text.split())
    assert "Send feedback about Cmpnd to the Cmpnd team." in " ".join(text.split())


def test_feedback_is_a_shell_function():
    from cmpnd.cli import shell
    from cmpnd.cli.api_client import ApiClient

    with mock.patch.object(shell, "_launch_repl"):
        ns = shell._make_namespace(ApiClient("k", "http://serve.test"), "http://serve.test")
    assert callable(ns["feedback"])


_SUBMISSION = {
    "id": "pf_1",
    "kind": "problem",
    "text": "The chart is empty",
    "page": "",
    "source": "cli",
    "client_version": "1.0",
    "user_id": "u_1",
    "user_name": "Dana Lee",
    "user_email": "dana@acme.test",
    "sender_deleted": False,
    "org_id": "o_1",
    "org_name": "Acme Labs",
    "received_at": "2026-11-17T10:00:00Z",
    "acknowledged_by_id": "",
    "acknowledged_by_name": "",
    "acknowledged_at": None,
    "acknowledger_deleted": False,
}


def test_admin_feedback_list_and_acknowledge(monkeypatch, capsys):
    def answer(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(200, json={"submissions": [_SUBMISSION], "total": 1, "limit": 5, "offset": 2})
        return httpx.Response(200, json={**_SUBMISSION, "acknowledged_at": "2026-11-17T11:00:00Z"})

    sent = _run(
        ["admin", "feedback", "list", "--unread", "--limit", "5", "--offset", "2"], answer, monkeypatch, admin=True
    )
    assert sent[0].method == "GET"
    assert sent[0].url.path == "/api/v1/admin/product-feedback"
    assert dict(sent[0].url.params) == {"unread": "true", "limit": "5", "offset": "2"}
    assert json.loads(capsys.readouterr().out)["submissions"][0]["id"] == "pf_1"

    sent = _run(["admin", "feedback", "acknowledge", "pf_1"], answer, monkeypatch, admin=True)
    assert [(r.method, r.url.path) for r in sent] == [("POST", "/api/v1/admin/product-feedback/pf_1/acknowledge")]
    assert json.loads(capsys.readouterr().out)["acknowledged_at"] == "2026-11-17T11:00:00Z"


def test_admin_feedback_list_without_unread_sends_no_filter(monkeypatch):
    answer = lambda _r: httpx.Response(200, json={"submissions": [], "total": 0, "limit": 50, "offset": 0})  # noqa: E731
    sent = _run(["admin", "feedback", "list"], answer, monkeypatch, admin=True)
    assert "unread" not in sent[0].url.params
