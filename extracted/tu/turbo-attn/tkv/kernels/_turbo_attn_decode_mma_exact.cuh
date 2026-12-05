// SPDX-License-Identifier: Apache-2.0
// Exact staging for the tensor-core decode body at head_dim <= 256
// (_turbo_attn_decode_mma.cuh): the arm of a build whose SIMT tile is fp32
// (TQ_SMEM_HALF=0, the sliding-window entry's build).
//
// Why a second arm. The SIMT build this replaces dequantises K and V in fp32:
// codebook entry x norm, which for a vq2 side (an fp16 entry times a bf16
// norm) is exact. A tile of fp16(entry x norm) would round every value the
// fp32 walk keeps, and lose to it on every score and every output. So, as the
// wide body does (_turbo_attn_decode_mma_wide.cuh), the tile holds the codebook
// entry WITHOUT the norm and the norm is applied where it costs one rounding:
//   * a vq2 side's entries are fp16 already, so its tile is exact. A scalar
//     Lloyd side's fp32 table is scaled by a power of two that lands its
//     largest entry in [2^14, 2^15) and split into fp16 hi + mid + lo
//     (33 bits), each term staged into the one tile in turn, so the arm
//     costs no SMEM (and so no residency) beyond the fp16 arm's.
//     A table whose scaled entries are all fp16 values (an fp16-exact
//     table, exact_table_one_term) has zero mid and lo terms: its hi term
//     alone is staged, as a vq2 side's is.
//   * a recent-ring row is s8 values, exact in fp16; its row scale is the
//     token's factor in place of the norm.
//   * K's factor (norm over the table scale, or the ring scale) multiplies
//     the finished dot once.
//   * V's factor weights P before P's three-term split, normalised per
//     sub-tile by a power of two so P x factor stays in fp16's range; the
//     P.V partial is scaled back exactly as it folds into O.
// The fp16 arm (TQ_SMEM_HALF=1) stages fp16(entry x norm), the tile the SIMT
// build of that flag reads too, and is untouched by this file.
#pragma once

// Whether the tensor-core body stages exactly for `Loader`: the SIMT tile of
// this build is fp32.
template <typename Loader>
__host__ __device__ constexpr bool tq_decode_mma_exact()
{
    return std::is_same_v<Loader, TkvDecodeLoader>
        && std::is_same_v<typename Loader::SmemDtype, float>;
}

namespace tq_mma {

// The factor that lands a scalar table's largest |entry| in [2^14, 2^15) (a
// power of two), so every entry's mid and lo terms stay normal fp16. Every
// lane of the calling warp gets it.
__device__ __forceinline__ float exact_table_scale(const float* tab, int n)
{
    const int lane = threadIdx.x & 31;
    float mx = 0.0f;
    for (int i = lane; i < n; i += 32) mx = fmaxf(mx, fabsf(tab[i]));
    #pragma unroll
    for (int o = 16; o > 0; o >>= 1) mx = fmaxf(mx, __shfl_xor_sync(kFull, mx, o));
    float up = 1.0f, down = 1.0f;
    if (mx > 0.0f) pow2_bracket(mx, up, down);
    return down * 32768.0f;
}

template <int VEC>
__device__ __forceinline__ void exact_store(__half* dst, const uint32_t (&w)[VEC / 2])
{
    if constexpr (VEC == 8)
        *reinterpret_cast<uint4*>(dst) = make_uint4(w[0], w[1], w[2], w[3]);
    else if constexpr (VEC == 4)
        *reinterpret_cast<uint2*>(dst) = make_uint2(w[0], w[1]);
    else
        *reinterpret_cast<uint32_t*>(dst) = w[0];
}

// One lane's VEC dims (from dim_start of the side's code row `packed`) into
// its slice of a tile row: term kTerm (0 hi, 1 mid, 2 lo) of each entry; a
// vq2 side has only its hi term. `packed == nullptr` stages zeros (a masked
// token then adds 0 * finite). `tsc` is the scalar table's scale
// (exact_table_scale).
template <int BW, bool VQ, int kTerm, int VEC>
__device__ __forceinline__ void exact_codec_row(__half* row, const uint8_t* packed, int dim_start,
                                                const float* cent, float tsc)
{
    static_assert(!VQ || kTerm == 0, "a vq2 entry is one exact fp16 term");
    uint32_t wd[VEC / 2];
    #pragma unroll
    for (int i = 0; i < VEC / 2; ++i) wd[i] = 0u;
    if (packed != nullptr) {
        float c[VEC];
        if constexpr (VQ) {
            tq_unpack_vec<BW, VEC, true>(c, packed, dim_start, cent, 1.0f);
            #pragma unroll
            for (int i = 0; i < VEC / 2; ++i) {
                float2 b;
                wd[i] = pack2<__half>(c[2 * i], c[2 * i + 1], b);
            }
        } else {
            tq_unpack_vec<BW, VEC, false>(c, packed, dim_start, cent, tsc);
            #pragma unroll
            for (int i = 0; i < VEC / 2; ++i) {
                uint32_t h, m, l;
                split3_h(c[2 * i], c[2 * i + 1], h, m, l);
                wd[i] = kTerm == 0 ? h : (kTerm == 1 ? m : l);
            }
        }
    }
    exact_store<VEC>(row, wd);
}

// A recent-ring row's s8 values into the same slots: exact in fp16, so its
// mid and lo terms are zero.
template <int kTerm, int VEC>
__device__ __forceinline__ void exact_ring_row(__half* row, const int8_t* v)
{
    uint32_t wd[VEC / 2];
    #pragma unroll
    for (int i = 0; i < VEC / 2; ++i) {
        float2 b;
        wd[i] = kTerm == 0 ? pack2<__half>((float)v[2 * i], (float)v[2 * i + 1], b) : 0u;
    }
    exact_store<VEC>(row, wd);
}

// O = O * rescale + up * V^T P^T with V^T's A fragments from `vf(mb, r)`
// (accumulate_pv_a's convention) and P in three terms, as accumulate_pv3's
// leading tile takes them.
template <int D, typename VF>
__device__ __forceinline__ void exact_accumulate_pv3_a(VF&& vf, const PFrag3& pf, float up,
                                                       float (&o)[D / 16][4])
{
    #pragma unroll
    for (int mb = 0; mb < D / 16; ++mb) {
        uint32_t r[4];
        vf(mb, r);
        float a[4] = {0.0f, 0.0f, 0.0f, 0.0f};
        float b[4] = {0.0f, 0.0f, 0.0f, 0.0f};
        mma_t<__half>(a, r[0], r[1], r[2], r[3], pf.h0, pf.h1);
        mma_t<__half>(b, r[0], r[1], r[2], r[3], pf.m0, pf.m1);
        mma_t<__half>(b, r[0], r[1], r[2], r[3], pf.l0, pf.l1);
        o[mb][0] = fmaf(o[mb][0], pf.sc_a, (a[0] + b[0]) * up);
        o[mb][1] = fmaf(o[mb][1], pf.sc_b, (a[1] + b[1]) * up);
        o[mb][2] = fmaf(o[mb][2], pf.sc_a, (a[2] + b[2]) * up);
        o[mb][3] = fmaf(o[mb][3], pf.sc_b, (a[3] + b[3]) * up);
    }
}

// O += up * V_mid^T P^T for a scalar side's mid term, against P's hi and
// mid terms (the products down to 2^-22 of the leading one, as
// accumulate_pv3 takes them for its mid tile); O is not rescaled again.
template <int D>
__device__ __forceinline__ void exact_accumulate_mid(const __half* v_mid, int stride,
                                                     const PFrag3& pf, float up,
                                                     float (&o)[D / 16][4])
{
    const int lane = threadIdx.x & 31;
    const int off = ((lane & 7) + (lane >> 4) * 8) * stride + ((lane >> 3) & 1) * 8;
    #pragma unroll
    for (int mb = 0; mb < D / 16; ++mb) {
        uint32_t r[4];
        ldsm_x4_trans(r, v_mid + off + mb * 16);
        float b[4] = {0.0f, 0.0f, 0.0f, 0.0f};
        mma_t<__half>(b, r[0], r[1], r[2], r[3], pf.h0, pf.h1);
        mma_t<__half>(b, r[0], r[1], r[2], r[3], pf.m0, pf.m1);
        #pragma unroll
        for (int i = 0; i < 4; ++i) o[mb][i] = fmaf(b[i], up, o[mb][i]);
    }
}

// (up, down) = (2^e, 2^-e) normalising V's factors of a sub-tile: this lane's
// four tokens' factors `f`, max over the quad (so over all 16 tokens), and
// each factor times `down` in (0, 1] so P x factor x kPScale stays in fp16.
__device__ __forceinline__ float exact_v_normalise(float (&f)[4])
{
    float mx = fmaxf(fmaxf(f[0], f[1]), fmaxf(f[2], f[3]));
    mx = fmaxf(mx, __shfl_xor_sync(kFull, mx, 1));
    mx = fmaxf(mx, __shfl_xor_sync(kFull, mx, 2));
    float up = 1.0f, down = 1.0f;
    if (mx > 0.0f) pow2_bracket(mx, up, down);
    #pragma unroll
    for (int i = 0; i < 4; ++i) f[i] *= down;
    return up;
}

}  // namespace tq_mma
