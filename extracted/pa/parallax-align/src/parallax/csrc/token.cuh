#pragma once
// Token and posterior heads use the unmodified learned arrays. Never
// reduce over examples; the dot and tie order are both fixed per site.
template <int OUT_DIM>
DEVICE void token_linear_impl(const U *h, const unsigned char *residue, const float *mean,
                              const float *weight, float *y, int count) {
    __shared__ float x[16][32];
    __shared__ float w[32][OUT_DIM];
    int t = threadIdx.x;
    int start = blockIdx.x * 16;
    constexpr int W_LOADS = (32 * OUT_DIM) / (4 * 128);
    if constexpr (OUT_DIM == 16) {
        int col = t % 16, r0 = t / 16;
        float a0 = 0.f, a1 = 0.f;
#pragma unroll 1
        for (int k0 = 0; k0 < 1024; k0 += 32) {
            int site = start + t / 8, c = t % 8 * 4;
            float4 q = {};
            if (site < count) {
                uint2 packed = reinterpret_cast<const uint2 *>(h)[(site * 1024 + k0 + c) / 4];
                float4 m = reinterpret_cast<const float4 *>(mean)[(int(residue[site]) * 1024 + k0 + c) / 4];
                q = make_float4(lo(packed.x) - m.x, hi(packed.x) - m.y, lo(packed.y) - m.z,
                                hi(packed.y) - m.w);
            }
            reinterpret_cast<float4 *>(&x[t / 8][c])[0] = q;
            reinterpret_cast<float4 *>(w)[t] =
                reinterpret_cast<const float4 *>(weight)[k0 * (OUT_DIM / 4) + t];
            __syncthreads();
#pragma unroll
            for (int j = 0; j < 32; ++j) {
                float b = w[j][col];
                a0 = __fmaf_rn(x[r0][j], b, a0);
                a1 = __fmaf_rn(x[r0 + 8][j], b, a1);
            }
            __syncthreads();
        }
        if (start + r0 < count)
            y[(start + r0) * 16 + col] = a0;
        if (start + r0 + 8 < count)
            y[(start + r0 + 8) * 16 + col] = a1;
    } else {
        int col = t % 64;
        float a[8] = {};
#pragma unroll 1
        for (int k0 = 0; k0 < 1024; k0 += 32) {
            int site = start + t / 8, c = t % 8 * 4;
            float4 q = {};
            if (site < count) {
                uint2 packed = reinterpret_cast<const uint2 *>(h)[(site * 1024 + k0 + c) / 4];
                float4 m = reinterpret_cast<const float4 *>(mean)[(int(residue[site]) * 1024 + k0 + c) / 4];
                q = make_float4(lo(packed.x) - m.x, hi(packed.x) - m.y, lo(packed.y) - m.z,
                                hi(packed.y) - m.w);
            }
            reinterpret_cast<float4 *>(&x[t / 8][c])[0] = q;
#pragma unroll
            for (int j = 0; j < W_LOADS; ++j) {
                int idx = j * 128 + t;
                reinterpret_cast<float4 *>(w)[idx] =
                    reinterpret_cast<const float4 *>(weight)[k0 * (OUT_DIM / 4) + idx];
            }
            __syncthreads();
            if (col < OUT_DIM) {
#pragma unroll
                for (int j = 0; j < 32; ++j) {
                    float b = w[j][col];
#pragma unroll
                    for (int i = 0; i < 8; ++i)
                        a[i] = __fmaf_rn(x[i * 2 + t / 64][j], b, a[i]);
                }
            }
            __syncthreads();
        }
        if (col < OUT_DIM) {
#pragma unroll
            for (int i = 0; i < 8; ++i) {
                int row = start + i * 2 + t / 64;
                if (row < count)
                    y[row * OUT_DIM + col] = a[i];
            }
        }
    }
}
GLOBAL void token_linear(const U *h, const unsigned char *residue, const float *mean,
                         const float *weight, float *y, int count) {
    token_linear_impl<64>(h, residue, mean, weight, y, count);
}
GLOBAL void token_linear_16(const U *h, const unsigned char *residue, const float *mean,
                            const float *weight, float *y, int count) {
    token_linear_impl<16>(h, residue, mean, weight, y, count);
}
GLOBAL void token_linear_48(const U *h, const unsigned char *residue, const float *mean,
                            const float *weight, float *y, int count) {
    token_linear_impl<48>(h, residue, mean, weight, y, count);
}
DEVICE float ascend(float x) {
#pragma unroll
    for (int q = 1; q < 32; q *= 2)
        x = __fadd_rn(x, __shfl_xor_sync(FULL, x, q));
    return x;
}
GLOBAL void normalize_token(float *z, Q *quant, int n) {
    int row = blockIdx.x * (blockDim.x / 32) + threadIdx.x / 32;
    if (row >= n)
        return;
    int i = row * 64 + threadIdx.x % 32;
    float x = z[i], y = z[i + 32];
    float length = fmaxf(1.e-8f, sqrtf(ascend(__fadd_rn(__fmul_rn(x, x), __fmul_rn(y, y)))));
    x /= length;
    y /= length;
    z[i] = x;
    z[i + 32] = y;
    if (quant) {
        quant[i] = Q(__float2int_rn(fminf(127.f, fmaxf(-127.f, isfinite(x) ? x * 127.f : 0.f))));
        quant[i + 32] = Q(__float2int_rn(fminf(127.f, fmaxf(-127.f, isfinite(y) ? y * 127.f : 0.f))));
    }
}
GLOBAL void normalize_mid16(float *z12, int n) {
    int lane = threadIdx.x % 32;
    int row = blockIdx.x * (blockDim.x / 32) + threadIdx.x / 32;
    if (row >= n)
        return;
    float v = lane < 16 ? z12[row * 16 + lane] : 0.f;
    float s = __fmul_rn(v, v);
#pragma unroll
    for (int q = 1; q < 16; q *= 2)
        s = __fadd_rn(s, __shfl_xor_sync(FULL, s, q));
    float length = fmaxf(1.e-8f, sqrtf(s));
    if (lane < 16)
        z12[row * 16 + lane] = v / length;
}
GLOBAL void window_phi(const int2 *spans, const unsigned char *aa, const float *conf,
                       float *phi_row, int count, float mu_conf_rev, float inv_denom) {
    int w = blockIdx.x;
    if (w >= count)
        return;
    int lane = threadIdx.x;
    int2 span = spans[w];
    int off = span.x, len = span.y;
    float s_cf = 0.f;
    int s_cnt = 0;
    for (int k = off + 1 + lane; k < off + len - 1; k += 32) {
        if (aa[k] < 20) {
            float c = conf[k];
            s_cf = __fadd_rn(s_cf, isfinite(c) ? c : 0.f);
            s_cnt += 1;
        }
    }
#pragma unroll
    for (int q = 16; q; q >>= 1) {
        s_cf = __fadd_rn(s_cf, __shfl_xor_sync(FULL, s_cf, q));
        s_cnt += __shfl_xor_sync(FULL, s_cnt, q);
    }
    float mc = s_cnt > 0 ? s_cf / float(s_cnt) : 0.f;
    float phi = fminf(1.f, fmaxf(0.f, (mc - mu_conf_rev) * inv_denom));
    for (int k = off + lane; k < off + len; k += 32)
        phi_row[k] = phi;
}
GLOBAL void combine_dual_token(const float *z12_u, const float *z24_raw, const float *phi_row,
                               float *z_target, Q *quant_query, int n) {
    int lane = threadIdx.x % 32;
    int row = blockIdx.x * (blockDim.x / 32) + threadIdx.x / 32;
    if (row >= n)
        return;
    float x = z24_raw[row * 48 + lane];
    float y = lane < 16 ? z24_raw[row * 48 + 32 + lane] : 0.f;
    float length = fmaxf(1.e-8f, sqrtf(ascend(__fadd_rn(__fmul_rn(x, x), __fmul_rn(y, y)))));
    x /= length;
    y /= length;
    float z12 = lane < 16 ? z12_u[row * 16 + lane] : 0.f;
    constexpr float s_fixed = 0.5f;
    constexpr float c_fixed = 0.8660254037844386f; // sqrt(0.75)
    float q0 = s_fixed * z12;
    float q1 = c_fixed * x;
    float q2 = c_fixed * y;
    if (quant_query) {
        if (lane < 16) {
            quant_query[row * 64 + lane] =
                Q(__float2int_rn(fminf(127.f, fmaxf(-127.f, isfinite(q0) ? q0 * 127.f : 0.f))));
            quant_query[row * 64 + 48 + lane] =
                Q(__float2int_rn(fminf(127.f, fmaxf(-127.f, isfinite(q2) ? q2 * 127.f : 0.f))));
        }
        quant_query[row * 64 + 16 + lane] =
            Q(__float2int_rn(fminf(127.f, fmaxf(-127.f, isfinite(q1) ? q1 * 127.f : 0.f))));
    }
    if (z_target) {
        float t0 = (s_fixed * phi_row[row]) * z12;
        if (lane < 16) {
            z_target[row * 64 + lane] = t0;
            z_target[row * 64 + 48 + lane] = q2;
        }
        z_target[row * 64 + 16 + lane] = q1;
    }
}
GLOBAL void sym_pssm_profile(const B *pssm, const float *root, const unsigned char *aa,
                             const float *aa_bg_log, const float *b62_probs, const float *b62_nats,
                             Q *dm_out, Q *dp_out, int n) {
    int lane = threadIdx.x % 32;
    int row = blockIdx.x * (blockDim.x / 32) + threadIdx.x / 32;
    if (row >= n)
        return;
    unsigned char a = aa[row];
    int idx = row * 20 + lane;
    float ps = lane < 20 ? __bfloat162float(pssm[idx]) : 0.f;
    float r3 = lane < 20 ? root[idx] : 0.f;
    bool fin = lane >= 20 || (isfinite(ps) && isfinite(r3));
    bool ok = (a < 20) && (__ballot_sync(FULL, fin) == FULL);
    if (!ok) {
        if (lane < 20) {
            dm_out[idx] = 0;
            dp_out[idx] = 0;
        }
        return;
    }
    float bg_l = lane < 20 ? aa_bg_log[lane] : 0.f;
    float lg = lane < 20 ? (ps + bg_l) : -1.e35f;
    float best = lg;
#pragma unroll
    for (int j = 16; j; j /= 2)
        best = fmaxf(best, __shfl_xor_sync(FULL, best, j));
    float p = lane < 20 ? expf(lg - best) : 0.f;
    p /= warp_sum(p);
    if (lane < 20) {
        int bidx = int(a) * 20 + lane;
        float pb = b62_probs[bidx];
        float pp = 0.5f * pb + 0.5f * p;
        float dm = (logf(fmaxf(pp, 1.e-5f)) - bg_l) - b62_nats[bidx];
        float dp = pp - pb;
        float dms = isfinite(dm) ? fminf(127.f, fmaxf(-127.f, 32.f * dm)) : 0.f;
        float dps = isfinite(dp) ? fminf(127.f, fmaxf(-127.f, 127.f * dp)) : 0.f;
        dm_out[idx] = Q(__float2int_rn(dms));
        dp_out[idx] = Q(__float2int_rn(dps));
    }
}
// The head logits are BF16 under the release autocast context. The
// posterior, logarithmic profile, and entropy use single precision.
GLOBAL void posterior(const B *in, float *root, uchar2 *label, float *confidence, const float *mat,
                      Q *profile, int n, int top_two) {
    int lane = threadIdx.x % 32, row = blockIdx.x * (blockDim.x / 32) + threadIdx.x / 32;
    if (row >= n)
        return;
    int idx = row * 20 + lane;
    float value = lane < 20 ? __bfloat162float(in[idx]) : -1.e35f;
    float best = value;
#pragma unroll
    for (int j = 16; j; j /= 2)
        best = fmaxf(best, __shfl_xor_sync(FULL, best, j));
    int first = __ffs(__ballot_sync(FULL, value == best)) - 1;
    float second = lane == first ? -1.e35f : value;
#pragma unroll
    for (int j = 16; j; j /= 2)
        second = fmaxf(second, __shfl_xor_sync(FULL, second, j));
    int next = __ffs(__ballot_sync(FULL, lane != first && value == second)) - 1;
    float p = lane < 20 ? expf(value - best) : 0.f;
    p /= warp_sum(p);
    float part = lane < 20 ? __fmul_rn(-p, logf(fmaxf(p, 1.e-9f))) : 0.f;
    part = __fadd_rn(part, __shfl_xor_sync(FULL, part, 16));
#pragma unroll
    for (int j = 1; j < 16; j *= 2)
        part = __fadd_rn(part, __shfl_xor_sync(FULL, part, j));
    float entropy = part;
    if (!lane) {
        // In a descending pair sort equal maxima emerge in reverse
        // order. A lone argmax still returns the first occurrence.
        bool swap = top_two && best == second;
        label[row] = swap ? make_uchar2(next, first) : make_uchar2(first, next);
        confidence[row] =
            fminf(1.f, fmaxf(0.f, __fsub_rn(1.f, __fmul_rn(entropy, __frcp_rn(logf(20.f))))));
    }
    if (lane < 20)
        root[idx] = sqrtf(p);
    if (profile) {
        float accum = 0.f;
#pragma unroll
        for (int j = 0; j < 20; ++j) {
            float a = __shfl_sync(FULL, p, j);
            if (lane < 20)
                accum = __fmaf_rn(a, mat[j * 20 + lane], accum);
        }
        if (lane < 20) {
            int quant = __float2int_rn(logf(fmaxf(accum, 1.e-6f)) * 16.f);
            profile[idx] = Q(quant < -127 ? -127 : (quant > 127 ? 127 : quant));
        }
    }
}
// One row per warp; transpose centres once at load. All 256 scores use
// the same FMA chain; first location wins exact ties as in the release.
template <int DIM, int G>
DEVICE void vq(const float *input, const float *table, const float *norms, unsigned char *codes,
               int n) {
    int lane = threadIdx.x % 32, row = blockIdx.x * (blockDim.x / 32) + threadIdx.x / 32,
        g = blockIdx.y;
    if (row >= n)
        return;
    float vals[8] = {};
#pragma unroll
    for (int j = 0; j < DIM; ++j) {
        float v = input[(row * G + g) * DIM + j];
#pragma unroll
        for (int k = 0; k < 8; ++k)
            vals[k] = __fmaf_rn(v, table[(g * DIM + j) * 256 + k * 32 + lane], vals[k]);
    }
    int arg = lane;
    float best = __fsub_rn(norms[g * 256 + lane], __fmul_rn(2.f, vals[0]));
#pragma unroll
    for (int k = 1; k < 8; ++k) {
        int pos = 32 * k + lane;
        float v = __fsub_rn(norms[g * 256 + pos], __fmul_rn(2.f, vals[k]));
        if (v < best) {
            best = v;
            arg = pos;
        }
    }
#pragma unroll
    for (int u = 16; u; u >>= 1) {
        float v = __shfl_xor_sync(FULL, best, u);
        int pos = __shfl_xor_sync(FULL, arg, u);
        if (v < best || (v == best && pos < arg)) {
            best = v;
            arg = pos;
        }
    }
    if (!lane)
        codes[row * G + g] = arg;
}
GLOBAL void codes_3di(const float *z, const float *cb, const float *bias, unsigned char *y, int n) {
    vq<20, 1>(z, cb, bias, y, n);
}
GLOBAL void codes_token(const float *z, const float *cb, const float *bias, unsigned char *y, int n) {
    vq<16, 4>(z, cb, bias, y, n);
}

// Variable intervals use the reduction geometry of the unpadded view.
// Input rows are [tokens,1024]. Four unrolled partials per lane; below
// two warps of positions, only one lane group participates.
GLOBAL void pool_segments(const U *x, const unsigned char *aa, const int2 *regions,
                          const float *conf, const float *base_w, float mu_rev, float inv_denom,
                          float2 *out, float *w_sums) {
    int i = blockIdx.y, col = blockIdx.x * blockDim.x + threadIdx.x;
    int2 span = regions[i];
    int n = abs(span.y);
    bool all = span.y < 0;
    float bw = (conf && base_w) ? base_w[i] : -1.f;
    bool weighted = (!all) && (bw >= 0.f);
    float a[16] = {}, b[16] = {};
    float wsum = 0.f;
    int groups = n >= 64 ? 4 : 1;
    for (int r = 0; r < n; ++r) {
        int k = span.x + r;
        if (!all && aa[k] >= 20)
            continue;
        U t = x[k * 512 + col];
        int u = r % (4 * groups);
        if (weighted) {
            float c = conf[k];
            float phi = fminf(1.f, fmaxf(0.f, ((isfinite(c) ? c : 0.f) - mu_rev) * inv_denom));
            float w = phi + bw;
            a[u] += lo(t) * w;
            b[u] += hi(t) * w;
            if (!col)
                wsum += w;
        } else {
            a[u] += lo(t);
            b[u] += hi(t);
        }
    }
    float2 result;
    if (groups == 4)
        result = make_float2(finish4(a), finish4(b));
    else
        result = make_float2(((a[0] + a[1]) + a[2]) + a[3], ((b[0] + b[1]) + b[2]) + b[3]);
    out[i * 512 + col] = result;
    if (!col && w_sums)
        w_sums[i] = weighted ? wsum : 0.f;
}
