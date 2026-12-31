// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// The torch side of the auxiliary kernels (page-metadata, the prefill split
// combine, sparse top-k, the MLA gather-dequant and the trained-quant fused
// kernels), compiled once per torch build (tkv/kernels/_devmod.py,
// ``aux_host``). A module's kernels come from its device-only fatbin, built
// with no torch; this loads it as a CUDA library and serves its entry points
// over the shared launch pipeline (_tkv_aux_host.h), bound as plain functions
// with the in-process extension's signatures. One adapter for every family:
// each is a handful of launches, and a torch build compiles it once.
#pragma once

#include <torch/extension.h>
#include <torch/csrc/utils/pybind.h>
#include <cuda_runtime_api.h>

#include <cmath>
#include <memory>
#include <mutex>
#include <string>
#include <vector>

#include "_tkv_aux_host.h"
#include "_tkv_devmod_library.h"

namespace tkv_aux_adapter {

// A kernel at namespace scope (_Z<len><name>...) or in the translation
// unit's anonymous namespace (_ZN<namespace>...<len><name>E...).
bool is_kernel(const std::string& mangled, const char* name)
{
    const std::string id = tkv_devmod::ident(name);
    if (mangled.rfind("_Z" + id, 0) == 0) return true;
    return mangled.rfind("_ZN", 0) == 0 && mangled.find(id + "E") != std::string::npos;
}

const void* find_kernel(const tkv_devmod::Library& lib, const char* name)
{
    return lib.find([&](const std::string& nm) { return is_kernel(nm, name); }, name);
}

template <typename Meta>
void read_checked_meta(const tkv_devmod::Library& lib, const char* marker, Meta* m)
{
    tkv_devmod::read_meta(lib, marker, TKV_AUX_META_END, m);
    TORCH_CHECK(m->abi == TKV_AUX_META_ABI, "tkv aux: ", lib.file, " speaks meta ABI ", m->abi,
                ", this adapter ", TKV_AUX_META_ABI,
                "; the module and this adapter were built from different trees");
}

struct PageMetaModule : tkv_aux::PageMetaKernels {
    std::once_flag once;
    tkv_devmod::Library lib;

    const tkv_aux::PageMetaKernels& ready()
    {
        std::call_once(once, [this] {
            lib.file = file;
            lib.load();
            TkvPageMetaMeta m{};
            read_checked_meta(lib, "_Z29tkv_page_metadata_meta_kernelIJ", &m);
            k[kPmHeader] = find_kernel(lib, "compute_page_meta_header_kernel");
            k[kPmCopy] = find_kernel(lib, "compute_page_meta_copy_kernel");
            k[kPmPlan] = find_kernel(lib, "compute_decode_plan_kernel");
        });
        return *this;
    }
};

// A one-kernel module: its marker kernel's constants and its kernel.
template <typename Meta>
struct SingleModule : tkv_aux::Single<Meta> {
    std::once_flag once;
    tkv_devmod::Library lib;
    const char* marker = nullptr;
    const char* kernel = nullptr;

    const tkv_aux::Single<Meta>& ready()
    {
        std::call_once(once, [this] {
            lib.file = this->file;
            lib.load();
            read_checked_meta(lib, marker, &this->m);
            this->k[0] = find_kernel(lib, kernel);
        });
        return *this;
    }
};

template <typename Meta>
std::shared_ptr<SingleModule<Meta>> single(const std::string& path, const char* marker,
                                           const char* kernel)
{
    auto mod = std::make_shared<SingleModule<Meta>>();
    mod->file = path;
    mod->marker = marker;
    mod->kernel = kernel;
    return mod;
}

// The module's constants by field name, for tests and diagnostics (loads it).
template <typename Mod>
py::cpp_function meta_of(std::shared_ptr<Mod> mod,
                         std::vector<const char*> names)
{
    return py::cpp_function([mod, names]() {
        const auto& v = mod->ready();
        const int* f = reinterpret_cast<const int*>(&v.m);
        py::dict d;
        for (size_t i = 0; i < names.size(); ++i) d[names[i]] = f[i];
        return d;
    });
}

#define TKV_AUX_NAME(name) #name,

py::object namespace_of(py::dict attrs)
{
    return py::module_::import("types").attr("SimpleNamespace")(**attrs);
}

py::object bind_page_metadata(const std::string& path)
{
    auto mod = std::make_shared<PageMetaModule>();
    mod->file = path;
    py::dict attrs;
    attrs["__file__"] = path;
    attrs["compute_page_metadata"] = py::cpp_function(torch::wrap_pybind_function(
        [mod](torch::Tensor seq_lens, torch::Tensor block_table, torch::Tensor indptr,
              torch::Tensor indices, torch::Tensor lpl, int batch_size, int page_size,
              c10::optional<torch::Tensor> plan_opt, int num_splits) {
            tkv_aux::compute_page_metadata(mod->ready(), seq_lens, block_table, indptr, indices,
                                           lpl, batch_size, page_size, plan_opt, num_splits);
        }));
    attrs["compute_decode_plan"] = py::cpp_function(torch::wrap_pybind_function(
        [mod](torch::Tensor indptr, torch::Tensor lpl, torch::Tensor plan, int batch_size,
              int page_size, int num_splits) {
            tkv_aux::compute_decode_plan(mod->ready(), indptr, lpl, plan, batch_size, page_size,
                                         num_splits);
        }));
    attrs["preload"] = tkv_devmod::preload_entry(mod);
    return namespace_of(attrs);
}

// The compact kernel has one fatbin per (head dimension, page size), carrying
// both the split-KV verify kernel (role 0) and its PDL merge kernel (role 1).
struct CompactMeta {
    int abi, dim, page;
};

struct CompactModule : tkv_aux::Kernels<2> {
    std::once_flag once;
    tkv_devmod::Library lib;
    CompactMeta m{};

    const CompactModule& ready()
    {
        std::call_once(once, [this] {
            lib.file = file;
            lib.load();
            read_checked_meta(lib, "_Z23tkv_compact_meta_kernelIJ", &m);
            k[0] = find_kernel(lib, "compact_verify_strided");
            k[1] = find_kernel(lib, "compact_verify_merge");
        });
        return *this;
    }
};

py::object bind_compact_verify(const std::string& path)
{
    auto mod = std::make_shared<CompactModule>();
    mod->file = path;
    py::dict attrs;
    attrs["__file__"] = path;
    attrs["compact_verify"] = py::cpp_function(torch::wrap_pybind_function(
        [mod](torch::Tensor q, torch::Tensor cache, torch::Tensor kt, torch::Tensor vt,
              torch::Tensor table, torch::Tensor parts, torch::Tensor lse, torch::Tensor cu_k,
              int splits, float sm, float k_unit, float v_unit, c10::optional<torch::Tensor> rq,
              c10::optional<torch::Tensor> rs, c10::optional<torch::Tensor> tag, int w, int entries) {
            const auto& v = mod->ready();
            const int d = v.m.dim, page = v.m.page;
            const auto stream = c10::cuda::getCurrentCUDAStream();
            TORCH_CHECK(q.is_cuda() && q.get_device() == stream.device_index(),
                        "compact verify requires Q on the current CUDA device");
            auto check = [&](const torch::Tensor& x, torch::ScalarType dtype, const char* name) {
                TORCH_CHECK(x.device() == q.device() && x.scalar_type() == dtype && x.is_contiguous(),
                            "compact verify: expected contiguous ", name, " of type ", dtype,
                            " on ", q.device());
            };
            check(q, torch::kBFloat16, "Q");
            TORCH_CHECK(cache.device() == q.device() && cache.scalar_type() == torch::kUInt8,
                        "compact verify: expected uint8 cache on the query device");
            check(kt, torch::kInt16, "K lookup table");
            check(vt, torch::kInt16, "V lookup table");
            check(table, torch::kInt32, "page table");
            check(parts, torch::kFloat32, "partials");
            check(lse, torch::kFloat32, "LSE");
            check(cu_k, torch::kInt32, "cumulative lengths");
            TORCH_CHECK((d == 128 || d == 256) && (page == 4 || page == 128) &&
                        q.dim() == 3 &&
                        (q.size(0) == 2 || q.size(0) == 3 || q.size(0) == 4 || q.size(0) == 6 ||
                         q.size(0) == 8 || q.size(0) == 16) &&
                        q.size(1) == 4096 / d && q.size(2) == d,
                        "compact verify: incompatible query shape for this variant");
            const int t = q.size(0), heads = q.size(1);
            TORCH_CHECK(kt.numel() == 256 && vt.numel() == 256 &&
                        std::isfinite(sm) && std::isfinite(k_unit) && std::isfinite(v_unit) &&
                        k_unit > 0 && v_unit > 0, "compact verify: invalid VQ2 tables or scales");
            TORCH_CHECK(cache.dim() == 3 && cache.size(0) > 0 && cache.size(0) <= INT32_MAX / page &&
                        cache.size(1) == page && cache.size(2) == 2 * d + (page == 4 ? 16 : 8) &&
                        cache.stride(2) == 1 && cache.stride(1) == cache.size(2) &&
                        cache.stride(0) >= page * cache.size(2) && cache.stride(0) <= INT32_MAX &&
                        cache.stride(0) % 2 == 0 && uintptr_t(cache.data_ptr()) % 2 == 0,
                        "compact verify: expected canonical TKV4 cache for this variant");
            TORCH_CHECK(splits > 0 && splits <= 65535 && table.dim() == 2 && table.size(0) == 1 &&
                        table.size(1) > 0 && table.size(1) <= splits * 64 / page &&
                        table.stride(1) == 1 && table.stride(0) <= INT32_MAX &&
                        cu_k.dim() == 1 && cu_k.numel() == 2,
                        "compact verify: one sequence with at most 64 KV tokens per split");
            TORCH_CHECK(parts.sizes() == at::IntArrayRef({splits, t, heads, d}) &&
                        lse.sizes() == at::IntArrayRef({splits, t, heads}) &&
                        parts.numel() <= INT32_MAX && uintptr_t(parts.data_ptr()) % 8 == 0,
                        "compact verify: bad partial or LSE scratch");
            TORCH_CHECK((w == 0 || page == 128) && w >= -1 && rq.has_value() == (w != 0) && rs.has_value() == (w != 0) &&
                        tag.has_value() == (w != 0), "compact verify: incomplete ring");
            if (w != 0) {
                check(*rq, torch::kInt8, "ring values");
                check(*rs, torch::kFloat32, "ring scales");
                check(*tag, torch::kInt32, "ring tags");
                TORCH_CHECK(entries > 0 && entries <= INT32_MAX / (4 * d) && entries % 16 == 0 &&
                            rq->sizes() == at::IntArrayRef({2, entries, 2, d}) &&
                            rs->sizes() == at::IntArrayRef({2, entries, 2}) &&
                            tag->numel() >= entries + 65536 + (w < 0 ? 2048 : 0) &&
                            uintptr_t(rq->data_ptr()) % 4 == 0, "compact verify: bad ring geometry");
            }
            v.launch(0, dim3(2 * ((t * (heads / 2) + 63) / 64), splits), dim3(128), 0, stream.stream(),
                     q.data_ptr(), cache.data_ptr(), kt.data_ptr(), vt.data_ptr(), table.data_ptr(),
                     parts.data_ptr(), lse.data_ptr(), cu_k.data_ptr(), int(cache.stride(0)), t,
                     sm, k_unit, v_unit, rq ? rq->data_ptr() : nullptr, rs ? rs->data_ptr() : nullptr,
                     tag ? tag->data_ptr() : nullptr, w, entries);
        }));
    attrs["compact_verify_merge"] = py::cpp_function(torch::wrap_pybind_function(
        [mod](torch::Tensor parts, torch::Tensor lse, torch::Tensor out, int splits) {
            const auto& v = mod->ready();
            const int d = v.m.dim;
            const auto stream = c10::cuda::getCurrentCUDAStream();
            TORCH_CHECK(out.is_cuda() && out.get_device() == stream.device_index() &&
                        out.scalar_type() == torch::kBFloat16 && out.is_contiguous() &&
                        out.dim() == 3 && out.size(2) == d,
                        "compact verify merge: expected contiguous bf16 out (T, H, D)");
            const int t = out.size(0), heads = out.size(1);
            TORCH_CHECK(splits > 0 && splits <= 65535 &&
                        parts.device() == out.device() && parts.scalar_type() == torch::kFloat32 &&
                        parts.is_contiguous() &&
                        parts.sizes() == at::IntArrayRef({splits, t, heads, d}) &&
                        uintptr_t(parts.data_ptr()) % 16 == 0 &&
                        uintptr_t(out.data_ptr()) % 8 == 0 &&
                        lse.device() == out.device() && lse.scalar_type() == torch::kFloat32 &&
                        lse.is_contiguous() && lse.sizes() == at::IntArrayRef({splits, t, heads}),
                        "compact verify merge: bad partial or LSE scratch");
            v.launch(1, dim3(t * heads, d / 128), dim3(32), 0, stream.stream(),
                     parts.data_ptr(), lse.data_ptr(), out.data_ptr(), splits);
        }));
    attrs["meta"] = meta_of(mod, {"abi", "dim", "page"});
    attrs["preload"] = tkv_devmod::preload_entry(mod);
    return namespace_of(attrs);
}

py::object bind_split_combine(const std::string& path)
{
    auto mod = single<TkvCombineMeta>(path, "_Z29tkv_split_combine_meta_kernelIJ",
                                      "tq_prefill_split_combine_kernel");
    py::dict attrs;
    attrs["__file__"] = path;
    attrs["tq_prefill_split_combine"] = py::cpp_function(torch::wrap_pybind_function(
        [mod](torch::Tensor o_accum, torch::Tensor lse_accum, torch::Tensor out,
              c10::optional<torch::Tensor> lse_out, bool consume,
              c10::optional<torch::Tensor> sink) {
            tkv_aux::prefill_split_combine(mod->ready(), o_accum, lse_accum, out, lse_out,
                                           consume, sink);
        }));
    attrs["meta"] = meta_of(mod, {TKV_COMBINE_META_FIELDS(TKV_AUX_NAME)});
    // The kernel's handle, for a plan that launches it (_prefill_bind.h).
    attrs["kernel"] = py::cpp_function(
        [mod]() { return reinterpret_cast<uintptr_t>(mod->ready().k[0]); });
    attrs["preload"] = tkv_devmod::preload_entry(mod);
    return namespace_of(attrs);
}

struct RowsMmModule : tkv_aux::RowsMmVariant {
    std::once_flag once;
    tkv_devmod::Library lib;

    const tkv_aux::RowsMmVariant& ready()
    {
        std::call_once(once, [this] {
            lib.file = file;
            lib.load();
            read_checked_meta(lib, "_Z27tkv_rows_matmul_meta_kernelIJ", &m);
            // One template, told apart by its element type's mangled name and its tiles and row sets.
            const char* const type[] = {"13__nv_bfloat16", "6__half"};
            const char* const form[] = {"Li8ELi1E", "Li4ELi1E", "Li4ELi2E", "Li2E", "Li1E"};
            for (int f = 0; f < 5; ++f)
                for (int t = 0; t < 2; ++t) {
                    const std::string name =
                        (f >= 3 ? "27tkv_rows_matmul_long_kernelI" : "22tkv_rows_matmul_kernelI")
                        + std::string(type[t]) + form[f];
                    k[kRowsMmBf16 + 2 * f + t] = lib.find(
                        [&](const std::string& nm) { return nm.find(name) != std::string::npos; },
                        "tkv_rows_matmul_kernel");
                }
            k[kRelLogits] = find_kernel(lib, "tkv_rel_logits_kernel");
        });
        return *this;
    }
};

py::object bind_rows_matmul(const std::string& path)
{
    auto mod = std::make_shared<RowsMmModule>();
    mod->file = path;
    py::dict attrs;
    attrs["__file__"] = path;
    attrs["tkv_rows_matmul"] = py::cpp_function(torch::wrap_pybind_function(
        [mod](torch::Tensor x, torch::Tensor w, torch::Tensor out,
              c10::optional<torch::Tensor> gate, bool one_order) {
            tkv_aux::rows_matmul(mod->ready(), x, w, out, gate, one_order);
        }));
    attrs["tkv_rel_logits"] = py::cpp_function(torch::wrap_pybind_function(
        [mod](torch::Tensor factors, torch::Tensor table, torch::Tensor out) {
            tkv_aux::rel_logits(mod->ready(), factors, table, out);
        }));
    attrs["preload"] = tkv_devmod::preload_entry(mod);
    return namespace_of(attrs);
}

struct TopkModule : tkv_aux::TopkVariant {
    std::once_flag once;
    tkv_devmod::Library lib;

    const tkv_aux::TopkVariant& ready()
    {
        std::call_once(once, [this] {
            lib.file = file;
            lib.load();
            read_checked_meta(lib, "_Z27tkv_sparse_topk_meta_kernelIJ", &m);
            k[kTopkSelect] = find_kernel(lib, "tq_sparse_topk_kernel");
            k[kTopkIndexPlan] = find_kernel(lib, "tq_sparse_index_plan_kernel");
            k[kTopkIndexScore] = find_kernel(lib, "tq_sparse_index_score_kernel");
            k[kTopkIndexScoreRing] = find_kernel(lib, "tq_sparse_index_score_ring_kernel");
            k[kTopkIndexKeyStore] = find_kernel(lib, "tq_sparse_index_key_store_kernel");
            k[kTopkIndexScoreVerify] = find_kernel(lib, "tq_sparse_index_score_verify_kernel");
            k[kTopkIndexSelectVerify] = find_kernel(lib, "tq_sparse_index_select_verify_kernel");
            k[kTopkIndexMergeVerify] = find_kernel(lib, "tq_sparse_index_merge_verify_kernel");
            k[kTopkBuildUnionPages] = find_kernel(lib, "tq_build_union_pages_kernel");
        });
        return *this;
    }
};

py::object bind_sparse_topk(const std::string& path)
{
    auto mod = std::make_shared<TopkModule>();
    mod->file = path;
    py::dict attrs;
    attrs["__file__"] = path;
    attrs["tq_sparse_topk_ids"] = py::cpp_function(torch::wrap_pybind_function(
        [mod](torch::Tensor scores, c10::optional<torch::Tensor> valid, int64_t k, int64_t base,
              c10::optional<torch::Tensor> live, bool index_order,
              c10::optional<torch::Tensor> out) {
            return tkv_aux::sparse_topk_ids(mod->ready(), scores, valid, k, base, live,
                                            index_order, out);
        }));
    attrs["tq_sparse_index_plan"] = py::cpp_function(torch::wrap_pybind_function(
        [mod](torch::Tensor cu_seqlens_q, torch::Tensor seq_lens,
              c10::optional<torch::Tensor> held, std::vector<torch::Tensor> outs,
              int64_t num_tokens, int64_t page_size, int64_t k, int64_t group) {
            tkv_aux::sparse_index_plan(mod->ready(), cu_seqlens_q, seq_lens, held, outs,
                                       num_tokens, page_size, k, group);
        }));
    attrs["tq_sparse_index_score"] = py::cpp_function(torch::wrap_pybind_function(
        [mod](std::vector<c10::optional<torch::Tensor>> tensors, std::vector<double> floats,
              std::vector<int64_t> ints) {
            tkv_aux::sparse_index_score(mod->ready(), tensors, floats, ints);
        }));
    attrs["tq_sparse_index_key_store"] = py::cpp_function(torch::wrap_pybind_function(
        [mod](std::vector<c10::optional<torch::Tensor>> tensors, std::vector<int64_t> ints) {
            tkv_aux::sparse_index_key_store(mod->ready(), tensors, ints);
        }));
    attrs["tq_build_union_pages"] = py::cpp_function(torch::wrap_pybind_function(
        [mod](torch::Tensor selected_ids, torch::Tensor block_table, torch::Tensor seq_len,
              torch::Tensor union_pages, torch::Tensor page_token_mask, torch::Tensor indptr,
              torch::Tensor last_page_len, torch::Tensor num_union, int64_t page_size) {
            tkv_aux::build_union_pages(mod->ready(), selected_ids, block_table, seq_len,
                                       union_pages, page_token_mask, indptr, last_page_len,
                                       num_union, page_size);
        }));
    attrs["meta"] = py::cpp_function([mod]() {
        const auto& v = mod->ready();
        const int* f = reinterpret_cast<const int*>(&v.m);
        const char* names[] = {TKV_TOPK_META_FIELDS(TKV_AUX_NAME)};
        py::dict d;
        for (size_t i = 0; i < sizeof(names) / sizeof(names[0]); ++i) d[names[i]] = f[i];
        return d;
    });
    attrs["preload"] = tkv_devmod::preload_entry(mod);
    return namespace_of(attrs);
}

py::object bind_mla_gather(const std::string& path)
{
    auto mod = single<TkvMlaGatherMeta>(path, "_Z26tkv_mla_gather_meta_kernelIJ",
                                        "tq_gather_and_dequant_mla_kernel");
    py::dict attrs;
    attrs["__file__"] = path;
    attrs["tq_gather_and_dequant_mla"] = py::cpp_function(torch::wrap_pybind_function(
        [mod](torch::Tensor src_cache, torch::Tensor block_table, torch::Tensor cu_seq_lens,
              torch::Tensor token_to_seq, c10::optional<torch::Tensor> seq_starts,
              torch::Tensor k_centroids, int64_t num_tokens, int64_t block_size) {
            return tkv_aux::gather_and_dequant_mla(mod->ready(), src_cache, block_table,
                                                   cu_seq_lens, token_to_seq, seq_starts,
                                                   k_centroids, num_tokens, block_size);
        }));
    attrs["meta"] = meta_of(mod, {TKV_MLA_GATHER_META_FIELDS(TKV_AUX_NAME)});
    attrs["preload"] = tkv_devmod::preload_entry(mod);
    return namespace_of(attrs);
}

py::object bind_pooled_compress_store(const std::string& path)
{
    auto mod = single<TkvPooledMeta>(path, "_Z25tkv_pooled_cs_meta_kernelIJ",
                                     "fused_pooled_compress_store_kernel");
    py::dict attrs;
    attrs["__file__"] = path;
    attrs["fused_pooled_compress_store"] = py::cpp_function(torch::wrap_pybind_function(
        [mod](torch::Tensor pool_kv, torch::Tensor pool_score, torch::Tensor norm_weight,
              torch::Tensor cos_table, torch::Tensor sin_table, torch::Tensor entry_pos,
              torch::Tensor dst_row, torch::Tensor dst_slot, torch::Tensor valid,
              torch::Tensor store, double eps) {
            tkv_aux::pooled_compress_store(mod->ready(), pool_kv, pool_score, norm_weight,
                                           cos_table, sin_table, entry_pos, dst_row, dst_slot,
                                           valid, store, eps);
        }));
    attrs["meta"] = meta_of(mod, {TKV_POOLED_META_FIELDS(TKV_AUX_NAME)});
    attrs["preload"] = tkv_devmod::preload_entry(mod);
    return namespace_of(attrs);
}

py::object bind_rope_hadamard_fp4(const std::string& path)
{
    auto mod = single<TkvRhfp4Meta>(path, "_Z21tkv_rhfp4_meta_kernelIJ",
                                    "fused_rope_hadamard_fp4_kernel");
    py::dict attrs;
    attrs["__file__"] = path;
    attrs["fused_rope_hadamard_fp4"] = py::cpp_function(torch::wrap_pybind_function(
        [mod](torch::Tensor q, torch::Tensor cos_table, torch::Tensor sin_table,
              torch::Tensor positions, torch::Tensor out) {
            tkv_aux::rope_hadamard_fp4(mod->ready(), q, cos_table, sin_table, positions, out);
        }));
    attrs["meta"] = meta_of(mod, {TKV_RHFP4_META_FIELDS(TKV_AUX_NAME)});
    attrs["preload"] = tkv_devmod::preload_entry(mod);
    return namespace_of(attrs);
}

}  // namespace tkv_aux_adapter

// Registered in the one launch module of a torch build (_tkv_launch_adapter.cpp).
inline void tkv_register_aux(py::module_ m)
{
    m.attr("META_ABI") = TKV_AUX_META_ABI;
    m.def("bind_page_metadata", &tkv_aux_adapter::bind_page_metadata,
          "A page-metadata device module's entry points (loaded on first call).", py::arg("path"));
    m.def("bind_compact_verify", &tkv_aux_adapter::bind_compact_verify,
          "A compact verify device module's entry point.", py::arg("path"));
    m.def("bind_split_combine", &tkv_aux_adapter::bind_split_combine,
          "A prefill split-combine device module's entry point (loaded on first call).",
          py::arg("path"));
    m.def("bind_rows_matmul", &tkv_aux_adapter::bind_rows_matmul,
          "A row matmul device module's entry point (loaded on first call).", py::arg("path"));
    m.def("bind_sparse_topk", &tkv_aux_adapter::bind_sparse_topk,
          "A sparse top-k device module's entry point (loaded on first call).", py::arg("path"));
    m.def("bind_mla_gather", &tkv_aux_adapter::bind_mla_gather,
          "An MLA gather-dequant device module's entry point (loaded on first call).",
          py::arg("path"));
    m.def("bind_pooled_compress_store", &tkv_aux_adapter::bind_pooled_compress_store,
          "A pooled compress-store device module's entry point (loaded on first call).",
          py::arg("path"));
    m.def("bind_rope_hadamard_fp4", &tkv_aux_adapter::bind_rope_hadamard_fp4,
          "An indexer RoPE + Hadamard + FP4 device module's entry point (loaded on first call).",
          py::arg("path"));
}
