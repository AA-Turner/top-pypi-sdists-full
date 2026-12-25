// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// The fused compress-store's launch pipeline: the checks and launches of
// fused_compress_store, oscar_pretransform_kv and oscar_rotate_compress, for
// any variant. It reads the variant's compile-time constants from CsMeta and
// launches its kernels by role through cudaLaunchKernel (_tkv_launch.h) on
// torch's current stream, so it compiles once per torch build
// (_cuda_compress_store_adapter.cpp); the in-process extension
// (_cuda_compress_store.cu) runs the same code over its own constants and
// host stubs. The decode family's twin is _turbo_attn_decode_host.h.
//
// Include after <torch/extension.h>. Everything is in namespace cs_host; no
// name here may collide with a macro of the compress-store translation unit.
#pragma once

#include <c10/cuda/CUDAStream.h>
#include <cuda_runtime_api.h>

#include <atomic>
#include <cstdint>
#include <string>
#include <tuple>
#include <utility>

#include "_cuda_compress_store_meta.h"
#include "_tkv_pdl_launch.h"

namespace cs_host {

// What a padded build's OSCAR entries answer (cuda_compress_store.py,
// _OSCAR_PAD_REFUSAL, which tests match).
inline const char* oscar_pad_refusal()
{
    return "the OSCAR rotation kernels are instantiated for a power-of-two head_dim only; "
           "this build serves a padded head dim";
}

// A variant as the pipeline sees it: its constants and its kernels.
struct Variant {
    CsMeta m{};
    CsKernels k{};
    // Kernels are host stubs (the in-process extension), not cudaKernel_t.
    bool stubs = false;
    mutable std::atomic<bool> checked[kCsRoleCount] = {};
    std::string file;
};

template <typename... A>
inline void launch(const Variant& v, int role, dim3 grid, dim3 block, size_t smem,
                   cudaStream_t stream, A... args)
{
    tkv_pdl::launch(v.k.k[role], v.stubs, v.checked[role], v.file.c_str(), role, grid, block,
                    smem, stream, args...);
}

// The launch's page size: the cache's dim 1 for page-tail slots, which only a
// layer's own (pages, page_size, TOTAL_BYTES) tensor holds.
inline int cache_page_size(const CsMeta& m, const torch::Tensor& kv_cache)
{
    if (!m.page_tail) return 1;
    TORCH_CHECK(kv_cache.dim() == 3 && kv_cache.size(2) == m.total_bytes
                    && kv_cache.stride(1) == m.total_bytes && kv_cache.size(1) % 16 == 0,
                "page-tail compress-store: kv_cache must be one layer's own "
                "(pages, page_size % 16 == 0, ", m.total_bytes, ") tensor");
    return (int)kv_cache.size(1);
}

// The launch's (page size, page stride) for the slot addressing
// (tkv_slot_rows): page-tail slots always address their page; row slots on
// abutting pages take (1, 0), the slot index alone; row slots of a page-major
// pool, whose pages hold every layer's block, take the cache's own.
inline std::pair<int, int64_t> cache_page_addr(const CsMeta& m, const torch::Tensor& kv_cache,
                                               int64_t slot_stride)
{
    const int ps = cache_page_size(m, kv_cache);
    const bool paged = kv_cache.dim() == 3 && kv_cache.size(0) > 1;
    const int64_t esz = kv_cache.element_size();
    if (m.page_tail) {
        return {ps, paged ? kv_cache.stride(0) * esz : (int64_t)ps * m.total_bytes};
    }
    if (!paged || kv_cache.stride(0) * esz == kv_cache.size(1) * slot_stride) return {ps, 0};
    TORCH_CHECK(kv_cache.stride(0) * esz >= kv_cache.size(1) * slot_stride,
                "compress-store: kv_cache pages overlap (strides ", kv_cache.strides(), ")");
    return {(int)kv_cache.size(1), kv_cache.stride(0) * esz};
}

// The prologue's inputs (CompressPrologue) as every entry takes them.
#define CS_PRE_PARAMS                                                                         \
    const c10::optional<torch::Tensor>& pre_k_raw, const c10::optional<torch::Tensor>& pre_v_raw, \
        const c10::optional<torch::Tensor>& pre_q_raw,                                        \
        const c10::optional<torch::Tensor>& pre_q_out,                                        \
        const c10::optional<torch::Tensor>& pre_q_norm_w,                                     \
        const c10::optional<torch::Tensor>& pre_k_norm_w, int64_t pre_norm_mode,              \
        double pre_eps, const c10::optional<torch::Tensor>& pre_positions,                    \
        const c10::optional<torch::Tensor>& pre_cos,                                          \
        const c10::optional<torch::Tensor>& pre_sin, int64_t pre_rot_dim,                     \
        const c10::optional<torch::Tensor>& pre_q_rot_scale
#define CS_PRE_ARGS                                                                         \
    pre_k_raw, pre_v_raw, pre_q_raw, pre_q_out, pre_q_norm_w, pre_k_norm_w, pre_norm_mode, \
        pre_eps, pre_positions, pre_cos, pre_sin, pre_rot_dim, pre_q_rot_scale

// The pre-transform prologue's launch arguments (TkvPreArgs) over `N`
// compressed rows; ``key`` and ``value`` are the bf16 rows it writes.
// k_raw stays null without a prologue.
inline CsHostPreArgs pre_args(const CsMeta& m, const torch::Tensor& key,
                              const torch::Tensor& value, int N, CS_PRE_PARAMS)
{
    const int HD = m.head_dim, H = m.num_kv_heads;
    CsHostPreArgs pre{};
    if (pre_k_raw.has_value()) {
        const torch::Tensor& kr = *pre_k_raw;
        const torch::Tensor& vr = *pre_v_raw;
        const auto dt = kr.scalar_type();
        TORCH_CHECK(dt == torch::kHalf || dt == torch::kBFloat16, "pre: raw rows must be fp16 or bf16");
        TORCH_CHECK(HD == m.d_pad, "pre: the prologue needs a power-of-two head_dim");
        const int rows = (int)kr.size(0);
        TORCH_CHECK(rows >= N, "pre: the prologue must cover every compressed row");
        auto rows_ok = [&](const torch::Tensor& t, int heads, const char* what) {
            TORCH_CHECK(t.scalar_type() == dt && t.dim() == 3 && t.size(0) == rows
                            && t.size(1) == heads && t.size(2) == HD && t.stride(2) == 1
                            && (reinterpret_cast<uintptr_t>(t.data_ptr()) % 16) == 0
                            && (t.stride(0) % 8) == 0 && (t.stride(1) % 8) == 0,
                        "pre: ", what, " must be (rows, heads, HEAD_DIM), unit last stride, 16B aligned");
        };
        rows_ok(kr, H, "k_raw");
        rows_ok(vr, H, "v_raw");
        TORCH_CHECK(kr.stride(1) == HD && vr.stride(1) == HD, "pre: k/v heads must be packed");
        TORCH_CHECK(key.is_contiguous() && key.scalar_type() == torch::kBFloat16 && key.size(0) == rows,
                    "pre: key must be the contiguous bf16 output rows");
        TORCH_CHECK(value.is_contiguous() && value.scalar_type() == torch::kBFloat16 && value.size(0) == rows,
                    "pre: value must be contiguous bf16 rows");
        pre.k_raw = kr.data_ptr();
        pre.v_raw = vr.data_ptr();
        pre.k_out = key.data_ptr();
        pre.v_out = (value.data_ptr() == vr.data_ptr()) ? nullptr : value.data_ptr();
        pre.k_tok_stride = kr.stride(0);
        pre.v_tok_stride = vr.stride(0);
        pre.raw_f16 = dt == torch::kHalf ? 1 : 0;
        pre.rows = rows;
        if (pre_q_raw.has_value()) {
            const torch::Tensor& qr = *pre_q_raw;
            const torch::Tensor& qo = *pre_q_out;
            rows_ok(qr, (int)qr.size(1), "q_raw");
            TORCH_CHECK(qo.is_contiguous() && qo.scalar_type() == torch::kBFloat16
                            && qo.sizes() == qr.sizes(), "pre: q_out must be contiguous bf16 like q_raw");
            pre.q_raw = qr.data_ptr();
            pre.q_out = qo.data_ptr();
            pre.q_tok_stride = qr.stride(0);
            pre.q_head_stride = qr.stride(1);
            pre.num_q_heads = (int)qr.size(1);
            if (pre_q_rot_scale.has_value()) {
                const torch::Tensor& c = *pre_q_rot_scale;
                TORCH_CHECK(c.scalar_type() == torch::kFloat32 && c.is_contiguous() && c.numel() == HD,
                            "pre: q_rot_scale must be (HEAD_DIM,) contiguous f32");
                pre.q_rot_scale = c.data_ptr<float>();
            }
        } else {
            TORCH_CHECK(!pre_q_rot_scale.has_value(), "pre: q_rot_scale needs q_raw");
        }
        if (pre_k_norm_w.has_value() || pre_q_norm_w.has_value()) {
            TORCH_CHECK(pre_norm_mode == 1 || pre_norm_mode == 2, "pre: norm_mode must be 1 or 2");
            const auto wdt = pre_k_norm_w.has_value() ? pre_k_norm_w->scalar_type()
                                                      : pre_q_norm_w->scalar_type();
            for (const auto* w : {&pre_q_norm_w, &pre_k_norm_w}) {
                if (!w->has_value()) continue;
                TORCH_CHECK((*w)->scalar_type() == wdt && (*w)->is_contiguous()
                                && (*w)->numel() == HD
                                && (wdt == torch::kFloat32 || wdt == torch::kBFloat16),
                            "pre: norm weights must be (HEAD_DIM,) contiguous, both f32 or both bf16");
            }
            pre.q_norm_w = pre_q_norm_w.has_value() ? pre_q_norm_w->data_ptr() : nullptr;
            pre.k_norm_w = pre_k_norm_w.has_value() ? pre_k_norm_w->data_ptr() : nullptr;
            pre.norm_w_f32 = wdt == torch::kFloat32 ? 1 : 0;
            pre.norm_mode = (int)pre_norm_mode;
            pre.eps = (float)pre_eps;
        }
        if (pre_rot_dim > 0) {
            const int half = (int)pre_rot_dim / 2;
            TORCH_CHECK(pre_rot_dim % 2 == 0 && pre_rot_dim <= HD && half % m.ept == 0,
                        "pre: rot_dim must be even, <= HEAD_DIM, and a multiple of 2*EPT");
            const torch::Tensor& c = *pre_cos;
            const torch::Tensor& sn = *pre_sin;
            TORCH_CHECK(c.scalar_type() == sn.scalar_type()
                            && (c.scalar_type() == torch::kFloat32 || c.scalar_type() == torch::kBFloat16)
                            && c.dim() == 2 && c.sizes() == sn.sizes() && c.stride(1) == 1
                            && c.strides() == sn.strides() && c.size(1) >= pre_rot_dim,
                        "pre: cos/sin must be matching (max_pos, >= rot_dim) f32|bf16 tables");
            const torch::Tensor& pos = *pre_positions;
            TORCH_CHECK((pos.scalar_type() == torch::kInt64 || pos.scalar_type() == torch::kInt32)
                            && pos.dim() == 1 && pos.is_contiguous() && pos.size(0) >= rows,
                        "pre: positions must be contiguous int32|int64, one per row");
            pre.positions = pos.data_ptr();
            pre.pos_i32 = pos.scalar_type() == torch::kInt32 ? 1 : 0;
            pre.cos_t = c.data_ptr();
            pre.sin_t = sn.data_ptr();
            pre.cs_f32 = c.scalar_type() == torch::kFloat32 ? 1 : 0;
            pre.cs_stride = c.stride(0);
            pre.rot_dim = (int)pre_rot_dim;
        }
    }
    return pre;
}

inline void fused_compress_store(
    const Variant& v, const torch::Tensor& key, const torch::Tensor& value,
    const torch::Tensor& kv_cache, const torch::Tensor& slot_mapping,
    const torch::Tensor& k_boundaries, const torch::Tensor& v_boundaries,
    const torch::Tensor& k_centroids, const torch::Tensor& v_centroids,
    const torch::Tensor& k_scale_inv, const torch::Tensor& v_scale_inv, int64_t slot_stride,
    const c10::optional<torch::Tensor>& k_rot_out, const c10::optional<torch::Tensor>& v_rot_out,
    const c10::optional<torch::Tensor>& vq_k_centroids,
    const c10::optional<torch::Tensor>& vq_v_centroids, const c10::optional<torch::Tensor>& ring_q,
    const c10::optional<torch::Tensor>& ring_s, const c10::optional<torch::Tensor>& ring_dst,
    CS_PRE_PARAMS, bool split_sides)
{
    const CsMeta& m = v.m;
    const int HD = m.head_dim, H = m.num_kv_heads, W = m.warps_per_block;
    int N = pre_k_raw.has_value() ? (int)slot_mapping.size(0) : (int)key.size(0);
    int total_warps = N * H * (split_sides ? 2 : 1);
    // Round grid up so the trailing block can have idle warps (n>=N early-out).
    int grid_size = (total_warps + W - 1) / W;
    const dim3 block_dim(32, W, 1);

    cudaStream_t stream = c10::cuda::getCurrentCUDAStream();

    void* k_rot_ptr = k_rot_out.has_value() ? k_rot_out->data_ptr() : nullptr;
    void* v_rot_ptr = v_rot_out.has_value() ? v_rot_out->data_ptr() : nullptr;
    const float* vq_k_cent_ptr =
        vq_k_centroids.has_value() ? vq_k_centroids->data_ptr<float>() : nullptr;
    const float* vq_v_cent_ptr =
        vq_v_centroids.has_value() ? vq_v_centroids->data_ptr<float>() : nullptr;
    TORCH_CHECK(ring_q.has_value() == ring_s.has_value() && ring_q.has_value() == ring_dst.has_value(),
                "s8 ring: pass ring_q, ring_s and ring_dst together");
    int8_t* ring_q_ptr = nullptr;
    float* ring_s_ptr = nullptr;
    const int64_t* ring_dst_ptr = nullptr;
    int64_t ring_rows = 0;
    if (ring_q.has_value()) {
        TORCH_CHECK(ring_q->scalar_type() == torch::kInt8 && ring_q->is_contiguous()
                        && ring_q->dim() == 4 && ring_q->size(0) == 2 && ring_q->size(2) == H
                        && ring_q->size(3) == HD,
                    "ring_q must be (2, rows, H, D) int8");
        ring_rows = ring_q->size(1);
        TORCH_CHECK(ring_s->scalar_type() == torch::kFloat32 && ring_s->is_contiguous()
                        && ring_s->numel() == 2 * ring_rows * H,
                    "ring_s must be (2, rows, H) float32");
        TORCH_CHECK(ring_dst->scalar_type() == torch::kInt64 && ring_dst->numel() >= N,
                    "ring_dst must be int64 with one entry per token");
        ring_q_ptr = ring_q->data_ptr<int8_t>();
        ring_s_ptr = ring_s->data_ptr<float>();
        ring_dst_ptr = ring_dst->data_ptr<int64_t>();
    }

    const CsHostPreArgs pre = pre_args(m, key, value, N, CS_PRE_ARGS);
    if (pre.k_raw != nullptr) {
        const int kv_slots = split_sides ? 2 * H : H;
        total_warps = pre.rows * (kv_slots + pre.num_q_heads);
        grid_size = (total_warps + W - 1) / W;
    }
    if (total_warps == 0) return;

    // The served page sizes (vLLM's 16, arbi-serve's 256) launch a build with
    // the page fixed at compile time; any other page reads it at run time.
    const auto [page_size, page_stride] = cache_page_addr(m, kv_cache, slot_stride);
    const int role = !m.page_tail       ? kCsStore
                   : page_size == 16  ? kCsStore16
                   : page_size == 256 ? kCsStore256
                                      : kCsStore;
    launch(v, role, dim3(grid_size), block_dim, 0, stream,
           static_cast<const void*>(key.data_ptr()), static_cast<const void*>(value.data_ptr()),
           kv_cache.data_ptr<uint8_t>(), slot_mapping.data_ptr<int64_t>(),
           k_boundaries.data_ptr<float>(), v_boundaries.data_ptr<float>(),
           k_centroids.data_ptr<float>(), v_centroids.data_ptr<float>(),
           k_scale_inv.data_ptr<float>(), v_scale_inv.data_ptr<float>(), k_rot_ptr, v_rot_ptr, N,
           static_cast<int>(slot_stride), page_size, page_stride, vq_k_cent_ptr, vq_v_cent_ptr,
           ring_q_ptr,
           ring_s_ptr, ring_dst_ptr, ring_rows, pre, split_sides ? 1 : 0);
}

// ── OSCAR rotation (_oscar_rotate.cuh) ──────────────────────────────

// Whether a launch over `heads` heads of `n_outer` rows takes the blocked
// (wide) body: tq_oscar_use_wide over the variant's tile.
inline bool oscar_use_wide(const CsMeta& m, int heads, int n_outer)
{
    if (m.head_dim > 256) return false;
    static thread_local int cached_dev = -1, cached_sms = 0;
    int dev = 0;
    cudaGetDevice(&dev);
    if (dev != cached_dev) {
        cudaDeviceGetAttribute(&cached_sms, cudaDevAttrMultiProcessorCount, dev);
        cached_dev = dev;
    }
    const int row_tiles = (n_outer + m.oscar_wide_tile_r - 1) / m.oscar_wide_tile_r;
    return n_outer >= 8 || (long long)(m.head_dim / m.oscar_wide_tile_c) * heads * row_tiles >= cached_sms;
}

// The rotation problems of one K/V pre-transform launch (see
// oscar_pretransform_kv): K then V where that side has matrices, then Q.
inline CsHostOscarProblems oscar_problems(
    const CsMeta& m, const torch::Tensor& key, const torch::Tensor& value,
    const torch::Tensor& k_out, const torch::Tensor& v_out,
    const c10::optional<torch::Tensor>& k_mats, const c10::optional<torch::Tensor>& v_mats,
    const c10::optional<torch::Tensor>& q, const c10::optional<torch::Tensor>& q_mats,
    const c10::optional<torch::Tensor>& q_out)
{
    const int HD = m.head_dim;
    const int N = key.size(0);
    const int H = key.size(1);
    CsHostOscarProblems ps{};
    ps.count = 0;
    const torch::Tensor* xs[2] = {&key, &value};
    const torch::Tensor* ys[2] = {&k_out, &v_out};
    const c10::optional<torch::Tensor>* ms[2] = {&k_mats, &v_mats};
    for (int side = 0; side < 2; ++side) {
        if (!ms[side]->has_value()) continue;
        const torch::Tensor& mt = ms[side]->value();
        const torch::Tensor& x = *xs[side];
        const torch::Tensor& y = *ys[side];
        TORCH_CHECK(mt.scalar_type() == torch::kBFloat16 && mt.is_contiguous()
                    && mt.dim() == 3 && mt.size(0) == H && mt.size(1) == HD
                    && mt.size(2) == HD, "OSCAR pre-transform must be (H, D, D) bf16");
        TORCH_CHECK(x.scalar_type() == torch::kBFloat16 && y.scalar_type() == torch::kBFloat16,
                    "OSCAR pre-transform rows must be bf16");
        TORCH_CHECK(x.size(2) == HD && x.stride(2) == 1 && y.stride(2) == 1,
                    "OSCAR pre-transform rows must be (N, H, D) with unit last-dim stride");
        ps.p[ps.count++] = CsHostOscarProblem{
            x.data_ptr(), CsHostOscarRowAddr{1, (int)x.stride(0), 0, (int)x.stride(1)},
            mt.data_ptr(), y.data_ptr(), CsHostOscarRowAddr{1, (int)y.stride(0), 0, (int)y.stride(1)},
            H, HD, HD, 1};
    }
    if (q.has_value()) {
        const torch::Tensor& x = q.value();
        const torch::Tensor& mt = q_mats.value();
        const torch::Tensor& y = q_out.value();
        const int hq = (int)x.size(1);
        const int hm = (int)mt.size(0);
        TORCH_CHECK(HD == m.d_pad, "the Q rotation here needs an unpadded head_dim");
        TORCH_CHECK(mt.scalar_type() == torch::kBFloat16 && mt.is_contiguous() && mt.dim() == 3
                    && hm > 0 && hq % hm == 0 && mt.size(1) == HD && mt.size(2) == HD,
                    "OSCAR Q matrices must be (Hm, D, D) bf16 with Hm dividing the query heads");
        TORCH_CHECK(x.scalar_type() == torch::kBFloat16 && y.scalar_type() == torch::kBFloat16
                    && x.dim() == 3 && x.size(0) == N && x.size(2) == HD && x.stride(2) == 1
                    && y.sizes() == x.sizes() && y.stride(2) == 1,
                    "OSCAR Q rows must be (N, Hq, D) bf16 with unit last-dim stride");
        // A KV head's query heads are one problem's rows (row n * g + j is
        // query head h * g + j of token n), so each matrix slab is read once.
        const int g = hq / hm;
        ps.p[ps.count++] = CsHostOscarProblem{
            x.data_ptr(), CsHostOscarRowAddr{g, (int)x.stride(0), (int)x.stride(1), g * (int)x.stride(1)},
            mt.data_ptr(), y.data_ptr(),
            CsHostOscarRowAddr{g, (int)y.stride(0), (int)y.stride(1), g * (int)y.stride(1)},
            hm, HD, HD, 1, g};
    }
    return ps;
}

// The most rows any problem of `ps` rotates over `n_outer` launch rows.
inline int oscar_max_rows(const CsHostOscarProblems& ps, int n_outer)
{
    int rows = 0;
    for (int i = 0; i < ps.count; ++i) {
        const int r = n_outer * ps.p[i].row_mult;
        rows = r > rows ? r : rows;
    }
    return rows;
}

// tq_launch_oscar_rotate: false (and nothing launched) when a matrix is not
// 16-byte aligned.
inline bool oscar_rotate(const Variant& v, const CsHostOscarProblems& ps, int n_outer,
                         cudaStream_t stream)
{
    const CsMeta& m = v.m;
    int heads = 0;
    for (int i = 0; i < ps.count; ++i) {
        if ((reinterpret_cast<uintptr_t>(ps.p[i].mats) % 16) != 0) return false;
        heads += ps.p[i].num_heads;
    }
    const int rows = oscar_max_rows(ps, n_outer);
    if (rows <= 0 || heads == 0) return true;
    const int D = m.head_dim;
    if (D <= 256 && oscar_use_wide(m, heads, rows)) {
        const int row_tiles = (rows + m.oscar_wide_tile_r - 1) / m.oscar_wide_tile_r;
        launch(v, kCsOscarWide, dim3(D / m.oscar_wide_tile_c, heads, row_tiles),
               dim3(32, m.oscar_wide_threads / 32), 0, stream, ps, n_outer);
        return true;
    }
    launch(v, kCsOscarRows,
           dim3(D / m.oscar_tile_c, heads, (rows + m.oscar_rows - 1) / m.oscar_rows),
           dim3(m.oscar_tile_c, m.oscar_rows), 0, stream, ps, n_outer);
    return true;
}

inline void oscar_pretransform_kv(
    const Variant& v, const torch::Tensor& key, const torch::Tensor& value,
    const torch::Tensor& k_out, const torch::Tensor& v_out,
    const c10::optional<torch::Tensor>& k_mats, const c10::optional<torch::Tensor>& v_mats,
    const c10::optional<torch::Tensor>& q, const c10::optional<torch::Tensor>& q_mats,
    const c10::optional<torch::Tensor>& q_out)
{
    const CsHostOscarProblems ps =
        oscar_problems(v.m, key, value, k_out, v_out, k_mats, v_mats, q, q_mats, q_out);
    TORCH_CHECK(v.m.head_dim == v.m.d_pad, oscar_pad_refusal());
    TORCH_CHECK(oscar_rotate(v, ps, (int)key.size(0), c10::cuda::getCurrentCUDAStream()),
                "OSCAR pre-transform matrices must be 16-byte aligned");
}

// The codec, cache and ring arguments of an OSCAR rotate+compress launch
// over N compressed rows (TkvRcArgs, counters and prologue unset).
inline CsHostRcArgs rc_args(
    const CsMeta& m, const torch::Tensor& kv_cache, const torch::Tensor& slot_mapping,
    const torch::Tensor& k_boundaries, const torch::Tensor& v_boundaries,
    const torch::Tensor& k_centroids, const torch::Tensor& v_centroids,
    const torch::Tensor& k_scale_inv, const torch::Tensor& v_scale_inv, int64_t slot_stride,
    const c10::optional<torch::Tensor>& vq_k_centroids,
    const c10::optional<torch::Tensor>& vq_v_centroids, const c10::optional<torch::Tensor>& ring_q,
    const c10::optional<torch::Tensor>& ring_s, const c10::optional<torch::Tensor>& ring_dst, int N)
{
    const int H = m.num_kv_heads, HD = m.head_dim;
    CsHostRcArgs a{};
    a.kv_cache = kv_cache.data_ptr<uint8_t>();
    a.slot_mapping = slot_mapping.data_ptr<int64_t>();
    a.k_bounds = k_boundaries.data_ptr<float>();
    a.v_bounds = v_boundaries.data_ptr<float>();
    a.k_cents = k_centroids.data_ptr<float>();
    a.v_cents = v_centroids.data_ptr<float>();
    a.k_scale_inv = k_scale_inv.data_ptr<float>();
    a.v_scale_inv = v_scale_inv.data_ptr<float>();
    a.vq_k = vq_k_centroids.has_value() ? vq_k_centroids->data_ptr<float>() : nullptr;
    a.vq_v = vq_v_centroids.has_value() ? vq_v_centroids->data_ptr<float>() : nullptr;
    TORCH_CHECK(!m.vq_mode_k || a.vq_k != nullptr, "OSCAR compress: vq_mode_k needs its codebook");
    TORCH_CHECK(!m.vq_mode_v || a.vq_v != nullptr, "OSCAR compress: vq_mode_v needs its codebook");
    if (ring_q.has_value()) {
        TORCH_CHECK(ring_s.has_value() && ring_dst.has_value(), "ring_q needs ring_s and ring_dst");
        TORCH_CHECK(ring_q->scalar_type() == torch::kInt8 && ring_q->is_contiguous()
                        && ring_q->dim() == 4 && ring_q->size(0) == 2 && ring_q->size(2) == H
                        && ring_q->size(3) == HD,
                    "ring_q must be (2, rows, H, D) int8");
        a.ring_rows = ring_q->size(1);
        TORCH_CHECK(ring_s->scalar_type() == torch::kFloat32 && ring_s->is_contiguous()
                        && ring_s->numel() == 2 * a.ring_rows * H,
                    "ring_s must be (2, rows, H) float32");
        TORCH_CHECK(ring_dst->scalar_type() == torch::kInt64 && ring_dst->numel() >= N,
                    "ring_dst must be int64 with one entry per token");
        a.ring_q = ring_q->data_ptr<int8_t>();
        a.ring_s = ring_s->data_ptr<float>();
        a.ring_dst = ring_dst->data_ptr<int64_t>();
    }
    a.slot_stride = (int)slot_stride;
    std::tie(a.page_size, a.page_stride) = cache_page_addr(m, kv_cache, slot_stride);
    a.n_rows = N;
    return a;
}

// Rotate-then-compress in ONE launch (tkv_rotate_compress_kernel).
inline void oscar_rotate_compress(
    const Variant& v, const torch::Tensor& key, const torch::Tensor& value,
    const torch::Tensor& k_out, const torch::Tensor& v_out, const torch::Tensor& k_mats,
    const torch::Tensor& v_mats, const c10::optional<torch::Tensor>& q,
    const c10::optional<torch::Tensor>& q_mats, const c10::optional<torch::Tensor>& q_out,
    const torch::Tensor& kv_cache, const torch::Tensor& slot_mapping,
    const torch::Tensor& k_boundaries, const torch::Tensor& v_boundaries,
    const torch::Tensor& k_centroids, const torch::Tensor& v_centroids,
    const torch::Tensor& k_scale_inv, const torch::Tensor& v_scale_inv, int64_t slot_stride,
    const c10::optional<torch::Tensor>& vq_k_centroids,
    const c10::optional<torch::Tensor>& vq_v_centroids, const c10::optional<torch::Tensor>& ring_q,
    const c10::optional<torch::Tensor>& ring_s, const c10::optional<torch::Tensor>& ring_dst,
    const torch::Tensor& counters, CS_PRE_PARAMS)
{
    const CsMeta& m = v.m;
    const int H = m.num_kv_heads, HD = m.head_dim;
    TORCH_CHECK(m.rc_vq <= 256, "rotate+compress: the vq2 codebook must fit its SMEM stage");
    TORCH_CHECK(HD <= 256, "rotate+compress: head_dim must be <= 256");
    const int N = (int)key.size(0);
    TORCH_CHECK((int)slot_mapping.size(0) == N && slot_mapping.scalar_type() == torch::kInt64
                    && slot_mapping.is_contiguous(), "rotate+compress: one int64 slot per row");
    const c10::optional<torch::Tensor> km = k_mats, vm = v_mats;
    const CsHostOscarProblems ps =
        oscar_problems(m, key, value, k_out, v_out, km, vm, q, q_mats, q_out);
    int heads = 0;
    for (int i = 0; i < ps.count; ++i) {
        TORCH_CHECK((reinterpret_cast<uintptr_t>(ps.p[i].mats) % 16) == 0,
                    "OSCAR pre-transform matrices must be 16-byte aligned");
        heads += ps.p[i].num_heads;
    }
    if (N == 0) return;
    CsHostRcArgs a = rc_args(m, kv_cache, slot_mapping, k_boundaries, v_boundaries, k_centroids,
                             v_centroids, k_scale_inv, v_scale_inv, slot_stride, vq_k_centroids,
                             vq_v_centroids, ring_q, ring_s, ring_dst, N);
    a.counters = counters.data_ptr<int>();
    a.pre = pre_args(m, key, value, N, CS_PRE_ARGS);
    if (a.pre.k_raw != nullptr) {
        // The rotation's rows are the prologue's: the query rides the launch
        // exactly when the prologue writes one, rotated in the codec basis
        // of OSCAR rather than the WHT one, and every row written is a row
        // compressed.
        TORCH_CHECK(a.pre.rows == N, "rotate+compress: the prologue's rows must be the compressed rows");
        TORCH_CHECK((a.pre.q_raw != nullptr) == q.has_value() && a.pre.q_rot_scale == nullptr,
                    "rotate+compress: the prologue's query rides the launch, unscaled");
        TORCH_CHECK(!q.has_value() || q->data_ptr() == a.pre.q_out,
                    "rotate+compress: the query rows are the prologue's q_out");
    }
    TORCH_CHECK(HD == m.d_pad, oscar_pad_refusal());
    const int rows = oscar_max_rows(ps, N);
    const bool wide = oscar_use_wide(m, heads, rows);
    const int rows_per_tile = wide ? m.oscar_wide_tile_r : m.oscar_rows;
    const int row_tiles = (rows + rows_per_tile - 1) / rows_per_tile;
    const int kv_row_tiles = (N + rows_per_tile - 1) / rows_per_tile;
    TORCH_CHECK(counters.scalar_type() == torch::kInt32 && counters.is_contiguous()
                    && counters.numel() >= 2 * H * kv_row_tiles,
                "rotate+compress: counters must be int32, (2, H, row tiles) or more");
    cudaStream_t stream = c10::cuda::getCurrentCUDAStream();
    if (wide) {
        launch(v, kCsRcWide, dim3(HD / m.oscar_wide_tile_c, heads, row_tiles),
               dim3(32, m.oscar_wide_threads / 32), 0, stream, ps, N, a);
        return;
    }
    launch(v, kCsRcRows, dim3(HD / m.oscar_tile_c, heads, row_tiles),
           dim3(m.oscar_tile_c, m.oscar_rows), 0, stream, ps, N, a);
}

// The prefill rotate+compress (tkv_prefill_rotate_compress_kernel): both sides'
// rows times their packed matrices (oscar_prefill_pack), compressed, and with
// the prologue on, the prologue's K, V and query rows written on the way.
// ``key``/``value`` are the prologue's output rows when it is on, else the
// rows to rotate.
inline void oscar_prefill_compress(
    const Variant& v, const torch::Tensor& key, const torch::Tensor& value,
    const c10::optional<torch::Tensor>& k_mats, const c10::optional<torch::Tensor>& v_mats,
    const torch::Tensor& kv_cache, const torch::Tensor& slot_mapping,
    const torch::Tensor& k_boundaries, const torch::Tensor& v_boundaries,
    const torch::Tensor& k_centroids, const torch::Tensor& v_centroids,
    const torch::Tensor& k_scale_inv, const torch::Tensor& v_scale_inv, int64_t slot_stride,
    const c10::optional<torch::Tensor>& k_rot_out, const c10::optional<torch::Tensor>& v_rot_out,
    const c10::optional<torch::Tensor>& vq_k_centroids,
    const c10::optional<torch::Tensor>& vq_v_centroids, const c10::optional<torch::Tensor>& ring_q,
    const c10::optional<torch::Tensor>& ring_s, const c10::optional<torch::Tensor>& ring_dst,
    CS_PRE_PARAMS)
{
    const CsMeta& m = v.m;
    const int H = m.num_kv_heads, HD = m.head_dim;
    TORCH_CHECK(HD == m.d_pad, oscar_pad_refusal());
    TORCH_CHECK(HD >= 64 && HD <= 256, "prefill rotate+compress: head_dim must be in [64, 256]");
    TORCH_CHECK(m.rc_vq <= 256, "prefill rotate+compress: the vq2 codebook must fit its SMEM stage");
    TORCH_CHECK(slot_mapping.scalar_type() == torch::kInt64 && slot_mapping.is_contiguous()
                    && slot_mapping.dim() == 1,
                "prefill rotate+compress: one int64 slot per compressed row");
    const int N = (int)slot_mapping.size(0);
    CsHostPrcArgs a{};
    a.rc = rc_args(m, kv_cache, slot_mapping, k_boundaries, v_boundaries, k_centroids,
                   v_centroids, k_scale_inv, v_scale_inv, slot_stride, vq_k_centroids,
                   vq_v_centroids, ring_q, ring_s, ring_dst, N);
    a.rc.pre = pre_args(m, key, value, N, CS_PRE_ARGS);
    const c10::optional<torch::Tensor>* mt_opt[2] = {&k_mats, &v_mats};
    const void** mt_ptr[2] = {&a.mats_k, &a.mats_v};
    for (int side = 0; side < 2; ++side) {
        if (!mt_opt[side]->has_value()) continue;
        const torch::Tensor& mt = mt_opt[side]->value();
        TORCH_CHECK(mt.scalar_type() == torch::kBFloat16 && mt.is_contiguous()
                        && mt.numel() == (int64_t)H * HD * HD
                        && (reinterpret_cast<uintptr_t>(mt.data_ptr()) % 16) == 0,
                    "prefill rotate+compress: packed matrices must be (H * D * D) bf16, "
                    "contiguous and 16-byte aligned");
        *mt_ptr[side] = mt.data_ptr();
    }
    if (a.rc.pre.k_raw != nullptr) {
        a.rows = a.rc.pre.rows;
    } else {
        a.rows = N;
        for (const torch::Tensor* t : {&key, &value}) {
            TORCH_CHECK(t->scalar_type() == torch::kBFloat16 && t->dim() == 3 && t->size(0) >= N
                            && t->size(1) == H && t->size(2) == HD && t->stride(2) == 1
                            && t->stride(1) == HD && (t->stride(0) % 8) == 0
                            && (reinterpret_cast<uintptr_t>(t->data_ptr()) % 16) == 0,
                        "prefill rotate+compress: rows must be (N, H, D) bf16, heads packed, "
                        "16-byte aligned");
        }
        a.key = key.data_ptr();
        a.value = value.data_ptr();
        a.key_tok_stride = key.stride(0);
        a.value_tok_stride = value.stride(0);
    }
    void** rot[2] = {&a.k_rot_out, &a.v_rot_out};
    const c10::optional<torch::Tensor>* rot_t[2] = {&k_rot_out, &v_rot_out};
    for (int side = 0; side < 2; ++side) {
        if (!rot_t[side]->has_value()) continue;
        const torch::Tensor& t = rot_t[side]->value();
        TORCH_CHECK(t.scalar_type() == torch::kBFloat16 && t.is_contiguous()
                        && t.numel() >= (int64_t)N * H * HD,
                    "prefill rotate+compress: rotated-chunk outputs must be contiguous "
                    "(N, H, D) bf16");
        *rot[side] = t.data_ptr();
    }
    const int tiles = (a.rows + kCsPrcRows - 1) / kCsPrcRows;
    a.kv_ctas = tiles * 2 * H;
    long long q_ctas = 0;
    if (a.rc.pre.q_raw != nullptr) {
        const int groups = (a.rc.pre.num_q_heads + kCsPrcQHeads - 1) / kCsPrcQHeads;
        q_ctas = ((long long)a.rows * groups + kCsPrcWarps - 1) / kCsPrcWarps;
    }
    const long long ctas = a.kv_ctas + q_ctas;
    TORCH_CHECK(ctas < (1LL << 31), "prefill rotate+compress: too many rows for one launch");
    if (ctas == 0) return;
    cudaStream_t stream = c10::cuda::getCurrentCUDAStream();
    launch(v, kCsPrc, dim3((unsigned)ctas), dim3(32 * kCsPrcWarps), 0, stream, a);
}

}  // namespace cs_host
