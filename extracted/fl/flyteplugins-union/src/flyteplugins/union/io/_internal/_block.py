"""Block mode: a Volume whose content is one ext4 image, attached as a loop device.

Every file operation on a FUSE-served Volume is a kernel<->daemon round trip,
so small-file, single-writer workloads (build caches, package caches, source
trees) run ~2x slower than local disk there. Inside an ext4 image the kernel
handles that metadata itself and the JuiceFS client only sees block I/O on one
file. Measured on dogfood (2026-09-26): BuildKit cold build 67 s vs 59 s local
vs 125 s file-mode; ``go build`` 322 s vs 304 s local vs 677 s file-mode.

Two attach paths, chosen per mount:

* **Broker** (the pod has a uvol channel volume): the node's mount broker
  formats, loop-attaches and mounts the image for the unprivileged pod. It is
  refused unless the pod matches a rule on the broker's ``blockAllow`` list (namespace, service account, or both)
  list, because attaching makes the node kernel parse filesystem bytes the
  tenant controls.
* **Local** (no broker, privileged pod — e.g. a BuildKit builder): the same
  steps with ``losetup``/``mount``/``fsfreeze``/``fstrim``/``resize2fs`` in the
  pod.

Where the filesystem appears: a local attach mounts ext4 at the caller's
mount path itself. A broker attach cannot. The broker mounts only at a
single-segment subpath of the pod's channel volume (anything deeper would walk
a path the pod serves), and an unprivileged pod cannot bind-mount, so the
caller's path becomes a symlink to ``<channel>/blk-<hash of the path>``. The
hash makes that real path the same wherever the volume, or a fork of it, is
mounted at the same path, so absolute paths recorded through either one (a
virtualenv's shebangs, ``pyvenv.cfg``) stay valid in forks.

Durability: as for every writeback Volume, commit (not fsync) is the
durability point. ``commit()`` trims, then snapshots the live image: crash-
consistent by default (ext4 replays its journal when a fork mounts it), or
clean with ``commit(freeze=True)``, which freezes the mount until the snapshot
is pinned.
"""

from __future__ import annotations

import errno
import hashlib
import logging
import os
import re
import shutil
import subprocess
import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Optional

from flyteplugins.union.errors import VolumeMountError
from flyteplugins.union.io._internal import _broker

_logger = logging.getLogger(__name__)

IMAGE_NAME = "volume.img"
_SIZE_RE = re.compile(r"^\s*(\d+)\s*([KMGT]i?B?|)\s*$", re.IGNORECASE)
_UNITS = {"": 1, "K": 1 << 10, "M": 1 << 20, "G": 1 << 30, "T": 1 << 40}
# root_owner (no value): the filesystem's root directory belongs to whoever
# runs mkfs. Without it mke2fs makes it 0:0 even when an unprivileged pod
# formats its own image, and that pod -- rootless BuildKit as uid 1000, say --
# then cannot write to the volume it just created. A root pod gets 0:0 as before.
_MKFS_ARGS = ["-q", "-F", "-E", "nodiscard,lazy_itable_init=1,lazy_journal_init=1,root_owner"]


def parse_size(size: str) -> int:
    """``"64G"`` / ``"512Mi"`` / ``"1TB"`` / ``"4096"`` -> bytes (binary units)."""
    m = _SIZE_RE.match(str(size))
    if not m:
        raise ValueError(f"invalid block_size {size!r}; use e.g. '64G'")
    n = int(m.group(1)) * _UNITS[m.group(2)[:1].upper()]
    if n < (64 << 20):
        raise ValueError(f"block_size {size!r} is too small; ext4 needs at least 64M")
    return n


@dataclass
class BlockAttachment:
    """A live ext4 mount of a Volume's image."""

    image: str  # the image file on the JuiceFS mount
    path: str  # where ext4 is mounted
    # The caller's mount path, when it is a symlink to ``path`` (a broker
    # attach). A local attach mounts ext4 at the caller's path itself, so
    # ``path`` is that path and this stays None.
    link: Optional[str] = None
    channel: Optional[str] = None  # broker channel volume, or None for a local attach
    subpath: Optional[str] = None  # broker mount subpath
    dev: Optional[str] = None  # local loop device
    # Trims of one attachment never overlap; ``sealing`` tells a pending early
    # trim (start_early_trim) that the image is about to be detached.
    trim_lock: threading.Lock = field(default_factory=threading.Lock, repr=False, compare=False)
    sealing: threading.Event = field(default_factory=threading.Event, repr=False, compare=False)
    # time.monotonic() when the last trim of this attachment finished (any kind).
    last_trim: Optional[float] = field(default=None, repr=False, compare=False)


def _run(*cmd: str, timeout: float = 300.0) -> str:
    try:
        r = subprocess.run(list(cmd), capture_output=True, text=True, timeout=timeout, check=False)
    except FileNotFoundError as e:
        raise VolumeMountError(f"block mode needs {cmd[0]!r} in the image for a local (non-broker) attach") from e
    if r.returncode != 0:
        raise VolumeMountError(f"{' '.join(cmd)} failed ({r.returncode}): {(r.stderr or r.stdout).strip()[:500]}")
    return r.stdout.strip()


def _ensure_image(image: str, size: int) -> bool:
    """Create the sparse image if it is new; True when it needs formatting."""
    fd = os.open(image, os.O_RDWR | os.O_CREAT, 0o600)
    try:
        if os.fstat(fd).st_size != 0:
            return False
        # A sparse file: no data is written, so nothing is uploaded until ext4
        # writes (JuiceFS reconciles holes without materialising them).
        os.ftruncate(fd, size)
        return True
    finally:
        os.close(fd)


def _mkfs_binary() -> Optional[str]:
    return shutil.which("mkfs.ext4") or next(
        (p for p in ("/sbin/mkfs.ext4", "/usr/sbin/mkfs.ext4") if os.access(p, os.X_OK)), None
    )


def _format(image: str, channel: Optional[str], broker_image: str) -> None:
    """Format a fresh image. Formatting a regular file needs no privilege, so
    it runs in the pod when mkfs.ext4 exists (Debian/Ubuntu images ship it);
    otherwise the broker is asked, which works only if its image has one."""
    mkfs = _mkfs_binary()
    if mkfs:
        _run(mkfs, *_MKFS_ARGS, image)
    elif channel:
        _broker.block_format(channel, broker_image)
    else:
        raise VolumeMountError("block mode needs mkfs.ext4 (e2fsprogs) in the task image to create the volume image")


def _in_channel(channel: Optional[str], fuse_path: str) -> bool:
    if not channel:
        return False
    rel = os.path.relpath(os.path.realpath(fuse_path), os.path.realpath(channel))
    return not rel.startswith("..")


def normalize_target(target: str) -> str:
    """The caller's mount path in the one spelling that names it: absolute and
    lexically normalized (symlinks are not resolved). ``os.path.abspath``
    keeps exactly two leading slashes, which POSIX leaves to the
    implementation, while the Rust client folds them into one; this folds them
    too, so both derive the same subpath from the same path."""
    p = os.path.abspath(target)
    return "/" + p.lstrip("/") if p.startswith("//") else p


def broker_subpath(target: Optional[str]) -> str:
    """The channel subpath the broker mounts ext4 at, for a caller's mount path.

    The broker mounts only at a single-segment subpath of the pod's channel
    volume, so the filesystem's real path is ``<channel>/<subpath>`` and the
    caller's path is a symlink to it. Anything that resolves that symlink
    records the real path: ``os.getcwd()`` after a ``cd`` into the mount, so a
    virtualenv created from there, and every ``realpath``. Deriving the subpath
    from the caller's path keeps that real path the same in every pod that
    mounts the volume, or a fork of it, at the same path. Without a caller's
    path the subpath is random, as before."""
    if not target:
        return f"blk-{uuid.uuid4().hex[:8]}"
    digest = hashlib.sha256(normalize_target(target).encode()).hexdigest()
    return f"blk-{digest[:12]}"


def without_following(path: str) -> str:
    """``path`` with its parent resolved but not its last component, the way
    /proc/self/mountinfo names a mountpoint there. Resolving the last
    component too would stat whatever is mounted at it, which hangs when that
    is a filesystem whose client is gone."""
    path = normalize_target(path)
    return os.path.join(os.path.realpath(os.path.dirname(path)), os.path.basename(path))


def target_in_use(target: str) -> bool:
    """Whether something is mounted at ``target`` in this mount namespace: a
    local attach's ext4 at the path itself, or, behind the broker, the mount a
    symlink at the path points to. Reads mountinfo and the link only, never
    stats the mount, so a stale mount whose client is gone answers instead of
    hanging."""
    path = without_following(target)
    if _broker._mounted_here(path):
        return True
    try:
        link = os.readlink(path)
    except OSError as e:
        # Missing, or not a symlink: there is no link to follow. Anything
        # else means we could not tell, which is not "not in use".
        if e.errno in (errno.ENOENT, errno.EINVAL):
            return False
        raise
    return _broker._mounted_here(without_following(os.path.join(os.path.dirname(path), link)))


# Local attachments this process made and has not detached yet, keyed by
# mountpoint. Volume.mount never lets two live mounts in one process share a
# path, so one found here when the same path is attached again belongs to an
# earlier mount that died without detaching (a task retry in a reused
# process), and is safe to clean up.
_local_attached: dict[str, BlockAttachment] = {}
_local_attached_lock = threading.Lock()


def _clear_dead_local_attachment(path: str) -> None:
    """Make way for a local attach at ``path``: detach the attachment an
    earlier mount in this process left there, or refuse a mountpoint that is
    not ours, or a directory with files in it (mounting would hide them)."""
    where = without_following(path)
    with _local_attached_lock:
        dead = _local_attached.pop(where, None)
    if _broker._mounted_here(where):
        if dead is None:
            raise VolumeMountError(f"cannot attach the block image at {path}: it is already a mountpoint")
        _logger.warning("[block] detaching %s, left at %s by an earlier mount in this process", dead.dev, path)
        # Lazily: the FUSE mount under its image is gone, so a plain unmount
        # could wait on writes that can no longer land.
        _run("umount", "-l", path)
        if dead.dev:
            subprocess.run(["losetup", "-d", dead.dev], capture_output=True, check=False)
        return
    try:
        with os.scandir(path) as entries:
            occupied = next(entries, None) is not None
    except FileNotFoundError:
        return
    except NotADirectoryError:
        # A file, or a path beneath one: refused here, before the image and a
        # loop device are allocated for a mount that cannot happen.
        raise VolumeMountError(f"cannot attach the block image at {path}: it is not a directory") from None
    if occupied:
        raise VolumeMountError(
            f"cannot attach the block image at {path}: the directory is not empty, and mounting over it "
            "would hide its files. Pass an empty or new mount_path."
        )


def attach(fuse_path: str, block_size: str, target: Optional[str] = None) -> BlockAttachment:
    """Create/format the image on first use and mount it; returns the attachment.

    ``target`` is where the caller wants the filesystem. A local attach mounts
    ext4 there. A broker attach mounts it at a channel subpath derived from
    ``target`` (see :func:`broker_subpath`) and makes ``target`` a symlink to it.

    :meth:`Volume.mount` has made sure no live mount in this process holds
    ``target`` before it calls this, which is what makes replacing a stale
    symlink at ``target``, or detaching a dead local attachment there, safe.
    """
    size = parse_size(block_size)
    image = os.path.join(fuse_path, IMAGE_NAME)
    channel = _broker.channel_dir()
    broker = _in_channel(channel, fuse_path)
    if target and not broker:
        # Before the image exists: one allocated and then refused here would
        # stay unformatted, and a retry would take it for a formatted one.
        _clear_dead_local_attachment(target)
    fresh = _ensure_image(image, size)
    if broker:
        assert channel is not None
        # The broker needs the image path as seen inside the channel volume.
        real_image = os.path.join(os.path.realpath(fuse_path), IMAGE_NAME)
        if fresh:
            _format(image, channel, real_image)
        subpath = broker_subpath(target)
        if target and _broker._mounted_here(os.path.join(channel, subpath)):
            # Left by an earlier container of this pod, or a mount that was
            # never detached. Attaching there could adopt a filesystem whose
            # FUSE client is gone, so take a fresh subpath instead.
            _logger.warning(
                "[block] %s is already mounted; attaching at a random path instead, so absolute paths "
                "recorded under %s will not match in forks of this volume",
                os.path.join(channel, subpath),
                target,
            )
            subpath = broker_subpath(None)
        path = _broker.block_attach(channel, real_image, subpath)
        att = BlockAttachment(image=real_image, path=path, channel=channel, subpath=subpath)
        if target:
            try:
                _broker.symlink_requested_path(target, path)
            except BaseException:
                detach(att)
                raise
            # Without a trailing slash, which would make readlink() at detach
            # follow the link instead of reading it.
            att.link = normalize_target(target)
        _logger.info("[block] %s attached by the broker at %s (exposed at %s)", image, path, target or path)
        return att
    # Local attach: a privileged pod without the broker.
    if target:
        path = target
    else:
        path = os.path.join(os.path.dirname(os.path.realpath(fuse_path)), f".blk-{uuid.uuid4().hex[:8]}")
    if fresh:
        _format(image, None, image)
    dev = _run("losetup", "-f", "--show", image)
    try:
        os.makedirs(path, exist_ok=True)
        _run("mount", "-o", "noatime,nodev,nosuid", dev, path)
    except (OSError, VolumeMountError):
        _run("losetup", "-d", dev)
        raise
    _logger.info("[block] %s attached locally (%s) at %s", image, dev, path)
    att = BlockAttachment(image=image, path=path, dev=dev)
    with _local_attached_lock:
        _local_attached[without_following(path)] = att
    return att


@dataclass
class FreezeInfo:
    """What a freeze or thaw reported. ``auto_thawed`` is set on a thaw when the
    broker had already released this freeze on its own (it outlived
    ``blockFreezeMax``): a snapshot taken in between was not under the freeze."""

    auto_thawed: bool = False


def freeze(att: BlockAttachment, frozen: bool) -> FreezeInfo:
    if att.channel:
        r = _broker.block_freeze(att.channel, att.subpath or "", frozen)
        return FreezeInfo(auto_thawed=r.get("autothawed") == "1")
    if frozen:
        os.sync()
    _run("fsfreeze", "-f" if frozen else "-u", att.path)
    return FreezeInfo()


def trim_enabled() -> bool:
    """``UNION_VOLUME_TRIM=0`` (or false/off) turns trimming off (default on)."""
    return os.environ.get("UNION_VOLUME_TRIM", "").strip().lower() not in ("0", "false", "off")


def trim(att: BlockAttachment, what: str = "commit") -> None:
    """Release blocks ext4 freed, so deleted data stops occupying the Volume. Best-effort.

    Trims of one attachment serialize: a second one waits for the first, then
    finds little left to do."""
    if not trim_enabled():
        return
    with att.trim_lock:
        t = time.monotonic()
        try:
            if att.channel:
                _broker.block_trim(att.channel, att.subpath or "")
            else:
                _run("fstrim", att.path)
            _logger.info("[block] %s trim %.2fs", what, time.monotonic() - t)
        except VolumeMountError as e:
            _logger.warning("[block] trim of %s failed (space from deleted files is not reclaimed): %s", att.path, e)
        att.last_trim = time.monotonic()


def commit_trim_interval() -> float:
    """The least seconds between two keep-alive (commit) trims of one image
    (``UNION_VOLUME_COMMIT_TRIM_INTERVAL_S``, default 21600 = 6 h; ``0`` trims
    at every commit, as before).

    A trim is a burst of hole punches the JuiceFS client turns into metadata
    rewrites, and Badger compacts that burst with memory the client cannot give
    back until it is done: on agent homes the hourly commit trim took the client
    from ~1.4 GB to 4-11.7 GB, and one OOM-killed the pod (2026-10-16). What a
    trim buys is object-storage space for freed blocks, which can wait hours;
    the early and seal trims still run. Same knob as the Rust crate."""
    try:
        v = float(os.environ.get("UNION_VOLUME_COMMIT_TRIM_INTERVAL_S", "").strip())
    except ValueError:
        return 21600.0
    return v if v >= 0 and v == v and v != float("inf") else 21600.0


def commit_trim_due(att: BlockAttachment, now: Optional[float] = None) -> bool:
    """Whether a commit should trim: no trim of this image finished within the
    interval (an image never trimmed yet trims)."""
    if att.last_trim is None:
        return True
    return (time.monotonic() if now is None else now) - att.last_trim >= commit_trim_interval()


def early_trim_delay() -> Optional[float]:
    """Seconds after the attach to run the early trim (``UNION_VOLUME_EARLY_TRIM_S``,
    default 300); ``off`` disables it."""
    v = os.environ.get("UNION_VOLUME_EARLY_TRIM_S", "").strip().lower()
    if v in ("off", "false", "none"):
        return None
    try:
        return float(v) if v else 300.0
    except ValueError:
        return 300.0


def start_early_trim(att: BlockAttachment) -> Optional[threading.Thread]:
    """Trim once, a delay after the attach, on a background thread.

    The first trim after a mount walks every block group of the image (ext4
    only remembers what it trimmed for the life of a mount): ~20 s on a
    100 GiB home. Paying that while the volume is in use makes every later
    trim (each commit's, the seal's) incremental. A seal that starts first
    cancels it (``sealing``), and one already running finishes before the
    seal's own trim and detach (``trim_lock``), so a detach never races it.
    Same behavior as the Rust crate (union-volume ``spawn_early_trim``)."""
    delay = early_trim_delay()
    if delay is None or not trim_enabled():
        return None

    def run() -> None:
        if att.sealing.wait(delay):
            return
        trim(att, "early")

    th = threading.Thread(target=run, name="union-volume-early-trim", daemon=True)
    th.start()
    return th


def grow(att: BlockAttachment, block_size: str) -> None:
    """Grow the image and the filesystem online. Shrinking is not supported."""
    size = parse_size(block_size)
    if size <= os.path.getsize(att.image):
        raise ValueError(f"block_size {block_size!r} does not grow the image ({os.path.getsize(att.image)} bytes)")
    os.truncate(att.image, size)
    if att.channel:
        _broker.block_grow(att.channel, att.subpath or "")
    else:
        _run("losetup", "-c", att.dev or "")
        _run("resize2fs", att.dev or "")


def inode_count(att: BlockAttachment) -> Optional[int]:
    """Inodes in use on the attached ext4 filesystem (what ``df -i`` shows), or
    ``None`` when they can't be read.

    The JuiceFS layer under a block volume holds a single file, the image, so
    its own count says nothing about the files inside. One ``statvfs`` on the
    ext4 mount is cheap and already counts files still in the page cache. The
    figure includes the inodes ext4 reserves for itself, so an empty
    filesystem reports 11.
    """
    statvfs = getattr(os, "statvfs", None)
    if statvfs is None:
        return None
    try:
        st = statvfs(att.path)
    except OSError as e:
        _logger.warning("[block] statvfs(%s) failed, so the file count is omitted: %s", att.path, e)
        return None
    return int(st.f_files - st.f_ffree)


def detach(att: BlockAttachment) -> None:
    """Thaw and unmount before the FUSE mount under it goes away.

    A broker attach also removes the symlink it made at the caller's path,
    when that still points at this attachment, so the path does not go on
    naming a channel subpath nothing is mounted at."""
    if att.channel:
        _broker.block_detach(att.channel, att.subpath or "")
        if att.link:
            try:
                if os.readlink(att.link) == att.path:
                    os.unlink(att.link)
            except OSError:
                pass  # gone already, or replaced by something that is not ours
        return
    subprocess.run(["fsfreeze", "-u", att.path], capture_output=True, check=False)  # not frozen is fine
    _run("umount", att.path)
    with _local_attached_lock:
        where = without_following(att.path)
        if _local_attached.get(where) is att:
            del _local_attached[where]
    if att.dev:
        subprocess.run(["losetup", "-d", att.dev], capture_output=True, check=False)  # autoclear may have done it
