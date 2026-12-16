"""The SDK and independent producers share a self-contained submission fixture."""

from __future__ import annotations

import json
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID

import jsonschema
import pytest

from cmpnd import labels as trace_labels
from cmpnd.models import LMUsageObservationV1, SpanType
from cmpnd.trace_lifecycle import TraceDraft
from cmpnd_ingest.bodies import completed_trace_body, span_body, span_start_body, trace_finalize_body, trace_start_body
from tests._lifecycle import lone_span, start_of

SCHEMAS = Path(__file__).resolve().parents[2] / "docs/schemas"
FIXTURE = SCHEMAS / "span-submission-producer-fixture.json"
START = datetime(2020, 1, 2, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def fixture_releases(monkeypatch: pytest.MonkeyPatch) -> None:
    """The DSPy and SDK releases the fixture's labels name, whatever is installed."""
    monkeypatch.setattr(trace_labels, "dspy_version", lambda: "3.0.4")
    monkeypatch.setattr(trace_labels, "sdk_version", lambda: "0.80.0")


def producer_fixture():
    trace = TraceDraft(
        trace_id=UUID("12b1e16b-5d35-421e-9c12-056f9cecdcf7"),
        module_class="Answer",
        program_id="p_0123456789Ab",
        deployment_id="d_0123456789Ab",
        deployment_run_id="dr_0123456789Ab",
        optimization_run_id="op_0123456789Ab",
        eval_run_id="ev_0123456789Ab",
        compiled_from_run_id="op_ABCDEFGHIJKL",
        tags={"source": "producer"},
        project_tags=["reports"],
        root_span_type="lm_call",
    ).start(at=START)
    open_span = trace.open_span("Answer LM", SpanType.LM_CALL, at=START)
    open_span.span_id = UUID("95dc0ec5-2710-4adb-b07e-2ad07637c358")
    open_span.model_name = "example/model"
    open_span.inputs = {"question": "hello"}
    open_span.outputs = {"answer": "world"}
    open_span.prompt_tokens = 3
    open_span.completion_tokens = 2
    open_span.total_tokens = 5
    open_span.lm_usage = LMUsageObservationV1(
        source_observation_id="adf90988-1ac4-4e57-a34f-38bb16ccb525",
        observed_at=START + timedelta(seconds=1),
        usage_reported=True,
        usage_raw={"prompt_tokens": 3, "completion_tokens": 2},
        model_requested="example/model",
        prompt_tokens=3,
        completion_tokens=2,
        total_tokens=5,
        outcome="success",
    )
    span = open_span.close(at=START + timedelta(seconds=1))
    completed = trace.end([span], at=START + timedelta(seconds=1))
    # The fixture's fact ids are fixed; a producer mints its own.
    started = replace(completed.started, fact_id=UUID("3996ef81-bd2c-4e4b-af9d-78c271ab348b"))
    metadata = tuple(replace(fact, fact_id=UUID("61a362cb-1455-4233-96c7-fb36a0e51934")) for fact in completed.metadata)
    completion = replace(completed.completion, fact_id=UUID("0d1649b6-b1d4-4dce-92f5-45e9bb6ba99d"))
    completed = replace(completed, started=started, metadata=metadata, completion=completion)
    empty = lone_span("empty", trace_id=trace.trace_id, at=START)
    empty.span_id = UUID("d6caf733-46c3-41e6-bc44-63889e85ec47")
    return {
        "span": span_body(span),
        "empty_span": span_start_body(empty.content()),
        "full": completed_trace_body(completed),
        "start": trace_start_body(start_of(completed)),
        "finalize": trace_finalize_body(completed),
    }


def test_sdk_serializes_shared_span_submission_fixture():
    assert producer_fixture() == json.loads(FIXTURE.read_text())


@pytest.mark.parametrize(
    ("key", "definition"),
    [
        ("span", "span"),
        ("empty_span", "span"),
        ("full", "trace"),
        ("start", "start"),
        ("finalize", "finalize"),
    ],
)
def test_shared_submission_fixture_satisfies_schema(key, definition):
    schema = json.loads((SCHEMAS / "span-submission.schema.json").read_text())
    schema["$ref"] = f"#/$defs/{definition}"
    jsonschema.Draft202012Validator(schema, format_checker=jsonschema.FormatChecker()).validate(producer_fixture()[key])


def test_invalid_submission_fixtures_fail_the_shared_schema():
    schema = json.loads((SCHEMAS / "span-submission.schema.json").read_text())
    for case in json.loads((SCHEMAS / "span-submission-invalid-fixtures.json").read_text()):
        if case.get("constraint") == "enclosing_trace_id":
            assert case["payload"]["spans"][0]["trace_id"] != case["payload"]["trace_id"]
            continue
        schema["$ref"] = f"#/$defs/{case['kind']}"
        validator = jsonschema.Draft202012Validator(schema, format_checker=jsonschema.FormatChecker())
        assert list(validator.iter_errors(case["payload"])), case["name"]


def test_optional_context_accepts_explicit_null_and_absence():
    schema = json.loads((SCHEMAS / "span-submission.schema.json").read_text())
    schema["$ref"] = "#/$defs/span"
    validator = jsonschema.Draft202012Validator(schema)
    body = producer_fixture()["empty_span"]
    validator.validate(body)
    for name in (
        "program_id",
        "deployment_id",
        "deployment_run_id",
        "optimization_run_id",
        "eval_run_id",
        "compiled_from_run_id",
    ):
        assert name not in body
        body[name] = None
    validator.validate(body)


def write_fixtures():
    fixture = producer_fixture()
    FIXTURE.write_text(json.dumps(fixture, indent=2) + "\n")
    invalid = []
    for field in ("schema_version", "span_id", "trace_id", "start_time", "span_type", "status"):
        body = deepcopy(fixture["span"])
        del body[field]
        invalid.append({"name": f"missing_{field}", "kind": "span", "field": field, "payload": body})
    for field, value in (
        ("schema_version", 0),
        ("span_id", ""),
        ("start_time", ""),
        ("program_id", ""),
        ("lm_usage", {}),
    ):
        body = deepcopy(fixture["span"])
        body[field] = value
        invalid.append({"name": f"invalid_{field}_{value!s}", "kind": "span", "field": field, "payload": body})
    for name, field, cost, currency in (
        ("malformed_provider_cost", "provider_cost", "1.5e-05", "USD"),
        ("negative_provider_cost", "provider_cost", "-0.25", "USD"),
        ("lowercase_provider_cost_currency", "provider_cost_currency", "0.25", "usd"),
    ):
        body = deepcopy(fixture["span"])
        body["lm_usage"]["provider_cost"], body["lm_usage"]["provider_cost_currency"] = cost, currency
        invalid.append({"name": name, "kind": "span", "field": f"lm_usage.{field}", "payload": body})
    body = deepcopy(fixture["full"])
    body["spans"][0]["trace_id"] = "34b1e16b-5d35-421e-9c12-056f9cecdcf7"
    invalid.append(
        {
            "name": "mismatched_enclosing_trace_id",
            "kind": "trace",
            "field": "spans[0].trace_id",
            "constraint": "enclosing_trace_id",
            "payload": body,
        }
    )
    batch = [deepcopy(fixture["full"]), deepcopy(fixture["full"])]
    del batch[-1]["spans"][0]["span_type"]
    invalid.append(
        {"name": "invalid_late_batch_member", "kind": "batch", "field": "[1].spans[0].span_type", "payload": batch}
    )
    (SCHEMAS / "span-submission-invalid-fixtures.json").write_text(json.dumps(invalid, indent=2) + "\n")
    existing_path = SCHEMAS / "trace-fact-producer-fixture.json"
    existing = json.loads(existing_path.read_text())
    for key, body in existing.items():
        if not key.endswith("patch"):
            body["schema_version"] = 1
    existing_path.write_text(json.dumps(existing, indent=2) + "\n")


if __name__ == "__main__":
    # The releases the fixture's labels name, as the autouse fixture pins them.
    trace_labels.dspy_version = lambda: "3.0.4"
    trace_labels.sdk_version = lambda: "0.80.0"
    write_fixtures()
