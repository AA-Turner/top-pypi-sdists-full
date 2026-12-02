"""Program addresses: parsing, and resolving one against serve's tag routes.

The resolution tests drive the real ``ApiClient`` and run client over an
``httpx.MockTransport`` that answers as serve does, so the requests asserted on are
the ones that go on the wire.
"""

from __future__ import annotations

import json
from typing import Any
from unittest import mock

import httpx
import pytest

from cmpnd import _http, configuration, deployment_runs, versions
from cmpnd.versions import ProgramAddress

ENDPOINT = "http://serve.test"


class TestParse:
    @pytest.mark.parametrize(
        ("text", "want"),
        [
            ("trend", ProgramAddress("trend")),
            ("trend:canary", ProgramAddress("trend", tag="canary")),
            ("trend@d_0123456789Ab", ProgramAddress("trend", version="d_0123456789Ab")),
            ("my.prog-2:v1.2", ProgramAddress("my.prog-2", tag="v1.2")),
        ],
    )
    def test_parses_each_form_and_prints_it_back(self, text: str, want: ProgramAddress) -> None:
        assert ProgramAddress.parse(text) == want
        assert str(want) == text

    @pytest.mark.parametrize(
        "text",
        [
            "trend:canary@d_0123456789Ab",  # the first separator wins, so the tag holds '@'
            "trend@canary",  # '@' takes only a d_ id
            "trend@d_",
            "trend:",
            "trend:a:b",
            ":canary",
            "@d_0123456789Ab",
            "p_0123456789Ab:main",  # a p_ id is not a name
            "trend:-bad",
        ],
    )
    def test_refuses_anything_else(self, text: str) -> None:
        with pytest.raises(ValueError):
            ProgramAddress.parse(text)

    @pytest.mark.parametrize("text", ["d_0123456789Ab", "d_0123", "0f2c", "6f1c2a3e-9b7d-4c1e-8a2b-1234567890ab"])
    def test_a_deployment_id_or_prefix_is_no_address(self, text: str) -> None:
        assert versions.parse_target(text) == text

    def test_any_other_target_is_an_address(self) -> None:
        assert versions.parse_target("trend:canary") == ProgramAddress("trend", tag="canary")
        assert versions.parse_target("trend") == ProgramAddress("trend")

    @pytest.mark.parametrize("text", ["trend:canary", "trend@d_0123456789Ab"])
    def test_a_program_slot_refuses_a_version_and_names_the_version_commands(self, text: str) -> None:
        with pytest.raises(ValueError, match="cmpnd deployments list --program trend"):
            versions.refuse_version_in_program_slot(text)
        assert versions.refuse_version_in_program_slot("trend") == "trend"


class FakeServe:
    """Answers the program, tag and deployment routes as serve does."""

    def __init__(self, tags: Any = None) -> None:
        self.tags = (
            tags
            if tags is not None
            else [
                {"name": "main", "deployment_id": "d_main00000001", "is_default": True},
                {"name": "canary", "deployment_id": "d_canary000001", "is_default": False},
            ]
        )
        self.sent: list[httpx.Request] = []

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.sent.append(request)
        path = request.url.path
        if path == "/api/v1/programs/by-name/trend":
            return httpx.Response(200, json={"program_id": "p_trend0000001", "name": "trend"})
        if path == "/api/v1/programs/p_trend0000001/tags":
            if isinstance(self.tags, int):
                return httpx.Response(self.tags, json={"error": "not found"})
            return httpx.Response(200, json={"program_id": "p_trend0000001", "tags": self.tags})
        if path == "/api/v1/deployments/d_main00000001":
            return httpx.Response(200, json={"deployment_id": "d_main00000001", "program_id": "p_trend0000001"})
        if path == "/api/v1/deployments/d_other0000001":
            return httpx.Response(200, json={"deployment_id": "d_other0000001", "program_id": "p_other0000001"})
        if path.endswith("/runs"):
            return self.run_answer
        return httpx.Response(404, json={"error": "not found"})

    run_answer = httpx.Response(
        404,
        json={
            "error": "The program has no tag nightly, and a run never falls back to the default.",
            "error_code": "unknown_tag",
            "remedy": {
                "steps": [
                    {"kind": "command", "command": "cmpnd programs tags trend"},
                    {"kind": "command", "command": "cmpnd programs tag trend nightly <d_…> --create"},
                ],
            },
        },
    )

    def __enter__(self) -> FakeServe:
        real = httpx.Client
        self._patch = mock.patch("httpx.Client", lambda **kw: real(**kw, transport=httpx.MockTransport(self.handle)))
        self._patch.start()
        return self

    def __exit__(self, *_: object) -> None:
        self._patch.stop()

    def paths(self) -> list[str]:
        return [f"{r.method} {r.url.path}" for r in self.sent]


def _client() -> _http.ApiClient:
    return _http.ApiClient("key", ENDPOINT)


class TestResolve:
    def test_a_tag_runs_through_the_by_name_route_with_no_read(self) -> None:
        with FakeServe() as serve:
            path = versions.run_path(_client(), ProgramAddress("trend", tag="canary"))
        assert path == "/api/v1/programs/by-name/trend/tags/canary/runs"
        assert serve.paths() == []

    def test_a_bare_name_runs_through_serves_default_with_no_read(self) -> None:
        """Serve resolves the default tag, so a key that may only execute runs a bare name."""
        with FakeServe() as serve:
            path = versions.run_path(_client(), ProgramAddress("trend"))
        assert path == "/api/v1/programs/by-name/trend/runs"
        assert serve.paths() == []

    def test_an_exact_version_must_belong_to_the_program(self) -> None:
        with FakeServe():
            path = versions.run_path(_client(), ProgramAddress("trend", version="d_main00000001"))
            assert path == "/api/v1/deployments/d_main00000001/runs"
            with pytest.raises(_http.ApiError, match="not a version of trend"):
                versions.run_path(_client(), ProgramAddress("trend", version="d_other0000001"))

    def test_download_and_optimize_read_the_version_a_tag_names_now(self) -> None:
        with FakeServe():
            assert versions.resolve_version(_client(), ProgramAddress("trend")) == "d_main00000001"
            assert versions.resolve_version(_client(), ProgramAddress("trend", tag="Canary")) == "d_canary000001"
            with pytest.raises(_http.ApiError, match="has no tag nightly"):
                versions.resolve_version(_client(), ProgramAddress("trend", tag="nightly"))

    def test_a_program_with_no_default_names_the_command_that_sets_one(self) -> None:
        with FakeServe(tags=[]), pytest.raises(_http.ApiError) as caught:
            versions.resolve_version(_client(), ProgramAddress("trend"))
        error = caught.value
        assert error.error_code == "no_default_tag"
        assert error.remedy is not None and "docs_url" not in error.remedy.as_json()
        assert [str(step) for step in error.remedy.steps] == ["cmpnd programs tag trend main <d_…> --create"]
        assert str(error.remedy.steps[0]) in str(error)

    def test_an_unknown_tag_carries_the_remedy_serve_would_send(self) -> None:
        with FakeServe(), pytest.raises(_http.ApiError) as caught:
            versions.resolve_version(_client(), ProgramAddress("trend", tag="nightly"))
        assert caught.value.error_code == "unknown_tag"
        assert caught.value.remedy is not None
        assert [str(step) for step in caught.value.remedy.steps] == [
            "cmpnd programs tags trend",
            "cmpnd programs tag trend nightly <d_…> --create",
        ]

    @pytest.mark.parametrize("status", [404, 405])
    def test_a_server_without_tag_routes_says_so(self, status: int) -> None:
        with (
            FakeServe(tags=status),
            pytest.raises(versions.VersionsUnsupported, match="does not support program versions"),
        ):
            versions.resolve_version(_client(), ProgramAddress("trend"))

    def test_a_lookup_spends_the_runs_deadline(self) -> None:
        """An address read before submission times out with the run, not after the client's own timeout."""
        assert deployment_runs.lookup_timeout(None) is None
        remaining = deployment_runs.lookup_timeout(deployment_runs._deadline(2.0))
        assert remaining is not None and 0 < remaining <= 2.0
        with pytest.raises(TimeoutError, match="no run was submitted"):
            deployment_runs.lookup_timeout(deployment_runs._now() - 1)


class TestRunByAddress:
    def _submit(self, serve: FakeServe, target: Any) -> Exception:
        config = configuration.Config(api_key="key", endpoint=ENDPOINT)
        with pytest.raises(httpx.HTTPStatusError) as caught:
            deployment_runs.submit_deployment_run(target, {"q": "hi"}, config=config)
        return caught.value

    def test_the_run_goes_to_the_tag_route_and_states_serves_refusal(self) -> None:
        with FakeServe() as serve:
            error = self._submit(serve, ProgramAddress("trend", tag="nightly"))
        assert serve.paths() == ["POST /api/v1/programs/by-name/trend/tags/nightly/runs"]
        assert "trend:nightly was refused" in str(error) and "no tag nightly" in str(error)
        assert isinstance(error, deployment_runs.RunRefused) and error.error_code == "unknown_tag"
        assert error.remedy is not None
        assert error.remedy.as_json() == serve.run_answer.json()["remedy"]
        assert json.loads(serve.sent[0].content)["inputs"] == {"q": "hi"}

    @pytest.mark.parametrize("answer", [httpx.Response(405), httpx.Response(404, json={"error": "not found"})])
    def test_an_older_server_is_named_rather_than_a_missing_tag(self, answer: httpx.Response) -> None:
        with FakeServe() as serve:
            serve.run_answer = answer
            error = self._submit(serve, ProgramAddress("trend", tag="main"))
        assert "does not support program versions" in str(error)

    def test_a_bare_name_refusal_keeps_its_code_and_remedy(self) -> None:
        no_default = httpx.Response(
            409,
            json={
                "error": "Program trend has no default tag, so its bare name names no version.",
                "error_code": "no_default_tag",
                "remedy": {
                    "steps": [{"kind": "command", "command": "cmpnd programs tag trend main <d_…> --create"}],
                },
            },
        )
        with FakeServe() as serve:
            serve.run_answer = no_default
            error = self._submit(serve, ProgramAddress("trend"))
        assert serve.paths() == ["POST /api/v1/programs/by-name/trend/runs"]
        assert isinstance(error, deployment_runs.RunRefused) and error.error_code == "no_default_tag"
        assert error.remedy is not None and str(error.remedy.steps[0]).startswith("cmpnd programs tag trend main")
        assert "not ready" not in str(error)

    def test_a_missing_program_on_a_current_server_says_so(self) -> None:
        """A current serve codes its 404 for a name no program has, so it never reads as an old server."""
        with FakeServe() as serve:
            serve.run_answer = httpx.Response(
                404, json={"error": "no program in this organization has this name", "error_code": "program_not_found"}
            )
            error = self._submit(serve, ProgramAddress("trend"))
        assert "no program in this organization has this name" in str(error)
        assert "does not support program versions" not in str(error)

    def test_a_bare_name_on_an_older_server_says_versions_are_unsupported(self) -> None:
        with FakeServe() as serve:
            serve.run_answer = httpx.Response(404, json={"error": "not found"})
            error = self._submit(serve, ProgramAddress("trend"))
        assert "does not support program versions" in str(error)

    def test_a_deployment_id_keeps_its_own_route(self) -> None:
        with FakeServe() as serve:
            serve.run_answer = httpx.Response(404, json={"error": "deployment not found"})
            self._submit(serve, "d_main00000001")
        assert serve.paths() == ["POST /api/v1/deployments/d_main00000001/runs"]


UNNAMED = {
    "error": "Program p_0123456789Ab has no name a user gave.",
    "error_code": "program_unnamed",
    "remedy": {
        "steps": [
            {"kind": "command", "command": "cmpnd programs rename p_0123456789Ab <name>"},
            {"kind": "code", "language": "python", "snippet": '@cmpnd.program("<name>")'},
        ],
    },
}


class TestRemedy:
    def test_an_api_error_reads_the_remedy_serve_sent(self) -> None:
        def answer(request: httpx.Request) -> httpx.Response:
            return httpx.Response(409, json=UNNAMED)

        real = httpx.Client
        with (
            mock.patch("httpx.Client", lambda **kw: real(**kw, transport=httpx.MockTransport(answer))),
            pytest.raises(_http.ApiError) as caught,
        ):
            _client().post("/api/v1/programs/p_0123456789Ab/tags/main", json={"deployment_id": "d_0123456789Ab"})
        error = caught.value
        assert error.error_code == "program_unnamed"
        assert error.remedy is not None
        assert error.remedy.steps[1] == _http.RemedyStep(
            kind="code", language="python", snippet='@cmpnd.program("<name>")'
        )
        assert error.remedy.as_json() == UNNAMED["remedy"]

    def test_a_body_without_a_remedy_has_none(self) -> None:
        assert _http.Remedy.from_body({"error": "nope"}) is None
        assert _http.Remedy.from_body("not json") is None

    def test_an_optimize_refusal_carries_its_code_and_remedy(self) -> None:
        from cmpnd.optimization import OptimizeError

        request = httpx.Request("POST", ENDPOINT + "/api/v1/optimizations/initiate")
        error = OptimizeError.refused("initiate gepa step", httpx.Response(409, json=UNNAMED, request=request))
        assert error.status_code == 409 and error.error_code == "program_unnamed"
        assert error.remedy is not None and error.remedy.as_json() == UNNAMED["remedy"]
        assert "has no name a user gave" in str(error)


class TestCliPrintsTheRemedy:
    def _error(self) -> _http.ApiError:
        return _http.ApiError(UNNAMED["error"], status_code=409, error_code="program_unnamed", detail=UNNAMED)

    def test_the_steps_print_as_commands_to_copy(self, capsys: pytest.CaptureFixture[str]) -> None:
        from cmpnd.cli import report_refusal

        report_refusal(self._error(), as_json=False)
        out, err = capsys.readouterr()
        assert out == ""
        assert err.splitlines() == [
            f"Error: {UNNAMED['error']}",
            "To fix it:",
            "  cmpnd programs rename p_0123456789Ab <name>",
            '  @cmpnd.program("<name>")',
        ]

    def test_json_emits_the_remedy_as_serve_sent_it(self, capsys: pytest.CaptureFixture[str]) -> None:
        from cmpnd.cli import report_refusal

        report_refusal(self._error(), as_json=True)
        out, err = capsys.readouterr()
        assert json.loads(out) == UNNAMED
        assert "Error:" in err

    def test_a_run_refusal_keeps_its_remedy_through_the_cli(self) -> None:
        from cmpnd.cli.commands import deployments

        request = httpx.Request("POST", ENDPOINT + "/api/v1/programs/by-name/trend/tags/main/runs")
        refused = deployment_runs.RunRefused("refused", request=request, response=httpx.Response(409, json=UNNAMED))
        error = deployments._http_refusal(refused)
        assert error.error_code == "program_unnamed" and error.remedy == refused.remedy


def test_the_guide_has_a_section_for_each_refusal_code() -> None:
    """The guide explains each refusal code that carries a remedy under a heading of its own."""
    from pathlib import Path

    guide = (Path(__file__).parent.parent / "docs" / "versions.md").read_text()
    headings = {line.lstrip("#").strip() for line in guide.splitlines() if line.startswith("#")}
    for code in ("program_unnamed", "no_default_tag", "unknown_tag", "version_not_runnable"):
        assert code in headings, f"docs/versions.md has no heading {code}"


def test_a_refused_run_under_json_prints_one_document(capsys: pytest.CaptureFixture[str]) -> None:
    """`cmpnd run --json` prints its error once, with the code and remedy, and the
    top-level handler adds no second object."""
    import argparse

    from cmpnd.cli import report_refusal
    from cmpnd.cli.commands import top

    error = _http.ApiError(UNNAMED["error"], status_code=409, error_code="program_unnamed", detail=UNNAMED)
    with (
        mock.patch.object(top.deployment_commands, "submit_cli_run", autospec=True, side_effect=error),
        pytest.raises(_http.ApiError) as caught,
    ):
        top.cmd_run(_client(), argparse.Namespace(id="trend:main", body="{}", json=True))
    report_refusal(caught.value, as_json=True)
    out = capsys.readouterr().out
    assert json.loads(out) == {
        "deployment_run_id": None,
        "error": caught.value.args[0].split("\n")[0],
        "error_code": "program_unnamed",
        "remedy": UNNAMED["remedy"],
    }
