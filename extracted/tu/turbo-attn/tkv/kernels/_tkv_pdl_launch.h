// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// Programmatic Dependent Launch (PDL) host launcher for sm_90+ (sm_90, sm_100,
// sm_120, sm_121). Falls back to tkv_launch::launch on sm_8x or when TKV_PDL=0.
#pragma once

#include "_tkv_launch.h"

#include <cstdlib>

namespace tkv_pdl {

inline bool env_enabled()
{
    static const bool enabled = [] {
        const char* v = std::getenv("TKV_PDL");
        return !(v != nullptr && v[0] == '0');
    }();
    return enabled;
}

inline bool device_ok()
{
    if (!env_enabled()) return false;
    int dev = 0;
    if (cudaGetDevice(&dev) != cudaSuccess) return false;
    static std::atomic<int8_t> cache[32] = {};
    if (dev >= 0 && dev < 32) {
        int8_t v = cache[dev].load(std::memory_order_relaxed);
        if (v != 0) return v > 0;
    }
    int major = 0;
    const bool ok =
        cudaDeviceGetAttribute(&major, cudaDevAttrComputeCapabilityMajor, dev) == cudaSuccess
        && major >= 9;
    if (dev >= 0 && dev < 32)
        cache[dev].store(ok ? 1 : -1, std::memory_order_relaxed);
    return ok;
}

template <typename... A>
inline void launch(const void* func, bool stub, std::atomic<bool>& checked, const char* file,
                   int role, dim3 grid, dim3 block, size_t smem, cudaStream_t stream, A... args)
{
    if (!device_ok()) {
        tkv_launch::launch(func, stub, checked, file, role, grid, block, smem, stream, args...);
        return;
    }
    tkv_launch::launch_dependent(func, stub, checked, file, role, grid, block, smem, stream,
                                 args...);
}

}  // namespace tkv_pdl
