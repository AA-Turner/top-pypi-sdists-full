// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// When a kernel must be allowed its shared memory before a launch. A block
// gets 48 KiB without cudaFuncAttributeMaxDynamicSharedMemorySize, and that
// holds the kernel's __shared__ variables beside the launch's dynamic bytes.
// A launch over it without the attribute fails as "invalid argument".
//
// The rule is plain C++. static_smem needs <cuda_runtime_api.h> included first.
#pragma once

#include <cstddef>
#include <mutex>
#include <unordered_map>

namespace tkv_smem {

constexpr size_t kDefaultBytes = 48 * 1024;

// What a block takes at most. The dynamic part starts behind the static one at
// an alignment the driver chooses, so the static bytes count in whole 64s.
constexpr size_t block_bytes(size_t static_bytes, size_t dynamic_bytes)
{
    return (static_bytes + 63) / 64 * 64 + dynamic_bytes;
}

constexpr bool needs_opt_in(size_t static_bytes, size_t dynamic_bytes)
{
    return block_bytes(static_bytes, dynamic_bytes) > kDefaultBytes;
}

#ifdef __CUDA_RUNTIME_API_H__
// A kernel's static shared memory, read once per kernel. Kernels outlive the
// process's launches (their modules are never unloaded), so the address is a
// stable key.
inline int static_smem(const void* kernel)
{
    static std::mutex mu;
    static std::unordered_map<const void*, int> seen;
    std::lock_guard<std::mutex> lock(mu);
    auto it = seen.find(kernel);
    if (it != seen.end()) return it->second;
    cudaFuncAttributes fa{};
    int bytes = 0;
    if (cudaFuncGetAttributes(&fa, kernel) == cudaSuccess)
        bytes = (int)fa.sharedSizeBytes;
    else
        (void)cudaGetLastError();
    seen.emplace(kernel, bytes);
    return bytes;
}

inline bool needs_opt_in(const void* kernel, size_t dynamic_bytes)
{
    return dynamic_bytes > kDefaultBytes
           || (dynamic_bytes > 0 && needs_opt_in((size_t)static_smem(kernel), dynamic_bytes));
}
#endif

}  // namespace tkv_smem
