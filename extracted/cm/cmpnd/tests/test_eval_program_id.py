"""An eval run names its program by id, and its module by class.

The SDK resolves the program name a call declares to the program's id, once per
process through the exporter, and sends it as ``program_id`` on the eval run's
start and completion. A run that declares neither a name nor an id resolves the name
the SDK generates for the evaluated program, as its traces do. The evaluated module's
class goes as ``module_class``, and again under ``program_name``, where a serve from
before ``module_class`` reads it.
"""

from unittest import mock

import httpx
import pytest

from tests import _traced_run
from tests._exporter_helpers import decode_body

pytest.importorskip("dspy")

import dspy  # noqa: E402

from cmpnd import _http, configuration, program_naming  # noqa: E402
from cmpnd.callback import DECLARED_PROGRAM_SETTING  # noqa: E402
from cmpnd.configuration import Config, configure  # noqa: E402
from cmpnd.context import clear_context  # noqa: E402
from cmpnd.exporter import BatchExporter  # noqa: E402
from cmpnd.models import EvalRunBuilder  # noqa: E402
from tests.test_eval import MockExporter  # noqa: E402

PROGRAM_ID = "p_3pQr7t8sK2mN"


def test_the_start_and_the_completion_carry_the_program_id_and_the_class():
    eval_run = EvalRunBuilder(module_class="ReAct", program_id=PROGRAM_ID, metric_name="m")
    for body in (eval_run.to_start_dict(), eval_run.to_api_dict()):
        assert body["program_id"] == PROGRAM_ID
        assert body["module_class"] == "ReAct"
        assert body["program_name"] == "ReAct"


def test_a_run_with_no_program_sends_no_id_and_no_hash():
    """A run names its program by id alone, so it sends no signature hash."""
    eval_run = EvalRunBuilder(module_class="Predict")
    for body in (eval_run.to_start_dict(), eval_run.to_api_dict()):
        assert body["program_id"] is None
        assert body["module_class"] == "Predict"
        assert "program_signature_hash" not in body


def test_the_start_puts_the_program_id_on_the_wire():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = decode_body(request)
        return httpx.Response(202, json={"eval_run_id": "ev_SERVERMINTED"})

    config = Config(api_key="test", endpoint="http://localhost:9999")
    exporter = BatchExporter(config, transport=httpx.MockTransport(handler))
    exporter.export_eval_start(EvalRunBuilder(module_class="ReAct", program_id=PROGRAM_ID))

    assert captured["body"]["program_id"] == PROGRAM_ID
    assert captured["body"]["module_class"] == "ReAct"
    assert captured["body"]["program_name"] == "ReAct"


class QuestionAnswer(dspy.Module):
    def __init__(self):
        super().__init__()
        self.predict = dspy.Predict("question -> answer")

    def forward(self, question):
        return self.predict(question=question)


def _exact(example, prediction, trace=None):
    return example.answer == prediction.answer


class ResolvingExporter(MockExporter):
    """A MockExporter that resolves program names, as BatchExporter does."""

    def __init__(self, ids: dict[str, str | None]):
        super().__init__()
        self.ids = ids
        self.resolved: list[str] = []
        self.generated: list[str] = []

    def resolve_program_name(self, name: str, *, generated: bool = False) -> str | None:
        (self.generated if generated else self.resolved).append(name)
        return self.ids.get(name)


GENERATED = program_naming.generated_program_name(QuestionAnswer())


class TestTheEvalHandlerNamesTheProgram:
    def setup_method(self):
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None

    def _start(self, exporter, *, declared: str | None = None, callback=None, program=None):
        callback = callback or _traced_run.make_callback()
        evaluate = dspy.Evaluate(devset=[], metric=_exact)
        settings = {DECLARED_PROGRAM_SETTING: declared} if declared is not None else {}
        program = QuestionAnswer() if program is None else program
        with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=exporter), dspy.context(**settings):
            callback.on_evaluate_start(call_id="c", instance=evaluate, inputs={"program": program})
        return exporter.eval_starts[0]

    def test_a_declared_name_resolves_to_its_program_id(self):
        exporter = ResolvingExporter({"capital-qa": PROGRAM_ID})
        eval_run = self._start(exporter, declared="capital-qa")
        assert exporter.resolved == ["capital-qa"]
        assert exporter.generated == []
        assert eval_run.program_id == PROGRAM_ID
        assert eval_run.module_class == "QuestionAnswer"

    def test_a_name_serve_refuses_sends_no_id(self):
        exporter = ResolvingExporter({})
        eval_run = self._start(exporter, declared="capital-qa")
        assert eval_run.program_id is None

    def test_the_callbacks_program_id_applies_when_no_name_is_declared(self):
        callback = _traced_run.make_callback()
        exporter = ResolvingExporter({})
        with mock.patch.object(callback, "_resolve_program_id", autospec=True, return_value=PROGRAM_ID):
            eval_run = self._start(exporter, callback=callback)
        assert exporter.resolved == []
        assert exporter.generated == []
        assert eval_run.program_id == PROGRAM_ID

    def test_a_declared_name_wins_over_the_callbacks_program_id(self):
        callback = _traced_run.make_callback()
        other = "p_000000000000"
        exporter = ResolvingExporter({"capital-qa": PROGRAM_ID})
        with mock.patch.object(callback, "_resolve_program_id", autospec=True, return_value=other):
            eval_run = self._start(exporter, declared="capital-qa", callback=callback)
        assert eval_run.program_id == PROGRAM_ID

    def test_a_run_that_names_no_program_resolves_its_generated_name(self):
        exporter = ResolvingExporter({GENERATED: PROGRAM_ID})
        eval_run = self._start(exporter)
        assert exporter.generated == [GENERATED]
        assert exporter.resolved == []
        assert eval_run.program_id == PROGRAM_ID
        assert eval_run.module_class == "QuestionAnswer"

    def test_a_generated_name_serve_refuses_sends_no_id(self):
        exporter = ResolvingExporter({})
        eval_run = self._start(exporter)
        assert exporter.generated == [GENERATED]
        assert eval_run.program_id is None

    def test_an_exporter_that_resolves_no_names_sends_no_id(self):
        """A worker's in-memory collector resolves nothing, and its runs carry the
        deployment's id from the config instead."""
        eval_run = self._start(MockExporter())
        assert eval_run.program_id is None
        assert eval_run.module_class == "QuestionAnswer"


def test_an_unnamed_eval_run_resolves_its_generated_name_on_the_wire():
    """The start goes out synchronously, so the generated name resolves first, with the
    request that tells serve the SDK generated it, and the start carries the id."""
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if request.url.path.startswith("/api/v1/programs/by-name/"):
            return httpx.Response(201, json={"program_id": PROGRAM_ID, "created": True})
        return httpx.Response(202, json={"eval_run_id": "ev_SERVERMINTED"})

    configure(api_key="test_key", endpoint="http://localhost:9999")
    exporter = BatchExporter(configuration.get_config(), transport=httpx.MockTransport(handler))
    callback = _traced_run.make_callback()
    evaluate = dspy.Evaluate(devset=[], metric=_exact)
    try:
        with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=exporter):
            callback.on_evaluate_start(call_id="c", instance=evaluate, inputs={"program": QuestionAnswer()})
    finally:
        clear_context()
        configuration._config = None

    resolve, start = requests
    assert resolve.method == "PUT"
    assert resolve.url.path == "/api/v1/programs/by-name/" + GENERATED
    assert decode_body(resolve) == {"generated": True}
    assert start.url.path == "/api/v1/evals"
    assert decode_body(start)["program_id"] == PROGRAM_ID


GLOBAL_ENDPOINT = "http://global-account.invalid"
CLIENT_ENDPOINT = "http://client-account.invalid"


class TestTheDatasetPreflightAsksTheAccountTheRunPublishesTo:
    """The eval start asks serve whether the dataset exists, so the completion can
    leave its examples out. It must ask the account the run publishes to: a client
    publishes to its own account, which may lack a dataset the global one holds."""

    def teardown_method(self):
        clear_context()
        configuration._config = None

    def _start(self, callback):
        """Start an eval of a one-example devset, and return the eval run and the
        (url, authorization) of every dataset check. Only the global account holds
        the dataset."""
        checks: list[tuple[str, str]] = []

        def handler(request: httpx.Request) -> httpx.Response:
            authorization = request.headers["Authorization"]
            checks.append((str(request.url), authorization))
            return httpx.Response(200, json={"exists": authorization == "Bearer ck_global"})

        real_new_client = _http.new_client

        def new_client(**kwargs):
            return real_new_client(transport=httpx.MockTransport(handler), **kwargs)

        devset = [dspy.Example(question="2+2?", answer="4").with_inputs("question")]
        evaluate = dspy.Evaluate(devset=devset, metric=_exact)
        exporter = MockExporter()
        with (
            mock.patch("cmpnd._http.new_client", autospec=True, side_effect=new_client),
            mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=exporter),
            mock.patch("cmpnd._exporter_pool.ensure_exporter_started", autospec=True, return_value=exporter),
        ):
            callback.on_evaluate_start(call_id="c", instance=evaluate, inputs={"program": QuestionAnswer()})
        return exporter.eval_starts[0], checks

    def test_a_clients_eval_checks_the_clients_account(self):
        configure(api_key="ck_global", endpoint=GLOBAL_ENDPOINT)
        own = Config(api_key="ck_client", endpoint=CLIENT_ENDPOINT)
        eval_run, checks = self._start(_traced_run.make_callback(own_config=own))
        assert checks == [(f"{CLIENT_ENDPOINT}/api/v1/datasets/check/{eval_run.dataset_hash}", "Bearer ck_client")]
        assert eval_run._dataset_exists is False

    def test_the_global_callbacks_eval_checks_the_global_account(self):
        configure(api_key="ck_global", endpoint=GLOBAL_ENDPOINT)
        eval_run, checks = self._start(_traced_run.make_callback())
        assert checks == [(f"{GLOBAL_ENDPOINT}/api/v1/datasets/check/{eval_run.dataset_hash}", "Bearer ck_global")]
        assert eval_run._dataset_exists is True
