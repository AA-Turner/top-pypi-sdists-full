#pragma once
// Each warp computes 16 consecutive queries against a 64-key block.
// Two lanes in a 4-thread group do not share examples or heads.
// With head dimension D each vector carries eight BF16 elements.
template <int D> DEVICE int stripe(int row, int col) {
    return row * (D / 8) + (col ^ (row & 7));
}
template <int D> DEVICE void vectors(uint4 *slot, const uint4 *data, int stride, int base, int count) {
#pragma unroll
    for (int j = 0; j < (64 * D / 8); j += 128) {
        int v = threadIdx.x + j, r = v / (D / 8), c = v % (D / 8);
        int pos = base + r;
        int offset = pos < count ? pos * stride + c : c;
        copy16(slot + stripe<D>(r, c), data + offset, pos < count ? 16 : 0);
    }
}
DEVICE float max4(float a) {
    a = fmaxf(a, __shfl_xor_sync(FULL, a, 2));
    return fmaxf(a, __shfl_xor_sync(FULL, a, 1));
}
DEVICE float sum4(float a) {
    a = __fadd_rn(a, __shfl_xor_sync(FULL, a, 2));
    return __fadd_rn(a, __shfl_xor_sync(FULL, a, 1));
}
DEVICE float exponent(float x) {
    float y = x * 1.4426950408889634f, out;
    asm("ex2.approx.f32 %0,%1;" : "=f"(out) : "f"(y));
    return out;
}
DEVICE float norm_64(float (&p)[8]) {
#pragma unroll
    for (int r = 0; r < 8; r += 2)
        p[r] = __fadd_rn(p[r], p[r + 1]);
    return sum4(__fadd_rn(__fadd_rn(p[0], p[2]), __fadd_rn(p[4], p[6])));
}
DEVICE float fast_div(float x, float y) {
    float z;
    asm("div.full.f32 %0,%1,%2;" : "=f"(z) : "f"(x), "f"(y));
    return z;
}
// Apply the same operation order as the packed release kernel.
// Accumulation is complete for a row before its only final BF16 cast.
template <int D, int HEADS>
DEVICE void relative(const uint4 *__restrict__ input, const float *__restrict__ bias,
                     const int2 *__restrict__ spans, uint4 *__restrict__ output, int max_length) {
    constexpr int Z = HEADS * D;
    int h = blockIdx.y % HEADS;
    int2 span = spans[blockIdx.y / HEADS];
    int left = blockIdx.x * 64;
    int length = span.y;
    if (left >= length)
        return;
    extern __shared__ uint4 tmp[];
    constexpr int PAGE = 64 * D / 8;
    int tid = threadIdx.x, warp = tid / 32, lane = tid % 32;
    const uint4 *q = input + span.x * (3 * Z / 8) + h * (D / 8);
    const uint4 *k = q + Z / 8, *v = k + Z / 8;
    // Stage Q in the alternate K page for the initial read.
    uint4 *q_page = tmp + 2 * PAGE;
    vectors<D>(q_page, q, 3 * Z / 8, left, length);
    vectors<D>(tmp, k, 3 * Z / 8, 0, length);
    vectors<D>(tmp + PAGE, v, 3 * Z / 8, 0, length);
    commit_copy();
    wait_copy<0>();
    __syncthreads();
    M4 qr[D / 16];
#pragma unroll
    for (int kk = 0; kk < D / 16; ++kk)
        qr[kk] = matrix4(&q_page[stripe<D>(16 * warp + (lane & 15), 2 * kk + (lane >> 4))]);
    __syncthreads();
    F4 acc[D / 8] = {};
    float m0 = -1.e30f, m1 = -1.e30f, l0 = 0.f, l1 = 0.f;
    const int row = left + 16 * warp + (lane >> 2), col = (lane & 3) * 2;
    // Host prepares enough symmetric padding to make the reads valid
    // even for lanes past the last query; no padded key contributes.
    const float *b = bias + h * (2 * max_length + 1) + max_length + col - row;
    uint4 *kp = tmp, *vp = tmp + PAGE, *free_page = tmp + 2 * PAGE;
    // Three live tiles suffice: stage K' in the spare slot, use the
    // current K until the last QK product, then replace that K with V'.
    // On SM89 this accommodates two resident blocks rather than one.
    for (int start = 0; start < length; start += 64) {
        if (start + 64 < length)
            vectors<D>(free_page, k, 3 * Z / 8, start + 64, length);
        commit_copy();
        // Triton folds Q*K + relative bias into the accumulator. A
        // separate rounded matrix result followed by addition differs.
        F4 score[8];
#pragma unroll
        for (int j = 0; j < 8; ++j) {
            const float *shift = b + start + 8 * j;
            score[j] = {shift[0], shift[1], shift[-8], shift[-7]};
        }
#pragma unroll
        for (int kk = 0; kk < D / 16; ++kk) {
#pragma unroll
            for (int j = 0; j < 4; ++j) {
                M4 key = matrix4(
                    &kp[stripe<D>(16 * j + (lane & 7) + (lane >> 4) * 8, kk * 2 + ((lane >> 3) & 1))]);
                mma(score[j * 2], qr[kk], key.a, key.b);
                mma(score[j * 2 + 1], qr[kk], key.c, key.d);
            }
        }
        __syncthreads();
        if (start + 64 < length)
            vectors<D>(kp, v, 3 * Z / 8, start + 64, length);
        commit_copy();
        float mx0 = m0, mx1 = m1;
#pragma unroll
        for (int j = 0; j < 8; ++j) {
            int pos = start + 8 * j + col;
            F4 &s = score[j];
            s.a = pos < length ? s.a : -1.e30f;
            s.b = pos + 1 < length ? s.b : -1.e30f;
            s.c = pos < length ? s.c : -1.e30f;
            s.d = pos + 1 < length ? s.d : -1.e30f;
            mx0 = fmaxf(mx0, fmaxf(s.a, s.b));
            mx1 = fmaxf(mx1, fmaxf(s.c, s.d));
        }
        mx0 = max4(mx0);
        mx1 = max4(mx1);
        float a0 = exponent(m0 - mx0), a1 = exponent(m1 - mx1);
        float pairs0[8], pairs1[8];
        M4 pv[4];
#pragma unroll
        for (int j = 0; j < 8; ++j) {
            F4 s = score[j];
            float aa = exponent(s.a - mx0), ab = exponent(s.b - mx0);
            float ac = exponent(s.c - mx1), ad = exponent(s.d - mx1);
            pairs0[j] = __fadd_rn(aa, ab);
            pairs1[j] = __fadd_rn(ac, ad);
            if (j % 2) {
                pv[j / 2].c = b2(aa, ab);
                pv[j / 2].d = b2(ac, ad);
            } else {
                pv[j / 2].a = b2(aa, ab);
                pv[j / 2].b = b2(ac, ad);
            }
        }
        l0 = __fmaf_rn(l0, a0, norm_64(pairs0));
        l1 = __fmaf_rn(l1, a1, norm_64(pairs1));
        m0 = mx0;
        m1 = mx1;
#pragma unroll
        for (int j = 0; j < D / 16; ++j) {
            F4 t0 = acc[j * 2], t1 = acc[j * 2 + 1];
            t0.a *= a0;
            t0.b *= a0;
            t0.c *= a1;
            t0.d *= a1;
            t1.a *= a0;
            t1.b *= a0;
            t1.c *= a1;
            t1.d *= a1;
#pragma unroll
            for (int kk = 0; kk < 4; ++kk) {
                M4 value = matrix4t(&vp[stripe<D>(kk * 16 + (lane & 15), j * 2 + (lane >> 4))]);
                mma(t0, pv[kk], value.a, value.b);
                mma(t1, pv[kk], value.c, value.d);
            }
            acc[j * 2] = t0;
            acc[j * 2 + 1] = t1;
        }
        wait_copy<0>();
        __syncthreads();
        uint4 *old = vp;
        vp = kp;
        kp = free_page;
        free_page = old;
    }
    l0 = fmaxf(l0, 1.e-20f);
    l1 = fmaxf(l1, 1.e-20f);
    U *dst = reinterpret_cast<U *>(output) + (span.x + row) * (Z / 2) + h * (D / 2) + col / 2;
#pragma unroll
    for (int j = 0; j < D / 8; ++j) {
        F4 a = acc[j];
        if (row < length)
            dst[j * 4] = b2(fast_div(a.a, l0), fast_div(a.b, l0));
        if (row + 8 < length)
            dst[j * 4 + 8 * (Z / 2)] = b2(fast_div(a.c, l1), fast_div(a.d, l1));
    }
}
GLOBAL void __launch_bounds__(128)
    attention(const uint4 *x, const float *bias, const int2 *spans, uint4 *out, int maximum) {
    relative<128, 32>(x, bias, spans, out, maximum);
}
