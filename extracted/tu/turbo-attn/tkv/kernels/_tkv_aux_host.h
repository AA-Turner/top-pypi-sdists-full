// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// The launch pipelines of the auxiliary kernels: page-metadata (the paged-KV
// CSR and the decode work list, _cuda_page_metadata.cu), the prefill split-KV
// combine (_cuda_prefill_split_combine.cu), the sparse indexer's top-k
// (_cuda_sparse_topk.cu), the MLA gather-dequant (_cuda_mla_dequant_gather.cu),
// and the trained-quant fused kernels (_cuda_pooled_compress_store.cu,
// _cuda_rope_hadamard_fp4.cu). Checks, allocation and launches, for any module
// of each.
//
// As for decode (_turbo_attn_decode_host.h): the kernels build in a torch-free
// unit (tkv/kernels/_devmod.py), and this host code launches them by role
// through cudaLaunchKernel (_tkv_launch.h) on torch's current stream. It
// compiles once per torch build (_tkv_aux_adapter.cpp), and each in-process
// extension runs the same code over its own host stubs: one pipeline, two
// ways to obtain the kernels.
//
// Include after <torch/extension.h>.
#pragma once

#include <c10/cuda/CUDAException.h>
#include <c10/cuda/CUDAStream.h>
#include <cuda_runtime_api.h>

#include <algorithm>
#include <atomic>
#include <cstdint>
#include <string>
#include <vector>

#include "_tkv_aux_meta.h"
#include "_tkv_combine_emit.h"
#include "_tkv_pdl_launch.h"
#include "_tkv_sparse_index_args.h"

namespace tkv_aux {

// A module as a pipeline sees it: its kernels by role, its constants.
template <int Roles>
struct Kernels {
    const void* k[Roles] = {};
    // Kernels are host stubs (an in-process extension), not cudaKernel_t.
    bool stubs = false;
    mutable std::atomic<bool> checked[Roles] = {};
    std::string file;

    template <typename... A>
    void launch(int role, dim3 grid, dim3 block, size_t smem, cudaStream_t stream, A... args) const
    {
        tkv_pdl::launch(k[role], stubs, checked[role], file.c_str(), role, grid, block, smem,
                        stream, args...);
    }

    template <typename... A>
    void launch_cooperative(int role, dim3 grid, dim3 block, size_t smem, cudaStream_t stream,
                            A... args) const
    {
        tkv_launch::launch_as(true, k[role], stubs, checked[role], file.c_str(), role, grid,
                              block, smem, stream, args...);
    }
};

using PageMetaKernels = Kernels<kPmRoleCount>;

// A one-kernel module and its constants.
template <typename Meta>
struct Single : Kernels<1> {
    Meta m{};
};

using CombineVariant = Single<TkvCombineMeta>;
// The sparse selection family: the generic top-k, the step plan and the
// fused indexer score-select (TkvTopkRole).
struct TopkVariant : Kernels<kTopkRoleCount> {
    TkvTopkMeta m{};
    // The ring and verify kernels' carveout is set to max shared once, on first use.
    mutable std::atomic<bool> ring_carved{false};
    mutable std::atomic<bool> verify_carved{false};
};
struct RowsMmVariant : Kernels<kRowsMmRoleCount> {
    TkvRowsMmMeta m{};
};
using MlaGatherVariant = Single<TkvMlaGatherMeta>;
using PooledVariant = Single<TkvPooledMeta>;
using Rhfp4Variant = Single<TkvRhfp4Meta>;

// ── page-metadata ───────────────────────────────────────────────────

inline void compute_decode_plan(const PageMetaKernels& v, const torch::Tensor& indptr,
                                const torch::Tensor& lpl, const torch::Tensor& plan,
                                int batch_size, int page_size, int num_splits)
{
    TORCH_CHECK(indptr.is_contiguous() && lpl.is_contiguous() && plan.is_contiguous()
                    && plan.scalar_type() == torch::kInt32 && plan.dim() == 2 && plan.size(1) == 4,
                "compute_decode_plan: contiguous int32 indptr/lpl and a (G, 4) int32 plan");
    const int W = batch_size * num_splits;
    const int G = W + batch_size;
    TORCH_CHECK(batch_size >= 1 && batch_size <= 4096 && num_splits >= 1 && W < 32768
                    && plan.size(0) == G + 17 * batch_size,
                "compute_decode_plan: batch ", batch_size, " x splits ", num_splits,
                " into ", G, " items");
    const int smem = (2 * batch_size + 1) * (int)sizeof(int);
    const int threads = std::min(1024, (batch_size + 31) / 32 * 32);
    cudaStream_t stream = c10::cuda::getCurrentCUDAStream();
    v.launch(kPmPlan, dim3(1), dim3(threads), smem, stream,
             (const int*)indptr.data_ptr<int>(), (const int*)lpl.data_ptr<int>(),
             reinterpret_cast<int4*>(plan.data_ptr<int>()), batch_size, page_size, W, G);
}

inline void compute_page_metadata(const PageMetaKernels& v, const torch::Tensor& seq_lens,
                                  const torch::Tensor& block_table, const torch::Tensor& indptr,
                                  const torch::Tensor& indices, const torch::Tensor& lpl,
                                  int batch_size, int page_size,
                                  const c10::optional<torch::Tensor>& plan_opt, int num_splits)
{
    int max_blk = block_table.size(1);
    // Layout contract, fail-loud (host-side, ~ns): the kernels index by
    // raw data_ptr. block_table may be a non-contiguous ROW-strided view
    // (handled via bt_row_stride below) but its columns must be dense;
    // the 1-D outputs and seq_lens must be dense.
    TORCH_CHECK(block_table.dim() == 2 && block_table.stride(1) == 1,
        "compute_page_metadata: block_table must be 2-D with dense columns; got dim=",
        block_table.dim(), " stride(1)=", block_table.dim() == 2 ? block_table.stride(1) : -1);
    TORCH_CHECK(seq_lens.is_contiguous(), "compute_page_metadata: seq_lens must be contiguous");
    TORCH_CHECK(indptr.is_contiguous() && indices.is_contiguous() && lpl.is_contiguous(),
        "compute_page_metadata: indptr/indices/lpl must be contiguous");
    TORCH_CHECK(batch_size >= 0, "compute_page_metadata: batch ", batch_size);
    long bt_row_stride = block_table.stride(0);
    // One block of whole warps (its scan takes them); past 1024 sequences
    // each thread walks a run of them.
    const int threads = std::max(32, std::min(1024, (batch_size + 31) / 32 * 32));
    int smem = 0;
    int4* plan_ptr = nullptr;
    if (plan_opt.has_value()) {
        const auto& plan = plan_opt.value();
        TORCH_CHECK(plan.is_contiguous() && plan.scalar_type() == torch::kInt32 && plan.dim() == 2
                        && plan.size(1) == 4 && num_splits >= 1
                        && plan.size(0) == batch_size * (num_splits + 1) + 17 * batch_size,
                    "compute_page_metadata: plan must be (batch x (num_splits + 17) + batch, 4) int32");
        // The plan is decode_plan_block's, so it takes compute_decode_plan's
        // bounds; its scratch is 2 x batch + 1 ints of shared memory.
        TORCH_CHECK(batch_size >= 1 && batch_size <= 4096 && batch_size * num_splits < 32768,
                    "compute_page_metadata: a fused decode plan takes batch <= 4096 and batch x "
                    "splits < 32768 (compute_decode_plan's bounds); got batch ", batch_size,
                    " x splits ", num_splits);
        plan_ptr = reinterpret_cast<int4*>(plan.data_ptr<int>());
        smem = (2 * batch_size + 1) * sizeof(int);
    }
    cudaStream_t stream = c10::cuda::getCurrentCUDAStream();
    v.launch(kPmHeader, dim3(1), dim3(threads), smem, stream,
             (const int*)seq_lens.data_ptr<int>(), indptr.data_ptr<int>(), lpl.data_ptr<int>(),
             batch_size, page_size, plan_ptr, num_splits);
    // Worst-case total pages = batch * max_blk; the copy kernel
    // early-outs past the real total (read from indptr on device), so
    // sizing the grid from the host-known bound keeps this
    // CUDAGraph-safe (no device->host sync). Cap blocks; grid-stride
    // covers any residue.
    long worst = (long)batch_size * (long)max_blk;
    int cthreads = 256;
    long blocks = (worst + cthreads - 1) / cthreads;
    if (blocks > 4096) blocks = 4096;
    if (blocks < 1) blocks = 1;
    v.launch(kPmCopy, dim3((int)blocks), dim3(cthreads), 0, stream,
             (const int32_t*)block_table.data_ptr<int32_t>(), (const int*)indptr.data_ptr<int>(),
             indices.data_ptr<int>(), batch_size, bt_row_stride);
}

// ── the prefill split-KV combine ────────────────────────────────────

inline void prefill_split_combine(const CombineVariant& v, const torch::Tensor& o_accum,
                                  const torch::Tensor& lse_accum, const torch::Tensor& out,
                                  const c10::optional<torch::Tensor>& lse_out, bool consume,
                                  const c10::optional<torch::Tensor>& sink)
{
    TORCH_CHECK(o_accum.dim() == 4, "o_accum must be (S, T, H, D)");
    TORCH_CHECK(lse_accum.dim() == 3, "lse_accum must be (S, T, H)");
    TORCH_CHECK(out.dim() == 3, "out must be (T, H, D)");
    TORCH_CHECK(o_accum.scalar_type() == torch::kFloat32, "o_accum must be fp32");
    TORCH_CHECK(lse_accum.scalar_type() == torch::kFloat32, "lse_accum must be fp32");
    // Into fp32 the merge is a partial again, and may take the place of split 0.
    const bool fold = out.scalar_type() == torch::kFloat32;
    TORCH_CHECK(fold || out.scalar_type() == torch::kBFloat16, "out must be bf16, or fp32 for a partial");
    TORCH_CHECK(!(fold && consume), "a partial may lie where split 0 did, whose lines are then not dropped");

    tkv_combine::Call c{};
    c.o_accum = o_accum.data_ptr<float>();
    c.lse_accum = lse_accum.data_ptr<float>();
    c.out = out.data_ptr();
    c.splits = (int)o_accum.size(0);
    c.tokens = (int)out.size(0);
    c.heads = (int)out.size(1);
    c.head_dim = (int)out.size(2);
    TORCH_CHECK(lse_accum.size(0) == c.splits, "lse_accum split mismatch");
    TORCH_CHECK(o_accum.size(2) == c.heads && o_accum.size(3) == c.head_dim,
                "o_accum head geometry mismatch");
    TORCH_CHECK(o_accum.size(1) >= c.tokens && lse_accum.size(1) >= c.tokens,
                "partial buffers shorter than out");
    c.o_split = o_accum.stride(0), c.o_tok = o_accum.stride(1), c.o_head = o_accum.stride(2);
    c.lse_split = lse_accum.stride(0), c.lse_tok = lse_accum.stride(1);
    c.lse_head = lse_accum.stride(2);
    c.out_tok = out.stride(0), c.out_head = out.stride(1);
    if (lse_out.has_value()) {
        TORCH_CHECK(lse_out->scalar_type() == torch::kFloat32, "lse_out must be fp32");
        TORCH_CHECK(lse_out->dim() == 2, "lse_out must be (T, H)");
        c.lse_out = lse_out->data_ptr<float>();
        c.lse_out_tok = lse_out->stride(0), c.lse_out_head = lse_out->stride(1);
    }
    if (sink.has_value()) {
        const bool per_token = sink->dim() == 2;
        TORCH_CHECK(sink->is_cuda() && sink->scalar_type() == torch::kFloat32
                        && sink->size(-1) == c.heads && (!per_token || sink->size(0) == c.tokens),
                    "sink must be (H,) or (T, H) fp32 on the card");
        c.sink = sink->data_ptr<float>();
        c.sink_tok = per_token ? sink->stride(0) : 0;
        c.sink_head = sink->stride(-1);
    }
    TORCH_CHECK(!consume || o_accum.is_contiguous(),
                "prefill_split_combine(consume=True) needs contiguous o_accum partials");
    c.consume = consume, c.fold = fold;

    cudaStream_t stream = c10::cuda::getCurrentCUDAStream();
    tkv_combine::emit(c, v.m.threads, [&](unsigned grid, unsigned block, size_t smem, auto... args) {
        v.launch(0, dim3(grid), dim3(block), smem, stream, args...);
    });
}

// ── the row matmul ──────────────────────────────────────────────────

// Which form of _cuda_rows_matmul.cu multiplies so many rows, as its bf16 role. The short forms spread a step over the
// card while their CTAs run at once, about three of 16 rows an SM or five of 32. A longer step, or one whose long CTAs
// already fill the card, waits for the matrix, and the long form reads it least. That form sums the keys in other spans
// than the rest: with `one_order` it is left out, and a row has the same bits beside any others.
inline int rows_matmul_form(int64_t tokens, int64_t heads, int64_t n, bool per_head, bool apart,
                            bool one_order)
{
    static const int64_t sms = [] {
        int v = 0;
        TORCH_CHECK(cudaDeviceGetAttribute(&v, cudaDevAttrMultiProcessorCount, 0) == cudaSuccess,
                    "rows_matmul: the card's SM count");
        return (int64_t)v;
    }();
    const int64_t outputs = tokens * heads * n;
    if (!apart) {
        if (one_order) return kRowsMmBf16;
        // Four spans pay for a matrix a head once it is wider than two warps' columns.
        if (tokens <= 16) return per_head && n > 128 ? kRowsMmBf16 : kRowsMmBf16Still;
        return tokens <= 48 ? kRowsMmBf16 : kRowsMmBf16Many;
    }
    if (tokens <= 16 || outputs <= sms * 3 * 16 * 32) return kRowsMmBf16Few;
    if (one_order) return kRowsMmBf16Some;
    const bool fills = (tokens + 31) / 32 * heads >= sms;  // one CTA of the long form an SM
    return fills || outputs > sms * 5 * 32 * 32 ? kRowsMmBf16Many : kRowsMmBf16Some;
}

// out[t, h, :] = x[t, h, :] @ w, w (K, N) or (H, K, N); out may be x itself.
inline void rows_matmul(const RowsMmVariant& v, const torch::Tensor& x, const torch::Tensor& w,
                        const torch::Tensor& out, const c10::optional<torch::Tensor>& gate,
                        bool one_order)
{
    TORCH_CHECK(x.dim() == 3 && out.dim() == 3 && x.stride(2) == 1 && out.stride(2) == 1,
                "rows_matmul: x and out are (tokens, heads, width) with dense widths");
    TORCH_CHECK((w.dim() == 2 || (w.dim() == 3 && w.size(0) == x.size(1))) && w.is_contiguous(),
                "rows_matmul: w is a contiguous (K, N), or (heads, K, N)");
    const int64_t k = w.size(-2), n = w.size(-1);
    TORCH_CHECK(x.size(2) == k && out.size(2) == n && out.size(0) == x.size(0)
                    && out.size(1) == x.size(1),
                "rows_matmul: ", x.sizes(), " @ ", w.sizes(), " into ", out.sizes());
    const auto dtype = x.scalar_type();
    TORCH_CHECK((dtype == torch::kBFloat16 || dtype == torch::kHalf) && w.scalar_type() == dtype
                    && out.scalar_type() == dtype,
                "rows_matmul: x, w and out share bf16 or fp16");
    if (x.data_ptr() == out.data_ptr())
        TORCH_CHECK(k == n && x.strides() == out.strides(),
                    "rows_matmul: in place needs a square w and one layout");
    const int64_t tokens = x.size(0), heads = x.size(1);
    if (tokens == 0 || heads == 0) return;
    // The kernel moves rows and the matrix in 16-byte words.
    const auto aligned = [](const torch::Tensor& t) {
        return reinterpret_cast<uintptr_t>(t.data_ptr()) % 16 == 0;
    };
    const auto words = [&](const torch::Tensor& t) {
        return aligned(t) && t.stride(0) % 8 == 0 && t.stride(1) % 8 == 0;
    };
    if (gate)
        TORCH_CHECK(gate->sizes() == out.sizes() && gate->scalar_type() == dtype
                        && gate->stride(2) == 1 && words(*gate),
                    "rows_matmul: a gate has the output's shape and dtype");
    TORCH_CHECK(k % 16 == 0 && n % 8 == 0 && words(x) && aligned(w) && words(out),
                "rows_matmul: K = ", k, " (a multiple of 16), N = ", n,
                " (a multiple of 8), on 16-byte rows");
    const bool apart = x.data_ptr() != out.data_ptr();
    const int form = rows_matmul_form(tokens, heads, n, w.dim() == 3, apart, one_order);
    const bool many = form == kRowsMmBf16Many, still = form == kRowsMmBf16Still;
    const int64_t parts = tkv_rows_mm_parts((int)k, (int)n, many || still);
    const int64_t rows = many || form == kRowsMmBf16Some ? 32 : 16;
    int64_t cols = many || still || form == kRowsMmBf16 ? v.m.cols : 32;
    // In place a CTA holds every column.
    const int64_t across = apart && !many ? 1 : (n + cols - 1) / cols;
    // The staged rows, whose place the later spans' fp32 sums take.
    const size_t smem = (size_t)std::max(rows * k * 2, (parts - 1) * across * cols * rows * 4);
    const int64_t warps = across * parts;
    cols *= across;
    TORCH_CHECK(apart || cols >= n, "rows_matmul: in place, a CTA holds all ", n, " columns");
    TORCH_CHECK(warps * 32 <= v.m.threads && smem <= 48u * 1024u, "rows_matmul: K = ", k, ", N = ", n,
                " does not fit in a CTA");
    cudaStream_t stream = c10::cuda::getCurrentCUDAStream();
    v.launch(form + (dtype == torch::kHalf ? 1 : 0),
             dim3((int)((tokens + rows - 1) / rows), (int)heads, (int)((n + cols - 1) / cols)),
             dim3((int)(warps * 32)), smem, stream, x.data_ptr(), w.data_ptr(), out.data_ptr(),
             (int)tokens, (int)k, (int)n, x.stride(0), x.stride(1),
             w.dim() == 3 ? k * n : (int64_t)0, out.stride(0), out.stride(1),
             gate ? gate->data_ptr() : nullptr, gate ? gate->stride(0) : (int64_t)0,
             gate ? gate->stride(1) : (int64_t)0);
}

// A relative bias per distance: (tokens, heads, rank) x (rank, extent) fp32.
inline void rel_logits(const RowsMmVariant& v, const torch::Tensor& factors,
                       const torch::Tensor& table, const torch::Tensor& out)
{
    TORCH_CHECK(factors.dim() == 3 && table.dim() == 2 && out.dim() == 3
                    && factors.size(2) == table.size(0) && out.size(0) == factors.size(0)
                    && out.size(1) == factors.size(1) && out.size(2) == table.size(1),
                "rel_logits: ", factors.sizes(), " x ", table.sizes(), " into ", out.sizes());
    for (const auto& t : {factors, table, out})
        TORCH_CHECK(t.scalar_type() == torch::kFloat32 && t.is_contiguous() && t.is_cuda(),
                    "rel_logits: contiguous fp32 tensors on the card");
    const int64_t rows = factors.size(0) * factors.size(1), extent = table.size(1);
    if (rows == 0 || extent == 0) return;
    v.launch(kRelLogits, dim3((int)rows, (int)((extent + v.m.threads - 1) / v.m.threads)),
             dim3(v.m.threads), 0, c10::cuda::getCurrentCUDAStream().stream(),
             factors.data_ptr<float>(), table.data_ptr<float>(), out.data_ptr<float>(),
             (int)factors.size(2), extent);
}

// ── the sparse selection family ────────────────────────────────────

inline torch::Tensor sparse_topk_ids(const TopkVariant& v, const torch::Tensor& scores,
                                     const c10::optional<torch::Tensor>& valid, int64_t k,
                                     int64_t base, const c10::optional<torch::Tensor>& live,
                                     bool index_order, const c10::optional<torch::Tensor>& out)
{
  TORCH_CHECK(scores.dim() == 2, "scores must be 2D (N, S)");
  TORCH_CHECK(scores.scalar_type() == at::kFloat, "scores must be float32");
  TORCH_CHECK(scores.is_cuda(), "scores must be a CUDA tensor");
  TORCH_CHECK(k > 0, "k must be positive");
  const int64_t rows = scores.size(0);
  const int64_t entries = scores.size(1);
  TORCH_CHECK(entries <= (int64_t)0x7FFFFFFF, "entry count exceeds the 32-bit index space");
  TORCH_CHECK(scores.stride(1) == 1 || entries <= 1, "scores must be contiguous along the entries");
  torch::Tensor vv;
  if (valid.has_value()) {
    vv = *valid;
    TORCH_CHECK(vv.sizes() == scores.sizes(), "valid must have the same shape as scores");
    TORCH_CHECK(vv.scalar_type() == at::kBool && vv.is_cuda(), "valid must be a CUDA bool tensor");
    if (vv.stride(1) != 1 && entries > 1) vv = vv.contiguous();
  }
  torch::Tensor lv;
  if (live.has_value()) {
    lv = *live;
    TORCH_CHECK(lv.dim() == 1 && lv.size(0) == rows && lv.is_cuda(),
                "live must be a CUDA vector with one width per row");
    TORCH_CHECK(lv.scalar_type() == at::kInt || lv.scalar_type() == at::kLong,
                "live must be int32 or int64");
    lv = lv.contiguous();
  }
  torch::Tensor o;
  if (out.has_value()) {
    o = *out;
    TORCH_CHECK(o.dim() == 2 && o.size(0) == rows && o.size(1) == k && o.scalar_type() == at::kLong
                    && o.is_cuda() && (o.stride(1) == 1 || k == 1),
                "out must be a CUDA int64 (rows, k) tensor, contiguous along k");
  } else {
    o = torch::empty({rows, k}, scores.options().dtype(at::kLong));
  }
  if (rows == 0) {
    return o;
  }
  int64_t k_pow2 = 1;
  while (k_pow2 < k) {
    k_pow2 <<= 1;
  }
  // Index order needs no ordered selection buffer: only the histogram.
  const size_t smem = (size_t)v.m.max_bins * sizeof(unsigned int)
                      + (index_order ? 0 : (size_t)k_pow2 * sizeof(unsigned long long));
  TORCH_CHECK(
      smem <= 48u * 1024u,
      "k=", k, " needs ", smem, " bytes of shared memory, over the 48 KiB a block "
      "gets without an opt-in");

  TqTopkArgs a{};
  a.scores = scores.data_ptr<float>();
  a.valid = vv.defined() ? (const bool*)vv.data_ptr<bool>() : nullptr;
  a.live = lv.defined() ? lv.data_ptr() : nullptr;
  a.out = o.data_ptr<int64_t>();
  a.score_stride = scores.stride(0);
  a.valid_stride = vv.defined() ? vv.stride(0) : 0;
  a.out_stride = o.stride(0);
  a.base = base;
  a.num_entries = (int)entries;
  a.k = (int)k;
  a.k_pow2 = (int)k_pow2;
  a.index_order = index_order ? 1 : 0;
  a.live_is_i64 = (lv.defined() && lv.scalar_type() == at::kLong) ? 1 : 0;
  cudaStream_t stream = c10::cuda::getCurrentCUDAStream();
  v.launch(kTopkSelect, dim3((int)rows), dim3(v.m.threads), smem, stream, a);
  C10_CUDA_KERNEL_LAUNCH_CHECK();
  return o;
}

inline void check_i32_vec(const torch::Tensor& t, int64_t n, const char* what)
{
  TORCH_CHECK(t.is_cuda() && t.scalar_type() == at::kInt && t.dim() == 1 && t.size(0) >= n
                  && t.is_contiguous(),
              what, " must be a contiguous CUDA int32 vector of at least ", n, " entries");
}

// outs: row_of, live, tail, indptr, seq_lens, cu_seqlens_k, last_page_len, group_start.
inline void sparse_index_plan(const TopkVariant& v, const torch::Tensor& cu_seqlens_q,
                              const torch::Tensor& seq_lens,
                              const c10::optional<torch::Tensor>& held,
                              const std::vector<torch::Tensor>& outs, int64_t num_tokens,
                              int64_t page_size, int64_t k, int64_t group)
{
  TORCH_CHECK(outs.size() == 8, "sparse_index_plan takes 8 output buffers, got ", outs.size());
  const int64_t rows = seq_lens.size(0);
  TORCH_CHECK(rows >= 1, "the plan needs at least one batch row");
  check_i32_vec(cu_seqlens_q, rows + 1, "cu_seqlens_q");
  check_i32_vec(seq_lens, rows, "seq_lens");
  TORCH_CHECK(page_size > 0 && k > 0 && group > 0, "page_size, k and group must be positive");
  const char* names[8] = {"row_of", "live", "tail", "indptr", "seq_lens_out", "cu_seqlens_k",
                          "last_page_len", "group_start"};
  for (int i = 0; i < 8; ++i) {
    const int64_t n = (i == 3 || i == 5) ? num_tokens + 1 : (i == 7 ? 1 : num_tokens);
    check_i32_vec(outs[i], n, names[i]);
  }
  TqIndexPlanArgs a{};
  a.cu_seqlens_q = cu_seqlens_q.data_ptr<int>();
  a.seq_lens = seq_lens.data_ptr<int>();
  if (held.has_value()) {
    const auto& h = *held;
    TORCH_CHECK(h.is_cuda() && h.scalar_type() == at::kLong && h.dim() == 2
                    && h.size(0) >= num_tokens && h.size(1) == k && h.stride(1) == 1,
                "held must be a CUDA int64 (tokens, k) selection, contiguous along k");
    a.held = h.data_ptr<int64_t>();
    a.held_stride = h.stride(0);
  }
  a.row_of = outs[0].data_ptr<int>();
  a.live = outs[1].data_ptr<int>();
  a.tail = outs[2].data_ptr<int>();
  a.indptr = outs[3].data_ptr<int>();
  a.seq_lens_out = outs[4].data_ptr<int>();
  a.cu_seqlens_k = outs[5].data_ptr<int>();
  a.last_page_len = outs[6].data_ptr<int>();
  a.group_start = outs[7].data_ptr<int>();
  a.num_rows = (int)rows;
  a.num_tokens = (int)num_tokens;
  a.page_size = (int)page_size;
  a.k = (int)k;
  a.group = (int)group;
  a.max_groups = (int)outs[7].size(0);
  if (num_tokens == 0) {
    return;
  }
  cudaStream_t stream = c10::cuda::getCurrentCUDAStream();
  v.launch(kTopkIndexPlan, dim3(1), dim3(v.m.threads), 0, stream, a);
  C10_CUDA_KERNEL_LAUNCH_CHECK();
}

// tensors (each may be None where noted):
//   0 q (T,H,D)  1 keys (P,D) bf16 or (P,bytes) uint8 FP4 slots  2 block_table (R,W) int32
//   3 head_weights? (T,H) f32
//   4 key_cos?  5 key_sin? (R|1, W', rot) view, strides honoured  6 q_cos?  7 q_sin? (., rot)
//   8 q_pos? (T,) int32/int64  9 row_of  10 live  11 tail  12 group_start
//   13 counters (G * (1 + max_chunks),) for G = len(group_start)
//   14 workspace: contiguous 4-byte scratch, any width-independent size (see below)  15 ids_in? (T,k) int64  16 ids_out? (T,k) int64
//   17 indptr?  18 indices?  19 bt_out? (T, k+1) int32  20 col_map? (T, M) int32
//   21 key_freq? (rot/2,) fp32 inverse frequencies, in place of 4/5
// floats: scale.  ints: rot, k, group, key_group, unit, map_block, round_bf16, key_pos_stride.
inline void sparse_index_score(const TopkVariant& v,
                               const std::vector<c10::optional<torch::Tensor>>& t,
                               const std::vector<double>& floats,
                               const std::vector<int64_t>& ints)
{
  TORCH_CHECK(t.size() == 22 && floats.size() == 1 && ints.size() == 8,
              "sparse_index_score: malformed argument lists");
  auto req = [&](int i, const char* what) -> const torch::Tensor& {
    TORCH_CHECK(t[i].has_value() && t[i]->defined(), what, " is required");
    TORCH_CHECK(t[i]->is_cuda(), what, " must be a CUDA tensor");
    return *t[i];
  };
  auto opt = [&](int i) -> const torch::Tensor* {
    return (t[i].has_value() && t[i]->defined()) ? &*t[i] : nullptr;
  };
  const auto& q = req(0, "q");
  const auto& keys = req(1, "keys");
  const auto& bt = req(2, "block_table");
  const int64_t T = q.size(0);
  const int64_t H = q.size(1);
  const int64_t D = q.size(2);
  const int64_t rot = ints[0];
  const int64_t k = ints[1];
  const int64_t group = ints[2];
  const int64_t key_group = ints[3];
  const int64_t unit = ints[4];
  const int64_t map_block = ints[5];
  const bool round_bf16 = ints[6] != 0;
  const bool fp4 = keys.scalar_type() == at::kByte;
  const bool s8 = keys.scalar_type() == at::kChar;
  const bool fp8 = keys.scalar_type() == at::kFloat8_e4m3fn;
  TORCH_CHECK(q.dim() == 3 && q.stride(2) == 1, "q must be (tokens, heads, dim), contiguous in dim");
  TORCH_CHECK(q.scalar_type() == at::kFloat || q.scalar_type() == at::kBFloat16
                  || q.scalar_type() == at::kHalf,
              "q must be float32, bfloat16 or float16");
  TORCH_CHECK(D % 16 == 0 && D <= v.m.max_dim, "index head_dim ", D,
              " is not served: it must be a multiple of 16 and at most ", v.m.max_dim);
  if (s8) {
    TORCH_CHECK(D == 128, "int8 index keys take the 128-point Hadamard: dim must be 128");
    TORCH_CHECK(keys.dim() == 2 && keys.stride(1) == 1 && keys.size(1) >= D + 4 * (D / 32)
                    && keys.stride(0) % 8 == 0 && ((uintptr_t)keys.data_ptr() & 7u) == 0u,
                "int8 keys must be int8 (pages, slot bytes) holding dim codes and dim / 32 "
                "float32 scales (sparse_index_key_store), slots 8-byte aligned");
  } else if (fp8) {
    TORCH_CHECK(key_group > 0 && key_group % 8 == 0 && D % key_group == 0,
                "FP8 keys take a scale group that is a multiple of 8 and divides dim");
    TORCH_CHECK(keys.dim() == 2 && keys.stride(1) == 1 && keys.size(1) >= D + 4 * (D / key_group)
                    && keys.stride(0) % 4 == 0 && ((uintptr_t)keys.data_ptr() & 3u) == 0u,
                "FP8 keys must be float8_e4m3fn (pages, slot bytes) holding dim code bytes and "
                "dim / key_group float32 scales, slots 4-byte aligned");
  } else if (fp4) {
    TORCH_CHECK(key_group > 0 && key_group % 8 == 0 && D % key_group == 0,
                "FP4 keys take a scale group that is a multiple of 8 and divides dim");
    TORCH_CHECK(keys.dim() == 2 && keys.stride(1) == 1 && keys.size(1) >= D / 2 + D / key_group
                    && keys.stride(0) % 4 == 0 && ((uintptr_t)keys.data_ptr() & 3u) == 0u,
                "FP4 keys must be uint8 (pages, slot bytes) holding dim / 2 code bytes and their "
                "scales, slots 4-byte aligned");
  } else {
    TORCH_CHECK(keys.dim() == 2 && keys.size(1) == D && keys.stride(1) == 1
                    && keys.scalar_type() == at::kBFloat16,
                "keys must be bfloat16 (pages, dim), contiguous in dim, uint8 FP4 slots or int8 "
                "slots");
  }
  TORCH_CHECK(unit >= 1 && unit <= 32 && (unit & (unit - 1)) == 0 && v.m.score_cols % unit == 0,
              "unit must be a power of two of at most 32 columns");
  TORCH_CHECK(bt.dim() == 2 && bt.scalar_type() == at::kInt && bt.stride(1) == 1,
              "block_table must be int32 (rows, width), contiguous along width");
  TORCH_CHECK(group >= 1 && group * H <= v.m.max_rows, "group ", group, " x heads ", H,
              " exceeds the ", v.m.max_rows, " rows one CTA stages");
  TORCH_CHECK(rot >= 0 && rot <= D && rot % 2 == 0, "rot must be even and at most dim");
  TORCH_CHECK(k > 0, "k must be positive");
  const int64_t W = bt.size(1);
  const auto* cm = opt(20);
  if (cm != nullptr) {
    TORCH_CHECK(cm->is_cuda() && cm->scalar_type() == at::kInt && cm->dim() == 2
                    && cm->size(0) >= T && cm->stride(1) == 1,
                "col_map must be int32 (tokens, blocks), contiguous along blocks");
    TORCH_CHECK(map_block >= 1, "map_block must be positive");
    TORCH_CHECK(group == 1 && unit == 1, "a column map scores one token per CTA, by column");
  }
  TORCH_CHECK((unit == 1 && cm == nullptr) || (opt(15) == nullptr && opt(17) == nullptr),
              "unit and column-mapped selections emit ids_out only");
  // Columns a token may score, and the units it selects among.
  const int64_t cols = cm != nullptr ? cm->size(1) * map_block : W;
  const int64_t ucols = (cols + unit - 1) / unit;

  TqIndexScoreArgs a{};
  a.q = q.data_ptr();
  a.q_s0 = q.stride(0);
  a.q_s1 = q.stride(1);
  a.q_dtype = q.scalar_type() == at::kBFloat16 ? 1 : (q.scalar_type() == at::kHalf ? 2 : 0);
  a.keys = keys.data_ptr();
  a.key_s0 = keys.stride(0);
  a.key_fmt = s8 ? 2 : (fp8 ? 3 : (fp4 ? 1 : 0));
  a.key_group = (int)key_group;
  a.unit = (int)unit;
  a.round_bf16 = round_bf16 ? 1 : 0;
  if (cm != nullptr) {
    a.col_map = cm->data_ptr<int>();
    a.cm_s0 = cm->stride(0);
    a.map_block = (int)map_block;
  }
  a.block_table = bt.data_ptr<int>();
  a.bt_s0 = bt.stride(0);
  if (const auto* hw = opt(3)) {
    TORCH_CHECK(hw->scalar_type() == at::kFloat && hw->dim() == 2 && hw->size(1) == H
                    && hw->stride(1) == 1,
                "head_weights must be float32 (tokens, heads)");
    a.head_weights = hw->data_ptr<float>();
    a.hw_s0 = hw->stride(0);
  }
  at::ScalarType rope_dtype = at::kFloat;
  bool have_rope_dtype = false;
  auto rope_check = [&](const torch::Tensor& r, const char* what) {
    TORCH_CHECK(r.scalar_type() == at::kFloat || r.scalar_type() == at::kBFloat16, what,
                " must be float32 or bfloat16");
    TORCH_CHECK(r.stride(-1) == 1 && r.size(-1) >= rot, what, " must hold rot contiguous channels");
    if (have_rope_dtype) {
      TORCH_CHECK(r.scalar_type() == rope_dtype, "every RoPE table must share one dtype");
    }
    rope_dtype = r.scalar_type();
    have_rope_dtype = true;
  };
  const auto* kc = opt(4);
  const auto* ksn = opt(5);
  TORCH_CHECK((kc == nullptr) == (ksn == nullptr), "key_cos and key_sin go together");
  TORCH_CHECK(kc == nullptr || (!fp4 && !s8 && cm == nullptr),
              "key RoPE applies to bf16 keys addressed by column; FP4 and int8 keys are stored "
              "rotated");
  if (kc != nullptr) {
    rope_check(*kc, "key_cos");
    rope_check(*ksn, "key_sin");
    TORCH_CHECK(kc->dim() == 3 && kc->sizes() == ksn->sizes() && kc->strides() == ksn->strides(),
                "key_cos/key_sin must be matching (rows, columns, rot) views");
    TORCH_CHECK(kc->size(1) >= W, "the key RoPE tables cover ", kc->size(1),
                " columns, the block table ", W);
    TORCH_CHECK(kc->size(0) == 1 || kc->size(0) >= bt.size(0),
                "the key RoPE tables need one row, or one per block-table row");
    a.key_cos = kc->data_ptr();
    a.key_sin = ksn->data_ptr();
    a.kr_s0 = kc->size(0) == 1 ? 0 : kc->stride(0);
    a.kr_s1 = kc->stride(1);
  }
  const auto* qc = opt(6);
  const auto* qsn = opt(7);
  TORCH_CHECK((qc == nullptr) == (qsn == nullptr), "q_cos and q_sin go together");
  if (qc != nullptr) {
    rope_check(*qc, "q_cos");
    rope_check(*qsn, "q_sin");
    TORCH_CHECK(qc->dim() == 2 && qc->sizes() == qsn->sizes() && qc->strides() == qsn->strides(),
                "q_cos/q_sin must be matching (positions, rot) tables");
    a.q_cos = qc->data_ptr();
    a.q_sin = qsn->data_ptr();
    a.qr_s0 = qc->stride(0);
    if (const auto* qp = opt(8)) {
      TORCH_CHECK((qp->scalar_type() == at::kLong || qp->scalar_type() == at::kInt)
                      && qp->dim() == 1 && qp->size(0) >= T && qp->stride(0) == 1,
                  "q_pos must be a unit-stride int32/int64 vector with one position per token");
      a.q_pos = qp->data_ptr();
      a.q_pos_is_i64 = qp->scalar_type() == at::kLong ? 1 : 0;
    } else {
      TORCH_CHECK(qc->size(0) >= T, "q_cos without q_pos needs one row per token");
    }
  }
  if (const auto* kf = opt(21)) {
    TORCH_CHECK(kc == nullptr, "key_freq replaces the key RoPE tables; pass one or the other");
    TORCH_CHECK(!fp4 && !s8 && cm == nullptr,
                "key_freq rotates bf16 keys at their block-table column, as the key tables do");
    TORCH_CHECK(qc != nullptr, "key_freq takes its dtype from the query RoPE tables; pass them");
    TORCH_CHECK(kf->scalar_type() == at::kFloat && kf->dim() == 1 && kf->size(0) * 2 == rot
                    && kf->stride(0) == 1,
                "key_freq must be a contiguous float32 (rot / 2,) vector");
    TORCH_CHECK(ints[7] >= 1, "key_pos_stride must be positive");
    a.key_freq = kf->data_ptr<float>();
    a.key_pos_stride = (int)ints[7];
  }
  a.rope_is_bf16 = rope_dtype == at::kBFloat16 ? 1 : 0;
  const auto& row_of = req(9, "row_of");
  const auto& live = req(10, "live");
  const auto& tail = req(11, "tail");
  const auto& gs = req(12, "group_start");
  const auto& counters = req(13, "counters");
  check_i32_vec(row_of, T, "row_of");
  check_i32_vec(live, T, "live");
  check_i32_vec(tail, T, "tail");
  check_i32_vec(gs, 1, "group_start");
  check_i32_vec(counters, gs.size(0), "counters");
  a.max_chunks = (int)(counters.size(0) / gs.size(0) - 1);
  a.row_of = row_of.data_ptr<int>();
  a.live = live.data_ptr<int>();
  a.tail = tail.data_ptr<int>();
  a.group_start = gs.data_ptr<int>();
  a.counters = counters.data_ptr<int>();
  const auto& ws = req(14, "workspace");
  TORCH_CHECK(ws.is_contiguous() && ws.element_size() == 4,
              "workspace must be a contiguous tensor of 4-byte elements");
  a.scores = (float*)ws.data_ptr();
  a.cand = (unsigned int*)ws.data_ptr();
  auto ids_check = [&](const torch::Tensor& x, const char* what) {
    TORCH_CHECK(x.scalar_type() == at::kLong && x.dim() == 2 && x.size(0) >= T && x.size(1) == k
                    && x.stride(1) == 1,
                what, " must be int64 (tokens, k), contiguous along k");
  };
  if (const auto* ii = opt(15)) {
    ids_check(*ii, "ids_in");
    a.ids_in = ii->data_ptr<int64_t>();
    a.ids_in_s0 = ii->stride(0);
  }
  if (const auto* io = opt(16)) {
    ids_check(*io, "ids_out");
    a.ids_out = io->data_ptr<int64_t>();
    a.ids_out_s0 = io->stride(0);
  }
  const auto* ip = opt(17);
  const auto* ix = opt(18);
  TORCH_CHECK((ip == nullptr) == (ix == nullptr), "indptr and indices go together");
  if (ip != nullptr) {
    check_i32_vec(*ip, T + 1, "indptr");
    check_i32_vec(*ix, T * (k + 1), "indices");
    a.indptr = ip->data_ptr<int>();
    a.indices = ix->data_ptr<int>();
    if (const auto* bo = opt(19)) {
      TORCH_CHECK(bo->scalar_type() == at::kInt && bo->dim() == 2 && bo->size(0) >= T
                      && bo->size(1) == k + 1 && bo->stride(1) == 1,
                  "bt_out must be int32 (tokens, k + 1), contiguous along k + 1");
      a.bt_out = bo->data_ptr<int>();
      a.bt_out_s0 = bo->stride(0);
    }
  }
  a.scale = (float)floats[0];
  a.rot = (int)rot;
  a.heads = (int)H;
  a.dim = (int)D;
  a.width = (int)cols;
  a.num_pages = (int)keys.size(0);
  a.num_tokens = (int)T;
  a.k = (int)k;
  a.group = (int)group;
  {
    auto al16 = [](const void* p) { return ((uintptr_t)p & 15u) == 0u; };
    bool ok = al16(a.keys) && a.key_s0 % (s8 ? 16 : 8) == 0;
    if (a.key_freq != nullptr) {
      ok = ok && rot % 16 == 0;
    } else if (a.key_cos != nullptr) {
      const int64_t per = 16 / (a.rope_is_bf16 ? 2 : 4);
      ok = ok && rot % 16 == 0 && al16(a.key_cos) && al16(a.key_sin) && a.kr_s0 % per == 0
           && a.kr_s1 % per == 0;
    }
    a.vec8 = ok ? 1 : 0;
  }
  if (T == 0 || cols == 0) {
    return;
  }
  TORCH_CHECK(k <= v.m.max_bins, "k = ", k, " exceeds the ", v.m.max_bins,
              " survivors a chunk's compaction holds in shared memory");
  // The group's queries stay staged for the CTA's whole chunk; the key tile,
  // its accumulators and the compaction's histogram share the space after it.
  const int64_t ld = D + 8;
  const int64_t rows_pad = ((group * H + 15) / 16) * 16;
  const size_t qbytes = (size_t)rows_pad * ld * 2;
  const size_t tile = std::max((size_t)v.m.score_cols * ld * 2,
                               std::max((size_t)rows_pad * (v.m.score_cols + 4) * 4,
                                        (size_t)v.m.max_bins * 4));
  const size_t smem = qbytes + tile;
  TORCH_CHECK(smem <= 48u * 1024u, "the score-select tile needs ", smem,
              " bytes of shared memory, over the 48 KiB a block gets without an opt-in");
  auto cached_occ = [&](const void* kern, int threads, size_t bytes, int fallback) -> int {
    int dev = 0;
    cudaGetDevice(&dev);
    struct OccEntry {
      int dev;
      const void* kern;
      int threads;
      size_t bytes;
      int occ;
    };
    static thread_local OccEntry cache[32] = {};
    const size_t h = ((reinterpret_cast<uintptr_t>(kern) >> 4) ^ bytes ^ ((size_t)dev << 3)) & 31u;
    OccEntry& e = cache[h];
    if (e.kern == kern && e.dev == dev && e.threads == threads && e.bytes == bytes) {
      return e.occ;
    }
    int occ = 0;
    if (cudaOccupancyMaxActiveBlocksPerMultiprocessor(&occ, kern, threads, bytes) != cudaSuccess) {
      (void)cudaGetLastError();
      occ = fallback;
    }
    e = {dev, kern, threads, bytes, occ};
    return occ;
  };
  int resident = 1;
  int resident_occ = 1;
  {
    const int occ = cached_occ(v.k[kTopkIndexScore], v.m.threads, smem, 1);
    static thread_local int cached_dev = -1, cached_sms = 0;
    int dev = 0;
    cudaGetDevice(&dev);
    if (dev != cached_dev) {
      cudaDeviceGetAttribute(&cached_sms, cudaDevAttrMultiProcessorCount, dev);
      cached_dev = dev;
    }
    resident = (occ < 1 ? 1 : occ) * (cached_sms < 1 ? 1 : cached_sms);
    resident_occ = occ < 1 ? 1 : occ;
  }
  a.resident = resident;
  const int64_t groups = gs.size(0);
  const int64_t words = ws.numel();
  auto fits = [&](const void* kern, size_t bytes) {
    if (bytes > 48u * 1024u) {
      return false;
    }
    const int occ = cached_occ(kern, v.m.threads, bytes, -1);
    return occ >= resident_occ;
  };
  auto carve_ring = [&]() {
    const void* kern = v.k[kTopkIndexScoreRing];
    if (!v.ring_carved.exchange(true)) {
      cudaFuncSetAttribute(kern, cudaFuncAttributePreferredSharedMemoryCarveout,
                           (int)cudaSharedmemCarveoutMaxShared);
    }
    return kern;
  };
  const size_t acc = (size_t)rows_pad * (v.m.score_cols + 4) * 4;
  const size_t bins = (size_t)v.m.max_bins * 4;
  if (words >= T * ucols) {
    // Every row fits whole: score each tile in a CTA of its own and select
    // over the materialised rows, which is what a step of few groups needs
    // to fill the device.
    a.sc_s0 = ucols;
    a.n_chunks = 0;
    const int col_tiles = (int)((cols + v.m.score_cols - 1) / v.m.score_cols);
    cudaStream_t stream = c10::cuda::getCurrentCUDAStream();
    // Persistent when the groups leave each at least two resident CTAs, each
    // walking two tiles or more: one CTA per tile would leave the selection
    // of every token of the group to its last CTA alone (persist_group).
    const int64_t per = resident / groups;
    const bool ring_quant =
        ((a.vec8 && a.key_fmt == 2) || (a.key_fmt == 3 && D == 128 && key_group == 128))
        && a.ids_in == nullptr;
    const bool one_tok_ring = (group == 1 && groups == 1 && ring_quant);
    // Non-cooperative 2-kernel verify path for multi-token small-batch steps
    // (e.g. DFlash2/MTP verify with M=2..16, ring_quant):
    // Kernel 1 (tq_sparse_index_score_verify_kernel) scores all tiles across S
    // non-cooperative CTAs per group with zero grid barriers and leaves >= 64
    // resident CTA slots free so side-stream kernels (fused_compress_store)
    // overlap without cudaLaunchCooperativeKernel's cross-stream serialization.
    // Kernel 2 (tq_sparse_index_select_verify_kernel) runs one CTA per token
    // (grid = T) with vectorized SMEM-cached radix top-k (<= 9,216 cols in
    // SMEM, L2-resident above that) and zero global barriers.
    const bool verify_2kern =
        ring_quant && unit == 1 && cm == nullptr && !one_tok_ring
        && T >= 2 && T <= 16 && W > k && col_tiles >= 2;
    if (verify_2kern) {
      const void* kern = v.k[kTopkIndexScoreVerify];
      if (!v.verify_carved.exchange(true)) {
        cudaFuncSetAttribute(kern, cudaFuncAttributePreferredSharedMemoryCarveout,
                             (int)cudaSharedmemCarveoutMaxShared);
      }
      const size_t slot =
          (size_t)v.m.score_cols * (a.key_fmt == 2 ? kIndexS8Slot : kIndexFp8SmemStride);
      const size_t qhead =
          a.key_fmt == 2 ? (size_t)rows_pad * kIndexS8Slot + 256u : qbytes + 512u;
      const size_t acc_ring = (H == 4) ? 0u : acc;
      int best_n = 0;
      size_t best_smem = 0;
      for (int n = 4; n >= 2 && best_n == 0; --n) {
        const size_t bytes = qhead + (size_t)n * slot + acc_ring;
        if (fits(kern, bytes)) {
          best_n = n;
          best_smem = bytes;
        }
      }
      if (best_n > 0) {
        a.ring = (int)slot;
        a.ring_n = best_n;
        // Pick 1 balanced wave across all SMs (sm_count = resident / 2 on sm_120 where
        // TQ_INDEX_MIN_CTAS = 2, capped at col_tiles) so no SMs sit idle at 128k without
        // creating a partial second wave (e.g. 256 CTAs on 170 SMs).
        const int64_t one_wave = std::max<int64_t>(128, resident / 2);
        const int64_t s_ctas = std::max<int64_t>(
            1, std::min<int64_t>(std::min<int64_t>(one_wave / groups, (int64_t)col_tiles),
                                 (int64_t)col_tiles));
        v.launch(kTopkIndexScoreVerify, dim3((int)groups, (int)s_ctas), dim3(v.m.threads),
                 best_smem, stream, a);
        a.persist = 1;
        constexpr size_t kSelectVerifySmem = 44u * 1024u;
        constexpr int64_t kSmemKeyCap = (44 * 1024 - 2048 * 4) / 4;  // 9,216 cols
        // For wide contexts (W > 9,216, e.g. 128k = 32,768 cols), split each
        // token's selection across C = 6 (or 4) non-cooperative CTAs so every
        // chunk fits 100% in SMEM, then merge C * k survivors in 1 SMEM pass
        // with 16-byte aligned uint4 loads (skew-proof: never overflows even
        // when 100% of top-k are in sink/recency chunks).
        int64_t sel_chunks = 1;
        if (W > kSmemKeyCap && k <= 2048) {
          const int64_t slot_w = 2 * k + 4;
          const int64_t tail_words = words - T * ucols;
          for (int64_t c : {6, 4, 2}) {
            if (c * k <= kSmemKeyCap / 2 && tail_words >= T * c * slot_w) {
              sel_chunks = c;
              break;
            }
          }
        }
        v.launch(kTopkIndexSelectVerify, dim3((int)T, (int)sel_chunks), dim3(v.m.threads),
                 kSelectVerifySmem, stream, a);
        if (sel_chunks > 1) {
          a.n_chunks = (int)sel_chunks;
          v.launch(kTopkIndexMergeVerify, dim3((int)T, 1), dim3(v.m.threads),
                   kSelectVerifySmem, stream, a);
        }
        C10_CUDA_KERNEL_LAUNCH_CHECK();
        return;
      }
    }
    const int64_t tile_cap = one_tok_ring ? col_tiles : (col_tiles / 2);
    // For single-token decode (one_tok_ring), leave >= 64 resident CTA slots
    // (32 SMs on sm_120) free so a non-cooperative launch is guaranteed
    // co-resident AND can overlap with side-stream kernels (e.g. QSA
    // fused_compress_store) without cudaLaunchCooperativeKernel's GPU-wide
    // cross-stream serialization.
    const int64_t noncoop_per =
        (one_tok_ring && resident >= 96) ? (resident - 64) : per;
    const int64_t persist =
        std::min<int64_t>(std::min<int64_t>(noncoop_per, tile_cap), kIndexMaxPersist);
    const int64_t sel_words = T * (kIndexPersistHistWords + 2 * persist + 1);
    const bool multi_persist =
        unit == 1 && cm == nullptr && a.max_chunks >= 1 && persist >= 2 && W > 2 * k
        && col_tiles >= (one_tok_ring ? persist : 2 * persist) && words >= T * W + sel_words;
    // When groups already fill >= half the resident CTAs (per < 2), int8/fp8
    // still win by running one ring CTA per group (persist = 1, non-cooperative):
    // stages Q once, runs the fast int8/fp8 ring MMA, and selects with no global
    // barriers or histograms.
    const bool single_persist =
        !multi_persist && ring_quant && unit == 1 && cm == nullptr && W > k && col_tiles >= 2;
    // One score per column only: a unit or column-mapped selection keeps its own path.
    if (multi_persist || single_persist) {
      a.persist = multi_persist ? (int)persist : 1;
      // bf16 keys staged in runs double-buffer their tiles in the ring
      // instantiation (TqIndexScoreArgs::ring) when both slots fit without
      // costing a resident CTA: on the 4090 it wins from 2 tiles per CTA up.
      int role = kTopkIndexScore;
      size_t launch_smem = smem;
      size_t head = qbytes;
      const size_t l0_bytes = (multi_persist && group == 1) ? (size_t)kIndexL0Bins * 4 : 0;
      if (ring_quant) {
        // int8 and fp8 slots ring through as many as fit without costing a
        // resident CTA (TqIndexScoreArgs::ring_n), the level-0 histogram
        // first: it saves a pass over the scores and a grid barrier.
        const void* kern = carve_ring();
        const size_t slot =
            (size_t)v.m.score_cols * (a.key_fmt == 2 ? kIndexS8Slot : kIndexFp8SmemStride);
        const size_t qhead =
            a.key_fmt == 2 ? (size_t)rows_pad * kIndexS8Slot + 256u : qbytes + 512u;
        // Direct-to-global H=4 scoring (group > 1, no l0 histogram) needs no
        // acc_s SMEM buffer, freeing room for a 4th ring slot within 48 KiB.
        const size_t acc_ring =
            (H == 4) ? (l0_bytes == 0 ? 0u : (size_t)group * v.m.score_cols * 4) : acc;
        int best_n = 0;
        size_t best_smem = 0;
        bool best_l0 = false;
        for (const bool with_l0 : {true, false}) {
          for (int n = 4; n >= 2 && best_n == 0; --n) {
            const size_t bytes =
                qhead + std::max((size_t)n * slot + acc_ring, bins) + (with_l0 ? l0_bytes : 0);
            if ((with_l0 ? l0_bytes > 0 : true) && fits(kern, bytes)) {
              best_n = n;
              best_smem = bytes;
              best_l0 = with_l0 && l0_bytes > 0;
            }
          }
        }
        if (best_n > 0) {
          role = kTopkIndexScoreRing;
          a.ring = (int)slot;
          a.ring_n = best_n;
          head = qhead;
          launch_smem = best_smem;
          if (best_l0) {
            a.l0_off = (int)(launch_smem - l0_bytes - head);
          }
        }
      } else if (a.vec8 && a.key_fmt == 0 && a.ids_in == nullptr) {
        // bf16 keys staged in runs double-buffer their tiles in the ring
        // instantiation (TqIndexScoreArgs::ring) when both slots fit without
        // costing a resident CTA: on the 4090 it wins from 2 tiles per CTA up.
        const size_t slot = (std::max((size_t)v.m.score_cols * ld * 2, acc) + 127) / 128 * 128;
        const size_t ring_smem = qbytes + std::max(2 * slot, bins);
        if (fits(carve_ring(), ring_smem)) {
          role = kTopkIndexScoreRing;
          a.ring = (int)slot;
          a.ring_n = 2;
          launch_smem = ring_smem;
        }
      }
      // One-token groups sum their level-0 histogram while scoring
      // (TqIndexScoreArgs::l0_off), past the key tile(s), when it costs no
      // resident CTA: one pass and one grid barrier fewer.
      if (l0_bytes > 0 && !(role == kTopkIndexScoreRing && (a.key_fmt == 2 || a.key_fmt == 3))) {
        if (fits(v.k[role], launch_smem + l0_bytes)) {
          a.l0_off = (int)(launch_smem - head);
          launch_smem += l0_bytes;
        }
      }
      if (multi_persist) {
        if (one_tok_ring && groups * persist <= resident - 64) {
          v.launch(role, dim3((int)groups, (int)persist), dim3(v.m.threads),
                   launch_smem, stream, a);
        } else {
          v.launch_cooperative(role, dim3((int)groups, (int)persist), dim3(v.m.threads),
                               launch_smem, stream, a);
        }
      } else if (role == kTopkIndexScoreRing) {
        v.launch(role, dim3((int)groups, 1), dim3(v.m.threads), launch_smem, stream, a);
      } else {
        a.persist = 0;
        v.launch(kTopkIndexScore, dim3((int)groups, col_tiles), dim3(v.m.threads), smem, stream, a);
      }
      C10_CUDA_KERNEL_LAUNCH_CHECK();
      return;
    }
    v.launch(kTopkIndexScore, dim3((int)groups, col_tiles), dim3(v.m.threads), smem, stream, a);
    C10_CUDA_KERNEL_LAUNCH_CHECK();
    return;
  }
  // Streamed. Chunks per group: enough CTAs to fill the device once (more
  // chunks cost more compactions and a longer merge than a partial wave
  // idles), none narrower than a chunk's minimum span, as many as the workspace gives
  // every (token, chunk) slot room for 2k candidates (a compaction frees at
  // least k). A wider slot only compacts less often, up to 4k.
  const int64_t min_cap = std::max<int64_t>(2 * k, k + v.m.score_cols);
  const int64_t max_cap = std::max<int64_t>(4 * k, min_cap);
  const int64_t min_span = kIndexMinChunkPerK * k * unit;
  int64_t want = (resident + groups - 1) / groups;
  want = std::min<int64_t>(want, (cols + min_span - 1) / min_span);
  want = std::max<int64_t>(1, std::min<int64_t>(want, kIndexMaxChunks));
  int64_t chunks = want;
  int64_t cap = 0;
  for (; chunks >= 1; --chunks) {
    cap = (words / (T * chunks) - 1) / 2;
    if (cap >= min_cap) {
      break;
    }
  }
  TORCH_CHECK(chunks >= 1, "workspace holds ", words, " words; ", T, " tokens need at least ",
              T * (2 * min_cap + 1), " (", 2 * min_cap + 1, " per token) or ", T * ucols,
              " to hold every row whole");
  a.cand_cap = (int)std::min(cap, max_cap);
  a.n_chunks = (int)chunks;
  int role = kTopkIndexScore;
  size_t launch_smem = smem;
  if (((a.vec8 && a.key_fmt == 2) || (a.key_fmt == 3 && D == 128 && key_group == 128))
      && a.ids_in == nullptr) {
    const void* kern = carve_ring();
    const size_t slot =
        (size_t)v.m.score_cols * (a.key_fmt == 2 ? kIndexS8Slot : kIndexFp8SmemStride);
    const size_t qhead =
        a.key_fmt == 2 ? (size_t)rows_pad * kIndexS8Slot + 256u : qbytes + 512u;
    const size_t acc_ring = (H == 4) ? (size_t)group * v.m.score_cols * 4 : acc;
    const size_t tail_bytes = std::max(acc_ring, bins);
    for (int n = 4; n >= 2; --n) {
      const size_t bytes = qhead + (size_t)n * slot + tail_bytes;
      if (fits(kern, bytes)) {
        role = kTopkIndexScoreRing;
        a.ring = (int)slot;
        a.ring_n = n;
        launch_smem = bytes;
        break;
      }
    }
  }
  cudaStream_t stream = c10::cuda::getCurrentCUDAStream();
  v.launch(role, dim3((int)groups, a.n_chunks), dim3(v.m.threads), launch_smem, stream, a);
  C10_CUDA_KERNEL_LAUNCH_CHECK();
}

// Pooled index keys into int8 slots (TqIndexKeyStoreArgs).
// tensors (7 for plain store, 10 for fused write + pool + RMSNorm + store):
//   0 rows (n, 128) bf16  1 pages? (n,) int32  2 out (P, >= kIndexS8Slot) int8
//   3 positions? (n,) int32 with 4 inv_freq? (rot / 2,) fp32, or 5 cos? 6 sin? (n, rot)
//   7 index_view? (P, ratio, 128) bf16  8 slots? (n,) int32|int64  9 norm_w? (128,) fp32
// ints: rot, rope_is_bf16 [, eps_bits (uint32 bit-pattern of float32 eps)].
inline void sparse_index_key_store(const TopkVariant& v,
                                   const std::vector<c10::optional<torch::Tensor>>& t,
                                   const std::vector<int64_t>& ints)
{
  TORCH_CHECK((t.size() == 7 || t.size() == 10) && (ints.size() == 2 || ints.size() == 3),
              "sparse_index_key_store: malformed argument lists");
  auto opt = [&](int i) -> const torch::Tensor* {
    return (i < (int)t.size() && t[i].has_value() && t[i]->defined()) ? &*t[i] : nullptr;
  };
  const bool fused = opt(7) != nullptr;
  TORCH_CHECK(opt(0) && opt(2) && (fused || opt(1)),
              "rows, out, and either pages or index_view are required");
  const auto& rows = *opt(0);
  const auto& out = *opt(2);
  const int64_t n = rows.size(0);
  const int64_t rot = ints[0];
  TORCH_CHECK(rows.is_cuda() && rows.scalar_type() == at::kBFloat16 && rows.dim() == 2
                  && rows.size(1) == 128 && rows.stride(1) == 1 && rows.stride(0) % 4 == 0
                  && ((uintptr_t)rows.data_ptr() & 7u) == 0u,
              "rows must be bfloat16 (n, 128), contiguous in dim");
  TORCH_CHECK(out.is_cuda() && out.scalar_type() == at::kChar && out.dim() == 2
                  && out.size(1) >= kIndexS8Slot && out.stride(1) == 1 && out.stride(0) % 16 == 0
                  && ((uintptr_t)out.data_ptr() & 15u) == 0u,
              "out must be int8 (pages, >= ", kIndexS8Slot, " bytes), slots 16-byte aligned");
  TORCH_CHECK(rot >= 0 && rot <= 128 && rot % 8 == 0, "rot must be a multiple of 8, at most 128");
  TqIndexKeyStoreArgs a{};
  a.rows = rows.data_ptr();
  a.rows_s0 = rows.stride(0);
  a.out = (unsigned char*)out.data_ptr();
  a.out_s0 = out.stride(0);
  a.n = (int)n;
  a.num_pages = (int)out.size(0);
  a.rot = (int)rot;
  a.rope_is_bf16 = ints[1] != 0 ? 1 : 0;
  if (fused) {
    TORCH_CHECK(opt(8) && opt(9), "fused write_pool_store requires index_view, slots, and norm_w");
    const auto& iv = *opt(7);
    const auto& sl = *opt(8);
    const auto& nw = *opt(9);
    TORCH_CHECK(iv.is_cuda() && iv.scalar_type() == at::kBFloat16 && iv.dim() == 3
                    && iv.size(2) == 128 && iv.stride(2) == 1 && iv.size(1) > 0
                    && iv.size(0) >= out.size(0) && iv.stride(0) % 4 == 0 && iv.stride(1) % 4 == 0
                    && ((uintptr_t)iv.data_ptr() & 7u) == 0u,
                "index_view must be bfloat16 (pages, ratio, 128), unit last stride, 8B aligned");
    TORCH_CHECK(sl.is_cuda() && (sl.scalar_type() == at::kInt || sl.scalar_type() == at::kLong)
                    && sl.dim() == 1 && sl.size(0) >= n && sl.is_contiguous(),
                "slots must be contiguous CUDA int32/int64 vector of at least ", n, " entries");
    TORCH_CHECK(nw.is_cuda() && nw.scalar_type() == at::kFloat && nw.dim() == 1
                    && nw.size(0) == 128 && nw.is_contiguous()
                    && ((uintptr_t)nw.data_ptr() & 15u) == 0u,
                "norm_w must be contiguous fp32 (128,), 16B aligned");
    a.index_view = iv.data_ptr();
    a.index_s0 = iv.stride(0);
    a.index_s1 = iv.stride(1);
    a.slots = sl.data_ptr();
    a.slots_is_i64 = sl.scalar_type() == at::kLong ? 1 : 0;
    a.norm_w = nw.data_ptr<float>();
    a.ratio = (int)iv.size(1);
    float eps = 1e-6f;
    if (ints.size() == 3) {
      const uint32_t bits = (uint32_t)(ints[2] & 0xFFFFFFFFLL);
      memcpy(&eps, &bits, sizeof(float));
    }
    a.eps = eps;
  } else {
    const auto& pages = *opt(1);
    check_i32_vec(pages, n, "pages");
    a.pages = pages.data_ptr<int>();
  }
  const auto* pos = opt(3);
  const auto* inv = opt(4);
  const auto* cs = opt(5);
  const auto* sn = opt(6);
  TORCH_CHECK((pos == nullptr) == (inv == nullptr), "positions and inv_freq go together");
  TORCH_CHECK((cs == nullptr) == (sn == nullptr), "cos and sin go together");
  TORCH_CHECK(inv == nullptr || cs == nullptr, "pass inv_freq or the tables, not both");
  if (inv != nullptr) {
    check_i32_vec(*pos, n, "positions");
    TORCH_CHECK(inv->is_cuda() && inv->scalar_type() == at::kFloat && inv->dim() == 1
                    && inv->size(0) * 2 == rot && inv->stride(0) == 1,
                "inv_freq must be a contiguous float32 (rot / 2,) vector");
    a.positions = pos->data_ptr<int>();
    a.inv_freq = inv->data_ptr<float>();
  }
  if (cs != nullptr) {
    TORCH_CHECK(cs->is_cuda() && (cs->scalar_type() == at::kFloat
                                  || cs->scalar_type() == at::kBFloat16)
                    && cs->dim() == 2 && cs->size(0) >= n && cs->size(1) >= rot
                    && cs->stride(1) == 1 && cs->sizes() == sn->sizes()
                    && cs->strides() == sn->strides() && cs->scalar_type() == sn->scalar_type(),
                "cos/sin must be matching float32 or bfloat16 (n, rot) tables");
    a.cos = cs->data_ptr();
    a.sin = sn->data_ptr();
    a.rope_s0 = cs->stride(0);
    a.rope_is_bf16 = cs->scalar_type() == at::kBFloat16 ? 1 : 0;
  }
  if (n == 0) {
    return;
  }
  const int warps = v.m.threads / 32;
  cudaStream_t stream = c10::cuda::getCurrentCUDAStream();
  v.launch(kTopkIndexKeyStore, dim3((int)((n + warps - 1) / warps)), dim3(v.m.threads), 0, stream,
           a);
  C10_CUDA_KERNEL_LAUNCH_CHECK();
}

// Build the sorted union page list + per-page 16-bit token mask for a single
// speculative verify sequence (M <= 16 rows).
inline void build_union_pages(const TopkVariant& v, const torch::Tensor& selected_ids,
                              const torch::Tensor& block_table, const torch::Tensor& seq_len,
                              const torch::Tensor& union_pages,
                              const torch::Tensor& page_token_mask, const torch::Tensor& indptr,
                              const torch::Tensor& last_page_len, const torch::Tensor& num_union,
                              int64_t page_size)
{
  TORCH_CHECK(selected_ids.is_cuda() && selected_ids.scalar_type() == at::kLong
                  && selected_ids.dim() == 2 && selected_ids.stride(1) == 1,
              "build_union_pages: selected_ids must be CUDA int64 (M, K), contiguous along K");
  const int64_t m = selected_ids.size(0);
  const int64_t k = selected_ids.size(1);
  TORCH_CHECK(m >= 1 && m <= 16, "build_union_pages: M must be in [1, 16], got ", m);
  TORCH_CHECK(k >= 0 && m * k <= 8192, "build_union_pages: M * K must be <= 8192, got ", m * k);
  TORCH_CHECK(page_size >= 1, "build_union_pages: page_size must be positive");
  TORCH_CHECK(block_table.is_cuda() && block_table.scalar_type() == at::kInt
                  && block_table.dim() == 2 && block_table.size(0) >= 1
                  && block_table.stride(1) == 1,
              "build_union_pages: block_table must be CUDA int32 (1+, W), contiguous along W");
  check_i32_vec(seq_len, 1, "seq_len");
  check_i32_vec(union_pages, 1, "union_pages");
  TORCH_CHECK(page_token_mask.is_cuda() && page_token_mask.is_contiguous()
                  && page_token_mask.dim() == 1
                  && (page_token_mask.scalar_type() == at::kShort
                      || page_token_mask.scalar_type() == at::kUInt16)
                  && page_token_mask.size(0) >= union_pages.size(0),
              "build_union_pages: page_token_mask must be contiguous CUDA int16/uint16 of at "
              "least union_pages length");
  check_i32_vec(indptr, 2, "indptr");
  check_i32_vec(last_page_len, 1, "last_page_len");
  check_i32_vec(num_union, 1, "num_union");

  TqBuildUnionPagesArgs a{};
  a.selected_ids = selected_ids.data_ptr<int64_t>();
  a.sel_s0 = selected_ids.stride(0);
  a.block_table = block_table.data_ptr<int>();
  a.seq_len = seq_len.data_ptr<int>();
  a.union_pages = union_pages.data_ptr<int>();
  a.page_token_mask = reinterpret_cast<uint16_t*>(page_token_mask.data_ptr());
  a.indptr = indptr.data_ptr<int>();
  a.last_page_len = last_page_len.data_ptr<int>();
  a.num_union = num_union.data_ptr<int>();
  a.m = (int)m;
  a.k = (int)k;
  a.width = (int)block_table.size(1);
  a.page_size = (int)page_size;
  a.max_union = (int)union_pages.size(0);

  const size_t cap = std::max<size_t>(1, (size_t)m * (size_t)k);
  const size_t smem = std::max<size_t>(64u * 1024u, 2 * cap * sizeof(unsigned int));
  if (smem > 44u * 1024u) {
    cudaFuncSetAttribute(v.k[kTopkBuildUnionPages], cudaFuncAttributeMaxDynamicSharedMemorySize,
                         (int)smem);
  }
  cudaStream_t stream = c10::cuda::getCurrentCUDAStream();
  v.launch(kTopkBuildUnionPages, dim3(1), dim3(v.m.threads), smem, stream, a);
  C10_CUDA_KERNEL_LAUNCH_CHECK();
}

// ── the MLA gather-dequant ──────────────────────────────────────────

inline std::vector<torch::Tensor> gather_and_dequant_mla(
    const MlaGatherVariant& v, const torch::Tensor& src_cache, const torch::Tensor& block_table,
    const torch::Tensor& cu_seq_lens, const torch::Tensor& token_to_seq,
    const c10::optional<torch::Tensor>& seq_starts, const torch::Tensor& k_centroids,
    int64_t num_tokens, int64_t block_size)
{
    const TkvMlaGatherMeta& m = v.m;
    TORCH_CHECK(src_cache.is_cuda() && block_table.is_cuda()
                && cu_seq_lens.is_cuda() && token_to_seq.is_cuda()
                && k_centroids.is_cuda(),
                "tq_gather_and_dequant_mla: all tensors must be CUDA");
    TORCH_CHECK(src_cache.dtype() == torch::kUInt8,
                "src_cache must be uint8");
    TORCH_CHECK(block_table.dtype() == torch::kInt32,
                "block_table must be int32");
    TORCH_CHECK(cu_seq_lens.dtype() == torch::kInt32,
                "cu_seq_lens must be int32");
    TORCH_CHECK(token_to_seq.dtype() == torch::kInt32,
                "token_to_seq must be int32");

    TORCH_CHECK(src_cache.dim() == 3,
                "src_cache must be [n_blocks, block_size, SLOT_BYTES]");
    TORCH_CHECK(src_cache.size(1) == block_size,
                "src_cache block_size mismatch");
    TORCH_CHECK(src_cache.size(2) == m.slot_bytes,
                "src_cache slot_bytes mismatch with compile-time TQ_SLOT_BYTES: "
                "got ", src_cache.size(2), " expected ", m.slot_bytes);

    TORCH_CHECK(block_table.dim() == 2, "block_table must be 2D");
    TORCH_CHECK(k_centroids.numel() == m.n_k_cent,
                "k_centroids numel mismatch (got ", k_centroids.numel(),
                " expected ", m.n_k_cent, ")");

    auto device = src_cache.device();

    auto nope_rot = torch::empty(
        {num_tokens, (int64_t)m.nope_head_dim},
        torch::TensorOptions().dtype(torch::kFloat32).device(device));
    auto rope_out = torch::empty(
        {num_tokens, (int64_t)m.rope_head_dim},
        torch::TensorOptions().dtype(torch::kBFloat16).device(device));

    if (num_tokens == 0) {
        return {nope_rot, rope_out};
    }

    auto src_cache_c    = src_cache.contiguous();
    // The kernel takes the row stride, so a column-sliced view is read in place.
    auto block_table_c  = block_table.stride(1) == 1 ? block_table : block_table.contiguous();
    auto cu_seq_lens_c  = cu_seq_lens.contiguous();
    auto token_to_seq_c = token_to_seq.contiguous();
    auto k_centroids_c  = k_centroids.contiguous().to(torch::kFloat32);

    const int32_t* seq_starts_ptr = nullptr;
    torch::Tensor seq_starts_c;
    if (seq_starts.has_value()) {
        seq_starts_c = seq_starts.value().contiguous().to(torch::kInt32);
        TORCH_CHECK(seq_starts_c.is_cuda(), "seq_starts must be CUDA");
        seq_starts_ptr = seq_starts_c.data_ptr<int32_t>();
    }

    const int block_table_stride = (int)block_table_c.stride(0);
    cudaStream_t stream = c10::cuda::getCurrentCUDAStream();
    v.launch(0, dim3((unsigned)num_tokens), dim3(m.bdx, m.bdy, 1), 0, stream,
             (const uint8_t*)src_cache_c.data_ptr<uint8_t>(),
             (const int32_t*)block_table_c.data_ptr<int32_t>(),
             (const int32_t*)cu_seq_lens_c.data_ptr<int32_t>(),
             (const int32_t*)token_to_seq_c.data_ptr<int32_t>(), seq_starts_ptr,
             (const float*)k_centroids_c.data_ptr<float>(), nope_rot.data_ptr<float>(),
             rope_out.data_ptr(), (int)num_tokens, (int)block_size, block_table_stride);

    return {nope_rot, rope_out};
}

// ── the trained-quant fused kernels ─────────────────────────────────

inline void pooled_compress_store(const PooledVariant& v, const torch::Tensor& pool_kv,
                                  const torch::Tensor& pool_score,
                                  const torch::Tensor& norm_weight,
                                  const torch::Tensor& cos_table,
                                  const torch::Tensor& sin_table,
                                  const torch::Tensor& entry_pos, const torch::Tensor& dst_row,
                                  const torch::Tensor& dst_slot, const torch::Tensor& valid,
                                  const torch::Tensor& store, double eps)
{
    const TkvPooledMeta& m = v.m;
    TORCH_CHECK(pool_kv.dim() == 3 && pool_kv.size(1) == m.span && pool_kv.size(2) == m.width,
                "pool_kv must be (entries, ", m.span, ", ", m.width, ")");
    TORCH_CHECK(pool_score.sizes() == pool_kv.sizes(), "pool_score must match pool_kv");
    TORCH_CHECK(pool_kv.scalar_type() == torch::kFloat32, "pool_kv must be fp32");
    TORCH_CHECK(pool_score.scalar_type() == torch::kFloat32, "pool_score must be fp32");
    TORCH_CHECK(norm_weight.numel() == m.width, "norm_weight must be (", m.width, ",)");
    TORCH_CHECK(cos_table.size(-1) == m.rope && sin_table.size(-1) == m.rope,
                "the rope tables must be (positions, ", m.rope, ")");
    TORCH_CHECK(store.dim() == 3 && store.size(2) == m.slot_bytes,
                "store must be (rows, slots, ", m.slot_bytes, ")");
    TORCH_CHECK(store.scalar_type() == torch::kUInt8, "store must be uint8");
    TORCH_CHECK(entry_pos.scalar_type() == torch::kInt32 && dst_row.scalar_type() == torch::kInt32
                    && dst_slot.scalar_type() == torch::kInt32,
                "entry_pos / dst_row / dst_slot must be int32");
    TORCH_CHECK(valid.scalar_type() == torch::kUInt8, "valid must be uint8");

    const int entries = (int)pool_kv.size(0);
    if (entries == 0) {
        return;
    }
    cudaStream_t stream = c10::cuda::getCurrentCUDAStream();
    v.launch(0, dim3(entries), dim3(m.threads), 0, stream,
             (const float*)pool_kv.data_ptr<float>(), (const float*)pool_score.data_ptr<float>(),
             (const float*)norm_weight.data_ptr<float>(),
             (const float*)cos_table.data_ptr<float>(), (const float*)sin_table.data_ptr<float>(),
             (const int*)entry_pos.data_ptr<int>(), (const int*)dst_row.data_ptr<int>(),
             (const int*)dst_slot.data_ptr<int>(),
             (const unsigned char*)valid.data_ptr<unsigned char>(),
             store.data_ptr<unsigned char>(), (long)store.stride(0), (long)store.stride(1),
             (float)eps);
}

inline void rope_hadamard_fp4(const Rhfp4Variant& v, const torch::Tensor& q,
                              const torch::Tensor& cos_table, const torch::Tensor& sin_table,
                              const torch::Tensor& positions, const torch::Tensor& out)
{
    const TkvRhfp4Meta& m = v.m;
    TORCH_CHECK(q.dim() == 3 && q.size(2) == m.dim, "q must be (tokens, heads, ", m.dim,
                ")");
    TORCH_CHECK(q.sizes() == out.sizes() && q.scalar_type() == out.scalar_type(),
                "out must match q");
    TORCH_CHECK(q.is_contiguous() && out.is_contiguous(), "q and out must be contiguous");
    TORCH_CHECK(cos_table.size(-1) == m.rope && sin_table.size(-1) == m.rope,
                "the rope tables must be (positions, ", m.rope, ")");
    TORCH_CHECK(positions.scalar_type() == torch::kInt32, "positions must be int32");
    TORCH_CHECK(positions.numel() == q.size(0), "positions must have one entry per token");
    if (m.bf16) {
        TORCH_CHECK(q.scalar_type() == torch::kBFloat16, "this build takes bf16 q");
    } else {
        TORCH_CHECK(q.scalar_type() == torch::kFloat32, "this build takes fp32 q");
    }

    const int num_heads = (int)q.size(1);
    const int num_rows = (int)(q.size(0) * q.size(1));
    if (num_rows == 0) {
        return;
    }
    const int blocks = (num_rows + m.rows_per_block - 1) / m.rows_per_block;
    cudaStream_t stream = c10::cuda::getCurrentCUDAStream();
    v.launch(0, dim3(blocks), dim3(m.block), 0, stream, (const void*)q.data_ptr(),
             (const float*)cos_table.data_ptr<float>(), (const float*)sin_table.data_ptr<float>(),
             (const int*)positions.data_ptr<int>(), out.data_ptr(), num_rows, num_heads);
}

}  // namespace tkv_aux
