"""Deploy, optimize and ``programs create`` take a program by name.

A deploy or an optimize that names its program asks serve for the name's program id
with ``PUT /api/v1/programs/by-name/{name}``, and sends the id on the create body. A
serve with no program names, such as self-host release 2026-001, answers 405, and the
deployment goes without an id. ``cmpnd programs create <name>`` makes a program under
a name and refuses a name that already has one. ``cmpnd.Client.deploy_program()`` takes
a ``cmpnd.Program`` and deploys its module under its name and on its LM.

Each test drives a real ``httpx.Client`` over a capturing ``MockTransport``, so the
assertions read what the wire carried.
"""

from __future__ import annotations

import argparse
import dataclasses
import logging
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any
from unittest import mock

import dspy
import httpx
import pytest

import cmpnd
from cmpnd import _http, authored, cli, configuration, deployment, execution, optimization, packaging, programs
from cmpnd.cli import api_client
from cmpnd.cli.commands import programs as programs_cli
from cmpnd.cli.commands import top

BY_NAME = "/api/v1/programs/by-name/"
ENDPOINT = "http://serve.test"
NAMED = "p_NamedProg012"
DECLARED = "p_0123456789Ab"
CONFIGURED = "p_ZYXWVUTSRQ98"


class Server:
    """Answers the by-name route from a map of names to ids, or with one fixed status."""

    def __init__(self, ids: dict[str, str] | None = None, status: int | None = None, created: bool = True) -> None:
        self.ids = dict(ids or {})
        self.status = status
        self.created = created
        self.requests: list[httpx.Request] = []

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        path = request.url.path
        if path.startswith(BY_NAME):
            if self.status is not None:
                return httpx.Response(self.status, json={"error": "method not allowed"})
            name = path[len(BY_NAME) :]
            program_id = self.ids.setdefault(name, NAMED)
            return httpx.Response(
                201 if self.created else 200, json={"program_id": program_id, "name": name, "created": self.created}
            )
        if path == "/api/v1/programs" and request.method == "POST":
            return httpx.Response(201, json={"id": DECLARED, "display_name": "triage"})
        return httpx.Response(400, json={"error": "stop here"})

    def resolves(self) -> list[httpx.Request]:
        return [r for r in self.requests if r.url.path.startswith(BY_NAME)]


@contextmanager
def _over_the_wire(server: Server) -> Iterator[Server]:
    real = httpx.Client
    with mock.patch("httpx.Client", lambda **kwargs: real(**kwargs, transport=httpx.MockTransport(server.handler))):
        yield server


@pytest.fixture(autouse=True)
def _clean_configuration(monkeypatch):
    configuration._config = None
    monkeypatch.delenv("CMPND_PROGRAM_ID", raising=False)
    monkeypatch.delenv("CMPND_API_KEY", raising=False)
    monkeypatch.delenv("CMPND_ENDPOINT", raising=False)
    dspy.settings.configure(lm=None)
    yield
    configuration._config = None
    dspy.settings.configure(lm=None)


def _configure(program_id: str | None = None) -> None:
    """Configure with a program id, standing in for the one a worker passes through ``CMPND_PROGRAM_ID``."""
    configuration._configure("ct_test", ENDPOINT, None, program_id)


def _create_body(call) -> dict[str, Any]:
    """The deployment create body a deploy call builds, captured before it is sent."""
    with mock.patch.object(deployment, "_deploy_prepared", autospec=True) as prepared:
        call()
    return prepared.call_args.args[1]


def _parse(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="cmpnd")
    subparsers = parser.add_subparsers(dest="resource")
    top.register(subparsers)
    programs_cli.register(subparsers)
    return cli.parse(parser, argv)


def _client() -> cmpnd.Client:
    return cmpnd.Client(api_key="ct_test", endpoint=ENDPOINT)


def _cli_client() -> api_client.ApiClient:
    return api_client.ApiClient("ct_test", ENDPOINT)


def _staged() -> authored.PreparedSource:
    return authored.PreparedSource(bundle=b"zip", facts=authored.ProgramFacts.minimal(), dependency_versions={})


def _deployed(deployment_id: str = "d_0123456789ab") -> execution.DeployedProgram:
    return execution.DeployedProgram(deployment_id, endpoint=ENDPOINT)


class CapitalQA(dspy.Module):
    def __init__(self):
        super().__init__()
        self.answer = dspy.Predict("question -> answer")

    def forward(self, question):
        return self.answer(question=question)


# ---------------------------------------------------------------------------
# Resolving a name
# ---------------------------------------------------------------------------


class TestResolve:
    def test_puts_the_name_and_returns_the_answer(self):
        with _over_the_wire(Server()) as server:
            row = programs.send_resolve(_http.ApiClient("ct_test", ENDPOINT), "capital-qa")
        assert row == {"program_id": NAMED, "name": "capital-qa", "created": True}
        (request,) = server.requests
        assert request.method == "PUT"
        assert request.url.path == BY_NAME + "capital-qa"
        assert request.headers["X-API-Key"] == "ct_test"

    @pytest.mark.parametrize("status", [404, 405])
    def test_a_serve_without_program_names_answers_none(self, status):
        with _over_the_wire(Server(status=status)):
            assert programs.send_resolve(_http.ApiClient("ct_test", ENDPOINT), "capital-qa") is None

    def test_another_refusal_is_raised(self):
        with _over_the_wire(Server(status=409)), pytest.raises(cmpnd.ApiError) as refused:
            programs.send_resolve(_http.ApiClient("ct_test", ENDPOINT), "capital-qa")
        assert refused.value.status_code == 409

    def test_an_invalid_name_is_refused_before_the_wire(self):
        with _over_the_wire(Server()) as server, pytest.raises(ValueError, match="program name"):
            programs.send_resolve(_http.ApiClient("ct_test", ENDPOINT), "p_0123456789Ab")
        assert server.requests == []


# ---------------------------------------------------------------------------
# cmpnd programs create <name>
# ---------------------------------------------------------------------------


class TestProgramsCreate:
    def test_a_new_name_prints_its_id(self, capsys):
        args = _parse(["programs", "create", "triage"])
        with _over_the_wire(Server()) as server:
            assert args.func(_cli_client(), args) is None
        out, err = capsys.readouterr()
        assert out == f"{NAMED}\n"
        assert "triage" in err
        assert [r.url.path for r in server.requests] == [BY_NAME + "triage"]

    def test_a_taken_name_is_refused(self):
        args = _parse(["programs", "create", "triage"])
        with _over_the_wire(Server(created=False)), pytest.raises(api_client.CliError) as refused:
            args.func(_cli_client(), args)
        assert "'triage'" in str(refused.value)
        assert "already" in str(refused.value)
        assert "`cmpnd deploy SOURCE triage`" in str(refused.value)

    def test_a_serve_without_program_names_is_refused(self):
        args = _parse(["programs", "create", "triage"])
        with (
            _over_the_wire(Server(status=405)),
            pytest.raises(api_client.CliError, match="no program names") as refused,
        ):
            args.func(_cli_client(), args)
        assert "`cmpnd deploy SOURCE PROGRAM_NAME`" in str(refused.value)

    def test_the_refusals_show_the_shell_form_in_the_shell(self, monkeypatch):
        monkeypatch.setattr(top, "_SHELL_MODE", True)
        args = _parse(["programs", "create", "triage"])
        with _over_the_wire(Server(created=False)), pytest.raises(api_client.CliError) as refused:
            args.func(_cli_client(), args)
        assert '`deploy("SOURCE", program="triage")`' in str(refused.value)

    def test_an_invalid_name_is_refused_before_the_wire(self):
        args = _parse(["programs", "create", "has space"])
        with _over_the_wire(Server()) as server, pytest.raises(api_client.CliError, match="program name"):
            args.func(_cli_client(), args)
        assert server.requests == []

    def test_json_returns_the_answer(self, capsys):
        args = _parse(["programs", "create", "triage", "--json"])
        with _over_the_wire(Server()):
            row = args.func(_cli_client(), args)
        assert row == {"program_id": NAMED, "name": "triage", "created": True}
        assert capsys.readouterr().out == ""


# ---------------------------------------------------------------------------
# Deploying an authored bundle under a name
# ---------------------------------------------------------------------------


class TestDeployBundleByName:
    def test_the_resolved_id_rides_the_create_body(self):
        _configure()
        with _over_the_wire(Server()) as server:
            body = _create_body(
                lambda: deployment.deploy_bundle(
                    b"zip",
                    authored.ProgramFacts.minimal(),
                    program_name="capital-qa",
                    config=configuration.require_config(),
                )
            )
        assert body["program_id"] == NAMED
        assert [r.url.path for r in server.resolves()] == [BY_NAME + "capital-qa"]

    def test_a_serve_without_program_names_deploys_without_an_id(self, caplog):
        _configure()
        with _over_the_wire(Server(status=405)), caplog.at_level(logging.WARNING, logger="cmpnd"):
            body = _create_body(
                lambda: deployment.deploy_bundle(
                    b"zip",
                    authored.ProgramFacts.minimal(),
                    program_name="capital-qa",
                    config=configuration.require_config(),
                )
            )
        assert "program_id" not in body
        assert "'capital-qa'" in caplog.text
        assert "no program names" in caplog.text

    def test_the_name_wins_over_the_configured_id_and_says_so(self, caplog):
        _configure(CONFIGURED)
        with _over_the_wire(Server()), caplog.at_level(logging.WARNING, logger="cmpnd"):
            body = _create_body(
                lambda: deployment.deploy_bundle(
                    b"zip",
                    authored.ProgramFacts.minimal(),
                    program_name="capital-qa",
                    config=configuration.require_config(),
                )
            )
        assert body["program_id"] == NAMED
        assert CONFIGURED in caplog.text

    def test_the_name_wins_over_the_configured_id_on_a_serve_without_names(self):
        _configure(CONFIGURED)
        with _over_the_wire(Server(status=405)):
            body = _create_body(
                lambda: deployment.deploy_bundle(
                    b"zip",
                    authored.ProgramFacts.minimal(),
                    program_name="capital-qa",
                    config=configuration.require_config(),
                )
            )
        assert "program_id" not in body

    def test_an_invalid_name_is_refused_before_the_wire(self):
        _configure()
        with _over_the_wire(Server()) as server, pytest.raises(ValueError, match="program name"):
            deployment.deploy_bundle(
                b"zip", authored.ProgramFacts.minimal(), program_name="has space", config=configuration.require_config()
            )
        assert server.requests == []


# ---------------------------------------------------------------------------
# cmpnd.Client.deploy_program() takes a cmpnd.Program
# ---------------------------------------------------------------------------


class Holder(dspy.Module):
    def __init__(self, held):
        super().__init__()
        self.held = held

    def forward(self, question):
        return self.held(question=question)


class TestDeployAProgram:
    """``cmpnd.Client.deploy_program`` deploys a ``cmpnd.Program`` on the client's account."""

    def test_only_outer_routes_travel_with_the_bundle(self):
        import io
        import json
        import zipfile

        inputs = ["question"]
        routes = [cmpnd.preview.Route.post("/ask", inputs=inputs, output="answer")]

        @cmpnd.program("inner", routes=routes)
        class Inner(dspy.Module):
            def forward(self, question):
                return dspy.Prediction(answer=question)

        inputs.clear()
        routes.clear()
        lm = dspy.LM("openai/gpt-5-mini")
        inner = Inner(lm=lm)
        assert inner.routes[0].inputs == ("question",)
        outer = cmpnd.Program(
            "outer",
            module=inner,
            lm=lm,
            routes=[
                cmpnd.preview.Route.get("/", output=cmpnd.preview.latest("page")),
                cmpnd.preview.Route.get("/pages", output=cmpnd.preview.history("page", limit=20)),
            ],
        )
        with _over_the_wire(Server()), mock.patch.object(deployment, "_deploy_prepared", autospec=True) as prepared:
            _client().deploy_program(outer)
        with zipfile.ZipFile(io.BytesIO(prepared.call_args.args[0])) as archive:
            assert json.loads(archive.read("manifest.json"))["routes"] == [
                {"method": "GET", "path": "/", "selector": "latest", "output": "page"},
                {"method": "GET", "path": "/pages", "selector": "history", "limit": 20, "output": "page"},
            ]

    def _program(self) -> cmpnd.Program:
        return cmpnd.Program("capital-qa", module=CapitalQA(), lm=dspy.LM("openai/gpt-5-mini"))

    def test_deploys_the_module_under_the_name_on_the_programs_lm(self):
        dspy.settings.configure(lm=dspy.LM("openai/gpt-4o-mini"))
        with (
            _over_the_wire(Server()) as server,
            mock.patch.object(
                deployment.packaging, "prepare_module", autospec=True, side_effect=packaging.prepare_module
            ) as zip,
        ):
            body = _create_body(lambda: _client().deploy_program(self._program()))
        assert body["program_id"] == NAMED
        assert body["lm"]["model"] == "openai/gpt-5-mini"
        assert isinstance(zip.call_args.args[0], CapitalQA)
        assert [r.url.path for r in server.resolves()] == [BY_NAME + "capital-qa"]

    def test_the_packaged_source_sets_the_programs_lm(self):
        dspy.settings.configure(lm=dspy.LM("openai/gpt-4o-mini"))
        with (
            _over_the_wire(Server()),
            mock.patch.object(deployment, "_deploy_prepared", autospec=True) as prepared,
        ):
            _client().deploy_program(self._program())
        source = _program_source(prepared.call_args.args[0])
        assert 'dspy.LM("openai/gpt-5-mini"' in source
        assert "gpt-4o-mini" not in source

    def test_a_predictors_own_lm_names_the_source_and_the_model_alike(self):
        module = CapitalQA()
        module.answer.lm = dspy.LM("openai/gpt-4.1-nano")
        program = cmpnd.Program("capital-qa", module=module, lm=dspy.LM("openai/gpt-5-mini"))
        with (
            _over_the_wire(Server()),
            mock.patch.object(deployment, "_deploy_prepared", autospec=True) as prepared,
        ):
            _client().deploy_program(program)
        zip_bytes, body = prepared.call_args.args[:2]
        assert body["lm"]["model"] == "openai/gpt-4.1-nano"
        assert 'dspy.LM("openai/gpt-4.1-nano"' in _program_source(zip_bytes)

    def test_a_module_whose_constructor_needs_arguments_is_refused_before_the_wire(self):
        """A deploy from Python rebuilds the module by calling its class with no
        arguments, so a module built from arguments is refused before anything is sent."""
        inner = cmpnd.Program("inner-qa", module=CapitalQA(), lm=dspy.LM("openai/gpt-4.1-nano"))
        outer = cmpnd.Program("capital-qa", module=Holder(inner), lm=dspy.LM("openai/gpt-5-mini"))
        with (
            _over_the_wire(Server()) as server,
            mock.patch.object(deployment, "_deploy_prepared", autospec=True) as prepared,
            pytest.raises(ValueError, match=r"Holder.*held.*cmpnd deploy FILE PROGRAM_NAME"),
        ):
            _client().deploy_program(outer)
        prepared.assert_not_called()
        assert [r.url.path for r in server.requests] == [BY_NAME + "capital-qa"]

    def test_a_decorated_class_deploys_as_written(self):
        @cmpnd.program("decorated-qa")
        class DecoratedQA(dspy.Module):
            def __init__(self):
                super().__init__()
                self.answer = dspy.Predict("question -> answer")

            def forward(self, question):
                return self.answer(question=question)

        with (
            _over_the_wire(Server()) as server,
            mock.patch.object(deployment, "_deploy_prepared", autospec=True) as prepared,
        ):
            _client().deploy_program(DecoratedQA(lm=dspy.LM("openai/gpt-5-mini")))
        body = prepared.call_args.args[1]
        assert body["program_id"] == NAMED
        source = _program_source(prepared.call_args.args[0])
        assert "class DecoratedQA(dspy.Module):" in source
        assert "cmpnd.program" not in source
        assert [r.url.path for r in server.resolves()] == [BY_NAME + "decorated-qa"]

    def test_the_outermost_name_and_lm_win(self):
        inner = cmpnd.Program("inner-qa", module=CapitalQA(), lm=dspy.LM("openai/gpt-4o-mini"))
        outer = cmpnd.Program("outer-qa", module=inner, lm=dspy.LM("openai/gpt-5-mini"))
        with (
            _over_the_wire(Server()) as server,
            mock.patch.object(
                deployment.packaging, "prepare_module", autospec=True, side_effect=packaging.prepare_module
            ) as zip,
        ):
            body = _create_body(lambda: _client().deploy_program(outer))
        assert body["lm"]["model"] == "openai/gpt-5-mini"
        assert isinstance(zip.call_args.args[0], CapitalQA)
        assert [r.url.path for r in server.resolves()] == [BY_NAME + "outer-qa"]

    def test_a_serve_without_program_names_deploys_without_an_id(self, monkeypatch):
        monkeypatch.setenv("CMPND_PROGRAM_ID", CONFIGURED)
        with (
            _over_the_wire(Server(status=405)),
            mock.patch.object(deployment.packaging, "prepare_module", autospec=True, return_value=_PREPARED),
        ):
            body = _create_body(lambda: _client().deploy_program(self._program()))
        assert "program_id" not in body

    def test_the_deploy_uses_the_clients_account_and_not_the_global_one(self):
        configuration._configure("ct_global", "http://global.test", None, None)
        with (
            _over_the_wire(Server()) as server,
            mock.patch.object(deployment.packaging, "prepare_module", autospec=True, return_value=_PREPARED),
            mock.patch.object(deployment, "_deploy_prepared", autospec=True) as prepared,
        ):
            _client().deploy_program(self._program())
        (resolve,) = server.resolves()
        assert resolve.url.host == "serve.test"
        assert resolve.headers["X-API-Key"] == "ct_test"
        sent_config = prepared.call_args.args[2]
        assert (sent_config.api_key, sent_config.endpoint) == ("ct_test", ENDPOINT)

    def test_needs_no_global_configuration(self):
        with (
            _over_the_wire(Server()),
            mock.patch.object(deployment.packaging, "prepare_module", autospec=True, return_value=_PREPARED),
        ):
            body = _create_body(lambda: _client().deploy_program(self._program()))
        assert body["program_id"] == NAMED
        assert configuration.get_config() is None

    def test_returns_the_deployed_program(self):
        with (
            _over_the_wire(Server()),
            mock.patch.object(deployment.packaging, "prepare_module", autospec=True, return_value=_PREPARED),
            mock.patch.object(deployment, "_deploy_prepared", autospec=True) as prepared,
        ):
            prepared.side_effect = lambda *args: _deployed()
            deployed = _client().deploy_program(self._program())
        assert isinstance(deployed, cmpnd.DeployedProgram)
        assert (deployed.deployment_id, str(deployed)) == ("d_0123456789ab", "d_0123456789ab")

    def test_a_plain_module_is_refused(self):
        with _over_the_wire(Server()) as server, pytest.raises(TypeError, match="cmpnd.Program"):
            _client().deploy_program(CapitalQA())
        assert server.requests == []

    def test_a_closed_client_is_refused(self):
        client = _client()
        client.close()
        with pytest.raises(RuntimeError, match="closed"):
            client.deploy_program(self._program())

    def test_a_program_that_runs_itself_is_refused(self):
        class Shouting(cmpnd.Program):
            def forward(self, question):
                return self.module(question=question.upper())

        program = Shouting("shouting-qa", module=CapitalQA(), lm=dspy.LM("openai/gpt-5-mini"))
        with _over_the_wire(Server()) as server, pytest.raises(ValueError, match="forward"):
            _client().deploy_program(program)
        assert server.requests == []


def _program_source(zip_bytes: bytes) -> str:
    """The bundle's generated Python: the entrypoint that configures the LM, then the program."""
    import io
    import zipfile

    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as archive:
        return archive.read("entrypoint.py").decode() + archive.read("program.py").decode()


#: What a stand-in for packaging answers when a test reads only the create call.
_PREPARED = authored.PreparedSource(bundle=b"zip", facts=authored.ProgramFacts.minimal(), dependency_versions={})


# ---------------------------------------------------------------------------
# cmpnd deploy SOURCE PROGRAM_NAME and cmpnd optimize gepa SOURCE PROGRAM_NAME
# ---------------------------------------------------------------------------

DEPLOY = ["deploy", "program.py"]
OPTIMIZE = ["optimize", "gepa", "task.py"]


def _staged_optimize() -> authored.PreparedOptimize:
    return authored.PreparedOptimize(
        optimization_bundle=b"zip+datasets",
        program_bundle=b"zip",
        members={"program.py": b"program = object()\n"},
        facts=authored.OptimizeFacts(program_entrypoint="program"),
        dependency_versions={"python": "3.12.0", "dspy": "3.3.1", "cmpnd": "0.0.0"},
    )


class TestCliFlags:
    def test_deploy_takes_the_name_after_the_source(self):
        args = _parse([*DEPLOY, "capital-qa"])
        assert (args.source, args.program_name) == ("program.py", "capital-qa")

    def test_optimize_takes_the_name_after_the_source(self):
        args = _parse([*OPTIMIZE, "capital-qa"])
        assert (args.source, args.program_name) == ("task.py", "capital-qa")

    def test_stdin_takes_the_name_after_the_dash(self):
        args = _parse(["deploy", "-", "capital-qa"])
        assert (args.source, args.program_name) == ("-", "capital-qa")

    @pytest.mark.parametrize(
        "argv",
        [
            ["deploy", "program.py", "--entrypoint", "qa", "capital-qa"],
            ["deploy", "--entrypoint", "qa", "program.py", "capital-qa"],
            ["optimize", "gepa", "task.py", "--auto", "light", "capital-qa"],
        ],
    )
    def test_the_name_may_follow_other_options(self, argv):
        assert _parse(argv).program_name == "capital-qa"

    def test_a_second_late_word_is_still_refused(self):
        with pytest.raises(SystemExit):
            _parse([*DEPLOY, "--entrypoint", "qa", "capital-qa", "extra"])

    def test_an_older_command_still_parses_so_that_it_can_be_refused(self):
        args = _parse([*DEPLOY, "--program-id", DECLARED])
        assert (args.source, args.program_name, args.program_id) == ("program.py", None, DECLARED)

    @pytest.mark.parametrize("command", [top.cmd_deploy, top.cmd_optimize])
    def test_the_id_flag_is_refused_even_with_a_name(self, command):
        verb = DEPLOY if command is top.cmd_deploy else OPTIMIZE
        args = _parse([*verb, "capital-qa", "--program-id", DECLARED])
        with (
            mock.patch.object(authored, "prepare_file", autospec=True) as stage,
            mock.patch.object(authored, "prepare_optimize_file", autospec=True) as stage_optimize,
            pytest.raises(api_client.CliError, match="--program-id is deprecated and no longer accepted"),
        ):
            command(_cli_client(), args)
        stage.assert_not_called()
        stage_optimize.assert_not_called()

    def test_the_id_flag_is_refused_and_shows_the_name_form(self):
        args = _parse([*DEPLOY, "--program-id", DECLARED])
        with (
            mock.patch.object(authored, "prepare_file", autospec=True) as stage,
            pytest.raises(api_client.CliError, match="--program-id is deprecated and no longer accepted") as refused,
        ):
            top.cmd_deploy(_cli_client(), args)
        stage.assert_not_called()
        assert "cmpnd deploy program.py capital-qa" in str(refused.value)

    def test_the_shell_names_its_own_inputs(self, monkeypatch):
        monkeypatch.setattr(top, "_SHELL_MODE", True)
        with pytest.raises(api_client.CliError, match="program_id= is deprecated and no longer accepted") as refused:
            top._program_args(argparse.Namespace(program_name=None, program_id=DECLARED), "deploy")
        assert 'deploy("program.py", program="capital-qa")' in str(refused.value)

    def test_a_deploy_with_no_name_warns(self, capsys):
        args = _parse(DEPLOY)
        with (
            mock.patch.object(authored, "prepare_file", autospec=True, return_value=_staged()),
            mock.patch.object(deployment, "_deploy_prepared", autospec=True) as sent,
        ):
            sent.side_effect = lambda *args: _deployed()
            top.cmd_deploy(_cli_client(), args)
        assert "program_id" not in sent.call_args.args[1]
        assert "has no program name" in capsys.readouterr().err

    @pytest.mark.parametrize("left_in_the_shell", [DECLARED, "my-program"])
    def test_a_deploy_by_name_never_reads_the_environment_id(self, monkeypatch, caplog, capsys, left_in_the_shell):
        """A variable left in a user's shell, well-formed or not, neither names the program nor fails."""
        monkeypatch.setenv("CMPND_PROGRAM_ID", left_in_the_shell)
        args = _parse([*DEPLOY, "capital-qa"])
        with (
            caplog.at_level(logging.WARNING),
            _over_the_wire(Server()),
            mock.patch.object(authored, "prepare_file", autospec=True, return_value=_staged()),
            mock.patch.object(deployment, "_deploy_prepared", autospec=True) as sent,
        ):
            sent.side_effect = lambda *args: _deployed()
            top.cmd_deploy(_cli_client(), args)
        assert sent.call_args.args[1]["program_id"] == NAMED
        assert sent.call_args.args[2].program_id is None
        # The CLI sends with its own config and sets no global one.
        assert configuration.get_config() is None
        assert left_in_the_shell not in caplog.text
        assert left_in_the_shell not in capsys.readouterr().err

    def test_an_optimize_of_a_deployment_needs_no_name(self, capsys):
        args = _parse([*OPTIMIZE, "--deployment-id", "d_abc"])
        with (
            mock.patch.object(authored, "prepare_optimize_file", autospec=True, return_value=_staged_optimize()),
            mock.patch.object(optimization, "optimize_authored", autospec=True) as loop,
        ):
            loop.side_effect = lambda *args, **kwargs: _deployed("d_best")
            top.cmd_optimize(_cli_client(), args)
        assert capsys.readouterr().err.count("warning") == 0

    def test_cmd_deploy_deploys_under_the_name(self):
        args = _parse([*DEPLOY, "capital-qa"])
        with (
            _over_the_wire(Server()),
            mock.patch.object(authored, "prepare_file", autospec=True, return_value=_staged()),
            mock.patch.object(deployment, "_deploy_prepared", autospec=True) as sent,
        ):
            sent.side_effect = lambda *args: _deployed()
            top.cmd_deploy(_cli_client(), args)
        assert sent.call_args.args[1]["program_id"] == NAMED

    def test_cmd_deploy_checks_the_name_before_staging(self):
        args = _parse([*DEPLOY, "has space"])
        with (
            mock.patch.object(authored, "prepare_file", autospec=True) as stage,
            pytest.raises(api_client.CliError, match="program name"),
        ):
            top.cmd_deploy(_cli_client(), args)
        stage.assert_not_called()

    def test_cmd_optimize_passes_the_name_to_the_loop(self):
        args = _parse([*OPTIMIZE, "capital-qa"])
        with (
            mock.patch.object(authored, "prepare_optimize_file", autospec=True),
            mock.patch.object(optimization, "optimize_authored", autospec=True) as loop,
        ):
            loop.side_effect = lambda *args, **kwargs: _deployed("d_best")
            top.cmd_optimize(_cli_client(), args)
        assert loop.call_args.kwargs["program_name"] == "capital-qa"
        assert "program_id" not in loop.call_args.kwargs


# ---------------------------------------------------------------------------
# An optimize under a name
# ---------------------------------------------------------------------------


class TestOptimizeByName:
    def _run(self, server: Server) -> tuple[dict[str, Any], Any]:
        prepared = _staged_optimize()
        with (
            _over_the_wire(server),
            mock.patch.object(deployment, "_deploy_prepared", autospec=True) as deployed,
            mock.patch.object(
                optimization, "_run_optimization", autospec=True, return_value=("d_best", 1.0, "op_run")
            ) as steps,
        ):
            deployed.side_effect = lambda *args: _deployed("d_mine")
            optimization.optimize_authored(
                prepared,
                optimizer="gepa",
                program_name="capital-qa",
                reflection_lm="openai/gpt-4o",
                auto="light",
                cfg=configuration.require_config(),
            )
        return deployed.call_args.args[1], steps.call_args

    def test_the_deploy_and_the_steps_carry_the_resolved_id(self):
        _configure()
        body, steps = self._run(Server())
        assert body["program_id"] == NAMED
        assert steps.kwargs["program_id"] == NAMED

    def test_a_name_with_a_deployment_is_refused_before_it_resolves(self):
        _configure()
        prepared = dataclasses.replace(
            _staged_optimize(), program_bundle=None, facts=authored.OptimizeFacts(program_entrypoint=None)
        )
        with _over_the_wire(Server()) as server, pytest.raises(ValueError, match="already has its program"):
            optimization.optimize_authored(
                prepared,
                optimizer="gepa",
                deployment_id="d_0123456789ab",
                program_name="capital-qa",
                reflection_lm="openai/gpt-4o",
                auto="light",
                cfg=configuration.require_config(),
            )
        assert server.resolves() == []

    def test_a_serve_without_program_names_sends_no_id(self):
        _configure(CONFIGURED)
        body, steps = self._run(Server(status=405))
        assert "program_id" not in body
        assert steps.kwargs["program_id"] is None


# ---------------------------------------------------------------------------
# A deploy by name reaches the program a process declared
# ---------------------------------------------------------------------------


def test_a_deploy_by_name_reaches_the_program_a_process_traced():
    """The CLI and a process that declares the same name resolve to one program id."""
    server = Server({"capital-qa": "p_CapitalQA012"})
    _configure()
    with _over_the_wire(server):
        traced = deployment._program_by_name("capital-qa", configuration.require_config())

    args = _parse([*DEPLOY, "capital-qa"])
    with (
        _over_the_wire(server),
        mock.patch.object(authored, "prepare_file", autospec=True, return_value=_staged()),
        mock.patch.object(deployment, "_deploy_prepared", autospec=True) as sent,
    ):
        sent.side_effect = lambda *args: _deployed()
        top.cmd_deploy(_cli_client(), args)
    assert traced == "p_CapitalQA012"
    assert sent.call_args.args[1]["program_id"] == "p_CapitalQA012"
