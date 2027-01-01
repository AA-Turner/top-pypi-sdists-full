#pragma once
namespace ranking {
using Key = unsigned long long;
constexpr int THREADS = 256, CAP = THREADS * 2;
struct Row {
    const float *score, *old_score;
    const int *old_id, *rank;
    int width, start;
    DEVICE int id(int p) const { return p < width ? start + p : old_id[p - width]; }
    DEVICE float value(int p) const { return p < width ? score[p] : old_score[p - width]; }
    // The physical row breaks ordinary ties. For the iterative search,
    // take the release's rounded score and unsigned 128-bit digest rank.
    DEVICE Key key(int p) const {
        float x = value(p);
        int j = id(p);
        if (rank) {
            U scaled = U(__double2int_rn(double(x) * 1.e6));
            return (Key(scaled ^ 0x80000000u) << 32) | U(rank[j]);
        }
        U bits = x == 0.f ? 0u : __float_as_uint(x);
        U sortable = (bits >> 31) ? ~bits : (bits ^ 0x80000000u);
        return (Key(sortable) << 32) | ~U(j);
    }
    // Uniform initial bins over the cosine interval.  A bin groups keys,
    // never changes them.  Saturating the *bin index* at either end works
    // even for finite scores outside this theoretical interval.
    DEVICE int bucket(int p) const {
        float x = value(p);
        if (rank)
            x = float(__double2int_rn(double(x) * 1.e6)) * 1.e-6f;
        return min(CAP - 1, max(0, int(floorf(x * THREADS)) + THREADS));
    }
};

// Merge a score tile with its predecessor's complete winners in their
// original coordinate system.  Each row has its own cutoff.  Refinements
// inspect successively more bits; a tie is never truncated at capacity.
GLOBAL void fold_choose(const float *scores, const int *old_id, const float *old_value, int *ids,
                        float *values, const int *rank, const unsigned char *valid, int width,
                        int start, int prev, int k) {
    int row = blockIdx.x, t = threadIdx.x;
    Key off = Key(row) * prev;
    Row r = {scores + Key(row) * width,
             prev ? old_value + off : nullptr,
             prev ? old_id + off : nullptr,
             rank,
             width,
             start};
    ids += Key(row) * k;
    values += Key(row) * k;
    if (valid && !valid[row]) {
        for (int j = t; j < k; j += THREADS) {
            ids[j] = -1;
            values[j] = -1.e9f;
        }
        return;
    }
    __shared__ Key candidates[CAP], prefix, limit;
    __shared__ U hist[CAP], pos[CAP], total, need;
    __shared__ int low_bucket;
    const int n = width + prev;
    if (!t)
        limit = ~Key(0);
    for (int base = 0; base < k; base += THREADS) {
        int tile = min(k - base, THREADS);
        hist[t] = hist[t + THREADS] = 0;
        __syncthreads();
        for (int i = t; i < n; i += THREADS) {
            if (!base || r.key(i) < limit)
                atomicAdd(&hist[r.bucket(i)], 1u);
        }
        __syncthreads();
        if (!t) {
            int b = CAP - 1;
            U count = hist[b];
            while (count < U(tile) && b > 0) {
                --b;
                count += hist[b];
            }
            low_bucket = b;
            total = count;
            need = tile;
            prefix = 0;
        }
        __syncthreads();
        bool radix = total > CAP;
        if (radix) {
            // Extract the exact kth key most-significant byte first. The
            // low 32 bits are unique, so at most eight passes suffice.
            Key mask = 0;
#pragma unroll 1
            for (int shift = 56; shift >= 0; shift -= 8) {
                hist[t] = 0;
                __syncthreads();
                for (int i = t; i < n; i += THREADS) {
                    Key x = r.key(i);
                    if (x < limit && (x & mask) == prefix)
                        atomicAdd(&hist[U(x >> shift) & 255], 1u);
                }
                __syncthreads();
                if (!t) {
                    int b = 255;
                    U left = need;
                    while (b && left > hist[b])
                        left -= hist[b--];
                    need = left;
                    prefix |= Key(b) << shift;
                }
                mask |= Key(255) << shift;
                __syncthreads();
            }
        }
        __syncthreads();
        if (!t)
            total = 0;
        __syncthreads();
        for (int i = t; i < n; i += THREADS) {
            if (!radix && r.bucket(i) < low_bucket)
                continue;
            Key x = r.key(i);
            if (x >= limit || x < prefix)
                continue;
            U a = atomicAdd(&total, 1u);
            candidates[a] = x;
            pos[a] = i;
        }
        __syncthreads();
        for (int j = t; j < CAP; j += THREADS) {
            if (j >= total) {
                candidates[j] = 0;
                pos[j] = 0;
            }
        }
        __syncthreads();
// Bounded local bitonic sort. Non-padding keys are distinct; the
// shared insertion order therefore cannot affect the answers.
#pragma unroll 1
        for (int order = 2; order <= CAP; order *= 2) {
#pragma unroll 1
            for (int gap = order / 2; gap; gap /= 2) {
                int i = t + (t & -gap), j = i + gap;
                Key a = candidates[i], b = candidates[j];
                U ip = pos[i], jp = pos[j];
                bool swap = (i & order) ? a > b : a < b;
                candidates[i] = swap ? b : a;
                candidates[j] = swap ? a : b;
                pos[i] = swap ? jp : ip;
                pos[j] = swap ? ip : jp;
                __syncthreads();
            }
        }
        if (t < tile) {
            U s = pos[t];
            ids[base + t] = r.id(s);
            values[base + t] = r.value(s);
        }
        if (!t)
            limit = candidates[tile - 1];
        __syncthreads();
    }
}
} // namespace ranking
