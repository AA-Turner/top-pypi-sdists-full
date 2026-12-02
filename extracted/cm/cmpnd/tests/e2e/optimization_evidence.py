"""What a hosted optimization left on serve's API, for the e2e tests that drive one.

A run's traces carry the phase that produced them as the `cmpnd.optimization.phase`
label: `rollout` for the program, `metric` for the metric's judge and `reflection` for
the proposer. Each LM span names the model it was served by. So the traces show which
binding each call spent, and these helpers read that off `POST /api/v1/traces/search`
and `GET /api/v1/traces/{id}`. They also read the status route's `settlement` and the
run's `proposal_kernels`.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Collection, Mapping
from typing import Any

from tests.e2e import helpers
from tests.e2e.conftest import ServerClient, spans_ready

# The label that names a trace's optimization phase (docs/plans/2026-11-03-trace-labels.md,
# "Reserved keys").
PHASE_LABEL = "cmpnd.optimization.phase"

# The trace search's largest page.
PAGE_SIZE = 500

# How long serve may take to settle a run, and to publish its traces, after the
# optimize call returns. The completion watcher settles on a five-second tick, and the
# trace read models trail ingest.
SETTLE_SECONDS = 90.0
TRACES_SECONDS = 90.0


def wire_model(model: str) -> str:
    """A model as the provider is asked for it: without its provider segment.

    A binding names `cmpnd-fake/echo` and the span may name `echo`, so both sides of a
    comparison drop the segment.
    """
    _, slash, rest = model.strip().partition("/")
    return rest if slash and rest else model.strip()


def run_traces(
    server_client: ServerClient, *, program_name: str, run_id: str, phases: Collection[str]
) -> list[dict[str, Any]]:
    """The run's traces in its program's trace list, once every phase in `phases` shows.

    Searched by program name, so a trace found here declares the run's program.
    """

    def search() -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        page = 1
        while True:
            answer = server_client.search_traces(program_name=program_name, page=page, page_size=PAGE_SIZE)
            traces = answer.get("traces") or []
            rows.extend(row for row in traces if row.get("optimization_run_id") == run_id)
            if len(traces) < PAGE_SIZE:
                return rows
            page += 1

    def complete() -> list[dict[str, Any]]:
        rows = search()
        return rows if set(phases) <= {phase_of(row) for row in rows} else []

    found = helpers.poll_until(complete, timeout=TRACES_SECONDS, interval=3.0)
    if not found:
        rows = search()
        raise AssertionError(
            f"program {program_name!r} lists {len(rows)} traces of optimization {run_id}, with phases "
            f"{sorted({phase_of(row) for row in rows})}; want every one of {sorted(phases)}"
        )
    return found


def phase_of(row: Mapping[str, Any]) -> str:
    labels = row.get("labels")
    return str(labels.get(PHASE_LABEL) or "") if isinstance(labels, Mapping) else ""


def lm_models_by_phase(
    server_client: ServerClient, rows: list[dict[str, Any]], *, phases_with_calls: Collection[str]
) -> dict[str, Counter[str]]:
    """Per phase, how many LM spans each model served across the run's traces.

    A trace of a phase in `phases_with_calls` is read once it shows an LM span, because
    serve publishes a trace's spans page by page. Every other trace is read as it stands.
    """
    models: dict[str, Counter[str]] = {}
    for row in rows:
        phase = phase_of(row)
        ready = spans_ready({"lm_call": 1}) if phase in phases_with_calls else spans_ready(total=1)
        detail = server_client.get_trace(str(row["trace_id"]), ready=ready)
        for span in detail.get("spans") or []:
            if span.get("span_type") == "lm_call":
                model = span.get("model_name") or (span.get("attributes") or {}).get("model_name") or ""
                models.setdefault(phase, Counter())[wire_model(str(model))] += 1
    return models


def assert_each_phase_spent_its_binding(models: Mapping[str, Counter[str]], expected: Mapping[str, str]) -> None:
    """Each phase's LM calls went to its own binding's model, and to nothing else.

    A judge or a proposer whose calls the program's model served is the silent
    substitution the run's bindings exist to prevent, and a model outside the declared
    set is spend the run cannot account for.
    """
    for phase, model in expected.items():
        served = models.get(phase, Counter())
        want = wire_model(model)
        assert served.get(want, 0) >= 1, (
            f"no {phase!r} trace of the run carries an LM span at {want!r}; its {phase} calls were "
            f"served by {dict(served)}"
        )
        others = {name: count for name, count in served.items() if name != want}
        assert not others, (
            f"the run's {phase!r} traces carry LM spans at {others}, though the {phase} binding names {want!r}"
        )


def settled_run(server_client: ServerClient, run_id: str, *, field: str | None = None) -> dict[str, Any]:
    """`GET /api/v1/optimizations/{id}` once serve has settled the run, and `field` shows."""

    def read() -> dict[str, Any]:
        run = server_client.get_optimization(run_id)
        if run.get("status") in ("running", "interrupted", "paused"):
            return {}
        return run if field is None or run.get(field) is not None else {}

    run = helpers.poll_until(read, timeout=SETTLE_SECONDS, interval=3.0)
    if not run:
        last = server_client.get_optimization(run_id)
        raise AssertionError(
            f"run {run_id} did not settle with {field or 'a status'} within {SETTLE_SECONDS:.0f}s: "
            f"status={last.get('status')!r} {field}={last.get(field or 'status')!r}"
        )
    return run


def settlement(server_client: ServerClient, deployment_id: str, run_id: str, optimizer: str = "gepa") -> str:
    """The word serve settled the run with, from the status route the SDK polls.

    The route answers `settlement` only once serve has settled the run, which can trail
    the poll that told the caller the run ended.
    """

    def read() -> str:
        answer = server_client.get_optimize_status(deployment_id, optimizer, run_id)
        return str(answer.get("settlement") or "")

    word = helpers.poll_until(read, timeout=SETTLE_SECONDS, interval=3.0)
    assert word, f"serve did not settle run {run_id} within {SETTLE_SECONDS:.0f}s"
    return word
