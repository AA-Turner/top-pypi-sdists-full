// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// An int8 prefill variant's kernels and constants, for the launch pipeline
// (_turbo_attn_int8_host.h). Included by _turbo_attn_int8.cu after its
// anonymous namespace, in both builds: the in-process extension, where the
// table holds the kernels' host stubs, and the device-only module
// (tkv/kernels/_devmod.py, -DTQ_DEVICE_ONLY), where the table instantiates
// the kernels the pipeline launches and the meta marker kernel carries the
// constants. The decode family's twin is _turbo_attn_decode_kernels.cuh.
#pragma once

#include <cstddef>

#include "_turbo_attn_int8_meta.h"

#define NI8_MIRROR(real, mirror, field)                                          \
    static_assert(offsetof(real, field) == offsetof(mirror, field)               \
                      && sizeof(((real*)0)->field) == sizeof(((mirror*)0)->field), \
                  #mirror "." #field " does not mirror " #real)
static_assert(sizeof(Ni8Params) == sizeof(Ni8HostParams)
                  && alignof(Ni8Params) == alignof(Ni8HostParams),
              "Ni8HostParams does not mirror Ni8Params");
NI8_MIRROR(Ni8Params, Ni8HostParams, q_bf16);
NI8_MIRROR(Ni8Params, Ni8HostParams, q_i8);
NI8_MIRROR(Ni8Params, Ni8HostParams, q_scale);
NI8_MIRROR(Ni8Params, Ni8HostParams, kv);
NI8_MIRROR(Ni8Params, Ni8HostParams, block_table);
NI8_MIRROR(Ni8Params, Ni8HostParams, cu_q);
NI8_MIRROR(Ni8Params, Ni8HostParams, cu_k);
NI8_MIRROR(Ni8Params, Ni8HostParams, k_tab);
NI8_MIRROR(Ni8Params, Ni8HostParams, v_tab);
NI8_MIRROR(Ni8Params, Ni8HostParams, k_lut);
NI8_MIRROR(Ni8Params, Ni8HostParams, v_lut);
NI8_MIRROR(Ni8Params, Ni8HostParams, vmax);
NI8_MIRROR(Ni8Params, Ni8HostParams, fresh_k);
NI8_MIRROR(Ni8Params, Ni8HostParams, fresh_v);
NI8_MIRROR(Ni8Params, Ni8HostParams, cached_len);
NI8_MIRROR(Ni8Params, Ni8HostParams, fresh_off);
NI8_MIRROR(Ni8Params, Ni8HostParams, total_fresh);
NI8_MIRROR(Ni8Params, Ni8HostParams, has_fresh);
NI8_MIRROR(Ni8Params, Ni8HostParams, out);
NI8_MIRROR(Ni8Params, Ni8HostParams, lse);
NI8_MIRROR(Ni8Params, Ni8HostParams, num_q_heads);
NI8_MIRROR(Ni8Params, Ni8HostParams, num_kv_heads);
NI8_MIRROR(Ni8Params, Ni8HostParams, gqa);
NI8_MIRROR(Ni8Params, Ni8HostParams, page_size);
NI8_MIRROR(Ni8Params, Ni8HostParams, bt_row_stride);
NI8_MIRROR(Ni8Params, Ni8HostParams, total_bytes);
NI8_MIRROR(Ni8Params, Ni8HostParams, page_stride);
NI8_MIRROR(Ni8Params, Ni8HostParams, k_packed_off);
NI8_MIRROR(Ni8Params, Ni8HostParams, v_packed_off);
NI8_MIRROR(Ni8Params, Ni8HostParams, k_norm_off);
NI8_MIRROR(Ni8Params, Ni8HostParams, v_norm_off);
NI8_MIRROR(Ni8Params, Ni8HostParams, code_stride);
NI8_MIRROR(Ni8Params, Ni8HostParams, norm_pull);
NI8_MIRROR(Ni8Params, Ni8HostParams, causal);
NI8_MIRROR(Ni8Params, Ni8HostParams, wsl);
NI8_MIRROR(Ni8Params, Ni8HostParams, wsr);
NI8_MIRROR(Ni8Params, Ni8HostParams, sink);
NI8_MIRROR(Ni8Params, Ni8HostParams, ancestor);
NI8_MIRROR(Ni8Params, Ni8HostParams, ancestor_m);
NI8_MIRROR(Ni8Params, Ni8HostParams, ancestor_seq_stride);
NI8_MIRROR(Ni8Params, Ni8HostParams, num_splits);
NI8_MIRROR(Ni8Params, Ni8HostParams, o_accum);
NI8_MIRROR(Ni8Params, Ni8HostParams, lse_accum);
NI8_MIRROR(Ni8Params, Ni8HostParams, k_unit);
NI8_MIRROR(Ni8Params, Ni8HostParams, v_unit);
NI8_MIRROR(Ni8Params, Ni8HostParams, scale_log2e);
NI8_MIRROR(Ni8Params, Ni8HostParams, num_m_blocks);
NI8_MIRROR(Ni8Params, Ni8HostParams, splits_launch);
NI8_MIRROR(Ni8Params, Ni8HostParams, n_items);
NI8_MIRROR(Ni8Params, Ni8HostParams, num_seqs);
NI8_MIRROR(Ni8Params, Ni8HostParams, tile_counter);
NI8_MIRROR(Ni8Params, Ni8HostParams, q_rows_total);
NI8_MIRROR(Ni8Params, Ni8HostParams, prof);
NI8_MIRROR(Ni8Params, Ni8HostParams, pd_k);
NI8_MIRROR(Ni8Params, Ni8HostParams, pd_v);
NI8_MIRROR(Ni8Params, Ni8HostParams, pd_kn);
NI8_MIRROR(Ni8Params, Ni8HostParams, pd_vn);
NI8_MIRROR(Ni8Params, Ni8HostParams, pd_keys);
NI8_MIRROR(Ni8Params, Ni8HostParams, pd_vpad);
NI8_MIRROR(Ni8Params, Ni8HostParams, pd_fresh);
NI8_MIRROR(Ni8Params, Ni8HostParams, kv_lo);
NI8_MIRROR(Ni8Params, Ni8HostParams, kv_hi);
NI8_MIRROR(Ni8Params, Ni8HostParams, carry);
NI8_MIRROR(Ni8Params, Ni8HostParams, ring_q);
NI8_MIRROR(Ni8Params, Ni8HostParams, ring_s);
NI8_MIRROR(Ni8Params, Ni8HostParams, ring_tag);
NI8_MIRROR(Ni8Params, Ni8HostParams, ring_w);
NI8_MIRROR(Ni8Params, Ni8HostParams, ring_entries);
NI8_MIRROR(Ni8Params, Ni8HostParams, ring_idx);
NI8_MIRROR(Ni8Params, Ni8HostParams, alibi_slopes);
NI8_MIRROR(Ni8Params, Ni8HostParams, softcap_l2);
NI8_MIRROR(Ni8Params, Ni8HostParams, inv_softcap_l2);
NI8_MIRROR(Ni8Params, Ni8HostParams, pd_iv);
NI8_MIRROR(Ni8Params, Ni8HostParams, pd_z);
NI8_MIRROR(Ni8Params, Ni8HostParams, pool);
NI8_MIRROR(Ni8Params, Ni8HostParams, pool_map);
NI8_MIRROR(Ni8Params, Ni8HostParams, rel_r);
NI8_MIRROR(Ni8Params, Ni8HostParams, rel_p);
NI8_MIRROR(Ni8Params, Ni8HostParams, rel_pt);
NI8_MIRROR(Ni8Params, Ni8HostParams, rel_e);
NI8_MIRROR(Ni8Params, Ni8HostParams, sink_tok);
NI8_MIRROR(Ni8Params, Ni8HostParams, sp_cnt);
NI8_MIRROR(Ni8Params, Ni8HostParams, sp_idx);
NI8_MIRROR(Ni8Params, Ni8HostParams, sp_kmask);
NI8_MIRROR(Ni8Params, Ni8HostParams, sp_tfull);
NI8_MIRROR(Ni8Params, Ni8HostParams, sp_tfw);
NI8_MIRROR(Ni8Params, Ni8HostParams, sp_cap);
NI8_MIRROR(Ni8Params, Ni8HostParams, sp_bs);
NI8_MIRROR(Ni8Params, Ni8HostParams, sp_mw);
NI8_MIRROR(Ni8Params, Ni8HostParams, sp_cidx);
NI8_MIRROR(Ni8Params, Ni8HostParams, sp_upage);
NI8_MIRROR(Ni8Params, Ni8HostParams, sp_ucnt);
NI8_MIRROR(Ni8Params, Ni8HostParams, sp_ucap);
static_assert(sizeof(Ni8Init) == sizeof(Ni8HostInit) && alignof(Ni8Init) == alignof(Ni8HostInit),
              "Ni8HostInit does not mirror Ni8Init");
NI8_MIRROR(Ni8Init, Ni8HostInit, vmax);
NI8_MIRROR(Ni8Init, Ni8HostInit, n_vmax);
NI8_MIRROR(Ni8Init, Ni8HostInit, lse);
NI8_MIRROR(Ni8Init, Ni8HostInit, n_lse);
NI8_MIRROR(Ni8Init, Ni8HostInit, pool_map);
NI8_MIRROR(Ni8Init, Ni8HostInit, pool_items);
NI8_MIRROR(Ni8Init, Ni8HostInit, pool);
NI8_MIRROR(Ni8Init, Ni8HostInit, pool_wave);
NI8_MIRROR(Ni8Init, Ni8HostInit, num_splits);
NI8_MIRROR(Ni8Init, Ni8HostInit, cu_q);
NI8_MIRROR(Ni8Init, Ni8HostInit, cu_k);
NI8_MIRROR(Ni8Init, Ni8HostInit, num_seqs);
NI8_MIRROR(Ni8Init, Ni8HostInit, gqa);
NI8_MIRROR(Ni8Init, Ni8HostInit, causal);
#undef NI8_MIRROR

constexpr Ni8Meta ni8_meta_value()
{
    Ni8Meta m{};
    m.abi = NI8_META_ABI;
    m.d = D;
    m.tm = TM;
    m.tn = TN;
    m.tnf = TNF;
    m.nthreads = NTHREADS;
    m.smem_bytes = SMEM_BYTES;
    m.bwk = BWK;
    m.bwv = BWV;
    m.prmt_k = PRMT_K ? 1 : 0;
    m.prmt_v = PRMT_V ? 1 : 0;
    m.ent_k = ENT_K;
    m.ent_v = ENT_V;
    m.lut_elem_k = LUT_ELEM_K;
    m.lut_elem_v = LUT_ELEM_V;
    m.need_qscratch = (NI8_PAIR || !NI8_QINK) ? 1 : 0;
    m.need_vmax = (NI8_PAIR || !NI8_VREF) ? 1 : 0;
    m.ring = NI8_RING ? 1 : 0;
    m.ring_idx = NI8_RING_IDX ? 1 : 0;
    m.vmax_ring_idx = NI8_VMAX_RING_IDX ? 1 : 0;
    m.ring_map = TQ_RING_MAP;
    m.predec = NI8_PREDEC ? 1 : 0;
    m.softcap = NI8_SOFTCAP ? 1 : 0;
    m.alibi = NI8_ALIBI ? 1 : 0;
    m.relbias = NI8_RELBIAS;  // 0 none, 1 factors, 2 per-distance logits
    m.persist = NI8_PERSIST ? 1 : 0;
    m.sched = NI8_SCHED;
    m.pair = NI8_PAIR ? 1 : 0;
    m.seqgrid = SEQGRID ? 1 : 0;
    m.fresh = NI8_FRESH ? 1 : 0;
    m.rq_k = RQ_K ? 1 : 0;
    m.rq_v = RQ_V ? 1 : 0;
    m.sparse = NI8_SPARSE ? 1 : 0;
    m.codec_only = NI8_CODEC_ONLY ? 1 : 0;
    m.vfold = NI8_VFOLD ? 1 : 0;
    return m;
}

// Taking each kernel's address instantiates it; in the in-process build the
// addresses are the host stubs the pipeline launches. Exactly the kernels
// ni8_prefill_forward launches, so both builds hold the same set.
inline Ni8Kernels ni8_kernel_table()
{
    Ni8Kernels t;
    t.k[kNi8QuantizeQ] = (const void*)ni8_quantize_q_kernel;
    t.k[kNi8Vmax] = (const void*)ni8_vmax_kernel;
#if NI8_PREDEC
    t.k[kNi8Predecode] = (const void*)ni8_predecode_kernel;
#endif
#if NI8_SPARSE
    t.k[kNi8SparseTiles] = (const void*)ni8_sparse_tiles_kernel;
    t.k[kNi8SparseMark] = (const void*)ni8_sparse_mark_kernel;
#if NI8_PREDEC
    t.k[kNi8SparseScan] = (const void*)ni8_sparse_scan_kernel;
#endif
#endif
#if NI8_PAIR
    t.k[kNi8PrefillPair] = (const void*)ni8_prefill_pair_kernel;
#else
    t.k[kNi8Prefill] = (const void*)ni8_prefill_kernel;
#endif
    return t;
}

#ifdef TQ_DEVICE_ONLY
// The constants ride in the fatbin as the template arguments of this empty,
// never-launched kernel; the host reads them off its name (no device access).
template <int... V>
__global__ void ni8_prefill_meta_kernel() {}

constexpr Ni8Meta kNi8Meta = ni8_meta_value();
#define NI8_META_ARG(name) kNi8Meta.name,
template __global__ void ni8_prefill_meta_kernel<NI8_META_FIELDS(NI8_META_ARG) NI8_META_END>();
#undef NI8_META_ARG

[[maybe_unused]] static const Ni8Kernels ni8_devmod_kernel_table = ni8_kernel_table();
#endif
