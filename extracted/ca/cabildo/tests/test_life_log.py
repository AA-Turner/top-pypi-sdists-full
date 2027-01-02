"""The journal of session state changes (LIFE-8)."""

from __future__ import annotations

import subprocess
import time
from collections.abc import Iterator

import pytest

pytest.importorskip("musil")
from cabildo import cli, daemon, life_log, lifetime_store


@pytest.fixture
def process() -> Iterator[subprocess.Popen]:
    child = subprocess.Popen(["sleep", "60"])
    yield child
    child.kill()
    child.wait()


def _journal(conn, conversation: str = "") -> list[tuple[str, str, str]]:
    return [
        (r["from_state"], r["to_state"], r["action"]) for r in life_log.events(conn, conversation)
    ]


def test_each_state_change_adds_one_event(conn, process) -> None:
    lifetime_store.seen(conn, "c1", process.pid)
    lifetime_store.turn(conn, "c1", "prompt")
    lifetime_store.turn(conn, "c1", "rest")

    states = [(a, b) for a, b, _ in _journal(conn, "c1")]
    assert states[-2:] == [("starting", "working"), ("working", "idle")]
    row = life_log.events(conn, "c1")[-1]
    assert (row["action"], row["conversation"]) == ("rest", "c1")
    assert row["life_id"] == conn.execute("SELECT id FROM life_sessions").fetchone()["id"]


def test_a_refused_change_writes_no_event(conn) -> None:
    from musil.machine import Refused

    before = life_log.last_id(conn)
    with pytest.raises(Refused):
        lifetime_store.apply(conn, "nobody", "rest")

    assert life_log.last_id(conn) == before


def test_the_event_says_who_decided_and_on_what_signal(conn, process) -> None:
    lifetime_store.seen(conn, "c1", process.pid)
    with life_log.decided_by("daemon", "no hook signal for too long"):
        lifetime_store.apply(conn, "c1", "prompt")

    row = life_log.events(conn, "c1")[-1]
    assert (row["decided_by"], row["signal"]) == ("daemon", "no hook signal for too long")
    assert "by daemon" in life_log.line(row) and "on no hook signal" in life_log.line(row)


def test_an_exit_is_recorded_with_its_process(conn, process) -> None:
    lifetime_store.seen(conn, "c1", process.pid)
    lifetime_store.turn(conn, "c1", "prompt")
    process.kill()
    process.wait()

    lifetime_store.exited(conn, "c1", process.pid)

    row = life_log.events(conn, "c1")[-1]
    assert (row["to_state"], row["signal"]) == ("crashed", f"exit of process {process.pid}")


def test_the_log_filters_by_conversation_prefix_and_time(conn, process) -> None:
    lifetime_store.seen(conn, "abc123", process.pid)
    conn.execute("UPDATE life_events SET at=at-7200")
    lifetime_store.seen(conn, "def456", process.pid + 100000)

    assert {r["conversation"] for r in life_log.events(conn, "abc")} == {"abc123"}
    assert {r["conversation"] for r in life_log.events(conn, since=time.time() - 60)} == {"def456"}


def test_events_are_never_updated_by_a_later_change(conn, process) -> None:
    lifetime_store.seen(conn, "c1", process.pid)
    first = life_log.events(conn, "c1")[0]
    lifetime_store.turn(conn, "c1", "prompt")

    assert tuple(life_log.events(conn, "c1")[0]) == tuple(first)


@pytest.mark.parametrize(("text", "ago"), [("2h", 7200), ("30m", 1800), ("3d", 259200)])
def test_since_takes_a_length_of_time(text: str, ago: int) -> None:
    assert life_log.parse_since(text, now=1_000_000.0) == 1_000_000.0 - ago


def test_since_takes_a_date_and_refuses_the_rest() -> None:
    assert life_log.parse_since("2027-01-02") == time.mktime((2027, 1, 2, 0, 0, 0, 0, 0, -1))
    with pytest.raises(ValueError, match="--since takes"):
        life_log.parse_since("yesterday")


def test_the_daemon_writes_one_journal_line_for_each_new_event(conn, process, monkeypatch) -> None:
    lines: list[str] = []
    monkeypatch.setattr(daemon, "_log", lambda msg, level="info": lines.append(msg))
    monkeypatch.setattr(daemon, "_life_seen", [-1])
    lifetime_store.seen(conn, "c1", process.pid)
    daemon._journal_life(conn)  # the first pass only remembers where the table ends
    assert lines == []

    lifetime_store.turn(conn, "c1", "prompt")
    daemon._journal_life(conn)
    daemon._journal_life(conn)  # nothing new: no second line

    assert len(lines) == 1
    assert lines[0].startswith("life: ") and "starting -> working" in lines[0]


def test_life_log_prints_the_events(conn, process, capsys) -> None:
    lifetime_store.seen(conn, "c1", process.pid)
    lifetime_store.turn(conn, "c1", "prompt")

    assert cli.main(["life", "log", "c1", "--since", "1h"]) == 0

    out = capsys.readouterr().out.splitlines()
    assert out and all("c1" in line for line in out) and "-> working" in out[-1]


def test_life_log_refuses_a_bad_since(home, capsys) -> None:
    assert cli.main(["life", "log", "--since", "soon"]) == 2
    assert "--since takes" in capsys.readouterr().err
