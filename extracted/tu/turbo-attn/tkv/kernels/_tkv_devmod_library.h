// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// A device-only module (tkv/kernels/_devmod.py) as the once-per-torch launch
// pipelines see it: a CUDA library loaded from its fatbin, its kernels by
// mangled name, and the variant's constants read off its meta marker kernel.
// Shared by the decode and int8 prefill adapters.
//
// Everything here is host-only: loading a library, listing and naming its
// kernels and reading their attributes touch no stream, so a module first
// used inside CUDA-graph capture loads there like anywhere else.
//
// Include after <torch/extension.h>.
#pragma once

#include <cuda_runtime_api.h>

#include <cstdlib>
#include <cstring>
#include <memory>
#include <cxxabi.h>
#include <string>
#include <vector>

#include "_tkv_devmod_names.h"

namespace tkv_devmod {

// The Itanium mangling of an identifier: <length><name>.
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

    void load()
    {
        TORCH_CHECK(cudaLibraryLoadFromFile(&lib, file.c_str(), nullptr, nullptr, 0, nullptr,
                                            nullptr, 0) == cudaSuccess,
                    "tkv devmod: cannot load ", file, ": ", cudaGetErrorString(cudaGetLastError()));
        unsigned count = 0;
        TORCH_CHECK(cudaLibraryGetKernelCount(&count, lib) == cudaSuccess && count > 0,
                    "tkv devmod: ", file, " holds no kernels");
        // Name the kernels without asking the driver first: a container whose driver is a shim lacks
        // cudaFuncGetName ("API call is not supported in the installed CUDA driver") while looking a
        // kernel up by name works everywhere. Only a module whose names cannot be read off its bytes
        // (a compressed fatbin) falls back to asking.
        if (!resolve_scanned_names(count)) name_by_enumeration(count);
    }

    // Find each candidate mangled name in the file's own bytes as a kernel of the library. True when
    // they account for every kernel the library holds (the count is the cross-check: a name the scan
    // missed leaves the count short). Candidates that name device functions are not kernels and drop out.
    bool resolve_scanned_names(unsigned count)
    {
        std::vector<cudaKernel_t> got;
        std::vector<std::string> got_names;
        for (const std::string& candidate : mangled_names_in(read_bytes(file))) {
            cudaKernel_t k = nullptr;
            if (cudaLibraryGetKernel(&k, lib, candidate.c_str()) == cudaSuccess && k) {
                got.push_back(k);
                got_names.push_back(candidate);
            } else {
                (void)cudaGetLastError();  // not a kernel: clear the sticky error it left
            }
        }
        if (got.size() != count) return false;
        kernels = std::move(got);
        names = std::move(got_names);
        return true;
    }

    // The driver names the kernels. Needs cudaFuncGetName, which a shim driver may not implement.
    void name_by_enumeration(unsigned count)
    {
        kernels.assign(count, nullptr);
        TORCH_CHECK(cudaLibraryEnumerateKernels(kernels.data(), count, lib) == cudaSuccess,
                    "tkv devmod: cannot list the kernels of ", file);
        names.assign(count, std::string());
        for (unsigned i = 0; i < count; ++i) {
            const char* nm = nullptr;
            const cudaError_t rc = cudaFuncGetName(&nm, (const void*)kernels[i]);
            TORCH_CHECK(rc == cudaSuccess && nm, "tkv devmod: cannot name a kernel of ", file, ": ",
                        cudaGetErrorString(rc),
                        "; its names are not readable from the file either (a compressed fatbin: build it "
                        "with nvcc -compress-mode=none)");
            names[i] = nm;
        }
    }

    // Load every kernel of the library into the current device's context, without
    // launching one. Lazy loading defers a kernel's code until its first launch or
    // attribute query; a caller that wants every kernel resident before it reads
    // free memory (a server sizing its KV cache) queries each one here. Returns
    // how many kernels it loaded.
    int preload() const
    {
        for (size_t i = 0; i < kernels.size(); ++i) {
            cudaFuncAttributes fa{};
            TORCH_CHECK(cudaFuncGetAttributes(&fa, (const void*)kernels[i]) == cudaSuccess,
                        "tkv devmod: cannot load ", demangled(names[i]), " of ", file, ": ",
                        cudaGetErrorString(cudaGetLastError()));
        }
        return (int)kernels.size();
    }

    std::string listing() const
    {
        std::string have;
        for (const auto& nm : names) have += "\n  " + demangled(nm);
        return have;
    }

    // The one kernel whose mangled name `matches`; a missing or a second
    // match is an error naming `what`.
    template <typename Match>
    const void* find(Match&& matches, const std::string& what) const
    {
        int hit = -1;
        for (size_t i = 0; i < names.size(); ++i) {
            if (!matches(names[i])) continue;
            TORCH_CHECK(hit < 0, "tkv devmod: ", file, ": two kernels are ", what, ": ",
                        demangled(names[hit]), " and ", demangled(names[i]));
            hit = (int)i;
        }
        TORCH_CHECK(hit >= 0, "tkv devmod: ", file, ": no kernel is ", what, "; it holds:", listing());
        return (const void*)kernels[hit];
    }

    // The int template arguments of the marker kernel whose mangled name
    // starts with `prefix` (`_Z<len><name>IJ`), in order: the variant's
    // constants, then the end mark.
    std::vector<long> marker_ints(const std::string& prefix) const
    {
        const std::string* found = nullptr;
        for (const auto& nm : names) {
            if (nm.rfind(prefix, 0) != 0) continue;
            TORCH_CHECK(found == nullptr, "tkv devmod: ", file, " carries two meta kernels");
            found = &nm;
        }
        TORCH_CHECK(found != nullptr, "tkv devmod: ", file,
                    " carries no meta kernel: not a device module this adapter serves");
        const std::string& name = *found;
        std::vector<long> vals;
        size_t i = prefix.size();
        while (i < name.size() && name[i] == 'L') {
            TORCH_CHECK(name.compare(i, 2, "Li") == 0, "tkv devmod: ", file,
                        ": a meta argument that is not an int");
            i += 2;
            bool neg = false;
            if (i < name.size() && name[i] == 'n') {
                neg = true;
                ++i;
            }
            const size_t end = name.find('E', i);
            TORCH_CHECK(end != std::string::npos && end > i, "tkv devmod: ", file,
                        ": an unterminated meta argument");
            vals.push_back((neg ? -1 : 1) * std::stol(name.substr(i, end - i)));
            i = end + 1;
        }
        return vals;
    }
};

// Read `fields` ints of a meta struct, then the end mark, off the marker
// kernel; a list of another length means the module and the adapter were
// built from different trees.
template <typename Meta>
void read_meta(const Library& lib, const std::string& prefix, int end_mark, Meta* out)
{
    constexpr size_t kFields = sizeof(Meta) / sizeof(int);
    const std::vector<long> vals = lib.marker_ints(prefix);
    TORCH_CHECK(vals.size() == kFields + 1 && vals.back() == end_mark, "tkv devmod: ", lib.file,
                ": its meta kernel carries ", vals.size(), " values, this adapter reads ", kFields,
                " fields and the end mark; the module and the adapter were built from different trees");
    int* f = reinterpret_cast<int*>(out);
    for (size_t i = 0; i < kFields; ++i) f[i] = (int)vals[i];
}

// A bound module's ``preload`` entry: load the module, then every kernel it
// holds into the current device's context (Library::preload).
template <typename Module>
py::cpp_function preload_entry(std::shared_ptr<Module> mod)
{
    return py::cpp_function([mod]() {
        mod->ready();
        return mod->lib.preload();
    });
}

}  // namespace tkv_devmod
