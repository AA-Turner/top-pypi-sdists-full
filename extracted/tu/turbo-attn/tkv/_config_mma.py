# SPDX-License-Identifier: Apache-2.0
"Registry fragment for tensor-core decode and verification configuration flags."

from __future__ import annotations

from tkv._config_parsers import (
    FlagSpec,
    _parse_bool,
    _parse_int,
    _parse_str_stripped,
    _spec,
)


def _mixed_route(raw, default):
    mode = default if raw is None or raw == "" else str(raw).strip().lower()
    if mode not in ("off", "on"):
        raise ValueError("expected off or on")
    return mode


def _parse_mla_decode_splits(raw, default):
    value = _parse_int(raw, default)
    if value is not None and value < 1:
        raise ValueError("TKV_MLA_DECODE_SPLITS must be a positive integer")
    return value


MMA_FLAG_SPECS: dict[str, FlagSpec] = {
    "mla_decode_splits": _spec(
        "TKV_MLA_DECODE_SPLITS",
        None,
        "int",
        "Fixed split count for single-token MLA decode, including CUDA graph replay. "
        "Unset uses the geometry heuristic. An explicit kernel num_splits takes precedence.",
        _parse_mla_decode_splits,
    ),
    "decode_mma": _spec(
        "TKV_DECODE_MMA",
        "",
        "choice",
        "The tensor-core decode body (mma.sync; the autotune's heads-per-warp "
        "8). Empty (default): it is the decode path -- the autotune times it "
        "beside the SIMT walk per cell, a call with no table serves it, and "
        "the MLA / latent-MQA decode runs it. '1' pins it; '0' keeps every "
        "build on the SIMT body. A build it cannot run declines by name to "
        "the SIMT body: GQA above 16, head_dim outside 64/128/256/512, "
        "TKV_ACCEPT_INVARIANT / TKV_TILE_WIDTH_INVARIANT unless verify runs "
        "the tensor-core body too. '0' keeps decode on the SIMT body, which "
        "is being retired, and is scheduled for removal (#1904): it still "
        "works this release, and the next minor release refuses it.",
        _parse_str_stripped,
        choices=("", "0", "1"),
    ),
    "verify_mma": _spec(
        "TKV_VERIFY_MMA",
        "1",
        "choice",
        "Tensor-core body for the MTP verify kernel (the single-token "
        "tensor-core body's helpers, every verify row one more mma column "
        "block over the same staged sub-tile) where a build can run it -- "
        "the same builds TKV_DECODE_MMA describes. '1' (default) on, '0' the "
        "SIMT per-row loops. Under TKV_ACCEPT_INVARIANT the single-token "
        "decode follows this choice, so a verify row and the decode of its "
        "token run the same body and stay bit-identical. '0' (the SIMT body, "
        "being retired) is scheduled for removal (#1904): it still "
        "works this release, and the next minor release refuses it.",
        _parse_str_stripped,
        choices=("0", "1"),
    ),
    "mma_precision": _spec(
        "TKV_MMA_PRECISION",
        "fast",
        "choice",
        "Arithmetic of the tensor-core decode and MTP verify bodies (both, "
        "so an accept-invariant pair stays bit-identical in either mode). "
        "'fast' (default): Q.K^T accumulates 16-dim chunks in the tensor "
        "core; P.V is exact's (P split into fp16 hi + lo, fp32 accumulate), "
        "P scaled per tile; its output is held to the SIMT body's error, its "
        "LSE to a fifth or less of the int8 prefill route's. 'exact': 8-dim "
        "chunks summed in an error-free tree and P split into fp16 hi + lo, "
        "at or below the fp32 SIMT body's error. Read once at import; part of every "
        "tensor-core build's name.",
        _parse_str_stripped,
        choices=("fast", "exact"),
    ),
    "verify_mma_max_k": _spec(
        "TKV_VERIFY_MMA_MAX_K",
        None,
        "int",
        "Speculative-token counts up to which an MTP verify block of the codec "
        "cache stays on the split-K kernel's tensor-core body instead of the "
        "Turbo prefill kernel's routes (TKV_MTP_PREFILL_SPLIT), where the build "
        "runs that body (TKV_VERIFY_MMA) and the verify is a chain. Unset "
        "(default): the crossover timed for the GPU architecture "
        "(tkv.kernels.turbo_attn_decode._VERIFY_MMA_MAX_K_BY_ARCH, per head dim), "
        "0 on one not yet timed. 0 sends every verify block to the prefill "
        "route. benchmarks/bench_verify_routes.py times both routes per cell. "
        "TKV_VERIFY_ROUTE=mma|prefill overrides it.",
        _parse_int,
    ),
    "mixed_verify_split": _spec(
        "TKV_MIXED_VERIFY_SPLIT",
        "on",
        "choice",
        "Mixed verification attention: off keeps one batch, on separates eligible rows. "
        "Serving engines can select either route for each declared mixed batch.",
        _mixed_route,
        choices=("off", "on"),
    ),
    "verify_route": _spec(
        "TKV_VERIFY_ROUTE",
        "auto",
        "choice",
        "Route of a chain MTP verify block of the codec cache when "
        "TKV_MTP_PREFILL_SPLIT hands the verify band to the Turbo prefill "
        "kernel. 'auto' (default): the tensor-core verify up to the timed "
        "crossover (TKV_VERIFY_MMA_MAX_K), the prefill route past it. 'mma': "
        "every width on the split-K kernel's tensor-core verify; a layer whose "
        "verify that body cannot run fails loud at its first verify instead of "
        "falling back. 'prefill': every width on the prefill route. Each "
        "layer geometry logs the route it takes and why, once.",
        _parse_str_stripped,
        choices=("auto", "mma", "prefill"),
    ),
    "mma_layout_strict": _spec(
        "TKV_MMA_LAYOUT_STRICT",
        True,
        "bool",
        "Refuse (MmaCacheLayoutError) a call whose KV cache the tensor-core "
        "decode / verify body cannot copy in 16-byte chunks. Default on. "
        "'0' runs such a call on the SIMT body with a warning and the "
        "*_mma_layout_fallback counter (tkv.kernels.mma_stats) instead; "
        "deprecated (#1904), as the SIMT body is being retired. A cache "
        "built with fused_cs_layout always qualifies.",
        _parse_bool,
    ),
    "verify_tile_strict": _spec(
        "TKV_VERIFY_TILE_STRICT",
        True,
        "bool",
        "Refuse (VerifyMmaTileError) a verify the tensor-core body is routed to "
        "but cannot run at its tile_tokens. Default on: an unexpected decline "
        "fails loud at its first verify instead of quietly taking the SIMT body. "
        "'0' is the opt-in that runs the SIMT verify with a warning and the "
        "verify_mma_tile_fallback counter (tkv.kernels.mma_stats); deprecated "
        "(#1904), as the SIMT body is being retired. TKV_VERIFY_ROUTE=mma "
        "refuses regardless.",
        _parse_bool,
    ),
    "latent_mma_dev": _spec(
        "TKV_LATENT_MMA_DEV",
        "",
        "str",
        "Development override of the MLA / latent-MQA tensor-core decode body's "
        'shape, "P,K8,S" (dim slices per head group, 8-dim Q.K^T chunks, ring '
        "stages; an optional fourth integer sets the resident-score count). "
        "Empty: the header defaults. Carried in the kernel cache name, so builds "
        "never alias. Kernel-tuning use only.",
        _parse_str_stripped,
    ),
}
