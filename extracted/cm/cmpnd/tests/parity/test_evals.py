"""cmpnd-serve evals API conformance.

Originally ported from the Rails request specs, preserved at
`rails-final:observe/spec/requests/api/v1/evals_spec.rb`.

Not covered here:
- The job-enqueue assertion on POST /evals (a Rails-internal Sidekiq
  concern).
- The fixture-seeded round-trip (write → search → show → delete); the
  integration suite covers that via the SDK exporter.

Covered: 401 / 202-on-create / 404 on unknown / shape of search +
compare. Create round-trips a fresh eval_run_id and reads it back.
"""

from __future__ import annotations

import uuid

import pytest


@pytest.mark.parity
def test_create_requires_authentication(anon_client) -> None:
    resp = anon_client.post(
        "/api/v1/evals",
        json={
            "eval_run_id": str(uuid.uuid4()),
            "program_name": "Test",
            "metric_name": "accuracy",
        },
    )
    assert resp.status_code == 401


@pytest.mark.parity
def test_create_returns_202_with_run_id_echo(auth_client) -> None:
    eval_run_id = str(uuid.uuid4())
    resp = auth_client.post(
        "/api/v1/evals",
        json={
            "eval_run_id": eval_run_id,
            "program_name": "ParityTest",
            "metric_name": "accuracy",
        },
    )
    assert resp.status_code == 202, resp.text
    assert resp.json()["eval_run_id"] == eval_run_id


@pytest.mark.parity
def test_get_unknown_returns_404(auth_client) -> None:
    resp = auth_client.get(f"/api/v1/evals/{uuid.uuid4()}")
    assert resp.status_code == 404


@pytest.mark.parity
def test_search_returns_paginated_shape(auth_client) -> None:
    resp = auth_client.post("/api/v1/evals/search", json={})
    assert resp.status_code == 200
    body = resp.json()
    assert isinstance(body.get("eval_runs"), list)
    assert isinstance(body.get("total"), int)
    assert "has_more" in body


@pytest.mark.parity
def test_search_filter_by_program_name(auth_client) -> None:
    """Filter param accepted (status 200) and applied — no rows when
    filter is improbable. Backend that throws 4xx fails this test;
    backend that ignores the filter and returns mismatched rows fails too."""
    resp = auth_client.post(
        "/api/v1/evals/search",
        json={"program_name": "definitely_no_program_zzz"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert isinstance(body.get("eval_runs"), list)
    for row in body["eval_runs"]:
        assert "definitely_no_program" in row.get("program_name", "")


@pytest.mark.parity
def test_compare_returns_array(auth_client) -> None:
    resp = auth_client.get(
        "/api/v1/evals/compare",
        params={
            "dataset_hash": "ds_nonexistent",
            "program_name": "QA",
            "metric_name": "accuracy",
        },
    )
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
