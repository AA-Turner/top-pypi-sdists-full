// Native grouped-weight encoder. All byte offsets and strides below are
// checked by the host against the architecture before any launch.
#include <cuda_bf16.h>
#include <cuda_fp16.h>
using U = unsigned;
using B = __nv_bfloat16;
using BP = __nv_bfloat162;
using Q = signed char;
using H = __half;
#define DEVICE __device__ __forceinline__
#define GLOBAL extern "C" __global__
constexpr int WIDTH = 1024;
constexpr U FULL = 0xffffffffU;

DEVICE U b2(float x, float y) {
    U v;
    asm("cvt.rn.bf16x2.f32 %0,%2,%1;" : "=r"(v) : "f"(x), "f"(y));
    return v;
}
DEVICE float as_float(unsigned short s) {
    return __uint_as_float(U(s) << 16);
}
DEVICE float lo(U pair) {
    return __uint_as_float(pair << 16);
}
DEVICE float hi(U pair) {
    return __uint_as_float(pair & 0xffff0000U);
}
DEVICE U add2(U left, U right) {
    return b2(lo(left) + lo(right), hi(left) + hi(right));
}
DEVICE U shared_address(const void *a) {
    return static_cast<U>(__cvta_generic_to_shared(a));
}
DEVICE void copy16(void *dst, const void *src, int valid = 16) {
    asm volatile("cp.async.cg.shared.global [%0], [%1], 16, %2;" ::"r"(shared_address(dst)), "l"(src),
                 "r"(valid)
                 : "memory");
}
DEVICE void commit_copy() {
    asm volatile("cp.async.commit_group;" ::: "memory");
}
template <int N> DEVICE void wait_copy() {
    asm volatile("cp.async.wait_group %0;" ::"n"(N) : "memory");
}
struct F4 {
    float a, b, c, d;
};
struct M4 {
    U a, b, c, d;
};
struct M2 {
    U a, b;
};
DEVICE M4 matrix4(const void *a) {
    M4 x;
    asm volatile("ldmatrix.sync.aligned.x4.m8n8.shared.b16 {%0,%1,%2,%3}, [%4];"
                 : "=r"(x.a), "=r"(x.b), "=r"(x.c), "=r"(x.d)
                 : "r"(shared_address(a))
                 : "memory");
    return x;
}
DEVICE M4 matrix4t(const void *a) {
    M4 x;
    asm volatile("ldmatrix.sync.aligned.x4.trans.m8n8.shared.b16 {%0,%1,%2,%3}, [%4];"
                 : "=r"(x.a), "=r"(x.b), "=r"(x.c), "=r"(x.d)
                 : "r"(shared_address(a))
                 : "memory");
    return x;
}
DEVICE void mma(F4 &c, M4 a, U b, U d) {
    asm("mma.sync.aligned.m16n8k16.row.col.f32.bf16.bf16.f32 {%0,%1,%2,%3}, "
        "{%4,%5,%6,%7}, {%8,%9}, {%0,%1,%2,%3};"
        : "+f"(c.a), "+f"(c.b), "+f"(c.c), "+f"(c.d)
        : "r"(a.a), "r"(a.b), "r"(a.c), "r"(a.d), "r"(b), "r"(d));
}

// Each byte in v is biased by 128. PRMT inserts it as the second
// mantissa byte of 32768, forming the exact real number 32896 + q.
// A finite half has <=11 significant bits. 32896=257*128, so the
// subtraction term itself is exactly representable in binary32.
// FMA produces q * scale exactly, then a single round to BF16, even
// for the most negative code or smallest positive half subnormal.
DEVICE M2 decode4(U v, float s, float minus) {
    float a = __fmaf_rn(__uint_as_float(__byte_perm(v, 0x47000000U, 0x7604)), s, minus);
    float b = __fmaf_rn(__uint_as_float(__byte_perm(v, 0x47000000U, 0x7614)), s, minus);
    float c = __fmaf_rn(__uint_as_float(__byte_perm(v, 0x47000000U, 0x7624)), s, minus);
    float d = __fmaf_rn(__uint_as_float(__byte_perm(v, 0x47000000U, 0x7634)), s, minus);
    return {b2(a, b), b2(c, d)};
}
DEVICE uint4 decode8(U x, U y, float s, float minus) {
    M2 a = decode4(x, s, minus), b = decode4(y, s, minus);
    return make_uint4(a.a, a.b, b.a, b.b);
}
GLOBAL void decode(const uint4 *code, const H *scale, uint4 *out, int count) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= count)
        return;
    uint4 x = code[i];
    float s = __half2float(scale[i / 2]);
    float minus = -32896.f * s;
    out[i * 2] = decode8(x.x, x.y, s, minus);
    out[i * 2 + 1] = decode8(x.z, x.w, s, minus);
}

GLOBAL void embed(const U *table, const unsigned char *ids, U *states, int n) {
    int row = blockIdx.x;
    if (row < n) {
        int col = threadIdx.x;
        reinterpret_cast<uint4 *>(states)[row * (WIDTH / 8) + col] =
            reinterpret_cast<const uint4 *>(table)[ids[row] * (WIDTH / 8) + col];
    }
}
// The fixed reduction is the packed v1.2.0 tree. The residual product
// has already been rounded to BF16; the residual sum is rounded again.
template <bool ADD>
DEVICE void rms_impl(U *x, const U *product, const U *weights, U *out, int n, float eps) {
    int lane = threadIdx.x % 32, row = blockIdx.x * (blockDim.x / 32) + threadIdx.x / 32;
    if (row >= n)
        return;
    int start = row * (WIDTH / 4) + lane;
    uint2 saved[8];
    float a = 0, b = 0, c = 0, d = 0;
#pragma unroll
    for (int k = 0; k < 8; ++k) {
        const int i = start + 32 * k;
        uint2 v = reinterpret_cast<const uint2 *>(x)[i];
        if (ADD) {
            uint2 p = reinterpret_cast<const uint2 *>(product)[i];
            v = make_uint2(add2(v.x, p.x), add2(v.y, p.y));
            reinterpret_cast<uint2 *>(x)[i] = v;
        }
        saved[k] = v;
        a = __fadd_rn(a, __fmul_rn(lo(v.x), lo(v.x)));
        b = __fadd_rn(b, __fmul_rn(hi(v.x), hi(v.x)));
        c = __fadd_rn(c, __fmul_rn(lo(v.y), lo(v.y)));
        d = __fadd_rn(d, __fmul_rn(hi(v.y), hi(v.y)));
    }
    float total = __fadd_rn(__fadd_rn(__fadd_rn(a, b), c), d);
#pragma unroll
    for (int delta = 16; delta; delta /= 2)
        total = __fadd_rn(total, __shfl_down_sync(FULL, total, delta));
    float scale = rsqrtf(__fadd_rn(__shfl_sync(FULL, total, 0) * (1.f / WIDTH), eps));
#pragma unroll
    for (int k = 0; k < 8; ++k) {
        uint2 w = reinterpret_cast<const uint2 *>(weights)[lane + 32 * k];
        uint2 v = saved[k];
        U u = b2(lo(v.x) * scale, hi(v.x) * scale), t = b2(lo(v.y) * scale, hi(v.y) * scale);
        reinterpret_cast<uint2 *>(out)[start + 32 * k] =
            make_uint2(b2(lo(u) * lo(w.x), hi(u) * hi(w.x)), b2(lo(t) * lo(w.y), hi(t) * hi(w.y)));
    }
}
GLOBAL void initial_norm(U *x, const U *weights, U *out, int n, float eps) {
    rms_impl<false>(x, nullptr, weights, out, n, eps);
}
GLOBAL void residual_norm(U *x, const U *product, const U *weights, U *out, int n, float eps) {
    rms_impl<true>(x, product, weights, out, n, eps);
}
