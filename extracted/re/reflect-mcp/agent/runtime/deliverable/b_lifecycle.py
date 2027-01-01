# @scry.bind impl~82043305 spec.deliverable~5af0b171#FR3
# @scry.bind impl~82043306 spec.deliverable~5af0b171#INV-2
# @scry.bind impl~82043307 spec.deliverable~5af0b171#DR7
"""Module B — deliverable lifecycle state machine.

Implements:

  FR3   — Permitted state transitions (authoritative table).
  INV-2 — Closed actuals are immutable; closed → * is forbidden.
  DR7   — status ⇔ extras.lifecycle synchronization is enforced on
          every transition through this module.

Public surface fits in this one file (decomposition constraint).

The transition table is the single source of truth in code. Module A
owns the marker schema; module B owns the legal-transition graph and
the close-immutability invariant. INV-2's immutability check lives
here because INV-2 is a transition-time invariant — once `closed` is
written, no further state change is admissible.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from agent.runtime.deliverable.a_marker import (
    DeliverableMarker,
    LIFECYCLE_STATES,
    LIFECYCLE_TO_STATUS,
    MarkerValidationError,
    SHAPES,
    sync_lifecycle_and_status,
    validate_marker,
)

# ------------------------------------------------------------------
# FR3 — Permitted state transitions
# ------------------------------------------------------------------

# (from_state, to_state, shape) — every row authoritative.
# An entry of None for from_state represents the initial-write case.
# spec.deliverable~5af0b171 rev-5 added the four blocked-on-trigger
# rows for shape=scoped (FR3 transition table). The state is
# scoped-only per INV-7; no ambient rows are added.
PERMITTED_TRANSITIONS: frozenset[tuple[Optional[str], str, str]] = frozenset(
    {
        # scoped
        (None,                  "draft",              "scoped"),
        ("draft",               "active",             "scoped"),
        ("active",              "closed",             "scoped"),
        ("draft",               "superseded",         "scoped"),
        ("active",              "superseded",         "scoped"),
        # scoped — blocked-on-trigger (rev-5).
        ("active",              "blocked-on-trigger", "scoped"),
        ("blocked-on-trigger",  "active",             "scoped"),
        ("blocked-on-trigger",  "closed",             "scoped"),
        ("blocked-on-trigger",  "superseded",         "scoped"),
        # ambient
        (None,         "active",     "ambient"),
        ("active",     "closed",     "ambient"),
        ("active",     "superseded", "ambient"),
    }
)


# Immutable fields once closed (INV-2). The list is the union of
# every extras field whose value is fixed at close.
IMMUTABLE_ONCE_CLOSED = (
    "lifecycle",
    "closed",
    "closed_at",
    "actual_cost_usd",
    "actual_wakes",
    "actual_wall_clock_hours",
    "actual_wake_time_hours",
    "actual_turns",
    "actual_tokens_input",
    "actual_tokens_output",
    "actual_tracks_woken",
    "actual_tracks_woken_set",
    "actual_external_calls",
    "drift_cost_usd_pct",
    "drift_wakes_pct",
    "drift_wall_clock_pct",
    "drift_wake_time_pct",
    "drift_reason",
)


@dataclass(frozen=True)
class Transition:
    from_state: Optional[str]  # None for initial write
    to_state: str
    shape: str


# ------------------------------------------------------------------
# FR3 transition validation
# ------------------------------------------------------------------


class LifecycleTransitionError(MarkerValidationError):
    """FR3/INV-2 violation."""


def is_permitted(
    from_state: Optional[str],
    to_state: str,
    shape: str,
) -> bool:
    """Pure check against the FR3 table — no side effects."""
    if shape not in SHAPES:
        return False
    if to_state not in LIFECYCLE_STATES:
        return False
    if from_state is not None and from_state not in LIFECYCLE_STATES:
        return False
    return (from_state, to_state, shape) in PERMITTED_TRANSITIONS


def validate_transition(
    from_state: Optional[str],
    to_state: str,
    shape: str,
) -> None:
    """Raise LifecycleTransitionError if the FR3 table forbids the move.

    `from_state=None` is the initial-write case.
    """
    if is_permitted(from_state, to_state, shape):
        return
    # INV-2 specific case: closed → anything.
    if from_state == "closed":
        raise LifecycleTransitionError(
            f"INV-2: deliverable is closed; closed→{to_state!r} is forbidden"
        )
    raise LifecycleTransitionError(
        f"FR3: transition ({from_state!r} → {to_state!r}) for shape "
        f"{shape!r} is not in the permitted table"
    )


# ------------------------------------------------------------------
# Marker transitioning helper
# ------------------------------------------------------------------


def apply_transition(
    marker: DeliverableMarker,
    *,
    to_lifecycle: str,
    extras_updates: Optional[dict[str, Any]] = None,
) -> DeliverableMarker:
    """Return a marker with the lifecycle transitioned per FR3+DR7.

    - `to_lifecycle` is the desired next lifecycle state.
    - `extras_updates` carries any other extras fields the caller is
      writing (e.g. actuals at close, supersedes pointer).

    Enforces:
      FR3   — transition is in the permitted table.
      DR7   — status mirrors extras.lifecycle on the new marker.
      INV-2 — if the existing marker is closed, no field listed in
              IMMUTABLE_ONCE_CLOSED may differ in the result.
    """
    from_state = marker.extras.get("lifecycle") or None
    shape = marker.extras.get("shape")
    if shape not in SHAPES:
        raise MarkerValidationError(
            f"FR1: marker.extras.shape={shape!r} not in {SHAPES}"
        )

    validate_transition(from_state, to_lifecycle, shape)

    # Build the new extras.
    new_extras = dict(marker.extras)
    if extras_updates:
        # INV-2: refuse to mutate a closed marker's immutable fields.
        if from_state == "closed":
            for k in IMMUTABLE_ONCE_CLOSED:
                if k in extras_updates and extras_updates[k] != marker.extras.get(k):
                    raise LifecycleTransitionError(
                        f"INV-2: closed marker field {k!r} is immutable "
                        f"(attempted change "
                        f"{marker.extras.get(k)!r} → {extras_updates[k]!r})"
                    )
        new_extras.update(extras_updates)
    new_extras["lifecycle"] = to_lifecycle
    if to_lifecycle == "closed":
        new_extras["closed"] = True

    # DR7 — derive status from the new lifecycle.
    new_status, _ = sync_lifecycle_and_status(lifecycle=to_lifecycle)

    new_marker = DeliverableMarker(
        id=marker.id,
        summary=marker.summary,
        status=new_status,
        weight=marker.weight,
        tags=marker.tags,
        rationale=marker.rationale,
        applies=marker.applies,
        seeded_questions=marker.seeded_questions,
        extras=new_extras,
        other=marker.other,
    )

    # Re-validate the resulting marker against FR1 — except at close,
    # where the caller (module G, close-out) is responsible for
    # populating actuals before invoking this. We DO validate the
    # core/extras structure here even at close because callers SHOULD
    # have populated actuals already.
    validate_marker(new_marker)
    return new_marker


def check_immutable_when_closed(
    before: DeliverableMarker,
    after: DeliverableMarker,
) -> None:
    """Reusable INV-2 sentinel for higher-level writers.

    If `before.lifecycle == "closed"`, every field in
    IMMUTABLE_ONCE_CLOSED MUST be byte-equal between before and after.
    """
    if before.extras.get("lifecycle") != "closed":
        return
    for k in IMMUTABLE_ONCE_CLOSED:
        if before.extras.get(k) != after.extras.get(k):
            raise LifecycleTransitionError(
                f"INV-2: closed marker field {k!r} changed "
                f"({before.extras.get(k)!r} → {after.extras.get(k)!r})"
            )
