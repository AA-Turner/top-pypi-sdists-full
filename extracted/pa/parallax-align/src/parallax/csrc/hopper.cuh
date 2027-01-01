#pragma once
#if defined(__CUDA_ARCH_FEAT_SM90_ALL)
// Each packed scale still controls 32 consecutive elements. Interleave
// neighboring groups in a 128-byte row for a swizzled tensor-map load.
GLOBAL void expand_64(const uint2 *__restrict__ packed, const H *__restrict__ scale,
                      uint4 *__restrict__ matrix, int n) {
    U i = blockIdx.x * blockDim.x + threadIdx.x;
    U r = i >> 3;
    U j = (r / n) * (n * 8) + (r % n) * 4 + (i & 3) + (i & 4) * n;
    uint2 q = packed[j];
    float s = __half2float(scale[j / 4]);
    matrix[i] = decode8(q.x, q.y, s, -32896.f * s);
}
namespace warpgroup {
using L = unsigned long long;
constexpr int M = 128, N = 256, K = 64;
constexpr int BLOCK = 128;
constexpr int PAGES = 4;
constexpr int PAGE = (M + N) * K * 2;
struct __align__(64) Map {
    L word[16];
};

DEVICE void init_barrier(U ptr, int count) {
    asm volatile("mbarrier.init.shared::cta.b64 [%0], %1;" ::"r"(ptr), "r"(count) : "memory");
}
DEVICE void wait_barrier(U ptr, U parity) {
    asm volatile("{ .reg .pred ready; \n"
                 "repeat: mbarrier.try_wait.parity.shared::cta.b64 ready, [%0], %1; \n"
                 "@!ready bra.uni repeat; }" ::"r"(ptr),
                 "r"(parity)
                 : "memory");
}
DEVICE void used(U ptr) {
    asm volatile("mbarrier.arrive.shared::cta.b64 _, [%0];" ::"r"(ptr) : "memory");
}
DEVICE void expect(U ptr) {
    asm volatile("mbarrier.arrive.expect_tx.shared::cta.b64 _, [%0], %1;" ::"r"(ptr), "n"(PAGE)
                 : "memory");
}
DEVICE void read(U tile, const Map *src, int x, int y, U barrier) {
    asm volatile("cp.async.bulk.tensor.2d.shared::cluster.global.mbarrier::complete_tx::bytes "
                 "[%0], [%1, {%2, %3}], [%4];" ::"r"(tile),
                 "l"(src), "r"(x), "r"(y), "r"(barrier)
                 : "memory");
}
// K-major BF16 128-byte swizzle. One micro-row is 16 B, one row
// group is 8 x 128 B. Descriptor offsets are expressed in 16 B units.
DEVICE L layout(U tile) {
    return (1ull << 62) | (64ull << 32) | (1ull << 16) | (tile >> 4);
}
DEVICE void product(float (&d)[128], L a, L b) {
    asm volatile(
        "{ .reg .pred enabled; setp.ne.b32 enabled, 1, 0; "
        "wgmma.mma_async.sync.aligned.m64n256k16.f32.bf16.bf16 "
        "{%0,%1,%2,%3,%4,%5,%6,%7,"
        "%8,%9,%10,%11,%12,%13,%14,%15,"
        "%16,%17,%18,%19,%20,%21,%22,%23,"
        "%24,%25,%26,%27,%28,%29,%30,%31,"
        "%32,%33,%34,%35,%36,%37,%38,%39,"
        "%40,%41,%42,%43,%44,%45,%46,%47,"
        "%48,%49,%50,%51,%52,%53,%54,%55,"
        "%56,%57,%58,%59,%60,%61,%62,%63,"
        "%64,%65,%66,%67,%68,%69,%70,%71,"
        "%72,%73,%74,%75,%76,%77,%78,%79,"
        "%80,%81,%82,%83,%84,%85,%86,%87,"
        "%88,%89,%90,%91,%92,%93,%94,%95,"
        "%96,%97,%98,%99,%100,%101,%102,%103,"
        "%104,%105,%106,%107,%108,%109,%110,%111,"
        "%112,%113,%114,%115,%116,%117,%118,%119,"
        "%120,%121,%122,%123,%124,%125,%126,%127}, %128, %129, enabled, 1, 1, 0, 0; }"
        : "+f"(d[0]), "+f"(d[1]), "+f"(d[2]), "+f"(d[3]), "+f"(d[4]), "+f"(d[5]), "+f"(d[6]),
          "+f"(d[7]), "+f"(d[8]), "+f"(d[9]), "+f"(d[10]), "+f"(d[11]), "+f"(d[12]), "+f"(d[13]),
          "+f"(d[14]), "+f"(d[15]), "+f"(d[16]), "+f"(d[17]), "+f"(d[18]), "+f"(d[19]), "+f"(d[20]),
          "+f"(d[21]), "+f"(d[22]), "+f"(d[23]), "+f"(d[24]), "+f"(d[25]), "+f"(d[26]), "+f"(d[27]),
          "+f"(d[28]), "+f"(d[29]), "+f"(d[30]), "+f"(d[31]), "+f"(d[32]), "+f"(d[33]), "+f"(d[34]),
          "+f"(d[35]), "+f"(d[36]), "+f"(d[37]), "+f"(d[38]), "+f"(d[39]), "+f"(d[40]), "+f"(d[41]),
          "+f"(d[42]), "+f"(d[43]), "+f"(d[44]), "+f"(d[45]), "+f"(d[46]), "+f"(d[47]), "+f"(d[48]),
          "+f"(d[49]), "+f"(d[50]), "+f"(d[51]), "+f"(d[52]), "+f"(d[53]), "+f"(d[54]), "+f"(d[55]),
          "+f"(d[56]), "+f"(d[57]), "+f"(d[58]), "+f"(d[59]), "+f"(d[60]), "+f"(d[61]), "+f"(d[62]),
          "+f"(d[63]), "+f"(d[64]), "+f"(d[65]), "+f"(d[66]), "+f"(d[67]), "+f"(d[68]), "+f"(d[69]),
          "+f"(d[70]), "+f"(d[71]), "+f"(d[72]), "+f"(d[73]), "+f"(d[74]), "+f"(d[75]), "+f"(d[76]),
          "+f"(d[77]), "+f"(d[78]), "+f"(d[79]), "+f"(d[80]), "+f"(d[81]), "+f"(d[82]), "+f"(d[83]),
          "+f"(d[84]), "+f"(d[85]), "+f"(d[86]), "+f"(d[87]), "+f"(d[88]), "+f"(d[89]), "+f"(d[90]),
          "+f"(d[91]), "+f"(d[92]), "+f"(d[93]), "+f"(d[94]), "+f"(d[95]), "+f"(d[96]), "+f"(d[97]),
          "+f"(d[98]), "+f"(d[99]), "+f"(d[100]), "+f"(d[101]), "+f"(d[102]), "+f"(d[103]),
          "+f"(d[104]), "+f"(d[105]), "+f"(d[106]), "+f"(d[107]), "+f"(d[108]), "+f"(d[109]),
          "+f"(d[110]), "+f"(d[111]), "+f"(d[112]), "+f"(d[113]), "+f"(d[114]), "+f"(d[115]),
          "+f"(d[116]), "+f"(d[117]), "+f"(d[118]), "+f"(d[119]), "+f"(d[120]), "+f"(d[121]),
          "+f"(d[122]), "+f"(d[123]), "+f"(d[124]), "+f"(d[125]), "+f"(d[126]), "+f"(d[127])
        : "l"(a), "l"(b)
        : "memory");
}

template <int D, bool RELU>
DEVICE void store(float (&acc)[128], int t, uint4 *cache, uint4 *y, int count) {
    int lane = t % 32, row = (t / 32) * 16 + lane / 4;
    U *words = reinterpret_cast<U *>(cache);
#pragma unroll
    for (int i = 0; i < 32; ++i) {
        float a = acc[4 * i], b = acc[4 * i + 1], c = acc[4 * i + 2], d = acc[4 * i + 3];
        if (RELU) {
            a = a < 0.f ? 0.f : a;
            b = b < 0.f ? 0.f : b;
            c = c < 0.f ? 0.f : c;
            d = d < 0.f ? 0.f : d;
        }
        int col = (lane % 4) + 4 * (i ^ (row % 8));
        words[row * N / 2 + col] = b2(a, b);
        words[(row + 8) * N / 2 + col] = b2(c, d);
    }
    // Both 128-thread output groups participate. Producer threads are
    // not needed after the last TMA has been consumed.
    asm volatile("bar.sync 7, 256;" ::: "memory");
#pragma unroll
    for (int r = 0; r < M / 8; ++r) {
        int i = t / 32 + 8 * r, j = t % 32;
        if (i < count)
            y[i * (D / 8) + j] = cache[i * (N / 8) + (j ^ (i % 8))];
    }
}

template <int D, int DEPTH, bool RELU>
DEVICE void multiply(const Map *rows, const Map *columns, uint4 *__restrict__ y, int height) {
    static_assert(D % N == 0 && DEPTH % (K * PAGES) == 0, "projection dimensions");
    extern __shared__ __align__(1024) unsigned char workspace[];
    U s = shared_address(workspace), full = s + PAGES * PAGE, empty = full + PAGES * 8;
    int t = threadIdx.x;
    if (t == 0) {
#pragma unroll
        for (int p = 0; p < PAGES; ++p) {
            init_barrier(full + p * 8, 1);
            init_barrier(empty + p * 8, 2);
        }
        asm volatile("fence.proxy.async.shared::cta;" ::: "memory");
    }
    __syncthreads();
    // Stride the row dimension first within a 1024-token group, then
    // advance along columns, retaining at most one narrow output span.
    constexpr int cols = D / N, group = WIDTH / M;
    int tag = blockIdx.x, mt = (height + M - 1) / M;
    int first = tag / (cols * group) * group, remain = mt - first;
    int extent = remain < group ? remain : group, index = tag % (cols * group);
    int mr = (first + index % extent) * M, nc = (index / extent) * N;
    if (t >= 2 * BLOCK) {
        asm volatile("setmaxnreg.dec.sync.aligned.u32 32;" ::: "memory");
        if (t == 2 * BLOCK) {
#pragma unroll PAGES
            for (int k = 0; k < DEPTH / K; ++k) {
                int p = k % PAGES;
                U page = s + p * PAGE, ready = full + p * 8;
                // Recycle only after both independent consumers have
                // retired their last read from this page.
                if (k >= PAGES)
                    wait_barrier(empty + p * 8, (k / PAGES - 1) & 1);
                expect(ready);
                read(page, rows, k * K, mr, ready);
                read(page + M * K * 2, columns, 0, k * D + nc, ready);
            }
        }
    } else {
        asm volatile("setmaxnreg.inc.sync.aligned.u32 232;" ::: "memory");
        float acc[128] = {};
        int wg = t / BLOCK;
        asm volatile("wgmma.fence.sync.aligned;" ::: "memory");
#pragma unroll PAGES
        for (int k = 0; k < DEPTH / K; ++k) {
            int p = k % PAGES;
            U page = s + p * PAGE;
            wait_barrier(full + p * 8, (k / PAGES) & 1);
            L a = layout(page + wg * 64 * K * 2), b = layout(page + M * K * 2);
#pragma unroll
            for (int j = 0; j < K / 16; ++j)
                product(acc, a + 2 * j, b + 2 * j);
            asm volatile("wgmma.commit_group.sync.aligned;" ::: "memory");
            asm volatile("wgmma.wait_group.sync.aligned 1;" ::: "memory");
            if (k && (t % BLOCK) == 0)
                used(empty + ((k - 1) % PAGES) * 8);
        }
        asm volatile("wgmma.wait_group.sync.aligned 0;" ::: "memory");
        asm volatile("bar.sync 7, 256;" ::: "memory");
        store<D, RELU>(acc, t, reinterpret_cast<uint4 *>(workspace), y + mr * (D / 8) + nc / 8,
                       height - mr);
    }
}
} // namespace warpgroup
#define HOPPER(NAME, N, K, R)                                                                          \
    GLOBAL void __launch_bounds__(384, 1)                                                              \
        NAME(const __grid_constant__ warpgroup::Map a, const __grid_constant__ warpgroup::Map b,       \
             uint4 *y, int m) {                                                                        \
        warpgroup::multiply<N, K, R>(&a, &b, y, m);                                                    \
    }
HOPPER(gmma_qkv, 12288, 1024, false)
HOPPER(gmma_o, 1024, 4096, false)
HOPPER(gmma_wi, 16384, 1024, true)
HOPPER(gmma_wo, 1024, 16384, false)
#undef HOPPER
#endif
