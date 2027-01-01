# @scry.bind impl~82043308 spec.deliverable~5af0b171
"""Module J — deliverable conformance suite.

This wake ships CTs that exercise the modules built so far
(A + B). Remaining CTs (CT4–CT7, CT-INV-1, CT-INV-3, CT-INV-4,
CT-INV-4-zero, CT-INV-6) will land alongside their target modules.

Run:

  uv run python -m unittest agent.runtime.deliverable.j_conformance

Covered this wake:

  CT1         — marker shape conformance        (FR1)
  CT2         — ID format conformance           (FR2)
  CT3         — lifecycle-transition conformance (FR3)
  CT-INV-2    — closed actuals immutability     (INV-2)
  CT-DR7      — status/lifecycle synchronization (DR7)
  CT-DR8      — tracks_woken count-and-set      (DR8)

Pending modules (and their CTs):

  CT4         — attribution precedence          (module C)
  CT5         — classification rule negative    (module I)
  CT6         — close-out flow                  (module G)
  CT7         — ambient rotation                (module D)
  CT-INV-1    — one-wake-one-deliverable        (module E)
  CT-INV-3    — ambient bucket M2 rejection     (module C)
  CT-INV-4(*) — large-drift requires drift_reason (module G)
  CT-INV-6    — wake-time ≤ wall-clock          (module G)
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from agent.runtime.deliverable.a_marker import (
    AMBIENT_ID_RE,
    DeliverableMarker,
    MarkerValidationError,
    SCOPED_ID_RE,
    load_marker,
    save_marker,
    sync_lifecycle_and_status,
    sync_tracks_woken,
    validate_id,
    validate_marker,
)
from agent.runtime.deliverable.b_lifecycle import (
    LifecycleTransitionError,
    PERMITTED_TRANSITIONS,
    apply_transition,
    check_immutable_when_closed,
    is_permitted,
    validate_transition,
)


# ------------------------------------------------------------------
# Test fixtures
# ------------------------------------------------------------------


def _make_scoped_draft() -> DeliverableMarker:
    """Build a minimally valid draft scoped deliverable."""
    return DeliverableMarker(
        id="deliverable.test-thing~12345678",
        summary="A test deliverable",
        status="draft",
        weight=0.5,
        tags=["topic:test"],
        rationale="for tests",
        applies="running tests",
        seeded_questions=["why test?"],
        extras={
            "shape": "scoped",
            "track": "main",
            "lifecycle": "draft",
            "opened_at": "2026-05-20T09:30:00Z",
            "estimate_cost_usd": 1.0,
            "estimate_wakes": 1,
            "estimate_wall_clock_hours": 1.0,
            "estimate_wake_time_hours": 0.5,
        },
    )


def _make_ambient() -> DeliverableMarker:
    return DeliverableMarker(
        id="deliverable.ambient.main.2026W21~abcdef01",
        summary="Ambient bucket for main, 2026W21",
        status="active",
        weight=0.3,
        tags=["topic:ambient"],
        rationale="bucket",
        applies="absorbing trivia",
        seeded_questions=["what landed here?"],
        extras={
            "shape": "ambient",
            "track": "main",
            "lifecycle": "active",
            "opened_at": "2026-05-18T00:00:00Z",
        },
    )


def _close_extras() -> dict:
    """The minimum set of actuals required to close a scoped deliverable."""
    return {
        "model": "claude-opus-4-7",
        "closed_at": "2026-05-20T11:00:00Z",
        "actual_cost_usd": 1.1,
        "actual_wakes": 1,
        "actual_wall_clock_hours": 1.5,
        "actual_wake_time_hours": 0.6,
        "actual_turns": 30,
        "actual_tokens_input": 10000,
        "actual_tokens_output": 2000,
        "actual_tracks_woken": 0,
        "actual_tracks_woken_set": "",
        "actual_external_calls": 0,
    }


# ------------------------------------------------------------------
# CT1 — marker shape conformance
# ------------------------------------------------------------------


class CT1MarkerShape(unittest.TestCase):
    def test_minimal_scoped_draft_is_valid(self):
        validate_marker(_make_scoped_draft())

    def test_minimal_ambient_is_valid(self):
        validate_marker(_make_ambient())

    def test_missing_core_field_rejected(self):
        m = _make_scoped_draft()
        m.summary = ""
        with self.assertRaises(MarkerValidationError):
            validate_marker(m)

    def test_missing_shape_extras_rejected(self):
        m = _make_scoped_draft()
        m.extras.pop("shape")
        with self.assertRaises(MarkerValidationError):
            validate_marker(m)

    def test_scoped_missing_estimate_rejected(self):
        m = _make_scoped_draft()
        m.extras.pop("estimate_cost_usd")
        with self.assertRaises(MarkerValidationError):
            validate_marker(m)

    def test_closed_without_actuals_rejected(self):
        m = _make_scoped_draft()
        m.extras["lifecycle"] = "closed"
        m.status = "closed"
        with self.assertRaises(MarkerValidationError):
            validate_marker(m)


# ------------------------------------------------------------------
# CT2 — ID format conformance
# ------------------------------------------------------------------


class CT2IdFormat(unittest.TestCase):
    def test_scoped_ids_accepted(self):
        validate_id("deliverable.foo~12345678", "scoped")
        validate_id("deliverable.foo-bar-baz~abcdef01", "scoped")
        validate_id("deliverable.x1-2-3~00000000", "scoped")

    def test_scoped_ids_rejected(self):
        bad = [
            "deliverable.Foo~12345678",     # uppercase
            "deliverable.foo~12345678X",    # bad hash char
            "deliverable.foo~1234567",      # short hash
            "design.foo~12345678",          # wrong kind
            "deliverable.foo_bar~12345678", # underscore
            "deliverable.~12345678",        # empty slug
        ]
        for b in bad:
            with self.subTest(id=b):
                with self.assertRaises(MarkerValidationError):
                    validate_id(b, "scoped")

    def test_ambient_ids_accepted(self):
        validate_id(
            "deliverable.ambient.main.2026W21~abcdef01", "ambient"
        )
        validate_id(
            "deliverable.ambient.rtai-worker.2026W01~00000000", "ambient"
        )

    def test_ambient_ids_rejected(self):
        bad = [
            "deliverable.ambient.main.2026-W21~abcdef01",  # dash in week
            "deliverable.ambient.main.2026w21~abcdef01",   # lowercase W
            "deliverable.main.2026W21~abcdef01",           # missing 'ambient'
            "deliverable.ambient.Main.2026W21~abcdef01",   # uppercase track
        ]
        for b in bad:
            with self.subTest(id=b):
                with self.assertRaises(MarkerValidationError):
                    validate_id(b, "ambient")


# ------------------------------------------------------------------
# CT3 — lifecycle-transition conformance
# ------------------------------------------------------------------


class CT3LifecycleTransitions(unittest.TestCase):
    def test_permitted_table_matches_spec(self):
        # Spec FR3 table — must match PERMITTED_TRANSITIONS exactly.
        # rev-5 added the four scoped blocked-on-trigger rows.
        expected = {
            (None,                  "draft",              "scoped"),
            ("draft",               "active",             "scoped"),
            ("active",              "closed",             "scoped"),
            ("draft",               "superseded",         "scoped"),
            ("active",              "superseded",         "scoped"),
            ("active",              "blocked-on-trigger", "scoped"),
            ("blocked-on-trigger",  "active",             "scoped"),
            ("blocked-on-trigger",  "closed",             "scoped"),
            ("blocked-on-trigger",  "superseded",         "scoped"),
            (None,     "active",     "ambient"),
            ("active", "closed",     "ambient"),
            ("active", "superseded", "ambient"),
        }
        self.assertEqual(PERMITTED_TRANSITIONS, frozenset(expected))

    def test_forbidden_transitions_rejected(self):
        forbidden = [
            ("closed", "active",     "scoped"),
            ("closed", "draft",      "scoped"),
            ("closed", "superseded", "scoped"),
            (None,     "active",     "scoped"),     # scoped MUST start in draft
            (None,     "closed",     "scoped"),
            ("draft",  "closed",     "scoped"),     # must pass active first
            (None,     "draft",      "ambient"),    # ambient MUST NOT pass through draft
        ]
        for fr, to, sh in forbidden:
            with self.subTest(transition=(fr, to, sh)):
                self.assertFalse(is_permitted(fr, to, sh))
                with self.assertRaises(LifecycleTransitionError):
                    validate_transition(fr, to, sh)

    def test_apply_transition_draft_to_active(self):
        m = _make_scoped_draft()
        m2 = apply_transition(m, to_lifecycle="active")
        self.assertEqual(m2.extras["lifecycle"], "active")
        self.assertEqual(m2.status, "active")

    def test_apply_transition_close_path(self):
        m = _make_scoped_draft()
        m_active = apply_transition(m, to_lifecycle="active")
        m_closed = apply_transition(
            m_active,
            to_lifecycle="closed",
            extras_updates=_close_extras(),
        )
        self.assertTrue(m_closed.is_closed)
        self.assertEqual(m_closed.status, "closed")
        self.assertEqual(m_closed.extras["lifecycle"], "closed")
        self.assertTrue(m_closed.extras["closed"])


# ------------------------------------------------------------------
# CT-INV-2 — closed actuals are immutable
# ------------------------------------------------------------------


class CTInv2ClosedImmutable(unittest.TestCase):
    def setUp(self):
        m = _make_scoped_draft()
        m = apply_transition(m, to_lifecycle="active")
        self.closed = apply_transition(
            m, to_lifecycle="closed", extras_updates=_close_extras()
        )

    def test_closed_cannot_transition_anywhere(self):
        for to in ("draft", "active", "superseded"):
            with self.subTest(to=to):
                with self.assertRaises(LifecycleTransitionError):
                    apply_transition(self.closed, to_lifecycle=to)

    def test_check_immutable_when_closed_passes_on_no_change(self):
        check_immutable_when_closed(self.closed, self.closed)

    def test_check_immutable_when_closed_blocks_actuals_change(self):
        # Build a deliberately tampered copy.
        tampered = DeliverableMarker(
            id=self.closed.id,
            summary=self.closed.summary,
            status=self.closed.status,
            weight=self.closed.weight,
            tags=self.closed.tags,
            rationale=self.closed.rationale,
            applies=self.closed.applies,
            seeded_questions=self.closed.seeded_questions,
            extras={**self.closed.extras, "actual_cost_usd": 99.99},
            other=self.closed.other,
        )
        with self.assertRaises(LifecycleTransitionError):
            check_immutable_when_closed(self.closed, tampered)


# ------------------------------------------------------------------
# CT-DR7 — status ⇔ extras.lifecycle synchronization
# ------------------------------------------------------------------


class CTDR7StatusLifecycleSync(unittest.TestCase):
    def test_sync_derives_lifecycle_from_status(self):
        s, lc = sync_lifecycle_and_status(status="active")
        self.assertEqual((s, lc), ("active", "active"))

    def test_sync_derives_status_from_lifecycle(self):
        s, lc = sync_lifecycle_and_status(lifecycle="closed")
        self.assertEqual((s, lc), ("closed", "closed"))

    def test_sync_detects_disagreement(self):
        with self.assertRaises(MarkerValidationError):
            sync_lifecycle_and_status(status="active", lifecycle="closed")

    def test_marker_with_mismatched_status_rejected(self):
        m = _make_scoped_draft()
        m.status = "active"   # marker.extras.lifecycle is still "draft"
        with self.assertRaises(MarkerValidationError):
            validate_marker(m)


# ------------------------------------------------------------------
# CT-DR8 — tracks_woken count and set consistency
# ------------------------------------------------------------------


class CTDR8TracksWoken(unittest.TestCase):
    def test_sync_empty(self):
        self.assertEqual(sync_tracks_woken([]), (0, ""))

    def test_sync_deduplicates_and_sorts(self):
        self.assertEqual(
            sync_tracks_woken(["b", "a", "b", "c"]),
            (3, "a,b,c"),
        )

    def test_marker_with_consistent_tracks_woken_passes(self):
        m = _make_scoped_draft()
        m = apply_transition(m, to_lifecycle="active")
        # Closing with non-zero tracks_woken.
        extras = _close_extras()
        extras["actual_tracks_woken"] = 2
        extras["actual_tracks_woken_set"] = "crimes-worker,rtai-payments"
        m = apply_transition(m, to_lifecycle="closed", extras_updates=extras)
        self.assertEqual(m.extras["actual_tracks_woken"], 2)

    def test_marker_with_inconsistent_tracks_woken_rejected(self):
        m = _make_scoped_draft()
        m = apply_transition(m, to_lifecycle="active")
        extras = _close_extras()
        extras["actual_tracks_woken"] = 2
        extras["actual_tracks_woken_set"] = "only-one"  # count says 2
        with self.assertRaises(MarkerValidationError):
            apply_transition(
                m, to_lifecycle="closed", extras_updates=extras
            )


# ------------------------------------------------------------------
# Marker I/O round-trip — sanity, not a spec CT
# ------------------------------------------------------------------


class MarkerIORoundtrip(unittest.TestCase):
    def test_save_then_load(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch(
                "agent.runtime.deliverable.a_marker.DELIVERABLES_DIR",
                Path(td),
            ):
                m = _make_scoped_draft()
                save_marker(m, minted=True)
                m2 = load_marker(m.id)
                self.assertEqual(m.id, m2.id)
                self.assertEqual(m.extras, m2.extras)
                self.assertEqual(m.summary, m2.summary)

    def test_save_refuses_unminted(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch(
                "agent.runtime.deliverable.a_marker.DELIVERABLES_DIR",
                Path(td),
            ):
                with self.assertRaises(MarkerValidationError):
                    save_marker(_make_scoped_draft())   # minted=False default


# ------------------------------------------------------------------
# Module F coverage — CT6 incremental ≡ aggregate (F-J boundary)
# ------------------------------------------------------------------


from datetime import datetime, timedelta, timezone  # noqa: E402

from agent.runtime.deliverable.f_actuals import (  # noqa: E402
    InMemoryLedger,
    WakeRecord,
    aggregate_actuals,
    incremental_apply,
)


def _utc(offset_hours: float) -> datetime:
    return datetime(2026, 5, 20, 0, 0, 0, tzinfo=timezone.utc) + timedelta(
        hours=offset_hours
    )


def _mk_wake(
    wake_id: str,
    track: str,
    start_h: float,
    dur_h: float,
    *,
    cost_usd: float = 1.0,
    turns: int = 5,
    in_tok: int = 1000,
    out_tok: int = 200,
    ext_calls: int = 0,
) -> WakeRecord:
    return WakeRecord(
        wake_id=wake_id,
        track=track,
        started_at=_utc(start_h),
        ended_at=_utc(start_h + dur_h),
        cost_usd=cost_usd,
        assistant_turns=turns,
        tokens_input=in_tok,
        tokens_output=out_tok,
        external_calls=ext_calls,
    )


class TestF_AggregateActualsBasic(unittest.TestCase):
    """FR6 step 1 — sums + wall-clock + DR8 tracks set."""

    def test_zero_ledger_returns_zero_actuals_with_wall_clock_only(self):
        ledger = InMemoryLedger()
        opened = _utc(0)
        closed = _utc(24)
        result = aggregate_actuals(
            "deliverable.x~aabbccdd",
            opened,
            closed,
            ledger=ledger,
        )
        self.assertEqual(result["actual_wakes"], 0)
        self.assertEqual(result["actual_cost_usd"], 0.0)
        self.assertEqual(result["actual_wake_time_hours"], 0.0)
        self.assertAlmostEqual(result["actual_wall_clock_hours"], 24.0)
        self.assertEqual(result["actual_tracks_woken"], 0)
        self.assertEqual(result["actual_tracks_woken_set"], "")

    def test_multi_track_multi_wake_aggregates_correctly(self):
        did = "deliverable.x~aabbccdd"
        ledger = InMemoryLedger()
        ledger.add(did, _mk_wake("w1", "main", 0, 1.0, cost_usd=2.0))
        ledger.add(did, _mk_wake("w2", "main", 2, 0.5, cost_usd=1.0))
        ledger.add(did, _mk_wake("w3", "architect", 4, 0.25, cost_usd=0.5))
        # An unrelated deliverable should not pollute.
        ledger.add(
            "deliverable.other~12345678",
            _mk_wake("w4", "trading", 6, 1.0, cost_usd=10.0),
        )

        result = aggregate_actuals(did, _utc(0), _utc(48), ledger=ledger)

        self.assertEqual(result["actual_wakes"], 3)
        self.assertAlmostEqual(result["actual_cost_usd"], 3.5)
        self.assertAlmostEqual(result["actual_wake_time_hours"], 1.75)
        self.assertAlmostEqual(result["actual_wall_clock_hours"], 48.0)
        # DR8 — both tracks named, sorted, deduplicated.
        self.assertEqual(result["actual_tracks_woken"], 2)
        self.assertEqual(
            result["actual_tracks_woken_set"], "architect,main"
        )

    def test_duplicate_track_dedupes_in_set(self):
        did = "deliverable.x~aabbccdd"
        ledger = InMemoryLedger()
        for i in range(5):
            ledger.add(did, _mk_wake(f"w{i}", "main", i, 0.1))
        result = aggregate_actuals(did, _utc(0), _utc(10), ledger=ledger)
        self.assertEqual(result["actual_wakes"], 5)
        self.assertEqual(result["actual_tracks_woken"], 1)
        self.assertEqual(result["actual_tracks_woken_set"], "main")


class TestF_IncrementalApplyEquivalence(unittest.TestCase):
    """CT6 — incremental_apply ≡ aggregate_actuals on the same set.

    This is the F-J boundary the decomposition calls out.
    """

    def _records(self) -> list[WakeRecord]:
        return [
            _mk_wake("w1", "main",      0,  1.0, cost_usd=2.0, turns=10,
                     in_tok=5000, out_tok=1500, ext_calls=2),
            _mk_wake("w2", "main",      2,  0.5, cost_usd=1.0, turns=5,
                     in_tok=2500, out_tok=400, ext_calls=0),
            _mk_wake("w3", "architect", 4,  0.25, cost_usd=0.5, turns=3,
                     in_tok=1200, out_tok=180, ext_calls=1),
            _mk_wake("w4", "scryspec",  6,  0.75, cost_usd=1.25, turns=7,
                     in_tok=3300, out_tok=600, ext_calls=0),
        ]

    def test_incremental_equals_aggregate(self):
        did = "deliverable.x~aabbccdd"
        records = self._records()
        opened, closed = _utc(0), _utc(24)

        ledger = InMemoryLedger()
        for r in records:
            ledger.add(did, r)
        agg = aggregate_actuals(did, opened, closed, ledger=ledger)

        # Build via incremental_apply, then set wall-clock at close.
        inc = None
        for r in records:
            inc = incremental_apply(did, r, current_actuals=inc)
        # Close-time: re-derive wall_clock from opened/closed.
        inc = incremental_apply(
            did, records[-1], current_actuals=inc,
            opened_at=opened, closed_at=closed,
        )
        # The close-time call doubled the last record — for the
        # equivalence test we instead do a single close-only set:
        inc = None
        for i, r in enumerate(records):
            kwargs = {}
            if i == len(records) - 1:
                kwargs["opened_at"] = opened
                kwargs["closed_at"] = closed
            inc = incremental_apply(did, r, current_actuals=inc, **kwargs)

        # Compare field-by-field; floats use almostEqual.
        for k in (
            "actual_wakes",
            "actual_turns",
            "actual_tokens_input",
            "actual_tokens_output",
            "actual_tracks_woken",
            "actual_tracks_woken_set",
            "actual_external_calls",
        ):
            self.assertEqual(agg[k], inc[k], f"field {k}")
        for k in (
            "actual_cost_usd",
            "actual_wake_time_hours",
            "actual_wall_clock_hours",
        ):
            self.assertAlmostEqual(
                agg[k], inc[k], places=9, msg=f"field {k}"
            )

    def test_incremental_order_independence(self):
        """Order of incremental application MUST not change the sum."""
        did = "deliverable.x~aabbccdd"
        records = self._records()
        opened, closed = _utc(0), _utc(24)

        inc_forward = None
        for r in records:
            inc_forward = incremental_apply(
                did, r, current_actuals=inc_forward
            )
        inc_reverse = None
        for r in reversed(records):
            inc_reverse = incremental_apply(
                did, r, current_actuals=inc_reverse
            )

        for k in (
            "actual_wakes",
            "actual_turns",
            "actual_tokens_input",
            "actual_tokens_output",
            "actual_tracks_woken",
            "actual_tracks_woken_set",
            "actual_external_calls",
        ):
            self.assertEqual(
                inc_forward[k], inc_reverse[k], f"field {k}"
            )
        for k in ("actual_cost_usd", "actual_wake_time_hours"):
            self.assertAlmostEqual(
                inc_forward[k], inc_reverse[k], places=9
            )


# ------------------------------------------------------------------
# Module C coverage — CT4 attribution precedence + INV-3
# ------------------------------------------------------------------


from agent.runtime.deliverable.c_attribution import (  # noqa: E402
    Attribution,
    AttributionError,
    resolve,
)


SCOPED_A = "deliverable.foo~aabbccdd"
SCOPED_B = "deliverable.bar~11223344"
AMBIENT_X = "deliverable.ambient.main.2026W21~55667788"


class TestC_AttributionPrecedence(unittest.TestCase):
    """FR4 + DR4 — M2 outranks M1 outranks M3 outranks ambient."""

    def test_m2_alone_resolves_to_m2(self):
        r = resolve(m2_citation=SCOPED_A)
        self.assertEqual(r, Attribution(SCOPED_A, "M2"))

    def test_m2_outranks_m1(self):
        r = resolve(m2_citation=SCOPED_A, m1_citation=SCOPED_B)
        self.assertEqual(r.mechanism, "M2")
        self.assertEqual(r.deliverable_id, SCOPED_A)

    def test_m1_resolves_when_m2_absent(self):
        r = resolve(m1_citation=SCOPED_B, m2_citation=None)
        self.assertEqual(r, Attribution(SCOPED_B, "M1"))

    def test_m1_may_cite_ambient(self):
        r = resolve(m1_citation=AMBIENT_X)
        self.assertEqual(r, Attribution(AMBIENT_X, "M1"))

    def test_ambient_fallback_when_all_absent(self):
        r = resolve(ambient_bucket_id=AMBIENT_X)
        self.assertEqual(r, Attribution(AMBIENT_X, "ambient"))

    def test_m3_only_when_m1_m2_absent(self):
        r = resolve(m3_id=SCOPED_A)
        self.assertEqual(r, Attribution(SCOPED_A, "M3"))
        # And it must not outrank M1.
        r2 = resolve(m1_citation=SCOPED_B, m3_id=SCOPED_A)
        self.assertEqual(r2.mechanism, "M1")

    def test_no_signal_raises(self):
        with self.assertRaises(AttributionError):
            resolve()


class TestC_INV3_AmbientNotCitableViaM2(unittest.TestCase):
    """INV-3 — M2 MUST NOT cite an ambient bucket."""

    def test_m2_citing_ambient_raises(self):
        with self.assertRaises(AttributionError) as ctx:
            resolve(m2_citation=AMBIENT_X)
        self.assertIn("INV-3", str(ctx.exception))


class TestC_FR2_IdShapeChecked(unittest.TestCase):
    """Bad ID shape is caught at the attribution boundary too."""

    def test_garbage_m2_raises(self):
        with self.assertRaises(AttributionError):
            resolve(m2_citation="not-an-id")

    def test_garbage_m1_raises(self):
        with self.assertRaises(AttributionError):
            resolve(m1_citation="also-not-an-id")


# ==================================================================
# Module D — ambient bucket manager (FR7, DR2) + CT7
# ==================================================================

from datetime import timezone as _tz
from agent.runtime.deliverable import d_ambient as _d
from agent.runtime.deliverable.d_ambient import (
    AmbientBucketError,
    AmbientCloser,
    create_ambient,
    find_active_ambient,
    get_or_create_ambient,
    iso_week_label,
    iso_week_start,
)


def _mint_hash(seed: list) -> "_d.IdMinter":
    """Build a deterministic IdMinter for tests.

    Each call pops a value off *seed* and returns it as the hash.
    The test author seeds the order of expected mints so failures
    surface as "you asked to mint when I didn't expect" or as a
    misordering, not as a flaky hash collision.
    """

    def _mint(slug_prefix: str) -> str:
        if not seed:
            raise AssertionError(
                f"unexpected mint request for slug {slug_prefix!r}"
            )
        return seed.pop(0)

    return _mint


def _stub_close_ambient_marker(deliverable_id: str, closed_at: datetime) -> None:
    """Test-side helper: populate at-close FR1 fields for an ambient bucket.

    Real G will derive these from F (actuals aggregator); for tests
    we only need the marker to validate as a *closed* ambient bucket
    so subsequent find_active_ambient calls correctly skip it.
    """
    marker = load_marker(deliverable_id)
    marker.extras["lifecycle"] = "closed"
    marker.status = "closed"
    marker.extras["closed"] = True
    marker.extras["closed_at"] = closed_at.strftime("%Y-%m-%dT%H:%M:%SZ")
    # At-close required extras (FR1). Zero values are valid; G's real
    # implementation fills these from the wake_cost ledger.
    marker.extras.setdefault("model", "test-stub")
    marker.extras.setdefault("actual_cost_usd", 0.0)
    marker.extras.setdefault("actual_wakes", 0)
    marker.extras.setdefault("actual_wall_clock_hours", 0.0)
    marker.extras.setdefault("actual_wake_time_hours", 0.0)
    marker.extras.setdefault("actual_turns", 0)
    marker.extras.setdefault("actual_tokens_input", 0)
    marker.extras.setdefault("actual_tokens_output", 0)
    marker.extras.setdefault("actual_tracks_woken", 0)
    marker.extras.setdefault("actual_tracks_woken_set", "")
    marker.extras.setdefault("actual_external_calls", 0)
    save_marker(marker, minted=True)


class _CapturingCloser:
    """Record close_ambient calls; the in-test stand-in for G."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, datetime]] = []

    def close_ambient(self, deliverable_id: str, closed_at: datetime) -> None:
        self.calls.append((deliverable_id, closed_at))
        _stub_close_ambient_marker(deliverable_id, closed_at)


class _AmbientFSTestCase(unittest.TestCase):
    """Base that redirects DELIVERABLES_DIR to a tmpdir for the test."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self._tmp_path = Path(self._tmp.name)
        self._patches = [
            mock.patch(
                "agent.runtime.deliverable.a_marker.DELIVERABLES_DIR",
                self._tmp_path,
            ),
            mock.patch(
                "agent.runtime.deliverable.d_ambient.DELIVERABLES_DIR",
                self._tmp_path,
            ),
        ]
        for p in self._patches:
            p.start()
            self.addCleanup(p.stop)


class TestD_IsoWeek(unittest.TestCase):
    """Pure ISO-week helpers."""

    def test_iso_week_label_basic(self):
        # 2026-05-18 is Monday of ISO week 2026W21.
        dt = datetime(2026, 5, 18, 0, 1, 0, tzinfo=_tz.utc)
        self.assertEqual(iso_week_label(dt), "2026W21")

    def test_iso_week_label_sunday_belongs_to_same_week(self):
        # 2026-05-17 is Sunday — last day of ISO week 2026W20.
        dt = datetime(2026, 5, 17, 23, 59, 59, tzinfo=_tz.utc)
        self.assertEqual(iso_week_label(dt), "2026W20")

    def test_iso_week_start_returns_monday_midnight(self):
        # Any instant in ISO week 2026W21 yields 2026-05-18 00:00 UTC.
        mid_week = datetime(2026, 5, 20, 14, 30, tzinfo=_tz.utc)
        start = iso_week_start(mid_week)
        self.assertEqual(
            start,
            datetime(2026, 5, 18, 0, 0, 0, tzinfo=_tz.utc),
        )

    def test_naive_datetime_rejected(self):
        with self.assertRaises(ValueError):
            iso_week_label(datetime(2026, 5, 18))

    def test_non_utc_datetime_rejected(self):
        offset = timezone(timedelta(hours=-7))
        with self.assertRaises(ValueError):
            iso_week_label(datetime(2026, 5, 18, tzinfo=offset))


class TestD_CreateAmbient(_AmbientFSTestCase):
    """Bucket creation surface."""

    def test_create_persists_marker(self):
        opened = datetime(2026, 5, 18, 0, 5, tzinfo=_tz.utc)
        marker = create_ambient(
            track="foo",
            iso_week="2026W21",
            mint_id=_mint_hash(["aaaa1111"]),
            opened_at=opened,
        )
        self.assertEqual(
            marker.id, "deliverable.ambient.foo.2026W21~aaaa1111"
        )
        self.assertEqual(marker.extras["shape"], "ambient")
        self.assertEqual(marker.extras["track"], "foo")
        self.assertEqual(marker.extras["lifecycle"], "active")
        self.assertEqual(marker.extras["opened_at"], "2026-05-18T00:05:00Z")

        # Persisted on disk and reloads cleanly.
        reloaded = load_marker(marker.id)
        self.assertEqual(reloaded.id, marker.id)
        self.assertEqual(reloaded.extras, marker.extras)

    def test_bad_mint_hash_rejected(self):
        with self.assertRaises(AmbientBucketError):
            create_ambient(
                track="foo",
                iso_week="2026W21",
                mint_id=_mint_hash(["NOT-HEX!"]),
                opened_at=datetime(2026, 5, 18, tzinfo=_tz.utc),
            )

    def test_id_must_match_ambient_regex(self):
        # Track must be slug-safe; bad track surfaces via regex fail.
        with self.assertRaises(AmbientBucketError):
            create_ambient(
                track="BAD_TRACK",  # underscores + caps illegal
                iso_week="2026W21",
                mint_id=_mint_hash(["aaaa1111"]),
                opened_at=datetime(2026, 5, 18, tzinfo=_tz.utc),
            )


class TestD_FindActiveAmbient(_AmbientFSTestCase):
    """Disk scan for active buckets per track."""

    def test_returns_none_for_no_match(self):
        self.assertIsNone(find_active_ambient("foo"))

    def test_finds_one_active(self):
        create_ambient(
            track="foo",
            iso_week="2026W21",
            mint_id=_mint_hash(["bbbb2222"]),
            opened_at=datetime(2026, 5, 18, tzinfo=_tz.utc),
        )
        found = find_active_ambient("foo")
        self.assertIsNotNone(found)
        self.assertEqual(found.id, "deliverable.ambient.foo.2026W21~bbbb2222")

    def test_ignores_other_tracks(self):
        create_ambient(
            track="foo",
            iso_week="2026W21",
            mint_id=_mint_hash(["cccc3333"]),
            opened_at=datetime(2026, 5, 18, tzinfo=_tz.utc),
        )
        create_ambient(
            track="bar",
            iso_week="2026W21",
            mint_id=_mint_hash(["dddd4444"]),
            opened_at=datetime(2026, 5, 18, tzinfo=_tz.utc),
        )
        self.assertEqual(
            find_active_ambient("foo").id,
            "deliverable.ambient.foo.2026W21~cccc3333",
        )
        self.assertEqual(
            find_active_ambient("bar").id,
            "deliverable.ambient.bar.2026W21~dddd4444",
        )

    def test_ignores_closed_buckets(self):
        create_ambient(
            track="foo",
            iso_week="2026W20",
            mint_id=_mint_hash(["eeee5555"]),
            opened_at=datetime(2026, 5, 11, tzinfo=_tz.utc),
        )
        # Simulate G having closed it.
        _stub_close_ambient_marker(
            "deliverable.ambient.foo.2026W20~eeee5555",
            datetime(2026, 5, 18, 0, 0, tzinfo=_tz.utc),
        )
        self.assertIsNone(find_active_ambient("foo"))

    def test_two_active_for_same_track_is_corruption(self):
        # DR2 violation — both active.
        create_ambient(
            track="foo",
            iso_week="2026W20",
            mint_id=_mint_hash(["ffff6666"]),
            opened_at=datetime(2026, 5, 11, tzinfo=_tz.utc),
        )
        create_ambient(
            track="foo",
            iso_week="2026W21",
            mint_id=_mint_hash(["7777aaaa"]),
            opened_at=datetime(2026, 5, 18, tzinfo=_tz.utc),
        )
        with self.assertRaises(AmbientBucketError):
            find_active_ambient("foo")


class TestD_CT7_AmbientRotation(_AmbientFSTestCase):
    """CT7 — ambient rotation at the ISO-week boundary."""

    def test_no_bucket_creates_new(self):
        closer = _CapturingCloser()
        now = datetime(2026, 5, 18, 0, 1, tzinfo=_tz.utc)  # 2026W21
        deliverable_id = get_or_create_ambient(
            "foo",
            now,
            mint_id=_mint_hash(["aaaabbbb"]),
            closer=closer,
        )
        self.assertEqual(
            deliverable_id, "deliverable.ambient.foo.2026W21~aaaabbbb"
        )
        # No rotation, so no close call.
        self.assertEqual(closer.calls, [])

    def test_existing_bucket_current_week_reused(self):
        closer = _CapturingCloser()
        # Seed an active bucket directly.
        create_ambient(
            track="foo",
            iso_week="2026W21",
            mint_id=_mint_hash(["11112222"]),
            opened_at=datetime(2026, 5, 18, tzinfo=_tz.utc),
        )
        # Another wake later the same week.
        same_week = datetime(2026, 5, 20, 14, 0, tzinfo=_tz.utc)
        deliverable_id = get_or_create_ambient(
            "foo",
            same_week,
            mint_id=_mint_hash([]),  # asserts no mint requested
            closer=closer,
        )
        self.assertEqual(
            deliverable_id, "deliverable.ambient.foo.2026W21~11112222"
        )
        self.assertEqual(closer.calls, [])

    def test_ct7_rotation_closes_old_creates_new(self):
        # The literal CT7 scenario.
        closer = _CapturingCloser()
        # Seed 2026W20 bucket as active.
        create_ambient(
            track="foo",
            iso_week="2026W20",
            mint_id=_mint_hash(["20002020"]),
            opened_at=datetime(2026, 5, 11, tzinfo=_tz.utc),
        )
        # Wake at first instant of 2026W21 (Monday 00:01).
        rotation_now = datetime(
            2026, 5, 18, 0, 1, 0, tzinfo=_tz.utc
        )
        new_id = get_or_create_ambient(
            "foo",
            rotation_now,
            mint_id=_mint_hash(["21112121"]),
            closer=closer,
        )

        # New bucket created for 2026W21.
        self.assertEqual(
            new_id, "deliverable.ambient.foo.2026W21~21112121"
        )

        # Old bucket was handed to G's closer exactly once.
        self.assertEqual(len(closer.calls), 1)
        closed_id, closed_at = closer.calls[0]
        self.assertEqual(closed_id, "deliverable.ambient.foo.2026W20~20002020")
        self.assertEqual(closed_at, rotation_now)

        # And immediately after, the next wake on the same track in
        # the same week MUST reuse 2026W21 without creating another.
        new_id_again = get_or_create_ambient(
            "foo",
            datetime(2026, 5, 19, 9, 0, tzinfo=_tz.utc),
            mint_id=_mint_hash([]),  # no mint expected
            closer=closer,
        )
        self.assertEqual(new_id_again, new_id)
        self.assertEqual(len(closer.calls), 1)  # no second close

    def test_naive_datetime_rejected(self):
        closer = _CapturingCloser()
        with self.assertRaises(ValueError):
            get_or_create_ambient(
                "foo",
                datetime(2026, 5, 18),
                mint_id=_mint_hash(["aaaabbbb"]),
                closer=closer,
            )


# ==================================================================
# Module H — corpus publisher adapter (FR6 step 6, DR6)
# ==================================================================

from agent.runtime.deliverable.h_publisher import (
    InMemoryCorpusPublisher,
    NoopCorpusPublisher,
    PUBLISHED_AT_KEY,
    PublishError,
    publish_with_retry,
)


def _make_close_ready_scoped() -> DeliverableMarker:
    """A scoped marker in `closed` lifecycle ready for publish."""
    marker = _make_scoped_draft()
    marker.status = "closed"
    marker.extras["lifecycle"] = "closed"
    marker.extras.update(_close_extras())
    return marker


class TestH_PublishHappyPath(unittest.TestCase):
    """FR6 step 6 — successful publish stamps published_at."""

    def test_in_memory_publisher_records_and_stamps(self):
        marker = _make_close_ready_scoped()
        publisher = InMemoryCorpusPublisher()
        outcome = publish_with_retry(marker, publisher, persist=False)
        self.assertFalse(outcome.failed)
        self.assertFalse(outcome.skipped)
        self.assertIsNotNone(outcome.published_at)
        self.assertIn(PUBLISHED_AT_KEY, marker.extras)
        self.assertEqual(len(publisher.published), 1)
        self.assertEqual(publisher.published[0].id, marker.id)

    def test_noop_publisher_still_stamps_sentinel(self):
        marker = _make_close_ready_scoped()
        outcome = publish_with_retry(
            marker, NoopCorpusPublisher(), persist=False,
        )
        self.assertFalse(outcome.failed)
        self.assertFalse(outcome.skipped)
        self.assertIn(PUBLISHED_AT_KEY, marker.extras)


class TestH_DR6_PublishFailureNonBlocking(unittest.TestCase):
    """DR6 — publish failure MUST NOT modify the marker."""

    def test_in_memory_fail_next_returns_failed_no_stamp(self):
        marker = _make_close_ready_scoped()
        publisher = InMemoryCorpusPublisher(fail_next=True)
        outcome = publish_with_retry(marker, publisher, persist=False)
        self.assertTrue(outcome.failed)
        self.assertIsInstance(outcome.error, PublishError)
        self.assertNotIn(PUBLISHED_AT_KEY, marker.extras)
        self.assertEqual(publisher.published, [])

    def test_arbitrary_exception_is_caught(self):
        class _Broken:
            def publish(self, marker):
                raise RuntimeError("upstream D1 unreachable")

        marker = _make_close_ready_scoped()
        outcome = publish_with_retry(marker, _Broken(), persist=False)
        self.assertTrue(outcome.failed)
        self.assertIsInstance(outcome.error, RuntimeError)
        self.assertNotIn(PUBLISHED_AT_KEY, marker.extras)


class TestH_RetrySentinel(unittest.TestCase):
    """Sentinel makes retry idempotent."""

    def test_already_published_returns_skipped(self):
        marker = _make_close_ready_scoped()
        marker.extras[PUBLISHED_AT_KEY] = "2026-05-20T09:00:00Z"
        publisher = InMemoryCorpusPublisher()
        outcome = publish_with_retry(marker, publisher, persist=False)
        self.assertTrue(outcome.skipped)
        self.assertEqual(
            outcome.published_at, "2026-05-20T09:00:00Z"
        )
        self.assertEqual(publisher.published, [])

    def test_failure_then_success_stamps_on_second_attempt(self):
        marker = _make_close_ready_scoped()
        publisher = InMemoryCorpusPublisher(fail_next=True)
        first = publish_with_retry(marker, publisher, persist=False)
        self.assertTrue(first.failed)
        # fail_next has cleared itself after firing.
        second = publish_with_retry(marker, publisher, persist=False)
        self.assertFalse(second.failed)
        self.assertIn(PUBLISHED_AT_KEY, marker.extras)
        self.assertEqual(len(publisher.published), 1)


# ==================================================================
# Module G — close-out flow
# ==================================================================


from agent.runtime.deliverable.g_closeout import (  # noqa: E402
    CloseOutError,
    CloseOutcome,
    DriftReasonRequiredError,
    DriftSummary,
    WakeTimeExceedsWallClockError,
    ZERO_ESTIMATE_REASON,
    close_ambient,
    close_scoped,
    compute_drift,
)


def _make_active_scoped(
    *,
    estimate_cost_usd: float = 1.0,
    estimate_wakes: int = 1,
    estimate_wall_clock_hours: float = 1.0,
    estimate_wake_time_hours: float = 0.5,
    opened_at: str = "2026-05-20T00:00:00Z",
) -> DeliverableMarker:
    """A scoped marker in `active` lifecycle, ready for close_scoped()."""
    return DeliverableMarker(
        id="deliverable.close-test~12345678",
        summary="A close-flow test deliverable",
        status="active",
        weight=0.5,
        tags=["topic:test"],
        rationale="for tests",
        applies="running close-out tests",
        seeded_questions=["how does close work?"],
        extras={
            "shape": "scoped",
            "track": "main",
            "lifecycle": "active",
            "opened_at": opened_at,
            "estimate_cost_usd": estimate_cost_usd,
            "estimate_wakes": estimate_wakes,
            "estimate_wall_clock_hours": estimate_wall_clock_hours,
            "estimate_wake_time_hours": estimate_wake_time_hours,
        },
    )


def _make_active_ambient() -> DeliverableMarker:
    """An ambient marker in `active` lifecycle, ready for close_ambient()."""
    return DeliverableMarker(
        id="deliverable.ambient.main.2026W21~abcdef01",
        summary="Ambient bucket for main, 2026W21",
        status="active",
        weight=0.3,
        tags=["topic:ambient"],
        rationale="bucket",
        applies="absorbing trivia",
        seeded_questions=["what landed here?"],
        extras={
            "shape": "ambient",
            "track": "main",
            "lifecycle": "active",
            "opened_at": "2026-05-18T00:00:00Z",
        },
    )


class TestG_ComputeDrift(unittest.TestCase):
    """FR6 step 2 — drift computation, including zero-estimate path."""

    def test_drift_from_balanced_estimate(self):
        actuals = {
            "actual_cost_usd": 1.10,
            "actual_wakes": 1,
            "actual_wall_clock_hours": 1.05,
            "actual_wake_time_hours": 0.52,
        }
        extras = {
            "estimate_cost_usd": 1.00,
            "estimate_wakes": 1,
            "estimate_wall_clock_hours": 1.00,
            "estimate_wake_time_hours": 0.50,
        }
        s = compute_drift(actuals, extras)
        self.assertAlmostEqual(s.fields["drift_cost_usd_pct"], 0.10)
        self.assertAlmostEqual(s.fields["drift_wakes_pct"], 0.0)
        self.assertAlmostEqual(s.fields["drift_wall_clock_pct"], 0.05)
        self.assertAlmostEqual(s.fields["drift_wake_time_pct"], 0.04)
        self.assertFalse(s.requires_reason)
        self.assertEqual(s.zero_estimate_dims, ())
        self.assertEqual(s.large_drift_dims, ())

    def test_large_positive_drift_flags_axis(self):
        actuals = {
            "actual_cost_usd": 2.0,
            "actual_wakes": 1,
            "actual_wall_clock_hours": 1.0,
            "actual_wake_time_hours": 0.5,
        }
        extras = {
            "estimate_cost_usd": 1.0,
            "estimate_wakes": 1,
            "estimate_wall_clock_hours": 1.0,
            "estimate_wake_time_hours": 0.5,
        }
        s = compute_drift(actuals, extras)
        # 100% overrun on cost — well past 25%.
        self.assertIn("drift_cost_usd_pct", s.large_drift_dims)
        self.assertTrue(s.requires_reason)

    def test_large_negative_drift_flags_axis(self):
        # Underrun also fires INV-4 — absolute value matters.
        actuals = {
            "actual_cost_usd": 0.5,
            "actual_wakes": 1,
            "actual_wall_clock_hours": 1.0,
            "actual_wake_time_hours": 0.5,
        }
        extras = {
            "estimate_cost_usd": 1.0,
            "estimate_wakes": 1,
            "estimate_wall_clock_hours": 1.0,
            "estimate_wake_time_hours": 0.5,
        }
        s = compute_drift(actuals, extras)
        self.assertIn("drift_cost_usd_pct", s.large_drift_dims)

    def test_exactly_25_pct_drift_is_not_large(self):
        # The spec is strict: |drift| > 0.25 fires. Equal does not.
        actuals = {
            "actual_cost_usd": 1.25,
            "actual_wakes": 1,
            "actual_wall_clock_hours": 1.0,
            "actual_wake_time_hours": 0.5,
        }
        extras = {
            "estimate_cost_usd": 1.0,
            "estimate_wakes": 1,
            "estimate_wall_clock_hours": 1.0,
            "estimate_wake_time_hours": 0.5,
        }
        s = compute_drift(actuals, extras)
        self.assertEqual(s.large_drift_dims, ())
        self.assertFalse(s.requires_reason)

    def test_zero_estimate_elides_field_and_flags_dim(self):
        # Zero estimate on cost → no drift_cost_usd_pct field,
        # but zero_estimate_dims records it.
        actuals = {
            "actual_cost_usd": 1.0,
            "actual_wakes": 1,
            "actual_wall_clock_hours": 1.0,
            "actual_wake_time_hours": 0.5,
        }
        extras = {
            "estimate_cost_usd": 0.0,
            "estimate_wakes": 1,
            "estimate_wall_clock_hours": 1.0,
            "estimate_wake_time_hours": 0.5,
        }
        s = compute_drift(actuals, extras)
        self.assertNotIn("drift_cost_usd_pct", s.fields)
        self.assertIn("drift_cost_usd_pct", s.zero_estimate_dims)
        self.assertTrue(s.requires_reason)


class TestG_CloseScopedHappyPath(unittest.TestCase):
    """FR6 happy path — scoped close writes actuals, drift, lifecycle."""

    def _ledger_one_wake_balanced(
        self, deliverable_id: str
    ) -> InMemoryLedger:
        ledger = InMemoryLedger()
        # One wake: 1 hour wake time, $1 cost, within wall clock.
        ledger.add(
            deliverable_id,
            _mk_wake("w1", "main", 0.0, 0.5, cost_usd=1.0),
        )
        return ledger

    def test_close_writes_lifecycle_status_and_actuals(self):
        marker = _make_active_scoped()
        ledger = self._ledger_one_wake_balanced(marker.id)
        closed_at = datetime(
            2026, 5, 20, 1, 0, 0, tzinfo=timezone.utc
        )
        # Within the balanced estimate — no INV-4 trigger.
        outcome = close_scoped(
            marker,
            closed_at=closed_at,
            ledger=ledger,
            publish=False,
            persist=False,
        )
        self.assertIsInstance(outcome, CloseOutcome)
        self.assertEqual(outcome.marker.status, "closed")
        self.assertEqual(outcome.marker.extras["lifecycle"], "closed")
        self.assertTrue(outcome.marker.extras["closed"])
        self.assertEqual(
            outcome.marker.extras["closed_at"], "2026-05-20T01:00:00Z"
        )
        self.assertEqual(outcome.marker.extras["actual_wakes"], 1)
        self.assertAlmostEqual(
            outcome.marker.extras["actual_cost_usd"], 1.0
        )
        # 1h elapsed wall clock.
        self.assertAlmostEqual(
            outcome.marker.extras["actual_wall_clock_hours"], 1.0
        )
        # Drift fields present, all within threshold.
        self.assertIn("drift_cost_usd_pct", outcome.marker.extras)
        self.assertNotIn("drift_reason", outcome.marker.extras)

    def test_close_calls_publisher_and_stamps_published_at(self):
        marker = _make_active_scoped()
        ledger = self._ledger_one_wake_balanced(marker.id)
        publisher = InMemoryCorpusPublisher()
        outcome = close_scoped(
            marker,
            closed_at=datetime(
                2026, 5, 20, 1, 0, 0, tzinfo=timezone.utc
            ),
            ledger=ledger,
            publisher=publisher,
            publish=True,
            persist=False,
        )
        self.assertIsNotNone(outcome.publish_outcome)
        self.assertFalse(outcome.publish_outcome.failed)
        self.assertFalse(outcome.publish_outcome.skipped)
        self.assertIn(PUBLISHED_AT_KEY, outcome.marker.extras)
        self.assertEqual(len(publisher.published), 1)
        self.assertEqual(publisher.published[0].id, marker.id)


class TestG_CT_INV4_DriftReason(unittest.TestCase):
    """CT-INV-4 — large-drift requires drift_reason."""

    def test_large_drift_without_reason_raises(self):
        marker = _make_active_scoped(estimate_cost_usd=0.1)
        # Actual cost $1 on a $0.1 estimate → 9.0 drift, fires INV-4.
        ledger = InMemoryLedger()
        ledger.add(
            marker.id,
            _mk_wake("w1", "main", 0.0, 0.5, cost_usd=1.0),
        )
        with self.assertRaises(DriftReasonRequiredError):
            close_scoped(
                marker,
                closed_at=datetime(
                    2026, 5, 20, 1, 0, 0, tzinfo=timezone.utc
                ),
                ledger=ledger,
                publish=False,
                persist=False,
            )

    def test_large_drift_with_reason_succeeds(self):
        marker = _make_active_scoped(estimate_cost_usd=0.1)
        ledger = InMemoryLedger()
        ledger.add(
            marker.id,
            _mk_wake("w1", "main", 0.0, 0.5, cost_usd=1.0),
        )
        outcome = close_scoped(
            marker,
            closed_at=datetime(
                2026, 5, 20, 1, 0, 0, tzinfo=timezone.utc
            ),
            ledger=ledger,
            drift_reason="estimate was too optimistic",
            publish=False,
            persist=False,
        )
        self.assertEqual(
            outcome.marker.extras["drift_reason"],
            "estimate was too optimistic",
        )


class TestG_CT_INV4_ZeroEstimate(unittest.TestCase):
    """CT-INV-4 zero-estimate path."""

    def test_zero_estimate_no_reason_uses_canonical(self):
        # estimate_cost_usd=0 triggers zero-estimate path; no large
        # drift on other axes → canonical reason allowed.
        marker = _make_active_scoped(estimate_cost_usd=0.0)
        ledger = InMemoryLedger()
        # Keep other axes within threshold.
        ledger.add(
            marker.id,
            _mk_wake(
                "w1",
                "main",
                0.0,
                0.5,
                cost_usd=0.0,  # match the zero estimate on cost axis
            ),
        )
        outcome = close_scoped(
            marker,
            closed_at=datetime(
                2026, 5, 20, 1, 0, 0, tzinfo=timezone.utc
            ),
            ledger=ledger,
            publish=False,
            persist=False,
        )
        self.assertEqual(
            outcome.marker.extras["drift_reason"], ZERO_ESTIMATE_REASON
        )
        # Cost axis omitted from drift fields.
        self.assertNotIn(
            "drift_cost_usd_pct", outcome.marker.extras
        )

    def test_zero_estimate_with_caller_reason_wins(self):
        marker = _make_active_scoped(estimate_cost_usd=0.0)
        ledger = InMemoryLedger()
        ledger.add(
            marker.id,
            _mk_wake("w1", "main", 0.0, 0.5, cost_usd=0.0),
        )
        outcome = close_scoped(
            marker,
            closed_at=datetime(
                2026, 5, 20, 1, 0, 0, tzinfo=timezone.utc
            ),
            ledger=ledger,
            drift_reason="cost axis never estimated; scope-first delivery",
            publish=False,
            persist=False,
        )
        self.assertEqual(
            outcome.marker.extras["drift_reason"],
            "cost axis never estimated; scope-first delivery",
        )

    def test_zero_estimate_combined_with_large_drift_demands_reason(self):
        # Zero on cost AND a large drift on wakes axis. Caller MUST
        # provide reason — canonical "zero estimate" cannot be
        # auto-applied because actual large drift is present too.
        marker = _make_active_scoped(
            estimate_cost_usd=0.0,
            estimate_wakes=1,
        )
        ledger = InMemoryLedger()
        # 4 wakes against a 1-wake estimate → 3.0 drift on wakes.
        for i in range(4):
            ledger.add(
                marker.id,
                _mk_wake(
                    f"w{i}", "main", float(i) * 0.1, 0.05, cost_usd=0.0
                ),
            )
        with self.assertRaises(DriftReasonRequiredError):
            close_scoped(
                marker,
                closed_at=datetime(
                    2026, 5, 20, 1, 0, 0, tzinfo=timezone.utc
                ),
                ledger=ledger,
                publish=False,
                persist=False,
            )


class TestG_CT_INV6_WakeTimeBound(unittest.TestCase):
    """CT-INV-6 — actual_wake_time_hours > actual_wall_clock_hours blocks."""

    def test_violation_raises(self):
        marker = _make_active_scoped(
            estimate_wake_time_hours=10.0,
        )
        ledger = InMemoryLedger()
        # 5h wake time on a 1h wall-clock window → INV-6 violation.
        ledger.add(
            marker.id,
            _mk_wake("w1", "main", 0.0, 5.0, cost_usd=1.0),
        )
        with self.assertRaises(WakeTimeExceedsWallClockError):
            close_scoped(
                marker,
                closed_at=datetime(
                    2026, 5, 20, 1, 0, 0, tzinfo=timezone.utc
                ),
                ledger=ledger,
                # large drift IS present (5h vs 10h is 0.5 drift) so
                # drift_reason is required — supply it so the INV-6
                # branch is the only blocker.
                drift_reason="wake time exceeded estimate",
                publish=False,
                persist=False,
            )


class TestG_DR6_PublishFailureNonBlocking(unittest.TestCase):
    """DR6 — publish failure MUST NOT roll back the close."""

    def test_publish_failure_returns_failed_outcome_marker_still_closed(self):
        marker = _make_active_scoped()
        ledger = InMemoryLedger()
        ledger.add(
            marker.id,
            _mk_wake("w1", "main", 0.0, 0.5, cost_usd=1.0),
        )
        publisher = InMemoryCorpusPublisher(fail_next=True)
        outcome = close_scoped(
            marker,
            closed_at=datetime(
                2026, 5, 20, 1, 0, 0, tzinfo=timezone.utc
            ),
            ledger=ledger,
            publisher=publisher,
            publish=True,
            persist=False,
        )
        # Marker is closed regardless of publish failure.
        self.assertEqual(outcome.marker.extras["lifecycle"], "closed")
        self.assertEqual(outcome.marker.status, "closed")
        # Publish failed, no sentinel stamped.
        self.assertIsNotNone(outcome.publish_outcome)
        self.assertTrue(outcome.publish_outcome.failed)
        self.assertNotIn(PUBLISHED_AT_KEY, outcome.marker.extras)


class TestG_AmbientClose(unittest.TestCase):
    """FR6 ambient path — skips drift (DR5), runs steps 1, 4, 5, 6."""

    def test_close_ambient_writes_actuals_no_drift_no_reason(self):
        marker = _make_active_ambient()
        ledger = InMemoryLedger()
        ledger.add(
            marker.id,
            _mk_wake("w1", "main", 0.0, 0.5, cost_usd=0.25),
        )
        ledger.add(
            marker.id,
            _mk_wake("w2", "main", 0.5, 0.25, cost_usd=0.10),
        )
        outcome = close_ambient(
            marker,
            closed_at=datetime(
                2026, 5, 21, 0, 0, 0, tzinfo=timezone.utc
            ),
            ledger=ledger,
            publish=False,
            persist=False,
        )
        self.assertEqual(outcome.marker.extras["lifecycle"], "closed")
        self.assertEqual(outcome.marker.extras["actual_wakes"], 2)
        self.assertAlmostEqual(
            outcome.marker.extras["actual_cost_usd"], 0.35
        )
        # DR5 — no drift fields, no drift_reason.
        self.assertNotIn("drift_cost_usd_pct", outcome.marker.extras)
        self.assertNotIn("drift_reason", outcome.marker.extras)
        self.assertEqual(outcome.drift_summary.fields, {})

    def test_close_ambient_publishes(self):
        marker = _make_active_ambient()
        ledger = InMemoryLedger()
        publisher = InMemoryCorpusPublisher()
        outcome = close_ambient(
            marker,
            closed_at=datetime(
                2026, 5, 21, 0, 0, 0, tzinfo=timezone.utc
            ),
            ledger=ledger,
            publisher=publisher,
            publish=True,
            persist=False,
        )
        self.assertEqual(len(publisher.published), 1)
        self.assertIn(PUBLISHED_AT_KEY, outcome.marker.extras)


class TestG_ShapeAndStateGuards(unittest.TestCase):
    """G refuses obviously wrong inputs early."""

    def test_close_scoped_rejects_ambient_marker(self):
        marker = _make_active_ambient()
        with self.assertRaises(CloseOutError):
            close_scoped(
                marker,
                closed_at=datetime(
                    2026, 5, 21, 0, 0, 0, tzinfo=timezone.utc
                ),
                ledger=InMemoryLedger(),
                publish=False,
                persist=False,
            )

    def test_close_ambient_rejects_scoped_marker(self):
        marker = _make_active_scoped()
        with self.assertRaises(CloseOutError):
            close_ambient(
                marker,
                closed_at=datetime(
                    2026, 5, 21, 0, 0, 0, tzinfo=timezone.utc
                ),
                ledger=InMemoryLedger(),
                publish=False,
                persist=False,
            )

    def test_close_scoped_rejects_already_closed(self):
        marker = _make_active_scoped()
        marker.extras["lifecycle"] = "closed"
        marker.status = "closed"
        with self.assertRaises(LifecycleTransitionError):
            close_scoped(
                marker,
                closed_at=datetime(
                    2026, 5, 21, 0, 0, 0, tzinfo=timezone.utc
                ),
                ledger=InMemoryLedger(),
                publish=False,
                persist=False,
            )

    def test_close_scoped_rejects_naive_datetime(self):
        marker = _make_active_scoped()
        with self.assertRaises(CloseOutError):
            close_scoped(
                marker,
                closed_at=datetime(2026, 5, 21, 0, 0, 0),  # naive
                ledger=InMemoryLedger(),
                publish=False,
                persist=False,
            )


# ------------------------------------------------------------------
# CT5 — Classification-rule conformance (negative)
#
# Binds: spec.deliverable~5af0b171#FR5, #DR3.
#
# Spec: opening a scoped deliverable that violates ONLY the FR5
# SHOULD list (single-wake atomic, tiny estimate, no named outcome)
# MUST be accepted without warning. The classification rule is
# guidance, not a hard rule (DR3: declarer classifies; no automated
# scoped/ambient rule).
# ------------------------------------------------------------------


class CT5ClassificationRuleNegative(unittest.TestCase):
    """The SHOULD-list violators MUST validate cleanly.

    A scoped deliverable with a one-cent estimate, one-wake scope,
    and a deliberately mundane outcome — violating every SHOULD bullet
    in FR5 — MUST be accepted at validate_marker time. Conformance
    cannot fold the SHOULD guidance into a hard rejection (DR3).
    """

    def _make_should_violating_scoped(self) -> DeliverableMarker:
        return DeliverableMarker(
            id="deliverable.tiny-atomic~deadbeef",
            summary="Single-wake atomic of trivial value",
            status="draft",
            weight=0.1,
            tags=["topic:atomic"],
            rationale="ct5 negative-fixture",
            applies="testing FR5 SHOULD-violation acceptance",
            seeded_questions=["does CT5 pass?"],
            extras={
                "shape": "scoped",
                "track": "main",
                "lifecycle": "draft",
                "opened_at": "2026-05-20T10:00:00Z",
                # SHOULD-violators: tiny cost, one wake, atomic scope.
                "estimate_cost_usd": 0.01,
                "estimate_wakes": 1,
                "estimate_wall_clock_hours": 0.05,
                "estimate_wake_time_hours": 0.05,
            },
        )

    def test_should_violating_scoped_validates(self):
        marker = self._make_should_violating_scoped()
        # MUST NOT raise — FR5 is guidance, DR3 says declarer
        # classifies and no automated rule applies at validation.
        validate_marker(marker)

    def test_zero_estimate_at_open_still_validates(self):
        # Zero-estimate is the extreme degenerate; FR1 says
        # estimate_* are required keys but does not bound their
        # numeric value. DR3 keeps the runtime out of that judgment.
        # A separate CT (CT-INV-4-zero, already covered) demands a
        # drift_reason at close — at OPEN the validator is silent.
        marker = self._make_should_violating_scoped()
        marker.extras["estimate_cost_usd"] = 0.0
        marker.extras["estimate_wakes"] = 1
        marker.extras["estimate_wall_clock_hours"] = 0.0
        marker.extras["estimate_wake_time_hours"] = 0.0
        validate_marker(marker)

    def test_should_violator_can_transition_to_active(self):
        # The lifecycle module B must not gate on classification
        # quality either — INV/FR3 permitted transitions are pure
        # state transitions, not value judgments.
        marker = self._make_should_violating_scoped()
        promoted = apply_transition(marker, to_lifecycle="active")
        self.assertEqual(promoted.extras["lifecycle"], "active")
        self.assertEqual(promoted.status, "active")
        # And the result still validates.
        validate_marker(promoted)


# ==================================================================
# Module E — wake-end attribution hook (FR4 + FR7 + INV-1 wiring)
# ==================================================================


from agent.runtime.deliverable.e_wake_hook import (  # noqa: E402
    WakeAttributionOutcome,
    WakeHookError,
    active_deliverable_path,
    attribute_wake,
    read_active_deliverable,
    read_m2_from_report,
)


_SCOPED_ID_E = "deliverable.test-e-hook~aabbccdd"
_SCOPED_ID_E_M1 = "deliverable.test-m1~11223344"
_AMBIENT_ID_E = "deliverable.ambient.main.2026W21~deadbeef"


def _mk_wake_rec_e(
    *,
    track: str = "main",
    cost: float = 0.10,
    duration_hours: float = 0.5,
) -> WakeRecord:
    started = datetime(2026, 5, 20, 10, 0, 0, tzinfo=timezone.utc)
    ended = started + timedelta(hours=duration_hours)
    return WakeRecord(
        wake_id=f"{track}-2026-05-20T10-00-00Z",
        track=track,
        started_at=started,
        ended_at=ended,
        cost_usd=cost,
        assistant_turns=5,
        tokens_input=1000,
        tokens_output=200,
        external_calls=0,
    )


class TestE_ReadActiveDeliverable(unittest.TestCase):
    def test_missing_file_returns_none(self):
        with tempfile.TemporaryDirectory() as td:
            self.assertIsNone(read_active_deliverable(Path(td)))

    def test_valid_yaml_returns_id(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            (d / "active-deliverable.yaml").write_text(
                f"deliverable: {_SCOPED_ID_E}\n"
                f"set_at: 2026-05-20T10:00:00Z\n",
                encoding="utf-8",
            )
            self.assertEqual(read_active_deliverable(d), _SCOPED_ID_E)

    def test_empty_file_returns_none(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            (d / "active-deliverable.yaml").write_text(
                "", encoding="utf-8"
            )
            self.assertIsNone(read_active_deliverable(d))

    def test_missing_key_raises(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            (d / "active-deliverable.yaml").write_text(
                "set_at: 2026-05-20T10:00:00Z\n", encoding="utf-8"
            )
            with self.assertRaises(WakeHookError):
                read_active_deliverable(d)

    def test_non_mapping_raises(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            (d / "active-deliverable.yaml").write_text(
                "- just-a-list\n", encoding="utf-8"
            )
            with self.assertRaises(WakeHookError):
                read_active_deliverable(d)

    def test_invalid_yaml_raises(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            (d / "active-deliverable.yaml").write_text(
                "deliverable: [unclosed\n", encoding="utf-8"
            )
            with self.assertRaises(WakeHookError):
                read_active_deliverable(d)

    def test_path_helper_matches(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            self.assertEqual(
                active_deliverable_path(d),
                d / "active-deliverable.yaml",
            )


class TestE_ReadM2FromReport(unittest.TestCase):
    def _write(self, body: str) -> Path:
        td = tempfile.mkdtemp()
        p = Path(td) / "report.md"
        p.write_text(body, encoding="utf-8")
        return p

    def test_missing_file_returns_none(self):
        self.assertIsNone(
            read_m2_from_report(Path("/nonexistent/x.md"))
        )

    def test_report_with_m2(self):
        p = self._write(
            "---\n"
            f"deliverable: {_SCOPED_ID_E}\n"
            "kind: report\n"
            "---\n\n# Report\nbody\n"
        )
        self.assertEqual(read_m2_from_report(p), _SCOPED_ID_E)

    def test_report_without_frontmatter(self):
        p = self._write("# Report\n\nNo frontmatter.\n")
        self.assertIsNone(read_m2_from_report(p))

    def test_frontmatter_without_deliverable(self):
        p = self._write(
            "---\nkind: report\nstatus: active\n---\n\nbody\n"
        )
        self.assertIsNone(read_m2_from_report(p))

    def test_unterminated_frontmatter_raises(self):
        p = self._write(
            f"---\ndeliverable: {_SCOPED_ID_E}\n\nNo close.\n"
        )
        with self.assertRaises(WakeHookError):
            read_m2_from_report(p)

    def test_scry_comment_not_treated_as_frontmatter(self):
        p = self._write(
            "<!-- @scry.entry\n"
            f"id: report.x~12345678\n"
            "@scry.entry.end -->\n\n"
            "# Report\nbody\n"
        )
        self.assertIsNone(read_m2_from_report(p))


class TestE_AttributeWake(unittest.TestCase):
    def _state_dir(self, m1_id):
        td = Path(tempfile.mkdtemp())
        if m1_id is not None:
            (td / "active-deliverable.yaml").write_text(
                f"deliverable: {m1_id}\n"
                f"set_at: 2026-05-20T09:00:00Z\n",
                encoding="utf-8",
            )
        return td

    def _report_with_m2(self, deliverable_id: str) -> Path:
        td = Path(tempfile.mkdtemp())
        p = td / "wake.md"
        p.write_text(
            f"---\ndeliverable: {deliverable_id}\n---\n# body\n",
            encoding="utf-8",
        )
        return p

    def test_m2_wins_over_m1(self):
        state = self._state_dir(_SCOPED_ID_E_M1)
        report = self._report_with_m2(_SCOPED_ID_E)
        ledger = InMemoryLedger()
        ambient_calls: list = []

        def resolver(track, t):
            ambient_calls.append((track, t))
            return _AMBIENT_ID_E

        outcome = attribute_wake(
            track="main",
            wake_record=_mk_wake_rec_e(track="main"),
            track_state_dir=state,
            wake_report_path=report,
            ambient_resolver=resolver,
            ledger=ledger,
        )
        self.assertEqual(outcome.attribution.mechanism, "M2")
        self.assertEqual(
            outcome.attribution.deliverable_id, _SCOPED_ID_E
        )
        self.assertEqual(len(ledger.rows), 1)
        self.assertEqual(ledger.rows[0][0], _SCOPED_ID_E)
        # FR7 ambient resolver MUST NOT fire when M2 resolves.
        self.assertEqual(ambient_calls, [])

    def test_m1_used_when_no_m2(self):
        state = self._state_dir(_SCOPED_ID_E_M1)
        ledger = InMemoryLedger()
        ambient_calls: list = []

        def resolver(track, t):
            ambient_calls.append((track, t))
            return _AMBIENT_ID_E

        outcome = attribute_wake(
            track="main",
            wake_record=_mk_wake_rec_e(track="main"),
            track_state_dir=state,
            wake_report_path=None,
            ambient_resolver=resolver,
            ledger=ledger,
        )
        self.assertEqual(outcome.attribution.mechanism, "M1")
        self.assertEqual(
            outcome.attribution.deliverable_id, _SCOPED_ID_E_M1
        )
        self.assertEqual(ledger.rows[0][0], _SCOPED_ID_E_M1)
        self.assertEqual(ambient_calls, [])

    def test_ambient_fallback_when_m1_m2_absent(self):
        state = self._state_dir(None)
        ledger = InMemoryLedger()
        ambient_calls: list = []

        def resolver(track, t):
            ambient_calls.append((track, t))
            return _AMBIENT_ID_E

        outcome = attribute_wake(
            track="main",
            wake_record=_mk_wake_rec_e(track="main"),
            track_state_dir=state,
            wake_report_path=None,
            ambient_resolver=resolver,
            ledger=ledger,
        )
        self.assertEqual(outcome.attribution.mechanism, "ambient")
        self.assertEqual(
            outcome.attribution.deliverable_id, _AMBIENT_ID_E
        )
        self.assertEqual(ledger.rows[0][0], _AMBIENT_ID_E)
        self.assertEqual(len(ambient_calls), 1)
        self.assertEqual(ambient_calls[0][0], "main")

    def test_m2_cites_ambient_raises_inv3(self):
        state = self._state_dir(None)
        report = self._report_with_m2(_AMBIENT_ID_E)
        ledger = InMemoryLedger()

        with self.assertRaises(AttributionError):
            attribute_wake(
                track="main",
                wake_record=_mk_wake_rec_e(track="main"),
                track_state_dir=state,
                wake_report_path=report,
                ambient_resolver=lambda t, d: _AMBIENT_ID_E,
                ledger=ledger,
            )
        # INV-3 enforcement: ledger MUST be untouched on rejection.
        self.assertEqual(len(ledger.rows), 0)

    def test_track_mismatch_raises(self):
        state = self._state_dir(None)
        ledger = InMemoryLedger()

        with self.assertRaises(WakeHookError):
            attribute_wake(
                track="main",
                wake_record=_mk_wake_rec_e(track="other"),
                track_state_dir=state,
                wake_report_path=None,
                ambient_resolver=lambda t, d: _AMBIENT_ID_E,
                ledger=ledger,
            )

    def test_inv1_single_attribution(self):
        # INV-1: a single hook invocation produces exactly one
        # Attribution and one ledger row.
        state = self._state_dir(_SCOPED_ID_E_M1)
        ledger = InMemoryLedger()
        outcome = attribute_wake(
            track="main",
            wake_record=_mk_wake_rec_e(track="main"),
            track_state_dir=state,
            wake_report_path=None,
            ambient_resolver=lambda t, d: _AMBIENT_ID_E,
            ledger=ledger,
        )
        self.assertIsInstance(outcome, WakeAttributionOutcome)
        self.assertEqual(len(ledger.rows), 1)

    def test_m3_used_when_m1_m2_absent(self):
        state = self._state_dir(None)
        ledger = InMemoryLedger()
        outcome = attribute_wake(
            track="main",
            wake_record=_mk_wake_rec_e(track="main"),
            track_state_dir=state,
            wake_report_path=None,
            ambient_resolver=lambda t, d: _AMBIENT_ID_E,
            ledger=ledger,
            m3_id=_SCOPED_ID_E,
        )
        self.assertEqual(outcome.attribution.mechanism, "M3")
        self.assertEqual(
            outcome.attribution.deliverable_id, _SCOPED_ID_E
        )
        self.assertEqual(ledger.rows[0][0], _SCOPED_ID_E)


# ==================================================================
# Module I — CLI surface tests
# ==================================================================


import json  # noqa: E402
import shutil  # noqa: E402

import yaml  # noqa: E402

from agent.runtime.deliverable import a_marker, i_cli  # noqa: E402
from agent.runtime.deliverable.i_cli import (  # noqa: E402
    CLIError,
    cite_in_report,
    clear_m1,
    close_scoped_cli,
    list_deliverables,
    open_scoped,
    set_m1,
)


_I_FIXED_ID = "deliverable.i-cli-test~deadbeef"


def _i_minter_factory(deliverable_id: str):
    return lambda _slug: deliverable_id


class TestI_OpenScoped(unittest.TestCase):
    """Module I `open` — mint + draft marker."""

    def setUp(self):
        self._tmp = Path(tempfile.mkdtemp(prefix="i-cli-open-"))
        self._orig_dir = a_marker.DELIVERABLES_DIR
        a_marker.DELIVERABLES_DIR = self._tmp

    def tearDown(self):
        a_marker.DELIVERABLES_DIR = self._orig_dir
        shutil.rmtree(self._tmp, ignore_errors=True)

    def test_open_writes_draft_marker(self):
        m = open_scoped(
            slug="i-cli-test",
            summary="test deliverable",
            rationale="test rationale",
            applies="testing module I",
            seeded_questions=["how does I open work?"],
            tags=["scope:test", "test"],
            track="main",
            estimate_cost_usd=1.0,
            estimate_wakes=1,
            estimate_wall_clock_hours=1.0,
            estimate_wake_time_hours=0.5,
            id_minter=_i_minter_factory(_I_FIXED_ID),
        )
        self.assertEqual(m.id, _I_FIXED_ID)
        self.assertEqual(m.status, "draft")
        self.assertEqual(m.extras["lifecycle"], "draft")
        self.assertEqual(m.extras["shape"], "scoped")
        self.assertEqual(m.extras["track"], "main")
        self.assertEqual(m.extras["estimate_cost_usd"], 1.0)
        path = self._tmp / f"{_I_FIXED_ID}.md"
        self.assertTrue(path.exists())

    def test_open_rejects_bad_slug(self):
        with self.assertRaises(CLIError):
            open_scoped(
                slug="bad slug with spaces",
                summary="x",
                rationale="x",
                applies="x",
                seeded_questions=["q?"],
                tags=["t"],
                track="main",
                estimate_cost_usd=1.0,
                estimate_wakes=1,
                estimate_wall_clock_hours=1.0,
                estimate_wake_time_hours=0.5,
                id_minter=_i_minter_factory(_I_FIXED_ID),
            )

    def test_open_rejects_bad_minted_id(self):
        with self.assertRaises(MarkerValidationError):
            open_scoped(
                slug="i-cli-test",
                summary="x",
                rationale="x",
                applies="x",
                seeded_questions=["q?"],
                tags=["t"],
                track="main",
                estimate_cost_usd=1.0,
                estimate_wakes=1,
                estimate_wall_clock_hours=1.0,
                estimate_wake_time_hours=0.5,
                id_minter=lambda _slug: "not-a-valid-id",
            )


class TestI_CiteInReport(unittest.TestCase):
    """Module I `cite` — write M2 to a wake report's frontmatter."""

    def setUp(self):
        self._tmp = Path(tempfile.mkdtemp(prefix="i-cli-cite-"))

    def tearDown(self):
        shutil.rmtree(self._tmp, ignore_errors=True)

    def test_cite_creates_frontmatter_when_absent(self):
        report = self._tmp / "wake-x.md"
        report.write_text("# Wake report\n\nbody.\n", encoding="utf-8")
        cite_in_report(_I_FIXED_ID, report_path=report)
        text = report.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\n"))
        self.assertIn(f"deliverable: {_I_FIXED_ID}", text)
        self.assertIn("# Wake report", text)

    def test_cite_updates_existing_frontmatter(self):
        report = self._tmp / "wake-y.md"
        report.write_text(
            "---\n"
            "title: existing\n"
            "deliverable: deliverable.old-thing~aaaaaaaa\n"
            "---\n\nbody.\n",
            encoding="utf-8",
        )
        cite_in_report(_I_FIXED_ID, report_path=report)
        text = report.read_text(encoding="utf-8")
        self.assertIn("title: existing", text)
        self.assertIn(f"deliverable: {_I_FIXED_ID}", text)
        self.assertNotIn("deliverable.old-thing~aaaaaaaa", text)
        self.assertIn("body.", text)

    def test_cite_preserves_scry_marker_block(self):
        report = self._tmp / "wake-z.md"
        report.write_text(
            "<!-- @scry.entry\n"
            "id: report.foo~12345678\n"
            "@scry.entry.end -->\n\n"
            "# Wake\n",
            encoding="utf-8",
        )
        cite_in_report(_I_FIXED_ID, report_path=report)
        text = report.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\n"))
        self.assertIn("<!-- @scry.entry", text)
        self.assertIn(f"deliverable: {_I_FIXED_ID}", text)

    def test_cite_raises_on_missing_report(self):
        report = self._tmp / "does-not-exist.md"
        with self.assertRaises(CLIError):
            cite_in_report(_I_FIXED_ID, report_path=report)


class TestI_SetM1(unittest.TestCase):
    """Module I `set-m1` / `clear-m1` — track active-deliverable.yaml."""

    def setUp(self):
        self._tmp = Path(tempfile.mkdtemp(prefix="i-cli-m1-"))

    def tearDown(self):
        shutil.rmtree(self._tmp, ignore_errors=True)

    def test_set_m1_writes_yaml(self):
        state_dir = self._tmp / "state"
        path = set_m1(
            _I_FIXED_ID,
            track_state_dir=state_dir,
            set_at=datetime(2026, 5, 20, 10, 0, 0, tzinfo=timezone.utc),
        )
        self.assertTrue(path.exists())
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        self.assertEqual(data["deliverable"], _I_FIXED_ID)
        self.assertEqual(data["set_at"], "2026-05-20T10:00:00Z")

    def test_set_m1_overwrites(self):
        state_dir = self._tmp / "state"
        set_m1(_I_FIXED_ID, track_state_dir=state_dir)
        set_m1("deliverable.other~12345678", track_state_dir=state_dir)
        data = yaml.safe_load(
            (state_dir / "active-deliverable.yaml").read_text(encoding="utf-8")
        )
        self.assertEqual(data["deliverable"], "deliverable.other~12345678")

    def test_clear_m1_removes_file(self):
        state_dir = self._tmp / "state"
        set_m1(_I_FIXED_ID, track_state_dir=state_dir)
        self.assertTrue((state_dir / "active-deliverable.yaml").exists())
        self.assertTrue(clear_m1(state_dir))
        self.assertFalse((state_dir / "active-deliverable.yaml").exists())
        self.assertFalse(clear_m1(state_dir))

    def test_set_m1_rejects_naive_datetime(self):
        with self.assertRaises(CLIError):
            set_m1(
                _I_FIXED_ID,
                track_state_dir=self._tmp / "state",
                set_at=datetime(2026, 5, 20, 10, 0, 0),
            )


class TestI_ListDeliverables(unittest.TestCase):
    """Module I `list` — scan + filter deliverables dir."""

    def setUp(self):
        self._tmp = Path(tempfile.mkdtemp(prefix="i-cli-list-"))
        self._orig_dir = a_marker.DELIVERABLES_DIR
        a_marker.DELIVERABLES_DIR = self._tmp

    def tearDown(self):
        a_marker.DELIVERABLES_DIR = self._orig_dir
        shutil.rmtree(self._tmp, ignore_errors=True)

    def _seed(self, *, id_: str, track: str, lifecycle: str, opened_at: str):
        marker = DeliverableMarker(
            id=id_,
            summary="seeded",
            status=lifecycle,
            weight=0.5,
            tags=["t"],
            rationale="seed",
            applies="seed test",
            seeded_questions=["q?"],
            extras={
                "shape": "scoped",
                "track": track,
                "lifecycle": lifecycle,
                "opened_at": opened_at,
                "estimate_cost_usd": 1.0,
                "estimate_wakes": 1,
                "estimate_wall_clock_hours": 1.0,
                "estimate_wake_time_hours": 0.5,
            },
        )
        save_marker(marker, minted=True)

    def test_list_empty_when_dir_empty(self):
        self.assertEqual(list_deliverables(), [])

    def test_list_returns_summaries(self):
        self._seed(
            id_="deliverable.aa~aaaaaaaa",
            track="main",
            lifecycle="draft",
            opened_at="2026-05-20T10:00:00Z",
        )
        self._seed(
            id_="deliverable.bb~bbbbbbbb",
            track="trading",
            lifecycle="active",
            opened_at="2026-05-20T11:00:00Z",
        )
        rows = list_deliverables()
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0].id, "deliverable.bb~bbbbbbbb")
        self.assertEqual(rows[1].id, "deliverable.aa~aaaaaaaa")

    def test_list_filters_by_track(self):
        self._seed(
            id_="deliverable.aa~aaaaaaaa",
            track="main",
            lifecycle="draft",
            opened_at="2026-05-20T10:00:00Z",
        )
        self._seed(
            id_="deliverable.bb~bbbbbbbb",
            track="trading",
            lifecycle="active",
            opened_at="2026-05-20T11:00:00Z",
        )
        rows = list_deliverables(track="main")
        self.assertEqual([r.id for r in rows], ["deliverable.aa~aaaaaaaa"])

    def test_list_filters_by_status(self):
        self._seed(
            id_="deliverable.aa~aaaaaaaa",
            track="main",
            lifecycle="draft",
            opened_at="2026-05-20T10:00:00Z",
        )
        self._seed(
            id_="deliverable.bb~bbbbbbbb",
            track="trading",
            lifecycle="active",
            opened_at="2026-05-20T11:00:00Z",
        )
        rows = list_deliverables(status="active")
        self.assertEqual([r.id for r in rows], ["deliverable.bb~bbbbbbbb"])

    def test_list_iso_format_normalized(self):
        """YAML parses ISO strings to datetime; summary re-emits ISO."""
        self._seed(
            id_="deliverable.aa~aaaaaaaa",
            track="main",
            lifecycle="draft",
            opened_at="2026-05-20T10:00:00Z",
        )
        rows = list_deliverables()
        self.assertEqual(rows[0].opened_at, "2026-05-20T10:00:00Z")


class TestI_OpenCloseRoundtrip(unittest.TestCase):
    """End-to-end: open scoped, activate, then close_scoped_cli."""

    def setUp(self):
        self._tmp = Path(tempfile.mkdtemp(prefix="i-cli-roundtrip-"))
        self._orig_dir = a_marker.DELIVERABLES_DIR
        a_marker.DELIVERABLES_DIR = self._tmp

    def tearDown(self):
        a_marker.DELIVERABLES_DIR = self._orig_dir
        shutil.rmtree(self._tmp, ignore_errors=True)

    def test_open_then_activate_then_close_zero_estimate(self):
        marker = open_scoped(
            slug="round-trip",
            summary="roundtrip test",
            rationale="testing open→close",
            applies="end-to-end module I test",
            seeded_questions=["does the roundtrip hold?"],
            tags=["test"],
            track="main",
            estimate_cost_usd=0.0,
            estimate_wakes=0,
            estimate_wall_clock_hours=0.0,
            estimate_wake_time_hours=0.0,
            id_minter=_i_minter_factory(_I_FIXED_ID),
            opened_at=datetime(2026, 5, 20, 9, 0, 0, tzinfo=timezone.utc),
        )
        self.assertEqual(marker.status, "draft")

        activated = apply_transition(marker, to_lifecycle="active")
        save_marker(activated, minted=True)

        ledger = InMemoryLedger()
        outcome = close_scoped_cli(
            _I_FIXED_ID,
            ledger=ledger,
            closed_at=datetime(2026, 5, 20, 11, 0, 0, tzinfo=timezone.utc),
            publish=False,
            persist=True,
        )
        self.assertEqual(outcome.marker.status, "closed")
        self.assertEqual(outcome.marker.extras["lifecycle"], "closed")
        self.assertTrue(outcome.marker.extras["closed"])
        self.assertIn("drift_reason", outcome.marker.extras)

    def test_close_rejects_naive_datetime(self):
        open_scoped(
            slug="naive-close",
            summary="x",
            rationale="x",
            applies="x",
            seeded_questions=["q?"],
            tags=["t"],
            track="main",
            estimate_cost_usd=0.0,
            estimate_wakes=0,
            estimate_wall_clock_hours=0.0,
            estimate_wake_time_hours=0.0,
            id_minter=_i_minter_factory(_I_FIXED_ID),
        )
        ledger = InMemoryLedger()
        with self.assertRaises(CLIError):
            close_scoped_cli(
                _I_FIXED_ID,
                ledger=ledger,
                closed_at=datetime(2026, 5, 20, 11, 0, 0),
            )


class TestI_ArgparseMain(unittest.TestCase):
    """Module I argparse main() — surface-level wiring."""

    def setUp(self):
        self._tmp = Path(tempfile.mkdtemp(prefix="i-cli-main-"))
        self._orig_dir = a_marker.DELIVERABLES_DIR
        a_marker.DELIVERABLES_DIR = self._tmp

    def tearDown(self):
        a_marker.DELIVERABLES_DIR = self._orig_dir
        shutil.rmtree(self._tmp, ignore_errors=True)

    def test_main_open_with_id_override(self):
        import io
        from contextlib import redirect_stdout
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = i_cli.main([
                "open",
                "--slug", "argparse-test",
                "--track", "main",
                "--summary", "argparse smoke",
                "--rationale", "verify main() wiring",
                "--applies", "testing argparse",
                "--seeded-question", "does main() work?",
                "--tag", "test",
                "--estimate-cost-usd", "0.5",
                "--estimate-wakes", "1",
                "--estimate-wall-clock-hours", "0.5",
                "--estimate-wake-time-hours", "0.25",
                "--id-override", _I_FIXED_ID,
            ])
        self.assertEqual(rc, 0)
        payload = json.loads(buf.getvalue())
        self.assertEqual(payload["id"], _I_FIXED_ID)
        self.assertEqual(payload["status"], "draft")

    def test_main_list_emits_json(self):
        import io
        from contextlib import redirect_stdout
        open_scoped(
            slug="list-test",
            summary="x",
            rationale="x",
            applies="x",
            seeded_questions=["q?"],
            tags=["t"],
            track="main",
            estimate_cost_usd=0.1,
            estimate_wakes=1,
            estimate_wall_clock_hours=1.0,
            estimate_wake_time_hours=0.5,
            id_minter=_i_minter_factory(_I_FIXED_ID),
        )
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = i_cli.main(["list"])
        self.assertEqual(rc, 0)
        payload = json.loads(buf.getvalue())
        self.assertEqual(len(payload), 1)
        self.assertEqual(payload[0]["id"], _I_FIXED_ID)


if __name__ == "__main__":
    unittest.main()
