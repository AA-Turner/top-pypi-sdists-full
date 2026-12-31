# SPDX-License-Identifier: Apache-2.0
"Helpers and persistent buffers for TKV per-step metadata."

from __future__ import annotations

import torch

# Re-export the per-step CUDA / Triton metadata kernels under the
# public ``tkv.runtime.*`` surface — engine consumers (arbi-serve,
# vllm-tkv, sglang-tkv) should never reach into ``tkv.kernels.*``
# directly. The kernels themselves live in ``tkv.kernels`` because
# they are build-time CUDA / Triton sources; runtime is the right
# place to expose them as a stable engine API.
from tkv.kernels.page_metadata import (  # noqa: F401  (re-export)
    compute_page_metadata_cuda,
    compute_page_metadata_triton,
    prepare_mla_decode_pages,
)
from tkv.runtime.host_mirror import host_ints
from tkv.runtime.pool_layout import (
    TileSpec,
    tq_buffer_pool_tiles,
    tq_prefill_tiles,
)


def compute_bypass_safe(
    query_start_loc_cpu: torch.Tensor,
    seq_lens_cpu: torch.Tensor,
    num_reqs: int,
) -> bool:
    "Return whether every sequence is first-chunk prefill."
    if num_reqs <= 0:
        return False
    cu = host_ints(query_start_loc_cpu[: num_reqs + 1], "query_start_loc_cpu")
    seqs = host_ints(seq_lens_cpu[:num_reqs], "seq_lens_cpu")
    return all(cu[i + 1] - cu[i] == seqs[i] for i in range(num_reqs))


def compute_min_query_len(query_start_loc_cpu: torch.Tensor, num_reqs: int) -> int | None:
    "Return the shortest query length, or None for an empty batch."
    if num_reqs <= 0:
        return None
    cu = host_ints(query_start_loc_cpu[: num_reqs + 1], "query_start_loc_cpu")
    return min(cu[i + 1] - cu[i] for i in range(num_reqs))


def compute_query_lens(query_start_loc_cpu: torch.Tensor, num_reqs: int) -> tuple[int, ...] | None:
    "Return each query length, or None for an empty batch."
    if num_reqs <= 0:
        return None
    cu = host_ints(query_start_loc_cpu[: num_reqs + 1], "query_start_loc_cpu")
    return tuple(cu[i + 1] - cu[i] for i in range(num_reqs))


def compute_seq_lens(seq_lens_cpu: torch.Tensor, num_reqs: int) -> tuple[int, ...] | None:
    "Return each sequence length as a host integer, or None for an empty batch."
    if num_reqs <= 0:
        return None
    return tuple(host_ints(seq_lens_cpu[:num_reqs], "seq_lens_cpu"))


_PGMETA_HOIST: bool | None = None


def _pgmeta_hoist_enabled() -> bool:
    """Snapshot ``TKV_PGMETA_HOIST`` once per process (hot-path read)."""
    global _PGMETA_HOIST
    if _PGMETA_HOIST is None:
        from tkv.config import tkv_flags

        _PGMETA_HOIST = bool(tkv_flags().pgmeta_hoist)
    return _PGMETA_HOIST


#: Whether this torch was BUILT with CUDA — a static property of the wheel,
#: not of the box. A CUDA build answers ``is_current_stream_capturing()``
#: with False even where no device is present; a CPU-ONLY wheel has no such
#: binding and raises ``RuntimeError: Tried to instantiate dummy base class``
#: instead, which took down every caller of the hoist below. turbo-attn ships
#: to PyPI uncompiled, so a CPU-only torch is a real install.
_HAS_CUDA_BUILD = torch.version.cuda is not None


def _capture_possible() -> bool:
    "Return whether CUDA graph capture is possible in this process."
    return _HAS_CUDA_BUILD and torch.cuda.is_available()


def _capture_stamp() -> str:
    "Return whether the current CUDA stream is capturing or binding."
    from tkv.runtime import bound

    if bound.binding():
        return "capture"
    if not _capture_possible():
        return "eager"
    return "capture" if torch.cuda.is_current_stream_capturing() else "eager"


def _pgmeta_call(pgmeta_fn, attn_metadata, num_seqs: int, page_size: int, plan_splits: int):
    "Compute CSR metadata and optionally register a decode work list."
    plan = None
    if plan_splits and pgmeta_fn is compute_page_metadata_cuda:
        from tkv.runtime.decode_plan import new_plan

        plan = new_plan(num_seqs, plan_splits, attn_metadata._tq_indptr.device)
    extra = {"plan": plan, "plan_splits": int(plan_splits)} if plan is not None else {}
    pgmeta_fn(
        attn_metadata.seq_lens,
        attn_metadata.block_table,
        attn_metadata._tq_indptr,
        attn_metadata._tq_indices,
        attn_metadata._tq_lpl,
        num_seqs,
        page_size,
        **extra,
    )
    if plan is not None:
        from tkv.runtime.decode_plan import register_step_plan

        register_step_plan(attn_metadata, num_seqs, page_size, plan_splits, plan)


def run_page_metadata_once(
    pgmeta_fn,
    attn_metadata,
    num_seqs: int,
    page_size: int,
    *,
    plan_splits: int = 0,
) -> None:
    "Compute paged-KV CSR metadata at most once per step, reusing stamped buffers when available."
    sparse = getattr(attn_metadata, "_tq_sparse_step", None)
    if sparse is not None:
        # These tensors belong to score_select. Never overwrite them,
        # including when the optional dense CSR hoist is disabled.
        if sparse[1] != num_seqs or sparse[2] != page_size:
            raise ValueError("sparse CSR geometry does not match decode")
        return
    if not _pgmeta_hoist_enabled():
        _pgmeta_call(pgmeta_fn, attn_metadata, num_seqs, page_size, plan_splits)
        return
    stamp = _capture_stamp()
    if getattr(attn_metadata, "_tq_pgmeta_done", None) == stamp:
        return
    _pgmeta_call(pgmeta_fn, attn_metadata, num_seqs, page_size, plan_splits)
    try:
        attn_metadata._tq_pgmeta_done = stamp
    except (AttributeError, TypeError):
        pass


def _materialize(tile: TileSpec, device: torch.device, block_size: int) -> torch.Tensor:
    "Build the tensor described by a tile specification."
    dtype = getattr(torch, tile.dtype)
    if tile.fill == "zeros":
        return torch.zeros(tile.shape, dtype=dtype, device=device)
    if tile.fill == "uninit":
        return torch.empty(tile.shape, dtype=dtype, device=device)
    if tile.fill == "iota":
        return torch.arange(tile.shape[0], dtype=dtype, device=device)
    if tile.fill == "block_size":
        return torch.tensor(block_size, dtype=dtype, device=device)
    raise ValueError(f"TQBufferPool: tile {tile.name!r} declares unknown fill {tile.fill!r}.")


#: The engine setting each pool axis is sized from (``cg_state.TkvCGState.allocate``
#: takes the batch cap, the context and the token cap from them).
_AXIS_SETTING = {
    "num_seqs": "max_num_seqs (vLLM --max-num-seqs, SGLang --max-running-requests)",
    "max_blk": "max_model_len (vLLM --max-model-len, SGLang --context-length)",
    "num_tokens": (
        "max_num_batched_tokens (vLLM --max-num-batched-tokens, SGLang --chunked-prefill-size)"
    ),
    "max_pages": "max_model_len (vLLM --max-model-len, SGLang --context-length)",
}


def _over_cap_hint(request: dict[str, int], cap: dict[str, int]) -> str:
    """Name every axis whose request is over its cap, with the cap, the request
    and the engine setting that sizes the axis."""
    return "; ".join(
        f"{axis}: requested {request[axis]} > cap {cap[axis]}, set by {_AXIS_SETTING[axis]}"
        for axis in request
        if request[axis] > cap[axis]
    )


#: Rows of a prefill scratch that a first batch sizes: a later, wider batch may not grow it.
_UNSTATED_PREFILL_SEQS = 64


class TQBufferPool:
    "Persistent scratch buffers for TKV decode and prefill."

    def __init__(
        self,
        block_size: int,
        num_q_heads: int,
        head_size: int,
        d_pad: int,
        device: torch.device | str,
        *,
        q_rot_dtype: torch.dtype = torch.bfloat16,
        max_num_seqs: int | None = None,
        max_blk: int | None = None,
        max_num_tokens: int | None = None,
        max_prefill_num_seqs: int | None = None,
        max_prefill_max_pages: int | None = None,
    ) -> None:
        self._block_size = int(block_size)
        self._num_q_heads = int(num_q_heads)
        self._head_size = int(head_size)
        self._d_pad = int(d_pad)
        self._device = torch.device(device)
        self._q_rot_dtype = q_rot_dtype
        self._num_seqs = 0
        self._max_blk = 0
        self._num_tokens = 0
        self._ready = False

        # Tensor handles (populated on first grow).
        self.indptr: torch.Tensor | None = None
        self.indices: torch.Tensor | None = None
        self.lpl: torch.Tensor | None = None
        self.safe_slots: torch.Tensor | None = None
        self.bs_scalar: torch.Tensor | None = None
        self.nb: torch.Tensor | None = None
        self.col_range: torch.Tensor | None = None
        self.lpl_rem: torch.Tensor | None = None

        # Prefill scratch: cu_seqlens_k (int32, B+1) and the int32
        # block_table copy. Sized via ``ensure_prefill`` (independent
        # of the main ``ensure`` axis since their growth dims differ —
        # the main pool grows on (num_seqs, max_blk, num_tokens) for the
        # decode kernel; prefill needs the same (num_seqs, max_blk)
        # but block_table dims can exceed the decode-pool max_blk during
        # chunked prefill).
        self.prefill_cu_seqlens_k_i32: torch.Tensor | None = None
        self.prefill_block_table_i32: torch.Tensor | None = None
        self._prefill_num_seqs: int = 0
        self._prefill_max_pages: int = 0

        # Pre-size at construction when the worst-case cap is known.
        # This is the supported path for vLLM/SGLang CUDAGraph FULL
        # capture: allocate ONCE up front, then every subsequent
        # ``ensure`` is a strict capacity-check no-op.
        if max_num_seqs is not None:
            if max_blk is None or max_num_tokens is None:
                raise ValueError(
                    "TQBufferPool: when max_num_seqs is provided, max_blk "
                    "and max_num_tokens must also be provided so the pool "
                    "can be sized for the worst-case batch."
                )
            self._allocate(
                num_seqs=int(max_num_seqs),
                max_blk=int(max_blk),
                num_tokens=int(max_num_tokens),
            )
        if max_prefill_num_seqs is not None:
            if max_prefill_max_pages is None:
                raise ValueError(
                    "TQBufferPool: max_prefill_num_seqs requires "
                    "max_prefill_max_pages so the prefill scratch can be sized "
                    "for the worst-case batch."
                )
            # The stated cap, exactly: the block table is a row of pages per
            # sequence, and every later ensure_prefill is checked against it.
            self._allocate_prefill(int(max_prefill_num_seqs), int(max_prefill_max_pages))

    def _allocate(self, num_seqs: int, max_blk: int, num_tokens: int) -> None:
        "Allocate the decode pool's persistent tensors."
        tiles = tq_buffer_pool_tiles(
            num_tokens=num_tokens,
            num_seqs=num_seqs,
            max_blk=max_blk,
        )
        for tile in tiles:
            setattr(self, tile.name, _materialize(tile, self._device, self._block_size))

        # Read the realised capacity back off the tiles rather than off the
        # arguments: the layout floors each axis at 1, and ``ensure``'s
        # capacity check must compare against what was actually allocated.
        self._num_seqs = self.lpl.shape[0]
        self._max_blk = self.col_range.shape[0]
        self._num_tokens = self.safe_slots.shape[0]
        self._ready = True

    def ensure(self, num_seqs: int, max_blk: int, num_tokens: int) -> None:
        "Ensure the requested capacity fits, allocating the pool if needed."
        if not self._ready:
            # Lazy-boot: allocate once at the requested size. All future
            # calls then go through the strict capacity check below.
            self._allocate(num_seqs, max_blk, num_tokens)
            return

        # Strict capacity check. Reallocating here would break captured
        # CUDAGraphs (they hold the pre-cap data_ptrs); raising forces
        # the operator to size the pool correctly at construction.
        if num_seqs > self._num_seqs or max_blk > self._max_blk or num_tokens > self._num_tokens:
            hint = _over_cap_hint(
                {"num_seqs": num_seqs, "max_blk": max_blk, "num_tokens": num_tokens},
                {
                    "num_seqs": self._num_seqs,
                    "max_blk": self._max_blk,
                    "num_tokens": self._num_tokens,
                },
            )
            raise RuntimeError(
                "TQBufferPool.ensure: request "
                f"(num_seqs={num_seqs}, max_blk={max_blk}, "
                f"num_tokens={num_tokens}) exceeds pre-sized cap "
                f"(num_seqs={self._num_seqs}, max_blk={self._max_blk}, "
                f"num_tokens={self._num_tokens}). Over cap -> {hint}. "
                "The pool is sized once at boot from those settings and cannot grow: "
                "reallocating now would invalidate any captured CUDAGraph "
                "pointer references and surface as cudaErrorIllegalAddress "
                "on the next replay. Restart the engine with the setting raised so it "
                "covers the worst-case batch the scheduler can produce (a scheduler cap "
                "changed after boot needs a restart)."
            )

    def _allocate_prefill(self, num_seqs: int, max_pages: int) -> None:
        "Allocate the prefill tensors; the leading 0 of cu_seqlens_k_i32 is set for life."
        for tile in tq_prefill_tiles(num_seqs=num_seqs, max_pages=max_pages):
            setattr(self, tile.name, _materialize(tile, self._device, self._block_size))
        self._prefill_num_seqs = self.prefill_block_table_i32.shape[0]
        self._prefill_max_pages = self.prefill_block_table_i32.shape[1]

    def ensure_prefill(self, num_seqs: int, max_pages: int) -> None:
        "Allocate prefill scratch on first call; otherwise verify capacity."
        n_seqs = int(num_seqs)
        n_pages = int(max_pages)

        if self.prefill_cu_seqlens_k_i32 is None:
            self._allocate_prefill(max(n_seqs, _UNSTATED_PREFILL_SEQS), n_pages)
            return

        # Strict capacity check — same CG pointer-stability rationale as
        # :meth:`ensure`. The prefill scratch is read by TurboPrefillAttend
        # via metadata._tq_cu_seqlens_k_i32 / _tq_block_table_i32 hard
        # attributes; reallocating here would orphan any captured launch.
        if (
            n_seqs + 1 > self.prefill_cu_seqlens_k_i32.shape[0]
            or n_seqs > self.prefill_block_table_i32.shape[0]
            or n_pages > self.prefill_block_table_i32.shape[1]
        ):
            hint = _over_cap_hint(
                {"num_seqs": n_seqs, "max_pages": n_pages},
                {
                    "num_seqs": self.prefill_block_table_i32.shape[0],
                    "max_pages": self.prefill_block_table_i32.shape[1],
                },
            )
            raise RuntimeError(
                "TQBufferPool.ensure_prefill: request "
                f"(num_seqs={n_seqs}, max_pages={n_pages}) exceeds the "
                f"first-touch prefill scratch cap "
                f"(num_seqs={self._prefill_num_seqs}, "
                f"max_pages={self._prefill_max_pages}). Over cap -> {hint}. "
                "Reallocating now would invalidate captured prefill "
                "kernel pointers. The scratch is sized once at boot from those settings: "
                "restart the engine with the setting raised (the vLLM/SGLang "
                "adapters pre-warm it at the worst-case batch from the metadata builder)."
            )

    @property
    def ready(self) -> bool:
        """Whether the pool has been grown at least once."""
        return self._ready

    @property
    def capacity(self) -> tuple[int, int, int]:
        """Current ``(num_seqs, max_blk, num_tokens)`` capacity."""
        return self._num_seqs, self._max_blk, self._num_tokens


def decorate_metadata_for_tkv(
    meta: object,
    *,
    pool: TQBufferPool,
    seq_lens: torch.Tensor,
    block_table: torch.Tensor,
    num_seqs: int,
    num_actual_tokens: int,
    max_blk: int,
    engine_is_cuda_standalone: bool,
) -> None:
    "Attach TKV per-step buffers to an engine metadata object."
    pool.ensure(num_seqs, max_blk, num_actual_tokens)

    if engine_is_cuda_standalone:
        # Local import so :mod:`tkv.runtime.page_metadata` itself stays
        # free of the engine-publish helper at module-load time; both
        # files are imported at module top elsewhere in the runtime.
        from tkv.runtime.cg_state import publish_tq_buffers_on_metadata

        publish_tq_buffers_on_metadata(meta, pool)

    # Prefill scratch: hoists the per-layer cumsum + int32 cast out
    # of the hot path. Without this, every layer's
    # ``TurboPrefillAttend.__call__`` re-runs an identical cumsum + copy_
    # against identical data — N layers × {prefill, decode} redundant
    # launches per forward step. With the hoist, the cast runs ONCE.
    #
    # CONTRACT: every metadata struct produced here MUST carry
    # ``_tq_cu_seqlens_k_i32`` and ``_tq_block_table_i32``.
    # ``TurboPrefillAttend.__call__`` reads them as hard attributes (no
    # fallback) and raises if missing — see
    # ``tkv/runtime/attend/turbo_prefill.py``. Typed mirror lives on
    # :class:`tkv.runtime.attention.TQRunState`.
    pool.ensure_prefill(max(num_seqs, 1), max_blk)
    if num_seqs > 0:
        cu_seqlens_k_i32 = pool.prefill_cu_seqlens_k_i32[: num_seqs + 1]
        block_table_i32 = pool.prefill_block_table_i32[:num_seqs, :max_blk]
        # In-place writes — no fresh allocs. cu_seqlens_k_i32[0] is
        # always 0 (pre-zeroed at alloc, stays zero forever).
        torch.cumsum(seq_lens, dim=0, dtype=torch.int32, out=cu_seqlens_k_i32[1:])
        if block_table.dtype == torch.int32:
            block_table_i32.copy_(block_table)
        else:
            block_table_i32.copy_(block_table.to(torch.int32))
    else:
        # Empty-batch placeholder — the attribute must exist even when
        # the prefill kernel won't actually be invoked.
        cu_seqlens_k_i32 = pool.prefill_cu_seqlens_k_i32[:0]
        block_table_i32 = pool.prefill_block_table_i32[:0, :max_blk]
    meta._tq_cu_seqlens_k_i32 = cu_seqlens_k_i32
    meta._tq_block_table_i32 = block_table_i32
