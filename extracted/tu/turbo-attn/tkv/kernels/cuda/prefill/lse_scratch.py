# SPDX-License-Identifier: Apache-2.0
"LSE scratch buffers for prefill kernels."

from __future__ import annotations

import torch

from tkv.kernels.persistent_pool import persistent_pool

# Per-(device, dtype, kind) LSE scratch buffers. ``kind`` is "varlen" or
# "padded" so the two layouts are kept distinct. The buffer grows
# monotonically per (device, dtype, kind): on each call we ensure the
# cached buffer is at least as large in every dimension as the requested
# shape, reallocating only when not. Filled with -inf before reuse.
_LSE_SCRATCH: dict[tuple, torch.Tensor] = {}
# Every buffer a growth replaced, kept for the process's life. A CUDA graph
# captured while one was current baked its address into its kernels and
# writes it on every replay; freed at the growth, a later allocation would
# take those bytes and the replay would write into it (or past it, once the
# segment is unmapped). LSE scratch is (heads, tokens) fp32 and only grows to
# a new per-dimension max, so what is kept is small and bounded by the widest
# call. ``retired_lse_scratch_bytes`` reports it.
_LSE_RETIRED: list[torch.Tensor] = []


def retired_lse_scratch_bytes() -> int:
    """Bytes of LSE scratch kept alive past a growth (for graphs that may still write it)."""
    return sum(t.numel() * t.element_size() for t in _LSE_RETIRED)


def _get_lse_scratch(
    shape: tuple[int, ...],
    dtype: torch.dtype,
    device: torch.device,
    kind: str,
) -> torch.Tensor:
    "Return a -inf-filled LSE scratch tensor, growing the cache as needed."
    key = (str(device), dtype, kind)
    cached = _LSE_SCRATCH.get(key)
    if cached is None or any(c < r for c, r in zip(cached.shape, shape, strict=True)):
        if torch.cuda.is_available() and torch.cuda.is_current_stream_capturing():
            local = torch.empty(shape, dtype=dtype, device=device)
            local.fill_(float("-inf"))
            return local
        if cached is None:
            new_shape = shape
        else:
            # Grow to max(cached, requested) per dim so subsequent calls
            # with smaller shapes also hit the cache.
            new_shape = tuple(max(c, r) for c, r in zip(cached.shape, shape, strict=True))
        # Kept for the process's life, so built in the engine's persistent
        # pool when one is set: grown inside a forward, it would otherwise be
        # a tenant of the engine's per-step arena and keep that whole pool
        # resident. Under a capture this routes nothing (the graph owns it).
        with persistent_pool():
            grown = torch.empty(new_shape, dtype=dtype, device=device)
        if cached is not None:
            _LSE_RETIRED.append(cached)
        cached = _LSE_SCRATCH[key] = grown
    view = cached[tuple(slice(0, s) for s in shape)]
    view.fill_(float("-inf"))
    return view
