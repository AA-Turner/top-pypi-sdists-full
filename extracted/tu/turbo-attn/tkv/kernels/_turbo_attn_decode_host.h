// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// The single-token decode's launch pipeline: checks, allocation, the attend
// launch, the split-K reduce and the OSCAR rotations, for any variant.
//
// WHY one variant-independent pipeline. A variant used to be a torch
// extension whose translation unit held its kernels AND this host code, so
// every variant parsed torch's headers in nvcc's device and host passes. The
// kernels now build in a torch-free unit (tkv/kernels/_devmod.py), and the
// host code reads the variant's compile-time constants from TqDecodeMeta and
// launches its kernels by role through cudaLaunchKernel, the call `<<<>>>`
// lowers to (_tkv_launch.h), on torch's current stream. So it compiles once per torch build
// (_turbo_attn_decode_adapter.h), and the in-process extension
// (_turbo_attn_decode.cu) runs the same code over its own constants and host
// stubs: one pipeline, two ways to obtain the kernels.
//
// Include after <torch/extension.h>. Everything is in namespace tq_host; no
// name here may collide with a TQ_* macro of the decode translation unit.
#pragma once

#include <c10/cuda/CUDAStream.h>
#include <cuda_runtime_api.h>

#include <atomic>
#include <cstdint>
#include <mutex>
#include <string>
#include <type_traits>
#include <unordered_map>

#include "_tkv_launch.h"
#include "_turbo_attn_decode_meta.h"

namespace tq_host {

// A variant as the pipeline sees it: its constants and its kernels.
struct Variant {
    TqDecodeMeta m{};
    TqDecodeKernels k{};
    // Kernels are host stubs (the in-process extension), not cudaKernel_t.
    bool stubs = false;
    // The codec attend kernel's static SMEM, read once.
    int attend_static_smem = 0;
    // Each role's argument list has been checked against its kernel.
    mutable std::atomic<bool> checked[kTqRoleCount] = {};
    // Whether the MLA verify attend takes a window span (mla_window_span_build); -1 unread.
    mutable std::atomic<int> mla_span{-1};
    std::string file;
};

// A TQ_WINDOW_SPAN build's MlaDecodeLoader::LoaderTensors: TqHostMlaTensors,
// then the per-sequence (offset, count) span (_turbo_attn_decode_kernels.cuh
// asserts the layout). Kept out of _turbo_attn_decode_meta.h, which every
// variant's device code includes, so no other build's text moves.
struct MlaSpanTensors {
    TqHostMlaTensors t;
    const int32_t* window_span;
};

// ── launching ───────────────────────────────────────────────────────
inline bool role_uses_pdl(int role)
{
    return role == kTqAttendCodec || role == kTqAttendBypass
        || role == kTqAttendMla || role == kTqAttendLatentMqa
        || role == kTqMtpAttendCodec || role == kTqMtpAttendBypass
        || role == kTqMtpAttendCodecSwa || role == kTqMtpAttendBypassSwa
        || role == kTqMtpReduce || role == kTqMtpReduceLse
        || role == kTqMtpReduce4 || role == kTqMtpReduce4Lse
        || role == kTqMtpReduce8 || role == kTqMtpReduce8Lse
        || role == kTqReduceSplit || role == kTqReduceSplitLse
        || role == kTqReduceSplitChunked || role == kTqReduceSplitChunkedLse
        || role == kTqReduceWarp || role == kTqReduceWarpLse
        || role == kTqReduceWarpChunked || role == kTqReduceWarpChunkedLse;
}

template <typename... A>
inline void launch(const Variant& v, int role, dim3 grid, dim3 block, size_t smem,
                   cudaStream_t stream, A... args)
{
    if (role_uses_pdl(role)) {
        tkv_launch::launch_pdl(v.k.k[role], v.stubs, v.checked[role], v.file.c_str(), role, grid,
                               block, smem, stream, args...);
    } else {
        tkv_launch::launch(v.k.k[role], v.stubs, v.checked[role], v.file.c_str(), role, grid, block,
                           smem, stream, args...);
    }
}

// The form of reduce `role` that matches the caller's LSE request: a build of meta ABI 5
// carries each reduce both with and without the LSE write (kTq*Lse); an older build carries
// one form, the one its emit_lse named.
inline int reduce_role(const Variant& v, int role, const float* lse)
{
    if (lse == nullptr || v.m.abi < 5) return role;
    switch (role) {
    case kTqReduceWarp: return kTqReduceWarpLse;
    case kTqReduceWarpChunked: return kTqReduceWarpChunkedLse;
    case kTqReduceSplit: return kTqReduceSplitLse;
    case kTqReduceSplitChunked: return kTqReduceSplitChunkedLse;
    case kTqReduceMlaRoundedFloat: return kTqReduceMlaRoundedFloatLse;
    case kTqMtpReduce: return kTqMtpReduceLse;
    case kTqMtpReduce4: return kTqMtpReduce4Lse;
    case kTqMtpReduce8: return kTqMtpReduce8Lse;
    default: return role;
    }
}

// Where an attend kernel that finishes its own rows writes the LSE: the caller's pointer,
// which the kernel reads at run time; an older build wrote it only as an LSE build.
inline float* final_lse_ptr(const Variant& v, float* lse)
{
    return (v.m.abi >= 5 || v.m.emit_lse) ? lse : nullptr;
}

inline void set_attr(const void* kernel, cudaFuncAttribute attr, int value)
{
    int dev = 0;
    if (cudaGetDevice(&dev) != cudaSuccess) dev = 0;
    struct Entry {
        int dev;
        const void* kernel;
        int attr;
        int value;
    };
    static thread_local Entry cache[64] = {};
    const size_t h = ((reinterpret_cast<uintptr_t>(kernel) >> 4) ^ (size_t)attr ^ ((size_t)dev << 3)) & 63u;
    Entry& e = cache[h];
    if (e.kernel == kernel && e.dev == dev && e.attr == (int)attr && e.value == value) return;
    if (cudaFuncSetAttribute(kernel, attr, value) == cudaSuccess) {
        e = {dev, kernel, (int)attr, value};
    }
}

// SMs of the current device (host side, once per device id).
inline int device_sm_count()
{
    static thread_local int cached_dev = -1, cached_sms = 0;
    int dev = 0;
    cudaGetDevice(&dev);
    if (dev != cached_dev) {
        cudaDeviceGetAttribute(&cached_sms, cudaDevAttrMultiProcessorCount, dev);
        cached_dev = dev;
    }
    return cached_sms;
}

inline int device_smem_optin()
{
    static thread_local int cached_dev = -1, cached_optin = 0;
    int dev = 0;
    cudaGetDevice(&dev);
    if (dev != cached_dev) {
        cudaDeviceGetAttribute(&cached_optin, cudaDevAttrMaxSharedMemoryPerBlockOptin, dev);
        cached_dev = dev;
    }
    return cached_optin;
}

// Without an explicit carveout the driver sizes the SM's shared-memory
// partition to the smallest tier that fits ONE block, which caps residency
// at 1 regardless of the register budget. Request the tier that fits
// `target_blocks`.
inline void request_smem_residency(const void* kernel, int smem_bytes, int target_blocks)
{
    if (smem_bytes <= 0 || target_blocks <= 1) return;
    int dev = 0;
    if (cudaGetDevice(&dev) != cudaSuccess) return;
    static thread_local int cached_dev = -1, max_sm = 0, reserved = 0;
    if (dev != cached_dev) {
        cudaDeviceGetAttribute(&max_sm, cudaDevAttrMaxSharedMemoryPerMultiprocessor, dev);
        cudaDeviceGetAttribute(&reserved, cudaDevAttrReservedSharedMemoryPerBlock, dev);
        cached_dev = dev;
    }
    if (max_sm <= 0) return;
    long long need = (long long)(smem_bytes + reserved) * target_blocks;
    int pct = (int)((need * 100 + max_sm - 1) / max_sm);
    if (pct < 1) pct = 1;
    if (pct > 100) pct = 100;
    set_attr(kernel, cudaFuncAttributePreferredSharedMemoryCarveout, pct);
}

// ── argument checks shared by the entries ───────────────────────────

// `group`, when given, admits a matrix set of Hm heads with Hm dividing Hq
// and receives Hq / Hm: query head h then uses matrix h / group (one matrix
// per KV head for a GQA query side). Without it the set must be per head.
inline const void* oscar_matrix_ptr(const c10::optional<torch::Tensor>& matrix_opt,
                                    const char* name, int num_qo_heads, int head_dim,
                                    int* group = nullptr)
{
    if (group != nullptr) *group = 1;
    if (!matrix_opt.has_value()) return nullptr;
    const torch::Tensor& matrix = matrix_opt.value();
    TORCH_CHECK(matrix.is_cuda(), name, " must be a CUDA tensor");
    TORCH_CHECK(matrix.scalar_type() == torch::kBFloat16, name, " must be bf16");
    TORCH_CHECK(matrix.is_contiguous(), name, " must be contiguous");
    TORCH_CHECK(matrix.dim() == 3, name, " must have shape (Hm, D, D)");
    const int hm = (int)matrix.size(0);
    TORCH_CHECK(hm > 0 && num_qo_heads % hm == 0
                && (group != nullptr || hm == num_qo_heads)
                && matrix.size(1) == head_dim && matrix.size(2) == head_dim,
                name, " must have shape (", num_qo_heads,
                group != nullptr ? " or a divisor of it" : "", ", ", head_dim,
                ", ", head_dim, ")");
    if (group != nullptr) *group = num_qo_heads / hm;
    return matrix.data_ptr();
}

// s8 ring arguments of the codec decode entry (see
// TkvDecodeLoader::LoaderTensors).
struct RingPtrs {
    const int8_t* q = nullptr;
    const float* s = nullptr;
    const int32_t* tag = nullptr;
    int32_t* mass = nullptr;
    bool on = false;
};

inline RingPtrs ring_ptrs(const TqDecodeMeta& m, const c10::optional<torch::Tensor>& ring_q_opt,
                          const c10::optional<torch::Tensor>& ring_s_opt,
                          const c10::optional<torch::Tensor>& ring_tag_opt, int num_kv_heads,
                          int head_dim, int ring_w, int ring_entries)
{
    RingPtrs r;
    r.on = ring_q_opt.has_value();
    TORCH_CHECK(r.on == ring_s_opt.has_value() && r.on == ring_tag_opt.has_value(),
                "s8 ring: pass ring_q, ring_s and ring_tag together");
    if (!r.on) return r;
    const auto& rq = ring_q_opt.value();
    const auto& rs = ring_s_opt.value();
    const auto& rt = ring_tag_opt.value();
    TORCH_CHECK(m.ring, "s8 ring passed to a build compiled without TQ_RING");
    TORCH_CHECK(m.vec_size < 16, "s8 ring covers head_dim <= 256");
    TORCH_CHECK(m.vec_size_r == 0, "s8 ring does not cover the score-tail (partial rotary) layout");
    const int64_t rows = ring_entries;
    TORCH_CHECK(rq.scalar_type() == torch::kInt8 && rq.is_contiguous() && rq.dim() == 4
                    && rq.size(0) == 2 && rq.size(1) == rows && rq.size(2) == num_kv_heads
                    && rq.size(3) == head_dim,
                "ring_q must be (2, entries, num_kv_heads, head_dim) int8");
    TORCH_CHECK(rs.scalar_type() == torch::kFloat32 && rs.is_contiguous()
                    && rs.numel() == 2 * rows * num_kv_heads,
                "ring_s must be (2, rows, num_kv_heads) float32");
    const int64_t want_tag = ring_w < 0 ? (rows + m.ring_map + (m.ring_map >> 5))
                                        : (rows + m.ring_map);
    const bool has_mass = ring_w < 0 && rt.numel() > want_tag + 4;
    TORCH_CHECK(rt.scalar_type() == torch::kInt32 && rt.is_contiguous()
                    && (rt.numel() == want_tag || has_mass),
                "ring_tag must be int32: one entry per ring row, chunk map"
                " (plus kept bitmap and optional mass tail when ring_w == -1)");
    TORCH_CHECK((ring_w >= 1 || ring_w == -1) && ring_entries > 0,
                "s8 ring: w >= 1 (or -1 for arbitrary-position), entries > 0");
    r.q = rq.data_ptr<int8_t>();
    r.s = rs.data_ptr<float>();
    r.tag = rt.data_ptr<int32_t>();
    r.mass = has_mass ? (rt.data_ptr<int32_t>() + want_tag) : nullptr;
    return r;
}

// The per-local-query-head slopes of an ALiBi build: one fp32 per query head.
inline const float* alibi_ptr(const c10::optional<torch::Tensor>& opt, int num_qo_heads)
{
    TORCH_CHECK(opt.has_value(), "this kernel was compiled for ALiBi: alibi_slopes is required");
    const torch::Tensor& t = opt.value();
    TORCH_CHECK(t.is_cuda() && t.scalar_type() == torch::kFloat32 && t.is_contiguous()
                    && t.dim() == 1 && t.size(0) == num_qo_heads,
                "alibi_slopes must be a contiguous fp32 CUDA tensor of num_qo_heads = ",
                num_qo_heads, " entries");
    return t.data_ptr<float>();
}

// The sink as the kernels take it by value (TqSink): the static per-head vector
// [Hq] reads the same row for every token (stride 0), the per-token matrix
// [T, Hq] one row per query token in the packed order of q.
using Sink = TqHostSink;

inline Sink attn_sink_arg(const c10::optional<torch::Tensor>& attn_sink_opt, int num_qo_heads,
                          int num_tokens)
{
    if (!attn_sink_opt.has_value()) return Sink{nullptr, 0};
    torch::Tensor s = attn_sink_opt.value();
    TORCH_CHECK(s.is_cuda(), "attn_sink must be a CUDA tensor");
    TORCH_CHECK(s.scalar_type() == torch::kFloat32, "attn_sink must be float32");
    TORCH_CHECK(s.is_contiguous(), "attn_sink must be contiguous");
    if (s.dim() == 2) {
        TORCH_CHECK(s.size(0) == num_tokens && s.size(1) == num_qo_heads, "attn_sink shape (",
                    s.size(0), ", ", s.size(1), ") != (num_tokens, num_qo_heads) = (", num_tokens,
                    ", ", num_qo_heads, ")");
        return Sink{s.data_ptr<float>(), num_qo_heads};
    }
    TORCH_CHECK(s.dim() == 1 && s.size(0) == num_qo_heads, "attn_sink length ", s.size(0),
                " != num_qo_heads ", num_qo_heads);
    return Sink{s.data_ptr<float>(), 0};
}

// The one place a single-token attend's finish / sink / work-list argument is built (TqHostFinal):
// every launcher of that kernel takes it from here or passes a zero-initialised one.
inline TqHostFinal final_args(void* o, int o_stride_n, int o_stride_h, Sink sink, float* lse,
                              int lse_stride_n, const void* plan, int plan_rows, int* counter,
                              const void* out_gate = nullptr, int out_gate_stride = 0)
{
    return TqHostFinal{o, o_stride_n, o_stride_h, sink, lse, lse_stride_n, plan, plan_rows, counter,
                       0, out_gate, out_gate_stride};
}

// The relative bias of a relative-bias build (TQ_RELBIAS), in one of two forms, both contiguous fp32:
//  * factors [T, Hq, 16] and table [16, E]: the kernel evaluates the rank-16 dot per scored key;
//  * logits [T, Hq, E] and an empty table: the dot was evaluated ahead of the call (rel_bias.rel_logits,
//    the same fma chain), so the kernel reads one float per scored key. `p == nullptr` marks this form.
struct RelBiasArgs {
    const float* r = nullptr;
    const float* p = nullptr;
    int e = 0;
    int row = 0;
};

inline RelBiasArgs rel_bias_args(const c10::optional<torch::Tensor>& r_opt,
                                 const c10::optional<torch::Tensor>& p_opt, int num_qo_heads,
                                 int num_tokens)
{
    TORCH_CHECK(r_opt.has_value() && p_opt.has_value(),
                "this kernel was compiled for a relative bias: rel_bias factors and table are "
                "required");
    const torch::Tensor& r = r_opt.value();
    const torch::Tensor& p = p_opt.value();
    TORCH_CHECK(r.is_cuda() && p.is_cuda() && r.scalar_type() == torch::kFloat32
                    && p.scalar_type() == torch::kFloat32 && r.is_contiguous()
                    && p.is_contiguous(),
                "rel_bias factors and table must be contiguous fp32 CUDA tensors");
    if (p.numel() == 0) {
        TORCH_CHECK(r.dim() == 3 && r.size(0) == num_tokens && r.size(1) == num_qo_heads
                        && r.size(2) > 0,
                    "rel_bias logits must be (num_tokens = ", num_tokens,
                    ", num_qo_heads = ", num_qo_heads, ", E)");
        return RelBiasArgs{r.data_ptr<float>(), nullptr, (int)r.size(2),
                           num_qo_heads * (int)r.size(2)};
    }
    TORCH_CHECK(r.dim() == 3 && r.size(0) == num_tokens && r.size(1) == num_qo_heads
                    && r.size(2) == 16,
                "rel_bias factors must be (num_tokens = ", num_tokens, ", num_qo_heads = ",
                num_qo_heads, ", 16)");
    TORCH_CHECK(p.dim() == 2 && p.size(0) == 16 && p.size(1) > 0,
                "rel_bias table must be (16, E)");
    return RelBiasArgs{r.data_ptr<float>(), p.data_ptr<float>(), (int)p.size(1), num_qo_heads * 16};
}

inline void check_plan(const torch::Tensor& pl, int batch_size, int num_splits, int num_kv_heads,
                       int plan_items)
{
    TORCH_CHECK(pl.is_cuda() && pl.scalar_type() == torch::kInt32 && pl.dim() == 2
                    && pl.size(1) == 4 && pl.is_contiguous()
                    && pl.size(0) == (int64_t)plan_items + batch_size + batch_size * 16,
                "decode plan must be a contiguous (batch x (num_splits + 17) + batch, 4) "
                "int32 CUDA tensor for num_splits=", num_splits);
    TORCH_CHECK(num_kv_heads <= 64, "decode plan: its merge counters hold 64 KV heads");
    TORCH_CHECK(batch_size <= 0xffff, "decode plan: batch ", batch_size, " > 65535");
}

// ── OSCAR rotation (_oscar_rotate.cuh, tq_launch_oscar_rotate) ──────
inline bool oscar_use_wide(const TqDecodeMeta& m, int heads, int n_outer)
{
    if (m.head_dim > 256) return false;
    const int sms = device_sm_count();
    const int row_tiles = (n_outer + m.oscar_wide_tile_r - 1) / m.oscar_wide_tile_r;
    return n_outer >= 8 || (long long)(m.head_dim / m.oscar_wide_tile_c) * heads * row_tiles >= sms;
}

// One rotation of `n_outer` rows of `num_heads` heads (tq_launch_oscar_rotate_rows).
inline void oscar_rotate_rows(const Variant& v, const void* x, TqHostOscarRowAddr x_addr,
                              const void* mats, void* y, TqHostOscarRowAddr y_addr, int n_outer,
                              int num_heads, int x_logical, int y_logical, cudaStream_t stream,
                              int mat_group = 1)
{
    const TqDecodeMeta& m = v.m;
    TqHostOscarProblems ps{};
    ps.p[0] = TqHostOscarProblem{x, x_addr, mats, y, y_addr, num_heads, x_logical, y_logical,
                                 mat_group};
    ps.count = 1;
    TORCH_CHECK(reinterpret_cast<uintptr_t>(mats) % 16 == 0, "OSCAR matrix must be 16-byte aligned");
    const int heads = num_heads;
    if (n_outer <= 0 || heads == 0) return;
    const int D = m.head_dim;
    if (D <= 256 && oscar_use_wide(m, heads, n_outer)) {
        const int row_tiles = (n_outer + m.oscar_wide_tile_r - 1) / m.oscar_wide_tile_r;
        launch(v, kTqOscarWide, dim3(D / m.oscar_wide_tile_c, heads, row_tiles),
               dim3(32, m.oscar_wide_threads / 32), 0, stream, ps, n_outer);
        return;
    }
    launch(v, kTqOscarRows,
           dim3(D / m.oscar_tile_c, heads, (n_outer + m.oscar_rows - 1) / m.oscar_rows),
           dim3(m.oscar_tile_c, m.oscar_rows), 0, stream, ps, n_outer);
}

// A rotation of (rows, Hq, D) rows whose Hq heads read Hq / group matrices
// (s0, s1: the row and head strides). Grouped, each CTA takes a KV head's
// `group` query heads as its rows (row o = r * group + j), so a matrix slab is
// read once per launch rather than once per query head; every output is the
// same in-order sum (_oscar_rotate.cuh), so the bits do not move.
inline void oscar_rotate_heads(const Variant& v, const void* x, int x_s0, int x_s1,
                               const void* mats, int group, void* y, int y_s0, int y_s1, int rows,
                               int num_qo_heads, int x_logical, int y_logical, cudaStream_t stream)
{
    if (group > 1) {
        oscar_rotate_rows(v, x, TqHostOscarRowAddr{group, x_s0, x_s1, group * x_s1}, mats, y,
                          TqHostOscarRowAddr{group, y_s0, y_s1, group * y_s1}, rows * group,
                          num_qo_heads / group, x_logical, y_logical, stream);
        return;
    }
    oscar_rotate_rows(v, x, TqHostOscarRowAddr{1, x_s0, 0, x_s1}, mats, y,
                      TqHostOscarRowAddr{1, y_s0, 0, y_s1}, rows, num_qo_heads, x_logical,
                      y_logical, stream);
}

// oscar_rotate_heads over (S, M, Hq, D) rows: grouped when both tensors'
// (S, M) strides merge into one row stride, else a CTA per query head
// reading its group's matrix.
inline void oscar_rotate_heads4(const Variant& v, const torch::Tensor& x, const void* mats,
                                int group, const torch::Tensor& y, int x_logical, int y_logical,
                                cudaStream_t stream)
{
    const int S = (int)x.size(0), M = (int)x.size(1), hq = (int)x.size(2);
    if (group > 1 && x.stride(0) == M * x.stride(1) && y.stride(0) == M * y.stride(1)) {
        oscar_rotate_heads(v, x.data_ptr(), (int)x.stride(1), (int)x.stride(2), mats, group,
                           y.data_ptr(), (int)y.stride(1), (int)y.stride(2), S * M, hq, x_logical,
                           y_logical, stream);
        return;
    }
    oscar_rotate_rows(v, x.data_ptr(),
                      TqHostOscarRowAddr{M, (int)x.stride(0), (int)x.stride(1), (int)x.stride(2)},
                      mats, y.data_ptr(),
                      TqHostOscarRowAddr{M, (int)y.stride(0), (int)y.stride(1), (int)y.stride(2)},
                      S * M, hq, x_logical, y_logical, stream, group);
}

// Whether the last single-token decode entry folded the value rotation and gate into its reduce (see
// split_reduce). Read by the caller right after the call, on the same thread, to know whether it still owes
// the rotation.
inline thread_local bool g_epilogue_fused = false;

struct RotGateArgs {
    TqHostRotGate a{};
    bool on = false;
    bool gate_only = false;
};

// The reduce epilogue's operands from the entry's optional tensors. A build without the fused kernel (or a head
// width it does not serve) leaves `on` false: the caller keeps its own rotation.
inline RotGateArgs rot_gate_args(const Variant& v, const c10::optional<torch::Tensor>& rot_opt,
                                 const c10::optional<torch::Tensor>& gate_opt, int num_tokens,
                                 int num_qo_heads, int head_dim)
{
    RotGateArgs r;
    const auto io = v.m.io_fp16 ? torch::kHalf : torch::kBFloat16;
    if (!rot_opt.has_value()) {
        if (gate_opt.has_value()) {
            const torch::Tensor& g = gate_opt.value();
            if (g.is_cuda() && g.dim() == 2 && g.scalar_type() == io && g.size(0) == num_tokens
                && g.size(1) == (int64_t)num_qo_heads * head_dim && g.stride(1) == 1) {
                r.a.gate = g.data_ptr();
                r.a.gate_stride = (int)g.stride(0);
                r.gate_only = true;
            }
        }
        return r;
    }
    if (v.k.k[kTqReduceSplitRot] == nullptr) return r;
    const torch::Tensor& rot = rot_opt.value();
    const bool per_head = rot.dim() == 3;
    TORCH_CHECK(rot.is_cuda() && rot.is_contiguous() && (rot.dim() == 2 || per_head)
                    && rot.size(rot.dim() - 2) == head_dim && rot.size(rot.dim() - 1) == head_dim
                    && (rot.scalar_type() == io || rot.scalar_type() == torch::kFloat32),
                "reduce epilogue: rot must be a contiguous [", head_dim, ", ", head_dim,
                "] or [kv_heads, ", head_dim, ", ", head_dim, "] CUDA matrix in the io dtype or fp32");
    if (per_head) {
        const int kv_heads = num_qo_heads / v.m.gqa;
        TORCH_CHECK(rot.size(0) == kv_heads, "reduce epilogue: expected ", kv_heads,
                    " rotation matrices, got ", rot.size(0));
        r.a.rot_head_stride = (long long)head_dim * head_dim;
        r.a.rot_gqa = v.m.gqa;
    } else {
        r.a.rot_head_stride = 0;
        r.a.rot_gqa = 1;
    }
    r.a.rot = rot.data_ptr();
    r.a.rot_fp32 = rot.scalar_type() == torch::kFloat32 ? 1 : 0;
    if (gate_opt.has_value()) {
        const torch::Tensor& g = gate_opt.value();
        // A gate that does not describe this launch's rows (a mixed batch hands the decode a subset of
        // the step's tokens) is not this launch's: the caller keeps its own rotation and gate.
        if (!(g.is_cuda() && g.dim() == 2 && g.scalar_type() == io && g.size(0) == num_tokens
              && g.size(1) == (int64_t)num_qo_heads * head_dim && g.stride(1) == 1))
            return r;
        r.a.gate = g.data_ptr();
        r.a.gate_stride = (int)g.stride(0);
    } else {
        r.a.gate = nullptr;
        r.a.gate_stride = 0;
    }
    r.on = true;
    return r;
}

// ── the split-K reduce ──────────────────────────────────────────────
// The single-level split-K reduce of the codec and bypass decodes. Up to
// warp_reduce_max_splits splits, one warp per output row and chunk
// (tq_splitk_reduce_kernel_warp); more, a block of 8 warps per row and chunk
// (tq_splitk_reduce_kernel_split). Both merge in the same order, so the
// output's bits do not depend on which serves. Head-dim chunking is there to
// fill the device when the rows do not; once batch x heads covers every SM it
// only multiplies blocks, so such a launch runs unchunked. Same floats either
// way.
inline bool split_reduce(const Variant& v, const torch::Tensor& partial_o,
                         const torch::Tensor& partial_lse, void* out_ptr, int out_stride_n,
                         int out_stride_h, int batch_size, int num_qo_heads, int num_splits,
                         Sink attn_sink, float* lse_ptr, int lse_stride_n,
                         cudaStream_t stream, const void* plan_seq = nullptr,
                         const TqHostRotGate* rg = nullptr, const void* gate_only = nullptr,
                         int gate_stride = 0, int32_t* ring_mass = nullptr)
{
    const TqDecodeMeta& m = v.m;
    const int rows = batch_size * num_qo_heads;
    // Head-dim chunking fills the device at tiny batch (rows << SMs); once
    // rows >= SMs/2 (e.g. T=6..8, H_q=16 -> 96..128 rows on 170-SM RTX 5090),
    // NCHUNK=4 oversubscribes into 2-3 waves with 4x redundant LSE reads and
    // PDL contention. Same floats either way.
    const int nchunk = (rows * 2 >= device_sm_count()) ? 1 : m.reduce_nchunk;
    // A planned launch's partials are (1, items, heads, D): batch stride 0.
    const int po_s0 = plan_seq ? 0 : (int)partial_o.stride(0), po_s1 = (int)partial_o.stride(1),
              po_s2 = (int)partial_o.stride(2);
    const int pl_s0 = plan_seq ? 0 : (int)partial_lse.stride(0), pl_s1 = (int)partial_lse.stride(1),
              pl_s2 = (int)partial_lse.stride(2);
    const float* po = partial_o.data_ptr<float>();
    const float* pl = partial_lse.data_ptr<float>();
    if (rg != nullptr && v.k.k[kTqReduceSplitRot] != nullptr) {
        // The block reduce serves any split count with the same merge order as the warp one, so the
        // epilogue's kernel does not depend on which of them the launch would have picked.
        constexpr int kRotWarps = 8;
        const int rot_smem_bytes = (2 * kRotWarps + kRotWarps * 32 * (m.head_dim / 32)) * (int)sizeof(float);
        launch(v, kTqReduceSplitRot, dim3(rows), dim3(32, kRotWarps), rot_smem_bytes, stream, po, pl,
               out_ptr, num_splits, num_qo_heads, po_s0, po_s1, po_s2, pl_s0, pl_s1, pl_s2, out_stride_n,
               out_stride_h, attn_sink, lse_ptr, lse_stride_n, plan_seq, *rg, ring_mass);
        return true;
    }
    if (num_splits <= m.warp_reduce_max_splits) {
        constexpr int kWarpsPerBlock = 4;
        const int warps = rows * nchunk;
        dim3 grid((warps + kWarpsPerBlock - 1) / kWarpsPerBlock), block(32, kWarpsPerBlock);
        launch(v, reduce_role(v, nchunk == 1 ? kTqReduceWarp : kTqReduceWarpChunked, lse_ptr),
                   grid, block, 0, stream, po, pl, out_ptr, num_splits, num_qo_heads, nchunk,
                   warps, po_s0, po_s1, po_s2, pl_s0, pl_s1, pl_s2, out_stride_n, out_stride_h,
                   attn_sink, lse_ptr, lse_stride_n, plan_seq, gate_only, gate_stride, ring_mass);
        return gate_only != nullptr;
    }
    // Multi-warp reduce launch: 8 warps per block, block (32, 8).
    // SMEM = 2*NWARPS lse + NWARPS*32*VEC o floats.
    constexpr int kRedWarps = 8;
    const int red_smem_bytes =
        (2 * kRedWarps + kRedWarps * 32 * (m.head_dim / 32 / nchunk)) * (int)sizeof(float);
    launch(v, reduce_role(v, nchunk == 1 ? kTqReduceSplit : kTqReduceSplitChunked, lse_ptr),
               dim3(rows * nchunk), dim3(32, kRedWarps), red_smem_bytes, stream, po, pl, out_ptr,
               num_splits, num_qo_heads, po_s0, po_s1, po_s2, pl_s0, pl_s1, pl_s2, out_stride_n,
               out_stride_h, attn_sink, lse_ptr, lse_stride_n, (float*)nullptr, (float*)nullptr, 0,
               0, 0, 0, 0, 0, 0, plan_seq, gate_only, gate_stride, ring_mass);
    return gate_only != nullptr;
}

// Two-level reduce: stage 1 collapses `num_splits` down to `groups`
// unnormalized partials (one extra launch, NCHUNK pinned to 1: group count,
// not head-dim, is the parallelism axis here); stage 2 is the ordinary
// block reduce, fed `groups` in place of `num_splits`.
inline void group_reduce(const Variant& v, const torch::Tensor& partial_o,
                         const torch::Tensor& partial_lse, void* out_ptr, int out_stride_n,
                         int out_stride_h, int batch_size, int num_qo_heads, int num_splits,
                         int groups, Sink attn_sink, float* lse_ptr, int lse_stride_n,
                         cudaStream_t stream, const void* gate_only = nullptr, int gate_stride = 0,
                         int32_t* ring_mass = nullptr)
{
    const TqDecodeMeta& m = v.m;
    constexpr int kRedWarps = 8;
    auto group_o = torch::empty({batch_size, groups, num_qo_heads, m.head_dim}, partial_o.options());
    auto group_lse = torch::empty({batch_size, groups, num_qo_heads, 2}, partial_lse.options());

    const int stage1_smem_bytes =
        (2 * kRedWarps + kRedWarps * 32 * (m.head_dim / 32)) * (int)sizeof(float);
    launch(v, kTqReduceGroup, dim3(batch_size * num_qo_heads * groups), dim3(32, kRedWarps),
           stage1_smem_bytes, stream, (const float*)partial_o.data_ptr<float>(),
           (const float*)partial_lse.data_ptr<float>(), (void*)nullptr, num_splits, num_qo_heads,
           (int)partial_o.stride(0), (int)partial_o.stride(1), (int)partial_o.stride(2),
           (int)partial_lse.stride(0), (int)partial_lse.stride(1), (int)partial_lse.stride(2),
           0, 0, Sink{nullptr, 0}, (float*)nullptr, 0, group_o.data_ptr<float>(),
           group_lse.data_ptr<float>(), (int)group_o.stride(0), (int)group_o.stride(1),
           (int)group_o.stride(2), (int)group_lse.stride(0), (int)group_lse.stride(1),
           (int)group_lse.stride(2), groups, (const void*)nullptr, (const void*)nullptr, 0,
           (int32_t*)nullptr);

    const int red_smem_bytes =
        (2 * kRedWarps + kRedWarps * 32 * (m.head_dim / 32 / m.reduce_nchunk)) * (int)sizeof(float);
    launch(v, reduce_role(v, kTqReduceSplitChunked, lse_ptr),
           dim3(batch_size * num_qo_heads * m.reduce_nchunk),
           dim3(32, kRedWarps), red_smem_bytes, stream,
           (const float*)group_o.data_ptr<float>(), (const float*)group_lse.data_ptr<float>(),
           out_ptr, groups, num_qo_heads, (int)group_o.stride(0), (int)group_o.stride(1),
           (int)group_o.stride(2), (int)group_lse.stride(0), (int)group_lse.stride(1),
           (int)group_lse.stride(2), out_stride_n, out_stride_h, attn_sink, lse_ptr, lse_stride_n,
           (float*)nullptr, (float*)nullptr, 0, 0, 0, 0, 0, 0, 0, (const void*)nullptr,
           gate_only, gate_stride, ring_mass);
}

inline const float* q_prescale_ptr(const c10::optional<torch::Tensor>& q_prescale_opt,
                                   int head_dim, bool codec)
{
    if (!q_prescale_opt.has_value()) return nullptr;
    torch::Tensor ps = q_prescale_opt.value();
    TORCH_CHECK(ps.is_cuda(), "q_prescale must be a CUDA tensor");
    if (codec) {
        TORCH_CHECK(ps.scalar_type() == torch::kFloat32, "q_prescale must be float32 (got dtype ",
                    ps.scalar_type(), ")");
    } else {
        TORCH_CHECK(ps.scalar_type() == torch::kFloat32, "q_prescale must be float32");
    }
    TORCH_CHECK(ps.is_contiguous(), "q_prescale must be contiguous");
    TORCH_CHECK(ps.dim() == 1, "q_prescale must be 1D");
    if (codec) {
        TORCH_CHECK((int)ps.size(0) >= head_dim, "q_prescale length ", ps.size(0), " < head_dim ",
                    head_dim);
    } else {
        TORCH_CHECK((int)ps.size(0) >= head_dim, "q_prescale length < head_dim");
    }
    return ps.data_ptr<float>();
}

inline void lse_out_ptr(const c10::optional<torch::Tensor>& lse_out_opt, int batch_size,
                        int num_qo_heads, float** ptr, int* stride_n, bool codec)
{
    *ptr = nullptr;
    *stride_n = 0;
    if (!lse_out_opt.has_value()) return;
    auto& t = lse_out_opt.value();
    TORCH_CHECK(t.dtype() == torch::kFloat32, "lse_out must be fp32");
    TORCH_CHECK(t.dim() == 2, codec ? "lse_out must be rank 2 (batch, num_qo_heads)"
                                    : "lse_out must be rank 2");
    TORCH_CHECK(t.size(0) == batch_size && t.size(1) == num_qo_heads,
                "lse_out shape must be (batch_size, num_qo_heads)");
    *ptr = t.data_ptr<float>();
    *stride_n = (int)t.stride(0);
}

// ── the codec decode (tq_decode_unified_splitk) ─────────────────────
// ── the stream-K bodies' grid and counters (_turbo_attn_decode_streamk*.cuh) ──
// The arrival counters of the fused combine, per device: zeroed once, and
// every launch leaves them zero (each node's last arriver resets its own).
inline int* streamk_counters(int need)
{
    static std::mutex mu;
    static std::unordered_map<int, std::pair<int*, int>> per_dev;
    std::lock_guard<std::mutex> lock(mu);
    int dev = 0;
    cudaGetDevice(&dev);
    auto& e = per_dev[dev];
    if (e.second < need) {
        cudaStreamCaptureStatus cs = cudaStreamCaptureStatusNone;
        cudaStreamIsCapturing(at::cuda::getCurrentCUDAStream().stream(), &cs);
        TORCH_CHECK(cs == cudaStreamCaptureStatusNone,
                    "stream-K decode: counters must grow to ", need,
                    " outside graph capture (warm the launch first)");
        // Grown generously: a graph captures the pointer.
        const int cap = need < (1 << 16) ? (1 << 16) : need;
        int* p = nullptr;
        TORCH_CHECK(cudaMalloc(&p, (size_t)cap * sizeof(int)) == cudaSuccess,
                    "stream-K decode: counter allocation failed");
        TORCH_CHECK(cudaMemset(p, 0, (size_t)cap * sizeof(int)) == cudaSuccess,
                    "stream-K decode: counter zeroing failed");
        e = {p, cap};  // the old block is kept: a captured graph may still name it
    }
    return e.first;
}

// The persistent grid: `ctas` when given (a sweep or a decode cell), else
// every resident CTA of the device.
inline int streamk_grid(const void* attend, int block, int smem, int ctas)
{
    int dev = 0;
    cudaGetDevice(&dev);
    struct OccEntry {
        int dev;
        const void* kern;
        int block;
        int smem;
        int occ;
    };
    static thread_local OccEntry cache[32] = {};
    const size_t h = ((reinterpret_cast<uintptr_t>(attend) >> 4) ^ (size_t)smem ^ ((size_t)dev << 3)) & 31u;
    OccEntry& e = cache[h];
    int occ = 0;
    if (e.kern == attend && e.dev == dev && e.block == block && e.smem == smem) {
        occ = e.occ;
    } else {
        if (cudaOccupancyMaxActiveBlocksPerMultiprocessor(&occ, attend, block, smem) != cudaSuccess) {
            (void)cudaGetLastError();
            occ = 1;
        }
        e = {dev, attend, block, smem, occ};
    }
    const int full = (occ < 1 ? 1 : occ) * device_sm_count();
    return ctas > 0 ? (ctas < full ? ctas : full) : full;
}

inline torch::Tensor decode_codec(
    const Variant& v, torch::Tensor q, torch::Tensor kv_cache, torch::Tensor k_centroids,
    torch::Tensor v_centroids, torch::Tensor page_indices, torch::Tensor page_indptr,
    torch::Tensor last_page_len, int num_kv_heads, int page_size, int k_packed_off,
    int k_norm_off, int v_packed_off, int v_norm_off, int k_packed_dim, int v_packed_dim,
    int num_splits, c10::optional<torch::Tensor> out_opt, int sliding_window,
    c10::optional<torch::Tensor> aging_scores_out_opt, int aging_window_start, int w_track,
    c10::optional<torch::Tensor> lse_out_opt, c10::optional<torch::Tensor> attn_sink_opt,
    c10::optional<torch::Tensor> q_prescale_opt, c10::optional<torch::Tensor> oscar_q_opt,
    c10::optional<torch::Tensor> oscar_out_opt, int vec_dequant, int reduce_groups,
    c10::optional<torch::Tensor> ring_q_opt, c10::optional<torch::Tensor> ring_s_opt,
    c10::optional<torch::Tensor> ring_tag_opt, int ring_w, int ring_entries, bool q_prerotated,
    int norm_stride, c10::optional<torch::Tensor> plan_opt,
    c10::optional<torch::Tensor> alibi_slopes_opt,
    c10::optional<torch::Tensor> rel_bias_r_opt, c10::optional<torch::Tensor> rel_bias_p_opt,
    c10::optional<torch::Tensor> rot_opt = c10::nullopt,
    c10::optional<torch::Tensor> gate_opt = c10::nullopt)
{
    const TqDecodeMeta& m = v.m;
    int batch_size = q.size(0), num_qo_heads = q.size(1), head_dim = q.size(2);
    // Phase 1 covers exactly `num_kv_heads * TQ_GQA_RATIO` query heads
    // (qo_head_idx = kv_head_idx * BDY + ty); phase 2 reduces `num_qo_heads`
    // of them. A batch whose ratio is not the compiled one would leave the
    // tail rows of the split buffer unwritten and the reduce would merge
    // uninitialised memory into `out`.
    TORCH_CHECK(num_qo_heads == num_kv_heads * m.gqa, "num_qo_heads ", num_qo_heads,
                " != num_kv_heads ", num_kv_heads, " * TQ_GQA_RATIO ", m.gqa);
    TORCH_CHECK(vec_dequant == 0 || vec_dequant == 1, "vec_dequant must be 0 or 1 (got ",
                vec_dequant, ")");
    TORCH_CHECK(reduce_groups >= 1, "reduce_groups must be >= 1 (got ", reduce_groups, ")");
    if (!(m.abi >= 9 && m.logical_head_dim == m.head_dim)) {
        TORCH_CHECK(oscar_q_opt.has_value() == bool(m.fuse_oscar_q),
                    "oscar_q presence must match the compiled OSCAR Q variant");
        TORCH_CHECK(oscar_out_opt.has_value() == bool(m.fuse_oscar_out),
                    "oscar_out presence must match the compiled OSCAR output variant");
    }
    int oscar_q_group = 1, oscar_out_group = 1;
    const void* oscar_q_ptr =
        oscar_matrix_ptr(oscar_q_opt, "oscar_q", num_qo_heads, head_dim, &oscar_q_group);
    const void* oscar_out_ptr =
        oscar_matrix_ptr(oscar_out_opt, "oscar_out", num_qo_heads, head_dim, &oscar_out_group);
    const Sink sink = attn_sink_arg(attn_sink_opt, num_qo_heads, batch_size);
    g_epilogue_fused = false;
    const RotGateArgs rgargs = rot_gate_args(v, rot_opt, gate_opt, batch_size, num_qo_heads, head_dim);
    const TqHostRotGate* rgp = rgargs.on ? &rgargs.a : nullptr;
    // Tensor strides (not shape), so the kernel addresses the right bytes for
    // a composite-spec per-layer slice of a shared cache.
    int64_t token_stride = kv_cache.stride(1);
    int64_t page_stride = kv_cache.stride(0);
    // A page-tail slot's code rows sit at stride(1) - norm_stride (the
    // tensor's per-token stride counts a token's share of the norm tail).
    TORCH_CHECK(norm_stride >= 0 && norm_stride % 4 == 0 && norm_stride < token_stride,
                "norm_stride ", norm_stride, " (token stride ", token_stride, ")");
    if (norm_stride > 0) token_stride -= norm_stride;
    const int norm_pull = norm_stride > 0 ? (int)(token_stride - norm_stride) : 0;

    auto out = out_opt.has_value()
        ? out_opt.value()
        : torch::empty({batch_size, num_qo_heads, head_dim},
                       torch::TensorOptions().dtype(torch::kBFloat16).device(q.device()));

    // Split phase-1 scratch: partial_o (B, S, H, D), D = TQ_HEAD_DIM, and
    // partial_lse (B, S, H, 2). A planned launch's partials are one slot per
    // work item.
    const bool planned = m.c_single_final && plan_opt.has_value();
    const int plan_items = batch_size * (num_splits + 1);
    if (planned) check_plan(plan_opt.value(), batch_size, num_splits, num_kv_heads, plan_items);
    const auto f32 = torch::TensorOptions().dtype(torch::kFloat32).device(q.device());
    auto partial_o = planned ? torch::empty({1, plan_items, num_qo_heads, m.head_dim}, f32)
                             : torch::empty({batch_size, num_splits, num_qo_heads, m.head_dim}, f32);
    auto partial_lse = planned ? torch::empty({1, plan_items, num_qo_heads, 2}, f32)
                               : torch::empty({batch_size, num_splits, num_qo_heads, 2}, f32);

    const void* attend = v.k.k[kTqAttendCodec];
    int smem_bytes = m.c_smem;
    {
        // Static plus dynamic SMEM past the device's per-block opt-in fails
        // the launch as a bare "invalid argument"; say what to narrow. The
        // opt-in is read once per process (one device per process).
        static const int optin = [] {
            int dev = 0, val = 0;
            cudaGetDevice(&dev);
            cudaDeviceGetAttribute(&val, cudaDevAttrMaxSharedMemoryPerBlockOptin, dev);
            return val;
        }();
        const int static_bytes = v.attend_static_smem;
        TORCH_CHECK(optin <= 0 || static_bytes + smem_bytes <= optin,
                    "decode: tile_tokens=", m.tile_tokens, " at head_dim=", m.head_dim, " K",
                    m.k_bw, "V", m.v_bw, " needs ", static_bytes + smem_bytes,
                    " B of SMEM per CTA (", smem_bytes, " dynamic), over the ", optin,
                    " B this device allows; use a narrower tile_tokens");
    }
    // The tensor-core body's static SMEM can carry dynamic + static past
    // 48 KB below that dynamic size, so it opts in.
    if (smem_bytes > 48 * 1024 || m.c_mma)
        set_attr(attend, cudaFuncAttributeMaxDynamicSharedMemorySize, smem_bytes);
    if (m.c_mma) {
        // The tensor-core body copies code rows in c_chunk-byte chunks and
        // norms as 4-byte words (cp.async), and its per-warp ring makes SMEM a
        // residency limit, so it takes the largest carveout.
        const int kCh = m.c_chunk;
        TORCH_CHECK(k_packed_dim == m.c_k_row && v_packed_dim == m.c_v_row,
                    "mma decode: packed rows ", k_packed_dim, "/", v_packed_dim, " != ",
                    m.c_k_row, "/", m.c_v_row);
        TORCH_CHECK(reinterpret_cast<uintptr_t>(kv_cache.data_ptr()) % 16 == 0
                        && token_stride % 16 == 0 && page_stride % 16 == 0
                        && k_packed_off % kCh == 0 && v_packed_off % kCh == 0
                        && k_packed_dim % kCh == 0 && v_packed_dim % kCh == 0
                        && k_norm_off % 4 == 0 && v_norm_off % 4 == 0,
                    "mma decode: cache layout is not ", kCh, "-byte chunked");
        request_smem_residency(attend, smem_bytes, 64);
    }

    cudaStream_t stream = at::cuda::getCurrentCUDAStream().stream();

    float* aging_ptr = nullptr;
    if (aging_scores_out_opt.has_value()) aging_ptr = aging_scores_out_opt.value().data_ptr<float>();
    const float* prescale = q_prescale_ptr(q_prescale_opt, head_dim, true);
    const RingPtrs ring = ring_ptrs(m, ring_q_opt, ring_s_opt, ring_tag_opt, num_kv_heads, head_dim,
                                    ring_w, ring_entries);

    TqHostCodecTensors lt = {
        /* k_centroids = */ k_centroids.data_ptr<float>(),
        /* v_centroids = */ v_centroids.data_ptr<float>(),
        /* k_packed_off = */ k_packed_off,
        /* k_norm_off = */ k_norm_off,
        /* v_packed_off = */ v_packed_off,
        /* v_norm_off = */ v_norm_off,
        /* k_packed_dim = */ k_packed_dim,
        /* v_packed_dim = */ v_packed_dim,
        /* norm_pull = */ norm_pull,
        /* vec_dequant = */ vec_dequant,
        /* ring_q = */ ring.q,
        /* ring_s = */ ring.s,
        /* ring_tag = */ ring.tag,
        /* ring_mass = */ ring.mass,
        /* ring_w = */ ring.on ? ring_w : 0,
        /* ring_entries = */ ring.on ? ring_entries : 1,
    };

    torch::Tensor q_in = q;
    if (oscar_q_ptr != nullptr && !q_prerotated) {
        q_in = torch::empty({batch_size, num_qo_heads, head_dim}, q.options());
        oscar_rotate_heads(v, q.data_ptr(), (int)q.stride(0), (int)q.stride(1), oscar_q_ptr,
                           oscar_q_group, q_in.data_ptr(), (int)q_in.stride(0),
                           (int)q_in.stride(1), batch_size, num_qo_heads, m.logical_head_dim,
                           m.head_dim, stream);
    }

    float* lse_ptr = nullptr;
    int lse_stride_n = 0;
    lse_out_ptr(lse_out_opt, batch_size, num_qo_heads, &lse_ptr, &lse_stride_n, true);

    TORCH_CHECK(head_dim == m.logical_head_dim, "unified-splitk reduce: head_dim ", head_dim,
                " != compile-time logical head_dim ", m.logical_head_dim);
    // The reduce writes the normalized output straight to `out`, or, under
    // the OSCAR output fusion, to the rotation's input buffer.
    torch::Tensor red_out = out;
    if (oscar_out_ptr != nullptr)
        red_out = torch::empty({batch_size, num_qo_heads, head_dim}, out.options());
    // One split: the attend CTA writes the output (and LSE) itself and no
    // reduce is launched (same bits). A planned one-split launch merges its
    // chunks in the attend kernel; with more splits the planned reduce does.
    const bool single_final = !planned && m.c_single_final && num_splits == 1 && ring.mass == nullptr;
    const bool plan_merge_here = planned && num_splits == 1 && !rgargs.gate_only && ring.mass == nullptr;
    const int32_t* plan_ptr = planned ? plan_opt.value().data_ptr<int32_t>() : nullptr;

    if (m.headpack) {
        TORCH_CHECK(aging_ptr == nullptr, "head-packed decode build does not emit aging scores");
        const int hp_warps = batch_size * num_kv_heads * num_splits;
        const int hp_smem = m.c_codec_floats * (int)sizeof(float);
        launch(v, kTqAttendHeadpack, dim3((hp_warps + m.hp_warps - 1) / m.hp_warps),
               dim3(m.bdx, m.hp_warps), hp_smem, stream, (const void*)q_in.data_ptr(),
               (const uint8_t*)kv_cache.data_ptr<uint8_t>(), lt,
               (const int32_t*)page_indices.data_ptr<int32_t>(),
               (const int32_t*)page_indptr.data_ptr<int32_t>(),
               (const int32_t*)last_page_len.data_ptr<int32_t>(), partial_o.data_ptr<float>(),
               partial_lse.data_ptr<float>(), token_stride, page_stride, num_kv_heads, page_size,
               (int)q_in.stride(0), (int)q_in.stride(1), num_splits, hp_warps,
               (int)partial_o.stride(0), (int)partial_o.stride(1), (int)partial_o.stride(2),
               (int)partial_lse.stride(0), (int)partial_lse.stride(1), (int)partial_lse.stride(2),
               sliding_window, prescale);
    } else {
        const float* alibi = m.alibi ? alibi_ptr(alibi_slopes_opt, num_qo_heads) : nullptr;
        const RelBiasArgs rb = m.relbias ? rel_bias_args(rel_bias_r_opt, rel_bias_p_opt, num_qo_heads, batch_size) : RelBiasArgs{};
        const dim3 grid1(planned ? plan_items * num_kv_heads : batch_size * num_kv_heads * num_splits);
        const dim3 block1(m.bdx, m.c_block / m.bdx, 1);
        void* final_o = (single_final || plan_merge_here) ? red_out.data_ptr() : nullptr;
        float* final_lse = final_lse_ptr(v, lse_ptr);
        const void* plan = plan_ptr;
        int* counter = plan_merge_here ? const_cast<int*>(plan_ptr + 4 * (plan_items + batch_size))
                                       : nullptr;
        const TqHostFinal fin = final_args(final_o, (int)red_out.stride(0), (int)red_out.stride(1), sink,
                                           final_lse, lse_stride_n, plan, batch_size * num_kv_heads,
                                           counter);
        if (m.alibi)
            launch(v, kTqAttendCodec, grid1, block1, smem_bytes, stream,
                   (const void*)q_in.data_ptr(), (const uint8_t*)kv_cache.data_ptr<uint8_t>(), lt,
                   (const int32_t*)page_indices.data_ptr<int32_t>(),
                   (const int32_t*)page_indptr.data_ptr<int32_t>(),
                   (const int32_t*)last_page_len.data_ptr<int32_t>(), partial_o.data_ptr<float>(),
                   partial_lse.data_ptr<float>(), token_stride, page_stride, num_kv_heads,
                   head_dim, page_size, (int)q_in.stride(0), (int)q_in.stride(1), num_splits,
                   (int)partial_o.stride(0), (int)partial_o.stride(1), (int)partial_o.stride(2),
                   (int)partial_lse.stride(0), (int)partial_lse.stride(1),
                   (int)partial_lse.stride(2), sliding_window, aging_ptr, aging_window_start,
                   w_track, num_qo_heads, prescale, fin, alibi);
        else if (m.relbias)
            launch(v, kTqAttendCodec, grid1, block1, smem_bytes, stream,
                   (const void*)q_in.data_ptr(), (const uint8_t*)kv_cache.data_ptr<uint8_t>(), lt,
                   (const int32_t*)page_indices.data_ptr<int32_t>(),
                   (const int32_t*)page_indptr.data_ptr<int32_t>(),
                   (const int32_t*)last_page_len.data_ptr<int32_t>(), partial_o.data_ptr<float>(),
                   partial_lse.data_ptr<float>(), token_stride, page_stride, num_kv_heads,
                   head_dim, page_size, (int)q_in.stride(0), (int)q_in.stride(1), num_splits,
                   (int)partial_o.stride(0), (int)partial_o.stride(1), (int)partial_o.stride(2),
                   (int)partial_lse.stride(0), (int)partial_lse.stride(1),
                   (int)partial_lse.stride(2), sliding_window, aging_ptr, aging_window_start,
                   w_track, num_qo_heads, prescale, fin, rb.r, rb.p, rb.e, rb.row);
        else
            launch(v, kTqAttendCodec, grid1, block1, smem_bytes, stream,
                   (const void*)q_in.data_ptr(), (const uint8_t*)kv_cache.data_ptr<uint8_t>(), lt,
                   (const int32_t*)page_indices.data_ptr<int32_t>(),
                   (const int32_t*)page_indptr.data_ptr<int32_t>(),
                   (const int32_t*)last_page_len.data_ptr<int32_t>(), partial_o.data_ptr<float>(),
                   partial_lse.data_ptr<float>(), token_stride, page_stride, num_kv_heads,
                   head_dim, page_size, (int)q_in.stride(0), (int)q_in.stride(1), num_splits,
                   (int)partial_o.stride(0), (int)partial_o.stride(1), (int)partial_o.stride(2),
                   (int)partial_lse.stride(0), (int)partial_lse.stride(1),
                   (int)partial_lse.stride(2), sliding_window, aging_ptr, aging_window_start,
                   w_track, num_qo_heads, prescale, fin);
    }

    const int groups = (reduce_groups < num_splits) ? reduce_groups : num_splits;
    if (single_final || plan_merge_here) {
        // Written, or merged, by the attend CTAs.
    } else if (planned) {
        g_epilogue_fused = split_reduce(v, partial_o, partial_lse, red_out.data_ptr(),
                     (int)red_out.stride(0), (int)red_out.stride(1), batch_size, num_qo_heads,
                     num_splits, sink, lse_ptr, lse_stride_n, stream, plan_ptr + 4 * plan_items,
                     rgp, nullptr, 0, ring.mass);
    } else if (groups <= 1) {
        g_epilogue_fused = split_reduce(v, partial_o, partial_lse, red_out.data_ptr(),
                     (int)red_out.stride(0), (int)red_out.stride(1), batch_size, num_qo_heads,
                     num_splits, sink, lse_ptr, lse_stride_n, stream, nullptr, rgp, nullptr, 0,
                     ring.mass);
    } else {
        group_reduce(v, partial_o, partial_lse, red_out.data_ptr(), (int)red_out.stride(0),
                     (int)red_out.stride(1), batch_size, num_qo_heads, num_splits, groups, sink,
                     lse_ptr, lse_stride_n, stream, nullptr, 0, ring.mass);
    }

    if (oscar_out_ptr != nullptr) {
        oscar_rotate_heads(v, red_out.data_ptr(), (int)red_out.stride(0), (int)red_out.stride(1),
                           oscar_out_ptr, oscar_out_group, out.data_ptr(), (int)out.stride(0),
                           (int)out.stride(1), batch_size, num_qo_heads, m.head_dim,
                           m.logical_head_dim, stream);
    }
    return out;
}

// ── the bypass decode (tq_decode_unified_splitk_bypass) ─────────────
// The slab is handed in as uint8, so nothing about it says which 16-bit type
// its bytes are; Q and O are the only typed tensors on this path and the
// engine builds all three from one model dtype. Checking them is how a slab
// built for the other type is caught.
inline void check_bypass_io_dtype(const TqDecodeMeta& m, const torch::Tensor& q,
                                  const torch::Tensor& out)
{
    const auto io = m.io_fp16 ? torch::kHalf : torch::kBFloat16;
    TORCH_CHECK(q.scalar_type() == io, "unified-splitk bypass: q is ", q.scalar_type(),
                " but this kernel was compiled for ", io,
                ". The paged K/V slab carries no dtype tag and bf16/fp16 are the "
                "same width, so a mismatch here would be read as the compiled type "
                "rather than converted. Compile the arm that matches the model.");
    TORCH_CHECK(out.scalar_type() == io, "unified-splitk bypass: out is ", out.scalar_type(),
                " but this kernel was compiled for ", io);
}

inline torch::Tensor decode_bypass(
    const Variant& v, torch::Tensor q, torch::Tensor kv_cache, torch::Tensor page_indices,
    torch::Tensor page_indptr, torch::Tensor last_page_len, int num_kv_heads, int page_size,
    int k_off, int v_off, int num_splits, c10::optional<torch::Tensor> out_opt,
    int sliding_window, c10::optional<torch::Tensor> lse_out_opt,
    c10::optional<torch::Tensor> attn_sink_opt, c10::optional<torch::Tensor> q_prescale_opt,
    int reduce_groups, c10::optional<torch::Tensor> plan_opt, float q_scale,
    c10::optional<torch::Tensor> alibi_slopes_opt,
    c10::optional<torch::Tensor> rel_bias_r_opt, c10::optional<torch::Tensor> rel_bias_p_opt,
    c10::optional<torch::Tensor> rot_opt = c10::nullopt,
    c10::optional<torch::Tensor> gate_opt = c10::nullopt)
{
    const TqDecodeMeta& m = v.m;
    int batch_size = q.size(0), num_qo_heads = q.size(1), head_dim = q.size(2);
    TORCH_CHECK(num_qo_heads == num_kv_heads * m.gqa, "num_qo_heads ", num_qo_heads,
                " != num_kv_heads ", num_kv_heads, " * TQ_GQA_RATIO ", m.gqa);
    TORCH_CHECK(head_dim == m.logical_head_dim, "unified-splitk bypass: head_dim ", head_dim,
                " != compile-time logical head_dim ", m.logical_head_dim);
    TORCH_CHECK(reduce_groups >= 1, "reduce_groups must be >= 1 (got ", reduce_groups, ")");
    const Sink sink = attn_sink_arg(attn_sink_opt, num_qo_heads, batch_size);
    g_epilogue_fused = false;
    const RotGateArgs rgargs = rot_gate_args(v, rot_opt, gate_opt, batch_size, num_qo_heads, head_dim);
    const TqHostRotGate* rgp = rgargs.on ? &rgargs.a : nullptr;
    int64_t token_stride = kv_cache.stride(1);
    int64_t page_stride = kv_cache.stride(0);

    const auto io = m.io_fp16 ? torch::kHalf : torch::kBFloat16;
    auto out = out_opt.has_value()
        ? out_opt.value()
        : torch::empty({batch_size, num_qo_heads, head_dim},
                       torch::TensorOptions().dtype(io).device(q.device()));
    check_bypass_io_dtype(m, q, out);

    // Same gate and layout as the codec decode's plan.
    const bool planned = m.b_single_final && plan_opt.has_value();
    const int plan_items = batch_size * (num_splits + 1);
    if (planned) check_plan(plan_opt.value(), batch_size, num_splits, num_kv_heads, plan_items);
    const bool plan_merge_here = planned && num_splits == 1 && !rgargs.on;
    const int groups = (reduce_groups < num_splits) ? reduce_groups : num_splits;
    const bool single_final = !planned && m.b_single_final && num_splits == 1 && !rgargs.on;
    const bool merge_here = plan_merge_here || single_final;

    const auto f32 = torch::TensorOptions().dtype(torch::kFloat32).device(q.device());
    auto partial_o = planned ? torch::empty({1, plan_items, num_qo_heads, m.head_dim}, f32)
                             : torch::empty({batch_size, num_splits, num_qo_heads, m.head_dim}, f32);
    auto partial_lse = planned ? torch::empty({1, plan_items, num_qo_heads, 2}, f32)
                               : torch::empty({batch_size, num_splits, num_qo_heads, 2}, f32);

    const void* attend = v.k.k[kTqAttendBypass];
    const int smem_bytes = m.b_smem;
    // The tensor-core body's static SMEM can carry dynamic + static past
    // 48 KB below that dynamic size, so it opts in.
    if (smem_bytes > 48 * 1024 || m.b_mma)
        set_attr(attend, cudaFuncAttributeMaxDynamicSharedMemorySize, smem_bytes);
    if (m.b_mma) {
        // The rows copy as b_chunk-byte chunks straight into the tiles.
        const int kCh = m.b_chunk;
        TORCH_CHECK(reinterpret_cast<uintptr_t>(kv_cache.data_ptr()) % kCh == 0
                        && kv_cache.stride(0) * kv_cache.element_size() % kCh == 0
                        && kv_cache.stride(1) * kv_cache.element_size() % kCh == 0
                        && k_off % kCh == 0 && v_off % kCh == 0 && head_dim * 2 % kCh == 0,
                    "mma decode: bypass slab layout is not ", kCh, "-byte chunked");
        request_smem_residency(attend, smem_bytes, 64);
    }

    cudaStream_t stream = at::cuda::getCurrentCUDAStream().stream();
    const float* prescale = q_prescale_ptr(q_prescale_opt, head_dim, false);

    TqHostBypassTensors lt = {
        /* k_off = */ k_off,
        /* v_off = */ v_off,
        /* k_dim_bytes = */ m.b_elem_bytes * head_dim,
        /* v_dim_bytes = */ m.b_elem_bytes * head_dim,
        /* q_scale = */ q_scale,
    };

    float* lse_ptr = nullptr;
    int lse_stride_n = 0;
    lse_out_ptr(lse_out_opt, batch_size, num_qo_heads, &lse_ptr, &lse_stride_n, false);

    const dim3 grid1(planned ? plan_items * num_kv_heads : batch_size * num_kv_heads * num_splits);
    const float* alibi = m.alibi ? alibi_ptr(alibi_slopes_opt, num_qo_heads) : nullptr;
    const RelBiasArgs rb = m.relbias ? rel_bias_args(rel_bias_r_opt, rel_bias_p_opt, num_qo_heads, batch_size) : RelBiasArgs{};
    const dim3 block1(m.bdx, m.b_block / m.bdx, 1);
    const int32_t* plan_ptr = planned ? plan_opt.value().data_ptr<int32_t>() : nullptr;
    const void* gate_only = rgargs.gate_only ? rgargs.a.gate : nullptr;
    const int gate_stride = rgargs.gate_only ? rgargs.a.gate_stride : 0;
    void* final_o = merge_here ? out.data_ptr() : nullptr;
    float* final_lse = final_lse_ptr(v, lse_ptr);
    const void* plan = plan_ptr;
    int* counter =
        plan_merge_here ? const_cast<int*>(plan_ptr + 4 * (plan_items + batch_size)) : nullptr;
    const TqHostFinal fin = final_args(final_o, (int)out.stride(0), (int)out.stride(1), sink, final_lse,
                                       lse_stride_n, plan, batch_size * num_kv_heads, counter,
                                       merge_here ? gate_only : nullptr,
                                       merge_here ? gate_stride : 0);
    if (m.alibi)
        launch(v, kTqAttendBypass, grid1, block1, smem_bytes, stream, (const void*)q.data_ptr(),
                   (const uint8_t*)kv_cache.data_ptr<uint8_t>(), lt,
                   (const int32_t*)page_indices.data_ptr<int32_t>(),
                   (const int32_t*)page_indptr.data_ptr<int32_t>(),
                   (const int32_t*)last_page_len.data_ptr<int32_t>(), partial_o.data_ptr<float>(),
                   partial_lse.data_ptr<float>(), token_stride, page_stride, num_kv_heads, head_dim,
                   page_size, (int)q.stride(0), (int)q.stride(1), num_splits,
                   (int)partial_o.stride(0), (int)partial_o.stride(1), (int)partial_o.stride(2),
                   (int)partial_lse.stride(0), (int)partial_lse.stride(1),
                   (int)partial_lse.stride(2), sliding_window, (float*)nullptr, 0, 0, num_qo_heads,
                   prescale, fin, alibi);
    else if (m.relbias)
        launch(v, kTqAttendBypass, grid1, block1, smem_bytes, stream, (const void*)q.data_ptr(),
                   (const uint8_t*)kv_cache.data_ptr<uint8_t>(), lt,
                   (const int32_t*)page_indices.data_ptr<int32_t>(),
                   (const int32_t*)page_indptr.data_ptr<int32_t>(),
                   (const int32_t*)last_page_len.data_ptr<int32_t>(), partial_o.data_ptr<float>(),
                   partial_lse.data_ptr<float>(), token_stride, page_stride, num_kv_heads, head_dim,
                   page_size, (int)q.stride(0), (int)q.stride(1), num_splits,
                   (int)partial_o.stride(0), (int)partial_o.stride(1), (int)partial_o.stride(2),
                   (int)partial_lse.stride(0), (int)partial_lse.stride(1),
                   (int)partial_lse.stride(2), sliding_window, (float*)nullptr, 0, 0, num_qo_heads,
                   prescale, fin, rb.r, rb.p, rb.e, rb.row);
    else
        launch(v, kTqAttendBypass, grid1, block1, smem_bytes, stream, (const void*)q.data_ptr(),
                   (const uint8_t*)kv_cache.data_ptr<uint8_t>(), lt,
                   (const int32_t*)page_indices.data_ptr<int32_t>(),
                   (const int32_t*)page_indptr.data_ptr<int32_t>(),
                   (const int32_t*)last_page_len.data_ptr<int32_t>(), partial_o.data_ptr<float>(),
                   partial_lse.data_ptr<float>(), token_stride, page_stride, num_kv_heads, head_dim,
                   page_size, (int)q.stride(0), (int)q.stride(1), num_splits,
                   (int)partial_o.stride(0), (int)partial_o.stride(1), (int)partial_o.stride(2),
                   (int)partial_lse.stride(0), (int)partial_lse.stride(1),
                   (int)partial_lse.stride(2), sliding_window, (float*)nullptr, 0, 0, num_qo_heads,
                   prescale, fin);

    // The same reduce as the codec decode.
    if (merge_here) {
        // Merged (and gated, when out_gate is provided) by the attend CTAs.
        g_epilogue_fused = gate_only != nullptr;
    } else if (planned) {
        g_epilogue_fused = split_reduce(v, partial_o, partial_lse, out.data_ptr(),
                     (int)out.stride(0), (int)out.stride(1), batch_size, num_qo_heads, num_splits,
                     sink, lse_ptr, lse_stride_n, stream, plan_ptr + 4 * plan_items, rgp,
                     gate_only, gate_stride);
    } else if (groups <= 1) {
        g_epilogue_fused = split_reduce(v, partial_o, partial_lse, out.data_ptr(),
                     (int)out.stride(0), (int)out.stride(1), batch_size, num_qo_heads, num_splits,
                     sink, lse_ptr, lse_stride_n, stream, nullptr, rgp, gate_only, gate_stride);
    } else {
        group_reduce(v, partial_o, partial_lse, out.data_ptr(), (int)out.stride(0),
                     (int)out.stride(1), batch_size, num_qo_heads, num_splits, groups, sink,
                     lse_ptr, lse_stride_n, stream, gate_only, gate_stride);
        g_epilogue_fused = gate_only != nullptr;
    }
    return out;
}

// ── the MTP / verify decodes (TQ_BLOCK_M > 1) ───────────────────────
// Q and out are (num_seqs, block_m, num_qo_heads, head_dim); the split
// partials carry the row: (num_seqs, num_splits, block_m, heads, D).

inline void mtp_reduce(const Variant& v, const torch::Tensor& partial_o,
                       const torch::Tensor& partial_lse, const torch::Tensor& red_out,
                       int num_seqs, int num_qo_heads, int num_splits, Sink sink,
                       float* lse_ptr, int lse_stride_seq, int lse_stride_tok, cudaStream_t stream,
                       const void* out_gate = nullptr, int out_gate_stride = 0,
                       int reduce_nwarps = 0)
{
    const TqDecodeMeta& m = v.m;
    // Multi-warp MTP reduce: from meta ABI 9 every MTP build carries {1, 4, 8} warps
    // and selects the kernel at launch time.
    const int nw = (m.abi >= 9 && reduce_nwarps > 0) ? reduce_nwarps : m.reduce_nwarps;
    int base_role = kTqMtpReduce;
    if (m.abi >= 9) {
        TORCH_CHECK(nw == 1 || nw == 4 || nw == 8,
                    "mtp_reduce: reduce_nwarps must be 1, 4, or 8 (got ", nw, ")");
        if (nw == 4) base_role = kTqMtpReduce4;
        else if (nw == 8) base_role = kTqMtpReduce8;
    }
    const int red_smem_bytes = (2 * nw + nw * 32 * (m.head_dim / 32)) * (int)sizeof(float);
    launch(v, reduce_role(v, base_role, lse_ptr), dim3(num_seqs * m.block_m * num_qo_heads),
           dim3(32, nw),
           red_smem_bytes, stream, (const float*)partial_o.data_ptr<float>(),
           (const float*)partial_lse.data_ptr<float>(), red_out.data_ptr(), num_splits,
           num_qo_heads, m.block_m, (int)partial_o.stride(0), (int)partial_o.stride(1),
           (int)partial_o.stride(2), (int)partial_o.stride(3), (int)partial_lse.stride(0),
           (int)partial_lse.stride(1), (int)partial_lse.stride(2), (int)partial_lse.stride(3),
           (int)red_out.stride(0), (int)red_out.stride(1), (int)red_out.stride(2), sink, lse_ptr,
           lse_stride_seq, lse_stride_tok, out_gate, out_gate_stride);
}

inline void mtp_lse_out(const c10::optional<torch::Tensor>& lse_out_opt, int num_seqs, int block_m,
                        int num_qo_heads, float** ptr, int* stride_seq, int* stride_tok)
{
    *ptr = nullptr;
    *stride_seq = *stride_tok = 0;
    if (!lse_out_opt.has_value()) return;
    auto& t = lse_out_opt.value();
    TORCH_CHECK(t.dtype() == torch::kFloat32, "lse_out must be fp32");
    TORCH_CHECK(t.dim() == 3, "lse_out must be rank 3 (num_seqs, block_m, num_qo_heads)");
    TORCH_CHECK(t.size(0) == num_seqs && t.size(1) == block_m && t.size(2) == num_qo_heads,
                "lse_out shape must be (num_seqs, block_m, num_qo_heads)");
    *ptr = t.data_ptr<float>();
    *stride_seq = (int)t.stride(0);
    *stride_tok = (int)t.stride(1);
}

inline torch::Tensor decode_mtp_codec(
    const Variant& v, torch::Tensor q, torch::Tensor kv_cache, torch::Tensor k_centroids,
    torch::Tensor v_centroids, torch::Tensor page_indices, torch::Tensor page_indptr,
    torch::Tensor last_page_len, int num_kv_heads, int page_size, int k_packed_off,
    int k_norm_off, int v_packed_off, int v_norm_off, int k_packed_dim, int v_packed_dim,
    int num_splits, c10::optional<torch::Tensor> out_opt, int sliding_window,
    c10::optional<torch::Tensor> aging_scores_out_opt, int aging_window_start, int w_track,
    c10::optional<torch::Tensor> lse_out_opt, c10::optional<torch::Tensor> attn_sink_opt,
    c10::optional<torch::Tensor> q_prescale_opt, c10::optional<torch::Tensor> oscar_q_opt,
    c10::optional<torch::Tensor> oscar_out_opt, int vec_dequant,
    c10::optional<torch::Tensor> ring_q_opt, c10::optional<torch::Tensor> ring_s_opt,
    c10::optional<torch::Tensor> ring_tag_opt, int ring_w, int ring_entries, int norm_stride,
    int reduce_nwarps,
    c10::optional<torch::Tensor> page_token_mask_opt,
    c10::optional<torch::Tensor> alibi_slopes_opt,
    c10::optional<torch::Tensor> rel_bias_r_opt, c10::optional<torch::Tensor> rel_bias_p_opt,
    c10::optional<torch::Tensor> rot_opt = c10::nullopt,
    c10::optional<torch::Tensor> gate_opt = c10::nullopt)
{
    const TqDecodeMeta& m = v.m;
    const int M = m.block_m;
    TORCH_CHECK(vec_dequant == 0 || vec_dequant == 1, "vec_dequant must be 0 or 1 (got ",
                vec_dequant, ")");
    TORCH_CHECK(q.dim() == 4, "mtp unified-splitk expects q rank 4");
    TORCH_CHECK(q.size(1) == M, "Q dim 1 must equal compile-time BLOCK_M=", M, " (got ", q.size(1),
                ")");
    int num_seqs = q.size(0);
    int num_qo_heads = q.size(2);
    int head_dim = q.size(3);
    TORCH_CHECK(num_qo_heads == num_kv_heads * m.gqa, "num_qo_heads ", num_qo_heads,
                " != num_kv_heads ", num_kv_heads, " * TQ_GQA_RATIO ", m.gqa);
    if (!(m.abi >= 9 && m.logical_head_dim == m.head_dim)) {
        TORCH_CHECK(oscar_q_opt.has_value() == bool(m.fuse_oscar_q),
                    "oscar_q presence must match the compiled OSCAR Q variant");
        TORCH_CHECK(oscar_out_opt.has_value() == bool(m.fuse_oscar_out),
                    "oscar_out presence must match the compiled OSCAR output variant");
    }
    int oscar_q_group = 1, oscar_out_group = 1;
    const void* oscar_q_ptr =
        oscar_matrix_ptr(oscar_q_opt, "oscar_q", num_qo_heads, head_dim, &oscar_q_group);
    const void* oscar_out_ptr =
        oscar_matrix_ptr(oscar_out_opt, "oscar_out", num_qo_heads, head_dim, &oscar_out_group);
    const Sink sink = attn_sink_arg(attn_sink_opt, num_qo_heads, num_seqs * M);
    g_epilogue_fused = false;
    int64_t token_stride = kv_cache.stride(1);
    int64_t page_stride = kv_cache.stride(0);
    TORCH_CHECK(norm_stride >= 0 && norm_stride % 4 == 0 && norm_stride < token_stride,
                "norm_stride ", norm_stride, " (token stride ", token_stride, ")");
    if (norm_stride > 0) token_stride -= norm_stride;
    const int norm_pull = norm_stride > 0 ? (int)(token_stride - norm_stride) : 0;

    auto out = out_opt.has_value()
        ? out_opt.value()
        : torch::empty({num_seqs, M, num_qo_heads, head_dim},
                       torch::TensorOptions().dtype(torch::kBFloat16).device(q.device()));
    const TqDecodeRole attend_role =
        (sliding_window > 0 && m.abi >= 10) ? kTqMtpAttendCodecSwa : kTqMtpAttendCodec;
    const TqDecodeRole aging_role =
        (sliding_window > 0 && m.abi >= 10) ? kTqMtpAgingSumSwa : kTqMtpAgingSum;
    const void* attend = v.k.k[attend_role];
    const bool wide = m.cm_wide != 0, verify = m.cm_verify_mma != 0;
    const int smem_bytes = m.cm_smem;
    // The stream-K verify: a persistent grid, two slots of the block's
    // (row, head) columns per CTA, merged in the kernel (no reduce).
    const bool streamk = m.c_streamk != 0;
    if (streamk) {
        set_attr(attend, cudaFuncAttributeMaxDynamicSharedMemorySize, smem_bytes);
        request_smem_residency(attend, smem_bytes, 64);
    }
    const int sk_ctas = streamk ? streamk_grid(attend, m.bdx * m.cm_block_y, smem_bytes, 0) : 0;
    const auto f32 = torch::TensorOptions().dtype(torch::kFloat32).device(q.device());
    auto partial_o = streamk ? torch::empty({1, 2 * sk_ctas, M, m.gqa, m.head_dim}, f32)
                             : torch::empty({num_seqs, num_splits, M, num_qo_heads, m.head_dim}, f32);
    auto partial_lse = streamk ? torch::empty({1, 2 * sk_ctas, M, m.gqa, 2}, f32)
                               : torch::empty({num_seqs, num_splits, M, num_qo_heads, 2}, f32);
    if (wide) {
        // The wide body copies each 128-dim slice's bitstream in 16-byte chunks.
        TORCH_CHECK(k_packed_dim == m.head_dim * m.k_bw / 8 && v_packed_dim == m.head_dim * m.v_bw / 8,
                    "mma verify: packed rows ", k_packed_dim, "/", v_packed_dim);
        TORCH_CHECK(reinterpret_cast<uintptr_t>(kv_cache.data_ptr()) % 16 == 0
                        && token_stride % 16 == 0 && page_stride % 16 == 0
                        && k_packed_off % 16 == 0 && v_packed_off % 16 == 0
                        && k_norm_off % 4 == 0 && v_norm_off % 4 == 0,
                    "mma verify: cache layout is not 16-byte chunked");
    }
    if (verify) {
        const int kCh = m.cm_chunk;
        TORCH_CHECK(k_packed_dim == m.cm_k_row && v_packed_dim == m.cm_v_row,
                    "mma verify: packed rows ", k_packed_dim, "/", v_packed_dim, " != ", m.cm_k_row,
                    "/", m.cm_v_row);
        TORCH_CHECK(reinterpret_cast<uintptr_t>(kv_cache.data_ptr()) % 16 == 0
                        && token_stride % 16 == 0 && page_stride % 16 == 0
                        && k_packed_off % kCh == 0 && v_packed_off % kCh == 0
                        && k_packed_dim % kCh == 0 && v_packed_dim % kCh == 0
                        && k_norm_off % 4 == 0 && v_norm_off % 4 == 0,
                    "mma verify: cache layout is not ", kCh, "-byte chunked");
        // Every token group of the tensor-core body holds its own sub-tiles and
        // ring; say which axis to narrow rather than fail the launch.
        static thread_local const void* last_verify_kern = nullptr;
        static thread_local int last_verify_static_smem = 0;
        if (last_verify_kern != attend) {
            cudaFuncAttributes fa{};
            cudaFuncGetAttributes(&fa, attend);
            last_verify_kern = attend;
            last_verify_static_smem = (int)fa.sharedSizeBytes;
        }
        const int optin = device_smem_optin();
        TORCH_CHECK(last_verify_static_smem + smem_bytes <= optin, "mma verify: tile_tokens=",
                    m.tile_tokens, " (", m.cm_mma_warps, " token groups) at block_m=", M, " needs ",
                    last_verify_static_smem + smem_bytes, " B of SMEM per CTA, over the ", optin,
                    " B this device allows; use a narrower tile_tokens");
    }
    if (smem_bytes > 48 * 1024 || wide || verify)
        set_attr(attend, cudaFuncAttributeMaxDynamicSharedMemorySize, smem_bytes);
    request_smem_residency(attend, smem_bytes, verify ? 64 : m.mtp_target_blocks);

    cudaStream_t stream = at::cuda::getCurrentCUDAStream().stream();

    float* aging_ptr = nullptr;
    // The wide verify's per-row scores (tq_verify_wide_aging_sum sums them).
    torch::Tensor aging_rows;
    if (aging_scores_out_opt.has_value()) {
        aging_ptr = aging_scores_out_opt.value().data_ptr<float>();
        if (wide) aging_rows = torch::empty({num_seqs, M, num_qo_heads, w_track}, f32);
    }
    float* aging_phase1 = (wide && aging_ptr != nullptr) ? aging_rows.data_ptr<float>() : aging_ptr;
    const float* prescale = q_prescale_ptr(q_prescale_opt, head_dim, true);
    const RingPtrs ring = ring_ptrs(m, ring_q_opt, ring_s_opt, ring_tag_opt, num_kv_heads, head_dim,
                                    ring_w, ring_entries);
    TqHostCodecTensors lt = {
        k_centroids.data_ptr<float>(), v_centroids.data_ptr<float>(), k_packed_off, k_norm_off,
        v_packed_off, v_norm_off, k_packed_dim, v_packed_dim, norm_pull, vec_dequant, ring.q,
        ring.s, ring.tag, ring.mass, ring.on ? ring_w : 0, ring.on ? ring_entries : 1,
    };

    torch::Tensor q_in = q;
    if (oscar_q_ptr != nullptr) {
        q_in = torch::empty({num_seqs, M, num_qo_heads, head_dim}, q.options());
        oscar_rotate_heads4(v, q, oscar_q_ptr, oscar_q_group, q_in, m.logical_head_dim,
                            m.head_dim, stream);
    }

    const dim3 grid1(num_seqs * num_kv_heads * num_splits * m.mtp_row_groups);
    const dim3 block1(m.bdx, m.cm_block_y, 1);
    const float* alibi = m.alibi ? alibi_ptr(alibi_slopes_opt, num_qo_heads) : nullptr;
    const RelBiasArgs rb = m.relbias ? rel_bias_args(rel_bias_r_opt, rel_bias_p_opt, num_qo_heads, num_seqs * M) : RelBiasArgs{};
#define TQ_MTP_CODEC_ARGS                                                                      \
    (const void*)q_in.data_ptr(), (const uint8_t*)kv_cache.data_ptr<uint8_t>(), lt,            \
        (const int32_t*)page_indices.data_ptr<int32_t>(),                                      \
        (const int32_t*)page_indptr.data_ptr<int32_t>(),                                       \
        (const int32_t*)last_page_len.data_ptr<int32_t>(), partial_o.data_ptr<float>(),        \
        partial_lse.data_ptr<float>(), token_stride, page_stride, num_kv_heads, head_dim,      \
        page_size, (int)q_in.stride(0), (int)q_in.stride(1), (int)q_in.stride(2),             \
        streamk ? num_seqs : num_splits,                                                       \
        (int)partial_o.stride(0), (int)partial_o.stride(1), (int)partial_o.stride(2),          \
        (int)partial_o.stride(3), (int)partial_lse.stride(0), (int)partial_lse.stride(1),      \
        (int)partial_lse.stride(2), (int)partial_lse.stride(3), sliding_window, aging_phase1,  \
        aging_window_start, w_track, num_qo_heads, prescale
    torch::Tensor red_out = out;
    if (oscar_out_ptr != nullptr)
        red_out = torch::empty({num_seqs, M, num_qo_heads, head_dim}, out.options());
    float* lse_ptr = nullptr;
    int lse_stride_seq = 0, lse_stride_tok = 0;
    mtp_lse_out(lse_out_opt, num_seqs, M, num_qo_heads, &lse_ptr, &lse_stride_seq, &lse_stride_tok);
    const RotGateArgs rg = oscar_out_ptr == nullptr
        ? rot_gate_args(v, rot_opt, gate_opt, num_seqs * M, num_qo_heads, head_dim)
        : RotGateArgs{};
    const void* const gate_only = rg.gate_only ? rg.a.gate : nullptr;
    const int gate_stride = rg.gate_only ? rg.a.gate_stride : 0;
    const uint16_t* page_token_mask = nullptr;
    if (page_token_mask_opt.has_value()) {
        const auto& pm = page_token_mask_opt.value();
        TORCH_CHECK(streamk, "page_token_mask requires the packed stream-K verify kernel");
        TORCH_CHECK(pm.is_cuda() && pm.is_contiguous() && pm.dim() == 1
                        && (pm.scalar_type() == torch::kInt16
                            || pm.scalar_type() == torch::kUInt16),
                    "page_token_mask must be a contiguous 1-D int16/uint16 CUDA tensor");
        TORCH_CHECK(pm.numel() >= page_indices.numel(), "page_token_mask length ", pm.numel(),
                    " < page_indices length ", page_indices.numel());
        page_token_mask = reinterpret_cast<const uint16_t*>(pm.data_ptr());
    }
    if (streamk) {
        const TqHostFinal fin = final_args(red_out.data_ptr(), (int)red_out.stride(0),
                                           (int)red_out.stride(2), sink, lse_ptr, lse_stride_seq,
                                           nullptr, 0, streamk_counters(2 * sk_ctas * 8),
                                           gate_only, gate_stride);
        g_epilogue_fused = gate_only != nullptr;
        const dim3 sk_grid(sk_ctas);
        if (m.alibi)
            launch(v, attend_role, sk_grid, block1, smem_bytes, stream, TQ_MTP_CODEC_ARGS, fin,
                   (int)red_out.stride(1), lse_stride_tok, page_token_mask, alibi);
        else if (m.relbias)
            launch(v, attend_role, sk_grid, block1, smem_bytes, stream, TQ_MTP_CODEC_ARGS, fin,
                   (int)red_out.stride(1), lse_stride_tok, page_token_mask, rb.r, rb.p, rb.e,
                   rb.row);
        else
            launch(v, attend_role, sk_grid, block1, smem_bytes, stream, TQ_MTP_CODEC_ARGS, fin,
                   (int)red_out.stride(1), lse_stride_tok, page_token_mask);
    } else if (m.alibi)
        launch(v, attend_role, grid1, block1, smem_bytes, stream, TQ_MTP_CODEC_ARGS, alibi);
    else if (m.relbias)
        launch(v, attend_role, grid1, block1, smem_bytes, stream, TQ_MTP_CODEC_ARGS, rb.r, rb.p, rb.e,
               rb.row);
    else
        launch(v, attend_role, grid1, block1, smem_bytes, stream, TQ_MTP_CODEC_ARGS);
#undef TQ_MTP_CODEC_ARGS
    if (wide && m.emit_aging && aging_ptr != nullptr && w_track > 0)
        launch(v, aging_role, dim3(num_seqs * num_qo_heads), dim3(128), 0, stream,
               (const float*)aging_rows.data_ptr<float>(), aging_ptr,
               (const int32_t*)page_indptr.data_ptr<int32_t>(),
               (const int32_t*)last_page_len.data_ptr<int32_t>(), page_size, num_qo_heads,
               w_track, aging_window_start, sliding_window);

    TORCH_CHECK(head_dim == m.logical_head_dim, "unified-splitk-mtp reduce: head_dim ", head_dim,
                " != compile-time logical head_dim ", m.logical_head_dim);
    // Under the OSCAR output fusion the reduce fills the rotation's input.
    if (!streamk) {
        mtp_reduce(v, partial_o, partial_lse, red_out, num_seqs, num_qo_heads, num_splits, sink,
                   lse_ptr, lse_stride_seq, lse_stride_tok, stream, gate_only, gate_stride,
                   reduce_nwarps);
        g_epilogue_fused = gate_only != nullptr;
    }
    if (oscar_out_ptr != nullptr) {
        oscar_rotate_heads4(v, red_out, oscar_out_ptr, oscar_out_group, out, m.head_dim,
                            m.logical_head_dim, stream);
    }
    return out;
}

inline torch::Tensor decode_mtp_bypass(
    const Variant& v, torch::Tensor q, torch::Tensor kv_cache, torch::Tensor page_indices,
    torch::Tensor page_indptr, torch::Tensor last_page_len, int num_kv_heads, int page_size,
    int k_off, int v_off, int num_splits, c10::optional<torch::Tensor> out_opt,
    int sliding_window, c10::optional<torch::Tensor> lse_out_opt,
    c10::optional<torch::Tensor> attn_sink_opt, c10::optional<torch::Tensor> q_prescale_opt,
    float q_scale, int reduce_nwarps,
    c10::optional<torch::Tensor> alibi_slopes_opt,
    c10::optional<torch::Tensor> rel_bias_r_opt, c10::optional<torch::Tensor> rel_bias_p_opt,
    c10::optional<torch::Tensor> rot_opt = c10::nullopt,
    c10::optional<torch::Tensor> gate_opt = c10::nullopt)
{
    const TqDecodeMeta& m = v.m;
    const int M = m.block_m;
    TORCH_CHECK(q.dim() == 4, "mtp unified-splitk bypass expects q rank 4");
    TORCH_CHECK(q.size(1) == M, "Q dim 1 must equal compile-time BLOCK_M=", M, " (got ", q.size(1),
                ")");
    int num_seqs = q.size(0);
    int num_qo_heads = q.size(2);
    int head_dim = q.size(3);
    TORCH_CHECK(num_qo_heads == num_kv_heads * m.gqa, "num_qo_heads ", num_qo_heads,
                " != num_kv_heads ", num_kv_heads, " * TQ_GQA_RATIO ", m.gqa);
    TORCH_CHECK(head_dim == m.logical_head_dim, "unified-splitk-mtp bypass: head_dim ", head_dim,
                " != compile-time logical head_dim ", m.logical_head_dim);
    const Sink sink = attn_sink_arg(attn_sink_opt, num_qo_heads, num_seqs * M);
    g_epilogue_fused = false;
    int64_t token_stride = kv_cache.stride(1);
    int64_t page_stride = kv_cache.stride(0);
    const auto io = m.io_fp16 ? torch::kHalf : torch::kBFloat16;
    auto out = out_opt.has_value()
        ? out_opt.value()
        : torch::empty({num_seqs, M, num_qo_heads, head_dim},
                       torch::TensorOptions().dtype(io).device(q.device()));
    check_bypass_io_dtype(m, q, out);
    const auto f32 = torch::TensorOptions().dtype(torch::kFloat32).device(q.device());
    auto partial_o = torch::empty({num_seqs, num_splits, M, num_qo_heads, m.head_dim}, f32);
    auto partial_lse = torch::empty({num_seqs, num_splits, M, num_qo_heads, 2}, f32);

    const TqDecodeRole attend_role =
        (sliding_window > 0 && m.abi >= 10) ? kTqMtpAttendBypassSwa : kTqMtpAttendBypass;
    const void* attend = v.k.k[attend_role];
    const bool wide = m.bm_wide != 0, verify = m.bm_verify_mma != 0;
    const int smem_bytes = m.bm_smem;
    if (wide || verify) {
        const int chunk = (head_dim * 2) % 16 == 0 ? 16 : ((head_dim * 2) % 8 == 0 ? 8 : 4);
        TORCH_CHECK(reinterpret_cast<uintptr_t>(kv_cache.data_ptr()) % chunk == 0
                        && token_stride % chunk == 0 && page_stride % chunk == 0
                        && k_off % chunk == 0 && v_off % chunk == 0
                        && head_dim * 2 % chunk == 0,
                    "mma verify: bypass slab layout is not ", chunk, "-byte chunked");
    }
    if (smem_bytes > 48 * 1024 || wide || verify)
        set_attr(attend, cudaFuncAttributeMaxDynamicSharedMemorySize, smem_bytes);
    request_smem_residency(attend, smem_bytes, m.mtp_target_blocks);

    cudaStream_t stream = at::cuda::getCurrentCUDAStream().stream();
    const float* prescale = q_prescale_ptr(q_prescale_opt, head_dim, true);
    TqHostBypassTensors lt = {k_off, v_off, m.b_elem_bytes * head_dim, m.b_elem_bytes * head_dim, q_scale};

    const dim3 grid1(num_seqs * num_kv_heads * num_splits * m.mtp_row_groups);
    const dim3 block1(m.bdx, m.bm_block_y, 1);
    const float* alibi = m.alibi ? alibi_ptr(alibi_slopes_opt, num_qo_heads) : nullptr;
    const RelBiasArgs rb = m.relbias ? rel_bias_args(rel_bias_r_opt, rel_bias_p_opt, num_qo_heads, num_seqs * M) : RelBiasArgs{};
#define TQ_MTP_BYPASS_ARGS                                                                     \
    (const void*)q.data_ptr(), (const uint8_t*)kv_cache.data_ptr<uint8_t>(), lt,               \
        (const int32_t*)page_indices.data_ptr<int32_t>(),                                      \
        (const int32_t*)page_indptr.data_ptr<int32_t>(),                                       \
        (const int32_t*)last_page_len.data_ptr<int32_t>(), partial_o.data_ptr<float>(),        \
        partial_lse.data_ptr<float>(), token_stride, page_stride, num_kv_heads, head_dim,      \
        page_size, (int)q.stride(0), (int)q.stride(1), (int)q.stride(2), num_splits,           \
        (int)partial_o.stride(0), (int)partial_o.stride(1), (int)partial_o.stride(2),          \
        (int)partial_o.stride(3), (int)partial_lse.stride(0), (int)partial_lse.stride(1),      \
        (int)partial_lse.stride(2), (int)partial_lse.stride(3), sliding_window,                \
        (float*)nullptr, 0, 0, num_qo_heads, prescale
    if (m.alibi)
        launch(v, attend_role, grid1, block1, smem_bytes, stream, TQ_MTP_BYPASS_ARGS, alibi);
    else if (m.relbias)
        launch(v, attend_role, grid1, block1, smem_bytes, stream, TQ_MTP_BYPASS_ARGS, rb.r, rb.p, rb.e,
               rb.row);
    else
        launch(v, attend_role, grid1, block1, smem_bytes, stream, TQ_MTP_BYPASS_ARGS);
#undef TQ_MTP_BYPASS_ARGS

    const RotGateArgs rg = rot_gate_args(v, rot_opt, gate_opt, num_seqs * M, num_qo_heads, head_dim);
    const void* const gate_only = rg.gate_only ? rg.a.gate : nullptr;
    const int gate_stride = rg.gate_only ? rg.a.gate_stride : 0;
    float* lse_ptr = nullptr;
    int lse_stride_seq = 0, lse_stride_tok = 0;
    mtp_lse_out(lse_out_opt, num_seqs, M, num_qo_heads, &lse_ptr, &lse_stride_seq, &lse_stride_tok);
    mtp_reduce(v, partial_o, partial_lse, out, num_seqs, num_qo_heads, num_splits, sink, lse_ptr,
               lse_stride_seq, lse_stride_tok, stream, gate_only, gate_stride, reduce_nwarps);
    g_epilogue_fused = gate_only != nullptr;
    return out;
}

// ── the shared-latent decodes: MLA and latent MQA ───────────────────
// One latent per token serves every query head, so ``num_kv_heads`` counts
// query-head GROUPS (num_qo_heads = num_kv_heads * gqa). The attend kernel
// folds the softmax scale into Q, and the split reduce is the block kernel
// alone, chunked by reduce_nchunk, or the two-level reduce.

// Refuse, by size, a block whose dynamic SMEM the device cannot grant; the
// launch would otherwise fail as a bare cudaErrorInvalidValue.
// An unplanned launch's finish naming the rows (batch x head groups) its
// split sizing fills the GPU for; 0: the launch's own.
inline TqHostFinal fill_final(int rows)
{
    TqHostFinal f{};
    f.plan_rows = rows;
    return f;
}

// A kernel's static SMEM, read once per kernel. Kernels outlive the process's
// launches (their modules are never unloaded), so the address is a stable key.
inline int func_static_smem(const void* kernel)
{
    static std::mutex mu;
    static std::unordered_map<const void*, int> seen;
    std::lock_guard<std::mutex> lock(mu);
    auto it = seen.find(kernel);
    if (it != seen.end()) return it->second;
    cudaFuncAttributes fa{};
    int bytes = 0;
    if (cudaFuncGetAttributes(&fa, kernel) == cudaSuccess)
        bytes = (int)fa.sharedSizeBytes;
    else
        (void)cudaGetLastError();
    seen.emplace(kernel, bytes);
    return bytes;
}

inline void check_smem_fits(int smem_bytes)
{
    const int optin = device_smem_optin();
    TORCH_CHECK(optin <= 0 || smem_bytes <= optin, "decode block needs ", smem_bytes,
                " B of dynamic SMEM; the device grants ", optin, " B per block");
}

// The latent tensor-core body's dynamic SMEM (TqLatentMma::smem_bytes): the
// codec table, then the larger of the walk's buffers, whose slot ring rounds
// each raw slot out to 16 bytes on both sides, and the partial-O merge.
inline int latent_mma_smem(int codec, int fixed, int ring_rows, int merge, int64_t token_stride)
{
    const int pitch = (int)(16 * ((token_stride + 30) / 16));
    const int walk = fixed + ring_rows * pitch;
    return codec + (walk > merge ? walk : merge);
}

// The one-level block reduce over `num_splits` partials (o, lse).
inline void block_reduce(const Variant& v, const torch::Tensor& po, const torch::Tensor& pl,
                         void* out_ptr, int out_stride_n, int out_stride_h, int batch_size,
                         int num_qo_heads, int num_splits, Sink sink, float* lse_ptr,
                         int lse_stride_n, cudaStream_t stream, int role = kTqReduceSplitChunked)
{
    const TqDecodeMeta& m = v.m;
    constexpr int kRedWarps = 8;
    const int red_smem_bytes =
        (2 * kRedWarps + kRedWarps * 32 * (m.head_dim / 32 / m.reduce_nchunk)) * (int)sizeof(float);
    launch(v, reduce_role(v, role, lse_ptr), dim3(batch_size * num_qo_heads * m.reduce_nchunk),
           dim3(32, kRedWarps), red_smem_bytes, stream, (const float*)po.data_ptr<float>(),
           (const float*)pl.data_ptr<float>(), out_ptr, num_splits, num_qo_heads,
           (int)po.stride(0), (int)po.stride(1), (int)po.stride(2), (int)pl.stride(0),
           (int)pl.stride(1), (int)pl.stride(2), out_stride_n, out_stride_h, sink, lse_ptr,
           lse_stride_n, (float*)nullptr, (float*)nullptr, 0, 0, 0, 0, 0, 0, 0,
           (const void*)nullptr, (const void*)nullptr, 0, (int32_t*)nullptr);
}

// The single-token attend of a shared-latent build (role kTqAttendMla or
// kTqAttendLatentMqa, its loader tensors `lt`), then its reduce.
template <typename LoaderTensors>
inline torch::Tensor shared_latent_decode(
    const Variant& v, int role, const LoaderTensors& lt, const torch::Tensor& q,
    const torch::Tensor& kv_cache, const torch::Tensor& page_indices,
    const torch::Tensor& page_indptr, const torch::Tensor& last_page_len, int num_kv_heads,
    int page_size, int num_splits, c10::optional<torch::Tensor> out_opt, int sliding_window,
    const c10::optional<torch::Tensor>& lse_out_opt, Sink sink, int reduce_groups,
    int fill_rows = 0)
{
    const TqDecodeMeta& m = v.m;
    const int batch_size = q.size(0), num_qo_heads = q.size(1);
    const int head_dim = m.head_dim;
    const int64_t token_stride = kv_cache.stride(1);
    const int64_t page_stride = kv_cache.stride(0);

    auto out = out_opt.has_value()
        ? out_opt.value()
        : torch::empty({batch_size, num_qo_heads, head_dim},
                       torch::TensorOptions().dtype(torch::kBFloat16).device(q.device()));
    const bool wide = out.scalar_type() == torch::kFloat32;
    TORCH_CHECK(!wide || (role == kTqAttendMla && reduce_groups == 1),
                "FP32 rounded output requires one-level MLA decode");
    TORCH_CHECK(out.device() == q.device() && out.dim() == 3 &&
                out.size(0) == batch_size && out.size(1) == num_qo_heads &&
                out.size(2) == head_dim && out.stride(2) == 1 &&
                (wide || out.scalar_type() == torch::kBFloat16), "invalid shared-latent output");
    // Older device modules have only the BF16 writer. Preserve their public output contract.
    const bool native_wide = wide && v.k.k[kTqReduceMlaRoundedFloat] != nullptr;
    auto reduce_out = wide && !native_wide ? torch::empty_like(out, q.options()) : out;
    const auto f32 = torch::TensorOptions().dtype(torch::kFloat32).device(q.device());
    auto partial_o = torch::empty({batch_size, num_splits, num_qo_heads, head_dim}, f32);
    auto partial_lse = torch::empty({batch_size, num_splits, num_qo_heads, 2}, f32);

    const void* attend = v.k.k[role];
    const int smem_bytes = m.sl_mma ? latent_mma_smem(m.sl1_codec, m.sl1_fixed, m.sl1_ring_rows,
                                                      m.sl1_merge, token_stride)
                                    : m.sl_smem;
    check_smem_fits(smem_bytes);
    // A body with static SMEM (the wide body's exchange) can pass 48 KB with
    // less dynamic SMEM than that, so the opt-in follows their sum.
    const int static_bytes = func_static_smem(attend);
    if (static_bytes + smem_bytes > 48 * 1024)
        set_attr(attend, cudaFuncAttributeMaxDynamicSharedMemorySize, smem_bytes);
    if (m.sl_mma || static_bytes + smem_bytes > 48 * 1024)
        request_smem_residency(attend, smem_bytes, 64);

    cudaStream_t stream = at::cuda::getCurrentCUDAStream().stream();
    const TqHostFinal fin = fill_final(fill_rows);
    launch(v, role, dim3(batch_size * num_kv_heads * num_splits),
           dim3(m.bdx, m.sl_block / m.bdx, m.bdz), smem_bytes, stream, (const void*)q.data_ptr(),
           (const uint8_t*)kv_cache.data_ptr<uint8_t>(), lt,
           (const int32_t*)page_indices.data_ptr<int32_t>(),
           (const int32_t*)page_indptr.data_ptr<int32_t>(),
           (const int32_t*)last_page_len.data_ptr<int32_t>(), partial_o.data_ptr<float>(),
           partial_lse.data_ptr<float>(), token_stride, page_stride, num_kv_heads, head_dim,
           page_size, (int)q.stride(0), (int)q.stride(1), num_splits, (int)partial_o.stride(0),
           (int)partial_o.stride(1), (int)partial_o.stride(2), (int)partial_lse.stride(0),
           (int)partial_lse.stride(1), (int)partial_lse.stride(2), sliding_window,
           (float*)nullptr, 0, 0, num_qo_heads, (const float*)nullptr, fin);

    float* lse_ptr = nullptr;
    int lse_stride_n = 0;
    lse_out_ptr(lse_out_opt, batch_size, num_qo_heads, &lse_ptr, &lse_stride_n, false);

    const int groups = (reduce_groups < num_splits) ? reduce_groups : num_splits;
    if (groups <= 1) {
        block_reduce(v, partial_o, partial_lse, reduce_out.data_ptr(), (int)reduce_out.stride(0),
                     (int)reduce_out.stride(1), batch_size, num_qo_heads, num_splits, sink, lse_ptr,
                     lse_stride_n, stream, native_wide ? kTqReduceMlaRoundedFloat : kTqReduceSplitChunked);
    } else {
        group_reduce(v, partial_o, partial_lse, reduce_out.data_ptr(), (int)reduce_out.stride(0),
                     (int)reduce_out.stride(1), batch_size, num_qo_heads, num_splits, groups, sink,
                     lse_ptr, lse_stride_n, stream);
    }
    if (wide && !native_wide) out.copy_(reduce_out);
    return out;
}

// ── a verify step's window span (TQ_WINDOW_SPAN builds) ──────────────
// Whether the variant's MLA verify attend takes MlaSpanTensors. The kernel's
// own parameter says so, which no meta field could contradict.
inline bool mla_window_span_build(const Variant& v)
{
    int s = v.mla_span.load(std::memory_order_acquire);
    if (s < 0) {
        s = tkv_launch::param_size(v.k.k[kTqMtpAttendMla], v.stubs, 2) == sizeof(MlaSpanTensors);
        v.mla_span.store(s, std::memory_order_release);
    }
    return s != 0;
}

// The span's device pointer, or null for a build without one. A span and a
// build disagree, or a span meets a sliding window: refused, never ignored.
inline const int32_t* window_span_arg(const Variant& v, const c10::optional<torch::Tensor>& span,
                                      const torch::Tensor& q, int sliding_window)
{
    const bool built = mla_window_span_build(v);
    TORCH_CHECK(span.has_value() == built, "mla verify: ",
                built ? "the module is a TQ_WINDOW_SPAN build and no window_span was given"
                      : "window_span was given to a module built without TQ_WINDOW_SPAN");
    if (!built) return nullptr;
    TORCH_CHECK(sliding_window == 0,
                "mla verify: window_span does not compose with sliding_window > 0");
    const torch::Tensor& t = span.value();
    TORCH_CHECK(t.device() == q.device() && t.scalar_type() == torch::kInt32 && t.dim() == 2
                    && t.size(0) == q.size(0) && t.size(1) == 2 && t.is_contiguous(),
                "mla verify: window_span must be a contiguous int32 [num_seqs, 2] (offset, "
                "count) on q's device");
    return t.data_ptr<int32_t>();
}

// Launch `go` with the MLA loader tensors as the build takes them.
template <typename F>
inline void with_mla_tensors(const TqHostMlaTensors& lt, const int32_t* window_span, F&& go)
{
    if (window_span != nullptr) go(MlaSpanTensors{lt, window_span});
    else go(lt);
}

// ── the stream-K MLA decode (_turbo_attn_decode_streamk.cuh) ────────
// Q is (N, H, D + tail) for decode or (N, M, H, D + tail) for M verify rows
// (role kTqMtpAttendMla); out and lse follow Q's leading dims.
inline torch::Tensor decode_mla_streamk(
    const Variant& v, int role, const TqHostMlaTensors& lt, torch::Tensor q,
    torch::Tensor kv_cache, torch::Tensor page_indices, torch::Tensor page_indptr,
    torch::Tensor last_page_len, int num_kv_heads, int page_size, int ctas,
    c10::optional<torch::Tensor> out_opt, int sliding_window,
    const c10::optional<torch::Tensor>& lse_out_opt, Sink sink,
    const int32_t* window_span = nullptr)
{
    const TqDecodeMeta& m = v.m;
    const bool rows = q.dim() == 4;
    const int M = rows ? (int)q.size(1) : 1;
    TORCH_CHECK(M == m.block_m, "stream-K MLA: ", M, " rows, built for ", m.block_m);
    const int batch_size = q.size(0), num_qo_heads = q.size(rows ? 2 : 1);
    const int D = m.head_dim_v;
    const int code_bytes = D * m.k_bw / 8;
    const int slot = code_bytes + 2 + 2 * m.tail_dim;
    TORCH_CHECK(kv_cache.dim() == 3 && kv_cache.stride(2) == 1 && kv_cache.stride(1) == slot,
                "stream-K MLA decode: slots must be dense (token stride ", kv_cache.stride(1),
                " != slot ", slot, ")");
    TORCH_CHECK(lt.k_packed_off == 0 && lt.k_norm_off == code_bytes && lt.rope_off == code_bytes + 2,
                "stream-K MLA decode: the slot layout is codes, norm, tail");
    TORCH_CHECK(page_size % 16 == 0 && kv_cache.stride(0) % 16 == 0
                    && reinterpret_cast<uintptr_t>(kv_cache.data_ptr()) % 16 == 0,
                "stream-K MLA decode: pages must hold whole 16-byte-aligned 16-token sub-tiles");
    std::vector<int64_t> oshape = rows ? std::vector<int64_t>{batch_size, M, num_qo_heads, D}
                                       : std::vector<int64_t>{batch_size, num_qo_heads, D};
    auto out = out_opt.has_value()
        ? out_opt.value()
        : torch::empty(oshape, torch::TensorOptions().dtype(torch::kBFloat16).device(q.device()));
    const bool o_float = out.scalar_type() == torch::kFloat32;
    TORCH_CHECK(out.device() == q.device() && out.sizes().vec() == oshape
                    && out.stride(-1) == 1
                    && (o_float || out.scalar_type() == torch::kBFloat16),
                "invalid stream-K MLA output");

    const void* attend = v.k.k[role];
    const int smem = m.sl_smem;
    check_smem_fits(smem);
    if (func_static_smem(attend) + smem > 48 * 1024)
        set_attr(attend, cudaFuncAttributeMaxDynamicSharedMemorySize, smem);
    request_smem_residency(attend, smem, 4);
    const int P = streamk_grid(attend, m.sl_block, smem, ctas);
    const int hp = 8 * ((M * m.gqa + 7) / 8);
    const auto f32 = torch::TensorOptions().dtype(torch::kFloat32).device(q.device());
    auto partial_o = torch::empty({2 * P, hp, D}, f32);
    auto partial_lse = torch::empty({2 * P, hp, 2}, f32);
    int* counters = streamk_counters(2 * P * 8);

    float* lse_ptr = nullptr;
    int lse_stride_n = 0, lse_stride_r = 0;
    if (rows)
        mtp_lse_out(lse_out_opt, batch_size, M, num_qo_heads, &lse_ptr, &lse_stride_n,
                    &lse_stride_r);
    else
        lse_out_ptr(lse_out_opt, batch_size, num_qo_heads, &lse_ptr, &lse_stride_n, false);
    TqHostFinal fin = final_args(out.data_ptr(), (int)out.stride(0),
                                 (int)out.stride(rows ? 2 : 1), sink, lse_ptr, lse_stride_n,
                                 nullptr, 0, counters);
    fin.o_float = o_float ? 1 : 0;
    cudaStream_t stream = at::cuda::getCurrentCUDAStream().stream();
    with_mla_tensors(lt, window_span, [&](const auto& tensors) {
        launch(v, role, dim3(P), dim3(32, m.sl_block / 32), smem, stream,
               (const void*)q.data_ptr(), (const uint8_t*)kv_cache.data_ptr<uint8_t>(), tensors,
               (const int32_t*)page_indices.data_ptr<int32_t>(),
               (const int32_t*)page_indptr.data_ptr<int32_t>(),
               (const int32_t*)last_page_len.data_ptr<int32_t>(), partial_o.data_ptr<float>(),
               partial_lse.data_ptr<float>(), (int64_t)kv_cache.stride(0), batch_size,
               num_kv_heads, page_size, (int)q.stride(0), (int)q.stride(rows ? 2 : 1),
               sliding_window, fin, rows ? (int)q.stride(1) : 0, rows ? (int)out.stride(1) : 0,
               lse_stride_r);
    });
    return out;
}

// ── the MLA decode (tq_decode_unified_splitk_mla) ───────────────────
// Q is the packed row [head_dim_v | tail_dim] bf16, NoPE first, the NoPE
// half already Q-rotated. Out: (N, num_qo_heads, head_dim_v), rotated space.
inline torch::Tensor decode_mla(
    const Variant& v, torch::Tensor q, torch::Tensor kv_cache, torch::Tensor k_centroids,
    torch::Tensor page_indices, torch::Tensor page_indptr, torch::Tensor last_page_len,
    int num_kv_heads, int page_size, int k_packed_off, int k_norm_off, int rope_off,
    int k_packed_dim, double scale, int num_splits, c10::optional<torch::Tensor> out_opt,
    int sliding_window, c10::optional<torch::Tensor> lse_out_opt,
    c10::optional<torch::Tensor> attn_sink_opt, int reduce_groups, int fill_rows = 0)
{
    const TqDecodeMeta& m = v.m;
    const int num_qo_heads = q.size(1);
    TORCH_CHECK(q.dim() == 3, "mla unified-splitk expects q rank 3");
    TORCH_CHECK(fill_rows >= 0, "fill_rows must be >= 0 (got ", fill_rows, ")");
    TORCH_CHECK(q.size(2) == m.head_dim_v + m.tail_dim, "q head dim ", q.size(2),
                " != HEAD_DIM_V + TAIL_DIM ", m.head_dim_v + m.tail_dim);
    TORCH_CHECK(q.is_contiguous(), "mla unified-splitk expects a contiguous q");
    TORCH_CHECK(q.dtype() == torch::kBFloat16, "q must be bf16");
    TORCH_CHECK(num_qo_heads == num_kv_heads * m.gqa, "num_qo_heads ", num_qo_heads,
                " != num_kv_heads ", num_kv_heads, " * TQ_GQA_RATIO ", m.gqa);
    TORCH_CHECK(reduce_groups >= 1, "reduce_groups must be >= 1 (got ", reduce_groups, ")");
    const Sink sink = attn_sink_arg(attn_sink_opt, num_qo_heads, (int)q.size(0));
    const TqHostMlaTensors lt = {
        /* k_centroids = */ k_centroids.data_ptr<float>(),
        /* k_packed_off = */ k_packed_off,
        /* k_norm_off = */ k_norm_off,
        /* rope_off = */ rope_off,
        /* k_packed_dim = */ k_packed_dim,
        /* q_scale = */ (float)scale,
        /* cache_bytes = */ (int64_t)kv_cache.numel(),
    };
    if (m.sl_streamk)
        return decode_mla_streamk(v, kTqAttendMla, lt, q, kv_cache, page_indices, page_indptr, last_page_len,
                                  num_kv_heads, page_size, num_splits, out_opt, sliding_window,
                                  lse_out_opt, sink);
    return shared_latent_decode(v, kTqAttendMla, lt, q, kv_cache, page_indices, page_indptr,
                                last_page_len, num_kv_heads, page_size, num_splits, out_opt,
                                sliding_window, lse_out_opt, sink, reduce_groups, fill_rows);
}

// ── the latent-MQA decode (tq_decode_unified_splitk_latent_mqa) ─────
// Bypass over a shared latent the model itself quantized: Q is one raw bf16
// row of the full latent width, with no codec rotation either side.
inline torch::Tensor decode_latent_mqa(
    const Variant& v, torch::Tensor q, torch::Tensor kv_cache, torch::Tensor page_indices,
    torch::Tensor page_indptr, torch::Tensor last_page_len, int num_kv_heads, int page_size,
    int nope_off, int scale_off, int rope_off, int nope_dim, int group, double scale,
    int num_splits, c10::optional<torch::Tensor> out_opt, int sliding_window,
    c10::optional<torch::Tensor> lse_out_opt, c10::optional<torch::Tensor> attn_sink_opt,
    int reduce_groups)
{
    const TqDecodeMeta& m = v.m;
    const int num_qo_heads = q.size(1);
    TORCH_CHECK(q.dim() == 3, "latent-mqa unified-splitk expects q rank 3");
    TORCH_CHECK(q.size(2) == m.head_dim, "q head dim ", q.size(2), " != TQ_HEAD_DIM ",
                m.head_dim);
    TORCH_CHECK(q.is_contiguous(), "latent-mqa unified-splitk expects a contiguous q");
    TORCH_CHECK(q.dtype() == torch::kBFloat16, "q must be bf16");
    TORCH_CHECK(num_qo_heads == num_kv_heads * m.gqa, "num_qo_heads ", num_qo_heads,
                " != num_kv_heads ", num_kv_heads, " * TQ_GQA_RATIO ", m.gqa);
    TORCH_CHECK(reduce_groups >= 1, "reduce_groups must be >= 1 (got ", reduce_groups, ")");
    // A lane owns vec_size consecutive channels and reads ONE group exponent
    // for them, so a group that is not a whole number of lane slices would
    // scale part of a slice with its neighbour's exponent. nope_dim a whole
    // number of groups then puts the FP8/bf16 boundary on a lane edge too.
    TORCH_CHECK(group > 0 && (group & (group - 1)) == 0, "latent-mqa group ", group,
                " must be a power of two");
    TORCH_CHECK(group % m.vec_size == 0, "latent-mqa group ", group,
                " must be a multiple of vec_size ", m.vec_size);
    TORCH_CHECK(nope_dim % group == 0, "latent-mqa nope_dim ", nope_dim,
                " must be a whole number of groups of ", group);
    TORCH_CHECK(nope_dim >= 0 && nope_dim <= m.head_dim, "latent-mqa nope_dim ", nope_dim,
                " outside [0, ", m.head_dim, "]");
    const Sink sink = attn_sink_arg(attn_sink_opt, num_qo_heads, (int)q.size(0));
    int group_shift = 0;
    while ((1 << group_shift) < group) ++group_shift;
    const TqHostLatentMqaTensors lt = {
        /* nope_off = */ nope_off,
        /* scale_off = */ scale_off,
        /* rope_off = */ rope_off,
        /* nope_dim = */ nope_dim,
        /* group_shift = */ group_shift,
        /* q_scale = */ (float)scale,
        /* cache_bytes = */ (int64_t)kv_cache.numel(),
    };
    return shared_latent_decode(v, kTqAttendLatentMqa, lt, q, kv_cache, page_indices,
                                page_indptr, last_page_len, num_kv_heads, page_size, num_splits,
                                out_opt, sliding_window, lse_out_opt, sink, reduce_groups);
}

// ── the MLA MTP decode (tq_decode_splitk_mtp_mla) ───────────────────
// Q (num_seqs, block_m, num_qo_heads, head_dim_v + tail_dim); out
// (num_seqs, block_m, num_qo_heads, head_dim_v).
inline torch::Tensor decode_mtp_mla(
    const Variant& v, torch::Tensor q, torch::Tensor kv_cache, torch::Tensor k_centroids,
    torch::Tensor page_indices, torch::Tensor page_indptr, torch::Tensor last_page_len,
    int num_kv_heads, int page_size, int k_packed_off, int k_norm_off, int rope_off,
    int k_packed_dim, double scale, int num_splits, c10::optional<torch::Tensor> out_opt,
    int sliding_window, c10::optional<torch::Tensor> lse_out_opt,
    c10::optional<torch::Tensor> attn_sink_opt, c10::optional<torch::Tensor> window_span_opt)
{
    const TqDecodeMeta& m = v.m;
    const int M = m.block_m;
    TORCH_CHECK(q.dim() == 4, "mla mtp unified-splitk expects q rank 4");
    TORCH_CHECK(q.size(1) == M, "Q dim 1 must equal compile-time BLOCK_M=", M, " (got ",
                q.size(1), ")");
    TORCH_CHECK(q.size(3) == m.head_dim_v + m.tail_dim, "q head dim ", q.size(3),
                " != HEAD_DIM_V + TAIL_DIM ", m.head_dim_v + m.tail_dim);
    TORCH_CHECK(q.is_contiguous(), "mla mtp unified-splitk expects a contiguous q");
    TORCH_CHECK(q.dtype() == torch::kBFloat16, "q must be bf16");
    const int num_seqs = q.size(0);
    const int num_qo_heads = q.size(2);
    const int head_dim = m.head_dim;
    TORCH_CHECK(num_qo_heads == num_kv_heads * m.gqa, "num_qo_heads ", num_qo_heads,
                " != num_kv_heads ", num_kv_heads, " * TQ_GQA_RATIO ", m.gqa);
    const Sink sink = attn_sink_arg(attn_sink_opt, num_qo_heads, num_seqs * M);
    const int32_t* window_span = window_span_arg(v, window_span_opt, q, sliding_window);
    if (m.sl_streamk) {
        const TqHostMlaTensors lt = {
            /* k_centroids = */ k_centroids.data_ptr<float>(),
            /* k_packed_off = */ k_packed_off,
            /* k_norm_off = */ k_norm_off,
            /* rope_off = */ rope_off,
            /* k_packed_dim = */ k_packed_dim,
            /* q_scale = */ (float)scale,
            /* cache_bytes = */ (int64_t)kv_cache.numel(),
        };
        const TqDecodeRole mla_role =
            (sliding_window > 0 && m.abi >= 10) ? kTqMtpAttendMlaSwa : kTqMtpAttendMla;
        return decode_mla_streamk(v, mla_role, lt, q, kv_cache, page_indices, page_indptr,
                                  last_page_len, num_kv_heads, page_size, num_splits, out_opt,
                                  sliding_window, lse_out_opt, sink, window_span);
    }
    const int64_t token_stride = kv_cache.stride(1);
    const int64_t page_stride = kv_cache.stride(0);

    auto out = out_opt.has_value()
        ? out_opt.value()
        : torch::empty({num_seqs, M, num_qo_heads, head_dim},
                       torch::TensorOptions().dtype(torch::kBFloat16).device(q.device()));
    const bool wide = out.scalar_type() == torch::kFloat32;
    TORCH_CHECK(out.device() == q.device() && out.dim() == 4 &&
                out.size(0) == num_seqs && out.size(1) == M && out.size(2) == num_qo_heads &&
                out.size(3) == head_dim && out.stride(3) == 1 &&
                (wide || out.scalar_type() == torch::kBFloat16), "invalid MLA MTP output");
    // The MTP reducer writes BF16. Widen its rounded values for FP32 callers.
    auto reduce_out = wide ? torch::empty_like(out, q.options()) : out;
    const auto f32 = torch::TensorOptions().dtype(torch::kFloat32).device(q.device());
    auto partial_o = torch::empty({num_seqs, num_splits, M, num_qo_heads, head_dim}, f32);
    auto partial_lse = torch::empty({num_seqs, num_splits, M, num_qo_heads, 2}, f32);

    const TqDecodeRole attend_role =
        (sliding_window > 0 && m.abi >= 10) ? kTqMtpAttendMlaSwa : kTqMtpAttendMla;
    const void* attend = v.k.k[attend_role];
    const int smem_bytes = m.sl_mma ? latent_mma_smem(m.slm_codec, m.slm_fixed, m.slm_ring_rows,
                                                      m.slm_merge, token_stride)
                                    : m.slm_smem;
    check_smem_fits(smem_bytes);
    if (smem_bytes > 48 * 1024)
        set_attr(attend, cudaFuncAttributeMaxDynamicSharedMemorySize, smem_bytes);
    request_smem_residency(attend, smem_bytes, m.sl_mma ? 64 : m.mtp_target_blocks);

    cudaStream_t stream = at::cuda::getCurrentCUDAStream().stream();
    const TqHostMlaTensors lt = {
        /* k_centroids = */ k_centroids.data_ptr<float>(),
        /* k_packed_off = */ k_packed_off,
        /* k_norm_off = */ k_norm_off,
        /* rope_off = */ rope_off,
        /* k_packed_dim = */ k_packed_dim,
        /* q_scale = */ (float)scale,
        /* cache_bytes = */ (int64_t)kv_cache.numel(),
    };
    with_mla_tensors(lt, window_span, [&](const auto& tensors) {
        launch(v, attend_role,
               dim3(num_seqs * num_kv_heads * num_splits * m.mtp_row_groups),
               dim3(m.bdx, m.slm_block / m.bdx, m.bdz), smem_bytes, stream,
               (const void*)q.data_ptr(), (const uint8_t*)kv_cache.data_ptr<uint8_t>(), tensors,
               (const int32_t*)page_indices.data_ptr<int32_t>(),
               (const int32_t*)page_indptr.data_ptr<int32_t>(),
               (const int32_t*)last_page_len.data_ptr<int32_t>(), partial_o.data_ptr<float>(),
               partial_lse.data_ptr<float>(), token_stride, page_stride, num_kv_heads, head_dim,
               page_size, (int)q.stride(0), (int)q.stride(1), (int)q.stride(2), num_splits,
               (int)partial_o.stride(0), (int)partial_o.stride(1), (int)partial_o.stride(2),
               (int)partial_o.stride(3), (int)partial_lse.stride(0), (int)partial_lse.stride(1),
               (int)partial_lse.stride(2), (int)partial_lse.stride(3), sliding_window,
               (float*)nullptr, 0, 0, num_qo_heads, (const float*)nullptr);
    });

    float* lse_ptr = nullptr;
    int lse_stride_seq = 0, lse_stride_tok = 0;
    mtp_lse_out(lse_out_opt, num_seqs, M, num_qo_heads, &lse_ptr, &lse_stride_seq,
                &lse_stride_tok);
    mtp_reduce(v, partial_o, partial_lse, reduce_out, num_seqs, num_qo_heads, num_splits, sink, lse_ptr,
               lse_stride_seq, lse_stride_tok, stream);
    if (wide) out.copy_(reduce_out);
    return out;
}

}  // namespace tq_host
