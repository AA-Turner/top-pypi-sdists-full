// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// What the bf16 prefill's launcher (_turbo_attn_bf16_host.h) needs to know about
// a device-only module of _turbo_attn_bf16_paged.cu: its constants, carried as
// the template arguments of an empty marker kernel. Plain C++.
#pragma once

// Moves whenever a field, a kernel's role or Bf16Params changes meaning.
#define TKV_BF16_META_ABI 4
#define TKV_BF16_META_END 0x4a5d

#define TKV_BF16_META_FIELDS(X)                                                                 \
    X(abi) X(head_dim) X(kv_fmt) X(tile_m) X(tile_n) X(threads) X(smem) X(softcap) X(alibi)     \
    X(relbias) X(params_bytes) X(bw_k) X(bw_v)          \
    X(pair_k) X(pair_v)

struct TkvBf16Meta {
#define TKV_BF16_META_DECLARE(name) int name;
    TKV_BF16_META_FIELDS(TKV_BF16_META_DECLARE)
#undef TKV_BF16_META_DECLARE
};

enum TkvBf16Role : int {
    kBf16Paged = 0,  // keys through the page table
    kBf16Flat,       // keys packed in one tensor
    kBf16Decode,     // stored keys to bf16 rows, once for the whole step (kv_fmt 3)
    kBf16RoleCount
};
