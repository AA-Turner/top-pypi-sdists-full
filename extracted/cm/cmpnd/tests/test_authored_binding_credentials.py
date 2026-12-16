"""``cmpnd optimize`` names the credential a run and each of its bindings spends.

An optimize file cannot look a credential up, because the kernel that imports it again
reaches no platform. So the call that starts the run names them: ``--provider`` for the
run, ``--reflection-provider`` for reflection and ``--lm-provider BINDING=NAME`` for a
binding the file's ``lms`` declares. The CLI looks each name up before it stages the file,
then sends the request fields ``optimize_deployment(provider=, reflection_lm=HostedLM(...),
lms={...: SystemOne(..., provider=)})`` sends.

The file is imported in a real child, and the requests go over a real ``httpx`` client to a
mock transport, so the body a test reads is the one serve would receive.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest import mock

import httpx
import pytest

from cmpnd import authored, configuration, credentials, optimization
from cmpnd.cli import api_client
from cmpnd.cli.commands import top
from cmpnd_ingest.endpoints import Endpoints
from tests._deployment_signature_helpers import available_signature

OPENAI = credentials._mint("openai", ("chat_completions",), "https://gw.lunaroute.com")
TYPESAFE = credentials._mint("typesafe", ("system_one",), "https://typesafe.example")

_TASK = """import cmpnd
import dspy

lms = {
    "critic": dspy.LM("openai/gpt-4o-mini", temperature=0.2),
    "judge": cmpnd.SystemOne("typesafe/jev-latest"),
}

trainset = [dspy.Example(question="2+2", answer="4").with_inputs("question")]
valset = [dspy.Example(question="3+3", answer="6").with_inputs("question")]

def metric(gold, pred, trace, pred_name=None, pred_trace=None, lms=None):
    return dspy.Prediction(score=1.0, feedback="ok")
"""

_HELD = {
    "credentials": [
        {"name": "openai", "protocols": ["chat_completions"], "api_base": "https://gw.lunaroute.com"},
        {"name": "typesafe", "protocols": ["system_one"], "api_base": "https://typesafe.example"},
    ]
}


@pytest.fixture(scope="module")
def task(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("task") / "task.py"
    path.write_text(_TASK)
    return path


@pytest.fixture(scope="module")
def prepared(task: Path) -> authored.PreparedOptimize:
    return authored.prepare_optimize_file(task, optimizer="gepa", program_allowed=False)


def _parse(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers()
    top.register(subparsers)
    return parser.parse_args(argv)


def _cli_client() -> Any:
    return SimpleNamespace(
        _api_key="ct_test",
        _endpoint="https://cmpnd.test",
        endpoints=Endpoints("https://cmpnd.test"),
    )


class _Serve:
    """Serve's credential listing and optimize routes, recording every request in order."""

    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        path = request.url.path
        if request.method == "GET" and path == "/api/v1/org/credentials":
            return httpx.Response(200, json=_HELD)
        if request.method == "POST" and path == "/api/v1/deployments/d_parent/optimize/gepa":
            return httpx.Response(
                201,
                json={"optimization_id": "op_test", "upload_url": "https://cmpnd.test/upload", "upload_method": "PUT"},
            )
        if request.method == "PUT" and path == "/upload":
            return httpx.Response(204)
        if request.method == "GET" and path == "/api/v1/deployments/d_parent/optimize/gepa/op_test":
            return httpx.Response(
                200, json={"status": "completed", "best_score": 1.0, "result_deployment_id": "d_best"}
            )
        if request.method == "GET" and path == "/api/v1/deployments/d_best/signature":
            return httpx.Response(200, json=available_signature("d_best"))
        raise AssertionError(f"unexpected request: {request.method} {request.url}")

    def initiated(self) -> list[dict[str, Any]]:
        return [json.loads(r.content) for r in self.requests if r.method == "POST"]


@pytest.fixture
def serve(monkeypatch: pytest.MonkeyPatch) -> _Serve:
    answer = _Serve()
    real_client = httpx.Client
    monkeypatch.setattr(httpx, "Client", lambda **kwargs: real_client(transport=httpx.MockTransport(answer)))
    monkeypatch.setattr(
        optimization,
        "_refuse_conflicting_members",
        mock.create_autospec(optimization._refuse_conflicting_members, return_value=None),
    )
    monkeypatch.setattr(
        optimization,
        "_deployment_signature_facts",
        mock.create_autospec(optimization._deployment_signature_facts, return_value=None),
    )
    monkeypatch.setattr(configuration, "_config", None)
    return answer


def _run(task: Path) -> list[str]:
    """``cmpnd optimize`` with the source before any option.

    Python 3.11's argparse matches the optional positionals (source, program name) as
    empty when an option follows the optimizer, then refuses the source as unrecognized,
    so the source comes first, as the command's own examples write it.
    """
    return ["optimize", "gepa", str(task), "--deployment-id", "d_parent", "--max-metric-calls", "1"]


class TestTheCommandLineNamesEachCredential:
    def test_the_run_reflection_and_a_binding_each_spend_the_credential_named_for_them(self, task, serve):
        args = _parse(
            [
                *_run(task),
                "--reflection-model",
                "openai/gpt-4o",
                "--provider",
                "openai",
                "--reflection-provider",
                "openai",
                "--lm-provider",
                "judge=typesafe",
            ]
        )

        top.cmd_optimize(_cli_client(), args)

        [body] = serve.initiated()
        assert body["credential"] == "openai"
        assert body["config"]["reflection_model"] == "openai/gpt-4o"
        assert body["config"]["reflection_credential"] == "openai"
        assert body["config"]["lms"] == {
            "critic": {"model": "openai/gpt-4o-mini", "protocol": "chat_completions", "sampling": {"temperature": 0.2}},
            "judge": {"model": "typesafe/jev-latest", "protocol": "system_one", "credential": "typesafe"},
        }
        assert "ct_test" not in json.dumps(body)

    def test_a_run_that_names_no_credential_sends_none(self, task, serve):
        top.cmd_optimize(_cli_client(), _parse([*_run(task), "--reflection-model", "openai/gpt-4o"]))

        [body] = serve.initiated()
        assert "credential" not in body
        assert "reflection_credential" not in body["config"]
        assert all("credential" not in entry for entry in body["config"]["lms"].values())
        assert not [r for r in serve.requests if r.url.path == "/api/v1/org/credentials"]

    def test_a_mistyped_name_fails_before_the_file_is_staged(self, task, serve, monkeypatch):
        stage = mock.create_autospec(authored.prepare_optimize_file)
        monkeypatch.setattr(authored, "prepare_optimize_file", stage)
        args = _parse([*_run(task), "--reflection-model", "openai/gpt-4o", "--lm-provider", "judge=typsafe"])

        with pytest.raises(api_client.CliError, match=r"--lm-provider judge=typsafe.*Did you mean 'typesafe'"):
            top.cmd_optimize(_cli_client(), args)

        stage.assert_not_called()
        assert serve.initiated() == []

    def test_a_binding_the_file_does_not_declare_is_refused_with_the_names_it_does(self, task, serve):
        args = _parse([*_run(task), "--reflection-model", "openai/gpt-4o", "--lm-provider", "grader=typesafe"])

        with pytest.raises(api_client.CliError, match=r"'grader'.*'critic', 'judge'"):
            top.cmd_optimize(_cli_client(), args)
        assert serve.initiated() == []

    def test_one_binding_named_twice_is_refused(self, task, serve):
        args = _parse(
            [
                *_run(task),
                "--reflection-model",
                "openai/gpt-4o",
                "--lm-provider",
                "judge=typesafe",
                "--lm-provider",
                "judge=openai",
            ]
        )

        with pytest.raises(api_client.CliError, match="'judge' more than once"):
            top.cmd_optimize(_cli_client(), args)
        assert serve.requests == []

    def test_a_reflection_credential_needs_the_reflection_model_it_pays_for(self, task, serve):
        args = _parse([*_run(task), "--reflection-provider", "openai"])

        with pytest.raises(api_client.CliError, match="--reflection-model"):
            top.cmd_optimize(_cli_client(), args)
        assert serve.requests == []


class TestTheBindingFlagParses:
    def test_it_repeats_and_keeps_each_binding_and_name(self):
        args = _parse(
            ["optimize", "gepa", "task.py", "--lm-provider", "judge=typesafe", "--lm-provider", "critic=openai"]
        )
        assert args.lm_provider == [("judge", "typesafe"), ("critic", "openai")]

    @pytest.mark.parametrize("value", ["judge", "=typesafe", "judge="])
    def test_it_takes_a_binding_and_a_name(self, value, capsys):
        with pytest.raises(SystemExit):
            _parse(["optimize", "gepa", "task.py", "--lm-provider", value])
        assert "BINDING=NAME" in capsys.readouterr().err

    def test_the_programs_own_model_takes_the_run_credential(self, capsys):
        with pytest.raises(SystemExit):
            _parse(["optimize", "gepa", "task.py", "--lm-provider", "default-lm=openai"])
        assert "--provider" in capsys.readouterr().err


class TestOptimizeAuthoredNamesFileBindingCredentials:
    """``optimize_authored(lm_credentials=)``: the library half the CLI calls."""

    @pytest.fixture
    def steps(self, monkeypatch: pytest.MonkeyPatch) -> mock.MagicMock:
        steps = mock.create_autospec(optimization._run_optimization, return_value=("d_best", 0.9, "op_run"))
        monkeypatch.setattr(optimization, "_run_optimization", steps)
        monkeypatch.setattr(
            optimization,
            "_refuse_conflicting_members",
            mock.create_autospec(optimization._refuse_conflicting_members, return_value=None),
        )
        monkeypatch.setattr(
            optimization,
            "_deployment_signature_facts",
            mock.create_autospec(optimization._deployment_signature_facts, return_value=None),
        )
        monkeypatch.setattr(
            optimization, "_deployed_program", mock.create_autospec(optimization._deployed_program, return_value="best")
        )
        return steps

    def _optimize(self, prepared: authored.PreparedOptimize, **kwargs: Any) -> Any:
        return optimization.optimize_authored(
            prepared,
            cfg=configuration.Config(api_key="ct_test", endpoint="http://serve.test"),
            optimizer="gepa",
            deployment_id="d_parent",
            reflection_lm="openai/gpt-4o",
            max_metric_calls=1,
            **kwargs,
        )

    def test_a_named_binding_carries_its_credential_and_the_file_facts_stay_as_imported(self, prepared, steps):
        before = json.dumps(prepared.facts.lms, sort_keys=True)

        self._optimize(prepared, lm_credentials={"judge": TYPESAFE, "critic": OPENAI})

        lms = steps.call_args.kwargs["config"]["lms"]
        assert lms["judge"] == {"model": "typesafe/jev-latest", "protocol": "system_one", "credential": "typesafe"}
        assert lms["critic"]["credential"] == "openai"
        assert json.dumps(prepared.facts.lms, sort_keys=True) == before

    def test_a_name_typed_as_a_string_is_refused_with_the_lookup_to_write(self, prepared, steps):
        with pytest.raises(TypeError, match=r"client\.get_provider\('typesafe'\)"):
            self._optimize(prepared, lm_credentials={"judge": "typesafe"})
        steps.assert_not_called()

    def test_the_programs_own_model_is_refused(self, prepared, steps):
        with pytest.raises(ValueError, match="default-lm.*run's credential"):
            self._optimize(prepared, lm_credentials={"default-lm": OPENAI})
        steps.assert_not_called()

    def test_an_undeclared_binding_is_refused(self, prepared, steps):
        with pytest.raises(ValueError, match=r"'grader'.*'critic', 'judge'"):
            self._optimize(prepared, lm_credentials={"grader": OPENAI})
        steps.assert_not_called()

    def test_a_file_without_lms_has_no_binding_to_name(self, prepared, steps):
        bare = authored.PreparedOptimize(
            optimization_bundle=prepared.optimization_bundle,
            program_bundle=None,
            members=prepared.members,
            facts=authored.OptimizeFacts(trainset_rows=1, valset_rows=1),
            dependency_versions=prepared.dependency_versions,
        )
        with pytest.raises(ValueError, match="binds no `lms`"):
            self._optimize(bare, lm_credentials={"judge": TYPESAFE})
        steps.assert_not_called()

    def test_a_binding_that_already_names_a_credential_is_refused(self, prepared, steps):
        import cmpnd

        with pytest.raises(ValueError, match="two answers"):
            optimization.optimize_authored(
                authored.PreparedOptimize(
                    optimization_bundle=prepared.optimization_bundle,
                    program_bundle=None,
                    members=prepared.members,
                    facts=authored.OptimizeFacts(trainset_rows=1, valset_rows=1),
                    dependency_versions=prepared.dependency_versions,
                ),
                cfg=configuration.Config(api_key="ct_test", endpoint="http://serve.test"),
                optimizer="gepa",
                deployment_id="d_parent",
                reflection_lm="openai/gpt-4o",
                max_metric_calls=1,
                lms={"judge": cmpnd.SystemOne("typesafe/jev-latest", provider=TYPESAFE)},
                lm_credentials={"judge": OPENAI},
            )
        steps.assert_not_called()
