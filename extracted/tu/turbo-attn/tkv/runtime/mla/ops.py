# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Engine-agnostic MLA cache compression, decompression, and attention operations."

from __future__ import annotations

import torch

from tkv.codec import TkvCodec
from tkv.kernels.mla_geometry import supports_k4_latent


def detect_mla_geometry(
    kv_lora_rank: int | None,
    qk_rope_head_dim: int | None,
) -> bool:
    "Return whether both dimensions define valid MLA geometry."
    if kv_lora_rank is None or not isinstance(kv_lora_rank, int) or kv_lora_rank <= 0:
        return False
    if qk_rope_head_dim is None or not isinstance(qk_rope_head_dim, int) or qk_rope_head_dim <= 0:
        return False
    return True


def compress_into_slot(
    *,
    codec: TkvCodec,
    kv_c_normed: torch.Tensor,
    k_pe: torch.Tensor,
    kv_cache: torch.Tensor,
    slot_mapping: torch.Tensor,
    pad_slot: int | None = None,
) -> None:
    "Compress shared-KV tensors and write them into paged-cache slots."
    if kv_cache.numel() == 0:
        return  # profile-run path
    # Normalise k_pe shape to [N, rope_head_dim] (parent squeezes head dim).
    if k_pe.dim() == 3:
        k_pe = k_pe.squeeze(1)

    # ── num_actual_tokens alignment ───────────────────────────────────
    # vLLM V1 CUDAGraph-pads kv_c_normed / k_pe to the captured decode
    # batch (e.g. max_num_seqs), but slot_mapping only carries the real
    # scheduled tokens. Upstream `concat_and_cache_mla` (csrc/cache_
    # kernels.cu) explicitly documents this: ``key.size(0) can be
    # larger than slot_mapping.size(0); slot_mapping.size(0) represents
    # the actual number of tokens before padding`` — and takes
    # slot_mapping.size(0) as authoritative. Slice to that here so the
    # indexed write below sees matching leading dims.
    num_tokens = slot_mapping.shape[0]
    assert k_pe.shape[0] == kv_c_normed.shape[0], (
        f"compress_into_slot: kv_c / k_pe leading dims must match: "
        f"kv_c={tuple(kv_c_normed.shape)}, k_pe={tuple(k_pe.shape)}"
    )
    if kv_c_normed.shape[0] != num_tokens:
        # Defensive: only the num_tokens leading rows correspond to
        # real scheduled tokens (the rest is CG padding). Upstream
        # uses slot_mapping.size(0) as authoritative; mirror that.
        assert kv_c_normed.shape[0] >= num_tokens, (
            f"compress_into_slot: kv_c leading dim {kv_c_normed.shape[0]} "
            f"is smaller than slot_mapping.size(0)={num_tokens}; "
            f"expected kv_c to be CG-padded LONGER than slot_mapping"
        )
        kv_c_normed = kv_c_normed[:num_tokens]
        k_pe = k_pe[:num_tokens]

    rope = codec.rope_head_dim
    lora = codec._nope_dim
    assert kv_c_normed.shape[-1] == lora, (
        f"kv_c_normed last dim {kv_c_normed.shape[-1]} != lora {lora}"
    )
    assert k_pe.shape[-1] == rope, f"k_pe last dim {k_pe.shape[-1]} != rope {rope}"

    if pad_slot is None:
        # Filter: correct anywhere, but reads a CUDA bool on the host and
        # yields a data-dependent shape — not capturable.
        valid = slot_mapping >= 0
        if not valid.all():
            kv_c_normed = kv_c_normed[valid]
            k_pe = k_pe[valid]
            slot_mapping = slot_mapping[valid]
    if slot_mapping.numel() == 0:
        return
    layout = codec.shared_kv_slot_layout()
    from tkv.config import should_use_triton_engine

    if (
        not should_use_triton_engine(kv_cache.device)
        and pad_slot is not None
        and supports_k4_latent(codec._k_bw, lora, rope)
        and codec.norm_bytes == 2
        and kv_cache.is_cuda
        and kv_cache.is_contiguous()
        and kv_cache.dtype == torch.uint8
        and kv_cache.ndim == 3
        and kv_cache.shape[-1] == layout.slot_bytes
        and kv_cache.storage_offset() % 2 == 0
        and kv_c_normed.ndim == 2
        and k_pe.ndim == 2
        and slot_mapping.ndim == 1
        and slot_mapping.dtype in (torch.int32, torch.int64)
        and kv_cache.device
        == slot_mapping.device
        == kv_c_normed.device
        == k_pe.device
        == codec.k_centroids.device
    ):
        from tkv.kernels.mla_slot_store import store_packed_mla_slots

        # The slot stores a BF16 norm. Round directly in the compressor's store
        # so no standalone FP32-to-BF16 conversion is needed between kernels.
        norms = torch.empty(num_tokens, dtype=torch.bfloat16, device=kv_cache.device)
        packed, norms = codec._compress_shared_latent(kv_c_normed, out_norms=norms)
        store_packed_mla_slots(packed, norms, k_pe, slot_mapping, kv_cache, pad_slot)
        return

    # Redirect: static shapes, device-side, capture-legal. Negative indices
    # must not survive — advanced indexing WRAPS them onto the last row.
    if pad_slot is not None:
        slot_mapping = torch.where(
            slot_mapping >= 0,
            slot_mapping,
            torch.full_like(slot_mapping, pad_slot),
        )

    # NOTE: codec lives on GPU — TkvCodec.for_shared_kv calls
    # .to(device) with the ref tensor's device. compress_shared_kv runs
    # device-native; no CPU H2D hop.
    dev_codec = codec.k_centroids.device
    dev_cache = kv_cache.device
    kv_c_codec = kv_c_normed.to(dev_codec, copy=False)
    k_pe_codec = k_pe.to(dev_codec, copy=False)

    packed, norms, rope_bf16 = codec.compress_shared_kv(kv_c_codec, k_pe_codec)
    # packed: [N, k_pd] uint8; norms: [N] bf16; rope_bf16: [N, rope] bf16.

    # Move to cache device.
    packed = packed.to(dev_cache, non_blocking=True)
    norms = norms.to(dev_cache, non_blocking=True)
    rope_bf16 = rope_bf16.to(dev_cache, non_blocking=True)

    # Flatten cache: [num_blocks, block_size, slot_bytes] -> [B*S, slot_bytes].
    n_blocks, block_size, slot_bytes = kv_cache.shape
    flat = kv_cache.view(n_blocks * block_size, slot_bytes)

    k_pd, norm_end, rope_end = layout.k_packed_dim, layout.norm_end, layout.rope_end
    assert slot_bytes == rope_end, (
        f"slot_bytes {slot_bytes} != expected {rope_end}; cache layout drift"
    )

    # Write packed bytes.
    flat[slot_mapping, :k_pd] = packed
    # Write bf16 norms (view 2 bytes of slot as bf16).
    norm_view = flat[:, k_pd:norm_end].view(dtype=torch.bfloat16)
    norm_view[slot_mapping, 0] = norms.to(torch.bfloat16)
    # Write bf16 rope tail.
    rope_view = flat[:, norm_end:rope_end].view(dtype=torch.bfloat16)
    rope_view[slot_mapping] = rope_bf16.view(-1, codec.rope_head_dim)


def decompress_into_bf16(
    *,
    codec: TkvCodec,
    kv_cache: torch.Tensor,
    active_block_ids: torch.Tensor | None = None,
) -> torch.Tensor:
    "Decompress the packed cache into a bf16 MLA-shaped tensor."
    head_size = codec._nope_dim + codec.rope_head_dim
    if kv_cache.numel() == 0:
        return torch.empty((0, 0, head_size), dtype=torch.bfloat16, device=kv_cache.device)
    n_blocks, block_size, slot_bytes = kv_cache.shape

    layout = codec.shared_kv_slot_layout()
    k_pd, norm_end, rope_end = layout.k_packed_dim, layout.norm_end, layout.rope_end

    dev_codec = codec.k_centroids.device

    # Output buffer. Zero-initialised so untouched blocks are safe
    # (attention masks them via seq_lens anyway).
    out = torch.zeros(
        (n_blocks, block_size, head_size),
        dtype=torch.bfloat16,
        device=kv_cache.device,
    )

    if active_block_ids is None:
        active = torch.arange(n_blocks, device=kv_cache.device, dtype=torch.int64)
    else:
        # Exact dedup: one host read (the size of the unique set). Measured
        # against a static gather of every table entry on skewed decode
        # batches, it decompresses each page once and is faster by more
        # than the read costs; this path serves only the opt-in
        # TKV_MLA_PREFILL_IMPL=decompress prefill.
        active = active_block_ids.to(torch.int64).to(kv_cache.device).flatten().unique()
        active = active[active >= 0]  # filter padding
        if active.numel() == 0:
            return out

    # Gather only the active blocks. kv_cache[active] has shape
    # [n_active, block_size, slot_bytes]. Flatten to [n_active*block_size,
    # slot_bytes] for per-slot decompress.
    sub = kv_cache[active]  # [A, BS, slot_bytes] uint8
    A, BS = sub.shape[0], sub.shape[1]
    sub_flat = sub.reshape(A * BS, slot_bytes)

    packed = sub_flat[:, :k_pd]
    norms_view = sub_flat[:, k_pd:norm_end].view(dtype=torch.bfloat16)
    norms = norms_view[:, 0]
    rope_view = sub_flat[:, norm_end:rope_end].view(dtype=torch.bfloat16)

    packed_c = packed.to(dev_codec, non_blocking=True)
    norms_c = norms.to(dev_codec, non_blocking=True)
    rope_c = rope_view.to(dev_codec, non_blocking=True)

    sub_bf16 = codec.decompress_shared_kv(packed_c, norms_c, rope_c)
    sub_bf16 = sub_bf16.to(kv_cache.device, non_blocking=True)
    sub_bf16 = sub_bf16.view(A, BS, head_size)

    out[active] = sub_bf16
    return out


def fused_decode(
    *,
    codec: TkvCodec,
    ql_nope: torch.Tensor,
    q_pe: torch.Tensor,
    kv_cache: torch.Tensor,
    block_table: torch.Tensor,
    seq_lens: torch.Tensor,
    scale: float,
    page_size: int,
    out_dtype: torch.dtype,
    attn_sink: torch.Tensor | None = None,
    max_seq_len: int | None = None,
    return_lse: bool = False,
    page_metadata: tuple[torch.Tensor, torch.Tensor, torch.Tensor] | None = None,
    window_span: torch.Tensor | None = None,
) -> torch.Tensor | tuple[torch.Tensor, torch.Tensor]:
    """Run fused MLA decoding with codec-side query and output rotations.

    ``window_span`` (4D verify queries only) is this rank's (offset, count) of
    the verify window under sequence-sharded KV
    (:func:`tkv.kernels.turbo_attn_decode_mla.tq_mla_batch_mtp_decode`)."""
    from tkv.config import should_use_triton_engine

    use_triton = should_use_triton_engine(ql_nope.device)
    if ql_nope.dim() not in (3, 4):
        raise RuntimeError(f"fused_decode: expected 3D or 4D ql_nope, got {tuple(ql_nope.shape)}")
    if window_span is not None and ql_nope.dim() != 4:
        raise ValueError("fused_decode: window_span applies to 4D (verify) queries only")
    if (
        not use_triton
        and ql_nope.ndim == q_pe.ndim == 3
        and supports_k4_latent(codec._k_bw, ql_nope.shape[-1], q_pe.shape[-1])
        and ql_nope.shape[:2] == q_pe.shape[:2]
        and ql_nope.numel()
        and codec._pd == codec._nope_dim == ql_nope.shape[-1]
        and ql_nope.is_cuda
        and ql_nope.device == q_pe.device == codec.k_per_channel_scale.device
        and ql_nope.dtype in (torch.float16, torch.bfloat16)
        and q_pe.dtype in (torch.float16, torch.bfloat16)
        and not torch.is_grad_enabled()
    ):
        from tkv.runtime.mla.query_rotation import prepare_query

        scaled, q_pe = prepare_query(ql_nope, q_pe, codec.k_per_channel_scale)
        q_nope_rot = torch.matmul(scaled, codec.k_R_fwd).to(torch.bfloat16)
    else:
        ql_nope = ql_nope.contiguous().to(torch.bfloat16)
        q_pe = q_pe.contiguous().to(torch.bfloat16)
        q_nope_rot = codec.rotate_query(ql_nope, scale=1.0)

    lse = (
        torch.empty(ql_nope.shape[:-1], dtype=torch.float32, device=ql_nope.device)
        if return_lse
        else None
    )
    if use_triton:
        from tkv.kernels.triton_mla_attn import triton_mla_decode

        layout = codec.shared_kv_slot_layout()
        out_rot = triton_mla_decode(
            q_nope_rot,
            q_pe,
            kv_cache,
            codec.k_centroids,
            block_table,
            seq_lens,
            scale=scale,
            page_size=page_size,
            k_bit_width=int(codec._k_bw),
            k_packed_dim=layout.k_packed_dim,
            norm_off=layout.k_packed_dim,
            rope_off=layout.norm_end,
            attn_sink=attn_sink,
            lse_out=lse,
            window_span=window_span,
        )
    else:
        from tkv.kernels.turbo_attn_decode_mla import (
            tq_mla_batch_decode,
            tq_mla_batch_mtp_decode,
        )

        kernel = tq_mla_batch_mtp_decode if ql_nope.dim() == 4 else tq_mla_batch_decode
        out_rot = kernel(
            q_nope_rot,
            q_pe,
            kv_cache,
            codec.k_centroids,
            block_table,
            seq_lens,
            scale=scale,
            page_size=page_size,
            k_bit_width=int(codec._k_bw),
            **(
                {"out": torch.empty_like(q_nope_rot, dtype=torch.float32)}
                if ql_nope.dim() == 3
                else {}
            ),
            attn_sink=attn_sink,
            max_seq_len=max_seq_len,
            lse_out=lse,
            **({"page_metadata": page_metadata} if page_metadata is not None else {}),
            **({"window_span": window_span} if window_span is not None else {}),
        )
    # Un-rotate NoPE output: out_orig = (out_rot.float() @ k_R_inv) * s_k.
    # codec.unrotate_output is V-side; shared K=V so both the rotation and
    # the per-channel scale come from the K side. Dropping the scale is a
    # silent wrong-output bug on any calibrated codec.
    out_f32 = out_rot.float().matmul(codec.k_R_inv)
    out_f32 = out_f32 * codec.k_per_channel_scale
    out = out_f32[..., : codec._nope_dim].to(out_dtype)
    if lse is None:
        return out
    # A keyless row's partial output is 0/0; zero it so a merge that weighs
    # it by exp(-inf) adds nothing instead of NaN.
    out = out.masked_fill(torch.isneginf(lse).unsqueeze(-1), 0.0)
    return out, lse


def gather_dequant(
    *,
    codec: TkvCodec,
    kv_cache: torch.Tensor,
    dst: torch.Tensor,
    block_table: torch.Tensor,
    cu_seq_lens: torch.Tensor,
    token_to_seq: torch.Tensor,
    num_tokens: int,
    seq_starts: torch.Tensor | None = None,
    use_kernel: bool = True,
) -> None:
    "Gather and dequantize prefill tokens from the cache into dst."
    from tkv.config import should_use_triton_engine

    if use_kernel and not should_use_triton_engine(kv_cache.device):
        from tkv.kernels.cuda_mla_dequant_gather import (
            tq_gather_and_dequant_mla,
        )

        tq_gather_and_dequant_mla(
            src_cache=kv_cache,
            dst=dst,
            block_table=block_table,
            cu_seq_lens=cu_seq_lens,
            token_to_seq=token_to_seq,
            num_tokens=int(num_tokens),
            codec=codec,
            seq_starts=seq_starts,
        )
        return
    from tkv.runtime.mla.prefill_ref import mla_prefill_reference

    mla_prefill_reference(
        src_cache=kv_cache,
        dst=dst,
        block_table=block_table,
        cu_seq_lens=cu_seq_lens,
        token_to_seq=token_to_seq,
        num_tokens=int(num_tokens),
        codec=codec,
        seq_starts=seq_starts,
    )
