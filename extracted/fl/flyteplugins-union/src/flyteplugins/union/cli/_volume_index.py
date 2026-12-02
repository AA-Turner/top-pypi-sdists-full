"""Read-only adapters over a downloaded Volume metadata index.

This module is the data layer behind ``flyte explore volume``. It materializes
a downloaded index exactly as a mount would (a Badger store archive, or a
delta chain of them), runs ``juicefs dump`` over it, and exposes the result
through a small interface the TUI can walk: volume header stats, directory
children, per-node attributes. Needs the ``juicefs`` client, which wheels
bundle; no daemon runs.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import AsyncIterator, Optional

from flyteplugins.union.io._internal._juicefs import _chain
from flyteplugins.union.io._internal._juicefs._backend import _juicefs_binary
from flyteplugins.union.io._internal._juicefs._metadata import (
    _MetadataStoreHandle,
    get_metadata_store,
)


@dataclass
class IndexEntry:
    """One node in the directory tree.

    Carries enough metadata for the TUI's right pane without forcing a
    chunk-table read on every selection — ``chunks`` and ``xattrs`` stay
    lazy and are fetched on demand.
    """

    inode: int
    name: str
    kind: str  # "dir" | "file" | "symlink" | "other"
    size: int
    mode: int
    uid: int
    gid: int
    mtime_ns: int
    nlink: int
    parent_inode: Optional[int]
    symlink_target: Optional[str] = None


@dataclass
class VolumeSummary:
    """Header-bar stats. Pulled once when the index is opened."""

    total_inodes: int
    used_bytes: int
    root_inode: int
    counters: dict = field(default_factory=dict)


class IndexReader:
    """Uniform read interface over a materialized volume metadata snapshot.

    Async so the Textual TUI can drive reads from workers without blocking
    its event loop.
    """

    async def summary(self) -> VolumeSummary:
        raise NotImplementedError

    async def children(self, inode: int) -> list[IndexEntry]:
        raise NotImplementedError

    async def get(self, inode: int) -> Optional[IndexEntry]:
        raise NotImplementedError

    async def chunk_count(self, inode: int) -> int:
        raise NotImplementedError

    async def close(self) -> None:
        pass


# --- JuiceFS dump -----------------------------------------------------------


_ROOT_INODE = 1


class _DumpNode:
    """One inode parsed out of ``juicefs dump`` JSON.

    JuiceFS' dump format is a nested tree under ``FSTree`` where each
    directory carries an ``entries`` dict; the values are themselves
    inode entries with the same shape. ``attr`` is a JSON string with
    the unix metadata.
    """

    __slots__ = ("children", "gid", "inode", "kind", "mode", "mtime_ns", "nlink", "size", "target", "uid")

    def __init__(self) -> None:
        self.inode: int = 0
        self.kind: str = "other"
        self.size: int = 0
        self.mode: int = 0
        self.uid: int = 0
        self.gid: int = 0
        self.mtime_ns: int = 0
        self.nlink: int = 0
        self.target: Optional[str] = None
        # Lazily populated: dict[name -> _DumpNode]
        self.children: dict[str, "_DumpNode"] = {}


def _parse_attr(attr: object) -> dict:
    """JuiceFS encodes ``attr`` as either a JSON-stringified dict or a
    plain dict, depending on version. Be forgiving.
    """
    if isinstance(attr, dict):
        return attr
    if isinstance(attr, str):
        try:
            return json.loads(attr)
        except json.JSONDecodeError:
            return {}
    return {}


_DUMP_TYPE_NAMES = {
    "regular": "file",
    "file": "file",
    "directory": "dir",
    "dir": "dir",
    "symlink": "symlink",
    "fifo": "fifo",
    "socket": "socket",
    "block": "block",
    "char": "char",
}


def _build_node(name: str, raw: dict) -> _DumpNode:
    node = _DumpNode()
    attrs = _parse_attr(raw.get("attr"))
    node.inode = int(attrs.get("inode", raw.get("inode", 0)) or 0)
    type_str = str(attrs.get("type", "")).lower()
    if not type_str and "entries" in raw:
        type_str = "directory"
    node.kind = _DUMP_TYPE_NAMES.get(type_str, "other")
    node.size = int(attrs.get("length", 0) or 0)
    node.mode = int(attrs.get("mode", 0) or 0)
    node.uid = int(attrs.get("uid", 0) or 0)
    node.gid = int(attrs.get("gid", 0) or 0)
    node.nlink = int(attrs.get("nlink", 0) or 0)
    # mtime can be seconds (int) or "<sec>.<nsec>" (string) depending on dump version.
    mtime_raw = attrs.get("mtime", 0)
    if isinstance(mtime_raw, (int, float)):
        node.mtime_ns = int(float(mtime_raw) * 1e9)
    elif isinstance(mtime_raw, str):
        try:
            node.mtime_ns = int(float(mtime_raw) * 1e9)
        except ValueError:
            node.mtime_ns = 0
    node.target = raw.get("symlink") or attrs.get("symlink")
    entries = raw.get("entries") or {}
    for child_name, child_raw in entries.items():
        if isinstance(child_raw, dict):
            node.children[str(child_name)] = _build_node(str(child_name), child_raw)
    return node


class JuicefsDumpIndexReader(IndexReader):
    """Reader over a ``juicefs dump`` JSON snapshot.

    Loaded fully into memory: realistic volume indexes are kilobytes-to-
    megabytes of JSON even for terabyte-scale data, so the tradeoff
    favors O(1) lookups over streaming.
    """

    def __init__(self, dump_path: str) -> None:
        with open(dump_path, "r", encoding="utf-8") as f:
            doc = json.load(f)
        fstree = doc.get("FSTree") or doc.get("fstree") or {}
        self._root = _build_node("/", fstree) if fstree else _DumpNode()
        if self._root.inode == 0:
            # Older dumps don't carry the root inode in ``attr``; assume 1.
            self._root.inode = _ROOT_INODE
        self._by_inode: dict[int, _DumpNode] = {}
        self._parent_of: dict[int, int] = {}
        self._index(self._root, parent_inode=None)
        self._counters: dict = {
            k: int(v) for k, v in (doc.get("Counters") or {}).items() if isinstance(v, (int, float))
        }

    def _index(self, node: _DumpNode, parent_inode: Optional[int]) -> None:
        if node.inode:
            self._by_inode[node.inode] = node
            if parent_inode is not None:
                self._parent_of[node.inode] = parent_inode
        for child in node.children.values():
            self._index(child, parent_inode=node.inode)

    async def summary(self) -> VolumeSummary:
        total = len(self._by_inode)
        used = sum(n.size for n in self._by_inode.values() if n.kind == "file")
        return VolumeSummary(
            total_inodes=total,
            used_bytes=used,
            root_inode=self._root.inode,
            counters=self._counters,
        )

    async def children(self, inode: int) -> list[IndexEntry]:
        node = self._by_inode.get(inode)
        if node is None:
            return []
        out: list[IndexEntry] = []
        for name, child in sorted(node.children.items()):
            out.append(
                IndexEntry(
                    inode=child.inode,
                    name=name,
                    kind=child.kind,
                    size=child.size,
                    mode=child.mode,
                    uid=child.uid,
                    gid=child.gid,
                    mtime_ns=child.mtime_ns,
                    nlink=child.nlink,
                    parent_inode=inode,
                    symlink_target=child.target,
                )
            )
        return out

    async def get(self, inode: int) -> Optional[IndexEntry]:
        node = self._by_inode.get(inode)
        if node is None:
            return None
        return IndexEntry(
            inode=node.inode,
            name="/" if inode == self._root.inode else "",
            kind=node.kind,
            size=node.size,
            mode=node.mode,
            uid=node.uid,
            gid=node.gid,
            mtime_ns=node.mtime_ns,
            nlink=node.nlink,
            parent_inode=self._parent_of.get(node.inode),
            symlink_target=node.target,
        )

    async def chunk_count(self, inode: int) -> int:
        # Not available in the JSON dump without --skip-trash --keep-secret-key
        # gymnastics. The TUI shows "—".
        return -1


# --- Open helpers (materialize + dispatch) ----------------------------------


class MissingDependencyError(RuntimeError):
    """Raised when an external binary the local explore path needs is absent."""


@asynccontextmanager
async def open_index(
    *,
    index_path: str,
    store_type: str,
) -> AsyncIterator[IndexReader]:
    """Open a downloaded index for read.

    ``index_path`` is the local file/dir produced by downloading a Volume's
    ``index`` field; ``get_metadata_store`` rejects a ``store_type`` it cannot read.

    Yields an :class:`IndexReader`; the context manager cleans up the
    materialized store.
    """
    async with _open_via_juicefs_dump(index_path, store_type) as reader:
        yield reader


@asynccontextmanager
async def _open_via_juicefs_dump(index_path: str, store_type: str) -> AsyncIterator[IndexReader]:
    try:
        juicefs_path = _juicefs_binary()
    except RuntimeError as e:
        raise MissingDependencyError(f"{e} (needed to read {store_type}-backed indexes locally)") from e

    work_dir = Path(tempfile.mkdtemp(prefix="vol-explore-"))
    meta_dir = work_dir / "meta"
    meta_dir.mkdir(parents=True, exist_ok=True)
    dump_path = work_dir / "dump.json"

    store = get_metadata_store(store_type)
    # ``materialize`` consumes its input, so it gets a *copy*: the caller may
    # still want their original index file afterwards.
    staged = work_dir / Path(index_path).name
    shutil.copy2(index_path, staged)
    if _chain.is_chain_manifest(str(staged)):
        # With delta commits a badger index is a small manifest naming a base
        # checkpoint and the deltas over it; restore the chain as a mount does.
        from flyteplugins.union.io._base_volume import _VOLUME_BACKENDS, materialize_chain

        await materialize_chain(
            _chain.read_chain(str(staged)),
            backend=_VOLUME_BACKENDS["juicefs"],
            store=store,
            meta_dir=str(meta_dir),
            volume_name=Path(index_path).name,
        )
    else:
        store.materialize(str(staged), str(meta_dir))

    handle: Optional[_MetadataStoreHandle] = None
    try:
        handle = await store.start(str(meta_dir))
        meta_url = store.meta_url(str(meta_dir), handle)
        _run_dump(juicefs_path, meta_url, str(dump_path))
        reader = JuicefsDumpIndexReader(str(dump_path))
        try:
            yield reader
        finally:
            await reader.close()
    finally:
        if handle is not None:
            await store.stop(handle, 10.0)
        shutil.rmtree(work_dir, ignore_errors=True)


def _run_dump(juicefs_path: str, meta_url: str, dump_path: str) -> None:
    """Call ``juicefs dump`` and surface a useful error on failure.

    JuiceFS dumps the full namespace as JSON; with a few hundred MB of metadata
    this takes a couple of seconds.
    """
    result = subprocess.run(
        [juicefs_path, "dump", meta_url, dump_path],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"`juicefs dump` failed (rc={result.returncode}) for meta_url={meta_url!r}\n"
            f"stdout: {result.stdout}\nstderr: {result.stderr}"
        )
