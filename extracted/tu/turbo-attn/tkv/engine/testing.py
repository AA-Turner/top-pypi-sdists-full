# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Conformance checks for an :class:`~tkv.engine.EngineAdapter`."

from __future__ import annotations

import dataclasses
from types import SimpleNamespace
from typing import Any

import torch

from tkv.config import override
from tkv.engine.boot import (
    BootPhaseError,
    BootPlan,
    Requested,
    fold_o_proj,
    plan_memory,
    refuse,
    refuse_layer,
    ring_layer_shapes,
)
from tkv.engine.protocol import (
    DeploymentShape,
    EngineAdapter,
    EngineCaps,
    LayerFacts,
    OProjTarget,
    Phase,
)
from tkv.errors import TkvConfigError, UnsupportedFeatureError

__all__ = ["assert_conforms", "conformance_problems"]

#: A cache dtype name no engine registers, so binding it twice tests re-binding
#: without touching the real ``tkv`` binding.
_PROBE_DTYPE_NAME = "tkv-conformance-probe"


def _positive(obj: Any, names: tuple[str, ...], where: str) -> list[str]:
    out = []
    for name in names:
        value = getattr(obj, name)
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            out.append(f"{where}.{name} must be a positive int, got {value!r}")
    return out


def _caps_problems(caps: Any) -> list[str]:
    if not isinstance(caps, EngineCaps):
        return [f"caps must be an EngineCaps, got {type(caps).__name__}"]
    out = []
    if not caps.phases or not all(isinstance(p, Phase) for p in caps.phases):
        out.append("caps.phases must be a non-empty set of Phase")
    elif Phase.MODEL_LOADED not in caps.phases:
        out.append("caps.phases must include MODEL_LOADED: every engine loads a model")
    if caps.page_sizes is not None and not caps.page_sizes:
        out.append("caps.page_sizes must be None (any) or a non-empty set")
    return out


def _shape_problems(shape: Any, caps: EngineCaps) -> list[str]:
    if not isinstance(shape, DeploymentShape):
        return [f"shape() must return a DeploymentShape, got {type(shape).__name__}"]
    out = _positive(
        shape,
        (
            "num_layers",
            "num_q_heads",
            "num_kv_heads",
            "head_dim",
            "page_size",
            "max_model_len",
            "max_num_seqs",
            "max_num_batched_tokens",
        ),
        "shape()",
    )
    if shape.draft_tokens < 0:
        out.append(f"shape().draft_tokens must be >= 0, got {shape.draft_tokens}")
    if shape.max_capture_rows is not None and shape.max_capture_rows < 1:
        out.append(f"shape().max_capture_rows must be None or >= 1, got {shape.max_capture_rows}")
    if shape.num_q_heads % max(shape.num_kv_heads, 1):
        out.append(
            f"shape(): num_q_heads {shape.num_q_heads} is not a multiple of "
            f"num_kv_heads {shape.num_kv_heads}"
        )
    if caps.page_sizes is not None and shape.page_size not in caps.page_sizes:
        out.append(
            f"shape().page_size {shape.page_size} is not in caps.page_sizes "
            f"{sorted(caps.page_sizes)}: an engine must refuse a page size it does not serve"
        )
    return out


def _layer_problems(layers: list[Any], shape: DeploymentShape) -> list[str]:
    out = []
    for layer in layers:
        if not isinstance(layer, LayerFacts):
            return [f"layers() must yield LayerFacts, got {type(layer).__name__}"]
    ids = [layer.layer_id for layer in layers]
    if len(set(ids)) != len(ids):
        out.append("layers() yields a layer_id twice")
    if ids != sorted(ids):
        out.append("layers() must be in layer order")
    if len(layers) != shape.num_layers:
        out.append(
            f"layers() yields {len(layers)} layers but shape().num_layers is {shape.num_layers}"
        )
    for layer in layers:
        out += _positive(
            layer, ("num_q_heads", "num_kv_heads", "head_dim"), f"layer {layer.layer_id}"
        )
        if layer.kv_shared_from is not None and layer.kv_shared_from not in ids:
            out.append(
                f"layer {layer.layer_id} shares KV from {layer.kv_shared_from}, which is not a layer"
            )
    return out


def _o_proj_problems(adapter: EngineAdapter, layers: list[LayerFacts]) -> list[str]:
    out = []
    for layer in layers:
        target = adapter.locate_o_proj(layer)
        if target is None:
            continue
        where = f"locate_o_proj(layer {layer.layer_id})"
        if not isinstance(target, OProjTarget):
            out.append(f"{where} must return an OProjTarget or None, got {type(target).__name__}")
            continue
        if not isinstance(getattr(target.o_proj, "weight", None), torch.Tensor):
            out.append(f"{where}.o_proj has no tensor `weight` to rewrite")
        if target.head_size != layer.head_dim or target.num_heads != layer.num_q_heads:
            out.append(
                f"{where} reports {target.num_heads} heads of {target.head_size} but the layer "
                f"has {layer.num_q_heads} of {layer.head_dim}"
            )
        if target.gated != layer.output_gated:
            out.append(f"{where}.gated disagrees with the layer's output_gated")
    return out


def _pay_problems(adapter: EngineAdapter) -> list[str]:
    out = []
    if adapter.pay(0, label="conformance") != 0:
        out.append("pay(0) must book 0 bytes")
    booked = adapter.pay(1, label="conformance")
    if not isinstance(booked, int) or booked < 1:
        out.append(f"pay(1) must return the bytes booked, at least 1, got {booked!r}")
    try:
        adapter.pay(-1, label="conformance")
    except TkvConfigError:
        pass
    else:
        out.append("pay(-1) must raise TkvConfigError")
    return out


def _bind_problems(adapter: EngineAdapter) -> list[str]:
    try:
        adapter.bind_cache_dtype(_PROBE_DTYPE_NAME, torch.uint8)
        adapter.bind_cache_dtype(_PROBE_DTYPE_NAME, torch.bfloat16)
    except Exception as exc:  # noqa: BLE001 - any raise from a re-bind is the finding
        return [f"bind_cache_dtype must allow re-binding a name, it raised {exc!r}"]
    return []


def _raises(exc: type[BaseException], call: Any) -> bool:
    try:
        call()
    except exc:
        return True
    return False


def _refuses(call: Any) -> bool:
    return _raises(UnsupportedFeatureError, call)


def _plan(adapter: EngineAdapter, *, at: Phase = Phase.MODEL_LOADED) -> BootPlan:
    plan = BootPlan(adapter, engine="conformance", begins=at)
    plan.enter(at)
    return plan


def _refusal_problems(adapter: EngineAdapter, layers: list[LayerFacts]) -> list[str]:
    """``refuse`` refuses exactly what the adapter's caps do not declare."""
    caps = adapter.caps
    plan = _plan(adapter)
    out = []
    asks = (
        ("sliding_window", Requested(sliding_window="a window")),
        ("kv_sharing", Requested(kv_sharing="shared KV")),
        ("tree_speculation", Requested(tree_speculation="a tree")),
    )
    for cap, request in asks:
        served = getattr(caps, cap)
        if _refuses(lambda r=request: refuse(plan, r)) == served:
            out.append(
                f"refuse() must {'serve' if served else 'refuse'} a request for {cap} "
                f"when caps.{cap} is {served}"
            )
    if caps.page_sizes is not None:
        unserved = max(caps.page_sizes) + 1
        if not _refuses(lambda: refuse(plan, Requested(page_size=unserved))):
            out.append(f"refuse() must refuse page_size {unserved}, outside caps.page_sizes")
        if _refuses(lambda: refuse(plan, Requested(page_size=min(caps.page_sizes)))):
            out.append("refuse() must serve a page size in caps.page_sizes")
    if caps.mla_page_sizes is not None:
        bad = max(caps.mla_page_sizes) + 1
        if not _refuses(lambda: refuse(plan, Requested(mla=True, page_size=bad))):
            out.append(f"refuse() must refuse an MLA model at page_size {bad}")
    windowed = dataclasses.replace(layers[0], sliding_window=128)
    if _refuses(lambda: refuse_layer(plan, windowed)) == caps.sliding_window:
        out.append("refuse_layer() must follow caps.sliding_window")
    encoder = dataclasses.replace(layers[0], attn_type="encoder")
    if not _refuses(lambda: refuse_layer(plan, encoder)):
        out.append("refuse_layer() must refuse an encoder layer")
    scored = dataclasses.replace(layers[0], has_alibi=True, logits_soft_cap=30.0)
    if _refuses(lambda: refuse_layer(plan, scored)):
        out.append(
            "refuse_layer() refuses an ALiBi or soft-capped layer, which every kernel serves"
        )
    route = "a route no kernel scores"
    for modifier in (dict(logits_soft_cap=30.0), dict(has_alibi=True)):
        unscored = dataclasses.replace(layers[0], unscored_route=route, **modifier)
        if not _refuses(lambda layer=unscored: refuse_layer(plan, layer)):
            out.append(
                f"refuse_layer() must refuse a layer that sets {next(iter(modifier))} on a "
                "route whose kernels apply neither, which would serve it with the modifier dropped"
            )
    if _refuses(lambda: refuse_layer(plan, dataclasses.replace(layers[0], unscored_route=route))):
        out.append("refuse_layer() must serve a plain layer on a route whose kernels score nothing")
    if _refuses(lambda: refuse(plan, Requested(), check_layers=True)):
        out.append("refuse() refuses the adapter's own layers, which it serves")
    return out


def _memory_problems(adapter: EngineAdapter, layers: list[LayerFacts]) -> list[str]:
    """``plan_memory`` plans the ring over the adapter's layers and books it through ``pay``."""
    shape = adapter.shape()
    shapes = ring_layer_shapes((layer.layer_id, layer, (4, 4)) for layer in layers)
    if not shapes:
        return ["ring_layer_shapes() serves none of the adapter's layers at 4-bit codes"]
    out = []
    plan = _plan(adapter)
    with override(recent_ring=True):
        report = plan_memory(
            plan,
            ring_layers=shapes,
            ring_max_tokens=shape.max_num_batched_tokens,
            int8_prefill=False,
        )
        if report.ring is None:
            return ["plan_memory() planned no ring for layers that serve one"]
        if report.paid < report.ring.nbytes:
            out.append(
                f"plan_memory() booked {report.paid} B for a {report.ring.nbytes} B ring: "
                "pay() must be called for the whole ring"
            )
        if plan.memory is not report:
            out.append("plan_memory() must leave its report on plan.memory")
        off = plan_memory(
            _plan(adapter),
            ring_layers=shapes,
            ring_max_tokens=shape.max_num_batched_tokens,
            ring_off="conformance",
            int8_prefill=False,
        )
        if off.ring is not None or off.paid:
            out.append("plan_memory(ring_off=...) must plan no ring and book nothing")
    return out


def _fold_problems(adapter: EngineAdapter, layers: list[LayerFacts]) -> list[str]:
    """``fold_o_proj`` tallies one outcome per layer and folds each layer once."""
    out = []

    def ops_of(layer: LayerFacts) -> Any:
        d = layer.head_dim
        return SimpleNamespace(v_per_channel_scale=torch.ones(d), v_R_inv=torch.eye(d))

    foldable = set()
    for layer in layers:
        target = adapter.locate_o_proj(layer)
        if target is not None and not target.gated:
            foldable.add(layer.layer_id)
    plan = _plan(adapter)
    with override(o_proj_fold=True):
        report = fold_o_proj(plan, ops_of)
        if report.folded != foldable:
            out.append(
                f"fold_o_proj() folded layers {sorted(report.folded)}, expected {sorted(foldable)}"
            )
        if sum(report.counts.values()) != len(layers):
            out.append("fold_o_proj() must tally one outcome per layer")
        if fold_o_proj(plan, ops_of).folded != foldable:
            out.append("fold_o_proj() must be idempotent: a second call re-folds nothing")
    with override(o_proj_fold=False):
        if fold_o_proj(_plan(adapter), ops_of).folded:
            out.append("fold_o_proj() must fold nothing when TKV_O_PROJ_FOLD is off")
    return out


def _phase_problems(adapter: EngineAdapter) -> list[str]:
    """``BootPlan`` enforces the order of the phases the adapter declares."""
    declared = [p for p in Phase if p in adapter.caps.phases]
    out = []

    def bad(call: Any) -> bool:
        return _raises(BootPhaseError, call)

    plan = BootPlan(adapter, engine="conformance")
    if len(declared) > 1 and not bad(lambda: plan.enter(declared[-1])):
        out.append("BootPlan must refuse a boot that begins past its first phase")
    plan = BootPlan(adapter, engine="conformance")
    for phase in declared:
        plan.enter(phase)
    plan.require(*declared)
    if len(declared) > 1 and not bad(lambda: plan.enter(declared[0])):
        out.append("BootPlan must refuse to go back a phase")
    if len(declared) > 2:
        skipping = BootPlan(adapter, engine="conformance")
        skipping.enter(declared[0])
        if not bad(lambda: skipping.enter(declared[2])):
            out.append(f"BootPlan must refuse to skip {declared[1].name}")
        if not bad(lambda: skipping.require(declared[1])):
            out.append("BootPlan.require() must name a phase that was not entered")
    unstarted = BootPlan(adapter, engine="conformance", begins=Phase.MODEL_LOADED)
    if not bad(lambda: plan_memory(unstarted, ring_layers={}, ring_max_tokens=1)):
        out.append("plan_memory() must refuse a boot that has not entered a phase")
    return out


def conformance_problems(adapter: EngineAdapter) -> list[str]:
    """Every way ``adapter`` breaks the protocol; empty when it conforms."""
    if not isinstance(adapter, EngineAdapter):
        missing = [
            n
            for n in ("caps", "shape", "layers", "locate_o_proj", "pay", "bind_cache_dtype")
            if not hasattr(adapter, n)
        ]
        return [f"{type(adapter).__name__} lacks EngineAdapter members {missing}"]
    problems = _caps_problems(adapter.caps)
    if problems:
        return problems
    shape = adapter.shape()
    problems = _shape_problems(shape, adapter.caps)
    if problems:
        return problems
    if adapter.shape() != shape:
        problems.append("shape() must return the same value each time it is called")
    layers = list(adapter.layers())
    problems += _layer_problems(layers, shape)
    if layers != list(adapter.layers()):
        problems.append("layers() must be repeatable: a second iteration differs")
    if not problems:
        problems += _o_proj_problems(adapter, layers)
    problems += _pay_problems(adapter)
    problems += _bind_problems(adapter)
    if not problems:
        problems += _refusal_problems(adapter, layers)
        problems += _memory_problems(adapter, layers)
        problems += _fold_problems(adapter, layers)
        problems += _phase_problems(adapter)
    return problems


def assert_conforms(adapter: EngineAdapter) -> None:
    """Raise ``AssertionError`` listing every protocol violation of ``adapter``."""
    problems = conformance_problems(adapter)
    if problems:
        raise AssertionError(
            f"{type(adapter).__name__} does not conform to tkv.engine.EngineAdapter:\n  - "
            + "\n  - ".join(problems)
        )
