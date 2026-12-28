// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// What a decode variant's host code needs to know about the variant (the
// single-token entries, the MTP / verify entries of a TQ_BLOCK_M > 1 build,
// and the shared-latent MLA and latent-MQA entries), as plain data: the compile-time constants of
// _turbo_attn_decode.cu that the launch pipeline reads, and host mirrors of
// the structs its kernels take by value.
//
// One definition for both sides of the torch-free split (tkv/kernels/_devmod.py):
// - the variant's translation unit, built with no torch, computes every field
//   from its own constexprs (_turbo_attn_decode_kernels.cuh) and carries them
//   in its fatbin as the template arguments of an empty marker kernel, so the
//   host reads them off the kernel's name with no device access;
// - the launch pipeline (_turbo_attn_decode_host.h), compiled once per torch
//   build, reads them at run time instead of as macros.
//
// Plain C++: included by nvcc and by the host compiler alike.
#pragma once

#include <cstdint>

// Moves whenever a field, a mirror or a kernel role below changes meaning;
// the adapter refuses a module that carries another.
#define TQ_DECODE_META_ABI 11
// Also used as the split-reduction store template argument; bool false/true retain their ABI.
constexpr int kTqRoundedFloatStore = 2;

// Marks the end of the encoded field list, so a truncated or reordered list
// cannot be read as a shorter valid one.
#define TQ_DECODE_META_END 0x7d3c

// X(name): every field, in encoding order.
#define TQ_DECODE_META_FIELDS(X)                                                   \
    X(abi)                                                                         \
    /* Which entries the build has (TQ_COMPILE_CODEC / _BYPASS / TQ_HEADPACK). */  \
    X(codec) X(bypass) X(headpack)                                                 \
    X(gqa)              /* BDY: query heads per KV head */                         \
    X(bdx)              /* lanes per head row */                                   \
    X(head_dim)         /* TQ_HEAD_DIM: the lane width partials keep */            \
    X(logical_head_dim) X(vec_size) X(vec_size_r)                                  \
    X(k_bw) X(v_bw) X(tile_tokens)                                                 \
    X(emit_lse) X(fuse_oscar_q) X(fuse_oscar_out)                                  \
    X(ring) X(ring_map) X(reduce_nchunk) X(alibi) X(relbias) X(io_fp16) X(swa)         \
    X(warp_reduce_max_splits)                                                      \
    /* The codec attend kernel: threads, dynamic SMEM, codec tables. */            \
    X(c_block) X(c_smem) X(c_codec_floats) X(c_single_final)                       \
    X(c_mma) X(c_k_row) X(c_v_row) X(c_chunk)                                      \
    X(hp_warps)                                                                    \
    /* The bypass attend kernel. */                                                \
    X(b_block) X(b_smem) X(b_single_final) X(b_mma) X(b_chunk) X(b_elem_bytes)     \
    /* The OSCAR rotation's tiles (_oscar_rotate.cuh). */                          \
    X(oscar_tile_c) X(oscar_rows) X(oscar_wide_tile_c) X(oscar_wide_tile_r)        \
    X(oscar_wide_threads)                                                          \
    /* MTP / verify builds (TQ_BLOCK_M > 1): rows, row groups, the reduce. */     \
    X(block_m) X(mtp_row_tile) X(mtp_row_groups) X(reduce_nwarps)                 \
    X(mtp_target_blocks) X(emit_aging)                                             \
    /* The MTP codec attend kernel: block.y, dynamic SMEM, its bodies. */         \
    X(cm_block_y) X(cm_smem) X(cm_wide) X(cm_verify_mma) X(cm_mma_warps)           \
    X(cm_k_row) X(cm_v_row) X(cm_chunk)                                            \
    /* The MTP bypass attend kernel. */                                            \
    X(bm_block_y) X(bm_smem) X(bm_wide) X(bm_verify_mma)                           \
    /* Shared-latent builds: MLA (TQ_VEC_SIZE_R > 0) or latent MQA. */            \
    X(mla) X(latent_mqa) X(head_dim_v) X(tail_dim) X(bdz)                          \
    /* Their attend kernel: threads, SIMT dynamic SMEM, the tensor-core body. */  \
    X(sl_block) X(sl_smem) X(sl_mma)                                               \
    /* The tensor-core body's dynamic SMEM at one query row (TqLatentMma<1>), */  \
    /* codec + max(fixed + ring_rows * slot pitch, merge). */                      \
    X(sl1_codec) X(sl1_fixed) X(sl1_ring_rows) X(sl1_merge)                       \
    /* The MLA MTP attend kernel (TQ_BLOCK_M > 1), and its body at block_m rows. */ \
    X(slm_block) X(slm_smem)                                                       \
    X(slm_codec) X(slm_fixed) X(slm_ring_rows) X(slm_merge)                       \
    /* The stream-K body (_turbo_attn_decode_streamk.cuh) is the MLA attend. */   \
    X(sl_streamk)                                                                  \
    /* The codec verify attend is the stream-K GQA kernel. */                     \
    X(c_streamk)

struct TqDecodeMeta {
#define TQ_DECODE_META_DECLARE(name) int name;
    TQ_DECODE_META_FIELDS(TQ_DECODE_META_DECLARE)
#undef TQ_DECODE_META_DECLARE
};

// The kernels the launch pipeline launches, by role. A role a build does not
// have is null. Two roles may name one kernel (TQ_REDUCE_NCHUNK == 1 makes
// the chunked reduces the unchunked ones).
enum TqDecodeRole : int {
    kTqAttendCodec = 0,
    kTqAttendBypass,
    kTqAttendHeadpack,
    kTqReduceWarp,          // tq_splitk_reduce_kernel_warp, unchunked
    kTqReduceWarpChunked,   // ... over HEAD_DIM / 32 / TQ_REDUCE_NCHUNK lanes
    kTqReduceSplit,         // tq_splitk_reduce_kernel_split, NCHUNK = 1
    kTqReduceSplitChunked,  // ... NCHUNK = TQ_REDUCE_NCHUNK
    kTqReduceGroup,         // the two-level reduce's first level
    kTqOscarRows,           // tq_oscar_rotate_rows_kernel
    kTqOscarWide,           // tq_oscar_rotate_rows_wide_kernel (D <= 256)
    kTqMtpAttendCodec,      // tq_decode_unified_splitk_mtp_kernel, codec
    kTqMtpAttendBypass,     // ... bypass
    kTqMtpAgingSum,         // tq_verify_wide_aging_sum (the wide verify's aging emit)
    kTqMtpReduce,           // tq_splitk_reduce_kernel_split_mtp
    kTqAttendMla,           // tq_decode_unified_splitk_kernel, MlaDecodeLoader
    kTqAttendLatentMqa,     // ... BypassLatentMqaDecodeLoader
    kTqMtpAttendMla,        // tq_decode_unified_splitk_mtp_kernel, MlaDecodeLoader
    kTqReduceSplitRot,      // tq_splitk_reduce_rot_kernel: the split reduce with the value rotation and gate
    kTqReduceMlaRoundedFloat,
    // From meta ABI 5 every reduce is built in both forms, so whether a launch writes the
    // softmax LSE is the caller's lse pointer, not a build: the roles above are the forms
    // that do not write it, these the forms that do (tq_host::reduce_role).
    kTqReduceWarpLse,
    kTqReduceWarpChunkedLse,
    kTqReduceSplitLse,
    kTqReduceSplitChunkedLse,
    kTqMtpReduceLse,
    kTqReduceMlaRoundedFloatLse,
    // From meta ABI 9 every MTP build carries the phase-2 split-K reduce at all three
    // warp counts {1, 4, 8} (both with and without LSE write), selected at launch time.
    kTqMtpReduce4,
    kTqMtpReduce8,
    kTqMtpReduce4Lse,
    kTqMtpReduce8Lse,
    // From meta ABI 10 every MTP build carries separate RangePolicy_SWA attend
    // entry points alongside RangePolicy_FullAttention so full-attention MTP
    // keeps compile-time row_lo_for == 0 (zero register/spill regression) while
    // SWA MTP still shares the same .so without a separate _rngswa build.
    kTqMtpAttendCodecSwa,
    kTqMtpAttendBypassSwa,
    kTqMtpAgingSumSwa,
    kTqMtpAttendMlaSwa,
    kTqRoleCount
};

struct TqDecodeKernels {
    const void* k[kTqRoleCount] = {};
};

// Host mirrors of the by-value kernel arguments. The translation unit
// static_asserts each mirror field by field against the real struct
// (_turbo_attn_decode_kernels.cuh), so a change to one fails the build of
// the other side's twin rather than a launch.
struct TqHostCodecTensors {  // TkvDecodeLoader::LoaderTensors
    const float* k_centroids;
    const float* v_centroids;
    int k_packed_off;
    int k_norm_off;
    int v_packed_off;
    int v_norm_off;
    int k_packed_dim;
    int v_packed_dim;
    int norm_pull;
    int vec_dequant;
    const int8_t* ring_q;
    const float* ring_s;
    const int32_t* ring_tag;
    int32_t* ring_mass;
    int ring_w;
    int ring_entries;
};

struct TqHostBypassTensors {  // BypassDecodeLoaderT<...>::LoaderTensors
    int k_off;
    int v_off;
    int k_dim_bytes;
    int v_dim_bytes;
    float q_scale;
};

struct TqHostMlaTensors {  // MlaDecodeLoader::LoaderTensors
    const float* k_centroids;
    int k_packed_off;
    int k_norm_off;
    int rope_off;
    int k_packed_dim;
    float q_scale;
    int64_t cache_bytes;
};

struct TqHostLatentMqaTensors {  // BypassLatentMqaDecodeLoader::LoaderTensors
    int nope_off;
    int scale_off;
    int rope_off;
    int nope_dim;
    int group_shift;
    float q_scale;
    int64_t cache_bytes;
};

struct TqHostOscarRowAddr {  // TqOscarRowAddr
    int inner;
    int stride_o0, stride_o1, stride_h;
};

struct TqHostOscarProblem {  // TqOscarProblem
    const void* x;
    TqHostOscarRowAddr x_addr;
    const void* mats;
    void* y;
    TqHostOscarRowAddr y_addr;
    int num_heads;
    int x_logical;
    int y_logical;
    int mat_group;
    int row_mult = 1;
};

struct TqHostSink {  // TqSink: the attention sink as the reduce and finalize kernels take it
    const float* ptr;
    int row_stride;
};

struct TqHostRotGate {  // TqRotGate: the reduce epilogue's rotation matrix and gate
    const void* rot;
    const void* gate;
    int gate_stride;
    int rot_fp32;
    long long rot_head_stride;  // elements between KV heads' matrices; 0 = one matrix for every head
    int rot_gqa;                // query heads per KV head, read only when rot_head_stride != 0
};

struct TqHostFinal {  // TqFinal: a single-token attend's one-split finish, sink and work list
    void* o;
    int o_stride_n;
    int o_stride_h;
    TqHostSink sink;
    float* lse;
    int lse_stride_n;
    const void* plan;
    int plan_rows;
    int* plan_counter;
    int o_float;
    const void* out_gate;
    int out_gate_stride;
};

struct TqHostOscarProblems {  // TqOscarProblems
    TqHostOscarProblem p[3];
    int count;
};
