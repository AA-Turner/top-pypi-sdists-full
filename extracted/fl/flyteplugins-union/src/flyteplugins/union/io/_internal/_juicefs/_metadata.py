from __future__ import annotations

import subprocess
from dataclasses import dataclass
from typing import Optional, Protocol


@dataclass(frozen=True)
class _MetadataStoreHandle:
    """Returned by :meth:`MetadataStore.start` and threaded back to the
    other store methods: the daemon a store runs, and the port it bound to.
    ``None`` for an embedded store (Badger), which runs no daemon.
    """

    proc: subprocess.Popen
    port: int


class MetadataStore(Protocol):
    """A JuiceFS metadata store backend.

    One implementation ships, :class:`_badger.BadgerMetadataStore`: an embedded
    BadgerDB directory, published as ``index.bak``, which holds a *store
    archive*, a tar of the store directory that a mount untars and opens
    directly. (Older artifacts in a lineage may still be Badger backup streams,
    which are replayed through the juicefs CLI.) Requires the forked client
    binary (checkpoint verbs + slice domains).

    Stores are stateless beyond the :class:`_MetadataStoreHandle` they
    return from :meth:`start`. The same store instance can serve many
    Volumes concurrently as long as their handles are kept separate.
    """

    name: str
    """Stable identifier persisted in :attr:`Volume.metadata_store_type`."""

    def published_filename(self) -> str:
        """Filename used when uploading the snapshot to object storage."""
        ...

    def meta_url(self, meta_dir: str, handle: Optional[_MetadataStoreHandle] = None) -> str:
        """JuiceFS meta URL for the on-disk state at ``meta_dir``.

        A daemon-backed store needs ``handle`` so the URL can name the live port.
        """
        ...

    async def start(self, meta_dir: str) -> Optional[_MetadataStoreHandle]:
        """Bring up any daemon needed to serve the store. Returns ``None``
        if no daemon is required.
        """
        ...

    async def stop(self, handle: Optional[_MetadataStoreHandle], timeout: float) -> None:
        """Stop the daemon. No-op if ``handle`` is ``None``."""
        ...

    async def flush(self, meta_dir: str, handle: Optional[_MetadataStoreHandle] = None) -> None:
        """Make the on-disk state consistent so a snapshot is safe to take."""
        ...

    async def snapshot(self, meta_dir: str, tmp_prefix: str) -> str:
        """Produce a single-file snapshot of the live state at ``meta_dir``.

        Returned path is owned by the caller and must be unlinked when no
        longer needed.
        """
        ...

    def materialize(self, snapshot_path: str, meta_dir: str) -> None:
        """Place a downloaded snapshot file inside ``meta_dir`` such that
        :meth:`meta_url` will work against it.
        """
        ...

    def cold_fork_reuses_index(self) -> bool:
        """True when a cold fork can republish the parent's index file as-is.

        A cold fork downloads the parent's published index and would normally
        materialize it, snapshot it again and bump its allocator counters. A
        store whose counter bump is a no-op — badger, whose chunk keys are kept
        disjoint by writer-session slice domains instead — gets a byte-
        equivalent file back from that round trip (measured: 13.7 s to
        materialize plus 14.4 s to snapshot a 677 MB index, for nothing), so
        :meth:`Volume.fork` uploads the download directly.
        """
        ...

    async def disjoint_fork_counters(self, snapshot_path: str, offset: int) -> int:
        """Advance the chunk/inode/session allocators inside the snapshot
        by ``offset``, returning the actually-applied offset (which may be
        clamped to preserve uint64 headroom).
        """
        ...


BADGER = "badger"

# Every metadata store a Volume can use; get_metadata_store resolves each one.
METADATA_STORE_TYPES = (BADGER,)


def get_metadata_store(metadata_store_type: Optional[str]) -> MetadataStore:
    """Resolve a metadata store name to its implementation.

    ``None`` is what a Volume published before the store type was recorded
    carries; those were SQLite volumes, which this version no longer reads.
    """
    if metadata_store_type == BADGER:
        from flyteplugins.union.io._internal._juicefs._badger import BadgerMetadataStore

        return BadgerMetadataStore()
    raise ValueError(unsupported_store_message(metadata_store_type))


def unsupported_store_message(metadata_store_type: Optional[str], volume_name: Optional[str] = None) -> str:
    """Why a Volume with this store type cannot be used, and what to do instead."""
    subject = f"Volume {volume_name!r}" if volume_name else "This Volume"
    used = repr(metadata_store_type) if metadata_store_type else "an unrecorded store (SQLite)"
    return (
        f"{subject} uses the metadata store {used}, which is no longer supported. Only "
        f"{', '.join(repr(t) for t in METADATA_STORE_TYPES)} is. Re-create the volume to use it."
    )
