// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// A fused compress-store variant's kernels and constants, for the launch
// pipeline (_cuda_compress_store_host.h). Included by _cuda_compress_store.cu
// after its kernels, in both builds: the in-process extension, where the
// table holds the kernels' host stubs, and the device-only module
// (tkv/kernels/_devmod.py, -DTQ_DEVICE_ONLY), where the table instantiates
// the kernels the pipeline launches and the meta marker kernel carries the
// constants. The decode family's twin is _turbo_attn_decode_kernels.cuh.
#pragma once

#include <cstddef>

#include "_cuda_compress_store_meta.h"

#define CS_MIRROR(real, mirror, field)                                           \
    static_assert(offsetof(real, field) == offsetof(mirror, field)               \
                      && sizeof(((real*)0)->field) == sizeof(((mirror*)0)->field), \
                  #mirror "." #field " does not mirror " #real)
static_assert(sizeof(TkvPreArgs) == sizeof(CsHostPreArgs)
                  && alignof(TkvPreArgs) == alignof(CsHostPreArgs),
              "CsHostPreArgs does not mirror TkvPreArgs");
CS_MIRROR(TkvPreArgs, CsHostPreArgs, q_raw);
CS_MIRROR(TkvPreArgs, CsHostPreArgs, q_out);
CS_MIRROR(TkvPreArgs, CsHostPreArgs, k_raw);
CS_MIRROR(TkvPreArgs, CsHostPreArgs, v_raw);
CS_MIRROR(TkvPreArgs, CsHostPreArgs, k_out);
CS_MIRROR(TkvPreArgs, CsHostPreArgs, v_out);
CS_MIRROR(TkvPreArgs, CsHostPreArgs, q_tok_stride);
CS_MIRROR(TkvPreArgs, CsHostPreArgs, q_head_stride);
CS_MIRROR(TkvPreArgs, CsHostPreArgs, k_tok_stride);
CS_MIRROR(TkvPreArgs, CsHostPreArgs, v_tok_stride);
CS_MIRROR(TkvPreArgs, CsHostPreArgs, raw_f16);
CS_MIRROR(TkvPreArgs, CsHostPreArgs, rows);
CS_MIRROR(TkvPreArgs, CsHostPreArgs, num_q_heads);
CS_MIRROR(TkvPreArgs, CsHostPreArgs, q_norm_w);
CS_MIRROR(TkvPreArgs, CsHostPreArgs, k_norm_w);
CS_MIRROR(TkvPreArgs, CsHostPreArgs, norm_w_f32);
CS_MIRROR(TkvPreArgs, CsHostPreArgs, norm_mode);
CS_MIRROR(TkvPreArgs, CsHostPreArgs, eps);
CS_MIRROR(TkvPreArgs, CsHostPreArgs, positions);
CS_MIRROR(TkvPreArgs, CsHostPreArgs, pos_i32);
CS_MIRROR(TkvPreArgs, CsHostPreArgs, cos_t);
CS_MIRROR(TkvPreArgs, CsHostPreArgs, sin_t);
CS_MIRROR(TkvPreArgs, CsHostPreArgs, q_rot_scale);
CS_MIRROR(TkvPreArgs, CsHostPreArgs, cs_f32);
CS_MIRROR(TkvPreArgs, CsHostPreArgs, cs_stride);
CS_MIRROR(TkvPreArgs, CsHostPreArgs, rot_dim);
static_assert(sizeof(TkvRcArgs) == sizeof(CsHostRcArgs)
                  && alignof(TkvRcArgs) == alignof(CsHostRcArgs),
              "CsHostRcArgs does not mirror TkvRcArgs");
CS_MIRROR(TkvRcArgs, CsHostRcArgs, kv_cache);
CS_MIRROR(TkvRcArgs, CsHostRcArgs, slot_mapping);
CS_MIRROR(TkvRcArgs, CsHostRcArgs, k_bounds);
CS_MIRROR(TkvRcArgs, CsHostRcArgs, v_bounds);
CS_MIRROR(TkvRcArgs, CsHostRcArgs, k_cents);
CS_MIRROR(TkvRcArgs, CsHostRcArgs, v_cents);
CS_MIRROR(TkvRcArgs, CsHostRcArgs, k_scale_inv);
CS_MIRROR(TkvRcArgs, CsHostRcArgs, v_scale_inv);
CS_MIRROR(TkvRcArgs, CsHostRcArgs, vq_k);
CS_MIRROR(TkvRcArgs, CsHostRcArgs, vq_v);
CS_MIRROR(TkvRcArgs, CsHostRcArgs, ring_q);
CS_MIRROR(TkvRcArgs, CsHostRcArgs, ring_s);
CS_MIRROR(TkvRcArgs, CsHostRcArgs, ring_dst);
CS_MIRROR(TkvRcArgs, CsHostRcArgs, ring_rows);
CS_MIRROR(TkvRcArgs, CsHostRcArgs, slot_stride);
CS_MIRROR(TkvRcArgs, CsHostRcArgs, page_size);
CS_MIRROR(TkvRcArgs, CsHostRcArgs, page_stride);
CS_MIRROR(TkvRcArgs, CsHostRcArgs, n_rows);
CS_MIRROR(TkvRcArgs, CsHostRcArgs, counters);
CS_MIRROR(TkvRcArgs, CsHostRcArgs, pre);
static_assert(sizeof(TkvPrcArgs) == sizeof(CsHostPrcArgs)
                  && alignof(TkvPrcArgs) == alignof(CsHostPrcArgs),
              "CsHostPrcArgs does not mirror TkvPrcArgs");
CS_MIRROR(TkvPrcArgs, CsHostPrcArgs, rc);
CS_MIRROR(TkvPrcArgs, CsHostPrcArgs, mats_k);
CS_MIRROR(TkvPrcArgs, CsHostPrcArgs, mats_v);
CS_MIRROR(TkvPrcArgs, CsHostPrcArgs, key);
CS_MIRROR(TkvPrcArgs, CsHostPrcArgs, value);
CS_MIRROR(TkvPrcArgs, CsHostPrcArgs, key_tok_stride);
CS_MIRROR(TkvPrcArgs, CsHostPrcArgs, value_tok_stride);
CS_MIRROR(TkvPrcArgs, CsHostPrcArgs, k_rot_out);
CS_MIRROR(TkvPrcArgs, CsHostPrcArgs, v_rot_out);
CS_MIRROR(TkvPrcArgs, CsHostPrcArgs, rows);
CS_MIRROR(TkvPrcArgs, CsHostPrcArgs, kv_ctas);
static_assert(sizeof(TqOscarRowAddr) == sizeof(CsHostOscarRowAddr),
              "CsHostOscarRowAddr does not mirror TqOscarRowAddr");
CS_MIRROR(TqOscarRowAddr, CsHostOscarRowAddr, inner);
CS_MIRROR(TqOscarRowAddr, CsHostOscarRowAddr, stride_o0);
CS_MIRROR(TqOscarRowAddr, CsHostOscarRowAddr, stride_o1);
CS_MIRROR(TqOscarRowAddr, CsHostOscarRowAddr, stride_h);
static_assert(sizeof(TqOscarProblem) == sizeof(CsHostOscarProblem)
                  && alignof(TqOscarProblem) == alignof(CsHostOscarProblem),
              "CsHostOscarProblem does not mirror TqOscarProblem");
CS_MIRROR(TqOscarProblem, CsHostOscarProblem, x);
CS_MIRROR(TqOscarProblem, CsHostOscarProblem, x_addr);
CS_MIRROR(TqOscarProblem, CsHostOscarProblem, mats);
CS_MIRROR(TqOscarProblem, CsHostOscarProblem, y);
CS_MIRROR(TqOscarProblem, CsHostOscarProblem, y_addr);
CS_MIRROR(TqOscarProblem, CsHostOscarProblem, num_heads);
CS_MIRROR(TqOscarProblem, CsHostOscarProblem, x_logical);
CS_MIRROR(TqOscarProblem, CsHostOscarProblem, y_logical);
CS_MIRROR(TqOscarProblem, CsHostOscarProblem, mat_group);
CS_MIRROR(TqOscarProblem, CsHostOscarProblem, row_mult);
static_assert(sizeof(TqOscarProblems) == sizeof(CsHostOscarProblems)
                  && alignof(TqOscarProblems) == alignof(CsHostOscarProblems),
              "CsHostOscarProblems does not mirror TqOscarProblems");
CS_MIRROR(TqOscarProblems, CsHostOscarProblems, p);
CS_MIRROR(TqOscarProblems, CsHostOscarProblems, count);
#undef CS_MIRROR

// The OSCAR entries serve a power-of-two head dim only: their kernels tile the
// head dim by a power-of-two column tile, so a padded build instantiates none
// of them and its entries refuse (cuda_compress_store.py, _OSCAR_PAD_REFUSAL).
#define CS_OSCAR (HEAD_DIM == D_PAD)

constexpr CsMeta cs_meta_value()
{
    CsMeta m{};
    m.abi = CS_META_ABI;
    m.head_dim = HEAD_DIM;
    m.d_pad = D_PAD;
    m.ept = EPT;
    m.num_kv_heads = NUM_KV_HEADS;
    m.total_bytes = TOTAL_BYTES;
    m.page_tail = PAGE_TAIL ? 1 : 0;
    m.warps_per_block = WARPS_PER_BLOCK;
    m.vq_mode_k = VQ_MODE_K ? 1 : 0;
    m.vq_mode_v = VQ_MODE_V ? 1 : 0;
    m.rc_vq = TKV_RC_VQ;
    m.oscar_tile_c = TQ_OSCAR_TILE_C;
    m.oscar_rows = TQ_OSCAR_ROWS;
    if constexpr (HEAD_DIM <= 256) {
        m.oscar_wide_tile_c = TqOscarWideTile<HEAD_DIM>::TILE_C;
        m.oscar_wide_tile_r = TqOscarWideTile<HEAD_DIM>::TILE_R;
        m.oscar_wide_threads = TqOscarWideTile<HEAD_DIM>::THREADS;
    }
    return m;
}

// Taking each kernel's address instantiates it; in the in-process build the
// addresses are the host stubs the pipeline launches. Exactly the kernels the
// entries launch, so both builds hold the same set.
inline CsKernels cs_kernel_table()
{
    CsKernels t;
    t.k[kCsStore] = (const void*)fused_compress_store_kernel<0>;
#if PAGE_TAIL
    t.k[kCsStore16] = (const void*)fused_compress_store_kernel<16>;
    t.k[kCsStore256] = (const void*)fused_compress_store_kernel<256>;
#endif
#if CS_OSCAR
    t.k[kCsOscarRows] = (const void*)tq_oscar_rotate_rows_kernel<HEAD_DIM>;
#if HEAD_DIM <= 256
    t.k[kCsOscarWide] = (const void*)tq_oscar_rotate_rows_wide_kernel<HEAD_DIM>;
    t.k[kCsRcRows] = (const void*)tkv_rotate_compress_kernel<HEAD_DIM, false>;
    t.k[kCsRcWide] = (const void*)tkv_rotate_compress_kernel<HEAD_DIM, true>;
#if HEAD_DIM >= 64
    t.k[kCsPrc] = (const void*)tkv_prefill_rotate_compress_kernel<HEAD_DIM>;
#endif
#endif
#endif
    return t;
}

#ifdef TQ_DEVICE_ONLY
// The constants ride in the fatbin as the template arguments of this empty,
// never-launched kernel; the host reads them off its name (no device access).
template <int... V>
__global__ void cs_meta_kernel() {}

constexpr CsMeta kCsMeta = cs_meta_value();
#define CS_META_ARG(name) kCsMeta.name,
template __global__ void cs_meta_kernel<CS_META_FIELDS(CS_META_ARG) CS_META_END>();
#undef CS_META_ARG

[[maybe_unused]] static const CsKernels cs_devmod_kernel_table = cs_kernel_table();
#endif
