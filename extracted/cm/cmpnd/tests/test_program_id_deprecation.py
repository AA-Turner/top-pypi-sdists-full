"""A caller gives a program name, and no surface takes a program id in its place.

``configure(program_id=)`` and ``Client(program_id=)`` raise a ``TypeError`` that names
the program name form, and neither shows the keyword in its signature. The CLI's parser
takes no program id on a deploy, an optimize or a ``programs create``.
``CMPND_PROGRAM_ID`` is how a worker gives the kernel a deployment's id, so the SDK reads
it without a warning and the CLI ignores it.

The help text and the docstrings a user reads name no program id input and no
``CMPND_PROGRAM_ID``.
"""

from __future__ import annotations

import argparse
import contextlib
import inspect
import warnings
from collections.abc import Iterator
from unittest import mock

import dspy
import httpx
import pytest

import cmpnd
from cmpnd import cli, configuration, deployment, execution, identity
from cmpnd.cli import api_client, shell
from cmpnd.cli.commands import programs, top

ENDPOINT = "http://serve.test"
DECLARED = "p_0123456789Ab"
NAMED = "p_NamedProg012"
BY_NAME = "/api/v1/programs/by-name/"
REFUSED = r"is deprecated and no longer accepted; give a program name instead"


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


@contextlib.contextmanager
def _no_warnings() -> Iterator[None]:
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        yield


@contextlib.contextmanager
def _over_the_wire() -> Iterator[list[httpx.Request]]:
    sent: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        sent.append(request)
        if request.url.path.startswith(BY_NAME):
            name = request.url.path[len(BY_NAME) :]
            return httpx.Response(201, json={"program_id": NAMED, "name": name, "created": True})
        if request.url.path == "/api/v1/programs":
            return httpx.Response(201, json={"id": DECLARED, "display_name": None})
        return httpx.Response(400, json={"error": "stop here"})

    real = httpx.Client
    with mock.patch("httpx.Client", lambda **kwargs: real(**kwargs, transport=httpx.MockTransport(handle))):
        yield sent


class CapitalQA(dspy.Module):
    def __init__(self):
        super().__init__()
        self.answer = dspy.Predict("question -> answer")

    def forward(self, question):
        return self.answer(question=question)


def _program() -> cmpnd.Program:
    return cmpnd.Program("capital-qa", module=CapitalQA(), lm=dspy.LM("openai/gpt-5-mini"))


def _deploy_body(call) -> dict:
    with mock.patch.object(deployment, "_deploy_prepared", autospec=True) as prepared:
        prepared.return_value = execution.DeployedProgram("d_0123456789ab", endpoint=ENDPOINT)
        call()
    return prepared.call_args.args[1]


# ---------------------------------------------------------------------------
# Python id inputs are refused or warn, and name their replacement
# ---------------------------------------------------------------------------


class TestPythonIdInputs:
    def test_configure_refuses(self):
        with pytest.raises(
            TypeError,
            match=r"configure\(program_id=\) " + REFUSED + r".*cmpnd\.Program.*cmpnd\.Client\.run_program\(\)",
        ):
            cmpnd.configure(api_key="ck_test", endpoint=ENDPOINT, program_id=DECLARED)
        assert configuration.get_config() is None

    def test_client_refuses(self):
        with pytest.raises(TypeError, match=r"Client\(program_id=\) " + REFUSED + r".*cmpnd\.Program"):
            cmpnd.Client(api_key="ck_test", endpoint=ENDPOINT, program_id=DECLARED)

    @pytest.mark.parametrize(
        "refusing",
        [
            cmpnd.configure,
            cmpnd.Client,
            cmpnd.Client.deploy_program,
            cmpnd.Client.optimize_deployment,
        ],
    )
    def test_the_signature_shows_no_program_id(self, refusing):
        assert "program_id" not in inspect.signature(refusing).parameters

    def test_the_sdk_has_no_programs_create(self):
        # A cmpnd.Program makes its program on first use, so the SDK offers no create.
        assert not hasattr(cmpnd.programs, "create")

    def test_the_environment_id_is_neither_refused_nor_warned_about(self, monkeypatch):
        monkeypatch.setenv("CMPND_PROGRAM_ID", DECLARED)
        with _no_warnings():
            config = cmpnd.configure(api_key="ck_test", endpoint=ENDPOINT)
            client = cmpnd.Client(api_key="ck_test", endpoint=ENDPOINT)
        assert config.program_id == DECLARED
        assert client._config.program_id == DECLARED


# ---------------------------------------------------------------------------
# A program name warns nothing
# ---------------------------------------------------------------------------


class TestProgramNames:
    def test_deploying_a_program_warns_nothing(self):
        client = cmpnd.Client(api_key="ck_test", endpoint=ENDPOINT)
        with _over_the_wire(), _no_warnings():
            body = _deploy_body(lambda: client.deploy_program(_program()))
        assert body["program_id"] == NAMED

    def test_a_client_running_a_program_warns_nothing(self):
        with _no_warnings():
            cmpnd.Client(api_key="ck_test", endpoint=ENDPOINT)


# ---------------------------------------------------------------------------
# The CLI's id inputs
# ---------------------------------------------------------------------------


def _parse(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="cmpnd")
    subparsers = parser.add_subparsers(dest="resource")
    top.register(subparsers)
    programs.register(subparsers)
    return cli.parse(parser, argv)


class TestCliIdInputs:
    @pytest.mark.parametrize(
        "argv",
        [
            ["deploy", "program.py", "--program-id", DECLARED],
            ["optimize", "gepa", "task.py", "--program-id", DECLARED],
            ["programs", "create", "--name", "triage"],
            ["programs", "create"],
            ["programs", "select", "789"],
        ],
    )
    def test_the_parser_takes_no_program_id_input(self, argv, capsys):
        with pytest.raises(SystemExit) as refused:
            _parse(argv)
        assert refused.value.code == 2
        assert capsys.readouterr().err

    def test_the_cli_never_reads_the_environment_id(self, monkeypatch, capsys):
        # The CLI never runs inside a worker, so a value in a user's shell names no program.
        monkeypatch.setenv("CMPND_PROGRAM_ID", DECLARED)
        assert top._program_args(_parse(["deploy", "program.py"]), "deploy") is None
        assert "has no program name" in capsys.readouterr().err
        assert top._program_args(_parse(["deploy", "program.py", "capital-qa"]), "deploy") == "capital-qa"
        args = _parse(["optimize", "gepa", "task.py", "--deployment-id", "d_0123456789ab"])
        assert top._program_args(args, "optimize", needs_name=False) is None
        assert capsys.readouterr().err == ""


class TestCliProgramsCreate:
    def test_a_program_name_warns_nothing(self, capsys):
        with _over_the_wire():
            programs.handle_create(
                api_client.ApiClient("ck_test", ENDPOINT), _parse(["programs", "create", "capital-qa"])
            )
        assert "warning" not in capsys.readouterr().err


# ---------------------------------------------------------------------------
# The screen names no program id input
# ---------------------------------------------------------------------------

ID_INPUTS = ("--program-id", "program_id", "CMPND_PROGRAM_ID", "p_…", "p_0123456789Ab", "--name")


def _help(argv: list[str]) -> str:
    parser = argparse.ArgumentParser(prog="cmpnd", epilog=cli._EPILOG)
    subparsers = parser.add_subparsers(dest="resource")
    top.register(subparsers)
    programs.register(subparsers)
    target = parser
    for word in argv:
        target = next(a for a in target._actions if isinstance(a, argparse._SubParsersAction)).choices[word]
    return target.format_help()


@pytest.mark.parametrize("argv", [[], ["deploy"], ["optimize"], ["programs", "create"]])
def test_help_names_no_program_id_input(argv):
    text = _help(argv)
    for word in ID_INPUTS:
        assert word not in text, f"{word!r} in `cmpnd {' '.join(argv)} --help`"
    if argv in (["deploy"], ["programs", "create"]):
        assert "PROGRAM_NAME" in text


@pytest.mark.parametrize(
    "documented",
    [
        cmpnd.configure,
        cmpnd.Client,
        cmpnd.Client.__init__,
        cmpnd.Client.deploy_program,
        cmpnd.Client.optimize_deployment,
    ],
)
def test_docstrings_name_no_environment_id(documented):
    text = inspect.getdoc(documented) or ""
    assert "CMPND_PROGRAM_ID" not in text
    assert "cmpnd programs create" not in text


def test_the_shell_docstrings_name_no_program_id_input():
    namespace = shell._make_namespace(mock.create_autospec(api_client.ApiClient, instance=True), ENDPOINT)
    for verb in ("deploy", "optimize"):
        text = inspect.getdoc(namespace[verb]) or ""
        assert "program_id" not in text
        assert "CMPND_PROGRAM_ID" not in text
        assert "program" in inspect.signature(namespace[verb]).parameters


def test_a_malformed_id_names_the_program_name_replacement():
    with pytest.raises(ValueError, match=r"give a program name instead") as refused:
        identity.validate_program_id("my-program")
    assert "cmpnd programs create" not in str(refused.value)
