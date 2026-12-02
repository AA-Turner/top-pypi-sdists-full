"""A deployment's own LM is a binding like any of a run's: ``{model, protocol, sampling}``.

Every LM a hosted call spends becomes one binding value through
``lm_configuration.lm_binding``: the deployment's program LM, each of a run's ``lms``,
and its ``reflection_lm``. The protocol comes from the value's type. A ``cmpnd.SystemOne``
speaks ``system_one``, and so does an LM DSPy itself reads as a System One model, such as
``dspy.LM("typesafe:jev-latest")`` on DSPy 3.5. Everything else speaks
``chat_completions``. The model travels exactly as written.

The deploy tests drive a real ``httpx.Client`` over a capturing ``MockTransport`` and read
the create body the wire carried. The live-module path (``client.deploy_program``) and the
bundle path ``cmpnd deploy`` takes (``authored.prepare_stdin`` then
``deployment.deploy_bundle``) must send the same ``lm`` and write the same manifest
declaration.
"""

from __future__ import annotations

import json
import zipfile
from collections.abc import Iterator
from contextlib import contextmanager
from io import BytesIO
from typing import Any
from unittest import mock

import dspy
import httpx
import pytest

import cmpnd
from cmpnd import authored, configuration, credentials, deployment, optimization, packaging
from cmpnd import lm_configuration as lc

ENDPOINT = "http://serve.test"
JEV = "typesafe:jev-latest"
_SYSTEM_ONE_DECLARATION = {"model": JEV, "protocol": "system_one"}


def _dspy_reads_system_one() -> bool:
    return getattr(dspy.LM(JEV), "supports_decision_requests", False) is True


needs_system_one_lm = pytest.mark.skipif(
    not _dspy_reads_system_one(), reason="this DSPy does not read typesafe:jev-latest as a System One model"
)


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    lc.reset()
    configuration._config = None
    for name in ("CMPND_PROGRAM_ID", "CMPND_API_KEY", "CMPND_ENDPOINT"):
        monkeypatch.delenv(name, raising=False)
    dspy.settings.configure(lm=None)
    yield
    lc.reset()
    configuration._config = None
    dspy.settings.configure(lm=None)


class Serve:
    """Answers the by-name route, captures the deployment create body, and stops there."""

    def __init__(self) -> None:
        self.created: list[dict[str, Any]] = []

    def handler(self, request: httpx.Request) -> httpx.Response:
        if request.url.path.startswith("/api/v1/programs/by-name/"):
            name = request.url.path.rsplit("/", 1)[-1]
            return httpx.Response(201, json={"program_id": "p_NamedProg012", "name": name, "created": True})
        if request.url.path == "/api/v1/deployments" and request.method == "POST":
            self.created.append(json.loads(request.content))
            return httpx.Response(409, json={"error": "stop here"})
        return httpx.Response(400, json={"error": "unexpected"})


@contextmanager
def _over_the_wire() -> Iterator[Serve]:
    serve = Serve()
    real = httpx.Client
    with mock.patch("httpx.Client", lambda **kwargs: real(**kwargs, transport=httpx.MockTransport(serve.handler))):
        yield serve


def _deploy_live(lm: Any) -> dict[str, Any]:
    program = cmpnd.Program("capital-qa", module=dspy.Predict("question -> answer"), lm=lm)
    with _over_the_wire() as serve, pytest.raises(RuntimeError, match="HTTP 409"):
        cmpnd.Client(api_key="ct_test", endpoint=ENDPOINT).deploy_program(program)
    [body] = serve.created
    return body


def _deploy_bundle(prepared: authored.PreparedSource) -> dict[str, Any]:
    config = configuration.Config(api_key="ct_test", endpoint=ENDPOINT)
    with _over_the_wire() as serve, pytest.raises(RuntimeError, match="HTTP 409"):
        deployment.deploy_bundle(prepared.bundle, prepared.facts, program_name="capital-qa", config=config)
    [body] = serve.created
    return body


def _source(lm_expression: str) -> str:
    return f"import dspy\n\nprogram = dspy.Predict('question -> answer')\nprogram.lm = {lm_expression}\n"


def _manifest(zip_bytes: bytes) -> dict[str, Any]:
    with zipfile.ZipFile(BytesIO(zip_bytes)) as archive:
        return json.loads(archive.read("manifest.json"))


_FLAT_FIELDS = {"litellm_model", "temperature", "max_tokens", "thinking_effort"}


class TestTheDeployBodyCarriesTheBinding:
    def test_a_chat_lm_sends_its_model_protocol_and_sampling(self):
        body = _deploy_live(dspy.LM("openai/gpt-4o-mini", temperature=0.2, max_tokens=512, reasoning_effort="low"))
        assert body["lm"] == {
            "model": "openai/gpt-4o-mini",
            "protocol": "chat_completions",
            "sampling": {"temperature": 0.2, "max_tokens": 512, "reasoning_effort": "low"},
        }
        assert not _FLAT_FIELDS & body.keys()

    def test_a_deploy_sends_only_the_sampling_a_deployment_records(self):
        """A deploy's ``lm`` carries temperature, max_tokens and reasoning_effort; serve refuses
        any other key on a deploy's ``lm``, so a run-only key stays off the deploy."""
        body = _deploy_live(dspy.LM("openai/gpt-4o-mini", temperature=0.2, top_p=0.9))
        assert body["lm"]["sampling"] == {"temperature": 0.2}

    def test_a_chat_lm_with_no_sampling_sends_none(self):
        body = _deploy_live(dspy.LM("openai/gpt-4o-mini"))
        assert body["lm"] == {"model": "openai/gpt-4o-mini", "protocol": "chat_completions"}

    @needs_system_one_lm
    def test_a_system_one_lm_sends_its_model_as_written_and_no_sampling(self):
        body = _deploy_live(dspy.LM(JEV, temperature=0.3))
        assert body["lm"] == {"model": JEV, "protocol": "system_one"}
        assert not _FLAT_FIELDS & body.keys()

    def test_the_deploy_credential_stays_top_level(self):
        typesafe = credentials._mint("typesafe", ("system_one",), "https://api.typesafe.ai")
        program = cmpnd.Program("capital-qa", module=dspy.Predict("question -> answer"), lm=dspy.LM("openai/gpt-4o"))
        with _over_the_wire() as serve, pytest.raises(RuntimeError, match="HTTP 409"):
            cmpnd.Client(api_key="ct_test", endpoint=ENDPOINT).deploy_program(program, provider=typesafe)
        [body] = serve.created
        assert body["credential"] == "typesafe"
        assert "credential" not in body["lm"]


class TestTheBundlePathSendsTheSameBinding:
    """``cmpnd deploy <file>`` imports the file in a child and deploys the checked bundle."""

    def test_a_chat_lm(self):
        prepared = authored.prepare_stdin(
            _source("dspy.LM('openai/gpt-4o-mini', temperature=0.2, max_tokens=512, reasoning_effort='low')")
        )
        body = _deploy_bundle(prepared)
        assert body["lm"] == {
            "model": "openai/gpt-4o-mini",
            "protocol": "chat_completions",
            "sampling": {"temperature": 0.2, "max_tokens": 512, "reasoning_effort": "low"},
        }
        assert not _FLAT_FIELDS & body.keys()
        assert "default-lm" not in (_manifest(prepared.bundle).get("lm_capabilities") or {})

    @needs_system_one_lm
    def test_a_system_one_lm(self):
        prepared = authored.prepare_stdin(_source(f"dspy.LM({JEV!r})"))
        body = _deploy_bundle(prepared)
        assert body["lm"] == {"model": JEV, "protocol": "system_one"}
        assert not _FLAT_FIELDS & body.keys()
        assert _manifest(prepared.bundle)["lm_capabilities"] == {"default-lm": _SYSTEM_ONE_DECLARATION}


class TestTheManifestDeclaresASystemOneProgramLM:
    """The kernel builds ``default-lm``'s client from the manifest's declaration."""

    @needs_system_one_lm
    def test_the_live_module_package_declares_it(self):
        with dspy.context(lm=dspy.LM(JEV)):
            zip_bytes = packaging.generate_source_zip(dspy.Predict("question -> answer"), None)
        assert _manifest(zip_bytes)["lm_capabilities"] == {"default-lm": _SYSTEM_ONE_DECLARATION}

    def test_a_chat_lm_declares_nothing(self):
        with dspy.context(lm=dspy.LM("openai/gpt-4o-mini")):
            zip_bytes = packaging.generate_source_zip(dspy.Predict("question -> answer"), None)
        assert not _manifest(zip_bytes).get("lm_capabilities")

    @needs_system_one_lm
    def test_configure_lm_with_parameters_is_refused(self):
        with pytest.raises(lc.LMConfigurationError, match="System One"):
            lc.configure_lm(dspy.LM(JEV), supported_params=["temperature"])
        with pytest.raises(lc.LMConfigurationError, match="System One"):
            lc.configure_lm(dspy.LM(JEV), supported_params=["response_format"], supports_response_schema=True)
        with pytest.raises(lc.LMConfigurationError, match="System One"):
            lc.configure_lm(dspy.LM(JEV), supports_function_calling=True)

    @needs_system_one_lm
    def test_configure_lm_without_parameters_keeps_it_system_one(self):
        lm = dspy.LM(JEV)
        lc.configure_lm(lm)
        assert lc.resolve({"default-lm": lm}) == {"default-lm": _SYSTEM_ONE_DECLARATION}


class TestARunsLMsAreTheSameBinding:
    @needs_system_one_lm
    def test_a_system_one_lm_in_lms(self):
        config: dict[str, Any] = {}
        optimization._lms_config(config, {"judge": dspy.LM(JEV, temperature=0.3)})
        assert config == {"lms": {"judge": {"model": JEV, "protocol": "system_one"}}}

    @needs_system_one_lm
    def test_a_hosted_system_one_lm_names_its_provider(self):
        typesafe = credentials._mint("typesafe", ("system_one",), "https://api.typesafe.ai")
        config: dict[str, Any] = {}
        optimization._lms_config(config, {"judge": cmpnd.HostedLM(dspy.LM(JEV), provider=typesafe)})
        assert config == {"lms": {"judge": {"model": JEV, "protocol": "system_one", "credential": "typesafe"}}}

    @needs_system_one_lm
    def test_its_declaration_reaches_the_bundle(self):
        assert lc.resolve({"judge": dspy.LM(JEV)}) == {"judge": _SYSTEM_ONE_DECLARATION}
        assert lc.resolve({"judge": cmpnd.HostedLM(dspy.LM(JEV))}) == {"judge": _SYSTEM_ONE_DECLARATION}

    def test_a_chat_lm_in_lms_keeps_its_sampling(self):
        config: dict[str, Any] = {}
        optimization._lms_config(config, {"critic": dspy.LM("openai/gpt-4o", temperature=0.5, top_p=0.9)})
        assert config == {
            "lms": {
                "critic": {
                    "model": "openai/gpt-4o",
                    "protocol": "chat_completions",
                    "sampling": {"temperature": 0.5, "top_p": 0.9},
                }
            }
        }


class TestReflectionIsAChatModel:
    @needs_system_one_lm
    @pytest.mark.parametrize("wrap", [lambda lm: lm, cmpnd.HostedLM], ids=["bare", "hosted"])
    def test_a_system_one_reflection_lm_is_refused(self, wrap):
        with pytest.raises(ValueError, match=r"reflection_lm is the chat model .* belongs in lms="):
            optimization._reflection_config({}, wrap(dspy.LM(JEV)))

    def test_a_system_one_binding_is_refused_too(self):
        with pytest.raises(ValueError, match="reflection_lm is the chat model"):
            optimization._reflection_config({}, cmpnd.SystemOne("typesafe/jev-latest"))

    def test_a_chat_reflection_lm_keeps_its_wire_keys(self):
        openai = credentials._mint("openai", ("chat_completions",), "https://api.openai.com/v1")
        config: dict[str, Any] = {}
        optimization._reflection_config(
            config, cmpnd.HostedLM(dspy.LM("openai/gpt-5", temperature=1.0), provider=openai)
        )
        assert config == {
            "reflection_model": "openai/gpt-5",
            "reflection_credential": "openai",
            "reflection_sampling": {"temperature": 1.0},
        }


def test_dspy_34s_typesafe_client_in_lms_is_still_refused():
    """DSPy 3.4's ``TypeSafe`` reports itself a decision client but is no DSPy LM: it
    carries its own key and URL, so the platform has no provider to resolve for it."""
    import dspy.experimental

    type_safe = getattr(dspy.experimental, "TypeSafe", None)
    if type_safe is None:
        pytest.skip("this DSPy has no dspy.experimental.TypeSafe")
    with pytest.raises(ValueError, match=r"cmpnd\.SystemOne"):
        optimization._lms_config({}, {"judge": type_safe(model="jev-latest")})
    with pytest.raises(ValueError, match=r"cmpnd\.SystemOne"):
        optimization._lms_config({}, {"judge": cmpnd.HostedLM(type_safe(model="jev-latest"))})
