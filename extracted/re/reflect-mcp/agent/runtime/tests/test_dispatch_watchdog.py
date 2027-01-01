# @scry.bind dispatch-watchdog-tests code.dispatch-watchdog~eb56f098 tests for deadline, lock takeover, wait budget, llm hard timeout
"""Tests for the reflect-dispatch watchdog (code.dispatch-watchdog~eb56f098).

Covers: the run deadline exits a hung run and names its phase; a stale
lock holder is killed and the lock taken over; a young holder or a
non-dispatcher holder is left alone; the tick wait budget is shared;
llm.complete gives up on a stuck REST call.
"""
from __future__ import annotations

import fcntl
import os
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]


def _py(code: str, *, env=None, timeout=30) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-c", textwrap.dedent(code)],
        capture_output=True, text=True, timeout=timeout,
        cwd=str(REPO), env={**os.environ, **(env or {})},
    )


# ---------------------------------------------------------------------------
# Run deadline
# ---------------------------------------------------------------------------

def test_deadline_exits_hung_event_loop_and_names_phase():
    """A run parked in an event loop (the 2026-12-17 ep_poll hang) exits
    at the deadline with a clear line naming the phase."""
    t0 = time.monotonic()
    r = _py("""
        import asyncio
        from agent.runtime.lib import dispatch_watchdog as wd
        wd.arm_deadline(1)
        wd.set_phase("planning pass for architect n=0 (planner LLM call)")
        async def hang():
            await asyncio.sleep(3600)
        asyncio.run(hang())
    """)
    elapsed = time.monotonic() - t0
    assert r.returncode == 3, (r.returncode, r.stdout, r.stderr)
    assert elapsed < 15
    assert "dispatch-tick deadline exceeded" in r.stdout
    assert "planning pass for architect n=0" in r.stdout
    assert "thread stacks follow" in r.stderr


def test_deadline_exits_thread_join_hang():
    """A main thread blocked joining a stuck worker thread also exits."""
    r = _py("""
        import threading, time
        from agent.runtime.lib import dispatch_watchdog as wd
        wd.arm_deadline(1)
        wd.set_phase("joining stuck thread")
        t = threading.Thread(target=lambda: time.sleep(3600), daemon=True)
        t.start()
        t.join()
    """)
    assert r.returncode == 3, (r.returncode, r.stdout, r.stderr)
    assert "waiting on: joining stuck thread" in r.stdout


def test_deadline_does_not_fire_on_normal_run():
    r = _py("""
        import time
        from agent.runtime.lib import dispatch_watchdog as wd
        wd.arm_deadline(2)
        time.sleep(0.2)
        wd.disarm_deadline()
        time.sleep(2.5)
        print("finished")
    """)
    assert r.returncode == 0, r.stderr
    assert "finished" in r.stdout
    assert "deadline exceeded" not in r.stdout


def test_deadline_env_override(monkeypatch):
    from agent.runtime.lib import dispatch_watchdog as wd
    monkeypatch.setenv("REFLECT_DISPATCH_DEADLINE", "42")
    assert wd.deadline_seconds() == 42
    monkeypatch.setenv("REFLECT_DISPATCH_DEADLINE", "junk")
    assert wd.deadline_seconds() == wd.DEFAULT_DEADLINE_S


# ---------------------------------------------------------------------------
# Lock takeover
# ---------------------------------------------------------------------------

def _holder(lock_path: Path, started: float, marker: str) -> subprocess.Popen:
    """Hold the flock in a child running a script named `marker`
    (argv: python <dir>/<marker>), like the installed reflect-dispatch."""
    code = (
        "import fcntl, sys, time\n"
        f"fh = open({str(lock_path)!r}, 'a+')\n"
        "fcntl.flock(fh.fileno(), fcntl.LOCK_EX)\n"
        "fh.seek(0); fh.truncate()\n"
        f"fh.write('%d {started:.0f}\\n' % __import__('os').getpid())\n"
        "fh.flush(); print('held', flush=True)\n"
        "time.sleep(3600)\n"
    )
    script_dir = lock_path.parent / "bin"
    script_dir.mkdir(exist_ok=True)
    script = script_dir / marker
    script.write_text(code)
    p = subprocess.Popen([sys.executable, str(script)],
                         stdout=subprocess.PIPE, text=True)
    assert p.stdout.readline().strip() == "held"
    return p


def test_stale_dispatcher_holder_is_killed_and_lock_taken(tmp_path, capsys):
    from agent.runtime.lib import dispatch_watchdog as wd
    lock = tmp_path / "reflect-dispatch.lock"
    p = _holder(lock, time.time() - 1000, "reflect-dispatch")
    try:
        fh = wd.acquire_lock(lock, stale_after_s=360)
        assert fh is not None
        out = capsys.readouterr().out
        assert "dispatch-lock-takeover" in out
        assert "lock acquired" in out
        assert p.wait(timeout=5) == -9
        pid, _ = lock.read_text().split()
        assert int(pid) == os.getpid()
        fh.close()
    finally:
        p.kill()


def test_young_holder_is_left_alone(tmp_path, capsys):
    from agent.runtime.lib import dispatch_watchdog as wd
    lock = tmp_path / "reflect-dispatch.lock"
    p = _holder(lock, time.time() - 10, "reflect-dispatch")
    try:
        assert wd.acquire_lock(lock, stale_after_s=360) is None
        assert "takeover" not in capsys.readouterr().out
        assert p.poll() is None
        # The contender must not have wiped the holder's stamp.
        assert lock.read_text().split()[0] == str(p.pid)
    finally:
        p.kill()


def test_old_non_dispatcher_holder_is_not_killed(tmp_path):
    from agent.runtime.lib import dispatch_watchdog as wd
    lock = tmp_path / "reflect-dispatch.lock"
    p = _holder(lock, time.time() - 1000, "some-other-program")
    try:
        assert wd.acquire_lock(lock, stale_after_s=360) is None
        assert p.poll() is None
    finally:
        p.kill()


def test_unstamped_holder_is_left_alone(tmp_path):
    """A holder that wrote no stamp (older reflect-dispatch) is not killed."""
    from agent.runtime.lib import dispatch_watchdog as wd
    lock = tmp_path / "reflect-dispatch.lock"
    with open(lock, "w") as lf:
        fcntl.flock(lf.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        assert wd.acquire_lock(lock, stale_after_s=0) is None


def test_free_lock_is_stamped(tmp_path):
    from agent.runtime.lib import dispatch_watchdog as wd
    lock = tmp_path / "reflect-dispatch.lock"
    fh = wd.acquire_lock(lock, stale_after_s=360)
    assert fh is not None
    pid, started = lock.read_text().split()
    assert int(pid) == os.getpid()
    assert abs(float(started) - time.time()) < 5
    fh.close()


def test_dispatch_main_takes_over_from_stale_holder(tmp_path):
    """End to end through dispatch.main. Dry-run skips the lock, so the
    run is stopped at the first step after the lock (the halt check),
    without touching live state."""
    lock = tmp_path / "reflect-dispatch.lock"
    # The child's project root is an empty temp directory, so a write
    # that main() gains before the halt check lands there and not in
    # the checkout. REFLECT_PROJECT is read by agent/lib/root.py,
    # REFLECT_PROJECT_ROOT by agent/lib/tick.py.
    root = tmp_path / "project"
    root.mkdir()
    p = _holder(lock, time.time() - 1000, "reflect-dispatch")
    try:
        r = subprocess.run(
            [sys.executable, "-c",
             "import sys; sys.argv=['reflect-dispatch'];\n"
             "import agent.runtime.dispatch as d\n"
             "def stop(root):\n"
             "    print('after-lock', flush=True); raise SystemExit(0)\n"
             "d.check_halt = stop\n"
             "d.main()\n"],
            capture_output=True, text=True, timeout=30, cwd=str(REPO),
            env={**os.environ, "REFLECT_DISPATCH_LOCK": str(lock),
                 "REFLECT_DISPATCH_DEADLINE": "60",
                 "REFLECT_PROJECT": str(root),
                 "REFLECT_PROJECT_ROOT": str(root)},
        )
        assert "dispatch-lock-takeover" in r.stdout, r.stdout + r.stderr
        assert "dispatch-tick-skip" not in r.stdout
        assert "after-lock" in r.stdout
        assert p.wait(timeout=5) == -9
    finally:
        p.kill()


# ---------------------------------------------------------------------------
# Tick wait budget is shared, not per process
# ---------------------------------------------------------------------------

def test_tick_wait_budget_is_shared(monkeypatch, tmp_path):
    import agent.runtime.dispatch as d
    src = Path(d.__file__).read_text()
    # The loop waits on a shared deadline, never a fixed per-proc timeout.
    assert "proc.wait(timeout=_TICK_WAIT_TIMEOUT_SECS)" not in src
    assert "_wait_until - time.monotonic()" in src


# ---------------------------------------------------------------------------
# llm.complete hard timeout (REST path)
# ---------------------------------------------------------------------------

def test_llm_complete_gives_up_on_stuck_rest_call(monkeypatch):
    from agent.lib import llm
    monkeypatch.setenv("REFLECT_CREDENTIAL_SCHEME", "api")
    monkeypatch.setattr(
        "agent.lib.credentials.bootstrap_reflect_credentials", lambda: None
    )
    monkeypatch.setattr(llm, "_hard_timeout", lambda t, r=None: 0.5)
    monkeypatch.setattr(llm, "_client_call",
                        lambda **kw: time.sleep(30))
    t0 = time.monotonic()
    with pytest.raises(TimeoutError):
        llm.complete("hi", model="m", max_tokens=1, timeout_s=0.1)
    assert time.monotonic() - t0 < 5


def test_llm_complete_returns_and_raises_through(monkeypatch):
    from agent.lib import llm
    monkeypatch.setenv("REFLECT_CREDENTIAL_SCHEME", "api")
    monkeypatch.setattr(
        "agent.lib.credentials.bootstrap_reflect_credentials", lambda: None
    )
    monkeypatch.setattr(llm, "_client_call", lambda **kw: "ok:" + kw["model"])
    assert llm.complete("hi", model="m", max_tokens=1, timeout_s=5) == "ok:m"

    def boom(**kw):
        raise ValueError("bad")
    monkeypatch.setattr(llm, "_client_call", boom)
    with pytest.raises(ValueError):
        llm.complete("hi", model="m", max_tokens=1, timeout_s=5)
