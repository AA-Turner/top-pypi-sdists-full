// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// What a fused compress-store variant's host code needs to know about the
// variant, as plain data: the compile-time constants of
// _cuda_compress_store.cu that its entries read, and host mirrors of the
// structs its kernels take by value. The decode family's twin is
// _turbo_attn_decode_meta.h, with the same split: the torch-free unit encodes
// the fields in a marker kernel's name (_cuda_compress_store_kernels.cuh), and
// the launch pipeline (_cuda_compress_store_host.h), compiled once per torch
// build, reads them.
//
// Plain C++: included by nvcc and by the host compiler alike.
#pragma once

#include <cstdint>

// Moves whenever a field, a mirror or a kernel role below changes meaning.
#define CS_META_ABI 4
#define CS_META_END 0x3c51

#define CS_META_FIELDS(X)                                                          \
    X(abi)                                                                         \
    X(head_dim) X(d_pad) X(ept) X(num_kv_heads) X(total_bytes) X(page_tail)        \
    X(warps_per_block) X(vq_mode_k) X(vq_mode_v) X(rc_vq)                          \
    /* The OSCAR rotation's tiles (_oscar_rotate.cuh). */                          \
    X(oscar_tile_c) X(oscar_rows) X(oscar_wide_tile_c) X(oscar_wide_tile_r)        \
    X(oscar_wide_threads)

struct CsMeta {
#define CS_META_DECLARE(name) int name;
    CS_META_FIELDS(CS_META_DECLARE)
#undef CS_META_DECLARE
};

// The kernels the entries launch, by role; null where the build has none. A
// page-tail build has a store kernel per served page size (16, 256) and one
// that reads it at run time; a flat build only the last. The OSCAR roles
// exist at a power-of-two head dim only, the wide ones, rotate+compress and the
// prefill rotate+compress at head_dim <= 256.
enum CsRole : int {
    kCsStore = 0,     // fused_compress_store_kernel<0>
    kCsStore16,       // fused_compress_store_kernel<16>
    kCsStore256,      // fused_compress_store_kernel<256>
    kCsOscarRows,     // tq_oscar_rotate_rows_kernel<HEAD_DIM>
    kCsOscarWide,     // tq_oscar_rotate_rows_wide_kernel<HEAD_DIM>
    kCsRcRows,        // tkv_rotate_compress_kernel<HEAD_DIM, false>
    kCsRcWide,        // tkv_rotate_compress_kernel<HEAD_DIM, true>
    kCsPrc,           // tkv_prefill_rotate_compress_kernel<HEAD_DIM>
    kCsRoleCount
};

struct CsKernels {
    const void* k[kCsRoleCount] = {};
};

// Host mirrors, held field by field to the real structs by the translation
// unit (_cuda_compress_store_kernels.cuh).
struct CsHostPreArgs {  // TkvPreArgs
    const void* q_raw;
    void* q_out;
    const void* k_raw;
    const void* v_raw;
    void* k_out;
    void* v_out;
    long long q_tok_stride;
    long long q_head_stride;
    long long k_tok_stride;
    long long v_tok_stride;
    int raw_f16;
    int rows;
    int num_q_heads;
    const void* q_norm_w;
    const void* k_norm_w;
    int norm_w_f32;
    int norm_mode;
    float eps;
    const void* positions;
    int pos_i32;
    const void* cos_t;
    const void* sin_t;
    int cs_f32;
    long long cs_stride;
    int rot_dim;
    const float* q_rot_scale;
};

struct CsHostRcArgs {  // TkvRcArgs
    uint8_t* kv_cache;
    const int64_t* slot_mapping;
    const float* k_bounds;
    const float* v_bounds;
    const float* k_cents;
    const float* v_cents;
    const float* k_scale_inv;
    const float* v_scale_inv;
    const float* vq_k;
    const float* vq_v;
    int8_t* ring_q;
    float* ring_s;
    const int64_t* ring_dst;
    int64_t ring_rows;
    int slot_stride;
    int page_size;
    int64_t page_stride;
    int n_rows;
    int* counters;
    CsHostPreArgs pre;
};

// The prefill rotate+compress (_oscar_prefill_compress.cuh): a K/V CTA takes
// kCsPrcRows rows of one (side, head), a query CTA's warp kCsPrcQHeads query
// heads of one token.
constexpr int kCsPrcRows = 64;
constexpr int kCsPrcWarps = 8;
constexpr int kCsPrcQHeads = 4;

struct CsHostPrcArgs {  // TkvPrcArgs
    CsHostRcArgs rc;
    const void* mats_k;
    const void* mats_v;
    const void* key;
    const void* value;
    long long key_tok_stride;
    long long value_tok_stride;
    void* k_rot_out;
    void* v_rot_out;
    int rows;
    int kv_ctas;
};

struct CsHostOscarRowAddr {  // TqOscarRowAddr
    int inner;
    int stride_o0, stride_o1, stride_h;
};

struct CsHostOscarProblem {  // TqOscarProblem
    const void* x;
    CsHostOscarRowAddr x_addr;
    const void* mats;
    void* y;
    CsHostOscarRowAddr y_addr;
    int num_heads;
    int x_logical;
    int y_logical;
    int mat_group;
    int row_mult = 1;
};

struct CsHostOscarProblems {  // TqOscarProblems
    CsHostOscarProblem p[3];
    int count;
};
