// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// The decode's torch side, compiled once per torch build
// (tkv/kernels/_devmod.py, ``decode_host``). A variant's kernels come from
// its device-only fatbin, built with no torch; this module loads it as a
// CUDA library and serves today's entry points over the shared launch
// pipeline (_turbo_attn_decode_host.h), which launches the kernels with
// cudaLaunchKernel on torch's current stream.
//
// What a call costs is what the in-process extension's call costs: the
// entries are bound as plain functions with the extension's signatures, and
// the pipeline is the same code. Loading is lazy and host-only (the
// constants are read off the meta kernel's name, the kernels by name), so a
// GPU-less bake can name a variant and a variant first used inside CUDA-graph
// capture loads without touching a stream.
#pragma once

#include <torch/extension.h>
#include <torch/csrc/utils/pybind.h>
#include <pybind11/stl.h>
#include <cuda_runtime_api.h>

#include <memory>
#include <mutex>
#include <string>
#include <vector>

#include "_tkv_devmod_library.h"
#include "_turbo_attn_decode_host.h"

namespace tkv_decode_adapter {

// ── names of the kernels a role is ──────────────────────────────────
// The Itanium mangling of a kernel template's name and arguments, up to the
// end of its argument list: a prefix exactly one kernel of a module has.
using tkv_devmod::ident;
std::string tint(int v)
{
    return v < 0 ? "Lin" + std::to_string(-v) + "E" : "Li" + std::to_string(v) + "E";
}
std::string tbool(bool b) { return b ? "Lb1E" : "Lb0E"; }
std::string kernel(const char* name, const std::string& args)
{
    return "_Z" + ident(name) + "I" + args + "E";
}

std::string role_prefix(const TqDecodeMeta& m, int role)
{
    const std::string rp = m.swa ? ident("RangePolicy_SWA") : ident("RangePolicy_FullAttention");
    const int hd = m.head_dim;
    // Before meta ABI 5 a build's reduces were of one form, its emit_lse; from 5 the plain
    // roles are the forms that write no LSE and the *Lse roles the forms that do.
    const bool lse = m.abi < 5 && m.emit_lse != 0;
    switch (role) {
    case kTqAttendCodec:
        return kernel("tq_decode_unified_splitk_kernel", ident("TkvDecodeLoader") + rp);
    case kTqAttendBypass:
        return kernel("tq_decode_unified_splitk_kernel",
                      ident("BypassDecodeLoaderT") + "I"
                          + (m.io_fp16 ? ident("__half") : ident("__nv_bfloat16")) + "E" + rp);
    case kTqAttendHeadpack:
        return kernel("tq_decode_headpack_splitk_kernel", rp);
    case kTqReduceWarpLse:
        if (m.abi >= 11)
            return kernel("tq_splitk_reduce_kernel_warp",
                          tint(hd) + tint(hd / 32) + tint(m.warp_reduce_max_splits));
        return kernel("tq_splitk_reduce_kernel_warp",
                      tint(hd) + tbool(true) + tint(hd / 32) + tint(m.warp_reduce_max_splits));
    case kTqReduceWarpChunkedLse:
        if (m.abi >= 11)
            return kernel("tq_splitk_reduce_kernel_warp",
                          tint(hd) + tint(hd / 32 / m.reduce_nchunk)
                              + tint(m.warp_reduce_max_splits));
        return kernel("tq_splitk_reduce_kernel_warp",
                      tint(hd) + tbool(true) + tint(hd / 32 / m.reduce_nchunk)
                          + tint(m.warp_reduce_max_splits));
    case kTqReduceSplitLse:
        if (m.abi >= 11)
            return kernel("tq_splitk_reduce_kernel_split", tint(hd) + tint(1) + tbool(false));
        return kernel("tq_splitk_reduce_kernel_split", tint(hd) + tbool(true) + tint(1) + tbool(false));
    case kTqReduceSplitChunkedLse:
        if (m.abi >= 11)
            return kernel("tq_splitk_reduce_kernel_split",
                          tint(hd) + tint(m.reduce_nchunk) + tbool(false));
        return kernel("tq_splitk_reduce_kernel_split",
                      tint(hd) + tbool(true) + tint(m.reduce_nchunk) + tbool(false));
    case kTqReduceMlaRoundedFloatLse:
        if (m.abi >= 11)
            return kernel("tq_splitk_reduce_kernel_split",
                          tint(hd) + tint(m.reduce_nchunk) + tint(kTqRoundedFloatStore));
        return kernel("tq_splitk_reduce_kernel_split",
                      tint(hd) + tbool(true) + tint(m.reduce_nchunk) + tint(kTqRoundedFloatStore));
    case kTqMtpReduceLse:
        if (m.abi >= 11)
            return kernel("tq_splitk_reduce_kernel_split_mtp", tint(hd));
        return kernel("tq_splitk_reduce_kernel_split_mtp",
                      tint(hd) + tint(m.abi >= 9 ? 1 : m.reduce_nwarps) + tbool(true));
    case kTqMtpReduce4:
        if (m.abi >= 11)
            return kernel("tq_splitk_reduce_kernel_split_mtp", tint(hd));
        return kernel("tq_splitk_reduce_kernel_split_mtp", tint(hd) + tint(4) + tbool(false));
    case kTqMtpReduce4Lse:
        if (m.abi >= 11)
            return kernel("tq_splitk_reduce_kernel_split_mtp", tint(hd));
        return kernel("tq_splitk_reduce_kernel_split_mtp", tint(hd) + tint(4) + tbool(true));
    case kTqMtpReduce8:
        if (m.abi >= 11)
            return kernel("tq_splitk_reduce_kernel_split_mtp", tint(hd));
        return kernel("tq_splitk_reduce_kernel_split_mtp", tint(hd) + tint(8) + tbool(false));
    case kTqMtpReduce8Lse:
        if (m.abi >= 11)
            return kernel("tq_splitk_reduce_kernel_split_mtp", tint(hd));
        return kernel("tq_splitk_reduce_kernel_split_mtp", tint(hd) + tint(8) + tbool(true));
    case kTqReduceWarp:
        if (m.abi >= 11)
            return kernel("tq_splitk_reduce_kernel_warp",
                          tint(hd) + tint(hd / 32) + tint(m.warp_reduce_max_splits));
        return kernel("tq_splitk_reduce_kernel_warp",
                      tint(hd) + tbool(lse) + tint(hd / 32) + tint(m.warp_reduce_max_splits));
    case kTqReduceWarpChunked:
        if (m.abi >= 11)
            return kernel("tq_splitk_reduce_kernel_warp",
                          tint(hd) + tint(hd / 32 / m.reduce_nchunk)
                              + tint(m.warp_reduce_max_splits));
        return kernel("tq_splitk_reduce_kernel_warp",
                      tint(hd) + tbool(lse) + tint(hd / 32 / m.reduce_nchunk)
                          + tint(m.warp_reduce_max_splits));
    case kTqReduceSplit:
        if (m.abi >= 11)
            return kernel("tq_splitk_reduce_kernel_split", tint(hd) + tint(1) + tbool(false));
        return kernel("tq_splitk_reduce_kernel_split", tint(hd) + tbool(lse) + tint(1) + tbool(false));
    case kTqReduceSplitChunked:
        if (m.abi >= 11)
            return kernel("tq_splitk_reduce_kernel_split",
                          tint(hd) + tint(m.reduce_nchunk) + tbool(false));
        return kernel("tq_splitk_reduce_kernel_split",
                      tint(hd) + tbool(lse) + tint(m.reduce_nchunk) + tbool(false));
    case kTqReduceSplitRot:
        if (m.abi >= 11)
            return kernel("tq_splitk_reduce_rot_kernel", tint(hd));
        return kernel("tq_splitk_reduce_rot_kernel", tint(hd) + tbool(lse));
    case kTqReduceMlaRoundedFloat:
        if (m.abi >= 11)
            return kernel("tq_splitk_reduce_kernel_split",
                          tint(hd) + tint(m.reduce_nchunk) + tint(kTqRoundedFloatStore));
        return kernel("tq_splitk_reduce_kernel_split",
                      tint(hd) + tbool(lse) + tint(m.reduce_nchunk) + tint(kTqRoundedFloatStore));
    case kTqReduceGroup:
        if (m.abi >= 11)
            return kernel("tq_splitk_reduce_kernel_split", tint(hd) + tint(1) + tbool(true));
        return kernel("tq_splitk_reduce_kernel_split", tint(hd) + tbool(false) + tint(1) + tbool(true));
    case kTqOscarRows:
        return kernel("tq_oscar_rotate_rows_kernel", tint(hd));
    case kTqOscarWide:
        return kernel("tq_oscar_rotate_rows_wide_kernel", tint(hd));
    case kTqMtpAttendCodec:
    case kTqMtpAttendBypass:
    case kTqMtpAttendCodecSwa:
    case kTqMtpAttendBypassSwa: {
        const bool is_codec = role == kTqMtpAttendCodec || role == kTqMtpAttendCodecSwa;
        const bool is_swa = role == kTqMtpAttendCodecSwa || role == kTqMtpAttendBypassSwa;
        const std::string loader = is_codec
            ? ident("TkvDecodeLoader")
            : ident("BypassDecodeLoaderT") + "I"
                  + (m.io_fp16 ? ident("__half") : ident("__nv_bfloat16")) + "E";
        const std::string policy =
            ident("OutputPolicy_MTP") + "I" + tint(m.block_m) + tint(m.mtp_row_tile) + "E";
        return kernel(is_codec && m.c_streamk ? "tq_verify_streamk_gqa_kernel"
                                              : "tq_decode_unified_splitk_mtp_kernel",
                      loader + (is_swa ? ident("RangePolicy_SWA") : rp) + policy);
    }
    case kTqMtpAgingSum:
        return kernel("tq_verify_wide_aging_sum", rp + tint(m.block_m));
    case kTqMtpAgingSumSwa:
        return kernel("tq_verify_wide_aging_sum", ident("RangePolicy_SWA") + tint(m.block_m));
    case kTqMtpReduce:
        if (m.abi >= 11)
            return kernel("tq_splitk_reduce_kernel_split_mtp", tint(hd));
        return kernel("tq_splitk_reduce_kernel_split_mtp",
                      tint(hd) + tint(m.abi >= 9 ? 1 : m.reduce_nwarps) + tbool(lse));
    case kTqAttendMla:
        return kernel(m.sl_streamk ? "tq_decode_streamk_kernel" : "tq_decode_unified_splitk_kernel",
                      ident("MlaDecodeLoader") + rp);
    case kTqAttendLatentMqa:
        return kernel("tq_decode_unified_splitk_kernel", ident("BypassLatentMqaDecodeLoader") + rp);
    case kTqMtpAttendMla:
    case kTqMtpAttendMlaSwa: {
        const std::string mla_rp = role == kTqMtpAttendMlaSwa ? ident("RangePolicy_SWA") : rp;
        if (m.sl_streamk)
            return kernel("tq_decode_streamk_kernel", ident("MlaDecodeLoader") + mla_rp);
        return kernel("tq_decode_unified_splitk_mtp_kernel",
                      ident("MlaDecodeLoader") + mla_rp + ident("OutputPolicy_MTP") + "I"
                          + tint(m.block_m) + tint(m.mtp_row_tile) + "E");
    }
    }
    return {};
}

// The roles a build must have. An MTP build (block_m > 1) holds its MTP
// kernels alone; a single-token build its single-token ones. The
// shared-latent builds reduce with the block kernels alone.
bool role_needed(const TqDecodeMeta& m, int role)
{
    const bool mtp = m.block_m > 1;
    switch (role) {
    case kTqReduceWarpLse: return m.abi >= 5 && role_needed(m, kTqReduceWarp);
    case kTqReduceWarpChunkedLse: return m.abi >= 5 && role_needed(m, kTqReduceWarpChunked);
    case kTqReduceSplitLse: return m.abi >= 5 && role_needed(m, kTqReduceSplit);
    case kTqReduceSplitChunkedLse: return m.abi >= 5 && role_needed(m, kTqReduceSplitChunked);
    case kTqReduceMlaRoundedFloatLse: return m.abi >= 5 && role_needed(m, kTqReduceMlaRoundedFloat);
    case kTqMtpReduceLse: return m.abi >= 5 && role_needed(m, kTqMtpReduce);
    case kTqMtpReduce4:
    case kTqMtpReduce8:
    case kTqMtpReduce4Lse:
    case kTqMtpReduce8Lse: return m.abi >= 9 && mtp;
    case kTqMtpAttendCodecSwa: return m.abi >= 10 && role_needed(m, kTqMtpAttendCodec);
    case kTqMtpAttendBypassSwa: return m.abi >= 10 && role_needed(m, kTqMtpAttendBypass);
    case kTqMtpAgingSumSwa: return m.abi >= 10 && role_needed(m, kTqMtpAgingSum);
    case kTqMtpAttendMlaSwa: return m.abi >= 10 && role_needed(m, kTqMtpAttendMla);
    case kTqReduceWarp:
    case kTqReduceWarpChunked: return !mtp && (m.codec != 0 || m.bypass != 0);
    case kTqReduceSplitRot:
        return !mtp && m.relbias != 0 && m.head_dim == 128 && m.logical_head_dim == 128
               && (m.codec != 0 || m.bypass != 0);
    case kTqReduceMlaRoundedFloat: return m.abi >= 4 && !mtp && m.mla != 0;
    case kTqAttendMla: return !mtp && m.mla != 0;
    case kTqAttendLatentMqa: return !mtp && m.latent_mqa != 0;
    case kTqMtpAttendMla: return mtp && m.mla != 0;
    case kTqOscarRows: return m.codec != 0;
    case kTqOscarWide: return m.codec != 0 && m.head_dim <= 256;
    case kTqMtpAttendCodec: return mtp && m.codec != 0;
    case kTqMtpAttendBypass: return mtp && m.bypass != 0;
    case kTqMtpAgingSum: return mtp && m.codec != 0 && m.cm_wide != 0 && m.emit_aging != 0;
    case kTqMtpReduce: return mtp;
    case kTqAttendCodec: return !mtp && m.codec != 0;
    case kTqAttendBypass: return !mtp && m.bypass != 0;
    case kTqAttendHeadpack: return !mtp && m.headpack != 0;
    default: return !mtp;
    }
}

// _Z21tq_decode_meta_kernelIJLi1ELi0E...EEvv: the fields in encoding order,
// then TQ_DECODE_META_END.
const char kMetaKernel[] = "_Z21tq_decode_meta_kernelIJ";

// ── a device-only module as a launch-pipeline variant ───────────────
struct Module : tq_host::Variant {
    std::once_flag once;
    tkv_devmod::Library lib;
    // The build the caller asked for is an ALiBi build / a relative-bias build.
    bool alibi = false;
    bool relbias = false;

    void load()
    {
        lib.file = file;
        lib.load();
        tkv_devmod::read_meta(lib, kMetaKernel, TQ_DECODE_META_END, &m);
        TORCH_CHECK(m.abi == 3 || m.abi == 4 || m.abi == TQ_DECODE_META_ABI, "tkv decode: ", file, " speaks meta ABI ", m.abi,
                    ", this adapter ", TQ_DECODE_META_ABI,
                    "; the module and this adapter were built from different trees");
        TORCH_CHECK(bool(m.alibi) == alibi, "tkv decode: ", file, (m.alibi ? " is" : " is not"),
                    " an ALiBi build, and its entries were bound as the other");
        TORCH_CHECK(bool(m.relbias) == relbias, "tkv decode: ", file,
                    (m.relbias ? " is" : " is not"),
                    " a relative-bias build, and its entries were bound as the other");
        for (int role = 0; role < kTqRoleCount; ++role) {
            if (!role_needed(m, role)) continue;
            const std::string prefix = role_prefix(m, role);
            k.k[role] = lib.find([&](const std::string& nm) { return nm.rfind(prefix, 0) == 0; },
                                 "role " + std::to_string(role) + " (" + prefix + ")");
        }
        if (m.codec && m.block_m == 1) {
            cudaFuncAttributes fa{};
            TORCH_CHECK(cudaFuncGetAttributes(&fa, k.k[kTqAttendCodec]) == cudaSuccess,
                        "tkv decode: cudaFuncGetAttributes: ", cudaGetErrorString(cudaGetLastError()));
            attend_static_smem = (int)fa.sharedSizeBytes;
        }
    }

    const tq_host::Variant& ready()
    {
        std::call_once(once, [this] { load(); });
        return *this;
    }
};

// The entries' parameters, as the in-process extension binds them
// (turbo_attn_decode.py, _UNIFIED_CPP_HEADER), and their names, in order.
#define TQ_CODEC_PARAMS                                                                   \
    torch::Tensor q, torch::Tensor kv_cache, torch::Tensor k_centroids,                   \
        torch::Tensor v_centroids, torch::Tensor page_indices, torch::Tensor page_indptr, \
        torch::Tensor last_page_len, int num_kv_heads, int page_size, int k_packed_off,   \
        int k_norm_off, int v_packed_off, int v_norm_off, int k_packed_dim,               \
        int v_packed_dim, int num_splits, c10::optional<torch::Tensor> out_opt,           \
        int sliding_window, c10::optional<torch::Tensor> aging_scores_out_opt,            \
        int aging_window_start, int w_track, c10::optional<torch::Tensor> lse_out_opt,    \
        c10::optional<torch::Tensor> attn_sink_opt,                                       \
        c10::optional<torch::Tensor> q_prescale_opt,                                      \
        c10::optional<torch::Tensor> oscar_q_opt,                                         \
        c10::optional<torch::Tensor> oscar_out_opt, int vec_dequant, int reduce_groups,   \
        c10::optional<torch::Tensor> ring_q_opt, c10::optional<torch::Tensor> ring_s_opt, \
        c10::optional<torch::Tensor> ring_tag_opt, int ring_w, int ring_entries,          \
        bool q_prerotated, int norm_stride, c10::optional<torch::Tensor> plan_opt
#define TQ_CODEC_ARGS                                                                      \
    q, kv_cache, k_centroids, v_centroids, page_indices, page_indptr, last_page_len,       \
        num_kv_heads, page_size, k_packed_off, k_norm_off, v_packed_off, v_norm_off,       \
        k_packed_dim, v_packed_dim, num_splits, out_opt, sliding_window,                   \
        aging_scores_out_opt, aging_window_start, w_track, lse_out_opt, attn_sink_opt,     \
        q_prescale_opt, oscar_q_opt, oscar_out_opt, vec_dequant, reduce_groups, ring_q_opt, \
        ring_s_opt, ring_tag_opt, ring_w, ring_entries, q_prerotated, norm_stride, plan_opt
#define TQ_BYPASS_PARAMS                                                                  \
    torch::Tensor q, torch::Tensor kv_cache, torch::Tensor page_indices,                  \
        torch::Tensor page_indptr, torch::Tensor last_page_len, int num_kv_heads,         \
        int page_size, int k_off, int v_off, int num_splits,                              \
        c10::optional<torch::Tensor> out_opt, int sliding_window,                         \
        c10::optional<torch::Tensor> lse_out_opt,                                         \
        c10::optional<torch::Tensor> attn_sink_opt,                                       \
        c10::optional<torch::Tensor> q_prescale_opt, int reduce_groups,                   \
        c10::optional<torch::Tensor> plan_opt, float q_scale
#define TQ_BYPASS_ARGS                                                                    \
    q, kv_cache, page_indices, page_indptr, last_page_len, num_kv_heads, page_size, k_off, \
        v_off, num_splits, out_opt, sliding_window, lse_out_opt, attn_sink_opt,           \
        q_prescale_opt, reduce_groups, plan_opt, q_scale

// The module, checked to have the entry a call asks for.
#define TQ_MTP_CODEC_PARAMS                                                               \
    torch::Tensor q, torch::Tensor kv_cache, torch::Tensor k_centroids,                   \
        torch::Tensor v_centroids, torch::Tensor page_indices, torch::Tensor page_indptr, \
        torch::Tensor last_page_len, int num_kv_heads, int page_size, int k_packed_off,   \
        int k_norm_off, int v_packed_off, int v_norm_off, int k_packed_dim,               \
        int v_packed_dim, int num_splits, c10::optional<torch::Tensor> out_opt,           \
        int sliding_window, c10::optional<torch::Tensor> aging_scores_out_opt,            \
        int aging_window_start, int w_track, c10::optional<torch::Tensor> lse_out_opt,    \
        c10::optional<torch::Tensor> attn_sink_opt,                                       \
        c10::optional<torch::Tensor> q_prescale_opt,                                      \
        c10::optional<torch::Tensor> oscar_q_opt,                                         \
        c10::optional<torch::Tensor> oscar_out_opt, int vec_dequant,                      \
        c10::optional<torch::Tensor> ring_q_opt, c10::optional<torch::Tensor> ring_s_opt, \
        c10::optional<torch::Tensor> ring_tag_opt, int ring_w, int ring_entries,          \
        int norm_stride, int reduce_nwarps,                                               \
        c10::optional<torch::Tensor> page_token_mask_opt
#define TQ_MTP_CODEC_ARGS                                                                  \
    q, kv_cache, k_centroids, v_centroids, page_indices, page_indptr, last_page_len,       \
        num_kv_heads, page_size, k_packed_off, k_norm_off, v_packed_off, v_norm_off,       \
        k_packed_dim, v_packed_dim, num_splits, out_opt, sliding_window,                   \
        aging_scores_out_opt, aging_window_start, w_track, lse_out_opt, attn_sink_opt,     \
        q_prescale_opt, oscar_q_opt, oscar_out_opt, vec_dequant, ring_q_opt, ring_s_opt,   \
        ring_tag_opt, ring_w, ring_entries, norm_stride, reduce_nwarps,                    \
        page_token_mask_opt
#define TQ_MTP_BYPASS_PARAMS                                                              \
    torch::Tensor q, torch::Tensor kv_cache, torch::Tensor page_indices,                  \
        torch::Tensor page_indptr, torch::Tensor last_page_len, int num_kv_heads,         \
        int page_size, int k_off, int v_off, int num_splits,                              \
        c10::optional<torch::Tensor> out_opt, int sliding_window,                         \
        c10::optional<torch::Tensor> lse_out_opt,                                         \
        c10::optional<torch::Tensor> attn_sink_opt,                                       \
        c10::optional<torch::Tensor> q_prescale_opt, float q_scale, int reduce_nwarps
#define TQ_MTP_BYPASS_ARGS                                                                \
    q, kv_cache, page_indices, page_indptr, last_page_len, num_kv_heads, page_size, k_off, \
        v_off, num_splits, out_opt, sliding_window, lse_out_opt, attn_sink_opt,           \
        q_prescale_opt, q_scale, reduce_nwarps

#define TQ_MLA_PARAMS                                                                    \
    torch::Tensor q, torch::Tensor kv_cache, torch::Tensor k_centroids,                  \
        torch::Tensor page_indices, torch::Tensor page_indptr,                           \
        torch::Tensor last_page_len, int num_kv_heads, int page_size, int k_packed_off,  \
        int k_norm_off, int rope_off, int k_packed_dim, double scale, int num_splits,    \
        c10::optional<torch::Tensor> out_opt, int sliding_window,                        \
        c10::optional<torch::Tensor> lse_out_opt, c10::optional<torch::Tensor> attn_sink_opt
#define TQ_MLA_ARGS                                                                       \
    q, kv_cache, k_centroids, page_indices, page_indptr, last_page_len, num_kv_heads,     \
        page_size, k_packed_off, k_norm_off, rope_off, k_packed_dim, scale, num_splits,   \
        out_opt, sliding_window, lse_out_opt, attn_sink_opt
#define TQ_LATENT_MQA_PARAMS                                                             \
    torch::Tensor q, torch::Tensor kv_cache, torch::Tensor page_indices,                 \
        torch::Tensor page_indptr, torch::Tensor last_page_len, int num_kv_heads,        \
        int page_size, int nope_off, int scale_off, int rope_off, int nope_dim, int group, \
        double scale, int num_splits, c10::optional<torch::Tensor> out_opt,              \
        int sliding_window, c10::optional<torch::Tensor> lse_out_opt,                    \
        c10::optional<torch::Tensor> attn_sink_opt, int reduce_groups
#define TQ_LATENT_MQA_ARGS                                                                \
    q, kv_cache, page_indices, page_indptr, last_page_len, num_kv_heads, page_size,      \
        nope_off, scale_off, rope_off, nope_dim, group, scale, num_splits, out_opt,       \
        sliding_window, lse_out_opt, attn_sink_opt, reduce_groups

enum EntryKind { kCodec, kBypass, kMla, kLatentMqa };

const tq_host::Variant& entry_ready(Module& mod, EntryKind kind, bool mtp)
{
    static const char* const kNames[] = {"codec", "bypass", "MLA", "latent-MQA"};
    const tq_host::Variant& v = mod.ready();
    const int has = kind == kCodec ? v.m.codec
                  : kind == kBypass ? v.m.bypass
                  : kind == kMla ? v.m.mla
                                 : v.m.latent_mqa;
    TORCH_CHECK(has && (v.m.block_m > 1) == mtp, "tkv decode: ", v.file, " has no ",
                mtp ? "MTP " : "single-token ", kNames[kind], " decode entry");
    return v;
}

// `path`'s entry points: the single-token and the MTP ones, of which the
// build serves those of its loader and block_m. `alibi` is the build's: an
// ALiBi build's entries take the per-query-head slopes last, a relative-bias
// build's the factors and the table, as its in-process extension's do.
py::object bind(const std::string& path, bool alibi, const std::vector<std::string>& entries,
                bool relbias)
{
    auto mod = std::make_shared<Module>();
    mod->file = path;
    mod->alibi = alibi;
    mod->relbias = relbias;
    py::dict attrs;
    attrs["__file__"] = path;
    if (relbias) {
        // The factors [T, Hq, 16] and the table [16, E] last, as the in-process extension's do.
        attrs["tq_decode_unified_splitk"] = py::cpp_function(torch::wrap_pybind_function(
            [mod](TQ_CODEC_PARAMS, c10::optional<torch::Tensor> rel_bias_r_opt,
                  c10::optional<torch::Tensor> rel_bias_p_opt,
                  c10::optional<torch::Tensor> rot_opt, c10::optional<torch::Tensor> gate_opt) {
                return tq_host::decode_codec(entry_ready(*mod, kCodec, false), TQ_CODEC_ARGS,
                                             c10::nullopt, rel_bias_r_opt, rel_bias_p_opt, rot_opt, gate_opt);
            }));
        attrs["tq_decode_unified_splitk_bypass"] = py::cpp_function(torch::wrap_pybind_function(
            [mod](TQ_BYPASS_PARAMS, c10::optional<torch::Tensor> rel_bias_r_opt,
                  c10::optional<torch::Tensor> rel_bias_p_opt,
                  c10::optional<torch::Tensor> rot_opt, c10::optional<torch::Tensor> gate_opt) {
                return tq_host::decode_bypass(entry_ready(*mod, kBypass, false), TQ_BYPASS_ARGS,
                                              c10::nullopt, rel_bias_r_opt, rel_bias_p_opt, rot_opt, gate_opt);
            }));
        attrs["tq_decode_splitk_mtp"] = py::cpp_function(torch::wrap_pybind_function(
            [mod](TQ_MTP_CODEC_PARAMS, c10::optional<torch::Tensor> rel_bias_r_opt,
                  c10::optional<torch::Tensor> rel_bias_p_opt,
                  c10::optional<torch::Tensor> rot_opt, c10::optional<torch::Tensor> gate_opt) {
                return tq_host::decode_mtp_codec(entry_ready(*mod, kCodec, true), TQ_MTP_CODEC_ARGS,
                                                 c10::nullopt, rel_bias_r_opt, rel_bias_p_opt, rot_opt, gate_opt);
            }));
        attrs["tq_decode_splitk_mtp_bypass"] = py::cpp_function(torch::wrap_pybind_function(
            [mod](TQ_MTP_BYPASS_PARAMS, c10::optional<torch::Tensor> rel_bias_r_opt,
                  c10::optional<torch::Tensor> rel_bias_p_opt,
                  c10::optional<torch::Tensor> rot_opt, c10::optional<torch::Tensor> gate_opt) {
                return tq_host::decode_mtp_bypass(entry_ready(*mod, kBypass, true),
                                                  TQ_MTP_BYPASS_ARGS, c10::nullopt, rel_bias_r_opt,
                                                  rel_bias_p_opt, rot_opt, gate_opt);
            }));
    } else if (alibi) {
        attrs["tq_decode_unified_splitk"] = py::cpp_function(torch::wrap_pybind_function(
            [mod](TQ_CODEC_PARAMS, c10::optional<torch::Tensor> alibi_slopes_opt) {
                return tq_host::decode_codec(entry_ready(*mod, kCodec, false), TQ_CODEC_ARGS, alibi_slopes_opt,
                                           c10::nullopt, c10::nullopt);
            }));
        attrs["tq_decode_unified_splitk_bypass"] = py::cpp_function(torch::wrap_pybind_function(
            [mod](TQ_BYPASS_PARAMS, c10::optional<torch::Tensor> alibi_slopes_opt) {
                return tq_host::decode_bypass(entry_ready(*mod, kBypass, false), TQ_BYPASS_ARGS, alibi_slopes_opt,
                                            c10::nullopt, c10::nullopt);
            }));
        attrs["tq_decode_splitk_mtp"] = py::cpp_function(torch::wrap_pybind_function(
            [mod](TQ_MTP_CODEC_PARAMS, c10::optional<torch::Tensor> alibi_slopes_opt) {
                return tq_host::decode_mtp_codec(entry_ready(*mod, kCodec, true), TQ_MTP_CODEC_ARGS,
                                                 alibi_slopes_opt, c10::nullopt,
                                                 c10::nullopt);
            }));
        attrs["tq_decode_splitk_mtp_bypass"] = py::cpp_function(torch::wrap_pybind_function(
            [mod](TQ_MTP_BYPASS_PARAMS, c10::optional<torch::Tensor> alibi_slopes_opt) {
                return tq_host::decode_mtp_bypass(entry_ready(*mod, kBypass, true),
                                                  TQ_MTP_BYPASS_ARGS, alibi_slopes_opt,
                                                  c10::nullopt, c10::nullopt);
            }));
    } else {
        attrs["tq_decode_splitk_mtp"] = py::cpp_function(torch::wrap_pybind_function(
            [mod](TQ_MTP_CODEC_PARAMS) {
                return tq_host::decode_mtp_codec(entry_ready(*mod, kCodec, true), TQ_MTP_CODEC_ARGS,
                                                 c10::nullopt, c10::nullopt, c10::nullopt);
            }));
        attrs["tq_decode_splitk_mtp_bypass"] = py::cpp_function(torch::wrap_pybind_function(
            [mod](TQ_MTP_BYPASS_PARAMS) {
                return tq_host::decode_mtp_bypass(entry_ready(*mod, kBypass, true),
                                                  TQ_MTP_BYPASS_ARGS, c10::nullopt,
                                                  c10::nullopt, c10::nullopt);
            }));
        attrs["tq_decode_unified_splitk"] = py::cpp_function(torch::wrap_pybind_function(
            [mod](TQ_CODEC_PARAMS) {
                return tq_host::decode_codec(entry_ready(*mod, kCodec, false), TQ_CODEC_ARGS, c10::nullopt,
                                           c10::nullopt, c10::nullopt);
            }));
        attrs["tq_decode_unified_splitk_bypass"] = py::cpp_function(torch::wrap_pybind_function(
            [mod](TQ_BYPASS_PARAMS) {
                return tq_host::decode_bypass(entry_ready(*mod, kBypass, false), TQ_BYPASS_ARGS, c10::nullopt,
                                            c10::nullopt, c10::nullopt);
            }));
    }
    // The shared-latent entries have no ALiBi form.
    attrs["tq_decode_unified_splitk_mla"] = py::cpp_function(torch::wrap_pybind_function(
        [mod](TQ_MLA_PARAMS, int reduce_groups, int fill_rows) {
            return tq_host::decode_mla(entry_ready(*mod, kMla, false), TQ_MLA_ARGS, reduce_groups,
                                       fill_rows);
        }));
    attrs["tq_decode_splitk_mtp_mla"] = py::cpp_function(torch::wrap_pybind_function(
        [mod](TQ_MLA_PARAMS, c10::optional<torch::Tensor> window_span_opt) {
            return tq_host::decode_mtp_mla(entry_ready(*mod, kMla, true), TQ_MLA_ARGS,
                                           window_span_opt);
        }));
    attrs["tq_decode_unified_splitk_latent_mqa"] = py::cpp_function(torch::wrap_pybind_function(
        [mod](TQ_LATENT_MQA_PARAMS) {
            return tq_host::decode_latent_mqa(entry_ready(*mod, kLatentMqa, false),
                                              TQ_LATENT_MQA_ARGS);
        }));
    // Only the entries the build exports, as its in-process extension's
    // module does (none named: every one).
    if (!entries.empty()) {
        for (const char* name : {"tq_decode_unified_splitk", "tq_decode_unified_splitk_bypass",
                                 "tq_decode_splitk_mtp", "tq_decode_splitk_mtp_bypass",
                                 "tq_decode_unified_splitk_mla", "tq_decode_splitk_mtp_mla",
                                 "tq_decode_unified_splitk_latent_mqa"}) {
            bool keep = false;
            for (const auto& e : entries) keep = keep || e == name;
            if (!keep) attrs.attr("pop")(name);
        }
    }
    // Whether the last decode entry called on this thread folded the value rotation and gate into its reduce.
    attrs["tq_epilogue_fused"] = py::cpp_function([]() { return tq_host::g_epilogue_fused; });
    // The variant's constants, for tests and diagnostics (loads the module).
    attrs["preload"] = tkv_devmod::preload_entry(mod);
    attrs["meta"] = py::cpp_function([mod]() {
        const tq_host::Variant& v = mod->ready();
        py::dict d;
        const int* f = reinterpret_cast<const int*>(&v.m);
        int i = 0;
#define TQ_META_NAME(name) d[#name] = f[i++];
        TQ_DECODE_META_FIELDS(TQ_META_NAME)
#undef TQ_META_NAME
        return d;
    });
    return py::module_::import("types").attr("SimpleNamespace")(**attrs);
}

}  // namespace tkv_decode_adapter

// Registered in the one launch module of a torch build (_tkv_launch_adapter.cpp).
inline void tkv_register_decode(py::module_ m)
{
    m.attr("META_ABI") = TQ_DECODE_META_ABI;
    m.def("bind", &tkv_decode_adapter::bind, "A decode device module's entry points (loaded on first call).",
          py::arg("path"), py::arg("alibi"), py::arg("entries") = std::vector<std::string>{},
          py::arg("relbias") = false);
}
