// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// How a once-per-torch launch pipeline launches a variant's kernel: the call
// `<<<grid, block, smem, stream>>>(args...)` lowers to, cudaLaunchKernel, on a
// kernel handle (cudaKernel_t from a device-only module, or the host stub of
// an in-process extension). Shared by the decode (_turbo_attn_decode_host.h)
// and int8 prefill (cuda/prefill/_turbo_attn_int8_host.h) pipelines.
//
// Arguments are passed by address, so a host-side type that drifted from the
// kernel's parameter would launch with misplaced bytes. Each role's first
// launch therefore checks the kernel's parameter count and sizes
// (cuKernelGetParamInfo) against the call's.
//
// Include after <torch/extension.h>.
#pragma once

#include <cuda_runtime_api.h>

#include <atomic>
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <type_traits>

namespace tkv_launch {

using KernelGetParamInfo = int (*)(void* kernel, size_t index, size_t* offset, size_t* size);

inline KernelGetParamInfo kernel_param_info()
{
    static const KernelGetParamInfo fn = [] {
        void* p = nullptr;
        cudaDriverEntryPointQueryResult q{};
        if (cudaGetDriverEntryPointByVersion("cuKernelGetParamInfo", &p, 12040,
                                             cudaEnableDefault, &q) != cudaSuccess
            || q != cudaDriverEntryPointSuccess)
            p = nullptr;
        cudaGetLastError();
        return reinterpret_cast<KernelGetParamInfo>(p);
    }();
    return fn;
}

// The driver's handle of `func` (a host stub resolves to its cudaKernel_t).
inline void* kernel_handle(const void* func, bool stub)
{
    TORCH_CHECK(kernel_param_info() != nullptr,
                "tkv launch: the driver has no cuKernelGetParamInfo (CUDA 12.4+ driver needed)");
    void* kernel = const_cast<void*>(func);
    if (stub) {
        cudaKernel_t kk = nullptr;
        TORCH_CHECK(cudaGetKernel(&kk, func) == cudaSuccess, "tkv launch: cudaGetKernel");
        kernel = kk;
    }
    return kernel;
}

// Bytes of the kernel's parameter `index`, or 0 when it has no such parameter.
inline size_t param_size(const void* func, bool stub, size_t index)
{
    size_t off = 0, size = 0;
    return kernel_param_info()(kernel_handle(func, stub), index, &off, &size) == 0 ? size : 0;
}

// The kernel's parameters must be exactly `sizes`, in order.
inline void check_params(const void* func, bool stub, const char* file, int role,
                         const size_t* sizes, size_t n)
{
    const KernelGetParamInfo info = kernel_param_info();
    void* kernel = kernel_handle(func, stub);
    for (size_t i = 0; i <= n; ++i) {
        size_t off = 0, size = 0;
        const int rc = info(kernel, i, &off, &size);
        if (i == n) {
            TORCH_CHECK(rc != 0, "tkv launch: ", file, ": kernel role ", role, " takes more than ", n,
                        " arguments");
            break;
        }
        TORCH_CHECK(rc == 0, "tkv launch: ", file, ": kernel role ", role, " takes ", i,
                    " arguments, the launch passes ", n);
        TORCH_CHECK(size == sizes[i], "tkv launch: ", file, ": kernel role ", role, " argument ", i,
                    " is ", size, " bytes, the launch passes ", sizes[i]);
    }
}

// cudaLaunchKernel(func, grid, block, &args..., smem, stream). Each argument
// must be passed as its parameter's exact type; `checked` records that the
// role's first launch proved the list. `cooperative` launches through
// cudaLaunchCooperativeKernel instead, whose guarantee is that every CTA of
// the grid is resident at once, so the kernel may wait on its own CTAs.
inline bool pdl_device_ok()
{
    static const bool ok = [] {
        const char* v = std::getenv("TKV_DECODE_PDL");
        if (v != nullptr && v[0] == '0') return false;
        int dev = 0;
        if (cudaGetDevice(&dev) != cudaSuccess) return false;
        int major = 0;
        if (cudaDeviceGetAttribute(&major, cudaDevAttrComputeCapabilityMajor, dev) != cudaSuccess)
            return false;
        return major >= 9;
    }();
    return ok;
}

template <typename... A>
inline void launch_as(bool cooperative, const void* func, bool stub, std::atomic<bool>& checked,
                      const char* file, int role, dim3 grid, dim3 block, size_t smem,
                      cudaStream_t stream, A... args)
{
    static_assert(((!std::is_same_v<A, std::nullptr_t> && !std::is_same_v<A, bool>
                    && (std::is_pointer_v<A> || std::is_same_v<A, int> || std::is_same_v<A, int64_t>
                        || std::is_same_v<A, long long> || std::is_same_v<A, float>
                        || std::is_class_v<A>)) && ...),
                  "pass each kernel argument as its exact parameter type");
    TORCH_CHECK(func != nullptr, "tkv launch: ", file, " has no kernel for role ", role);
    if (!checked.load(std::memory_order_acquire)) {
        const size_t sizes[] = {sizeof(A)...};
        check_params(func, stub, file, role, sizes, sizeof...(A));
        checked.store(true, std::memory_order_release);
    }
    void* params[] = {static_cast<void*>(&args)...};
    if (cooperative) {
        const cudaError_t err = cudaLaunchCooperativeKernel(func, grid, block, params, smem, stream);
        TORCH_CHECK(err == cudaSuccess, "tkv launch: ", file, ": cooperative launch of role ", role,
                    " (", grid.x, " x ", grid.y, " CTAs) failed: ", cudaGetErrorString(err));
        return;
    }
    cudaLaunchKernel(func, grid, block, params, smem, stream);
}

template <typename... A>
inline void launch_pdl(const void* func, bool stub, std::atomic<bool>& checked, const char* file,
                       int role, dim3 grid, dim3 block, size_t smem, cudaStream_t stream, A... args)
{
    if (!pdl_device_ok()) {
        launch_as(false, func, stub, checked, file, role, grid, block, smem, stream, args...);
        return;
    }
    TORCH_CHECK(func != nullptr, "tkv launch: ", file, " has no kernel for role ", role);
    if (!checked.load(std::memory_order_acquire)) {
        const size_t sizes[] = {sizeof(A)...};
        check_params(func, stub, file, role, sizes, sizeof...(A));
        checked.store(true, std::memory_order_release);
    }
    void* params[] = {static_cast<void*>(&args)...};
    cudaLaunchAttribute attr{};
    attr.id = cudaLaunchAttributeProgrammaticStreamSerialization;
    attr.val.programmaticStreamSerializationAllowed = 1;
    cudaLaunchConfig_t cfg{};
    cfg.gridDim = grid;
    cfg.blockDim = block;
    cfg.dynamicSmemBytes = smem;
    cfg.stream = stream;
    cfg.attrs = &attr;
    cfg.numAttrs = 1;
    const cudaError_t err = cudaLaunchKernelExC(&cfg, func, params);
    TORCH_CHECK(err == cudaSuccess, "tkv launch: ", file, ": PDL launch of role ", role,
                " failed: ", cudaGetErrorString(err));
}

template <typename... A>
inline void launch(const void* func, bool stub, std::atomic<bool>& checked, const char* file,
                   int role, dim3 grid, dim3 block, size_t smem, cudaStream_t stream, A... args)
{
    launch_as(false, func, stub, checked, file, role, grid, block, smem, stream, args...);
}

}  // namespace tkv_launch
