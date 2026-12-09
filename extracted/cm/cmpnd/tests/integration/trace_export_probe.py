"""Export one trace through whatever ``cmpnd`` is installed, then read it back.

A standalone script, not a pytest module, because its whole point is to run under
an interpreter that has a *published* wheel installed and nothing of this
checkout on its path: ``compat_sweep.py`` executes it once per published client,
inside that client's throwaway venv. A pytest wrapper (``test_trace_export.py``)
runs the same file against HEAD, so one implementation covers both and the two
cannot drift.

**Why this exists.** Exporting traces is the SDK's core job, and neither of the
sweep's other probes has the client export one. The deploy probe's traces come
from the worker's kernel, not the client, and the optimization-run probe is
record-keeping only. So a serve that refuses the trace payload a published client
sends, such as serve answering 422 to a client that still sends the flat trace
keys, passed the sweep while every user of that client lost their traces.

**What it proves.** The installed SDK instruments a local DSPy program, exports
the trace that program's run produces in whatever shape this client sends, and
serve accepts it and serves it back: the trace with the status the run produced,
and every span the run produced, parented as the run nested them. The script
never names an ingest route or a payload field, so it checks the client's own
choice of both.

Deliberately LM-free: the program is two plain ``dspy.Module`` classes, one
calling the other, and neither calls a model. A module call is all the SDK needs
to open a trace and a span, so the proof needs no provider.

Every API it touches exists unchanged from cmpnd 0.107.0 (the compatibility
floor) through HEAD: ``configure``, ``auto_instrument``, ``trace_id``,
``flush_exporter``, ``cmpnd.exporter.ensure_exporter_started`` and
``cmpnd.exporter.shutdown_exporter``. Keep it that way: an API this script needs
is an API the floor cannot rise past without a matching edit here.

Reads ``CMPND_ENDPOINT`` / ``CMPND_API_KEY`` from the environment, the same two
the deploy probe uses.

    CMPND_ENDPOINT=... CMPND_API_KEY=... python trace_export_probe.py
"""

from __future__ import annotations

import os
import sys
import time
import uuid
from typing import Any

# How long the exporter may take to have serve accept the trace. One trace of two
# spans goes out in one request; the budget covers a loaded CI box.
FLUSH_TIMEOUT_S = 30.0

# How long to wait for the trace to read back complete. Serve folds an accepted
# trace into the read model it serves, so the first reads may answer 404 or a
# trace still in progress; the budget covers a loaded CI box, not an expected
# delay.
READBACK_TIMEOUT_S = 60.0
READBACK_INTERVAL_S = 0.5

# The status a run that raised nothing gives its trace and each of its spans.
STATUS_OK = "ok"


def fail(message: str) -> int:
    """Report a probe failure the CI log renders as an annotation."""
    print(f"::error::trace-export probe: {message}", file=sys.stderr)
    return 1


def build_program() -> Any:
    """A two-module DSPy program that calls no LM: ``ProbePipeline`` calls
    ``ProbeEcho``, so the run produces a root span and one child span."""
    import dspy

    class ProbeEcho(dspy.Module):
        def forward(self, question: str) -> dspy.Prediction:
            return dspy.Prediction(answer=question)

    class ProbePipeline(dspy.Module):
        def __init__(self) -> None:
            super().__init__()
            self.echo = ProbeEcho()

        def forward(self, question: str) -> dspy.Prediction:
            return self.echo(question=question)

    return ProbePipeline()


# The spans the run above produces, by name, each with its parent's name (None
# for the root). The SDK names a module span ``<class>.forward``.
EXPECTED_SPANS: dict[str, str | None] = {
    "ProbePipeline.forward": None,
    "ProbeEcho.forward": "ProbePipeline.forward",
}


def read_back(endpoint: str, api_key: str, trace_id: str) -> tuple[dict[str, Any] | None, str]:
    """Poll ``GET /api/v1/traces/{trace_id}`` until the trace reads back finished
    with all its spans.

    Returns (detail, reason). A detail comes back only once the trace reports
    ``ok`` and holds every expected span. Until then a trace that lost its
    finalize or a span would read as a partial trace, which must not pass.
    """
    import httpx

    deadline = time.monotonic() + READBACK_TIMEOUT_S
    last = "never responded"
    with httpx.Client(base_url=endpoint, headers={"X-API-Key": api_key}, timeout=10.0) as client:
        while time.monotonic() < deadline:
            try:
                detail, last = _read_pages(client, trace_id)
            except Exception as exc:  # noqa: BLE001 — any transport failure is just "not yet"
                detail, last = None, f"request failed: {exc}"
            if detail is not None:
                status = (detail.get("trace") or {}).get("status")
                spans = detail.get("spans") or []
                if status == STATUS_OK and len(spans) >= len(EXPECTED_SPANS):
                    return detail, ""
                last = f"trace status {status!r} with {len(spans)} span(s)"
            time.sleep(READBACK_INTERVAL_S)
    return None, last


def _read_pages(client: Any, trace_id: str) -> tuple[dict[str, Any] | None, str]:
    """Walk every page of ``GET /api/v1/traces/{trace_id}`` with raw httpx,
    following ``next_cursor``. Returns the trace with every page's spans, or
    ``None`` and why. A refusal, ``trace_read_restart`` included, reads as
    "not yet", and the next poll walks from the first page again."""
    spans: list[dict[str, Any]] = []
    params: dict[str, str] = {}
    while True:
        response = client.get(f"/api/v1/traces/{trace_id}", params=params)
        if response.status_code != 200:
            return None, f"HTTP {response.status_code}: {response.text[:200]}"
        page: dict[str, Any] = response.json()
        spans.extend(page.get("spans") or [])
        cursor = page.get("next_cursor")
        if not cursor:
            return {**page, "spans": spans}, ""
        params = {"cursor": cursor}


def check_spans(spans: list[dict[str, Any]]) -> list[str]:
    """Compare the spans serve holds with the ones the run produced. Returns one
    line per difference."""
    names_by_id = {span.get("span_id"): span.get("name") for span in spans}
    problems: list[str] = []
    seen = sorted(str(span.get("name")) for span in spans)
    if seen != sorted(EXPECTED_SPANS):
        problems.append(f"spans {seen}, want {sorted(EXPECTED_SPANS)}")
    for span in spans:
        name = span.get("name")
        if name not in EXPECTED_SPANS:
            continue
        parent = names_by_id.get(span.get("parent_span_id"))
        if parent != EXPECTED_SPANS[name]:
            problems.append(f"{name}: parent {parent!r}, want {EXPECTED_SPANS[name]!r}")
        if span.get("status") != STATUS_OK:
            problems.append(f"{name}: status {span.get('status')!r}, want {STATUS_OK!r}")
    return problems


def main() -> int:
    endpoint = os.environ.get("CMPND_ENDPOINT") or "http://localhost:3000"
    api_key = os.environ.get("CMPND_API_KEY")
    if not api_key:
        return fail("CMPND_API_KEY is unset — nothing to authenticate as")

    import cmpnd
    import cmpnd.exporter

    installed = getattr(cmpnd, "__version__", "unknown")
    print(f"probing cmpnd {installed} against {endpoint}")

    cmpnd.configure(api_key=api_key, endpoint=endpoint)
    if cmpnd.exporter.ensure_exporter_started() is None:
        return fail("no exporter after configure() — the SDK would silently export nothing")
    cmpnd.auto_instrument()

    # A fresh question per probe, so the read-back proves serve stored THIS run.
    question = f"trace-export-probe-{uuid.uuid4().hex[:12]}"
    prediction = build_program()(question=question)
    trace_id = cmpnd.trace_id(prediction)
    if not trace_id:
        return fail("the instrumented run returned no trace id — the SDK opened no trace for it")
    print(f"ran an instrumented program as trace {trace_id}")

    # The call that broke. flush_exporter() is True only when serve accepted
    # every queued record, so a refused trace fails here, named as a refusal.
    accepted = cmpnd.flush_exporter(timeout=FLUSH_TIMEOUT_S)
    cmpnd.exporter.shutdown_exporter()
    if not accepted:
        return fail(
            f"serve did not accept trace {trace_id} within {FLUSH_TIMEOUT_S:.0f}s — "
            "it refused the client's trace payload, or never answered (see the SDK's warnings above)"
        )

    detail, reason = read_back(endpoint, api_key, trace_id)
    if detail is None:
        return fail(f"trace {trace_id} was accepted but never read back finished — {reason}")

    problems = check_spans(detail.get("spans") or [])
    if problems:
        return fail(f"trace {trace_id} read back with the wrong spans — " + "; ".join(problems))

    print(f"cmpnd {installed} exported a trace serve reads back: {trace_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
