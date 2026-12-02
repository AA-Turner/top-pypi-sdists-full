// SPDX-License-Identifier: Apache-2.0
// Walsh-Hadamard Transform in shared memory. Framework-agnostic.
#pragma once

#include <cuda_runtime.h>

namespace tkv {

/// In-place normalized WHT butterfly in shared memory.
/// n must be power of 2. tid < n/2 threads participate.
__device__ __forceinline__
void tq_wht_inplace(float* __restrict__ s, int n, int tid) {
    for (int h = 1; h < n; h <<= 1) {
        __syncthreads();
        int g = tid / h;
        int p = tid % h;
        int i = g * (h << 1) + p;
        if (i + h < n && tid < (n >> 1)) {
            float a = s[i], b = s[i + h];
            s[i] = a + b;
            s[i + h] = a - b;
        }
    }
    __syncthreads();
    float inv = rsqrtf(static_cast<float>(n));
    if (tid < n) s[tid] *= inv;
    __syncthreads();
}

}  // namespace tkv
