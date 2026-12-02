"""A ``cmpnd.Program`` declares a program name, and a ``cmpnd.Client`` traces under it.

Declaring a name makes no network call. A client that runs a ``Program`` stamps the
name on each trace it records, and the exporter resolves the name to a program id
before it sends the trace. The traces and run records here pass through a real
``BatchExporter`` over ``httpx.MockTransport``, so the assertions read what the wire
carried.
"""

from __future__ import annotations

import json
import logging
import re
import threading
from typing import Any
from unittest import mock

import dspy
import httpx
import litellm
import pytest

import cmpnd
from cmpnd import _exporter_pool, configuration, context, exporter_http, identity, program_naming
from tests._exporter_helpers import WHOLE_TRACE_PATHS, decode_body, decode_records
from tests._lifecycle import generated_name, module_class
from tests.e2e import fake_lm

BY_NAME = "/api/v1/programs/by-name/"
ENDPOINT = "https://alpha.example.com"


class CapitalQA(dspy.Signature):
    """Answer the question with the capital city."""

    question: str = dspy.InputField()
    answer: str = dspy.OutputField()


class Server:
    """Answers the by-name route with one id per name, and every other route with 200.

    A name it has no id for gets a new program, as serve allocates one for a name no
    program answers to, so a generated name resolves too.
    """

    def __init__(self, ids: dict[str, str] | None = None, status: int | None = None) -> None:
        self.ids = ids or {}
        self.status = status
        self.requests: list[httpx.Request] = []
        self._lock = threading.Lock()

    def handler(self, request: httpx.Request) -> httpx.Response:
        with self._lock:
            self.requests.append(request)
        path = request.url.path
        if path.startswith(BY_NAME):
            if self.status is not None:
                return httpx.Response(self.status, json={"error": "method not allowed"})
            name = path[len(BY_NAME) :]
            with self._lock:
                created = name not in self.ids
                if created:
                    self.ids[name] = f"p_Allocated{len(self.ids):02d}"
            return httpx.Response(
                201 if created else 200, json={"program_id": self.ids[name], "name": name, "created": created}
            )
        if path == "/api/v1/optimizations/reserve":
            return httpx.Response(200, json={"optimization_run_id": "op_test"})
        if path == "/api/v1/evals" and request.method == "POST":
            with self._lock:
                minted = f"ev_Eval{sum(r.url.path == path for r in self.requests):08d}"
            return httpx.Response(202, json={"eval_run_id": minted})
        return httpx.Response(200, json={"status": "ok"})

    def resolves(self) -> list[httpx.Request]:
        return [r for r in self.requests if r.url.path.startswith(BY_NAME)]

    def resolved(self) -> dict[str, bool]:
        """Each name resolved, and whether its request said the SDK generated it."""
        return {
            r.url.path[len(BY_NAME) :]: bool(r.content) and json.loads(r.content) == {"generated": True}
            for r in self.resolves()
        }

    def trace_bodies(self) -> list[dict]:
        bodies: list[dict] = []
        for request in self.requests:
            path = request.url.path
            if path in WHOLE_TRACE_PATHS or path.endswith("/start"):
                bodies.extend(decode_records(request))
        return bodies

    def module_trees(self) -> list[list[str]]:
        """Each trace's module spans, in order, indented one space per level below its root."""
        spans: dict[str, list[dict]] = {}
        for request in self.requests:
            path = request.url.path
            if path.startswith("/api/v1/traces/") and path.endswith("/spans"):
                found = decode_body(request)["spans"]
            elif path in WHOLE_TRACE_PATHS:
                found = [span for trace in decode_records(request) for span in trace.get("spans") or []]
            else:
                continue
            for span in found:
                spans.setdefault(span["trace_id"], []).append(span)
        trees = []
        for trace_spans in spans.values():
            modules = [span for span in trace_spans if span["name"].endswith(".forward")]
            ids = {span["span_id"] for span in modules}
            depth: dict[str | None, int] = {}

            def level(span: dict) -> int:
                parent = span["parent_span_id"]
                while parent is not None and parent not in ids:
                    parent = next((s["parent_span_id"] for s in trace_spans if s["span_id"] == parent), None)
                if parent is None:
                    return 0
                if parent not in depth:
                    depth[parent] = level(next(s for s in modules if s["span_id"] == parent))
                return depth[parent] + 1

            modules.sort(key=lambda span: span["start_time"])
            trees.append([" " * level(span) + span["name"] for span in modules])
        return trees

    def eval_bodies(self) -> list[dict]:
        """Each eval run's completion, as the SDK sent it."""
        return [
            decode_body(r)
            for r in self.requests
            if r.url.path.startswith("/api/v1/evals/") and r.method == "PATCH" and r.content
        ]

    def run_bodies(self) -> list[dict]:
        return [
            decode_body(r)
            for r in self.requests
            if r.url.path.startswith("/api/v1/optimizations/") and r.method == "PUT" and r.content
        ]


@pytest.fixture(autouse=True)
def _provider():
    saved = list(litellm.custom_provider_map)
    fake_lm.register()
    try:
        yield
    finally:
        litellm.custom_provider_map = saved


@pytest.fixture(autouse=True)
def _clean_slate(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("CMPND_PROGRAM_ID", raising=False)
    configuration._config = None
    saved_callbacks = list(dspy.settings.callbacks or [])
    dspy.settings.configure(callbacks=[], lm=None)
    try:
        yield
    finally:
        if hasattr(cmpnd, "de_instrument"):
            cmpnd.de_instrument()
        context.clear_context()
        configuration._config = None
        dspy.settings.configure(callbacks=saved_callbacks, lm=None)
        # auto_instrument starts a global exporter, which the pool would then treat
        # as injected and route every later client through.
        cmpnd.exporter.shutdown_exporter()
        _exporter_pool._reset_for_tests()


@pytest.fixture
def server():
    """Route every pooled exporter to one fake server, through a real BatchExporter."""
    srv = Server({"capital-qa": "p_CapitalQA012", "other": "p_OtherProg012", "shouting-qa": "p_Shouting0012"})
    real = exporter_http.BatchExporter

    def _factory(config: Any, transport: Any = None) -> Any:
        return real(config, transport=httpx.MockTransport(srv.handler))

    with mock.patch("cmpnd.exporter_http.BatchExporter", autospec=True, side_effect=_factory):
        yield srv


def _lm() -> dspy.LM:
    return dspy.LM(fake_lm.FAKE_MODEL, cache=False)


def _program(name: str = "capital-qa") -> cmpnd.Program:
    return cmpnd.Program(name, module=dspy.Predict(CapitalQA), lm=_lm())


def _client(**kwargs: Any) -> cmpnd.Client:
    return cmpnd.Client(api_key="ct_alpha", endpoint=ENDPOINT, **kwargs)


def _metric(gold: Any, pred: Any, trace: Any = None, pred_name: Any = None, pred_trace: Any = None) -> float:
    return 1.0


def _trainset() -> list[dspy.Example]:
    return [dspy.Example(question="What is the capital of France?", answer="Paris").with_inputs("question")]


# ---------------------------------------------------------------------------
# Declaring a name
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("name", ["capital-qa", "CapitalQA", "qa.v2", "a", "7up", "x" * 64, "p-names", "pX"])
def test_a_valid_name_is_accepted(name):
    program = cmpnd.Program(name, module=dspy.Predict(CapitalQA), lm=_lm())
    assert program.name == name


@pytest.mark.parametrize("name", ["", "-lead", ".lead", "_lead", "has space", "slash/name", "x" * 65, "p_id", "P_ID"])
def test_an_invalid_name_is_refused(name):
    with pytest.raises(ValueError, match="program name"):
        cmpnd.Program(name, module=dspy.Predict(CapitalQA), lm=_lm())


def test_a_program_needs_a_module_and_an_lm():
    with pytest.raises(TypeError):
        cmpnd.Program("capital-qa", module=None, lm=_lm())  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        cmpnd.Program("capital-qa", module=dspy.Predict(CapitalQA), lm="openai/gpt-5-mini")  # type: ignore[arg-type]


def test_declaring_a_name_makes_no_network_call():
    with mock.patch("httpx.Client.send", autospec=True, side_effect=AssertionError("no request expected")):
        _program()


def test_calling_a_program_runs_its_module_on_its_lm():
    prediction = _program()(question="What is the capital of France?")
    assert prediction.answer


# ---------------------------------------------------------------------------
# Running a program through a client
# ---------------------------------------------------------------------------


def test_a_client_run_sends_the_resolved_id(server):
    with _client() as sdk:
        sdk.run_program(_program(), question="What is the capital of France?")

    assert [r.url.path for r in server.resolves()] == [BY_NAME + "capital-qa"]
    bodies = server.trace_bodies()
    assert bodies
    assert {body["started_fact"]["program_id"] for body in bodies} == {"p_CapitalQA012"}


def test_a_client_run_uses_the_programs_lm(server):
    """The program runs on its own LM, with no global LM configured."""
    assert dspy.settings.lm is None
    with _client() as sdk:
        prediction = sdk.run_program(_program(), question="What is the capital of France?")
    assert prediction.answer


def test_many_runs_resolve_the_name_once(server):
    with _client() as sdk:
        program = _program()
        for _ in range(4):
            sdk.run_program(program, question="What is the capital of France?")

    assert len(server.resolves()) == 1
    assert {body["started_fact"]["program_id"] for body in server.trace_bodies()} == {"p_CapitalQA012"}


def test_two_processes_that_declare_one_name_send_one_id(server):
    """Each process resolves the name once, and serve answers both with the same id."""
    with _client() as sdk:
        sdk.run_program(_program(), question="What is the capital of France?")
    _exporter_pool._reset_for_tests()  # a second process starts with no answers
    with _client() as sdk:
        sdk.run_program(_program(), question="What is the capital of Spain?")

    assert len(server.resolves()) == 2
    assert {body["started_fact"]["program_id"] for body in server.trace_bodies()} == {"p_CapitalQA012"}


class NameProbe(dspy.Module):
    """Records the program name declared while it runs."""

    def __init__(self) -> None:
        super().__init__()
        self.seen: list[str | None] = []

    def forward(self, question: str):
        self.seen.append(dspy.settings.get(cmpnd.callback.DECLARED_PROGRAM_SETTING))
        return dspy.Prediction(answer="Paris")


class OuterRun(dspy.Module):
    """A named program whose forward runs another named program through the same client."""

    def __init__(self, sdk: cmpnd.Client, inner: NameProbe) -> None:
        super().__init__()
        self.sdk = sdk
        self.inner = inner
        self.probe = NameProbe()

    def forward(self, question: str):
        self.probe(question=question)
        return self.sdk.run_program(cmpnd.Program("other", module=self.inner, lm=_lm()), question=question)


class MintingServer(Server):
    """Serve's by-name routes: a PUT makes a name's program, and a GET finds only a made one."""

    def __init__(self, ids: dict[str, str]) -> None:
        super().__init__(ids)
        self.made: set[str] = set()

    def handler(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if not path.startswith(BY_NAME):
            return super().handler(request)
        name = path[len(BY_NAME) :]
        with self._lock:
            self.requests.append(request)
            if request.method == "PUT":
                self.made.add(name)
            made = name in self.made
        if not made:
            return httpx.Response(404, json={"error": "no program has this name"})
        return httpx.Response(200, json={"program_id": self.ids[name], "name": name, "created": False})

    def program_params(self) -> list[str]:
        """The program each valset or assessment request named, in order."""
        found = []
        for request in self.requests:
            if request.url.path == "/api/v1/valsets" and request.method == "POST":
                found.append(decode_body(request)["program"])
            elif request.url.path in ("/api/v1/valsets", "/api/v1/assessments"):
                found.append(request.url.params["program"])
        return found


@pytest.fixture
def minting_server(monkeypatch: pytest.MonkeyPatch):
    """One minting server behind both the pooled exporter and the client's data calls."""
    srv = MintingServer({"capital-qa": "p_CapitalQA012"})
    real = exporter_http.BatchExporter
    real_new_client = cmpnd._http.new_client

    def _factory(config: Any, transport: Any = None) -> Any:
        return real(config, transport=httpx.MockTransport(srv.handler))

    def _new_client(**kw: Any) -> httpx.Client:
        return real_new_client(transport=httpx.MockTransport(srv.handler), **kw)

    with (
        mock.patch("cmpnd._http.new_client", autospec=True, side_effect=_new_client),
        mock.patch("cmpnd.exporter_http.BatchExporter", autospec=True, side_effect=_factory),
    ):
        yield srv


@pytest.mark.parametrize(
    "call",
    [
        lambda sdk: sdk.create_valset("capital-qa", name="gold"),
        lambda sdk: sdk.list_valsets("capital-qa"),
        lambda sdk: sdk.list_assessments("capital-qa"),
    ],
    ids=["create_valset", "list_valsets", "list_assessments"],
)
def test_a_call_by_name_right_after_a_run_finds_the_program_the_run_made(minting_server, call):
    """The run's exporter makes the program on its thread, so the call sends the client's traces first."""
    sdk = _client()
    sdk.run_program(_program(), question="What is the capital of France?")
    call(sdk)

    assert minting_server.program_params() == ["p_CapitalQA012"]
    puts = [r for r in minting_server.resolves() if r.method == "PUT"]
    assert puts, "the run's exporter should make the program"


def test_a_named_run_inside_a_named_run_declares_its_own_name(server):
    """A client run of a second program made inside a named run declares the second
    program's name, while the named run around it still declares its own."""
    inner = NameProbe()
    with _client() as sdk:
        outer = OuterRun(sdk, inner)
        sdk.run_program(cmpnd.Program("capital-qa", module=outer, lm=_lm()), question="What is the capital of France?")

    assert outer.probe.seen == ["capital-qa"]
    assert inner.seen == ["other"]


def test_the_declared_name_wins_over_the_clients_program_id(server, caplog, monkeypatch):
    # A client reads CMPND_PROGRAM_ID, the id a worker passes, as configure() does.
    monkeypatch.setenv("CMPND_PROGRAM_ID", "p_ClientId0001")
    with caplog.at_level(logging.WARNING):
        with _client() as sdk:
            sdk.run_program(_program(), question="What is the capital of France?")
            sdk.run_program(_program(), question="What is the capital of Spain?")

    assert {body["started_fact"]["program_id"] for body in server.trace_bodies()} == {"p_CapitalQA012"}
    warnings = [r for r in caplog.records if "p_ClientId0001" in r.getMessage()]
    assert len(warnings) == 1


def test_a_serve_without_program_names_gets_traces_without_an_id(server, caplog):
    server.status = 405
    with caplog.at_level(logging.WARNING, logger="cmpnd.exporter"):
        with _client() as sdk:
            sdk.run_program(_program(), question="What is the capital of France?")

    assert server.trace_bodies()
    assert all("program_id" not in body["started_fact"] for body in server.trace_bodies())
    assert "has no program names" in caplog.text


# ---------------------------------------------------------------------------
# A trace that names no program gets a generated name
# ---------------------------------------------------------------------------


class AskTwice(dspy.Module):
    """A program of two modules, so only its root may name a program."""

    def __init__(self) -> None:
        super().__init__()
        self.first = dspy.Predict(CapitalQA)
        self.second = dspy.ChainOfThought(CapitalQA)

    def forward(self, question: str) -> Any:
        self.first(question=question)
        return self.second(question=question)


def test_an_unnamed_trace_goes_to_the_program_with_its_generated_name(server):
    cmpnd.configure(api_key="ct_alpha", endpoint=ENDPOINT)
    cmpnd.auto_instrument()
    with dspy.context(lm=_lm()):
        dspy.Predict(CapitalQA)(question="What is the capital of France?")
        dspy.Predict(CapitalQA)(question="What is the capital of Spain?")
        dspy.ChainOfThought(CapitalQA)(question="What is the capital of Peru?")
    cmpnd.flush_exporter()

    predict = program_naming.generated_program_name(dspy.Predict(CapitalQA))
    chain = program_naming.generated_program_name(dspy.ChainOfThought(CapitalQA))
    # Once per name per process, and each request says the SDK generated the name.
    assert len(server.resolves()) == 2
    assert server.resolved() == {predict: True, chain: True}
    ids = {"Predict": server.ids[predict], "ChainOfThought": server.ids[chain]}
    bodies = server.trace_bodies()
    assert len(bodies) == 3
    for body in bodies:
        assert (
            body["started_fact"]["program_id"] == ids[body["metadata_facts"][0]["labels"]["set"]["dspy.module_class"]]
        )
        assert "program_id" not in body
        # The id names the program, and no signature hash rides beside it.
        assert "program_signature_hash" not in body
        assert "program_signature_hash" not in body["started_fact"]
        assert all("program_signature_hash" not in span for span in body["spans"])


def test_an_unnamed_trace_reflects_its_root_module_once(server):
    """The trace sends no signature hash, so naming its program is the one structure
    walk the call costs."""
    cmpnd.configure(api_key="ct_alpha", endpoint=ENDPOINT)
    cmpnd.auto_instrument()
    module = dspy.Predict(CapitalQA)
    with (
        mock.patch.object(
            identity, "compute_program_hash", autospec=True, wraps=identity.compute_program_hash
        ) as compute,
        dspy.context(lm=_lm()),
    ):
        module(question="What is the capital of France?")
    cmpnd.flush_exporter()

    compute.assert_called_once_with(module)


def test_only_the_root_module_names_a_program(server):
    cmpnd.configure(api_key="ct_alpha", endpoint=ENDPOINT)
    cmpnd.auto_instrument()
    with dspy.context(lm=_lm()):
        AskTwice()(question="What is the capital of France?")
    cmpnd.flush_exporter()

    name = program_naming.generated_program_name(AskTwice())
    assert name.startswith("AskTwice-")
    assert server.resolved() == {name: True}
    (body,) = server.trace_bodies()
    assert body["started_fact"]["program_id"] == server.ids[name]


def test_a_named_run_generates_no_name(server):
    with _client() as sdk:
        sdk.run_program(_program(), question="What is the capital of France?")

    # A declared name's request has no body, which serve reads as a name a user gave.
    assert server.resolved() == {"capital-qa": False}
    assert all(r.content == b"" for r in server.resolves())


def test_a_trace_under_a_program_id_generates_no_name(server, monkeypatch):
    # A worker hands the deployment's program id over CMPND_PROGRAM_ID.
    monkeypatch.setenv("CMPND_PROGRAM_ID", "p_Deployed0001")
    cmpnd.configure(api_key="ct_alpha", endpoint=ENDPOINT)
    cmpnd.auto_instrument()
    with dspy.context(lm=_lm()):
        dspy.Predict(CapitalQA)(question="What is the capital of France?")
    cmpnd.flush_exporter()

    assert server.resolves() == []
    assert {body["started_fact"]["program_id"] for body in server.trace_bodies()} == {"p_Deployed0001"}


@pytest.fixture
def unnamed_warnings(caplog, monkeypatch):
    """The warnings about programs that have no name, from a process that has not warned yet."""
    from cmpnd import callback

    monkeypatch.setattr(callback, "_warned_unnamed", False)
    caplog.set_level(logging.WARNING, logger="cmpnd.callback")
    return lambda: [r for r in caplog.records if r.name == "cmpnd.callback" and "has no name" in r.getMessage()]


def test_the_first_unnamed_trace_warns_once_and_says_how_to_name_the_program(server, unnamed_warnings):
    cmpnd.configure(api_key="ct_alpha", endpoint=ENDPOINT)
    cmpnd.auto_instrument()
    with dspy.context(lm=_lm()):
        dspy.Predict(CapitalQA)(question="What is the capital of France?")
        dspy.Predict(CapitalQA)(question="What is the capital of Spain?")
        dspy.ChainOfThought(CapitalQA)(question="What is the capital of Peru?")

    warnings = unnamed_warnings()
    assert len(warnings) == 1
    message = warnings[0].getMessage()
    assert repr(program_naming.generated_program_name(dspy.Predict(CapitalQA))) in message
    assert '@cmpnd.program("<name>")' in message
    assert "only a named program deploys" in message
    assert "https://" not in message
    assert "cmpnd.Program(name, module=..., lm=...)" in message
    assert "cmpnd.Client" in message
    assert "Unattributed" not in message


def test_a_trace_under_a_program_id_does_not_warn(server, unnamed_warnings, monkeypatch):
    monkeypatch.setenv("CMPND_PROGRAM_ID", "p_Deployed0001")
    cmpnd.configure(api_key="ct_alpha", endpoint=ENDPOINT)
    cmpnd.auto_instrument()
    with dspy.context(lm=_lm()):
        dspy.Predict(CapitalQA)(question="What is the capital of France?")

    assert unnamed_warnings() == []


def test_named_runs_and_optimizations_do_not_warn(server, unnamed_warnings):
    with _client() as sdk:
        sdk.run_program(_program(), question="What is the capital of France?")
        sdk.optimize_program(_program(), RolloutOptimizer(), trainset=_trainset())

    assert server.trace_bodies()
    assert unnamed_warnings() == []


def test_gepas_own_lm_calls_get_no_name_and_do_not_warn(unnamed_warnings):
    """GEPA's reflection and judge calls run outside any module, and each becomes a
    trace of its own linked to the optimization run. Such a trace has no root module to
    name a program after, so it carries no name and does not warn."""
    from cmpnd.callback import CmpndCallback

    cmpnd.configure(api_key="ct_alpha", endpoint=ENDPOINT)
    exporter = mock.create_autospec(cmpnd.exporter_http.BatchExporter, instance=True)
    with mock.patch("cmpnd.exporter.ensure_exporter_started", autospec=True):
        callback = CmpndCallback()
    callback._active_optimization_run_id = "op_test"
    lm = _lm()
    with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=exporter):
        callback.on_lm_start(call_id="reflect_1", instance=lm, inputs={})
        callback.on_lm_end(call_id="reflect_1", outputs=None)

    assert exporter.export_trace.call_count == 1
    trace = exporter.export_trace.call_args.args[0]
    assert module_class(trace) == "GEPA"
    assert generated_name(trace) is None
    assert trace.export_context.program_name is None
    assert unnamed_warnings() == []


# ---------------------------------------------------------------------------
# Sketch mode: auto_instrument() has no program names, so a named program refuses it
# ---------------------------------------------------------------------------


class Holder(dspy.Module):
    def __init__(self, held: Any) -> None:
        super().__init__()
        self.held = held

    def forward(self, question: str) -> Any:
        return self.held(question=question)


def test_a_named_program_called_under_auto_instrument_is_refused(server):
    cmpnd.configure(api_key="ct_alpha", endpoint=ENDPOINT)
    cmpnd.auto_instrument()
    with pytest.raises(TypeError, match=r"'capital-qa' is a named cmpnd\.Program.*client\.run_program"):
        _program()(question="What is the capital of France?")


def test_evaluating_a_named_program_under_auto_instrument_names_client_evaluate(server, caplog):
    """dspy.Evaluate keeps going past an example that raises, and logs the refusal for each."""
    cmpnd.configure(api_key="ct_alpha", endpoint=ENDPOINT)
    cmpnd.auto_instrument()
    refusal = r"'capital-qa' is a named cmpnd\.Program.*client\.evaluate\(program, devset, metric"
    with pytest.raises(TypeError, match=refusal):
        _program()(question="What is the capital of France?")

    # DSPy's loggers do not propagate to the root logger, so listen on its own.
    dspy_logger = logging.getLogger("dspy")
    dspy_logger.addHandler(caplog.handler)
    try:
        result = dspy.Evaluate(devset=_devset(), metric=_metric, display_progress=False)(_program())
    finally:
        dspy_logger.removeHandler(caplog.handler)

    assert result.score == 0.0
    assert sum(bool(re.search(refusal, r.getMessage())) for r in caplog.records) == len(_devset())


def test_a_named_program_inside_a_plain_module_is_refused_under_auto_instrument(server):
    cmpnd.configure(api_key="ct_alpha", endpoint=ENDPOINT)
    cmpnd.auto_instrument()
    with dspy.context(lm=_lm()), pytest.raises(TypeError, match=r"'capital-qa' is a named cmpnd\.Program"):
        Holder(_program())(question="What is the capital of France?")


def test_a_client_runs_a_named_program_while_auto_instrument_is_on(server):
    cmpnd.configure(api_key="ct_alpha", endpoint=ENDPOINT)
    cmpnd.auto_instrument()
    _client().run_program(_program(), question="What is the capital of France?")
    _exporter_pool.flush(_client()._config)

    assert {body["started_fact"].get("program_id") for body in server.trace_bodies()} == {"p_CapitalQA012"}


def test_a_named_program_called_with_no_instrumentation_runs_as_plain_dspy(server):
    prediction = _program()(question="What is the capital of France?")

    assert prediction.answer
    assert server.trace_bodies() == []


def test_a_named_program_runs_again_after_de_instrument(server):
    cmpnd.configure(api_key="ct_alpha", endpoint=ENDPOINT)
    cmpnd.auto_instrument()
    cmpnd.de_instrument()

    assert _program()(question="What is the capital of France?").answer


# ---------------------------------------------------------------------------
# Evaluating a program through a client
# ---------------------------------------------------------------------------


def _devset() -> list[dspy.Example]:
    return [
        dspy.Example(question=f"What is the capital of {country}?", answer=city).with_inputs("question")
        for country, city in (("France", "Paris"), ("Spain", "Madrid"), ("Peru", "Lima"))
    ]


@pytest.mark.parametrize("num_threads", [1, 2])
def test_a_client_evaluates_a_named_program_under_its_name(server, num_threads):
    """One eval run on the declared name, one trace per example, and no generated name."""
    with _client() as sdk:
        result = sdk.evaluate(_program(), _devset(), _metric, num_threads=num_threads, display_progress=False)

    assert result.score == 100.0
    assert server.resolved() == {"capital-qa": False}
    (run,) = server.eval_bodies()
    assert run["program_id"] == "p_CapitalQA012"
    assert run["status"] == "completed"
    assert (run["total_examples"], run["passed_examples"], run["error_examples"]) == (3, 3, 0)
    traces = {body["trace_id"]: body for body in server.trace_bodies()}
    assert len(traces) == 3
    assert {body["started_fact"]["program_id"] for body in traces.values()} == {"p_CapitalQA012"}
    assert {example["trace_id"] for example in run["examples"]} == set(traces)


def test_a_client_evaluate_passes_its_keywords_to_dspy_evaluate(server):
    with (
        mock.patch.object(dspy, "Evaluate", autospec=True) as evaluate,
        _client() as sdk,
    ):
        program = _program()
        devset = _devset()
        result = sdk.evaluate(program, devset, _metric, num_threads=4, failure_score=0.5)

    evaluate.assert_called_once_with(devset=devset, metric=_metric, num_threads=4, failure_score=0.5)
    evaluate.return_value.assert_called_once_with(program)
    assert result is evaluate.return_value.return_value


def test_a_client_evaluates_a_named_program_while_auto_instrument_is_on(server):
    cmpnd.configure(api_key="ct_alpha", endpoint=ENDPOINT)
    cmpnd.auto_instrument()
    sdk = _client()
    sdk.evaluate(_program(), _devset(), _metric, display_progress=False)
    _exporter_pool.flush(sdk._config)

    (run,) = server.eval_bodies()
    assert run["program_id"] == "p_CapitalQA012"
    assert run["error_examples"] == 0
    assert {body["started_fact"].get("program_id") for body in server.trace_bodies()} == {"p_CapitalQA012"}


def test_a_client_refuses_to_evaluate_a_plain_module(server):
    with pytest.raises(TypeError, match=r"runs a cmpnd\.Program"):
        _client().evaluate(dspy.Predict(CapitalQA), _devset(), _metric)
    assert server.eval_bodies() == []


def test_a_closed_client_refuses_to_evaluate(server):
    sdk = _client()
    sdk.close()
    with pytest.raises(RuntimeError, match="client is closed"):
        sdk.evaluate(_program(), _devset(), _metric)


# ---------------------------------------------------------------------------
# A client runs only a cmpnd.Program
# ---------------------------------------------------------------------------


def test_a_client_refuses_to_run_a_plain_module(server):
    with pytest.raises(TypeError, match=r"runs a cmpnd\.Program.*cmpnd\.Program\(PROGRAM_NAME"):
        _client().run_program(dspy.Predict(CapitalQA), question="What is the capital of France?")
    assert server.trace_bodies() == []


def test_a_client_refuses_to_optimize_a_plain_module(server):
    with pytest.raises(TypeError, match=r"runs a cmpnd\.Program"):
        _client().optimize_program(dspy.Predict(CapitalQA), RolloutOptimizer(), trainset=_trainset())


# ---------------------------------------------------------------------------
# Optimizing a program through a client
# ---------------------------------------------------------------------------


class RolloutOptimizer:
    """A stand-in optimizer whose compile runs one real rollout through the student."""

    def compile(self, student: Any, *, trainset: list[Any], valset: list[Any] | None = None, **_: Any) -> Any:
        student(question=trainset[0].question)
        return student.deepcopy()


def test_optimizing_a_program_returns_a_program_with_its_name_and_lm(server):
    program = _program()
    with _client() as sdk:
        result = sdk.optimize_program(program, RolloutOptimizer(), trainset=_trainset())

    assert isinstance(result, cmpnd.Program)
    assert result.name == "capital-qa"
    assert result.lm is program.lm
    assert result.module is not program.module
    assert {body["started_fact"]["program_id"] for body in server.trace_bodies()} == {"p_CapitalQA012"}


def test_a_gepa_run_record_carries_the_resolved_id(server):
    gepa = dspy.GEPA(metric=_metric, auto="light", reflection_lm=_lm())
    # The real signature, so a call the real compile rejects fails here too. The search
    # itself is skipped: the run record is what this test reads.
    with mock.patch.object(dspy.GEPA, "compile", autospec=True, side_effect=lambda self, student, **kw: student):
        with _client() as sdk:
            result = sdk.optimize_program(_program(), gepa, trainset=_trainset(), valset=_trainset())

    assert isinstance(result, cmpnd.Program)
    runs = server.run_bodies()
    assert runs, "the client should record the run"
    assert {run.get("program_id") for run in runs} == {"p_CapitalQA012"}
    assert len(server.resolves()) == 1


# ---------------------------------------------------------------------------
# A program is a DSPy module
# ---------------------------------------------------------------------------


def test_a_program_is_a_dspy_module_with_its_module_as_a_submodule():
    inner = dspy.Predict(CapitalQA)
    program = cmpnd.Program("capital-qa", module=inner, lm=_lm())
    assert isinstance(program, dspy.Module)
    assert [name for name, _ in program.named_predictors()] == ["module"]
    assert program.named_predictors()[0][1] is inner


class ProgramHolder(dspy.Module):
    """A larger DSPy program that nests a cmpnd.Program as a submodule."""

    def __init__(self, inner: Any) -> None:
        super().__init__()
        self.inner = inner

    def forward(self, question: str):
        return self.inner(question=question)


def test_a_program_nests_inside_a_larger_dspy_program():
    program = cmpnd.Program("capital-qa", module=dspy.Predict(CapitalQA), lm=_lm())
    holder = ProgramHolder(program)
    assert [name for name, _ in holder.named_predictors()] == ["inner.module"]
    assert holder(question="What is the capital of France?").answer


# ---------------------------------------------------------------------------
# The decorator defines a program
# ---------------------------------------------------------------------------


@cmpnd.program("capital-qa")
class CapitalProgram(dspy.Module):
    """Answers capital questions, with a prefix the constructor sets."""

    def __init__(self, prefix: str = "Q: "):
        super().__init__()
        self.prefix = prefix
        self.answer = dspy.Predict(CapitalQA)

    def forward(self, question: str):
        return self.answer(question=self.prefix + question)


class PlainCapital(dspy.Module):
    """The same module, written without the decorator."""

    def __init__(self, prefix: str = "Q: "):
        super().__init__()
        self.prefix = prefix
        self.answer = dspy.Predict(CapitalQA)

    def forward(self, question: str):
        return self.answer(question=self.prefix + question)


def test_building_a_decorated_class_builds_a_program_around_the_class_as_written():
    lm = _lm()
    program = CapitalProgram(prefix="Capital? ", lm=lm)
    wrapped = cmpnd.Program("capital-qa", module=PlainCapital(prefix="Capital? "), lm=lm)

    assert isinstance(program, cmpnd.Program)
    assert isinstance(program, dspy.Module)
    assert (program.name, program.lm) == (wrapped.name, wrapped.lm)
    assert type(program.module).__name__ == "CapitalProgram"
    assert not isinstance(program.module, cmpnd.Program)
    assert program.module.prefix == "Capital? "
    assert [n for n, _ in program.named_predictors()] == [n for n, _ in wrapped.named_predictors()]


def test_the_decorated_class_keeps_its_name_and_docstring():
    assert CapitalProgram.__name__ == "CapitalProgram"
    assert CapitalProgram.__qualname__ == "CapitalProgram"
    assert CapitalProgram.__module__ == __name__
    assert (CapitalProgram.__doc__ or "").endswith("Answers capital questions, with a prefix the constructor sets.")


def test_the_constructor_keeps_its_arguments_and_requires_lm():
    with pytest.raises(TypeError, match="lm"):
        CapitalProgram()
    with pytest.raises(TypeError, match="lm"):
        CapitalProgram(lm="openai/gpt-5-mini")


def test_help_shows_each_program_classs_arguments_and_name():
    import inspect
    import pydoc

    def described(cls: Any) -> list[tuple[str, str, Any]]:
        parameters = inspect.signature(cls).parameters.values()
        return [(p.name, p.kind.name, p.default) for p in parameters]

    empty = inspect.Parameter.empty
    assert described(cmpnd.Program) == [
        ("name", "POSITIONAL_OR_KEYWORD", empty),
        ("module", "KEYWORD_ONLY", empty),
        ("lm", "KEYWORD_ONLY", empty),
    ]
    assert described(CapitalProgram) == [("prefix", "POSITIONAL_OR_KEYWORD", "Q: "), ("lm", "KEYWORD_ONLY", empty)]
    assert inspect.getdoc(CapitalProgram) == (
        "A cmpnd.Program named 'capital-qa', which runs CapitalProgram as written.\n\n"
        "Answers capital questions, with a prefix the constructor sets."
    )
    # Python 3.14 prints annotations without quotes, so the page is checked around them.
    page = pydoc.render_doc(CapitalProgram, renderer=pydoc.plaintext)
    assert "CapitalProgram(prefix: " in page
    assert "*, lm: " in page
    assert "_cmpnd_module" not in page
    assert "__signature__" not in page


def test_the_decorator_checks_its_name_and_its_class():
    with pytest.raises(ValueError, match="program name"):
        cmpnd.program("p_reserved")
    with pytest.raises(TypeError, match="dspy.Module"):
        cmpnd.program("capital-qa")(object)
    with pytest.raises(TypeError, match="already takes lm"):

        @cmpnd.program("takes-lm")
        class TakesLM(dspy.Module):
            def __init__(self, lm: Any = None):
                super().__init__()


def test_a_decorated_module_may_use_any_attribute_names():
    """The class as written is the program's module, so its attributes never meet the
    program's own name, module and lm."""

    @cmpnd.program("holder-qa")
    class Holder(dspy.Module):
        def __init__(self):
            super().__init__()
            self.module = dspy.Predict(CapitalQA)
            self.name = "holder"
            self.lm = None

        def forward(self, question: str):
            return self.module(question=question)

    lm = _lm()
    program = Holder(lm=lm)
    assert (program.name, program.lm) == ("holder-qa", lm)
    assert program.module.name == "holder"
    assert program(question="What is the capital of France?").answer


@cmpnd.program("shouting-qa")
class ShoutingBase(dspy.Module):
    def __init__(self):
        super().__init__()
        self.answer = dspy.Predict(CapitalQA)
        self.questions: list[str] = []

    def forward(self, question: str):
        self.questions.append(question)
        return self.answer(question=question)


class Shouting(ShoutingBase):
    """A subclass that changes the question before its module sees it."""

    def forward(self, question: str):
        return super().forward(question=question.upper())


def test_a_client_runs_a_subclass_that_overrides_forward_as_written(server):
    program = Shouting(lm=_lm())
    program(question="direct")
    with _client() as sdk:
        sdk.run_program(program, question="client")

    assert program.module.questions == ["DIRECT", "CLIENT"]
    assert {body["started_fact"]["program_id"] for body in server.trace_bodies()} == {"p_Shouting0012"}


def test_optimizing_a_subclass_that_overrides_forward_keeps_its_behavior(server):
    program = Shouting(lm=_lm())
    with _client() as sdk:
        result = sdk.optimize_program(program, RolloutOptimizer(), trainset=_trainset())

    assert type(result) is Shouting
    assert result.lm is program.lm
    assert program.module.questions == ["WHAT IS THE CAPITAL OF FRANCE?"]
    result(question="again")
    assert result.module.questions[-1] == "AGAIN"


def test_a_decorated_class_can_be_subclassed_and_pickled():
    import pickle

    class Loud(CapitalProgram):
        def loudly(self, text: str) -> str:
            return text.upper()

    loud = Loud(prefix="Z: ", lm=_lm())
    assert loud.name == "capital-qa"
    assert loud.loudly("paris") == "PARIS"
    assert loud(question="What is the capital of France?").answer

    restored = pickle.loads(pickle.dumps(CapitalProgram(prefix="Z: ", lm=_lm())))
    assert type(restored) is CapitalProgram
    assert type(restored.module).__name__ == "CapitalProgram"
    assert restored.module.prefix == "Z: "
    assert restored.name == "capital-qa"


def test_a_decorated_programs_module_hashes_as_the_module_written_plain():
    from cmpnd import identity

    assert identity.compute_program_hash(CapitalProgram(lm=_lm()).module) == identity.compute_program_hash(
        PlainCapital()
    )


def test_a_client_run_of_a_decorated_program_sends_the_resolved_id(server):
    with _client() as sdk:
        sdk.run_program(CapitalProgram(lm=_lm()), question="What is the capital of France?")

    assert [r.url.path for r in server.resolves()] == [BY_NAME + "capital-qa"]
    assert {body["started_fact"]["program_id"] for body in server.trace_bodies()} == {"p_CapitalQA012"}


CAPITAL_TREE = ["PlainCapital.forward", " Predict.forward"]


@pytest.mark.parametrize(
    "build",
    [
        lambda lm: cmpnd.Program("capital-qa", module=PlainCapital(), lm=lm),
        lambda lm: cmpnd.Program("other", module=cmpnd.Program("capital-qa", module=PlainCapital(), lm=lm), lm=lm),
    ],
    ids=["constructed", "constructed-in-constructed"],
)
def test_a_program_adds_no_span_to_a_trace(server, build):
    """The trace is the plain module's own tree, whether the program is run or nested."""
    lm = _lm()
    with _client() as sdk, dspy.context(lm=lm):
        sdk.run_program(build(lm), question="What is the capital of France?")
        sdk.run_program(
            cmpnd.Program("other", module=ProgramHolder(build(lm)), lm=lm), question="What is the capital of France?"
        )

    # Each finished trace leaves at once, so the two can reach the server in either order.
    assert sorted(server.module_trees()) == sorted(
        [CAPITAL_TREE, ["ProgramHolder.forward", *(" " + name for name in CAPITAL_TREE)]]
    )


@pytest.mark.parametrize(
    "build",
    [
        lambda lm: CapitalProgram(lm=lm),
        lambda lm: cmpnd.Program("other", module=CapitalProgram(lm=lm), lm=lm),
    ],
    ids=["decorated", "decorated-in-constructed"],
)
def test_a_decorated_program_traces_as_the_class_as_written(server, build):
    lm = _lm()
    with _client() as sdk:
        sdk.run_program(build(lm), question="What is the capital of France?")
        sdk.run_program(
            cmpnd.Program("other", module=ProgramHolder(build(lm)), lm=lm), question="What is the capital of France?"
        )

    tree = ["CapitalProgram.forward", " Predict.forward"]
    assert sorted(server.module_trees()) == sorted([tree, ["ProgramHolder.forward", *(" " + name for name in tree)]])


def test_a_subclass_that_overrides_forward_traces_as_itself(server):
    with _client() as sdk:
        sdk.run_program(Shouting(lm=_lm()), question="What is the capital of France?")

    assert server.module_trees() == [["Shouting.forward", " ShoutingBase.forward", "  Predict.forward"]]


def test_a_client_runs_a_programs_module_as_the_trace_root(server):
    """A decorated program and a program around the class written plain record the
    same root and structure."""
    with _client() as sdk:
        sdk.run_program(CapitalProgram(lm=_lm()), question="What is the capital of France?")
        sdk.run_program(
            cmpnd.Program("other", module=PlainCapital(), lm=_lm()), question="What is the capital of France?"
        )

    # Each finished trace leaves at once, so the two can reach the server in either order.
    by_class = {body["metadata_facts"][0]["labels"]["set"]["dspy.module_class"]: body for body in server.trace_bodies()}
    assert set(by_class) == {"CapitalProgram", "PlainCapital"}
    decorated, constructed = by_class["CapitalProgram"], by_class["PlainCapital"]
    assert decorated["started_fact"]["component_signatures"] == constructed["started_fact"]["component_signatures"]
    assert decorated["started_fact"]["signature_summary"] == constructed["started_fact"]["signature_summary"]


def test_optimizing_a_decorated_program_returns_one_of_its_class_with_its_name_and_lm(server):
    program = CapitalProgram(lm=_lm())
    with _client() as sdk:
        result = sdk.optimize_program(program, RolloutOptimizer(), trainset=_trainset())

    assert type(result) is CapitalProgram
    assert result is not program
    assert result.module is not program.module
    assert (result.name, result.lm) == ("capital-qa", program.lm)
    assert {body["started_fact"]["program_id"] for body in server.trace_bodies()} == {"p_CapitalQA012"}


def test_a_program_can_wrap_another_and_the_outer_name_wins(server):
    """A cmpnd.Program can give a program a second name, as for two customers that
    start from one program."""
    wrapper = cmpnd.Program("other", module=CapitalProgram(lm=_lm()), lm=_lm())
    with _client() as sdk:
        sdk.run_program(wrapper, question="What is the capital of France?")
        result = sdk.optimize_program(wrapper, RolloutOptimizer(), trainset=_trainset())

    assert {body["started_fact"]["program_id"] for body in server.trace_bodies()} == {"p_OtherProg012"}
    assert type(result) is cmpnd.Program
    assert result.name == "other"


@cmpnd.program("lm-probe")
class LMProbe(dspy.Module):
    """Records the LM in effect while it runs, with no model call."""

    def __init__(self) -> None:
        super().__init__()
        self.seen: list[Any] = []

    def forward(self, question: str):
        self.seen.append(dspy.settings.lm)
        return dspy.Prediction(answer="Paris")

    async def aforward(self, question: str):
        self.seen.append(dspy.settings.lm)
        return dspy.Prediction(answer="Paris")


def test_the_outermost_programs_lm_wins(server):
    import asyncio

    inner_lm, outer_lm = _lm(), _lm()
    probe = LMProbe(lm=inner_lm)
    wrapper = cmpnd.Program("outer", module=probe, lm=outer_lm)

    wrapper(question="Q")  # a direct call of the outer program
    probe(question="Q")  # a direct call of the inner program
    asyncio.run(wrapper.acall(question="Q"))
    asyncio.run(probe.acall(question="Q"))
    ProgramHolder(probe)(question="Q")  # a plain module sets no program LM
    with _client() as sdk:
        sdk.run_program(wrapper, question="Q")
        sdk.run_program(probe, question="Q")

    assert probe.module.seen == [outer_lm, inner_lm, outer_lm, inner_lm, inner_lm, outer_lm, inner_lm]


def test_a_program_runs_on_its_lm_with_no_global_lm():
    assert dspy.settings.lm is None
    assert CapitalProgram(lm=_lm())(question="What is the capital of France?").answer


# ---------------------------------------------------------------------------
# Packaging a decorated class
# ---------------------------------------------------------------------------


def test_a_decorated_classs_module_is_packaged_as_the_class_as_written():
    """The stored source is the class without the decorator, so a worker can run it
    with no cmpnd.program, and it builds with its own constructor."""
    from cmpnd import packaging

    source = packaging.generate_program_source(CapitalProgram(lm=_lm()).module)

    assert "@cmpnd.program" not in source
    assert "class CapitalProgram(dspy.Module):" in source
    assert "_cmpnd" not in source
    definitions = "\n".join(line for line in source.splitlines() if not line.startswith("CapitalProgram."))
    namespace: dict[str, Any] = {}
    exec(compile(definitions, "<deployed>", "exec"), namespace)  # noqa: S102 — the source this test just generated
    rebuilt = namespace["CapitalProgram"]()
    assert rebuilt.prefix == "Q: "


def test_packaging_a_program_itself_is_refused_with_a_pointer_to_deploy():
    from cmpnd import packaging

    with pytest.raises(ValueError, match="cmpnd.Client.deploy_program\\(program\\) packages that module"):
        packaging.generate_program_source(CapitalProgram(lm=_lm()))


# An alias by assignment, as a user who renames the decorator might write.
named_program = cmpnd.program


@named_program("aliased-qa")
class AliasedProgram(dspy.Module):
    def __init__(self):
        super().__init__()
        self.answer = dspy.Predict(CapitalQA)

    def forward(self, question: str):
        return self.answer(question=question)


def test_an_aliased_decorator_is_dropped_from_the_packaged_source():
    from cmpnd import packaging

    source = packaging.generate_program_source(AliasedProgram(lm=_lm()).module)
    assert "named_program" not in source
    assert "class AliasedProgram(dspy.Module):" in source


def _build_a_locally_decorated_class() -> Any:
    """A class defined inside a function, with the decorator imported there."""
    from cmpnd import program

    @program("local-qa")
    class LocalProgram(dspy.Module):
        def __init__(self):
            super().__init__()
            self.answer = dspy.Predict(CapitalQA)

        def forward(self, question: str):
            return self.answer(question=question)

    return LocalProgram


def test_a_locally_imported_decorator_is_dropped_from_the_packaged_source():
    from cmpnd import packaging

    local_program = _build_a_locally_decorated_class()
    source = packaging.generate_program_source(local_program(lm=_lm()).module)
    assert "@program" not in source
    assert "class LocalProgram(dspy.Module):" in source


def test_a_decorator_that_is_not_cmpnd_program_stays_in_the_packaged_source():
    from cmpnd import packaging

    source = "@program(1)\n@other\nclass A:\n    pass"
    scope = {"program": lambda n: lambda c: c, "other": lambda c: c}
    assert packaging._without_program_decorator(source, scope) == source
    assert (
        packaging._without_program_decorator("@program(1)\nclass A:\n    pass", {}) == "@program(1)\nclass A:\n    pass"
    )
    assert (
        packaging._without_program_decorator("@program(1)\nclass A:\n    pass", {}, decorated=True)
        == "class A:\n    pass"
    )
