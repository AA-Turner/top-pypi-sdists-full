# SPDX-License-Identifier: Apache-2.0
"Configuration flags for codec and decode kernels."

from __future__ import annotations

from tkv._config_mma import MMA_FLAG_SPECS
from tkv._config_parsers import (
    FlagSpec,
    _parse_bool,
    _parse_bool_permissive,
    _parse_not_zero,
    _parse_str_stripped,
    _spec,
)

KERNEL_FLAG_SPECS: dict[str, FlagSpec] = {
    "k_nc": _spec(
        "TKV_K_NC",
        True,
        "bool",
        "K-side norm-correction: bake 1/||centroid|| into the stored norm "
        "so dequant is one multiply. Off → A/B baseline.",
        _parse_bool,
    ),
    "fuse_qrot": _spec(
        "TKV_FUSE_QROT",
        True,
        "bool",
        "Fuse the Q rotation into the attention prologue. Off → separate "
        "rotation launch. Unknown value fails soft to off.",
        _parse_bool_permissive,
    ),
    "calibration_basis": _spec(
        "TKV_CALIBRATION_BASIS",
        "",
        "str",
        "Which basis of the calibration store to serve (e.g. 'hadamard' or "
        "'oscar:04341905d8'). Within a basis the entry serving each width follows "
        "from the codec rule. Empty is enough only when the store has exactly one "
        "basis; otherwise the boot refuses and lists what is present.",
        _parse_str_stripped,
    ),
    "rotation_accum": _spec(
        "TKV_ROTATION_ACCUM",
        "",
        "str",
        "Diagnostic-only, opt-in, default off. 'fp32' upcasts the rotation "
        "matmul's accumulation to fp32 before casting back to the caller's "
        "dtype. A re-verification knob, not a served-accuracy lever.",
        _parse_str_stripped,
    ),
    "rotate_q_rows_kernel": _spec(
        "TKV_ROTATE_Q_ROWS_KERNEL",
        False,
        "bool",
        "Pre-rotate the query by our own row-wise Triton matmul (fp32 accumulation, one rounding to the "
        "activation dtype) in place of the library GEMM `torch.matmul(q, k_R)`: a decode or verify step "
        "launches no vendor GEMM for it, one launch per attention visit. Not the library's bits: an "
        "output can sit one ulp away. DEFAULT OFF until the released pin is measured on against off "
        "(step time, KL to a bf16 reference); =1 turns it on.",
        _parse_bool,
    ),
    "fresh_diagonal": _spec(
        "TKV_FRESH_DIAGONAL",
        True,
        "bool",
        "Continuation-prefill 'fresh diagonal': current chunk attends its own "
        "fresh K/V in the codec basis, only PAST KV read from the codes — "
        "closer to bf16. The fresh chunk is bf16, or s8 on the pre-decoded "
        "int8 build (TKV_PREFILL_INT8_FRESH_S8). DEFAULT "
        "ON: one hybrid-loader launch, no extra kernel over unified; "
        "=0 restores unified.",
        _parse_not_zero,
    ),
    "vec_dequant": _spec(
        "TKV_VEC_DEQUANT",
        "1",
        "choice",
        "Decode dequant path: '1' vectorised, '0' the slower scalar path (A/B and debugging).",
        _parse_str_stripped,
        choices=("0", "1"),
    ),
    "decode_smem_half": _spec(
        "TKV_DECODE_SMEM_HALF",
        "1",
        "choice",
        "Single-token codec decode SMEM K/V tile dtype: '1' fp16, '0' fp32 (A/B baseline).",
        _parse_str_stripped,
        choices=("0", "1"),
    ),
    "decode_reduce_nchunk": _spec(
        "TKV_DECODE_REDUCE_NCHUNK",
        "4",
        "choice",
        "Head-dim chunk parallelism for the single-token split-K phase-2 "
        "reduce (must divide head_dim/32); numerics identical for any value.",
        _parse_str_stripped,
        choices=("1", "2", "4", "8"),
    ),
    "decode_prefetch": _spec(
        "TKV_DECODE_PREFETCH",
        "1",
        "choice",
        "Register-prefetch software pipeline for the single-token codec "
        "staging loop: '1' on, '0' off. Numerically identical.",
        _parse_str_stripped,
        choices=("0", "1"),
    ),
    "decode_hpw": _spec(
        "TKV_DECODE_HPW",
        "",
        "choice",
        "Query heads per warp in the single-token split-K decode. Empty "
        "(default): the autotune table picks it per (batch, bucket) cell, "
        "and an untuned call runs one warp per head. '1', '2' or '4' pins "
        "every build to that many heads per warp sharing each staged K/V "
        "element (numerically identical). '8' pins the tensor-core body "
        "(see TKV_DECODE_MMA) where a build can run it. '1', '2' and '4' (the "
        "SIMT body, being retired) are scheduled for removal (#1904): they "
        "still work this release, and the next minor release refuses them.",
        _parse_str_stripped,
        choices=("", "1", "2", "4", "8"),
    ),
    **MMA_FLAG_SPECS,
    "decode_mma_direct": _spec(
        "TKV_DECODE_MMA_DIRECT",
        "1",
        "choice",
        "Tensor-core single-token decode, at every K and V width: '1' "
        "(default) builds the mma fragments straight from the cp.async code "
        "ring, with no fp16 staging tile; '0' dequantises each 16-token "
        "sub-tile into that tile and reads it back with ldmatrix. "
        "Bit-identical.",
        _parse_str_stripped,
        choices=("0", "1"),
    ),
    "decode_balance": _spec(
        "TKV_DECODE_BALANCE",
        True,
        "bool",
        "Length-balanced split-K for the tensor-core single-token decode: "
        "on (default), a batch's KV is cut into chunks in proportion to each "
        "sequence's length (the step's work list, built once per step and "
        "shared by every layer), so a long sequence among short ones gets "
        "CTAs in proportion to its bytes; a batch of equal "
        "lengths gets the tuned split count per sequence, as off. The "
        "planned reduce merges each sequence's chunks (a one-split launch, "
        "which has no reduce launch: the sequence's last CTA). "
        "Off: the tuned count of splits for every sequence. Stood down under "
        "TKV_ACCEPT_INVARIANT and TKV_DECODE_BATCH_INVARIANT (a sequence's "
        "chunks then depend on the rest of the batch).",
        _parse_bool,
    ),
    "decode_headpack": _spec(
        "TKV_DECODE_HEADPACK",
        "0",
        "choice",
        "Head-packed phase 1 for the single-token codec decode: one warp per "
        "split for all of a KV head's query heads. '1' on where the build "
        "qualifies, '0' (default) off. Numerically identical. A SIMT-body "
        "variant, being retired with it. '1' is scheduled for removal "
        "(#1904): it still works this release, and the next minor release "
        "refuses it.",
        _parse_str_stripped,
        choices=("0", "1"),
    ),
    "log_resolved_splits": _spec(
        "TKV_LOG_RESOLVED_SPLITS",
        False,
        "bool",
        "Print the split-K geometry each decode dispatch launches, once per "
        "distinct (loader, batch, seq bucket), pre-CUDA-graph. Diagnostic only.",
        _parse_bool,
    ),
    "pgmeta_hoist": _spec(
        "TKV_PGMETA_HOIST",
        True,
        "bool",
        "Compute the paged-KV CSR (indptr/indices/lpl) once per STEP (first "
        "layer stamps it; later layers reuse) instead of once per layer. Off "
        "→ per-layer recompute (rollback valve; numerically "
        "identical).",
        _parse_bool,
    ),
}
