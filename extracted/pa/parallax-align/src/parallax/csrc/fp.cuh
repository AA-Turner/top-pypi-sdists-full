#pragma once
// The learned whiteners have the form c I + U diag(d) U^T.  All
// matrices here use binary32 inputs and accumulators.  One thread owns
// a given output and visits the channels in increasing order, even in
// the partial tiles. No split-K or shape-dependent arithmetic.
namespace fold {
using Ix = unsigned long long;
using Byte = unsigned char;
constexpr U SIDE = 128, STEP = 8;

struct Tile {
    float x[STEP][SIDE];
    DEVICE void write(U row, U k, const float4 &v) {
        x[k][row] = v.x;
        x[k + 1][row] = v.y;
        x[k + 2][row] = v.z;
        x[k + 3][row] = v.w;
    }
    DEVICE float4 get(U k, U packet) const { return reinterpret_cast<const float4 *>(x[k])[packet]; }
};
DEVICE float4 load(const float *X, U row, U rows, U k, U cols) {
    if (row >= rows)
        return make_float4(0.f, 0.f, 0.f, 0.f);
    return *reinterpret_cast<const float4 *>(X + Ix(row) * cols + k);
}
DEVICE void unpack(float v[8], float4 a, float4 b) {
    v[0] = a.x;
    v[1] = a.y;
    v[2] = a.z;
    v[3] = a.w;
    v[4] = b.x;
    v[5] = b.y;
    v[6] = b.z;
    v[7] = b.w;
}
GLOBAL void fp_product(const float *__restrict__ A, const float *__restrict__ B, float *__restrict__ D,
                       U m, U n, U k) {
    // A[m,k] @ B[n,k].T, k is padded with zeros to a multiple of 8.
    __shared__ __align__(16) Tile a, b;
    U lane = threadIdx.x % 32, warp = threadIdx.x / 32;
    U i = (warp / 2) * 4 + lane / 8, j = (warp % 2) * 8 + lane % 8;
    U start_i = SIDE * blockIdx.y, start_j = SIDE * blockIdx.x;
    U row = threadIdx.x / 2, col = (threadIdx.x % 2) * 4;
    float4 x = load(A, start_i + row, m, col, k), y = load(B, start_j + row, n, col, k);
    float sum[8][8] = {};
    for (U c = 0; c < k; c += STEP) {
        __syncthreads();
        a.write(row, col, x);
        b.write(row, col, y);
        __syncthreads();
        if (c + STEP < k) {
            x = load(A, start_i + row, m, c + STEP + col, k);
            y = load(B, start_j + row, n, c + STEP + col, k);
        }
#pragma unroll
        for (U t = 0; t < STEP; t++) {
            float l[8], r[8];
            unpack(l, a.get(t, i), a.get(t, i + 16));
            unpack(r, b.get(t, j), b.get(t, j + 16));
#pragma unroll
            for (U f = 0; f < 8; f++) {
#pragma unroll
                for (U g = 0; g < 8; g++)
                    sum[f][g] = __fmaf_rn(l[f], r[g], sum[f][g]);
            }
        }
    }
#pragma unroll
    for (U f = 0; f < 8; f++) {
        U r = start_i + 4 * i + 64 * (f / 4) + f % 4;
        if (r >= m)
            continue;
#pragma unroll
        for (U g = 0; g < 2; g++) {
            U c = start_j + 4 * j + 64 * g;
            float *dest = D + Ix(r) * n + c;
            if (n % 4 == 0 && c < n) {
                *reinterpret_cast<float4 *>(dest) =
                    make_float4(sum[f][4 * g], sum[f][4 * g + 1], sum[f][4 * g + 2], sum[f][4 * g + 3]);
            } else {
#pragma unroll
                for (U s = 0; s < 4; s++)
                    if (c + s < n)
                        dest[s] = sum[f][4 * g + s];
            }
        }
    }
}

DEVICE float row_sum(float x) {
    __shared__ float parts[8];
    U t = threadIdx.x, l = t % 32;
#pragma unroll
    for (int step = 16; step; step /= 2)
        x = __fadd_rn(x, __shfl_down_sync(FULL, x, step));
    if (!l)
        parts[t / 32] = x;
    __syncthreads();
    float z = parts[l % 8];
    __syncthreads();
#pragma unroll
    for (int step = 4; step; step /= 2)
        z = __fadd_rn(z, __shfl_down_sync(FULL, z, step));
    return __shfl_sync(FULL, z, 0);
}
DEVICE float squared(const float v[4]) {
    float s = 0.f;
#pragma unroll
    for (int j = 0; j < 4; j++)
        s = __fmaf_rn(v[j], v[j], s);
    return row_sum(s);
}
GLOBAL void prepare_queries(float *x, const float *raw, const float *center, Byte *valid, U n) {
    U row = blockIdx.x;
    if (row >= n)
        return;
    U t = threadIdx.x;
    float vec[4];
#pragma unroll
    for (U j = 0; j < 4; j++)
        vec[j] = x[Ix(row) * WIDTH + t + 256 * j];
    float r = sqrtf(squared(vec));
    if (!t)
        valid[row] = (r > 1.e-6f);
    if (raw) {
#pragma unroll
        for (U j = 0; j < 4; j++)
            vec[j] = __fsub_rn(vec[j], raw[t + 256 * j]);
        r = sqrtf(squared(vec));
    }
    // Denominators and the invalid-row convention are those of the
    // public whitening model, not thresholds on the observed ranks.
    r = fmaxf(r, 1.e-8f);
#pragma unroll
    for (U j = 0; j < 4; j++) {
        U pos = t + 256 * j;
        float y = __fdiv_rn(vec[j], r);
        x[Ix(row) * WIDTH + pos] = center ? __fsub_rn(y, center[pos]) : y;
    }
}
GLOBAL void decode_fold(const Byte *codes, const float *centers, const float *mu, float *x,
                        const int *rows, U groups, U n) {
    // The codes are byte indices; the table has 256 entries per group.
    U row = blockIdx.x;
    if (row >= n)
        return;
    U id = rows ? U(rows[row]) : row;
    U d = WIDTH / groups;
#pragma unroll
    for (U j = 0; j < 4; j++) {
        U c = threadIdx.x + j * 256, group = c / d;
        U code = codes[Ix(id) * groups + group];
        float v = centers[(group * 256 + code) * d + c % d];
        x[Ix(row) * WIDTH + c] = mu ? __fsub_rn(v, mu[c]) : v;
    }
}
GLOBAL void scale_columns(float *x, const float *d, U rank, Ix n) {
    Ix i = Ix(blockDim.x) * blockIdx.x + threadIdx.x;
    if (i < n)
        x[i] = __fmul_rn(x[i], d[i % rank]);
}
// Multiply by c and add the low-rank component with two separate
// roundings.  Output the target inverse norm when building PQ tables.
GLOBAL void combine(const float *x, float *y, float c, float eps, const float *mult, float *inverse,
                    U n) {
    U row = blockIdx.x;
    if (row >= n)
        return;
    float vec[4];
#pragma unroll
    for (U j = 0; j < 4; j++) {
        Ix i = Ix(row) * WIDTH + threadIdx.x + j * 256;
        vec[j] = __fadd_rn(__fmul_rn(c, x[i]), y[i]);
    }
    float r = eps > 0.f ? fmaxf(sqrtf(squared(vec)), eps) : 1.f;
    if (inverse && !threadIdx.x)
        inverse[row] = __fdiv_rn(1.f, r);
#pragma unroll
    for (U j = 0; j < 4; j++) {
        float z = __fdiv_rn(vec[j], r);
        y[Ix(row) * WIDTH + threadIdx.x + j * 256] = mult ? __fmul_rn(z, mult[row]) : z;
    }
}
GLOBAL void make_lookup(const float *x, const float *centers, float *out, U groups) {
    U row = blockIdx.y, g = blockIdx.x, t = threadIdx.x, dim = WIDTH / groups;
    float s = 0.f;
    for (U d = 0; d < dim; d++)
        s = __fmaf_rn(x[Ix(row) * WIDTH + g * dim + d], centers[(g * dim + d) * 256 + t], s);
    out[(Ix(row) * groups + g) * 256 + t] = s;
}
GLOBAL void adjust_cosine(const float *bias, const float *inv, float *scores, U n) {
    U i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) {
        Ix j = Ix(blockIdx.y) * n + i;
        scores[j] = __fmul_rn(__fsub_rn(scores[j], bias[blockIdx.y]), inv[i]);
    }
}
} // namespace fold
