// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// The int8 prefill's launch pipeline (ni8_prefill_forward) for any variant:
// it reads the variant's constants from Ni8Meta and launches its kernels by
// role with cudaLaunchKernel on torch's current stream. Compiled once per
// torch build (_turbo_attn_int8_adapter.cpp) over device-only modules, and
// by the in-process extension (_turbo_attn_int8.cu) over its own constants
// and host stubs. The decode family's twin is _turbo_attn_decode_host.h,
// whose launch helper this shares.
//
// Include after <torch/extension.h>.
#pragma once

#include <c10/cuda/CUDAStream.h>
#include <cuda_runtime_api.h>

#include <algorithm>
#include <atomic>
#include <cstdint>
#include <string>

#include "_turbo_attn_int8_meta.h"
#include "_tkv_pdl_launch.h"

namespace ni8_host {

struct Variant {
    Ni8Meta m{};
    Ni8Kernels k{};
    bool stubs = false;
    mutable std::atomic<bool> checked[kNi8RoleCount] = {};
    // The mainloop's dynamic-SMEM attribute, set on the module's first
    // launch, and the SM count read with it (once per module, as the
    // in-process extension's statics are).
    mutable std::atomic<bool> attr_set{false};
    mutable std::atomic<int> sm_count{0};
    // Resident mainloop CTAs per SM, read once per module on its first pooled launch.
    mutable std::atomic<int> resident{0};
    std::string file;
};

inline int ctas_per_sm(const Variant& v, int device);

template <typename... A>
inline void launch(const Variant& v, int role, dim3 grid, dim3 block, size_t smem,
                   cudaStream_t stream, A... args)
{
    tkv_pdl::launch(v.k.k[role], v.stubs, v.checked[role], v.file.c_str(), role, grid, block,
                    smem, stream, args...);
}

// Bytes between consecutive slots of kv_cache, or 0 when the tensor cannot be
// walked as page * page_stride + slot * stride: bytes within a slot must be
// unit-stride and a page must hold its page_size slots before the next page
// starts. A size-1 dim's stride is arbitrary in torch, so it is read from the
// next dim that moves.
inline int64_t kv_row_stride_of(const torch::Tensor& kv)
{
    const int64_t nb = kv.size(0), bs = kv.size(1), row = kv.size(2);
    if (row > 1 && kv.stride(2) != 1) return 0;
    const int64_t rs = bs > 1 ? kv.stride(1) : (nb > 1 ? kv.stride(0) : row);
    if (rs < row) return 0;
    if (nb > 1 && kv.stride(0) < bs * rs) return 0;
    return rs;
}

// Bytes between consecutive pages of kv_cache (kv_row_stride_of must accept it).
inline int64_t kv_page_stride_of(const torch::Tensor& kv, int64_t row_stride)
{
    return kv.size(0) > 1 ? kv.stride(0) : kv.size(1) * row_stride;
}

inline void prefill_forward(
    const Variant& v, torch::Tensor q, torch::Tensor q_i8, torch::Tensor q_scale,
    torch::Tensor kv_cache, torch::Tensor block_table, torch::Tensor cu_q, torch::Tensor cu_k,
    torch::Tensor k_lut, torch::Tensor v_lut, torch::Tensor k_tab, torch::Tensor v_tab,
    double k_unit, double v_unit, torch::Tensor vmax, c10::optional<torch::Tensor> fresh_k,
    c10::optional<torch::Tensor> fresh_v, c10::optional<torch::Tensor> cached_len,
    c10::optional<torch::Tensor> fresh_off, torch::Tensor out, c10::optional<torch::Tensor> lse,
    int64_t num_kv_heads, int64_t k_packed_off, int64_t v_packed_off, int64_t k_norm_off,
    int64_t v_norm_off, double softmax_scale, bool causal, int64_t window_left,
    int64_t window_right, c10::optional<torch::Tensor> sink,
    c10::optional<torch::Tensor> ancestor_mask, int64_t num_splits,
    c10::optional<torch::Tensor> o_accum, c10::optional<torch::Tensor> lse_accum,
    c10::optional<torch::Tensor> prof, c10::optional<torch::Tensor> tile_counter,
    int64_t max_seqlen_k_bound, c10::optional<torch::Tensor> pd_scratch, bool fresh_s8,
    int64_t kv_lo, int64_t kv_hi, int64_t carry, int64_t phases,
    c10::optional<torch::Tensor> ring_q, c10::optional<torch::Tensor> ring_s,
    c10::optional<torch::Tensor> ring_tag, int64_t ring_w, int64_t ring_entries,
    c10::optional<torch::Tensor> ring_idx, double softcap,
    c10::optional<torch::Tensor> alibi_slopes, c10::optional<torch::Tensor> rel_r,
    c10::optional<torch::Tensor> rel_p, c10::optional<torch::Tensor> norm_q,
    c10::optional<torch::Tensor> norm_k, double norm_eps, c10::optional<torch::Tensor> rope_cos,
    c10::optional<torch::Tensor> rope_sin, int64_t mb_part, int64_t pool_splits,
    c10::optional<torch::Tensor> sp_ids, int64_t sp_bs)
{
    const Ni8Meta& m = v.m;
    const int D = m.d, TN = m.tn, TM = m.tm, TNF = m.tnf;
    // A fresh build reads Q/K/V rows at their token strides (heads packed), so
    // they may be column slices of a projection's output.
    auto heads_packed = [&](const torch::Tensor& t) { return t.dim() == 3 && t.stride(2) == 1 && t.stride(1) == D; };
    TORCH_CHECK(q.is_cuda() && q.dtype() == torch::kBFloat16 && (q.is_contiguous() || (m.fresh && heads_packed(q))),
                "q must be contiguous bf16 cuda (a fresh build: heads packed, any token stride)");
    if (m.persist && m.sched == 1) TORCH_CHECK(tile_counter.has_value() && tile_counter->dtype() == torch::kInt32 && tile_counter->numel() == 1, "NI8_SCHED 1 needs a zeroed int32 tile counter");
    TORCH_CHECK(q.dim() == 3 && q.size(2) == D, "q must be (total_q, Hq, ", D, ")");
    // A fresh-quantized build (NI8_FRESH) reads K and V from fresh_k / fresh_v,
    // packed by cu_k, and nothing of a cache: kv_cache and block_table are
    // unread placeholders and every cache-layout check is skipped.
    const bool fresh_build = m.fresh != 0;
    int64_t kv_row_stride = 0, norm_stride = 0, code_stride = 0, page_stride = 0;
    int norm_pull = 0;
    if (!fresh_build) {
        // Every cache address is base + page * page_stride + slot * row_stride +
        // offset: a smart-mix layer's cache is a byte-range view of the shared
        // composite row, whose row stride is the composite width, and a layer of
        // a page-major pool is one block of each page, whose page stride is the
        // whole page (turbo_attn_int8.kv_cache_layout_reason states the same
        // contract).
        TORCH_CHECK(kv_cache.dim() == 3 && kv_cache.dtype() == torch::kUInt8 && kv_cache.is_cuda(), "kv_cache must be (NB, BS, slot_bytes) uint8 cuda");
        kv_row_stride = kv_row_stride_of(kv_cache);
        TORCH_CHECK(kv_row_stride > 0, "kv_cache layout is not (page, slot, byte) addressable: strides ", kv_cache.strides(), " for sizes ", kv_cache.sizes());
        // Page-tail slots: the norm offsets are from the page base, past every
        // code row; each key's norms are norm_stride bytes of the page's tail.
        const bool page_tail = k_norm_off >= kv_cache.size(2);
        TORCH_CHECK(!page_tail || kv_row_stride == kv_cache.size(2), "a page-tail slot layout needs the layer's own cache tensor");
        norm_stride = page_tail ? v_norm_off - k_norm_off + (num_kv_heads * 2 + 3) / 4 * 4 : 0;
        code_stride = kv_row_stride - norm_stride;
        page_stride = kv_page_stride_of(kv_cache, kv_row_stride);
        norm_pull = page_tail ? (int)(code_stride - norm_stride) : 0;
        TORCH_CHECK(code_stride % 16 == 0 && page_stride % 16 == 0 && reinterpret_cast<uintptr_t>(kv_cache.data_ptr()) % 16 == 0 && v_packed_off % 16 == 0, "slot row stride, page stride, slot start and V section must be 16-byte aligned");
        TORCH_CHECK(block_table.dtype() == torch::kInt32 && block_table.dim() == 2 && block_table.stride(1) == 1 &&
                        (block_table.size(0) <= 1 || block_table.stride(0) >= block_table.size(1)),
                    "block_table must be (B, pages) int32 with unit column stride");
    }
    TORCH_CHECK(cu_q.dtype() == torch::kInt32 && cu_k.dtype() == torch::kInt32, "cu_seqlens must be int32");
    if (!fresh_build && !m.prmt_k) TORCH_CHECK(k_lut.numel() == m.ent_k && k_lut.element_size() == m.lut_elem_k && k_lut.is_contiguous(), "k_lut must be ", m.ent_k, " entries of ", m.lut_elem_k, " bytes for bit width ", m.bwk);
    if (!fresh_build && !m.prmt_v) TORCH_CHECK(v_lut.numel() == m.ent_v && v_lut.element_size() == m.lut_elem_v && v_lut.is_contiguous(), "v_lut must be ", m.ent_v, " entries of ", m.lut_elem_v, " bytes for bit width ", m.bwv);
    if (!fresh_build && m.prmt_k) TORCH_CHECK(k_tab.dtype() == torch::kInt32 && k_tab.numel() == 8 && k_tab.is_contiguous(), "k_tab must be 8 x int32 (two 16-byte 1-D tables)");
    if (!fresh_build && m.prmt_v) TORCH_CHECK(v_tab.dtype() == torch::kInt32 && v_tab.numel() == 8 && v_tab.is_contiguous(), "v_tab must be 8 x int32 (two 16-byte 1-D tables)");
    if (!fresh_build && m.rq_k) TORCH_CHECK(k_tab.dtype() == torch::kFloat32 && k_tab.numel() == m.ent_k && k_tab.is_contiguous(), "k_tab must be ", m.ent_k, " fp32 cell values (row-requantized side, bit width ", m.bwk, ")");
    if (!fresh_build && m.rq_v) TORCH_CHECK(v_tab.dtype() == torch::kFloat32 && v_tab.numel() == m.ent_v && v_tab.is_contiguous(), "v_tab must be ", m.ent_v, " fp32 cell values (row-requantized side, bit width ", m.bwv, ")");
    // A fresh build writes O rows at out.stride(0) per token, heads packed:
    // a strided column slice of a wider buffer is fine (a fused GEMM's input).
    TORCH_CHECK(out.sizes() == q.sizes() && out.dtype() == torch::kBFloat16 &&
                    (out.is_contiguous() || (fresh_build && heads_packed(out) && out.stride(0) >= out.size(1) * D)),
                "out must match q (a fresh build: (total_q, Hq, D) bf16, heads packed, any token stride)");
    // The QK prologue (fresh builds only): fp32 (D,) norm weights, fp32 RoPE
    // tables with a row per packed token and unit column stride.
    const bool any_pro = norm_q.has_value() || norm_k.has_value() || rope_cos.has_value() || rope_sin.has_value();
    TORCH_CHECK(!any_pro || fresh_build, "the QK prologue (norm_q / norm_k / rope) is a fresh-quantized build's");
    TORCH_CHECK(norm_q.has_value() == norm_k.has_value() && rope_cos.has_value() == rope_sin.has_value(),
                "norm_q and norm_k, rope_cos and rope_sin come in pairs");
    for (const auto* w : {&norm_q, &norm_k})
        if (w->has_value())
            TORCH_CHECK((*w)->dtype() == torch::kFloat32 && (*w)->numel() == D && (*w)->is_contiguous() &&
                            reinterpret_cast<uintptr_t>((*w)->data_ptr()) % 16 == 0,
                        "norm weights must be (D,) fp32, contiguous, 16-byte aligned");
    if (rope_cos.has_value())
        TORCH_CHECK(rope_cos->dtype() == torch::kFloat32 && rope_sin->dtype() == torch::kFloat32 && rope_cos->dim() == 2 &&
                        (rope_cos->size(1) == D || rope_cos->size(1) == D / 2) && rope_cos->stride(1) == 1 &&
                        rope_cos->strides() == rope_sin->strides() && rope_cos->sizes() == rope_sin->sizes() &&
                        rope_cos->size(0) >= std::max(q.size(0), fresh_k->size(0)) &&
                        rope_cos->stride(0) % (rope_cos->size(1) == D ? 4 : 2) == 0 &&
                        reinterpret_cast<uintptr_t>(rope_cos->data_ptr()) % (rope_cos->size(1) == D ? 16 : 8) == 0 &&
                        reinterpret_cast<uintptr_t>(rope_sin->data_ptr()) % (rope_cos->size(1) == D ? 16 : 8) == 0,
                    "rope_cos / rope_sin must be fp32 (tokens, D) or pair-resolution (tokens, D/2) tables of one layout, a row per packed token, aligned rows");
    const bool need_qscratch = m.need_qscratch != 0;
    const bool need_vmax = m.need_vmax != 0;
    if (need_qscratch) {
        TORCH_CHECK(q_i8.dtype() == torch::kInt8 && q_i8.numel() == q.numel(), "q_i8 scratch mismatch");
        TORCH_CHECK(q_scale.dtype() == torch::kFloat32 && q_scale.numel() == q.size(0) * q.size(1), "q_scale scratch mismatch");
    }
    const int total_q = q.size(0);
    const int Hq = q.size(1);
    TORCH_CHECK(Hq % num_kv_heads == 0, "Hq must be a multiple of num_kv_heads");
    const int G = Hq / (int)num_kv_heads;
    TORCH_CHECK(G >= 1 && G <= TM, "gqa ratio out of range for TILE_M");
    const int B = fresh_build ? (int)cu_q.numel() - 1 : (int)block_table.size(0);
    TORCH_CHECK(cu_q.numel() == B + 1 && cu_k.numel() == B + 1, "cu_seqlens length mismatch");
    if (lse.has_value()) {
        TORCH_CHECK(lse->dtype() == torch::kFloat32 && lse->is_contiguous() && lse->numel() == (int64_t)total_q * Hq, "lse_out must be (total_q, Hq) fp32 contiguous");
    }
    const bool has_fresh = fresh_k.has_value();
    if (fresh_build) {
        TORCH_CHECK(has_fresh && fresh_v.has_value(), "the fresh-quantized build needs fresh_k and fresh_v");
        TORCH_CHECK(fresh_k->dim() == 3 && fresh_k->size(1) == num_kv_heads && fresh_k->size(2) == D && fresh_k->dtype() == torch::kBFloat16 && heads_packed(*fresh_k), "fresh_k must be (total_k, Hkv, D) bf16 with heads packed");
        TORCH_CHECK(fresh_v->sizes() == fresh_k->sizes() && fresh_v->dtype() == torch::kBFloat16 && fresh_v->strides() == fresh_k->strides(), "fresh_v must match fresh_k (strides too)");
        TORCH_CHECK(max_seqlen_k_bound > 0, "the fresh-quantized build needs max_seqlen_k_bound (the longest sequence's keys)");
        TORCH_CHECK(kv_lo == 0 && kv_hi <= 0 && carry == 0, "the fresh-quantized build walks every key in one launch");
        // Each side's codec: 255 fp32 Lloyd boundaries (int32 bits) and 256 s8 cell codes.
        TORCH_CHECK(k_tab.dtype() == torch::kInt32 && k_tab.numel() >= 255 && k_tab.is_contiguous() &&
                        v_tab.dtype() == torch::kInt32 && v_tab.numel() >= 255 && v_tab.is_contiguous(),
                    "the fresh-quantized build needs each side's 255 codec boundaries in k_tab / v_tab");
        TORCH_CHECK(k_lut.numel() >= 256 && k_lut.element_size() == 1 && k_lut.is_contiguous() &&
                        v_lut.numel() >= 256 && v_lut.element_size() == 1 && v_lut.is_contiguous(),
                    "the fresh-quantized build needs each side's 256 s8 cell codes in k_lut / v_lut");
    } else if (has_fresh) {
        TORCH_CHECK(fresh_v.has_value() && cached_len.has_value() && fresh_off.has_value(), "hybrid needs fresh_v, cached_len and fresh_off");
        TORCH_CHECK(fresh_k->dim() == 3 && fresh_k->size(1) == num_kv_heads && fresh_k->size(2) == D && fresh_k->dtype() == torch::kBFloat16 && fresh_k->is_contiguous(), "fresh_k must be (total_fresh, Hkv, D) bf16 contiguous");
        TORCH_CHECK(fresh_v->sizes() == fresh_k->sizes() && fresh_v->dtype() == torch::kBFloat16 && fresh_v->is_contiguous(), "fresh_v must match fresh_k");
        TORCH_CHECK(cached_len->dtype() == torch::kInt32 && cached_len->numel() == B && fresh_off->dtype() == torch::kInt32 && fresh_off->numel() == B, "cached_len / fresh_off must be (B,) int32");
    }
    // The ring's geometry is the decode kernel's (tkv.kernels.loaders.ring.RingLayer).
    TORCH_CHECK(ring_q.has_value() == (bool)m.ring, m.ring ? "the ring build needs the ring's rows" : "a ring was passed to a build without NI8_RING");
    Ni8HostParams ring_prm{};
    if (m.ring) {
        const int64_t rrows = ring_entries;
        TORCH_CHECK(ring_w >= 1 && ring_entries > 0, "ring geometry out of range");
        TORCH_CHECK(ring_q->dtype() == torch::kInt8 && ring_q->is_contiguous() && ring_q->dim() == 4 && ring_q->size(0) == 2 && ring_q->size(1) == rrows && ring_q->size(2) == num_kv_heads && ring_q->size(3) == D && reinterpret_cast<uintptr_t>(ring_q->data_ptr()) % 16 == 0, "ring_q must be (2, rows, Hkv, D) s8 contiguous, 16-byte aligned");
        TORCH_CHECK(ring_s.has_value() && ring_s->dtype() == torch::kFloat32 && ring_s->is_contiguous() && ring_s->numel() == 2 * rrows * num_kv_heads, "ring_s must be (2, rows, Hkv) fp32 contiguous");
        TORCH_CHECK(ring_tag.has_value() && ring_tag->dtype() == torch::kInt32 && ring_tag->is_contiguous() && ring_tag->numel() == rrows + m.ring_map, "ring_tag must be (rows + map,) int32 contiguous");
        ring_prm.ring_q = ring_q->data_ptr<int8_t>();
        ring_prm.ring_s = ring_s->data_ptr<float>();
        ring_prm.ring_tag = ring_tag->data_ptr<int>();
        ring_prm.ring_w = (int)ring_w;
        ring_prm.ring_entries = (int)ring_entries;
        ring_prm.v_unit = (float)v_unit;
        ring_prm.block_table = block_table.data_ptr<int>();
        ring_prm.cu_k = cu_k.data_ptr<int>();
        ring_prm.page_size = (int)kv_cache.size(1);
        ring_prm.bt_row_stride = (int)block_table.stride(0);
        ring_prm.num_seqs = B;
        if (m.ring_idx) {
            TORCH_CHECK(ring_idx.has_value() && ring_idx->dtype() == torch::kInt32 && ring_idx->is_contiguous() && ring_idx->numel() >= (int64_t)B * ring_w, "the ring build needs a (B, ring_w) int32 ring_idx scratch");
            ring_prm.ring_idx = ring_idx->data_ptr<int>();
        }
    }
    if (need_vmax) {
        // A fresh build's pre-pass writes one V-scale max per (b, kvh, z slice), z <= 128.
        const int64_t n_vmax = (int64_t)B * num_kv_heads * (fresh_build ? 128 : 1);
        TORCH_CHECK(vmax.dtype() == torch::kFloat32 && vmax.numel() >= n_vmax && vmax.is_contiguous() && (fresh_build || vmax.numel() == n_vmax), "vmax scratch must be (B, Hkv", fresh_build ? ", 128)" : ")", " fp32");
    }
    if (sink.has_value()) {
        const bool per_head = sink->dim() == 1 && sink->numel() == Hq;
        const bool per_token = sink->dim() == 2 && sink->size(0) == q.size(0) && sink->size(1) == Hq;
        TORCH_CHECK(sink->dtype() == torch::kFloat32 && sink->is_contiguous() && sink->is_cuda() && (per_head || per_token),
                    "learnable_sink must be (Hq,) or (total_q, Hq) fp32 on the device");
        TORCH_CHECK(num_splits == 1, "num_splits > 1 does not support learnable_sink (the combine cannot undo a per-split sink)");
    }
    // The score modifiers are build axes: a launch asks for exactly the ones
    // its module was built with.
    TORCH_CHECK((softcap > 0.0) == (bool)m.softcap, "softcap ", softcap, " does not match the module's NI8_SOFTCAP ", m.softcap);
    TORCH_CHECK(alibi_slopes.has_value() == (bool)m.alibi, "alibi_slopes does not match the module's NI8_ALIBI ", m.alibi);
    if (alibi_slopes.has_value()) {
        TORCH_CHECK(alibi_slopes->is_cuda() && alibi_slopes->dtype() == torch::kFloat32 && alibi_slopes->is_contiguous() && alibi_slopes->numel() == Hq, "alibi_slopes must be (Hq,) fp32 contiguous cuda");
    }
    // m.relbias: 0 none, 1 factors + table, 2 per-distance logits (an empty table), 3 factors + table with the
    // product on the tensor cores: separate builds.
    TORCH_CHECK(rel_r.has_value() == (bool)m.relbias && rel_p.has_value() == (bool)m.relbias,
                "rel_bias factors and table do not match the module's NI8_RELBIAS ", m.relbias);
    if (m.relbias) {
        TORCH_CHECK(rel_r->is_cuda() && rel_p->is_cuda() && rel_r->dtype() == torch::kFloat32 && rel_p->dtype() == torch::kFloat32 &&
                        rel_r->is_contiguous() && rel_p->is_contiguous(),
                    "rel_bias factors and table must be contiguous fp32 cuda tensors");
        TORCH_CHECK((rel_p->numel() == 0) == (m.relbias == 2),
                    "rel_bias form does not match the module's NI8_RELBIAS ", m.relbias,
                    " (1 factors and a table, 2 per-distance logits and no table)");
        if (m.relbias == 2) {
            TORCH_CHECK(rel_r->dim() == 3 && rel_r->size(0) == q.size(0) && rel_r->size(1) == Hq && rel_r->size(2) > 0,
                        "rel_bias logits must be (total_q, Hq, E)");
        } else {
            TORCH_CHECK(rel_r->dim() == 3 && rel_r->size(0) == q.size(0) && rel_r->size(1) == Hq && rel_r->size(2) == 16,
                        "rel_bias factors must be (total_q, Hq, 16)");
            TORCH_CHECK(rel_p->dim() == 2 && rel_p->size(0) == 16 && rel_p->size(1) > 0, "rel_bias table must be (16, E)");
        }
    }
    int anc_m = 0;
    int anc_seq_stride = 0;
    if (ancestor_mask.has_value()) {
        TORCH_CHECK(ancestor_mask->dtype() == torch::kInt32 && ancestor_mask->is_contiguous() && ancestor_mask->dim() == 3 && ancestor_mask->size(1) == ancestor_mask->size(2), "ancestor_mask must be (Bm, M, M) int32 contiguous");
        TORCH_CHECK(ancestor_mask->size(0) == 1 || ancestor_mask->size(0) == B, "ancestor_mask's leading dim must be 1 (one tree for every sequence) or B (one per sequence)");
        anc_m = (int)ancestor_mask->size(1);
        anc_seq_stride = ancestor_mask->size(0) == 1 ? 0 : anc_m * anc_m;
        TORCH_CHECK(total_q == anc_m * B, "ancestor_mask width must be the uniform per-sequence query width");
    }
    TORCH_CHECK(num_splits >= 1, "num_splits >= 1");
    TORCH_CHECK(kv_lo >= 0 && kv_lo % TN == 0 && (kv_hi <= 0 || (kv_hi % TN == 0 && kv_hi > kv_lo)),
                "a bounded walk's piece is [kv_lo, kv_hi) in whole ", TN, "-key tiles (kv_hi <= 0: to the end)");
    TORCH_CHECK(carry >= 0 && carry <= 2, "carry is 0, 1 or 2");
    if (carry) {
        TORCH_CHECK(num_splits == 1 && !sink.has_value() && !lse.has_value(), "a carried walk is unsplit, takes no sink and emits no lse_out");
        TORCH_CHECK(lse_accum.has_value() && lse_accum->dtype() == torch::kFloat32 && lse_accum->is_contiguous() && lse_accum->numel() == (int64_t)total_q * Hq, "a carried walk needs lse_accum (total_q, Hq) fp32 contiguous");
    }
    if (num_splits > 1) {
        TORCH_CHECK(o_accum.has_value() && lse_accum.has_value(), "num_splits > 1 needs o_accum and lse_accum");
        TORCH_CHECK(o_accum->dtype() == torch::kFloat32 && o_accum->is_contiguous() && o_accum->dim() == 4 && o_accum->size(0) == num_splits && o_accum->size(1) == total_q && o_accum->size(2) == Hq && o_accum->size(3) == D, "o_accum must be (S, total_q, Hq, D) fp32 contiguous");
        TORCH_CHECK(lse_accum->dtype() == torch::kFloat32 && lse_accum->is_contiguous() && lse_accum->numel() == (int64_t)num_splits * total_q * Hq, "lse_accum must be (S, total_q, Hq) fp32 contiguous");
        TORCH_CHECK(!lse.has_value(), "num_splits > 1 does not emit lse_out (the combine owns the merged LSE)");
    }
    const int rows = total_q * Hq;
    if (rows == 0) return;
    cudaStream_t stream = at::cuda::getCurrentCUDAStream();
    constexpr float LOG2E = 1.4426950408889634f;
    const float scale_log2e = (float)softmax_scale * LOG2E;
    // NI8_PREDEC scratch, handed in by the host from an arena reserved at boot
    // (predec_scratch.py): rows for every key a sequence can hold, from HOST
    // bounds only, so no device sync and graph-capture safe. Carved as K
    // rows, V rows, K norms, V norms.
    // A fresh-quantized build packs its rows like K: total_k rows per head.
    // s8 fresh diagonal: the pre-decode kernel also quantises the hybrid
    // chunk, which follows the cached prefix in the scratch and need not be
    // addressable by the block table, so its rows widen the per-sequence bound
    // (predec_walk_keys' fresh_rows). Without them the mainloop's last tiles
    // read rows nothing wrote.
    const bool pd_fresh = !fresh_build && m.predec && has_fresh && fresh_s8;
    int64_t pd_keys = (int64_t)block_table.size(1) * kv_cache.size(1);
    if (pd_fresh) pd_keys += fresh_k->size(0);
    if (fresh_build) pd_keys = max_seqlen_k_bound;
    if (max_seqlen_k_bound > 0) pd_keys = std::min<int64_t>(pd_keys, max_seqlen_k_bound);
    // A piece of a bounded walk holds only its own keys.
    pd_keys -= kv_lo;
    if (kv_hi > 0) pd_keys = std::min<int64_t>(pd_keys, kv_hi - kv_lo);
    pd_keys = std::max<int64_t>(pd_keys, 1);
    // A block-sparse call packs its selected blocks, at most every block of the longest sequence.
    const int64_t sp_nb = m.sparse ? (std::max<int64_t>(max_seqlen_k_bound, 1) + sp_bs - 1) / std::max<int64_t>(sp_bs, 1) : 0;
    if (m.sparse && m.predec) pd_keys = sp_nb * sp_bs;
    // NI8_VT (the codec pre-decoded build): V is (sequence, KV head)-major in
    // 32-key slabs, so every region is carved for whole 64-key tiles per head;
    // rows past pd_keys are that tile padding (predec_scratch.predec_tile_keys).
    const bool vt = m.predec && !fresh_build && !m.sparse;
    const int64_t pd_vpad = vt ? (pd_keys + 63) / 64 * 64 : 0;
    const int64_t pd_rows = fresh_build ? fresh_k->size(0) * num_kv_heads
                                        : (int64_t)B * (vt ? pd_vpad : pd_keys) * num_kv_heads;
    // Per row: s8 K and V, the K scale and the V scale; a fresh build also
    // carries the V scale's reciprocal (pd_iv).
    const int64_t pd_bytes = fresh_build ? pd_rows * (2 * D + 12) : pd_rows * (2 * D + 8);
    uint8_t* pd_base = nullptr;
    if (m.predec) {
        TORCH_CHECK(pd_scratch.has_value() && pd_scratch->dtype() == torch::kUInt8 && pd_scratch->is_contiguous() &&
                        pd_scratch->numel() >= pd_bytes &&
                        reinterpret_cast<uintptr_t>(pd_scratch->data_ptr()) % 16 == 0,
                    "the pre-decoded build needs a 16-byte-aligned uint8 scratch of ", pd_bytes, " bytes");
        pd_base = pd_scratch->data_ptr<uint8_t>();
    }
    // phases: which of this call's launches run -- 1 the Q quantiser, 2 the
    // pre-decode, 4 the mainloop. The quantiser initialises the scratch the
    // later launches of this call accumulate into (Ni8Init), so it runs first.
    Ni8HostInit init{};
    if (v.sm_count.load(std::memory_order_relaxed) == 0) {
        int sms = 0;
        cudaDeviceGetAttribute(&sms, cudaDevAttrMultiProcessorCount, q.get_device());
        v.sm_count.store(sms, std::memory_order_relaxed);
    }
    // Pooled splits (ni8_pool_build): num_splits is the arena's partial count
    // and pool_splits the CTAs per slot; the vmax pre-pass writes the pool's
    // map in a block of its own, hidden behind its walk. A launch the pool does
    // not describe (a window, a fresh chunk, a walk piece, a one-sequence or
    // composed grid, no quantiser, no vmax pre-pass) takes pool_splits per
    // sequence instead, inside the same arena: the partials it leaves
    // unwritten keep their -inf marker. A build with no pre-pass walks at most
    // VERIFY_TILE_MAX_K keys, where nothing would hide the map's warp.
    const bool vmax_runs = need_vmax && !m.predec;
    int pool_s = 0;
    torch::Tensor pool_map;
    if (pool_splits > 0) {
        TORCH_CHECK(num_splits > 1 && pool_splits <= num_splits, "pool_splits ", pool_splits, " needs an arena of at least as many partials, got ", num_splits);
        pool_s = (int)pool_splits;
        if (max_seqlen_k_bound > 0)
            pool_s = (int)std::max<int64_t>(1, std::min<int64_t>(pool_s, (std::max<int64_t>(max_seqlen_k_bound, 1) + TN - 1) / TN));
        const bool poolable = !m.seqgrid && !m.pair && mb_part == 0 && !has_fresh && window_left < 0 &&
                              window_right < 0 && kv_lo == 0 && kv_hi <= 0 && !carry && need_qscratch && (phases & 1) &&
                              !fresh_build && vmax_runs;
        if (poolable) {
            const int slots = (int)(((int64_t)total_q * G + TM - 1) / TM) + B - 1;
            pool_map = torch::empty({(int64_t)slots * pool_s * 4}, cu_q.options().dtype(torch::kInt32));
            if (v.resident.load(std::memory_order_relaxed) == 0)
                v.resident.store(std::max(1, ctas_per_sm(v, q.get_device())), std::memory_order_relaxed);
            init.pool_map = pool_map.data_ptr<int>();
            init.pool_items = slots * pool_s;
            init.pool = pool_s;
            init.pool_wave = std::max(1, v.sm_count.load() * v.resident.load(std::memory_order_relaxed) / (int)num_kv_heads);
            init.num_splits = (int)num_splits;
            init.cu_q = cu_q.data_ptr<int>();
            init.cu_k = cu_k.data_ptr<int>();
            init.num_seqs = B;
            init.gqa = G;
            init.causal = causal ? 1 : 0;
        }
    }
    Ni8HostInit pool_init{};
    if (init.pool_map) {
        pool_init.pool_map = init.pool_map;
        pool_init.pool_items = init.pool_items;
        pool_init.pool = init.pool;
        pool_init.pool_wave = init.pool_wave;
        pool_init.num_splits = init.num_splits;
        pool_init.cu_q = init.cu_q;
        pool_init.cu_k = init.cu_k;
        pool_init.num_seqs = init.num_seqs;
        pool_init.gqa = init.gqa;
        pool_init.causal = init.causal;
        init.pool_map = nullptr;
    }
    if (need_qscratch && (phases & 1) && !fresh_build) {  // a fresh build quantises Q in its pre-pass
        if (need_vmax) {
            init.vmax = vmax.data_ptr<float>();
            init.n_vmax = B * (int)num_kv_heads;
        }
        if ((num_splits > 1 || carry) && lse_accum.has_value()) {
            init.lse = lse_accum->data_ptr<float>();
            init.n_lse = lse_accum->numel();
        }
        const int threads = 256;
        const int ring_blocks = (m.ring_idx && !m.vmax_ring_idx) ? (int)((B * ring_w + threads - 1) / threads) : 0;
        const int blocks = (rows + threads / 32 - 1) / (threads / 32) + ring_blocks;
        launch(v, kNi8QuantizeQ, dim3(blocks), dim3(threads), 0, stream, (const void*)q.data_ptr(),
               q_i8.data_ptr<int8_t>(), q_scale.data_ptr<float>(), rows, scale_log2e, ring_prm, init);
    }
    // Block-sparse: the blocks any token selected, per sequence. They bound the vmax walk of the
    // in-loop build and pack the pre-decoded build's rows.
    torch::Tensor sp_ubits;
    const int sp_nbw = (int)((sp_nb + 31) / 32);
    if (m.sparse && sp_ids.has_value() && (phases & 6)) {
        TORCH_CHECK(sp_ids->is_cuda() && sp_ids->dtype() == torch::kInt32 && sp_ids->dim() == 2 && sp_ids->stride(1) == 1 && sp_ids->size(0) >= total_q,
                    "sp_ids must be (total_q, k) int32 cuda with unit column stride, one row per q row");
        sp_ubits = torch::zeros({(int64_t)B * sp_nbw}, cu_q.options().dtype(torch::kInt32));
        const size_t msmem = (size_t)sp_nbw * 4;
        if (msmem > 48 * 1024) {
            static thread_local const void* last_k = nullptr;
            static thread_local int last_s = 0;
            static thread_local int last_d = -1;
            int d = 0;
            cudaGetDevice(&d);
            if (last_k != v.k.k[kNi8SparseMark] || last_s < (int)msmem || last_d != d) {
                if (cudaFuncSetAttribute(v.k.k[kNi8SparseMark], cudaFuncAttributeMaxDynamicSharedMemorySize, (int)msmem) == cudaSuccess) {
                    last_k = v.k.k[kNi8SparseMark];
                    last_s = (int)msmem;
                    last_d = d;
                }
            }
        }
        launch(v, kNi8SparseMark, dim3((unsigned)std::max<int64_t>(1, (total_q + 7) / 8)), dim3(256), msmem, stream,
               (const int*)sp_ids->data_ptr<int>(), (int)sp_ids->size(1), (long long)sp_ids->stride(0),
               (const int*)cu_q.data_ptr<int>(), (const int*)cu_k.data_ptr<int>(), B, (int)sp_bs, sp_nbw,
               reinterpret_cast<uint32_t*>(sp_ubits.data_ptr<int>()));
    }
    if (vmax_runs) {
        // z slices sized to the host-known key bound (the block table's
        // width): enough chains in flight to hide the page -> norm latency.
        const int64_t k_bound = (int64_t)block_table.size(1) * kv_cache.size(1);
        const unsigned zslices = (unsigned)std::min<int64_t>(128, std::max<int64_t>(1, (k_bound + 1023) / 1024));
        launch(v, kNi8Vmax, dim3((unsigned)B + (pool_init.pool_map ? 1u : 0u), (unsigned)num_kv_heads, zslices), dim3(256), 0, stream,
               (const uint8_t*)kv_cache.data_ptr<uint8_t>(), (const int*)block_table.data_ptr<int>(),
               (const int*)cu_k.data_ptr<int>(), (const int*)cu_q.data_ptr<int>(),
               (const int*)(has_fresh ? cached_len->data_ptr<int>() : nullptr), has_fresh ? 1 : 0,
               (int)num_kv_heads, (int)kv_cache.size(1), (int)block_table.stride(0),
               (long long)page_stride, (int)v_norm_off, (int)code_stride, norm_pull,
               vmax.data_ptr<float>(), ring_prm, (int)window_left, pool_init,
               sp_ubits.defined() ? reinterpret_cast<const uint32_t*>(sp_ubits.data_ptr<int>()) : nullptr,
               sp_nbw, (int)std::max<int64_t>(sp_bs, 1));
    }
    Ni8HostParams prm{};
    prm.q_bf16 = q.data_ptr();
    prm.q_i8 = need_qscratch ? q_i8.data_ptr<int8_t>() : nullptr;
    prm.q_scale = need_qscratch ? q_scale.data_ptr<float>() : nullptr;
    prm.kv = fresh_build ? nullptr : kv_cache.data_ptr<uint8_t>();
    prm.block_table = fresh_build ? nullptr : block_table.data_ptr<int>();
    prm.cu_q = cu_q.data_ptr<int>();
    prm.cu_k = cu_k.data_ptr<int>();
    prm.k_lut = reinterpret_cast<const uint8_t*>(k_lut.data_ptr());
    prm.v_lut = reinterpret_cast<const uint8_t*>(v_lut.data_ptr());
    prm.k_tab = (m.prmt_k || m.rq_k || fresh_build) ? reinterpret_cast<const uint32_t*>(k_tab.data_ptr()) : nullptr;
    prm.v_tab = (m.prmt_v || m.rq_v || fresh_build) ? reinterpret_cast<const uint32_t*>(v_tab.data_ptr()) : nullptr;
    prm.vmax = need_vmax ? vmax.data_ptr<float>() : nullptr;
    prm.fresh_k = has_fresh ? fresh_k->data_ptr() : nullptr;
    prm.fresh_v = has_fresh ? fresh_v->data_ptr() : nullptr;
    prm.cached_len = has_fresh && !fresh_build ? cached_len->data_ptr<int>() : nullptr;
    prm.fresh_off = has_fresh && !fresh_build ? fresh_off->data_ptr<int>() : nullptr;
    prm.total_fresh = has_fresh ? (int)fresh_k->size(0) : 0;
    // The fresh-quantized mainloop walks every key as a pre-decoded tile.
    prm.has_fresh = has_fresh && !fresh_build ? 1 : 0;
    prm.out = out.data_ptr();
    prm.out_tok_stride = out.stride(0);
    prm.q_tok = q.stride(0);
    prm.kv_tok = fresh_build ? fresh_k->stride(0) : 0;
    prm.norm_q = norm_q.has_value() ? norm_q->data_ptr<float>() : nullptr;
    prm.norm_k = norm_k.has_value() ? norm_k->data_ptr<float>() : nullptr;
    prm.norm_eps = (float)norm_eps;
    prm.rope_cos = rope_cos.has_value() ? rope_cos->data_ptr<float>() : nullptr;
    prm.rope_sin = rope_sin.has_value() ? rope_sin->data_ptr<float>() : nullptr;
    prm.rope_tok = rope_cos.has_value() ? rope_cos->stride(0) : 0;
    prm.rope_pair = rope_cos.has_value() && rope_cos->size(1) == D / 2 ? 1 : 0;
    prm.lse = lse.has_value() ? lse->data_ptr<float>() : nullptr;
    prm.num_q_heads = Hq;
    prm.num_kv_heads = (int)num_kv_heads;
    prm.gqa = G;
    prm.page_size = fresh_build ? 1 : (int)kv_cache.size(1);
    prm.bt_row_stride = fresh_build ? 0 : (int)block_table.stride(0);
    prm.total_bytes = kv_row_stride;
    prm.page_stride = page_stride;
    prm.k_packed_off = (int)k_packed_off;
    prm.v_packed_off = (int)v_packed_off;
    prm.k_norm_off = (int)k_norm_off;
    prm.v_norm_off = (int)v_norm_off;
    prm.code_stride = (int)code_stride;
    prm.norm_pull = norm_pull;
    prm.causal = causal ? 1 : 0;
    prm.wsl = (int)window_left;
    prm.wsr = (int)window_right;
    prm.sink = sink.has_value() ? sink->data_ptr<float>() : nullptr;
    prm.ancestor = ancestor_mask.has_value() ? ancestor_mask->data_ptr<int>() : nullptr;
    prm.ancestor_m = anc_m;
    prm.ancestor_seq_stride = anc_seq_stride;
    prm.num_splits = (int)num_splits;
    prm.o_accum = num_splits > 1 ? o_accum->data_ptr<float>() : nullptr;
    prm.lse_accum = (num_splits > 1 || carry) ? lse_accum->data_ptr<float>() : nullptr;
    prm.kv_lo = (int)kv_lo;
    prm.kv_hi = (int)std::max<int64_t>(kv_hi, 0);
    prm.carry = (int)carry;
    prm.q_rows_total = rows;
    prm.prof = prof.has_value() ? reinterpret_cast<unsigned long long*>(prof->data_ptr()) : nullptr;
    prm.tile_counter = tile_counter.has_value() ? tile_counter->data_ptr<int>() : nullptr;
    prm.k_unit = (float)k_unit;
    prm.v_unit = (float)v_unit;
    prm.scale_log2e = scale_log2e;
    prm.pd_k = m.predec ? reinterpret_cast<const int8_t*>(pd_base) : nullptr;
    prm.pd_v = m.predec ? reinterpret_cast<const int8_t*>(pd_base + pd_rows * D) : nullptr;
    prm.pd_kn = m.predec ? reinterpret_cast<const float*>(pd_base + 2 * pd_rows * D) : nullptr;
    prm.pd_vn = m.predec ? reinterpret_cast<const float*>(pd_base + 2 * pd_rows * D + 4 * pd_rows) : nullptr;
    prm.pd_keys = (int)pd_keys;
    prm.pd_vpad = (int)pd_vpad;
    prm.ring_q = ring_prm.ring_q;
    prm.ring_s = ring_prm.ring_s;
    prm.ring_tag = ring_prm.ring_tag;
    prm.ring_w = ring_prm.ring_w;
    prm.ring_entries = ring_prm.ring_entries;
    prm.ring_idx = ring_prm.ring_idx;
    prm.alibi_slopes = m.alibi ? alibi_slopes->data_ptr<float>() : nullptr;
    prm.softcap_l2 = m.softcap ? (float)softcap * LOG2E : 0.f;
    prm.inv_softcap_l2 = m.softcap ? 1.f / prm.softcap_l2 : 0.f;
    prm.pd_iv = fresh_build ? reinterpret_cast<const float*>(pd_base + 2 * pd_rows * D + 8 * pd_rows) : nullptr;
    // s8 fresh diagonal: the pre-decode kernel reads the hybrid chunk (it
    // keeps has_fresh), and the mainloop walks every key as a codec tile.
    prm.pd_fresh = pd_fresh ? 1 : 0;
    prm.rel_r = m.relbias ? rel_r->data_ptr<float>() : nullptr;
    prm.rel_p = m.relbias == 1 || m.relbias == 3 ? rel_p->data_ptr<float>() : nullptr;
    prm.rel_e = m.relbias == 1 || m.relbias == 3 ? (int)rel_p->size(1) : m.relbias == 2 ? (int)rel_r->size(2) : 0;
    {
        const int64_t pd_bytes_16 = (pd_bytes + 15) & ~int64_t(15);
        const int64_t rel_pt_bytes = (m.predec && m.relbias == 3 && prm.rel_e > 0) ? (int64_t)prm.rel_e * 32 : 0;
        prm.rel_pt = (rel_pt_bytes > 0 && pd_scratch.has_value() && pd_scratch->numel() >= pd_bytes_16 + rel_pt_bytes)
                         ? reinterpret_cast<const uint32_t*>(pd_base + pd_bytes_16)
                         : nullptr;
    }
    auto launch_predecode = [&]() {
        // z slices sized like the vmax pass. A fresh build's pass reads bf16
        // rows at full bandwidth only with the SMs filled, so its slices come
        // from the grid instead: about one wave of 8 blocks per SM, never
        // fewer keys per slice than one block pass (256 threads / (D / 32)).
        unsigned zslices = (unsigned)std::min<int64_t>(128, std::max<int64_t>(1, (pd_keys + 255) / 256));
        if (fresh_build) {
            if (v.sm_count.load(std::memory_order_relaxed) == 0) {
                int sms = 0;
                cudaDeviceGetAttribute(&sms, cudaDevAttrMultiProcessorCount, q.get_device());
                v.sm_count.store(sms, std::memory_order_relaxed);
            }
            const int64_t kpb = 256 / (D / 32);
            const int64_t want = (8 * (int64_t)v.sm_count.load() + (int64_t)B * num_kv_heads - 1) / ((int64_t)B * num_kv_heads);
            zslices = (unsigned)std::min<int64_t>({std::max<int64_t>(want, 1), (pd_keys + kpb - 1) / kpb, 128});
            prm.pd_z = (int)zslices;
        }
        // A fresh build's Q rows ride in the same launch: x past the sequences,
        // 8 rows (warps) per block over the (Hkv, z) plane.
        unsigned qx = 0;
        if (fresh_build && (phases & 1)) {
            const int64_t plane = (int64_t)num_kv_heads * zslices * 8;
            qx = (unsigned)((rows + plane - 1) / plane);
        }
        prm.num_seqs = B;
        launch(v, kNi8Predecode, dim3((unsigned)B + qx, (unsigned)num_kv_heads, zslices), dim3(256), 0,
               stream, prm);
    };
    if (m.predec && (phases & 2) && !m.sparse) launch_predecode();
    if (pd_fresh) prm.has_fresh = 0;
    TORCH_CHECK(!(m.codec_only && prm.has_fresh),
                "a NI8_CODEC_ONLY=1 build cannot run the bf16 fresh phase (has_fresh=1); "
                "use fresh_s8=true with NI8_PREDEC=1 or a codec_only=0 build");
    // Sync-free grid bound: it reads tensor SHAPES only, so the grid is fixed
    // at graph capture (tests/kernels/test_int8_prefill_grid_bound.py).
    prm.num_m_blocks = (int)(((int64_t)total_q * G + TM - 1) / TM) + (m.seqgrid ? 0 : B - 1);
    // A split whose slice starts past the longest possible key walk is empty:
    // the grid covers only the splits the host's key bound can reach.
    prm.splits_launch = (int)num_splits;
    if (num_splits > 1 && max_seqlen_k_bound > 0) {
        const int64_t span = (kv_hi > 0 ? std::min<int64_t>(kv_hi, max_seqlen_k_bound) : max_seqlen_k_bound) - kv_lo;
        int64_t tiles_max = (std::max<int64_t>(span, 1) + TN - 1) / TN;
        if (prm.has_fresh && !pd_fresh && kv_hi <= 0)
            tiles_max += (std::min<int64_t>(total_q, max_seqlen_k_bound) + TNF - 1) / TNF + 1;
        prm.splits_launch = (int)std::max<int64_t>(1, std::min<int64_t>(num_splits, tiles_max));
    }
    // One part of a grid composed of two launches (``mb_part``, the wave
    // planner in turbo_attn_int8.py): m-blocks are handed out longest first
    // (mb = num_m_blocks - 1 - fm), so +F runs the F longest m-blocks and -F
    // every other one, as a grid of num_m_blocks - F. The coordinates are the
    // whole grid's, so a row's arithmetic is the one-launch build's. One
    // sequence only, where num_m_blocks is that sequence's own block count.
    if (mb_part != 0) {
        TORCH_CHECK(B == 1 && !m.persist && !m.pair, "an m-block part is a one-sequence, non-persistent launch");
        const int f = (int)std::min<int64_t>(std::abs(mb_part), prm.num_m_blocks);
        TORCH_CHECK(f > 0 && f < prm.num_m_blocks, "m-block part ", mb_part, " outside a grid of ", prm.num_m_blocks);
        if (mb_part < 0) prm.num_m_blocks -= f;
    }
    const int mb_launch = mb_part > 0 ? (int)std::min<int64_t>(mb_part, prm.num_m_blocks) : prm.num_m_blocks;
    if (pool_splits > 0) {
        if (!pool_map.defined()) prm.num_splits = (int)pool_splits;
        prm.splits_launch = std::min(prm.splits_launch, (int)pool_splits);
        TORCH_CHECK(!pool_map.defined() || prm.splits_launch == pool_s, "the pool's map and the grid disagree on splits per slot");
        prm.pool = pool_map.defined() ? pool_s : 0;
        prm.pool_map = pool_map.defined() ? pool_map.data_ptr<int>() : nullptr;
    }
    prm.sink_tok = sink.has_value() && sink->dim() == 2 ? 1 : 0;
    prm.n_items = mb_launch * prm.splits_launch * (int)num_kv_heads * (m.seqgrid ? B : 1);
    prm.num_seqs = B;
    dim3 grid(mb_launch * (unsigned)prm.splits_launch, (unsigned)num_kv_heads,
              m.seqgrid ? (unsigned)B : 1u);
    if (m.persist && !m.pair) grid = dim3((unsigned)std::min(prm.n_items, v.sm_count.load()), 1, 1);
    // Block-sparse walk: the per-m-block union lists of sp_ids, built on device ahead of the
    // mainloop. A slot's list holds at most its tokens' ids and at most the longest
    // sequence's blocks; the union bitmap of one sequence's blocks sits in shared memory.
    torch::Tensor sp_cnt, sp_idx, sp_mask, sp_kmask, sp_tfull, sp_cidx, sp_uoff, sp_upage, sp_ucnt;
    TORCH_CHECK(sp_ids.has_value() == (m.sparse != 0), m.sparse ? "a block-sparse build needs sp_ids" : "sp_ids needs a block-sparse build");
    if (m.sparse) {
        TORCH_CHECK(sp_ids->is_cuda() && sp_ids->dtype() == torch::kInt32 && sp_ids->dim() == 2 && sp_ids->stride(1) == 1 && sp_ids->size(0) >= total_q,
                    "sp_ids must be (total_q, k) int32 cuda with unit column stride, one row per q row");
        TORCH_CHECK(sp_bs >= 1, "sp_bs must be >= 1");
        TORCH_CHECK(!has_fresh && window_left < 0 && window_right < 0 && !ancestor_mask.has_value() && carry == 0 && kv_lo == 0 && kv_hi <= 0 && mb_part == 0 && pool_splits == 0,
                    "the block-sparse walk reads every key from the cache in one unwindowed, unpieced, unpooled launch");
        TORCH_CHECK(max_seqlen_k_bound > 0, "the block-sparse walk sizes its lists from max_seqlen_k_bound");
        const int G = prm.gqa;
        const int64_t k = sp_ids->size(1);
        const int64_t slots = (int64_t)total_q * G / TM + B + 1;
        const int64_t tok_max = (TM - 1) / G + 2;
        const int mw = (int)((tok_max + 31) / 32);
        const int64_t nb_max = sp_nb;
        const int64_t cap_raw = std::max<int64_t>(1, std::min<int64_t>(std::min<int64_t>(tok_max, total_q) * k, nb_max));
        // Even, so each slot's visibility words start 8-byte aligned (the mainloop reads key pairs).
        const int64_t cap = (cap_raw + 1) / 2 * 2;
        const size_t smem = (size_t)2 * ((nb_max + 31) / 32) * 4;
        static thread_local int cached_optin_dev = -1, cached_optin = 0;
        int dev = 0;
        cudaGetDevice(&dev);
        if (dev != cached_optin_dev) {
            cudaDeviceGetAttribute(&cached_optin, cudaDevAttrMaxSharedMemoryPerBlockOptin, dev);
            cached_optin_dev = dev;
        }
        const int optin = cached_optin;
        TORCH_CHECK(smem + 64 <= (size_t)optin, "the block-sparse union bitmap of ", nb_max, " blocks needs ", smem, " bytes of shared memory; the device allows ", optin);
        auto opt = cu_q.options().dtype(torch::kInt32);
        sp_cnt = torch::empty({slots}, opt);
        sp_idx = torch::empty({slots * cap}, opt);
        sp_mask = torch::empty({slots * cap * mw}, opt);
        sp_kmask = torch::empty({slots * cap * sp_bs * mw}, opt);
        const int tfw = (int)((cap * sp_bs / m.tn + 31) / 32 + 1);
        sp_tfull = torch::empty({slots * tfw}, opt);
        if (smem > 48 * 1024) {
            static thread_local const void* last_k = nullptr;
            static thread_local int last_s = 0;
            static thread_local int last_d = -1;
            if (last_k != v.k.k[kNi8SparseTiles] || last_s < (int)smem || last_d != dev) {
                if (cudaFuncSetAttribute(v.k.k[kNi8SparseTiles], cudaFuncAttributeMaxDynamicSharedMemorySize, (int)smem) == cudaSuccess) {
                    last_k = v.k.k[kNi8SparseTiles];
                    last_s = (int)smem;
                    last_d = dev;
                }
            }
        }
        // Pre-decoded: every block some token selected is decoded once, packed ascending per
        // sequence, before the lists that index the packed rows (sp_cidx) are built.
        const int nbw = sp_nbw;
        if (m.predec) {
            TORCH_CHECK((phases & 6) == 6, "a pre-decoded block-sparse call decodes and walks in one launch set");
            sp_uoff = torch::empty({(int64_t)B * nbw}, opt);
            sp_upage = torch::empty({(int64_t)B * nb_max}, opt);
            sp_ucnt = torch::empty({(int64_t)B}, opt);
            sp_cidx = torch::empty({slots * cap}, opt);
            launch(v, kNi8SparseScan, dim3((unsigned)B), dim3(256), 0, stream,
                   reinterpret_cast<const uint32_t*>(sp_ubits.data_ptr<int>()), (const int*)cu_k.data_ptr<int>(),
                   (int)sp_bs, nbw, (int)nb_max, sp_uoff.data_ptr<int>(), sp_upage.data_ptr<int>(), sp_ucnt.data_ptr<int>());
            prm.sp_upage = sp_upage.data_ptr<int>();
            prm.sp_ucnt = sp_ucnt.data_ptr<int>();
            prm.sp_ucap = (int)nb_max;
            prm.sp_bs = (int)sp_bs;
            launch_predecode();
            prm.sp_cidx = sp_cidx.data_ptr<int>();
        }
        const int page_size = (int)kv_cache.size(1);
        const bool sp_direct = !m.predec && page_size > 0 && (page_size & (page_size - 1)) == 0
                               && (page_size % (int)sp_bs) == 0
                               && (int64_t)kv_cache.size(0) * page_size < (1LL << 30);
        if (phases & 4)
            launch(v, kNi8SparseTiles, dim3((unsigned)slots), dim3(256), smem, stream,
                   (const int*)sp_ids->data_ptr<int>(), (int)k, (long long)sp_ids->stride(0),
                   (const int*)cu_q.data_ptr<int>(), (const int*)cu_k.data_ptr<int>(), B, G, (int)sp_bs,
                   (int)cap, mw, sp_cnt.data_ptr<int>(), sp_idx.data_ptr<int>(),
                   reinterpret_cast<uint32_t*>(sp_mask.data_ptr<int>()),
                   m.predec ? reinterpret_cast<const uint32_t*>(sp_ubits.data_ptr<int>()) : nullptr,
                   m.predec ? (const int*)sp_uoff.data_ptr<int>() : nullptr, nbw,
                   m.predec ? sp_cidx.data_ptr<int>() : nullptr, causal ? 1 : 0,
                   reinterpret_cast<uint32_t*>(sp_kmask.data_ptr<int>()),
                   reinterpret_cast<uint32_t*>(sp_tfull.data_ptr<int>()), tfw,
                   (const int*)block_table.data_ptr<int>(), (int)block_table.stride(0),
                   page_size, sp_direct ? 1 : 0);
        prm.sp_cnt = sp_cnt.data_ptr<int>();
        prm.sp_idx = sp_idx.data_ptr<int>();
        prm.sp_kmask = reinterpret_cast<const uint32_t*>(sp_kmask.data_ptr<int>());
        prm.sp_tfull = reinterpret_cast<const uint32_t*>(sp_tfull.data_ptr<int>());
        prm.sp_tfw = tfw;
        prm.sp_cap = (int)cap;
        prm.sp_bs = (int)sp_bs;
        prm.sp_mw = mw;
        prm.sp_direct = sp_direct ? 1 : 0;
    }
    const int role = m.pair ? kNi8PrefillPair : kNi8Prefill;
    if (m.pair)
        TORCH_CHECK(!has_fresh && num_splits == 1 && causal && window_left < 0 && window_right < 0 && !sink.has_value() && !ancestor_mask.has_value(), "pair prototype: codec-only causal launch");
    if (!v.attr_set.load(std::memory_order_acquire)) {
        cudaFuncSetAttribute(v.k.k[role], cudaFuncAttributeMaxDynamicSharedMemorySize, m.smem_bytes);
        v.attr_set.store(true, std::memory_order_release);
    }
    if (m.pair || (phases & 4)) launch(v, role, grid, dim3(m.nthreads), m.smem_bytes, stream, prm);
    cudaError_t err = cudaGetLastError();
    TORCH_CHECK(err == cudaSuccess, "ni8_prefill_kernel launch failed: ", cudaGetErrorString(err));
}

// Resident mainloop CTAs per SM on ``device``: the occupancy calculator over
// the build's own kernel, block size and dynamic shared memory. The wave
// planner prices a grid in waves of sm_count * this (turbo_attn_int8.py).
inline int ctas_per_sm(const Variant& v, int device)
{
    const int role = v.m.pair ? kNi8PrefillPair : kNi8Prefill;
    const void* kern = v.k.k[role];
    struct OccEntry {
        int device;
        const void* kern;
        int nthreads;
        int smem;
        int n;
    };
    static thread_local OccEntry cache[32] = {};
    const size_t h = ((reinterpret_cast<uintptr_t>(kern) >> 4) ^ (size_t)v.m.smem_bytes ^ ((size_t)device << 3)) & 31u;
    OccEntry& e = cache[h];
    if (e.kern == kern && e.device == device && e.nthreads == v.m.nthreads && e.smem == v.m.smem_bytes) {
        return e.n;
    }
    int prev = -1;
    cudaGetDevice(&prev);
    if (prev != device) cudaSetDevice(device);
    if (!v.attr_set.load(std::memory_order_acquire)) {
        cudaFuncSetAttribute(kern, cudaFuncAttributeMaxDynamicSharedMemorySize, v.m.smem_bytes);
        v.attr_set.store(true, std::memory_order_release);
    }
    int n = 0;
    cudaError_t err = cudaOccupancyMaxActiveBlocksPerMultiprocessor(&n, kern, v.m.nthreads, v.m.smem_bytes);
    if (prev != device) cudaSetDevice(prev);
    TORCH_CHECK(err == cudaSuccess, "ni8 prefill occupancy query failed: ", cudaGetErrorString(err));
    e = {device, kern, v.m.nthreads, v.m.smem_bytes, n};
    return n;
}

}  // namespace ni8_host
