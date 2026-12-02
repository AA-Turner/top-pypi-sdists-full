"""cmpnd-serve optimizations API conformance.

Originally ported from the Rails request specs, preserved at
`rails-final:observe/spec/requests/api/v1/optimizations_spec.rb`.

Not covered here:
- Job-enqueue assertions (a Rails-internal Sidekiq concern; cmpnd-serve
  has no Sidekiq — the equivalent is the inline writer path).
- Fixture seeding of optimization runs — the SDK exporter is the
  canonical seeder, covered indirectly by the integration suite.

Covered: reserve-then-write identity (CMP-731) — auth, id validation,
refusal of an id the backend never minted — plus 404 on unknown id,
search-shape, search-with-injection-attempt-coerced-to-default.
"""

from __future__ import annotations

import uuid

import pytest

# A well-formed `op_` id (12 base62 chars) that no backend has minted, so a 404
# on it is the reservation gate talking rather than id-shape validation.
UNRESERVED_RUN_ID = "op_ZZZZZZZZZZZZ"


@pytest.mark.parity
def test_reserve_requires_authentication(anon_client) -> None:
    resp = anon_client.post("/api/v1/optimizations/reserve", json={"optimizer_type": "GEPA"})
    assert resp.status_code == 401


@pytest.mark.parity
def test_write_requires_authentication(anon_client) -> None:
    resp = anon_client.put(
        f"/api/v1/optimizations/{UNRESERVED_RUN_ID}",
        json={"optimizer_type": "GEPA", "program_name": "Test"},
    )
    assert resp.status_code == 401


@pytest.mark.parity
def test_write_rejects_invalid_run_id(auth_client) -> None:
    """An id that is not an `op_` id is rejected before any lookup."""
    resp = auth_client.put(
        "/api/v1/optimizations/test-123",
        json={"optimizer_type": "GEPA", "program_name": "Test"},
    )
    assert resp.status_code == 400, resp.text
    body = resp.json()
    # cmpnd-serve returns {"error": "..."} (or {"message": "..."}). Accept
    # either key; assert the complaint is about the id.
    msg = (body.get("error") or body.get("message") or "").lower()
    assert "id" in msg


@pytest.mark.parity
def test_write_to_an_unreserved_id_is_refused(auth_client) -> None:
    """A producer cannot invent an id: identity comes from reserve, so a
    well-formed id the backend never minted for this org has no run behind it."""
    resp = auth_client.put(
        f"/api/v1/optimizations/{UNRESERVED_RUN_ID}",
        json={"optimizer_type": "GEPA", "program_name": "Test"},
    )
    assert resp.status_code == 404, resp.text


@pytest.mark.parity
def test_reserve_mints_an_id_without_creating_a_run(auth_client) -> None:
    resp = auth_client.post("/api/v1/optimizations/reserve", json={"optimizer_type": "GEPA"})
    assert resp.status_code == 201, resp.text
    run_id = resp.json()["optimization_run_id"]
    assert run_id.startswith("op_")
    # The reservation is identity only — nothing to read back yet.
    assert auth_client.get(f"/api/v1/optimizations/{run_id}").status_code == 404


@pytest.mark.parity
def test_a_repeated_write_converges_on_one_run(auth_client) -> None:
    """The property reserve buys: the create is a PUT to a known id, so a
    producer that cannot tell whether its write landed may simply send it again."""
    run_id = auth_client.post("/api/v1/optimizations/reserve", json={"optimizer_type": "GEPA"}).json()[
        "optimization_run_id"
    ]
    body = {
        "optimizer_type": "GEPA",
        "program_name": "ReserveThenPut",
        "status": "running",
        "start_time": "2026-05-08T10:00:00Z",
    }
    for _ in range(2):
        assert auth_client.put(f"/api/v1/optimizations/{run_id}", json=body).status_code == 200

    found = auth_client.post("/api/v1/optimizations/search", json={"program_name": "ReserveThenPut"}).json()
    assert [r["run_id"] for r in found["optimization_runs"]].count(run_id) == 1


@pytest.mark.parity
def test_get_unknown_run_returns_404(auth_client) -> None:
    resp = auth_client.get(f"/api/v1/optimizations/{uuid.uuid4()}")
    assert resp.status_code == 404


@pytest.mark.parity
def test_search_returns_paginated_shape(auth_client) -> None:
    resp = auth_client.post("/api/v1/optimizations/search", json={})
    assert resp.status_code == 200
    body = resp.json()
    assert isinstance(body.get("optimization_runs"), list)
    assert isinstance(body.get("total"), int)


@pytest.mark.parity
def test_search_invalid_order_by_coerced(auth_client) -> None:
    """SQL-injection-shaped order_by must not 500 — backend coerces to default."""
    resp = auth_client.post(
        "/api/v1/optimizations/search",
        json={"order_by": "DROP TABLE"},
    )
    assert resp.status_code == 200, resp.text
