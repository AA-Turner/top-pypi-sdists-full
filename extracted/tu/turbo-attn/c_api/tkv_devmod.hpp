// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City
//
// Torch-free, Python-free device-only fatbin loader and kernel launcher for libtkv.so.
// Ported from tkv/kernels/_tkv_devmod_library.h and tkv/kernels/_tkv_launch.h with
// TORCH_CHECK replaced by tkv::Error exceptions and zero pybind/ATen dependencies.
#pragma once

#include <cuda_runtime_api.h>
#include <cxxabi.h>

#include <atomic>
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <stdexcept>
#include <string>
#include <type_traits>
#include <vector>

#include "tkv.h"
#include "_tkv_devmod_names.h"

namespace tkv_internal {

struct Error : std::runtime_error {
    tkv_status_t code;
    Error(tkv_status_t c, const std::string& msg) : std::runtime_error(msg), code(c) {}
};

inline thread_local std::string g_last_error;

inline void set_error(const std::string& msg) { g_last_error = msg; }
inline void clear_error() { g_last_error.clear(); }

#define TKV_CHECK(cond, code, msg)                                 \
    do {                                                           \
        if (!(cond)) throw tkv_internal::Error((code), (msg));     \
    } while (0)

#define TKV_CUDA_CHECK(call)                                                                  \
    do {                                                                                      \
        cudaError_t _e = (call);                                                              \
        if (_e != cudaSuccess) {                                                              \
            throw tkv_internal::Error(                                                        \
                TKV_ERR_CUDA, std::string(#call) + " failed: " + cudaGetErrorString(_e));     \
        }                                                                                     \
    } while (0)

// ── Fatbin library loader (from _tkv_devmod_library.h, zero torch/pybind) ──

inline std::string ident(const char* s) { return std::to_string(std::strlen(s)) + s; }

inline std::string demangled(const std::string& name)
{
    int status = 0;
    char* d = abi::__cxa_demangle(name.c_str(), nullptr, nullptr, &status);
    std::string out = (status == 0 && d) ? d : name;
    std::free(d);
    return out;
}

struct Library {
    std::string file;
    cudaLibrary_t lib = nullptr;
    std::vector<cudaKernel_t> kernels;
    std::vector<std::string> names;

    ~Library()
    {
        if (lib != nullptr) {
            (void)cudaLibraryUnload(lib);
            lib = nullptr;
        }
    }

    Library() = default;
    Library(const Library&) = delete;
    Library& operator=(const Library&) = delete;

    void load(const std::string& path)
    {
        file = path;
        cudaError_t rc = cudaLibraryLoadFromFile(
            &lib, file.c_str(), nullptr, nullptr, 0, nullptr, nullptr, 0);
        TKV_CHECK(rc == cudaSuccess, TKV_ERR_CUDA,
                  "tkv devmod: cannot load " + file + ": " + cudaGetErrorString(rc));
        unsigned count = 0;
        rc = cudaLibraryGetKernelCount(&count, lib);
        TKV_CHECK(rc == cudaSuccess && count > 0, TKV_ERR_CUDA,
                  "tkv devmod: " + file + " holds no kernels");
        if (!resolve_scanned_names(count)) name_by_enumeration(count);
    }

    bool resolve_scanned_names(unsigned count)
    {
        std::vector<cudaKernel_t> got;
        std::vector<std::string> got_names;
        for (const std::string& candidate : tkv_devmod::mangled_names_in(tkv_devmod::read_bytes(file))) {
            cudaKernel_t k = nullptr;
            if (cudaLibraryGetKernel(&k, lib, candidate.c_str()) == cudaSuccess && k) {
                got.push_back(k);
                got_names.push_back(candidate);
            } else {
                (void)cudaGetLastError();
            }
        }
        if (got.size() != count) return false;
        kernels = std::move(got);
        names = std::move(got_names);
        return true;
    }

    void name_by_enumeration(unsigned count)
    {
        kernels.assign(count, nullptr);
        TKV_CUDA_CHECK(cudaLibraryEnumerateKernels(kernels.data(), count, lib));
        names.assign(count, std::string());
        for (unsigned i = 0; i < count; ++i) {
            const char* nm = nullptr;
            const cudaError_t rc = cudaFuncGetName(&nm, (const void*)kernels[i]);
            TKV_CHECK(rc == cudaSuccess && nm != nullptr, TKV_ERR_CUDA,
                      "tkv devmod: cannot name kernel of " + file + ": " + cudaGetErrorString(rc)
                          + " (build fatbin with nvcc -compress-mode=none)");
            names[i] = nm;
        }
    }

    std::string listing() const
    {
        std::string have;
        for (const auto& nm : names) have += "\n  " + demangled(nm);
        return have;
    }

    template <typename Match>
    const void* find(Match&& matches, const std::string& what) const
    {
        int hit = -1;
        for (size_t i = 0; i < names.size(); ++i) {
            if (!matches(names[i])) continue;
            TKV_CHECK(hit < 0, TKV_ERR_INTERNAL,
                      "tkv devmod: " + file + ": two kernels match " + what);
            hit = (int)i;
        }
        TKV_CHECK(hit >= 0, TKV_ERR_NOT_FOUND,
                  "tkv devmod: " + file + ": no kernel matches " + what + "; holds:" + listing());
        return (const void*)kernels[hit];
    }

    std::vector<long> marker_ints(const std::string& prefix) const
    {
        const std::string* found = nullptr;
        for (const auto& nm : names) {
            if (nm.rfind(prefix, 0) != 0) continue;
            TKV_CHECK(found == nullptr, TKV_ERR_ABI_MISMATCH,
                      "tkv devmod: " + file + " carries two meta kernels");
            found = &nm;
        }
        TKV_CHECK(found != nullptr, TKV_ERR_ABI_MISMATCH,
                  "tkv devmod: " + file + " carries no meta kernel matching " + prefix);
        const std::string& name = *found;
        std::vector<long> vals;
        size_t i = prefix.size();
        while (i < name.size() && name[i] == 'L') {
            TKV_CHECK(name.compare(i, 2, "Li") == 0, TKV_ERR_ABI_MISMATCH,
                      "tkv devmod: non-int meta argument in " + file);
            i += 2;
            bool neg = false;
            if (i < name.size() && name[i] == 'n') {
                neg = true;
                ++i;
            }
            const size_t end = name.find('E', i);
            TKV_CHECK(end != std::string::npos && end > i, TKV_ERR_ABI_MISMATCH,
                      "tkv devmod: unterminated meta argument in " + file);
            vals.push_back((neg ? -1 : 1) * std::stol(name.substr(i, end - i)));
            i = end + 1;
        }
        return vals;
    }
};

template <typename Meta>
void read_meta(const Library& lib, const std::string& prefix, int end_mark, Meta* out)
{
    constexpr size_t kFields = sizeof(Meta) / sizeof(int);
    const std::vector<long> vals = lib.marker_ints(prefix);
    TKV_CHECK(vals.size() == kFields + 1 && vals.back() == end_mark, TKV_ERR_ABI_MISMATCH,
              "tkv devmod: " + lib.file + " meta mismatch (got " + std::to_string(vals.size())
                  + " values, expected " + std::to_string(kFields + 1) + ")");
    int* f = reinterpret_cast<int*>(out);
    for (size_t i = 0; i < kFields; ++i) f[i] = (int)vals[i];
}

// ── ABI-checked kernel launch (from _tkv_launch.h, zero torch) ──

using KernelGetParamInfo = int (*)(void* kernel, size_t index, size_t* offset, size_t* size);

inline KernelGetParamInfo kernel_param_info()
{
    static const KernelGetParamInfo fn = [] {
        void* p = nullptr;
        cudaDriverEntryPointQueryResult q{};
        if (cudaGetDriverEntryPointByVersion("cuKernelGetParamInfo", &p, 12040,
                                             cudaEnableDefault, &q) != cudaSuccess
            || q != cudaDriverEntryPointSuccess) {
            p = nullptr;
        }
        (void)cudaGetLastError();
        return reinterpret_cast<KernelGetParamInfo>(p);
    }();
    return fn;
}

inline void check_params(const void* func, const char* file, int role,
                         const size_t* sizes, size_t n)
{
    const KernelGetParamInfo info = kernel_param_info();
    TKV_CHECK(info != nullptr, TKV_ERR_CUDA,
              "tkv launch: driver lacks cuKernelGetParamInfo (CUDA 12.4+ driver required)");
    void* kernel = const_cast<void*>(func);
    for (size_t i = 0; i <= n; ++i) {
        size_t off = 0, size = 0;
        const int rc = info(kernel, i, &off, &size);
        if (i == n) {
            TKV_CHECK(rc != 0, TKV_ERR_ABI_MISMATCH,
                      std::string("tkv launch: ") + file + " role " + std::to_string(role)
                          + " takes more than " + std::to_string(n) + " args");
            break;
        }
        TKV_CHECK(rc == 0, TKV_ERR_ABI_MISMATCH,
                  std::string("tkv launch: ") + file + " role " + std::to_string(role) + " takes "
                      + std::to_string(i) + " args, launch passes " + std::to_string(n));
        TKV_CHECK(size == sizes[i], TKV_ERR_ABI_MISMATCH,
                  std::string("tkv launch: ") + file + " role " + std::to_string(role) + " arg "
                      + std::to_string(i) + " is " + std::to_string(size) + "B, launch passes "
                      + std::to_string(sizes[i]) + "B");
    }
}

// ── Bound launch recording hook (zero torch/pybind) ──

enum class LaunchHow : int { kPlain = 0, kCooperative = 1, kPdl = 2 };

inline cudaError_t submit_raw(LaunchHow how, const void* func, dim3 grid, dim3 block, size_t smem,
                              cudaStream_t stream, void** params)
{
    if (how == LaunchHow::kPlain) return cudaLaunchKernel(func, grid, block, params, smem, stream);
    if (how == LaunchHow::kCooperative)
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

struct RecordedLaunch {
    LaunchHow how;
    const void* func;
    dim3 grid, block;
    size_t smem;
    std::string file;
    int role;
    std::vector<std::max_align_t> bytes;
    std::vector<size_t> offsets, sizes;
    std::vector<void*> params;

    RecordedLaunch(LaunchHow how_, const void* func_, dim3 grid_, dim3 block_, size_t smem_,
                   const char* file_, int role_, void* const* args, const size_t* arg_sizes,
                   size_t n)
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
        std::memset(bytes.data(), 0, bytes.size() * sizeof(std::max_align_t));
        char* base = reinterpret_cast<char*>(bytes.data());
        for (size_t i = 0; i < n; ++i) {
            std::memcpy(base + offsets[i], args[i], sizes[i]);
            params.push_back(base + offsets[i]);
        }
    }
    RecordedLaunch(RecordedLaunch&&) = default;
    RecordedLaunch(const RecordedLaunch&) = delete;
    RecordedLaunch& operator=(const RecordedLaunch&) = delete;
};

inline thread_local std::vector<RecordedLaunch>* g_recording = nullptr;

template <typename... A>
inline void launch_kernel(const void* func, std::atomic<bool>& checked, const char* file, int role,
                          dim3 grid, dim3 block, size_t smem, cudaStream_t stream, A... args)
{
    static_assert((std::is_trivially_copyable_v<A> && ...), "kernel args must be trivially copyable");
    TKV_CHECK(func != nullptr, TKV_ERR_NOT_FOUND,
              std::string("tkv launch: ") + file + " has no kernel for role " + std::to_string(role));
    const size_t sizes[] = {sizeof(A)...};
    if (!checked.load(std::memory_order_acquire)) {
        check_params(func, file, role, sizes, sizeof...(A));
        checked.store(true, std::memory_order_release);
    }
    void* params[] = {static_cast<void*>(&args)...};
    if (g_recording != nullptr) {
        g_recording->emplace_back(LaunchHow::kPlain, func, grid, block, smem, file, role, params,
                                  sizes, sizeof...(A));
        return;
    }
    TKV_CUDA_CHECK(cudaLaunchKernel(func, grid, block, params, smem, stream));
}

}  // namespace tkv_internal
