// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// The decode Loader contract, checked at compile time for EVERY shipped
// Loader in EVERY translation unit.
//
// The kernel template instantiates only the Loader its bake point
// launches, so a member surface is otherwise proved correct only in the
// builds that use it: a Loader compiled out of this TU by TQ_COMPILE_*
// is parsed and never checked. `TQ_ASSERT_DECODE_LOADER` closes that
// gap by resting on the host-visible surface alone — the typedefs, the
// four policy constants, and the two `__device__ __host__` constexpr
// queries — so it costs no kernel, no register, and no JIT time, and it
// holds for a Loader this TU never launches.
//
// The fill bodies are deliberately absent from this contract. They are
// `__device__`-only, so a host-side probe cannot name them, and they
// need no probe: the kernel body calls them, so the bake point that
// launches a Loader already fails to compile when its fill form is
// missing. What that leaves unproved is exactly what this header
// proves.
//
// Which fill form a Loader owes follows the bake point, not the
// geometry axis: `TQ_VEC_SIZE_R > 0` calls `fill_k_smem` (the
// score-only tail is a separate SMEM region), `TQ_VEC_SIZE_R == 0`
// calls `fill_kv_smem_pair`.

#pragma once

#include <cuda_bf16.h>
#include <cuda_fp16.h>
#include <type_traits>


// `LoaderTensors` crosses the host/device boundary as a by-value kernel
// parameter, so it must be trivially copyable — the launch memcpys it
// into the parameter buffer.
template <typename L, typename = void>
struct tq_loader_has_q_scale : std::false_type {};

template <typename L>
struct tq_loader_has_q_scale<
    L, std::void_t<decltype(std::declval<typename L::LoaderTensors>().q_scale)>>
    : std::true_type {};


// Present only on a Loader that splits its fill into a register FETCH
// and a STORE; `has_raw_prefetch` is what the kernel branches on, so the
// two must agree or the branch names a type that does not exist.
template <typename L, typename = void>
struct tq_loader_has_raw_kv : std::false_type {};

template <typename L>
struct tq_loader_has_raw_kv<L, std::void_t<typename L::template RawKV<4, 4, 4>>>
    : std::true_type {};


// The full host-visible contract for one Loader. Instantiated per
// Loader; every member below is required of all of them.
template <typename L>
struct TqDecodeLoaderContract {
    using SmemDtype = typename L::SmemDtype;
    using LoaderTensors = typename L::LoaderTensors;

    // The SMEM tile element type the kernel reinterprets its dynamic
    // SMEM as, and sizes its stride padding against.
    static_assert(std::is_same<SmemDtype, float>::value
                      || std::is_same<SmemDtype, __half>::value
                      || std::is_same<SmemDtype, __nv_bfloat16>::value,
                  "Loader::SmemDtype must be one of float / __half / __nv_bfloat16 "
                  "— the kernel sizes its SMEM tile and stride padding off it.");

    static_assert(std::is_trivially_copyable<LoaderTensors>::value,
                  "Loader::LoaderTensors is passed to the kernel BY VALUE, so it "
                  "must be trivially copyable.");

    // The four policy constants. Each is read by the kernel through
    // `if constexpr`, so a wrong value is silent rather than loud —
    // their presence and type is what this can prove.
    static_assert(std::is_same<decltype(L::v_aliases_k), const bool>::value,
                  "Loader::v_aliases_k must be a `static constexpr bool` — the "
                  "kernel allocates one SMEM tile instead of two when it is set.");
    static_assert(std::is_same<decltype(L::tile_softmax), const bool>::value,
                  "Loader::tile_softmax must be a `static constexpr bool`.");
    static_assert(std::is_same<decltype(L::has_raw_prefetch), const bool>::value,
                  "Loader::has_raw_prefetch must be a `static constexpr bool`.");
    static_assert(std::is_same<decltype(L::folds_q_scale), const bool>::value,
                  "Loader::folds_q_scale must be a `static constexpr bool` — it "
                  "names which side of the host/device seam applies the softmax "
                  "scale.");

    // Both are `__device__ __host__ constexpr`, so the host can ask.
    static_assert(std::is_same<decltype(L::template codec_smem_floats<4, 4>()), int>::value,
                  "Loader::codec_smem_floats<K_BW, V_BW>() must be a "
                  "`__device__ __host__ static constexpr int`.");
    static_assert(L::template codec_smem_floats<4, 4>() >= 0,
                  "Loader::codec_smem_floats() sizes the per-CTA codec staging "
                  "area and cannot be negative.");
    static_assert(
        std::is_same<decltype(L::template raw_prefetch_ok<4, 4, 4>()), bool>::value,
        "Loader::raw_prefetch_ok<K_BW, V_BW, VEC>() must be a "
        "`__device__ __host__ static constexpr bool`.");

    // The softmax scale is applied EXACTLY once. A Loader that folds it
    // in `apply_q_scale` carries it in `LoaderTensors::q_scale` and its
    // host wrapper hands Q over raw; a Loader that does not fold it has
    // no such field and its host wrapper pre-scales Q. Tying the
    // constant to the field makes the pairing a compile error instead of
    // a scale applied twice or not at all, which is silent in both
    // directions.
    static_assert(L::folds_q_scale == tq_loader_has_q_scale<L>::value,
                  "Loader::folds_q_scale disagrees with LoaderTensors::q_scale. "
                  "Fold the scale in apply_q_scale AND carry q_scale, or do "
                  "neither and pre-scale Q on the host.");

    // The prefetch branch names `RawKV` under `has_raw_prefetch`.
    static_assert(!L::has_raw_prefetch || tq_loader_has_raw_kv<L>::value,
                  "Loader::has_raw_prefetch is set but the Loader declares no "
                  "RawKV<K_BW, V_BW, VEC> container for the register FETCH.");
};


// Force the contract for one Loader in this translation unit, whether or
// not the bake point launches it.
#define TQ_ASSERT_DECODE_LOADER(loader) \
    template struct TqDecodeLoaderContract<loader>
