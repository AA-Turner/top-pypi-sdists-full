# @scry.entry
# id: code.dormant-fragments~d0800cc4
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "scope:runtime"
#   - "runtime"
#   - "topic:dormant-wake-detection"
#   - "dormant-wake-detection"
#   - "topic:bookkeeping"
#   - "bookkeeping"
#   - "topic:goal-pursuit"
#   - "goal-pursuit"
#   - "topic:output-progress"
#   - "output-progress"
#   - "kind:code"
# summary: >
#   Single-source-of-truth surface for the bookkeeping-path exclusion
#   list. Both the dormant-wake detector (agent/runtime/wake.py) and
#   the S1gp output-progress derivation (agent/runtime/deliverable/
#   k_acceptance.py) import the same BOOKKEEPING_FRAGMENTS tuple and
#   is_bookkeeping_path() predicate so the two definitions cannot
#   drift out of sync. Per spec.acceptance-criteria~3d347b94 DR3 +
#   FR4 final paragraph: goal-pursuit code MUST NOT hard-code the
#   exclusion list — it MUST consume whatever surface the dormant
#   detector exposes. This module is that surface.
#   Also: dormant fragments module, bookkeeping path exclusion,
#   non-bookkeeping artifact, output-progress derivation surface,
#   BOOKKEEPING_FRAGMENTS public name, is_bookkeeping_path predicate,
#   single source of truth bookkeeping, dormant-wake detector, S1gp
#   FR4 DR3, goal-pursuit anti-loop discipline, design.dormant-wake-
#   detection~cd9f495c.
# rationale: >
#   spec.acceptance-criteria FR4 DR3 forbids goal-pursuit code from
#   carrying its own copy of the bookkeeping exclusion list because
#   two parallel definitions inevitably drift. Extracting the list
#   from the dormant detector into a shared lib module is the
#   simplest enforcement: there is exactly one definition; both
#   readers import from here.
# applies: importing the bookkeeping-fragments tuple, classifying a path as bookkeeping vs not, deriving output-progress for a deliverable, adding a new bookkeeping artifact class, updating the dormant detector exclusion list
# seeded_questions:
#   - "Where is BOOKKEEPING_FRAGMENTS defined?"
#   - "How does goal-pursuit consume the dormant detector's exclusion list?"
#   - "What counts as a bookkeeping path?"
#   - "is_bookkeeping_path predicate"
#   - "S1gp FR4 DR3 single-source-of-truth bookkeeping"
#   - "dormant wake detection exclusion list public surface"
# @scry.entry.end

"""
Bookkeeping-path exclusion surface — the single source of truth.

Two callers consume this module:

  - agent/runtime/wake.py — the dormant-wake detector (Layer 2 noop-
    loop fix; see design.dormant-wake-detection~cd9f495c). A wake
    whose only file writes land on bookkeeping paths is dormant.

  - agent/runtime/deliverable/k_acceptance.py — the S1gp output-
    progress derivation (spec.acceptance-criteria~3d347b94 FR4). A
    deliverable has output-progress between probes IFF at least one
    attributed wake produced a non-bookkeeping artifact.

Keeping the two readers on the same exclusion list is enforced by
spec.acceptance-criteria FR4 DR3 — the goal-pursuit code MUST NOT
carry its own copy. This module is how that rule is mechanically
realized.

Additions to BOOKKEEPING_FRAGMENTS are narrow substrings that match
only true bookkeeping paths. A substring broad enough to mask
genuine output is a bug — it would make both the dormant detector
miss real wakes and the goal-pursuit FR4 derivation miss real
progress.
"""

from __future__ import annotations


# Paths considered runtime-bookkeeping; writes to these do NOT count
# as "external effect" for dormancy classification and do NOT count
# as output-progress for goal-pursuit FR4. Keep this list stable —
# additions should be narrower (substrings that match only
# bookkeeping paths), never so broad they mask genuine output.
BOOKKEEPING_FRAGMENTS: tuple[str, ...] = (
    "/agent/reports/",                       # central wake reports + non-wake substrate
    "/agent/runtime/tracks/",               # per-track reports (track-local-reports migration)
    "/agent/drivers/@local/scry/runtime/",   # heartbeat.log, legacy scry runtime
    "/.scry/runtime/",                       # heartbeat.log, new scry runtime (.scry/ layout)
    "/agent/runtime/",                       # wake state, wakes/, events.jsonl (also covers tracks/)
    "heartbeat.log",                         # belt-and-suspenders
    "events.jsonl",                          # event stream
    "dormant-count.txt",                     # the dormant detector state file
)


def is_bookkeeping_path(abs_path: str) -> bool:
    """Return True iff ``abs_path`` matches any BOOKKEEPING_FRAGMENTS substring.

    Pure predicate. Both the dormant detector and the S1gp FR4
    progress-since-last-probe derivation consult this function.
    """
    return any(frag in abs_path for frag in BOOKKEEPING_FRAGMENTS)
