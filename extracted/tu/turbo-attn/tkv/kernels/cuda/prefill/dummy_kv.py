# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Descriptors for the unused mK/mV layouts required by prefill kernels."

from __future__ import annotations

import torch

#: Layout descriptors for the ignored mK/mV, keyed by what decides them.
#: They carry no payload and own no memory (see :func:`dummy_kv_like`), so
#: one per key serves every call that shares the key, across any pool the
#: caller creates or releases in between.
_DUMMY_KV_CACHE: dict[tuple, torch.Tensor] = {}


def dummy_kv_like(donor: torch.Tensor, shape: tuple[int, ...]) -> torch.Tensor:
    "Return a memoized contiguous layout descriptor with the given shape and donor dtype and device."
    key = (donor.dtype, donor.device, shape)
    cached = _DUMMY_KV_CACHE.get(key)
    if cached is not None:
        return cached
    strides = []
    stride = 1
    for dim in reversed(shape):
        strides.append(stride)
        stride *= dim
    storage = torch._C._construct_storage_from_data_pointer(
        donor.data_ptr(), donor.device, stride * donor.element_size()
    )
    dummy = torch.empty(0, dtype=donor.dtype, device=donor.device)
    dummy.set_(storage, 0, shape, tuple(reversed(strides)))
    _DUMMY_KV_CACHE[key] = dummy
    return dummy
