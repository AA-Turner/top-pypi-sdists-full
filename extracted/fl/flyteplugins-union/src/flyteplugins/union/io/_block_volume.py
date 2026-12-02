"""Block-mode writable Volume: :class:`BlockVolume` — one ext4 image, attached as a disk."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Awaitable, Callable, Literal, NoReturn, Optional, Union

from flyte._utils.asyncify import run_sync_in_thread
from pydantic import model_validator

from flyteplugins.union.errors import VolumeMountError
from flyteplugins.union.io._base_volume import StorageBackend, Volume, _coerce_class
from flyteplugins.union.io._internal import _block, _convert
from flyteplugins.union.io._ro_volume import ROVolume
from flyteplugins.union.io._rw_volume import RWVolume

if TYPE_CHECKING:
    from flyte.artifacts import Metadata as ArtifactMetadata

    from flyteplugins.union.io._base_volume import VolumeArtifact


class BlockVolume(RWVolume):
    """A writable Volume whose content is one ext4 filesystem image.

    Use it for single-writer, small-file workloads — build caches (BuildKit),
    package caches, virtualenvs, ``node_modules``, source trees. :meth:`mount`
    attaches the image as a loop device and returns the ext4 mount, so file
    metadata is handled in the kernel instead of a FUSE round trip per
    operation. Measured on dogfood: BuildKit cold build 67 s vs 125 s on a
    plain Volume (59 s on local disk); 5,000 small files 0.44 s vs 6.9 s.

    Everything else is a Volume: :meth:`commit` snapshots it (after trimming
    freed blocks), forks share unchanged blocks, and returning it from a task
    finalizes it. Forks of a block volume are block volumes. A commit is
    crash-consistent by default -- like snapshotting a live disk; ext4 replays
    its journal when a fork mounts it -- and does not stall writers;
    ``commit(freeze=True)`` takes a clean snapshot at the cost of a brief
    write stall.

    :meth:`mount` returns the path it was given (``mount_path``, or the
    per-volume default), and the ext4 filesystem is reachable there. In a
    privileged pod without the broker, ext4 is mounted at that path itself.
    Behind the uvol mount broker the path is a symlink, because the broker can
    only mount inside the pod's channel volume and the pod cannot bind-mount;
    it points at ``/uvol/blk-<hash of the path>`` (``/uvol`` being the
    channel volume's default location). That target depends only on
    the path, so it is the same in every pod that mounts the volume or a fork
    of it at the same ``mount_path``. Absolute paths recorded at build time
    (a virtualenv's shebangs and ``pyvenv.cfg``, compiler caches) then stay
    valid in forks, whether they were recorded through the symlink or through
    the ``/uvol`` path that ``os.getcwd()`` reports after a ``cd`` into the
    mount. A mount without ``mount_path`` uses the path the volume was last
    mounted at (``block_mount_path``, recorded at each mount and carried by
    commits and forks), so forks land where the writer was mounted even
    though each has its own name. Only a volume never mounted before uses the
    name-keyed default.

    Trade-offs versus a plain Volume:

    * **Trusted workloads only.** Attaching makes the node kernel parse the
      image. Behind the uvol mount broker it is allowed only for pods matching
      the cluster's ``blockAllow`` rules; a privileged pod without the broker
      attaches it itself.
    * **One writer, no read-only mounts, not browsable file by file.** Fork it
      to read it elsewhere.
    * **A size limit**, set here and grown online with :meth:`grow`.
    * More object-store traffic on file-heavy work (whole blocks are
      rewritten).

    ::

        cache = BlockVolume.new(size="64G")
        path = await cache.mount(mount_path="/home/flyte/cache")  # ext4 is here
        ...
        await cache.grow("128G")  # online
        return cache  # finalized at task return
    """

    @classmethod
    def new(  # type: ignore[override]  # ty: ignore[invalid-method-override]
        cls,
        name: Optional[str] = None,
        bucket: Optional[str] = None,
        *,
        size: str,
        storage: Optional[StorageBackend] = None,
        region: Optional[str] = None,
        endpoint: Optional[str] = None,
        metadata_store_type: Optional[str] = None,
        artifact: Union[bool, str, "ArtifactMetadata", "VolumeArtifact", None] = None,
        metadata_prefix: Optional[str] = None,
    ) -> "BlockVolume":
        """Declare a new, empty block volume of ``size`` (e.g. ``"64G"``, binary units).

        The image is created sparse on the first :meth:`mount` — only what
        ext4 writes is ever stored or uploaded.
        """
        _block.parse_size(size)  # fail at declaration, not at first mount
        base = Volume.new(
            name,
            bucket,
            storage=storage,
            region=region,
            endpoint=endpoint,
            metadata_store_type=metadata_store_type,
            artifact=artifact,
            metadata_prefix=metadata_prefix,
        )
        return _coerce_class(base.model_copy(update={"block_size": size}), BlockVolume)

    async def commit(  # type: ignore[override]  # ty: ignore[invalid-method-override]
        self,
        *,
        message: Optional[str] = None,
        mount_path: Optional[str] = None,
        meta_dir: Optional[str] = None,
        publish_artifact: bool = False,
        artifact_version: Optional[str] = None,
        freeze: bool = False,
    ) -> "ROBlockVolume":
        """Snapshot the live image as a new immutable version (see :meth:`RWVolume.commit`).

        ``freeze=False`` (default): no writer stall; the snapshot is
        crash-consistent, and ext4 replays its journal when a fork mounts it.
        ``freeze=True``: freeze the filesystem for the snapshot so it is clean
        (no replay needed); writers stall until the snapshot is pinned (with a
        JuiceFS client that announces the pin; older clients hold the freeze
        through the whole checkpoint, drain included), and the commit fails
        rather than publish if the freeze had to be released early.
        """
        self._block_freeze_next_commit = freeze
        try:
            v = await super().commit(
                message=message,
                mount_path=mount_path,
                meta_dir=meta_dir,
                publish_artifact=publish_artifact,
                artifact_version=artifact_version,
            )
        finally:
            self._block_freeze_next_commit = False
        return _coerce_class(v, ROBlockVolume)

    async def finalize(  # type: ignore[override]  # ty: ignore[invalid-method-override]
        self,
        *,
        message: Optional[str] = None,
        timeout: float = 60.0,
        publish_artifact: bool = False,
        artifact_version: Optional[str] = None,
    ) -> "ROBlockVolume":
        """Detach, unmount and publish as an :class:`ROBlockVolume` (see :meth:`RWVolume.finalize`)."""
        v = await super().finalize(
            message=message, timeout=timeout, publish_artifact=publish_artifact, artifact_version=artifact_version
        )
        return _coerce_class(v, ROBlockVolume)

    async def fork(  # type: ignore[override]
        self,
        name: str,
        *,
        as_: Literal["rw", "ro"] = "rw",
        mount_path: Optional[str] = None,
        meta_dir: Optional[str] = None,
        timeout: float = 60.0,
        artifact: object = ...,
    ) -> Union["BlockVolume", "ROBlockVolume"]:
        """Branch this block volume (see :meth:`RWVolume.fork`): a :class:`BlockVolume`,
        or an :class:`ROBlockVolume` snapshot with ``as_="ro"``."""
        v = await super().fork(
            name, as_=as_, mount_path=mount_path, meta_dir=meta_dir, timeout=timeout, artifact=artifact
        )
        return _coerce_class(v, ROBlockVolume if as_ == "ro" else BlockVolume)

    @classmethod
    async def from_volume(
        cls,
        source: Volume,
        name: Optional[str] = None,
        *,
        size: Optional[str] = None,
        workers: int = 8,
        mount_path: Optional[str] = None,
        artifact: Union[bool, str, "ArtifactMetadata", "VolumeArtifact", None] = None,
    ) -> "BlockVolume":
        """A new block volume holding a copy of a regular volume's files.

        There is no in-place conversion: a regular volume stores each file as
        its own JuiceFS file and a block volume stores one ext4 image, and
        neither layout's data can be reused by the other. This mounts both and
        copies the tree (modes, timestamps, symlinks and hard links, as
        ``cp -a``; see ``workers`` for hard links across top-level entries).

        ``size`` defaults to the source's recorded usage with headroom -- by
        bytes and by file count, since ext4 has one inode per 16 KiB of image
        (:func:`~flyteplugins.union.io._internal._convert.block_size_for`).
        A source that is mounted by this task is read from its live mount (do
        not write to it meanwhile); otherwise it is mounted read-only for the
        copy and unmounted after.

        ``artifact`` declares the new volume's artifact identity, as for
        :meth:`new`: returned from a task with ``produces_artifacts=True``, it
        is published as a volume artifact (one a sandbox can mount). The
        source's identity is not carried over: the copy is a different kind
        of volume.

        Returns the new volume mounted: keep working in it, :meth:`commit` it,
        or return it from the task (which publishes it).
        """
        if source.is_block:
            raise ValueError(f"volume {source.name!r} is already a block volume; fork it instead")
        size = size or _convert.block_size_for(source.used_bytes, source.inode_count)
        bv = cls.new(
            name,
            source.bucket,
            size=size,
            storage=source.storage,
            region=source.region,
            endpoint=source.endpoint,
            metadata_store_type=source.metadata_store_type,
            metadata_prefix=source.metadata_prefix,
            artifact=artifact,
        )
        src_path, done = await _readable_tree(source)
        try:
            dst = await bv.mount(mount_path=mount_path)
            await run_sync_in_thread(
                _convert.copy_tree, src_path, str(dst), skip_top=_convert.JUICEFS_SPECIALS, workers=workers
            )
        finally:
            await done()
        return bv

    @property
    def size(self) -> str:
        """The image size this volume was declared or last grown to."""
        return self.block_size or ""

    async def grow(self, size: str) -> None:
        """Grow the image and its filesystem online, while mounted. Never shrinks.

        The new size is recorded on this handle, so later commits and forks
        carry it.
        """
        if self._block_attached is None:
            raise VolumeMountError(f"block volume {self.name!r} must be mounted to grow")
        await run_sync_in_thread(_block.grow, self._block_attached, size)
        self.block_size = size


class ROBlockVolume(ROVolume):
    """An immutable version of a :class:`BlockVolume` -- what its :meth:`~BlockVolume.commit`
    and :meth:`~BlockVolume.finalize` return, and what a downstream task receives.

    A block image mounts read-write only, so this has no usable :meth:`mount`:
    :meth:`fork` it and mount the fork, a :class:`BlockVolume` sharing every
    unchanged block. Declaring a task input as ``ROBlockVolume`` rejects a
    regular volume at the task boundary; an input declared ``ROVolume`` accepts
    either kind and receives an ``ROBlockVolume`` for a block volume.
    """

    @model_validator(mode="after")
    def _require_block(self) -> "ROBlockVolume":
        if self.block_size is None:
            raise ValueError(
                f"volume {self.name!r} is a regular volume, not a block volume; "
                "convert it with BlockVolume.from_volume()"
            )
        return self

    async def mount(self, **_: object) -> NoReturn:  # type: ignore[override]  # ty: ignore[invalid-method-override]
        """Not supported: a block image mounts read-write only. Fork it and mount the fork."""
        raise VolumeMountError(
            f"volume {self.name!r} is a block-mode volume; it mounts read-write only. Fork it and mount the fork."
        )

    async def fork(  # type: ignore[override]  # ty: ignore[invalid-method-override]
        self,
        name: str,
        *,
        meta_dir: Optional[str] = None,
        timeout: float = 60.0,
        artifact: object = ...,
    ) -> BlockVolume:
        """Branch this version into a new writable :class:`BlockVolume` (copy-on-write)."""
        v = await ROVolume.fork(self, name, meta_dir=meta_dir, timeout=timeout, artifact=artifact)
        return _coerce_class(v, BlockVolume)

    @property
    def size(self) -> str:
        """The image size this version was committed with."""
        return self.block_size or ""


async def _readable_tree(source: Volume) -> "tuple[str, Callable[[], Awaitable[None]]]":
    """A path to ``source``'s files, and what to call when done with it.

    Mounted by this task: its live mount (block volumes: the ext4 mount), and
    nothing to undo. Otherwise a temporary mount that is torn down afterwards
    without publishing anything -- read-only for a regular volume; for a block
    volume (images mount read-write only) a fork of it, mounted.
    """

    async def nothing() -> None:
        return None

    if source._active_mount_path is not None:
        if source._block_attached is not None:
            return source._block_attached.path, nothing
        return source._active_mount_path, nothing
    if source.is_block:
        from flyteplugins.union.io._rw_volume import _rw_class_for

        tmp = _coerce_class(await source.fork(f"{source.name}-convert-{uuid.uuid4().hex[:6]}"), _rw_class_for(source))
        path = str(await tmp.mount())
    else:
        tmp = source
        if isinstance(source, ROVolume):
            path = str(await source.mount())
        else:
            path = str(await source.mount(read_only=True))
    handle = tmp

    async def unmount() -> None:
        mp, md = handle._active_mount_path, handle._active_meta_dir
        if mp is not None and md is not None:
            await handle._unmount_and_quiesce_store(mount_path=mp, meta_dir=md, timeout=120.0)

    return path, unmount
