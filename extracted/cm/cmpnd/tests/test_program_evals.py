"""Platform evals from Python: what ``push_eval``, ``run_eval`` and ``cancel_eval`` send and refuse.

Every test drives a real ``httpx.Client`` over an ``httpx.MockTransport``, so what is
asserted is the request serve receives.
"""

from __future__ import annotations

import io
import json
import zipfile
from typing import Any

import httpx
import pytest

dspy = pytest.importorskip("dspy")

import cmpnd  # noqa: E402
from cmpnd import _http, optimization, program_evals  # noqa: E402

ENDPOINT = "http://serve.test"
PROGRAM = "p_0123456789Ab"
CREATE = f"/api/v1/programs/{PROGRAM}/program-evals"
BUNDLE = "/api/v1/program-evals/pe_1/bundle"


def exact(example, pred):
    return float(example.answer == pred.answer)


def graded(example, pred, lms=None):
    return 1.0


def with_kwargs(example, pred, **kwargs):
    return 1.0


def one_argument(example):
    return 1.0


class Serve:
    def __init__(self, create: httpx.Response | None = None) -> None:
        self.requests: list[httpx.Request] = []
        self.create = create
        self.upload: httpx.Response | None = None

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        path = request.url.path
        if request.method == "POST" and path == CREATE:
            return self.create or httpx.Response(
                201,
                json={
                    "id": "pe_1",
                    "name": "smoke",
                    "upload_url": f"{ENDPOINT}{BUNDLE}",
                    "upload_method": "PUT",
                },
            )
        if request.method == "PUT" and path == BUNDLE:
            return self.upload or httpx.Response(204)
        if request.method == "GET" and path == CREATE:
            return httpx.Response(
                200, json={"program_evals": [{"id": "pe_1", "name": "smoke", "example_count": 2, "judges": {}}]}
            )
        if request.method == "GET" and path == "/api/v1/eval-runs/er_1":
            body = {
                "eval_run_id": "er_1",
                "program_eval": "smoke",
                "deployment_id": "d_main00000001",
                "status": "completed",
                "scored": 2,
                "total": 2,
                "score": 0.5,
                "error": None,
            }
            return httpx.Response(200, json=body)
        if request.method == "POST" and path == "/api/v1/deployments/d_main00000001/program-evals/smoke/runs":
            if json.loads(request.content or b"{}").get("program_id") not in (None, PROGRAM):
                return httpx.Response(
                    409,
                    json={
                        "error": "deployment d_main00000001 is not a version of program p_other",
                        "error_code": "eval_of_another_program",
                    },
                )
            return httpx.Response(201, json={"eval_run_id": "er_1", "status": "running"})
        if request.method == "POST" and path == "/api/v1/deployments/d_other0000001/program-evals/smoke/runs":
            return httpx.Response(
                409,
                json={
                    "error": f"deployment d_other0000001 is not a version of program {PROGRAM}",
                    "error_code": "eval_of_another_program",
                },
            )
        if request.method == "POST" and path == "/api/v1/eval-runs/er_1/cancel":
            return httpx.Response(200, json={"eval_run_id": "er_1", "status": "cancelled"})
        if path == "/api/v1/deployments/d_main00000001":
            return httpx.Response(200, json={"deployment_id": "d_main00000001", "program_id": PROGRAM})
        if path == "/api/v1/deployments/d_other0000001":
            return httpx.Response(200, json={"deployment_id": "d_other0000001", "program_id": "p_other0000001"})
        if path == "/api/v1/programs/by-name/trend":
            return httpx.Response(200, json={"program_id": PROGRAM, "name": "trend"})
        if path == f"/api/v1/programs/{PROGRAM}/tags":
            tags = [{"name": "canary", "deployment_id": "d_main00000001", "is_default": True}]
            return httpx.Response(200, json={"program_id": PROGRAM, "tags": tags})
        return httpx.Response(404, json={"error": "not found"})

    def sent(self, method: str, path: str) -> httpx.Request:
        (request,) = [r for r in self.requests if (r.method, r.url.path) == (method, path)]
        return request


@pytest.fixture(autouse=True)
def no_default_lm():
    """Each test states the default LM it wants, whatever an earlier test configured."""
    with dspy.context(lm=None):
        yield


@pytest.fixture
def serve(monkeypatch: pytest.MonkeyPatch) -> Serve:
    answer = Serve()
    real = _http.new_client
    monkeypatch.setattr(_http, "new_client", lambda **kwargs: real(transport=httpx.MockTransport(answer), **kwargs))
    return answer


def _client() -> cmpnd.Client:
    return cmpnd.Client(api_key="ct_test_key", endpoint=ENDPOINT)


def _rows() -> list[Any]:
    return [
        dspy.Example(question="a", answer="1").with_inputs("question"),
        dspy.Example(question="b", answer="2").with_inputs("question"),
    ]


def _evaluate(devset: Any = None, metric: Any = exact) -> Any:
    return dspy.Evaluate(devset=_rows() if devset is None else devset, metric=metric, display_progress=False)


def _push(evaluate: Any = None, **kwargs: Any) -> Any:
    return _client().push_eval(PROGRAM, "smoke", evaluate or _evaluate(), **kwargs)


def _judges(serve: Serve) -> dict[str, Any]:
    return json.loads(serve.sent("POST", CREATE).content)["judges"]


def test_push_sends_metadata_then_the_raw_bundle(serve: Serve) -> None:
    result = _push()

    assert result.id == "pe_1"
    assert [(r.method, r.url.path) for r in serve.requests] == [("POST", CREATE), ("PUT", BUNDLE)]
    body = json.loads(serve.requests[0].content)
    assert body["name"] == "smoke"
    assert body["example_count"] == 2
    assert body["input_fields"] == ["question"]
    assert body["label_fields"] == ["answer"]
    assert "failure_score" in body
    upload = serve.requests[1]
    assert upload.headers["content-type"] == "application/zip"
    with zipfile.ZipFile(io.BytesIO(upload.content)) as bundle:
        assert sorted(bundle.namelist()) == ["devset.ndjson", "metric.py"]
        rows = [json.loads(line) for line in bundle.read("devset.ndjson").decode().splitlines()]
        assert rows[0] == {"inputs": {"question": "a"}, "labels": {"answer": "1"}}
        assert "__cmpnd_metric__" in bundle.read("metric.py").decode()


def test_push_records_the_configured_default_lm_as_judge_lm(serve: Serve) -> None:
    with dspy.context(lm=dspy.LM("openai/gpt-6-luna")):
        _push()

    assert _judges(serve)["judge-lm"]["model"] == "openai/gpt-6-luna"


def test_push_prints_each_judge(serve: Serve, capsys: pytest.CaptureFixture[str]) -> None:
    with dspy.context(lm=dspy.LM("openai/gpt-6-luna")):
        _push()

    captured = capsys.readouterr()
    assert "openai/gpt-6-luna" in captured.out + captured.err


def test_push_records_two_named_judges(serve: Serve) -> None:
    lms = {"jev": cmpnd.SystemOne("lunaroute/djev"), "grader": dspy.LM("openai/gpt-6-luna")}
    with dspy.context(lm=dspy.LM("openai/gpt-6-luna")):
        _push(_evaluate(metric=graded), lms=lms)

    judges = _judges(serve)
    assert judges["jev"]["protocol"] == "system_one"
    assert judges["grader"]["protocol"] == "chat_completions"
    assert "judge-lm" in judges


def _metric_source(serve: Serve) -> str:
    with zipfile.ZipFile(io.BytesIO(serve.sent("PUT", BUNDLE).content)) as bundle:
        return bundle.read("metric.py").decode()


def test_push_restores_a_system_one_judges_declaration_in_the_metric(serve: Serve) -> None:
    from cmpnd import lm_configuration

    lms = {"jev": cmpnd.SystemOne("lunaroute/djev"), "grader": dspy.LM("openai/gpt-6-luna")}
    _push(_evaluate(metric=graded), lms=lms)

    source = _metric_source(serve)
    lm_configuration.reset()
    try:
        exec(compile(source, "metric.py", "exec"), {"__name__": "cmpnd_metric"})
        declarations = lm_configuration.resolve({"jev": "lunaroute/djev"}, require_all=False)
    finally:
        lm_configuration.reset()
    assert declarations["jev"] == {"model": "lunaroute/djev", "protocol": "system_one"}


def test_push_of_chat_judges_adds_no_declarations_to_the_metric(serve: Serve) -> None:
    _push(_evaluate(metric=graded), lms={"grader": dspy.LM("openai/gpt-6-luna")})

    assert "_restore_lms" not in _metric_source(serve)


def test_push_sends_no_credential(serve: Serve) -> None:
    with pytest.raises(ValueError, match="grader"):
        _push(_evaluate(metric=graded), lms={"grader": dspy.LM("openai/gpt-6-luna", api_key="sk-secret")})

    assert serve.requests == []


def test_push_refuses_rows_without_with_inputs(serve: Serve) -> None:
    with pytest.raises(ValueError, match="states no input fields"):
        _push(_evaluate([dspy.Example(question="a", answer="1")]))

    assert serve.requests == []


def test_push_refuses_rows_with_different_input_sets(serve: Serve) -> None:
    rows = [
        dspy.Example(question="a", answer="1").with_inputs("question"),
        dspy.Example(question="b", answer="2").with_inputs("answer"),
    ]
    with pytest.raises(ValueError, match="different input fields"):
        _push(_evaluate(rows))

    assert serve.requests == []


def test_push_refuses_an_empty_devset(serve: Serve) -> None:
    with pytest.raises(ValueError, match="empty devset"):
        _push(_evaluate([]))

    assert serve.requests == []


def _wide(text_bytes: int) -> Any:
    return dspy.Example(question="x" * text_bytes, answer="4").with_inputs("question")


def test_a_row_is_measured_as_the_optimizer_holds_it() -> None:
    row = {"inputs": {"q": "a<b & c>d"}, "labels": {"a": "é"}}
    held = program_evals.held_bytes([row])
    go_json = '{"inputs":{"q":"a\\u003cb \\u0026 c\\u003ed"},"labels":{"a":"é"}}'
    assert held == len(go_json.encode()) + program_evals.EXAMPLE_OVERHEAD_BYTES


def test_push_refuses_a_devset_over_the_dataset_allowance_before_sending_anything(serve: Serve) -> None:
    example = _wide(1000)
    per_row = program_evals.held_bytes(optimization._split_rows([example], "devset", None, argument=False))
    rows = program_evals.DATASET_ALLOWANCE_BYTES // per_row + 1

    with pytest.raises(ValueError) as refused:
        _push(_evaluate([example] * rows))

    message = str(refused.value)
    assert f"takes {rows * per_row:,} bytes" in message
    assert "16 MiB" in message
    assert "Push a sample of the devset, or split it into several evals." in message
    assert serve.requests == []


def test_push_accepts_a_devset_that_fits_the_dataset_allowance(serve: Serve) -> None:
    example = _wide(1000)
    per_row = program_evals.held_bytes(optimization._split_rows([example], "devset", None, argument=False))
    rows = program_evals.DATASET_ALLOWANCE_BYTES // per_row - 1

    pushed = _push(_evaluate([example] * rows))

    assert pushed.example_count == rows


def test_push_refuses_a_missing_metric(serve: Serve) -> None:
    with pytest.raises(ValueError, match="no metric"):
        _push(_evaluate(metric=None))

    assert serve.requests == []


def test_push_refuses_a_lambda_metric(serve: Serve) -> None:
    with pytest.raises(ValueError, match="lambda"):
        _push(_evaluate(metric=lambda example, pred: 1.0))

    assert serve.requests == []


def test_push_refuses_a_metric_object(serve: Serve) -> None:
    with pytest.raises(ValueError, match="recover source"):
        _push(_evaluate(metric=dspy.evaluate.SemanticF1()))

    assert serve.requests == []


def test_push_accepts_a_two_argument_metric(serve: Serve) -> None:
    _push(_evaluate(metric=exact))

    assert len(serve.requests) == 2


def test_push_refuses_a_metric_that_cannot_take_example_and_pred(serve: Serve) -> None:
    with pytest.raises(ValueError, match="example, pred"):
        _push(_evaluate(metric=one_argument))

    assert serve.requests == []


def test_push_surfaces_a_taken_name(monkeypatch: pytest.MonkeyPatch) -> None:
    answer = Serve(
        httpx.Response(
            409,
            json={"error": "an eval named smoke already exists", "error_code": "program_eval_name_taken"},
        )
    )
    real = _http.new_client
    monkeypatch.setattr(_http, "new_client", lambda **kwargs: real(transport=httpx.MockTransport(answer), **kwargs))

    with pytest.raises(_http.ApiError, match="an eval named smoke already exists") as caught:
        _push()

    assert caught.value.error_code == "program_eval_name_taken"


def test_run_eval_resolves_a_tag_address_to_a_deployment_id(serve: Serve) -> None:
    run = _client().run_eval("trend", "smoke", cmpnd.ProgramAddress.parse("trend:canary"))

    assert (run.id, run.status, run.deployment_id) == ("er_1", "running", "d_main00000001")
    serve.sent("POST", "/api/v1/deployments/d_main00000001/program-evals/smoke/runs")


def test_run_eval_refuses_a_deployment_of_another_program(serve: Serve) -> None:
    with pytest.raises(ValueError, match="not a version of trend"):
        _client().run_eval("trend", "smoke", "d_other0000001")


def test_run_eval_states_its_program_to_the_start_and_reads_no_deployment(serve: Serve) -> None:
    run = _client().run_eval(PROGRAM, "smoke", "d_main00000001")

    assert run.id == "er_1"
    start = serve.sent("POST", "/api/v1/deployments/d_main00000001/program-evals/smoke/runs")
    assert json.loads(start.content) == {"program_id": PROGRAM}
    assert not [r for r in serve.requests if r.method == "GET" and r.url.path.startswith("/api/v1/deployments/")]


def test_push_refuses_lms_for_a_metric_without_an_lms_parameter(serve: Serve) -> None:
    with pytest.raises(ValueError, match="no explicit `lms` parameter"):
        _push(lms={"grader": dspy.LM("openai/gpt-6-luna")})

    assert serve.requests == []


@pytest.mark.parametrize("call", ["run", "cancel"])
def test_a_key_without_evals_run_is_told_the_scope_it_lacks(monkeypatch: pytest.MonkeyPatch, call: str) -> None:
    def refuse(request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, json={"error": "missing scope: evals:run"})

    real = _http.new_client
    monkeypatch.setattr(_http, "new_client", lambda **kwargs: real(transport=httpx.MockTransport(refuse), **kwargs))

    with pytest.raises(_http.ApiError, match="evals:run") as caught:
        if call == "run":
            _client().run_eval("trend", "smoke", "d_main00000001")
        else:
            _client().cancel_eval(program_evals.EvalRun(id="er_1", status="running"))

    assert caught.value.status_code == 403


def test_cancel_eval_posts_cancel(serve: Serve) -> None:
    run = _client().cancel_eval(program_evals.EvalRun(id="er_1", status="running"))

    assert run.status == "cancelled"
    serve.sent("POST", "/api/v1/eval-runs/er_1/cancel")


@pytest.mark.parametrize("name", ["judge-lm", "reflection-lm", "default-lm"])
def test_judge_lm_is_a_reserved_binding_name(name: str) -> None:
    with pytest.raises(ValueError, match=name):
        optimization._lms_config({}, {name: dspy.LM("openai/gpt-6-luna")})


def test_push_names_the_eval_when_the_upload_fails(serve: Serve) -> None:
    serve.upload = httpx.Response(500, text="storage down")

    with pytest.raises(_http.ApiError) as caught:
        _push()

    message = str(caught.value)
    assert "500" in message and "storage down" in message
    assert "'smoke'" in message and "pe_1" in message
    assert "replaces" in message


def test_push_refuses_a_nested_def_and_a_closure(serve: Serve) -> None:
    def nested(example, pred):
        return 1.0

    bound = 1.0

    def closure(example, pred):
        return bound

    for metric in (nested, closure):
        with pytest.raises(ValueError, match="module-level function"):
            _push(_evaluate(metric=metric))

    assert serve.requests == []


def test_push_says_to_wrap_a_lambda_and_a_metric_object(serve: Serve) -> None:
    for metric in (lambda example, pred: 1.0, dspy.evaluate.SemanticF1()):
        with pytest.raises(ValueError, match="module-level function"):
            _push(_evaluate(metric=metric))


def test_push_sends_the_failure_score_value(serve: Serve) -> None:
    evaluate = dspy.Evaluate(devset=_rows(), metric=exact, failure_score=0.25, display_progress=False)

    _push(evaluate)

    assert json.loads(serve.sent("POST", CREATE).content)["failure_score"] == 0.25


@pytest.mark.parametrize("failure", [float("nan"), float("inf"), float("-inf")])
def test_push_refuses_a_failure_score_that_is_not_finite(serve: Serve, failure: float) -> None:
    evaluate = dspy.Evaluate(devset=_rows(), metric=exact, failure_score=failure, display_progress=False)

    with pytest.raises(ValueError, match="failure_score must be a finite number"):
        _push(evaluate)

    assert serve.requests == []


def test_push_records_a_judges_sampling(serve: Serve) -> None:
    _push(_evaluate(metric=graded), lms={"grader": dspy.LM("openai/gpt-6-luna", reasoning_effort="low")})

    assert _judges(serve)["grader"]["sampling"] == {"reasoning_effort": "low"}


def test_list_evals_reads_the_program_route(serve: Serve) -> None:
    (found,) = _client().list_evals(PROGRAM)

    assert (found.id, found.name, found.example_count) == ("pe_1", "smoke", 2)


def test_get_eval_run_reads_the_run(serve: Serve) -> None:
    run = _client().get_eval_run("er_1")

    assert (run.status, run.scored, run.total, run.score, run.deployment_id) == (
        "completed",
        2,
        2,
        0.5,
        "d_main00000001",
    )


@pytest.mark.parametrize("name", ["judge-lm", "default-lm", "reflection-lm"])
def test_push_refuses_a_reserved_binding_name(serve: Serve, name: str) -> None:
    with pytest.raises(ValueError, match=name):
        _push(_evaluate(metric=graded), lms={name: dspy.LM("openai/gpt-6-luna")})

    assert serve.requests == []


def test_push_accepts_a_metric_with_kwargs(serve: Serve) -> None:
    _push(_evaluate(metric=with_kwargs))

    assert len(serve.requests) == 2


def test_push_refuses_lms_for_a_metric_that_takes_only_kwargs(serve: Serve) -> None:
    with pytest.raises(ValueError, match="explicit `lms` parameter"):
        _push(_evaluate(metric=with_kwargs), lms={"grader": dspy.LM("openai/gpt-6-luna")})

    assert serve.requests == []


def test_push_without_a_default_lm_records_no_judge_lm_and_says_so(
    serve: Serve, capsys: pytest.CaptureFixture[str]
) -> None:
    _push()

    assert "judge-lm" not in _judges(serve)
    captured = capsys.readouterr()
    assert "no default LM" in captured.out + captured.err
