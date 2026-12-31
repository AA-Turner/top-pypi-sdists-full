# SPDX-License-Identifier: Apache-2.0
"Typed registry and accessors for TKV environment flags."

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from typing import Any

from tkv import errors
from tkv._config_jit import JIT_FLAG_SPECS as _JIT_FLAG_SPECS
from tkv._config_jit import PUBLIC_KERNEL_STORE_URL
from tkv._config_kernel import KERNEL_FLAG_SPECS as _KERNEL_FLAG_SPECS
from tkv._config_mtp import MTP_FLAG_SPECS as _MTP_FLAG_SPECS

# ── Typed parsers + FlagSpec (split to tkv/_config_parsers.py) ──────
# Re-exported here so ``from tkv.config import _parse_bool`` etc. keep
# working; the registry below is the only consumer in-tree.
from tkv._config_parsers import (  # noqa: F401
    _TRUTHY,
    TKV_MAX_BITS,
    TKV_MIN_BITS,
    FlagSpec,
    TkvBits,
    _parse_bits_declaration,
    _parse_bool,
    _parse_bool_permissive,
    _parse_bool_truthy,
    _parse_calibration_mode,
    _parse_float,
    _parse_int,
    _parse_int_safe,
    _parse_log_level,
    _parse_not_zero,
    _parse_o_proj_fold,
    _parse_str,
    _parse_str_stripped,
    _spec,
    parse_asymmetric_bits,
    parse_tkv_bits,
)
from tkv._config_prefill import PREFILL_FLAG_SPECS as _PREFILL_FLAG_SPECS
from tkv._config_ring import RING_FLAG_SPECS as _RING_FLAG_SPECS
from tkv._config_solver import SOLVER_FLAG_SPECS as _SOLVER_FLAG_SPECS
from tkv._config_stability import STABILITY as _STABILITY

# Ordered registry. One entry per TKV_* knob tkv owns. ``field_name``
# (the dict key) is the attribute exposed on :class:`TkvFlags`.
_REGISTRY: dict[str, FlagSpec] = {
    # ── bit-width / calibration declaration ──────────────────────────
    "bits": _spec(
        "TKV_BITS",
        "",
        "str",
        "Declared KV bit-width. Int = uniform K=V; float = smart-mix bpe "
        "(needs TKV_CALIBRATION_FILE); k<K>v<V> = per-side widths. Validated "
        "when the flags are read, by parse_tkv_bits.",
        _parse_bits_declaration,
    ),
    "calibration_file": _spec(
        "TKV_CALIBRATION_FILE",
        "",
        "str",
        "Path to the calibration file: the per-layer centroids and scales, and "
        "for smart-mix the per-layer allocation it records at each calibrated "
        "budget.",
        _parse_str_stripped,
    ),
    "calibration": _spec(
        "TKV_CALIBRATION",
        "",
        "str",
        "Empty: a served tkv model always runs calibrated, from TKV_CALIBRATION_FILE, the "
        "store that ships for the model or the one cached for it, else one fitted in process "
        "at boot (TKV_AUTO_CALIBRATE); a boot that can do none of these is refused. `none` "
        "states expressly that this deployment serves the uncalibrated codec, and logs a "
        "warning at every boot.",
        _parse_calibration_mode,
    ),
    "smartmix_verdicts": _spec(
        "TKV_SMARTMIX_VERDICTS",
        "",
        "str",
        "Directory of the server-local smart-mix cache: the proxy table and race "
        "verdicts an engine that calibrates live records per (model, store, basis, "
        "tkv). Empty: only the store's own are consulted.",
        _parse_str_stripped,
    ),
    "forced_allocation": _spec(
        "TKV_FORCED_ALLOCATION",
        "",
        "str",
        'Experiment only: path to a JSON per-layer allocation ({"bpe": <float>, '
        '"layers": {"<layer>": [k, v]}}) served for the fractional TKV_BITS it '
        "names INSTEAD of the store's calibration verdict. Logged as a forced "
        "allocation; never labelled a calibration result.",
        _parse_str_stripped,
    ),
    "calibration_cache": _spec(
        "TKV_CALIBRATION_CACHE",
        "",
        "str",
        "Base dir for auto-discovering a bundle "
        "(<dir>/<model>_v<SCHEMA_VERSION>.json). Empty → ~/.cache/tkv/allocations.",
        _parse_str_stripped,
    ),
    "calibration_corpus_dir": _spec(
        "TKV_CALIBRATION_CORPUS_DIR",
        "",
        "str",
        "Directory containing the explicitly prepared real calibration corpus. "
        "Empty → ${HF_HOME:-~/.cache/huggingface}/turbo-attn/calibration/real-corpus-v2 "
        "when prepared there, else ${TKV_SHARED_CORPUS_ROOT}/real-corpus-v2 when set "
        "and present.",
        _parse_str_stripped,
    ),
    "calibration_shared_corpus_root": _spec(
        "TKV_SHARED_CORPUS_ROOT",
        "",
        "str",
        "Optional shared read-only parent directory holding a pre-fetched "
        "real-corpus-v2 calibration corpus. Checked only when TKV_CALIBRATION_CORPUS_DIR "
        "is unset and no local corpus exists.",
        _parse_str_stripped,
    ),
    "auto_calibrate_model": _spec(
        "TKV_AUTO_CALIBRATE_MODEL",
        "",
        "str",
        "The model to fit a calibration from at boot, when it differs from the one "
        "the engine is started with (a path or hub id). Empty: the served model.",
        _parse_str_stripped,
    ),
    "auto_calibrate": _spec(
        "TKV_AUTO_CALIBRATE",
        True,
        "bool",
        "Fit a calibration from the live model at boot when no TKV_CALIBRATION_FILE is "
        "given and no store ships for the model. 0 disables it: such a boot is then "
        "refused, naming TKV_CALIBRATION_FILE and TKV_CALIBRATION=none as the ways out.",
        _parse_bool,
    ),
    # ── rotation / scale ablations ───────────────────────────────────
    "disable_prescale": _spec(
        "TKV_DISABLE_PRESCALE",
        False,
        "bool",
        "Neutralise the per-channel pre-scale + R-fold (scales→1.0). "
        "Ablation only; degrades accuracy.",
        _parse_bool,
    ),
    "disable_hybrid_review": _spec(
        "TKV_DISABLE_HYBRID_REVIEW",
        False,
        "bool",
        "Skip the padded-slot hybrid-block review for mixed full/SWA layouts. Debug rollback only.",
        _parse_bool,
    ),
    "per_layer_slots": _spec(
        "TKV_PER_LAYER_SLOTS",
        True,
        "bool",
        "Smart-mix only: size each layer's KV slot at its OWN (k,v) widths, "
        "not the allocation max — the equal-byte guarantee depends on it. 0 "
        "falls back on engines that ignore aggregated_layer_count.",
        _parse_bool,
    ),
    # ── engine / dispatch selection ──────────────────────────────────
    "engine": _spec(
        "TKV_ENGINE",
        "",
        "str",
        "Force the attention engine. '' (auto) / 'native_tq' / "
        "'cuda_standalone' select the split-K CUDA decode + Turbo "
        "split-D prefill path on NVIDIA GPUs; 'triton' forces the "
        "portable pure-Triton rotation + compressed attention tier "
        "(auto-selected on non-CUDA accelerators such as ROCm/XPU).",
        _parse_str,
        choices=("", "native_tq", "cuda_standalone", "triton"),
    ),
    "first_chunk_raw": _spec(
        "TKV_FIRST_CHUNK_RAW",
        True,
        "bool",
        "Allow the first-chunk raw-bf16 attend: a first prompt chunk has no "
        "quantized history, so it attends its own bf16 K/V directly (the "
        "turbo_attn_cute_bypass kernel). Off → always go through the codec. "
        "Unrelated to the `tkv-bypass` KV-cache dtype, which stores the whole "
        "cache unquantized.",
        _parse_bool,
    ),
    # ── codec / kernel toggles (tkv/_config_kernel.py) ──────────────
    **_KERNEL_FLAG_SPECS,
    # ── autotune ─────────────────────────────────────────────────────
    "autotune_splits": _spec(
        "TKV_AUTOTUNE_SPLITS",
        True,
        "bool",
        "Use the autotuned num_splits table for native decode. Off → static formula, "
        "frozen for the process (the same pick a first decode inside CUDA-graph capture "
        "gets when no table exists). The static pick does not know the sliding window: a "
        "sliding-window layer then runs the full-attention split-K kernel under the window "
        "mask instead of the SWA-aware one.",
        _parse_bool,
    ),
    "warm_autotune_full": _spec(
        "TKV_WARM_AUTOTUNE_FULL",
        False,
        "bool",
        "Warm every batch at every autotune seq-len bucket. Off, buckets "
        "above 16384 are warmed for a lone sequence only. On → better "
        "long-context batched picks, slower cold-boot warm-tune (watchdog "
        "risk).",
        _parse_not_zero,
    ),
    "first_use_tuning": _spec(
        "TKV_FIRST_USE_TUNING",
        True,
        "bool",
        "Let the first launch of a shape without a split table read it from disk, or time it "
        "on the card. Off: that launch takes the built-in split, which is counted and logged "
        "once per shape. An engine turns it off when it starts to serve, after its warm, and "
        "on again while it warms another model.",
        _parse_bool,
    ),
    "autotune_force_resweep": _spec(
        "TKV_AUTOTUNE_FORCE_RESWEEP",
        False,
        "bool",
        "Disable the trusted-prior fast path: a boot whose exact compiled "
        "kernel has no cached table always falls back to a REAL timing "
        "sweep, even when a same-surface prior (same GPU, shapes, sw, "
        "loader — see warm_start_incumbents) already covers every needed "
        "cell. Off (default) → trust that prior and skip the sweep; the "
        "existing _RECONTEST_GENERATIONS staleness ceiling still forces a "
        "real sweep once a held cell's prior goes stale. On → re-verify "
        "with real kernel launches on every kernel-identity change.",
        _parse_bool,
    ),
    "autotune_max_batch": _spec(
        "TKV_AUTOTUNE_MAX_BATCH",
        0,
        "int",
        "Cap the decode split-K autotune batch grid at the deployment's max "
        "concurrent sequences (one rung above is kept so nearest-batch lookup "
        "stays covered). 0 = uncapped. Serving engines set this from "
        "--max-batch so boot never sweeps unreachable batch cells.",
        _parse_int_safe,
    ),
    "autotune_max_context": _spec(
        "TKV_AUTOTUNE_MAX_CONTEXT",
        0,
        "int",
        "Cap the decode split-K autotune seq-len buckets at the deployment's "
        "max context: every bucket below it plus the first that covers it. "
        "0 = unknown, keep the ladder. Serving engines set this from their "
        "max model length so neither the boot warm-tune nor the lazy "
        "first-decode sweep times buckets no request can reach. A "
        "max_context_len passed to warm_autotune wins; "
        "TKV_WARM_AUTOTUNE_BUCKETS overrides both.",
        _parse_int_safe,
    ),
    "profile_attention": _spec(
        "TKV_PROFILE_ATTENTION",
        True,
        "bool",
        "vLLM only: run the attention kernels' own worst launch (the sweep ladder's largest decode "
        "batch x splits and one prefill chunk of max_num_batched_tokens) inside the engine's "
        "memory-profiling pass, so the KV pool is sized around the partials and scratch they "
        "allocate. The engine's dummy forward skips attention and would otherwise never see them. "
        "Off → the pool is sized from the dummy forward alone.",
        _parse_bool,
    ),
    "warm_autotune_buckets": _spec(
        "TKV_WARM_AUTOTUNE_BUCKETS",
        "",
        "str",
        "Comma-separated subset of _AUTOTUNE_SEQ_LEN_BUCKETS to warm-sweep, "
        "overriding both the trimmed default and TKV_WARM_AUTOTUNE_FULL. "
        "For a caller that knows its own workload's real seq_len "
        "distribution ahead of time (e.g. a fixed calibration/eval corpus) "
        "and wants to skip buckets that corpus provably never touches. "
        "Empty = unset, falls through to the existing full/trimmed toggle. "
        "Every value must be one of _AUTOTUNE_SEQ_LEN_BUCKETS — dispatch's "
        "_seq_len_bucket() only ever resolves a runtime seq_len to one of "
        "those 6 fixed values, so an off-list bucket would sweep cells "
        "dispatch can never select and never cover the ones it does. A "
        "request landing in a bucket you chose to skip does NOT error: "
        "_select_picks falls back to the nearest bucket actually swept, "
        "refined by the length-aware splits heuristic — it is a quality "
        "risk (a possibly-suboptimal tile_tokens/min_blocks_per_sm pick "
        "for that size class), never a crash or a slow-path fallback. Skip "
        "a bucket only when you have checked your real traffic does not "
        "need its own tuned cell.",
        _parse_str_stripped,
    ),
    "build_arch": _spec(
        "TKV_BUILD_ARCH",
        "",
        "str",
        "Explicit CUDA target arch(es) for JIT kernel builds (overrides "
        "TORCH_CUDA_ARCH_LIST). Empty = derive from the active device.",
        _parse_str_stripped,
    ),
    "no_jit": _spec(
        "TKV_NO_JIT",
        False,
        "bool",
        "Forbid JIT kernel compilation at serve time: a missing precompiled "
        "kernel raises instead of compiling. Set after warming.",
        _parse_bool,
    ),
    "jit_lineinfo": _spec(
        "TKV_JIT_LINEINFO",
        False,
        "bool",
        "Compile JIT kernels with nvcc -lineinfo so ncu --import-source "
        "attributes counters to CUDA source lines. Codegen-neutral; cache name "
        "gains '_li' so builds never alias. Diagnostic only.",
        _parse_bool,
    ),
    **_JIT_FLAG_SPECS,
    **_MTP_FLAG_SPECS,
    **_RING_FLAG_SPECS,
    "cache_dir": _spec(
        "TKV_CACHE_DIR",
        "",
        "str",
        "User-cache base for tkv (autotune tables, kernels). Empty → "
        "$XDG_CACHE_HOME/tkv or ~/.cache/tkv.",
        _parse_str,
    ),
    "tune_dir": _spec(
        "TKV_TUNE_DIR",
        "",
        "str",
        "Autotune split TABLES only — shareable, unlike TKV_CACHE_DIR's "
        "ABI-bound artifacts. One dir = one table per fingerprint; see "
        "_autotune_cache._default_tune_dir. Empty -> TKV_CACHE_DIR/splits-tune.",
        _parse_str,
    ),
    "kv_tile_tokens": _spec(
        "TKV_KV_TILE_TOKENS",
        0,
        "int",
        "Override KV tile tokens per CTA in the splits formula. 0 = use "
        "the kernel-tied compiled default.",
        _parse_int_safe,
    ),
    "reference_seq_len": _spec(
        "TKV_REFERENCE_SEQ_LEN",
        0,
        "int",
        "Reference seq_len for the static splits formula (kept fixed for "
        "CUDAGraph determinism). 0 = compiled default.",
        _parse_int_safe,
    ),
    "decode_length_heuristic": _spec(
        "TKV_DECODE_LENGTH_HEURISTIC",
        True,
        "bool",
        "Apply the length-aware refinement on top of the autotune splits "
        "pick. Off → raw table pick (A/B).",
        _parse_not_zero,
    ),
    "mtp_decode_splits": _spec(
        "TKV_MTP_DECODE_SPLITS",
        0,
        "int",
        "Force MTP decode num_splits, bypassing the table. 0 / unset = autotune or static.",
        _parse_int_safe,
    ),
    "decode_batch_invariant": _spec(
        "TKV_DECODE_BATCH_INVARIANT",
        False,
        "bool",
        "Key the single-token decode pick on a fixed reference batch instead "
        "of the served batch. ON buys bit-identical decode output at every "
        "concurrency: num_splits and tile_tokens both set the grouping of a "
        "non-associative fp32 reduction, so a per-batch pick makes greedy "
        "output a function of who else is on the server. ON costs throughput "
        "-- each (batch, seq_len bucket) cell is served a pick that is not "
        "its own measured optimum. OFF (the default) serves each batch its "
        "own measured pick: the fast path, not reproducible across "
        "concurrency. benchmarks/decode_tune_sweep.py measures the gap on "
        "the rig you are deciding for.",
        _parse_bool,
    ),
    "decode_pick_batch": _spec(
        "TKV_DECODE_PICK_BATCH",
        0,
        "int",
        "Reference batch the decode pick is keyed on when "
        "decode_batch_invariant is set. 0 / unset = "
        "autotune._INVARIANT_PICK_BATCH_DEFAULT.",
        _parse_int_safe,
    ),
    "tile_width_invariant": _spec(
        "TKV_TILE_WIDTH_INVARIANT",
        False,
        "bool",
        "Serve ONE tile_tokens to the single-token decode kernel and to MTP "
        "verify: one shared ladder (4, 8, 16), one width per seq-len bucket. "
        "ON buys decode/verify bit-identity on the tile axis, which is what "
        "speculative decoding's losslessness guarantee rests on -- "
        "tile_tokens sets the width of the tile phase-1 folds into (m, d, o) "
        "with a single rescale, so two widths are two different fp32 "
        "reductions of the same tokens. ON costs throughput: the collapse "
        "lands both sides on one width, so a side whose own optimum is off "
        "the shared ladder gives it up. Where no sweep ran, ON instead snaps "
        "the closed form's preference onto the ladder, which is a different "
        "and larger cost. OFF (the default) serves each side the width it "
        "resolved for itself and is the faster of the two, but is NOT "
        "automatically each side's optimum -- the closed form's preference "
        "and the measured optimum can disagree. "
        "benchmarks/decode_tune_sweep.py measures both on the rig you are "
        "deciding for. TKV_ACCEPT_INVARIANT is the stronger hammer -- it "
        "pins the split-K, reduce and tile axes together.",
        _parse_bool,
    ),
    "accept_invariant": _spec(
        "TKV_ACCEPT_INVARIANT",
        False,
        "bool",
        "Pin decode and verify to one split-K config (single partition, "
        "sequential KV walk, single-warp reduce) instead of autotuning per "
        "shape, so a token's output is bit-identical either way and greedy "
        "acceptance stops flipping on ties. Costs split-K parallelism. A chain "
        "verify of up to the split-K kernel's ceiling (mtp.max_block_m) runs on "
        "that kernel whatever TKV_MTP_PREFILL_SPLIT says, since the prefill "
        "kernel's arithmetic is not pinned; a wider block, or a tree verify, "
        "runs on the prefill kernel and is not covered (warned once by name). The "
        "pin OVERRIDES the autotune table's splits/tile answer at launch "
        "(turbo_attn_decode.accept_invariant_pins), so it keys its own "
        "tables: on and off land on different fingerprints and neither ever "
        "reads a table swept under the other.",
        _parse_bool,
    ),
    "accept_invariant_splits": _spec(
        "TKV_ACCEPT_INVARIANT_SPLITS",
        1,
        "int",
        "Split-K partitions to fix when accept_invariant is on. Must be 1 — "
        "the only batch/tile-invariant count; above 1 the per-split token "
        "boundaries shift with verify block_m and K+1 verify stops matching "
        "the M=1 decode. Other values are rejected (fail loud).",
        _parse_int_safe,
    ),
    "mtp_autotune_splits": _spec(
        "TKV_MTP_AUTOTUNE_SPLITS",
        True,
        "bool",
        "Use the measured split tables for MTP verify — the decode split-K "
        "table and the Turbo prefill verify table alike. Off → closed forms.",
        _parse_bool,
    ),
    "mtp_decode_block_m_max": _spec(
        "TKV_MTP_DECODE_BLOCK_M_MAX",
        128,
        "int",
        "Routing threshold: MTP verify chunks with block_m (= K+1) at or "
        "below this stay on split-K decode, above it fall back to the Turbo "
        "prefill kernel. Floored to the split-K kernel's block_m ceiling (12) so no kernel-capable "
        "verify shape is routed to prefill.",
        _parse_int,
    ),
    "page_size": _spec(
        "TKV_PAGE_SIZE",
        0,
        "int",
        "Explicit TKV codec KV-cache page size on a ``--kv-cache-dtype tkv`` "
        "SGLang run. 0 = unset (``--page-size`` if given, else 16 for the paged codec "
        "cache; MLA stays token-level); {1,16,32,64,128} forces that page. "
        "Ignored on vLLM (a warning says so); there the engine's --block-size decides.",
        _parse_int,
    ),
    "mtp_reduce_nwarps": _spec(
        "TKV_MTP_REDUCE_NWARPS",
        8,
        "int",
        "Warps per CTA for the MTP phase-2 split-K reduce when the reduce "
        "grid underfills the GPU. Higher hides partial-buffer read latency at "
        "low batch; re-associates the inter-warp sum (<=1 bf16 ULP drift).",
        _parse_int,
    ),
    "mtp_reduce_wave_threshold": _spec(
        "TKV_MTP_REDUCE_WAVE_THRESHOLD",
        4,
        "int",
        "SM-wave multiple below which the multi-warp MTP reduce engages: the "
        "wide reduce is used while reduce_grid < threshold * num_sms, else 1 "
        "warp. The win shrinks as batch fills the grid.",
        _parse_int,
    ),
    # ── Turbo prefill kernel dispatch ─────────────────────────────────
    **_PREFILL_FLAG_SPECS,
    "log_level": _spec(
        "TKV_LOG_LEVEL",
        "",
        "choice",
        "Level of the `tkv` logger (and `vllm.tkv`, the name it takes under vLLM): "
        "DEBUG (per-kernel lines), INFO (one line per boot phase), WARNING, ERROR. "
        "Unset leaves the host application's logging configuration alone. "
        "See docs/logging.md.",
        _parse_log_level,
        choices=("DEBUG", "INFO", "WARNING", "ERROR"),
    ),
    "log_hoist": _spec(
        "TKV_LOG_HOIST",
        False,
        "bool",
        "Print Turbo prefill dispatch-hit counters at milestone counts. Debug logging only.",
        _parse_bool_truthy,
    ),
    # ── o_proj fold ──────────────────────────────────────────────────
    "o_proj_fold": _spec(
        "TKV_O_PROJ_FOLD",
        True,
        "bool",
        "Fold the output projection into the attention output at boot. "
        "Any non-on/1/true/yes token disables it.",
        _parse_o_proj_fold,
    ),
    # ── MLA (DeepSeek) ───────────────────────────────────────────────
    "mla_enable": _spec(
        "TKV_MLA_ENABLE",
        False,
        "bool",
        "Enable tkv quantization for MLA layers. Off → MLA runs bf16 KV via stock vLLM.",
        _parse_bool_permissive,
    ),
    "debug_norm_saturation": _spec(
        "TKV_DEBUG_NORM_SATURATION",
        False,
        "bool",
        "Debug: check every uint8-norm compress for norms above the calibrated "
        "range and warn once. Reads the device on each compress, so off by default.",
        _parse_bool_permissive,
    ),
    "debug_host_mirror": _spec(
        "TKV_DEBUG_HOST_MIRROR",
        False,
        "bool",
        "Debug: compare every per-step host mirror (cu_seqlens_q, seq_lens) with "
        "its device tensor and raise on a mismatch. Reads the device each step.",
        _parse_bool_permissive,
    ),
    "mla_prefill_impl": _spec(
        "TKV_MLA_PREFILL_IMPL",
        "kernel",
        "choice",
        "MLA prefill impl: 'kernel' fused gather-dequant (falls back to "
        "decompress on error), 'reference' python parity, 'decompress' bf16.",
        lambda raw, default: default if raw is None else raw.strip().lower(),
        choices=("kernel", "reference", "decompress"),
    ),
    "mla_rope_head_dim": _spec(
        "TKV_MLA_ROPE_HEAD_DIM",
        64,
        "int",
        "MLA rope head dim (lora = head_size - rope). 64 covers DeepSeek "
        "V2-Lite / V3 (576 = 512 + 64).",
        _parse_int,
    ),
    # ── precompile / cold tier ───────────────────────────────────────
    "precompile_both_variants": _spec(
        "TKV_PRECOMPILE_BOTH_VARIANTS",
        False,
        "bool",
        "Precompile both fuse-qrot variants instead of only the one the "
        "env selects. Build-tool coverage knob.",
        _parse_bool,
    ),
    "cold_enable": _spec(
        "TKV_COLD_ENABLE",
        False,
        "bool",
        "Enable the cold-tier path (JIT-compiled on first cold run).",
        _parse_bool_permissive,
    ),
    # ── calibration: corpus / bootstrap ──────────────────────────────
    "calib_min_unique_tokens": _spec(
        "TKV_CALIB_MIN_UNIQUE_TOKENS",
        32768,
        "int",
        "Unique-real-token / pooled-token floor for K=8 tail coverage. The "
        "corpus preflight, prompt-basket builder and centroid fit all require "
        "at least this many distinct token positions or they fail loud.",
        _parse_int,
    ),
    "autocal_num_tokens": _spec(
        "TKV_AUTOCAL_NUM_TOKENS",
        4096,
        "int",
        "Tokens per run for the boot-time auto-calibration bootstrap.",
        _parse_int,
    ),
    "autocal_num_runs": _spec(
        "TKV_AUTOCAL_NUM_RUNS",
        3,
        "int",
        "Forward passes for the boot-time auto-calibration bootstrap.",
        _parse_int,
    ),
    "autocal_corpora": _spec(
        "TKV_AUTOCAL_CORPORA",
        "c4",
        "str",
        "Comma-separated corpora for the boot-time auto-calibration bootstrap.",
        _parse_str_stripped,
    ),
    "autocal_cpu_max_memory": _spec(
        "TKV_AUTOCAL_CPU_MAX_MEMORY",
        "120GiB",
        "str",
        "Host CPU memory cap for the boot-time auto-calibration bootstrap.",
        _parse_str_stripped,
    ),
    # ── calibration: lloyd ───────────────────────────────────────────
    "lloyd_device": _spec(
        "TKV_LLOYD_DEVICE",
        "",
        "str",
        "Device for the Lloyd k-means step ('cuda'/'cpu'). Empty = cuda "
        "if available else cpu. Set 'cpu' to avoid OOM on dense models.",
        _parse_str,
    ),
    "lloyd_warmstart": _spec(
        "TKV_LLOYD_WARMSTART",
        True,
        "bool",
        "Seed each bit-width ladder fit at 4 bits and up from the previous "
        "width's converged codebook, LBG-split to double size, instead of that "
        "width's own quantiles. 0 restores the per-width quantile seed.",
        _parse_bool,
    ),
    # ── calibration: drift measurement (tkv/_config_solver.py) ────
    **_SOLVER_FLAG_SPECS,
}

_REGISTRY = {
    name: replace(spec, stability=_STABILITY.get(spec.env, "stable"))
    for name, spec in _REGISTRY.items()
}


# ── The registry snapshot ─────────────────────────────────────────────


@dataclass(frozen=True)
class TkvFlags:
    """Frozen snapshot of every ``TKV_*`` flag from the current environment.

    Each field's default matches the corresponding registry spec default.
    Build via :func:`tkv_flags`.
    """

    bits: str = ""
    calibration_file: str = ""
    calibration: str = ""
    smartmix_verdicts: str = ""
    forced_allocation: str = ""
    calibration_cache: str = ""
    calibration_corpus_dir: str = ""
    calibration_shared_corpus_root: str = ""
    auto_calibrate_model: str = ""
    auto_calibrate: bool = True
    disable_prescale: bool = False
    disable_hybrid_review: bool = False
    per_layer_slots: bool = True
    engine: str = ""
    first_chunk_raw: bool = True
    k_nc: bool = True
    fuse_qrot: bool = True
    calibration_basis: str = ""
    rotation_accum: str = ""
    fresh_diagonal: bool = True
    vec_dequant: str = "1"
    decode_smem_half: str = "1"
    decode_reduce_nchunk: str = "4"
    decode_prefetch: str = "1"
    decode_hpw: str = ""
    decode_mma_direct: str = "1"
    decode_mma: str = ""
    latent_mma_dev: str = ""
    mla_decode_splits: int | None = None
    verify_mma: str = "1"
    mma_precision: str = "fast"
    verify_mma_max_k: int | None = None
    mixed_verify_split: str = "on"
    verify_route: str = "auto"
    decode_balance: bool = True
    decode_headpack: str = "0"
    log_resolved_splits: bool = False
    pgmeta_hoist: bool = True
    recent_ring: bool = True
    recent_ring_w: int | None = None
    recent_ring_seqs: int = 0
    recent_ring_budget: float = 0.0
    recent_ring_policy: str = "comb"
    autotune_splits: bool = True
    warm_autotune_full: bool = False
    first_use_tuning: bool = True
    autotune_force_resweep: bool = False
    autotune_max_batch: int = 0
    autotune_max_context: int = 0
    profile_attention: bool = True
    warm_autotune_buckets: str = ""
    build_arch: str = ""
    target_machine: str = ""
    no_jit: bool = False
    jit_lineinfo: bool = False
    jit_lock_timeout_s: float = 900.0
    jit_lock_progress_s: float = 30.0
    jit_lock_stale_s: float = 600.0
    jit_lock_heartbeat_s: float = 5.0
    bake_jobs: int = 0
    bake_max_workers: int = 4
    bake_cpu_share: float = 0.5
    bake_decode_cells: str = ""
    bake_reservation_dir: str = ""
    bake_shard: str = ""
    device_cuda_home: str = ""
    jit_recipe_log: str = ""
    jit_request_log: str = ""
    jit_miss_log: str = ""
    baked_kernel_dir: str = ""
    kernel_share_dir: str = ""
    kernel_share_readonly: bool = False
    kernel_share_pp: bool = False
    kernel_share_pp_backfill: bool = False
    kernel_share_timeout_s: float = 60.0
    kernel_store_url: str = PUBLIC_KERNEL_STORE_URL
    kernel_store_manifest: str = ""
    kernel_store_pubkey: str = ""
    # Credentials: kept out of the repr, so a logged TkvFlags never carries them.
    kernel_store_access_key: str = field(default="", repr=False)
    kernel_store_secret_key: str = field(default="", repr=False)
    kernel_store_region: str = ""
    kernel_store_timeout_s: float = 10.0
    kernel_store_jobs: int = 16
    kernel_store_index_newest: int = 4
    kernel_store_publish: bool = False
    jit_build_log: str = ""
    jit_hit_log: str = ""
    cache_dir: str = ""
    tune_dir: str = ""  # autotune split tables; see TKV_TUNE_DIR
    kv_tile_tokens: int = 0
    reference_seq_len: int = 0
    decode_length_heuristic: bool = True
    decode_batch_invariant: bool = False
    decode_pick_batch: int = 0
    tile_width_invariant: bool = False
    mtp_decode_splits: int = 0
    accept_invariant: bool = False
    accept_invariant_splits: int = 1
    mtp_autotune_splits: bool = True
    mtp_prefill_split_table: bool = True
    mtp_prefill_split_pool: bool = True
    mtp_autotune_boot_sweep: bool = True
    mtp_tune_artifact: str = ""
    mtp_decode_block_m_max: int = 128
    page_size: int = 0
    mtp_reduce_nwarps: int = 8
    mtp_reduce_wave_threshold: int = 4
    mtp_min_blocks_per_sm: int = 2
    mtp_target_blocks: int = 2
    mtp_smem_half: int = -1
    mtp_row_tile: int = -1
    verify_row_pack: str = "auto"
    verify_stage_warps: int = -1
    mtp_window_split_keys: int = 160
    mtp_prefill_split: int = -1
    prefill_lpt: str = "auto"
    prefill_int8: bool = True
    prefill_route_receipt: bool = False
    prefill_int8_pdown: str = "auto"
    prefill_int8_fresh_s8: bool = True
    prefill_int8_first_chunk_min_len: int = 2048
    prefill_int8_relbias_mma: bool = True
    prefill_int8_window_build: bool = True
    prefill_int8_predec_window: int = -1  # auto: predec_scratch.predec_window_keys
    prefill_int8_jbound: str = "auto"
    prefill_int8_vfold: str = "auto"
    prefill_int8_split: str = "auto"
    prefill_cute_split: str = "auto"
    prefill_int8_split_fidelity: float = 0.0
    prefill_element_size: str = "auto"
    prefill_splitd_pipev: str = "1"
    prefill_splitd_packed_k: str = ""
    prefill_splitd_warpspec: str = "1"
    dispatch_timing: bool = False
    prefill_cute_aot: bool = True
    log_level: str = ""
    log_hoist: bool = False
    o_proj_fold: bool = True
    mla_enable: bool = False
    debug_norm_saturation: bool = False
    debug_host_mirror: bool = False
    mla_prefill_impl: str = "kernel"
    mla_rope_head_dim: int = 64
    precompile_both_variants: bool = False
    cold_enable: bool = False
    calib_min_unique_tokens: int = 32768
    autocal_num_tokens: int = 4096
    autocal_num_runs: int = 3
    autocal_corpora: str = "c4"
    autocal_cpu_max_memory: str = "120GiB"
    lloyd_device: str = ""
    lloyd_warmstart: bool = True
    lib_dir: str = ""
    include_dir: str = ""
    fatbin_dir: str = ""
    native_libtkv: bool = True
    nvcc_split_compile: str = ""
    mtp_autotune_widths: str = ""
    kda_prefill_native: bool = False
    solver_topk: int = 0
    centroid_source: str = "auto"

    @classmethod
    def from_dict(cls, mapping: Mapping[str, Any]) -> TkvFlags:
        "Build flags from a mapping without reading the environment."
        return cls(**_parse_flag_mapping(mapping))

    @classmethod
    def from_env(cls) -> TkvFlags:
        """Build a :class:`TkvFlags` from the current ``os.environ``."""
        env = os.environ.get
        values: dict[str, object] = {}
        for name, spec in _REGISTRY.items():
            try:
                values[name] = spec.parse(env(spec.env), spec.default)
            except ValueError as e:
                raise errors.TkvConfigError(f"{spec.env}={env(spec.env)!r}: {e}") from None
        return cls(**values)


#: Parsed flags, or None until the first :func:`tkv_flags` call after a
#: ``TKV_*`` write. The launchers read it per kernel launch, so the read must
#: not touch the environment.
_FLAGS_CACHE: TkvFlags | None = None

#: Typed values set by :func:`configure` / :func:`override`, by field name.
#: Applied over the environment each time the snapshot is rebuilt, so an
#: ``os.environ`` write never drops one.
_OVERRIDES: dict[str, object] = {}


def refresh_tkv_flags() -> None:
    "Invalidate the cached flags snapshot."
    global _FLAGS_CACHE
    _FLAGS_CACHE = None


def _is_tkv_key(key: object) -> bool:
    if isinstance(key, str):
        return key.startswith("TKV_")
    if isinstance(key, bytes):
        return key.startswith(b"TKV_")
    return False


def _install_env_write_hook() -> None:
    "Install a hook that invalidates flags after environment writes."
    cls = type(os.environ)
    if getattr(cls, "_tkv_flags_write_hook", False):
        return
    real_set = cls.__setitem__
    real_del = cls.__delitem__

    def __setitem__(self, key, value):
        real_set(self, key, value)
        if _is_tkv_key(key):
            refresh_tkv_flags()

    def __delitem__(self, key):
        real_del(self, key)
        if _is_tkv_key(key):
            refresh_tkv_flags()

    cls.__setitem__ = __setitem__
    cls.__delitem__ = __delitem__
    cls._tkv_flags_write_hook = True


_install_env_write_hook()


def tkv_flags() -> TkvFlags:
    "Return the parsed flags for the current environment."
    global _FLAGS_CACHE
    flags = _FLAGS_CACHE
    if flags is None:
        flags = TkvFlags.from_env()
        if _OVERRIDES:
            flags = replace(flags, **_OVERRIDES)
        _FLAGS_CACHE = flags
    return flags


#: Public table of flag specs keyed by field name. Downstream consumers
#: (arbi-serve) read defaults / choices / docs from here.
TKV_FLAGS: dict[str, FlagSpec] = dict(_REGISTRY)


# ── Doc rendering + validating accessors/env setters ──────────────────
# In tkv/_config_doc.py and tkv/_config_resolvers.py for the 1000-line
# ceiling; re-exported so `from tkv.config import render_doc` and the `tkv config`
# command read one registry.
from tkv._config_doc import (  # noqa: E402
    render_doc,
    render_json,
)
from tkv._config_override import (  # noqa: E402
    configure,
    override,
)
from tkv._config_override import parse_flag_mapping as _parse_flag_mapping  # noqa: E402
from tkv._config_resolvers import (  # noqa: E402
    cache_dir,
    clear_no_jit,
    diagnose_unknown_tkv_envs,
    format_unknown_tkv_envs,
    fuse_qrot_explicit,
    refuse_unknown_tkv_envs,
    resolve_engine,
    resolve_mla_prefill_impl,
    should_use_triton_engine,
    suggest_tkv_envs,
    unknown_tkv_envs,
)

__all__ = [
    "TkvFlags",
    "tkv_flags",
    "configure",
    "override",
    "resolve_engine",
    "resolve_mla_prefill_impl",
    "should_use_triton_engine",
    "TKV_FLAGS",
    "FlagSpec",
    "render_doc",
    "render_json",
    "cache_dir",
    "refuse_unknown_tkv_envs",
    "unknown_tkv_envs",
    "clear_no_jit",
    "parse_asymmetric_bits",
    "fuse_qrot_explicit",
    "PUBLIC_KERNEL_STORE_URL",
    "refresh_tkv_flags",
    "TKV_MIN_BITS",
    "TKV_MAX_BITS",
    "TkvBits",
    "parse_tkv_bits",
    "diagnose_unknown_tkv_envs",
    "format_unknown_tkv_envs",
    "suggest_tkv_envs",
]


if __name__ == "__main__":
    # runpy imports `tkv` (which imports this module) before running it as
    # __main__, so a module entry point here would run twice and warn. The
    # command is `tkv config`.
    raise SystemExit("tkv.config is a library module; run `tkv config --help` instead.")
