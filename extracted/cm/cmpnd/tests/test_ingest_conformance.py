"""Ingest-protocol conformance: real emitted bytes against `docs/ingest-api.yaml`.

The producer-direction counterpart of the execution contract's conformance gate, and
built on the same principle: a hand-written request body is not something a type system
can compile-check, so the gate looks at what actually went on the wire.

Two modes, one set of assertions (`ingest_conformance` has the machinery):

  - **In-process** (the default, and what CI runs). The real `BatchExporter` runs with a
    capturing transport in place of the network. Nothing above the socket is replaced —
    the queue, the batching, the start/finalize coalescing and the gzip are all the
    production path — so the recorded requests are the ones the process would have sent.
  - **From a recorded log**. `CMPND_INGEST_REQUEST_LOG=<path>` aims the identical checks
    at an NDJSON log another producer emitted. Set but unreadable is a FAILURE, not a
    skip: the mode was explicitly asked for.

What the in-process mode can drive is bounded by what the reference producer does, and
that boundary is declared rather than hidden — see `NOT_EXERCISED_BY_THE_SDK`. A gate
that passes because it stopped checking is worse than no gate, so the coverage check
below fails on a route the SDK *does* call that this file forgot to drive.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from unittest import mock
from uuid import uuid4

import pytest

from cmpnd import configuration
from cmpnd.exporter_http import BatchExporter
from cmpnd.models import (
    EvalExampleBuilder,
    EvalRunBuilder,
    EvalRunStatus,
    SpanType,
)
from cmpnd.optimizers.tracker import CandidateData, IterationData, OptimizationTracker
from cmpnd.trace_lifecycle import ClosedSpan, StartedTrace, TraceDraft
from tests.ingest_conformance import (
    MINTED_OPTIMIZATION_RUN_ID,
    CapturingTransport,
    ConformanceError,
    IngestSpec,
    RecordedRequest,
    load_request_log,
    request_log_path,
)

# The run-scoped write path, used to pair reserves with the writes that address them.
# Anchored so it cannot also match a subresource like `.../progress`.
_OPT_RUN_PATH = re.compile(r"^/api/v1/optimizations/[^/]+$")

# EVERY route that carries a run id, subresources included — the terminal write, the
# heartbeat, and anything added later. Separate from the pattern above because the two ask
# different questions: that one finds the authoritative write, this one finds every id the
# producer claimed to be working on. `reserve` is excluded because it is the one path
# segment there that is a verb rather than an id.
_OPT_RUN_SCOPED = re.compile(r"^/api/v1/optimizations/(?!reserve$)([^/]+)(?:/.*)?$")


def _addressed_run_ids(recorded: list[RecordedRequest]) -> set[str]:
    """Every optimization run id this producer addressed, on any run-scoped route."""
    found: set[str] = set()
    for req in recorded:
        match = _OPT_RUN_SCOPED.match(req.path)
        if match is not None:
            found.add(match.group(1))
    return found


# Operations the spec declares that the SDK exporter never calls, each with the reason.
# Listed so the coverage check below is a statement about the reference producer rather
# than an unexplained hole: a route that leaves this list must be driven, and a route
# that enters it must say why.
NOT_EXERCISED_BY_THE_SDK = {
    ("PATCH", "/api/v1/traces/{trace_id}/metadata"): (
        "the SDK sends a trace's metadata only as labels; serve keeps the route for releases that predate labels"
    ),
    ("PATCH", "/api/v1/traces/{trace_id}/labels"): (
        "the exporter has no method for it; `cmpnd traces update` calls it through the "
        "CLI's own client, out-of-band, to stamp a correlation id learned after the run"
    ),
    ("POST", "/api/v1/optimizations/{optimization_run_id}/progress"): (
        "an accepted alias — the exporter uses the PATCH verb on this path"
    ),
    ("PATCH", "/api/v1/optimizations/{optimization_run_id}"): (
        "an accepted alias — the exporter uses PUT for the terminal write"
    ),
    ("PUT", "/api/v1/optimizations/{optimization_run_id}/checkpoint"): (
        "a capability difference, not an alias and not a harness limitation: the SDK's "
        "optimizer runs in the user's own process, and a run continues from the state GEPA "
        "saved in its `log_dir`, so the SDK hands serve no state. The route serves the "
        "hosted optimizer, whose task can be taken away mid-run: it pushes its own "
        "checkpoints (optimizer/internal/runreport/checkpoint.go) and proves it through its "
        "recorded request log. Pointing the SDK lane at a route the reference producer "
        "never calls would raise the coverage count and make this list's statement false"
    ),
    ("GET", "/api/v1/optimizations/{optimization_run_id}/program"): (
        "a capability difference of the same kind: the SDK's optimizer runs the user's "
        "program in the user's own process, so it already holds the program. The route "
        "serves the hosted optimizer, which keeps no copy of the program and reads it back "
        "under a run key serve issued, which no reserved credential holds"
    ),
    ("POST", "/api/v1/optimizations/{optimization_run_id}/egress"): (
        "a capability difference of the same kind as the checkpoint above, pointed the "
        "other way: this route exists so a producer that holds NO provider credential can "
        "still reflect, and the SDK's optimizer holds the user's own — dspy is configured "
        "with it in the same process. Asking serve to make a call this "
        "producer can make itself would add a network hop and a broker to a credential it "
        "already has. Its caller is the optimizer tier that runs a tenant's search "
        "without holding that tenant's credential, so this lane is not where it is proven"
    ),
    ("POST", "/api/v1/eval-runs/{eval_run_id}/examples"): (
        "a capability difference of the same kind: the SDK records its own evaluations "
        "through POST /api/v1/evals in one write. The route serves the hosted optimizer "
        "running an eval serve started, which pushes each example's result under that "
        "run's own key as it scores it"
    ),
    ("PUT", "/api/v1/eval-runs/{eval_run_id}/examples"): (
        "the settle of the same hosted eval run's pushed results, which the SDK never pushes"
    ),
    ("GET", "/api/v1/datasets/check/{dataset_hash}"): (
        "issued by cmpnd.dataset_sync on its own httpx client, not through the "
        "exporter's transport, so this harness cannot capture it"
    ),
}


@pytest.fixture(scope="session")
def spec() -> IngestSpec:
    return IngestSpec.load()


@pytest.fixture
def config() -> configuration.Config:
    return configuration.Config(
        api_key="k_conformance",
        endpoint="https://ingest.invalid",
        project_tags=["conformance"],
        # One record per flush would still be correct, but batching is part of what is
        # being validated (several traces share one /traces body), so the batch ceiling is
        # left at its default and the flushes are driven explicitly instead.
        flush_interval_seconds=0.05,
    )


def _span(trace: StartedTrace, *, name: str = "predict") -> ClosedSpan:
    span = trace.open_span(name, SpanType.PREDICT)
    span.signature_name = "QA"
    span.signature_input_fields = ["question"]
    span.signature_output_fields = ["answer"]
    span.signature_input_field_types = ["str"]
    span.signature_output_field_types = ["str"]
    span.model_name = "openai/gpt-4o"
    span.model_provider = "openai"
    span.prompt_tokens = 100
    span.completion_tokens = 50
    span.total_tokens = 150
    span.cost = 0.005
    span.set_inputs({"question": "What is 2+2?"})
    span.set_outputs({"answer": "4"})
    return span.close()


def _trace(*, streaming: bool = False) -> StartedTrace:
    return TraceDraft(
        module_class="QAProgram",
        signature_name="QA",
        signature_input_fields=["question"],
        signature_output_fields=["answer"],
        signature_input_field_types=["str"],
        signature_output_field_types=["str"],
        signature_summary="question -> answer",
        root_span_type="predict",
        streaming=streaming,
        tags={"suite": "conformance"},
        metadata={"external_id": "abc-123"},
    ).start()


def _tracker() -> OptimizationTracker:
    trk = OptimizationTracker(
        optimizer_type="gepa",
        program_name="QAProgram",
        config={"auto": "light", "components": [{"name": "predict", "inputs": ["question"], "outputs": ["answer"]}]},
        model_name="openai/gpt-4o",
        reflection_model_name="openai/gpt-4o",
        valset_hash="0123456789abcdef",
        component_signature_hash="fedcba9876543210",
    )
    trk.max_metric_calls = 200
    trk.current_metric_calls = 40
    trk.metric_name = "exact_match"
    trk.metric_hash = "a1b2c3d4e5f60718"

    iteration = IterationData(iteration=0, candidate_idx=0, components_updated=["predict"])
    iteration.eval_batch_size = 2
    iteration.eval_scores = [1.0, 0.0]
    iteration.eval_trace_ids = [uuid4()]
    iteration.reflective_dataset = {"predict": [{"Inputs": {"question": "2+2?"}, "Feedback": "wrong"}]}
    iteration.parent_instructions = {"predict": "Answer."}
    iteration.proposed_instructions = {"predict": "Answer carefully."}
    iteration.accepted = True
    iteration.result_candidate_idx = 1
    iteration.proposal_eval_trace_ids = [uuid4()]
    iteration.finalize()
    trk.iterations.append(iteration)

    trk.candidates.append(
        CandidateData(
            candidate_idx=0,
            instructions={"predict": "Answer."},
            parent_indices=[],
            val_aggregate_score=0.5,
            val_subscores=[1.0, 0.0],
            is_pareto_member=True,
        )
    )
    trk.candidates.append(
        CandidateData(
            candidate_idx=1,
            instructions={"predict": "Answer carefully."},
            # Two parents: a merge proposal, and the one lineage shape that a single
            # `parent_idx` cannot express.
            parent_indices=[0, 0],
            val_aggregate_score=0.75,
            val_subscores=[1.0, 0.5],
        )
    )
    trk.best_candidate_idx = 1
    trk.best_score = 0.75
    trk.pareto_frontier = [0, 1]
    return trk


def _eval_run() -> EvalRunBuilder:
    now = datetime.now(timezone.utc)
    run = EvalRunBuilder(
        start_time=now,
        program_id="p_3pQr7t8sK2mN",
        module_class="QAProgram",
        metric_name="exact_match",
        dataset_hash="0123456789abcdef",
        dataset_size=2,
        signature_summary="question -> answer",
        model_name="openai/gpt-4o",
        model_provider="openai",
    )
    example = EvalExampleBuilder(eval_run_id=None, example_index=0, trace_id=uuid4())
    example.set_result(score=1.0, passed=True, actual_output={"answer": "4"}, total_tokens=150, cost=0.005)
    run.add_example_result(example)
    return run


def _drive_the_reference_producer(config: configuration.Config) -> list[RecordedRequest]:
    """Run the real exporter through every route it implements, and record the bytes."""
    transport = CapturingTransport()
    exporter = BatchExporter(config, transport=transport)
    # --- the batch trace shape: two traces, then one, so both routes are driven. A
    # --- finished trace leaves at once, so the two are queued before the lane starts,
    # --- and its first turn takes them together.
    for _ in range(2):
        batched = _trace()
        exporter.export_trace(batched.end([_span(batched)]))
    exporter.start()
    try:
        assert exporter.flush(timeout=10)

        single = _trace()
        exporter.export_trace(single.end([_span(single)]))
        assert exporter.flush(timeout=10)

        # --- the streaming shape: start, spans, finalize, each in its own flush so
        # --- the coalescing that drops a same-flush start does not swallow it
        streamed = _trace(streaming=True)
        exporter.export_trace_start(streamed.start_record())
        assert exporter.flush(timeout=10)
        span = _span(streamed)
        exporter.export_span(span)
        assert exporter.flush(timeout=10)
        exporter.export_trace_finalize(streamed.end([span]))
        assert exporter.flush(timeout=10)

        # --- an optimization run: reserve + create (synchronous), heartbeat, terminal ---
        trk = _tracker()
        trk.optimization_run_id = exporter.export_optimization_start(trk)
        exporter.export_optimization_progress(trk)
        assert exporter.flush(timeout=10)
        # --- its record: a resumed run begins an attempt, rows stream, the settle counts them ---
        attempt, sequence = exporter.begin_optimization_record_attempt(trk.optimization_run_id, 0)
        trk._record = exporter.open_optimization_record(
            trk.optimization_run_id, attempt=attempt, next_sequence=sequence
        )
        trk._stream_rows()
        assert trk._record.flush(10)
        exporter.export_optimization_complete(trk)
        assert exporter.flush(timeout=10)

        # --- an eval run: create (synchronous), terminal write ---
        run = _eval_run()
        run.eval_run_id = exporter.export_eval_start(run)
        run.finalize(overall_score=1.0, status=EvalRunStatus.COMPLETED)
        exporter.export_eval_run(run)
        assert exporter.flush(timeout=10)
    finally:
        exporter.shutdown(timeout=10)
    return transport.requests


@pytest.fixture(scope="module")
def recorded(request) -> list[RecordedRequest]:
    """The requests under test: another producer's log when one is supplied, else ours."""
    path = request_log_path()
    if path is not None:
        return load_request_log(path)
    cfg = configuration.Config(
        api_key="k_conformance",
        endpoint="https://ingest.invalid",
        project_tags=["conformance"],
        flush_interval_seconds=0.05,
    )
    return _drive_the_reference_producer(cfg)


def test_the_producer_emits_at_least_one_request(recorded):
    assert recorded, "no requests were recorded; there is nothing to validate"


def test_every_emitted_request_conforms(spec, recorded):
    """The gate. Each recorded request is resolved onto its declared operation and its
    path parameters and body are validated against that operation's schemas."""
    failures: list[str] = []
    for req in recorded:
        try:
            spec.validate(req)
        except ConformanceError as err:
            failures.append(str(err))
    if failures:
        pytest.fail("\n\n".join(failures))


def test_every_route_the_sdk_implements_is_driven(spec, recorded):
    """Coverage, so a route this file forgets to exercise is a failure rather than a
    silent hole. Skipped in recorded-log mode: another producer implements the subset it
    implements, and this assertion is about the reference producer."""
    if request_log_path() is not None:
        pytest.skip("coverage is asserted against the reference producer, not a supplied log")
    driven = {(req.method, spec.match(req.method, req.path)[0]) for req in recorded}
    assert driven, "no operations resolved"
    missing = [op for op in spec.operations() if op not in driven and op not in NOT_EXERCISED_BY_THE_SDK]
    assert not missing, (
        "the spec declares operations the reference producer implements but this "
        f"harness never drove: {sorted(missing)}"
    )


def test_every_write_is_gzipped_and_declares_it(recorded):
    """The contract says a body may be gzipped and that serve inflates transparently.
    The reference producer gzips all of them, and the `Content-Encoding` header is what
    makes that readable rather than a corrupt body — so the header and the actual
    encoding are checked together, not the header alone."""
    if request_log_path() is not None:
        pytest.skip("a recorded log carries decoded bodies; the wire encoding is not observable here")
    for req in recorded:
        if req.method == "GET":
            continue
        assert req.headers.get("content-encoding") == "gzip", f"{req} was not gzipped"
        assert "application/json" in req.headers.get("content-type", ""), f"{req} did not declare JSON"


def test_the_optimization_create_addresses_a_reserved_id(spec, recorded):
    """Identity is separate from creation, asserted on the wire rather than left to the
    schema — because it is the whole reason every write on this surface is idempotent.

    A producer must arrive at an id before it writes one, and then write to that id. Two
    failures this catches: a producer that reserves per write rather than per run, which
    turns a retry into a fork, and one that writes to more ids than anything minted.

    **Reserving is one of two ways to hold an id, and a producer holding a run-scoped
    credential cannot use it** — `POST /optimizations/reserve` is a deliberate 403 for one,
    so that a credential cannot mint its own successor. Such a producer is *handed* its id
    by whoever minted it and writes to that. Only the reference producer, which mints its
    own, is held to reserving first.

    What survives both shapes is one run, one id — and that is asserted over EVERY
    run-scoped route rather than over the terminal write alone. A producer whose heartbeat
    addresses one run and whose terminal `PUT` addresses another has split one run in two,
    and it is the terminal write that would land somewhere nobody is watching. Counting
    distinct written ids cannot see that; comparing the ids across routes can.

    The one thing this cannot check against a supplied log is that the id a producer wrote
    to is the id it was *given*: a reserve's answer is a response body, and the log carries
    requests. In-process, where the transport mints it, that comparison IS available and is
    made below."""
    reserves = [r for r in recorded if r.method == "POST" and r.path == "/api/v1/optimizations/reserve"]
    writes = [r for r in recorded if r.method == "PUT" and _OPT_RUN_PATH.match(r.path)]
    addressed = _addressed_run_ids(recorded)
    if not reserves and not writes:
        pytest.skip("this producer records no optimization runs")
    if not reserves and request_log_path() is not None:
        assert writes, "a run was addressed but its record was never written"
        assert len(addressed) == 1, (
            f"a producer that was handed its run id worked on {len(addressed)} of them: "
            f"{sorted(addressed)} — one run has one id, whoever minted it. The terminal write "
            f"addressed {sorted({r.path.rsplit('/', 1)[-1] for r in writes})}"
        )
        return
    assert reserves, "optimization runs were written without an id ever being reserved"
    assert writes, "an id was reserved and no run was ever written to it"
    written = {r.path.rsplit("/", 1)[-1] for r in writes}
    assert len(written) == len(reserves), (
        f"{len(reserves)} reservations for {len(written)} run id(s): a producer reserves "
        "once per run, not once per write — re-reserving on a retry forks the run"
    )
    if request_log_path() is None:
        # In-process the transport mints every reservation as one known id, so "wrote to a
        # reserved id" is checkable here and only here — including on the routes that are
        # not the write.
        assert addressed == {MINTED_OPTIMIZATION_RUN_ID}, (
            f"the producer addressed {sorted(addressed)} but the only id it was ever handed "
            f"is {MINTED_OPTIMIZATION_RUN_ID}"
        )


def test_the_signature_hash_is_absent_or_a_quoted_decimal_string(recorded):
    """A record names its program by ``program_id``, so the SDK sends no signature hash.
    A supplied log from another producer may still carry one. A JSON number above 2^53
    loses precision through any untyped decode path, which is why the contract carries
    this signed int64 as a string, so every value such a log carries is asserted to be
    one rather than left to the schema's permissive back-compat arm."""
    seen = 0
    for req in recorded:
        for value in _walk(req.body, "program_signature_hash"):
            seen += 1
            assert value is None or isinstance(value, str), (
                f"{req}: program_signature_hash is {type(value).__name__}, want a quoted decimal string"
            )
    if request_log_path() is None:
        assert not seen, "the SDK sent program_signature_hash; a record names its program by program_id"


def test_every_key_a_run_record_carries_is_declared(spec, recorded):
    """Every key a written run record, its iterations and its candidates carry is a
    property the spec names.

    The validator cannot ask this: these components are `additionalProperties: true`,
    because serve decodes into typed structs and drops a key no field names. That drop is
    silent, so a producer key the spec never got told about is a field serve never
    stores. In recorded-log mode this holds another producer, such as the search
    process, to the same names."""
    writes = [r for r in recorded if r.method == "PUT" and _OPT_RUN_PATH.match(r.path)]
    if not writes:
        pytest.skip("this producer records no optimization runs")
    declared = {
        name: set(spec.component(name)["properties"])
        for name in ("OptimizationRun", "OptimizationIteration", "OptimizationCandidate")
    }
    undeclared: set[str] = set()
    rows = 0
    for req in writes:
        undeclared.update(f"OptimizationRun.{k}" for k in set(req.body) - declared["OptimizationRun"])
        for part, component in (("iterations", "OptimizationIteration"), ("candidates", "OptimizationCandidate")):
            for row in req.body.get(part) or []:
                rows += 1
                undeclared.update(f"{component}.{k}" for k in set(row) - declared[component])
    assert rows, "no written record carried an iteration or a candidate; the check above checked nothing"
    assert not undeclared, f"keys the spec does not declare: {sorted(undeclared)}"


def _walk(node, key):
    """Every value stored under `key` anywhere in a decoded body."""
    if isinstance(node, dict):
        for k, v in node.items():
            if k == key:
                yield v
            else:
                yield from _walk(v, key)
    elif isinstance(node, list):
        for item in node:
            yield from _walk(item, key)


def test_the_never_started_terminal_path_conforms(spec, config):
    """A tracker that never called start() still records its run (CMP-755).

    It has no special path to get wrong: the terminal flush reserves an id and writes
    the finished record to it — the same declared pair of calls a started run makes.
    What this pins is that no third shape reaches the wire: no id the producer
    invented, and no sentinel standing in for one it never asked for."""
    transport = CapturingTransport()
    exporter = BatchExporter(config, transport=transport)
    exporter.start()
    trk = _tracker()
    try:
        with mock.patch("cmpnd.exporter.get_exporter", return_value=exporter):
            trk._flush_terminal()  # pyright: ignore[reportPrivateUsage]
        assert exporter.flush(timeout=10)
    finally:
        exporter.shutdown(timeout=10)
    assert transport.requests, "the never-started path emitted nothing"
    for req in transport.requests:
        spec.validate(req)
    assert [(r.method, r.path) for r in transport.requests] == [
        ("POST", "/api/v1/optimizations/reserve"),
        ("PUT", f"/api/v1/optimizations/{MINTED_OPTIMIZATION_RUN_ID}"),
    ], "the never-started path must reserve an id and write the run to it"


def test_the_interrupted_whole_record_conforms(spec, config):
    """`interrupted` is a value on this contract, not a local convention.

    A producer whose work stopped where a re-run would continue *this* run reports the
    whole record with a non-terminal status. That only means anything if the spec
    declares the value: an undeclared one is stored as `running`, silently, and the
    run would read as still progressing — which is the state the report exists to
    correct. So the check is the emitted bytes against the declared enum, on the same
    route the terminal write uses.
    """
    transport = CapturingTransport()
    exporter = BatchExporter(config, transport=transport)
    exporter.start()
    trk = _tracker()
    try:
        trk.optimization_run_id = exporter.export_optimization_start(trk)
        trk.set_interrupted(RuntimeError("the host went away"))
        exporter.export_optimization_run(trk)
        assert exporter.flush(timeout=10)
    finally:
        exporter.shutdown(timeout=10)
    for req in transport.requests:
        spec.validate(req)
    written = [r for r in transport.requests if r.method == "PUT" and _OPT_RUN_PATH.match(r.path)]
    assert [r.body.get("status") for r in written] == ["running", "interrupted"], (
        "the run must be created running and then reported interrupted on the same route"
    )
    interrupted = written[-1]
    assert interrupted.body.get("error_message") == "the host went away", interrupted.body.get("error_message")
    # Not over, so no end_time: the reason says why it is not progressing, not that it
    # finished. A stamped end_time would make an open run render as a closed one.
    assert interrupted.body.get("end_time") is None, interrupted.body.get("end_time")
    # The whole record, not a heartbeat — the children are what a narrow patch drops.
    assert interrupted.body.get("iterations"), "the interrupted record carried no iterations"
    assert interrupted.body.get("candidates"), "the interrupted record carried no candidates"


def test_a_malformed_request_log_fails_rather_than_being_skipped(tmp_path):
    """The recorded-log reader's own contract: a log this harness silently drops half of
    would be a gate that passes because it stopped reading."""
    path = tmp_path / "requests.ndjson"
    path.write_text('{"method": "POST", "path": "/api/v1/traces", "body": {}}\nnot json\n')
    with pytest.raises(ConformanceError):
        load_request_log(path)


def test_an_undeclared_route_is_a_conformance_failure(spec):
    """A producer calling a route the spec does not declare is exactly the drift this
    gate exists to catch, so "no schema, nothing to check" must not be the answer."""
    with pytest.raises(ConformanceError):
        spec.validate(RecordedRequest(method="POST", path="/api/v1/somewhere-else", body={}))


def test_the_recorded_log_round_trips(spec, tmp_path):
    """The two modes read the same bytes: a log written from an in-process capture
    validates identically to the capture it came from. Without this, the recorded-log
    path could rot unnoticed while the optimizer's lane depends on it."""
    if request_log_path() is not None:
        pytest.skip("already running against a supplied log")
    cfg = configuration.Config(api_key="k", endpoint="https://ingest.invalid", flush_interval_seconds=0.05)
    captured = _drive_the_reference_producer(cfg)
    path = tmp_path / "requests.ndjson"
    with open(path, "w") as handle:
        for req in captured:
            handle.write(json.dumps({"method": req.method, "path": req.path, "body": req.body}) + "\n")
    for req in load_request_log(path):
        spec.validate(req)


@pytest.mark.parametrize("streaming", [False, True], ids=["whole", "streamed"])
def test_a_trace_built_by_hand_reports_its_facts(spec, config, streaming):
    """A user who builds a trace with the public lifecycle, and nothing else, sends the
    bodies serve requires: the start and the whole trace carry the started fact, and
    the finalize and the whole trace carry the completion fact."""
    from cmpnd import SpanType
    from cmpnd.trace_lifecycle import TraceDraft, submit

    transport = CapturingTransport()
    exporter = BatchExporter(config, transport=transport)
    exporter.start()
    try:
        trace = TraceDraft(module_class="HandBuilt", streaming=streaming).start()
        exporter.export_trace_start(trace.start_record())
        # A start flushed with its whole trace rides inside it, so it goes first here.
        assert exporter.flush(timeout=10)
        root = trace.open_span("HandBuilt.forward", SpanType.MODULE)
        root.set_inputs({"question": "What is 2+2?"})
        child = trace.open_span("lookup", SpanType.TOOL, parent=root)
        spans = [child.close(), root.close()]
        if streaming:
            for span in spans:
                exporter.export_span(span)
        trace.change_labels(set={"env": "docs"})
        submit(trace.end(spans), exporter)
        assert exporter.flush(timeout=10)
    finally:
        exporter.shutdown(timeout=10)

    for req in transport.requests:
        spec.validate(req)
    bodies = {"whole" if r.path == "/api/v1/traces" else r.path.rsplit("/", 1)[-1]: r.body for r in transport.requests}
    assert "started_fact" in bodies["start"]
    if streaming:
        assert set(bodies) == {"start", "spans", "finalize"}
        assert bodies["finalize"]["completion_fact"]["status"] == "ok"
    else:
        assert set(bodies) == {"start", "whole"}
        assert bodies["whole"]["started_fact"] == bodies["start"]["started_fact"]
        assert bodies["whole"]["completion_fact"]["status"] == "ok"
        assert [span["name"] for span in bodies["whole"]["spans"]] == ["lookup", "HandBuilt.forward"]
