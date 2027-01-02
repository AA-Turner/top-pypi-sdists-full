"""Tell the creator, or the operator, when a session fails or gets stuck (LIFE-3).

The daemon runs ``report`` on each pass. A session that ended as ``start_failed``, ``crashed``
or ``lost`` is told once. A session that the host runs and that still has no hook after
``[lifetime] start_kill_minutes`` (10) is ended through the host, recorded as ``start_failed``,
and told with the text its screen showed, as a trust dialog of Claude (LIFE-3, LIFE-7). A
session that ran a hook and went quiet is only reported. After two failed starts in a row the conversation has
``do_not_resume`` and the operator is told too, also when a creator exists. A session that is up with no hook signal for too long gets the
``stall`` action, which is enabled once until the next signal, so it is told once too. Nothing
here ends or signals a process.
"""

from __future__ import annotations

import contextlib
import sqlite3
import time
from collections.abc import Callable
from pathlib import Path

from . import config, creation_store, host, host_client, life_log, lifetime_store, restart, store

_WHAT = {
    "start_failed": "failed to start: its process exited before any hook",
    "crashed": "crashed: its process exited without ending the session",
    "lost": "was lost: its process was gone when cabildo looked, as after a power loss",
}


def _role_of(pid: int) -> str:
    """The role a process was started with (``CABILDO_ROLE``), or ``""``."""
    try:
        environ = Path(f"/proc/{pid}/environ").read_bytes()
    except OSError:
        return ""
    for item in environ.split(b"\0"):
        if item.startswith(b"CABILDO_ROLE="):
            return item.split(b"=", 1)[1].decode(errors="replace")
    return ""


def _end_unhooked(
    conn: sqlite3.Connection,
    row: sqlite3.Row,
    now: float,
    *,
    hosted: Callable[[], list[host.Record]],
    kill: Callable[[str], None],
    screen: Callable[[str], list[str]],
    alive: Callable[[int], bool],
    role_of: Callable[[int], str],
) -> list[str] | None:
    """End a session that the host runs and that has no hook after ``start_kill``.

    Returns the lines its screen showed, or None when nothing was ended: not in the host (cabildo
    did not start it), too early, or the process did not exit. Only ``starting`` sessions are
    ended: one that ran a hook is never killed.
    """
    limit = config.lifetime(None).start_kill
    pid = int(row["pid"] or 0)
    if row["state"] != "starting" or not limit or not pid or now - row["started_at"] < limit:
        return None
    record = next((r for r in hosted() if r.pid == pid), None)
    if record is None:
        return None
    lines = screen(record.id)
    role = role_of(pid)
    kill(record.id)
    deadline = time.monotonic() + 5.0
    while alive(pid) and time.monotonic() < deadline:
        time.sleep(0.1)
    if alive(pid):
        return None
    minutes = int(limit // 60)
    signal = f"no hook in {minutes} min" + (f", role {role} in {record.cwd}" if role else "")
    with life_log.decided_by("daemon", signal):
        lifetime_store.exited(conn, row["conversation"], pid)
    return lines


def report(
    conn: sqlite3.Connection,
    notify: Callable[[str, str], object],
    now: float | None = None,
    *,
    hosted: Callable[[], list[host.Record]] = host_client.list_sessions,
    kill: Callable[[str], None] = host_client.kill_session,
    screen: Callable[[str], list[str]] = host_client.capture,
    alive: Callable[[int], bool] = restart._alive,
    role_of: Callable[[int], str] = _role_of,
) -> int:
    """End the sessions that never ran a hook, mark the stuck ones and tell each report once.
    Returns how many were told.
    """
    when = time.time() if now is None else now
    told: list[tuple[str, str]] = []  # (conversation, what happened)
    given_up: set[str] = set()  # conversations that the operator hears about anyway
    screens: dict[str, list[str]] = {}  # what a session showed when it was ended
    for row in lifetime_store.open_sessions(conn):
        with contextlib.suppress(host_client.ClientError, OSError):
            lines = _end_unhooked(
                conn,
                row,
                when,
                hosted=hosted,
                kill=kill,
                screen=screen,
                alive=alive,
                role_of=role_of,
            )
            if lines is not None:
                screens[row["conversation"]] = lines
                continue
        what = _stuck(conn, row, when)
        if what:
            told.append((row["conversation"], what))
    for row in lifetime_store.unreported(conn):
        what = _WHAT[row["state"]]
        if screens.get(row["conversation"]):
            what += ". Its screen showed:\n  " + "\n  ".join(screens[row["conversation"]])
        if row["state"] == "start_failed" and lifetime_store.do_not_resume(
            conn, row["conversation"]
        ):
            given_up.add(row["conversation"])
            what += (
                ". It failed twice in a row, so cabildo does not resume it again. "
                f"To try yourself: claude --resume {row['conversation']}"
            )
        told.append((row["conversation"], what))
        lifetime_store.told_end(conn, row["id"])
    _tell(conn, told, notify, given_up)
    return len(told)


def _stuck(conn: sqlite3.Connection, row: sqlite3.Row, now: float) -> str:
    """Apply ``stall`` to an open session that went quiet, and say what to tell. ``""`` when
    there is nothing new. A session that gave a signal after its mark loses the mark.
    """
    conversation, state = row["conversation"], row["state"]
    bus = store.get_session(conn, conversation)
    limits = config.lifetime(bus["cwd"] if bus is not None else None)
    seen = float(bus["last_seen_at"] or 0) if bus is not None else 0.0
    if state == "starting":
        since, limit = row["started_at"], limits.start_timeout
        what = "has not started: no hook for {} s. Its process still runs"
    elif state == "working":
        since, limit = max(seen, row["started_at"]), limits.stuck_working
        what = "is stuck: it works and gave no hook signal for {} min"
    elif state == "waiting":
        since, limit = row["waits_since"] or row["started_at"], limits.stuck_waiting
        what = "is stuck: it has waited {} min for a person"
    else:
        return ""
    if row["stuck_at"] is not None:
        if state != "starting" and seen > row["stuck_at"]:
            lifetime_store.turn(conn, conversation, "prompt" if state == "working" else "wait")
        return ""
    if not limit or now - since < limit:
        return ""
    lifetime_store.apply(conn, conversation, "stall")
    quiet = now - since
    return what.format(int(quiet if state == "starting" else quiet // 60))


def _name(conn: sqlite3.Connection, conversation: str) -> str:
    bus = store.get_session(conn, conversation)
    where = f", {bus['cwd']}" if bus is not None and bus["cwd"] else ""
    name = store.display_name(bus, conversation)
    return f"{name} (conversation {conversation[:8]}{where})"


def _tell(
    conn: sqlite3.Connection,
    told: list[tuple[str, str]],
    notify: Callable[[str, str], object],
    given_up: set[str],
) -> None:
    """One message to the creator of each session that has a running one. What is left for the
    operator goes in one message, so a reboot does not send one for each session.
    """
    operator: list[str] = []
    for conversation, what in told:
        body = f"{_name(conn, conversation)} {what}."
        creator = creation_store.report_to(conn, conversation, "")
        if creator:
            _post(conn, conversation, creator, body)
        if not creator or conversation in given_up:
            operator.append(body)
    if operator:
        text = "\n".join(operator)
        _post(conn, "cabildo", store.HUMAN_SESSION, text)
        notify(f"cabildo: {len(operator)} session(s) need a look", text)


def _post(conn: sqlite3.Connection, sender: str, to: str, body: str) -> None:
    store.post_message(
        conn, from_session=sender, from_handle=None, to_session=to, body=body, urgent=True
    )
