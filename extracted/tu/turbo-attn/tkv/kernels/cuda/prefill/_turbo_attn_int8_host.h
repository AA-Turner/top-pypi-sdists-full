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
#include <vector>

#include "_prefill_emit.h"
#include "_turbo_attn_int8_meta.h"
#include "_tkv_pdl_launch.h"
#include "_tkv_smem.h"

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
    // Dynamic shared memory each other kernel has been allowed.
    mutable std::atomic<int> allowed[kNi8RoleCount] = {};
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

// Every cache address is base + page * page_stride + slot * row_stride +
// offset: a smart-mix layer's cache is a byte-range view of the shared
// composite row, whose row stride is the composite width, and a layer of a
// page-major pool is one block of each page, whose page stride is the whole
// page (turbo_attn_int8.kv_cache_layout_reason states the same contract).
inline void cache_params(Ni8HostParams& f, const torch::Tensor& kv, int64_t num_kv_heads,
                         int64_t k_packed_off, int64_t v_packed_off, int64_t k_norm_off,
                         int64_t v_norm_off)
{
    TORCH_CHECK(kv.dim() == 3 && kv.dtype() == torch::kUInt8 && kv.is_cuda(), "kv_cache must be (NB, BS, slot_bytes) uint8 cuda");
    const int64_t row_stride = kv_row_stride_of(kv);
    TORCH_CHECK(row_stride > 0, "kv_cache layout is not (page, slot, byte) addressable: strides ", kv.strides(), " for sizes ", kv.sizes());
    // Page-tail slots: the norm offsets are from the page base, past every
    // code row; each key's norms are norm_stride bytes of the page's tail.
    const bool page_tail = k_norm_off >= kv.size(2);
    TORCH_CHECK(!page_tail || row_stride == kv.size(2), "a page-tail slot layout needs the layer's own cache tensor");
    const int64_t norm_stride = page_tail ? v_norm_off - k_norm_off + (num_kv_heads * 2 + 3) / 4 * 4 : 0;
    const int64_t code_stride = row_stride - norm_stride, page_stride = kv_page_stride_of(kv, row_stride);
    TORCH_CHECK(code_stride % 16 == 0 && page_stride % 16 == 0 && reinterpret_cast<uintptr_t>(kv.data_ptr()) % 16 == 0 && v_packed_off % 16 == 0, "slot row stride, page stride, slot start and V section must be 16-byte aligned");
    f.page_size = (int)kv.size(1);
    f.total_bytes = row_stride;
    f.page_stride = page_stride;
    f.k_packed_off = (int)k_packed_off;
    f.v_packed_off = (int)v_packed_off;
    f.k_norm_off = (int)k_norm_off;
    f.v_norm_off = (int)v_norm_off;
    f.code_stride = (int)code_stride;
    f.norm_pull = page_tail ? (int)(code_stride - norm_stride) : 0;
}

// The decode tables a build over a codec cache reads.
inline void check_tables(const Ni8Meta& m, const torch::Tensor& k_lut, const torch::Tensor& v_lut,
                         const torch::Tensor& k_tab, const torch::Tensor& v_tab)
{
    if (!m.prmt_k) TORCH_CHECK(k_lut.numel() == m.ent_k && k_lut.element_size() == m.lut_elem_k && k_lut.is_contiguous(), "k_lut must be ", m.ent_k, " entries of ", m.lut_elem_k, " bytes for bit width ", m.bwk);
    if (!m.prmt_v) TORCH_CHECK(v_lut.numel() == m.ent_v && v_lut.element_size() == m.lut_elem_v && v_lut.is_contiguous(), "v_lut must be ", m.ent_v, " entries of ", m.lut_elem_v, " bytes for bit width ", m.bwv);
    if (m.prmt_k) TORCH_CHECK(k_tab.dtype() == torch::kInt32 && k_tab.numel() == 8 && k_tab.is_contiguous(), "k_tab must be 8 x int32 (two 16-byte 1-D tables)");
    if (m.prmt_v) TORCH_CHECK(v_tab.dtype() == torch::kInt32 && v_tab.numel() == 8 && v_tab.is_contiguous(), "v_tab must be 8 x int32 (two 16-byte 1-D tables)");
    if (m.rq_k) TORCH_CHECK(k_tab.dtype() == torch::kFloat32 && k_tab.numel() == m.ent_k && k_tab.is_contiguous(), "k_tab must be ", m.ent_k, " fp32 cell values (row-requantized side, bit width ", m.bwk, ")");
    if (m.rq_v) TORCH_CHECK(v_tab.dtype() == torch::kFloat32 && v_tab.numel() == m.ent_v && v_tab.is_contiguous(), "v_tab must be ", m.ent_v, " fp32 cell values (row-requantized side, bit width ", m.bwv, ")");
}

// Scales and units of the scores. `softcap` 0: none.
inline void score_params(Ni8HostParams& f, double softmax_scale, double softcap, double k_unit,
                         double v_unit)
{
    constexpr float LOG2E = 1.4426950408889634f;
    f.k_unit = (float)k_unit;
    f.v_unit = (float)v_unit;
    f.scale_log2e = (float)softmax_scale * LOG2E;
    f.softcap_l2 = softcap > 0.0 ? (float)softcap * LOG2E : 0.f;
    f.inv_softcap_l2 = softcap > 0.0 ? 1.f / f.softcap_l2 : 0.f;
}

// The recent ring's rows, scales and tags. Its geometry is the decode kernel's
// (tkv.kernels.loaders.ring.RingLayer).
inline void ring_params(Ni8HostParams& f, const Ni8Meta& m, const c10::optional<torch::Tensor>& ring_q,
                        const c10::optional<torch::Tensor>& ring_s,
                        const c10::optional<torch::Tensor>& ring_tag, int64_t ring_w,
                        int64_t ring_entries, int64_t num_kv_heads)
{
    const int64_t rrows = ring_entries;
    TORCH_CHECK(ring_w >= 1 && ring_entries > 0, "ring geometry out of range");
    TORCH_CHECK(ring_q->dtype() == torch::kInt8 && ring_q->is_contiguous() && ring_q->dim() == 4 && ring_q->size(0) == 2 && ring_q->size(1) == rrows && ring_q->size(2) == num_kv_heads && ring_q->size(3) == m.d && reinterpret_cast<uintptr_t>(ring_q->data_ptr()) % 16 == 0, "ring_q must be (2, rows, Hkv, D) s8 contiguous, 16-byte aligned");
    TORCH_CHECK(ring_s.has_value() && ring_s->dtype() == torch::kFloat32 && ring_s->is_contiguous() && ring_s->numel() == 2 * rrows * num_kv_heads, "ring_s must be (2, rows, Hkv) fp32 contiguous");
    TORCH_CHECK(ring_tag.has_value() && ring_tag->dtype() == torch::kInt32 && ring_tag->is_contiguous() && ring_tag->numel() >= rrows + m.ring_map, "ring_tag must be at least (rows + map,) int32 contiguous");
    f.ring_q = ring_q->data_ptr<int8_t>();
    f.ring_s = ring_s->data_ptr<float>();
    f.ring_tag = ring_tag->data_ptr<int>();
    f.ring_w = (int)ring_w;
    f.ring_entries = (int)ring_entries;
}

// Submits an emitted call on torch's stream, its card memory from torch.
struct TorchOut {
    struct Grid {
        unsigned x, y, z;
    };
    const Variant& v;
    cudaStream_t stream;
    torch::TensorOptions like;
    int device;
    std::vector<torch::Tensor> held;

    template <typename T>
    T* take(int64_t count, const char*)
    {
        static_assert(sizeof(T) == 4, "a call's buffers hold 32-bit words");
        held.push_back(torch::empty({count}, like.dtype(torch::kInt32)));
        return reinterpret_cast<T*>(held.back().data_ptr());
    }

    // The kernel's dynamic shared memory limit, raised to `smem` once.
    void allow(int role, size_t smem)
    {
        const bool mainloop = role == kNi8Prefill || role == kNi8PrefillPair;
        if (mainloop) {
            if (v.attr_set.load(std::memory_order_acquire)) return;
            cudaFuncSetAttribute(v.k.k[role], cudaFuncAttributeMaxDynamicSharedMemorySize, (int)smem);
            launched(role, smem);
            v.attr_set.store(true, std::memory_order_release);
            return;
        }
        if (!tkv_smem::needs_opt_in(v.k.k[role], smem)) return;
        std::atomic<int>& allowed = v.allowed[role];
        if (allowed.load(std::memory_order_acquire) >= (int)smem) return;
        int optin = 0;
        cudaDeviceGetAttribute(&optin, cudaDevAttrMaxSharedMemoryPerBlockOptin, device);
        const size_t needs = tkv_smem::block_bytes((size_t)tkv_smem::static_smem(v.k.k[role]), smem);
        TORCH_CHECK(needs <= (size_t)optin, ni8_emit::role_kernel(role), " needs ", needs,
                    " bytes of shared memory; the device allows ", optin);
        cudaFuncSetAttribute(v.k.k[role], cudaFuncAttributeMaxDynamicSharedMemorySize, (int)smem);
        launched(role, smem);
        allowed.store((int)smem, std::memory_order_release);
    }

    // Stops the call at the first launch that failed: the ones after it read what it did not write.
    void launched(int role, size_t smem) const
    {
        const cudaError_t err = cudaGetLastError();
        TORCH_CHECK(err == cudaSuccess, ni8_emit::role_kernel(role), " launch failed with ", smem,
                    " bytes of dynamic shared memory: ", cudaGetErrorString(err));
    }

    template <typename... A>
    void launch(int role, Grid g, Grid b, size_t smem, A... args)
    {
        allow(role, smem);
        ni8_host::launch(v, role, dim3(g.x, g.y, g.z), dim3(b.x, b.y, b.z), smem, stream, args...);
        launched(role, smem);
    }

    template <typename... A>
    void clear(int role, Grid g, Grid b, size_t smem, A... args)
    {
        tkv_launch::launch(v.k.k[role], v.stubs, v.checked[role], v.file.c_str(), role,
                           dim3(g.x, g.y, g.z), dim3(b.x, b.y, b.z), smem, stream, args...);
        launched(role, smem);
    }
};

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
    if (!fresh_build) {
        TORCH_CHECK(block_table.dtype() == torch::kInt32 && block_table.dim() == 2 && block_table.stride(1) == 1 &&
                        (block_table.size(0) <= 1 || block_table.stride(0) >= block_table.size(1)),
                    "block_table must be (B, pages) int32 with unit column stride");
    }
    TORCH_CHECK(cu_q.dtype() == torch::kInt32 && cu_k.dtype() == torch::kInt32, "cu_seqlens must be int32");
    if (!fresh_build) check_tables(m, k_lut, v_lut, k_tab, v_tab);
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
    TORCH_CHECK(ring_q.has_value() == (bool)m.ring, m.ring ? "the ring build needs the ring's rows" : "a ring was passed to a build without NI8_RING");
    Ni8HostParams ring_prm{};
    if (m.ring) {
        ring_params(ring_prm, m, ring_q, ring_s, ring_tag, ring_w, ring_entries, num_kv_heads);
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
    ni8_emit::Call c{};
    Ni8HostParams& f = c.fixed;
    f = ring_prm;
    if (!fresh_build)
        cache_params(f, kv_cache, num_kv_heads, k_packed_off, v_packed_off, k_norm_off, v_norm_off);
    else
        f.page_size = 1;
    score_params(f, softmax_scale, softcap, k_unit, v_unit);
    f.q_bf16 = q.data_ptr();
    f.q_i8 = need_qscratch ? q_i8.data_ptr<int8_t>() : nullptr;
    f.q_scale = need_qscratch ? q_scale.data_ptr<float>() : nullptr;
    f.kv = fresh_build ? nullptr : kv_cache.data_ptr<uint8_t>();
    f.block_table = fresh_build ? nullptr : block_table.data_ptr<int>();
    f.cu_q = cu_q.data_ptr<int>();
    f.cu_k = cu_k.data_ptr<int>();
    f.k_lut = reinterpret_cast<const uint8_t*>(k_lut.data_ptr());
    f.v_lut = reinterpret_cast<const uint8_t*>(v_lut.data_ptr());
    f.k_tab = (m.prmt_k || m.rq_k || fresh_build) ? reinterpret_cast<const uint32_t*>(k_tab.data_ptr()) : nullptr;
    f.v_tab = (m.prmt_v || m.rq_v || fresh_build) ? reinterpret_cast<const uint32_t*>(v_tab.data_ptr()) : nullptr;
    f.vmax = need_vmax ? vmax.data_ptr<float>() : nullptr;
    f.fresh_k = has_fresh ? fresh_k->data_ptr() : nullptr;
    f.fresh_v = has_fresh ? fresh_v->data_ptr() : nullptr;
    f.cached_len = has_fresh && !fresh_build ? cached_len->data_ptr<int>() : nullptr;
    f.fresh_off = has_fresh && !fresh_build ? fresh_off->data_ptr<int>() : nullptr;
    f.total_fresh = has_fresh ? (int)fresh_k->size(0) : 0;
    f.out = out.data_ptr();
    f.out_tok_stride = out.stride(0);
    f.q_tok = q.stride(0);
    f.kv_tok = fresh_build ? fresh_k->stride(0) : 0;
    f.norm_q = norm_q.has_value() ? norm_q->data_ptr<float>() : nullptr;
    f.norm_k = norm_k.has_value() ? norm_k->data_ptr<float>() : nullptr;
    f.norm_eps = (float)norm_eps;
    f.rope_cos = rope_cos.has_value() ? rope_cos->data_ptr<float>() : nullptr;
    f.rope_sin = rope_sin.has_value() ? rope_sin->data_ptr<float>() : nullptr;
    f.rope_tok = rope_cos.has_value() ? rope_cos->stride(0) : 0;
    f.rope_pair = rope_cos.has_value() && rope_cos->size(1) == D / 2 ? 1 : 0;
    f.lse = lse.has_value() ? lse->data_ptr<float>() : nullptr;
    f.num_q_heads = Hq;
    f.num_kv_heads = (int)num_kv_heads;
    f.gqa = G;
    f.bt_row_stride = fresh_build ? 0 : (int)block_table.stride(0);
    f.causal = causal ? 1 : 0;
    f.wsl = (int)window_left;
    f.wsr = (int)window_right;
    f.sink = sink.has_value() ? sink->data_ptr<float>() : nullptr;
    f.sink_tok = sink.has_value() && sink->dim() == 2 ? 1 : 0;
    f.ancestor = ancestor_mask.has_value() ? ancestor_mask->data_ptr<int>() : nullptr;
    f.ancestor_m = anc_m;
    f.ancestor_seq_stride = anc_seq_stride;
    f.o_accum = num_splits > 1 ? o_accum->data_ptr<float>() : nullptr;
    f.lse_accum = (num_splits > 1 || carry) ? lse_accum->data_ptr<float>() : nullptr;
    f.prof = prof.has_value() ? reinterpret_cast<unsigned long long*>(prof->data_ptr()) : nullptr;
    f.tile_counter = tile_counter.has_value() ? tile_counter->data_ptr<int>() : nullptr;
    f.alibi_slopes = m.alibi ? alibi_slopes->data_ptr<float>() : nullptr;
    f.rel_r = m.relbias ? rel_r->data_ptr<float>() : nullptr;
    f.rel_p = m.relbias == 1 || m.relbias == 3 ? rel_p->data_ptr<float>() : nullptr;
    f.rel_e = m.relbias == 1 || m.relbias == 3 ? (int)rel_p->size(1) : m.relbias == 2 ? (int)rel_r->size(2) : 0;

    c.total_q = total_q;
    c.num_seqs = B;
    c.table_pages = fresh_build ? 0 : block_table.size(1);
    c.cache_pages = fresh_build ? 0 : kv_cache.size(0);
    c.max_keys = max_seqlen_k_bound;
    c.fresh_rows = has_fresh ? fresh_k->size(0) : 0;
    c.fresh_s8 = fresh_s8;
    c.splits = num_splits;
    c.pool_splits = pool_splits;
    c.kv_lo = kv_lo;
    c.kv_hi = kv_hi;
    c.carry = carry;
    c.phases = phases;
    c.mb_part = mb_part;
    if (v.sm_count.load(std::memory_order_relaxed) == 0) {
        int sms = 0;
        cudaDeviceGetAttribute(&sms, cudaDevAttrMultiProcessorCount, q.get_device());
        v.sm_count.store(sms, std::memory_order_relaxed);
    }
    c.sms = v.sm_count.load(std::memory_order_relaxed);
    if (pool_splits > 0) {
        if (v.resident.load(std::memory_order_relaxed) == 0)
            v.resident.store(std::max(1, ctas_per_sm(v, q.get_device())), std::memory_order_relaxed);
        c.resident = v.resident.load(std::memory_order_relaxed);
    }
    if (m.predec) {
        TORCH_CHECK(pd_scratch.has_value() && pd_scratch->dtype() == torch::kUInt8 && pd_scratch->is_contiguous(),
                    "the pre-decoded build needs a contiguous uint8 scratch");
        c.key_scratch = pd_scratch->data_ptr<uint8_t>();
        c.key_scratch_bytes = pd_scratch->numel();
    }
    TORCH_CHECK(sp_ids.has_value() == (m.sparse != 0), m.sparse ? "a block-sparse build needs sp_ids" : "sp_ids needs a block-sparse build");
    if (m.sparse) {
        TORCH_CHECK(sp_ids->is_cuda() && sp_ids->dtype() == torch::kInt32 && sp_ids->dim() == 2 && sp_ids->stride(1) == 1 && sp_ids->size(0) >= total_q,
                    "sp_ids must be (total_q, k) int32 cuda with unit column stride, one row per q row");
        c.sparse_ids = sp_ids->data_ptr<int>();
        c.sparse_k = sp_ids->size(1);
        c.sparse_stride = sp_ids->stride(0);
        c.sparse_block = sp_bs;
    }
    TorchOut to{v, stream, cu_q.options(), q.get_device(), {}};
    const cudaError_t before = cudaGetLastError();
    TORCH_CHECK(before == cudaSuccess, "int8 prefill: a CUDA call before this one failed: ", cudaGetErrorString(before));
    ni8_emit::emit(m, c, to);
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
