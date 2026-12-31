"""A throwaway disk's undelivered outbox, tarred (the frozen v1 layout) and PUT straight to the presigned URL the
server handed the run (T9.24), so a server job drains it into the run once this machine is gone. Details: DESIGN.md."""

from __future__ import annotations

import importlib
import json
import os
import tarfile
import threading
import time
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from probe.generated.units import BYTES_PER_MIB

from ...delivery.link_life import get_renew_seconds

#: The most one spill holds: one presigned PUT (R2 takes at most 4.995 GiB in one); the server refuses more.
MAX_SPILL_BYTES = 5_363_000_000
#: A spill at `finish()` (no SIGTERM) sends for at most this long; a SIGTERM's spill, until its grace ends.
SPILL_SECONDS = 600.0
#: A writer asks its lease beat for a new URL once the one it holds is this old (a URL lasts 7 days).
SPILL_URL_REFRESH_SECONDS = 86_400.0
#: Room each op file gets in the tar: a drain rewriting it (its attempt count) meanwhile still fits, padded with
#: spaces, which JSON ignores. A file gone meanwhile is sent as NULs, which every reader skips as torn.
_OP_SLACK_BYTES = 512
_CHUNK = BYTES_PER_MIB
_FORMAT = tarfile.PAX_FORMAT
#: Folders holding staged bytes (an upload's blob, one waiting for its scan, a multipart upload's copy): capped and
#: named on the loss report when left out; the queue files never are.
#: How long a spill waits for another process that is putting logged rows in line.
_LAND_WAIT_SECONDS = 1.0
_BYTES_FOLDERS = ("blobs", "waiting", "multipart/staged")
#: The receipt namespace under a queue (`contract.V1_RECEIPTS`), packed with it.
_RECEIPTS = "delivery-v1"
#: What a spill runs (`send_spill`, the plan it packs, its PUT's transport): loaded on a thread once a run keeps a spill
#: URL (`start_loading_spill_code`), so a close on a home that stopped answering never imports from its venv on the
#: job's thread (cluster smoke S6: `finish()` waited 127-131 s on a lazy `httpx` import).
_SPILL_MODULES = ("encodings.idna", "probe.sdk.artifact.storage_handlers.multipart", "probe.sdk.delivery.journal.journal",
                  "probe.sdk.delivery.journal.contract", "probe.sdk.delivery.ops.ops")
#: How long a spill waits for that load (begun when the run opened, so long done unless the home froze); past it the
#: spill is skipped and the close says why.
SPILL_LOAD_WAIT_S = 5.0


class _SpillLoad:
    """One load of what a spill runs: ``done`` once it ended, ``error`` how it failed (None: loaded)."""

    def __init__(self) -> None:
        self.done = threading.Event()
        self.error: str | None = None


#: The load under way or last done: one at a time per process, again after one that failed.
_spill_load: _SpillLoad | None = None
_spill_load_lock = threading.Lock()
#: The loss report's fixed reason for files in a queue folder at no path of the v1 layout (`contract.is_off_v1_layout`):
#: never packed, so they stay on this machine (review of #6879 S3). Counted, never named: a person's or a newer writer's.
UNLISTED_DETAIL = "left on this machine: a queue file at no path the outbox spill packs (spill_unlisted)"


#: A multipart op's folders in a queue: packed after the staged copies, so an op whose copy changed while it was read
#: goes out marked (`contract.SPILL_CHANGED_KEY`) and the import leaves it out (E41).
_MULTIPART_OPS = ("multipart/ops/", "multipart/held/")
_STAGED = "multipart/staged/"


@dataclass(frozen=True)
class _Member:
    name: str
    path: Path
    size: int
    mtime: int
    #: A staged copy's identity on its op, (inode, size, mtime_ns): its read is checked against it (E41).
    expected: tuple | None = None

    def to_header(self) -> bytes:
        info = tarfile.TarInfo(self.name)
        info.size, info.mtime, info.mode, info.type = self.size, self.mtime, 0o600, tarfile.REGTYPE
        return info.tobuf(_FORMAT, "utf-8", "surrogateescape")


@dataclass
class SpillPlan:
    """What one spill holds: every file of the outbox but staged blobs past `MAX_SPILL_BYTES` (named in
    `left_out` by the upload that staged them), and the tar's exact length (a presigned PUT needs it). ``unlisted``:
    files in a queue folder at no v1 path, left on this machine (S3)."""

    members: list[_Member] = field(default_factory=list)
    left_out: list[str] = field(default_factory=list)
    size: int = 0
    unlisted: int = 0


@dataclass(frozen=True)
class SpillResult:
    is_sent: bool
    left_out: tuple[str, ...] = ()
    error: str | None = None
    #: Files left on this machine for being at no v1 path (`SpillPlan.unlisted`).
    unlisted: int = 0


def _get_padded_size(size: int) -> int:
    return -(-size // tarfile.BLOCKSIZE) * tarfile.BLOCKSIZE


def _get_member_bytes(member: _Member) -> int:
    return len(member.to_header()) + _get_padded_size(member.size)


def _get_end_bytes(body: int) -> int:
    """The two end blocks, then NULs up to a whole record, as `tarfile` closes an archive."""
    return 2 * tarfile.BLOCKSIZE + (-(body + 2 * tarfile.BLOCKSIZE)) % tarfile.RECORDSIZE


def make_spill_plan(queue: Path, *, max_bytes: int | None = None) -> SpillPlan:
    """The frozen v1 files of ``queue`` and its receipt namespace (`contract.V1_QUEUE_FOLDERS`/`V1_QUEUE_FILES`),
    never a link, a lock file (dot names) or anything else in the folder (another credential's queue, a kept key):
    the queue files first, then staged bytes oldest first while the tar stays within ``max_bytes``. Logged rows are put
    in line first (no server unpacks a row file); one that could not be counts as ``unlisted``."""
    from probe.sdk.delivery.journal.journal import Journal
    from probe.sdk.delivery.journal.row_log.landing import queue_rows
    from probe.sdk.delivery.journal.row_log.row_log import count_unlanded_rows

    queue_rows(Journal(queue), lock_timeout=_LAND_WAIT_SECONDS)
    max_bytes = MAX_SPILL_BYTES if max_bytes is None else max_bytes
    files: list[_Member] = []
    blobs: list[_Member] = []
    unlisted = count_unlanded_rows(queue)
    for path, is_listed in _iter_v1_files(queue):
        if not is_listed:
            unlisted += 1
            continue
        try:
            stat = path.stat()
        except OSError:
            continue
        name = path.relative_to(queue).as_posix()
        member = _Member(name, path, stat.st_size + (_OP_SLACK_BYTES if name.endswith(".json") else 0),
                         int(stat.st_mtime))
        is_bytes = any(f"/{folder}/" in f"/{name}" for folder in _BYTES_FOLDERS)
        (blobs if is_bytes else files).append(member)
    plan = SpillPlan(members=files, size=sum(_get_member_bytes(m) for m in files), unlisted=unlisted)
    left_out: list[_Member] = []
    for blob in sorted(blobs, key=lambda m: (m.mtime, m.name)):
        cost = _get_member_bytes(blob)
        if plan.size + cost + _get_end_bytes(plan.size + cost) > max_bytes:
            left_out.append(blob)
            continue
        plan.members.append(blob)
        plan.size += cost
    plan.size += _get_end_bytes(plan.size)
    plan.left_out = _get_upload_names(queue, {Path(m.name).name for m in left_out}) if left_out else []
    plan.members = _order_for_marks(plan.members)
    return plan


def _order_for_marks(members: list[_Member]) -> list[_Member]:
    """Each staged copy with the identity its op recorded, and the multipart ops last (E41)."""
    identities: dict[str, tuple] = {}
    for member in members:
        if member.name.startswith(_MULTIPART_OPS):
            try:
                op = json.loads(member.path.read_bytes())
                seen = op["multipart"]["identity"]
                identities[str(op["op_id"])] = (seen["ino"], seen["size"], seen["mtime_ns"])
            except (OSError, ValueError, KeyError, TypeError):
                continue
    marked = [replace(m, expected=identities.get(Path(m.name).name.split(".", 1)[0]))
              if m.name.startswith(_STAGED) else m for m in members]
    return sorted(marked, key=lambda m: m.name.startswith(_MULTIPART_OPS))  # stable


def _iter_v1_files(queue: Path) -> Iterator[tuple[Path, bool]]:
    """Every regular file in a v1 folder (no dot name but a hosted dataset's copy, `contract.is_v1_file`) of ``queue`` and ``queue/delivery-v1``, in name order, with whether
    it is at a `contract.V1_QUEUE_PATHS` path: the table the server unpacks by (a file anywhere else would refuse the
    whole spill there, review of #6879 R1), so only those are packed (S3). A receipt intent whose request was discarded
    is never yielded (`_is_discarded_intent`)."""
    from ...delivery.journal.contract import V1_QUEUE_FILES, V1_QUEUE_FOLDERS, is_off_v1_layout, is_v1_file

    for root in (queue, queue / _RECEIPTS):
        for name in V1_QUEUE_FILES:
            path = root / name
            if not path.is_symlink() and path.is_file():
                yield path, True
        for folder in V1_QUEUE_FOLDERS:
            top = root / folder
            if top.is_symlink() or not top.is_dir():
                continue
            for current, dirs, names in os.walk(top, followlinks=False):
                dirs[:] = sorted(d for d in dirs if not d.startswith("."))
                for name in sorted(names):
                    path = Path(current) / name
                    relative = path.relative_to(queue).as_posix()
                    if path.is_symlink() or not path.is_file() or (name.startswith(".") and not is_v1_file(relative)):
                        continue  # a dot name is a lock, but a hosted dataset's copy (`blobs/.host-<sha256>`, X1)
                    if is_v1_file(relative):
                        if not (folder == "intents" and _is_discarded_intent(root, path)):
                            yield path, True
                    elif is_off_v1_layout(relative):
                        yield path, False


def _is_discarded_intent(root: Path, intent: Path) -> bool:
    """Whether ``intent`` (`intents/<key>.json`) names a request a person discarded: its `discarded/<queue file>`
    tombstone exists. `discarded/` is never packed, and without it the import's `recover_intents` would put the
    request back in the queue and send it (review of #6879 T1). An intent that cannot be read is packed as it is:
    every reader skips it."""
    from ...delivery.journal.contract import is_plain_name

    try:
        body = json.loads(intent.read_bytes())
        filename = body["op"]["queue_filename"]
    except (OSError, ValueError, KeyError, TypeError):
        return False
    return is_plain_name(filename) and (root / "discarded" / filename).exists()


def _get_upload_names(outbox: Path, blob_names: set[str]) -> list[str]:
    """The upload names (`upload.name`, a hosted file's `relpath`) the left-out blobs were staged for, else the blob's
    own name."""
    from ...delivery.ops.ops import HOST_KEY, get_host_blob_name

    named: dict[str, str] = {}
    for ops in outbox.rglob("ops"):
        for path in sorted(ops.glob("*.json")) if ops.is_dir() else ():
            try:
                op = json.loads(path.read_text())
                upload = op.get("upload") or {}
            except (OSError, ValueError, AttributeError):
                continue
            # A staged blob is named for its hash, or `incoming-<op id>` before it is hashed (`Journal.blob_path`); a
            # multipart upload's copy `<op id>.src` (`multipart/staging.stage`).
            for blob in (upload.get("blob"), f"incoming-{op.get('op_id')}", f"{op.get('op_id')}.src"):
                if blob in blob_names and blob not in named:
                    named[blob] = str(upload.get("name") or blob)
            # A hosted dataset's copy (`blobs/.host-<sha256>`): the file it was copied from.
            host = op.get(HOST_KEY) if isinstance(op.get(HOST_KEY), dict) else {}
            for item in host.get("files") if isinstance(host.get("files"), list) else ():
                copy = get_host_blob_name(item.get("blob")) if isinstance(item, dict) else None
                if copy in blob_names and copy not in named:
                    named[copy] = str(item.get("relpath") or copy)
    return sorted(named.get(name, name) for name in blob_names)


def stream_spill(plan: SpillPlan, deadline: float) -> Iterator[bytes]:
    """The tar, exactly `plan.size` bytes, read from disk as it goes; raises TimeoutError past ``deadline``. A staged
    copy that is not, before and after its read, the file its op recorded marks that op (`SPILL_CHANGED_KEY`, E41)."""
    sent = 0
    changed: set[str] = set()
    for member in plan.members:
        header = member.to_header()
        yield header
        sent += len(header) + _get_padded_size(member.size)
        op_id = Path(member.name).name[: -len(".json")].rsplit("-", 1)[-1]
        if member.name.startswith(_MULTIPART_OPS) and op_id in changed:
            yield from _read_marked_op(member)
            continue
        is_unchanged = _is_as_recorded(member)
        yield from _read_member(member, deadline)
        if member.expected is not None and not (is_unchanged and _is_as_recorded(member)):
            changed.add(Path(member.name).name.split(".", 1)[0])
    yield b"\0" * (plan.size - sent)


def _is_as_recorded(member: _Member) -> bool:
    try:
        stat = member.path.stat()
    except OSError:
        return False
    return (stat.st_ino, stat.st_size, stat.st_mtime_ns) == member.expected


def _read_marked_op(member: _Member) -> Iterator[bytes]:
    """The op file with `SPILL_CHANGED_KEY` set, padded with spaces to its member's size; unreadable, all spaces
    (torn)."""
    from ...delivery.journal.contract import SPILL_CHANGED_KEY

    try:
        op = json.loads(member.path.read_bytes())
        op["multipart"][SPILL_CHANGED_KEY] = True
        body = json.dumps(op, separators=(",", ":")).encode()
    except (OSError, ValueError, KeyError, TypeError):
        body = b""
    body = body if len(body) <= member.size else b""
    yield body + b" " * (member.size - len(body))
    yield b"\0" * (_get_padded_size(member.size) - member.size)


def _read_member(member: _Member, deadline: float) -> Iterator[bytes]:
    left = member.size
    try:
        with member.path.open("rb") as source:
            while left > 0:
                if time.monotonic() > deadline:
                    raise TimeoutError("the spill ran out of time")
                chunk = source.read(min(_CHUNK, left))
                if not chunk:
                    break
                left -= len(chunk)
                yield chunk
    except FileNotFoundError:
        pass  # delivered meanwhile: NULs below (a reader skips the torn file)
    fill = b" " if member.name.endswith(".json") and left < member.size else b"\0"
    while left > 0:
        step = min(_CHUNK, left)
        left -= step
        yield fill * step
    yield b"\0" * (_get_padded_size(member.size) - member.size)


def send_spill(queue: Path, url: str, *, deadline: float) -> SpillResult:
    """Tar ``queue`` (one credential's queue) and PUT it to ``url``; never raises (a failed spill leaves the run's
    loss as it was)."""
    unloaded = _wait_for_spill_code(deadline)
    if unloaded is not None:
        return SpillResult(False, error=unloaded)
    import httpx

    from probe.foundation.tls.tls import ssl_context

    try:
        _resolve_changed_versions(queue)
        plan = make_spill_plan(queue)
        if plan.size > MAX_SPILL_BYTES:  # the queue files alone
            return SpillResult(False, error="the queue alone is larger than one spill")
        timeout = max(1.0, deadline - time.monotonic())
        response = httpx.put(
            url, content=stream_spill(plan, deadline), headers={"Content-Length": str(plan.size)},
            timeout=httpx.Timeout(timeout, connect=min(timeout, 10.0)), verify=ssl_context(),
        )
        if response.status_code >= 300:
            return SpillResult(False, error=f"the store answered {response.status_code}")
        return SpillResult(True, tuple(plan.left_out), unlisted=plan.unlisted)
    except Exception as exc:  # noqa: BLE001 -- best effort: the close already went
        return SpillResult(False, error=f"{type(exc).__name__}: {exc}"[:200])


def start_loading_spill_code() -> _SpillLoad | None:
    """Load what a spill runs (`_SPILL_MODULES`, httpx and its transport, certifi's bundle) on a thread: one load a
    process, begun again once one failed. That load, or None with no thread to load with."""
    global _spill_load
    with _spill_load_lock:
        load = _spill_load
        if load is not None and (not load.done.is_set() or load.error is None):
            return load
        load = _spill_load = _SpillLoad()
    try:
        threading.Thread(target=_load_spill_code, args=(load,), name="probe-spill-load", daemon=True).start()
    except RuntimeError:  # no thread (the interpreter exiting): the spill loads it, as before
        with _spill_load_lock:
            if _spill_load is load:
                _spill_load = None
        return None
    return load


def _load_spill_code(load: _SpillLoad) -> None:
    try:
        for name in _SPILL_MODULES:
            importlib.import_module(name)
        import httpx

        from probe.foundation.tls.tls import keep_certifi_bundle, ssl_context

        keep_certifi_bundle()
        httpx.Client(verify=ssl_context()).close()  # httpx imports its transport (httpcore, h11) only here
    except Exception as exc:  # noqa: BLE001 -- said by the spill that needed it
        load.error = f"{type(exc).__name__}: {exc}"[:200]
    finally:
        load.done.set()


def _wait_for_spill_code(deadline: float) -> str | None:
    """None once what a spill runs is loaded (`start_loading_spill_code`, started now if no run kept a URL before, or
    the last load failed), waited for SPILL_LOAD_WAIT_S at most; else why the spill is skipped."""
    load = start_loading_spill_code()
    if load is None:
        return None
    if not load.done.wait(max(0.0, min(SPILL_LOAD_WAIT_S, deadline - time.monotonic()))):
        return "its code could not be loaded in time (the folder Probe is installed in did not answer)"
    if load.error is not None:
        return f"its code could not be loaded: {load.error}"
    return None


def _forget_spill_load_after_fork() -> None:
    """A child forked mid-load: that load's thread is the parent's, so the child's next spill loads again."""
    global _spill_load, _spill_load_lock
    _spill_load_lock = threading.Lock()
    if _spill_load is not None and not _spill_load.done.is_set():
        _spill_load = None


if hasattr(os, "register_at_fork"):  # POSIX only
    os.register_at_fork(after_in_child=_forget_spill_load_after_fork)


def _resolve_changed_versions(queue: Path) -> None:
    """Newest wins before packing (E10): N in-place versions are N links to one inode, each packed in full otherwise,
    and the import cannot see a same-size rewrite."""
    from ...artifact.storage_handlers import multipart
    from ...delivery.journal.journal import Journal

    multipart.resolve_changed_versions(Journal(queue))


def is_outbox_throwaway(run: Any) -> bool:
    """Whether ``run``'s outbox is on a throwaway disk (asked once per run; unknown is no)."""
    cached = getattr(run, "_is_outbox_throwaway", None)
    if cached is None:
        cached = run._get_lost_with_machine() is not None
        run._is_outbox_throwaway = cached
    return cached


def save_spill_url(run: Any, answer: Any, *, is_beat_answer: bool = False) -> None:
    """Keep the spill URL a run-open or lease-beat answer carried, with when it came, and take it out of the answer:
    it is a write grant (7 days, or as long as the server says), never shown by `run.data` (M7). A beat answer to an ask that got none is remembered
    too, so the next ask waits a day (M1)."""
    url = answer.pop("spill_url", None) if isinstance(answer, dict) else None
    expires_in = answer.pop("spill_url_expires_in", None) if isinstance(answer, dict) else None
    if isinstance(url, str) and url:
        run._spill_url, run._spill_url_at = url, time.monotonic()
        run._spill_url_refresh_seconds = min(SPILL_URL_REFRESH_SECONDS, get_renew_seconds(expires_in))
        start_loading_spill_code()  # a throwaway disk's close may spill: loaded now, off the job's thread
    elif is_beat_answer and isinstance(answer, dict) and getattr(run, "_is_asking_spill_url", False):
        run._spill_url_refused_at = time.monotonic()
    if is_beat_answer:
        run._is_asking_spill_url = False


def should_ask_spill_url(run: Any) -> bool:
    """A lease beat asks for a URL when the run's outbox is on a throwaway disk and it holds none, or an old one;
    after a beat that asked got none (switched off, a keyed team, a service credential), as long again passes first:
    a day, or half of what a server on a cloud role says its URLs live."""
    if not is_outbox_throwaway(run):
        return False
    if getattr(run, "_spill_url", None) is None:
        save_spill_url(run, getattr(run, "_data", None))  # the run-open answer's
    now = time.monotonic()
    refused_at = getattr(run, "_spill_url_refused_at", None)
    refresh_seconds = getattr(run, "_spill_url_refresh_seconds", SPILL_URL_REFRESH_SECONDS)
    if refused_at is not None and now - refused_at <= refresh_seconds:
        return False
    at = getattr(run, "_spill_url_at", None)
    is_asking = at is None or now - at > refresh_seconds
    run._is_asking_spill_url = is_asking
    return is_asking


def send_run_spill(run: Any, deadline: float) -> SpillResult | None:
    """PUT ``run``'s outbox to the spill URL it holds; None when it holds none (an older server, or none granted)."""
    if getattr(run, "_spill_url", None) is None:
        save_spill_url(run, getattr(run, "_data", None))
    url = getattr(run, "_spill_url", None)
    if url is None or time.monotonic() >= deadline:
        return None
    return send_spill(get_run_queue(run), url, deadline=deadline)


def get_run_queue(run: Any) -> Path:
    """The queue ``run``'s writes live in: its client's credential queue (or the root's), never another credential's
    queue on this machine, which may hold another team's writes (H5)."""
    queue = Path(run._client.journal.dir)
    return queue.parent if queue.name == _RECEIPTS else queue
