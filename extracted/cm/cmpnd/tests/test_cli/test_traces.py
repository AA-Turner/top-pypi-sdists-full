"""Tests for cmpnd.cli.commands.traces."""

from __future__ import annotations

import argparse
import json
import sys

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

    def test_arrivals_alone_leaves_the_json_untouched(self, mock_client):
        # The route returns created_at whether or not the flag is given, so the
        # default JSON already carries arrivals and the flag has nothing to add
        # to it — and nothing to send.
        resp = {"trace": {"created_at": "2026-08-25T10:00:03Z"}, "spans": []}
        mock_client.get.return_value = resp
        args = _build_parser().parse_args(["traces", "show", TRACE_ID, "--arrivals"])
        assert traces.handle_show(mock_client, args) is resp
        mock_client.get.assert_called_once_with(f"/api/v1/traces/{TRACE_ID}")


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
        err = capsys.readouterr().err
        assert "the trace will not hold 2 label(s), as a trace holds at most 128 keys: k127, k128." in err
        assert "--remove KEY" in err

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
            (409, "fact_id f was already accepted on this trace with other labels"),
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
