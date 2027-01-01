# @scry.bind impl~82043301 spec.deliverable~5af0b171
"""Runtime implementation of the deliverable primitive.

Implements spec.deliverable~5af0b171 per architect's decomposition
design.deliverable-impl-decomposition~d784e630. Module layout:

  a_marker      — FR1, FR2, INV-5, DR1, DR7, DR8 (marker schema)
  b_lifecycle   — FR3, INV-2, DR7              (state machine)
  c_attribution — FR4, DR4, INV-1, INV-3       (M1/M2/M3 resolver)
  d_ambient     — FR7, DR2                     (ambient bucket mgr)
  e_wake_hook   — FR4, INV-1 wiring            (wake-end hook)
  f_actuals     — FR1 actual_*, FR6 step 1, DR9 (aggregator)
  g_closeout    — FR6, INV-2/4/6, DR5/6        (close-out flow)
  h_publisher   — FR6 step 6, DR6              (corpus publisher)
  i_cli         — FR3 triggers                 (CLI surface)
  j_conformance — All 14 CTs                   (conformance suite)
"""

from agent.runtime.deliverable.a_marker import (
    DeliverableMarker,
    SCOPED_ID_RE,
    AMBIENT_ID_RE,
    LIFECYCLE_STATES,
    SHAPES,
    validate_marker,
    validate_id,
    sync_lifecycle_and_status,
    sync_tracks_woken,
    load_marker,
    save_marker,
    MarkerValidationError,
)
from agent.runtime.deliverable.b_lifecycle import (
    LifecycleTransitionError,
    PERMITTED_TRANSITIONS,
    IMMUTABLE_ONCE_CLOSED,
    apply_transition,
    check_immutable_when_closed,
    is_permitted,
    validate_transition,
)
from agent.runtime.deliverable.c_attribution import (
    Attribution,
    AttributionError,
    resolve as resolve_attribution,
)
from agent.runtime.deliverable.d_ambient import (
    AmbientBucketError,
    AmbientCloser,
    IdMinter,
    create_ambient,
    find_active_ambient,
    get_or_create_ambient,
    iso_week_label,
    iso_week_start,
)
from agent.runtime.deliverable.f_actuals import (
    ActualsDict,
    InMemoryLedger,
    Ledger,
    WakeRecord,
    aggregate_actuals,
    incremental_apply,
)
from agent.runtime.deliverable.h_publisher import (
    CorpusPublisher,
    InMemoryCorpusPublisher,
    NoopCorpusPublisher,
    PUBLISHED_AT_KEY,
    PublishError,
    PublishOutcome,
    publish_with_retry,
)
from agent.runtime.deliverable.g_closeout import (
    CloseOutError,
    CloseOutcome,
    DRIFT_AXES,
    DriftReasonRequiredError,
    DriftSummary,
    LARGE_DRIFT_THRESHOLD,
    WakeTimeExceedsWallClockError,
    ZERO_ESTIMATE_REASON,
    close_ambient,
    close_scoped,
    compute_drift,
)
from agent.runtime.deliverable.e_wake_hook import (
    AmbientResolver,
    LedgerWriter,
    WakeAttributionOutcome,
    WakeHookError,
    active_deliverable_path,
    attribute_wake,
    read_active_deliverable,
    read_m2_from_report,
)
from agent.runtime.deliverable.i_cli import (
    CLIError,
    DeliverableSummary,
    IdMinter,
    cite_in_report,
    clear_m1,
    close_scoped_cli,
    list_deliverables,
    open_scoped,
    set_m1,
)

__all__ = [
    # A
    "DeliverableMarker",
    "SCOPED_ID_RE",
    "AMBIENT_ID_RE",
    "LIFECYCLE_STATES",
    "SHAPES",
    "validate_marker",
    "validate_id",
    "sync_lifecycle_and_status",
    "sync_tracks_woken",
    "load_marker",
    "save_marker",
    "MarkerValidationError",
    # B
    "LifecycleTransitionError",
    "PERMITTED_TRANSITIONS",
    "IMMUTABLE_ONCE_CLOSED",
    "apply_transition",
    "check_immutable_when_closed",
    "is_permitted",
    "validate_transition",
    # C
    "Attribution",
    "AttributionError",
    "resolve_attribution",
    # D
    "AmbientBucketError",
    "AmbientCloser",
    "IdMinter",
    "create_ambient",
    "find_active_ambient",
    "get_or_create_ambient",
    "iso_week_label",
    "iso_week_start",
    # F
    "ActualsDict",
    "InMemoryLedger",
    "Ledger",
    "WakeRecord",
    "aggregate_actuals",
    "incremental_apply",
    # H
    "CorpusPublisher",
    "InMemoryCorpusPublisher",
    "NoopCorpusPublisher",
    "PUBLISHED_AT_KEY",
    "PublishError",
    "PublishOutcome",
    "publish_with_retry",
    # G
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
    # E
    "AmbientResolver",
    "LedgerWriter",
    "WakeAttributionOutcome",
    "WakeHookError",
    "active_deliverable_path",
    "attribute_wake",
    "read_active_deliverable",
    "read_m2_from_report",
    # I
    "CLIError",
    "DeliverableSummary",
    "IdMinter",
    "cite_in_report",
    "clear_m1",
    "close_scoped_cli",
    "list_deliverables",
    "open_scoped",
    "set_m1",
]
