# @scry.entry
# id: code.test-gp-signal~b867a66b
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "topic:tests"
#   - "tests"
#   - "topic:goal-pursuit"
#   - "goal-pursuit"
#   - "topic:S2gp"
#   - "S2gp"
#   - "topic:dispatch-precheck"
#   - "dispatch-precheck"
#   - "kind:code"
# summary: >
#   Conformance tests for spec.goal-pursuit-signal~b867a66b (S2gp).
#   Covers CT1 (phase registration shape + ordering invariant), CT2
#   (probe-due selection), CT3 sub-cases for the signal-emission
#   contract (met / unmet-with-progress / unmet-no-progress under
#   threshold / drift at threshold), CT7 (blocked-on-trigger
#   exclusion from iteration), CT8 (read-mostly iteration — no
#   non-S1gp-owned mutations), CT9 (phase ordering: cache write
#   before cache read). Uses pytest. Marker reads/writes go through
#   a temporary deliverables dir; probe execution uses shell
#   probes whose exit code drives verdict.
#   Also: test_gp_signal, S2gp tests, CT1 phase registration, CT2
#   probe-due, CT3 signal emission, CT7 blocked-on-trigger
#   exclusion, CT8 read-mostly, CT9 phase ordering, gp_signal
#   probe phase test, gp_signal bolt-on test, TickLocalProbeCache
#   round-trip test.
# rationale: >
#   The goal-pursuit lineage closes only on passing CTs. Without
#   these tests, S2gp shipping is unverified and the followup
#   stays open.
# applies: validating the S2gp probe phase, validating the S2gp bolt-on phase, exercising the tick-local probe cache contract, verifying phase registration discovery, verifying probe-due selection logic, verifying signal-emission contract, verifying blocked-on-trigger exclusion, verifying read-mostly invariant
# seeded_questions:
#   - "Where are the S2gp conformance tests?"
#   - "How does test_gp_signal cover CT1 through CT9?"
#   - "S2gp test_gp_signal pytest"
#   - "TickLocalProbeCache round-trip test"
#   - "gp_signal phase ordering test"
# depends_on:
#   - spec.goal-pursuit-signal~b867a66b
#   - code.gp-signal~b867a66b
# @scry.entry.end
"""Conformance tests for the S2gp dispatcher integration module."""
from __future__ import annotations

import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from agent.lib.scry_path import resolve_heartbeat_log as _resolve_heartbeat_log


# Ensure the project root is importable.
# parents[3] = /mnt/ext/reflection (the repo root), not parents[2]
# which resolves to /mnt/ext/reflection/agent and shadows the
# installed mcp package with agent/mcp/, breaking mcp.types imports
# in every subsequent test that touches agent.runtime.wake.
PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from agent.lib.gp_signal import (
    DEFAULT_PROBE_BUDGET_SECONDS,
    HEARTBEAT_PROBE_DEFERRED,
    HEARTBEAT_PROBE_DISABLED_SKIP,
    HEARTBEAT_PROBE_DRIFT,
    HEARTBEAT_PROBE_FIRE,
    HEARTBEAT_PROBE_MET,
    HEARTBEAT_PROBE_UNMET,
    PHASE_NAMES,
    ProbeCacheRecord,
    TickLocalProbeCache,
    emit_heartbeat,
    gp_bolt_on_emit_fire,
    gp_probe_phase,
    is_probe_due,
    registered_phases,
)


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------


def _write_marker(
    deliverables_dir: Path,
    *,
    d_id: str,
    track: str,
    shape: str = "scoped",
    status: str = "active",
    lifecycle: str = "active",
    acceptance: dict | None = None,
) -> Path:
    """Write a minimal DeliverableMarker YAML to disk for tests.

    Uses save_marker with minted=True (the marker is freshly minted
    inline for the test fixture).
    """
    from agent.runtime.deliverable.a_marker import (
        DeliverableMarker,
        save_marker,
    )
    from agent.runtime.deliverable import a_marker as _a_marker

    # Monkey-patch the deliverables dir for save_marker's lookup.
    _a_marker.DELIVERABLES_DIR = deliverables_dir
    extras = {
        "shape": shape,
        "track": track,
        "lifecycle": lifecycle,
        "opened_at": "2026-05-21T00-00-00Z",
        # Scoped FR1 estimate fields (required for save_marker).
        "estimate_cost_usd": 0.0,
        "estimate_wakes": 1,
        "estimate_wall_clock_hours": 0.5,
        "estimate_wake_time_hours": 0.1,
    }
    if acceptance is not None:
        extras["acceptance"] = acceptance
    marker = DeliverableMarker(
        id=d_id,
        summary=f"test deliverable {d_id}",
        status=status,
        weight=0.5,
        tags=["test"],
        rationale="test fixture",
        applies="testing",
        seeded_questions=["why does this exist?"],
        extras=extras,
        other={},
    )
    return save_marker(marker, body="", minted=True)


def _read_heartbeat_lines(root: Path) -> list[str]:
    """Read all lines from the heartbeat log under `root`."""
    path = _resolve_heartbeat_log(root)
    if not path.exists():
        return []
    return [
        ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()
    ]


def _heartbeat_kinds_for_track(root: Path, track: str) -> list[str]:
    out = []
    for ln in _read_heartbeat_lines(root):
        parts = ln.split("\t")
        if len(parts) >= 4 and parts[1] == track:
            out.append(parts[2])
    return out


def _make_acceptance(
    *,
    kind: str = "shell",
    command: str | None = None,
    url: str | None = None,
    interval_seconds: int = 300,
    timeout_seconds: int = 5,
    threshold: int = 5,
    counter: int = 0,
    last_probed_at: str | None = None,
) -> dict:
    if kind == "shell":
        spec = command or "true"
    elif kind == "https":
        spec = url or "https://example.com/health"
    else:
        spec = "true"
    probe: dict = {
        "kind": kind,
        "spec": spec,
        "timeout_seconds": timeout_seconds,
    }
    out: dict = {
        "probe": probe,
        "interval_seconds": interval_seconds,
        "unmet_probe_threshold": threshold,
        "unmet_probe_counter": counter,
    }
    if last_probed_at is not None:
        out["last_probed_at"] = last_probed_at
    return out


# ----------------------------------------------------------------------
# CT1 — phase registration shape
# ----------------------------------------------------------------------


class TestPhaseRegistration(unittest.TestCase):
    """CT1 — both phases discoverable + ordered probe-before-bolt-on."""

    def test_phase_names_are_canonical_pair(self):
        self.assertEqual(PHASE_NAMES, ("probe_phase", "bolt_on_phase"))
        self.assertEqual(registered_phases(), PHASE_NAMES)

    def test_probe_phase_comes_first_in_pair(self):
        # The canonical tuple has probe_phase first (BEFORE the
        # FR1b bolt-on phase). CT1's ordering invariant relies on
        # this.
        self.assertEqual(PHASE_NAMES[0], "probe_phase")
        self.assertEqual(PHASE_NAMES[1], "bolt_on_phase")

    def test_dp_decide_not_imported_in_gp_signal(self):
        # INV-1 / INV-DP-PURE preservation: gp_signal MUST NOT
        # require any change to dp_decide. Verify dp_decide is not
        # callable from the gp_signal namespace and not in any
        # `from ... import` line in the module source.
        import re
        import agent.lib.gp_signal as gp_mod

        self.assertFalse(
            hasattr(gp_mod, "dp_decide"),
            "gp_signal must not re-export dp_decide",
        )
        source = Path(gp_mod.__file__).read_text(encoding="utf-8")
        # Allow narrative mentions in docstrings/comments but
        # forbid any actual import or function-call site.
        import_lines = [
            ln for ln in source.splitlines()
            if re.match(r"^\s*(from|import)\s+", ln)
        ]
        for ln in import_lines:
            self.assertNotIn("dp_decide", ln)
        # No bare callsite: `dp_decide(` would indicate invocation.
        # We strip docstrings/comments first.
        non_string_lines = [
            ln for ln in source.splitlines()
            if not ln.lstrip().startswith("#")
        ]
        joined = "\n".join(non_string_lines)
        self.assertNotIn("dp_decide(", joined)


# ----------------------------------------------------------------------
# CT2 — probe-due selection
# ----------------------------------------------------------------------


class TestProbeDueSelection(unittest.TestCase):
    """CT2 — probe due iff first-ever OR interval elapsed."""

    def test_first_probe_is_always_due(self):
        acceptance = _make_acceptance(last_probed_at=None)
        self.assertTrue(is_probe_due(acceptance, now=1_000_000))

    def test_below_interval_not_due(self):
        # interval=300s, last_probed_at = T-100s → not due
        last = "2026-05-21T00-00-00Z"
        last_ts = int(time.mktime(time.strptime(
            "2026-05-21 00:00:00", "%Y-%m-%d %H:%M:%S"
        )))
        # Convert to UTC by adjusting via timegm if needed; use
        # _parse_iso semantics: it builds a UTC datetime, so anchor
        # to that.
        import calendar
        from datetime import datetime, timezone
        last_ts = calendar.timegm(
            datetime(2026, 5, 21, 0, 0, 0).timetuple()
        )
        acceptance = _make_acceptance(
            interval_seconds=300, last_probed_at=last
        )
        now = last_ts + 100
        self.assertFalse(is_probe_due(acceptance, now=now))

    def test_above_interval_is_due(self):
        # interval=300s, last_probed_at = T-400s → due
        last = "2026-05-21T00-00-00Z"
        import calendar
        from datetime import datetime
        last_ts = calendar.timegm(
            datetime(2026, 5, 21, 0, 0, 0).timetuple()
        )
        acceptance = _make_acceptance(
            interval_seconds=300, last_probed_at=last
        )
        now = last_ts + 400
        self.assertTrue(is_probe_due(acceptance, now=now))


# ----------------------------------------------------------------------
# CT3 — signal-emission contract (probe phase + bolt-on phase)
# ----------------------------------------------------------------------


class TestSignalEmission(unittest.TestCase):
    """CT3 — full four-case matrix on a single track.

    Tests run in-process with a tempdir project root. The deliverables
    dir is patched onto a_marker.DELIVERABLES_DIR for the test
    duration. Heartbeat log is read from the patched root.
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        # Track dir for is_manual checks.
        track_dir = self.root / "agent" / "runtime" / "tracks" / "main"
        track_dir.mkdir(parents=True)
        # Deliverables dir.
        self.deliverables_dir = self.root / "agent" / "deliverables"
        self.deliverables_dir.mkdir(parents=True)
        # Patch the deliverables dir constant.
        from agent.runtime.deliverable import a_marker as _a_marker
        self._old_deliverables_dir = _a_marker.DELIVERABLES_DIR
        _a_marker.DELIVERABLES_DIR = self.deliverables_dir

    def tearDown(self):
        from agent.runtime.deliverable import a_marker as _a_marker
        _a_marker.DELIVERABLES_DIR = self._old_deliverables_dir
        self._tmp.cleanup()

    def test_case_a_met_verdict_no_fire(self):
        """Case A — verdict met → cache entry, met heartbeat, NO fire."""
        _write_marker(
            self.deliverables_dir,
            d_id="deliverable.test-a~aabbccdd",
            track="main",
            acceptance=_make_acceptance(command="true"),
        )
        cache = TickLocalProbeCache()
        gp_probe_phase("main", cache, root=self.root, now=1_900_000_000)

        # Cache entry: verdict met.
        entries = cache.for_track("main")
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0][1].verdict, "met")

        # Bolt-on does NOT emit fire (DR4).
        emit = gp_bolt_on_emit_fire("main", cache, root=self.root)
        self.assertFalse(emit)

        # Heartbeat: gp-probe-met present, gp-probe-fire absent.
        kinds = _heartbeat_kinds_for_track(self.root, "main")
        self.assertIn(HEARTBEAT_PROBE_MET, kinds)
        self.assertNotIn(HEARTBEAT_PROBE_FIRE, kinds)

    def test_case_b_unmet_with_progress_emits_fire(self):
        """Case B — unmet + progress=True → bolt-on emits fire.

        Note: the FR3 final-paragraph rule suppresses progress on the
        FIRST probe; so this test uses a prior `last_probed_at` to
        be the second probe where progress can take effect.
        """
        _write_marker(
            self.deliverables_dir,
            d_id="deliverable.test-b~bbccddee",
            track="main",
            acceptance=_make_acceptance(
                command="false",
                # Prior probe ran long enough ago that this run is
                # due AND is not the first probe.
                last_probed_at="2026-05-20T00-00-00Z",
                interval_seconds=300,
            ),
        )
        cache = TickLocalProbeCache()
        # Inject a progress=True resolver.
        gp_probe_phase(
            "main", cache, root=self.root, now=1_900_000_000,
            progress_resolver=lambda m, n: True,
        )
        entries = cache.for_track("main")
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0][1].verdict, "unmet")
        self.assertTrue(entries[0][1].progress)
        self.assertEqual(entries[0][1].counter_case, "unmet-with-progress")

        emit = gp_bolt_on_emit_fire("main", cache, root=self.root)
        self.assertTrue(emit)
        kinds = _heartbeat_kinds_for_track(self.root, "main")
        self.assertIn(HEARTBEAT_PROBE_UNMET, kinds)
        self.assertIn(HEARTBEAT_PROBE_FIRE, kinds)

    def test_case_c_unmet_no_progress_below_threshold_emits_fire(self):
        """Case C — unmet + progress=False + counter below threshold."""
        _write_marker(
            self.deliverables_dir,
            d_id="deliverable.test-c~ccddeeff",
            track="main",
            acceptance=_make_acceptance(command="false", threshold=5, counter=0),
        )
        cache = TickLocalProbeCache()
        # progress_resolver=None → default progress=False.
        gp_probe_phase("main", cache, root=self.root, now=1_900_000_000)
        entries = cache.for_track("main")
        self.assertEqual(entries[0][1].counter_case, "unmet-no-progress-under-threshold")
        emit = gp_bolt_on_emit_fire("main", cache, root=self.root)
        self.assertTrue(emit)

    def test_case_d_unmet_no_progress_at_threshold_drifts(self):
        """Case D — counter reaches threshold → drift on disk +
        FR6 escalation file; bolt-on does NOT fire.

        Covers spec.acceptance-criteria FR5 (atomic drift transition
        across counter + lifecycle write) and FR6 (originator
        escalation). Specifically asserts:

          - cache record encodes the drift case + post-handler
            lifecycle.
          - the on-disk marker is now lifecycle=blocked-on-trigger
            with status=blocked-on-trigger, drift_at populated,
            blocked_at/blocked_reason populated.
          - the originator inbox contains exactly one escalation
            file named per FR6.1.
          - the bolt-on phase does NOT emit fire (DR5).
          - heartbeat carries gp-probe-drift, not gp-probe-fire.
        """
        d_id = "deliverable.test-d~ddeeff00"
        _write_marker(
            self.deliverables_dir,
            d_id=d_id,
            track="main",
            # counter starts at 4, threshold 5 → this probe pushes
            # counter to 5 → drift.
            acceptance=_make_acceptance(
                command="false",
                threshold=5,
                counter=4,
                last_probed_at="2026-05-20T00-00-00Z",
                interval_seconds=300,
            ),
        )
        cache = TickLocalProbeCache()
        gp_probe_phase("main", cache, root=self.root, now=1_900_000_000)
        entries = cache.for_track("main")
        self.assertEqual(entries[0][1].counter_case, "unmet-no-progress-at-threshold")
        self.assertEqual(entries[0][1].lifecycle_after, "blocked-on-trigger")

        emit = gp_bolt_on_emit_fire("main", cache, root=self.root)
        self.assertFalse(emit)

        kinds = _heartbeat_kinds_for_track(self.root, "main")
        self.assertIn(HEARTBEAT_PROBE_DRIFT, kinds)
        self.assertNotIn(HEARTBEAT_PROBE_FIRE, kinds)

        # FR5 atomic write — on-disk marker now blocked-on-trigger.
        from agent.runtime.deliverable.a_marker import load_marker
        post = load_marker(d_id)
        self.assertEqual(post.extras["lifecycle"], "blocked-on-trigger")
        self.assertEqual(post.status, "blocked-on-trigger")
        self.assertEqual(post.extras["blocked_reason"], "gp-drift")
        self.assertTrue(post.extras.get("blocked_at"))
        self.assertEqual(
            post.extras["blocked_at"],
            post.extras["acceptance"]["drift_at"],
        )
        # Counter is flushed at threshold (FR5 step 1).
        self.assertGreaterEqual(
            int(post.extras["acceptance"]["unmet_probe_counter"]),
            int(post.extras["acceptance"]["unmet_probe_threshold"]),
        )

        # FR6 escalation file present, FR6.1 filename, exactly one.
        inbox = self.root / "agent" / "runtime" / "tracks" / "originator" / "inbox"
        files = sorted(p.name for p in inbox.iterdir() if p.is_file())
        self.assertEqual(len(files), 1)
        drift_at = post.extras["acceptance"]["drift_at"]
        self.assertEqual(
            files[0],
            f"{drift_at}-gp-drift-{d_id}.md",
        )
        body = (inbox / files[0]).read_text(encoding="utf-8")
        self.assertIn("from: main", body)
        self.assertIn("to: originator", body)
        self.assertIn("kind: request", body)
        self.assertIn("5 / 5", body)

    def test_case_d_drift_is_idempotent_on_repeat_probe(self):
        """A second probe on an already-blocked deliverable MUST NOT
        run (it is excluded from S(track) iteration per INV-7) and
        MUST NOT emit a duplicate escalation file.

        We trigger the drift once, then re-fire gp_probe_phase. The
        inbox MUST still contain exactly one file; the marker MUST
        stay blocked-on-trigger; the cache MUST be empty (no
        iteration yielded the marker)."""
        d_id = "deliverable.test-d2~ddee0011"
        _write_marker(
            self.deliverables_dir,
            d_id=d_id,
            track="main",
            acceptance=_make_acceptance(
                command="false",
                threshold=5,
                counter=4,
                last_probed_at="2026-05-20T00-00-00Z",
                interval_seconds=300,
            ),
        )
        # First tick — drives the drift transition + escalation.
        cache1 = TickLocalProbeCache()
        gp_probe_phase("main", cache1, root=self.root, now=1_900_000_000)

        inbox = self.root / "agent" / "runtime" / "tracks" / "originator" / "inbox"
        first_files = sorted(p.name for p in inbox.iterdir() if p.is_file())
        self.assertEqual(len(first_files), 1)

        # Second tick — same wall-clock-ish moment; the marker is now
        # blocked-on-trigger so iteration MUST exclude it (INV-7).
        cache2 = TickLocalProbeCache()
        gp_probe_phase("main", cache2, root=self.root, now=1_900_000_300)
        self.assertEqual(cache2.for_track("main"), [])

        second_files = sorted(p.name for p in inbox.iterdir() if p.is_file())
        self.assertEqual(first_files, second_files)


# ----------------------------------------------------------------------
# CT7 — blocked-on-trigger exclusion
# ----------------------------------------------------------------------


class TestBlockedOnTriggerExclusion(unittest.TestCase):
    """CT7 — a deliverable in extras.lifecycle=blocked-on-trigger
    MUST NOT appear in S(track) iteration. No probe runs, no fire."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "agent" / "runtime" / "tracks" / "main").mkdir(parents=True)
        self.deliverables_dir = self.root / "agent" / "deliverables"
        self.deliverables_dir.mkdir(parents=True)
        from agent.runtime.deliverable import a_marker as _a_marker
        self._old = _a_marker.DELIVERABLES_DIR
        _a_marker.DELIVERABLES_DIR = self.deliverables_dir

    def tearDown(self):
        from agent.runtime.deliverable import a_marker as _a_marker
        _a_marker.DELIVERABLES_DIR = self._old
        self._tmp.cleanup()

    def test_blocked_on_trigger_excluded(self):
        """CT7 — rev-5 unblocked. Write a blocked-on-trigger marker
        through the validator and verify gp_probe_phase neither
        iterates it nor emits a probe heartbeat for it."""
        d_id = "deliverable.blocked-real~bbccddee"
        _write_marker(
            self.deliverables_dir,
            d_id=d_id,
            track="main",
            # rev-5: status MUST mirror lifecycle (DR7).
            status="blocked-on-trigger",
            lifecycle="blocked-on-trigger",
            acceptance=_make_acceptance(),
        )
        cache = TickLocalProbeCache()
        gp_probe_phase("main", cache, root=self.root, now=1_900_000_000)
        self.assertEqual(cache.for_track("main"), [])
        # No probe heartbeat for the blocked deliverable.
        kinds = _heartbeat_kinds_for_track(self.root, "main")
        self.assertNotIn(HEARTBEAT_PROBE_MET, kinds)
        self.assertNotIn(HEARTBEAT_PROBE_UNMET, kinds)
        self.assertNotIn(HEARTBEAT_PROBE_DRIFT, kinds)

    def test_blocked_on_trigger_iteration_predicate(self):
        """Functional test: even if a marker had lifecycle ==
        blocked-on-trigger on disk, the iteration predicate
        excludes it. After the lifecycle-gate hardening, the gate
        is `extras.lifecycle == "active"` and any non-"active"
        value (including blocked-on-trigger and invalid enum
        values) is excluded.
        """
        from agent.lib.gp_signal import _iter_active_scoped_with_acceptance
        # Write a marker on disk first with lifecycle=active (so
        # the validator accepts it), then post-edit the marker file
        # to set lifecycle=blocked-on-trigger. This simulates a
        # direct-edit bypass — exactly the failure mode the
        # hardened gate must catch.
        path = _write_marker(
            self.deliverables_dir,
            d_id="deliverable.blocked~aaaaaaaa",
            track="main",
            lifecycle="active",
            acceptance=_make_acceptance(),
        )
        text = path.read_text(encoding="utf-8")
        text = text.replace(
            "lifecycle: active",
            "lifecycle: blocked-on-trigger",
        )
        path.write_text(text, encoding="utf-8")

        out = list(_iter_active_scoped_with_acceptance(
            "main",
            deliverables_dir=self.deliverables_dir,
        ))
        self.assertEqual(out, [], "blocked-on-trigger must be excluded")


# ----------------------------------------------------------------------
# CT7b — lifecycle-gate hardening (probe iteration gated on
# extras.lifecycle == "active", not on status)
# ----------------------------------------------------------------------


class TestLifecycleGateHardening(unittest.TestCase):
    """Spec.goal-pursuit-signal#FR-PROBE-S(track): probe iteration
    is gated on `extras.lifecycle == "active"`. status agrees via
    DR7 sync under apply_transition, but the gate is lifecycle-
    sourced — so a direct-edit divergence between status and
    lifecycle is caught."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "agent" / "runtime" / "tracks" / "main").mkdir(parents=True)
        self.deliverables_dir = self.root / "agent" / "deliverables"
        self.deliverables_dir.mkdir(parents=True)
        from agent.runtime.deliverable import a_marker as _a_marker
        self._old = _a_marker.DELIVERABLES_DIR
        _a_marker.DELIVERABLES_DIR = self.deliverables_dir

    def tearDown(self):
        from agent.runtime.deliverable import a_marker as _a_marker
        _a_marker.DELIVERABLES_DIR = self._old
        self._tmp.cleanup()

    def test_active_lifecycle_is_yielded(self):
        """Positive case: extras.lifecycle == "active" → yielded."""
        from agent.lib.gp_signal import _iter_active_scoped_with_acceptance
        _write_marker(
            self.deliverables_dir,
            d_id="deliverable.alive~bbbbbbbb",
            track="main",
            lifecycle="active",
            acceptance=_make_acceptance(),
        )
        out = list(_iter_active_scoped_with_acceptance(
            "main",
            deliverables_dir=self.deliverables_dir,
        ))
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0].id, "deliverable.alive~bbbbbbbb")

    def test_status_active_but_lifecycle_not_active_excluded(self):
        """Negative case: status="active" but extras.lifecycle is
        anything other than "active" → NOT yielded. Covers both
        valid-enum non-active values (e.g. "closed") and invalid
        values introduced by direct-edit bypass (e.g. "abandoned")."""
        from agent.lib.gp_signal import _iter_active_scoped_with_acceptance
        # Write with lifecycle=active so validator accepts, then
        # post-edit to drift status from lifecycle.
        path_closed = _write_marker(
            self.deliverables_dir,
            d_id="deliverable.lifecycle-closed~cccccccc",
            track="main",
            lifecycle="active",
            acceptance=_make_acceptance(),
        )
        text = path_closed.read_text(encoding="utf-8")
        text = text.replace("lifecycle: active", "lifecycle: closed")
        path_closed.write_text(text, encoding="utf-8")

        path_invalid = _write_marker(
            self.deliverables_dir,
            d_id="deliverable.lifecycle-bogus~dddddddd",
            track="main",
            lifecycle="active",
            acceptance=_make_acceptance(),
        )
        text = path_invalid.read_text(encoding="utf-8")
        text = text.replace("lifecycle: active", "lifecycle: abandoned")
        path_invalid.write_text(text, encoding="utf-8")

        out = list(_iter_active_scoped_with_acceptance(
            "main",
            deliverables_dir=self.deliverables_dir,
        ))
        out_ids = [m.id for m in out]
        self.assertNotIn(
            "deliverable.lifecycle-closed~cccccccc", out_ids,
            "status=active + lifecycle=closed must be excluded",
        )
        self.assertNotIn(
            "deliverable.lifecycle-bogus~dddddddd", out_ids,
            "status=active + invalid lifecycle must be excluded",
        )


# ----------------------------------------------------------------------
# CT9 — phase ordering: cache write before cache read
# ----------------------------------------------------------------------


class TestPhaseOrdering(unittest.TestCase):
    """CT9 — gp_bolt_on_emit_fire over an EMPTY cache returns False
    (the negative subcase pins the ordering invariant). The positive
    subcase is covered by TestSignalEmission Case B above."""

    def test_empty_cache_no_fire(self):
        cache = TickLocalProbeCache()
        # Empty cache, any track.
        self.assertFalse(gp_bolt_on_emit_fire("main", cache, root=None))

    def test_cache_round_trip(self):
        # The cache contract: writer puts, reader reads same record.
        cache = TickLocalProbeCache()
        rec = ProbeCacheRecord(
            verdict="unmet",
            progress=True,
            counter_after=0,
            lifecycle_after="active",
            counter_case="unmet-with-progress",
        )
        cache.put("main", "deliverable.foo~12345678", rec)
        self.assertEqual(cache.get("main", "deliverable.foo~12345678"), rec)
        self.assertEqual(
            cache.for_track("main"),
            [("deliverable.foo~12345678", rec)],
        )
        # Wrong track returns empty.
        self.assertEqual(cache.for_track("trading"), [])


# ----------------------------------------------------------------------
# CT8 — read-mostly iteration (no non-S1gp-owned mutations)
# ----------------------------------------------------------------------


class TestReadMostlyIteration(unittest.TestCase):
    """CT8 — only S1gp-owned fields mutate; everything else stays
    byte-identical."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "agent" / "runtime" / "tracks" / "main").mkdir(parents=True)
        self.deliverables_dir = self.root / "agent" / "deliverables"
        self.deliverables_dir.mkdir(parents=True)
        from agent.runtime.deliverable import a_marker as _a_marker
        self._old = _a_marker.DELIVERABLES_DIR
        _a_marker.DELIVERABLES_DIR = self.deliverables_dir

    def tearDown(self):
        from agent.runtime.deliverable import a_marker as _a_marker
        _a_marker.DELIVERABLES_DIR = self._old
        self._tmp.cleanup()

    def test_non_probed_marker_byte_identical(self):
        # Probed marker: due now.
        _write_marker(
            self.deliverables_dir,
            d_id="deliverable.probed-x~aaaaaaaa",
            track="main",
            acceptance=_make_acceptance(command="false"),
        )
        # Non-probed marker: NOT due (last_probed_at very recent).
        not_due_path = _write_marker(
            self.deliverables_dir,
            d_id="deliverable.not-due-x~bbbbbbbb",
            track="main",
            acceptance=_make_acceptance(
                command="false",
                # Use ISO format the parser understands; last probed
                # 1s ago.
                last_probed_at="2099-12-31T23-59-59Z",
                interval_seconds=300,
            ),
        )
        before = not_due_path.read_bytes()
        cache = TickLocalProbeCache()
        # now well before 2099 → not-due marker isn't due.
        gp_probe_phase("main", cache, root=self.root, now=1_900_000_000)
        after = not_due_path.read_bytes()
        self.assertEqual(after, before)


if __name__ == "__main__":
    unittest.main()
