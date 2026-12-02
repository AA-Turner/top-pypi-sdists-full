# SPDX-License-Identifier: Apache-2.0
"Slot layouts and per-section byte offsets for the paged cache."

from __future__ import annotations

import torch


class _SlotLayoutMixin:
    """Layout accessors of :class:`tkv.runtime.attention.TKVCore` (needs
    ``_layout_offsets`` and ``_num_kv_heads``)."""

    def _bind_cache_layout(self, kv_cache: torch.Tensor) -> None:
        "Bind this mixin's slot offsets to the cache layout."
        if not isinstance(kv_cache, torch.Tensor) or kv_cache.dim() != 3:
            return
        offsets = getattr(self, "_layout_offsets", None)
        if offsets is None:
            return
        ptr = kv_cache.data_ptr()
        if ptr == getattr(self, "_layout_bound_ptr", None):
            return
        self._layout_bound_ptr = ptr
        from tkv.kernels.cuda_compress_store import page_tail_layout

        k_po, k_no, v_po, v_no, k_pd, v_pd = offsets
        lay = page_tail_layout(kv_cache, self._num_kv_heads, k_pd, v_pd)
        if lay is not None:
            new = (
                lay["k_packed_off"],
                lay["k_norm_off"],
                lay["v_packed_off"],
                lay["v_norm_off"],
                k_pd,
                v_pd,
            )
            if new != self._layout_offsets:
                self._layout_offsets = new
                self.__dict__.pop("_prefill_offsets_cache", None)

    @property
    def layout_offsets(self) -> tuple:
        "Per-section byte offsets for the paged cache."
        return self._layout_offsets

    @property
    def prefill_offsets(self) -> dict:
        "Cached per-section byte offsets for prefill kernels."
        if not hasattr(self, "_prefill_offsets_cache"):
            from tkv.kernels.cuda_compress_store import fused_cs_layout
            from tkv.runtime.cache_views import NORM_BYTES

            (_k_po, _k_no, _v_po, _v_no, k_pd, v_pd) = self._layout_offsets
            H = self._num_kv_heads
            # Delegates to fused_cs_layout, the compress-store write
            # kernel's own offset source, rather than recomputing any of it.
            layout = fused_cs_layout(H, k_pd, v_pd, page_size=1)
            if _k_no != layout["k_norm_off"]:  # page-tail slots (_bind_cache_layout)
                layout = {"k_norm_off": _k_no, "v_packed_off": _v_po, "v_norm_off": _v_no}
            self._prefill_offsets_cache = {
                "v_meta_bytes": NORM_BYTES,
                "k_norm_off": layout["k_norm_off"],
                "v_packed_off": layout["v_packed_off"],
                "v_norm_off": layout["v_norm_off"],
            }
        return self._prefill_offsets_cache
