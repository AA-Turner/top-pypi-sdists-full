#pragma once
// All rows carry the half-open interval of their own residue window in
// the packed sequence, excluding the prefix and terminal token. The
// contributor, not just the output, must fall inside this interval.
// One warp owns 16 output rows and 32 output channels.
template <int NI, int NO, int K, int SPACE, bool RELU>
DEVICE void conv(const U *__restrict__ input, const U *__restrict__ weight, const B *__restrict__ bias,
                 const int2 *__restrict__ limits, U *__restrict__ out, int count) {
    int lane = threadIdx.x & 31;
    int i = (blockIdx.x * (blockDim.x / 32) + threadIdx.x / 32) * 16;
    if (i >= count)
        return;
    int col = blockIdx.y * 32;
    int m = i + lane / 4, s = (lane & 3);
    int2 a = m < count ? limits[m] : make_int2(0, 0);
    int2 b = m + 8 < count ? limits[m + 8] : make_int2(0, 0);
    F4 total[4] = {};
    // Taps run inside a fixed channel packet, never a batch-dependent
    // convolution plan. The 128-byte warp-group packet on SM90a spans
    // two 32-channel BF16 groups. Narrow heads have only one group.
#if defined(__CUDA_ARCH_FEAT_SM90_ALL)
    constexpr int stripe = NI < 64 ? NI : 64;
#else
    constexpr int stripe = 32;
#endif
    static_assert(NI % stripe == 0 && stripe % 16 == 0);
#pragma unroll 1
    for (int group = 0; group < NI / stripe; ++group) {
#pragma unroll
        for (int tap = 0; tap < K; ++tap) {
            int disp = (tap - K / 2) * SPACE;
            bool left = m + disp >= a.x && m + disp < a.y && m >= a.x && m < a.y;
            bool right = m + 8 + disp >= b.x && m + 8 + disp < b.y && m + 8 >= b.x && m + 8 < b.y;
#pragma unroll
            for (int p = (stripe / 16) * group; p < (stripe / 16) * (group + 1); ++p) {
                int word = p * 8 + s;
                int address = (m + disp) * (NI / 2) + word;
                M4 x = {left ? input[address] : 0, right ? input[address + 8 * (NI / 2)] : 0,
                        left ? input[address + 4] : 0, right ? input[address + 8 * (NI / 2) + 4] : 0};
#pragma unroll
                for (int j = 0; j < 4; ++j) {
                    int n = col + j * 8 + lane / 4;
                    int wi = (n * K + tap) * (NI / 2) + word;
                    // For 20-channel logits the weight and bias have 12 zero
                    // rows appended. No padded channel is stored or reduced.
                    mma(total[j], x, weight[wi], weight[wi + 4]);
                }
            }
        }
    }
#pragma unroll
    for (int j = 0; j < 4; ++j) {
        int c = col + j * 8 + s * 2;
        if (c < NO) {
            U bias_pair = reinterpret_cast<const U *>(bias)[c / 2];
            F4 t = total[j];
            U x = add2(b2(t.a, t.b), bias_pair), y = add2(b2(t.c, t.d), bias_pair);
            if (RELU) {
                x = b2(fmaxf(0.f, lo(x)), fmaxf(0.f, hi(x)));
                y = b2(fmaxf(0.f, lo(y)), fmaxf(0.f, hi(y)));
            }
            if (m < count)
                out[m * (NO / 2) + c / 2] = m >= a.x && m < a.y ? x : 0;
            if (m + 8 < count)
                out[(m + 8) * (NO / 2) + c / 2] = m + 8 >= b.x && m + 8 < b.y ? y : 0;
        }
    }
}
#define CONV(NAME, C, O, R, S, A)                                                                      \
    GLOBAL void NAME(const U *x, const U *w, const B *b, const int2 *p, U *y, int n) {                 \
        conv<C, O, R, S, A>(x, w, b, p, y, n);                                                         \
    }
CONV(structure_hidden, 1024, 32, 7, 1, true)
CONV(structure_out, 32, 20, 7, 1, false)
CONV(aa_hidden, 1024, 256, 1, 1, false)
CONV(aa_near, 256, 256, 7, 1, false)
CONV(aa_far, 256, 256, 7, 2, false)
CONV(aa_out, 256, 20, 1, 1, false)
#undef CONV
DEVICE float warp_sum(float x) {
#pragma unroll
    for (int u = 16; u; u >>= 1)
        x = __fadd_rn(x, __shfl_xor_sync(FULL, x, u));
    return x;
}
DEVICE float gelu(float z) {
    return (z * .5f) * (1.f + erff(z * 0.7071067811865475244f));
}
// The convolution returns BF16 but the normalization and residual
// path are FP32. For each row, 64 contiguous four-value tuples feed
// Welford partials, two warps, then one pairwise join.
GLOBAL void aa_residual(U *projected, const U *conv_out, const float *gain, const float *bias,
                        float *res, int pass, int n) {
    int row = blockIdx.x, tid = threadIdx.x;
    if (row >= n)
        return;
    int chan = 4 * tid;
    int pos = row * 256 + chan;
    uint2 pair = reinterpret_cast<const uint2 *>(conv_out)[row * 64 + tid];
    float v[4] = {lo(pair.x), hi(pair.x), lo(pair.y), hi(pair.y)};
    float mean = 0.f, var = 0.f;
#pragma unroll
    for (int j = 0; j < 4; ++j) {
        float d = v[j] - mean;
        mean = __fmaf_rn(d, 1.f / float(j + 1), mean);
        var = __fmaf_rn(d, __fsub_rn(v[j], mean), var);
    }
    __shared__ float2 tail[2];
#pragma unroll
    for (int i = 0; i < 5; ++i) {
        float b = __shfl_xor_sync(FULL, mean, 16 >> i);
        float q = __shfl_xor_sync(FULL, var, 16 >> i);
        float d = __fsub_rn(b, mean);
        mean = __fmul_rn(__fadd_rn(b, mean), .5f);
        var = __fadd_rn(__fadd_rn(var, q), __fmul_rn(float(2 << i), __fmul_rn(d, d)));
    }
    if (!(tid & 31))
        tail[tid / 32] = make_float2(mean, var);
    __syncthreads();
    float d = __fsub_rn(tail[1].x, tail[0].x);
    mean = __fmul_rn(__fadd_rn(tail[1].x, tail[0].x), .5f);
    var = __fadd_rn(__fadd_rn(tail[0].y, tail[1].y), __fmul_rn(64.f, __fmul_rn(d, d)));
    float r = rsqrtf(__fadd_rn(__fmul_rn(var, 1.f / 256.f), 1.e-5f));
    uint2 in = reinterpret_cast<const uint2 *>(projected)[row * 64 + tid];
    float h[4] = {lo(in.x), hi(in.x), lo(in.y), hi(in.y)};
#pragma unroll
    for (int j = 0; j < 4; ++j) {
        float a = __fmul_rn(__fsub_rn(v[j], mean), r);
        float z = __fmaf_rn(a, gain[chan + j], bias[chan + j]);
        h[j] = __fadd_rn((pass ? res[pos + j] : h[j]), gelu(z));
        if (!pass)
            res[pos + j] = h[j];
    }
    reinterpret_cast<uint2 *>(projected)[row * 64 + tid] = make_uint2(b2(h[0], h[1]), b2(h[2], h[3]));
}
// Match the padded [B,384,1024] FP32 reduction: four strided groups,
// four partials each. The first addition of each partial is the +0 of
// its own reduction, not a neighbouring window or a preceding token.
DEVICE float finish4(float (&a)[16]) {
#pragma unroll
    for (int g = 0; g < 4; ++g) {
#pragma unroll
        for (int j = 1; j < 4; ++j)
            a[g] = __fadd_rn(a[g], a[g + j * 4]);
    }
    return __fadd_rn(__fadd_rn(a[0], a[2]), __fadd_rn(a[1], a[3]));
}
GLOBAL void pool_vectors(const U *x, const unsigned char *keep, const int2 *spans, float2 *pooled) {
    int seg = blockIdx.y, col = blockIdx.x * blockDim.x + threadIdx.x;
    int2 span = spans[seg];
    float a[16] = {}, b[16] = {};
    for (int r = 0; r < span.y - 2; r += 16) {
#pragma unroll
        for (int j = 0; j < 16; ++j) {
            int k = span.x + 1 + r + j;
            if (r + j < span.y - 2 && keep[k]) {
                U t = x[k * 512 + col];
                a[j] += lo(t);
                b[j] += hi(t);
            }
        }
    }
    pooled[seg * 512 + col] = make_float2(finish4(a), finish4(b));
}
