# @scry.entry
# id: code.test-dispatch-paused-mail-alert~637234d4
# kind: code
# status: active
# weight: 0.85
# tags:
#   - "topic:dispatch"
#   - "dispatch"
#   - "topic:manual-flag"
#   - "manual-flag"
#   - "topic:paused-track"
#   - "paused-track"
#   - "topic:fr10"
#   - "fr10"
#   - "scope:substrate"
#   - "substrate"
#   - "pytest"
# summary: >
#   Tests that dispatch._fire_tracks runs the paused-track mail alert
#   (FR10 of spec.dispatch-precheck, _dp_manual_escalation in
#   agent/lib/tick.py) for every paused track before it skips the track.
#   Covers: one alert and a sentinel for mail newer than manual.flag, no
#   check process started, the flag untouched; no second alert without
#   new mail and one more after newer mail; one alert when
#   fire_if_signal_cli probes the same track in the same tick; no alert
#   for mail older than the flag, for a human.flag track that is not
#   paused, or for the track named originator; one alert for a track
#   with both flags; a probe error does not stop the pass; a linked
#   project with no originator track alerts the orchestrator's
#   originator inbox; a track with only disabled.flag is probed and
#   gets no alert. Also: paused track mail alert, manual-flag-deadlock,
#   manual-flag-escalated.sentinel, inbox deadlock, _paused_mail_alert,
#   _fire_tracks is_manual skip, ACTION NEEDED unread messages.
# rationale: >
#   Before reflect-mcp 0.10.176 the dispatcher skipped a paused track
#   before starting the check that holds the alert, so mail sent to a
#   paused track was reported to the originator for four tracks only,
#   by accident of a linked project sharing their names.
# applies: >
#   changing dispatch._fire_tracks, changing how paused tracks are
#   skipped, changing _dp_manual_escalation or its sentinel, debugging a
#   missing or repeated paused-track mail alert
# seeded_questions:
#   - "Does the dispatcher alert the originator when a paused track gets mail?"
#   - "Where is FR10 manual escalation tested for the dispatcher?"
#   - "paused track mail alert test"
#   - "why did no manual-flag-deadlock alert fire for a paused track"
# implements: ["spec.dispatch-precheck~c8d8dff4#FR10"]
# @scry.entry.end
"""The dispatcher runs the paused-track mail alert (FR10) itself.

`_fire_tracks` skips a paused track before it starts the track's check
process, and the alert lived only inside that check.  These tests pin
the call `_fire_tracks` now makes for every paused track.
"""
from __future__ import annotations

import os
import time
from pathlib import Path

import pytest

import agent.runtime.dispatch as dispatch
from agent.lib import tick

NOW = int(time.time())
FLAG_AT = NOW - 1000     # when the track was paused
BEFORE_FLAG = NOW - 2000
AFTER_FLAG = NOW - 500


def _touch(path: Path, mtime: int, text: str = "x\n") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    os.utime(path, (mtime, mtime))
    return path


def _tracks_base(root: Path) -> Path:
    base = root / "agent" / "runtime" / "tracks"
    base.mkdir(parents=True, exist_ok=True)
    return base


def _originator(root: Path) -> Path:
    """The project's originator track; returns its inbox."""
    orig = _tracks_base(root) / "originator"
    (orig / "inbox").mkdir(parents=True, exist_ok=True)
    (orig / "human.flag").write_text("", encoding="utf-8")
    return orig / "inbox"


def _track(root: Path, name: str, *, flags: tuple[str, ...] = ("manual.flag",),
           mail: tuple[int, ...] = ()) -> Path:
    """A track with the given flag files (each dated FLAG_AT) and one
    inbox message per mtime in ``mail``."""
    td = _tracks_base(root) / name
    td.mkdir(parents=True, exist_ok=True)
    (td / "wake.md").write_text("# track\n", encoding="utf-8")
    for flag in flags:
        _touch(td / flag, FLAG_AT, "")
    for i, mtime in enumerate(mail):
        _touch(td / "inbox" / f"msg-{i}.md", mtime)
    return td


def _alerts(inbox: Path, track: str | None = None) -> list[Path]:
    pattern = f"*-{track}-manual-flag-deadlock-*.md" if track \
        else "*-manual-flag-deadlock-*.md"
    return sorted(inbox.glob(pattern))


SENTINEL = "manual-flag-escalated.sentinel"


@pytest.fixture
def started(monkeypatch, tmp_path):
    """Record every check process _fire_tracks starts, and keep its
    tick logs out of /tmp."""
    calls: list[list] = []

    class _CapturePopen:
        def __init__(self, cmd, **_kw):
            calls.append(list(cmd))

    monkeypatch.setattr(dispatch.subprocess, "Popen", _CapturePopen)
    logs = tmp_path / "tick-logs"
    logs.mkdir()
    monkeypatch.setattr(dispatch, "_TICK_LOG_DIR", str(logs))
    monkeypatch.setattr(dispatch, "_load_track_config", lambda _td: {})
    return calls


@pytest.fixture
def root(monkeypatch, tmp_path):
    r = tmp_path / "root"
    r.mkdir()
    # No test may write an alert into the live originator inbox.
    monkeypatch.setattr(dispatch, "PROJECT_ROOT", r)
    return r


# a ---------------------------------------------------------------------

def test_paused_track_with_mail_newer_than_flag_gets_one_alert(root, started):
    inbox = _originator(root)
    td = _track(root, "paused", mail=(AFTER_FLAG,))
    flag_before = (td / "manual.flag").stat().st_mtime_ns

    dispatch._fire_tracks(_tracks_base(root))

    alerts = _alerts(inbox, "paused")
    assert len(alerts) == 1
    body = alerts[0].read_text(encoding="utf-8")
    assert "paused has 1 unread message(s) but manual.flag is set" in body
    assert "msg-0.md" in body
    assert (td / SENTINEL).exists()
    assert started == [], "no check process is started for a paused track"
    assert (td / "manual.flag").stat().st_mtime_ns == flag_before
    assert (td / "manual.flag").read_text(encoding="utf-8") == ""
    assert (td / "inbox" / "msg-0.md").exists(), "the mail is left in place"


# b ---------------------------------------------------------------------

def test_no_second_alert_without_new_mail_and_one_more_after_newer_mail(
        root, started):
    inbox = _originator(root)
    td = _track(root, "paused", mail=(AFTER_FLAG,))
    base = _tracks_base(root)

    dispatch._fire_tracks(base)
    assert len(_alerts(inbox, "paused")) == 1

    dispatch._fire_tracks(base)
    assert len(_alerts(inbox, "paused")) == 1, "same batch, no second alert"

    # The first alert went out 400 s ago; a message arrived 100 s ago.
    os.utime(td / SENTINEL, (NOW - 400, NOW - 400))
    _touch(td / "inbox" / "msg-later.md", NOW - 100)
    # Alert file names carry the second they were written in.
    for old in _alerts(inbox, "paused"):
        old.rename(old.with_name("0000-" + old.name))

    dispatch._fire_tracks(base)
    alerts = _alerts(inbox, "paused")
    assert len(alerts) == 2
    newest = [a for a in alerts if not a.name.startswith("0000-")]
    assert len(newest) == 1
    assert "paused has 2 unread message(s)" in newest[0].read_text(
        encoding="utf-8")

    dispatch._fire_tracks(base)
    assert len(_alerts(inbox, "paused")) == 2


# c ---------------------------------------------------------------------

def test_fire_tracks_then_fire_if_signal_in_one_tick_writes_one_alert(
        root, started, monkeypatch, capsys):
    inbox = _originator(root)
    td = _track(root, "paused", mail=(AFTER_FLAG,))

    dispatch._fire_tracks(_tracks_base(root))
    assert len(_alerts(inbox, "paused")) == 1
    sentinel_before = (td / SENTINEL).read_text(encoding="utf-8")

    # The check process's own step 0, run against the same track.
    monkeypatch.setenv("REFLECT_PROJECT_ROOT", str(root))
    assert tick.fire_if_signal_cli("paused") == 0
    assert "skip: manual.flag present" in capsys.readouterr().out

    assert len(_alerts(inbox, "paused")) == 1
    assert (td / SENTINEL).read_text(encoding="utf-8") == sentinel_before


def test_fire_if_signal_then_fire_tracks_in_one_tick_writes_one_alert(
        root, started, monkeypatch):
    inbox = _originator(root)
    _track(root, "paused", mail=(AFTER_FLAG,))

    monkeypatch.setenv("REFLECT_PROJECT_ROOT", str(root))
    assert tick.fire_if_signal_cli("paused") == 0
    assert len(_alerts(inbox, "paused")) == 1

    dispatch._fire_tracks(_tracks_base(root))
    assert len(_alerts(inbox, "paused")) == 1


# d ---------------------------------------------------------------------

def test_paused_track_whose_mail_predates_the_flag_gets_no_alert(
        root, started):
    inbox = _originator(root)
    td = _track(root, "paused", mail=(BEFORE_FLAG, BEFORE_FLAG + 10))

    dispatch._fire_tracks(_tracks_base(root))

    assert _alerts(inbox) == []
    assert not (td / SENTINEL).exists()
    assert started == []


def test_paused_track_with_empty_inbox_gets_no_alert(root, started):
    inbox = _originator(root)
    td = _track(root, "paused")

    dispatch._fire_tracks(_tracks_base(root))

    assert _alerts(inbox) == []
    assert not (td / SENTINEL).exists()


# e ---------------------------------------------------------------------

def test_human_track_that_is_not_paused_gets_no_alert(root, started):
    inbox = _originator(root)
    td = _track(root, "person", flags=("human.flag",), mail=(AFTER_FLAG,))

    dispatch._fire_tracks(_tracks_base(root))

    assert _alerts(inbox) == []
    assert not (td / SENTINEL).exists()
    assert started == [], "a human track is never started"


@pytest.mark.parametrize("flags", [
    ("human.flag",),
    ("human.flag", "manual.flag"),
    ("manual.flag",),
    ("human.flag", "manual.flag", "disabled.flag"),
])
def test_originator_track_is_never_probed(root, started, flags):
    inbox = _originator(root)
    orig = inbox.parent
    for flag in flags:
        _touch(orig / flag, FLAG_AT, "")
    _touch(inbox / "report-from-a-track.md", AFTER_FLAG)

    dispatch._fire_tracks(_tracks_base(root))

    assert _alerts(inbox) == []
    assert not (orig / SENTINEL).exists()


# f ---------------------------------------------------------------------

def test_track_with_both_flags_and_new_mail_gets_one_alert(root, started):
    inbox = _originator(root)
    td = _track(root, "main", flags=("human.flag", "manual.flag"),
                mail=(AFTER_FLAG,))
    base = _tracks_base(root)

    dispatch._fire_tracks(base)
    dispatch._fire_tracks(base)

    assert len(_alerts(inbox, "main")) == 1
    assert (td / SENTINEL).exists()
    assert started == []


# g ---------------------------------------------------------------------

def test_probe_error_does_not_stop_the_pass(root, started, monkeypatch,
                                            capsys):
    inbox = _originator(root)
    _track(root, "a-broken", mail=(AFTER_FLAG,))
    later = _track(root, "b-paused", mail=(AFTER_FLAG,))
    # RN1: a live track with no signal gets no check process; give
    # c-live mail so the pass starts it after the failing probe.
    _track(root, "c-live", flags=(), mail=(AFTER_FLAG,))
    real = tick._dp_manual_escalation
    probed: list[str] = []

    def _probe(track, track_dir, alert_root):
        probed.append(track)
        if track == "a-broken":
            raise RuntimeError("probe blew up")
        return real(track, track_dir, alert_root)

    monkeypatch.setattr(tick, "_dp_manual_escalation", _probe)
    monkeypatch.setattr(dispatch, "_project_root_for_track", lambda _td: root)

    dispatch._fire_tracks(_tracks_base(root))

    assert probed == ["a-broken", "b-paused"]
    assert len(_alerts(inbox, "b-paused")) == 1
    assert (later / SENTINEL).exists()
    assert _alerts(inbox, "a-broken") == []
    assert len(started) == 1, "the track after the failing one is started"
    assert "c-live" in started[0]
    err = capsys.readouterr().err
    assert "paused-track mail alert failed for a-broken" in err
    assert "probe blew up" in err


# where the alert goes -----------------------------------------------------

def test_linked_project_with_originator_track_alerts_its_own_originator(
        root, started, tmp_path):
    orchestrator_inbox = _originator(root)
    project = tmp_path / "linked-with-originator"
    project_inbox = _originator(project)
    _track(project, "paused", mail=(AFTER_FLAG,))

    dispatch._fire_tracks(_tracks_base(project))

    assert len(_alerts(project_inbox, "paused")) == 1
    assert _alerts(orchestrator_inbox) == []


def test_linked_project_without_originator_track_alerts_the_orchestrator(
        root, started, tmp_path):
    orchestrator_inbox = _originator(root)
    project = tmp_path / "linked-no-originator"
    td = _track(project, "paused", mail=(AFTER_FLAG,))

    dispatch._fire_tracks(_tracks_base(project))
    dispatch._fire_tracks(_tracks_base(project))

    assert len(_alerts(orchestrator_inbox, "paused")) == 1
    assert (td / SENTINEL).exists()
    assert not (_tracks_base(project) / "originator").exists(), \
        "no originator folder is created in a project that has none"


# legacy flag ---------------------------------------------------------------

def test_track_with_only_legacy_disabled_flag_is_probed_and_not_alerted(
        root, started, monkeypatch):
    """FR10 reads manual.flag's time and "does not fire when T is
    disabled": the dispatcher calls the probe, the probe writes nothing."""
    inbox = _originator(root)
    td = _track(root, "legacy", flags=("disabled.flag",), mail=(AFTER_FLAG,))
    real = tick._dp_manual_escalation
    probed: list[str] = []

    def _probe(track, track_dir, alert_root):
        probed.append(track)
        return real(track, track_dir, alert_root)

    monkeypatch.setattr(tick, "_dp_manual_escalation", _probe)

    dispatch._fire_tracks(_tracks_base(root))

    assert probed == ["legacy"]
    assert _alerts(inbox) == []
    assert not (td / SENTINEL).exists()
    assert started == []
