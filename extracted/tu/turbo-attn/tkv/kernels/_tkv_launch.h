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
#include <cstring>
#include <string>
#include <type_traits>
#include <utility>
#include <vector>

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

// The call a launch lowers to.
enum class How : int { kPlain = 0, kCooperative = 1, kPdl = 2 };

inline cudaError_t submit(How how, const void* func, dim3 grid, dim3 block, size_t smem,
                          cudaStream_t stream, void** params)
{
    if (how == How::kPlain) return cudaLaunchKernel(func, grid, block, params, smem, stream);
    if (how == How::kCooperative)
        return cudaLaunchCooperativeKernel(func, grid, block, params, smem, stream);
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
    return cudaLaunchKernelExC(&cfg, func, params);
}

#ifndef __CUDACC__
// One launch held back from the card: everything but its stream. It owns the
// bytes of its arguments, so it can be submitted any number of times after the
// pipeline that built them has returned. The pointers among them must stay
// valid as long as it does.
//
// Host-only (used by _tkv_launch_adapter.cpp / _tkv_bound_adapter.h, never by
// in-process .cu builds): keeping std::vector<Recorded>::emplace_back out of
// nvcc avoids a CUDA 13 + GCC 13 -std=c++20 cudafe++ ICE in stl_construct.h.
struct Recorded {
    How how;
    const void* func;
    dim3 grid, block;
    size_t smem;
    std::string file;
    int role;
    std::vector<std::max_align_t> bytes;
    std::vector<size_t> offsets, sizes;
    std::vector<void*> params;

    Recorded(How how_, const void* func_, dim3 grid_, dim3 block_, size_t smem_, const char* file_,
             int role_, void* const* args, const size_t* arg_sizes, size_t n)
        : how(how_), func(func_), grid(grid_), block(block_), smem(smem_), file(file_), role(role_),
          sizes(arg_sizes, arg_sizes + n)
    {
        constexpr size_t kAlign = alignof(std::max_align_t);
        size_t total = 0;
        for (size_t i = 0; i < n; ++i) {
            offsets.push_back(total);
            total += (sizes[i] + kAlign - 1) / kAlign * kAlign;
        }
        bytes.resize(total / sizeof(std::max_align_t) + 1);
        char* base = reinterpret_cast<char*>(bytes.data());
        for (size_t i = 0; i < n; ++i) {
            std::memcpy(base + offsets[i], args[i], sizes[i]);
            params.push_back(base + offsets[i]);
        }
    }
    // `params` points into `bytes`: a move keeps the block, a copy would not.
    Recorded(Recorded&&) = default;
    Recorded(const Recorded&) = delete;
    Recorded& operator=(const Recorded&) = delete;
};

// Where this thread's launches go while a step is being bound; null: the card.
inline thread_local std::vector<Recorded>* recording = nullptr;

// GCC < 14 has a codegen bug in __builtin_clear_padding on structs containing an array of
// structs with tail padding (CsHostOscarProblems / TqHostOscarProblems: `p[3]` + `int count`):
// it miscomputes the outer tail padding offset and zeroes bytes 4..7 (the upper 32 bits of
// `p[0].x`). Clear each array element and the outer tail padding separately.
template <typename T, typename = void>
struct HasProblemsArray : std::false_type {};

template <typename T>
struct HasProblemsArray<T, std::void_t<decltype(std::declval<T&>().p[0]),
                                       decltype(std::declval<T&>().count)>>
    : std::is_array<decltype(T::p)> {};

template <typename T>
inline void clear_padding(T& x)
{
    if constexpr (HasProblemsArray<T>::value) {
        for (auto& e : x.p) __builtin_clear_padding(&e);
        const size_t tail_off = offsetof(T, count) + sizeof(x.count);
        if (tail_off < sizeof(T))
            std::memset(reinterpret_cast<char*>(&x) + tail_off, 0, sizeof(T) - tail_off);
    } else {
        __builtin_clear_padding(&x);
    }
}
#endif

// Check a role's first argument list, then submit the launch or hold it back.
template <typename... A>
inline cudaError_t launch_how(How how, const void* func, bool stub, std::atomic<bool>& checked,
                              const char* file, int role, dim3 grid, dim3 block, size_t smem,
                              cudaStream_t stream, A... args)
{
    static_assert(((!std::is_same_v<A, std::nullptr_t> && !std::is_same_v<A, bool>
                    && (std::is_pointer_v<A> || std::is_same_v<A, int> || std::is_same_v<A, int64_t>
                        || std::is_same_v<A, long long> || std::is_same_v<A, float>
                        || std::is_class_v<A>)) && ...),
                  "pass each kernel argument as its exact parameter type");
    static_assert((std::is_trivially_copyable_v<A> && ...), "a kernel argument is copied by bytes");
    TORCH_CHECK(func != nullptr, "tkv launch: ", file, " has no kernel for role ", role);
    const size_t sizes[] = {sizeof(A)...};
    if (!checked.load(std::memory_order_acquire)) {
        check_params(func, stub, file, role, sizes, sizeof...(A));
        checked.store(true, std::memory_order_release);
    }
    void* params[] = {static_cast<void*>(&args)...};
#ifndef __CUDACC__
    if (recording != nullptr) {
        // A held launch is compared by its bytes, and those between a struct's members are arbitrary.
        (clear_padding(args), ...);
        recording->emplace_back(how, func, grid, block, smem, file, role, params, sizes, sizeof...(A));
        return cudaSuccess;
    }
#endif
    return submit(how, func, grid, block, smem, stream, params);
}

// cudaLaunchKernel(func, grid, block, &args..., smem, stream). Each argument
// must be passed as its parameter's exact type; `checked` records that the
// role's first launch proved the list. `cooperative` launches through
// cudaLaunchCooperativeKernel instead, whose guarantee is that every CTA of
// the grid is resident at once, so the kernel may wait on its own CTAs.
template <typename... A>
inline void launch_as(bool cooperative, const void* func, bool stub, std::atomic<bool>& checked,
                      const char* file, int role, dim3 grid, dim3 block, size_t smem,
                      cudaStream_t stream, A... args)
{
    const cudaError_t err =
        launch_how(cooperative ? How::kCooperative : How::kPlain, func, stub, checked, file, role,
                   grid, block, smem, stream, args...);
    // A plain launch may report an earlier asynchronous error, which torch raises at its next call.
    TORCH_CHECK(!cooperative || err == cudaSuccess, "tkv launch: ", file,
                ": cooperative launch of role ", role, " (", grid.x, " x ", grid.y,
                " CTAs) failed: ", cudaGetErrorString(err));
}

// A launch whose kernel waits for its predecessor itself (programmatic dependent launch).
template <typename... A>
inline void launch_dependent(const void* func, bool stub, std::atomic<bool>& checked,
                             const char* file, int role, dim3 grid, dim3 block, size_t smem,
                             cudaStream_t stream, A... args)
{
    const cudaError_t err = launch_how(How::kPdl, func, stub, checked, file, role, grid, block,
                                       smem, stream, args...);
    TORCH_CHECK(err == cudaSuccess, "tkv launch: ", file, ": PDL launch of role ", role,
                " failed: ", cudaGetErrorString(err));
}

template <typename... A>
inline void launch_pdl(const void* func, bool stub, std::atomic<bool>& checked, const char* file,
                       int role, dim3 grid, dim3 block, size_t smem, cudaStream_t stream, A... args)
{
    if (pdl_device_ok())
        launch_dependent(func, stub, checked, file, role, grid, block, smem, stream, args...);
    else
        launch_as(false, func, stub, checked, file, role, grid, block, smem, stream, args...);
}

template <typename... A>
inline void launch(const void* func, bool stub, std::atomic<bool>& checked, const char* file,
                   int role, dim3 grid, dim3 block, size_t smem, cudaStream_t stream, A... args)
{
    launch_as(false, func, stub, checked, file, role, grid, block, smem, stream, args...);
}

}  // namespace tkv_launch
