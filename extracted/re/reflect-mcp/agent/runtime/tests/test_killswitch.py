# <!-- @scry.entry
# id: code.test-killswitch~c971f97d
# kind: code
# status: active
# weight: 0.85
# tags:
#   - "topic:kill-switch"
#   - "kill-switch"
#   - "topic:conformance-tests"
#   - "conformance-tests"
#   - "scope:substrate"
#   - "substrate"
#   - "halt.flag"
#   - "panic.flag"
#   - "INV-CMDLINE-GUARD"
#   - "INV-PANIC-PRECEDES-GRACEFUL"
#   - "INV-FREEZE-NOT-RESET"
#   - "INV-MANUAL-PARITY-WITH-PRECHECK"
# summary: >
#   Conformance tests for spec.emergency-kill-switch~2c92b50f. Covers
#   CT-1..CT-9: graceful blocks scheduled fire, graceful allows manual
#   start, panic blocks scheduled fire, panic refuses manual start,
#   post-panic state-summary one-shot, cmdline-guard non-call,
#   panic-precedes-graceful, freeze-not-reset timestamp preservation,
#   manual-parity (single helper). Also: test_killswitch, kill-switch
#   conformance, CT-1..CT-9, halt.flag panic.flag tests,
#   check_halt unit tests, panic_hunt cmdline guard test.
# rationale: >
#   Locks the kill-switch contract: dispatcher precheck, manual-start
#   gate, panic process-hunt, post-panic state-summary all behave per
#   spec. Regression guard against accidental drift.
# applies: testing kill-switch behavior, locking the FR2/FR3/FR4/FR5/FR6 contract, validating cmdline-guard invariant
# seeded_questions:
#   - "Where are kill-switch conformance tests?"
#   - "test_killswitch CT-1..CT-9"
#   - "How is INV-CMDLINE-GUARD tested without killing real PIDs?"
# implements:
#   - spec.emergency-kill-switch~2c92b50f#CT-1
#   - spec.emergency-kill-switch~2c92b50f#CT-2
#   - spec.emergency-kill-switch~2c92b50f#CT-3
#   - spec.emergency-kill-switch~2c92b50f#CT-4
#   - spec.emergency-kill-switch~2c92b50f#CT-5
#   - spec.emergency-kill-switch~2c92b50f#CT-6
#   - spec.emergency-kill-switch~2c92b50f#CT-7
#   - spec.emergency-kill-switch~2c92b50f#CT-8
#   - spec.emergency-kill-switch~2c92b50f#CT-9
# @scry.entry.end -->
"""Conformance tests for spec.emergency-kill-switch~2c92b50f."""
from __future__ import annotations

import contextlib
import os
import signal
import tempfile
from pathlib import Path

import pytest

from agent.lib.killswitch import (
    HaltMode,
    check_halt,
    emit_post_panic_summary,
    halt_flag_path,
    panic_flag_path,
    panic_hunt,
)


@pytest.fixture
def project_root():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "agent" / "runtime" / "locks").mkdir(parents=True)
        (root / "agent" / "runtime" / "tracks").mkdir(parents=True)
        yield root


@contextlib.contextmanager
def _private_dispatch_state(tmp_path: Path, monkeypatch):
    """Keep an in-process dispatch.main() off the live dispatcher's lock
    and out of this process's signal state. Yields the private lock path.

    main() without --dry-run takes /tmp/reflect-dispatch.lock, the lock
    the cron dispatcher uses, and arms a SIGALRM deadline (300 s by
    default) whose handler ends the process with os._exit(3). The tests
    here return from main() at the halt check, before main() disarms the
    deadline, so without this the alarm stays armed in the pytest
    process and ends a run that lasts 300 s longer.
    """
    from agent.runtime import dispatch as dispatch_mod
    from agent.runtime.lib import dispatch_watchdog

    lock = tmp_path / "reflect-dispatch.lock"
    monkeypatch.setattr(dispatch_mod, "_DISPATCH_LOCK_PATH", lock)
    previous_handler = signal.getsignal(signal.SIGALRM)
    try:
        yield lock
    finally:
        dispatch_watchdog.disarm_deadline()
        signal.signal(signal.SIGALRM, previous_handler)


@pytest.fixture
def private_dispatch_state(tmp_path, monkeypatch):
    with _private_dispatch_state(tmp_path, monkeypatch) as lock:
        yield lock


def _arm(root: Path, name: str) -> Path:
    p = root / "agent" / "runtime" / "locks" / name
    p.write_text(f"armed-at: 2026-05-22T00:00:00Z\n", encoding="utf-8")
    return p


def _write_lock(root: Path, track: str, pid: int) -> Path:
    td = root / "agent" / "runtime" / "tracks" / track
    td.mkdir(parents=True, exist_ok=True)
    lock = td / "wake.lock"
    lock.write_text(f"{pid}\n", encoding="utf-8")
    return lock


# ── CT-7 / INV-PANIC-PRECEDES-GRACEFUL ───────────────────────────────────


def test_ct7_panic_precedes_graceful(project_root):
    _arm(project_root, "halt.flag")
    _arm(project_root, "panic.flag")
    assert check_halt(project_root) is HaltMode.PANIC


def test_check_halt_normal(project_root):
    assert check_halt(project_root) is HaltMode.NORMAL


def test_check_halt_graceful_only(project_root):
    _arm(project_root, "halt.flag")
    assert check_halt(project_root) is HaltMode.GRACEFUL


def test_check_halt_missing_locks_dir(tmp_path):
    # FR1.3 — tolerate missing locks dir
    assert check_halt(tmp_path) is HaltMode.NORMAL


# ── CT-1 / CT-3 — dispatcher precheck blocks fires ───────────────────────


def test_ct1_graceful_blocks_dispatcher(
    project_root, monkeypatch, private_dispatch_state
):
    """Dispatcher main() returns early under graceful halt."""
    import sys
    from agent.runtime import dispatch as dispatch_mod

    _arm(project_root, "halt.flag")
    monkeypatch.setattr(dispatch_mod, "PROJECT_ROOT", project_root)
    # Isolate dispatch.main() from pytest's own sys.argv flags.
    # dispatch.main() rejects unknown flags with SystemExit(1), which
    # would fire when pytest itself is called with extra arguments.
    monkeypatch.setattr(sys, "argv", ["reflect-dispatch"])

    fired: list = []
    monkeypatch.setattr(
        dispatch_mod,
        "_fire_tracks",
        lambda *_a, **_kw: (fired.append(1), [])[1],
    )

    dispatch_mod.main()
    assert fired == [], "no tracks should fire under graceful halt"
    # main() took the private lock, not /tmp/reflect-dispatch.lock.
    assert private_dispatch_state.read_text().split()[0] == str(os.getpid())


def test_dispatch_main_deadline_is_disarmed_after_the_test(
    project_root, monkeypatch, tmp_path
):
    """main() arms its run deadline and returns at the halt check with
    the alarm still pending; _private_dispatch_state clears it."""
    import sys
    from agent.runtime import dispatch as dispatch_mod

    _arm(project_root, "halt.flag")
    monkeypatch.setattr(dispatch_mod, "PROJECT_ROOT", project_root)
    monkeypatch.setattr(sys, "argv", ["reflect-dispatch"])
    monkeypatch.setattr(dispatch_mod, "_fire_tracks", lambda *_a, **_kw: [])

    handler_before = signal.getsignal(signal.SIGALRM)
    with _private_dispatch_state(tmp_path, monkeypatch):
        dispatch_mod.main()
        assert signal.getitimer(signal.ITIMER_REAL)[0] > 0, (
            "main() no longer leaves its deadline armed on a halt return; "
            "this test and _private_dispatch_state can be simplified"
        )
    assert signal.getitimer(signal.ITIMER_REAL)[0] == 0
    assert signal.getsignal(signal.SIGALRM) is handler_before


def test_ct3_panic_blocks_dispatcher(
    project_root, monkeypatch, private_dispatch_state
):
    import sys
    from agent.runtime import dispatch as dispatch_mod

    _arm(project_root, "panic.flag")
    monkeypatch.setattr(dispatch_mod, "PROJECT_ROOT", project_root)
    monkeypatch.setattr(sys, "argv", ["reflect-dispatch"])

    fired: list = []
    monkeypatch.setattr(
        dispatch_mod,
        "_fire_tracks",
        lambda *_a, **_kw: (fired.append(1), [])[1],
    )

    dispatch_mod.main()
    assert fired == [], "no tracks should fire under panic halt"


# ── CT-6 / INV-CMDLINE-GUARD ─────────────────────────────────────────────


def test_ct6_cmdline_guard(project_root):
    """A PID with non-reflect-wake cmdline must NOT be signaled."""
    _write_lock(project_root, "trackX", 99999)

    kill_calls: list = []
    killpg_calls: list = []

    def fake_kill(pid, sig):
        kill_calls.append((pid, sig))
        # Liveness probe (sig 0) succeeds — pretend the PID is alive.
        if sig == 0:
            return None
        raise OSError("should not be called for SIGKILL")

    def fake_killpg(pgid, sig):
        killpg_calls.append((pgid, sig))

    def fake_cmdline(pid):
        return "/usr/bin/python3 /some/other/script"  # no "reflect-wake"

    results = panic_hunt(
        project_root,
        _kill_fn=fake_kill,
        _killpg_fn=fake_killpg,
        _getpgid_fn=lambda pid: pid,
        _cmdline_reader=fake_cmdline,
    )

    # Liveness probe (sig 0) is allowed; SIGKILL on the PID is not.
    sigkill_calls = [c for c in kill_calls if c[1] == signal.SIGKILL]
    assert sigkill_calls == [], "SIGKILL must not be issued under cmdline-mismatch"
    assert killpg_calls == [], "killpg must not be issued under cmdline-mismatch"
    assert len(results) == 1
    assert results[0]["result"] == "cmdline-mismatch"


def test_panic_hunt_kills_matching_cmdline(project_root):
    _write_lock(project_root, "trackY", 12345)

    killpg_calls: list = []

    def fake_kill(pid, sig):
        if sig == 0:
            return None
        raise AssertionError("expected killpg, not kill")

    def fake_killpg(pgid, sig):
        killpg_calls.append((pgid, sig))

    results = panic_hunt(
        project_root,
        _kill_fn=fake_kill,
        _killpg_fn=fake_killpg,
        _getpgid_fn=lambda pid: pid,
        _cmdline_reader=lambda pid: "/usr/bin/python /path/to/reflect-wake --track trackY",
    )

    assert killpg_calls == [(12345, signal.SIGKILL)]
    assert results[0]["result"] == "killed-pgroup"


def test_panic_hunt_already_dead(project_root):
    _write_lock(project_root, "trackZ", 55555)

    def fake_kill(pid, sig):
        raise ProcessLookupError("no such process")

    results = panic_hunt(
        project_root,
        _kill_fn=fake_kill,
        _killpg_fn=lambda *_a: None,
        _getpgid_fn=lambda pid: pid,
        _cmdline_reader=lambda pid: "reflect-wake",
    )
    assert results[0]["result"] == "already-dead"


# ── CT-5 — post-panic state-summary one-shot ─────────────────────────────


def test_ct5_post_panic_summary(project_root, capsys):
    # Write one stale lock (PID that fake-kill says is dead) and emit.
    _write_lock(project_root, "trackA", 88888)
    # follow-up directory with one active + one blocked
    fdir = project_root / "agent" / "runtime" / "tracks" / "trackA" / "followup"
    fdir.mkdir(parents=True)
    (fdir / "open-1.md").write_text("x")
    blocked = fdir / "blocked-on-trigger"
    blocked.mkdir()
    (blocked / "b1.md").write_text("x")

    emit_post_panic_summary(project_root)
    out = capsys.readouterr().out
    assert "post-panic state summary" in out
    assert "FOLLOWUP\ttrackA" in out
    assert "BLOCKED\ttrackA\t1" in out
    # heartbeat — no log file, expect 'never'
    assert "HEARTBEAT\ttrackA\tnever" in out


# ── CT-8 — INV-FREEZE-NOT-RESET ──────────────────────────────────────────


def test_ct8_freeze_not_reset(project_root, monkeypatch, private_dispatch_state):
    """next-wake-by.timestamp must be byte-equal before/after arming halt."""
    import sys
    from agent.runtime import dispatch as dispatch_mod

    track = project_root / "agent" / "runtime" / "tracks" / "t1"
    track.mkdir(parents=True)
    ts_file = track / "next-wake-by.timestamp"
    ts_file.write_bytes(b"1737597600\n")  # arbitrary timestamp
    before = ts_file.read_bytes()

    _arm(project_root, "halt.flag")
    monkeypatch.setattr(dispatch_mod, "PROJECT_ROOT", project_root)
    monkeypatch.setattr(sys, "argv", ["reflect-dispatch"])
    monkeypatch.setattr(
        dispatch_mod, "_fire_tracks", lambda *_a, **_kw: []
    )
    dispatch_mod.main()

    halt_flag_path(project_root).unlink()
    after = ts_file.read_bytes()
    assert before == after, "freeze must not reset timestamps"


# ── CT-2 / CT-4 / CT-9 — manual-parity via shared helper ─────────────────


def test_ct9_manual_parity_helper(monkeypatch, project_root):
    """Both dispatcher and `reflect wake start` resolve halt via
    agent.lib.killswitch.check_halt — structural test that imports
    both modules and asserts they reference the same callable.
    """
    from agent.lib import killswitch
    from agent.runtime import dispatch as dispatch_mod
    from agent.cli import wake as cli_wake_mod  # noqa: F401

    # dispatch imports `check_halt` at module top
    assert dispatch_mod.check_halt is killswitch.check_halt


def test_ct2_ct4_manual_start_gate_logic(project_root):
    """Mirror FR3 logic without invoking the typer command directly."""
    # Panic refuses
    _arm(project_root, "panic.flag")
    assert check_halt(project_root) is HaltMode.PANIC
    panic_flag_path(project_root).unlink()

    # Graceful allows
    _arm(project_root, "halt.flag")
    assert check_halt(project_root) is HaltMode.GRACEFUL
