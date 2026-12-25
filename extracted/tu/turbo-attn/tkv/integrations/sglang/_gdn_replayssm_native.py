# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""Native speculative GDN state recomputation for SGLang v1.0.0.

Raw inputs live by request, while checkpoints live by physical state slot.
One snapshot workspace is reused across layers. No arithmetic kernel is
modified, and replay restores the original input dtypes and row strides.
"""

from __future__ import annotations

import contextvars
import inspect
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import torch
import torch.nn.functional as F

_NATIVE_REPLAY_RECORD_LEN: contextvars.ContextVar[int | None] = contextvars.ContextVar(
    "_tkv_native_replay_record_len", default=None
)

_KEYS = ("q", "k", "v", "a", "b")
_FIELDS = tuple(f"replayssm_native_{key}" for key in _KEYS)
_DYNAMIC = frozenset(
    (
        *_KEYS,
        "ssm_states",
        "cache_indices",
        "query_start_loc",
        "intermediate_states_buffer",
        "intermediate_state_indices",
    )
)


def replayssm_ring_bytes_per_req(params: Any, record_len: int) -> int:
    """FP32 raw q/k/v/a/b record bytes per request across all GDN layers."""
    hv, v_dim, k_dim = params.shape.temporal
    h_k = params.shape.num_k_heads_per_tp
    fp32_b = torch.float32.itemsize
    per_layer = (2 * h_k * k_dim + hv * v_dim + 2 * hv) * record_len * fp32_b
    return per_layer * len(params.layers)


def replayssm_shared_snapshot_bytes_per_req(params: Any, record_len: int) -> int:
    """One layer's snapshot window, reused across all local GDN layers."""
    if params.is_kda:
        return 0
    hv, v_dim, k_dim = params.shape.temporal
    return hv * v_dim * k_dim * record_len * params.dtype.temporal.itemsize


def _native_records(pool: Any, layer_index: int) -> list[torch.Tensor]:
    records = getattr(pool, "replayssm_native_records", None)
    if records is not None:
        return [tensor[layer_index] for tensor in records]
    return [getattr(pool.mamba_cache, field)[layer_index] for field in _FIELDS]


@dataclass
class NativeVerifyContext:
    """Captured verifier callable and tensor layout for one (layer, batch, steps)."""

    verify: Callable[..., Any]
    constants: dict[str, Any]
    tails: tuple[tuple[int, ...], ...]
    dtypes: tuple[torch.dtype, ...]
    row_strides: tuple[int, ...]
    state_index_dtype: torch.dtype
    snapshot_index_dtype: torch.dtype
    sequence_dtype: torch.dtype
    suppress_snapshots: bool

    def make_inputs(self, batch: int, steps: int, device: torch.device) -> dict[str, torch.Tensor]:
        result: dict[str, torch.Tensor] = {}
        for key, tail, dtype, stride in zip(
            _KEYS, self.tails, self.dtypes, self.row_strides, strict=True
        ):
            if key in ("q", "k", "v"):
                shape = (1, batch * steps, *tail)
                strides = (batch * steps * stride, stride, tail[-1], 1)
            else:
                shape, strides = (batch * steps, *tail), (stride, 1)
            result[key] = torch.empty_strided(shape, strides, dtype=dtype, device=device)
        return result


def capture_native_verify(
    pool: Any,
    layer_index: int,
    request_indices: torch.Tensor,
    verify: Callable[..., Any],
    *,
    suppress_snapshots: bool,
    **kwargs: Any,
) -> Any:
    """Save raw inputs and execute the original verifier without retained snapshots."""
    inputs = {key: kwargs[key] for key in _KEYS}
    physical = kwargs["cache_indices"]
    batch = kwargs["query_start_loc"].numel() - 1
    steps = inputs["q"].shape[1] // batch
    records = _native_records(pool, layer_index)
    if steps > records[0].shape[1]:
        raise ValueError("GDN replay window exceeds the allocated adaptive draft maximum")
    tails = tuple(
        tuple(value.shape[2:] if value.ndim == 4 else value.shape[1:]) for value in inputs.values()
    )
    context = NativeVerifyContext(
        verify=verify,
        constants={k: v for k, v in kwargs.items() if k not in _DYNAMIC},
        tails=tails,
        dtypes=tuple(value.dtype for value in inputs.values()),
        row_strides=tuple(
            value.stride(1) if value.ndim == 4 else value.stride(0) for value in inputs.values()
        ),
        state_index_dtype=physical.dtype,
        snapshot_index_dtype=kwargs["intermediate_state_indices"].dtype,
        sequence_dtype=kwargs["query_start_loc"].dtype,
        suppress_snapshots=suppress_snapshots,
    )
    key = (layer_index, batch, steps)
    previous = pool.replayssm_native_contexts.get(key)
    if previous is not None and (
        previous.row_strides != context.row_strides or previous.dtypes != context.dtypes
    ):
        raise ValueError("Native GDN replay input layout changed for an existing shape")
    pool.replayssm_native_contexts[key] = context
    pool.replayssm_native_active_shape = (batch, steps)
    # A dedicated last row absorbs padded requests without racing a live
    # request's records (even when a live request uses logical row zero).
    safe_requests = torch.where(
        physical[:batch] >= 0, request_indices[:batch], records[0].shape[0] - 1
    )
    for value, target, tail in zip(inputs.values(), records, tails, strict=True):
        if value.dtype not in (torch.float16, torch.bfloat16, torch.float32):
            raise ValueError("Native GDN replay supports activation precision up to FP32")
        target[safe_requests.long(), :steps] = value.reshape(batch, steps, *tail).to(target.dtype)
    if suppress_snapshots:
        snapshot_indices = torch.full_like(kwargs["intermediate_state_indices"][:batch], -1)
    else:
        snapshot_indices = torch.where(physical[:batch] >= 0, request_indices[:batch], 0).to(
            context.snapshot_index_dtype
        )
    return verify(
        **{
            **kwargs,
            "intermediate_states_buffer": pool.replayssm_native_scratch,
            "intermediate_state_indices": snapshot_indices,
        }
    )


_COMMIT_SNAPSHOT_KERNEL: Any = None


def _get_commit_snapshot_kernel() -> Any:
    global _COMMIT_SNAPSHOT_KERNEL
    if _COMMIT_SNAPSHOT_KERNEL is not None:
        return _COMMIT_SNAPSHOT_KERNEL

    import triton
    import triton.language as tl

    @triton.jit
    def _commit_snapshot(
        state,
        snapshots,
        physical,
        requests,
        accepted,
        track_indices,
        track_steps,
        STATE_STRIDE: tl.constexpr,
        SNAPSHOT_STRIDE: tl.constexpr,
        PHYSICAL_STRIDE: tl.constexpr,
        REQUEST_STRIDE: tl.constexpr,
        ACCEPT_STRIDE: tl.constexpr,
        TRACK_STRIDE: tl.constexpr,
        STEP_STRIDE: tl.constexpr,
        STATE_ELEMENTS: tl.constexpr,
        HAS_TRACK: tl.constexpr,
        NULL_SLOT: tl.constexpr,
        BLOCK: tl.constexpr,
    ):
        request = tl.program_id(0)
        slot = tl.load(physical + request * PHYSICAL_STRIDE).to(tl.int64)
        count = tl.load(accepted + request * ACCEPT_STRIDE)
        if slot <= NULL_SLOT or count <= 0:
            return
        record = tl.load(requests + request * REQUEST_STRIDE).to(tl.int64)
        offsets = tl.program_id(1) * BLOCK + tl.arange(0, BLOCK)
        mask = offsets < STATE_ELEMENTS
        if HAS_TRACK:
            track = tl.load(track_indices + request * TRACK_STRIDE).to(tl.int64)
            step = tl.load(track_steps + request * STEP_STRIDE)
            if track > NULL_SLOT and step >= 0 and step < count:
                value = tl.load(
                    snapshots + record * SNAPSHOT_STRIDE + step * STATE_ELEMENTS + offsets,
                    mask=mask,
                )
                tl.store(state + track * STATE_STRIDE + offsets, value, mask=mask)
        # Accepted state wins when the tracking destination aliases this slot.
        value = tl.load(
            snapshots + record * SNAPSHOT_STRIDE + (count - 1) * STATE_ELEMENTS + offsets,
            mask=mask,
        )
        tl.store(state + slot * STATE_STRIDE + offsets, value, mask=mask)

    _COMMIT_SNAPSHOT_KERNEL = _commit_snapshot
    return _COMMIT_SNAPSHOT_KERNEL


def commit_native_ssm(
    pool: Any,
    physical: torch.Tensor,
    requests: torch.Tensor,
    accepted: torch.Tensor,
    *,
    replay_shape: tuple[int, int] | None = None,
    track_indices: torch.Tensor | None = None,
    track_steps: torch.Tensor | None = None,
    null_slot: int = -1,
) -> None:
    """Replay each layer using its original shape, then copy accepted/tracked states."""
    import triton

    batch = accepted.numel()
    replay_batch, steps = replay_shape or pool.replayssm_native_active_shape
    if replay_batch < batch:
        raise ValueError("Native GDN replay shape is smaller than the accepted batch")
    pad = replay_batch - batch
    padded_physical = F.pad(physical[:batch], (0, pad), value=-1)
    padded_requests = F.pad(requests[:batch], (0, pad), value=0)
    shared = pool.replayssm_native_scratch
    cache = pool.mamba_cache
    has_track = track_indices is not None and track_steps is not None
    commit_kernel = _get_commit_snapshot_kernel()
    for layer_index in range(cache.temporal.shape[0]):
        context = pool.replayssm_native_contexts[(layer_index, replay_batch, steps)]
        records = _native_records(pool, layer_index)
        safe_requests = torch.where(padded_physical >= 0, padded_requests, records[0].shape[0] - 1)
        inputs = context.make_inputs(replay_batch, steps, physical.device)
        for key, record in zip(_KEYS, records, strict=True):
            inputs[key].copy_(record[safe_requests.long(), :steps].reshape(inputs[key].shape))
        snapshot_indices = torch.where(
            padded_physical >= 0,
            padded_requests,
            -1 if context.suppress_snapshots else 0,
        ).to(context.snapshot_index_dtype)
        context.verify(
            **context.constants,
            **inputs,
            ssm_states=cache.temporal[layer_index],
            cache_indices=padded_physical.to(context.state_index_dtype),
            query_start_loc=torch.arange(
                0,
                (replay_batch + 1) * steps,
                steps,
                device=physical.device,
                dtype=context.sequence_dtype,
            ),
            intermediate_states_buffer=shared,
            intermediate_state_indices=snapshot_indices,
        )
        state = cache.temporal[layer_index]
        elements = state.shape[-3] * state.shape[-2] * state.shape[-1]
        commit_kernel[(batch, triton.cdiv(elements, 256))](
            state,
            shared,
            physical,
            requests,
            accepted,
            track_indices if has_track else physical,
            track_steps if has_track else accepted,
            STATE_STRIDE=state.stride(0),
            SNAPSHOT_STRIDE=shared.stride(0),
            PHYSICAL_STRIDE=physical.stride(0),
            REQUEST_STRIDE=requests.stride(0),
            ACCEPT_STRIDE=accepted.stride(0),
            TRACK_STRIDE=track_indices.stride(0) if has_track else 0,
            STEP_STRIDE=track_steps.stride(0) if has_track else 0,
            STATE_ELEMENTS=elements,
            HAS_TRACK=has_track,
            NULL_SLOT=null_slot,
            BLOCK=256,
        )


def commit_native_after_verify(
    *,
    pool: Any,
    state_batch_indices: torch.Tensor,
    record_indices: torch.Tensor,
    accept_lens: torch.Tensor,
    last_correct_step_indices: torch.Tensor,
    replay_shape: tuple[int, int] | None = None,
    mamba_track_indices: torch.Tensor | None = None,
    mamba_steps_to_track: torch.Tensor | None = None,
    src_indices_raw: torch.Tensor | None = None,
    null_block_id: int = -1,
) -> None:
    """Commit accepted native-replay GDN SSM states and conv windows."""
    from sglang.kernels.ops.mamba.mamba_state_scatter_triton import (
        fused_conv_window_scatter_with_mask,
    )

    commit_native_ssm(
        pool,
        state_batch_indices,
        record_indices,
        accept_lens,
        replay_shape=replay_shape,
        track_indices=mamba_track_indices,
        track_steps=mamba_steps_to_track,
        null_slot=null_block_id,
    )
    cache = pool.mamba_cache
    for conv, window in zip(cache.conv, cache.intermediate_conv_window, strict=True):
        fused_conv_window_scatter_with_mask(
            conv,
            window,
            state_batch_indices,
            last_correct_step_indices,
            src_indices_raw=src_indices_raw,
        )
        if mamba_track_indices is not None and mamba_steps_to_track is not None:
            fused_conv_window_scatter_with_mask(
                conv,
                window,
                mamba_track_indices,
                mamba_steps_to_track,
                src_indices_raw=src_indices_raw,
            )


# ── SGLang HookRegistry callbacks for Native GDN ReplaySSM ──────────────


def _get_mamba_pool_from_runner(model_runner: Any) -> Any:
    kv_pool = getattr(model_runner, "token_to_kv_pool", None)
    router = getattr(kv_pool, "layer_router", None)
    if router is None:
        return None
    from sglang.srt.mem_cache.kv.layout.router import STATE_PART

    return router.part_view(STATE_PART)


def _hook_replayssm_ring_bytes_per_req(
    original_fn: Callable[..., int], self: Any, record_len: int
) -> int:
    if not self.is_kda:
        override = _NATIVE_REPLAY_RECORD_LEN.get()
        return replayssm_ring_bytes_per_req(self, override if override is not None else record_len)
    return original_fn(self, record_len)


def _hook_handle_max_mamba_cache(
    original_fn: Callable[..., Any], self: Any, total_rest_memory: float
) -> Any:
    from sglang.srt.mem_cache import kv_cache_configurator as sg_kvc
    from sglang.srt.runtime_context import get_exec, get_schedule

    replayssm_active = (
        get_exec().mamba.enable_linear_replayssm_spec
        and self.hybrid_gdn_config is not None
        and self.hybrid_kda_config is None
    )
    if not replayssm_active:
        return original_fn(self, total_rest_memory)

    params = self.mambaish_config.mamba2_cache_params
    # Legacy sglang-turbo fork already accounts for shared snapshots inline.
    if hasattr(type(params), "replayssm_shared_snapshot_bytes_per_req"):
        return original_fn(self, total_rest_memory)

    record_len = (
        sg_kvc.max_speculative_num_draft_tokens() or get_exec().mamba.linear_replayssm_cache_len
    )
    all_mamba_layers = params.layers
    if self.pp_size > 1 and all_mamba_layers:
        max_stage_mamba_layers = max(
            sum(1 for i in all_mamba_layers if start <= i < end)
            for start, end in (
                sg_kvc.get_pp_indices(self.model_config.num_hidden_layers, rank, self.pp_size)
                for rank in range(self.pp_size)
            )
        )
    else:
        max_stage_mamba_layers = len(all_mamba_layers)
    pp_layer_scale = max_stage_mamba_layers / max(len(all_mamba_layers), 1)

    orig_charge = sg_kvc.replayssm_ring_memory_charge

    def _wrapped_charge(ring_per_req: int, **kwargs: Any) -> tuple[int, int]:
        fixed_bytes, per_slot = orig_charge(ring_per_req, **kwargs)
        replay_req_slots = max(1, get_schedule().max_running_requests // self.attn_dp_size) + 1
        fixed_bytes += ring_per_req
        if pp_layer_scale:
            fixed_bytes += (
                replayssm_shared_snapshot_bytes_per_req(params, record_len) * replay_req_slots
            )
        return fixed_bytes, per_slot

    token = _NATIVE_REPLAY_RECORD_LEN.set(record_len)
    sg_kvc.replayssm_ring_memory_charge = _wrapped_charge
    try:
        return original_fn(self, total_rest_memory)
    finally:
        sg_kvc.replayssm_ring_memory_charge = orig_charge
        _NATIVE_REPLAY_RECORD_LEN.reset(token)


def _hook_mamba_pool_init(
    original_fn: Callable[..., Any], self: Any, *args: Any, **kwargs: Any
) -> Any:
    sig = inspect.signature(original_fn)
    bound = sig.bind(self, *args, **kwargs)
    bound.apply_defaults()
    enable_replayssm_spec = bool(bound.arguments.get("enable_linear_replayssm_spec", False))
    cache_params = bound.arguments.get("cache_params")
    is_kda = bool(getattr(cache_params, "is_kda", False))

    if not (enable_replayssm_spec and not is_kda):
        result = original_fn(self, *args, **kwargs)
        self.replayssm_native_contexts = {}
        self.replayssm_native_active_shape = None
        self.replayssm_native_scratch = None
        self.replayssm_native_records = None
        return result

    bound.arguments["enable_linear_replayssm_spec"] = False
    bound.arguments["allocate_intermediate_ssm"] = False
    result = original_fn(*bound.args, **bound.kwargs)

    self.enable_linear_replayssm_spec = True
    self.replayssm_spec_fold = True
    self.replayssm_native_contexts = {}
    self.replayssm_native_active_shape = None

    mamba_layer_ids = bound.arguments["mamba_layer_ids"]
    num_mamba_layers = len(mamba_layer_ids)
    spec_state_size = bound.arguments["spec_state_size"]
    device = bound.arguments["device"]
    speculative_num_draft_tokens = bound.arguments.get("speculative_num_draft_tokens")
    linear_replayssm_cache_len = bound.arguments.get("linear_replayssm_cache_len", 16)

    hv, v_dim, k_dim = cache_params.shape.temporal
    h_k = cache_params.shape.num_k_heads_per_tp
    ssm_dtype = cache_params.dtype.temporal
    window = speculative_num_draft_tokens or linear_replayssm_cache_len
    # One extra raw-record row safely absorbs padded requests.
    record_rows = spec_state_size + 2

    def _alloc_records(*tail: int) -> torch.Tensor:
        return torch.empty(
            (num_mamba_layers, record_rows, window, *tail),
            dtype=torch.float32,
            device=device,
        )

    self.replayssm_native_records = (
        _alloc_records(h_k, k_dim),
        _alloc_records(h_k, k_dim),
        _alloc_records(hv, v_dim),
        _alloc_records(hv),
        _alloc_records(hv),
    )
    self.replayssm_native_scratch = (
        torch.empty(
            (spec_state_size + 1, window, hv, v_dim, k_dim),
            dtype=ssm_dtype,
            device=device,
        )
        if num_mamba_layers
        else None
    )
    # 0-byte sentinel so upstream GDNAttnBackend.forward_extend sees
    # replayssm_rawv is not None and routes into _replayssm_fold_target_verify.
    object.__setattr__(
        self.mamba_cache,
        "replayssm_rawv",
        torch.empty((num_mamba_layers, 0), dtype=torch.uint8, device=device),
    )
    return result


def _hook_gdn_forward_extend(
    original_fn: Callable[..., Any],
    self: Any,
    layer: Any,
    forward_batch: Any,
    *args: Any,
    **kwargs: Any,
) -> Any:
    if not forward_batch.forward_mode.is_target_verify():
        return original_fn(self, layer, forward_batch, *args, **kwargs)
    prev = getattr(self, "_tkv_active_forward_batch", None)
    self._tkv_active_forward_batch = forward_batch
    try:
        return original_fn(self, layer, forward_batch, *args, **kwargs)
    finally:
        self._tkv_active_forward_batch = prev


def _hook_gdn_target_verify_supports_strided_qkv(
    original_fn: Callable[..., bool], self: Any, *args: Any, **kwargs: Any
) -> bool:
    if (
        kwargs.get("use_replayssm_fold", False)
        and getattr(self.state_pool, "replayssm_native_records", None) is not None
    ):
        return self.kernel_dispatcher.target_verify_supports_strided_qkv(
            kwargs["retrieve_parent_token"]
        )
    return original_fn(self, *args, **kwargs)


def _hook_gdn_replayssm_fold_target_verify(
    original_fn: Callable[..., Any], self: Any, *args: Any, **kwargs: Any
) -> Any:
    if getattr(self.state_pool, "replayssm_native_records", None) is None:
        return original_fn(self, *args, **kwargs)

    from sglang.srt.layers.attention.linear.gdn_backend import (
        pp_spec_stable_rows_enabled,
        select_verify_intermediate_state_indices,
    )

    retrieve_parent_token = kwargs["retrieve_parent_token"]
    assert retrieve_parent_token is None, "Native GDN replay requires a linear draft chain"

    forward_batch = self._tkv_active_forward_batch
    layer = kwargs["layer"]
    cache_indices = kwargs["cache_indices"]
    query_start_loc = kwargs["query_start_loc"]
    intermediate_state_indices = select_verify_intermediate_state_indices(
        self.verify_intermediate_state_indices,
        forward_batch.req_pool_indices,
        lambda: cache_indices[: query_start_loc.shape[0] - 1] >= 0,
        self.req_to_token_pool.size,
    )
    state = self.state_layer(layer.layer_id)
    pool = state.view
    return capture_native_verify(
        pool,
        state.view_layer_id,
        forward_batch.req_pool_indices,
        self.kernel_dispatcher.target_verify,
        suppress_snapshots=not self.kernel_dispatcher.verify_kernel_is_flashinfer,
        A_log=layer.A_log,
        dt_bias=layer.dt_bias,
        q=kwargs["query"],
        k=kwargs["key"],
        v=kwargs["value"],
        a=kwargs["a"],
        b=kwargs["b"],
        ssm_states=kwargs["ssm_states"],
        cache_indices=cache_indices,
        query_start_loc=query_start_loc,
        intermediate_states_buffer=pool.replayssm_native_scratch,
        intermediate_state_indices=intermediate_state_indices,
        cache_steps=forward_batch.spec_info.draft_token_num,
        retrieve_parent_token=None,
        stable_rows=pp_spec_stable_rows_enabled(),
    )


def _hook_decode_cuda_graph_execute(
    result: Any, self: Any, forward_batch: Any, *args: Any, **kwargs: Any
) -> Any:
    if forward_batch is not None and forward_batch.forward_mode.is_target_verify():
        mamba_pool = _get_mamba_pool_from_runner(self.model_runner)
        if (
            mamba_pool is not None
            and getattr(mamba_pool, "replayssm_native_records", None) is not None
        ):
            mamba_pool.replayssm_native_active_shape = (
                self.bs,
                self.captured_req_width,
            )
    return result


def _hook_commit_mamba_states_after_verify(
    original_fn: Callable[..., Any],
    target_worker: Any,
    batch: Any,
    accept_lens: torch.Tensor,
    accept_index: torch.Tensor,
    draft_token_num: int,
    prepared_step_indices: Any = None,
    state_slots: Any = None,
    **kwargs: Any,
) -> Any:
    from sglang.srt.configs.hybrid_arch import mambaish_config
    from sglang.srt.speculative import spec_utils as sg_spec_utils

    model_runner = target_worker.model_runner
    if (
        mambaish_config(model_runner.model_config) is None
        or batch.forward_mode.is_idle()
        or accept_index.numel() == 0
    ):
        return original_fn(
            target_worker,
            batch,
            accept_lens,
            accept_index,
            draft_token_num,
            prepared_step_indices=prepared_step_indices,
            state_slots=state_slots,
            **kwargs,
        )

    mamba_pool = _get_mamba_pool_from_runner(model_runner)
    if (
        mamba_pool is None
        or not getattr(mamba_pool, "replayssm_spec_fold", False)
        or getattr(mamba_pool, "replayssm_is_kda", False)
        or getattr(mamba_pool, "replayssm_native_records", None) is None
    ):
        return original_fn(
            target_worker,
            batch,
            accept_lens,
            accept_index,
            draft_token_num,
            prepared_step_indices=prepared_step_indices,
            state_slots=state_slots,
            **kwargs,
        )

    built = sg_spec_utils.built_megakernel(model_runner.model)
    if isinstance(built, sg_spec_utils.SupportsRecurrentCommit):
        return original_fn(
            target_worker,
            batch,
            accept_lens,
            accept_index,
            draft_token_num,
            prepared_step_indices=prepared_step_indices,
            state_slots=state_slots,
            **kwargs,
        )

    from sglang.srt.layers.attention.hybrid_linear_attn_backend import (
        commit_ple_states_after_verify,
    )

    bs = accept_lens.shape[0]
    src_indices_raw = (
        batch.req_pool_indices[:bs] if sg_spec_utils.pp_spec_stable_rows_enabled() else None
    )
    if prepared_step_indices is None:
        last_correct_step_indices, mamba_steps_to_track = sg_spec_utils._verify_commit_step_indices(
            batch=batch,
            accept_index=accept_index,
            accept_lens=accept_lens,
            draft_token_num=draft_token_num,
        )
    else:
        last_correct_step_indices, mamba_steps_to_track = prepared_step_indices

    if state_slots is None:
        state_slots = model_runner.attn_backend.forward_state_slots(bs, batch.mamba_track_indices)
    replay_state_indices = state_slots.working[:bs]
    replay_track_indices = state_slots.track[:bs] if batch.mamba_track_indices is not None else None

    commit_native_after_verify(
        pool=mamba_pool,
        state_batch_indices=replay_state_indices,
        record_indices=batch.req_pool_indices[:bs],
        replay_shape=kwargs.get("native_replay_shape"),
        accept_lens=accept_lens,
        last_correct_step_indices=last_correct_step_indices,
        mamba_track_indices=replay_track_indices,
        mamba_steps_to_track=mamba_steps_to_track,
        src_indices_raw=src_indices_raw,
        null_block_id=-1,
    )
    commit_ple_states_after_verify(
        model_runner.token_to_kv_pool.layer_router,
        replay_state_indices,
        last_correct_step_indices,
        replay_track_indices,
        mamba_steps_to_track,
        src_indices_raw,
    )
    return None


GDN_REPLAYSSM_HOOK_SPECS: tuple[tuple[str, Callable[..., Any], str], ...] = (
    (
        "sglang.srt.configs.mamba_utils.BaseLinearStateParams.replayssm_ring_bytes_per_req",
        _hook_replayssm_ring_bytes_per_req,
        "AROUND",
    ),
    (
        "sglang.srt.mem_cache.kv_cache_configurator.KVCacheConfigurator._handle_max_mamba_cache",
        _hook_handle_max_mamba_cache,
        "AROUND",
    ),
    (
        "sglang.srt.mem_cache.memory_pool.MambaPool.__init__",
        _hook_mamba_pool_init,
        "AROUND",
    ),
    (
        "sglang.srt.layers.attention.linear.gdn_backend.GDNAttnBackend.forward_extend",
        _hook_gdn_forward_extend,
        "AROUND",
    ),
    (
        "sglang.srt.layers.attention.linear.gdn_backend.GDNAttnBackend._target_verify_supports_strided_qkv",
        _hook_gdn_target_verify_supports_strided_qkv,
        "AROUND",
    ),
    (
        "sglang.srt.layers.attention.linear.gdn_backend.GDNAttnBackend._replayssm_fold_target_verify",
        _hook_gdn_replayssm_fold_target_verify,
        "AROUND",
    ),
    (
        "sglang.srt.model_executor.runner.decode_cuda_graph_runner.DecodeCudaGraphRunner.execute",
        _hook_decode_cuda_graph_execute,
        "AFTER",
    ),
    (
        "sglang.srt.speculative.spec_utils.commit_mamba_states_after_verify",
        _hook_commit_mamba_states_after_verify,
        "AROUND",
    ),
)
