"""Drive one optimization run to completion through whatever ``cmpnd`` is installed.

A standalone script, not a pytest module, because its whole point is to run under
an interpreter that has a *published* wheel installed and nothing of this
checkout on its path: ``compat_sweep.py`` executes it once per published client,
inside that client's throwaway venv. A pytest wrapper
(``test_optimization_run.py``) runs the same file against HEAD, so one
implementation covers both and the two cannot drift.

**Why this exists.** Unmounting ``POST /api/v1/optimizations`` broke run creation
for every wheel on PyPI while every lane stayed green, because nothing anywhere
started an optimization run the way a user does. The deploy probe next door
drives ``cmpnd deploy - --run``, which never touches this path; the integration
and stress suites speak HTTP directly, so they assert against the routes they
themselves chose rather than the ones a client picks.

**What it proves, that a route-table diff cannot.** The client decides how to
create a run — ``cmpnd`` <= 0.8.3 POSTs a whole record to
``/api/v1/optimizations``, newer clients reserve an id and PUT to it — and this
script never names either. It asks the installed SDK to start a run, finish it,
and then reads the run back over HTTP and checks the record actually says what
the client said. A route that keeps its path and changes its meaning fails here
and passes a path-set check.

Deliberately LM-free: creating and completing a run is pure record-keeping, so
the proof needs no provider, no dataset and no optimizer. That is what makes it
cheap enough to run once per published client.

Every API it touches is byte-identical from cmpnd 0.3.0 (the compatibility
floor) through HEAD — ``configure``, ``ensure_exporter_started``,
``shutdown_exporter``, and ``OptimizationTracker(optimizer_type, program_name)``
with ``.start()`` / ``.finalize()``. Keep it that way: an API this script needs
is an API the floor cannot rise past without a matching edit here.

Reads ``CMPND_ENDPOINT`` / ``CMPND_API_KEY`` from the environment, the same two
the deploy probe uses.

    CMPND_ENDPOINT=... CMPND_API_KEY=... python optimization_run_probe.py
"""

from __future__ import annotations

import os
import sys
import time
import uuid

# The optimizer this run reports itself as. Any value serve accepts works; a real
# one keeps the record readable if someone opens it in the UI while debugging.
OPTIMIZER_TYPE = "gepa"

# How long to wait for the finished record to be readable. The completion write
# is queued on a background thread and shutdown_exporter() joins it, so in
# practice this is satisfied on the first read; the budget covers a loaded CI
# box, not an expected delay.
READBACK_TIMEOUT_S = 30.0
READBACK_INTERVAL_S = 0.5


def fail(message: str) -> int:
    """Report a probe failure the CI log renders as an annotation."""
    print(f"::error::optimization-run probe: {message}", file=sys.stderr)
    return 1


def read_back(endpoint: str, api_key: str, run_id: str) -> tuple[dict[str, object] | None, str]:
    """Poll ``GET /api/v1/optimizations/{run_id}`` until it reports a terminal run.

    Returns (record, reason). A record comes back only once the *completion*
    write has landed — until then the run reads as ``running``, which would let a
    dropped terminal write pass as success.
    """
    import httpx

    deadline = time.monotonic() + READBACK_TIMEOUT_S
    last = "never responded"
    with httpx.Client(base_url=endpoint, headers={"X-API-Key": api_key}, timeout=10.0) as client:
        while time.monotonic() < deadline:
            try:
                response = client.get(f"/api/v1/optimizations/{run_id}")
            except Exception as exc:  # noqa: BLE001 — any transport failure is just "not yet"
                last = f"request failed: {exc}"
            else:
                if response.status_code == 200:
                    record = response.json()
                    if record.get("status") == "completed":
                        return record, ""
                    last = f"status is {record.get('status')!r}, not 'completed'"
                else:
                    last = f"HTTP {response.status_code}: {response.text[:200]}"
            time.sleep(READBACK_INTERVAL_S)
    return None, last


def main() -> int:
    endpoint = os.environ.get("CMPND_ENDPOINT") or "http://localhost:3000"
    api_key = os.environ.get("CMPND_API_KEY")
    if not api_key:
        return fail("CMPND_API_KEY is unset — nothing to authenticate as")

    import cmpnd
    import cmpnd.exporter
    from cmpnd.optimizers.tracker import OptimizationTracker

    installed = getattr(cmpnd, "__version__", "unknown")
    print(f"probing cmpnd {installed} against {endpoint}")

    cmpnd.configure(api_key=api_key, endpoint=endpoint)
    if cmpnd.exporter.ensure_exporter_started() is None:
        return fail("no exporter after configure() — the SDK would silently export nothing")

    # Unique per probe so the read-back proves it found THIS run's record rather
    # than any run the org happens to hold.
    program_name = f"OptimizationRunProbe-{uuid.uuid4().hex[:12]}"
    tracker = OptimizationTracker(
        optimizer_type=OPTIMIZER_TYPE,
        program_name=program_name,
        config={"source": "optimization_run_probe"},
    )

    # The call that broke. Whichever shape this client uses, it must come back
    # holding a server-assigned id.
    tracker.start()
    run_id = tracker.optimization_run_id
    if not run_id:
        return fail("start() returned without a server-assigned optimization_run_id")
    print(f"started optimization run {run_id} ({program_name})")

    # The terminal write, then a hard flush: the completion goes out on the
    # exporter's background thread, and shutdown joins it.
    tracker.finalize()
    cmpnd.exporter.shutdown_exporter()

    record, reason = read_back(endpoint, api_key, run_id)
    if record is None:
        return fail(f"run {run_id} never read back as completed — {reason}")

    # The record must say what the client said. A create that answers with an id
    # and stores something else is exactly the failure a path-set check misses.
    mismatches = [
        f"{field}: sent {expected!r}, read {record.get(field)!r}"
        for field, expected in (
            ("run_id", run_id),
            ("program_name", program_name),
            ("optimizer_type", OPTIMIZER_TYPE),
        )
        if record.get(field) != expected
    ]
    if mismatches:
        return fail(f"run {run_id} read back with the wrong record — " + "; ".join(mismatches))

    print(f"cmpnd {installed} completed a full optimization run: {run_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
