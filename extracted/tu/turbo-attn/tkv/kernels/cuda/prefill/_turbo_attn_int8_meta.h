// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// What an int8 prefill variant's host code needs to know about the variant,
// as plain data: the compile-time constants of _turbo_attn_int8.cu that
// ni8_prefill_forward reads, and host mirrors of the structs its kernels take
// by value. The decode family's twin is _turbo_attn_decode_meta.h, with the
// same split: the torch-free unit encodes the fields in a marker kernel's
// name (_turbo_attn_int8_kernels.cuh), and the launch pipeline
// (_turbo_attn_int8_host.h), compiled once per torch build, reads them.
//
// Plain C++: included by nvcc and by the host compiler alike.
#pragma once

#include <cstdint>

// Moves whenever a field, a mirror or a kernel role below changes meaning.
#define NI8_META_ABI 11
#define NI8_META_END 0x5e17

#define NI8_META_FIELDS(X)                                                        \
    X(abi)                                                                        \
    X(d) X(tm) X(tn) X(tnf) X(nthreads) X(smem_bytes)                             \
    X(bwk) X(bwv) X(prmt_k) X(prmt_v) X(ent_k) X(ent_v) X(lut_elem_k) X(lut_elem_v) \
    X(need_qscratch) X(need_vmax)                                                 \
    X(ring) X(ring_idx) X(vmax_ring_idx) X(ring_map) X(predec)                    \
    X(softcap) X(alibi) X(relbias) X(persist) X(sched) X(pair) X(seqgrid) X(fresh)        \
    X(rq_k) X(rq_v) X(sparse) X(codec_only) X(vfold)

struct Ni8Meta {
#define NI8_META_DECLARE(name) int name;
    NI8_META_FIELDS(NI8_META_DECLARE)
#undef NI8_META_DECLARE
};

// The kernels ni8_prefill_forward launches, by role; null where the build has
// none (the pre-decode without NI8_PREDEC, the pair prototype's mainloop
// without NI8_PAIR, the plain mainloop with it).
enum Ni8Role : int {
    kNi8QuantizeQ = 0,
    kNi8Vmax,
    kNi8Predecode,
    kNi8Prefill,
    kNi8PrefillPair,
    kNi8SparseTiles,
    kNi8SparseMark,
    kNi8SparseScan,
    kNi8RoleCount
};

struct Ni8Kernels {
    const void* k[kNi8RoleCount] = {};
};

// Host mirrors, held field by field to the real structs by the translation
// unit (_turbo_attn_int8_kernels.cuh).
struct Ni8HostParams {  // Ni8Params
    const void* q_bf16;
    const int8_t* q_i8;
    const float* q_scale;
    const uint8_t* kv;
    const int* block_table;
    const int* cu_q;
    const int* cu_k;
    const uint32_t* k_tab;
    const uint32_t* v_tab;
    const uint8_t* k_lut;
    const uint8_t* v_lut;
    const float* vmax;
    const void* fresh_k;
    const void* fresh_v;
    const int* cached_len;
    const int* fresh_off;
    int total_fresh;
    int has_fresh;
    void* out;
    float* lse;
    int num_q_heads;
    int num_kv_heads;
    int gqa;
    int page_size;
    int bt_row_stride;
    long long total_bytes;
    long long page_stride;
    int k_packed_off;
    int v_packed_off;
    int k_norm_off;
    int v_norm_off;
    int code_stride;
    int norm_pull;
    int causal;
    int wsl;
    int wsr;
    const float* sink;
    const int* ancestor;
    int ancestor_m;
    int ancestor_seq_stride;
    int num_splits;
    float* o_accum;
    float* lse_accum;
    float k_unit;
    float v_unit;
    float scale_log2e;
    int num_m_blocks;
    int splits_launch;
    int n_items;
    int num_seqs;
    int* tile_counter;
    int q_rows_total;
    unsigned long long* prof;
    const int8_t* pd_k;
    const int8_t* pd_v;
    const float* pd_kn;
    const float* pd_vn;
    int pd_keys;
    int pd_vpad;
    int pd_fresh;
    int kv_lo;
    int kv_hi;
    int carry;
    const int8_t* ring_q;
    const float* ring_s;
    const int* ring_tag;
    int ring_w;
    int ring_entries;
    int* ring_idx;
    const float* alibi_slopes;
    float softcap_l2;
    float inv_softcap_l2;
    const float* pd_iv;
    int pd_z;
    long long out_tok_stride;
    long long q_tok;
    long long kv_tok;
    const float* norm_q;
    const float* norm_k;
    float norm_eps;
    const float* rope_cos;
    const float* rope_sin;
    long long rope_tok;
    int rope_pair;
    int pool;
    const int* pool_map;
    const float* rel_r;
    const float* rel_p;
    const uint32_t* rel_pt;
    int rel_e;
    int sink_tok;
    const int* sp_cnt;
    const int* sp_idx;
    const uint32_t* sp_kmask;
    const uint32_t* sp_tfull;
    int sp_tfw;
    int sp_cap;
    int sp_bs;
    int sp_mw;
    int sp_direct;
    const int* sp_cidx;
    const int* sp_upage;
    const int* sp_ucnt;
    int sp_ucap;
};

struct Ni8HostInit {  // Ni8Init
    float* vmax;
    int n_vmax;
    float* lse;
    long long n_lse;
    int* pool_map;
    int pool_items;
    int pool;
    int pool_wave;
    int num_splits;
    const int* cu_q;
    const int* cu_k;
    int num_seqs;
    int gqa;
    int causal;
};
