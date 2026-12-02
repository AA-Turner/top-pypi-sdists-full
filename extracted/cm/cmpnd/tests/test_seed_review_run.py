"""Unit tests for the review-app optimization seed helpers (scripts/seed_review_run.py).

Covers the pure payload-shaping that plants the interrupted (running) + failed
lifecycle runs alongside the captured completed run, so every review app shows
all three optimization lifecycle states on one program (CMP-414). The running
run is the completed run's mid-flight twin, frozen after iteration 2 and sharing
its GEPA log_dir (CMP-442). No network.
"""

from __future__ import annotations

import datetime
import gzip
import importlib.util
import json
import pathlib

_SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "seed_review_run.py"
_spec = importlib.util.spec_from_file_location("seed_review_run", _SCRIPT)
assert _spec and _spec.loader
seed = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(seed)

_HASH = "-935109221252960526"


def _base_completed() -> dict:
    # Mirrors the captured review_run fixture shape: 9 iterations, 4 candidates
    # discovered at ascending metric-call counts, best = candidate 1 (val 0.9,
    # discovered at call 40 — i.e. by iteration 2).
    return {
        "optimization_run_id": "op_captured",
        "status": "completed",
        "program_signature_hash": _HASH,
        "start_time": "2026-07-06T23:07:51.848932+00:00",
        "end_time": "2026-07-06T23:08:25.825694+00:00",
        "duration_ms": 33976,
        "best_candidate_idx": 1,
        "best_score": 0.9,
        "current_metric_calls": 145,
        "max_metric_calls": 145,
        "total_iterations": 9,
        "total_candidates": 4,
        "candidates": [
            {"candidate_idx": 0, "discovery_iteration": 0},
            {"candidate_idx": 1, "discovery_iteration": 40},
            {"candidate_idx": 2, "discovery_iteration": 95},
            {"candidate_idx": 3, "discovery_iteration": 125},
        ],
        "iterations": [{"iteration_number": n} for n in range(1, 10)],
        "pareto_frontier": [0, 1, 2, 3],
        "config": {"seed": 0, "max_metric_calls": 120},
        "project_tags": ["captured-tag"],
        "project": "captured",
    }


def test_transform_stamps_lifecycle_tags_and_preserves_hash():
    out = seed._transform(_base_completed(), {}, datetime.timedelta(0), "op_RESERVED0001", seed._TAGS_RUNNING)
    assert out["project_tags"] == seed._TAGS_RUNNING
    assert out["project"] == "seed-data"
    # The id comes from a reservation the caller already holds; _transform stamps it
    # so every replayed trace links to the same run.
    assert out["optimization_run_id"] == "op_RESERVED0001"
    # The captured hash is not a UUID and survives the transform as the SDK sent
    # it. The seeded runs share a program by the p_ id _declare_program stamps.
    assert out["program_signature_hash"] == _HASH


def test_tag_sets_share_seed_data_and_differ_by_role():
    # seed-data marks every seeded row; golden-path marks ONLY the CMP-634 demo
    # beats — the completed committee run carries it, the lifecycle running/failed
    # twins do not, so ?tags=golden-path stays scoped to the demo tenant.
    assert seed._SEED_TAGS == ["seed-data"]
    assert seed._TAGS_COMPLETE == seed._SEED_TAGS + [seed._GOLDEN_PATH, "lifecycle-complete"]
    assert seed._TAGS_RUNNING == seed._SEED_TAGS + ["lifecycle-running"]
    assert seed._TAGS_FAILED == seed._SEED_TAGS + ["lifecycle-failed"]
    assert seed._GOLDEN_PATH not in seed._TAGS_RUNNING
    assert seed._GOLDEN_PATH not in seed._TAGS_FAILED


def test_interrupted_variant_is_rich_midflight():
    v = seed._interrupted_variant(_base_completed())
    assert v["status"] == "running"
    assert v["end_time"] is None
    assert v["duration_ms"] is None
    assert not v["error_message"]
    # Frozen after iteration 2, with real (not cleared) detail: the first two
    # iterations and the candidates discovered by the interrupt (seed + first
    # accepted), so it reads like a run stopped partway, not an empty shell.
    assert v["total_iterations"] == seed._INTERRUPT_ITERATIONS == 2
    assert len(v["iterations"]) == 2
    assert [c["candidate_idx"] for c in v["candidates"]] == [0, 1]
    assert v["total_candidates"] == 2
    assert v["pareto_frontier"] == [0, 1]  # trimmed to the discovered candidates
    # Partial budget, and the best candidate (idx 1) is already found by iter 2.
    assert v["current_metric_calls"] == seed._INTERRUPT_METRIC_CALLS < v["max_metric_calls"]
    assert v["best_candidate_idx"] == 1
    assert v["best_score"] == 0.9
    assert v["program_signature_hash"] == _HASH


def test_interrupted_variant_shares_log_dir_with_completed():
    # The completed run and its interrupted twin key on the same GEPA log_dir so
    # they read as one job split by a crash (CMP-442).
    completed = seed._with_log_dir(_base_completed())
    interrupted = seed._interrupted_variant(_base_completed())
    assert completed["config"]["log_dir"] == seed._LOG_DIR
    assert interrupted["config"]["log_dir"] == seed._LOG_DIR


def test_failed_variant_has_explicit_intentional_error():
    v = seed._lifecycle_variant(_base_completed(), "failed")
    assert v["status"] == "failed"
    assert v["error_message"]  # non-empty so the failure never reads as an incident
    assert v["program_signature_hash"] == _HASH


def test_variant_does_not_mutate_input():
    base = _base_completed()
    seed._interrupted_variant(base)
    seed._lifecycle_variant(base, "failed")
    seed._with_log_dir(base)
    assert base["status"] == "completed"
    assert base["end_time"]
    assert len(base["candidates"]) == 4
    assert len(base["iterations"]) == 9
    assert "log_dir" not in base["config"]


_PROGRAM_ID = "p_0123456789Ab"


def test_declare_program_stamps_the_id_on_a_copy():
    base = _base_completed()
    out = seed._declare_program(base, _PROGRAM_ID)
    assert out["program_id"] == _PROGRAM_ID
    assert "program_id" not in base
    # No program to declare leaves the payload undeclared rather than inventing one.
    assert "program_id" not in seed._declare_program(base, None)


_TRACE_KEYS = {"trace_id", "schema_version", "started_fact", "completion_fact", "metadata_facts", "spans"}


def _trace(trace_id: str, module_class: str, program_id: str | None = None) -> dict:
    started = {"fact_id": "f-" + trace_id, "start_time": "2026-07-06T23:07:51+00:00"}
    if program_id is not None:
        started["program_id"] = program_id
    return {
        "trace_id": trace_id,
        "schema_version": 1,
        "started_fact": started,
        "metadata_facts": [{"fact_id": "m-" + trace_id, "labels": {"set": {"dspy.module_class": module_class}}}],
        "spans": [{"span_id": "s-" + trace_id, "program_signature_hash": _HASH}],
    }


def test_program_traces_are_the_root_module_class_of_the_run():
    traces = [_trace("a", "Predict"), _trace("b", "GEPA")]
    out = seed._declare_program_traces(traces, "Predict", _PROGRAM_ID)
    assert out[0]["started_fact"]["program_id"] == _PROGRAM_ID
    # Each span carries its own program reference.
    assert out[0]["spans"][0]["program_id"] == _PROGRAM_ID
    # The optimizer's own traces belong to no program.
    assert "program_id" not in out[1]["started_fact"]
    assert "program_id" not in out[1]["spans"][0]
    # The captured traces stay as captured, for the next replay.
    assert "program_id" not in traces[0]["started_fact"]


def test_captured_traces_carry_only_facts_and_spans():
    parts = json.loads(gzip.decompress(seed._FIXTURE.read_bytes()))
    traces = [t for p in parts if p["kind"] == "traces_batch" for t in p["payload"]]
    assert traces
    for trace in traces:
        assert set(trace) <= _TRACE_KEYS
        assert trace["started_fact"]["start_time"]
    assert {seed._module_class(t) for t in traces} == {"Predict", "GEPA"}
    for trace in traces:
        for span in trace["spans"]:
            assert not {"tags", "project_tags", "project"} & set(span)


def test_replayed_traces_stamp_the_lifecycle_projects_and_drop_eval_links():
    parts = json.loads(gzip.decompress(seed._FIXTURE.read_bytes()))
    trace = next(t for p in parts if p["kind"] == "traces_batch" for t in p["payload"])
    out = seed._transform(trace, {}, datetime.timedelta(0), "op_RESERVED0001", seed._TAGS_RUNNING)
    [labels] = [fact["labels"]["set"] for fact in out["metadata_facts"]]
    assert labels["project"] == seed._TAGS_RUNNING
    assert out["started_fact"]["eval_run_id"] is None
    # Labels live on the trace's metadata facts, so no span carries any.
    for span in out["spans"]:
        assert not {"tags", "project_tags", "project"} & set(span)


def test_ensure_program_resolves_the_name_by_put(monkeypatch):
    sent: list[tuple[str, str]] = []

    def fake_post(endpoint, path, payload, api_key, method="POST"):
        sent.append((method, path))
        return 200, {"program_id": _PROGRAM_ID, "name": "committee-extractor", "created": False, "trashed": False}

    monkeypatch.setattr(seed, "_post", fake_post)
    assert seed._ensure_program("http://serve.test", "k", "committee-extractor") == _PROGRAM_ID
    assert sent == [("PUT", "/api/v1/programs/by-name/committee-extractor")]


def test_ensure_program_is_non_gating(monkeypatch):
    def failing_post(*_args, **_kwargs):
        raise OSError("connection refused")

    monkeypatch.setattr(seed, "_post", failing_post)
    assert seed._ensure_program("http://serve.test", "k", "committee-extractor") is None


def test_create_deployment_names_the_program_by_id(monkeypatch):
    bodies: list[dict] = []

    def fake_post(endpoint, path, payload, api_key, method="POST"):
        assert path == "/api/v1/deployments"
        bodies.append(payload)
        return 201, {"deployment_id": "d_0123456789Ab"}

    monkeypatch.setattr(seed, "_post", fake_post)
    assert seed._create_deployment("http://serve.test", "k", _PROGRAM_ID) == "d_0123456789Ab"
    assert bodies[0]["program_id"] == _PROGRAM_ID
    assert "program_signature_hash" not in bodies[0]


def test_stamp_deployments_keys_on_the_program_id():
    asked: list[str] = []

    def dep_for(program_id: str) -> str:
        asked.append(program_id)
        return "d_" + program_id[2:]

    traces = [_trace(str(i), "Predict", _PROGRAM_ID) for i in range(3)]
    traces.append(_trace("undeclared", "Predict"))
    seed._stamp_deployments(traces, dep_for)
    # Every third trace stays unstamped, and a trace with no program id is never stamped.
    assert [t["started_fact"].get("deployment_id") for t in traces] == [None, "d_0123456789Ab", "d_0123456789Ab", None]
    assert [t["spans"][0].get("deployment_id") for t in traces] == [None, "d_0123456789Ab", "d_0123456789Ab", None]
    assert set(asked) == {_PROGRAM_ID}


def test_built_traces_carry_only_facts_and_spans():
    now = datetime.datetime.now(datetime.timezone.utc)
    built = [
        seed._notebook_trace(now),
        seed._notebook_trace_in_progress(now),
        seed._replay_flat_fixture(seed._REACT_COMMITTEE_FIXTURE, now, "ReAct", seed._SEED_TAGS),
    ]
    for trace in built:
        assert set(trace) <= _TRACE_KEYS
        assert seed._module_class(trace) in {"RLM", "ReAct"}
        assert all(span["trace_id"] == trace["trace_id"] for span in trace["spans"])
    # A live notebook has not closed, so it sends no completion.
    assert "completion_fact" not in built[1]
