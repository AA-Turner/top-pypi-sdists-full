// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City
//
// Native CUDA port of tkv/kernels/loaders/ring.py and ring_slots.py Triton kernels.
// Torch-free device-only fatbin (-fatbin -compress-mode=none).
//
// Implements:
//   - S8Ring lane-keyed staging: stage_claim, stage_tag, invalidate,
//     lanes_inherit, lanes_assign, lanes_owned, stage_batch_claim
//   - SlotRing slot-keyed staging: slots_refresh, slots_request, slots_assign, slots_claim

#include <cuda_runtime.h>
#include <stdint.h>

namespace {

constexpr int kChunk = 16;
constexpr int kMap = 1 << 16;
constexpr int kClaimBias = 2;

__device__ __forceinline__ int64_t atomicMaxI64(int64_t* addr, int64_t val)
{
    unsigned long long* uaddr = reinterpret_cast<unsigned long long*>(addr);
    unsigned long long old = *uaddr;
    unsigned long long assumed;
    do {
        assumed = old;
        int64_t cur = static_cast<int64_t>(assumed);
        if (cur >= val) break;
        old = atomicCAS(uaddr, assumed, static_cast<unsigned long long>(val));
    } while (assumed != old);
    return static_cast<int64_t>(old);
}

__device__ __forceinline__ int64_t clear_and_claim(
    int64_t slot, int64_t pos, int64_t end, int64_t lane, bool live, int64_t ii,
    int32_t* __restrict__ tag_ptr, int64_t* __restrict__ claim_ptr,
    int64_t rows, int64_t w, int64_t k_chunks, int64_t lanes)
{
    if (!live) return -1;
    const int64_t h = (slot / kChunk) % kMap;
    const int32_t loc_old = tag_ptr[rows + h];
    if (loc_old >= 0) {
        const int64_t r_old = (int64_t)loc_old * kChunk + (slot % kChunk);
        const int32_t t_old = tag_ptr[r_old];
        const int32_t tag = static_cast<int32_t>(slot + 1);
        if (t_old == tag) tag_ptr[r_old] = 0;
    }
    const bool keep = (lane >= 0) && (lane < lanes) && (pos >= end - w);
    if (!keep) return -1;
    const int64_t loc = lane * k_chunks + ((pos / kChunk) % k_chunks);
    if ((int64_t)loc_old != loc) {
        tag_ptr[rows + h] = static_cast<int32_t>(loc);
        #pragma unroll
        for (int c = 0; c < kChunk; ++c) {
            tag_ptr[loc * kChunk + c] = 0;
        }
    }
    const int64_t row = loc * kChunk + (slot % kChunk);
    atomicMaxI64(claim_ptr + row, ii);
    return row;
}

__device__ __forceinline__ void token_row(
    int64_t ii, const int32_t* __restrict__ cu_ptr, const int32_t* __restrict__ lens_ptr,
    int32_t b, int32_t& out_r, int64_t& out_pos, int64_t& out_end)
{
    int32_t lo = 0, hi = b;
    while (lo < hi) {
        int32_t mid = (lo + hi) >> 1;
        if ((int64_t)cu_ptr[1 + mid] <= ii) lo = mid + 1;
        else hi = mid;
    }
    int32_t r = lo < b ? lo : (b - 1);
    int64_t end_q = (int64_t)cu_ptr[1 + r];
    int64_t end = (int64_t)lens_ptr[r];
    out_r = r;
    out_end = end;
    out_pos = end - end_q + ii;
}

}  // namespace

extern "C" {

__global__ void tkv_ring_stage_claim_kernel(
    const int64_t* __restrict__ slot_ptr,
    const int64_t* __restrict__ pos_ptr,
    const int64_t* __restrict__ end_ptr,
    const int64_t* __restrict__ lane_ptr,
    int32_t* __restrict__ tag_ptr,
    int64_t* __restrict__ claim_ptr,
    int64_t* __restrict__ row_ptr,
    int32_t n, int64_t rows, int64_t w, int64_t k_chunks, int64_t lanes, int32_t has_lane)
{
    int32_t i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= n) return;
    int64_t slot = slot_ptr[i];
    int64_t pos = pos_ptr[i];
    int64_t end = end_ptr[i];
    int64_t lane = has_lane ? lane_ptr[i] : 0;
    row_ptr[i] = clear_and_claim(
        slot, pos, end, lane, slot >= 0, (int64_t)i, tag_ptr, claim_ptr, rows, w, k_chunks, lanes);
}

__global__ void tkv_ring_stage_tag_kernel(
    const int64_t* __restrict__ slot_ptr,
    int32_t* __restrict__ tag_ptr,
    int64_t* __restrict__ claim_ptr,
    int64_t* __restrict__ row_ptr,
    int32_t n)
{
    int32_t i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= n) return;
    int64_t row = row_ptr[i];
    if (row >= 0 && claim_ptr[row] == (int64_t)i) {
        int64_t slot = slot_ptr[i];
        tag_ptr[row] = static_cast<int32_t>(slot + 1);
        claim_ptr[row] = -1;
    } else {
        row_ptr[i] = -1;
    }
}

__global__ void tkv_ring_invalidate_kernel(
    const int64_t* __restrict__ slot_ptr,
    int32_t* __restrict__ tag_ptr,
    int32_t n, int64_t rows)
{
    int32_t i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= n) return;
    int64_t slot = slot_ptr[i];
    if (slot < 0) return;
    int32_t loc = tag_ptr[rows + (slot / kChunk) % kMap];
    if (loc < 0) return;
    int64_t r = (int64_t)loc * kChunk + (slot % kChunk);
    if (tag_ptr[r] == static_cast<int32_t>(slot + 1)) tag_ptr[r] = 0;
}

__global__ void tkv_ring_lanes_inherit_kernel(
    const int32_t* __restrict__ cu_ptr,
    const int32_t* __restrict__ lens_ptr,
    const int32_t* __restrict__ bt_ptr,
    int64_t bt_stride,
    const int64_t* __restrict__ rec_ptr,
    const int32_t* __restrict__ tag_ptr,
    int32_t* __restrict__ inh_ptr,
    int64_t* __restrict__ key_ptr,
    int32_t b, int32_t page_size, int64_t rows, int32_t lanes, int64_t k_chunks)
{
    int32_t rb = blockIdx.x * blockDim.x + threadIdx.x;
    if (rb >= b) return;
    int64_t end_b = (int64_t)lens_ptr[rb];
    int64_t q_b = (int64_t)cu_ptr[1 + rb] - (int64_t)cu_ptr[rb];
    int64_t start_b = end_b - q_b;

    int64_t best_lp = -1;
    int32_t best_lane = -1;
    for (int32_t rl = 0; rl < lanes; ++rl) {
        int64_t lp = rec_ptr[rl];
        if (lp < 0 || lp >= start_b) continue;
        int64_t ls = rec_ptr[lanes + rl];
        int64_t pg = (int64_t)bt_ptr[(int64_t)rb * bt_stride + lp / page_size];
        if (pg * page_size + (lp % page_size) != ls) continue;
        int64_t loc = (int64_t)tag_ptr[rows + (ls / kChunk) % kMap];
        if (loc < 0 || (loc / k_chunks) != (int64_t)rl) continue;
        if (lp > best_lp) {
            best_lp = lp;
            best_lane = rl;
        }
    }
    if (best_lane >= 0) {
        int64_t key = start_b * (1LL << 20) + ((1LL << 20) - 1 - rb);
        atomicMaxI64(key_ptr + best_lane, key);
    }
    inh_ptr[rb] = best_lane;
}

__global__ void tkv_ring_lanes_assign_kernel(
    const int32_t* __restrict__ cu_ptr,
    const int32_t* __restrict__ lens_ptr,
    const int32_t* __restrict__ inh_ptr,
    int64_t* __restrict__ key_ptr,
    int32_t* __restrict__ used_ptr,
    int32_t* __restrict__ flist_ptr,
    int32_t* __restrict__ lane_ptr,
    int32_t b, int32_t lanes)
{
    // Single-block deterministic assignment (matches Triton _lanes_assign exact semantics)
    if (blockIdx.x != 0 || threadIdx.x != 0) return;
    for (int32_t rb = 0; rb < b; ++rb) {
        int64_t end_b = (int64_t)lens_ptr[rb];
        int64_t q_b = (int64_t)cu_ptr[1 + rb] - (int64_t)cu_ptr[rb];
        int64_t start_b = end_b - q_b;
        int32_t inh = inh_ptr[rb];
        int32_t lb = -1;
        if (inh >= 0) {
            int64_t key = start_b * (1LL << 20) + ((1LL << 20) - 1 - rb);
            if (key_ptr[inh] == key) lb = inh;
        }
        lane_ptr[rb] = lb;
        if (lb >= 0) used_ptr[lb] = 1;
    }
    int32_t n_free = 0;
    for (int32_t rl = 0; rl < lanes; ++rl) {
        if (used_ptr[rl] == 0) flist_ptr[n_free++] = rl;
    }
    int32_t next_free = 0;
    for (int32_t rb = 0; rb < b; ++rb) {
        int64_t q_b = (int64_t)cu_ptr[1 + rb] - (int64_t)cu_ptr[rb];
        if (q_b <= 0) {
            lane_ptr[rb] = -1;
        } else if (lane_ptr[rb] < 0) {
            lane_ptr[rb] = (next_free < n_free) ? flist_ptr[next_free++] : -1;
        }
    }
    for (int32_t rl = 0; rl < lanes; ++rl) {
        used_ptr[rl] = 0;
        key_ptr[rl] = -1;
    }
}

__global__ void tkv_ring_lanes_owned_kernel(
    const int32_t* __restrict__ cu_ptr,
    const int32_t* __restrict__ lens_ptr,
    const int32_t* __restrict__ bt_ptr,
    int64_t bt_stride,
    const int32_t* __restrict__ page_lane_ptr,
    int32_t* __restrict__ page_claim_ptr,
    int32_t* __restrict__ lane_ptr,
    int32_t b, int32_t page_size)
{
    int32_t rb = blockIdx.x * blockDim.x + threadIdx.x;
    if (rb >= b) return;
    int64_t end = (int64_t)lens_ptr[rb];
    int64_t q = (int64_t)cu_ptr[1 + rb] - (int64_t)cu_ptr[rb];
    if (q <= 0) {
        lane_ptr[rb] = -1;
        return;
    }
    int64_t start = end - q;
    int64_t line = (int64_t)rb * bt_stride;
    int64_t first = (int64_t)bt_ptr[line + start / page_size];
    int32_t claim = page_claim_ptr[first];
    int32_t kept = -1;
    if (start > 0) {
        int64_t before = (int64_t)bt_ptr[line + (start - 1) / page_size];
        kept = page_lane_ptr[before];
    }
    if (claim != 0) {
        page_claim_ptr[first] = 0;
        lane_ptr[rb] = claim - kClaimBias;
    } else {
        lane_ptr[rb] = kept;
    }
}

__global__ void tkv_ring_stage_batch_claim_kernel(
    const int64_t* __restrict__ slot_ptr,
    const int32_t* __restrict__ cu_ptr,
    const int32_t* __restrict__ lens_ptr,
    const int32_t* __restrict__ lane_ptr,
    int32_t* __restrict__ tag_ptr,
    int64_t* __restrict__ claim_ptr,
    int64_t* __restrict__ row_ptr,
    int32_t n, int32_t b, int32_t page_size, int64_t rows, int64_t w, int64_t k_chunks,
    int64_t lanes, int32_t* __restrict__ page_lane_ptr, int32_t has_bt, int32_t owned)
{
    int32_t i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= n) return;
    int32_t r = 0;
    int64_t pos = 0, end = 0;
    token_row((int64_t)i, cu_ptr, lens_ptr, b, r, pos, end);
    int64_t lane = has_bt ? (int64_t)lane_ptr[r] : (r < lanes ? (int64_t)r : -1);
    int64_t slot = slot_ptr[i];
    if (owned && slot >= page_size) {
        page_lane_ptr[slot / page_size] = static_cast<int32_t>(lane);
    }
    row_ptr[i] = clear_and_claim(
        slot, pos, end, lane, slot >= page_size, (int64_t)i,
        tag_ptr, claim_ptr, rows, w, k_chunks, lanes);
}

// ── SlotRing kernels (from ring_slots.py) ──

__global__ void tkv_slot_ring_refresh_kernel(
    const int32_t* __restrict__ cu_ptr,
    const int32_t* __restrict__ lens_ptr,
    const int32_t* __restrict__ bt_ptr,
    int64_t bt_stride,
    const int32_t* __restrict__ tag_ptr,
    int64_t* __restrict__ expire_ptr,
    const int64_t* __restrict__ clock_ptr,
    int32_t page_size, int64_t rows, int32_t w, int64_t grace)
{
    int32_t seq = blockIdx.x;
    int32_t j = threadIdx.x;
    if (j >= w) return;
    int64_t end = (int64_t)lens_ptr[seq];
    int64_t q = (int64_t)cu_ptr[seq + 1] - (int64_t)cu_ptr[seq];
    int64_t pos = end - w + j;
    if (q <= 0 || pos < 0) return;
    int64_t page = (int64_t)bt_ptr[(int64_t)seq * bt_stride + pos / page_size];
    int64_t slot = page * page_size + (pos % page_size);
    if (slot < page_size) return;
    int32_t loc = tag_ptr[rows + (slot / kChunk) % kMap];
    if (loc < 0) return;
    int64_t r = (int64_t)loc * kChunk + (slot % kChunk);
    if (tag_ptr[r] == static_cast<int32_t>(slot + 1)) {
        atomicMaxI64(expire_ptr + loc, clock_ptr[0] + grace);
    }
}

__global__ void tkv_slot_ring_request_kernel(
    const int64_t* __restrict__ slot_ptr,
    const int32_t* __restrict__ cu_ptr,
    const int32_t* __restrict__ lens_ptr,
    int32_t* __restrict__ tag_ptr,
    const int64_t* __restrict__ owner_ptr,
    int64_t* __restrict__ req_ptr,
    int64_t* __restrict__ expire_ptr,
    const int64_t* __restrict__ clock_ptr,
    int32_t n, int32_t b, int32_t page_size, int64_t rows, int64_t w, int64_t grace)
{
    int32_t i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= n) return;
    int32_t r_seq = 0;
    int64_t pos = 0, end = 0;
    token_row((int64_t)i, cu_ptr, lens_ptr, b, r_seq, pos, end);
    int64_t slot = slot_ptr[i];
    if (slot < page_size) return;
    bool keep = (pos >= end - w);
    int64_t c = slot / kChunk;
    int64_t h = c % kMap;
    int32_t loc = tag_ptr[rows + h];
    if (loc >= 0) {
        int64_t r = (int64_t)loc * kChunk + (slot % kChunk);
        if (tag_ptr[r] == static_cast<int32_t>(slot + 1)) tag_ptr[r] = 0;
    }
    int64_t own = (loc >= 0) ? owner_ptr[loc] : -1;
    if (keep) {
        if (loc < 0 || own != c) {
            atomicMaxI64(req_ptr + h, (int64_t)i);
        } else {
            atomicMaxI64(expire_ptr + loc, clock_ptr[0] + grace);
        }
    }
}

__global__ void tkv_slot_ring_assign_kernel(
    const int64_t* __restrict__ slot_ptr,
    const int32_t* __restrict__ cu_ptr,
    const int32_t* __restrict__ lens_ptr,
    int32_t* __restrict__ tag_ptr,
    int64_t* __restrict__ owner_ptr,
    int64_t* __restrict__ req_ptr,
    const int64_t* __restrict__ order_ptr,
    int64_t* __restrict__ rank_ptr,
    int64_t* __restrict__ expire_ptr,
    const int64_t* __restrict__ clock_ptr,
    int32_t n, int32_t b, int32_t page_size, int64_t rows, int64_t w, int64_t chunks, int64_t grace)
{
    int32_t i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= n) return;
    int32_t r_seq = 0;
    int64_t pos = 0, end = 0;
    token_row((int64_t)i, cu_ptr, lens_ptr, b, r_seq, pos, end);
    int64_t slot = slot_ptr[i];
    if (slot < page_size || pos < end - w) return;
    int64_t c = slot / kChunk;
    int64_t h = c % kMap;
    if (req_ptr[h] != (int64_t)i) return;
    unsigned long long k = atomicAdd(reinterpret_cast<unsigned long long*>(rank_ptr), 1ULL);
    int64_t x = order_ptr[k % (unsigned long long)chunks];
    int64_t now = clock_ptr[0];
    int64_t old = owner_ptr[x];
    if (old >= 0) {
        atomicCAS(tag_ptr + rows + (old % kMap), static_cast<int32_t>(x), -1);
    }
    #pragma unroll
    for (int cz = 0; cz < kChunk; ++cz) tag_ptr[x * kChunk + cz] = 0;
    owner_ptr[x] = c;
    expire_ptr[x] = now + grace;
    tag_ptr[rows + h] = static_cast<int32_t>(x);
    req_ptr[h] = -1;
}

__global__ void tkv_slot_ring_claim_kernel(
    const int64_t* __restrict__ slot_ptr,
    const int32_t* __restrict__ cu_ptr,
    const int32_t* __restrict__ lens_ptr,
    const int32_t* __restrict__ tag_ptr,
    const int64_t* __restrict__ owner_ptr,
    int64_t* __restrict__ claim_ptr,
    int64_t* __restrict__ row_ptr,
    int32_t n, int32_t b, int32_t page_size, int64_t rows, int64_t w)
{
    int32_t i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= n) return;
    int32_t r_seq = 0;
    int64_t pos = 0, end = 0;
    token_row((int64_t)i, cu_ptr, lens_ptr, b, r_seq, pos, end);
    int64_t slot = slot_ptr[i];
    int64_t row = -1;
    if (slot >= page_size && pos >= end - w) {
        int64_t c = slot / kChunk;
        int32_t loc = tag_ptr[rows + c % kMap];
        if (loc >= 0 && owner_ptr[loc] == c) {
            row = (int64_t)loc * kChunk + (slot % kChunk);
            atomicMaxI64(claim_ptr + row, (int64_t)i);
        }
    }
    row_ptr[i] = row;
}

}  // extern "C"
