"""After the worker delivered a run's close: wait until the server has STORED the run's queued data
(its applied watermark), then raise for what it refused on this attempt (infra I15d)."""

from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any, Callable, Sequence

from probe.generated.units import SECONDS_PER_HOUR, SECONDS_PER_MINUTE

#: How often the run is read again while the server reports data accepted but not stored.
POLL_SECONDS = 1.0
PROGRESS_EVERY_SECONDS = 5.0
#: With no limit of the caller's (plan D1 = A): the wait stops once the server stored nothing for this long, or
#: the run could not be read for this long. Apply retries a busy store every 30 s: this is four missed retries.
STALL_SECONDS = 120.0
#: The server's refusal kind for a write a newer attempt superseded (`RefusalKind.STALE_WRITER`).
_STALE_WRITER = "stale_writer"

#: Why the server holds a run's accepted data back (`ingest.waiting_reason`), as the wait line says it. A value
#: not listed (a newer server's) is shown as is.
WAITING_REASONS = {
    "store_busy:write_epoch": "the points store is busy (its write bookkeeping is slow)",
    "store_busy:clickhouse": "the points store is busy",
    "run_locked": "another write holds this run",
    "slow_reads": "this run's reads in the points store are slow",
}


class RunGone(Exception):
    """A run read the server refuses for good: the run is in the trash (410 `in_trash`) or not found
    (404 "run not found"). Its store would never be seen, so nothing waits for it."""


def is_run_gone(exc: BaseException) -> bool:
    """Whether a failed run read says the run is in the trash or does not exist (not a blip)."""
    from probe.sdk import errors

    return (isinstance(exc, errors.RosError) and exc.in_trash) or errors.names_no_such_run(exc)


def wait_for_stored_data(
    read_row: Callable[[], Any],
    row: Any,
    *,
    run_ref: str,
    write_epoch: int | None,
    deadline: float | None = None,
    stall_seconds: float | None = None,
    cap_deadline: Callable[[float | None], float | None] | None = None,
    on_progress: Callable[[str], None] | None = None,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
    first_poll: float = POLL_SECONDS,
    seen_refusals: Sequence[dict] = (),
    must_confirm: bool = False,
) -> Any:
    """``row``: the run as just read (`GET /v1/runs/{id}`), None when that read failed (a `RunGone` when it said
    the run is gone); ``read_row``
    reads it again (None on a failed read, asked again; `RunGone` when the server says the run is in
    the trash or not found: the wait ends with the last row it has). A server without the ingest queue, or a team
    off it, serves no `ingest`: the row as is. Otherwise waits until the applied watermark reaches what was
    accepted when the wait began (another writer still logging never holds it), a line every ~5 s, with no
    total cap while the server keeps storing. ``deadline`` (monotonic; `flush_timeout`, a SIGTERM's grace, a
    throwaway disk's 30 min) ends it, the last row returned while the server stores on; no sleep runs past it.
    ``stall_seconds`` (`STALL_SECONDS`, passed only when the caller set no limit) ends it once a read shows
    nothing stored for that long (neither the applied watermark nor the stored point count above what any read
    showed), or once no read answered for that long; a failed read never counts as stored. Each end says why. Raises
    `DeliveryIncomplete` (`DATA_REFUSED`) for refusals on ``write_epoch``: at catch-up, at the limit and at a
    stall alike (the last row's). ``cap_deadline``: asked at each poll, as the delivery waiter asks it, it brings the
    deadline forward once a SIGTERM is ending the process: another run open here needs what is left of its grace.
    ``first_poll``: the first pause between two reads; it doubles up to `POLL_SECONDS`. ``seen_refusals``: the run's
    refusals from before the caller's own writes, left out (a run keeps every refusal for life). ``must_confirm``: the
    caller goes on only once the data is stored, so a Ctrl-C and a run that is gone raise instead of returning."""
    say = on_progress or _print_progress
    started = said = clock()
    poll = first_poll
    try:
        if isinstance(row, RunGone):  # the first read's answer: the run is gone
            raise row
        while not isinstance(row, dict):  # the read failed: the store is unknown, not done
            now = clock()
            deadline, stall_seconds = cap_limits(cap_deadline, deadline, stall_seconds)
            if deadline is not None and now >= deadline:
                say(_render_unconfirmed_line(run_ref, _get_limit_name(deadline, stall_seconds, cap_deadline)))
                return row
            if stall_seconds is not None and now - started >= stall_seconds:
                say(_render_unread_line(run_ref, None, stall_seconds))
                return row
            if must_confirm and now - said >= PROGRESS_EVERY_SECONDS:
                said = now
                say(f"probe: run {run_ref}: could not read the run for {_say_seconds(now - started)}; trying again")
            sleep(_poll_seconds(clock, deadline, poll))
            poll = min(poll * 2, POLL_SECONDS)
            row = read_row()
        ingest = _get_ingest(row)
        if ingest is None:
            return row
        # A run's messages share one partition, so its offsets compare: this one is the last accepted.
        target = ingest.get("accepted_offset")
        moved_at = answered_at = clock()
        stored_most = _get_stored(ingest)  # the most any read showed stored: a read behind it is not progress
        is_answered = True  # the last read answered: what it shows of the store is current
        while not has_reached(ingest, target):
            now = clock()
            deadline, stall_seconds = cap_limits(cap_deadline, deadline, stall_seconds)
            if deadline is not None and now >= deadline:
                say(_render_line(run_ref, ingest, now - started,
                                 stopped_by=_get_limit_name(deadline, stall_seconds, cap_deadline)))
                _raise_for_refusals(ingest, run_ref, write_epoch, seen_refusals)  # already reported: the limit never drops them
                return row
            if stall_seconds is not None and is_answered and now - moved_at >= stall_seconds:
                say(_render_stalled_line(run_ref, ingest, stall_seconds))
                _raise_for_refusals(ingest, run_ref, write_epoch, seen_refusals)
                return row
            if stall_seconds is not None and now - answered_at >= stall_seconds:
                say(_render_unread_line(run_ref, ingest, stall_seconds))
                _raise_for_refusals(ingest, run_ref, write_epoch, seen_refusals)  # seen before the reads failed (Codex OV3)
                return row
            if now - said >= PROGRESS_EVERY_SECONDS:
                said = now
                say(_render_line(run_ref, ingest, now - started))
            sleep(_poll_seconds(clock, deadline, poll))
            poll = min(poll * 2, POLL_SECONDS)
            fresh = read_row()
            fresh_ingest = _get_ingest(fresh)
            is_answered = fresh_ingest is not None
            if is_answered:
                answered_at = clock()
                stored = _get_stored(fresh_ingest)
                if _has_stored_more(stored_most, stored):
                    moved_at = answered_at
                stored_most = _get_most(stored_most, stored)
                row, ingest = fresh, fresh_ingest
    except RunGone:
        if must_confirm:
            raise
        say(f"probe: run {run_ref}: the server no longer serves this run (it is in the trash, or not found); "
            "not waiting for its data to be stored")
        return row
    except KeyboardInterrupt:
        if must_confirm:
            raise
        return row
    _raise_for_refusals(ingest, run_ref, write_epoch, seen_refusals)
    return row


def cap_limits(
    cap_deadline: Callable[[float | None], float | None] | None, deadline: float | None, stall_seconds: float | None,
) -> tuple[float | None, float | None]:
    """A wait's two limits, ``deadline`` brought forward by ``cap_deadline``. One it moved is a limit that was set, as
    in a close the SIGTERM started: no stall rule beside it."""
    capped = deadline if cap_deadline is None else cap_deadline(deadline)
    return (deadline, stall_seconds) if capped == deadline else (capped, None)


def _get_limit_name(deadline, stall_seconds: float | None, cap_deadline) -> str:
    """Whose limit ended the wait. With the stall rule on the caller set none: it is D28's, a throwaway disk's."""
    if cap_deadline is not None and cap_deadline(None) == deadline:
        return "this job is being stopped"
    return "the limit you set" if stall_seconds is None else "the most a close waits with its queue on a throwaway disk"


def _poll_seconds(clock: Callable[[], float], deadline: float | None, poll: float) -> float:
    """The pause before the next read: ``poll``, or what is left of the caller's limit."""
    return poll if deadline is None else max(0.0, min(poll, deadline - clock()))


def _raise_for_refusals(ingest: dict, run_ref: str, write_epoch: int | None, seen: Sequence[dict] = ()) -> None:
    """Raise `DeliveryIncomplete` (`DATA_REFUSED`) for what the server refused of this attempt, ``seen`` left out."""
    from probe.sdk.delivery.outbox.waiter import DeliveryIncomplete, WaitOutcome, WaitResult

    refusals = _drop_seen([r for r in get_refusals(ingest) if _is_this_attempt(r, write_epoch)], seen)
    if refusals:
        raise DeliveryIncomplete(WaitResult(outcome=WaitOutcome.DATA_REFUSED, run_ref=run_ref, refusals=refusals))


def get_refusals(ingest: dict | None) -> list[dict]:
    """Every refusal a run read's `ingest` lists, for the run's whole life."""
    return [refusal for refusal in (ingest or {}).get("refusals") or () if isinstance(refusal, dict)]


def _drop_seen(refusals: list[dict], seen: Sequence[dict]) -> list[dict]:
    """``refusals`` without what ``seen`` already counted. The server adds to one line per kind and epoch, so a line
    that grew keeps only what was added."""
    before = {(r.get("kind"), r.get("write_epoch")): r for r in seen}
    new = []
    for refusal in refusals:
        old = before.get((refusal.get("kind"), refusal.get("write_epoch")))
        if old is None:
            new.append(refusal)
        elif int(refusal.get("messages") or 0) > int(old.get("messages") or 0):
            new.append({**refusal, **{name: max(0, int(refusal.get(name) or 0) - int(old.get(name) or 0))
                                     for name in ("messages", "points")}})
    return new


def has_reached(ingest: dict, target: Any) -> bool:
    """Is every message accepted up to ``target`` applied (stored or refused)?"""
    if not isinstance(target, int):
        return bool(ingest.get("is_caught_up", True))  # nothing was accepted, or an odd answer
    applied = ingest.get("applied_offset")
    return isinstance(applied, int) and applied >= target


def _get_stored(ingest: dict) -> dict[str, int]:
    """What a read shows stored: its applied watermark and its count of stored points, each where served."""
    return {key: value for key in ("applied_offset", "applied_points") if isinstance(value := ingest.get(key), int)}


def _has_stored_more(most: dict[str, int], stored: dict[str, int]) -> bool:
    """Does a read show more stored than any before: a higher watermark (a first one counts), or more stored points
    (a large message settles its points before the watermark passes it)."""
    if stored.get("applied_offset", -1) > most.get("applied_offset", -1):
        return True
    return "applied_points" in most and stored.get("applied_points", -1) > most["applied_points"]


def _get_most(most: dict[str, int], stored: dict[str, int]) -> dict[str, int]:
    return {**most, **{key: max(value, most.get(key, value)) for key, value in stored.items()}}


def _get_ingest(row: Any) -> dict | None:
    ingest = row.get("ingest") if isinstance(row, dict) else None
    return ingest if isinstance(ingest, dict) else None


def _is_this_attempt(refusal: Any, write_epoch: int | None) -> bool:
    """A refusal of this attempt's writes: its epoch, or one the batch did not name. A handle with no epoch sends
    writes no fence refuses, so a stale writer's refusal is another attempt's (the server counts those since N20)."""
    if not isinstance(refusal, dict):
        return False
    epoch = refusal.get("write_epoch")
    if write_epoch is None:
        return refusal.get("kind") != _STALE_WRITER
    return epoch is None or epoch == write_epoch


def describe_storing(ingest: dict, now: datetime | None = None) -> str:
    """Why the server has not stored a run's accepted data yet, from the run read's `ingest`: "accepted 40 s ago;
    waiting 3 min: the points store is busy". Each part only when the server serves it (an older one serves none:
    ""); the reason only while the data is still pending. `apply_lag_seconds` is never read: it was the topic's lag
    (every team's runs), never this run's, and the server serves null since G18."""
    now = now or datetime.now(timezone.utc)
    accepted = _read_time(ingest.get("accepted_at"))
    line = "" if accepted is None else f"accepted {_say_seconds((now - accepted).total_seconds())} ago"
    reason = ingest.get("waiting_reason")
    if isinstance(reason, str) and reason and not ingest.get("is_caught_up", False):
        since = _read_time(ingest.get("waiting_since"))
        waited = "" if since is None else f" {_say_seconds((now - since).total_seconds())}"
        line += f"{'; ' if line else ''}waiting{waited}: {WAITING_REASONS.get(reason, reason)}"
    return line


def _read_time(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:  # Python 3.10's fromisoformat does not read a trailing `Z`
        when = datetime.fromisoformat(value[:-1] + "+00:00" if value.endswith("Z") else value)
    except ValueError:
        return None
    return when if when.tzinfo is not None else when.replace(tzinfo=timezone.utc)


def _say_seconds(seconds: float) -> str:
    seconds = max(0.0, seconds)  # a clock a little ahead of the server's never reads as the future
    if seconds < 120:
        return f"{round(seconds)} s"
    if seconds < 7200:
        return f"{round(seconds / SECONDS_PER_MINUTE)} min"
    return f"{seconds / SECONDS_PER_HOUR:.1f} h"


def _render_line(run_ref: str, ingest: dict, waited: float, *, stopped_by: str | None = None) -> str:
    amount = _say_amount(ingest)
    why = describe_storing(ingest)
    why = f" ({why})" if why else ""
    if stopped_by is not None:
        return (
            f"probe: run {run_ref}: stopped waiting after {round(waited)} s "
            f"({stopped_by}); the "
            f"server is still storing {amount}{why} and does so without this process"
        )
    return (
        f"probe: run {run_ref}: delivered; the server is still storing {amount}{why} "
        f"({round(waited)} s so far); Ctrl-C to stop waiting"
    )


def _render_unconfirmed_line(run_ref: str, stopped_by: str) -> str:
    """A limit ended the wait before any read answered (smoke S1.1 run C: it used to end silently)."""
    return (
        f"probe: run {run_ref}: stopped waiting ({stopped_by}) before the server confirmed it stored the run's data; "
        f"the server keeps the data and the close and stores them without this process; "
        f"probe run check {run_ref} shows what it stores or refuses"
    )


def _render_stalled_line(run_ref: str, ingest: dict, stall_seconds: float) -> str:
    why = describe_storing(ingest)
    why = f" ({why})" if why else ""
    return (
        f"probe: run {run_ref}: stopped waiting: the server stored nothing for {_say_seconds(stall_seconds)}{why}; "
        f"it is still storing {_say_amount(ingest)} and does so without this process; "
        f"probe run check {run_ref} shows what it stores or refuses"
    )


def _render_unread_line(run_ref: str, ingest: dict | None, stall_seconds: float) -> str:
    """No read answered: what was stored meanwhile is unknown (Codex OV7), so the line says what was last seen."""
    seen = "" if ingest is None else f" ({_say_amount(ingest)} pending when last seen)"
    return (
        f"probe: run {run_ref}: stopped waiting: could not read the run for {_say_seconds(stall_seconds)}; "
        f"the server keeps the data and the close{seen} and stores them without this process; "
        f"probe run check {run_ref} shows what it stores or refuses"
    )


def _say_amount(ingest: dict) -> str:
    points = int(ingest.get("pending_points") or 0)
    return f"{points:,} point(s)" if points else "its last data"


def _print_progress(line: str) -> None:
    from probe.sdk.capture.logs.early import print_status

    print_status(line)  # outside the run's saved log: the wait's line is not the script's output
