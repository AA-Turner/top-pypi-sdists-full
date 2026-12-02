# SPDX-License-Identifier: Apache-2.0
"Tuning surfaces for the bypass decode autotuner."

from __future__ import annotations

import logging

import torch

from tkv.runtime._autotune_cache import _DECODE_LOADER_BYPASS, warm_start_incumbents


def _table_covers_batches(table, minimum: int = 2) -> bool:
    "Return whether the table covers enough distinct batches."
    return len({b for b, _ in table}) >= minimum


class _BypassTuningCore:
    "Core-shaped surface used by the bypass autotuner."

    __slots__ = (
        "_num_kv_heads",
        "_head_size",
        "_num_heads",
        "_d_pad",
        "_k_bw",
        "_v_bw",
        "_sliding_window",
        "_decode_loader",
        "_elem_dtype",
        "_device",
    )

    def __init__(
        self,
        *,
        num_kv_heads: int,
        head_size: int,
        num_heads: int,
        sliding_window: int,
        payload_bits: int,
        elem_dtype: torch.dtype,
        device: torch.device,
    ):
        self._num_kv_heads = int(num_kv_heads)
        self._head_size = int(head_size)
        self._num_heads = int(num_heads)
        self._d_pad = int(head_size)
        self._k_bw = int(payload_bits)
        self._v_bw = int(payload_bits)
        self._sliding_window = int(sliding_window or 0)
        #: The arm the sweep must time: the harness builds its q and its
        #: loader from this, so a pick is never measured on the other kernel.
        self._elem_dtype = elem_dtype
        self._decode_loader = (
            _DECODE_LOADER_BYPASS
            if elem_dtype is torch.bfloat16
            else f"{_DECODE_LOADER_BYPASS}-{str(elem_dtype).removeprefix('torch.')}"
        )
        #: Where the sweep's kernels run. :func:`_wrapper_arch` reads this to
        #: key arch-gated ladder exclusions (e.g. the sm120 bypass MMA cell):
        #: without it every arch gate silently passes and the sweep times
        #: builds the arch cannot run (turbo-attn#1940). Deliberately outside
        #: the autotune fingerprint, which names shapes, not the device.
        self._device = torch.device(device)


class _BypassTuningWrapper:
    """Wrapper-shaped surface for the bypass decode sweep."""

    __slots__ = ("_core", "_num_sms", "_splitk_fn", "_pgmeta_fn")

    def __init__(self, core: _BypassTuningCore, device):
        from tkv.kernels.page_metadata import compute_page_metadata_cuda
        from tkv.kernels.turbo_attn_decode import tq_splitk_batch_decode

        self._core = core
        idx = device.index if getattr(device, "index", None) is not None else 0
        self._num_sms = int(torch.cuda.get_device_properties(idx).multi_processor_count)
        self._splitk_fn = tq_splitk_batch_decode
        self._pgmeta_fn = compute_page_metadata_cuda


def _tuning_wrapper_for(attend, kv_cache):
    "Return or create the attention's bypass tuning wrapper."
    if attend._tuning_wrapper is None:
        core = _BypassTuningCore(
            num_kv_heads=attend.num_kv_heads,
            head_size=attend.head_dim,
            num_heads=attend.num_heads,
            sliding_window=attend.sliding_window,
            payload_bits=attend.slot.payload_bits,
            elem_dtype=attend.elem_dtype,
            device=kv_cache.device,
        )
        attend._tuning_wrapper = _BypassTuningWrapper(core, kv_cache.device)
    return attend._tuning_wrapper


def bypass_sweep(wrapper, kv_cache, state):
    "Sweep bypass decode configurations using a scratch cache."
    from tkv.config import tkv_flags
    from tkv.runtime._autotune_sweep import _batch_grid
    from tkv.runtime._autotune_warm import (
        _WARM_SEQ_LEN_BUCKETS,
        _alloc_scratch_kv_cache,
        _legal_cfgs,
        _scratch_n_pages,
        _sweep_cells,
        _trusted_prior,
    )
    from tkv.runtime.autotune import _autotune_fingerprint, _run_autotune

    scratch = None
    try:
        cap = int(tkv_flags().autotune_max_batch or 0)
        batch_grid = _batch_grid(cap if cap > 0 else None)
        max_b = max(batch_grid)
        inherited, _m, prior_gen = warm_start_incumbents(
            _autotune_fingerprint(wrapper, kv_cache),
            _legal_cfgs(wrapper, _WARM_SEQ_LEN_BUCKETS),
        )
        # Same trusted-prior policy as warm_autotune: a same-surface
        # prior covering every cell this sweep would time IS the served
        # table, with no kernel launched. TKV_AUTOTUNE_FORCE_RESWEEP=1
        # forces the real sweep; partial coverage still sweeps in full,
        # seeded by the prior.
        if inherited and not tkv_flags().autotune_force_resweep:
            needed = _sweep_cells(
                int(kv_cache.shape[1]),
                _scratch_n_pages(
                    int(kv_cache.shape[1]),
                    int(kv_cache.shape[2]),
                    max_b,
                    kv_cache.element_size(),
                ),
                tuple(_WARM_SEQ_LEN_BUCKETS),
                batch_grid,
            )
            trusted = _trusted_prior(needed, inherited, _m, prior_gen)
            if trusted is not None:
                table, state["resolution"], state["generation"] = trusted
                state["regime"] = "trusted-prior"
                return table
        scratch = _alloc_scratch_kv_cache(wrapper, kv_cache, max_b)
        state["generation"] = prior_gen + 1 if inherited else 0
        return _run_autotune(
            wrapper,
            scratch,
            _WARM_SEQ_LEN_BUCKETS,
            resolution_out=state["resolution"],
            inherited=inherited,
        )
    except Exception as e:  # pragma: no cover - best effort
        logging.getLogger(__name__).warning("tkv-bypass decode autotune failed: %s", e)
        return None
    finally:
        del scratch
        torch.cuda.empty_cache()
