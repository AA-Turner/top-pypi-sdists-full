#pragma once
// The resident profile uses exactly the same 20 logits, substitution
// tables and four 16-code residual books as the explicit reference.
// Ascending lane reduction of the two strided partials of a length-20
// binary32 sum. The sixteen-term product book uses the same tree.
GLOBAL void book_norm(const float *centers, float *out, int width) {
    int v = blockIdx.x * 8 + threadIdx.x / 16, l = threadIdx.x & 15;
    const float *b = centers + v * width;
    float x = __fmul_rn(b[l], b[l]);
    if (l + 16 < width)
        x = __fadd_rn(x, __fmul_rn(b[l + 16], b[l + 16]));
#pragma unroll
    for (int q = 1; q < 16; q *= 2)
        x = __fadd_rn(x, __shfl_xor_sync(FULL, x, q));
    if (!l)
        out[v] = x;
}
GLOBAL void residual_codes(const B *aa_scores, const unsigned char *aa, const float *background,
                           const float *prior, const float *b62, const float *book, const float *norms,
                           unsigned short *out, int n) {
    int lane = threadIdx.x % 32, i = blockIdx.x * (blockDim.x / 32) + threadIdx.x / 32;
    if (i >= n)
        return;
    int a = aa[i];
    if (a >= 20)
        a = 19;
    float bg = lane < 20 ? background[lane] : 0.f;
    float x = lane < 20 ? __fadd_rn(__bfloat162float(aa_scores[i * 20 + lane]), bg) : -1.e35f;
    float peak = x;
#pragma unroll
    for (int s = 16; s; s /= 2)
        peak = fmaxf(peak, __shfl_xor_sync(FULL, peak, s));
    float p = expf(x - peak);
    p = __fdiv_rn(p, warp_sum(p));
    float residual = 0.f;
    if (lane < 20) {
        float both = __fadd_rn(__fmul_rn(.5f, prior[a * 20 + lane]), __fmul_rn(.5f, p));
        residual = __fsub_rn(__fsub_rn(logf(fmaxf(both, 1.e-5f)), bg), b62[a * 20 + lane]);
    }
    unsigned code = 0;
#pragma unroll 1
    for (int stage = 0; stage < 4; ++stage) {
        int slot = stage * 16 + (lane & 15);
        float score = 0.f;
#pragma unroll
        for (int c = 0; c < 20; ++c)
            score = __fmaf_rn(__shfl_sync(FULL, residual, c), book[slot * 20 + c], score);
        score = __fsub_rn(norms[slot], __fmul_rn(2.f, score));
        int idx = lane & 15;
#pragma unroll
        for (int j = 8; j; j /= 2) {
            float alt = __shfl_xor_sync(FULL, score, j);
            int choice = __shfl_xor_sync(FULL, idx, j);
            if (alt < score || (alt == score && choice < idx)) {
                score = alt;
                idx = choice;
            }
        }
        code |= unsigned(idx) << (4 * stage);
        if (lane < 20)
            residual = __fsub_rn(residual, book[(stage * 16 + idx) * 20 + lane]);
    }
    if (!lane)
        out[i] = static_cast<unsigned short>(code);
}
// One warp per feature group on the trained 64 x 256 x 16 product book.
GLOBAL void product_codes(const float *x, const float *centers, const float *norms, unsigned char *y,
                          int n) {
    vq<16, 64>(x, centers, norms, y, n);
}
