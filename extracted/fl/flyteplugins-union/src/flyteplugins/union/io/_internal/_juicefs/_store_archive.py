"""Tar-shaped artifacts for directory-shaped metadata stores.

A *store archive* is an uncompressed tar of a metadata store **directory**,
laid out flat so that untarring it yields a directory the engine opens
directly.

It exists because the alternative artifact for a directory-shaped engine is a
logical dump — BadgerDB's backup stream — and replaying one costs as much as
the original writes did. Measured on a store of 1M files: 5.5 s to restore the
268 MB stream, against 0.68 s to untar the 88 MB archive it becomes. The
restore sits on the mount's critical path, where nothing else can start.

The format is deliberately boring: ``tar tvf`` works on it, and the files
inside are the engine's own, so a restored directory can be opened with the
engine's own tooling. The juicefs fork writes and reads the same format (see
``pkg/meta/store_archive.go``); this module is the copy that runs when no
juicefs process needs to be involved at all.
"""

from __future__ import annotations

import errno
import logging
import os
import tarfile
import time
from contextlib import contextmanager
from pathlib import Path

try:
    import fcntl
except ImportError:  # pragma: no cover - Windows
    # The Volume runtime is POSIX-only (JuiceFS FUSE), but this module is
    # imported wherever the package is, so it has to load on Windows. The one
    # function that needs flock says so when it is called.
    fcntl = None  # type: ignore[assignment]

_logger = logging.getLogger(__name__)

# tar's POSIX magic lives at offset 257. Sniffing it is the only way to tell
# an archive from an engine's own dump format, neither of which carries a
# header we control — and published artifacts predate the archive format, so
# a reader cannot assume which one it holds.
_TAR_MAGIC_OFFSET = 257
_TAR_MAGIC = b"ustar"

# Badger's flock guard. Its presence means nothing; holding it is what
# matters.
_LOCK_FILENAME = "LOCK"


class StoreDirectoryBusy(RuntimeError):
    """Raised when a store directory is still open by a juicefs client."""


def is_store_archive(path: str) -> bool:
    """True when ``path`` holds a store archive rather than an engine dump.

    A short or unreadable file is simply "not an archive" — the caller's
    legacy path will produce the better error message.
    """
    try:
        with open(path, "rb") as f:
            f.seek(_TAR_MAGIC_OFFSET)
            return f.read(len(_TAR_MAGIC)) == _TAR_MAGIC
    except OSError:
        return False


@contextmanager
def store_dir_lock(store_dir: str, timeout: float = 0.0):
    """Hold the store's own directory lock for the duration of the block.

    Archiving a directory a client is writing to yields a torn archive with
    no error anywhere — unlike the juicefs CLI, tar will happily read files
    mid-compaction. Badger guards its directory with an exclusive ``flock``
    on ``LOCK``, so taking that lock both answers "is anyone in there?" and
    keeps the answer true: a client that tries to open the store while this
    block runs fails immediately with "Cannot acquire directory lock", which
    is the same protection the out-of-process ``juicefs checkpoint`` gave.

    ``timeout`` allows for the client that just exited not having been
    reaped yet: unmounting a volume kills the juicefs process, but the flock
    is released when the kernel closes its files, which lands a moment later.
    Waiting that out beats failing a commit on a race with a teardown that
    has already succeeded.

    Raises :class:`StoreDirectoryBusy` if the lock is still held when
    ``timeout`` expires.
    """
    if fcntl is None:  # pragma: no cover - Windows
        raise RuntimeError("store archives require flock; the Volume runtime is POSIX-only")
    if not os.path.isdir(store_dir):
        raise FileNotFoundError(f"store directory {store_dir} does not exist")
    lock_path = os.path.join(store_dir, _LOCK_FILENAME)
    # O_CREAT: a directory that has never been opened has no LOCK file yet,
    # and an empty one is exactly what the engine leaves behind anyway.
    fd = os.open(lock_path, os.O_RDWR | os.O_CREAT, 0o644)
    try:
        deadline = time.monotonic() + max(timeout, 0.0)
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError as e:
                if e.errno not in (errno.EWOULDBLOCK, errno.EACCES, errno.EAGAIN):
                    raise
                if time.monotonic() >= deadline:
                    raise StoreDirectoryBusy(
                        f"the store directory {store_dir} is still open by a juicefs client; "
                        "archiving it now would capture a torn copy"
                    ) from e
                time.sleep(0.1)
        try:
            yield
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)


def _data_end(fd: int, size: int) -> int:
    """Offset past the last real byte of ``fd``, ignoring a trailing hole.

    Badger preallocates: a live store's active value log is a 2 GB file with
    16 KB of data in it, and its memtable WAL is a 128 MB file with a few
    hundred bytes. Archiving those at their apparent size would put two
    gigabytes of zeros into every artifact.

    Trimming a *trailing* hole is exactly what Badger itself does when it
    closes a store, and what it does again when it reopens one: the value log
    and the memtable WAL are both replayed until the first invalid entry and
    then truncated, so a file that ends early is the ordinary
    crash-recovery case, not a corrupt one. A hole in the *middle* is not
    something this code understands, so the file is archived whole.
    """
    seek_hole = getattr(os, "SEEK_HOLE", None)
    seek_data = getattr(os, "SEEK_DATA", None)
    if seek_hole is None or seek_data is None:  # pragma: no cover - non-Linux
        return size
    try:
        try:
            first_hole = os.lseek(fd, 0, seek_hole)
        except OSError:
            # No SEEK_HOLE on this filesystem: every byte is data as far as
            # we know.
            return size
        if first_hole >= size:
            return size
        try:
            os.lseek(fd, first_hole, seek_data)
        except OSError as e:
            if e.errno == errno.ENXIO:
                return first_hole  # trailing hole: the file really ends here
        return size
    finally:
        # Every path above moved the file offset, and the caller reads from
        # wherever it is left.
        os.lseek(fd, 0, os.SEEK_SET)


def tar_store_dir(store_dir: str, dst: str) -> None:
    """Archive every regular file directly under ``store_dir`` into ``dst``.

    Store directories are flat (SSTs, value logs, MANIFEST, KEYREGISTRY), so
    this does not recurse: a subdirectory would mean the engine changed its
    layout, and silently dropping it would produce an archive that restores
    to a subtly different store.

    The caller is responsible for the directory being quiescent — see
    :func:`store_dir_lock`.
    """
    if not os.path.isdir(store_dir):
        raise FileNotFoundError(f"store directory {store_dir} does not exist")
    names = []
    for entry in os.scandir(store_dir):
        # LOCK is recreated whenever the engine opens the directory; carrying
        # it forward is at best noise.
        if entry.name == _LOCK_FILENAME:
            continue
        if not entry.is_file(follow_symlinks=False):
            raise ValueError(
                f"store directory {store_dir} contains a non-regular entry {entry.name!r}; "
                "refusing to archive a layout this code does not understand"
            )
        names.append(entry.name)
    # Deterministic order, so two archives of an unchanged directory are
    # byte-identical and "did this checkpoint change anything?" is a checksum
    # away.
    names.sort()

    total = 0
    trimmed = 0
    with tarfile.open(dst, "w", format=tarfile.PAX_FORMAT) as tf:
        for name in names:
            src = os.path.join(store_dir, name)
            with open(src, "rb") as f:
                st = os.fstat(f.fileno())
                end = _data_end(f.fileno(), st.st_size)
                trimmed += st.st_size - end
                info = tarfile.TarInfo(name)
                info.size = end
                info.mode = st.st_mode & 0o777
                info.mtime = int(st.st_mtime)
                info.type = tarfile.REGTYPE
                tf.addfile(info, f)
                total += end
    _logger.debug(
        "[store-archive] archived %d file(s), %d bytes from %s (%d preallocated bytes trimmed)",
        len(names),
        total,
        store_dir,
        trimmed,
    )


def untar_store_dir(src: str, store_dir: str) -> None:
    """Unpack a store archive into ``store_dir``, which must be empty or absent.

    The archive is ours but arrives over the network as a published artifact,
    so it is treated as untrusted input: flat regular files only, no
    traversal, no links.
    """
    dest = Path(store_dir)
    if dest.exists() and any(dest.iterdir()):
        raise ValueError(f"destination store directory {store_dir} is not empty; restore requires a fresh directory")
    dest.mkdir(parents=True, exist_ok=True)
    with tarfile.open(src, "r:") as tf:
        for info in tf:
            if not info.isreg():
                raise ValueError(f"store archive {src} holds a non-regular entry {info.name!r}")
            name = info.name
            if name != os.path.basename(name) or name in (".", "..") or os.sep in name:
                raise ValueError(
                    f"store archive {src} holds an unexpected path {info.name!r}; entries must be plain filenames"
                )
            reader = tf.extractfile(info)
            if reader is None:
                raise ValueError(f"store archive {src} entry {info.name!r} has no content")
            out = dest / name
            # O_EXCL: two entries with the same name would mean a malformed
            # archive, not something to silently resolve last-write-wins.
            fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, info.mode & 0o777 or 0o644)
            with os.fdopen(fd, "wb") as f:
                while True:
                    chunk = reader.read(1 << 20)
                    if not chunk:
                        break
                    f.write(chunk)
                f.flush()
                # The engine opens this directory immediately afterwards, and
                # a mount that outlives the pod losing power must not find a
                # half-written SST.
                os.fsync(f.fileno())
