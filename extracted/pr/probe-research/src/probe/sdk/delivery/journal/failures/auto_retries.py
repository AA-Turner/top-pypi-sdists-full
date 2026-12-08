"""Dead letters re-sent by themselves: at once on each newer CLI version, then on a backoff, so no
one has to run `probe outbox retry` (Richard, 2026-12-01). Each retry is ONE attempt."""

from __future__ import annotations

import json
import math
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path

from probe.foundation.durable.durable import file_lock, fsync_directory, write_text_atomic

#: Stamped on every dead letter: ``{"version", "count", "tried_at"}`` (the newest CLI that retried
#: it, its retries since, when it was last sent or failed). On an op in ``ops/`` it marks an
#: automatic retry, which the drain gives one attempt (`settle.settle_failure`); `retry_failed`
#: drops it.
AUTO_RETRY_KEY = "auto_retry"
#: Wait after a failure: 15 min, doubled per retry, at most a day.
FIRST_DELAY_SECONDS = 15 * 60.0
MAX_DELAY_SECONDS = 24 * 3600.0
#: 15 min doubled 7 times is past the day's cap.
_MAX_DOUBLINGS = 7
#: How often the Probe service may read failed/: at least 5 and at most 15 min apart.
MIN_LOOK_SECONDS = 5 * 60.0
MAX_LOOK_SECONDS = 15 * 60.0
#: Its mtime is when the next look is due; its text the CLI version that wrote it.
_LOOK_STAMP = ".auto-retry-at"
#: In the folder a drainer is started for (a root, or a credential queue): letters went back in
#: line there and no drainer has been started for them yet. Written before the first move and
#: removed once one starts, so a crash or a refused start never strands them in ops/.
DRAIN_OWED = ".auto-retry-drain"
#: On a `dead_letters.json` record of a letter an automatic retry sent and the server refused again:
#: its loss was counted when it first failed (`notices`).
RETRIED_KEY = "retried"
#: Letters moved per hold of the append lock: a `log()` waiting on it waits for 64 rewrites at
#: most, never a whole backlog (its wait gives up after 10 s and drops the write).
_MOVE_BATCH = 64


def get_cli_version() -> str:
    from probe.foundation.version.version import VERSION

    return str(VERSION)


def get_retry_delay(count: int) -> float:
    return min(FIRST_DELAY_SECONDS * 2 ** min(max(count, 0), _MAX_DOUBLINGS), MAX_DELAY_SECONDS)


def is_auto_retry(op: dict) -> bool:
    return isinstance(op.get(AUTO_RETRY_KEY), dict)


def stamp_dead_letter(op: dict, now: float) -> None:
    """The drain moves ``op`` to failed/: its backoff runs from now (a new letter starts at 0)."""
    marker = op.get(AUTO_RETRY_KEY)
    if not isinstance(marker, dict):
        marker = op[AUTO_RETRY_KEY] = {"version": get_cli_version(), "count": 0}
    marker["tried_at"] = now


def get_next_retry_at(op: dict, version: str, now: float | None = None) -> float | None:
    """When ``op`` (a dead letter) is due: 0.0 for now (no stamp, or one an older CLI wrote), None
    for never: no retry can deliver it (`is_final_letter`), a takeover holds it or retired it, or
    it opens what a newer write of its own may have closed (`_is_superseded_by_its_close`)."""
    from probe.sdk.delivery.journal.failures.discards import is_final_letter
    from probe.sdk.delivery.ops.ops import (KEY_EXPIRED_KEY, NOTE_CHANGE, NOTE_REFUSAL_KEY, SETTING_REFUSAL_KEY,
                                            TAKEOVER_HOLD_KEY)

    last_error = str(op.get("last_error") or "")
    if (
        op.get(TAKEOVER_HOLD_KEY) is not None
        or is_final_letter(op, last_error)
        # A refused note change waits for the person (`NOTE_REFUSAL_KEY`); never `is_final_letter`,
        # which the rescuer discards unasked: its text is kept for `probe outbox retry`.
        or (op.get("kind") == NOTE_CHANGE and op.get(NOTE_REFUSAL_KEY))
        # Refused for a team setting only an admin changes (`decisions_off`): the same 403 until then.
        or op.get(SETTING_REFUSAL_KEY)
        # Past the server's key life (D2): resent, it could be written twice; a person decides.
        or op.get(KEY_EXPIRED_KEY)
        or _is_retired_by_takeover(last_error)
        or _is_superseded_by_its_close(op)
    ):
        return None
    marker = op.get(AUTO_RETRY_KEY)
    if not isinstance(marker, dict) or _is_newer(version, marker.get("version")):
        return 0.0
    now = time.time() if now is None else now
    try:
        tried = float(marker["tried_at"])
        delay = get_retry_delay(int(marker["count"]))
    except (KeyError, TypeError, ValueError, OverflowError):
        return 0.0
    if not math.isfinite(tried) or tried > now + MAX_LOOK_SECONDS:
        return 0.0  # written under a clock that has since stepped back: never wait for it
    return tried + delay


def _is_newer(version: str, than: object) -> bool:
    """Whether CLI ``version`` is newer than ``than``: only an update makes a letter due at once.
    Two releases sharing one outbox (an NFS home) never reset each other's backoff."""
    return _get_version_key(version) > _get_version_key(than)


def _get_version_key(version: object) -> tuple[int, ...]:
    return tuple(int(part) for part in re.findall(r"\d{1,9}", str(version or "")))


def _is_retired_by_takeover(last_error: str) -> bool:
    """A close the takeover retired (`status_holds._release_status_writes`): the relaunch owns
    the run's verdict, and an old close without a write epoch would still end it."""
    from probe.sdk.delivery.ops.ops import RETIRED_BY_TAKEOVER

    return last_error.startswith(RETIRED_BY_TAKEOVER)


def _is_superseded_by_its_close(op: dict) -> bool:
    """Whether ``op`` opens what a later write of its own closes: a span pushed before its end,
    or a run status that is not a verdict. The server keeps the last write, so sent again after
    that close landed it would undo it (the span running again). Its close, if refused too, is
    a letter of its own and is retried."""
    from probe.sdk import routes
    from probe.sdk.delivery.ops.ops import _is_run_close

    body = op.get("body") if isinstance(op.get("body"), dict) else {}
    write = routes.classify(str(op.get("method") or ""), str(op.get("path") or "")).op
    if write is routes.WriteOp.SPANS:
        spans = body.get("spans") if isinstance(body.get("spans"), list) else []
        return any(isinstance(span, dict) and not span.get("ended_at") for span in spans)
    return write is routes.WriteOp.RUN_PATCH and body.get("status") is not None and not _is_run_close(op)


def get_drain_dir(queue_dir: Path, root: Path) -> Path:
    """The folder whose drainer delivers ``queue_dir``'s ops: its credential queue (each has its
    own, `drain(credential_queues=False)`), else the outbox ``root``."""
    from probe.sdk.delivery.ops.ops import CREDENTIAL_NAMESPACE

    for folder in (queue_dir, queue_dir.parent):
        if folder.parent.name == CREDENTIAL_NAMESPACE:
            return folder
    return root


def _retry_queue_letters(queue, root: Path, now: float, version: str) -> tuple[int, float | None]:
    """Move ``queue``'s due dead letters back to ops/ under their own names (their FIFO place),
    each counted as a retry, and leave `DRAIN_OWED` where a drainer must start for them.
    Returns (moved, when the next one left is due)."""
    letters, _ = queue.read_failed()
    due: list = []
    soonest: float | None = None
    for path, op in letters:
        at = get_next_retry_at(op, version, now) if isinstance(op, dict) else None
        if at is not None and at <= now:
            due.append(path)
        elif at is not None:
            soonest = at if soonest is None else min(soonest, at)
    if not due:
        return 0, soonest
    owed = get_drain_dir(Path(queue.dir), root) / DRAIN_OWED
    write_text_atomic(owed, f"{now}\n", mode=0o600)
    moved = 0
    for start in range(0, len(due), _MOVE_BATCH):
        with file_lock(queue.append_lock):
            batch = sum(_move_letter_back(queue, path, now, version) for path in due[start:start + _MOVE_BATCH])
            if batch:
                fsync_directory(queue.ops_dir)
                fsync_directory(queue.failed_dir)
        moved += batch
    if moved:
        known: dict = {}
        queue._count_queue(known)  # parsed before the lock: under it only newer ops are (T20)
        with file_lock(queue.append_lock):
            queue._write_status_locked(known=known)
            queue._record_dead_letters()
    return moved, soonest


def _move_letter_back(queue, path: Path, now: float, version: str) -> bool:
    """Move one due letter to ops/ with its next stamp. Under the append lock."""
    try:
        op = json.loads(path.read_text())
    except (OSError, ValueError):
        return False  # gone meanwhile (retried, discarded) or torn
    at = get_next_retry_at(op, version, now) if isinstance(op, dict) else None
    if at is None or at > now:
        return False
    op[AUTO_RETRY_KEY] = _get_next_marker(op.get(AUTO_RETRY_KEY), version, now)
    write_text_atomic(path, json.dumps(op, indent=2) + "\n", mode=0o600)
    os.replace(path, queue.ops_dir / path.name)
    return True


def _get_next_marker(marker: object, version: str, now: float) -> dict:
    """A letter's stamp as it goes back in line: a newer CLI starts its count again; otherwise the
    count goes on under the newest version that retried it."""
    if not isinstance(marker, dict) or _is_newer(version, marker.get("version")):
        return {"version": version, "count": 0, "tried_at": now}
    try:
        count = max(int(marker["count"]), 0) + 1
    except (KeyError, TypeError, ValueError, OverflowError):
        count = 0
    return {"version": str(marker.get("version")), "count": count, "tried_at": now}


def retry_due_letters(journal, *, now: float | None = None) -> tuple[int, float | None]:
    """Requeue the due dead letters of ``journal`` and every queue under it (`namespaces`). Returns
    (moved, when the next one left is due)."""
    now = time.time() if now is None else now
    version = get_cli_version()
    moved = 0
    soonest: float | None = None
    for queue in journal.namespaces():
        part, at = _retry_queue_letters(queue, Path(journal.dir), now, version)
        moved += part
        if at is not None:
            soonest = at if soonest is None else min(soonest, at)
    return moved, soonest


def retry_dead_letters(journal) -> int:
    """The Probe service's look at one outbox root: requeue due dead letters at most every
    `MIN_LOOK_SECONDS`, and at once under a new CLI version. One stat and a tiny read when not
    due; never while paused. Returns how many went back in line."""
    stamp = journal.dir / _LOOK_STAMP
    version = get_cli_version()
    now = time.time()
    try:
        # A stamp further out than a look ever waits was written under a clock that has since
        # stepped back: looked past, never waited for.
        if now < stamp.stat().st_mtime <= now + MAX_LOOK_SECONDS and stamp.read_text().strip() == version:
            return 0
    except OSError:
        pass
    if not journal.dir.is_dir() or journal.paused:
        return 0
    soonest: float | None = None
    try:
        moved, soonest = retry_due_letters(journal, now=now)
    finally:
        # The soonest letter's time, kept 5-15 min out (a letter written meanwhile waits 15 min
        # anyway); after a failed look, 5 min, never the next minute's look.
        later = min(max(soonest or 0.0, now + MIN_LOOK_SECONDS), now + MAX_LOOK_SECONDS)
        try:
            write_text_atomic(stamp, version + "\n", mode=0o600)
            os.utime(stamp, (later, later))
        except (OSError, ValueError, OverflowError):
            pass
    return moved


def describe_auto_retries(letters: list) -> str | None:
    """`probe outbox status`'s line: how many dead letters are re-sent by themselves and when."""
    version = get_cli_version()
    now = time.time()
    times = [at for _, op in letters if isinstance(op, dict) and (at := get_next_retry_at(op, version, now)) is not None]
    if not times:
        return None
    soonest = min(times)
    when = "soon" if soonest <= now else datetime.fromtimestamp(soonest, timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return f"{len(times)} dead letter(s) are re-sent by themselves; the next one {when}"


#: Set-aside letters `probe outbox status` names by op id, at most.
_SET_ASIDE_NAMED = 20


def describe_set_aside(letters: list) -> dict | None:
    """`probe outbox status`'s entry for the dead letters kept because they may already be in Probe
    (`key_expired`): how many, which, and what to do. A bare `probe outbox retry` skips them."""
    from probe.sdk.delivery.ops.ops import KEY_EXPIRED_KEY

    ids = [str(op.get("op_id")) for _, op in letters if isinstance(op, dict) and op.get(KEY_EXPIRED_KEY)]
    if not ids:
        return None
    return {
        "count": len(ids),
        "op_ids": ids[:_SET_ASIDE_NAMED],
        "advice": ("these may already be in Probe, and a resend could write them twice, so `probe outbox retry` "
                   "skips them: check each is not there, then `probe outbox retry <op id>` sends it, or "
                   "`probe outbox discard <op id>` drops it"),
    }


def describe_setting_refusals(letters: list) -> dict | None:
    """`probe outbox status`'s entry for the dead letters Probe refused for a team setting (`setting_refusal`,
    `decisions_off`): how many, which, the codes, and what to do. None are re-sent by themselves."""
    from probe.sdk.delivery.ops.ops import SETTING_REFUSAL_KEY

    held = [op for _, op in letters if isinstance(op, dict) and op.get(SETTING_REFUSAL_KEY)]
    if not held:
        return None
    codes = sorted({str(op[SETTING_REFUSAL_KEY]) for op in held})
    return {
        "count": len(held),
        "op_ids": [str(op.get("op_id")) for op in held][:_SET_ASIDE_NAMED],
        "codes": codes,
        "advice": (f"Probe refused these for a team setting ({', '.join(codes)}), so they are not re-sent by "
                   "themselves: once an admin turns it on, `probe outbox retry` sends them, or "
                   "`probe outbox discard <op id>` drops one"),
    }

