// SPDX-License-Identifier: Apache-2.0
// Host-only PyTorch shim for in-process compress-store extensions (compiled by g++ in main.cpp).
#pragma once

#include <torch/extension.h>
#include "_cuda_compress_store_host.h"

void tkv_cs_inproc(CsMeta* m, CsKernels* k);

namespace {
inline const cs_host::Variant& _cs_inproc_variant()
{
    static const cs_host::Variant* const v = [] {
        auto* p = new cs_host::Variant();
        tkv_cs_inproc(&p->m, &p->k);
        p->stubs = true;
        p->file = "in-process compress-store extension";
        return p;
    }();
    return *v;
}
}  // namespace

inline void fused_compress_store(
    torch::Tensor key, torch::Tensor value, torch::Tensor kv_cache, torch::Tensor slot_mapping,
    torch::Tensor k_boundaries, torch::Tensor v_boundaries,
    torch::Tensor k_centroids, torch::Tensor v_centroids,
    torch::Tensor k_scale_inv, torch::Tensor v_scale_inv, int64_t slot_stride,
    c10::optional<torch::Tensor> k_rot_out, c10::optional<torch::Tensor> v_rot_out,
    c10::optional<torch::Tensor> vq_k_centroids, c10::optional<torch::Tensor> vq_v_centroids,
    c10::optional<torch::Tensor> ring_q, c10::optional<torch::Tensor> ring_s,
    c10::optional<torch::Tensor> ring_dst,
    c10::optional<torch::Tensor> pre_k_raw, c10::optional<torch::Tensor> pre_v_raw,
    c10::optional<torch::Tensor> pre_q_raw, c10::optional<torch::Tensor> pre_q_out,
    c10::optional<torch::Tensor> pre_q_norm_w, c10::optional<torch::Tensor> pre_k_norm_w,
    int64_t pre_norm_mode, double pre_eps, c10::optional<torch::Tensor> pre_positions,
    c10::optional<torch::Tensor> pre_cos, c10::optional<torch::Tensor> pre_sin,
    int64_t pre_rot_dim, c10::optional<torch::Tensor> pre_q_rot_scale, bool split_sides)
{
    cs_host::fused_compress_store(
        _cs_inproc_variant(), key, value, kv_cache, slot_mapping, k_boundaries, v_boundaries,
        k_centroids, v_centroids, k_scale_inv, v_scale_inv, slot_stride, k_rot_out, v_rot_out,
        vq_k_centroids, vq_v_centroids, ring_q, ring_s, ring_dst, pre_k_raw, pre_v_raw, pre_q_raw,
        pre_q_out, pre_q_norm_w, pre_k_norm_w, pre_norm_mode, pre_eps, pre_positions, pre_cos,
        pre_sin, pre_rot_dim, pre_q_rot_scale, split_sides);
}

inline void oscar_pretransform_kv(
    torch::Tensor key, torch::Tensor value, torch::Tensor k_out, torch::Tensor v_out,
    c10::optional<torch::Tensor> k_mats, c10::optional<torch::Tensor> v_mats,
    c10::optional<torch::Tensor> q, c10::optional<torch::Tensor> q_mats,
    c10::optional<torch::Tensor> q_out)
{
    cs_host::oscar_pretransform_kv(_cs_inproc_variant(), key, value, k_out, v_out, k_mats,
                                   v_mats, q, q_mats, q_out);
}

inline void oscar_rotate_compress(
    torch::Tensor key, torch::Tensor value, torch::Tensor k_out, torch::Tensor v_out,
    torch::Tensor k_mats, torch::Tensor v_mats,
    c10::optional<torch::Tensor> q, c10::optional<torch::Tensor> q_mats,
    c10::optional<torch::Tensor> q_out,
    torch::Tensor kv_cache, torch::Tensor slot_mapping,
    torch::Tensor k_boundaries, torch::Tensor v_boundaries,
    torch::Tensor k_centroids, torch::Tensor v_centroids,
    torch::Tensor k_scale_inv, torch::Tensor v_scale_inv, int64_t slot_stride,
    c10::optional<torch::Tensor> vq_k_centroids, c10::optional<torch::Tensor> vq_v_centroids,
    c10::optional<torch::Tensor> ring_q, c10::optional<torch::Tensor> ring_s,
    c10::optional<torch::Tensor> ring_dst, torch::Tensor counters,
    c10::optional<torch::Tensor> pre_k_raw, c10::optional<torch::Tensor> pre_v_raw,
    c10::optional<torch::Tensor> pre_q_raw, c10::optional<torch::Tensor> pre_q_out,
    c10::optional<torch::Tensor> pre_q_norm_w, c10::optional<torch::Tensor> pre_k_norm_w,
    int64_t pre_norm_mode, double pre_eps, c10::optional<torch::Tensor> pre_positions,
    c10::optional<torch::Tensor> pre_cos, c10::optional<torch::Tensor> pre_sin,
    int64_t pre_rot_dim, c10::optional<torch::Tensor> pre_q_rot_scale)
{
    cs_host::oscar_rotate_compress(
        _cs_inproc_variant(), key, value, k_out, v_out, k_mats, v_mats, q, q_mats, q_out,
        kv_cache, slot_mapping, k_boundaries, v_boundaries, k_centroids, v_centroids,
        k_scale_inv, v_scale_inv, slot_stride, vq_k_centroids, vq_v_centroids, ring_q, ring_s,
        ring_dst, counters, CS_PRE_ARGS);
}

inline void oscar_prefill_compress(
    torch::Tensor key, torch::Tensor value, c10::optional<torch::Tensor> k_mats,
    c10::optional<torch::Tensor> v_mats,
    torch::Tensor kv_cache, torch::Tensor slot_mapping,
    torch::Tensor k_boundaries, torch::Tensor v_boundaries,
    torch::Tensor k_centroids, torch::Tensor v_centroids,
    torch::Tensor k_scale_inv, torch::Tensor v_scale_inv, int64_t slot_stride,
    c10::optional<torch::Tensor> k_rot_out, c10::optional<torch::Tensor> v_rot_out,
    c10::optional<torch::Tensor> vq_k_centroids, c10::optional<torch::Tensor> vq_v_centroids,
    c10::optional<torch::Tensor> ring_q, c10::optional<torch::Tensor> ring_s,
    c10::optional<torch::Tensor> ring_dst,
    c10::optional<torch::Tensor> pre_k_raw, c10::optional<torch::Tensor> pre_v_raw,
    c10::optional<torch::Tensor> pre_q_raw, c10::optional<torch::Tensor> pre_q_out,
    c10::optional<torch::Tensor> pre_q_norm_w, c10::optional<torch::Tensor> pre_k_norm_w,
    int64_t pre_norm_mode, double pre_eps, c10::optional<torch::Tensor> pre_positions,
    c10::optional<torch::Tensor> pre_cos, c10::optional<torch::Tensor> pre_sin,
    int64_t pre_rot_dim, c10::optional<torch::Tensor> pre_q_rot_scale)
{
    cs_host::oscar_prefill_compress(
        _cs_inproc_variant(), key, value, k_mats, v_mats, kv_cache, slot_mapping, k_boundaries,
        v_boundaries, k_centroids, v_centroids, k_scale_inv, v_scale_inv, slot_stride, k_rot_out,
        v_rot_out, vq_k_centroids, vq_v_centroids, ring_q, ring_s, ring_dst, CS_PRE_ARGS);
}
