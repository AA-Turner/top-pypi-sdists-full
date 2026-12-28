// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// The int8 prefill's torch side, compiled once per torch build
// (tkv/kernels/_devmod.py, ``prefill_host``). A variant's kernels come from
// its device-only fatbin, built with no torch; this module loads it as a CUDA
// library and serves ``ni8_prefill_forward`` over the shared launch pipeline
// (_turbo_attn_int8_host.h), bound as a plain function with the in-process
// extension's signature. The decode family's twin is
// _turbo_attn_decode_adapter.h.
#pragma once

#include <torch/extension.h>
#include <torch/csrc/utils/pybind.h>
#include <cuda_runtime_api.h>

#include <memory>
#include <mutex>
#include <string>

#include "_tkv_devmod_library.h"
#include "_turbo_attn_int8_host.h"

namespace tkv_prefill_adapter {

// The kernels are in the translation unit's anonymous namespace, so their
// mangled names are nested (_ZN<namespace>...<len><name>E<params>); the meta
// marker is at namespace scope (_Z<len><name>IJ...).
bool is_kernel(const std::string& mangled, const char* name)
{
    const std::string id = tkv_devmod::ident(name);
    if (mangled.rfind("_Z" + id, 0) == 0) return true;
    return mangled.rfind("_ZN", 0) == 0 && mangled.find(id + "E") != std::string::npos;
}

const char* role_kernel(int role)
{
    switch (role) {
    case kNi8QuantizeQ: return "ni8_quantize_q_kernel";
    case kNi8Vmax: return "ni8_vmax_kernel";
    case kNi8Predecode: return "ni8_predecode_kernel";
    case kNi8Prefill: return "ni8_prefill_kernel";
    case kNi8PrefillPair: return "ni8_prefill_pair_kernel";
    case kNi8SparseTiles: return "ni8_sparse_tiles_kernel";
    case kNi8SparseMark: return "ni8_sparse_mark_kernel";
    case kNi8SparseScan: return "ni8_sparse_scan_kernel";
    }
    return "";
}

bool role_needed(const Ni8Meta& m, int role)
{
    switch (role) {
    case kNi8Predecode: return m.predec != 0;
    case kNi8Prefill: return m.pair == 0;
    case kNi8PrefillPair: return m.pair != 0;
    case kNi8SparseTiles: return m.sparse != 0;
    case kNi8SparseMark: return m.sparse != 0;
    case kNi8SparseScan: return m.sparse != 0 && m.predec != 0;
    default: return true;
    }
}

const char kMetaKernel[] = "_Z23ni8_prefill_meta_kernelIJ";

struct Module : ni8_host::Variant {
    std::once_flag once;
    tkv_devmod::Library lib;

    void load()
    {
        lib.file = file;
        lib.load();
        tkv_devmod::read_meta(lib, kMetaKernel, NI8_META_END, &m);
        TORCH_CHECK(m.abi == NI8_META_ABI, "tkv prefill: ", file, " speaks meta ABI ", m.abi,
                    ", this adapter ", NI8_META_ABI,
                    "; the module and this adapter were built from different trees");
        for (int role = 0; role < kNi8RoleCount; ++role) {
            if (!role_needed(m, role)) continue;
            const char* name = role_kernel(role);
            k.k[role] = lib.find([&](const std::string& nm) { return is_kernel(nm, name); }, name);
        }
    }

    const ni8_host::Variant& ready()
    {
        std::call_once(once, [this] { load(); });
        return *this;
    }
};

py::object bind(const std::string& path)
{
    auto mod = std::make_shared<Module>();
    mod->file = path;
    py::dict attrs;
    attrs["__file__"] = path;
    attrs["ni8_prefill_forward"] = py::cpp_function(torch::wrap_pybind_function(
        [mod](torch::Tensor q, torch::Tensor q_i8, torch::Tensor q_scale, torch::Tensor kv_cache,
              torch::Tensor block_table, torch::Tensor cu_q, torch::Tensor cu_k,
              torch::Tensor k_lut, torch::Tensor v_lut, torch::Tensor k_tab, torch::Tensor v_tab,
              double k_unit, double v_unit, torch::Tensor vmax,
              c10::optional<torch::Tensor> fresh_k, c10::optional<torch::Tensor> fresh_v,
              c10::optional<torch::Tensor> cached_len, c10::optional<torch::Tensor> fresh_off,
              torch::Tensor out, c10::optional<torch::Tensor> lse, int64_t num_kv_heads,
              int64_t k_packed_off, int64_t v_packed_off, int64_t k_norm_off,
              int64_t v_norm_off, double softmax_scale, bool causal, int64_t window_left,
              int64_t window_right, c10::optional<torch::Tensor> sink,
              c10::optional<torch::Tensor> ancestor_mask, int64_t num_splits,
              c10::optional<torch::Tensor> o_accum, c10::optional<torch::Tensor> lse_accum,
              c10::optional<torch::Tensor> prof, c10::optional<torch::Tensor> tile_counter,
              int64_t max_seqlen_k_bound, c10::optional<torch::Tensor> pd_scratch,
              bool fresh_s8, int64_t kv_lo, int64_t kv_hi, int64_t carry, int64_t phases,
              c10::optional<torch::Tensor> ring_q, c10::optional<torch::Tensor> ring_s,
              c10::optional<torch::Tensor> ring_tag, int64_t ring_w, int64_t ring_entries,
              c10::optional<torch::Tensor> ring_idx, double softcap,
              c10::optional<torch::Tensor> alibi_slopes, c10::optional<torch::Tensor> rel_r,
              c10::optional<torch::Tensor> rel_p, c10::optional<torch::Tensor> norm_q,
    c10::optional<torch::Tensor> norm_k, double norm_eps, c10::optional<torch::Tensor> rope_cos,
    c10::optional<torch::Tensor> rope_sin, int64_t mb_part, int64_t pool_splits,
    c10::optional<torch::Tensor> sp_ids, int64_t sp_bs) {
            ni8_host::prefill_forward(
                mod->ready(), q, q_i8, q_scale, kv_cache, block_table, cu_q, cu_k, k_lut, v_lut,
                k_tab, v_tab, k_unit, v_unit, vmax, fresh_k, fresh_v, cached_len, fresh_off, out,
                lse, num_kv_heads, k_packed_off, v_packed_off, k_norm_off, v_norm_off,
                softmax_scale, causal, window_left, window_right, sink, ancestor_mask, num_splits,
                o_accum, lse_accum, prof, tile_counter, max_seqlen_k_bound, pd_scratch, fresh_s8,
                kv_lo, kv_hi, carry, phases, ring_q, ring_s, ring_tag, ring_w, ring_entries,
                ring_idx, softcap, alibi_slopes, rel_r, rel_p, norm_q, norm_k, norm_eps, rope_cos, rope_sin, mb_part, pool_splits, sp_ids, sp_bs);
        }));
    // Resident mainloop CTAs per SM on a device (loads the module).
    attrs["ctas_per_sm"] = py::cpp_function(
        [mod](int64_t device) { return ni8_host::ctas_per_sm(mod->ready(), (int)device); });
    // The variant's constants, for tests and diagnostics (loads the module).
    attrs["preload"] = tkv_devmod::preload_entry(mod);
    attrs["_module"] = mod;  // for _prefill_bind.h
    attrs["meta"] = py::cpp_function([mod]() {
        const ni8_host::Variant& v = mod->ready();
        py::dict d;
        const int* f = reinterpret_cast<const int*>(&v.m);
        int i = 0;
#define NI8_META_NAME(name) d[#name] = f[i++];
        NI8_META_FIELDS(NI8_META_NAME)
#undef NI8_META_NAME
        return d;
    });
    return py::module_::import("types").attr("SimpleNamespace")(**attrs);
}

}  // namespace tkv_prefill_adapter

#include "_prefill_bind.h"

// Registered in the one launch module of a torch build (_tkv_launch_adapter.cpp).
inline void tkv_register_prefill(py::module_ m)
{
    m.attr("META_ABI") = NI8_META_ABI;
    py::class_<tkv_prefill_adapter::Module, std::shared_ptr<tkv_prefill_adapter::Module>>(m, "Module");
    tkv_prefill_adapter::register_planned(m);
    m.def("bind", &tkv_prefill_adapter::bind, "An int8 prefill device module's entry point (loaded on first call).",
          py::arg("path"));
}
