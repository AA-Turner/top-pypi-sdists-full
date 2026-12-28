// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// The torch side of the bf16 prefill (tkv/kernels/_devmod.py, ``bf16_host``): a
// module's kernels come from its device-only fatbin, loaded as a CUDA library,
// and run through _turbo_attn_bf16_host.h.
#pragma once

#include <torch/extension.h>
#include <torch/csrc/utils/pybind.h>

#include <memory>
#include <mutex>
#include <string>

#include "_tkv_devmod_library.h"
#include "_turbo_attn_bf16_host.h"

namespace tkv_bf16_adapter {

// bf16_paged_prefill_kernel<Loader, PAGED> in the unit's anonymous namespace:
// the last template argument tells the two roles apart.
inline bool is_role(const std::string& mangled, int role)
{
    if (role == kBf16Decode) return mangled.find(tkv_devmod::ident("bf16_decode_keys_kernel")) != std::string::npos;
    const size_t at = mangled.find(tkv_devmod::ident("bf16_paged_prefill_kernel") + "I");
    if (mangled.rfind("_ZN", 0) != 0 || at == std::string::npos) return false;
    return mangled.find(role == kBf16Paged ? "Lb1EE" : "Lb0EE", at) != std::string::npos;
}

struct Module : tkv_bf16::Variant {
    std::once_flag once;
    tkv_devmod::Library lib;

    const tkv_bf16::Variant& ready()
    {
        std::call_once(once, [this] {
            lib.file = file;
            lib.load();
            tkv_devmod::read_meta(lib, "_Z20tkv_bf16_meta_kernelIJ", TKV_BF16_META_END, &m);
            TORCH_CHECK(m.abi == TKV_BF16_META_ABI && m.params_bytes == (int)sizeof(Bf16Params),
                        "tkv bf16 prefill: ", file, " speaks meta ABI ", m.abi, " with ",
                        m.params_bytes, " argument bytes, this adapter ", TKV_BF16_META_ABI, " with ",
                        sizeof(Bf16Params), "; the two were built from different trees");
            for (int role = 0; role < (m.kv_fmt == 3 ? kBf16RoleCount : kBf16Decode); ++role)
                k[role] = lib.find([role](const std::string& nm) { return is_role(nm, role); },
                                   role == kBf16Paged  ? "the paged bf16 prefill"
                                   : role == kBf16Flat ? "the flat bf16 prefill"
                                                       : "the decode of a step's keys");
        });
        return *this;
    }
};

inline py::object bind(const std::string& path)
{
    auto mod = std::make_shared<Module>();
    mod->file = path;
    py::dict attrs;
    attrs["__file__"] = path;
    attrs["_module"] = mod;  // for _tkv_layer.h
    attrs["bf16_paged_prefill_forward"] = py::cpp_function(torch::wrap_pybind_function(
        [mod](torch::Tensor q, torch::Tensor k, torch::Tensor v,
              c10::optional<torch::Tensor> block_table, torch::Tensor cu_q, torch::Tensor cu_k,
              torch::Tensor out, c10::optional<torch::Tensor> lse, double softmax_scale, bool causal,
              int64_t window_left, int64_t window_right, c10::optional<torch::Tensor> sink,
              c10::optional<torch::Tensor> ancestor_mask, int64_t num_splits,
              c10::optional<torch::Tensor> o_accum, c10::optional<torch::Tensor> lse_accum,
              double softcap, c10::optional<torch::Tensor> alibi_slopes,
              c10::optional<torch::Tensor> rel_r, c10::optional<torch::Tensor> rel_p,
              double k_scale, double v_scale, c10::optional<torch::Tensor> k_norm,
              c10::optional<torch::Tensor> v_norm, c10::optional<torch::Tensor> k_tab,
              c10::optional<torch::Tensor> v_tab, c10::optional<torch::Tensor> k_lut,
              c10::optional<torch::Tensor> v_lut, c10::optional<torch::Tensor> fresh_k,
              c10::optional<torch::Tensor> fresh_v, c10::optional<torch::Tensor> cached_len,
              c10::optional<torch::Tensor> fresh_off, c10::optional<torch::Tensor> keys_out,
              c10::optional<torch::Tensor> values_out, int64_t key_first, int64_t key_count) {
            tkv_bf16::prefill_forward(mod->ready(), q, k, v, block_table, cu_q, cu_k, out, lse,
                                      softmax_scale, causal, window_left, window_right, sink,
                                      ancestor_mask, num_splits, o_accum, lse_accum, softcap,
                                      alibi_slopes, rel_r, rel_p, k_scale, v_scale,
                                      {k_norm, v_norm, k_tab, v_tab, k_lut, v_lut, fresh_k, fresh_v,
                                       cached_len, fresh_off, keys_out, values_out},
                                      {key_first, key_count});
        }));
    attrs["preload"] = tkv_devmod::preload_entry(mod);
    attrs["meta"] = py::cpp_function([mod]() {
        const int* f = reinterpret_cast<const int*>(&mod->ready().m);
        py::dict d;
        int i = 0;
#define TKV_BF16_META_NAME(name) d[#name] = f[i++];
        TKV_BF16_META_FIELDS(TKV_BF16_META_NAME)
#undef TKV_BF16_META_NAME
        return d;
    });
    return py::module_::import("types").attr("SimpleNamespace")(**attrs);
}

}  // namespace tkv_bf16_adapter

// Registered in the one launch module of a torch build (_tkv_launch_adapter.cpp).
inline void tkv_register_bf16(py::module_ m)
{
    py::class_<tkv_bf16_adapter::Module, std::shared_ptr<tkv_bf16_adapter::Module>>(m, "Module");
    m.attr("META_ABI") = TKV_BF16_META_ABI;
    m.def("bind", &tkv_bf16_adapter::bind,
          "A bf16 prefill device module's entry point (loaded on first call).", py::arg("path"));
}
