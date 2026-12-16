"""``provider=`` and the hosted wrappers: what a deploy and a run tell serve to spend.

A run names one credential for every binding that names none, and a binding names its
own through ``cmpnd.HostedLM`` or ``cmpnd.SystemOne``. The SDK sends names and
protocols. Serve resolves and checks them, and its answer lists each binding's
credential, which the SDK prints. No key travels in any of it.
"""

from __future__ import annotations

import json
import logging
from unittest import mock

import httpx
import pytest

import cmpnd
from cmpnd import credentials, deployment, optimization
from cmpnd import lm_configuration as lc
from cmpnd_ingest.endpoints import Endpoints

from .test_deploy import _CREATE_BODY, _platform, _Script, available_signature
from .test_optimize_reflection_lm import _LM

LUNA = credentials._mint("luna-exec", ("chat_completions", "system_one"), "https://gw.lunaroute.com")
OPENAI = credentials._mint("openai", ("chat_completions",), "https://api.openai.com")


@pytest.fixture(autouse=True)
def _configured():
    lc.reset()
    cmpnd.configuration._configure("ct_test_key", "http://localhost:3000", None, None)
    yield
    cmpnd.configuration._config = None
    lc.reset()


def _client() -> cmpnd.Client:
    return cmpnd.Client(api_key="ct_test_key", endpoint="http://localhost:3000")


def _lms(lms):
    config: dict = {}
    optimization._lms_config(config, lms)
    return config["lms"]


def _reflection(reflection_lm):
    config: dict = {}
    optimization._reflection_config(config, reflection_lm)
    return config


class TestBindingCredentials:
    def test_a_hosted_lm_carries_its_credential_beside_its_model_and_sampling(self):
        lms = _lms({"critic": cmpnd.HostedLM(_LM("openai/gpt-5", max_tokens=4000), provider=OPENAI)})
        assert lms == {
            "critic": {
                "model": "openai/gpt-5",
                "protocol": "chat_completions",
                "credential": "openai",
                "sampling": {"max_tokens": 4000},
            }
        }

    def test_a_hosted_model_name_carries_its_credential(self):
        assert _lms({"critic": cmpnd.HostedLM("openai/gpt-5", provider=OPENAI)}) == {
            "critic": {"model": "openai/gpt-5", "protocol": "chat_completions", "credential": "openai"}
        }

    def test_a_plain_binding_names_no_credential_and_spends_the_runs(self):
        assert "credential" not in _lms({"critic": _LM("openai/gpt-5")})["critic"]

    def test_a_student_and_its_system_one_judge_share_one_credential(self):
        lms = _lms(
            {
                "student-twin": cmpnd.HostedLM("openai/deepseek-4.1-flash", provider=LUNA),
                "judge": cmpnd.SystemOne("lunaroute/djev", provider=LUNA),
            }
        )
        assert {name: (entry["protocol"], entry["credential"]) for name, entry in lms.items()} == {
            "student-twin": ("chat_completions", "luna-exec"),
            "judge": ("system_one", "luna-exec"),
        }

    def test_a_key_inside_a_hosted_lm_stays_on_the_laptop(self):
        """The wrapper says the model runs hosted, so the key it carries for laptop runs is left behind."""
        lm = _LM("openai/gpt-5", api_key="sk-x", api_base="https://gw.example/v1", max_tokens=4000)
        lms = _lms({"critic": cmpnd.HostedLM(lm, provider=OPENAI)})
        assert lms == {
            "critic": {
                "model": "openai/gpt-5",
                "protocol": "chat_completions",
                "credential": "openai",
                "sampling": {"max_tokens": 4000},
            }
        }
        assert "sk-x" not in json.dumps(lms)

    def test_a_key_on_a_plain_lm_is_refused_and_the_refusal_names_the_wrapper(self):
        with pytest.raises(ValueError, match=r"(?s)api_key.*cmpnd\.HostedLM\(lm\)"):
            _lms({"critic": _LM("openai/gpt-5", api_key="sk-x")})

    def test_a_hosted_lm_without_a_credential_spends_the_runs(self):
        lms = _lms({"critic": cmpnd.HostedLM(_LM("openai/gpt-5", api_key="sk-x"))})
        assert lms == {"critic": {"model": "openai/gpt-5", "protocol": "chat_completions"}}
        config = _reflection(cmpnd.HostedLM(_LM("openai/gpt-5", api_key="sk-x")))
        assert config == {"reflection_model": "openai/gpt-5"}

    def test_a_hosted_lm_names_its_credential_with_a_value(self):
        with pytest.raises(TypeError, match=r"client\.get_provider\('openai'\)"):
            cmpnd.HostedLM("openai/gpt-5", provider="openai")  # pyright: ignore[reportArgumentType]

    def test_a_system_one_model_is_not_wrapped_as_a_chat_lm(self):
        with pytest.raises(TypeError, match=r"cmpnd\.SystemOne\(model, provider=\.\.\.\)"):
            cmpnd.HostedLM(cmpnd.SystemOne("typesafe/jev-latest"), provider=LUNA)

    def test_a_declaration_on_the_wrapped_lm_resolves_through_the_wrapper(self):
        lm = _LM("openai/gpt-5")
        lc.configure_lm(lm, supported_params=["response_format"])
        assert lc.resolve({"critic": cmpnd.HostedLM(lm, provider=OPENAI)})["critic"]["supported_params"] == [
            "response_format"
        ]


class TestReflectionCredential:
    def test_a_hosted_reflection_lm_names_the_credential_reflection_spends(self):
        config = _reflection(cmpnd.HostedLM(_LM("openai/gpt-5", max_tokens=32000), provider=OPENAI))
        assert config == {
            "reflection_model": "openai/gpt-5",
            "reflection_credential": "openai",
            "reflection_sampling": {"max_tokens": 32000},
        }

    def test_a_hosted_model_name_for_reflection(self):
        assert _reflection(cmpnd.HostedLM("openai/gpt-5", provider=OPENAI)) == {
            "reflection_model": "openai/gpt-5",
            "reflection_credential": "openai",
        }

    def test_a_keyed_reflection_lm_inside_a_hosted_lm_sends_no_key(self):
        config = _reflection(cmpnd.HostedLM(_LM("openai/gpt-5", api_key="sk-x", max_tokens=32000), provider=OPENAI))
        assert config["reflection_credential"] == "openai"
        assert "sk-x" not in json.dumps(config)

    def test_a_plain_reflection_lm_names_no_credential(self):
        assert "reflection_credential" not in _reflection(_LM("openai/gpt-5"))

    def test_a_system_one_model_cannot_reflect(self):
        with pytest.raises(ValueError, match="reflection_lm"):
            _reflection(cmpnd.SystemOne("typesafe/jev-latest"))


class TestRunCredential:
    def test_the_initiate_body_names_the_run_credential(self):
        sent: list[dict] = []

        def answer(request: httpx.Request) -> httpx.Response:
            sent.append(json.loads(request.read()))
            return httpx.Response(201, json={"optimization_id": "o_1", "status": "awaiting_data"})

        with httpx.Client(transport=httpx.MockTransport(answer)) as client:
            optimization._initiate_step(
                client,
                Endpoints("http://serve.test"),
                {},
                "d_1",
                "gepa",
                {"lms": {}},
                credential_name="luna-exec",
            )
        assert sent[0]["credential"] == "luna-exec"
        assert "api_key" not in json.dumps(sent[0])

    def test_optimize_deployment_sends_its_credential_with_the_run(self, monkeypatch):
        steps = mock.create_autospec(optimization._run_optimization, return_value=("d_best", 0.9, "op_run"))
        monkeypatch.setattr(
            optimization,
            "_deployment_signature_facts",
            mock.create_autospec(optimization._deployment_signature_facts, return_value=None),
        )
        monkeypatch.setattr(optimization, "_run_optimization", steps)
        monkeypatch.setattr(
            optimization, "_deployed_program", mock.create_autospec(optimization._deployed_program, return_value="best")
        )
        dspy = pytest.importorskip("dspy")

        def metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
            return dspy.Prediction(score=1.0, feedback="ok")

        with dspy.context(lm=dspy.LM("openai/deepseek-4.1-flash")):
            _client().optimize_deployment(
                "d_parent",
                trainset=[dspy.Example(question="q", answer="a").with_inputs("question")],
                valset=[dspy.Example(question="q", answer="a").with_inputs("question")],
                metric=metric,
                provider=LUNA,
                reflection_lm=cmpnd.HostedLM("openai/gpt-5", provider=OPENAI),
                lms={"judge": cmpnd.SystemOne("lunaroute/djev")},
                max_metric_calls=10,
            )

        assert steps.call_args.args[2] == "d_parent"
        assert steps.call_args.kwargs["credential_name"] == "luna-exec"
        config = steps.call_args.kwargs["config"]
        assert config["reflection_credential"] == "openai"
        assert config["lms"]["judge"] == {"model": "lunaroute/djev", "protocol": "system_one"}

    def test_one_keyed_lm_serves_the_laptop_and_the_hosted_run(self, monkeypatch):
        """The LM a laptop optimization reflects with goes to the hosted run wrapped, and its key stays here."""
        steps = mock.create_autospec(optimization._run_optimization, return_value=("d_best", 0.9, "op_run"))
        monkeypatch.setattr(
            optimization,
            "_deployment_signature_facts",
            mock.create_autospec(optimization._deployment_signature_facts, return_value=None),
        )
        monkeypatch.setattr(optimization, "_run_optimization", steps)
        monkeypatch.setattr(
            optimization, "_deployed_program", mock.create_autospec(optimization._deployed_program, return_value="best")
        )
        dspy = pytest.importorskip("dspy")
        key = "test-credential-never-export"
        reflection = dspy.LM("openai/gpt-5", api_key=key, api_base="https://gw.example/v1", max_tokens=32000)
        critic = dspy.LM("openai/gpt-5-mini", api_key=key)

        def metric(gold, pred, trace=None, pred_name=None, pred_trace=None, lms=None):
            return dspy.Prediction(score=1.0, feedback="ok")

        _client().optimize_deployment(
            "d_parent",
            trainset=[dspy.Example(question="q", answer="a").with_inputs("question")],
            valset=[dspy.Example(question="q", answer="a").with_inputs("question")],
            metric=metric,
            reflection_lm=cmpnd.HostedLM(reflection),
            lms={"critic": cmpnd.HostedLM(critic, provider=OPENAI)},
            max_metric_calls=10,
        )

        bundle = steps.call_args.args[1]
        config = steps.call_args.kwargs["config"]
        assert key.encode() not in bundle
        assert key not in json.dumps(config)
        assert config["reflection_model"] == "openai/gpt-5"
        assert config["lms"]["critic"]["credential"] == "openai"

    def test_optimize_deployment_refuses_a_credential_named_by_a_string(self):
        with pytest.raises(TypeError, match=r"client\.get_provider\('luna-exec'\)"):
            _client().optimize_deployment(
                "d_parent",
                trainset=[],
                valset=[],
                metric=lambda gold, pred, trace, pred_name, pred_trace: None,
                provider="luna-exec",  # pyright: ignore[reportArgumentType]
            )


class TestResolvedBindings:
    BINDINGS = [
        {
            "binding": "default-lm",
            "protocol": "chat_completions",
            "model": "openai/deepseek-4.1-flash",
            "credential": "luna-exec",
            "api_base": "https://gw.lunaroute.com",
        },
        {
            "binding": "judge",
            "protocol": "system_one",
            "model": "lunaroute/djev",
            "credential": "luna-exec",
            "api_base": "https://gw.lunaroute.com",
        },
        {
            "binding": "default-lm",
            "role": "reflection",
            "protocol": "chat_completions",
            "model": "openai/gpt-5",
            "credential": "openai",
            "api_base": "https://api.openai.com",
            "credential_source": "binding",
        },
    ]

    def test_each_binding_prints_its_protocol_model_and_credential(self, capsys):
        deployment.report_bindings({"bindings": self.BINDINGS}, "deploy", named_credential=False)
        assert capsys.readouterr().err.splitlines() == [
            "deploy: default-lm: chat_completions openai/deepseek-4.1-flash → luna-exec (https://gw.lunaroute.com)",
            "deploy: judge: system_one lunaroute/djev → luna-exec (https://gw.lunaroute.com)",
            "deploy: reflection: chat_completions openai/gpt-5 → openai (https://api.openai.com) "
            "[credential_source=binding]",
        ]

    def test_a_binding_names_the_wire_its_kernel_reported_over_its_declared_protocol(self):
        entry = {**self.BINDINGS[0], "wire": "responses"}
        assert deployment.binding_line(entry) == (
            "default-lm: responses openai/deepseek-4.1-flash → luna-exec (https://gw.lunaroute.com)"
        )

    def test_an_authored_deploy_prints_the_ready_deployments_wire_and_warning(self, capsys, caplog):
        """The line names the wire the deployment's kernel reported, which the deployment
        answers once its source is parsed, rather than the protocol the deploy declared
        from the local DSPy. Serve's warning prints beside it."""
        warning = (
            "DSPy 3.5.0 sends openai/deepseek-4.1-flash over the Responses API, and credential "
            "luna-exec serves chat_completions and system_one, so the deployment's runs fail at "
            "their first model call."
        )
        created = {**_CREATE_BODY, "source_format": "authored", "bindings": self.BINDINGS[:1]}
        ready = {
            "deployment_id": "dep-123",
            "status": "ready",
            "bindings": [{**self.BINDINGS[0], "wire": "responses"}],
            "warnings": [warning],
        }
        script = _Script(
            post=[httpx.Response(201, json=created)],
            get=[httpx.Response(200, json=ready), httpx.Response(200, json=available_signature("dep-123"))],
        )
        with caplog.at_level(logging.WARNING, logger="cmpnd.deployment"), _platform(script):
            deployment.deploy_bundle(
                b"authored-zip",
                deployment.authored.ProgramFacts.minimal(),
                config=cmpnd.configuration.require_config(),
                credential_name="luna-exec",
            )
        lines = [line for line in capsys.readouterr().err.splitlines() if "default-lm" in line]
        assert lines == [
            "deploy: default-lm: responses openai/deepseek-4.1-flash → luna-exec (https://gw.lunaroute.com)"
        ]
        assert [r.getMessage() for r in caplog.records if "Responses API" in r.getMessage()] == [f"deploy: {warning}"]

    def test_a_ready_deployment_without_bindings_prints_the_create_answers(self, capsys):
        """A serve whose deployment answer carries no bindings leaves the line to the create
        answer, which names the protocol the deploy declared."""
        created = {**_CREATE_BODY, "source_format": "authored", "bindings": self.BINDINGS[:1]}
        script = _Script(post=[httpx.Response(201, json=created)])
        with _platform(script):
            deployment.deploy_bundle(
                b"authored-zip",
                deployment.authored.ProgramFacts.minimal(),
                config=cmpnd.configuration.require_config(),
                credential_name="luna-exec",
            )
        assert (
            "deploy: default-lm: chat_completions openai/deepseek-4.1-flash → luna-exec (https://gw.lunaroute.com)"
            in capsys.readouterr().err.splitlines()
        )

    def test_reflection_may_arrive_as_its_binding_name(self):
        entry = {"binding": "reflection", "protocol": "chat_completions", "model": "openai/gpt-5", "credential": "o"}
        assert deployment.binding_line(entry).startswith("reflection: ")

    def test_a_binding_with_no_credential_says_so(self):
        entry = {"binding": "default-lm", "protocol": "chat_completions", "model": "cmpnd-fake/echo"}
        assert deployment.binding_line(entry) == "default-lm: chat_completions cmpnd-fake/echo → no credential"

    def test_an_answer_without_bindings_warns_that_the_server_ignored_a_named_credential(self, caplog):
        with caplog.at_level(logging.WARNING, logger="cmpnd.deployment"):
            deployment.report_bindings({"deployment_id": "d_1"}, "deploy", named_credential=True)
        assert any("ignored the provider=" in record.message for record in caplog.records)

    def test_an_answer_without_bindings_is_quiet_when_the_call_named_no_credential(self, caplog):
        with caplog.at_level(logging.WARNING, logger="cmpnd.deployment"):
            deployment.report_bindings({"deployment_id": "d_1"}, "deploy", named_credential=False)
        assert not caplog.records

    def test_an_authored_deploy_sends_the_credential_and_prints_what_serve_resolved(self, capsys):
        created = {**_CREATE_BODY, "source_format": "authored", "bindings": self.BINDINGS[:1]}
        script = _Script(post=[httpx.Response(201, json=created)])
        with _platform(script):
            deployment.deploy_bundle(
                b"authored-zip",
                deployment.authored.ProgramFacts.minimal(),
                config=cmpnd.configuration.require_config(),
                credential_name="luna-exec",
            )

        [create] = script.sent("POST")
        body = json.loads(create.content)
        assert body["credential"] == "luna-exec"
        assert not {"lm_api_key", "lm_api_host"} & set(body)
        assert "luna-exec (https://gw.lunaroute.com)" in capsys.readouterr().err
