# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Dispatches prefill calls to compiled CuTeDSL kernels."

import hashlib
import logging
import math
import threading
import time

try:
    import cutlass
    import cutlass.cute as cute
except ModuleNotFoundError as e:
    # Every prefill kernel here is CuTeDSL and turbo-attn requires it. It is
    # missing only in a source checkout installed without dependencies (the CPU
    # test tier) or a broken environment; fail loud on a GPU path instead of a
    # raw error.
    raise ModuleNotFoundError(
        "tkv prefill requires the CuTeDSL kernel deps (nvidia-cutlass-dsl, "
        "quack-kernels, apache-tvm-ffi), which turbo-attn declares as "
        "dependencies; reinstall with `pip install --upgrade turbo-attn`."
    ) from e
import torch

from tkv.config import tkv_flags
from tkv.kernels.codec_layout import prefill_row_bytes
from tkv.kernels.cuda.prefill.arch_support import (
    prefill_arch_refusal,
    prefill_arch_supported,
)
from tkv.kernels.cuda.prefill.dummy_kv import (  # noqa: F401 — re-exported
    _DUMMY_KV_CACHE,
)
from tkv.kernels.cuda.prefill.dummy_kv import (
    dummy_kv_like as _dummy_kv_like,
)
from tkv.kernels.cuda.prefill.lse_scratch import (  # noqa: F401 — re-exported
    _LSE_SCRATCH,
    _get_lse_scratch,
)
from tkv.kernels.cuda.prefill.split_scratch import (  # noqa: F401 — re-exported
    get_split_scratch as _get_split_scratch,
)
from tkv.kernels.cuda.prefill.tree_mask import tree_mask_3d
from tkv.kernels.cuda.prefill.window_bounds import stated_window
from tkv.kernels.cute import to_cute_tensor
from tkv.kernels.loaders import (
    BypassLoader,
    HybridLoader,
    PrefillLoader,
    TkvLoader,
)
from tkv.kernels.loaders.registry import (
    PrefillFormat,
    PrefillRequest,
    PreparedPrefillKV,
    prefill_format_for,
    register_prefill_format,
)
from tkv.rel_bias import (
    RelBias,
    is_logits_form,
    prepare_rel_bias,
    require_rel_bias_alone,
)

logger = logging.getLogger(__name__)

# Module-level kernel cache: cache_key -> compiled cute kernel. The
# cache key includes the loader.kind, fill_K / fill_V identity, the
# loader's cache_axes tuple, and the geometry params.
#
# CLOSED SET, not "arbitrary prompt geometry". Read the key tuple built
# in :func:`turbo_prefill` (search ``cache_key = (``): S_q / S_kv appear
# NOWHERE in it, and ``B`` collapses to a constant ``0`` on the varlen
# path every engine serves through. Sequence length could reach the key
# only indirectly, via ``_select_default_tiles``'s asym-long branch
# picking a different tile; that table (``_asym_long_tiles``) is empty
# today, and an entry would add one axis with two states. So for a fixed
# (model, dtype, page size, codec width, window set) the reachable key
# set is small and FULLY ENUMERABLE at boot; that enumeration is
# :func:`tkv.runtime.attend.prewarm.prewarm_prefill_kernels`, and a
# post-warmup miss is a coverage bug, not an unbounded-shape residual.
_kernel_cache: dict = {}
_CACHE_LOCK = threading.RLock()


def _S_kv_for_log(loader, max_seqlen_k, is_paged) -> object:
    "Return the KV extent for compile-miss logging."
    if max_seqlen_k is not None:
        return int(max_seqlen_k)
    if is_paged:
        # Paged K is (pages, page_size, H_kv, ...): no S_kv axis to read.
        return "paged"
    try:
        return int(loader.format_tensors_K[0].shape[-3])
    except Exception:  # noqa: BLE001
        return "?"


def _cute_aot_lookup(cache_key: tuple, loader) -> tuple[str | None, object | None]:
    "Look up an ahead-of-time compiled kernel for a cache key."
    from tkv.kernels import cute_aot, cute_offline

    # An offline compile exports under its own directory (cute_offline) and
    # must trace: an object found here would stand in for the compile it checks.
    if cute_offline.active() is not None:
        return None, None
    if not cute_aot.aot_enabled() or cute_aot.aot_dir() is None:
        return None, None
    try:
        key = cute_aot.aot_key(cache_key, fill_modules(loader))
    except Exception as e:  # noqa: BLE001 — no key means compile, as before
        logger.warning("tkv cute AOT: no key for this kernel (%r); compiling", e)
        return None, None
    return key, cute_aot.load(key)


def fill_modules(loader) -> tuple[str, ...]:
    """The modules of a loader's fill functions, which the AOT key hashes."""
    return tuple(
        getattr(getattr(f, "__wrapped__", f), "__module__", "") or ""
        for f in (getattr(loader, "fill_K", None), getattr(loader, "fill_V", None))
    )


def kernel_cache_keys() -> list[tuple]:
    "Return compiled prefill kernel cache keys, oldest first."
    return list(_kernel_cache)


# ── Prefill kernel-cache seal (TKV_NO_JIT for the CuTeDSL family) ────
#
# ``TKV_NO_JIT=1`` promises that a kernel-cache miss is a loud failure
# rather than a silent multi-second build on the request hot path. At
# every ``load_inline`` site that promise is kept by
# ``_jit_common.require_jit_or_precompiled``. It does not reach the
# prefill kernels: they are CuTeDSL, and ``cute.compile`` never passes
# through ``compile_kernel``, so nothing on this path consults the flag.
#
# It cannot be kept the same way either. ``require_jit_or_precompiled``
# asks ``on_disk(cache_name)``, and the DSL's on-disk cache is
# content-addressed by lowered IR: the name exists only after the MLIR
# pipeline has run, which is the cost the flag exists to refuse.
#
# What IS knowable is WHEN the closure was supposed to be complete. A
# boot warmup enumerates every variant the deployment can reach (see
# ``tkv.runtime.attend.prewarm``); after it, a compile is by definition
# one the warmup did not cover, which is exactly what the flag calls a
# miss. So the engine seals the cache when its warmup finishes, and a
# later compile raises with the uncovered key.
#
# The seal is a no-op unless ``TKV_NO_JIT`` is set, so an engine may
# call it unconditionally, and a bench or a test process that never
# seals is unaffected.
_KERNEL_CACHE_SEALED: bool = False


def seal_prefill_kernel_cache() -> None:
    "Seal the prefill kernel cache against further compilation."
    global _KERNEL_CACHE_SEALED
    from tkv.config import tkv_flags

    if not tkv_flags().no_jit:
        return
    _KERNEL_CACHE_SEALED = True
    logger.info(
        "tkv prefill kernel cache SEALED at %d key(s) (TKV_NO_JIT=1): any "
        "further cute.compile is a warmup-coverage gap and will raise",
        len(_kernel_cache),
    )


def unseal_prefill_kernel_cache() -> None:
    "Clear the prefill kernel cache seal."
    global _KERNEL_CACHE_SEALED
    _KERNEL_CACHE_SEALED = False


def prefill_kernel_cache_sealed() -> bool:
    """Whether a further ``cute.compile`` would be refused."""
    return _KERNEL_CACHE_SEALED


def _refuse_compile_after_seal(cache_key: tuple, loader_kind: str) -> None:
    """Raise for a compile the boot warmup was supposed to have covered."""
    raise RuntimeError(
        f"TKV_NO_JIT=1 and the prefill kernel cache is sealed, but this "
        f"dispatch needs a kernel the boot warmup never compiled: "
        f"loader={loader_kind!r} cache_key={cache_key!r}. Compiling it here "
        f"would stall every in-flight sequence for a seconds-scale CuTeDSL "
        f"build, which is the failure TKV_NO_JIT exists to refuse. Extend "
        f"tkv.runtime.attend.prewarm.prewarm_prefill_kernels to drive the "
        f"axis this key differs on (the engine passes the geometry, the "
        f"windows, and — for a speculative-decode deployment — mtp_block_m "
        f"and mtp_num_seqs), or set TKV_NO_JIT=0 to compile on demand."
    )


# ── Env-gated host-dispatch timing (TKV_DISPATCH_TIMING=1) ──────────
#
# Observability knob for the warm-path host dispatch cost (the ~µs
# between entering ``turbo_prefill`` and the kernel launch). When
# ``TKV_DISPATCH_TIMING=1``, each dispatch phase accumulates
# ``perf_counter_ns`` deltas into ``_DISPATCH_TIMING`` and a per-phase
# table is dumped to stderr at process exit. Default off: the only
# residual cost is one module-global bool read per phase boundary.
_DISPATCH_TIMING_ENABLED: bool = False
# phase -> [count, total_ns]
_DISPATCH_TIMING: dict[str, list[int]] = {}


def _timing_lap(phase: str, t0: int) -> int:
    "Record elapsed time for a phase and return a fresh timestamp."
    t1 = time.perf_counter_ns()
    entry = _DISPATCH_TIMING.get(phase)
    if entry is None:
        _DISPATCH_TIMING[phase] = entry = [0, 0]
    entry[0] += 1
    entry[1] += t1 - t0
    return time.perf_counter_ns()


def dispatch_timing_snapshot(reset: bool = False) -> dict[str, tuple[int, float]]:
    """Return ``{phase: (count, mean_us)}`` for the accumulated timing."""
    snap = {k: (v[0], v[1] / v[0] / 1000.0) for k, v in _DISPATCH_TIMING.items() if v[0] > 0}
    if reset:
        _DISPATCH_TIMING.clear()
    return snap


def _dump_dispatch_timing() -> None:
    import sys

    snap = dispatch_timing_snapshot()
    if not snap:
        return
    print("── turbo_prefill dispatch timing (TKV_DISPATCH_TIMING=1) ──", file=sys.stderr)
    print(f"{'phase':<16} {'calls':>7} {'mean_us':>10} {'total_ms':>10}", file=sys.stderr)
    for phase, (count, mean_us) in snap.items():
        print(
            f"{phase:<16} {count:>7} {mean_us:>10.2f} {count * mean_us / 1000.0:>10.2f}",
            file=sys.stderr,
        )


# Hoisted dtype validation cache. Runs the per-call dtype contract once
# per unique signature, then short-circuits via ``set`` membership, so
# the per-launch hot path pays one set lookup instead of the asserts.


# Per-call dtype validation cache. Each entry is the tuple signature
# below; the cache key includes the loader's identity (kind +
# cache_axes), q.dtype, and every per-call format-tensor dtype the
# loader's contract pins. First call per signature runs the asserts;
# subsequent calls collapse to one set lookup.
_VALIDATED_SIGS: set[tuple] = set()


def _offline_target():
    from tkv.kernels import cute_offline

    return cute_offline.active()


def _validate_dtypes(
    *,
    fmt: PrefillFormat,
    loader_kind: str,
    cache_axes: tuple,
    q_dtype: torch.dtype,
    k_format_dtypes: tuple[torch.dtype, ...],
    v_format_dtypes: tuple[torch.dtype, ...],
    is_paged: bool,
) -> None:
    "Validate dtypes once for each unique signature."
    sig = (
        loader_kind,
        cache_axes,
        q_dtype,
        k_format_dtypes,
        v_format_dtypes,
        is_paged,
    )
    if sig in _VALIDATED_SIGS:
        return
    assert q_dtype in (
        torch.bfloat16,
        torch.float16,
    ), f"q.dtype must be bfloat16 or float16, got {q_dtype}"
    fmt.validate_dtypes(
        cache_axes=cache_axes,
        q_dtype=q_dtype,
        k_format_dtypes=k_format_dtypes,
        v_format_dtypes=v_format_dtypes,
        is_paged=is_paged,
    )
    _VALIDATED_SIGS.add(sig)


# ── Cached LSE scratch buffer ─────────────────────────────────────────
#
# The varlen ``(H_q, total_q + tile_m)`` and
# padded ``(B, H_q, S_q)`` internal LSE buffers are served from a
# per-(device, dtype, kind) growing scratch via ``_get_lse_scratch(...)``
# rather than a fresh ``torch.full((..., -inf, ...))`` per call: the
# alloc amortises across calls and only the ``.fill_(-inf)`` runs each
# time.


# ── Split-KV partial scratch ──────────────────────────────────────────
#
# One flat arena per device behind every (O, LSE) partial pair, handed
# out as contiguous prefix views so each captured verify shape keeps the
# exact strides its kernel was compiled against while the arena holds the
# MAXIMUM over shapes rather than their sum. Rules and rationale live in
# :mod:`tkv.kernels.cuda.prefill.split_scratch`; the names below are the
# ones this module's callers have always used.
# ── Dummy K/V layout descriptors ──────────────────────────────────────
#
# The rule and its rationale live with the builder, in
# :mod:`tkv.kernels.cuda.prefill.dummy_kv` — a module whose imports stop
# short of CuTeDSL, so the contract is testable on a machine that cannot
# import this one. Re-exported under the name this module's callers and
# its GPU tests already patch.


def _claim_out(out: torch.Tensor | None, q: torch.Tensor) -> torch.Tensor:
    "Return a new output buffer or validate and return the supplied buffer."
    if out is None:
        return torch.empty_like(q)
    if tuple(out.shape) not in (tuple(q.shape), tuple(q.shape[1:])) or (
        len(out.shape) == len(q.shape) - 1 and q.shape[0] != 1
    ):
        raise ValueError(f"out shape {tuple(out.shape)} does not match q {tuple(q.shape)}")
    if out.dtype != q.dtype or out.device != q.device:
        raise ValueError(
            f"out is {out.dtype} on {out.device}; the launch writes {q.dtype} on {q.device}"
        )
    es = out.element_size()
    if (
        out.stride(-1) != 1
        or out.data_ptr() % 16
        or any(
            (st * es) % 16 for st, n in zip(out.stride()[:-1], out.shape[:-1], strict=True) if n > 1
        )
    ):
        raise ValueError(
            f"out needs a unit last stride and 16-byte aligned rows, got strides {tuple(out.stride())}"
        )
    return out.view(q.shape) if out.is_contiguous() else out.reshape(q.shape)


def _q_assumed_align(q: torch.Tensor) -> int:
    "Return the alignment assumed for Q rows."
    return 16 if (int(q.shape[-1]) * q.element_size()) % 16 == 0 else 8


def _require_supported_arch(what: str) -> None:
    "Require a supported architecture for compilation."
    from tkv.kernels import cute_offline

    target = cute_offline.active()
    if target is not None:
        cap = target.capability
    else:
        cap = tuple(torch.cuda.get_device_capability(0))
    if not prefill_arch_supported(cap[0]):
        raise NotImplementedError(prefill_arch_refusal(cap, what))
    if target is None:
        cute_offline.check_runtime_arch(cap)


def _use_pack_gqa(qhead_per_kvhead: int) -> bool:
    "Return whether GQA head packing should be used."
    return qhead_per_kvhead > 1


def _aux_tensors(ancestor_mask, alibi_slopes, rel_bias=None) -> tuple | None:
    """Build the kernel's optional ancestor-mask, ALiBi and relative-bias tensor tuple, in the
    order the kernel indexes it (TurboAttnCute.apply_score_mod)."""
    aux = []
    if ancestor_mask is not None:
        aux.append(to_cute_tensor(ancestor_mask, assumed_align=4))
    if alibi_slopes is not None:
        aux.append(to_cute_tensor(alibi_slopes, assumed_align=4))
    if rel_bias is not None:
        aux.append(to_cute_tensor(rel_bias.factors, assumed_align=4))
        aux.append(to_cute_tensor(rel_bias.table, assumed_align=4))
    return tuple(aux) if aux else None


def _get_compiled_kernel_tkv(
    *,
    dtype: torch.dtype,
    head_dim: int,
    qhead_per_kvhead: int,
    causal: bool,
    tile_m: int,
    tile_n: int,
    q_subtile_factor: int | None,
    num_stages: int,
    num_threads: int,
    sample_q: torch.Tensor,
    sample_k_dummy: torch.Tensor,
    sample_v_dummy: torch.Tensor,
    sample_o: torch.Tensor,
    softmax_scale: float,
    sample_k_packed_2d: torch.Tensor,
    sample_k_norms_1d: torch.Tensor,
    sample_v_packed_2d: torch.Tensor,
    sample_v_norms_1d: torch.Tensor,
    sample_k_centroids: torch.Tensor,
    sample_v_centroids: torch.Tensor,
    k_bit_width: int,
    v_bit_width: int,
    is_local: bool,
    is_varlen: bool,
    is_paged: bool,
    paged_block_size: int,
    sample_cu_seqlens_q: torch.Tensor | None,
    sample_cu_seqlens_k: torch.Tensor | None,
    splitd_pipeline_v: bool,
    splitd_packed_k: bool,
    splitd_warpspec: bool = False,
    splitd_reg_prefetch: bool = False,
    splitd_dual_o: bool = False,
    has_lse: bool,
    sample_lse: torch.Tensor | None,
    sample_learnable_sink: torch.Tensor | None,
    lpt: bool,
    element_size: int,
    vq_mode_k: bool = False,
    vq_mode_v: bool = False,
    # Split-KV: >1 fans the KV range of one (m_block, kv_head, seq) out
    # over that many CTAs, each writing an fp32 (O, LSE) partial that
    # ``prefill_split_combine`` merges. The samples shape the partial
    # buffers at the cute.compile boundary.
    num_splits: int = 1,
    sample_o_accum: torch.Tensor | None = None,
    sample_lse_accum: torch.Tensor | None = None,
    sample_ancestor_mask: torch.Tensor | None = None,
    softcap: float = 0.0,
    sample_alibi_slopes: torch.Tensor | None = None,
    sample_rel_bias: RelBias | None = None,
    token_sink: bool = False,
):
    "Compile the TKV-codec prefill forward kernel."
    from tkv.kernels.cuda.prefill.turbo_attn_cute import TurboAttnCute

    _require_supported_arch("the Turbo prefill kernel")
    use_pack_gqa = _use_pack_gqa(qhead_per_kvhead)
    fwd_cls = TurboAttnCute

    cute_dtype = {torch.bfloat16: cutlass.BFloat16, torch.float16: cutlass.Float16}[dtype]
    fwd_kwargs = dict(
        is_causal=(causal and not is_local),
        is_local=is_local,
        pack_gqa=use_pack_gqa,
        tile_m=tile_m,
        tile_n=tile_n,
        q_subtile_factor=q_subtile_factor,
        num_stages=num_stages,
        num_threads=num_threads,
        softcap=softcap,
        alibi=sample_alibi_slopes is not None,
        rel_bias=sample_rel_bias is not None,
        rel_bias_extent=int(sample_rel_bias.extent) if sample_rel_bias is not None else 0,
        token_sink=token_sink,
        mask_mod=None,
        tree_mask=sample_ancestor_mask is not None,
        bit_width=max(k_bit_width, v_bit_width),
        k_bit_width=k_bit_width,
        v_bit_width=v_bit_width,
        is_paged=is_paged,
        paged_block_size=paged_block_size,
        lpt=lpt,
        element_size=element_size,
        vq_mode_k=vq_mode_k,
        vq_mode_v=vq_mode_v,
        pipeline_v=splitd_pipeline_v,
        packed_smem_k=splitd_packed_k,
        warp_spec=splitd_warpspec,
        reg_prefetch=splitd_reg_prefetch,
        dual_o=splitd_dual_o,
        num_splits=num_splits,
    )
    fwd = fwd_cls(cute_dtype, head_dim, head_dim, qhead_per_kvhead, **fwd_kwargs)

    mQ = to_cute_tensor(sample_q, assumed_align=_q_assumed_align(sample_q))
    mK = to_cute_tensor(sample_k_dummy)
    mV = to_cute_tensor(sample_v_dummy)
    mO = to_cute_tensor(sample_o)
    # The kernel-boundary host loader is a plain tuple (cute-DSL
    # doesn't accept arbitrary Python class instances as @cute.jit
    # arguments — tuples it handles natively). The kernel body unpacks
    # the tuple and folds in per-CTA scalars to build the
    # ``KVLoaderProtocol``-shape SimpleNamespace that load_K / load_V
    # consume. See ``tkv.kernels.cuda.prefill.turbo_attn_cute_load_codec`` for the
    # tuple convention and the per-CTA bundle constructor.
    if is_paged:
        sample_page_table = torch.zeros(1, 1, dtype=torch.int32, device=sample_q.device)
        sample_loader = (
            to_cute_tensor(sample_k_packed_2d, assumed_align=16),
            to_cute_tensor(sample_k_norms_1d, assumed_align=2),
            to_cute_tensor(sample_k_centroids, assumed_align=4),
            to_cute_tensor(sample_v_packed_2d, assumed_align=16),
            to_cute_tensor(sample_v_norms_1d, assumed_align=2),
            to_cute_tensor(sample_v_centroids, assumed_align=4),
            to_cute_tensor(sample_page_table, assumed_align=4),
        )
    else:
        sample_loader = (
            to_cute_tensor(sample_k_packed_2d, assumed_align=16),
            to_cute_tensor(sample_k_norms_1d, assumed_align=2),
            to_cute_tensor(sample_k_centroids, assumed_align=4),
            to_cute_tensor(sample_v_packed_2d, assumed_align=16),
            to_cute_tensor(sample_v_norms_1d, assumed_align=2),
            to_cute_tensor(sample_v_centroids, assumed_align=4),
        )
    current_stream = cute.runtime.make_fake_stream(use_tvm_ffi_env_stream=True)

    sample_wsl = cutlass.Int32(0) if is_local else None
    sample_wsr = cutlass.Int32(0) if is_local else None
    # Dynamic scalar (value traced, not baked): the varlen Q's real token count.
    sample_total_q_unpadded = cutlass.Int32(sample_q.shape[0]) if is_varlen else None
    if is_varlen:
        assert sample_cu_seqlens_q is not None and sample_cu_seqlens_k is not None
        mCuSeqlensQ = to_cute_tensor(sample_cu_seqlens_q)
        mCuSeqlensK = to_cute_tensor(sample_cu_seqlens_k)
    else:
        mCuSeqlensQ = None
        mCuSeqlensK = None
    if has_lse:
        assert sample_lse is not None
        assert sample_lse.dtype == torch.float32
        mLSE = to_cute_tensor(sample_lse, assumed_align=4)
    else:
        mLSE = None
    m_sink = (
        to_cute_tensor(sample_learnable_sink, assumed_align=4)
        if sample_learnable_sink is not None
        else None
    )
    if num_splits > 1:
        assert sample_o_accum is not None and sample_lse_accum is not None, (
            "num_splits > 1 requires sample_o_accum / sample_lse_accum"
        )
        # The partial is indexed by ABSOLUTE head-dim column: under the
        # Route 1 O/V split the epilogue's two passes write
        # [0, tile_hdimv) and [tile_hdimv, 2*tile_hdimv) of the same row.
        # A partial narrowed to a per-pass width would drop half of every
        # row and the combine (which is D-split-agnostic) could not tell.
        assert int(sample_o_accum.shape[-1]) == int(head_dim), (
            f"split-KV partial must be full head_dim wide ({head_dim}), got "
            f"{int(sample_o_accum.shape[-1])}"
        )
        mOaccum = to_cute_tensor(sample_o_accum, assumed_align=16)
        mLSEaccum = to_cute_tensor(sample_lse_accum, assumed_align=4)
    else:
        mOaccum = None
        mLSEaccum = None
    m_ancestor = _aux_tensors(sample_ancestor_mask, sample_alibi_slopes, sample_rel_bias)
    compiled = cute.compile(
        fwd,
        mQ,
        mK,
        mV,
        mO,
        mLSE,
        softmax_scale,
        mCuSeqlensQ,
        mCuSeqlensK,
        None,
        None,
        sample_total_q_unpadded,
        None,
        sample_wsl,
        sample_wsr,
        m_sink,
        None,
        m_ancestor,
        sample_loader,
        mOaccum,
        mLSEaccum,
        current_stream,
        options="--enable-tvm-ffi",
    )
    return compiled


def _get_compiled_kernel_hybrid(
    *,
    dtype: torch.dtype,
    head_dim: int,
    qhead_per_kvhead: int,
    causal: bool,
    tile_m: int,
    tile_n: int,
    q_subtile_factor: int | None,
    num_stages: int,
    num_threads: int,
    sample_q: torch.Tensor,
    sample_k_dummy: torch.Tensor,
    sample_v_dummy: torch.Tensor,
    sample_o: torch.Tensor,
    softmax_scale: float,
    sample_k_packed_2d: torch.Tensor,
    sample_k_norms_1d: torch.Tensor,
    sample_v_packed_2d: torch.Tensor,
    sample_v_norms_1d: torch.Tensor,
    sample_k_centroids: torch.Tensor,
    sample_v_centroids: torch.Tensor,
    sample_fresh_k: torch.Tensor,
    sample_fresh_v: torch.Tensor,
    sample_cached_len: torch.Tensor,
    sample_fresh_off: torch.Tensor,
    k_bit_width: int,
    v_bit_width: int,
    is_local: bool,
    is_varlen: bool,
    is_paged: bool,
    paged_block_size: int,
    sample_cu_seqlens_q: torch.Tensor | None,
    sample_cu_seqlens_k: torch.Tensor | None,
    splitd_pipeline_v: bool,
    splitd_warpspec: bool = False,
    has_lse: bool,
    sample_lse: torch.Tensor | None,
    sample_learnable_sink: torch.Tensor | None,
    lpt: bool,
    element_size: int,
    vq_mode_k: bool = False,
    vq_mode_v: bool = False,
    sample_ancestor_mask: torch.Tensor | None = None,
    softcap: float = 0.0,
    sample_alibi_slopes: torch.Tensor | None = None,
    sample_rel_bias: RelBias | None = None,
    token_sink: bool = False,
):
    "Compile the hybrid prefill forward kernel."
    from tkv.kernels.cuda.prefill.turbo_attn_cute_load_hybrid import TurboAttnCuteHybrid

    _require_supported_arch("TurboAttnCuteHybrid")
    use_pack_gqa = _use_pack_gqa(qhead_per_kvhead)
    cute_dtype = {torch.bfloat16: cutlass.BFloat16, torch.float16: cutlass.Float16}[dtype]
    fwd = TurboAttnCuteHybrid(
        cute_dtype,
        head_dim,
        head_dim,
        qhead_per_kvhead,
        is_causal=(causal and not is_local),
        is_local=is_local,
        pack_gqa=use_pack_gqa,
        tile_m=tile_m,
        tile_n=tile_n,
        q_subtile_factor=q_subtile_factor,
        num_stages=num_stages,
        num_threads=num_threads,
        softcap=softcap,
        alibi=sample_alibi_slopes is not None,
        rel_bias=sample_rel_bias is not None,
        rel_bias_extent=int(sample_rel_bias.extent) if sample_rel_bias is not None else 0,
        token_sink=token_sink,
        mask_mod=None,
        tree_mask=sample_ancestor_mask is not None,
        bit_width=max(k_bit_width, v_bit_width),
        k_bit_width=k_bit_width,
        v_bit_width=v_bit_width,
        is_paged=is_paged,
        paged_block_size=paged_block_size,
        lpt=lpt,
        element_size=element_size,
        pipeline_v=splitd_pipeline_v,
        warp_spec=splitd_warpspec,
        vq_mode_k=vq_mode_k,
        vq_mode_v=vq_mode_v,
    )
    mQ = to_cute_tensor(sample_q, assumed_align=_q_assumed_align(sample_q))
    mK = to_cute_tensor(sample_k_dummy)
    mV = to_cute_tensor(sample_v_dummy)
    mO = to_cute_tensor(sample_o)
    # See _get_compiled_kernel_tkv: kernel-boundary loader is a tuple.
    _base = (
        to_cute_tensor(sample_k_packed_2d, assumed_align=16),
        to_cute_tensor(sample_k_norms_1d, assumed_align=2),
        to_cute_tensor(sample_k_centroids, assumed_align=4),
        to_cute_tensor(sample_v_packed_2d, assumed_align=16),
        to_cute_tensor(sample_v_norms_1d, assumed_align=2),
        to_cute_tensor(sample_v_centroids, assumed_align=4),
        to_cute_tensor(sample_fresh_k, assumed_align=16),
        to_cute_tensor(sample_fresh_v, assumed_align=16),
        to_cute_tensor(sample_cached_len, assumed_align=4),
        to_cute_tensor(sample_fresh_off, assumed_align=4),
    )
    if is_paged:
        sample_page_table = torch.zeros(1, 1, dtype=torch.int32, device=sample_q.device)
        sample_loader = _base + (to_cute_tensor(sample_page_table, assumed_align=4),)
    else:
        sample_loader = _base
    current_stream = cute.runtime.make_fake_stream(use_tvm_ffi_env_stream=True)
    sample_wsl = cutlass.Int32(0) if is_local else None
    sample_wsr = cutlass.Int32(0) if is_local else None
    # Dynamic scalar (value traced, not baked): the varlen Q's real token count.
    sample_total_q_unpadded = cutlass.Int32(sample_q.shape[0]) if is_varlen else None
    if is_varlen:
        assert sample_cu_seqlens_q is not None and sample_cu_seqlens_k is not None
        mCuSeqlensQ = to_cute_tensor(sample_cu_seqlens_q)
        mCuSeqlensK = to_cute_tensor(sample_cu_seqlens_k)
    else:
        mCuSeqlensQ = None
        mCuSeqlensK = None
    if has_lse:
        assert sample_lse is not None
        assert sample_lse.dtype == torch.float32
        mLSE = to_cute_tensor(sample_lse, assumed_align=4)
    else:
        mLSE = None
    m_sink = (
        to_cute_tensor(sample_learnable_sink, assumed_align=4)
        if sample_learnable_sink is not None
        else None
    )
    m_ancestor = _aux_tensors(sample_ancestor_mask, sample_alibi_slopes, sample_rel_bias)
    compiled = cute.compile(
        fwd,
        mQ,
        mK,
        mV,
        mO,
        mLSE,
        softmax_scale,
        mCuSeqlensQ,
        mCuSeqlensK,
        None,
        None,
        sample_total_q_unpadded,
        None,
        sample_wsl,
        sample_wsr,
        m_sink,
        None,
        m_ancestor,
        sample_loader,
        # (o_accum, lse_accum) — split-KV partials. Only the TKV builder
        # can be asked for num_splits > 1; hybrid and bypass are always
        # single-CTA-per-row, so both slots stay None.
        None,
        None,
        current_stream,
        options="--enable-tvm-ffi",
    )
    return compiled


def _get_compiled_kernel_bypass(
    *,
    dtype: torch.dtype,
    head_dim: int,
    qhead_per_kvhead: int,
    causal: bool,
    tile_m: int,
    tile_n: int,
    q_subtile_factor: int | None,
    num_stages: int,
    num_threads: int,
    sample_q: torch.Tensor,
    sample_k_dummy: torch.Tensor,
    sample_v_dummy: torch.Tensor,
    sample_o: torch.Tensor,
    softmax_scale: float,
    sample_k_kv_4d: torch.Tensor,
    sample_v_kv_4d: torch.Tensor,
    is_local: bool,
    is_varlen: bool,
    is_paged: bool,
    paged_block_size: int,
    sample_cu_seqlens_q: torch.Tensor | None,
    sample_cu_seqlens_k: torch.Tensor | None,
    splitd_pipeline_v: bool,
    splitd_warpspec: bool = False,
    has_lse: bool,
    sample_lse: torch.Tensor | None,
    sample_learnable_sink: torch.Tensor | None,
    lpt: bool,
    element_size: int,
    # Split-KV: see :func:`_get_compiled_kernel_tkv`. The split lives in
    # the mainloop and epilogue this kernel class inherits, so the same
    # samples shape the partial buffers at the cute.compile boundary.
    num_splits: int = 1,
    sample_o_accum: torch.Tensor | None = None,
    sample_lse_accum: torch.Tensor | None = None,
    sample_ancestor_mask: torch.Tensor | None = None,
    softcap: float = 0.0,
    sample_alibi_slopes: torch.Tensor | None = None,
    sample_rel_bias: RelBias | None = None,
    token_sink: bool = False,
):
    "Compile the raw bf16/fp16 bypass prefill kernel."
    from tkv.kernels.cuda.prefill.turbo_attn_cute_bypass import TurboAttnCuteBypass

    _require_supported_arch("TurboAttnCuteBypass")
    use_pack_gqa = _use_pack_gqa(qhead_per_kvhead)
    cute_dtype = {torch.bfloat16: cutlass.BFloat16, torch.float16: cutlass.Float16}[dtype]
    fwd_cls = TurboAttnCuteBypass
    fwd_kwargs = dict(
        is_causal=(causal and not is_local),
        is_local=is_local,
        pack_gqa=use_pack_gqa,
        tile_m=tile_m,
        tile_n=tile_n,
        q_subtile_factor=q_subtile_factor,
        num_stages=num_stages,
        num_threads=num_threads,
        softcap=softcap,
        alibi=sample_alibi_slopes is not None,
        rel_bias=sample_rel_bias is not None,
        rel_bias_extent=int(sample_rel_bias.extent) if sample_rel_bias is not None else 0,
        token_sink=token_sink,
        mask_mod=None,
        tree_mask=sample_ancestor_mask is not None,
        is_paged=is_paged,
        paged_block_size=paged_block_size,
        lpt=lpt,
        element_size=element_size,
        pipeline_v=splitd_pipeline_v,
        warp_spec=splitd_warpspec,
        num_splits=num_splits,
        # V-fill strategy per head_dim (already in the kernel cache key):
        # synchronous L1-served V gather at D >= 512 (register-spill-bound),
        # cp.async V at D <= 256.
        sync_v_fill=head_dim >= 512,
    )
    fwd = fwd_cls(
        cute_dtype,
        head_dim,
        head_dim,
        qhead_per_kvhead,
        **fwd_kwargs,
    )
    mQ = to_cute_tensor(sample_q, assumed_align=_q_assumed_align(sample_q))
    mK = to_cute_tensor(sample_k_dummy)
    mV = to_cute_tensor(sample_v_dummy)
    mO = to_cute_tensor(sample_o)
    # See _get_compiled_kernel_tkv: kernel-boundary loader is a tuple
    # because cute-DSL doesn't accept arbitrary Python class instances.
    if is_paged:
        sample_page_table = torch.zeros(1, 1, dtype=torch.int32, device=sample_q.device)
        sample_loader = (
            to_cute_tensor(sample_k_kv_4d, assumed_align=16),
            to_cute_tensor(sample_v_kv_4d, assumed_align=16),
            to_cute_tensor(sample_page_table, assumed_align=4),
        )
    else:
        sample_loader = (
            to_cute_tensor(sample_k_kv_4d, assumed_align=16),
            to_cute_tensor(sample_v_kv_4d, assumed_align=16),
        )
    current_stream = cute.runtime.make_fake_stream(use_tvm_ffi_env_stream=True)
    sample_wsl = cutlass.Int32(0) if is_local else None
    sample_wsr = cutlass.Int32(0) if is_local else None
    # Dynamic scalar (value traced, not baked): the varlen Q's real token count.
    sample_total_q_unpadded = cutlass.Int32(sample_q.shape[0]) if is_varlen else None
    if is_varlen:
        assert sample_cu_seqlens_q is not None and sample_cu_seqlens_k is not None
        mCuSeqlensQ = to_cute_tensor(sample_cu_seqlens_q)
        mCuSeqlensK = to_cute_tensor(sample_cu_seqlens_k)
    else:
        mCuSeqlensQ = None
        mCuSeqlensK = None
    mLSE = to_cute_tensor(sample_lse, assumed_align=4) if has_lse else None
    m_sink = (
        to_cute_tensor(sample_learnable_sink, assumed_align=4)
        if sample_learnable_sink is not None
        else None
    )
    if num_splits > 1:
        assert sample_o_accum is not None and sample_lse_accum is not None, (
            "num_splits > 1 requires sample_o_accum / sample_lse_accum"
        )
        # Full head_dim, for the same reason the TKV builder asserts it:
        # the combine is D-split-agnostic and must see whole rows. The
        # bypass kernel pins ``o_dsplit == 1``, so the epilogue writes one
        # column range per row here — but a narrowed partial would still
        # be silently wrong the day that changes.
        assert int(sample_o_accum.shape[-1]) == int(head_dim), (
            f"split-KV partial must be full head_dim wide ({head_dim}), got "
            f"{int(sample_o_accum.shape[-1])}"
        )
        mOaccum = to_cute_tensor(sample_o_accum, assumed_align=16)
        mLSEaccum = to_cute_tensor(sample_lse_accum, assumed_align=4)
    else:
        mOaccum = None
        mLSEaccum = None
    m_ancestor = _aux_tensors(sample_ancestor_mask, sample_alibi_slopes, sample_rel_bias)
    compiled = cute.compile(
        fwd,
        mQ,
        mK,
        mV,
        mO,
        mLSE,
        softmax_scale,
        mCuSeqlensQ,
        mCuSeqlensK,
        None,
        None,
        sample_total_q_unpadded,
        None,
        sample_wsl,
        sample_wsr,
        m_sink,
        None,
        m_ancestor,
        sample_loader,
        mOaccum,
        mLSEaccum,
        current_stream,
        options="--enable-tvm-ffi",
    )
    return compiled


# ── turbo_prefill helpers ──────────────────────────────────────────

# Conservative cross-arch floor for the opt-in dynamic smem budget. The
# 228 KB opt-in tier is datacenter-only (sm_90/sm_100); the consumer
# tiers (sm_89/sm_120) sit just under 100 KB per block, so the floor has
# to clear the smallest of those rather than assume the datacenter tier.
# It is only a floor: ``_device_smem_budget`` reads the running device's
# ``shared_memory_per_block_optin`` property and uses that instead
# whenever it is larger.
_SMEM_BUDGET_FLOOR = 96 * 1024
# The packed-code ring's CTA-resident codebooks (at most 2 KB each side, the
# 8-bit scalar table) and the smem struct's alignment padding.
_RING_FIXED_BYTES = 4096
# Wide-MMA M dimension; the smallest tile_m the shrink loop will produce
# is num_warps * MMA_M.
_MMA_M = 16

# Per-device cache of the opt-in dynamic smem budget (bytes).
_SMEM_BUDGET_CACHE: dict[int, int] = {}


def _device_smem_budget(device: torch.device) -> int:
    """Opt-in dynamic smem budget (bytes) for ``device``, floored at
    :data:`_SMEM_BUDGET_FLOOR`."""
    if device.type != "cuda":
        # Host tensors under an offline compile: sized for its target arch.
        target = _offline_target()
        if target is not None:
            return max(_SMEM_BUDGET_FLOOR, target.smem_optin)
    idx = device.index if device.index is not None else torch.cuda.current_device()
    with _CACHE_LOCK:
        budget = _SMEM_BUDGET_CACHE.get(idx)
    if budget is None:
        props = torch.cuda.get_device_properties(idx)
        optin = int(getattr(props, "shared_memory_per_block_optin", 0) or 0)
        budget = max(_SMEM_BUDGET_FLOOR, optin)
        with _CACHE_LOCK:
            _SMEM_BUDGET_CACHE[idx] = budget
    return budget


# Split-D routing resolvers live in the torch/cutlass-free sibling
# module so the CPU test tier and bench_attestation can import them
# without the GPU stack; re-exported here for GPU callers.
from tkv.kernels.cuda.prefill._split_d_flags import (  # noqa: F401,E402
    _resolve_splitd_packed_k,
    _resolve_splitd_pipeline_v,
    _resolve_splitd_warpspec,
)
from tkv.kernels.cuda.prefill._split_d_flags import (  # noqa: E402
    refresh_env_cache as _refresh_split_d_flags,
)

# Hoisted env snapshot for the per-call hot path: tkv_flags() rebuilds
# the whole flag dataclass on every call, and _resolve_runtime_flags
# asks for it more than once per dispatch. Snapshotted once here;
# refresh_env_cache() re-reads.
_ENV_PREFILL_LPT: str = "auto"
_ENV_PREFILL_ELEMENT_SIZE: str = "auto"


def refresh_env_cache() -> None:
    "Refresh cached environment settings for prefill dispatch."
    global _DISPATCH_TIMING_ENABLED, _ENV_PREFILL_LPT, _ENV_PREFILL_ELEMENT_SIZE
    _refresh_split_d_flags()
    # The int8 prefill launch path keeps its own snapshot; refreshing here
    # keeps the one boot-time and per-test re-read covering both routes.
    from tkv.kernels.cuda.prefill.turbo_attn_int8 import (
        refresh_env_cache as _refresh_int8_launch_flags,
    )

    _refresh_int8_launch_flags()
    _flags = tkv_flags()
    _ENV_PREFILL_LPT = _flags.prefill_lpt
    _ENV_PREFILL_ELEMENT_SIZE = _flags.prefill_element_size
    was = _DISPATCH_TIMING_ENABLED
    _DISPATCH_TIMING_ENABLED = _flags.dispatch_timing
    if _DISPATCH_TIMING_ENABLED and not was:
        import atexit

        atexit.register(_dump_dispatch_timing)


refresh_env_cache()


def _autotune_tile_smem(
    D: int,
    tile_m: int,
    tile_n: int,
    num_stages: int,
    num_threads: int,
    *,
    smem_budget: int = _SMEM_BUDGET_FLOOR,
    elem_bytes: int = 2,
    ring_row_bytes: int = 0,
):
    """Pick (tile_m, tile_n, num_stages) that fits ``smem_budget``.

    Shrink ``tile_n`` first then ``tile_m`` (never below
    ``num_warps * _MMA_M``). ``ring_row_bytes`` > 0 is a packed-code ring:
    ``num_stages`` stages of that many bytes per key beside single bf16 tiles.
    """
    num_warps = num_threads // 32
    min_tile_m = num_warps * _MMA_M

    def need(tm, tn):
        if ring_row_bytes:
            # + the two codebooks and the struct's alignment padding. At D <= 128
            # Q waits in registers and the K/V tiles reuse sQ (q_in_regs).
            rows = max(tm, 2 * tn) if D <= 128 else tm + 2 * tn
            return rows * D * elem_bytes + num_stages * tn * ring_row_bytes + _RING_FIXED_BYTES
        return (tm + 2 * tn * num_stages) * D * elem_bytes

    smem_bytes = need(tile_m, tile_n)
    while smem_bytes > smem_budget and tile_n > 16:
        tile_n //= 2
        smem_bytes = need(tile_m, tile_n)
    while smem_bytes > smem_budget and tile_m > min_tile_m:
        tile_m //= 2
        smem_bytes = need(tile_m, tile_n)
    assert smem_bytes <= smem_budget, (
        f"prefill tile auto-tune failed: D={D} tile_m={tile_m} tile_n={tile_n} "
        f"requires {smem_bytes} B > budget {smem_budget} B"
    )
    return tile_m, tile_n, num_stages


# ── Per-shape-class tile defaults ─────────────────────────────────────
#
# Per-shape-class default (tile_m, tile_n). This table overrides the
# dispatcher's (64, 64) only for classes that need a different tile;
# unknown shapes fall back to (64, 64). `q_subtile_factor` is omitted
# (read only by the block-sparse path, ignored by the dense path).
_TILE_DEFAULTS_BY_CLASS: dict[str, tuple[int, int, int | None]] = {
    "splitd_d512": (64, 64, None),
    "d256": (64, 64, None),
    "d128_lowH": (64, 64, None),
    "d128_highH": (64, 64, None),
    # One tile for all of D=64. The only shape where a different tile
    # would pay is keyed on the batch size, and a batch-keyed tile is a
    # batch-keyed output — see :func:`_shape_class`.
    "d64": (64, 64, None),
}
_TILE_FALLBACK: tuple[int, int, int | None] = (64, 64, None)

# Split-D-specific tile overrides on top of the shared table. None
# currently: split-D uses the same tiles as the shared table.
_TILE_SPLITD_OVERRIDES: dict[str, tuple[int, int, int | None]] = {}

# ── Warp-spec (producer/consumer) per-D tiles ─────────────────────────
#
# The warp-spec ring is a 256-thread CTA (4 MMA + 4 fill warps) with a
# 2-stage sK/sV double-buffer. Eligible head-dims are those whose tile +
# 2-stage ring fits sm_89's 99 KB opt-in (tile_m >= num_mma_warps*16 = 64
# for the 4-warp MMA). Module-level (not function-local) so bench
# harnesses can A/B a tile and the values sit beside the other tile
# tables.
#
# D=512 is NOT listed: it forces o_dsplit=2 (acc_O spill avoidance) and
# the warp-spec consumer is single-pass (o_dsplit is mutually exclusive
# with warp_spec), so D=512 rides the uniform mainloop — with its own
# overlap levers on the codec loader (_SPLITD_REG_PREFETCH, _SPLITD_DUAL_O).
_WS_TILES: dict[int, tuple[int, int]] = {128: (64, 64), 256: (64, 32)}

# Uniform-mainloop register prefetch at D >= 512 (see ``turbo_prefill``).
# Module-level so a bench harness can A/B it in one process; it is part of
# the kernel cache key.
_SPLITD_REG_PREFETCH: bool = True
# Dual O groups at D >= 512 (see ``TurboAttnCute.dual_o``): the two Route 1
# O/V passes run concurrently as two 4-warp groups of a 256-thread CTA.
# Same per-element instruction sequence as the two-pass kernel, so the same
# bits; module-level for the same A/B reason, and part of the cache key.
_SPLITD_DUAL_O: bool = True


def _shape_class(D: int, H_kv: int) -> str:
    "Return the shape class used to select default tiles."
    if D >= 512:
        return "splitd_d512"
    if D == 256:
        return "d256"
    if D == 128:
        return "d128_lowH" if H_kv <= 4 else "d128_highH"
    if D == 64:
        return "d64"
    # D ∈ {72, 96, 192, 256, ...} have no class of their own — fall back.
    return "_unknown"


# Chunked long-prefill regime (query chunk ≪ KV): bf16 KV DRAM traffic
# scales with num_m_blocks × S_kv, so KV-bound cells want a wider tile_m
# where packGQA keeps it dense (ratio 1 or ≥ 8).
# Shared by BOTH kernel classes so the codec and bypass routes pick the
# same tile for a given cell.
#
# The pair has to sit far enough above an ordinary prefill that a
# symmetric chunk never trips it, and low enough that a real chunked
# long-prefill does — it is the ONLY way sequence length reaches the
# kernel-cache key, so moving it moves the closure the boot warmup has
# to enumerate. ``test_prewarm_probes_straddle_the_asym_long_threshold``
# in tests/test_prefill_kernel_closure_is_bounded.py pins the probes to
# both sides of it.
_ASYM_LONG_MIN_KV = 16384
_ASYM_LONG_MIN_RATIO = 4


def _is_asym_long(S_q: int | None, S_kv: int | None) -> bool:
    return (
        S_q is not None
        and S_kv is not None
        and S_kv >= _ASYM_LONG_MIN_RATIO * S_q
        and S_kv >= _ASYM_LONG_MIN_KV
    )


def _asym_long_tiles(
    cls: str, loader_kind: str | None, qhead_ratio: int
) -> tuple[int, int, int | None] | None:
    "Return asym-long tile overrides, if configured."
    return None


def _select_default_tiles(
    D: int,
    H_kv: int,
    *,
    H_q: int | None = None,
    S_q: int | None = None,
    S_kv: int | None = None,
    loader_kind: str | None = None,
) -> tuple[int, int, int | None]:
    "Select default tiles for the given shape and sequence lengths."
    cls = _shape_class(D, H_kv)
    if _is_asym_long(S_q, S_kv) and H_q is not None:
        tiles = _asym_long_tiles(cls, loader_kind, H_q // max(1, H_kv))
        if tiles is not None:
            return tiles
    if cls in _TILE_SPLITD_OVERRIDES:
        return _TILE_SPLITD_OVERRIDES[cls]
    return _TILE_DEFAULTS_BY_CLASS.get(cls, _TILE_FALLBACK)


# Sentinel: caller-omitted (dispatcher resolves from the per-shape table).
# Distinct from any int the user could pass; the resolution happens before
# the value is used so the kernel cache key sees only the resolved int.
_AUTO = -1


def _detached(t: torch.Tensor) -> torch.Tensor:
    "Detach a tensor only if it requires gradients."
    return t.detach() if t.requires_grad else t


# NOTE on argument marshalling: the ``--enable-tvm-ffi`` compiled
# callable is a ``tvm_ffi.core.Function`` whose per-argument torch →
# DLPack conversion happens in C and which accepts *only* plain tensors —
# pre-converted cute/TensorAdapter wrappers are rejected with a type
# error. There is nothing to gain from caching pre-marshalled args here.


def _resolve_runtime_flags(
    causal: bool,
    is_local: bool,
    loader: PrefillLoader,
    lpt: bool | None,
    element_size: int | None,
):
    "Resolve runtime flags from keyword arguments or cached environment settings."
    if lpt is None:
        env = _ENV_PREFILL_LPT
        if env in ("auto", ""):
            lpt_flag = bool(causal or is_local)
        elif env in ("1", "true", "on"):
            lpt_flag = True
        elif env in ("0", "false", "off"):
            lpt_flag = False
        else:
            raise ValueError(f"TKV_PREFILL_LPT must be one of {{0, 1, auto}}, got {env!r}")
    else:
        lpt_flag = bool(lpt)
    if element_size is None:
        env = _ENV_PREFILL_ELEMENT_SIZE
        if env in ("auto", ""):
            element_size_val = prefill_format_for(loader).element_size(loader)
        else:
            try:
                element_size_val = int(env)
            except ValueError as err:
                raise ValueError(
                    f"TKV_PREFILL_ELEMENT_SIZE must be one of {{auto, 1, 2, 4}}, got {env!r}"
                ) from err
            if element_size_val not in (1, 2, 4):
                raise ValueError(
                    f"TKV_PREFILL_ELEMENT_SIZE must be one of {{auto, 1, 2, 4}}, got {element_size_val}"
                )
    else:
        element_size_val = int(element_size)
        if element_size_val not in (1, 2, 4):
            raise ValueError(f"element_size must be one of {{1, 2, 4}}, got {element_size_val}")
    return lpt_flag, element_size_val


def _validate_tkv_dtypes(*, cache_axes, q_dtype, k_format_dtypes, v_format_dtypes, is_paged):
    # format_tensors order: (packed, norms, centroids), plus the hybrid extras
    # (fresh, cached_len, fresh_off) on the K side, checked by the hybrid hook.
    k_bw, v_bw = int(cache_axes[0]), int(cache_axes[1])
    # TKV codec range — 2/4/8 take byte-aligned fast paths in
    # tkv_fill, 3/5/6/7 take the per-element bitstream extract.
    assert 2 <= k_bw <= 8, f"k_bw must be in [2, 8] (TKV codec range), got {k_bw}"
    assert 2 <= v_bw <= 8, f"v_bw must be in [2, 8] (TKV codec range), got {v_bw}"
    k_packed_dt, k_norms_dt, k_cent_dt = k_format_dtypes[:3]
    v_packed_dt, v_norms_dt, v_cent_dt = v_format_dtypes[:3]
    if is_paged:
        assert k_packed_dt == torch.int32 and v_packed_dt == torch.int32, (
            f"paged k/v_packed must be int32, got {k_packed_dt}/{v_packed_dt}"
        )
    else:
        assert k_packed_dt == torch.uint8 and v_packed_dt == torch.uint8, (
            f"non-paged k/v_packed must be uint8, got {k_packed_dt}/{v_packed_dt}"
        )
    assert k_norms_dt == torch.bfloat16 and v_norms_dt == torch.bfloat16, (
        f"k/v_norms must be bfloat16, got {k_norms_dt}/{v_norms_dt}"
    )
    assert k_cent_dt == torch.float32 and v_cent_dt == torch.float32, (
        f"k/v_centroids must be float32, got {k_cent_dt}/{v_cent_dt}"
    )


def _validate_hybrid_dtypes(**kw):
    _validate_tkv_dtypes(**kw)
    # format_tensors order: (packed, norms, centroids, fresh, cached_len, fresh_off).
    q_dtype = kw["q_dtype"]
    k_fresh_dt, cl_dt, fo_dt = kw["k_format_dtypes"][3:6]
    v_fresh_dt = kw["v_format_dtypes"][3]
    assert k_fresh_dt == q_dtype and v_fresh_dt == q_dtype, (
        f"hybrid fresh k/v must match q.dtype={q_dtype}, got {k_fresh_dt}/{v_fresh_dt}"
    )
    assert cl_dt == torch.int32 and fo_dt == torch.int32, (
        f"hybrid cached_len/fresh_off must be int32, got {cl_dt}/{fo_dt}"
    )


def _validate_bypass_dtypes(*, q_dtype, k_format_dtypes, v_format_dtypes, **_):
    # format_tensors order: (kv,)
    (k_kv_dt,) = k_format_dtypes
    (v_kv_dt,) = v_format_dtypes
    assert k_kv_dt == q_dtype and v_kv_dt == q_dtype, (
        f"bypass k/v must match q.dtype={q_dtype}, got {k_kv_dt}/{v_kv_dt}"
    )


def _prefill_cache_key(
    loader_key: tuple,
    *,
    q_dtype,
    head_dim,
    qhead_per_kvhead,
    causal,
    tile_m,
    tile_n,
    q_subtile_factor,
    num_stages,
    num_threads,
    batch,
    h_kv,
    is_local,
    is_varlen,
    is_paged,
    paged_block_size,
    splitd_pipeline_v,
    splitd_packed_k,
    splitd_warpspec,
    splitd_reg_prefetch,
    splitd_dual_o,
    has_lse,
    has_sink,
    has_ancestor_mask,
    lpt,
    element_size,
    num_splits,
    softcap_axis=(),
    alibi_axis=(),
    rel_bias_axis=(),
    token_sink_axis=(),
) -> tuple:
    "Build the kernel-cache key from format axes and launch geometry."
    return (
        *loader_key,
        q_dtype,
        head_dim,
        qhead_per_kvhead,
        causal,
        tile_m,
        tile_n,
        q_subtile_factor,
        num_stages,
        num_threads,
        batch,
        h_kv,
        is_local,
        is_varlen,
        is_paged,
        paged_block_size,
        splitd_pipeline_v,
        splitd_packed_k,
        splitd_warpspec,
        splitd_reg_prefetch,
        splitd_dual_o,
        has_lse,
        has_sink,
        has_ancestor_mask,
        lpt,
        element_size,
        # num_splits is a kernel constexpr (it selects the partial
        # epilogue and the per-split n_block range), not a launch scalar.
        num_splits,
        # Score-transform axes join the key only when set: a model with
        # neither feature keeps the key (and the baked kernel) it always had.
        *softcap_axis,
        *alibi_axis,
        *rel_bias_axis,
        *token_sink_axis,
    )


# ── Bundled prefill formats ──────────────────────────────────────────
# The three kernel classes share one launch ABI and one cache key and differ
# in how they read their tensors; each registers the hooks below. A new format
# registers the same way from its own module (docs/writing_a_loader.md).

# Compile-time arguments every kernel class takes; the codec and bypass
# classes add the keys named beside them.
_COMPILE_BASE_KEYS = (
    "sample_ancestor_mask",
    "dtype",
    "head_dim",
    "qhead_per_kvhead",
    "causal",
    "tile_m",
    "tile_n",
    "q_subtile_factor",
    "num_stages",
    "num_threads",
    "sample_q",
    "sample_k_dummy",
    "sample_v_dummy",
    "sample_o",
    "softmax_scale",
    "is_local",
    "is_varlen",
    "is_paged",
    "paged_block_size",
    "sample_cu_seqlens_q",
    "sample_cu_seqlens_k",
    "splitd_pipeline_v",
    "splitd_warpspec",
    "has_lse",
    "sample_lse",
    "sample_learnable_sink",
    "softcap",
    "sample_alibi_slopes",
    "sample_rel_bias",
    "token_sink",
    "lpt",
    "element_size",
)
_COMPILE_SPLIT_KEYS = ("num_splits", "sample_o_accum", "sample_lse_accum")
_COMPILE_CODEC_KEYS = ("splitd_packed_k", "splitd_reg_prefetch", "splitd_dual_o")


def _pick(request, keys) -> dict:
    return {k: request[k] for k in keys}


def _contiguous(t: torch.Tensor) -> torch.Tensor:
    # Production callers feed contiguous tensors, so the explicit check skips
    # the no-op ``.contiguous()`` call on the hot path.
    return t if t.is_contiguous() else t.contiguous()


def _kv_head_geometry(loader, packed_extent_scale, is_varlen, is_paged, tile_n):
    "Return the KV extent, head count, and K/V dimensions."
    k = loader.format_tensors_K[0]
    v = loader.format_tensors_V[0]
    h_kv = k.shape[2]
    if is_varlen and is_paged:
        return tile_n + 1, h_kv, k.shape[3] * packed_extent_scale, v.shape[3] * packed_extent_scale
    return k.shape[1], h_kv, k.shape[3], v.shape[3]


def _bypass_geometry(loader, *, head_dim, is_varlen, is_paged, tile_n):
    s_kv, h_kv, k_dim, _ = _kv_head_geometry(loader, 1, is_varlen, is_paged, tile_n)
    assert k_dim == head_dim
    return s_kv, h_kv


def _tkv_geometry(loader, *, head_dim, is_varlen, is_paged, tile_n):
    s_kv, h_kv, k_dim, v_dim = _kv_head_geometry(loader, 4, is_varlen, is_paged, tile_n)
    # A row is ceil(D * bw / 8) bytes rounded up to the u32 the fill reads
    # it in (prefill_row_bytes); the codec's own power-of-two rows are
    # already whole words, so the rounding only admits a loader packing
    # an unpadded head_dim whose exact byte count is not.
    expected_k = prefill_row_bytes(loader.k_bw, head_dim)
    expected_v = prefill_row_bytes(loader.v_bw, head_dim)
    assert k_dim == expected_k, f"k_packed_dim={k_dim} != expected {expected_k} for K{loader.k_bw}"
    assert v_dim == expected_v, f"v_packed_dim={v_dim} != expected {expected_v} for V{loader.v_bw}"
    return s_kv, h_kv


def _prepare_bypass(loader) -> PreparedPrefillKV:
    k_kv = loader.format_tensors_K[0]
    v_kv = loader.format_tensors_V[0]
    if not loader.is_paged:
        k_kv, v_kv = _contiguous(k_kv), _contiguous(v_kv)
    return PreparedPrefillKV(
        compile_kwargs={"sample_k_kv_4d": k_kv, "sample_v_kv_4d": v_kv},
        launch_tensors=(k_kv, v_kv),
    )


def _prepare_tkv(loader) -> PreparedPrefillKV:
    k_packed = loader.format_tensors_K[0]
    v_packed = loader.format_tensors_V[0]
    k_norms = loader.format_tensors_K[1]
    v_norms = loader.format_tensors_V[1]
    if not loader.is_paged:
        # The paged tensors come in pre-int32 (NB, BS, H, pd/4) and keep their
        # strided view: a reshape would materialise the whole paged cache slab.
        k_packed = _contiguous(k_packed).view(torch.int32)
        v_packed = _contiguous(v_packed).view(torch.int32)
        k_norms, v_norms = _contiguous(k_norms), _contiguous(v_norms)
    k_cent = _contiguous(loader.format_tensors_K[2])
    v_cent = _contiguous(loader.format_tensors_V[2])
    return PreparedPrefillKV(
        compile_kwargs={
            "sample_k_packed_2d": k_packed,
            "sample_k_norms_1d": k_norms,
            "sample_v_packed_2d": v_packed,
            "sample_v_norms_1d": v_norms,
            "sample_k_centroids": k_cent,
            "sample_v_centroids": v_cent,
            "k_bit_width": loader.k_bw,
            "v_bit_width": loader.v_bw,
            "vq_mode_k": loader.vq_mode_k,
            "vq_mode_v": loader.vq_mode_v,
        },
        launch_tensors=(k_packed, k_norms, k_cent, v_packed, v_norms, v_cent),
    )


def _prepare_hybrid(loader) -> PreparedPrefillKV:
    base = _prepare_tkv(loader)
    # Fresh current-chunk K/V (codec-rotated bf16) plus per-seq seam metadata.
    # The seam tensors are built int32 contiguous by the caller (the
    # HybridLoader factory asserts dtype).
    fresh_k = _contiguous(loader.format_tensors_K[3])
    fresh_v = _contiguous(loader.format_tensors_V[3])
    cached_len = loader.format_tensors_K[4]
    fresh_off = loader.format_tensors_K[5]
    return PreparedPrefillKV(
        compile_kwargs={
            **base.compile_kwargs,
            "sample_fresh_k": fresh_k,
            "sample_fresh_v": fresh_v,
            "sample_cached_len": cached_len,
            "sample_fresh_off": fresh_off,
        },
        launch_tensors=(*base.launch_tensors, fresh_k, fresh_v, cached_len, fresh_off),
    )


def _compile_bypass(loader, prepared, request):
    return _get_compiled_kernel_bypass(
        **_pick(request, _COMPILE_BASE_KEYS + _COMPILE_SPLIT_KEYS), **prepared.compile_kwargs
    )


def _compile_tkv(loader, prepared, request):
    return _get_compiled_kernel_tkv(
        **_pick(request, _COMPILE_BASE_KEYS + _COMPILE_CODEC_KEYS + _COMPILE_SPLIT_KEYS),
        **prepared.compile_kwargs,
    )


def _compile_hybrid(loader, prepared, request):
    return _get_compiled_kernel_hybrid(
        **_pick(request, _COMPILE_BASE_KEYS), **prepared.compile_kwargs
    )


def _codec_element_size(loader) -> int:
    return max(1, max(loader.k_bw, loader.v_bw) // 8)


def _even_pair_aligned(t: torch.Tensor) -> bool:
    return (
        t.dtype == torch.bfloat16
        and t.data_ptr() % 4 == 0
        and t.stride(-1) == 1
        and all(st % 2 == 0 for st in t.stride()[:-1])
    )


def _chunk_aligned(t: torch.Tensor) -> bool:
    es = t.element_size()
    return t.data_ptr() % 16 == 0 and all((st * es) % 16 == 0 for st in t.stride()[:-1])


def _tkv_ring_row_bytes(loader, head_dim: int) -> int | None:
    """Packed K + V bytes of one key plus its two norm-pair words, when the
    tensors take the ring's whole-chunk copies (TurboAttnCute.codec_ring)."""
    if head_dim % 16 or (head_dim * loader.k_bw) % 128 or (head_dim * loader.v_bw) % 128:
        return None
    kp, kn = loader.format_tensors_K[0], loader.format_tensors_K[1]
    vp, vn = loader.format_tensors_V[0], loader.format_tensors_V[1]
    if not (_chunk_aligned(kp) and _chunk_aligned(vp)):
        return None
    if not (_even_pair_aligned(kn) and _even_pair_aligned(vn)):
        return None
    return head_dim * (loader.k_bw + loader.v_bw) // 8 + 8


# The warp-spec producer's cp.async commit-and-drain per block overlaps at
# D=256 (the served bf16 shape) but serialises at D=128 with H_kv >= 4; the
# codec's synchronous dequant fill overlaps at every D in _WS_TILES.
register_prefill_format(
    PrefillFormat(
        loader_cls=BypassLoader,
        name="bypass",
        geometry=_bypass_geometry,
        prepare=_prepare_bypass,
        compile=_compile_bypass,
        validate_dtypes=_validate_bypass_dtypes,
        warpspec_ok=lambda loader, head_dim: head_dim == 256,
        ring_row_bytes=lambda loader, head_dim: 0 if head_dim <= 256 else None,
        split_kv=True,
    )
)
register_prefill_format(
    PrefillFormat(
        loader_cls=TkvLoader,
        name="tkv",
        geometry=_tkv_geometry,
        prepare=_prepare_tkv,
        compile=_compile_tkv,
        validate_dtypes=_validate_tkv_dtypes,
        element_size=_codec_element_size,
        warpspec_ok=lambda loader, head_dim: True,
        packed_k_ok=lambda loader, head_dim: loader.k_bw == 4,
        reg_prefetch_ok=lambda loader, head_dim: loader.k_bw == 4 and loader.v_bw == 4,
        ring_row_bytes=_tkv_ring_row_bytes,
        split_kv=True,
    )
)
# The fresh-diagonal loader switches its KV source per position at a per-seq
# seam that a split range would cut across, so it has no split-KV; its fill
# also cannot feed the packed-K or register-prefetch mainloops, which bypass
# the load hook.
register_prefill_format(
    PrefillFormat(
        loader_cls=HybridLoader,
        name="hybrid",
        geometry=_tkv_geometry,
        prepare=_prepare_hybrid,
        compile=_compile_hybrid,
        validate_dtypes=_validate_hybrid_dtypes,
        element_size=_codec_element_size,
        warpspec_ok=lambda loader, head_dim: True,
    )
)


def turbo_prefill(
    q: torch.Tensor,  # (B, S_q, H_q, D) bf16/fp16 OR (1, total_q, H_q, D) varlen
    *,
    loader: PrefillLoader,
    causal: bool = True,
    softmax_scale: float | None = None,
    # Tile knobs default to the _AUTO sentinel: the dispatcher then
    # picks the per-shape-class tile via `_select_default_tiles`. To pin a
    # specific tile size pass the int explicitly.
    tile_m: int = _AUTO,
    tile_n: int = _AUTO,
    # q_subtile_factor: the dense path doesn't read it; kept here for
    # symmetry and to let block-sparse callers pin a non-None factor
    # in a future loader.
    q_subtile_factor: int | None = None,
    num_stages: int = 1,
    num_threads: int = 128,
    window_size_left: int | None = None,
    window_size_right: int | None = None,
    cu_seqlens_q: torch.Tensor | None = None,
    cu_seqlens_k: torch.Tensor | None = None,
    max_seqlen_q: int | None = None,
    max_seqlen_k: int | None = None,
    # Cold-tier softmax-LSE emit. None => no-LSE PTX path. Shape
    # contract: (total_q, H_q) varlen / (B, S_q, H_q) padded, fp32.
    lse_out: torch.Tensor | None = None,
    # Per-head learnable-sink bias for the softmax denominator. Shape
    # [num_heads_q] fp32; None => HAS_SINK=false at compile.
    learnable_sink: torch.Tensor | None = None,
    # Attention logit soft-cap: each scaled score s becomes
    # ``softcap * tanh(s / softcap)`` before masking and softmax. 0 = off.
    softcap: float = 0.0,
    # Per-query-head ALiBi slopes, fp32 ``[H_q]`` on the device: each score
    # gains ``slope[h] * (k_pos - q_pos)`` with absolute positions (the
    # query's index shifted by ``seqlen_k - seqlen_q``). None = off.
    alibi_slopes: torch.Tensor | None = None,
    # Additive low-rank relative bias (tkv.rel_bias.RelBias): added to every score after the
    # softmax scale, with absolute positions (the query's index shifted by ``seqlen_k -
    # seqlen_q``). Varlen launches only (the factors are indexed by the packed token row);
    # exclusive with softcap and ALiBi. ``learnable_sink`` may then also be per-token
    # ``[total_q, H_q]``.
    rel_bias: RelBias | None = None,
    # Ancestors-only masking over the trailing ``seqlen_q`` keys, for a
    # speculative-decode TREE. ``(M, M)`` (one tree for every sequence) or
    # ``(B, M, M)`` (one per sequence) int32, nonzero at ``[i, j]`` iff block
    # key ``j`` is node ``i``'s ancestor or ``i`` itself.
    # Composes with causal rather than replacing it.
    ancestor_mask: torch.Tensor | None = None,
    # Tile-scheduler features (math unchanged, scheduler-only).
    lpt: bool | None = None,
    element_size: int | None = None,
    # Split-KV fan-out (decode-shaped work). 1 = one CTA per (m_block,
    # kv_head, seq) walks the whole KV range. >1 splits that range over
    # that many CTAs, each writing an fp32 (O, LSE) partial, and a combine
    # pass merges them. The point is grid width: a B=1 MTP-verify chunk is
    # 1 m_block x H_kv CTAs, far short of filling the GPU however fast the
    # mainloop is.
    num_splits: int = 1,
    # Caller-owned output, written in place and returned: ``q``'s shape (or,
    # varlen, its ``(total_q, H_q, D)`` squeeze), ``q``'s dtype and device,
    # contiguous. ``None`` allocates one. A caller that would otherwise copy
    # the result into its own buffer passes that buffer and skips the copy.
    out: torch.Tensor | None = None,
) -> torch.Tensor:
    "Run prefill attention using a registered loader format."
    _timing = _DISPATCH_TIMING_ENABLED
    if _timing:
        _t_start = _t0 = time.perf_counter_ns()

    if not isinstance(loader, PrefillLoader):
        raise TypeError(f"turbo_prefill requires loader=PrefillLoader, got {type(loader)!r}")
    window_size_left, window_size_right = stated_window(causal, window_size_left, window_size_right)
    # The format registration is the only thing that knows this loader's
    # geometry, constraints, cache key and launch ABI; an unregistered class
    # stops here, before any tensor work.
    fmt = prefill_format_for(loader)
    # Host tensors under an offline target compile for it and launch nothing
    # (tkv.kernels.cute_offline).
    _offline = None if q.is_cuda else _offline_target()

    is_varlen = (cu_seqlens_q is not None) and (cu_seqlens_k is not None)
    assert (cu_seqlens_q is None) == (cu_seqlens_k is None), (
        "cu_seqlens_q and cu_seqlens_k must both be provided or both be None"
    )
    if is_varlen:
        assert q.dim() == 4 and q.shape[0] == 1, (
            f"varlen q must be (1, total_q, H_q, D), got {tuple(q.shape)}"
        )
    D = q.shape[3]
    # ── head_dim admissibility ───────────────────────────────────────
    # The kernel pads head_dim up to a multiple of 16 for the QK
    # contraction and predicates the [head_dim, tile_hdim) tail off: the
    # Q load zero-fills it, the O store drops it, and every bundled K/V
    # fill (bypass, codec, hybrid — scalar and vq_mode alike) consumes
    # the kernel's per-chunk tail predicate (tKpK / tVpV, computed once
    # per CTA) and zero-fills the chunks it marks. The fills work in
    # 128-bit (8-element) chunks, so a chunk is wholly in range or wholly
    # tail; a head_dim that splits a chunk has no representable
    # predicate. An unhandled tail is a finite, plausible, wrong
    # attention output, so that boundary is a refusal and not a warning.
    if int(D) % 8 != 0:
        raise NotImplementedError(
            f"turbo_prefill needs head_dim % 8 == 0, got head_dim={int(D)}; the "
            "head-dim tail is zero-filled in 128-bit (8-element) chunks"
        )
    is_paged = loader.is_paged
    paged_block_size = loader.paged_block_size

    # ── Split-KV eligibility ──────────────────────────────────────────
    # REFUSE rather than silently fall back to num_splits=1: a caller
    # that asked for the split grid and got the single-CTA grid would be
    # measured as if the split ran.
    _num_splits = max(1, int(num_splits))
    _request = PrefillRequest(
        head_dim=int(D), num_splits=_num_splits, is_varlen=is_varlen, is_paged=is_paged
    )
    _reason = fmt.unsupported_reason(loader, _request)
    if _reason is not None:
        raise ValueError(_reason)
    if fmt.min_capability is not None and (q.is_cuda or _offline is not None):
        _cap = (
            _offline.capability
            if _offline is not None
            else tuple(torch.cuda.get_device_capability(q.device))
        )
        if _cap < fmt.min_capability:
            raise NotImplementedError(
                f"prefill format {fmt.name!r} needs compute capability >= "
                f"{fmt.min_capability}, got {_cap}"
            )
    if _num_splits > 1:
        if not is_varlen:
            raise ValueError(
                "num_splits > 1 requires the varlen launch: the partials are "
                "indexed by the varlen-global token index, which the padded "
                "(B, S_q, ...) launch does not have"
            )
        # The split is a property of the MAINLOOP and the EPILOGUE, both
        # owned by ``TurboAttnCute`` and inherited verbatim by the
        # bypass subclass (which overrides only the K/V fills), so the TKV
        # codec loader and the raw-bf16 bypass loader both take it. The
        # hybrid fresh-diagonal loader does NOT: its KV source switches
        # per position at a per-seq seam that a split range would cut
        # across, and it has no split-KV implementation.
        if not fmt.split_kv:
            raise ValueError(
                f"num_splits > 1 is not implemented for loader {loader.kind!r} "
                f"(its {fmt.name!r} prefill registration has split_kv=False)"
            )
        # No served caller asks for both: the int8 auto-split stands down on
        # an LSE launch, and a caller that pins a split passes no lse_out.
        if lse_out is not None:
            raise ValueError(
                "num_splits > 1 with lse_out is unsupported by design until a "
                "served path needs it; launch unsplit to get lse_out"
            )
        if learnable_sink is not None:
            raise ValueError(
                "num_splits > 1 does not support learnable_sink: a per-head "
                "sink folded into every split's denominator would be counted "
                "num_splits times"
            )
        if q.dtype is not torch.bfloat16:
            raise ValueError(f"num_splits > 1 writes its combined output in bf16, got {q.dtype}")

    # ── Per-shape-class tile defaults ──────────────────────────────────
    # Resolve the _AUTO sentinel BEFORE the smem autotune so the chosen
    # tiles are subject to the same shrink rules as a caller-pinned tile.
    # Need an early H_kv / length probe — the full geometry extraction below
    # is loader-kind-aware; we only need H_kv and the S_q/S_kv pair here.
    # The batch size is deliberately NOT probed: see _shape_class.
    if any(v == _AUTO for v in (tile_m, tile_n)):
        if is_varlen:
            _S_q_probe = int(max_seqlen_q) if max_seqlen_q is not None else int(q.shape[1])
        else:
            _S_q_probe = int(q.shape[1])
        # K-side tensor's H_kv is at axis -2 in both flat and paged
        # layouts (see TkvLoader.from_compressed / BypassLoader.from_bf16).
        _H_kv_probe = int(loader.format_tensors_K[0].shape[-2])
        # Flat layouts carry S_kv at axis -3; paged layouts don't (page
        # count), so there the probe needs the caller's max_seqlen_k.
        if max_seqlen_k is not None:
            _S_kv_probe = int(max_seqlen_k)
        elif not is_paged:
            _S_kv_probe = int(loader.format_tensors_K[0].shape[-3])
        else:
            _S_kv_probe = None
        _tm_auto, _tn_auto, _qsf_auto = _select_default_tiles(
            int(D),
            _H_kv_probe,
            H_q=int(q.shape[2]),
            S_q=_S_q_probe,
            S_kv=_S_kv_probe,
            loader_kind=loader.kind,
        )
        if tile_m == _AUTO:
            tile_m = _tm_auto
        if tile_n == _AUTO:
            tile_n = _tn_auto
        if q_subtile_factor is None:
            q_subtile_factor = _qsf_auto

    _splitd_pipeline_v = _resolve_splitd_pipeline_v()
    # Warp-spec: producer/consumer warp specialization —
    # 256-thread CTA (4 MMA + 4 fill warps), double-buffered sK/sV
    # (num_stages=2), named-barrier stage ring. Eligible for both
    # loader kinds and for varlen/paged (the fills own tail clamping
    # and page lookup); local attention keeps the uniform path.
    # Resolved BEFORE the smem autotune because it changes
    # num_threads / num_stages.
    _is_local_probe = (window_size_left is not None) or (window_size_right is not None)
    # Warp-spec is eligible at the head-dims whose 4-consumer + 4-producer
    # 256-thread CTA with a 2-stage sK/sV ring fits sm_89's 99 KB opt-in
    # smem (tile_m must be >= num_mma_warps*16 = 64 for the 4-warp MMA):
    #   D=128: (64,64) -> sQ 16K + 2x(sK 16K + sV 16K) = 80 KB
    #   D=256: (64,32) -> sQ 32K + 2x(sK 16K + sV 16K) = 96 KB
    # D=512 needs tile_m>=64 -> sQ 64K alone + 64K ring = 128 KB > 99 KB:
    # infeasible with the 4+4 layout on sm_89, kept on the native path.
    # (_WS_TILES is a module-level table — see above.)
    # Bypass (async cp.async fill) is D256-only: its producer commits +
    # drains one cp.async group per block, which overlaps at D256 (the
    # served bf16 shape) but serializes at D128 Hkv>=4. TQ's synchronous
    # dequant fill overlaps at both {128, 256}.
    #
    # D=512 forces o_dsplit=2 (acc_O spill avoidance) and the warp-spec
    # consumer is single-pass, so D=512 stays on the uniform mainloop (512
    # absent from _WS_TILES); see _splitd_dual_o below for its overlap.
    _splitd_warpspec = (
        _resolve_splitd_warpspec()
        and int(D) in _WS_TILES
        and fmt.warpspec_ok(loader, int(D))
        and not _is_local_probe
        # The warp-spec producer counts its own block iterations off
        # (n_block_max - n_block_min) and hands stages to the consumer
        # through a FULL/FREE named-barrier ring. A split-KV consumer
        # walking a sub-range would desynchronise it; the kernel
        # constructor asserts the pairing off, so keep split-KV on the
        # uniform 128-thread path.
        and _num_splits == 1
    )
    # num_stages > 1 off the warp-spec path asks for the uniform mainloop's
    # cp.async ring (TurboAttnCute.kv_ring / codec_ring); a call whose
    # format or tensors cannot take it runs one stage.
    _ring_row_bytes = None
    if int(num_stages) > 1 and not _splitd_warpspec:
        _ring_row_bytes = fmt.ring_row_bytes(loader, int(D))
    if _ring_row_bytes is None:
        num_stages = 1
    if _splitd_warpspec:
        num_threads = 256
        num_stages = 2
    tile_m, tile_n, num_stages = _autotune_tile_smem(
        D,
        tile_m,
        tile_n,
        num_stages,
        num_threads,
        smem_budget=_device_smem_budget(q.device),
        elem_bytes=2,
        ring_row_bytes=_ring_row_bytes or 0,
    )
    if _splitd_warpspec:
        # The autotune above returns a single-buffer (num_stages=1) tile;
        # warp-spec requires the 2-stage FULL/FREE ring and the fixed
        # 256-thread (4 MMA + 4 producer) CTA. Re-force both after the
        # smem solve, and pin the per-D design tile (see _WS_TILES).
        num_threads = 256
        num_stages = 2
        tile_m, tile_n = _WS_TILES[int(D)]
    # Packed-smem K: only on eligible cells — split-D sep-KV, K4, D=128,
    # dense non-paged non-varlen, tile_n covered by the packed cp.async
    # thread partition (D/32 threads per 64B row), and tile_m >= 128.
    # Ineligible cells keep the normal path even when the flag is on.
    _is_local_probe = (window_size_left is not None) or (window_size_right is not None)
    # Default routing (env unset): packed-K ON for MQA-class shapes only
    # (qhead_per_kvhead >= 8). env TKV_PREFILL_SPLITD_PACKED_K=1/0 forces
    # all-eligible/none.
    _packed_k_env = _resolve_splitd_packed_k()
    if _packed_k_env is None:
        _H_kv_pk = int(loader.format_tensors_K[0].shape[-2])
        _packed_k_on = (int(q.shape[-2]) // max(1, _H_kv_pk)) >= 8
    else:
        _packed_k_on = _packed_k_env
    _splitd_packed_k = (
        # Packed-smem K bypasses the load_K hook entirely (cp.async of
        # packed words + fragment-fill dequant), so a format opts in only
        # when its K side is the codec's packed layout.
        fmt.packed_k_ok(loader, int(D))
        and int(D) == 128
        and not is_paged
        and not is_varlen
        and not _is_local_probe
        and tile_m >= 128
        and tile_n % max(1, num_threads // (int(D) // 32)) == 0
        and _packed_k_on
    )
    # Register prefetch of the next block's packed words + norms on the
    # uniform codec mainloop (see ``TurboAttnCute._reg_prefetch_on``):
    # D >= 512 only, the head-dim with no warp-spec producer to hide the
    # fill (its sQ alone leaves no smem for a second sK/sV stage) and with
    # registers to spare beside the Route 1 half-width acc_O. Byte-for-byte
    # the same tiles as the in-line fill, so outputs are unchanged.
    _splitd_reg_prefetch = (
        bool(_SPLITD_REG_PREFETCH)
        if (
            fmt.reg_prefetch_ok(loader, int(D))
            and int(D) >= 512
            and _splitd_pipeline_v
            and not _splitd_warpspec
            and not _splitd_packed_k
        )
        else False
    )
    # Dual O groups: needs the full-width sV slab (tile_n x D) beside sQ and
    # sK, plus the two codebook tables, inside the device's per-block smem.
    # At D=512 the uniform tile (64, 16) needs 100352 B against sm_89's
    # 101376 B opt-in. The tile is the uniform kernel's own, so the online
    # softmax walks the same KV blocks in the same order. Only ever paired
    # with the register prefetch: the combination that is measured and
    # tested (tests/kernels/test_prefill_d512_overlap.py).
    _splitd_dual_o = (
        _SPLITD_DUAL_O
        and _splitd_reg_prefetch
        and (tile_m + 2 * tile_n) * int(D) * 2 + 2 * 1024 <= _device_smem_budget(q.device)
    )
    if _splitd_dual_o:
        num_threads = 256
    if _splitd_packed_k or _splitd_reg_prefetch or _splitd_dual_o:
        num_stages = 1
    if _timing:
        _t0 = _timing_lap("tile_resolve", _t0)

    # Hoisted dtype validation: runs once per unique (loader.kind,
    # cache_axes, q.dtype, format-tensor dtypes, is_paged) signature,
    # then short-circuits via _VALIDATED_SIGS membership. Replaces
    # the per-call ``assert q.dtype in (...)`` and the per-call
    # bypass dtype-equality assert below.
    _validate_dtypes(
        fmt=fmt,
        loader_kind=loader.kind,
        cache_axes=loader.cache_axes,
        q_dtype=q.dtype,
        k_format_dtypes=tuple(t.dtype for t in loader.format_tensors_K),
        v_format_dtypes=tuple(t.dtype for t in loader.format_tensors_V),
        is_paged=is_paged,
    )
    if _timing:
        _t0 = _timing_lap("dtype_validate", _t0)

    # ── Geometry (B, S_q, H_q, H_kv, D) extraction ───────────────────
    if is_varlen:
        _, total_q, H_q, D = q.shape
        B = int(cu_seqlens_q.shape[0]) - 1
        S_q = total_q
    else:
        B, S_q, H_q, D = q.shape
    # The format reads the KV extent and head count off its own tensors and
    # validates their packed widths.
    S_kv, H_kv = fmt.geometry(
        loader, head_dim=D, is_varlen=is_varlen, is_paged=is_paged, tile_n=tile_n
    )
    assert H_q % H_kv == 0
    qhead_per_kvhead = H_q // H_kv
    if softmax_scale is None:
        softmax_scale = 1.0 / math.sqrt(D)
    if _timing:
        _t0 = _timing_lap("geometry", _t0)

    # ── Format-side: bit-casts, contiguity, layout pinning ──────────
    prepared = fmt.prepare(loader)
    if _timing:
        _t0 = _timing_lap("kv_views", _t0)

    # ── Q/O allocation ──────────────────────────────────────────────
    # Varlen Q and O are the real ``total_q`` rows, unpadded and O unfilled:
    # the kernel predicates every Q-row load and O-row store on the row's
    # sequence length (``load_Q`` / ``epilogue_split_d`` /
    # ``epilogue_split_partial``), and the varlen grid is sized from the real
    # count (tests/kernels/test_varlen_grid_bound.py), so a ``tile_m`` pad
    # would only cost a full Q copy and an O fill per call.
    total_q_raw = int(q.shape[1]) if is_varlen else None
    H_q_raw = int(q.shape[2])
    out = _claim_out(out, q)
    if _timing:
        _t0 = _timing_lap("out_alloc", _t0)
    # No query row, no work: every segment empty (a packed step whose stream
    # has no tokens). The grid would still run its tiles, and a K/V row index
    # bounded to a zero-row tensor has no in-range value, so nothing launches.
    # Shapes only: no device read.
    if is_varlen and total_q_raw == 0:
        return out

    # ── LSE buffer construction ──────────────────────────────────────
    direct_lse = False
    has_lse = lse_out is not None
    if has_lse:
        if lse_out.dtype != torch.float32:
            raise ValueError(
                f"lse_out must be fp32 (LSE is a log-domain accumulator); got {lse_out.dtype}"
            )
        if is_varlen:
            expected = (total_q_raw, H_q_raw)
            if tuple(lse_out.shape) != expected:
                raise ValueError(
                    f"lse_out shape {tuple(lse_out.shape)} != "
                    f"expected {expected} for varlen (total_q, H_q)"
                )
            _lse_for_kernel = _get_lse_scratch(
                shape=(H_q_raw, total_q_raw + tile_m),
                dtype=torch.float32,
                device=lse_out.device,
                kind="varlen",
            )
        else:
            expected = (B, S_q, H_q)
            if tuple(lse_out.shape) != expected:
                raise ValueError(
                    f"lse_out shape {tuple(lse_out.shape)} != "
                    f"expected {expected} for padded (B, S_q, H_q)"
                )
            # The dense B1 MLA loader runs one query head per KV head. With
            # at least one visible key for each query, its epilogue writes
            # every real LSE row (including a partial final tile). The kernel
            # ABI is [B,H,Q]; callers can expose that allocation as [B,Q,H].
            head_major = lse_out.transpose(1, 2)
            direct_lse = (
                isinstance(loader, BypassLoader)
                and not is_paged
                and B == 1
                and H_q == H_kv
                and S_q > 0
                and S_kv > 0
                and (not causal or S_kv >= S_q)
                and window_size_left is None
                and window_size_right is None
                and ancestor_mask is None
                and learnable_sink is None
                and alibi_slopes is None
                and rel_bias is None
                and head_major.is_contiguous()
                and head_major.device == q.device
                and not head_major.requires_grad
            )
            if direct_lse:
                _lse_for_kernel = head_major
            else:
                _lse_for_kernel = _get_lse_scratch(
                    shape=(B, H_q, S_q),
                    dtype=torch.float32,
                    device=lse_out.device,
                    kind="padded",
                )
    else:
        _lse_for_kernel = None
    if _timing:
        _t0 = _timing_lap("lse", _t0)

    is_local = (window_size_left is not None) or (window_size_right is not None)
    lpt_flag, element_size_val = _resolve_runtime_flags(
        causal,
        is_local,
        loader,
        lpt,
        element_size,
    )
    has_sink = learnable_sink is not None
    token_sink = False
    if has_sink:
        if learnable_sink.dtype != torch.float32 or not learnable_sink.is_contiguous():
            raise ValueError("learnable_sink must be a contiguous fp32 tensor")
        token_sink = learnable_sink.dim() == 2
        if token_sink:
            if not is_varlen:
                raise NotImplementedError(
                    "turbo_prefill: a per-token learnable_sink [T, H_q] needs the varlen launch "
                    "(rows are indexed by the packed token)"
                )
            if tuple(learnable_sink.shape) != (q.shape[1], H_q):
                raise ValueError(
                    f"turbo_prefill: per-token learnable_sink must be [total_q={q.shape[1]}, "
                    f"H_q={H_q}], got {tuple(learnable_sink.shape)}"
                )
        elif learnable_sink.dim() != 1 or learnable_sink.shape[0] != H_q:
            raise ValueError(
                f"turbo_prefill: learnable_sink must be [H_q={H_q}] or [total_q, H_q], got "
                f"{tuple(learnable_sink.shape)}"
            )
    if rel_bias is not None:
        if not is_varlen:
            raise NotImplementedError(
                "turbo_prefill: rel_bias needs the varlen launch (the factors are indexed by the "
                "packed token row)"
            )
        rel_bias = prepare_rel_bias(
            rel_bias,
            num_tokens=int(q.shape[1]),
            num_qo_heads=H_q,
            device=q.device,
            fn_name="turbo_prefill",
            allow_logits=True,
        )
        require_rel_bias_alone(rel_bias, softcap, alibi_slopes, "turbo_prefill")
        if is_logits_form(rel_bias):
            # One compiled kernel serves both forms: a one-row table marks the logits form (the
            # factors form's table has REL_BIAS_RANK rows), and the kernel branches on that shape.
            rel_bias = RelBias(
                rel_bias.factors, rel_bias.factors.new_empty(1, 1), int(rel_bias.extent)
            )
    softcap = float(softcap or 0.0)
    if softcap < 0.0:
        raise ValueError(f"softcap must be >= 0 (0 = off), got {softcap}")
    has_alibi = alibi_slopes is not None
    if has_alibi:
        if (
            alibi_slopes.dtype != torch.float32
            or alibi_slopes.dim() != 1
            or alibi_slopes.shape[0] != H_q
            or not alibi_slopes.is_contiguous()
            or alibi_slopes.device != q.device
        ):
            raise ValueError(
                f"alibi_slopes must be a contiguous fp32 [H_q={H_q}] tensor on "
                f"{q.device}, got {tuple(alibi_slopes.shape)} {alibi_slopes.dtype} "
                f"on {alibi_slopes.device}"
            )
    has_ancestor_mask = ancestor_mask is not None
    if has_ancestor_mask:
        ancestor_mask = tree_mask_3d(ancestor_mask, B)
        # The mask indexes block-local node ids, so its extent IS the
        # block width. A mismatch would mask the wrong keys silently.
        assert max_seqlen_q is None or ancestor_mask.shape[-1] == max_seqlen_q, (
            f"ancestor_mask is {tuple(ancestor_mask.shape)} but max_seqlen_q="
            f"{max_seqlen_q}; the mask's extent must equal the verify block width"
        )
    if _timing:
        _t0 = _timing_lap("flags", _t0)

    # ── Cache key: loader identity + cache_axes + geometry ──────────
    cache_key = _prefill_cache_key(
        fmt.cache_key(loader),
        q_dtype=q.dtype,
        head_dim=D,
        qhead_per_kvhead=qhead_per_kvhead,
        causal=causal,
        tile_m=tile_m,
        tile_n=tile_n,
        q_subtile_factor=q_subtile_factor,
        num_stages=num_stages,
        num_threads=num_threads,
        batch=0 if is_varlen else B,
        h_kv=H_kv,
        is_local=is_local,
        is_varlen=is_varlen,
        is_paged=is_paged,
        paged_block_size=paged_block_size if is_paged else 0,
        splitd_pipeline_v=_splitd_pipeline_v,
        splitd_packed_k=_splitd_packed_k,
        splitd_warpspec=_splitd_warpspec,
        splitd_reg_prefetch=_splitd_reg_prefetch,
        splitd_dual_o=_splitd_dual_o,
        has_lse=has_lse,
        has_sink=has_sink,
        has_ancestor_mask=has_ancestor_mask,
        lpt=lpt_flag,
        element_size=element_size_val,
        num_splits=_num_splits,
        softcap_axis=(("softcap", softcap),) if softcap else (),
        alibi_axis=(("alibi",),) if has_alibi else (),
        rel_bias_axis=(("rel_bias", int(rel_bias.extent)),) if rel_bias is not None else (),
        token_sink_axis=(("token_sink",),) if token_sink else (),
    )
    if _timing:
        _t0 = _timing_lap("cache_key", _t0)

    # ── Dummy K/V for layout inference (the load hooks ignore the
    # mK/mV payload; see _dummy_kv_like). ───────────────────────────
    if is_varlen:
        _dummy_shape = (S_kv + tile_n, H_kv, D)
    else:
        _dummy_shape = (B, S_kv, H_kv, D)
    # ``out`` donates the base pointer, and with it the kernel's BASE dtype.
    k_dummy = v_dummy = _dummy_kv_like(out, _dummy_shape)
    if _timing:
        _t0 = _timing_lap("dummy_kv", _t0)

    q_kernel = q
    if is_varlen:
        q_view = q_kernel.view(q.shape[1], q.shape[2], q.shape[3])
        out_view = out.view(out.shape[1], out.shape[2], out.shape[3])
        lse_view = _lse_for_kernel if has_lse else None
    else:
        q_view = q_kernel
        out_view = out
        lse_view = _lse_for_kernel if has_lse else None
    sample_lse_arg = lse_view if has_lse else None
    if _num_splits > 1:
        # Sized to the real token count: the epilogue writes ``offset_q +
        # q_tok`` only for rows passing ``row < seqlen_q * qhead_per_kvhead``,
        # so every store is strictly below ``total_q_raw``.
        _o_accum, _lse_accum = _get_split_scratch(
            num_splits=_num_splits,
            num_tokens=int(total_q_raw),
            num_heads=int(q_view.shape[1]),
            head_dim=int(D),
            device=q.device,
        )
    else:
        _o_accum = None
        _lse_accum = None
    if _timing:
        _t0 = _timing_lap("views", _t0)

    with _CACHE_LOCK:
        compiled = _kernel_cache.get(cache_key)
    if compiled is None:
        # Cache MISS ⇒ a ``cute.compile`` is about to run. Time and name
        # it: post-boot this is a live request stalling on a seconds-scale
        # CuTeDSL build, and the key printed here is exactly what a boot
        # warmup must reproduce to close the gap. Compile-path only — the
        # warm dispatch never reaches this branch, so the hot path is
        # untouched.
        #
        # Under a sealed cache the build is refused rather than timed:
        # see seal_prefill_kernel_cache.
        _compile_t0 = time.perf_counter()
        # An exported object for this exact key loads without a trace (see
        # tkv.kernels.cute_aot); that is not a compile, so the seal allows it.
        _aot_key, _aot_hit = _cute_aot_lookup(cache_key, loader)
        if _aot_hit is not None:
            with _CACHE_LOCK:
                _kernel_cache[cache_key] = _aot_hit
                n_cached = len(_kernel_cache)
            compiled = _aot_hit
            logger.info(
                "tkv prefill kernel AOT LOAD took %.3f s — loader=%s aot=%s (cache now holds %d kernels)",
                time.perf_counter() - _compile_t0,
                loader.kind,
                _aot_key[:12],
                n_cached,
            )
    if compiled is None:
        if _KERNEL_CACHE_SEALED:
            _refuse_compile_after_seal(cache_key, loader.kind)
        _compile_t0 = time.perf_counter()
        compiled = fmt.compile(
            loader,
            prepared,
            dict(
                sample_ancestor_mask=ancestor_mask,
                dtype=out.dtype,
                head_dim=D,
                qhead_per_kvhead=qhead_per_kvhead,
                causal=causal,
                tile_m=tile_m,
                tile_n=tile_n,
                q_subtile_factor=q_subtile_factor,
                num_stages=num_stages,
                num_threads=num_threads,
                sample_q=q_view,
                sample_k_dummy=k_dummy,
                sample_v_dummy=v_dummy,
                sample_o=out_view,
                softmax_scale=softmax_scale,
                is_local=is_local,
                is_varlen=is_varlen,
                is_paged=is_paged,
                paged_block_size=paged_block_size,
                sample_cu_seqlens_q=cu_seqlens_q,
                sample_cu_seqlens_k=cu_seqlens_k,
                splitd_pipeline_v=_splitd_pipeline_v,
                splitd_packed_k=_splitd_packed_k,
                splitd_warpspec=_splitd_warpspec,
                splitd_reg_prefetch=_splitd_reg_prefetch,
                splitd_dual_o=_splitd_dual_o,
                has_lse=has_lse,
                sample_lse=sample_lse_arg,
                sample_learnable_sink=learnable_sink,
                lpt=lpt_flag,
                element_size=element_size_val,
                num_splits=_num_splits,
                sample_o_accum=_o_accum,
                sample_lse_accum=_lse_accum,
                softcap=softcap,
                sample_alibi_slopes=alibi_slopes,
                sample_rel_bias=rel_bias,
                token_sink=token_sink,
            ),
        )
        with _CACHE_LOCK:
            _kernel_cache[cache_key] = compiled
            n_cached = len(_kernel_cache)
        # The full 30-axis key is the cache identity, not a log line: its repr
        # is ~600 chars of nested tuples. Log a stable 12-hex tag (the shapes
        # beside it already name the kernel); the full key goes to debug for
        # exact triage of a live compile.
        _key_tag = hashlib.sha256(repr(cache_key).encode()).hexdigest()[:12]
        logger.debug("tkv prefill kernel cache_key %s = %r", _key_tag, cache_key)
        logger.info(
            "tkv prefill kernel COMPILE (cute.compile) took %.3f s — "
            "loader=%s S_q=%s S_kv=%s B=%s cache=%s (cache now holds %d kernels)",
            time.perf_counter() - _compile_t0,
            loader.kind,
            max_seqlen_q if is_varlen else q.shape[1],
            # Same resolution order the _AUTO tile probe above uses: the
            # caller's max_seqlen_k when given (the only source in paged
            # mode, where the K tensor's outer dims are pages), else the
            # flat K layout's own S_kv axis. Printing "?" here would hide
            # the one number a reader wants when triaging a live compile.
            _S_kv_for_log(loader, max_seqlen_k, is_paged),
            (int(cu_seqlens_q.shape[0]) - 1) if is_varlen else q.shape[0],
            _key_tag,
            n_cached,
        )
        if _aot_key is not None:
            from tkv.kernels import cute_aot

            cute_aot.publish(_aot_key, compiled)
        if _timing:
            _t0 = _timing_lap("compile", _t0)
    if _offline is not None:
        return out
    if _timing:
        _t0 = _timing_lap("cache_lookup", _t0)

    if is_local:
        wsl = cutlass.Int32(int(window_size_left) if window_size_left is not None else -1)
        wsr = cutlass.Int32(int(window_size_right) if window_size_right is not None else -1)
    else:
        wsl = None
        wsr = None
    _sink_arg = _detached(learnable_sink) if has_sink else None
    _aux_args = (
        tuple(
            _detached(t)
            for t in (
                ancestor_mask,
                alibi_slopes,
                *((rel_bias.factors, rel_bias.table) if rel_bias is not None else ()),
            )
            if t is not None
        )
        or None
    )
    page_table = loader.page_table

    # ── Kernel-boundary loader tuple ────────────────────────────────
    # The tuple is opaque to cute-DSL; the kernel body unpacks it and
    # folds in per-CTA scalars to build the per-CTA loader bundle (see
    # ``tkv.kernels.cuda.prefill.turbo_attn_cute_load_codec.build_tkv_cta_loader``).
    loader_tuple = tuple(_detached(t) for t in prepared.launch_tensors)
    if is_paged and page_table is not None:
        loader_tuple = loader_tuple + (_detached(page_table),)
    if _timing:
        _t0 = _timing_lap("launch_args", _t0)

    # k_dummy / v_dummy / out_view / lse_view derive from locally
    # allocated tensors (torch.empty / empty_like / module scratch) so
    # they are autograd-free by construction — no detach needed.
    compiled(
        _detached(q_view),
        k_dummy,
        v_dummy,
        out_view,
        lse_view if has_lse else None,
        softmax_scale,
        _detached(cu_seqlens_q) if cu_seqlens_q is not None else None,
        _detached(cu_seqlens_k) if cu_seqlens_k is not None else None,
        None,
        None,
        cutlass.Int32(total_q_raw) if is_varlen else None,
        None,
        wsl,
        wsr,
        _sink_arg,
        None,
        _aux_args,
        loader_tuple,
        _o_accum,
        _lse_accum,
    )
    if _timing:
        _t0 = _timing_lap("compiled_call", _t0)
    if _num_splits > 1:
        # Phase 2: merge the per-split (O, LSE) partials into `out`; the
        # combine writes every one of its ``total_q`` rows.
        from tkv.kernels.cuda_prefill_split_combine import prefill_split_combine

        if out_view.is_contiguous():
            prefill_split_combine(_o_accum, _lse_accum, out_view, consume=True)
        else:  # the combine writes packed rows; a strided out takes them after
            out_view.copy_(
                prefill_split_combine(
                    _o_accum, _lse_accum, torch.empty_like(out_view), consume=True
                )
            )
    if has_lse:
        if is_varlen and total_q_raw is not None:
            lse_out.copy_(lse_view[:, :total_q_raw].transpose(0, 1))
        elif not is_varlen and not direct_lse:
            lse_out.copy_(lse_view.transpose(1, 2))
    if _timing:
        _timing_lap("post", _t0)
        _timing_lap("total", _t_start)
    return out
