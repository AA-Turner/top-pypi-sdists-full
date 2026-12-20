# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Plan and report tkv memory held outside the KV pool."

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

# The seam lives in the kernels layer, the lowest that builds such state.
from tkv.kernels.persistent_pool import (
    cast_slab,
    persistent_cast,
    persistent_pool,
    set_persistent_pool,
)


@dataclass(frozen=True)
class TkvMemoryPlan:
    "Memory usage by item, with a total byte count."

    items: Mapping[str, int] = field(default_factory=dict)

    @property
    def nbytes(self) -> int:
        return int(sum(int(v) for v in self.items.values()))

    def describe(self) -> str:
        parts = ", ".join(f"{k} {v / 2**20:.1f} MiB" for k, v in self.items.items() if v)
        return f"{self.nbytes / 2**20:.1f} MiB ({parts or 'nothing'})"


def held_now(device: Any = None, *, rings: Iterable[Any] = ()) -> TkvMemoryPlan:
    """What tkv holds outside the KV pool on ``device`` right now, by item
    (``rings``: the recent rings allocated, one per KV slot space)."""
    from tkv.kernels.cuda.prefill.predec_scratch import predec_scratch_capacity
    from tkv.kernels.cuda.prefill.split_scratch import split_scratch_held_bytes
    from tkv.runtime._store_decompress import fd_rot_buf_bytes

    if device is None:
        import torch

        device = torch.device("cuda", torch.cuda.current_device())
    return TkvMemoryPlan(
        items={
            "recent_ring": sum(int(getattr(r, "nbytes", 0) or 0) for r in rings),
            "int8_prefill_predec": int(predec_scratch_capacity(device)),
            "split_kv_partials": int(split_scratch_held_bytes(device)),
            "fresh_diagonal_stash": fd_rot_buf_bytes(),
            "vq2_grid_luts": vq2_lut_bytes(),
        }
    )


def host_master(t):
    "Move a derived matrix to pinned host memory."
    import torch

    if t is None or not getattr(t, "is_cuda", False):
        return t
    host = torch.empty(t.shape, dtype=t.dtype, device="cpu", pin_memory=True)
    host.copy_(t)
    return host


def device_cast_into(master, out):
    "Copy ``master`` into the pre-allocated ``out`` tensor with no device transient."
    import torch

    if (
        master.device.type == "cpu"
        and out.device.type != "cpu"
        and master.dtype != out.dtype
        and not (torch.cuda.is_available() and torch.cuda.is_current_stream_capturing())
    ):
        # Cast on CPU before the H2D copy so no fp32 transient lands on the device.
        out.copy_(master.to(out.dtype))
    else:
        out.copy_(master)
    return out


def device_cast(master, device, dtype):
    "Return the master on the device at the requested dtype."
    import torch

    out = torch.empty(master.shape, dtype=dtype, device=device)
    return device_cast_into(master, out)


def vq2_lut_bytes() -> int:
    """Device bytes held by the shared vq2 grid LUTs (one per distinct codebook)."""
    try:
        from tkv.kernels.cuda_compress_store import _vq2_shared
    except Exception:
        return 0
    return int(sum(int(t.numel()) * t.element_size() for t, _ in _vq2_shared.values()))


__all__ = [
    "TkvMemoryPlan",
    "cast_slab",
    "device_cast",
    "device_cast_into",
    "held_now",
    "host_master",
    "persistent_cast",
    "persistent_pool",
    "set_persistent_pool",
    "vq2_lut_bytes",
]
