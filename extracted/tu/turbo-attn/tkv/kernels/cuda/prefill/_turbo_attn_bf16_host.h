// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// The bf16 prefill's launcher: checks, the kernel's one argument and its launch,
// for any device-only module of _turbo_attn_bf16_paged.cu. Compiled once per
// torch build (_tkv_launch_adapter.cpp).
//
// Include after <torch/extension.h>.
#pragma once

#include <c10/cuda/CUDAStream.h>
#include <cuda_runtime_api.h>

#include <atomic>
#include <cstdint>
#include <cstring>
#include <string>

#include "_tkv_launch.h"
#include "_tkv_smem.h"
#include "_turbo_attn_bf16_meta.h"
#include "_turbo_attn_bf16_params.h"

namespace tkv_bf16 {

constexpr float kLog2e = 1.4426950408889634f;

struct Variant {
  TkvBf16Meta m{};
  const void* k[kBf16RoleCount] = {};
  mutable std::atomic<bool> checked[kBf16RoleCount] = {};
  mutable std::atomic<uint64_t> smem_allowed[kBf16RoleCount] = {};  // by device
  std::string file;
};

// A kernel is allowed its shared memory once per device (_tkv_smem.h).
inline void allow_smem(const Variant& v, int role, int device) {
  if (!tkv_smem::needs_opt_in(v.k[role], (size_t)v.m.smem)) return;
  const uint64_t bit = device >= 0 && device < 64 ? 1ull << device : 0;
  if (bit != 0 && (v.smem_allowed[role].load(std::memory_order_acquire) & bit)) return;
  TORCH_CHECK(cudaFuncSetAttribute(v.k[role], cudaFuncAttributeMaxDynamicSharedMemorySize,
                                   v.m.smem) == cudaSuccess,
              "tkv bf16 prefill: ", v.file, " cannot take ", v.m.smem, " bytes of shared memory: ",
              cudaGetErrorString(cudaGetLastError()));
  v.smem_allowed[role].fetch_or(bit, std::memory_order_release);
}

// What a kernel over stored codes reads beside them (kv_fmt 3).
struct StoredArgs {
  c10::optional<torch::Tensor> k_norm, v_norm;    // (NB, BS, Hkv) bf16
  c10::optional<torch::Tensor> k_tab, v_tab;      // 8 int32 on the host
  c10::optional<torch::Tensor> k_lut, v_lut;      // fp16 levels, widths above 4
  c10::optional<torch::Tensor> fresh_k, fresh_v;  // (rows, Hkv, D) bf16
  c10::optional<torch::Tensor> cached_len, fresh_off;
  // (rows, Hkv, D) bf16, rows no fewer than the step's keys: decode them there and launch nothing else
  c10::optional<torch::Tensor> keys_out, values_out;
};

// Shared memory of the launch that decodes a step's keys: the levels too many for registers.
inline size_t decode_smem(const Variant& mod) {
  const auto levels = [](int width, bool pairs) { return pairs ? 4 << (2 * width) : width <= 4 ? 0 : 2 << width; };
  return (size_t)(levels(mod.m.bw_k, mod.m.pair_k != 0) + levels(mod.m.bw_v, mod.m.pair_v != 0));
}

// The step's keys a launch is about, counted over cu_k (Bf16Params). Packed keys are then theirs alone.
struct KeyWindow {
  int64_t first = 0, count = 0;
};

inline Bf16Codec stored_args(const Variant& mod, const StoredArgs& a, int num_kv_heads) {
  Bf16Codec c{};
  auto held = [](const c10::optional<torch::Tensor>& t) { return t.has_value() && t->defined(); };
  auto side = [&](const c10::optional<torch::Tensor>& norm, const c10::optional<torch::Tensor>& tab,
                  const c10::optional<torch::Tensor>& lut, int width, bool pairs, const char* name,
                  const uint8_t*& at, long long& page, long long& tok, long long& head,
                  uint32_t (&into)[8], const uint32_t*& levels) {
    TORCH_CHECK(held(norm) && norm->is_cuda() && norm->dtype() == torch::kBFloat16 && norm->dim() == 3 &&
                    norm->size(2) == num_kv_heads,
                name, " norms must be (NB, BS, Hkv) bf16 on the card");
    at = static_cast<const uint8_t*>(norm->data_ptr());
    page = norm->stride(0) * 2, tok = norm->stride(1) * 2, head = norm->stride(2) * 2;
    const int64_t count = pairs ? int64_t{2} << (2 * width) : int64_t{1} << width;
    if (width <= 4 && !pairs) {
      TORCH_CHECK(held(tab) && !tab->is_cuda() && tab->dtype() == torch::kInt32 && tab->numel() == 8 &&
                      tab->is_contiguous(),
                  name, " levels must be 8 int32 words on the host");
      std::memcpy(into, tab->data_ptr(), sizeof(into));
    } else {
      TORCH_CHECK(held(lut) && lut->is_cuda() && lut->dtype() == torch::kFloat16 &&
                      lut->numel() == count && lut->is_contiguous(),
                  name, " levels must be ", count, " fp16 values on the card");
      levels = static_cast<const uint32_t*>(lut->data_ptr());
    }
  };
  side(a.k_norm, a.k_tab, a.k_lut, mod.m.bw_k, mod.m.pair_k != 0, "K", c.k_norm, c.k_norm_page_bytes, c.k_norm_tok_bytes,
       c.k_norm_head_bytes, c.k_tab, c.k_lut);
  side(a.v_norm, a.v_tab, a.v_lut, mod.m.bw_v, mod.m.pair_v != 0, "V", c.v_norm, c.v_norm_page_bytes, c.v_norm_tok_bytes,
       c.v_norm_head_bytes, c.v_tab, c.v_lut);
  if (held(a.fresh_k)) {
    TORCH_CHECK(held(a.fresh_v) && held(a.cached_len) && held(a.fresh_off), "a step's own keys come with their "
                "values, the stored lengths and the rows' offsets");
    TORCH_CHECK(a.fresh_k->dtype() == torch::kBFloat16 && a.fresh_v->dtype() == torch::kBFloat16 &&
                    a.fresh_k->dim() == 3 && a.fresh_k->sizes() == a.fresh_v->sizes() &&
                    a.fresh_k->strides() == a.fresh_v->strides() && a.fresh_k->stride(2) == 1 &&
                    a.fresh_k->size(1) == num_kv_heads && a.fresh_k->size(2) == mod.m.head_dim,
                "a step's own keys and values must be (rows, Hkv, D) bf16 of one layout");
    TORCH_CHECK(a.cached_len->dtype() == torch::kInt32 && a.fresh_off->dtype() == torch::kInt32,
                "stored lengths and offsets are int32");
    c.fresh_k = static_cast<const uint8_t*>(a.fresh_k->data_ptr());
    c.fresh_v = static_cast<const uint8_t*>(a.fresh_v->data_ptr());
    c.fresh_tok_bytes = a.fresh_k->stride(0) * 2;
    c.fresh_head_bytes = a.fresh_k->stride(1) * 2;
    c.cached_len = a.cached_len->data_ptr<int>();
    c.fresh_off = a.fresh_off->data_ptr<int>();
  }
  return c;
}

// The kernel's one argument for these tensors.
inline Bf16Params params_of(
    const Variant& mod, torch::Tensor q, torch::Tensor k, torch::Tensor v,
    c10::optional<torch::Tensor> block_table, torch::Tensor cu_q, torch::Tensor cu_k,
    torch::Tensor out, c10::optional<torch::Tensor> lse, double softmax_scale, bool causal,
    int64_t window_left, int64_t window_right, c10::optional<torch::Tensor> sink,
    c10::optional<torch::Tensor> ancestor_mask, int64_t num_splits,
    c10::optional<torch::Tensor> o_accum, c10::optional<torch::Tensor> lse_accum, double softcap,
    c10::optional<torch::Tensor> alibi_slopes, c10::optional<torch::Tensor> rel_r,
    c10::optional<torch::Tensor> rel_p, double k_scale, double v_scale,
    const StoredArgs& stored = {}, KeyWindow keys = {}) {
  TORCH_CHECK(q.is_cuda() && k.is_cuda() && v.is_cuda() && out.is_cuda(),
              "q, k, v, out must be CUDA tensors");
  TORCH_CHECK(q.dim() == 3 && out.dim() == 3, "q and out must be (total_q, Hq, D)");
  TORCH_CHECK(q.size(2) == mod.m.head_dim && out.size(2) == mod.m.head_dim, "head_dim mismatch");
  TORCH_CHECK(q.stride(2) == 1 && out.stride(2) == 1, "q and out must be contiguous in D");
  const bool is_paged = block_table.has_value() && block_table->defined();
  if (is_paged) {
    TORCH_CHECK(k.dim() == 4 && v.dim() == 4, "paged k/v must be (NB, BS, Hkv, D)");
    TORCH_CHECK(k.stride(3) == 1 && v.stride(3) == 1, "paged k/v must be contiguous in D");
  } else {
    TORCH_CHECK(k.dim() == 3 && v.dim() == 3, "unpaged k/v must be (total_k, Hkv, D)");
    TORCH_CHECK(k.stride(2) == 1 && v.stride(2) == 1, "unpaged k/v must be contiguous in D");
  }

  const int total_q = static_cast<int>(q.size(0));
  const int num_q_heads = static_cast<int>(q.size(1));
  const int num_kv_heads = static_cast<int>(is_paged ? k.size(2) : k.size(1));
  TORCH_CHECK(num_q_heads % num_kv_heads == 0, "num_q_heads must be divisible by num_kv_heads");
  const int gqa = num_q_heads / num_kv_heads;
  const int num_seqs = static_cast<int>(cu_q.size(0)) - 1;

  Bf16Params p{};
  p.q = reinterpret_cast<const uint8_t*>(q.data_ptr());
  p.k = reinterpret_cast<const uint8_t*>(k.data_ptr());
  p.v = reinterpret_cast<const uint8_t*>(v.data_ptr());
  p.block_table = is_paged ? block_table->data_ptr<int>() : nullptr;
  p.cu_q = cu_q.data_ptr<int>();
  p.cu_k = cu_k.data_ptr<int>();
  p.out = reinterpret_cast<uint8_t*>(out.data_ptr());
  p.lse = (lse.has_value() && lse->defined()) ? lse->data_ptr<float>() : nullptr;
  p.o_accum = (o_accum.has_value() && o_accum->defined()) ? o_accum->data_ptr<float>() : nullptr;
  p.lse_accum =
      (lse_accum.has_value() && lse_accum->defined()) ? lse_accum->data_ptr<float>() : nullptr;

  const int q_eb = static_cast<int>(q.element_size());
  const int kv_eb = static_cast<int>(k.element_size());
  const int o_eb = static_cast<int>(out.element_size());
  p.q_tok_bytes = q.stride(0) * q_eb;
  p.q_head_bytes = q.stride(1) * q_eb;
  if (is_paged) {
    p.k_page_bytes = k.stride(0) * kv_eb;
    p.k_tok_bytes = k.stride(1) * kv_eb;
    p.k_head_bytes = k.stride(2) * kv_eb;
    p.v_page_bytes = v.stride(0) * kv_eb;
    p.v_tok_bytes = v.stride(1) * kv_eb;
    p.v_head_bytes = v.stride(2) * kv_eb;
    p.bt_row_stride = static_cast<int>(block_table->stride(0));
    p.page_size = static_cast<int>(k.size(1));
    if (p.page_size > 0 && (p.page_size & (p.page_size - 1)) == 0) {
      int sh = 0;
      while ((1 << sh) < p.page_size) ++sh;
      p.page_shift = sh;
      p.page_mask = p.page_size - 1;
    } else {
      p.page_shift = -1;
      p.page_mask = 0;
    }
  } else {
    p.k_page_bytes = 0;
    p.k_tok_bytes = k.stride(0) * kv_eb;
    p.k_head_bytes = k.stride(1) * kv_eb;
    p.v_page_bytes = 0;
    p.v_tok_bytes = v.stride(0) * kv_eb;
    p.v_head_bytes = v.stride(1) * kv_eb;
    p.bt_row_stride = 0;
    p.page_size = 1;
    p.page_shift = 0;
    p.page_mask = 0;
  }
  p.out_tok_bytes = out.stride(0) * o_eb;
  p.out_head_bytes = out.stride(1) * o_eb;

  p.num_q_heads = num_q_heads;
  p.num_kv_heads = num_kv_heads;
  p.gqa = gqa;
  p.num_seqs = num_seqs;
  p.num_m_blocks = (total_q * gqa) / mod.m.tile_m + num_seqs;
  p.num_splits = static_cast<int>(num_splits);
  p.q_rows_total = total_q * num_q_heads;

  p.causal = causal ? 1 : 0;
  p.wsl = static_cast<int>(window_left);
  p.wsr = static_cast<int>(window_right);
  p.scale_log2e = static_cast<float>(softmax_scale * static_cast<double>(kLog2e));
  p.softcap_l2 = static_cast<float>(softcap * static_cast<double>(kLog2e));
  p.inv_softcap_l2 = softcap > 0.0 ? (1.f / p.softcap_l2) : 0.f;
  p.alibi_slopes = (alibi_slopes.has_value() && alibi_slopes->defined())
                       ? alibi_slopes->data_ptr<float>()
                       : nullptr;
  p.rel_r = (rel_r.has_value() && rel_r->defined()) ? rel_r->data_ptr<float>() : nullptr;
  p.rel_p = (rel_p.has_value() && rel_p->defined()) ? rel_p->data_ptr<float>() : nullptr;
  if (mod.m.relbias == 2 && p.rel_r != nullptr) {
    p.rel_e = static_cast<int>(rel_r->size(rel_r->dim() - 1));
  } else if (mod.m.relbias == 1 && p.rel_p != nullptr) {
    p.rel_e = static_cast<int>(rel_p->size(1));
  } else {
    p.rel_e = 0;
  }
  if (sink.has_value() && sink->defined()) {
    p.sink = sink->data_ptr<float>();
    p.sink_tok = (sink->dim() == 2) ? 1 : 0;
  } else {
    p.sink = nullptr;
    p.sink_tok = 0;
  }
  if (ancestor_mask.has_value() && ancestor_mask->defined()) {
    TORCH_CHECK(ancestor_mask->dim() == 3, "ancestor_mask must be (Bm, M, M)");
    p.ancestor = ancestor_mask->data_ptr<int>();
    p.ancestor_m = static_cast<int>(ancestor_mask->size(1));
    p.ancestor_seq_stride =
        (ancestor_mask->size(0) == num_seqs) ? (p.ancestor_m * p.ancestor_m) : 0;
  } else {
    p.ancestor = nullptr;
    p.ancestor_m = 0;
    p.ancestor_seq_stride = 0;
  }
  p.k_scale = static_cast<float>(k_scale);
  p.v_scale = static_cast<float>(v_scale);
  if (keys.count > 0) {
    TORCH_CHECK(keys.first >= 0 && (p.sink == nullptr || keys.first == 0), "a sink belongs to the first keys");
    p.key_first = keys.first;
    p.key_count = keys.count;
    if (!is_paged) {
      p.k -= keys.first * p.k_tok_bytes;
      p.v -= keys.first * p.v_tok_bytes;
    }
  }
  if (mod.m.kv_fmt == 3) {
    TORCH_CHECK(is_paged && k.size(3) * kv_eb == mod.m.head_dim * mod.m.bw_k / 8 &&
                    v.size(3) * kv_eb == mod.m.head_dim * mod.m.bw_v / 8,
                "codes must be paged rows of the module's widths");
    const auto aligned = [](const uint8_t* at, long long strides, int width) {
      return ((reinterpret_cast<uintptr_t>(at) | static_cast<uintptr_t>(strides)) & (width == 4 ? 15 : 3)) == 0;
    };
    TORCH_CHECK(aligned(p.k, p.k_page_bytes | p.k_tok_bytes | p.k_head_bytes, mod.m.bw_k) &&
                    aligned(p.v, p.v_page_bytes | p.v_tok_bytes | p.v_head_bytes, mod.m.bw_v),
                "a row's codes must start on 16 bytes at width 4, else on 4");
    p.codec = stored_args(mod, stored, num_kv_heads);
  }
  return p;
}

inline void prefill_forward(
    const Variant& mod, torch::Tensor q, torch::Tensor k, torch::Tensor v,
    c10::optional<torch::Tensor> block_table, torch::Tensor cu_q, torch::Tensor cu_k,
    torch::Tensor out, c10::optional<torch::Tensor> lse, double softmax_scale, bool causal,
    int64_t window_left, int64_t window_right, c10::optional<torch::Tensor> sink,
    c10::optional<torch::Tensor> ancestor_mask, int64_t num_splits,
    c10::optional<torch::Tensor> o_accum, c10::optional<torch::Tensor> lse_accum, double softcap,
    c10::optional<torch::Tensor> alibi_slopes, c10::optional<torch::Tensor> rel_r,
    c10::optional<torch::Tensor> rel_p, double k_scale, double v_scale,
    const StoredArgs& stored = {}, KeyWindow keys = {}) {
  const Bf16Params p = params_of(mod, q, k, v, block_table, cu_q, cu_k, out, lse, softmax_scale,
                                 causal, window_left, window_right, sink, ancestor_mask, num_splits,
                                 o_accum, lse_accum, softcap, alibi_slopes, rel_r, rel_p, k_scale,
                                 v_scale, stored, keys);
  if (q.size(0) == 0 || p.num_seqs == 0) return;
  const bool is_paged = p.block_table != nullptr;
  const cudaStream_t stream = c10::cuda::getCurrentCUDAStream(q.get_device());
  if (stored.keys_out.has_value() && stored.keys_out->defined()) {
    const torch::Tensor &ko = *stored.keys_out, &vo = *stored.values_out;
    TORCH_CHECK(mod.m.kv_fmt == 3 && ko.is_cuda() && ko.dtype() == torch::kBFloat16 && ko.is_contiguous() &&
                    vo.dtype() == torch::kBFloat16 && vo.is_contiguous() && ko.sizes() == vo.sizes() &&
                    ko.dim() == 3 && ko.size(1) == p.num_kv_heads && ko.size(2) == mod.m.head_dim,
                "decoded keys and values go to contiguous (rows, Hkv, D) bf16");
    const Bf16Shared shared{p, static_cast<uint8_t*>(ko.data_ptr()), static_cast<uint8_t*>(vo.data_ptr())};
    tkv_launch::launch(mod.k[kBf16Decode], false, mod.checked[kBf16Decode], mod.file.c_str(), kBf16Decode,
                       dim3((ko.size(0) + 63) / 64, p.num_kv_heads), dim3(tkv_bf16::shape_of(mod.m.head_dim).threads),
                       decode_smem(mod), stream, shared);
    return;
  }
  const int role = is_paged ? kBf16Paged : kBf16Flat;
  allow_smem(mod, role, q.get_device());
  tkv_launch::launch(mod.k[role], false, mod.checked[role], mod.file.c_str(), role,
                     dim3(p.num_kv_heads * p.num_m_blocks, p.num_splits), dim3(mod.m.threads),
                     (size_t)mod.m.smem, stream, p);
}

}  // namespace tkv_bf16
