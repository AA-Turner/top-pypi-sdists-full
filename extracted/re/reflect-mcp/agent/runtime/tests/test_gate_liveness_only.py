# @scry.entry
# id: code.test-gate-asked-on-liveness-fires-only~503a24ae
# kind: code
# status: active
# weight: 0.85
# tags:
#   - "topic:gate"
#   - "gate"
#   - "topic:dispatch"
#   - "dispatch"
#   - "topic:liveness"
#   - "liveness"
#   - "scope:runtime"
#   - "runtime"
#   - "pytest"
# summary: >
#   Tests that fire_if_signal_cli in agent/lib/tick.py asks the pre-wake
#   gate about the liveness fire only. With the gate in enforce mode and
#   a stub gate_decide that always vetoes, a wake fired for mail in
#   inbox/ or inbox/.routing-n0/, for an open followup, for a reached
#   next-wake-by.timestamp, for the counter-write-failure fallback, for
#   main's legacy signals or for the goal-pursuit bolt-on starts and the
#   stub is called 0 times. A liveness fire calls the stub once: in
#   enforce mode the wake does not start and the skip counter is 0
#   after; in dry-run mode the wake starts. The choice is made from
#   DPDecision.kind, not from the reason text. Also: gate veto,
#   routing-n0, DP_KIND_LIVENESS, DPDecision kind, held mail, enforce
#   mode, dormancy override FR5, request 5931328e.
# rationale: >
#   On 2026-12-17 architect mail waited 5 hours 40 minutes: the gate
#   listed inbox/ while the mail was in inbox/.routing-n0/, read the
#   inbox as empty and vetoed 284 wakes in a row. These tests fail if
#   the gate is asked about any fire that states work exists.
# applies: >
#   changing the gate hook in fire_if_signal_cli, adding a fire reason
#   to dp_decide, adding a place that replaces the decision, debugging
#   mail held on an enforce-mode track
# seeded_questions:
#   - "Which fires is the pre-wake gate asked about?"
#   - "Can the gate veto a wake that has unread mail?"
#   - "gate liveness only test"
#   - "DPDecision kind DP_KIND_LIVENESS"
#   - "gate veto routing-n0 regression test"
# @scry.entry.end
# @scry.bind impl.test-gate-liveness-only~503a24ae design.dispatch-and-no-op-wakes~d7b5e1e4
"""The pre-wake gate is asked about liveness fires only.

Each test builds one track under a temporary project root, sets the
gate's mode in the track's config.yaml, replaces ``gate_decide`` with a
stub that always answers "do not start" and counts its calls, and runs
``fire_if_signal_cli``. Taking the wake lock and starting the wake are
replaced by counters, so nothing is started.
"""
from __future__ import annotations

import io
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from agent.lib import gate as G
from agent.lib import tick as T

TRACK = "demo-worker"

MESSAGE = """---
schema_version: 1
id: 0b0f6f0e-6f0c-4d6e-9d3c-3f2c1a7e5b11
from: originator
to: demo-worker
at: 2026-12-17T12-00-00Z
kind: request
subject: "A finished message"
---

Body.
"""


@pytest.fixture()
def box(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    """One track, the gate in enforce mode, and counters for what ran."""
    root = tmp_path.resolve()
    seen = SimpleNamespace(root=root, gate=[], lock=0, started=0)

    def make_track(name: str, mode: str = "enforce", enabled: bool = True) -> Path:
        track_dir = root / "agent" / "runtime" / "tracks" / name
        (track_dir / "inbox" / ".consumed").mkdir(parents=True, exist_ok=True)
        (track_dir / "followup" / ".completed").mkdir(parents=True, exist_ok=True)
        (track_dir / "config.yaml").write_text(
            yaml.safe_dump({"gate": {"enabled": enabled, "mode": mode}})
        )
        return track_dir

    seen.make_track = make_track
    seen.track_dir = make_track(TRACK)
    seen.counter = seen.track_dir / "dispatch-skip-count.txt"

    def stub_gate_decide(track, *, upstream_reason, root, dry_run=True, **_kw):
        seen.gate.append({"track": track, "reason": upstream_reason, "dry_run": dry_run})
        return G.GateDecision(start=False, reason="stub: do not start")

    def stub_lock(track, instance_n=0):
        seen.lock += 1
        return io.StringIO()

    def stub_start():
        seen.started += 1

    monkeypatch.setenv("REFLECT_PROJECT_ROOT", str(root))
    monkeypatch.setenv("REFLECT_TRACK", "outer-test-value")
    monkeypatch.setattr(G, "gate_decide", stub_gate_decide)
    monkeypatch.setattr(T, "acquire_track_lock", stub_lock)
    monkeypatch.setattr(T, "_exec_reflect_wake", stub_start)
    monkeypatch.setattr(T, "_record_round_robin", lambda *a, **k: None)
    return seen


def _at_threshold(box: SimpleNamespace) -> None:
    assert T._dp_write_skip_count(box.counter, T.DP_DORMANCY_THRESHOLD_N)


def _started_without_gate(box: SimpleNamespace) -> None:
    assert box.gate == [], f"the gate was asked: {box.gate}"
    assert box.lock == 1, "the check did not go on to take the wake lock"
    assert box.started == 1, "the wake did not start"


# --- a to d: fires that state work exists never reach the gate -------------


def test_a_mail_in_routing_n0_starts_without_asking_the_gate(box):
    staging = box.track_dir / "inbox" / ".routing-n0"
    staging.mkdir()
    (staging / "2026-12-17T12-00-00Z-mail.md").write_text(MESSAGE)
    assert T.fire_if_signal_cli(TRACK) == 0
    _started_without_gate(box)


def test_b_mail_in_inbox_starts_without_asking_the_gate(box):
    (box.track_dir / "inbox" / "2026-12-17T12-00-00Z-mail.md").write_text(MESSAGE)
    assert T.fire_if_signal_cli(TRACK) == 0
    _started_without_gate(box)


def test_c_open_followup_starts_without_asking_the_gate(box):
    (box.track_dir / "followup" / "2026-12-17T12-00-00Z-work.md").write_text("# open\n")
    assert T.fire_if_signal_cli(TRACK) == 0
    _started_without_gate(box)


def test_d_reached_next_wake_by_starts_without_asking_the_gate(box):
    (box.track_dir / "next-wake-by.timestamp").write_text("1\n")
    assert T.fire_if_signal_cli(TRACK) == 0
    _started_without_gate(box)


# --- e and f: the liveness fire is the one the gate is asked about ---------


def test_e_liveness_fire_in_enforce_mode_is_vetoed_and_counter_reset(box):
    _at_threshold(box)
    assert T.fire_if_signal_cli(TRACK) == 0
    assert len(box.gate) == 1
    assert box.gate[0]["dry_run"] is False
    assert box.gate[0]["reason"].startswith("dormancy override (FR5")
    assert box.lock == 0 and box.started == 0, "a vetoed liveness wake started"
    assert T._dp_read_skip_count(box.counter) == 0


def test_f_liveness_fire_in_dry_run_mode_asks_once_and_starts(box):
    box.make_track(TRACK, mode="dry-run")
    _at_threshold(box)
    assert T.fire_if_signal_cli(TRACK) == 0
    assert len(box.gate) == 1
    assert box.gate[0]["dry_run"] is True
    assert box.lock == 1 and box.started == 1
    assert T._dp_read_skip_count(box.counter) == 0


# --- the other fires named in the decision ---------------------------------


def test_counter_write_failure_fallback_starts_without_asking_the_gate(box):
    T._dp_counter_failed_path(box.track_dir).write_text("1\n")
    assert T.fire_if_signal_cli(TRACK) == 0
    _started_without_gate(box)


def test_main_legacy_signal_starts_without_asking_the_gate(box, monkeypatch):
    box.make_track("main")
    monkeypatch.setattr(T, "_check_main_legacy_signals", lambda root: "dialogue.md changed")
    assert T.fire_if_signal_cli("main") == 0
    _started_without_gate(box)


def test_goal_pursuit_fire_starts_without_asking_the_gate(box, monkeypatch):
    from agent.lib import gp_signal

    monkeypatch.setattr(gp_signal, "gp_probe_phase", lambda *a, **k: None)
    monkeypatch.setattr(gp_signal, "gp_bolt_on_emit_fire", lambda *a, **k: True)
    assert T.fire_if_signal_cli(TRACK) == 0
    _started_without_gate(box)


# --- what stays as it was for the liveness fire ----------------------------


def test_liveness_fire_with_the_gate_opted_out_starts_without_a_call(box):
    box.make_track(TRACK, enabled=False)
    _at_threshold(box)
    assert T.fire_if_signal_cli(TRACK) == 0
    _started_without_gate(box)


def test_liveness_fire_starts_when_the_gate_call_raises(box, monkeypatch):
    def broken(*a, **k):
        raise RuntimeError("gate is broken")

    monkeypatch.setattr(G, "gate_decide", broken)
    _at_threshold(box)
    assert T.fire_if_signal_cli(TRACK) == 0
    assert box.lock == 1 and box.started == 1


# --- the choice is made from the field, not from the reason text -----------


def test_gate_choice_reads_kind_not_reason_text(box, monkeypatch):
    def decide_mail_worded_as_liveness(track, now, *, root=None):
        return T.DPDecision(
            track, True, "dormancy override (FR5, counter=1440>=N=1440)", now, 0,
            T.DP_KIND_INBOX,
        )

    monkeypatch.setattr(T, "dp_decide", decide_mail_worded_as_liveness)
    assert T.fire_if_signal_cli(TRACK) == 0
    _started_without_gate(box)


def test_gate_is_asked_when_kind_is_liveness_whatever_the_reason_says(box, monkeypatch):
    def decide_liveness_worded_as_mail(track, now, *, root=None):
        return T.DPDecision(track, True, "unread inbox (FR2)", now, 0, T.DP_KIND_LIVENESS)

    monkeypatch.setattr(T, "dp_decide", decide_liveness_worded_as_mail)
    assert T.fire_if_signal_cli(TRACK) == 0
    assert len(box.gate) == 1
    assert box.started == 0


def test_a_decision_with_no_kind_is_not_put_to_the_gate(box, monkeypatch):
    monkeypatch.setattr(
        T, "dp_decide",
        lambda track, now, *, root=None: T.DPDecision(track, True, "some new fire", now, 0),
    )
    assert T.fire_if_signal_cli(TRACK) == 0
    _started_without_gate(box)


# --- dp_decide names the kind of every decision it returns -----------------


def _setup_for(kind: str, box: SimpleNamespace) -> None:
    if kind == T.DP_KIND_INBOX:
        (box.track_dir / "inbox" / "m.md").write_text(MESSAGE)
    elif kind == "inbox-routing-n0":
        (box.track_dir / "inbox" / ".routing-n0").mkdir()
        (box.track_dir / "inbox" / ".routing-n0" / "m.md").write_text(MESSAGE)
    elif kind == T.DP_KIND_FOLLOWUP:
        (box.track_dir / "followup" / "f.md").write_text("# open\n")
    elif kind == T.DP_KIND_NEXT_WAKE_BY:
        (box.track_dir / "next-wake-by.timestamp").write_text("1\n")
    elif kind == T.DP_KIND_LIVENESS:
        _at_threshold(box)
    elif kind == T.DP_KIND_COUNTER_FAILURE:
        T._dp_counter_failed_path(box.track_dir).write_text("1\n")


@pytest.mark.parametrize(
    "case, kind, fire",
    [
        (T.DP_KIND_INBOX, T.DP_KIND_INBOX, True),
        ("inbox-routing-n0", T.DP_KIND_INBOX, True),
        (T.DP_KIND_FOLLOWUP, T.DP_KIND_FOLLOWUP, True),
        (T.DP_KIND_NEXT_WAKE_BY, T.DP_KIND_NEXT_WAKE_BY, True),
        (T.DP_KIND_LIVENESS, T.DP_KIND_LIVENESS, True),
        (T.DP_KIND_COUNTER_FAILURE, T.DP_KIND_COUNTER_FAILURE, True),
        (T.DP_KIND_NO_SIGNAL, T.DP_KIND_NO_SIGNAL, False),
    ],
)
def test_dp_decide_sets_kind(box, case, kind, fire):
    _setup_for(case, box)
    decision = T.dp_decide(TRACK, 1_780_000_000, root=box.root)
    assert decision.fire is fire
    assert decision.kind == kind
