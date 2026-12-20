// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// The fused compress-store's torch side, compiled once per torch build
// (tkv/kernels/_devmod.py, ``compress_store_host``). A variant's kernels come
// from its device-only fatbin, built with no torch; this module loads it as a
// CUDA library and serves ``fused_compress_store``, ``oscar_pretransform_kv``
// and ``oscar_rotate_compress`` over the shared launch pipeline
// (_cuda_compress_store_host.h), bound as plain functions with the in-process
// extension's signatures. The int8 prefill's twin is
// cuda/prefill/_turbo_attn_int8_adapter.h.
#pragma once

#include <torch/extension.h>
#include <torch/csrc/utils/pybind.h>
#include <cuda_runtime_api.h>

#include <memory>
#include <mutex>
#include <string>

#include "_cuda_compress_store_host.h"
#include "_tkv_devmod_library.h"

namespace tkv_compress_store_adapter {

// The kernels are templates at namespace scope: `_Z<len><name>I<args>E...`,
// an int argument `Li<n>E`, a bool `Lb<0|1>E`.
std::string kernel_prefix(int role, int head_dim)
{
    const std::string d = "Li" + std::to_string(head_dim) + "E";
    switch (role) {
    case kCsStore: return "_Z" + tkv_devmod::ident("fused_compress_store_kernel") + "ILi0EE";
    case kCsStore16: return "_Z" + tkv_devmod::ident("fused_compress_store_kernel") + "ILi16EE";
    case kCsStore256: return "_Z" + tkv_devmod::ident("fused_compress_store_kernel") + "ILi256EE";
    case kCsOscarRows: return "_Z" + tkv_devmod::ident("tq_oscar_rotate_rows_kernel") + "I" + d + "E";
    case kCsOscarWide:
        return "_Z" + tkv_devmod::ident("tq_oscar_rotate_rows_wide_kernel") + "I" + d + "E";
    case kCsRcRows: return "_Z" + tkv_devmod::ident("tkv_rotate_compress_kernel") + "I" + d + "Lb0EE";
    case kCsRcWide: return "_Z" + tkv_devmod::ident("tkv_rotate_compress_kernel") + "I" + d + "Lb1EE";
    case kCsPrc: return "_Z" + tkv_devmod::ident("tkv_prefill_rotate_compress_kernel") + "I" + d + "E";
    }
    return "";
}

bool role_built(const CsMeta& m, int role)
{
    const bool oscar = m.head_dim == m.d_pad;
    switch (role) {
    case kCsStore: return true;
    case kCsStore16:
    case kCsStore256: return m.page_tail != 0;
    case kCsOscarRows: return oscar;
    case kCsPrc: return oscar && m.head_dim >= 64 && m.head_dim <= 256;
    default: return oscar && m.head_dim <= 256;
    }
}

const char kMetaKernel[] = "_Z14cs_meta_kernelIJ";

struct Module : cs_host::Variant {
    std::once_flag once;
    tkv_devmod::Library lib;

    void load()
    {
        lib.file = file;
        lib.load();
        tkv_devmod::read_meta(lib, kMetaKernel, CS_META_END, &m);
        TORCH_CHECK(m.abi == CS_META_ABI, "tkv compress-store: ", file, " speaks meta ABI ", m.abi,
                    ", this adapter ", CS_META_ABI,
                    "; the module and this adapter were built from different trees");
        for (int role = 0; role < kCsRoleCount; ++role) {
            if (!role_built(m, role)) continue;
            const std::string prefix = kernel_prefix(role, m.head_dim);
            k.k[role] = lib.find(
                [&](const std::string& nm) { return nm.rfind(prefix, 0) == 0; }, prefix);
        }
    }

    const cs_host::Variant& ready()
    {
        std::call_once(once, [this] { load(); });
        return *this;
    }
};

using OptT = c10::optional<torch::Tensor>;

py::object bind(const std::string& path)
{
    auto mod = std::make_shared<Module>();
    mod->file = path;
    py::dict attrs;
    attrs["__file__"] = path;
    attrs["fused_compress_store"] = py::cpp_function(torch::wrap_pybind_function(
        [mod](torch::Tensor key, torch::Tensor value, torch::Tensor kv_cache,
              torch::Tensor slot_mapping, torch::Tensor k_boundaries, torch::Tensor v_boundaries,
              torch::Tensor k_centroids, torch::Tensor v_centroids, torch::Tensor k_scale_inv,
              torch::Tensor v_scale_inv, int64_t slot_stride, OptT k_rot_out, OptT v_rot_out,
              OptT vq_k_centroids, OptT vq_v_centroids, OptT ring_q, OptT ring_s, OptT ring_dst,
              OptT pre_k_raw, OptT pre_v_raw, OptT pre_q_raw, OptT pre_q_out, OptT pre_q_norm_w,
              OptT pre_k_norm_w, int64_t pre_norm_mode, double pre_eps, OptT pre_positions,
              OptT pre_cos, OptT pre_sin, int64_t pre_rot_dim, OptT pre_q_rot_scale,
              bool split_sides) {
            cs_host::fused_compress_store(
                mod->ready(), key, value, kv_cache, slot_mapping, k_boundaries, v_boundaries,
                k_centroids, v_centroids, k_scale_inv, v_scale_inv, slot_stride, k_rot_out,
                v_rot_out, vq_k_centroids, vq_v_centroids, ring_q, ring_s, ring_dst, pre_k_raw,
                pre_v_raw, pre_q_raw, pre_q_out, pre_q_norm_w, pre_k_norm_w, pre_norm_mode,
                pre_eps, pre_positions, pre_cos, pre_sin, pre_rot_dim, pre_q_rot_scale,
                split_sides);
        }));
    attrs["oscar_pretransform_kv"] = py::cpp_function(torch::wrap_pybind_function(
        [mod](torch::Tensor key, torch::Tensor value, torch::Tensor k_out, torch::Tensor v_out,
              OptT k_mats, OptT v_mats, OptT q, OptT q_mats, OptT q_out) {
            cs_host::oscar_pretransform_kv(mod->ready(), key, value, k_out, v_out, k_mats, v_mats,
                                           q, q_mats, q_out);
        }));
    attrs["oscar_rotate_compress"] = py::cpp_function(torch::wrap_pybind_function(
        [mod](torch::Tensor key, torch::Tensor value, torch::Tensor k_out, torch::Tensor v_out,
              torch::Tensor k_mats, torch::Tensor v_mats, OptT q, OptT q_mats, OptT q_out,
              torch::Tensor kv_cache, torch::Tensor slot_mapping, torch::Tensor k_boundaries,
              torch::Tensor v_boundaries, torch::Tensor k_centroids, torch::Tensor v_centroids,
              torch::Tensor k_scale_inv, torch::Tensor v_scale_inv, int64_t slot_stride,
              OptT vq_k_centroids, OptT vq_v_centroids, OptT ring_q, OptT ring_s, OptT ring_dst,
              torch::Tensor counters, OptT pre_k_raw, OptT pre_v_raw, OptT pre_q_raw,
              OptT pre_q_out, OptT pre_q_norm_w, OptT pre_k_norm_w, int64_t pre_norm_mode,
              double pre_eps, OptT pre_positions, OptT pre_cos, OptT pre_sin, int64_t pre_rot_dim,
              OptT pre_q_rot_scale) {
            cs_host::oscar_rotate_compress(
                mod->ready(), key, value, k_out, v_out, k_mats, v_mats, q, q_mats, q_out, kv_cache,
                slot_mapping, k_boundaries, v_boundaries, k_centroids, v_centroids, k_scale_inv,
                v_scale_inv, slot_stride, vq_k_centroids, vq_v_centroids, ring_q, ring_s, ring_dst,
                counters, CS_PRE_ARGS);
        }));
    attrs["oscar_prefill_compress"] = py::cpp_function(torch::wrap_pybind_function(
        [mod](torch::Tensor key, torch::Tensor value, OptT k_mats, OptT v_mats,
              torch::Tensor kv_cache, torch::Tensor slot_mapping, torch::Tensor k_boundaries,
              torch::Tensor v_boundaries, torch::Tensor k_centroids, torch::Tensor v_centroids,
              torch::Tensor k_scale_inv, torch::Tensor v_scale_inv, int64_t slot_stride,
              OptT k_rot_out, OptT v_rot_out, OptT vq_k_centroids, OptT vq_v_centroids,
              OptT ring_q, OptT ring_s, OptT ring_dst, OptT pre_k_raw, OptT pre_v_raw,
              OptT pre_q_raw, OptT pre_q_out, OptT pre_q_norm_w, OptT pre_k_norm_w,
              int64_t pre_norm_mode, double pre_eps, OptT pre_positions, OptT pre_cos,
              OptT pre_sin, int64_t pre_rot_dim, OptT pre_q_rot_scale) {
            cs_host::oscar_prefill_compress(
                mod->ready(), key, value, k_mats, v_mats, kv_cache, slot_mapping, k_boundaries,
                v_boundaries, k_centroids, v_centroids, k_scale_inv, v_scale_inv, slot_stride,
                k_rot_out, v_rot_out, vq_k_centroids, vq_v_centroids, ring_q, ring_s, ring_dst,
                CS_PRE_ARGS);
        }));
    // The variant's constants, for tests and diagnostics (loads the module).
    attrs["preload"] = tkv_devmod::preload_entry(mod);
    attrs["meta"] = py::cpp_function([mod]() {
        const cs_host::Variant& v = mod->ready();
        py::dict d;
        const int* f = reinterpret_cast<const int*>(&v.m);
        int i = 0;
#define CS_META_NAME(name) d[#name] = f[i++];
        CS_META_FIELDS(CS_META_NAME)
#undef CS_META_NAME
        return d;
    });
    return py::module_::import("types").attr("SimpleNamespace")(**attrs);
}

}  // namespace tkv_compress_store_adapter

// Registered in the one launch module of a torch build (_tkv_launch_adapter.cpp).
inline void tkv_register_compress_store(py::module_ m)
{
    m.attr("META_ABI") = CS_META_ABI;
    m.def("bind", &tkv_compress_store_adapter::bind, "A fused compress-store device module's entry points (loaded on first call).",
          py::arg("path"));
}
