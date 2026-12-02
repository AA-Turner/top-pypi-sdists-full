// SPDX-License-Identifier: Apache-2.0
// Turbo Attention norm loading utilities. Supports fp32 and bf16 norms.
#pragma once

#include <cuda_runtime.h>
#include <cuda_bf16.h>

namespace tkv {

/// Load a norm value as float. NORM_BF16=true reads 2 bytes, false reads 4.
template <bool NORM_BF16>
__device__ __forceinline__
float load_norm(const void* norms, size_t offset) {
    if constexpr (NORM_BF16) {
        return __bfloat162float(
            reinterpret_cast<const __nv_bfloat16*>(norms)[offset]);
    } else {
        return reinterpret_cast<const float*>(norms)[offset];
    }
}

/// Bytes per norm value.
template <bool NORM_BF16>
constexpr uint32_t norm_bytes() {
    return NORM_BF16 ? 2 : 4;
}

}  // namespace tkv
