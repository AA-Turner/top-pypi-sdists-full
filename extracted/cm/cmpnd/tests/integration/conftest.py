"""Cross-stack integration test fixtures.

These tests drive the full deploy flow (Rails + fake provider) running locally
under `bin/dev`. They are skipped when:

  - CMPND_API_KEY is unset (no API key seeded), or
  - CMPND_STUB_URL is unreachable, or
  - the stub is not running with STUB_RUN_PARSER=1 (the un-happy-path
    tests need the real parser to run on upload).

Set in your shell before running locally:

    export CMPND_API_KEY=...                       # from `bin/setup`
    export CMPND_ENDPOINT=http://localhost:3000    # default if unset
    export CMPND_STUB_URL=http://localhost:9292    # default if unset
    STUB_RUN_PARSER=1 bin/dev                      # restart bin/dev with parser on

Run:

    cd python-sdk && python -m pytest tests/integration/ -v
"""

from __future__ import annotations

import os

import httpx
import pytest

from cmpnd._http import upload_auth_headers
from cmpnd_ingest.endpoints import Endpoints

CMPND_API_KEY = os.environ.get("CMPND_API_KEY")
CMPND_ENDPOINT = os.environ.get("CMPND_ENDPOINT", "http://localhost:3000")
CMPND_STUB_URL = os.environ.get("CMPND_STUB_URL", "http://localhost:9292")


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers",
        "integration: cross-stack tests that need bin/dev + stub running locally",
    )


@pytest.fixture(scope="session")
def stub_health() -> dict:
    """Probe the stub's /healthz; skip the whole suite if it's down."""
    try:
        resp = httpx.get(f"{CMPND_STUB_URL}/healthz", timeout=2.0)
        resp.raise_for_status()
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"fake provider unreachable at {CMPND_STUB_URL}: {exc}")
    return resp.json()


@pytest.fixture(scope="session")
def rails_client() -> httpx.Client:
    """Authenticated httpx client against the local Rails API."""
    if not CMPND_API_KEY:
        pytest.skip("CMPND_API_KEY required for cross-stack integration tests")
    try:
        httpx.get(f"{CMPND_ENDPOINT}/up", timeout=2.0)
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"Rails unreachable at {CMPND_ENDPOINT}: {exc}")

    client = httpx.Client(
        base_url=CMPND_ENDPOINT,
        headers={"X-API-Key": CMPND_API_KEY, "Content-Type": "application/json"},
        timeout=30.0,
    )
    yield client
    client.close()


@pytest.fixture
def parser_running(stub_health: dict) -> None:
    """Skip if the stub isn't synchronously running the real parser."""
    if not stub_health.get("run_parser"):
        pytest.skip("stub not in STUB_RUN_PARSER=1 mode; restart bin/dev with it set")


def upload_deploy_zip(create_resp: dict, zip_bytes: bytes) -> None:
    """Upload a deploy ZIP to the PUT slot the create response names.

    Mirrors ``cmpnd.Client.deploy_program``'s upload step, API key included when ``upload_url``
    is on the endpoint's origin, so integration tests can drive it without the
    SDK's full deploy_program() wrapper.
    """
    upload_url = create_resp["upload_url"]
    headers = {
        "Content-Type": "application/zip",
        **upload_auth_headers(upload_url, Endpoints(CMPND_ENDPOINT), CMPND_API_KEY or ""),
    }
    with httpx.Client(timeout=30.0) as client:
        resp = client.put(upload_url, content=zip_bytes, headers=headers)
        resp.raise_for_status()
