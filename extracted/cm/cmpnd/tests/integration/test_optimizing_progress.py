"""Cross-stack proof for the optimizing-progress passthrough.

What this catches that the unit tests don't:

  - Rails ↔ stub wiring: when the executor surfaces an `optimizing` poll
    response with iteration / total_evals / budget / best_score, those
    numbers actually round-trip through `DeployService.check_status` and
    land on `Deployment.last_progress` + `Deployment.last_status_polled_at`.
  - The CLI sees them on the next `GET /api/v1/deployments/:id` and would
    render the populated optimizing line.

The stub doesn't run a real optimizer — it just reads
`iterations/{program_id}/progress.json` from disk and replays it. We
synthesize that file ourselves into the same bucket root the running
stub is using (discovered via `/healthz`), then poll Rails until it
notices.

Skipped when bin/dev or the stub aren't up — see ``conftest.py``.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import httpx
import pytest

pytestmark = [
    pytest.mark.integration,
    # CMP-250 (scope A): the worker-sandbox owns the program tree + optimize
    # status, and the serve→worker optimize forwarding is deferred to the
    # CMP-250×CMP-254 reconciliation (PR #211). This module pokes progress.json
    # into serve's root and expects the retired shared-FS writeStatus to surface
    # it — a mechanism that no longer exists on the worker-move PR. Rewrite
    # against the worker-owned optimize status once the forwarding lands: CMP-280.
    pytest.mark.skip(reason="optimize-progress passthrough reconstructed with the optimize forwarding (CMP-280)"),
]


def _create_deployment(rails: httpx.Client) -> dict:
    body = {
        "program_signature_hash": int(time.time() * 1000) % (2**62),
        "signature_name": "OptModule(question -> answer)",
        "module_class": "OptModule",
        "input_fields": ["question"],
        "output_fields": ["answer"],
        "input_field_types": ["str"],
        "output_field_types": ["str"],
    }
    resp = rails.post("/api/v1/deployments", json=body)
    resp.raise_for_status()
    return resp.json()


def _write_progress(bucket_root: Path, deploy_program_id: str, payload: dict) -> None:
    """Stage an optimizing run by writing what cmpnd-serve's writeStatus
    needs to surface "optimizing" on the program endpoint:

      - programs/{program_id}/active_optimization → bridges program_id to
        the opt_id under which progress lives (the IDs are distinct in
        production; this test reuses the program_id as a synthetic opt_id
        so the pointer is self-evident)
      - iterations/{opt_id}/progress.json → the actual progress payload
    """
    opt_id = f"opt-{deploy_program_id}"

    active_dir = bucket_root / "programs" / deploy_program_id
    active_dir.mkdir(parents=True, exist_ok=True)
    (active_dir / "active_optimization").write_text(opt_id)

    iter_dir = bucket_root / "iterations" / opt_id
    iter_dir.mkdir(parents=True, exist_ok=True)
    (iter_dir / "progress.json").write_text(json.dumps(payload))


def _poll_for_progress(rails: httpx.Client, deployment_id: str, *, timeout: float = 10.0) -> dict:
    deadline = time.time() + timeout
    last: dict = {}
    while time.time() < deadline:
        resp = rails.get(f"/api/v1/deployments/{deployment_id}")
        resp.raise_for_status()
        last = resp.json()
        if last.get("status") == "optimizing" and last.get("last_progress"):
            return last
        time.sleep(0.3)
    pytest.fail(f"deployment {deployment_id} never surfaced last_progress within {timeout}s; last={last!r}")


class TestOptimizingProgress:
    def test_optimizing_progress_round_trips_through_rails(self, rails_client: httpx.Client, stub_health: dict) -> None:
        bucket_root = Path(stub_health["bucket_root"])

        created = _create_deployment(rails_client)
        deployment_id = created["deployment_id"]
        deploy_program_id = created["deploy_program_id"]

        _write_progress(
            bucket_root,
            deploy_program_id,
            {"iteration": 14, "total_evals": 42, "budget": 100, "best_score": 0.82},
        )

        final = _poll_for_progress(rails_client, deployment_id)

        assert final["status"] == "optimizing"
        progress = final["last_progress"]
        assert progress["iteration"] == 14
        assert progress["total_evals"] == 42
        assert progress["budget"] == 100
        assert progress["best_score"] == 0.82
        assert final["last_status_polled_at"], "last_status_polled_at should be stamped on every successful poll"

    def test_optimizing_progress_refreshes_on_subsequent_poll(
        self, rails_client: httpx.Client, stub_health: dict
    ) -> None:
        bucket_root = Path(stub_health["bucket_root"])

        created = _create_deployment(rails_client)
        deployment_id = created["deployment_id"]
        deploy_program_id = created["deploy_program_id"]

        _write_progress(
            bucket_root,
            deploy_program_id,
            {"iteration": 5, "total_evals": 15, "budget": 100, "best_score": 0.40},
        )
        first = _poll_for_progress(rails_client, deployment_id)
        assert first["last_progress"]["iteration"] == 5

        _write_progress(
            bucket_root,
            deploy_program_id,
            {"iteration": 27, "total_evals": 81, "budget": 100, "best_score": 0.91},
        )

        # Poll again — Rails should pick up the refreshed payload.
        deadline = time.time() + 10.0
        latest: dict = {}
        while time.time() < deadline:
            resp = rails_client.get(f"/api/v1/deployments/{deployment_id}")
            resp.raise_for_status()
            latest = resp.json()
            if (latest.get("last_progress") or {}).get("iteration") == 27:
                break
            time.sleep(0.3)

        assert latest["last_progress"]["iteration"] == 27, (
            f"Rails should have picked up the second progress checkpoint; got {latest!r}"
        )
        assert latest["last_progress"]["best_score"] == 0.91
