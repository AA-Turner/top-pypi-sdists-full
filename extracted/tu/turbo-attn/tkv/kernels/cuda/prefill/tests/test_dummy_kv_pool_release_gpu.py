"Tests that cached prefill descriptors survive CUDA memory-pool release."

from __future__ import annotations

import pytest
import torch

pytestmark = pytest.mark.skipif(not torch.cuda.is_available(), reason="needs a CUDA device")


def test_a_descriptor_built_in_a_released_pool_survives_the_release():
    from tkv.kernels.cuda.prefill import turbo_prefill_dispatch as disp

    dev = torch.device("cuda", torch.cuda.current_device())
    dtype = torch.bfloat16
    for key in [k for k in disp._DUMMY_KV_CACHE if k[:2] == (dtype, dev)]:
        del disp._DUMMY_KV_CACHE[key]

    pool = torch.cuda.MemPool()
    with torch.cuda.use_mem_pool(pool):
        donor = torch.empty(1024, dtype=dtype, device=dev)
        first = disp._dummy_kv_like(donor, (4096, 2, 256))
    del donor
    del pool
    torch.cuda.empty_cache()

    # A longer prompt after the release, from a donor in the default pool.
    donor = torch.empty(1024, dtype=dtype, device=dev)
    longer = disp._dummy_kv_like(donor, (16384, 2, 256))
    again = disp._dummy_kv_like(donor, (4096, 2, 256))
    torch.cuda.synchronize()
    assert again is first
    assert tuple(longer.shape) == (16384, 2, 256)
    assert not longer.untyped_storage().resizable()
