"""A deployment names its program when the caller declares one, and serve decides
whether it must.

``deploy_program`` / ``deploy_bundle`` send ``program_id`` on the create body when the call or
the configuration names one, and leave the key off otherwise. A serve that requires
an id refuses the create, and the SDK turns that refusal into the guidance to name
the program. A serve from before program ids, such as self-host release
2026-001, accepts the create without one. The optimize step carries the id on the
step that optimizes the caller's own deployment and leaves it off the steps that
optimize a result the platform created.
"""

from __future__ import annotations

import inspect
import json
from typing import Any
from unittest import mock

import httpx
import pytest

dspy = pytest.importorskip("dspy")

import cmpnd  # noqa: E402
from cmpnd import authored, configuration, deployment, optimization  # noqa: E402

DECLARED = "p_0123456789Ab"
CONFIGURED = "p_ZYXWVUTSRQ98"


@pytest.fixture(autouse=True)
def _clean_configuration(monkeypatch):
    configuration._config = None
    monkeypatch.delenv("CMPND_PROGRAM_ID", raising=False)
    yield
    configuration._config = None


def _configure(program_id: str | None = None) -> None:
    """Configure with a program id, standing in for the one a worker passes through ``CMPND_PROGRAM_ID``."""
    configuration._configure("ct_test", "http://serve.test", None, program_id)


class TestDeployWithoutAnId:
    def test_the_id_keyword_is_refused_before_the_wire(self):
        _configure()
        with (
            mock.patch.object(deployment, "httpx", autospec=True) as wire,
            pytest.raises(
                TypeError, match=r"deploy_bundle\(program_id=\) is deprecated and no longer accepted.*program_name="
            ),
        ):
            deployment.deploy_bundle(
                b"zip", authored.ProgramFacts.minimal(), program_id=DECLARED, config=configuration.require_config()
            )
        wire.Client.assert_not_called()

    def test_the_signature_shows_no_program_id(self):
        assert "program_id" not in inspect.signature(deployment.deploy_bundle).parameters

    @pytest.mark.parametrize(
        "answer",
        [
            {"error": "Name the program this deployment is for.", "error_code": "program_id_required"},
            {"error": "program_id is required: create one with POST /api/v1/programs"},
        ],
        ids=["by-code", "older-serve-by-text"],
    )
    def test_a_serve_that_requires_an_id_is_refused_with_the_create_guidance(self, answer):
        _configure()
        sent: list[httpx.Request] = []

        def handle(request: httpx.Request) -> httpx.Response:
            sent.append(request)
            return httpx.Response(400, json=answer)

        real = httpx.Client
        with (
            mock.patch.object(
                deployment.httpx, "Client", lambda **kwargs: real(**kwargs, transport=httpx.MockTransport(handle))
            ),
            pytest.raises(ValueError, match="cmpnd deploy SOURCE PROGRAM_NAME") as refused,
        ):
            deployment.deploy_bundle(b"zip", authored.ProgramFacts.minimal(), config=configuration.require_config())
        assert "cmpnd.Program" in str(refused.value)
        (create,) = sent
        assert "program_id" not in json.loads(create.content)

    def test_a_coded_refusal_is_read_by_its_code_not_its_text(self):
        _configure()

        def handle(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                400, json={"error": "program_id is required to be a p_ id", "error_code": "program_id_invalid"}
            )

        real = httpx.Client
        with (
            mock.patch.object(
                deployment.httpx, "Client", lambda **kwargs: real(**kwargs, transport=httpx.MockTransport(handle))
            ),
            pytest.raises(RuntimeError, match="program_id is required to be a p_ id"),
        ):
            deployment.deploy_bundle(b"zip", authored.ProgramFacts.minimal(), config=configuration.require_config())

    def test_another_refusal_keeps_the_servers_words(self):
        _configure()

        def handle(request: httpx.Request) -> httpx.Response:
            return httpx.Response(400, json={"error": "declared_content_length is required"})

        real = httpx.Client
        with (
            mock.patch.object(
                deployment.httpx, "Client", lambda **kwargs: real(**kwargs, transport=httpx.MockTransport(handle))
            ),
            pytest.raises(RuntimeError, match="declared_content_length"),
        ):
            deployment.deploy_bundle(b"zip", authored.ProgramFacts.minimal(), config=configuration.require_config())


class TestDeployBody:
    def _create_body(self, call) -> dict[str, Any]:
        with mock.patch.object(deployment, "_deploy_prepared", autospec=True) as prepared:
            call()
        return prepared.call_args.args[1]

    def test_an_undeclared_deploy_omits_the_key(self):
        _configure()
        config = configuration.require_config()
        body = self._create_body(
            lambda: deployment.deploy_module_under(dspy.Predict("question -> answer"), None, 300, None, None, config)
        )
        assert "program_id" not in body
        assert "program_signature_hash" not in body

    def test_an_undeclared_bundle_deploy_omits_the_key(self):
        _configure()
        body = self._create_body(
            lambda: deployment.deploy_bundle(
                b"zip", authored.ProgramFacts.minimal(), config=configuration.require_config()
            )
        )
        assert "program_id" not in body
        assert body["source_format"] == "authored"

    def test_a_bundle_deploy_carries_it_too(self):
        _configure(DECLARED)
        body = self._create_body(
            lambda: deployment.deploy_bundle(
                b"zip", authored.ProgramFacts.minimal(), config=configuration.require_config()
            )
        )
        assert body["program_id"] == DECLARED
        assert body["source_format"] == "authored"

    def test_the_create_post_sends_it_over_a_real_client(self):
        _configure(DECLARED)
        sent: list[httpx.Request] = []

        def handle(request: httpx.Request) -> httpx.Response:
            sent.append(request)
            return httpx.Response(400, json={"error": "stop here"})

        real = httpx.Client
        with (
            mock.patch.object(
                deployment.httpx, "Client", lambda **kwargs: real(**kwargs, transport=httpx.MockTransport(handle))
            ),
            pytest.raises(RuntimeError),
        ):
            deployment.deploy_bundle(b"zip", authored.ProgramFacts.minimal(), config=configuration.require_config())
        (create,) = sent
        assert create.url.path == "/api/v1/deployments"
        assert json.loads(create.content)["program_id"] == DECLARED


class TestOptimizeStep:
    def _sent_body(self, **kwargs: Any) -> dict[str, Any]:
        sent: list[httpx.Request] = []

        def handle(request: httpx.Request) -> httpx.Response:
            sent.append(request)
            return httpx.Response(201, json={"optimization_id": "op_0123456789Ab"})

        with httpx.Client(transport=httpx.MockTransport(handle)) as client:
            optimization._initiate_step(client, "http://serve.test", {}, "d_1", "gepa", {}, **kwargs)
        return json.loads(sent[0].content)

    def test_a_declared_id_rides_the_step_body(self):
        assert self._sent_body(program_id=DECLARED)["program_id"] == DECLARED

    def test_an_undeclared_step_omits_the_key(self):
        assert "program_id" not in self._sent_body()

    def test_the_run_on_the_callers_deployment_carries_the_id(self):
        _configure()
        with (
            mock.patch.object(
                optimization, "_initiate_step", autospec=True, return_value={"optimization_id": "op_1"}
            ) as initiate,
            mock.patch.object(optimization, "_upload_bundle", autospec=True),
            mock.patch.object(
                optimization,
                "_poll_until_terminal",
                autospec=True,
                return_value={"best_score": 0.5, "result_deployment_id": "d_result_1"},
            ),
        ):
            optimization._run_optimization(
                configuration.require_config(),
                b"bundle",
                "d_mine",
                optimizer="gepa",
                program_id=DECLARED,
                config={},
                may_author_code=None,
                seed=0,
                poll_interval=0,
                timeout=1,
            )
        sent = [(call.args[3], call.kwargs["program_id"]) for call in initiate.call_args_list]
        assert sent == [("d_mine", DECLARED)]


class TestOptimizeLeavesTheIdToServe:
    """A deployment already names its program, so optimizing one sends no id of its own."""

    def _steps(self) -> mock.MagicMock:
        def metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
            return dspy.Prediction(score=1.0, feedback="")

        with (
            mock.patch.object(optimization.deployment, "deploy_module_under", autospec=True) as deploy,
            mock.patch.object(optimization, "_deployment_signature_facts", autospec=True, return_value=None),
            mock.patch.object(
                optimization, "_run_optimization", autospec=True, return_value=("d_best", 0.9, "op_run")
            ) as steps,
            mock.patch.object(optimization, "_deployed_program", autospec=True),
        ):
            cmpnd.Client(api_key="ct_test", endpoint="http://serve.test").optimize_deployment(
                "d_existing",
                trainset=[],
                valset=[],
                metric=metric,
                reflection_lm="openai/gpt-4o",
                max_metric_calls=10,
            )
        deploy.assert_not_called()
        return steps

    def test_a_deployment_is_optimized_with_no_program_id(self):
        steps = self._steps()
        assert steps.call_args.args[2] == "d_existing"
        assert steps.call_args.kwargs["program_id"] is None

    def test_the_environment_id_a_worker_passes_still_rides_the_first_step(self, monkeypatch):
        monkeypatch.setenv("CMPND_PROGRAM_ID", DECLARED)
        steps = self._steps()
        assert steps.call_args.kwargs["program_id"] == DECLARED
