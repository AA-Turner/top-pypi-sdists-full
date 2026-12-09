"""End-to-end test fixtures for the cmpnd SDK.

These tests run against a live backend (review app or local). They require:
  - CMPND_E2E_API_KEY: API key for the test server

All LM inference in the e2e tree is served by a deterministic in-process fake
(``tests/e2e/fake_lm.py``, CMP-255) — **no e2e test ever talks to a real
provider**. Real-provider behavior (does a model actually pick a tool, does
optimization actually lift, are token counts real) is verified by the nightly
*twins* in ``tests/real_models/``, never here. Modules not yet ported to the fake
(the in-Lambda deploy/execute tests — need the Phase 3 Lambda fake — and the
ReAct tool-span test — needs the Phase 4 tool responder) are skipped pending
their phase rather than run against a real LM.
"""

from __future__ import annotations

import os
import time
from collections import Counter
from collections.abc import Callable, Mapping
from typing import Any

import httpx
import pytest

import cmpnd
from cmpnd.exporter import BatchExporter, ensure_exporter_started, get_exporter, shutdown_exporter
from tests.e2e import fake_lm

# ---------------------------------------------------------------------------
# Environment configuration
# ---------------------------------------------------------------------------

E2E_ENDPOINT = os.getenv("CMPND_E2E_ENDPOINT", "http://localhost:3000")
CMPND_E2E_API_KEY = os.getenv("CMPND_E2E_API_KEY")

# ---------------------------------------------------------------------------
# Skip logic — skip entire module when env vars are missing
# ---------------------------------------------------------------------------

pytestmark = pytest.mark.e2e


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "e2e: end-to-end tests requiring a live server")


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    # In-process inference is served by the deterministic fake, so the e2e
    # suite no longer requires a third-party LM key — only a live backend.
    # (Modules not yet ported to the fake are skip-marked pending their phase,
    # not run against a real LM — see this module's docstring.)
    if not CMPND_E2E_API_KEY:
        skip = pytest.mark.skip(reason="CMPND_E2E_API_KEY env var required")
        for item in items:
            if "e2e" in item.keywords:
                item.add_marker(skip)


# ---------------------------------------------------------------------------
# TraceCapture — intercepts exported trace IDs
# ---------------------------------------------------------------------------


class TraceCapture:
    """Records trace IDs as they pass through the exporter."""

    def __init__(self) -> None:
        self.trace_ids: list[str] = []

    def reset(self) -> None:
        self.trace_ids.clear()

    @property
    def last_trace_id(self) -> str | None:
        return self.trace_ids[-1] if self.trace_ids else None


# Module-level instance shared across all tests
_trace_capture = TraceCapture()
_original_export_trace = BatchExporter.export_trace


def _patched_export_trace(exporter_self, trace):
    """Intercept export_trace to record trace_id, then delegate."""
    _trace_capture.trace_ids.append(str(trace.trace_id))
    return _original_export_trace(exporter_self, trace)


# Apply the monkey-patch at module level so it survives exporter restarts
BatchExporter.export_trace = _patched_export_trace


# ---------------------------------------------------------------------------
# Flush helper
# ---------------------------------------------------------------------------


def flush_and_wait(seconds: float = 3.0) -> None:
    """Force-flush the exporter queue and wait for server ingestion.

    Call this in test methods AFTER running DSPy programs and BEFORE
    querying the server API. The sleep does not guarantee that serve has
    published every span, so a test that reads spans waits for the ones it
    asserts on through ``ServerClient.get_trace`` and ``spans_ready``.
    """
    exporter = get_exporter()
    if exporter:
        # Wait for the background thread to drain the queue into its batch
        for _ in range(100):  # up to 10s
            if exporter.health().queue_depth == 0:
                break
            time.sleep(0.1)
        # Wait for one flush cycle so the batch is actually POSTed
        time.sleep(max(getattr(exporter._config, "flush_interval_seconds", 1), 1) + 0.5)
    # shutdown_exporter() sets _exporter = None so ensure_exporter_started()
    # will create a fresh one for the next test.
    shutdown_exporter()
    ensure_exporter_started()
    # Give the server time to ingest
    time.sleep(seconds)


def generated_program_id(module: Any) -> str:
    """The program id serve gives the name the SDK generates for ``module``.

    An unnamed program's traces carry this id, so it is the program identity a test
    compares. The name resolves to the same id on every call.
    """
    from cmpnd import program_naming

    exporter = ensure_exporter_started()
    program_id = program_naming.resolve_generated_name(exporter, program_naming.generated_program_name(module))
    assert program_id is not None, "serve did not resolve the generated program name"
    return program_id


# ---------------------------------------------------------------------------
# ServerClient — thin wrapper around the serve API
# ---------------------------------------------------------------------------


def _has_spans(detail: dict[str, Any]) -> bool:
    spans = detail.get("spans")
    return isinstance(spans, list) and len(spans) > 0


SpanTypes = str | tuple[str, ...]


def spans_ready(
    at_least: Mapping[SpanTypes, int] | None = None,
    *,
    total: int = 1,
    parents_resolved: bool = False,
) -> Callable[[dict[str, Any]], bool]:
    """A ``get_trace`` ready predicate for the spans a test asserts on.

    Serve admits a trace's spans page by page, so a trace can be readable with
    only some of its spans. A test that asserts on particular spans waits for
    them with this predicate rather than for the first span.

    ``at_least`` maps a span type, or a tuple of alternative span types, to the
    fewest spans of those types the trace must show. ``total`` is the fewest
    spans of any type. ``parents_resolved`` also waits until every span's
    ``parent_span_id`` names a span in the trace.
    """
    minimums = dict(at_least or {})

    def ready(detail: dict[str, Any]) -> bool:
        spans = detail.get("spans")
        if not isinstance(spans, list) or len(spans) < total:
            return False
        counts = Counter(span.get("span_type") for span in spans)
        for types, minimum in minimums.items():
            alternatives = (types,) if isinstance(types, str) else types
            if sum(counts[t] for t in alternatives) < minimum:
                return False
        if parents_resolved:
            span_ids = {span.get("span_id") for span in spans}
            if any(span.get("parent_span_id") and span["parent_span_id"] not in span_ids for span in spans):
                return False
        return True

    return ready


class ServerClient:
    """HTTP client for querying the serve API during tests."""

    def __init__(self, endpoint: str, api_key: str) -> None:
        self._client = httpx.Client(
            base_url=endpoint,
            headers={
                "X-API-Key": api_key,
                "Content-Type": "application/json",
            },
            timeout=30.0,
        )

    def close(self) -> None:
        self._client.close()

    # -- Traces -------------------------------------------------------------

    def _rest_of_pages(self, trace_id: str, first: dict[str, Any]) -> dict[str, Any] | None:
        """The trace with every page's spans, following ``next_cursor`` from
        ``first``; ``None`` when a later page answers ``trace_read_restart``."""
        detail, spans = first, list(first.get("spans") or [])
        while cursor := detail.get("next_cursor"):
            response = self._client.get(f"/api/v1/traces/{trace_id}", params={"cursor": cursor}, timeout=10.0)
            if response.status_code == 409:
                return None
            response.raise_for_status()
            detail = response.json()
            spans.extend(detail.get("spans") or [])
        return {**detail, "spans": spans}

    def get_trace(
        self,
        trace_id: str,
        *,
        ready: Callable[[dict[str, Any]], bool] | None = None,
        timeout: float = 60.0,
        interval: float = 2.0,
    ) -> dict[str, Any]:
        """Wait for a selected trace and the fields its caller will assert.

        With no ``ready`` predicate, waits until the trace has at least one
        span. The trace header and its spans are published by separate
        projection consumers, each on its own cadence, so a header can be
        visible before the first span is. Spans are admitted page by page, so
        a trace can also show some spans before the rest. A test that asserts
        on particular spans passes a predicate from ``spans_ready``.
        """
        if ready is None:
            ready = _has_spans
        deadline = time.monotonic() + timeout
        last_detail: dict[str, Any] | None = None
        last_status: int | None = None
        while (remaining := deadline - time.monotonic()) > 0:
            try:
                response = self._client.get(f"/api/v1/traces/{trace_id}", timeout=min(10.0, remaining))
            except httpx.TimeoutException:
                response = None
            if response is not None:
                last_status = response.status_code
                if response.status_code == 200:
                    detail = response.json()
                    assert isinstance(detail, dict), f"trace {trace_id} returned a non-object detail"
                    detail = self._rest_of_pages(trace_id, detail)
                    if detail is None:
                        continue  # the walk crossed a new read model; poll again from the first page
                    last_detail = detail
                    if ready(detail) and time.monotonic() <= deadline:
                        return detail
                elif response.status_code != 404:
                    response.raise_for_status()
            remaining = deadline - time.monotonic()
            if remaining > 0:
                time.sleep(min(interval, remaining))
        if last_detail is None:
            raise AssertionError(f"trace {trace_id} did not appear within {timeout}s; last HTTP status={last_status}")
        trace = last_detail.get("trace") or last_detail
        spans = last_detail.get("spans")
        span_types = (
            dict(sorted(Counter(str(span.get("span_type")) for span in spans).items()))
            if isinstance(spans, list)
            else None
        )
        raise AssertionError(
            f"trace {trace_id} did not reach the asserted state within {timeout}s; "
            f"last trace status={trace.get('status')!r}, "
            f"spans={len(spans) if isinstance(spans, list) else None}, span types={span_types}"
        )

    def search_traces(self, **filters) -> dict:
        resp = self._client.post("/api/v1/traces/search", json=filters)
        resp.raise_for_status()
        return resp.json()

    # -- Evals --------------------------------------------------------------

    def get_eval(self, eval_id: str) -> dict:
        resp = self._client.get(f"/api/v1/evals/{eval_id}")
        resp.raise_for_status()
        return resp.json()

    def search_evals(self, **filters) -> dict:
        resp = self._client.post("/api/v1/evals/search", json=filters)
        resp.raise_for_status()
        return resp.json()

    # -- Optimizations ------------------------------------------------------

    def get_optimization(self, opt_id: str) -> dict:
        resp = self._client.get(f"/api/v1/optimizations/{opt_id}")
        resp.raise_for_status()
        return resp.json()

    def search_optimizations(self, **filters) -> dict:
        resp = self._client.post("/api/v1/optimizations/search", json=filters)
        resp.raise_for_status()
        return resp.json()

    def get_optimize_status(self, deployment_id: str, optimizer: str, opt_id: str) -> dict:
        """The status route the SDK polls a run on, which names serve's ``settlement`` once it settles."""
        resp = self._client.get(f"/api/v1/deployments/{deployment_id}/optimize/{optimizer}/{opt_id}")
        resp.raise_for_status()
        return resp.json()

    def get_optimization_iterations(self, opt_id: str) -> dict:
        resp = self._client.get(f"/api/v1/optimizations/{opt_id}/iterations")
        resp.raise_for_status()
        return resp.json()

    def get_optimization_candidates(self, opt_id: str) -> dict:
        resp = self._client.get(f"/api/v1/optimizations/{opt_id}/candidates")
        resp.raise_for_status()
        return resp.json()

    # -- Deployments --------------------------------------------------------

    def get_deployment(self, deployment_id: str) -> dict:
        resp = self._client.get(f"/api/v1/deployments/{deployment_id}")
        resp.raise_for_status()
        return resp.json()

    def get_deployment_openapi(self, deployment_id: str) -> str:
        resp = self._client.get(f"/api/v1/deployments/{deployment_id}/openapi")
        resp.raise_for_status()
        return resp.text

    # -- Auth ---------------------------------------------------------------

    def get_me(self) -> dict:
        resp = self._client.get("/api/v1/auth/me")
        resp.raise_for_status()
        return resp.json()


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


def _pin_fake_lm() -> None:
    """Set dspy's active LM to the deterministic in-process fake (CMP-255).

    The dummy api_key/api_base satisfy DSPy's LM configuration; the fake
    ignores them. Only touches ``dspy.settings.lm`` — the litellm
    provider map (and any test-specific responder) is left alone.
    """
    import dspy

    lm = dspy.LM(fake_lm.FAKE_MODEL, api_key="stub", api_base="http://fake.invalid", max_tokens=300, cache=False)
    dspy.configure(lm=lm)


def _configure_fake_lm() -> None:
    """Register the fake provider and pin it as dspy's active LM."""
    fake_lm.register()
    _pin_fake_lm()


@pytest.fixture(autouse=True)
def _enforce_fake_lm():
    """Re-pin the fake LM before every e2e test — the deterministic-LM invariant.

    ``dspy.configure(lm=…)`` is process-global, so a test that configures a real
    LM (e.g. via ``committee_task.build_program``) would leak it into whichever
    sibling tests share its pytest-xdist worker, which then parse real-model
    prose against the ChatAdapter envelope and fail. Re-pinning the fake at the
    start of each test contains any such leak to the test that caused it. A test
    that legitimately needs a different LM must use ``dspy.context`` (scoped),
    never ``dspy.configure`` (global). No e2e test talks to a real provider —
    real-provider behavior lives in the nightly ``tests/real_models/`` twins.

    This only re-pins ``dspy.settings.lm`` — it does not re-register the provider,
    so a test-specific responder (e.g. the ReAct trajectory fake) set by another
    autouse fixture survives regardless of fixture ordering.
    """
    if CMPND_E2E_API_KEY:
        _pin_fake_lm()
    yield


@pytest.fixture(scope="session")
def server_client() -> ServerClient:
    client = ServerClient(endpoint=E2E_ENDPOINT, api_key=CMPND_E2E_API_KEY or "")
    yield client
    client.close()


@pytest.fixture(scope="session")
def trace_capture() -> TraceCapture:
    return _trace_capture


@pytest.fixture(scope="session", autouse=True)
def configure_cmpnd_and_dspy():
    """Configure cmpnd + dspy for the entire test session.

    The session LM is the deterministic in-process fake — every e2e test runs
    it. Real-provider checks live in the nightly ``tests/real_models/`` twins, not
    here.
    """
    if not CMPND_E2E_API_KEY:
        yield
        return

    cmpnd.configure(
        api_key=CMPND_E2E_API_KEY or "",
        endpoint=E2E_ENDPOINT,
        project="e2e-tests",
        flush_interval_seconds=1,
    )
    cmpnd.auto_instrument()
    _configure_fake_lm()

    yield

    shutdown_exporter()
    # Restore original export_trace
    BatchExporter.export_trace = _original_export_trace


@pytest.fixture(autouse=True)
def reset_capture(trace_capture: TraceCapture):
    """Per-test fixture: reset trace capture before each test."""
    trace_capture.reset()
    yield


@pytest.fixture(scope="session")
def current_user_id(server_client) -> str | None:
    """Return the UUID of the user the test API key is attributed to, or None
    iff the server explicitly reports the key as unattributed.

    This fixture is strict on purpose. Any other failure mode — HTTP error from
    /api/v1/auth/me, missing "user" key in the response, malformed JSON — will
    raise rather than silently return None. Returning None for transient or
    auth-broken responses would let tests skip (via `if current_user_id is None`)
    and a regression in attribution wiring would land green.

    Tests that need attribution should skip when this is None — that's the
    legitimate "legacy unattributed key, retest with a fresh one" path:
        if current_user_id is None:
            pytest.skip("test api key has no user attribution; recreate it via the web UI")
    """
    if not CMPND_E2E_API_KEY:
        return None

    me = server_client.get_me()  # raises on HTTP errors via raise_for_status
    if "user" not in me:
        raise RuntimeError(f"unexpected /api/v1/auth/me response shape (no 'user' key): {me!r}")
    user = me["user"]
    if user is None:
        return None  # server confirmed: this api key is unattributed
    if not isinstance(user, dict) or "id" not in user:
        raise RuntimeError(f"unexpected /api/v1/auth/me 'user' shape: {user!r}")
    return user["id"]
