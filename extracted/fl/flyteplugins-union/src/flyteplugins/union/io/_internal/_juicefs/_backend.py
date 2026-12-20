from __future__ import annotations

import asyncio
import contextlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from importlib import resources
from pathlib import Path
from typing import Awaitable, Callable, Optional

from flyte._logging import logger as _logger
from flyte.errors import NonRecoverableError
from flyte.syncify import syncify

from flyteplugins.union._cloud_env import bucket_region
from flyteplugins.union.errors import VolumeCommandError, VolumeUnmountError, VolumeUnmountUnsupportedError
from flyteplugins.union.io._internal._juicefs._metadata import MetadataStore, get_metadata_store
from flyteplugins.union.io._internal.backend import _MountConfig, apply_client_memory_limit, export_access_key_env


class NoDeltaBaseError(VolumeCommandError):
    """`juicefs checkpoint --delta` found no confirmed checkpoint to take a
    delta against; take a full one."""


def _last_json_object(text: str) -> Optional[dict]:
    for raw in reversed(text.splitlines()):
        line = raw.strip()
        if line.startswith("{") and line.endswith("}"):
            try:
                v = json.loads(line)
            except ValueError:
                continue
            if isinstance(v, dict):
                return v
    return None


# What `juicefs checkpoint` prints on its own line once the snapshot's content
# is fixed (see JuiceFSVolumeBackend.checkpoint_via_verb).
_PIN_LINE_RE = re.compile(rb"(?m)^snapshot pinned\r?$")

# Pinned to a release whose ``next{chunk,inode,session}`` counter keys are
# known to match what the MetadataStore implementation expects. Verified against 1.1.2, 1.3.1 and the
# 1.4.0-passthrough fork (its jfs_counter / next{Inode,Chunk,Session} schema is
# identical to 1.3.1 — see tests/unit/test_volume.py::TestForkIsolationRegression).
# Also pins the version that wheel-build CI downloads via
# maint_tools/bundle_juicefs.py (kept in sync with DEFAULT_VERSION there).
#
# EXPERIMENTAL: bundling the unionai/juicefs `union` release (all fork PRs
# merged; upstream status tracked in that repo's UNION-DELTA.md). Opt-in
# write-path FUSE passthrough with broker delegation compiled in. Built with
# s3/gs/wasb/badger. Being a 1.4-line build
# it also carries the ``DefaultAzureCredential`` chain, so Azure Blob via
# Workload/Managed Identity now works (the bucket-URL + ``--access-key`` plumbing
# was already wired in _base_volume._client_bucket_uri / _azure_account).
#
# union.8 (unionai/juicefs#28) makes the badger checkpoint a *store archive* —
# a tar of the store directory rather than a logical dump — so a mount untars
# its index instead of replaying it. This floor is not optional for the badger
# store: an older client cannot restore an archive.
#
# union.9 (unionai/juicefs#31) lets a mount serve as an overlayfs layer:
# RENAME_WHITEOUT is implemented, and owner-based setattr checks defer to
# the kernel when it checks permissions (rootless containers). Needed with
# ``enable_xattr=True`` — see Volume.mount.
#
# union.10 (unionai/juicefs#32) advertises FUSE max_stack_depth=1 for
# passthrough mounts, so overlayfs can stack on a passthrough mount too;
# ``passthrough=False`` is no longer required for overlay layers, but the
# staging dir must then be on a plain filesystem.
#
# union.11 (unionai/juicefs#33) reconciles a sparse passthrough staging file
# without materialising its holes, so creating a BlockVolume image (truncate +
# mkfs on a passthrough mount) uploads only what ext4 writes, not the whole
# size in zeros. Also bumps otel/sdk and grpc (1.83.2, clears GHSA-vp52-pcj8-j9qc,
# GHSA-2v4p-qf9q-27wj, GHSA-qc2q-p7wx-3px3).
#
# union.13 is union.12 plus upstream juicedata/juicefs#7503: utils.WithTimeout
# raced its callback's error against the caller's, and on a cancelled
# readahead the caller could read a torn error interface and SIGSEGV
# formatting it (2026-09-09; demo image builder 2026-10-06). Only that commit:
# the 186-commit upstream sync on the union branch (#41) was not released yet.
#
# 1.5.0-union.1 is the first release from union after that sync, so it carries
# upstream's 1.5.0 development line (#41, which includes #7503), staged blocks
# counting against --cache-size (#40), and unionai/juicefs#44: an fstrim no
# longer balloons the client. Every mount re-punches all of a block image's
# free space; the client recorded each punch even over an existing hole, so
# chunks grew a record per mount until reads compacted them, and compaction
# rewrote each hole as zeros in one allocation. One trim took the client from
# 0.35 GB to 6.24 GB RSS on a 100 GiB agent home (0.46 GB with #44).
# 1.5.0-union.2 is that plus `juicefs nfsmount` (unionai/juicefs#46/#47): a
# loopback NFSv3 server over the same metadata and object store, which is how
# a volume mounts on macOS without macFUSE. It also publishes darwin-arm64 and
# darwin-amd64 assets for the first time (#49), so a macOS wheel now bundles
# the fork rather than falling back to upstream 1.3.1.
# 1.5.0-union.3 is that plus unionai/juicefs#51: the client bounds its own
# Badger store's memory (2 compactors, base-size tables at every level,
# smaller memtables and block cache). An fstrim's punch storm used to set off
# compactions whose table builders took agent pods from 1.4 GB to 10 GB and
# into an OOM kill; under the same punch storm the peak is 2.71 GB instead
# of 5.09 GB. JFS_BADGER_MEMORY=default restores Badger's defaults.
# 1.5.0-union.4 adds unionai/juicefs#52: a read or compaction that was
# canceled (read-ahead nobody needs any more, a compaction cut short at
# unmount) logs at DEBUG instead of WARNING; every other error still warns.
# 1.5.0-union.5 adds unionai/juicefs#54 and #55: a binary or JSON load (what
# Volume.clone() runs) rebuilt nextChunk from whole slice IDs, writer-session
# domain included, so a clone's counter landed past its 42-bit lane: the clone
# could not be cloned again and its writers got ENOSPC. The load now compares
# raw parts while the dumped counter is inside the lane.
# 1.5.0-union.6 adds unionai/juicefs#56: `juicefs checkpoint` now flushes
# delayed staged blocks through the pin mark immediately instead of waiting for
# `--upload-delay` to expire, so mounts using a non-zero upload delay (e.g.
# `UNION_VOLUME_UPLOAD_DELAY=60s`) coalesce transient writes without stalling
# snapshots, suspends, or commits.
_CLIENT_VERSION = "1.5.0-union.6"


# --- JuiceFS client mechanics ------------------------------------------------
# Subprocess / FUSE / writeback helpers driving the ``juicefs`` binary. They
# live here, next to their only consumer (:class:`JuiceFSVolumeBackend`), rather
# than in the shared ``_common`` module — only genuinely cross-module helpers
# (used by the metadata stores *and* the Volume base) stay there.


# Executable magic per platform, for rejecting a bundled binary that cannot run
# here. A source checkout of this repo currently carries a LINUX x86-64 juicefs
# committed at _juicefs/bin/juicefs, so on a Mac the resolver used to hand that
# straight to exec and the mount died with a bare
# "[Errno 8] Exec format error" naming a path and nothing else.
_EXEC_MAGIC = {
    "darwin": (
        b"\xcf\xfa\xed\xfe",  # Mach-O 64-bit little-endian
        b"\xce\xfa\xed\xfe",  # Mach-O 32-bit little-endian
        b"\xca\xfe\xba\xbe",  # Mach-O universal ("fat")
        b"\xbe\xba\xfe\xca",  # ... byte-swapped
    ),
    "linux": (b"\x7fELF",),
    "win32": (b"MZ",),
}

_BINARY_ENV_VAR = "UNION_JUICEFS_BINARY"


def _runs_here(path: str) -> bool:
    """Whether *path* looks like an executable this platform can run.

    Four bytes, so it is free, and it buys a comprehensible error instead of
    errno 8. Unknown platforms and unreadable files are given the benefit of the
    doubt: a wrong "no" here would make a working binary unusable, while a wrong
    "yes" only restores the old behaviour.
    """
    magics = _EXEC_MAGIC.get(sys.platform)
    if magics is None:
        return True
    try:
        with open(path, "rb") as f:
            head = f.read(4)
    except OSError:
        return True

    return head.startswith(magics)


def _pin(path: str, private_dir: str | None = None) -> str:
    """Copy the resolved client to a private directory and return the copy.

    :func:`_juicefs_binary` caches a PATH, and the bundled binary lives in a
    site-packages any process in the pod can reinstall: a mid-run install
    swapped the client under a live mount and every checkpoint after it failed
    ("No help topic for 'checkpoint'") for five days (2026-10-11). Pinning a
    copy at first resolution makes what this process runs immutable. A failed
    copy keeps the original path, which is the old behaviour.
    """
    if sys.platform == "win32":
        return path
    target_dir = private_dir or os.path.join(
        "/run" if os.access("/run", os.W_OK) else tempfile.gettempdir(),
        f"flyteplugins-union-{os.getpid()}",
    )
    try:
        os.makedirs(target_dir, mode=0o700, exist_ok=True)
        os.chmod(target_dir, 0o700)
        dst = os.path.join(target_dir, os.path.basename(path))
        tmp = dst + ".tmp"
        shutil.copyfile(path, tmp)
        os.chmod(tmp, 0o700)
        os.replace(tmp, dst)
    except OSError as e:
        _logger.warning("could not pin the juicefs client %s (%s); running it in place", path, e)
        return path
    _logger.debug("pinned the juicefs client %s as %s", path, dst)
    return dst


def _juicefs_binary() -> str:
    """Resolve the path to the ``juicefs`` binary.

    Order:

    1. ``$UNION_JUICEFS_BINARY``, if set. The override exists for a client the
       wheel does not ship: a fork build, or a platform whose wheel carries the
       wrong architecture. The Rust ``union-volume`` crate has always honoured
       this name; Python did not, which made every instruction to "just set
       UNION_JUICEFS_BINARY" quietly false.
    2. Bundled binary shipped inside the wheel under
       ``flyteplugins.union.io._internal._juicefs/bin/juicefs`` (or
       ``juicefs.exe`` on Windows) — but only if it can actually run here.
       Platform-specific wheels carry it; the sdist does not.
    3. ``juicefs`` on the system ``PATH`` — for sdist installs and
       containers that provide the binary by other means.

    Raises :class:`NonRecoverableError` if none is available.
    """
    cached = getattr(_juicefs_binary, "_cached", None)
    if cached is not None:
        return cached

    bin_name = "juicefs.exe" if sys.platform == "win32" else "juicefs"

    override = os.environ.get(_BINARY_ENV_VAR)
    if override:
        if not os.path.isfile(override):
            raise NonRecoverableError(f"${_BINARY_ENV_VAR} is set to {override!r}, which is not a file.")
        if not os.access(override, os.X_OK):
            try:
                os.chmod(override, 0o755)
            except OSError as e:
                raise NonRecoverableError(
                    f"${_BINARY_ENV_VAR} is set to {override!r}, which is not executable: {e}"
                ) from e
        if not _runs_here(override):
            raise NonRecoverableError(
                f"${_BINARY_ENV_VAR} is set to {override!r}, which is not an executable this "
                f"platform ({sys.platform}) can run. Download the client for this platform."
            )
        override = _pin(override)
        _juicefs_binary._cached = override  # type: ignore[attr-defined]  # ty: ignore[unresolved-attribute]

        return override

    wrong_platform = None
    try:
        bundled = resources.files("flyteplugins.union.io._internal._juicefs") / "bin" / bin_name
        if bundled.is_file():
            # importlib.resources may return a MultiplexedPath / Zip resource;
            # use ``as_file`` to materialize a real filesystem path. For a
            # plain wheel install this is a no-op (resource is already a file).
            path = str(bundled)
            if not _runs_here(path):
                # Fall through to PATH rather than exec it. Remembered so the
                # error below can say what was wrong with it, instead of
                # claiming nothing was found when a 66 MB binary is sitting
                # right there.
                wrong_platform = path
            else:
                if not os.access(path, os.X_OK):
                    # Some installers (e.g. zipapp) strip exec bits; restore them.
                    try:
                        os.chmod(path, 0o755)
                    except OSError:
                        pass
                path = _pin(path)
                _juicefs_binary._cached = path  # type: ignore[attr-defined]  # ty: ignore[unresolved-attribute]

                return path
    except (FileNotFoundError, ModuleNotFoundError):
        pass

    on_path = shutil.which(bin_name)
    if on_path is not None and _runs_here(on_path):
        on_path = _pin(on_path)
        _juicefs_binary._cached = on_path  # type: ignore[attr-defined]  # ty: ignore[unresolved-attribute]

        return on_path

    if wrong_platform is not None:
        raise NonRecoverableError(
            f"the bundled {bin_name!r} at {wrong_platform} is not an executable this platform "
            f"({sys.platform}) can run, and no usable {bin_name!r} was found on PATH.\n"
            f"Set ${_BINARY_ENV_VAR} to a {sys.platform} build of the client, or install a "
            f"platform-specific flyteplugins-union wheel."
        )

    checkout = _source_checkout()
    if checkout is not None:
        # An editable install: wheels bundle the client, a checkout does not.
        raise NonRecoverableError(
            f"{bin_name!r} not found. This is a source checkout of flyteplugins-union, which does "
            f"not include the client that wheels bundle. Stage it for this machine:\n"
            f"  make -C {checkout} juicefs"
        )
    raise NonRecoverableError(
        f"{bin_name!r} not found. Either install a platform-specific "
        f"flyteplugins-union wheel that bundles the binary, set "
        f"${_BINARY_ENV_VAR} to a client build, or make a "
        f"{bin_name!r} binary available on the task image's PATH."
    )


_BUNDLE_TOOL = Path("maint_tools") / "bundle_juicefs.py"


def _source_checkout() -> Optional[Path]:
    """The repository root when running from a source checkout, else ``None``."""
    for parent in Path(__file__).resolve().parents:
        if (parent / _BUNDLE_TOOL).is_file():
            return parent
    return None


def _client_env(region: Optional[str] = None) -> dict:
    """Environment for a client subprocess: ours, plus the injected access keys
    and the region the store insists on (see :func:`compat_region_default`)."""
    env = dict(os.environ)
    export_access_key_env(env, region=region)
    apply_client_memory_limit(env)
    return env


async def _run_check_async(cmd: list, *, region: Optional[str] = None) -> None:
    """Run ``cmd`` and raise :class:`VolumeCommandError` on a non-zero exit.

    Runs the command via :func:`asyncio.create_subprocess_exec` and awaits it
    so the event loop stays responsive *and* the wait is cancellable — if the
    awaiting task is cancelled, the child is reaped rather than stranded on a
    worker thread (which is what ``asyncio.to_thread(subprocess.run, ...)``
    would do).
    """
    proc = await asyncio.create_subprocess_exec(
        *cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=_client_env(region)
    )
    out, err = await proc.communicate()
    if proc.returncode != 0:
        stderr = err.decode(errors="replace")
        raise VolumeCommandError(
            f"command failed (rc={proc.returncode}): {' '.join(cmd)}\n"
            f"stdout: {out.decode(errors='replace')}\nstderr: {stderr}"
            f"{_region_hint(cmd, stderr)}{_expired_token_hint(stderr)}",
        )


# S3 errors that all mean the same thing: the endpoint we used is not the one
# this bucket lives behind. juicefs reports them inside a wall of retries and a
# CreateBucket attempt it only makes because the PutObject probe was redirected,
# so the actual cause — a region mismatch — is three errors deep in the output.
_WRONG_REGION_MARKERS = (
    "PermanentRedirect",
    "InvalidLocationConstraint",
    "AuthorizationHeaderMalformed",
    "the bucket you are attempting to access must be addressed using the specified endpoint",
)


def _expired_token_hint(stderr: str) -> str:
    """Point at stale static credentials shadowing a profile.

    Static AWS_* variables take precedence over $AWS_PROFILE in every AWS
    credential chain, so once someone has exported a session's keys into their
    shell, `aws sso login` cannot dislodge them — it refreshes the profile the
    environment is no longer consulting. The failure is an ExpiredToken from a
    login that visibly just succeeded, which is about as confusing as it gets.

    Only fires when both an exported session token and a profile are present,
    which is the combination that means "these were exported from that profile
    and have since expired". Exported credentials with no profile set are a
    deliberate choice and get the plain error.
    """
    if "ExpiredToken" not in stderr and "token has expired" not in stderr.lower():
        return ""
    if not os.environ.get("AWS_SESSION_TOKEN"):
        return ""
    profile = os.environ.get("AWS_PROFILE")
    if not profile:
        return ""

    return (
        f"\n\nhint: AWS_SESSION_TOKEN is set in this shell AND AWS_PROFILE={profile!r}. Static "
        f"AWS_* variables take precedence over the profile, so `aws sso login` refreshed a profile "
        f"nothing is reading and these exported keys are the expired ones. Drop them:\n"
        f"  unset AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN"
    )


def _bucket_from_cmd(cmd: list) -> Optional[str]:
    """The bucket name out of a ``--bucket`` argument, however it is spelled.

    The value may be ``s3://bucket/prefix`` or a full
    ``https://s3.<region>.amazonaws.com/bucket/prefix``, so take the first path
    segment after the host rather than assuming a scheme.
    """
    try:
        value = cmd[cmd.index("--bucket") + 1]
    except (ValueError, IndexError):
        return None
    rest = value.split("://", 1)[-1]
    parts = [p for p in rest.split("/") if p]
    if not parts:
        return None
    host = parts[0]
    if "amazonaws.com" in host or ("." in host and len(parts) > 1):
        return parts[1] if len(parts) > 1 else None

    return host


def _region_hint(cmd: list, stderr: str) -> str:
    """Name the bucket's real region when the failure was a region mismatch.

    S3 returns ``x-amz-bucket-region`` even on a 403, so an unauthenticated HEAD
    answers the only question that matters here. Worth a request on a path that
    has already failed: without it the user gets three screens of retries whose
    root cause is one wrong word.

    Never raises and never blocks for long — a hint that fails to materialize
    just leaves the original error as it was.
    """
    low = stderr.lower()
    if not any(m.lower() in low for m in _WRONG_REGION_MARKERS):
        return ""
    bucket = _bucket_from_cmd(cmd)
    if not bucket:
        return ""

    actual = bucket_region(bucket)
    if not actual:
        return ""

    return (
        f"\n\nhint: bucket {bucket!r} is in {actual}, and the endpoint above is not. "
        f"Pass region={actual!r} (or --region {actual} on the CLI), or set AWS_REGION={actual}."
    )


def _is_nfs_mount(path: str) -> bool:
    """True if *path* is an NFS mountpoint, on Linux or macOS.

    Needed as its own predicate because :func:`_is_fuse_mount` reads
    ``/proc/self/mountinfo``, which does not exist on macOS — so reusing it for
    the NFS mount path would report "not mounted" on the one platform this
    mount path exists for, and every mount would time out after succeeding.

    macOS is checked by parsing ``mount``, whose line reads
    ``127.0.0.1:/ on /path (nfs, nodev, nosuid, mounted by someone)``. Note the
    path there is the RESOLVED one: /var is a symlink to /private/var, so a
    caller that passes an unresolved path would never match. Resolve before
    comparing.
    """
    target = os.path.realpath(path)
    if sys.platform == "darwin":
        try:
            out = subprocess.run(["/sbin/mount"], capture_output=True, text=True, timeout=20, check=False).stdout
        except (OSError, subprocess.SubprocessError):
            return False
        for line in out.splitlines():
            # " on <path> (" is the delimiter; a bare path match would also hit
            # a mount whose source string happens to contain it.
            marker = f" on {target} ("
            if marker in line:
                return "nfs" in line.split(marker, 1)[1].lower()
        return False

    try:
        with open("/proc/self/mountinfo") as f:
            for line in f:
                parts = line.split()
                if len(parts) < 5 or os.path.realpath(parts[4]) != target:
                    continue
                try:
                    sep = parts.index("-")
                except ValueError:
                    continue
                if len(parts) > sep + 1 and parts[sep + 1].startswith("nfs"):
                    return True
    except OSError:
        return False

    return False


def _is_fuse_mount(path: str) -> bool:
    """True if *path* is a FUSE mount (not just any mountpoint)."""
    try:
        with open("/proc/self/mountinfo") as f:
            for line in f:
                # Format: id parent maj:min root mountpoint opts ... - fstype source super_opts
                parts = line.split()
                if len(parts) < 5 or parts[4] != path:
                    continue
                try:
                    sep = parts.index("-")
                except ValueError:
                    continue
                if len(parts) > sep + 1 and parts[sep + 1].startswith("fuse"):
                    return True
    except OSError:
        pass
    return False


def _sync_filesystem(path: str) -> None:
    """Flush the filesystem containing path, falling back to process-wide sync."""
    syncfs = getattr(os, "syncfs", None)
    if syncfs is not None:
        fd: Optional[int] = None
        try:
            fd = os.open(path, os.O_RDONLY)
            syncfs(fd)
            return
        except OSError:
            pass
        finally:
            if fd is not None:
                os.close(fd)

    os.sync()


# JuiceFS exposes runtime metrics through the virtual ``.stats`` file at the
# root of a live mount, one ``<name> <value>`` line each. Two gauges track
# data that's written locally but not yet durable in the object store (only
# meaningful with ``--writeback``):
#   * ``staging_blocks``         — blocks sitting in the staging dir, queued
#   * ``staging_writing_blocks`` — blocks currently uploading
# When both reach 0 the writeback queue has fully drained to object storage.
# Substring matching keeps us robust to the ``juicefs_`` scrape prefix and to
# minor metric renames across versions; note ``staging_block_bytes`` /
# ``staging_block_errors`` use ``staging_block_`` (singular) and so do NOT
# match ``staging_blocks``.
_STAGING_GAUGE_TOKENS = ("staging_blocks", "staging_writing_blocks")


def _read_staging_blocks(mount_path: str) -> Optional[int]:
    """Return the count of not-yet-uploaded writeback blocks for a live mount.

    Reads ``<mount_path>/.stats`` and sums the staging gauges. The return value
    distinguishes two outcomes that callers must treat very differently:

    * ``int`` (>= 0) — a *definitive* count. Either the staging gauges are
      present (their sum), or ``.stats`` read fine but exposes no staging gauge
      at all, which means writeback isn't engaged (or this build omits the
      metric) and nothing is staged — a definitive ``0``.
    * ``None`` — ``.stats`` could not be read at all (``OSError``). This is
      *"unknown"*, not *"drained"*: the mount is typically wedged or gone, so
      we genuinely cannot tell whether the staging queue is empty. Callers must
      treat this as "not confirmed durable" rather than a false all-clear —
      see :func:`_drain_writeback`.

    Note the earlier behavior collapsed "unreadable" and "no gauge present"
    both to ``None``; they are now split so a wedged mount (unknown) can't be
    mistaken for a quiesced one (zero).
    """
    try:
        with open(os.path.join(mount_path, ".stats")) as f:
            raw = f.read()
    except OSError:
        return None

    total = 0
    for line in raw.splitlines():
        parts = line.split()
        if len(parts) < 2:
            continue
        name = parts[0]
        if not any(tok in name for tok in _STAGING_GAUGE_TOKENS):
            continue
        try:
            # Gauges are integers but may serialize as floats ("3" / "3.0").
            value = int(float(parts[-1]))
        except ValueError:
            continue
        total += value
    # ``.stats`` was readable: even if it carried no staging gauge, that's a
    # definitive "nothing staged" (0), not "unknown" (None).
    return total


# Writes the client refused with ENOSPC during this mount, from the
# ``fuse_ops_io_errors`` counter (``.stats`` renders its errno label into the
# name). The one place the client returns ENOSPC is the slice allocator running
# out of its writer session's 42-bit lane (juicefs pkg/meta NewSlice); volumes
# are formatted without a capacity, so there is no other source. A FUSE
# passthrough write lands in a staging file and is copied into the volume after
# close(2) has already returned 0, so this refusal never reaches the writer: the
# counter is the only trace of it.
_REFUSED_WRITE_TOKEN = "fuse_ops_io_errors_ENOSPC"


def _read_refused_writes(mount_path: str) -> Optional[int]:
    """How many operations this mount's client refused with ENOSPC; ``None`` if ``.stats`` is unreadable."""
    try:
        with open(os.path.join(mount_path, ".stats")) as f:
            raw = f.read()
    except OSError:
        return None
    total = 0
    for line in raw.splitlines():
        parts = line.split()
        if len(parts) < 2 or not parts[0].endswith(_REFUSED_WRITE_TOKEN):
            continue
        try:
            total += int(float(parts[-1]))
        except ValueError:
            continue
    return total


@syncify
async def _drain_writeback(mount_path: str, *, timeout: float = 600.0, poll_interval: float = 0.5) -> bool:
    """Block until the writeback staging queue drains to zero (or ``timeout``).

    Returns ``True`` only when the staging queue is *confirmed* empty — every
    staged block has uploaded to object storage (or there was nothing staged:
    a readable ``.stats`` with the gauges at zero / absent, i.e. writeback off).
    Returns ``False`` when drainage cannot be confirmed: the ``timeout`` elapsed
    with blocks still pending, **or** ``.stats`` is unreadable so we can't
    observe the queue at all (a wedged or vanished mount). The "unknown" case
    must map to ``False``, never ``True`` — a false all-clear here lets a caller
    publish a snapshot over chunks that never reached object storage, which a
    later hard-kill turns into permanent dangling references (EIO on read).

    This never *blocks* on the unknown case — it returns ``False`` immediately.
    The "must never block a commit forever on a signal we can't observe" goal is
    preserved (we don't spin), but the honest answer to an unobservable queue is
    "not drained", which the caller is responsible for handling (skip/abort the
    snapshot rather than seal a non-durable one).

    Soft watermark: it waits for everything staged at poll time to finish
    uploading, but writes arriving during the drain may extend it — the
    intended behavior for the periodic-commit / commit-then-hand-off case (the
    published index should reference chunks that are actually durable).

    ``@syncify`` exposes both forms from one implementation: ``await
    _drain_writeback.aio(...)`` for async callers (the backend) and
    ``_drain_writeback(...)`` for sync ones. The inter-poll wait is an
    ``asyncio.sleep`` (not a blocking ``time.sleep`` on a worker thread): the
    drain can run the full ``timeout`` (default 600s), and a blocking wait that
    long is uninterruptible on cancellation and hogs the shared executor.
    ``_read_staging_blocks`` is a tiny ``.stats`` read, called inline between naps.
    """
    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout
    pending = _read_staging_blocks(mount_path)
    if pending is None:
        # ``.stats`` unreadable — the staging queue is unobservable (mount
        # wedged or gone). We cannot confirm it drained, so report "not
        # drained" rather than a false all-clear. Returns immediately; does not
        # block.
        _logger.warning(
            "[Volume.commit] writeback staging stats unreadable at %s; cannot confirm drain — treating as NOT drained",
            mount_path,
        )
        return False
    while pending and pending > 0:
        if loop.time() >= deadline:
            _logger.warning(
                "[Volume.commit] writeback drain timed out after %.0fs with %d block(s) still staged at %s",
                timeout,
                pending,
                mount_path,
            )
            return False
        await asyncio.sleep(poll_interval)
        pending = _read_staging_blocks(mount_path)
        if pending is None:
            # ``.stats`` became unreadable mid-drain (mount wedged/vanished)
            # while blocks were still staged. We can no longer confirm those
            # blocks uploaded, so report "not drained" — the still-staged data
            # may never have reached object storage.
            _logger.warning(
                "[Volume.commit] writeback staging stats became unreadable mid-drain at %s; "
                "cannot confirm drain — treating as NOT drained",
                mount_path,
            )
            return False
    return True


class JuiceFSVolumeBackend:
    """Orchestrates the JuiceFS client binary against a :class:`MetadataStore`.

    Store-shaped operations (start/stop/flush/snapshot/disjoint counters)
    are delegated to the active :class:`MetadataStore`; this class only
    knows about the ``juicefs`` CLI surface (format, mount, dump/load,
    status, unmount).
    """

    name = "juicefs"

    @property
    def client_binary(self) -> str:
        return _juicefs_binary()

    def store(self, metadata_store_type: str) -> MetadataStore:
        return get_metadata_store(metadata_store_type)

    async def format(
        self,
        *,
        storage: str,
        bucket: str,
        meta_url: str,
        name: str,
        access_key: Optional[str] = None,
        region: Optional[str] = None,
    ) -> None:
        cmd = [self.client_binary, "format", "--storage", storage, "--bucket", bucket]
        # Azure (wasb) Managed/Workload Identity: JuiceFS builds the blob endpoint
        # as https://<access-key>.<domain>, so the storage account must be passed
        # as --access-key (with no --secret-key, which selects the
        # DefaultAzureCredential path). The value is persisted into the volume's
        # format settings, so mount() reuses it from metadata — no creds at mount.
        if access_key:
            cmd += ["--access-key", access_key]
        cmd += [meta_url, name]
        await _run_check_async(cmd, region=region)

    async def config_bucket(self, *, meta_url: str, bucket: str, access_key: Optional[str] = None) -> None:
        """Rewrite ``Format.Bucket`` in an existing volume's metadata.

        ``juicefs config`` is a metadata-only operation (no object storage
        I/O); when the bucket already matches it is a no-op. mount() calls
        this on every mount-from-index to reconcile the metadata's baked-in
        bucket with the volume record's — see the mount path for rationale.
        """
        cmd = [self.client_binary, "config", meta_url, "--bucket", bucket]
        if access_key:
            cmd += ["--access-key", access_key]
        cmd += ["--yes"]
        await _run_check_async(cmd)

    async def dump_metadata(self, meta_url: str, dump_path: str, *, keep_secret_key: bool = False) -> None:
        """Dump a metadata store to an intermediate file, binary format.

        ``--binary`` rather than the default JSON, because the JSON load path
        is what makes a migration fail on any volume with a lot of hardlinks —
        a pnpm store or uv-hardlinked venvs are enough. On a KV store
        ``LoadMeta`` rewrites every hardlinked inode's nlink and parents in ONE
        transaction after the batched pairs, which blows badger's ~100k-op
        transaction cap:

            <FATAL>: Txn is too big to fit into one request

        The binary (v2) format emits parents as ordinary pairs batched through
        ``insertKVs``, so no single giant transaction is built.

        Safe to change: this file is a temporary intermediate written and
        consumed inside one :meth:`Volume.migrate_metadata_store_type` call and
        deleted afterwards. No published volume index is in this format, and
        both halves always run against the same client binary.
        """
        cmd = [self.client_binary, "dump", meta_url, dump_path, "--binary"]
        if keep_secret_key:
            # A dump that becomes another volume's metadata (Volume.clone) must
            # keep the encryption key and storage secrets, or the copy can't
            # read its own chunks.
            cmd.append("--keep-secret-key")
        await _run_check_async(cmd)

    async def load_metadata(self, meta_url: str, dump_path: str) -> None:
        """Load a metadata store from a :meth:`dump_metadata` file."""
        await _run_check_async([self.client_binary, "load", meta_url, dump_path, "--binary"])

    def supports_checkpoint(self) -> bool:
        """Whether the resolved juicefs binary ships the `checkpoint` verb.

        Feature-detected once per process (same rollout story as
        --slice-domain): the pinned upstream binary falls back to the
        orchestrated snapshot+drain path.
        """
        cached = getattr(self, "_checkpoint_support", None)
        if cached is None:
            try:
                r = subprocess.run(
                    [self.client_binary, "checkpoint", "--help"],
                    capture_output=True,
                    text=True,
                    timeout=10,
                    check=False,
                )
                cached = r.returncode == 0 and "drain-timeout" in r.stdout
            except (OSError, subprocess.SubprocessError):
                cached = False
            self._checkpoint_support = cached
        return cached

    def supports_delta_checkpoint(self) -> bool:
        """Whether the resolved binary can write delta checkpoints
        (`checkpoint --delta/--json`, `checkpoint-confirm`,
        `checkpoint-restore --delta`). Feature-detected once per process."""
        cached = getattr(self, "_delta_checkpoint_support", None)
        if cached is None:
            try:
                ck = subprocess.run(
                    [self.client_binary, "checkpoint", "--help"],
                    capture_output=True,
                    text=True,
                    timeout=10,
                    check=False,
                )
                rs = subprocess.run(
                    [self.client_binary, "checkpoint-restore", "--help"],
                    capture_output=True,
                    text=True,
                    timeout=10,
                    check=False,
                )
                cached = (
                    ck.returncode == 0
                    and "--delta" in ck.stdout
                    and "--json" in ck.stdout
                    and rs.returncode == 0
                    and "--delta" in rs.stdout
                )
            except (OSError, subprocess.SubprocessError):
                cached = False
            self._delta_checkpoint_support = cached
        return cached

    async def confirm_checkpoint(self, mount_path: str, read_ts: int) -> None:
        """Tell the mount its checkpoint at ``read_ts`` was published, making it
        the base later delta checkpoints are taken against."""
        await _run_check_async([self.client_binary, "checkpoint-confirm", mount_path, str(int(read_ts))])

    def restore_chain(self, base: str, deltas: "list[str]", meta_url: str) -> None:
        """Materialize ``base`` plus ``deltas`` (in order) into the store at
        ``meta_url`` through `juicefs checkpoint-restore --delta`."""
        cmd = [self.client_binary, "checkpoint-restore", base, meta_url]
        for d in deltas:
            cmd += ["--delta", d]
        r = subprocess.run(cmd, capture_output=True, text=True, check=False, env=_client_env())
        if r.returncode != 0:
            raise VolumeCommandError(
                f"juicefs checkpoint-restore of a {len(deltas)}-delta chain failed (rc={r.returncode}): "
                f"{((r.stdout or '') + (r.stderr or ''))[-2000:]}"
            )

    async def checkpoint_via_verb(
        self,
        mount_path: str,
        dst: str,
        drain_timeout: float = 600.0,
        on_pinned: Optional[Callable[[], Awaitable[None]]] = None,
        *,
        delta: bool = False,
        result: Optional[dict] = None,
    ) -> bool:
        """Run `juicefs checkpoint MOUNT DST` — the in-client verb that
        flushes, snapshots the metadata store to ``dst``, and blocks until
        the writeback staging queue drains (drain AFTER snapshot, so the
        snapshot only references durable chunks). Raises
        :class:`VolumeCommandError` on failure; the live mount is intact.

        A client that can say when the snapshot's content became fixed prints
        ``snapshot pinned`` then, before writing the snapshot out and before
        the drain; ``on_pinned`` is awaited at that moment. Returns whether it
        was (older clients never announce the pin). If ``on_pinned`` raises,
        the command is stopped and the error propagates.

        ``delta=True`` asks for a delta checkpoint (see
        :mod:`._chain`); :class:`NoDeltaBaseError` means the mount has no
        confirmed checkpoint to take one against. A ``result`` dict is filled
        with the command's JSON result (``kind``, ``read_ts``, ``base``) --
        passing one (or ``delta``) is what makes the command print it.
        """
        args = [self.client_binary, "checkpoint", mount_path, dst, "--drain-timeout", str(int(drain_timeout))]
        if delta:
            args.append("--delta")
        if result is not None:
            args.append("--json")
        proc = await asyncio.create_subprocess_exec(
            *args,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            env=_client_env(),
        )
        assert proc.stdout is not None
        out = bytearray()
        pinned = False
        try:
            while True:
                chunk = await proc.stdout.read(65536)
                if not chunk:
                    break
                out += chunk
                if on_pinned is not None and not pinned and _PIN_LINE_RE.search(out):
                    pinned = True
                    await on_pinned()
        except BaseException:
            with contextlib.suppress(ProcessLookupError):
                proc.kill()
            await proc.wait()
            raise
        await proc.wait()
        text = out.decode(errors="replace")
        if proc.returncode != 0:
            cls = NoDeltaBaseError if delta and "no delta base" in text else VolumeCommandError
            raise cls(f"juicefs checkpoint {mount_path} -> {dst} failed (rc={proc.returncode}): {text[-2000:]}")
        if result is not None:
            parsed = _last_json_object(text)
            if parsed is None or "kind" not in parsed:
                raise VolumeCommandError(
                    f"juicefs checkpoint {mount_path} -> {dst} printed no JSON result "
                    f"(is the mount's client older than the command?): {text[-1000:]}"
                )
            result.update(parsed)
        return pinned

    def supports_slice_domain(self) -> bool:
        """Whether the resolved juicefs binary understands --slice-domain.

        Feature-detected from ``juicefs mount --help`` once per process so
        the pinned upstream binary (no domain support) keeps working while
        the forked client picks the flag up automatically.
        """
        cached = getattr(self, "_slice_domain_support", None)
        if cached is None:
            try:
                out = subprocess.run(
                    [self.client_binary, "mount", "--help"],
                    capture_output=True,
                    text=True,
                    timeout=10,
                    check=False,
                ).stdout
                cached = "--slice-domain" in out
            except (OSError, subprocess.SubprocessError):
                cached = False
            self._slice_domain_support = cached
            if not cached:
                _logger.info(
                    "[Volume.mount] juicefs binary has no --slice-domain support; "
                    "falling back to counter-offset collision avoidance only"
                )
        return cached

    def supports_chunk_layers(self) -> bool:
        """Whether the resolved juicefs binary can give a branch a chunk prefix
        of its own (``config --push-layer``). Feature-detected once."""
        cached = getattr(self, "_chunk_layer_support", None)
        if cached is None:
            try:
                out = subprocess.run(
                    [self.client_binary, "config", "--help"],
                    capture_output=True,
                    text=True,
                    timeout=10,
                    check=False,
                ).stdout
                cached = "--push-layer" in out
            except (OSError, subprocess.SubprocessError):
                cached = False
            self._chunk_layer_support = cached
        return cached

    async def push_chunk_layer(self, meta_url: str, *, name: str, below: int) -> None:
        """Write new chunks under ``name`` from now on; the slices below
        ``below`` stay where they are, read through a layer. Metadata-only, and
        a no-op when the volume already writes under ``name``."""
        await _run_check_async(
            [self.client_binary, "config", meta_url, "--push-layer", name, "--layer-below", str(below), "--yes"]
        )

    def mount_cmd(self, *, config: _MountConfig, meta_url: str, mount_path: str) -> list[str]:
        cmd = [
            self.client_binary,
            "mount",
            # Branches share one bucket but each has a private metadata DB, so a
            # client's slice refcounts can't see sibling/parent references. Any
            # client-side object deletion (slice compaction — fired inline on
            # the read/write path, not bgjob-gated — file purge, trash expiry)
            # may therefore destroy chunks other branches still reference.
            # --max-deletes 0 no-ops the single gate all those paths funnel
            # through (meta.deleteSlice); compaction still rewrites metadata
            # and writes the merged slice, it just never deletes old objects.
            # --no-bgjob additionally stops the hourly cleanup sweeps and
            # shared-bucket meta backups. Garbage is reclaimed by an external
            # reaper that unions live-branch references; never `juicefs gc`.
            "--max-deletes",
            "0",
            "--no-bgjob",
            "--cache-dir",
            config.cache_dir,
            "--max-uploads",
            str(config.max_uploads),
            "--attr-cache",
            str(config.attr_cache),
            "--entry-cache",
            str(config.entry_cache),
            "--dir-entry-cache",
            str(config.dir_entry_cache),
            # Read-throughput / kernel-cache tuning. Applies to RO and RW
            # mounts: widen object-storage prefetch, the read buffer, the
            # readahead window, and the max FUSE request size so cold
            # sequential reads aren't serialized at --prefetch=1 / 128K IOs.
            # Warm re-reads already serve from the kernel page cache.
            "--prefetch",
            str(config.prefetch),
            "--buffer-size",
            str(config.buffer_size),
            "--max-readahead",
            str(config.max_readahead),
            "--max-fuse-io",
            config.max_fuse_io,
        ]
        if config.cache_size_mb is not None:
            # Without this the client uses its 100 GiB default regardless of how
            # big the cache directory actually is -- which silently overruns a
            # sizeLimit-ed emptyDir and gets the pod evicted.
            cmd += ["--cache-size", str(config.cache_size_mb)]
        if config.cache_mode is not None:
            cmd += ["--cache-mode", config.cache_mode]
        if config.enable_xattr:
            cmd.append("--enable-xattr")
        if config.slice_domain and self.supports_slice_domain():
            # Partition this writer session's slice IDs (and therefore its
            # object keys) into its own lane — collision-proof against every
            # other session sharing the bucket. The claim protocol
            # (_domains.claim_domain) guarantees the domain is unique.
            cmd += ["--slice-domain", str(config.slice_domain)]
        if config.read_only:
            # JuiceFS read-only mount: writes through the FUSE mount return
            # EROFS. Implies writeback is moot (no chunks to flush).
            cmd.append("--read-only")
        elif config.writeback:
            cmd.append("--writeback")
            if config.upload_delay:
                cmd += ["--upload-delay", config.upload_delay]
            # FUSE kernel writeback-cache mode: batch small writes in the page
            # cache. Opt-in (default False) — commit() runs syncfs before
            # draining the staging queue, so this is a mtime/durability
            # tradeoff, not a correctness one. See _MountConfig.writeback_cache.
            if config.writeback_cache:
                cmd += ["-o", "writeback_cache"]
        cmd += [meta_url, mount_path]
        return cmd

    def nfs_mount_cmd(
        self,
        *,
        config: _MountConfig,
        meta_url: str,
        mount_path: str,
        attr_timeout_ms: int = 1000,
        serve_only: bool = False,
    ) -> list[str]:
        """``juicefs nfsmount``: serve the volume over NFSv3 on loopback and let
        the OS's own NFS client mount it, with no FUSE in the picture.

        This exists for macOS. Mounting there the normal way needs macFUSE, a
        kernel extension whose load requires an interactive approval — so it
        cannot be installed unattended and cannot be tested in CI at all.
        ``mount_nfs`` against 127.0.0.1 needs neither root nor a kext.

        It is NOT a way around the mount broker: on Linux the kernel mount still
        needs CAP_SYS_ADMIN however the filesystem is served, so an
        unprivileged task pod gains nothing from this and should keep using the
        broker's descriptor handoff.

        The flag set is deliberately derived from :meth:`mount_cmd` rather than
        written independently, so cache sizing, prefetch, the shared-bucket
        deletion guards and the slice domain cannot drift between the two mount
        paths. Dropped: the FUSE-only ``--max-fuse-io`` (sizes a FUSE request)
        and ``--enable-xattr`` (exposes xattrs through the FUSE mount), and
        ``--writeback`` / ``--upload-delay``, because an NFS mount writes
        through (see below). ``juicefs nfsmount --help`` accepts every other
        flag used here, which the tests assert.
        """
        cmd = self.mount_cmd(config=config, meta_url=meta_url, mount_path=mount_path)
        # mount_cmd lays out [binary, "mount", ...flags..., meta_url, mount_path].
        assert cmd[1] == "mount", "mount_cmd no longer puts the verb second"
        flags, tail = cmd[2:-2], cmd[-2:]

        out: list[str] = []
        skip_next = False
        for i, tok in enumerate(flags):
            if skip_next:
                skip_next = False
                continue
            if tok == "--max-fuse-io":
                skip_next = True  # takes a value
                continue
            if tok == "--enable-xattr":
                continue
            # NFS writes through: no --writeback, so a write is in object
            # storage before it completes. A writeback queue would need its
            # drain confirmed before a seal, and the only window onto it is the
            # mount's `.stats` file, which the NFS server does not serve. With
            # nothing staged there is nothing to confirm.
            if tok == "--writeback":
                continue
            if tok == "--upload-delay":
                skip_next = True
                continue
            # `-o writeback_cache` is a FUSE mount option; NFS has no analogue.
            if tok == "-o":
                skip_next = True
                continue
            out.append(tok)

        nfs = [self.client_binary, "nfsmount", "--attr-timeout-ms", str(attr_timeout_ms)]
        if serve_only:
            nfs.append("--serve-only")

        return nfs + out + tail

    def is_mounted(self, mount_path: str) -> bool:
        return _is_fuse_mount(mount_path)

    def is_nfs_mounted(self, mount_path: str) -> bool:
        return _is_nfs_mount(mount_path)

    async def unmount(self, mount_path: str, *, flush: bool = False) -> None:
        cmd = [self.client_binary, "umount"]
        if flush:
            cmd.append("--flush")
        cmd.append(mount_path)

        # fusermount can return EBUSY transiently when the kernel hasn't
        # released the mount yet (page cache writeback, lingering FD on the
        # caller side, etc.). Retry a handful of times with backoff before
        # surfacing the error.
        delays = [0.5, 1.0, 2.0, 4.0]
        rc: int = 0
        stdout = stderr = ""
        for attempt, delay in enumerate([0.0, *delays]):
            if delay:
                await asyncio.sleep(delay)
            proc = await asyncio.create_subprocess_exec(
                *cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=_client_env()
            )
            out, err = await proc.communicate()
            rc = proc.returncode or 0
            stdout = out.decode(errors="replace")
            stderr = err.decode(errors="replace")
            if rc == 0:
                return
            if "mtab" in stderr.lower():
                # fusermount couldn't reach its mount table — /etc/mtab is
                # missing (or read-only) in this image. Retrying won't fix it,
                # so surface a distinct, recoverable error the seal can fall
                # back on, with the one-line remediation.
                raise VolumeUnmountUnsupportedError(
                    f"cannot unmount {mount_path}: fusermount could not access its mount table "
                    f"(/etc/mtab). This image is missing the /etc/mtab -> /proc/self/mounts symlink "
                    f"that fusermount needs. Add `RUN ln -sf /proc/self/mounts /etc/mtab` to the task "
                    f"image (or otherwise make /etc/mtab a writable symlink to /proc/self/mounts).\n"
                    f"command (rc={rc}): {' '.join(cmd)}\nstdout: {stdout}\nstderr: {stderr}",
                )
            if "Device or resource busy" not in stderr:
                raise VolumeUnmountError(
                    f"command failed (rc={rc}): {' '.join(cmd)}\nstdout: {stdout}\nstderr: {stderr}",
                )
            _logger.warning(
                "[Volume.unmount] %s busy (attempt %d/%d), retrying",
                mount_path,
                attempt + 1,
                len(delays) + 1,
            )
        raise VolumeUnmountError(
            f"command failed (rc={rc}): {' '.join(cmd)}\nstdout: {stdout}\nstderr: {stderr}",
        )

    def sync_filesystem(self, path: str) -> None:
        _sync_filesystem(path)

    async def drain_writeback(self, mount_path: str, *, timeout: float = 600.0) -> bool:
        """Block until the writeback staging queue at *mount_path* drains to
        zero (or *timeout*). Returns ``True`` if drained / nothing to wait on,
        ``False`` on timeout. See :func:`_drain_writeback`.
        """
        return await _drain_writeback.aio(mount_path, timeout=timeout)

    def refused_writes(self, mount_path: str) -> Optional[int]:
        """Operations the client at *mount_path* refused with ENOSPC since it
        mounted, or ``None`` when that can't be read. See :func:`_read_refused_writes`.
        """
        return _read_refused_writes(mount_path)

    def query_stats_via_mount(self, mount_path: str) -> tuple[Optional[int], Optional[int]]:
        """Return ``(used_bytes, inode_count)`` by reading ``statvfs`` against
        the live FUSE mount.

        Must be called while the mount is still up — this routes the query
        through the mount proc, which holds the authoritative in-memory
        counters. Querying ``juicefs status <meta_url>`` *after* unmount
        often reads stale (0) values because juicefs flushes counters to
        the metadata engine lazily and the flush races with shutdown.

        Returns ``(None, None)`` on any failure so commit/fork are never
        blocked by stats collection.
        """
        # ``statvfs`` is POSIX-only; there are no FUSE mounts on Windows, where
        # the attribute is absent entirely (so stats are simply unavailable).
        statvfs = getattr(os, "statvfs", None)
        if statvfs is None:
            return None, None
        try:
            st = statvfs(mount_path)
        except OSError as e:
            _logger.warning("[Volume.stats] statvfs(%s) failed: %s", mount_path, e)
            return None, None
        used_bytes = (st.f_blocks - st.f_bavail) * st.f_frsize
        inode_count = st.f_files - st.f_ffree
        return int(used_bytes), int(inode_count)

    async def warmup(
        self,
        paths: list,
        *,
        threads: int = 50,
        check: bool = False,
        timeout: float = 3600.0,
    ) -> tuple[bool, str]:
        """Pull (or, with ``check``, just count) cached blocks for ``paths``.

        ``paths`` are paths INSIDE a live mount -- warmup drives the mounted
        filesystem, not the metadata, so it needs the mount up. Returns
        ``(ok, output)``; the output is the client's own summary, which is the
        only place the hit/miss counts exist.

        This is what makes a volume usable offline: a cache miss with no network
        is an I/O error, so "I will be on a plane" has to mean "pull this
        subtree first". The client has had the primitive all along; nothing
        surfaced it.
        """
        argv = [self.client_binary, "warmup", "--threads", str(threads)]
        if check:
            argv.append("--check")
        argv += [str(p) for p in paths]
        proc = await asyncio.create_subprocess_exec(
            *argv,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            env=_client_env(),
        )
        try:
            out, _ = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        except asyncio.TimeoutError:
            proc.kill()
            await proc.wait()
            return False, f"warmup did not finish within {timeout:.0f}s"
        text = out.decode(errors="replace")
        return proc.returncode == 0, text

    async def query_format(self, meta_url: str) -> "Optional[dict]":
        """The volume's JuiceFS ``Format`` as a dict, or ``None``.

        The whole Setting block, not just the name, because identifying a LOCAL
        store needs more than one field: ``UUID`` is the storage lineage (a
        ``clone`` deliberately rewrites both name and UUID), and ``Bucket`` is
        what distinguishes two volumes that happen to share a name. A caller
        deciding whether an on-disk database is the one it means has to check
        all of them.

        Metadata-only, like :meth:`query_format_name`: this reads the already
        local store and touches no object storage, so it works before any
        credential exists -- which is the point, because it runs before we have
        decided which volume we are mounting.
        """
        try:
            proc = await asyncio.create_subprocess_exec(
                self.client_binary,
                "status",
                meta_url,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=_client_env(),
            )
            out, err = await proc.communicate()
            if proc.returncode != 0:
                _logger.info(
                    "[Volume] juicefs status rc=%s while reading the format: %s",
                    proc.returncode,
                    err.decode(errors="replace")[:200],
                )
                return None
            data = json.loads(out.decode())
            for key in ("Setting", "Format", "setting", "format"):
                section = data.get(key)
                if isinstance(section, dict):
                    return section
            return None
        except Exception as e:
            _logger.info("[Volume] could not read the volume's format: %s", e)
            return None

    async def query_format_name(self, meta_url: str) -> Optional[str]:
        """The volume's JuiceFS format name, or ``None`` if it cannot be read.

        This is the name chunk keys are prefixed with (``<Format.Name>/chunks/``),
        and it is NOT the Volume's own name on a fork: forking copies the
        metadata index forward and only a fresh volume is ever ``format``ted, so
        a fork's chunks stay under its ancestor's name. Anything that needs the
        chunk prefix -- a credential scope, a bucket-level policy, a cache
        audit -- has to read it from the metadata rather than assume it.

        Metadata-only: ``juicefs status`` reads the (already local) store and
        touches no object storage, so this is cheap and works before any
        credential exists.
        """
        try:
            proc = await asyncio.create_subprocess_exec(
                self.client_binary,
                "status",
                meta_url,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=_client_env(),
            )
            out, err = await proc.communicate()
            if proc.returncode != 0:
                _logger.warning(
                    "[Volume] juicefs status rc=%s while reading the format name: %s",
                    proc.returncode,
                    err.decode(errors="replace")[:200],
                )
                return None
            data = json.loads(out.decode())
            # "Setting" is where the Format lives in status output; keep the
            # fallbacks because this is diagnostic JSON, not an API.
            for key in ("Setting", "Format", "setting", "format"):
                section = data.get(key)
                if isinstance(section, dict):
                    name = section.get("Name") or section.get("name")
                    if isinstance(name, str) and name:
                        return name
            _logger.warning("[Volume] juicefs status carried no format name")
            return None
        except Exception as e:
            _logger.warning("[Volume] could not read the volume's format name: %s", e)
            return None

    async def query_stats(self, meta_url: str) -> tuple[Optional[int], Optional[int]]:
        """Best-effort: return ``(used_bytes, inode_count)`` for the volume
        at ``meta_url``. Returns ``(None, None)`` on any failure so commit
        and fork are never blocked by stats collection.
        """
        try:
            proc = await asyncio.create_subprocess_exec(
                self.client_binary,
                "status",
                meta_url,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=_client_env(),
            )
            out, err = await proc.communicate()
            if proc.returncode != 0:
                _logger.warning(
                    "[Volume.stats] juicefs status rc=%s: %s", proc.returncode, err.decode(errors="replace")[:200]
                )
                return None, None
            data = json.loads(out.decode())
            # "Stat" is the key: the Go type is named Statistic but the field
            # on the status struct is Stat, and the JSON carries field names.
            # Reading "Statistic" matched nothing, so every mount's used-bytes
            # and inode count came back empty -- silently, because this is
            # best-effort by design. Caught by diffing against a real client's
            # output rather than by anything failing.
            stat = data.get("Stat") or data.get("Statistic") or {}
            used_bytes: Optional[int] = None
            inode_count: Optional[int] = None
            raw_used = stat.get("UsedSpace")
            if isinstance(raw_used, (int, float)):
                used_bytes = int(raw_used)
            raw_inodes = stat.get("UsedInodes")
            if isinstance(raw_inodes, (int, float)):
                inode_count = int(raw_inodes)
            return used_bytes, inode_count
        except Exception as e:
            _logger.warning("[Volume.stats] failed to query stats: %s", e)
            return None, None
