# SPDX-License-Identifier: Apache-2.0
"Registry fragment for Turbo prefill kernel dispatch flags."

from __future__ import annotations

from tkv._config_parsers import (
    FlagSpec,
    _parse_bool,
    _parse_bool_permissive,
    _parse_str_stripped,
    _spec,
)


def _parse_nonneg_int(raw, default):
    if raw is None or not str(raw).strip():
        return default
    v = int(str(raw).strip())
    if v < 0:
        raise ValueError(f"must be >= 0, got {raw!r}")
    return v


#: Arms of the int8 prefill P-scale ablation seam. ``auto`` is the shipped
#: kernel default; the rest are the values the kernel's ``static_assert``
#: admits for ``NI8_JBOUND``.
_P_SCALE_ARMS = ("auto", "0", "2")


def _parse_p_scale_arm(raw, default):
    "Parse and validate a P-scale arm name."
    if raw is None:
        return default
    value = raw.strip().lower()
    if value not in _P_SCALE_ARMS:
        raise ValueError(
            f"P-scale ablation arm must be one of {_P_SCALE_ARMS}, got {raw!r}. "
            f"'auto' is the shipped default; the others pin the kernel's own "
            f"template parameter. The joint bound ('1') was removed as dominated "
            f"(turbo-attn #1113)."
        )
    return value


#: Arms of the int8 prefill down-move seam: the values the kernel's
#: ``static_assert`` admits for ``NI8_PDOWN``, plus ``auto``.
_PDOWN_ARMS = ("auto", "0", "1", "2")


def _parse_pdown_arm(raw, default):
    "Parse and validate a down-move arm name."
    if raw is None:
        return default
    value = raw.strip().lower()
    if value not in _PDOWN_ARMS:
        raise ValueError(f"down-move arm must be one of {_PDOWN_ARMS}, got {raw!r}")
    return value


#: Arms of the int8 prefill V-norm score-fold seam: the values the kernel's
#: ``static_assert`` admits for ``NI8_VFOLD``, plus ``auto``.
_VFOLD_ARMS = ("auto", "0", "1")


def _parse_vfold_arm(raw, default):
    "Parse and validate a V-norm score-fold arm name."
    if raw is None:
        return default
    value = raw.strip().lower()
    if value not in _VFOLD_ARMS:
        raise ValueError(f"vfold arm must be one of {_VFOLD_ARMS}, got {raw!r}")
    return value


def _parse_prefill_split(raw, default, name="TKV_PREFILL_INT8_SPLIT"):
    "Parse an automatic or positive prefill split count."
    if raw is None:
        return default
    value = raw.strip().lower()
    if value in ("auto", "on"):
        return "auto"
    if value == "off":
        return "1"
    if value.isdigit() and int(value) >= 1:
        return str(int(value))
    raise ValueError(
        f"{name} must be 'auto' (= 'on'), 'off' or a positive integer (1 = off), got {raw!r}."
    )


def _parse_prefill_cute_split(raw, default):
    """:func:`_parse_prefill_split` for ``TKV_PREFILL_CUTE_SPLIT``."""
    return _parse_prefill_split(raw, default, "TKV_PREFILL_CUTE_SPLIT")


def _parse_split_budget(raw, default):
    """A non-negative time budget, REFUSING anything else at boot."""
    if raw is None:
        return default
    try:
        value = float(raw)
    except ValueError:
        value = -1.0
    if not value >= 0.0:
        raise ValueError(
            f"TKV_PREFILL_INT8_SPLIT_FIDELITY must be a non-negative fraction of "
            f"time (0 = the speed term alone), got {raw!r}."
        )
    return value


def _parse_predec_window(raw, default):
    "Parse a predecode window size."
    if raw is None or raw.strip() == "":
        return default
    value = raw.strip()
    if value.lower() == "auto":
        return -1
    if value.isdigit() and (int(value) == 0 or int(value) >= 64):
        return int(value)
    raise ValueError(
        "TKV_PREFILL_INT8_PREDEC_WINDOW must be auto, 0 (unbounded) or a key count >= 64, "
        f"got {raw!r}."
    )


PREFILL_FLAG_SPECS: dict[str, FlagSpec] = {
    "prefill_lpt": _spec(
        "TKV_PREFILL_LPT",
        "auto",
        "choice",
        "Turbo prefill longest-processing-time tile scheduling. 'auto' = on when "
        "causal/local; '1'/'0' force on/off.",
        lambda raw, default: default if raw is None else raw.strip().lower(),
        choices=("auto", "1", "0", "true", "false", "on", "off"),
    ),
    "prefill_int8": _spec(
        "TKV_PREFILL_INT8",
        True,
        "bool",
        "Route the codec-path Turbo prefill through the native int8 CUDA kernel "
        "(int8 Q.K^T with exact int32 accumulation, byte-LUT K/V decode; "
        "turbo-attn #1011). ON by default. With the quad-gated down-move "
        "(TKV_PREFILL_INT8_PDOWN) it is TIED with the int8-off route on the "
        "27B cross-engine TVD: -0.000319 [-0.001369, +0.000953] "
        "(docs/records/pdown-quad-gate.md), and the "
        "kernel is 1.6-2.7x faster than the CuTeDSL route at every prefill "
        "cell measured (records/ncu-profile-2026-09-21.md), so there is no "
        "context length where turning it off buys fidelity for speed. The "
        "older +1.4-1.57 bit / ~64k crossover figures predate the down-move. "
        "Call shapes the kernel does not serve fall back to the CuTeDSL route; "
        "the reason is logged once per distinct reason at DEBUG level.",
        _parse_bool,
    ),
    "prefill_int8_split": _spec(
        "TKV_PREFILL_INT8_SPLIT",
        "auto",
        "choice",
        "KV splits for an int8 prefill launch. 'auto' = "
        "turbo_attn_int8.prefill_num_splits: the argmin of a wave model priced "
        "with costs measured on the device (splits a grid that under-fills the "
        "SMs, e.g. short prompts and tail chunks), widened by "
        "TKV_PREFILL_INT8_SPLIT_FIDELITY; 'off' (= '1') never splits; N > 1 "
        "pins that many (the A/B seam). Only eager launches split: under graph "
        "capture the count stays 1, since it is a grid dimension and the "
        "partials it needs are not in the capture-pinned verify arena.",
        _parse_prefill_split,
    ),
    "prefill_cute_split": _spec(
        "TKV_PREFILL_CUTE_SPLIT",
        "auto",
        "choice",
        "KV splits for a CuTeDSL codec prefill launch (the head dims and fallbacks "
        "the int8 route declines, e.g. D=64 and D=512). 'auto' = "
        "cute_prefill_split.cute_prefill_splits: a closed form that splits only a "
        "grid under the SM count, to two waves, with at least 1024 keys per split; "
        "'off' (= '1') never splits; N > 1 pins that many. Eager launches only, "
        "and TKV_ACCEPT_INVARIANT stands 'auto' down (the count depends on the batch).",
        _parse_prefill_cute_split,
    ),
    "prefill_int8_split_fidelity": _spec(
        "TKV_PREFILL_INT8_SPLIT_FIDELITY",
        0.0,
        "float",
        "The fidelity term of the int8 prefill auto-split, as a TIME BUDGET: "
        "auto takes the most splits whose modelled time stays within (1 + this) "
        "of the fastest count. Each split restarts the running row max, so its "
        "tiles are quantised on a finer P grid; the added error falls with "
        "every split (docs/records/prefill-split-kv.md). "
        "0 = the speed term alone.",
        _parse_split_budget,
    ),
    "prefill_route_receipt": _spec(
        "TKV_PREFILL_ROUTE_RECEIPT",
        False,
        "bool",
        "Count which prefill kernel served each codec-path call (turbo_attn_int8 "
        "or CuTeDSL), keyed by K/V bit width and whether the cache was a "
        "composite smart-mix slot slice, and print the tally once at process "
        "exit as a '[tkv route-receipt]' JSON line. A benchmark receipt: a row's "
        "absence of a fallback line cannot prove the int8 route ran, and this "
        "can. Host-side counting only; the kernels and their numerics are "
        "untouched whether it is on or off.",
        _parse_bool,
    ),
    "prefill_int8_pdown": _spec(
        "TKV_PREFILL_INT8_PDOWN",
        "auto",
        "choice",
        "ABLATION SEAM for the int8 prefill P scale's down-move (NI8_PDOWN). "
        "'auto' = the shipped kernel default (1: the scale may fall a bit on a "
        "tile under half the grid, gated on the quad-reduced row sum); '0' pins "
        "it rising only; '2' (experimental, off until it passes its gate) moves "
        "it by the tile's whole deficit less one bit in one rewrite, as far as "
        "the row sum leaves room (docs/records/pdown-deficit-move.md). Anything "
        "but 'auto' selects a tile outside SERVED_TILES, so the row JITs on "
        "first prefill and TKV_NO_JIT=1 refuses it.",
        _parse_pdown_arm,
        choices=_PDOWN_ARMS,
    ),
    "prefill_int8_fresh_s8": _spec(
        "TKV_PREFILL_INT8_FRESH_S8",
        True,
        "bool",
        "int8 prefill, pre-decoded build (one sequence, or a batch of prefill "
        "chunks at a row-requantized width): the hybrid chunk's own bf16 K/V are "
        "quantised per token to s8 into the pre-decode scratch, and the whole KV "
        "walk runs on the s8 atom -- no bf16 fresh phase, no seam. Default ON. "
        "'0' is the ablation seam back to the bf16 fresh diagonal. Other builds "
        "(in-loop batches, split-KV beside a fresh chunk the loader refuses "
        "anyway, requests wider than the scratch) keep the bf16 fresh phase.",
        _parse_bool,
    ),
    "prefill_int8_first_chunk_min_len": _spec(
        "TKV_PREFILL_INT8_FIRST_CHUNK",
        2048,
        "int",
        "Minimum first-chunk query length routed to the int8 prefill kernel instead of "
        "the bf16 first-chunk bypass (0 disables and keeps bf16 bypass for all first chunks). "
        "At >= 2048 tokens on sm_89/sm_120, ni8 int8 runs ~3x faster than bf16 bypass.",
        _parse_nonneg_int,
    ),
    "prefill_int8_relbias_mma": _spec(
        "TKV_PREFILL_INT8_RELBIAS_MMA",
        True,
        "bool",
        "int8 prefill, pre-decoded build, a relative bias given as factors and a table: "
        "evaluate the bias of each tile inside the table's extent as one fp16 tensor-core "
        "product per token offset (the m-tile's factors times the band of the table the "
        "tile's distances span, staged in shared memory) instead of a 16-term scalar chain "
        "per score. NOT bitwise the scalar chain: the factors (with log2 e folded in) and "
        "the table are rounded to fp16 and the 16 terms sum in the tensor core's order "
        "(docs/records/relbias-on-tensor-cores.md). Default ON; '0' is the ablation seam "
        "back to the scalar chain. In-loop builds and the per-distance logits form are "
        "unchanged.",
        _parse_bool,
    ),
    "prefill_int8_window_build": _spec(
        "TKV_PREFILL_INT8_WINDOW_BUILD",
        True,
        "bool",
        "int8 prefill route, split verify launch of a sliding-window layer: pick "
        "the build for the keys the launch can walk (the window plus its rows) "
        "instead of for the block table's width, so the layer takes the verify "
        "build (32-key tiles, running V-norm bound, no pre-pass launch) at any "
        "context its window fits. Default ON. '0' is the rollback valve: the build "
        "is picked from the caller's bound alone.",
        _parse_bool,
    ),
    "prefill_int8_predec_window": _spec(
        "TKV_PREFILL_INT8_PREDEC_WINDOW",
        -1,
        "int",
        "Keys the int8 prefill's pre-decoded build decodes at a time (rounded "
        "down to whole 64-key tiles). A one-sequence walk longer than this runs "
        "as sequential pieces of at most this many keys that carry a running "
        "(O, LSE) between them, so the pre-decode scratch a served process "
        "reserves is this many keys, not max_model_len "
        "(predec_scratch.predec_scratch_bytes_for_deployment). A walk that fits "
        "is one launch, unchanged. 0 = unbounded: the scratch covers the whole "
        "context. auto (the default; -1) reserves the base window "
        "(predec_scratch.PREDEC_WINDOW_BASE) before the KV pool is sized, and "
        "an engine that measures the memory left once its KV pages are held may "
        "widen the arena into it (predec_scratch.predec_window_for_spare); the "
        "pieces are then as wide as the arena was reserved for. "
        "docs/records/predecode-bounded-walk.md, docs/records/predec-window-auto.md.",
        _parse_predec_window,
    ),
    "prefill_int8_jbound": _spec(
        "TKV_PREFILL_INT8_JBOUND",
        "auto",
        "choice",
        "ABLATION SEAM for the int8 prefill P scale's lift (NI8_JBOUND). "
        "'auto' = the shipped kernel default (2, the exact row max via a Q31 "
        "multiply); '0' pins the integer-grid lift it replaced. '1', the joint "
        "bound on p*vnorm, was removed as dominated and refuses. Anything but "
        "'auto' selects a tile outside SERVED_TILES, so the row JITs on first "
        "prefill and TKV_NO_JIT=1 refuses it.",
        _parse_p_scale_arm,
        choices=_P_SCALE_ARMS,
    ),
    "prefill_int8_vfold": _spec(
        "TKV_PREFILL_INT8_VFOLD",
        "auto",
        "choice",
        "ABLATION SEAM for int8 prefill V-norm score folding (NI8_VFOLD, #3260). "
        "'auto' = the shipped kernel default (1: fold log2(vnorm / vref) into "
        "the score so u8 P quantizes only the softmax weight and the row sum "
        "weights by vref / vnorm); '0' pins the older path that multiplies P "
        "by vnorm / vref before rounding. Anything but 'auto' selects a tile "
        "outside SERVED_TILES, so the row JITs on first prefill and TKV_NO_JIT=1 "
        "refuses it.",
        _parse_vfold_arm,
        choices=_VFOLD_ARMS,
    ),
    "prefill_element_size": _spec(
        "TKV_PREFILL_ELEMENT_SIZE",
        "auto",
        "choice",
        "Turbo prefill source element size in bytes. 'auto' derives from the loader "
        "(codec packed width or bf16); an int forces it.",
        lambda raw, default: default if raw is None else raw.strip().lower(),
        choices=("auto", "1", "2", "4"),
    ),
    "prefill_splitd_pipev": _spec(
        "TKV_PREFILL_SPLITD_PIPEV",
        "1",
        "str",
        "Split-D prefill: dequantize V before the Q*K matmul so it overlaps "
        "compute. '0' dequantizes V after softmax instead.",
        _parse_str_stripped,
    ),
    "prefill_splitd_packed_k": _spec(
        "TKV_PREFILL_SPLITD_PACKED_K",
        "",
        "str",
        "Unpack packed smem K inside Q*K: less smem, higher occupancy. Unset "
        "= shape rule (GQA >=8 q/kv heads); '1'/'0' force. Split-D only.",
        _parse_str_stripped,
    ),
    "dispatch_timing": _spec(
        "TKV_DISPATCH_TIMING",
        False,
        "bool",
        "Per-phase host-dispatch timing for turbo_prefill at exit. "
        "Observability only; ~ns per call when off.",
        _parse_bool_permissive,
    ),
    "prefill_cute_aot": _spec(
        "TKV_CUTE_AOT",
        True,
        "bool",
        "Load CuTeDSL prefill kernels from exported objects under "
        "CUTE_DSL_CACHE_DIR/aot (no DSL trace), and export each JIT compile "
        "there. '0' compiles every kernel through the DSL as before.",
        _parse_bool,
    ),
    "prefill_splitd_warpspec": _spec(
        "TKV_PREFILL_SPLITD_WARPSPEC",
        "1",
        "str",
        "Warp-specialized prefill: split matmul+softmax from K/V prefetch.",
        _parse_str_stripped,
    ),
}
