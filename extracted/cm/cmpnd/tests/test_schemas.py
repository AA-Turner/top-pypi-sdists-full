"""Validate the SDK's payload builders against the shared machine-checkable specs.

Two directions. What the SDK *emits*: the bodies `cmpnd_ingest.bodies` builds conform
to the `Trace`, `TraceStart`, `TraceFinalize` and `Span` components of
`docs/ingest-api.yaml`, the authoritative binding of the ingest
protocol. What it *reads*: the client half of the
retryable-error contract acts on exactly the bodies
`docs/schemas/retryable-error.schema.json` allows — that shape is shared with surfaces
beyond ingest, so it stays a standalone file and the ingest spec cites it.

This sits one level below `test_ingest_conformance.py`, which validates the bytes the
exporter actually put on the wire. Here the bodies are checked directly, so a
payload shape can be pinned without driving an exporter — and so the emitted-key check
below has something to run against.
"""

import json
from pathlib import Path

import httpx
import jsonschema
import pytest

from cmpnd import retry
from cmpnd._http import Remedy, server_detail
from cmpnd.models import SpanType
from cmpnd.trace_lifecycle import ClosedSpan, CompletedTrace, OpenSpan, StartedTrace, TraceDraft
from cmpnd_ingest.bodies import completed_trace_body, span_body, span_start_body, trace_finalize_body, trace_start_body
from tests.ingest_conformance import IngestSpec

SCHEMAS_DIR = Path(__file__).resolve().parents[2] / "docs" / "schemas"


def _load_schema(name: str) -> dict:
    path = SCHEMAS_DIR / name
    with open(path) as f:
        return json.load(f)


def _validate(instance, schema: dict, registry) -> None:
    """`jsonschema.validate` with `format` actually enforced.

    Off by default in JSON Schema: `format` is an annotation unless a checker is
    installed, so a wrong one is documentation pretending to be a constraint. The same
    checker is installed in `IngestSpec._check`, so the builder-level checks here and
    the wire-level ones there agree about what a declared format means.
    """
    jsonschema.validate(
        instance=instance,
        schema=schema,
        registry=registry,
        format_checker=jsonschema.Draft202012Validator.FORMAT_CHECKER,
    )


@pytest.fixture(scope="module")
def spec() -> IngestSpec:
    return IngestSpec.load()


@pytest.fixture
def schema_registry():
    """Build a jsonschema registry with all schemas for $ref resolution."""
    from referencing import Registry, Resource

    schemas = {}
    for schema_file in SCHEMAS_DIR.glob("*.schema.json"):
        with open(schema_file) as f:
            schema = json.load(f)
        schemas[schema_file.name] = schema

    resources = [(name, Resource.from_contents(schema)) for name, schema in schemas.items()]
    return Registry().with_resources(resources)


@pytest.fixture
def started() -> StartedTrace:
    return TraceDraft(
        module_class="TestProgram",
        signature_name="TestSignature",
        signature_input_fields=["question"],
        signature_output_fields=["answer"],
        signature_input_field_types=["str"],
        signature_output_field_types=["str"],
        signature_summary="question -> answer",
    ).start()


@pytest.fixture
def open_span(started: StartedTrace) -> OpenSpan:
    span = started.open_span("test_predict", SpanType.PREDICT)
    span.signature_name = "TestSignature"
    span.signature_input_fields = ["question"]
    span.signature_output_fields = ["answer"]
    span.signature_input_field_types = ["str"]
    span.signature_output_field_types = ["str"]
    span.model_name = "openai/gpt-4o"
    span.prompt_tokens = 100
    span.completion_tokens = 50
    span.total_tokens = 150
    span.cost = 0.005
    span.set_inputs({"question": "What is 2+2?"})
    span.set_outputs({"answer": "4"})
    return span


@pytest.fixture
def sample_span(open_span: OpenSpan) -> ClosedSpan:
    return open_span.close()


@pytest.fixture
def sample_trace(started: StartedTrace, sample_span: ClosedSpan) -> CompletedTrace:
    return started.end([sample_span])


def test_span_schema(sample_span, spec):
    spec.validate_component("Span", span_body(sample_span), "span_body")


def test_an_open_spans_body_validates_against_the_span_schema(open_span, spec):
    spec.validate_component("Span", span_start_body(open_span.content()), "span_start_body")


def test_trace_schema(sample_trace, spec):
    spec.validate_component("Trace", completed_trace_body(sample_trace), "completed_trace_body")


def test_trace_start_and_finalize_schemas(started, sample_trace, spec):
    spec.validate_component("TraceStart", trace_start_body(started.start_record()), "trace_start_body")
    spec.validate_component("TraceFinalize", trace_finalize_body(sample_trace), "trace_finalize_body")


def test_trace_spans_validate_against_span_schema(sample_trace, spec):
    for index, span in enumerate(completed_trace_body(sample_trace)["spans"]):
        spec.validate_component("Span", span, f"completed_trace_body spans[{index}]")


# ---------------------------------------------------------------------------
# Every emitted key is a key the spec names
# ---------------------------------------------------------------------------
#
# The ingest components are `additionalProperties: true` throughout and stay that
# way: serve decodes into typed Go structs, so an unknown key is dropped rather than
# rejected, and a schema that 4xx'd on one would be describing a server that does not
# exist. That leaves nothing to catch a *producer* field the spec never got told
# about — a field added to a record and to no specification is exactly the drift the
# ingest protocol exists to prevent — so it is asserted here in the one direction that
# is a real error.


def _undeclared(spec: IngestSpec, component: str, payload: dict) -> list[str]:
    return sorted(set(payload) - set(spec.component(component)["properties"]))


def test_every_span_key_the_sdk_emits_is_declared(sample_span, spec):
    assert _undeclared(spec, "Span", span_body(sample_span)) == []


def test_every_trace_key_the_sdk_emits_is_declared(sample_trace, spec):
    assert _undeclared(spec, "Trace", completed_trace_body(sample_trace)) == []


# ---------------------------------------------------------------------------
# The consumer half: what the SDK does with a body the shared schema describes
# ---------------------------------------------------------------------------
#
# retryable-error.schema.json names this package as the reference consumer, so
# the client's rule is bound to that file here rather than to literals that
# happen to agree with the emitter today. Both arms are asserted, because the
# contract is as much about what a non-retryable answer omits as about what a
# retryable one carries.

_RETRYABLE_ERROR_SCHEMA = "retryable-error.schema.json"


def _answer(body: dict, status: int = 503) -> httpx.Response:
    return httpx.Response(status, json=body)


class TestRetryableErrorContract:
    def test_a_retryable_body_validates_and_is_read_as_retryable(self, schema_registry):
        body = {"error": "insert failed", "retryable": True, "retry_after": 5}
        _validate(body, _load_schema(_RETRYABLE_ERROR_SCHEMA), schema_registry)

        assert retry.is_retryable(_answer(body))
        # The body carries the same seconds as the header, for a hop that strips it.
        assert retry.retry_after_seconds(_answer(body)) == 5.0

    def test_a_plain_error_body_validates_and_is_read_as_final(self, schema_registry):
        # Absence of the field is the non-retryable signal, and the flat shape
        # every other error path on the API emits is still a valid instance.
        body = {"error": "no such column"}
        _validate(body, _load_schema(_RETRYABLE_ERROR_SCHEMA), schema_registry)

        assert not retry.is_retryable(_answer(body, status=500))
        assert retry.retry_after_seconds(_answer(body, status=500)) is None

    def test_the_emitter_can_never_send_retryable_false(self, schema_registry):
        # Which is what makes the client's "retry iff exactly true" rule safe:
        # there is no `false` arm for the two sides to disagree about.
        with pytest.raises(jsonschema.ValidationError):
            _validate(
                {"error": "boom", "retryable": False, "retry_after": 5},
                _load_schema(_RETRYABLE_ERROR_SCHEMA),
                schema_registry,
            )

    def test_a_retryable_answer_always_carries_its_wait(self, schema_registry):
        with pytest.raises(jsonschema.ValidationError):
            _validate(
                {"error": "insert failed", "retryable": True},
                _load_schema(_RETRYABLE_ERROR_SCHEMA),
                schema_registry,
            )


# ---------------------------------------------------------------------------
# The error envelope: every error a serve handler writes on /api/v1
# ---------------------------------------------------------------------------
#
# api-error.schema.json states the whole envelope and references
# retryable-error.schema.json for its two retry fields. serve validates every
# answer it writes against the same file, so a body this client reads is a
# body the emitter is held to.

_API_ERROR_SCHEMA = "api-error.schema.json"


class TestApiErrorEnvelopeContract:
    @pytest.mark.parametrize(
        "body",
        [
            {"error": "insert failed", "error_code": "internal_error"},
            {"error": "insert failed", "error_code": "temporarily_unavailable", "retryable": True, "retry_after": 5},
            {
                "error": "This request is over the 25 MiB upload limit.",
                "error_code": "body_too_large",
                "limit_bytes": 26214400,
                "fields": ["traces"],
                "current_deployment_id": None,
            },
            {"error": "x", "error_code": "search_range_conflict", "reason": "end_without_start"},
            {"error": "x", "error_code": "label_search_busy", "reason": "global", "retryable": True, "retry_after": 2},
            {"error": "x", "error_code": "eval_incompatible", "missing_inputs": ["question"], "uncovered_inputs": []},
        ],
    )
    def test_the_bodies_serve_writes_validate(self, body, schema_registry):
        _validate(body, _load_schema(_API_ERROR_SCHEMA), schema_registry)

    @pytest.mark.parametrize(
        "body",
        [
            {"error": "boom"},
            {"error": {"type": "no_credential", "message": "x"}, "error_code": "no_credential"},
            {"error": "x", "error_code": "TraceNotFound"},
            {"error": "x", "error_code": "internal_error", "retryable": False},
            {"error": "x", "error_code": "temporarily_unavailable", "retryable": True},
            {"error": "x", "error_code": "trace_not_found", "trace": {"id": "7f1c"}},
            {"error": "x", "error_code": "trace_not_found", "traceId": "7f1c"},
            {"error": "x", "error_code": "default_tag", "remedy": "run cmpnd programs tag"},
            {"error": "x", "error_code": "default_tag", "remedy": {"steps": [{"kind": "link"}]}},
            {"error": "x", "error_code": "default_tag", "remedy": {"steps": [{"kind": "command"}]}},
            {
                "error": "x",
                "error_code": "default_tag",
                "remedy": {"steps": [{"kind": "command", "command": ""}]},
            },
            {
                "error": "x",
                "error_code": "program_unnamed",
                "remedy": {"steps": [{"kind": "code", "language": "python"}]},
            },
            {"error": "x", "error_code": "search_range_conflict", "reason": "per_org"},
            {"error": "x", "error_code": "trace_not_found", "reason": "missing"},
        ],
    )
    def test_the_shapes_the_envelope_rules_out_do_not_validate(self, body, schema_registry):
        with pytest.raises(jsonschema.ValidationError):
            _validate(body, _load_schema(_API_ERROR_SCHEMA), schema_registry)

    def test_every_envelope_body_is_a_retryable_error_body(self, schema_registry):
        # The envelope narrows the retryable contract and never contradicts it,
        # so the retry policy reads an envelope answer unchanged.
        body = {"error": "insert failed", "error_code": "temporarily_unavailable", "retryable": True, "retry_after": 5}
        _validate(body, _load_schema(_API_ERROR_SCHEMA), schema_registry)
        _validate(body, _load_schema(_RETRYABLE_ERROR_SCHEMA), schema_registry)

        assert retry.is_retryable(_answer(body))
        assert retry.retry_after_seconds(_answer(body)) == 5.0

    def test_the_client_reads_the_message_and_the_remedy(self, schema_registry):
        body = {
            "error": "Restore the program first.",
            "error_code": "program_in_trash",
            "remedy": {
                "steps": [
                    {"kind": "command", "command": "cmpnd programs restore p_0123456789Ab"},
                    {"kind": "code", "language": "python", "snippet": '@cmpnd.program("<name>")'},
                ]
            },
        }
        _validate(body, _load_schema(_API_ERROR_SCHEMA), schema_registry)

        assert server_detail(_answer(body, status=404)) == "Restore the program first."
        remedy = Remedy.from_body(body)
        assert remedy is not None
        assert remedy.as_json() == body["remedy"]


# ---------------------------------------------------------------------------
# Caller notices: what an answer asks of its caller without refusing the call
# ---------------------------------------------------------------------------
#
# api-caller-notice.schema.json names cmpnd/caller_notices.py as its consumer.
# serve validates the notices it writes against the same file.

_CALLER_NOTICE_SCHEMA = "api-caller-notice.schema.json"


class TestCallerNoticeContract:
    def test_the_client_reads_a_notice_the_schema_accepts(self, schema_registry):
        from cmpnd.caller_notices import CallerNotice

        body = {
            "notice": "You have not accepted version 2 of the Cmpnd Terms of Service.",
            "notice_code": "terms_not_accepted",
            "version": "2",
            "terms_url": "https://cmpnd.example/legal/terms",
            "remedy": {
                "steps": [
                    {"kind": "link", "url": "https://cmpnd.example/legal/terms"},
                    {"kind": "command", "command": "cmpnd auth terms accept"},
                    {
                        "kind": "request",
                        "method": "POST",
                        "path": "/api/v1/auth/terms",
                        "body": '{"accepted": true, "version": "2"}',
                    },
                ]
            },
        }
        _validate(body, _load_schema(_CALLER_NOTICE_SCHEMA), schema_registry)

        notice = CallerNotice.from_json(body)
        assert notice is not None
        assert notice.code == "terms_not_accepted"
        assert notice.values == {"version": "2", "terms_url": "https://cmpnd.example/legal/terms"}
        assert notice.remedy is not None
        assert notice.remedy.as_json() == body["remedy"]

    @pytest.mark.parametrize(
        "body",
        [
            {"notice": "x", "notice_code": "x"},
            {"notice": "x", "notice_code": "TermsNotAccepted", "remedy": {"steps": []}},
            {"notice": "x", "notice_code": "x", "remedy": {"steps": [{"kind": "request", "method": "POST"}]}},
            {"notice": "x", "notice_code": "x", "remedy": {"steps": [{"kind": "link"}]}},
            {"notice": "x", "notice_code": "x", "remedy": {"steps": []}, "terms": {"version": "2"}},
        ],
    )
    def test_the_shapes_the_schema_rules_out_do_not_validate(self, body, schema_registry):
        with pytest.raises(jsonschema.ValidationError):
            _validate(body, _load_schema(_CALLER_NOTICE_SCHEMA), schema_registry)

    def test_a_refusal_remedy_may_link_and_name_a_request(self, schema_registry):
        body = {
            "error": "x",
            "error_code": "terms_not_accepted",
            "remedy": {
                "steps": [
                    {"kind": "link", "url": "https://cmpnd.example/legal/terms"},
                    {"kind": "request", "method": "POST", "path": "/api/v1/auth/terms"},
                ]
            },
        }
        _validate(body, _load_schema(_API_ERROR_SCHEMA), schema_registry)
        remedy = Remedy.from_body(body)
        assert remedy is not None
        # The CLI prints the link and leaves the request to a direct API caller.
        assert remedy.describe() == "  https://cmpnd.example/legal/terms"
