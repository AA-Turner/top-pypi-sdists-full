# @scry.entry
# id: code.dispatch-signal-precheck~87c33805
# kind: code
# status: active
# weight: 0.85
# tags:
#   - "topic:dispatch"
#   - "dispatch"
#   - "topic:signal-precheck"
#   - "signal-precheck"
#   - "topic:cpu-load"
#   - "cpu-load"
#   - "scope:runtime"
#   - "runtime"
#   - "RN1"
#   - "procs"
# summary: >
#   The dispatcher's in-process signal precheck (unit RN1 of
#   design.secondary-replica-boxes~6455c0c3, U1 of the CPU opinion
#   report.wake-n7-box-cpu-load-opinion~a7f82d43). holder_needs_check
#   reads one holder's signals in the dispatcher process: a dead or
#   unreadable wake.lock, an active crash-wait mark, unread inbox mail,
#   an open followup, an elapsed next-wake-by, and for n=0 the dp_decide
#   verdict (liveness counter included), due scheduled tasks, main's
#   legacy signals, and the track's goal-pursuit deliverables or
#   health-probe catalog entries. A check process is started only when
#   one of these holds. A quiet n=0 holder records its own skip here
#   (FR6 heartbeat line + FR5 counter via dp_apply_decision), so the
#   daily liveness fire still comes; a quiet instance has no side
#   effects to preserve. The check process stays the authority once
#   started: crash wait, rate-limit hold, load gate, wake cap, pre-wake
#   gate and lock are read there. Also: dispatcher burst, procs=267,
#   fire-if-signal per instance, in-process check, quiet tick,
#   gp_active_tracks, hp_owner_tracks, holder_needs_check, skip counter
#   in the dispatcher, liveness preserved, dead lock spawn.
# rationale: >
#   Before this, every tick started one Python check process per track
#   instance (about 267 a minute, 0.8 cores, about 6 of the 1-minute
#   load average), and the load gate then held new wakes on the
#   dispatcher's own burst.
# applies: >
#   changing the dispatcher's start pass, debugging why a holder was
#   not checked on a tick, changing what counts as a wake signal,
#   reading why procs= fell, adding a new fire signal source
# seeded_questions:
#   - "Why does the dispatcher no longer start a check for every instance?"
#   - "What signals does the dispatcher read in its own process?"
#   - "Does the daily liveness wake still fire with the precheck?"
#   - "dispatcher signal precheck RN1"
#   - "holder_needs_check quiet tick skip counter"
#   - "procs= under 30 quiet tick"
# @scry.entry.end
"""In-process signal precheck for the dispatcher's start pass.

Unit RN1 of design.secondary-replica-boxes~6455c0c3 (U1 of
report.wake-n7-box-cpu-load-opinion~a7f82d43): the dispatcher reads
each holder's signals itself and starts a ``fire-if-signal`` check
process only for a holder with a signal or a dead lock.

The precheck is deliberately conservative: every source that can turn
a tick into a wake start, and every side effect a quiet check would
have, is accounted for. The check process is unchanged and stays the
authority once started — crash wait, rate-limit hold, load gate, wake
cap, the pre-wake gate and the wake lock are all read there.
"""
from __future__ import annotations

from pathlib import Path


def gp_active_tracks() -> set[str]:
    """Tracks with an active scoped deliverable carrying acceptance.

    The same gate as gp_signal._iter_active_scoped_with_acceptance,
    read once for the whole tick instead of once per track. The check
    process runs the goal-pursuit probe and bolt-on phases for these
    tracks; for every other track those phases iterate nothing and
    cannot fire, so skipping the check loses nothing.
    """
    tracks: set[str] = set()
    try:
        from agent.runtime.deliverable import a_marker  # noqa: PLC0415

        base = a_marker.DELIVERABLES_DIR
        if not base.exists():
            return tracks
        for path in sorted(base.glob("deliverable.*.md")):
            try:
                marker = a_marker.load_marker(path.stem)
            except Exception:  # noqa: BLE001
                continue
            extras = marker.extras or {}
            if (
                extras.get("shape") == "scoped"
                and extras.get("lifecycle") == "active"
                and "acceptance" in extras
                and extras.get("track")
            ):
                tracks.add(str(extras["track"]))
    except Exception:  # noqa: BLE001
        pass
    return tracks


def hp_owner_tracks(root: Path) -> set[str]:
    """Tracks that own a health-probe catalog entry under ``root``.

    The check process runs the S3gp generator phase for these tracks;
    with no entry for the track the phase does nothing.
    """
    tracks: set[str] = set()
    try:
        from agent.lib import hp_generator  # noqa: PLC0415

        catalog = hp_generator.get_catalog_for_tick(root)
        if catalog is not None:
            for entry in catalog.entries:
                owner = getattr(entry, "owning_track", None)
                if owner:
                    tracks.add(str(owner))
    except Exception:  # noqa: BLE001
        pass
    return tracks


def holder_needs_check(
    track: str,
    track_dir: Path,
    instance_n: int,
    *,
    root: Path,
    now: int,
    gp_tracks: set[str],
    hp_tracks: set[str],
    load_held: bool = False,
) -> bool:
    """True when this holder's check process must run this tick.

    False means the holder is quiet and no check is started. A quiet
    instance (n>=1) has no side effects to preserve: its check would
    return before any write. A quiet track (n=0) records its skip here
    — the FR6 heartbeat skip line and the FR5 counter increment, via
    dp_apply_decision — exactly as the check process would, so the
    daily liveness fire (counter >= DP_DORMANCY_THRESHOLD_N) still
    comes and the heartbeat's skip lines stay unbroken.

    Any error reads as "needs a check": a broken precheck must never
    keep a holder from starting.
    """
    from agent.lib import tick as _tick  # noqa: PLC0415
    from agent.runtime.lib import crash_wait as _cw  # noqa: PLC0415

    holder = (
        track_dir if instance_n == 0
        else track_dir / ".instances" / str(instance_n)
    )
    if instance_n >= 1:
        # The check process creates the instance folder; keep that.
        try:
            holder.mkdir(parents=True, exist_ok=True)
        except OSError:
            return True

    # A lock that names a dead process (or no process) is the check's
    # to reap: the crash wait starts there and the track.recovered
    # event is emitted there. A live lock means a wake is running; the
    # holder still gets its signal read below, and a fire found there
    # ends in lock contention in the check, as it does today.
    lock = holder / "wake.lock"
    if lock.exists():
        pid = _cw.lock_pid(lock)
        if pid is None or not _cw.pid_alive(pid):
            return True

    # An active crash wait: the check prints the wait's one tick-log
    # line (note_once) and records the skip; let it run.
    try:
        if _cw.current(holder, now) is not None:
            return True
    except Exception:  # noqa: BLE001
        return True

    if instance_n >= 1:
        if (
            _tick._dp_inbox_unread(holder / "inbox")
            or _tick._dp_followup_open(holder / "followup")
            or _tick._dp_next_wake_by_elapsed(
                holder / "next-wake-by.timestamp", now
            )
        ):
            return True
        return False

    # n=0. Step 1 of the check: due scheduled tasks, which may write
    # mail this same tick (DR6 same-tick self-targeting).
    try:
        _tick._fire_scheduled_tasks(track_dir, load_held=load_held)
    except Exception:  # noqa: BLE001
        return True  # let the check run the scheduler itself

    decision = _tick.dp_decide(track, now, root=root)
    if decision.fire:
        return True
    if track == "main":
        try:
            if _tick._check_main_legacy_signals(root):
                return True
        except Exception:  # noqa: BLE001
            return True
    if track in gp_tracks or track in hp_tracks:
        return True

    # Quiet: record the skip as the check process would (FR5 + FR6).
    try:
        _tick.dp_apply_decision(decision, root=root)
    except Exception:  # noqa: BLE001
        pass
    return False
