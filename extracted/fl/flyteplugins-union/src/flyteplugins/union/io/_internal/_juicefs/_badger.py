from __future__ import annotations

import asyncio
import logging
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Optional

from flyteplugins.union.errors import VolumeCommandError
from flyteplugins.union.io._internal._juicefs._backend import _juicefs_binary
from flyteplugins.union.io._internal._juicefs._metadata import _MetadataStoreHandle
from flyteplugins.union.io._internal._juicefs._store_archive import (
    StoreDirectoryBusy,
    is_store_archive,
    store_dir_lock,
    tar_store_dir,
    untar_store_dir,
)

_logger = logging.getLogger(__name__)

_BAK_FILENAME = "index.bak"
_BADGER_DIRNAME = "badger"

# How long an offline archive waits for a just-unmounted client to release the
# store. Long enough to cover a teardown that has already succeeded, short
# enough that a genuinely live mount fails fast with a useful message.
_LOCK_WAIT_SECONDS = 15.0


class BadgerMetadataStore:
    """JuiceFS metadata in an embedded BadgerDB directory.

    Embedded (no daemon to babysit), with LSM write throughput. The state is
    a *directory*, so the published artifact is a **store archive**: an
    uncompressed tar of that directory (see :mod:`._store_archive`).

    * :meth:`snapshot` — tar the **unmounted** directory in-process. Badger
      directories are single-process, so this is only reachable once no
      client holds the store; the live-mount path uses the in-client
      checkpoint verb instead, which writes the same archive format.
    * :meth:`materialize` — untar into a fresh directory, which the client
      then opens as-is. No engine runs, and nothing is replayed.

    The artifact used to be a Badger *backup stream* — a logical dump, whose
    restore replayed every key through the write path, on the mount's critical
    path. Measured on a store of 1M files: 5.5 s to restore the 268 MB stream
    against 0.68 s to untar the 88 MB archive it becomes; on a real volume's
    677 MB index the replay was 13.7 s. Streams published before the change
    are still restorable — :meth:`materialize` sniffs the artifact and falls
    back to ``juicefs checkpoint-restore``.

    Requires the forked client binary (checkpoint + checkpoint-restore +
    --slice-domain). There is no degraded legacy path for this store: the
    backend refuses rather than falling back, because the fallbacks the
    file-shaped stores use (snapshot a live file, rename into place) do not
    exist for a locked directory.
    """

    name = "badger"

    def published_filename(self) -> str:
        # Deliberately format-agnostic. Readers sniff the artifact rather
        # than trust its name, because a lineage can contain both archives
        # and older backup streams, and renaming would not make an existing
        # object in a bucket any newer.
        return _BAK_FILENAME

    def meta_url(self, meta_dir: str, handle: Optional[_MetadataStoreHandle] = None) -> str:
        return f"badger://{Path(meta_dir) / _BADGER_DIRNAME}"

    async def start(self, meta_dir: str) -> Optional[_MetadataStoreHandle]:
        return None

    async def stop(self, handle: Optional[_MetadataStoreHandle], timeout: float) -> None:
        return None

    async def flush(self, meta_dir: str, handle: Optional[_MetadataStoreHandle] = None) -> None:
        # Badger commits synchronously through the juicefs client; there is
        # no daemon-side state to flush from here. The live-mount commit path
        # uses the in-client checkpoint verb, which flushes internally.
        return None

    async def snapshot(self, meta_dir: str, tmp_prefix: str) -> str:
        """Archive the (unmounted) store directory.

        Only valid when no juicefs client has the directory open — Badger is
        single-process, and tar, unlike the juicefs CLI, would cheerfully
        read a directory mid-compaction and produce a torn archive with no
        error anywhere. Holding the store's own directory lock across the
        archive makes that failure loud instead, and keeps a client from
        opening the store underneath it.

        Callers reach here on the cold paths (cold fork, commit-at-unmount,
        migration); live commits go through the in-client checkpoint verb,
        which writes the same archive format from inside the client.
        """
        badger_dir = str(Path(meta_dir) / _BADGER_DIRNAME)
        tmp = tempfile.NamedTemporaryFile(prefix=tmp_prefix, suffix=".bak", delete=False)
        tmp.close()

        def _archive() -> None:
            # The unmount that precedes this kills the juicefs client, but the
            # flock drops when the kernel closes its files — a moment later.
            with store_dir_lock(badger_dir, timeout=_LOCK_WAIT_SECONDS):
                tar_store_dir(badger_dir, tmp.name)

        started = time.monotonic()
        try:
            # Pure file copying under a lock: hand it to a worker thread so a
            # 300 MB index does not stall the event loop that is also serving
            # other mounts.
            await asyncio.to_thread(_archive)
        except StoreDirectoryBusy as e:
            Path(tmp.name).unlink(missing_ok=True)
            raise VolumeCommandError(
                f"offline badger checkpoint failed: {e}. Live commits use the in-client "
                "checkpoint verb; this path requires the volume to be unmounted."
            ) from e
        except Exception as e:
            Path(tmp.name).unlink(missing_ok=True)
            raise VolumeCommandError(f"offline badger checkpoint failed: {e}") from e
        _logger.info(
            "[BadgerMetadataStore] archived the store directory in %.2fs (%.1f MB)",
            time.monotonic() - started,
            Path(tmp.name).stat().st_size / 1e6,
        )
        return tmp.name

    def materialize(self, snapshot_path: str, meta_dir: str) -> None:
        """Place a downloaded artifact where :meth:`meta_url` will find it.

        A store archive is untarred in-process — the files in it *are* the
        store, so no engine is involved. A legacy backup stream still has to
        be replayed by the client, which is what it cost 13.7 s to do.
        """
        # Neither form merges into an existing store, so replace any stale
        # directory from a previous mount/materialize wholesale.
        badger_dir = Path(meta_dir) / _BADGER_DIRNAME
        if badger_dir.exists():
            shutil.rmtree(badger_dir)
        if is_store_archive(snapshot_path):
            started = time.monotonic()
            size = Path(snapshot_path).stat().st_size
            untar_store_dir(snapshot_path, str(badger_dir))
            Path(snapshot_path).unlink(missing_ok=True)
            _logger.info(
                "[BadgerMetadataStore] unpacked the store archive in %.2fs (%.1f MB)",
                time.monotonic() - started,
                size / 1e6,
            )
            return
        _logger.info(
            "[BadgerMetadataStore] %s is a legacy backup stream, not a store archive; replaying it through the client",
            snapshot_path,
        )
        cmd = [_juicefs_binary(), "checkpoint-restore", snapshot_path, self.meta_url(meta_dir)]
        r = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if r.returncode != 0:
            text = (r.stdout or "") + (r.stderr or "")
            hint = ""
            if "no help topic" in text.lower():
                hint = " The resolved juicefs binary predates checkpoint-restore, which the badger store requires."
            raise VolumeCommandError(f"badger checkpoint-restore failed (rc={r.returncode}): {text[-2000:]}{hint}")
        Path(snapshot_path).unlink(missing_ok=True)

    def cold_fork_reuses_index(self) -> bool:
        # The bump below is a no-op, so materialize+snapshot would only
        # rebuild the parent's artifact from itself. Publish the download.
        return True

    async def disjoint_fork_counters(self, snapshot_path: str, offset: int) -> int:
        # The badger artifact is a backup stream; there is no offline editor
        # for its counters. Badger volumes rely on writer-session slice
        # domains instead (mount() refuses writable badger mounts without a
        # claimed domain), which make chunk keys disjoint by construction —
        # the counter bump is the legacy defense the domains replace. Inode
        # and session counters never cross databases, so they need no bump.
        _logger.info(
            "[BadgerMetadataStore] skipping counter bump (offset=%d): badger volumes "
            "use slice domains for chunk-key disjointness",
            offset,
        )
        return 0
