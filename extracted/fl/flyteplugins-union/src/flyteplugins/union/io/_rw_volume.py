"""Mutable working copy :class:`RWVolume` — mount, write, commit, fork."""

from __future__ import annotations

from typing import Literal, Optional, Type, Union

from flyte._utils.asyncify import run_sync_in_thread

from flyteplugins.union.errors import VolumeNotMounted
from flyteplugins.union.io._base_volume import (
    Volume,
    _coerce_class,
)
from flyteplugins.union.io._ro_volume import ROVolume, _ro_class_for


def _rw_class_for(v: Volume) -> "Type[RWVolume]":
    """The writable class a fork of ``v`` should be: block-mode stays block-mode."""
    if v.block_size is not None:
        from flyteplugins.union.io._block_volume import BlockVolume

        return BlockVolume
    return RWVolume


class RWVolume(Volume):
    """Mutable working copy — PRD §Core Concepts.

    Mounts read-write by default; can opt into a read-only mount via
    ``mount(read_only=True)`` when the caller wants to use the FUSE
    projection without the write path engaged.

    The canonical lifecycle is:

    1. Obtain via :meth:`Volume.new` (empty) or :meth:`ROVolume.fork`
       (branched from an immutable parent).
    2. Mount, write, optionally :meth:`commit` mid-task to capture a
       checkpoint as a sibling :class:`ROVolume`.
    3. Return from a task — the type transformer auto-:meth:`finalize`-s
       the still-mounted volume into the run output as an
       :class:`ROVolume`.
    """

    async def commit(  # type: ignore[override]  # ty: ignore[invalid-method-override]
        self,
        *,
        message: Optional[str] = None,
        mount_path: Optional[str] = None,
        meta_dir: Optional[str] = None,
        publish_artifact: bool = False,
        artifact_version: Optional[str] = None,
    ) -> ROVolume:
        """Drain writeback, then snapshot the current state as a new immutable
        :class:`ROVolume` — keeping this handle live and writable.

        PRD §Lifecycle: subsequent commits produce a linear history. This is
        the trace-style "checkpoint per epoch" pattern (UC2)::

            for epoch in range(10):
                train_one_epoch(...)
                versions.append(await ckpt.commit(message=f"epoch {epoch}"))

        Because the writeback queue is drained before the snapshot, the
        returned :class:`ROVolume` references durable chunks and is safe to
        pass to a downstream task. Callers that want periodic keep-alive
        checkpoints simply call this on their own cadence.

        For the at-task-return commit (drain writeback, *unmount*, then
        publish), see :meth:`finalize` — the type transformer drives that
        path automatically when you return an :class:`RWVolume`.

        ``publish_artifact=True`` additionally registers this checkpoint in
        the artifact registry (best-effort — a registry hiccup warns, never
        fails the seal), under the volume's declared artifact identity
        (``new(artifact=...)``) or, if none was declared, the volume's own
        name. ``artifact_version`` overrides the default version (the seal's
        identity hash). Unpublished checkpoints still exist and are
        locator-addressable — they're just not registry versions, like
        unpushed git commits.
        """
        v = await self._commit_keepalive(
            mount_path=mount_path,
            meta_dir=meta_dir,
            message=message,
            publish_artifact=publish_artifact,
            artifact_version=artifact_version,
        )
        # Mid-task checkpoint: publish what we have so far but keep sampling,
        # since the mount stays live for the rest of the task.
        self._seal_report(mount_path or self._active_mount_path, "commit", stop=False)
        return _coerce_class(v, _ro_class_for(v))

    @classmethod
    async def from_block(
        cls,
        source: Volume,
        name: Optional[str] = None,
        *,
        workers: int = 8,
        mount_path: Optional[str] = None,
    ) -> "RWVolume":
        """A new regular volume holding a copy of a block volume's files --
        the reverse of :meth:`BlockVolume.from_volume`, with the same copy
        semantics. ext4's ``lost+found`` is not copied.

        A block source that is mounted by this task is read from its live ext4
        mount (do not write to it meanwhile); otherwise a temporary fork of it
        is mounted for the copy and torn down after (a block image mounts
        read-write only). Returns the new volume mounted.
        """
        from flyteplugins.union.io._block_volume import _readable_tree
        from flyteplugins.union.io._internal import _convert

        if not source.is_block:
            raise ValueError(f"volume {source.name!r} is not a block volume")
        v = cls.new(
            name,
            source.bucket,
            storage=source.storage,
            region=source.region,
            endpoint=source.endpoint,
            metadata_store_type=source.metadata_store_type,
        )
        src_path, done = await _readable_tree(source)
        try:
            # cp -a sets each file's mtime (futimens) before closing it. JuiceFS
            # clients before 1.4.0-union.12 lost that time on a passthrough
            # mount (the data is replayed into JuiceFS after close);
            # unionai/juicefs#39 keeps it, so the default mount is fine.
            dst = await v.mount(mount_path=mount_path)
            await run_sync_in_thread(
                _convert.copy_tree, src_path, str(dst), skip_top=_convert.EXT4_SPECIALS, workers=workers
            )
        finally:
            await done()
        return v

    async def fork(  # type: ignore[override]
        self,
        name: str,
        *,
        as_: Literal["rw", "ro"] = "rw",
        mount_path: Optional[str] = None,
        meta_dir: Optional[str] = None,
        timeout: float = 60.0,
        artifact: object = ...,
    ) -> Union["RWVolume", ROVolume]:
        """Branch this writable into another volume.

        * ``as_="rw"`` (default) returns a parallel :class:`RWVolume`
          branch — both writers can proceed independently on disjoint
          chunk-key spaces (PRD §Lifecycle).
        * ``as_="ro"`` returns a sibling :class:`ROVolume` snapshot of
          the current state. Distinct from :meth:`commit`: the
          resulting :class:`ROVolume` is a *branch* (sibling in the
          lineage DAG), not part of ``self``'s linear commit chain.

        ``self`` remains mounted and writable in both cases.

        ``artifact`` defaults to inheriting this volume's artifact identity
        (published forks become sibling branches under the same artifact
        name); pass ``artifact=None`` to detach the branch or a
        name/``Metadata`` to rebrand it — see :meth:`Volume.fork`.
        """
        v = await Volume.fork(self, name, mount_path=mount_path, meta_dir=meta_dir, timeout=timeout, artifact=artifact)
        target: Type[ROVolume] | Type[RWVolume] = _ro_class_for(self) if as_ == "ro" else _rw_class_for(self)
        return _coerce_class(v, target)

    async def finalize(
        self,
        *,
        message: Optional[str] = None,
        timeout: float = 60.0,
        publish_artifact: bool = False,
        artifact_version: Optional[str] = None,
    ) -> ROVolume:
        """Drain writeback, unmount, and publish as :class:`ROVolume`.

        The terminal commit: tears the mount down (unlike :meth:`commit`,
        which keeps it live), returns the strictly-typed :class:`ROVolume`,
        and attaches ``message``. The :class:`VolumeTransformer` calls this
        at task return when an :class:`RWVolume` is returned mounted —
        explicit user calls are rare.

        Operates on wherever this handle was mounted, recorded by
        :meth:`mount` — so it takes no ``mount_path`` / ``meta_dir``; those are
        already known. ``timeout`` bounds the unmount/client-exit wait.

        ``publish_artifact=True`` imperatively registers the final seal in the
        artifact registry (best-effort; ``artifact_version`` overrides the
        identity-hash default) — for when the volume is *not* returned as a
        task output. A volume with declared artifact identity that IS returned
        doesn't need it: the returned value is declared on the Outputs
        envelope and registered by the backend, atomically with the action
        record.
        """
        if self._active_mount_path is None or self._active_meta_dir is None:
            raise VolumeNotMounted(
                f"Cannot finalize volume {self.name!r}: it is not mounted. Call mount() first — "
                "finalize() operates on the live mount (the type transformer calls it for you "
                "when you return a mounted RWVolume)."
            )
        mount_path = self._active_mount_path
        v = await self._commit_unmount(
            mount_path=mount_path,
            meta_dir=self._active_meta_dir,
            timeout=timeout,
            message=message,
            publish_artifact=publish_artifact,
            artifact_version=artifact_version,
        )
        # Terminal: publish the performance report and stop sampling — the
        # mount (and its .stats) is gone after this.
        self._seal_report(mount_path, "finalize", stop=True)
        return _coerce_class(v, _ro_class_for(v))
