"""Unit tests for deployments raw subcommands."""

from __future__ import annotations

import argparse
from unittest import mock

import httpx
import pytest

from cmpnd.cli.api_client import ApiClient, CliError
from cmpnd.cli.commands import deployments


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cmpnd")
    sub = parser.add_subparsers(dest="resource")
    deployments.register(sub)
    return parser


def _list_over_http(*flags: str) -> httpx.Request:
    """Run ``deployments list`` through a real client and return the request it sent."""
    sent: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        sent.append(request)
        return httpx.Response(200, json={"deployments": []})

    args = _build_parser().parse_args(["deployments", "list", *flags])
    real = httpx.Client
    with mock.patch("httpx.Client", lambda **kwargs: real(**kwargs, transport=httpx.MockTransport(handle))):
        deployments.handle_list(ApiClient(api_key="k", endpoint="http://serve.test"), args)
    assert len(sent) == 1
    return sent[0]


class TestList:
    def test_no_filters(self, mock_client):
        mock_client.get.return_value = {"deployments": [], "total": 0}
        args = argparse.Namespace(status=None, since=None, limit=50, offset=0)
        deployments.handle_list(mock_client, args)
        mock_client.get.assert_called_once_with("/api/v1/deployments", params={"per_page": "50"})

    def test_a_cursor_continues_after_the_page_before(self, capsys):
        # A model name in a cursor may hold characters a query string escapes.
        cursor = "model.asc~a+b/c&d~2026-12-14T16:46:00Z~d_1"
        request = _list_over_http("--limit", "10", "--cursor", cursor)
        assert (request.method, request.url.path) == ("GET", "/api/v1/deployments")
        assert dict(request.url.params) == {"per_page": "10", "cursor": cursor}
        assert capsys.readouterr().err == ""

    def test_an_offset_warns_and_still_reads_its_page(self, capsys):
        request = _list_over_http("--limit", "10", "--offset", "20")
        assert (request.method, request.url.path) == ("GET", "/api/v1/deployments")
        assert dict(request.url.params) == {"page": "3", "per_page": "10"}
        assert "'--offset' is deprecated; use '--cursor' instead." in capsys.readouterr().err

    def test_a_cursor_beside_an_offset_is_refused(self, mock_client):
        args = _build_parser().parse_args(["deployments", "list", "--cursor", "c", "--offset", "50"])
        with pytest.raises(CliError, match="--cursor"):
            deployments.handle_list(mock_client, args)
        mock_client.get.assert_not_called()

    def test_status_filter(self, mock_client):
        mock_client.get.return_value = {"deployments": []}
        args = argparse.Namespace(status="ready", since=None, limit=50, offset=0)
        deployments.handle_list(mock_client, args)
        params = mock_client.get.call_args[1]["params"]
        assert params["status"] == "ready"

    def test_since_filter(self, mock_client):
        mock_client.get.return_value = {"deployments": []}
        args = argparse.Namespace(status=None, since="2026-05-01T00:00:00Z", limit=50, offset=0)
        deployments.handle_list(mock_client, args)
        params = mock_client.get.call_args[1]["params"]
        assert params["since"] == "2026-05-01T00:00:00Z"

    @pytest.mark.parametrize(
        ("program", "sent"),
        [("trend-spotter", {"program_name": "trend-spotter"}), ("p_0123456789Ab", {"program_id": "p_0123456789Ab"})],
    )
    def test_program_lists_one_programs_versions(self, mock_client, program, sent):
        """A program's versions are its deployments, so --program lists every one, tagged or not."""
        mock_client.get.return_value = {"deployments": []}
        args = _build_parser().parse_args(["deployments", "list", "--program", program])
        deployments.handle_list(mock_client, args)
        params = mock_client.get.call_args[1]["params"]
        assert {k: params[k] for k in sent} == sent
        assert not ({"program_name", "program_id"} - set(sent)) & set(params)

    def test_program_refuses_an_address(self, capsys):
        with pytest.raises(SystemExit):
            _build_parser().parse_args(["deployments", "list", "--program", "trend:main"])
        assert "takes a program, not a version" in capsys.readouterr().err

    def test_deprecated_paging_still_works_and_warns(self, mock_client, capsys):
        parser = _build_parser()
        args = parser.parse_args(["deployments", "list", "--page", "2", "--per-page", "5"])
        mock_client.get.return_value = {"deployments": []}
        deployments.handle_list(mock_client, args)
        assert mock_client.get.call_args[1]["params"] == {"page": "2", "per_page": "5"}
        assert "deprecated" in capsys.readouterr().err

    def test_non_multiple_offset_errors(self, mock_client):
        parser = _build_parser()
        args = parser.parse_args(["deployments", "list", "--limit", "10", "--offset", "5"])
        with pytest.raises(CliError):
            deployments.handle_list(mock_client, args)


class TestArchive:
    def test_archive_posts_and_reports(self, mock_client, capsys):
        mock_client.post.return_value = {"deployment_id": "d_old000000001", "archived_at": "2026-11-24T20:00:00Z"}
        args = _build_parser().parse_args(["deployments", "archive", "d_old000000001"])
        out = args.func(mock_client, args)
        mock_client.post.assert_called_once_with("/api/v1/deployments/d_old000000001/archive")
        assert out["archived_at"] == "2026-11-24T20:00:00Z"
        assert "Archived d_old000000001" in capsys.readouterr().err

    def test_unarchive_posts_and_reports(self, mock_client, capsys):
        mock_client.post.return_value = {"deployment_id": "d_old000000001", "archived_at": None}
        args = _build_parser().parse_args(["deployments", "unarchive", "d_old000000001"])
        args.func(mock_client, args)
        mock_client.post.assert_called_once_with("/api/v1/deployments/d_old000000001/unarchive")
        assert "Unarchived d_old000000001" in capsys.readouterr().err

    def test_a_refusal_passes_serves_reason_through(self, mock_client):
        mock_client.post.side_effect = CliError(
            "d_old000000001 is tagged main. Move it with `cmpnd programs tag trend main <d_…>`.",
            status_code=409,
            error_code="deployment_tagged",
        )
        args = _build_parser().parse_args(["deployments", "archive", "d_old000000001"])
        with pytest.raises(CliError, match="is tagged main"):
            args.func(mock_client, args)

    def test_list_archived_sends_the_filter(self, mock_client):
        mock_client.get.return_value = {"deployments": [], "archived": True}
        args = _build_parser().parse_args(["deployments", "list", "--archived"])
        deployments.handle_list(mock_client, args)
        assert mock_client.get.call_args[1]["params"]["archived"] == "true"

    def test_list_sends_its_order(self, mock_client):
        mock_client.get.return_value = {"deployments": []}
        args = _build_parser().parse_args(["deployments", "list", "--order-by", "model", "--order", "desc"])
        deployments.handle_list(mock_client, args)
        params = mock_client.get.call_args[1]["params"]
        assert (params["order_by"], params["order_direction"]) == ("model", "desc")

    def test_list_sends_no_order_unless_asked(self, mock_client):
        mock_client.get.return_value = {"deployments": []}
        args = _build_parser().parse_args(["deployments", "list"])
        deployments.handle_list(mock_client, args)
        assert not {"order_by", "order_direction"} & set(mock_client.get.call_args[1]["params"])

    def test_list_archived_names_a_server_that_ignores_the_filter(self, mock_client):
        mock_client.get.return_value = {"deployments": [{"deployment_id": "d_live00000001"}]}
        args = _build_parser().parse_args(["deployments", "list", "--archived"])
        with pytest.raises(CliError, match="does not support archived deployments"):
            deployments.handle_list(mock_client, args)


class TestArchiveOnTheWire:
    """A real ApiClient over an httpx.MockTransport, so the test checks what goes on the wire."""

    def _run(self, handle, *argv: str) -> object:
        args = _build_parser().parse_args(["deployments", *argv])
        real = httpx.Client
        with mock.patch("httpx.Client", lambda **kwargs: real(**kwargs, transport=httpx.MockTransport(handle))):
            return args.func(ApiClient(api_key="k", endpoint="http://serve.test"), args)

    @pytest.mark.parametrize("verb", ["archive", "unarchive"])
    def test_each_verb_posts_with_no_body(self, verb):
        sent: list[httpx.Request] = []

        def handle(request: httpx.Request) -> httpx.Response:
            sent.append(request)
            return httpx.Response(200, json={"deployment_id": "d_old000000001", "archived_at": None})

        self._run(handle, verb, "d_old000000001")
        assert [(r.method, r.url.path) for r in sent] == [("POST", f"/api/v1/deployments/d_old000000001/{verb}")]
        assert sent[0].content == b""

    def test_a_tagged_refusal_reaches_the_user_with_its_commands(self):
        def handle(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                409,
                json={
                    "error": "d_old000000001 is tagged canary, and a tagged deployment cannot be archived. "
                    "Move or remove its tags first: `cmpnd programs untag triage canary`.",
                    "error_code": "deployment_tagged",
                    "tags": ["canary"],
                },
            )

        with pytest.raises(CliError, match="cmpnd programs untag triage canary"):
            self._run(handle, "archive", "d_old000000001")

    def test_list_archived_sends_the_filter_in_the_query(self):
        sent: list[httpx.Request] = []

        def handle(request: httpx.Request) -> httpx.Response:
            sent.append(request)
            return httpx.Response(200, json={"deployments": [], "archived": True})

        self._run(handle, "list", "--archived")
        assert sent[0].url.path == "/api/v1/deployments"
        assert sent[0].url.params["archived"] == "true"


LINEAGE = {
    "deployment_id": "d_continued0001",
    "lineage": [
        {
            "deployment_id": "d_continued0001",
            "created_at": "2026-11-25T12:00:00Z",
            "status": "ready",
            "litellm_model": "openai/gpt-4.1-mini",
            "made_by": "optimization",
            "parent_deployment_id": "d_candidate0001",
            "optimization_run_id": "op_second00001",
            "candidate_id": "ca_best0000001",
            "candidate_index": 3,
            "candidate_score": 0.875,
        },
        {
            "deployment_id": "d_candidate0001",
            "created_at": "2026-11-25T11:00:00Z",
            "status": "ready",
            "litellm_model": None,
            "made_by": "optimization",
            "parent_deployment_id": "d_upload000001",
            "optimization_run_id": "op_first000001",
            "candidate_id": "ca_seed0000001",
            "candidate_index": 0,
            "candidate_score": None,
        },
        {
            "deployment_id": "d_upload000001",
            "created_at": "2026-11-25T10:00:00Z",
            "status": "ready",
            "litellm_model": None,
            "made_by": "upload",
            "parent_deployment_id": None,
            "optimization_run_id": None,
            "candidate_id": None,
            "candidate_index": None,
            "candidate_score": None,
        },
    ],
}


class TestLineage:
    def test_prints_the_platforms_json_by_default(self, mock_client):
        mock_client.get.return_value = LINEAGE
        args = _build_parser().parse_args(["deployments", "lineage", "d_continued0001"])
        assert args.func(mock_client, args) == LINEAGE
        mock_client.get.assert_called_once_with("/api/v1/deployments/d_continued0001/lineage")

    def test_text_names_each_version_and_how_it_was_made(self, mock_client, capsys):
        mock_client.get.return_value = LINEAGE
        args = _build_parser().parse_args(["deployments", "lineage", "d_continued0001", "--text"])
        assert args.func(mock_client, args) is None
        assert capsys.readouterr().out.splitlines() == [
            "d_continued0001  this version  optimized by op_second00001 from candidate 3, val 0.875  2026-11-25 12:00",
            "d_candidate0001                optimized by op_first000001 from the seed  2026-11-25 11:00",
            "d_upload000001                 uploaded  2026-11-25 10:00",
        ]

    def test_text_names_no_run_for_a_version_made_before_its_run_was_known(self):
        step = dict(LINEAGE["lineage"][1], optimization_run_id=None, candidate_id=None, candidate_index=None)
        line = deployments.render_lineage({"lineage": [step, LINEAGE["lineage"][2]]}).splitlines()[0]
        assert "optimized  2026-11-25 11:00" in line and "None" not in line

    def test_text_says_when_a_deleted_parent_ends_the_lineage(self):
        answer = {"lineage": [dict(LINEAGE["lineage"][0], parent_deployment_id=None)]}
        assert "(the version it was made from was deleted)" in deployments.render_lineage(answer)


def _diff_answer(**overrides):
    """A diff route answer for two versions of one program that differ in nothing."""
    same = {"same": True, "a": None, "b": None}
    answer = {
        "a": "d_result000001",
        "b": "d_hand00000001",
        "same": True,
        "same_program": True,
        "components_known": True,
        "state_hash": {"same": True, "a": "sha256:" + "3f" * 32, "b": "sha256:" + "3f" * 32},
        "program_state": dict(same),
        "components": [
            {
                "name": "answer",
                "same": True,
                "a": {"instructions": "Answer the question.", "demos": []},
                "b": {"instructions": "Answer the question.", "demos": []},
            }
        ],
        "interface": dict(same),
        "tools": dict(same),
        "bindings": {
            "same": True,
            "a": [{"binding": "default-lm", "model": "openai/gpt-4.1-mini", "credential": "luna"}],
            "b": [{"binding": "default-lm", "model": "openai/gpt-4.1-mini", "credential": "luna"}],
        },
        "kernel": {"same": True, "a": {"line": "dspy-3.4"}, "b": {"line": "dspy-3.4"}},
        "source": {"same": True, "a": {"members": []}, "b": {"members": []}},
    }
    answer.update(overrides)
    return answer


class TestStateAndDiff:
    def test_show_state_adds_the_program_state(self, mock_client):
        mock_client.get.side_effect = [
            {"deployment_id": "d1", "program_state": {"outcome": "recorded"}},
            {"deployment_id": "d1", "outcome": "recorded", "state": {"answer": {"demos": []}}},
        ]
        args = _build_parser().parse_args(["deployments", "show", "d1", "--state"])
        answer = args.func(mock_client, args)
        assert answer["program_state"]["state"] == {"answer": {"demos": []}}
        assert mock_client.get.call_args_list[1] == mock.call("/api/v1/deployments/d1/state")

    def test_diff_prints_the_routes_json_by_default(self, mock_client):
        mock_client.get.return_value = _diff_answer()
        args = _build_parser().parse_args(["deployments", "diff", "d_a", "d_b"])
        assert args.func(mock_client, args) == _diff_answer()
        mock_client.get.assert_called_once_with("/api/v1/deployments/d_a/diff", params={"other": "d_b"})

    def test_identical_versions_say_so_in_one_line(self):
        assert deployments.render_diff(_diff_answer()) == (
            "d_result000001 and d_hand00000001 are the same: state sha256:3f3f3f3f3f3f, "
            "model openai/gpt-4.1-mini, kernel line dspy-3.4."
        )

    def test_a_settings_change_names_the_same_program_first(self):
        bindings = {
            "same": False,
            "a": [{"binding": "default-lm", "model": "openai/gpt-4.1-mini"}],
            "b": [{"binding": "default-lm", "model": "openai/gpt-4.1"}],
        }
        lines = deployments.render_diff(_diff_answer(same=False, bindings=bindings)).splitlines()
        assert lines == [
            "d_result000001 and d_hand00000001 run the same program (state sha256:3f3f3f3f3f3f).",
            "Model: openai/gpt-4.1-mini → openai/gpt-4.1",
        ]

    def test_a_protocol_change_is_shown(self):
        bindings = {
            "same": False,
            "a": [{"binding": "default-lm", "model": "openai/gpt-4.1", "protocol": "chat_completions"}],
            "b": [{"binding": "default-lm", "model": "openai/gpt-4.1", "protocol": "system_one"}],
        }
        lines = deployments.render_diff(_diff_answer(same=False, bindings=bindings)).splitlines()
        assert lines[1] == ("Model: openai/gpt-4.1, protocol chat_completions → openai/gpt-4.1, protocol system_one")

    def test_a_changed_instruction_prints_a_unified_diff_and_demos_print_in_full(self):
        component = {
            "name": "answer",
            "same": False,
            "a": {"instructions": "Answer the question.", "demos": [{"topic": "biology"}]},
            "b": {"instructions": "Answer with the word `correct`.", "demos": [{"topic": "botany"}]},
        }
        text = deployments.render_diff(
            _diff_answer(
                same=False,
                same_program=False,
                state_hash={"same": False, "a": "sha256:" + "aa" * 32, "b": "sha256:" + "bb" * 32},
                components=[component],
            )
        )
        assert "run different programs (state sha256:aaaaaaaaaaaa → sha256:bbbbbbbbbbbb)" in text
        assert "-Answer the question." in text and "+Answer with the word `correct`." in text
        assert '  - {"topic": "biology"}' in text and '  + {"topic": "botany"}' in text

    def test_a_reordering_of_demos_shows_which_moved(self):
        first, second = {"q": "one"}, {"q": "two"}
        component = {
            "name": "answer",
            "same": False,
            "a": {"instructions": "x", "demos": [first, second]},
            "b": {"instructions": "x", "demos": [second, first]},
        }
        text = deployments.render_diff(_diff_answer(same=False, same_program=False, components=[component]))
        assert "demos: 2 → 2" in text
        assert any(line.startswith("  - ") for line in text.splitlines())
        assert any(line.startswith("  + ") for line in text.splitlines())

    def test_a_changed_duplicate_demo_shows(self):
        demo = {"q": "one"}
        component = {
            "name": "answer",
            "same": False,
            "a": {"instructions": "x", "demos": [demo, demo]},
            "b": {"instructions": "x", "demos": [demo]},
        }
        text = deployments.render_diff(_diff_answer(same=False, same_program=False, components=[component]))
        assert '  - {"q": "one"}' in text

    def test_a_version_without_a_state_says_why_components_are_unknown(self):
        text = deployments.render_diff(
            _diff_answer(
                same=False,
                same_program=False,
                components_known=False,
                components=[],
                program_state={"same": False, "a": {"outcome": "recorded"}, "b": {"outcome": "pending"}},
            )
        )
        assert "d_hand00000001 is pending" in text

    def test_source_members_name_what_changed(self):
        source = {
            "same": False,
            "a": {"members": [{"path": "program.py", "sha256": "1"}, {"path": "util.py", "sha256": "2"}]},
            "b": {"members": [{"path": "program.py", "sha256": "9"}]},
        }
        text = deployments.render_diff(_diff_answer(same=False, source=source))
        assert "Source program.py: changed" in text and "Source util.py: only in d_result000001" in text


class TestGet:
    def test_calls_show(self, mock_client):
        mock_client.get.return_value = {"deployment_id": "d1", "status": "ready"}
        deployments.handle_show(mock_client, argparse.Namespace(id="d1"))
        mock_client.get.assert_called_once_with("/api/v1/deployments/d1")


class TestRun:
    def test_parser_wires_async_run_and_resumable_commands(self):
        parser = _build_parser()
        run = parser.parse_args(["deployments", "run", "d1", "{}", "--async"])
        assert run.func is deployments.handle_run and run.asynchronous is True
        for command, handler in (
            ("list", deployments.handle_runs_list),
            ("show", deployments.handle_runs_show),
            ("result", deployments.handle_runs_result),
            ("wait", deployments.handle_runs_wait),
        ):
            argv = ["deployments", "runs", command]
            if command != "list":
                argv.append("dr_RUNIDENTITY1")
            assert parser.parse_args(argv).func is handler

    def test_invalid_json_raises(self, mock_client):
        import pytest

        from cmpnd.cli.api_client import CliError

        with pytest.raises(CliError):
            deployments.handle_run(mock_client, argparse.Namespace(id="d1", body="not json"))


_SPEC_YAML = "openapi: 3.0.0\npaths:\n  /api/v1/deployments/d1/execute: {}\n"


def _response(status: int, text: str, content_type: str = "application/yaml") -> httpx.Response:
    return httpx.Response(status, text=text, headers={"Content-Type": content_type})


def _transport(response: httpx.Response) -> mock._patch[mock.MagicMock]:
    """Patch the client's own httpx.Client so the whole request path runs.

    Mocking below `ApiClient` rather than replacing it keeps its status ladder
    in the test — the point of routing a non-JSON route through `get_text` is
    that a 401 or a 404 reads the same there as everywhere else, and a mock of
    `get_text` itself would assert nothing about that.
    """
    made = mock.MagicMock()
    made.__enter__.return_value.get.return_value = response
    return mock.patch("cmpnd._http.httpx.Client", return_value=made)


class TestOpenAPI:
    """The spec route answers YAML, so this command hands the body to stdout
    undecoded — the two properties the tests below pin."""

    def test_writes_the_document_verbatim(self, capsys):
        client = ApiClient("k", "https://example.test")
        with _transport(_response(200, _SPEC_YAML)) as made:
            result = deployments.handle_openapi(client, argparse.Namespace(id="d1"))
        got = made.return_value.__enter__.return_value.get
        assert got.call_args[0][0] == "https://example.test/api/v1/deployments/d1/openapi"
        assert made.call_args[1]["headers"]["X-API-Key"] == "k"
        # Returning None keeps the framework from JSON-encoding the document
        # into a quoted string; the body reaches stdout unchanged so
        # `... > openapi.yaml` writes a file a spec reader can open.
        assert result is None
        assert capsys.readouterr().out == _SPEC_YAML

    def test_missing_spec_raises_rather_than_printing(self, capsys):
        client = ApiClient("k", "https://example.test")
        with _transport(_response(404, "not found")):
            with pytest.raises(CliError):
                deployments.handle_openapi(client, argparse.Namespace(id="d1"))
        assert capsys.readouterr().out == ""

    def test_server_refusal_carries_its_reason(self):
        client = ApiClient("k", "https://example.test")
        body = '{"error":"deployment declares no model"}'
        with _transport(_response(409, body, "application/json")):
            with pytest.raises(CliError, match="declares no model"):
                deployments.handle_openapi(client, argparse.Namespace(id="d1"))

    def test_parser_wires_the_handler(self):
        parser = _build_parser()
        assert parser.parse_args(["deployments", "openapi", "d1"]).func is deployments.handle_openapi
