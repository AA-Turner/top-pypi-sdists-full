"""Session state behind the explore TUI: the lineage chain plus one
:class:`IndexReader` per opened version.

The TUI is a single long-lived app; navigating the lineage must not tear the
screen down. :class:`ExploreSession` makes that possible by owning, for every
version in the chain:

* the resolved :class:`~flyteplugins.union.remote.VolumeExplore` (so ancestor
  indexes can be downloaded on demand, *while the app is running*), and
* the opened reader + summary, cached so hopping back to an already-visited
  version is instant.

No Click, no Textual — the CLI launcher builds a session, the TUI drives it.
"""

from __future__ import annotations

import asyncio
import shutil
import tempfile
from contextlib import AsyncExitStack
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Optional

from flyteplugins.union.cli._volume_index import IndexReader, VolumeSummary, open_index

if TYPE_CHECKING:
    from flyteplugins.union.remote import VolumeExplore

_MAX_LINEAGE_DEPTH = 100


@dataclass
class VersionHandle:
    """One version in the lineage chain.

    Position 0 is the version explore was launched on; higher indexes are
    progressively older ancestors (1 = parent, 2 = grandparent, …).
    ``reader``/``summary`` are populated by :meth:`ExploreSession.open` and
    cached for the session's lifetime.
    """

    ve: Optional[VolumeExplore]  # None for raw-index sessions and failed loads
    label: str  # "current" | "parent" | "ancestor"
    name: str
    message: Optional[str] = None
    produced_by: Optional[dict] = None
    index_path: Optional[str] = None
    store_type: Optional[str] = None
    inode_count: Optional[int] = None
    used_bytes: Optional[int] = None
    error: Optional[str] = None
    reader: Optional[IndexReader] = None
    summary: Optional[VolumeSummary] = None

    @property
    def opened(self) -> bool:
        return self.reader is not None

    @property
    def openable(self) -> bool:
        """Whether activating this version can show a file tree — it's either
        already open or has a downloadable index and no recorded failure."""
        if self.error:
            return False
        return self.reader is not None or (self.ve is not None and bool(self.index_path))


def _handle_from_ve(ve: VolumeExplore, label: str) -> VersionHandle:
    vol = ve.volume
    return VersionHandle(
        ve=ve,
        label=label,
        name=vol.name,
        message=getattr(vol, "message", None),
        produced_by=ve.provenance().get("produced_by"),
        index_path=getattr(vol.index, "path", None),
        store_type=getattr(vol, "metadata_store_type", None),
        inode_count=getattr(vol, "inode_count", None),
        used_bytes=getattr(vol, "used_bytes", None),
    )


@dataclass
class ExploreSession:
    """The lineage chain plus the readers opened against it.

    Built by the CLI launcher (which pre-opens version 0 under its own context
    manager) and handed to the TUI. Ancestors are discovered in bounded batches
    via :meth:`extend` (each hop is a metadata download — a deep chain must
    never be walked wholesale) and opened on demand via :meth:`open`; both are
    safe to call from Textual workers. :meth:`aclose` releases everything the
    *session* opened; version 0's reader belongs to the launcher and is left
    alone.
    """

    versions: list[VersionHandle] = field(default_factory=list)
    _work_dir: Optional[Path] = None
    _stacks: dict[int, AsyncExitStack] = field(default_factory=dict)
    _open_lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    _seen_locators: set[str] = field(default_factory=set)

    @classmethod
    def for_volume(cls, ve: VolumeExplore, *, reader: IndexReader, summary: VolumeSummary) -> "ExploreSession":
        """Session rooted at ``ve``, whose index the launcher already opened."""
        handle = _handle_from_ve(ve, "current")
        handle.reader = reader
        handle.summary = summary
        return cls(versions=[handle])

    @classmethod
    def for_reader(cls, reader: IndexReader, summary: VolumeSummary, *, name: str) -> "ExploreSession":
        """Single-version session over an already-open raw index (no lineage)."""
        handle = VersionHandle(ve=None, label="current", name=name, reader=reader, summary=summary)
        return cls(versions=[handle])

    def has_more(self) -> bool:
        """Whether the chain continues past the oldest discovered version.

        False once the tip is the root (no parent ref), failed to load, hit
        the cycle guard, or reached the depth backstop — i.e. exactly when the
        TUI should show a terminal "root" marker instead of "More".
        """
        if len(self.versions) > _MAX_LINEAGE_DEPTH:
            return False
        tip = self.versions[-1] if self.versions else None
        if tip is None or tip.ve is None:  # raw-index session or failed-load tail
            return False
        ref = getattr(tip.ve.volume, "parent_produced_by", None)
        return ref is not None and bool(ref.locator) and ref.locator not in self._seen_locators

    async def extend(self, count: int) -> list[VersionHandle]:
        """Discover up to ``count`` more ancestors, appending each to
        ``versions``; returns the new handles.

        Every hop downloads one metadata object, so callers fetch small
        batches on demand (the TUI's ``--More--`` row) rather than walking a
        deep chain wholesale. Mirrors ``_build_lineage``'s guards: bounded
        depth, cycle set, and a terminal "(failed to load)" entry when a
        locator is dead.
        """
        new: list[VersionHandle] = []
        for _ in range(count):
            if not self.has_more():
                break
            tip = self.versions[-1]
            assert tip.ve is not None  # has_more() guarantees it
            ref = tip.ve.volume.parent_produced_by
            self._seen_locators.add(ref.locator)
            label = "parent" if len(self.versions) == 1 else "ancestor"
            parent = await tip.ve.parent()
            if parent is None:
                handle = VersionHandle(
                    ve=None,
                    label=label,
                    name="(failed to load)",
                    error=f"could not read metadata at {ref.locator}",
                )
                self.versions.append(handle)
                new.append(handle)
                break
            handle = _handle_from_ve(parent, label)
            self.versions.append(handle)
            new.append(handle)
        return new

    async def open(self, idx: int) -> VersionHandle:
        """Ensure version ``idx`` has an open reader (download + open + cache).

        Failures are recorded on the handle (``error``) rather than raised, so
        the TUI can mark the row and keep running.
        """
        handle = self.versions[idx]
        async with self._open_lock:
            if handle.reader is not None or handle.error:
                return handle
            if handle.ve is None or not handle.index_path:
                handle.error = "no published index for this version"
                return handle
            try:
                handle.reader, handle.summary = await self._download_and_open(handle, idx)
            except Exception as e:  # surfaced on the lineage row, not raised
                from flyteplugins.union.cli._object_store import describe

                handle.error = describe(e) or f"{type(e).__name__}: {e}"
            return handle

    async def _download_and_open(self, handle: VersionHandle, idx: int) -> tuple[IndexReader, VolumeSummary]:
        # Deferred so importing this module doesn't drag in the JuiceFS stack.
        from flyteplugins.union.io._internal._juicefs._metadata import get_metadata_store

        if self._work_dir is None:
            self._work_dir = Path(tempfile.mkdtemp(prefix="vol-explore-session-"))
        store = get_metadata_store(handle.store_type)
        local_index = self._work_dir / f"v{idx}-{store.published_filename()}"
        assert handle.ve is not None
        await handle.ve.download_index(str(local_index))

        stack = AsyncExitStack()
        try:
            reader = await stack.enter_async_context(open_index(index_path=str(local_index), store_type=store.name))
            summary = await reader.summary()
        except BaseException:
            await stack.aclose()
            raise
        self._stacks[idx] = stack
        return reader, summary

    async def aclose(self) -> None:
        """Release every reader the session opened plus the download dir.

        Version 0's reader was opened by the launcher's own ``open_index``
        context and is not touched here.
        """
        for stack in self._stacks.values():
            try:
                await stack.aclose()
            except Exception:  # best-effort teardown
                pass
        self._stacks.clear()
        if self._work_dir is not None:
            shutil.rmtree(self._work_dir, ignore_errors=True)
            self._work_dir = None
