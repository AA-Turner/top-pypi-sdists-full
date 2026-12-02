"""cmpnd.Client.run_deployment returns a Prediction while using durable deployment runs."""

from __future__ import annotations

import json
from collections.abc import Callable

import httpx
import pytest
from dspy.primitives.prediction import Prediction

import cmpnd
from cmpnd import configuration, execution
from cmpnd.deployment_metadata import DeploymentSignatureResponse
from tests._deployment_signature_helpers import available_signature, known_metadata

RUN_ID = "dr_RUNIDENTITY1"


@pytest.fixture(autouse=True)
def _no_global_configuration():
    """A run uses only its client's account, so no test configures the SDK globally."""
    configuration._config = None
    yield
    configuration._config = None


def _client() -> cmpnd.Client:
    return cmpnd.Client(api_key="ct_test_key", endpoint="https://example.test")


def _transport(monkeypatch: pytest.MonkeyPatch, handler: Callable[[httpx.Request], httpx.Response]) -> None:
    original = httpx.Client
    monkeypatch.setattr(
        httpx,
        "Client",
        lambda *args, **kwargs: original(*args, transport=httpx.MockTransport(handler), **kwargs),
    )


def _run(status: str, result: object) -> dict:
    return {
        "deployment_run_id": RUN_ID,
        "deployment_id": "d_ready",
        "status": status,
        "status_url": f"/api/v1/deployments/runs/{RUN_ID}",
        "result_url": f"/api/v1/deployments/runs/{RUN_ID}/result",
        "result_available": True,
        "result": result,
    }


def test_execute_returns_prediction_and_keeps_inputs_and_labels_separate(monkeypatch: pytest.MonkeyPatch):
    seen = []

    def answer(req):
        seen.append(req)
        return httpx.Response(200, json=_run("completed", {"output": {"answer": "4"}}), request=req)

    _transport(monkeypatch, answer)
    result = _client().run_deployment("d_ready", question="2+2?", metadata={"source": "test"}, tags={"kind": "smoke"})
    assert isinstance(result, Prediction) and result.answer == "4"
    assert _client().deployment_run_id(result) == RUN_ID
    assert len(seen) == 1
    assert seen[0].url.path == "/api/v1/deployments/d_ready/runs"
    assert seen[0].headers["Prefer"] == "wait=5"
    assert json.loads(seen[0].content) == {
        "inputs": {"question": "2+2?"},
        "metadata": {"source": "test"},
        "tags": {"kind": "smoke"},
    }


def test_execute_sends_selectors_beside_inputs(monkeypatch: pytest.MonkeyPatch):
    seen: list[httpx.Request] = []

    def answer(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        return httpx.Response(200, json=_run("completed", {"output": {"answer": "4"}}), request=req)

    _transport(monkeypatch, answer)
    lm = {"model": "openai/gpt-4o-mini"}
    _client().run_deployment("d_ready", entrypoint="answer", lm=lm, question="2+2?", tags={"kind": "smoke"})
    assert json.loads(seen[0].content) == {
        "inputs": {"question": "2+2?"},
        "program_name": "answer",
        "lm": lm,
        "tags": {"kind": "smoke"},
    }


@pytest.mark.parametrize("name", ["deployment_run_id", "deployment_id", "lms", "tool_access", "egress"])
def test_execute_refuses_serve_owned_inputs_without_a_request(monkeypatch: pytest.MonkeyPatch, name: str):
    seen: list[httpx.Request] = []
    _transport(monkeypatch, lambda req: seen.append(req) or httpx.Response(500, request=req))
    with pytest.raises(TypeError, match=name):
        _client().run_deployment("d_ready", question="hi", **{name: "caller value"})
    assert seen == []


@pytest.mark.parametrize(("kwargs", "named"), [({"entrypoint": 7}, "entrypoint"), ({"lm": "openai/gpt-4o-mini"}, "lm")])
def test_execute_refuses_mistyped_selectors(kwargs, named):
    with pytest.raises(TypeError, match=named):
        _client().run_deployment("d_ready", **kwargs)


@pytest.mark.parametrize("method", ["run_deployment", "submit_deployment_run"])
def test_the_retired_program_name_selector_is_refused_without_a_request(monkeypatch: pytest.MonkeyPatch, method):
    seen: list[httpx.Request] = []
    _transport(monkeypatch, lambda req: seen.append(req) or httpx.Response(500, request=req))
    with pytest.raises(TypeError, match="entrypoint="):
        if method == "run_deployment":
            _client().run_deployment("d_ready", question="hi", program_name="answer")
        else:
            _client().submit_deployment_run("d_ready", {"question": "hi", "program_name": "answer"})
    assert seen == []


def test_a_run_uses_the_clients_account_and_not_the_global_one(monkeypatch: pytest.MonkeyPatch):
    configuration.configure(api_key="ct_global", endpoint="https://global.test")
    seen: list[httpx.Request] = []

    def answer(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        return httpx.Response(200, json=_run("completed", {"output": {"answer": "4"}}), request=req)

    _transport(monkeypatch, answer)
    _client().run_deployment("d_ready", question="2+2?")
    assert {(req.url.host, req.headers["X-API-Key"]) for req in seen} == {("example.test", "ct_test_key")}


def test_a_closed_client_is_refused():
    client = _client()
    client.close()
    with pytest.raises(RuntimeError, match="closed"):
        client.run_deployment("d_ready", question="hi")


@pytest.mark.parametrize("timeout", [0, -1, float("nan"), float("inf"), True, "30"])
def test_execute_refuses_a_timeout_that_is_not_a_positive_number(timeout):
    with pytest.raises(TypeError, match="timeout"):
        _client().run_deployment("d_ready", timeout=timeout)


def test_execute_without_a_local_limit_still_asks_for_the_full_server_wait(monkeypatch: pytest.MonkeyPatch):
    seen: list[httpx.Request] = []

    def answer(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        return httpx.Response(200, json=_run("completed", {"output": {"answer": "ok"}}), request=req)

    _transport(monkeypatch, answer)
    assert _client().run_deployment("d_ready", timeout=None, question="hi").answer == "ok"
    assert seen[0].headers["Prefer"] == "wait=5"
    assert seen[0].extensions["timeout"]["read"] > 5


def test_execute_reports_an_unsupported_server_without_a_second_route(monkeypatch: pytest.MonkeyPatch):
    posts: list[httpx.Request] = []

    def answer(req: httpx.Request) -> httpx.Response:
        posts.append(req)
        return httpx.Response(404, json={"error": "not found"}, request=req)

    _transport(monkeypatch, answer)
    with pytest.raises(httpx.HTTPStatusError, match="Deployment d_ready was not found") as caught:
        _client().run_deployment("d_ready", question="hi")
    assert caught.value.response.status_code == 404
    assert "No run was submitted" in str(caught.value)
    assert [(req.method, req.url.path) for req in posts] == [("POST", "/api/v1/deployments/d_ready/runs")]


def test_execute_raises_a_refused_submission_with_its_response(monkeypatch: pytest.MonkeyPatch):
    _transport(monkeypatch, lambda req: httpx.Response(403, json={"error": "missing scope"}, request=req))
    with pytest.raises(httpx.HTTPStatusError, match="missing scope") as caught:
        _client().run_deployment("d_ready")
    assert caught.value.response.status_code == 403
    assert _client().deployment_run_id(caught.value) is None


def test_execute_unprocessable_submission_keeps_its_runtime_error_message(monkeypatch: pytest.MonkeyPatch):
    _transport(monkeypatch, lambda req: httpx.Response(422, json={"error": "inputs are invalid"}, request=req))
    with pytest.raises(RuntimeError, match="^inputs are invalid$") as caught:
        _client().run_deployment("d_ready")
    assert isinstance(caught.value, httpx.HTTPStatusError)
    assert caught.value.response.status_code == 422


@pytest.mark.parametrize("status", [None, 502, 503, 504])
def test_execute_reports_uncertain_submission_with_its_status(monkeypatch: pytest.MonkeyPatch, status: int | None):
    posts: list[httpx.Request] = []

    def answer(req: httpx.Request) -> httpx.Response:
        posts.append(req)
        if status is None:
            raise httpx.ReadTimeout("reply lost", request=req)
        return httpx.Response(status, json={"error": "acceptance uncertain"}, request=req)

    _transport(monkeypatch, answer)
    with pytest.raises(cmpnd.RunSubmissionUncertain, match="runs list --deployment d_ready") as caught:
        _client().run_deployment("d_ready", question="hi")
    assert caught.value.status_code == status
    assert _client().deployment_run_id(caught.value) is None
    assert len(posts) == 1


def test_interrupt_before_acceptance_reports_uncertainty(monkeypatch: pytest.MonkeyPatch, capsys):
    def answer(req: httpx.Request) -> httpx.Response:
        raise KeyboardInterrupt

    _transport(monkeypatch, answer)
    with pytest.raises(KeyboardInterrupt):
        _client().run_deployment("d_ready", question="hi")
    err = capsys.readouterr().err
    assert "uncertain" in err and "cmpnd deployments runs list --deployment d_ready" in err


def test_interrupt_after_acceptance_reports_the_run(monkeypatch: pytest.MonkeyPatch, capsys):
    from cmpnd import deployment_runs

    def answer(req: httpx.Request) -> httpx.Response:
        return httpx.Response(202, json=_run("queued", None), request=req)

    def interrupted(_: float) -> None:
        raise KeyboardInterrupt

    _transport(monkeypatch, answer)
    monkeypatch.setattr(deployment_runs, "_sleep", interrupted)
    with pytest.raises(KeyboardInterrupt):
        _client().run_deployment("d_ready", question="hi")
    assert f"cmpnd deployments runs wait {RUN_ID}" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("kwargs", "name"),
    [
        ({"metadata": ["wrong"]}, "metadata"),
        ({"metadata": {"n": 1}}, "metadata"),
        ({"metadata": {1: "v"}}, "metadata"),
        ({"tags": "wrong"}, "tags"),
        ({"tags": {"n": 1}}, "tags"),
    ],
)
def test_execute_refuses_invalid_trace_labels_before_submission(kwargs, name):
    with pytest.raises(TypeError, match=name):
        _client().run_deployment("d_ready", **kwargs)


def test_execute_preacceptance_refusal_has_no_run_id(monkeypatch: pytest.MonkeyPatch):
    _transport(monkeypatch, lambda req: httpx.Response(409, json={"error": "deployment is not ready"}, request=req))
    with pytest.raises(RuntimeError, match="^Deployment d_ready is not ready$") as caught:
        _client().run_deployment("d_ready")
    assert isinstance(caught.value, httpx.HTTPStatusError)
    assert caught.value.response.status_code == 409
    assert _client().deployment_run_id(caught.value) is None


@pytest.mark.parametrize("retryable", [False, True])
def test_execute_stored_failure_preserves_run_id_and_provider_type(monkeypatch: pytest.MonkeyPatch, retryable: bool):
    failure = {"error": {"type": "EgressFailed", "message": "provider failed"}, "execution_status": 503}
    if retryable:
        failure.update(retryable=True, failure={"domain": "provider", "upstream_status": 503, "attempts": 3})
    _transport(monkeypatch, lambda req: httpx.Response(200, json=_run("failed", failure), request=req))
    with pytest.raises(cmpnd.RunFailed) as caught:
        _client().run_deployment("d_ready")
    assert _client().deployment_run_id(caught.value) == RUN_ID
    if retryable:
        assert isinstance(caught.value, execution.RetryableProviderError)
        assert caught.value.provider_status == 503
        assert caught.value.attempts == 3
    else:
        assert type(caught.value) is cmpnd.RunFailed


OUTAGE = (
    "the provider at gw.lunaroute.com was unavailable: 3 attempt(s) over 3m1.367s; "
    "its last answer was 503: backend unavailable"
)


def test_a_provider_outage_reads_as_the_providers_and_names_no_platform_status(monkeypatch: pytest.MonkeyPatch):
    failure = {
        "error": {"type": "ProviderUnavailable", "message": OUTAGE},
        "execution_status": 500,
        "retryable": True,
        "retry_after": 120,
        "failure": {"domain": "provider", "class": "provider_unavailable", "upstream_status": 503, "attempts": 3},
    }
    _transport(monkeypatch, lambda req: httpx.Response(200, json=_run("failed", failure), request=req))
    with pytest.raises(execution.RetryableProviderError) as caught:
        _client().run_deployment("d_ready")
    assert str(caught.value) == f"Deployment run {RUN_ID} failed: {OUTAGE}"
    # The status stays on the exception for a caller that reads it.
    assert caught.value.execution_status == 500
    assert (caught.value.provider_status, caught.value.attempts, caught.value.retry_after) == (503, 3, 120)


def test_a_failure_that_is_not_the_providers_keeps_its_status(monkeypatch: pytest.MonkeyPatch):
    failure = {"error": {"type": "RunFailed", "message": "KeyError: 'answer'"}, "execution_status": 500}
    _transport(monkeypatch, lambda req: httpx.Response(200, json=_run("failed", failure), request=req))
    with pytest.raises(cmpnd.RunFailed) as caught:
        _client().run_deployment("d_ready")
    assert str(caught.value) == f"Deployment run {RUN_ID} failed: KeyError: 'answer'"
    assert caught.value.execution_status == 500


class TestDeployedProgram:
    def test_identity_and_repr(self):
        deployed = execution.DeployedProgram("d_ready")
        assert deployed.deployment_id == "d_ready"
        assert str(deployed) == "d_ready"
        assert repr(deployed) == "DeployedProgram('d_ready')"

    def test_available_signature_populates_rich_authoritative_metadata(self):
        response = DeploymentSignatureResponse.from_dict(available_signature("d_ready"))
        deployed = execution.DeployedProgram("d_ready", deployment_signature=response)
        assert deployed.deployment_signature == response
        assert deployed.artifact_metadata == response.metadata
        assert deployed.input_fields == ["question"]
        assert deployed.output_fields == ["answer"]
        assert deployed.signature_name == "Answer"
        assert deployed.module_class == "Program"

    def test_field_types_are_the_recorded_annotations(self):
        metadata = known_metadata(
            inputs=[
                {"name": "claim", "annotation": "Claim", "schema": {"$ref": "#/$defs/Claim"}},
                {"name": "mode", "annotation": "Literal['fast', 'slow']", "schema": {"enum": ["fast", "slow"]}},
            ]
        )
        metadata["interface"]["definitions"] = {"Claim": {"type": "object"}}
        response = DeploymentSignatureResponse.from_dict(available_signature("d_ready", metadata=metadata))
        deployed = execution.DeployedProgram("d_ready", deployment_signature=response)
        assert deployed.input_field_types == ["Claim", "Literal['fast', 'slow']"]
        assert deployed.output_field_types == ["str"]
        assert "claim: Claim, mode: Literal['fast', 'slow'] -> answer: str" in (deployed.__doc__ or "")

    def test_known_empty_signature_is_distinct_from_unknown(self):
        empty_metadata = known_metadata(inputs=[])
        empty_metadata["interface"]["outputs"] = []
        known_empty = execution.DeployedProgram(
            "d_empty",
            deployment_signature=DeploymentSignatureResponse.from_dict(
                available_signature("d_empty", metadata=empty_metadata)
            ),
        )
        unknown_metadata = known_metadata()
        unknown_metadata["interface"] = {"status": "unknown", "provenance": "preserved", "reason": "code_changed"}
        unknown = execution.DeployedProgram(
            "d_unknown",
            deployment_signature=DeploymentSignatureResponse.from_dict(
                available_signature("d_unknown", metadata=unknown_metadata)
            ),
        )
        assert known_empty.input_fields == [] and known_empty.output_fields == []
        assert unknown.input_fields is None and unknown.output_fields is None

    def test_unavailable_signature_keeps_reason(self):
        response = DeploymentSignatureResponse.from_dict(
            {
                "status": "unavailable",
                "deployment_id": "d_unavailable",
                "litellm_model": None,
                "reason": "not_inspected",
            }
        )
        deployed = execution.DeployedProgram("d_unavailable", deployment_signature=response)
        assert deployed.artifact_metadata is None
        assert deployed.metadata_unavailable_reason == "not_inspected"

    @pytest.mark.parametrize("field_name", ["class", "user-name"])
    def test_non_python_field_names_preserve_metadata_and_execute(self, monkeypatch, field_name):
        metadata = known_metadata(inputs=[{"name": field_name, "annotation": "str", "schema": {"type": "string"}}])
        response = DeploymentSignatureResponse.from_dict(available_signature("d_ready", metadata=metadata))
        _transport(
            monkeypatch,
            lambda req: httpx.Response(200, json=_run("completed", {"output": {"answer": "ok"}}), request=req),
        )
        deployed = execution.DeployedProgram("d_ready", deployment_signature=response)
        result = _client().run_deployment(deployed, **{field_name: "value"})
        assert deployed.input_fields == [field_name]
        assert result.answer == "ok"

    def test_calling_it_directly_is_refused_and_names_the_client(self):
        deployed = execution.DeployedProgram("d_ready", input_fields=["question"])
        with pytest.raises(TypeError, match=r"not callable: run it with cmpnd\.Client\(\)\.run_deployment\('d_ready'"):
            deployed(question="hi")

    def test_a_run_forwards_labels(self, monkeypatch):
        seen = []

        def answer(req):
            seen.append(req)
            return httpx.Response(200, json=_run("completed", {"output": {"answer": "ok"}}), request=req)

        _transport(monkeypatch, answer)
        deployed = execution.DeployedProgram("d_ready", input_fields=["question"])
        assert _client().run_deployment(deployed, question="hi", metadata={"k": "v"}, tags={"t": "1"}).answer == "ok"
        assert json.loads(seen[0].content)["metadata"] == {"k": "v"}
        assert json.loads(seen[0].content)["tags"] == {"t": "1"}

    def test_a_run_sends_selectors_beside_inputs(self, monkeypatch):
        seen = []

        def answer(req):
            seen.append(req)
            return httpx.Response(200, json=_run("completed", {"output": {"answer": "ok"}}), request=req)

        _transport(monkeypatch, answer)
        deployed = execution.DeployedProgram("d_ready", input_fields=["question"])
        _client().run_deployment(deployed, question="hi", entrypoint="answer", lm={"model": "openai/gpt-4o-mini"})
        assert json.loads(seen[0].content) == {
            "inputs": {"question": "hi"},
            "program_name": "answer",
            "lm": {"model": "openai/gpt-4o-mini"},
        }


def test_execute_sends_the_runs_labels_beside_the_inputs(monkeypatch: pytest.MonkeyPatch):
    seen: list[httpx.Request] = []

    def answer(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        return httpx.Response(200, json=_run("completed", {"output": {"answer": "4"}}), request=req)

    _transport(monkeypatch, answer)
    result = _client().run_deployment("d_ready", question="2+2?", labels={"env": "prod", "teams": ["a", "b"]})
    assert result.answer == "4"
    assert json.loads(seen[0].content) == {
        "inputs": {"question": "2+2?"},
        "labels": {"env": "prod", "teams": ["a", "b"]},
    }
    _client().submit_deployment_run("d_ready", {"question": "hi"}, labels={"env": "canary"})
    assert json.loads(seen[1].content) == {"inputs": {"question": "hi"}, "labels": {"env": "canary"}}


@pytest.mark.parametrize(
    ("labels", "message"),
    [
        ({"cmpnd.optimization.phase": "rollout"}, r"reserved cmpnd\.\*"),
        ({"dspy.version": "3"}, r"reserved dspy\.\*"),
        ({"env": 1}, "string or a list of strings"),
        ({"env": "x" * 257}, "257 bytes"),
    ],
)
def test_execute_refuses_bad_labels_before_sending(monkeypatch: pytest.MonkeyPatch, labels: dict, message: str):
    seen: list[httpx.Request] = []

    def answer(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        return httpx.Response(200, json=_run("completed", {"output": {}}), request=req)

    _transport(monkeypatch, answer)
    with pytest.raises(ValueError, match=message):
        _client().run_deployment("d_ready", question="hi", labels=labels)
    with pytest.raises(ValueError, match=message):
        _client().submit_deployment_run("d_ready", {"question": "hi"}, labels=labels)
    assert seen == []


@pytest.mark.parametrize("argument", ["metadata", "tags"])
@pytest.mark.parametrize(
    ("entries", "message"),
    [
        ({"cmpnd.x": "v"}, r"label key 'cmpnd\.x' is in the reserved cmpnd\.\* namespace"),
        ({"dspy.module_class": "Fake"}, r"reserved dspy\.\* namespace"),
        ({"optimization_phase": "rollout"}, "names the optimization phase"),
        ({"m300": "v" * 300}, "label 'm300' holds a value of 300 bytes, past the 256-byte cap"),
        ({"a=b": "v"}, "label key 'a=b' must not contain '='"),
        ({"k" * 129: "v"}, "must be 1 to 128 bytes, got 129"),
    ],
)
def test_a_metadata_or_tag_entry_that_cannot_be_a_label_is_refused_before_sending(
    monkeypatch: pytest.MonkeyPatch, argument: str, entries: dict, message: str
):
    # The run's traces carry its metadata and tags only as labels, folded where the
    # run executes, so an entry that cannot be one would vanish there unannounced.
    seen: list[httpx.Request] = []

    def answer(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        return httpx.Response(200, json=_run("completed", {"output": {}}), request=req)

    _transport(monkeypatch, answer)
    entries = {"ok": "v", **entries}
    with pytest.raises(ValueError, match=rf"^{argument}: .*{message}"):
        _client().run_deployment("d_ready", question="hi", **{argument: entries})
    with pytest.raises(ValueError, match=rf"^{argument}: .*{message}"):
        _client().submit_deployment_run("d_ready", {"question": "hi"}, **{argument: entries})
    assert seen == []


def test_metadata_tags_and_labels_past_the_key_cap_together_are_refused(monkeypatch: pytest.MonkeyPatch):
    seen: list[httpx.Request] = []

    def answer(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        return httpx.Response(200, json=_run("completed", {"output": {}}), request=req)

    _transport(monkeypatch, answer)
    metadata = {f"m{i:03d}": "v" for i in range(52)}
    tags = {f"t{i:03d}": "v" for i in range(52)}
    labels = {f"l{i:03d}": "v" for i in range(9)}
    with pytest.raises(ValueError, match="name 113 distinct keys together; a user sets at most 112"):
        _client().run_deployment("d_ready", question="hi", metadata=metadata, tags=tags, labels=labels)
    # A key the three share counts once, as the labels it becomes.
    assert seen == []
    labels = {"m000": "v", **{f"l{i:03d}": "v" for i in range(8)}}
    _client().run_deployment("d_ready", question="hi", metadata=metadata, tags=tags, labels=labels)
    assert len(seen) == 1
