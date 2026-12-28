// SPDX-License-Identifier: Apache-2.0
// Host-only PyTorch shim for in-process decode extensions (compiled by g++ in main.cpp).
#pragma once

#include <torch/extension.h>
#include "_turbo_attn_decode_host.h"

void tkv_decode_inproc(TqDecodeMeta* m, TqDecodeKernels* k, int* attend_static_smem);

namespace {
inline const tq_host::Variant& _tq_decode_inproc_variant()
{
    static const tq_host::Variant* const v = [] {
        auto* p = new tq_host::Variant();
        tkv_decode_inproc(&p->m, &p->k, &p->attend_static_smem);
        p->stubs = true;
        p->file = "in-process decode extension";
        return p;
    }();
    return *v;
}
}  // namespace

inline torch::Tensor tq_decode_unified_splitk(
    torch::Tensor q, torch::Tensor kv_cache,
    torch::Tensor k_centroids, torch::Tensor v_centroids,
    torch::Tensor page_indices, torch::Tensor page_indptr,
    torch::Tensor last_page_len, int num_kv_heads, int page_size,
    int k_packed_off, int k_norm_off, int v_packed_off, int v_norm_off,
    int k_packed_dim, int v_packed_dim,
    int num_splits, c10::optional<torch::Tensor> out_opt,
    int sliding_window,
    c10::optional<torch::Tensor> aging_scores_out_opt,
    int aging_window_start, int w_track,
    c10::optional<torch::Tensor> lse_out_opt,
    c10::optional<torch::Tensor> attn_sink_opt,
    c10::optional<torch::Tensor> q_prescale_opt,
    c10::optional<torch::Tensor> oscar_q_opt,
    c10::optional<torch::Tensor> oscar_out_opt,
    int vec_dequant, int reduce_groups = 1,
    c10::optional<torch::Tensor> ring_q_opt = c10::nullopt,
    c10::optional<torch::Tensor> ring_s_opt = c10::nullopt,
    c10::optional<torch::Tensor> ring_tag_opt = c10::nullopt,
    int ring_w = 0, int ring_entries = 0, bool q_prerotated = false,
    int norm_stride = 0, c10::optional<torch::Tensor> plan_opt = c10::nullopt
#ifdef TQ_INPROC_ALIBI
    , c10::optional<torch::Tensor> alibi_slopes_opt = c10::nullopt
#endif
#ifdef TQ_INPROC_RELBIAS
    , c10::optional<torch::Tensor> rel_bias_r_opt = c10::nullopt,
    c10::optional<torch::Tensor> rel_bias_p_opt = c10::nullopt,
    c10::optional<torch::Tensor> rot_opt = c10::nullopt,
    c10::optional<torch::Tensor> gate_opt = c10::nullopt
#endif
)
{
    return tq_host::decode_codec(
        _tq_decode_inproc_variant(), q, kv_cache, k_centroids, v_centroids, page_indices,
        page_indptr, last_page_len, num_kv_heads, page_size, k_packed_off, k_norm_off,
        v_packed_off, v_norm_off, k_packed_dim, v_packed_dim, num_splits, out_opt,
        sliding_window, aging_scores_out_opt, aging_window_start, w_track, lse_out_opt,
        attn_sink_opt, q_prescale_opt, oscar_q_opt, oscar_out_opt, vec_dequant, reduce_groups,
        ring_q_opt, ring_s_opt, ring_tag_opt, ring_w, ring_entries, q_prerotated, norm_stride,
        plan_opt,
#ifdef TQ_INPROC_ALIBI
        alibi_slopes_opt, c10::nullopt, c10::nullopt
#elif defined(TQ_INPROC_RELBIAS)
        c10::nullopt, rel_bias_r_opt, rel_bias_p_opt, rot_opt, gate_opt
#else
        c10::nullopt, c10::nullopt, c10::nullopt
#endif
    );
}

inline torch::Tensor tq_decode_unified_splitk_bypass(
    torch::Tensor q, torch::Tensor kv_cache,
    torch::Tensor page_indices, torch::Tensor page_indptr,
    torch::Tensor last_page_len, int num_kv_heads, int page_size,
    int k_off, int v_off, int num_splits, c10::optional<torch::Tensor> out_opt,
    int sliding_window, c10::optional<torch::Tensor> lse_out_opt,
    c10::optional<torch::Tensor> attn_sink_opt,
    c10::optional<torch::Tensor> q_prescale_opt, int reduce_groups = 1,
    c10::optional<torch::Tensor> plan_opt = c10::nullopt, float q_scale = 1.0f
#ifdef TQ_INPROC_ALIBI
    , c10::optional<torch::Tensor> alibi_slopes_opt = c10::nullopt
#endif
#ifdef TQ_INPROC_RELBIAS
    , c10::optional<torch::Tensor> rel_bias_r_opt = c10::nullopt,
    c10::optional<torch::Tensor> rel_bias_p_opt = c10::nullopt,
    c10::optional<torch::Tensor> rot_opt = c10::nullopt,
    c10::optional<torch::Tensor> gate_opt = c10::nullopt
#endif
)
{
    return tq_host::decode_bypass(
        _tq_decode_inproc_variant(), q, kv_cache, page_indices, page_indptr, last_page_len,
        num_kv_heads, page_size, k_off, v_off, num_splits, out_opt, sliding_window, lse_out_opt,
        attn_sink_opt, q_prescale_opt, reduce_groups, plan_opt, q_scale,
#ifdef TQ_INPROC_ALIBI
        alibi_slopes_opt, c10::nullopt, c10::nullopt
#elif defined(TQ_INPROC_RELBIAS)
        c10::nullopt, rel_bias_r_opt, rel_bias_p_opt, rot_opt, gate_opt
#else
        c10::nullopt, c10::nullopt, c10::nullopt
#endif
    );
}

inline torch::Tensor tq_decode_unified_splitk_latent_mqa(
    torch::Tensor q, torch::Tensor kv_cache,
    torch::Tensor page_indices, torch::Tensor page_indptr,
    torch::Tensor last_page_len, int num_kv_heads, int page_size,
    int nope_off, int scale_off, int rope_off, int nope_dim, int group,
    double scale, int num_splits, c10::optional<torch::Tensor> out_opt,
    int sliding_window, c10::optional<torch::Tensor> lse_out_opt,
    c10::optional<torch::Tensor> attn_sink_opt, int reduce_groups = 1)
{
    return tq_host::decode_latent_mqa(
        _tq_decode_inproc_variant(), q, kv_cache, page_indices, page_indptr, last_page_len,
        num_kv_heads, page_size, nope_off, scale_off, rope_off, nope_dim, group, scale,
        num_splits, out_opt, sliding_window, lse_out_opt, attn_sink_opt, reduce_groups);
}

inline torch::Tensor tq_decode_unified_splitk_mla(
    torch::Tensor q, torch::Tensor kv_cache, torch::Tensor k_centroids,
    torch::Tensor page_indices, torch::Tensor page_indptr,
    torch::Tensor last_page_len, int num_kv_heads, int page_size,
    int k_packed_off, int k_norm_off, int rope_off, int k_packed_dim,
    double scale, int num_splits, c10::optional<torch::Tensor> out_opt,
    int sliding_window, c10::optional<torch::Tensor> lse_out_opt,
    c10::optional<torch::Tensor> attn_sink_opt, int reduce_groups = 1, int fill_rows = 0)
{
    return tq_host::decode_mla(
        _tq_decode_inproc_variant(), q, kv_cache, k_centroids, page_indices, page_indptr,
        last_page_len, num_kv_heads, page_size, k_packed_off, k_norm_off, rope_off, k_packed_dim,
        scale, num_splits, out_opt, sliding_window, lse_out_opt, attn_sink_opt, reduce_groups,
        fill_rows);
}

inline torch::Tensor tq_decode_splitk_mtp(
    torch::Tensor q, torch::Tensor kv_cache,
    torch::Tensor k_centroids, torch::Tensor v_centroids,
    torch::Tensor page_indices, torch::Tensor page_indptr,
    torch::Tensor last_page_len, int num_kv_heads, int page_size,
    int k_packed_off, int k_norm_off, int v_packed_off, int v_norm_off,
    int k_packed_dim, int v_packed_dim,
    int num_splits, c10::optional<torch::Tensor> out_opt,
    int sliding_window, c10::optional<torch::Tensor> aging_scores_out_opt,
    int aging_window_start, int w_track,
    c10::optional<torch::Tensor> lse_out_opt, c10::optional<torch::Tensor> attn_sink_opt,
    c10::optional<torch::Tensor> q_prescale_opt, c10::optional<torch::Tensor> oscar_q_opt,
    c10::optional<torch::Tensor> oscar_out_opt, int vec_dequant,
    c10::optional<torch::Tensor> ring_q_opt = c10::nullopt,
    c10::optional<torch::Tensor> ring_s_opt = c10::nullopt,
    c10::optional<torch::Tensor> ring_tag_opt = c10::nullopt,
    int ring_w = 0, int ring_entries = 0, int norm_stride = 0, int reduce_nwarps = 1,
    c10::optional<torch::Tensor> page_token_mask_opt = c10::nullopt
#ifdef TQ_INPROC_ALIBI
    , c10::optional<torch::Tensor> alibi_slopes_opt = c10::nullopt
#endif
#ifdef TQ_INPROC_RELBIAS
    , c10::optional<torch::Tensor> rel_bias_r_opt = c10::nullopt,
    c10::optional<torch::Tensor> rel_bias_p_opt = c10::nullopt,
    c10::optional<torch::Tensor> rot_opt = c10::nullopt,
    c10::optional<torch::Tensor> gate_opt = c10::nullopt
#endif
)
{
    return tq_host::decode_mtp_codec(
        _tq_decode_inproc_variant(), q, kv_cache, k_centroids, v_centroids, page_indices,
        page_indptr, last_page_len, num_kv_heads, page_size, k_packed_off, k_norm_off,
        v_packed_off, v_norm_off, k_packed_dim, v_packed_dim, num_splits, out_opt,
        sliding_window, aging_scores_out_opt, aging_window_start, w_track, lse_out_opt,
        attn_sink_opt, q_prescale_opt, oscar_q_opt, oscar_out_opt, vec_dequant, ring_q_opt,
        ring_s_opt, ring_tag_opt, ring_w, ring_entries, norm_stride, reduce_nwarps,
        page_token_mask_opt,
#ifdef TQ_INPROC_ALIBI
        alibi_slopes_opt, c10::nullopt, c10::nullopt
#elif defined(TQ_INPROC_RELBIAS)
        c10::nullopt, rel_bias_r_opt, rel_bias_p_opt, rot_opt, gate_opt
#else
        c10::nullopt, c10::nullopt, c10::nullopt
#endif
    );
}

inline torch::Tensor tq_decode_splitk_mtp_bypass(
    torch::Tensor q, torch::Tensor kv_cache,
    torch::Tensor page_indices, torch::Tensor page_indptr,
    torch::Tensor last_page_len, int num_kv_heads, int page_size,
    int k_off, int v_off, int num_splits, c10::optional<torch::Tensor> out_opt,
    int sliding_window, c10::optional<torch::Tensor> lse_out_opt,
    c10::optional<torch::Tensor> attn_sink_opt,
    c10::optional<torch::Tensor> q_prescale_opt, float q_scale = 1.0f,
    int reduce_nwarps = 1
#ifdef TQ_INPROC_ALIBI
    , c10::optional<torch::Tensor> alibi_slopes_opt = c10::nullopt
#endif
#ifdef TQ_INPROC_RELBIAS
    , c10::optional<torch::Tensor> rel_bias_r_opt = c10::nullopt,
    c10::optional<torch::Tensor> rel_bias_p_opt = c10::nullopt,
    c10::optional<torch::Tensor> rot_opt = c10::nullopt,
    c10::optional<torch::Tensor> gate_opt = c10::nullopt
#endif
)
{
    return tq_host::decode_mtp_bypass(
        _tq_decode_inproc_variant(), q, kv_cache, page_indices, page_indptr, last_page_len,
        num_kv_heads, page_size, k_off, v_off, num_splits, out_opt, sliding_window, lse_out_opt,
        attn_sink_opt, q_prescale_opt, q_scale, reduce_nwarps,
#ifdef TQ_INPROC_ALIBI
        alibi_slopes_opt, c10::nullopt, c10::nullopt
#elif defined(TQ_INPROC_RELBIAS)
        c10::nullopt, rel_bias_r_opt, rel_bias_p_opt, rot_opt, gate_opt
#else
        c10::nullopt, c10::nullopt, c10::nullopt
#endif
    );
}

inline torch::Tensor tq_decode_splitk_mtp_mla(
    torch::Tensor q, torch::Tensor kv_cache, torch::Tensor k_centroids,
    torch::Tensor page_indices, torch::Tensor page_indptr,
    torch::Tensor last_page_len, int num_kv_heads, int page_size,
    int k_packed_off, int k_norm_off, int rope_off, int k_packed_dim,
    double scale, int num_splits, c10::optional<torch::Tensor> out_opt,
    int sliding_window, c10::optional<torch::Tensor> lse_out_opt,
    c10::optional<torch::Tensor> attn_sink_opt,
    c10::optional<torch::Tensor> window_span_opt)
{
    return tq_host::decode_mtp_mla(
        _tq_decode_inproc_variant(), q, kv_cache, k_centroids, page_indices, page_indptr,
        last_page_len, num_kv_heads, page_size, k_packed_off, k_norm_off, rope_off, k_packed_dim,
        scale, num_splits, out_opt, sliding_window, lse_out_opt, attn_sink_opt, window_span_opt);
}
