"""Cross-stack tests for the deploy un-happy path.

What this catches that the unit tests don't:

  - Rails ↔ stub wiring: a malformed upload routed through `bin/dev`'s real
    Rails API actually reaches the parser and the parser actually writes
    `parse_error.json` against the stub's S3-shaped storage.
  - Rails persistence: `DeployService.check_status` actually picks up
    `status=failed` from the executor and writes `failure_reason`,
    `failure_phase`, and `failed_at`.
  - Transition timestamps: `parsing_started_at` is set when the deployment
    first transitions out of `pending`, and stays earlier than `failed_at`
    (or `ready_at` on the happy path).

Each assertion below was green individually under the existing parser /
DeployService / Deployment unit specs. None of them was previously
exercised end-to-end against a live stack — that's the regression class
this file is here to catch.

Skipped when bin/dev or the stub aren't up — see ``conftest.py``.
"""

from __future__ import annotations

import io
import time
import zipfile
from datetime import datetime, timezone

import httpx
import pytest

from .conftest import upload_deploy_zip

pytestmark = [pytest.mark.integration]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _create_deployment(rails: httpx.Client, *, signature_hash: int) -> dict:
    """POST /api/v1/deployments → returns the parsed body (deployment_id +
    upload_url + upload_method + deploy_program_id)."""
    body = {
        "program_signature_hash": signature_hash,
        "signature_name": "BrokenModule(input -> output)",
        "module_class": "BrokenModule",
        "input_fields": ["input"],
        "output_fields": ["output"],
        "input_field_types": ["str"],
        "output_field_types": ["str"],
    }
    resp = rails.post("/api/v1/deployments", json=body)
    resp.raise_for_status()
    return resp.json()


def _upload_to_stub(stub_url: str, create_resp: dict, zip_bytes: bytes) -> None:
    """Mirror the SDK's deploy upload step — a single PUT to the upload slot
    via the shared conftest helper. ``stub_url`` is unused — kept in
    the signature so existing call-sites don't need editing."""
    del stub_url  # historical; the helper reads upload_url from create_resp
    upload_deploy_zip(create_resp, zip_bytes)


def _poll_until(rails: httpx.Client, deployment_id: str, *, target_statuses: set[str], timeout: float = 30.0) -> dict:
    deadline = time.time() + timeout
    last: dict = {}
    while time.time() < deadline:
        resp = rails.get(f"/api/v1/deployments/{deployment_id}")
        resp.raise_for_status()
        last = resp.json()
        if last.get("status") in target_statuses:
            return last
        time.sleep(0.5)
    pytest.fail(
        f"deployment {deployment_id} did not reach {target_statuses} within {timeout}s; "
        f"last status={last.get('status')!r} last={last!r}"
    )


def _malformed_zip() -> bytes:
    """A ZIP with no manifest.json — `_load_zip_source` raises ValueError,
    which is the cleanest deterministic parser failure path."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("not_a_manifest.txt", "no manifest here")
    return buf.getvalue()


def _parse_iso(ts: str | None) -> datetime | None:
    if not ts:
        return None
    return datetime.fromisoformat(ts)


# ---------------------------------------------------------------------------
# Un-happy path: malformed ZIP → parser failure → Rails persists details
# ---------------------------------------------------------------------------


class TestUnhappyPath:
    def test_malformed_zip_surfaces_parse_error_through_rails(
        self, rails_client: httpx.Client, parser_running: None
    ) -> None:
        # use a unique-ish hash so this run doesn't collide with seeded fixtures
        signature_hash = int(time.time() * 1000) % (2**62)
        before = datetime.now(tz=timezone.utc)

        created = _create_deployment(rails_client, signature_hash=signature_hash)
        deployment_id = created["deployment_id"]

        _upload_to_stub("http://localhost:9292", created, _malformed_zip())

        final = _poll_until(
            rails_client,
            deployment_id,
            target_statuses={"failed", "ready"},
            timeout=30.0,
        )

        assert final["status"] == "failed", f"expected failed, got {final}"

        # Reason — the wire payload from the executor is phase-only by
        # design (exception class/message/traceback never leave CloudWatch),
        # so DeployService.check_status synthesizes a constant template
        # from the phase: "Parser failed during '<phase>'".
        reason = final.get("failure_reason") or ""
        assert reason == "Parser failed during 'unpack_zip'", (
            f"failure_reason should be the phase-templated string, got {reason!r}"
        )
        assert final.get("failure_phase") == "unpack_zip", final.get("failure_phase")

        failed_at = _parse_iso(final.get("failed_at"))
        parsing_started_at = _parse_iso(final.get("parsing_started_at"))
        assert failed_at is not None, "failed_at not set on a failed deployment"
        assert parsing_started_at is not None, "parsing_started_at not set"

        # parsing must have started before the failure was recorded.
        assert parsing_started_at <= failed_at, (
            f"parsing_started_at {parsing_started_at} should precede failed_at {failed_at}"
        )

        # failure timestamp is recent (within ~5 minutes of test start).
        assert (failed_at - before).total_seconds() < 300, "failed_at is suspiciously old"

    def test_happy_path_records_parsing_then_ready(self, rails_client: httpx.Client, parser_running: None) -> None:
        """Bonus gap-2.4 proof: a real source ZIP transitions through parsing
        with `parsing_started_at < ready_at`."""
        try:
            import dspy

            from cmpnd.packaging import _get_module_signature, generate_source_zip
            from tests._identity_helpers import program_hash_for_sig
        except ImportError as exc:  # pragma: no cover
            pytest.skip(f"dspy/cmpnd not importable for happy-path test: {exc}")

        module = dspy.Predict("question -> answer")
        sig = _get_module_signature(module)
        signature_hash = program_hash_for_sig(sig)
        zip_bytes = generate_source_zip(module, None)

        created = _create_deployment(rails_client, signature_hash=signature_hash)
        deployment_id = created["deployment_id"]

        _upload_to_stub("http://localhost:9292", created, zip_bytes)

        final = _poll_until(
            rails_client,
            deployment_id,
            target_statuses={"ready", "failed"},
            timeout=60.0,
        )

        assert final["status"] == "ready", (
            f"expected ready, got {final.get('status')} (reason={final.get('failure_reason')!r})"
        )

        parsing_started_at = _parse_iso(final.get("parsing_started_at"))
        ready_at = _parse_iso(final.get("ready_at"))
        assert parsing_started_at is not None, "parsing_started_at not set on ready deployment"
        assert ready_at is not None, "ready_at not set on ready deployment"
        assert parsing_started_at <= ready_at, (
            f"parsing_started_at {parsing_started_at} should precede ready_at {ready_at}"
        )
