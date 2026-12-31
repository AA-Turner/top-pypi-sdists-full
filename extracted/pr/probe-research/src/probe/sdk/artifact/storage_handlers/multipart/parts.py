"""Move the bytes: PUT parts from the staged copy in parallel; sha256 the copy on a background thread."""

from __future__ import annotations
import threading
from contextlib import contextmanager
from contextvars import ContextVar
import time
from concurrent.futures import ThreadPoolExecutor, wait
from typing import Any, Callable

from .....foundation.signal_safe import get_caller_setup
from .... import errors
from ....delivery.transport.deadlines import deadline_scope
from ....delivery.link_life import LinkLife
from ...hashing import fingerprint
from probe.sdk.artifact.storage_handlers.multipart.doors import _grant
from probe.sdk.artifact.storage_handlers.multipart.staging import _check_staged
#: Part PUTs in flight at once, per upload.
PARALLEL_PARTS = 4
#: Consecutive slices with refused part URLs and nothing sent before the upload is permanently refused.
_MAX_REFUSED_SLICES = 3
#: Part URLs asked for per request (the server's own cap).
_PART_URL_BATCH = 100


#: True inside `upload_now` before a kill (`KILL_AT_ENV`): a part in flight stops at the deadline, mid-body.
should_cut_mid_part: ContextVar[bool] = ContextVar("probe_multipart_cut_mid_part", default=False)
#: When (`time.monotonic()`) a slice of this thread stops starting parts, whatever its own time: `stop_starting_parts`.
_last_start: ContextVar[float] = ContextVar("probe_multipart_last_start", default=float("inf"))

_HASHING: dict[str, dict] = {}
_HASHING_LOCK = threading.RLock()


@contextmanager
def stop_starting_parts(at: float):
    """No slice run in this block starts a part after ``at`` (`probe outbox drain`'s deadline); one in flight ends."""
    token = _last_start.set(at)
    try:
        yield
    finally:
        _last_start.reset(token)


def get_last_start() -> float:
    return _last_start.get()


def _hash_staged(state: dict) -> tuple[str, int]:
    """sha256 of the staged copy, checked unchanged before and after the read."""
    _check_staged(state)
    digest, size = fingerprint(state["staged_path"])
    _check_staged(state)
    return digest, size


def _hash_in_background(op_id: str, state: dict) -> tuple[str, int] | None:
    """The staged copy's (sha256, size), hashed on a daemon thread so the drain pass
    does not wait ~30 s per 10 GB. None while running (come back later); a process
    dying mid-hash restarts it next visit. Raises what the hash raised. Keyed by the identity it hashes too, so a
    job started before a restart is never handed to the visit after it (E1)."""
    identity = state.get("identity") or {}
    key = f"{op_id}:{identity.get('ino')}:{identity.get('size')}:{identity.get('mtime_ns')}"
    with _HASHING_LOCK:
        job = _HASHING.get(key)
        if job is None:
            for stale in [k for k in _HASHING if k.split(":", 1)[0] == op_id]:
                del _HASHING[stale]
            job = {"done": threading.Event(), "result": None, "error": None}
            _HASHING[key] = job

            def run(job=job, state=dict(state)) -> None:
                try:
                    job["result"] = _hash_staged(state)
                except BaseException as exc:  # noqa: BLE001 -- handed to the caller
                    job["error"] = exc
                finally:
                    job["done"].set()

            threading.Thread(target=run, name="probe-multipart-hash", daemon=True).start()
            return None
        if not job["done"].is_set():
            return None
        del _HASHING[key]
    if job["error"] is not None:
        raise job["error"]
    return job["result"]


def _send_parts(
    client: Any,
    upload: dict,
    state: dict,
    numbers: list[int],
    deadline: float,
    save: Callable[[], None],
) -> None:
    """PUT these parts from the staged copy, `PARALLEL_PARTS` at a time, starting none after ``deadline``.

    A store failure is TRANSIENT (it blinked; part URLs expire after an hour and
    the next slice asks again): never an auth block. Exception: a store that keeps
    refusing the signed URLs (`UploadRefused`, #2075): `_MAX_REFUSED_SLICES`
    slices in a row that sent nothing make it permanent and the drain records the
    reference row instead of retrying for the 7 days after the first create."""
    # Only `upload_now` before a kill cuts a part mid-body at ``deadline``; every other caller lets one finish.
    cut_at = deadline if should_cut_mid_part.get() else None
    part_size = int(state["part_size"])
    path = state["staged_path"]
    waiting = list(numbers)
    while waiting:
        if time.monotonic() >= deadline:
            return
        asked, waiting = waiting[:_PART_URL_BATCH], waiting[_PART_URL_BATCH:]
        grant = _grant(
            client,
            upload,
            state["upload_id"],
            {"part_numbers": asked},
        ) or {}
        parts, life = list(grant.get("parts") or ()), LinkLife.start(grant.get("expires_in"))
        first_parts = {int(part["part_number"]) for part in parts[:PARALLEL_PARTS]}

        def put(part: dict) -> bool:
            if time.monotonic() >= deadline:
                return False
            # An old URL is not started: its part waits for the next ask. The first ones always are, so each ask sends.
            if life.is_old() and int(part["part_number"]) not in first_parts:
                return False
            number = int(part["part_number"])
            with deadline_scope(cut_at):
                client.transport.put_part(
                    part["url"],
                    path,
                    offset=(number - 1) * part_size,
                    length=int(part["size"]),
                    # A keyed upload's key (research-os T13 step 4): sent verbatim, never logged.
                    headers=part.get("upload_headers") or None,
                )
            return True

        pool = ThreadPoolExecutor(max_workers=PARALLEL_PARTS, thread_name_prefix="probe-part",
                                  initializer=get_caller_setup())
        try:
            outcomes = [pool.submit(put, part) for part in parts]
            if cut_at is not None:
                # A part stalled in a socket wait (its timeout was set when it started) is not waited for past the
                # cut: the caller still has the server upload to settle before the kill.
                wait(outcomes, timeout=max(0.0, cut_at - time.monotonic()))
                if not all(f.done() for f in outcomes):
                    raise errors.DeadlineExceeded("upload: a part was still in flight at the deadline")
            failures = [f.exception() for f in outcomes if f.exception() is not None]
            sent = sum(1 for f in outcomes if f.exception() is None and f.result())
        finally:
            pool.shutdown(wait=cut_at is None, cancel_futures=True)
        if sent and state.get("refused_slices"):
            state["refused_slices"] = 0
            save()
        if not failures:
            waiting = [int(p["part_number"]) for p, f in zip(parts, outcomes) if not f.result()] + waiting
            continue
        deadline_hit = next((e for e in failures if isinstance(e, errors.DeadlineExceeded)), None)
        if deadline_hit is not None:
            raise deadline_hit
        refused = [e for e in failures if isinstance(e, errors.UploadRefused)]
        if refused and not sent:
            state["refused_slices"] = int(state.get("refused_slices") or 0) + 1
            save()
            if state["refused_slices"] >= _MAX_REFUSED_SLICES:
                raise refused[0]
        first = refused[0] if refused else failures[0]
        # Object storage, not the API: not an auth block nor "server unreachable" for other lanes.
        raise errors.ServerError(
            f"object storage refused a part ({getattr(first, 'status', None)}): {first}", status=503
        ) from None
