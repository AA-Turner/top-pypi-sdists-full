"""cmpnd-serve health API conformance.

Originally ported from the Rails request specs, preserved at
`rails-final:observe/spec/requests/api/v1/health_spec.rb`.

Black-box scenarios. The two "503 when X is down" scenarios from the
original specs are not covered: they stubbed the DB connection in
process, which only worked against in-process Rails. Failure-mode probes
need a different harness (e.g. docker-compose pause).
"""

from __future__ import annotations

import pytest


@pytest.mark.parity
def test_health_returns_ok_anonymous(anon_client) -> None:
    resp = anon_client.get("/api/v1/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


@pytest.mark.parity
def test_health_accepts_api_key(auth_client) -> None:
    """Health is public but accepts X-API-Key — same response shape."""
    resp = auth_client.get("/api/v1/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


@pytest.mark.parity
def test_ready_returns_dependency_status(anon_client) -> None:
    resp = anon_client.get("/api/v1/health/ready")
    # 200 when both up, 503 when one is down. Either way the JSON keys
    # report the per-dep state.
    assert resp.status_code in (200, 503)
    body = resp.json()
    # Postgres is the only dependency the readiness route reports — serve became
    # Postgres-only when ClickHouse was decommissioned, and the handler builds
    # its map from the pg pool alone. This test required a `clickhouse` key long
    # after there was one to report, and never said so, because the suite could
    # only skip. `>=` rather than `==` so a dependency added later is additive.
    assert set(body.keys()) >= {"postgres"}
    assert isinstance(body["postgres"], bool)
    if resp.status_code == 200:
        assert body["postgres"] is True
