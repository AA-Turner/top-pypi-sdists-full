// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City
//
// Phase 3: Standalone C++/CUDA KDA (Kimi Delta Attention) planner & dispatcher for libtkv.so.
// Zero Python, zero PyTorch.

#include "tkv.h"
#include "tkv_devmod.hpp"

#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <memory>
#include <string>

struct tkv_kda_mod {
    tkv_internal::Library lib;
    const void* k_decode = nullptr;
    const void* k_chain = nullptr;
    const void* k_conv4 = nullptr;
    const void* k_prefill_bf16 = nullptr;
    const void* k_prefill_fp16 = nullptr;
    std::atomic<bool> checked_decode{false};
    std::atomic<bool> checked_chain{false};
    std::atomic<bool> checked_conv4{false};
    std::atomic<bool> checked_prefill_bf16{false};
    std::atomic<bool> checked_prefill_fp16{false};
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

}  // namespace

extern "C" {

TKV_API tkv_status_t tkv_plan_kda_step(const tkv_kda_plan_req_t* req, tkv_kda_plan_t* out)
{
    return guard([&] {
        TKV_CHECK(req && out, TKV_ERR_INVALID_ARG, "null kda_plan_req");
        TKV_CHECK(req->struct_size == sizeof(tkv_kda_plan_req_t), TKV_ERR_ABI_MISMATCH,
                  "tkv_kda_plan_req_t struct_size mismatch");
        TKV_CHECK(req->key_dim > 0 && req->value_dim > 0 && req->batch_size > 0,
                  TKV_ERR_INVALID_ARG, "invalid kda_plan_req");
        std::memset(out, 0, sizeof(*out));
        constexpr int32_t kTokenTile = 32;  // matches kda_conv.py::TOKEN_TILE
        out->token_tile = kTokenTile;
        out->supports_fast_decode_logits = (req->key_dim == 128 && req->value_dim == 128) ? 1 : 0;
        if (req->max_tokens_per_seq <= 1 && out->supports_fast_decode_logits) {
            out->mode = TKV_KDA_MODE_DECODE_LOGITS;
            out->num_chunks = req->batch_size;
        } else if (req->max_tokens_per_seq <= 16 && out->supports_fast_decode_logits
                   && req->is_speculative) {
            out->mode = TKV_KDA_MODE_LINEAR_CHAIN;
            out->num_chunks = req->batch_size;
        } else {
            out->mode = TKV_KDA_MODE_CHUNKED_PREFILL;
            int32_t chunks_per_seq = std::max<int32_t>(1, (req->max_tokens_per_seq + kTokenTile - 1) / kTokenTile);
            out->num_chunks = req->batch_size * chunks_per_seq;
        }
    });
}

TKV_API tkv_status_t tkv_kda_mod_load(const char* kda_fatbin, tkv_kda_mod_t** out_mod)
{
    return guard([&] {
        TKV_CHECK(kda_fatbin && out_mod, TKV_ERR_INVALID_ARG, "null kda_mod_load args");
        auto mod = std::make_unique<tkv_kda_mod>();
        mod->lib.load(kda_fatbin);
        auto find_exact = [&](const char* name) {
            return mod->lib.find([&](const std::string& nm) { return nm == name; }, name);
        };
        mod->k_decode = find_exact("tkv_kda_decode_logits_bf16_kernel");
        mod->k_chain = find_exact("tkv_kda_linear_chain_bf16_kernel");
        mod->k_conv4 = find_exact("tkv_kda_causal_conv4_bf16_kernel");
        mod->k_prefill_bf16 = find_exact("tkv_kda_varlen_prefill_bf16_kernel");
        mod->k_prefill_fp16 = find_exact("tkv_kda_varlen_prefill_fp16_kernel");
        *out_mod = mod.release();
    });
}

TKV_API void tkv_kda_mod_destroy(tkv_kda_mod_t* mod) { delete mod; }

TKV_API tkv_status_t tkv_kda_decode_logits_bf16(
    tkv_kda_mod_t* mod, const void* q, const void* k, const void* v, const void* g,
    const void* beta, const float* a_log, const float* dt_bias, float* state, const void* slots,
    void* out, int32_t batch, int32_t h, int32_t hv, int32_t dk, int32_t dv,
    int64_t q_row, int64_t k_row, int64_t v_row, int64_t g_row,
    int64_t beta_row, int64_t beta_head, int64_t slot_stride, int64_t state_row,
    int32_t has_lower, float lower_bound, int32_t use_qk_l2norm, int32_t slots_is_i64,
    tkv_stream_t stream)
{
    return guard([&] {
        TKV_CHECK(mod && q && k && v && g && beta && a_log && dt_bias && state && slots && out,
                  TKV_ERR_INVALID_ARG, "null kda_decode_logits args");
        TKV_CHECK(dk == 128 && dv == 128 && hv % h == 0, TKV_ERR_UNSUPPORTED,
                  "kda_decode_logits requires DK=DV=128 and HV % H == 0");
        if (batch <= 0) return;
        constexpr int kWarpsPerBlock = 4;
        const int grid = batch * hv * (dv / kWarpsPerBlock);
        const float q_scale = 1.0f / std::sqrt((float)dk);
        tkv_internal::launch_kernel(
            mod->k_decode, mod->checked_decode, mod->lib.file.c_str(), 0,
            dim3(grid), dim3(32, kWarpsPerBlock), 0, static_cast<cudaStream_t>(stream),
            q, k, v, g, beta, a_log, dt_bias, state, slots, out,
            q_row, k_row, v_row, g_row, beta_row, beta_head, slot_stride, state_row,
            h, hv, dk, dv, has_lower ? 1 : 0, lower_bound, use_qk_l2norm ? 1 : 0, q_scale,
            slots_is_i64 ? 1 : 0);
    });
}

TKV_API tkv_status_t tkv_kda_linear_chain_bf16(
    tkv_kda_mod_t* mod, const void* q, const void* k, const void* v, const void* g,
    const void* beta, const float* a_log, const float* dt_bias, float* state, const void* slots,
    void* out, int32_t batch, int32_t t_steps, int32_t h, int32_t hv, int32_t dk, int32_t dv,
    int64_t q_seq, int64_t q_tok, int64_t k_seq, int64_t k_tok,
    int64_t v_seq, int64_t v_tok, int64_t g_seq, int64_t g_tok,
    int64_t b_seq, int64_t b_tok, int64_t slot_stride, int64_t state_row,
    int32_t has_lower, float lower_bound, int32_t use_qk_l2norm,
    int32_t write_back_state, int32_t slots_is_i64, tkv_stream_t stream)
{
    return guard([&] {
        TKV_CHECK(mod && q && k && v && g && beta && a_log && dt_bias && state && slots && out,
                  TKV_ERR_INVALID_ARG, "null kda_linear_chain args");
        TKV_CHECK(dk == 128 && dv == 128 && hv % h == 0, TKV_ERR_UNSUPPORTED,
                  "kda_linear_chain requires DK=DV=128 and HV % H == 0");
        if (batch <= 0 || t_steps <= 0) return;
        constexpr int kWarpsPerBlock = 4;
        const int grid = batch * hv * (dv / kWarpsPerBlock);
        const float q_scale = 1.0f / std::sqrt((float)dk);
        tkv_internal::launch_kernel(
            mod->k_chain, mod->checked_chain, mod->lib.file.c_str(), 1,
            dim3(grid), dim3(32, kWarpsPerBlock), 0, static_cast<cudaStream_t>(stream),
            q, k, v, g, beta, a_log, dt_bias, state, slots, out, t_steps,
            q_seq, q_tok, k_seq, k_tok, v_seq, v_tok, g_seq, g_tok, b_seq, b_tok,
            slot_stride, state_row, h, hv, dk, dv,
            has_lower ? 1 : 0, lower_bound, use_qk_l2norm ? 1 : 0, q_scale,
            write_back_state ? 1 : 0, slots_is_i64 ? 1 : 0);
    });
}

TKV_API tkv_status_t tkv_kda_causal_conv4_bf16(
    tkv_kda_mod_t* mod, const void* x, const void* w, const void* prior,
    const int32_t* cu_seqlens, const int32_t* slots, const uint8_t* has_initial, void* out,
    int32_t batch, int32_t total_tokens, int32_t channels,
    int64_t stride_x_t, int64_t stride_w_c, int64_t stride_prior_b, int64_t stride_prior_c,
    tkv_stream_t stream)
{
    return guard([&] {
        TKV_CHECK(mod && x && w && prior && cu_seqlens && slots && has_initial && out,
                  TKV_ERR_INVALID_ARG, "null kda_causal_conv4 args");
        if (total_tokens <= 0 || channels <= 0) return;
        constexpr int kBlock = 128;
        dim3 grid(total_tokens, (channels + kBlock - 1) / kBlock);
        tkv_internal::launch_kernel(
            mod->k_conv4, mod->checked_conv4, mod->lib.file.c_str(), 2,
            grid, dim3(kBlock), 0, static_cast<cudaStream_t>(stream),
            x, w, prior, cu_seqlens, slots, has_initial, out,
            batch, channels, stride_x_t, stride_w_c, stride_prior_b, stride_prior_c);
    });
}

TKV_API tkv_status_t tkv_kda_varlen_prefill(
    tkv_kda_mod_t* mod,
    const void* q, const void* k, const void* v, const void* g, const void* beta,
    const float* a_log, const float* dt_bias, float* state,
    const void* slots, const void* cu_seqlens, void* out,
    const int32_t* emit_table, float* emit_out,
    int32_t batch, int32_t h, int32_t hv, int32_t dk, int32_t dv,
    int64_t state_row, int32_t emit_rows, int64_t emit_stride, int32_t emit_lanes,
    int32_t has_lower, float lower_bound, int32_t use_qk_l2norm,
    int32_t io_dtype, int32_t beta_dtype, int32_t slots_is_i64, int32_t cu_is_i64,
    tkv_stream_t stream)
{
    return guard([&] {
        TKV_CHECK(mod && q && k && v && g && beta && a_log && state && slots && cu_seqlens && out,
                  TKV_ERR_INVALID_ARG, "null kda_varlen_prefill args");
        TKV_CHECK(dk == 128 && dv == 128 && hv % h == 0, TKV_ERR_UNSUPPORTED,
                  "kda_varlen_prefill requires DK=DV=128 and HV % H == 0");
        TKV_CHECK(io_dtype == 0 || io_dtype == 1, TKV_ERR_INVALID_ARG, "io_dtype must be 0 (bf16) or 1 (fp16)");
        TKV_CHECK(beta_dtype >= 0 && beta_dtype <= 2, TKV_ERR_INVALID_ARG, "beta_dtype must be 0/1/2");
        TKV_CHECK(emit_lanes >= 0 && emit_lanes <= 2, TKV_ERR_INVALID_ARG, "emit_lanes must be 0/1/2");
        if (batch <= 0) return;
        constexpr int kWarpsPerBlock = 8;
        const int grid = batch * hv * (dv / kWarpsPerBlock);
        const float q_scale = 1.0f / std::sqrt((float)dk);
        const void* kern = (io_dtype == 0) ? mod->k_prefill_bf16 : mod->k_prefill_fp16;
        auto& checked = (io_dtype == 0) ? mod->checked_prefill_bf16 : mod->checked_prefill_fp16;
        const int kidx = (io_dtype == 0) ? 3 : 4;
        tkv_internal::launch_kernel(
            kern, checked, mod->lib.file.c_str(), kidx,
            dim3(grid), dim3(32, kWarpsPerBlock), 0, static_cast<cudaStream_t>(stream),
            q, k, v, g, beta, a_log, dt_bias, state, slots, cu_seqlens, out,
            emit_table, emit_out,
            h, hv, dk, dv, state_row, emit_rows, emit_stride, emit_lanes,
            has_lower ? 1 : 0, lower_bound, use_qk_l2norm ? 1 : 0, q_scale,
            beta_dtype, slots_is_i64 ? 1 : 0, cu_is_i64 ? 1 : 0);
    });
}

}  // extern "C"
