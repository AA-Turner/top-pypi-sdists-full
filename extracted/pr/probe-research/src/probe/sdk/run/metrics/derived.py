"""DerivedMetricsMixin, Run's methods: derived series and expression views on the run, and the
server-side reads of its metrics."""

from __future__ import annotations
import json
from collections.abc import Iterable, Iterator
from typing import Any

from probe.generated.enums import Origin
from probe.generated.units import BYTES_PER_MIB
from ....models import (
    DerivedProvenance,
    MetricBatch,
    MetricPointIn)
from probe.sdk.routes import WriteOp, path_for
from probe.sdk.guard import iter_callers
from ....foundation.safe_warn import safe_warn as _diagnostics
from ...values.unstorable import StorablePoints
from .encode import EncodedPoints

#: Points one metrics POST carries at most: the server's MAX_METRIC_POINTS_PER_REQUEST, read off the generated
#: `MetricBatch` so the two never drift. A bigger batch fails its validation, so a call is split, never dropped (S12).
MAX_POINTS_PER_REQUEST: int = next(
    rule.max_length for rule in MetricBatch.model_fields["points"].metadata if hasattr(rule, "max_length")
)
#: JSON bytes of points one metrics POST carries at most: well under the server's 32 MiB body limit
#: (`MAX_CONTENT_BYTES`, app/core/security/security.py), so long keys or labels never make a part it refuses whole.
MAX_BODY_BYTES = 8 * BYTES_PER_MIB


def _metric_batch_body(
    points: list[MetricPointIn], *, provenance: DerivedProvenance | None = None
) -> dict:
    """Serialize a metric batch. Origin is BATCH-level by design (0087): a derived
    computation writes one logical stream, so a mixed-origin batch is
    unrepresentable rather than merely discouraged.

    A logged batch stays byte-identical to what it has always been — `origin` and
    `provenance` are None-excluded, so nothing new rides on the hot path."""
    batch = MetricBatch(
        points=points,
        origin=Origin.derived if provenance is not None else None,
        provenance=provenance,
    )
    body = batch.model_dump(mode="json", exclude_none=True)
    if provenance is not None:
        body["provenance"] = _dump_provenance(provenance)
    return body


def _dump_provenance(provenance: DerivedProvenance) -> dict:
    # `inputs` are SeriesSelectors, whose READ-side fields (smoothing_factor,
    # smoothing_window, x_axis...) carry defaults. Dumped normally they land
    # in stored provenance as smoothing settings on a lineage record that has
    # nothing to do with smoothing — noise a human then has to discount.
    # exclude_defaults keeps only what the caller actually declared.
    return provenance.model_dump(mode="json", exclude_none=True, exclude_defaults=True)


def make_derived_fields(*, producer: str, note: str | None = None, code_ref: str | None = None) -> dict:
    """The fields that make a metrics body DERIVED, as `log_derived` sends them: for an importer that queues points it
    made itself (`connectors/backfill/run_points.py`)."""
    provenance = DerivedProvenance(producer=producer, note=note, code_ref=code_ref)
    return {"origin": Origin.derived.value, "provenance": _dump_provenance(provenance)}


def _build_model_bodies(points: list[MetricPointIn], provenance: DerivedProvenance | None = None) -> Iterator[dict]:
    """The metrics bodies of `points`, each at most `MAX_POINTS_PER_REQUEST` points and `MAX_BODY_BYTES`, in order."""
    for start in range(0, len(points), MAX_POINTS_PER_REQUEST):
        yield from _split_by_bytes(
            _metric_batch_body(points[start : start + MAX_POINTS_PER_REQUEST], provenance=provenance)
        )


def _build_encoded_bodies(encoded: EncodedPoints) -> Iterator[dict]:
    """`_build_model_bodies` for a `log()` row: the same cuts, and dumped to measure only when near the limit."""
    points = encoded.to_points()
    if _is_one_request(encoded):
        yield {"points": points}
        return
    for start in range(0, len(points), MAX_POINTS_PER_REQUEST):
        for body in _split_by_bytes({"points": points[start : start + MAX_POINTS_PER_REQUEST]}):
            yield {"points": StorablePoints(body["points"])}


def _log_row(run: Any, encoded: EncodedPoints, *, is_strict: bool | None) -> bool:
    """Write a `log()` row to the process's row file (`delivery/sinks/rows.py`); False when it must go as a POST of its
    own: the file is off or not open, or the row is more than one request may carry."""
    rows = run._client._delivery.rows
    if not rows.is_ready(is_strict=is_strict) or not _is_one_request(encoded):
        return False
    rows.write_row(
        path_for(WriteOp.METRICS, run.id), run._stamp_writer({}), encoded,
        queue_instead=lambda: _send_metric_bodies(run, _build_encoded_bodies(encoded), is_strict=is_strict),
    )
    return True


def _is_one_request(encoded: EncodedPoints) -> bool:
    return encoded.count <= MAX_POINTS_PER_REQUEST and encoded.get_max_json_chars() <= MAX_BODY_BYTES


def _send_metric_bodies(run: Any, bodies: Iterable[dict], *, is_strict: bool | None):
    """Write `bodies` (one write's points, cut to what a request may carry) as metrics POSTs, in order.

    Each POST is an ordinary metric op (its own op id, retried and dead-lettered alone); the server keeps one point
    per series and step, so a resent part is never stored twice. Under `is_strict` a failed part raises and the
    parts after it are not sent: the ones before it are stored. Returns the one answer for a single POST; for
    several, None when any was queued (harbor.py reads None as "spooled"), else the answers merged."""
    answers = [  # the route inline: test_queued_routes_are_keyed reads it from here
        run._client.write("POST", path_for(WriteOp.METRICS, run.id), run._stamp_writer(body), strict=is_strict)
        for body in bodies
    ]
    if len(answers) <= 1:
        return answers[0] if answers else None
    if any(answer is None for answer in answers):
        return None
    return _merge_answers(answers)


def _split_by_bytes(body: dict) -> list[dict]:
    """`body` as parts whose points fit `MAX_BODY_BYTES` as JSON (an over-count: non-ASCII is escaped); one part
    when they fit, which is every ordinary call."""
    wire = body["points"]
    if len(wire) < 2 or len(json.dumps(wire)) <= MAX_BODY_BYTES:
        return [body]
    parts: list[dict] = []
    part: list[dict] = []
    size = 2  # the list's brackets
    for point in wire:
        weight = len(json.dumps(point)) + 2  # its ", " (the first point's is spare)
        if part and size + weight > MAX_BODY_BYTES:
            parts.append({**body, "points": part})
            part, size = [], 2
        part.append(point)
        size += weight
    parts.append({**body, "points": part})
    return parts


#: The counts in a metrics answer (`MetricInsertResult`, or the queued door's 202) that add up over parts, and its
#: lists that join.
_SUMMED_FIELDS = ("inserted", "deduped", "ignored_existing_steps", "accepted")
_JOINED_FIELDS = ("messages",)


def _merge_answers(answers: list[Any]) -> Any:
    """Several parts' answers as one: the counts add up, the lists join, `ignored_existing` is one entry a series
    (as the server's `merge_ignored_series`), anything else (the run's `series_count`) is the last part's. Only
    the caller's return value: each part's own answer is read for its ignored-points warning as it lands
    (`delivery/ops/ignored_points.py`)."""
    if not all(isinstance(answer, dict) for answer in answers):
        return answers[-1]
    merged = dict(answers[-1])
    for name in _SUMMED_FIELDS:
        values = [answer.get(name) for answer in answers]
        if all(type(value) is int for value in values):
            merged[name] = sum(values)
    for name in _JOINED_FIELDS:
        lists = [answer.get(name) for answer in answers]
        if all(isinstance(value, list) for value in lists):
            merged[name] = [entry for entries in lists for entry in entries]
    ignored = [answer.get("ignored_existing") for answer in answers]
    if all(isinstance(entries, list) for entries in ignored):
        merged["ignored_existing"] = _merge_ignored_series(entry for entries in ignored for entry in entries)
    return merged


def _merge_ignored_series(entries: Any) -> list[dict]:
    """One `IgnoredSeries` a (kind, key): counts add, the step range widens; most points first."""
    by_series: dict[tuple, dict] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        known = by_series.setdefault((entry.get("kind"), entry.get("key")), {**entry, "count": 0})
        known["count"] += int(entry.get("count") or 0)
        for name, pick in (("first_step", min), ("last_step", max)):
            if isinstance(entry.get(name), int) and isinstance(known.get(name), int):
                known[name] = pick(known[name], entry[name])
    return sorted(by_series.values(), key=lambda entry: (-entry["count"], str(entry.get("kind")), str(entry.get("key"))))


def _keep_first_steps(key: str, rows: list[MetricPointIn], provenance: DerivedProvenance) -> list[MetricPointIn]:
    """`rows` as sent: whole when they go as one request, where the server keeps a repeated step's first value and
    reports the others as conflicts. A curve sent as several requests keeps only each step's first point, with a
    warning naming what it left out, so a retried earlier part cannot change which value is stored (S12 review)."""
    firsts: dict[int, MetricPointIn] = {}
    for row in rows:
        firsts.setdefault(row.step_index, row)
    if len(firsts) == len(rows):
        return rows
    if len(rows) <= MAX_POINTS_PER_REQUEST and len(_split_by_bytes(_metric_batch_body(rows, provenance=provenance))) == 1:
        return rows
    _diagnostics.warn(f"probe: log_derived_series({key!r}) left out {len(rows) - len(firsts)} repeated step value(s): "
                      "a curve this long goes as several requests, and only a step's first value is ever stored.")
    return list(firsts.values())


def _derived_provenance(
    *,
    producer: str,
    note: str | None,
    inputs: list[Any] | None,
    code_ref: str | None,
    kind: str,
) -> DerivedProvenance:
    """Build the provenance record for a derived write.

    `inputs` is self-declared lineage: which stored series the computation read.
    Bare strings are the common case and resolve to `{key, kind}` against the
    batch's own kind, so a caller writing `inputs=["eval/mean_reward"]` gets a
    real selector rather than a rejected body.
    """
    selectors = None
    if inputs:
        selectors = [
            {"key": item, "kind": kind} if isinstance(item, str) else item for item in inputs
        ]
    return DerivedProvenance(producer=producer, note=note, inputs=selectors, code_ref=code_ref)


class DerivedMetricsMixin:
    """Part of Run: its methods run with `self` the Run; compose() folds them into Run."""

    # -- derived metrics (computed after the fact, research-os 0087) --------
    def log_derived(
        self,
        metrics: dict[str, float],
        *,
        step: int,
        producer: str,
        note: str | None = None,
        inputs: list[Any] | None = None,
        code_ref: str | None = None,
        kind: str = "model",
        wall_clock: str | None = None,
        dimensions: dict[str, Any] | None = None,
        agg: str | None = None,
        strict: bool | None = None,
    ):
        """Write metrics that were COMPUTED after the fact, not measured live.

        The door for an agent backfilling a metric nobody logged at training
        time — AUROC from stored predictions, a cumulative integral of reward, a
        rescored eval. It works on a **completed** run: the series catalog is a
        row store, so a finished run is not a sealed archive.

        ``producer`` is required and is the point — a derived series carries
        ``origin="derived"`` plus provenance saying what produced it, so nobody
        ever has to wonder whether a curve came from the training loop or from a
        notebook two weeks later. The server stamps ``computed_at`` and
        ``created_by`` on top; a client cannot forge either.

        ``step`` is required, unlike :meth:`log`. Auto-increment is a footgun
        here: a backfill lands on steps that already exist, and a counter
        starting at 0 on a fresh handle would silently write the wrong axis.

        ``inputs`` is best-effort lineage — which stored series the computation
        read. Pass metric keys as strings (resolved against ``kind``) or full
        selector dicts. Use :meth:`log_derived_series` to push a whole curve in
        one request rather than one call per step.

        A derived key that collides with an existing LOGGED series is refused
        for that series alone: the ingest door skips it, reports it loudly, and
        writes the rest of the batch. Origin is fixed at a series' first write.

        ``metrics`` must be flat: unlike :meth:`log`, nested dicts are NOT
        flattened here (every value must be a number).
        """
        numeric = {k: float(v) for k, v in metrics.items()}
        if not numeric:
            return None
        points = [
            MetricPointIn(
                key=key,
                kind=kind,
                value=value,
                step_index=int(step),
                wall_clock=wall_clock,
                dimensions=dimensions,
                agg=agg,
            )
            for key, value in numeric.items()
        ]
        provenance = _derived_provenance(producer=producer, note=note, inputs=inputs, code_ref=code_ref, kind=kind)
        return _send_metric_bodies(self, _build_model_bodies(points, provenance), is_strict=strict)

    def log_derived_series(
        self,
        key: str,
        points: Any,
        *,
        producer: str,
        note: str | None = None,
        inputs: list[Any] | None = None,
        code_ref: str | None = None,
        kind: str = "model",
        dimensions: dict[str, Any] | None = None,
        agg: str | None = None,
        strict: bool | None = None,
    ):
        """Push a whole derived CURVE in one request — the usual backfill shape.

        ``points`` is either a ``{step: value}`` mapping or an iterable of
        ``(step, value)`` pairs. One batch, one request per
        ``MAX_POINTS_PER_REQUEST`` points: a 3000-step backfill through
        :meth:`log_derived` would be 3000 round trips, which is the difference
        between tooling and a demo.

        Provenance arguments mean exactly what they do on :meth:`log_derived`.
        """
        pairs = points.items() if hasattr(points, "items") else points
        rows = [
            MetricPointIn(
                key=key,
                kind=kind,
                value=float(value),
                step_index=int(step),
                dimensions=dimensions,
                agg=agg,
            )
            for step, value in iter_callers(pairs)  # what the caller's iterator raises reaches it (D32)
        ]
        if not rows:
            return None
        provenance = _derived_provenance(producer=producer, note=note, inputs=inputs, code_ref=code_ref, kind=kind)
        rows = _keep_first_steps(key, rows, provenance)
        return _send_metric_bodies(self, _build_model_bodies(rows, provenance), is_strict=strict)

    # -- expression views (read-time computed panels, research-os 0088) -----
    def views(self) -> list[dict]:
        """Every live expression view on this run."""
        return self._client.list_views(self.id)

    def create_view(self, name: str, spec: Any) -> dict:
        """Save an expression view — a formula over series this run already has,
        evaluated at read time. ``spec`` is a :class:`probe.expr.Expr`, a node
        dict, or a full ``{"expression": ...}`` mapping. See
        :meth:`Client.create_view`."""
        return self._client.create_view(self.id, name, spec)

    def view_data(self, view_id: str, **kw: Any) -> dict:
        """Evaluate a saved view; see :meth:`Client.view_data` for the envelope
        (``missing_inputs`` / ``dropped_nonfinite`` / ``truncated``)."""
        return self._client.view_data(self.id, view_id, **kw)

    def preview_view(self, spec: Any, **kw: Any) -> dict:
        """Evaluate a spec without saving it — the check to run before
        :meth:`create_view`."""
        return self._client.preview_view(self.id, spec, **kw)

    # -- metrics / coordinates (read) ---------------------------------------
    def grouped_metrics(self, key: str, **kw: Any) -> dict:
        """Server-side reduce/group over this run's points; see
        :meth:`Client.get_metrics_grouped` for the parameters and paging."""
        return self._client.get_metrics_grouped(self.id, key, **kw)

    def wide_metrics(self, **kw: Any) -> dict:
        """Step x metric table for this run; see :meth:`Client.get_metrics_wide`."""
        return self._client.get_metrics_wide(self.id, **kw)

    def export_points(self, **kw: Any):
        """Lossless raw-point generator for this run; see
        :meth:`Client.export_metric_points`."""
        return self._client.export_metric_points(self.id, **kw)

    def coordinates(self) -> list[dict]:
        """This run's coordinate catalog (0060); see
        :meth:`Client.list_run_coordinates`."""
        return self._client.list_run_coordinates(self.id)
