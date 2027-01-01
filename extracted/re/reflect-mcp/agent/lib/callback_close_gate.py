# <!-- @scry.entry
# id: code.callback-close-gate-validator~dc84870a
# kind: code
# status: active
# weight: 0.9
# tags:
#   - "topic:callbacks-with-teeth"
#   - "callbacks-with-teeth"
#   - "topic:close-gate"
#   - "close-gate"
#   - "topic:loop-guard"
#   - "loop-guard"
#   - "topic:strike-counter"
#   - "strike-counter"
#   - "topic:output-progress"
#   - "output-progress"
#   - "topic:originator-escalation"
#   - "originator-escalation"
#   - "topic:blocked-on-trigger"
#   - "blocked-on-trigger"
#   - "scope:substrate"
#   - "substrate"
#   - "scope:runtime"
#   - "runtime"
#   - "S3cwt"
#   - "INV-NO-SELF-CERT"
#   - "INV-PROBE-SATISFIED"
#   - "INV-CWT-LOOP-GUARD"
#   - "INV-ONE-ESCALATION-PER-DRIFT"
# summary: >
#   S3cwt callback-close-gate validator — pure data layer for the
#   callbacks-with-teeth enforcement layer. Exposes evaluate_close_gate
#   (FR1 + INV-NO-SELF-CERT + INV-PROBE-SATISFIED + FR8 composite-reject),
#   aggregate_evidence (FR2 + DR2 + DR-FR2-RECENCY most-recent-claim
#   chain walking with cross-recipient invariant and dangling-reference
#   exclusion), the strike-counter state machine (FR3, compute_strike_update),
#   the loop-guard drift decision (FR4, should_drift, build_drift_state),
#   output-progress measurement (DR3 priority list: artifact-diff /
#   commit-count / progress-log / none), and the originator escalation
#   message body builder (FR6, build_escalation_message). Pure data —
#   no scry, no I/O, no probe execution, no deliverable marker mutation.
#   Also: close gate S3cwt, gate decision allow refuse, evidence aggregation
#   in_reply_to chain, most-recent claim, strike counter increment reset,
#   loop guard N=3, blocked-on-trigger drift, originator escalation FR6,
#   exactly one escalation per drift, output-progress artifact-diff
#   commit-count progress-log, composite probe_kind rejected v0.1.0,
#   FR1 FR2 FR3 FR4 FR5 FR6 FR7 FR8 INV-NO-SELF-CERT INV-PROBE-SATISFIED
#   INV-CWT-LOOP-GUARD INV-ONE-ESCALATION-PER-DRIFT,
#   agent/lib/callback_close_gate.
# rationale: >
#   S3cwt is the enforcement layer that binds S1cwt's data shape and
#   S2cwt's runner output to the deliverable lifecycle. Without a single
#   canonical close-gate, every consumer (deliverable lifecycle writer,
#   dispatch-precheck, auditors) would re-implement the gate semantics
#   and the loop-guard state machine, and the moment one drifted the
#   Q3 total ban on self-certification would silently leak. Centralising
#   here lets the deliverable lifecycle, the dispatcher, and the
#   originator-escalation emitter share one verdict path.
# applies: gating a deliverable status open to closed transition, aggregating evidence across an in_reply_to callback chain, computing strike counter updates after probe verdicts, deciding when to drift a deliverable to blocked-on-trigger, building the originator escalation message body, measuring output-progress between probe runs, rejecting composite probe_kind in v0.1.0, integrating S1cwt + S2cwt with spec.deliverable
# seeded_questions:
#   - "How do I evaluate the close-gate for a deliverable?"
#   - "S3cwt close gate evaluate INV-NO-SELF-CERT INV-PROBE-SATISFIED"
#   - "How is evidence aggregated across an in_reply_to chain?"
#   - "FR2 DR2 DR-FR2-RECENCY most-recent claim aggregation"
#   - "How does the strike counter update?"
#   - "FR3 strike counter increment reset output-progress pass unclear"
#   - "When does a deliverable drift to blocked-on-trigger?"
#   - "FR4 loop guard N=3 strikes drift blocked-on-trigger"
#   - "How is output-progress measured between probe runs?"
#   - "DR3 artifact-diff commit-count progress-log priority"
#   - "What does the originator escalation message look like?"
#   - "FR6 escalation message body deliverable_id last verdicts re-open"
#   - "Why is composite probe_kind refused in v0.1.0?"
#   - "FR8 composite v0.1.0 floor v2 reserved"
#   - "Where is agent/lib/callback_close_gate used?"
#   - "callback_close_gate.py importing evaluate_close_gate"
# implements:
#   - spec.callback-close-gate~aef93f6d
# depends_on:
#   - spec.callback-proof-contract~c2a22945
#   - spec.verifier-dispatch~c26771f1
# @scry.entry.end -->
"""S3cwt callback-close-gate: pure data layer.

Implements [spec.callback-close-gate~aef93f6d](/agent/specs/spec.callback-close-gate~aef93f6d.md)
end-to-end at the data layer. This module is pure: no I/O, no scry
calls, no probe execution, no deliverable marker mutation.

Out of scope for this module:
  - Running probes — owned by S2cwt
    ([agent/lib/verifier_dispatch.py](/agent/lib/verifier_dispatch.py)).
  - Persisting strike state on the deliverable marker — caller writes
    `extras.cwt_strikes` / `extras.cwt_drift_*` based on the
    `StrikeUpdate` / `DriftState` returned here.
  - Resolving deliverable IDs against scry.
  - Emitting the escalation message file — caller writes the file
    using the body string returned here.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Iterable

from agent.lib.proof_block import (
    PROBE_KIND_RESERVED,
    PROBE_KIND_VALUES,
    ValidationError,
    evidence_satisfies_no_self_cert,
    is_legacy_callback,
    parse_observer,
    validate_proof_block,
)

# --------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------

#: Default strike threshold per DR4 — three consecutive unmet probes
#: with zero output-progress between them triggers drift.
DEFAULT_STRIKE_THRESHOLD: int = 3

#: Probe verdicts the strike counter recognizes per FR3.
VERDICT_PASS: tuple[str, ...] = ("pass", "met")
VERDICT_FAIL: tuple[str, ...] = ("fails", "unmet", "fail")
VERDICT_UNCLEAR: tuple[str, ...] = ("unclear",)

#: Output-progress measure tags per DR3.
PROGRESS_MEASURE_ARTIFACT: str = "artifact-diff"
PROGRESS_MEASURE_COMMITS: str = "commit-count"
PROGRESS_MEASURE_LOG: str = "progress-log"
PROGRESS_MEASURE_NONE: str = "none"

#: Lifecycle / status values used in the drift transition per FR4 +
#: spec.deliverable DR7.
LIFECYCLE_ACTIVE: str = "active"
LIFECYCLE_BLOCKED: str = "blocked-on-trigger"


# --------------------------------------------------------------------------
# Gate result
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class GateResult:
    """Result of an `evaluate_close_gate` call.

    `verdict` is one of ``"allow"`` or ``"refuse"``. When ``"refuse"``,
    `code` is a stable error key (e.g.
    ``"gate.refused-self-cert"``) and `message` is a human-readable
    explanation. `details` carries structured context the caller MAY
    log (e.g. ``{"observers": [...]}``).
    """

    verdict: str
    code: str
    message: str
    details: dict[str, Any] = field(default_factory=dict)

    @property
    def allowed(self) -> bool:  # convenience
        return self.verdict == "allow"

    @property
    def refused(self) -> bool:  # convenience
        return self.verdict == "refuse"


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------


def _is_mapping(v: Any) -> bool:
    return isinstance(v, dict)


def _is_str(v: Any) -> bool:
    return isinstance(v, str)


def _is_list(v: Any) -> bool:
    return isinstance(v, list)


def _is_int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _allow(message: str = "close permitted", **details: Any) -> GateResult:
    return GateResult(
        verdict="allow",
        code="gate.allow",
        message=message,
        details=dict(details),
    )


def _refuse(code: str, message: str, **details: Any) -> GateResult:
    return GateResult(
        verdict="refuse",
        code=code,
        message=message,
        details=dict(details),
    )


# --------------------------------------------------------------------------
# Evidence aggregation (FR2 + DR2 + DR-FR2-RECENCY)
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class AggregatedEvidence:
    """Result of an `aggregate_evidence` call.

    `claim_id` is the id of the most-recent claim callback the chain
    was rooted at (per DR-FR2-RECENCY). `chain_ids` lists every
    callback id whose evidence was included. `atoms` is the flat
    aggregated atom list (in callback-discovery order). `excluded`
    records callback ids the function rejected and why (dangling,
    cross-recipient, deliverable mismatch, malformed).
    """

    claim_id: str | None
    chain_ids: list[str]
    atoms: list[dict[str, Any]]
    excluded: list[dict[str, str]] = field(default_factory=list)


def _proof_deliverable_id(callback: Any) -> str | None:
    if not _is_mapping(callback):
        return None
    proof = callback.get("proof")
    if not _is_mapping(proof):
        return None
    val = proof.get("deliverable_id")
    return val if _is_str(val) else None


def _callback_id(callback: Any) -> str | None:
    if not _is_mapping(callback):
        return None
    val = callback.get("id")
    return val if _is_str(val) else None


def _callback_at(callback: Any) -> str | None:
    if not _is_mapping(callback):
        return None
    val = callback.get("at")
    return val if _is_str(val) else None


def _callback_to(callback: Any) -> str | None:
    if not _is_mapping(callback):
        return None
    val = callback.get("to")
    return val if _is_str(val) else None


def _callback_from(callback: Any) -> str | None:
    if not _is_mapping(callback):
        return None
    val = callback.get("from")
    return val if _is_str(val) else None


def _callback_in_reply_to(callback: Any) -> str | None:
    if not _is_mapping(callback):
        return None
    val = callback.get("in_reply_to")
    return val if _is_str(val) else None


def _evidence_atoms(callback: Any) -> list[dict[str, Any]]:
    if not _is_mapping(callback):
        return []
    proof = callback.get("proof")
    if not _is_mapping(proof):
        return []
    evidence = proof.get("evidence")
    if not _is_list(evidence):
        return []
    return [atom for atom in evidence if _is_mapping(atom)]


def _select_most_recent_claim(
    deliverable_id: str,
    callbacks: Iterable[dict[str, Any]],
    working_track_ids: Iterable[str] | None = None,
) -> dict[str, Any] | None:
    """Per DR-FR2-RECENCY: locate the most-recent claim callback for
    the target deliverable.

    A claim callback is one whose `proof.deliverable_id` matches the
    target, whose `kind == "callback"`, and whose `from` is in
    `working_track_ids` (if provided; otherwise any non-empty
    `from` qualifies — the verifier registry is consulted by the
    caller, not here).

    Tie-break: lexicographic max of `at` (ISO 8601 sorts as-is). When
    `at` is missing, the callback is excluded.
    """
    working_set: set[str] | None = (
        set(working_track_ids) if working_track_ids is not None else None
    )
    best: dict[str, Any] | None = None
    best_at: str = ""
    for cb in callbacks:
        if _proof_deliverable_id(cb) != deliverable_id:
            continue
        cb_kind = cb.get("kind") if _is_mapping(cb) else None
        if cb_kind != "callback":
            continue
        from_track = _callback_from(cb)
        if working_set is not None and from_track not in working_set:
            continue
        if from_track is None or from_track == "":
            continue
        at = _callback_at(cb)
        if at is None:
            continue
        if best is None or at > best_at:
            best = cb
            best_at = at
    return best


def _build_id_index(
    callbacks: Iterable[dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    """Build a mapping from callback id → callback. Callbacks without
    an id (or with a non-string id) are skipped."""
    index: dict[str, dict[str, Any]] = {}
    for cb in callbacks:
        cb_id = _callback_id(cb)
        if cb_id is None:
            continue
        index[cb_id] = cb
    return index


def aggregate_evidence(
    deliverable_id: str,
    callbacks: Iterable[dict[str, Any]],
    *,
    working_track_ids: Iterable[str] | None = None,
) -> AggregatedEvidence:
    """Aggregate evidence atoms across the most-recent claim chain.

    Per [FR2](/agent/specs/spec.callback-close-gate~aef93f6d.md#fr2) +
    [DR2](/agent/specs/spec.callback-close-gate~aef93f6d.md#dr2) +
    [DR-FR2-RECENCY](/agent/specs/spec.callback-close-gate~aef93f6d.md#dr-fr2-recency).

    `callbacks` is the union of the recipient's main `inbox/` AND
    `inbox/.consumed/` per spec.inbox-protocol §3.6.3. Caller is
    responsible for assembling that union — this function does no I/O.

    Returns:
      AggregatedEvidence: the chain-rooted aggregation. When no claim
      callback is found, `claim_id` is None and `atoms` is empty.
    """
    callback_list = [cb for cb in callbacks if _is_mapping(cb)]
    claim = _select_most_recent_claim(
        deliverable_id, callback_list, working_track_ids=working_track_ids
    )
    if claim is None:
        return AggregatedEvidence(claim_id=None, chain_ids=[], atoms=[])

    claim_id = _callback_id(claim)
    claim_to = _callback_to(claim)

    id_index = _build_id_index(callback_list)
    chain_ids: list[str] = []
    excluded: list[dict[str, str]] = []
    aggregated_atoms: list[dict[str, Any]] = []

    # Include the claim's own atoms first.
    if claim_id is not None:
        chain_ids.append(claim_id)
        aggregated_atoms.extend(_evidence_atoms(claim))

    # Build adjacency: callback id → list of siblings whose in_reply_to == id.
    children: dict[str, list[dict[str, Any]]] = {}
    for cb in callback_list:
        parent = _callback_in_reply_to(cb)
        if parent is None:
            continue
        children.setdefault(parent, []).append(cb)

    # BFS over reply chain rooted at claim_id.
    if claim_id is not None:
        frontier: list[str] = [claim_id]
        seen: set[str] = {claim_id}
        while frontier:
            next_frontier: list[str] = []
            for parent_id in frontier:
                for child in children.get(parent_id, []):
                    child_id = _callback_id(child)
                    if child_id is None:
                        excluded.append(
                            {
                                "callback_id": "<missing>",
                                "reason": "callback.no-id",
                            }
                        )
                        continue
                    if child_id in seen:
                        continue
                    # Cross-recipient invariant (§3.6.2): `to` must match
                    # the claim callback's `to`. Mismatch → exclude.
                    child_to = _callback_to(child)
                    if claim_to is not None and child_to != claim_to:
                        excluded.append(
                            {
                                "callback_id": child_id,
                                "reason": "chain.cross-recipient",
                            }
                        )
                        continue
                    # Deliverable boundary: child must reference the same
                    # deliverable_id. (FR2 last sentence.)
                    child_deliverable = _proof_deliverable_id(child)
                    if child_deliverable != deliverable_id:
                        excluded.append(
                            {
                                "callback_id": child_id,
                                "reason": "chain.deliverable-mismatch",
                            }
                        )
                        continue
                    seen.add(child_id)
                    chain_ids.append(child_id)
                    aggregated_atoms.extend(_evidence_atoms(child))
                    next_frontier.append(child_id)
            frontier = next_frontier

    # Record dangling references — every callback whose in_reply_to
    # points to an id not in id_index. (Informational; the chain walk
    # already excluded them by virtue of not finding the parent.)
    for cb in callback_list:
        parent = _callback_in_reply_to(cb)
        cb_id = _callback_id(cb)
        if parent is None or cb_id is None:
            continue
        if parent not in id_index:
            excluded.append(
                {
                    "callback_id": cb_id,
                    "reason": "chain.dangling-in-reply-to",
                }
            )

    return AggregatedEvidence(
        claim_id=claim_id,
        chain_ids=chain_ids,
        atoms=aggregated_atoms,
        excluded=excluded,
    )


# --------------------------------------------------------------------------
# Probe satisfaction (INV-PROBE-SATISFIED)
# --------------------------------------------------------------------------


def _atom_observer_kind(atom: Any) -> str | None:
    if not _is_mapping(atom):
        return None
    parsed = parse_observer(atom.get("observer"))
    return parsed.kind if parsed is not None else None


def _atom_pass_signal(atom: Any) -> bool | None:
    """Return True/False for a pass/fail signal derivable from the
    atom, or None if the atom does not carry a verdict-style signal.

    Recognized signals per spec FR3 evidence kinds:
      - command_output.exit_code: 0 → pass, else → fail
      - live_url_substring.matched: True → pass, False → fail
      - artifact_reference: presence-only → pass (no verdict semantics);
        treated as supporting evidence but not a verdict by itself.
      - judge_verdict.verdict: "pass" → pass, "fail" → fail,
        "unclear" → None
    """
    if not _is_mapping(atom):
        return None
    kind = atom.get("kind")
    if kind == "command_output":
        exit_code = atom.get("exit_code")
        if _is_int(exit_code):
            return exit_code == 0
        return None
    if kind == "live_url_substring":
        matched = atom.get("matched")
        if isinstance(matched, bool):
            return matched
        return None
    if kind == "judge_verdict":
        verdict = atom.get("verdict")
        if verdict in ("pass", "met"):
            return True
        if verdict in ("fail", "unmet"):
            return False
        return None
    # artifact_reference has no inherent verdict — supporting only.
    return None


def probe_is_satisfied(evidence: Iterable[Any]) -> bool:
    """Return True iff at least one non-working-wake atom carries a
    pass signal AND no non-working-wake atom carries a fail signal.

    This is the v0.1.0 default rule when no `acceptance.probe` schema
    is consulted (per spec "open questions" — until goal-pursuit S1's
    acceptance.probe lands, the gate uses this default).
    """
    has_pass = False
    has_fail = False
    for atom in evidence:
        observer_kind = _atom_observer_kind(atom)
        if observer_kind is None or observer_kind == "working-wake":
            continue
        signal = _atom_pass_signal(atom)
        if signal is True:
            has_pass = True
        elif signal is False:
            has_fail = True
    return has_pass and not has_fail


# --------------------------------------------------------------------------
# Close gate (FR1 + INV-NO-SELF-CERT + INV-PROBE-SATISFIED + FR8 + FR7)
# --------------------------------------------------------------------------


def evaluate_close_gate(
    claim_callback: Any,
    *,
    aggregated_evidence: Iterable[Any] | None = None,
    legacy_warning_observer: str = "substrate",
) -> GateResult:
    """Evaluate the close-gate for a single claim callback.

    Per FR1, FR7, FR8, INV-NO-SELF-CERT, INV-PROBE-SATISFIED.

    Args:
      claim_callback: The full callback frontmatter mapping (with the
        `proof:` block under it, or a legacy callback without one).
      aggregated_evidence: The evidence atoms aggregated by
        :func:`aggregate_evidence`. Defaults to the claim's own
        atoms — caller SHOULD pass the aggregated list when sibling
        callbacks exist.
      legacy_warning_observer: Observer label used when a legacy
        callback is refused with a structured warning.

    Returns:
      GateResult: ``"allow"`` only when both INV-NO-SELF-CERT and
      INV-PROBE-SATISFIED pass and the probe_kind is in the v0.1.0
      enum (composite is refused per FR8). Otherwise ``"refuse"``
      with a stable error code.
    """
    # FR7: legacy callback (no proof block).
    if is_legacy_callback(claim_callback):
        return _refuse(
            "gate.legacy-callback",
            "legacy callback has no proof block; close refused "
            "(treated as empty evidence list under INV-NO-SELF-CERT)",
            legacy=True,
            observer=legacy_warning_observer,
        )

    # The callback must carry a proof block at this point.
    proof = (
        claim_callback.get("proof")
        if _is_mapping(claim_callback)
        else None
    )

    # FR8: composite probe_kind refused in v0.1.0.
    if _is_mapping(proof):
        probe_kind = proof.get("probe_kind")
        if _is_str(probe_kind) and probe_kind in PROBE_KIND_RESERVED:
            return _refuse(
                "gate.composite-probe-kind-reserved",
                f"probe_kind {probe_kind!r} is reserved for v2; "
                "v0.1.0 close-gate MUST refuse "
                "(see S1cwt DR3 and INV-PROBE-KIND-ENUM)",
                probe_kind=probe_kind,
            )
        if _is_str(probe_kind) and probe_kind not in PROBE_KIND_VALUES:
            return _refuse(
                "gate.probe-kind-not-in-enum",
                f"probe_kind {probe_kind!r} is not in the closed enum",
                probe_kind=probe_kind,
            )

    # Use the caller-supplied aggregated evidence, falling back to the
    # claim's own atoms when none is supplied.
    if aggregated_evidence is None:
        atoms = _evidence_atoms(claim_callback)
    else:
        atoms = [a for a in aggregated_evidence]

    # INV-NO-SELF-CERT (FR1 step 1).
    if not evidence_satisfies_no_self_cert(atoms):
        observers = [
            _atom_observer_kind(a) or "<unparseable>" for a in atoms
        ]
        return _refuse(
            "gate.refused-self-cert",
            "aggregated evidence list is empty or contains only "
            "observer: working-wake atoms; INV-NO-SELF-CERT refuses close",
            observers=observers,
            atom_count=len(atoms),
        )

    # INV-PROBE-SATISFIED (FR1 step 2). Default rule when no
    # acceptance.probe field is available.
    if not probe_is_satisfied(atoms):
        return _refuse(
            "gate.probe-not-satisfied",
            "no non-working-wake atom carries a pass verdict (or a "
            "fail verdict is present); INV-PROBE-SATISFIED refuses close",
            atom_count=len(atoms),
        )

    # Pass-through (FR1 step 3).
    return _allow(
        "close permitted: INV-NO-SELF-CERT + INV-PROBE-SATISFIED satisfied",
        atom_count=len(atoms),
    )


# --------------------------------------------------------------------------
# Output-progress measurement (DR3)
# --------------------------------------------------------------------------


def _artifact_path_hash_pairs(atoms: Iterable[Any]) -> frozenset[tuple[str, str]]:
    """Return the set of (path, content_hash) pairs across
    artifact_reference atoms in the aggregated evidence.

    Used as a signature for DR3's artifact-diff measure: a change in
    the set between two probe runs ⇒ progress was made.
    """
    pairs: set[tuple[str, str]] = set()
    for atom in atoms:
        if not _is_mapping(atom):
            continue
        if atom.get("kind") != "artifact_reference":
            continue
        path = atom.get("path")
        content_hash = atom.get("content_hash")
        if _is_str(path) and _is_str(content_hash):
            pairs.add((path, content_hash))
    return frozenset(pairs)


def _has_artifact_atoms(atoms: Iterable[Any]) -> bool:
    for atom in atoms:
        if _is_mapping(atom) and atom.get("kind") == "artifact_reference":
            return True
    return False


@dataclass(frozen=True)
class ProgressMeasurement:
    """Result of an `output_progress_observed` call.

    `measure` is one of ``"artifact-diff"``, ``"commit-count"``,
    ``"progress-log"``, ``"none"`` — the DR3 priority list value that
    actually fired. `observed` is True iff that measure indicates
    progress was made between the two probe runs.
    """

    measure: str
    observed: bool


def output_progress_observed(
    prior_atoms: Iterable[Any],
    current_atoms: Iterable[Any],
    *,
    prior_commit_count: int | None = None,
    current_commit_count: int | None = None,
    prior_progress_log: list[Any] | None = None,
    current_progress_log: list[Any] | None = None,
) -> ProgressMeasurement:
    """Decide whether output-progress was observed between two probe runs.

    Implements [DR3](/agent/specs/spec.callback-close-gate~aef93f6d.md#dr3)
    priority list: artifact-diff (if any atom references an artifact),
    else commit-count (if both counts are provided), else progress-log
    (if both logs are provided), else "none" (counts as zero progress
    → strike fires per FR3).
    """
    prior_list = list(prior_atoms)
    current_list = list(current_atoms)

    if _has_artifact_atoms(prior_list) or _has_artifact_atoms(current_list):
        prior_sig = _artifact_path_hash_pairs(prior_list)
        current_sig = _artifact_path_hash_pairs(current_list)
        # Per DR3: progress = at least one referenced path's
        # content_hash differs between runs. A new path or a hash
        # change on a same path both qualify.
        observed = prior_sig != current_sig
        return ProgressMeasurement(
            measure=PROGRESS_MEASURE_ARTIFACT, observed=observed
        )

    if prior_commit_count is not None and current_commit_count is not None:
        observed = current_commit_count > prior_commit_count
        return ProgressMeasurement(
            measure=PROGRESS_MEASURE_COMMITS, observed=observed
        )

    if prior_progress_log is not None and current_progress_log is not None:
        observed = len(current_progress_log) > len(prior_progress_log)
        return ProgressMeasurement(
            measure=PROGRESS_MEASURE_LOG, observed=observed
        )

    return ProgressMeasurement(measure=PROGRESS_MEASURE_NONE, observed=False)


# --------------------------------------------------------------------------
# Strike counter state machine (FR3)
# --------------------------------------------------------------------------


def verdict_class(verdict: Any) -> str | None:
    """Map a probe verdict string into one of ``"pass"``, ``"fail"``,
    ``"unclear"`` or None (unrecognized)."""
    if not _is_str(verdict):
        return None
    if verdict in VERDICT_PASS:
        return "pass"
    if verdict in VERDICT_FAIL:
        return "fail"
    if verdict in VERDICT_UNCLEAR:
        return "unclear"
    return None


@dataclass(frozen=True)
class StrikeUpdate:
    """Result of a `compute_strike_update` call.

    `new_strikes` is the integer to write back to
    `extras.cwt_strikes`. `action` is one of:
      - ``"reset-to-0"`` — verdict was pass, deliverable is closeable.
      - ``"reset-to-1"`` — fail with output-progress; chain restarts.
      - ``"increment"`` — fail without output-progress.
      - ``"hold"`` — verdict unclear; counter does not move.
    """

    new_strikes: int
    action: str
    measure: str = PROGRESS_MEASURE_NONE


def compute_strike_update(
    *,
    prior_strikes: int,
    verdict: Any,
    progress: ProgressMeasurement,
    first_run: bool = False,
) -> StrikeUpdate:
    """Update the strike counter per FR3.

    Args:
      prior_strikes: Current `extras.cwt_strikes` value (integer ≥ 0).
      verdict: The probe verdict — passed through :func:`verdict_class`.
      progress: ProgressMeasurement from
        :func:`output_progress_observed`. On a first probe run
        (`first_run=True`), the measure is ignored — FR3 specifies
        reset-to-1 on first run regardless of progress signal.
      first_run: True iff this is the first probe run for the
        (deliverable, probe-identity) pair (no prior probe to diff
        against).

    Returns:
      StrikeUpdate: the new strike count + an action label and the
      measure that fired (for the escalation message).
    """
    cls = verdict_class(verdict)
    if cls == "pass":
        return StrikeUpdate(
            new_strikes=0, action="reset-to-0", measure=progress.measure
        )
    if cls == "unclear":
        return StrikeUpdate(
            new_strikes=max(prior_strikes, 0),
            action="hold",
            measure=progress.measure,
        )
    if cls == "fail":
        if first_run or progress.observed:
            return StrikeUpdate(
                new_strikes=1,
                action="reset-to-1",
                measure=progress.measure,
            )
        return StrikeUpdate(
            new_strikes=max(prior_strikes, 0) + 1,
            action="increment",
            measure=progress.measure,
        )
    # Unrecognized verdict: hold (do not silently increment).
    return StrikeUpdate(
        new_strikes=max(prior_strikes, 0),
        action="hold",
        measure=progress.measure,
    )


# --------------------------------------------------------------------------
# Loop-guard drift (FR4 + INV-CWT-LOOP-GUARD + DR4)
# --------------------------------------------------------------------------


def effective_threshold(
    deliverable_extras: Any,
    *,
    default: int = DEFAULT_STRIKE_THRESHOLD,
) -> int:
    """Return the configured strike threshold for a deliverable.

    Per DR4 the default is 3. Per-deliverable override via
    `extras.cwt_strike_threshold` (positive integer). Non-positive
    or non-integer overrides fall back to the default.
    """
    if not _is_mapping(deliverable_extras):
        return default
    raw = deliverable_extras.get("cwt_strike_threshold")
    if _is_int(raw) and raw > 0:
        return raw
    return default


def should_drift(strikes: int, threshold: int = DEFAULT_STRIKE_THRESHOLD) -> bool:
    """True iff the strike counter has reached the threshold and the
    deliverable MUST transition to `blocked-on-trigger`."""
    return strikes >= threshold


@dataclass(frozen=True)
class DriftState:
    """Computed drift-state to write back onto the deliverable marker.

    Fields map 1:1 to FR4 extras keys:
      - `lifecycle` → `extras.lifecycle`
      - `cwt_drift_at` → `extras.cwt_drift_at`
      - `cwt_drift_evidence` → `extras.cwt_drift_evidence` (projection)
      - `cwt_drift_measure` → name of the output-progress measure used
    """

    lifecycle: str
    cwt_drift_at: str
    cwt_drift_evidence: list[dict[str, Any]]
    cwt_drift_measure: str


def _verdict_projection(atom: Any) -> dict[str, Any]:
    """Project an evidence atom + verdict context into the
    drift-evidence digest shape per FR4 step 3."""
    if not _is_mapping(atom):
        return {
            "verdict": None,
            "observer": None,
            "observed_at": None,
            "rationale_or_notes": None,
        }
    rationale = atom.get("rationale") or atom.get("notes")
    return {
        "verdict": atom.get("verdict"),
        "observer": atom.get("observer"),
        "observed_at": atom.get("observed_at"),
        "rationale_or_notes": rationale,
    }


def build_drift_state(
    *,
    drift_at: str,
    last_verdicts: list[dict[str, Any]],
    measure: str,
) -> DriftState:
    """Build the drift-state extras snapshot to persist on the marker.

    Caller writes the returned fields onto the deliverable marker
    under `extras.lifecycle` / `extras.cwt_drift_at` /
    `extras.cwt_drift_evidence` / `extras.cwt_drift_measure`.

    Args:
      drift_at: ISO 8601 UTC instant the drift fired (caller-supplied).
      last_verdicts: Up-to-N digests — each a mapping with `verdict`,
        `observer`, `observed_at`, and `rationale_or_notes` (see
        :func:`_verdict_projection`). Caller assembles this list from
        the last N probe runs (typically by projecting one
        representative evidence atom per probe run).
      measure: The DR3 measure label used (passed through from the
        ProgressMeasurement that fired the strike).
    """
    return DriftState(
        lifecycle=LIFECYCLE_BLOCKED,
        cwt_drift_at=drift_at,
        cwt_drift_evidence=list(last_verdicts),
        cwt_drift_measure=measure,
    )


# --------------------------------------------------------------------------
# Re-open mechanic (FR5)
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class ReopenState:
    """Computed re-open extras snapshot to persist on the marker per FR5.

    `extras.lifecycle` reverts to active. Drift fields are cleared.
    `cwt_strikes` resets to 0. `cwt_reopened_at` is appended to the
    deliverable's re-open log (caller maintains the list; this struct
    carries the single new entry).
    """

    lifecycle: str
    cwt_strikes: int
    cwt_drift_at: None
    cwt_drift_evidence: None
    cwt_drift_measure: None
    cwt_reopened_at: str


def build_reopen_state(reopened_at: str) -> ReopenState:
    """Build the re-open state extras snapshot per FR5."""
    return ReopenState(
        lifecycle=LIFECYCLE_ACTIVE,
        cwt_strikes=0,
        cwt_drift_at=None,
        cwt_drift_evidence=None,
        cwt_drift_measure=None,
        cwt_reopened_at=reopened_at,
    )


# --------------------------------------------------------------------------
# Originator escalation message (FR6)
# --------------------------------------------------------------------------


_SLUG_RE: re.Pattern[str] = re.compile(r"[^a-z0-9]+")


def _slug(text: str) -> str:
    """Lowercase + replace non-[a-z0-9] runs with single hyphens."""
    s = _SLUG_RE.sub("-", text.lower()).strip("-")
    return s or "deliverable"


def build_escalation_message(
    *,
    deliverable_id: str,
    deliverable_path: str,
    deliverable_subject: str,
    owning_family: str,
    owning_working_tracks: list[str],
    drift_at: str,
    threshold: int,
    last_verdicts: list[dict[str, Any]],
    progress_measure: str,
    recommended_next_action: str | None = None,
    escalation_id: str | None = None,
) -> dict[str, str]:
    """Build the FR6 originator escalation message.

    Returns a mapping with two keys:
      - ``"filename"``: ``<ts>-cwt-drift-<slug>.md`` (caller prepends
        the inbox path).
      - ``"body"``: the full file body including frontmatter.

    Caller writes the file at
    ``tracks/originator/inbox/<filename>`` (the substrate's outbound
    inbox-write helper handles `from: substrate` / `to: originator`
    framing). Returning the body as a string keeps this module pure.
    """
    n = max(len(last_verdicts), 1)
    slug = _slug(deliverable_id.split(".", 1)[-1].split("~", 1)[0])
    drift_filename_ts = drift_at.replace(":", "-")
    filename = f"{drift_filename_ts}-cwt-drift-{slug}.md"

    verdict_lines: list[str] = []
    for i, v in enumerate(last_verdicts, start=1):
        verdict = v.get("verdict") or "<missing>"
        observer = v.get("observer") or "<missing>"
        observed_at = v.get("observed_at") or "<missing>"
        rationale = v.get("rationale_or_notes") or ""
        rationale = str(rationale)
        rationale_excerpt = (
            rationale.replace("\n", " ").strip()[:160]
            if rationale
            else ""
        )
        line = (
            f"{i}. **{verdict}** at {observed_at} — observer: "
            f"{observer}; {rationale_excerpt}"
        ).rstrip("; ")
        verdict_lines.append(line)

    recommended = recommended_next_action or (
        "Re-open via CLI after investigating why the probe keeps returning "
        "unmet; verify acceptance criteria still match the deliverable's "
        "intent."
    )

    # v1 inbox-protocol §3.1: id MUST be a fresh UUID v4 minted per
    # write. The legacy synthesized "cwt-drift-{slug}-{ts}" form was
    # an idempotency tag, not a message id; preserve it inside the
    # body as escalation_id and mint a true UUID for the frontmatter.
    from agent.lib import inbox_protocol as _ip
    eid = escalation_id or f"cwt-drift-{slug}-{drift_filename_ts}"
    msg_id = _ip.mint_uuid_v4()
    working_tracks_text = ", ".join(owning_working_tracks) or "<none>"
    body = (
        "---\n"
        f"schema_version: 1\n"
        f"id: {msg_id}\n"
        f"from: substrate\n"
        f"to: originator\n"
        f"at: {drift_at}\n"
        f"kind: report\n"
        f'subject: "cwt drift: {deliverable_subject}"\n'
        "---\n"
        "\n"
        "# CWT loop-guard drift\n"
        f"\n_escalation_id: `{eid}`_\n"
        "\n"
        f"**Deliverable:** [{deliverable_id}]({deliverable_path})\n"
        f"**Owning family:** {owning_family}\n"
        f"**Owning working_tracks:** {working_tracks_text}\n"
        f"**Drift instant:** {drift_at}\n"
        f"**Strike threshold:** N={threshold} (default 3 unless overridden "
        "via extras.cwt_strike_threshold)\n"
        "\n"
        f"## Last {n} probe verdicts\n"
        "\n"
        + "\n".join(verdict_lines)
        + "\n"
        + "\n## Output-progress measurement (between probe runs)\n"
        + "\n"
        + f"- Measure used: {progress_measure}\n"
        + "- Result: no output-progress observed between probe runs i→i+1 "
        + f"for i in 1..{max(n - 1, 1)}\n"
        + "\n"
        + "## Recommended next action\n"
        + "\n"
        + f"{recommended}\n"
        + "\n"
        + "## Re-open mechanic\n"
        + "\n"
        + "The deliverable is in `extras.lifecycle: blocked-on-trigger`. No further "
        + "probes will fire until you re-open it (or the owning track "
        + "re-opens). Re-opening clears the strike counter and resumes "
        + "normal dispatch.\n"
    )

    return {"filename": filename, "body": body}


# --------------------------------------------------------------------------
# Convenience: full close-evaluation flow
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class CloseEvaluation:
    """Result of an `evaluate_close_for_deliverable` call.

    Combines :func:`aggregate_evidence` + :func:`evaluate_close_gate`
    so callers get one struct back. `aggregated` carries the
    aggregation result (including excluded callbacks for audit).
    `result` is the gate verdict.
    """

    aggregated: AggregatedEvidence
    result: GateResult


def evaluate_close_for_deliverable(
    deliverable_id: str,
    callbacks: Iterable[dict[str, Any]],
    *,
    working_track_ids: Iterable[str] | None = None,
) -> CloseEvaluation:
    """One-shot close evaluation: aggregate + gate.

    Convenience wrapper for the common case where the caller has the
    full recipient inbox (main + .consumed) loaded as parsed
    frontmatter mappings.

    When no claim callback is found for the deliverable, returns a
    refused result with code ``gate.no-claim-callback``.
    """
    callback_list = [cb for cb in callbacks if _is_mapping(cb)]
    aggregated = aggregate_evidence(
        deliverable_id,
        callback_list,
        working_track_ids=working_track_ids,
    )
    if aggregated.claim_id is None:
        return CloseEvaluation(
            aggregated=aggregated,
            result=_refuse(
                "gate.no-claim-callback",
                f"no claim callback found for {deliverable_id}; "
                "close-gate has nothing to evaluate",
                deliverable_id=deliverable_id,
            ),
        )
    # Find the claim callback object for legacy / probe_kind checks.
    claim: dict[str, Any] | None = None
    for cb in callback_list:
        if _callback_id(cb) == aggregated.claim_id:
            claim = cb
            break
    result = evaluate_close_gate(
        claim, aggregated_evidence=aggregated.atoms
    )
    return CloseEvaluation(aggregated=aggregated, result=result)
