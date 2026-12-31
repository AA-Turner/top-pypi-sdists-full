// SPDX-License-Identifier: Apache-2.0
// Head-dim-sliced exact walk of the single-token decode
// (tq_decode_mma_sliced: the tile axis's width 2 on the exact direct walk).
//
// Why. At one sequence and few KV heads a split is a handful of 16-token
// sub-tiles, and the token-parallel walk hands each sub-tile to one warp, so
// a layer costs one warp's whole chain: its Q fragments over the full head,
// the chunk tree, P.V over every dim. Here the CTA's warps share every
// sub-tile and split the HEAD DIM instead, 64 dims each (the wide body's
// arrangement, _turbo_attn_decode_mma_wide.cuh): each warp copies only its
// slice of the code rows, builds its slice's fragments straight from them
// (the exact direct walk's words: codebook entries, a scalar side's as
// their fp16 terms, and ring s8 values),
// and runs the chunk tree over its slice. The slices' partial dots meet in
// SMEM and every warp sums them in the same fixed order, error-free, so
// every warp holds the same scores and softmax state; each then runs P.V
// into its own 64 dims and writes them. No end merge runs.
//
// Precision is the exact arm's (_turbo_attn_decode_mma_exact.cuh): each
// slice's Q is scaled by its own power of two, undone exactly as its
// partial enters the exchange, and the partials sum as the top levels of one
// error-free tree, as the wide body's slices do.
//
// A fused Q rotation (TQ_FUSE_Q_ROT) is a Hadamard transform over the whole
// head: its stages inside 64 dims run in each slice's own lanes, the last
// log2(slices) through one exchange in SMEM.
//
// Latency. The codec table is loaded after the walk's first copies and the
// ring zone's first rows are resolved (page entry, ring map, tag), so those
// dependent reads run under it rather than after it.
#pragma once

template <typename Loader, typename RangePolicy>
__device__ __forceinline__ void tq_decode_mma_sliced_split(
    const TqIoDtype* __restrict__ q, int q_row_off,
    const uint8_t* __restrict__ cache, const typename Loader::LoaderTensors& lt,
    const int32_t* __restrict__ page_indices, int p_start, int page_size,
    int64_t page_stride, int64_t token_stride,
    int kv_head_idx, int num_kv_heads, int head_dim, int seq_len,
    int split_start, int split_end, bool is_null,
    bool has_sliding, int sliding_lo,
    uint8_t* smem_raw, float* codec_smem,
    float* __restrict__ partial_o, int o_off, int o_stride_head,
    float* __restrict__ partial_lse, int lse_off, int lse_stride_head,
    int q_stride_h, const float* __restrict__ q_prescale, const TqScoreMod& sm)
{
    using namespace tq_mma;
    constexpr int SD = 64;                       // dims per slice
    constexpr int kDS = tq_decode_mma_slices();  // slices = warps
    constexpr int kMB = SD / 16;                 // m blocks per slice
    constexpr int kKB = SD * K_BIT_WIDTH / 8;    // a slice's K code bytes
    constexpr int kVB = SD * V_BIT_WIDTH / 8;
    constexpr int kRowB = tq_decode_mma_slice_row_bytes();
    constexpr int kZRowB = tq_decode_mma_slice_zone_row_bytes();
    constexpr int kStageB = kSub * kRowB;
    constexpr int kRegion = tq_decode_mma_slice_region_bytes();
    constexpr int kQTerms = tq_decode_mma_qterms<Loader>();
    constexpr bool kVqK = VQ_MODE_K != 0, kVqV = VQ_MODE_V != 0;
    // The 4-bit vq2 sides read a byte a pair; any other side goes through its
    // code fields (exact_pair_words).
    constexpr bool kByteK = kVqK && K_BIT_WIDTH == 4;
    constexpr bool kByteV = kVqV && V_BIT_WIDTH == 4;
    constexpr bool kTerms = !kVqK || !kVqV;
    constexpr int kLoK = kVqK || !kLoTermSlicedK ? 0 : N_K_CENT;
    constexpr int kLoN = kLoK + (kVqV || !kLoTermV ? 0 : N_V_CENT);
    constexpr int kCodeRows = 0, kMixedRows = 1, kRingRows = 2;  // sub()'s row kinds
    // (Checked where the walk runs: the conditions are not dependent, so they
    // are evaluated in every build.)
    static_assert(!tq_decode_mma_sliced<Loader>()
                      || (kKB % 16 == 0 && kVB % 16 == 0 && kRowB % 16 == 0 && kZRowB % 16 == 0),
                  "slice rows copy as 16-byte chunks");
    static_assert(kMB <= 4, "a lane's V pairs of a slice fit one 32-bit load");
    const int tx = threadIdx.x;
    const int sl = threadIdx.y;  // slice
    const int g = tx >> 2, qd = tx & 3;
    const int tid = sl * BDX + tx;
    uint8_t* ring = smem_raw + sl * kRegion;

    // Exchange: [buffer][slice][sum | err][head][token].
    __shared__ __align__(16) float s_x[2][kDS][2][kHeads * kSStride];
    // A scalar side's table as terms (see tq_decode_mma_split's; sized
    // whatever the codec, as kDS is not dependent and so is checked in every
    // build).
    __shared__ float s_tmax[2][kDS];
    __shared__ bool s_tone[2][kDS];
    __shared__ uint16_t s_lo[kTerms && kLoN > 0 ? kLoN : 1];
    // The first zone sub-tile's rows as resolved in the prologue (each warp
    // its own copy: the warps' rows are the same, their copies their own).
    __shared__ long long s_zslot[kDS][kSub];
    __shared__ int s_zsrc[kDS][kSub];   // candidate ring row, -1: codes, -2: none
    __shared__ int s_zabs[kDS][kSub];   // physical slot
    __shared__ int s_zkind[kDS][kSub];  // 0: no row, 1: ring row, 2: codes

    if (is_null) {
        if (sl == 0)
            for (int h = tx; h < BDY; h += BDX) {
                partial_lse[lse_off + h * lse_stride_head + 0] = -1e30f;
                partial_lse[lse_off + h * lse_stride_head + 1] = 0.0f;
            }
        return;
    }

    // The ring's zone of this split, from the loader alone (see
    // TkvDecodeLoader::ring_zone); the zone pass takes its whole leading
    // sub-tile.
#if TQ_RING
    const TkvDecodeLoader::RingZone rz =
        TkvDecodeLoader::ring_zone<TILE_TOKENS>(lt, seq_len, split_start, split_end);
    const int zone_top = rz.lo + rz.n;
    const int zone_base = rz.n > 0 ? max(split_start, rz.lo / kSub * kSub) : rz.lo;
    const int zone_win = rz.win;
#else
    const int zone_top = split_end, zone_base = split_end, zone_win = split_end;
    (void)seq_len; (void)num_kv_heads; (void)head_dim;
#endif
    const int walk_lo = split_start, walk_hi = zone_base;

    auto live_bits = [&](int t0, int lo, int hi) -> unsigned {
        unsigned m = 0u;
        #pragma unroll
        for (int r = 0; r < kSub; ++r) {
            const int t = t0 + r;
            bool in = (t >= lo) && (t < hi);
            if constexpr (RangePolicy::needs_window_mask) {
                if (has_sliding && t < sliding_lo) in = false;
            }
            if (in) m |= 1u << r;
        }
        return m;
    };
    // One token's slice of its code row (K codes, V codes, both norm words)
    // into `dst`, two lanes to a row.
    auto issue_codes = [&](uint8_t* dst, int64_t slot, int entry, int part) {
        const uint8_t* base = cache + slot;
        const uint8_t* kp = base + lt.k_packed_off + kv_head_idx * lt.k_packed_dim + sl * kKB;
        const uint8_t* vp = base + lt.v_packed_off + kv_head_idx * lt.v_packed_dim + sl * kVB;
        constexpr int KC = kKB / 16, VC = kVB / 16;
        #pragma unroll
        for (int i = part; i < KC + VC + 2; i += 2) {
            if (i < KC)
                cp_async16(dst + i * 16, kp + i * 16);
            else if (i < KC + VC)
                cp_async16(dst + i * 16, vp + (i - KC) * 16);
            else
                cp_async4(dst + (KC + VC) * 16 + (i - KC - VC) * 4,
                          base + (i == KC + VC ? lt.k_norm_off : lt.v_norm_off)
                              - entry * lt.norm_pull + (kv_head_idx & ~1) * 2);
        }
    };
    auto issue = [&](int t0, int stage_i) {
        const int r = tx >> 1;
        const int t = t0 + r;
        if (t < walk_lo || t >= walk_hi) return;
        int pidx, entry;
        tq_compute_page_entry(t, p_start, page_size, page_indices, pidx, entry);
        issue_codes(ring + stage_i * kStageB + r * kRowB,
                    (int64_t)tq_slot_offset(pidx, page_stride, entry, token_stride), entry, tx & 1);
    };

#if TQ_RING
    // Row t's candidate source: -2 outside the zone, -1 codes only (below the
    // window, or no ring row maps its slot), else the ring row its slot maps
    // to, which holds it only if that row's tag names the slot. `slot` is its
    // byte offset, `s_abs` its physical slot.
    auto zone_candidate = [&](int t, long long& slot, int& s_abs) -> int {
        if (t < zone_base || t >= zone_top) return -2;
        int pidx, entry;
        tq_compute_page_entry(t, p_start, page_size, page_indices, pidx, entry);
        slot = (long long)tq_slot_offset(pidx, page_stride, entry, token_stride);
        s_abs = pidx * page_size + entry;
        return t >= zone_win ? TkvDecodeLoader::ring_row(lt, s_abs) : -1;
    };
    // A zone sub-tile's copies: every row's codes, and where a ring row maps
    // its slot, that ring row's slice too (K s8, V s8, both scales), issued
    // before its tag is checked so the check runs under the copies.
    auto zone_issue = [&](int t0, bool pre) {
        const int r = tx >> 1, part = tx & 1;
        long long slot = 0;
        int s_abs = 0;
        int cand;
        if (pre) {
            cand = s_zsrc[sl][r];
            slot = s_zslot[sl][r];
            s_abs = s_zabs[sl][r];
        } else {
            cand = zone_candidate(t0 + r, slot, s_abs);
        }
        int kind = 0;
        if (cand != -2) {
            kind = 2;
            issue_codes(ring + kSub * kZRowB + r * kRowB, slot, s_abs % page_size, part);
            if (cand >= 0) {
                uint8_t* dst = ring + r * kZRowB;
                const int64_t rk = (int64_t)cand * num_kv_heads + kv_head_idx;
                const int64_t rv = ((int64_t)lt.ring_entries + cand) * num_kv_heads + kv_head_idx;
                constexpr int kC = SD / 16;
                #pragma unroll
                for (int i = part; i < 2 * kC + 2; i += 2) {
                    if (i < kC)
                        cp_async16(dst + i * 16, lt.ring_q + rk * head_dim + sl * SD + i * 16);
                    else if (i < 2 * kC)
                        cp_async16(dst + i * 16, lt.ring_q + rv * head_dim + sl * SD + (i - kC) * 16);
                    else
                        cp_async4(dst + 2 * SD + (i - 2 * kC) * 4,
                                  lt.ring_s + (i == 2 * kC ? rk : rv));
                }
                if (__ldg(lt.ring_tag + cand) == s_abs + 1) kind = 1;
            }
        }
        if (part == 0) s_zkind[sl][r] = kind;
    };
#endif

    // ── Prologue. The loads that depend on nothing (the codebooks, this
    // slice's Q) are issued first, into registers; then the dependent chains
    // (the walk's first page entries and copies, the zone's first rows: page
    // entry, ring map, tag) run under them; only then are the codebooks
    // stored and Q's fragments built. (A cp.async is a compiler barrier, so
    // loads written after one are not hoisted ahead of it.)
    constexpr int kThreads = kDS * BDX;
    constexpr int kKQuads = kVqK ? N_K_CENT / 2 : 0;  // float4s: two vq2 entries each
    constexpr int kQuads = kKQuads + (kVqV ? N_V_CENT / 2 : 0);
    constexpr int kPer = (kQuads + kThreads - 1) / kThreads;
    float4 cbuf[kPer > 0 ? kPer : 1];
    #pragma unroll
    for (int j = 0; j < kPer; ++j) {
        const int f = tid + j * kThreads;
        if (f < kQuads)
            cbuf[j] = f < kKQuads ? reinterpret_cast<const float4*>(lt.k_centroids)[f]
                                  : reinterpret_cast<const float4*>(lt.v_centroids)[f - kKQuads];
    }
    constexpr int kTK = kVqK ? 1 : (N_K_CENT + kThreads - 1) / kThreads;
    constexpr int kTV = kVqV ? 1 : (N_V_CENT + kThreads - 1) / kThreads;
    float tk[kTK], tv[kTV];
    #pragma unroll
    for (int j = 0; j < kTK; ++j)
        tk[j] = !kVqK && tid + j * kThreads < N_K_CENT ? __ldg(lt.k_centroids + tid + j * kThreads)
                                                       : 0.0f;
    #pragma unroll
    for (int j = 0; j < kTV; ++j)
        tv[j] = !kVqV && tid + j * kThreads < N_V_CENT ? __ldg(lt.v_centroids + tid + j * kThreads)
                                                       : 0.0f;
#if TQ_FUSE_Q_ROT
    float2 pre[SD / 8];
    #pragma unroll
    for (int c = 0; c < SD / 8; ++c)
        pre[c] = *reinterpret_cast<const float2*>(q_prescale + sl * SD + 8 * c + 2 * qd);
#else
    (void)q_prescale;
#endif
    float2 qx[SD / 8];
    {
        const int h = g;
        const TqIoDtype* q_row = q + q_row_off + h * q_stride_h + sl * SD;
        #pragma unroll
        for (int c = 0; c < SD / 8; ++c) {
            const int d = sl * SD + 8 * c + 2 * qd;
            if (h >= BDY) {
                qx[c] = make_float2(0.0f, 0.0f);
            } else if constexpr (LOGICAL_HEAD_DIM == HEAD_DIM_V || TQ_FUSE_OSCAR_Q) {
                struct alignas(4) Pair { TqIoDtype x, y; };
                const Pair pr = *reinterpret_cast<const Pair*>(q_row + 8 * c + 2 * qd);
                qx[c] = make_float2(tq_elem2float(pr.x), tq_elem2float(pr.y));
            } else {
                qx[c] = make_float2(
                    d < LOGICAL_HEAD_DIM ? tq_elem2float(q_row[8 * c + 2 * qd]) : 0.0f,
                    d + 1 < LOGICAL_HEAD_DIM ? tq_elem2float(q_row[8 * c + 2 * qd + 1]) : 0.0f);
            }
        }
    }
    const int first = walk_lo / kSub * kSub;
    if (first < walk_hi) issue(first, 0);
    cp_async_commit();
#if TQ_RING
    const int zfirst = zone_base / kSub * kSub;
    const bool zone_pre_issued = first >= walk_hi && zfirst < zone_top;
    {
        const int r = tx >> 1;
        long long slz = 0;
        int sabs = 0;
        const int src = zone_candidate(zfirst + r, slz, sabs);
        if ((tx & 1) == 0) {
            s_zsrc[sl][r] = src;
            s_zslot[sl][r] = slz;
            s_zabs[sl][r] = sabs;
        }
        __syncwarp();
        // A split with no walk sub-tile has an idle ring: its zone copies
        // go out now.
        if (zone_pre_issued) {
            zone_issue(zfirst, true);
            cp_async_commit();
        }
    }
#endif
    // The codebooks into SMEM as fp16 pairs (load_codec_smem's values).
    {
        __half2* dst = reinterpret_cast<__half2*>(codec_smem);
        #pragma unroll
        for (int j = 0; j < kPer; ++j) {
            const int f = tid + j * kThreads;
            if (f < kQuads) {
                const int e = f < kKQuads ? 2 * f : N_K_CENT + 2 * (f - kKQuads);
                dst[e] = __floats2half2_rn(cbuf[j].x, cbuf[j].y);
                dst[e + 1] = __floats2half2_rn(cbuf[j].z, cbuf[j].w);
            }
        }
    }
#if TQ_FUSE_Q_ROT
    // The rotation's stages over dim bits 0 (this lane's pair), 1-2 (the
    // quad) and 3-5 (the chunk).
    #pragma unroll
    for (int c = 0; c < SD / 8; ++c) {
        const float x = qx[c].x * pre[c].x, y = qx[c].y * pre[c].y;
        qx[c] = make_float2(x + y, x - y);
        #pragma unroll
        for (int po = 1; po < 4; po <<= 1) {
            const float px = __shfl_xor_sync(kFull, qx[c].x, po);
            const float py = __shfl_xor_sync(kFull, qx[c].y, po);
            qx[c] = (qd & po) ? make_float2(px - qx[c].x, py - qx[c].y)
                              : make_float2(qx[c].x + px, qx[c].y + py);
        }
    }
    #pragma unroll
    for (int half = 1; half < SD / 8; half <<= 1) {
        #pragma unroll
        for (int c = 0; c < SD / 8; ++c) {
            if (c & half) continue;
            const float2 a = qx[c], b = qx[c + half];
            qx[c] = make_float2(a.x + b.x, a.y + b.y);
            qx[c + half] = make_float2(a.x - b.x, a.y - b.y);
        }
    }
    // The slice bits, through the score exchange's bytes (idle until the
    // prologue's last barrier).
    float2* s_qx = reinterpret_cast<float2*>(&s_x[0][0][0][0]);
    static_assert(sizeof(s_x) >= kDS * (SD / 8) * BDX * sizeof(float2), "Q exchange fits s_x");
    if constexpr (kDS > 1) {
        #pragma unroll
        for (int c = 0; c < SD / 8; ++c) s_qx[(sl * (SD / 8) + c) * BDX + tx] = qx[c];
    }
#endif
    float k_tsc = 1.0f, v_tsc = 1.0f;
    if constexpr (!kVqK) s_tmax[0][sl] = exact_warp_max(tk);
    if constexpr (!kVqV) s_tmax[1][sl] = exact_warp_max(tv);
    if constexpr (kTerms || (TQ_FUSE_Q_ROT && kDS > 1)) __syncthreads();
    if constexpr (!kVqK) {
        k_tsc = exact_scale_of<kDS>(s_tmax[0]);
        s_tone[0][sl] = exact_term_store<kLoTermSlicedK>(tk, codec_smem, s_lo, N_K_CENT, k_tsc,
                                                        tid, kThreads);
    }
    if constexpr (!kVqV) {
        v_tsc = exact_scale_of<kDS>(s_tmax[1]);
        s_tone[1][sl] = exact_term_store<kLoTermV>(tv, codec_smem + N_K_CENT, s_lo + kLoK, N_V_CENT,
                                                 v_tsc, tid, kThreads);
    }
#if TQ_FUSE_Q_ROT
    {
        static_assert(!tq_decode_mma_sliced<Loader>() || (kDS & (kDS - 1)) == 0,
                      "the rotation's slices are a power of two");
        const float inv_sqrt_d = rsqrtf((float)HEAD_DIM_V);
        #pragma unroll
        for (int c = 0; c < SD / 8; ++c) {
            if constexpr (kDS > 1) {
                float2 t[kDS];
                #pragma unroll
                for (int k = 0; k < kDS; ++k) t[k] = s_qx[(k * (SD / 8) + c) * BDX + tx];
                // Output slice sl alone: each stage halves the operands.
                #pragma unroll
                for (int n = kDS / 2, bit = 1; n > 0; n >>= 1, bit <<= 1) {
                    const float sg = (sl & bit) ? -1.0f : 1.0f;
                    #pragma unroll
                    for (int k = 0; k < n; ++k)
                        t[k] = make_float2(fmaf(sg, t[2 * k + 1].x, t[2 * k].x),
                                           fmaf(sg, t[2 * k + 1].y, t[2 * k].y));
                }
                qx[c] = t[0];
            }
            qx[c].x *= inv_sqrt_d;
            qx[c].y *= inv_sqrt_d;
        }
    }
#endif
    // Q: this slice's fragments (one exact term of a 16-bit Q, three of a
    // rotated one), scaled by the slice's own power of two.
    uint32_t qf[kQTerms * SD / 8];
    float qu_a, qu_b;
    {
        const float qu = build_q_frags_from<SD, kQTerms, __half>(
            [&](int c) -> float2 { return qx[c]; }, [&](int i, uint32_t word) { qf[i] = word; });
        // The chunk tree leaves S^T: this lane's partials belong to heads
        // 2qd and 2qd + 1, whose unscales live on lanes 8 qd and 8 qd + 4.
        qu_a = __shfl_sync(kFull, qu, 8 * qd);
        qu_b = __shfl_sync(kFull, qu, 8 * qd + 4);
    }
    __syncthreads();
    bool k_one = true, v_one = true;
    if constexpr (kTerms) {
        #pragma unroll
        for (int k = 0; k < kDS; ++k) {
            if constexpr (!kVqK) k_one = k_one && s_tone[0][k];
            if constexpr (!kVqV) v_one = v_one && s_tone[1][k];
        }
    }

    const __half2* ck = reinterpret_cast<const __half2*>(codec_smem);
    const __half2* cv = reinterpret_cast<const __half2*>(codec_smem + N_K_CENT);
    // Two s8 values (the low 16 bits of u16) as an fp16 pair, exactly:
    // v + 128 is the mantissa of fp16 1024 + (v + 128), less 1152.
    auto s8_word = [](uint32_t u16) -> uint32_t {
        const uint32_t bits = __byte_perm(u16 ^ 0x8080u, 0x64646464u, 0x4140);
        const __half2 h = __hsub2(*reinterpret_cast<const __half2*>(&bits),
                                  __float2half2_rn(1152.0f));
        return h2_bits(h);
    };

    // Online softmax state of head g (the same in every warp) and O^T of this
    // slice for heads 2qd, 2qd + 1 in the pair layout (see the output).
    float o[kMB][4];
    #pragma unroll
    for (int mb = 0; mb < kMB; ++mb) o[mb][0] = o[mb][1] = o[mb][2] = o[mb][3] = 0.0f;
    float m_run = -1e30f, d_run = 0.0f;
    int xb = 0;

    // One sub-tile, every warp together. kind_of(r): 0 no row, 1 a ring row,
    // 2 a code row; row_of(r): its bytes. `rows` (an int constant) says which
    // kinds can occur: kCodeRows (the codec walk), kMixedRows (the zone), or
    // kRingRows (a zone sub-tile with no code row, which so skips decoding
    // codes: the same fragments, without the codebook lookups).
    auto sub = [&](unsigned live, int t0, auto rows, auto&& kind_of, auto&& row_of) {
        constexpr int kRows = decltype(rows)::value;
        constexpr bool kCodes = kRows != kRingRows;
        constexpr bool kMixed = kRows != kCodeRows;
        const uint8_t* ka = row_of(g);
        const uint8_t* kb = row_of(g + 8);
        const int kda = kind_of(g), kdb = kind_of(g + 8);
        const int sh = 8 * qd;
        // Chunk group j: pair 16 j + 4 x + qd of the slice for each x.
        auto k_group = [&](const uint8_t* row, int kind, int j, uint32_t (&wd)[4]) {
            const uint4 wc = kCodes && kind == 2 ? *reinterpret_cast<const uint4*>(row + 16 * j)
                                                 : make_uint4(0u, 0u, 0u, 0u);
            const uint32_t xc[4] = {wc.x, wc.y, wc.z, wc.w};
            #pragma unroll
            for (int x = 0; x < 4; ++x)
                wd[x] = kCodes && kind == 2 ? h2_bits(ck[(xc[x] >> sh) & 0xFFu]) : 0u;
            if constexpr (kMixed) {
                if (kind == 1) {
                    const uint4 r0 = *reinterpret_cast<const uint4*>(row + 32 * j);
                    const uint4 r1 = *reinterpret_cast<const uint4*>(row + 32 * j + 16);
                    const uint32_t xr[8] = {r0.x, r0.y, r0.z, r0.w, r1.x, r1.y, r1.z, r1.w};
                    #pragma unroll
                    for (int x = 0; x < 4; ++x)
                        wd[x] = s8_word(((qd >> 1) ? xr[2 * x + 1] : xr[2 * x]) >> (16 * (qd & 1)));
                }
            }
        };
        // The same of a K of any other width (tq_decode_mma_split's
        // k_group_terms): fields of the j-th 4 BW code bytes.
        uint32_t k_low[2][4][2];  // the group's mid and lo words
        auto k_group_terms = [&](const uint8_t* row, int kind, int j, int side,
                                 uint32_t (&wd)[4]) {
            constexpr int BW = K_BIT_WIDTH;
            constexpr int kAl = (4 * BW) % 16 == 0 ? 16 : ((4 * BW) % 8 == 0 ? 8 : 4);
            #pragma unroll
            for (int x = 0; x < 4; ++x) wd[x] = k_low[0][x][side] = k_low[1][x][side] = 0u;
            if constexpr (kMixed) {
                if (kind == 1) {
                    const uint32_t* at = reinterpret_cast<const uint32_t*>(row + 32 * j);
                    #pragma unroll
                    for (int x = 0; x < 4; ++x)
                        wd[x] = s8_word(at[2 * x + (qd >> 1)] >> (16 * (qd & 1)));
                    return;
                }
            }
            if constexpr (kCodes) {
                uint32_t xc[BW];
                lds_words<BW, kAl>(xc, row + 4 * BW * j);
                #pragma unroll
                for (int x = 0; x < 4; ++x) {
                    const int lo = 8 * BW * x;
                    uint32_t t[3];
                    exact_pair_words<BW, kVqK, kLoTermSlicedK>(
                        field_at<2 * BW>(xc, lo + 2 * BW * qd, lo, lo + 6 * BW), codec_smem, s_lo,
                        k_one, t);
                    wd[x] = t[0];
                    k_low[0][x][side] = t[1];
                    k_low[1][x][side] = t[2];
                }
            }
        };
        auto af = [&](int j, uint32_t (&a)[4][2]) {
            uint32_t wa[4], wb[4];
            if constexpr (kByteK) {
                k_group(ka, kda, j, wa);
                k_group(kb, kdb, j, wb);
            } else {
                k_group_terms(ka, kda, j, 0, wa);
                k_group_terms(kb, kdb, j, 1, wb);
            }
            #pragma unroll
            for (int x = 0; x < 4; ++x) {
                a[x][0] = wa[x];
                a[x][1] = wb[x];
            }
        };
        float sum[4], err[4];
        auto q_of = [&](int i) { return qf[i]; };
        if constexpr (kVqK || !kCodes) {
            score_tree_a<SD, kQTerms, __half>(af, q_of, sum, err);
        } else {
            // K's lower terms, as tq_decode_mma_split's exact direct walk
            // takes them.
            auto low = [&](int j, float (&res)[4]) {
                if (k_one) return;
                #pragma unroll
                for (int h = 0; h < 2; ++h) {
                    const int c = 4 * j + 2 * h;
                    const uint32_t(&m0)[2] = k_low[0][2 * h];
                    const uint32_t(&m1)[2] = k_low[0][2 * h + 1];
                    mma_t<__half>(res, m0[0], m0[1], m1[0], m1[1], qf[c], qf[c + 1]);
                    if constexpr (kLoTermSlicedK) {
                        const uint32_t(&l0)[2] = k_low[1][2 * h];
                        const uint32_t(&l1)[2] = k_low[1][2 * h + 1];
                        if constexpr (kQTerms == 3)
                            mma_t<__half>(res, m0[0], m0[1], m1[0], m1[1], qf[SD / 8 + c],
                                          qf[SD / 8 + c + 1]);
                        mma_t<__half>(res, l0[0], l0[1], l1[0], l1[1], qf[c], qf[c + 1]);
                    }
                }
            };
            score_tree_a<SD, kQTerms, __half>(af, q_of, sum, err, low);
        }
        // The exchange: every warp sums the slices' partials the same way.
        float* xs = &s_x[xb][sl][0][0];
        float* xe = &s_x[xb][sl][1][0];
        #pragma unroll
        for (int i = 0; i < 4; ++i) {
            const int at = (2 * qd + (i & 1)) * kSStride + g + (i >> 1) * 8;
            const float qu = (i & 1) ? qu_b : qu_a;
            xs[at] = sum[i] * qu;
            xe[at] = err[i] * qu;
        }
        __syncthreads();
        float ps[kDS][4], pe[4] = {0.0f, 0.0f, 0.0f, 0.0f};
        #pragma unroll
        for (int k = 0; k < kDS; ++k) {
            const float* rs = &s_x[xb][k][0][g * kSStride];
            const float* re = &s_x[xb][k][1][g * kSStride];
            const float2 a0 = *reinterpret_cast<const float2*>(rs + 2 * qd);
            const float2 a1 = *reinterpret_cast<const float2*>(rs + 2 * qd + 8);
            const float2 e0 = *reinterpret_cast<const float2*>(re + 2 * qd);
            const float2 e1 = *reinterpret_cast<const float2*>(re + 2 * qd + 8);
            ps[k][0] = a0.x; ps[k][1] = a0.y; ps[k][2] = a1.x; ps[k][3] = a1.y;
            pe[0] = __fadd_rn(pe[0], e0.x);
            pe[1] = __fadd_rn(pe[1], e0.y);
            pe[2] = __fadd_rn(pe[2], e1.x);
            pe[3] = __fadd_rn(pe[3], e1.y);
        }
        #pragma unroll
        for (int span = 1; span < kDS; span *= 2) {
            #pragma unroll
            for (int k = 0; k + span < kDS; k += 2 * span) {
                #pragma unroll
                for (int i = 0; i < 4; ++i) {
                    float e;
                    ps[k][i] = two_sum(ps[k][i], ps[k + span][i], e);
                    pe[i] = __fadd_rn(pe[i], e);
                }
            }
        }
        xb ^= 1;
        // This lane's four tokens (2qd + (i & 1) + 8 (i >> 1)): factors.
        float sc[4], fk[4], fv[4];
        #pragma unroll
        for (int i = 0; i < 4; ++i) {
            const int r = 2 * qd + (i & 1) + 8 * (i >> 1);
            const int kind = ((live >> r) & 1u) ? kind_of(r) : 0;
            const uint8_t* row = row_of(r);
            fk[i] = fv[i] = 0.0f;
            if (kMixed && kind == 1) {
                fk[i] = *reinterpret_cast<const float*>(row + 2 * SD);
                fv[i] = *reinterpret_cast<const float*>(row + 2 * SD + 4);
            } else if (kCodes && kind == 2) {
                const int hs = (kv_head_idx & 1) * 16;
                const uint32_t wk = *reinterpret_cast<const uint32_t*>(row + kKB + kVB);
                const uint32_t wv = *reinterpret_cast<const uint32_t*>(row + kKB + kVB + 4);
                const uint16_t bk = (uint16_t)(wk >> hs), bv = (uint16_t)(wv >> hs);
                fk[i] = __bfloat162float(*reinterpret_cast<const __nv_bfloat16*>(&bk));
                fv[i] = __bfloat162float(*reinterpret_cast<const __nv_bfloat16*>(&bv));
                // A scalar table's scale (a power of two) comes back out.
                if constexpr (!kVqK) fk[i] *= 1.0f / k_tsc;
                if constexpr (!kVqV) fv[i] *= 1.0f / v_tsc;
            }
            sc[i] = __fadd_rn(ps[0][i], pe[i]) * fk[i];
        }
        score_mod4(sc, sm, kv_head_idx * BDY + g, g < BDY, t0);
        const float up = exact_v_normalise(fv);
        const PFrag3 pf = softmax_tile3<__half>(sc, live, m_run, d_run, fv);
        // V: this lane's pairs of the slice are g kMB + mb (the pair layout).
        constexpr int kVW = (kMB * 2 * V_BIT_WIDTH + 31) / 32;
        uint32_t vc[4][kVW];
        uint32_t vk = 0u;
        #pragma unroll
        for (int k = 0; k < 4; ++k) {
            const int r = 2 * qd + (k & 1) + (k >> 1) * 8;
            const int kind = kind_of(r);
            vk |= (uint32_t)kind << (2 * k);
            #pragma unroll
            for (int i = 0; i < kVW; ++i) vc[k][i] = 0u;
            if constexpr (kByteV) {
                if (kCodes && kind == 2)
                    vc[k][0] = *reinterpret_cast<const uint32_t*>(row_of(r) + kKB + g * kMB);
            } else if constexpr (kCodes) {
                exact_run_words<V_BIT_WIDTH, kMB>(row_of(r) + kKB, g, vc[k]);
            }
        }
        // The four tokens' pairs of m block mb, term by term.
        auto vf_terms = [&](int mb, uint32_t (&r)[3][4]) {
            uint32_t p[4][3];
            #pragma unroll
            for (int k = 0; k < 4; ++k) {
                p[k][0] = p[k][1] = p[k][2] = 0u;
                if (kMixed && ((vk >> (2 * k)) & 3u) == 1u) {
                    p[k][0] = s8_word(*reinterpret_cast<const uint16_t*>(
                        row_of(2 * qd + (k & 1) + (k >> 1) * 8) + SD + 2 * (g * kMB + mb)));
                } else if constexpr (kCodes) {
                    const int at = mb * 2 * V_BIT_WIDTH;
                    exact_pair_words<V_BIT_WIDTH, kVqV, kLoTermV>(
                        field_at<2 * V_BIT_WIDTH>(vc[k], at, at, at), codec_smem + N_K_CENT,
                        s_lo + kLoK, v_one, p[k]);
                }
            }
            #pragma unroll
            for (int n = 0; n < 3; ++n) {
                r[n][0] = __byte_perm(p[0][n], p[1][n], 0x5410);
                r[n][1] = __byte_perm(p[0][n], p[1][n], 0x7632);
                r[n][2] = __byte_perm(p[2][n], p[3][n], 0x5410);
                r[n][3] = __byte_perm(p[2][n], p[3][n], 0x7632);
            }
        };
        auto vf = [&](int mb, uint32_t (&r)[4]) {
            __half2 p[4];
            #pragma unroll
            for (int k = 0; k < 4; ++k) {
                const uint32_t kind = (vk >> (2 * k)) & 3u;
                uint32_t wd = kCodes && kind == 2u ? h2_bits(cv[(vc[k][0] >> (8 * mb)) & 0xFFu]) : 0u;
                if constexpr (kMixed) {
                    if (kind == 1u)
                        wd = s8_word(*reinterpret_cast<const uint16_t*>(
                            row_of(2 * qd + (k & 1) + (k >> 1) * 8) + SD + 2 * (g * kMB + mb)));
                }
                p[k] = *reinterpret_cast<const __half2*>(&wd);
            }
            r[0] = h2_bits(__lows2half2(p[0], p[1]));
            r[1] = h2_bits(__highs2half2(p[0], p[1]));
            r[2] = h2_bits(__lows2half2(p[2], p[3]));
            r[3] = h2_bits(__highs2half2(p[2], p[3]));
        };
        if constexpr (kByteV)
            exact_accumulate_pv3_a<SD>(vf, pf, up, o);
        else
            exact_accumulate_pv33_a<SD>(vf_terms, pf, up, kVqV || !kCodes || v_one, o);
    };

    // ── Walk: every sub-tile of the split, all warps on each.
    {
        int n = 0;
        for (int t0 = first; t0 < walk_hi; t0 += kSub, ++n) {
            if (t0 + kSub < walk_hi) issue(t0 + kSub, (n + 1) % kStages);
            cp_async_commit();
            cp_async_wait<kStages - 1>();
            __syncwarp();
            const unsigned live = live_bits(t0, walk_lo, walk_hi);
            if (live) {
                const uint8_t* st = ring + (n % kStages) * kStageB;
                sub(live, t0, std::integral_constant<int, kCodeRows>{},
                    [&](int r) { return (t0 + r >= walk_lo && t0 + r < walk_hi) ? 2 : 0; },
                    [&](int r) { return st + r * kRowB; });
            }
            // The ring slot this sub-tile used is refilled next iteration.
            __syncwarp();
        }
        cp_async_wait<0>();
    }

#if TQ_RING
    // ── The zone: its sub-tiles through the ring, ring rows and codes.
    #pragma unroll 1
    for (int t0 = zfirst; t0 < zone_top; t0 += kSub) {
        const unsigned live = live_bits(t0, zone_base, zone_top);
        if (!live) continue;
        __syncwarp();
        if (t0 != zfirst || !zone_pre_issued) {
            zone_issue(t0, t0 == zfirst);
            cp_async_commit();
        }
        cp_async_wait<0>();
        __syncwarp();
        auto kind_of = [&](int r) { return s_zkind[sl][r]; };
        auto row_of = [&](int r) {
            return (const uint8_t*)(s_zkind[sl][r] == 1 ? ring + r * kZRowB
                                                        : ring + kSub * kZRowB + r * kRowB);
        };
        // Every warp resolved the same rows, so every warp takes the same arm.
        if (__all_sync(kFull, s_zkind[sl][tx & (kSub - 1)] != 2))
            sub(live, t0, std::integral_constant<int, kRingRows>{}, kind_of, row_of);
        else
            sub(live, t0, std::integral_constant<int, kMixedRows>{}, kind_of, row_of);
    }
#endif

    // ── Output: this slice's dims of every head; the state is every warp's.
    d_run = quad_sum(d_run);
    #pragma unroll
    for (int mb = 0; mb < kMB; ++mb) {
        #pragma unroll
        for (int i = 0; i < 4; ++i) {
            const int r = g + (i >> 1) * 8;
            const int dim = sl * SD + 2 * ((r & 7) * kMB + mb) + (r >> 3);
            const int h = 2 * qd + (i & 1);
            if (h < BDY)
                partial_o[o_off + h * o_stride_head + (dim % VEC_SIZE) * BDX + dim / VEC_SIZE] =
                    o[mb][i] * kPUnscale;
        }
    }
    if (sl == 0 && qd == 0 && g < BDY) {
        partial_lse[lse_off + g * lse_stride_head + 0] = m_run;
        partial_lse[lse_off + g * lse_stride_head + 1] = d_run;
    }
}
