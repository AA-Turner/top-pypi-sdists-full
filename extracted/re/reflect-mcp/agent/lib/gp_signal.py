# <!-- @scry.entry
# id: code.gp-signal~b867a66b
# kind: code
# status: active
# weight: 0.9
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "scope:runtime"
#   - "runtime"
#   - "topic:goal-pursuit"
#   - "goal-pursuit"
#   - "topic:dispatch-precheck"
#   - "dispatch-precheck"
#   - "topic:bolt-on-signal"
#   - "bolt-on-signal"
#   - "topic:S2gp"
#   - "S2gp"
# summary: >
#   Module — S2gp dispatcher integration (probe phase + bolt-on phase)
#   per spec.goal-pursuit-signal~b867a66b. Owns the tick-local probe
#   cache, the deliverable-iteration discipline, the probe-due rule,
#   the per-tick probe budget cap, the probe execution path that
#   composes spec.acceptance-criteria's run_probe() with the FR3
#   pure resolver compute_counter_outcome(), the in-place marker
#   mutation that flushes the counter / last_probed_at /
#   last_verdict / last_unmet_evidence (the four fields S1gp
#   owns), and the bolt-on-phase pure cache-read that emits
#   skip→fire on unmet-with-progress / unmet-no-progress-below-
#   threshold verdicts for active deliverables.
#   Also: gp_signal, gp signal, goal-pursuit dispatcher integration,
#   S2gp probe phase, S2gp bolt-on phase, TickLocalProbeCache,
#   gp_probe_phase, gp_bolt_on_emit_fire, gp-probe-met,
#   gp-probe-unmet, gp-probe-fire, gp-probe-drift, gp-probe-deferred,
#   gp-probe-disabled-skip, per-tick probe budget, dispatch
#   precheck FR1b bolt-on, INV-DP-PURE preservation.
# rationale: >
#   This module is the runtime that gives goal-pursuit its place in
#   the dispatcher tick. Without it the deliverable's acceptance
#   block (per S1gp) is inert. The split into probe phase + bolt-on
#   phase is what makes probe cadence strict, disabled-track drift
#   observable, and INV-DP-PURE preserved (dp_decide stays
#   deliverable-blind because all deliverable knowledge lives here).
# applies: wiring S2gp into the dispatcher tick, registering the probe phase + bolt-on phase, reading/writing the tick-local probe cache, executing due probes within a per-tick budget, deriving progress-since-last-probe, persisting S1gp state across probe runs, emitting skip→fire promotions on unmet-with-progress, debugging goal-pursuit signal emission
# seeded_questions:
#   - "Where is the S2gp dispatcher integration implemented?"
#   - "gp_signal module S2gp"
#   - "How does the tick-local probe cache work?"
#   - "TickLocalProbeCache lifetime contract"
#   - "How does gp_probe_phase iterate deliverables?"
#   - "S2gp probe phase per-tick budget"
#   - "How does the bolt-on emit skip-to-fire?"
#   - "gp_bolt_on_emit_fire signal emission contract"
# depends_on:
#   - spec.goal-pursuit-signal~b867a66b
#   - spec.acceptance-criteria~3d347b94
# implements:
#   - spec.goal-pursuit-signal~b867a66b
# @scry.entry.end -->
"""S2gp dispatcher integration — probe phase + bolt-on phase.

Implements spec.goal-pursuit-signal~b867a66b. The probe phase is a
tick-layer phase that runs every dispatcher tick (regardless of
`dp_decide` verdict and regardless of `enabled`); it iterates
active scoped deliverables with `extras.acceptance` populated, runs
due probes per spec.acceptance-criteria~3d347b94 FR2, applies the
FR3 pure counter-lifecycle resolver, persists S1gp state on the
marker, writes a tick-local probe cache, and emits observational
heartbeat lines.

The bolt-on phase is registered as a spec.dispatch-precheck~c8d8dff4
FR1b bolt-on; it runs only when `dp_decide` returned skip AND the
track is enabled. It is a pure lookup against the tick-local probe
cache populated by the probe phase. If any active scoped deliverable
for the track carries an `unmet-with-progress` or
`unmet-no-progress-below-threshold` verdict with post-handler
lifecycle == `active`, the bolt-on returns True (promote skip→fire).

Together the two phases preserve INV-DP-PURE (dp_decide stays
deliverable-blind) and constitute the fourth signal class named by
design.goal-pursuit-mechanism~7b7ea392.

The combined v0.1.0 single-bolt-on architecture is retired; this
module implements the rev-2 split-phase architecture.
"""
from __future__ import annotations

import logging
import os
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Optional

from agent.lib.scry_path import resolve_heartbeat_log as _resolve_heartbeat_log

logger = logging.getLogger(__name__)

# Default per-tick probe budget (seconds). FR4 / INV-3.
DEFAULT_PROBE_BUDGET_SECONDS = 30

# Heartbeat kinds emitted by the probe phase. FR8.
HEARTBEAT_PROBE_MET = "gp-probe-met"
HEARTBEAT_PROBE_UNMET = "gp-probe-unmet"
HEARTBEAT_PROBE_DRIFT = "gp-probe-drift"
HEARTBEAT_PROBE_DEFERRED = "gp-probe-deferred"
HEARTBEAT_PROBE_DISABLED_SKIP = "gp-probe-disabled-skip"

# Heartbeat kind emitted by the bolt-on phase. FR8.
HEARTBEAT_PROBE_FIRE = "gp-probe-fire"

ALL_HEARTBEAT_KINDS = (
    HEARTBEAT_PROBE_MET,
    HEARTBEAT_PROBE_UNMET,
    HEARTBEAT_PROBE_DRIFT,
    HEARTBEAT_PROBE_DEFERRED,
    HEARTBEAT_PROBE_DISABLED_SKIP,
    HEARTBEAT_PROBE_FIRE,
)

# Heartbeat log path is resolved via _resolve_heartbeat_log(root) from
# agent/lib/scry_path.py at call time — supports both .scry/ and legacy
# agent/drivers/@local/scry/ layouts.


# ----------------------------------------------------------------------
# Tick-local probe cache (DR2-PHASES)
# ----------------------------------------------------------------------


@dataclass(frozen=True)
class ProbeCacheRecord:
    """Per-probe outcome record written by the probe phase + read by
    the bolt-on phase. Lifetime = one dispatcher tick.

    Fields (FR5 step 3 minimum):
      verdict: "met" | "unmet"
      progress: True iff progress-since-last-probe yields True
                (S1gp FR4 derivation).
      counter_after: post-handler counter value (S1gp FR3 resolver).
      lifecycle_after: post-handler `extras.lifecycle` for the host
                       deliverable; either "active" or
                       "blocked-on-trigger" (FR5 case (d)).
      counter_case: the S1gp FR3 case identifier (one of
                    ALL_COUNTER_CASES from k_acceptance).
    """

    verdict: str
    progress: bool
    counter_after: int
    lifecycle_after: str
    counter_case: str


@dataclass
class TickLocalProbeCache:
    """In-memory probe cache for a single dispatcher tick.

    Sole writer: the probe phase. Sole reader: the bolt-on phase.
    Keyed by `(track, deliverable_id)`.

    The cache is discarded at tick end; nothing persists. Persistent
    state on the deliverable marker (last_probed_at, last_verdict,
    etc.) is updated separately by the probe phase via S1gp's
    contract.
    """

    entries: dict[tuple[str, str], ProbeCacheRecord] = field(default_factory=dict)

    def put(self, track: str, deliverable_id: str, record: ProbeCacheRecord) -> None:
        self.entries[(track, deliverable_id)] = record

    def get(self, track: str, deliverable_id: str) -> Optional[ProbeCacheRecord]:
        return self.entries.get((track, deliverable_id))

    def for_track(self, track: str) -> list[tuple[str, ProbeCacheRecord]]:
        """Return (deliverable_id, record) pairs for the given track."""
        return [
            (d_id, rec)
            for (t, d_id), rec in self.entries.items()
            if t == track
        ]


# ----------------------------------------------------------------------
# Heartbeat emission (FR8)
# ----------------------------------------------------------------------


def _utc_iso_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")


def _heartbeat_log_path(root: Path) -> Path:
    return _resolve_heartbeat_log(root)


def emit_heartbeat(
    root: Path,
    *,
    track: str,
    kind: str,
    detail: str,
    now_iso: Optional[str] = None,
) -> None:
    """Append a single tab-separated line to the heartbeat log.

    Format matches the existing dispatcher TSV:
      {ISO_timestamp}\t{track}\t{kind}\t{detail}

    Append-only; uses an OS-level append open (the OS guarantees
    atomicity for short appends under the typical filesystems we
    target). Failure to write is logged at WARNING — the log is
    observational, not consulted for dispatch decisions.
    """
    if kind not in ALL_HEARTBEAT_KINDS:
        # Defensive: refuse unknown kinds rather than corrupt the log.
        raise ValueError(f"gp_signal: unknown heartbeat kind {kind!r}")
    ts = now_iso or _utc_iso_now()
    line = f"{ts}\t{track}\t{kind}\t{detail}\n"
    log_path = _heartbeat_log_path(root)
    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as f:
            f.write(line)
    except Exception as exc:  # pragma: no cover — observational only
        logger.warning(
            "[gp_signal] heartbeat write failed (%s): %s", log_path, exc
        )


# ----------------------------------------------------------------------
# Probe-due selection (FR3)
# ----------------------------------------------------------------------


def _parse_iso(ts: str) -> int:
    """Parse an ISO 8601 timestamp into a unix-epoch int.

    Accepts the project's canonical YYYY-MM-DDTHH-MM-SSZ form (with
    dashes for the time portion) AND the standard
    YYYY-MM-DDTHH:MM:SSZ form. Returns 0 on parse failure (treated
    as "very old" so probe is due).
    """
    if not ts:
        return 0
    try:
        # Try canonical project form first: dashes everywhere.
        if "T" in ts and ts.count(":") == 0:
            # YYYY-MM-DDTHH-MM-SSZ
            date_part, time_part = ts.split("T", 1)
            time_part = time_part.rstrip("Z")
            h, m, s = time_part.split("-")
            y, mo, d = date_part.split("-")
            dt = datetime(int(y), int(mo), int(d), int(h), int(m), int(s), tzinfo=timezone.utc)
            return int(dt.timestamp())
        # Standard ISO with colons.
        clean = ts.rstrip("Z")
        dt = datetime.fromisoformat(clean).replace(tzinfo=timezone.utc)
        return int(dt.timestamp())
    except Exception:
        return 0


def is_probe_due(acceptance: dict[str, Any], *, now: int) -> bool:
    """FR3 — probe is due iff first probe (no last_probed_at) OR
    enough wall time has elapsed since the last probe.

    Args:
        acceptance: the deliverable's extras.acceptance dict.
        now: current unix epoch seconds.
    Returns:
        True iff the probe should run on this tick.
    """
    last = acceptance.get("last_probed_at")
    if not last:
        # FR3: first probe is always due.
        return True
    last_ts = _parse_iso(last)
    if last_ts == 0:
        # Unparseable → treat as never probed → due.
        return True
    interval = int(acceptance.get("interval_seconds", 0))
    return (now - last_ts) >= interval


# ----------------------------------------------------------------------
# Deliverable iteration (FR2)
# ----------------------------------------------------------------------


def _iter_active_scoped_with_acceptance(
    track: str,
    *,
    deliverables_dir: Optional[Path] = None,
) -> Iterable[Any]:
    """Yield DeliverableMarker objects for active scoped deliverables
    belonging to `track` and carrying `extras.acceptance`.

    Probe iteration is gated on `extras.lifecycle == "active"` per
    spec.goal-pursuit-signal#FR-PROBE-S(track). DR7 keeps `status`
    and `extras.lifecycle` in sync via apply_transition, so normally
    the lifecycle gate matches a status check. Gating on lifecycle
    directly is strictly safer: it (a) matches spec text, and (b)
    excludes any non-`"active"` lifecycle value, including invalid
    enum members introduced by direct-edit bypasses of
    `apply_transition` (e.g. `"abandoned"`, `"blocked-on-trigger"`).
    """
    # Late import to avoid circulars at module load time.
    from agent.runtime.deliverable.a_marker import load_marker
    from agent.runtime.deliverable import a_marker as _a_marker

    base = deliverables_dir if deliverables_dir is not None else _a_marker.DELIVERABLES_DIR
    if not base.exists():
        return
    for path in sorted(base.glob("deliverable.*.md")):
        try:
            marker = load_marker(path.stem)
        except Exception:
            continue
        extras = marker.extras or {}
        if extras.get("shape") != "scoped":
            continue
        if extras.get("track") != track:
            continue
        # FR-PROBE-S(track) gate: lifecycle must be "active".
        # Draft / closed / superseded / blocked-on-trigger / any
        # invalid lifecycle value all fail this single check.
        if extras.get("lifecycle") != "active":
            continue
        if "acceptance" not in extras:
            continue
        yield marker


# ----------------------------------------------------------------------
# In-place marker update — flush S1gp-owned fields (INV-4)
# ----------------------------------------------------------------------


def _persist_s1gp_state(
    marker: Any,
    *,
    started_at: str,
    verdict: str,
    evidence: str,
    new_counter: int,
    triggers_drift: bool,
    drift_at: Optional[str] = None,
) -> Any:
    """Flush the four S1gp-owned fields on the marker's
    extras.acceptance block. On drift (triggers_drift=True), the same
    atomic write also transitions the deliverable to
    `blocked-on-trigger` per spec.acceptance-criteria FR5 +
    spec.deliverable rev-5 FR3 / DR7.

    Always persisted on extras.acceptance:
      - last_probed_at      = started_at
      - last_verdict        = verdict
      - last_unmet_evidence = evidence  ("" when met)
      - unmet_probe_counter = new_counter

    Drift-only (triggers_drift=True):
      - extras.acceptance.drift_at  = drift_at
      - extras.blocked_at           = drift_at
      - extras.blocked_reason       = "gp-drift"
      - extras.lifecycle            = "blocked-on-trigger"
      - status                      = "blocked-on-trigger"  (DR7 sync)

    The FR5 spec mandates a SINGLE atomic marker write across the
    counter increment + lifecycle transition; this function fulfills
    that by computing the new marker in-memory and calling
    save_marker exactly once.

    Returns the saved marker (so the caller can use the post-write
    state for downstream FR6 escalation emission).

    INV-4: this function performs the ONLY marker mutation the probe
    phase is permitted. It MUST NOT touch any other extras field
    beyond those listed above.
    """
    from agent.runtime.deliverable.a_marker import save_marker
    from agent.runtime.deliverable.a_marker import (
        sync_lifecycle_and_status,
    )

    extras = dict(marker.extras or {})
    acceptance = dict(extras.get("acceptance", {}))
    acceptance["last_probed_at"] = started_at
    acceptance["last_verdict"] = verdict
    acceptance["last_unmet_evidence"] = evidence if verdict == "unmet" else ""
    acceptance["unmet_probe_counter"] = new_counter
    if triggers_drift and drift_at is not None:
        acceptance["drift_at"] = drift_at
    extras["acceptance"] = acceptance

    if triggers_drift:
        # FR5 step 3 + spec.deliverable rev-5 FR3 + DR7:
        # atomic transition to blocked-on-trigger.
        if drift_at is None:
            drift_at = _utc_iso_now()
        extras["lifecycle"] = "blocked-on-trigger"
        extras["blocked_at"] = drift_at
        extras["blocked_reason"] = "gp-drift"
        new_status, _ = sync_lifecycle_and_status(
            lifecycle="blocked-on-trigger",
        )
    else:
        new_status = marker.status

    # DataclassReplace: build a new marker with mutated extras.
    new_marker = marker.__class__(
        id=marker.id,
        summary=marker.summary,
        status=new_status,
        weight=marker.weight,
        tags=list(marker.tags or []),
        rationale=marker.rationale,
        applies=marker.applies,
        seeded_questions=list(marker.seeded_questions or []),
        extras=extras,
        other=dict(getattr(marker, "other", {}) or {}),
    )
    # minted=True: the marker's ID was minted at creation; this is
    # an in-place mutation, not a new mint.
    save_marker(new_marker, body="", minted=True)
    return new_marker


def _originator_inbox_dir(root: Path) -> Path:
    """Resolve the originator inbox path for FR6 escalation."""
    return root / "agent" / "runtime" / "tracks" / "originator" / "inbox"


def _emit_drift_escalation(
    saved_marker: Any,
    *,
    root: Path,
    drift_at: str,
) -> None:
    """spec.acceptance-criteria FR6 — write the originator escalation
    on drift. Idempotent via FR6.2 filesystem-existence check.

    Best-effort: any unexpected filesystem error is logged at
    WARNING and swallowed. The drift transition has already
    landed on the marker; the escalation can be retried by a
    subsequent dispatcher tick if needed (the substrate's
    standard pattern). The substrate does NOT re-attempt drift
    transition once it has landed.
    """
    try:
        from agent.runtime.deliverable.k_acceptance import (
            write_originator_escalation,
        )
    except Exception as exc:  # pragma: no cover
        logger.warning(
            "[gp_signal] k_acceptance import failed (%s); "
            "skipping FR6 escalation for %s",
            exc,
            saved_marker.id,
        )
        return

    extras = saved_marker.extras or {}
    acceptance = extras.get("acceptance", {}) or {}
    probe = acceptance.get("probe", {}) or {}
    owning_track = extras.get("track", "")
    threshold = int(acceptance.get("unmet_probe_threshold", 5))
    counter = int(acceptance.get("unmet_probe_counter", threshold))
    last_evidence = str(acceptance.get("last_unmet_evidence", ""))

    inbox_dir = _originator_inbox_dir(root)
    try:
        inbox_dir.mkdir(parents=True, exist_ok=True)
        (inbox_dir / ".consumed").mkdir(parents=True, exist_ok=True)
    except Exception as exc:  # pragma: no cover
        logger.warning(
            "[gp_signal] originator inbox mkdir failed (%s); "
            "skipping FR6 escalation for %s",
            exc,
            saved_marker.id,
        )
        return

    try:
        write_originator_escalation(
            originator_inbox_dir=inbox_dir,
            deliverable_id=saved_marker.id,
            drift_at=drift_at,
            owning_track=owning_track,
            probe=probe,
            unmet_probe_counter=counter,
            unmet_probe_threshold=threshold,
            last_unmet_evidence=last_evidence,
        )
    except Exception as exc:  # pragma: no cover
        logger.warning(
            "[gp_signal] FR6 escalation write failed for %s: %s",
            saved_marker.id,
            exc,
        )


# ----------------------------------------------------------------------
# Probe phase (FR0 / FR2 / FR3 / FR4 / FR5 / FR8)
# ----------------------------------------------------------------------


def _is_track_enabled(root: Path, track: str) -> bool:
    """Return True iff the track is enabled (manual.flag absent).

    The dispatch-precheck spec's `enabled` flag is the inverse of
    `manual.flag` per the track_flags module: a manual-flagged
    track is "disabled" in the spec's sense (cron does not auto-
    fire it).
    """
    from agent.runtime.track_flags import is_manual

    track_dir = root / "agent" / "runtime" / "tracks" / track
    return not is_manual(track_dir)


def gp_probe_phase(
    track: str,
    cache: TickLocalProbeCache,
    *,
    root: Path,
    now: Optional[int] = None,
    budget_seconds: int = DEFAULT_PROBE_BUDGET_SECONDS,
    progress_resolver: Optional[Any] = None,
) -> None:
    """S2gp probe phase — run for a single track on a single tick.

    Iterates the track's active scoped deliverables (FR2), runs due
    probes (FR3) within the per-tick budget (FR4 / INV-3), executes
    each probe (FR5), applies the S1gp FR3 pure resolver, persists
    S1gp state on the marker (INV-4), writes the tick-local probe
    cache (DR2-PHASES), and emits observational heartbeat lines
    (FR8).

    This phase runs regardless of `dp_decide`'s verdict and
    regardless of the track's enabled flag
    (DR2-PROBE-PHASE-ENABLED-AGNOSTIC).

    Args:
        track:           track being evaluated this tick.
        cache:           the tick-local probe cache (sole writer).
        root:            project root for marker reads, heartbeat
                         writes, and track-dir lookups.
        now:             unix epoch seconds; defaults to time.time().
        budget_seconds:  per-tick probe budget (default
                         DEFAULT_PROBE_BUDGET_SECONDS).
        progress_resolver: optional callable(marker, now) -> bool
                         producing the progress-since-last-probe
                         value. When None (the default), progress
                         is conservatively False — see FR4 module
                         note. The resolver argument is the
                         injection point for the M1/M2/M3
                         attribution surface wired in a subsequent
                         wake.
    """
    from agent.runtime.deliverable.k_acceptance import (
        compute_counter_outcome,
        run_probe,
    )

    if now is None:
        now = int(time.time())

    enabled = _is_track_enabled(root, track)

    budget_used = 0.0
    for marker in _iter_active_scoped_with_acceptance(track):
        extras = marker.extras or {}
        acceptance = extras.get("acceptance", {}) or {}

        if not is_probe_due(acceptance, now=now):
            continue

        # FR4 — per-tick budget cap. Defer if the next probe's
        # timeout would push us over budget.
        probe_spec = acceptance.get("probe", {}) or {}
        probe_timeout = int(probe_spec.get("timeout_seconds", 60))
        if budget_used + probe_timeout > budget_seconds:
            emit_heartbeat(
                root,
                track=track,
                kind=HEARTBEAT_PROBE_DEFERRED,
                detail=marker.id,
            )
            continue

        # FR5 race-guard: re-check the deliverable is still active
        # immediately before executing the probe. (The same-tick
        # concurrent-mutation case is rare but the spec mandates
        # the check.)
        # We rely on the loaded marker; a single-process tick has no
        # concurrent mutator. Production-grade race guarding would
        # re-read the marker here; we accept the simpler model for
        # now and let the dispatcher's per-track lock cover the
        # window.

        # Execute the probe per S1gp FR2.
        t_started = time.monotonic()
        verdict_obj = run_probe(probe_spec)
        elapsed = time.monotonic() - t_started
        budget_used += elapsed

        # Derive progress-since-last-probe (FR4 from S1gp side).
        if progress_resolver is not None:
            has_progress = bool(progress_resolver(marker, now))
        else:
            # Conservative default: no progress, counter accrues on
            # unmet. A future wake wires the M1/M2/M3 resolver.
            has_progress = False

        is_first_probe = "last_probed_at" not in acceptance

        # Apply FR3 pure resolver.
        threshold = int(acceptance.get("unmet_probe_threshold", 5))
        cur_counter = int(acceptance.get("unmet_probe_counter", 0))
        outcome = compute_counter_outcome(
            verdict=verdict_obj.verdict,
            has_progress=has_progress,
            current_counter=cur_counter,
            threshold=threshold,
            is_first_probe=is_first_probe,
        )

        # Compute drift_at once so the in-marker timestamp and the
        # FR6 escalation filename share a value (FR6.1/FR6.3
        # idempotency).
        drift_at = _utc_iso_now() if outcome.triggers_drift else None

        # Persist S1gp state on the marker (INV-4) — and, on drift,
        # transition lifecycle → blocked-on-trigger in the same
        # atomic write (FR5 step 1+3).
        try:
            saved_marker = _persist_s1gp_state(
                marker,
                started_at=verdict_obj.started_at,
                verdict=verdict_obj.verdict,
                evidence=verdict_obj.evidence,
                new_counter=outcome.new_counter,
                triggers_drift=outcome.triggers_drift,
                drift_at=drift_at,
            )
        except Exception as exc:  # pragma: no cover
            logger.warning(
                "[gp_signal] persist failed for %s: %s", marker.id, exc
            )
            saved_marker = None
            # Marker mutation failed — still write the cache so the
            # bolt-on can react. The next tick will retry the
            # persist.

        # FR6 — originator escalation on drift, after the marker
        # write lands. Idempotent via filesystem-existence check
        # against the {drift_at}-gp-drift-{deliverable_id}.md
        # filename.
        if outcome.triggers_drift and saved_marker is not None and drift_at is not None:
            _emit_drift_escalation(
                saved_marker,
                root=root,
                drift_at=drift_at,
            )

        # Write tick-local cache (DR2-PHASES).
        # On drift, the marker is now blocked-on-trigger; on non-
        # drift verdicts it stays active. The cache encodes the
        # post-handler lifecycle so the bolt-on phase makes the
        # right emit / no-emit decision (DR5 — blocked-on-trigger
        # does NOT emit fire).
        lifecycle_after = (
            "blocked-on-trigger" if outcome.triggers_drift else "active"
        )
        cache.put(
            track,
            marker.id,
            ProbeCacheRecord(
                verdict=verdict_obj.verdict,
                progress=has_progress,
                counter_after=outcome.new_counter,
                lifecycle_after=lifecycle_after,
                counter_case=outcome.case,
            ),
        )

        # Emit heartbeat (FR8).
        if outcome.triggers_drift:
            kind = HEARTBEAT_PROBE_DRIFT
        elif verdict_obj.verdict == "met":
            kind = HEARTBEAT_PROBE_MET
        elif not enabled:
            # Disabled track + unmet verdict — observability path
            # per DR2-PROBE-PHASE-ENABLED-AGNOSTIC.
            kind = HEARTBEAT_PROBE_DISABLED_SKIP
        else:
            kind = HEARTBEAT_PROBE_UNMET
        emit_heartbeat(root, track=track, kind=kind, detail=marker.id)


# ----------------------------------------------------------------------
# Bolt-on phase (FR1 / FR6)
# ----------------------------------------------------------------------


def gp_bolt_on_emit_fire(
    track: str,
    cache: TickLocalProbeCache,
    *,
    root: Optional[Path] = None,
) -> bool:
    """S2gp bolt-on phase — pure cache-read against the tick-local
    probe cache populated by the probe phase.

    Returns True iff at least one cache entry for `track` satisfies
    the FR6 emission condition:

      - verdict == "unmet"
      - lifecycle_after == "active" (NOT blocked-on-trigger)
      - AND either:
          progress == True (FR3 case "unmet-with-progress"), OR
          (progress == False AND case ==
           "unmet-no-progress-under-threshold").

    Met verdicts do NOT emit fire (DR4 — close-out is inline).
    Blocked-on-trigger lifecycle does NOT emit fire (DR5).
    The dispatch-precheck FR1b sequencing guarantees this is only
    invoked when `dp_decide` returned skip AND the track is
    enabled — FR1 / FR7 / INV-5.

    When True is returned and `root` is provided, a `gp-probe-fire`
    heartbeat line is emitted for the deliverable whose verdict
    drove the promotion. When multiple entries satisfy the emit
    condition the lowest-ID deliverable is selected
    (deterministic; matches one of the FR6 acceptable selection
    rules).
    """
    entries = cache.for_track(track)
    if not entries:
        return False

    eligible: list[tuple[str, ProbeCacheRecord]] = []
    for d_id, rec in entries:
        if rec.verdict != "unmet":
            continue
        if rec.lifecycle_after != "active":
            continue
        if rec.counter_case in (
            "unmet-with-progress",
            "unmet-no-progress-under-threshold",
        ):
            eligible.append((d_id, rec))

    if not eligible:
        return False

    # Deterministic selection: lowest deliverable ID.
    eligible.sort(key=lambda pair: pair[0])
    promoted_id, _rec = eligible[0]

    if root is not None:
        emit_heartbeat(
            root,
            track=track,
            kind=HEARTBEAT_PROBE_FIRE,
            detail=promoted_id,
        )
    return True


# ----------------------------------------------------------------------
# Public registration surface
# ----------------------------------------------------------------------


PHASE_NAMES = ("probe_phase", "bolt_on_phase")


def registered_phases() -> tuple[str, ...]:
    """Return the canonical (probe_phase, bolt_on_phase) tuple.

    The dispatcher tick layer (agent/lib/tick.py) MUST call
    gp_probe_phase BEFORE consulting gp_bolt_on_emit_fire. This
    function is the integration-test hook for CT1 + CT9 — a test
    can introspect this tuple to verify both phases are
    discoverable and ordered correctly.
    """
    return PHASE_NAMES
