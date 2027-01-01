#pragma once
// Posting counts are nonnegative and fit signed 32 bits in any one
// interval.  Their cross-interval sum and all residue offsets are wide.
namespace memory {
using Offset = long long;
using Byte = unsigned char;
DEVICE Offset slot() {
    return Offset(blockDim.x) * blockIdx.x + threadIdx.x;
}
DEVICE Offset index(const void *src, int size, Offset i) {
    return size == 4 ? static_cast<const int *>(src)[i] : static_cast<const Offset *>(src)[i];
}
DEVICE void store(void *dst, int size, Offset i, Offset value) {
    if (size == 4)
        static_cast<int *>(dst)[i] = int(value);
    else
        static_cast<Offset *>(dst)[i] = value;
}
GLOBAL void exclude_counts(const void *src, Byte *dst, int limit, int size, Offset n) {
    Offset i = slot();
    if (i < n)
        dst[i] = index(src, size, i) > limit;
}
GLOBAL void combine_masks(Byte *dst, const Byte *src, Offset n) {
    Offset i = slot();
    if (i < n)
        dst[i] |= src[i];
}
GLOBAL void filter_counts(int *dst, const Byte *mask, Offset n) {
    Offset i = slot();
    if (i < n && mask[i])
        dst[i] = 0;
}
GLOBAL void add_counts(Offset *totals, const int *src, Offset n) {
    Offset i = slot();
    if (i < n)
        totals[i] += src[i];
}
GLOBAL void rebase(const Offset *original, Offset *dst, Offset origin, Offset n) {
    Offset i = slot();
    if (i < n)
        dst[i] = original[i] - origin;
}
// Scatters are only used with a permutation produced by a host planner.
// Reject an invalid internal row before forming either byte address.
GLOBAL void copy_rows(Byte *dst, const Byte *src, const void *rows, Offset n, Offset total, int stride,
                      int size, int scatter) {
    Offset k = Offset(blockDim.x) * blockIdx.x + threadIdx.x;
    if (k >= n * stride)
        return;
    Offset i = k / stride;
    Offset j = index(rows, size, i);
    if (j < 0 || j >= total) {
        asm volatile("trap;");
        return;
    }
    Offset t = k + (j - i) * stride;
    dst[scatter ? t : k] = src[scatter ? k : t];
}
DEVICE Offset inclusive(Offset x) {
#pragma unroll
    for (int i = 1; i < 32; i *= 2) {
        Offset other = __shfl_up_sync(FULL, x, i);
        if (threadIdx.x % 32 >= i)
            x += other;
    }
    return x;
}
GLOBAL void count_scan(const void *src, void *dst, void *sums, Offset n, int in_bytes, int out_bytes) {
    __shared__ Offset partial[32];
    Offset i = slot();
    int lane = threadIdx.x % 32, warp = threadIdx.x / 32;
    Offset value = inclusive(i < n ? index(src, in_bytes, i) : 0);
    if (lane == 31)
        partial[warp] = value;
    __syncthreads();
    if (!warp) {
        Offset end = inclusive(lane < blockDim.x / 32 ? partial[lane] : 0);
        if (lane < blockDim.x / 32)
            partial[lane] = end;
        if (lane == 31 && sums)
            store(sums, out_bytes, blockIdx.x, end);
    }
    __syncthreads();
    if (i < n)
        store(dst, out_bytes, i, value + (warp ? partial[warp - 1] : 0));
}
GLOBAL void accumulate_scan(void *dst, const void *sums, Offset n, int size) {
    Offset i = slot();
    if (i < n && blockIdx.x)
        store(dst, size, i, index(dst, size, i) + index(sums, size, blockIdx.x - 1));
}
} // namespace memory

namespace posting_lists {
using Key = unsigned long long;
DEVICE Key encode(const int *ids, const float *scores, int i, unsigned base) {
    int j = ids[i];
    if (j < 0)
        return 0;
    return (Key(__float_as_uint(scores[i])) << 32) | (~(base + unsigned(j)));
}
// For the p-th destination find how many of the first p keys came
// from the previous interval. Both sources are already in descending
// (nonnegative score bits, complement of physical ID) order.
GLOBAL void merge_postings(const Key *previous, const int *ids, const float *scores, Key *merged,
                           unsigned base, int width, Key n) {
    Key k = Key(blockIdx.x) * blockDim.x + threadIdx.x;
    if (k >= n)
        return;
    U p = k % width;
    if (!previous) {
        merged[k] = encode(ids + k, scores + k, 0, base);
        return;
    }
    Key origin = k - p;
    previous += origin;
    ids += origin;
    scores += origin;
    int left = 0, right = p;
    while (left < right) {
        int mid = left + (right - left) / 2;
        if (previous[mid] >= encode(ids, scores, p - mid - 1, base))
            left = mid + 1;
        else
            right = mid;
    }
    Key x = previous[left], y = encode(ids, scores, p - left, base);
    merged[k] = x >= y ? x : y;
}
GLOBAL void read_postings(const Key *keys, int *ids, float *scores, Key n) {
    Key k = Key(blockIdx.x) * blockDim.x + threadIdx.x;
    if (k < n) {
        Key x = keys[k];
        ids[k] = int(~U(x));
        if (scores)
            scores[k] = __uint_as_float(U(x >> 32));
    }
}
} // namespace posting_lists

// A nonnegative lower bound is needed to shorten the first
// interpolation sweep. As with amin(x) >= 0, NaN does not qualify.
GLOBAL void negative_or_nan(const float *x, U *flag, unsigned long long size) {
    unsigned long long i = static_cast<unsigned long long>(blockIdx.x) * blockDim.x + threadIdx.x;
    if (i < size && !(x[i] >= 0.f))
        atomicOr(flag, 1u);
}
