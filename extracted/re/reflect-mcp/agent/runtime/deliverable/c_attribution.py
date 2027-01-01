# @scry.bind impl~c0001001 spec.deliverable~5af0b171#FR4
# @scry.bind impl~c0001002 spec.deliverable~5af0b171#DR4
# @scry.bind impl~c0001003 spec.deliverable~5af0b171#INV-1
# @scry.bind impl~c0001004 spec.deliverable~5af0b171#INV-3
"""Module C — attribution resolver (pure).

Implements:

  FR4    — M1 / M2 / M3 attribution mechanisms.
  DR4    — One-wake-one-deliverable; M2 outranks M1.
  INV-1  — At most one deliverable per wake.
  INV-3  — Ambient buckets are not citable via M2.

This module is intentionally pure: input dicts in, decision out, no
file I/O. Module E (wake-end hook) is the impure layer that reads
`active-deliverable.yaml` and the wake report, then hands their
content to `resolve()` here.

v0.1.0 SCOPE NOTE — M3 (implicit-by-followup) is opt-in per FR4. This
implementation does NOT implement M3 by default; callers that want M3
pass an `m3_id` they have already chased through the followup chain.
M3 NEVER outranks M1 or M2 (FR4 closing line).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from agent.runtime.deliverable.a_marker import (
    AMBIENT_ID_RE,
    MarkerValidationError,
    SCOPED_ID_RE,
)


# ------------------------------------------------------------------
# Result type
# ------------------------------------------------------------------


@dataclass(frozen=True)
class Attribution:
    """The outcome of attribution resolution.

    `deliverable_id` is the id the wake's actuals attribute to.
    `mechanism` is the FR4 mechanism that produced it:
       "M2"      — wake-report citation
       "M1"      — active-deliverable.yaml
       "M3"      — implicit-by-followup (only when the caller passed
                   `m3_id` and M1/M2 were both absent)
       "ambient" — fell through to the track's current ambient bucket
    """

    deliverable_id: str
    mechanism: str  # "M1" | "M2" | "M3" | "ambient"


# ------------------------------------------------------------------
# Errors
# ------------------------------------------------------------------


class AttributionError(MarkerValidationError):
    """Raised on INV-3 violation or unresolvable attribution."""


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------


def _is_scoped_id(deliverable_id: str) -> bool:
    return bool(SCOPED_ID_RE.match(deliverable_id))


def _is_ambient_id(deliverable_id: str) -> bool:
    return bool(AMBIENT_ID_RE.match(deliverable_id))


def _is_recognized_id(deliverable_id: str) -> bool:
    return _is_scoped_id(deliverable_id) or _is_ambient_id(deliverable_id)


# ------------------------------------------------------------------
# Resolver
# ------------------------------------------------------------------


def resolve(
    *,
    m2_citation: Optional[str] = None,
    m1_citation: Optional[str] = None,
    m3_id: Optional[str] = None,
    ambient_bucket_id: Optional[str] = None,
) -> Attribution:
    """Pure FR4 attribution resolver.

    Precedence (highest wins): M2 → M1 → M3 → ambient.

    Inputs:
      m2_citation       — the wake report's `deliverable:` frontmatter
                          value, or None if absent.
      m1_citation       — the value of `deliverable:` from
                          `active-deliverable.yaml`, or None.
      m3_id             — optional implicit-by-followup id; only
                          consulted when M1 and M2 are both absent.
      ambient_bucket_id — the track's current ambient bucket id,
                          used iff M1, M2, and M3 are all absent.

    Raises:
      AttributionError on INV-3 violation (M2 cites an ambient id) or
      on missing fallback (no input resolves and no ambient supplied).
      INV-1 is satisfied by the function shape: one wake hands its
      inputs in, one Attribution comes out.
    """
    if m2_citation:
        if not _is_recognized_id(m2_citation):
            raise AttributionError(
                f"FR2: m2_citation {m2_citation!r} is not a "
                f"recognized deliverable id"
            )
        if _is_ambient_id(m2_citation):
            raise AttributionError(
                f"INV-3: M2 MUST NOT cite an ambient bucket "
                f"({m2_citation!r}). Use an ambient bucket via M1 or "
                f"the auto-attribution fallback only."
            )
        return Attribution(m2_citation, "M2")

    if m1_citation:
        if not _is_recognized_id(m1_citation):
            raise AttributionError(
                f"FR2: m1_citation {m1_citation!r} is not a "
                f"recognized deliverable id"
            )
        # M1 may cite scoped OR ambient (the ambient bucket id is a
        # valid M1 target — see FR4 fallback path).
        return Attribution(m1_citation, "M1")

    if m3_id:
        if not _is_recognized_id(m3_id):
            raise AttributionError(
                f"FR2: m3_id {m3_id!r} is not a recognized "
                f"deliverable id"
            )
        # M3 MUST NOT override M1 / M2; we only get here when both
        # are absent. FR4 says ambient ids may not flow via M2 but
        # is silent on M3 — we accept either shape via M3.
        return Attribution(m3_id, "M3")

    if ambient_bucket_id:
        if not _is_recognized_id(ambient_bucket_id):
            raise AttributionError(
                f"FR2: ambient_bucket_id {ambient_bucket_id!r} is not "
                f"a recognized deliverable id"
            )
        return Attribution(ambient_bucket_id, "ambient")

    raise AttributionError(
        "FR4: no attribution available — M1, M2, M3 all absent and "
        "no ambient_bucket_id was supplied. The wake-end hook MUST "
        "auto-create an ambient bucket and re-call."
    )
