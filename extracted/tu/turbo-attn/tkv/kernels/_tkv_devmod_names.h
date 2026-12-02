// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// The candidate kernel names of a device module, read off its own bytes. No torch and no CUDA header:
// tests/test_devmod_names.py compiles this file on a box with no GPU.
//
// Why: the loader names a module's kernels to find each one by its mangled name. Asking the driver
// (cudaFuncGetName, cuKernelGetName) fails on a container whose driver is a shim that lacks the call
// ("API call is not supported in the installed CUDA driver"), while looking a kernel up BY name
// (cudaLibraryGetKernel) and querying it work. A fatbin built without compression carries each kernel's
// mangled name in plain text in its cubin's string table, so the names are there to be read.
#pragma once

#include <cctype>
#include <cstddef>
#include <fstream>
#include <iterator>
#include <set>
#include <string>
#include <vector>

namespace tkv_devmod {

inline bool is_name_char(unsigned char c) { return std::isalnum(c) || c == '_'; }

// The whole file as bytes; empty when it cannot be read.
inline std::string read_bytes(const std::string& path)
{
    std::ifstream in(path, std::ios::binary);
    return std::string(std::istreambuf_iterator<char>(in), std::istreambuf_iterator<char>());
}

// Every maximal Itanium-mangled token (`_Z...`) in `bytes`, sorted and unique. Section names such as
// `.text._Z3fooPi` and `.nv.info._Z3fooPi` yield the same token as the symbol table, so a kernel is
// listed once. Some tokens name device functions, not kernels; the caller keeps only the ones the
// driver resolves as kernels.
inline std::vector<std::string> mangled_names_in(const std::string& bytes)
{
    std::set<std::string> found;
    const size_t n = bytes.size();
    for (size_t i = 0; i + 1 < n; ++i) {
        if (bytes[i] != '_' || bytes[i + 1] != 'Z') continue;
        // A token inside a longer identifier is not a name of its own.
        if (i > 0 && is_name_char((unsigned char)bytes[i - 1])) continue;
        size_t j = i + 2;
        while (j < n && is_name_char((unsigned char)bytes[j])) ++j;
        if (j - i >= 4) found.insert(bytes.substr(i, j - i));
        i = j - 1;
    }
    return std::vector<std::string>(found.begin(), found.end());
}

}  // namespace tkv_devmod
