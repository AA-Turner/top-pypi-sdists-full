# @scry.bind impl~e0001001 spec.deliverable~5af0b171#FR4
# @scry.bind impl~e0001002 spec.deliverable~5af0b171#INV-1
# @scry.bind impl~e0001003 spec.deliverable~5af0b171#FR7
"""Module E — wake-end attribution hook (impure).

Implements:

  FR4    — wires the three attribution mechanisms (M1, M2, [M3]).
  FR7    — wake-end ambient-bucket lookup / auto-create / rotate.
  INV-1  — one-wake-one-deliverable, enforced by function shape.

This module is the impure complement to module C (pure resolver):

   wake completes
        │
        ▼
   read M1 (active-deliverable.yaml)
   read M2 (wake report frontmatter)
        │
        ▼
   if both absent: look up / create ambient bucket via D
        │
        ▼
   call c_attribution.resolve(...)
        │
        ▼
   append a WakeRecord to the ledger, keyed on the resolved id
        │
        ▼
   return Attribution

The hook does NOT close the deliverable. Close is a separate flow
(module G), invoked deliberately by the closer (CLI / wake-end logic
on FR7-rotation-trigger / scoped-close trigger).

v0.1.0 SCOPE — M3 is OPTIONAL per FR4. The hook accepts an `m3_id`
argument and forwards it to the resolver; callers that don't want M3
pass None. The substrate's default wake-end hook does NOT chase
followup chains in v0.1.0.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional, Protocol

import yaml

from agent.runtime.deliverable.a_marker import MarkerValidationError
from agent.runtime.deliverable.c_attribution import (
    Attribution,
    AttributionError,
    resolve as resolve_attribution,
)
from agent.runtime.deliverable.f_actuals import WakeRecord


# ------------------------------------------------------------------
# Errors
# ------------------------------------------------------------------


class WakeHookError(MarkerValidationError):
    """Raised on malformed M1 / M2 inputs or unresolvable attribution."""


# ------------------------------------------------------------------
# Ledger writer protocol
# ------------------------------------------------------------------


class LedgerWriter(Protocol):
    """Append-only adapter onto the per-wake cost ledger.

    The substrate's production ledger satisfies this Protocol (and
    F's read-side Ledger Protocol) on the same object. Tests pass an
    InMemoryLedger which already implements `.add(deliverable_id,
    record)`.
    """

    def add(self, deliverable_id: str, record: WakeRecord) -> None:
        ...


# ------------------------------------------------------------------
# Ambient-bucket lookup
# ------------------------------------------------------------------


# Caller-supplied callable that, given a track name and the wake's
# end-time, returns the active ambient bucket id for that track,
# auto-creating / rotating per FR7 as a side effect.
#
# Production callers wire this to
#     functools.partial(
#         d_ambient.get_or_create_ambient,
#         mint_id=<scry_mint_with_check shim>,
#         closer=<g_closeout.close_ambient shim>,
#     )
# Tests pass a trivial stub returning a fixed id.
AmbientResolver = Callable[[str, datetime], str]


# ------------------------------------------------------------------
# File readers (M1, M2)
# ------------------------------------------------------------------


_M1_DELIVERABLE_KEY = "deliverable"


def active_deliverable_path(track_state_dir: Path) -> Path:
    """Canonical path of M1's active-deliverable.yaml for a track.

    The file is OPTIONAL — absence means the track has no scoped
    deliverable pinned for the upcoming wakes.
    """
    return track_state_dir / "active-deliverable.yaml"


def read_active_deliverable(track_state_dir: Path) -> Optional[str]:
    """Read M1's deliverable id from `<track>/state/active-deliverable.yaml`.

    Returns None if the file is absent. Raises WakeHookError on a
    malformed payload (non-mapping root, missing key, wrong types).

    Per FR4 the file's schema is:

        deliverable: deliverable.<slug>~<hash>
        set_at: <ISO 8601 UTC>

    Only `deliverable` is consumed by the hook; `set_at` is recorded
    for audit and ignored at attribution time.
    """
    path = active_deliverable_path(track_state_dir)
    if not path.exists():
        return None
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise WakeHookError(
            f"FR4 M1: {path} is not valid YAML: {exc}"
        ) from exc
    if data is None:
        return None
    if not isinstance(data, dict):
        raise WakeHookError(
            f"FR4 M1: {path} must contain a YAML mapping, "
            f"got {type(data).__name__}"
        )
    value = data.get(_M1_DELIVERABLE_KEY)
    if value is None:
        raise WakeHookError(
            f"FR4 M1: {path} is missing required key "
            f"{_M1_DELIVERABLE_KEY!r}"
        )
    if not isinstance(value, str) or not value:
        raise WakeHookError(
            f"FR4 M1: {path} key {_M1_DELIVERABLE_KEY!r} must be a "
            f"non-empty string, got {value!r}"
        )
    return value


_FRONTMATTER_DELIM = "---"


def read_m2_from_report(report_path: Path) -> Optional[str]:
    """Extract M2's deliverable id from a wake report's YAML frontmatter.

    Returns None if the file is absent, has no leading frontmatter
    block, or the block carries no `deliverable:` key. Raises
    WakeHookError on a malformed frontmatter (unterminated block,
    invalid YAML inside the delimiters, wrong types).

    The scry-marker comment block (`<!-- @scry.entry ... -->`) is NOT
    M2. M2 is a top-level `deliverable:` key inside a leading
    `---`-delimited YAML block — the conventional Jekyll / wake-report
    frontmatter shape.

    A wake report MAY use both: the scry marker for indexing, the
    frontmatter for attribution. Only the frontmatter is consulted.
    """
    if not report_path.exists():
        return None
    text = report_path.read_text(encoding="utf-8")
    lines = text.splitlines()
    # Skip leading blank lines (defensive).
    i = 0
    while i < len(lines) and lines[i].strip() == "":
        i += 1
    if i >= len(lines) or lines[i].strip() != _FRONTMATTER_DELIM:
        return None
    start = i + 1
    end = None
    j = start
    while j < len(lines):
        if lines[j].strip() == _FRONTMATTER_DELIM:
            end = j
            break
        j += 1
    if end is None:
        raise WakeHookError(
            f"FR4 M2: {report_path} has an opening '---' frontmatter "
            f"marker but no matching closing '---' delimiter"
        )
    block = "\n".join(lines[start:end])
    try:
        data = yaml.safe_load(block)
    except yaml.YAMLError as exc:
        raise WakeHookError(
            f"FR4 M2: {report_path} frontmatter is not valid YAML: "
            f"{exc}"
        ) from exc
    if data is None:
        return None
    if not isinstance(data, dict):
        raise WakeHookError(
            f"FR4 M2: {report_path} frontmatter must be a YAML "
            f"mapping, got {type(data).__name__}"
        )
    value = data.get(_M1_DELIVERABLE_KEY)
    if value is None:
        return None
    if not isinstance(value, str) or not value:
        raise WakeHookError(
            f"FR4 M2: {report_path} frontmatter key "
            f"{_M1_DELIVERABLE_KEY!r} must be a non-empty string, "
            f"got {value!r}"
        )
    return value


# ------------------------------------------------------------------
# Orchestrator
# ------------------------------------------------------------------


@dataclass(frozen=True)
class WakeAttributionOutcome:
    """The full outcome of a wake-end attribution.

    `attribution` carries the resolved deliverable id + mechanism.
    `wake_record` is the WakeRecord that was appended to the ledger
    (echoed here so callers don't have to thread it through).

    INV-1 is enforced by the singularity of `attribution` — one
    Attribution per wake-end hook call.
    """

    attribution: Attribution
    wake_record: WakeRecord


def attribute_wake(
    *,
    track: str,
    wake_record: WakeRecord,
    track_state_dir: Path,
    wake_report_path: Optional[Path] = None,
    ambient_resolver: AmbientResolver,
    ledger: LedgerWriter,
    m3_id: Optional[str] = None,
) -> WakeAttributionOutcome:
    """End-of-wake attribution hook (FR4 + FR7 + INV-1 wiring).

    Resolves the deliverable this wake attributes to and appends a
    row to the ledger keyed on that deliverable.

    Inputs:
      track             — the track that ran the wake. Used for
                          ambient-bucket lookup AND as a sanity check
                          against `wake_record.track`.
      wake_record       — the just-completed wake's ledger row.
      track_state_dir   — path to `agent/runtime/tracks/<track>/state/`.
                          M1 is read from this directory.
      wake_report_path  — optional path to the wake's report file.
                          M2 is read from its frontmatter.
      ambient_resolver  — callable resolving the track's active
                          ambient bucket (auto-create / rotate per
                          FR7). Only invoked when M1, M2, M3 are
                          all absent.
      ledger            — append-only ledger writer.
      m3_id             — OPTIONAL pre-chased M3 attribution id. The
                          default hook does not implement followup-
                          chasing; callers that want M3 supply the id.

    Returns:
      WakeAttributionOutcome with the resolved Attribution and the
      appended WakeRecord.

    Raises:
      WakeHookError on malformed M1 / M2 (delegates to the readers).
      AttributionError on INV-3 violation (M2 cites an ambient).
      Any error raised by `ambient_resolver` propagates.

    INV-1 is satisfied by the function shape: one wake calls this
    once, gets back exactly one Attribution.
    """
    if wake_record.track != track:
        raise WakeHookError(
            f"track mismatch: hook called for track {track!r} but "
            f"wake_record.track is {wake_record.track!r}"
        )

    m1 = read_active_deliverable(track_state_dir)
    m2 = (
        read_m2_from_report(wake_report_path)
        if wake_report_path is not None
        else None
    )

    # Resolve M2 / M1 / M3 first (pure call). If all three are
    # absent, the pure resolver tells us to fall back to ambient by
    # raising AttributionError with the FR4-fallback message. We
    # short-circuit instead: precompute ambient only when we know
    # we need it, so the ambient_resolver isn't fired uselessly.
    if m2 is not None or m1 is not None or m3_id is not None:
        attribution = resolve_attribution(
            m2_citation=m2,
            m1_citation=m1,
            m3_id=m3_id,
            ambient_bucket_id=None,
        )
    else:
        ambient_id = ambient_resolver(track, wake_record.ended_at)
        attribution = resolve_attribution(
            m2_citation=None,
            m1_citation=None,
            m3_id=None,
            ambient_bucket_id=ambient_id,
        )

    ledger.add(attribution.deliverable_id, wake_record)
    return WakeAttributionOutcome(
        attribution=attribution, wake_record=wake_record
    )


__all__ = [
    "AmbientResolver",
    "LedgerWriter",
    "WakeAttributionOutcome",
    "WakeHookError",
    "active_deliverable_path",
    "attribute_wake",
    "read_active_deliverable",
    "read_m2_from_report",
]
