// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// A single-token decode variant's kernels and constants, for the launch
// pipeline (_turbo_attn_decode_host.h). Included by _turbo_attn_decode.cu
// after the kernels, in both builds:
// - the in-process extension, where the table holds the kernels' host stubs;
// - the device-only module (tkv/kernels/_devmod.py, -DTQ_DEVICE_ONLY), where
//   no host code is emitted: the table instantiates exactly the kernels the
//   pipeline launches, and the meta marker kernel carries the constants.
//
// The kernels are the same machine code either way;
// tests/kernels/test_decode_devmod_sass.py asserts that kernel by kernel.
//
// Scope: every decode entry. The single-token codec and bypass decodes,
// head-packed or not, and the MTP / verify codec and bypass decodes
// (TQ_VEC_SIZE_R == 0); the shared-latent decodes, MLA (TQ_VEC_SIZE_R > 0,
// single-token and MTP) and latent MQA (TQ_COMPILE_LATENT_MQA).
#pragma once

#include <cstddef>
#include <type_traits>

#include "_turbo_attn_decode_meta.h"

// The entries a build compiles: the GQA-family codec and bypass entries only
// at TQ_VEC_SIZE_R == 0, the MLA ones only above it, latent MQA by its switch.
#define TQ_TABLE_CODEC (TQ_VEC_SIZE_R == 0 && TQ_COMPILE_CODEC)
#define TQ_TABLE_BYPASS (TQ_VEC_SIZE_R == 0 && TQ_COMPILE_BYPASS)
#define TQ_TABLE_MLA (TQ_VEC_SIZE_R > 0)
#define TQ_TABLE_LATENT_MQA (TQ_VEC_SIZE_R == 0 && TQ_COMPILE_LATENT_MQA)
// An MTP translation unit (TQ_BLOCK_M > 1) also carries the single-token
// entries in process; its device-only build holds the MTP kernels alone.
#if defined(TQ_DEVICE_ONLY) && TQ_BLOCK_M > 1
#define TQ_TABLE_SINGLE 0
#else
#define TQ_TABLE_SINGLE 1
#endif

// The split count up to which one warp merges a row (tq_splitk_reduce_kernel_warp).
// A different value names different kernels, which the SASS-identity test
// reports as missing.
constexpr int kTqWarpReduceMaxSplits = 4;

// ── host mirrors, field by field ────────────────────────────────────
#define TQ_MIRROR(real, mirror, field)                                         \
    static_assert(offsetof(real, field) == offsetof(mirror, field)             \
                      && sizeof(((real*)0)->field) == sizeof(((mirror*)0)->field), \
                  #mirror "." #field " does not mirror " #real)
static_assert(sizeof(TkvDecodeLoader::LoaderTensors) == sizeof(TqHostCodecTensors)
                  && alignof(TkvDecodeLoader::LoaderTensors) == alignof(TqHostCodecTensors),
              "TqHostCodecTensors does not mirror TkvDecodeLoader::LoaderTensors");
static_assert(sizeof(TqSink) == sizeof(TqHostSink) && alignof(TqSink) == alignof(TqHostSink),
              "TqHostSink does not mirror TqSink");
TQ_MIRROR(TqSink, TqHostSink, ptr);
static_assert(sizeof(TqFinal) == sizeof(TqHostFinal) && alignof(TqFinal) == alignof(TqHostFinal),
              "TqHostFinal does not mirror TqFinal");
TQ_MIRROR(TqFinal, TqHostFinal, o);
TQ_MIRROR(TqFinal, TqHostFinal, o_stride_n);
TQ_MIRROR(TqFinal, TqHostFinal, o_stride_h);
TQ_MIRROR(TqFinal, TqHostFinal, sink);
TQ_MIRROR(TqFinal, TqHostFinal, lse);
TQ_MIRROR(TqFinal, TqHostFinal, lse_stride_n);
TQ_MIRROR(TqFinal, TqHostFinal, plan);
TQ_MIRROR(TqFinal, TqHostFinal, plan_rows);
TQ_MIRROR(TqFinal, TqHostFinal, plan_counter);
TQ_MIRROR(TqFinal, TqHostFinal, o_float);
TQ_MIRROR(TqFinal, TqHostFinal, out_gate);
TQ_MIRROR(TqFinal, TqHostFinal, out_gate_stride);
TQ_MIRROR(TqSink, TqHostSink, row_stride);
static_assert(sizeof(TqRotGate) == sizeof(TqHostRotGate) && alignof(TqRotGate) == alignof(TqHostRotGate),
              "TqHostRotGate does not mirror TqRotGate");
TQ_MIRROR(TqRotGate, TqHostRotGate, rot);
TQ_MIRROR(TqRotGate, TqHostRotGate, gate);
TQ_MIRROR(TqRotGate, TqHostRotGate, gate_stride);
TQ_MIRROR(TqRotGate, TqHostRotGate, rot_fp32);
TQ_MIRROR(TqRotGate, TqHostRotGate, rot_head_stride);
TQ_MIRROR(TqRotGate, TqHostRotGate, rot_gqa);
TQ_MIRROR(TkvDecodeLoader::LoaderTensors, TqHostCodecTensors, k_centroids);
TQ_MIRROR(TkvDecodeLoader::LoaderTensors, TqHostCodecTensors, v_centroids);
TQ_MIRROR(TkvDecodeLoader::LoaderTensors, TqHostCodecTensors, k_packed_off);
TQ_MIRROR(TkvDecodeLoader::LoaderTensors, TqHostCodecTensors, k_norm_off);
TQ_MIRROR(TkvDecodeLoader::LoaderTensors, TqHostCodecTensors, v_packed_off);
TQ_MIRROR(TkvDecodeLoader::LoaderTensors, TqHostCodecTensors, v_norm_off);
TQ_MIRROR(TkvDecodeLoader::LoaderTensors, TqHostCodecTensors, k_packed_dim);
TQ_MIRROR(TkvDecodeLoader::LoaderTensors, TqHostCodecTensors, v_packed_dim);
TQ_MIRROR(TkvDecodeLoader::LoaderTensors, TqHostCodecTensors, norm_pull);
TQ_MIRROR(TkvDecodeLoader::LoaderTensors, TqHostCodecTensors, vec_dequant);
TQ_MIRROR(TkvDecodeLoader::LoaderTensors, TqHostCodecTensors, ring_q);
TQ_MIRROR(TkvDecodeLoader::LoaderTensors, TqHostCodecTensors, ring_s);
TQ_MIRROR(TkvDecodeLoader::LoaderTensors, TqHostCodecTensors, ring_tag);
TQ_MIRROR(TkvDecodeLoader::LoaderTensors, TqHostCodecTensors, ring_w);
TQ_MIRROR(TkvDecodeLoader::LoaderTensors, TqHostCodecTensors, ring_entries);

static_assert(sizeof(BypassDecodeLoader::LoaderTensors) == sizeof(TqHostBypassTensors)
                  && alignof(BypassDecodeLoader::LoaderTensors) == alignof(TqHostBypassTensors),
              "TqHostBypassTensors does not mirror BypassDecodeLoader::LoaderTensors");
TQ_MIRROR(BypassDecodeLoader::LoaderTensors, TqHostBypassTensors, k_off);
TQ_MIRROR(BypassDecodeLoader::LoaderTensors, TqHostBypassTensors, v_off);
TQ_MIRROR(BypassDecodeLoader::LoaderTensors, TqHostBypassTensors, k_dim_bytes);
TQ_MIRROR(BypassDecodeLoader::LoaderTensors, TqHostBypassTensors, v_dim_bytes);
TQ_MIRROR(BypassDecodeLoader::LoaderTensors, TqHostBypassTensors, q_scale);

#if TQ_WINDOW_SPAN
// The host passes TqHostMlaTensors with the span pointer after it
// (tq_host::MlaSpanTensors in _turbo_attn_decode_host.h).
static_assert(offsetof(MlaDecodeLoader::LoaderTensors, window_span) == sizeof(TqHostMlaTensors)
                  && sizeof(MlaDecodeLoader::LoaderTensors)
                         == sizeof(TqHostMlaTensors) + sizeof(const int32_t*)
                  && alignof(MlaDecodeLoader::LoaderTensors) == alignof(TqHostMlaTensors),
              "TqHostMlaTensors + span does not mirror MlaDecodeLoader::LoaderTensors");
#else
static_assert(sizeof(MlaDecodeLoader::LoaderTensors) == sizeof(TqHostMlaTensors)
                  && alignof(MlaDecodeLoader::LoaderTensors) == alignof(TqHostMlaTensors),
              "TqHostMlaTensors does not mirror MlaDecodeLoader::LoaderTensors");
#endif
TQ_MIRROR(MlaDecodeLoader::LoaderTensors, TqHostMlaTensors, k_centroids);
TQ_MIRROR(MlaDecodeLoader::LoaderTensors, TqHostMlaTensors, k_packed_off);
TQ_MIRROR(MlaDecodeLoader::LoaderTensors, TqHostMlaTensors, k_norm_off);
TQ_MIRROR(MlaDecodeLoader::LoaderTensors, TqHostMlaTensors, rope_off);
TQ_MIRROR(MlaDecodeLoader::LoaderTensors, TqHostMlaTensors, k_packed_dim);
TQ_MIRROR(MlaDecodeLoader::LoaderTensors, TqHostMlaTensors, q_scale);
TQ_MIRROR(MlaDecodeLoader::LoaderTensors, TqHostMlaTensors, cache_bytes);

static_assert(sizeof(BypassLatentMqaDecodeLoader::LoaderTensors) == sizeof(TqHostLatentMqaTensors)
                  && alignof(BypassLatentMqaDecodeLoader::LoaderTensors)
                         == alignof(TqHostLatentMqaTensors),
              "TqHostLatentMqaTensors does not mirror BypassLatentMqaDecodeLoader::LoaderTensors");
TQ_MIRROR(BypassLatentMqaDecodeLoader::LoaderTensors, TqHostLatentMqaTensors, nope_off);
TQ_MIRROR(BypassLatentMqaDecodeLoader::LoaderTensors, TqHostLatentMqaTensors, scale_off);
TQ_MIRROR(BypassLatentMqaDecodeLoader::LoaderTensors, TqHostLatentMqaTensors, rope_off);
TQ_MIRROR(BypassLatentMqaDecodeLoader::LoaderTensors, TqHostLatentMqaTensors, nope_dim);
TQ_MIRROR(BypassLatentMqaDecodeLoader::LoaderTensors, TqHostLatentMqaTensors, group_shift);
TQ_MIRROR(BypassLatentMqaDecodeLoader::LoaderTensors, TqHostLatentMqaTensors, q_scale);
TQ_MIRROR(BypassLatentMqaDecodeLoader::LoaderTensors, TqHostLatentMqaTensors, cache_bytes);

static_assert(sizeof(TqOscarRowAddr) == sizeof(TqHostOscarRowAddr), "TqHostOscarRowAddr");
TQ_MIRROR(TqOscarRowAddr, TqHostOscarRowAddr, inner);
TQ_MIRROR(TqOscarRowAddr, TqHostOscarRowAddr, stride_o0);
TQ_MIRROR(TqOscarRowAddr, TqHostOscarRowAddr, stride_o1);
TQ_MIRROR(TqOscarRowAddr, TqHostOscarRowAddr, stride_h);
static_assert(sizeof(TqOscarProblem) == sizeof(TqHostOscarProblem)
                  && alignof(TqOscarProblem) == alignof(TqHostOscarProblem),
              "TqHostOscarProblem does not mirror TqOscarProblem");
TQ_MIRROR(TqOscarProblem, TqHostOscarProblem, x);
TQ_MIRROR(TqOscarProblem, TqHostOscarProblem, x_addr);
TQ_MIRROR(TqOscarProblem, TqHostOscarProblem, mats);
TQ_MIRROR(TqOscarProblem, TqHostOscarProblem, y);
TQ_MIRROR(TqOscarProblem, TqHostOscarProblem, y_addr);
TQ_MIRROR(TqOscarProblem, TqHostOscarProblem, num_heads);
TQ_MIRROR(TqOscarProblem, TqHostOscarProblem, x_logical);
TQ_MIRROR(TqOscarProblem, TqHostOscarProblem, y_logical);
TQ_MIRROR(TqOscarProblem, TqHostOscarProblem, mat_group);
TQ_MIRROR(TqOscarProblem, TqHostOscarProblem, row_mult);
static_assert(sizeof(TqOscarProblems) == sizeof(TqHostOscarProblems), "TqHostOscarProblems");
TQ_MIRROR(TqOscarProblems, TqHostOscarProblems, p);
TQ_MIRROR(TqOscarProblems, TqHostOscarProblems, count);
#undef TQ_MIRROR

#if TQ_TABLE_MLA
// The single-token kernel's SMEM ahead of an MLA build's codec table: the
// wide body's slice tiles and rings (an fp16-exact table), else one K(=V)
// tile plus the score tail. A template, so the branch not taken is never
// instantiated.
template <typename L>
__host__ __device__ constexpr int tq_shared_latent_kv_bytes()
{
    if constexpr (tq_decode_mma_wide_on<L>())
        return tq_decode_mma_kv_bytes<L>();
    else
        return TILE_TOKENS * (HEAD_DIM_V + SMEM_PAD_FLOATS + HEAD_DIM_R)
             * (int)sizeof(typename L::SmemDtype);
}
#endif

// ── the variant's constants ─────────────────────────────────────────
constexpr TqDecodeMeta tq_decode_meta_value()
{
    TqDecodeMeta m{};
    m.abi = TQ_DECODE_META_ABI;
    m.codec = TQ_TABLE_CODEC ? 1 : 0;
    m.bypass = TQ_TABLE_BYPASS ? 1 : 0;
    m.headpack = TQ_HEADPACK ? 1 : 0;
    m.gqa = BDY;
    m.bdx = BDX;
    m.head_dim = TQ_HEAD_DIM;
    m.logical_head_dim = LOGICAL_HEAD_DIM;
    m.vec_size = VEC_SIZE;
    m.vec_size_r = TQ_VEC_SIZE_R;
    m.k_bw = K_BIT_WIDTH;
    m.v_bw = V_BIT_WIDTH;
    m.tile_tokens = TILE_TOKENS;
    m.emit_lse = EMIT_LSE ? 1 : 0;
    m.fuse_oscar_q = TQ_FUSE_OSCAR_Q ? 1 : 0;
    m.fuse_oscar_out = TQ_FUSE_OSCAR_OUT ? 1 : 0;
    m.ring = TQ_RING ? 1 : 0;
    m.ring_map = TQ_RING_MAP;
    m.reduce_nchunk = TQ_REDUCE_NCHUNK;
    m.alibi = TQ_ALIBI ? 1 : 0;
    m.relbias = TQ_RELBIAS ? 1 : 0;
    m.io_fp16 = TQ_IO_FP16 ? 1 : 0;
    m.swa = std::is_same_v<ActiveRangePolicy, RangePolicy_SWA> ? 1 : 0;
    m.warp_reduce_max_splits = kTqWarpReduceMaxSplits;
#if TQ_TABLE_CODEC
    {
        using L = TkvDecodeLoader;
        constexpr int floats = L::codec_smem_floats<K_BIT_WIDTH, V_BIT_WIDTH>();
        m.c_block = tq_decode_block_size<L>();
        m.c_codec_floats = floats;
        m.c_smem = tq_decode_kv_smem_bytes<L>() + floats * (int)sizeof(float);
#if TQ_HEADPACK
        m.c_single_final = 0;
        m.hp_warps = HP_WARPS;
#else
        m.c_single_final = tq_decode_single_split_final<L>() ? 1 : 0;
#endif
        m.c_mma = tq_decode_mma_on<L>() ? 1 : 0;
        if constexpr (tq_decode_mma_on<L>()) {
            // The wide body copies each 128-dim slice's bitstream (16 x BW
            // bytes), so its rows are the plain packed width.
            constexpr bool kWide = tq_decode_mma_wide_on<L>();
            m.c_k_row = kWide ? HEAD_DIM_V * K_BIT_WIDTH / 8 : L::row_bytes<K_BIT_WIDTH, VEC_SIZE>();
            m.c_v_row = kWide ? HEAD_DIM_V * V_BIT_WIDTH / 8 : L::row_bytes<V_BIT_WIDTH, VEC_SIZE>();
            m.c_chunk = kWide ? 16 : L::async_chunk<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>();
        }
    }
#endif
#if TQ_TABLE_BYPASS
    {
        using L = BypassDecodeLoader;
        constexpr int floats = L::codec_smem_floats<K_BIT_WIDTH, V_BIT_WIDTH>();
        m.b_block = tq_decode_block_size<L>();
        m.b_smem = tq_decode_mma_on<L>()
            ? tq_decode_kv_smem_bytes<L>() + floats * (int)sizeof(float)
            : 2 * TILE_TOKENS * (TQ_HEAD_DIM + SMEM_PAD_FLOATS)
                      * (int)sizeof(typename L::SmemDtype)
                  + floats * (int)sizeof(float);
        m.b_single_final = tq_decode_single_split_final<L>() ? 1 : 0;
        m.b_mma = tq_decode_mma_on<L>() ? 1 : 0;
        m.b_chunk = tq_mma_bypass_chunk();
        m.b_elem_bytes = (int)sizeof(TqIoDtype);
    }
#endif
    m.oscar_tile_c = TQ_OSCAR_TILE_C;
    m.oscar_rows = TQ_OSCAR_ROWS;
    if constexpr (TQ_HEAD_DIM <= 256) {
        m.oscar_wide_tile_c = TqOscarWideTile<TQ_HEAD_DIM>::TILE_C;
        m.oscar_wide_tile_r = TqOscarWideTile<TQ_HEAD_DIM>::TILE_R;
        m.oscar_wide_threads = TqOscarWideTile<TQ_HEAD_DIM>::THREADS;
    }
    m.block_m = TQ_BLOCK_M;
    m.emit_aging = EMIT_AGING_SCORES ? 1 : 0;
#if TQ_BLOCK_M > 1
    using Policy = OutputPolicy_MTP<TQ_BLOCK_M, MTP_ROW_TILE>;
    m.mtp_row_tile = MTP_ROW_TILE;
    m.mtp_row_groups = Policy::NUM_ROW_GROUPS;
    m.reduce_nwarps = REDUCE_NWARPS;
    m.mtp_target_blocks = TQ_MTP_TARGET_BLOCKS;
#if TQ_TABLE_CODEC
    {
        using L = TkvDecodeLoader;
        constexpr bool kWide = tq_verify_mma_wide_on<L>();
        constexpr bool kVerify = tq_verify_mma_on<L>();
        constexpr int floats = L::codec_smem_floats<K_BIT_WIDTH, V_BIT_WIDTH>();
        m.cm_wide = kWide ? 1 : 0;
        m.cm_verify_mma = kVerify ? 1 : 0;
        m.c_streamk = tq_verify_streamk_gqa_on<L>() ? 1 : 0;
        m.cm_block_y = (kWide || kVerify) ? tq_mtp_block_size<L>() / BDX : BDY;
        m.cm_smem = kVerify ? tq_verify_mma_smem_bytes()
                            : (kWide ? tq_verify_mma_wide_kv_bytes<L>()
                                     : 2 * TILE_TOKENS * (TQ_HEAD_DIM + SMEM_PAD_FLOATS)
                                           * (int)sizeof(typename L::SmemDtype))
                                  + floats * (int)sizeof(float);
        if constexpr (tq_verify_packed_on<L>()) {
            m.cm_block_y = TqSkvShape::kThreads / BDX;
            m.cm_smem = TqSkvShape::kSmem;
        }
        m.cm_mma_warps = tq_decode_mma_warps();
        m.cm_k_row = L::row_bytes<K_BIT_WIDTH, VEC_SIZE>();
        m.cm_v_row = L::row_bytes<V_BIT_WIDTH, VEC_SIZE>();
        m.cm_chunk = L::async_chunk<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>();
    }
#endif
#if TQ_TABLE_BYPASS
    {
        using L = BypassDecodeLoader;
        constexpr bool kWide = tq_verify_mma_wide_on<L>();
        constexpr bool kVerify = tq_verify_mma_on<L>();
        constexpr int floats = L::codec_smem_floats<K_BIT_WIDTH, V_BIT_WIDTH>();
        m.bm_wide = kWide ? 1 : 0;
        m.bm_verify_mma = kVerify ? 1 : 0;
        m.bm_block_y = (kWide || kVerify) ? tq_mtp_block_size<L>() / BDX : BDY;
        m.bm_smem = kVerify ? tq_verify_mma_smem_bytes<L>()
                            : (kWide ? tq_verify_mma_wide_kv_bytes<L>()
                                     : 2 * TILE_TOKENS * (TQ_HEAD_DIM + SMEM_PAD_FLOATS)
                                           * (int)sizeof(typename L::SmemDtype))
                                  + floats * (int)sizeof(float);
    }
#endif
#endif
#if TQ_TABLE_MLA || TQ_TABLE_LATENT_MQA
#if TQ_TABLE_MLA
    using SL = MlaDecodeLoader;
    m.mla = 1;
    // One K(=V) tile plus the score tail, then the codec table. HEAD_DIM_V /
    // HEAD_DIM_R are multiples of 32, so the bf16 region ends fp32-aligned.
    static_assert(((HEAD_DIM_V + HEAD_DIM_R) * 2) % 4 == 0,
                  "codec table must land fp32-aligned after the bf16 tiles");
    constexpr int kSlSmem = tq_shared_latent_kv_bytes<SL>()
                          + SL::codec_smem_floats<K_BIT_WIDTH, V_BIT_WIDTH>() * (int)sizeof(float);
#else
    using SL = BypassLatentMqaDecodeLoader;
    m.latent_mqa = 1;
    // One K(=V) tile and no codec table.
    constexpr int kSlSmem =
        TILE_TOKENS * (TQ_HEAD_DIM + SMEM_PAD_FLOATS) * (int)sizeof(typename SL::SmemDtype);
#endif
    m.head_dim_v = HEAD_DIM_V;
    m.tail_dim = TAIL_DIM;
    m.bdz = BDZ;
    m.sl_block = tq_decode_block_size<SL>();
    m.sl_smem = kSlSmem;
    m.sl_mma = tq_decode_latent_mma_on<SL>() ? 1 : 0;
    if constexpr (tq_decode_streamk_on<SL>()) {
        m.sl_streamk = 1;
        m.sl_block = TqSkShape::kThreads;
        m.sl_smem = TqSkShape::kSmem;
    }
    if constexpr (tq_decode_latent_mma_on<SL>()) {
        using T = TqLatentMma<1>;
        static_assert(SL::codec_smem_floats<K_BIT_WIDTH, V_BIT_WIDTH>() * 4 <= T::kCodecBytes,
                      "the codec table must fit the latent body's table slot");
        m.sl1_codec = T::kCodecBytes;
        m.sl1_fixed = T::kTileBytes + T::kSPartBytes + 16 * ((T::kStages * T::kT + 15) / 16)
                    + T::kColBytes;
        m.sl1_ring_rows = T::kStages * T::kT;
        m.sl1_merge = T::kNG * 8 * T::kDv * 4;
    }
#if TQ_TABLE_MLA && TQ_BLOCK_M > 1
    {
        using Policy = OutputPolicy_MTP<TQ_BLOCK_M, MTP_ROW_TILE>;
        m.slm_block = tq_mtp_block_size<SL, Policy>();
        m.slm_smem = kSlSmem;
        if constexpr (tq_decode_latent_mma_on<SL>()) {
            // Outside a template a discarded `if constexpr` branch is still
            // instantiated, so a SIMT build names the tensor-core geometry at
            // one row only: its own (rows x heads) can exceed that body's
            // column cap.
            using T = TqLatentMma<tq_decode_latent_mma_on<SL>() ? Policy::M : 1>;
            m.slm_codec = T::kCodecBytes;
            m.slm_fixed = T::kTileBytes + T::kSPartBytes + 16 * ((T::kStages * T::kT + 15) / 16)
                        + T::kColBytes;
            m.slm_ring_rows = T::kStages * T::kT;
            m.slm_merge = T::kNG * 8 * T::kDv * 4;
        }
    }
#endif
#endif
    return m;
}

// ── the kernels, by role ────────────────────────────────────────────
// Taking each kernel's address instantiates it; in the in-process build the
// addresses are the host stubs the pipeline launches.
inline TqDecodeKernels tq_decode_kernel_table()
{
    TqDecodeKernels t;
#if TQ_BLOCK_M > 1
    using Policy = OutputPolicy_MTP<TQ_BLOCK_M, MTP_ROW_TILE>;
#if TQ_TABLE_CODEC
    if constexpr (tq_verify_streamk_gqa_on<TkvDecodeLoader>()) {
        t.k[kTqMtpAttendCodec] = (const void*)
            tq_verify_streamk_gqa_kernel<TkvDecodeLoader, ActiveRangePolicy, Policy>;
        t.k[kTqMtpAttendCodecSwa] = (const void*)
            tq_verify_streamk_gqa_kernel<TkvDecodeLoader, RangePolicy_SWA, Policy>;
    } else {
        t.k[kTqMtpAttendCodec] = (const void*)
            tq_decode_unified_splitk_mtp_kernel<TkvDecodeLoader, ActiveRangePolicy, Policy>;
        t.k[kTqMtpAttendCodecSwa] = (const void*)
            tq_decode_unified_splitk_mtp_kernel<TkvDecodeLoader, RangePolicy_SWA, Policy>;
    }
    if constexpr (tq_verify_mma_wide_on<TkvDecodeLoader>() && EMIT_AGING_SCORES) {
        t.k[kTqMtpAgingSum] = (const void*)tq_verify_wide_aging_sum<ActiveRangePolicy, TQ_BLOCK_M>;
        t.k[kTqMtpAgingSumSwa] = (const void*)tq_verify_wide_aging_sum<RangePolicy_SWA, TQ_BLOCK_M>;
    }
#endif
#if TQ_TABLE_BYPASS
    t.k[kTqMtpAttendBypass] = (const void*)
        tq_decode_unified_splitk_mtp_kernel<BypassDecodeLoader, ActiveRangePolicy, Policy>;
    t.k[kTqMtpAttendBypassSwa] = (const void*)
        tq_decode_unified_splitk_mtp_kernel<BypassDecodeLoader, RangePolicy_SWA, Policy>;
#endif
#if TQ_TABLE_MLA
    // Verify rows run through the stream-K body as packed (row, head) columns.
    if constexpr (tq_decode_streamk_on<MlaDecodeLoader>()) {
        t.k[kTqMtpAttendMla] =
            (const void*)tq_decode_streamk_kernel<MlaDecodeLoader, ActiveRangePolicy>;
        t.k[kTqMtpAttendMlaSwa] =
            (const void*)tq_decode_streamk_kernel<MlaDecodeLoader, RangePolicy_SWA>;
    } else {
        t.k[kTqMtpAttendMla] = (const void*)
            tq_decode_unified_splitk_mtp_kernel<MlaDecodeLoader, ActiveRangePolicy, Policy>;
        t.k[kTqMtpAttendMlaSwa] = (const void*)
            tq_decode_unified_splitk_mtp_kernel<MlaDecodeLoader, RangePolicy_SWA, Policy>;
    }
#endif
    t.k[kTqMtpReduce] =
        (const void*)tq_splitk_reduce_kernel_split_mtp<TQ_HEAD_DIM, 1, false>;
    t.k[kTqMtpReduceLse] =
        (const void*)tq_splitk_reduce_kernel_split_mtp<TQ_HEAD_DIM, 1, true>;
    t.k[kTqMtpReduce4] =
        (const void*)tq_splitk_reduce_kernel_split_mtp<TQ_HEAD_DIM, 4, false>;
    t.k[kTqMtpReduce4Lse] =
        (const void*)tq_splitk_reduce_kernel_split_mtp<TQ_HEAD_DIM, 4, true>;
    t.k[kTqMtpReduce8] =
        (const void*)tq_splitk_reduce_kernel_split_mtp<TQ_HEAD_DIM, 8, false>;
    t.k[kTqMtpReduce8Lse] =
        (const void*)tq_splitk_reduce_kernel_split_mtp<TQ_HEAD_DIM, 8, true>;
#if TQ_TABLE_CODEC
    t.k[kTqOscarRows] = (const void*)tq_oscar_rotate_rows_kernel<TQ_HEAD_DIM>;
    if constexpr (TQ_HEAD_DIM <= 256)
        t.k[kTqOscarWide] = (const void*)tq_oscar_rotate_rows_wide_kernel<TQ_HEAD_DIM>;
#endif
#endif
#if TQ_TABLE_SINGLE
#if TQ_TABLE_CODEC
    // The head-packed build checks its SMEM against the plain kernel too.
    t.k[kTqAttendCodec] =
        (const void*)tq_decode_unified_splitk_kernel<TkvDecodeLoader, ActiveRangePolicy>;
#if TQ_HEADPACK
    t.k[kTqAttendHeadpack] = (const void*)tq_decode_headpack_splitk_kernel<ActiveRangePolicy>;
#endif
    t.k[kTqOscarRows] = (const void*)tq_oscar_rotate_rows_kernel<TQ_HEAD_DIM>;
    if constexpr (TQ_HEAD_DIM <= 256)
        t.k[kTqOscarWide] = (const void*)tq_oscar_rotate_rows_wide_kernel<TQ_HEAD_DIM>;
#endif
#if TQ_TABLE_BYPASS
    t.k[kTqAttendBypass] =
        (const void*)tq_decode_unified_splitk_kernel<BypassDecodeLoader, ActiveRangePolicy>;
#endif
#if TQ_TABLE_MLA
    t.k[kTqReduceMlaRoundedFloat] = (const void*)tq_splitk_reduce_kernel_split<
        TQ_HEAD_DIM, false, TQ_REDUCE_NCHUNK, kTqRoundedFloatStore>;
    t.k[kTqReduceMlaRoundedFloatLse] = (const void*)tq_splitk_reduce_kernel_split<
        TQ_HEAD_DIM, true, TQ_REDUCE_NCHUNK, kTqRoundedFloatStore>;
    if constexpr (tq_decode_streamk_on<MlaDecodeLoader>())
        t.k[kTqAttendMla] =
            (const void*)tq_decode_streamk_kernel<MlaDecodeLoader, ActiveRangePolicy>;
    else
        t.k[kTqAttendMla] =
            (const void*)tq_decode_unified_splitk_kernel<MlaDecodeLoader, ActiveRangePolicy>;
#endif
#if TQ_TABLE_LATENT_MQA
    t.k[kTqAttendLatentMqa] = (const void*)
        tq_decode_unified_splitk_kernel<BypassLatentMqaDecodeLoader, ActiveRangePolicy>;
#endif
#if TQ_TABLE_CODEC || TQ_TABLE_BYPASS
    // The shared-latent entries reduce with the block kernels alone.
    t.k[kTqReduceWarp] = (const void*)tq_splitk_reduce_kernel_warp<
        TQ_HEAD_DIM, false, TQ_HEAD_DIM / 32, kTqWarpReduceMaxSplits>;
    t.k[kTqReduceWarpChunked] = (const void*)tq_splitk_reduce_kernel_warp<
        TQ_HEAD_DIM, false, TQ_HEAD_DIM / 32 / TQ_REDUCE_NCHUNK, kTqWarpReduceMaxSplits>;
    t.k[kTqReduceWarpLse] = (const void*)tq_splitk_reduce_kernel_warp<
        TQ_HEAD_DIM, true, TQ_HEAD_DIM / 32, kTqWarpReduceMaxSplits>;
    t.k[kTqReduceWarpChunkedLse] = (const void*)tq_splitk_reduce_kernel_warp<
        TQ_HEAD_DIM, true, TQ_HEAD_DIM / 32 / TQ_REDUCE_NCHUNK, kTqWarpReduceMaxSplits>;
#endif
    t.k[kTqReduceSplit] = (const void*)tq_splitk_reduce_kernel_split<TQ_HEAD_DIM, false, 1>;
    t.k[kTqReduceSplitChunked] = (const void*)tq_splitk_reduce_kernel_split<TQ_HEAD_DIM, false>;
    t.k[kTqReduceSplitLse] = (const void*)tq_splitk_reduce_kernel_split<TQ_HEAD_DIM, true, 1>;
    t.k[kTqReduceSplitChunkedLse] = (const void*)tq_splitk_reduce_kernel_split<TQ_HEAD_DIM, true>;
    t.k[kTqReduceGroup] = (const void*)tq_splitk_reduce_kernel_split<TQ_HEAD_DIM, false, 1, true>;
#if TQ_RELBIAS
    if constexpr (TQ_HEAD_DIM == 128 && LOGICAL_HEAD_DIM == 128)
        t.k[kTqReduceSplitRot] = (const void*)tq_splitk_reduce_rot_kernel<TQ_HEAD_DIM, EMIT_LSE>;
#endif
#endif  // TQ_TABLE_SINGLE
    return t;
}
#undef TQ_TABLE_SINGLE

#ifdef TQ_DEVICE_ONLY
// The constants ride in the fatbin as the template arguments of this empty
// kernel: the host reads them off its name (cudaFuncGetName), with no device
// memory access, so a module first used inside CUDA-graph capture loads like
// any other. It is never launched.
template <int... V>
__global__ void tq_decode_meta_kernel() {}

constexpr TqDecodeMeta kTqDecodeMeta = tq_decode_meta_value();
#define TQ_DECODE_META_ARG(name) kTqDecodeMeta.name,
template __global__ void
tq_decode_meta_kernel<TQ_DECODE_META_FIELDS(TQ_DECODE_META_ARG) TQ_DECODE_META_END>();
#undef TQ_DECODE_META_ARG

[[maybe_unused]] static const TqDecodeKernels tq_devmod_kernel_table = tq_decode_kernel_table();
#endif
