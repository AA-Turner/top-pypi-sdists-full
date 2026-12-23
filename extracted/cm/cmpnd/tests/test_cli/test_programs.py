"""Tests for cmpnd.cli.commands.programs."""

from __future__ import annotations

import argparse
import json
from unittest import mock

import httpx
import pytest

from cmpnd.cli.api_client import ApiClient, CliError
from cmpnd.cli.commands import programs, valsets
from cmpnd.cli.commands.programs import (
    handle_registry_list,
    handle_registry_show,
)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cmpnd")
    sub = parser.add_subparsers(dest="resource")
    programs.register(sub)
    return parser


class TestProgramsList:
    def test_lists_the_orgs_programs_by_limit_and_offset(self, mock_client):
        listed = {"programs": [{"program_id": "p_0123456789Ab", "name": "triage"}], "total": 1}
        mock_client.get_text.return_value = json.dumps(listed)
        args = _build_parser().parse_args(["programs", "list"])
        assert args.func(mock_client, args) == listed
        mock_client.get_text.assert_called_once_with("/api/v1/programs", params={"limit": "50", "offset": "0"})

    def test_pages_by_any_offset(self, mock_client):
        mock_client.get_text.return_value = json.dumps({"programs": []})
        args = _build_parser().parse_args(["programs", "list", "--limit", "10", "--offset", "5"])
        args.func(mock_client, args)
        assert mock_client.get_text.call_args[1]["params"] == {"limit": "10", "offset": "5"}

    def test_tags_send_each_tag_and_untagged_sends_the_filter(self, mock_client):
        mock_client.get.return_value = {"programs": []}
        args = _build_parser().parse_args(["programs", "list", "--tag", "billing", "--tag", "prod"])
        args.func(mock_client, args)
        mock_client.get.assert_called_once_with(
            "/api/v1/programs", params={"limit": "50", "offset": "0", "tags": ["billing", "prod"]}
        )
        mock_client.get.reset_mock()
        args = _build_parser().parse_args(["programs", "list", "--untagged"])
        args.func(mock_client, args)
        mock_client.get.assert_called_once_with(
            "/api/v1/programs", params={"limit": "50", "offset": "0", "untagged": "true"}
        )

    def test_tags_go_on_the_wire_once_each(self):
        sent: list[httpx.Request] = []

        def handle(request: httpx.Request) -> httpx.Response:
            sent.append(request)
            return httpx.Response(200, json={"programs": []})

        args = _build_parser().parse_args(["programs", "list", "--tag", "billing", "--tag", "prod"])
        real = httpx.Client
        with mock.patch("httpx.Client", lambda **kwargs: real(**kwargs, transport=httpx.MockTransport(handle))):
            args.func(ApiClient(api_key="k", endpoint="http://serve.test"), args)
        assert sent[0].url.params.get_list("tags") == ["billing", "prod"]

    @pytest.mark.parametrize(
        "argv",
        [["--tag", "billing", "--untagged"], ["--tag", "billing", "--trashed"], ["--untagged", "--trashed"]],
    )
    def test_tag_filters_refuse_what_they_cannot_combine_with(self, mock_client, argv):
        args = _build_parser().parse_args(["programs", "list", *argv])
        with pytest.raises(CliError):
            args.func(mock_client, args)
        mock_client.get.assert_not_called()

    def test_deprecated_paging_still_works_and_warns(self, mock_client, capsys):
        args = _build_parser().parse_args(["programs", "list", "--page", "2", "--per-page", "5"])
        mock_client.get_text.return_value = json.dumps({"programs": []})
        args.func(mock_client, args)
        assert mock_client.get_text.call_args[1]["params"] == {"limit": "5", "offset": "5"}
        assert "deprecated" in capsys.readouterr().err

    @pytest.mark.parametrize(
        "flag",
        [["--name", "RAG"], ["--model", "gpt-4o"], ["--order-by", "best_score"], ["--order", "asc"]],
    )
    def test_optimized_program_flags_point_at_their_command(self, mock_client, flag):
        args = _build_parser().parse_args(["programs", "list", *flag])
        with pytest.raises(CliError, match=f"{flag[0]} .*`cmpnd programs optimized list`"):
            args.func(mock_client, args)
        mock_client.get.assert_not_called()
        mock_client.get_text.assert_not_called()


class TestProgramsListOnAnOlderServer:
    """A server from before the program list, such as self-host release 2026-001, has no
    GET /api/v1/programs. Its mux redirects the path to the dispatcher, which answers 404.
    The CLI then lists the programs that server recorded traces for, from /api/v1/modules."""

    MODULES = [
        {"program_signature_hash": "08729442d1b3a3bf", "name": "Triage"},
        {"program_signature_hash": "0000000000abcdef", "name": "Rag"},
        {"program_signature_hash": "00000000000c0ffe", "name": "Summarize"},
    ]

    def _over_the_wire(self, answers):
        """A real client over a transport that answers by path: `sent` collects the requests."""
        sent: list[httpx.Request] = []

        def handle(request: httpx.Request) -> httpx.Response:
            sent.append(request)
            return answers[request.url.path]

        real = httpx.Client
        patch = mock.patch("httpx.Client", lambda **kwargs: real(**kwargs, transport=httpx.MockTransport(handle)))
        return sent, patch

    def _list(self, answers, *argv: str):
        sent, patch = self._over_the_wire(answers)
        args = _build_parser().parse_args(["programs", "list", *argv])
        with patch:
            result = args.func(ApiClient(api_key="k", endpoint="http://serve.test"), args)
        return sent, result

    def test_a_redirect_falls_back_to_the_recorded_programs(self, capsys):
        redirect = httpx.Response(
            307,
            headers={"Location": "/api/v1/programs/?limit=2&offset=1"},
            text='<a href="/api/v1/programs/?limit=2&amp;offset=1">Temporary Redirect</a>.',
        )
        sent, result = self._list(
            {"/api/v1/programs": redirect, "/api/v1/modules": httpx.Response(200, json=self.MODULES)},
            "--limit",
            "2",
            "--offset",
            "1",
        )
        assert [r.url.path for r in sent] == ["/api/v1/programs", "/api/v1/modules"]
        assert result == {
            "programs": [{"name": "Rag"}, {"name": "Summarize"}],
            "total": 3,
            "complete": True,
            "limit": 2,
            "offset": 1,
            "has_more": False,
        }
        assert "predates the program list" in capsys.readouterr().err

    def test_a_full_answer_has_no_total_and_says_programs_are_missing(self, capsys):
        # Self-host release 2026-001 answers at most 200 recorded programs, and nothing pages past them.
        recorded = [{"program_signature_hash": f"{n:016x}", "name": f"P{n}"} for n in range(200)]
        _, result = self._list(
            {
                "/api/v1/programs": httpx.Response(404, json={"error": "not found"}),
                "/api/v1/modules": httpx.Response(200, json=recorded),
            },
            "--limit",
            "50",
            "--offset",
            "150",
        )
        assert result["programs"] == [{"name": f"P{n}"} for n in range(150, 200)]
        assert result["total"] is None
        assert result["complete"] is False
        assert result["has_more"] is False
        assert "at most 200" in capsys.readouterr().err

    def test_a_not_found_falls_back_too(self):
        sent, result = self._list(
            {
                "/api/v1/programs": httpx.Response(404, json={"error": "not found"}),
                "/api/v1/modules": httpx.Response(200, json=self.MODULES),
            }
        )
        assert [r.url.path for r in sent] == ["/api/v1/programs", "/api/v1/modules"]
        assert result["total"] == 3

    def test_no_recorded_program_shows_its_signature_hash(self):
        _, result = self._list(
            {
                "/api/v1/programs": httpx.Response(404, json={"error": "not found"}),
                "/api/v1/modules": httpx.Response(200, json=self.MODULES),
            }
        )
        assert all("program_signature_hash" not in row for row in result["programs"])
        assert [row["name"] for row in result["programs"]] == ["Triage", "Rag", "Summarize"]

    def test_a_current_server_answers_without_a_fallback(self):
        listed = {"programs": [{"program_id": "p_0123456789Ab", "name": "triage"}], "total": 1}
        sent, result = self._list({"/api/v1/programs": httpx.Response(200, json=listed)})
        assert [r.url.path for r in sent] == ["/api/v1/programs"]
        assert result == listed


class TestProgramsOptimizedList:
    def test_default_params(self, mock_client):
        mock_client.get.return_value = {"programs": []}
        args = _build_parser().parse_args(["programs", "optimized", "list"])
        assert args.func(mock_client, args) == {"programs": []}
        mock_client.get.assert_called_once_with(
            "/api/v1/programs/v2",
            params={"page": "1", "per_page": "50", "order_by": "run_count", "order_direction": "desc"},
        )

    def test_with_filters(self, mock_client):
        mock_client.get.return_value = {"programs": []}
        args = _build_parser().parse_args(
            ["programs", "optimized", "list", "--name", "RAG", "--model", "gpt-4o", "--order", "asc"]
            + ["--limit", "10", "--offset", "10"]
        )
        args.func(mock_client, args)
        params = mock_client.get.call_args[1]["params"]
        assert params["program_name"] == "RAG"
        assert params["model_name"] == "gpt-4o"
        assert params["order_direction"] == "asc"
        assert params["page"] == "2"

    def test_deprecated_paging_still_works_and_warns(self, mock_client, capsys):
        args = _build_parser().parse_args(["programs", "optimized", "list", "--page", "2", "--per-page", "5"])
        mock_client.get.return_value = {"programs": []}
        args.func(mock_client, args)
        params = mock_client.get.call_args[1]["params"]
        assert params["page"] == "2"
        assert params["per_page"] == "5"
        assert "deprecated" in capsys.readouterr().err

    def test_non_multiple_offset_errors(self, mock_client):
        args = _build_parser().parse_args(["programs", "optimized", "list", "--limit", "10", "--offset", "5"])
        with pytest.raises(CliError):
            args.func(mock_client, args)


PROGRAM_ID = "p_0123456789Ab"
NAMED = {"program_id": PROGRAM_ID, "name": "triage", "created": False, "trashed": False}
TRASHED = {**NAMED, "trashed": True}


class _Serve:
    """A real ApiClient over an httpx.MockTransport. ``answers`` maps "METHOD /path" to a response, and
    ``sent`` collects every request the CLI made, so a test checks what goes on the wire."""

    def __init__(self, answers: dict[str, httpx.Response]):
        self.answers = answers
        self.sent: list[httpx.Request] = []

    def _handle(self, request: httpx.Request) -> httpx.Response:
        self.sent.append(request)
        key = f"{request.method} {request.url.path}"
        if key not in self.answers:
            raise AssertionError(f"unexpected request {key}")
        return self.answers[key]

    def run(self, *argv: str, group: str = "programs") -> object:
        parser = argparse.ArgumentParser(prog="cmpnd")
        sub = parser.add_subparsers(dest="resource")
        programs.register(sub)
        valsets.register(sub)
        args = parser.parse_args([group, *argv])
        real = httpx.Client
        transport = httpx.MockTransport(self._handle)
        with mock.patch("httpx.Client", lambda **kwargs: real(**kwargs, transport=transport)):
            return args.func(ApiClient(api_key="k", endpoint="http://serve.test"), args)

    @property
    def paths(self) -> list[str]:
        return [f"{r.method} {r.url.path}" for r in self.sent]


def _ok(body: object) -> httpx.Response:
    return httpx.Response(200, json=body)


class TestProgramsReadsByNameOrID:
    """`show`, `traces`, `stats` and `usage` take a program name or a p_ id."""

    def test_show_resolves_a_name_and_reads_by_id(self):
        serve = _Serve(
            {
                "GET /api/v1/programs/by-name/triage": _ok(NAMED),
                f"GET /api/v1/programs/{PROGRAM_ID}": _ok({"program_id": PROGRAM_ID}),
            }
        )
        assert serve.run("show", "triage") == {"program_id": PROGRAM_ID}
        assert serve.paths == ["GET /api/v1/programs/by-name/triage", f"GET /api/v1/programs/{PROGRAM_ID}"]

    def test_show_asks_for_the_sections_include_names(self):
        serve = _Serve({f"GET /api/v1/programs/{PROGRAM_ID}": _ok({"program_id": PROGRAM_ID})})
        serve.run("show", PROGRAM_ID, "--include", "activity", "--include", "default_version")
        assert dict(serve.sent[0].url.params) == {"include": "activity,default_version"}

    def test_show_without_include_asks_for_the_default_sections(self):
        serve = _Serve({f"GET /api/v1/programs/{PROGRAM_ID}": _ok({"program_id": PROGRAM_ID})})
        serve.run("show", PROGRAM_ID)
        assert dict(serve.sent[0].url.params) == {}

    def test_show_refuses_a_section_the_route_does_not_answer(self):
        with pytest.raises(SystemExit):
            _build_parser().parse_args(["programs", "show", PROGRAM_ID, "--include", "traces"])

    def test_show_takes_an_id_without_a_lookup(self):
        serve = _Serve({f"GET /api/v1/programs/{PROGRAM_ID}": _ok({"program_id": PROGRAM_ID})})
        serve.run("show", PROGRAM_ID)
        assert serve.paths == [f"GET /api/v1/programs/{PROGRAM_ID}"]

    def test_show_reads_a_trashed_program(self):
        serve = _Serve(
            {
                "GET /api/v1/programs/by-name/triage": _ok(TRASHED),
                f"GET /api/v1/programs/{PROGRAM_ID}": _ok({"trashed": True}),
            }
        )
        assert serve.run("show", "triage") == {"trashed": True}

    def test_stats_reads_by_id(self):
        serve = _Serve(
            {
                "GET /api/v1/programs/by-name/triage": _ok(NAMED),
                f"GET /api/v1/programs/{PROGRAM_ID}/execution-stats": _ok({"trace_count": 12}),
            }
        )
        assert serve.run("stats", "triage") == {"trace_count": 12}
        assert serve.sent[-1].url.params.multi_items() == []

    def test_usage_reads_by_id_and_sends_the_window(self):
        serve = _Serve({f"GET /api/v1/programs/{PROGRAM_ID}/usage-history": _ok({"history": []})})
        serve.run("usage", PROGRAM_ID, "--hours", "6", "--period", "minute")
        assert dict(serve.sent[0].url.params) == {"hours": "6", "period": "minute"}

    def test_traces_search_by_program_id_over_the_widest_window(self):
        serve = _Serve(
            {
                "GET /api/v1/programs/by-name/triage": _ok(NAMED),
                "POST /api/v1/traces/search": _ok({"traces": []}),
            }
        )
        assert serve.run("traces", "triage", "--limit", "10", "--cursor", "c") == {"traces": []}
        assert json.loads(serve.sent[-1].content) == {
            "program_id": PROGRAM_ID,
            "page_size": 10,
            "cursor": "c",
            "max_window": True,
        }

    def test_traces_offset_is_deprecated_and_still_reads_its_page(self, capsys):
        serve = _Serve(
            {
                "GET /api/v1/programs/by-name/triage": _ok(NAMED),
                "POST /api/v1/traces/search": _ok({"traces": []}),
            }
        )
        serve.run("traces", "triage", "--limit", "10", "--offset", "20")
        assert json.loads(serve.sent[-1].content) == {
            "program_id": PROGRAM_ID,
            "page": 3,
            "page_size": 10,
            "max_window": True,
        }
        assert "'--offset' is deprecated; use '--cursor' instead." in capsys.readouterr().err

    def test_traces_refuse_a_page_larger_than_search_returns(self):
        # Trace search reads a page_size above 500 as 50, which would answer other rows than the ones asked for.
        serve = _Serve({})
        with pytest.raises(CliError, match="--limit is at most 500"):
            serve.run("traces", PROGRAM_ID, "--limit", "1000")
        assert serve.sent == []

    @pytest.mark.parametrize("verb", ["traces", "stats", "usage"])
    def test_a_trashed_program_has_no_activity_to_read(self, verb):
        serve = _Serve({"GET /api/v1/programs/by-name/triage": _ok(TRASHED)})
        with pytest.raises(CliError, match="in the Trash.*`cmpnd programs restore triage`"):
            serve.run(verb, "triage")
        assert serve.paths == ["GET /api/v1/programs/by-name/triage"]

    @pytest.mark.parametrize("verb", ["show", "traces", "stats", "usage"])
    def test_an_unknown_name_names_the_compiled_hash_command(self, verb):
        serve = _Serve(
            {
                "GET /api/v1/programs/by-name/8c1f0e2d": httpx.Response(404, json={"error": "no program"}),
                "GET /api/v1/programs/trash": _ok({"programs": [], "retention_days": 7}),
            }
        )
        with pytest.raises(CliError) as refused:
            serve.run(verb, "8c1f0e2d")
        message = str(refused.value)
        assert "no program in your organization is named '8c1f0e2d'" in message
        assert f"`cmpnd programs optimized {verb} 8c1f0e2d`" in message
        assert serve.paths == ["GET /api/v1/programs/by-name/8c1f0e2d", "GET /api/v1/programs/trash"]


class TestProgramsExamplesEvalsHistory:
    """`examples`, `evals` and `history` take a program name or a p_ id and read the program's records by id."""

    def test_examples_resolve_a_name_and_page_by_page_number(self):
        serve = _Serve(
            {
                "GET /api/v1/programs/by-name/triage": _ok(NAMED),
                f"GET /api/v1/signatures/{PROGRAM_ID}/examples": _ok({"examples": []}),
            }
        )
        assert serve.run("examples", "triage", "--limit", "25", "--offset", "25") == {"examples": []}
        assert serve.paths == ["GET /api/v1/programs/by-name/triage", f"GET /api/v1/signatures/{PROGRAM_ID}/examples"]
        assert dict(serve.sent[-1].url.params) == {"page": "2", "per_page": "25"}

    def test_examples_refuse_an_offset_off_the_page_grid(self):
        serve = _Serve({})
        with pytest.raises(CliError):
            serve.run("examples", PROGRAM_ID, "--limit", "10", "--offset", "5")
        assert serve.sent == []

    def test_evals_take_an_id_without_a_lookup_and_send_only_the_limit(self):
        serve = _Serve({f"GET /api/v1/signatures/{PROGRAM_ID}/evals": _ok({"evals": []})})
        serve.run("evals", PROGRAM_ID, "--limit", "5")
        assert serve.paths == [f"GET /api/v1/signatures/{PROGRAM_ID}/evals"]
        assert dict(serve.sent[0].url.params) == {"limit": "5"}

    def test_evals_offer_no_offset(self):
        # The route caps rows and has no offset, so an --offset it dropped would read as a page never received.
        with pytest.raises(SystemExit):
            _build_parser().parse_args(["programs", "evals", PROGRAM_ID, "--offset", "10"])

    def test_history_reads_by_id(self):
        serve = _Serve(
            {
                "GET /api/v1/programs/by-name/triage": _ok(NAMED),
                f"GET /api/v1/signatures/{PROGRAM_ID}/history": _ok({"history": []}),
            }
        )
        assert serve.run("history", "triage") == {"history": []}
        assert serve.sent[-1].url.params.multi_items() == []

    @pytest.mark.parametrize("verb", ["examples", "evals", "history"])
    def test_a_trashed_program_has_no_records_to_read(self, verb):
        serve = _Serve({"GET /api/v1/programs/by-name/triage": _ok(TRASHED)})
        with pytest.raises(CliError, match="in the Trash"):
            serve.run(verb, "triage")
        assert serve.paths == ["GET /api/v1/programs/by-name/triage"]

    @pytest.mark.parametrize("verb", ["examples", "evals", "history"])
    def test_a_hash_is_looked_up_as_a_name(self, verb):
        # A signature hash names no program, so the CLI reads one only as a program name.
        serve = _Serve(
            {
                "GET /api/v1/programs/by-name/9150d0b2c4a5f670": httpx.Response(404, json={"error": "no program"}),
                "GET /api/v1/programs/trash": _ok({"programs": [], "retention_days": 7}),
            }
        )
        with pytest.raises(CliError) as refused:
            serve.run(verb, "9150d0b2c4a5f670")
        assert "no program in your organization is named '9150d0b2c4a5f670'" in str(refused.value)
        assert "optimized" not in str(refused.value)
        assert all("/signatures/" not in path for path in serve.paths)


class TestProgramsOptimizedReads:
    """The compiled-hash reads moved under `programs optimized`."""

    def test_show(self):
        serve = _Serve({"GET /api/v1/programs/abc": _ok({"program_hash": "abc"})})
        assert serve.run("optimized", "show", "abc") == {"program_hash": "abc"}

    def test_traces(self):
        serve = _Serve({"GET /api/v1/programs/abc/traces": _ok({"traces": []})})
        serve.run("optimized", "traces", "abc", "--limit", "10", "--offset", "5")
        assert dict(serve.sent[0].url.params) == {"limit": "10", "offset": "5"}

    def test_traces_sends_no_offset_unless_given(self):
        # The route marks offset deprecated, so the first page leaves it off.
        serve = _Serve({"GET /api/v1/programs/abc/traces": _ok({"traces": []})})
        serve.run("optimized", "traces", "abc", "--limit", "10")
        assert dict(serve.sent[0].url.params) == {"limit": "10"}

    def test_stats(self):
        serve = _Serve({"GET /api/v1/programs/abc/execution-stats": _ok({"trace_count": 12})})
        serve.run("optimized", "stats", "abc")
        assert serve.paths == ["GET /api/v1/programs/abc/execution-stats"]

    def test_usage(self):
        serve = _Serve({"GET /api/v1/programs/abc/usage-history": _ok({"history": []})})
        serve.run("optimized", "usage", "abc")
        assert dict(serve.sent[0].url.params) == {"hours": "24"}

    @pytest.mark.parametrize("group", [[], ["optimized"]])
    def test_usage_rejects_an_unknown_period(self, group):
        # An unrecognised period buckets hourly server-side rather than failing,
        # so a typo would answer a different question than the one asked.
        with pytest.raises(SystemExit):
            _build_parser().parse_args(["programs", *group, "usage", "abc", "--period", "fortnight"])


class TestProgramsRegistry:
    def test_list_uses_limit_offset(self, mock_client):
        mock_client.get.return_value = {"programs": [], "total": 0}
        handle_registry_list(mock_client, argparse.Namespace(limit=25, offset=50))
        mock_client.get.assert_called_once_with("/api/v1/programs/registry", params={"limit": "25", "offset": "50"})

    def test_show_calls_correct_endpoint(self, mock_client):
        mock_client.get.return_value = {"registry": {}}
        handle_registry_show(mock_client, argparse.Namespace(id="reg-1"))
        mock_client.get.assert_called_once_with("/api/v1/programs/registry/reg-1")

    def test_registry_is_a_nested_group(self):
        parser = _build_parser()
        assert parser.parse_args(["programs", "registry", "list"]).func is programs.handle_registry_list
        assert parser.parse_args(["programs", "registry", "show", "reg-1"]).func is programs.handle_registry_show


def _unknown_name_on_a_current_server(path: str, params: object = None) -> object:
    """A current server: the name lookup answers 404, and the Trash listing answers 200."""
    if path == "/api/v1/programs/trash":
        return {"programs": [], "retention_days": 7}
    raise CliError("not found", status_code=404)


def _named(program_id: str, name: str, *, trashed: bool) -> dict[str, object]:
    return {"program_id": program_id, "name": name, "created": False, "trashed": trashed}


class TestProgramsTrash:
    def test_a_name_resolves_then_moves_to_the_trash(self, mock_client):
        mock_client.get.return_value = _named("p_0123456789Ab", "triage", trashed=False)
        mock_client.post.return_value = {"program_id": "p_0123456789Ab", "trashed": True}
        args = _build_parser().parse_args(["programs", "trash", "triage"])
        result = args.func(mock_client, args)
        mock_client.get.assert_called_once_with("/api/v1/programs/by-name/triage")
        mock_client.post.assert_called_once_with("/api/v1/programs/p_0123456789Ab/trash")
        assert result == {"program_id": "p_0123456789Ab", "trashed": True}

    def test_a_program_id_goes_straight_to_the_route(self, mock_client):
        mock_client.post.return_value = {"program_id": "p_0123456789Ab", "trashed": True}
        args = _build_parser().parse_args(["programs", "trash", "p_0123456789Ab"])
        args.func(mock_client, args)
        mock_client.get.assert_not_called()
        mock_client.post.assert_called_once_with("/api/v1/programs/p_0123456789Ab/trash")

    def test_a_name_already_in_the_trash_is_not_moved_again(self, mock_client, capsys):
        mock_client.get.return_value = _named("p_0123456789Ab", "triage", trashed=True)
        args = _build_parser().parse_args(["programs", "trash", "triage"])
        result = args.func(mock_client, args)
        mock_client.post.assert_not_called()
        assert result == {"program_id": "p_0123456789Ab", "trashed": True}
        assert "already in the Trash" in capsys.readouterr().err

    def test_an_unknown_name_says_so(self, mock_client):
        mock_client.get.side_effect = _unknown_name_on_a_current_server
        args = _build_parser().parse_args(["programs", "trash", "nobody"])
        with pytest.raises(CliError, match="no program in your organization is named 'nobody'"):
            args.func(mock_client, args)
        mock_client.post.assert_not_called()

    def test_a_name_resolves_through_the_by_name_route(self, mock_client):
        mock_client.get.return_value = _named("p_0123456789Ab", "a.b_c", trashed=False)
        args = _build_parser().parse_args(["programs", "trash", "a.b_c"])
        args.func(mock_client, args)
        mock_client.get.assert_called_once_with("/api/v1/programs/by-name/a.b_c")

    def test_a_bad_name_fails_before_any_request(self, mock_client):
        args = _build_parser().parse_args(["programs", "trash", "has space"])
        with pytest.raises(CliError, match="not a valid program name"):
            args.func(mock_client, args)
        mock_client.get.assert_not_called()


class TestProgramsRestore:
    def test_restores_a_trashed_name(self, mock_client):
        mock_client.get.return_value = _named("p_0123456789Ab", "triage", trashed=True)
        mock_client.post.return_value = {"program_id": "p_0123456789Ab", "trashed": False}
        args = _build_parser().parse_args(["programs", "restore", "triage"])
        args.func(mock_client, args)
        mock_client.post.assert_called_once_with("/api/v1/programs/p_0123456789Ab/restore")

    def test_a_live_name_is_not_in_the_trash(self, mock_client):
        mock_client.get.return_value = _named("p_0123456789Ab", "triage", trashed=False)
        args = _build_parser().parse_args(["programs", "restore", "triage"])
        with pytest.raises(CliError, match="not in the Trash") as refused:
            args.func(mock_client, args)
        assert "`cmpnd programs list --trashed`" in str(refused.value)
        mock_client.post.assert_not_called()


class TestProgramsPurge:
    def test_purge_needs_force_off_a_terminal(self, mock_client, monkeypatch):
        monkeypatch.setattr("sys.stdin.isatty", lambda: False)
        mock_client.get.return_value = _named("p_0123456789Ab", "triage", trashed=True)
        args = _build_parser().parse_args(["programs", "purge", "triage"])
        with pytest.raises(CliError, match="--force"):
            args.func(mock_client, args)
        mock_client.post.assert_not_called()

    def test_purge_with_force_purges(self, mock_client):
        mock_client.get.return_value = _named("p_0123456789Ab", "triage", trashed=True)
        mock_client.post.return_value = {"program_id": "p_0123456789Ab", "purged": True}
        args = _build_parser().parse_args(["programs", "purge", "triage", "--force"])
        assert args.func(mock_client, args) == {"program_id": "p_0123456789Ab", "purged": True}
        mock_client.post.assert_called_once_with("/api/v1/programs/p_0123456789Ab/purge")

    def test_a_live_program_is_never_purged(self, mock_client):
        mock_client.get.return_value = _named("p_0123456789Ab", "triage", trashed=False)
        args = _build_parser().parse_args(["programs", "purge", "triage", "--force"])
        with pytest.raises(CliError, match="cmpnd programs trash triage"):
            args.func(mock_client, args)
        mock_client.post.assert_not_called()

    def test_all_with_force_empties_the_trash_without_listing_it(self, mock_client):
        # Listing needs traces:read, so --force skips it and a key that may only write still empties the Trash.
        mock_client.post.return_value = {"purged": 1, "kept": 0}
        args = _build_parser().parse_args(["programs", "purge", "--all", "--force"])
        assert args.func(mock_client, args) == {"purged": 1, "kept": 0}
        mock_client.get.assert_not_called()
        mock_client.post.assert_called_once_with("/api/v1/programs/trash/empty")

    def test_all_confirms_with_the_count_at_a_terminal(self, mock_client, monkeypatch):
        mock_client.get.return_value = {"programs": [{"program_id": "p_0123456789Ab"}] * 2, "retention_days": 7}
        mock_client.post.return_value = {"purged": 2, "kept": 0}
        monkeypatch.setattr("sys.stdin.isatty", lambda: True)
        prompts: list[str] = []
        monkeypatch.setattr("builtins.input", lambda prompt: prompts.append(prompt) or "yes")
        args = _build_parser().parse_args(["programs", "purge", "--all"])
        assert args.func(mock_client, args) == {"purged": 2, "kept": 0}
        mock_client.get.assert_called_once_with("/api/v1/programs/trash")
        mock_client.post.assert_called_once_with("/api/v1/programs/trash/empty")
        assert prompts

    def test_all_with_an_empty_trash_sends_nothing(self, mock_client):
        mock_client.get.return_value = {"programs": [], "retention_days": 7}
        args = _build_parser().parse_args(["programs", "purge", "--all"])
        assert args.func(mock_client, args) == {"purged": 0, "kept": 0}
        mock_client.post.assert_not_called()

    def test_all_and_a_program_together_are_refused(self, mock_client):
        args = _build_parser().parse_args(["programs", "purge", "triage", "--all", "--force"])
        with pytest.raises(CliError, match="either"):
            args.func(mock_client, args)
        mock_client.get.assert_not_called()
        mock_client.post.assert_not_called()


class TestProgramsRename:
    def test_a_name_resolves_then_the_program_is_renamed_by_id(self, mock_client):
        mock_client.get.return_value = _named("p_0123456789Ab", "sketch-3fa9", trashed=False)
        mock_client.post.return_value = {"program_id": "p_0123456789Ab", "name": "triage"}
        args = _build_parser().parse_args(["programs", "rename", "sketch-3fa9", "triage"])
        assert args.func(mock_client, args) == {"program_id": "p_0123456789Ab", "name": "triage"}
        mock_client.get.assert_called_once_with("/api/v1/programs/by-name/sketch-3fa9")
        mock_client.post.assert_called_once_with("/api/v1/programs/p_0123456789Ab/rename", json={"name": "triage"})

    def test_a_program_id_goes_straight_to_the_route(self, mock_client):
        mock_client.post.return_value = {"program_id": "p_0123456789Ab", "name": "triage"}
        args = _build_parser().parse_args(["programs", "rename", "p_0123456789Ab", "triage"])
        args.func(mock_client, args)
        mock_client.get.assert_not_called()
        mock_client.post.assert_called_once_with("/api/v1/programs/p_0123456789Ab/rename", json={"name": "triage"})

    @pytest.mark.parametrize("new_name", ["has space", "p_research", ""])
    def test_a_bad_new_name_fails_before_any_request(self, mock_client, new_name):
        args = _build_parser().parse_args(["programs", "rename", "p_0123456789Ab", new_name])
        with pytest.raises(CliError, match="not a valid program name"):
            args.func(mock_client, args)
        mock_client.get.assert_not_called()
        mock_client.post.assert_not_called()

    def test_a_trashed_program_is_restored_first(self, mock_client):
        mock_client.get.return_value = _named("p_0123456789Ab", "sketch-3fa9", trashed=True)
        args = _build_parser().parse_args(["programs", "rename", "sketch-3fa9", "triage"])
        with pytest.raises(CliError, match="in the Trash") as refused:
            args.func(mock_client, args)
        assert "`cmpnd programs restore sketch-3fa9`" in str(refused.value)
        mock_client.post.assert_not_called()

    def test_an_unknown_name_says_so(self, mock_client):
        mock_client.get.side_effect = _unknown_name_on_a_current_server
        args = _build_parser().parse_args(["programs", "rename", "nobody", "triage"])
        with pytest.raises(CliError, match="no program in your organization is named 'nobody'"):
            args.func(mock_client, args)
        mock_client.post.assert_not_called()

    def test_clear_leaves_the_program_unnamed(self, mock_client):
        mock_client.get.return_value = _named("p_0123456789Ab", "sketch-3fa9", trashed=False)
        mock_client.delete.return_value = {"program_id": "p_0123456789Ab", "name": None}
        args = _build_parser().parse_args(["programs", "rename", "sketch-3fa9", "--clear"])
        assert args.func(mock_client, args) == {"program_id": "p_0123456789Ab", "name": None}
        mock_client.get.assert_called_once_with("/api/v1/programs/by-name/sketch-3fa9")
        mock_client.delete.assert_called_once_with("/api/v1/programs/p_0123456789Ab/name")
        mock_client.post.assert_not_called()

    @pytest.mark.parametrize("argv", [["p_0123456789Ab"], ["p_0123456789Ab", "triage", "--clear"]])
    def test_clear_and_a_name_are_one_or_the_other(self, mock_client, argv):
        args = _build_parser().parse_args(["programs", "rename", *argv])
        with pytest.raises(CliError, match="either a new NAME or --clear"):
            args.func(mock_client, args)
        mock_client.get.assert_not_called()
        mock_client.post.assert_not_called()
        mock_client.delete.assert_not_called()

    def test_a_deployed_program_keeps_its_name_and_says_why(self):
        def handle(request: httpx.Request) -> httpx.Response:
            assert (request.method, request.url.path) == ("DELETE", f"/api/v1/programs/{PROGRAM_ID}/name")
            return httpx.Response(
                409, json={"error": "a deployed program keeps its name", "error_code": "program_deployed"}
            )

        assert "a deployed program keeps its name" in self._over_http(handle, PROGRAM_ID, "--clear")

    def _over_http(self, handle, *argv: str) -> str:
        real = httpx.Client
        args = _build_parser().parse_args(["programs", "rename", *argv])
        with mock.patch("httpx.Client", lambda **kwargs: real(**kwargs, transport=httpx.MockTransport(handle))):
            with pytest.raises(CliError) as refused:
                args.func(ApiClient(api_key="k", endpoint="http://serve.test"), args)
        return str(refused.value)

    def test_a_taken_name_shows_the_servers_refusal(self):
        sent: list[str] = []

        def handle(request: httpx.Request) -> httpx.Response:
            sent.append(f"{request.method} {request.url.path} {json.loads(request.content)}")
            return httpx.Response(409, json={"error": 'a program already answers to this name: "triage"'})

        message = self._over_http(handle, PROGRAM_ID, "triage")
        assert sent == [f"POST /api/v1/programs/{PROGRAM_ID}/rename {{'name': 'triage'}}"]
        assert "already answers to this name" in message

    def test_a_server_without_the_rename_route_points_at_the_web_app(self):
        # A server with program ids from before the rename route answers a POST there with 405, because its GET
        # dispatcher owns the path, and answers the Trash listing with 200.
        def handle(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/api/v1/programs/trash":
                return httpx.Response(200, json={"programs": [], "retention_days": 7})
            return httpx.Response(405, text="Method Not Allowed\n")

        message = self._over_http(handle, PROGRAM_ID, "triage")
        assert "predates renaming a program through the API" in message
        assert f"/ui/programs/{PROGRAM_ID}" in message


class TestProgramsListTrashed:
    def test_lists_the_trash(self, mock_client):
        mock_client.get.return_value = {"programs": [], "retention_days": 7}
        args = _build_parser().parse_args(["programs", "list", "--trashed"])
        assert args.func(mock_client, args) == {"programs": [], "retention_days": 7}
        mock_client.get.assert_called_once_with("/api/v1/programs/trash")

    @pytest.mark.parametrize("flag", [["--limit", "5"], ["--offset", "10"], ["--page", "2"]])
    def test_paging_and_sort_do_not_apply(self, mock_client, flag):
        args = _build_parser().parse_args(["programs", "list", "--trashed", *flag])
        with pytest.raises(CliError, match=f"{flag[0]} does not apply"):
            args.func(mock_client, args)
        mock_client.get.assert_not_called()


class TestProgramsOnAServerWithoutProgramIDs:
    """Self-host release 2026-001 has no program names, p_ ids or Trash API. It reads every path under
    /api/v1/programs/ as a compiled program hash, so a GET answers 404 and a POST answers 405, and its trace
    search ignores program_id. These answers are the ones that server gave on 2026-10-28. The CLI refuses with
    an error that says what the server lacks, and never reports a missing name or an unfiltered trace list."""

    def _answer(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if request.method == "POST" and path == "/api/v1/traces/search":
            return httpx.Response(200, json={"traces": [{"trace_id": "t1"}], "ignored_fields": ["program_id"]})
        if request.method == "POST" and path.startswith("/api/v1/programs/"):
            return httpx.Response(405, text="Method Not Allowed\n")
        if path.startswith("/api/v1/programs/by-name/"):
            return httpx.Response(404, json={"error": "not found"})
        if path.startswith("/api/v1/programs/"):
            return httpx.Response(404, json={"error": "program not found"})
        if path == "/api/v1/valsets":
            return httpx.Response(422, json={"error": "program must be a program id"})
        if path.startswith("/api/v1/signatures/"):
            return httpx.Response(404, json={"error": "signature not found"})
        raise AssertionError(f"unexpected {request.method} {path}")

    def _cmd(self, *argv: str, group: str = "programs") -> tuple[list[str], str]:
        sent: list[str] = []

        def handle(request: httpx.Request) -> httpx.Response:
            sent.append(f"{request.method} {request.url.path}")
            return self._answer(request)

        real = httpx.Client
        parser = argparse.ArgumentParser(prog="cmpnd")
        sub = parser.add_subparsers(dest="resource")
        programs.register(sub)
        valsets.register(sub)
        args = parser.parse_args([group, *argv])
        with mock.patch("httpx.Client", lambda **kwargs: real(**kwargs, transport=httpx.MockTransport(handle))):
            with pytest.raises(CliError) as refused:
                args.func(ApiClient(api_key="k", endpoint="http://serve.test"), args)
        return sent, str(refused.value)

    @pytest.mark.parametrize(
        "argv",
        [
            ["trash", "triage"],
            ["trash", PROGRAM_ID],
            ["restore", PROGRAM_ID],
            ["purge", PROGRAM_ID, "--force"],
            ["purge", "--all", "--force"],
            ["list", "--trashed"],
        ],
    )
    def test_the_trash_commands_say_the_server_has_no_trash_api(self, argv):
        _, message = self._cmd(*argv)
        assert "predates program names, p_ ids and the Trash API" in message
        assert "/ui/account/trash" in message
        assert "no program in your organization" not in message

    @pytest.mark.parametrize("argv", [["rename", "triage", "renamed"], ["rename", PROGRAM_ID, "renamed"]])
    def test_rename_says_the_server_has_no_program_names(self, argv):
        _, message = self._cmd(*argv)
        assert "predates program names, p_ ids and the Trash API" in message
        assert "no program in your organization" not in message

    @pytest.mark.parametrize(
        "argv",
        [["show", "triage"], ["stats", "triage"], ["show", PROGRAM_ID], ["stats", PROGRAM_ID], ["usage", PROGRAM_ID]],
    )
    def test_the_reads_point_at_the_compiled_hash_commands(self, argv):
        _, message = self._cmd(*argv)
        verb = argv[0]
        assert "predates program names, p_ ids and the Trash API" in message
        assert f"`cmpnd programs optimized {verb} HASH`" in message

    @pytest.mark.parametrize(
        "argv", [["examples", "triage"], ["evals", PROGRAM_ID], ["history", PROGRAM_ID], ["history", "triage"]]
    )
    def test_the_program_record_reads_say_to_upgrade(self, argv):
        _, message = self._cmd(*argv)
        assert "predates program names, p_ ids and the Trash API" in message
        assert "Upgrade the server" in message
        assert "optimized" not in message

    def test_traces_by_id_refuse_rather_than_print_every_trace(self):
        sent, message = self._cmd("traces", PROGRAM_ID)
        assert sent == ["POST /api/v1/traces/search"]
        assert "predates program names, p_ ids and the Trash API" in message
        assert "`cmpnd programs optimized traces HASH`" in message

    def test_valsets_by_name_say_to_upgrade(self):
        sent, message = self._cmd("list", "triage", group="valsets")
        assert "predates program names, p_ ids and the Trash API" in message
        assert "Upgrade the server" in message
        assert "hash" not in message
        assert "POST /api/v1/valsets" not in sent and "GET /api/v1/valsets" not in sent

    def test_a_current_server_still_says_a_name_is_unknown(self):
        sent: list[str] = []

        def handle(request: httpx.Request) -> httpx.Response:
            sent.append(f"{request.method} {request.url.path}")
            if request.url.path == "/api/v1/programs/trash":
                return httpx.Response(200, json={"programs": [], "retention_days": 7})
            return httpx.Response(404, json={"error": "no program in this organization answers to this name"})

        real = httpx.Client
        args = _build_parser().parse_args(["programs", "show", "nobody"])
        with mock.patch("httpx.Client", lambda **kwargs: real(**kwargs, transport=httpx.MockTransport(handle))):
            with pytest.raises(CliError, match="no program in your organization is named 'nobody'"):
                args.func(ApiClient(api_key="k", endpoint="http://serve.test"), args)
        assert sent == ["GET /api/v1/programs/by-name/nobody", "GET /api/v1/programs/trash"]


_TAGS = {
    "program_id": "p_trend0000001",
    "tags": [
        {"name": "canary", "deployment_id": "d_canary000001", "is_default": False},
        {"name": "main", "deployment_id": "d_main00000001", "is_default": True},
    ],
}


def _gets(mock_client, tags=_TAGS):
    """Answer the by-name lookup and the tag list as serve does."""

    def get(path, params=None):
        if path == "/api/v1/programs/by-name/trend":
            return {"program_id": "p_trend0000001", "trashed": False}
        if path == "/api/v1/programs/p_trend0000001/tags":
            return tags
        raise AssertionError(f"unexpected GET {path}")

    mock_client.get.side_effect = get


class TestProgramsTags:
    def test_lists_the_default_first(self, mock_client, monkeypatch):
        _gets(mock_client)
        monkeypatch.setattr("sys.stdout.isatty", lambda: False)
        args = _build_parser().parse_args(["programs", "tags", "trend"])
        out = args.func(mock_client, args)
        assert [t["name"] for t in out["tags"]] == ["main", "canary"]

    @pytest.mark.parametrize("status", [404, 405])
    def test_an_older_server_is_named(self, mock_client, status):
        mock_client.get.side_effect = [
            {"program_id": "p_trend0000001", "trashed": False},
            CliError("not found", status_code=status),
        ]
        args = _build_parser().parse_args(["programs", "tags", "trend"])
        with pytest.raises(CliError, match="does not support program versions"):
            args.func(mock_client, args)


class TestProgramsTag:
    def test_sends_the_version_the_user_confirmed(self, mock_client, monkeypatch):
        _gets(mock_client)
        mock_client.put.return_value = {"name": "main", "deployment_id": "d_new000000001", "is_default": True}
        monkeypatch.setattr("sys.stdin.isatty", lambda: True)
        prompts = []
        monkeypatch.setattr("builtins.input", lambda prompt: prompts.append(prompt) or "y")
        args = _build_parser().parse_args(["programs", "tag", "trend", "main", "d_new000000001", "--reason", "ship"])
        args.func(mock_client, args)
        assert "from d_main00000001 to d_new000000001" in prompts[0]
        mock_client.put.assert_called_once_with(
            "/api/v1/programs/p_trend0000001/tags/main",
            json={"deployment_id": "d_new000000001", "reason": "ship", "expected_deployment_id": "d_main00000001"},
        )

    def test_tag_keeps_the_move_and_prints_a_frontend_warning(self, mock_client, capsys):
        _gets(mock_client)
        mock_client.put.return_value = {
            "name": "main",
            "deployment_id": "d_new000000001",
            "frontend_warning": "Check the frontend factory.",
        }
        args = _build_parser().parse_args(["programs", "tag", "trend", "main", "d_new000000001", "--yes"])
        assert args.func(mock_client, args)["deployment_id"] == "d_new000000001"
        assert "Check the frontend factory." in capsys.readouterr().err

    def test_a_new_tag_expects_none_and_a_script_must_say_yes(self, mock_client, monkeypatch):
        _gets(mock_client)
        monkeypatch.setattr("sys.stdin.isatty", lambda: False)
        args = _build_parser().parse_args(["programs", "tag", "trend", "nightly", "d_new000000001"])
        with pytest.raises(CliError, match="--yes"):
            args.func(mock_client, args)
        mock_client.put.assert_not_called()
        mock_client.put.return_value = {"name": "nightly", "deployment_id": "d_new000000001"}
        args = _build_parser().parse_args(["programs", "tag", "trend", "nightly", "d_new000000001", "--yes"])
        args.func(mock_client, args)
        assert mock_client.put.call_args.kwargs["json"] == {"deployment_id": "d_new000000001", "expect_absent": True}

    @pytest.mark.parametrize(
        ("flags", "sent"),
        [
            (["--expect", "d_old000000001"], {"expected_deployment_id": "d_old000000001"}),
            (["--create"], {"expect_absent": True}),
        ],
    )
    def test_ci_flags_send_their_expectation_without_reading(self, mock_client, flags, sent):
        mock_client.get.return_value = {"program_id": "p_trend0000001", "trashed": False}
        mock_client.put.return_value = {"name": "main", "deployment_id": "d_new000000001"}
        args = _build_parser().parse_args(["programs", "tag", "trend", "main", "d_new000000001", *flags])
        args.func(mock_client, args)
        assert mock_client.put.call_args.kwargs["json"] == {"deployment_id": "d_new000000001", **sent}
        assert mock_client.get.call_count == 1

    def test_a_tag_moved_meanwhile_names_where_it_points_now(self, mock_client):
        mock_client.get.return_value = {"program_id": "p_trend0000001", "trashed": False}
        mock_client.put.side_effect = CliError(
            "conflict",
            status_code=409,
            error_code="tag_moved",
            detail={"error_code": "tag_moved", "current_deployment_id": "d_rolledback01"},
        )
        args = _build_parser().parse_args(
            ["programs", "tag", "trend", "main", "d_new000000001", "--expect", "d_old000000001"]
        )
        with pytest.raises(CliError, match="points at d_rolledback01"):
            args.func(mock_client, args)

    def test_create_on_an_existing_tag_says_it_exists(self, mock_client):
        mock_client.get.return_value = {"program_id": "p_trend0000001", "trashed": False}
        mock_client.put.side_effect = CliError(
            "conflict",
            status_code=409,
            error_code="tag_exists",
            detail={"error_code": "tag_exists", "current_deployment_id": "d_ONfZ5IjMTrbd"},
        )
        args = _build_parser().parse_args(["programs", "tag", "trend", "canary", "d_h2NLbDmoX3TD", "--create", "--yes"])
        with pytest.raises(CliError) as caught:
            args.func(mock_client, args)
        message = str(caught.value)
        assert "trend:canary already exists and points at d_ONfZ5IjMTrbd" in message
        assert "--expect d_ONfZ5IjMTrbd" in message
        assert "changed since it was read" not in message

    def test_a_program_slot_refuses_an_address(self, mock_client):
        args = _build_parser().parse_args(["programs", "tags", "trend:main"])
        with pytest.raises(CliError, match="takes a program, not a version"):
            args.func(mock_client, args)


class TestProgramsUntag:
    @pytest.mark.parametrize("verb", [["untag", "trend", "canary"], ["tag", "trend", "canary", "d_canary000001"]])
    @pytest.mark.parametrize("expect", ["", "  "])
    def test_an_empty_expect_refuses_before_any_request(self, mock_client, verb, expect):
        args = _build_parser().parse_args(["programs", *verb, "--expect", expect, "--yes"])
        with pytest.raises(CliError, match="--expect names no version"):
            args.func(mock_client, args)
        mock_client.get.assert_not_called()
        mock_client.delete.assert_not_called()
        mock_client.put.assert_not_called()

    def test_removes_the_version_the_user_confirmed(self, mock_client, monkeypatch, capsys):
        _gets(mock_client)
        mock_client.delete.return_value = {"name": "canary", "deployment_id": "d_canary000001", "is_default": False}
        monkeypatch.setattr("sys.stdin.isatty", lambda: True)
        prompts = []
        monkeypatch.setattr("builtins.input", lambda prompt: prompts.append(prompt) or "y")
        args = _build_parser().parse_args(["programs", "untag", "trend", "canary", "--reason", "superseded"])
        out = args.func(mock_client, args)
        assert "remove trend:canary from d_canary000001" in prompts[0]
        mock_client.delete.assert_called_once_with(
            "/api/v1/programs/p_trend0000001/tags/canary?expected_deployment_id=d_canary000001&reason=superseded"
        )
        assert out["deployment_id"] == "d_canary000001"
        assert "Removed trend:canary from d_canary000001" in capsys.readouterr().err

    def test_a_script_must_say_yes(self, mock_client, monkeypatch):
        _gets(mock_client)
        monkeypatch.setattr("sys.stdin.isatty", lambda: False)
        args = _build_parser().parse_args(["programs", "untag", "trend", "canary"])
        with pytest.raises(CliError, match="--yes"):
            args.func(mock_client, args)
        mock_client.delete.assert_not_called()

    def test_the_default_is_refused_before_sending(self, mock_client):
        _gets(mock_client)
        args = _build_parser().parse_args(["programs", "untag", "trend", "main", "--yes"])
        with pytest.raises(CliError, match="cmpnd programs tag trend main"):
            args.func(mock_client, args)
        mock_client.delete.assert_not_called()

    def test_an_unknown_tag_is_named_before_sending(self, mock_client):
        _gets(mock_client)
        args = _build_parser().parse_args(["programs", "untag", "trend", "nightly", "--yes"])
        with pytest.raises(CliError, match="has no tag nightly"):
            args.func(mock_client, args)
        mock_client.delete.assert_not_called()

    def test_expect_sends_without_reading_the_tags(self, mock_client):
        mock_client.get.return_value = {"program_id": "p_trend0000001", "trashed": False}
        mock_client.delete.return_value = {"name": "canary", "deployment_id": "d_canary000001"}
        args = _build_parser().parse_args(["programs", "untag", "trend", "canary", "--expect", "d_canary000001"])
        args.func(mock_client, args)
        mock_client.delete.assert_called_once_with(
            "/api/v1/programs/p_trend0000001/tags/canary?expected_deployment_id=d_canary000001"
        )
        assert mock_client.get.call_count == 1

    def test_a_tag_moved_meanwhile_names_where_it_points_now(self, mock_client):
        mock_client.get.return_value = {"program_id": "p_trend0000001", "trashed": False}
        mock_client.delete.side_effect = CliError(
            "conflict",
            status_code=409,
            error_code="tag_moved",
            detail={"error_code": "tag_moved", "current_deployment_id": "d_rolledback01"},
        )
        args = _build_parser().parse_args(["programs", "untag", "trend", "canary", "--expect", "d_old000000001"])
        with pytest.raises(CliError, match="points at d_rolledback01"):
            args.func(mock_client, args)


class TestProgramsUntagOnTheWire:
    def test_untag_sends_a_bodyless_delete_with_its_expectation_in_the_query(self):
        serve = _Serve(
            {
                "GET /api/v1/programs/by-name/triage": _ok(NAMED),
                f"DELETE /api/v1/programs/{PROGRAM_ID}/tags/canary": _ok(
                    {"name": "canary", "deployment_id": "d_canary000001", "is_default": False}
                ),
            }
        )
        out = serve.run("untag", "triage", "canary", "--expect", "d_canary000001", "--reason", "superseded run")
        assert out["deployment_id"] == "d_canary000001"
        delete = serve.sent[-1]
        assert delete.method == "DELETE"
        assert dict(delete.url.params) == {"expected_deployment_id": "d_canary000001", "reason": "superseded run"}
        assert delete.content == b""

    def test_a_moved_tag_names_where_it_points_now(self):
        serve = _Serve(
            {
                "GET /api/v1/programs/by-name/triage": _ok(NAMED),
                f"DELETE /api/v1/programs/{PROGRAM_ID}/tags/canary": httpx.Response(
                    409,
                    json={
                        "error": "tag canary points at d_rolledback01",
                        "error_code": "tag_moved",
                        "current_deployment_id": "d_rolledback01",
                    },
                ),
            }
        )
        with pytest.raises(CliError, match="points at d_rolledback01") as refused:
            serve.run("untag", "triage", "canary", "--expect", "d_old000000001")
        assert "`cmpnd programs tag-log triage`" in str(refused.value)


class TestProgramsTagLog:
    def test_pages_until_the_limit(self, mock_client):
        pages = [
            {"entries": [{"tag_name": "main"}], "next_cursor": "c1"},
            {"entries": [{"tag_name": "canary"}], "next_cursor": None},
        ]

        def get(path, params=None):
            if path.endswith("by-name/trend"):
                return {"program_id": "p_trend0000001", "trashed": False}
            return pages.pop(0)

        mock_client.get.side_effect = get
        args = _build_parser().parse_args(["programs", "tag-log", "trend", "--tag", "main"])
        out = args.func(mock_client, args)
        assert [e["tag_name"] for e in out["entries"]] == ["main", "canary"]
        assert mock_client.get.call_args.kwargs["params"]["cursor"] == "c1"
