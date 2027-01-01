#pragma once
// Projection: [M,K] * [N,K]^T. K and N are fixed checkpoint widths.
// Quantized rows are transposed in *groups*, never across dot products.
// Keep (group, output row, byte) contiguous to coalesce a whole panel.
GLOBAL void pack_matrix(const uint4 *input, const H *scale, uint4 *out, H *factors, int n, int k,
                        int pitch) {
    int nrow = blockIdx.y * 16 + threadIdx.x / 16;
    int kblock = blockIdx.x * 8 + (threadIdx.x % 16) / 2;
    if (nrow < n && kblock < k / 32) {
        int src = nrow * (k / 32) + kblock, dst = kblock * pitch + nrow;
        uint4 code = input[src * 2 + (threadIdx.x & 1)];
        U bias = 0x80808080U;
        out[dst * 2 + (threadIdx.x & 1)] =
            make_uint4(code.x ^ bias, code.y ^ bias, code.z ^ bias, code.w ^ bias);
        if (!(threadIdx.x & 1))
            factors[dst] = scale[src];
    }
}
