// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// What the auxiliary kernels' launch pipeline (_tkv_aux_host.h) needs to know
// about a device-only module of one of its families (page-metadata, the
// prefill split combine, sparse top-k, the MLA gather-dequant, the pooled
// compress-store and the indexer RoPE + Hadamard + FP4): each module's
// constants, carried as the template arguments of an empty marker kernel
// (the decode family's _turbo_attn_decode_meta.h has the same split), and
// the kernels the pipeline launches, by role.
//
// Plain C++: included by nvcc and by the host compiler alike.
#pragma once

// Moves whenever a field or a role below changes meaning; the adapter refuses
// a module that carries another.
#define TKV_AUX_META_ABI 3
#define TKV_AUX_META_END 0x4a5d

// page-metadata: no variant axes, so only the ABI.
#define TKV_PAGE_META_FIELDS(X) X(abi)

struct TkvPageMetaMeta {
#define TKV_AUX_META_DECLARE(name) int name;
    TKV_PAGE_META_FIELDS(TKV_AUX_META_DECLARE)
#undef TKV_AUX_META_DECLARE
};

enum TkvPageMetaRole : int {
    kPmHeader = 0,  // compute_page_meta_header_kernel
    kPmCopy,        // compute_page_meta_copy_kernel
    kPmPlan,        // compute_decode_plan_kernel
    kPmRoleCount
};

// The split combine: its CTA width (TQ_COMBINE_THREADS).
#define TKV_COMBINE_META_FIELDS(X) X(abi) X(threads)

struct TkvCombineMeta {
#define TKV_AUX_META_DECLARE(name) int name;
    TKV_COMBINE_META_FIELDS(TKV_AUX_META_DECLARE)
#undef TKV_AUX_META_DECLARE
};

// The row matmul (_cuda_rows_matmul.cu): columns of a warp, most threads of a CTA.
#define TKV_ROWS_MM_COLS 64
#define TKV_ROWS_MM_THREADS 512
#define TKV_ROWS_MM_META_FIELDS(X) X(abi) X(cols) X(threads)

struct TkvRowsMmMeta {
#define TKV_AUX_META_DECLARE(name) int name;
    TKV_ROWS_MM_META_FIELDS(TKV_AUX_META_DECLARE)
#undef TKV_AUX_META_DECLARE
};

enum TkvRowsMmRole : int {
    kRowsMmBf16 = 0,  // 16 rows by 64 columns a warp
    kRowsMmFp16,
    kRowsMmBf16Few,  // 16 by 32
    kRowsMmFp16Few,
    kRowsMmBf16Some,  // 32 by 32
    kRowsMmFp16Some,
    kRowsMmBf16Many,  // 32 by 64
    kRowsMmFp16Many,
    kRowsMmBf16Still,  // 16 by 64 in place, in the spans of the long form
    kRowsMmFp16Still,
    kRelLogits,  // tkv_rel_logits_kernel
    kRowsMmRoleCount
};

// How many spans the sum over the keys is cut in: a function of the matrix and
// of whether the step is a long one, because a row's sum, and so its bits, follow it.
#ifdef __CUDACC__
__host__ __device__
#endif
inline int tkv_rows_mm_parts(int k_dim, int n_dim, bool many)
{
    const int parts = many ? 2 : 4;
    return k_dim >= 128 && k_dim % (16 * parts) == 0 && n_dim <= 4 * TKV_ROWS_MM_COLS ? parts : 1;
}

// The sparse indexer's selection family (_cuda_sparse_topk.cu): its CTA
// width, the radix histogram's bins, which size the dynamic SMEM, and the
// fused score-select's tile: key columns per CTA, the widest index head and
// the most (token, head) rows one CTA stages.
#define TKV_TOPK_META_FIELDS(X) \
    X(abi) X(threads) X(max_bins) X(score_cols) X(max_dim) X(max_rows)

struct TkvTopkMeta {
#define TKV_AUX_META_DECLARE(name) int name;
    TKV_TOPK_META_FIELDS(TKV_AUX_META_DECLARE)
#undef TKV_AUX_META_DECLARE
};

enum TkvTopkRole : int {
    kTopkSelect = 0,   // tq_sparse_topk_kernel
    kTopkIndexPlan,    // tq_sparse_index_plan_kernel
    kTopkIndexScore,   // tq_sparse_index_score_kernel
    kTopkIndexScoreRing,  // tq_sparse_index_score_ring_kernel
    kTopkIndexKeyStore,   // tq_sparse_index_key_store_kernel
    kTopkIndexScoreVerify,   // tq_sparse_index_score_verify_kernel
    kTopkIndexSelectVerify,  // tq_sparse_index_select_verify_kernel
    kTopkIndexMergeVerify,   // tq_sparse_index_merge_verify_kernel
    kTopkBuildUnionPages,    // tq_build_union_pages_kernel
    kTopkRoleCount
};

// The MLA gather-dequant (_cuda_mla_dequant_gather.cu): its slot geometry and
// CTA shape.
#define TKV_MLA_GATHER_META_FIELDS(X) \
    X(abi) X(nope_head_dim) X(rope_head_dim) X(n_k_cent) X(slot_bytes) X(bdx) X(bdy)

struct TkvMlaGatherMeta {
#define TKV_AUX_META_DECLARE(name) int name;
    TKV_MLA_GATHER_META_FIELDS(TKV_AUX_META_DECLARE)
#undef TKV_AUX_META_DECLARE
};

// The pooled compress-store (_cuda_pooled_compress_store.cu): its stream
// geometry and CTA width.
#define TKV_POOLED_META_FIELDS(X) X(abi) X(width) X(rope) X(span) X(slot_bytes) X(threads)

struct TkvPooledMeta {
#define TKV_AUX_META_DECLARE(name) int name;
    TKV_POOLED_META_FIELDS(TKV_AUX_META_DECLARE)
#undef TKV_AUX_META_DECLARE
};

// The indexer query's RoPE + Hadamard + FP4 (_cuda_rope_hadamard_fp4.cu).
#define TKV_RHFP4_META_FIELDS(X) X(abi) X(dim) X(rope) X(bf16) X(rows_per_block) X(block)

struct TkvRhfp4Meta {
#define TKV_AUX_META_DECLARE(name) int name;
    TKV_RHFP4_META_FIELDS(TKV_AUX_META_DECLARE)
#undef TKV_AUX_META_DECLARE
};
