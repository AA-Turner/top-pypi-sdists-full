"""Who is told when a session fails or gets stuck, and that it is told once (LIFE-3)."""

from __future__ import annotations

import time
from collections.abc import Iterator

import pytest

pytest.importorskip("musil")
from cabildo import life_reports, lifetime_store, store


@pytest.fixture
def conn(home) -> Iterator:
    conn = store.connect()
    yield conn
    conn.close()


def _messages(conn, to: str) -> list[str]:
    rows = conn.execute("SELECT body FROM messages WHERE to_session=?", (to,)).fetchall()
    return [r["body"] for r in rows]


def _report(conn, after: float = 0.0) -> int:
    return life_reports.report(conn, lambda _s, _b: None, now=time.time() + after)


def _state(conn, conversation: str):
    return lifetime_store.ConversationStore(conn, conversation).load()


@pytest.mark.parametrize(
    ("action", "words"),
    [("fail_start", "failed to start"), ("crash", "crashed"), ("lose", "was lost")],
)
def test_each_failure_is_told_once_to_the_operator(conn, action, words) -> None:
    lifetime_store.apply(conn, "c1", "start")
    if action == "crash":
        lifetime_store.apply(conn, "c1", "rest")
    lifetime_store.apply(conn, "c1", action)

    assert (_report(conn), _report(conn)) == (1, 0)
    (body,) = _messages(conn, store.HUMAN_SESSION)
    assert words in body


def test_a_failure_goes_to_the_running_creator(conn) -> None:
    lifetime_store.apply(conn, "boss", "start")
    lifetime_store.apply(conn, "boss", "rest")
    lifetime_store.put_agent(conn, "c1", "boss", keep=False, deleted=False)
    conn.commit()
    lifetime_store.apply(conn, "c1", "start")
    lifetime_store.apply(conn, "c1", "lose")

    _report(conn)

    assert len(_messages(conn, "boss")) == 1
    assert _messages(conn, store.HUMAN_SESSION) == []


def test_an_end_on_purpose_is_not_told(conn) -> None:
    lifetime_store.apply(conn, "c1", "start")
    lifetime_store.apply(conn, "c1", "end")

    assert _report(conn) == 0


@pytest.mark.parametrize(
    ("actions", "words", "after"),
    [
        (["start"], "has not started", 61),
        (["start", "prompt"], "gave no hook signal", 1801),
        (["start", "wait"], "for a person", 1801),
    ],
)
def test_a_quiet_session_is_marked_and_told_once_and_stays_up(conn, actions, words, after) -> None:
    for action in actions:
        lifetime_store.apply(conn, "c1", action)
    conn.execute("UPDATE life_sessions SET waits_since=?", (time.time(),))

    assert _report(conn, 1) == 0
    assert (_report(conn, after), _report(conn, after)) == (1, 0)
    assert _state(conn, "c1").stuck
    (body,) = _messages(conn, store.HUMAN_SESSION)
    assert words in body


def test_an_idle_session_is_left_alone(conn) -> None:
    lifetime_store.apply(conn, "c1", "start")
    lifetime_store.apply(conn, "c1", "rest")

    assert _report(conn, 100_000) == 0


def test_the_next_hook_takes_the_mark_off(conn) -> None:
    lifetime_store.apply(conn, "c1", "start")
    lifetime_store.apply(conn, "c1", "prompt")
    _report(conn, 1801)

    lifetime_store.turn(conn, "c1", "prompt")

    assert not _state(conn, "c1").stuck


def test_a_timeout_of_zero_turns_the_report_off(conn, monkeypatch) -> None:
    from cabildo import config

    monkeypatch.setattr(config, "lifetime", lambda *_a: config.Lifetime(stuck_working=0))
    lifetime_store.apply(conn, "c1", "start")
    lifetime_store.apply(conn, "c1", "prompt")

    assert _report(conn, 100_000) == 0


def test_a_resume_that_exits_at_once_twice_is_not_tried_a_third_time(conn, tmp_path) -> None:
    """The ``oss/lead`` loop: keep a role, resume, the process exits before any hook."""
    from musil.machine import Refused

    loop = "life3-loop-7f1c"  # no process on this machine resumes it

    project = tmp_path / "projects" / "p"
    project.mkdir(parents=True)
    (project / f"{loop}.jsonl").write_text("{}\n")
    lifetime_store.put_agent(conn, "boss", "", keep=False, deleted=False)
    lifetime_store.put_agent(conn, loop, "boss", keep=False, deleted=False)
    conn.commit()
    lifetime_store.apply(conn, "boss", "start")
    lifetime_store.apply(conn, "boss", "rest")

    for _ in range(2):
        lifetime_store.resume(conn, loop, keep=True, config_dir=str(tmp_path))
        lifetime_store.exited(conn, loop, 0)
        _report(conn)

    with pytest.raises(Refused):
        lifetime_store.resume(conn, loop, keep=True, config_dir=str(tmp_path))
    assert len(_messages(conn, "boss")) == 2
    (body,) = _messages(conn, store.HUMAN_SESSION)
    assert "does not resume it again" in body


# --- a start with no hook is ended through the host (LIFE-7) ---------------------------------


class Hosted:
    """A stand-in for the host: one session, and what was asked of it."""

    PID = 4242

    def __init__(self, *, running: bool = True) -> None:
        from cabildo.host import Record

        self.records = (
            [Record("h1", "/lingua", ("claude",), self.PID, 24, 80, 0.0)] if running else []
        )
        self.killed: list[str] = []

    def report(self, conn, after: float, **kw) -> int:
        return life_reports.report(
            conn,
            lambda _s, _b: None,
            now=time.time() + after,
            hosted=lambda: self.records,
            kill=self.killed.append,
            screen=lambda _id: ["Trust this folder?", "Yes, I trust this folder"],
            alive=lambda _pid: False,
            role_of=lambda _pid: "pm",
            **kw,
        )


def _starting(conn, pid: int = Hosted.PID) -> None:
    lifetime_store.apply(conn, "c1", "start")
    lifetime_store.set_pid(conn, "c1", pid)


def test_a_start_with_no_hook_is_ended_after_the_kill_time_and_told_with_its_screen(conn) -> None:
    from cabildo import life_log

    _starting(conn)
    host = Hosted()

    assert host.report(conn, 120) == 1  # a minute passed: it is only reported as stuck
    assert host.killed == []
    host.report(conn, 700)

    assert host.killed == ["h1"]
    assert _state(conn, "c1").state == "start_failed"
    body = "\n".join(_messages(conn, store.HUMAN_SESSION))
    assert "failed to start" in body and "Trust this folder?" in body
    event = life_log.events(conn, "c1")[-1]
    assert event["signal"] == "no hook in 10 min, role pm in /lingua"


def test_a_failed_start_is_told_once(conn) -> None:
    _starting(conn)
    host = Hosted()
    host.report(conn, 700)
    host.report(conn, 710)
    host.report(conn, 720)

    assert len([m for m in _messages(conn, store.HUMAN_SESSION) if "failed to start" in m]) == 1


def test_a_session_that_ran_a_hook_is_never_ended(conn) -> None:
    _starting(conn)
    lifetime_store.turn(conn, "c1", "prompt")
    host = Hosted()

    host.report(conn, 10 * 3600)

    assert host.killed == []
    assert _state(conn, "c1").state == "working"


def test_a_session_the_host_does_not_run_is_not_ended(conn) -> None:
    _starting(conn)
    host = Hosted(running=False)

    host.report(conn, 700)

    assert host.killed == []
    assert _state(conn, "c1").state == "starting"


def test_the_kill_time_can_be_turned_off(conn, monkeypatch) -> None:
    from cabildo import config

    monkeypatch.setattr(config, "lifetime", lambda _cwd=None: config.Lifetime(start_kill=0.0))
    _starting(conn)
    host = Hosted()

    host.report(conn, 10 * 3600)

    assert host.killed == []


def test_two_failed_starts_of_a_role_count_until_a_session_of_it_runs_a_hook(conn) -> None:
    from cabildo import life_log

    def fail(at: float) -> None:
        with life_log.decided_by("daemon", "no hook in 10 min, role pm in /lingua"):
            life_log.record(
                conn,
                conversation="x",
                life_id=1,
                was="starting",
                now="start_failed",
                action="fail_start",
                at=at,
            )

    fail(time.time() - 100)
    assert lifetime_store.failed_starts_of(conn, "pm", "/lingua") == 1
    fail(time.time() - 50)
    assert lifetime_store.failed_starts_of(conn, "pm", "/lingua") == 2
    assert lifetime_store.failed_starts_of(conn, "pm", "/other") == 0
    assert lifetime_store.failed_starts_of(conn, "dev", "/lingua") == 0

    conn.execute(
        "INSERT INTO life_sessions (conversation, state, started_at, role) VALUES ('ok','idle',?,'pm')",
        (time.time(),),
    )
    assert lifetime_store.failed_starts_of(conn, "pm", "/lingua") == 0
