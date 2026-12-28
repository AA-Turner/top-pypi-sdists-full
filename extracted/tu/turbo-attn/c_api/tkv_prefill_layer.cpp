// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City
//
// Standalone C++/CUDA Prefill (BF16 + INT8) & BoundLayer host pipeline for libtkv.so.
// Zero Python, zero PyTorch: reuses the existing pure-C++ prefill meta/params/emit
// headers and device-only fatbins with persistent GPU arena scratch.

#include "tkv.h"
#include "tkv_devmod.hpp"

#include <cuda_runtime_api.h>

#include <algorithm>
#include <atomic>
#include <cstdint>
#include <cstring>
#include <memory>
#include <mutex>
#include <string>
#include <vector>

#include "_prefill_emit.h"
#include "_turbo_attn_bf16_meta.h"
#include "_turbo_attn_bf16_params.h"
#include "_turbo_attn_int8_meta.h"

namespace {

constexpr float kLog2e = 1.4426950408889634f;

template <typename Fn>
tkv_status_t guard(Fn&& fn)
{
    tkv_internal::clear_error();
    try {
        fn();
        return TKV_OK;
    } catch (const tkv_internal::Error& e) {
        tkv_internal::set_error(e.what());
        return e.code;
    } catch (const std::exception& e) {
        tkv_internal::set_error(e.what());
        return TKV_ERR_INTERNAL;
    }
}

// ── BF16 prefill role matching (mirrors _turbo_attn_bf16_adapter.h) ──

bool bf16_is_role(const std::string& mangled, int role)
{
    if (role == kBf16Decode)
        return mangled.find(tkv_internal::ident("bf16_decode_keys_kernel")) != std::string::npos;
    const size_t at = mangled.find(tkv_internal::ident("bf16_paged_prefill_kernel") + "I");
    if (mangled.rfind("_ZN", 0) != 0 || at == std::string::npos) return false;
    return mangled.find(role == kBf16Paged ? "Lb1EE" : "Lb0EE", at) != std::string::npos;
}

size_t bf16_decode_smem(const TkvBf16Meta& m)
{
    auto levels = [](int width, bool pairs) {
        return pairs ? (4 << (2 * width)) : (width <= 4 ? 0 : (2 << width));
    };
    return (size_t)(levels(m.bw_k, m.pair_k != 0) + levels(m.bw_v, m.pair_v != 0));
}

// ── INT8 prefill role matching (mirrors _turbo_attn_int8_adapter.h) ──

bool ni8_is_kernel(const std::string& mangled, const char* name)
{
    const std::string id = tkv_internal::ident(name);
    if (mangled.rfind("_Z" + id, 0) == 0) return true;
    return mangled.rfind("_ZN", 0) == 0 && mangled.find(id + "E") != std::string::npos;
}

const char* ni8_role_kernel(int role)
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
    default: return "";
    }
}

bool ni8_role_needed(const Ni8Meta& m, int role)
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

}  // namespace

struct tkv_prefill_bf16_mod {
    tkv_internal::Library lib;
    TkvBf16Meta m{};
    const void* k[kBf16RoleCount] = {};
    mutable std::atomic<bool> checked[kBf16RoleCount] = {};
    mutable std::atomic<uint64_t> smem_allowed[kBf16RoleCount] = {};
};

struct tkv_prefill_int8_mod {
    tkv_internal::Library lib;
    Ni8Meta m{};
    const void* k[kNi8RoleCount] = {};
    mutable std::atomic<bool> checked[kNi8RoleCount] = {};
    mutable std::atomic<bool> attr_set{false};
    mutable std::atomic<int> sm_count{0};
    mutable std::atomic<int> resident{0};
    mutable std::atomic<int> allowed[kNi8RoleCount] = {};

    // Persistent GPU scratch arena for ni8_emit::Out::take<T> (zero per-call cudaMalloc)
    std::mutex arena_mu;
    uint8_t* arena_ptr = nullptr;
    size_t arena_cap = 0;

    ~tkv_prefill_int8_mod()
    {
        if (arena_ptr) {
            (void)cudaFree(arena_ptr);
            arena_ptr = nullptr;
        }
    }

    uint8_t* ensure_arena(size_t need_bytes)
    {
        if (need_bytes <= arena_cap) return arena_ptr;
        if (arena_ptr) {
            (void)cudaFree(arena_ptr);
            arena_ptr = nullptr;
            arena_cap = 0;
        }
        size_t alloc = std::max<size_t>(need_bytes, 64 * 1024);
        TKV_CUDA_CHECK(cudaMalloc(reinterpret_cast<void**>(&arena_ptr), alloc));
        arena_cap = alloc;
        return arena_ptr;
    }
};

namespace {

int ni8_ctas_per_sm_impl(tkv_prefill_int8_mod* mod, int device)
{
    const int role = mod->m.pair ? kNi8PrefillPair : kNi8Prefill;
    const void* kern = mod->k[role];
    int prev = -1;
    (void)cudaGetDevice(&prev);
    if (prev != device) TKV_CUDA_CHECK(cudaSetDevice(device));
    if (!mod->attr_set.load(std::memory_order_acquire)) {
        (void)cudaFuncSetAttribute(kern, cudaFuncAttributeMaxDynamicSharedMemorySize,
                                   mod->m.smem_bytes);
        mod->attr_set.store(true, std::memory_order_release);
    }
    int n = 0;
    cudaError_t err = cudaOccupancyMaxActiveBlocksPerMultiprocessor(
        &n, kern, mod->m.nthreads, mod->m.smem_bytes);
    if (prev != device) (void)cudaSetDevice(prev);
    TKV_CHECK(err == cudaSuccess, TKV_ERR_CUDA,
              std::string("ni8 occupancy query failed: ") + cudaGetErrorString(err));
    return n;
}

// Torch-free ni8_emit::Out adapter using persistent arena scratch + tkv_internal::launch_kernel.
struct NativeNi8Out {
    struct Grid {
        unsigned x, y, z;
    };
    tkv_prefill_int8_mod* mod;
    cudaStream_t stream;
    int device;
    size_t arena_off = 0;

    template <typename T>
    T* take(int64_t count, const char*)
    {
        static_assert(sizeof(T) == 4, "a call's buffers hold 32-bit words");
        const size_t bytes = ((size_t)count * sizeof(T) + 255u) & ~size_t(255u);
        uint8_t* base = mod->ensure_arena(arena_off + bytes);
        T* ptr = reinterpret_cast<T*>(base + arena_off);
        arena_off += bytes;
        return ptr;
    }

    void allow(int role, size_t smem)
    {
        const bool mainloop = (role == kNi8Prefill || role == kNi8PrefillPair);
        if (mainloop) {
            if (mod->attr_set.load(std::memory_order_acquire)) return;
            (void)cudaFuncSetAttribute(mod->k[role], cudaFuncAttributeMaxDynamicSharedMemorySize,
                                       (int)smem);
            mod->attr_set.store(true, std::memory_order_release);
            return;
        }
        if (smem <= 48 * 1024) return;
        std::atomic<int>& al = mod->allowed[role];
        if (al.load(std::memory_order_acquire) >= (int)smem) return;
        int optin = 0;
        (void)cudaDeviceGetAttribute(&optin, cudaDevAttrMaxSharedMemoryPerBlockOptin, device);
        TKV_CHECK(smem + 64 <= (size_t)optin, TKV_ERR_CUDA, "smem exceeds device opt-in limit");
        if (cudaFuncSetAttribute(mod->k[role], cudaFuncAttributeMaxDynamicSharedMemorySize,
                                 (int)smem) == cudaSuccess) {
            al.store((int)smem, std::memory_order_release);
        }
    }

    template <typename... A>
    void launch(int role, Grid g, Grid b, size_t smem, A... args)
    {
        allow(role, smem);
        tkv_internal::launch_kernel(mod->k[role], mod->checked[role], mod->lib.file.c_str(), role,
                                    dim3(g.x, g.y, g.z), dim3(b.x, b.y, b.z), smem, stream,
                                    args...);
    }

    template <typename... A>
    void clear(int role, Grid g, Grid b, size_t smem, A... args)
    {
        tkv_internal::launch_kernel(mod->k[role], mod->checked[role], mod->lib.file.c_str(), role,
                                    dim3(g.x, g.y, g.z), dim3(b.x, b.y, b.z), smem, stream,
                                    args...);
    }
};

// ── Pure-C++ BoundLayer (mirrors _tkv_layer.h without py::object or libtorch) ──

struct LayerWhole {
    int64_t seqs;
    int64_t rows;
    int64_t max_kv;
    tkv_bound_t* bound;  // non-owning (caller owns tkv_bound_t lifetime)
};

struct LayerPromptsBf16 {
    tkv_prefill_bf16_mod_t* mod = nullptr;
    int64_t below_kv = 0;
    int64_t max_rows = 0;
    int64_t max_seqs = 0;
    tkv_prefill_bf16_args_t tmpl{};
    tkv_bound_t* before = nullptr;
    tkv_bound_t* after = nullptr;
};

struct LayerShape {
    int64_t rows = 0;
    int64_t max_kv = 0;
    int64_t each = 0;
    bool prompts = false;
};

LayerShape layer_shape_of(const tkv_step_t& s)
{
    LayerShape out;
    bool same = s.seqs > 0;
    out.prompts = s.seqs > 0 && s.verify_seqs == 0;
    for (int64_t i = 0; i < s.seqs; ++i) {
        out.rows += s.q_lens[i];
        out.max_kv = std::max(out.max_kv, s.kv_lens[i]);
        same &= (s.q_lens[i] == s.q_lens[0]);
        out.prompts &= (s.q_lens[i] == s.kv_lens[i]);
    }
    if (same && (s.q_lens[0] == 1 || s.verify_seqs == s.seqs)) out.each = s.q_lens[0];
    return out;
}

const LayerWhole* layer_whole_for(const std::vector<LayerWhole>& held, int64_t seqs, int64_t rows,
                                  int64_t max_kv)
{
    const LayerWhole* best = nullptr;
    for (const auto& w : held) {
        if (w.seqs == seqs && w.rows == rows && w.max_kv >= max_kv
            && (best == nullptr || w.max_kv < best->max_kv)) {
            best = &w;
        }
    }
    return best;
}

}  // namespace

struct tkv_layer {
    tkv_bound_t* store = nullptr;
    std::vector<LayerWhole> whole;
    std::unique_ptr<LayerPromptsBf16> prompts;
};

extern "C" {

// ── BF16 Prefill C API ──

TKV_API tkv_status_t tkv_prefill_bf16_mod_load(const char* fatbin_path,
                                               tkv_prefill_bf16_mod_t** out_mod)
{
    return guard([&] {
        TKV_CHECK(fatbin_path && out_mod, TKV_ERR_INVALID_ARG, "null prefill_bf16_mod_load args");
        auto mod = std::make_unique<tkv_prefill_bf16_mod>();
        mod->lib.load(fatbin_path);
        tkv_internal::read_meta(mod->lib, "_Z20tkv_bf16_meta_kernelIJ", TKV_BF16_META_END, &mod->m);
        TKV_CHECK(mod->m.abi == TKV_BF16_META_ABI && mod->m.params_bytes == (int)sizeof(Bf16Params),
                  TKV_ERR_UNSUPPORTED, "bf16 prefill fatbin ABI or Bf16Params size mismatch");
        const int roles = (mod->m.kv_fmt == 3) ? kBf16RoleCount : kBf16Decode;
        for (int r = 0; r < roles; ++r) {
            mod->k[r] = mod->lib.find(
                [r](const std::string& nm) { return bf16_is_role(nm, r); },
                r == kBf16Paged ? "bf16_paged" : (r == kBf16Flat ? "bf16_flat" : "bf16_decode"));
        }
        *out_mod = mod.release();
    });
}

TKV_API void tkv_prefill_bf16_mod_destroy(tkv_prefill_bf16_mod_t* mod) { delete mod; }

TKV_API tkv_status_t tkv_prefill_bf16_get_meta(const tkv_prefill_bf16_mod_t* mod,
                                               tkv_prefill_bf16_meta_t* out_meta)
{
    return guard([&] {
        TKV_CHECK(mod && out_meta, TKV_ERR_INVALID_ARG, "null prefill_bf16_get_meta args");
        static_assert(sizeof(tkv_prefill_bf16_meta_t) == sizeof(TkvBf16Meta),
                      "tkv_prefill_bf16_meta_t layout mismatch");
        std::memcpy(out_meta, &mod->m, sizeof(TkvBf16Meta));
    });
}

TKV_API tkv_status_t tkv_attn_prefill_bf16(tkv_prefill_bf16_mod_t* mod,
                                           const tkv_prefill_bf16_args_t* a,
                                           tkv_stream_t stream)
{
    return guard([&] {
        TKV_CHECK(mod && a, TKV_ERR_INVALID_ARG, "null attn_prefill_bf16 args");
        TKV_CHECK(a->struct_size == sizeof(tkv_prefill_bf16_args_t), TKV_ERR_ABI_MISMATCH,
                  "tkv_prefill_bf16_args_t struct_size mismatch");
        TKV_CHECK(a->q && a->k && a->v && a->cu_q && a->cu_k && a->out,
                  TKV_ERR_INVALID_ARG, "null attn_prefill_bf16 tensor args");
        if (a->total_q <= 0 || a->num_seqs <= 0) return;
        TKV_CHECK(a->num_kv_heads > 0 && a->num_q_heads % a->num_kv_heads == 0,
                  TKV_ERR_INVALID_ARG, "num_q_heads must be divisible by num_kv_heads");

        const int gqa = a->num_q_heads / a->num_kv_heads;
        const bool is_paged = (a->block_table != nullptr);

        Bf16Params p{};
        p.q = static_cast<const uint8_t*>(a->q);
        p.k = static_cast<const uint8_t*>(a->k);
        p.v = static_cast<const uint8_t*>(a->v);
        p.block_table = a->block_table;
        p.cu_q = a->cu_q;
        p.cu_k = a->cu_k;
        p.out = static_cast<uint8_t*>(a->out);
        p.lse = a->lse;
        p.o_accum = a->o_accum;
        p.lse_accum = a->lse_accum;

        p.q_tok_bytes = a->q_tok_bytes;
        p.q_head_bytes = a->q_head_bytes;
        p.out_tok_bytes = a->out_tok_bytes;
        p.out_head_bytes = a->out_head_bytes;
        if (is_paged) {
            p.k_page_bytes = a->k_page_bytes;
            p.k_tok_bytes = a->k_tok_bytes;
            p.k_head_bytes = a->k_head_bytes;
            p.v_page_bytes = a->v_page_bytes;
            p.v_tok_bytes = a->v_tok_bytes;
            p.v_head_bytes = a->v_head_bytes;
            p.bt_row_stride = a->bt_row_stride;
            p.page_size = a->page_size;
            if (p.page_size > 0 && (p.page_size & (p.page_size - 1)) == 0) {
                int sh = 0;
                while ((1 << sh) < p.page_size) ++sh;
                p.page_shift = sh;
                p.page_mask = p.page_size - 1;
            } else {
                p.page_shift = -1;
                p.page_mask = 0;
            }
        } else {
            p.k_page_bytes = 0;
            p.k_tok_bytes = a->k_tok_bytes;
            p.k_head_bytes = a->k_head_bytes;
            p.v_page_bytes = 0;
            p.v_tok_bytes = a->v_tok_bytes;
            p.v_head_bytes = a->v_head_bytes;
            p.bt_row_stride = 0;
            p.page_size = 1;
            p.page_shift = 0;
            p.page_mask = 0;
        }

        p.num_q_heads = a->num_q_heads;
        p.num_kv_heads = a->num_kv_heads;
        p.gqa = gqa;
        p.num_seqs = a->num_seqs;
        p.num_m_blocks = (a->total_q * gqa) / mod->m.tile_m + a->num_seqs;
        p.num_splits = std::max(1, a->num_splits);
        p.q_rows_total = a->total_q * a->num_q_heads;

        p.causal = a->causal ? 1 : 0;
        p.wsl = a->window_left;
        p.wsr = a->window_right;
        p.scale_log2e = a->softmax_scale * kLog2e;
        p.softcap_l2 = a->softcap * kLog2e;
        p.inv_softcap_l2 = (a->softcap > 0.0f) ? (1.0f / p.softcap_l2) : 0.0f;
        p.alibi_slopes = a->alibi_slopes;
        p.rel_r = a->rel_r;
        p.rel_p = a->rel_p;
        p.rel_e = a->rel_e;
        p.sink = a->sink;
        p.sink_tok = a->sink_tok;
        p.ancestor = a->ancestor_mask;
        p.ancestor_m = a->ancestor_m;
        p.ancestor_seq_stride = a->ancestor_seq_stride;
        p.k_scale = a->k_scale;
        p.v_scale = a->v_scale;
        if (a->key_count > 0) {
            p.key_first = a->key_first;
            p.key_count = a->key_count;
            if (!is_paged) {
                p.k -= a->key_first * p.k_tok_bytes;
                p.v -= a->key_first * p.v_tok_bytes;
            }
        }
        if (mod->m.kv_fmt == 3) {
            p.codec.k_norm = static_cast<const uint8_t*>(a->k_norm);
            p.codec.v_norm = static_cast<const uint8_t*>(a->v_norm);
            p.codec.k_norm_page_bytes = a->k_norm_page_bytes;
            p.codec.k_norm_tok_bytes = a->k_norm_tok_bytes;
            p.codec.k_norm_head_bytes = a->k_norm_head_bytes;
            p.codec.v_norm_page_bytes = a->v_norm_page_bytes;
            p.codec.v_norm_tok_bytes = a->v_norm_tok_bytes;
            p.codec.v_norm_head_bytes = a->v_norm_head_bytes;
            p.codec.k_lut = a->k_lut;
            p.codec.v_lut = a->v_lut;
            if (a->k_tab_host) std::memcpy(p.codec.k_tab, a->k_tab_host, sizeof(p.codec.k_tab));
            if (a->v_tab_host) std::memcpy(p.codec.v_tab, a->v_tab_host, sizeof(p.codec.v_tab));
            p.codec.fresh_k = static_cast<const uint8_t*>(a->fresh_k);
            p.codec.fresh_v = static_cast<const uint8_t*>(a->fresh_v);
            p.codec.fresh_tok_bytes = a->fresh_tok_bytes;
            p.codec.fresh_head_bytes = a->fresh_head_bytes;
            p.codec.cached_len = a->cached_len;
            p.codec.fresh_off = a->fresh_off;
        }

        cudaStream_t cu_stream = static_cast<cudaStream_t>(stream);
        if (a->keys_out && a->values_out && a->decode_rows > 0) {
            TKV_CHECK(mod->m.kv_fmt == 3 && mod->k[kBf16Decode] != nullptr, TKV_ERR_UNSUPPORTED,
                      "bf16 decode keys requires kv_fmt == 3 module");
            const Bf16Shared shared{p, static_cast<uint8_t*>(a->keys_out),
                                    static_cast<uint8_t*>(a->values_out)};
            tkv_internal::launch_kernel(
                mod->k[kBf16Decode], mod->checked[kBf16Decode], mod->lib.file.c_str(), kBf16Decode,
                dim3((unsigned)((a->decode_rows + 63) / 64), (unsigned)p.num_kv_heads),
                dim3((unsigned)tkv_bf16::shape_of(mod->m.head_dim).threads),
                bf16_decode_smem(mod->m), cu_stream, shared);
            return;
        }

        const int role = is_paged ? kBf16Paged : kBf16Flat;
        if (mod->m.smem > 48 * 1024) {
            int dev = 0;
            (void)cudaGetDevice(&dev);
            const uint64_t bit = (dev >= 0 && dev < 64) ? (1ull << dev) : 0ull;
            if (bit == 0 || !(mod->smem_allowed[role].load(std::memory_order_acquire) & bit)) {
                TKV_CUDA_CHECK(cudaFuncSetAttribute(
                    mod->k[role], cudaFuncAttributeMaxDynamicSharedMemorySize, mod->m.smem));
                mod->smem_allowed[role].fetch_or(bit, std::memory_order_release);
            }
        }
        tkv_internal::launch_kernel(
            mod->k[role], mod->checked[role], mod->lib.file.c_str(), role,
            dim3((unsigned)(p.num_kv_heads * p.num_m_blocks), (unsigned)p.num_splits),
            dim3((unsigned)mod->m.threads), (size_t)mod->m.smem, cu_stream, p);
    });
}

// ── INT8 Prefill C API ──

TKV_API tkv_status_t tkv_prefill_int8_mod_load(const char* fatbin_path,
                                               tkv_prefill_int8_mod_t** out_mod)
{
    return guard([&] {
        TKV_CHECK(fatbin_path && out_mod, TKV_ERR_INVALID_ARG, "null prefill_int8_mod_load args");
        auto mod = std::make_unique<tkv_prefill_int8_mod>();
        mod->lib.load(fatbin_path);
        tkv_internal::read_meta(mod->lib, "_Z23ni8_prefill_meta_kernelIJ", NI8_META_END, &mod->m);
        TKV_CHECK(mod->m.abi == NI8_META_ABI, TKV_ERR_UNSUPPORTED,
                  "int8 prefill fatbin ABI mismatch");
        for (int role = 0; role < kNi8RoleCount; ++role) {
            if (!ni8_role_needed(mod->m, role)) continue;
            const char* name = ni8_role_kernel(role);
            mod->k[role] = mod->lib.find(
                [name](const std::string& nm) { return ni8_is_kernel(nm, name); }, name);
        }
        *out_mod = mod.release();
    });
}

TKV_API void tkv_prefill_int8_mod_destroy(tkv_prefill_int8_mod_t* mod) { delete mod; }

TKV_API tkv_status_t tkv_prefill_int8_get_meta(const tkv_prefill_int8_mod_t* mod,
                                               tkv_prefill_int8_meta_t* out_meta)
{
    return guard([&] {
        TKV_CHECK(mod && out_meta, TKV_ERR_INVALID_ARG, "null prefill_int8_get_meta args");
        static_assert(sizeof(tkv_prefill_int8_meta_t) == sizeof(Ni8Meta),
                      "tkv_prefill_int8_meta_t layout mismatch");
        std::memcpy(out_meta, &mod->m, sizeof(Ni8Meta));
    });
}

TKV_API tkv_status_t tkv_prefill_int8_ctas_per_sm(tkv_prefill_int8_mod_t* mod, int32_t device,
                                                  int32_t* out_ctas)
{
    return guard([&] {
        TKV_CHECK(mod && out_ctas, TKV_ERR_INVALID_ARG, "null prefill_int8_ctas_per_sm args");
        *out_ctas = ni8_ctas_per_sm_impl(mod, device);
    });
}

TKV_API tkv_status_t tkv_attn_prefill_int8(tkv_prefill_int8_mod_t* mod,
                                           const tkv_prefill_int8_args_t* a,
                                           tkv_stream_t stream)
{
    return guard([&] {
        TKV_CHECK(mod && a, TKV_ERR_INVALID_ARG, "null attn_prefill_int8 args");
        TKV_CHECK(a->struct_size == sizeof(tkv_prefill_int8_args_t), TKV_ERR_ABI_MISMATCH,
                  "tkv_prefill_int8_args_t struct_size mismatch");
        TKV_CHECK(a->q && a->cu_q && a->cu_k && a->out, TKV_ERR_INVALID_ARG,
                  "null attn_prefill_int8 tensor args");
        const int rows = a->total_q * a->num_q_heads;
        if (rows <= 0 || a->num_seqs <= 0) return;
        TKV_CHECK(a->num_kv_heads > 0 && a->num_q_heads % a->num_kv_heads == 0,
                  TKV_ERR_INVALID_ARG, "num_q_heads must be divisible by num_kv_heads");

        const Ni8Meta& m = mod->m;
        const bool fresh_build = (m.fresh != 0);
        const int gqa = a->num_q_heads / a->num_kv_heads;

        ni8_emit::Call c{};
        Ni8HostParams& f = c.fixed;
        if (!fresh_build) {
            const int64_t norm_stride =
                a->page_tail
                    ? (a->v_norm_off - a->k_norm_off + (a->num_kv_heads * 2 + 3) / 4 * 4)
                    : 0;
            const int64_t code_stride = a->kv_row_stride - norm_stride;
            f.page_size = a->page_size;
            f.total_bytes = a->kv_row_stride;
            f.page_stride = a->kv_page_stride;
            f.k_packed_off = a->k_packed_off;
            f.v_packed_off = a->v_packed_off;
            f.k_norm_off = a->k_norm_off;
            f.v_norm_off = a->v_norm_off;
            f.code_stride = (int)code_stride;
            f.norm_pull = a->page_tail ? (int)(code_stride - norm_stride) : 0;
        } else {
            f.page_size = 1;
        }

        f.k_unit = a->k_unit;
        f.v_unit = a->v_unit;
        f.scale_log2e = a->softmax_scale * kLog2e;
        f.softcap_l2 = (a->softcap > 0.0f) ? (a->softcap * kLog2e) : 0.0f;
        f.inv_softcap_l2 = (a->softcap > 0.0f) ? (1.0f / f.softcap_l2) : 0.0f;

        f.q_bf16 = a->q;
        f.q_i8 = m.need_qscratch ? a->q_i8 : nullptr;
        f.q_scale = m.need_qscratch ? a->q_scale : nullptr;
        f.kv = fresh_build ? nullptr : a->kv_cache;
        f.block_table = fresh_build ? nullptr : a->block_table;
        f.cu_q = a->cu_q;
        f.cu_k = a->cu_k;
        f.k_lut = a->k_lut;
        f.v_lut = a->v_lut;
        f.k_tab = (m.prmt_k || m.rq_k || fresh_build) ? a->k_tab : nullptr;
        f.v_tab = (m.prmt_v || m.rq_v || fresh_build) ? a->v_tab : nullptr;
        f.vmax = m.need_vmax ? a->vmax : nullptr;
        f.fresh_k = a->fresh_k;
        f.fresh_v = a->fresh_v;
        f.cached_len = (a->fresh_k && !fresh_build) ? a->cached_len : nullptr;
        f.fresh_off = (a->fresh_k && !fresh_build) ? a->fresh_off : nullptr;
        f.total_fresh = a->fresh_rows;
        f.out = a->out;
        f.out_tok_stride = a->out_tok_stride;
        f.q_tok = a->q_tok_stride;
        f.kv_tok = fresh_build ? a->kv_tok_stride : 0;
        f.norm_q = a->norm_q;
        f.norm_k = a->norm_k;
        f.norm_eps = a->norm_eps;
        f.rope_cos = a->rope_cos;
        f.rope_sin = a->rope_sin;
        f.rope_tok = a->rope_tok;
        f.rope_pair = a->rope_pair;
        f.lse = a->lse;
        f.num_q_heads = a->num_q_heads;
        f.num_kv_heads = a->num_kv_heads;
        f.gqa = gqa;
        f.bt_row_stride = fresh_build ? 0 : a->bt_row_stride;
        f.causal = a->causal ? 1 : 0;
        f.wsl = a->window_left;
        f.wsr = a->window_right;
        f.sink = a->sink;
        f.sink_tok = a->sink_tok;
        f.ancestor = a->ancestor_mask;
        f.ancestor_m = a->ancestor_m;
        f.ancestor_seq_stride = a->ancestor_seq_stride;
        f.o_accum = (a->num_splits > 1) ? a->o_accum : nullptr;
        f.lse_accum = (a->num_splits > 1 || a->carry) ? a->lse_accum : nullptr;
        f.prof = reinterpret_cast<unsigned long long*>(a->prof);
        f.tile_counter = a->tile_counter;
        f.alibi_slopes = m.alibi ? a->alibi_slopes : nullptr;
        f.rel_r = m.relbias ? a->rel_r : nullptr;
        f.rel_p = (m.relbias == 1 || m.relbias == 3) ? a->rel_p : nullptr;
        f.rel_e = a->rel_e;

        if (m.ring) {
            f.ring_q = a->ring_q;
            f.ring_s = a->ring_s;
            f.ring_tag = a->ring_tag;
            f.ring_w = a->ring_w;
            f.ring_entries = a->ring_entries;
            f.ring_idx = a->ring_idx;
            f.num_seqs = a->num_seqs;
        }

        c.total_q = a->total_q;
        c.num_seqs = a->num_seqs;
        c.table_pages = fresh_build ? 0 : a->table_pages;
        c.cache_pages = fresh_build ? 0 : a->cache_pages;
        c.max_keys = a->max_seqlen_k_bound;
        c.fresh_rows = a->fresh_rows;
        c.fresh_s8 = a->fresh_s8;
        c.splits = std::max(1, a->num_splits);
        c.pool_splits = a->pool_splits;
        c.kv_lo = a->kv_lo;
        c.kv_hi = a->kv_hi;
        c.carry = a->carry;
        c.phases = a->phases ? a->phases : ni8_emit::kAll;
        c.mb_part = a->mb_part;

        int dev = 0;
        (void)cudaGetDevice(&dev);
        if (mod->sm_count.load(std::memory_order_relaxed) == 0) {
            int sms = 0;
            (void)cudaDeviceGetAttribute(&sms, cudaDevAttrMultiProcessorCount, dev);
            mod->sm_count.store(sms, std::memory_order_relaxed);
        }
        c.sms = mod->sm_count.load(std::memory_order_relaxed);
        if (c.pool_splits > 0) {
            if (mod->resident.load(std::memory_order_relaxed) == 0) {
                mod->resident.store(std::max(1, ni8_ctas_per_sm_impl(mod, dev)),
                                    std::memory_order_relaxed);
            }
            c.resident = mod->resident.load(std::memory_order_relaxed);
        }
        if (m.predec) {
            c.key_scratch = a->pd_scratch;
            c.key_scratch_bytes = a->pd_scratch_bytes;
        }
        if (m.sparse) {
            c.sparse_ids = a->sp_ids;
            c.sparse_k = a->sp_k;
            c.sparse_stride = a->sp_stride;
            c.sparse_block = a->sp_bs;
        }

        std::lock_guard<std::mutex> lk(mod->arena_mu);
        NativeNi8Out out{mod, static_cast<cudaStream_t>(stream), dev, 0};
        ni8_emit::emit(m, c, out);
    });
}

// ── Pure-C++ BoundLayer C API ──

TKV_API tkv_status_t tkv_layer_create(tkv_layer_t** out_layer)
{
    return guard([&] {
        TKV_CHECK(out_layer, TKV_ERR_INVALID_ARG, "null out_layer");
        *out_layer = new tkv_layer();
    });
}

TKV_API void tkv_layer_destroy(tkv_layer_t* layer) { delete layer; }

TKV_API tkv_status_t tkv_layer_add_whole(tkv_layer_t* layer, int64_t seqs, int64_t rows,
                                         int64_t max_kv, tkv_bound_t* bound)
{
    return guard([&] {
        TKV_CHECK(layer && seqs > 0 && rows > 0 && max_kv >= 0, TKV_ERR_INVALID_ARG,
                  "invalid layer_add_whole args");
        layer->whole.push_back(LayerWhole{seqs, rows, max_kv, bound});
    });
}

TKV_API tkv_status_t tkv_layer_set_store(tkv_layer_t* layer, tkv_bound_t* store_bound)
{
    return guard([&] {
        TKV_CHECK(layer, TKV_ERR_INVALID_ARG, "null layer");
        layer->store = store_bound;
    });
}

TKV_API tkv_status_t tkv_layer_set_prompts_bf16(
    tkv_layer_t* layer, tkv_prefill_bf16_mod_t* bf16_mod, int64_t below_kv, int64_t max_rows,
    int64_t max_seqs, const tkv_prefill_bf16_args_t* template_args, tkv_bound_t* before_bound,
    tkv_bound_t* after_bound)
{
    return guard([&] {
        TKV_CHECK(layer && bf16_mod && template_args, TKV_ERR_INVALID_ARG,
                  "null layer_set_prompts_bf16 args");
        TKV_CHECK(template_args->struct_size == sizeof(tkv_prefill_bf16_args_t),
                  TKV_ERR_ABI_MISMATCH, "tkv_prefill_bf16_args_t struct_size mismatch");
        auto p = std::make_unique<LayerPromptsBf16>();
        p->mod = bf16_mod;
        p->below_kv = below_kv;
        p->max_rows = max_rows;
        p->max_seqs = max_seqs;
        p->tmpl = *template_args;
        p->before = before_bound;
        p->after = after_bound;
        layer->prompts = std::move(p);
    });
}

TKV_API tkv_status_t tkv_layer_run(tkv_layer_t* layer, const tkv_step_t* step, tkv_stream_t stream)
{
    return guard([&] {
        TKV_CHECK(layer && step && step->size == sizeof(tkv_step_t), TKV_ERR_INVALID_ARG,
                  "invalid tkv_layer_run args");
        const LayerShape of = layer_shape_of(*step);
        if (layer->store != nullptr) {
            TKV_CHECK(tkv_bound_run(layer->store, stream) == TKV_OK, TKV_ERR_CUDA,
                      tkv_last_error());
            return;
        }
        const bool is_prompts =
            (layer->prompts != nullptr && of.prompts && of.max_kv < layer->prompts->below_kv);
        if (of.each > 0 && !is_prompts) {
            const LayerWhole* w = layer_whole_for(layer->whole, step->seqs, of.each, of.max_kv);
            TKV_CHECK(w != nullptr, TKV_ERR_UNSUPPORTED, "no whole-step handle bound for shape");
            if (w->bound != nullptr) {
                TKV_CHECK(tkv_bound_run(w->bound, stream) == TKV_OK, TKV_ERR_CUDA,
                          tkv_last_error());
            }
            return;
        }
        if (is_prompts) {
            const auto& p = *layer->prompts;
            TKV_CHECK(of.rows <= p.max_rows && step->seqs <= p.max_seqs, TKV_ERR_INVALID_ARG,
                      "step exceeds bound prompt limits");
            if (p.before) {
                TKV_CHECK(tkv_bound_run(p.before, stream) == TKV_OK, TKV_ERR_CUDA,
                          tkv_last_error());
            }
            tkv_prefill_bf16_args_t a = p.tmpl;
            a.total_q = (int32_t)of.rows;
            a.num_seqs = (int32_t)step->seqs;
            TKV_CHECK(tkv_attn_prefill_bf16(p.mod, &a, stream) == TKV_OK, TKV_ERR_CUDA,
                      tkv_last_error());
            if (p.after) {
                TKV_CHECK(tkv_bound_run(p.after, stream) == TKV_OK, TKV_ERR_CUDA,
                          tkv_last_error());
            }
            return;
        }
        throw tkv_internal::Error(TKV_ERR_UNSUPPORTED,
                                  "layer not bound for this step shape");
    });
}

TKV_API tkv_status_t tkv_layer_identity(tkv_layer_t* layer, const tkv_step_t* step,
                                        uint64_t* out_id)
{
    return guard([&] {
        TKV_CHECK(layer && step && out_id && step->size == sizeof(tkv_step_t), TKV_ERR_INVALID_ARG,
                  "invalid tkv_layer_identity args");
        const LayerShape of = layer_shape_of(*step);
        if (layer->store != nullptr) {
            *out_id = (uint64_t)of.rows;
            return;
        }
        const bool is_prompts =
            (layer->prompts != nullptr && of.prompts && of.max_kv < layer->prompts->below_kv);
        if (of.each > 0 && !is_prompts) {
            const LayerWhole* w = layer_whole_for(layer->whole, step->seqs, of.each, of.max_kv);
            if (!w) {
                *out_id = 0;
                return;
            }
            *out_id = (uint64_t)reinterpret_cast<uintptr_t>(w->bound);
            return;
        }
        if (is_prompts) {
            uint64_t h = (uint64_t)reinterpret_cast<uintptr_t>(layer->prompts->mod);
            h ^= (uint64_t)of.rows * 0x9e3779b97f4a7c15ull;
            h ^= (uint64_t)step->seqs * 0xff51afd7ed558ccdull;
            *out_id = h | 1ull;
            return;
        }
        *out_id = 0;
    });
}

}  // extern "C"
