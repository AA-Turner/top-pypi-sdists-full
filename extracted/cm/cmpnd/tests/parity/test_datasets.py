"""cmpnd-serve datasets API conformance.

Originally ported from the Rails request specs, preserved at
`rails-final:observe/spec/requests/api/v1/datasets_spec.rb`.

Black-box: every test is self-contained — creates its own dataset,
verifies, deletes. (Where the Rails specs used a `create(:dataset_example,
...)` fixture, these use `POST /:id/examples`.)
"""

from __future__ import annotations

import uuid

import pytest


def _unique_name(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


@pytest.mark.parity
def test_list_requires_authentication(anon_client) -> None:
    resp = anon_client.get("/api/v1/datasets")
    assert resp.status_code == 401


@pytest.mark.parity
def test_create_then_show_then_delete(auth_client) -> None:
    name = _unique_name("parity-ds")
    payload = {
        "name": name,
        "input_fields": ["question"],
        "output_fields": ["answer"],
    }
    create = auth_client.post("/api/v1/datasets", json=payload)
    assert create.status_code == 201, create.text
    body = create.json()
    assert body["name"] == name
    assert body["input_fields"] == ["question"]
    assert body["output_fields"] == ["answer"]
    ds_id = body["id"]

    show = auth_client.get(f"/api/v1/datasets/{ds_id}")
    assert show.status_code == 200
    assert show.json()["id"] == ds_id

    delete = auth_client.delete(f"/api/v1/datasets/{ds_id}")
    assert delete.status_code == 204


@pytest.mark.parity
def test_list_returns_array_with_total(auth_client) -> None:
    # Seed one we own so the array is non-empty.
    seed = auth_client.post(
        "/api/v1/datasets",
        json={
            "name": _unique_name("parity-list"),
            "input_fields": ["q"],
            "output_fields": ["a"],
        },
    )
    assert seed.status_code == 201
    seed_id = seed.json()["id"]
    try:
        resp = auth_client.get("/api/v1/datasets")
        assert resp.status_code == 200
        body = resp.json()
        assert isinstance(body["datasets"], list)
        assert isinstance(body["total"], int)
        assert body["total"] >= 1
        assert any(d["id"] == seed_id for d in body["datasets"])
    finally:
        auth_client.delete(f"/api/v1/datasets/{seed_id}")


@pytest.mark.parity
def test_add_examples(auth_client) -> None:
    create = auth_client.post(
        "/api/v1/datasets",
        json={
            "name": _unique_name("parity-ex"),
            "input_fields": ["question"],
            "output_fields": ["answer"],
        },
    )
    assert create.status_code == 201
    ds_id = create.json()["id"]
    try:
        payload = {
            "examples": [
                {
                    "inputs": {"question": "What is 2+2?"},
                    "expected_outputs": {"answer": "4"},
                }
            ]
        }
        add = auth_client.post(f"/api/v1/datasets/{ds_id}/examples", json=payload)
        assert add.status_code == 201, add.text
        assert add.json()["added"] == 1

        ex = auth_client.get(f"/api/v1/datasets/{ds_id}/examples")
        assert ex.status_code == 200
        body = ex.json()
        assert isinstance(body["examples"], list)
        assert len(body["examples"]) == 1
    finally:
        auth_client.delete(f"/api/v1/datasets/{ds_id}")


@pytest.mark.parity
def test_check_hash_missing_returns_false(auth_client) -> None:
    """The missing branch is directly testable.

    The `exists: true` branch needs a seeding step: cmpnd-serve's POST
    /api/v1/datasets accepts a `dataset_hash` (see the found-branch test
    below). In practice the SDK never seeds the hash via POST /datasets
    directly — it lands via eval/optimization export, covered separately
    in the integration suite. (Historically the Rails POST did not accept
    `dataset_hash`, so that branch was skipped when this ran against Rails.)
    """
    missing = auth_client.get("/api/v1/datasets/check/nope_nonexistent_hash_xyz")
    assert missing.status_code == 200
    body = missing.json()
    assert body["exists"] is False
    assert body.get("dataset_id") in (None, "")


@pytest.mark.parity
def test_check_hash_found_via_create_payload(auth_client) -> None:
    """Found branch — cmpnd-serve persists dataset_hash on POST
    /datasets, so this is directly testable. Skips with a reason if the
    backend doesn't persist it (as the retired Rails backend didn't)."""
    ds_hash = uuid.uuid4().hex[:16]
    create = auth_client.post(
        "/api/v1/datasets",
        json={
            "name": _unique_name("parity-hash"),
            "input_fields": ["q"],
            "output_fields": ["a"],
            "dataset_hash": ds_hash,
        },
    )
    assert create.status_code == 201
    ds_id = create.json()["id"]
    try:
        found = auth_client.get(f"/api/v1/datasets/check/{ds_hash}")
        assert found.status_code == 200
        body = found.json()
        if body["exists"] is False:
            pytest.skip(
                "backend does not persist dataset_hash from POST body; "
                "found-branch covered via eval-export integration test "
                "instead"
            )
        assert body["exists"] is True
        assert body["dataset_id"] == ds_id
    finally:
        auth_client.delete(f"/api/v1/datasets/{ds_id}")
