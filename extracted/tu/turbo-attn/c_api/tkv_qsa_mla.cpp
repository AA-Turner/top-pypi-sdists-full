// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City
//
// Phase 2: Standalone C++/CUDA QSA + MLA planners and kernel dispatchers for libtkv.so.
// Zero Python, zero PyTorch.

#include "tkv.h"
#include "tkv_devmod.hpp"

#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <memory>
#include <string>

#include "_tkv_aux_meta.h"
#include "_tkv_sparse_index_args.h"

struct tkv_qsa_mod {
    tkv_internal::Library lib;
    TkvTopkMeta m{};
    const void* k_select = nullptr;
    std::atomic<bool> checked_select{false};
};

struct tkv_mla_glue_mod {
    tkv_internal::Library lib;
    const void* k_gate = nullptr;
    const void* k_prep_q = nullptr;
    const void* k_rope = nullptr;
    std::atomic<bool> checked_gate{false};
    std::atomic<bool> checked_prep_q{false};
    std::atomic<bool> checked_rope{false};
};

namespace {

template <typename Fn>
tkv_status_t guard(Fn&& fn)
{
    tkv_internal::clear_error();
    try {
        fn();
        return TKV_OK;
    } catch (const tkv_internal::Error& e) {
        tkv_internal::set_error(e.what());
        return e.code;
    } catch (const std::exception& e) {
        tkv_internal::set_error(e.what());
        return TKV_ERR_INTERNAL;
    }
}

bool is_aux_kernel(const std::string& mangled, const char* name)
{
    const std::string id = tkv_internal::ident(name);
    if (mangled.rfind("_Z" + id, 0) == 0) return true;
    return mangled.rfind("_ZN", 0) == 0 && mangled.find(id + "E") != std::string::npos;
}

int32_t next_pow2_i32(int32_t n)
{
    if (n <= 1) return 1;
    int32_t p = 1;
    while (p < n) p <<= 1;
    return p;
}

int32_t mla_auto_num_splits(int32_t seq_len, int32_t num_seqs, int32_t num_sms, int32_t groups,
                            int32_t latent_mma)
{
    if (seq_len < 256) return 2;
    int32_t s_ctx = 128;
    if (seq_len < 1024) s_ctx = 4;
    else if (seq_len < 4096) s_ctx = 16;
    else if (seq_len < 16384) s_ctx = 32;
    else if (seq_len < 32768) s_ctx = 64;

    int32_t ns = std::max<int32_t>(1, num_seqs);
    int32_t s = std::max<int32_t>(2, s_ctx / ns);
    int32_t max_s_for_amort = std::max<int32_t>(2, seq_len / 256);
    int32_t target = std::min(std::max<int32_t>(2, num_sms / ns), max_s_for_amort);
    s = std::max(s, target);
    if (groups > 0 && latent_mma) {
        int32_t denom = ns * groups;
        int32_t want = (2 * num_sms + denom - 1) / denom;
        s = std::max(s, std::min(want, std::max<int32_t>(2, seq_len / 128)));
    }
    return s;
}

}  // namespace

extern "C" {

// ── QSA (Sparse Top-K + Union Valve) ──

TKV_API tkv_status_t tkv_qsa_mod_load(const char* sparse_topk_fatbin, tkv_qsa_mod_t** out_mod)
{
    return guard([&] {
        TKV_CHECK(sparse_topk_fatbin && out_mod, TKV_ERR_INVALID_ARG, "null qsa_mod_load args");
        auto mod = std::make_unique<tkv_qsa_mod>();
        mod->lib.load(sparse_topk_fatbin);
        tkv_internal::read_meta(mod->lib, "_Z27tkv_sparse_topk_meta_kernelIJ", TKV_AUX_META_END,
                                &mod->m);
        TKV_CHECK(mod->m.abi == TKV_AUX_META_ABI, TKV_ERR_ABI_MISMATCH,
                  "sparse_topk fatbin ABI mismatch");
        mod->k_select = mod->lib.find(
            [](const std::string& nm) { return is_aux_kernel(nm, "tq_sparse_topk_kernel"); },
            "tq_sparse_topk_kernel");
        *out_mod = mod.release();
    });
}

TKV_API void tkv_qsa_mod_destroy(tkv_qsa_mod_t* mod) { delete mod; }

TKV_API tkv_status_t tkv_qsa_sparse_topk_ids(tkv_qsa_mod_t* mod, const float* scores,
                                             const uint8_t* valid_bool, const void* live,
                                             int64_t* out_ids, int32_t rows, int32_t entries,
                                             int64_t score_stride, int64_t valid_stride,
                                             int64_t out_stride, int32_t k, int64_t base,
                                             int32_t index_order, int32_t live_is_i64,
                                             tkv_stream_t stream)
{
    return guard([&] {
        TKV_CHECK(mod && scores && out_ids && k > 0 && rows >= 0 && entries >= 0,
                  TKV_ERR_INVALID_ARG, "invalid sparse_topk_ids args");
        if (rows == 0) return;
        int32_t k_pow2 = next_pow2_i32(k);
        const size_t smem = (size_t)mod->m.max_bins * sizeof(unsigned int)
                            + (index_order ? 0 : (size_t)k_pow2 * sizeof(unsigned long long));
        TKV_CHECK(smem <= 48u * 1024u, TKV_ERR_INVALID_ARG, "sparse_topk smem exceeds 48 KiB");

        TqTopkArgs a{};
        a.scores = scores;
        a.valid = reinterpret_cast<const bool*>(valid_bool);
        a.live = live;
        a.out = out_ids;
        a.score_stride = score_stride;
        a.valid_stride = valid_bool ? valid_stride : 0;
        a.out_stride = out_stride;
        a.base = base;
        a.num_entries = entries;
        a.k = k;
        a.k_pow2 = k_pow2;
        a.index_order = index_order ? 1 : 0;
        a.live_is_i64 = (live != nullptr && live_is_i64) ? 1 : 0;

        tkv_internal::launch_kernel(
            mod->k_select, mod->checked_select, mod->lib.file.c_str(), kTopkSelect,
            dim3(rows), dim3(mod->m.threads), smem, static_cast<cudaStream_t>(stream), a);
    });
}

TKV_API int32_t tkv_qsa_union_valve_allow(float tile_union_ratio, float limit)
{
    return tile_union_ratio <= limit ? 1 : 0;
}

// ── MLA Decode Planner (1:1 port of tkv/runtime/mla/decode_tune.py) ──

TKV_API tkv_status_t tkv_plan_mla_decode(const tkv_mla_plan_req_t* req, tkv_mla_plan_t* out)
{
    return guard([&] {
        TKV_CHECK(req && out, TKV_ERR_INVALID_ARG, "null mla_plan_req");
        TKV_CHECK(req->struct_size == sizeof(tkv_mla_plan_req_t), TKV_ERR_ABI_MISMATCH,
                  "tkv_mla_plan_req_t struct_size mismatch");
        TKV_CHECK(req->num_heads > 0 && req->gqa_ratio > 0 && req->num_sms > 0,
                  TKV_ERR_INVALID_ARG, "invalid mla_plan_req");
        std::memset(out, 0, sizeof(*out));
        const int32_t head_groups = std::max<int32_t>(1, req->num_heads / req->gqa_ratio);
        const int32_t batch = std::max<int32_t>(1, req->batch_size);

        if (req->streamk_ready) {
            out->body = TKV_MLA_BODY_STREAMK;
            out->num_splits = 0;
            out->tile_tokens = 16;
            return;
        }
        if (req->wide_ready) {
            out->body = TKV_MLA_BODY_WIDE;
            const int32_t grid = std::max<int32_t>(1, batch * head_groups);
            const int32_t target = (2 * req->num_sms + grid - 1) / grid;
            out->num_splits = std::min<int32_t>(next_pow2_i32(std::max<int32_t>(1, target)), 256);
            out->tile_tokens = 16;
            return;
        }
        out->body = TKV_MLA_BODY_LATENT;
        out->num_splits = mla_auto_num_splits(
            req->max_seq_len, batch, req->num_sms, head_groups, req->latent_mma);
        out->tile_tokens = req->gqa_ratio;
    });
}

// ── MLA Native CUDA Glue Dispatcher (replaces Triton output_gate, query_rotation, rope) ──

TKV_API tkv_status_t tkv_mla_glue_load(const char* mla_glue_fatbin, tkv_mla_glue_mod_t** out_mod)
{
    return guard([&] {
        TKV_CHECK(mla_glue_fatbin && out_mod, TKV_ERR_INVALID_ARG, "null mla_glue_load args");
        auto mod = std::make_unique<tkv_mla_glue_mod>();
        mod->lib.load(mla_glue_fatbin);
        auto find_exact = [&](const char* name) {
            return mod->lib.find([&](const std::string& nm) { return nm == name; }, name);
        };
        mod->k_gate = find_exact("tkv_mla_output_gate_bf16_kernel");
        mod->k_prep_q = find_exact("tkv_mla_prepare_query_bf16_kernel");
        mod->k_rope = find_exact("tkv_mla_rope_bf16_kernel");
        *out_mod = mod.release();
    });
}

TKV_API void tkv_mla_glue_destroy(tkv_mla_glue_mod_t* mod) { delete mod; }

TKV_API tkv_status_t tkv_mla_output_gate_bf16(tkv_mla_glue_mod_t* mod, const void* value,
                                              const void* logits, void* output, int32_t tokens,
                                              int32_t heads, int32_t width, int64_t v_token,
                                              int64_t v_head, int64_t v_lane, int64_t g_token,
                                              int64_t g_head, int64_t g_lane, int32_t head_wise,
                                              tkv_stream_t stream)
{
    return guard([&] {
        TKV_CHECK(mod && value && logits && output, TKV_ERR_INVALID_ARG, "null mla_output_gate args");
        int64_t elems = (int64_t)tokens * heads * width;
        if (elems <= 0) return;
        const int work = ((width & 7) == 0) ? (width >> 3) : width;
        const int block = std::min(256, std::max(32, next_pow2_i32(work)));
        tkv_internal::launch_kernel(
            mod->k_gate, mod->checked_gate, mod->lib.file.c_str(), 0,
            dim3(tokens, heads), dim3(block), 0, static_cast<cudaStream_t>(stream),
            value, logits, output, elems, heads, width,
            v_token, v_head, v_lane, g_token, g_head, g_lane, head_wise ? 1 : 0);
    });
}

TKV_API tkv_status_t tkv_mla_prepare_query_bf16(tkv_mla_glue_mod_t* mod, const void* x,
                                                const void* pe, const float* scale, float* scaled,
                                                void* rotary, int32_t batch, int32_t heads,
                                                int32_t width, int32_t rope_width,
                                                int64_t xs0, int64_t xs1, int64_t xs2,
                                                int64_t ps0, int64_t ps1, int64_t ps2,
                                                int64_t ss, tkv_stream_t stream)
{
    return guard([&] {
        TKV_CHECK(mod && x && pe && scale && scaled && rotary, TKV_ERR_INVALID_ARG,
                  "null mla_prepare_query args");
        if (batch <= 0 || heads <= 0) return;
        int block = std::min(256, std::max(32, next_pow2_i32(std::max(width, rope_width))));
        tkv_internal::launch_kernel(
            mod->k_prep_q, mod->checked_prep_q, mod->lib.file.c_str(), 1,
            dim3(heads, batch), dim3(block), 0, static_cast<cudaStream_t>(stream),
            x, pe, scale, scaled, rotary, xs0, xs1, xs2, ps0, ps1, ps2, ss,
            heads, width, rope_width);
    });
}

TKV_API tkv_status_t tkv_mla_rope_bf16(tkv_mla_glue_mod_t* mod, const void* q, const void* k,
                                       const void* pos, const float* cos_t, const float* sin_t,
                                       void* out_q, void* out_k, int32_t n, int32_t heads,
                                       int32_t width, int32_t rotary, int64_t table_rows,
                                       int64_t q_row, int64_t q_head, int64_t k_row,
                                       int64_t pos_row, int64_t cos_row, int64_t sin_row,
                                       int32_t interleaved, int32_t pos_is_i64, tkv_stream_t stream)
{
    return guard([&] {
        TKV_CHECK(mod && q && k && pos && cos_t && sin_t && out_q && out_k, TKV_ERR_INVALID_ARG,
                  "null mla_rope args");
        if (n <= 0) return;
        int block = std::min(256, std::max(32, next_pow2_i32(std::max(width, rotary))));
        tkv_internal::launch_kernel(
            mod->k_rope, mod->checked_rope, mod->lib.file.c_str(), 2,
            dim3(n, heads + 1), dim3(block), 0, static_cast<cudaStream_t>(stream),
            q, k, pos, cos_t, sin_t, out_q, out_k, heads, width, rotary, table_rows,
            q_row, q_head, k_row, pos_row, cos_row, sin_row,
            interleaved ? 1 : 0, pos_is_i64 ? 1 : 0);
    });
}

}  // extern "C"
