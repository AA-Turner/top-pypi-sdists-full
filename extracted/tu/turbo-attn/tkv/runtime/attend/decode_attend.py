# SPDX-License-Identifier: Apache-2.0
"Dispatches native split-K decode and eligible speculative verification."

from __future__ import annotations

import logging
import threading

import torch

from tkv.config import tkv_flags
from tkv.runtime._autotune_dispatch import mtp_verify_most_splits
from tkv.runtime._autotune_first_use import first_use_refused, shape_name
from tkv.runtime._autotune_sweep import _AUTOTUNE_SEQ_LEN_BUCKETS
from tkv.runtime.attend._decode_memo import (
    cached_fingerprint,
    cached_picks,
    codec_decode_loader,
)
from tkv.runtime.autotune import (
    _AUTOTUNE_TABLES,
    _VARIANT_SWA_SPLITK,
    _alloc_scratch_kv_cache,
    _autotune_fingerprint,
    _batch_grid,
    _load_cached_table,
    _run_autotune,
    _save_cached_table,
    _static_splits_heuristic,
    representative_capture_seq_len,
    warm_start_incumbents,
)
from tkv.runtime.codec_tables import restage_codec_tables
from tkv.runtime.core_features import score_mod_kwargs
from tkv.runtime.decode_plan import balance_enabled, step_plan
from tkv.runtime.page_metadata import run_page_metadata_once

logger = logging.getLogger(__name__)

_STATE_LOCK = threading.Lock()

#: Sliding windows already warned about: a sliding-window layer served by the
#: full-range kernel, once per window size.
_SWA_FULL_RANGE_WARNED: set[int] = set()

_MTP_GATE_BLOCK_M_MAX: int | None = None


def _mtp_gate_block_m_max() -> int:
    "Return the kernel's maximum supported verify width."
    global _MTP_GATE_BLOCK_M_MAX
    with _STATE_LOCK:
        if _MTP_GATE_BLOCK_M_MAX is None:
            from tkv.kernels.turbo_attn_decode import mtp_block_m_ceiling

            _MTP_GATE_BLOCK_M_MAX = int(mtp_block_m_ceiling())
        return _MTP_GATE_BLOCK_M_MAX


def _invariance_pins_verify() -> bool:
    "Return whether decode/verify invariance is enabled."
    flags = tkv_flags()
    return bool(flags.accept_invariant or flags.tile_width_invariant)


#: Verify widths already warned about as past the pinned kernel.
_INVARIANCE_UNSERVED_WARNED: set[int] = set()


def _warn_invariance_unserved(block_m: int) -> None:
    with _STATE_LOCK:
        if block_m in _INVARIANCE_UNSERVED_WARNED:
            return
        _INVARIANCE_UNSERVED_WARNED.add(block_m)
    logger.warning(
        "TKV: a decode/verify invariance mode is on, but a verify block of %d rows is "
        "past the split-K verify kernel's ceiling of %d. It runs on the prefill kernel, "
        "whose arithmetic the pins do not cover, so its rows are NOT bit-identical to a "
        "single-token decode. Lower num_speculative_tokens to %d or less for the guarantee.",
        block_m,
        _mtp_gate_block_m_max(),
        _mtp_gate_block_m_max() - 1,
    )


def _prefill_split_verify_enabled() -> bool:
    "Return whether verify is routed to the prefill kernel."
    from tkv.config import tkv_flags

    return int(tkv_flags().mtp_prefill_split) != 0


#: (head_dim, gqa, k bits, v bits, block_m, route) already logged.
_VERIFY_ROUTES_LOGGED: set[tuple] = set()


def _log_verify_route(core, block_m: int, keep: bool, why: str) -> None:
    """Name a verify geometry's route and its reason, once per process."""
    gqa = core._num_heads // core._num_kv_heads
    key = (core._d_pad, gqa, core._k_bw, core._v_bw, block_m, keep, why)
    with _STATE_LOCK:
        if key in _VERIFY_ROUTES_LOGGED:
            return
        _VERIFY_ROUTES_LOGGED.add(key)
    route = "split-K tensor-core verify" if keep else "Turbo prefill route"
    logger.info(
        "[tkv verify-route] head_dim=%d gqa=%d k%dv%d block_m=%d (k=%d) -> %s: %s",
        core._d_pad,
        gqa,
        core._k_bw,
        core._v_bw,
        block_m,
        block_m - 1,
        route,
        why,
    )


class DecodeAttend:
    "Wrapper for the TQ decode kernel and autotuning."

    name = "decode"

    _core = None  # set by TKVCore.__init__
    supports_page_token_mask_verify = True

    def __init__(self, impl) -> None:
        """Bind to the engine-specific impl; ``_core`` is filled by ``TKVCore``."""
        self._impl = impl
        self._splitk_fn = None
        self._swa_splitk_fn = None
        self._pgmeta_fn = None
        self._num_sms = 0
        self._kv_offsets = None
        self._needs_pad = False
        self._init_done = False
        # GPU-resident centroid caches (codec ops may be CPU; the
        # decode/splitk kernels need GPU pointers).
        self._k_centroids_dev: torch.Tensor | None = None
        self._v_centroids_dev: torch.Tensor | None = None
        # What those two are staged against — see _ensure_codec_tables.
        self._codec_stamp: tuple | None = None
        # Per-call counter — observability only.
        self._call_count = 0

    def _resolve_q_prescale(self, core, q_rot) -> torch.Tensor:
        "Return this layer's Q-rotation prescale tensor."
        if core._rotation_state is None:
            if torch.cuda.is_current_stream_capturing():
                raise RuntimeError(
                    "TKV fused Q-rot prescale resolved during "
                    "CUDAGraph capture but rotation state was never "
                    "built. Ensure each layer has executed at least "
                    "one eager step before capture (vLLM's profile "
                    "run handles this by default)."
                )
            core._build_rotation_state(q_rot.device)
        return core._rotation_state.q_prescale()

    def _ensure_init(self, kv_cache_device) -> None:
        """Lazy-import decode/split-K kernels and migrate centroids onto device."""
        if self._init_done:
            return
        self._init_done = True
        try:
            from tkv.kernels.turbo_attn_decode import tq_splitk_batch_decode as _splitk_fn

            self._splitk_fn = _splitk_fn
        except ImportError:
            self._splitk_fn = None
        # Always import the SWA-splitk kernel so autotune can probe it
        # at sw>0. The dispatcher still won't route to it unless autotune
        # picks it. Import failure is non-fatal — autotune skips the variant.
        try:
            from tkv.kernels.turbo_attn_decode_swa import (
                tq_swa_splitk_batch_decode as _swa_splitk_fn,
            )

            self._swa_splitk_fn = _swa_splitk_fn
        except ImportError:
            self._swa_splitk_fn = None
        from tkv.kernels.page_metadata import compute_page_metadata_cuda as _pgmeta_fn

        self._pgmeta_fn = _pgmeta_fn
        self._num_sms = torch.cuda.get_device_properties(kv_cache_device).multi_processor_count
        # Same byte layout as the decode path; sourced from Core to
        # eliminate the impl-side mirror.
        self._kv_offsets = self._core.layout_offsets
        self._needs_pad = self._core._head_size != self._core._d_pad
        ops = self._core._ops
        # Per-side VQ: each side independently reads the 256-entry group-2 VQ
        # table (flat (256*2,) fp32) or the (2**bw,) scalar Lloyd table. The
        # matching VQ_MODE_K / VQ_MODE_V decode kernel variant interprets the
        # buffer accordingly. ``_vq_mode`` is the derived family switch.
        self._vq_mode_k = bool(getattr(ops, "vq_mode_k", False))
        self._vq_mode_v = bool(getattr(ops, "vq_mode_v", False))
        self._vq_mode = self._vq_mode_k or self._vq_mode_v
        self._ensure_codec_tables(kv_cache_device)

    def capture_splits(self, kv_cache: torch.Tensor, batch: int) -> list[tuple[int, int]]:
        "``(sequences, splits)`` of every captured decode step of up to ``batch`` sequences."
        self._ensure_init(kv_cache.device)
        core, table = self._core, {}
        heads = int(core._num_kv_heads)
        if tkv_flags().autotune_splits:
            fp = cached_fingerprint(self, kv_cache, _autotune_fingerprint)
            table = _AUTOTUNE_TABLES.get(fp) or {}
            if not table and tkv_flags().first_use_tuning:
                table = _load_cached_table(fp) or {}
        return [
            (b, max(1, int(ns)))
            for b in range(1, batch + 1)
            for length in _AUTOTUNE_SEQ_LEN_BUCKETS
            for _, ns, *_ in [
                cached_picks(
                    table,
                    b,
                    b * heads,
                    self._num_sms,
                    length,
                    H_kv=heads,
                    k_bw=int(core._k_bw),
                    v_bw=int(core._v_bw),
                )
            ]
        ]

    def verify_splits(self, batch: int) -> list[tuple[int, int]]:
        "``(sequences, splits)`` of every verify step of up to ``batch`` sequences."
        heads = int(self._core._num_kv_heads)
        return [(b, mtp_verify_most_splits(b, heads, self._num_sms)) for b in range(1, batch + 1)]

    def _ensure_codec_tables(self, device) -> None:
        "Stage this layer's codec tables on the device, restaging after refresh."
        got = restage_codec_tables(
            self._core._ops,
            device,
            vq_mode_k=self._vq_mode_k,
            vq_mode_v=self._vq_mode_v,
            stamp=self._codec_stamp,
        )
        if got is not None:
            self._codec_stamp, self._k_centroids_dev, self._v_centroids_dev = got

    def _declines_high_k_verify(self, block_m: int) -> bool:
        """Whether ``block_m`` is past this kernel's spill-free register bound."""
        declined = _mtp_gate_block_m_max() < int(block_m)
        if declined and _invariance_pins_verify():
            _warn_invariance_unserved(int(block_m))
        return declined

    def _declines_verify_to_prefill_split(
        self, block_m: int, *, tree: bool = False, num_seqs: int | None = None
    ) -> bool:
        "Return whether this verify width, over ``num_seqs`` sequences, is routed to the prefill kernel."
        core = self._core
        if not tree and _invariance_pins_verify():
            return False
        return (
            int(block_m) > 1
            and core._prefill_attend is not None
            and _prefill_split_verify_enabled()
            and (tree or not self.keeps_verify_on_mma(block_m, num_seqs))
        )

    def keeps_verify_on_mma(self, block_m: int, num_seqs: int | None = None) -> bool:
        """Whether a chain verify of width ``block_m`` over ``num_seqs`` sequences (None: some
        batch width), which
        ``TKV_MTP_PREFILL_SPLIT`` would hand to the Turbo prefill kernel,
        stays on this kernel's tensor-core verify instead
        (:func:`~tkv.kernels.turbo_attn_decode.verify_mma_keep_decision`: the
        ``TKV_VERIFY_ROUTE`` override, else at or under the crossover timed
        for this head dim on this GPU, where a tensor-core verify body runs
        the layer), on a slot layout the body can copy -- so a width kept
        here never lands on the SIMT verify, which the prefill route beats.
        A Hadamard layer's Q is then rotated by the core and the MTP wrapper
        builds without ``fuse_q_rot``; an OSCAR layer keeps its ``oscar_q`` /
        ``oscar_out`` build. Each geometry logs the route it takes and why,
        once (:func:`_log_verify_route`)."""
        core = self._core
        if core is None or core._prefill_attend is None or not _prefill_split_verify_enabled():
            return False
        keep, why = self._verify_mma_decision(int(block_m), num_seqs)
        _log_verify_route(core, int(block_m), keep, why)
        return keep

    def _verify_mma_decision(self, block_m: int, num_seqs: int | None = None) -> tuple[bool, str]:
        from tkv.kernels import turbo_attn_decode as ts

        core = self._core
        spec = core.route_spec
        keep, why = ts.verify_mma_keep_decision(spec, block_m, num_seqs)
        if not keep:
            return False, why
        k_po, k_no, v_po, v_no, k_pd, v_pd = core.layout_offsets
        bad = ts.mma_slot_layout_violations(
            spec.vec_size,
            k_packed_off=k_po,
            k_norm_off=k_no,
            v_packed_off=v_po,
            v_norm_off=v_no,
            k_packed_dim=k_pd,
            v_packed_dim=v_pd,
            k_bw=spec.k_bits,
            v_bw=spec.v_bits,
            head_dim=spec.d_pad,
        )
        if bad:
            why = f"a slot layout the tensor-core body cannot copy ({'; '.join(bad)})"
            if tkv_flags().verify_route == "mma":
                raise ts.VerifyRouteError(f"TKV_VERIFY_ROUTE=mma on {why}")
            return False, why
        return True, why

    def verify_routes_to_prefill(
        self, block_m: int, *, tree: bool = False, num_seqs: int | None = None
    ) -> bool:
        "Return whether this verify chunk, over ``num_seqs`` sequences, is routed to the prefill kernel."
        core = self._core
        if core is None or int(block_m) < 2:
            return False
        return self._declines_high_k_verify(block_m) or self._declines_verify_to_prefill_split(
            block_m, tree=tree, num_seqs=num_seqs
        )

    def __call__(
        self, q_rot, kv_cache, attn_metadata, out_3d, *, lse_out: torch.Tensor | None = None
    ) -> bool:
        """Run the native TQ decode kernel and write into ``out_3d``.

        Returns True on success; False to decline the shape so the
        dispatcher falls through. ``lse_out`` (``(num_tokens,
        num_heads_q)`` fp32) optionally receives per-token softmax LSE
        for downstream consumers.
        """
        impl = self._impl
        core = self._core

        # Both single-token decode (num_tokens == num_seqs) and
        # MTP-verify (num_tokens == num_seqs * block_m) emit LSE when
        # ``lse_out`` is provided. Validation happens at the
        # wrapper / kernel boundary; here we only plumb the tensor.
        if lse_out is not None:
            if lse_out.dtype != torch.float32:
                raise ValueError(f"DecodeAttend lse_out must be fp32, got {lse_out.dtype}")
            expected_shape = (q_rot.shape[0], q_rot.shape[1])
            if lse_out.shape != expected_shape:
                raise ValueError(
                    f"DecodeAttend lse_out shape "
                    f"{tuple(lse_out.shape)} != {expected_shape} "
                    f"(num_tokens, num_qo_heads)"
                )

        self._call_count += 1

        num_seqs = attn_metadata.seq_lens.shape[0]
        num_tokens = q_rot.shape[0]
        is_single_token_decode = num_tokens == num_seqs

        # ── MTP verify shape → delegate ──────────────────────────────
        if not is_single_token_decode:
            # The verify fast path is structurally unreachable unless the
            # engine was configured with a speculative method.
            # Without this gate, any small (≤8 token) prefill would be
            # shape-indistinguishable from an MTP verification step and
            # would silently JIT a per-prompt-length BLOCK_M variant.
            core = self._core
            if not core._mtp_enabled:
                return False
            tokens_per_seq = num_tokens // num_seqs
            uniform = num_tokens == num_seqs * tokens_per_seq
            # MTP verify shape: num_tokens == num_seqs * mtp_block_m.
            # Do NOT add a `has_prefix = (max_seq_len > tokens_per_seq)`
            # guard here: vLLM's CUDAGraph dummy_run sets
            # max_seq_len == tokens_per_seq during FULL capture, which
            # would reject every captured shape. The MTP fused kernel
            # handles per-row causal boundaries from the page metadata.
            # High-K MTP verify above the register kernel's spill-free
            # ceiling is a DELIBERATE decline, not a shape error: the
            # register-resident MTP kernel spills past its block_m ceiling
            # (see _mtp_gate_block_m_max), so we hand those chunks back to
            # the Core dispatcher, which routes them to the Turbo prefill kernel
            # verify path (tensor-core, K-independent registers). Decline
            # quietly (debug), reserving the loud error below for a genuine
            # non-MTP-shaped multi-token batch.
            has_page_mask = getattr(attn_metadata, "_tq_page_token_mask", None) is not None
            if (
                not has_page_mask
                and uniform
                and tokens_per_seq == core._mtp_block_m
                and self._declines_high_k_verify(tokens_per_seq)
            ):
                logger.debug(
                    "decode_attend declines high-K MTP verify "
                    "(tokens_per_seq=%d > register ceiling=%d); "
                    "Core routes to the Turbo prefill kernel verify.",
                    tokens_per_seq,
                    _mtp_gate_block_m_max(),
                )
                return False
            # TKV_MTP_PREFILL_SPLIT: hand the LOW block_m band to the Turbo prefill kernel too.
            # The split-K decode kernel is spill-free here and correct —
            # this is a throughput choice, not a capability one: its
            # inner loop is a fp32 SIMT warp-shuffle butterfly whose cost
            # is linear in block_m * head_dim, while the Turbo prefill kernel contracts the
            # same tile on the tensor cores. A sliding-window layer goes
            # the same way: both kernels read the window as W keys ending
            # at the row's own position, and the Turbo prefill kernel sizes its split grid and
            # its KV scan off the window rather than the context.
            # Masked union-page verify (_tq_page_token_mask) MUST stay on the
            # packed stream-K verify kernel: the prefill kernel does not read
            # page_token_mask and would attend the unmasked full context.
            if (
                not has_page_mask
                and uniform
                and tokens_per_seq == core._mtp_block_m
                and self._declines_verify_to_prefill_split(tokens_per_seq, num_seqs=num_seqs)
            ):
                logger.debug(
                    "decode_attend declines MTP verify (block_m=%d) to the Turbo prefill kernel "
                    "split-KV tensor-core route (TKV_MTP_PREFILL_SPLIT).",
                    tokens_per_seq,
                )
                return False
            max_m = 16 if has_page_mask else _mtp_gate_block_m_max()
            if (
                uniform
                and tokens_per_seq == core._mtp_block_m
                and 1 < tokens_per_seq <= max_m
                and core._mtp_attend is not None
            ):
                # MTP fused-rotation: pre-resolve the per-layer prescale
                # so the MTP wrapper can pass it as a kernel argument
                # to whichever variant it dispatches (unified MTP or
                # split-K MTP). The same fp32 tensor is consumed by
                # both code paths — there is no per-module state.
                if bool(getattr(core, "_fuse_q_rot", False)):
                    if core._rotation_state is None:
                        core._build_rotation_state(q_rot.device)
                # Forward lse_out to the MTP wrapper for future
                # consumers that compose with MTP; today this is
                # always None because the hook guard rejects the MTP
                # shape.
                return core._mtp_attend(
                    q_rot,
                    out_3d,
                    kv_cache,
                    attn_metadata,
                    num_seqs,
                    num_tokens,
                    tokens_per_seq,
                    lse_out=lse_out,
                )
            # Non-MTP-shaped multi-token — fall through. The dispatcher
            # raises; there is no fallback kernel.
            logger.error(
                "TKV native path returned False: mtp_shape_mismatch "
                "num_tokens=%d num_seqs=%d tokens_per_seq=%d block_m=%d "
                "uniform=%s layer=%s",
                num_tokens,
                num_seqs,
                tokens_per_seq,
                core._mtp_block_m,
                uniform,
                getattr(impl, "_layer_idx", "?"),
            )
            return False

        # ── Single-token decode path ─────────────────────────────────
        self._ensure_init(kv_cache.device)
        self._ensure_codec_tables(kv_cache.device)
        if self._splitk_fn is None:
            # Production path requires the split-K kernel. A failed
            # import is a build mismatch, not a "fall back to slow path
            # quietly" condition — surface it.
            return False

        BS = kv_cache.shape[1]
        H = core._num_kv_heads

        # decode_attend's SIMT decode kernels read kv_cache bytes directly via
        # byte offsets, not via typed reshape views — no cache_views() call
        # needed here. Other wrappers (the Turbo prefill kernel / Triton prefill / MTP) build
        # views on demand via ``self._core.cache_views(kv_cache)``.
        #
        # The paged-KV CSR is identical across layers within a step —
        # computed by the FIRST layer to reach this dispatch and reused
        # by the rest (see ``run_page_metadata_once`` for the per-step
        # stamp + CUDAGraph capture-state contract).
        if self._needs_pad:
            # The rotated-basis output stays at d_pad lanes in this buffer;
            # TKVCore un-rotates it into ``out_3d`` (head_size lanes).
            out_buf = core.out_pad(
                num_tokens, core._num_heads, core._d_pad, q_rot.dtype, q_rot.device
            )
        else:
            out_buf = out_3d

        # Kernel dispatch — all decisions cached at init.
        k_po, k_no, v_po, v_no, k_pd, v_pd = self._core.layout_offsets
        batch = q_rot.shape[0]
        grid_blocks = batch * H

        # Splits dispatch: autotune table > static heuristic. Autotune
        # is shared across all impls with the same fingerprint via
        # runtime.autotune._AUTOTUNE_TABLES + disk cache.
        #
        # CG-capture safety: autotune runs on a separate cuda stream
        # against a SCRATCH kv_cache (not vLLM's live captured cache),
        # so it neither interferes with CG capture on the main stream
        # nor depends on whether this dispatch site is currently in
        # capture. Necessary because vLLM may call this dispatch ONLY
        # from inside captured graphs (real-serve replays bypass Python),
        # making the in_capture==False path rare.
        cur_max_seq_len = int(getattr(attn_metadata, "max_seq_len", 0)) or 2048
        # CG-capture split-selection bias (engine-agnostic — the ONE place
        # this lives, covering vLLM + SGLang + any future engine).
        #
        # ``ns``/``tile_tokens``/``lbmb``/``hpw`` picked here are FROZEN into the captured graph
        # and replayed for every later step at this batch regardless of the
        # real length. At capture every engine feeds the FULL deployment
        # context as ``max_seq_len`` (vLLM: ``max_model_len`` via
        # ``for_cudagraph_capture``; SGLang: ``max_context_len``). Selecting
        # the split from the smallest bucket ``>=`` that full context
        # over-splits whenever it sits just above a bucket edge (ctx=1216 →
        # the 4096 bucket bakes ~4× the splits the real ~600-token median
        # needs — the measured decode tax). Round to the NEAREST autotune
        # bucket instead (see ``representative_capture_seq_len``); idempotent
        # for an already-representative value, so engines that pre-bias their
        # capture ``max_seq_len`` are unaffected. ONLY during capture — eager /
        # non-captured decode sees the real ``max_seq_len`` and wants the
        # exact smallest-``>=`` bucket.
        if torch.cuda.is_current_stream_capturing():
            rep = representative_capture_seq_len(cur_max_seq_len)
            if rep > 0:
                cur_max_seq_len = rep
        autotune_on = tkv_flags().autotune_splits
        if autotune_on:
            fp = cached_fingerprint(self, kv_cache, _autotune_fingerprint)
            table = _AUTOTUNE_TABLES.get(fp)
            if not table and not first_use_refused(shape_name(self, kv_cache)):
                table = _load_cached_table(fp)
                if not table:
                    # Autotune MUST run before CG capture starts — once
                    # vLLM enters capture, aux-stream workarounds still
                    # invalidate the capture via shared allocator state
                    # (cudaErrorStreamCaptureInvalidated). Safe window:
                    # profile_run (eager, pre-capture). If we're already
                    # capturing, defer and fall back to the static
                    # formula; autotune fires on the next eager call.
                    resolution: dict = {}
                    generation = 0
                    if torch.cuda.is_current_stream_capturing():
                        table = {}
                    else:
                        try:
                            # Honour the deployment batch cap
                            # (TKV_AUTOTUNE_MAX_BATCH) here too — the
                            # scratch and the sweep grid both shrink to
                            # what the engine can actually serve.
                            from tkv.runtime._autotune_warm import (
                                _legal_cfgs,
                                _resolve_warm_seq_len_buckets,
                            )

                            # Same env-gated bucket trim warm_autotune()
                            # applies for its default (``seq_len_buckets=
                            # None``) callers — this lazy, first-decode
                            # sweep is a fallback for a fingerprint the
                            # eager warm-tune pass never covered (a
                            # dispatch-time cache miss), not a deliberate
                            # request for the full ladder. Sweeping the
                            # full ladder here (65536/262144 included)
                            # pays the SAME cost the eager path was
                            # trimmed to avoid, just later and one
                            # fingerprint at a time — on the decode hot
                            # path instead of an explicit warm-up phase.
                            # Mirror the eager default (shared resolver,
                            # not a re-derived copy) so a coverage gap
                            # degrades to "one extra trimmed sweep" rather
                            # than "one extra untrimmed, multi-minute
                            # sweep" per missed fingerprint.
                            _lazy_seq_len_buckets = _resolve_warm_seq_len_buckets()
                            _cap = int(tkv_flags().autotune_max_batch or 0)
                            max_b = max(_batch_grid(_cap if _cap > 0 else None))
                            scratch = _alloc_scratch_kv_cache(self, kv_cache, max_b)
                            # Warm start: a prior measured on THIS surface
                            # under a different kernel is the incumbent a
                            # HELD cell falls back to, so the fallback is
                            # reproducible across boots.
                            inherited, _m, prior_gen = warm_start_incumbents(
                                fp, _legal_cfgs(self, _AUTOTUNE_SEQ_LEN_BUCKETS)
                            )
                            generation = prior_gen + 1 if inherited else 0
                            table = _run_autotune(
                                self,
                                scratch,
                                seq_len_buckets=_lazy_seq_len_buckets,
                                resolution_out=resolution,
                                inherited=inherited,
                            )
                            del scratch
                            torch.cuda.empty_cache()
                        except Exception as e:
                            logger.warning(
                                "[TKV autotune] failed for %s: %s: %s",
                                shape_name(self, kv_cache),
                                type(e).__name__,
                                e,
                            )
                            table = {}
                    # Persist ONLY a table this call actually swept. `resolution`
                    # and `generation` are bound in this branch alone, so hoisting
                    # this out (as it was) made a DISK-CACHE HIT read them unbound
                    # and die with UnboundLocalError before serving a token.
                    # Re-stamping a disk hit is also wrong on its own terms: the
                    # loaded table already carries its own generation, and
                    # restamping would reset held_since and defeat the recontest
                    # bookkeeping.
                    if table:
                        from tkv.runtime._autotune_warm import _stamp_held_since

                        # Re-key: the sweep built the variants it timed, so
                        # the compiled-kernel identity is knowable now even
                        # if it was not at lookup (this call reaches the
                        # table before any compile on a cold codec). Storing
                        # under the STALE pre-compile ``fp`` files the table
                        # under an identity no later call ever computes
                        # again, so it is invisible to both the in-memory
                        # dict and the disk cache from that point on --
                        # every subsequent decode call for this same layer
                        # pays a full re-sweep. ``warm_autotune`` and the
                        # bypass arm's ``_sweep`` already re-key for exactly
                        # this reason; this path did not.
                        fp = _autotune_fingerprint(self, kv_cache)
                        _AUTOTUNE_TABLES[fp] = table
                        _stamp_held_since(resolution, generation)
                        _save_cached_table(fp, table, resolution=resolution, generation=generation)
                elif table:
                    # Disk hit: memoise in-process so the next call short-circuits
                    # at the _AUTOTUNE_TABLES lookup above.
                    _AUTOTUNE_TABLES[fp] = table
            kind, ns, tile_tokens, lbmb, hpw = cached_picks(
                table or {},
                batch,
                grid_blocks,
                self._num_sms,
                cur_max_seq_len,
                H_kv=H,
                k_bw=int(core._k_bw),
                v_bw=int(core._v_bw),
            )
        else:
            kind, ns, tile_tokens, lbmb, hpw = _static_splits_heuristic(
                grid_blocks,
                self._num_sms,
                cur_max_seq_len,
                k_bw=int(core._k_bw),
                v_bw=int(core._v_bw),
                # ``grid_blocks`` is ``batch * H``; h_kv is what lets the
                # heuristic re-key it onto the batch-invariant reference
                # batch. Without it this branch (autotune off) keeps the
                # per-batch split count the table path no longer has.
                h_kv=int(H),
            )

        sw = int(core._sliding_window) if core._sliding_window else 0
        # The step's length-balanced work list for this split count: the
        # tensor-core body then walks chunks sized to the batch rather than
        # ``ns`` fixed fractions of each sequence (tkv.runtime.decode_plan).
        # The first layer's CSR launch writes it; every layer of the step
        # shares it. (A build without the tensor-core body ignores it.)
        plan_ns = 0
        if (
            kind != _VARIANT_SWA_SPLITK
            and q_rot.is_cuda
            and not sw
            and batch * max(1, int(ns)) < 32768
            and balance_enabled(batch)
        ):
            plan_ns = max(1, int(ns))
        run_page_metadata_once(self._pgmeta_fn, attn_metadata, num_seqs, BS, plan_splits=plan_ns)

        # A captured graph serves every live length and every mix of lengths
        # up to the deployment context with this one pick. The tensor-core
        # body reads ``ns`` as a per-sequence ceiling and sizes each
        # sequence's splits from its own length, so a batch's longest
        # sequence is walked in at most ``ns`` pieces: shrinking ``ns`` at
        # capture puts that sequence on the step's critical path. The table
        # row is served as measured.

        if sw > 0 and kind != _VARIANT_SWA_SPLITK:
            with _STATE_LOCK:
                first_warn = sw not in _SWA_FULL_RANGE_WARNED
                if first_warn:
                    _SWA_FULL_RANGE_WARNED.add(sw)
            if first_warn:
                logger.warning(
                    "[TKV decode] sliding_window=%d layer takes the full-range masked decode "
                    "kernel (no autotune table for it: TKV_AUTOTUNE_SPLITS=0, a first decode "
                    "inside graph capture, or an unswept shape); only a table selects the "
                    "SWA-aware kernel.",
                    sw,
                )
        # Attention sinks (gpt-oss / StreamingLLM): lazy-move to device on
        # first call (once per layer). ``None`` is a no-op in the kernel
        # — produces output byte-identical to pre-sink behaviour.
        sink = getattr(impl, "_attn_sink", None)
        if sink is not None and sink.device != kv_cache.device:
            sink = sink.to(kv_cache.device, non_blocking=True)
            impl._attn_sink = sink
        # The layer's logit soft-cap / ALiBi slopes: absent for a plain layer, so
        # its launch is the one it always was.
        score_mods = score_mod_kwargs(core, impl, kv_cache.device)
        # The engine's value rotation + gate for this visit, folded into the split reduce where a kernel can
        # (tkv.kernels.reduce_epilogue); the launch records on it whether it did.
        reduce_epilogue = getattr(impl, "_reduce_epilogue", None)
        epilogue_kw = {} if reduce_epilogue is None else {"reduce_epilogue": reduce_epilogue}

        # Fused Q-rotation path (TKV_FUSE_QROT=on). The decode kernel
        # applies (scale * s_k) prescale + WHT butterfly in its
        # prologue. Both the full-attn split-K and SWA-aware split-K
        # decode kernels implement the prologue and read the prescale
        # via a per-launch ``q_prescale`` pointer arg — each layer's
        # call passes its OWN fp32 tensor, no shared state across
        # layers. See ``_resolve_q_prescale`` for the CG-safety contract.
        fuse_qr = bool(getattr(core, "_fuse_q_rot", False))
        prescale_t = self._resolve_q_prescale(core, q_rot) if fuse_qr else None
        fuse_oscar = bool(getattr(core, "_fuse_oscar", False))
        oscar_q = None
        oscar_out = None
        if fuse_oscar:
            if core._rotation_state is None:
                core._build_rotation_state(q_rot.device)
            oscar_q = core._rotation_state.oscar_q_matrix(q_rot.dtype)
            if not core._o_proj_folded:
                oscar_out = core._rotation_state.oscar_output_matrix(q_rot.dtype)

        # Strict dispatch: if autotune ranked SWA-splitk but the wrapper
        # couldn't be imported, fail loud — that's a build mismatch, not
        # a "fall back to slow path quietly" condition.
        if kind == _VARIANT_SWA_SPLITK and self._swa_splitk_fn is None:
            raise RuntimeError(
                "Autotune selected SWA-splitk but "
                "tq_swa_splitk_batch_decode is not importable. "
                "Rebuild the tkv kernels."
            )

        # SWA-aware split-K dispatch. The kernel partitions the
        # sliding window across `num_splits` CTAs instead of the full
        # prefix, recovering grid utilisation on layers where
        # batch × H_kv falls far below SM count.
        if kind == _VARIANT_SWA_SPLITK and self._swa_splitk_fn is not None:
            swa_loader = codec_decode_loader(
                self,
                kv_cache,
                attn_metadata,
                k_centroids=self._k_centroids_dev,
                v_centroids=self._v_centroids_dev,
                page_size=BS,
                num_kv_heads=H,
                k_packed_off=k_po,
                k_norm_off=k_no,
                v_packed_off=v_po,
                v_norm_off=v_no,
                k_packed_dim=k_pd,
                v_packed_dim=v_pd,
                k_bw=core._k_bw,
                v_bw=core._v_bw,
                vq_mode_k=self._vq_mode_k,
                vq_mode_v=self._vq_mode_v,
                ring=None if self._needs_pad else core._ring,
            )
            self._swa_splitk_fn(
                q_rot,
                loader=swa_loader,
                sliding_window=sw,
                num_splits=max(1, int(ns)),
                out=out_buf,
                lse_out=lse_out,
                attn_sink=sink,
                **score_mods,
                **epilogue_kw,
                fuse_q_rot=fuse_qr,
                q_prescale=prescale_t,
                oscar_q=oscar_q,
                oscar_out=oscar_out,
                tile_tokens=int(tile_tokens),
                # The sliding-window sweep's hint and body (SIMT or
                # tensor-core); None resolves the SIMT defaults.
                min_blocks_per_sm=lbmb,
                hpw=hpw,
                max_seq_len=cur_max_seq_len,
            )
            return True

        # Full-attention split-K dispatch. The autotune ladder only ever
        # returns ``_VARIANT_SPLITK`` or ``_VARIANT_SWA_SPLITK`` — the
        # SWA case is handled above and returns early, so by here ``kind``
        # is always ``_VARIANT_SPLITK`` and ``self._splitk_fn`` is the
        # production kernel.

        decode_loader = codec_decode_loader(
            self,
            kv_cache,
            attn_metadata,
            k_centroids=self._k_centroids_dev,
            v_centroids=self._v_centroids_dev,
            page_size=BS,
            num_kv_heads=H,
            k_packed_off=k_po,
            k_norm_off=k_no,
            v_packed_off=v_po,
            v_norm_off=v_no,
            k_packed_dim=k_pd,
            v_packed_dim=v_pd,
            k_bw=core._k_bw,
            v_bw=core._v_bw,
            vq_mode_k=self._vq_mode_k,
            vq_mode_v=self._vq_mode_v,
            ring=None if self._needs_pad else core._ring,
        )
        # The K/V pre-transform's launch (TKVCore._store_step) already rotated
        # this very Q by OSCAR's matrices: the decode skips its rotation.
        q_in, q_prerotated = q_rot, False
        pre = getattr(core, "_q_oscar_pre", None)
        if (
            oscar_q is not None
            and pre is not None
            and pre[0].data_ptr() == q_rot.data_ptr()
            and pre[0].shape == q_rot.shape
            and pre[0].stride() == q_rot.stride()
        ):
            q_in, q_prerotated = pre[1], True
        plan = step_plan(attn_metadata, batch, BS, plan_ns) if plan_ns else None
        self._splitk_fn(
            q_in,
            loader=decode_loader,
            num_splits=ns,
            **({"plan": plan} if plan is not None else {}),
            out=out_buf,
            sliding_window=sw,
            lse_out=lse_out,
            attn_sink=sink,
            **score_mods,
            **epilogue_kw,
            fuse_q_rot=fuse_qr,
            q_prescale=prescale_t,
            oscar_q=oscar_q,
            oscar_out=oscar_out,
            q_prerotated=q_prerotated,
            tile_tokens=int(tile_tokens),
            # Autotuned __launch_bounds__ minBlocks pick; None (static-
            # heuristic fallback) resolves to the shape- and batch-
            # conditional default inside the kernel wrapper. Same
            # numerics either way — occupancy hint only.
            min_blocks_per_sm=lbmb,
            # Autotuned query heads per warp; None (static fallback) runs
            # one per warp. Bit-identical numerics at every value.
            hpw=hpw,
        )

        return True
