# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Set the ring decode build's occupancy from the ring-free build."

from __future__ import annotations

import logging
import os
import re
import shutil
import struct
import subprocess
from functools import cache

from tkv.config import tkv_flags

logger = logging.getLogger("tkv.kernels.ring_occupancy")

#: The register file of one SM on every arch the decode kernel builds for
#: (sm_80 .. sm_120): 64K 32-bit registers.
REGS_PER_SM = 65536
#: ptxas allocates registers per thread in units of this many.
REG_ALLOC_UNIT = 8
#: The register file is split evenly over the SM's warp schedulers, and a
#: warp's registers come from its scheduler's share: residency is whole warps
#: per partition, not threads over the whole file. A CTA of 8 warps fills the
#: partitions evenly so the two agree; a CTA of 1 or 2 warps (several query
#: heads per warp) does not, and ptxas sizes a minimum-blocks hint this way.
SM_PARTITIONS = 4
#: The most resident threads and CTAs any of those archs allows per SM
#: (sm_80 / sm_90). A small CTA (several query heads per warp) can fit more
#: CTAs in the register file than an SM holds; no arch reaches that count, so
#: a hint above it would only tighten the ring build's register budget below
#: what the ring-free build's real occupancy asks of it.
MAX_THREADS_PER_SM = 2048
MAX_BLOCKS_PER_SM = 32

_REG_RE = re.compile(r"REG:(\d+)")


def _cuobjdump_candidates() -> list[str]:
    """Where a ``cuobjdump`` may live, best first.

    The toolkit device modules build with comes first: it is the one that
    wrote the fatbin being read, and a bake container never puts a toolkit's
    ``bin`` on PATH (nor sets CUDA_HOME before a build asks for it). A
    ``cuobjdump`` found only on PATH left every ring build unhinted there,
    and a ring build is never compiled unhinted.
    """
    homes = [
        tkv_flags().device_cuda_home or "",
        os.environ.get("CUDA_HOME", ""),
        os.environ.get("CUDA_PATH", ""),
        "/usr/local/cuda",
    ]
    found = [os.path.join(h, "bin", "cuobjdump") for h in homes if h]
    on_path = shutil.which("cuobjdump")
    return found + ([on_path] if on_path else [])


def _cuobjdump() -> str | None:
    for cand in _cuobjdump_candidates():
        if os.path.exists(cand):
            return cand
    return None


#: A fatbin container's magic; its entries are cubins (kind 2) and PTX.
_FATBIN_MAGIC = 0xBA55ED50
_FATBIN_CUBIN = 2


def _elf_sections(data: bytes) -> list[tuple[str, int, int, int]]:
    """``(name, offset, size, sh_info)`` of each section of a 64-bit ELF."""
    if data[:5] != b"\x7fELF\x02":
        return []
    (e_shoff,) = struct.unpack_from("<Q", data, 0x28)
    e_shentsize, e_shnum, e_shstrndx = struct.unpack_from("<HHH", data, 0x3A)

    def hdr(i):
        return struct.unpack_from("<IIQQQQII", data, e_shoff + i * e_shentsize)

    names = hdr(e_shstrndx)[4]
    out = []
    for i in range(e_shnum):
        nm, _t, _f, _a, off, size, _l, info = hdr(i)
        end = data.index(b"\0", names + nm)
        out.append((data[names + nm : end].decode(errors="replace"), off, size, info))
    return out


def _fatbin_cubins(fatbin: bytes):
    """Each uncompressed ELF cubin in a fatbin, in container order; ``None``
    for a cubin entry stored compressed."""
    pos = 0
    while pos + 16 <= len(fatbin):
        magic, _ver, hsize, fsize = struct.unpack_from("<IHHQ", fatbin, pos)
        if magic != _FATBIN_MAGIC:
            return
        p, end = pos + hsize, pos + hsize + fsize
        while p + 16 <= end:
            kind, _v, ehs, size = struct.unpack_from("<HHIQ", fatbin, p)
            if kind == _FATBIN_CUBIN:
                body = fatbin[p + ehs : p + ehs + size]
                yield body if body[:4] == b"\x7fELF" else None
            p += ehs + size
        pos = end


def _machine_code_registers(path: str, symbol: str) -> int | None:
    "Read a matching kernel's register count from a module's machine code."
    try:
        with open(path, "rb") as fh:
            data = fh.read()
    except OSError:
        return None
    if data[:4] == struct.pack("<I", _FATBIN_MAGIC):
        fatbin = data
    else:
        sec = {n: (o, s) for n, o, s, _i in _elf_sections(data)}
        if ".nv_fatbin" not in sec:
            return None
        o, s = sec[".nv_fatbin"]
        fatbin = data[o : o + s]
    for cubin in _fatbin_cubins(fatbin):
        if cubin is None:
            return None
        for name, _o, _s, info in _elf_sections(cubin):
            if name.startswith(".text.") and symbol in name:
                return info >> 24
    return None


@cache
def kernel_registers(so_path: str, symbol: str) -> int | None:
    "Return a kernel's registers per thread, or None if unavailable."
    if not so_path or not os.path.exists(so_path):
        return None
    got = _machine_code_registers(so_path, symbol)
    if got is not None:
        return got
    tool = _cuobjdump()
    if tool is None:
        return None
    try:
        out = subprocess.run(
            [tool, "--dump-resource-usage", so_path],
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    lines = out.splitlines()
    for i, line in enumerate(lines):
        if "Function" in line and symbol in line:
            for nxt in lines[i + 1 : i + 3]:
                m = _REG_RE.search(nxt)
                if m:
                    return int(m.group(1))
    return None


def unreadable_reason(so_path: str, symbol: str) -> str:
    """Why ``kernel_registers`` found nothing, for a log line a person can act on."""
    if not so_path or not os.path.exists(so_path):
        return f"the ring-free build has no binary here ({so_path or 'no path: a stand-in'})"
    if _cuobjdump() is None:
        return (
            f"{so_path}: its cubin is compressed or unparsed and no cuobjdump exists in "
            f"{_cuobjdump_candidates()}"
        )
    return f"{so_path}: cuobjdump listed no kernel named {symbol!r} with a REG: count"


def blocks_per_sm(registers: int, threads_per_block: int) -> int:
    """CTAs of ``threads_per_block`` the register file holds at ``registers``,
    capped at the residency no arch exceeds."""
    per_thread = -(-int(registers) // REG_ALLOC_UNIT) * REG_ALLOC_UNIT
    threads = max(1, int(threads_per_block))
    warps_per_block = -(-threads // 32)
    per_partition = (REGS_PER_SM // SM_PARTITIONS) // max(1, per_thread * 32)
    by_regs = per_partition * SM_PARTITIONS // warps_per_block
    return min(by_regs, MAX_THREADS_PER_SM // threads, MAX_BLOCKS_PER_SM)


def hint_source() -> str:
    "Return the source identifier for the ring build's occupancy hint."
    return "rf"


def ring_min_blocks(ring_free_module, threads_per_block: int) -> int:
    """The minimum-blocks hint that keeps a ring build at ``ring_free_module``'s
    occupancy, or 0 (no hint) when its register count cannot be read."""
    symbol = "tq_decode_unified_splitk_kernel"
    path = getattr(ring_free_module, "__file__", "") or ""
    regs = kernel_registers(path, symbol)
    if regs is None:
        logger.warning(
            "s8 ring decode build: could not read the ring-free build's register "
            "count (%s); the ring build is not compiled without its hint.",
            unreadable_reason(path, symbol),
        )
        return 0
    return blocks_per_sm(regs, threads_per_block)


__all__ = [
    "blocks_per_sm",
    "hint_source",
    "kernel_registers",
    "ring_min_blocks",
    "unreadable_reason",
]
