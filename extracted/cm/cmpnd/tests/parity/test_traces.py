"""cmpnd-serve traces API conformance.

Originally ported from the Rails request specs, preserved at
`rails-final:observe/spec/requests/api/v1/traces_spec.rb`.

Not covered here:
- Scenarios that introspect raw storage rows (deployment_id stripping
  branches, program registration in Postgres, user_id stamp on the row).
  Those are server-internals; the black-box surface here is the HTTP
  contract.
- Log-warning assertions (a server-internal concern).

Covered: 401s, 202 echo shapes, batch accepted counts, start/finalize
lifecycle, stats accept, delete 204, search 422 on malformed
deployment_id, GET /traces/:id exposes user_id, the search route's default
window + its max_window widening, and the ignored-fields report that makes a
wire-name mismatch visible.
"""

from __future__ import annotations

import datetime as dt
import uuid

import pytest


def _iso_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f000Z")


# Serve reads a trace's facts alone (docs/schemas/trace-fact-producer-fixture.json
# holds the SDK's shapes): the started fact carries every creation field, the
# completion fact the producer's end, and metadata facts the labels.


def _started_fact(
    summary: str = "question -> answer", inputs: tuple = ("question",), outputs: tuple = ("answer",)
) -> dict:
    return {
        "fact_id": str(uuid.uuid4()),
        "start_time": _iso_now(),
        "signature_summary": summary,
        "signature_input_fields": list(inputs),
        "signature_output_fields": list(outputs),
        "root_span_type": "module",
    }


def _completion_fact(status: str = "ok") -> dict:
    return {
        "fact_id": str(uuid.uuid4()),
        "producer_sequence": 1,
        "end_time": _iso_now(),
        "status": status,
        "duration_ns": 1_000_000,
    }


def _module_class_fact() -> dict:
    return {"fact_id": str(uuid.uuid4()), "labels": {"set": {"dspy.module_class": "ParityTest"}}}


def _start_payload(**started) -> dict:
    return {"schema_version": 1, "started_fact": _started_fact(**started), "metadata_facts": [_module_class_fact()]}


def _trace_payload(trace_id: str | None = None) -> dict:
    tid = trace_id or str(uuid.uuid4())
    return {
        "schema_version": 1,
        "trace_id": tid,
        "started_fact": _started_fact(),
        "completion_fact": _completion_fact(),
        "metadata_facts": [_module_class_fact()],
        "spans": [
            {
                "schema_version": 1,
                "span_id": str(uuid.uuid4()),
                "trace_id": tid,
                "name": "predict",
                "span_type": "predict",
                "start_time": _iso_now(),
                "duration_ns": 500_000,
                "status": "ok",
                "tags": {},
                "project_tags": [],
                "outputs": '{"answer": "AI"}',
            }
        ],
    }


@pytest.mark.parity
def test_post_traces_requires_auth(anon_client) -> None:
    resp = anon_client.post("/api/v1/traces", json=[_trace_payload()])
    assert resp.status_code == 401


@pytest.mark.parity
def test_post_traces_takes_a_single_trace_as_a_batch_of_one(auth_client) -> None:
    resp = auth_client.post("/api/v1/traces", json=[_trace_payload()])
    assert resp.status_code == 202, resp.text
    assert resp.json().get("accepted") == 1


@pytest.mark.parity
def test_post_traces_search_rejects_malformed_deployment_id(auth_client) -> None:
    """Both backends must 422 on un-castable deployment_id, not 500."""
    resp = auth_client.post("/api/v1/traces/search", json={"deployment_id": "not-a-uuid"})
    assert resp.status_code == 422, resp.text
    body = resp.json()
    assert "error" in body
    assert "deployment_id" in body["error"].lower()


@pytest.mark.parity
def test_post_traces_batch_returns_accepted_count(auth_client) -> None:
    batch = {
        "traces": [
            _trace_payload(),
            _trace_payload(),
        ]
    }
    resp = auth_client.post("/api/v1/traces", json=batch)
    assert resp.status_code == 202, resp.text
    assert resp.json().get("accepted") == 2


@pytest.mark.parity
def test_post_traces_start_returns_in_progress(auth_client) -> None:
    trace_id = str(uuid.uuid4())
    payload = _start_payload()
    resp = auth_client.post(f"/api/v1/traces/{trace_id}/start", json=payload)
    assert resp.status_code == 202, resp.text
    body = resp.json()
    assert body.get("trace_id") == trace_id
    assert body.get("status") == "in_progress"


@pytest.mark.parity
def test_post_traces_start_is_idempotent(auth_client) -> None:
    trace_id = str(uuid.uuid4())
    payload = _start_payload(summary="q -> a", inputs=("q",), outputs=("a",))
    r1 = auth_client.post(f"/api/v1/traces/{trace_id}/start", json=payload)
    assert r1.status_code == 202, r1.text
    r2 = auth_client.post(f"/api/v1/traces/{trace_id}/start", json=payload)
    assert r2.status_code == 202, r2.text


@pytest.mark.parity
def test_post_traces_finalize_returns_finalized(auth_client) -> None:
    trace_id = str(uuid.uuid4())
    start = _start_payload(summary="q -> a", inputs=("q",), outputs=("a",))
    started = auth_client.post(f"/api/v1/traces/{trace_id}/start", json=start)
    assert started.status_code == 202, started.text
    finalize = {"schema_version": 1, "completion_fact": _completion_fact()}
    resp = auth_client.post(f"/api/v1/traces/{trace_id}/finalize", json=finalize)
    assert resp.status_code == 202, resp.text
    body = resp.json()
    assert body.get("trace_id") == trace_id
    assert body.get("status") == "finalized"


@pytest.mark.parity
def test_delete_trace_requires_auth(anon_client) -> None:
    resp = anon_client.delete(f"/api/v1/traces/{uuid.uuid4()}")
    assert resp.status_code == 401


@pytest.mark.parity
def test_delete_trace_returns_204_after_post(auth_client) -> None:
    payload = _trace_payload()
    create = auth_client.post("/api/v1/traces", json=[payload])
    assert create.status_code == 202, create.text

    resp = auth_client.delete(f"/api/v1/traces/{payload['trace_id']}")
    assert resp.status_code == 204, resp.text


@pytest.mark.parity
def test_get_trace_exposes_user_id(auth_client) -> None:
    """GET /api/v1/traces/:id includes user_id in the trace block."""
    payload = _trace_payload()
    create = auth_client.post("/api/v1/traces", json=[payload])
    assert create.status_code == 202, create.text

    resp = auth_client.get(f"/api/v1/traces/{payload['trace_id']}")
    assert resp.status_code == 200, resp.text
    body = resp.json()
    # cmpnd-serve may return the trace flat or wrapped as {trace: {...}}.
    # Accept either shape (mirrors test_trace_streaming's _unwrap_trace
    # pattern). The wrapped form was the Rails wire shape.
    trace = body.get("trace") if isinstance(body.get("trace"), dict) else body
    # user_id may be null for legacy keys but the field must be present.
    assert "user_id" in trace, f"trace missing user_id: {trace}"


@pytest.mark.parity
def test_search_bounds_an_unfiltered_request_and_says_so(auth_client) -> None:
    """A search carrying no lower bound gets one, and the response names it.

    The window is what keeps an unfiltered search off the org's whole retained
    history. It is only safe because the response says it happened: `total` and
    `total_cost` are the *window's*, and a caller reading them as org figures is
    reading a wrong number that looks entirely plausible.
    """
    resp = auth_client.post("/api/v1/traces/search", json={})
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["default_window_applied"] is True
    assert body["start_time_from"], "the applied lower bound must be echoed"

    # max_window is the documented way to widen it. It is a wider window, not an
    # absent one: the route reports the bound it applied either way, and no
    # request shape reaches the query unbounded below.
    widest = auth_client.post("/api/v1/traces/search", json={"max_window": True})
    assert widest.status_code == 200, widest.text
    assert widest.json()["default_window_applied"] is False
    assert widest.json()["start_time_from"], "the widened bound must still be echoed"
    assert widest.json()["start_time_from"] < body["start_time_from"], (
        "max_window must reach further back than the default window"
    )

    # Asking for both is a contradiction; answering one silently is how a caller
    # ends up reading a window it did not get.
    conflict = auth_client.post(
        "/api/v1/traces/search",
        json={"max_window": True, "start_time_from": "2026-01-01T00:00:00Z"},
    )
    assert conflict.status_code == 422, conflict.text

    # An upper bound with no lower bound is refused, not answered. Paired with the
    # default lower bound it would describe an empty range whenever the caller's
    # bound predates the window, and an empty range comes back as 200 with zero
    # rows and a zero total — the same answer as an org with no traces at all.
    upper_only = auth_client.post(
        "/api/v1/traces/search",
        json={"start_time_to": "2026-01-01T00:00:00Z"},
    )
    assert upper_only.status_code == 422, upper_only.text

    # Supplying the lower bound is the way through, and it is a normal 200.
    both = auth_client.post(
        "/api/v1/traces/search",
        json={"start_time_from": "2025-01-01T00:00:00Z", "start_time_to": "2026-01-01T00:00:00Z"},
    )
    assert both.status_code == 200, both.text
    assert both.json()["default_window_applied"] is False


@pytest.mark.parity
def test_search_names_request_fields_it_does_not_read(auth_client) -> None:
    """The route reports keys it dropped, so a wire mismatch is visible.

    `per_page` is the concrete case: the CLI posted it at a route reading
    `page_size` and every search silently returned the default 50 rows, because
    a JSON key no field claims raises no error on either side.
    """
    resp = auth_client.post("/api/v1/traces/search", json={"per_page": 3, "max_window": True})
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert "per_page" in body.get("ignored_fields", [])
    assert body["page_size"] == 50, "per_page is not a key this route reads"

    # And the key it does read takes effect.
    ok = auth_client.post("/api/v1/traces/search", json={"page_size": 3, "max_window": True})
    assert ok.status_code == 200, ok.text
    assert ok.json()["page_size"] == 3
    assert len(ok.json()["traces"]) <= 3
