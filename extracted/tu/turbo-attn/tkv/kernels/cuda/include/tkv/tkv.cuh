// SPDX-License-Identifier: Apache-2.0
// Turbo Attention — TurboQuant KV cache compression for LLM inference.
//
// Single include header. Framework-agnostic CUDA primitives.
// Use in any attention kernel (FlashInfer, flash-attn, etc.) to add
// native TQ dequantization support.
//
// Usage:
//   #include <tkv/tkv.cuh>
//   using namespace tkv;
//
//   // Standalone dequant:
//   TqDequantRawLauncher<half, 4>(packed, norms, centroids, output, ...);
//
//   // Paged KV for attention:
//   paged_kv_tq<half, int32_t, 4> kv(...);
//   kv.decompress_to_smem(is_key, page_iter, head, entry, dim, smem);
#pragma once

#include "tq_unpack.cuh"
#include "tq_norm.cuh"
#include "tq_wht.cuh"
#include "tq_dequant.cuh"
#include "tq_paged.cuh"
#include "tq_inline.cuh"
