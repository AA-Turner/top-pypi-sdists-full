"""What a session's disk is: a SandboxVolume (the default, a new one) or a scratch disk; and
the block volumes it mounts (``volumes=``)."""

from __future__ import annotations

import base64
import re
import unicodedata
from dataclasses import dataclass
from typing import Any, Literal, Mapping, Optional, Union

from flyte.types import TypeEngine

from flyteplugins.union.errors import SandboxUsageError
from flyteplugins.union.io._base_volume import Volume
from flyteplugins.union.io._block_volume import ROBlockVolume
from flyteplugins.union.io._internal import _block
from flyteplugins.union.io._sandbox_volume import SandboxSnapshot, SandboxVolume


@dataclass(frozen=True)
class ScratchVolume:
    """A session's disk that stays on the node and ends with the session:
    ``env.session(name, volume=ScratchVolume())``. Its session can't be committed
    or forked. Sessions get a new SandboxVolume by default."""


#: What ``env.session(name, volume=...)`` takes; None is a new SandboxVolume.
SessionVolume = Optional[Union[SandboxVolume, ScratchVolume]]


def disk_fields(volume: SessionVolume) -> dict[str, str]:
    """``volume`` as the session template's ``custom`` carries it, for the
    worker: ``disk`` is ``new``, ``fork`` (with ``disk_volume``, ``disk_base``
    and ``disk_signature``) or ``scratch``. A SandboxSnapshot forks its disk
    alone. Anything but a SandboxVolume or a ScratchVolume is refused here,
    before a session is started."""
    if volume is None:
        return {"disk": "new"}
    if isinstance(volume, ScratchVolume):
        return {"disk": "scratch"}
    if isinstance(volume, SandboxVolume):
        if not volume.base:
            raise SandboxUsageError(
                f"SandboxVolume {volume.name} names no base image: make one with sb.commit() or sb.close(commit=True)"
            )
        if not volume.signature:
            raise SandboxUsageError(
                f"SandboxVolume {volume.name} is signed by no node (a clone, or one made by hand): a session "
                f"starts only on a disk its cluster committed, from sb.commit() or sb.close(commit=True)"
            )
        return {
            "disk": "fork",
            "disk_volume": volume.model_dump_json(),
            "disk_base": volume.base,
            "disk_signature": volume.signature,
        }
    raise SandboxUsageError(
        f"a session's volume is a SandboxVolume (from sb.commit() or sb.close(commit=True)) or ScratchVolume(), "
        f"not a {type(volume).__name__}: a session's disk is an ext4 image laid out for its base, which a "
        f"plain Volume or BlockVolume isn't. To mount block volumes in the session, pass them as volumes= "
        f"(with an 's'): volumes={{'/data': volume}}"
    )


MountMode = Literal["ro", "rw"]

#: What the docs of every mount say: each is a private copy, dropped when its
#: session closes unless committed, and what sandboxed code writes is a
#: filesystem a kernel reads later.
_MOUNT_WARNINGS = """
    Each mounted volume is a private copy of the version named, which is never
    changed. What the session writes to a read-write one is kept only by
    ``sb.volumes[path].commit()``: a session that closes, is cancelled or fails
    drops what it wrote since. A volume committed from a sandbox holds an ext4
    filesystem its code wrote, which the kernel of whatever mounts it next reads:
    for code you don't trust, mount volumes read-only, or none."""


@dataclass(frozen=True)
class Mount:
    """A block volume a session mounts: ``volumes={"/data": Mount(v, mode="rw")}``.

    ``mode="ro"`` (the default) mounts it read-only. ``mode="rw"`` mounts it
    read-write: what the session writes stays in its own copy until
    ``sb.volumes[path].commit()`` makes a new version of it. A bare
    :class:`ROBlockVolume` in ``volumes=`` is ``Mount(it)``.
    """

    volume: ROBlockVolume
    mode: MountMode = "ro"


Mount.__doc__ = (Mount.__doc__ or "") + _MOUNT_WARNINGS

#: What ``env.session(name, volumes=...)`` takes: the path each volume is
#: mounted at in the session, and the volume (a :class:`Mount`, or an
#: :class:`ROBlockVolume`, mounted read-only).
SessionMounts = Optional[Mapping[str, Union[ROBlockVolume, Volume, Mount]]]

#: The most volumes a session mounts (the node's drive slots).
MAX_MOUNTS = 6
#: The longest mount path, in bytes.
MAX_MOUNT_PATH = 256
#: What a volume can't be mounted at or under: the sandbox's own.
_RESERVED = ("/proc", "/sys", "/dev", "/tmp", "/work", "/.union", "/sbx")
#: The backend of a session that mounts volumes: a node older than mounts
#: refuses it, rather than start the session without them.
MOUNTS_BACKEND = "agent+mounts"


def _under(path: str, top: str) -> bool:
    return path == top or path.startswith(top + "/")


def _check_mount_path(path: Any) -> str:
    if not isinstance(path, str):
        raise SandboxUsageError(f"a volume's mount path is a string, not a {type(path).__name__}")
    try:
        size = len(path.encode())
    except UnicodeEncodeError:
        raise SandboxUsageError(f"a mount path is valid UTF-8 (no lone surrogates): {path!r}") from None
    if size > MAX_MOUNT_PATH:
        raise SandboxUsageError(f"a mount path is at most {MAX_MOUNT_PATH} bytes: {path[:40]!r}...")
    if not path.startswith("/"):
        raise SandboxUsageError(f"a mount path is absolute: {path!r}")
    if path == "/":
        raise SandboxUsageError("a volume can't be mounted at /: the session's root is its disk (volume=)")
    if path.endswith("/") or "//" in path:
        raise SandboxUsageError(f"a mount path is normalized (no trailing or doubled '/'): {path!r}")
    if any(c in (".", "..") for c in path.split("/")):
        raise SandboxUsageError(f"a mount path has no '.' or '..' components: {path!r}")
    # C0, DEL and C1, as the node's `char::is_control`.
    if any(unicodedata.category(c) == "Cc" for c in path):
        raise SandboxUsageError(f"a mount path has no control characters: {path!r}")
    for top in _RESERVED:
        if _under(path, top):
            raise SandboxUsageError(
                f"a volume can't be mounted at or under {top}, which the sandbox uses itself: {path!r}"
            )
    return path


def not_a_block_volume(name: str, path: str) -> str:
    """Why a regular (file) volume can't be mounted, with the two ways to get
    one that can, so the error alone is enough to fix it."""
    return (
        f"volume {name} at {path!r} is a regular (file) volume, not a block volume: a sandbox mounts block "
        f"volumes (one ext4 image) only. Either create it as one, with BlockVolume.new(name, size=...) (its "
        f"forks stay block volumes), or convert this one in a task, which copies its files into a new image:\n\n"
        f"    @env.task  # env has pod_template=allow_volumes()\n"
        f"    async def to_block(vol: ROVolume) -> ROBlockVolume:\n"
        f"        return await (await BlockVolume.from_volume(vol)).finalize()\n\n"
        f"and mount what it returns (from the CLI: --with-volume {path}=<its .locator>)."
    )


def _mount_of(path: str, value: Any) -> tuple[ROBlockVolume, MountMode]:
    """``value`` as a mount's volume and mode, or why it can't be one: what
    the node refuses, refused here first."""
    if isinstance(value, Mount):
        volume, mode = value.volume, value.mode
        if mode not in ("ro", "rw"):
            raise SandboxUsageError(f'the volume at {path!r} has mode {mode!r}: "ro" or "rw"')
    else:
        volume, mode = value, "ro"
    if isinstance(volume, (SandboxVolume, ScratchVolume)):
        raise SandboxUsageError(
            f"the volume at {path!r} is a session's disk ({type(volume).__name__}): that goes in volume= (the "
            f"session's own disk), not volumes= (the block volumes it mounts)"
        )
    if not isinstance(volume, Volume):
        raise SandboxUsageError(
            f"volumes= maps a path to a block volume (an ROBlockVolume, or Mount(volume, mode=...)); the value at "
            f"{path!r} is a {type(volume).__name__}"
        )
    if volume.block_size is None:
        raise SandboxUsageError(not_a_block_volume(volume.name, path))
    try:
        _block.parse_size(volume.block_size)
    except Exception as e:
        raise SandboxUsageError(f"volume {volume.name} at {path!r} has a bad block_size: {e}") from None
    if volume.index is None:
        raise SandboxUsageError(
            f"volume {volume.name} at {path!r} has never been committed: mount a committed version of it "
            f"(an ROBlockVolume, from BlockVolume.commit())"
        )
    if volume.metadata_store_type != "badger":
        raise SandboxUsageError(
            f"volume {volume.name} at {path!r} has a {volume.metadata_store_type!r} metadata store: a session "
            f"mounts badger volumes only"
        )
    return volume, mode  # type: ignore[return-value]


def mounts_of(volumes: SessionMounts) -> dict[str, tuple[ROBlockVolume, MountMode]]:
    """``volumes``, checked, by path in order: each mount's volume and mode.
    Every rule the node checks again is checked here first: a committed
    badger block volume of a valid size, an absolute normalized path that is
    not ``/`` nor under the sandbox's own directories, no two mounts the same
    or nested, at most six. Empty for no volumes."""
    if volumes is None:
        return {}
    if isinstance(volumes, (Volume, ScratchVolume)) or not isinstance(volumes, Mapping):
        raise SandboxUsageError(
            f"volumes= is a mapping of path to volume ({{'/data': ro_volume}}), not a {type(volumes).__name__}: "
            f"a session's own disk is volume="
        )
    if len(volumes) > MAX_MOUNTS:
        raise SandboxUsageError(f"a session mounts at most {MAX_MOUNTS} volumes, and volumes= names {len(volumes)}")
    checked = {_check_mount_path(p): v for p, v in volumes.items()}
    paths = sorted(checked)
    # Every pair, not neighbours alone: "/a-b" sorts between "/a" and "/a/b".
    for i, a in enumerate(paths):
        for b in paths[i + 1 :]:
            if _under(b, a) or _under(a, b):
                raise SandboxUsageError(f"volume mounts can't be nested: {a!r} and {b!r}")
    return {path: _mount_of(path, checked[path]) for path in paths}


def mounts_fields(mounts: Mapping[str, tuple[ROBlockVolume, MountMode]]) -> dict[str, Any]:
    """Mounts checked by :func:`mounts_of` as the session template's
    ``custom`` carries them, for the worker: ``mounts``, a list of
    ``{"path", "mode", "volume"}`` in path order, ``volume`` the volume's
    JSON as a string (so its integers stay integers), and ``backend`` set to
    one a node older than mounts refuses. Nothing for no mounts."""
    if not mounts:
        return {}
    return {
        "backend": MOUNTS_BACKEND,
        "mounts": [
            {"path": path, "mode": mode, "volume": volume.model_dump_json()}
            for path, (volume, mode) in sorted(mounts.items())
        ],
    }


def mount_fields(volumes: SessionMounts) -> dict[str, Any]:
    """``volumes``, checked, as the session template's ``custom`` carries
    them (:func:`mounts_of`, then :func:`mounts_fields`)."""
    return mounts_fields(mounts_of(volumes))


def snapshot_fields(snapshot: SandboxSnapshot) -> dict[str, str]:
    """``snapshot`` as the session template's ``custom`` carries it, for the
    worker to restore the session's VM from: ``disk`` is ``snapshot``, with
    the fields of a fork of its volume and ``disk_compat_key``."""
    if not snapshot.compat_key:
        raise SandboxUsageError(
            f"SandboxSnapshot {snapshot.name} names no compat key: make one with sb.snapshot() or sb.suspend()"
        )
    fields = disk_fields(snapshot)
    fields["disk"] = "snapshot"
    fields["disk_compat_key"] = snapshot.compat_key
    return fields


#: What an artifact may be named: the artifact service's rule.
_ARTIFACT_NAME = re.compile(r"[A-Za-z0-9._-]{1,255}")


def keep_fields(
    disk: dict[str, Any],
    *,
    session: str,
    publish: Union[bool, str] = False,
    snapshot_interval: Optional[float] = None,
) -> dict[str, Any]:
    """What a session keeps of its disk, added to ``disk`` (its
    ``disk_fields`` or ``snapshot_fields``) for the worker.

    ``publish`` has the disk committed when the session ends and published as
    an artifact: ``artifact_name`` (``publish`` itself, or ``session``, the
    session's name, for True) and ``artifact_type``, the literal type of a
    SandboxVolume, which the worker can't derive. ``snapshot_interval``
    (seconds) has the node flush the disk that often while the session runs,
    committing nothing: ``disk_flush_s``. Both need a disk that can be
    committed, so neither goes with a ScratchVolume.
    """
    if not publish and snapshot_interval is None:
        return disk
    if disk.get("disk") == "scratch":
        raise SandboxUsageError(
            "a ScratchVolume stays on its node and can't be committed: publish_on_exit= and snapshot_interval= need a "
            "session on a SandboxVolume (the default)"
        )
    fields = dict(disk)
    if publish:
        name = session if publish is True else publish
        if not isinstance(name, str) or not _ARTIFACT_NAME.fullmatch(name):
            raise SandboxUsageError(
                f"a session's disk can't be published as artifact {name!r}: an artifact's name is 1 to 255 of "
                f"letters, digits, '.', '_' and '-'. Name it with publish_on_exit=\"...\" on the SandboxEnvironment"
            )
        fields["artifact_name"] = name
        fields["artifact_type"] = _sandbox_volume_type()
    if snapshot_interval is not None:
        if snapshot_interval <= 0:
            raise SandboxUsageError(f"snapshot_interval must be positive, got {snapshot_interval}")
        fields["disk_flush_s"] = float(snapshot_interval)
    return fields


def _sandbox_volume_type() -> str:
    """The literal type of a SandboxVolume, serialized and in base64: what
    the worker types the published disk as, so it reads back as one."""
    literal_type = TypeEngine.to_literal_type(SandboxVolume)
    return base64.b64encode(literal_type.SerializeToString()).decode("ascii")
