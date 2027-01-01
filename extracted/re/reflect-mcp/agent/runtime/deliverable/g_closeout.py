# @scry.bind impl~8204330b spec.deliverable~5af0b171#FR6
# @scry.bind impl~8204330c spec.deliverable~5af0b171#INV-2
# @scry.bind impl~8204330d spec.deliverable~5af0b171#INV-4
# @scry.bind impl~8204330e spec.deliverable~5af0b171#INV-6
# @scry.bind impl~8204330f spec.deliverable~5af0b171#DR5
"""Module G — close-out flow.

Implements:

  FR6   — On close of a scoped deliverable, in order:
            1. derive actuals (delegated to F)
            2. compute drift_*_pct (this module)
            3. demand drift_reason on |drift|>0.25 OR zero-estimate
            4. verify INV-6 (wake_time_hours <= wall_clock_hours)
            5. write closed_at + lifecycle=closed + actuals
            6. publishToCorpus (delegated to H)
          On close of an ambient bucket, perform steps 1, 4, 5, 6
          only (DR5 — ambient buckets have no estimate to drift
          against).
  INV-2 — Closed actuals are immutable (delegated to B's
          apply_transition / IMMUTABLE_ONCE_CLOSED).
  INV-4 — Large-drift OR zero-estimate scoped close MUST carry a
          non-empty extras.drift_reason. Absence blocks the close.
  INV-6 — actual_wake_time_hours <= actual_wall_clock_hours. A
          violation MUST block the close and surface as a substrate
          error (clock skew / ledger corruption).
  DR5   — Ambient buckets do not demand drift_reason; the closer
          MAY omit it. Scoped buckets demand it under FR6 step 3.

Surface:

    close_scoped(marker, *, closed_at, ledger,
                 publisher=None, drift_reason=None,
                 publish=True, persist=True) -> CloseOutcome

    close_ambient(marker, *, closed_at, ledger,
                  publisher=None, publish=True,
                  persist=True) -> CloseOutcome

Both return a ``CloseOutcome`` carrying the post-close marker, the
publish result (skipped if publish=False or publisher=None), and a
``drift_summary`` for the scoped path. Failures raise; the marker
left on disk reflects the most recent successful step.

Boundary:

- G does NOT compute actuals from the wake_cost ledger raw — that
  is F's job. G calls ``aggregate_actuals``.
- G does NOT publish to D1 directly — that is H's job. G calls
  ``publish_with_retry``.
- G does NOT classify scoped-vs-ambient (FR5) — the closer passes
  a marker whose ``extras.shape`` is already set. G dispatches.
- G does NOT mint deliverable IDs (that's the declarer / module I).
- G does NOT validate the transition table (that's B); G calls
  ``apply_transition`` which delegates.

DR6 semantics: publish failures are non-blocking. The close-out has
already persisted the closed marker by step 5; step 6's publish
failure leaves the marker closed-on-disk with no ``published_at``
sentinel. A subsequent retry (via H's sentinel-skip) re-attempts
publication without re-running steps 1–5.

Determinism:

- Drift is computed in floating point. The spec measures
  ``|drift| > 0.25`` strictly; the implementation uses ``>`` not
  ``>=`` to match.
- Drift fields are only emitted for dimensions where the matching
  estimate is non-zero. A zero estimate elides the field and
  triggers the zero-estimate path.
- ``drift_reason`` is canonical ``"zero estimate"`` when emitted
  for the zero-estimate path *unless* the caller passes a more
  specific reason and any large drift is also present, in which
  case the caller's reason wins.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional

from .a_marker import (
    DeliverableMarker,
    MarkerValidationError,
    save_marker,
    sync_lifecycle_and_status,
)
from .b_lifecycle import (
    LifecycleTransitionError,
    apply_transition,
)
from .f_actuals import (
    ActualsDict,
    Ledger,
    aggregate_actuals,
)
from .h_publisher import (
    CorpusPublisher,
    PUBLISHED_AT_KEY,
    PublishOutcome,
    publish_with_retry,
)


# ------------------------------------------------------------------
# Errors
# ------------------------------------------------------------------


class CloseOutError(MarkerValidationError):
    """A close-out flow violation distinct from INV / lifecycle errors.

    Raised when the closer's inputs are inconsistent (e.g. closing a
    superseded marker, ambient marker handed to the scoped path) and
    no narrower subclass applies.
    """


class DriftReasonRequiredError(CloseOutError):
    """INV-4 violation — large-drift or zero-estimate close without reason.

    Raised by ``close_scoped`` when FR6 step 3 demands a
    ``drift_reason`` and the closer passed ``None`` or empty.
    """


class WakeTimeExceedsWallClockError(CloseOutError):
    """INV-6 violation — wake_time_hours > wall_clock_hours.

    Surfaces as a substrate error: the per-wake ledger is corrupted
    or wall clocks have skewed across machines / timezones. The
    closer cannot fix this; the substrate must investigate.
    """


# ------------------------------------------------------------------
# Drift constants and helpers
# ------------------------------------------------------------------


# The four (actual_field, estimate_field, drift_field) triples FR6
# step 2 enumerates. Order is canonical for deterministic iteration.
DRIFT_AXES: tuple[tuple[str, str, str], ...] = (
    ("actual_cost_usd",         "estimate_cost_usd",
     "drift_cost_usd_pct"),
    ("actual_wakes",            "estimate_wakes",
     "drift_wakes_pct"),
    ("actual_wall_clock_hours", "estimate_wall_clock_hours",
     "drift_wall_clock_pct"),
    ("actual_wake_time_hours",  "estimate_wake_time_hours",
     "drift_wake_time_pct"),
)


# FR6 step 3 / INV-4 threshold. Spec is "|drift|>0.25", strict.
LARGE_DRIFT_THRESHOLD = 0.25


# Canonical drift_reason value for the zero-estimate path (FR6 step 2
# / INV-4). A caller-provided reason wins if also present.
ZERO_ESTIMATE_REASON = "zero estimate"


@dataclass(frozen=True)
class DriftSummary:
    """Computed drift fields + the meta-decision for INV-4.

    ``fields`` maps drift_<dim>_pct → float ratio. Dimensions whose
    estimate was zero are absent from ``fields`` and reported in
    ``zero_estimate_dims`` instead.

    ``large_drift_dims`` is the set of dimensions whose absolute
    ratio exceeded ``LARGE_DRIFT_THRESHOLD``.

    ``requires_reason`` is True iff INV-4 fires (either bucket).
    """

    fields: dict[str, float]
    zero_estimate_dims: tuple[str, ...]
    large_drift_dims: tuple[str, ...]

    @property
    def requires_reason(self) -> bool:
        return bool(self.zero_estimate_dims) or bool(self.large_drift_dims)


def compute_drift(
    actuals: ActualsDict,
    extras: dict[str, Any],
) -> DriftSummary:
    """Compute drift_*_pct fields from actuals + estimate_* in extras.

    Iterates ``DRIFT_AXES``:

    - Estimate present and non-zero → emit drift_<dim>_pct.
    - Estimate present and zero     → zero-estimate path; omit
                                       drift_<dim>_pct, record dim.
    - Estimate absent               → skip silently (no axis).

    The fourth case is a defensive guard; FR1 requires the four
    ``estimate_*`` fields on scoped markers, so absence means the
    marker is malformed and ``validate_marker`` should have caught
    it. ``compute_drift`` does not re-raise — it just produces a
    summary that omits the missing axis.
    """
    fields: dict[str, float] = {}
    zero_dims: list[str] = []
    large_dims: list[str] = []
    for actual_key, estimate_key, drift_key in DRIFT_AXES:
        if estimate_key not in extras:
            continue
        estimate = extras[estimate_key]
        actual = actuals.get(actual_key, 0)
        if estimate == 0:
            zero_dims.append(drift_key)
            continue
        ratio = (actual - estimate) / estimate
        fields[drift_key] = ratio
        if abs(ratio) > LARGE_DRIFT_THRESHOLD:
            large_dims.append(drift_key)
    return DriftSummary(
        fields=fields,
        zero_estimate_dims=tuple(zero_dims),
        large_drift_dims=tuple(large_dims),
    )


# ------------------------------------------------------------------
# Close outcome
# ------------------------------------------------------------------


@dataclass(frozen=True)
class CloseOutcome:
    """Result of a single ``close_scoped`` / ``close_ambient`` call.

    Fields:

    - ``marker`` is the post-close marker (lifecycle="closed").
    - ``actuals`` is the FR1 actual_* dict computed by F.
    - ``drift_summary`` is the DriftSummary for scoped closes; for
      ambient closes it is an empty summary (no axes computed).
    - ``publish_outcome`` is the PublishOutcome from H if publish
      was attempted; ``None`` otherwise (publish=False or
      publisher=None).
    """

    marker: DeliverableMarker
    actuals: ActualsDict
    drift_summary: DriftSummary
    publish_outcome: Optional[PublishOutcome]


# ------------------------------------------------------------------
# Time helper
# ------------------------------------------------------------------


def _iso_utc(dt: datetime) -> str:
    """Format a UTC datetime as ISO 8601 with trailing Z.

    Matches the published_at and opened_at formats used elsewhere on
    the marker.
    """
    if dt.tzinfo is None:
        raise CloseOutError(
            f"G: closed_at must be timezone-aware UTC; got naive {dt!r}"
        )
    if dt.utcoffset().total_seconds() != 0:  # type: ignore[union-attr]
        raise CloseOutError(
            f"G: closed_at must be UTC; got offset {dt.utcoffset()!r}"
        )
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_opened_at(marker: DeliverableMarker) -> datetime:
    """Parse extras.opened_at to a tz-aware UTC datetime.

    ``opened_at`` is written as ISO 8601 ``YYYY-MM-DDTHH:MM:SSZ`` per
    the spec's timestamp convention.
    """
    raw = marker.extras.get("opened_at")
    if not raw or not isinstance(raw, str):
        raise CloseOutError(
            f"G: marker {marker.id!r} missing extras.opened_at"
        )
    text = raw.rstrip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError as exc:
        raise CloseOutError(
            f"G: marker {marker.id!r} has unparseable opened_at "
            f"{raw!r}: {exc}"
        ) from exc
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


# ------------------------------------------------------------------
# INV-6 sentinel
# ------------------------------------------------------------------


def _check_inv6(actuals: ActualsDict, marker_id: str) -> None:
    """FR6 step 4 — actual_wake_time_hours <= actual_wall_clock_hours.

    Wall clock dominates wake time in any sane ledger because wake
    time is a subset of wall clock duration. A violation indicates
    either ledger corruption (wake durations summed across multiple
    tracks attributed to one deliverable exceeding the absolute
    elapsed time between open and close) or a clock skew bug.
    """
    wake = actuals.get("actual_wake_time_hours", 0.0)
    wall = actuals.get("actual_wall_clock_hours", 0.0)
    if wake > wall:
        raise WakeTimeExceedsWallClockError(
            f"INV-6: marker {marker_id!r} has "
            f"actual_wake_time_hours={wake!r} > "
            f"actual_wall_clock_hours={wall!r}. "
            f"Per-wake ledger corruption or clock skew suspected; "
            f"the close is blocked until the inputs are reconciled."
        )


# ------------------------------------------------------------------
# Pre-close validation
# ------------------------------------------------------------------


def _check_shape_for_close(
    marker: DeliverableMarker,
    *,
    expected_shape: str,
) -> None:
    """Defensive guard — caller routed a marker of the wrong shape.

    ``close_scoped`` rejects ambient markers; ``close_ambient``
    rejects scoped markers. The opposite-shape path exists; the
    closer should call the right entry point.
    """
    actual_shape = marker.extras.get("shape")
    if actual_shape != expected_shape:
        raise CloseOutError(
            f"G: close_{expected_shape}() called with shape="
            f"{actual_shape!r} marker {marker.id!r}; route to "
            f"close_{actual_shape}() instead."
        )


def _check_not_already_closed(marker: DeliverableMarker) -> None:
    """INV-2 pre-check — refuse to re-close a closed marker.

    ``apply_transition`` would also reject ``closed → closed`` via
    the FR3 table, but we surface the dedicated message here so the
    caller's diagnosis is unambiguous.
    """
    if marker.extras.get("lifecycle") == "closed":
        raise LifecycleTransitionError(
            f"INV-2: marker {marker.id!r} is already closed; "
            f"close-out is a one-shot transition."
        )


# ------------------------------------------------------------------
# FR6 — scoped close
# ------------------------------------------------------------------


def close_scoped(
    marker: DeliverableMarker,
    *,
    closed_at: datetime,
    ledger: Ledger,
    model: str = "claude-opus-4-7",
    publisher: Optional[CorpusPublisher] = None,
    drift_reason: Optional[str] = None,
    publish: bool = True,
    persist: bool = True,
) -> CloseOutcome:
    """Run the FR6 close-out flow for a scoped deliverable.

    Performs FR6 steps 1–6 in order. Raises on validation failures
    (INV-4, INV-6, FR3, INV-2). Publish failure (DR6) is captured in
    the returned ``publish_outcome`` and never raised.

    Arguments:

    - ``marker``       — the deliverable to close. Must be a scoped
                         marker in the ``active`` lifecycle (FR3 only
                         permits ``active → closed`` for scoped).
    - ``closed_at``    — timezone-aware UTC datetime; the close
                         moment.
    - ``ledger``       — the wake_cost ledger F reads from.
    - ``publisher``    — the CorpusPublisher H wraps. If ``None`` and
                         ``publish=True``, the publish step is
                         skipped silently (bootstrap case).
    - ``drift_reason`` — required iff INV-4 fires. May be ``None``
                         when no large drift and no zero estimate
                         exists; checked after compute_drift.
    - ``publish``      — set False to defer the publish step
                         entirely (still writes published_at on
                         subsequent retry).
    - ``persist``      — set False to keep the close fully
                         in-memory (no save_marker writes). Useful
                         for tests.
    """
    _check_shape_for_close(marker, expected_shape="scoped")
    _check_not_already_closed(marker)
    # Validate closed_at format up-front so the error message names
    # the right culprit before any aggregation runs.
    closed_at_iso = _iso_utc(closed_at)

    # Step 1 — derive actuals from the ledger.
    opened_at = _parse_opened_at(marker)
    actuals = aggregate_actuals(
        marker.id,
        opened_at,
        closed_at,
        ledger=ledger,
    )

    # Step 2 — compute drift fields.
    drift = compute_drift(actuals, marker.extras)

    # Step 3 — INV-4: large drift OR zero estimate demands reason.
    effective_reason = drift_reason
    if drift.requires_reason:
        if not effective_reason:
            if drift.zero_estimate_dims and not drift.large_drift_dims:
                # Zero-estimate-only path — canonical reason allowed.
                effective_reason = ZERO_ESTIMATE_REASON
            else:
                raise DriftReasonRequiredError(
                    f"INV-4: marker {marker.id!r} requires drift_reason "
                    f"(large_drift_dims={drift.large_drift_dims!r}, "
                    f"zero_estimate_dims={drift.zero_estimate_dims!r}). "
                    f"Closer MUST provide drift_reason."
                )

    # Step 4 — INV-6 check.
    _check_inv6(actuals, marker.id)

    # Step 5 — assemble extras_updates and transition to closed.
    # FR1 at-close requires closed=True, closed_at, model, and actuals.
    extras_updates: dict[str, Any] = {
        "closed": True,
        "closed_at": closed_at_iso,
        "model": model,
    }
    extras_updates.update(actuals)
    extras_updates.update(drift.fields)
    if effective_reason:
        extras_updates["drift_reason"] = effective_reason

    closed_marker = apply_transition(
        marker,
        to_lifecycle="closed",
        extras_updates=extras_updates,
    )
    if persist:
        save_marker(closed_marker, minted=True)

    # Step 6 — publishToCorpus via H (DR6: non-blocking).
    publish_outcome: Optional[PublishOutcome] = None
    if publish and publisher is not None:
        publish_outcome = publish_with_retry(
            closed_marker,
            publisher,
            persist=persist,
        )

    return CloseOutcome(
        marker=closed_marker,
        actuals=actuals,
        drift_summary=drift,
        publish_outcome=publish_outcome,
    )


# ------------------------------------------------------------------
# FR6 — ambient close (DR5: no drift, no drift_reason)
# ------------------------------------------------------------------


_EMPTY_DRIFT_SUMMARY = DriftSummary(
    fields={},
    zero_estimate_dims=(),
    large_drift_dims=(),
)


def close_ambient(
    marker: DeliverableMarker,
    *,
    closed_at: datetime,
    ledger: Ledger,
    model: str = "claude-opus-4-7",
    publisher: Optional[CorpusPublisher] = None,
    publish: bool = True,
    persist: bool = True,
) -> CloseOutcome:
    """Run the FR6 ambient-close path (steps 1, 4, 5, 6 only).

    Steps 2 and 3 are skipped per DR5 — ambient buckets carry no
    estimate, so there is no drift to compute and no
    ``drift_reason`` to demand. The remaining steps mirror the
    scoped path.

    Called by FR7's auto-rotation when an ISO-week boundary crosses
    and the prior bucket must be closed before a new one opens. May
    also be called by the operator to force-close a still-active
    bucket — FR3 permits ``active → closed`` for ambient.
    """
    _check_shape_for_close(marker, expected_shape="ambient")
    _check_not_already_closed(marker)
    # Validate closed_at format up-front.
    closed_at_iso = _iso_utc(closed_at)

    # Step 1 — derive actuals.
    opened_at = _parse_opened_at(marker)
    actuals = aggregate_actuals(
        marker.id,
        opened_at,
        closed_at,
        ledger=ledger,
    )

    # Step 4 — INV-6 check.
    _check_inv6(actuals, marker.id)

    # Step 5 — write closed=True + closed_at + lifecycle=closed +
    # actuals + model. FR1 at-close fields.
    extras_updates: dict[str, Any] = {
        "closed": True,
        "closed_at": closed_at_iso,
        "model": model,
    }
    extras_updates.update(actuals)

    closed_marker = apply_transition(
        marker,
        to_lifecycle="closed",
        extras_updates=extras_updates,
    )
    if persist:
        save_marker(closed_marker, minted=True)

    # Step 6 — publishToCorpus via H (DR6: non-blocking).
    publish_outcome: Optional[PublishOutcome] = None
    if publish and publisher is not None:
        publish_outcome = publish_with_retry(
            closed_marker,
            publisher,
            persist=persist,
        )

    return CloseOutcome(
        marker=closed_marker,
        actuals=actuals,
        drift_summary=_EMPTY_DRIFT_SUMMARY,
        publish_outcome=publish_outcome,
    )


__all__ = [
    "CloseOutError",
    "CloseOutcome",
    "DRIFT_AXES",
    "DriftReasonRequiredError",
    "DriftSummary",
    "LARGE_DRIFT_THRESHOLD",
    "WakeTimeExceedsWallClockError",
    "ZERO_ESTIMATE_REASON",
    "close_ambient",
    "close_scoped",
    "compute_drift",
]
