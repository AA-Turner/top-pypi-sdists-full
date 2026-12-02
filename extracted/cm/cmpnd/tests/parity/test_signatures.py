"""cmpnd-serve signatures API conformance.

Structural cases for the per-program routes, which take a program's p_ id:
authentication and the 404 shape. The data-backed cases
(signatures/{program}/{traces,examples,evals,history}) need seeded traces and
are covered by serve's integration suite; not duplicated here.
"""

from __future__ import annotations

import pytest

UNKNOWN_PROGRAM = "p_zzzzzzzzzzzz"


@pytest.mark.parity
def test_per_program_routes_require_authentication(anon_client) -> None:
    resp = anon_client.get(f"/api/v1/signatures/{UNKNOWN_PROGRAM}/examples")
    assert resp.status_code == 401


@pytest.mark.parity
@pytest.mark.parametrize("program", [UNKNOWN_PROGRAM, "99999999"])
def test_per_program_routes_404_for_anything_but_a_held_program_id(auth_client, program) -> None:
    resp = auth_client.get(f"/api/v1/signatures/{program}/examples")
    assert resp.status_code == 404
