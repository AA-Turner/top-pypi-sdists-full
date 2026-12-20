"""A running sandbox: run commands, access files, and save or fork state.

Paths in the sandbox may be absolute or relative; relative paths resolve under
:data:`WORK_DIR` (``/work``), which is also the default working directory for
commands.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import os
import posixpath
import shlex
import signal
import time
import types
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import (
    Any,
    AsyncIterator,
    Awaitable,
    Callable,
    Dict,
    Literal,
    Mapping,
    Optional,
    Sequence,
    TypeVar,
    Union,
    overload,
)

from connectrpc.code import Code
from connectrpc.errors import ConnectError

from flyteplugins.union.errors import SandboxSessionEnded, SandboxSessionError, SandboxUsageError
from flyteplugins.union.io._block_volume import ROBlockVolume
from flyteplugins.union.io._sandbox_volume import SandboxSnapshot, SandboxVolume
from flyteplugins.union.sandbox._client import (
    MAX_TRANSFER_BYTES,
    WORK_DIR,
    CommandResult,
    InputClosed,
    Process,
    SandboxClient,
    Tty,
    cancelled,
    unreached,
)
from flyteplugins.union.sandbox._session import ROUTE_ENV, Ready, SessionStartup
from flyteplugins.union.sandbox._volumes import MountMode, SessionMounts, mounts_of

T = TypeVar("T")
logger = logging.getLogger(__name__)

#: Watches going on in the background (a closed session's end), kept so they
#: are not collected.
_CLOSING: set = set()

#: Snapshot commits waited on in the background (`SnapshotFuture`), kept so
#: they are not collected.
_COMMITTING: set = set()

#: How long a snapshot whose stream was lost is asked for again, while its node commits it.
COMMIT_LOST_SECONDS = 120.0

#: How many files a directory copy moves at once.
DIR_COPY_CONCURRENCY = 16

#: How long a closed session's end may take to arrive: the worker ends it as
#: soon as it sees the close, and the end's report takes the controller's watch.
CLOSE_END_SECONDS = 30.0

#: How long the end of a closed session that keeps its disk may take (a
#: connected sandbox's, or one with ``publish_on_exit``): its worker commits
#: the disk, and checkpoints its volumes, before it ends the session, and
#: waits up to 20 minutes for that. Cancelled sooner, the disk is not kept.
KEPT_END_SECONDS = 21 * 60.0

#: A duration: seconds, or a ``timedelta``.
Duration = Union[int, float, timedelta]

#: How long a suspended sandbox stays paused by default (``suspend``, ``connect``).
DEFAULT_KEEP = timedelta(minutes=10)

#: How a :class:`Sandbox` was left (:attr:`Sandbox.left`).
Left = Literal["closed", "cancelled", "suspended", "suspend_failed", "detached"]

FileType = Literal["file", "directory", "symlink", "other"]
_FILE_TYPES: dict[int, FileType] = {1: "file", 2: "directory", 3: "symlink", 4: "other"}


def seconds(value: Duration, what: str) -> float:
    """``value`` in seconds; a ``ValueError`` naming ``what`` unless it is positive."""
    s = value.total_seconds() if isinstance(value, timedelta) else float(value)
    if s <= 0:
        raise SandboxUsageError(f"{what} must be positive, got {value!r}")
    return s


#: The longest a suspended sandbox stays paused (``keep``), in seconds.
MAX_KEEP_S = 3600


def keep_seconds(value: Duration) -> float:
    """A suspend's ``keep`` in seconds: 0 to :data:`MAX_KEEP_S` (0 keeps the
    paused VM not at all: the session ends as soon as its snapshot is
    committed). A :class:`SandboxUsageError` otherwise."""
    s = value.total_seconds() if isinstance(value, timedelta) else float(value)
    if not 0 <= s <= MAX_KEEP_S:
        raise SandboxUsageError(f"keep must be between 0 seconds and 1 hour, got {value!r}")
    return s


def _path(path: str | os.PathLike) -> str:
    """``path`` in the sandbox, absolute: relative paths are under ``/work``."""
    p = os.fspath(path)
    if not isinstance(p, str) or not p:
        raise SandboxUsageError(f"a sandbox path must be a non-empty string, got {path!r}")
    return posixpath.normpath(p if p.startswith("/") else posixpath.join(WORK_DIR, p))


@dataclass(frozen=True)
class FileEntry:
    """Metadata for a single entry returned by :meth:`FileSystem.ls` or :meth:`FileSystem.stat`."""

    #: Entry basename.
    name: str
    #: Normalized absolute path in the sandbox.
    path: str
    #: One of ``"file"``, ``"directory"``, ``"symlink"``, or ``"other"``.
    type: FileType
    #: Size in bytes.
    size: int
    #: Unix file mode bits.
    mode: int
    #: Last modification time, in UTC.
    modified_at: datetime

    @property
    def is_dir(self) -> bool:
        """``True`` if this entry is a directory."""
        return self.type == "directory"

    @classmethod
    def _from_proto(cls, info: Any) -> FileEntry:
        return cls(
            name=info.name,
            path=info.path,
            type=_FILE_TYPES.get(int(info.type), "other"),
            size=int(info.size),
            mode=int(info.mode),
            modified_at=datetime.fromtimestamp(int(info.modified_unix_ms) / 1000, tz=timezone.utc),
        )


def _fs_error(e: ConnectError, path: str) -> Exception:
    """A file call the sandbox refused, as the ``OSError`` a local one would
    raise; one that didn't reach it as a :class:`SandboxSessionError`."""
    message = f"{path}: {e.message}" if path else e.message
    if e.code == Code.PERMISSION_DENIED:
        return PermissionError(message)
    if e.code == Code.ALREADY_EXISTS:
        return FileExistsError(message)
    if e.code in (Code.INVALID_ARGUMENT, Code.FAILED_PRECONDITION, Code.OUT_OF_RANGE, Code.RESOURCE_EXHAUSTED):
        return OSError(message)
    return SandboxSessionError(f"sandbox file call failed: {message}")


def _not_found(e: BaseException) -> bool:
    return isinstance(e, ConnectError) and e.code == Code.NOT_FOUND


def _entry_name(name: str) -> str:
    """A name from a ListDir answer, if it is one plain name: the sandbox's
    answers are its code's to forge, so ``..``, ``/`` and the like are refused
    before they name a local path."""
    if not name or name in (".", "..") or "/" in name or "\\" in name or "\x00" in name:
        raise SandboxSessionError(f"the sandbox listed a file named {name!r}, which is no plain file name")
    return name


class FileSystem:
    """File operations inside a sandbox (``sb.fs``).

    Relative paths resolve under ``/work``. Refused calls raise standard Python
    file errors (``FileNotFoundError``, ``PermissionError``,
    ``FileExistsError``, or ``OSError``). Failures to reach the sandbox raise
    :class:`SandboxSessionError` or :class:`SandboxSessionEnded`.
    """

    def __init__(
        self,
        client: Callable[[], Awaitable[SandboxClient]],
        explain: Callable[[BaseException], Awaitable[BaseException]],
    ):
        self._client = client
        self._explain = explain

    async def _do(self, op: Callable[[SandboxClient], Awaitable[T]], path: str = "") -> T:
        """``op`` on the session's client. A missing ``path`` raises
        ``FileNotFoundError``; the caller's own cancel stays a cancel; a call
        that didn't reach the sandbox says the session ended, when it did."""
        c = await self._client()
        try:
            return await op(c)
        except Exception as e:
            if cancelled(e):
                raise asyncio.CancelledError from e
            if _not_found(e):
                raise FileNotFoundError(path or str(e)) from e
            if not isinstance(e, ConnectError):
                raise
            if unreached(e):
                explained = await self._explain(e)
                if explained is not e:
                    raise explained from e
            raise _fs_error(e, path) from e

    # --- bytes and text -------------------------------------------------

    async def write_bytes(self, path: str, data: bytes, *, mode: int = 0o644) -> None:
        """Write ``data`` to ``path``, overwriting any existing file and creating missing parent directories.

        At most 512 MiB per file; larger payloads raise :class:`SandboxUsageError`
        (also a ``ValueError``) before anything is sent.
        """
        target = _path(path)
        await self._do(lambda c: c.put_bytes(target, data, mode=mode, overwrite=True), target)

    async def read_bytes(self, path: str) -> bytes:
        """Read and return the bytes at ``path``. Raises ``FileNotFoundError`` if missing."""
        target = _path(path)
        return await self._do(lambda c: c.get_bytes(target), target)

    async def write_text(self, path: str, text: str, *, mode: int = 0o644) -> None:
        """Write UTF-8 ``text`` to ``path``, overwriting any existing file and creating missing parent directories."""
        await self.write_bytes(path, text.encode(), mode=mode)

    async def read_text(self, path: str) -> str:
        """Read ``path`` as UTF-8 text. Raises ``FileNotFoundError`` if missing."""
        return (await self.read_bytes(path)).decode()

    # --- directories and metadata ---------------------------------------

    async def ls(self, path: str = ".") -> list[FileEntry]:
        """List entries in ``path`` (default ``/work``), sorted by name; non-recursive."""
        target = _path(path)
        return [FileEntry._from_proto(e) for e in await self._do(lambda c: c.list_dir(target), target)]

    async def stat(self, path: str) -> FileEntry:
        """Return a :class:`FileEntry` for ``path``. Raises ``FileNotFoundError`` if missing."""
        target = _path(path)
        return FileEntry._from_proto(await self._do(lambda c: c.stat(target), target))

    async def exists(self, path: str) -> bool:
        """Return ``True`` if ``path`` exists in the sandbox, ``False`` otherwise."""
        try:
            await self.stat(path)
            return True
        except FileNotFoundError:
            return False

    async def mkdir(self, path: str, *, mode: int = 0o755) -> None:
        """Create directory ``path`` and any missing parents (like ``mkdir -p``).

        Does nothing if ``path`` is already a directory; an existing directory
        keeps its mode.
        """
        target = _path(path)
        try:
            if (await self.stat(target)).is_dir:
                return
        except FileNotFoundError:
            pass
        await self._do(lambda c: c.make_dir(target, parents=True, mode=mode), target)

    async def rm(self, path: str, *, recursive: bool = False, missing_ok: bool = False) -> None:
        """Remove a file, symlink, or empty directory.

        Pass ``recursive=True`` to remove a directory and its contents. Pass
        ``missing_ok=True`` to ignore a missing ``path``.
        """
        target = _path(path)
        try:
            await self._do(lambda c: c.remove(target, recursive=recursive), target)
        except FileNotFoundError:
            if not missing_ok:
                raise

    # --- local files ----------------------------------------------------

    async def upload(self, src: str | os.PathLike, dst: str) -> None:
        """Copy local file ``src`` to ``dst`` in the sandbox.

        Files larger than 512 MiB raise :class:`SandboxUsageError` (also a
        ``ValueError``) before being read.
        """
        local = Path(src)
        size = (await asyncio.to_thread(local.stat)).st_size
        if size > MAX_TRANSFER_BYTES:
            raise SandboxUsageError(f"{local}: {size} bytes is more than one file moves ({MAX_TRANSFER_BYTES} bytes)")
        await self.write_bytes(dst, await asyncio.to_thread(local.read_bytes))

    async def download(self, src: str, dst: str | os.PathLike) -> Path:
        """Copy sandbox file ``src`` to local path ``dst`` (creating local parents) and return ``Path(dst)``."""
        out = Path(dst)
        data = await self.read_bytes(src)
        await asyncio.to_thread(_write_local, out, data)
        return out

    async def upload_dir(self, src: str | os.PathLike, dst: str) -> None:
        """Copy local directory ``src`` under ``dst`` in the sandbox, uploading files concurrently.

        Raises ``FileNotFoundError`` or ``NotADirectoryError`` if ``src`` is
        missing or not a directory. For trees with thousands of files, upload an
        archive and unpack it with :meth:`Sandbox.run` instead.
        """
        root, base = Path(src), _path(dst)
        if not await asyncio.to_thread(root.is_dir):
            exists = await asyncio.to_thread(root.exists)
            raise NotADirectoryError(str(root)) if exists else FileNotFoundError(str(root))
        entries = await asyncio.to_thread(_walk, root)
        # Files' parents are made with them; only empty directories need making.
        has_files = {posixpath.dirname(rel) for rel, is_dir in entries if not is_dir}
        empty = [
            rel for rel, is_dir in entries if is_dir and not any(f == rel or f.startswith(rel + "/") for f in has_files)
        ]
        if not has_files:
            await self.mkdir(base)
        gate = asyncio.Semaphore(DIR_COPY_CONCURRENCY)

        async def one(rel: str, is_dir: bool) -> None:
            async with gate:
                target = posixpath.join(base, rel)
                if is_dir:
                    await self.mkdir(target)
                else:
                    await self.upload(root / rel, target)

        await asyncio.gather(
            *(one(rel, False) for rel, is_dir in entries if not is_dir), *(one(rel, True) for rel in empty)
        )

    async def download_dir(self, src: str, dst: str | os.PathLike) -> Path:
        """Copy sandbox directory ``src`` to local directory ``dst`` concurrently and return ``Path(dst)``.

        Only plain file names inside ``dst`` are written.
        """
        out = Path(dst)
        gate = asyncio.Semaphore(DIR_COPY_CONCURRENCY)
        await self._copy_tree(_path(src), out, await asyncio.to_thread(_real, out), gate)
        return out

    async def _copy_tree(self, src: str, dst: Path, root: Path, gate: asyncio.Semaphore) -> None:
        await asyncio.to_thread(dst.mkdir, parents=True, exist_ok=True)
        jobs = []
        for entry in await self.ls(src):
            local = dst / _entry_name(entry.name)
            if not (await asyncio.to_thread(_real, local)).is_relative_to(root):
                raise SandboxSessionError(f"the sandbox listed {entry.name!r}, which is outside {root}")
            if entry.is_dir:
                jobs.append(self._copy_tree(entry.path, local, root, gate))
            elif entry.type == "file":
                jobs.append(self._copy_file(entry.path, local, gate))
        await asyncio.gather(*jobs)

    async def _copy_file(self, src: str, dst: Path, gate: asyncio.Semaphore) -> None:
        async with gate:
            await asyncio.to_thread(_write_local, dst, await self.read_bytes(src))


def _real(path: Path) -> Path:
    """``path`` with its links resolved."""
    return path.resolve()


def _write_local(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def _walk(root: Path) -> list[tuple[str, bool]]:
    """(relative path, is_dir) for everything under ``root``, parents first.

    Symlinks are followed, to directories too, on every Python (``rglob``
    stopped following them in 3.13, and a linked directory came out empty);
    a link back to a directory it is inside is skipped, not looped."""
    found: list[tuple[str, bool]] = []

    def visit(at: Path, rel: str, above: frozenset[str]) -> None:
        for entry in sorted(at.iterdir()):
            name = f"{rel}/{entry.name}" if rel else entry.name
            if entry.is_dir():
                real = os.path.realpath(entry)
                if real in above:
                    continue
                found.append((name, True))
                visit(entry, name, above | {real})
            elif entry.is_file():
                found.append((name, False))

    visit(root, "", frozenset({os.path.realpath(root)}))
    return found


def _command_line(command: str | Sequence[str]) -> str:
    """A shell command line: a string as is, a list of arguments quoted so none is
    interpreted by the shell."""
    if isinstance(command, str):
        if not command.strip():
            raise SandboxUsageError("a sandbox command must not be empty")
        return command
    args = list(command)
    if not args or not all(isinstance(a, str) for a in args):
        raise SandboxUsageError(f"a sandbox command is a string, or a non-empty list of strings; got {command!r}")
    return shlex.join(args)


class SnapshotFuture:
    """Handle for an in-progress snapshot from ``sb.snapshot(wait=False)`` or ``sb.suspend(wait=False)``.

    The captured state is already fixed when this object is returned. Call
    ``await fut.wait()`` to get the committed :class:`SandboxSnapshot`. You can
    also pass ``fut`` directly to ``env.session(name, snapshot=fut)``: for a
    suspended sandbox resumed in place on the same ``SandboxEnvironment``, this
    resumes without waiting for the commit to finish.
    """

    def __init__(self, session: str, paused_ms: int, generation: int, committed: Awaitable[SandboxSnapshot]):
        #: Name of the sandbox the snapshot was taken from.
        self.session = session
        #: Duration the sandbox was paused during capture, in milliseconds.
        self.paused_ms = int(paused_ms)
        #: Snapshot generation number.
        self.generation = int(generation)
        self._committed = committed

    async def wait(self) -> SandboxSnapshot:
        """Wait for the snapshot commit to finish and return the :class:`SandboxSnapshot`.

        Raises if the commit failed. Safe to await more than once.
        """
        return await asyncio.shield(self._committed)

    def done(self) -> bool:
        """Return ``True`` if the snapshot commit has finished (succeeded or failed)."""
        d = getattr(self._committed, "done", None)
        return bool(d and d())

    def __repr__(self) -> str:
        return f"SnapshotFuture(session={self.session!r}, generation={self.generation}, done={self.done()})"


class MountedVolume:
    """A block volume mounted in a running sandbox (``sb.mounts[path]``).

    Each mount is a private copy of :attr:`volume` at :attr:`path`. Writes to a
    read-write mount are discarded when the sandbox closes, is cancelled, or
    fails unless you call :meth:`commit`. For untrusted code, mount volumes
    read-only.
    """

    def __init__(self, sb: "Sandbox", path: str, volume: ROBlockVolume, mode: MountMode):
        self._sb = sb
        #: Mount path inside the sandbox.
        self.path = path
        #: Mount mode: ``"ro"`` or ``"rw"``.
        self.mode: MountMode = mode
        #: Source volume version this mount started from (unchanged by :meth:`commit`).
        self.volume: ROBlockVolume = volume

    async def commit(self) -> ROBlockVolume:
        """Commit this mount's current state and return it as a new :class:`ROBlockVolume`.

        The sandbox keeps running; writes to this mount pause briefly during the
        commit. The sandbox's own disk is not committed (use
        :meth:`Sandbox.commit`).

        Raises :class:`SandboxUsageError` if the volume is mounted read-only.
        A committed volume holds a filesystem written by code in the sandbox; do
        not mount volumes written by untrusted code in trusted environments.
        """
        if self.mode != "rw":
            raise SandboxUsageError(
                f"the volume at {self.path} is mounted read-only in sandbox session {self._sb.name}: it can't be "
                f'committed. Mount it with Mount(volume, mode="rw") to commit what the session writes to it'
            )
        r = await self._sb._session_call(f"commit the volume at {self.path}", lambda c: c.commit_mount(self.path))
        logger.info(
            "sandbox session %s committed the volume at %s: frozen %d ms, %d ms in all",
            self._sb.name,
            self.path,
            r.frozen_ms,
            r.commit_ms,
        )
        return _committed_volume(r.volume_json, self.path)

    def __repr__(self) -> str:
        return f"MountedVolume(path={self.path!r}, mode={self.mode!r}, volume={self.volume.name!r})"


async def _node_mounts(client: SandboxClient) -> Dict[str, tuple[ROBlockVolume, MountMode]]:
    """Query the active mounts for this sandbox."""
    try:
        r = await client.list_mounts()
    except ConnectError as e:
        if e.code == Code.UNIMPLEMENTED:
            return {}
        raise
    out: Dict[str, tuple[ROBlockVolume, MountMode]] = {}
    for m in r.mounts:
        try:
            volume = _committed_volume(m.volume_json, m.path)
        except SandboxSessionError as e:
            # Listed all the same: what can be done with it (a commit) needs
            # its path and mode only.
            logger.warning("the volume mounted at %s does not read as a volume here: %s", m.path, e)
            volume = ROBlockVolume.model_construct()
        out[m.path] = (volume, "ro" if m.read_only else "rw")
    return out


#: What a committed volume's JSON must name for it to be one.
_REQUIRED_VOLUME_FIELDS = ("name", "bucket", "block_size", "index")


def _committed_volume(volume_json: str, path: str) -> ROBlockVolume:
    """Parse a committed :class:`ROBlockVolume` from its JSON payload."""
    lost = SandboxSessionError(
        f"the volume at {path} was committed, but its node's answer does not read as one; the version as the "
        f"node gave it: {volume_json}"
    )
    try:
        return ROBlockVolume.model_validate_json(volume_json)
    except Exception as e:  # pydantic's, or a block volume check
        try:
            fields = json.loads(volume_json)
        except ValueError:
            raise lost from e
        if not isinstance(fields, dict) or any(fields.get(k) in (None, "") for k in _REQUIRED_VOLUME_FIELDS):
            raise lost from e
        try:
            relaxed = ROBlockVolume.model_validate({**fields, "kind": "flyte.volume/v1"})
        except Exception as e2:
            raise lost from e2
        logger.warning(
            "the volume committed at %s does not read as an ROBlockVolume here (%s): read with its kind relaxed",
            path,
            e,
        )
        return relaxed


def _auth(ready: Ready) -> Dict[str, Any]:
    """Client auth kwargs when connecting from outside the cluster."""
    return {"auth": ready.route.client_kwargs()} if ready.route is not None else {}


class Sandbox:
    """A running sandbox, opened via ``env.session(name)`` or ``env.connect(name)``.

    Use :meth:`run` and :meth:`start` to execute commands, :attr:`fs` to access
    files, and :meth:`commit`, :meth:`snapshot`, :meth:`suspend`, or
    :meth:`fork` to save or copy state. Leaving an ``env.session`` block closes
    the sandbox gracefully (:meth:`close`); leaving an ``env.connect`` block
    applies its ``on_exit`` policy.
    """

    def __init__(
        self,
        ready: Ready,
        client: SandboxClient,
        startup: SessionStartup,
        hint: str,
        *,
        env: Any = None,
        scratch: bool = False,
        mounts: Optional[Mapping[str, tuple[ROBlockVolume, MountMode]]] = None,
    ):
        # Built only by SandboxEnvironment.session() / connect(); not meant to be constructed directly.
        #: Sandbox name: the action name inside a task, or the standalone
        #: sandbox name (accepted by ``env.connect``) outside a task.
        self.name = ready.name
        # Internal API endpoint URL for this sandbox connection.
        self._endpoint = ready.endpoint
        #: Address information for the running sandbox.
        self.address = ready.address
        #: Timing breakdown of starting and connecting to this sandbox (:class:`SessionStartup`).
        self.startup = startup
        #: For ``env.connect``: how the sandbox was obtained (``"created"``,
        #: ``"attached"``, ``"resumed"``, or ``"restored"``); ``None`` for ``env.session``.
        self.connected: Optional[str] = ready.connected or None
        #: For ``env.connect``: run generation number, starting at ``0`` and
        #: incrementing each time the sandbox is restored after a run ends.
        self.generation = ready.generation
        #: Base disk recorded when this sandbox was created (a
        #: :class:`~flyteplugins.union.remote.SandboxBaseDisk` with ``uri``,
        #: ``artifact``, ``artifact_version``, and ``describe()``), or ``None``
        #: for a fresh disk or an in-task ``env.session``.
        self.base_disk = ready.base_disk
        #: File system interface (:class:`FileSystem`) for reading, writing, and copying files.
        self.fs = FileSystem(self._connected, self._explain)
        self._ready = ready
        self._client: Optional[SandboxClient] = client
        self._hint = hint
        self._closed = False
        #: How this sandbox handle was left: ``"closed"``, ``"cancelled"``,
        #: ``"suspended"``, ``"suspend_failed"``, or ``"detached"``; ``None`` while open.
        self.left: Optional[Left] = None
        # The SandboxEnvironment that started it, for fork(); and whether its
        # disk is a scratch one, which can't be committed.
        self._env = env
        self._scratch = scratch
        # The watch for its end after a close (`close`), in the background.
        self._closing: Optional[asyncio.Task] = None
        # Suspended (`suspend`): closed here, its VM paused.
        self._suspended = False
        self._volumes: Dict[str, MountedVolume] = {
            path: MountedVolume(self, path, volume, mode) for path, (volume, mode) in (mounts or {}).items()
        }

    def _mount_modes(self) -> Dict[str, MountMode]:
        """Each mount's mode, by path."""
        return {path: v.mode for path, v in self._volumes.items()}

    @property
    def mounts(self) -> Mapping[str, MountedVolume]:
        """Read-only mapping from mount path to :class:`MountedVolume`.

        Call ``await sb.mounts[path].commit()`` on a read-write mount to save
        changes as a new :class:`ROBlockVolume`.
        """
        return types.MappingProxyType(self._volumes)

    @classmethod
    async def _open(
        cls,
        ready: Ready,
        hint: str = "",
        *,
        env: Any = None,
        scratch: bool = False,
    ) -> Sandbox:
        """Connects to a ready session, checking it answers, and learns the
        volumes it mounts from its node."""
        client = SandboxClient(ready.endpoint, ended=ready.ended, **_auth(ready))
        t = time.monotonic()
        # Both at once: the mounts are asked for on every open, and one more
        # round trip in turn would be most of an in-place resume's time.
        try:
            health, mounts = await asyncio.gather(client.health(), _node_mounts(client), return_exceptions=True)
        except BaseException:
            await client.close()
            raise
        if isinstance(health, BaseException):
            await client.close()
            if not isinstance(health, Exception):
                raise health
            e = health
            why = await ready.ended()
            if why is not None:
                raise SandboxSessionEnded(f"sandbox session {ready.name} has ended: {why}") from e
            via = (
                " through the data proxy (it needs a control plane that routes to a session's API; "
                f"set {ROUTE_ENV}=direct inside the cluster)"
                if ready.route is not None
                else ""
            )
            raise SandboxSessionError(
                f"sandbox session {ready.name} at {ready.endpoint} is not answering{via}: {e}"
            ) from e
        if isinstance(mounts, BaseException):
            await client.close()
            raise mounts
        startup = SessionStartup(
            submit=ready.startup.submit,
            ready=ready.startup.ready,
            connect=ready.startup.connect + (time.monotonic() - t),
        )
        return cls(ready, client, startup, hint, env=env, scratch=scratch, mounts=mounts)

    async def _connected(self) -> SandboxClient:
        if self._suspended:
            raise SandboxUsageError(
                f"sandbox session {self.name} is suspended: resume it with env.session(name, snapshot=...), "
                f"using the SandboxSnapshot suspend() returned"
            )
        if self._closed or self._client is None:
            raise SandboxUsageError(
                f"sandbox session {self.name} is closed: it was used after its `async with` block ended"
            )
        return self._client

    async def _explain(self, e: BaseException) -> BaseException:
        """The error for a call that failed without the sandbox answering: the
        session's end when that is why (its VM was lost, it timed out, it was
        aborted), else ``e`` itself. It waits a few seconds for an end to
        arrive, so it is asked only about failures to reach the sandbox."""
        if self._closed:
            return e
        reason = await self._ready.ended()
        if reason is None:
            return e
        return SandboxSessionEnded(f"sandbox session {self.name} has ended: {reason}")

    async def start(
        self,
        command: str | Sequence[str],
        *,
        env: Optional[Mapping[str, str]] = None,
        cwd: str = ".",
        timeout: Optional[Duration] = None,
        stdin: bool = False,
        tty: Optional[Tty] = None,
        id: Optional[str] = None,
    ) -> Process:
        """Start ``command`` and return its :class:`Process` immediately.

        ``command`` may be a shell string or a sequence of arguments (which are
        shell-quoted so each argument is passed literally without shell
        expansion). Stream output with ``async for line in p.stdout`` and await
        completion with ``await p.wait()``.

        A started command keeps running if the connection drops or across a
        snapshot or suspend. After a suspend and resume, the old ``Process``
        handle is closed, but the command keeps running and can be reattached
        via :meth:`process` using its :attr:`Process.id`.

        - ``stdin=True`` enables writing to ``p.stdin``. Leaving
          ``async with p.stdin as stdin:`` closes stdin (EOF). Without
          ``stdin`` or ``tty``, stdin is empty.
        - ``tty=sandbox.Tty(rows, cols)`` attaches a terminal. Output is merged
          on ``p.stdout`` (read with ``async for chunk in p.stdout.chunks()``),
          input is written to ``p.stdin`` (``b"\\x03"`` sends Ctrl-C), and
          ``await p.resize(rows, cols)`` updates the terminal size.
        - ``await p.signal(signal.SIGTERM)`` sends a signal to the command.
        - ``id`` assigns an identifier (:attr:`Process.id`; random by default)
          so callers can reattach with :meth:`process`. If the sandbox already
          has a command with that ``id`` (running, or ended within the last 10
          minutes), that existing command is returned and ``command`` is **not**
          started. Call :meth:`process` first if you only want to check for an
          existing command.
        """
        return await self._start(
            command, env=env, cwd=cwd, timeout=timeout, attach=True, stdin=stdin, tty=tty, execution_id=id
        )

    def port_url(self, port: int, *, scheme: str = "http") -> str:
        """Return a URL for a server listening on ``127.0.0.1:<port>`` inside the sandbox.

        Pass ``scheme="ws"`` for WebSocket connections::

            await sb.start("chromium --headless=new --remote-debugging-port=9222 ...")
            version = httpx.get(sb.port_url(9222) + "/json/version").json()
            path = urlparse(version["webSocketDebuggerUrl"]).path
            browser = await playwright.chromium.connect_over_cdp(sb.port_url(9222, scheme="ws") + path)

        Inside the cluster, the returned URL works as is (treat it as sensitive
        and do not expose it to untrusted clients). From outside the cluster,
        requests to this URL must include your Union credentials. The URL
        changes if the sandbox is restored on a new run.
        """
        if not 1 <= port <= 65535:
            raise SandboxUsageError(f"port {port}: a port is between 1 and 65535")
        if scheme not in ("http", "ws"):
            raise SandboxUsageError(f"scheme {scheme!r}: http or ws")
        if self._ready.route is not None:
            # Outside the cluster: the data proxy's route, which takes the
            # caller's Union credentials (not the session's token).
            return self._ready.route.port(port, scheme)
        base = self._endpoint.rstrip("/")
        if scheme == "ws":
            base = "ws" + base[len("http") :] if base.startswith("http") else base
        return f"{base}/port/{port}"

    async def process(self, id: str) -> Process:
        """Attach to a command started earlier with :meth:`start`, by its :attr:`Process.id`.

        Replays up to the last 4 MiB of each output stream and continues stdin
        from its current offset. Raises :class:`SandboxProcessError` if no
        command with that ``id`` exists (for example, it ended more than 10
        minutes ago or the sandbox restarted without it).

        Multiple clients may read output concurrently, but only one should write
        to stdin at a time.
        """
        client = await self._connected()
        return await client.attach(id, explain=self._explain)

    async def _start(
        self,
        command: str | Sequence[str],
        *,
        env: Optional[Mapping[str, str]],
        cwd: str,
        timeout: Optional[Duration],
        attach: bool,
        stdin: bool = False,
        tty: Optional[Tty] = None,
        execution_id: Optional[str] = None,
    ) -> Process:
        line = _command_line(command)
        timeout_s = seconds(timeout, "timeout") if timeout is not None else None
        client = await self._connected()
        # Passed only when given, so a client without names of its own still fits.
        named: Dict[str, Any] = {"execution_id": execution_id} if execution_id else {}
        proc = await client.run(
            line,
            env=dict(env) if env else None,
            cwd=_path(cwd),
            timeout_s=timeout_s,
            hint=self._hint,
            attach=attach,
            stdin=stdin,
            tty=tty,
            **named,
        )
        proc._explain = self._explain
        if stdin or tty is not None:
            # Verify the sandbox accepted the command's stdin or terminal options.
            await proc._until_started("starting a command")
        return proc

    async def run(
        self,
        command: str | Sequence[str],
        *,
        env: Optional[Mapping[str, str]] = None,
        cwd: str = ".",
        timeout: Optional[Duration] = None,
        check: bool = True,
        input: Optional[Union[bytes, str]] = None,
    ) -> CommandResult:
        """Run ``command`` to completion and return its :class:`CommandResult`.

        ``command`` may be a shell string (``"pip install -r req.txt && pytest"``)
        or a sequence of arguments (``["python", "main.py", user_input]``),
        which is shell-quoted so each argument is passed literally without shell
        expansion. Starts in ``cwd`` (relative paths resolve under ``/work``),
        merges ``env`` into the environment, and stops the command after
        ``timeout`` (seconds or a ``timedelta``).

        A nonzero exit raises :class:`SandboxCommandFailed` (carrying the
        result) unless ``check=False``. Exceeding ``timeout`` raises
        :class:`SandboxCommandTimedOut`.

        Cancelling the call kills the command; a concurrent snapshot or suspend
        also stops in-flight :meth:`run` calls. Use :meth:`start` for commands
        that should outlive those.

        Pass ``input`` (``str`` as UTF-8, or ``bytes``) to feed stdin; without
        it, stdin is empty.
        """
        proc = await self._start(command, env=env, cwd=cwd, timeout=timeout, attach=False, stdin=input is not None)
        try:
            if input is not None:
                data = input.encode() if isinstance(input, str) else bytes(input)
                # A command may read none, or only some, of its input (`head
                # -1`, one that fails at once): that is its to decide, and its
                # exit says how it went. One slow to read is waited for.
                with contextlib.suppress(InputClosed):
                    await proc._write(data, eof=True, patient=True)
            return await proc.wait(check=check)
        except BaseException as e:
            if proc.id and proc.exit_code is None:
                # It has a name the sandbox keeps it by (it is written to):
                # hanging up does not end it, a signal does.
                with contextlib.suppress(Exception):
                    await asyncio.shield(proc.signal(signal.SIGKILL))
            if isinstance(e, asyncio.CancelledError):
                # Hanging up kills it in the sandbox.
                proc._stop("the caller stopped waiting for it")
            raise

    @overload
    async def close(self, *, grace: Duration = 10, wait: bool = False, commit: Literal[False] = False) -> None: ...

    @overload
    async def close(self, *, grace: Duration = 10, wait: bool = False, commit: Literal[True]) -> SandboxVolume: ...

    async def close(self, *, grace: Duration = 10, wait: bool = False, commit: bool = False) -> Optional[SandboxVolume]:
        """Close the sandbox gracefully.

        Running commands receive SIGTERM, then SIGKILL after ``grace`` (seconds
        or ``timedelta``, at most 60 seconds), and the disk is synced. Leaving
        an ``env.session`` block calls this automatically; calling it again is a
        no-op.

        Returns once the sandbox has closed; pass ``wait=True`` to also wait for
        the sandbox run to finish. If graceful close fails, the sandbox is
        cancelled instead.

        ``commit=True`` commits the disk after commands exit, waits for the run
        to finish, and returns the :class:`SandboxVolume`. Raises
        :class:`SandboxUsageError` if already closed or started with
        ``disk="scratch"``. To save memory and running processes instead, use
        :meth:`suspend`.
        """
        if commit:
            return await self._close_committed(grace)
        if not self._closed:
            grace_s = seconds(grace, "grace")
            self.left = "closed"
            client = self._detach()
            why = ""
            try:
                if client is None:
                    why = "it had no connection"
                else:
                    await client.close_session(grace_s)
            except asyncio.CancelledError:
                # Interrupted: it may never close, so it is cancelled.
                self._watch(self._stop_quietly("its close was interrupted"))
                raise
            except Exception as e:
                why = f"it could not be closed: {e}"
            finally:
                await _drop(client)
            if why:
                logger.warning("sandbox session %s: %s; cancelling it", self.name, why)
                await self._stop_quietly(f"sandbox session close failed: {why}")
            else:
                self._watch(self._end_or_stop("closed"))
        if wait and self._closing is not None:
            await asyncio.shield(self._closing)
        return None

    async def _close_committed(self, grace: Duration) -> SandboxVolume:
        """Closes the session and returns its disk, committed as its commands left it."""
        self._committable("close(commit=True)")
        if self._closed:
            raise SandboxUsageError(f"sandbox session {self.name} is closed already: its disk can't be committed")
        grace_s = seconds(grace, "grace")
        r = await self._session_call("commit and close", lambda c: c.close_and_fork(grace_s))
        volume = _sandbox_volume(r.volume)
        self.left = "closed"
        await _drop(self._detach())
        await self._end_or_stop("closed with commit=True")
        return volume

    # --- teardown, shared by close, suspend and cancel ----------

    async def detach(self) -> None:
        """Disconnect from an ``env.connect`` sandbox and leave it running.

        Subsequent calls on this handle raise :class:`SandboxUsageError`; the
        sandbox continues running until closed, suspended, or ``max_duration``.
        Only valid for sandboxes opened with :meth:`SandboxEnvironment.connect`
        (raises :class:`SandboxUsageError` on :meth:`SandboxEnvironment.session`
        sandboxes). No-op if already closed.
        """
        if self.connected is None:
            raise SandboxUsageError(
                f"sandbox session {self.name} was started with env.session(), which nothing can reach again once "
                f"detached: close it, or start it with env.connect(name) to leave it running"
            )
        if not self._closed:
            self.left = "detached"
            await _drop(self._detach())

    def _detach(self) -> Optional[SandboxClient]:
        """Marks it closed and takes its connection: every later call is refused."""
        self._closed = True
        client, self._client = self._client, None
        return client

    def _watch(self, coro: Awaitable[None]) -> None:
        """Runs ``coro`` in the background, kept so it is not collected."""
        self._closing = asyncio.ensure_future(coro)
        _CLOSING.add(self._closing)
        self._closing.add_done_callback(_CLOSING.discard)

    def _keeps_disk(self) -> bool:
        """Whether its worker keeps its disk when it ends: a connected
        sandbox's always, a session's with ``publish_on_exit``."""
        return self.connected is not None or bool(self._env is not None and self._env.publish_on_exit)

    async def _end_or_stop(self, after: str) -> None:
        """Waits for the session to end, as its worker ends it once it is
        ``after`` (closed), its disk kept first if it keeps one; cancels it if
        the end doesn't come."""
        within = KEPT_END_SECONDS if self._keeps_disk() else CLOSE_END_SECONDS
        if await self._ready.ended(within) is None:
            logger.warning(
                "sandbox session %s did not end within %gs of being %s; cancelling it",
                self.name,
                within,
                after,
            )
            await self._stop_quietly(f"sandbox session did not end after being {after}")
            return
        # Ended. A session (not a connected sandbox, which is kept to be
        # connected to again) started outside a task is a sandbox of its own,
        # listed until removed: removed now that nothing is left to keep.
        if self.connected is None and self._ready.forget is not None:
            try:
                await self._ready.forget()
            except Exception as e:
                logger.warning("sandbox session %s ended but could not be removed: %s", self.name, e)

    async def _stop_quietly(self, reason: str) -> None:
        """Cancels the session; a failure to is logged, not raised."""
        try:
            await self._ready.stop(reason)
        except Exception as e:
            logger.warning("sandbox session %s could not be cancelled: %s", self.name, e)

    def _committable(self, what: str) -> None:
        if self._scratch:
            raise SandboxUsageError(
                f"sandbox session {self.name} is on a scratch disk, which stays on the node: it can't "
                f"{what}. Leave disk= out, or pass a SandboxVolume, to {what} it."
            )

    async def _session_call(self, what: str, call: Callable[[SandboxClient], Awaitable[T]]) -> T:
        """One try of a call to the node about the session's disk (not every
        one has the same effect twice); a failure says the session ended, when
        that is why."""
        client = await self._connected()
        try:
            return await call(client)
        except ConnectError as e:
            raise (await self._session_error(what, e)) from e

    async def _session_error(self, what: str, e: ConnectError) -> BaseException:
        """The error to raise for the node's call `what` failing with `e`."""
        if cancelled(e):
            return asyncio.CancelledError()
        if e.code == Code.FAILED_PRECONDITION:
            return SandboxUsageError(f"sandbox session {self.name} can't {what}: {e.message}")
        if unreached(e):
            explained = await self._explain(e)
            if explained is not e:
                return explained
        return SandboxSessionError(f"sandbox session {self.name} could not {what}: {e.message}")

    async def commit(self) -> SandboxVolume:
        """Commit the sandbox's disk and return it as an immutable :class:`SandboxVolume`.

        The sandbox keeps running (disk writes pause briefly during the commit).
        Pass the returned volume to ``env.session(name, disk=...)``,
        ``env.connect(name, disk=...)``, or ``SandboxEnvironment(base_disk=...)``.
        Does not commit mounted volumes (use ``sb.mounts[path].commit()``).
        Raises :class:`SandboxUsageError` for a sandbox started with
        ``disk="scratch"``.
        """
        self._committable("commit")
        r = await self._session_call("commit", lambda c: c.commit_session())
        return _sandbox_volume(r.volume)

    @overload
    async def snapshot(self, *, wait: Literal[True] = True) -> SandboxSnapshot: ...

    @overload
    async def snapshot(self, *, wait: Literal[False]) -> SnapshotFuture: ...

    async def snapshot(self, *, wait: bool = True) -> Union[SandboxSnapshot, SnapshotFuture]:
        """Capture the sandbox's disk, memory, processes, and mounts as a :class:`SandboxSnapshot`.

        The sandbox pauses briefly during capture and then keeps running. Pass
        ``wait=False`` to return a :class:`SnapshotFuture` as soon as the
        sandbox resumes running while the commit finishes in the background
        (``await fut.wait()`` yields the :class:`SandboxSnapshot`).

        Taking a snapshot resets connections: open network connections inside
        the sandbox close and in-flight :meth:`run` calls are cut; commands
        started with :meth:`start` continue running. Raises
        :class:`SandboxUsageError` for a sandbox started with ``disk="scratch"``.
        """
        self._committable("snapshot")
        client = await self._connected()
        events = client.snapshot_session().__aiter__()
        try:
            first = await events.__anext__()
        except ConnectError as e:
            raise (await self._session_error("snapshot", e)) from e
        except StopAsyncIteration:
            raise SandboxSessionError(f"sandbox session {self.name}'s snapshot ended before it was taken") from None
        kind = first.WhichOneof("event")
        if kind == "committed":
            done: asyncio.Future = asyncio.get_running_loop().create_future()
            done.set_result(self._committed(first.committed))
            fut = SnapshotFuture(self.name, first.committed.paused_ms, first.committed.snapshot.generation, done)
        else:
            task = asyncio.create_task(self._commit_of(events, client, first.taken.generation))
            _COMMITTING.add(task)
            task.add_done_callback(_COMMITTING.discard)
            fut = SnapshotFuture(self.name, first.taken.paused_ms, first.taken.generation, task)
        return await fut.wait() if wait else fut

    async def _commit_of(self, events: AsyncIterator[Any], client: SandboxClient, generation: int) -> SandboxSnapshot:
        """The committed snapshot `events` (the rest of a snapshot's or a
        suspend's stream, after its `taken` of `generation`) ends with. If
        the stream is lost first (the connection dropped), the node commits
        all the same: it is then asked for the snapshot of that generation."""
        lost: Optional[ConnectError] = None
        try:
            async for ev in events:
                if ev.WhichOneof("event") == "committed":
                    return self._committed(ev.committed)
        except ConnectError as e:
            if not unreached(e):
                raise (await self._session_error("commit its snapshot", e)) from e
            lost = e
        except (OSError, asyncio.TimeoutError):
            pass  # the connection itself, lost
        ended = SandboxSessionError(f"sandbox session {self.name}'s snapshot ended before it was committed")
        deadline = time.monotonic() + COMMIT_LOST_SECONDS
        while True:
            try:
                return self._committed(await client.get_session_snapshot(generation))
            except ConnectError as e:
                if e.code == Code.UNIMPLEMENTED:
                    # A node that can't be asked: the snapshot is committed there, and lost here.
                    if lost is not None:
                        raise (await self._session_error("commit its snapshot", lost)) from lost
                    raise ended from None
                # Still committing, or still out of reach: asked again.
                if not unreached(e) or time.monotonic() >= deadline:
                    raise (await self._session_error("commit its snapshot", e)) from e
            except (OSError, asyncio.TimeoutError):
                if time.monotonic() >= deadline:
                    raise ended from None
            await asyncio.sleep(0.25)

    def _committed(self, r: Any) -> SandboxSnapshot:
        logger.info(
            "sandbox session %s snapshotted: paused %d ms, disk frozen %d ms, %d ms in all",
            self.name,
            r.paused_ms,
            r.frozen_ms,
            r.commit_ms,
        )
        return _sandbox_snapshot(r.snapshot, self.name)

    @contextlib.asynccontextmanager
    async def fork(self, name: str, *, memory: bool = False, mounts: SessionMounts = None) -> AsyncIterator[Sandbox]:
        """Start a new ephemeral sandbox on a copy of this one, using the same :class:`SandboxEnvironment`.

        Both sandboxes continue running independently. The child is closed when
        the ``async with`` block exits::

            async with sb.fork("try-fix-1") as child:
                ...

        By default (``memory=False``), the child boots fresh on a copy of this
        sandbox's disk and mounted volumes (:attr:`mounts`) as they are at that
        instant (without committing new versions of any mounted volume). Pass
        ``mounts=...`` to mount different volumes instead (``mounts={}`` mounts
        none).

        With ``memory=True``, the child is restored from a snapshot with the
        same memory, running processes, and mounts as the parent. Open network
        connections are closed, and copied processes share existing state such
        as secrets or RNG state. Cannot be combined with ``mounts``.
        """
        if self._env is None:
            raise SandboxUsageError("fork() needs a sandbox opened with env.session() or env.connect()")
        volumes = mounts
        if memory and volumes is not None:
            raise SandboxUsageError(
                "fork(memory=True) restores the child as the parent is, with the volumes it mounts: it takes no "
                "mounts= (fork without memory to mount others)"
            )
        if memory:
            # The snapshot records each mount as it is at its pause: the
            # child is restored on those versions.
            async with self._env.session(name, snapshot=await self.snapshot()) as child:
                yield child
            return
        if volumes is not None:
            # Checked before the commit: a bad volumes= freezes and commits nothing.
            mounts_of(volumes)
            async with self._env.session(name, disk=await self.commit(), mounts=volumes) as child:
                yield child
            return
        self._committable("fork")
        client = await self._connected()
        try:
            r = await client.commit_for_fork()
        except ConnectError as e:
            if e.code != Code.UNIMPLEMENTED:
                raise (await self._session_error("fork", e)) from e
            # A node older than forks of volumes: a session mounting none
            # forks as a commit; one mounting some can't be forked whole.
            if self._volumes:
                raise SandboxSessionError(
                    f"sandbox session {self.name}'s node can't fork a session with its volumes (it is older than "
                    f"that): fork it with mounts= to name the child's"
                ) from e
            r = None
        if r is None:
            disk = await self.commit()
            owner = None
        else:
            disk = _sandbox_volume(r.volume)
            owner = r.mounts_owner or None
        async with self._env._start_session(name, volume=disk, mounts_owner=owner) as child:
            yield child

    @overload
    async def suspend(self, *, keep: Duration = DEFAULT_KEEP, wait: Literal[True] = True) -> SandboxSnapshot: ...

    @overload
    async def suspend(self, *, keep: Duration = DEFAULT_KEEP, wait: Literal[False]) -> SnapshotFuture: ...

    async def suspend(
        self, *, keep: Duration = DEFAULT_KEEP, wait: bool = True
    ) -> Union[SandboxSnapshot, SnapshotFuture]:
        """Pause the sandbox and return its :class:`SandboxSnapshot` (disk, memory, processes, and mounts).

        The sandbox stays paused for up to ``keep`` (seconds or ``timedelta``,
        default 10 minutes, at most 1 hour), bounded by ``max_duration``.
        Passing ``keep=0`` ends the sandbox as soon as its snapshot is
        committed. Leaving the ``async with`` block afterward does nothing more;
        :meth:`cancel` discards a paused sandbox that has not yet been resumed.

        For an ``env.session`` sandbox, ``env.session(name, snapshot=snap)``
        resumes the paused sandbox in place only when called on the same
        ``SandboxEnvironment`` object in this process while still within
        ``keep``; otherwise it starts a new sandbox restored from the snapshot.
        For an ``env.connect`` sandbox, ``env.connect(name)`` resumes it in
        place within ``keep`` from any process.

        Pass ``wait=False`` to return a :class:`SnapshotFuture` as soon as the
        sandbox is paused. Passing that future to
        ``env.session(name, snapshot=fut)`` can resume in place without waiting
        for the commit to finish. ``await fut.wait()`` returns the committed
        :class:`SandboxSnapshot`.

        Resumed processes experience the pause as a clock jump, open network
        connections close, in-flight :meth:`run` calls are cut, and existing
        :class:`Process` handles close (their commands keep running and can be
        reattached via :meth:`process`). Raises :class:`SandboxUsageError` if
        already closed or started with ``disk="scratch"``.
        """
        self._committable("suspend")
        if self._closed:
            raise SandboxUsageError(f"sandbox session {self.name} is closed already")
        keep_s = keep_seconds(keep)
        if not wait:
            taken = await self._suspend_taken(keep_s)
            if taken is not None:
                return taken
        r = await self._session_call("suspend", lambda c: c.suspend_session(keep_s))
        snapshot = _sandbox_snapshot(r.snapshot, self.name)
        self._suspended = True
        self.left = "suspended"
        await _drop(self._detach())
        if self._env is not None and self.connected is None:
            self._env._suspended_session(self._ready, snapshot.generation, self._mount_modes())
        if wait:
            return snapshot
        done: asyncio.Future = asyncio.get_running_loop().create_future()
        done.set_result(snapshot)
        return SnapshotFuture(self.name, 0, snapshot.generation, done)

    async def _suspend_taken(self, keep_s: float) -> Optional[SnapshotFuture]:
        """Suspend and return a :class:`SnapshotFuture` as soon as paused."""
        client = await self._connected()
        events = client.suspend_session_stream(keep_s).__aiter__()
        try:
            first = await events.__anext__()
        except ConnectError as e:
            if e.code == Code.UNIMPLEMENTED:
                return None
            raise (await self._session_error("suspend", e)) from e
        except StopAsyncIteration:
            raise SandboxSessionError(f"sandbox session {self.name}'s suspend ended before it was paused") from None
        self._suspended = True
        self.left = "suspended"
        client = self._detach()
        if first.WhichOneof("event") == "committed":
            done: asyncio.Future = asyncio.get_running_loop().create_future()
            done.set_result(self._committed(first.committed))
            await _drop(client)
            fut = SnapshotFuture(self.name, first.committed.paused_ms, first.committed.snapshot.generation, done)
        else:
            # Its connection carries the commit's event: closed once that has come.
            task = asyncio.create_task(self._commit_then_drop(events, client, first.taken.generation))
            _COMMITTING.add(task)
            task.add_done_callback(_COMMITTING.discard)
            fut = SnapshotFuture(self.name, first.taken.paused_ms, first.taken.generation, task)
        if self._env is not None and self.connected is None:
            self._env._suspended_session(self._ready, fut.generation, self._mount_modes())
        return fut

    async def _commit_then_drop(
        self, events: AsyncIterator[Any], client: SandboxClient, generation: int
    ) -> SandboxSnapshot:
        try:
            return await self._commit_of(events, client, generation)
        finally:
            await _drop(client)

    async def cancel(self, reason: str = "cancelled") -> None:
        """Abort the sandbox immediately, killing running commands.

        Unlike :meth:`close`, this does not wait for commands to exit
        gracefully or publish the disk. Discards a suspended sandbox that has
        not yet been resumed. No-op if already closed or detached.
        """
        if self._suspended:
            # Unless it was resumed meanwhile: then it is another Sandbox's.
            if self._env is not None and self._env._forget_suspended(self.name):
                self._suspended = False
                await self._ready.stop(f"suspended sandbox session cancelled: {reason}")
            return
        if self._closed:
            return
        self.left = "cancelled"
        await _drop(self._detach())
        await self._ready.stop(f"sandbox session cancelled: {reason}")

    def __repr__(self) -> str:
        return f"Sandbox(name={self.name!r})"


async def _drop(client: Optional[SandboxClient]) -> None:
    """Closes a connection, if any; a failure to is nothing to report."""
    if client is not None:
        try:
            await client.close()
        except Exception:
            pass


def _sandbox_volume(v: Any) -> SandboxVolume:
    """The node's SessionVolume as a SandboxVolume."""
    volume = SandboxVolume.model_validate_json(v.volume_json)
    return volume.model_copy(update={"base": v.base, "signature": v.signature})


def _sandbox_snapshot(s: Any, origin: str) -> SandboxSnapshot:
    """The node's SessionSnapshot, of session ``origin``, as a SandboxSnapshot."""
    snapshot = SandboxSnapshot.model_validate_json(s.volume.volume_json)
    return snapshot.model_copy(
        update={
            "base": s.volume.base,
            "signature": s.volume.signature,
            "compat_key": s.compat_key,
            "vcpus": int(s.vcpus),
            "mem_mib": int(s.mem_mib),
            "generation": int(s.generation),
            "origin_session": origin,
        }
    )
