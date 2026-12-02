"""Immutable, read-only :class:`ROVolume` — the committed/sealed shape."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Optional, Type

from flyteplugins.union.io._base_volume import (
    Volume,
    _coerce_class,
)

if TYPE_CHECKING:
    from flyteplugins.union.io._rw_volume import RWVolume


def _ro_class_for(v: Volume) -> "Type[ROVolume]":
    """The read-only class a version of ``v`` should be: block-mode stays block-mode."""
    if v.block_size is not None:
        from flyteplugins.union.io._block_volume import ROBlockVolume

        return ROBlockVolume
    return ROVolume


class ROVolume(Volume):
    """Immutable, versioned volume — PRD §Core Concepts.

    Always mounts read-only. Obtain one by:

    * calling :meth:`RWVolume.commit` on a writable working copy;
    * reading ``run.outputs.<name>`` after a prior task returned an
      :class:`RWVolume` (auto-committed at task return);
    * passing an already-resolved Volume value through one of the
      ``Volume.empty`` / ``Volume.new`` flows once it's been committed.

    There is no ``commit`` method here — that's intentional. The only
    path from RO back to a writable working copy is :meth:`fork`.
    """

    async def mount(  # type: ignore[override]  # ty: ignore[invalid-method-override]
        self,
        *,
        mount_path: Optional[str] = None,
        meta_dir: Optional[str] = None,
        cache_dir: Optional[str] = None,
        timeout: float = 120.0,
        attr_cache: float = 60.0,
        entry_cache: float = 60.0,
        dir_entry_cache: float = 60.0,
        shared_node_cache: Optional[bool] = None,
        cache_size_mb: Optional[int] = None,
        enable_xattr: bool = False,
        transport: str = "auto",
        credentials: str = "auto",
        log_path: Optional[str] = None,
        on_existing_index: str = "replace",
    ) -> Path:
        """Mount this volume read-only at ``mount_path`` and return the path.

        Unset paths default to this volume's name-keyed locations (see
        :meth:`Volume.mount`). ``read_only`` is intentionally absent from the
        signature — an :class:`ROVolume` is statically un-writable, so the
        writeback / upload-delay knobs that only make sense for write-paths are
        omitted too.

        ``shared_node_cache`` matters *more* here than on the base class:
        :meth:`Volume.mount` only ever shares for read-only mounts, so an
        :class:`ROVolume` is what actually uses a node-shared chunk cache --
        automatically when the pod exposes one. ``cache_size_mb`` caps this
        mount's on-disk cache. ``enable_xattr`` exposes extended attributes
        (needed when the mount is an overlayfs lower layer). See
        :meth:`Volume.mount` for all three. ``passthrough`` is absent: a
        read-only mount never uses the passthrough write path.
        """
        return await Volume.mount(
            self,
            mount_path=mount_path,
            meta_dir=meta_dir,
            cache_dir=cache_dir,
            timeout=timeout,
            writeback=False,
            attr_cache=attr_cache,
            entry_cache=entry_cache,
            dir_entry_cache=dir_entry_cache,
            read_only=True,
            shared_node_cache=shared_node_cache,
            cache_size_mb=cache_size_mb,
            enable_xattr=enable_xattr,
            # Forwarded explicitly. An override is a second wiring path: this
            # signature omitted `transport` at first and the base default made
            # it look fine, so --transport was silently ignored for every
            # read-only mount. test_every_mount_override_accepts_transport
            # exists so the next one cannot do that quietly.
            transport=transport,
            # Same reasoning, and it matters more here: a read-only mount is
            # the one that should get a READ-ONLY scoped session, and dropping
            # the argument would hand it a writable one.
            credentials=credentials,
            log_path=log_path,
            # Forwarded for the same reason as transport and credentials:
            # an override that drops a caller-chosen kwarg silently
            # applies the base default instead. Here that would restore
            # the published index over a working copy's store.
            on_existing_index=on_existing_index,
        )

    async def fork(  # type: ignore[override]  # ty: ignore[invalid-method-override]
        self,
        name: str,
        *,
        meta_dir: Optional[str] = None,
        timeout: float = 60.0,
        artifact: object = ...,
    ) -> "RWVolume":
        """Branch this immutable into a new writable working copy.

        PRD §Lifecycle: ``ROVolume.fork() → RWVolume``. The new
        :class:`RWVolume` shares chunk objects with ``self`` (copy-on-
        write) but is allocator-disjoint so both can write without
        colliding on shared keys.
        """
        from flyteplugins.union.io._rw_volume import _rw_class_for

        v = await Volume.fork(self, name, meta_dir=meta_dir, timeout=timeout, artifact=artifact)
        return _coerce_class(v, _rw_class_for(v))  # a block volume's fork is a BlockVolume
