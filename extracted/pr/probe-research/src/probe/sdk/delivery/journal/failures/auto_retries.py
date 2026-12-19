"""Dead letters re-sent by themselves: at once on each newer CLI version, then on a backoff, so no
one has to run `probe outbox retry` (Richard, 2026-12-01). Each retry is ONE attempt, and none comes
once a letter was first refused `RETRY_LIFE_SECONDS` ago (D8, T21): then it waits for a person."""

from __future__ import annotations

import json
import math
import os
import re
import time
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path

from probe.foundation.durable.durable import SYNC_FULL, file_lock, fsync_directory, write_text_atomic
from probe.sdk.delivery.journal.artifact_names.artifact_names import get_artifact_name, get_name_refusal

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
#: On a dead letter: when it first went to failed/ (epoch seconds). Written once (`stamp_dead_letter`); an automatic
#: retry and a newer CLI keep it, `probe outbox retry` drops it. On the op, not in its `auto_retry` stamp: an older
#: CLI rewrites that stamp whole on every retry and would restart the clock. A letter refused without that stamp
#: was requeued by a person (every CLI's `probe outbox retry` drops the stamp, an older one keeps this key): its 7
#: days start again, unless `KEEPS_FIRST_REFUSAL_KEY` says the requeue was no person's.
FIRST_REFUSED_KEY = "first_refused_at"
#: On an op requeued by no person (`retry_failed(should_restart_clock=False)`: a slug lookup sending its create, a
#: delivery resumed by the SDK): refused again, it keeps its `FIRST_REFUSED_KEY`. Dropped once the drain reads it.
KEEPS_FIRST_REFUSAL_KEY = "keeps_first_refusal"
#: How long after its first refusal a dead letter is still re-sent by itself (D8, T21): 7 days, the life of an
#: upload's staged bytes after its first create (`multipart.STAGED_TTL_SECONDS`). Past it: `probe outbox retry`.
RETRY_LIFE_SECONDS = 7 * 86_400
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
#: its loss was counted when it first failed (`notices`). Also on a deferred one's (`COUNT_AT_GIVE_UP_KEY`): its
#: loss is counted when its retries give up, by the record `_count_given_up` writes without this flag.
RETRIED_KEY = "retried"
#: On a dead letter Probe refused for data not landed yet (`op_handler.get_page_data_refusal`: a page naming runs or
#: metrics still queued): its refusal code, while its loss is not counted. It may land by itself on a retry, so its
#: loss counts once those retries give up (`_count_given_up`), not at its first dead letter (T19).
COUNT_AT_GIVE_UP_KEY = "count_at_give_up"
#: On the record `_count_given_up` saves: kept past the 32-record cap while its letter is in failed/ (`failures`), so
#: a look that finds the letter's key still there (its drop failed) only drops it, never counts the loss again.
COUNTED_AT_GIVE_UP_KEY = "counted_at_give_up"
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
    """The drain moves ``op`` to failed/: its backoff runs from now (a new letter starts at 0), and its
    `RETRY_LIFE_SECONDS` from its first refusal."""
    marker = op.get(AUTO_RETRY_KEY)
    is_kept = op.pop(KEEPS_FIRST_REFUSAL_KEY, None) is True
    # Its first refusal, or its first since a person requeued it (which drops `AUTO_RETRY_KEY` in every version).
    stamp_first_refusal(op, now, should_restart=not isinstance(marker, dict) and not is_kept)
    if not isinstance(marker, dict):
        marker = op[AUTO_RETRY_KEY] = {"version": get_cli_version(), "count": 0}
    marker["tried_at"] = now


def defer_data_loss(op: dict, exc: BaseException, now: float) -> bool:
    """For a dead letter going to failed/ (stamped, not an automatic retry): whether its loss waits for its retries to
    give up, a refusal for data not landed yet that a retry will send (`COUNT_AT_GIVE_UP_KEY` set). Otherwise its
    loss counts now, and an earlier deferral is dropped (a person's `probe outbox retry` refused another way)."""
    from probe.sdk.delivery.ops.op_handler import get_page_data_refusal

    code = get_page_data_refusal(op, exc)
    if code is not None and get_next_retry_at(op, get_cli_version(), now) is not None:
        op[COUNT_AT_GIVE_UP_KEY] = code
        return True
    op.pop(COUNT_AT_GIVE_UP_KEY, None)
    return False


def get_next_retry_at(op: dict, version: str, now: float | None = None) -> float | None:
    """When ``op`` (a dead letter) is due: 0.0 for now (no stamp, or one an older CLI wrote), None
    for never: its next try falls over `RETRY_LIFE_SECONDS` after its first refusal, or one of
    `_get_scheduled_at`'s nevers."""
    now = time.time() if now is None else now
    at = _get_scheduled_at(op, version, now)
    return None if at is None or _is_capped(op, at, now) else at


def stamp_first_refusal(op: dict, now: float, *, should_restart: bool = False) -> bool:
    """Start ``op``'s 7 days (`FIRST_REFUSED_KEY`) at ``now`` when it has none (or one under a clock that stepped
    back), or when ``should_restart``. Whether it wrote one."""
    if not should_restart and _get_first_refused_at(op, now) is not None:
        return False
    op[FIRST_REFUSED_KEY] = now
    return True


def is_capped_letter(op: dict, now: float | None = None) -> bool:
    """Whether the dead letter ``op`` waits for a person only because Probe first refused it over 7 days ago: it
    would be re-sent by itself otherwise (`RETRY_LIFE_SECONDS`)."""
    now = time.time() if now is None else now
    at = _get_scheduled_at(op, get_cli_version(), now)
    return at is not None and _is_capped(op, at, now)


def _is_capped(op: dict, at: float, now: float) -> bool:
    """Whether ``op``, due by its backoff at ``at``, is past its 7 days by then: never sent by itself, so no status
    may promise that try."""
    return is_past_retry_life(op, max(at, now))


def is_past_retry_life(op: dict, now: float) -> bool:
    """Whether ``op`` was first refused over `RETRY_LIFE_SECONDS` ago. A letter no drain of this CLI stamped
    has no clock yet: the service's look starts it (`_stamp_first_refusals`)."""
    first = _get_first_refused_at(op, now)
    return first is not None and now - first > RETRY_LIFE_SECONDS


def _get_first_refused_at(op: dict, now: float) -> float | None:
    """``op``'s `FIRST_REFUSED_KEY`, or None for none: missing, not a time, or written under a clock that has since
    stepped back (further ahead than a look ever waits), which is stamped again from now, never waited for."""
    try:
        first = float(op[FIRST_REFUSED_KEY])
    except (KeyError, TypeError, ValueError, OverflowError):
        return None
    return first if math.isfinite(first) and first <= now + MAX_LOOK_SECONDS else None


def _get_scheduled_at(op: dict, version: str, now: float) -> float | None:
    """When ``op`` is due by its backoff alone, whatever its age: 0.0 for now, None for never: no retry can
    deliver it (`is_final_letter`), a takeover holds it or retired it, it opens what a newer write of its own may
    have closed (`_is_superseded_by_its_close`), or it is a dataset's registration Probe refused, whose next
    version may already have gone."""
    from probe.sdk.delivery.journal.failures.discards import is_final_letter
    from probe.sdk.delivery.ops.dataset_refs import get_registered_dataset
    from probe.sdk.delivery.ops.ops import (CREATE_DISCARDED_KEY, KEY_EXPIRED_KEY, NOTE_CHANGE, NOTE_REFUSAL_KEY,
                                            PAGE_REFUSAL_KEY, REFUSED_STATUS_KEY, RUN_TOKEN_ENDED_KEY, SETTING_REFUSAL_KEY,
                                            SHAPE_REFUSAL_KEY,
                                            SUB_NOTE_CHANGE, TAG_CHANGE, TAKEOVER_HOLD_KEY, is_unfinished_rename)

    last_error = str(op.get("last_error") or "")
    if (
        op.get(TAKEOVER_HOLD_KEY) is not None
        or is_final_letter(op, last_error)
        # A refused note or tag change waits for the person (`NOTE_REFUSAL_KEY`); never `is_final_letter`,
        # which the rescuer discards unasked: its change is kept for `probe outbox retry`.
        or (op.get("kind") in (NOTE_CHANGE, SUB_NOTE_CHANGE, TAG_CHANGE) and op.get(NOTE_REFUSAL_KEY))
        # Refused for a team setting only an admin changes (`decisions_off`): the same 403 until then.
        or op.get(SETTING_REFUSAL_KEY)
        # A page write whose text the page rules refused: the same text is refused again.
        or op.get(PAGE_REFUSAL_KEY)
        # Refused for its shape (D8): the stored body is resent unchanged, so no retry or newer CLI can fix it.
        or op.get(SHAPE_REFUSAL_KEY)
        # A dataset's registration Probe refused (a 4xx, e.g. 402 at the hosted-bytes cap) released the version
        # behind it (`awaited._get_letter_standing`), which may have landed: sent by itself later, it would land
        # after that one and become `@latest` (review of #6884 R5-2). It waits for `probe outbox retry`.
        or (op.get(REFUSED_STATUS_KEY) and get_registered_dataset(op) is not None)
        # Past the server's key life (D2): resent, it could be written twice; a person decides.
        or op.get(KEY_EXPIRED_KEY)
        # Its run token ended (D19b): pinned to that token (X5), it is refused again; a person mints a new one.
        or op.get(RUN_TOKEN_ENDED_KEY)
        # What it waits for was discarded (L-f): no create will come, so it is never held in the queue for one.
        or op.get(CREATE_DISCARDED_KEY)
        or _is_retired_by_takeover(last_error)
        or _is_superseded_by_its_close(op)
        # Renamed by a `probe outbox rename` that stopped before its requeue: that rename's to finish (its fallback
        # reference still under the refused name), never requeued around it.
        or is_unfinished_rename(op)
        # A name this CLI's own rule refuses: the fallback for a letter no drain stamped (an older CLI's). One a
        # newer CLI's rule takes is retried then.
        or get_name_refusal(get_artifact_name(op)) is not None
    ):
        return None
    marker = op.get(AUTO_RETRY_KEY)
    if not isinstance(marker, dict) or _is_newer(version, marker.get("version")):
        return 0.0
    try:
        tried = float(marker["tried_at"])
        delay = get_retry_delay(int(marker["count"]))
    except (KeyError, TypeError, ValueError, OverflowError):
        return 0.0
    if not math.isfinite(tried) or tried > now + MAX_LOOK_SECONDS:
        return 0.0  # written under a clock that has since stepped back: never wait for it
    return tried + delay


def describe_failures(letters: list) -> list[dict]:
    """`probe outbox status --failed`: one short row per dead letter -- what it writes, why it failed,
    and when it is re-sent by itself ("never" when nothing will, with what to do instead)."""
    from probe.sdk.artifact.storage_handlers.multipart.queue import is_resent_when_its_run_lands
    from probe.sdk.delivery.ops.ops import (
        CREATE_DISCARDED_KEY, DELIVERY_NAMESPACE, SHAPE_REFUSAL_KEY, WAITS_FOR_RUN_KEY, is_unfinished_rename)

    version = get_cli_version()
    now = time.time()
    rows = []
    for path, op in letters:
        if not isinstance(op, dict):
            continue
        # The automatic retry and `probe outbox retry` read failed/ only; a refused multipart upload kept no
        # bytes (`settle`). `probe outbox discard` reads both folders.
        is_multipart = path is not None and Path(path).parent.parent.name == "multipart"
        at = None if is_multipart else _get_scheduled_at(op, version, now)
        is_past_life = at is not None and _is_capped(op, at, now)
        resent = ("never: refused for 7 days" if is_past_life else "never" if at is None else "soon" if at <= now else
                  datetime.fromtimestamp(at, timezone.utc).strftime("%Y-%m-%d %H:%M UTC"))
        if is_multipart and is_resent_when_its_run_lands(op):
            resent = "when its run is created"  # back in line once that run lands (`retry_failed(waits_for_run=)`)
        row = {
            "op_id": op.get("op_id"),
            "run_ref": op.get("run_ref"),
            "write": describe_write(op),
            "error": describe_error(op.get("last_error")),
            "resent": resent,
        }
        if is_multipart and op.get(WAITS_FOR_RUN_KEY) and op.get(CREATE_DISCARDED_KEY):
            # That run never lands, so nothing sends it: neither a rename nor a resend helps.
            row["next"] = f"its run's create was discarded, so it is never sent: `probe outbox discard {op.get('op_id')}` drops it"
        elif get_name_refusal(get_artifact_name(op)) is not None and path is not None and (
                Path(path).parent.parent.name == DELIVERY_NAMESPACE):
            # A delivery receipt's write is replayed exactly as it was asked for, so `rename` leaves it.
            row["next"] = (f"its name is refused on every resend: add the file again with a relative --name, then "
                           f"`probe outbox discard {op.get('op_id')}`")
        elif is_unfinished_rename(op):
            row["next"] = f"a rename stopped before it requeued it: `probe outbox rename {op.get('op_id')}` finishes it"
        elif get_name_refusal(get_artifact_name(op)) is not None:
            row["next"] = (f"its name is refused on every resend: `probe outbox rename {op.get('op_id')} NAME` "
                           "gives it a relative name and sends it again"
                           + (" (read again from its file; if that is gone, add the file again)" if is_multipart
                              else ""))
        elif is_multipart and resent == "never" and get_artifact_name(op) is None:
            row["next"] = f"`probe outbox discard {op.get('op_id')}` drops it"  # a hosted dataset's blob: no file of theirs
        elif op.get(SHAPE_REFUSAL_KEY) and is_multipart:
            row["next"] = (f"Probe refused its {op[SHAPE_REFUSAL_KEY]}: fix it and add the file again, then "
                           f"`probe outbox discard {op.get('op_id')}` drops this one")
        elif op.get(SHAPE_REFUSAL_KEY):
            row["next"] = (f"Probe refused its {op[SHAPE_REFUSAL_KEY]} and refuses it the same way on every resend: "
                           f"`probe outbox retry {op.get('op_id')}` sends it once more, "
                           f"`probe outbox discard {op.get('op_id')}` drops it")
        elif is_past_life:
            row["next"] = (f"`probe outbox retry {op.get('op_id')}` sends it again and restarts its 7 days, "
                           f"`probe outbox discard {op.get('op_id')}` drops it")
        elif is_multipart and resent == "never":
            # No retry reads its folder: added again it is a new upload; this letter only waits to be dropped.
            row["next"] = f"add the file again to send it, then `probe outbox discard {op.get('op_id')}` drops this one"
        rows.append(row)
    return rows


def describe_write(op: dict) -> str | None:
    """What one queued write does, in a few words: ``upload 'name'``, ``POST /v1/...`` or its kind."""
    upload = op.get("upload") if isinstance(op.get("upload"), dict) else {}
    if "name" in upload:
        return f"upload {upload['name']!r}"
    if op.get("method") and op.get("path"):
        return f"{op['method']} {op['path']}"
    return op.get("kind")


def describe_error(error: object) -> str:
    """A write's recorded failure, as `probe outbox status` shows it: its first line, cut at `_ERROR_CHARS`."""
    return str(error or "").strip().split("\n", 1)[0][:_ERROR_CHARS]


def read_multipart_letters(queues: list) -> tuple[list, int]:
    """Each queue's dead multipart uploads, which `settle` moves to ``multipart/failed/``, where
    `read_failed` (``failed/`` only) never looks, and how many files there are torn, counted as `read_failed`
    counts them (empty, unparseable or unreadable for good)."""
    from probe.sdk.delivery.journal.failures.failures import _READ_LATER_ERRNOS

    letters = []
    torn = 0
    for queue in queues:
        folder = Path(queue.dir) / "multipart" / "failed"
        for path in sorted(folder.glob("*.json")) if folder.is_dir() else ():
            try:
                letter = json.loads(path.read_text())
            except FileNotFoundError:
                continue  # gone meanwhile
            except OSError as exc:
                torn += exc.errno not in _READ_LATER_ERRNOS
                continue
            except ValueError:
                torn += 1
                continue
            if isinstance(letter, dict):
                letters.append((path, letter))
    return letters, torn


#: A dead letter's error in `describe_failures`, at most: its first line, cut here.
_ERROR_CHARS = 200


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


#: How long after now a dead letter no pass has counted yet is due: the next look, which `retry_dead_letters`
#: paces to `MIN_LOOK_SECONDS` anyway; the Probe service starts the pass that counts it (`_is_stranded`).
_AFTER_ITS_COUNT_S = 1.0


def _retry_queue_letters(queue, root: Path, now: float, version: str) -> tuple[int, float | None]:
    """Move ``queue``'s due dead letters back to ops/ under their own names (their FIFO place),
    each counted as a retry, and leave `DRAIN_OWED` where a drainer must start for them; count the loss of a
    deferred one no retry sends any more (`_count_given_up`). Returns (moved, when the next one left is due)."""
    letters, _ = queue.read_failed()
    # One no worker pass has counted yet (a waiting upload's, D1) waits for that count: requeued first, its record
    # would be forgotten as retried and the loss never reported (review of #6877, its merge group).
    uncounted = _get_uncounted_ids(queue)
    due: list = []
    unstamped: list = []
    given_up: list = []
    soonest: float | None = None
    for path, op in letters:
        at = get_next_retry_at(op, version, now) if isinstance(op, dict) else None
        if at is None and isinstance(op, dict) and op.get(COUNT_AT_GIVE_UP_KEY):
            given_up.append(path)
        if at is not None and op.get("op_id") in uncounted:
            at = max(at, now + _AFTER_ITS_COUNT_S)  # the next look (paced), after a worker's pass counted it
        if at is not None and at <= now:
            due.append(path)  # stamped as it goes back in line (`_move_letter_back`)
        elif at is not None:
            soonest = at if soonest is None else min(soonest, at)
            if _get_first_refused_at(op, now) is None:
                unstamped.append(path)
    if unstamped:
        _stamp_first_refusals(queue, unstamped, now, version)
    if given_up:
        _count_given_up(queue, given_up, now, version)
    if not due:
        return 0, soonest
    owed = get_drain_dir(Path(queue.dir), root) / DRAIN_OWED
    write_text_atomic(owed, f"{now}\n", mode=0o600)
    moved = 0
    for start in range(0, len(due), _MOVE_BATCH):
        with file_lock(queue.append_lock):
            # Read again under the lock: a letter's file lands before its flagged record (`_dead_letter_waiting`),
            # so the look above may have read the records from just before (review of #6877, merge group L1).
            uncounted_now = _get_uncounted_ids(queue)
            batch = sum(_move_letter_back(queue, path, now, version, uncounted_now)
                        for path in due[start:start + _MOVE_BATCH])
            if batch:
                fsync_directory(queue.ops_dir)
                fsync_directory(queue.failed_dir)
        if uncounted_now - uncounted:  # one held back here: retried at the next look, as the look above does
            soonest = min(soonest if soonest is not None else math.inf, now + _AFTER_ITS_COUNT_S)
        moved += batch
    if moved:
        known: dict = {}
        queue._count_queue(known)  # parsed before the lock: under it only newer ops are (T20)
        with file_lock(queue.append_lock):
            queue._write_status_locked(known=known)
            queue._record_dead_letters()
    return moved, soonest


def _count_given_up(queue, paths: list, now: float, version: str) -> None:
    """Count the loss of deferred letters (`COUNT_AT_GIVE_UP_KEY`) no automatic retry sends any more: each one's
    record is flagged `UNREPORTED`, so the worker's next pass counts it once (the service starts that pass,
    `_has_uncounted_dead_letter`), and the letter drops its key. Under the append lock, as `_stamp_first_refusals`.
    The records are saved before any key drops: a look killed between the two, or a records write that fails, leaves
    the key for the next look, which never counts a letter twice (one whose record is already counted, or flagged,
    only drops its key; that record outlives the 32-record cap, `COUNTED_AT_GIVE_UP_KEY`). Giving up changes no queue
    count: status.json is not rewritten."""
    from probe.sdk.delivery.journal.failures.dead_letters import UNREPORTED, make_dead_letter

    for start in range(0, len(paths), _MOVE_BATCH):
        with file_lock(queue.append_lock):
            by_id = {str(r.get("op_id")): r for r in queue.recent_dead_letters() if r.get("op_id")}
            letters, counted = [], []
            for path in paths[start:start + _MOVE_BATCH]:
                try:
                    op = json.loads(path.read_text())
                except (OSError, ValueError):
                    continue  # gone meanwhile (retried, discarded) or torn
                if not isinstance(op, dict) or get_next_retry_at(op, version, now) is not None:
                    continue
                code = op.pop(COUNT_AT_GIVE_UP_KEY, None)
                if not code:
                    continue
                letters.append((path, op))
                record = by_id.get(str(op.get("op_id")))
                if record is not None and record.get(RETRIED_KEY) is not True:
                    continue  # counted, or flagged, by an earlier look this one finishes
                # Its first refusal's record (status, route, reason), else one from the letter: a data refusal is a 422.
                record = record or {
                    **make_dead_letter(op, error=str(op.get("last_error") or ""), reason=str(code)), "status": 422}
                counted.append({key: value for key, value in record.items() if key != RETRIED_KEY}
                               | {UNREPORTED: True, COUNTED_AT_GIVE_UP_KEY: True})
            if counted and not queue._record_dead_letters(counted, sync=SYNC_FULL):
                continue  # not saved: every key stays, the next look counts them
            for path, op in letters:
                try:
                    write_text_atomic(path, json.dumps(op, indent=2) + "\n", mode=0o600)
                except OSError:
                    continue  # its record is saved: the next look only drops the key


def _stamp_first_refusals(queue, paths: list, now: float, version: str) -> None:
    """Start the 7 days (`RETRY_LIFE_SECONDS`) of letters an older CLI dead-lettered, which carry no
    `FIRST_REFUSED_KEY`: from now, the first time this CLI's look sees them. Under the append lock, which every
    move out of failed/ holds (a retry, a discard, `_move_letter_back`): a letter read there is rewritten in
    place, never brought back after it left. One that waits for a person by now (a takeover hold) is left as it is."""
    for start in range(0, len(paths), _MOVE_BATCH):
        with file_lock(queue.append_lock):
            for path in paths[start:start + _MOVE_BATCH]:
                try:
                    op = json.loads(path.read_text())
                except (OSError, ValueError):
                    continue  # gone meanwhile (retried, discarded) or torn
                if (not isinstance(op, dict) or _get_scheduled_at(op, version, now) is None
                        or not stamp_first_refusal(op, now)):
                    continue
                try:
                    write_text_atomic(path, json.dumps(op, indent=2) + "\n", mode=0o600)
                except OSError:
                    continue  # its clock starts at the next look


def _get_uncounted_ids(queue) -> set:
    """The op ids of ``queue``'s dead letters no worker pass has counted yet (`UNREPORTED`)."""
    from probe.sdk.delivery.journal.failures.dead_letters import UNREPORTED

    return {r.get("op_id") for r in queue.recent_dead_letters() if r.get(UNREPORTED) is True}


def _move_letter_back(queue, path: Path, now: float, version: str, uncounted: set) -> bool:
    """Move one due letter to ops/ with its next stamp, unless no pass has counted it yet (``uncounted``). Under the
    append lock."""
    try:
        op = json.loads(path.read_text())
    except (OSError, ValueError):
        return False  # gone meanwhile (retried, discarded) or torn
    at = get_next_retry_at(op, version, now) if isinstance(op, dict) else None
    if at is None or at > now or op.get("op_id") in uncounted:
        return False
    op[AUTO_RETRY_KEY] = _get_next_marker(op.get(AUTO_RETRY_KEY), version, now)
    op.pop(KEEPS_FIRST_REFUSAL_KEY, None)  # back in line with its stamp, which keeps the 7 days by itself
    stamp_first_refusal(op, now)  # an older CLI's letter: its 7 days start at its first retry here
    # Back in line it waits for nothing (L-e): a takeover hold or an older drain putting it back in failed/ must
    # not leave a stale mark that a run's landing would requeue it by.
    from probe.sdk.delivery.ops.ops import WAITS_FOR_RUN_KEY

    op.pop(WAITS_FOR_RUN_KEY, None)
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


def describe_past_retry_life(letters: list) -> dict | None:
    """`probe outbox status`'s entry for the dead letters no longer re-sent by themselves because Probe first
    refused them over 7 days ago (`RETRY_LIFE_SECONDS`): how many, which, and what to do."""
    now = time.time()
    ids = [str(op.get("op_id")) for _, op in letters if isinstance(op, dict) and is_capped_letter(op, now)]
    if not ids:
        return None
    return {
        "count": len(ids),
        "op_ids": ids[:_SET_ASIDE_NAMED],
        "advice": ("Probe has refused these for 7 days, so they are no longer re-sent by themselves: "
                   "`probe outbox retry <op id>` sends one again and restarts its 7 days, "
                   "`probe outbox discard <op id>` drops it"),
    }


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
    `decisions_off`). None are re-sent by themselves."""
    from probe.sdk.delivery.ops.ops import SETTING_REFUSAL_KEY

    return _describe_held_refusals(
        letters, SETTING_REFUSAL_KEY,
        lambda codes: (f"Probe refused these for a team setting ({codes}), so they are not re-sent by themselves: once "
                       "an admin turns it on, `probe outbox retry` sends them, or `probe outbox discard <op id>` drops "
                       "one"))


def describe_page_refusals(letters: list) -> dict | None:
    """`probe outbox status`'s entry for the queued page writes Probe's page rules refused for their text
    (`page_refusal`). None are re-sent by themselves."""
    from probe.sdk.delivery.ops.ops import PAGE_REFUSAL_KEY

    return _describe_held_refusals(
        letters, PAGE_REFUSAL_KEY,
        lambda codes: (f"Probe's page rules refused the text of these ({codes}), so they wait for you and are not "
                       "re-sent by themselves: fix the page and push it again, then `probe outbox discard <op id>`; "
                       "or `probe outbox retry <op id>` sends one as it is"))


def describe_shape_refusals(letters: list) -> dict | None:
    """`probe outbox status`'s entry for the dead letters Probe refused for their shape (`shape_refusal`, D8): the
    fields each named. None are re-sent by themselves."""
    from probe.sdk.delivery.ops.ops import SHAPE_REFUSAL_KEY

    return _describe_held_refusals(
        letters, SHAPE_REFUSAL_KEY,
        lambda codes: (f"Probe refused these for their shape ({codes}) and refuses them the same way on every resend, "
                       "so they are not re-sent by themselves: `probe outbox retry <op id>` sends one once more, "
                       "`probe outbox discard <op id>` drops it"))


def _describe_held_refusals(letters: list, key: str, get_advice: Callable[[str], str]) -> dict | None:
    """The dead letters stamped ``key`` with a refusal code: how many, which, the codes, and what to do
    (``get_advice(codes)``, the codes joined); None when there are none. The ids and codes are the first
    `_SET_ASIDE_NAMED`; the advice says how many more codes there are."""
    held = [op for _, op in letters if isinstance(op, dict) and op.get(key)]
    if not held:
        return None
    codes = sorted({str(op[key]) for op in held})
    named = codes[:_SET_ASIDE_NAMED]
    more = f" and {len(codes) - len(named)} more" if len(codes) > len(named) else ""
    return {
        "count": len(held),
        "op_ids": [str(op.get("op_id")) for op in held][:_SET_ASIDE_NAMED],
        "codes": named,
        "advice": get_advice(", ".join(named) + more),
    }
