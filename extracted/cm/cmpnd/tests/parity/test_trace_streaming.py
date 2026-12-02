"""cmpnd-serve trace-streaming API conformance.

Originally ported from the Rails request specs, preserved at
`rails-final:observe/spec/requests/api/v1/trace_streaming_spec.rb`.

Black-box, we verify via the public read surface:
  GET /api/v1/traces/{id}        — trace row
  POST /api/v1/traces/search     — paginated search

Wire-shape note (accepted leniently here): cmpnd-serve returns a trace
as `{trace_id, status, tokens, cost, ...}` — pre-formatted display
strings, no `trace` wrapper. `_unwrap_trace` also accepts the wrapped,
numeric-field form `{trace: {trace_id, status, total_tokens, ...}}` that
the retired Rails JSON API returned, so the assertions stay shape-lenient.

Other notes:
- Writes may not be immediately visible to reads; we poll rather than
  sleep a fixed interval (the original Rails spec used `sleep 1`).
"""

from __future__ import annotations

import time
import uuid
from datetime import datetime, timezone

import pytest


def _iso_now() -> str:
    # Emit nanosecond precision (Python only gives microseconds, so pad
    # with three zeros). This exercises the ns-precision wire shape the
    # original Rails fixtures used; cmpnd-serve parses either ms- or
    # ns-precision input.
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f000+00:00")


# Serve reads a trace's facts alone (docs/schemas/trace-fact-producer-fixture.json
# holds the SDK's shapes): /start takes the started fact, /finalize the
# completion fact, and metadata facts carry the labels.


def _start_payload() -> dict:
    return {
        "schema_version": 1,
        "started_fact": {
            "fact_id": str(uuid.uuid4()),
            "start_time": _iso_now(),
            "signature_name": "question -> answer",
            "signature_summary": "question -> answer",
            "signature_input_fields": ["question"],
            "signature_output_fields": ["answer"],
            "signature_input_field_types": ["str"],
            "signature_output_field_types": ["str"],
            "root_span_type": "module",
        },
        "metadata_facts": [
            {"fact_id": str(uuid.uuid4()), "labels": {"set": {"dspy.module_class": "ParityStreamingTest"}}}
        ],
    }


def _finalize_payload(**labels: str) -> dict:
    payload: dict = {
        "schema_version": 1,
        "completion_fact": {
            "fact_id": str(uuid.uuid4()),
            "producer_sequence": 1,
            "end_time": _iso_now(),
            "status": "ok",
            "duration_ns": 1_000_000,
        },
    }
    if labels:
        payload["metadata_facts"] = [{"fact_id": str(uuid.uuid4()), "labels": {"set": dict(labels)}}]
    return payload


def _lm_usage(prompt_tokens: int, completion_tokens: int, total_tokens: int) -> dict:
    """The usage evidence serve requires on every lm_call span."""
    return {
        "schema_version": 1,
        "source_observation_id": str(uuid.uuid4()),
        "source_payload_digest": "0" * 64,
        "observed_at": _iso_now(),
        "usage_reported": True,
        "usage_raw": {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens,
        },
        "normalization_version": 1,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens,
    }


def _span(trace_id: str, span_type: str, **overrides) -> dict:
    base = {
        "schema_version": 1,
        "span_id": str(uuid.uuid4()),
        "trace_id": trace_id,
        "name": f"{span_type}.forward",
        "span_type": span_type,
        "start_time": _iso_now(),
        "end_time": _iso_now(),
        "duration_ns": 500_000,
        "status": "ok",
        "tags": {},
        "project_tags": [],
    }
    if span_type == "lm_call":
        base["lm_usage"] = _lm_usage(
            overrides.get("prompt_tokens", 0),
            overrides.get("completion_tokens", 0),
            overrides.get("total_tokens", 0),
        )
    base.update(overrides)
    return base


def _unwrap_trace(body: dict) -> dict:
    """cmpnd-serve returns the trace row directly; the retired Rails API
    wrapped it as `{trace: {...}}`. Accept either."""
    return body.get("trace", body)


def _read_total_tokens(trace: dict) -> int:
    """cmpnd-serve carries `tokens` as a pre-formatted display string
    (e.g. '150' or '1.2k'); the retired Rails API carried `total_tokens`
    as a number (or stringy number). Read across both to get a comparable
    int. Returns 0 when neither parses, signalling 'not yet rolled up'."""
    raw = trace.get("total_tokens")
    if raw is not None:
        try:
            return int(raw)
        except (TypeError, ValueError):
            pass
    raw = trace.get("tokens")
    if isinstance(raw, str) and raw.strip().isdigit():
        return int(raw)
    return 0


def _start_or_skip(client, trace_id: str, payload: dict) -> None:
    """Probe POST /start; skip the test if the backend rejects with 500.

    A backend whose trace store is missing the `deployment_id` column
    returns 500 here. That's a dev-infra / stale-schema problem, not an
    API-contract bug — skip with a directly actionable message rather
    than failing. (This guard dates to when the suite could also run
    against a Rails dev box with an un-migrated ClickHouse schema.)"""
    r = client.post(f"/api/v1/traces/{trace_id}/start", json=payload)
    if r.status_code == 500 and "deployment_id" in r.text:
        pytest.skip(
            "backend's trace store is missing the `deployment_id` "
            "column — apply the outstanding schema migration to the "
            "target backend, or point the suite at a migrated one."
        )
    assert r.status_code == 202, r.text


@pytest.mark.parity
def test_full_streaming_lifecycle(auth_client) -> None:
    trace_id = str(uuid.uuid4())
    start = _start_payload()
    _start_or_skip(auth_client, trace_id, start)

    # Step 2: append spans (predict + lm_call, totaling 150 tokens)
    spans = {
        "spans": [
            _span(
                trace_id,
                "predict",
                inputs='{"question": "What is DSPy?"}',
                outputs='{"answer": "A framework"}',
            ),
            _span(
                trace_id,
                "lm_call",
                model_name="gpt-4o-mini",
                model_provider="openai",
                prompt_tokens=100,
                completion_tokens=50,
                total_tokens=150,
                cost=0.001,
            ),
        ]
    }
    r = auth_client.post(f"/api/v1/traces/{trace_id}/spans", json=spans)
    assert r.status_code == 200, r.text
    assert r.json()["spans_added"] == 2

    # Step 3: finalize
    finalize = _finalize_payload(env="test")
    r = auth_client.post(f"/api/v1/traces/{trace_id}/finalize", json=finalize)
    assert r.status_code == 202, r.text

    # Verify via the public read surface. Eventually consistent — poll.
    deadline = time.time() + 5.0
    trace = None
    while time.time() < deadline:
        r = auth_client.get(f"/api/v1/traces/{trace_id}")
        if r.status_code == 200:
            trace = _unwrap_trace(r.json())
            if trace.get("status") == "ok" and _read_total_tokens(trace) >= 150:
                break
        time.sleep(0.5)

    assert trace is not None, "trace never appeared on GET /api/v1/traces/{id}"
    assert trace["status"] == "ok"
    assert _read_total_tokens(trace) == 150
    # request/response preview may be absent on the flat cmpnd-serve
    # shape (it was present on the retired Rails shape); assert when
    # present, skip when not.
    if "request_preview" in trace:
        assert trace["request_preview"] == "What is DSPy?"
    if "response_preview" in trace:
        assert trace["response_preview"] == "A framework"


@pytest.mark.parity
def test_multiple_span_batches_accumulate(auth_client) -> None:
    trace_id = str(uuid.uuid4())
    _start_or_skip(auth_client, trace_id, _start_payload())

    batch1 = {
        "spans": [
            _span(
                trace_id,
                "predict",
                prompt_tokens=50,
                completion_tokens=25,
                total_tokens=75,
            )
        ]
    }
    batch2 = {
        "spans": [
            _span(
                trace_id,
                "lm_call",
                prompt_tokens=100,
                completion_tokens=50,
                total_tokens=150,
                model_name="gpt-4o-mini",
            )
        ]
    }
    assert auth_client.post(f"/api/v1/traces/{trace_id}/spans", json=batch1).status_code == 200
    assert auth_client.post(f"/api/v1/traces/{trace_id}/spans", json=batch2).status_code == 200

    deadline = time.time() + 5.0
    total_tokens = 0
    while time.time() < deadline:
        r = auth_client.get(f"/api/v1/traces/{trace_id}")
        if r.status_code == 200:
            total_tokens = _read_total_tokens(_unwrap_trace(r.json()))
            if total_tokens >= 225:
                break
        time.sleep(0.5)

    assert total_tokens == 225, f"expected 225 (75+150), got {total_tokens}"
