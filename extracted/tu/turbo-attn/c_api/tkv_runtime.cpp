// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City
//
// Standalone GPU runtime for libtkv.so:
//   - Loads device-only fatbins (_cuda_compress_store.cu, _turbo_attn_decode.cu)
//     via cudaLibraryLoadFromFile with ZERO Python and ZERO PyTorch.
//   - Allocates or zero-copy-wraps compressed KV caches.
//   - Stages built-in Lloyd's codebooks (or caller-supplied custom codebooks) on GPU.
//   - Launches fused_compress_store_kernel, tq_decode_unified_splitk_kernel, and
//     tq_splitk_reduce_kernel_{warp,split} directly via cudaLaunchKernel on cudaStream_t.

#include "tkv.h"
#include "tkv_codebooks.h"
#include "tkv_devmod.hpp"

#include <cuda_runtime_api.h>

#include <algorithm>
#include <atomic>
#include <cstdint>
#include <cstring>
#include <memory>
#include <string>
#include <vector>

#include "_cuda_compress_store_meta.h"
#include "_tkv_smem.h"
#include "_turbo_attn_decode_meta.h"

namespace {

using tkv_internal::Error;
using tkv_internal::Library;
using tkv_internal::ident;

std::string tint(int v)
{
    return v < 0 ? "Lin" + std::to_string(-v) + "E" : "Li" + std::to_string(v) + "E";
}
std::string tbool(bool b) { return b ? "Lb1E" : "Lb0E"; }
std::string mangle_kernel(const char* name, const std::string& args)
{
    return "_Z" + ident(name) + "I" + args + "E";
}

// ── Compress-store kernel role resolution (matches _cuda_compress_store_adapter.h) ──

std::string cs_kernel_prefix(int role, int head_dim)
{
    const std::string d = "Li" + std::to_string(head_dim) + "E";
    switch (role) {
    case kCsStore: return "_Z" + ident("fused_compress_store_kernel") + "ILi0EE";
    case kCsOscarRows: return "_Z" + ident("tq_oscar_rotate_rows_kernel") + "I" + d + "E";
    case kCsOscarWide: return "_Z" + ident("tq_oscar_rotate_rows_wide_kernel") + "I" + d + "E";
    case kCsRcRows: return "_Z" + ident("tkv_rotate_compress_kernel") + "I" + d + "Lb0EE";
    case kCsRcWide: return "_Z" + ident("tkv_rotate_compress_kernel") + "I" + d + "Lb1EE";
    case kCsPrc: return "_Z" + ident("tkv_prefill_rotate_compress_kernel") + "I" + d + "E";
    }
    return "";
}

// ── Decode kernel role resolution (matches _turbo_attn_decode_adapter.h) ──

std::string decode_role_prefix(const TqDecodeMeta& m, int role)
{
    const std::string rp = m.swa ? ident("RangePolicy_SWA") : ident("RangePolicy_FullAttention");
    const int hd = m.head_dim;
    switch (role) {
    case kTqAttendCodec:
        return mangle_kernel("tq_decode_unified_splitk_kernel", ident("TkvDecodeLoader") + rp);
    case kTqReduceWarp:
    case kTqReduceWarpLse:
        return mangle_kernel("tq_splitk_reduce_kernel_warp",
                             tint(hd) + tint(hd / 32) + tint(m.warp_reduce_max_splits));
    case kTqReduceWarpChunked:
    case kTqReduceWarpChunkedLse:
        return mangle_kernel("tq_splitk_reduce_kernel_warp",
                             tint(hd) + tint(hd / 32 / m.reduce_nchunk)
                                 + tint(m.warp_reduce_max_splits));
    case kTqReduceSplit:
    case kTqReduceSplitLse:
        return mangle_kernel("tq_splitk_reduce_kernel_split",
                             tint(hd) + tint(1) + tbool(false));
    case kTqReduceSplitChunked:
    case kTqReduceSplitChunkedLse:
        return mangle_kernel("tq_splitk_reduce_kernel_split",
                             tint(hd) + tint(m.reduce_nchunk) + tbool(false));
    }
    return {};
}

int select_reduce_role(const TqDecodeMeta& m, int base_role, const float* lse)
{
    if (lse == nullptr || m.abi < 5) return base_role;
    switch (base_role) {
    case kTqReduceWarp: return kTqReduceWarpLse;
    case kTqReduceWarpChunked: return kTqReduceWarpChunkedLse;
    case kTqReduceSplit: return kTqReduceSplitLse;
    case kTqReduceSplitChunked: return kTqReduceSplitChunkedLse;
    default: return base_role;
    }
}

struct DevBuf {
    void* ptr = nullptr;
    size_t bytes = 0;

    ~DevBuf() { reset(); }
    DevBuf() = default;
    DevBuf(const DevBuf&) = delete;
    DevBuf& operator=(const DevBuf&) = delete;

    void reset()
    {
        if (ptr) {
            (void)cudaFree(ptr);
            ptr = nullptr;
            bytes = 0;
        }
    }

    void ensure(size_t need)
    {
        if (need <= bytes && ptr != nullptr) return;
        reset();
        if (need > 0) {
            TKV_CUDA_CHECK(cudaMalloc(&ptr, need));
            bytes = need;
        }
    }

    void upload(const void* host, size_t nbytes)
    {
        ensure(nbytes);
        if (nbytes > 0) TKV_CUDA_CHECK(cudaMemcpy(ptr, host, nbytes, cudaMemcpyHostToDevice));
    }
};

}  // namespace

struct tkv_context {
    int32_t device_id = 0;
    int32_t num_sms = 0;
    int32_t smem_optin = 0;
    int32_t num_q_heads = 0;
    int32_t num_kv_heads = 0;
    int32_t head_dim = 0;
    int32_t k_bits = 0;
    int32_t v_bits = 0;
    int32_t page_size = 16;
    int32_t sliding_window = 0;
    tkv_layout_t layout{};

    // Compress-store device module
    Library cs_lib;
    CsMeta cs_meta{};
    CsKernels cs_kernels{};
    std::atomic<bool> cs_checked[kCsRoleCount]{};

    // Decode device module
    Library dec_lib;
    TqDecodeMeta dec_meta{};
    TqDecodeKernels dec_kernels{};
    std::atomic<bool> dec_checked[kTqRoleCount]{};
    bool dec_smem_configured = false;

    // Device codebook buffers
    DevBuf k_centroids;
    DevBuf v_centroids;
    DevBuf k_boundaries;
    DevBuf v_boundaries;
    DevBuf k_scale_inv;
    DevBuf v_scale_inv;

    // Reusable decode scratch (zero cudaMalloc on hot path)
    DevBuf partial_o;
    DevBuf partial_lse;
};

struct tkv_cache {
    tkv_context_t* ctx = nullptr;
    uint8_t* data = nullptr;
    int64_t num_pages = 0;
    int64_t page_stride_bytes = 0;
    int64_t token_stride_bytes = 0;
    bool owned = false;
};

namespace {

template <typename Fn>
tkv_status_t guard(Fn&& fn)
{
    tkv_internal::clear_error();
    try {
        fn();
        return TKV_OK;
    } catch (const Error& e) {
        tkv_internal::set_error(e.what());
        return e.code;
    } catch (const std::exception& e) {
        tkv_internal::set_error(e.what());
        return TKV_ERR_INTERNAL;
    }
}

void load_cs_module(tkv_context& ctx, const char* path)
{
    ctx.cs_lib.load(path);
    tkv_internal::read_meta(ctx.cs_lib, "_Z14cs_meta_kernelIJ", CS_META_END, &ctx.cs_meta);
    TKV_CHECK(ctx.cs_meta.abi == CS_META_ABI, TKV_ERR_ABI_MISMATCH,
              "compress-store fatbin ABI mismatch");
    ctx.cs_kernels.k[kCsStore] = ctx.cs_lib.find(
        [&](const std::string& nm) {
            return nm.rfind(cs_kernel_prefix(kCsStore, ctx.cs_meta.head_dim), 0) == 0;
        },
        "fused_compress_store_kernel<0>");
}

void load_decode_module(tkv_context& ctx, const char* path)
{
    ctx.dec_lib.load(path);
    tkv_internal::read_meta(ctx.dec_lib, "_Z21tq_decode_meta_kernelIJ", TQ_DECODE_META_END,
                            &ctx.dec_meta);
    TKV_CHECK(ctx.dec_meta.abi == TQ_DECODE_META_ABI, TKV_ERR_ABI_MISMATCH,
              "decode fatbin ABI mismatch (expected " + std::to_string(TQ_DECODE_META_ABI)
                  + ", got " + std::to_string(ctx.dec_meta.abi) + ")");
    TKV_CHECK(ctx.dec_meta.codec != 0, TKV_ERR_UNSUPPORTED,
              "decode fatbin was not compiled with TQ_COMPILE_CODEC=1");

    const int roles[] = {
        kTqAttendCodec,
        kTqReduceWarp,
        kTqReduceWarpChunked,
        kTqReduceWarpLse,
        kTqReduceWarpChunkedLse,
        kTqReduceSplit,
        kTqReduceSplitChunked,
        kTqReduceSplitLse,
        kTqReduceSplitChunkedLse,
    };
    for (int role : roles) {
        const std::string pfx = decode_role_prefix(ctx.dec_meta, role);
        if (pfx.empty()) continue;
        ctx.dec_kernels.k[role] = ctx.dec_lib.find(
            [&](const std::string& nm) { return nm.rfind(pfx, 0) == 0; }, pfx);
    }
}

void init_codebooks(tkv_context& ctx, const tkv_config_t& cfg)
{
    const int k_nc = 1 << cfg.k_bits;
    const int k_nb = k_nc - 1;
    const int v_nc = 1 << cfg.v_bits;
    const int v_nb = v_nc - 1;

    const tkv_codebooks::Entry* k_cb = tkv_codebooks::find(cfg.k_bits, ctx.layout.padded_dim);
    const tkv_codebooks::Entry* v_cb = tkv_codebooks::find(cfg.v_bits, ctx.layout.padded_dim);

    const float* kc = cfg.k_centroids_host ? cfg.k_centroids_host : (k_cb ? k_cb->centroids : nullptr);
    const float* kb = cfg.k_boundaries_host ? cfg.k_boundaries_host : (k_cb ? k_cb->boundaries : nullptr);
    const float* vc = cfg.v_centroids_host ? cfg.v_centroids_host : (v_cb ? v_cb->centroids : nullptr);
    const float* vb = cfg.v_boundaries_host ? cfg.v_boundaries_host : (v_cb ? v_cb->boundaries : nullptr);

    TKV_CHECK(kc && kb && vc && vb, TKV_ERR_NOT_FOUND,
              "no built-in codebook for (k_bits, v_bits, padded_dim) and no custom codebook supplied");

    ctx.k_centroids.upload(kc, (size_t)k_nc * sizeof(float));
    ctx.k_boundaries.upload(kb, (size_t)k_nb * sizeof(float));
    ctx.v_centroids.upload(vc, (size_t)v_nc * sizeof(float));
    ctx.v_boundaries.upload(vb, (size_t)v_nb * sizeof(float));

    const size_t scale_elems = (size_t)cfg.num_kv_heads * (size_t)cfg.head_dim;
    std::vector<float> ones;
    const float* ksi = cfg.k_scale_inv_host;
    const float* vsi = cfg.v_scale_inv_host;
    if (!ksi || !vsi) {
        ones.assign(scale_elems, 1.0f);
        if (!ksi) ksi = ones.data();
        if (!vsi) vsi = ones.data();
    }
    ctx.k_scale_inv.upload(ksi, scale_elems * sizeof(float));
    ctx.v_scale_inv.upload(vsi, scale_elems * sizeof(float));
}

}  // namespace

extern "C" {

TKV_API int32_t tkv_api_version(void) { return TKV_API_VERSION; }

TKV_API tkv_status_t tkv_context_create(const tkv_config_t* cfg, tkv_context_t** out_ctx)
{
    return guard([&] {
        TKV_CHECK(cfg != nullptr && out_ctx != nullptr, TKV_ERR_INVALID_ARG, "null cfg or out_ctx");
        TKV_CHECK(cfg->struct_size == sizeof(tkv_config_t), TKV_ERR_ABI_MISMATCH,
                  "tkv_config_t struct_size mismatch");
        TKV_CHECK(cfg->compress_store_fatbin != nullptr && cfg->decode_fatbin != nullptr,
                  TKV_ERR_INVALID_ARG, "fatbin paths are required");
        TKV_CHECK(cfg->num_q_heads % cfg->num_kv_heads == 0, TKV_ERR_INVALID_ARG,
                  "num_q_heads must be a multiple of num_kv_heads");

        auto ctx = std::make_unique<tkv_context>();
        ctx->device_id = cfg->device_id;
        TKV_CUDA_CHECK(cudaSetDevice(ctx->device_id));
        TKV_CUDA_CHECK(cudaDeviceGetAttribute(&ctx->num_sms, cudaDevAttrMultiProcessorCount,
                                              ctx->device_id));
        TKV_CUDA_CHECK(cudaDeviceGetAttribute(&ctx->smem_optin,
                                              cudaDevAttrMaxSharedMemoryPerBlockOptin,
                                              ctx->device_id));

        ctx->num_q_heads = cfg->num_q_heads;
        ctx->num_kv_heads = cfg->num_kv_heads;
        ctx->head_dim = cfg->head_dim;
        ctx->k_bits = cfg->k_bits;
        ctx->v_bits = cfg->v_bits;
        ctx->page_size = cfg->page_size > 0 ? cfg->page_size : 16;
        ctx->sliding_window = cfg->sliding_window;

        tkv_status_t st = tkv_compute_layout(cfg->num_kv_heads, cfg->head_dim, cfg->k_bits,
                                             cfg->v_bits, ctx->page_size, &ctx->layout);
        TKV_CHECK(st == TKV_OK, st, tkv_last_error());

        load_cs_module(*ctx, cfg->compress_store_fatbin);
        load_decode_module(*ctx, cfg->decode_fatbin);

        TKV_CHECK(ctx->cs_meta.head_dim == cfg->head_dim && ctx->cs_meta.num_kv_heads == cfg->num_kv_heads
                      && ctx->cs_meta.total_bytes == ctx->layout.total_bytes,
                  TKV_ERR_ABI_MISMATCH, "compress-store fatbin geometry does not match tkv_config_t");
        TKV_CHECK(ctx->dec_meta.logical_head_dim == cfg->head_dim
                      && ctx->dec_meta.gqa == cfg->num_q_heads / cfg->num_kv_heads
                      && ctx->dec_meta.k_bw == cfg->k_bits && ctx->dec_meta.v_bw == cfg->v_bits,
                  TKV_ERR_ABI_MISMATCH, "decode fatbin geometry does not match tkv_config_t");

        init_codebooks(*ctx, *cfg);

        // Configure dynamic SMEM opt-in for decode attend kernel once
        const void* attend = ctx->dec_kernels.k[kTqAttendCodec];
        if (ctx->dec_meta.c_mma
            || tkv_smem::needs_opt_in(attend, (size_t)ctx->dec_meta.c_smem)) {
            TKV_CUDA_CHECK(cudaFuncSetAttribute(
                attend, cudaFuncAttributeMaxDynamicSharedMemorySize, ctx->dec_meta.c_smem));
        }
        ctx->dec_smem_configured = true;

        // Pre-allocate decode split-K scratch so CUDA graph capture (e.g. llama.cpp
        // single-slot or -np 4..16 multi-slot decode) never triggers cudaMalloc.
        const size_t prewarm_b_s = 256;  // covers up to B*S=256 (e.g. B=16, S=16 or B=1, S=256)
        ctx->partial_o.ensure(prewarm_b_s * (size_t)ctx->num_q_heads * (size_t)ctx->dec_meta.head_dim
                              * sizeof(float));
        ctx->partial_lse.ensure(prewarm_b_s * (size_t)ctx->num_q_heads * 2 * sizeof(float));

        *out_ctx = ctx.release();
    });
}

TKV_API void tkv_context_destroy(tkv_context_t* ctx) { delete ctx; }

TKV_API tkv_status_t tkv_context_get_layout(const tkv_context_t* ctx, tkv_layout_t* out_layout)
{
    return guard([&] {
        TKV_CHECK(ctx && out_layout, TKV_ERR_INVALID_ARG, "null ctx or out_layout");
        *out_layout = ctx->layout;
    });
}

TKV_API tkv_status_t tkv_cache_create(tkv_context_t* ctx, int64_t num_pages, tkv_cache_t** out_cache)
{
    return guard([&] {
        TKV_CHECK(ctx && out_cache && num_pages > 0, TKV_ERR_INVALID_ARG, "invalid cache_create args");
        TKV_CUDA_CHECK(cudaSetDevice(ctx->device_id));
        auto c = std::make_unique<tkv_cache>();
        c->ctx = ctx;
        c->num_pages = num_pages;
        c->token_stride_bytes = ctx->layout.total_bytes;
        c->page_stride_bytes = (int64_t)ctx->page_size * c->token_stride_bytes;
        const size_t total = (size_t)num_pages * (size_t)c->page_stride_bytes;
        TKV_CUDA_CHECK(cudaMalloc(reinterpret_cast<void**>(&c->data), total));
        TKV_CUDA_CHECK(cudaMemset(c->data, 0, total));
        c->owned = true;
        *out_cache = c.release();
    });
}

TKV_API tkv_status_t tkv_cache_wrap(tkv_context_t* ctx, void* external_kv_ptr, int64_t num_pages,
                                    int64_t page_stride_bytes, int64_t token_stride_bytes,
                                    tkv_cache_t** out_cache)
{
    return guard([&] {
        TKV_CHECK(ctx && external_kv_ptr && out_cache && num_pages > 0, TKV_ERR_INVALID_ARG,
                  "invalid cache_wrap args");
        auto c = std::make_unique<tkv_cache>();
        c->ctx = ctx;
        c->data = static_cast<uint8_t*>(external_kv_ptr);
        c->num_pages = num_pages;
        c->token_stride_bytes = token_stride_bytes > 0 ? token_stride_bytes : ctx->layout.total_bytes;
        c->page_stride_bytes =
            page_stride_bytes > 0 ? page_stride_bytes : (int64_t)ctx->page_size * c->token_stride_bytes;
        c->owned = false;
        *out_cache = c.release();
    });
}

TKV_API void tkv_cache_destroy(tkv_cache_t* cache)
{
    if (!cache) return;
    if (cache->owned && cache->data) (void)cudaFree(cache->data);
    delete cache;
}

TKV_API void* tkv_cache_data(const tkv_cache_t* cache) { return cache ? cache->data : nullptr; }
TKV_API int64_t tkv_cache_num_pages(const tkv_cache_t* cache) { return cache ? cache->num_pages : 0; }

TKV_API tkv_status_t tkv_compress_store(tkv_context_t* ctx, tkv_cache_t* cache,
                                        const tkv_compress_store_args_t* args)
{
    return guard([&] {
        TKV_CHECK(ctx && cache && args, TKV_ERR_INVALID_ARG, "null argument to tkv_compress_store");
        TKV_CHECK(args->struct_size == sizeof(tkv_compress_store_args_t), TKV_ERR_ABI_MISMATCH,
                  "tkv_compress_store_args_t struct_size mismatch");
        if (args->num_tokens <= 0) return;

        const CsMeta& m = ctx->cs_meta;
        const int N = args->num_tokens;
        const int H = m.num_kv_heads;
        const int W = m.warps_per_block;
        const int split_sides = args->split_sides ? 1 : 0;
        const int total_warps = N * H * (split_sides ? 2 : 1);
        const int grid_size = (total_warps + W - 1) / W;

        const int page_size = m.page_tail ? ctx->page_size : 1;
        const int64_t page_stride =
            m.page_tail ? (cache->num_pages > 1 ? cache->page_stride_bytes
                                                : (int64_t)page_size * m.total_bytes)
                        : (cache->num_pages > 1
                                   && cache->page_stride_bytes
                                          != (int64_t)ctx->page_size * cache->token_stride_bytes
                               ? cache->page_stride_bytes
                               : 0);
        const int role = kCsStore;

        CsHostPreArgs pre{};
        const cudaStream_t stream = static_cast<cudaStream_t>(args->stream);

        tkv_internal::launch_kernel(
            ctx->cs_kernels.k[role], ctx->cs_checked[role], ctx->cs_lib.file.c_str(), role,
            dim3(grid_size), dim3(32, W, 1), 0, stream,
            static_cast<const void*>(args->key),
            static_cast<const void*>(args->value),
            cache->data,
            args->slot_mapping,
            static_cast<const float*>(ctx->k_boundaries.ptr),
            static_cast<const float*>(ctx->v_boundaries.ptr),
            static_cast<const float*>(ctx->k_centroids.ptr),
            static_cast<const float*>(ctx->v_centroids.ptr),
            static_cast<const float*>(ctx->k_scale_inv.ptr),
            static_cast<const float*>(ctx->v_scale_inv.ptr),
            static_cast<void*>(nullptr),        // k_rot_out
            static_cast<void*>(nullptr),        // v_rot_out
            N,
            static_cast<int>(cache->token_stride_bytes),
            page_size,
            page_stride,
            static_cast<const float*>(nullptr), // vq_k_centroids
            static_cast<const float*>(nullptr), // vq_v_centroids
            static_cast<int8_t*>(nullptr),      // ring_q
            static_cast<float*>(nullptr),       // ring_s
            static_cast<const int64_t*>(nullptr), // ring_dst
            static_cast<int64_t>(0),            // ring_rows
            pre,
            split_sides);
    });
}

TKV_API tkv_status_t tkv_attn_decode(tkv_context_t* ctx, const tkv_cache_t* cache,
                                     const tkv_decode_args_t* args)
{
    return guard([&] {
        TKV_CHECK(ctx && cache && args, TKV_ERR_INVALID_ARG, "null argument to tkv_attn_decode");
        TKV_CHECK(args->struct_size == sizeof(tkv_decode_args_t), TKV_ERR_ABI_MISMATCH,
                  "tkv_decode_args_t struct_size mismatch");
        TKV_CHECK(args->batch_size > 0, TKV_ERR_INVALID_ARG, "batch_size must be > 0");

        const TqDecodeMeta& m = ctx->dec_meta;
        const int batch_size = args->batch_size;
        const int num_qo_heads = ctx->num_q_heads;
        const int num_kv_heads = ctx->num_kv_heads;
        const int head_dim = ctx->head_dim;

        // Run the pure-C++ decode planner if num_splits == 0
        int num_splits = args->num_splits;
        int reduce_nchunk = m.reduce_nchunk;
        if (num_splits <= 0) {
            tkv_decode_plan_req_t preq{};
            preq.struct_size = sizeof(preq);
            preq.batch_size = batch_size;
            preq.max_seq_len = args->max_seq_len > 0 ? args->max_seq_len : 2048;
            preq.num_q_heads = num_qo_heads;
            preq.num_kv_heads = num_kv_heads;
            preq.head_dim = head_dim;
            preq.k_bits = ctx->k_bits;
            preq.v_bits = ctx->v_bits;
            preq.num_sms = ctx->num_sms;
            preq.sliding_window = args->sliding_window > 0 ? args->sliding_window : ctx->sliding_window;
            preq.block_m = 1;
            preq.mma_allowed = m.c_mma ? 1 : 0;
            preq.hpw_override = -1;
            preq.decode_length_heuristic = 1;
            preq.warp_reduce_max_splits = m.warp_reduce_max_splits;
            preq.reduce_nchunk = m.reduce_nchunk;
            preq.single_final_capable = m.c_single_final;
            tkv_decode_plan_t plan{};
            TKV_CHECK(tkv_plan_decode(&preq, &plan) == TKV_OK, TKV_ERR_INTERNAL, tkv_last_error());
            num_splits = plan.num_splits;
            reduce_nchunk = plan.reduce_nchunk;
        } else {
            const int rows = batch_size * num_qo_heads;
            reduce_nchunk = (rows * 2 >= ctx->num_sms) ? 1 : m.reduce_nchunk;
        }

        // Reusable partial_o [B, S, Hq, D] and partial_lse [B, S, Hq, 2]
        const size_t po_elems = (size_t)batch_size * num_splits * num_qo_heads * m.head_dim;
        const size_t pl_elems = (size_t)batch_size * num_splits * num_qo_heads * 2;
        ctx->partial_o.ensure(po_elems * sizeof(float));
        ctx->partial_lse.ensure(pl_elems * sizeof(float));

        float* po_ptr = static_cast<float*>(ctx->partial_o.ptr);
        float* pl_ptr = static_cast<float*>(ctx->partial_lse.ptr);

        const int po_s2 = m.head_dim;
        const int po_s1 = num_qo_heads * po_s2;
        const int po_s0 = num_splits * po_s1;
        const int pl_s2 = 2;
        const int pl_s1 = num_qo_heads * pl_s2;
        const int pl_s0 = num_splits * pl_s1;

        const int q_stride_h = head_dim;
        const int q_stride_n = num_qo_heads * head_dim;
        const int out_stride_h = head_dim;
        const int out_stride_n = num_qo_heads * head_dim;
        const int lse_stride_n = args->lse_out ? num_qo_heads : 0;

        int64_t token_stride = cache->token_stride_bytes;
        const int64_t page_stride = cache->page_stride_bytes;
        const int norm_stride = ctx->layout.norm_stride;
        if (norm_stride > 0) token_stride -= norm_stride;
        const int norm_pull = norm_stride > 0 ? (int)(token_stride - norm_stride) : 0;

        TqHostCodecTensors lt{
            static_cast<const float*>(ctx->k_centroids.ptr),
            static_cast<const float*>(ctx->v_centroids.ptr),
            ctx->layout.k_packed_off,
            ctx->layout.k_norm_off,
            ctx->layout.v_packed_off,
            ctx->layout.v_norm_off,
            ctx->layout.k_packed_dim,
            ctx->layout.v_packed_dim,
            norm_pull,
            args->vec_dequant ? 1 : 0,
            nullptr,  // ring_q
            nullptr,  // ring_s
            nullptr,  // ring_tag
            0,        // ring_w
            1,        // ring_entries
        };

        const TqHostSink sink{args->attn_sink, 0};
        const bool single_final = (m.c_single_final != 0) && (num_splits == 1);
        float* final_lse = (m.abi >= 5 || m.emit_lse) ? args->lse_out : nullptr;
        const TqHostFinal fin{
            single_final ? args->out : nullptr,
            out_stride_n,
            out_stride_h,
            sink,
            final_lse,
            lse_stride_n,
            nullptr,  // plan
            batch_size * num_kv_heads,
            nullptr,  // counter
            0,
            nullptr,  // out_gate
            0,
        };

        const int sw = args->sliding_window > 0 ? args->sliding_window : ctx->sliding_window;
        const cudaStream_t stream = static_cast<cudaStream_t>(args->stream);

        // Phase 1: Split-K Attend
        const dim3 grid1(batch_size * num_kv_heads * num_splits);
        const dim3 block1(m.bdx, m.c_block / m.bdx, 1);
        tkv_internal::launch_kernel(
            ctx->dec_kernels.k[kTqAttendCodec], ctx->dec_checked[kTqAttendCodec],
            ctx->dec_lib.file.c_str(), kTqAttendCodec, grid1, block1, m.c_smem, stream,
            static_cast<const void*>(args->q),
            static_cast<const uint8_t*>(cache->data),
            lt,
            args->page_indices,
            args->page_indptr,
            args->last_page_len,
            po_ptr,
            pl_ptr,
            token_stride,
            page_stride,
            num_kv_heads,
            head_dim,
            ctx->page_size,
            q_stride_n,
            q_stride_h,
            num_splits,
            po_s0, po_s1, po_s2,
            pl_s0, pl_s1, pl_s2,
            sw,
            static_cast<float*>(nullptr),  // aging_ptr
            0,                             // aging_window_start
            0,                             // w_track
            num_qo_heads,
            args->q_prescale,
            fin);

        if (single_final) return;

        // Phase 2: Split-K Reduce
        const int rows = batch_size * num_qo_heads;
        if (num_splits <= m.warp_reduce_max_splits) {
            constexpr int kWarpsPerBlock = 4;
            const int warps = rows * reduce_nchunk;
            const int role = select_reduce_role(
                m, reduce_nchunk == 1 ? kTqReduceWarp : kTqReduceWarpChunked, args->lse_out);
            tkv_internal::launch_kernel(
                ctx->dec_kernels.k[role], ctx->dec_checked[role], ctx->dec_lib.file.c_str(), role,
                dim3((warps + kWarpsPerBlock - 1) / kWarpsPerBlock), dim3(32, kWarpsPerBlock), 0,
                stream,
                static_cast<const float*>(po_ptr), static_cast<const float*>(pl_ptr),
                args->out, num_splits, num_qo_heads, reduce_nchunk, warps,
                po_s0, po_s1, po_s2, pl_s0, pl_s1, pl_s2,
                out_stride_n, out_stride_h, sink, args->lse_out, lse_stride_n,
                static_cast<const void*>(nullptr),  // plan_seq
                static_cast<const void*>(nullptr),  // gate_only
                0);                                 // gate_stride
        } else {
            constexpr int kRedWarps = 8;
            const int red_smem_bytes =
                (2 * kRedWarps + kRedWarps * 32 * (m.head_dim / 32 / reduce_nchunk))
                * (int)sizeof(float);
            const int role = select_reduce_role(
                m, reduce_nchunk == 1 ? kTqReduceSplit : kTqReduceSplitChunked, args->lse_out);
            tkv_internal::launch_kernel(
                ctx->dec_kernels.k[role], ctx->dec_checked[role], ctx->dec_lib.file.c_str(), role,
                dim3(rows * reduce_nchunk), dim3(32, kRedWarps), red_smem_bytes, stream,
                static_cast<const float*>(po_ptr), static_cast<const float*>(pl_ptr),
                args->out, num_splits, num_qo_heads,
                po_s0, po_s1, po_s2, pl_s0, pl_s1, pl_s2,
                out_stride_n, out_stride_h, sink, args->lse_out, lse_stride_n,
                static_cast<float*>(nullptr), static_cast<float*>(nullptr),
                0, 0, 0, 0, 0, 0, 0,
                static_cast<const void*>(nullptr),  // plan_seq
                static_cast<const void*>(nullptr),  // gate_only
                0);                                 // gate_stride
        }
    });
}

}  // extern "C"
