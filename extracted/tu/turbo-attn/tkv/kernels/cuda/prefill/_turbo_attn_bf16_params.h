// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// The one argument of the bf16 prefill kernel (_turbo_attn_bf16_paged.cu), for
// the kernel, its launcher and the planner (_turbo_attn_bf16_plan.h) alike.
// Plain C++: included by nvcc and by the host compiler.
#pragma once

#include <cstdint>

// Stored keys and values (BF16_KV_FMT 3): beside the packed codes, which Bf16Params' k and v address, each row's bf16
// norm, each side's levels, and the step's own keys that are not stored yet.
struct Bf16Codec {
  const uint8_t* k_norm;
  const uint8_t* v_norm;
  long long k_norm_page_bytes;
  long long k_norm_tok_bytes;
  long long k_norm_head_bytes;
  long long v_norm_page_bytes;
  long long v_norm_tok_bytes;
  long long v_norm_head_bytes;
  const uint32_t* k_lut;  // fp16 levels, one for each code or a pair for each
  const uint32_t* v_lut;
  uint32_t k_tab[8];      // up to 16 single fp16 levels: their low bytes, then their high bytes
  uint32_t v_tab[8];
  const uint8_t* fresh_k;  // (rows, Hkv, D) bf16; null when every key is stored
  const uint8_t* fresh_v;
  long long fresh_tok_bytes;
  long long fresh_head_bytes;
  const int* cached_len;  // (B,): keys below it are stored
  const int* fresh_off;   // (B,): a key's row in fresh_k is key + fresh_off
};

struct Bf16Params {
  const uint8_t* __restrict__ q;   // (total_q, Hq, D) 16-bit elements
  const uint8_t* __restrict__ k;   // paged (NB, BS, Hkv, D) or flat (total_k, Hkv, D)
  const uint8_t* __restrict__ v;
  const int* __restrict__ block_table;  // (B, max_pages) or nullptr for unpaged
  const int* __restrict__ cu_q;         // (B+1,)
  const int* __restrict__ cu_k;         // (B+1,)
  uint8_t* __restrict__ out;            // (total_q, Hq, D) 16-bit elements
  float* __restrict__ lse;              // (total_q, Hq) or nullptr
  float* __restrict__ o_accum;          // (S, total_q, Hq, D) or nullptr
  float* __restrict__ lse_accum;        // (S, total_q, Hq) or nullptr
  // Strides in BYTES
  long long q_tok_bytes;
  long long q_head_bytes;
  long long k_page_bytes;
  long long k_tok_bytes;
  long long k_head_bytes;
  long long v_page_bytes;
  long long v_tok_bytes;
  long long v_head_bytes;
  long long out_tok_bytes;
  long long out_head_bytes;
  int bt_row_stride;
  int num_q_heads;
  int num_kv_heads;
  int gqa;
  int num_seqs;
  int num_m_blocks;
  int num_splits;
  int q_rows_total;
  int page_size;
  int page_shift;  // >= 0 if power of 2, else -1
  int page_mask;
  // Masking & score modifiers
  int causal;
  int wsl;  // left window (keys >= q_pos - wsl), -1 = none
  int wsr;  // right window (keys <= q_pos + wsr), -1 = none
  float scale_log2e;
  float softcap_l2;
  float inv_softcap_l2;
  const float* __restrict__ alibi_slopes;  // (Hq,) natural-log slopes
  const float* __restrict__ rel_r;         // (total_q, Hq, 16 or E)
  const float* __restrict__ rel_p;         // (16, E) for mode 1
  int rel_e;
  const float* __restrict__ sink;          // (Hq,) or (total_q, Hq)
  int sink_tok;
  const int* __restrict__ ancestor;        // (Bm, M, M)
  int ancestor_m;
  int ancestor_seq_stride;
  float k_scale;
  float v_scale;
  // Only these keys of the step, counted over cu_k; no count: all of them. A sequence is cut at whole 64 of its keys,
  // and what a launch makes of a part is a partial.
  long long key_first;
  long long key_count;
  Bf16Codec codec;
};

// Of the launch that decodes a step's keys once: where their (total_k, Hkv, D) bf16 rows go.
struct Bf16Shared {
  Bf16Params params;
  uint8_t* k;
  uint8_t* v;
};

namespace tkv_bf16 {

// The kernel's compile-time shape at a head dim. The kernel derives the same
// numbers from its own macros and asserts them equal.
struct Shape {
    int tile_m, tile_n, threads;
    uint32_t smem;
};

constexpr bool serves(int head_dim)
{
    return head_dim == 64 || head_dim == 128 || head_dim == 256 || head_dim == 512;
}

constexpr Shape shape_of(int head_dim)
{
    const int tn = head_dim >= 256 ? 32 : 64;
    const uint32_t tile = (uint32_t)(tn * head_dim * 2);
    // D = 512 halves the width over two warps, which exchange their scores:
    // 8 warps x 32 lanes x tn / 8 score tiles x 4 floats.
    if (head_dim == 512) return {64, tn, 256, 2 * tile + 8u * 32 * (tn / 8) * 4 * 4};
    return {64, tn, 128, 3 * tile};
}

}  // namespace tkv_bf16
