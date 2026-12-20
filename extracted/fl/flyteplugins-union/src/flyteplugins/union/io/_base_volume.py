"""
Persistent ``Volume`` type and pod-template helper.

A ``Volume`` is a Flyte SDK type that materializes as a mountable filesystem
inside a task pod. Its identity is carried by a single metadata "index"
file (or a tarball, for embedded KV stores) plus a pointer to the
object-store bucket holding the immutable data chunks. Because the index
is just a file, ``Volume`` rides through the normal Flyte literal system
as a Pydantic model containing a ``flyte.io.File``, which means lineage,
caching, fork, and clone are first-class.

Typical usage — a plain image that pip-installs ``flyteplugins-union`` is all
you need (the Badger metadata store is embedded, with no extra packages)::

    import flyte
    from flyteplugins.union.io import ROVolume, RWVolume, Volume

    env = flyte.TaskEnvironment(
        name="vol-demo",
        # FUSE bits (CAP_SYS_ADMIN, /dev/fuse hostPath) come from
        # ``enable_fuse_mount`` on flyte.TaskEnvironment — no PodTemplate
        # plumbing required.
        enable_fuse_mount=True,
        image=flyte.Image.from_debian_base().with_pip_packages("flyteplugins-union", "numpy"),
    )

    @env.task
    async def create() -> RWVolume:
        # Declare a brand-new volume (returns an RWVolume). The bucket
        # defaults to ``{raw_data_root}/{project}/{domain}/volumes`` when
        # omitted.
        vol = Volume.new(name="myvol")
        await vol.mount()
        Path("/workspace/hello.txt").write_text("hi")
        return vol  # transformer drains + unmounts + publishes an ROVolume

    @env.task
    async def update(vol: ROVolume) -> RWVolume:
        rw = await vol.fork(name="myvol-v2")  # ROVolume.fork -> RWVolume
        await rw.mount()
        Path("/workspace/hello.txt").write_text("hi")
        return rw

The current implementation runs the filesystem client in-process inside the
primary container, so no sidecar or mount-propagation configuration is needed.
``mount()`` spawns the client as a subprocess and tracks its PID.
Committing drains the writeback queue (so the published index references
durable chunks) and snapshots the metadata index: :meth:`RWVolume.commit`
keeps the mount live for a checkpoint, while :meth:`RWVolume.finalize` (driven
automatically at task return) also unmounts.
"""

from __future__ import annotations

import asyncio
import contextlib
import dataclasses
import errno
import functools
import hashlib
import json
import os
import re
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import uuid
import warnings
from pathlib import Path
from typing import (
    TYPE_CHECKING,
    Any,
    Awaitable,
    Callable,
    ClassVar,
    Dict,
    List,
    Literal,
    Optional,
    Set,
    Type,
    TypeVar,
    Union,
    cast,
)

import flyte
from flyte import Image, PodTemplate
from flyte import storage as _flyte_storage
from flyte._logging import logger as _logger
from flyte._utils.asyncify import run_sync_in_thread
from flyte.errors import (
    InitializationError,
    NonRecoverableError,
    NotInTaskContextError,
)
from flyte.io import File
from pydantic import BaseModel, ConfigDict, PrivateAttr

from flyteplugins.union._cloud_env import METADATA_HOST
from flyteplugins.union.errors import (
    VolumeCloneUnsupported,
    VolumeCommitError,
    VolumeError,
    VolumeMigrateNoop,
    VolumeMountError,
    VolumeMountTimeout,
    VolumeNoIndex,
    VolumeNotForkable,
    VolumeNotMounted,
    VolumeStoreTypeNotSet,
    VolumeUnmountError,
    VolumeUnmountUnsupportedError,
)
from flyteplugins.union.io._internal import _block, _broker, _domains, _remote_copy
from flyteplugins.union.io._internal._juicefs import JuiceFSVolumeBackend, _chain, _chunks
from flyteplugins.union.io._internal._juicefs._backend import NoDeltaBaseError
from flyteplugins.union.io._internal._juicefs._common import _await_proc_exit
from flyteplugins.union.io._internal._juicefs._metadata import (
    BADGER,
    METADATA_STORE_TYPES,
    _MetadataStoreHandle,
    get_metadata_store,
)
from flyteplugins.union.io._internal.backend import (
    _MountConfig,
    _VolumeBackend,
    apply_client_memory_limit,
    compat_region_default,
    export_access_key_env,
)

if TYPE_CHECKING:
    # ``RWVolume`` / ``ROVolume`` live in modules that import *this* one — import
    # them only for type-checkers to annotate ``Volume.new()`` / ``from_locator``;
    # the runtime uses are lazy local imports to avoid the cycle.
    from flyte.artifacts import Metadata as ArtifactMetadata

    from flyteplugins.union.io._ro_volume import ROVolume
    from flyteplugins.union.io._rw_volume import RWVolume

# Default paths live under the task user's HOME so they are writable on both
# root and non-root pods. /var/lib, /var/cache, and /workspace are owned by root
# and are not writable by the unprivileged "flyte" user that the default task
# image runs as, which made the simplest `Volume.new(); await vol.mount()` fail
# with PermissionError on non-root runtimes (e.g. serverless). HOME is owned by
# the task user in the default image.
_VOLUME_HOME = os.path.expanduser("~")
# Default mount/state locations are keyed by the volume NAME so two volumes
# mounted in the same task don't collide on a shared path. Sharing a meta_dir is
# especially dangerous — the second mount would materialize its index over the
# first's, corrupting both — so the per-volume default is a correctness guard,
# not just convenience. mount() returns the resolved path, so callers never have
# to spell it out. See ``Volume._default_*`` below.
_DEFAULT_MOUNT_ROOT = os.path.join(_VOLUME_HOME, "flyte-volume")
_DEFAULT_STATE_ROOT = os.path.join(_VOLUME_HOME, ".flyte-volume")

# JuiceFS ``--storage`` backend identifier. A closed set we produce/support:
# ``s3`` (incl. S3-compatible: MinIO, localstack), ``gs`` (Google Cloud
# Storage), ``wasb`` (Azure Blob). Inferred from the bucket scheme by
# :func:`_infer_storage`.
StorageBackend = Literal["s3", "gs", "wasb"]


# Opt-in in-task performance report (a Flyte report tab with throughput
# charts). Off by default: it samples the mount every couple of seconds and
# publishes a tab, neither of which should happen unless asked for.
_VOLUME_REPORT_ENV_VAR = "UNION_VOLUME_REPORT"


def _report_enabled(explicit: Optional[bool]) -> bool:
    """Reporting is on when the caller asks, else when the env var says so."""
    if explicit is not None:
        return explicit
    return (os.environ.get(_VOLUME_REPORT_ENV_VAR) or "").strip().lower() in ("1", "true", "yes", "on")


# Where FUSE passthrough stages its backing files. Must be a real, non-stacked
# local filesystem: overlayfs registers fine and silently negates passthrough.
_PASSTHROUGH_DIR_ENV = "UNION_JUICEFS_PASSTHROUGH_DIR"
_PASSTHROUGH_ENV = "UNION_JUICEFS_PASSTHROUGH"


# The EC2 instance metadata service. A request to it from a laptop is never
# intentional: it means some client fell back to the IMDS credential provider
# because it found nothing in the environment.
_IMDS_HOST = METADATA_HOST


def _no_credentials_hint(err: object) -> str:
    """Explain an IMDS-shaped failure, which is really "no credentials here".

    The slice-domain claim goes through obstore, i.e. Rust object_store, whose
    AWS credential chain reads the environment and then the instance metadata
    service — it does not read $AWS_PROFILE, ~/.aws/credentials or SSO. So on a
    laptop the claim times out against 169.254.169.254 and reports "Host is
    down" inside forty lines of Rust backtrace, with no mention of credentials,
    while the juicefs client beside it works fine because the AWS *Go* SDK does
    read the profile.
    """
    text = str(err)
    if _IMDS_HOST not in text and "metadata" not in text.lower():
        return ""

    return (
        "\n\nhint: that is the EC2 instance metadata service, which only exists on EC2 — so the "
        "object-store client found no credentials in the environment and fell back to it. It reads "
        "AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY / AWS_SESSION_TOKEN, and does NOT read "
        "$AWS_PROFILE, ~/.aws/credentials or SSO. Export concrete keys:\n"
        '  eval "$(aws configure export-credentials --profile <your-profile> --format env)"'
    )


def force_unmount_commands(mount_path: str) -> List[List[str]]:
    """The commands that take down a mount whose server is gone, in the order to try them.

    Public so the CLI can tell a user exactly what to run when it could not.
    On macOS ``umount`` refuses a non-root caller even for a mount it made,
    while ``diskutil`` asks the disk arbitration daemon, which unmounts on the
    owner's behalf. On Linux a non-root caller needs sudo; ``-n`` never prompts.
    """
    attempts = [["umount", mount_path]]
    if sys.platform == "darwin":
        attempts.append(["diskutil", "unmount", "force", mount_path])
    elif hasattr(os, "geteuid") and os.geteuid() != 0:  # no euid, and no sudo, on Windows
        attempts.append(["sudo", "-n", "umount", mount_path])
    return attempts


def _force_umount(mount_path: str) -> None:
    """Best-effort unmount, for a mount whose server is already gone.

    Not an error if it fails: the caller re-checks whether the mount is really
    still there, and that answer is worth more than this exit code.
    """
    for cmd in force_unmount_commands(mount_path):
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=60, check=False)
        except (OSError, subprocess.SubprocessError):
            continue
        if r.returncode == 0:
            return


def _resolve_transport(requested: str, *, broker_comm: Optional[str]) -> str:
    """Pick how the filesystem reaches the kernel: ``"fuse"`` or ``"nfs"``.

    ``"auto"`` means NFS on macOS and FUSE everywhere else, because on macOS
    there is no other option that does not require installing macFUSE — a
    kernel extension whose load needs an interactive approval. Everywhere else
    FUSE is the better path: fewer round trips, real page-cache invalidation,
    and no second protocol in between.

    NFS is refused in broker mode. The broker's whole purpose is to hand an
    unprivileged pod a FUSE descriptor so it never calls mount(2); an NFS mount
    calls mount(2) and needs CAP_SYS_ADMIN, so asking for both is asking for
    the one thing the pod cannot do.
    """
    if requested not in ("auto", "fuse", "nfs"):
        raise VolumeMountError(f"transport must be 'auto', 'fuse' or 'nfs', not {requested!r}")

    if requested == "auto":
        # A broker channel IS a FUSE descriptor handoff, so when we have one the
        # answer is FUSE on every platform — including macOS, where "auto"
        # would otherwise pick NFS and then collide with the refusal below.
        # Getting this wrong is not academic: it made every broker test fail on
        # macOS, because "auto resolved to nfs" is not the same thing as "the
        # caller asked for nfs", and only the latter is a mistake worth
        # refusing.
        if broker_comm:
            return "fuse"

        return "nfs" if sys.platform == "darwin" else "fuse"

    if requested == "nfs" and broker_comm:
        raise VolumeMountError(
            "transport='nfs' cannot be combined with the mount broker: the broker exists so an "
            "unprivileged pod never calls mount(2), and an NFS mount is a mount(2) that needs "
            "CAP_SYS_ADMIN. Use the broker's FUSE handoff in a task pod, or transport='auto', "
            "which picks it for you."
        )
    # An explicit transport="fuse" is NOT refused on macOS. It was at first, on
    # the assumption that macFUSE is absent — but macFUSE may well be
    # installed, and juicefs on darwin with it is a supported upstream
    # configuration, so refusing was us guessing about the host. If it really is
    # missing the client says so far more precisely than this could. It also
    # made the FUSE mount path impossible to unit-test on a Mac, which is how
    # the assumption surfaced.
    #
    # "auto" still prefers NFS on darwin: that is the choice that works without
    # anything installed, which is what a default should be.
    return requested


def _resolve_passthrough(requested: Optional[bool], *, read_only: bool) -> bool:
    """Whether this mount runs the FUSE passthrough fast-write path.

    Never for read-only mounts. Otherwise the ``passthrough=`` argument to
    :meth:`Volume.mount` wins; when it is left as ``None`` the default is on,
    unless ``UNION_JUICEFS_PASSTHROUGH`` is set to ``0``/``false``/``no``/``off``.
    Runtimes that cannot serve passthrough (kernel <6.9, non-root without the
    broker) latch it off after the first EPERM, so default-on is safe. Turn it
    off explicitly when the volume must be an overlayfs layer: a passthrough
    superblock sits at the kernel's maximum filesystem stacking depth, so
    overlayfs refuses it as either upper or lower.
    """
    if read_only:
        return False
    if requested is not None:
        return bool(requested)
    return os.environ.get(_PASSTHROUGH_ENV, "1").strip().lower() not in ("0", "false", "no", "off")


_STAGING_VOLUME = "uvol-passthrough-staging"
_DEFAULT_STAGING_DIR = "/var/run/uvol-staging"

# Where the chunk cache lives when the pod template provides one. Read by
# _default_cache_dir(), set by allow_volumes(cache_size=...).
_CACHE_VOLUME = "uvol-cache"
_DEFAULT_CACHE_MOUNT_DIR = "/var/cache/uvol"
_CACHE_DIR_ENV = "UNION_VOLUME_CACHE_DIR"
_CACHE_SIZE_ENV = "UNION_VOLUME_CACHE_SIZE_MB"
# Object-store prefix for new version metadata when there is no task context
# (a process that is not a Flyte task commits a Volume). Tasks use their
# action's output path and ignore it.
_METADATA_PREFIX_ENV = "UNION_VOLUME_METADATA_PREFIX"
# Default bucket for a new Volume created outside a task (inside one it is
# derived from raw_data_path).
_BUCKET_ENV = "UNION_VOLUME_BUCKET"
# The primary container's ephemeral-storage limit in MiB, published by
# allow_volumes() through the Downward API (node allocatable when the container
# sets no limit). A cache under $HOME lives on the container's writable layer,
# which counts against that limit, while JuiceFS's own free-space guard reads
# the node's disk -- so without a budget derived from it a busy writable mount
# fills the layer past the limit and kubelet evicts the pod.
_EPHEMERAL_LIMIT_ENV = "UNION_VOLUME_EPHEMERAL_LIMIT_MB"
# Share of the ephemeral limit that caches outside the cache emptyDir may use
# together; the rest is for everything else the task writes. Each mount leases
# half of what is left (at least _MIN_CACHE_LEASE_MB), so no number of mounts
# can overcommit it.
_EPHEMERAL_CACHE_SHARE = 0.5
_MIN_CACHE_LEASE_MB = 1024

# A chunk cache shared by every pod on the NODE. Unlike _CACHE_DIR_ENV this is
# not per-pod: every read-only mount on the node uses it automatically when the
# pod template exposes it -- see Volume.mount(shared_node_cache=...) for the
# read-only restriction and the trust boundary it implies.
_SHARED_NODE_CACHE_DIR_ENV = "UNION_VOLUME_SHARED_NODE_CACHE_DIR"
# Set to a truthy value to keep a volume's default cache and metadata
# directories after the mount is torn down (see _release_local_state).
_KEEP_LOCAL_STATE_ENV = "UNION_VOLUME_KEEP_LOCAL_STATE"
# The broker publishes different things at a target depending on this inline
# CSI volume attribute: absent/"channel" = a premounted FUSE channel, "node-cache"
# = a per-namespace subtree of the node's shared chunk cache, bind-mounted.
#: What a volume's artifact is (`flyte.artifacts.KIND_KEY`): its own kind, so a listing tells
#: volumes from other data. A sandbox node publishes a session's disk under the same kind, and
#: under SNAPSHOT_ARTIFACT_KIND when the disk also holds the session's memory.
VOLUME_ARTIFACT_KIND = "volume"
SNAPSHOT_ARTIFACT_KIND = "snapshot"
_VOLUME_KIND_ATTR = "volumes.union.ai/kind"
_VOLUME_KIND_NODE_CACHE = "node-cache"
_SHARED_NODE_CACHE_VOLUME = "uvol-shared-node-cache"
_DEFAULT_SHARED_NODE_CACHE_MOUNT_DIR = "/var/cache/uvol-shared-node"


def _ensure_etc_mtab() -> None:
    """Best-effort: make ``/etc/mtab`` resolvable so a clean unmount can run.

    JuiceFS shells out to ``fusermount`` (v2) on ``umount``, and that opens
    ``/etc/mtab`` to update the mount table. Minimal task images ship without
    ``/etc/mtab``, so the unmount fails — see :class:`VolumeUnmountUnsupportedError`
    and the keep-alive fallback in :meth:`Volume._commit_unmount`. When the file
    is missing and ``/etc`` is writable (e.g. root pods), symlink it to
    ``/proc/self/mounts`` so a *real* unmount succeeds and no mount is left
    behind. When ``/etc`` isn't writable (the common non-root case) this is a
    no-op and the unmount-time fallback takes over. Never raises.
    """
    mtab = "/etc/mtab"
    try:
        # islink() catches an existing (even dangling) symlink we must not clobber;
        # exists() catches a real file. Either way, leave it alone.
        if os.path.islink(mtab) or os.path.exists(mtab):
            return
        os.symlink("/proc/self/mounts", mtab)
        _logger.info("[Volume.mount] linked %s -> /proc/self/mounts for clean unmount", mtab)
    except OSError as e:
        _logger.debug("[Volume.mount] could not create %s (%s); relying on the unmount-time fallback", mtab, e)


_VOLUME_BACKENDS: dict[str, _VolumeBackend] = {"juicefs": JuiceFSVolumeBackend()}


def _lifecycle_serialized(method):
    """Serialize lifecycle ops (mount / fork / commit) per metadata store.

    A background checkpoint loop (:meth:`RWVolume.commit` on a timer) can
    otherwise interleave with a concurrent :meth:`fork` or terminal
    :meth:`RWVolume.finalize` on the same volume: fork's live path unmounts
    and remounts the store mid-snapshot, so an unserialized checkpoint can
    flush a store that fork just tore down, snapshot a half-materialized
    index, or double-register the mount daemon. All entry points funnel
    through one ``asyncio.Lock`` keyed by resolved ``meta_dir`` (the store
    identity; mount paths alias it 1:1 today). Internal helpers stay
    undecorated — only entry points take the lock, so the
    ``_commit_unmount`` → keep-alive fallback can't self-deadlock.
    """

    @functools.wraps(method)
    async def wrapper(self, *args, **kwargs):
        meta_dir = kwargs.get("meta_dir") or self._active_meta_dir or self._default_meta_dir()
        async with type(self)._lifecycle_lock(meta_dir):
            return await method(self, *args, **kwargs)

    return wrapper


# Filesystem types a volume mount shows up as in /proc/mounts. Read there, not
# by stat(2): a premounted-but-unserved channel hangs any stat on it, and the
# whole point of this code is to keep the daemon from doing exactly that.
_VOLUME_FSTYPES = ("fuse.uvol", "fuse.juicefs", "fuse.jfs")

# Environment that names a filesystem location the daemon may touch at runtime.
# Anything here that resolves under a volume is dropped so it falls back to a
# default derived from the (relocated) HOME.
_MOUNT_SENSITIVE_ENV = (
    "XDG_CONFIG_HOME",
    "XDG_CACHE_HOME",
    "TMPDIR",
    "AWS_CONFIG_FILE",
    "AWS_SHARED_CREDENTIALS_FILE",
)


def _volume_mountpoints() -> list[str]:
    """Mountpoints of every volume-type FUSE mount visible to this process."""
    try:
        with open("/proc/mounts") as f:
            lines = f.read().splitlines()
    except OSError:
        return []
    out = []
    for line in lines:
        parts = line.split()
        if len(parts) >= 3 and parts[2] in _VOLUME_FSTYPES:
            out.append(parts[1])
    return out


def _path_under(path: str, root: str) -> bool:
    """Lexical containment only -- never stats either side."""
    try:
        p = os.path.normpath(os.path.abspath(path))
        r = os.path.normpath(os.path.abspath(root))
        return os.path.commonpath([p, r]) == r
    except ValueError:
        return False


def _detach_daemon_env_from_mount(env: dict, config: _MountConfig, mount_path: str) -> None:
    """Make sure nothing in the daemon's environment points under a volume.

    The mount daemon must never depend on a path under a mount it serves --
    or under any volume: a request into an unserved FUSE superblock blocks in
    D state, uninterruptibly, and a process stuck that way cannot be killed,
    restarted or reaped. Two incidents, both in the workspace pod, whose home
    volume is mounted AT ``/root`` with ``HOME=/root``:

    * 2026-09-09: after the serving child segfaulted, its restarted successor
      ran the AWS SDK's ``LoadDefaultConfig``, which stats ``~/.aws/config``
      -- i.e. ``/root/.aws/config``, on the dead mount -- and hung before it
      ever asked the supervisor for the FUSE fd. The crash-resume design was
      never reached.
    * 2026-09-10: the same trap on a different path, during a teardown.

    Fix: if ``HOME`` sits at or under a volume, move it to a directory on the
    local cache disk, and drop any config/tmp variables that point under a
    volume so they fall back to HOME-derived defaults. Credentials are
    unaffected: in a task pod they come from ``AWS_WEB_IDENTITY_TOKEN_FILE``
    under ``/var/run/secrets``, never from ``~/.aws``. A HOME that already
    lives off-volume (a normal task image) is left alone.
    """
    roots = _volume_mountpoints()
    if mount_path:
        roots.append(mount_path)

    def on_volume(path: str) -> bool:
        return any(_path_under(path, r) for r in roots)

    home = env.get("HOME")
    if home and on_volume(home):
        base = config.cache_dir if not on_volume(config.cache_dir) else tempfile.gettempdir()
        safe_home = os.path.join(base, "daemon-home")
        os.makedirs(safe_home, exist_ok=True)
        env["HOME"] = safe_home
    for var in _MOUNT_SENSITIVE_ENV:
        val = env.get(var)
        if val and on_volume(val):
            env.pop(var)


# ---- index snapshots: download and local reuse --------------------------------
#
# A published index is fetched with the SDK's ranged, parallel object reader.
# Its default keeps 32 x 16 MiB chunks in flight — half a gigabyte of buffers,
# which on a pod already under memory pressure is the wrong moment to add;
# the index fetch is not bandwidth-bound at 8 (measured 677 MB in 1.4 s).
_INDEX_DOWNLOAD_CONCURRENCY = int(os.environ.get("UNION_VOLUME_INDEX_DOWNLOAD_CONCURRENCY", "8") or 8)
# The last few index snapshots this process uploaded, kept as hard links so a
# mount of the version just published (fork() then mount(), every workspace
# start) materializes from local disk instead of fetching the same bytes back.
_INDEX_CACHE_KEEP = 2


def _index_cache_dir() -> str:
    return os.environ.get("UNION_VOLUME_INDEX_CACHE") or os.path.join(_DEFAULT_STATE_ROOT, "index-cache")


def _index_cache_path(index_path: str) -> str:
    return os.path.join(_index_cache_dir(), hashlib.sha1(index_path.encode()).hexdigest())


def _remember_local_index(index_path: str, local_path: str) -> None:
    """Keep ``local_path`` (the bytes just uploaded to ``index_path``) for a
    later mount in this pod. Best effort: a hard link where possible, a copy
    otherwise; failure only means the next mount downloads."""
    try:
        d = _index_cache_dir()
        os.makedirs(d, exist_ok=True)
        dst = _index_cache_path(index_path)
        if os.path.exists(dst):
            os.unlink(dst)
        try:
            os.link(local_path, dst)
        except OSError:
            shutil.copyfile(local_path, dst)
        entries = sorted((os.path.join(d, n) for n in os.listdir(d)), key=lambda p: os.stat(p).st_mtime, reverse=True)
        for stale in entries[_INDEX_CACHE_KEEP:]:
            try:
                os.unlink(stale)
            except OSError:
                pass
    except OSError as e:
        _logger.debug("[Volume] could not keep a local copy of %s: %s", index_path, e)


def _store_presence(path: str) -> str:
    """``"present"``, ``"absent"`` or ``"unknown"``.

    "Has a metadata store" has to mean non-empty, not merely present: the
    mount path setup creates the directory itself, so existence alone would
    report a store on the very first mount of a volume.

    And it has to have a third answer. This started as a bool that returned
    False on PermissionError, which means an existing store nobody can read
    was reported as no store at all -- and under ``on_existing_index="keep"``
    that sends the mount down the materialize path, which replaces the
    directory. A laptop user is not root, so this is reachable for exactly the
    people the working copy is for.

    Written while fixing the sixth instance of the same mistake elsewhere in
    this package, which is the argument for making "unknown" a value the type
    system carries rather than a case to remember.
    """
    try:
        with os.scandir(path) as it:
            return "present" if any(True for _ in it) else "absent"
    except FileNotFoundError:
        return "absent"
    except NotADirectoryError:
        # Something is there and it is not a directory: not a store, and not
        # something to quietly replace either.
        return "unknown"
    except OSError:
        return "unknown"


def _dir_has_entries(path: str) -> bool:
    """Back-compat shim: prefer :func:`_store_presence`, which has three answers."""
    return _store_presence(path) == "present"


def _staging_sibling(meta_dir: str) -> str:
    """A path next to ``meta_dir`` to build a new store in before renaming.

    A sibling, not a temp dir elsewhere: ``rename(2)`` is only atomic within a
    filesystem, and the whole point is that the move into place cannot be seen
    half-done.
    """
    parent = os.path.dirname(os.path.abspath(meta_dir))
    base = os.path.basename(os.path.normpath(meta_dir))
    return os.path.join(parent, f".{base}.incoming-{os.getpid()}")


def _publish_dir(staging: str, target: str) -> None:
    """Move ``staging`` onto ``target``, atomically from a reader's view.

    An existing ``target`` is renamed aside first, because ``rename`` onto a
    non-empty directory fails with ENOTEMPTY. The window where neither exists
    is a single rename wide, and a crash inside it leaves the aside copy on
    disk rather than nothing.
    """
    aside = None
    if os.path.isdir(target):
        aside = f"{os.path.normpath(target)}.replaced-{os.getpid()}"
        shutil.rmtree(aside, ignore_errors=True)
        os.rename(target, aside)
    try:
        os.rename(staging, target)
    except BaseException:
        if aside is not None and not os.path.exists(target):
            os.rename(aside, target)
            aside = None
        raise
    finally:
        if aside is not None:
            shutil.rmtree(aside, ignore_errors=True)


def _local_index_for(index_path: str, expected_bytes: Optional[int]) -> Optional[str]:
    """A local copy of the published index at ``index_path``, if this process
    uploaded it and the file still matches the published size."""
    p = _index_cache_path(index_path)
    try:
        size = os.path.getsize(p)
    except OSError:
        return None
    if expected_bytes is not None and size != expected_bytes:
        return None
    return p


async def _download_index(index: File, dest: str) -> str:
    """Fetch a published index to ``dest`` with bounded parallelism."""
    return await _flyte_storage.get(index.path, dest, max_concurrency=_INDEX_DOWNLOAD_CONCURRENCY)


async def materialize_chain(chain: "_chain.Chain", *, backend, store, meta_dir: str, volume_name: str) -> None:
    """Download a chain's parts (reusing local copies this pod uploaded)
    and restore ``base + deltas`` into ``meta_dir``.

    Module-level so a reader holding only an index, not a Volume (``flyte
    explore volume``), restores a chain exactly the way a mount does.
    """
    if chain.deltas and not backend.supports_delta_checkpoint():
        raise VolumeMountError(
            f"volume {volume_name!r} is published as a delta chain ({len(chain.deltas)} deltas), which the "
            f"resolved juicefs binary cannot restore (it needs checkpoint-restore --delta)."
        )
    locals_: list = []
    downloaded: list = []
    try:
        for part in _chain.parts_in_order(chain):
            local = _local_index_for(part.path, part.bytes)
            if local is None:
                with tempfile.NamedTemporaryFile(prefix="vol-chain-part-", delete=False) as tmp:
                    local = tmp.name
                downloaded.append(local)
                await _download_index(File(path=part.path), local)
                if os.path.getsize(local) != part.bytes:
                    raise VolumeMountError(
                        f"volume {volume_name!r}: chain part {part.path} is {os.path.getsize(local)} bytes, "
                        f"the manifest says {part.bytes}"
                    )
            locals_.append(local)
        badger_dir = Path(store.meta_url(meta_dir)[len("badger://") :])
        if badger_dir.exists():
            shutil.rmtree(badger_dir)
        if not chain.deltas:
            await run_sync_in_thread(store.materialize, locals_[0], meta_dir)
        else:
            await run_sync_in_thread(backend.restore_chain, locals_[0], locals_[1:], store.meta_url(meta_dir))
        _logger.info("[Volume.mount] restored a chain of %d deltas over %s", len(chain.deltas), chain.base.path)
    finally:
        for p in downloaded:
            Path(p).unlink(missing_ok=True)


def _unuploaded_files(cache_dir: str) -> List[str]:
    """Regular files under ``cache_dir`` that may hold data not yet in object
    storage: the writeback queue (``<uuid>/rawstaging``) and FUSE-passthrough
    backing files (``passthrough/``). JuiceFS deletes each as it lands — a
    staged block once uploaded, a backing file once reconciled — so after a
    confirmed drain and a clean client exit both are empty.
    """
    return _scan_unuploaded(cache_dir)[0]


def _scan_unuploaded(cache_dir: str) -> "tuple[List[str], bool]":
    """``(files, complete)`` -- what was found, and whether the scan saw it all.

    ``complete`` is the part that matters to a caller about to delete. Without
    it, a traversal that failed returned an empty list, indistinguishable from
    a staging area with nothing in it -- so "I could not look" authorized the
    delete that "there is nothing there" authorizes. The directory listing
    error was swallowed and ``os.walk`` had no ``onerror`` at all, so both
    failure modes were silent.
    """
    found: List[str] = []
    complete = True
    roots = [os.path.join(cache_dir, "passthrough")]
    try:
        roots += [os.path.join(cache_dir, e, "rawstaging") for e in os.listdir(cache_dir)]
    except OSError:
        complete = False

    def note(err: OSError) -> None:
        nonlocal complete
        if isinstance(err, (FileNotFoundError, NotADirectoryError)):
            # A root that is not there is ABSENT, not unknown, and so is one
            # whose parent is a plain file. `passthrough/` only exists for a
            # mount that used it, and this function is also called for a
            # METADATA directory, whose entries are files -- so
            # `<entry>/rawstaging` raises NotADirectoryError for each of them.
            # Counting either as a failed look would mark every ordinary
            # directory uninspectable and never delete one: a safe direction
            # that is also a disk leak on every task.
            return
        complete = False

    for root in roots:
        for dirpath, _dirs, files in os.walk(root, onerror=note):
            for f in files:
                path = os.path.join(dirpath, f)
                try:
                    if os.path.isfile(path) and not os.path.islink(path):
                        found.append(path)
                except OSError:
                    complete = False
    return found, complete


def _release_local_state(path: str, kind: str, volume_name: str) -> bool:
    """Delete a volume's own local ``kind`` directory ("cache"/"metadata") after
    its mount is torn down. Returns whether it was deleted.

    Refuses — logs and keeps the directory — when anything that may not be in
    object storage is still in it (see :func:`_unuploaded_files`): losing a
    staged block would be data loss, while keeping a directory only costs disk.
    ``$UNION_VOLUME_KEEP_LOCAL_STATE`` keeps everything, for debugging or for a
    task that remounts the same volume and wants the warm cache.
    """
    if (os.environ.get(_KEEP_LOCAL_STATE_ENV) or "").strip().lower() in ("1", "true", "yes", "on"):
        _logger.info("[Volume] keeping %s dir %s of %s (%s is set)", kind, path, volume_name, _KEEP_LOCAL_STATE_ENV)
        return False
    if not os.path.isdir(path):
        return False
    pending, complete = _scan_unuploaded(path)
    if not complete:
        # Keep it. The rule this function already states -- losing a staged
        # block is data loss, keeping a directory costs disk -- only holds if
        # an incomplete look is treated as a possible block rather than as
        # none.
        _logger.warning(
            "[Volume] keeping %s dir %s of %s: its writeback/passthrough staging could not be fully "
            "inspected, so it may hold data that is not in object storage. Delete it by hand once that "
            "is known to be safe.",
            kind,
            path,
            volume_name,
        )
        return False
    if pending:
        _logger.warning(
            "[Volume] keeping %s dir %s of %s: %d file(s) in its writeback/passthrough staging may not be "
            "in object storage yet (e.g. %s). Delete it by hand once that is known to be safe.",
            kind,
            path,
            volume_name,
            len(pending),
            pending[0],
        )
        return False
    try:
        shutil.rmtree(path)
    except OSError as e:
        _logger.warning("[Volume] could not fully remove %s dir %s of %s: %s", kind, path, volume_name, e)
        return False
    _logger.info("[Volume] removed %s dir %s of %s", kind, path, volume_name)
    return True


def _mount_env(config: _MountConfig, mount_path: str) -> dict:
    """Environment for the mount daemon.

    Always starts from our own environment, then (1) moves anything that would
    make the daemon depend on a path under a volume -- see
    :func:`_detach_daemon_env_from_mount` for the two hangs that motivated it
    -- and (2) for an experimental passthrough mount adds
    ``JUICEFS_PASSTHROUGH=1`` and a staging dir under the on-disk cache (a
    non-stacked fs, as the kernel's passthrough ``max_stack_depth`` check
    requires). juicefs creates the dir.
    """
    env = dict(os.environ)
    export_access_key_env(env, region=config.region)
    apply_client_memory_limit(env)
    _detach_daemon_env_from_mount(env, config, mount_path)
    if config.credential_env:
        # LAST, and subtractive first: the endpoint only works if nothing
        # ahead of it in the AWS credential chain answers. In SDK v2 the
        # web-identity provider is resolved BEFORE the container endpoint and
        # static keys beat both, so a daemon that inherited AWS_ROLE_ARN would
        # quietly use the pod's unscoped role and succeed -- which is what
        # makes that failure dangerous rather than merely annoying.
        from flyteplugins.union.io._internal._credentials import apply_credential_env

        apply_credential_env(env, config.credential_env)
    if not config.passthrough:
        return env

    env["JUICEFS_PASSTHROUGH"] = "1"
    # Placement matters: passthrough writes go through a real file here, so on
    # overlayfs (every managed-Kubernetes task pod) registration succeeds but
    # the speedup is silently erased. allow_volumes() points this at a
    # memory-backed emptyDir; absent that we fall back to the on-disk cache.
    staging = (os.environ.get(_PASSTHROUGH_DIR_ENV) or "").strip()
    env["JUICEFS_PASSTHROUGH_DIR"] = staging or os.path.join(config.cache_dir, "passthrough")
    return env


class ActionRef(BaseModel):
    """Provenance: the action (one task execution within a run) that
    produced a particular :class:`Volume` version, plus the output slot it
    was returned as.

    Stamped at reseal time (commit / fork / finalize) onto ``produced_by``,
    and carried onto the next version's ``parent_produced_by`` so lineage
    is navigable. Mirrors the fields of :class:`flyte.models.ActionID` so the
    explore TUI / lineage tooling can attribute each version to the run and
    action that created it, and jump to that action's logs.

    ``locator`` is the object-store path of *this* version's published
    metadata object (see :func:`_publish_metadata`). It's what makes lineage
    walkable offline and at full fidelity: every published version — including
    intra-action intermediates that were never task outputs — is addressable,
    so ``parent_produced_by.locator`` loads the parent's complete Volume value,
    whose own ``parent_produced_by.locator`` continues the chain.

    ``output_name`` (e.g. ``"o0"``) is the task output the value was returned
    as. Only the value actually returned from a task has one (filled in by the
    type transformer); intermediates leave it ``None``. It deep-links to a
    specific output in the action UI — complementary to ``locator``.
    """

    name: str
    run_name: Optional[str] = None
    project: Optional[str] = None
    domain: Optional[str] = None
    org: Optional[str] = None
    output_name: Optional[str] = None
    locator: Optional[str] = None

    @classmethod
    def from_action_id(
        cls,
        action: Any,
        output_name: Optional[str] = None,
        locator: Optional[str] = None,
    ) -> "ActionRef":
        """Build an :class:`ActionRef` from a :class:`flyte.models.ActionID`."""
        return cls(
            name=action.name,
            run_name=action.run_name,
            project=action.project,
            domain=action.domain,
            org=action.org,
            output_name=output_name,
            locator=locator,
        )


class VolumeArtifact(BaseModel):
    """Artifact-publication identity declared on a Volume.

    Declares *who this volume is* in the artifact registry — not whether any
    given seal publishes. Publication is per-seal: returning the volume from a
    task publishes declaratively (a ``ProducedArtifact`` on the Outputs
    envelope, registered by the backend), and ``commit(publish_artifact=True)``
    / ``finalize(publish_artifact=True)`` publish imperatively from the task.
    Identity is a property of the lineage, so it is set at creation
    (``Volume.new(artifact=...)``) or when branching (``fork(artifact=...)``),
    never per seal — renaming mid-stream would fracture the version graph.

    Deliberately narrower than ``flyte.artifacts.Metadata``: no ``version``
    (versions are per-seal — the volume's identity hash by default, or
    ``artifact_version=`` on commit/finalize) and no ``card`` (cards are
    rendered per seal from the live volume report).
    """

    name: str
    description: Optional[str] = None
    attrs: Optional[Dict[str, str]] = None


# ENOEXEC and macOS's EBADARCH (86, "Bad CPU type in executable") are the
# kernel declining to run the juicefs client at all -- almost always a wheel,
# or a `bundle_juicefs.py` run, that staged the binary for another
# architecture. The bare errno says nothing about what to do about it, and an
# editable install from a source checkout is where this bites: the checkout
# ships no client, so whatever was staged last is what runs.
_EXEC_REFUSED_ERRNOS = (errno.ENOEXEC, 86)


def _wrong_arch_hint(e: BaseException) -> str:
    """A sentence naming the two fixes, when the mount failed because this
    machine cannot execute the client. Empty for every other failure --
    appending it unconditionally would send people after the wrong thing.

    Walks the cause chain, since the OSError arrives wrapped by whichever of
    the client's spawn sites hit it.
    """
    seen = set()
    cur: BaseException | None = e
    while cur is not None and id(cur) not in seen:
        seen.add(id(cur))
        if isinstance(cur, OSError) and cur.errno in _EXEC_REFUSED_ERRNOS:
            return (
                ". This machine cannot execute that juicefs binary -- it was built for another "
                "architecture. From a source checkout run `make juicefs` to stage this machine's "
                "client, or set $UNION_JUICEFS_BINARY to one that runs here."
            )
        cur = cur.__cause__ or cur.__context__
    return ""


class Volume(BaseModel):
    """A persistent volume identified by its metadata index.

    A ``Volume`` is content-addressable lineage on top of an object-store
    bucket. The bucket holds the data chunks; the metadata store (an embedded
    Badger database) holds the entire namespace. Cloning
    the metadata produces an independent fork that initially sees the
    same file tree and shares chunk objects but diverges as either side
    writes — see :meth:`fork` for the chunk-key disjointness guarantees
    that make concurrent writes safe.
    """

    # Stable type discriminator. Lets consumers identify a serialized Volume
    # off the wire without the fragile "msgpack dict that happens to carry
    # name + bucket" heuristic — notably the Union UI summary view, which
    # decodes a task's input/output literals and needs to recognize a Volume
    # to render the explore/lineage link. Same value on ROVolume / RWVolume:
    # the RO/RW split is a static-typing affordance, not serialized state, so
    # all three share one wire shape. Pydantic fills this default when an
    # older (pre-discriminator) Volume deserializes, and ignores it as an
    # unknown field on readers that predate it — backward-compatible both ways.
    # The ``/v1`` suffix leaves room to bump the shape without colliding.
    kind: Literal["flyte.volume/v1"] = "flyte.volume/v1"
    name: str
    bucket: str
    storage: StorageBackend = "s3"
    # Object-store region. Only meaningful for S3, where it forms the endpoint
    # host (``https://s3.<region>.amazonaws.com/...``); ``None`` (the default)
    # means "derive from the ambient ``AWS_REGION`` / ``AWS_DEFAULT_REGION`` at
    # mount time" — see :func:`_client_bucket_uri`. Caller-supplied: pass
    # ``region=`` to :meth:`empty` / :meth:`new` to pin a bucket's region onto
    # the Volume so it travels through lineage and cross-region remounts don't
    # depend on the consumer's env. Unused for GCS / Azure (their endpoints are
    # region-agnostic).
    region: Optional[str] = None
    # S3-compatible endpoint the bucket lives behind (MinIO, RustFS, Ceph RGW,
    # localstack); ``None`` (the default) means AWS proper, where the host is
    # derived from ``region``. Captured at creation by :meth:`empty` /
    # :meth:`new` from ``$AWS_ENDPOINT_URL`` (the AWS SDK convention) or
    # ``$FLYTE_AWS_ENDPOINT`` (what propeller injects for access-key storage),
    # so the Volume is self-describing like ``region`` is. It is the one
    # address both consumers of the bucket need: the JuiceFS client takes it
    # path-style (``<endpoint>/<bucket>/<prefix>``) and the slice-domain ledger
    # hands it to obstore next to the ``s3://`` URI -- neither form alone can
    # satisfy both, which is why a writable badger mount used to be impossible
    # behind such a store. S3 only; ignored for GCS / Azure.
    endpoint: Optional[str] = None
    # Where this volume's chunks live inside the bucket, as a prefix relative
    # to the BUCKET ROOT. Recorded because it cannot be derived from anything
    # else here, and getting it wrong is expensive in a way that looks like a
    # platform fault:
    #
    # * The client stores chunks under the metadata's *format* name, and
    #   discards any path in the bucket URI (its s3 driver takes the first path
    #   segment as the bucket and drops the rest). So it is not ``bucket`` plus
    #   anything.
    # * It is not ``name`` either, once a fork exists: forking copies the
    #   metadata index forward and only a fresh volume is ever formatted, so a
    #   fork's chunks stay under its ANCESTOR's name while the fork takes a new
    #   one. That is also what makes a warm local cache survive a fork, so it
    #   is a property worth keeping rather than an accident to fix.
    #
    # Anything that needs to name those bytes -- a scoped credential's policy,
    # a bucket lifecycle rule, a cache audit -- reads this. ``None`` means a
    # volume created before this field existed; callers must then either read
    # the format name from a started metadata store or decline to scope, never
    # guess (see ``Volume._credential_prefixes``).
    chunk_prefix: Optional[str] = None
    index: Optional[File] = None
    # Metadata store used at runtime, baked in at creation by ``Volume.empty()``
    # / ``Volume.new()``. Travels with the Volume through lineage; one of
    # METADATA_STORE_TYPES. ``None`` only on a Volume published before the field
    # was recorded, which used a store this version no longer reads.
    metadata_store_type: Optional[str] = None
    # Block mode (see :class:`BlockVolume`, the public entry point): when set
    # (e.g. ``"64G"``), the volume's content is one ext4 image of this size
    # (``volume.img`` at the JuiceFS mount root) that ``mount()`` attaches as a
    # loop device and returns the ext4 mount of. Persisted, so a volume keeps
    # behaving as block after serialization, commit and fork.
    # Small-file, single-writer workloads (build caches, package caches,
    # source trees) then get in-kernel metadata instead of a FUSE round trip
    # per file operation. Forks inherit it. Behind the uvol mount broker it
    # is only allowed for pods matching the broker's ``blockAllow`` rules;
    # in a privileged pod without the broker the plugin attaches in-pod.
    block_size: Optional[str] = None
    # Block mode only: the 4 MiB image blocks holding the ext4 journal, as
    # recorded at a seal. A mount fetches them in parallel with the attach
    # instead of letting ext4 read them one cold block at a time (the Rust
    # client writes it; the journal does not move after mkfs, so forks and
    # commits carry it unchanged). Advisory: absent or stale only costs a
    # slower mount.
    block_journal_blocks: Optional[List[int]] = None
    # Block mode only: the path the ext4 filesystem was mounted at, which its
    # real path behind the broker (``/uvol/blk-<hash of this path>``) is
    # derived from. Recorded at every mount (the explicit ``mount_path``, or
    # the default), carried by commits and forks, and used by a mount that
    # passes no ``mount_path``. A writer and all its forks then land on the
    # same real path, so absolute paths recorded inside the filesystem (a
    # virtualenv's shebangs and ``pyvenv.cfg``) stay valid, although each fork
    # has its own name and so its own name-keyed default.
    block_mount_path: Optional[str] = None
    # Where this volume's new versions (their index and metadata objects) are
    # written, as a URI prefix. Unset: inside a task, the action's output path;
    # anywhere else (an app, a sidecar, a script), $UNION_VOLUME_METADATA_PREFIX
    # and then ``<bucket>/versions``. Forks inherit it.
    metadata_prefix: Optional[str] = None
    # The JuiceFS name this branch writes its chunks under, when it is a branch
    # of another volume (a fork, or a clone). ``None`` for a volume that writes
    # under the name it was formatted with. The first writable mount of a branch
    # makes it so (``juicefs config --push-layer``): the inherited chunks stay
    # where they are, as read-only layers, and everything the branch writes goes
    # under this name, so each prefix in the bucket holds one branch's writes.
    # Until then (a branch never mounted writable) the volume reads exactly as
    # its parent. Forks and clones get a fresh one; commits keep it.
    chunk_branch: Optional[str] = None
    # Publish an in-task performance report (a Flyte report tab with
    # throughput charts sampled from the live mount) at each seal point.
    # ``None`` defers to ``$UNION_VOLUME_REPORT``; reporting is off unless one
    # of the two asks for it. Not part of the volume's identity — excluded
    # from lineage-bearing copies the same way transient fields are.
    report: Optional[bool] = None
    # Snapshot of metadata stats captured at commit() / fork() time. Best-effort
    # — left as None if the underlying status query failed. Sourced from
    # ``juicefs status`` (``Statistic.UsedSpace`` / ``Statistic.UsedInodes``);
    # inode_count counts files + dirs + symlinks combined. For a block volume
    # inode_count is read from the ext4 filesystem inside the image (its
    # reserved inodes included), and is None when that can't be read.
    used_bytes: Optional[int] = None
    inode_count: Optional[int] = None
    # Size in bytes of the published metadata index. Populated at commit() /
    # fork() time from the on-disk snapshot just before upload; ``None``
    # for un-committed Volumes.
    index_bytes: Optional[int] = None
    # Optional human-readable description attached at commit time
    # (PRD §Lifecycle: ``rw.commit(message=None)``). Useful for "epoch N"
    # / "post-augmentation" / etc.; surfaced by the explore TUI lineage
    # panel. ``None`` for forks, fresh volumes, and pre-message snapshots.
    message: Optional[str] = None
    # Provenance: the action that produced *this* version. Stamped at reseal
    # time — commit / fork / finalize set it to the action doing the reseal
    # (``_current_action_ref``). Operations that don't change the volume
    # (passing an ROVolume straight through as an output) leave it untouched,
    # so an unchanged value keeps the action that originally produced it.
    # ``None`` for never-resealed volumes (e.g. a bare ``Volume.new`` before
    # its first commit, or local construction outside a task).
    produced_by: Optional[ActionRef] = None
    # The lineage pointer: carried at reseal time as the source volume's
    # ``produced_by``, so it identifies the immediately-prior version and its
    # producer. Its ``locator`` loads that version's full metadata object,
    # whose own ``parent_produced_by`` continues the chain — a complete,
    # offline-walkable history (the explore TUI follows it). ``None`` at the
    # root of a lineage.
    parent_produced_by: Optional[ActionRef] = None
    # Artifact-publication identity (see :class:`VolumeArtifact`). Declared at
    # creation / fork and inherited unchanged through every seal; ``None``
    # means "no standing intent" (an explicit ``publish_artifact=True`` still
    # works, defaulting the artifact name to the volume name).
    artifact: Optional[VolumeArtifact] = None
    # The artifact version THIS seal was published as, or ``None`` if this
    # seal isn't in the registry. Set by an imperative publish
    # (``publish_artifact=True``) or stamped by the type transformer when the
    # value rides the declarative returned-as-output path. Guards against
    # double registration (an already-published value returned from a task is
    # not re-declared) and lets consumers map a value back to its registry
    # entry.
    published_artifact_version: Optional[str] = None
    # Rolling lineage pointer for the registry: the most recently PUBLISHED
    # artifact version among this value's ancestors (name + version — the name
    # matters when a fork rebranded the stream, making the parent edge
    # cross-name). Set when a seal publishes, inherited unchanged otherwise,
    # so the next published seal's ``parent_artifacts`` edge points at the
    # last version actually in the registry — unpublished seals in between
    # are simply not in the registry graph, like unpushed git commits (the
    # full-fidelity chain stays walkable via ``parent_produced_by``).
    last_published_artifact_name: Optional[str] = None
    last_published_artifact_version: Optional[str] = None

    model_config = ConfigDict(arbitrary_types_allowed=True)

    # Track active mounts so commit() can wait on the daemon.
    _live_procs: ClassVar[Dict[str, subprocess.Popen]] = {}
    # Original mount options, keyed by mount path, so live fork can remount
    # after a flush-only unmount without changing caller-selected tuning.
    _live_mounts: ClassVar[Dict[str, _MountConfig]] = {}
    # How each live mount reaches the kernel: "fuse" or "nfs". Needed at
    # teardown, because `juicefs umount` only knows how to unmount its own FUSE
    # mount — an NFS mount is taken down by signalling the server that owns it,
    # which is also what flushes its pooled handles.
    _live_transports: ClassVar[Dict[str, str]] = {}
    # mount_path -> the loopback credential endpoint serving that mount's
    # daemon. Keyed per mount because each one holds a differently scoped
    # session; stopped when the mount goes, including on a failed mount.
    _live_cred_servers: ClassVar[Dict[str, object]] = {}
    # Track in-process metadata-store handles (``None`` for an embedded
    # store), keyed by meta_dir.
    _live_handles: ClassVar[Dict[str, Optional[_MetadataStoreHandle]]] = {}
    # Per-mount performance reporters (see _volreport). Present only when
    # reporting is enabled; sealing points flush and drop them.
    _live_reports: ClassVar[Dict[str, object]] = {}
    # meta_dirs that currently have a live engine + daemon. Used by fork()
    # to decide whether to use the live flush-and-upload path or the cold
    # File.copy_to path. Populated by mount(), cleared by commit().
    _live_meta: ClassVar[Set[str]] = set()
    # One lock per metadata store, taken by every lifecycle entry point via
    # ``@_lifecycle_serialized``. Never handed out — see that decorator.
    _lifecycle_locks: ClassVar[Dict[str, asyncio.Lock]] = {}

    @classmethod
    def _lifecycle_lock(cls, meta_dir: str) -> asyncio.Lock:
        return cls._lifecycle_locks.setdefault(meta_dir, asyncio.Lock())

    # Slice domain claimed for the writable session at each meta_dir, so the
    # session can retire its domain (GC ledger) when it ends. Populated by
    # mount() when a claim succeeds, popped by _retire_slice_domain().
    _live_domains: ClassVar[Dict[str, int]] = {}
    # Local directories a mount created for itself — the per-volume default
    # cache and metadata dirs, never a caller's explicit path or the
    # node-shared cache — keyed by meta_dir. A terminal teardown deletes them:
    # the cache once the mount is gone and nothing is left staged in it, the
    # metadata dir once the sealed version is published. Without this a task
    # that mounts many volumes (or many forks) keeps every cache until the pod
    # dies, each within its own size cap but summing without bound — enough to
    # get a pod evicted for ephemeral storage.
    _owned_cache_dirs: ClassVar[Dict[str, str]] = {}
    _owned_meta_dirs: ClassVar[Dict[str, str]] = {}
    # Broker channels leased per actual mount path (broker mode only):
    # (channel_volume_root, BrokerChannel). Released on quiesce/failure.
    _live_channels: ClassVar[Dict[str, tuple]] = {}
    # Serializes mount() against itself: the _live_* registries above are
    # only consistent under this lock — two concurrent mounts (or a task
    # retry racing a half-dead predecessor in a reused executor process)
    # would interleave their bookkeeping, overwrite each other's entries,
    # and leak the losing daemon as an untracked zombie writer.
    _mount_lifecycle_lock: ClassVar[asyncio.Lock] = asyncio.Lock()
    # Block mode: the handle whose ext4 filesystem each requested mount path
    # (the directory entry it names, see _block.without_following) currently
    # exposes. The FUSE mount under a block volume lives at a private
    # per-name path, so the live-client checks keyed by mount path never see
    # two block volumes asked for the same path; without this the second one
    # repointed the path at its own filesystem while the first still
    # returned it. Claimed under _mount_lifecycle_lock, released when the
    # handle detaches.
    _live_block_targets: ClassVar[Dict[str, "Volume"]] = {}

    # Per-instance: where THIS Volume was last mounted by mount(), so the
    # type transformer can auto-commit on task return without the caller
    # having to remember which (mount_path, meta_dir) pair to pass. Set
    # by mount(), cleared by commit(). Not serialized — fresh Volumes
    # from the wire deserialize with these as None.
    _active_mount_path: Optional[str] = PrivateAttr(default=None)
    # Live block-mode attachment (see _internal/_block.py), or None.
    _block_attached: Optional["_block.BlockAttachment"] = PrivateAttr(default=None)
    # A timed-out/cancelled caller cannot cancel a detach running on a thread.
    _block_detach_pending: bool = PrivateAttr(default=False)
    _block_detach_task: Optional[asyncio.Task] = PrivateAttr(default=None)
    # This handle's key in _live_block_targets while it holds one.
    _block_target_key: Optional[str] = PrivateAttr(default=None)
    # Set by BlockVolume.commit(freeze=True) for the next keep-alive commit only.
    _block_freeze_next_commit: bool = PrivateAttr(default=False)
    # Why the slice-domain claim failed, so the badger hard-fail downstream can
    # explain the cause instead of only naming the symptom.
    _domain_claim_error: Optional[BaseException] = PrivateAttr(default=None)
    # Delta commits (see _internal/_juicefs/_chain.py): the chain the mounted
    # store was restored from -- extended by each published commit -- and the
    # chain plus read timestamp of a checkpoint written but not yet published.
    _index_chain: "Optional[_chain.Chain]" = PrivateAttr(default=None)
    _pending_chain_commit: "Optional[tuple]" = PrivateAttr(default=None)
    _active_meta_dir: Optional[str] = PrivateAttr(default=None)
    # The broker channel dir whose MAIN channel the last failed mount attempt
    # held (mount() retries once on a runtime channel).
    _failed_on_main_channel: Optional[str] = PrivateAttr(default=None)

    def _store_type(self) -> str:
        if self.metadata_store_type is None:
            raise VolumeStoreTypeNotSet(
                "Volume.metadata_store_type is not set. Create the Volume via Volume.new()/Volume.empty(), "
                "which bake in a concrete store type.",
            )
        return self.metadata_store_type

    def _backend(self) -> _VolumeBackend:
        return _VOLUME_BACKENDS["juicefs"]

    def _start_report(self, mount_path: str) -> None:
        """Begin sampling this mount for the performance report, if enabled.

        Best-effort throughout: a report must never be able to fail a mount.
        """
        if not _report_enabled(self.report):
            return
        try:
            from ._internal._volreport import VolumeReporter

            live = type(self)._live_channels

            def _health() -> Optional[list]:
                # Resolved per call: the lease is recorded just after the mount
                # starts, and a report must work whether or not this pod uses
                # the broker (no lease → no health line, nothing else changes).
                lease = live.get(mount_path)
                if lease is None:
                    return None
                return _broker.query_health(lease[0], lease[1].subpath)

            r = VolumeReporter(mount_path, self.name or "volume", health_probe=_health)
            r.start()
            type(self)._live_reports[mount_path] = r
        except Exception as e:
            _logger.debug("[Volume.report] could not start: %s", e)

    def _seal_report(self, mount_path: Optional[str], label: str, *, stop: bool) -> None:
        """Mark a seal point and publish the report tab.

        ``stop`` distinguishes a mid-task checkpoint (commit keeps sampling)
        from a terminal seal (finalize, where the mount is going away).
        """
        r = type(self)._live_reports.get(mount_path or "")
        if r is None:
            return
        try:
            r.mark(label)
            r.flush()
            if stop:
                r.stop()
                type(self)._live_reports.pop(mount_path or "", None)
        except Exception as e:
            _logger.debug("[Volume.report] flush at %s failed: %s", label, e)

    @classmethod
    def empty(
        cls,
        name: str,
        bucket: Optional[str] = None,
        *,
        storage: Optional[StorageBackend] = None,
        region: Optional[str] = None,
        endpoint: Optional[str] = None,
        metadata_store_type: Optional[str] = None,
        metadata_prefix: Optional[str] = None,
    ) -> "Volume":
        """Declare a brand-new volume. The first ``mount()`` call will
        bootstrap the namespace (the underlying client refuses to format
        over a non-empty bucket prefix).

        If ``bucket`` is omitted, it is derived from the currently active
        task context as ``{raw_data_root}/{project}/{domain}/volumes`` —
        following Flyte's own layout for offloaded data. Must be called
        from inside a task in that case.

        Regardless of store type, *mounting* the returned Volume needs a
        FUSE-capable image and pod — the ``fuse3`` apt package and
        ``flyte.PodTemplate().allow_fuse()`` — see :meth:`mount` for the full
        runtime requirements.

        The namespace lives in an embedded BadgerDB directory, published as a
        store archive. It needs the forked client binary (checkpoint verbs and
        ``--slice-domain``), which ``flyteplugins-union`` bundles, and a
        writable mount needs a claimed writer-session domain (the default
        domain-claim path provides one). ``metadata_store_type`` is accepted for
        compatibility and must be one of ``METADATA_STORE_TYPES``.

        ``storage`` is the JuiceFS object-store backend. When omitted it is
        inferred from the bucket URI scheme (``s3://`` → ``s3``, ``gs://`` →
        ``gs``, ``abfs(s)://`` → ``wasb``), so a GCS/Azure bucket — including
        the default one derived from ``raw_data_path`` — gets the right
        backend without the caller spelling it out.

        ``metadata_prefix`` is where this volume's new versions (their index and
        metadata objects) are written. Leave it unset inside a task (the
        action's output path is used); outside one -- an app, a sidecar, a
        script -- it defaults to ``$UNION_VOLUME_METADATA_PREFIX`` and then to
        ``<bucket>/versions``, so a Volume works anywhere with no task context.

        ``region`` pins the object-store region onto the Volume (S3 only —
        it forms the endpoint host). When omitted it's derived from the ambient
        ``AWS_REGION`` / ``AWS_DEFAULT_REGION`` at mount time; pass it to make
        the Volume self-describing so a cross-region remount doesn't depend on
        the consumer's env.
        """
        if bucket is None:
            bucket = _default_bucket()
        if storage is None:
            storage = _infer_storage(bucket)
        if endpoint is None and storage == "s3":
            # Pin the S3-compatible endpoint the task pod was given onto the
            # Volume, so every later mount -- other pods, other runs -- talks to
            # the store the data actually lives in rather than to AWS.
            endpoint = _default_s3_endpoint()
        if region is None and endpoint:
            # A store that insists on its own region string (R2: ``auto``) gets
            # it pinned too, so nothing downstream falls back to an AWS default.
            region = compat_region_default(endpoint)
        return cls(
            name=name,
            bucket=bucket,
            storage=storage,
            region=region,
            endpoint=endpoint,
            index=None,
            metadata_store_type=get_metadata_store(metadata_store_type or BADGER).name,
            metadata_prefix=metadata_prefix,
            # The first mount formats the volume under this name, and every
            # fork copies that format forward, so this is where the chunk
            # prefix is decided for the whole family. Recorded here rather than
            # at format time because it is already known, and a Volume that is
            # serialized before it is ever mounted should still describe where
            # its bytes will be.
            chunk_prefix=name,
        )

    @classmethod
    def new(
        cls,
        name: Optional[str] = None,
        bucket: Optional[str] = None,
        *,
        storage: Optional[StorageBackend] = None,
        region: Optional[str] = None,
        endpoint: Optional[str] = None,
        metadata_store_type: Optional[str] = None,
        artifact: Union[bool, str, "ArtifactMetadata", "VolumeArtifact", None] = None,
        metadata_prefix: Optional[str] = None,
    ) -> "RWVolume":
        """PRD §Lifecycle: create a fresh empty :class:`RWVolume`.

        Equivalent in mechanics to :meth:`empty`, but:

        * ``name`` is optional (auto-generated when omitted, matching the
          PRD's ``flyte.Volume.new(name=None)`` signature).
        * Returns the strictly-typed :class:`RWVolume` rather than the
          generic :class:`Volume`, so mypy / pyright can enforce a
          task's RO/RW contract at the signature boundary.

        Prefer :meth:`new` in new code; :meth:`empty` is retained for
        existing callers that already declare ``-> Volume``.

        Creating the handle does no I/O; the first :meth:`mount` formats the
        namespace and needs a FUSE-capable image + pod (``fuse3`` and
        ``allow_fuse()`` — see :meth:`mount`).

        ``artifact`` declares the volume's artifact-registry identity (see
        :class:`VolumeArtifact` for what identity does and doesn't control):

        * ``True`` — publish under the volume's own ``name``;
        * a string — publish under that artifact name;
        * a ``flyte.artifacts.Metadata`` (or :class:`VolumeArtifact`) — full
          identity: name, description, attrs;
        * ``None`` (default) — no standing identity.
        """
        from flyteplugins.union.io._rw_volume import RWVolume

        if name is None:
            import uuid

            name = f"vol-{uuid.uuid4().hex[:8]}"
        base = cls.empty(
            name,
            bucket,
            storage=storage,
            region=region,
            endpoint=endpoint,
            metadata_store_type=metadata_store_type,
            metadata_prefix=metadata_prefix,
        )
        intent = _normalize_artifact_intent(artifact, volume_name=name)
        if intent is not None:
            base = base.model_copy(update={"artifact": intent})
        return _coerce_class(base, RWVolume)

    async def _claim_slice_domain(self, backend: _VolumeBackend) -> Optional[int]:
        """Claim a unique writer-session domain for this mount, or ``None``.

        ``None`` means "mount with legacy counter-offset collision avoidance
        only": the client binary predates ``--slice-domain``, or the claim
        failed (bucket unreachable for the marker write, etc.) — never fail
        the mount for it while the fork rolls out; the legacy offset still
        applies. Labels embed the action (when in a task) plus a random
        suffix, so every session — including retries of the same action —
        claims a fresh domain and a zombie predecessor can never share our
        key space.
        """
        if not backend.supports_slice_domain():
            return None
        ref = _current_action_ref()
        if ref is not None and ref.run_name:
            base = f"{ref.run_name}.{ref.name}"
        elif ref is not None:
            base = ref.name
        else:
            base = self.name
        label = f"{base}.{uuid.uuid4().hex[:8]}"
        try:
            store = _domains.store_for_bucket(self.bucket, self.region, self.endpoint)
            claim = await _domains.claim_domain(
                store, volume_name=self.name, label=label, claimed_by=ref.locator if ref else None
            )
        except Exception as e:
            _logger.warning(
                "[Volume.mount] could not claim a slice domain (%s)%s; mounting with "
                "legacy counter-offset collision avoidance only",
                e,
                _no_credentials_hint(e),
            )
            self._domain_claim_error = e
            return None
        _logger.info("[Volume.mount] claimed slice domain %d (label %s)", claim.domain, claim.label)
        return claim.domain

    async def _retire_slice_domain(self, meta_dir: str, *, reason: str) -> None:
        """Mark this session's claimed domain closed in the bucket's GC
        ledger. Best-effort: on failure the reaper's zombie TTL closes the
        domain later — reclamation is delayed, nothing breaks.
        """
        domain = type(self)._live_domains.pop(meta_dir, None)
        if domain is None:
            return
        try:
            store = _domains.store_for_bucket(self.bucket, self.region, self.endpoint)
            await _domains.retire_domain(store, volume_name=self.name, domain=domain, reason=reason)
            _logger.info("[Volume] retired slice domain %d (%s)", domain, reason)
        except Exception as e:
            _logger.warning(
                "[Volume] could not retire slice domain %d (%s); the GC reaper's zombie TTL will close it",
                domain,
                e,
            )

    @_lifecycle_serialized
    async def mount(
        self,
        *,
        mount_path: Optional[str] = None,
        meta_dir: Optional[str] = None,
        cache_dir: Optional[str] = None,
        timeout: float = 120.0,
        writeback: bool = True,
        upload_delay: Optional[str] = None,
        max_uploads: int = 50,
        attr_cache: float = 60.0,
        entry_cache: float = 60.0,
        dir_entry_cache: float = 60.0,
        read_only: bool = False,
        shared_node_cache: Optional[bool] = None,
        cache_size_mb: Optional[int] = None,
        passthrough: Optional[bool] = None,
        enable_xattr: bool = False,
        transport: str = "auto",
        credentials: str = "auto",
        log_path: Optional[str] = None,
        # What to do when ``meta_dir`` already holds a metadata store.
        # ``"replace"`` restores the published index over it, which is what a
        # task wants: the store is a cache of a version the object store owns.
        # ``"keep"`` mounts what is there instead, which is what a laptop
        # working copy wants, because the store may hold the only copy of work
        # that was never sealed.
        #
        # The caller passes a CONSTANT. It does not compute whether the local
        # store is trustworthy -- the presence of the directory is the whole
        # answer. An earlier design made the caller decide, and a decision that
        # was stale, or wrong, or failed in the destructive direction took the
        # user's only copy of their work with it.
        on_existing_index: str = "replace",
    ) -> Path:
        """Format (if fresh) and mount the volume at ``mount_path`` in this
        process, and return the resolved mount point as a :class:`~pathlib.Path`
        (also available afterwards via the :attr:`mount_path` property).

        Call once near the top of a task body before reading or writing under
        ``mount_path``.

        ``shared_node_cache`` selects the chunk cache shared by every pod on the
        node, which the pod template exposes as ``$UNION_VOLUME_SHARED_NODE_CACHE_DIR``
        (see :func:`allow_volumes`). Every pod on the node mounting this volume
        family then fetches each chunk from object storage once per *node*
        rather than once per pod. The default ``None`` uses it **automatically
        whenever it is present and the mount is read-only** -- a pod that never
        heard of the flag still benefits, and still contributes chunks. ``True``
        requires it (an error if the pod has none, or if the mount is writable);
        ``False`` never uses it. Writable mounts always get a per-pod cache: the
        writeback staging queue lives inside the cache directory and is
        per-writer. Clients sharing a directory each run their own eviction
        against their own budget, so they can evict one another; the hit rate
        depends on what else is mounted on that node.

        ``cache_size_mb`` caps the on-disk chunk cache for *this* mount. When
        omitted, a mount whose cache lives on the volume that
        ``allow_volumes(cache_size=...)`` attached takes 90% of that volume's
        size -- **per mount**: two volumes mounted in one task each get the full
        budget, so a task that mounts several must split it here, or size the
        volume for the sum, or kubelet evicts the pod for exceeding the
        emptyDir. The default cache anywhere else is on the container's
        writable layer, which counts against the pod's ephemeral-storage limit
        while the client's free-space guard reads the node's disk; there the
        mount leases a budget from the limit :func:`allow_volumes` publishes:
        half of the ephemeral share not already leased by other mounts (the
        share is half the limit), at least 1 GiB, returned at unmount. So a
        30 GiB pod's first mount gets 7.5 GiB and the next 3.75 GiB. An explicit
        ``cache_dir`` and the node cache are left on the client's own default
        and its free-space guard.

        **Runtime requirements** (both needed, or the mount fails):

        * **Image** — the ``fuse3`` apt package. JuiceFS execs the
          ``fusermount3`` userspace helper to mount; the default minimal images
          don't ship it, so the mount client exits immediately with
          ``fuse: fuse is not installed``. Add it with
          ``flyte.Image...with_apt_packages("fuse3")``.
        * **Pod** — ``pod_template=flyte.PodTemplate().allow_fuse()`` on the
          :class:`flyte.TaskEnvironment`, which grants the ``/dev/fuse`` device
          and the capability an unprivileged mount needs (the cluster must run a
          FUSE device plugin; the Union data plane ships one).

        The mount point, ``meta_dir`` and ``cache_dir`` must also be writable by
        the task user; the name-keyed defaults live under ``$HOME``, which the
        default image owns.

        ``passthrough`` selects the FUSE passthrough fast-write path: ``None``
        (default) means on for writable mounts unless ``UNION_JUICEFS_PASSTHROUGH=0``
        is set; ``True``/``False`` force it. Read-only mounts never use it.
        ``enable_xattr`` turns on extended attributes for the mount (off by
        JuiceFS default). Both matter when the volume is used as an overlayfs
        layer (for example as a container snapshotter's root): overlayfs needs
        ``trusted.overlay.*`` xattrs, and the kernel refuses a passthrough FUSE
        superblock as a layer ("maximum fs stacking depth exceeded"), so such
        a mount needs ``enable_xattr=True, passthrough=False``.

        When ``writeback=True`` (default), writes land in the local cache
        directory first and are uploaded asynchronously in the background.
        This decouples write latency from object-store round-trips. The
        pending upload queue is drained on ``commit()``; if the pod dies
        before commit, in-flight chunks are lost — but that's fine because
        the Volume itself is never published in that case.

        ``upload_delay`` (e.g. ``"1h"``, ``"30m"``, ``"5s"``) defers uploads
        by the given duration. Useful for write-scratchy workloads — files
        that are written and then overwritten / deleted within the delay
        window are never uploaded at all. Default (``None``) is no extra
        delay; the background uploader starts as soon as a chunk is written.
        Has no effect without ``writeback=True``.

        ``max_uploads`` caps concurrent S3 PUTs (default 50; underlying
        client default is 20). Bumping helps write-burst phases when the
        chunks are small enough that 20 streams can't saturate the link.

        ``attr_cache`` / ``entry_cache`` / ``dir_entry_cache`` are kernel-side
        TTLs in seconds for file attributes, name-to-inode lookups, and
        directory listings respectively. Defaults are ``60.0`` for all three,
        which collapses stat / getattr / lookup storms by an order of
        magnitude on directory-heavy workloads (Go toolchain, package
        managers, codegen). This is safe because a Volume is single-writer
        for the duration of its mount — no external mutator is supported by
        this mechanism. Concurrent-writer scenarios will be opt-in via a
        separate API when added.

        Periodic checkpointing and crash recovery are intentionally *not* part
        of this method. Callers that want a keep-alive loop drive it themselves
        with :meth:`RWVolume.commit` on whatever cadence they choose, and own
        any resume-from-checkpoint policy at the usage layer.
        """
        if self.block_size is not None and read_only:
            raise VolumeMountError(
                f"volume {self.name!r} is a block-mode volume; it mounts read-write only. Fork it and mount the fork."
            )
        async with type(self)._mount_lifecycle_lock:
            block_target: Optional[str] = None
            if self.block_size is not None:
                # Chosen and claimed under the lock, so two mounts racing for
                # one path (forks inheriting it under asyncio.gather) see each
                # other. The caller's path is for the ext4 filesystem, so the
                # FUSE mount holding its image goes to a private path instead.
                block_target = self._claim_block_target(mount_path)
                mount_path = self._block_image_mount_path()
            elif mount_path is not None:
                # One spelling, as for a block target, so the ownership guards
                # and the link or mountpoint name the same entry.
                mount_path = _block.normalize_target(os.fspath(mount_path))
            mount_kwargs = {
                "mount_path": mount_path,
                "meta_dir": meta_dir,
                "cache_dir": cache_dir,
                "timeout": timeout,
                "writeback": writeback,
                "upload_delay": upload_delay,
                "max_uploads": max_uploads,
                "attr_cache": attr_cache,
                "entry_cache": entry_cache,
                "dir_entry_cache": dir_entry_cache,
                "read_only": read_only,
                "shared_node_cache": shared_node_cache,
                "cache_size_mb": cache_size_mb,
                "passthrough": passthrough,
                "enable_xattr": enable_xattr,
                "transport": transport,
                "credentials": credentials,
                "log_path": log_path,
                "on_existing_index": on_existing_index,
            }
            self._failed_on_main_channel = None
            try:
                try:
                    fuse_path = await self._mount_impl(**mount_kwargs)
                except Exception:
                    # The pod's main broker channel serves ONE client for the
                    # pod's whole life, and "already served" is only known to the
                    # process that served it. A restarted container of the same
                    # pod (a native sidecar, or a sandbox the kubelet recreated)
                    # tries it again, cannot adopt it, and the client falls back to
                    # fusermount, which an unprivileged pod cannot run: the mount
                    # fails, every time, until the pod goes (demo image builder,
                    # 2026-10-06). One retry on a runtime channel, which the broker
                    # creates fresh, is what a new process needs.
                    chan = self._failed_on_main_channel
                    if chan is None:
                        raise
                    _logger.warning(
                        "[Volume.mount] could not adopt the pod's main broker channel (already served by an "
                        "earlier container of this pod?); retrying on a runtime channel"
                    )
                    _broker.mark_main_dead(chan)
                    self._failed_on_main_channel = None
                    fuse_path = await self._mount_impl(**mount_kwargs)
                if self.block_size is None:
                    return fuse_path
                try:
                    self._block_attached = await run_sync_in_thread(
                        _block.attach, str(fuse_path), self.block_size, block_target
                    )
                    _block.start_early_trim(self._block_attached)
                except BaseException:
                    # The filesystem is mounted and its client running; a failed
                    # attach must not leave them behind for nobody to tear down.
                    await self.abandon()
                    raise
            except BaseException:
                self._release_block_target()
                raise
            assert block_target is not None
            # The next commit or fork records it, so its forks default to it.
            self.block_mount_path = _block.normalize_target(block_target)
            return Path(block_target)

    async def _mount_impl(
        self,
        *,
        mount_path: Optional[str],
        meta_dir: Optional[str],
        cache_dir: Optional[str],
        timeout: float,
        writeback: bool,
        upload_delay: Optional[str],
        max_uploads: int,
        attr_cache: float,
        entry_cache: float,
        dir_entry_cache: float,
        read_only: bool,
        shared_node_cache: Optional[bool] = None,
        cache_size_mb: Optional[int] = None,
        passthrough: Optional[bool] = None,
        enable_xattr: bool = False,
        transport: str = "auto",
        credentials: str = "auto",
        log_path: Optional[str] = None,
        on_existing_index: str = "replace",
    ) -> Path:
        # Resolve unset paths to this volume's name-keyed defaults so two
        # volumes mounted in one task don't collide (esp. meta_dir). mount()
        # returns the resolved mount_path, so callers needn't spell it out.
        explicit_meta_dir, explicit_cache_dir = meta_dir is not None, cache_dir is not None
        mount_path = mount_path if mount_path is not None else self._default_mount_path()
        meta_dir = meta_dir if meta_dir is not None else self._default_meta_dir()
        cache_dir = self._resolve_cache_dir(cache_dir, shared_node_cache=shared_node_cache, read_only=read_only)
        cache_mode = self._cache_mode_for(cache_dir)
        if cache_size_mb is None:
            # The published budget describes the emptyDir allow_volumes()
            # attached; it means nothing for a cache that lives elsewhere.
            cache_size_mb = self._default_cache_size_mb(cache_dir)
        if cache_size_mb is None and not explicit_cache_dir:
            # The default cache on the container's writable layer: lease a share
            # of the pod's ephemeral-storage limit (returned at unmount). An
            # explicit cache_dir may be a PVC or another device; it is the
            # caller's to size.
            cache_size_mb = _lease_ephemeral_cache_budget(meta_dir, cache_dir)

        # Best-effort: ensure /etc/mtab exists so the eventual unmount
        # (fusermount, which JuiceFS shells out to) can run cleanly. A no-op
        # when /etc isn't writable — the unmount-time fallback backstops that.
        _ensure_etc_mtab()
        backend = self._backend()
        store = backend.store(self._store_type())
        await self._guard_mount_lifecycle(
            backend=backend, store=store, mount_path=mount_path, meta_dir=meta_dir, timeout=timeout
        )
        if on_existing_index not in ("replace", "keep"):
            raise ValueError(f"on_existing_index must be 'replace' or 'keep', not {on_existing_index!r}")
        meta = Path(meta_dir)
        # Asked BEFORE the mkdir below, which would otherwise make every
        # directory look like it already held a store.
        presence = _store_presence(meta_dir)
        if presence == "unknown" and on_existing_index == "keep":
            # Cannot tell whether a store is there, and "keep" exists to
            # protect one that is. Materializing would replace whatever is in
            # that directory, so refuse instead of guessing -- being unable to
            # look is not evidence that there is nothing to lose.
            raise VolumeMountError(
                f"cannot determine whether {meta_dir} already holds a metadata store, so this mount "
                "will not risk replacing one. Fix the permissions on that directory, or discard the "
                "local copy explicitly."
            )
        store_already_here = presence == "present"
        meta.mkdir(parents=True, exist_ok=True)
        Path(cache_dir).mkdir(parents=True, exist_ok=True)
        Path(mount_path).mkdir(parents=True, exist_ok=True)

        index = self.index

        if index is not None and on_existing_index == "keep" and store_already_here:
            # The store that is here IS the authority. Do neither of the two
            # things a fresh mount would: no format (that initialises an empty
            # volume) and no restore (which replaces the directory wholesale --
            # by design, since neither archive form merges into an existing
            # one). The client opens what is on disk.
            #
            # This is the difference between a cache and a working copy: the
            # bytes survive a reboot, and the index that names them has to
            # survive with them or they are unreachable.
            _logger.info(
                "[Volume.mount] keeping the metadata store already at %s (published index %s not restored)",
                meta_dir,
                index.path,
            )
        elif index is not None:
            local = _local_index_for(index.path, self.index_bytes)
            if local is not None:
                # This process uploaded exactly these bytes (fork/commit just
                # before this mount): no need to fetch them back.
                _logger.info("[Volume.mount] reusing the local copy of index %s", index.path)
                snapshot_path = local
            else:
                _logger.info("[Volume.mount] downloading index %s", index.path)
                with tempfile.NamedTemporaryFile(
                    prefix="vol-mount-", suffix="-" + store.published_filename(), delete=False
                ) as tmp:
                    snapshot_path = tmp.name
                t_dl = time.monotonic()
                await _download_index(index, snapshot_path)
                _logger.info("[Volume.mount] index downloaded in %.2fs", time.monotonic() - t_dl)
            t_mat = time.monotonic()
            # Build into a sibling and rename into place. A restore that dies
            # half-way must not leave a directory that the next mount mistakes
            # for a complete store -- under "keep" that store would be adopted
            # as the authority, and under "replace" a pod would serve a
            # truncated index. rename(2) within a directory is atomic, so
            # meta_dir either holds the old store or the whole new one.
            staging = _staging_sibling(meta_dir)
            shutil.rmtree(staging, ignore_errors=True)
            os.makedirs(staging, exist_ok=True)
            try:
                if store.name == "badger" and _chain.is_chain_manifest(snapshot_path):
                    chain = _chain.read_chain(snapshot_path)
                    await self._materialize_chain(chain, backend=backend, store=store, meta_dir=staging)
                    self._index_chain = chain
                else:
                    if store.name == "badger":
                        # A plain archive: a chain of one, of unknown age (so the
                        # first delta-enabled commit on it writes a full base).
                        size = self.index_bytes if self.index_bytes is not None else os.path.getsize(snapshot_path)
                        self._index_chain = _chain.Chain(_chain.ChainPart(index.path, size))
                    await run_sync_in_thread(store.materialize, snapshot_path, staging)
                _publish_dir(staging, meta_dir)
            except BaseException:
                shutil.rmtree(staging, ignore_errors=True)
                raise
            _logger.info("[Volume.mount] index materialized in %.2fs (store=%s)", time.monotonic() - t_mat, store.name)
            if local is None:
                try:
                    os.unlink(snapshot_path)
                except OSError:
                    pass

        handle: Optional[_MetadataStoreHandle] = None
        # Bound before the try: the failure-cleanup path below references
        # them regardless of how far the mount got.
        requested_path: Optional[str] = None
        broker_lease: Optional[tuple] = None
        cred_server = None
        try:
            handle = await store.start(meta_dir)
            type(self)._live_handles[meta_dir] = handle

            meta_url = store.meta_url(meta_dir, handle)
            client_bucket = _client_bucket_uri(self.bucket, self.storage, self.region, self.endpoint)
            if index is None:
                _logger.info(
                    "[Volume.mount] formatting fresh volume name=%s bucket=%s storage=%s",
                    self.name,
                    client_bucket,
                    self.storage,
                )
                await backend.format(
                    storage=self.storage,
                    bucket=client_bucket,
                    meta_url=meta_url,
                    name=self.name,
                    # Azure: pass the storage account as --access-key so JuiceFS'
                    # Workload/Managed Identity path can build the blob endpoint.
                    # None for S3/GCS (creds come from the ambient env / ADC).
                    access_key=_azure_account(self.bucket),
                    region=self.region,
                )
            else:
                # Reconcile the metadata's baked-in bucket with the volume
                # record. ``format --bucket`` runs only at creation, and every
                # fork/checkpoint copies ``Format.Bucket`` forward — so without
                # this, repointing a family at a new bucket (bucket migration,
                # region move) means editing every branch's metadata by hand,
                # forever, including any historical checkpoint later restored.
                # Metadata-only and a no-op when the bucket already matches;
                # it rewrites the *local materialized copy*, so read-only
                # mounts of published versions are unaffected upstream. The
                # record is authoritative: flip it only after the chunk
                # objects exist at the new location.
                await backend.config_bucket(
                    meta_url=meta_url,
                    bucket=client_bucket,
                    access_key=_azure_account(self.bucket),
                )

            # Broker mode: the pod carries a premounted FUSE channel volume;
            # the client adopts it (fd handoff) instead of mounting — no
            # privileges needed. The caller's mount_path becomes a symlink to
            # the channel. Absent a channel volume, the legacy privileged
            # mount path runs unchanged.
            chan = _broker.channel_dir()
            if chan is not None:
                ch = await run_sync_in_thread(_broker.acquire_channel, chan)
                broker_lease = (chan, ch)
                requested_path, mount_path = mount_path, ch.mount_dir
                self._requested_mount_path = requested_path
                _logger.info(
                    "[Volume.mount] broker mode: adopting channel %s (requested path %s)",
                    ch.mount_dir,
                    requested_path,
                )

            # Writable sessions get their own slice-ID domain so their object
            # keys can never collide with any other branch sharing the bucket
            # (no-op until the client binary supports --slice-domain).
            slice_domain = None if read_only else await self._claim_slice_domain(backend)
            if slice_domain is None and not read_only and self.metadata_store_type == "badger":
                # The badger store skips the legacy counter-bump defense (its
                # artifact is a backup stream with no offline counter editor),
                # so a writable badger mount without a claimed domain would
                # have NO chunk-key collision protection. Refuse rather than
                # degrade — file-shaped stores degrade because the bump still
                # covers them; badger has nothing to fall back to.
                raise VolumeMountError(
                    f"volume {self.name!r} uses the badger metadata store, which requires a "
                    f"writer-session slice domain for every writable mount, but no domain could "
                    f"be claimed (unsupported client binary, or the claim write to the bucket "
                    f"failed — see the warning above). Mount read-only, or fix domain claiming."
                    f"{_no_credentials_hint(self._domain_claim_error)}"
                )
            if slice_domain is not None:
                type(self)._live_domains[meta_dir] = slice_domain
            if self.chunk_branch and not read_only and index is not None:
                await self._enter_chunk_branch(backend, meta_url, slice_domain)
            # Credentials for the DAEMON, which is the process that outlives
            # them. After the metadata store (the chunk prefix is read from it)
            # and before the client, so a credential problem fails the mount
            # with a reason rather than surfacing as an I/O error hours in --
            # and before _MountConfig, which is frozen.
            cred_server = await self._serve_scoped_credentials(
                backend,
                meta_url=meta_url,
                read_only=read_only,
                broker_comm=broker_lease[1].comm_sock if broker_lease else None,
                mode=credentials,
            )
            mount_config = _MountConfig(
                meta_dir=meta_dir,
                cache_dir=cache_dir,
                writeback=writeback,
                upload_delay=upload_delay,
                max_uploads=max_uploads,
                attr_cache=attr_cache,
                entry_cache=entry_cache,
                dir_entry_cache=dir_entry_cache,
                read_only=read_only,
                slice_domain=slice_domain,
                region=self.region,
                cache_size_mb=cache_size_mb,
                cache_mode=cache_mode,
                # Default-on for writable mounts (the unprivileged fast-write
                # path); opt out with UNION_JUICEFS_PASSTHROUGH=0. Never for
                # read-only mounts. Runtimes that can't serve it (kernel <6.9, or
                # non-root without the broker) latch it off after the first EPERM
                # and fall back to the daemon path — so default-on is safe.
                passthrough=_resolve_passthrough(passthrough, read_only=read_only),
                enable_xattr=enable_xattr,
                log_path=log_path,
                broker_comm=broker_lease[1].comm_sock if broker_lease else None,
                broker_socket=os.path.join(broker_lease[0], "ctl", "broker.sock") if broker_lease else None,
                broker_subpath=broker_lease[1].subpath if broker_lease else None,
                credential_env=(
                    {
                        "AWS_CONTAINER_CREDENTIALS_FULL_URI": cred_server.url,
                        "AWS_CONTAINER_AUTHORIZATION_TOKEN": cred_server.token,
                    }
                    if cred_server is not None
                    else None
                ),
            )
            _logger.info(
                "[Volume.mount] mounting at %s (writeback=%s upload_delay=%s "
                "max_uploads=%d attr_cache=%s entry_cache=%s dir_entry_cache=%s)",
                mount_path,
                writeback,
                upload_delay,
                max_uploads,
                attr_cache,
                entry_cache,
                dir_entry_cache,
            )
            # Resolved into a local, not inline in the call: `transport` is
            # still the caller's raw value ("auto" by default) everywhere else
            # in this method, so anything downstream comparing it to "nfs" is
            # silently wrong. That is how the readiness log came to announce "is
            # now a FUSE mount" for a mount that was plainly served over NFS,
            # three lines under a log line that got it right.
            resolved_transport = _resolve_transport(transport, broker_comm=mount_config.broker_comm)
            await self._start_mount(
                mount_path=mount_path,
                config=mount_config,
                meta_url=meta_url,
                timeout=timeout,
                transport=resolved_transport,
            )
            if cred_server is not None:
                type(self)._live_cred_servers[mount_path] = cred_server
            if broker_lease is not None:
                type(self)._live_channels[mount_path] = broker_lease
                if requested_path is not None:
                    await run_sync_in_thread(_broker.symlink_requested_path, requested_path, mount_path)
            type(self)._live_meta.add(meta_dir)
            if not explicit_cache_dir and cache_dir == self._default_cache_dir():
                type(self)._owned_cache_dirs[meta_dir] = cache_dir
            if not explicit_meta_dir:
                type(self)._owned_meta_dirs[meta_dir] = meta_dir
            # Remember where THIS instance is mounted so the type
            # transformer can auto-commit at task-return time.
            self._active_mount_path = mount_path
            self._active_meta_dir = meta_dir
            _logger.info(
                "[Volume.mount] %s is now %s mount",
                mount_path,
                "an NFS" if resolved_transport == "nfs" else "a FUSE",
            )
        except BaseException as e:
            # BaseException, so a Ctrl-C (a CancelledError under asyncio.run)
            # while the client is coming up still stops it and frees its lease.
            type(self)._live_meta.discard(meta_dir)
            _release_ephemeral_cache_budget(meta_dir)
            _stop_cred_server(type(self)._live_cred_servers.pop(mount_path, None) or cred_server)
            failed_proc = type(self)._live_procs.pop(mount_path, None)
            type(self)._live_mounts.pop(mount_path, None)
            popped = type(self)._live_handles.pop(meta_dir, None) or handle
            await store.stop(popped, timeout)
            # If the failure came AFTER the client adopted the channel (e.g.
            # symlink_requested_path raised), the adopter daemon is still alive
            # and holding the channel fd. Terminate it BEFORE releasing the
            # lease, or release_channel would mark the (main) channel reusable
            # under a live client — the next mount re-adopts a channel that
            # already has a server (two clients, one FUSE session).
            if failed_proc is not None:
                try:
                    if not await _stop_adopter_group(failed_proc, timeout=timeout):
                        # Its FUSE server is still on the channel; releasing the
                        # lease would hand a served channel to the next mount.
                        _logger.error(
                            "[Volume.mount] adopter for %s survived SIGTERM after a failed mount; retiring its channel",
                            mount_path,
                        )
                        if broker_lease is not None:
                            type(self)._live_channels.pop(mount_path, None)
                            await run_sync_in_thread(_broker.retire_channel, broker_lease[0], broker_lease[1])
                            broker_lease = None
                except Exception as kill_err:  # best-effort; don't mask the original
                    _logger.warning("[Volume.mount] failed to stop adopter after mount error: %s", kill_err)
            # The session never started; close its claimed domain (if any)
            # so its (empty) lanes don't wait out the reaper's zombie TTL.
            await self._retire_slice_domain(meta_dir, reason="mount-failed")
            lease = type(self)._live_channels.pop(mount_path, None) or broker_lease
            if lease is not None and lease[1].is_main:
                # mount() retries once on a runtime channel (see there).
                self._failed_on_main_channel = lease[0]
            if lease is not None:
                # Reusable only if no client ever adopted it (see release_channel).
                await run_sync_in_thread(
                    functools.partial(_broker.release_channel, served=failed_proc is not None), lease[0], lease[1]
                )
            # _start_mount already raises the right domain error — pass those
            # through. Anything else (store start / format / download failure)
            # surfaces at the mount boundary as a VolumeMountError.
            if isinstance(e, VolumeError) or not isinstance(e, Exception):
                raise
            raise VolumeMountError(
                f"failed to mount volume {self.name!r} at {mount_path}: {e}{_wrong_arch_hint(e)}"
            ) from e

        # Hand the resolved mount point back so callers don't have to repeat (or
        # guess) the path they read/write under — especially when relying on the
        # default ``mount_path``. Same value as the :attr:`mount_path` property.
        return Path(mount_path)

    async def _enter_chunk_branch(self, backend: _VolumeBackend, meta_url: str, slice_domain: Optional[int]) -> None:
        """Make the materialized store write under :attr:`chunk_branch`.

        The boundary is this session's slice domain shifted into place: every
        slice the branch inherited was allocated in a lower domain (domains are
        claimed as a high-water mark over the same ledger, or fenced past the
        source's by :meth:`clone`), and every slice it allocates from now on is
        in this domain or a later one. A no-op once the branch has its name.
        Without layer support in the client, or without a domain, the branch
        keeps writing into the shared namespace as before -- correct, just not
        separated.
        """
        if not backend.supports_chunk_layers():
            _logger.info(
                "[Volume.mount] %s: juicefs binary has no chunk layers; writing to the shared prefix", self.name
            )
            return
        if slice_domain is None:
            _logger.warning(
                "[Volume.mount] %s: no slice domain claimed, so branch %s can't get a chunk prefix of its own; "
                "writing to the shared prefix",
                self.name,
                self.chunk_branch,
            )
            return
        assert self.chunk_branch is not None
        await backend.push_chunk_layer(meta_url, name=self.chunk_branch, below=slice_domain << _SLICE_DOMAIN_SHIFT)

    @property
    def is_block(self) -> bool:
        """Whether this is a block-mode volume (one ext4 image; see
        :class:`BlockVolume`). Carried on every version, so a task receiving
        any Volume can tell: forks of a block volume are block volumes, and
        they mount read-write only."""
        return self.block_size is not None

    @property
    def family(self) -> str:
        """The STORAGE identity: exactly the set of versions whose chunk keys
        are interchangeable.

        This is ``chunk_prefix`` -- JuiceFS's ``Format.Name``, the name the
        volume was *formatted* under, which is where its chunks live relative to
        the bucket root. It is inherited by every fork and commit, because a
        fork copies the metadata index forward and only a fresh volume is
        formatted. That is what makes a local chunk cache warmed on version N
        still valid for N+1, and it is why the cache and the local working copy
        are keyed on this rather than on ``name``, which a fork changes.

        Falls back to ``name`` for a volume old enough to have no recorded
        ``chunk_prefix``. That fallback is not equivalent -- such a volume's
        forks each get their own family and so cannot share a cache -- but it is
        the pre-existing behaviour and better than failing to mount.

        Not the same as ``artifact``, which is the *catalog* identity: optional,
        and the only name a human can type.
        """
        return self.chunk_prefix or self.name

    @property
    def mount_path(self) -> Optional[Path]:
        """Where this handle is currently mounted, or ``None`` if not mounted.

        Set by :meth:`mount` and cleared by the terminal seal
        (:meth:`RWVolume.finalize` / auto-finalize). Use it to locate files
        without re-deriving the path: ``(vol.mount_path / "data.bin")``. For a
        block volume it is the ext4 filesystem's path, the one :meth:`mount`
        returned.
        """
        att = self._block_attached
        if att is not None:
            return Path(att.link or att.path)
        return Path(self._active_mount_path) if self._active_mount_path is not None else None

    @property
    def locator(self) -> Optional[str]:
        """The object-store address of *this* published version, or ``None`` if
        the volume has never been sealed (a fresh :meth:`new` / :meth:`empty`).

        It's the path of this version's metadata object (``produced_by.locator``
        — the JSON value :func:`_publish_metadata` writes), which carries the
        complete Volume: ``index``, ``bucket``, ``metadata_store_type``, stats,
        and lineage. Persist it anywhere (a task output, your own store, a config)
        and recover the exact version later with :meth:`from_locator` — that's
        the across-run handle that doesn't depend on name or live task context.

        Available immediately off a :meth:`RWVolume.commit` / ``finalize`` /
        :meth:`fork` result, since each stamps ``produced_by`` on the version it
        publishes. ``None`` before the first seal — there's no version to point at
        yet.

        Durability note: the address lives under the producing action's output
        path, so it stays resolvable as long as that action's artifacts are
        retained.
        """
        return self.produced_by.locator if self.produced_by is not None else None

    def _artifact_attrs(self, intent: Optional["VolumeArtifact"] = None) -> Dict[str, str]:
        """The ``attrs`` a publish of this sealed value carries: the declared
        intent's user attrs plus ``volume/*`` facts (skipping any not known on
        this value — e.g. stats on a never-sealed handle). User attrs win on
        key collisions; the ``volume/`` namespace keeps collisions unlikely.
        """
        intent = intent if intent is not None else self.artifact
        attrs: Dict[str, str] = dict(intent.attrs) if intent and intent.attrs else {}
        attrs.setdefault("volume/name", self.name)
        if self.locator:
            attrs.setdefault("volume/locator", self.locator)
        if self.used_bytes is not None:
            attrs.setdefault("volume/used_bytes", str(self.used_bytes))
        if self.inode_count is not None:
            attrs.setdefault("volume/inode_count", str(self.inode_count))
        if self.metadata_store_type:
            attrs.setdefault("volume/metadata_store", self.metadata_store_type)
        return attrs

    def _artifact_parent(self, intent_name: str):
        """The ``parents`` edge for publishing a new version off this value:
        the last PUBLISHED ancestor version. A bare version string when it was
        published under the same artifact name (the service inherits the
        child's name for keyless parents); an explicit typed edge when a fork
        rebranded the stream and the edge crosses names. ``None`` at the
        registry root or when the running flyte-sdk predates parent support.

        Two SDK vintages express the cross-name edge differently, and we
        support both because this package pins a range rather than a release:
        newer SDKs take ``ArtifactVersionId`` (the wire type itself), older
        ones took a bespoke ``ArtifactParent``. Try them in that order.
        """
        if not self.last_published_artifact_version:
            return None
        if self.last_published_artifact_name in (None, intent_name):
            return self.last_published_artifact_version
        try:
            from flyte.artifacts import ArtifactKey, ArtifactVersionId

            return ArtifactVersionId(
                key=ArtifactKey(name=self.last_published_artifact_name),
                version=self.last_published_artifact_version,
            )
        except ImportError:
            pass
        try:
            from flyte.artifacts import ArtifactParent
        except ImportError:
            # Older flyte-sdk still: cross-name parents can't be expressed; a
            # bare version would mis-point at a same-name version, so drop the
            # edge rather than publish a wrong one.
            return None
        return ArtifactParent(name=self.last_published_artifact_name, version=self.last_published_artifact_version)

    def get_artifact_metadata(self):
        """Artifact declaration for the declarative (returned-as-output)
        publish path — flyte-sdk's output conversion calls this on every
        top-level task output exposing it and, when it returns metadata, emits
        a ``ProducedArtifact`` on the Outputs envelope; the backend registers
        the artifact atomically with the action record (no RPC from the task).

        Returns ``None`` — no declaration — when this volume carries no
        artifact intent, or when this exact seal is already in the registry
        (it was published imperatively via ``publish_artifact=True``;
        re-declaring it would duplicate the version and emit a self-parent).

        The version is left to the literal's content hash
        (``version_from_content`` — the same identity hash an imperative
        publish defaults to), because for a still-mounted ``RWVolume`` the
        final seal doesn't exist until the transformer auto-finalizes during
        conversion. For that same reason stats attrs reflect this handle's
        last seal (or are absent on a fresh handle) rather than the final one;
        the registered value itself always carries the authoritative numbers.
        """
        if self.artifact is None or self.published_artifact_version is not None:
            return None
        import dataclasses

        from flyte import artifacts as flyte_artifacts

        kwargs: Dict[str, Any] = {
            "name": self.artifact.name,
            "description": self.artifact.description,
            "attrs": self._artifact_attrs(),
            "kind": VOLUME_ARTIFACT_KIND,
        }
        # Feature-detect the lineage/content-version fields so this plugin
        # keeps working against a flyte-sdk that predates them (the
        # declaration then just publishes without a parent edge, with the
        # backend's default version).
        field_names = {f.name for f in dataclasses.fields(flyte_artifacts.Metadata)}
        if "version_from_content" in field_names:
            kwargs["version_from_content"] = True
        parent = self._artifact_parent(self.artifact.name)
        if parent is not None and "parents" in field_names:
            kwargs["parents"] = (parent,)
        return flyte_artifacts.Metadata(**kwargs)

    @classmethod
    async def from_locator(cls, locator: str) -> "ROVolume":
        """Load a previously published volume version by its :attr:`locator`.

        The inverse of :attr:`locator`: download the metadata object at
        ``locator`` (the full serialized Volume value) and reconstruct it as an
        immutable :class:`ROVolume` — ``index``, ``bucket``,
        ``metadata_store_type``, stats and lineage all recovered, so the result
        is mountable read-only (or :meth:`fork`-able to branch + write) without
        any other arguments. This is how you reference a specific volume version
        across runs: stash ``vol.locator`` somewhere, then ``Volume.from_locator``
        it back later.

        Reads only the metadata object; the index and chunks are fetched lazily
        by :meth:`mount`. Needs object-store credentials for ``locator`` but no
        active task context. Raises :class:`VolumeError` if ``locator`` is empty.
        """
        from flyteplugins.union.io._ro_volume import _ro_class_for

        if not locator:
            raise VolumeError(
                "Volume.from_locator requires a non-empty locator (the path returned by `vol.locator` "
                "on a committed volume).",
            )
        import flyte.storage as storage

        chunks = [chunk async for chunk in storage.get_stream(path=locator)]
        raw = b"".join(chunks)
        vol = Volume.model_validate_json(raw)
        return _coerce_class(vol, _ro_class_for(vol))

    # Per-volume default locations — keyed by name so two volumes mounted in
    # one task get disjoint mount/meta/cache paths instead of clobbering each
    # other (see _DEFAULT_MOUNT_ROOT / _DEFAULT_STATE_ROOT).
    def _default_mount_path(self) -> str:
        return os.path.join(_DEFAULT_MOUNT_ROOT, self.name)

    def _default_meta_dir(self) -> str:
        return os.path.join(_DEFAULT_STATE_ROOT, self.name, "meta")

    def _block_default_target(self) -> str:
        """Where a block volume's ext4 filesystem goes when :meth:`mount` gets
        no ``mount_path``: the path recorded by the mount that wrote this
        version (``block_mount_path``), so a fork lands where its source was
        mounted, else this volume's name-keyed default.

        The recorded path is skipped when it is already in use in this pod
        (another fork of the same source, mounted first in the same task):
        two filesystems cannot share it. In use means a live mount in this
        process holds it, or mountinfo shows something mounted there or where
        its symlink points; the path itself is never stat()ed, since a mount
        whose client is gone would hang that."""
        recorded = self.block_mount_path
        if not recorded:
            return self._default_mount_path()
        if self._dead_client_owns_target(recorded):
            # Do not evict the owner here: _claim_block_target needs its FUSE
            # path to verify a same-name retry of the still-mounted ext4.
            return recorded
        if self._block_target_holder(recorded) is not None or _block.target_in_use(recorded):
            fallback = self._default_mount_path()
            _logger.warning(
                "[block] %s, where volume %r was last mounted, is already in use in this pod; mounting at %s "
                "instead, so absolute paths recorded in the filesystem under %s will not resolve. Pass a "
                "mount_path to choose.",
                recorded,
                self.name,
                fallback,
                recorded,
            )
            return fallback
        return recorded

    def _block_target_holder(self, target: str) -> Optional["Volume"]:
        """The other handle whose live block mount holds ``target`` in this
        process, or None.

        Keyed by the directory entry ``target`` names (its parent resolved,
        see :func:`_block.without_following`), so ``/alias/workspace`` with
        ``/alias -> /real`` is held by a mount at ``/real/workspace``.

        A holder keeps the path until it releases it after its detach, so a
        finalize or abandon still detaching holds it too. One whose volume
        client has exited (its task died without a teardown, and a retry runs
        in the same process), or that is not mounted at all any more, holds
        nothing; its entry is dropped."""
        cls = type(self)
        key = _block.without_following(target)
        holder = cls._live_block_targets.get(key)
        if holder is None or holder is self:
            return None
        if holder._block_detach_pending:
            return holder
        proc = cls._live_procs.get(holder._active_mount_path) if holder._active_mount_path else None
        if holder._active_mount_path is None or (proc is not None and not _client_alive(proc)):
            cls._live_block_targets.pop(key, None)
            return None
        return holder

    def _live_regular_mount_at(self, target: str) -> Optional[str]:
        """The live volume client serving a regular mount at ``target`` in
        this process, as its ``_live_procs`` key, or None. Behind the broker
        that mount is a symlink at ``target`` to its channel, which is what
        the registry is keyed by. Read from the link, never a stat: a channel
        whose client is gone would hang that."""
        cls = type(self)
        path = _block.without_following(target)
        probes = {path}
        try:
            probes.add(os.path.normpath(os.path.join(os.path.dirname(path), os.readlink(path))))
        except OSError:
            pass
        for mp in probes:
            proc = cls._live_procs.get(mp)
            if proc is not None and _client_alive(proc):
                return mp
        return None

    def _dead_client_owns_target(self, target: str) -> bool:
        """Only a recorded, confirmed-exited client permits stale mount recovery.

        An unknown mount in this namespace may belong to another process;
        mountinfo alone cannot tell us its client died.
        """
        path = _block.without_following(target)
        probes = {_block.normalize_target(target), path}
        try:
            probes.add(os.path.normpath(os.path.join(os.path.dirname(path), os.readlink(path))))
        except OSError as e:
            if e.errno not in (errno.ENOENT, errno.EINVAL):
                raise
        owner = type(self)._live_block_targets.get(path)
        if owner is not None:
            if owner._block_detach_pending:
                return False
            att = owner._block_attached
            if att is not None and owner._active_mount_path is not None and _block.without_following(att.path) in {
                _block.without_following(p) for p in probes
            }:
                probes.add(owner._active_mount_path)
        clients = [type(self)._live_procs[p] for p in probes if p in type(self)._live_procs]
        return bool(clients) and all(not _client_alive(proc) for proc in clients)

    def _claim_block_target(self, mount_path: Optional[Union[str, os.PathLike]]) -> str:
        """Choose where this block volume's ext4 filesystem goes and claim the
        path for this handle until it detaches. Runs under
        ``_mount_lifecycle_lock``. A path a live mount in this process already
        holds is refused: mounting there would repoint the path at this
        volume while the other one still returns it, so its writes would land
        here."""
        live = self._block_attached
        if self._block_detach_pending:
            raise VolumeMountError(f"block volume {self.name!r} still has a detach in progress")
        if live is not None:
            raise VolumeMountError(
                f"block volume {self.name!r} is already mounted at {live.link or live.path} in this process; "
                f"finalize it before mounting it again"
            )
        # Normalized once, so the claim, the attach, the recorded path and
        # what mount() returns all name the same entry.
        target = _block.normalize_target(
            os.fspath(mount_path) if mount_path is not None else self._block_default_target()
        )
        known_dead = self._dead_client_owns_target(target)
        holder = self._block_target_holder(target)
        if holder is not None:
            raise VolumeMountError(
                f"cannot mount block volume {self.name!r} at {target}: volume {holder.name!r} is already "
                f"mounted there in this process. Pass another mount_path, or finalize {holder.name!r} first."
            )
        served = self._live_regular_mount_at(target)
        if served is not None:
            raise VolumeMountError(
                f"cannot mount block volume {self.name!r} at {target}: a live volume client in this process "
                f"serves a mount there ({served}). Pass another mount_path, or commit that volume first."
            )
        if _block.target_in_use(target) and not known_dead:
            raise VolumeMountError(
                f"cannot mount block volume {self.name!r} at {target}: a mount in this namespace already "
                "uses that path and is not owned by a confirmed-dead client in this process"
            )
        key = _block.without_following(target)
        type(self)._live_block_targets[key] = self
        self._block_target_key = key
        return target

    async def _detach_block(self, *, trim: bool = False) -> None:
        if self._block_detach_task is None:
            att = self._block_attached
            if att is None:
                self._release_block_target()
                return
            self._block_attached = None
            self._block_detach_pending = True
            att.sealing.set()

            def detach() -> None:
                if trim:
                    _block.trim(att, "seal")
                _block.detach(att)

            async def finish() -> None:
                try:
                    await run_sync_in_thread(detach)
                except asyncio.CancelledError:
                    # Runtime shutdown can cancel even a shielded task. Its
                    # thread may still run, so fail closed and keep the claim.
                    raise
                except Exception:
                    self._block_attached = att
                    self._block_detach_pending = False
                    self._block_detach_task = None
                    raise
                else:
                    self._block_detach_pending = False
                    self._block_detach_task = None
                    self._release_block_target()

            self._block_detach_task = asyncio.create_task(finish())

            def observe(task) -> None:
                if not task.cancelled() and (error := task.exception()) is not None:
                    _logger.warning("[Volume.detach] %s: %s", self.name, error)

            self._block_detach_task.add_done_callback(observe)
        await asyncio.shield(self._block_detach_task)

    def _remove_requested_mount_link(self, mount_path: str) -> None:
        """Remove only the FUSE link this handle installed, after teardown."""
        requested = getattr(self, "_requested_mount_path", None)
        if requested is None:
            return
        try:
            if os.readlink(requested) == mount_path:
                os.unlink(requested)
        except OSError as e:
            if e.errno not in (errno.ENOENT, errno.EINVAL):
                _logger.warning("[Volume.unmount] could not remove %s: %s", requested, e)
                return
        self._requested_mount_path = None

    def _release_block_target(self) -> None:
        if self._block_detach_pending:
            return
        key, self._block_target_key = self._block_target_key, None
        if key is not None and type(self)._live_block_targets.get(key) is self:
            del type(self)._live_block_targets[key]

    def _block_image_mount_path(self) -> str:
        """Where a block volume's FUSE mount goes, the one holding its image
        file. Private, because the caller's mount path is for the ext4
        filesystem inside the image."""
        return os.path.join(_DEFAULT_STATE_ROOT, self.name, "image")

    def _default_log_path(self) -> str:
        """Where a local mount's client log goes, beside the volume's other local state."""
        return os.path.join(_DEFAULT_STATE_ROOT, self.name, "client.log")

    def _default_cache_size_mb(self, cache_dir: str) -> Optional[int]:
        """Cache budget in MiB for a mount whose cache is on the volume
        ``allow_volumes(cache_size=...)`` attached; ``None`` otherwise.

        ``None`` leaves the client on its own default (100 GiB) plus its
        free-space guard, which is right everywhere except on that emptyDir:
        there ``statfs`` reports the node's disk, not the ``sizeLimit``, so the
        client cannot see the limit it is about to blow through and kubelet
        evicts the pod. The budget is published by the pod template as
        ``$UNION_VOLUME_CACHE_SIZE_MB`` and applies **per mount** -- see
        :meth:`mount` for why a task with several volumes must split it.
        """
        root = os.environ.get(_CACHE_DIR_ENV)
        if not root or not _path_under(cache_dir, root):
            return None
        raw = os.environ.get(_CACHE_SIZE_ENV)
        if not raw:
            return None
        try:
            v = int(raw)
        except ValueError:
            _logger.warning("[Volume.mount] ignoring unparseable %s=%r", _CACHE_SIZE_ENV, raw)
            return None
        return v if v > 0 else None

    def _default_cache_dir(self) -> str:
        """Where chunks are cached, unless the caller passes ``cache_dir=``.

        Prefers ``$UNION_VOLUME_CACHE_DIR`` — set by
        :func:`allow_volumes(cache_size=...)` and pointed at a volume the pod
        template supplies — over ``$HOME``. On every managed Kubernetes
        ``$HOME`` is the container's overlayfs: the slowest writable thing on
        the node, and a place where the cache has no declared size and no
        enforcement short of filling the node's disk. (An ``emptyDir`` still
        counts toward the pod's ephemeral-storage accounting — Kubernetes
        counts both — but it carries its own ``sizeLimit`` and can be pointed
        at a different device.) Keeping the per-volume subdirectory either way,
        so two volumes mounted by one task cannot clobber each other's cache.
        """
        root = os.environ.get(_CACHE_DIR_ENV)
        if root:
            # In a pod: one cache per volume NAME under the template's volume,
            # unchanged. Pods are the case where two mounts really can be
            # concurrent, and an emptyDir is per-pod anyway so there is nothing
            # to reuse across runs.
            return os.path.join(root, self.name)
        # Off-cluster: key the cache on the volume FAMILY, not this volume's
        # name, because the name changes on every fork and the chunks do not.
        #
        # The client stores chunks under its format name and caches them under
        # the volume UUID inside whatever directory we hand it, both of which a
        # fork inherits. So a fork's cache is already correctly namespaced --
        # and a name-keyed parent directory defeats that: `flyte mount volume`
        # forks on every invocation, so yesterday's download is sitting in
        # `<state>/<yesterday-fork>/cache` while today's fork starts cold. On a
        # laptop that is the whole working set, re-fetched daily, for nothing.
        #
        # The trade-off: writeback staging lives inside the cache directory, so
        # two WRITABLE mounts of one family on one machine would now share a
        # staging queue. That is already outside the model -- a writable mount
        # is the single writer -- and off-cluster it means two of your own
        # mounts of the same family at once. Pass --cache-dir to separate them
        # if you ever want that.
        return os.path.join(_DEFAULT_STATE_ROOT, self.family, "cache")

    def _resolve_cache_dir(
        self, cache_dir: Optional[str], *, shared_node_cache: Optional[bool], read_only: bool
    ) -> str:
        """Pick the chunk cache directory for one mount.

        Explicit ``cache_dir`` always wins. Otherwise a read-only mount uses the
        node-shared directory at ``$UNION_VOLUME_SHARED_NODE_CACHE_DIR`` whenever
        the pod exposes one (``shared_node_cache=None``), must use it
        (``True``: an error if the pod has none), or must not (``False``). A
        writable mount never shares: JuiceFS keeps the writeback staging queue
        INSIDE the cache directory, at ``<cache-dir>/<uuid>/rawstaging``, with
        no flag to relocate it, and two writers interleaving each other's
        not-yet-uploaded blocks is a correctness problem, not a performance one.
        With ``True`` that is an error; with ``None`` it silently falls back to
        the per-pod cache.

        No per-volume subdirectory is appended in the shared case, and that is
        deliberate: JuiceFS already namespaces its cache by filesystem UUID
        (``<cache-dir>/<uuid>/raw``), so two pods mounting the same volume
        family land on the same chunk paths -- the entire point -- while two
        pods mounting different volumes share nothing but the disk.
        """
        if cache_dir is not None:
            if shared_node_cache:
                _logger.warning(
                    "[Volume.mount] %s: explicit cache_dir=%s overrides shared_node_cache=True", self.name, cache_dir
                )
            return cache_dir
        if shared_node_cache is False:
            return self._default_cache_dir()
        shared = os.environ.get(_SHARED_NODE_CACHE_DIR_ENV)
        if not shared:
            if shared_node_cache:
                raise VolumeMountError(
                    f"volume {self.name!r}: shared_node_cache=True needs a node-wide cache directory, but "
                    f"${_SHARED_NODE_CACHE_DIR_ENV} is unset. The pod template must mount one -- see "
                    f"allow_volumes(shared_node_cache=True)."
                )
            return self._default_cache_dir()
        if not read_only:
            if shared_node_cache:
                raise VolumeMountError(
                    f"volume {self.name!r}: shared_node_cache=True requires read_only=True. The writeback "
                    f"staging queue lives inside the cache directory (<uuid>/rawstaging) and is "
                    f"per-writer; sharing it between writers would interleave unuploaded blocks."
                )
            return self._default_cache_dir()
        _logger.info(
            "[Volume.mount] %s: using the node-shared chunk cache at %s. Every client sharing it "
            "runs its own eviction against its own --cache-size, so they can evict each "
            "other: expect hit rates to vary with what else is mounted on the node.",
            self.name,
            shared,
        )
        return shared

    @staticmethod
    def _cache_mode_for(cache_dir: str) -> Optional[str]:
        """Block-file mode for one mount's chunk cache: world read/write for the
        node-shared directory, the client default (owner-only) otherwise.

        Pods of one namespace share the node cache but need not share a uid:
        JuiceFS creates ``<cache-dir>/<uuid>/`` with the directory mode it
        derives from ``--cache-mode`` (0600 -> 0700) and writes blocks with
        that mode, so a second uid would get EACCES on every lookup, count it
        as cache-device errors, and drop to object storage -- sharing nothing.
        0666 (dirs 0777) lets every uid in the namespace read, add and evict.
        """
        shared = os.environ.get(_SHARED_NODE_CACHE_DIR_ENV)
        if shared and os.path.realpath(cache_dir) == os.path.realpath(shared):
            return "0666"
        return None

    def _seal_stats(self, backend, mount_path: str) -> tuple[Optional[int], Optional[int]]:
        """``(used_bytes, inode_count)`` for a seal, read from the live mount.

        A block volume's JuiceFS mount holds one file, the ext4 image, so the
        JuiceFS inode count would always be 1. Its file count comes from the
        attached ext4 instead, and is left out (``None``) when that isn't
        readable rather than reported as 1. ``used_bytes`` stays the JuiceFS
        figure either way: it is what the image occupies in the volume.
        """
        used_bytes, inode_count = backend.query_stats_via_mount(mount_path)
        if self.is_block:
            att = self._block_attached
            inode_count = _block.inode_count(att) if att is not None else None
        return used_bytes, inode_count

    def _live_mount_path(self, mount_path: Optional[str]) -> str:
        """Resolve a mount path for an op on the *live* mount: explicit arg
        first, else where this handle is mounted, else the per-volume default.

        For a block volume, the path :meth:`mount` returned (the ext4
        filesystem) names the FUSE mount under it, which is what live
        operations act on."""
        if mount_path:
            mount_path = _block.normalize_target(os.fspath(mount_path))
        att = self._block_attached
        if mount_path and att is not None and self._active_mount_path is not None:
            if mount_path in {_block.normalize_target(p) for p in (att.path, att.link) if p}:
                return self._active_mount_path
        return mount_path or self._active_mount_path or self._default_mount_path()

    def _live_meta_dir(self, meta_dir: Optional[str]) -> str:
        return meta_dir or self._active_meta_dir or self._default_meta_dir()

    async def _guard_mount_lifecycle(self, *, backend, store, mount_path: str, meta_dir: str, timeout: float) -> None:
        """Fail fast when the requested paths are served by a LIVE mount in
        this process, and tear down stale bookkeeping left by a previous
        attempt (a task retry in a reused executor process). Runs under
        ``_mount_lifecycle_lock``. Without it, a retry silently overwrites
        the ``_live_*`` entries — leaking the previous client as an
        untracked zombie writer — and ``_start_mount``'s readiness poll can
        pass against the predecessor's stale mountpoint instead of the new
        client's.
        """
        cls = type(self)
        # A block volume's ext4 filesystem exposed there: its FUSE mount is
        # at a private path, so the registries below never see it.
        known_dead = self._dead_client_owns_target(mount_path)
        holder = self._block_target_holder(mount_path)
        if holder is not None:
            raise VolumeMountError(
                f"volume {self.name!r}: block volume {holder.name!r} is mounted at {mount_path} in this "
                f"process; finalize it or choose a different mount_path"
            )
        # In broker mode the requested path is a symlink to the channel dir
        # the _live_* registries are actually keyed by; probe both.
        path = _block.without_following(mount_path)
        probes = {mount_path, path}
        try:
            probes.add(os.path.normpath(os.path.join(os.path.dirname(path), os.readlink(path))))
        except OSError as e:
            if e.errno not in (errno.ENOENT, errno.EINVAL):
                raise
        for mp in probes:
            proc = cls._live_procs.get(mp)
            if proc is not None and _client_alive(proc):
                raise VolumeMountError(
                    f"volume {self.name!r}: {mp} already has a live volume client (pid {proc.pid}) "
                    f"in this process; commit() or unmount it before mounting again"
                )
        for mp, cfg in list(cls._live_mounts.items()):
            proc = cls._live_procs.get(mp)
            if cfg.meta_dir == meta_dir and proc is not None and _client_alive(proc):
                raise VolumeMountError(
                    f"volume {self.name!r}: metadata dir {meta_dir} is already in use by the live "
                    f"mount at {mp}; two clients on one metadata store would corrupt it"
                )

        if _block.target_in_use(mount_path) and not known_dead:
            raise VolumeMountError(
                f"volume {self.name!r}: {mount_path} is already mounted in this namespace; "
                "refusing to replace a mount not owned by a confirmed-dead client in this process"
            )

        # Anything left keyed by these paths belongs to a dead predecessor.
        for mp in probes:
            stale_proc = cls._live_procs.pop(mp, None)
            stale_cfg = cls._live_mounts.pop(mp, None)
            stale_lease = cls._live_channels.pop(mp, None)
            if stale_proc is not None or stale_cfg is not None or stale_lease is not None:
                _logger.warning(
                    "[Volume.mount] clearing stale mount state for %s (a previous attempt in this "
                    "process died without cleanup)",
                    mp,
                )
            if stale_lease is not None:
                try:
                    await run_sync_in_thread(_broker.release_channel, stale_lease[0], stale_lease[1])
                except Exception as e:  # best-effort; the broker reclaims leaked channels
                    _logger.warning("[Volume.mount] releasing stale channel lease for %s: %s", mp, e)
        stale_handle = cls._live_handles.pop(meta_dir, None)
        if stale_handle is not None:
            _logger.warning("[Volume.mount] stopping stale metadata store daemon for %s", meta_dir)
            try:
                await store.stop(stale_handle, timeout)
            except Exception as e:
                _logger.warning("[Volume.mount] stopping stale store daemon for %s: %s", meta_dir, e)
        cls._live_meta.discard(meta_dir)
        cls._live_domains.pop(meta_dir, None)

        # With this process's records cleared, a mountpoint still sitting at
        # the requested path is a leftover the readiness poll would falsely
        # accept. A dead one (client gone; stat fails ENOTCONN) is detached;
        # a healthy one belongs to someone else and must not be touched.
        # is_mounted reads mountinfo, so it sees disconnected mounts that
        # os.path checks (which stat and swallow ENOTCONN) would miss. Skip
        # the symlink case: in broker mode the target channel dir is
        # legitimately premounted by the node broker.
        #
        # The aliveness check is statvfs, not stat, for the same reason
        # mountinfo is used above: the kernel answers stat of a mount root
        # out of the attribute cache (--attr-cache, 60 s on a home volume)
        # without asking the daemon, so a corpse stats successfully and would
        # be mistaken for someone else's healthy mount — failing the mount
        # with "already a mountpoint" instead of detaching the corpse.
        if not os.path.islink(mount_path) and backend.is_mounted(mount_path):
            alive = True
            try:
                os.statvfs(mount_path)
            except OSError:
                alive = False
            if alive:
                raise VolumeMountError(
                    f"volume {self.name!r}: {mount_path} is already a mountpoint not created by this "
                    f"process; unmount it or choose a different mount_path"
                )
            _logger.warning(
                "[Volume.mount] %s is a dead FUSE mountpoint from a previous attempt; detaching", mount_path
            )
            try:
                await self._unmount_transport(backend, mount_path, flush=False)
            except Exception as e:
                raise VolumeMountError(
                    f"volume {self.name!r}: {mount_path} has a stale FUSE mount from a previous "
                    f"attempt that could not be detached: {e}"
                ) from e
            if backend.is_mounted(mount_path):
                raise VolumeMountError(
                    f"volume {self.name!r}: {mount_path} still has a stale FUSE mount after a detach "
                    f"attempt; unmount it manually or choose a different mount_path"
                )

    async def _unmount_transport(self, backend, mount_path: str, *, flush: bool) -> None:
        """Tear down the mount at ``mount_path``, however it was served.

        ``juicefs umount`` runs fusermount, which knows nothing about an NFS
        mount — so on the NFS transport it is a no-op that reports success. The
        consequence is not a lingering mount point but a lingering *client*: it
        keeps the badger directory locked, and the next mount of the same volume
        fails with "Another process is using this Badger database" from a
        process nobody knows is running. That is what happened on a real Mac.

        The NFS client is stopped by signalling it, which is also what flushes:
        its SIGTERM handler unmounts and closes the pooled handles (see
        cmd/nfsmount.go), so this must not go straight to SIGKILL or the tail of
        a write is lost.
        """
        # The credential endpoint dies with the mount it serves, and AFTER it:
        # a flushing daemon still needs credentials to finish uploading, so
        # stopping the endpoint first would strand exactly the writes a flush
        # exists to save. try/finally because this function has two exits and a
        # raising one.
        try:
            await self._unmount_served(backend, mount_path, flush=flush)
        finally:
            _stop_cred_server(type(self)._live_cred_servers.pop(mount_path, None))

    async def _unmount_served(self, backend, mount_path: str, *, flush: bool) -> None:
        """Stop whatever is serving ``mount_path`` (FUSE daemon or NFS client)."""
        if type(self)._live_transports.get(mount_path) != "nfs":
            await backend.unmount(mount_path, flush=flush)

            return

        proc = type(self)._live_procs.get(mount_path)
        if proc is not None and proc.poll() is None:
            proc.terminate()
            # Generous: SIGTERM here means "unmount, then drain the write
            # buffers", and the drain is proportional to what is dirty.
            await _await_proc_exit(proc, 120)
            if proc.poll() is None:
                _logger.warning(
                    "[Volume] NFS client for %s did not exit 120s after SIGTERM; killing it. "
                    "Writes that had not reached the object store are lost.",
                    mount_path,
                )
                proc.kill()
                await _await_proc_exit(proc, 10)

        # The client normally unmounts on its way out; if it was already dead,
        # or died badly, the mount can outlive it and every access then hangs.
        if backend.is_nfs_mounted(mount_path):
            await run_sync_in_thread(_force_umount, mount_path)
            if backend.is_nfs_mounted(mount_path):
                raise VolumeUnmountError(
                    f"{mount_path} is still an NFS mount after stopping its client and running "
                    f"umount. Something still has it open; `lsof {mount_path}` will say what."
                )

    async def _serve_scoped_credentials(
        self,
        backend,
        *,
        meta_url: str,
        read_only: bool,
        broker_comm: Optional[str],
        mode: str,
    ):
        """Start a loopback credential endpoint for this mount, or return None.

        Why a mount wants one at all: a mount outlives a credential. Static
        keys in the daemon's environment work for an hour and then the mount
        starts failing reads with a cache full of unsealed writes. The endpoint
        is a provider the AWS SDKs refresh by themselves, so the daemon keeps
        working for as long as we keep answering.

        Why it is scoped: where a web identity exists, the session can be cut
        down to this volume's own prefixes, so a mount can no longer read the
        rest of the bucket. The scoping is a session policy, which can only
        subtract from the role it is minted against -- a safety net over a
        broad role, never a grant.

        Returns ``None`` (and changes nothing) in every case where we cannot do
        better than the ambient chain:

        * ``mode="ambient"`` -- the caller asked for today's behaviour.
        * broker mode -- an in-pod mount gets credentials injected by
          propeller and never calls the object store with its own identity;
          there is nothing here to improve and plenty to break.
        * no web identity and no profile -- static keys are all there is.
        * the volume's chunk prefix cannot be determined -- scoping to the
          wrong prefix produces a session that authenticates perfectly and
          403s on the first chunk read, which is far worse than not scoping.
        """
        from flyteplugins.union.io._internal import _credentials as _creds

        if mode not in ("auto", "scoped", "ambient"):
            raise VolumeMountError(f"credentials must be 'auto', 'scoped' or 'ambient', not {mode!r}")
        if mode == "ambient" or broker_comm:
            return None

        policy = None
        web = _creds.WebIdentityVendor()
        if web.available:
            prefixes = await self._credential_prefixes(backend, meta_url=meta_url)
            if prefixes:
                policy = _creds.volume_session_policy(
                    bucket=_bucket_name(self.bucket),
                    prefixes=prefixes,
                    write=not read_only,
                )
                _logger.info(
                    "[Volume.mount] scoping object-store credentials to %s (%s)",
                    ", ".join(prefixes),
                    "read-only" if read_only else "read-write",
                )
            elif mode == "scoped":
                raise VolumeMountError(
                    f"credentials='scoped' was requested for volume {self.name!r}, but its chunk "
                    f"prefix could not be determined, and a session scoped to the wrong prefix "
                    f"authenticates and then fails every chunk read. Use credentials='auto'."
                )
        elif mode == "scoped":
            raise VolumeMountError(
                "credentials='scoped' needs a web identity ($AWS_ROLE_ARN plus a readable "
                "$AWS_WEB_IDENTITY_TOKEN_FILE) to mint a scoped session against. That exists "
                "inside a pod, not on a laptop -- on a laptop use credentials='auto', which "
                "serves your profile through the same refreshing endpoint."
            )

        try:
            vendor = _creds.vendor_for_environment(
                policy=policy,
                session_name=f"union-volume-{self.name}"[:64],
                region=self.region,
            )
            if isinstance(vendor, _creds.StaticVendor):
                # Nothing to refresh and nothing to scope: an endpoint would add
                # a moving part and buy nothing.
                return None
            server = _creds.LoopbackCredentialServer(vendor)
            # Vend once up front. A credential problem must surface here, where
            # it can still be reported as a mount failure with a reason, rather
            # than inside the daemon an hour later as an I/O error.
            vendor.vend()
            server.start()
            return server
        except _creds.CredentialVendingError as e:
            if mode == "scoped":
                raise VolumeMountError(f"could not vend credentials for volume {self.name!r}: {e}") from e
            _logger.warning(
                "[Volume.mount] serving credentials through the refreshing endpoint is not "
                "possible here (%s); falling back to the ambient credential chain, which cannot "
                "refresh -- a mount longer than the credential's lifetime will start failing reads",
                e,
            )
            return None

    async def _credential_prefixes(self, backend, *, meta_url: str) -> list:
        """The object-store prefixes one mount of this volume actually touches.

        Two, and they come from different places -- which is the whole trap:

        * **chunks** live at ``<Format.Name>/chunks/...`` *relative to the
          bucket root*. JuiceFS discards any path in the bucket URI (its s3
          driver takes the first path segment as the bucket and drops the
          rest), so a prefix taken from the volume's locator is simply wrong.
          ``Format.Name`` is also NOT this volume's name on a fork: forking
          copies the metadata index forward, and only a fresh volume runs
          ``juicefs format``, so a fork's chunks stay under its ancestor's
          name. That is what makes a warm local cache survive a fork -- and it
          is why this is read from the started metadata store rather than
          assumed.
        * **metadata** indexes live under the version prefix in the bucket.

        Returns ``[]`` when the format name cannot be read, which the caller
        treats as "do not scope".
        """
        # Recorded at creation and inherited by forks, so the common path needs
        # no subprocess -- and a volume whose metadata predates the field still
        # resolves, by asking the started metadata store what it was formatted
        # as.
        name = self.chunk_prefix or await backend.query_format_name(meta_url)
        if not name:
            _logger.info(
                "[Volume.mount] could not read the volume's juicefs format name; credentials will not be prefix-scoped"
            )
            return []
        prefixes = [name]
        # The metadata PREFIX, not the current version's directory: a commit
        # writes a NEW version directory under that prefix, so a session scoped
        # to the version it mounted could read its index and then be denied the
        # upload that seals it.
        meta_prefix = self.metadata_prefix or f"{self.bucket.rstrip('/')}/versions"
        meta_subpath = _bucket_subpath(meta_prefix)
        if meta_subpath:
            prefixes.append(meta_subpath)
        return prefixes

    async def _start_mount(
        self,
        *,
        mount_path: str,
        config: _MountConfig,
        meta_url: str,
        timeout: float,
        transport: str = "fuse",
    ) -> None:
        """Start the volume client against an already-prepared metadata store.

        ``transport`` selects how the filesystem reaches the kernel: ``"fuse"``
        (the normal path) or ``"nfs"``, which serves NFSv3 on loopback and lets
        the OS's own NFS client mount it. See
        :meth:`JuiceFSVolumeBackend.nfs_mount_cmd` for why the NFS path exists
        and why it is not a substitute for the broker.
        """
        backend = self._backend()
        if transport == "nfs":
            mount_cmd = backend.nfs_mount_cmd(config=config, meta_url=meta_url, mount_path=mount_path)
        else:
            mount_cmd = backend.mount_cmd(config=config, meta_url=meta_url, mount_path=mount_path)

        # Let the mount daemon INHERIT our stdout/stderr rather than capturing
        # them on a pipe. The client logs continuously for its whole lifetime;
        # a captured pipe that nothing drains fills its ~64 KiB kernel buffer,
        # the daemon's next log write blocks inside the FUSE serving path, and
        # the whole mount deadlocks (every fs op hangs in request_wait_answer).
        # Inheriting routes those logs to the container's stdout — the same
        # unbounded sink everything else uses, which can never block the writer.
        # This mirrors how the actor runtime spawns this very process (the
        # fasttask bridge spawns the executor with inherited stdio, control over
        # a socket), and is why there is no pipe to drain. Trade-off: a
        # premature-exit error is no longer captured inline — but the daemon's
        # own diagnostics are right there in the container logs, and we surface
        # its exit code below.
        # Daemon env (HOME kept off any volume; passthrough knobs), then the
        # broker overlay — both can apply to one mount.
        env = _mount_env(config, mount_path)
        if config.broker_comm:
            # Broker mode: a stock juicefs adopts the broker's premounted
            # channel by fetching the fd over this socket (its native
            # JFS_SUPER_COMM handoff) instead of calling mount(2) — no
            # privileges needed in this pod.
            env["JFS_SUPER_COMM"] = config.broker_comm
            if config.broker_socket:
                # go-fuse delegates the passthrough backing ioctl (needs
                # init-userns CAP_SYS_ADMIN) to the broker over this socket.
                env["UVOL_BROKER_SOCKET"] = config.broker_socket
                env["UVOL_BROKER_SUBPATH"] = config.broker_subpath or "mnt"
        # The client's own logging goes to config.log_path when one is given (a
        # laptop mount, where it would otherwise interleave with the CLI's
        # output), and to this process's stdout otherwise (a task pod, whose
        # stdout is the log users read).
        log_fd = None
        if config.log_path:
            os.makedirs(os.path.dirname(config.log_path), exist_ok=True)
            log_fd = os.open(config.log_path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        try:
            proc = subprocess.Popen(  # noqa: ASYNC220 - long-lived daemon held in a class-level dict
                mount_cmd,
                stdout=log_fd,
                stderr=subprocess.STDOUT if log_fd is not None else None,
                start_new_session=True,
                env=env,
            )
        finally:
            if log_fd is not None:
                os.close(log_fd)  # the child holds its own copy
        type(self)._live_procs[mount_path] = proc
        type(self)._live_mounts[mount_path] = config
        type(self)._live_transports[mount_path] = transport
        self._start_report(mount_path)

        deadline = asyncio.get_running_loop().time() + timeout
        while True:
            if proc.poll() is not None:
                type(self)._live_procs.pop(mount_path, None)
                type(self)._live_mounts.pop(mount_path, None)
                raise VolumeMountError(
                    f"volume client for {mount_path} exited prematurely (rc={proc.returncode}).\n"
                    f"{_diagnose_broker_handoff(config)}"
                    f"{_replay_mount_for_diagnostics(mount_cmd, env)}"
                )
            if backend.is_nfs_mounted(mount_path) if transport == "nfs" else backend.is_mounted(mount_path):
                if transport == "nfs" or not config.broker_comm:
                    # Nothing to probe for NFS: unlike the broker's premounted
                    # FUSE channel, which exists before any server does, an NFS
                    # mount only appears once mount_nfs has completed a MOUNT
                    # RPC — so its presence already proves a server answered.
                    return
                # Broker mode: is_mounted() only proves the broker's premount
                # exists — that was already true before the client was even
                # spawned (see _probe_fuse_served's docstring). Confirm a
                # server is actually answering before declaring success, so
                # a client that crashes or wedges immediately after adopting
                # the channel is caught here (VolumeMountTimeout) instead of
                # a false-success that hangs or EIOs on first real access.
                if await run_sync_in_thread(_probe_fuse_served, mount_path, 2.0):
                    return
            if asyncio.get_running_loop().time() >= deadline:
                # Left registered on purpose: the caller's cleanup stops the
                # whole process group. Killing only this pid here would reach
                # the supervisor and leave the serving child running.
                kind = "an NFS" if transport == "nfs" else "a FUSE"
                raise VolumeMountTimeout(f"mount at {mount_path} did not become {kind} mountpoint within {timeout}s")
            # Poll interval, seconds. ``timeout`` (the deadline above) is also in seconds.
            await asyncio.sleep(0.5)

    async def recover_mount(self, *, timeout: float = 120.0) -> Path:
        """Remount this volume after its mount daemon died under it.

        The case: the client process is gone (crashed, or torn down without a
        successor) and its FUSE connection was aborted — by the broker's
        auto-abort or by :func:`_broker.retire_channel` — so every access to
        the old mount fails with ``ENOTCONN``. The metadata store and cache
        directories are local to this pod and intact, so the same volume can
        be served again from a fresh channel with nothing lost that had
        reached them: writeback resumes uploading what it had staged.

        Steps: stop whatever is left of the old adopter and drop its
        bookkeeping; retire its channel lease (the main premount stays dead
        for the pod's lifetime, so a later mount leases a runtime channel);
        lease a fresh channel; start the client against the SAME meta and
        cache dirs; repoint the requested-path symlink; restart the report.
        Returns the new mount path. Only the broker path is supported — a
        privileged in-pod mount would need fusermount on a dead superblock.

        Raises :class:`VolumeMountError` if this instance has no live mount
        to recover, or the metadata dir is gone.
        """
        cls = type(self)
        old_path = self._active_mount_path
        meta_dir = self._active_meta_dir
        if not old_path or not meta_dir:
            raise VolumeMountError(f"volume {self.name!r} has no active mount in this process to recover")
        if not os.path.isdir(meta_dir):
            raise VolumeMountError(f"volume {self.name!r}: metadata dir {meta_dir} is gone; cannot recover in place")
        cfg = cls._live_mounts.get(old_path)
        if cfg is None:
            raise VolumeMountError(f"volume {self.name!r}: no mount bookkeeping for {old_path}; cannot recover")
        chan = _broker.channel_dir()
        if chan is None:
            raise VolumeMountError(f"volume {self.name!r}: in-place recovery needs the broker (no channel volume)")
        async with cls._mount_lifecycle_lock:
            _logger.warning(
                "[Volume.recover] %s: mount daemon gone; remounting %s on a fresh channel", self.name, old_path
            )
            # 1. What is left of the old adopter: reap it, forget it.
            proc = cls._live_procs.pop(old_path, None)
            cls._live_mounts.pop(old_path, None)
            if proc is not None:
                try:
                    await _stop_adopter_group(proc, timeout=5.0)
                except Exception as e:
                    _logger.debug("[Volume.recover] stopping the old adopter: %s", e)
            report = cls._live_reports.pop(old_path, None)
            if report is not None:
                try:
                    report.stop()
                except Exception:
                    pass
            # 2. The old lease: retire (abort) rather than release — the
            # superblock is dead and must not be handed to anyone.
            lease = cls._live_channels.pop(old_path, None)
            if lease is not None:
                try:
                    await run_sync_in_thread(_broker.retire_channel, lease[0], lease[1])
                except Exception as e:
                    _logger.warning("[Volume.recover] retiring the dead channel: %s", e)
                if lease[1].is_main:
                    _broker.mark_main_dead(lease[0])
            # 3. A fresh channel, the same store.
            ch = await run_sync_in_thread(_broker.acquire_channel, chan)
            new_lease = (chan, ch)
            new_path = ch.mount_dir
            new_cfg = dataclasses.replace(
                cfg,
                broker_comm=ch.comm_sock,
                broker_socket=os.path.join(chan, "ctl", "broker.sock"),
                broker_subpath=ch.subpath,
            )
            backend = self._backend()
            store = backend.store(self._store_type())
            meta_url = store.meta_url(meta_dir, cls._live_handles.get(meta_dir))
            try:
                await self._start_mount(mount_path=new_path, config=new_cfg, meta_url=meta_url, timeout=timeout)
            except Exception:
                try:
                    await run_sync_in_thread(_broker.release_channel, new_lease[0], new_lease[1])
                except Exception:
                    pass
                raise
            cls._live_channels[new_path] = new_lease
            requested = getattr(self, "_requested_mount_path", None)
            if requested:
                try:
                    await run_sync_in_thread(_broker.symlink_requested_path, requested, new_path)
                except Exception as e:
                    _logger.warning("[Volume.recover] could not repoint %s at %s: %s", requested, new_path, e)
            self._active_mount_path = new_path
            _logger.warning("[Volume.recover] %s is served again at %s", self.name, new_path)
            return Path(new_path)

    async def commit(
        self,
        *,
        mount_path: Optional[str] = None,
        meta_dir: Optional[str] = None,
        timeout: float = 60.0,
        message: Optional[str] = None,
    ) -> "Volume":
        """**Deprecated.** Drain + unmount + publish, returning a new ``Volume``.

        Prefer the typed lifecycle: create an :class:`RWVolume`
        (:meth:`Volume.new` / :meth:`ROVolume.fork`), use
        :meth:`RWVolume.commit` for a keep-alive snapshot, and let the type
        transformer call :meth:`RWVolume.finalize` automatically when you
        return an :class:`RWVolume` from a task. This base-class method is
        retained as a thin wrapper so existing ``Volume`` callers keep
        working; it emits :class:`DeprecationWarning`.
        """
        warnings.warn(
            "Volume.commit() is deprecated. Create an RWVolume (Volume.new(...) or "
            "ROVolume.fork(...)) and use RWVolume.commit() to snapshot while staying "
            "mounted, or RWVolume.finalize() to drain+unmount+publish — the type "
            "transformer calls finalize() for you when a task returns an RWVolume.",
            DeprecationWarning,
            stacklevel=2,
        )
        return await self._commit_unmount(
            mount_path=mount_path,
            meta_dir=meta_dir,
            timeout=timeout,
            message=message,
        )

    @_lifecycle_serialized
    async def _commit_unmount(
        self,
        *,
        mount_path: Optional[str] = None,
        meta_dir: Optional[str] = None,
        timeout: float = 60.0,
        message: Optional[str] = None,
        publish_artifact: bool = False,
        artifact_version: Optional[str] = None,
    ) -> "Volume":
        """Drain, unmount (``--flush``), then snapshot the quiesced store and
        publish a new ``Volume`` whose ``parent_produced_by`` points at the
        version it sealed over.

        The terminal counterpart to :meth:`_commit_keepalive`. The ordering is
        deliberately *unmount-then-commit*: tearing the mount down with
        ``--flush`` forces JuiceFS to flush every open file (including bytes the
        task left un-``fsync``'d) and quiesce the metadata store, so the
        snapshot taken afterwards — over the on-disk store, via the same cold
        path :meth:`fork` uses (``flush_live=False``) — is guaranteed complete.
        ``_commit_keepalive``, by contrast, snapshots the *live* store and keeps
        it mounted (a softer, mid-task checkpoint). Drives
        :meth:`RWVolume.finalize` and the deprecated :meth:`commit`.

        **Badger is the exception to unmount-then-commit.** Its store keeps an
        exclusive single-process directory lock, and the offline snapshot can't
        acquire it until the live client releases it — which the broker-mode
        teardown does not do synchronously. So for badger the order is inverted:
        snapshot the live store via the in-client checkpoint verb *first*, then
        tear the mount down. See the branch in the body.

        ``message`` (PRD §Lifecycle) is stored on the returned Volume and
        persisted in its metadata object (see :func:`_publish_metadata`). Has
        no effect on the index contents — purely metadata on the value.
        """
        # Default to wherever this handle is mounted (recorded by mount()), so
        # callers that used mount()'s per-volume default don't have to repeat it.
        mount_path = self._live_mount_path(mount_path)
        meta_dir = self._live_meta_dir(meta_dir)
        backend = self._backend()
        # Flush page cache + drain the writeback queue so written chunks are
        # durable, and read usedSpace / totalInodes from the LIVE mount before
        # tearing it down — JuiceFS holds the authoritative counters in
        # mount-proc memory and flushes them to the metadata engine lazily, so
        # querying post-unmount often returns 0.
        _t_sync = time.monotonic()
        await run_sync_in_thread(backend.sync_filesystem, mount_path)
        _logger.info("[Volume.commit] sync_filesystem took %.2fs", time.monotonic() - _t_sync)
        # Enforce the drain while the mount is still live. This used to be
        # best-effort, on the rationale that ``umount --flush`` (run by
        # ``_unmount_and_quiesce_store``) forces every staged block out. That is
        # no longer sufficient with FUSE passthrough: ``umount --flush`` polls
        # the writeback queue *before* it detaches, but a passthrough file's
        # reconcile stages its blocks during the daemon's shutdown (after
        # detach), so a snapshot taken afterward can reference chunks that never
        # reached object storage → dangling refs / EIO. ``drain_writeback`` now
        # sums the ``passthrough_staging_blocks`` gauge too, so draining here —
        # with the daemon still up to finish reconciles and upload — is the real
        # durability fence. Refuse to seal if it can't confirm.
        _t_drain = time.monotonic()
        _drained = await self._confirm_drained(backend, mount_path, timeout=timeout)
        _logger.info("[Volume.commit] drain_writeback took %.2fs (drained=%s)", time.monotonic() - _t_drain, _drained)
        if not _drained:
            raise VolumeCommitError(
                f"refusing to seal volume {self.name!r}: the writeback staging queue at "
                f"{mount_path} did not confirm drained to object storage (passthrough "
                f"reconcile or upload still pending). The live mount is intact — retry "
                f"once uploads catch up."
            )
        self._refuse_lost_writes(backend, mount_path, publishing="a new version")
        used_bytes, inode_count = self._seal_stats(backend, mount_path)

        # The in-client verb talks to the running client through the mount's
        # .control file, which is a VFS-internal inode (controlInode,
        # 0x7FFFFFFF00000002). The NFS server is built on pkg/fs, which does not
        # serve the internal nodes — so over NFS that write fails with
        #   write inode:9223372032559808514 indx:0 no such file or directory
        # and the seal then hangs waiting for an answer that cannot come.
        #
        # It is also unnecessary there. The verb exists because in BROKER mode
        # the badger lock is not released synchronously: the tracked process is
        # the juicefs supervisor, and its mount-server child holds the flock, so
        # an offline snapshot races the release. On the NFS transport there is no
        # broker and no supervisor split — the client we signal IS the lock
        # holder, and _unmount_transport waits for it to exit — so by the time
        # the offline path runs the lock is definitively gone.
        via_verb = self.metadata_store_type == "badger" and backend.supports_checkpoint()
        if via_verb and type(self)._live_transports.get(mount_path) == "nfs":
            _logger.info(
                "[Volume.commit] %s is served over NFS; snapshotting offline after teardown "
                "rather than through the in-client verb (the .control file is not served)",
                mount_path,
            )
            via_verb = False
        if via_verb:
            # Badger holds an exclusive single-process directory lock, so the
            # default unmount-then-offline-``juicefs checkpoint`` path (the
            # ``else`` below) cannot open the store to snapshot it until the live
            # client has released that lock. In broker mode the adopter teardown
            # does NOT release it synchronously: ``_unmount_and_quiesce_store``
            # SIGTERMs and reaps the tracked process, but that is the juicefs
            # *supervisor* — its mount-server child is what holds the flock — so
            # the offline checkpoint races the release and dies with "Cannot
            # acquire directory lock: resource temporarily unavailable". Snapshot
            # the LIVE store through the in-client checkpoint verb first (the same
            # lock-safe path keep-alive and fork already use, and the only way to
            # snapshot a single-process store while its client is up), THEN tear
            # the mount down — no second, lock-contending snapshot.
            new_index, index_bytes, metadata_path = await self._checkpoint_via_verb_and_upload(
                mount_path=mount_path, tmp_prefix="vol-commit-"
            )
            try:
                await self._unmount_and_quiesce_store(mount_path=mount_path, meta_dir=meta_dir, timeout=timeout)
            except VolumeUnmountUnsupportedError as e:
                # The index is already snapshotted + uploaded above; the mount is
                # only left in place (the pod is terminating). Same rationale as
                # the non-badger fallback below — nothing un-drained is lost.
                _logger.warning(
                    "[Volume.commit] %s — badger index already snapshotted via the checkpoint "
                    "verb; leaving the broker mount in place (the pod is terminating).",
                    e,
                )
        else:
            # Unmount (full flush of open files) + quiesce/stop the store, then
            # snapshot the now-authoritative on-disk index with ``flush_live=False``
            # (no daemon left to flush) — the same cold path fork() uses.
            try:
                await self._unmount_and_quiesce_store(mount_path=mount_path, meta_dir=meta_dir, timeout=timeout)
            except VolumeUnmountUnsupportedError as e:
                # The image can't unmount (no writable /etc/mtab for fusermount).
                # Rather than fail the task return, fall back to a keep-alive commit:
                # ``_commit_keepalive`` drains the writeback queue (raising if it
                # can't confirm durability) and snapshots the LIVE store, so the
                # published version is just as durable as the unmount path — it only
                # skips tearing the mount down. The mount is left in place, which is
                # harmless: the pod is terminating, and nothing un-drained is lost.
                _logger.warning(
                    "[Volume.commit] %s — falling back to a live (keep-alive) commit without "
                    "unmounting. The volume is still snapshotted and published durably; only the "
                    "FUSE mount is left in place (the pod is terminating). To get a clean unmount, "
                    "add `RUN ln -sf /proc/self/mounts /etc/mtab` to the task image.",
                    e,
                )
                # Direct impl call: we already hold this store's lifecycle lock.
                return await self._commit_keepalive_impl(
                    mount_path=mount_path,
                    meta_dir=meta_dir,
                    message=message,
                    publish_artifact=publish_artifact,
                    artifact_version=artifact_version,
                )
            new_index, index_bytes, metadata_path = await self._snapshot_and_upload_index(
                meta_dir=meta_dir, tmp_prefix="vol-commit-", flush_live=False
            )

        # Reseal: this action produced the new version (stamped with the
        # metadata locator it's published at); its parent is whoever produced
        # the version we just sealed over. Publish the metadata object last,
        # once the value is fully assembled (including any artifact publish,
        # so the lineage record carries the registry version).
        v = Volume(
            name=self.name,
            bucket=self.bucket,
            storage=self.storage,
            region=self.region,
            endpoint=self.endpoint,
            # INHERITED, not re-derived from `name`. A fork copies the metadata
            # index forward and never runs format, so its chunks stay under the
            # ancestor's format name -- which is also why a local cache warmed
            # on this volume is still valid for the fork. Stamping the fork's
            # own name here would produce a prefix that nothing writes to, and
            # a credential scoped to it would be denied on the first chunk read.
            chunk_prefix=self.chunk_prefix,
            index=new_index,
            metadata_store_type=self.metadata_store_type,
            block_size=self.block_size,
            block_journal_blocks=self.block_journal_blocks,
            block_mount_path=self.block_mount_path,
            metadata_prefix=self.metadata_prefix,
            chunk_branch=self.chunk_branch,
            used_bytes=used_bytes,
            inode_count=inode_count,
            index_bytes=index_bytes,
            message=message,
            produced_by=_current_action_ref(locator=metadata_path),
            parent_produced_by=self.produced_by,
            artifact=self.artifact,
            last_published_artifact_name=self.last_published_artifact_name,
            last_published_artifact_version=self.last_published_artifact_version,
        )
        if publish_artifact:
            await self._publish_seal_as_artifact(v, version=artifact_version, mount_path=mount_path)
        await _publish_metadata(v)
        # The mount is gone: nothing will build on this chain here.
        await self._settle_chain_commit(mount_path, confirm=False)
        # The sealed index is uploaded and published; the store directory it was
        # taken from is dead weight. Only if the teardown really stopped the
        # store: a mount left in place (unmount unsupported) still owns it.
        if meta_dir not in type(self)._live_meta:
            owned_meta = type(self)._owned_meta_dirs.pop(meta_dir, None)
            if owned_meta is not None and await run_sync_in_thread(
                _release_local_state, owned_meta, "metadata", self.name
            ):
                # The per-volume state dir that held both; only if now empty.
                with contextlib.suppress(OSError):
                    os.rmdir(os.path.dirname(owned_meta))
        return v

    async def _unmount_and_quiesce_store(self, *, mount_path: str, meta_dir: str, timeout: float) -> None:
        """Unmount the FUSE client (``--flush``), reap it, then flush + stop the
        metadata store and clear all live-mount tracking.

        The teardown half of the terminal seal (:meth:`_commit_unmount`): once
        this returns, the on-disk index at ``meta_dir`` is quiescent and
        authoritative — safe to snapshot with ``flush_live=False``. ``--flush``
        forces the client to push every open file's buffer out before it exits;
        ``store.flush`` then folds the metadata engine's in-memory state to disk,
        and ``store.stop`` shuts down any daemon the store runs.

        Unlike :meth:`_flush_live_mount` (fork's live path, which leaves the
        store running to remount), this fully retires the store.
        """
        if self._block_attached is not None or self._block_detach_pending:
            # The ext4 image lives on the FUSE mount being torn down: detach it
            # first so ext4 flushes into a client that is still serving. Trim
            # before that, so the sealed image does not keep what was deleted
            # since the last commit (incremental after the early trim).
            await self._detach_block(trim=True)
        backend = self._backend()
        store = backend.store(self._store_type())
        # ``--flush`` is belt-and-suspenders after the caller's explicit drain:
        # it guarantees no staged block is left behind on a clean unmount.
        lease = type(self)._live_channels.pop(mount_path, None)
        if lease is not None:
            # Broker mode: this pod cannot fusermount a broker-owned mount.
            # Drain in place (same durability contract as --flush), then stop
            # the adopter — its supervisor hands the channel fd back to the
            # broker on the way out — and return the channel lease.
            _logger.info("[Volume.commit] broker mode: draining and stopping the adopter for %s", mount_path)
            await run_sync_in_thread(backend.sync_filesystem, mount_path)
            if not await self._confirm_drained(backend, mount_path, timeout=timeout):
                type(self)._live_channels[mount_path] = lease
                raise VolumeCommitError(
                    f"refusing to seal volume {self.name!r}: the writeback staging queue at "
                    f"{mount_path} did not confirm drained to object storage. The live mount is "
                    f"intact — retry once uploads catch up."
                )
            proc = type(self)._live_procs.pop(mount_path, None)
            type(self)._live_mounts.pop(mount_path, None)
            if proc is not None and not await _stop_adopter_group(proc, timeout=timeout):
                # The serving child outlived SIGTERM. Do NOT return the channel:
                # handing it back would let the next mount in this pod adopt a
                # channel that still has a server, and two clients on one FUSE
                # connection corrupt each other's sessions. Poison it instead —
                # this pod loses one channel, which is recoverable; a silently
                # shared FUSE session is not.
                _logger.error(
                    "[Volume.commit] the volume client for %s did not exit within %ss; "
                    "retiring its channel rather than reusing it",
                    mount_path,
                    timeout,
                )
                await run_sync_in_thread(_broker.retire_channel, lease[0], lease[1])
                raise VolumeCommitError(
                    f"refusing to seal volume {self.name!r}: the volume client for {mount_path} "
                    f"did not exit within {timeout}s of SIGTERM, so its final metadata flush cannot "
                    f"be confirmed. Nothing was published; retry the task."
                )
            await run_sync_in_thread(_broker.release_channel, lease[0], lease[1])
            self._remove_requested_mount_link(mount_path)
        else:
            _logger.info("[Volume.commit] unmounting %s", mount_path)
            await self._unmount_transport(backend, mount_path, flush=True)
            # Only now: _unmount_transport reads it to pick the teardown.
            type(self)._live_transports.pop(mount_path, None)

            proc = type(self)._live_procs.pop(mount_path, None)
            type(self)._live_mounts.pop(mount_path, None)
            if proc is not None:
                if not await _await_proc_exit(proc, timeout):
                    # The unmount returned, but a client that then refuses to
                    # exit may still be flushing session state to the metadata
                    # engine; SIGKILL makes that unknowable. Refuse to seal
                    # rather than snapshot a store the client never finished
                    # writing to.
                    _logger.warning("[Volume.commit] client didn't exit in %ss; killing", timeout)
                    proc.kill()
                    await _await_proc_exit(proc, 5)
                    raise VolumeCommitError(
                        f"refusing to seal volume {self.name!r}: the volume client for {mount_path} "
                        f"did not exit within {timeout}s after unmount and was force-killed, so its "
                        f"final metadata flush cannot be confirmed. Nothing was published; retry the task."
                    )

        # Flush in-memory state to its on-disk form while any daemon is still
        # up, then stop it.
        handle = type(self)._live_handles.pop(meta_dir, None)
        await store.flush(meta_dir, handle)
        if handle is not None:
            await store.stop(handle, timeout)

        type(self)._live_meta.discard(meta_dir)
        # Session over: close this writer's domain in the GC ledger so the
        # reaper can sweep its lanes without waiting out the zombie TTL.
        await self._retire_slice_domain(meta_dir, reason="unmount")
        # The client is gone and its writeback queue confirmed drained, so the
        # cache it created holds nothing that is not already in object
        # storage. (_release_local_state still refuses if anything is staged.)
        owned_cache = type(self)._owned_cache_dirs.pop(meta_dir, None)
        if owned_cache is not None:
            await run_sync_in_thread(_release_local_state, owned_cache, "cache", self.name)
        _release_ephemeral_cache_budget(meta_dir)
        # This Volume is no longer live; the auto-commit transformer should
        # treat it (and the new Volume the caller returns) as already-committed.
        if self._active_mount_path == mount_path and self._active_meta_dir == meta_dir:
            self._active_mount_path = None
            self._active_meta_dir = None

    async def abandon(self, *, timeout: float = 30.0) -> None:
        """Let go of a live mount **without committing**: for a volume whose
        client died under it, where the sealing teardown would only block.

        Best-effort and bounded, every step on its own: detach the block
        device, stop the client's process group, retire the broker channel
        (aborted, never handed out again: the superblock it served is dead),
        stop the metadata store, close the writer's slice domain. Nothing is
        uploaded or published; the last commit stands. Without this a caller
        that gives up on a dead volume leaked its block attachment and channel
        in the node's broker, which refuses new ones past a per-volume cap, so
        a pod that kept recovering would eventually be unable to remount.
        Idempotent; a no-op when nothing is mounted.
        """
        mount_path, meta_dir = self._active_mount_path, self._active_meta_dir

        async def bounded(what: str, op) -> bool:
            try:
                await asyncio.wait_for(op, timeout=timeout)
                return True
            except Exception as e:
                _logger.warning("[Volume.abandon] %s: %s failed (continuing): %s", self.name, what, e)
                return False

        await bounded("block detach", self._detach_block())
        if mount_path is None:
            return
        backend = self._backend()
        lease = type(self)._live_channels.pop(mount_path, None)
        proc = type(self)._live_procs.pop(mount_path, None)
        type(self)._live_mounts.pop(mount_path, None)
        if proc is not None:
            await self._stop_client_or_kill(proc, mount_path, timeout=timeout)
        if lease is not None:
            retired = await bounded(
                "retiring the channel", run_sync_in_thread(_broker.retire_channel, lease[0], lease[1])
            )
            if retired and (proc is None or not _client_alive(proc)):
                self._remove_requested_mount_link(mount_path)
        else:
            await bounded("unmounting", self._unmount_transport(backend, mount_path, flush=False))
        # Only now: _unmount_transport reads it to pick the teardown.
        type(self)._live_transports.pop(mount_path, None)
        if meta_dir is not None:
            handle = type(self)._live_handles.pop(meta_dir, None)
            if handle is not None:
                await bounded("stopping the metadata store", backend.store(self._store_type()).stop(handle, timeout))
            type(self)._live_meta.discard(meta_dir)
            await bounded("retiring the slice domain", self._retire_slice_domain(meta_dir, reason="abandoned"))
            _release_ephemeral_cache_budget(meta_dir)
        self._active_mount_path = None
        self._active_meta_dir = None
        _logger.warning("[Volume.abandon] %s: let go of %s without a commit", self.name, mount_path)

    async def _confirm_drained(self, backend, mount_path: str, *, timeout: float = 600.0) -> bool:
        """Whether every write at ``mount_path`` has reached object storage.

        A FUSE mount stages writes (writeback) and reports the queue through its
        ``.stats`` file, which is polled until empty. An NFS mount writes
        through, so nothing is ever staged (see ``nfs_mount_cmd``); and it has
        no ``.stats`` file, so polling would only ever report "unknown".
        """
        if type(self)._live_transports.get(mount_path) == "nfs":
            return True
        return await backend.drain_writeback(mount_path, timeout=timeout)

    def _refuse_lost_writes(self, backend, mount_path: str, *, publishing: str) -> None:
        """Refuse to publish when the client at ``mount_path`` refused writes.

        Call after the drain: a FUSE passthrough file is copied into the volume
        once it is closed, so a write the client refuses then has already been
        reported to the application as a success, and the published version
        would silently lack it (an empty or missing file). The client's only
        ENOSPC is a slice allocator past its 42-bit lane, which retrying cannot
        fix. Unreadable stats (NFS, or a wedged mount the drain already let
        through) are not evidence either way and do not refuse.
        """
        refused = backend.refused_writes(mount_path)
        if not refused:
            return
        raise VolumeCommitError(
            f"refusing to publish {publishing} of volume {self.name!r}: the volume client at {mount_path} "
            f"refused {refused} write(s) with ENOSPC since it mounted, so data written through this mount "
            f"is missing and publishing would silently drop it. The client returns ENOSPC when this "
            f"volume's slice allocator has run past its lane (a volume cloned by a juicefs client whose "
            f"load leaked slice domains into the allocator; its writers all fail this way), which a retry "
            f"or remount does not fix: clone it again with a fixed client. Nothing was published; the "
            f"live mount is intact."
        )

    async def _stop_client_or_kill(self, proc: subprocess.Popen, mount_path: str, *, timeout: float) -> None:
        """Stop the client's process group; SIGKILL it if it outlives ``timeout``.

        A client left running holds the Badger directory locked, so the next
        mount of this volume would fail on a process nobody knows exists.
        """
        try:
            stopped = await asyncio.wait_for(_stop_adopter_group(proc, timeout=timeout), timeout=timeout + 5)
        except Exception as e:
            _logger.warning("[Volume.abandon] %s: stopping the client failed: %s", self.name, e)
            stopped = False
        if stopped:
            return
        _logger.warning(
            "[Volume.abandon] %s: the client for %s did not exit %.0fs after SIGTERM; killing it.",
            self.name,
            mount_path,
            timeout,
        )
        if hasattr(os, "killpg"):
            with contextlib.suppress(OSError):
                os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
        else:
            with contextlib.suppress(OSError):
                proc.kill()  # no process groups on Windows
        await _await_proc_exit(proc, 5)

    async def _snapshot_and_upload_index(
        self,
        *,
        meta_dir: str,
        tmp_prefix: str,
        flush_live: bool = True,
        counter_bump: Optional[int] = None,
        before_upload: Optional[Callable[[], Awaitable[None]]] = None,
    ) -> "tuple[File, int, str]":
        """Snapshot the metadata index on disk at ``meta_dir`` and upload it.

        Returns ``(index_file, index_bytes, metadata_path)`` — the metadata
        path is the sibling locator the caller publishes the Volume value to.

        When ``flush_live=True`` (default), flushes the store's in-memory state
        before snapshotting. Does not unmount and does not
        drain the writeback queue — chunks already written but not yet
        uploaded may still be local-only when the snapshot is published.

        When ``flush_live=False``, treats the on-disk index as authoritative
        (no daemon expected to be running). Used by :meth:`fork` when the
        Volume isn't mounted.

        When ``counter_bump`` is provided, the snapshot's chunk/inode/session
        allocators are advanced by that offset before upload — used by
        :meth:`fork` to disjoint the parent's and child's allocator spaces.

        ``before_upload`` is an optional async hook run *after* the metadata
        snapshot has been taken (so it captures exactly the slice references
        about to be published) but *before* the index is uploaded. The
        keep-alive path uses it to drain the writeback queue at that point:
        because the snapshot is already sealed, the drain is guaranteed to
        cover every block the snapshot references, closing the
        drain-then-snapshot TOCTOU where writes landing between an *earlier*
        drain and the snapshot could seal non-durable chunks. If the hook
        raises, the local snapshot is discarded (the ``finally`` below unlinks
        it) and nothing is published.
        """
        backend = self._backend()
        store = backend.store(self._store_type())

        if flush_live:
            await run_sync_in_thread(backend.sync_filesystem, meta_dir)
            handle = type(self)._live_handles.get(meta_dir)
            await store.flush(meta_dir, handle)

        t_snap = time.monotonic()
        snapshot_path = await store.snapshot(meta_dir, tmp_prefix)
        snap_bytes = os.path.getsize(snapshot_path)
        _logger.info(
            "[Volume.fork] snapshot prepared in %.2fs (%.1f MB, store=%s)",
            time.monotonic() - t_snap,
            snap_bytes / 1_000_000,
            store.name,
        )
        if counter_bump is not None:
            t_bump = time.monotonic()
            applied = await store.disjoint_fork_counters(snapshot_path, counter_bump)
            _logger.info(
                "[Volume.fork] counter bump applied in %.2fs (offset=%d)",
                time.monotonic() - t_bump,
                applied,
            )
            if applied != counter_bump:
                _logger.info(
                    "[Volume.fork] counter offset clamped: desired=%d applied=%d (uint64 headroom)",
                    counter_bump,
                    applied,
                )
        # Upload directly through the underlying fsspec filesystem (no signed
        # URLs — those are several times slower than native S3/GCS PUT).
        # We deliberately do NOT pass a hash_method: the streaming-hash path
        # in File.from_local wraps aiofiles in AsyncHashingReader which
        # iterates line-by-line on the binary input, producing thousands of
        # tiny S3 writes (observed ~234 KB/s on 100 MB). Volume indexes are
        # content-unique per fork (counter bump) so cache-key fidelity is
        # moot here — drop the hash and let fsspec.put do a proper multipart.
        try:
            # Durability gate (keep-alive path): drain the writeback queue now
            # that the snapshot is sealed, so the drain covers exactly the
            # blocks this snapshot references. Raising here aborts the publish;
            # the ``finally`` discards the local snapshot.
            if before_upload is not None:
                await before_upload()
            return await self._upload_index_snapshot(snapshot_path, store.published_filename())
        finally:
            try:
                os.unlink(snapshot_path)
            except OSError:
                pass

    async def _checkpoint_via_verb_and_upload(
        self,
        *,
        mount_path: str,
        tmp_prefix: str,
        after_snapshot: Optional[Callable[[], Awaitable[None]]] = None,
    ) -> "tuple[File, int, str]":
        """Snapshot a LIVE, lock-holding metadata store through the in-client
        checkpoint verb instead of a second offline process against the raw
        directory. The only safe way to snapshot a single-process store
        (badger) while its owning juicefs client is still running and holding
        the directory lock — e.g. a broker-mode mount (which can't fusermount
        to release it) or a fork that hit :class:`VolumeUnmountUnsupportedError`
        for the same reason a keep-alive commit would.
        """
        backend = self._backend()
        store = backend.store(self._store_type())
        tmp = tempfile.NamedTemporaryFile(prefix=tmp_prefix, suffix="-" + store.published_filename(), delete=False)
        tmp.close()
        # The hook (a block-mode freeze release) runs before anything is
        # uploaded, so it can still refuse to publish this snapshot. A client
        # that announces the snapshot pin runs it right then -- before the
        # snapshot is written out and before the drain, which can take a
        # while under writes -- instead of after the whole verb.
        hook_error: list = []
        at_pin: Optional[Callable[[], Awaitable[None]]] = None
        if after_snapshot is not None:
            hook = after_snapshot

            async def _at_pin() -> None:
                try:
                    await hook()
                except BaseException as e:
                    hook_error.append(e)
                    raise

            at_pin = _at_pin

        # Delta commits: the verb reports what it wrote (result), and may
        # write only what changed since the chain this mount holds.
        self._pending_chain_commit = None
        chained = _chain.delta_commits_enabled() and store.name == "badger" and backend.supports_delta_checkpoint()
        result: Optional[dict] = {} if chained else None
        want_delta = False
        if chained:
            want_delta, why = _chain.should_delta(self._index_chain)
            if not want_delta:
                _logger.info("[Volume.commit] %s: full checkpoint (%s)", self.name, why)
        try:
            try:
                try:
                    # Without delta commits the call is exactly the historical one.
                    extra = {"delta": want_delta, "result": result} if chained else {}
                    pinned = await backend.checkpoint_via_verb(mount_path, tmp.name, on_pinned=at_pin, **extra)
                except NoDeltaBaseError:
                    if hook_error:
                        raise
                    # The mount holds no confirmed base (e.g. its hold expired):
                    # nothing was pinned or written; take a full one instead.
                    _logger.info("[Volume.commit] %s: no delta base on the mount; full checkpoint", self.name)
                    want_delta, result = False, {}
                    pinned = await backend.checkpoint_via_verb(mount_path, tmp.name, on_pinned=at_pin, result=result)
            except Exception as e:
                if hook_error and e is hook_error[0]:
                    raise
                raise VolumeCommitError(
                    f"refusing to snapshot volume {self.name!r} via the in-client checkpoint verb: "
                    f"{e}. The live mount is intact — retry once uploads catch up."
                ) from e
            if after_snapshot is not None and not pinned:
                await after_snapshot()
            self._refuse_lost_writes(backend, mount_path, publishing="a snapshot")
            if result is None:
                return await self._upload_index_snapshot(tmp.name, store.published_filename())
            return await self._upload_chained_checkpoint(tmp.name, store.published_filename(), result)
        finally:
            try:
                os.unlink(tmp.name)
            except OSError:
                pass

    async def _upload_chained_checkpoint(
        self, snapshot_path: str, published_filename: str, result: dict
    ) -> "tuple[File, int, str]":
        """Publish a checkpoint written with a result (see
        :meth:`_checkpoint_via_verb_and_upload`): a full one becomes the index
        and the base of a new chain; a delta is uploaded as its own object and
        the index is a manifest of this mount's chain extended by it. Either
        way the new chain and the checkpoint's read timestamp are left pending
        until the version is published (:meth:`_settle_chain_commit`)."""
        kind, read_ts = result.get("kind"), result.get("read_ts")
        if kind == "delta":
            if self._index_chain is None:
                raise VolumeCommitError(f"volume {self.name!r}: got a delta checkpoint with no chain to extend it")
            part_path, _ = _new_version_paths(_version_output_root("upload a Volume delta checkpoint", self), "delta")
            size = os.path.getsize(snapshot_path)
            await _upload_to(snapshot_path, part_path)
            _remember_local_index(part_path, snapshot_path)
            chain = self._index_chain.extended(_chain.ChainPart(part_path, size, _chain.now_iso()))
            with tempfile.NamedTemporaryFile(prefix="vol-chain-", suffix=".json", delete=False) as mf:
                mf.write(chain.to_bytes())
            try:
                new_file, index_bytes, metadata_path = await self._upload_index_snapshot(mf.name, "chain.json")
            finally:
                Path(mf.name).unlink(missing_ok=True)
            _logger.info(
                "[Volume.commit] %s: delta checkpoint (%d bytes; chain of %d deltas over a %d-byte base)",
                self.name,
                size,
                len(chain.deltas),
                chain.base.bytes,
            )
        else:
            new_file, index_bytes, metadata_path = await self._upload_index_snapshot(snapshot_path, published_filename)
            chain = _chain.Chain(_chain.ChainPart(new_file.path, index_bytes, _chain.now_iso()))
        self._pending_chain_commit = (chain, read_ts)
        return new_file, index_bytes, metadata_path

    async def _settle_chain_commit(self, mount_path: Optional[str], *, confirm: bool) -> None:
        """After a checkpoint's version is published: adopt its chain for this
        mount's next commit, and (``confirm``) tell the mount, so its next delta
        is taken against it. Only a commit of THIS volume confirms -- a fork or a
        terminal seal publishes a version this mount will not build on. A
        failed confirm is harmless: the next delta is then cumulative from the
        older base, and applying that on top of the newer chain still yields
        exactly the store it was taken from."""
        pending, self._pending_chain_commit = self._pending_chain_commit, None
        if pending is None or not confirm:
            return
        chain, read_ts = pending
        self._index_chain = chain
        if read_ts is None or mount_path is None:
            return
        try:
            await self._backend().confirm_checkpoint(mount_path, int(read_ts))
        except Exception as e:
            _logger.warning(
                "[Volume.commit] %s: could not confirm checkpoint %s on the mount (%s); the next delta will "
                "cover everything since the previous confirmed one",
                self.name,
                read_ts,
                e,
            )

    async def _materialize_chain(self, chain: "_chain.Chain", *, backend, store, meta_dir: str) -> None:
        await materialize_chain(chain, backend=backend, store=store, meta_dir=meta_dir, volume_name=self.name)

    async def _upload_index_snapshot(self, snapshot_path: str, published_filename: str) -> "tuple[File, int, str]":
        """Upload a ready, durable index snapshot; returns
        ``(index_file, index_bytes, metadata_path)``. The caller owns the
        local file's lifecycle."""
        index_bytes = os.path.getsize(snapshot_path)
        index_path, metadata_path = _new_version_paths(
            _version_output_root("upload a Volume index", self), published_filename
        )
        t_up = time.monotonic()
        new_file: File = await _upload_to(snapshot_path, index_path)
        _logger.info(
            "[Volume.fork] uploaded in %.2fs (%.1f MB → %s)",
            time.monotonic() - t_up,
            index_bytes / 1_000_000,
            index_path,
        )
        _remember_local_index(index_path, snapshot_path)
        return new_file, index_bytes, metadata_path

    @_lifecycle_serialized
    async def fork(
        self,
        name: str,
        *,
        mount_path: Optional[str] = None,
        meta_dir: Optional[str] = None,
        timeout: float = 60.0,
        artifact: Any = ...,
    ) -> "Volume":
        """Snapshot the current metadata index and return a new ``Volume``
        that points at the snapshot.

        ``artifact`` controls the branch's artifact-registry identity. The
        default (leave it unset) inherits ``self``'s: two published forks of a
        version become sibling branches under the same artifact name. Pass
        ``artifact=None`` to detach the branch from the registry, or a
        name/``Metadata`` (same forms as :meth:`new`) to start publishing it
        as its own artifact. The last-published lineage pointer is inherited
        either way, so a rebranded branch's first published seal still carries
        a (cross-name) parent edge back to where it branched from.

        Both the original and the fork reference the same bucket. To keep
        their writes from clobbering each other, the fork's chunk / inode /
        session allocator counters are advanced by a random 56-bit offset
        before publication. Object keys embed those allocator IDs, so the two
        diverge into disjoint key spaces; without this, parent and fork would
        race to allocate the same IDs and one side's writes would silently
        overwrite the other's.

        Works whether or not ``self`` is currently mounted:

        * **Live** (mounted): flushes in-memory state and snapshots the live
          on-disk index,
          bumps counters on the snapshot, and uploads it.
        * **Cold** (not mounted): downloads ``self.index`` to a tempdir,
          bumps counters in place, and uploads. Stats are inherited from
          ``self`` since no writes can have occurred.

        Note: cold-fork still avoids copying the data chunks (which dominate
        bytes), but it does pull the metadata file through the pod — the
        previous ``File.copy_to`` server-side path could not mutate counters
        and was unsafe for the chunk-key reasons above.
        """
        # Default to the live mount this handle recorded; for a cold fork
        # (unmounted) these resolve to the per-volume default and ``live`` below
        # is False, so the cold path (which ignores them) runs.
        mount_path = self._live_mount_path(mount_path)
        meta_dir = self._live_meta_dir(meta_dir)
        backend = self._backend()
        store = backend.store(self._store_type())
        # "Live" iff mount() registered this meta_dir, commit() hasn't
        # cleared it, and this very handle is the one mounted there. This is
        # independent of file-on-disk state: the store's files linger after
        # commit(), so a file-existence heuristic would falsely mark a
        # committed-then-not-remounted volume as live. The registry alone is
        # not enough either: it is shared by every handle in the process, and
        # an unmounted handle resolves meta_dir to the per-volume default, the
        # same directory a live handle of that name uses. Forking an older
        # committed version while another handle is mounted must snapshot that
        # version's own index, not whatever the live mount holds now.
        live = meta_dir in type(self)._live_meta and self._active_meta_dir == meta_dir
        offset = _random_fork_offset()
        _logger.info("[Volume.fork] disjoint counter offset=%d (live=%s)", offset, live)

        if live:
            # Read stats from the live FUSE mount before flushing/unmounting
            # — see Volume.commit() for why juicefs status against the
            # metadata engine post-unmount is unreliable.
            used_bytes, inode_count = self._seal_stats(backend, mount_path)
            mount_config = await self._flush_live_mount(mount_path=mount_path, meta_dir=meta_dir, timeout=timeout)
            try:
                if mount_config is None and self.metadata_store_type == "badger":
                    # _flush_live_mount couldn't unmount (broker-mode mount,
                    # or no writable /etc/mtab) and drained in place instead —
                    # the client is still running and holding the badger
                    # directory lock, so store.snapshot()'s offline process
                    # would fail with "cannot acquire directory lock" (badger
                    # is single-process). Same constraint _commit_keepalive_impl
                    # already handles for the identical reason: route through
                    # the in-client checkpoint verb instead. No counter_bump
                    # here — badger's disjoint_fork_counters is a documented
                    # no-op (it relies on slice domains for chunk-key
                    # disjointness instead), so skipping it loses nothing.
                    if not backend.supports_checkpoint():
                        raise VolumeCommitError(
                            f"cannot fork volume {self.name!r}: it uses the badger metadata store "
                            f"and could not be unmounted (broker-mode mount, or no writable "
                            f"/etc/mtab), so forking requires a juicefs binary with the in-client "
                            f"checkpoint verb; the resolved binary does not support it. The live "
                            f"mount is intact."
                        )
                    new_index, index_bytes, metadata_path = await self._checkpoint_via_verb_and_upload(
                        mount_path=mount_path, tmp_prefix="vol-fork-"
                    )
                else:
                    new_index, index_bytes, metadata_path = await self._snapshot_and_upload_index(
                        meta_dir=meta_dir,
                        tmp_prefix="vol-fork-",
                        flush_live=True,
                        counter_bump=offset,
                    )
            finally:
                # ``mount_config is None`` means _flush_live_mount couldn't
                # unmount (no writable /etc/mtab) and instead drained the
                # writeback queue in place — the mount was never torn down, so
                # there is nothing to remount and ``_live_meta`` was never
                # cleared. Only remount on the normal unmount-then-snapshot path.
                if mount_config is not None:
                    meta_url = store.meta_url(meta_dir, type(self)._live_handles.get(meta_dir))
                    await self._start_mount(
                        mount_path=mount_path, config=mount_config, meta_url=meta_url, timeout=timeout
                    )
                    type(self)._live_meta.add(meta_dir)
        else:
            if self.index is None:
                raise VolumeNotForkable("Cannot fork: Volume is not mounted and has no index to fork from.")
            # Cold fork: download the index into a private meta_dir, then run
            # the standard snapshot-and-upload path with flush_live=False so
            # the cold file is treated as authoritative. The same path also
            # applies the counter bump.
            cold_meta = Path(tempfile.mkdtemp(prefix="vol-cold-fork-"))
            dl_path: Optional[str] = None
            try:
                _logger.info("[Volume.fork] cold fork: downloading %s", self.index.path)
                t_dl = time.monotonic()
                with tempfile.NamedTemporaryFile(
                    prefix="vol-cold-fork-dl-", suffix="-" + store.published_filename(), delete=False
                ) as tmp:
                    dl_path = tmp.name
                local = _local_index_for(self.index.path, self.index_bytes)
                if local is not None:
                    shutil.copyfile(local, dl_path)
                    _logger.info("[Volume.fork] cold fork: reused the local copy of the parent index")
                else:
                    await _download_index(self.index, dl_path)
                    _logger.info("[Volume.fork] cold fork: downloaded in %.2fs", time.monotonic() - t_dl)
                if store.cold_fork_reuses_index():
                    # The parent's index is the child's index: the counter bump
                    # is a no-op for this store, so materialize + snapshot
                    # would only reproduce these bytes (28 s for 677 MB).
                    _logger.info("[Volume.fork] cold fork: republishing the parent index as-is (store=%s)", store.name)
                    new_index, index_bytes, metadata_path = await self._upload_index_snapshot(
                        dl_path, store.published_filename()
                    )
                else:
                    t_mat = time.monotonic()
                    await run_sync_in_thread(store.materialize, dl_path, str(cold_meta))
                    _logger.info("[Volume.fork] cold fork: materialized in %.2fs", time.monotonic() - t_mat)
                    new_index, index_bytes, metadata_path = await self._snapshot_and_upload_index(
                        meta_dir=str(cold_meta),
                        tmp_prefix="vol-fork-",
                        flush_live=False,
                        counter_bump=offset,
                    )
            finally:
                shutil.rmtree(cold_meta, ignore_errors=True)
                if dl_path:
                    try:
                        os.unlink(dl_path)
                    except OSError:
                        pass
            # No daemon, no writes since self.index was published — stats unchanged.
            used_bytes, inode_count = self.used_bytes, self.inode_count

        # Fork starts a new branch off ``self``: this action produced it, and
        # its parent is the version (and producer) we forked from. Artifact
        # identity is inherited unless overridden; the last-published pointer
        # is always inherited (it records where the branch point sits in the
        # registry, whatever this branch publishes as).
        fork_intent = self.artifact if artifact is ... else _normalize_artifact_intent(artifact, volume_name=name)
        v = Volume(
            name=name,
            bucket=self.bucket,
            storage=self.storage,
            region=self.region,
            endpoint=self.endpoint,
            # INHERITED, not re-derived from `name`: a fork copies the metadata
            # index forward and never runs format, so its chunks stay under the
            # ancestor's format name -- which is also why a local cache warmed on
            # this volume is still valid for the fork. The fork's own name would
            # be a prefix nothing writes to, and a credential scoped to it would
            # be denied on the first chunk read.
            chunk_prefix=self.chunk_prefix,
            index=new_index,
            metadata_store_type=self.metadata_store_type,
            block_size=self.block_size,
            block_journal_blocks=self.block_journal_blocks,
            block_mount_path=self.block_mount_path,
            metadata_prefix=self.metadata_prefix,
            chunk_branch=_fresh_format_name(name),  # a branch: writes under its own name
            used_bytes=used_bytes,
            inode_count=inode_count,
            index_bytes=index_bytes,
            produced_by=_current_action_ref(locator=metadata_path),
            parent_produced_by=self.produced_by,
            artifact=fork_intent,
            last_published_artifact_name=self.last_published_artifact_name,
            last_published_artifact_version=self.last_published_artifact_version,
        )
        await _publish_metadata(v)
        # A fork is another volume's version: this mount's base stays put.
        await self._settle_chain_commit(mount_path, confirm=False)
        return v

    @_lifecycle_serialized
    async def clone(
        self,
        destination: str,
        name: Optional[str] = None,
        *,
        region: Optional[str] = None,
        metadata_prefix: Optional[str] = None,
        artifact: Any = ...,
        concurrency: int = 64,
        since: Optional["Volume"] = None,
        publish_artifact: bool = False,
        artifact_version: Optional[str] = None,
    ) -> "Volume":
        """Copy this volume into ``destination`` and return the copy.

        ``destination`` is a bucket URI (``s3://other-bucket/volumes``) and
        becomes the clone's ``bucket``. The published index and the chunk
        objects it references -- nothing else -- are copied, and the result is a
        volume of the same class that reads and writes only ``destination``: the
        source can be deleted, expired or lose access without affecting it.

        Built for promotion: iterate on a volume in a dev bucket, clone v10 into
        staging, iterate on, clone v15 into the same destination. Clones of one
        volume family (the volume, its versions and its forks) into one
        destination share a filesystem identity there -- a JuiceFS name and
        UUID of their own, recorded under ``<destination>/_uvol/clones/`` -- so
        their chunks are shared too, and each clone copies only the chunks the
        destination doesn't already hold. Different families, or different
        destinations, share nothing.

        What the destination holds is judged against a *baseline*: an earlier
        clone of the family there, whose index is compared slice by slice with
        this one's, so the cost of a clone follows the size of one version's
        metadata, not of everything ever cloned into the destination. By
        default the baseline is the last clone of the family into
        ``destination`` (each clone records itself next to the family's
        identity); pass ``since=`` -- e.g. the latest staging version found
        through an artifact query -- to choose it. Without a usable baseline
        the destination's chunks are listed instead. A baseline can only make a
        clone copy more than it needs, never less than it must.

        A clone can be forked and written in the destination like any volume.
        Its slice allocator is moved past the source family's, so what is
        written there can never take the key of a chunk a later clone brings
        over; and its identity is not the source's, so not even a node-shared
        chunk cache mixes the two.

        Every chunk is copied server-side (S3 ``CopyObject``, GCS rewrite,
        Azure Copy Blob): no data passes through this process. Within one
        bucket that works on every backend; between two S3 buckets it needs
        ``boto3``. Other pairs raise
        :class:`~flyteplugins.union.errors.VolumeCloneUnsupported`.

        As for every volume, the chunks live at the root of the destination
        bucket under the volume's JuiceFS name (``<bucket>/<fs-name>/chunks/``);
        the object store client ignores the path part of the bucket URI. The
        path still scopes what the plugin keeps there itself: the clone
        identities, the writer-session ledger and, outside a task, the versions.

        * ``name`` -- the clone's name; defaults to ``self.name``.
        * ``region`` -- the destination bucket's region (S3); defaults to
          ``self.region``.
        * ``metadata_prefix`` -- where the clone's versions are written (see
          :meth:`new`); not inherited, so by default they follow the clone's own
          bucket or task rather than the source's.
        * ``artifact`` -- the clone's artifact identity, as for :meth:`fork`.
        * ``concurrency`` -- copy requests in flight.
        * ``since`` -- the baseline: an earlier clone of this volume's family
          into ``destination``. A volume that isn't one is refused.
        * ``publish_artifact`` / ``artifact_version`` -- register the clone in
          the artifact registry now, under its artifact identity, as
          :meth:`RWVolume.commit` does: the promotion flow looks the latest
          version up there for the next clone's ``since=``.

        Clones the last *published* version: on a live mount, writes since the
        last :meth:`commit` are not included. A failed clone leaves only
        unreferenced objects behind and can simply be retried; the retry skips
        what was already copied.
        """
        if self.index is None:
            raise VolumeNoIndex(f"cannot clone volume {self.name!r}: it has no published index; commit it first")
        destination = destination.rstrip("/")
        storage = _infer_storage(destination)
        if storage != self.storage:
            raise VolumeCloneUnsupported(
                f"cannot clone volume {self.name!r} from {self.storage} storage to {storage} ({destination}): "
                "chunks are copied server-side, which needs the same backend on both ends"
            )
        dst_region = region or self.region
        try:
            copy = _remote_copy.copier_for(self.bucket, destination, region=dst_region, endpoint=self.endpoint)
        except (ValueError, _remote_copy.RemoteCopyUnsupported) as e:
            raise VolumeCloneUnsupported(f"cannot clone volume {self.name!r}: {e}") from None
        if self._active_mount_path is not None:
            _logger.warning(
                "[Volume.clone] %s is mounted; cloning its last published version, without later writes", self.name
            )

        clone_name = name or self.name
        clone = Volume(
            name=clone_name,
            bucket=destination,
            storage=self.storage,
            region=dst_region,
            endpoint=self.endpoint,
            metadata_store_type=self.metadata_store_type,
            block_size=self.block_size,
            block_journal_blocks=self.block_journal_blocks,  # same image, same journal blocks
            block_mount_path=self.block_mount_path,  # same image, same recorded paths
            metadata_prefix=metadata_prefix,  # deliberately not self.metadata_prefix: see above
            # Its own writes go under a branch of the family's shared name.
            chunk_branch=_fresh_format_name(clone_name),
            used_bytes=self.used_bytes,
            inode_count=self.inode_count,
            parent_produced_by=self.produced_by,
            artifact=self.artifact if artifact is ... else _normalize_artifact_intent(artifact, volume_name=clone_name),
            last_published_artifact_name=self.last_published_artifact_name,
            last_published_artifact_version=self.last_published_artifact_version,
        )
        backend = self._backend()
        store = backend.store(self._store_type())
        work = Path(tempfile.mkdtemp(prefix="vol-clone-"))
        try:
            # 1. The source's metadata, as a binary dump.
            new_meta = work / "new"
            new_meta.mkdir()
            src_dump = await self._binary_dump(self.index, self.index_bytes, store, work / "src")
            new_dump = str(work / "clone.bin")

            # 2. The same metadata under the destination's identity for this
            # family, and every slice it references.
            src_setting = await run_sync_in_thread(_chunks.read_setting, src_dump)
            record = await _clone_identity(
                destination, src_setting, clone_name, region=dst_region, endpoint=self.endpoint
            )
            fs_name, fs_uuid = str(record["name"]), str(record["uuid"])
            # The STORAGE identity of the copy. `chunk_prefix` is JuiceFS's
            # `Format.Name` -- where chunks live relative to the bucket root --
            # and in the destination that is this family's `fs_name`, not the
            # source's and not `clone_name`. Left unset, `family` falls back to
            # `name`, and two clones of one family into one destination would
            # share chunks in the bucket while keying separate local caches,
            # which is exactly the non-equivalence `family` documents. Set here
            # rather than at construction because the identity is only known
            # once `_clone_identity` has resolved it, and `clone` is mutated in
            # place below anyway (`clone.index`, `clone.produced_by`).
            #
            # `chunk_prefix` arrived on main after this branch forked, so the
            # constructor above never learned about it -- a merge-induced gap
            # that no textual conflict would have shown.
            clone.chunk_prefix = fs_name
            client_bucket = _client_bucket_uri(destination, storage, dst_region, self.endpoint)

            def identity(setting: dict) -> dict:
                # Flattened: in the destination every copied chunk lives under
                # the family's name, whichever of the source's layers it came from.
                setting.update(Name=fs_name, UUID=fs_uuid, Bucket=client_bucket)
                setting.pop("ChunkLayers", None)
                return setting

            def allocator(counters: dict) -> dict:
                counters["nextChunk"] = _promoted_next_chunk(int(counters.get("nextChunk", 0)), store.name)
                return counters

            try:
                setting, slices = await run_sync_in_thread(
                    _chunks.rewrite_dump, src_dump, new_dump, identity, allocator
                )
                src_layout = _chunks.ChunkLayout.from_setting(setting)
            except _chunks.UnsupportedLayout as e:
                raise VolumeCloneUnsupported(f"cannot clone volume {self.name!r}: {e}") from None
            os.unlink(src_dump)

            # 3. The chunks the destination doesn't hold yet, server-side,
            # before anything points at them. Within a family a slice ID names
            # one content forever, so a slice the baseline references is one
            # whose chunks are already there.
            dst_layout = dataclasses.replace(src_layout, name=fs_name, layers=())
            baseline = await self._clone_baseline(since, record, fs_uuid, work / "baseline")
            if baseline is not None:
                todo = (
                    p for p in _chunks.block_copies({s for s in slices if s[0] not in baseline}, src_layout, dst_layout)
                )
                skipped = f"{sum(1 for s in slices if s[0] in baseline)} slices already in the baseline"
            else:
                present = await _remote_copy.existing_keys(
                    destination, f"{fs_name}/chunks/", region=dst_region, endpoint=self.endpoint
                )
                todo = (p for p in _chunks.block_copies(slices, src_layout, dst_layout) if p[1] not in present)
                skipped = f"{len(present)} objects already there"
            t_copy = time.monotonic()
            copied = await _remote_copy.copy_keys(
                copy, todo, concurrency=concurrency, label=f"Volume.clone {self.name}"
            )
            _logger.info(
                "[Volume.clone] %s: copied %d objects (%d slices; %s) to %s/%s in %.1fs",
                self.name,
                copied,
                len(slices),
                skipped,
                _remote_copy.split_uri(destination)[0],
                fs_name,
                time.monotonic() - t_copy,
            )

            # A writer of the clone starts a chunk branch at its slice domain
            # (see _enter_chunk_branch), which must be past every domain the
            # copied slices were allocated in: those were claimed in the
            # source's ledger, not the destination's.
            await _domains.fence_domains(
                _domains.store_for_bucket(self.bucket, self.region, self.endpoint),
                _domains.store_for_bucket(destination, dst_region, self.endpoint),
                note=f"clone of {self.bucket}",
            )

            # 4. The clone's index: the rewritten dump, loaded into a fresh store.
            handle = await store.start(str(new_meta))
            try:
                await backend.load_metadata(store.meta_url(str(new_meta), handle), new_dump)
                await store.flush(str(new_meta), handle)
            finally:
                await store.stop(handle, timeout=30.0)
            os.unlink(new_dump)
            new_index, index_bytes, metadata_path = await clone._snapshot_and_upload_index(
                meta_dir=str(new_meta), tmp_prefix="vol-clone-", flush_live=False
            )
        finally:
            shutil.rmtree(work, ignore_errors=True)

        clone.index = new_index
        clone.index_bytes = index_bytes
        clone.produced_by = _current_action_ref(locator=metadata_path)
        await _publish_metadata(clone)
        if publish_artifact:
            await clone._publish_seal_as_artifact(clone, version=artifact_version, mount_path=None)
        await _record_clone(destination, src_setting["UUID"], record, clone, region=dst_region, endpoint=self.endpoint)
        return _coerce_class(clone, type(self))

    async def _binary_dump(self, index: File, index_bytes: Optional[int], store, meta_dir: Path) -> str:
        """``index`` (a version in ``store``'s format), materialized into
        ``meta_dir`` and dumped as a binary dump beside it; returns the dump's path."""
        backend = self._backend()
        meta_dir.mkdir()
        index_path = f"{meta_dir}-index-{store.published_filename()}"
        local = _local_index_for(index.path, index_bytes)
        if local is not None:
            await run_sync_in_thread(shutil.copyfile, local, index_path)
        else:
            await _download_index(index, index_path)
        if store.name == "badger" and _chain.is_chain_manifest(index_path):
            chain = _chain.read_chain(index_path)
            await self._materialize_chain(chain, backend=backend, store=store, meta_dir=str(meta_dir))
        else:
            await run_sync_in_thread(store.materialize, index_path, str(meta_dir))
        dump = f"{meta_dir}.bin"
        handle = await store.start(str(meta_dir))
        try:
            await backend.dump_metadata(store.meta_url(str(meta_dir), handle), dump, keep_secret_key=True)
        finally:
            await store.stop(handle, timeout=30.0)
        shutil.rmtree(meta_dir, ignore_errors=True)
        Path(index_path).unlink(missing_ok=True)
        return dump

    async def _clone_baseline(
        self, since: Optional["Volume"], record: Dict[str, Any], fs_uuid: str, meta_dir: Path
    ) -> Optional[Set[int]]:
        """The slice IDs of the baseline a clone is compared with (see
        :meth:`clone`), or ``None`` to list the destination instead.

        ``since`` must be a clone of the family in this destination (its
        filesystem is the family's there). A recorded baseline that can't be
        read any more (expired, deleted) is skipped with a warning."""
        backend = self._backend()
        if since is not None:
            if since.index is None:
                raise VolumeCloneUnsupported(f"cannot clone volume {self.name!r} since {since.name!r}: it has no index")
            dump = await self._binary_dump(since.index, since.index_bytes, backend.store(since._store_type()), meta_dir)
            setting, slices = await run_sync_in_thread(_chunks.read_dump, dump)
            os.unlink(dump)
            if setting.get("UUID") != fs_uuid:
                raise VolumeCloneUnsupported(
                    f"cannot clone volume {self.name!r} since {since.name!r}: it is not a clone of this volume's "
                    "family in the destination"
                )
            return {slice_id for slice_id, _ in slices}
        last = record.get("last")
        if not last:
            return None
        try:
            store = backend.store(last["store"])
            dump = await self._binary_dump(File(path=last["index"]), last.get("bytes"), store, meta_dir)
            setting, slices = await run_sync_in_thread(_chunks.read_dump, dump)
            os.unlink(dump)
        except Exception as e:
            _logger.warning(
                "[Volume.clone] %s: the last clone recorded in the destination (%s) can't be read (%s); "
                "listing the destination instead",
                self.name,
                last.get("index"),
                e,
            )
            shutil.rmtree(meta_dir, ignore_errors=True)
            return None
        if setting.get("UUID") != fs_uuid:
            return None
        return {slice_id for slice_id, _ in slices}

    async def _flush_live_mount(self, *, mount_path: str, meta_dir: str, timeout: float) -> Optional[_MountConfig]:
        """Drain writeback chunks by unmounting with ``--flush``, returning the
        :class:`_MountConfig` the caller must remount with.

        Returns ``None`` when the runtime can't unmount because ``fusermount``
        has no writable ``/etc/mtab``: in that case it falls back to draining the
        live writeback queue *in place* (the same mechanism keep-alive commits
        use) and leaves the mount up, so the caller must skip the remount. The
        snapshot taken afterwards still flushes the live store (``flush_live=True``),
        so it's as consistent as the unmount path — fork just keeps serving on
        the same mount, which it would remount into anyway.
        """
        backend = self._backend()
        config = type(self)._live_mounts.get(mount_path)
        if config is None or config.meta_dir != meta_dir:
            raise VolumeNotMounted(
                f"Cannot flush live Volume: {mount_path} is not registered for meta_dir={meta_dir}.",
            )

        _logger.info("[Volume.fork] flushing live mount %s before snapshot", mount_path)
        if mount_path in type(self)._live_channels:
            # Broker mode: cannot fusermount a broker-owned mount; drain the
            # live queue in place and snapshot without unmounting (identical
            # to the no-/etc/mtab fallback below, minus the warning).
            await run_sync_in_thread(backend.sync_filesystem, mount_path)
            if not await self._confirm_drained(backend, mount_path):
                raise VolumeCommitError(
                    f"refusing to fork volume {self.name!r}: the writeback staging queue at "
                    f"{mount_path} did not confirm drained to object storage. The live mount is "
                    f"intact — retry once uploads catch up."
                )
            self._refuse_lost_writes(backend, mount_path, publishing="a fork")
            return None
        # Non-broker: drain while the mount is live before unmounting.
        # ``umount --flush`` alone polls the queue *before* detach and so misses
        # blocks a passthrough reconcile stages during daemon shutdown (see
        # _commit_unmount), which would let the fork snapshot reference chunks
        # that never reached object storage.
        await run_sync_in_thread(backend.sync_filesystem, mount_path)
        if not await self._confirm_drained(backend, mount_path):
            raise VolumeCommitError(
                f"refusing to fork volume {self.name!r}: the writeback staging queue at "
                f"{mount_path} did not confirm drained to object storage. The live mount is "
                f"intact — retry once uploads catch up."
            )
        self._refuse_lost_writes(backend, mount_path, publishing="a fork")
        try:
            await self._unmount_transport(backend, mount_path, flush=True)
        except VolumeUnmountUnsupportedError as e:
            # No writable /etc/mtab — can't tear the mount down. Drain the
            # writeback queue in place instead and snapshot the live store; if
            # the drain can't be confirmed, refuse rather than fork over chunks
            # that aren't durable yet (same contract as a keep-alive commit).
            _logger.warning(
                "[Volume.fork] %s — draining the live writeback queue in place and snapshotting "
                "without unmounting. To get a clean unmount, add `RUN ln -sf /proc/self/mounts "
                "/etc/mtab` to the task image.",
                e,
            )
            await run_sync_in_thread(backend.sync_filesystem, mount_path)
            if not await self._confirm_drained(backend, mount_path):
                raise VolumeCommitError(
                    f"refusing to fork volume {self.name!r}: could not unmount (no writable "
                    f"/etc/mtab) and the writeback staging queue at {mount_path} did not confirm "
                    f"drained to object storage, so the fork's snapshot could reference chunks that "
                    f"aren't durable yet. The live mount is intact — retry once uploads catch up."
                )
            self._refuse_lost_writes(backend, mount_path, publishing="a fork")
            return None

        proc = type(self)._live_procs.pop(mount_path, None)
        type(self)._live_mounts.pop(mount_path, None)
        type(self)._live_meta.discard(meta_dir)
        if proc is not None:
            if not await _await_proc_exit(proc, timeout):
                _logger.warning("[Volume.fork] client didn't exit in %ss after flush; killing", timeout)
                proc.kill()
                await _await_proc_exit(proc, 5)

        return config

    @_lifecycle_serialized
    async def _commit_keepalive(
        self,
        *,
        mount_path: Optional[str] = None,
        meta_dir: Optional[str] = None,
        message: Optional[str] = None,
        publish_artifact: bool = False,
        artifact_version: Optional[str] = None,
    ) -> "Volume":
        """Serialized entry point for keep-alive commits (see
        :func:`_lifecycle_serialized`); :meth:`_commit_unmount` calls the impl
        directly because it already holds the store's lock."""
        att = self._block_attached
        if att is None:
            return await self._commit_keepalive_impl(
                mount_path=mount_path,
                meta_dir=meta_dir,
                message=message,
                publish_artifact=publish_artifact,
                artifact_version=artifact_version,
            )
        # Block mode. Trim first, so ext4's freed space stops occupying the
        # Volume. By default the snapshot is taken WITHOUT freezing: a live
        # snapshot of the image is crash-consistent (ext4 replays its journal
        # when a fork mounts it) -- measured on dogfood 2026-09-27: every
        # unfrozen snapshot taken under heavy create/append/rename/delete/fsync
        # churn passed journal replay + a full e2fsck -- and freezing cost a
        # 4-7 s write stall per commit. ``freeze=True`` (BlockVolume.commit)
        # takes a clean snapshot instead: the image is frozen until the
        # snapshot is pinned (a client that announces the pin; with an older
        # client, until the whole checkpoint including its drain is done), and
        # the commit refuses to publish if the mount broker's safety auto-thaw
        # released the freeze before that.
        if _block.commit_trim_due(att):
            await run_sync_in_thread(_block.trim, att)
        else:
            _logger.info("[block] commit trim skipped: the last one was under UNION_VOLUME_COMMIT_TRIM_INTERVAL_S ago")
        if not self._block_freeze_next_commit:
            return await self._commit_keepalive_impl(
                mount_path=mount_path,
                meta_dir=meta_dir,
                message=message,
                publish_artifact=publish_artifact,
                artifact_version=artifact_version,
            )
        self._block_freeze_next_commit = False
        backend = self._backend()
        # Drain first (a soft watermark) so the frozen drain inside the
        # checkpoint only covers writes since.
        await self._confirm_drained(backend, self._live_mount_path(mount_path))
        await run_sync_in_thread(_block.freeze, att, True)
        thawed = False

        async def _thaw_or_refuse() -> None:
            nonlocal thawed
            thawed = True
            info = await run_sync_in_thread(_block.freeze, att, False)
            if info.auto_thawed:
                raise VolumeCommitError(
                    f"refusing to publish a frozen checkpoint of block volume {self.name!r}: the mount "
                    f"broker auto-thawed the filesystem before the snapshot finished (the freeze outlived "
                    f"uvolBroker.blockFreezeMax), so it is not a clean snapshot. The live mount is intact; "
                    f"retry, commit without freeze= (crash-consistent), or raise blockFreezeMax."
                )

        try:
            return await self._commit_keepalive_impl(
                mount_path=mount_path,
                meta_dir=meta_dir,
                message=message,
                publish_artifact=publish_artifact,
                artifact_version=artifact_version,
                _after_snapshot=_thaw_or_refuse,
            )
        finally:
            if not thawed:
                await run_sync_in_thread(_block.freeze, att, False)

    async def _commit_keepalive_impl(
        self,
        *,
        mount_path: Optional[str] = None,
        meta_dir: Optional[str] = None,
        message: Optional[str] = None,
        publish_artifact: bool = False,
        artifact_version: Optional[str] = None,
        _after_snapshot: Optional[Callable[[], Awaitable[None]]] = None,
    ) -> "Volume":
        """Drain writeback, then snapshot + publish the live index — without
        unmounting. The keep-alive counterpart to :meth:`_commit_unmount`,
        and the engine behind :meth:`RWVolume.commit` and the background
        checkpoint loop.

        The sequence is: ``syncfs`` (push page cache into the juicefs
        client) → drain the writeback staging queue to object storage →
        snapshot the live metadata index → upload it. Draining means the
        published snapshot references chunks that are actually durable, so
        the returned :class:`Volume` is safe to hand to a downstream task.

        Raises :class:`VolumeCommitError` if the writeback drain cannot be
        confirmed (timed out, or the mount is wedged/unobservable) — rather
        than publish a snapshot over chunks that aren't durable yet. The live
        mount is intact; the caller (e.g. a periodic checkpoint loop) should
        treat this as "skip this checkpoint, retry later", not as data loss.

        Returns a new ``Volume`` with the same ``name`` / ``bucket`` /
        ``storage`` / ``metadata_store_type`` as ``self``, a fresh ``index``
        pointing at the uploaded snapshot, and ``parent_produced_by`` linking
        to the version it snapshots over. ``self`` stays mounted and writable.

        Note: the drain is a *soft* watermark — it waits for everything
        staged at poll time to upload, but writes that keep arriving during
        the drain may extend it (and land in subsequent snapshots). There is
        no "branching" the way :meth:`fork` implies; future writes continue
        on the same mount.
        """
        # Default to where this handle is mounted (recorded by mount()).
        # One resolution rule for every live-mount op in this method (syncfs,
        # drain, stats, checkpoint verb): explicit arg first, then where this
        # handle is mounted, then the per-volume default — via
        # ``_live_mount_path``. A second, active-first resolution here used to
        # let an explicit ``mount_path`` argument silently target one mount
        # with the snapshot (``meta_dir``) and a different one with the drain.
        mount_path = self._live_mount_path(mount_path)
        meta_dir = self._live_meta_dir(meta_dir)
        backend = self._backend()
        # Push page cache into the juicefs client so written data materializes as
        # slices in the metadata store and blocks in the writeback staging queue.
        await run_sync_in_thread(backend.sync_filesystem, mount_path)

        # A keep-alive checkpoint snapshots the LIVE store and stays mounted, so
        # unlike ``_commit_unmount`` there is no subsequent ``umount --flush`` to
        # force durability — the writeback drain is the *only* guarantee that the
        # chunks this snapshot references are actually in object storage.
        #
        # Crucially, the drain runs *after* the snapshot is sealed, not before.
        # Draining first and snapshotting second leaves a TOCTOU window: writes
        # landing between the drain and the ``SAVE`` get their slice references
        # captured in the snapshot while their blocks are still staging, so a
        # later hard-kill before those blocks upload turns them into permanent
        # dangling references (EIO/404 on read in every fork that inherits this
        # snapshot). By draining *after* the snapshot, the drain is guaranteed to
        # cover exactly the blocks the snapshot references (every captured slice
        # was created before the SAVE, hence staged before the drain begins);
        # writes arriving after the SAVE aren't in this snapshot, so it doesn't
        # matter that their blocks may still be staging. The drain is wired in as
        # ``before_upload`` so it gates the publish: if it can't confirm drainage
        # (timeout, or an unobservable/wedged mount) it raises, the local
        # snapshot is discarded, and nothing is published. The live data is
        # intact; the caller treats this as "skip this checkpoint, retry later".
        async def _drain_or_refuse() -> None:
            if not await self._confirm_drained(backend, mount_path):
                raise VolumeCommitError(
                    f"refusing to publish a keep-alive checkpoint for volume {self.name!r}: the "
                    f"writeback staging queue at {mount_path} did not confirm drained to object "
                    f"storage (timed out, or the mount is wedged/unobservable). Publishing now would "
                    f"seal a snapshot referencing chunks that aren't durable yet, which a later "
                    f"hard-kill would lose. The live mount is intact — retry once uploads catch up."
                )
            self._refuse_lost_writes(backend, mount_path, publishing="a keep-alive checkpoint")

        # Read usedSpace / totalInodes from the LIVE mount (it stays mounted
        # here) before snapshotting — juicefs holds the authoritative counters
        # in mount-proc memory and flushes them to the metadata engine lazily,
        # so querying the engine is unreliable. Same rationale as
        # ``_commit_unmount`` / ``fork``; keeps keep-alive checkpoints from
        # publishing versions with null size/inode stats.
        used_bytes, inode_count = self._seal_stats(backend, mount_path)
        if self.metadata_store_type == "badger" and not backend.supports_checkpoint():
            # No legacy fallback exists for badger: the orchestrated path
            # below snapshots the store from a second process, and a live
            # badger directory is single-process (locked by the mount daemon).
            raise VolumeCommitError(
                f"volume {self.name!r} uses the badger metadata store, which requires a juicefs "
                f"binary with the in-client checkpoint verb for keep-alive commits; the resolved "
                f"binary does not support it. The live mount is intact."
            )
        if backend.supports_checkpoint() and backend.store(self._store_type()).name in METADATA_STORE_TYPES:
            # In-client checkpoint verb: FlushAll -> engine snapshot -> drain
            # (after the snapshot), all inside the mount daemon. Replaces the
            # orchestrated flush + snapshot + .stats-polling drain below with
            # one atomic, TOCTOU-free operation. syncfs still runs first: the
            # verb flushes client-side writers, not the kernel page cache.
            if _after_snapshot is None:
                new_index, index_bytes, metadata_path = await self._checkpoint_via_verb_and_upload(
                    mount_path=mount_path, tmp_prefix="vol-checkpoint-"
                )
            else:
                new_index, index_bytes, metadata_path = await self._checkpoint_via_verb_and_upload(
                    mount_path=mount_path,
                    tmp_prefix="vol-checkpoint-",
                    after_snapshot=_after_snapshot,
                )
        else:
            before_upload: Callable[[], Awaitable[None]] = _drain_or_refuse
            if _after_snapshot is not None:
                hook = _after_snapshot

                async def _after_then_drain() -> None:
                    await hook()
                    await _drain_or_refuse()

                before_upload = _after_then_drain
            new_index, index_bytes, metadata_path = await self._snapshot_and_upload_index(
                meta_dir=meta_dir, tmp_prefix="vol-checkpoint-", before_upload=before_upload
            )
        # Keep-alive snapshot: a new sealed version produced by this action;
        # parent is the version it snapshots over.
        v = Volume(
            name=self.name,
            bucket=self.bucket,
            storage=self.storage,
            region=self.region,
            endpoint=self.endpoint,
            # A keepalive commit is the same volume, sealed.
            chunk_prefix=self.chunk_prefix,
            index=new_index,
            metadata_store_type=self.metadata_store_type,
            block_size=self.block_size,
            block_journal_blocks=self.block_journal_blocks,
            block_mount_path=self.block_mount_path,
            metadata_prefix=self.metadata_prefix,
            chunk_branch=self.chunk_branch,
            used_bytes=used_bytes,
            inode_count=inode_count,
            index_bytes=index_bytes,
            message=message,
            produced_by=_current_action_ref(locator=metadata_path),
            parent_produced_by=self.produced_by,
            artifact=self.artifact,
            last_published_artifact_name=self.last_published_artifact_name,
            last_published_artifact_version=self.last_published_artifact_version,
        )
        if publish_artifact:
            await self._publish_seal_as_artifact(v, version=artifact_version, mount_path=mount_path)
        await _publish_metadata(v)
        await self._settle_chain_commit(mount_path, confirm=True)
        return v

    async def _publish_seal_as_artifact(
        self,
        v: "Volume",
        *,
        version: Optional[str],
        mount_path: Optional[str],
    ) -> None:
        """Imperatively publish the freshly sealed ``v`` to the artifact
        registry (``publish_artifact=True`` on commit/finalize — the
        returned-as-output path declares on the Outputs envelope instead and
        never comes through here).

        Best-effort with the same contract as :func:`_publish_metadata`: a
        registry hiccup warns and never fails the seal — the sealed value is
        durable and locator-addressable regardless; only its registry entry is
        missing (an "unpushed" seal). ``AlreadyExists`` counts as success:
        versions default to the seal's identity hash, so republishing the same
        seal is idempotent. Local-mode executions skip publishing entirely.

        Stamps ``v`` (its own ``published_artifact_version`` plus the rolling
        last-published pointer) before the create call, so the value stored in
        the registry names its own version rather than the previous one. A
        failed publish restores the old fields. On success the pointer is also
        mirrored onto ``self`` so subsequent seals from this live handle chain
        their parent edges correctly.
        """
        tctx = flyte.ctx()
        if tctx is not None and getattr(tctx, "mode", "remote") == "local":
            _logger.info("[Volume] local execution — skipping artifact publish for volume %r", v.name)
            return
        intent = v.artifact or VolumeArtifact(name=v.name)
        ver = version or _volume_identity_hash(v)
        previous = (
            v.published_artifact_version,
            v.last_published_artifact_name,
            v.last_published_artifact_version,
        )
        try:
            import flyte.artifacts as flyte_artifacts

            card = await self._build_artifact_card(v, mount_path)
            kwargs: Dict[str, Any] = {}
            parent = v._artifact_parent(intent.name)
            # Parent lineage arrived with `Artifact.create(parents=...)`. The
            # typed edge is spelled `ArtifactVersionId` on current SDKs and was
            # `ArtifactParent` on the first release that had it; either export
            # means the running SDK understands parents, and neither means it
            # predates them — publish without the edge.
            if parent is not None and (
                hasattr(flyte_artifacts, "ArtifactVersionId") or hasattr(flyte_artifacts, "ArtifactParent")
            ):
                kwargs["parents"] = [parent]
            # The parent edge above was read off the previous pointer; from
            # here on v describes itself as this publish, so the payload the
            # registry stores carries its own version.
            v.published_artifact_version = ver
            v.last_published_artifact_name = intent.name
            v.last_published_artifact_version = ver
            await create_volume_artifact(
                v,
                name=intent.name,
                version=ver,
                description=intent.description,
                attrs=v._artifact_attrs(intent),
                card=card,
                **kwargs,
            )
        except Exception as e:
            if not _is_already_exists(e):
                _logger.warning(
                    "[Volume] failed to publish seal of volume %r as artifact %r version %s; "
                    "the sealed volume itself is durable and locator-addressable",
                    v.name,
                    intent.name,
                    ver,
                    exc_info=True,
                )
                (
                    v.published_artifact_version,
                    v.last_published_artifact_name,
                    v.last_published_artifact_version,
                ) = previous
                return
            _logger.info(
                "[Volume] artifact %r version %s already exists — treating republish as success",
                intent.name,
                ver,
            )
        except BaseException:
            # Cancelled mid-publish: whether the registry got it is unknown,
            # so nothing claims it, as for a failed publish.
            (
                v.published_artifact_version,
                v.last_published_artifact_name,
                v.last_published_artifact_version,
            ) = previous
            raise
        # The live handle drives any subsequent seals; carry the pointer so
        # their parent edges chain off this publish.
        self.last_published_artifact_name = intent.name
        self.last_published_artifact_version = ver

    async def _build_artifact_card(self, v: "Volume", mount_path: Optional[str]):
        """Render + upload the artifact card for a published seal: a summary
        of the sealed version, with the live volume-report charts embedded
        when reporting is enabled on this mount. Best-effort — returns ``None``
        rather than ever failing the publish over presentation.
        """
        try:
            from flyte.artifacts import Card

            return await Card.create_from.aio(
                content=self._render_artifact_card_html(v, mount_path), format="html", card_type="data"
            )
        except Exception as e:
            _logger.debug("[Volume] could not build artifact card: %s", e)
            return None

    def _render_artifact_card_html(self, v: "Volume", mount_path: Optional[str]) -> str:
        import html as _html

        def esc(x: object) -> str:
            return _html.escape(str(x))

        rows = [("Volume", v.name), ("Metadata store", v.metadata_store_type or "unrecorded")]
        if v.message:
            rows.append(("Seal message", v.message))
        if v.used_bytes is not None:
            rows.append(("Used bytes", f"{v.used_bytes:,}"))
        if v.inode_count is not None:
            rows.append(("Inodes", f"{v.inode_count:,}"))
        if v.index_bytes is not None:
            rows.append(("Index bytes", f"{v.index_bytes:,}"))
        if v.locator:
            rows.append(("Locator", v.locator))
        if v.produced_by is not None:
            rows.append(("Produced by", f"{v.produced_by.run_name or ''}/{v.produced_by.name or ''}"))
        table = "".join(
            f'<tr><td style="padding:2px 12px 2px 0;color:#666;white-space:nowrap">{esc(k)}</td>'
            f'<td style="padding:2px 0;font-family:monospace;word-break:break-all">{esc(val)}</td></tr>'
            for k, val in rows
        )
        report_html = ""
        reporter = type(self)._live_reports.get(mount_path or "")
        if reporter is not None:
            try:
                report_html = reporter.render()  # type: ignore[attr-defined]
            except Exception as e:
                _logger.debug("[Volume] card: report render failed: %s", e)
        return (
            '<div style="font-family:system-ui,sans-serif;font-size:13px">'
            f"<h3 style='margin:0 0 8px'>Volume {esc(v.name)}</h3>"
            f"<table style='border-collapse:collapse'>{table}</table>"
            f"{report_html}"
            "</div>"
        )

    async def migrate_metadata_store_type(
        self,
        new_metadata_store_type: str,
        *,
        meta_dir: Optional[str] = None,
        new_meta_dir: Optional[str] = None,
    ) -> "Volume":
        """Re-host this Volume's metadata on ``new_metadata_store_type``
        without copying data chunks.

        ``new_metadata_store_type`` must differ from the current store type.
        The full namespace is exported and re-imported into a fresh meta
        store pointing at the *same* bucket. Chunks are addressed by stable
        IDs that are preserved across the migration, so no chunk traffic is
        required.

        The returned Volume has a fresh ``index`` (snapshot of the loaded
        meta store), ``parent_produced_by`` linking to the pre-migration
        version, the same ``bucket`` / ``storage`` / ``name``, and the new
        ``metadata_store_type``.

        Intent is *migration*, not fork: the old store is meant to be
        retired. As a defense against accidental concurrent use, the loaded
        store's chunk-slice / inode / session counters are advanced by a
        random offset (same mechanism as :meth:`fork`) so that even if the
        old store is still mounted somewhere, its writes can't collide with
        the migrated store's writes in shared object-store keys.

        Does not require a FUSE mount on either side. Safe to call from any
        task pod running the Volume runtime (Redis tooling is only needed if
        one of the stores is ``"redis"``).
        """
        meta_dir = meta_dir if meta_dir is not None else self._default_meta_dir()
        backend = self._backend()
        src_type = self._store_type()
        if new_metadata_store_type == src_type:
            raise VolumeMigrateNoop(
                f"Source and destination store types are both {new_metadata_store_type!r}; nothing to migrate.",
            )
        if self.index is None:
            raise VolumeNoIndex("Cannot migrate metadata: this Volume has no index. Was it ever committed?")

        src_store = backend.store(src_type)
        new_store = backend.store(new_metadata_store_type)

        src_meta = Path(meta_dir) / "src"
        src_meta.mkdir(parents=True, exist_ok=True)
        _logger.info("[Volume.migrate_metadata_store_type] downloading source index %s", self.index.path)
        with tempfile.NamedTemporaryFile(
            prefix="vol-migrate-src-", suffix="-" + src_store.published_filename(), delete=False
        ) as tmp:
            src_download = tmp.name
        await _download_index(self.index, src_download)
        if src_store.name == "badger" and _chain.is_chain_manifest(src_download):
            await self._materialize_chain(
                _chain.read_chain(src_download), backend=backend, store=src_store, meta_dir=str(src_meta)
            )
        else:
            await run_sync_in_thread(src_store.materialize, src_download, str(src_meta))

        # ``new_meta_dir`` defaults to a sibling subdir under the same emptyDir-backed
        # parent as ``meta_dir``. Keeping both under the same writable mount avoids
        # read-only rootfs surprises (e.g. /var/lib is RO in some base images).
        new_meta = Path(new_meta_dir or str(Path(meta_dir) / "new"))
        new_meta.mkdir(parents=True, exist_ok=True)

        with tempfile.NamedTemporaryFile(prefix="vol-migrate-", suffix=".bin", delete=False) as f:
            dump_path = f.name

        src_handle: Optional[_MetadataStoreHandle] = None
        new_handle: Optional[_MetadataStoreHandle] = None
        cleanup_paths: list[str] = [dump_path]
        try:
            src_handle = await src_store.start(str(src_meta))

            src_meta_url = src_store.meta_url(str(src_meta), src_handle)
            _logger.info("[Volume.migrate_metadata_store_type] dump %s -> %s", src_meta_url, dump_path)
            await backend.dump_metadata(src_meta_url, dump_path)

            # Stop src store before starting dst — both may want :6379 etc.
            if src_handle is not None:
                await src_store.stop(src_handle, timeout=10.0)
                src_handle = None

            new_handle = await new_store.start(str(new_meta))

            new_meta_url = new_store.meta_url(str(new_meta), new_handle)
            _logger.info("[Volume.migrate_metadata_store_type] load %s <- %s", new_meta_url, dump_path)
            await backend.load_metadata(new_meta_url, dump_path)

            # Flush the loaded namespace to its on-disk form and stop the
            # daemon (if any) so we get a stable file to snapshot.
            await new_store.flush(str(new_meta), new_handle)
            if new_handle is not None:
                await new_store.stop(new_handle, timeout=10.0)
                new_handle = None

            snapshot_path = await new_store.snapshot(str(new_meta), "vol-migrate-")
            cleanup_paths.append(snapshot_path)

            # Disjoint the migrated store's allocator space from the source
            # store's. See :meth:`Volume.fork` for the rationale: even though
            # migration intends the source to be retired, defense in depth.
            offset = _random_fork_offset()
            _logger.info("[Volume.migrate_metadata_store_type] disjoint counter offset=%d", offset)
            await new_store.disjoint_fork_counters(snapshot_path, offset)

            index_path, metadata_path = _new_version_paths(
                _version_output_root("upload a migrated Volume index", self), new_store.published_filename()
            )
            index_bytes = os.path.getsize(snapshot_path)
            # No hash_method — see fork()'s upload site for why.
            new_file: File = await _upload_to(snapshot_path, index_path)
            # Migration republishes the index under a new store — a new sealed
            # version produced by this action.
            v = Volume(
                name=self.name,
                bucket=self.bucket,
                storage=self.storage,
                region=self.region,
                endpoint=self.endpoint,
                index=new_file,
                metadata_store_type=new_metadata_store_type,
                block_size=self.block_size,
                block_journal_blocks=self.block_journal_blocks,
                block_mount_path=self.block_mount_path,
                metadata_prefix=self.metadata_prefix,
                # Re-hosting the metadata moves no chunks -- same bucket, same
                # stable chunk IDs -- so the storage identity must survive it.
                # Dropping it would make `family` fall back to `name` and
                # silently orphan the local cache this volume already warmed.
                # (The field landed on main after this branch forked.)
                chunk_prefix=self.chunk_prefix,
                chunk_branch=self.chunk_branch,
                index_bytes=index_bytes,
                produced_by=_current_action_ref(locator=metadata_path),
                parent_produced_by=self.produced_by,
                artifact=self.artifact,
                last_published_artifact_name=self.last_published_artifact_name,
                last_published_artifact_version=self.last_published_artifact_version,
            )
            await _publish_metadata(v)
            return v
        finally:
            if src_handle is not None:
                await src_store.stop(src_handle, timeout=5.0)
            if new_handle is not None:
                await new_store.stop(new_handle, timeout=5.0)
            for path in cleanup_paths:
                try:
                    os.unlink(path)
                except OSError:
                    pass


# Map a bucket URI scheme to the JuiceFS ``--storage`` backend identifier.
# (JuiceFS spellings: s3, gs = Google Cloud Storage, wasb = Azure Blob.) These
# identifiers are JuiceFS-specific — flyte.storage models providers (S3/GCS
# config + fsspec protocols), not JuiceFS' --storage names — so the mapping
# lives here.
_SCHEME_TO_STORAGE: dict[str, StorageBackend] = {
    "s3": "s3",
    "gs": "gs",
    "gcs": "gs",
    "abfs": "wasb",
    "abfss": "wasb",
    "wasb": "wasb",
    "wasbs": "wasb",
}


def _default_s3_endpoint() -> Optional[str]:
    """The S3-compatible endpoint the ambient environment points at, or ``None``.

    ``$AWS_ENDPOINT_URL`` is the AWS SDK convention; ``$FLYTE_AWS_ENDPOINT`` is
    what propeller injects into task pods on dataplanes whose object store is
    configured with access keys (MinIO, RustFS, Ceph RGW, localstack). Empty
    means AWS proper.
    """
    for var in ("AWS_ENDPOINT_URL", "FLYTE_AWS_ENDPOINT"):
        v = (os.environ.get(var) or "").strip()
        if v:
            return v.rstrip("/")
    return None


def _infer_storage(bucket: str) -> StorageBackend:
    """Infer the JuiceFS object-store backend (``--storage``) from a bucket URI scheme.

    ``s3://`` → ``s3``; ``gs://`` / ``gcs://`` → ``gs`` (Google Cloud Storage);
    ``abfs(s)://`` / ``wasb(s)://`` → ``wasb`` (Azure Blob). Falls back to ``s3``
    for path-style endpoints (e.g. ``http(s)://…`` localstack/MinIO) and any
    unrecognized scheme, preserving the historical default.
    """
    scheme = bucket.split("://", 1)[0].lower() if "://" in bucket else ""
    return _SCHEME_TO_STORAGE.get(scheme, "s3")


# flyte hands Azure buckets as ADLS-Gen2 / Hadoop-style URIs
#   abfs(s)://<container>@<account>.dfs.core.windows.net/<prefix>
# (``wasb(s)://`` with either ``.dfs`` or ``.blob`` host is also accepted).
# JuiceFS' ``wasb`` driver can't parse those; per its docs the bucket is
#   https://<container>.<endpoint>   (endpoint = core.windows.net)
# It takes ONLY the leading host label as the container and derives the storage
# account from credentials (``--access-key`` / ``AZURE_STORAGE_CONNECTION_STRING``),
# never from the host — so the account must be dropped from the bucket URL.
_AZURE_BUCKET_RE = re.compile(
    r"^(?:abfss?|wasbs?)://(?P<container>[^@/]+)@(?P<account>[^./]+)\.(?:dfs|blob)\.core\.windows\.net(?P<prefix>/.*)?$"
)


def _azure_account(bucket: str) -> Optional[str]:
    """Storage account name parsed from an Azure ADLS-Gen2 bucket URI, else ``None``.

    JuiceFS' ``wasb`` Workload/Managed Identity path builds the blob endpoint as
    ``https://<account>.blob.core.windows.net`` and takes ``<account>`` from
    ``--access-key`` (the account is dropped from the bucket host by
    :func:`_client_bucket_uri`). Returns ``None`` for non-Azure buckets (S3/GCS),
    where no ``--access-key`` is passed.
    """
    m = _AZURE_BUCKET_RE.match(bucket)
    return m.group("account") if m else None


def _stop_cred_server(server) -> None:
    """Stop a loopback credential endpoint, swallowing anything it raises.

    Called on teardown paths that are already handling a failure, where a
    second exception would mask the first.
    """
    if server is None:
        return
    try:
        server.stop()
    except Exception as e:  # pragma: no cover - defensive
        _logger.warning("[Volume] could not stop the credential endpoint: %s", e)


def _bucket_name(bucket: str) -> str:
    """The bucket (or container) name out of a storage URI.

    ``s3://my-bucket/volumes`` -> ``my-bucket``. Used to build an S3 ARN, where
    the bucket is the resource and any path belongs in the key, not the ARN's
    bucket part.
    """
    rest = bucket.split("://", 1)[1] if "://" in bucket else bucket
    # Azure's abfss://<container>@<account>.../prefix: the container is what
    # plays the bucket's role.
    return rest.split("/", 1)[0].split("@", 1)[0]


def _bucket_subpath(uri: str) -> str:
    """The path *inside* the bucket, with no leading or trailing slash.

    ``s3://my-bucket/volumes/versions`` -> ``volumes/versions``; a bucket root
    -> ``""``.
    """
    rest = uri.split("://", 1)[1] if "://" in uri else uri
    _, _, path = rest.partition("/")
    return path.strip("/")


def _client_bucket_uri(bucket: str, storage: str, region: Optional[str] = None, endpoint: Optional[str] = None) -> str:
    """Translate a clean storage URI into the host-style form JuiceFS expects.

    * S3 ``s3://my-bucket/prefix`` → ``https://s3.{region}.amazonaws.com/my-bucket/prefix``.
      ``region`` is the Volume's pinned region when set, else the ambient
      ``AWS_REGION`` / ``AWS_DEFAULT_REGION`` (falling back to ``us-east-1``).
      Behind an S3-compatible endpoint -- the Volume's pinned ``endpoint``, else
      the ambient one (see :func:`_default_s3_endpoint`) -- the path-style
      ``{endpoint}/my-bucket/prefix`` form instead, which JuiceFS' s3 driver
      resolves against that host rather than against AWS.
    * Azure ``abfs(s)://<container>@<account>.dfs.core.windows.net/prefix`` →
      ``https://<container>.blob.core.windows.net/prefix``. JuiceFS' ``wasb`` driver
      rejects the raw ``abfs://`` scheme, takes only the leading label as the
      container, and gets the account from credentials — so the account is dropped
      from the host (embedding it produces a malformed endpoint).
    * Otherwise pass-through — JuiceFS consumes ``gs://`` (GCS) bucket URIs directly.
    """
    if storage == "s3" and bucket.startswith("s3://"):
        rest = bucket[len("s3://") :]
        endpoint = endpoint or _default_s3_endpoint()
        if endpoint:
            return f"{endpoint.rstrip('/')}/{rest}"
        region = region or os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION") or "us-east-1"
        return f"https://s3.{region}.amazonaws.com/{rest}"
    if storage == "wasb":
        m = _AZURE_BUCKET_RE.match(bucket)
        if m:
            prefix = m.group("prefix") or ""
            return f"https://{m.group('container')}.blob.core.windows.net{prefix}"
    return bucket


def _require_task_context(purpose: str):
    """Return :func:`flyte.ctx` or raise with a caller-specific message."""
    # Outside a task flyte.ctx() returns a falsy null context (all fields None),
    # not None — truthiness is the documented way to detect an active context.
    tctx = flyte.ctx()
    if not tctx:
        raise NotInTaskContextError(
            "NotInTaskContext",
            f"Cannot {purpose}: no active task context. Call it from inside a Flyte task, or (for a "
            f"process that is not a task) set ${_METADATA_PREFIX_ENV} to an object-store prefix for its "
            "Volume versions.",
        )
    return tctx


async def create_volume_artifact(v: "Volume", *, name: str, version: str, **kwargs: Any) -> Any:
    """Register the sealed ``v`` in the artifact service as artifact ``name`` version ``version``, kind
    :data:`VOLUME_ARTIFACT_KIND`. ``kwargs`` are ``flyte.remote.Artifact.create``'s (description, attrs,
    card, parents). Raises what the service raises, ``AlreadyExists`` included (see :func:`_is_already_exists`).
    """
    from flyte.remote import Artifact as RemoteArtifact

    return await RemoteArtifact.create.aio(
        v,
        name=name,
        version=version,
        # Any: flyte's Kind literal names its own three kinds only.
        kind=cast(Any, VOLUME_ARTIFACT_KIND),
        python_type=Volume,
        **kwargs,
    )


def _volume_identity_hash(v: "Volume") -> str:
    """Content-identity hash for a Volume — the sha256 stamped on its literal
    (cache / trace-memo key) and the default artifact version for a published
    seal.

    A Volume version is identified by the committed metadata index it points at
    (content-addressable) plus where its chunks live — its ``index`` path,
    ``bucket``, ``storage`` and ``name``. It is NOT identified by its
    provenance (``produced_by`` / ``parent_produced_by`` / ``message``) or
    publication state (``artifact`` / ``*_artifact_version``), which are
    metadata that don't change the bytes a consumer sees.

    Flyte uses ``Literal.hash`` as the cache / ``@flyte.trace`` memo key when
    set (see ``flyte._internal.runtime.convert.generate_inputs_repr_for_literal``),
    falling back to serializing the whole literal otherwise. Hashing identity
    ONLY means the same version hashes identically whether it's the live value
    or one restored from a recorded trace output — where ``to_literal`` stamps
    ``produced_by.output_name`` onto the output but not onto the live value.
    Without this, threading a Volume through a traced function changes the
    input hash on a retry and silently breaks memoization (every span past the
    first re-runs). Mirrors how File/Dir hash on their path.

    As the default artifact version: each seal uploads its index to a fresh
    path, so the hash is unique per seal yet deterministic for a given seal —
    republishing the same sealed value is idempotent (``AlreadyExists``).
    """
    index_path = v.index.path if v.index is not None else ""
    parts = (v.kind, v.name or "", v.bucket or "", v.storage or "", index_path)
    return hashlib.sha256("\x1f".join(parts).encode("utf-8")).hexdigest()


def _normalize_artifact_intent(artifact: Any, *, volume_name: str) -> Optional["VolumeArtifact"]:
    """Coerce the ``artifact=`` argument of :meth:`Volume.new` / ``fork`` into
    a :class:`VolumeArtifact`, or ``None`` for "no identity".

    Accepts ``True`` (reuse the volume name), a string (the artifact name), a
    :class:`VolumeArtifact`, or a ``flyte.artifacts.Metadata``. A ``Metadata``
    must not carry a ``version`` or ``card`` (both are per-seal on volumes —
    see :class:`VolumeArtifact`), and its ``kind`` must be unset, ``"volume"``
    or ``"data"`` (what a volume was before it had a kind of its own): a
    volume artifact is published as kind ``"volume"`` whichever of those it
    is, and a deliberate override goes through the reserved ``attrs`` key
    like everywhere else.
    """
    if artifact is None or artifact is False:
        return None
    if artifact is True:
        return VolumeArtifact(name=volume_name)
    if isinstance(artifact, str):
        return VolumeArtifact(name=artifact)
    if isinstance(artifact, VolumeArtifact):
        return artifact

    from flyte.artifacts import Metadata

    if isinstance(artifact, Metadata):
        if artifact.version:
            raise ValueError(
                "artifact=Metadata(version=...) is not supported on a Volume: versions are "
                "per-seal — the volume's identity hash by default, or artifact_version= on "
                "commit()/finalize()."
            )
        if artifact.card is not None:
            raise ValueError(
                "artifact=Metadata(card=...) is not supported on a Volume: cards are rendered "
                "per seal from the live volume report."
            )
        if artifact.kind not in (None, VOLUME_ARTIFACT_KIND, "data"):
            raise ValueError(f"a Volume artifact is kind={VOLUME_ARTIFACT_KIND!r}, not {artifact.kind!r}.")
        import dataclasses

        from flyte.artifacts._metadata import resolve_attrs

        # The kind= field is dropped: the publish stamps the volume kind. A
        # reserved key written into attrs by hand is deliberate and is kept,
        # with the same precedence as flyte-sdk itself.
        attrs = resolve_attrs(dataclasses.replace(artifact, kind=None))
        return VolumeArtifact(
            name=artifact.name,
            description=artifact.description,
            attrs=dict(attrs) if attrs else None,
        )
    raise TypeError(
        f"artifact= accepts True, a name string, a VolumeArtifact, or flyte.artifacts.Metadata; "
        f"got {type(artifact).__name__!r}"
    )


def _current_action_ref(locator: Optional[str] = None, output_name: Optional[str] = None) -> Optional["ActionRef"]:
    """Provenance for the action executing right now, or ``None`` when there
    is no task context (e.g. local construction).

    Reseal operations (commit / fork / finalize) call this to stamp
    ``produced_by`` on the version they publish — they run in the task body,
    so the action context is available. ``locator`` is the metadata object
    path the new version is being published at. ``output_name`` is left
    ``None`` here (unknown until output serialization); the type transformer
    fills it in.
    """
    tctx = flyte.ctx()
    if not tctx or getattr(tctx, "action", None) is None:
        if locator is None:
            return None
        # A version published outside a task (an app, a sidecar, a script): no
        # action to name, but its locator is the only address of the version
        # and must survive.
        return ActionRef(name=f"process:{socket.gethostname()}", locator=locator)
    return ActionRef.from_action_id(tctx.action, output_name=output_name, locator=locator)


async def _upload_to(local_path: str, remote: str) -> File:
    """Upload ``local_path`` to ``remote``. ``File.from_local`` needs
    ``flyte.init()``, which a task has and an app, a sidecar or a script may
    not; the object-store write itself does not, so fall back to it."""
    try:
        return await File.from_local(local_path, remote_destination=remote)
    except InitializationError:
        await _flyte_storage.put(local_path, remote)
        return File(path=remote)


def _version_output_root(purpose: str, vol: Optional["Volume"] = None) -> str:
    """Where a new version's index and metadata objects go.

    ``vol.metadata_prefix`` when set; else, inside a task, the running
    action's output path; else (an app, a sidecar, a script)
    ``$UNION_VOLUME_METADATA_PREFIX`` and then ``<bucket>/versions``. Only
    with no volume to derive from and no task does it raise.
    """
    if vol is not None and vol.metadata_prefix:
        return vol.metadata_prefix
    if not flyte.ctx():
        prefix = os.environ.get(_METADATA_PREFIX_ENV)
        if prefix:
            return prefix
        if vol is not None and vol.bucket:
            return f"{vol.bucket.rstrip('/')}/versions"
    return getattr(_require_task_context(purpose), "output_path", None)


def _new_version_paths(output_root: str, index_filename: str) -> "tuple[str, str]":
    """Allocate object-store paths for a new published Volume version.

    Returns ``(index_path, metadata_path)`` — the juicefs index snapshot and
    the Volume-value metadata object — sharing a unique token so they're
    co-located under the action's metadata directory (next to ``inputs.pb`` /
    ``outputs.pb``). That bucket has the same lifecycle and access scope as the
    action's other artifacts, which is the right home for the namespace pointer:
    chunks live in ``bucket=`` (offload storage); the *pointer* to them, and the
    lineage record, are action metadata.
    """
    import flyte.storage as storage

    base = storage.join(output_root, "volumes", uuid.uuid4().hex)
    return f"{base}-{index_filename}", f"{base}.metadata.json"


def _is_already_exists(e: BaseException) -> bool:
    """Whether an artifact-service error is ALREADY_EXISTS, duck-typed across
    client stacks (gRPC exposes ``.code()``, Connect-style errors a ``.code``
    attribute; both stringify to something naming the code)."""
    code = getattr(e, "code", None)
    try:
        code = code() if callable(code) else code
    except Exception:
        code = None
    text = f"{code} {e}".lower()
    return "already_exists" in text or "alreadyexists" in text or "already exists" in text


async def _publish_metadata(volume: "Volume") -> None:
    """Persist the full Volume value as a JSON metadata object at its
    ``produced_by.locator``.

    This object *is* the unit of lineage: it carries this version's ``index``
    (data), ``produced_by`` (action + logs), stats, message, and
    ``parent_produced_by`` (the next hop). Walking ``parent_produced_by.locator``
    reconstructs the whole history offline. Best-effort — a failed write is
    logged and swallowed, since the value still rides on the wire; only this
    version's discoverability as an *ancestor* is lost, never correctness.
    """
    locator = volume.produced_by.locator if volume.produced_by else None
    if not locator:
        return
    import flyte.storage as storage

    try:
        await storage.put_stream(volume.model_dump_json().encode("utf-8"), to_path=locator)
    except Exception:
        _logger.warning("[Volume] failed to publish metadata object at %s", locator, exc_info=True)


def _default_bucket() -> str:
    """Derive the default volume bucket from the active task context.

    Constructs ``{stable-prefix}/{project}/{domain}/volumes`` where the
    stable-prefix is whatever Flyte's ``raw_data_path`` is rooted at — i.e.
    everything *before* the project segment, so any org-level subprefix
    (e.g. ``s3://foo-bucket/xy/``) is preserved.
    """
    tctx = flyte.ctx()
    if not tctx:
        env = os.environ.get(_BUCKET_ENV)
        if env:
            return env
        raise NonRecoverableError(
            "A new Volume needs a bucket: pass `bucket=`, set $UNION_VOLUME_BUCKET, or create it "
            "inside a task (the bucket is then derived from raw_data_path)."
        )

    project = tctx.action.project
    domain = tctx.action.domain
    raw = tctx.raw_data_path.path
    if not project or not domain:
        raise NonRecoverableError(
            f"Cannot derive default bucket: task context is missing project/domain "
            f"(project={project!r}, domain={domain!r}). Pass `bucket=` explicitly."
        )

    marker = f"/{project}/{domain}/"
    idx = raw.find(marker)
    if idx < 0:
        raise NonRecoverableError(
            f"Cannot derive default bucket: raw_data_path={raw!r} doesn't contain "
            f"/{project}/{domain}/. Pass `bucket=` explicitly."
        )
    base = raw[:idx]
    return f"{base}/{project}/{domain}/volumes"


def _random_fork_offset() -> int:
    """Return a random offset in ``[2³², 2³² + 2⁵⁶)`` — the *desired* fork
    offset, before any counter-headroom clamping.

    The lower bound (2³²) ensures every fork's allocator space is at least
    ~4B IDs ahead of the parent — JuiceFS allocates chunk-slice IDs in
    batches of 4096, so this is comfortably more than any realistic burst.
    The 56-bit upper bound keeps successive forks well-clear of uint64
    overflow under typical use; for deep fork chains the backend shrinks the
    actual applied offset based on the counter's remaining headroom.
    Birthday-collision probability for 10⁶ siblings is on the order of 10⁻⁵.
    """
    return (1 << 32) + secrets.randbits(56)


# Slice IDs of a writer session with ``--slice-domain d`` are ``d << 42 | raw``
# (juicefs pkg/meta: sliceDomainShift).
_SLICE_DOMAIN_SHIFT = 42

# Where a destination records the identity it gave each source family's
# clones: ``<destination>/_uvol/clones/<source juicefs UUID>``. Forks and
# versions of one volume share its UUID, so they all map to one entry.
_CLONE_IDENTITY_ROOT = "_uvol/clones"

# Badger slice IDs are ``domain << 42 | raw``, and a raw ID past its 42-bit
# lane is refused (ENOSPC). A clone's allocator is moved 2^40 past the source's,
# which leaves the source family 2^40 slices of headroom and allows a chain of
# clones (dev -> staging -> prod) a few hops.
_BADGER_RAW_LANE = 1 << 42
_CLONE_RAW_STEP = 1 << 40


def _promoted_next_chunk(next_chunk: int, store_name: str) -> int:
    """The slice allocator of a clone of a store whose allocator is at ``next_chunk``.

    Once cloned, the source family keeps allocating from ``next_chunk`` and a
    writer of the clone's family from the returned value; the two must not meet,
    or a later clone would take a destination chunk for one it already copied.
    Badger: a fixed step (its domains are per bucket, so a destination writer
    may hold the same domain as a source writer; the raw part must differ).
    Other stores: the random offset forks use.

    The step is taken from the raw part of ``next_chunk``. The counter is raw
    by design (a writer composes its domain into each slice ID after drawing
    from it), but a ``juicefs load`` older than the fix in unionai/juicefs
    rebuilt it as ``max(counter, slice ID + 1)`` over domain-tagged slice IDs,
    so a volume cloned by such a client carries its last slice's domain in the
    counter (``17 << 42 | 57351`` for one customer). Taken whole, that refuses
    every further hop as "too close to the end of its lane".
    """
    if store_name != "badger":
        return next_chunk + _random_fork_offset()
    new = (next_chunk & (_BADGER_RAW_LANE - 1)) + _CLONE_RAW_STEP
    if new >= _BADGER_RAW_LANE - _CLONE_RAW_STEP:
        raise VolumeCloneUnsupported(
            f"cannot clone: the slice allocator ({next_chunk}) is too close to the end of its lane to move it past "
            "the source's; this volume has been cloned through too many hops"
        )
    return new


async def _clone_identity(
    destination: str, src_setting: dict, clone_name: str, *, region: Optional[str], endpoint: Optional[str]
) -> Dict[str, Any]:
    """The record of ``src_setting``'s family in ``destination``: the JuiceFS
    ``name`` and ``uuid`` its clones get there, and the ``last`` clone made (the
    default baseline). The existing record, or a new one written now.
    Concurrent first clones race on a create-if-absent write and all end up
    with the winner's."""
    import obstore
    from obstore.exceptions import AlreadyExistsError

    store = _domains.store_for_bucket(destination, region, endpoint)
    key = f"{_CLONE_IDENTITY_ROOT}/{src_setting['UUID']}"
    record: Dict[str, Any] = {
        "name": _fresh_format_name(clone_name),
        "uuid": str(uuid.uuid4()),
        "source_name": src_setting.get("Name"),
        "created_at": time.time(),
    }
    try:
        await obstore.put_async(store, key, json.dumps(record).encode(), mode="create")
        _logger.info("[Volume.clone] new identity %s in %s for family %s", record["name"], destination, key)
    except AlreadyExistsError:
        record = json.loads(bytes(await (await obstore.get_async(store, key)).bytes_async()))
        _logger.info("[Volume.clone] reusing identity %s in %s", record["name"], destination)
    return record


async def _record_clone(
    destination: str,
    src_uuid: str,
    record: Dict[str, Any],
    clone: "Volume",
    *,
    region: Optional[str],
    endpoint: Optional[str],
) -> None:
    """Make ``clone`` the family's ``last`` clone in ``destination``: the next
    clone's default baseline. Best effort, and the last writer wins -- any
    clone of the family there is a correct baseline, just a more or less
    useful one."""
    import obstore

    assert clone.index is not None
    updated = {**record, "last": {"index": clone.index.path, "bytes": clone.index_bytes, "store": clone._store_type()}}
    try:
        store = _domains.store_for_bucket(destination, region, endpoint)
        await obstore.put_async(store, f"{_CLONE_IDENTITY_ROOT}/{src_uuid}", json.dumps(updated).encode())
    except Exception as e:
        _logger.warning("[Volume.clone] could not record %s as the last clone in %s: %s", clone.name, destination, e)


def _fresh_format_name(volume_name: str) -> str:
    """A new JuiceFS format name for a volume called ``volume_name``.

    The format name prefixes every chunk key, so a fresh one gives the volume a
    chunk namespace of its own. Follows ``juicefs format``'s rule (3-63 of
    ``[a-z0-9-]``, alphanumeric at both ends) with a random suffix.
    """
    base = re.sub(r"[^a-z0-9-]+", "-", volume_name.lower()).strip("-")[:50].rstrip("-") or "vol"
    return f"{base}-{secrets.token_hex(4)}"


def _client_alive(proc: subprocess.Popen) -> bool:
    """Is the volume client ``proc`` started still serving? ``proc`` is the
    juicefs supervisor, and behind the broker the child serving the mount can
    outlive it (see :func:`_stop_adopter_group`), so an exited supervisor only
    means the client is gone once its whole process group is. Spawned with
    ``start_new_session=True``, the supervisor's pid is the group id."""
    if proc.poll() is None:
        return True
    pid = getattr(proc, "pid", None)
    return isinstance(pid, int) and pid > 0 and _group_has_live_member(pid)


def _group_has_live_member(pgid: int) -> bool:
    """Is any process in ``pgid`` still running?

    ``kill(pid, 0)`` cannot answer this: a zombie is still in the process
    table, so it reports success for a process that has already exited and is
    only awaiting a reaper. That matters here because the serving child is
    reparented on its supervisor's death, and a container's pid 1 is usually
    an application rather than a real init that reaps orphans — so exited
    children linger as zombies indefinitely. Treating those as alive would
    retire a perfectly good channel on every teardown.

    Reads the process group out of /proc instead and ignores zombies. A
    process that disappears mid-scan is simply gone.

    Where /proc is not available (macOS) this falls back to
    ``killpg(pgid, 0)``. Windows has no POSIX process groups or killpg, so
    there is no such group to retain after the process itself has exited.
    The zombie imprecision of killpg is a Linux problem in the first place
    — those other platforms reap orphans properly — and
    volumes only ever mount on Linux, so the fallback exists to keep the
    module importable and testable elsewhere, not to serve a real mount.
    """
    try:
        entries = os.listdir("/proc")
    except OSError:
        killpg = getattr(os, "killpg", None)
        if killpg is None:
            return False
        try:
            killpg(pgid, 0)
        except ProcessLookupError:
            return False
        except OSError:
            return True
        return True

    for entry in entries:
        if not entry.isdigit():
            continue
        try:
            with open(f"/proc/{entry}/stat") as f:
                stat = f.read()
        except OSError:
            continue  # exited between listdir and open
        # "pid (comm) state ppid pgrp ..." — comm is arbitrary and may hold
        # spaces or parens, so split on the LAST ')'.
        _, _, rest = stat.rpartition(")")
        fields = rest.split()
        if len(fields) < 3:
            continue
        state, pgrp = fields[0], fields[2]
        if state == "Z":
            continue
        try:
            if int(pgrp) == pgid:
                return True
        except ValueError:
            continue
    return False


async def _stop_adopter_group(proc: subprocess.Popen, *, timeout: float) -> bool:
    """Stop a broker adopter and everything it forked; report whether the FUSE
    server is really gone.

    ``proc`` is the process the plugin spawned, but it is **not** the process
    serving the mount. ``juicefs mount`` forks a supervisor (the pid we hold)
    which in turn execs the stage-3 child that actually reads the FUSE fd —
    and when ``JFS_SUPER_COMM`` is set, juicefs deliberately does not forward
    signals from the supervisor to that child (``notInCSI`` in
    cmd/mount_unix.go). So ``proc.terminate()`` reaps the supervisor while the
    serving child keeps answering on the channel. The plugin then believed the
    adopter was stopped, released the channel, and the next mount in the pod
    adopted a channel that still had a server on it: two juicefs clients on one
    FUSE connection, whose requests interleave at random. Observed as writes
    failing ``EBADF`` and the checkpoint verb dying with "JuiceFS client was
    restarted", plus the predecessor answering the successor's requests.

    We spawn with ``start_new_session=True``, so the supervisor leads its own
    process group and the serving child inherits it: signalling the *group*
    reaches both. Returns True only once the whole group is gone, which is the
    condition for the channel being safe to hand out again.
    """
    if not hasattr(os, "getpgid") or not hasattr(os, "killpg"):
        # No process groups (Windows). Nothing here can mount a volume, but the
        # module must stay importable: fall back to signalling the one process.
        proc.terminate()
        return await _await_proc_exit(proc, timeout)

    try:
        pgid = os.getpgid(proc.pid)
    except OSError:
        # Already reaped; nothing forked from it can be addressed by group.
        return proc.poll() is not None

    try:
        os.killpg(pgid, signal.SIGTERM)
    except ProcessLookupError:
        return True

    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout
    while True:
        # Reap our own child so it stops occupying the process table.
        proc.poll()
        if not _group_has_live_member(pgid):
            return True
        if loop.time() >= deadline:
            return False
        await asyncio.sleep(0.05)


# What the kernel returns for an operation on a FUSE mount with no server.
_NO_FUSE_SERVER_ERRNOS = frozenset({errno.ENOTCONN, errno.ECONNABORTED})


def _probe_fuse_served(path: str, timeout: float) -> bool:
    """Bounded check for whether a FUSE server is actually answering
    requests at ``path`` — not just whether ``mount(2)`` has happened.

    In broker mode the mountpoint is premounted by the node broker *before*
    the juicefs client is even spawned (I/O against it queues in the kernel
    until a server starts reading the fd), so a plain mountinfo check
    (``is_mounted``) can pass long before any client has actually adopted
    the channel. A real filesystem operation through the mount blocks until
    something answers, so it's a genuine readiness signal — but it must run
    with a hard bound, since it would otherwise hang indefinitely against an
    unserved (or permanently abandoned) mount. Runs the probe in a daemon
    thread and only waits up to ``timeout``; a stuck probe thread is
    abandoned (harmless — it either eventually completes against a mount
    that starts being served, or dies with the pod).

    The operation is ``statvfs`` rather than ``stat`` because the kernel
    answers ``stat`` of a mount root from its attribute cache without asking
    the daemon. Against a channel this pod has mounted before, that would
    report "a server answered" when none had — the opposite of what this
    function exists to establish.

    An error from the daemon is still an answer -- except ENOTCONN and
    ECONNABORTED, which the *kernel* returns when no server is attached (a
    channel whose previous client just exited, or whose connection was
    aborted). Counting those as "served" let a remount on a reused channel
    return before its new client served anything: reads then failed, and a
    directory walk (which swallows listing errors) saw an empty volume.
    """
    done = threading.Event()
    result = {"ok": False}

    def _probe() -> None:
        try:
            os.statvfs(path)
            result["ok"] = True
        except OSError as e:
            # Any daemon response -- even an error -- means a server
            # answered; the kernel's "no server" errors do not.
            result["ok"] = e.errno not in _NO_FUSE_SERVER_ERRNOS
        finally:
            done.set()

    threading.Thread(target=_probe, name="fuse-readiness-probe", daemon=True).start()
    return done.wait(timeout) and result["ok"]


_BROKER_CHANNEL_VOLUME = "uvol-channel"

# Marks a pod built by allow_volumes(), for admission webhooks that must find
# these pods and only these pods. Public because it is a cross-repo contract:
# flytepropeller's SELinux mutator defaults its objectSelector to it
# (BrokerChannelLabel there), so the two spellings must not drift apart.
BROKER_CHANNEL_LABEL = "volumes.union.ai/channel"


def _diagnose_broker_handoff(config) -> str:  # type: ignore[no-untyped-def]
    """Say so when this pod cannot be given a FUSE channel at all.

    In broker mode the client is handed its channel as an SCM_RIGHTS
    descriptor over a unix socket. A kernel that refuses the receiver those
    descriptors — an LSM decision, or a full descriptor table — delivers the
    message *without* them, sets MSG_CTRUNC and returns no error, and juicefs
    then closes the first of them without counting:

        panic: runtime error: index out of range [0] with length 0
          cmd.getFuseFd .../cmd/passfd.go:192

    which reads as a crash in the client rather than a refusal aimed at this
    pod. It took ten CI rounds to tell those apart by hand; ask the question
    directly instead, on the failure path only, where a round trip costs
    nothing. Best effort, and silent when it has nothing to add.
    """
    sock = getattr(config, "broker_comm", None)
    if not sock:
        return ""

    import array
    import socket as _socket

    try:
        with _socket.socket(_socket.AF_UNIX, _socket.SOCK_STREAM) as probe:
            probe.settimeout(10)
            probe.connect(sock)
            _msg, anc, flags, _ = probe.recvmsg(4096, _socket.CMSG_SPACE(8 * 4))
            got = []
            for level, kind, data in anc:
                if level == _socket.SOL_SOCKET and kind == _socket.SCM_RIGHTS:
                    fds = array.array("i")
                    fds.frombytes(data[: len(data) - (len(data) % fds.itemsize)])
                    got.extend(fds.tolist())
            for fd in got:
                with contextlib.suppress(OSError):
                    os.close(fd)
            if got:
                # Descriptors do reach this pod, so the client failed for some
                # other reason and the daemon's own output below says which.
                return ""

            truncated = bool(flags & _socket.MSG_CTRUNC)
    except Exception:
        return ""

    ctx = ""
    with contextlib.suppress(OSError):
        with open("/proc/self/attr/current") as f:
            ctx = f.read().strip("\x00\n ")

    soft = "?"
    with contextlib.suppress(Exception):
        import resource

        soft = str(resource.getrlimit(resource.RLIMIT_NOFILE)[0])

    return (
        "This pod cannot receive a FUSE channel: the broker's handoff arrived carrying no file "
        f"descriptors{' (ancillary data truncated)' if truncated else ''}, which the kernel does "
        "silently when the receiver may not install them — the broker always sends at least one. "
        "The volume client then dies on the empty message rather than reporting it.\n"
        f"Pod security context: {ctx or 'unavailable'}; RLIMIT_NOFILE soft limit: {soft}.\n"
        "On an SELinux-enforcing node (Bottlerocket, so EKS Auto Mode) a confined container_t pod "
        "is refused a descriptor passed from the broker's privileged domain, and volumes cannot be "
        "mounted through the broker there.\n"
    )


def _replay_mount_for_diagnostics(mount_cmd: list, env: dict, timeout: float = 20.0) -> str:
    """Re-run a mount command that just failed, capturing what it printed.

    The daemon is deliberately spawned with inherited stdio (see _start_mount:
    a pipe nobody drains deadlocks the FUSE serving path), so when it dies
    immediately its diagnostics go to the container's stdout and are lost to
    the caller — leaving only "exited prematurely (rc=1)", which says nothing
    about *why*. One real example cost hours: the daemon initialised fully,
    connected to object storage and opened its metadata store, then died with
    "fuse is not installed" because the image had no /bin/fusermount. That
    single line was the whole answer and it never reached the exception.

    Re-running is safe precisely because the process already exited without
    mounting: there is nothing to detach, and a command that fails at startup
    fails again the same way in well under a second. Capturing is safe here
    too — this invocation is short-lived by construction, so the pipe that
    would deadlock a live mount cannot fill.

    Best effort: never raises, and says so plainly when it has nothing to add.
    """
    try:
        # Short-lived and only on the failure path, so capturing cannot deadlock.
        r = subprocess.run(mount_cmd, env=env, capture_output=True, text=True, timeout=timeout, check=False)
    except Exception as e:  # diagnostics must never mask the real error
        return f"Could not replay the mount to capture diagnostics ({type(e).__name__}: {e}); see the container logs."

    # Both streams: juicefs logs to stderr and panics to stdout, so reporting
    # whichever happened to be non-empty dropped half the evidence.
    streams = [x.strip() for x in (r.stderr or "", r.stdout or "") if x and x.strip()]
    lines = "\n".join(streams).splitlines()
    if not lines:
        return "The mount daemon produced no output; see the container logs."

    return "Mount daemon output (replayed, rc={}):\n{}".format(r.returncode, "\n".join(_excerpt(lines)))


#: Lines worth carrying out of a long daemon log whatever their position. A Go
#: panic's reason ("panic: ...") is one line above a stack that can run to
#: hundreds, and the backend caps what it stores on an action — so a budget
#: spent evenly is a budget that loses the answer.
_SIGNIFICANT = re.compile(r"panic:|fatal error|<(?:ERROR|FATAL)>|\bpermission denied\b|\bno such file\b", re.IGNORECASE)


def _excerpt(lines: list, *, head: int = 4, tail: int = 60, significant: int = 12) -> list:
    """Bound a daemon log, keeping what identifies the failure.

    Tail-heavy on purpose: a client that dies says why at the END, whether it
    panics or exits on a startup error. The first few lines are kept because
    they name the metadata store and data location, which is the context for
    everything after them, and any line that looks like a reason is pulled out
    of the middle rather than elided with it.
    """
    if len(lines) <= head + tail:
        return list(lines)

    keep = set(range(head)) | set(range(len(lines) - tail, len(lines)))
    for i, line in enumerate(lines):
        if len(keep) >= head + tail + significant:
            break
        if _SIGNIFICANT.search(line):
            keep.add(i)

    out, elided = [], 0
    for i, line in enumerate(lines):
        if i in keep:
            if elided:
                out.append(f"... {elided} lines elided ...")
                elided = 0
            out.append(line)
        else:
            elided += 1
    if elided:
        out.append(f"... {elided} lines elided ...")

    return out


_QUANTITY_MULTIPLIERS_MIB = {
    "Ki": 1 / 1024,
    "Mi": 1,
    "Gi": 1024,
    "Ti": 1024 * 1024,
    "K": 1000 / (1024 * 1024),
    "M": 1000**2 / (1024**2),
    "G": 1000**3 / (1024**2),
    "T": 1000**4 / (1024**2),
}


def _quantity_to_mib(q: Optional[str]) -> Optional[int]:
    """Kubernetes quantity (``"40Gi"``, ``"512Mi"``, ``"10G"``) to whole MiB.

    Returns ``None`` for anything unrecognised rather than guessing: the only
    consumer uses it to *lower* a cache budget, and a wrong guess there either
    wastes the disk or gets the pod evicted. Unsuffixed values are bytes, as
    Kubernetes defines them.
    """
    if not q:
        return None
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*(Ki|Mi|Gi|Ti|K|M|G|T)?\s*", str(q))
    if not m:
        return None
    n = float(m.group(1))
    suffix = m.group(2)
    mib = n * _QUANTITY_MULTIPLIERS_MIB[suffix] if suffix else n / (1024 * 1024)
    return int(mib) or None


# meta_dir -> MiB leased by a live mount from the ephemeral cache pool.
_EPHEMERAL_CACHE_LEASES: Dict[str, int] = {}
_EPHEMERAL_CACHE_LOCK = threading.Lock()


def _ephemeral_limit_mb() -> Optional[int]:
    raw = os.environ.get(_EPHEMERAL_LIMIT_ENV)
    if not raw:
        return None
    try:
        v = int(float(raw))
    except ValueError:
        _logger.warning("[Volume.mount] ignoring unparseable %s=%r", _EPHEMERAL_LIMIT_ENV, raw)
        return None
    return v if v > 0 else None


def _lease_ephemeral_cache_budget(meta_dir: str, cache_dir: str) -> Optional[int]:
    """A cache budget for a mount with no other one, leased from the pod's
    ephemeral-storage limit; ``None`` (the client's own 100 GiB default) when
    the pod publishes no limit or the cache is not on the writable layer.

    Caches in the shared node cache or on an explicit ``cache_dir`` elsewhere
    are not the container's writable layer, so they are left alone. The pool
    is ``_EPHEMERAL_CACHE_SHARE`` of the limit; each mount takes half of what
    is left, at least ``_MIN_CACHE_LEASE_MB``, and returns it at unmount.
    """
    limit = _ephemeral_limit_mb()
    if limit is None:
        return None
    shared = os.environ.get(_SHARED_NODE_CACHE_DIR_ENV)
    if shared and _path_under(cache_dir, shared):
        return None
    with _EPHEMERAL_CACHE_LOCK:
        if meta_dir in _EPHEMERAL_CACHE_LEASES:
            return _EPHEMERAL_CACHE_LEASES[meta_dir]
        pool = int(limit * _EPHEMERAL_CACHE_SHARE)
        left = pool - sum(_EPHEMERAL_CACHE_LEASES.values())
        lease = max(_MIN_CACHE_LEASE_MB, left // 2)
        _EPHEMERAL_CACHE_LEASES[meta_dir] = lease
    _logger.info(
        "[Volume.mount] cache budget %d MiB for %s (from the pod's %d MiB ephemeral-storage limit; "
        "pass cache_size_mb= or allow_volumes(cache_size=...) to choose)",
        lease,
        cache_dir,
        limit,
    )
    return lease


def _release_ephemeral_cache_budget(meta_dir: str) -> None:
    with _EPHEMERAL_CACHE_LOCK:
        _EPHEMERAL_CACHE_LEASES.pop(meta_dir, None)


def allow_volumes(
    pod_template: Optional["PodTemplate"] = None,
    *,
    channel_dir: str = _broker.DEFAULT_CHANNEL_DIR,
    driver: str = _broker.BROKER_CSI_DRIVER,
    primary_container_name: str = "primary",
    staging_dir: str = _DEFAULT_STAGING_DIR,
    staging_size: Optional[str] = "2Gi",
    cache_dir: str = _DEFAULT_CACHE_MOUNT_DIR,
    cache_size: Optional[str] = None,
    shared_node_cache: bool = False,
    shared_node_cache_dir: str = _DEFAULT_SHARED_NODE_CACHE_MOUNT_DIR,
) -> "PodTemplate":
    """Enable :class:`Volume` mounts in a task pod with **zero privileges**.

    Add this to a task's ``pod_template`` to mount Volumes without
    ``CAP_SYS_ADMIN`` or ``/dev/fuse``. It attaches an **ephemeral CSI
    volume** served by the node mount broker: the broker premounts a FUSE
    channel and the in-pod JuiceFS client *adopts its file descriptor* over a
    socket — so the pod performs no ``mount(2)`` syscall and needs no
    capabilities, no ``/dev/fuse``, and no ``hostPath``. :meth:`Volume.mount`
    auto-detects the channel via ``$UVOL_CHANNEL_DIR`` and mounts through the
    broker automatically. (Contrast :meth:`flyte.PodTemplate.allow_fuse`,
    which enables an in-process mount and therefore requires CAP_SYS_ADMIN.)

    ``pod_template`` is modified-by-copy when given, else a fresh
    :class:`flyte.PodTemplate` is returned. The copy gains exactly what a
    brokered mount needs and nothing else: the CSI channel volume, its
    ``HostToContainer`` mount at ``channel_dir``, the ``UVOL_CHANNEL_DIR``
    env, the ``volumes.union.ai/channel`` label (so an admission webhook can
    select these pods — a CSI driver is not expressible as a selector), and
    (unless ``staging_size=None``) the memory-backed passthrough staging
    volume. No ``securityContext`` is set — the pod keeps whatever
    identity and capabilities it would otherwise run with, because the fd
    handoff is what removes the need for privileges, not a capability drop.
    Requires the mount-broker DaemonSet + ``CSIDriver`` on the cluster
    (unionai/cloud nodeobserver ``uvolMountBroker``).

    ``cache_size`` attaches a **disk-backed** ``emptyDir`` at ``cache_dir`` and
    points the chunk cache at it via ``$UNION_VOLUME_CACHE_DIR``. Without it
    the cache falls back to ``$HOME``, which on every managed Kubernetes is the
    container's overlayfs — the slowest writable thing on the node, and a place
    where the cache has no declared size at all. Note this does **not** take
    the cache out of ephemeral-storage accounting: Kubernetes counts
    ``emptyDir`` usage there too. What it buys is an enforced ``sizeLimit``, a
    budget the client is actually told about (see ``$UNION_VOLUME_CACHE_SIZE_MB``
    below), and a seam to put the cache on a different device.
    An ``emptyDir`` lands on kubelet's root directory, which is
    the node's instance-store NVMe wherever the AMI relocates it there (EKS
    AL2/AL2023 with ``setup-local-disks raid0``, which is also what puts
    ``/mnt/k8s-disks/0`` under mount-s3's cache) and the root EBS volume
    otherwise. **The plugin cannot tell which**, and neither can a task: verify
    per cluster before assuming the fast path, e.g. by comparing
    ``findmnt -no SOURCE --target`` on the cache dir against the node's disk
    layout.

    Left at ``None`` for backwards compatibility — turning it on unprompted
    would put a cache on a disk the caller never budgeted for.

    ``shared_node_cache=True`` asks the mount broker for the node-shared chunk
    cache -- a second inline volume from the same CSI driver, tagged
    ``volumes.union.ai/kind=node-cache`` -- and publishes where it lands as
    ``$UNION_VOLUME_SHARED_NODE_CACHE_DIR``. Every read-only
    :meth:`Volume.mount` in the pod then uses it automatically
    (``shared_node_cache=None``), so pods mounting the same volume family fetch
    each chunk from object storage once per *node* rather than once per *pod*.
    **No hostPath and no privilege in the pod**: the broker bind-mounts a
    per-*namespace* subtree of the node cache into the pod, so pods of other
    namespaces on the node never see these chunks, and the DaemonSet -- which
    is privileged already -- owns the directory. The dataplane must run the
    broker with ``uvolBroker.nodeCacheDir`` set (``uvolMountBroker.nodeCache``
    in the chart); a pod that asks on a node without it fails to start with a
    clear ``FailedPrecondition`` from the driver rather than mounting anything
    privileged. Only read-only mounts share it: a writable mount keeps its
    per-pod cache (``shared_node_cache=True`` on a writable mount is an error),
    because JuiceFS keeps its writeback staging queue inside the cache
    directory and it is per-writer. Pods of one namespace share the directory
    world-writable; that is the trust boundary, and it is a namespace, not a
    node.

    Usage::

        env = flyte.TaskEnvironment(
            name="my-task",
            image=flyte.Image.from_debian_base().with_pip_packages("flyteplugins-union"),
            pod_template=allow_volumes(),
        )
    """
    import copy

    from kubernetes.client import (
        V1Container,
        V1CSIVolumeSource,
        V1EmptyDirVolumeSource,
        V1EnvVar,
        V1EnvVarSource,
        V1PodSpec,
        V1ResourceFieldSelector,
        V1Volume,
        V1VolumeMount,
    )

    pt = copy.deepcopy(pod_template) if pod_template is not None else PodTemplate()
    name = pt.primary_container_name or primary_container_name
    spec = pt.pod_spec or V1PodSpec(containers=[])

    containers = list(spec.containers or [])
    primary = next((c for c in containers if c.name == name), None)
    if primary is None:
        primary = V1Container(name=name)
        containers.append(primary)

    # Deliberately NO securityContext. Broker mounts need no privileges, but
    # saying so by dropping capabilities actively broke tasks: dropping ALL
    # takes CAP_DAC_OVERRIDE away from a root container, and root then loses
    # its exemption from ordinary file permission bits. On the default task
    # image — root process, HOME owned by the "flyte" user — that turned every
    # write to HOME into EPERM, including the SDK's own code-bundle download
    # (flyte>=2.6 stages it through the working directory), so the task died
    # before it loaded. Half of restricted PSS is worse than none: root's uid
    # matches no file's owner, and without the capability it cannot override
    # ownership either. Callers who want the strict posture should set it
    # themselves, together with a runAsUser that owns the filesystem.

    if not any(getattr(m, "name", None) == _BROKER_CHANNEL_VOLUME for m in (primary.volume_mounts or [])):
        primary.volume_mounts = [
            *(primary.volume_mounts or []),
            V1VolumeMount(name=_BROKER_CHANNEL_VOLUME, mount_path=channel_dir, mount_propagation="HostToContainer"),
        ]
    if not any(getattr(e, "name", None) == _broker.CHANNEL_DIR_ENV for e in (primary.env or [])):
        primary.env = [*(primary.env or []), V1EnvVar(name=_broker.CHANNEL_DIR_ENV, value=channel_dir)]

    if not any(getattr(v, "name", None) == _BROKER_CHANNEL_VOLUME for v in (spec.volumes or [])):
        spec.volumes = [
            *(spec.volumes or []),
            V1Volume(name=_BROKER_CHANNEL_VOLUME, csi=V1CSIVolumeSource(driver=driver)),
        ]

    # Memory-backed staging for FUSE passthrough. Without it staging lands on
    # the container filesystem — overlayfs on every managed Kubernetes — where
    # passthrough registers fine but every write is dragged through the
    # overlay. tmpfs counts against the container's memory limit, hence the
    # cap; pass staging_size=None to keep staging on the cache dir instead.
    # NOTE: size this for the workload — a large staged file occupying the
    # tmpfs measurably slows everything created after it until reconcile.
    if staging_size is not None:
        if not any(getattr(v, "name", None) == _STAGING_VOLUME for v in (spec.volumes or [])):
            spec.volumes = [
                *(spec.volumes or []),
                V1Volume(
                    name=_STAGING_VOLUME,
                    empty_dir=V1EmptyDirVolumeSource(medium="Memory", size_limit=staging_size),
                ),
            ]
        if not any(getattr(m, "name", None) == _STAGING_VOLUME for m in (primary.volume_mounts or [])):
            primary.volume_mounts = [
                *(primary.volume_mounts or []),
                V1VolumeMount(name=_STAGING_VOLUME, mount_path=staging_dir),
            ]
        if not any(getattr(e, "name", None) == _PASSTHROUGH_DIR_ENV for e in (primary.env or [])):
            primary.env = [*(primary.env or []), V1EnvVar(name=_PASSTHROUGH_DIR_ENV, value=staging_dir)]

    # The container's ephemeral-storage limit, for the cache budget of mounts
    # whose cache lands on the writable layer (see _lease_ephemeral_cache_budget).
    # Kubelet resolves it to node allocatable when the container sets no limit.
    if not any(getattr(e, "name", None) == _EPHEMERAL_LIMIT_ENV for e in (primary.env or [])):
        primary.env = [
            *(primary.env or []),
            V1EnvVar(
                name=_EPHEMERAL_LIMIT_ENV,
                value_from=V1EnvVarSource(
                    resource_field_ref=V1ResourceFieldSelector(resource="limits.ephemeral-storage", divisor="1Mi")
                ),
            ),
        ]

    # Disk-backed cache. Deliberately NOT medium="Memory": this holds the
    # chunk cache, which is meant to be larger than RAM and to survive memory
    # pressure. Default emptyDir medium follows kubelet's root directory, so
    # whether this is NVMe or EBS is a property of the node's AMI, not of
    # anything the plugin can choose.
    if cache_size is not None:
        if not any(getattr(v, "name", None) == _CACHE_VOLUME for v in (spec.volumes or [])):
            spec.volumes = [
                *(spec.volumes or []),
                V1Volume(name=_CACHE_VOLUME, empty_dir=V1EmptyDirVolumeSource(size_limit=cache_size)),
            ]
        if not any(getattr(m, "name", None) == _CACHE_VOLUME for m in (primary.volume_mounts or [])):
            primary.volume_mounts = [
                *(primary.volume_mounts or []),
                V1VolumeMount(name=_CACHE_VOLUME, mount_path=cache_dir),
            ]
        if not any(getattr(e, "name", None) == _CACHE_DIR_ENV for e in (primary.env or [])):
            primary.env = [*(primary.env or []), V1EnvVar(name=_CACHE_DIR_ENV, value=cache_dir)]
        # Tell the client how big the directory it was handed actually is.
        # Without this it stays on its 100 GiB default, overruns the emptyDir's
        # sizeLimit, and kubelet evicts the pod -- a much worse failure than a
        # cache that is merely smaller than you hoped. 90% leaves headroom for
        # the client's own bookkeeping and for the imprecision of its
        # accounting; it evicts at the budget rather than erroring.
        budget = _quantity_to_mib(cache_size)
        if budget is None:
            # Silently publishing nothing would put the client back on its
            # 100 GiB default against a bounded emptyDir -- the eviction bug.
            _logger.warning(
                "[allow_volumes] cache_size=%r is not a Kubernetes quantity this parser understands; "
                "no cache budget is published and the client will use its own default",
                cache_size,
            )
        if budget and not any(getattr(e, "name", None) == _CACHE_SIZE_ENV for e in (primary.env or [])):
            primary.env = [
                *(primary.env or []),
                V1EnvVar(name=_CACHE_SIZE_ENV, value=str(max(1, int(budget * 0.9)))),
            ]

    # Node-shared read cache. hostPath is deliberate and deliberately opt-in:
    # it is the only way to reach a node-scoped directory today, and it is the
    # one privilege the rest of this function exists to avoid. Replace with a
    # broker-served CSI volume when that lands.
    if shared_node_cache:
        # Served by the broker, like the channel: an inline CSI volume from the
        # same driver, selected by the kind attribute. Never a hostPath -- the
        # task pod stays exactly as unprivileged as it is without it.
        if not any(getattr(v, "name", None) == _SHARED_NODE_CACHE_VOLUME for v in (spec.volumes or [])):
            spec.volumes = [
                *(spec.volumes or []),
                V1Volume(
                    name=_SHARED_NODE_CACHE_VOLUME,
                    csi=V1CSIVolumeSource(
                        driver=driver, volume_attributes={_VOLUME_KIND_ATTR: _VOLUME_KIND_NODE_CACHE}
                    ),
                ),
            ]
        if not any(getattr(m, "name", None) == _SHARED_NODE_CACHE_VOLUME for m in (primary.volume_mounts or [])):
            primary.volume_mounts = [
                *(primary.volume_mounts or []),
                V1VolumeMount(name=_SHARED_NODE_CACHE_VOLUME, mount_path=shared_node_cache_dir),
            ]
        if not any(getattr(e, "name", None) == _SHARED_NODE_CACHE_DIR_ENV for e in (primary.env or [])):
            primary.env = [
                *(primary.env or []),
                V1EnvVar(name=_SHARED_NODE_CACHE_DIR_ENV, value=shared_node_cache_dir),
            ]

    spec.containers = containers
    pt.pod_spec = spec
    pt.primary_container_name = name
    annotations = dict(pt.annotations or {})
    annotations["flyte.org/capability-volumes"] = "true"
    pt.annotations = annotations
    # The same fact as the annotation above, as a LABEL, because an admission
    # webhook's objectSelector can only match labels. The propeller webhook
    # that grants a volume-mounting container an SELinux type it can receive
    # the broker's descriptor with selects on exactly this
    # (BrokerChannelLabel in flytepropeller/pkg/webhook/selinux_mutator.go).
    # It matters that the selector is narrow: those webhooks have
    # failurePolicy Fail, so a path matching every pod would turn a webhook
    # outage into a cluster where nothing can start.
    #
    # Set unconditionally, not only when the webhook is in play: the pod
    # cannot know what the cluster runs, the label is inert everywhere else,
    # and a pod that mounts a volume genuinely is one of these pods.
    labels = dict(pt.labels or {})
    labels.setdefault(BROKER_CHANNEL_LABEL, "true")
    pt.labels = labels
    return pt


def with_local_flyteplugins(base: Image, *, juicefs: Optional[str] = None) -> Image:
    """Package the **locally checked-out** flyteplugins-union (built to a
    wheel) and an optional local ``juicefs`` binary into ``base`` — for
    iterating on an *unreleased* plugin build against a real cluster.

    The shipped path is an image that pip-installs ``flyteplugins-union``, whose
    platform wheel bundles ``juicefs``; reach for this only when the plugin
    itself is being developed. Builds the wheel from the installed editable
    source into the SDK's local-plugin dist folder, bundles it via
    :meth:`flyte.Image.with_local_v2_plugins`, and (if ``juicefs`` is given)
    drops that binary on ``PATH`` so :func:`_juicefs_binary` resolves it.
    """
    import shutil
    import subprocess
    import sys
    from pathlib import Path

    from flyte._image import DIST_FOLDER

    import flyteplugins.union as _pkg

    img = base.with_apt_packages("fuse3")

    # Walk up from the installed module to the source root (has pyproject.toml);
    # for an editable install this is the checkout, which we build to a wheel
    # in the SDK dist folder that with_local_v2_plugins reads from. This block
    # runs only at SUBMISSION (image-build) time — inside a task the module is
    # re-imported with no source checkout, and the plugin is already installed
    # in the built image, so the build is skipped and the returned image (unused
    # at runtime) still constructs cleanly.
    src_root: Optional[Path] = None
    for p in Path(_pkg.__file__).resolve().parents:
        if (p / "pyproject.toml").exists():
            src_root = p
            break
    if src_root is not None:
        Path(DIST_FOLDER).mkdir(parents=True, exist_ok=True)
        for stale in Path(DIST_FOLDER).glob("flyteplugins_union-*.whl"):
            stale.unlink()
        subprocess.run(
            [shutil.which("uv") or "uv", "build", "--wheel", "-o", DIST_FOLDER, str(src_root)],
            check=True,
            env={**os.environ, "VIRTUAL_ENV": sys.prefix},
        )
        img = img.with_local_v2_plugins("flyteplugins-union")
    if juicefs is not None:
        img = img.with_source_file(Path(juicefs), "/usr/local/bin/juicefs").with_commands(
            ["chmod +x /usr/local/bin/juicefs"]
        )
    return img


# --- Typed specializations (PRD §Core Concepts: ROVolume vs RWVolume) -------
#
# Both classes share :class:`Volume`'s field layout (PRD: "same field
# layout, mirroring flyte.io.File and flyte.io.Dir"). They differ in
# what operations are available and what mount modes are reachable —
# the type system carries the RO/RW contract through task signatures so
# mypy / pyright can reject mode misuse before submit (UC6).


_V = TypeVar("_V", bound="Volume")


def _coerce_class(vol: Volume, target: Type[_V]) -> _V:
    """Re-validate ``vol`` as an instance of ``target`` (a Volume subclass).

    Pydantic doesn't change a model's class on assignment, so we round-trip
    through ``model_dump → model_validate`` to land on the requested type.
    Returns ``vol`` unchanged if it's already the right class.
    """
    if isinstance(vol, target):
        return vol
    return target.model_validate(vol.model_dump())
