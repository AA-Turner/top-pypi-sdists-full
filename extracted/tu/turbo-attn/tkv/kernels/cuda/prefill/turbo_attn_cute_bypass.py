# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Raw bf16/fp16 KV bypass prefill kernel."
# INVARIANT: do NOT add `from __future__ import annotations` — it turns
# all type annotations into strings, which breaks CuTeDSL's @cute.struct
# metaclass (it validates field annotations as real type objects, not
# strings).

from tkv.kernels.cuda.prefill.turbo_attn_cute import TurboAttnCute
from tkv.kernels.cuda.prefill.turbo_attn_cute_load_bypass import _BypassAsyncLoadMixin


class TurboAttnCuteBypass(_BypassAsyncLoadMixin, TurboAttnCute):
    "Prefill kernel that bypasses KV codec using raw bf16/fp16 data."

    def _resolve_o_dsplit(self) -> int:
        # Route 1 (O/V head-dim split) is TQ-dequant-path only: the bypass
        # kernel runs the async cp.async single-pass prologue schedule,
        # whose hand-tuned commit/wait ordering is not two-pass safe. Keep
        # the D=512 bypass path single-pass (spill-aware QK still applies).
        return 1

    def __init__(self, *args, sync_v_fill: bool = False, **kwargs):
        super().__init__(*args, **kwargs)
        # The bypass fills are true-async cp.async byte copies.
        self.async_fill = True
        # V-side fill strategy (per-shape, dispatcher-selected): sync
        # gather at D >= 512 where the kernel is spill-bound and the V
        # gather's L1 hits beat cp.async's L1 bypass; cp.async below.
        self.sync_v_fill = bool(sync_v_fill)
