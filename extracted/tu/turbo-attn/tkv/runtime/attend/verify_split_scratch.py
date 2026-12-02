# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Price verify-sweep scenarios against the bytes the device can still hand out."

from __future__ import annotations

import logging
from collections.abc import Callable, Sequence

import torch

from tkv.runtime.attend.verify_split_table import LOADER_TKV, VerifyShape, parse_ring_key

logger = logging.getLogger("tkv.runtime.attend.verify_split_sweep")

#: ``() -> bytes the device can hand out now``, or ``None`` when it cannot be read.
#: A serving engine passes its own VRAM ledger's probe; the default reads the driver.
ObtainableBytes = Callable[[], "int | None"]

#: ``(batch, contexts, candidates) -> device bytes one timed scenario allocates``.
PriceScenario = Callable[[int, list[int], tuple[int, ...]], int]

#: Granule the caching allocator rounds a large block up to.
_ALLOC_GRANULE = 2 << 20

_MIB = 1 << 20


def device_obtainable_bytes(device) -> ObtainableBytes:
    "Return a reader of driver-free bytes on ``device`` once the default pool returns its idle segments."

    def read() -> int | None:
        dev = torch.device(device)
        if dev.type != "cuda" or not torch.cuda.is_available():
            return None
        torch.cuda.empty_cache()
        free, _total = torch.cuda.mem_get_info(dev)
        return int(free)

    return read


def granules(nbytes: int) -> int:
    return -(-int(nbytes) // _ALLOC_GRANULE) * _ALLOC_GRANULE


def scenario_bytes(
    shape: VerifyShape,
    batch: int,
    contexts: Sequence[int],
    candidates: Sequence[int],
    *,
    page_size: int,
    dtype: torch.dtype,
    calls_per_graph: int,
) -> int:
    "Device bytes the verify sweep's graph timer allocates for one scenario, every captured output included."
    elem = torch.tensor([], dtype=dtype).element_size()
    pages_per_seq = -(-(max(int(c) for c in contexts) + shape.block_m) // int(page_size))
    slots = int(batch) * pages_per_seq * int(page_size)
    q = int(batch) * shape.block_m * shape.num_kv_heads * shape.gqa_ratio * shape.head_dim * elem
    parts = [
        q,
        # One output per captured call per candidate, and the eager warmup's.
        (len(tuple(candidates)) * int(calls_per_graph) + 1) * q,
        int(batch) * pages_per_seq * 4 + (3 * int(batch) + 2) * 4,
    ]
    if shape.loader == LOADER_TKV:
        parts += [slots * codec_bytes_per_token(shape), slots * shape.num_kv_heads * 2]
        parts += ring_bytes(shape, int(batch))
    else:
        parts += [slots * shape.num_kv_heads * shape.head_dim * elem] * 2
    return sum(granules(p) for p in parts if p > 0)


def ring_bytes(shape: VerifyShape, batch: int) -> list[int]:
    w = parse_ring_key(shape.ring)
    if w is None:
        return []
    from tkv.kernels.loaders.ring import CHUNK, MAP, S8Ring, chunks_per_lane

    rows = batch * chunks_per_lane(w) * CHUNK
    staged = batch * w
    return [
        (rows + MAP) * 4 + rows * 8 + 2 * batch * 4,
        S8Ring.lane_of_bytes(batch),
        rows * S8Ring.bytes_per_row(shape.num_kv_heads, shape.head_dim),
        # The stage's position, lane, slot and end vectors.
        4 * staged * 8,
    ]


def codec_bytes_per_token(shape: VerifyShape) -> int:
    from tkv.kernels.cuda_compress_store import fused_cs_layout

    k_pd = (shape.head_dim * shape.k_bw + 7) // 8
    v_pd = (shape.head_dim * shape.v_bw + 7) // 8
    layout = fused_cs_layout(
        num_kv_heads=shape.num_kv_heads, k_packed_dim=k_pd, v_packed_dim=v_pd, page_size=1
    )
    return int(layout["total_bytes"])


class ScratchMeter:
    "Price each timed scenario against the obtainable bytes; record the peak and every skip by name."

    def __init__(self, price: PriceScenario | None, obtainable: ObtainableBytes | None) -> None:
        self.price = price
        self.obtainable = obtainable
        self.priced = 0
        self.peak = 0
        self.peak_what = ""
        self.have_at_peak = 0
        self.skipped: list[str] = []
        self.oom = 0

    def refuse(self, what: str, batch: int, contexts: list[int], ladder: tuple[int, ...]):
        "Return the named refusal of a scenario that does not fit, else ``None``."
        if self.price is None or self.obtainable is None:
            return None
        have = self.obtainable()
        if have is None:
            return None
        need = int(self.price(batch, contexts, ladder))
        self.priced += 1
        if need <= have:
            if need > self.peak:
                self.peak, self.peak_what, self.have_at_peak = need, what, int(have)
            return None
        why = f"{what}: needs {need / _MIB:.0f} MiB, {have / _MIB:.0f} MiB obtainable"
        self.skipped.append(why)
        return why

    def met_oom(self, what: str, exc: BaseException) -> str:
        "Record a scenario that met an OOM anyway; the sweep goes on."
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        self.oom += 1
        why = f"{what}: met an OOM: {str(exc).splitlines()[0][:160] if str(exc) else type(exc).__name__}"
        self.skipped.append(why)
        return why

    def evidence(self) -> dict:
        return {
            "priced": self.priced,
            "peak_bytes": self.peak,
            "peak_what": self.peak_what,
            "obtainable_at_peak_bytes": self.have_at_peak,
            "oom": self.oom,
            "skipped": list(self.skipped),
        }

    def report(self, mark: str) -> None:
        if not self.priced and not self.skipped:
            return
        logger.log(
            logging.WARNING if self.skipped else logging.INFO,
            "%s: sweep scratch: %d scenario(s) priced, peak %.0f MiB (%s) against %.0f MiB "
            "obtainable, %d OOM. %s",
            mark,
            self.priced,
            self.peak / _MIB,
            self.peak_what or "-",
            self.have_at_peak / _MIB,
            self.oom,
            (
                f"{len(self.skipped)} scenario(s) NOT TIMED for memory, each cell keeping "
                "what the timed scenarios pick, else its incumbent or closed form: "
                + "; ".join(self.skipped)
            )
            if self.skipped
            else "Every scenario timed.",
        )


def is_oom(exc: BaseException) -> bool:
    oom = getattr(torch, "OutOfMemoryError", None) or getattr(torch.cuda, "OutOfMemoryError", ())
    return isinstance(exc, oom) or "out of memory" in str(exc).lower()
