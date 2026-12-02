# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"CuTeDSL loader for dequantizing packed KV data into shared memory."
# INVARIANT: do NOT add `from __future__ import annotations` — it turns
# all type annotations into strings, which breaks CuTeDSL's @cute.struct
# metaclass (it validates field annotations as real type objects, not
# strings).

import cutlass
import cutlass.cute as cute
from cutlass import Int32, Uint32, Uint64, const_expr

# Bit-layout constants come from the single-source spec so the prefill
# fill and the decode C++ extraction cannot drift. `bw` is a compile-time
# constexpr, so these helpers evaluate to plain Python ints at trace time
# — the indirection leaves the emitted PTX unchanged.
from tkv.kernels.codec_layout import (
    LOG2_U32_BITS,
    U32_BITS,
    elems_per_u32,
    index_mask,
    log2_elems_per_u32,
)


@cute.jit
def _resolve_kv_row(
    kernel_self,
    safe_n: Int32,
    batch_idx: Int32,
    offset_k: Int32,
    page_table_2d,
    batch_idx_real: Int32,
    src: cute.Tensor | None = None,
):
    "Resolve a token index to its physical cache row."
    _row0 = batch_idx
    _row1 = safe_n + offset_k
    if const_expr(page_table_2d is not None):
        page_ord = safe_n // kernel_self.paged_block_size
        page_idx = page_table_2d[batch_idx_real, page_ord]
        within = safe_n - page_ord * kernel_self.paged_block_size
        _row0 = page_idx  # dim 0 of paged tensor
        _row1 = within  # dim 1 of paged tensor
        if const_expr(src is not None):
            _row0 = cutlass.max(cutlass.min(_row0, cute.size(src, mode=[0]) - 1), Int32(0))
    elif const_expr(src is not None):
        _row1 = cutlass.max(cutlass.min(_row1, cute.size(src, mode=[1]) - 1), Int32(0))
    return _row0, _row1


@cute.jit
def _bitstream_shifted_words(
    kernel_self,
    packed_u32_4d: cute.Tensor,
    row0: Int32,
    row1: Int32,
    kv_head_idx: Int32,
    d_start: Int32,
    bw: cutlass.Constexpr,
):
    "Return funnel-aligned words covering a bitstream chunk."
    pd_words = cute.size(packed_u32_4d, mode=[3])
    bit_off_base = d_start * bw
    word_off_base = bit_off_base >> LOG2_U32_BITS
    bit_in_word_base = bit_off_base & (U32_BITS - 1)
    w_off_1 = cutlass.min(word_off_base + Int32(1), Int32(pd_words - 1))
    w_off_2 = cutlass.min(word_off_base + Int32(2), Int32(pd_words - 1))
    w0 = Uint32(packed_u32_4d[row0, row1, kv_head_idx, word_off_base])
    w1 = Uint32(packed_u32_4d[row0, row1, kv_head_idx, w_off_1])
    w2 = Uint32(packed_u32_4d[row0, row1, kv_head_idx, w_off_2])
    w0_64 = Uint64(w0)
    w1_64 = Uint64(w1)
    w2_64 = Uint64(w2)
    shift_64 = Uint64(bit_in_word_base)
    shifted_lo = Uint32(((w1_64 << Uint64(32)) | w0_64) >> shift_64)
    shifted_hi = Uint32(((w2_64 << Uint64(32)) | w1_64) >> shift_64)
    return shifted_lo, shifted_hi


@cute.jit
def _bitstream_extract8(
    shifted_lo,
    shifted_hi,
    v: cutlass.Constexpr,
    bw: cutlass.Constexpr,
):
    """Element ``v`` (of the 8 covered by a funnel pair) as an index."""
    mask = Uint32(index_mask(bw))
    rel_bit = const_expr(v * bw)
    if const_expr(rel_bit + bw <= 32):
        idx = (shifted_lo >> Uint32(rel_bit)) & mask
    elif const_expr(rel_bit < 32):
        lo_part = shifted_lo >> Uint32(rel_bit)
        hi_part = shifted_hi << Uint32(32 - rel_bit)
        idx = (lo_part | hi_part) & mask
    else:
        idx = (shifted_hi >> Uint32(rel_bit - 32)) & mask
    return Int32(idx)


@cute.jit
def _vq2_pair_index(
    packed_u32_4d: cute.Tensor,
    row0: Int32,
    row1: Int32,
    kv_head_idx: Int32,
    d_global: Int32,
    shifted_lo,
    shifted_hi,
    p: cutlass.Constexpr,
    bw: cutlass.Constexpr,
    word=None,
):
    "Return the VQ codebook index for a channel pair."
    if const_expr(bw == 4):
        # 2*bw == 8: one whole byte of the word holding four pairs.
        if const_expr(word is None):
            word_off = d_global >> log2_elems_per_u32(bw)
            word = packed_u32_4d[row0, row1, kv_head_idx, word_off]
        return Int32((word >> (p * 8)) & 0xFF)
    lo = _bitstream_extract8(shifted_lo, shifted_hi, 2 * p, bw)
    hi = _bitstream_extract8(shifted_lo, shifted_hi, 2 * p + 1, bw)
    return lo | (hi << const_expr(bw))


@cute.jit
def tkv_zero_chunk(
    kernel_self,
    tKsK: cute.Tensor,
    ni: cutlass.Constexpr,
    di: cutlass.Constexpr,
    write_stage: Int32,
):
    "Zero-fill a shared-memory chunk in the head-dimension tail."
    _z = cute.make_fragment_like(tKsK[None, ni, di, write_stage], kernel_self.dtype)
    _z.fill(0.0)
    tKsK[None, ni, di, write_stage].store(_z.load())


@cute.jit
def tkv_dequant_chunk(
    kernel_self,
    tKsK: cute.Tensor,
    ni: cutlass.Constexpr,
    di: cutlass.Constexpr,
    write_stage: Int32,
    packed_u32_4d: cute.Tensor,
    row0: Int32,
    row1: Int32,
    kv_head_idx: Int32,
    d_global: Int32,
    norm,
    centroids: cute.Tensor,
    bw: cutlass.Constexpr,
    vq_mode: cutlass.Constexpr,
    word=None,
):
    "Dequantize a packed row chunk into the shared-memory tile."
    vec = cute.size(tKsK, mode=[0])
    # The chunk's ``vec`` values are staged in fp32 registers and written
    # with ONE vector store: the copy atom's value mode is a contiguous
    # 16-byte chunk of the (swizzled) smem row, and a per-element 16-bit
    # store would issue ``vec`` STS for the same bytes.
    _grp = cute.make_fragment_like(tKsK[None, ni, di, write_stage], cutlass.Float32)
    if const_expr(vq_mode):
        # One 2*bw-bit field per channel PAIR indexing the flat
        # (4**bw, 2) codebook, not one bw-bit field per channel.
        # vec must be even (group-2).
        _vsl, _vsh = None, None
        if const_expr(bw != 4):
            _vsl, _vsh = _bitstream_shifted_words(
                kernel_self, packed_u32_4d, row0, row1, kv_head_idx, d_global, bw
            )
        for p in cutlass.range_constexpr(vec // 2):
            idx = _vq2_pair_index(
                packed_u32_4d,
                row0,
                row1,
                kv_head_idx,
                d_global,
                _vsl,
                _vsh,
                p,
                bw,
                word=word,
            )
            _grp[2 * p] = centroids[2 * idx].to(cutlass.Float32) * norm
            _grp[2 * p + 1] = centroids[2 * idx + 1].to(cutlass.Float32) * norm
    elif const_expr(bw == 4):
        if const_expr(word is None):
            word_off = d_global >> log2_elems_per_u32(bw)
            word = packed_u32_4d[row0, row1, kv_head_idx, word_off]
        for v in cutlass.range_constexpr(vec):
            idx = (word >> (v * bw)) & index_mask(bw)
            _grp[v] = centroids[idx].to(cutlass.Float32) * norm
    elif const_expr(bw == 2):
        word_off = d_global >> log2_elems_per_u32(bw)
        offset_in_word = d_global & (elems_per_u32(bw) - 1)
        word = packed_u32_4d[row0, row1, kv_head_idx, word_off]
        for v in cutlass.range_constexpr(vec):
            idx = (word >> ((offset_in_word + v) * bw)) & index_mask(bw)
            _grp[v] = centroids[idx].to(cutlass.Float32) * norm
    elif const_expr(bw == 8):
        # The chunk starts on a word (d_global is a multiple of vec): its vec // 4
        # words are read once, each byte shifted out of its own word.
        _w0 = d_global >> log2_elems_per_u32(bw)
        _ws = [packed_u32_4d[row0, row1, kv_head_idx, _w0 + j] for j in range(vec // 4)]
        for v in cutlass.range_constexpr(vec):
            idx = (_ws[v // 4] >> ((v % 4) * bw)) & index_mask(bw)
            _grp[v] = centroids[idx].to(cutlass.Float32) * norm
    else:
        # Odd-width bitstream extract for bw in {3, 5, 6, 7}: one
        # funnel-aligned word pair covers this chunk's ``vec`` consecutive
        # elements; per-element extract is a constexpr shift+mask.
        _sl, _sh = _bitstream_shifted_words(
            kernel_self, packed_u32_4d, row0, row1, kv_head_idx, d_global, bw
        )
        for v in cutlass.range_constexpr(vec):
            idx = _bitstream_extract8(_sl, _sh, v, bw)
            _grp[v] = centroids[idx].to(cutlass.Float32) * norm
    tKsK[None, ni, di, write_stage].store(_grp.load().to(kernel_self.dtype))


@cute.jit
def tkv_prefetch_words(
    kernel_self,
    tKcK: cute.Tensor,
    block: Int32,
    seqlen: Int32,
    packed_u32_4d: cute.Tensor,
    kv_head_idx: Int32,
    batch_idx: Int32,
    offset_k: Int32,
    page_table_2d,
    batch_idx_real: Int32,
    words: cute.Tensor,
):
    "Load this thread's packed words for a block into the prefetch buffer."
    n_iters = cute.size(tKcK, mode=[1])
    d_iters = cute.size(tKcK, mode=[2])
    for ni in cutlass.range_constexpr(n_iters):
        n = tKcK[0, ni, 0][0]
        global_n = block * kernel_self.tile_n + n
        safe_n = cutlass.max(cutlass.min(global_n, seqlen - 1), Int32(0))
        _row0, _row1 = _resolve_kv_row(
            kernel_self, safe_n, batch_idx, offset_k, page_table_2d, batch_idx_real,
            src=packed_u32_4d,
        )  # fmt: skip
        for di in cutlass.range_constexpr(d_iters):
            d_global = tKcK[0, ni, di][1]
            word_off = d_global >> log2_elems_per_u32(4)
            words[ni * d_iters + di] = packed_u32_4d[_row0, _row1, kv_head_idx, word_off]


@cute.jit
def tkv_prefetch_pages(
    kernel_self,
    tKcK: cute.Tensor,
    block: Int32,
    seqlen: Int32,
    page_table_2d,
    batch_idx_real: Int32,
    pages: cute.Tensor,
):
    "Load page indices for this thread's rows in a block."
    if const_expr(page_table_2d is not None):
        for ni in cutlass.range_constexpr(cute.size(tKcK, mode=[1])):
            n = tKcK[0, ni, 0][0]
            global_n = block * kernel_self.tile_n + n
            safe_n = cutlass.max(cutlass.min(global_n, seqlen - 1), Int32(0))
            pages[ni] = page_table_2d[batch_idx_real, safe_n // kernel_self.paged_block_size]


@cute.jit
def tkv_prefetch_block(
    kernel_self,
    tKcK: cute.Tensor,
    block: Int32,
    seqlen: Int32,
    packed_u32_4d: cute.Tensor,
    norms_3d: cute.Tensor,
    kv_head_idx: Int32,
    batch_idx: Int32,
    offset_k: Int32,
    page_table_2d,
    pages: cute.Tensor,
    words: cute.Tensor,
    norms: cute.Tensor,
):
    "Load a block's packed words and row norms from prefetched pages."
    n_iters = cute.size(tKcK, mode=[1])
    d_iters = cute.size(tKcK, mode=[2])
    for ni in cutlass.range_constexpr(n_iters):
        n = tKcK[0, ni, 0][0]
        global_n = block * kernel_self.tile_n + n
        safe_n = cutlass.max(cutlass.min(global_n, seqlen - 1), Int32(0))
        # Bounded to the tensor as _resolve_kv_row bounds them (an empty
        # trailing segment's token 0 is one row past a flat cache).
        _row0 = batch_idx
        _row1 = cutlass.max(
            cutlass.min(safe_n + offset_k, cute.size(packed_u32_4d, mode=[1]) - 1), Int32(0)
        )
        if const_expr(page_table_2d is not None):
            _row0 = cutlass.max(
                cutlass.min(pages[ni], cute.size(packed_u32_4d, mode=[0]) - 1), Int32(0)
            )
            _row1 = safe_n - (safe_n // kernel_self.paged_block_size) * kernel_self.paged_block_size
        norms[ni] = norms_3d[_row0, _row1, kv_head_idx]
        for di in cutlass.range_constexpr(d_iters):
            d_global = tKcK[0, ni, di][1]
            word_off = d_global >> log2_elems_per_u32(4)
            words[ni * d_iters + di] = packed_u32_4d[_row0, _row1, kv_head_idx, word_off]


@cute.jit
def tkv_fill(
    kernel_self,
    tKsK: cute.Tensor,
    tKcK: cute.Tensor,
    block: Int32,
    smem_pipe_write: Int32,
    seqlen: Int32,
    packed_u32_4d: cute.Tensor,  # flat: (B, S_kv, H_kv, pd/4) or paged: (NB, BS, H_kv, pd/4) int32
    norms_3d: cute.Tensor,  # flat: (B, S_kv, H_kv) or paged: (NB, BS, H_kv) bfloat16
    centroids: cute.Tensor,  # (n_centroids,) float32
    kv_head_idx: Int32,
    batch_idx: Int32,
    bw: cutlass.Constexpr = 4,
    offset_k: Int32 = 0,
    # Paged-KV fields. When is_paged=True, packed_u32_4d is shaped
    # (NB, BS, H_kv, pd/4) — the raw paged cache reinterpreted as
    # int32. page_table_2d is (num_seqs, max_pages) int32 mapping
    # (seq, page_ord) -> physical page ID.
    page_table_2d: cute.Tensor | None = None,
    batch_idx_real: Int32 = 0,  # actual seq index (not pinned to 0)
    # Group-2 VQ codec: ``centroids`` holds the flat (4**bw * 2,) VQ
    # codebook instead of the (2**bw,) scalar Lloyd table, and each
    # 2*bw-bit field of the bitstream is one channel-PAIR index into it
    # (see _vq2_pair_index).
    vq_mode: cutlass.Constexpr = False,
    # Head-dim tail predicate: the kernel's own per-thread, per-chunk
    # ``tKpK`` / ``tVpV`` (``predicate_k`` over the tile coordinates,
    # ``True`` where the chunk's first column is below head_dim), or
    # ``None`` when the kernel's compile-time ``check_hdim_oob`` says
    # there is no tail. A chunk is wholly in range or wholly tail because
    # the dispatcher requires head_dim % vec == 0.
    pred_d: cute.Tensor | None = None,
    words=None,
    # Register-prefetched row norms (storage dtype, one per ``ni``), set
    # together with ``words`` by the uniform mainloop's prefetch. With both
    # given the fill issues no global load at all.
    norms_pf=None,
):
    "Dequantize a KV tile into shared memory, resolving flat or paged rows."
    write_stage = smem_pipe_write if const_expr(kernel_self.num_stages > 1) else 0
    # The prefetched norm path never resolves a row, so it is only sound
    # where every element comes from a prefetched word: the 4-bit width.
    assert norms_pf is None or (words is not None and bw == 4), (
        "norms_pf requires the prefetched words (bw == 4)"
    )

    n_iters = cute.size(tKsK, mode=[1])
    d_iters = cute.size(tKsK, mode=[2])

    for ni in cutlass.range_constexpr(n_iters):
        n = tKcK[0, ni, 0][0]
        global_n = block * kernel_self.tile_n + n
        # Clamp to [0, seqlen-1]. The upper clamp handles out-of-range
        # tile columns. The lower clamp
        # is REQUIRED for varlen + wasted-grid CTAs where seqlen=0:
        # `min(n, -1) = -1` would step us negative, and our TQ loader
        # bypasses tKpK predicates, so we'd do an out-of-bounds negative
        # read at `packed[batch_idx, safe_row, ...]`.
        safe_n = cutlass.max(cutlass.min(global_n, seqlen - 1), Int32(0))
        if const_expr(norms_pf is not None):
            # Fully prefetched: the words and the norm are already in
            # registers, so the row (and its page-table read) is not needed.
            _row0 = batch_idx
            _row1 = safe_n
            norm = norms_pf[ni].to(cutlass.Float32)
        else:
            _row0, _row1 = _resolve_kv_row(
                kernel_self, safe_n, batch_idx, offset_k, page_table_2d, batch_idx_real,
                src=packed_u32_4d,
            )  # fmt: skip
            norm = norms_3d[_row0, _row1, kv_head_idx].to(cutlass.Float32)
        for di in cutlass.range_constexpr(d_iters):
            d_global = tKcK[0, ni, di][1]
            _pw = None
            if const_expr(words is not None and bw == 4):
                _pw = words[ni * d_iters + di]
            if const_expr(pred_d is not None):
                # The predicate is a register-resident Boolean computed
                # once per CTA (n-invariant, hence the ``ni`` stride of
                # 0), so a tail head_dim costs one predicated branch per
                # chunk and no extra memory traffic.
                if pred_d[0, ni, di]:
                    tkv_dequant_chunk(
                        kernel_self,
                        tKsK,
                        ni,
                        di,
                        write_stage,
                        packed_u32_4d,
                        _row0,
                        _row1,
                        kv_head_idx,
                        d_global,
                        norm,
                        centroids,
                        bw,
                        vq_mode,
                        word=_pw,
                    )
                else:
                    tkv_zero_chunk(kernel_self, tKsK, ni, di, write_stage)
            else:
                tkv_dequant_chunk(
                    kernel_self,
                    tKsK,
                    ni,
                    di,
                    write_stage,
                    packed_u32_4d,
                    _row0,
                    _row1,
                    kv_head_idx,
                    d_global,
                    norm,
                    centroids,
                    bw,
                    vq_mode,
                    word=_pw,
                )


@cute.jit
def kv_row(
    kernel_self,
    block: Int32,
    n: Int32,
    seqlen: Int32,
    src_4d: cute.Tensor,
    kv_head_idx: Int32,
    batch_idx: Int32,
    offset_k: Int32,
    page_table_2d,
    batch_idx_real: Int32,
):
    """Row ``n`` of ``block`` of ``src_4d`` as a 1-D view, clamped into ``[0, seqlen - 1]``
    and resolved through the page table as :func:`_resolve_kv_row` does."""
    safe_n = cutlass.max(cutlass.min(block * kernel_self.tile_n + n, seqlen - 1), Int32(0))
    _row0, _row1 = _resolve_kv_row(
        kernel_self, safe_n, batch_idx, offset_k, page_table_2d, batch_idx_real, src=src_4d
    )
    return src_4d[_row0, _row1, kv_head_idx, None]


@cute.jit
def tkv_stage_issue(
    kernel_self,
    s_words: cute.Tensor,  # (tile_n, words) int32 smem: one ring stage
    s_norms: cute.Tensor,  # (tile_n, 2) smem: each row's head-pair norm word
    block: Int32,
    seqlen: Int32,
    packed_u32_4d: cute.Tensor,
    norms_3d: cute.Tensor,
    kv_head_idx: Int32,
    batch_idx: Int32,
    offset_k: Int32,
    page_table_2d,
    batch_idx_real: Int32,
):
    """Issue cp.async copies of ``block``'s packed rows and head-pair norm words into one
    ring stage; the caller commits. Rows clamp as :func:`tkv_fill` clamps them.

    Needs 16-byte packed rows and strides (whole 128-bit chunks) and a 4-byte aligned
    norm pair (``kv_head_idx & ~1``); the dispatcher checks both before it opens the ring.
    """
    from cutlass.cute.nvgpu import cpasync as _cpasync

    from tkv.kernels.cute import assume_tensor_aligned

    packed = assume_tensor_aligned(packed_u32_4d)
    tidx, _, _ = cute.arch.thread_idx()
    nthr: cutlass.Constexpr = kernel_self.num_threads
    tile_n: cutlass.Constexpr = kernel_self.tile_n
    cpr: cutlass.Constexpr = cute.size(s_words, mode=[1]) // 4
    total: cutlass.Constexpr = tile_n * cpr
    atom_w = cute.make_copy_atom(
        _cpasync.CopyG2SOp(cache_mode=_cpasync.LoadCacheMode.GLOBAL),
        packed.element_type,
        num_bits_per_copy=128,
    )
    for i in cutlass.range_constexpr((total + nthr - 1) // nthr):
        c = tidx + i * nthr
        if c < total:
            r = c // cpr
            cc = c - r * cpr
            row = kv_row(
                kernel_self, block, r, seqlen, packed, kv_head_idx, batch_idx, offset_k,
                page_table_2d, batch_idx_real,
            )  # fmt: skip
            cute.copy(
                atom_w,
                cute.local_tile(row, (4,), (cc,)),
                cute.local_tile(s_words[r, None], (4,), (cc,)),
            )
    atom_n = cute.make_copy_atom(
        _cpasync.CopyG2SOp(cache_mode=_cpasync.LoadCacheMode.ALWAYS),
        norms_3d.element_type,
        num_bits_per_copy=32,
    )
    pair_head = kv_head_idx - (kv_head_idx & 1)
    for i in cutlass.range_constexpr((tile_n + nthr - 1) // nthr):
        r = tidx + i * nthr
        if r < tile_n:
            safe_n = cutlass.max(cutlass.min(block * tile_n + r, seqlen - 1), Int32(0))
            _row0, _row1 = _resolve_kv_row(
                kernel_self, safe_n, batch_idx, offset_k, page_table_2d, batch_idx_real,
                src=norms_3d,
            )  # fmt: skip
            off = cute.crd2idx((_row0, _row1, pair_head), norms_3d.layout)
            pair = cute.make_tensor(
                cute.make_ptr(
                    norms_3d.element_type,
                    (norms_3d.iterator + off).toint(),
                    cute.AddressSpace.gmem,
                    assumed_align=4,
                ),
                cute.make_layout((2,)),
            )
            cute.copy(atom_n, pair, s_norms[r, None])


@cute.jit
def tkv_fill_staged(
    kernel_self,
    tKsK: cute.Tensor,
    tKcK: cute.Tensor,
    s_words: cute.Tensor,
    s_norms: cute.Tensor,
    centroids: cute.Tensor,
    kv_head_idx: Int32,
    bw: cutlass.Constexpr,
    vq_mode: cutlass.Constexpr,
):
    """Dequantize one ring stage (:func:`tkv_stage_issue`) into the bf16 tile ``tKsK``:
    ``bf16(centroid * norm)`` per element, every width and the vq2 pair codec alike."""
    tile_n: cutlass.Constexpr = kernel_self.tile_n
    words: cutlass.Constexpr = cute.size(s_words, mode=[1])
    vec: cutlass.Constexpr = cute.size(tKsK, mode=[0])
    parity = kv_head_idx & 1
    if const_expr(not vq_mode and bw in (4, 8)):
        # Byte-aligned codes: a chunk's codes sit in whole words, read once. Rows
        # run in a loop, not unrolled, and each value is rounded to bf16 as it is
        # made: the bf16(centroid * norm) of the shared body, in fewer registers.
        nw: cutlass.Constexpr = vec * bw // 32
        mask: cutlass.Constexpr = (1 << bw) - 1
        for ni in cutlass.range(cute.size(tKsK, mode=[1]), unroll=1):
            n = tKcK[0, ni, 0][0]
            norm = s_norms[n, parity].to(cutlass.Float32)
            for di in cutlass.range_constexpr(cute.size(tKsK, mode=[2])):
                w0 = (tKcK[0, ni, di][1] * bw) >> 5
                ws = [Uint32(s_words[n, w0 + j]) for j in range(nw)]
                out = cute.make_fragment_like(tKsK[None, ni, di, 0], kernel_self.dtype)
                for v in cutlass.range_constexpr(vec):
                    idx = (ws[(v * bw) >> 5] >> Uint32((v * bw) & 31)) & Uint32(mask)
                    out[v] = (centroids[Int32(idx)].to(cutlass.Float32) * norm).to(
                        kernel_self.dtype
                    )
                tKsK[None, ni, di, 0].store(out.load())
    else:
        s4 = cute.make_tensor(
            s_words.iterator, cute.make_layout((1, tile_n, 1, words), stride=(0, words, 0, 1))
        )
        for ni in cutlass.range_constexpr(cute.size(tKsK, mode=[1])):
            n = tKcK[0, ni, 0][0]
            norm = s_norms[n, parity].to(cutlass.Float32)
            for di in cutlass.range_constexpr(cute.size(tKsK, mode=[2])):
                tkv_dequant_chunk(
                    kernel_self,
                    tKsK,
                    ni,
                    di,
                    0,
                    s4,
                    Int32(0),
                    n,
                    Int32(0),
                    tKcK[0, ni, di][1],
                    norm,
                    centroids,
                    bw,
                    vq_mode,
                )
