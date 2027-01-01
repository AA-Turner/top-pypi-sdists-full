# @scry.entry
# id: code.test-dispatch-planning-never-delays-starts~e22f09fb
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "topic:dispatch"
#   - "dispatch"
#   - "topic:planning-pass"
#   - "planning-pass"
#   - "topic:testing"
#   - "testing"
#   - "topic:test-isolation"
#   - "test-isolation"
#   - "scope:reflect-worker"
#   - "reflect-worker"
# summary: >
#   Regression tests for the dispatch tick stall fix of 2026-12-17.
#   A planner call that gets a 429 fails in under a second with one
#   attempt (max_retries=0), writes planning-backoff.json, and the
#   track's tick process still starts in that tick. The next tick
#   inside the window makes no planner call and still starts the
#   process; a tick after the window plans the message that is still
#   unlinked. A slow planner holds up only its own
#   holder and is never given up on (there is no budget); every other
#   track's tick process starts first. Two holders are planned at the
#   same time. A tick prints dispatch-planning lines and the phase
#   timer's line. A project a test run left linked does not make the
#   config check refuse, and the check does not write to the live
#   dispatch log. Under pytest the dispatcher's lock is not
#   /tmp/reflect-dispatch.lock. Also: test 429 fail fast, back-off file
#   across ticks, hung planner, no planning budget, slow planner,
#   parallel holders, leaked pytest project myproject, dispatch config
#   invalid in the live log, REFLECT_DISPATCH_LOCK under pytest,
#   _PlanningRound, _fire_tracks, _check_double_dispatch.
# rationale: >
#   Pins the behaviour the originator asked for after three ticks ran
#   past the 300 s deadline: planning must never delay wake starts, the
#   back-off must outlive the dispatcher process, and a test run must
#   not reach the live dispatcher.
# applies: >
#   changing _fire_tracks or _PlanningRound, changing the planner
#   timeout, adding a limit to a planning round, changing the back-off file,
#   changing _check_double_dispatch, changing the root conftest's
#   dispatcher isolation
# seeded_questions:
#   - "Which test proves a planner 429 does not delay wake starts?"
#   - "Which test proves the planning back-off survives a new dispatcher process?"
#   - "What happens to a holder whose planning is slow?"
#   - "test leaked pytest project dispatch config invalid"
#   - "no planning budget test"
# @scry.entry.end
"""The dispatch tick: planning never delays wake starts."""
from __future__ import annotations

import importlib
import json
import re
import sqlite3
import threading
import time
from pathlib import Path

import pytest

from tests.records_seed import mirror_rows
from agent.runtime import dispatch
from agent.runtime.lib import planning_backoff as pb


class RateLimited(Exception):
    """Stands in for anthropic.RateLimitError (HTTP 429)."""


class FakePopen:
    """Records each tick process the dispatcher would start."""

    started: list[tuple[str, int, float]] = []

    def __init__(self, cmd, **_kw):
        name = cmd[cmd.index("fire-if-signal") + 1]
        n = int(cmd[cmd.index("--instance") + 1]) if "--instance" in cmd else 0
        FakePopen.started.append((name, n, time.monotonic()))

    def poll(self):
        return 0  # the check process has exited

    def wait(self, timeout=None):
        return 0


def _reply(prompt: str) -> str:
    token = re.search(r"PLANTOKEN=(\w+)", prompt).group(1)
    return json.dumps({
        "action": "open_new",
        "summary": f"Deliver {token}",
        "category": "code-shipping",
        "acceptance_check": f"check {token}",
        "tasks": [{"summary": f"Task for {token}",
                   "category": "code-shipping",
                   "acceptance_check": f"one {token}"}],
    })


def _msg(inbox: Path, track: str, slug: str) -> Path:
    inbox.mkdir(parents=True, exist_ok=True)
    path = inbox / f"2026-12-17T00-00-00Z-{slug}.md"
    path.write_text(
        f"---\nfrom: architect\nto: {track}\nat: 2026-12-17T00-00-00Z\n"
        f"kind: request\nsubject: {slug}\n---\n\nPLANTOKEN={slug}\n"
    )
    return path


@pytest.fixture()
def tick(tmp_path, monkeypatch):
    """Three tracks, a temp scry DB and a planner the test controls.

    ``tick.llm`` is the function the planner calls; a test replaces it.
    ``tick.calls`` lists the keyword arguments of every planner call.
    """
    tracks = tmp_path / "agent" / "runtime" / "tracks"
    for name in ("aaa", "mmm", "zzz"):
        (tracks / name / "inbox").mkdir(parents=True)
        (tracks / name / "wake.md").write_text("# track\n")
    # RN1 (design.secondary-replica-boxes~6455c0c3): a holder with no
    # signal gets no check process. aaa and zzz hold an open followup
    # so the pass starts their checks; the mail (and the planning)
    # stays mmm's alone.
    for name in ("aaa", "zzz"):
        fu = tracks / name / "followup"
        fu.mkdir()
        (fu / "2026-12-17T00-00-00Z-open.md").write_text("work\n")
    db = tmp_path / "project.db"
    conn = sqlite3.connect(db)
    conn.execute(
        "CREATE TABLE scry__doc (id TEXT PRIMARY KEY, kind TEXT,"
        " summary TEXT, status TEXT, weight REAL, extras TEXT,"
        " created_at TEXT, updated_at TEXT)"
    )
    conn.commit()
    conn.close()

    class Tick:
        pass

    t = Tick()
    t.tracks, t.db, t.calls = tracks, db, []
    t.llm = lambda prompt, **kw: _reply(prompt)

    def complete(prompt, **kw):
        t.calls.append(kw)
        from agent.lib.llm import Completion
        return Completion(text=t.llm(prompt, **kw))

    FakePopen.started = []
    monkeypatch.delenv("REFLECT_DISABLE_PLANNER", raising=False)
    monkeypatch.delenv("REFLECT_PLANNER_TIMEOUT", raising=False)
    monkeypatch.setattr(dispatch, "_TICK_LOG_DIR", str(tmp_path))
    monkeypatch.setattr(dispatch, "_project_root_for_track", lambda d: tmp_path)
    monkeypatch.setattr(dispatch, "resolve_project_db", lambda root: db)
    monkeypatch.setattr(dispatch, "_is_planner_disabled", lambda root: False)
    monkeypatch.setattr(dispatch, "_reconcile_before_planning", lambda *a, **k: None)
    monkeypatch.setattr(dispatch.subprocess, "Popen", FakePopen)
    # Patch the modules sys.modules holds now, which are the ones dispatch
    # imports.  A dotted-string target walks package attributes instead,
    # and after another test's patch.dict("sys.modules", ...) has dropped
    # agent.lib.llm those name a copy dispatch no longer uses (architect
    # request 83302a17).
    monkeypatch.setattr(
        importlib.import_module("agent.lib.credentials"),
        "bootstrap_reflect_credentials", lambda: None,
    )
    monkeypatch.setattr(importlib.import_module("agent.lib.llm"),
                        "complete_with_usage", complete)
    # The planner's baseline model comes from providers.yaml at the
    # project root; keep this test off the box's live table (306ab606).
    monkeypatch.setenv("REFLECT_PROJECT", str(tmp_path))
    return t


def _started_names() -> list[str]:
    return [name for name, _n, _t in FakePopen.started]


def _links(db: Path) -> int:
    mirror_rows(db)
    conn = sqlite3.connect(db)
    try:
        return conn.execute(
            "SELECT count(*) FROM scry__doc WHERE kind = 'deliverable'"
        ).fetchone()[0]
    finally:
        conn.close()


# --- a 429 fails fast, writes the back-off, and the wake still starts -------


def test_429_fails_fast_writes_backoff_and_the_track_still_starts(tick, capsys):
    _msg(tick.tracks / "mmm" / "inbox", "mmm", "alpha")

    def rate_limited(prompt, **kw):
        raise RateLimited("Error code: 429 rate_limit_error")

    tick.llm = rate_limited
    t0 = time.monotonic()
    procs = dispatch._fire_tracks(tick.tracks)
    elapsed = time.monotonic() - t0

    # One attempt, no client retries, the short timeout.
    assert len(tick.calls) == 1
    assert tick.calls[0]["max_retries"] == 0
    assert tick.calls[0]["timeout_s"] == dispatch._PLANNER_CALL_TIMEOUT_S
    assert elapsed < 5, f"a 429 took {elapsed:.1f}s to fail"
    # Every track's tick process started in this tick, mmm included.
    assert sorted(_started_names()) == ["aaa", "mmm", "zzz"]
    assert len(procs) == 3
    # The back-off is a file under the track's state.
    stored = pb.read(tick.tracks / "mmm" / "state")
    assert stored is not None and stored.failures == 1
    assert 55 <= stored.remaining() <= 60
    assert "429" in stored.last_error
    assert (tick.tracks / "mmm" / "state" / "planning-backoff.json").is_file()
    out = capsys.readouterr().out
    assert re.search(
        r"dispatch-planning track=mmm n=0 items=1 seconds=\d+\.\d "
        r"outcome=failed .*failures=1", out)


def test_a_longer_timeout_in_the_environment_is_not_honoured(tick, monkeypatch):
    """REFLECT_PLANNER_TIMEOUT=90 on the dev box made one planner call
    last 285 s.  The variable may lower the timeout, never raise it."""
    _msg(tick.tracks / "mmm" / "inbox", "mmm", "alpha")
    monkeypatch.setenv("REFLECT_PLANNER_TIMEOUT", "90")
    dispatch._fire_tracks(tick.tracks)
    assert tick.calls[0]["timeout_s"] == 20.0
    assert tick.calls[0]["max_retries"] == 0

    _msg(tick.tracks / "zzz" / "inbox", "zzz", "beta")
    monkeypatch.setenv("REFLECT_PLANNER_TIMEOUT", "5")
    dispatch._fire_tracks(tick.tracks)
    assert tick.calls[-1]["timeout_s"] == 5.0


def test_next_tick_inside_the_window_skips_planning_and_still_starts(tick, capsys):
    _msg(tick.tracks / "mmm" / "inbox", "mmm", "alpha")

    def rate_limited(prompt, **kw):
        raise RateLimited("429")

    tick.llm = rate_limited
    dispatch._fire_tracks(tick.tracks)
    assert len(tick.calls) == 1
    capsys.readouterr()

    # A second tick is a new dispatcher process: nothing is kept in
    # memory between the two calls, only the file.
    FakePopen.started = []
    dispatch._fire_tracks(tick.tracks)
    assert len(tick.calls) == 1, "the planner was called inside the window"
    assert sorted(_started_names()) == ["aaa", "mmm", "zzz"]
    assert "outcome=backoff-skip failures=1" in capsys.readouterr().out


def test_after_the_window_the_still_unlinked_message_is_planned(tick):
    _msg(tick.tracks / "mmm" / "inbox", "mmm", "alpha")
    state = tick.tracks / "mmm" / "state"

    def rate_limited(prompt, **kw):
        raise RateLimited("429")

    tick.llm = rate_limited
    dispatch._fire_tracks(tick.tracks)
    assert _links(tick.db) == 0

    # The window ends: move the stored times back past it.
    data = json.loads(pb.path_for(state).read_text())
    data["until"] = time.time() - 1
    pb.path_for(state).write_text(json.dumps(data))

    tick.llm = lambda prompt, **kw: _reply(prompt)
    dispatch._fire_tracks(tick.tracks)
    assert len(tick.calls) == 2
    assert _links(tick.db) == 1, "the message was not planned after the window"
    assert pb.read(state) is None, "a planning that worked clears the back-off"
    plan = (state / "bmk9-briefing.md").read_text()
    assert "Deliver alpha" in plan


def test_failures_in_a_row_double_the_window_up_to_an_hour(tmp_path):
    state = tmp_path / "state"
    now = 1_000_000.0
    assert pb.record_failure(state, "x", now).until == now + 60
    assert pb.record_failure(state, "x", now).until == now + 120
    assert pb.record_failure(state, "x", now).until == now + 240
    for _ in range(40):
        last = pb.record_failure(state, "x", now)
    assert last.until == now + 3600
    assert pb.active(state, now + 3599) is not None
    assert pb.active(state, now + 3601) is None


# --- planning never delays the other starts ----------------------------------


def test_slow_planner_holds_only_its_own_holder_and_is_never_given_up_on(
        tick, capsys, monkeypatch):
    """There is no planning budget (originator, 2026-12-26 10:53Z: "I never
    wanted a budget."). This fails if one is put back: the planner is
    slower than the retired 25 s, the dispatcher's clock is moved on by an
    hour while it waits, and REFLECT_PLANNING_BUDGET asks for one second."""
    _msg(tick.tracks / "mmm" / "inbox", "mmm", "alpha")
    monkeypatch.setenv("REFLECT_PLANNING_BUDGET", "1")
    real = time.monotonic
    skew = [0.0]

    class Clock:
        def __getattr__(self, name):
            return getattr(time, name)

        def monotonic(self):
            return real() + skew[0]

    monkeypatch.setattr(dispatch, "time", Clock())

    def slower_than_the_old_budget(prompt, **kw):
        skew[0] = 3600.0
        time.sleep(26)
        return _reply(prompt)

    tick.llm = slower_than_the_old_budget
    rnd = dispatch._PlanningRound()
    t0 = real()
    procs = dispatch._fire_tracks(tick.tracks, rnd)
    loop_s = real() - t0
    # The loop over the tracks did not wait for the planner: aaa and zzz
    # (zzz comes after mmm) are started, mmm is held.
    assert loop_s < 5, f"the track loop waited {loop_s:.1f}s on planning"
    assert sorted(_started_names()) == ["aaa", "zzz"]
    assert len(procs) == 2

    late = rnd.finish()
    assert real() - t0 >= 26
    assert len(late) == 1
    assert _started_names()[-1] == "mmm"
    assert "outcome=planned" in capsys.readouterr().out
    assert _links(tick.db) == 1
    assert (tick.tracks / "mmm" / "state" / "bmk9-briefing.md").exists()
    assert not pb.path_for(tick.tracks / "mmm" / "state").exists()


def _readback(inbox: Path, track: str, slug: str) -> Path:
    inbox.mkdir(parents=True, exist_ok=True)
    path = inbox / f"2026-12-17T00-00-01Z-readback-{slug}.md"
    path.write_text(
        f"---\nfrom: zzz\nto: {track}\nat: 2026-12-17T00-00-01Z\n"
        f"kind: readback\nsubject: Readback: {slug}\n---\n\nPLANTOKEN={slug}\n"
    )
    return path


def test_a_holder_with_only_readbacks_unplanned_is_not_checked_or_held(tick, capsys):
    # A readback is never planned or linked, so it stays "unlinked" for
    # as long as it is in the inbox.  It must not make a planning job on
    # every tick (the architect had one a minute on 2026-12-17).
    _readback(tick.tracks / "mmm" / "inbox", "mmm", "alpha")
    assert dispatch._planning_jobs(tick.tracks / "mmm", "mmm", tick.db.parent) == []
    dispatch._fire_tracks(tick.tracks)
    assert sorted(_started_names()) == ["aaa", "mmm", "zzz"]
    assert tick.calls == []
    assert "dispatch-planning track=mmm" not in capsys.readouterr().out
    # A request next to the readback is still planned.
    _msg(tick.tracks / "mmm" / "inbox", "mmm", "beta")
    jobs = dispatch._planning_jobs(tick.tracks / "mmm", "mmm", tick.db.parent)
    assert [j.n for j in jobs] == [0]
    # This check stands in for the tick's own; release its planning lock
    # so the real pass below can take it.
    for j in jobs:
        dispatch._release_plan_lock(j)
    dispatch._fire_tracks(tick.tracks)
    assert len(tick.calls) == 1 and _links(tick.db) == 1


def test_planned_holder_starts_after_its_plan_is_written(tick, monkeypatch):
    _msg(tick.tracks / "mmm" / "inbox", "mmm", "alpha")
    plan = tick.tracks / "mmm" / "state" / "bmk9-briefing.md"
    seen: list[bool] = []
    real_popen = FakePopen

    class CheckingPopen(real_popen):
        def __init__(self, cmd, **kw):
            super().__init__(cmd, **kw)
            if "mmm" in cmd:
                seen.append(plan.exists())

    monkeypatch.setattr(dispatch.subprocess, "Popen", CheckingPopen)
    dispatch._fire_tracks(tick.tracks)
    assert seen == [True], "mmm's tick process started before its plan existed"
    assert _links(tick.db) == 1


def test_holders_are_planned_at_the_same_time(tick):
    track = tick.tracks / "mmm"
    (track / "config.yaml").write_text("max_instances: 4\n")
    for n in (1, 2, 3):
        _msg(track / ".instances" / str(n) / "inbox", "mmm", f"m{n}")
    _msg(track / "inbox" / ".routing-n0", "mmm", "m0")

    def slow(prompt, **kw):
        time.sleep(0.5)
        return _reply(prompt)

    tick.llm = slow
    t0 = time.monotonic()
    dispatch._fire_tracks(tick.tracks)
    elapsed = time.monotonic() - t0
    assert len(tick.calls) == 4
    assert elapsed < 1.5, f"four 0.5s plannings took {elapsed:.1f}s: not parallel"
    assert _links(tick.db) == 4
    for n in (1, 2, 3):
        text = (track / ".instances" / str(n) / "state" / "bmk9-briefing.md").read_text()
        assert f"Deliver m{n}" in text
        assert all(f"Deliver m{o}" not in text for o in (0, 1, 2, 3) if o != n)
    assert sorted(n for name, n, _t in FakePopen.started if name == "mmm") == [0, 1, 2, 3]


def test_one_holder_in_backoff_does_not_stop_a_sibling_from_planning(tick):
    track = tick.tracks / "mmm"
    (track / "config.yaml").write_text("max_instances: 3\n")
    for n in (1, 2):
        _msg(track / ".instances" / str(n) / "inbox", "mmm", f"m{n}")
    pb.record_failure(track / ".instances" / "1" / "state", "429")
    dispatch._fire_tracks(tick.tracks)
    assert len(tick.calls) == 1
    assert _links(tick.db) == 1
    assert pb.read(track / ".instances" / "1" / "state").failures == 1
    assert pb.read(track / ".instances" / "2" / "state") is None


# --- phase timings ------------------------------------------------------------


def test_tick_wait_ends_55_s_after_the_run_began_when_the_starts_took_10_s():
    # 2026-12-18: runs whose startup, routing and starts took 8 to 12 s
    # waited the full 50 s after the starts, lasted 57 to 62 s and made
    # the next minute's tick skip.
    assert dispatch._tick_wait_deadline(run_started_at=1000.0, starts_done_at=1010.0) == 1055.0


def test_tick_wait_is_50_s_after_quick_starts():
    assert dispatch._tick_wait_deadline(run_started_at=1000.0, starts_done_at=1002.0) == 1052.0


def test_tick_wait_has_no_time_left_when_the_starts_ran_past_55_s():
    assert dispatch._tick_wait_deadline(run_started_at=1000.0, starts_done_at=1058.0) == 1055.0


def test_phase_timer_sums_each_phase_and_names_them_in_one_line():
    from agent.runtime.lib.tick_phases import PhaseTimer

    now = [100.0]
    timer = PhaseTimer(clock=lambda: now[0])
    timer.enter("routing"); now[0] += 1.5
    timer.enter("starts"); now[0] += 2.0
    timer.enter("routing"); now[0] += 0.5
    timer.enter("tick-wait"); now[0] += 50.0
    assert timer.snapshot() == {"routing": 2.0, "starts": 2.0, "tick-wait": 50.0}
    timer.stop()
    timer.count("procs", 241)
    assert timer.line() == (
        "total=54.0s routing=2.0s starts=2.0s tick-wait=50.0s procs=241"
    )


def test_fire_tracks_counts_routing_planning_check_and_starts(tick, monkeypatch):
    from agent.runtime.lib.tick_phases import PhaseTimer

    timer = PhaseTimer()
    monkeypatch.setattr(dispatch, "_tick_timer", timer)
    dispatch._fire_tracks(tick.tracks)
    assert {"routing", "planning-check", "starts", "planning-wait"} <= set(
        timer.snapshot()
    )


def test_deadline_handler_prints_the_phase_timings(monkeypatch):
    from agent.runtime.lib import dispatch_watchdog as wd

    written: list[tuple[int, str]] = []
    monkeypatch.setattr(wd, "_write", lambda fd, text: written.append((fd, text)))
    monkeypatch.setattr(wd.faulthandler, "dump_traceback", lambda **kw: None)

    def no_exit(code):
        raise SystemExit(code)

    monkeypatch.setattr(wd.os, "_exit", no_exit)
    wd.set_deadline_note(lambda: "total=300.0s planning-wait=25.0s")
    try:
        with pytest.raises(SystemExit):
            wd._on_deadline(14, None)
    finally:
        wd.set_deadline_note(None)
    text = "".join(t for _fd, t in written)
    assert "dispatch-tick deadline exceeded" in text
    assert "dispatch-tick-phases at-deadline total=300.0s planning-wait=25.0s" in text


# --- the planner's LLM call ---------------------------------------------------


def test_llm_client_gets_max_retries_zero_and_a_short_hard_bound(monkeypatch):
    import sys
    import types

    from agent.lib import llm

    made: list[dict] = []

    class Client:
        def __init__(self, **kw):
            made.append(kw)
            self.messages = types.SimpleNamespace(
                create=lambda **k: types.SimpleNamespace(
                    content=[types.SimpleNamespace(text="ok")]
                )
            )

    monkeypatch.setitem(sys.modules, "anthropic", types.SimpleNamespace(Anthropic=Client))
    assert llm._client_call("p", model="m", max_tokens=8, timeout_s=20, max_retries=0) == "ok"
    assert llm._client_call("p", model="m", max_tokens=8, timeout_s=20) == "ok"
    assert made == [{"max_retries": 0}, {}]
    # One attempt: the wall-clock bound is the timeout plus 5 s, not 75 s.
    assert llm._hard_timeout(20, 0) == 25
    assert llm._hard_timeout(20) == 75


# --- a test run cannot reach the live dispatcher -------------------------------


def test_config_check_does_not_write_to_the_live_dispatch_log(tmp_path, monkeypatch):
    """The 202 'dispatch config invalid' entries in the live log of
    2026-12-17 were written by a test calling this function."""
    import builtins
    import subprocess as sp
    from unittest.mock import MagicMock

    projects = tmp_path / "agent" / "projects"
    projects.mkdir(parents=True)
    real = tmp_path / "myproject"
    real.mkdir()
    (projects / "myproject").symlink_to(real)
    monkeypatch.setattr(dispatch, "PROJECTS_DIR", projects)
    monkeypatch.setattr(dispatch, "PROJECT_ROOT", tmp_path)
    cron = f"* * * * * cd {real} && reflect-dispatch >> /tmp/x.log 2>&1\n"
    monkeypatch.setattr(
        sp, "run", lambda *a, **k: MagicMock(returncode=0, stdout=cron)
    )
    opened: list[str] = []
    real_open = builtins.open

    def spy_open(file, mode="r", *a, **k):
        if any(c in str(mode) for c in "wa+x"):
            opened.append(str(file))
        return real_open(file, mode, *a, **k)

    monkeypatch.setattr(builtins, "open", spy_open)
    with pytest.raises(SystemExit):
        dispatch._check_double_dispatch()
    assert opened == [], f"the config check wrote to {opened}"


def test_leaked_test_project_does_not_make_the_tick_refuse(tmp_path, monkeypatch, capsys):
    """A project a test run left linked into a live agent/projects/,
    with a dispatcher line of its own, is ignored: no SystemExit."""
    import shutil
    import subprocess as sp
    import tempfile
    from unittest.mock import MagicMock

    # A stand-in for the live checkout: a folder outside pytest's temp tree.
    live = Path(tempfile.mkdtemp(prefix="reflect-live-root-"))
    try:
        projects = live / "agent" / "projects"
        projects.mkdir(parents=True)
        leaked = tmp_path / "myproject"  # under .../pytest-of-<user>/pytest-N/
        leaked.mkdir()
        (projects / "myproject").symlink_to(leaked)
        monkeypatch.setattr(dispatch, "PROJECTS_DIR", projects)
        monkeypatch.setattr(dispatch, "PROJECT_ROOT", live)
        cron = f"* * * * * cd {leaked} && reflect-dispatch >> /tmp/x.log 2>&1\n"
        monkeypatch.setattr(
            sp, "run", lambda *a, **k: MagicMock(returncode=0, stdout=cron)
        )
        dispatch._check_double_dispatch()  # does not raise SystemExit
        assert "inside a pytest temp folder" in capsys.readouterr().err

        # Its tracks are not fired either.
        from agent.runtime.lib.linked_projects import each_linked_project_root
        assert list(each_linked_project_root(live)) == [live.resolve()]
    finally:
        shutil.rmtree(live, ignore_errors=True)


def test_a_real_linked_project_with_its_own_dispatcher_still_refuses(tmp_path, monkeypatch):
    """The guard is unchanged for a project that is not a test's."""
    import subprocess as sp
    from unittest.mock import MagicMock

    from agent.runtime.lib.linked_projects import is_leaked_test_project

    assert is_leaked_test_project(
        Path("/tmp/pytest-of-u/pytest-3623/test_x0/myproject"),
        Path("/mnt/ext/reflection"),
    )
    assert not is_leaked_test_project(
        Path("/home/u/.acp/projects/iris"), Path("/mnt/ext/reflection")
    )
    # Inside a test run both paths are in the temp tree: not "leaked".
    projects = tmp_path / "agent" / "projects"
    projects.mkdir(parents=True)
    real = tmp_path / "iris"
    real.mkdir()
    (projects / "iris").symlink_to(real)
    assert not is_leaked_test_project(real, tmp_path)
    monkeypatch.setattr(dispatch, "PROJECTS_DIR", projects)
    monkeypatch.setattr(dispatch, "PROJECT_ROOT", tmp_path)
    cron = f"* * * * * cd {real} && reflect-dispatch >> /tmp/x.log 2>&1\n"
    monkeypatch.setattr(
        sp, "run", lambda *a, **k: MagicMock(returncode=0, stdout=cron)
    )
    with pytest.raises(SystemExit):
        dispatch._check_double_dispatch()


def test_under_pytest_the_dispatcher_lock_is_not_the_live_one():
    import os

    assert os.environ["REFLECT_DISPATCH_LOCK"] != "/tmp/reflect-dispatch.lock"
    assert "pytest" in os.environ["REFLECT_DISPATCH_LOCK"]


# --- a whole tick -----------------------------------------------------------------


def _run_whole_tick(tmp_path, monkeypatch):
    """dispatch.main() run in this process against the temp project."""
    import signal
    import sys

    from agent.runtime.lib import dispatch_watchdog

    (tmp_path / "agent" / "runtime" / "locks").mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(tmp_path)  # main() changes directory; restored after
    monkeypatch.setattr(sys, "argv", ["reflect-dispatch"])
    monkeypatch.setattr(dispatch, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(dispatch, "PROJECTS_DIR", tmp_path / "agent" / "projects")
    monkeypatch.setattr(dispatch, "_DISPATCH_LOCK_PATH", tmp_path / "dispatch.lock")
    monkeypatch.setattr(dispatch, "_TICK_WAIT_TIMEOUT_SECS", 0.2)
    monkeypatch.setattr(dispatch, "_proxy_preflight_check", lambda: False)
    monkeypatch.setattr(dispatch, "_check_double_dispatch", lambda: None)
    monkeypatch.setattr(dispatch, "_start_record_commit", lambda root: False)
    monkeypatch.setattr(dispatch, "_emit_scry_corrupt_rate", lambda now: None)
    monkeypatch.setattr("agent.lib.inbox_notifier.notify_new", lambda: None)
    monkeypatch.setattr("agent.lib.channels.auto_close_idle_channels", lambda: [])
    previous_handler = signal.getsignal(signal.SIGALRM)
    try:
        dispatch.main()
    finally:
        dispatch_watchdog.disarm_deadline()
        dispatch_watchdog.set_deadline_note(None)
        signal.signal(signal.SIGALRM, previous_handler)
        monkeypatch.setattr(dispatch, "_tick_timer", None)


def test_whole_tick_with_a_429_starts_every_track_and_logs_its_phases(
    tick, tmp_path, monkeypatch, capsys
):
    """dispatch.main() run in this process against a temp project: the
    planner answers 429, every track's tick process is started, and the
    tick ends with one dispatch-tick-phases line."""
    _msg(tick.tracks / "mmm" / "inbox", "mmm", "alpha")

    def rate_limited(prompt, **kw):
        raise RateLimited("Error code: 429")

    tick.llm = rate_limited
    _run_whole_tick(tmp_path, monkeypatch)

    assert sorted(_started_names()) == ["aaa", "mmm", "zzz"]
    assert pb.read(tick.tracks / "mmm" / "state").failures == 1
    out = capsys.readouterr().out
    line = next(l for l in out.splitlines() if " dispatch-tick-phases " in l)
    for phase in ("startup=", "routing=", "planning-check=", "starts=",
                  "planning-wait=", "tick-wait=", "notify-join=", "push-join=",
                  "channels="):
        assert phase in line, f"{phase} missing from: {line}"
    assert "procs=3" in line and "planning_jobs=1" in line
    assert "outcome=failed" in out
    # main() ended normally: no deadline is left armed in this process.
    import signal

    assert signal.getitimer(signal.ITIMER_REAL)[0] == 0


def test_the_tick_does_not_end_while_the_push_scan_is_still_sending(
    tick, tmp_path, monkeypatch, capsys
):
    """The push scan runs in a daemon thread and the dispatcher exits by
    itself, so main() joins it (unit S, 2026-12-26)."""
    import time

    seen: list = []

    def slow_scan(root, *, stats):
        time.sleep(1.5)  # inside a send
        stats.update(files=3, fresh=1, sent=1)
        seen.append(root)

    monkeypatch.setattr("agent.lib.push_notifier.notify_new_pushes", slow_scan)
    _run_whole_tick(tmp_path, monkeypatch)

    assert seen == [tmp_path], "main() returned before the scan ended"
    out = capsys.readouterr().out
    assert " dispatch.push-scan seconds=1." in out and "files=3 fresh=1 sent=1" in out
    assert out.index(" dispatch.push-scan ") < out.index(" dispatch-tick-phases ")
