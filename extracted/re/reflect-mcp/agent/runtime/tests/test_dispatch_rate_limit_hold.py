# @scry.entry
# id: code.test-dispatch-rate-limit-hold~71acc330
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "topic:dispatch"
#   - "dispatch"
#   - "topic:rate-limit"
#   - "rate-limit"
#   - "topic:wake-exit"
#   - "wake-exit"
#   - "topic:testing"
#   - "testing"
#   - "scope:reflect-worker"
#   - "reflect-worker"
# summary: >
#   Tests for the dispatcher's rate-limit hold: a hold of 5, 10, then 15
#   minutes for a holder whose wake ended on the model API's rate-limit
#   error. A wake whose last result is that error writes
#   rate-limit-hold.json for its own holder (instance 0 and an instance
#   n>=1): count 1, ends 300 seconds after the exit. The start check
#   does not start a held holder that has an open followup and a
#   next-wake-by in the past, and starts it after the hold ends. Endings
#   in a row give 300, 600, 900, 900. A wake that ends any other way
#   removes the hold. A wake started by hand starts inside a hold. The
#   tick log gets one line per hold across three ticks. Routing gives
#   new mail to a free instance that is not held. Also: test rate limit
#   hold, 429 hold test, ended_on_rate_limit test, _apply_rate_limit_hold,
#   _rate_limit_hold_skip, _is_instance_rate_limit_held, hold wins over
#   backlog test, start_wake inside a hold.
# rationale: >
#   Pins the rule asked for after 2026-12-17, when the model API refused
#   every request for 100 minutes and each holder with backlog started a
#   one-second wake every minute (1,465 wakes).
# applies: >
#   changing the rate-limit hold, changing fire_if_signal_cli, changing
#   the wake-exit hooks, changing routing rule 4 or _next_free_instance,
#   changing what counts as a rate-limit ending
# seeded_questions:
#   - "Which test proves a held holder with an open followup is not started?"
#   - "Which test proves the hold grows 300, 600, 900?"
#   - "Which test proves a wake started by hand ignores the hold?"
#   - "rate limit hold tests"
#   - "one tick log line per hold test"
# @scry.entry.end
"""The dispatcher's rate-limit hold (code.rate-limit-hold~694bcb7c)."""
from __future__ import annotations

import io
import json
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from agent.lib import tick
from agent.runtime import dispatch, wake
from agent.runtime.lib import rate_limit_hold as rlh

_G = wake._apply_rate_limit_hold.__globals__

# The last two transcript lines of a wake the model API refused on
# 2026-12-17 (2026-12-17T16-30-09Z_reflect-worker_n005), cut to the
# fields the detection reads.
_REAL_ASSISTANT = {
    "content": [{"text": "API Error: Request rejected (429) \u00b7 This request "
                 "would exceed your account's rate limit. Please try again later."}],
    "model": "<synthetic>",
    "error": "rate_limit",
}
_REAL_RESULT = {
    "subtype": "success",
    "duration_ms": 1094,
    "is_error": True,
    "num_turns": 1,
    "total_cost_usd": 0,
    "result": "API Error: Request rejected (429) \u00b7 This request would exceed "
              "your account's rate limit. Please try again later.",
    "api_error_status": 429,
    "terminal_reason": "api_error",
}


def _refused_result() -> SimpleNamespace:
    return SimpleNamespace(**_REAL_RESULT)


def _ok_result() -> SimpleNamespace:
    return SimpleNamespace(is_error=False, result="done", api_error_status=None)


# ── fixtures ───────────────────────────────────────────────────────────


def _wake_setup(tmp_path: Path, monkeypatch, instance: int) -> tuple[Path, Path]:
    """Point wake.py's globals at a tmp track.  Returns (track_dir, own_dir)."""
    track_dir = tmp_path / "agent" / "runtime" / "tracks" / "t"
    own_dir = track_dir if instance == 0 else track_dir / ".instances" / str(instance)
    own_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setitem(_G, "REFLECT_INSTANCE", instance)
    monkeypatch.setitem(_G, "TRACK_DIR", track_dir)
    monkeypatch.setitem(_G, "REFLECT_TRACK", "t")
    return track_dir, own_dir


class _Started:
    """Records each wake the start check would exec."""

    def __init__(self) -> None:
        self.count = 0

    def __call__(self) -> None:
        self.count += 1


@pytest.fixture()
def tick_root(tmp_path, monkeypatch):
    """A tmp project root for fire_if_signal_cli, with the exec and the
    lock replaced.  Returns (track_dir, started)."""
    root = tmp_path
    track_dir = root / "agent" / "runtime" / "tracks" / "t"
    track_dir.mkdir(parents=True)
    started = _Started()
    monkeypatch.setattr(tick, "_effective_project_root", lambda: root)
    monkeypatch.setattr(tick, "_exec_reflect_wake", started)
    monkeypatch.setattr(tick, "acquire_track_lock", lambda *_a, **_k: io.StringIO())
    monkeypatch.setattr(tick, "_record_round_robin", lambda *_a, **_k: None)
    monkeypatch.setattr(tick, "_fire_scheduled_tasks", lambda *_a, **_k: 0)
    monkeypatch.setenv("REFLECT_PROJECT_ROOT", str(root))
    return track_dir, started


def _give_backlog(holder_dir: Path) -> None:
    """An open followup and a next-wake-by one second in the past."""
    (holder_dir / "followup").mkdir(parents=True, exist_ok=True)
    (holder_dir / "followup" / "work.md").write_text("open\n")
    (holder_dir / "next-wake-by.timestamp").write_text(f"{int(time.time()) - 1}\n")


# ── what counts as a rate-limit ending ─────────────────────────────────


def test_rate_limit_detected_from_the_real_transcript_marks():
    # Both marks, as in the transcript.
    assert rlh.ended_on_rate_limit(_refused_result(), _REAL_ASSISTANT["error"])
    # The assistant mark alone (the SDK raised before a result came).
    assert rlh.ended_on_rate_limit(None, "rate_limit")
    # The result text alone: "(429)" with "rate limit".
    assert rlh.ended_on_rate_limit(_refused_result(), None)


def test_rate_limit_not_detected_for_other_endings():
    assert not rlh.ended_on_rate_limit(None, None)
    assert not rlh.ended_on_rate_limit(_ok_result(), None)
    # The wake went on after a refusal and ended on a good result.
    assert not rlh.ended_on_rate_limit(_ok_result(), "rate_limit")
    credits = SimpleNamespace(
        is_error=True,
        result="API Error: Usage credits ran out before the response was finished.",
        api_error_status=None,
    )
    assert not rlh.ended_on_rate_limit(credits, None)
    other_429 = SimpleNamespace(
        is_error=True, result="API Error: (429) something else", api_error_status=429
    )
    assert not rlh.ended_on_rate_limit(other_429, None)


# ── acceptance 1: the wake writes the hold for its own holder ──────────


@pytest.mark.parametrize("instance", [0, 3])
def test_rate_limit_ending_writes_hold_for_own_holder(tmp_path, monkeypatch, instance):
    track_dir, own_dir = _wake_setup(tmp_path, monkeypatch, instance)
    ended = 1_797_525_009

    hold = wake._apply_rate_limit_hold(
        False, _refused_result(), "rate_limit", "wake-1", now=ended
    )

    assert hold is not None and hold.count == 1
    assert hold.until == ended + 300
    path = own_dir / "state" / "rate-limit-hold.json"
    data = json.loads(path.read_text())
    assert data["count"] == 1
    assert data["last_ended_at"] == ended
    assert data["until"] == ended + 300
    assert data["hold_seconds"] == 300
    assert data["wake_id"] == "wake-1"
    assert "(429)" in data["last_error"]
    # No other holder of the track got one.
    others = [p for p in track_dir.rglob("rate-limit-hold.json") if p != path]
    assert others == []
    # Not the crash back-off file.
    assert not list(track_dir.rglob(".crash-backoff.timestamp"))


def test_rate_limit_ending_after_some_turns_counts(tmp_path, monkeypatch):
    _, own_dir = _wake_setup(tmp_path, monkeypatch, 0)
    after_turns = SimpleNamespace(**{**_REAL_RESULT, "num_turns": 41, "total_cost_usd": 3.2})
    hold = wake._apply_rate_limit_hold(False, after_turns, "rate_limit", "w", now=1000)
    assert hold is not None and hold.count == 1 and hold.until == 1300


# ── acceptance 3: 300, 600, 900, 900 ───────────────────────────────────


def test_rate_limit_endings_in_a_row_give_300_600_900_900(tmp_path, monkeypatch):
    _wake_setup(tmp_path, monkeypatch, 2)
    seen = []
    now = 10_000
    for _ in range(4):
        hold = wake._apply_rate_limit_hold(
            False, _refused_result(), "rate_limit", "w", now=now
        )
        seen.append((hold.count, hold.until - now))
        now = hold.until + 5  # the next wake starts after the hold and is refused
    assert seen == [(1, 300), (2, 600), (3, 900), (4, 900)]


# ── acceptance 4: any other ending removes the hold and its count ──────


@pytest.mark.parametrize(
    "sleep_called, final_result",
    [
        (True, _ok_result()),      # the sleep tool
        (False, _ok_result()),     # a budget stop: the loop broke, no error result
        (False, None),             # stopped before any result
    ],
)
def test_other_ending_leaves_no_hold_and_no_count(
    tmp_path, monkeypatch, sleep_called, final_result
):
    _, own_dir = _wake_setup(tmp_path, monkeypatch, 4)
    wake._apply_rate_limit_hold(False, _refused_result(), "rate_limit", "w", now=100)
    wake._apply_rate_limit_hold(False, _refused_result(), "rate_limit", "w", now=800)
    assert rlh.read(own_dir / "state").count == 2

    assert wake._apply_rate_limit_hold(sleep_called, final_result, None, "w") is None

    assert not (own_dir / "state" / "rate-limit-hold.json").exists()
    # The count starts again at 1.
    again = wake._apply_rate_limit_hold(False, _refused_result(), "rate_limit", "w", now=5000)
    assert again.count == 1 and again.until == 5300


# ── acceptance 2: the hold wins over backlog, then ends ────────────────


@pytest.mark.parametrize("instance", [0, 2])
def test_rate_limit_hold_wins_over_followup_and_past_next_wake_by(tick_root, instance):
    track_dir, started = tick_root
    holder_dir = track_dir if instance == 0 else track_dir / ".instances" / str(instance)
    _give_backlog(holder_dir)
    state_dir = rlh.state_dir_for(track_dir, instance)

    # Without a hold this backlog starts the holder.
    tick.fire_if_signal_cli("t", instance)
    assert started.count == 1

    # Inside the hold: not started.
    rlh.record_ending(state_dir, "refused", "w", now=time.time())
    tick.fire_if_signal_cli("t", instance)
    tick.fire_if_signal_cli("t", instance)
    assert started.count == 1

    # After the hold ends: started.  The file is still there (the count
    # is kept until a wake ends another way), but it no longer holds.
    rlh.clear(state_dir)
    rlh.record_ending(state_dir, "refused", "w", now=time.time() - 301)
    assert rlh.read(state_dir) is not None and rlh.active(state_dir) is None
    tick.fire_if_signal_cli("t", instance)
    assert started.count == 2


def test_rate_limit_hold_skip_is_recorded_as_a_skip_for_instance_0(tick_root):
    track_dir, started = tick_root
    _give_backlog(track_dir)
    rlh.record_ending(rlh.state_dir_for(track_dir, 0), "refused", "w", now=time.time())

    tick.fire_if_signal_cli("t", 0)

    assert started.count == 0
    assert (track_dir / "dispatch-skip-count.txt").read_text().strip() == "1"


def test_rate_limit_hold_of_one_holder_does_not_hold_another(tick_root):
    track_dir, started = tick_root
    _give_backlog(track_dir)
    _give_backlog(track_dir / ".instances" / "1")
    rlh.record_ending(rlh.state_dir_for(track_dir, 1), "refused", "w", now=time.time())

    tick.fire_if_signal_cli("t", 1)
    assert started.count == 0
    tick.fire_if_signal_cli("t", 0)
    assert started.count == 1


# ── acceptance 6: one tick-log line per hold ───────────────────────────


@pytest.mark.parametrize("instance, holder", [(0, "t"), (2, "t/n2")])
def test_rate_limit_hold_logs_one_line_across_three_ticks(
    tick_root, capsys, instance, holder
):
    track_dir, started = tick_root
    holder_dir = track_dir if instance == 0 else track_dir / ".instances" / str(instance)
    _give_backlog(holder_dir)
    state_dir = rlh.state_dir_for(track_dir, instance)
    rlh.record_ending(state_dir, "refused", "w", now=time.time() - 400)
    hold = rlh.record_ending(state_dir, "refused", "w", now=time.time())
    capsys.readouterr()

    for _ in range(3):
        tick.fire_if_signal_cli("t", instance)

    lines = [ln for ln in capsys.readouterr().out.splitlines() if "held:" in ln]
    ends = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(hold.until))
    assert lines == [
        f"[{holder}] held: model API rate limit, hold ends {ends}, "
        f"2 such endings in a row"
    ]
    assert started.count == 0

    # A new hold of the same holder gets its own line.
    rlh.record_ending(state_dir, "refused", "w", now=time.time() + 1)
    tick.fire_if_signal_cli("t", instance)
    tick.fire_if_signal_cli("t", instance)
    again = [ln for ln in capsys.readouterr().out.splitlines() if "held:" in ln]
    assert len(again) == 1 and "3 such endings in a row" in again[0]


# ── acceptance 5: a wake started by hand is not held ───────────────────


def test_wake_started_by_hand_starts_inside_a_rate_limit_hold(tmp_path, monkeypatch):
    from agent.cli.ops import wake as ops_wake

    tracks = tmp_path / "tracks"
    track_dir = tracks / "t"
    track_dir.mkdir(parents=True)
    _give_backlog(track_dir)
    state_dir = rlh.state_dir_for(track_dir, 0)
    rlh.record_ending(state_dir, "refused", "w", now=time.time())
    assert rlh.active(state_dir) is not None

    spawned = []

    class FakePopen:
        pid = 4242

        def __init__(self, cmd, **_kw):
            spawned.append(cmd)

    monkeypatch.setattr(ops_wake, "TRACKS_DIR", tracks)
    monkeypatch.setattr(ops_wake.subprocess, "Popen", FakePopen)
    monkeypatch.setattr(ops_wake, "Path", lambda _p: tmp_path / "start.log")

    out = ops_wake.start_wake("t")

    assert out["ok"] is True, out
    assert len(spawned) == 1 and spawned[0][-2:] == ["-m", "agent.runtime.wake"]
    # The hand start did not remove the hold either: the dispatcher
    # still waits for it.
    assert rlh.active(state_dir) is not None


# ── routing: a held instance is not given new mail ─────────────────────


def _hold_instance(track_dir: Path, n: int) -> None:
    rlh.record_ending(rlh.state_dir_for(track_dir, n), "refused", "w", now=time.time())


def test_rate_limit_held_instance_is_not_a_free_slot(tmp_path):
    track_dir = tmp_path / "t"
    track_dir.mkdir()
    assert dispatch._next_free_instance(track_dir, 4) == 1

    _hold_instance(track_dir, 1)

    assert dispatch._is_instance_rate_limit_held(track_dir, 1) is True
    assert dispatch._is_instance_rate_limit_held(track_dir, 2) is False
    assert dispatch._next_free_instance(track_dir, 4) == 2
    # Not confused with the crash back-off.
    assert dispatch._is_instance_in_crash_backoff(track_dir, 1) is False


def test_rate_limit_held_instance_0_new_mail_goes_to_a_free_instance(tmp_path):
    track_dir = tmp_path / "t"
    track_dir.mkdir()
    log = track_dir / ".routing-log.jsonl"
    args = ("m1", {"subject": "new work"}, "body", track_dir, 3, log)
    assert dispatch._pick_instance(*args) == (0, "auto")

    _hold_instance(track_dir, 0)
    assert dispatch._pick_instance(*args) == (1, "auto")

    # Every instance held: the message waits in the shared inbox.
    _hold_instance(track_dir, 1)
    _hold_instance(track_dir, 2)
    assert dispatch._pick_instance(*args) == (None, "wait")

    # A hold that has ended frees the instance.
    rlh.clear(rlh.state_dir_for(track_dir, 2))
    rlh.record_ending(
        rlh.state_dir_for(track_dir, 2), "refused", "w", now=time.time() - 301
    )
    assert dispatch._pick_instance(*args) == (2, "auto")


def test_unreadable_rate_limit_hold_file_holds_nobody(tick_root):
    track_dir, started = tick_root
    _give_backlog(track_dir)
    state_dir = rlh.state_dir_for(track_dir, 0)
    state_dir.mkdir(parents=True)
    (state_dir / "rate-limit-hold.json").write_text("{not json")

    assert dispatch._is_instance_rate_limit_held(track_dir, 0) is False
    tick.fire_if_signal_cli("t", 0)
    assert started.count == 1
