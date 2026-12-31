// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// Stored keys and values for the bf16 prefill kernel: a tile's packed codes become the bf16 tile the main loop reads.
// An element is its code's level times its row's norm, rounded once. Levels are fp16 (tkv.calibrate_online.fp16_grid).
// A side with BF16_PAIR_* set has one code of twice the width for two elements, and a level pair for each code.
//
// Included by _turbo_attn_bf16_paged.cu inside its anonymous namespace when BF16_KV_FMT is 3.
#pragma once

#ifndef BF16_BW_K
#define BF16_BW_K 4
#endif
#ifndef BF16_BW_V
#define BF16_BW_V 4
#endif
#ifndef BF16_PAIR_K
#define BF16_PAIR_K 0
#endif
#ifndef BF16_PAIR_V
#define BF16_PAIR_V 0
#endif

namespace codec {

constexpr int GROUPS = D / 32;          // a thread reads 32 codes of a row: 4 * width bytes, four 16-byte chunks
constexpr int ROWS = NTHREADS / GROUPS; // of a pass
constexpr int TILE_PASSES = TN / ROWS;
static_assert(ROWS * TILE_PASSES == TN && ROWS % 8 == 0, "a tile is a whole number of passes");
static_assert(BF16_BW_K >= 2 && BF16_BW_K <= 8 && BF16_BW_V >= 2 && BF16_BW_V <= 8, "codec widths 2..8");
static_assert((!BF16_PAIR_K || BF16_BW_K <= 4) && (!BF16_PAIR_V || BF16_BW_V <= 4), "pairs are served up to width 4");

// Up to 16 levels of single elements are picked by byte permutes out of the kernel's own arguments. Others lie in
// shared memory.
constexpr int K_LUT_BYTES = BF16_PAIR_K ? 4 << (2 * BF16_BW_K) : BF16_BW_K <= 4 ? 0 : 2 << BF16_BW_K;
constexpr int V_LUT_BYTES = BF16_PAIR_V ? 4 << (2 * BF16_BW_V) : BF16_BW_V <= 4 ? 0 : 2 << BF16_BW_V;
// Beside the ring's 48 KB, 1 KB is what two CTAs of an SM have left. Two sides that need more take turns in it.
constexpr int LUT_ROOM = BF16_MINB == 1 ? 2048 : 1024;
constexpr bool TAKES_TURNS = K_LUT_BYTES + V_LUT_BYTES > LUT_ROOM;
constexpr int LUT_BYTES = !TAKES_TURNS ? K_LUT_BYTES + V_LUT_BYTES : K_LUT_BYTES > V_LUT_BYTES ? K_LUT_BYTES : V_LUT_BYTES;
constexpr int V_LUT_AT = TAKES_TURNS ? 0 : K_LUT_BYTES;
static_assert(LUT_BYTES <= LUT_ROOM && (K_LUT_BYTES | V_LUT_BYTES) % 4 == 0, "levels in shared memory");

template <int BW>
__device__ __forceinline__ uint32_t bits_at(const uint32_t (&w)[BW], int bit, int count) {
  const int word = bit >> 5, shift = bit & 31;
  const uint32_t mask = (1u << count) - 1u;
  if (shift + count <= 32) return (w[word] >> shift) & mask;
  return ((w[word] >> shift) | (w[word + 1 < BW ? word + 1 : word] << (32 - shift))) & mask;
}

// One byte of the level of each of four codes. ``plane`` holds that byte of all levels in order.
template <int BW>
__device__ __forceinline__ uint32_t pick4(const uint32_t* plane, uint32_t x) {
  if constexpr (BW == 4) {
    const uint32_t select = x & 0x7777u;
    const uint32_t low = __byte_perm(plane[0], plane[1], select);
    const uint32_t high = __byte_perm(plane[2], plane[3], select);
    const uint32_t upper = __byte_perm(0x0000FF00u, 0u, (x >> 3) & 0x1111u);
    return (high & upper) | (low & ~upper);
  } else if constexpr (BW == 3) {
    return __byte_perm(plane[0], plane[1],
                       (x & 0x7u) | ((x & 0x38u) << 1) | ((x & 0x1C0u) << 2) | ((x & 0xE00u) << 3));
  } else {
    return __byte_perm(plane[0], 0u,
                       (x & 0x3u) | ((x & 0xCu) << 2) | ((x & 0x30u) << 4) | ((x & 0xC0u) << 6));
  }
}

__device__ __forceinline__ uint32_t scaled(uint32_t levels, float norm) {
  const __half2 h = *reinterpret_cast<const __half2*>(&levels);
  return Bf16KvLoader::pack_x2(__low2float(h) * norm, __high2float(h) * norm);
}

// Codes 4q .. 4q + 3 as two bf16 pairs.
template <int BW, bool PAIR>
__device__ __forceinline__ void decode4(const uint32_t (&w)[BW], int q, const uint32_t* tab, uint32_t lut, float norm,
                                        uint32_t (&out)[2]) {
  uint32_t pair[2];
  if constexpr (PAIR) {
#pragma unroll
    for (int i = 0; i < 2; ++i) {
      asm volatile("ld.shared.u32 %0, [%1];\n"
                   : "=r"(pair[i]) : "r"(lut + 4 * bits_at<BW>(w, 2 * BW * (2 * q + i), 2 * BW)));
    }
  } else if constexpr (BW <= 4) {
    const uint32_t x = bits_at<BW>(w, 4 * BW * q, 4 * BW);
    const uint32_t low = pick4<BW>(tab, x), high = pick4<BW>(tab + 4, x);
    pair[0] = __byte_perm(low, high, 0x5140);
    pair[1] = __byte_perm(low, high, 0x7362);
  } else {
#pragma unroll
    for (int i = 0; i < 2; ++i) {
      uint32_t a, b;
      asm volatile("ld.shared.u16 %0, [%1];\n" : "=r"(a) : "r"(lut + 2 * bits_at<BW>(w, BW * (4 * q + 2 * i), BW)));
      asm volatile("ld.shared.u16 %0, [%1];\n" : "=r"(b) : "r"(lut + 2 * bits_at<BW>(w, BW * (4 * q + 2 * i + 1), BW)));
      pair[i] = a | (b << 16);
    }
  }
  out[0] = scaled(pair[0], norm);
  out[1] = scaled(pair[1], norm);
}

__device__ __forceinline__ void store16(uint32_t dst, const uint4& x) {
  asm volatile("st.shared.v4.u32 [%0], {%1,%2,%3,%4};\n" ::"r"(dst), "r"(x.x), "r"(x.y), "r"(x.z), "r"(x.w));
}

// Where one side's codes, norms and levels are.
struct Side {
  const uint8_t* codes;
  const uint8_t* norms;
  const uint8_t* fresh;
  long long page_bytes, tok_bytes, norm_page_bytes, norm_tok_bytes, fresh_tok_bytes;
  const uint32_t* tab;
  uint32_t lut;
  const uint32_t* levels;
  int lut_bytes;
};

__device__ __forceinline__ Side side_of(const Bf16Params& p, bool values, int kvh, uint32_t lut) {
  const Bf16Codec& c = p.codec;
  if (values) {
    return {p.v + kvh * p.v_head_bytes, c.v_norm + kvh * c.v_norm_head_bytes, c.fresh_v + kvh * c.fresh_head_bytes,
            p.v_page_bytes, p.v_tok_bytes, c.v_norm_page_bytes, c.v_norm_tok_bytes, c.fresh_tok_bytes, c.v_tab,
            lut + V_LUT_AT, c.v_lut, V_LUT_BYTES};
  }
  return {p.k + kvh * p.k_head_bytes, c.k_norm + kvh * c.k_norm_head_bytes, c.fresh_k + kvh * c.fresh_head_bytes,
          p.k_page_bytes, p.k_tok_bytes, c.k_norm_page_bytes, c.k_norm_tok_bytes, c.fresh_tok_bytes, c.k_tab,
          lut, c.k_lut, K_LUT_BYTES};
}

// The decoding threads meet. They are all of the work group unless some of its warps only multiply.
__device__ __forceinline__ void meet() {
  if constexpr (DECODES_AHEAD) bar_sync(2 * RING + 1, NTHREADS);
  else __syncthreads();
}

// A side's levels from global to shared memory, by all decoding threads. Neighbours wait at the caller's barrier.
__device__ __forceinline__ void stage_side(const uint32_t* levels, int bytes, uint32_t to, int tid) {
  for (int i = tid; i < bytes / 4; i += NTHREADS) {
    asm volatile("st.shared.u32 [%0], %1;\n" ::"r"(to + 4 * i), "r"(__ldg(levels + i)));
  }
}

// One tile of one side: where its rows are, and a thread's part of their codes.
struct Tile {
  int key0, seq_len, cached;
  // This step's own keys are not stored yet. A tile of nothing else is copied and its codes are not read. The one
  // tile of a sequence that holds both kinds is decoded whole, so that no stored row is asked about twice.
  __device__ __forceinline__ bool own(int row) const { return min(key0 + row, seq_len - 1) >= cached; }
  __device__ __forceinline__ bool all_own() const { return own(0); }  // rows ascend
};

__device__ __forceinline__ Tile tile_of(const Bf16Params& p, int b, int tile, int seq_len) {
  return {tile * TN, seq_len, p.codec.cached_len != nullptr ? p.codec.cached_len[b] : seq_len};
}

template <int BW>
struct Codes {
  uint32_t w[TILE_PASSES][BW];
  float norm[TILE_PASSES];
};

// Every load of a tile before its first decode: the passes wait for memory together.
template <int BW, bool PAGED>
__device__ __forceinline__ void fetch(const Bf16Params& p, const Side& s, const int* pages, int b, const Tile& t, int tid,
                                      Codes<BW>& c) {
  if (t.all_own()) return;
  const int part = tid % GROUPS, row0 = tid / GROUPS;
#pragma unroll
  for (int pass = 0; pass < TILE_PASSES; ++pass) {
    const int row = pass * ROWS + row0, key = min(t.key0 + row, t.seq_len - 1);
    long long page = 0, slot = key;
    if constexpr (PAGED) {
      page = __ldg(pages + (p.page_shift >= 0 ? key >> p.page_shift : key / p.page_size));
      slot = p.page_shift >= 0 ? key & p.page_mask : key % p.page_size;
    } else {
      slot += p.cu_k[b];
    }
    const uint32_t* from =
        reinterpret_cast<const uint32_t*>(s.codes + page * s.page_bytes + slot * s.tok_bytes) + part * BW;
    if constexpr (BW == 4) {
      const uint4 x = __ldg(reinterpret_cast<const uint4*>(from));
      c.w[pass][0] = x.x, c.w[pass][1] = x.y, c.w[pass][2] = x.z, c.w[pass][3] = x.w;
    } else {
#pragma unroll
      for (int i = 0; i < BW; ++i) c.w[pass][i] = __ldg(from + i);
    }
    c.norm[pass] = __uint_as_float(
        static_cast<uint32_t>(__ldg(reinterpret_cast<const uint16_t*>(
            s.norms + page * s.norm_page_bytes + slot * s.norm_tok_bytes))) << 16);
  }
}

// A thread's 64 bytes of one of the step's own rows.
__device__ __forceinline__ const uint8_t* own_row(const Bf16Params& p, const Side& s, int b, const Tile& t, int row,
                                                  int part) {
  const int key = min(t.key0 + row, t.seq_len - 1);
  return s.fresh + (long long)(key + p.codec.fresh_off[b]) * s.fresh_tok_bytes + part * 64;
}

// A tile of the step's own rows, copied asynchronously.
__device__ __forceinline__ void copy_own(const Bf16Params& p, const Side& s, int b, const Tile& t, int tid,
                                         uint32_t buf) {
  const int part = tid % GROUPS, row0 = tid / GROUPS;
#pragma unroll
  for (int pass = 0; pass < TILE_PASSES; ++pass) {
    const int row = pass * ROWS + row0;
    const uint8_t* from = own_row(p, s, b, t, row, part);
#pragma unroll
    for (int i = 0; i < 4; ++i) {
      cp_async_16(buf + row * BF_ROW + (((4 * part + i) ^ (row & 7)) << 4), from + 16 * i);
    }
  }
}

// A tile that holds stored rows, as bf16 rows into ``buf``.
template <int BW, bool PAIR>
__device__ __forceinline__ void decode_tile(const Bf16Params& p, const Side& s, int b, const Tile& t, int tid,
                                       const Codes<BW>& c, uint32_t buf) {
  if constexpr (TAKES_TURNS) {
    meet();  // the other side's tile is decoded
    stage_side(s.levels, s.lut_bytes, s.lut, tid);
    meet();
  }
  const int part = tid % GROUPS, row0 = tid / GROUPS;
#pragma unroll
  for (int pass = 0; pass < TILE_PASSES; ++pass) {
    const int row = pass * ROWS + row0;
    const uint32_t dst = buf + row * BF_ROW;
    if (t.own(row)) {
      const uint4* from = reinterpret_cast<const uint4*>(own_row(p, s, b, t, row, part));
#pragma unroll
      for (int i = 0; i < 4; ++i) store16(dst + (((4 * part + i) ^ (row & 7)) << 4), __ldg(from + i));
      continue;
    }
#pragma unroll
    for (int i = 0; i < 4; ++i) {
      uint32_t x[2], y[2];
      decode4<BW, PAIR>(c.w[pass], 2 * i, s.tab, s.lut, c.norm[pass], x);
      decode4<BW, PAIR>(c.w[pass], 2 * i + 1, s.tab, s.lut, c.norm[pass], y);
      store16(dst + (((4 * part + i) ^ (row & 7)) << 4), make_uint4(x[0], x[1], y[0], y[1]));
    }
  }
}

// The tile's bf16 rows into ``buf``. The caller's group of asynchronous copies is closed, an empty one too.
template <int BW, bool PAIR>
__device__ __forceinline__ void place(const Bf16Params& p, const Side& s, int b, const Tile& t, int tid,
                                      const Codes<BW>& c, uint32_t buf) {
  const bool own = t.all_own();
  if (own) copy_own(p, s, b, t, tid, buf);
  cp_async_commit();
  if (!own) decode_tile<BW, PAIR>(p, s, b, t, tid, c, buf);
}

template <int BW, bool PAIR, bool PAGED>
__device__ __forceinline__ void fill_side(const Bf16Params& p, const Side& s, const int* pages, int b, const Tile& t,
                                          uint32_t buf) {
  // Left unset for a tile that is copied: setting it would keep its registers alive through the copy.
  Codes<BW> c;
  fetch<BW, PAGED>(p, s, pages, b, t, threadIdx.x, c);
  place<BW, PAIR>(p, s, b, t, threadIdx.x, c, buf);
}

template <bool PAGED>
__device__ __forceinline__ void fill_tile(const Bf16Params& p, const int* pages, int b, int kvh, int tile, int seq_len,
                                          bool values, uint32_t buf, uint32_t lut) {
  const Tile t = tile_of(p, b, tile, seq_len);
  if constexpr (BF16_BW_K == BF16_BW_V && BF16_PAIR_K == BF16_PAIR_V) {
    fill_side<BF16_BW_K, BF16_PAIR_K, PAGED>(p, side_of(p, values, kvh, lut), pages, b, t, buf);
  } else if (values) {
    fill_side<BF16_BW_V, BF16_PAIR_V, PAGED>(p, side_of(p, true, kvh, lut), pages, b, t, buf);
  } else {
    fill_side<BF16_BW_K, BF16_PAIR_K, PAGED>(p, side_of(p, false, kvh, lut), pages, b, t, buf);
  }
}

// Levels that keep their place in shared memory, before the first tile.
__device__ __forceinline__ void stage(const Bf16Params& p, uint32_t lut, int tid) {
  if constexpr (LUT_BYTES > 0 && !TAKES_TURNS) {
    stage_side(p.codec.k_lut, K_LUT_BYTES, lut, tid);
    stage_side(p.codec.v_lut, V_LUT_BYTES, lut + V_LUT_AT, tid);
    meet();
  }
}

// Hand over what lies in ring buffer ``at``.
__device__ __forceinline__ void hand_over(int at) {
  __threadfence_block();
  bar_arrive(ring_full(at), LAUNCH_THREADS);
}

// Item ``item`` of the walk (K and V of each tile in turn) into the ring. ``owed``: the item before is still being
// copied. Returns whether this one is.
template <int BW, bool PAIR>
__device__ __forceinline__ bool deliver(const Bf16Params& p, const Side& s, int b, const Tile& t, int tid,
                                        const Codes<BW>& c, uint32_t ring, int item, bool owed) {
  const int at = item % RING, before = (item + RING - 1) % RING;
  if (item >= RING) bar_sync(ring_empty(at), LAUNCH_THREADS);
  if (t.all_own()) {
    place<BW, PAIR>(p, s, b, t, tid, c, ring + at * BUF_BYTES);
    if (owed) {
      cp_async_wait_1();
      hand_over(before);
    }
    return true;
  }
  if (owed) {
    cp_async_wait_all();
    hand_over(before);
  }
  place<BW, PAIR>(p, s, b, t, tid, c, ring + at * BUF_BYTES);
  cp_async_wait_all();
  hand_over(at);
  return false;
}

// The walk of the warps that only decode. An item's codes are on their way while the one before is decoded.
template <bool PAGED>
__device__ __forceinline__ void decode_ahead(const Bf16Params& p, const int* pages, int b, int kvh, int seq_len,
                                             int j_first, int n_iter, uint32_t ring, int tid) {
  const uint32_t lut = ring + SMEM_BYTES;
  stage(p, lut, tid);
  const Side ks = side_of(p, false, kvh, lut), vs = side_of(p, true, kvh, lut);
  Codes<BF16_BW_K> k;
  Codes<BF16_BW_V> v;
  fetch<BF16_BW_K, PAGED>(p, ks, pages, b, tile_of(p, b, j_first, seq_len), tid, k);
  bool owed = false;
#pragma unroll 1
  for (int step = 0; step < n_iter; ++step) {
    const Tile t = tile_of(p, b, j_first - step, seq_len);
    fetch<BF16_BW_V, PAGED>(p, vs, pages, b, t, tid, v);
    owed = deliver<BF16_BW_K, BF16_PAIR_K>(p, ks, b, t, tid, k, ring, 2 * step, owed);
    if (step + 1 < n_iter) fetch<BF16_BW_K, PAGED>(p, ks, pages, b, tile_of(p, b, j_first - step - 1, seq_len), tid, k);
    owed = deliver<BF16_BW_V, BF16_PAIR_V>(p, vs, b, t, tid, v, ring, 2 * step + 1, owed);
  }
  if (owed) {
    cp_async_wait_all();
    hand_over((2 * n_iter - 1) % RING);
  }
}

// ---- one decode for every work group that reads a key ----------------------------------------------------------------

// The keys of a step, sequence after sequence as cu_k packs them, as bf16 rows in global memory. The kernel over plain
// keys reads them there. A block has 64 keys of one KV head.
constexpr int SHARED_KEYS = 64;
constexpr int SHARED_PASSES = SHARED_KEYS / ROWS;
constexpr int SHARED_LUT_BYTES = K_LUT_BYTES + V_LUT_BYTES;  // no ring beside them: both sides at once
static_assert(ROWS * SHARED_PASSES == SHARED_KEYS, "a block is a whole number of passes");

template <int BW, bool PAIR>
__device__ __forceinline__ void decode_shared(const Bf16Params& p, const Side& s, int kvh, int part, int row0, uint8_t* to) {
  uint32_t w[SHARED_PASSES][BW];
  float norm[SHARED_PASSES];
  const uint8_t* own[SHARED_PASSES];
  bool holds[SHARED_PASSES];
  const long long first = (long long)blockIdx.x * SHARED_KEYS;
#pragma unroll
  for (int pass = 0; pass < SHARED_PASSES; ++pass) {
    const long long at = p.key_first + first + pass * ROWS + row0;
    holds[pass] = at < p.cu_k[p.num_seqs] && (p.key_count == 0 || at < p.key_first + p.key_count);
    if (!holds[pass]) continue;
    int b = 0, end = p.num_seqs;
#pragma unroll 1
    while (end - b > 1) {
      const int mid = (b + end) >> 1;
      if (p.cu_k[mid] <= at) b = mid;
      else end = mid;
    }
    const int key = static_cast<int>(at - p.cu_k[b]);
    own[pass] = nullptr;
    if (p.codec.cached_len != nullptr && key >= p.codec.cached_len[b]) {
      own[pass] = s.fresh + (long long)(key + p.codec.fresh_off[b]) * s.fresh_tok_bytes + part * 64;
      continue;
    }
    const long long page = __ldg(p.block_table + (long long)b * p.bt_row_stride +
                                 (p.page_shift >= 0 ? key >> p.page_shift : key / p.page_size));
    const long long slot = p.page_shift >= 0 ? key & p.page_mask : key % p.page_size;
    const uint32_t* from =
        reinterpret_cast<const uint32_t*>(s.codes + page * s.page_bytes + slot * s.tok_bytes) + part * BW;
#pragma unroll
    for (int i = 0; i < BW; ++i) w[pass][i] = __ldg(from + i);
    norm[pass] = __uint_as_float(static_cast<uint32_t>(__ldg(reinterpret_cast<const uint16_t*>(
                     s.norms + page * s.norm_page_bytes + slot * s.norm_tok_bytes))) << 16);
  }
#pragma unroll
  for (int pass = 0; pass < SHARED_PASSES; ++pass) {
    if (!holds[pass]) continue;
    uint4* const row = reinterpret_cast<uint4*>(
        to + ((first + pass * ROWS + row0) * p.num_kv_heads + kvh) * BF_ROW + part * 64);
#pragma unroll
    for (int i = 0; i < 4; ++i) {
      if (own[pass] != nullptr) {
        row[i] = __ldg(reinterpret_cast<const uint4*>(own[pass]) + i);
        continue;
      }
      uint32_t x[2], y[2];
      decode4<BW, PAIR>(w[pass], 2 * i, s.tab, s.lut, norm[pass], x);
      decode4<BW, PAIR>(w[pass], 2 * i + 1, s.tab, s.lut, norm[pass], y);
      row[i] = make_uint4(x[0], x[1], y[0], y[1]);
    }
  }
}

}  // namespace codec

struct CodecKvLoader : Bf16KvLoader {
  static constexpr bool FILLS_TILE = true;
};
