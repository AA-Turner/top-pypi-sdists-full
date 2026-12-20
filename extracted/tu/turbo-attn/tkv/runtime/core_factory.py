# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Factory for constructing per-layer TKVCore instances."

from __future__ import annotations

from typing import Any

import torch

from tkv.config import (
    refuse_unknown_tkv_envs,
    resolve_engine,
    should_use_triton_engine,
    tkv_flags,
)
from tkv.runtime.attention import TKVCore


def build_tkv_core(
    *,
    impl_or_adapter: Any,
    ops: Any,
    head_size: int,
    num_kv_heads: int,
    num_heads: int,
    k_bits: int,
    v_bits: int,
    layout_offsets: tuple,
    scale: float,
    d_pad: int,
    device: torch.device | str,
    sliding_window: int | None = None,
    kv_sharing_owner: Any | None = None,
    mtp_enabled: bool = False,
    mtp_block_m: int = 1,
    rel_bias_form: int = 0,
    verify_width: Any = None,
) -> TKVCore:
    """Builds a per-layer TKVCore with configured attend kernels.

    ``rel_bias_form`` is the relative-bias form the layer's verify and decode launches carry
    (:func:`tkv.rel_bias.rel_bias_form`); ``verify_width``, an object whose ``mtp_block_m`` is the
    step's verify width, when the engine publishes it per step."""
    # ONE rule for TKV_* env: a name that is not a flag in the registry
    # (tkv/config.py) is refused, by name. Self-maintaining -- deleting a
    # flag refuses it from then on -- and it catches the misspelling an
    # enumerated list of removed names never could.
    refuse_unknown_tkv_envs()

    # ── Engine selection (env, resolved once per layer) ──────────────
    engine = resolve_engine()
    bypass_enabled = tkv_flags().first_chunk_raw

    if should_use_triton_engine(device):
        from tkv.runtime.attend.triton_attend import TritonDecodeAttend, TritonPrefillAttend

        decode_attend = TritonDecodeAttend(impl_or_adapter)
        prefill_attend = TritonPrefillAttend(impl_or_adapter)
        return TKVCore(
            ops=ops,
            head_size=head_size,
            num_kv_heads=num_kv_heads,
            num_heads=num_heads,
            k_bits=k_bits,
            v_bits=v_bits,
            layout_offsets=layout_offsets,
            decode_attend=decode_attend,
            prefill_attend=prefill_attend,
            mtp_attend=None,
            device=device,
            scale=scale,
            d_pad=d_pad,
            sliding_window=sliding_window,
            bypass_enabled=bypass_enabled,
            kv_sharing_owner=kv_sharing_owner,
            mtp_enabled=mtp_enabled,
            mtp_block_m=mtp_block_m,
            engine_name="triton",
            engine=engine or "triton",
            rel_bias_form=rel_bias_form,
            verify_width=verify_width,
        )

    from tkv.runtime.attend.decode_attend import DecodeAttend

    # ── Attend kernels ───────────────────────────────────────────────
    # Decode kernel: the inline-dequant split-K codec kernel
    # (``DecodeAttend`` → ``TkvDecodeLoader``), which dequantises in
    # registers and never materialises a bf16 cache.
    decode_attend = DecodeAttend(impl_or_adapter)

    # Prefill kernel: always the Turbo split-D prefill kernel. Strict dispatch —
    # a decline raises (see TKVCore.attend_step) rather than falling
    # back to anything.
    from tkv.runtime.attend.turbo_prefill_attend import TurboPrefillAttend

    prefill_attend = TurboPrefillAttend(impl_or_adapter)

    # Bypass: layer-level toggle, gated per-step by Core.should_bypass.
    # Always routes through the prefill engine's
    # ``bypass_first_chunk=True`` inline path (``turbo_attn_cute_bypass`` kernel) —
    # there is no other implementation left to select.

    # MTP fused: built up-front when enabled so the decode wrapper can
    # dispatch via ``core._mtp_attend(...)`` instead of reaching back
    # into the impl.
    mtp_attend = None
    if mtp_enabled:
        from tkv.runtime.attend.mtp import MTPFusedAttend

        mtp_attend = MTPFusedAttend(impl_or_adapter)

    return TKVCore(
        ops=ops,
        head_size=head_size,
        num_kv_heads=num_kv_heads,
        num_heads=num_heads,
        k_bits=k_bits,
        v_bits=v_bits,
        layout_offsets=layout_offsets,
        decode_attend=decode_attend,
        prefill_attend=prefill_attend,
        mtp_attend=mtp_attend,
        device=device,
        scale=scale,
        d_pad=d_pad,
        sliding_window=sliding_window,
        bypass_enabled=bypass_enabled,
        kv_sharing_owner=kv_sharing_owner,
        mtp_enabled=mtp_enabled,
        mtp_block_m=mtp_block_m,
        engine_name="turbo",
        engine=engine,
        rel_bias_form=rel_bias_form,
        verify_width=verify_width,
    )
