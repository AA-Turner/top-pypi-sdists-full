// SPDX-License-Identifier: Apache-2.0
// Host-only PyTorch shim for in-process int8 prefill extensions (compiled by g++ in main.cpp).
#pragma once

#include <torch/extension.h>
#include "_turbo_attn_int8_host.h"

void tkv_ni8_inproc(Ni8Meta* m, Ni8Kernels* k);

namespace {
inline const ni8_host::Variant& _ni8_inproc_variant() {
  static const ni8_host::Variant* const v = [] {
    auto* p = new ni8_host::Variant();
    tkv_ni8_inproc(&p->m, &p->k);
    p->stubs = true;
    p->file = "in-process int8 prefill extension";
    return p;
  }();
  return *v;
}
}  // namespace

inline void ni8_prefill_forward(
    torch::Tensor q, torch::Tensor q_i8, torch::Tensor q_scale,
    torch::Tensor kv_cache, torch::Tensor block_table, torch::Tensor cu_q,
    torch::Tensor cu_k, torch::Tensor k_lut, torch::Tensor v_lut,
    torch::Tensor k_tab, torch::Tensor v_tab, double k_unit,
    double v_unit, torch::Tensor vmax, c10::optional<torch::Tensor> fresh_k, c10::optional<torch::Tensor> fresh_v,
    c10::optional<torch::Tensor> cached_len, c10::optional<torch::Tensor> fresh_off,
    torch::Tensor out, c10::optional<torch::Tensor> lse, int64_t num_kv_heads,
    int64_t k_packed_off, int64_t v_packed_off, int64_t k_norm_off,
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
    c10::optional<torch::Tensor> sp_ids, int64_t sp_bs) {
  ni8_host::prefill_forward(_ni8_inproc_variant(), q, q_i8, q_scale, kv_cache, block_table, cu_q,
                            cu_k, k_lut, v_lut, k_tab, v_tab, k_unit, v_unit, vmax, fresh_k, fresh_v,
                            cached_len, fresh_off, out, lse, num_kv_heads, k_packed_off,
                            v_packed_off, k_norm_off, v_norm_off, softmax_scale, causal,
                            window_left, window_right, sink, ancestor_mask, num_splits, o_accum,
                            lse_accum, prof, tile_counter, max_seqlen_k_bound, pd_scratch,
                            fresh_s8, kv_lo, kv_hi, carry, phases, ring_q, ring_s, ring_tag,
                            ring_w, ring_entries, ring_idx, softcap, alibi_slopes, rel_r, rel_p,
                            norm_q, norm_k, norm_eps, rope_cos, rope_sin, mb_part, pool_splits,
                            sp_ids, sp_bs);
}

inline int64_t ni8_prefill_ctas_per_sm(int64_t device) {
  return ni8_host::ctas_per_sm(_ni8_inproc_variant(), (int)device);
}
