"""Tests for cmpnd.cli.commands.traces."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

import httpx
import pytest

from cmpnd.cli import main
from cmpnd.cli.api_client import CliError
from cmpnd.cli.commands import traces

TRACE_ID = "0b6c5d2e-1f3a-4c5b-8d7e-9f0a1b2c3d4e"


def _run_cli(monkeypatch: pytest.MonkeyPatch, args: list[str], handler) -> None:
    original = httpx.Client
    monkeypatch.setattr(
        httpx,
        "Client",
        lambda *a, **kw: original(*a, transport=httpx.MockTransport(handler), **kw),
    )
    monkeypatch.setattr(sys, "argv", ["cmpnd", "--api-key", "test", "--endpoint", "https://example.test", *args])
    main()


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cmpnd")
    sub = parser.add_subparsers(dest="resource")
    traces.register(sub)
    return parser


class TestTracesList:
    def test_minimal_list(self, mock_client):
        mock_client.post.return_value = {"traces": [], "total": 0}
        args = argparse.Namespace(
            status=None,
            program_name=None,
            start_time_from=None,
            start_time_to=None,
            limit=50,
            offset=0,
        )
        result = traces.handle_list(mock_client, args)
        # page_size, not per_page — see test_traces_search_wire.py for the
        # field-name contract this pins the near end of.
        mock_client.post.assert_called_once_with("/api/v1/traces/search", json={"page": 1, "page_size": 50})
        assert result["total"] == 0

    def test_with_filters(self, mock_client):
        mock_client.post.return_value = {"traces": []}
        args = argparse.Namespace(
            status="ok",
            program_name="support-triage",
            start_time_from="2026-01-01",
            start_time_to=None,
            limit=50,
            offset=0,
        )
        traces.handle_list(mock_client, args)
        body = mock_client.post.call_args[1]["json"]
        assert body["status"] == "ok"
        assert body["program_name"] == "support-triage"
        # A bare date resolves to the start of that day in UTC.
        assert body["start_time_from"] == "2026-01-01T00:00:00Z"
        assert "start_time_to" not in body
        assert "program_signature_hash" not in body

    def test_tag_filter_forwarded(self, mock_client):
        mock_client.post.return_value = {"traces": []}
        args = argparse.Namespace(
            status=None,
            program_name=None,
            deployment_id=None,
            tags=["rag-v1", "docs"],
            start_time_from=None,
            start_time_to=None,
            limit=50,
            offset=0,
        )
        traces.handle_list(mock_client, args)
        body = mock_client.post.call_args[1]["json"]
        assert body["labels"] == {"project": ["rag-v1", "docs"]}  # --tag repeats → any-of

    def test_no_tag_filter_absent_from_body(self, mock_client):
        mock_client.post.return_value = {"traces": []}
        args = argparse.Namespace(
            status=None,
            program_name=None,
            deployment_id=None,
            tags=None,
            start_time_from=None,
            start_time_to=None,
            limit=50,
            offset=0,
        )
        traces.handle_list(mock_client, args)
        assert "tags" not in mock_client.post.call_args[1]["json"]


class TestTracesShow:
    def test_calls_correct_endpoint(self, mock_client):
        mock_client.get.return_value = {"trace": {}, "spans": []}
        args = argparse.Namespace(id=TRACE_ID)
        traces.handle_show(mock_client, args)
        mock_client.get.assert_called_once_with(f"/api/v1/traces/{TRACE_ID}")

    def test_arrivals_modifies_a_view_rather_than_being_one(self):
        # --arrivals sits outside the mutually exclusive --tree/--timeline
        # group: it changes what a view prints, it is not a view of its own.
        args = _build_parser().parse_args(["traces", "show", "abc", "--tree", "--arrivals"])
        assert args.tree is True and args.arrivals is True
        args = _build_parser().parse_args(["traces", "show", "abc", "--timeline", "--arrivals"])
        assert args.timeline is True and args.arrivals is True
        assert _build_parser().parse_args(["traces", "show", "abc"]).arrivals is False

    def test_arrivals_alone_leaves_the_json_untouched(self, mock_client, capsys):
        # The route returns created_at whether or not the flag is given, so the
        # default JSON already carries arrivals and the flag has nothing to add
        # to it — and nothing to send.
        resp = {"trace": {"created_at": "2026-08-25T10:00:03Z"}, "spans": []}
        mock_client.get.return_value = resp
        args = _build_parser().parse_args(["traces", "show", TRACE_ID, "--arrivals"])
        traces.handle_show(mock_client, args)
        printed = json.loads(capsys.readouterr().out)
        assert (printed["trace"], printed["spans"]) == (resp["trace"], resp["spans"])
        mock_client.get.assert_called_once_with(f"/api/v1/traces/{TRACE_ID}")

    def test_walks_every_page_and_prints_bodies_as_stored(self, monkeypatch, capsys):
        # Serve answers schema_version 3 a page at a time; show follows
        # next_cursor and prints one document, references unresolved.
        ref = {"_same_as": {"span_id": "s1", "field": "outputs", "path": ["result"]}}

        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.params.get("cursor") == "c1":
                return httpx.Response(
                    200,
                    json={
                        "schema_version": 3,
                        "trace": {"trace_id": TRACE_ID},
                        "spans": [{"span_id": "s2", "inputs": {"messages": ref}}],
                        "next_cursor": None,
                        "changes_token": "tok",
                    },
                )
            return httpx.Response(
                200,
                json={
                    "schema_version": 3,
                    "trace": {"trace_id": TRACE_ID},
                    "spans": [{"span_id": "s1", "outputs": {"result": "x"}}],
                    "next_cursor": "c1",
                    "changes_token": None,
                },
            )

        _run_cli(monkeypatch, ["traces", "show", TRACE_ID], handler)
        printed = json.loads(capsys.readouterr().out)
        assert [s["span_id"] for s in printed["spans"]] == ["s1", "s2"]
        assert printed["spans"][1]["inputs"] == {"messages": ref}
        assert "next_cursor" not in printed


def _doc(
    spans: list[dict[str, Any]],
    *,
    status: str = "ok",
    cursor: str | None = None,
    token: str | None = None,
    caught_up: bool | None = None,
):
    body = {
        "schema_version": 3,
        "trace": {"trace_id": TRACE_ID, "status": status},
        "spans": spans,
        "next_cursor": cursor,
        "changes_token": token,
        "caught_up": cursor is None if caught_up is None else caught_up,
    }
    return httpx.Response(200, json=body)


BASE_ID = "0b1f3c9e-5d2a-4c61-9e7f-1a2b3c4d5e01"
LM_ID = "0b1f3c9e-5d2a-4c61-9e7f-1a2b3c4d5e02"
PROMPT = [{"role": "user", "content": "the rendered prompt"}]


def _referencing_trace(request: httpx.Request) -> httpx.Response:
    """Two pages: an adapter rendering, then an lm_call that names it. Its tree
    holds the same two spans without their bodies."""
    if request.url.path.endswith("/tree"):
        return httpx.Response(
            200,
            json={
                "trace_id": TRACE_ID,
                "status": "ok",
                "start_time": "0001-01-01T00:00:00Z",
                "spans": [{"span_id": BASE_ID, "children": []}, {"span_id": LM_ID, "children": None}],
            },
        )
    if request.url.params.get("cursor") == "c1":
        lm = {
            "span_id": LM_ID,
            "inputs": {"messages": {"_same_as": {"span_id": BASE_ID, "field": "outputs", "path": ["result"]}}},
        }
        return _doc([lm], token="tok")
    return _doc([{"span_id": BASE_ID, "outputs": {"result": PROMPT}}], cursor="c1")


class TestTracesShowExpand:
    def test_show_prints_references_as_stored(self, monkeypatch, capsys):
        _run_cli(monkeypatch, ["traces", "show", TRACE_ID], _referencing_trace)
        printed = json.loads(capsys.readouterr().out)
        assert printed["spans"][1]["inputs"]["messages"] == {
            "_same_as": {"span_id": BASE_ID, "field": "outputs", "path": ["result"]}
        }

    def test_expand_prints_resolved_values(self, monkeypatch, capsys):
        _run_cli(monkeypatch, ["traces", "show", TRACE_ID, "--expand"], _referencing_trace)
        printed = json.loads(capsys.readouterr().out)
        assert [s["span_id"] for s in printed["spans"]] == [BASE_ID, LM_ID]
        assert printed["spans"][1]["inputs"]["messages"] == PROMPT

    @pytest.mark.parametrize("flags", [[], ["--expand"]])
    def test_a_trace_with_no_spans_yet_keeps_its_header(self, monkeypatch, capsys, flags):
        _run_cli(
            monkeypatch,
            ["traces", "show", TRACE_ID, *flags],
            lambda request: _doc([], status="in_progress", token="t0"),
        )
        printed = json.loads(capsys.readouterr().out)
        assert printed == {
            "schema_version": 3,
            "trace": {"trace_id": TRACE_ID, "status": "in_progress"},
            "spans": [],
            "changes_token": "t0",
        }

    def test_span_limits_the_output_to_one_span(self, monkeypatch, capsys):
        _run_cli(
            monkeypatch, ["traces", "show", TRACE_ID, "--span", LM_ID.replace("-", ""), "--expand"], _referencing_trace
        )
        printed = json.loads(capsys.readouterr().out)
        assert [s["span_id"] for s in printed["spans"]] == [LM_ID]
        assert printed["spans"][0]["inputs"]["messages"] == PROMPT

    def test_a_restart_before_the_span_prints_takes_the_new_walks_header(self, monkeypatch, capsys):
        """--span on a span the first walk had not reached: the walk restarts,
        and the printed header is the new walk's, not the abandoned one's."""
        sent: list[httpx.Request] = []

        def handler(request: httpx.Request) -> httpx.Response:
            sent.append(request)
            if request.url.params.get("cursor") == "c1":
                return httpx.Response(409, json={"error": "restart", "error_code": "trace_read_restart"})
            if len(sent) == 1:
                return _doc([{"span_id": BASE_ID}], status="in_progress", cursor="c1")
            return _doc([{"span_id": BASE_ID}, {"span_id": LM_ID}], status="ok", token="t1")

        _run_cli(monkeypatch, ["traces", "show", TRACE_ID, "--span", LM_ID], handler)
        printed = json.loads(capsys.readouterr().out)
        assert printed["trace"]["status"] == "ok"
        assert [s["span_id"] for s in printed["spans"]] == [LM_ID]

    def test_a_span_the_trace_lacks_is_an_error(self, monkeypatch):
        with pytest.raises(SystemExit):
            _run_cli(monkeypatch, ["traces", "show", TRACE_ID, "--span", "ffff"], _referencing_trace)


def _downloaded(tmp_path, document: dict[str, Any]) -> str:
    """The trace page's download.json: the API's pages as one document."""
    path = tmp_path / "trace.json"
    path.write_text(json.dumps({**document, "next_cursor": None, "changes_token": None}))
    return str(path)


def _offline(request: httpx.Request) -> httpx.Response:
    raise AssertionError(f"traces show --file called serve: {request.url}")


def _run_offline(monkeypatch: pytest.MonkeyPatch, tmp_path, args: list[str]) -> None:
    """Run the CLI with no API key or endpoint configured anywhere."""
    for var in ("CMPND_API_KEY", "CMPND_ENDPOINT", "CMPND_BASE_URL"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "home" / ".config"))
    original = httpx.Client

    def offline_client(*a: Any, **kw: Any) -> httpx.Client:
        return original(*a, transport=httpx.MockTransport(_offline), **kw)

    monkeypatch.setattr(httpx, "Client", offline_client)
    monkeypatch.setattr(sys, "argv", ["cmpnd", *args])
    main()


class TestTracesShowFile:
    """`traces show --file` reads a downloaded trace and prints what show prints
    from the API, without calling serve."""

    def _from_api(self, monkeypatch, capsys, *flags: str) -> str:
        with monkeypatch.context() as m:
            _run_cli(m, ["traces", "show", TRACE_ID, *flags], _referencing_trace)
        return capsys.readouterr().out

    def _document(self, monkeypatch, capsys) -> dict[str, Any]:
        return json.loads(self._from_api(monkeypatch, capsys))

    def test_file_prints_the_stored_document(self, monkeypatch, capsys, tmp_path):
        document = self._document(monkeypatch, capsys)
        _run_offline(monkeypatch, tmp_path, ["traces", "show", "--file", _downloaded(tmp_path, document)])
        printed = json.loads(capsys.readouterr().out)
        assert printed["trace"] == document["trace"]
        assert printed["spans"] == document["spans"]

    @pytest.mark.parametrize(
        "flags",
        [["--expand"], ["--expand", "--span", LM_ID], ["--span", BASE_ID.replace("-", "")]],
        ids=["expand", "expand one span", "one span"],
    )
    def test_file_takes_the_flags_the_api_read_takes(self, monkeypatch, capsys, tmp_path, flags):
        document = self._document(monkeypatch, capsys)
        want = json.loads(self._from_api(monkeypatch, capsys, *flags))
        _run_offline(monkeypatch, tmp_path, ["traces", "show", "--file", _downloaded(tmp_path, document), *flags])
        printed = json.loads(capsys.readouterr().out)
        assert printed["spans"] == want["spans"]
        assert printed["trace"] == want["trace"]

    @pytest.mark.parametrize("view", ["--tree", "--timeline"])
    def test_file_renders_the_human_views(self, monkeypatch, capsys, tmp_path, view):
        document = self._document(monkeypatch, capsys)
        want = self._from_api(monkeypatch, capsys, view)
        _run_offline(monkeypatch, tmp_path, ["traces", "show", "--file", _downloaded(tmp_path, document), view])
        assert capsys.readouterr().out == want

    def test_file_and_an_id_together_are_an_error(self, monkeypatch, tmp_path):
        with pytest.raises(SystemExit):
            _run_offline(monkeypatch, tmp_path, ["traces", "show", TRACE_ID, "--file", _downloaded(tmp_path, {})])

    def test_neither_file_nor_id_is_an_error(self, monkeypatch, tmp_path):
        with pytest.raises(SystemExit):
            _run_offline(monkeypatch, tmp_path, ["traces", "show"])

    def test_file_refuses_the_notebook(self, monkeypatch, tmp_path):
        with pytest.raises(SystemExit):
            _run_offline(monkeypatch, tmp_path, ["traces", "show", "--file", _downloaded(tmp_path, {}), "--notebook"])

    def test_a_file_that_is_not_a_trace_document_is_an_error(self, monkeypatch, tmp_path, capsys):
        path = tmp_path / "other.json"
        path.write_text(json.dumps({"hello": "world"}))
        with pytest.raises(SystemExit):
            _run_offline(monkeypatch, tmp_path, ["traces", "show", "--file", str(path)])
        assert "trace" in capsys.readouterr().err


class TestTracesFollow:
    def test_open_error_keeps_following_until_completion(self, monkeypatch):
        calls = []

        def handler(request: httpx.Request) -> httpx.Response:
            calls.append(request)
            body = _doc([], status="error", token="t").json()
            body["trace"]["lifecycle"] = "open" if len(calls) == 1 else "closed"
            return httpx.Response(200, json=body)

        _run_cli(monkeypatch, ["traces", "follow", TRACE_ID, "--interval", "0"], handler)
        assert len(calls) == 2

    def test_follow_reads_only_changes_after_its_first_walk(self, monkeypatch, capsys):
        """One walk, then each poll asks for changes_after its last token and
        never fetches a span it already has."""
        sent: list[httpx.Request] = []

        def handler(request: httpx.Request) -> httpx.Response:
            sent.append(request)
            after = request.url.params.get("changes_after")
            if after is None:
                assert len(sent) <= 2, "a poll re-read the whole trace"
                if request.url.params.get("cursor") == "c1":
                    return _doc([{"span_id": "s2", "start_time": "2"}], status="in_progress", token="t1")
                return _doc([{"span_id": "s1", "start_time": "1"}], status="in_progress", cursor="c1")
            if after == "t1":
                return _doc([{"span_id": "s3", "start_time": "3"}], status="in_progress", token="t2")
            assert after == "t2"
            return _doc([], status="ok", token="t3")

        _run_cli(monkeypatch, ["traces", "follow", TRACE_ID, "--interval", "0"], handler)
        lines = [json.loads(line)["span_id"] for line in capsys.readouterr().out.splitlines() if line]
        assert lines == ["s1", "s2", "s3"]
        assert [r.url.params.get("changes_after") for r in sent] == [None, None, "t1", "t2"]

    def test_follow_starts_again_when_its_token_restarts(self, monkeypatch, capsys):
        sent: list[httpx.Request] = []

        def handler(request: httpx.Request) -> httpx.Response:
            sent.append(request)
            if request.url.params.get("changes_after") == "t1":
                return httpx.Response(409, json={"error": "restart", "error_code": "trace_read_restart"})
            if len(sent) == 1:
                return _doc([{"span_id": "s1", "start_time": "1"}], status="in_progress", token="t1")
            return _doc([{"span_id": "s1", "start_time": "1"}, {"span_id": "s2", "start_time": "2"}], token="t9")

        _run_cli(monkeypatch, ["traces", "follow", TRACE_ID, "--interval", "0"], handler)
        lines = [json.loads(line)["span_id"] for line in capsys.readouterr().out.splitlines() if line]
        assert lines == ["s1", "s2"]


class TestTracesFollowSettles:
    def test_follow_waits_for_a_terminal_read_to_catch_up(self, monkeypatch, capsys):
        """A terminal header whose read has not caught up has spans still to
        come: follow polls again rather than exit without them."""

        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.params.get("changes_after") == "t1":
                return _doc([{"span_id": "s2", "start_time": "2"}], token="t2", caught_up=True)
            return _doc([{"span_id": "s1", "start_time": "1"}], token="t1", caught_up=False)

        _run_cli(monkeypatch, ["traces", "follow", TRACE_ID, "--interval", "0", "--timeout", "5"], handler)
        lines = [json.loads(line)["span_id"] for line in capsys.readouterr().out.splitlines() if line]
        assert lines == ["s1", "s2"]

    def test_follow_drops_the_spans_of_a_walk_that_restarted(self, monkeypatch, capsys):
        """A walk that restarts mid-poll keeps only the new walk's spans, in
        what it prints and in its closing tree."""
        sent: list[httpx.Request] = []

        def handler(request: httpx.Request) -> httpx.Response:
            sent.append(request)
            if request.url.params.get("cursor") == "c1":
                return httpx.Response(409, json={"error": "restart", "error_code": "trace_read_restart"})
            if len(sent) == 1:
                return _doc([{"span_id": "gone", "start_time": "1", "name": "gone"}], cursor="c1")
            return _doc([{"span_id": "kept", "start_time": "2", "name": "kept"}], token="t1")

        _run_cli(monkeypatch, ["traces", "follow", TRACE_ID, "--interval", "0", "--tree"], handler)
        out = capsys.readouterr().out
        assert "kept" in out
        assert "gone" not in out


class TestTraceIdPrefix:
    """A trace command given less than a whole id asks serve which trace it names."""

    @staticmethod
    def _serve(matches: list[str], *, more: bool = False):
        sent: list[httpx.Request] = []

        def handler(request: httpx.Request) -> httpx.Response:
            sent.append(request)
            if request.url.path == "/api/v1/trace-ids":
                return httpx.Response(
                    200,
                    json={"prefix": request.url.params["prefix"], "trace_ids": matches, "has_more": more},
                )
            return httpx.Response(200, json={"trace": {"trace_id": TRACE_ID}, "spans": []})

        return sent, handler

    def test_a_unique_prefix_shows_its_trace(self, monkeypatch, capsys):
        sent, handler = self._serve([TRACE_ID])
        _run_cli(monkeypatch, ["traces", "show", TRACE_ID[:8]], handler)
        assert [r.url.path for r in sent] == ["/api/v1/trace-ids", f"/api/v1/traces/{TRACE_ID}"]
        assert sent[0].url.params["prefix"] == TRACE_ID[:8]
        assert TRACE_ID in capsys.readouterr().out

    def test_a_whole_id_asks_nothing_first(self, monkeypatch):
        sent, handler = self._serve([])
        _run_cli(monkeypatch, ["traces", "show", TRACE_ID.upper()], handler)
        assert [r.url.path for r in sent] == [f"/api/v1/traces/{TRACE_ID.upper()}"]

    def test_an_ambiguous_prefix_lists_its_matches(self, monkeypatch, capsys):
        other = "0b6c5d2e-9999-4c5b-8d7e-9f0a1b2c3d4e"
        sent, handler = self._serve([TRACE_ID, other], more=True)
        with pytest.raises(SystemExit):
            _run_cli(monkeypatch, ["traces", "show", "0b6c5d2e"], handler)
        err = capsys.readouterr().err
        assert "'0b6c5d2e' matches at least 2 traces" in err
        assert TRACE_ID in err and other in err
        assert [r.url.path for r in sent] == ["/api/v1/trace-ids"]

    def test_a_prefix_nothing_matches_says_so(self, monkeypatch, capsys):
        sent, handler = self._serve([])
        with pytest.raises(SystemExit):
            _run_cli(monkeypatch, ["traces", "delete", "0b6c5d2e"], handler)
        assert "no trace id in this organization starts with '0b6c5d2e'" in capsys.readouterr().err
        assert [r.url.path for r in sent] == ["/api/v1/trace-ids"]

    def test_a_lookup_that_stopped_before_a_match_asks_for_more_of_the_id(self, monkeypatch, capsys):
        # Serve checks a bounded number of candidates. When none it checked is
        # visible, it answers no ids and has_more, and a visible match may lie past them.
        sent, handler = self._serve([], more=True)
        with pytest.raises(SystemExit):
            _run_cli(monkeypatch, ["traces", "show", "0b"], handler)
        err = capsys.readouterr().err
        assert "no trace id" not in err
        assert "'0b' is too short" in err and "give more of the id" in err
        assert [r.url.path for r in sent] == ["/api/v1/trace-ids"]

    def test_one_match_with_more_lists_it_and_asks_for_more_of_the_id(self, monkeypatch, capsys):
        sent, handler = self._serve([TRACE_ID], more=True)
        with pytest.raises(SystemExit):
            _run_cli(monkeypatch, ["traces", "show", "0b"], handler)
        err = capsys.readouterr().err
        assert "'0b' matches at least 1 trace;" in err and TRACE_ID in err
        assert [r.url.path for r in sent] == ["/api/v1/trace-ids"]

    @pytest.mark.parametrize(
        ("command", "path"),
        [
            (["traces", "delete"], f"/api/v1/traces/{TRACE_ID}"),
            (["traces", "update", "--remove", "tier"], f"/api/v1/traces/{TRACE_ID}/labels"),
            (["traces", "show", "--notebook"], f"/api/v1/traces/{TRACE_ID}/notebook.ipynb"),
            (["traces", "grep", "charged"], f"/api/v1/traces/{TRACE_ID}/span-matches"),
        ],
    )
    def test_every_trace_command_resolves_a_prefix(self, monkeypatch, command, path):
        sent, handler = self._serve([TRACE_ID])
        argv = [*command[:2], TRACE_ID[:8], *command[2:]]
        _run_cli(monkeypatch, argv, handler)
        assert [r.url.path for r in sent] == ["/api/v1/trace-ids", path]


class TestTracesLimit:
    def test_limit_is_most_recent_n(self, mock_client):
        # --limit N is "the most recent N": offset 0 → page 1, page_size N.
        mock_client.post.return_value = {"traces": []}
        args = _build_parser().parse_args(["traces", "list", "--limit", "3"])
        traces.handle_list(mock_client, args)
        body = mock_client.post.call_args[1]["json"]
        assert body["page"] == 1
        assert body["page_size"] == 3

    def test_offset_advances_page(self, mock_client):
        mock_client.post.return_value = {"traces": []}
        args = _build_parser().parse_args(["traces", "list", "--limit", "10", "--offset", "20"])
        traces.handle_list(mock_client, args)
        body = mock_client.post.call_args[1]["json"]
        assert body["page"] == 3
        assert body["page_size"] == 10


class TestTracesUpdate:
    """`traces update` sets labels on a trace that has already settled."""

    def test_pairs_patch_as_one_labels_fact(self, mock_client):
        mock_client.patch.return_value = {"trace_id": "t-1", "dropped_labels": []}
        args = _build_parser().parse_args(
            ["traces", "update", "t-1", "--label", "external_id=order-99", "--label", "tier=gold"]
        )
        args.func(mock_client, args)
        mock_client.patch.assert_called_once()
        assert mock_client.patch.call_args[0][0] == "/api/v1/traces/t-1/labels"
        body = mock_client.patch.call_args[1]["json"]
        assert set(body) == {"fact_id", "labels"}
        assert body["labels"] == {"set": {"external_id": "order-99", "tier": "gold"}}

    def test_label_is_the_only_spelling(self, capsys):
        with pytest.raises(SystemExit):
            _build_parser().parse_args(
                ["traces", "update", "t-1", "--label", "a=b", "--metadata", "external_id=order-99"]
            )
        assert "unrecognized arguments: --metadata" in capsys.readouterr().err

    def test_a_reserved_key_is_refused_before_the_wire(self, mock_client):
        args = _build_parser().parse_args(["traces", "update", "t-1", "--label", "cmpnd.optimization.phase=metric"])
        with pytest.raises(SystemExit, match="reserved cmpnd"):
            args.func(mock_client, args)
        mock_client.patch.assert_not_called()

    def test_a_change_is_required(self, mock_client):
        """An update naming nothing to change would be a write that silently
        does nothing, so it is refused before the route."""
        args = _build_parser().parse_args(["traces", "update", "t-1"])
        with pytest.raises(SystemExit, match="--label KEY=VALUE or one to remove with --remove KEY"):
            args.func(mock_client, args)
        mock_client.patch.assert_not_called()

    def test_a_repeated_key_sets_a_list_and_remove_removes(self, monkeypatch: pytest.MonkeyPatch, capsys):
        # The wire shape, over a real httpx client.
        seen: list[httpx.Request] = []

        def answer(req: httpx.Request) -> httpx.Response:
            seen.append(req)
            return httpx.Response(200, json={"trace_id": TRACE_ID, "dropped_labels": []}, request=req)

        _run_cli(
            monkeypatch,
            [
                "traces",
                "update",
                TRACE_ID,
                "--label",
                "teams=search",
                "--label",
                "teams=support",
                "--label",
                "env=prod",
                "--remove",
                "stale",
                "--remove",
                "old",
            ],
            answer,
        )
        assert [(req.method, req.url.path) for req in seen] == [("PATCH", f"/api/v1/traces/{TRACE_ID}/labels")]
        body = json.loads(seen[0].content)
        assert body["labels"] == {"set": {"env": "prod", "teams": ["search", "support"]}, "remove": ["old", "stale"]}
        assert "warning" not in capsys.readouterr().err

    def test_remove_alone_patches_only_removals(self, mock_client):
        mock_client.patch.return_value = {"trace_id": "t-1", "dropped_labels": []}
        args = _build_parser().parse_args(["traces", "update", "t-1", "--remove", "stale"])
        args.func(mock_client, args)
        assert mock_client.patch.call_args[1]["json"]["labels"] == {"remove": ["stale"]}

    def test_dropped_labels_are_named_on_stderr(self, mock_client, capsys):
        mock_client.patch.return_value = {"trace_id": "t-1", "dropped_labels": ["k127", "k128"]}
        args = _build_parser().parse_args(["traces", "update", "t-1", "--label", "k127=v", "--label", "k128=v"])
        assert args.func(mock_client, args) == {"trace_id": "t-1", "dropped_labels": ["k127", "k128"]}
        assert "warning: serve dropped 2 label(s) it cannot store: k127, k128." in capsys.readouterr().err

    def test_the_user_cap_of_keys_goes_out_as_one_fact(self, mock_client):
        mock_client.patch.return_value = {"trace_id": "t-1", "dropped_labels": []}
        argv = [arg for i in range(112) for arg in ("--label", f"k{i:03d}=v")]
        args = _build_parser().parse_args(["traces", "update", "t-1", *argv])
        args.func(mock_client, args)
        mock_client.patch.assert_called_once()
        assert len(mock_client.patch.call_args[1]["json"]["labels"]["set"]) == 112

    def test_one_key_past_the_user_cap_is_refused_before_the_request(self, mock_client):
        argv = [arg for i in range(113) for arg in ("--label", f"k{i:03d}=v")]
        args = _build_parser().parse_args(["traces", "update", "t-1", *argv])
        with pytest.raises(SystemExit, match="--label holds 113 keys; a user sets at most 112"):
            args.func(mock_client, args)
        mock_client.patch.assert_not_called()

    @pytest.mark.parametrize(
        ("status", "error"),
        [
            (422, "labels: key 'cmpnd.x' is in the reserved cmpnd.* namespace"),
            (403, "this key may not write traces"),
        ],
    )
    def test_a_server_refusal_prints_its_message(self, monkeypatch: pytest.MonkeyPatch, capsys, status, error):
        def answer(req: httpx.Request) -> httpx.Response:
            return httpx.Response(status, json={"error": error}, request=req)

        with pytest.raises(SystemExit) as caught:
            _run_cli(monkeypatch, ["traces", "update", TRACE_ID, "--label", "env=prod"], answer)
        assert caught.value.code == 1
        captured = capsys.readouterr()
        assert captured.err.strip() == f"Error: Request failed ({status}): {error}"
        assert captured.out == ""

    @pytest.mark.parametrize(
        ("argv", "message"),
        [
            (["--label", "k" * 129 + "=v"], "label key '" + "k" * 129 + "' must be 1 to 128 bytes, got 129"),
            (["--label", "=v"], "must be 1 to 128 bytes, got 0"),
            (["--label", "a\tb=v"], "must not contain a control character"),
            (["--label", "env"], "must be KEY=VALUE, got 'env'"),
            (["--remove", "a=b"], "label key 'a=b' must not contain '='"),
        ],
    )
    def test_a_key_that_cannot_be_a_label_names_its_rule_at_the_edge(self, capsys, argv, message):
        with pytest.raises(SystemExit):
            _build_parser().parse_args(["traces", "update", "t-1", *argv])
        assert message in capsys.readouterr().err

    @pytest.mark.parametrize(
        ("argv", "message"),
        [
            (["--label", "m=" + "v" * 300], "--label: label 'm' holds a value of 300 bytes, past the 256-byte cap"),
            (["--remove", "dspy.module_class"], "--remove: label key 'dspy.module_class' is in the reserved dspy.*"),
            (["--remove", "optimization_phase"], "--remove: label key 'optimization_phase' names the optimization"),
            (["--label", "a=1", "--remove", "a"], "'a' is both set and removed"),
            (
                [arg for i in range(100) for arg in ("--label", f"k{i:03d}=v")]
                + [arg for i in range(29) for arg in ("--remove", f"r{i:03d}")],
                "at most 128 keys, not 129",
            ),
        ],
    )
    def test_a_change_past_a_rule_is_refused_before_the_wire(self, mock_client, argv, message):
        args = _build_parser().parse_args(["traces", "update", "t-1", *argv])
        with pytest.raises(SystemExit) as caught:
            args.func(mock_client, args)
        assert message in str(caught.value)
        mock_client.patch.assert_not_called()


class TestTracesDelete:
    def test_delete_calls_the_route_and_confirms(self, mock_client):
        """The route answers 204, so the confirmation is synthesized — matching
        every other write on this surface rather than printing nothing."""
        mock_client.delete.return_value = None
        args = _build_parser().parse_args(["traces", "delete", "t-1"])
        assert args.func(mock_client, args) == {"deleted": "t-1"}
        mock_client.delete.assert_called_once_with("/api/v1/traces/t-1")


class TestTracesDeprecatedPaging:
    def test_per_page_still_works_and_warns(self, mock_client, capsys):
        mock_client.post.return_value = {"traces": []}
        args = _build_parser().parse_args(["traces", "list", "--per-page", "5"])
        traces.handle_list(mock_client, args)
        assert mock_client.post.call_args[1]["json"] == {"page": 1, "page_size": 5}
        assert "deprecated" in capsys.readouterr().err

    def test_page_and_per_page_still_work_and_warn(self, mock_client, capsys):
        mock_client.post.return_value = {"traces": []}
        args = _build_parser().parse_args(["traces", "list", "--page", "2", "--per-page", "5"])
        traces.handle_list(mock_client, args)
        assert mock_client.post.call_args[1]["json"] == {"page": 2, "page_size": 5}
        assert "deprecated" in capsys.readouterr().err

    def test_non_multiple_offset_errors(self, mock_client):
        args = _build_parser().parse_args(["traces", "list", "--limit", "10", "--offset", "5"])
        with pytest.raises(CliError):
            traces.handle_list(mock_client, args)


class TestEmptySearchExplainsItself:
    """A content search that matches nothing has two causes, and the caller sees one list.

    Either nothing matched, or the spans that would have matched carry no
    indexed text — which is true of spans stored before the index existed and
    stays true until they are backfilled. The note names the second cause,
    because an empty list gives no hint of it.
    """

    def test_query_with_no_results_says_why(self, mock_client, capsys):
        args = _build_parser().parse_args(["traces", "list", "--program", "RAG", "-q", "timeout"])
        mock_client.post.return_value = {"traces": [], "total": 0}
        traces.handle_list(mock_client, args)
        err = capsys.readouterr().err
        assert "no trace matched" in err
        assert "backfilled" in err

    def test_query_with_results_stays_quiet(self, mock_client, capsys):
        args = _build_parser().parse_args(["traces", "list", "--program", "RAG", "-q", "timeout"])
        mock_client.post.return_value = {"traces": [{"trace_id": "t1"}], "total": 1}
        traces.handle_list(mock_client, args)
        assert "no trace matched" not in capsys.readouterr().err

    def test_other_filters_do_not_borrow_the_note(self, mock_client, capsys):
        # --program answers from indexed columns, not from span search text, so
        # an empty result there means empty and the note would misdirect.
        args = _build_parser().parse_args(["traces", "list", "--program", "RAG"])
        mock_client.post.return_value = {"traces": [], "total": 0}
        traces.handle_list(mock_client, args)
        assert "no trace matched" not in capsys.readouterr().err


class _Sink:
    """A stdout that keeps only a count, so a test measures what the command
    holds rather than what it printed."""

    def __init__(self) -> None:
        self.n = 0

    def write(self, text: str) -> int:
        self.n += len(text)
        return len(text)

    def flush(self) -> None:
        pass


def _chain_document(turns: int, step: str) -> dict[str, Any]:
    """An RLM-shaped chain: each adapter rendering extends the last by one
    step, and each lm_call names its rendering with _same_as."""
    spans: list[dict[str, Any]] = []
    prev: str | None = None
    for turn in range(turns):
        fmt = f"00000000-0000-4000-8000-{turn:012d}"
        content: Any = (
            step
            if prev is None
            else {
                "_extends": {"span_id": prev, "field": "outputs", "path": ["result", 0, "content"]},
                "_prefix_chars": turn * len(step),
                "_suffix": step,
            }
        )
        spans.append({"span_id": fmt, "inputs": {}, "outputs": {"result": [{"role": "user", "content": content}]}})
        spans.append(
            {
                "span_id": f"10000000-0000-4000-8000-{turn:012d}",
                "inputs": {"messages": {"_same_as": {"span_id": fmt, "field": "outputs", "path": ["result"]}}},
                "outputs": {"result": "ok"},
            }
        )
        prev = fmt
    return {"schema_version": 3, "trace": {"trace_id": TRACE_ID}, "spans": spans, "changes_token": None}


def test_expand_holds_one_resolved_span_at_a_time(monkeypatch):
    """--expand without --span prints each span as it resolves it. A 200-turn
    chain of 1 KiB steps expands to about 40 MB; the command's peak stays a
    small multiple of the memo cap and the largest span, not the whole answer."""
    import tracemalloc

    from cmpnd import resolve_references

    document = _chain_document(200, "x" * 1024)
    monkeypatch.setattr(resolve_references, "DEFAULT_MEMO_CHARS", 1 << 20)
    sink = _Sink()
    monkeypatch.setattr(sys, "stdout", sink)
    tracemalloc.start()
    try:
        traces._print_expanded(document, None)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert sink.n > 40_000_000, "the chain did not expand; the test proves nothing"
    assert peak < 8 << 20, f"peak {peak} bytes while printing {sink.n}"


class TestTracesShowTree:
    """`traces show --tree` and `--timeline` read the trace's tree, which carries no bodies."""

    TREE = {
        "trace_id": TRACE_ID,
        "status": "ok",
        "program_id": "p_0123456789Ab",
        "program_name": "RefundTriage",
        "duration_ns": 3_000_000_000,
        "total_tokens": 42,
        "start_time": "2026-12-10T12:00:00Z",
        "created_at": "2026-12-10T12:00:05Z",
        "labels": {},
        "spans": [
            {
                "span_id": "a1a1a1a1a1a1a1a1",
                "name": "root",
                "span_type": "module",
                "status": "ok",
                "start_time": "2026-12-10T12:00:00Z",
                "duration_ns": 3_000_000_000,
                "children": [
                    {
                        "span_id": "b2b2b2b2b2b2b2b2",
                        "parent_span_id": "a1a1a1a1a1a1a1a1",
                        "name": "lm",
                        "span_type": "lm_call",
                        "status": "ok",
                        "start_time": "2026-12-10T12:00:01Z",
                        "duration_ns": 2_000_000_000,
                        "total_tokens": 42,
                        "model_name": "gpt-test",
                        "children": [],
                    }
                ],
            }
        ],
    }

    def _serve(self) -> tuple[list[httpx.Request], Any]:
        sent: list[httpx.Request] = []

        def handler(request: httpx.Request) -> httpx.Response:
            sent.append(request)
            return httpx.Response(200, json=self.TREE)

        return sent, handler

    def test_the_tree_reads_one_answer_and_no_page_of_bodies(self, monkeypatch, capsys):
        sent, handler = self._serve()
        _run_cli(monkeypatch, ["traces", "show", TRACE_ID, "--tree"], handler)
        out = capsys.readouterr().out
        assert [r.url.path for r in sent] == [f"/api/v1/traces/{TRACE_ID}/tree"]
        assert "RefundTriage" in out and "42 tokens" in out
        root, child = (line for line in out.splitlines() if " root" in line or " lm" in line)
        assert "root" in root and "gpt-test" in child and child.index("lm") > root.index("root")

    def test_the_timeline_reads_the_tree_too(self, monkeypatch, capsys):
        sent, handler = self._serve()
        _run_cli(monkeypatch, ["traces", "show", TRACE_ID, "--timeline"], handler)
        assert [r.url.path for r in sent] == [f"/api/v1/traces/{TRACE_ID}/tree"]
        out = capsys.readouterr().out
        assert "LM Call" in out and "2.0s" in out

    def test_tree_records_flatten_the_children_under_their_parent(self):
        trace, spans = traces.tree_records(self.TREE)
        assert trace["program_name"] == "RefundTriage" and trace["total_tokens"] == 42
        assert [(s["span_id"], s["parent_span_id"]) for s in spans] == [
            ("a1a1a1a1a1a1a1a1", None),
            ("b2b2b2b2b2b2b2b2", "a1a1a1a1a1a1a1a1"),
        ]


class TestTracesStats:
    def _run(self, monkeypatch, argv: list[str], answer: dict[str, Any]) -> list[dict[str, Any]]:
        bodies: list[dict[str, Any]] = []

        def handler(request: httpx.Request) -> httpx.Response:
            assert request.method == "POST" and request.url.path == traces.STATS_PATH
            bodies.append(json.loads(request.content))
            return httpx.Response(200, json=answer)

        _run_cli(monkeypatch, ["traces", "stats", *argv], handler)
        return bodies

    def test_the_filter_flags_go_out_as_the_search_body(self, monkeypatch, capsys):
        (body,) = self._run(
            monkeypatch,
            ["--program", "p_0123456789Ab", "--status", "error", "--since", "2026-12-01", "--usage", "1d"],
            {"stats": {"trace_count": 3}, "in_flight": 0},
        )
        assert body["program_id"] == "p_0123456789Ab" and body["status"] == "error"
        assert body["start_time_from"].startswith("2026-12-01")
        assert body["include"] == ["usage"] and body["usage_period"] == "1d"
        assert "page" not in body and "page_size" not in body
        assert json.loads(capsys.readouterr().out)["stats"]["trace_count"] == 3

    def test_without_usage_no_section_is_asked_for(self, monkeypatch, capsys):
        (body,) = self._run(monkeypatch, [], {"stats": {}, "in_flight": 0})
        assert "include" not in body and "usage_period" not in body

    def test_a_window_serve_chose_is_named(self, monkeypatch, capsys):
        self._run(
            monkeypatch,
            [],
            {"stats": {}, "in_flight": 0, "default_window_applied": True, "start_time_from": "2026-12-03T00:00:00Z"},
        )
        assert "since 2026-12-03T00:00:00Z" in capsys.readouterr().err

    def test_a_query_without_a_program_is_refused_before_the_wire(self, monkeypatch):
        with pytest.raises(SystemExit):
            self._run(monkeypatch, ["-q", "charged"], {})


class TestTracesGrep:
    def _run(self, monkeypatch, argv: list[str]) -> list[httpx.Request]:
        sent: list[httpx.Request] = []

        def handler(request: httpx.Request) -> httpx.Response:
            sent.append(request)
            return httpx.Response(200, json={"program_id": "", "span_ids": ["b2b2b2b2b2b2b2b2"]})

        _run_cli(monkeypatch, ["traces", "grep", TRACE_ID, *argv], handler)
        return sent

    def test_grep_asks_for_the_spans_that_hold_the_term(self, monkeypatch, capsys):
        (request,) = self._run(monkeypatch, ["charged twice"])
        assert request.url.path == f"/api/v1/traces/{TRACE_ID}/span-matches"
        assert dict(request.url.params) == {"q": "charged twice"}
        assert json.loads(capsys.readouterr().out)["span_ids"] == ["b2b2b2b2b2b2b2b2"]

    def test_words_asks_for_the_words_instead(self, monkeypatch, capsys):
        (request,) = self._run(monkeypatch, ["char", "--words", "5"])
        assert dict(request.url.params) == {"q": "char", "words": "5"}
