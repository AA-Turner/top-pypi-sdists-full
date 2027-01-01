#pragma once
// Exactly one expansion per physical projection. Matrix B is grouped
// in panels of 32 input channels, with the output index contiguous
// between groups. One thread owns one full aligned destination vector.
GLOBAL void expand_groups(const uint2 *__restrict__ packed, const H *__restrict__ scale,
                          uint4 *__restrict__ expanded) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    uint2 q = packed[i];
    float s = __half2float(scale[i / 4]);
    expanded[i] = decode8(q.x, q.y, s, -32896.f * s);
}

namespace staged {
constexpr int TILE = 128;
constexpr int PANELS = 3;
constexpr int THREADS = 256;
constexpr int PAGE_WORDS = 2 * TILE * 4;
constexpr int GROUP = 32;
constexpr int MX = 4, NY = 2;
DEVICE int swizzle(int row, int col) {
    return row * 4 + (col ^ ((row >> 1) & 3));
}
struct Source {
    const uint4 *x;
    const uint4 *weight;
    int valid_a, valid_b;
    int shared_a;
    template <int N, int K> DEVICE void copy(uint4 *mem, int t) const {
        // A and B each fill half a page. Two row groups are 64 rows
        // apart, so corresponding packet swizzles are identical.
        auto *a = mem + shared_a;
        auto *b = mem + TILE * 4 + shared_a;
        int offset = t * 4;
        copy16(a, x + offset, valid_a);
        copy16(a + 64 * 4, x + (valid_b ? 64 * (K / 8) : 0) + offset, valid_b);
        copy16(b, weight + t * (N * 4));
        copy16(b + 64 * 4, weight + t * (N * 4) + 64 * 4);
        commit_copy();
    }
};
struct Operand {
    M4 x[MX], w[NY];
    template <int STEP> DEVICE void load(const uint4 *mem, int row, int col) {
#pragma unroll
        for (int i = 0; i < MX; ++i)
            x[i] = matrix4(mem + 16 * 4 * i + (row ^ (STEP * 2)));
#pragma unroll
        for (int j = 0; j < NY; ++j)
            w[j] = matrix4(mem + TILE * 4 + 16 * 4 * j + (col ^ (STEP * 2)));
    }
};
struct Product {
    F4 acc[MX][2 * NY];
    DEVICE void feed(const Operand &a) {
#pragma unroll
        for (int i = 0; i < MX; ++i) {
#pragma unroll
            for (int j = 0; j < NY; ++j) {
                mma(acc[i][2 * j], a.x[i], a.w[j].a, a.w[j].b);
                mma(acc[i][2 * j + 1], a.x[i], a.w[j].c, a.w[j].d);
            }
        }
    }
    template <bool RELU> DEVICE U cast(float x, float y) {
        if (RELU) {
            x = x < 0.f ? 0.f : x;
            y = y < 0.f ? 0.f : y;
        }
        return b2(x, y);
    }
    template <int N, bool RELU> DEVICE void store(uint4 *scratch, uint4 *y, int rows) {
        int t = threadIdx.x, warp = t / 32, lane = t & 31;
        int row = (warp / 4) * 64 + lane / 4;
        int col = ((warp & 3) * 16 + (lane & 3)) ^ ((row & 7) * 4);
        U *shared = reinterpret_cast<U *>(scratch);
        __syncthreads();
#pragma unroll
        for (int i = 0; i < MX; ++i) {
#pragma unroll
            for (int j = 0; j < 2 * NY; ++j) {
                F4 v = acc[i][j];
                int base = (row + i * 16) * (TILE / 2) + (col ^ (4 * j));
                shared[base] = cast<RELU>(v.a, v.b);
                shared[base + 8 * TILE / 2] = cast<RELU>(v.c, v.d);
            }
        }
        __syncthreads();
// Coalesce a complete 128-column row using 16 lanes; all
// launches have padded width but stores honor the true height.
#pragma unroll
        for (int j = 0; j < TILE / 16; ++j) {
            int m = t / 16 + 16 * j, n = t % 16;
            if (m < rows)
                y[m * (N / 8) + n] = scratch[m * 16 + (n ^ (m & 7))];
        }
    }
};

template <int N, int K, bool RELU>
DEVICE void multiply(const uint4 *__restrict__ x, const uint4 *__restrict__ weights,
                     uint4 *__restrict__ y, int m) {
    static_assert(K % 32 == 0 && N % 128 == 0, "checkpoint projection dimensions");
    __shared__ uint4 tile[PANELS][PAGE_WORDS];
    const int tag = blockIdx.x, mt = (m + TILE - 1) / TILE, cols = N / TILE;
    // A group spans as many row panels as there are column panels in
    // the narrow 1024-wide projection. Its index affects placement only.
    constexpr int rows_per_group = WIDTH / TILE;
    int first = tag / (cols * rows_per_group) * rows_per_group;
    int remain = mt - first, extent = remain < rows_per_group ? remain : rows_per_group;
    int local = tag % (cols * rows_per_group);
    int mr = (first + local % extent) * TILE, nc = local / extent * TILE;
    int t = threadIdx.x, warp = t / 32, lane = t & 31, r = t / 4, c = t & 3;
    int h = m - mr;
    Source input = {x + (mr + (r < h ? r : 0)) * (K / 8) + c, weights + (nc + r) * 4 + c,
                    r < h ? 16 : 0, r + 64 < h ? 16 : 0, swizzle(r, c)};
    int a = swizzle((warp / 4) * 64 + (lane & 15), lane >> 4);
    int b = swizzle((warp % 4) * 32 + (lane & 7) + (lane >> 4) * 8, (lane >> 3) & 1);
    Product p = {};
    constexpr int count = K / GROUP;
    input.copy<N, K>(tile[0], 0);
    input.copy<N, K>(tile[1], 1);
// For all layers K/32 is a power of two, even and >=32. Two
// outstanding reads and one live compute tile; the CTA barrier
// guards both producer readiness and reuse of the oldest slot.
#pragma unroll 3
    for (int j = 0; j < count - 2; ++j) {
        wait_copy<1>();
        __syncthreads();
        input.copy<N, K>(tile[(j + 2) % PANELS], j + 2);
        Operand q0, q1;
        q0.load<0>(tile[j % PANELS], a, b);
        q1.load<1>(tile[j % PANELS], a, b);
        p.feed(q0);
        p.feed(q1);
    }
    wait_copy<1>();
    __syncthreads();
    Operand u, v;
    u.load<0>(tile[(count - 2) % PANELS], a, b);
    v.load<1>(tile[(count - 2) % PANELS], a, b);
    p.feed(u);
    p.feed(v);
    wait_copy<0>();
    __syncthreads();
    u.load<0>(tile[(count - 1) % PANELS], a, b);
    v.load<1>(tile[(count - 1) % PANELS], a, b);
    p.feed(u);
    p.feed(v);
    p.store<N, RELU>(tile[0], y + mr * (N / 8) + nc / 8, h);
}
} // namespace staged
#define ONCE(NAME, N, K, A)                                                                            \
    GLOBAL void __launch_bounds__(256, 2) NAME(const uint4 *x, const uint4 *w, uint4 *y, int m) {      \
        staged::multiply<N, K, A>(x, w, y, m);                                                         \
    }
ONCE(once_qkv, 12288, 1024, false)
ONCE(once_o, 1024, 4096, false)
ONCE(once_wi, 16384, 1024, true)
ONCE(once_wo, 1024, 16384, false)
#undef ONCE
