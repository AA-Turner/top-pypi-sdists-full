"""A running sandbox: run commands and move files in and out.

Data moves through the session API between the calling task and the sandbox;
the sandbox itself has no access to the run's object storage. Moving
``flyte.io.File``/``Dir`` in and out, staged by the platform rather than
through the task, is not supported yet.

Paths in the sandbox may be absolute or relative; relative ones are under
:data:`WORK_DIR` (``/work``), where commands also start.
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
from datetime import timedelta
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

FileType = Literal["file", "directory", "symlink", "other"]
_FILE_TYPES: dict[int, FileType] = {1: "file", 2: "directory", 3: "symlink", 4: "other"}


def seconds(value: Duration, what: str) -> float:
    """``value`` in seconds; a ``ValueError`` naming ``what`` unless it is positive."""
    s = value.total_seconds() if isinstance(value, timedelta) else float(value)
    if s <= 0:
        raise ValueError(f"{what} must be positive, got {value!r}")
    return s


def keep_seconds(value: Duration) -> float:
    """A suspend's ``keep`` in seconds: 0 or more (0 keeps the paused VM not at
    all: the session ends as soon as its snapshot is committed). A
    ``ValueError`` if it is negative."""
    s = value.total_seconds() if isinstance(value, timedelta) else float(value)
    if not s >= 0:
        raise ValueError(f"keep must be 0 or more seconds, got {value!r}")
    return s


def _path(path: str | os.PathLike) -> str:
    """``path`` in the sandbox, absolute: relative paths are under ``/work``."""
    p = os.fspath(path)
    if not isinstance(p, str) or not p:
        raise ValueError(f"a sandbox path must be a non-empty string, got {path!r}")
    return posixpath.normpath(p if p.startswith("/") else posixpath.join(WORK_DIR, p))


@dataclass(frozen=True)
class FileEntry:
    """One entry from :meth:`FileSystem.ls` or :meth:`FileSystem.stat`."""

    name: str
    path: str
    type: FileType
    size: int
    mode: int
    modified_unix_ms: int

    @property
    def is_dir(self) -> bool:
        return self.type == "directory"

    @classmethod
    def _from_proto(cls, info: Any) -> FileEntry:
        return cls(
            name=info.name,
            path=info.path,
            type=_FILE_TYPES.get(int(info.type), "other"),
            size=int(info.size),
            mode=int(info.mode),
            modified_unix_ms=int(info.modified_unix_ms),
        )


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
    """File access inside a sandbox (``sb.fs``). Relative paths are under ``/work``."""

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
            if not unreached(e):
                raise
            explained = await self._explain(e)
            if explained is e:
                raise
            raise explained from e

    # --- bytes and text -------------------------------------------------

    async def write_bytes(self, path: str, data: bytes, *, mode: int = 0o644) -> None:
        """Writes ``data`` to ``path``, replacing it, and creating its parent
        directories. At most :data:`~flyteplugins.union.sandbox._client.MAX_TRANSFER_BYTES`
        (512 MiB) in one file: a larger one raises ``ValueError`` before it is sent."""
        target = _path(path)
        await self._do(lambda c: c.put_bytes(target, data, mode=mode, overwrite=True), target)

    async def read_bytes(self, path: str) -> bytes:
        """Raises ``FileNotFoundError`` if ``path`` doesn't exist."""
        target = _path(path)
        return await self._do(lambda c: c.get_bytes(target), target)

    async def write_text(self, path: str, text: str) -> None:
        """Writes ``text`` (UTF-8) to ``path``, replacing it, and creating its parent directories."""
        await self.write_bytes(path, text.encode())

    async def read_text(self, path: str) -> str:
        """``path`` decoded as UTF-8. Raises ``FileNotFoundError`` if it doesn't exist."""
        return (await self.read_bytes(path)).decode()

    # --- directories and metadata ---------------------------------------

    async def ls(self, path: str = ".") -> list[FileEntry]:
        """Entries of one directory (default ``/work``), sorted by name; not recursive."""
        target = _path(path)
        return [FileEntry._from_proto(e) for e in await self._do(lambda c: c.list_dir(target), target)]

    async def stat(self, path: str) -> FileEntry:
        """Raises ``FileNotFoundError`` if ``path`` doesn't exist."""
        target = _path(path)
        return FileEntry._from_proto(await self._do(lambda c: c.stat(target), target))

    async def exists(self, path: str) -> bool:
        try:
            await self.stat(path)
            return True
        except FileNotFoundError:
            return False

    async def mkdir(self, path: str, *, mode: int = 0o755) -> None:
        """Creates the directory ``path`` and any missing parents; nothing if it
        exists (``mkdir -p``): an existing directory keeps its mode."""
        target = _path(path)
        try:
            if (await self.stat(target)).is_dir:
                return
        except FileNotFoundError:
            pass
        await self._do(lambda c: c.make_dir(target, parents=True, mode=mode), target)

    async def rm(self, path: str, *, recursive: bool = False) -> None:
        """Removes a file, symlink or empty directory; ``recursive=True`` for a directory and its contents."""
        target = _path(path)
        await self._do(lambda c: c.remove(target, recursive=recursive), target)

    # --- local files ----------------------------------------------------

    async def upload(self, src: str | os.PathLike, dst: str) -> None:
        """Copies the local file ``src`` to ``dst`` in the sandbox. A file over
        512 MiB raises ``ValueError`` before it is read."""
        local = Path(src)
        size = (await asyncio.to_thread(local.stat)).st_size
        if size > MAX_TRANSFER_BYTES:
            raise ValueError(f"{local}: {size} bytes is more than one file moves ({MAX_TRANSFER_BYTES} bytes)")
        await self.write_bytes(dst, await asyncio.to_thread(local.read_bytes))

    async def download(self, src: str, dst: str | os.PathLike) -> Path:
        """Copies ``src`` from the sandbox to the local path ``dst``; returns ``dst``."""
        out = Path(dst)
        data = await self.read_bytes(src)
        await asyncio.to_thread(_write_local, out, data)
        return out

    async def upload_dir(self, src: str | os.PathLike, dst: str) -> None:
        """Copies the local directory ``src`` to ``dst`` in the sandbox (its
        contents go under ``dst``), several files at once. Each file is a call
        of its own: for a tree of thousands, upload an archive and unpack it
        with :meth:`Sandbox.run` instead."""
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
        """Copies the tree under ``src`` in the sandbox to the local directory
        ``dst``, several files at once; returns ``dst``. Only plain names from
        the sandbox are written, all under ``dst``."""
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
            raise ValueError("a sandbox command must not be empty")
        return command
    args = list(command)
    if not args or not all(isinstance(a, str) for a in args):
        raise ValueError(f"a sandbox command is a string, or a non-empty list of strings; got {command!r}")
    return shlex.join(args)


class SnapshotFuture:
    """A snapshot taken, from ``await sb.snapshot(wait=False)``: what it holds
    is fixed and its session runs on. ``await fut.wait()`` returns it as a
    :class:`SandboxSnapshot` once committed, which is when it can be restored
    anywhere; ``env.session(name, snapshot=fut)`` waits for it too, unless it
    is a suspend's to resume in place: that resume goes ahead as soon as the
    node lets it (once what the snapshot holds is fixed), the commit going on
    behind. The node commits it whether or not anyone waits."""

    def __init__(self, session: str, paused_ms: int, generation: int, committed: Awaitable[SandboxSnapshot]):
        #: The session it was taken of.
        self.session = session
        #: How long its VM was paused, in ms.
        self.paused_ms = int(paused_ms)
        #: Its generation in its volume's lineage.
        self.generation = int(generation)
        self._committed = committed

    async def wait(self) -> SandboxSnapshot:
        """The snapshot, once committed. Raises if its commit failed (the
        session runs on, with no snapshot). Waiting again returns the same."""
        return await asyncio.shield(self._committed)

    def done(self) -> bool:
        """Whether it is committed (or its commit failed)."""
        d = getattr(self._committed, "done", None)
        return bool(d and d())

    def __repr__(self) -> str:
        return f"SnapshotFuture(session={self.session!r}, generation={self.generation}, done={self.done()})"


class MountedVolume:
    """A block volume a session mounts (``sb.volumes["/ckpt"]``): a private
    copy of :attr:`volume`, at :attr:`path`, read-only or read-write.

    What the session writes to it is kept only by :meth:`commit`: a session
    that closes, is cancelled or fails drops what it wrote since. A volume
    committed from a sandbox holds an ext4 filesystem its code wrote, which
    the kernel of whatever mounts it next reads: for code you don't trust,
    mount volumes read-only, or none."""

    def __init__(self, sb: "Sandbox", path: str, volume: ROBlockVolume, mode: MountMode):
        self._sb = sb
        #: Where the session sees it.
        self.path = path
        #: ``"ro"`` or ``"rw"``.
        self.mode: MountMode = mode
        #: The version the session's copy was made from; :meth:`commit` leaves it as it is.
        self.volume: ROBlockVolume = volume

    async def commit(self) -> ROBlockVolume:
        """Commits the session's copy of the volume as it is now, and
        returns it as a new :class:`ROBlockVolume`: a task input or output,
        and what another session mounts. The session runs on; its writes to
        the volume wait while it is frozen for the commit. The session's own
        disk is not committed (that is :meth:`Sandbox.commit`).

        It is the only way to keep what the session wrote to the volume:
        whatever is not committed when the session ends is dropped. A
        read-only volume can't be committed (``SandboxUsageError``).

        What it returns holds a filesystem the session's code wrote: mounting
        it in a task pod, or a gVisor session, has that node's kernel read
        it."""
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
    """The volumes a session mounts, as its node lists them: none from a
    node older than mounts (UNIMPLEMENTED)."""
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
    """The version a commit made, from the node's JSON of it. Read
    tolerantly, as the node has committed and published it already: a
    ``kind`` this SDK doesn't know (a newer node's) is read as its own, and
    fields it doesn't know are dropped. What isn't a volume at all (not a
    JSON object, or one without a name, bucket, block size and index) is a
    SandboxSessionError carrying the node's answer whole, so the version is
    not lost."""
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
    """``SandboxClient``'s ``auth=``: the caller's sign-in, for a session
    reached through the data proxy; nothing for one in the cluster."""
    return {"auth": ready.route.client_kwargs()} if ready.route is not None else {}


class Sandbox:
    """A running sandbox session, from ``async with env.session("build") as sb``.

    It is ready to use when the block starts, and closed when it exits: its
    commands are stopped (SIGTERM, then SIGKILL after a grace period), its disk
    synced, and the session succeeds. :meth:`cancel` aborts it instead.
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
        # Built only by SandboxEnvironment.session(); not meant to be constructed directly.
        #: The session's name: in a task, its action's name, a child of the
        #: task that started it; outside one, the sandbox's name, which
        #: ``env.connect`` takes.
        self.name = ready.name
        #: The URL the session serves the sandbox API on: its in-cluster
        #: address, or, for a caller outside the cluster, the data proxy's
        #: route to it.
        self.endpoint = ready.endpoint
        #: Where the session is served: its ``flyte.extend.SessionAddress`` (url, pod, cluster).
        self.address = ready.address
        #: How long each step of starting it took.
        self.startup = startup
        #: From ``env.connect``: how the sandbox was found (``created``,
        #: ``attached``, ``resumed`` or ``restored``); None for any other session.
        self.connected: Optional[str] = ready.connected or None
        #: From ``env.connect``: which of the sandbox's runs this is, 0 for
        #: the first (a sandbox started again after its run ended is on its next).
        self.generation = ready.generation
        self.fs = FileSystem(self._connected, self._explain)
        self._ready = ready
        self._client: Optional[SandboxClient] = client
        self._hint = hint
        self._closed = False
        #: What leaving an ``env.connect`` block did to it: "closed", "suspended",
        #: "suspend_failed" (left running) or "detached"; None until then.
        self.left: Optional[str] = None
        # The SandboxEnvironment that started it, for fork(); and whether its
        # disk is a scratch one, which can't be committed.
        self._env = env
        self._scratch = scratch
        # The watch for its end after a close (`close`), in the background.
        self._closing: Optional[asyncio.Task] = None
        # Suspended (`suspend`): closed here, its VM paused on the node.
        self._suspended = False
        self._volumes: Dict[str, MountedVolume] = {
            path: MountedVolume(self, path, volume, mode) for path, (volume, mode) in (mounts or {}).items()
        }

    def _mount_modes(self) -> Dict[str, MountMode]:
        """Each mount's mode, by path."""
        return {path: v.mode for path, v in self._volumes.items()}

    @property
    def volumes(self) -> Mapping[str, MountedVolume]:
        """The block volumes the session mounts, by path: each a private copy
        of the version named, which ``sb.volumes[path].commit()`` commits. As
        its node says (``ListMounts``), on every connection: a session this
        process started, one ``env.connect`` found or resumed, one restored
        from a snapshot. Read-only."""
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
        startup = SessionStartup(submit=ready.startup.submit, ready=ready.startup.ready, connect=time.monotonic() - t)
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
        """Starts ``command`` and returns at once, to stream its output.

        Takes the same arguments as :meth:`run`. ``async for line in p.stdout``
        streams it; ``await p.wait()`` returns its :class:`CommandResult` (and
        raises if it failed) once it exits.

        The sandbox keeps it running if the stream breaks, and it is attached
        to again: a snapshot or suspend (which reset the sandbox's
        connections) doesn't stop it. Its ``Process`` ends with the session's
        connection, though: after a suspend and a resume, the command runs on,
        unobserved.

        ``stdin=True`` gives it a stdin to write to. Leaving the block ends
        its input, so it reads end of file::

            async with p.stdin as stdin:
                await stdin.write("print(6 * 7)\\n")

        Without ``stdin``, its stdin is empty.

        ``tty=sandbox.Tty(rows, cols)`` runs it on a terminal, as it would run
        in a terminal window: a shell prompts and does job control, programs
        use colour and redraw the screen. What it prints is one stream, to be
        read as it comes (``async for chunk in p.stdout.chunks()``), and what
        is written to it is what would be typed: ``p.stdin.write(b"ls\\n")``,
        ``p.stdin.write(b"\\x03")`` for Ctrl-C. ``await p.resize(rows, cols)``
        when the window showing it changes size.

        Either way ``await p.signal(signal.SIGTERM)`` signals it.

        ``id`` names it in the sandbox (:attr:`Process.id`; by default a new
        random one), so a client that knows the name finds it again with
        :meth:`process`: a terminal's shell, reattached to after a reconnect.
        If the sandbox still has a command of that name (running, or ended
        within the last ten minutes) it is that command which is returned,
        and ``command`` is not started: use :meth:`process` to tell first.
        """
        return await self._start(
            command, env=env, cwd=cwd, timeout=timeout, attach=True, stdin=stdin, tty=tty, execution_id=id
        )

    def port_url(self, port: int, *, scheme: str = "http") -> str:
        """The URL of what listens on ``port`` in the sandbox (on its
        loopback): requests under it reach ``127.0.0.1:<port>`` there, and a
        WebSocket passes through (``scheme="ws"``).

        So a server started in the sandbox is used as it is, from where the
        session is used::

            await sb.start("chromium --headless=new --remote-debugging-port=9222 ...")
            version = httpx.get(sb.port_url(9222) + "/json/version").json()
            path = urlparse(version["webSocketDebuggerUrl"]).path
            browser = await playwright.chromium.connect_over_cdp(sb.port_url(9222, scheme="ws") + path)

        The URL holds the session's token: whoever has it can call into the
        sandbox. Hand it to a client of yours, not to a page. It is the
        session's in-cluster address, as ``sb.endpoint`` is, and changes when
        a suspended session is restored. A node from before ports were
        forwarded answers 404 under it.
        """
        if not 1 <= port <= 65535:
            raise SandboxUsageError(f"port {port}: a port is between 1 and 65535")
        if scheme not in ("http", "ws"):
            raise SandboxUsageError(f"scheme {scheme!r}: http or ws")
        if self._ready.route is not None:
            # Outside the cluster: the data proxy's route, which takes the
            # caller's Union credentials (not the session's token).
            return self._ready.route.port(port, scheme)
        base = self.endpoint.rstrip("/")
        if scheme == "ws":
            base = "ws" + base[len("http") :] if base.startswith("http") else base
        return f"{base}/port/{port}"

    async def process(self, id: str) -> Process:
        """The :class:`Process` of a command started earlier with
        :meth:`start`, by its :attr:`Process.id`: for a client that did not
        start it, or has lost its ``Process`` (a page reloaded, an app's
        other replica, a session attached to again or resumed).

        Its output comes from the earliest the sandbox still keeps (the last
        4 MiB of each stream), and what is written to it goes on from where
        its stdin is. Raises :class:`ProcessError` if the sandbox has no such
        command: it ended more than ten minutes ago, or the sandbox was
        started again without it.

        One command may be read by several clients at once, each getting all
        of its output. Only one should write to it: writes from two are
        refused or interleaved, never applied twice.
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
            # Known at once (the sandbox's first answer): a node from before
            # commands had these raises ProcessUnsupported here.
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
        """Runs ``command`` to the end and returns its :class:`CommandResult`.

        ``command`` is a shell command line (``"pip install -r req.txt && pytest"``)
        or a list of arguments, which run without a shell interpreting them
        (``["python", "main.py", user_input]``). It starts in ``cwd`` (relative
        paths are under ``/work``), with ``env`` added to its environment, and is
        stopped after ``timeout`` (seconds or a ``timedelta``).

        A nonzero exit raises :class:`SandboxCommandFailed`, with its output;
        ``check=False`` returns the result instead. Running past ``timeout``
        raises :class:`SandboxCommandTimedOut`.

        The command lives as long as the call: cancelling it (a timeout around
        it, a task group failing) kills it, and so does a snapshot or suspend
        taken while it runs, which reset the sandbox's connections. Use
        :meth:`start` for a command that must outlive those.

        ``input`` is what the command reads on its stdin, to its end
        (``sb.run("python3", input="print(6 * 7)")``); without it, its stdin
        is empty.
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
        """Ends the session gracefully, and it succeeds: its commands get
        SIGTERM, and SIGKILL if still running after ``grace`` (seconds or a
        ``timedelta``; the sandbox allows at most 60); its disk is synced; then
        its sandbox is removed. Leaving the ``async with`` block does this;
        calling it again does nothing more.

        It returns once the sandbox has closed (at once when no command runs),
        and watches for the session's end in the background; ``wait=True``
        returns once the session has ended. A session that can't be closed
        (its sandbox doesn't answer, or its end doesn't come) is cancelled
        instead.

        ``commit=True`` keeps its disk: it returns the disk as a
        :class:`SandboxVolume`, committed once its commands have stopped, so
        as they left it, and returns once the session has ended (whatever
        ``wait`` says). Leaving the ``async with`` block then does nothing
        more. It raises :class:`SandboxUsageError` for a session that is
        closed already, or on a ScratchVolume. To keep its memory and
        processes instead, :meth:`suspend` it.
        """
        if commit:
            return await self._close_committed(grace)
        if not self._closed:
            grace_s = seconds(grace, "grace")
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
        await _drop(self._detach())
        await self._end_or_stop("closed with commit=True")
        return volume

    # --- teardown, shared by close, suspend and cancel ----------

    async def detach(self) -> None:
        """Disconnects from the session and leaves it running: every later
        call on this object is refused, and the session goes on until it is
        closed or reaches its ``max_duration``. What leaving an
        ``env.connect(...)`` block does by default. Does nothing once closed."""
        if not self._closed:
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
                f"sandbox session {self.name} is on a ScratchVolume, whose disk stays on the node: it can't "
                f"{what}. Start it with the default (a new SandboxVolume) or a SandboxVolume to {what} it."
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
        """Commits the session's disk as it is now, and returns it as a
        :class:`SandboxVolume`: a task input or output, and what
        ``env.session(name, volume=...)`` starts a session on a copy of, on
        any node. The session runs on; its writes wait while the disk is
        frozen for the commit. :meth:`snapshot` takes its memory and processes
        too. A ScratchVolume session can't be committed
        (``SandboxUsageError``)."""
        self._committable("commit")
        r = await self._session_call("commit", lambda c: c.commit_session())
        return _sandbox_volume(r.volume)

    @overload
    async def snapshot(self, *, wait: Literal[True] = True) -> SandboxSnapshot: ...

    @overload
    async def snapshot(self, *, wait: Literal[False]) -> SnapshotFuture: ...

    async def snapshot(self, *, wait: bool = True) -> Union[SandboxSnapshot, SnapshotFuture]:
        """Takes the session's disk, memory and processes at one instant and
        returns them as a :class:`SandboxSnapshot`, once it is committed:
        ``env.session(name, snapshot=it)`` starts a new session from it, its
        processes running on from that instant. The session runs on.

        Its VM is paused while its memory is written on the node (about half
        a second for a 1 GiB VM, less for later snapshots, which write only
        what changed), then runs on; committing takes about as long again.
        ``wait=False`` returns as soon as the VM runs on, with a
        :class:`SnapshotFuture`: what the snapshot holds is fixed, and
        ``await fut.wait()`` returns it once committed. Until then its disk
        stays frozen, so the guest's writes to it wait (about 1.8 s in all
        for a 1 GiB VM); its CPU, memory and reads don't.

        Writing a snapshot resets the sandbox's connections: a :meth:`run`
        in flight is cut (its command stopped), and the guest's network
        connections close; commands from :meth:`start` run on.

        A ScratchVolume session can't be snapshotted (``SandboxUsageError``)."""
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
    async def fork(self, name: str, *, memory: bool = False, volumes: SessionMounts = None) -> AsyncIterator[Sandbox]:
        """A new session on a copy of this one, now, on this session's
        environment. Both run on, apart.

        It copies the disk and every volume the session mounts
        (:attr:`volumes`), each in its mode, as they all are at one instant:
        the node freezes the disk and the volumes together, takes them, and
        records the volumes' copies in the disk, which the child starts on.
        Those copies are the platform's own, never handed to you: nothing is
        committed as a version of any volume. The child boots fresh (not its
        memory or processes), with every file the parent had.

        ``volumes=`` mounts others instead: the child starts on the disk
        alone (:meth:`commit`, then ``env.session(name, volume=it,
        volumes=...)``), and ``volumes={}`` mounts none.

        ``memory=True`` copies its memory and processes too:
        :meth:`snapshot`, then ``env.session(name, snapshot=it)``, its volumes
        as the snapshot took them. The child runs on from where the parent
        was, its processes and all; it shares whatever they held (secrets,
        random state already drawn, locks taken), and its network connections
        are gone. It is restored with the parent's volumes or not at all, so
        it takes no ``volumes=``.

        ``name`` names the child's session, as ``env.session(name)`` does.
        ``async with sb.fork("try-fix-1") as child: ...``; the child is closed
        when the block exits."""
        if self._env is None:
            raise SandboxUsageError("fork() needs a session from SandboxEnvironment.session()")
        if memory and volumes is not None:
            raise SandboxUsageError(
                "fork(memory=True) restores the child as the parent is, with the volumes it mounts: it takes no "
                "volumes= (fork without memory to mount others)"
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
            async with self._env.session(name, volume=await self.commit(), volumes=volumes) as child:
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
                    f"that): fork it with volumes= to name the child's"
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
    async def suspend(
        self, *, keep: Duration = timedelta(minutes=5), wait: Literal[True] = True
    ) -> SandboxSnapshot: ...

    @overload
    async def suspend(self, *, keep: Duration = timedelta(minutes=5), wait: Literal[False]) -> SnapshotFuture: ...

    async def suspend(
        self, *, keep: Duration = timedelta(minutes=5), wait: bool = True
    ) -> Union[SandboxSnapshot, SnapshotFuture]:
        """Pauses the session where it is and returns its :class:`SandboxSnapshot`:
        its disk, memory and processes, taken at one instant.

        Its VM stays paused on its node for ``keep`` (seconds or a
        ``timedelta``, at most an hour), and no longer than the session's
        ``max_duration``, which keeps running while it is paused. ``keep=0``
        keeps it not at all: the session ends as soon as the snapshot is
        committed, freeing its node, and ``env.session(name, snapshot=s)`` restores
        it on a new session (a node older than this refuses 0). The
        ``env.session(name, snapshot=s)`` of the same ``SandboxEnvironment`` object,
        in this task, resumes it there, in milliseconds, its processes as they
        were. Not resumed by then, the session ends (it succeeds); its
        snapshot outlives it, and ``env.session(name, snapshot=s)`` restores it on a
        new session, here or in another task. Leaving the ``async with`` block
        does nothing more; :meth:`cancel` discards it.

        It returns once the snapshot is committed, which takes most of a
        suspend's time (about 2 s for a 1 GiB VM, its VM paused within the
        first few hundred ms). ``wait=False`` returns as soon as the VM is
        paused, with a :class:`SnapshotFuture`: the session is suspended, and
        ``env.session(name, snapshot=fut)`` resumes it as above without waiting
        for the commit: the node runs its VM on as soon as what the snapshot
        holds is fixed (within a second or two of the pause; a node older
        than that, once committed), the commit going on behind. That is the
        fast way to suspend and resume in place. ``await fut.wait()`` returns
        the snapshot once committed; a commit that fails after the session
        was resumed raises there, and leaves the resumed session running.

        To a resumed session's processes the pause is a stall: their clock
        jumps by its length, so timeouts and leases may have run out. The
        ``Process`` handles of :meth:`start` end here (their commands run on,
        unobserved), and a :meth:`run` in flight is cut.

        A ScratchVolume session can't be suspended (``SandboxUsageError``)."""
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
        await _drop(self._detach())
        if self._env is not None:
            self._env._suspended_session(self._ready, snapshot.generation, self._mount_modes())
        if wait:
            return snapshot
        done: asyncio.Future = asyncio.get_running_loop().create_future()
        done.set_result(snapshot)
        return SnapshotFuture(self.name, 0, snapshot.generation, done)

    async def _suspend_taken(self, keep_s: float) -> Optional[SnapshotFuture]:
        """Suspends the session and returns once its VM is paused, its commit
        going on behind; None from a node that can only answer once it is
        committed (it has no SuspendSessionStream), with nothing done."""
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
        if self._env is not None:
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
        """Aborts the session now: its commands are killed, and the session
        ends as aborted. Leaving the ``async with`` block closes it gracefully
        instead (:meth:`close`); calling it again does nothing. A suspended
        session, not yet resumed, is discarded."""
        if self._suspended:
            # Unless it was resumed meanwhile: then it is another Sandbox's.
            if self._env is not None and self._env._forget_suspended(self.name):
                self._suspended = False
                await self._ready.stop(f"suspended sandbox session cancelled: {reason}")
            return
        if self._closed:
            return
        await _drop(self._detach())
        await self._ready.stop(f"sandbox session cancelled: {reason}")

    def __repr__(self) -> str:
        return f"Sandbox(name={self.name!r}, endpoint={self.endpoint!r})"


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
