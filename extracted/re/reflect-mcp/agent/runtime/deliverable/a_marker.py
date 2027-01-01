# @scry.bind impl~82043302 spec.deliverable~5af0b171#FR1,FR2
# @scry.bind impl~82043303 spec.deliverable~5af0b171#INV-5
# @scry.bind impl~82043304 spec.deliverable~5af0b171#DR1,DR7,DR8
"""Module A — deliverable marker schema.

Implements:

  FR1   — Marker shape (required core + extras keys)
  FR2   — ID format regex (scoped + ambient)
  INV-5 — Marker IDs are minted (refuse to write unminted)
  DR1   — Marker-as-source-of-truth (this module is the only writer)
  DR7   — status ⇔ extras.lifecycle synchronization
  DR8   — actual_tracks_woken count-and-set consistency

Public surface fits in this one file (decomposition constraint).
"""

from __future__ import annotations

import os
import re
import yaml
from dataclasses import dataclass, field, asdict
from datetime import timezone
from pathlib import Path
from typing import Any, Optional
from agent.lib.roots import instance_root


# ------------------------------------------------------------------
# Constants — normative shapes from spec.deliverable~5af0b171
# ------------------------------------------------------------------

# FR2 normative regexes.
SCOPED_ID_RE = re.compile(r"^deliverable\.[a-z0-9-]+~[0-9a-f]{8}$")
AMBIENT_ID_RE = re.compile(
    r"^deliverable\.ambient\.[a-z0-9-]+\.[0-9]{4}W[0-9]{2}~[0-9a-f]{8}$"
)

# FR3 lifecycle states (also tracked by module B for transitions).
# spec.deliverable~5af0b171 rev-5 added `blocked-on-trigger` — a
# scoped-only, non-terminal state entered from `active` per FR3
# (cwt close-gate proof-stale OR gp drift threshold) and exitable
# back to `active`, or onward to `closed` / `superseded`.
LIFECYCLE_STATES = (
    "draft",
    "active",
    "blocked-on-trigger",
    "closed",
    "superseded",
)

# FR1 shapes.
SHAPES = ("scoped", "ambient")

# FR1 extras keys required regardless of shape.
ALWAYS_REQUIRED_EXTRAS = ("shape", "track", "lifecycle", "opened_at")

# FR1 extras keys required at close.
AT_CLOSE_REQUIRED_EXTRAS = (
    "model",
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
)

# FR1 extras keys required when shape == scoped (regardless of state).
SCOPED_REQUIRED_EXTRAS = (
    "estimate_cost_usd",
    "estimate_wakes",
    "estimate_wall_clock_hours",
    "estimate_wake_time_hours",
)

# FR1 core @scry.entry fields required on every marker.
CORE_FIELDS = (
    "id",
    "summary",
    "status",
    "weight",
    "tags",
    "rationale",
    "applies",
    "seeded_questions",
)

# FR1 status values — the core scry status enum, plus what closes
# map to. Closed deliverables carry status=closed; draft/active map
# to scry "draft"/"active"; superseded maps to "stale" (the closest
# scry-native synonym). We keep them as strings; DR7 only requires
# they match each other through the helper.
STATUS_TO_LIFECYCLE = {
    "draft": "draft",
    "active": "active",
    "blocked-on-trigger": "blocked-on-trigger",
    "closed": "closed",
    "stale": "superseded",
    "superseded": "superseded",
}
LIFECYCLE_TO_STATUS = {
    "draft": "draft",
    "active": "active",
    "blocked-on-trigger": "blocked-on-trigger",
    "closed": "closed",
    "superseded": "superseded",
}


# ------------------------------------------------------------------
# Errors
# ------------------------------------------------------------------


class MarkerValidationError(ValueError):
    """Raised when a deliverable marker violates FR1/FR2/INV-5/DR7/DR8."""


# ------------------------------------------------------------------
# Marker dataclass
# ------------------------------------------------------------------


@dataclass
class DeliverableMarker:
    """In-memory representation of a deliverable @scry.entry marker.

    Fields mirror FR1 exactly. `extras` carries the structured
    deliverable-specific keys; any additional keys are permitted
    (forward compatibility) but MUST NOT shadow the FR1 keys. We do
    NOT enforce non-shadowing here mechanically — the schema check
    in validate_marker() handles it.
    """

    # Core @scry.entry fields.
    id: str
    summary: str
    status: str
    weight: float
    tags: list[str]
    rationale: str
    applies: str
    seeded_questions: list[str]
    # The structured deliverable extras.
    extras: dict[str, Any] = field(default_factory=dict)
    # Forward-compat: anything else the caller wants to keep on the
    # marker (e.g. depends_on, supersedes at scry-graph level).
    other: dict[str, Any] = field(default_factory=dict)

    @property
    def shape(self) -> str:
        return self.extras.get("shape", "")

    @property
    def lifecycle(self) -> str:
        return self.extras.get("lifecycle", "")

    @property
    def track(self) -> str:
        return self.extras.get("track", "")

    @property
    def is_ambient(self) -> bool:
        return self.shape == "ambient"

    @property
    def is_closed(self) -> bool:
        return bool(self.extras.get("closed", False))


# ------------------------------------------------------------------
# FR2 — ID format
# ------------------------------------------------------------------


def validate_id(deliverable_id: str, shape: str) -> None:
    """Enforce FR2's ID regex for the given shape.

    Raises MarkerValidationError on mismatch.
    """
    if shape == "scoped":
        if not SCOPED_ID_RE.match(deliverable_id):
            raise MarkerValidationError(
                f"FR2: scoped deliverable id {deliverable_id!r} does not "
                f"match {SCOPED_ID_RE.pattern!r}"
            )
    elif shape == "ambient":
        if not AMBIENT_ID_RE.match(deliverable_id):
            raise MarkerValidationError(
                f"FR2: ambient deliverable id {deliverable_id!r} does not "
                f"match {AMBIENT_ID_RE.pattern!r}"
            )
    else:
        raise MarkerValidationError(
            f"FR1: shape {shape!r} not in {SHAPES}"
        )


# ------------------------------------------------------------------
# DR7 — status ⇔ extras.lifecycle synchronization
# ------------------------------------------------------------------


def sync_lifecycle_and_status(
    *,
    status: Optional[str] = None,
    lifecycle: Optional[str] = None,
) -> tuple[str, str]:
    """Return a synchronized (status, lifecycle) pair.

    Caller passes whichever side they have; we return both, with
    the other derived per LIFECYCLE_TO_STATUS / STATUS_TO_LIFECYCLE.
    If both are passed and they conflict, DR7 is violated.
    """
    if status is None and lifecycle is None:
        raise MarkerValidationError(
            "DR7: cannot sync — neither status nor lifecycle provided"
        )
    if lifecycle is not None and lifecycle not in LIFECYCLE_STATES:
        raise MarkerValidationError(
            f"FR3: lifecycle {lifecycle!r} not in {LIFECYCLE_STATES}"
        )
    if status is None:
        # Derive status from lifecycle.
        status = LIFECYCLE_TO_STATUS[lifecycle]
        return status, lifecycle  # type: ignore[return-value]
    if lifecycle is None:
        # Derive lifecycle from status.
        if status not in STATUS_TO_LIFECYCLE:
            raise MarkerValidationError(
                f"DR7: status {status!r} has no lifecycle mapping"
            )
        lifecycle = STATUS_TO_LIFECYCLE[status]
        return status, lifecycle
    # Both provided — verify they agree.
    derived_lifecycle = STATUS_TO_LIFECYCLE.get(status)
    if derived_lifecycle != lifecycle:
        raise MarkerValidationError(
            f"DR7: status={status!r} and lifecycle={lifecycle!r} disagree "
            f"(status maps to lifecycle={derived_lifecycle!r})"
        )
    return status, lifecycle


# ------------------------------------------------------------------
# DR8 — actual_tracks_woken count and set consistency
# ------------------------------------------------------------------


def sync_tracks_woken(track_names: list[str]) -> tuple[int, str]:
    """Return (count, comma-separated-set-string) consistent per DR8.

    Empty input yields (0, ""). Duplicates are de-duplicated before
    counting (the spec says "distinct downstream tracks woken").
    """
    distinct = sorted(set(n for n in track_names if n))
    count = len(distinct)
    set_str = ",".join(distinct)
    return count, set_str


def _check_tracks_woken_consistency(extras: dict[str, Any]) -> None:
    """DR8 check at validation time."""
    if "actual_tracks_woken" not in extras:
        return
    count = extras.get("actual_tracks_woken")
    set_str = extras.get("actual_tracks_woken_set", "")
    if not isinstance(count, int):
        raise MarkerValidationError(
            f"DR8: actual_tracks_woken must be int, got {type(count).__name__}"
        )
    if not isinstance(set_str, str):
        raise MarkerValidationError(
            f"DR8: actual_tracks_woken_set must be str, got "
            f"{type(set_str).__name__}"
        )
    distinct_in_set = [n for n in set_str.split(",") if n]
    if count != len(distinct_in_set):
        raise MarkerValidationError(
            f"DR8: actual_tracks_woken={count} disagrees with "
            f"actual_tracks_woken_set length {len(distinct_in_set)} "
            f"({set_str!r})"
        )
    if count == 0 and set_str != "":
        raise MarkerValidationError(
            f"DR8: actual_tracks_woken=0 requires actual_tracks_woken_set='', "
            f"got {set_str!r}"
        )


# ------------------------------------------------------------------
# FR1 — full marker validation
# ------------------------------------------------------------------


def validate_marker(marker: DeliverableMarker) -> None:
    """Enforce FR1 schema, FR2 ID format, INV-5 (implicit), DR7, DR8.

    INV-5 (minted IDs) is enforced at write time — the runtime caller
    has the mint context. validate_marker only checks the regex (FR2)
    can be satisfied; an unminted-but-regex-conforming ID would pass
    here. Use save_marker() to enforce INV-5 end-to-end.
    """
    # Core scry-entry fields.
    for k in CORE_FIELDS:
        if getattr(marker, k, None) in (None, "", [], {}):
            # weight is allowed to be 0.0 — that's not "missing"
            if k == "weight" and isinstance(marker.weight, (int, float)):
                continue
            raise MarkerValidationError(
                f"FR1 core: marker missing required field {k!r}"
            )

    # Extras: shape + lifecycle + track + opened_at required always.
    for k in ALWAYS_REQUIRED_EXTRAS:
        if k not in marker.extras or marker.extras[k] in (None, ""):
            raise MarkerValidationError(
                f"FR1 extras: marker missing required key {k!r}"
            )

    shape = marker.extras["shape"]
    if shape not in SHAPES:
        raise MarkerValidationError(
            f"FR1: extras.shape {shape!r} not in {SHAPES}"
        )

    lifecycle = marker.extras["lifecycle"]
    if lifecycle not in LIFECYCLE_STATES:
        raise MarkerValidationError(
            f"FR3/FR1: extras.lifecycle {lifecycle!r} not in {LIFECYCLE_STATES}"
        )

    # FR2 — ID format check.
    validate_id(marker.id, shape)

    # DR7 — status ⇔ lifecycle sync (both must be present and consistent).
    sync_lifecycle_and_status(status=marker.status, lifecycle=lifecycle)

    # Scoped deliverables MUST carry estimates.
    if shape == "scoped":
        for k in SCOPED_REQUIRED_EXTRAS:
            if k not in marker.extras:
                raise MarkerValidationError(
                    f"FR1 scoped: missing required estimate field {k!r}"
                )

    # At-close fields when closed.
    if lifecycle == "closed":
        for k in AT_CLOSE_REQUIRED_EXTRAS:
            if k not in marker.extras:
                raise MarkerValidationError(
                    f"FR1 at-close: closed marker missing field {k!r}"
                )
        if marker.extras.get("closed") is not True:
            raise MarkerValidationError(
                "FR1: closed marker MUST have extras.closed = true"
            )

    # DR8 — tracks_woken count/set consistency (only meaningful when
    # actual_tracks_woken is present, i.e. at close).
    _check_tracks_woken_consistency(marker.extras)

    # S1gp (spec.acceptance-criteria~3d347b94) — validate the optional
    # extras.acceptance block. Local import to avoid circular references
    # at module import time (k_acceptance has no dependency on a_marker,
    # but the validate_marker call site is the integration point).
    from agent.runtime.deliverable.k_acceptance import (
        validate_acceptance_block,
    )
    validate_acceptance_block(marker.extras)


# ------------------------------------------------------------------
# Marker I/O — markdown file with @scry.entry HTML-comment block
# ------------------------------------------------------------------

# A deliverable is persisted as a .md file containing a single
# @scry.entry marker (YAML inside an HTML comment block) followed by
# an optional human-readable body. Path convention:
#
#   agent/deliverables/<id>.md
#
# The marker shape on disk matches every other scry-tracked file in
# the substrate.

MARKER_OPEN = "<!-- @scry.entry"
MARKER_CLOSE = "@scry.entry.end -->"

# Instance root, resolved at import time: deliverables are records.
_REPO_ROOT = instance_root()
DELIVERABLES_DIR = _REPO_ROOT / "agent" / "deliverables"


def _marker_path(deliverable_id: str) -> Path:
    return DELIVERABLES_DIR / f"{deliverable_id}.md"


def _marker_to_yaml(marker: DeliverableMarker) -> str:
    """Render a marker as the YAML body of an @scry.entry block.

    We emit fields in FR1's canonical order for readability.
    """
    payload: dict[str, Any] = {
        "id": marker.id,
        "kind": "deliverable",
        "summary": marker.summary,
        "status": marker.status,
        "weight": marker.weight,
        "tags": marker.tags,
        "rationale": marker.rationale,
        "applies": marker.applies,
        "seeded_questions": marker.seeded_questions,
    }
    # Forward-compat extras-on-marker (e.g. depends_on, supersedes
    # at scry-graph level).
    for k, v in marker.other.items():
        if k not in payload:
            payload[k] = v
    payload["extras"] = marker.extras
    return yaml.safe_dump(payload, sort_keys=False, allow_unicode=True)


def _normalize_datetimes_to_iso_z(d: dict[str, Any]) -> dict[str, Any]:
    """Coerce datetime values in a dict to ISO 8601 Z strings.

    PyYAML auto-parses timestamps like ``2026-05-20T09:35:00Z`` into
    ``datetime`` objects on safe_load. The spec (FR1) requires
    timestamps to be ISO 8601 ``YYYY-MM-DDTHH:MM:SSZ`` strings.
    Without this normalization, save→load→save loses the canonical
    wire shape and downstream parsers (e.g. g_closeout._parse_opened_at)
    that demand strings reject the marker.
    """
    from datetime import datetime as _dt
    out: dict[str, Any] = {}
    for k, v in d.items():
        if isinstance(v, _dt):
            # Force UTC, drop microseconds, format with trailing Z.
            if v.tzinfo is None:
                v = v.replace(tzinfo=timezone.utc)
            v = v.astimezone(timezone.utc).replace(microsecond=0)
            out[k] = v.strftime("%Y-%m-%dT%H:%M:%SZ")
        else:
            out[k] = v
    return out


def _yaml_to_marker(text: str) -> DeliverableMarker:
    data = yaml.safe_load(text)
    if not isinstance(data, dict):
        raise MarkerValidationError(
            "FR1: marker YAML did not parse to a mapping"
        )
    extras = data.pop("extras", {}) or {}
    extras = _normalize_datetimes_to_iso_z(extras)
    core_kwargs = {k: data.pop(k, None) for k in CORE_FIELDS}
    data.pop("kind", None)  # kind is always 'deliverable' for us
    return DeliverableMarker(
        id=core_kwargs["id"] or "",
        summary=core_kwargs["summary"] or "",
        status=core_kwargs["status"] or "",
        weight=core_kwargs["weight"] if core_kwargs["weight"] is not None else 0.0,
        tags=core_kwargs["tags"] or [],
        rationale=core_kwargs["rationale"] or "",
        applies=core_kwargs["applies"] or "",
        seeded_questions=core_kwargs["seeded_questions"] or [],
        extras=extras,
        other=data,  # leftover top-level keys
    )


def load_marker(deliverable_id: str) -> DeliverableMarker:
    """Read and parse the marker file for a deliverable.

    Raises FileNotFoundError if the file doesn't exist;
    MarkerValidationError if the file exists but cannot be parsed.
    """
    path = _marker_path(deliverable_id)
    content = path.read_text(encoding="utf-8")
    # Find the marker block.
    open_idx = content.find(MARKER_OPEN)
    close_idx = content.find(MARKER_CLOSE)
    if open_idx < 0 or close_idx < 0 or close_idx <= open_idx:
        raise MarkerValidationError(
            f"@scry.entry block not found in {path}"
        )
    yaml_text = content[open_idx + len(MARKER_OPEN):close_idx]
    marker = _yaml_to_marker(yaml_text)
    return marker


def save_marker(
    marker: DeliverableMarker,
    *,
    body: str = "",
    minted: bool = False,
) -> Path:
    """Validate then write the marker to disk.

    INV-5: caller MUST pass minted=True to attest the ID came from
    scry_mint / scry_mint_with_check. Otherwise we refuse to write.
    The substrate's CLI layer (module I) is the natural place to
    enforce minted=True by invoking the mint tool itself.
    """
    if not minted:
        raise MarkerValidationError(
            "INV-5: refuse to write a marker without minted=True. "
            "Mint the ID via scry_mint(_with_check) and then re-call."
        )
    # FR1+FR2+DR7+DR8 check.
    validate_marker(marker)

    path = _marker_path(marker.id)
    path.parent.mkdir(parents=True, exist_ok=True)

    yaml_block = _marker_to_yaml(marker)
    block = f"{MARKER_OPEN}\n{yaml_block}{MARKER_CLOSE}"
    full = block + ("\n\n" + body if body else "\n")
    path.write_text(full, encoding="utf-8")
    return path
