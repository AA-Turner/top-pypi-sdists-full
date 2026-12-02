"""Copying a Volume's files between file mode and block mode.

A regular Volume keeps each file as its own JuiceFS file; a block volume keeps
one ext4 image, and the files exist only inside it. Neither layout's data can
be reused by the other, so converting is a copy: mount both, copy the tree,
and the destination is a new volume whose first version is the copy.
"""

from __future__ import annotations

import math
import os
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import FrozenSet, List, Optional

# Names at the root of a JuiceFS mount that are the client's own, not files
# of the volume. Reading .accesslog blocks forever (it streams the access log).
JUICEFS_SPECIALS: FrozenSet[str] = frozenset({".accesslog", ".stats", ".config", ".control", ".trash"})
# ext4's own directory at the root of an image.
EXT4_SPECIALS: FrozenSet[str] = frozenset({"lost+found"})

_GiB = 1 << 30
_MiB = 1 << 20
# mkfs.ext4's default: one inode per 16 KiB of image.
_BYTES_PER_INODE = 16 * 1024


def block_size_for(used_bytes: Optional[int], inode_count: Optional[int], headroom: float = 1.3) -> str:
    """An image size that holds a volume's data and its files, with headroom.

    Both limits matter: bytes (``used_bytes``) and inodes -- ext4 gets one
    inode per 16 KiB of image, so a volume of many small files runs out of
    inodes long before it runs out of space. Rounded up to whole GiB, at
    least 1G.
    """
    if used_bytes is None:
        raise ValueError(
            "the source volume records no used_bytes (it predates size stats, or was never committed); pass size="
        )
    by_bytes = used_bytes * headroom + 256 * _MiB
    by_inodes = (inode_count or 0) * headroom * _BYTES_PER_INODE
    need = max(_GiB, by_bytes, by_inodes)
    return f"{math.ceil(need / _GiB)}G"


@dataclass
class CopyResult:
    entries: List[str] = field(default_factory=list)
    skipped: List[str] = field(default_factory=list)


def copy_tree(src: str, dst: str, *, skip_top: FrozenSet[str] = frozenset(), workers: int = 8) -> CopyResult:
    """Copy everything under ``src`` into ``dst`` (an existing, empty-ish
    directory), preserving modes, ownership where permitted, timestamps,
    symlinks and -- with GNU cp, which Linux task images have -- hard links
    (``cp -a``). Top-level names in ``skip_top`` are left out.

    Top-level entries are copied in parallel (``workers`` at a time): on a
    FUSE mount every small file is a round trip, and one serial copy spends
    most of its time waiting. Hard links are preserved within each top-level
    entry; two links to one file under *different* top-level entries become
    two files. ``workers=1`` copies the whole tree in one ``cp`` and keeps
    every hard link.
    """
    names = sorted(os.listdir(src))
    result = CopyResult(
        entries=[n for n in names if n not in skip_top],
        skipped=[n for n in names if n in skip_top],
    )
    if workers <= 1:
        # One cp keeps hard links across the whole tree; it cannot skip, so
        # copy into a staging name only when something must be skipped.
        if not result.skipped:
            _cp([os.path.join(src, ".")], dst)
            _copy_root_attrs(src, dst)
            return result
        _cp([os.path.join(src, n) for n in result.entries], dst)
    else:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            for f in [pool.submit(_cp, [os.path.join(src, n)], dst) for n in result.entries]:
                f.result()
    _copy_root_attrs(src, dst)
    return result


def _cp(sources: List[str], dst: str) -> None:
    if not sources:
        return
    cp = shutil.which("cp")
    if cp is None:
        raise RuntimeError("converting a volume needs cp(1) in the task image")
    r = subprocess.run([cp, "-a", "--", *sources, dst + "/"], capture_output=True, text=True, check=False)
    if r.returncode != 0:
        msg = (r.stderr or r.stdout).strip()
        hint = ""
        if "No space left" in msg:
            hint = " (the destination is full: for a block volume pass a larger size=)"
        raise RuntimeError(f"copy into {dst} failed (rc={r.returncode}): {msg[-2000:]}{hint}")


def _copy_root_attrs(src: str, dst: str) -> None:
    st = os.stat(src)
    try:
        os.chmod(dst, st.st_mode & 0o7777)
        os.utime(dst, ns=(st.st_atime_ns, st.st_mtime_ns))
    except OSError:
        pass
